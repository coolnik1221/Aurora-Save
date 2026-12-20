"""Find the PC save keys in YOUR install. Nothing is shipped with the tool.

The PC save password, salt and XOR mask are constants in the game's .dll files
(GameNative.dll and the Mono assemblies). This module holds only their SHA-256
hashes. It scans the .dll files of your install and keeps each string or 16-byte
block whose hash matches.
"""
import hashlib, os, re

KEY_SHA256 = {
    "password": "167ee06f7a657a2b765d7c1a4a767976c0bdf0f407361a98762e54c6c88fe877",
    "salt": "125b4275760933521a196c86176052e0d47b8537ddeb8ace72364e965a95f0a4",
    "mask": "3d09e7a2cc970b73e8bbcae2178b0fbc06e3acf8f98d7f4151efa7527569169e",
}
KEY_LEN = {"password": 16, "salt": 10, "mask": 16}
ITERATIONS = 1000


def _sha(b):
    return hashlib.sha256(b).hexdigest()


def _strings(data, min_len=8, max_len=64):
    """ASCII and UTF-16LE printable strings in a binary."""
    for m in re.finditer(rb"[\x20-\x7e]{%d,%d}" % (min_len, max_len), data):
        yield m.group()
    for m in re.finditer(rb"(?:[\x20-\x7e]\x00){%d,%d}" % (min_len, max_len), data):
        yield m.group().decode("utf-16-le").encode("ascii")


def _find_strings(data, want):
    found = {}
    for st in _strings(data):
        for name in want:
            n = KEY_LEN[name]
            if name in found or len(st) < n:
                continue
            for i in range(len(st) - n + 1):       # the key can sit inside a longer string
                if _sha(st[i:i + n]) == KEY_SHA256[name]:
                    found[name] = st[i:i + n].decode("ascii")
                    break
    return found


def _find_mask(data):
    h, mv, sha = KEY_SHA256["mask"], memoryview(data), hashlib.sha256
    for i in range(len(data) - 15):
        if sha(mv[i:i + 16]).hexdigest() == h:
            return bytes(mv[i:i + 16])
    return None


def _dll_files(game_dir):
    files = [os.path.join(r, n) for r, _, ns in os.walk(game_dir) for n in ns if n.lower().endswith(".dll")]

    def rank(f):
        b = os.path.basename(f).lower()
        return (0 if b.startswith("assembly-csharp") else 1 if b == "gamenative.dll" else 2, os.path.getsize(f))
    return sorted(files, key=rank)


def find_keys(game_dir, log=print):
    files = _dll_files(game_dir)
    if not files:
        raise RuntimeError("No .dll files in %s. Select the Tales of Eternia Remastered install folder." % game_dir)
    keys = {}
    for f in files:
        data = open(f, "rb").read()
        rel = os.path.relpath(f, game_dir)
        need = [k for k in ("password", "salt") if k not in keys]
        if need:
            for k, v in _find_strings(data, need).items():
                keys[k] = v
                log("found %s in %s" % (k, rel))
        if "mask" not in keys:
            m = _find_mask(data)
            if m:
                keys["mask"] = m.hex()
                log("found mask in %s" % rel)
        if len(keys) == 3:
            return keys
    missing = [k for k in ("password", "salt", "mask") if k not in keys]
    raise RuntimeError("Not found in this install: %s. Is the game folder correct?" % ", ".join(missing))


def check(keys):
    return (_sha(keys["password"].encode()) == KEY_SHA256["password"]
            and _sha(keys["salt"].encode()) == KEY_SHA256["salt"]
            and _sha(bytes.fromhex(keys["mask"])) == KEY_SHA256["mask"])


def derive(keys):
    """(key, iv) for the PC save container."""
    mask = bytes.fromhex(keys["mask"])
    b = bytearray(keys["password"].encode("utf-8"))
    for i in range(min(len(mask), len(b))):
        b[i] ^= mask[i]
    pw = b.decode("utf-8", "replace").encode("utf-8")   # matches the .NET GetString/GetBytes round trip
    d = hashlib.pbkdf2_hmac("sha1", pw, keys["salt"].encode("utf-8"), ITERATIONS, 32)
    return d[:16], d[16:]
