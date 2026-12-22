"""Where the game drew each string, from the logs of a scene tour (regen.py; warp.lua's B and J lines).

    python -X utf8 tools/debug/boxlog.py [BOX or ID prefix ...]       every window a group's strings were drawn in
    python -X utf8 tools/debug/boxlog.py --japanese                   2-byte characters a build still draws; exit 1 if any
    --runs DIR ...    folders with logs (work/states/marker1 marker2 marker_saves)

One line per group and window: the group, window x y w h, cell and line height, the pen when a string starts, how many ids,
one id and a scene that shows it.
"""
import argparse
import sys
from collections import defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import extract  # noqa: E402

RUNS = [ROOT / "work" / name for name in ("states/marker1", "states/marker2", "states/marker_saves", "qa/view_marker")]
VIEW_SCRIPT = "111:"  # the unused script that view.py's blocks replace


def lines(folders, kind):
    """(scene, words of the line) of every log line that starts with `kind`."""
    for folder in folders:
        for log in sorted(folder.rglob("log.txt")):
            scene = log.parent.name if log.parent.name != "run" else log.parent.parent.name  # run: a block of view.py
            for line in log.read_text(encoding="utf-8", errors="replace").split("\n"):
                if line.startswith(kind + " "):
                    yield scene, line.split()[1:]


def viewed(folders):
    """The same for view.py: its logs have ids of the block's script, and a line V <shot> <id> ... with the real ones."""
    for folder in folders:
        for log in sorted(folder.glob("b*/run/log.txt")):
            page = []
            for line in log.read_text(encoding="utf-8", errors="replace").split("\n"):
                words = line.split()
                if words[:1] == ["B"] and words[1].startswith(VIEW_SCRIPT):
                    page.append(words[2:])
                elif words[:1] == ["V"]:
                    names = [w for w in words[2:] if ":" in w]
                    if len(names) == len(page):  # a page that shows a string again draws nothing new
                        yield from ((words[1], (name, *box)) for name, box in zip(names, page))
                    page = []


def drawn(folders, rows):
    """{(group, x, y, w, h, cell, line height, pen x, pen y): {id: scene}}"""
    out = defaultdict(dict)
    # a scene logs a script's line by its offset in the build, which isn't the id: the viewer has those
    scenes = [found for found in lines(folders, "B") if found[1][0].startswith("exe:")]
    for scene, (name, _caller, x, y, w, h, px, py, cell, height) in (*scenes, *viewed(folders)):
        if name in rows:
            out[(rows[name]["box"], *map(int, (x, y, w, h, cell, height, px, py)))].setdefault(name, scene)
    return out


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("wanted", nargs="*")
    ap.add_argument("--japanese", action="store_true")
    ap.add_argument("--runs", type=Path, nargs="+", default=RUNS)
    args = ap.parse_args()
    rows = extract.load()
    if args.japanese:
        left = defaultdict(set)
        for scene, (code, *after) in lines(args.runs, "J"):
            if code == "8140":  # a blank: 06A2B8 indents the second line of a save slot by it
                continue
            left[(bytes.fromhex(code).decode("cp932", "replace"), *after)].add(scene)
        for (char, *after), scenes in sorted(left.items()):
            print(f"{char} after {' '.join(after)}: {' '.join(sorted(scenes)[:5])}")
        scenes = {scene for scene, _words in lines(args.runs, "B")}
        print(f"{len(left)} Japanese characters drawn in {len(scenes)} scenes")
        return 1 if left or not scenes else 0
    seen = set()
    for (box, x, y, w, h, cell, height, px, py), ids in sorted(drawn(args.runs, rows).items()):
        ids = {i: s for i, s in ids.items() if not args.wanted or box in args.wanted or i.startswith(tuple(args.wanted))}
        seen |= set(ids)
        if ids:
            name, scene = next(iter(ids.items()))
            print(f"{box:12} {x:3} {y:3} {w:3}x{h:<3} cell {cell} line {height:2} pen {px:3},{py:<3} {len(ids):3} ids  {name} {scene}")
    print(f"{len(seen)} of {len(rows)} strings seen")
    return 0


if __name__ == "__main__":
    sys.exit(main())
