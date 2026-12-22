"""Plays movies in the emulator from a cold boot: a shot of every subtitle and card, credits every 4 seconds, and the pace.

    python -X utf8 tools/debug/movtour.py [MOV003 ...]      default: every movie with English in it
    --rom          the original discs: the pace to compare with
    --jobs N (5)  --out DIR (work/qa/movies, with --rom work/qa/movies_jp)

DIR/MOV003/m<frame>.png are the shots (movie frames, from 0), DIR/MOV003.png the sheet, DIR/pace.tsv: movie, frames played,
frames left out by the player, screen frames from first to last. Exit 1 when a movie didn't play to its end or a shot is missing.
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
import moviedata  # noqa: E402
import movtext  # noqa: E402
from skill import SCRIPTS  # noqa: E402

COLS, CREDITS_EVERY = 5, 60


def wanted() -> dict[str, list[int]]:
    """{movie: frames to look at}: the middle of each subtitle, a card's strongest frame and its last ones, the credits."""
    out: dict[str, set[int]] = {}
    subs = movtext.table("subs.tsv")
    for movie in {r["id"][:6] for r in subs}:
        out[movie] = {(a + b) // 2 for a, b, _t in moviedata.spans([r for r in subs if r["id"].startswith(movie)])}
    for r in movtext.cards():
        first, last = int(r["first"]), int(r["last"])
        out.setdefault(r["id"][:6], set()).update((first, (first + last) // 2, last, last + 3))
    for movie in ("MOV031", "MOV032"):
        at = [int(r["frame"]) for r in movtext.table("scroll.tsv") if r["movie"] == movie]
        out.setdefault(movie, set()).update(range(at[0], at[-1], CREDITS_EVERY))
    return {m: sorted(v) for m, v in sorted(out.items())}


def play(movie: str, shots: list[int], args) -> tuple[str, bool, str]:
    number, out = int(movie[3:]), args.out / movie
    out.mkdir(parents=True, exist_ok=True)
    for old in [*out.glob("m*.png"), args.out / f"{movie}.png"]:  # nothing of an earlier run may pass for this one
        old.unlink(missing_ok=True)
    side = 2 if number > 19 else 1
    cue = disc.cue(side) if args.rom else ROOT / f"build/backguiner_en_disc{side}.cue"
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "emu.py"), str(cue), "--out", str(out), "--frames", "20000",
                        "--script", "tools/debug/warp.lua", "--script", "tools/debug/movtour.lua", "--var", f"SCENE='{movie.lower().replace('mov0', 'mov')}'",
                        "--var", f"MOVIE_SHOTS={{{','.join(map(str, shots))}}}"],
                       cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode:
        return movie, False, f"emu.py exit {r.returncode}: {(r.stdout + r.stderr)[-300:]}"
    log = [ln.split() for ln in (out / "log.txt").read_text(encoding="utf-8", errors="replace").splitlines()]
    seen = [(int(ln[1]), int(ln[2])) for ln in log if ln and ln[0] == "M"]
    ended = any(ln and ln[0] == "MOVIE_END" for ln in log)
    if not seen:
        return movie, False, "the movie never started"
    left_out = seen[-1][1] - seen[0][1] + 1 - len(seen)
    files = sorted(out.glob("m*.png"))
    sheet(movie, files, args.out / f"{movie}.png")
    missing = [n for n in shots if n <= seen[-1][1] - 2 and not (out / f"m{n:05d}.png").exists()]
    line = f"{len(seen)}\t{left_out}\t{seen[-1][0] - seen[0][0]}"
    if missing or not ended:
        line += f"\tmissing shots {missing}" if missing else "\tno end"
    return movie, ended and not missing, line


def sheet(movie: str, files: list[Path], path: Path) -> None:
    if not files:
        return
    tiles = [Image.open(f).convert("RGB") for f in files]
    w, h = tiles[0].size
    im = Image.new("RGB", (COLS * (w + 4), -(-len(files) // COLS) * (h + 12)), (0, 90, 0))
    for k, (f, tile) in enumerate(zip(files, tiles)):
        x, y = k % COLS * (w + 4), k // COLS * (h + 12)
        im.paste(tile, (x, y + 12))
        ImageDraw.Draw(im).text((x, y), f"{movie} {int(f.stem[1:])}", (255, 255, 0))
    im.save(path)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("movies", nargs="*")
    ap.add_argument("--rom", action="store_true")
    ap.add_argument("--jobs", type=int, default=5)  # 8 beside the test suite ran this machine out of memory
    ap.add_argument("--out", type=Path)
    args = ap.parse_args()
    args.out = (args.out or ROOT / ("work/qa/movies_jp" if args.rom else "work/qa/movies")).resolve()
    todo, bad, rows = wanted(), 0, {}
    pace = args.out / "pace.tsv"
    if pace.exists():
        rows = {ln.split("\t")[0]: ln for ln in pace.read_text(encoding="utf-8").splitlines()[1:]}
    with ThreadPoolExecutor(args.jobs) as pool:
        for movie, ok, line in pool.map(lambda m: play(m, todo.get(m, [30]), args), args.movies or list(todo)):
            bad += not ok
            rows[movie] = f"{movie}\t{line}"
            print(f"{'ok  ' if ok else 'BAD '} {rows[movie]}", flush=True)
    pace.write_text("\n".join(["movie\tplayed\tleft out\tscreen frames", *(rows[m] for m in sorted(rows))]) + "\n", encoding="utf-8", newline="\n")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
