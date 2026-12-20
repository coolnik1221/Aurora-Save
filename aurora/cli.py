"""Command line.  python -m aurora.cli --help"""
import argparse, sys

from . import core, pccodec, psp, __version__


def main(argv=None):
    ap = argparse.ArgumentParser(prog="aurora", description="Aurora %s: Tales of Eternia PSP save -> PC Remastered" % __version__)
    sub = ap.add_subparsers(dest="cmd", required=True)
    k = sub.add_parser("extract-keys", help="read the save keys from your own PC install")
    k.add_argument("--game-dir", default=core.guess_install(), help="Tales of Eternia Remastered install folder")
    c = sub.add_parser("convert", help="convert PSP save folders")
    c.add_argument("psp", nargs="+", help="PSP save folder(s) with DATA.BIN and PARAM.SFO, e.g. ULES00176-000")
    c.add_argument("--save-dir", default=core.guess_save_dir(), help="PC Saved folder (has listData.bin)")
    c.add_argument("--slot", type=int, action="append", help="target slot NN of saveDataNN.bin (repeat for more saves)")
    c.add_argument("--out", default="output", help="output folder")
    c.add_argument("--install", action="store_true", help="also back up the Saved folder and copy the files in")
    i = sub.add_parser("info", help="show the header and checksum state of a PC save file")
    i.add_argument("file")
    d = sub.add_parser("decrypt-pc", help="decrypt a PC save file")
    d.add_argument("file"); d.add_argument("out")
    e = sub.add_parser("encrypt-pc", help="encrypt plaintext with the container size of a template")
    e.add_argument("plain"); e.add_argument("template"); e.add_argument("out")
    p = sub.add_parser("decrypt-psp", help="decrypt a PSP DATA.BIN (checks the hash in PARAM.SFO)")
    p.add_argument("psp_dir"); p.add_argument("out")
    a = ap.parse_args(argv)
    try:
        if a.cmd == "extract-keys":
            if not a.game_dir:
                raise RuntimeError("Give --game-dir (the Tales of Eternia Remastered install folder).")
            core.extract_keys(a.game_dir)
        elif a.cmd == "convert":
            if not a.save_dir:
                raise RuntimeError("Give --save-dir (the game's Saved folder).")
            files = core.convert(a.psp, a.save_dir, a.out, a.slot)
            if a.install:
                core.install(a.out, a.save_dir, files)
        elif a.cmd == "info":
            _, info = pccodec.decode(core.need_kiv(), open(a.file, "rb").read())
            for n, v in info.items():
                print("%-10s: %s" % (n, hex(v) if isinstance(v, int) and not isinstance(v, bool) else v))
        elif a.cmd == "decrypt-pc":
            pl, info = pccodec.decode(core.need_kiv(), open(a.file, "rb").read())
            open(a.out, "wb").write(pl)
            print("wrote %d bytes (crc ok: %s)" % (len(pl), info["crc_ok"]))
        elif a.cmd == "encrypt-pc":
            t = open(a.template, "rb").read()
            open(a.out, "wb").write(pccodec.encode(core.need_kiv(), open(a.plain, "rb").read(), len(t) // 2))
            print("done")
        elif a.cmd == "decrypt-psp":
            pl, ok, _ = psp.read_folder(a.psp_dir)
            open(a.out, "wb").write(pl)
            print("wrote %d bytes (PARAM.SFO hash ok: %s)" % (len(pl), ok))
    except RuntimeError as e:
        sys.exit("ERROR: %s" % e)


if __name__ == "__main__":
    main()
