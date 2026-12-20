# Contributing

## Rules for the converter

1. **Interpret, never reconstruct.** Every value of game progress in the output
   must come from the source save.
2. **No save-specific overrides.** A fix must be a general rule that applies to
   every save.
3. **Evidence first.** A field mapping comes from the PC code (`GameNative.dll`,
   the ported PSP code) and is checked against known values in a PSP save.
4. **Test in game.** A rule that changes a value needs an in-game test.

## Repository layout

| Path | Content |
|---|---|
| `aurora/core.py` | Jobs shared by the GUI and the CLI: keys, scan, convert, self-check, install with backup |
| `aurora/gui.py`, `aurora/cli.py` | Desktop app (tkinter) and command line |
| `aurora/convert.py` | PSP game data to PC game data, slot list entry |
| `aurora/keys.py` | Finds the save keys in your install (SHA-256 checked) |
| `aurora/pccodec.py`, `aurora/crypto.py` | PC container, CRC32, AES and CMAC |
| `aurora/psp.py` | PSP `DATA.BIN` decryption and `PARAM.SFO` hash check |
| `docs/` | Release notes and the Steam guide |

## How to find a bad field

Make test saves that take one half of the game data from the converted save
and the other half from a native PC save. The half that keeps the fault holds
the bad field. Divide again until one field is left. Use `python -m aurora.cli decrypt-pc` and
`encrypt-pc` to make these test files.
