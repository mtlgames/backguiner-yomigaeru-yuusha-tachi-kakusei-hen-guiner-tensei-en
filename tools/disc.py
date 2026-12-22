"""Unpack the original discs with dumpsxiso into work/disc<N>/ (tree/ and layout.xml), once.

    python -X utf8 tools/disc.py [1|2 ...]        (default: both)
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXE = {1: "SLPS_012.17", 2: "SLPS_012.18"}


def cue(disc: int) -> Path | None:
    return next((ROOT / "rom").glob(f"*(Disc {disc}).cue"), None)


def tree(disc: int) -> Path:
    """work/disc<N>/tree, unpacking it first when it isn't there. Paths in layout.xml stay relative."""
    out = ROOT / "work" / f"disc{disc}"
    done = out / "layout.xml"
    if not done.is_file():
        tool = next((ROOT / "tools" / "mkpsxiso").rglob("dumpsxiso*"), None)
        image = cue(disc)
        if tool is None or image is None:
            raise FileNotFoundError("tools/mkpsxiso or the dump in rom/ is missing (see AGENTS.md)")
        out.mkdir(parents=True, exist_ok=True)
        part = f"work/disc{disc}/layout.part.xml"
        r = subprocess.run([str(tool), "-x", f"work/disc{disc}/tree", "-s", part, str(image)], cwd=ROOT,
                           capture_output=True, text=True, errors="replace")
        if r.returncode:
            raise RuntimeError(f"dumpsxiso failed on disc {disc}:\n{r.stdout[-1500:]}{r.stderr[-500:]}")
        (ROOT / part).replace(done)
    return out / "tree"


if __name__ == "__main__":
    for n in [int(a) for a in sys.argv[1:]] or [1, 2]:
        print(tree(n))
