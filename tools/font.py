"""The proportional 12 px English font, cut from the game's own full-width Latin letters (DATA/PARTS.BPE entry 1).

    python -X utf8 tools/font.py OUT.png     all glyphs and a sample text, 4x

No font file is needed: the build reads the glyphs from the player's disc. Glyphs the game's font lacks, or draws too
wide for running text, are drawn below. table() is what tools/asm/engine.asm reads: 95 records (space to ~) of
u8 advance, u8 control character (1: print handles it), 12 * u16 rows with the leftmost pixel in the top bit.
"""
import struct
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))

FIRST, LAST = 0x20, 0x7E
SIZE = 12
RECORD = 2 + SIZE * 2
SPACE = 4  # advance of a space
CONTROL = set("@#$&[]{}<>,_")  # characters print() reads as codes (docs/re/text.md); "&" in front draws them
RANGES, RANGE_COUNT = 0x800654D0, 19  # {u16 first code, u16 glyph} of the 12 px font, codes 8140-84BE
MAX_ADVANCE = 12

WIDE = {'"': "\u201d", "'": "\u2019", "\\": "\uffe5", "~": "\uff5e"}  # full-width form when it isn't char + 0xFEE0
DRAWN = {  # top row, then rows of pixels
    "-": (6, ["XXXX"]),
    '"': (1, ["X.X", "X.X", "X.X"]),
    "'": (1, ["X", "X", "X"]),
    ".": (8, ["X.", "X."]),  # an empty column on the right: dots in a row stay apart. Letters stand on row 9
    ",": (8, [".X", ".X", "X."]),
    ":": (4, ["X.", "X.", "..", "..", "X.", "X."]),
    ";": (4, [".X", ".X", "..", "..", ".X", ".X", "X."]),
    "!": (1, ["X.", "X.", "X.", "X.", "X.", "X.", "..", "X.", "X."]),
    "/": (1, ["....X", "...X.", "...X.", "..X..", "..X..", "..X..", ".X...", ".X...", "X...."]),
    "(": (1, ["..X", ".X.", ".X.", "X..", "X..", "X..", "X..", ".X.", ".X.", "..X"]),
    ")": (1, ["X..", ".X.", ".X.", "..X", "..X", "..X", "..X", ".X.", ".X.", "X.."]),
    "1": (1, ["...X..", ".XXX.."] + ["...X.."] * 7),  # digits are all 7 px, so numbers stay in line
    "4": (1, ["....X.", "...XX.", "..X.X.", "..X.X.", ".X..X.", "X...X.", "XXXXXX", "....X.", "....X."]),
    "[": (1,["XXX", "X..", "X..", "X..", "X..", "X..", "X..", "X..", "X..", "XXX"]),
    "]": (1, ["XXX", "..X", "..X", "..X", "..X", "..X", "..X", "..X", "..X", "XXX"]),
    "~": (5, [".XX..X", "X..XX."]),
    "+": (3, ["..X..", "..X..", "XXXXX", "..X..", "..X.."]),
    "_": (11, ["XXXXXX"]),
}


def game_glyph(char: str, font: bytes, exe: bytes) -> list[int]:
    """12 rows of 12 bits (bit 11 = left) of the full-width form of an ASCII character."""
    from extract import EXE_BASE
    code = int.from_bytes(WIDE.get(char, chr(ord(char) + 0xFEE0)).encode("cp932"), "big")
    ranges = [struct.unpack_from("<HH", exe, RANGES - EXE_BASE + 4 * i) for i in range(RANGE_COUNT)]
    first, glyph = max(r for r in ranges if r[0] <= code)
    at = (glyph + code - first) * 18
    bits = int.from_bytes(font[at:at + 18], "big")
    return [bits >> (11 - y) * 12 & 0xFFF for y in range(SIZE)]


def glyphs() -> dict[str, tuple[int, list[int]]]:
    """{character: (advance, 12 rows, bit 15 = left)}. The advance leaves one empty column, which holds the shadow."""
    from extract import archive, exe_bytes
    font, exe = archive("PARTS.BPE")[1], exe_bytes()
    out = {" ": (SPACE, [0] * SIZE)}
    for char in map(chr, range(FIRST + 1, LAST + 1)):
        if char in DRAWN:
            top, art = DRAWN[char]
            rows = [0] * SIZE
            for y, line in enumerate(art):
                rows[top + y] = sum(1 << 15 - x for x, c in enumerate(line) if c == "X")
            out[char] = (max(map(len, art)) + 1, rows)
            continue
        rows = [r << 4 for r in game_glyph(char, font, exe)]
        ink = 0
        for r in rows:
            ink |= r
        if not ink:
            raise ValueError(f"no glyph for {char!r}")
        left = 16 - ink.bit_length()
        width = 16 - left - (ink & -ink).bit_length() + 1
        out[char] = (width + 1, [r << left & 0xFFFF for r in rows])
    if wide := [c for c, (advance, _r) in out.items() if advance > MAX_ADVANCE]:
        raise ValueError(f"wider than the engine's buffer: {wide}")
    return out


def table() -> bytes:
    return b"".join(struct.pack("<BB12H", advance, char in CONTROL, *rows) for char, (advance, rows) in glyphs().items())


def widths() -> dict[str, int]:
    return {char: advance for char, (advance, _rows) in glyphs().items()}


def main() -> int:
    from PIL import Image
    if len(sys.argv) != 2:
        print(__doc__)
        return 2
    font = glyphs()
    lines = ["".join(font)[i:i + 32] for i in range(0, 95, 32)]
    lines += ["This robot... is mine? \"Wait, Hibiki!\" It's Shin-kun's Jell (type 3).", "Natsumi Midorikawa, 134 points; "
              "Synchro Level: 12% down & up~", "Quickly jump over the lazy dog, vexing fjord bank glyphs. WAVE AVATAR"]
    im = Image.new("RGB", (max(sum(font[c][0] for c in line) for line in lines) + 4, 16 * len(lines) + 2), (0, 32, 80))
    for n, line in enumerate(lines):
        x = 2
        for c in line:
            advance, rows = font[c]
            for shift, colour in ((1, (0, 0, 0)), (0, (255, 255, 255))):
                for y, r in enumerate(rows):
                    for i in range(16):
                        if r >> 15 - i & 1 and y + shift < SIZE:
                            im.putpixel((x + i + shift, 2 + n * 16 + y + shift), colour)
            x += advance
    im.resize((im.width * 4, im.height * 4), 0).save(sys.argv[1])
    return 0


if __name__ == "__main__":
    sys.exit(main())
