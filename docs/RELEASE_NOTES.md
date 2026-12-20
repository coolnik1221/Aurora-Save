# Aurora 1.0: Tales of Eternia, PSP to PC Remastered

Aurora converts a PSP save of *Tales of Eternia* (ULES00176, ULJS00015)
into save files for *Tales of Eternia Remastered* on PC (Steam). You copy the
output files into the PC save folder and load them in the game.

Aurora is for Tales of Eternia only. Ports for other games are separate
programs in their own repositories (Tales of Graces f: Protos, Tales of
Xillia: Spyrite).

## Testers wanted

Aurora is in **public testing**. Please convert your save, play it for a
while (menus, battles, area changes, quests), and then open an issue with the
**Save test report** template. Reports of saves that **work** are useful too.

## What the converter does

0. **Extract keys** (one time) finds the PC save keys in your own install. The
   tool does not include them. It checks each key against a SHA-256 hash.
1. It reads your PSP save folder (`DATA.BIN`, `PARAM.SFO`) and decrypts
   `DATA.BIN` (sceChnnlsv mode 1, no game key). It checks the hash in
   `PARAM.SFO`.
2. It copies the PSP game data to the same offsets in the PC game data.
3. It takes the name fields (text IDs on PC), the PC-only data and the
   thumbnail from one of your own PC saves.
4. It writes each save into the next free slot and updates `listData.bin`.
5. It decodes all output files again and checks them before you install them.
6. **Install** (optional) makes a zip backup of the `Saved` folder, then copies the files in.

## Level of reconstruction

| Level | Name | What is different between the platforms | What the converter must do |
|---|---|---|---|
| 1 | Byte swap | Nothing in the layout. Only byte order, checksum and encryption. | Swap each field with its correct width. |
| 2 | Translation | The same fields exist, but blocks are moved or resized. | Copy each block to its new place and swap it. |
| 3 | Reconstruction | The layout or the flag order is different. | Decode the meaning of the data and write the PC form. |

Where Eternia is on this chart:

| Part | Level | Notes |
|---|---|---|
| Game data | **1** | The PC runs the ported PSP code. Same layout, same offsets, same byte order (both little-endian). Only the container, cipher and checksum change. |
| Name fields | small **2** rule | PSP ASCII names; PC text IDs. Taken from the template. |
| Slot list entry | **2** | Built from the converted data (play time, level, location). |
| PC-only data, thumbnail | template | From your own PC save. They hold no game progress. |

Rule: **interpret, never reconstruct.** Every value of game progress comes from
your PSP file.

## Tested with

| Save | Content | Result on PC |
|---|---|---|
| Author's PSP slot 000 | Reid Lv 68, 33 h | Works: matches the save in PPSSPP, correct play time in the load menu |
| Author's PSP slot 001 | Lv 69, 33.6 h | Works: same checks |

## Known limits

- Only two late-game saves of the EU version (ULES00176) were tested. The Japanese
  version (ULJS00015) should work, but it is not tested. Saves at other story
  points need tests.
- Battles are not fully tested.
- Battles: not fully tested.
- In the slot list entry, the location field (`+0x38`) is a best guess. The
  fields at `+0x14`, `+0x1C` and `+0x24` come from the template. If the load
  menu shows wrong data, save once in game to refresh it.
- PS1 saves are not supported. See the README, section 6.

## Files

The release has the source zip. Build the exe yourself with `build_exe.bat`,
or use `Aurora.exe` if the release has one (check its SHA-256 below).
