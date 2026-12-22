"""BPEver blocks (Gage byte-pair encoding) and the .BPE / .PAC archives that hold them. See docs/re/archives.md.

    python -X utf8 tools/bpe.py list FILE.BPE
    python -X utf8 tools/bpe.py unpack FILE.BPE OUTDIR     (one NNN.bin per entry, decompressed)

compress() and pack() give back the original files byte for byte (tests/test_identity.py).
"""
import struct
import sys
from pathlib import Path

MAGIC = b"BPEver"
HEADER = 0x18
BLOCK = 0x2000      # a block ends at this many bytes,
MAXCHARS = 200      # or once this many different byte values are in it
HASH = 0x2000       # pair-count slots: ties between pairs go to the lowest slot, so the size matters
THRESHOLD = 3       # a pair is replaced only if it occurs this often


def checksum(header: bytes) -> int:
    """Header check at 0x16: sum over bytes 0..0x15 of (rol8(b, i & 7) + 1) & 0xFF (game: 8002C9F0)."""
    total = 0
    for i, b in enumerate(header[:0x16]):
        s = i & 7
        total += (((b << s) | (b >> (8 - s))) + 1) & 0xFF
    return total & 0xFFFF


def is_block(data: bytes) -> bool:
    return data[:6] == MAGIC and len(data) >= HEADER and checksum(data) == struct.unpack_from("<H", data, 0x16)[0]


def decompress(data: bytes) -> bytes:
    """Expand one BPEver block (game: 8002CD58, loop at 8002CA48)."""
    if not is_block(data):
        raise ValueError("not a BPEver block")
    usize, csize, _bs, nblocks = struct.unpack_from("<IIHH", data, 8)
    out = bytearray()
    p = HEADER
    for _ in range(nblocks):
        left = list(range(256))
        right = [0] * 256
        c = 0
        while c != 256:
            n = data[p]
            p += 1
            if n > 127:
                c += n - 127
                n = 0
            if c == 256:
                break
            for _i in range(n + 1):
                left[c] = data[p]
                p += 1
                if left[c] != c:
                    right[c] = data[p]
                    p += 1
                c += 1
        size = data[p] | data[p + 1] << 8
        p += 2
        for b in data[p:p + size]:
            stack = [b]
            while stack:
                x = stack.pop()
                if left[x] == x:
                    out.append(x)
                else:
                    stack.append(right[x])
                    stack.append(left[x])
        p += size
    if len(out) != usize:
        raise ValueError(f"expanded to {len(out)}, header says {usize}")
    if p - HEADER != csize:
        raise ValueError(f"read {p - HEADER} packed bytes, header says {csize}")
    return bytes(out)


def _pair_table(left: list[int], right: list[int]) -> bytes:
    """Gage's run format. The odd-looking run condition is his, and decides the exact bytes."""
    out = bytearray()
    c = 0
    while c < 256:
        if left[c] == c:
            n = 1
            c += 1
            while n < 127 and c < 256 and left[c] == c:
                n += 1
                c += 1
            out.append(n + 127)
            n = 0
            if c == 256:
                break
        else:
            n = 0
            c += 1
            while (n < 127 and c < 256 and left[c] != c) or (n < 125 and c < 254 and left[c + 1] != c + 1):
                n += 1
                c += 1
            out.append(n)
            c -= n + 1
        for _ in range(n + 1):
            out.append(left[c])
            if left[c] != c:
                out.append(right[c])
            c += 1
    return bytes(out)


def _pack_block(src: bytes) -> bytes:
    first, second, count = [0] * HASH, [0] * HASH, [0] * HASH

    def slot(a, b):
        i = (a ^ (b << 5)) & (HASH - 1)
        while count[i] and (first[i] != a or second[i] != b):
            i = (i + 1) & (HASH - 1)
        first[i], second[i] = a, b
        return i

    def more(a, b):
        i = slot(a, b)
        if count[i] < 255:
            count[i] += 1

    def fewer(a, b):
        i = slot(a, b)
        if count[i] > 1:
            count[i] -= 1

    for a, b in zip(src, src[1:]):
        more(a, b)
    used = set(src)
    left, right = list(range(256)), [0] * 256
    buf = src
    for code in range(255, -1, -1):
        if code in used:
            continue
        best = max(count)
        if best < THRESHOLD:
            break
        i = count.index(best)
        a, b = first[i], second[i]
        pair = bytes((a, b))
        out = bytearray()
        r, hit = 0, buf.find(pair)
        while hit >= 0:
            out += buf[r:hit]
            r = hit + 2
            if out:
                fewer(out[-1], a)
                more(out[-1], code)
            if r < len(buf):
                fewer(b, buf[r])
                more(code, buf[r])
            out.append(code)
            hit = buf.find(pair, r)
        buf = bytes(out + buf[r:])
        left[code], right[code] = a, b
        count[slot(a, b)] = 1
    return _pair_table(left, right) + struct.pack("<H", len(buf)) + buf


def split(data: bytes) -> list[bytes]:
    """Cut data into blocks as the original packer did, with its empty last block when the data ends on a full one."""
    out = []
    start = 0
    while True:
        seen = set()
        end = start
        while end < len(data) and end - start < BLOCK and len(seen) < MAXCHARS:
            seen.add(data[end])
            end += 1
        out.append(data[start:end])
        if end == len(data) and end - start < BLOCK and len(seen) < MAXCHARS:
            return out
        start = end


def compress(data: bytes) -> bytes:
    blocks = [_pack_block(b) for b in split(data)]
    body = b"".join(blocks)
    head = MAGIC + b"@\0" + struct.pack("<IIHHH", len(data), len(body), BLOCK, len(blocks), 0)
    return head + struct.pack("<H", checksum(head)) + body


def entries(arc: bytes) -> list[tuple[int, int]]:
    """(offset, size) of each archive entry: u32 count, u32 total size, then count * (u32 offset, u32 size)."""
    count, _total = struct.unpack_from("<II", arc, 0)
    if not 0 < count < 0x1000 or 8 + count * 8 > len(arc):
        raise ValueError("not an archive")
    table = [struct.unpack_from("<II", arc, 8 + i * 8) for i in range(count)]
    for off, size in table:
        if off + size > len(arc):
            raise ValueError("entry past the end of the archive")
    return table


def face_entries(arc: bytes) -> list[tuple[int, int, int]]:
    """(id, offset, size) of each FACE.BPE entry: the one archive with an id before each offset."""
    count = struct.unpack_from("<I", arc, 0)[0]
    return [struct.unpack_from("<III", arc, 8 + i * 12) for i in range(count)]


def pack(items: list[bytes], align: int, ids: list[int] | None = None) -> bytes:
    """Build an archive from its entries as stored (b"" = empty slot). align: 0x800 or 4, as in the original file."""
    def pad(n):
        return -(-n // align) * align

    if ids is not None and len(ids) != len(items):
        raise ValueError("one id per entry")
    pos = pad(8 + len(items) * (8 if ids is None else 12))
    table = bytearray()
    body = bytearray()
    start = pos
    for i, item in enumerate(items):
        if ids is not None:
            table += struct.pack("<I", ids[i])
        table += struct.pack("<II", pos, len(item))
        body += item + bytes(pad(len(item)) - len(item))
        pos = start + len(body)
    head = struct.pack("<II", len(items), pos) + table
    return head + bytes(start - len(head)) + body


def main() -> int:
    if len(sys.argv) < 3 or sys.argv[1] not in ("list", "unpack"):
        print(__doc__)
        return 2
    arc = Path(sys.argv[2]).read_bytes()
    table = entries(arc)
    print(f"{sys.argv[2]}: {len(table)} entries, header total {struct.unpack_from('<I', arc, 4)[0]:#x}, file {len(arc):#x}")
    out = Path(sys.argv[3]) if sys.argv[1] == "unpack" else None
    if out:
        out.mkdir(parents=True, exist_ok=True)
    for i, (off, size) in enumerate(table):
        raw = arc[off:off + size]
        packed = is_block(raw)
        data = decompress(raw) if packed else raw
        if out:
            (out / f"{i:03d}.bin").write_bytes(data)
        else:
            print(f"{i:3d} {off:#08x} {size:#07x} {'bpe' if packed else 'raw'} {len(data):#07x} {data[:12].hex()}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
