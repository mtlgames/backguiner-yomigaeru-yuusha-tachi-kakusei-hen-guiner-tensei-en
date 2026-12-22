# Discs, archives, compression, memory

## Discs - verified (`tests/test_formats.py`)
- Both discs carry the same `DATA/`, `CV/` and executable (`SLPS_012.17` = `SLPS_012.18` byte for byte): one engine and
  one script. They differ in `SYSTEM.CNF`, `DISK.ID`, `ZMOV/` (movies 001-019 on disc 1, 020-035 on disc 2, `BTL.STR`
  on both) and `ZZZ/PAD.DAT` (disc 1 only, 33 MB of padding: room to grow).
- `tools/disc.py` unpacks them to `work/disc<N>/tree`. Files are opened by path name (strings at file 0x800-0x2C00).

| File | Holds |
|---|---|
| `TALK.BPE` | event scripts: all story text (`scripts.md`) |
| `STATUS.BPE` | unit, pilot and weapon records with names (`text.md`) |
| `PARTS.BPE` | 0: 8x8 font, 1: 12x12 font, 2: 12x12 symbols, 3: small sprites |
| `BG.BPE`, `WALL0-3.BPE`, `FACE.BPE`, `SPR0-4.BPE`, `EFF0-2.BPE`, `PILOT.BPE`, `MAP.BPE`, `ADV.BPE` | images (`graphics.md`) |
| `BGM.PAC`, `SE0-2.PAC` | sequences (`pQES`) and sounds (`VAGp`), uncompressed entries |
| `CV/*.XA` | voice clips |
| `AMOV.BIN`, `BTL.BIN` | u16 / u32 tables, no text; guess: movie lengths and `BTL.STR` positions |

## Archive (`.BPE`, `.PAC`) - verified
`u32 count, u32 file size, count * (u32 offset, u32 size)`. Entries start on 0x800 in the big files, on 4 in the small
ones; size 0 = empty slot. The game counts entries from 1 (loader 8002102C reads the first 0x400 bytes as the table,
then one entry by offset), so entries may move and the archive may grow. `FACE.BPE` instead has
`u32 count, u32 file size, count * (u32 id, u32 offset, u32 size)`. `WALL1.BPE` entries 0-78 are archives themselves
(body, two eye frames, position data) with the tag `ﾊﾞｯｸｶﾞｲﾅｰ  CELL` after the table.

Packing - verified: entries lie in table order, padded with zeros to 0x800 or 4, the archive's end too; an empty slot
holds the next entry's offset. `bpe.pack()` rebuilds all 24 archives byte for byte; it doesn't build the archives inside
`WALL1.BPE` (no text there). The 0x400-byte table read holds 127 entries, and `TALK.BPE` has 127: it can't get more.

## Rebuilding the discs - verified (`tests/test_identity_discs.py`)
`disc.pack()` runs `mkpsxiso` on the unpacked tree; with no edits both images equal the dumps. Files may grow and move:
a disc 1 with `TALK.BPE` 0x36000 bytes longer, every script at a new offset and every later file at a new sector, showed
the same proof shots as the original for the opening movie, stage 1, a battle talk, an objectives window and two story
scenes (tried 2026-12-23, `opening stage1 talk5 goal10 s30_0a s30_50`). Voice clips and battle movies were not in that run.

## Compression `BPEver@` - verified (all entries expand to the size in their header)
Philip Gage's byte-pair encoding. Header 0x18 bytes:

| Offset | Field |
|---|---|
| 0x00 | `BPEver@\0` (the game compares 6 bytes) |
| 0x08 | u32 unpacked size |
| 0x0C | u32 packed size, header excluded |
| 0x10 | u16 0x2000 (block size) |
| 0x12 | u16 number of blocks |
| 0x14 | u16 0 |
| 0x16 | u16 header check: sum over bytes 0-0x15 of (rotate-left(b, i & 7) + 1) & 0xFF |

Each block: pair table (Gage's run format), **little-endian** u16 size (Gage's original is big-endian), packed bytes.
Code: check 8002CCB8, expand 8002CD58 with its loop at 8002CA48. An entry that isn't `BPEver` is used as it is, so an
edited entry may also be stored raw.

Packing - verified: `bpe.compress()` gives back all 910 `BPEver` entries byte for byte (`tests/test_identity.py`). It is
Gage's 1994 compressor with 0x2000-byte blocks, at most 200 different byte values per block, 0x2000 hash slots (4096, his
default, breaks ties differently) and pairs replaced from 3 occurrences up. Data that ends on a full block gets one more,
empty block.

## Memory - verified by reading the code
- EXE loads at 80010000, size 0x5A800. Startup clears BSS 8006A3F0-80093AB8; the heap runs from there to the stack
  (801FFF00).
- 80021BC0 allocates one 0x140000-byte pool and cuts it into fixed buffers, each size an `addiu`/`ori` immediate:

| Buffer | Size | Pointer |
|---|---|---|
| script A, script B (`TALK` entries) | 0x5000 each | 8006A630, 8006A634 |
| (unknown) | 0x4000, 0x6000, 0x2000 | $gp + 0x480, 0x4CC, 0x534 |
| 8x8 font | 0x800 | 8006A61C |
| 12x12 font | 0xF554 | 8006A644 |
| symbols | 0x69C | 8006A55C |

- **The largest script is 0x46F1 bytes, so English will not fit 0x5000.** The English build has 0x7C00 for each (80021C88):
  chunk 0 of the pool (0x40000 bytes) has 0x6180 bytes nobody uses. The pool is the heap's only block, and 0x24540 bytes
  after it are free: the text engine lives in that much, before the heap (`engine.md` §Memory). Entries are
  read into the buffer packed, then expanded, so packed size must fit too. Script offsets are u16: hard limit 0xFFFF.

## Free space in the EXE - candidates, not proven
Zero runs: 800685BD (0x106B bytes), 80069954 (0x415). They lie among data tables; trap-fill them before use. The
better route is new RAM: the heap, or the pool above.
