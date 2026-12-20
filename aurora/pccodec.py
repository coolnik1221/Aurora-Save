"""PC save container: two identical copies of [32-byte header + AES-128-CBC data + zero pad].

Header: u32 1, u32 encSize, u32 crc, u32 0x20, then 16 zero bytes.
CRC: reflected CRC32, polynomial 0x10215681, init 0xFFFFFFFF, final NOT, over the ciphertext.
"""
import struct

from .crypto import aes_cbc_decrypt, aes_cbc_encrypt

HEADER_SIZE = 0x20


def _crc_table():
    t = []
    for i in range(256):
        c = i
        for _ in range(8):
            c = (c >> 1) ^ 0x10215681 if c & 1 else c >> 1
        t.append(c)
    return t


_T = _crc_table()


def crc(data):
    c = 0xFFFFFFFF
    for x in data:
        c = (c >> 8) ^ _T[(c ^ x) & 0xFF]
    return c ^ 0xFFFFFFFF


def decode(kiv, blob):
    """Return (plaintext, info). Uses the main copy; checks the backup copy too."""
    ver, size, c, hsize = struct.unpack_from("<4I", blob)
    if ver != 1 or hsize != HEADER_SIZE:
        raise ValueError("not a Tales of Eternia Remastered save container")
    ct = blob[HEADER_SIZE:HEADER_SIZE + size]
    half = len(blob) // 2
    info = {"version": ver, "enc_size": size, "crc": c, "crc_ok": crc(ct) == c,
            "block": half, "mirror_ok": blob[:half] == blob[half:]}
    return aes_cbc_decrypt(kiv[0], kiv[1], ct), info


def encode(kiv, plain, block_size):
    ct = aes_cbc_encrypt(kiv[0], kiv[1], plain)
    blk = struct.pack("<4I", 1, len(ct), crc(ct), HEADER_SIZE) + bytes(16) + ct
    if len(blk) > block_size:
        raise ValueError("data does not fit the block size")
    blk += bytes(block_size - len(blk))
    return blk + blk
