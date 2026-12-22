# Text engine, fonts, strings outside the scripts

Encoding: **Shift-JIS**, zero-terminated, plus half-width katakana (A1-DF) and ASCII. Verified with
`tools/debug/charlog.lua` (hooks both routines below): the title menu and the first line of script 0 were logged as
drawn, all in 12 px cells. State right after: `work/states/first_dialogue.state`.

## Drawing
- `print(window, string)` 80025E84: 81-9F and E0-FC start a 2-byte character; every other byte 20-7D goes through a jump
  table at 800120F8. `putchar(window, code)` 8002596C draws one character and wraps at the window's width.
- Scripts' messages type out character by character through `putchar`; menus and names go through `print`.

| Byte | Meaning (verified in the handler unless marked) |
|---|---|
| `@` | new line |
| space | moves the pen (8 px, or the cell width inside `{ }`) |
| `#x` | text colour, x = 0-9 A-F; another character (`#F` is the usual reset) |
| `$x` | `$C` clears the window and homes the pen; `$R` homes it; `$A` column 0; `$K` clears to the end of the line, `$L` the whole line; `$Bx` background colour, `$Sx` second glyph colour, `$Tx` typing sound. Others print an error. The game uses only `$C` (133), `$T` (8) and `$L` (2) |
| `[` `]` | flag 0x8000 on / off: spaces are 8 px |
| `{` `}` | flag 0x4000 on / off: digits are drawn full-width |
| `<` `>` | flag 0x1000 on / off (use not known) |
| `,` | wait 30 ticks or a button (8002C8E0) |
| `_` | wait for the button (ends a message) |
| `&x` | draws x literally: `&%`, and English needs `&,` for every comma |
| other ASCII | drawn as an 8x8 glyph |

The `%d`-style fields are the C library's.
**For English:** comma, `_`, `@`, `#`, `$`, `&`, `[ ] { } < >` must be escaped with `&` or avoided. The encoder does it.

## Fonts - verified (rendered, `PARTS.BPE`)
Glyph lookup is the function ending at 800240E0:
- 8 px: `PARTS` 0, 256 x 8 bytes, 1bpp. Lowercase cells repeat the capitals, so English needs new lowercase glyphs.
- 12 px: `PARTS` 1, 3489 x 18 bytes, 1bpp packed 12x12, JIS level 1 (range tables at 800654D0 and 8006551C). It has
  full-width A-Z a-z 0-9. Codes EB9F-EBFC use the 80 symbols of `PARTS` 2.
- 16 px: BIOS ROM (`Krom2RawAdd`, one call at 800240D0).
- Advance is the cell width; there is no width table. Characters 8 px wide at a window's 12 px cell sit on the baseline.

The message window is about 300 px wide: 24 full-width characters or 36 half-width ones per line. Plan for phase 5: a
proportional font through `putchar`, which every text passes.

## Strings in the EXE (about 700, 7,300 characters) - verified by scan and `tools/exerefs.py`
- File 0x0800-0x4400 (80010000-80013C00): menus, battle quotes, prompts, objectives, stage list, memory card.
- File 0x5A9B0-0x5ABC0 (small data): attack shouts, 覚醒編 / 飛翔編, `ロード`, `セーブ`, `必要BP`, `回数`, `弾薬`.
- Half-width katakana strings (`ｼﾝｸﾛﾚﾍﾞﾙ`, `ｶﾞｲﾅｰﾁｪﾝｼﾞ`, `ﾚﾍﾞﾙｱｯﾌﾟ`, `ﾒﾓﾘｰｶｰﾄﾞ`) sit in the same range: a kana-only
  Shift-JIS scan misses them.
- References: 310 by pointer word, 122 by `lui` pair, 9 by neither (they follow another string or are copied with
  `lwl`/`lwr`, which `exerefs.py` does not follow yet). Any string can be relocated once each of its references is patched.
- `BISLPS-01217` and the `DATA\...` names are not text.

## Names in `STATUS.BPE` - verified (`tests/test_formats.py`)
Three tables; the name is always the first 17 bytes (16 + zero), then the record id at 0x11. Names in 8 px letters can
have 16 characters. Write only the 17 name bytes: the rest is stats.

| Entry | Record | Records | Content |
|---|---|---|---|
| 0 | 34 bytes | 99 | units (mecha, enemies) |
| 1 | 50 bytes | 57 | pilots |
| 2 | 32 bytes | 125 | weapons and items, mostly half-width katakana |

## Debug leftovers (phase 2)
- `TALK` entry 120 (file index 119) is a developer menu, `ＳＬＧモード`: map, event, music, sound, face, background and unit
  tests, and a jump to every stage. File index 120 is its adventure-mode counterpart (guess, from `ＡＤＶモードへ`).
- 80021B78 opens script 0x79 when bit 7 of the byte at $s0 + 0x16BD is set and 80027EB4(1) returns true (guess: a button
  test). Forcing that path, or loading entry 120, should give a warp to any stage.
- The option menu has `イベント再生` (event replay) and `ＢＧＭ再生` lists, including movies.
