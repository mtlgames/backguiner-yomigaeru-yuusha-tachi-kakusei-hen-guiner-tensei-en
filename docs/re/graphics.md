# Graphics and the graphics-text survey

`tools/gfx.py render ARCHIVE OUT` draws every image; `sheet` makes a contact sheet.

## Formats - verified (rendered)
| Magic | Layout |
|---|---|
| `10 00 00 00` | standard PS1 TIM (walls 320x240, portraits, title) |
| `SPR\0` | u32 size, u16 w, u16 h, 2 * u16, 16 colours at 0x10, 4bpp frames of w*h from 0x30. `ADV.BPE` has a `MAP\0` room map after it |
| `BG0\0` | u8 tw, u8 th, u16 tiles, u16 mapw, u16 maph, u32 size, 16 colours at 0x10, u16 map at 0x30, then 4bpp tiles |
| `QMP\0` | 16 palettes at 0x10, 4bpp 48x32 isometric tiles from 0x210, map cells last (cells not decoded). `MAP` entries 9-26 are one identical blank map |
| `MEUD` | `EFF1` 48, 55, 57-60: not decoded; guess: effect scripts |

## Survey: every Japanese element drawn as graphics
Method: all entries of all image archives rendered and looked at as contact sheets; all 34 movies and `BTL.STR` sampled every
2 s. Not seen by this: text on screen for under 2 s in a movie, and lettering too small for a thumbnail (map tiles and
sprites were drawn with one palette). Second pass: the marker tour of phase 5, where
anything Japanese left on screen is a graphic. It found G20. It sees one moment of each movie, so phase 6 should step through every movie it re-encodes.

| # | Text | Where | Notes |
|---|---|---|---|
| G1-G9 | 第1話 妖魔 リゴルズ; 第2話 死鬼龍 マサミツ; 第3話 ガイナー覚醒; 第4話 特機隊出動; 第5話 ジュリ 復活; 第6話 陸自の機甲兵; 第7話 秘められた力; 第8話 ヤタの挑戦; 第9話 P兵器の秘密 | `WALL2` 0-8 | chapter cards, 320x240 TIM |
| G10 | バックガイナー logo + よみがえる勇者たち | `WALL1` 89 | title |
| G11 | same + 覚醒編「ガイナー転生」 | `WALL1` 94 | title |
| G12 | ビング株式会社 under VING | `WALL3` 0 | publisher card |
| G13 | スタジオへらくれす, 地蔵スタジオ, AUDIO・タナカ | `MOV001` ~34 s, ~44 s, ~64 s | small lines on English staff cards |
| G14 | 特機隊専用輸送機 ガルデラント RE-99 | `MOV014` ~5-12 s | caption scrolling left |
| G15 | full credits | `MOV031` 16 s to `MOV032` end | scrolling; Japanese text list: raido.moe staff page |
| G16 | 飛翔編「うらぎりの戦場」 | `MOV035` ~48 s | sequel teaser |
| G17 | つづく | `MOV035` ~88 s | end card, under the English BACK GUINER logo |
| G18 | 特機 / 特警 on robots | `WALL3` 25, `BTL.STR`, `MOV003` ~202 s and others | markings inside the animation art |
| G19 | 武 scroll | `WALL0` 64 | dojo calligraphy, part of the painting |
| G20 | 次回予告 | `MOV035`, its first seconds (scene `mov35`) | "Next time": white on black, before the sequel teaser |

G18 and G19 stay Japanese: they are markings and calligraphy inside animation and painted art, not titles, menus, banners or
cards (D5, D16).

Redrawn in English (phase 6), all with our own code and free fonts:

| # | English | Files |
|---|---|---|
| G1-G9 | chapter cards | `tools/redraw.py` -> `graphics/en/WALL2_0.png` to `WALL2_8.png` |
| G10, G11 | Back Guiner logo, The Heroes Reborn, Awakening Chapter: "Guiner Reincarnation" | `graphics/en/WALL1_89.png`, `WALL1_94.png` |
| G12 | Ving Co., Ltd. | `tools/redraw.py` `publisher()`; drawn on the disc's own picture, so the build makes it (sheet: `work/gfx/en_sheet.png`) |
| G13, G14, G16, G17, G20 | staff studios, Galderant caption, sequel title, To Be Continued, Next Time | `movies/cards.tsv`, `tools/movtext.py` -> `graphics/en/movies/*.png` (grey masks), preview `work/gfx/movie_cards.png` |
| G15 | full credits, 160 lines | `movies/credits.tsv` (row in the strip of `tools/credits.py`), preview beside the original `work/gfx/credits_MOV031.png`, `credits_MOV032.png` |

`WALL1` and `WALL2` pictures are 8bpp TIMs with their own 256-colour CLUT (index 0 = see-through): the import can choose the colours.

Already English: WEAPON, UNIT, PILOT, Normal, TARGET, Player Turn, Enemy Turn, STAGE CLEAR, GAME OVER, PUSH START
(font text), A.D. 2008 TOKYO, BACK GUINER.

## Movies
STR, 320x240 (BTL 192x144), 15 fps, stereo 18.9 kHz XA. `tools/movies.py` cuts them from the discs, `tools/voice_whisper.py`
transcribes. Subtitles: `movies/subs.tsv` (417 lines, start and end in seconds). `MOV014`, `030`, `033` and `034` have no words (cries,
music); the songs over the credits are not subtitled (D17).

The movies are not re-encoded (D15). The player at 80030334 (called from 8003055C) decodes 24-bit MDEC strips, 16 px
wide, into RAM; the callback near 8002FAA8 uploads them; gp+0x384 holds the frame number. Phase 7 hooks that callback to change the
strips before the upload: subtitles in the game's 12 px font with an outline, cards from the masks, credits as text on
cleared rows 124-239, scrolling as in `work/mov/credits_scroll.tsv` (`tools/credits.py`).

The tables count frames from 0 (time x 15); the frame number in the STR sector headers counts from 1, so check which one
gp+0x384 follows before using it. `movies/cards.tsv` has every frame with Japanese lettering, measured on fully decoded
movies (`ffmpeg -ss` is up to 2 frames off here: pick frames by index). Each card also has a fill, a fade per frame and
the frames where the whole screen goes black (columns: `tools/movtext.py`; reasons: D20, D21). `on_frame()` there is the
reference for the engine: its preview shows each card's first and last frame and one more on either side.
