# The script files

`tools/extract.py` writes `script/` from the disc and keeps English that is already there (by id; it stops if the
Japanese of a translated row would change). `tests/test_extract.py` proves that the Japanese column encodes back to the
original bytes and that no text is left out. The codec is `tools/gametext.py`.

| File | Rows | Content |
|---|---|---|
| `script/talk/NNN.tsv` | 1504 | event script NNN (the game's number, file index + 1): messages, captions, choices, objectives |
| `script/speakers.tsv` | 28 | speaker names; each stands for every op 59 with that name (1062) |
| `script/exe.tsv` | 485 | menus, battle quotes, profiles, memory card, forecast |
| `script/status.tsv` | 226 | unit, pilot and weapon names |
| `script/keep_jp.txt` | 43 | ids that stay Japanese with the reason: the developers' menus 120, 121 |

Columns, tab-separated, no quoting: `id`, `box`, `speaker`, `en`, `jp`. `jp` is last because a file-edit tool drops the
tab of an empty last column. Ids: `054:02fe` = script and offset of the instruction in the original file,
`exe:013640` = address, `sta1:012` = table and record, `spk:03`. `tools/debug/view.py` takes the same ids.

`box` is a first grouping from the code, not a measured window: `talk` (after a speaker name), `win0`-`win6` (window
preset opened before it), `free`, `caption`, `choice`, `print` for scripts; the screen for EXE strings. Phase 5 checks
and refines it. `speaker` of EXE lines comes from the game's own tables (`docs/re/text.md` §Who says a line).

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
