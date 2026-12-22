# Reverse-engineering notes

One file per subsystem (text engine, pointers, compression, font, graphics). Mark every finding with how far it is
proven, so a later session doesn't build on a guess:

- **verified** - and how: a decoded known string, a corrupt-and-boot test, a breakpoint hit on the drawing path, a
  passing roundtrip test. Name the test or savestate.
- **guess** - and why it seems likely (byte pattern, another game, an earlier patch's notes). Promote it to verified
  before code depends on it.

Addresses are for the dump in `rom.sha1` unless a note says otherwise.

| File | Covers | State |
|---|---|---|
| `archives.md` | disc contents, `.BPE`/`.PAC` archives, `BPEver` compression, memory buffers, free space | verified; free space is candidates only |
| `text.md` | text drawing, control codes, fonts, EXE strings, `STATUS.BPE` names | verified |
| `engine.md` | the English text engine: font, codes, hooks, new RAM, text in the movies, pictures, marker discs | verified |
| `debug.md` | debug tool, game flow, event variables, more script opcodes, unit records, save format | verified |
| `scripts.md` | `TALK.BPE` event scripts: format, text opcodes, branch offsets | verified |
| `graphics.md` | image formats and the graphics-text survey (G1-G19) | verified; survey limits listed there |

Tools: `tools/disc.py` (unpack discs), `tools/bpe.py`, `tools/tak.py`, `tools/gfx.py`, `tools/exerefs.py` (who refers to an
EXE address), `tools/debug/charlog.lua` (log drawn text).
