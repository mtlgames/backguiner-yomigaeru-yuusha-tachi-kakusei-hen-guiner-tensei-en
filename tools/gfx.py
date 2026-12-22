"""Render the game's image containers (TIM, SPR, BG, QMP) to PNG. Formats: docs/re/graphics.md.

    python -X utf8 tools/gfx.py render ARCHIVE.BPE OUTDIR      every image of every entry
    python -X utf8 tools/gfx.py sheet DIR OUT.png [CELL]       labelled contact sheet of the PNGs in DIR
"""
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw

import bpe


def rgb(c: int) -> tuple[int, int, int]:
    return tuple((c >> s & 31) * 255 // 31 for s in (0, 5, 10))


def palette(data: bytes) -> list[tuple[int, int, int]]:
    return [rgb(c) for c in struct.unpack(f"<{len(data) // 2}H", data)]


def indexed(data: bytes, w: int, h: int, bpp: int, pal: list) -> Image.Image:
    if bpp == 4:
        px = [n for b in data[:w * h // 2] for n in (b & 15, b >> 4)]
    else:
        px = list(data[:w * h])
    im = Image.new("RGB", (w, h))
    im.putdata([pal[p] if p < len(pal) else (255, 0, 255) for p in px])
    return im


def tim(data: bytes) -> list[Image.Image]:
    flag = struct.unpack_from("<I", data, 4)[0]
    p, clut = 8, []
    if flag & 8:
        size, _x, _y, cw, ch = struct.unpack_from("<IHHHH", data, p)
        clut = data[p + 12:p + 12 + cw * ch * 2]
        p += size
    _size, _x, _y, w, h = struct.unpack_from("<IHHHH", data, p)
    body = data[p + 12:]
    mode = flag & 7
    if mode == 2:
        im = Image.new("RGB", (w, h))
        im.putdata([rgb(c) for c in struct.unpack_from(f"<{w * h}H", body)])
        return [im]
    bpp = 4 if mode == 0 else 8
    return [indexed(body, w * (4 if bpp == 4 else 2), h, bpp, palette(clut))]


def spr(data: bytes) -> list[Image.Image]:
    """'SPR\\0', u32 size, u16 w, u16 h, u16 ?, u16 ?, 16 colours, then 4bpp frames of w*h."""
    size, w, h = struct.unpack_from("<IHH", data, 4)
    pal = palette(data[0x10:0x30])
    step = w * h // 2
    frames = [indexed(data[o:o + step], w, h, 4, pal) for o in range(0x30, min(size, len(data)) - step + 1, step)]
    if not frames:
        return []
    cols = max(1, min(len(frames), 512 // w))
    rows = (len(frames) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * w, rows * h))
    for i, f in enumerate(frames):
        sheet.paste(f, (i % cols * w, i // cols * h))
    return [sheet]


def bg(data: bytes) -> list[Image.Image]:
    """'BG0\\0', u8 tw, u8 th, u16 tiles, u16 mapw, u16 maph, u32 size, 16 colours, u16 map, 4bpp tiles."""
    tw, th, n, mw, mh = struct.unpack_from("<BBHHH", data, 4)
    pal = palette(data[0x10:0x30])
    step = tw * th // 2
    base = 0x30 + mw * mh * 2
    tiles = [indexed(data[base + i * step:base + (i + 1) * step], tw, th, 4, pal) for i in range(n)]
    cells = struct.unpack_from(f"<{mw * mh}H", data, 0x30)
    im = Image.new("RGB", (mw * tw, mh * th))
    for i, c in enumerate(cells):
        if c & 0x3FF < n:
            im.paste(tiles[c & 0x3FF], (i % mw * tw, i // mw * th))
    return [im]


def qmp(data: bytes) -> list[Image.Image]:
    """'QMP\\0' + 0x10 header, 16 palettes, 4bpp 48x32 isometric tiles, map cells last (not drawn).

    Which palette a tile uses is in the map cells; this sheet draws everything with palette 1."""
    pal = palette(data[0x30:0x50])
    n, cols = (0x1C010 - 0x210) // 768, 16
    sheet = Image.new("RGB", (cols * 48, (n + cols - 1) // cols * 32))
    for i in range(n):
        tile = indexed(data[0x210 + i * 768:0x210 + (i + 1) * 768], 48, 32, 4, pal)
        sheet.paste(tile, (i % cols * 48, i // cols * 32))
    return [sheet]


def images(data: bytes) -> list[Image.Image]:
    if bpe.is_block(data):
        data = bpe.decompress(data)
    if data[:4] == b"SPR\0":
        return spr(data)
    if data[:2] == b"BG" and data[3:4] == b"\0":
        return bg(data)
    if data[:4] == b"QMP\0":
        return qmp(data)
    if data[:4] == b"\x10\0\0\0" and len(data) > 20:
        return tim(data)
    try:
        table = bpe.entries(data)
    except (ValueError, struct.error):
        return []
    return [im for off, size in table if size for im in images(data[off:off + size])]


def archive(path: Path) -> list[tuple[int, bytes]]:
    """(id, entry); FACE.BPE has its own table: count, total, then count * (u32 id, u32 offset, u32 size)."""
    data = path.read_bytes()
    if path.name == "FACE.BPE":
        n = struct.unpack_from("<I", data)[0]
        rows = [struct.unpack_from("<III", data, 8 + i * 12) for i in range(n)]
        return [(i, data[o:o + s]) for i, o, s in rows]
    return [(i, data[o:o + s]) for i, (o, s) in enumerate(bpe.entries(data))]


def main() -> int:
    if len(sys.argv) < 4 or sys.argv[1] not in ("render", "sheet"):
        print(__doc__)
        return 2
    if sys.argv[1] == "render":
        out = Path(sys.argv[3])
        out.mkdir(parents=True, exist_ok=True)
        done = empty = 0
        skipped = []
        for i, raw in archive(Path(sys.argv[2])):
            if not raw:
                empty += 1
                continue
            ims = images(raw)
            if not ims:
                skipped.append(i)
            for k, im in enumerate(ims):
                im.save(out / f"{i:03d}_{k}.png")
                done += 1
        print(f"{Path(sys.argv[2]).name}: {done} images, {empty} empty entries, not images: {skipped}")
        return 0
    cell = int(sys.argv[4]) if len(sys.argv) > 4 else 128
    files = sorted(Path(sys.argv[2]).glob("*.png"))
    cols = max(1, 1280 // cell)
    rows = (len(files) + cols - 1) // cols
    sheet = Image.new("RGB", (cols * cell, rows * (cell + 10)), (64, 0, 64))
    draw = ImageDraw.Draw(sheet)
    for n, f in enumerate(files):
        im = Image.open(f).convert("RGB")
        im.thumbnail((cell - 2, cell - 2))
        x, y = n % cols * cell, n // cols * (cell + 10)
        sheet.paste(im, (x, y + 10))
        draw.text((x, y - 1), f.stem, fill=(255, 255, 0))
    sheet.save(sys.argv[3])
    print(f"{sys.argv[3]}: {len(files)} images")
    return 0


if __name__ == "__main__":
    sys.exit(main())
