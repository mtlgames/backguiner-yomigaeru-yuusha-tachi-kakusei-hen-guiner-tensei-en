"""The scrolling credits of MOV031 and MOV032 as one tall strip, and how far they scroll in each frame.

    python -X utf8 tools/credits.py [Y0 Y1]      -> work/mov/credits_MOV031.png, credits_MOV032.png, movies/scroll.tsv

The names scroll up on plain black under the picture, rows Y0 to Y1 of the screen (default 124 to 240). Run
tools/movies.py first. scroll.tsv is what the engine follows (tools/moviedata.py), straight lines between its points:
  frame     from 0; the first one is where the rows below Y0 have gone black, so the engine may clear them
  row       the strip row at the screen's row Y0. Points are STEP frames apart: that evens out the measurement, which
            jumps up to 6 rows a frame where hardly any text is on screen
  strength  of the text in percent (MOV032 fades out at its end)
"""
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
MOV = ROOT / "work/mov"
W, H, STEP, BLACK = 320, 240, 100, 24


def frames(name: str, y0: int, y1: int) -> np.ndarray:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(MOV / f"{name}.str"), "-vf", f"crop={W}:{y1 - y0}:0:{y0}",
                          "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True,
                         stdin=subprocess.DEVNULL).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, y1 - y0, W, 3)


def shift(a: np.ndarray, b: np.ndarray, most: int = 6) -> int:
    """How many rows b has moved up since a; -1 when neither shows any text."""
    if max(a.max(), b.max()) < 60:
        return -1
    cost = [np.abs(a[s:].astype(int) - b[:len(b) - s]).mean() for s in range(most + 1)]
    return int(np.argmin(cost))


def strip(fr: np.ndarray) -> tuple[np.ndarray, list[int]]:
    h = fr.shape[1]
    grey = fr.max(axis=3)
    moves = [shift(a, b) for a, b in zip(grey, grey[1:])]
    seen = [m for m in moves if m >= 0]
    usual = sum(seen) / max(1, len(seen))
    pos, at, part = [0], 0, 0.0
    for m in moves:
        part += usual if m < 0 else m
        at, part = at + int(part), part - int(part)
        pos.append(at)
    out = np.zeros((pos[-1] + h, W, 3), np.uint8)
    for f, p in zip(fr, pos):
        inner = f[4:-4]
        out[p + 4:p + h - 4] = np.maximum(out[p + 4:p + h - 4], inner) if m_dark(inner) else inner
    return out, pos


def m_dark(rows: np.ndarray) -> bool:
    return rows.max() < 60


def points(fr: np.ndarray, pos: list[int]) -> list[tuple[int, int, int]]:
    """[(frame, row, strength in percent)] for scroll.tsv."""
    peak = fr.max(axis=(1, 2, 3)).astype(int)
    last = len(fr) - 1
    start = 0 if peak[0] < BLACK else int(np.argmax(peak < BLACK))
    lit = int(np.nonzero(peak >= BLACK)[0][-1])  # the last frame with text
    sure = int(np.nonzero(peak >= 60)[0][-1])  # strip() guesses in darker frames
    hold, fade = pos.index(pos[sure]), []
    if sure - hold < STEP:  # still scrolling: the credits go on in the next movie
        hold = last
    else:
        full = peak[hold:hold + 30].max()
        fading = next(n for n in range(hold, lit + 1) if peak[n:].max() < full * 0.98)
        fade = [(n, pos[hold], int(min(100, round(100 * peak[n] / full)))) for n in range(fading, lit + 1)] + [(lit + 1, pos[hold], 0)]
    steps = [n for n in range(start, hold, STEP) if hold - n >= STEP // 2] + [hold]
    return [(n, pos[n], 100) for n in steps] + fade


def main() -> int:
    y0, y1 = map(int, sys.argv[1:3]) if len(sys.argv) > 2 else (124, 240)

    def one(name: str) -> list[str]:
        fr = frames(name, y0, y1)
        image, pos = strip(fr)
        Image.fromarray(image).save(MOV / f"credits_{name}.png")
        print(f"{name}: {len(fr)} frames, strip of {image.shape[0]} rows")
        return ["\t".join(map(str, (name, *p))) for p in points(fr, pos)]

    with ThreadPoolExecutor(2) as pool:
        lines = [line for part in pool.map(one, ("MOV031", "MOV032")) for line in part]
    (ROOT / "movies/scroll.tsv").write_text("\n".join(["movie\tframe\trow\tstrength", *lines]) + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
