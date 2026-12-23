"""The English build writes only where it may, and everything it should: the EXE by address, archives by entry.

The images themselves: test_build_discs.py.
"""
import struct
import sys
import unittest
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path += [str(ROOT), str(ROOT / "tools")]

import bpe  # noqa: E402
import build  # noqa: E402
import disc  # noqa: E402
import engine  # noqa: E402
import extract  # noqa: E402
import gametext  # noqa: E402
import gfx  # noqa: E402
import insert  # noqa: E402
import moviedata  # noqa: E402
import pictures  # noqa: E402
import redraw  # noqa: E402
import romdiff  # noqa: E402
import tak  # noqa: E402

HAVE = disc.cue(1) and disc.cue(2)
CHANGED = {"EXE", "DATA/STATUS.BPE", "DATA/TALK.BPE", "DATA/WALL1.BPE", "DATA/WALL2.BPE", "DATA/WALL3.BPE"}
HEADER_SIZE = range(0x1C, 0x20)
# Windows of the scripts that are wider (insert.wider): op, x y w h before and after, or the number of a preset
WINDOWS = {(0x1A, (6,), (2,)), (0x1B, (220, 100, 84, 12), (192, 100, 112, 12)), (0x52, (212, 92, 100, 28), (184, 92, 128, 28))}
CODE = range(0x80013C00, 0x80060000, 4)  # the game's instructions


def original(path: str) -> bytes:
    return (disc.tree(1) / path).read_bytes()


def unpacked(raw: bytes) -> bytes:
    return bpe.decompress(raw) if bpe.is_block(raw) else raw


def entries(archive: bytes) -> list[bytes]:
    return [archive[o:o + s] for o, s in bpe.entries(archive)]


@unittest.skipUnless(HAVE, "no dumps in rom/")
class BuildTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.files = build.files()
        cls.rows = {name: row for name, row in extract.load().items() if row["en"]}
        cls.old, cls.exe = extract.exe_bytes(), cls.files["EXE"]
        table = engine.PTRS - engine.FILE_BASE
        cls.strings = struct.unpack_from(f"<{engine.MAX_STRINGS}I", cls.exe, table)

    def hooks(self) -> list[range]:
        """Where the assembler writes, found by assembling onto an image of zeros and one of FF."""
        size, found = len(self.exe), set()
        movies = next(a for a in range(self.strings[0], engine.LIMIT, 4) if self.is_movie_table(a))
        for fill in (b"\0", b"\xff"):
            blank = fill * size
            done = engine.assemble(blank, engine.FILE_BASE + size + engine.MOVBUF_SIZE, movies)
            found |= {n for n in range(0, engine.BSS_END - engine.FILE_BASE) if done[n] != blank[n]}
        return [range(n, n + 1) for n in sorted(found)]

    def is_movie_table(self, address: int) -> bool:
        """The table's first words are 0 (no movie 0), then the record of MOV001 with its subtitles right behind the table."""
        at = address - engine.FILE_BASE
        words = struct.unpack_from(f"<{moviedata.COUNT}I", self.exe, at)
        return words[0] == 0 and words[4] == 0 and self.exe[at:at + 4 * moviedata.COUNT] == moviedata.layout(address)[:4 * moviedata.COUNT]

    def test_only_these_files_change(self):
        self.assertEqual(set(self.files), CHANGED)

    def test_exe_writes(self):
        hooks = self.hooks()
        self.assertLess(len(hooks), 0x200)
        texts = []
        for name in self.rows:
            if name.startswith("exe:"):
                at = 0x80000000 + int(name[4:], 16) - engine.FILE_BASE
                texts.append(range(at, self.old.index(b"\0", at)))
        payload = range(engine.CODE - engine.FILE_BASE, len(self.exe))
        gap = self.exe[len(self.old):engine.CODE - engine.FILE_BASE]
        self.assertFalse(any(gap), "the BSS must load as zeros")
        errors, _ok = romdiff.check(self.old, self.exe, [HEADER_SIZE, *hooks, *texts, range(len(self.old), payload.stop)], [])
        self.assertEqual(errors[:10], [])
        inside = {n for r in texts for n in r}
        self.assertFalse([hex(r.start) for r in hooks if r.start in inside], "a hook in a string")

    def test_every_exe_string_is_in(self):
        for name, row in self.rows.items():
            if name.startswith("exe:"):
                code = self.exe[0x80000000 + int(name[4:], 16) - engine.FILE_BASE:][:3]
                self.assertEqual(self.inserted(code), insert.encode(row["en"], row["box"]), name)

    def inserted(self, raw: bytes) -> bytes:
        if raw[:1] != b"\x04":
            return raw
        at = self.strings[(raw[1] & 31) << 5 | raw[2] & 31] - engine.FILE_BASE
        return self.exe[at:self.exe.index(b"\0", at)]

    def test_names(self):
        old = [unpacked(r) for r in entries(original("DATA/STATUS.BPE"))]
        new = [unpacked(r) for r in entries(self.files["DATA/STATUS.BPE"])]
        self.assertEqual([len(t) for t in old], [len(t) for t in new])
        seen = 0
        for name, _kind, field in extract.names(old):
            table, record = int(name[3]), int(name[5:])
            at = record * extract.RECORDS[table][0]
            got = new[table][at:at + len(field)]
            if name in self.rows:
                seen += 1
                self.assertEqual(self.inserted(got.split(b"\0")[0]), insert.encode(self.rows[name]["en"], ""), name)
                self.assertFalse(any(got[len(got.split(b"\0")[0]):]), name)
            old[table] = old[table][:at] + got + old[table][at + len(field):]
        self.assertEqual(seen, sum(name.startswith("sta") for name in self.rows))
        self.assertEqual(old, new, "something besides the names changed")

    def test_scripts(self):
        old, new = entries(original("DATA/TALK.BPE")), entries(self.files["DATA/TALK.BPE"])
        speakers = {row["jp"]: row["en"] for name, row in self.rows.items() if name.startswith("spk:")}
        self.assertEqual(len(old), len(new))
        lines, windows, named = 0, {}, {}
        for number, (a, b) in enumerate(zip(old, new), 1):
            if a == b:
                continue
            missed = None
            for two, one in insert.paired(number, unpacked(b), unpacked(a)):
                if one is None:  # a name plate the original forgot: only here may the build add an instruction
                    self.assertEqual((two.op, two.flags, len(two.args)), (0x59, 0, 1))
                    missed = two.args[0][1][:-1]
                    continue
                if missed:
                    named[number, one.off], missed = missed, None
                self.assertEqual((one.op, one.flags, len(one.args)), (two.op, two.flags, len(two.args)))
                goals = tak.targets(one)  # branches move with the text
                was, now = (tuple(v for k, (kind, v) in enumerate(i.args) if kind != "s" and k not in goals) for i in (one, two))
                if was != now:
                    self.assertIn((one.op, was[:4], now[:4]), WINDOWS, f"{number}:{one.off:04x}")
                    windows[one.op] = windows.get(one.op, 0) + 1
                if one.op not in tak.TEXT_OPS:
                    continue
                name = f"{number:03d}:{one.off:04x}"
                was, now = one.args[-1][1][:-1], two.args[-1][1][:-1]
                text = speakers.get(gametext.decode(was)) if one.op == 0x59 else self.rows.get(name, {}).get("en")
                lines += one.op != 0x59 and text is not None
                self.assertEqual(now, insert.encode(text, "") if text else was, name)
        self.assertEqual(lines, sum(name[:3].isdigit() for name in self.rows))
        self.assertEqual(named, {k: insert.encode(speakers[name], "") for k, name in extract.MISSED_NAMES.items()})
        self.assertEqual(windows, {0x1A: 19, 0x1B: 34, 0x52: 34}, "a name window is erased as often as it opens")

    def test_pictures(self):
        for name, numbers in {**pictures.CARDS, "WALL3": (0,)}.items():
            old, new = entries(original(f"DATA/{name}.BPE")), entries(self.files[f"DATA/{name}.BPE"])
            self.assertEqual({n for n, (a, b) in enumerate(zip(old, new, strict=True)) if a != b}, set(numbers), name)
            for n in numbers:
                a, b = unpacked(old[n]), unpacked(new[n])
                self.assertEqual((len(a), a[:pictures.HEAD]), (len(b), b[:pictures.HEAD]))
                clear = struct.unpack_from("<256H", b, pictures.HEAD)
                if name != "WALL3":  # one see-through colour, and it is the background
                    self.assertEqual((clear[0], b[pictures.PIXELS]), (0, 0))
                    self.assertNotIn(0, set(clear[1:max(b[pictures.PIXELS:]) + 1]))
                want = redraw.publisher() if name == "WALL3" else Image.open(redraw.OUT / f"{name}_{n}.png")
                # measured: its own redraw 5 at most (fewer colours), any other card or logo 16 at least
                self.assertLess(self.apart(b, want), 8,f"{name} {n} is not its own redraw")

    @staticmethod
    def apart(tim: bytes, want: Image.Image) -> float:
        """Mean difference of a picture on the disc from the redraw, over the pixels where either is not black."""
        table, raw = gfx.palette(tim[pictures.HEAD:pictures.HEAD + pictures.CLUT]), want.convert("RGB").tobytes()
        got = [table[n][:3] for n in tim[pictures.PIXELS:]]
        pairs = [(a, b) for a, b in zip(got, zip(raw[::3], raw[1::3], raw[2::3]), strict=True) if any(a) or any(b)]
        return sum(abs(x - y) for a, b in pairs for x, y in zip(a, b)) / (3 * len(pairs))

    def test_no_jump_into_a_hook(self):
        """A hook of two instructions (j, nop) must not be entered at the second: no branch, jump or pointer goes there."""
        def words(data):
            return struct.unpack_from(f"<{(CODE.stop - CODE.start) // 4}I", data, CODE.start - engine.FILE_BASE)
        old, new = words(self.old), words(self.exe)
        second = {a + 4 for a, was, now in zip(CODE, old, new) if was != now and now >> 26 == 2 and 0x80000000 | (now & 0x3FFFFFF) << 2 >= engine.CODE}
        self.assertGreaterEqual(len(second), 7)
        goals = {w for at in range(0, len(self.old) - 3, 4) for w in struct.unpack_from("<I", self.old, at)}
        for a, w in zip(CODE, old):
            if w >> 26 in (1, 4, 5, 6, 7):
                goals.add(a + 4 + 4 * ((w & 0xFFFF ^ 0x8000) - 0x8000))
            elif w >> 26 in (2, 3):
                goals.add(0x80000000 | (w & 0x3FFFFFF) << 2)
        self.assertEqual([hex(a) for a in sorted(second & goals)], [])


if __name__ == "__main__":
    unittest.main()
