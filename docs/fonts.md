# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| none: `tools/font.py` | the build cuts them from the game's own 12 px font (`DATA/PARTS.BPE` entry 1) on the player's disc image; `DRAWN` in that file is drawn for this project | the game's own letters, no third-party font | about 2 KB of rearranged glyphs in the patch | all proportional English text | cropped to their ink; digits 1 and 4 and most punctuation redrawn |
| `fonts/AbrilFatface-Regular.ttf` | github.com/google/fonts, `ofl/abrilfatface`, fetched 2026-12-23 | SIL OFL 1.1, `fonts/licenses/AbrilFatface-OFL.txt` | yes: only pictures drawn with it ship | chapter cards, To Be Continued | none |
| `fonts/RussoOne-Regular.ttf` | github.com/google/fonts, `ofl/russoone`, fetched 2026-12-23 | SIL OFL 1.1, `fonts/licenses/RussoOne-OFL.txt` | yes: only pictures drawn with it ship | Back Guiner logo | slanted when drawn |
| `fonts/LiberationSans-Bold.ttf`, `LiberationSans-Regular.ttf` | Liberation Fonts 2.1.5 | SIL OFL 1.1, `fonts/licenses/Liberation-OFL.txt` | yes: only pictures drawn with it ship | logo subtitles, publisher name, movie cards | none |
