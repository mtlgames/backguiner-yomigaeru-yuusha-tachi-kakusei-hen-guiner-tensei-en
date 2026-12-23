"""Build the English discs: build/backguiner_en_disc1.bin/.cue and disc2.

    python -X utf8 build.py [1|2 ...] [--marker] [--qa ID=text ...]      (default: both discs, side by side)

    --marker   every line shows its own id instead (tools/marker.py): build/backguiner_marker_disc<N>
    --qa       one line replaced for a test, over script/ or the markers: build/backguiner_qa_disc<N>

Checks the dumps against rom.sha1 first. files() collects every changed file; with none, the image equals the dump.
Changed files are kept in work/build/<name>/ too, for tools/debug/view.py.
"""
import argparse
import sys
import time
from concurrent.futures import ProcessPoolExecutor, ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parent
SUMS = ROOT / "build/backguiner_en.sha1"
sys.path.append(str(ROOT / "tools"))

import check_rom  # noqa: E402
import disc  # noqa: E402
import extract  # noqa: E402
import insert  # noqa: E402
import pictures  # noqa: E402


def files(marker: bool = False, qa: dict[str, str] | None = None) -> dict[str, bytes]:
    """{path on the disc: new bytes}, the same on both discs; "EXE" stands for the executable."""
    if marker:
        import marker as marker_text
        texts = marker_text.texts()
    else:
        texts = {name: row["en"] for name, row in extract.load().items() if row["en"]}
    with ProcessPoolExecutor(1) as other:  # each takes a few seconds and neither needs the other
        images = other.submit(pictures.files)
        text = insert.files(texts | (qa or {}))
        return images.result() | text


def build(number: int, name: str, changed: dict[str, bytes]) -> str:
    image = ROOT / "build" / f"backguiner_{name}_disc{number}.bin"
    disc.pack(number, {disc.EXE[number] if path == "EXE" else path: data for path, data in changed.items()}, image)
    return f"{image.relative_to(ROOT).as_posix()}  sha1 {check_rom.sha1(image)}  {time.strftime('%Y-%m-%d %H:%M:%S')}"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("discs", nargs="*", type=int, choices=(1, 2), default=[1, 2])
    ap.add_argument("--marker", action="store_true")
    ap.add_argument("--qa", action="append", default=[], metavar="ID=TEXT")
    args = ap.parse_args()
    check_rom.check()
    name = "qa" if args.qa else "marker" if args.marker else "en"
    changed = files(args.marker, dict(q.split("=", 1) for q in args.qa))
    kept = ROOT / "work/build" / name
    for path, data in changed.items():
        (kept / path).parent.mkdir(parents=True, exist_ok=True)
        (kept / path).write_bytes(data)
    with ThreadPoolExecutor(2) as pool:
        lines = list(pool.map(lambda n: build(n, name, changed), args.discs))
    if name == "en":  # one file that changes with either disc: what the review gate watches
        sums = dict(line.split()[::-1] for line in SUMS.read_text(encoding="ascii").splitlines()) if SUMS.is_file() else {}
        sums |= {Path(line.split()[0]).name: line.split()[2] for line in lines}
        text = "".join(f"{sums[k]}  {k}\n" for k in sorted(sums))
        if not SUMS.is_file() or SUMS.read_text(encoding="ascii") != text:  # its date says since when the discs are these
            SUMS.write_text(text, encoding="ascii", newline="\n")
    print("\n".join(lines))
    return 0


if __name__ == "__main__":
    sys.exit(main())
