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
