"""Text coverage: every translated string was drawn by the English build, and no Japanese was. Exit 1 on a miss.

    python -X utf8 tools/debug/cover.py

Reads the logs of the last English tour: view.py's table (work/qa/view_en) and the "S" lines of every scene
(work/states/en1, en2, en_saves), and hands them to the skill's textcover.py as work/qa/cover/. The game's strings have no
single address (scripts are loaded into one buffer), so an id stands for itself as a number: 054:02fe = 05402FE.
Strings no player can see: docs/text_unshown.tsv, with the reason. "J" lines are characters drawn by the game's own
Japanese font (warp.lua, GLYPHS).
"""
import re
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import extract  # noqa: E402
from skill import SCRIPTS  # noqa: E402

COVER, VIEW = ROOT / "work/qa/cover", ROOT / "work/qa/view_en"
RUNS = [ROOT / "work/states" / d / "_run" for d in ("en1", "en2", "en_saves")]
KIND = {"exe": 0xE0, "sta0": 0xA0, "sta1": 0xA1, "sta2": 0xA2, "spk": 0xB0}


def number(sid: str) -> int:
    kind, at = sid.split(":")
    if kind in KIND:
        return KIND[kind] << 24 | int(at, 16)
    return int(kind) << 16 | int(at, 16)


def log(name: str, ids) -> None:
    folder = COVER / name
    folder.mkdir(parents=True, exist_ok=True)
    (folder / "log.txt").write_text("".join(f"TEXT {number(i):X}\n" for i in ids), encoding="ascii", newline="\n")


def main() -> int:
    script = extract.load()
    wanted = [sid for sid, row in script.items() if row["en"]]
    if len({number(i) for i in wanted}) != len(wanted):
        raise ValueError("two strings share a number")
    COVER.mkdir(parents=True, exist_ok=True)
    (COVER / "strings.tsv").write_text("".join(f"{i}\t{number(i):X}\n" for i in wanted), encoding="ascii", newline="\n")
    rows = (VIEW / "strings.tsv").read_text(encoding="utf-8").rstrip("\n").split("\n")[1:]
    shown = {sid: text for sid, shots, text in (r.split("\t", 2) for r in rows) if shots}
    # Names stand in script/ once, as spk:. On the disc "&" before a character says to draw it as it is.
    speakers = {re.sub("&(.)", r"\1", text) for sid, text in shown.items() if sid not in script}
    log("view", [i for i in wanted if i in shown or (i.startswith("spk:") and script[i]["en"] in speakers)])
    japanese, scenes = [], 0
    for folder in RUNS:
        for path in sorted(folder.glob("*/log.txt")):
            text = path.read_text(encoding="utf-8", errors="replace")
            # "111:" is also the script whose place a scene's own event code takes
            log(f"{folder.parent.name}_{path.parent.name}",
                sorted(set(re.findall(r"^S \d+ ((?:exe|\d{3}|sta\d):\w+)", text, re.M))))
            japanese += [f"{path.parent.name}: {line}" for line in text.splitlines()
                         # a wide space has no ink; "…": lines of only dots stay the game's own (054:0f48)
                         if line.startswith("J ") and not line.startswith(("J 8140", "J 8163"))]
            scenes += 1
    r = subprocess.run([sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "textcover.py"), str(COVER),
                        str(COVER / "strings.tsv"), "--waive", "docs/text_unshown.tsv"], cwd=ROOT)
    print(f"{len(wanted)} translated strings, {scenes} scenes; characters in the Japanese font: {len(japanese)}")
    print("\n".join(japanese[:20]))
    return 1 if r.returncode or japanese or not scenes else 0


if __name__ == "__main__":
    sys.exit(main())
