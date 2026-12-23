"""Stress saves: the longest names, the highest and lowest numbers and full lists on every menu that shows them.

    python -X utf8 tools/debug/stress.py [names1 weapons3 full low card ...]   default: every case, English disc and original
    --jobs N (4)   --build en: leaves out the original, whose shots don't change

Each case edits the save the game wrote (regen.py: work/saves_en/base_battle.mcd, work/saves/base_battle.mcd), loads it
from the title menu of a cold boot and walks the unit list, status, weapon and pilot pages, the unit menu, the objectives
and the save screen. Shots: work/qa/stress/<en|jp>/<case>/<nn>_<screen>.png (review: qasheets.py stress).
The walk is blind: presses at fixed frames. A case passes when every shot was taken; that a shot shows the screen it is
named after is for the reviewer.
"""
import argparse
import shutil
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
sys.path.append(str(Path(__file__).resolve().parent))
import disc  # noqa: E402
from save import BLOCK, NAME, RECORD, SUM_ALL, Save  # noqa: E402
from skill import SCRIPTS  # noqa: E402

sys.path.append(str(SCRIPTS))
from pool import run_cmd, run_pool  # noqa: E402

COUNT, V_COUNT = 0x21E, 0x80  # units on the player's side: in the header and in the variables
# The widest names of script/status.tsv in the game's font (tools/fit.py), and the units with the widest weapons.
UNITS = [37, 98, 44, 4, 89, 50, 43]
PILOTS = [32, 2, 13, 31, 38, 8, 5]
ARMED = [25, 13, 8, 7, 35, 18, 29]
HIGH = {"level": 99, "hp": 9999, "sync": 2000, "burning": 100, "exp": 99}
LOW = {"level": 1, "hp": 1, "sync": 0, "burning": 0, "exp": 0}
LOAD = [(1100, "-"), (6, "start"), (500, "-"), (6, "start"), (300, "-"), (6, "circle"), (500, "-")]


def squad(save, units, pilots, values, count=7):
    for slot in range(1, count + 1):
        if slot > 7:  # a copy of one of the seven, on a tile of its own
            at, old = save.unit(0, slot), save.unit(0, (slot - 1) % 7 + 1)
            save.card[save.at + at:save.at + at + RECORD] = save.block(old, old + RECORD)
            save.set(f"unit:{slot}.x", 40 + slot % 7)
            save.set(f"unit:{slot}.y", 28 + slot // 7)
        k = (slot - 1) % 7
        for field, value in {"unit": units[k], "pilot": pilots[k], **values}.items():
            save.set(f"unit:{slot}.{field}", value)
    save.put("B", COUNT, count)
    save.put("<h", 0x380 + 2 * V_COUNT, count)


def card(save):
    """Fifteen saves: every chapter and each kind of line the list has, one of them damaged."""
    first = bytes(save.block(0, BLOCK))
    entry = bytes(save.card[128:256])
    kinds = [(n, 1000) for n in range(1, 10)] + [(9, 999), (9, 1), (1, 88), (8, -1), (10, 1000), (4, 999)]
    for k, (stage, turn) in enumerate(kinds, 1):
        frame = bytearray(entry)
        frame[10 + len(NAME):10 + len(NAME) + 2] = f"{k - 1:02d}".encode()
        frame[127] = 0
        for v in frame[:127]:
            frame[127] ^= v
        save.card[128 * k:128 * (k + 1)] = frame
        save.at = BLOCK * k
        save.card[save.at:save.at + BLOCK] = first
        save.set("stage", stage)
        save.set("turn", turn)
        save.seal()
    save.card[BLOCK * 15 + SUM_ALL] ^= 0xFF


def walk(slots, pages=1):
    """Loads the save, then: the list's pages; for each slot of the list its unit menu, status pages and weapon menu."""
    steps = [*LOAD, "load", (6, "circle"), (100, "-"), "load_prompt", (6, "circle"), (900, "-"), "field",
             (6, "triangle"), (120, "-"), "list1"]
    for n in range(2, pages + 1):
        steps += [(6, "right"), (60, "-"), f"list{n}"]
    steps += [(6, "cross"), (90, "-")]
    for slot in slots:
        steps += [(6, "triangle"), (120, "-")] + [(6, "down"), (30, "-")] * (slot - 1)
        steps += [f"list_at{slot}", (6, "circle"), (150, "-"), (6, "circle"), (90, "-"), f"menu{slot}",
                  (6, "down"), (40, "-"), (6, "circle"), (90, "-"), f"weapons{slot}", (6, "cross"), (90, "-"),
                  (6, "down"), (40, "-"), (6, "circle"), (150, "-"), f"status{slot}",
                  (6, "right"), (100, "-"), f"status_weapons{slot}",
                  (6, "left"), (100, "-"), (6, "left"), (100, "-"), f"status_pilot{slot}",  # left of the unit's page, no wrap
                  (6, "cross"), (120, "-"), (6, "cross"), (90, "-"), (6, "cross"), (90, "-")]
    return steps


def names(save):
    squad(save, UNITS, PILOTS, HIGH)


def weapons(save):
    squad(save, ARMED, PILOTS, HIGH)


# A walk past all seven units is cut into short runs: they go side by side, and one that hangs is cheap to repeat.
PARTS = ((1, 2), (3, 4), (5, 6), (7,))
CASES = {f"{edit.__name__}{part[0]}": (edit, walk(part)) for edit in (names, weapons) for part in PARTS} | {
    "low": (lambda s: squad(s, ARMED[::-1], PILOTS[::-1], LOW), walk((1, 2))),
    "full": (lambda s: squad(s, UNITS, PILOTS, HIGH, 21), walk((), pages=3)),
    "card": (card, [*LOAD, "page1", *[x for n in range(2, 6) for x in ((6, "right"), (150, "-"), f"page{n}")]]),
}


def cue(build):
    return ROOT / "build/backguiner_en_disc1.cue" if build == "en" else disc.cue(1)


def make(build, case):
    save = Save(ROOT / f"work/saves{'_en' if build == 'en' else ''}/base_battle.mcd")
    CASES[case][0](save)
    out = ROOT / f"work/saves/stress_{case}_{build}.mcd"
    if case == "card":
        out.write_bytes(save.card)
    else:
        save.write(out)
    return out


def play(job):
    build, case = job.split("/")
    out, route, shots, at = ROOT / "work/qa/stress/_run" / job, [], {}, 0
    for step in CASES[case][1]:
        if isinstance(step, str):
            shots[at] = step
        else:
            route.append(f"{step[0]} {step[1]}")
            at += step[0]
    shutil.rmtree(out, ignore_errors=True)
    out.parent.mkdir(parents=True, exist_ok=True)
    code = run_cmd([sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "emu.py"), str(cue(build)), "--out", str(out), "--sav",
                    str(make(build, case)), "--route-str", ";".join(route) + ";30 -", "--shots", ",".join(map(str, shots))],
                   out.parent / f"{case}.txt", 100)  # takes 10 to 30 s; emulators starve while other programs use every core
    done = ROOT / "work/qa/stress" / job
    shutil.rmtree(done, ignore_errors=True)
    done.mkdir(parents=True)
    for n, (frame, name) in enumerate(shots.items(), 1):
        shot = out / f"f{frame:06d}.png"
        if not shot.is_file():
            return code or 3
        shutil.copyfile(shot, done / f"{n:02d}_{name}.png")
    return code


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cases", nargs="*", help=" ".join(CASES))
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--build", choices=("en", "jp"), help="only that disc")
    args = ap.parse_args()
    if bad := set(args.cases) - set(CASES):
        ap.error(f"no such case: {' '.join(bad)}")
    todo = [f"{build}/{case}" for case in args.cases or CASES for build in ([args.build] if args.build else ("en", "jp"))]
    results = run_pool(todo, play, workers=args.jobs)
    for job in todo:
        print(f"{results.get(job)}\t{job}")
    return 0 if all(results.get(j) == "ok" for j in todo) else 1


if __name__ == "__main__":
    sys.exit(main())
