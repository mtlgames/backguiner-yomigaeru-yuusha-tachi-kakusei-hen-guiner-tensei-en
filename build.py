"""Build the English discs: build/backguiner_en_disc1.bin/.cue and disc2.

    python -X utf8 build.py [1|2 ...]        (default: both, side by side)

Checks the dumps against rom.sha1 first. edits() collects every changed file; while it returns nothing, the build is
the identity build and its images equal the dumps.
"""
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
sys.path.append(str(ROOT / "tools"))

import check_rom  # noqa: E402
import disc  # noqa: E402


def edits(number: int) -> dict[str, bytes]:
    """{path on the disc: new bytes} for one disc. Phases 5-7 add the script, the EXE and the graphics here."""
    return {}


def build(number: int) -> str:
    image = ROOT / "build" / f"backguiner_en_disc{number}.bin"
    disc.pack(number, edits(number), image)
    return f"{image.relative_to(ROOT).as_posix()}  sha1 {check_rom.sha1(image)}  {time.strftime('%Y-%m-%d %H:%M:%S')}"


def main() -> int:
    numbers = [int(a) for a in sys.argv[1:]] or [1, 2]
    check_rom.check()
    with ThreadPoolExecutor(2) as pool:
        for line in pool.map(build, numbers):
            print(line)
    return 0


if __name__ == "__main__":
    sys.exit(main())
