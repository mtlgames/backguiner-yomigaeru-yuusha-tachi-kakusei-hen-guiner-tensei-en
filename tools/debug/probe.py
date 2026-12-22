"""Plays some warp scenes and sums them up: one line each and one sheet of their final frames. Exit 1 if any was missed.

    python -X utf8 tools/debug/probe.py 1 unit_menu weapons goal3        disc number, scene names (tools/debug/scenes.lua)
    --cue CUE (a build)   --frames N (6000)   --out DIR (work/qa/probe: sheet.png and one folder per scene)

The line shows where each scene was reached and the last strings drawn, as warp.lua logs them ("S <frame> <id> @<caller>").
"""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import disc  # noqa: E402
from skill import SCRIPTS  # noqa: E402

COLS, SIZE = 6, (256, 192)


def play(scene, args):
    """-> (scene, reached?, summary line)"""
    out = args.out / scene
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "emu.py"), str(args.cue or disc.cue(args.disc)),
                        "--out", str(out), "--frames", str(args.frames), "--script", "tools/debug/warp.lua",
                        "--var", f"SCENE='{scene}'", "--var", "SCENE_FLAG=0x8000C010", "--var", "SCENE_VAL=1"],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        return scene, False, f"emu.py exit {r.returncode}: {(r.stdout + r.stderr)[-300:]}"
    log = (out / "log.txt").read_text(encoding="utf-8", errors="replace").splitlines()
    marks = [ln.split() for ln in log if ln.startswith("SCENE_")]
    drawn = [" ".join(ln.split()[1:3]) for ln in log if ln.startswith("S ")][-3:]
    ok = bool(marks) and marks[-1][0] == "SCENE_OK"
    return scene, ok, " ".join(f"{m[0][6:]}@{m[-1]}" for m in marks[-3:]) + "  " + " | ".join(drawn)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("disc", type=int, choices=(1, 2))
    ap.add_argument("scenes", nargs="+")
    ap.add_argument("--cue", type=Path)
    ap.add_argument("--frames", type=int, default=6000)
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--out", type=Path, default=ROOT / "work/qa/probe")
    args = ap.parse_args()
    args.out = args.out.resolve()
    args.out.mkdir(parents=True, exist_ok=True)
    rows = -(-len(args.scenes) // COLS)
    sheet = Image.new("RGB", (SIZE[0] * min(COLS, len(args.scenes)), SIZE[1] * rows))
    missed = 0
    with ThreadPoolExecutor(args.jobs) as pool:
        for i, (scene, ok, line) in enumerate(pool.map(lambda s: play(s, args), args.scenes)):
            missed += not ok
            print(f"{'ok  ' if ok else 'MISS'} {scene:16} {line}", flush=True)
            shot = args.out / scene / "final.png"
            if shot.exists():
                tile = Image.open(shot).convert("RGB").resize(SIZE)
                ImageDraw.Draw(tile).text((3, 1), scene + ("" if ok else " MISS"), fill=(255, 255, 0), stroke_width=1,
                                          stroke_fill=(0, 0, 0))
                sheet.paste(tile, (i % COLS * SIZE[0], i // COLS * SIZE[1]))
    sheet.save(args.out / "sheet.png")
    print(f"{len(args.scenes) - missed} of {len(args.scenes)} reached; {args.out / 'sheet.png'}")
    return 1 if missed else 0


if __name__ == "__main__":
    sys.exit(main())
