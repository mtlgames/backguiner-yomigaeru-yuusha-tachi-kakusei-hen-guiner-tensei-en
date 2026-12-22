"""The English build writes only where it may, and everything it should: the EXE by address, archives by entry.

The images themselves: test_build_discs.py.
"""
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path += [str(ROOT), str(ROOT / "tools")]

import bpe  # noqa: E402
import build  # noqa: E402
import disc  # noqa: E402
import engine  # noqa: E402
import extract  # noqa: E402
import gametext  # noqa: E402
import insert  # noqa: E402
import moviedata  # noqa: E402
import pictures  # noqa: E402
import romdiff  # noqa: E402
import tak  # noqa: E402

HAVE = disc.cue(1) and disc.cue(2)
CHANGED = {"EXE", "DATA/STATUS.BPE", "DATA/TALK.BPE", "DATA/WALL1.BPE", "DATA/WALL2.BPE", "DATA/WALL3.BPE"}
HEADER_SIZE = range(0x1C, 0x20)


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
        lines = 0
        for number, (a, b) in enumerate(zip(old, new), 1):
            if a == b:
                continue
            for one, two in zip(*(tak.parse(unpacked(raw))[2] for raw in (a, b)), strict=True):
                self.assertEqual((one.op, one.flags, len(one.args)), (two.op, two.flags, len(two.args)))
                if one.op not in tak.TEXT_OPS:
                    continue
                name = f"{number:03d}:{one.off:04x}"
                was, now = one.args[-1][1][:-1], two.args[-1][1][:-1]
                text = speakers.get(gametext.decode(was)) if one.op == 0x59 else self.rows.get(name, {}).get("en")
                lines += one.op != 0x59 and text is not None
                self.assertEqual(now, insert.encode(text, "") if text else was, name)
        self.assertEqual(lines, sum(name[:3].isdigit() for name in self.rows))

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


if __name__ == "__main__":
    unittest.main()
