"""The English discs, built into a temporary folder: each changed file is in, every other one is the original's, sector by sector."""
import gc
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
sys.path += [str(ROOT), str(ROOT / "tools")]

import build  # noqa: E402
import disc  # noqa: E402

HAVE = disc.cue(1) and disc.cue(2)
STEP = 4096  # sectors compared at a time


def same(a: np.ndarray, b: np.ndarray) -> bool:
    """Subheader, data and check codes of all sectors; the first 16 bytes hold the sector's own number."""
    return len(a) == len(b) and all(np.array_equal(a[n:n + STEP, 16:], b[n:n + STEP, 16:]) for n in range(0, len(a), STEP))


@unittest.skipUnless(HAVE, "no dumps in rom/")
class BuiltDiscsTest(unittest.TestCase):
    def differing(self, n: int, own: dict[str, bytes], image: Path) -> list[str]:
        disc.pack(n, own, image)
        a, b = disc.sectors(disc.cue(n).with_suffix(".bin")), disc.sectors(image)
        old, new = disc.files(a), disc.files(b)
        unpacked = {p.relative_to(disc.tree(n)).as_posix() for p in disc.tree(n).rglob("*") if p.is_file()} - {"license_data.dat"}
        self.assertEqual(set(old), unpacked)
        bad = sorted(set(old) ^ set(new))
        for path in set(old) & set(new):
            first, count = new[path]
            if path in own:
                data = b[first:first + count, 24:24 + 2048].tobytes()
                right = data[:len(own[path])] == own[path] and not any(data[len(own[path]):])
            else:
                at, size = old[path]
                right = same(a[at:at + size], b[first:first + count])
            bad += [] if right else [path]
        return bad

    def test_files_on_the_discs(self):
        changed = build.files()
        with tempfile.TemporaryDirectory(prefix="built_", dir=ROOT / "work") as name, ThreadPoolExecutor(2) as pool:
            jobs = [pool.submit(self.differing, n, {disc.EXE[n] if path == "EXE" else path: data for path, data in changed.items()},
                                Path(name) / f"disc{n}.bin") for n in (1, 2)]
            results = [job.result() for job in jobs]
            del jobs
            gc.collect()  # the images are mapped until then, and Windows can't delete a mapped file
        self.assertEqual(results, [[], []])


if __name__ == "__main__":
    unittest.main()
