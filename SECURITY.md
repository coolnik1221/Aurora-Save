# Security and safety

## What Aurora does on your computer

- It **reads** your PSP save folders, your PC `Saved` folder and, when you
  click **Extract keys**, the `.dll` files in the game's install folder.
- It **writes** only to its own folders: `local/` (your keys) and the output
  folder that you select.
- It writes into the `Saved` folder **only** when you click **Install**. Before
  it copies a file, it makes a zip backup of the whole `Saved` folder.
- It makes **no network connections**. It has no telemetry and no auto-update.
- It runs no downloaded code. The only optional dependency is `cryptography`
  (faster AES). Without it, a pure-Python AES in `aurora/crypto.py` is used.

## What is not in this repository

- **No PC encryption keys.** The PC save password, salt and XOR mask are read
  from your own install at run time and stored in `local/`, which
  `.gitignore` excludes. `aurora/keys.py` holds only SHA-256 hashes of them, to check
  what it finds. Do not commit or share `local/`.
- **No game code and no game files.** The source contains only offsets, sizes
  and field facts about the save layout.
- **No save files.** `*.bin`, `*.BIN`, `*.SFO`, `*.PNG` and memory card images
  are excluded.

One exception: the PSP KIRK keys 3, 4 and 0x53 are in `aurora/psp.py`. They are
public PSP system keys (for example in PPSSPP's `libkirk`), not game keys, and
the PC install does not contain them.

## How to check the script yourself

1. Read `aurora/core.py` (all file operations), `aurora/keys.py` and `aurora/crypto.py`.
2. Search the source for network use: `grep -rn "socket\|urllib\|http\|requests" aurora`
   must find nothing.
3. Build the exe yourself with `build_exe.bat` instead of using a downloaded exe.
4. If a release has an exe, compare its SHA-256 with the value in the release notes.

## Report a problem

Open an issue. Do not attach anything from `local/`, and do not attach a save
that has personal data in it.
