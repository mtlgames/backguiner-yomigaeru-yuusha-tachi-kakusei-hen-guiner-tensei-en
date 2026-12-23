# The English text engine

Code `tools/asm/engine.asm` (armips), builder `tools/engine.py`, font `tools/font.py`, inserter `tools/insert.py`. Proven by
`tests/test_engine.py` (the built EXE's own routines in an emulated CPU) and by the marker discs (below).
How the game itself draws text: `text.md`.

## What it does
- **Proportional 12 px font** for English, cut from the game's own full-width Latin letters. Any x, not only even ones.
  Letters are 2-10 px wide, digits all 7 px, a space 4 px (`font.widths()`).
- **Which font:** a string with a lowercase letter starts in the new font; any other string is drawn as the game always did.
  So untranslated Japanese and number formats need no change. `gametext.english()` adds `[vwf]` to lines without lowercase
  (`OK`, `HP %d`), so in `script/` a line gets the new font unless it says `[mono]`.
- **The 8 px font** (`[mono]`) has capitals, digits and half-width kana only. Windows with 8 px lines need it (unit list, LV/EXP).
- **Codes** 01-04, which the original text never has: `script-format.md`, `[vwf] [mono] [x:N] [str:N]`. An argument byte is
  0x60 + 5 bits, so no routine takes it for a character of its own (`%`, `@`, `_`, 0, the lead of a 2-byte character).
- **EXE strings stay at their address.** The original string is overwritten with the 3-byte code `[str:N]` and the text is in a
  table in new RAM. No reference is patched, so the ones that are hard to find don't matter. `STATUS.BPE` names of up to 16
  bytes (weapons: 8, as the unit menu copies four of them into one `%s`) stay in their record; a longer one becomes `[str:N]`
  too. An inserted string can't insert another one.
- **Numbers that scripts print** (op 34, format at 8006A254) use the proportional font.
- **Typing** (script op 58): a letter waits 3/8 of the frames the game waits for a Japanese character.
- A space of the game's own font is 6 px in windows with 12 px cells and 8 px in those with 8 px cells or after `[half]`.
- `printf` has a buffer of 0x400 bytes instead of 0x100. A `%s` still takes at most 0x50 bytes, and `sprintf` callers have small
  buffers of their own (`text.md`).

## Memory
| Address | Content |
|---|---|
| 80093AB8 | end of the BSS; start of the heap in the original |
| 80093AC0 | code (`CODE`), at most 0x1800 bytes |
| 800952C0 | font (`FONT`): 95 records of u8 advance, u8 "print reads it as a code", 12 u16 rows |
| 80095CC0 | addresses of up to 1024 strings (`PTRS`) |
| 80096CC0 | the strings |
| after them | subtitles, cards and credits of the movies (`tools/moviedata.py`), about 48,600 bytes; the EXE file ends here |
| after that | 0x2800 bytes to draw them in (`MOVBUF`), not in the file; must end below 800B0000 (`LIMIT`). Now 800A9800 |
| then | the heap, whose start is patched at 8004922C |

The EXE file grows to reach there; the BSS inside it is zero. The game takes one block of 0x140000 bytes from the heap and nothing
else, which left 0x24540 bytes unused; the payload takes at most 0x1C548 of them. `warp.lua` uses 801F0000-801F3FFF, also in that
unused part. The larger file makes the boot 27 frames longer.

Script buffers (two, for the running event scripts) are 0x7C00 bytes instead of 0x5000: 80021C88. They come out of the unused end of
pool chunk 0. `insert.talk()` stops the build if a script is larger, packed or not.

## Hooks
| Address | Original | Now |
|---|---|---|
| 80025E84 | `print(window, string)` | looks through the string for the font first |
| 80025EB4 | head of its loop | codes 01-04 and proportional letters; everything else goes back to the game |
| 80026324, 80026864 | calls of `putchar` | round the pen to an even x first: the game can't draw at odd ones |
| 80026778 | `printf` | same, larger buffer |
| 800206EC | `vsprintf` | a format that is `[str:N]` is looked up first |
| 80027874 | `strcpy` in `menu` | copies inserted strings in, because the menu splits its text at `@` itself |
| 800267D0, 80026988 | `message` | font choice; proportional letters are typed one by one |

| 800305E0 | `sprintf` of the movie's file name | the movie's number: finds its record |
| 8002FFD0 | `DecDCTin` in the player's loop | a frame begins: finds what it shows, draws the letters into bitmaps |
| 8002FAE8 | the player's callback for a decoded strip | changes the strip before it goes to the screen |
| 80030660 | the call after a movie | nothing is drawn any more |

Hooks at the start of a function are `j new; nop`, so `warp.lua` can still move those two instructions into its log stub.

## Wider windows
Windows are drawn into a layer (8007D860) that stays until something erases it: 800248B4 fills a rectangle (layer, x, y, w, h,
colour; 0 = see-through), 80024384 the whole layer. So a window that got wider also needs a wider eraser: `plate_clear` before a
speaker's name, op 52 after a name under a portrait. Presets (op 1A): 12 bytes each from 80065EDC: x, y, w, h, 1, 1.

Sizes are constants in the code. Changed so that full words and names fit (`docs/decisions.md` D4); the frame is 8 px larger on
each side. "Natsumi Midorikawa" is 101 px wide.

| Window | Original | English |
|---|---|---|
| speaker's name (8002BB44, `plate_width`) | w 96 | 96, or the name's width rounded up to 4 if that is more (at most 116) |
| unit menu (80035008, 80035024) | x 32 or 264, w 24 | x 32 or 240, w 48 |
| system menu (800353B0) | w 60 | 72 |
| page number of the save list (8002E980, 8002E988) | x 88, w 48 | x 80, w 56 |
| unit list, pilot column (8003C014, 8003C134) | x 112 | x 96: units have 80 px, pilots 104 |
| save list, chapter title (8002EB4C) | starts at 56 of 152, after 第1話 | at 14, after `1.` |
| weapon, shots left (8003AEF0) | x 208 | x 212: "Ammo" is 30 px |
| pilot's profile (8003B1EC) | y 152, h 48: 3 lines of 16 | same window, 4 lines of 12 |
| place and time on the maps (`TALK` 101-109) | preset 6: w 192 | preset 2, unused in the original: 288, a building and a room share it (`insert.wider()`); also eight long places in 030, 031, 059 and three short ones drawn over a long one (`insert.LONG_PLACES`; `fit.py` names any other). A narrower window over a wider one leaves its end on screen unless op 52 stands between them |
| status: LV and EXP, their bar (8003B45C, 8003A784) | x 128, 184 | 140, 196: "Natsumi Midorikawa" in bold is 119 px. On the pilot page "Kills" makes room with `[x:17]` in its string |
| battle messages and quotes (80040748-80040778) | y 184, h 32: 2 lines of 16 | y 183, h 36: 3 lines of 12 |
| name under a portrait (op 1B in `TALK` 54-59, `insert.wider()`) | x 220, w 84 | x 192, w 112 |

## Movies
`tools/asm/movies.asm`; data `tools/moviedata.py` (its docstring has the layout), from `movies/*.tsv` and the masks in
`graphics/en/movies/`. The movie files are not touched (D15).

- The player (8002FDDC) has a frame decoded as 20 strips of 16 x 240 pixels, 3 bytes each, in two buffers in turn. The callback
  8002FAA8 runs in the interrupt after each strip: it starts the next strip and sends the finished one to the screen. The hook
  comes before both, so the decoder never writes into a strip that is still being drawn on or sent.
- gp+0x384 (8006A4A4) is the number of the frame whose data was read last, from 1. While strips arrive it is already the next
  frame's; only at 8002FFD0 is it the frame about to be decoded. The hook there takes it, minus 1.
- Battle movies (`BTL.STR`) go through another caller (80030200) and never get a record.
- The player stops 15 frames before a movie's end.
- `tests/test_movies.py` runs this code in an emulated CPU and compares it with `movtext.on_frame()` and the tables;
  `tools/debug/movshow.py` shows any frame that way; `tools/debug/movtour.py` plays the movies in the emulator with a shot of
  every subtitle and measures the pace against the original.

## Pictures
`tools/pictures.py` puts `graphics/en/*.png` and the publisher card into `WALL1`-`WALL3`. All four `WALL` archives are read by
one routine (8001F538), so a packed picture may be as large as the largest of them.

## Marker discs
`build.py --marker`: every line shows its own id and filler as wide as the Japanese (`tools/marker.py`).
- `tools/debug/regen.py --build marker` plays every scene and shows every string on them.
- `tools/debug/idcheck.py` finds the id of every string in its shot, pixel by pixel.
- `tools/debug/boxlog.py` lists the windows strings were drawn in (measured for `docs/boxes.tsv`); `--japanese` lists 2-byte
  characters that were still drawn: none, so no text is missing from `script/`.
