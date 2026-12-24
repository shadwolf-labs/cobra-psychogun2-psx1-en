# Survey scripts (2026-12-22)

Quick, throw-away scripts used for the first look at the disc from the Claude app. Kept so the findings in
NOTES.md can be re-checked; replace them with proper tools. Run with `python -X utf8 -I`.
- isols.py DISC               list ISO9660 files (.iso, or .bin MODE2/2352 track 1)
- isocat.py DISC LBA SIZE OUT  copy one file out by sector + size
- binscan.py DISC [EXT ...]    Shift-JIS density per file (skips movie/audio files)
- sj.py FILE [N]              print runs of plain Shift-JIS text in a file
- chdmeta.py FILE.chd ...     print a CHD's header hashes and track list (no decompression)
