"""Unpack, then repack with no edits: both disc images come back byte for byte (archives: test_identity.py).

Skipped without the dumps. The images are written to a temporary folder in work/ and removed again.
"""
import mmap
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))

import check_rom  # noqa: E402
import disc  # noqa: E402

HAVE = disc.cue(1) and disc.cue(2)


@unittest.skipUnless(HAVE, "no dumps in rom/")
class DiscIdentityTest(unittest.TestCase):
    def setUp(self):
        disc.tree(1), disc.tree(2)
        tmp = tempfile.TemporaryDirectory(prefix="identity_", dir=ROOT / "work")
        self.addCleanup(tmp.cleanup)
        self.tmp = Path(tmp.name)

    def test_discs(self):
        # against rom.sha1, which test_rom checks the dumps with
        lines = (ROOT / "rom.sha1").read_text(encoding="utf-8").splitlines()

        def rebuilt(n):
            image = self.tmp / f"disc{n}.bin"
            disc.pack(n, {}, image)
            return check_rom.sha1(image)

        with ThreadPoolExecutor(2) as pool:
            for n, got in zip((1, 2), pool.map(rebuilt, (1, 2))):
                want = next(ln.split()[0] for ln in lines if f"(Disc {n}).bin" in ln)
                self.assertEqual(got, want, f"disc {n}")

    def test_a_replaced_file_reaches_the_image(self):
        # else test_discs would pass while every edit was ignored
        marker = b"IDENTITY TEST MARKER"
        path = disc.tree(1) / "DATA/TALK.BPE"
        old = path.read_bytes()
        image = self.tmp / "disc1.bin"
        disc.pack(1, {"DATA/TALK.BPE": old + bytes(0x3000) + marker.ljust(0x800, b"\0")}, image)
        with open(image, "rb") as f, mmap.mmap(f.fileno(), 0, access=mmap.ACCESS_READ) as data:
            self.assertGreater(data.find(marker), 0)
        self.assertEqual(path.read_bytes(), old)
        with self.assertRaises(KeyError):
            disc.pack(1, {"DATA/NONE.BPE": b""}, self.tmp / "never.bin")


if __name__ == "__main__":
    unittest.main()
