"""The English for the movies as tools/asm/movies.asm reads it, from movies/*.tsv and graphics/en/movies/*.png.

layout(address) gives the block that starts at `address` (all little-endian, all frames from 0, 15 a second):
  movie table  COUNT * u32: address of the movie's record, 0 = nothing to draw
  movie        u32 subtitles, u32 cards, u32 credits (0 = none)
  subtitle     s16 first frame, s16 last, u32 text. In order; END closes the list
  card         32 bytes: s16 first, s16 last; u8 first row to clear, u8 rows, u8 fill (0 none, 1 black, 2 blend), u8 first
               row of the mask; s16 x, s16 pixels it moves left a frame; u16 width, u16 bytes a row; u32 mask (4 bits a
               pixel, low half first); u32 strengths (a byte a frame, 0-17, +80: screen black); u8 r, g, b, u8 rows of the
               mask; u32 0x10000 / (rows to clear + 1). In order; END closes the list. The moving caption is two cards
  credits      u32 lines, u16 count, u16 0, u32 points, u32 colours (8 * r, g, b, 0)
  line         s16 middle row in the strip, u8 colour of the left half of the screen, u8 of the right half, u32 text
  point        s16 frame, s16 row, u16 rows a frame (8.8), u16 strength (0-256); END closes the list
  text         letters; 1 y x moves the pen; 0 ends it
"""
import struct
from pathlib import Path

from PIL import Image, ImageFilter

import font
import movtext

COUNT = 36  # movies are numbered 1 to 35
FPS = 15
END = 0x7FFF
FAR = 0x7000  # row of the line after the last
ROWS = {1: (15,), 2: (1, 15)}  # subtitle lines in the bitmap, by their number
MOST = 300  # pixels a line
AT_ONCE = 4  # cards in one frame


class Block:
    """Bytes that will lie at `base`; add() returns the address of what it appends."""

    def __init__(self, base: int):
        self.base, self.data = base, bytearray()

    def add(self, raw: bytes, align: int = 4) -> int:
        self.data += bytes(-len(self.data) % align)
        self.data += raw
        return self.base + len(self.data) - len(raw)


def pen(y: int, x: int, text: str) -> bytes:
    return bytes((1, y, x)) + text.encode("ascii")


def width(text: str, widths: dict[str, int]) -> int:
    return sum(widths[c] for c in text) - 1


def subtitle(text: str, widths: dict[str, int]) -> bytes:
    widths = {c: w + 1 for c, w in widths.items()}  # the engine draws subtitles in bold
    lines = text.split("[n]")
    if max(width(t, widths) for t in lines) > MOST or len(lines) not in ROWS:
        raise ValueError(f"subtitle too large: {text!r}")
    return b"".join(pen(y, (movtext.W - width(t, widths)) // 2, t) for y, t in zip(ROWS[len(lines)], lines)) + b"\0"


def spans(rows: list[dict[str, str]]) -> list[tuple[int, int, str]]:
    """[(first frame, last frame, text)] of one movie's subtitles; a line gives way to the next one."""
    out = []
    for r in rows:
        first, last = round(float(r["start"]) * FPS), round(float(r["end"]) * FPS) - 1
        if last < first or out and first <= out[-1][1]:
            raise ValueError(f"{r['id']}: ends before it starts or overlaps the line before")
        out.append((first, last, r["en"]))
    return out


def packed(mask: Image.Image) -> tuple[bytes, tuple[int, int, int, int]]:
    """A grey mask with 16 levels, without its empty borders: (4 bits a pixel, box)."""
    mask = mask.point(lambda v: (v * 15 + 127) // 255)
    box = mask.getbbox()
    wide, tall = box[2] - box[0], box[3] - box[1]
    cut = Image.new("L", (wide + wide % 2, tall))
    cut.paste(mask.crop(box), (0, 0))
    px = cut.tobytes()
    return bytes(a | b << 4 for a, b in zip(px[::2], px[1::2])), box


def strengths(row: dict[str, str]) -> bytes:
    black = movtext.black_spans(row)
    return bytes(round(17 * movtext.strength(row, n)) | 0x80 * any(a <= n <= b for a, b in black)
                 for n in range(int(row["first"]), int(row["last"]) + 1))


def card(block: Block, row: dict[str, str]) -> bytes:
    """The card's record, or two: the moving caption has an edge in a second colour under its letters."""
    ink = Image.open(movtext.OUT / f"{row['id'].replace(':', '_')}.png").convert("L")
    first, last = int(row["first"]), int(row["last"])
    top, bottom = map(int, row["clear"].split("-"))
    place, *numbers = row["place"].split()
    x, speed = (int(numbers[0]), float(numbers[1])) if place == "scroll" else (0, 0)
    if speed != int(speed):
        raise ValueError(f"{row['id']}: the engine moves whole pixels")
    fill = {"black": 1, "blend": 2}[row["fill"]]
    if place == "scroll":
        layers = [(ink.filter(ImageFilter.MaxFilter(3)), (112, 48, 168), fill), (ink, (248, 240, 255), 0)]
    else:
        layers = [(ink, (248, 208, 32) if place == "right" else (240, 240, 240), fill)]
    shades, out = block.add(strengths(row)), b""
    for mask, colour, fills in layers:
        raw, (x0, y0, x1, y1) = packed(mask)
        out += struct.pack("<2h4B2h2H2I4BI", first, last, top, bottom + 1 - top, fills, top + y0, x + x0, int(speed), x1 - x0,
                           (x1 - x0 + 1) // 2, block.add(raw), shades, *colour, y1 - y0, 0x10000 // (bottom + 2 - top))
    return out


def points(rows: list[dict[str, str]]) -> bytes:
    at, out = [(int(r["frame"]), int(r["row"]), int(r["strength"])) for r in rows], b""
    for (n, row, percent), following in zip(at, at[1:] + [None]):
        speed = (following[1] - row) / (following[0] - n) if following else 0
        out += struct.pack("<2h2H", n, row, round(speed * 256), round(256 * percent / 100))
    return out + struct.pack("<2h2H", END, 0, 0, 0)


def credits(block: Block, movie: str, widths: dict[str, int]) -> int:
    names, lines = list(movtext.COLOURS), []
    for r in movtext.table("credits.tsv"):
        if r["movie"] != movie:
            continue
        if r["style"] == "pair":
            left, right = r["en"].split(" | ")
            half = movtext.GAP // 2
            text = pen(0, movtext.W // 2 - half - width(left, widths), left) + pen(0, movtext.W // 2 + half, right)
            colours = names.index("role"), names.index("pair")
        else:
            text = pen(0, (movtext.W - width(r["en"], widths)) // 2, r["en"])
            colours = (names.index(r["style"]),) * 2
        lines.append((int(r["row"]), *colours, block.add(text + b"\0", 1)))
    if lines != sorted(lines, key=lambda line: line[0]):
        raise ValueError(f"{movie}: credit lines out of order")
    table = b"".join(struct.pack("<h2BI", *line) for line in [*lines, (FAR, 0, 0, 0)])
    colours = b"".join(bytes((*movtext.COLOURS[n], 0)) for n in names).ljust(32, b"\0")
    return block.add(struct.pack("<I2H2I", block.add(table), len(lines), 0,
                                 block.add(points([r for r in movtext.table("scroll.tsv") if r["movie"] == movie])), block.add(colours)))


def layout(address: int) -> bytes:
    block, widths, table = Block(address), font.widths(), [0] * COUNT
    block.add(bytes(4 * COUNT))
    subs, cards = movtext.table("subs.tsv"), movtext.cards()
    scrolling = {r["movie"] for r in movtext.table("credits.tsv")}
    for number in range(COUNT):
        movie = f"MOV{number:03d}"
        ours = lambda rows: [r for r in rows if r["id"].startswith(movie + ":")]  # noqa: E731
        record = [0, 0, 0]
        if lines := spans(ours(subs)):
            body = [struct.pack("<2hI", a, b, block.add(subtitle(text, widths), 1)) for a, b, text in lines]
            record[0] = block.add(b"".join(body) + struct.pack("<2hI", END, END, 0))
        if here := ours(cards):
            if [int(r["first"]) for r in here] != sorted(int(r["first"]) for r in here):
                raise ValueError(f"{movie}: cards out of order")
            body = b"".join(card(block, r) for r in here)
            spread = [struct.unpack_from("<2h", body, at) for at in range(0, len(body), 32)]
            if any(sum(a <= n <= b for a, b in spread) > AT_ONCE for n, _last in spread):
                raise ValueError(f"{movie}: more than {AT_ONCE} cards at once")
            record[1] = block.add(body + struct.pack("<2h28x", END, END))
        if movie in scrolling:
            record[2] = credits(block, movie, widths)
        if any(record):
            table[number] = block.add(struct.pack("<3I", *record))
    struct.pack_into(f"<{COUNT}I", block.data, 0, *table)
    return bytes(block.data)
