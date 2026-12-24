# Space Adventure Cobra - The Psychogun Vol. 2 (PlayStation) — English Translation

An English fan translation of *PlayStation Comic: Space Adventure Cobra - The Psychogun Vol. 2*
(スペースアドベンチャー コブラ ザ・サイコガン Vol. 2, Sony Computer Entertainment, 1998, SCPS-19002) for the Sony
PlayStation, by **shadwolf-labs**. The game shows Buichi Terasawa's manga page by page and panel by panel, with sound,
music and movies. This volume has chapters 9 to 16, the second half of the story.

**Also known as:** PlayStation Comic: Cobra - The Psychogun Vol. 2. **Platform:** PlayStation (PS1 / PSX).

**Current version: 1.0.** Download it from [Releases](../../releases/latest).

## Screenshots

![The title screen](screenshots/title.png)
![A page with English balloons](screenshots/page.png)

![Dr. Utopia Moore](screenshots/page2.png)
![The encyclopedia](screenshots/cobra.png)

![The options](screenshots/option.png)
![The opening credit](screenshots/credit.png)

## Translated

- All 430 speech balloons of the eight chapters, lettered in English inside the balloons like a printed manga, and two animated ones
- The opening credit, the title screen (with a credit line) and the option screen
- Miss Madow's room: the list of names and all 16 encyclopedia pages
- The memory-card messages

Names: Cobra, Lady, Crystal Boy, the Pirate Guild, Dr. Utopia Moore, Miss Madow, Golden Dog, Count Cliff Bold, the Royal
sisters ...

## Patching

The game has two tracks. Apply the patch to **Track 1**; Track 2 and the `.cue` stay as they are.

| Your copy (Redump) | Patch |
|---|---|
| `PlayStation Comic - Space Adventure Cobra - The Psychogun Vol. 2 (Japan) (Track 1).bin` (SCPS-19002) | the `.xdelta` file from Releases |

Use [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher) or another xdelta patcher. Give the patched file the
name of the original Track 1 (or edit the `.cue` to match). The patch refuses a file that is not the right dump.

| Track 1 | Size | CRC32 | MD5 | SHA-1 |
|---|---|---|---|---|
| before (Redump) | 274,838,256 | DD59AC42 | f40ec614ab8c3e1ac53d0f4014b88a73 | 99cc2190a0d52c3af41eb22bfd22303bab6be0ec |
| after (English 1.0) | 274,838,256 | A74C4118 | 7e7384eae7215263bd3350324d11d1f2 | 4ae0527bf66b82dd7a5dba211fbb65954d1869a7 |

The patched game is meant to run on a real PlayStation; it was tested in PCSX-Redux and DuckStation.

Reports are welcome in [Issues](../../issues).

## Building from source

The tools in [`tools/`](tools/) rebuild the translation from your own copy of the game (Python 3, Pillow, numpy, openpyxl). No game
data is included in this repository. [`NOTES.md`](NOTES.md) describes the game's formats and the techniques used.

## Credits

Translation, tools and testing by shadwolf-labs. Font of the balloons: Comic Neue (SIL Open Font License).

*Space Adventure Cobra* © BUICHI TERASAWA / A-GIRL. Game © 1998 Sony Computer Entertainment Inc. This is an unofficial,
non-commercial fan project; you need your own copy of the game.
