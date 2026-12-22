"""Phase 2 check: every scene of both discs from a cold boot, edited saves, and the string viewer. Exit 1 on any miss.

    python -X utf8 tools/debug/regen.py [--build en|marker] [--jobs N] [--resume] [--only scenes|view]

- scenes: the skill's scene_states.py regen on tools/debug/scenes_disc1.tsv and scenes_disc2.tsv: a state and a proof
  shot of each scene in work/states/disc1 and disc2 (a build: work/states/<build>1 and <build>2).
- saves: the game writes two saves through its own save screen (scenes "saved" and "saved_clear" on disc 1),
  tools/debug/save.py edits them (below), and each must load from the title menu and go on playing: --sav-cases.
- view: tools/debug/view.py, every string in the game's own windows.
The originals in rom/ are used unless --build names the discs of build.py in build/. No "$(...)" is needed to run it.
The runs log where every string is drawn (warp.lua, BOXES), for tools/debug/boxlog.py.
"""
import argparse
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
sys.path.append(str(Path(__file__).resolve().parent))
import disc  # noqa: E402
from save import edit  # noqa: E402
from skill import SCRIPTS  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
PROOF = "0x8000C010"
LOAD = "1100 -;6 start;500 -;6 start;300 -;6 circle;500 -;6 circle;100 -;6 circle;900 -"
RUNNING, TURN = "8007F042", "8007B1BE"  # a story script runs; the turn number
# Edited saves. clear: stage N just won, so loading it plays the story of stage N + 1. battle: mid-battle, turn 7.
CASES = {1: [("clear", n) for n in (1, 2, 3, 4)], 2: [("clear", n) for n in (6, 7, 8)]}


def cue(n, build):
    return ROOT / f"build/backguiner_{build}_disc{n}.cue" if build else disc.cue(n)


def states(args, name):
    """Where the states of a run go: work/states/disc1, saves; of a build: marker1, marker_saves."""
    return "work/states/" + (name if not args.build else args.build + name.removeprefix("disc") if name[-1].isdigit()
                             else f"{args.build}_{name}")


def regen(args, n, scenes, out, extra=()):
    """One scene_states.py run -> (exit code, output)."""
    cmd = PY + [str(Path(SCRIPTS) / "scene_states.py"), "regen", str(scenes), "--rom", str(cue(n, args.build)),
                "--warp", "tools/debug/warp.lua", "--out", out, "--jobs", str(args.jobs), "--frames", "3600",
                "--var", "BOXES=1", *(["--var", "GLYPHS=1"] if args.build else []), *extra]
    if args.resume:
        cmd.append("--resume")
    return subprocess.Popen(cmd, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True,
                            encoding="utf-8", errors="replace")


def report(name, proc):
    text = proc.communicate()[0]
    print(f"== {name}: exit {proc.returncode}")
    print("\n".join(text.splitlines()[-1 if proc.returncode == 0 else -25:]), flush=True)
    return proc.returncode


def write_save(args, scene, out):
    """Plays a save scene and keeps the memory card the game wrote."""
    run = ROOT / "work/qa" / f"save_{args.build + '_' if args.build else ''}{scene}"
    r = subprocess.run(PY + [str(Path(SCRIPTS) / "emu.py"), str(cue(1, args.build)), "--out", str(run), "--frames", "3900",
                             "--script", "tools/debug/warp.lua", "--var", f"SCENE='{scene}'", "--var",
                             f"SCENE_FLAG={PROOF}", "--var", "SCENE_VAL=1"], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    if r.returncode or "SCENE_OK" not in (run / "log.txt").read_text(encoding="utf-8", errors="replace"):
        sys.exit(f"{scene}: the game wrote no save\n{r.stdout[-800:]}")
    out.write_bytes((run / "memcard1.mcd").read_bytes())


def scenes(args):
    folder = f"work/saves{'_' + args.build if args.build else ''}"
    saves = ROOT / folder
    saves.mkdir(parents=True, exist_ok=True)
    with ThreadPoolExecutor(2) as pool:
        list(pool.map(lambda job: write_save(args, *job), (("saved_clear", saves / "base_clear.mcd"),
                                                           ("saved", saves / "base_battle.mcd"))))
    for n, cases in CASES.items():
        for _kind, stage in cases:
            edit(saves / "base_clear.mcd", saves / f"disc{n}_clear{stage}.mcd",{"stage": stage, "turn": 1000})
    boost = {"turn": 7}
    for slot in range(1, 8):
        boost |= {f"unit:{slot}.exp": 99, f"unit:{slot}.sync": 2000, f"unit:{slot}.burning": 100}
    edit(saves / "base_battle.mcd", saves / "battle_turn7.mcd", boost)
    sav = ["--sav-route", LOAD, "--sav-flag"]
    runs = {f"disc {n} scenes and saves": regen(args, n, f"tools/debug/scenes_disc{n}.tsv", states(args, f"disc{n}"),
                                                ["--sav-cases", f"{folder}/disc{n}_*.mcd", *sav, f"{RUNNING}=01"])
            for n in (1, 2)}
    runs["battle save"] = regen(args, 1, "tools/debug/scenes_saves.tsv", states(args, "saves"),
                                ["--sav-cases", f"{folder}/battle_*.mcd", *sav, f"{TURN}=07"])
    return max(report(name, proc) for name, proc in runs.items())


def view(args):
    cmd = PY + ["tools/debug/view.py"]
    if args.build:
        cmd += ["--build", args.build, "--out", f"work/qa/view_{args.build}"]
    r = subprocess.run(cmd, cwd=ROOT)
    print(f"== string viewer: exit {r.returncode}")
    return r.returncode


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--build", choices=("en", "marker"))
    ap.add_argument("--jobs", type=int, default=3, help="emulators per disc (two discs run side by side)")
    ap.add_argument("--resume", action="store_true", help="keep scenes already proven by an identical run")
    ap.add_argument("--only", choices=("scenes", "view"))
    args = ap.parse_args()
    codes = [f(args) for name, f in (("scenes", scenes), ("view", view)) if args.only in (None, name)]
    return 1 if any(codes) else 0


if __name__ == "__main__":
    sys.exit(main())
