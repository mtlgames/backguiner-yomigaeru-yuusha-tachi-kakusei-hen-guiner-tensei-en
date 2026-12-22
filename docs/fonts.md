# Fonts

Every font or glyph sheet the build reads ends up inside the released patch, so its licence must allow that. One row
per file; a font with no known licence doesn't go into a release.

| File | Source (URL, version) | Licence | Redistributable in a patch | Used for | Changes made |
|---|---|---|---|---|---|
| none: `tools/font.py` | the build cuts them from the game's own 12 px font (`DATA/PARTS.BPE` entry 1) on the player's disc image; `DRAWN` in that file is drawn for this project | the game's own letters, no third-party font | about 2 KB of rearranged glyphs in the patch | all proportional English text | cropped to their ink; digits 1 and 4 and most punctuation redrawn |
