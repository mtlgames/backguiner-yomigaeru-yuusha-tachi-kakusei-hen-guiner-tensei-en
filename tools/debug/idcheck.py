"""Marker build: is the id of every string readable in its shots? Compares pixels, so no one has to read 3000 shots.

    python -X utf8 tools/debug/idcheck.py [DIR]      (work/qa/view_marker: what view.py --build marker wrote)

A string passes if the letters of its label (tools/marker.py) stand in one of its shots, in any bright colour, with
nothing else bright between them. Exit 1 if one doesn't.
"""
import sys
from concurrent.futures import ProcessPoolExecutor
from functools import cache
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import extract  # noqa: E402
import font  # noqa: E402
import gametext  # noqa: E402
import insert  # noqa: E402
import marker  # noqa: E402

BRIGHT = 180  # the strongest channel of a letter; shadows, window colours and the menu cursor are darker
BOLD = "[f1000]"
# More lines than the viewer's window: the first one is gone when the page is shot. Their own scenes show them.
TALL = {"exe:013364": "work/states/marker1/system.png", "007:2c78": "work/states/marker1/goal7_child.png"}


@cache
def glyphs():
    return font.glyphs()


def picture(text: str, bold: bool) -> np.ndarray:
    columns = []
    for char in text:
        advance, rows = glyphs()[char]
        if bold:
            advance, rows = advance + 1, [r | r >> 1 for r in rows]
        columns += [[r >> 15 - x & 1 for r in rows] for x in range(advance)]
    ink = np.array(columns, bool).T
    return ink[np.flatnonzero(ink.any(1))[0]:np.flatnonzero(ink.any(1))[-1] + 1, :-1]  # without the last gap


@cache
def bright(path: Path) -> np.ndarray:
    with Image.open(path) as im:
        return np.asarray(im.convert("RGB")).max(2) > BRIGHT


def shows(path: Path, text: str) -> bool:
    screen, ink = bright(path), picture(text.removeprefix(BOLD), text.startswith(BOLD))
    h, w = ink.shape
    windows = np.lib.stride_tricks.sliding_window_view(screen, w, axis=1)
    fits = np.ones((screen.shape[0] - h + 1, windows.shape[1]), bool)
    for y in range(h):
        rows = windows[y:y + fits.shape[0]]
        at = np.nonzero(fits)
        if not at[0].size:
            return False
        fits[at] = (rows[at] == ink[y]).all(1)
    return bool(fits.any())


def check(job: tuple[Path, str, list[str], str]) -> str | None:
    folder, name, shots, text = job
    return None if any(shows(folder / s, text) for s in shots) else name


def wanted(name: str, row: dict) -> str:
    """What to look for: the label, or the part of it before the first code or printf field."""
    text = marker.text(name, row["jp"], row["box"])
    words = gametext.TOKEN.sub(" ", gametext.FIELD.sub(" ", text)).split()
    return (BOLD if text.startswith(BOLD) else "") + words[0]


def main() -> int:
    folder = Path(sys.argv[1]) if len(sys.argv) > 1 else ROOT / "work/qa/view_marker"
    rows, jobs, bare = extract.load(), [], []
    speakers = {r["jp"]: i for i, r in rows.items() if r["box"] == "speaker"}
    originals = marker.speaker_ids(speakers)
    for line in (folder / "strings.tsv").read_text(encoding="utf-8").rstrip("\n").split("\n")[1:]:
        name, shots, _text = line.split("\t", 2)
        name = originals.get(name, name)
        if name not in rows:
            bare.append(name)
            continue
        if rows[name]["box"] == insert.TITLE_BOX:
            continue  # the BIOS draws it, in its own font
        shots = [ROOT / TALL[name]] if name in TALL else shots.split()
        jobs.append((folder, name, shots, wanted(name, rows[name])))
    with ProcessPoolExecutor(6) as pool:
        missing = [n for n in pool.map(check, jobs, chunksize=32) if n]
    print(f"{len(jobs) - len(missing)} of {len(jobs)} strings show their id")
    if bare:
        print(f"data that the viewer takes for text (docs/re/text.md), so it has no id: {' '.join(bare)}")
    if missing:
        print(f"id not found: {' '.join(missing[:60])}")
    return 1 if missing or not jobs else 0


if __name__ == "__main__":
    sys.exit(main())
