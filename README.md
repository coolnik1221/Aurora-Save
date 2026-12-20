# Aurora: Tales of Eternia save converter, PSP to PC Remastered

Aurora (repository: Aurora-Save) converts a PSP save into files that you can
drop into the PC port's save folder. Aurora is for Tales of Eternia only. Each
other game port is a separate program in its own repository (Tales of Graces f:
[Protos](https://github.com/coolnik1221/Protos), Tales of Xillia:
[Spyrite](https://github.com/coolnik1221/Spyrite)).

| Game | Status |
|---|---|
| Tales of Eternia (PSP, ULES00176) to Tales of Eternia Remastered (PC) | **Works.** Tested in game with the author's two EU PSP saves: the PC slots match the saves in PPSSPP, and the load menu shows the correct play time. Other story points and battles are not fully tested yet. |
| Tales of Eternia (PS1, SLPS-03050 / SLUS-01355 "Tales of Destiny II") | **Not supported.** See [6. Possible PS1 converter](#6-possible-ps1-converter). |

## Testers wanted

Aurora is in **public testing**. Every save is different. Each report helps
to find the fields that a save at another story point uses.

Please convert your save, play it for a while (menus, battles, area changes,
quests), and then open an issue with the **Save test report** template. Reports
of saves that **work** are useful too.

## 1. Quick start (Windows)

**Option A, standalone program (no Python needed to run it).** Start
`Aurora.exe` from the release. If the release has no exe, double-click
`build_exe.bat` once. It uses your Python 3.7+ only to build `dist\Aurora.exe`
(PyInstaller, about a minute). Aurora writes `local\` (your keys) and
`output\` next to itself.

**Option B, from source.** Double-click `run_gui.bat`. It picks one Python 3.7+
with tkinter (the `py` launcher first) and prints which one. `cryptography` is
optional: without it a built-in AES is used.

In the window:
   1. **PC Saved folder**: found automatically
      (`%LOCALAPPDATA%\BANDAI NAMCO Entertainment\Tales of Eternia Remastered\Saved`).
      Click **Scan** to see the free slots. Make at least one save on PC first.
      It is used as the template for the PC-only data.
   2. **PC game folder**, then **Extract keys**. The save keys are read from
      your own install. They are not included with the tool.
   3. **PSP save folders**: add one or more PSP save folders (for example
      `ULES00176-000`, with `DATA.BIN` and `PARAM.SFO`). Get them from a real
      PSP (`PSP\SAVEDATA` on the Memory Stick) or from PPSSPP
      (`memstick\PSP\SAVEDATA`). A PSP save does **not** need to be decrypted
      first. Aurora does that and checks the hash in `PARAM.SFO`.
   4. **Convert**. Each save goes into the next free slot. The files go to the
      output folder, and the tool decodes them again to check them.
   5. Optional: **Install**. This makes a zip backup of the whole `Saved` folder
      first, then copies the files in. Close the game before you install.

Then load the new slot in game and save once. This refreshes the slot
information in the load menu.

Turn Steam Cloud off for the game while you test. Otherwise Steam can put the
old files back.

Command line equivalent:
```
python -m aurora.cli extract-keys --game-dir "<PC install>"
python -m aurora.cli convert <PSP save folder> [<more>] --save-dir "<Saved>" --out output [--slot 4] [--install]
```
Other commands: `info`, `decrypt-pc`, `encrypt-pc`, `decrypt-psp`
(see `python -m aurora.cli -h`).

## 2. Rule: interpret, never reconstruct

Every value of game progress in the output comes from **your PSP file**. The
converter never types in a game value.

| Output part | Source |
|---|---|
| Game data `0x0000-0x12D3` (party, items, story, map state) | Your PSP `DATA.BIN`, same offsets |
| Character name fields | Your PC template. The PC stores text IDs where the PSP stores ASCII names. |
| PC-only data `0x12D4-0x17FF`, thumbnail | Your PC template |
| Slot index (`0x1404`), save time (`0x1405`) | Written by the converter (PC-only metadata, not game progress) |
| Slot list entry (play time, level, location) | Read back from the converted data |

## 3. How the Eternia map was built

1. **Decompiled loader**: the PC game is Unity (Mono) with `GameNative.dll`,
   which is the ported Japanese PSP code (ULJS00015). The save container,
   cipher and checksum come from that code.
2. **PSP layout**: the decrypted PSP `DATA.BIN` (4,820 B) uses the same offsets
   as the PC game data. Character records start at `0x150` with a stride of
   `0xD0` on both platforms. Known values (Gald, levels) were checked.
3. **In-game test** with the author's saves.

Level of reconstruction (see `docs/RELEASE_NOTES.md`):

| Part | Level | Notes |
|---|---|---|
| Game data | **1 to 2** | Same layout, same byte order. Only the container, cipher and checksum change. |
| Name fields | small **2** rule | ASCII on PSP, text IDs on PC. Taken from the template. |
| PC-only data, thumbnail | template | From your own PC save. They hold no game progress. |

## 4. Facts: Tales of Eternia

| Item | Value |
|---|---|
| PC save folder | `%LOCALAPPDATA%\BANDAI NAMCO Entertainment\Tales of Eternia Remastered\Saved` |
| Files | `saveDataNN.bin` (slot NN), `listData.bin` (slot list), `systemSaveData.bin` |
| Container | Two identical copies (main and backup). Each copy: 32-byte header `u32 1, u32 encSize, u32 crc, u32 0x20` + 16 zero bytes, then the ciphertext, then zero padding |
| Cipher | AES-128-CBC, PKCS7. Key and IV = PBKDF2-HMAC-SHA1(password XOR mask, salt, 1000), bytes 0-15 and 16-31. Password, mask and salt are in the install (`extract-keys`) |
| Checksum | Reflected CRC32, $P = \mathtt{0x10215681}$, $c_0 = \mathtt{0xFFFFFFFF}$, $\text{crc} = \lnot c_n$, over the ciphertext |
| Slot plaintext | `0x61800` B: `0x0000-0x17FF` game data, `0x1800+` PNG thumbnail (512x256) |
| List file | `0x2C`-byte header (21 entries), then `0x80` B per slot |
| PSP DATA.BIN | sceChnnlsv mode 1 (no game key). The hash in `PARAM.SFO` is an AES-CMAC (KIRK key 3) |
| Play time | u32 frames at `0x10`, the same unit on PSP and PC (confirmed in game) |

## 5. Layout

```
aurora/
  core.py      jobs shared by CLI and GUI (keys, scan, convert + self-check, install with backup)
  gui.py       desktop app (tkinter)
  cli.py       command line
  convert.py   PSP game data -> PC game data, slot list entry (all field offsets)
  keys.py      finds the save password, salt and mask in your install (hash-checked)
  pccodec.py   PC container (two copies, header, custom CRC32, AES)
  psp.py       PSP DATA.BIN decryption (sceChnnlsv mode 1) and PARAM.SFO hash check
  crypto.py    AES-CBC, AES-ECB, AES-CMAC (cryptography, or built-in pure Python)
docs/          release notes and the Steam guide
local/         keys extracted from YOUR install (never shipped)
```

## 6. Possible PS1 converter

The PC Remastered version is a port of the **PSP** version, not of the PS1
original. A PS1 save (Japan SLPS-03050, North America SLUS-01355 as
*Tales of Destiny II*) is therefore not supported now.

What a PS1 converter would need:

1. **A PS1 save to study.** Memory card images (`.mcr`, `.mcd`, `.srm`) or
   single-save exports (`.mcs`) from an emulator or a real card. Nobody has
   given one yet.
2. **A comparison with the PSP layout.** The PSP version is a remake of the PS1
   game with changes, so the PS1 layout can be different.
   - If the PS1 game data uses the PSP offsets: Level 1 to 2. The converter can
     reuse the PSP path (PS1 save, then PSP layout, then PC).
   - If the layout or flag order is different: Level 3. Each field must be
     decoded and written in the PSP form.
3. **The North American text.** *Tales of Destiny II* stores English names and
   may differ from the Japanese release. The PC name fields use text IDs, so the
   names themselves do not matter.

If you have a PS1 save and want to help, open an issue and attach it.

## License

MIT. See `LICENSE`.
