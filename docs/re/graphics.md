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

G18 and G19 are scenery, not titles, menus, banners or cards (D5), so the default is to keep them; settle it in
phase 6. Everything else is redrawn.

Already English: WEAPON, UNIT, PILOT, Normal, TARGET, Player Turn, Enemy Turn, STAGE CLEAR, GAME OVER, PUSH START
(font text), A.D. 2008 TOKYO, BACK GUINER.

## Movies
STR, 320x240 (BTL 192x144), 15 fps, stereo 18.9 kHz XA. The story movies show characters talking with no on-screen text and
the credits list a voice cast, so plan on English subtitles (skill default); nobody has listened to or transcribed them
yet. Changing G13-G17, G20 or burning subtitles re-encodes footage: weigh patch
size (`patchaudit.py` limit) in phase 6.
