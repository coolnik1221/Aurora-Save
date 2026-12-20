"""PSP game data -> PC game data. Same layout, same offsets, same byte order.

Rule: interpret, never reconstruct. Every value of game progress comes from the PSP file.
"""
import struct

GAME_DATA_SIZE = 0x1800   # PC game data area; the PNG thumbnail follows
REC_BASE, REC_STRIDE, REC_COUNT = 0x150, 0xD0, 11   # character records
REC_NAME_OFF, REC_NAME_LEN = 0x20, 0x28              # PSP: ASCII name + surname; PC: text IDs
SUM_BASE, SUM_STRIDE, SUM_COUNT = 0x28, 0x28, 6      # party summary at file start
SUM_NAME_OFF, SUM_NAME_LEN = 0x0C, 0x14              # PSP: ASCII name; PC: zero
PC_META_SLOT = 0x1404      # u8 slot index (PC only)
PC_META_TIME = 0x1405      # u64 save time, ms since Unix epoch (PC only)
LIST_HDR, LIST_STRIDE = 0x2C, 0x80


def game_data(psp_plain, template_plain, slot, now_ms):
    if len(psp_plain) > GAME_DATA_SIZE:
        raise ValueError("PSP data is larger than the PC game data area")
    out = bytearray(template_plain)
    out[:len(psp_plain)] = psp_plain
    # The PC keeps text IDs where the PSP stores ASCII names: take them from the template.
    for i in range(REC_COUNT):
        o = REC_BASE + i * REC_STRIDE + REC_NAME_OFF
        out[o:o + REC_NAME_LEN] = template_plain[o:o + REC_NAME_LEN]
    for i in range(SUM_COUNT):
        o = SUM_BASE + i * SUM_STRIDE + SUM_NAME_OFF
        out[o:o + SUM_NAME_LEN] = bytes(SUM_NAME_LEN)
    out[PC_META_SLOT] = slot & 0xFF
    out[PC_META_TIME:PC_META_TIME + 8] = struct.pack("<Q", now_ms)
    return bytes(out)


def list_count(list_plain):
    return struct.unpack_from("<I", list_plain, 0)[0]


def list_entry(list_plain, template_slot, slot, game, now_ms):
    lst = bytearray(list_plain)
    if slot >= list_count(lst):
        raise ValueError("listData has %d entries; slot %d is out of range" % (list_count(lst), slot))
    src = LIST_HDR + template_slot * LIST_STRIDE
    dst = LIST_HDR + slot * LIST_STRIDE
    e = bytearray(lst[src:src + LIST_STRIDE])
    struct.pack_into("<I", e, 0x00, struct.unpack_from("<I", game, 0x10)[0])   # play time (frames)
    struct.pack_into("<Q", e, 0x08, now_ms)                                    # save time
    struct.pack_into("<I", e, 0x20, struct.unpack_from("<H", game, 0x2A)[0])   # lead level
    struct.pack_into("<I", e, 0x38, struct.unpack_from("<H", game, 0x0A)[0])   # location id
    lst[dst:dst + LIST_STRIDE] = e
    return bytes(lst)


def summary(game):
    return {"play_h": struct.unpack_from("<I", game, 0x10)[0] / 60 / 3600,
            "level": struct.unpack_from("<H", game, 0x2A)[0]}
