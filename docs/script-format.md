# The script files

`tools/extract.py` writes `script/` from the disc and keeps English that is already there (by id; it stops if the
Japanese of a translated row would change). `tests/test_extract.py` proves that the Japanese column encodes back to the
original bytes and that no text is left out. The codec is `tools/gametext.py`.

| File | Rows | Content |
|---|---|---|
| `script/talk/NNN.tsv` | 1504 | event script NNN (the game's number, file index + 1): messages, captions, choices, objectives |
| `script/speakers.tsv` | 28 | speaker names; each stands for every op 59 with that name (1062) |
| `script/exe.tsv` | 484 | menus, battle quotes, profiles, memory card, forecast |
| `script/status.tsv` | 226 | unit, pilot and weapon names |
| `script/keep_jp.txt` | 43 | ids that stay Japanese with the reason: the developers' menus 120, 121 |

Columns, tab-separated, no quoting: `id`, `box`, `speaker`, `en`, `jp`. `jp` is last because a file-edit tool drops the
tab of an empty last column. Ids: `054:02fe` = script and offset of the instruction in the original file,
`exe:013640` = address, `sta1:012` = table and record, `spk:03`. `tools/debug/view.py` takes the same ids.

`box` is the window or column the string is drawn in. `docs/boxes.tsv` has a row for each: width in pixels, lines, a shot,
what else is in the box ("mono" = 8 px lines: start the English with `[mono]`). `python -X utf8 tools/fit.py` checks every
English string against it with the engine's own widths and with each `%d` and `%s` at its widest; `tools/fit.py ID "TEXT"`
measures a draft. The sizes come from the marker discs: `tools/debug/boxlog.py`. `speaker` of EXE lines comes from the game's own tables (`docs/re/text.md` §Who says a line).
Where the original forgot to change the name plate, `extract.MISSED_NAMES` has the right speaker and the build adds the name (D28).

## Codes in the text
Everything in `[...]` is a code; all other characters are what the player sees. Commas, `#`, `$`, `&` and the like are
written as they are: the encoder adds the game's escape.

| Code | Game | Meaning |
|---|---|---|
| `[n]` | `@` | new line |
| `[wait]` | `_` | waits for the button; ends a message |
| `[pause]` | `,` | waits half a second or for a button |
| `[clear]` `[home]` `[cr]` `[cleareol]` `[clearline]` | `$C $R $A $K $L` | clear the window, move the pen, clear part of a line |
| `[c:X]` | `#X` | text colour 0-F; `[c:F]` is the usual one; `[c:%c]` is filled in by the code |
| `[type:X]` `[bg:X]` `[ink2:X]` | `$TX $BX $SX` | typing sound, background colour, second glyph colour |
| `[half]` `[/half]` | `[` `]` | spaces are 8 px wide in between |
| `[wide]` `[/wide]` | `{` `}` | digits are drawn full-width in between |
| `[f1000]` `[/f1000]` | `<` `>` | flag 0x1000, use not known |
| `[&]` | `&` | escape before a character that needs none (`[&]%%` = a drawn %) |
| `[lb]` `[rb]` | `&[` `&]` | a drawn square bracket |
| `[1D]` | that byte | any other byte: glyphs such as the arrows 1C and 1D |

`%d`, `%s`, `%-40s` are printf fields: keep them, in the same order.

Codes of the English engine (`docs/re/engine.md`), only for `en`:

| Code | Meaning |
|---|---|
| `[vwf]` | proportional font on. Rarely needed: the build adds it to lines without a lowercase letter |
| `[mono]` | the game's 8 px font (capitals, digits, `/ . : -`), until `[vwf]` or the end of the string |
| `[x:N]` | the next letter stands N pixels from the window's left edge: columns, instead of rows of spaces |
| `[str:N]` | put in by the build, never by hand |

`[half]` and `[wide]` only change the game's own cells, so English needs them only after `[mono]`. A message can go on over
several pages: `[wait][clear]` between them. Straight quotes `"` and `'` are drawn as such.

What to keep from the Japanese when a string is a piece of a screen:
- `[n]` at the start or end: the next piece starts there. A prompt that ends in `[n]  ` is followed by its choices.
- `%d`, `%s`, `%c` fields: same order, same number. The numbers of one column: `%3d` keeps them aligned, digits are all 7 px.
- `%-40s` or rows of spaces before a number make a column of a fixed-width font: use `%s[x:N]` in English.
- 攻撃 `06A3B4` "の攻撃" follows the attacker's name, `equip_head` and `save_free` go in front of a name or number.
- `save_chapter` is the "1." in front of a chapter's title in the save list; 14 pixels.

Layouts seen to work on a QA disc (`build.py 1 --qa ...`), to keep for the tight screens:

| Id | English |
|---|---|
| `exe:0135AC`, `013640`, `0135BC`, `013650` | `[mono]LV  %2d[n]EXP%3d`, `[mono]LV%3d EXP%3d`, `[mono]HP %4d/%4d`, `[mono]PAGE[n] %d/%d` |
| `exe:0135C8`, `0135D8` (also `0138D8`, `0138E8`) | `[n]Synchro[x:62]%3d`, `[n]Burning[x:62]%3d` |
| `exe:013600`, `01360C`, `013618` | `Armor[x:43]%3d`, `[n]Mobility[x:50]%2d`, `[n]Move[x:50]%2d` |
| `exe:013524`-`013578` | `Melee[x:44]%3d[x:76]Synchro Limit[x:158]%2d`, `[n]Close[x:44]%3d[x:76]Endurance[x:151]%3d`, ... |
| `exe:0134B4`, `013490` | `Power[x:42]%4d`, `Heal[x:42]%4d` |
| `exe:0131D4` | `[c:%c]Move[c:F][n][c:%c]Act[c:F][n]Status[n]Wait` |
| `101:0400` with `055:02a9` | `Special Police HQ  ` and `Office` |
