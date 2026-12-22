"""The English for the text drawn inside the movies: cards and captions (movies/cards.tsv), credits (movies/credits.tsv).

    python -X utf8 tools/movtext.py      -> graphics/en/movies/*.png and previews on the original frames in work/gfx/

The movies are not re-encoded: the engine changes the decoded picture before it is shown (docs/decisions.md D15). So a
card is a grey mask to draw over rows it has first cleared, and the credits are text in the game's own font. Run
tools/movies.py and tools/credits.py first (the previews need the original frames).

cards.tsv: `clear` = screen rows to clear, `place` = middle, right or scroll (x at the first frame, pixels a frame),
`baseline` = row the letters of the first line stand on, 34 rows to the next. The caption of MOV014 lies over the sky:
its rows are filled from the rows above and below instead of with black.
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


def frame(movie: str, number: int) -> Image.Image:
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{number / 15:.3f}", "-i", str(MOV / f"{movie}.str"), "-frames:v",
                          "1", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True, check=True,
                         stdin=subprocess.DEVNULL).stdout
    return Image.frombytes("RGB", (W, H), raw)


def on_frame(row: dict[str, str], ink: Image.Image, number: int) -> Image.Image:
    im = frame(row["id"].split(":")[0], number)
    top, bottom = map(int, row["clear"].split("-"))
    place, *numbers = row["place"].split()
    if place != "scroll":
        im.paste((0, 0, 0), (0, top, W, bottom + 1))
        im.paste((248, 208, 32) if place == "right" else (240, 240, 240), (0, top), ink)
        return im
    above, below = im.crop((0, top - 1, W, top)), im.crop((0, bottom + 1, W, bottom + 2))
    for y in range(top, bottom + 1):
        im.paste(Image.blend(above, below, (y - top + 1) / (bottom - top + 2)), (0, y))
    x = round(int(numbers[0]) - float(numbers[1]) * (number - int(row["first"])))
    im.paste((112, 48, 168), (x, top), ink.filter(ImageFilter.MaxFilter(3)))
    im.paste((248, 240, 255), (x, top), ink)
    return im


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
    shots = []
    for row in table("cards.tsv"):
        ink, _x = mask(row)
        ink.save(OUT / f"{row['id'].replace(':', '_')}.png")
        first, last = int(row["first"]), int(row["last"])
        shots += [on_frame(row, ink, n) for n in ([first + 4, (first + last) // 2, last - 25] if "scroll" in row["place"] else [(first + last) // 2])]
    sheet = Image.new("RGB", (W * 3, H * ((len(shots) + 2) // 3)))
    for n, im in enumerate(shots):
        sheet.paste(im, (n % 3 * W, n // 3 * H))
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
