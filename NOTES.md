# Technical notes - PlayStation Comic: Cobra - The Psychogun Vol. 2 (PS1, SCPS-19002)

First survey 2026-12-22 (from the Claude app, scripts in tools/survey/).

## Disc
- Track 1 MODE2/2352 data, volume SCPS_19002; Track 2 CD audio (42,789,936 bytes - identical size on
  Vol. 1, Vol. 2 and Galaxy Nights: md5 identical to Vol. 1's). **Exact Redump match** (checked
  2026-12-23): Track 1 = 274,838,256 bytes, CRC32 DD59AC42, md5 f40ec614ab8c3e1ac53d0f4014b88a73,
  sha1 99cc2190a0d52c3af41eb22bfd22303bab6be0ec.
- Root files: SCPS_190.02 (4 KB boot), DGMENU.EXE (menu program), DEGMAN.EXE (the comic player), SYSTEM.CNF,
  ANM.APK, CHARGRP.NPK (~0.8 MB character graphics), TIM.LPK (~0.27 MB pictures), CONFIGW.VB, SYS.VB/VH,
  V2_OPEN.STR, SP.STR, V2_E.STR (ending),
  8 chapters VOL_2_1 ... VOL_2_8: .LDT (15-23 MB each = the pages/panels, voice probably interleaved) +
  .LTP (80-140 KB = per-page timeline/commands: first words 0x1041, 0x1021, 0x100F ... records), DUMMY3M.DA
  (= CD audio Track 2, NOT free room; files are rebuilt in place).

## Text
- Japanese text as text only in the two programs (memory-card messages, tools/programs.py; the save title is "ＣＯＢＲＡ　Ｖｏｌ．２"): the dialogue
  is **in the manga page pictures** (speech balloons) and **spoken** by the voice cast.
- So the translation is mainly picture work: every balloon on every page/panel (8 chapters), plus menus and
  the movies' speech (subtitles).

## Engine: same as Vol. 1
Formats, compression, balloons, encyclopedia, name bar: read NOTES.md of [Vol. 1](https://github.com/shadwolf-labs/cobra-psychogun1-psx1-en) ("Formats", "Programs"); all of it holds
here. What is different on this disc:
- 187 pages, 780 panels, 430 balloons (tools/pages.py, tools/balloons.py). Our eight chapters are titled "Chapter 9" to "Chapter 16"
  in the game. Counted through the whole book they start at 1, 26, 50, 73, 97, 120, 143, 167; last page 187.
- The code is the same but moved: the start-page instruction (move s0,v0) is at **0x8001F728** in DEGMAN.EXE (0x8001F858 on Vol. 1);
  other DEGMAN addresses are probably 0x130 lower too.
- Three panels (chapter-record 2-675, 4-2176, 5-810) unpack to 596,500 bytes instead of the 598,016 the record says: the original's own.
- **Two animated balloons** are not balloon records but LOAD_TEX 0x1019 + LOAD_ANM 0x101a: 5-05 (record 545, the message Cobra taps on
  Lady's hand, 12 letters appearing one by one over an empty box) and 6-21 (record 2237, a shrinking "Cobra!"). insert.py place().
  All 52 such sheets were looked at (captures/fx.png): no others, and no place captions on this disc.
- Name bar sprites in ANM.APK (8024 bytes): offsets in tools/menus.py; the Cosmic Egg's (0x186c) is placed differently.
- Movies: V2_OPEN (logo), SP (birth of the galaxy, page 8-17), V2_E (ending, 640x240, credits already in English): no Japanese in the picture, so the
  .STR files are untouched and there is no caption code.
- Opening credit 原作 寺沢武一 (power-on, after "GTV", before V2_OPEN): a still picture, NOT part of the movie. DGMENU.EXE holds three packed
  512x240 16-colour pictures (Sony, GTV, credit); table of offset/size at file 0x40e58, credit stream at 0x4523a, 8534 bytes. tools/programs.py
  draws the English one, packs it into the same room and writes its new length in the table. Vol. 1 has the same picture (table 0x40db8).
- No Japanese lettering found inside the art (all 187 pages looked at twice, second time 480 dots wide: work/bigpages.py).

## Rebuilding
- tools/insert.py [N..] (balloons, script/balloons.tsv), tools/menus.py (script/menus.json), tools/programs.py (memory-card messages)
  -> work/new; tools/build_disc.py NAME -> test_NAME/; tools/check_pack.py work/disc work/new (independent unpacker: lists changed panels);
  tools/export_script.py -> spreadsheet; tools/release.py VERSION -> work/release/ (patch, checked by applying it).
- Japanese text is in script/ja/ (not for git).

## Emulator
- PCSX-Redux: `YM_REDUX_ARGS=-dynarec`, `--bios us`; CIRCLE = confirm / next panel. work/title.sstate = just before the title,
  work/room.sstate = Miss Madow's room (states already hold the pictures of the disc they were made with: menus must be tested from a fresh one).
- tools/playthrough.py DISC OUT FIRST-LAST...: plays any pages; about 6 pages per part, 4-6 parts at a time.
- Memory card in Redux: the folder OUT/cfg must exist before the run, otherwise the game sees no card.
- START opens the game's menu only when the panel has finished moving.
- Own DuckStation copy in work/ds (L = Circle), with a card holding saves at pages 101, 140 and 184.
- The coloured strip at the right for a moment during "LOADING..." is the original game's own (same on the Japanese disc).

## Related English work
- None found.
- Speech: three Whisper models on 470 page sounds + 3 movies share no sentence, only laughs/cries: nothing to subtitle.
