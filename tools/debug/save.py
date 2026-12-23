"""Save editor for memory cards the game wrote (docs/re/debug.md, Saves). Never starts from zeros.

    python -X utf8 tools/debug/save.py show CARD.mcd
    python -X utf8 tools/debug/save.py edit BASE.mcd OUT.mcd stage=7 turn=1000 var:10f=54 flag:30d=1 unit:1.exp=99 ...

stage 1-10; turn 1 up, 1000 = stage cleared (loading it goes on to the next stage). var: and flag: numbers are hex.
unit:SLOT.FIELD (player side; enemy:SLOT.FIELD for theirs): level hp sync (100 per level) burning exp x y,
unit pilot (record numbers of script/status.tsv, sta0 and sta1).
Both checksums are recomputed. Only the first save of the card is touched.
"""
import argparse
import re
import struct
import sys
from pathlib import Path

BLOCK = 0x2000
NAME = b"BISLPS-01217BG"
# Offsets inside the save's 8 KB block. 200-26F, 280-37F, 380-67F are copies of RAM 8007F650, 8007ADD0, 8007B0B8.
GENERAL, TURN, STAGE, FLAGS, VARS = 0x200, 0x210, 0x220, 0x280, 0x380
SUM_HEAD, HEAD = 0x27E, (0x200, 0x27E)
SUM_ALL, ALL = 0x1580, (0x200, 0x1580)
UNITS, SIDE, RECORD = 0xB00, 0x540, 28
FIELDS = {"x": ("B", 0), "y": ("B", 1), "unit": ("B", 2), "pilot": ("B", 3), "level": ("B", 5),
          "hp": ("<H", 0x12), "sync": ("<H", 0x14),
          "burning": ("<H", 0x16), "exp": ("<H", 0x18)}
V_TURN, V_STAGE = 0x83, 0x85
TITLE_STAGE = re.compile("第[０-９]+話")


def checksum(data):
    """Each byte times (the byte before it + 1), low 16 bits."""
    total = before = 0
    for v in data:
        total += v * ((before + 1) & 0xFF)
        before = v
    return total & 0xFFFF


class Save:
    def __init__(self, path):
        self.card = bytearray(Path(path).read_bytes())
        if self.card[:2] != b"MC":
            raise ValueError(f"{path}: not a memory card image")
        slots = [i for i in range(1, 16) if self.card[128 * i] == 0x51 and self.card[128 * i + 10:].startswith(NAME)]
        if not slots:
            raise ValueError(f"{path}: no save of this game")
        self.at = slots[0] * BLOCK
        for at, (a, z) in ((SUM_HEAD, HEAD), (SUM_ALL, ALL)):
            if self.get("<H", at) != checksum(self.block(a, z)):
                raise ValueError(f"{path}: checksum at {at:#x} is wrong")

    def block(self, a, z):
        return self.card[self.at + a:self.at + z]

    def get(self, fmt, at):
        return struct.unpack_from(fmt, self.card, self.at + at)[0]

    def put(self, fmt, at, value):
        struct.pack_into(fmt, self.card, self.at + at, value)

    def title(self):
        return bytes(self.block(4, 0x44)).split(b"\0")[0].decode("cp932")

    def var(self, n):
        return self.get("<h", VARS + 2 * n)

    def flag(self, n):
        return self.get("B", FLAGS + n // 8) >> (7 - n % 8) & 1

    def unit(self, side, slot):
        if not 0 <= slot < SIDE // RECORD:
            raise ValueError(f"unit slot {slot}")
        return UNITS + side * SIDE + slot * RECORD

    def set(self, key, value):
        kind, _, rest = key.partition(":")
        if kind == "stage":
            if not 1 <= value <= 10:
                raise ValueError("stage is 1-10")
            self.put("<h", VARS + 2 * V_STAGE, value)
            self.put("B", STAGE, value)
            wide = str(value).translate({ord("0") + d: chr(ord("０") + d) for d in range(10)})
            title = TITLE_STAGE.sub(f"第{wide}話", self.title()).encode("cp932")
            self.card[self.at + 4:self.at + 0x44] = title.ljust(0x40, b"\0")
        elif kind == "turn":
            self.put("<h", VARS + 2 * V_TURN, value)
            self.put("<h", TURN, value)
        elif kind == "var":
            self.put("<h", VARS + 2 * int(rest, 16), value)
        elif kind == "flag":
            n = int(rest, 16)
            at, bit = FLAGS + n // 8, 0x80 >> n % 8
            old = self.get("B", at)
            self.put("B", at, old | bit if value else old & ~bit)
        elif kind in ("unit", "enemy"):
            slot, _, field = rest.partition(".")
            fmt, off = FIELDS[field]
            at = self.unit(kind == "enemy", int(slot))
            if not any(self.block(at, at + RECORD)):
                raise ValueError(f"{kind} slot {slot} is empty")
            self.put(fmt, at + off, value)
        else:
            raise ValueError(f"unknown field {key}")

    def seal(self):
        self.put("<H", SUM_HEAD, checksum(self.block(*HEAD)))
        self.put("<H", SUM_ALL, checksum(self.block(*ALL)))

    def write(self, path):
        self.seal()
        Path(path).write_bytes(self.card)

    def show(self):
        print(self.title())
        print(f"stage {self.var(V_STAGE)}  turn {self.var(V_TURN)}  (header: {self.get('B', STAGE)}, {self.get('<h', TURN)})")
        print("flags " + " ".join(f"{n:03x}" for n in range(0x800) if self.flag(n)))
        print("vars  " + " ".join(f"{n:03x}={self.var(n)}" for n in range(0x180) if self.var(n)))
        for side, kind in enumerate(("unit", "enemy")):
            for slot in range(SIDE // RECORD):
                at = self.unit(side, slot)
                if any(self.block(at, at + RECORD)):
                    print(f"{kind}:{slot} " + " ".join(f"{k}={self.get(f, at + o)}" for k, (f, o) in FIELDS.items()))


def edit(base, out, changes):
    save = Save(base)
    for key, value in changes.items():
        save.set(key, value)
    save.write(out)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("command", choices=("show", "edit"))
    ap.add_argument("card")
    ap.add_argument("out", nargs="?")
    ap.add_argument("changes", nargs="*")
    a = ap.parse_args()
    if a.command == "show":
        Save(a.card).show()
        return 0
    if not a.out:
        ap.error("edit needs OUT.mcd")
    edit(a.card, a.out, {k: int(v) for k, _, v in (c.partition("=") for c in a.changes)})
    return 0


if __name__ == "__main__":
    sys.exit(main())
