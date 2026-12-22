"""The English for the text drawn inside the movies: cards and captions (movies/cards.tsv), credits (movies/credits.tsv).

    python -X utf8 tools/movtext.py      -> graphics/en/movies/*.png and previews on the original frames in work/gfx/

The movies are not re-encoded: the engine changes the decoded picture before it is shown (docs/decisions.md D15). So a
card is a grey mask to draw over rows it has first cleared, and the credits are text in the game's own font. Run
tools/movies.py and tools/credits.py first (the previews need the original frames).

cards.tsv, frames counted from 0 (15 a second), measured on fully decoded movies:
  first, last  every frame with Japanese lettering on it, however faint
  clear        screen rows to clear; `fill` = black, or blend (from the row above to the row below: sky, or the blur of
               the English line above)
  black        frames where the whole screen is cleared to black (larger lettering, cross-dissolves), or -
  fade         frame:percent points for the strength of the English, straight lines between them
  place        middle, right or scroll (x at the first frame, pixels a frame)
  baseline     row the letters of the first line stand on, 34 rows to the next
credits.tsv: `row` = middle row of the line in the strip of tools/credits.py; `pair` = role | name, in two columns.
"""
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import font  # noqa: E402

OUT, WORK, MOV = ROOT / "graphics/en/movies", ROOT / "work/gfx", ROOT / "work/mov"
W, H, UP, STEP = 320, 240, 4, 34
COLOURS = {"yellow": (232, 224, 64), "white": (240, 240, 240), "small": (240, 240, 240), "title": (64, 184, 248),
           "head": (48, 216, 160), "role": (176, 208, 240), "pair": (240, 240, 240)}
GAP = 16  # between the two columns of a pair


def table(name: str) -> list[dict[str, str]]:
    head, *rows = [r.split("\t") for r in (ROOT / "movies" / name).read_text(encoding="utf-8").splitlines()]
    if bad := [r for r in rows if len(r) != len(head)]:
        raise ValueError(f"{name}: wrong column count in {bad[0]}")
    return [dict(zip(head, r)) for r in rows]


def mask(row: dict[str, str]) -> tuple[Image.Image, int]:
    """(grey mask of the cleared rows, x of its left edge). A scrolling caption's mask is as wide as its text."""
    face = ImageFont.truetype(str(ROOT / f"fonts/{row['face']}.ttf"), int(row["size"]) * UP)
    top, bottom = map(int, row["clear"].split("-"))
    lines = row["en"].split("[n]")
    place, *numbers = row["place"].split()
    wide = max(face.getlength(t) for t in lines) / UP
    if place != "scroll" and wide > W - 16:
        raise ValueError(f"{row['id']}: {wide:.0f} px wide")
    width = int(wide) + 6 if place == "scroll" else W
    big = Image.new("L", (width * UP, (bottom - top + 1) * UP))
    for n, text in enumerate(lines):
        x = {"scroll": 2 * UP, "middle": (width * UP - face.getlength(text)) / 2,
             "right": (width - 28) * UP - face.getlength(text)}[place]
        ImageDraw.Draw(big).text((x, (int(row["baseline"]) - top + n * STEP) * UP), text, 255, face, anchor="ls")
    small = big.resize((width, bottom - top + 1), Image.LANCZOS)
    if max(small.crop((0, 0, width, 1)).getextrema()[1], small.crop((0, small.height - 1, width, small.height)).getextrema()[1]) > 40:
        raise ValueError(f"{row['id']}: the text leaves the cleared rows")
    return small, int(numbers[0]) if numbers else 0


def frames(movie: str, numbers: list[int]) -> dict[int, Image.Image]:
    """These frames, counted while decoding from the start: seeking (-ss) lands up to 2 frames off in these files."""
    want = sorted(set(numbers))
    pick = "+".join(f"eq(n,{n})" for n in want)
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(MOV / f"{movie}.str"), "-vf", f"select='{pick}'", "-fps_mode",
                          "passthrough", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True,
                         stdin=subprocess.DEVNULL).stdout
    size = W * H * 3
    if len(raw) != size * len(want):
        raise ValueError(f"{movie}: {len(raw) // size} frames decoded, {len(want)} wanted")
    return {n: Image.frombytes("RGB", (W, H), raw[k * size:(k + 1) * size]) for k, n in enumerate(want)}


def cards() -> list[dict[str, str]]:
    """cards.tsv, its frame numbers checked against each other."""
    rows = table("cards.tsv")
    for r in rows:
        first, last = int(r["first"]), int(r["last"])
        at = [n for n, _ in fade_points(r)]
        if first > last or r["fill"] not in ("black", "blend") or at != sorted(set(at)) or not first - 1 <= at[0] <= at[-1] <= last + 1:
            raise ValueError(f"{r['id']}: bad first, last, fill or fade")
        if any(not first <= a <= b <= last for a, b in black_spans(r)):
            raise ValueError(f"{r['id']}: black frames outside first-last")
    return rows


def fade_points(row: dict[str, str]) -> list[tuple[int, int]]:
    return [tuple(map(int, p.split(":"))) for p in row["fade"].split()]


def black_spans(row: dict[str, str]) -> list[tuple[int, int]]:
    return [tuple(map(int, p.split("-"))) for p in row["black"].split()] if row["black"] != "-" else []


def strength(row: dict[str, str], number: int) -> float:
    """How strong the English is in this frame, 0 to 1."""
    points = fade_points(row)
    if number <= points[0][0]:
        return points[0][1] / 100
    for (a, p), (b, q) in zip(points, points[1:]):
        if number <= b:
            return (p + (q - p) * (number - a) / (b - a)) / 100
    return points[-1][1] / 100


def on_frame(row: dict[str, str], ink: Image.Image, im: Image.Image, number: int) -> Image.Image:
    """The movie's frame `im` as the engine should show it; unchanged outside first-last."""
    im = im.copy()
    first = int(row["first"])
    if not first <= number <= int(row["last"]):
        return im
    top, bottom = map(int, row["clear"].split("-"))
    place, *numbers = row["place"].split()
    if any(a <= number <= b for a, b in black_spans(row)):
        im.paste((0, 0, 0), (0, 0, W, H))
    elif row["fill"] == "black":
        im.paste((0, 0, 0), (0, top, W, bottom + 1))
    else:
        above, below = im.crop((0, top - 1, W, top)), im.crop((0, bottom + 1, W, bottom + 2))
        for y in range(top, bottom + 1):
            im.paste(Image.blend(above, below, (y - top + 1) / (bottom - top + 2)), (0, y))
    k = strength(row, number)
    faded = lambda m: m.point(lambda v: round(v * k))  # noqa: E731
    if place != "scroll":
        im.paste((248, 208, 32) if place == "right" else (240, 240, 240), (0, top), faded(ink))
        return im
    x = round(int(numbers[0]) - float(numbers[1]) * (number - first))
    im.paste((112, 48, 168), (x, top), faded(ink.filter(ImageFilter.MaxFilter(3))))
    im.paste((248, 240, 255), (x, top), faded(ink))
    return im


def edges(row: dict[str, str]) -> list[int]:
    """The frames to look at: the first and last with one more on either side, the middle, the fade's own points."""
    first, last = int(row["first"]), int(row["last"])
    near = {n + d for n in (first, last) for d in (-1, 0, 1)}
    return sorted(near | {(first + last) // 2} | {n for n, _ in fade_points(row) if first <= n <= last})


def write(im: Image.Image, x: int, y: int, text: str, colour: tuple[int, int, int], glyphs: dict) -> None:
    for c in text:
        advance, rows = glyphs[c]
        for dy, r in enumerate(rows):
            for dx in range(16):
                if r >> 15 - dx & 1:
                    im.putpixel((x + dx, y + dy), colour)
        x += advance


def credits(movie: str, rows: list[dict[str, str]], glyphs: dict) -> Image.Image:
    height = Image.open(MOV / f"credits_{movie}.png").height
    im = Image.new("RGB", (W, height))
    length = lambda text: sum(glyphs[c][0] for c in text) - 1  # noqa: E731
    last = -99
    for r in rows:
        y = int(r["row"])
        if y - last < 13:
            raise ValueError(f"{movie} row {y}: {y - last} rows under the line before")
        last = y
        if r["style"] == "pair":
            left, right = r["en"].split(" | ")
            if length(left) > W // 2 - GAP or length(right) > W // 2 - GAP:
                raise ValueError(f"{movie} row {y}: {r['en']} is too wide")
            write(im, W // 2 - GAP // 2 - length(left), y - 6, left, COLOURS["role"], glyphs)
            write(im, W // 2 + GAP // 2, y - 6, right, COLOURS["pair"], glyphs)
        else:
            if length(r["en"]) > W - 16:
                raise ValueError(f"{movie} row {y}: {r['en']} is too wide")
            write(im, (W - length(r["en"])) // 2, y - 6, r["en"], COLOURS[r["style"]], glyphs)
    return im


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    WORK.mkdir(parents=True, exist_ok=True)
    rows = cards()
    decoded = {m: frames(m, [n for r in rows if r["id"].startswith(m) for n in edges(r)]) for m in {r["id"].split(":")[0] for r in rows}}
    across, tall = max(len(edges(r)) for r in rows), H + 12
    sheet = Image.new("RGB", ((W + 4) * across, tall * len(rows)), (0, 90, 0))  # a card a row, on its edge frames
    for y, row in enumerate(rows):
        ink, _x = mask(row)
        ink.save(OUT / f"{row['id'].replace(':', '_')}.png")
        for x, n in enumerate(edges(row)):
            sheet.paste(on_frame(row, ink, decoded[row["id"].split(":")[0]][n], n), (x * (W + 4), y * tall + 12))
            inside = int(row["first"]) <= n <= int(row["last"])
            ImageDraw.Draw(sheet).text((x * (W + 4), y * tall), f"{row['id']} frame {n}{'' if inside else ' (original)'}", (255, 255, 0))
    sheet.save(WORK / "movie_cards.png")
    rows, glyphs = table("credits.tsv"), font.glyphs()
    for movie in ("MOV031", "MOV032"):
        ours = credits(movie, [r for r in rows if r["movie"] == movie], glyphs)
        theirs = Image.open(MOV / f"credits_{movie}.png").convert("RGB")
        pair = Image.new("RGB", (W * 2, ours.height))
        pair.paste(theirs, (0, 0))
        pair.paste(ours, (W, 0))
        pair.save(WORK / f"credits_{movie}.png")
    print(f"{len(table('cards.tsv'))} cards, {len(rows)} credit lines")
    return 0


if __name__ == "__main__":
    sys.exit(main())
