"""Aurora: convert a Tales of Eternia PSP save into Tales of Eternia Remastered (PC) save files.

Layers:
  1. PSP input  - save folder (DATA.BIN, PARAM.SFO). No decryption tool needed: psp.py decrypts
                  DATA.BIN (sceChnnlsv mode 1) and checks the hash in PARAM.SFO.
  2. Converter  - convert.py copies the PSP game data to the same offsets in the PC game data.
  3. PC codec   - AES-128-CBC with a PBKDF2 key, custom CRC32, two copies. The password, salt
                  and mask are read from YOUR install (keys.py).
  4. Template   - a real PC save supplies the name text IDs, the PC-only area and the thumbnail.
"""
__version__ = "1.0.0"
