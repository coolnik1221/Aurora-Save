"""PSP savedata: DATA.BIN with sceChnnlsv mode 1 (no per-game key), hash in PARAM.SFO.

The KIRK keys 3, 4 and 0x53 below are public PSP system keys (for example in
PPSSPP's libkirk). They are not game keys, and the PC install does not hold them.
"""
import os, struct

from .crypto import aes_ecb, aes_cmac

KIRK_KEY = {
    3: bytes.fromhex("9802c4e6ec9e9e2ffc634ce42fbb4668"),
    4: bytes.fromhex("99244cd258f51bcbb0619ca73830075f"),
    0x53: bytes.fromhex("affe8eb13dd17ed80a61241c959256b6"),
}


def _xor(a, b):
    return bytes(x ^ y for x, y in zip(a, b))


def _keystream(iv16, nblocks):
    sp16 = aes_ecb(KIRK_KEY[4], iv16, False)
    ctr = b"".join(sp16[:12] + struct.pack("<I", j + 1) for j in range(nblocks))
    dec = aes_ecb(KIRK_KEY[0x53], ctr, False)
    return _xor(dec, bytes(16) + ctr[:-16])


def decrypt(blob):
    """Return (plaintext, cmac)."""
    al = (len(blob) + 15) // 16 * 16
    buf = blob + bytes(al - len(blob))
    plain = _xor(buf[16:], _keystream(buf[:16], (al - 16) // 16))[: len(blob) - 16]
    return plain, aes_cmac(KIRK_KEY[3], buf)


def sfo_file_hash(sfo, name=b"DATA.BIN"):
    i = sfo.find(name + b"\0")
    return sfo[i + 13:i + 29] if i >= 0 else None


def sfo_title(sfo):
    """SAVEDATA_DETAIL / TITLE strings, best effort (for the log)."""
    try:
        key_off, data_off, n = struct.unpack_from("<III", sfo, 8)
        out = {}
        for i in range(n):
            ko, fmt, ln, mx, do = struct.unpack_from("<HHIII", sfo, 20 + 16 * i)
            k = sfo[key_off + ko:sfo.index(b"\0", key_off + ko)].decode()
            if fmt == 0x0204:
                out[k] = sfo[data_off + do:data_off + do + ln].rstrip(b"\0").decode("utf-8", "replace")
        return out.get("SAVEDATA_TITLE") or out.get("TITLE") or ""
    except Exception:
        return ""


def read_folder(path):
    """Return (plaintext, hash_ok, title). hash_ok is None when PARAM.SFO has no hash."""
    dpath = os.path.join(path, "DATA.BIN")
    if not os.path.isfile(dpath):
        raise RuntimeError("DATA.BIN is missing in %s. Select a PSP save folder such as ULES00176-000." % path)
    plain, mac = decrypt(open(dpath, "rb").read())
    sfo_path = os.path.join(path, "PARAM.SFO")
    ok, title = None, ""
    if os.path.isfile(sfo_path):
        sfo = open(sfo_path, "rb").read()
        exp = sfo_file_hash(sfo)
        ok = (exp == mac) if exp else None
        title = sfo_title(sfo)
    return plain, ok, title
