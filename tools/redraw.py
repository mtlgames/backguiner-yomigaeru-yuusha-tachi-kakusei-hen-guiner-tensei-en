"""English versions of the images that hold Japanese text (docs/re/graphics.md, G1-G12), 320x240 each.

    python -X utf8 tools/redraw.py            -> graphics/en/WALL2_0.png ... WALL3_0.png and work/gfx/en_sheet.png

Lettering only: the pictures under it (the publisher's metal plate) come from the player's disc. Fonts: docs/fonts.md.
Pixels that are exactly black are see-through in the game, as in the originals.
"""
import sys
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import bpe  # noqa: E402
import gfx  # noqa: E402

FONTS, OUT = ROOT / "fonts", ROOT / "graphics/en"
DATA = ROOT / "work/disc1/tree/DATA"
W, H = 320, 240
BIG = 4  # lettering is drawn this much larger, then shrunk
CARDS = ["The Rigolz Demons", "Death Dragon\nMasamitsu", "The Guiner Awakens", "Mobile Unit, Move Out!", "Juri's Revival",
         "The Ground Force's\nArmored Troopers", "Hidden Power", "Yata's Challenge", "Secret of the\nP-Weapons"]


def font(name: str, size: float) -> ImageFont.FreeTypeFont:
    return ImageFont.truetype(str(FONTS / name), round(size * BIG))


def original(archive: str, entry: int) -> Image.Image:
    data = dict(gfx.archive(DATA / f"{archive}.BPE"))[entry]
    return gfx.images(bpe.decompress(data) if bpe.is_block(data) else data)[0].convert("RGB")


def mask(text: str, face: ImageFont.FreeTypeFont, x: float, y: float, slant: float = 0, spacing: float = 0) -> Image.Image:
    """One line, its middle at x and its baseline at y, as a screen-sized mask BIG times larger."""
    m = Image.new("L", (W * BIG, H * BIG))
    d = ImageDraw.Draw(m)
    width = sum(face.getlength(c) + spacing * BIG for c in text) - spacing * BIG
    at = x * BIG - width / 2
    for c in text:
        d.text((at, y * BIG), c, font=face, fill=255, anchor="ls")
        at += face.getlength(c) + spacing * BIG
    if slant:
        m = m.transform(m.size, Image.AFFINE, (1, slant, -slant * y * BIG, 0, 1, 0), Image.BICUBIC)
    return m


def small(m: Image.Image) -> Image.Image:
    return m.resize((W, H), Image.LANCZOS)


def gradient(stops: list[tuple[float, tuple[int, int, int]]]) -> Image.Image:
    """Colours by screen row, straight lines between the stops."""
    im = Image.new("RGB", (1, H))
    for y in range(H):
        lo = max((s for s in stops if s[0] <= y), default=stops[0])
        hi = min((s for s in stops if s[0] > y), default=stops[-1])
        k = (y - lo[0]) / (hi[0] - lo[0]) if hi[0] > lo[0] else 0
        im.putpixel((0, y), tuple(round(a + (b - a) * min(1, max(0, k))) for a, b in zip(lo[1], hi[1])))
    return im.resize((W, H))


def grow(m: Image.Image, px: float) -> Image.Image:
    return m.filter(ImageFilter.MaxFilter(2 * round(px * BIG) + 1))


def fitted(name: str, size: float, lines: list[str], most: float) -> ImageFont.FreeTypeFont:
    while max(font(name, size).getlength(t) for t in lines) > most * BIG:
        size -= 0.5
    return font(name, size)


def card(n: int) -> Image.Image:
    im, lines = Image.new("RGB", (W, H)), CARDS[n].split("\n")
    head = f"Chapter {n + 1}"
    face = font("LiberationSans-Bold.ttf", 25)
    m = mask(head, face, W / 2, 81)
    half = face.getlength(head) / 2 / BIG + 2
    ImageDraw.Draw(m).rectangle([round((W / 2 - half) * BIG), 85 * BIG, round((W / 2 + half) * BIG), 86 * BIG - 1], fill=255)
    face = fitted("AbrilFatface-Regular.ttf", 35 if len(lines) == 1 else 32, lines, 286)
    for k, line in enumerate(lines):
        m = ImageChops.lighter(m, mask(line, face, W / 2, (148 if len(lines) == 1 else 132) + 34 * k))
    text = small(m)
    im.paste((24, 24, 41), mask=ImageChops.offset(text, 1, 2))
    im.paste((255, 255, 255), mask=text)
    return im


def logo(chapter: bool) -> Image.Image:
    im = Image.new("RGB", (W, H))
    face = font("RussoOne-Regular.ttf", 47)
    m = mask("BACK GUINER", face, 157, 84, slant=0.22, spacing=-1)
    box = m.getbbox()
    want = (22 * BIG, 45 * BIG, 299 * BIG, 85 * BIG)
    m2 = Image.new("L", m.size)
    m2.paste(m.crop(box).resize((want[2] - want[0], want[3] - want[1]), Image.LANCZOS), want[:2])
    edge, fill = small(grow(m2, 1.5)), small(m2)
    im.paste((40, 40, 48), mask=ImageChops.offset(edge, 2, 2))
    im.paste((222, 214, 206), mask=edge)
    blue = gradient([(45, (16, 24, 99)), (62, (41, 57, 148)), (63, (90, 107, 198)), (64, (33, 41, 132)), (85, (8, 8, 66))])
    im.paste(blue, mask=fill)
    pill = Image.new("L", (W * BIG, H * BIG))
    ImageDraw.Draw(pill).rounded_rectangle([133 * BIG, 94 * BIG, 273 * BIG, 110 * BIG], 8 * BIG, fill=255)
    im.paste((74, 74, 90), mask=ImageChops.offset(small(pill), 0, 1))
    im.paste(gradient([(94, (132, 132, 165)), (100, (198, 198, 222)), (110, (99, 99, 132))]), mask=small(pill))
    t = small(mask("The Heroes Reborn", font("LiberationSans-Bold.ttf", 13), 203, 106.5, spacing=0.4))
    im.paste((74, 49, 33), mask=ImageChops.offset(t, 1, 1))
    im.paste(gradient([(96, (255, 198, 33)), (107, (222, 132, 0))]), mask=t)
    if chapter:
        # Brighter than the original's red and outlined: the letters are smaller, on red sky and on black
        big = mask('Awakening Chapter: "Guiner Reincarnation"', font("LiberationSans-Bold.ttf", 14), W / 2, 133, slant=0.12)
        im.paste((41, 0, 8), mask=small(grow(big, 1.5)))
        im.paste(gradient([(121, (255, 99, 99)), (127, (255, 189, 189)), (134, (255, 74, 82))]), mask=small(big))
    return im


def publisher() -> Image.Image:
    """ビング株式会社 off the brushed plate, "Ving Co., Ltd." in its place.

    Only the strokes are filled, each pixel with the mean of the metal around it and the grain of the plate 33 rows
    below, so the patch has no outline."""
    im = original("WALL3", 0)
    x0, y0, x1, y1 = 82, 150, 250, 181
    src, grain = im.load(), im.filter(ImageFilter.GaussianBlur(4)).load()
    strokes = Image.new("L", (W, H))
    for y in range(y0, y1):
        for x in range(x0, x1):
            if min(src[x, y]) > 175 - 65 * (x - x0) / (x1 - x0):  # the plate and the lettering get darker to the right
                strokes.putpixel((x, y), 255)
    hidden, far = strokes.filter(ImageFilter.MaxFilter(3)).load(), 14
    out = im.copy()
    px = out.load()
    for y in range(y0 - 2, y1 + 2):
        for x in range(x0 - 2, x1 + 2):
            if not hidden[x, y]:
                continue
            total, weight = [0.0, 0.0, 0.0], 0.0
            for v in range(max(y - far, y0 - 2), y + far + 1):  # not up into the black sides of the logo
                for u in range(x - far, x + far + 1):
                    if not hidden[u, v]:
                        w = 1 / ((u - x) ** 2 + (v - y) ** 2)
                        weight += w
                        total = [t + w * c for t, c in zip(total, src[u, v])]
            px[x, y] = tuple(max(0, min(255, round(t / weight + s - g))) for t, s, g in zip(total, src[x, y + 33], grain[x, y + 33]))
    t = small(mask("Ving Co., Ltd.", font("LiberationSans-Bold.ttf", 23), 166, 173, spacing=0.6))
    out.paste((20, 24, 30), mask=ImageChops.offset(t, 1, 1).point(lambda v: v * 3 // 4))
    shade = Image.new("RGB", (W, 1))
    for x in range(W):
        v = round(255 - 90 * min(1, max(0, (x - 130) / 120)))
        shade.putpixel((x, 0), (v, v, min(255, v + 4)))
    out.paste(shade.resize((W, H)), mask=t)
    return out


def main() -> int:
    images = {f"WALL2_{n}": card(n) for n in range(9)}
    images |= {"WALL1_89": logo(False), "WALL1_94": logo(True), "WALL3_0": publisher()}
    OUT.mkdir(parents=True, exist_ok=True)
    sheet = Image.new("RGB", (4 * W, 3 * H), (60, 60, 60))
    for k, (name, im) in enumerate(images.items()):
        if name != "WALL3_0":  # that one holds the disc's own picture: built from the disc, never committed
            im.save(OUT / f"{name}.png")
        sheet.paste(im, (k % 4 * W, k // 4 * H))
    sheet.save(ROOT / "work/gfx/en_sheet.png")
    print(f"{len(images)} images, work/gfx/en_sheet.png")
    return 0


if __name__ == "__main__":
    sys.exit(main())
