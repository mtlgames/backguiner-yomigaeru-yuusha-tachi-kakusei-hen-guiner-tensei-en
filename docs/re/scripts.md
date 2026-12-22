# Event scripts (`TALK.BPE`, magic `TAK`)

**Verified:** all 54 non-empty entries parse to the last byte, every entry point and all 803 branch offsets land on an
instruction, every string ends at its only zero (`tests/test_formats.py`; parser `tools/tak.py dis|stats`). Script 0 was
seen drawing in the game.

## File
| Offset | Field |
|---|---|
| 0x000 | `TAK\0` |
| 0x004 | u16 file size |
| 0x006 | u16 count (not always the number of used slots; keep it) |
| 0x008 | 256 * u16 entry points, 0 = unused |
| 0x208 | code |

## Instruction
`u8 op, u8 argc, u16 length` (whole instruction), then for argc > 0 two bitmaps of ceil(argc / 8) bytes each, first
argument in the top bit: **variable** (the argument is a variable number) and **byte** (1 = u8, 0 = u16 or a string),
then the arguments. A string is the last argument and fills the rest of the length, zero included. Op 00 is a single
byte: end of the entry.

## Opcodes that matter for text
| Op | Arguments | Use | Count |
|---|---|---|---|
| 59 | string | speaker name (28 different ones) | 1062 |
| 58 | byte, string | message; the byte is the typing speed, frames per character | 394 |
| 1C | string | print: messages, place names, objectives | 1049 |
| 1F | targets.., string | choice list, one target per `@` line | 61 |

About 38,400 characters in 58, 1C and 1F; the longest string has 252. Objectives and stage captions are 1C strings too.

## Branches: patch these when text moves
A u16 value of 0x100 or more is a file offset; a smaller one is an entry number (the loader's `sltiu 0x100`).

| Op | Target argument |
|---|---|
| 02 call or jump, 03, 45 | 1st |
| 09, 0A | 2nd |
| 0B, 0C | last |
| 14-19 compare and branch | 3rd |
| 1F | all but the string |
| 42 jump table | all but the 1st |

`tak.targets()` holds this list. Other ops have u16 arguments that hit an instruction start now and then (07, 0D, 31,
4A): flags and coordinates, not offsets.

## Rebuilding
`tak.build(data, {offset: new string})` - verified (`tests/test_extract.py`): with the original strings it gives the
original bytes, and with every string grown all entry points and branches still land on the same instructions. Lengths and
the header size follow. A script may grow up to the buffer size (0x5000 today, `archives.md` §Memory). A string of one
character can't be told from a u16 argument by its length: `build` refuses it.

## Entries
File indexes (the game's number is one higher). With text: 0-9 battle events and objectives; 29-32, 53-58 story scenes, the
bulk of the text; 49 and 100-108 rooms and doors; 119, 120 developer menus (`text.md` §Debug leftovers), which players
never see. Without text: 10-26, 39, 50-52, 110. The rest are empty slots.
