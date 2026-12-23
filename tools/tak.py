"""TAK event scripts (entries of DATA/TALK.BPE). Format: docs/re/scripts.md.

    python -X utf8 tools/tak.py dis FILE.bin          disassemble one script
    python -X utf8 tools/tak.py stats FILE.bin ...    opcode table: argument shapes, targets, strings
"""
import struct
import sys
from collections import Counter, defaultdict
from dataclasses import dataclass
from pathlib import Path

MAGIC = b"TAK\0"
SLOTS = 256
CODE = 8 + SLOTS * 2


@dataclass
class Ins:
    off: int
    op: int
    length: int
    flags: int
    args: list  # ('b', n), ('w', n) or ('s', bytes)


def parse(data: bytes) -> tuple[int, list[int], list[Ins]]:
    """Header count, 256 entry points, instructions. Raises unless every byte from CODE to the end parses."""
    if data[:4] != MAGIC:
        raise ValueError("no TAK magic")
    size, count = struct.unpack_from("<HH", data, 4)
    if size != len(data):
        raise ValueError(f"header size {size:#x}, file {len(data):#x}")
    slots = list(struct.unpack_from(f"<{SLOTS}H", data, 8))
    out, p = [], CODE
    while p < size:
        op = data[p]
        if op == 0:
            out.append(Ins(p, 0, 1, 0, []))
            p += 1
            continue
        argc = data[p + 1]
        length = struct.unpack_from("<H", data, p + 2)[0]
        end = p + length
        if length < 4 or end > size:
            raise ValueError(f"{p:#x}: op {op:02x} length {length:#x}")
        # two MSB-first bitmaps of ceil(argc / 8) bytes: argument is a variable number; argument is one byte
        width = (argc + 7) // 8
        q = p + 4 + width * 2
        flags = int.from_bytes(data[p + 4:p + 4 + width], "big")
        kinds = int.from_bytes(data[p + 4 + width:q], "big")
        args = []
        for i in range(argc):
            if kinds >> (width * 8 - 1 - i) & 1:
                args.append(("b", data[q]))
                q += 1
            elif i == argc - 1 and end - q != 2:
                args.append(("s", data[q:end]))
                q = end
            else:
                args.append(("w", struct.unpack_from("<H", data, q)[0]))
                q += 2
        if q != end:
            raise ValueError(f"{p:#x}: op {op:02x} args end at {q:#x}, length says {end:#x}")
        out.append(Ins(p, op, length, flags, args))
        p = end
    return count, slots, out


TEXT_OPS = {0x1C, 0x1F, 0x58, 0x59}  # print, choice, message, speaker name


def targets(ins: Ins) -> list[int]:
    """Indexes of the arguments that name code: a value under 0x100 is an entry number, else a file offset."""
    n = len(ins.args)
    if ins.op in (0x02, 0x03, 0x45):
        return [0]
    if ins.op in (0x09, 0x0A):
        return [1]
    if ins.op == 0x0B:
        return [n - 1]
    if ins.op == 0x0C or 0x14 <= ins.op <= 0x19:
        return [2]
    if ins.op == 0x1F:
        return list(range(n - 1))
    if ins.op == 0x42:
        return list(range(1, n))
    return []


def speaker(name: bytes) -> bytes:
    """An op 59 as the game's scripts have it: one argument, a string."""
    return struct.pack("<BBHBB", 0x59, 1, 6 + len(name) + 1, 0, 0) + name + b"\0"


def build(data: bytes, new: dict[int, bytes], before: dict[int, bytes] | None = None) -> bytes:
    """The script with the strings of the instructions at the offsets in `new` replaced (bytes without the final zero).

    `before`: whole instructions to add in front of those at these offsets; a jump there meets the added one first.
    Lengths, entry points, branch targets and the header size follow. The 0x5000-byte buffer is the caller's matter.
    """
    before = before or {}
    count, slots, code = parse(data)
    at = {i.off: i for i in code}
    if bad := [f"{o:#x}" for o in new if o not in at or at[o].op not in TEXT_OPS]:
        raise ValueError(f"no text instruction at {bad}")
    if bad := [f"{o:#x}" for o in before if o not in at]:
        raise ValueError(f"no instruction at {bad}")
    if bad := [f"{o:#x}" for o, s in new.items() if len(s) < 2 or 0 in s]:
        raise ValueError(f"a string needs 2 bytes or more and no zero inside: {bad}")
    moved, pos = {}, CODE
    for i in code:
        moved[i.off] = pos
        pos += len(before.get(i.off, b"")) + i.length + (len(new[i.off]) + 1 - len(i.args[-1][1]) if i.off in new else 0)
    if pos > 0xFFFF:
        raise ValueError(f"script grows to {pos:#x} bytes: offsets are 16-bit")
    out = bytearray(MAGIC + struct.pack("<HH", pos, count))
    out += struct.pack(f"<{SLOTS}H", *(moved[s] if s else 0 for s in slots))
    for i in code:
        out += before.get(i.off, b"")
        if i.op == 0:
            out.append(0)
            continue
        jumps, width = targets(i), (len(i.args) + 7) // 8
        body = bytearray()
        for n, (kind, value) in enumerate(i.args):
            if kind == "s":
                body += new[i.off] + b"\0" if i.off in new else value
            elif kind == "b":
                body.append(value)
            else:
                body += struct.pack("<H", moved[value] if n in jumps and value >= 0x100 else value)
        maps = data[i.off + 4:i.off + 4 + width * 2]
        out += struct.pack("<BBH", i.op, len(i.args), 4 + len(maps) + len(body)) + maps + body
    return bytes(out)


def show(arg) -> str:
    kind, value = arg
    if kind == "s":
        return repr(value.decode("cp932", "backslashreplace"))
    return f"{value:02x}" if kind == "b" else f"{value:04x}"


def main() -> int:
    if len(sys.argv) < 3 or sys.argv[1] not in ("dis", "stats"):
        print(__doc__)
        return 2
    shapes, total = defaultdict(Counter), Counter()
    word_hits = defaultdict(Counter)
    bad = 0
    for name in sys.argv[2:]:
        data = Path(name).read_bytes()
        if not data:
            continue
        try:
            count, slots, code = parse(data)
        except (ValueError, IndexError, struct.error) as exc:
            print(f"{name}: {exc}")
            bad += 1
            continue
        starts = {i.off for i in code}
        lost = [f"{n}:{s:#x}" for n, s in enumerate(slots) if s and s not in starts]
        if lost:
            print(f"{name}: entry points off an instruction: {lost}")
            bad += 1
        if sys.argv[1] == "dis":
            entry = defaultdict(list)
            for n, s in enumerate(slots):
                if s:
                    entry[s].append(n)
            print(f"size {len(data):#x} count {count} slots used {sum(map(bool, slots))}")
            for i in code:
                mark = " <" + ",".join(f"{n:02x}" for n in entry[i.off]) + ">" if i.off in entry else ""
                low = f" /{i.flags:02x}" if i.flags else ""
                print(f"{i.off:04x}{mark} {i.op:02x} {' '.join(map(show, i.args))}{low}")
            continue
        for i in code:
            total[i.op] += 1
            shapes[i.op]["".join(k for k, _ in i.args) + (f"/{i.flags:02x}" if i.flags else "")] += 1
            for n, (k, v) in enumerate(i.args):
                if k == "w":
                    word_hits[i.op, n]["start" if v in starts else "no"] += 1
    if sys.argv[1] == "stats":
        for op in sorted(total):
            hits = {n: dict(c) for (o, n), c in word_hits.items() if o == op and c["start"]}
            print(f"{op:02x} x{total[op]} {dict(shapes[op].most_common(5))} {hits or ''}")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
