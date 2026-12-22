"""Unpack the movies for work: raw sectors ffmpeg can read, and their sound.

    python -X utf8 tools/movies.py            work/mov/NAME.str (2352-byte sectors) and NAME.wav for every movie
    python -X utf8 tools/movies.py --frames NAME T0 T1 [FPS]   work/mov/frames/NAME_SSSS.png between two times

The files on the disc are 2336-byte sectors (disc.tree). 320x240, 15 frames a second; BTL.STR is 192x144.
"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import disc  # noqa: E402

OUT = ROOT / "work/mov"
SYNC = b"\x00" + b"\xff" * 10 + b"\x00" + b"\x00\x02\x00\x02"  # sync and a dummy header; ffmpeg ignores the time in it


def sources() -> dict[str, Path]:
    """Name -> file; the movies on both discs are the same file there."""
    return {p.stem: p for n in (1, 2) for p in sorted((disc.tree(n) / "ZMOV").glob("*.STR"))}


def raw(name: str) -> Path:
    path = OUT / f"{name}.str"
    if not path.exists():
        data = sources()[name].read_bytes()
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(b"".join(SYNC + data[i:i + 2336] for i in range(0, len(data), 2336)))
    return path


def ffmpeg(*args: str) -> None:
    subprocess.run(["ffmpeg", "-v", "error", "-y", *args], check=True)


def main() -> int:
    if "--frames" in sys.argv:
        name, start, end, *fps = sys.argv[2:]
        (OUT / "frames").mkdir(parents=True, exist_ok=True)
        ffmpeg("-f", "psxstr", "-i", str(raw(name)), "-vf", f"select='between(t,{start},{end})',fps={fps[0] if fps else 1}",
               str(OUT / f"frames/{name}_{float(start):06.1f}_%03d.png"))
        return 0
    for name in sources():
        wav = OUT / f"{name}.wav"
        if not wav.exists():
            try:
                ffmpeg("-f", "psxstr", "-i", str(raw(name)), "-vn", str(wav))
            except subprocess.CalledProcessError:
                print(f"{name}: no sound extracted")
                continue
        print(f"{name}: {wav.stat().st_size / 1e6:.1f} MB of sound")
    return 0


if __name__ == "__main__":
    sys.exit(main())
