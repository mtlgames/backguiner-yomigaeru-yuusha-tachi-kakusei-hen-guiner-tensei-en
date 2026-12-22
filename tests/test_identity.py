"""Unpack, then repack with no edits: archives and compressed blocks come back byte for byte (discs: test_identity_discs.py).

Skipped without the dumps.
"""
import os
import sys
import unittest
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))

import bpe  # noqa: E402
import disc  # noqa: E402

HAVE = disc.cue(1)
WORKERS = max(2, min(8, (os.cpu_count() or 4) // 2))
SMALL = {"BG.BPE", "EFF0.BPE", "EFF2.BPE", "PARTS.BPE", "PILOT.BPE", "SE2.PAC", "SPR3.BPE", "STATUS.BPE"}  # align 4


def repacks(raw: bytes) -> bool:
    return bpe.compress(bpe.decompress(raw)) == raw


@unittest.skipUnless(HAVE, "no dumps in rom/")
class IdentityTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = disc.tree(1) / "DATA"  # disc 2 holds the same files (test_formats)

    def archives(self):
        found = sorted(p for p in self.data.iterdir() if p.suffix in (".BPE", ".PAC"))
        self.assertEqual(len(found), 24)
        return found

    def test_archives(self):
        for path in self.archives():
            arc = path.read_bytes()
            align = 4 if path.name in SMALL else 0x800
            if path.name == "FACE.BPE":
                rows = bpe.face_entries(arc)
                got = bpe.pack([arc[o:o + s] for _, o, s in rows], align, [i for i, _, _ in rows])
            else:
                got = bpe.pack([arc[o:o + s] for o, s in bpe.entries(arc)], align)
            self.assertTrue(got == arc, path.name)  # not assertEqual: its diff of megabytes never ends

    def test_every_compressed_block(self):
        # found by their magic, so the archives inside WALL1.BPE are covered too
        found = {}
        total = 0
        for path in self.archives():
            arc = path.read_bytes()
            pos = arc.find(bpe.MAGIC)
            while pos >= 0:
                if bpe.is_block(arc[pos:pos + bpe.HEADER]):
                    size = bpe.HEADER + int.from_bytes(arc[pos + 12:pos + 16], "little")
                    found.setdefault(arc[pos:pos + size], f"{path.name} at {pos:#x}")
                    total += 1
                pos = arc.find(bpe.MAGIC, pos + 1)
        self.assertEqual(total, 910)
        raws = sorted(found, key=len, reverse=True)
        with ProcessPoolExecutor(WORKERS) as pool:
            bad = [found[raw] for raw, ok in zip(raws, pool.map(repacks, raws)) if not ok]
        self.assertEqual(bad, [], f"{len(bad)} of {len(raws)}")


if __name__ == "__main__":
    unittest.main()
