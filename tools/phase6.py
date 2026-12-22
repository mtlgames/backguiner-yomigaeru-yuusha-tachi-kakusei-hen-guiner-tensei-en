"""Phase 6 check: the whole script passes batches.py lint, every story chapter has a current verdict, the redraws exist.

    python -X utf8 tools/phase6.py      exit 0 only if all three hold; short or fast subtitles are only a warning

The chapters are cut again from script/ and docs/synopsis.md first, so a verdict on older text no longer counts.
"""
import hashlib
import subprocess
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import disc  # noqa: E402
import movtext  # noqa: E402
import redraw  # noqa: E402
from skill import SKILL  # noqa: E402

STORY = "work/qa/story"
GRAPHICS = ([f"graphics/en/WALL2_{n}.png" for n in range(9)] + ["graphics/en/WALL1_89.png", "graphics/en/WALL1_94.png", "movies/credits.tsv"])


def run(*args: str) -> bool:
    print("$", " ".join(Path(a).name if a.endswith(".py") else a for a in args), flush=True)
    return subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, stdin=subprocess.DEVNULL).returncode == 0


def stale() -> list[str]:
    """Chapters whose text differs from the one in the manifest."""
    rows = [r.split("\t") for r in (ROOT / STORY / "manifest.tsv").read_text(encoding="utf-8").splitlines() if r]
    known = {Path(r[1]).name: r[2] for r in rows if len(r) > 2}
    return [p.name for p in sorted((ROOT / STORY / "chapters").glob("*.txt"))
            if known.get(p.name) != hashlib.sha1(p.read_bytes()).hexdigest()]


def cards() -> list[str]:
    """Movie cards whose drawn lettering is missing or older than movies/cards.tsv (cards() checks the frame numbers)."""
    bad = []
    for r in movtext.cards():
        path = movtext.OUT / f"{r['id'].replace(':', '_')}.png"
        if not path.exists() or Image.open(path).tobytes() != movtext.mask(r)[0].tobytes():
            bad.append(f"{r['id']} (run tools/movtext.py)")
    return bad


def publisher() -> list[str]:
    """The publisher card (G12) is composed on the player's disc, so it has no file: draw it."""
    disc.tree(1)
    before, after = redraw.original("WALL3", 0), redraw.publisher()
    return [] if before.size == after.size and before.tobytes() != after.tobytes() else ["publisher card"]


def quick() -> list[str]:
    """Subtitles under 1 s on the screen or over 17 characters a second."""
    out = []
    for r in movtext.table("subs.tsv"):
        seconds = round(float(r["end"]) - float(r["start"]), 1)
        speed = len(r["en"].replace("[n]", " ")) / seconds
        if seconds < 1 or speed > 17:
            out.append(f"{r['id']} {seconds} s {speed:.1f}/s")
    return out


def main() -> int:
    missing = [p for p in GRAPHICS if not (ROOT / p).exists()] + cards() + publisher()
    if fast := quick():
        print(f"warning: {len(fast)} subtitles are short or fast: {', '.join(fast)}")
    ok = run("tools/batches.py", "lint") & run("tools/batches.py", "chapters")
    old = stale()
    ok &= run(str(Path(SKILL) / "scripts/qa_gate.py"), "check", f"{STORY}/manifest.tsv", f"{STORY}/verdicts")
    for what, names in (("graphics missing", missing), ("chapters changed since their verdict", old)):
        if names:
            print(f"{what}: {', '.join(names)}")
    print("phase 6 ok" if ok and not missing and not old else "phase 6 NOT ok")
    return 0 if ok and not missing and not old else 1


if __name__ == "__main__":
    sys.exit(main())
