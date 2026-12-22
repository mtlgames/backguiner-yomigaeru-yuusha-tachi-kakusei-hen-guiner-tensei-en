"""BPEver blocks (Gage byte-pair encoding) and the .BPE / .PAC archives that hold them. See docs/re/archives.md.

    python -X utf8 tools/bpe.py list FILE.BPE
    python -X utf8 tools/bpe.py unpack FILE.BPE OUTDIR     (one NNN.bin per entry, decompressed)
"""
import struct
import sys
from pathlib import Path

MAGIC = b"BPEver"
HEADER = 0x18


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
