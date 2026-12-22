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
| 80093AC0 | code (`CODE`), at most 0x1000 bytes |
| 80094AC0 | font (`FONT`): 95 records of u8 advance, u8 "print reads it as a code", 12 u16 rows |
| 800954C0 | addresses of up to 1024 strings (`PTRS`) |
| 800964C0 | the strings; must end below 800B0000 (`LIMIT`) |
| after it | the heap, whose start is patched at 8004922C |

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

Hooks at the start of a function are `j new; nop`, so `warp.lua` can still move those two instructions into its log stub.

## Wider windows
Sizes are constants in the code. Changed so that full words and names fit (`docs/decisions.md` D4); the frame is 8 px larger on
each side. "Natsumi Midorikawa" is 101 px wide.

| Window | Original | English |
|---|---|---|
| speaker's name (8002BB44) | w 96 | 128 |
| unit menu (80035008, 80035024) | x 32 or 264, w 24 | x 32 or 240, w 48 |
| system menu (800353B0) | w 60 | 72 |
| page number of the save list (8002E980, 8002E988) | x 88, w 48 | x 80, w 56 |
| unit list, pilot column (8003C014, 8003C134) | x 112 | x 96: units have 80 px, pilots 104 |
| save list, chapter title (8002EB4C) | starts at 56 of 152, after 第1話 | at 14, after `1.` |
| weapon, shots left (8003AEF0) | x 208 | x 212: "Ammo" is 30 px |
| pilot's profile (8003B1BC-8003B1F0) | y 152, h 48: 3 lines of 16 | y 146, h 60: 5 lines of 12 |
| place and time, preset 6 (80065F28) | w 192 | 288: a building and a room share it |
| battle messages and quotes (80040748-80040778) | y 184, h 32: 2 lines of 16 | y 183, h 36: 3 lines of 12 |
| name under a portrait (op 1B in `TALK` 54-59, `insert.wider()`) | x 220, w 84 | x 192, w 112 |

## Marker discs
`build.py --marker`: every line shows its own id and filler as wide as the Japanese (`tools/marker.py`).
- `tools/debug/regen.py --build marker` plays every scene and shows every string on them.
- `tools/debug/idcheck.py` finds the id of every string in its shot, pixel by pixel.
- `tools/debug/boxlog.py` lists the windows strings were drawn in (measured for `docs/boxes.tsv`); `--japanese` lists 2-byte
  characters that were still drawn: none, so no text is missing from `script/`.
