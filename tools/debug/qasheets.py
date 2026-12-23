"""Review sheets of an English tour, each row the English screen on the left and the original's on the right.

    python -X utf8 tools/debug/qasheets.py [text scenes movies stress]     default: all four, into work/qa/tour/<group>/

Input (English | original), all from a cold boot:
  text     view.py: work/qa/view_en | work/qa/view: every string in the game's windows, cropped to the window
  scenes   regen.py: work/states/en1, en2, en_saves | disc1, disc2, saves: full frames (movies are left to `movies`);
           work/qa/boot/en1, en2 | jp1, jp2: the publisher card, frame 840 of a boot without a route (docs/re/debug.md)
  movies  movtour.py: work/qa/movies | movies_jp: subtitles as strips, cards and credits as full frames
  stress   stress.py: work/qa/stress/en | jp: full frames
A sheet is rewritten only when its pixels changed, so verdicts on unchanged sheets keep counting (qa_gate.py).
The groups are independent: run them side by side, one process each. Exit 1 when an English shot has no original beside it.
"""
import argparse
import io
import re
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import extract  # noqa: E402
import movtext  # noqa: E402

QA, STATES, TOUR = ROOT / "work/qa", ROOT / "work/states", ROOT / "work/qa/tour"
W, UP, LABEL, HIGH = 320, 2, 14, 1500  # pixels; HIGH: a sheet's height, what a reviewer reads without shrinking
FRAME = (90, 255, 255)  # a window's edge
DEVELOPERS = ("120:", "121:")  # menus no player sees, kept Japanese (script/keep_jp.txt)
SCENE_DIRS = {"en1": "disc1", "en2": "disc2", "en_saves": "saves"}


def table(folder: Path) -> dict[str, list[Path]]:
    """{string id: its shots} of a view.py run."""
    rows = (folder / "strings.tsv").read_text(encoding="utf-8").rstrip("\n").split("\n")[1:]
    return {sid: [folder / s for s in shots.split()] for sid, shots, _text in (r.split("\t", 2) for r in rows)}


def load(path: Path) -> Image.Image:
    with Image.open(path) as im:
        return im.convert("RGB")


def window(im: Image.Image) -> tuple[int, int]:
    """(first, last) row of the windows on a shot of the string viewer."""
    data, edge = im.tobytes(), bytes(FRAME)
    found = [y for y in range(im.height) if data.count(edge, y * W * 3, (y + 1) * W * 3) > 20]
    return found[0], found[-1]


def text_rows():
    en, jp = table(QA / "view_en"), table(QA / "view")
    first: dict[Path, str] = {}
    for sid, shots in en.items():
        for shot in shots:
            first[shot] = sid  # the last id wins: a speaker name shares the shot of its line
    seen, script = set(), extract.load()
    for shot, sid in first.items():
        if sid.startswith(DEVELOPERS) or (sid.startswith("exe:") and sid not in script):  # bytes that only look like text
            continue
        page = int(re.search(r"_(\d+)\.png$", shot.name)[1])
        a, twins = load(shot), jp.get(sid, [])
        b = load(twins[min(page, len(twins)) - 1]) if twins else None
        spans = [window(im) for im in (a, b) if im]
        top, bottom = max(min(s[0] for s in spans) - 3, 0), min(max(s[1] for s in spans) + 4, 240)
        pair = [im.crop((0, top, W, bottom)) if im else None for im in (a, b)]
        key = tuple(im.tobytes() if im else b"" for im in pair)
        if key in seen:  # the same line in the same window
            continue
        seen.add(key)
        group = sid.split(":")[0]
        yield group, f"{sid} p{page}", pair


def scene_rows():
    movies = {p.name.lower().replace("mov0", "mov") for p in (QA / "movies").iterdir() if p.is_dir()}
    for new, old in SCENE_DIRS.items():
        for shot in sorted((STATES / new).glob("*.png")):
            if shot.stem not in movies:
                twin = STATES / old / shot.name
                yield new, shot.stem, [load(shot), load(twin) if twin.is_file() else None]
    for n in (1, 2):
        shot, twin = (QA / "boot" / f"{side}{n}/f000840.png" for side in ("en", "jp"))
        yield "boot", f"publisher card, disc {n}", [load(shot), load(twin) if twin.is_file() else None]


def movie_rows():
    cards = [(r["id"][:6], int(r["first"]), int(r["last"]) + 3) for r in movtext.cards()]
    for folder in sorted(p for p in (QA / "movies").iterdir() if p.is_dir()):
        for shot in sorted(folder.glob("m*.png")):
            at, twin = int(shot.stem[1:]), QA / "movies_jp" / folder.name / shot.name
            pair = [load(shot), load(twin) if twin.is_file() else None]
            full = folder.name in ("MOV031", "MOV032") or any(m == folder.name and a <= at <= z for m, a, z in cards)
            if not full:  # a subtitle: two lines at most, the last on row 222
                pair = [im and im.crop((0, 176, W, 240)) for im in pair]
            yield folder.name + ("_cards" if full else "_subs"), f"{folder.name} frame {at}", pair


def stress_rows():
    for shot in sorted((QA / "stress/en").glob("*/*.png")):
        twin = QA / "stress/jp" / shot.parent.name / shot.name
        yield shot.parent.name, f"{shot.parent.name} {shot.stem}", [load(shot), load(twin) if twin.is_file() else None]


def write(path: Path, rows) -> None:
    height = sum(LABEL + UP * pair[0].height for _name, pair in rows)
    sheet = Image.new("RGB", (2 * UP * W + 8, height), (70, 0, 70))
    draw, y = ImageDraw.Draw(sheet), 0
    for name, pair in rows:
        draw.text((2, y + 1), name, (255, 255, 0))
        for k, im in enumerate(pair):
            if im:
                sheet.paste(im.resize((UP * W, UP * im.height), Image.NEAREST), (k * (UP * W + 8), y + LABEL))
        y += LABEL + UP * pair[0].height
    if path.is_file() and ((old := load(path)).size == sheet.size) and not ImageChops.difference(old, sheet).getbbox():
        path.touch()  # shot again on this build, same pixels
        return
    data = io.BytesIO()
    sheet.save(data, "PNG", compress_level=2)  # the default takes three times as long
    path.write_bytes(data.getvalue())


def build(group: str, rows) -> int:
    out, sheets, alone = TOUR / group, {}, []
    out.mkdir(parents=True, exist_ok=True)
    for part, name, pair in rows:
        if pair[1] is None:
            alone.append(name)
        pages = sheets.setdefault(part, [[]])
        if pages[-1] and sum(LABEL + UP * p[0].height for _n, p in [*pages[-1], (name, pair)]) > HIGH:
            pages.append([])
        pages[-1].append((name, pair))
    keep = set()
    for part, pages in sheets.items():
        for n, page in enumerate(pages, 1):
            path = out / f"{part}_{n:02d}.png"
            keep.add(path)
            write(path, page)
    for old in set(out.glob("*.png")) - keep:
        old.unlink()
    total = sum(len(p) for pages in sheets.values() for p in pages)
    print(f"{group}: {total} pairs on {len(keep)} sheets" + (f"; no original for {' '.join(alone[:20])}" if alone else ""))
    return len(alone) or not total


def main() -> int:
    groups = {"text": text_rows, "scenes": scene_rows, "movies": movie_rows, "stress": stress_rows}
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("groups", nargs="*", help="text scenes movies stress")
    args = ap.parse_args()
    if bad := set(args.groups) - set(groups):
        ap.error(f"no such group: {' '.join(bad)}")
    return 1 if sum(build(g, groups[g]()) for g in args.groups or groups) else 0


if __name__ == "__main__":
    sys.exit(main())
