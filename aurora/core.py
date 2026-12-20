"""Jobs shared by the GUI and the CLI: keys, scan, convert + self-check, install with backup."""
import datetime, glob, json, os, re, shutil, sys, time, zipfile

from . import keys, pccodec, psp
from . import convert as conv

if getattr(sys, "frozen", False):          # PyInstaller exe: work next to the exe
    ROOT = os.path.dirname(sys.executable)
else:
    ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

SAVE_DIR = os.path.join("%LOCALAPPDATA%", "BANDAI NAMCO Entertainment", "Tales of Eternia Remastered", "Saved")
GAME = "Tales of Eternia Remastered"
INSTALL_HINTS = [r"C:\Program Files (x86)\Steam\steamapps\common\\" + GAME] + \
    [d + r":\SteamLibrary\steamapps\common\\" + GAME for d in "CDEFGS"]


def expand(p):
    return os.path.expandvars(os.path.expanduser(p or ""))


def keys_path():
    return os.path.join(ROOT, "local", "keys.json")


def load_keys():
    try:
        k = json.load(open(keys_path()))
        return k if keys.check(k) else None
    except Exception:
        return None


def guess_install():
    return next((d for d in INSTALL_HINTS if os.path.isdir(d)), "")


def guess_save_dir():
    d = expand(SAVE_DIR)
    return d if os.path.isdir(d) else ""


def extract_keys(game_dir, log=print):
    game_dir = expand(game_dir)
    if not os.path.isdir(game_dir):
        raise RuntimeError("Game folder not found: %s" % game_dir)
    log("searching the .dll files in %s (this can take a minute) ..." % game_dir)
    k = keys.find_keys(game_dir, log=log)
    os.makedirs(os.path.dirname(keys_path()), exist_ok=True)
    k["game"] = GAME
    json.dump(k, open(keys_path(), "w"), indent=2)
    log("keys extracted from your install to %s" % keys_path())
    return keys_path()


def need_kiv():
    k = load_keys()
    if not k:
        raise RuntimeError("Extract keys first.")
    return keys.derive(k)


def _slot_of(path):
    m = re.search(r"saveData(\d+)\.bin$", path)
    return int(m.group(1)) if m else None


def slot_files(save_dir):
    fs = glob.glob(os.path.join(expand(save_dir), "saveData*.bin"))
    return sorted((f for f in fs if _slot_of(f) is not None), key=_slot_of)


def scan(save_dir, list_path=None, log=print):
    """Return (template_path, template_slot, list_plain, list_block, free_slots, used_slots)."""
    kiv = need_kiv()
    save_dir = expand(save_dir)
    lpath = list_path or os.path.join(save_dir, "listData.bin")
    if not os.path.isfile(lpath):
        raise RuntimeError("No listData.bin in %s. Select the game's Saved folder." % save_dir)
    lblob = open(lpath, "rb").read()
    lplain, _ = pccodec.decode(kiv, lblob)
    tpl = tslot = None
    for p in slot_files(save_dir):
        try:
            pccodec.decode(kiv, open(p, "rb").read())
        except Exception:
            continue
        tpl, tslot = p, _slot_of(p)
        break
    if tpl is None:
        raise RuntimeError("No PC save found to use as a template. Make one save in the PC game first.")
    used = [_slot_of(p) for p in slot_files(save_dir)]
    free = [i for i in range(conv.list_count(lplain)) if i not in used]
    return tpl, tslot, lplain, len(lblob) // 2, free, used


def convert(psp_dirs, save_dir, out_dir, slots=None, log=print):
    """Convert each PSP folder into saveDataNN.bin in out_dir, plus an updated listData.bin.
    Returns the list of file names written to out_dir."""
    kiv = need_kiv()
    tpl, tslot, lplain, lblock, free, used = scan(save_dir)
    log("template (name IDs, PC-only area, thumbnail): %s" % os.path.basename(tpl))
    slots = list(slots) if slots else free[:len(psp_dirs)]
    if len(slots) < len(psp_dirs):
        raise RuntimeError("Not enough free save slots.")
    for s in slots:
        if s not in free:
            raise RuntimeError("Slot %d is not free." % s)
    tblob = open(tpl, "rb").read()
    tplain, _ = pccodec.decode(kiv, tblob)
    out_dir = expand(out_dir)
    os.makedirs(out_dir, exist_ok=True)
    files, expect = [], {}
    for f, s in zip(psp_dirs, slots):
        plain, ok, title = psp.read_folder(expand(f))
        if ok is False:
            raise RuntimeError("DATA.BIN in %s does not match the hash in PARAM.SFO: the file is damaged." % f)
        log("PSP hash check %s: %s" % ("passed" if ok else "skipped (no hash in PARAM.SFO)", os.path.basename(os.path.normpath(f))))
        now_ms = int(time.time() * 1000)
        game = conv.game_data(plain, tplain, s, now_ms)
        lplain = conv.list_entry(lplain, tslot, s, game, now_ms)
        name = "saveData%02d.bin" % s
        open(os.path.join(out_dir, name), "wb").write(pccodec.encode(kiv, game, len(tblob) // 2))
        files.append(name); expect[name] = game
        sm = conv.summary(game)
        log("slot %d <- %s: Lv %d, %.1f h %s" % (s, os.path.basename(os.path.normpath(f)), sm["level"], sm["play_h"],
                                                 ("(" + title + ")") if title else ""))
    open(os.path.join(out_dir, "listData.bin"), "wb").write(pccodec.encode(kiv, lplain, lblock))
    files.append("listData.bin"); expect["listData.bin"] = lplain
    # self-check: every output file must decode to what was written, with a good CRC and mirror
    for n in files:
        p, info = pccodec.decode(kiv, open(os.path.join(out_dir, n), "rb").read())
        if p != expect[n] or not info["crc_ok"] or not info["mirror_ok"]:
            raise RuntimeError("self-check failed for %s" % n)
    log("self-check passed: %s" % ", ".join(files))
    return files


def install(out_dir, save_dir, names, log=print):
    """Back up the whole Saved folder to a zip next to it, then copy the named files in."""
    save_dir, out_dir = expand(save_dir), expand(out_dir)
    if not os.path.isdir(save_dir):
        raise RuntimeError("Saved folder not found: %s" % save_dir)
    stamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    zpath = os.path.join(os.path.dirname(save_dir), "%s_backup_%s.zip" % (os.path.basename(save_dir), stamp))
    with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED) as z:
        for root, _, fs in os.walk(save_dir):
            for f in fs:
                p = os.path.join(root, f)
                z.write(p, os.path.relpath(p, os.path.dirname(save_dir)))
    log("backup: %s" % zpath)
    for n in names:
        shutil.copy2(os.path.join(out_dir, n), os.path.join(save_dir, n))
        log("installed %s" % n)
    return zpath
