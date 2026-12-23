"""Phase 8 check: QA of the English discs in the emulator. The parts run side by side; exit 0 only if all hold.

    python -X utf8 tools/phase8.py [--no-smoke]

- tour: a shot of every scene, edited save, string, movie line and stress save, all newer than the discs in build/
- verdicts: qa_gate.py check, a current ok or fixed for every review sheet (tools/debug/qasheets.py) on this build
- coverage: tools/debug/cover.py, every translated string drawn and nothing in the Japanese font
- centred: the skill's inkbox.py on the menus, page boxes and cards that the original centres (CENTRED)
- story: tools/phase6.py, every chapter read again since its last change
- smoke: both discs boot
How to make the tour again after a change: docs/re/debug.md, QA tour.
"""
import argparse
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
sys.path.append(str(ROOT / "tools/debug"))
import movtour  # noqa: E402
import stress  # noqa: E402
from skill import SCRIPTS  # noqa: E402

SUMS = ROOT / "build/backguiner_en.sha1"
PY = [sys.executable, "-X", "utf8"]
WHITE = ["--ink", "248,248,248", "--diff", "40"]
# {shot: (rectangles x,y,w,h inside the window, one per centred line; options)}
CENTRED = {
    "en1/system.png": ([f"40,{y},72,14" for y in (89, 105, 121, 137, 153)], WHITE),
    "en1/config.png": ([f"72,{y},72,14" for y in (105, 121, 137)], WHITE),
    "en1/events.png": (["238,20,70,24"], WHITE),
    "en1/songs.png": (["238,20,70,24"], WHITE),
    "en1/title.png": (["60,170,200,30"], WHITE),
    **{f"en{1 if n < 6 else 2}/stage{n}.png": (["0,60,320,24", "0,100,320,80"], ["--ink", "255,255,255", "--diff", "20"])
       for n in range(1, 10)},
}


def scenes(name: str) -> list[str]:
    lines = (ROOT / "tools/debug" / name).read_text(encoding="utf-8").splitlines()
    return [ln.split("\t")[0] for ln in lines if ln and not ln.startswith("#")]


def tour() -> tuple[bool, str]:
    built, bad = SUMS.stat().st_mtime, []
    shots = [ROOT / "work/states" / d / f"{s}.png" for d, t in (("en1", "scenes_disc1.tsv"), ("en2", "scenes_disc2.tsv"),
                                                               ("en_saves", "scenes_saves.tsv")) for s in scenes(t)]
    shots += [ROOT / "work/qa/movies" / m / f"m{n:05d}.png" for m, frames in movtour.wanted().items() for n in frames]
    shots += [ROOT / "work/qa/stress/en" / c / f"{k:02d}_{s}.png" for c, (_e, steps) in stress.CASES.items()
              for k, s in enumerate((s for s in steps if isinstance(s, str)), 1)]
    shots += [ROOT / f"work/qa/boot/en{n}/f000840.png" for n in (1, 2)]
    shots.append(ROOT / "work/qa/view_en/strings.tsv")
    ended = {m for m in movtour.wanted() if (ROOT / f"work/qa/movies/{m}.png").is_file()}
    for p in shots:
        if p.parent.parent.name == "movies" and not p.is_file() and p.parent.name in ended:
            continue  # movtour.py passed the movie: the player leaves out its last frames
        if not p.is_file() or p.stat().st_mtime < built:
            bad.append(p.relative_to(ROOT).as_posix())
    return not bad, f"{len(shots)} shots" + (f", {len(bad)} missing or older than the build: {' '.join(bad[:8])}" if bad else "")


def command(*args: str) -> tuple[bool, str]:
    r = subprocess.run([*PY, *args], cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    return r.returncode == 0, "\n".join((r.stdout + r.stderr).strip().splitlines()[-1 if r.returncode == 0 else -25:])


def centred() -> tuple[bool, str]:
    def one(item):
        shot, (rects, options) = item
        ok, text = command(str(Path(SCRIPTS) / "inkbox.py"), f"work/states/{shot}", *rects, "--tol", "4", *options)
        return ok, f"{shot}: {text}"
    with ThreadPoolExecutor(4) as pool:
        got = list(pool.map(one, CENTRED.items()))
    return all(ok for ok, _t in got), "\n".join(t for ok, t in got if not ok) or f"{len(got)} shots"


def smoke(n: int) -> tuple[bool, str]:
    return command(str(Path(SCRIPTS) / "emu.py"), f"build/backguiner_en_disc{n}.cue", "--out", f"work/qa/smoke_en{n}",
                   "--route", "tools/routes/boot.txt", "--smoke")


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--no-smoke", action="store_true")
    args = ap.parse_args()
    gate = str(Path(SCRIPTS) / "qa_gate.py")
    jobs = {
        "tour": tour,
        "verdicts": lambda: command(gate, "check", "work/qa/manifest.tsv", "work/qa/verdicts", "--polish", "docs/polish.md"),
        "coverage": lambda: command("tools/debug/cover.py"),
        "centred": centred,
        "story": lambda: command("tools/phase6.py"),
    }
    if not args.no_smoke:
        jobs |= {"smoke 1": lambda: smoke(1), "smoke 2": lambda: smoke(2)}

    def timed(job):
        start = time.time()
        return *job(), time.time() - start

    passed = True
    with ThreadPoolExecutor(len(jobs)) as pool:
        for name, (ok, text, secs) in zip(jobs, pool.map(timed, jobs.values())):
            passed &= ok
            print(f"{'ok  ' if ok else 'FAIL'} {name} ({secs:.0f}s): {text}", flush=True)
    print("phase 8 ok" if passed else "phase 8 NOT ok")
    return 0 if passed else 1


if __name__ == "__main__":
    sys.exit(main())
