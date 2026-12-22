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

The message window is 288 px wide: 24 full-width characters per line, three lines. The English engine adds a proportional
font and moves the strings (`engine.md`); every window's size is in `docs/boxes.tsv`.

## Strings in the EXE (about 700, 7,300 characters) - verified by scan and `tools/exerefs.py`
- File 0x0800-0x4400 (80010000-80013C00): menus, battle quotes, prompts, objectives, stage list, memory card.
- File 0x5A9AC-0x5ABBC (small data): attack shouts, 覚醒編 / 飛翔編 / 完結編, `ロード`, `セーブ`, `必要BP`, `回数`, `弾薬`.
- Half-width katakana strings (`ｼﾝｸﾛﾚﾍﾞﾙ`, `ｶﾞｲﾅｰﾁｪﾝｼﾞ`, `ﾚﾍﾞﾙｱｯﾌﾟ`, `ﾒﾓﾘｰｶｰﾄﾞ`) sit in the same range: a kana-only
  Shift-JIS scan misses them.
- References: by pointer word, or by a `lui` pair that `exerefs.py` finds. It misses pairs whose `lui` stands in a branch
  delay slot or whose register is set far above; their `addiu` is at 8002392C (string 010280), 8002EE04 (012864),
  8003CAA0 (013788), 8003D990 (013828), 8003D998 (013844), 800458D8 (013B80), 80045B6C (013BF0), 8003FB10 (06A3B4).
  0125E0 (a second 初期化されていません) has no reference: unused. No reference points into the middle of a string. Any
  string can be relocated once each of its references is patched.
- Some sentences are drawn from pieces: `メモリーカード差込口１` + `の…` / `に…`, a name + `の攻撃`, and in the scripts
  `[ステージ {` + number + `}  ターン{`. English needs the pieces worded together.
- Not text: `BISLPS-01217`, the `DATA\...` names, `バックガイナー ACT.1 CD ` (compared with `DISK.ID`),
  `ﾊﾞｯｸｶﾞｲﾅｰ  CELL`. `tools/extract.py` lists every byte range that isn't text, with the reason.
- 8006A248 holds the four marks 、。？！ as u16 codes; 80025A34 in `putchar` treats them specially when a line is full
  (guess: they may hang over the edge). English punctuation isn't in it.
- 8006559C: pointers to the three parts of the series, 覚醒編, 飛翔編, 完結編 (the third string is at 8006A1AC, before the
  range phase 1 scanned).

## Who says a line - verified (the labels in `script/exe.tsv` agree with the lines)
Pilot record byte 0x29 picks the quote set, 0x2A the shouts and the profile.

| Table | Layout |
|---|---|
| 80065684 battle quotes | 27 sets of 6 `{u32 voice length, pointer}`: light, more, heavy damage, can't move, withdraws, special attack. Value v uses set v - 1, a transformed hero set v; sets 25 and 26 are nameless soldiers (guess: from their wording) |
| 80065BA4 attack shouts | 23 sets of 8 pointers: 4 attacks, 4 when transformed |
| 80065E80 profiles | pointer by value 0x2A; 0 = none |
| 80066DCC chants | 8 bytes per weapon record (weapons 13-26), pointer first |
| 80065608 / 80065618 | weapon notes / chapter titles 1-9 |

## Names in `STATUS.BPE` - verified (`tests/test_formats.py`)
Three tables; the name is always the first 17 bytes (16 + zero), then the record id at 0x11. Names in 8 px letters can
have 16 characters. Write only the 17 name bytes: the rest is stats.

| Entry | Record | Records | Content |
|---|---|---|---|
| 0 | 34 bytes | 99 | units (mecha, enemies) |
| 1 | 50 bytes | 57 | pilots |
| 2 | 32 bytes | 125 | weapons and items, mostly half-width katakana |

## Debug leftovers
The developers' menus (`TALK` 120, 121) and the debug flag: `debug.md`. Players never see that text, so it stays Japanese.
