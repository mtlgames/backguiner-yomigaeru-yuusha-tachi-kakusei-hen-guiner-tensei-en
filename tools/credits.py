"""The scrolling credits of MOV031 and MOV032 as one tall strip, and how far they scroll in each frame.

    python -X utf8 tools/credits.py [Y0 Y1]      -> work/mov/credits_MOV031.png, credits_MOV032.png, credits_scroll.tsv

The names scroll up on plain black under the picture, rows Y0 to Y1 of the screen (default 124 to 240). Run
tools/movies.py first. credits_scroll.tsv: movie, frame, the strip row at the screen's row Y0.
"""
import subprocess
import sys
from pathlib import Path

import numpy as np
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
MOV = ROOT / "work/mov"
W, H = 320, 240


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


def strip(name: str, y0: int, y1: int) -> tuple[np.ndarray, list[int]]:
    fr, h = frames(name, y0, y1), y1 - y0
    moves = [shift(a.max(axis=2), b.max(axis=2)) for a, b in zip(fr, fr[1:])]
    seen = [m for m in moves if m >= 0]
    print(f"{name}: {len(fr)} frames, rows per frame {dict(zip(*np.unique(seen, return_counts=True)))}")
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


def main() -> int:
    y0, y1 = map(int, sys.argv[1:3]) if len(sys.argv) > 2 else (124, 240)
    lines = []
    for name in ("MOV031", "MOV032"):
        image, pos = strip(name, y0, y1)
        Image.fromarray(image).save(MOV / f"credits_{name}.png")
        lines += [f"{name}\t{n}\t{p}" for n, p in enumerate(pos)]
        print(f"  strip {image.shape[0]} rows")
    (MOV / "credits_scroll.tsv").write_text("\n".join(lines) + "\n", encoding="utf-8", newline="\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
