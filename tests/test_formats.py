"""The formats in docs/re/ hold for every file of the original discs (skipped without the dumps)."""
import filecmp
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))

import bpe  # noqa: E402
import disc  # noqa: E402
import tak  # noqa: E402

HAVE = disc.cue(1) and disc.cue(2)


def decoded(raw: bytes) -> bytes:
    return bpe.decompress(raw) if bpe.is_block(raw) else raw


@unittest.skipUnless(HAVE, "no dumps in rom/")
class FormatTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.one, cls.two = disc.tree(1), disc.tree(2)
        cls.data = cls.one / "DATA"

    def entries(self, name):
        arc = (self.data / name).read_bytes()
        self.assertEqual(struct.unpack_from("<I", arc, 4)[0], len(arc), name)
        return [arc[o:o + s] for o, s in bpe.entries(arc)]

    def test_discs_share_data_and_code(self):
        same = [(self.one / disc.EXE[1], self.two / disc.EXE[2])]
        same += [(f, self.two / "DATA" / f.name) for f in self.data.iterdir()]
        for a, b in same:
            self.assertTrue(filecmp.cmp(a, b, shallow=False), a.name)

    def test_small_archives_unpack(self):
        # decompress() itself checks the header's packed and unpacked sizes
        for name in ("TALK.BPE", "STATUS.BPE", "PARTS.BPE", "BG.BPE", "ADV.BPE", "EFF0.BPE", "PILOT.BPE", "WALL2.BPE"):
            for raw in self.entries(name):
                if raw:
                    self.assertTrue(decoded(raw), name)

    def test_scripts_parse_to_the_last_byte(self):
        scripts = [decoded(r) for r in self.entries("TALK.BPE") if r]
        self.assertEqual(len(scripts), 54)
        self.assertLessEqual(max(map(len, scripts)), 0x5000)
        branches = texts = 0
        for data in scripts:
            _count, slots, code = tak.parse(data)
            starts = {i.off for i in code}
            self.assertTrue(all(s in starts for s in slots if s))
            for ins in code:
                for k in tak.targets(ins):
                    value = ins.args[k][1]
                    if value >= 0x100:
                        self.assertIn(value, starts, f"op {ins.op:02x} at {ins.off:#x}")
                        branches += 1
                strings = [v for kind, v in ins.args if kind == "s"]
                self.assertEqual(bool(strings), ins.op in tak.TEXT_OPS)
                for s in strings:
                    self.assertEqual(s.index(0), len(s) - 1)
                    s[:-1].decode("cp932")
                    texts += 1
        self.assertEqual((branches, texts), (803, 2566))

    def test_status_names(self):
        for raw, size in zip(self.entries("STATUS.BPE"), (34, 50, 32)):
            table = decoded(raw)
            self.assertEqual(len(table) % size, 0)
            for i in range(len(table) // size):
                name = table[i * size:i * size + 17]
                self.assertEqual(name[16], 0)
                name.rstrip(b"\0").decode("cp932")

    def test_font_sizes(self):
        sizes = [len(decoded(r)) for r in self.entries("PARTS.BPE")]
        self.assertEqual(sizes[:3], [256 * 8, 3489 * 18, 80 * 18])


if __name__ == "__main__":
    unittest.main()
