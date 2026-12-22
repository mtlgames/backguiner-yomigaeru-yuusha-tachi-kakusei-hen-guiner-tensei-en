"""Annotated listing of the game's executable, for reverse engineering.

    python -X utf8 tools/exedis.py ADDR [END]     print a range (hex; END defaults to the next `jr $ra`)
    python -X utf8 tools/exedis.py --all FILE     write the whole code section to FILE

Beyond the skill's disasm.py it resolves $gp accesses, lui + low-half pairs (within a straight run) and jump tables, and
shows the Shift-JIS string at an address. Needs capstone and work/disc1/tree (tools/disc.py).
"""
import struct
import sys
from pathlib import Path

import capstone

ROOT = Path(__file__).resolve().parents[1]
EXE = ROOT / "work/disc1/tree/SLPS_012.17"
CODE = (0x80013C00, 0x80060000)

data = EXE.read_bytes()
BASE, SIZE = struct.unpack_from("<II", data, 0x18)
body = data[0x800:]


def word(addr):
    return struct.unpack_from("<I", body, addr - BASE)[0]


def find_gp():
    """lui $gp / addiu $gp pair in the startup code."""
    for a in range(BASE, BASE + SIZE - 8, 4):
        w = word(a)
        if w >> 16 == 0x3C1C and word(a + 4) >> 16 == 0x279C:
            lo = word(a + 4) & 0xFFFF
            return ((w & 0xFFFF) << 16) + lo - (0x10000 if lo & 0x8000 else 0)
    raise SystemExit("no $gp setup found")


GP = find_gp()


def text(addr):
    """The string at addr when it looks like one."""
    if not BASE <= addr < BASE + SIZE:
        return ""
    raw = body[addr - BASE:addr - BASE + 60].split(b"\0")[0]
    if len(raw) < 2:
        return ""
    try:
        s = raw.decode("cp932")
    except UnicodeDecodeError:
        return ""
    return f" {s!r}" if all(c.isprintable() or c in "\n\r\t" for c in s) else ""


def lines(lo, hi):
    md = capstone.Cs(capstone.CS_ARCH_MIPS, capstone.CS_MODE_MIPS32 | capstone.CS_MODE_LITTLE_ENDIAN)
    regs = {}
    for a in range(lo, hi, 4):
        w = word(a)
        ins = next(md.disasm(struct.pack("<I", w), a), None)
        if ins is None:
            yield a, f"{a:08X} .word {w:08x}"
            continue
        op, rs, rt = w >> 26, w >> 21 & 31, w >> 16 & 31
        imm = (w & 0xFFFF) - (0x10000 if w & 0x8000 else 0)
        note = ""
        if op == 0x0F:  # lui
            regs[rt] = (w & 0xFFFF) << 16
        elif op in (0x09, 0x0D) or op >= 0x20:
            base = GP if rs == 28 else regs.get(rs)
            if base is not None:
                t = base + (w & 0xFFFF if op == 0x0D else imm) & 0xFFFFFFFF
                note = f"  ; {t:08X}{text(t)}"
                if op in (0x09, 0x0D):
                    regs[rt] = t
                elif op < 0x28:
                    regs.pop(rt, None)
            elif op < 0x28:
                regs.pop(rt, None)
        elif op == 0 and w >> 11 & 31 and not (w & 63 == 0x21 and (rs in regs) != (rt in regs)):
            regs.pop(w >> 11 & 31, None)
        elif op == 0:
            regs[w >> 11 & 31] = regs.get(rs, 0) + regs.get(rt, 0)  # table base + index
        elif op in (3,):
            regs = {k: v for k, v in regs.items() if 16 <= k <= 23}
        yield a, f"{a:08X} {ins.mnemonic} {ins.op_str}{note}"
        if w == 0x03E00008:
            regs = {}


def main():
    if len(sys.argv) < 2:
        print(__doc__)
        return 2
    if sys.argv[1] == "--all":
        Path(sys.argv[2]).write_text("\n".join(t for _, t in lines(*CODE)), encoding="utf-8")
        return 0
    lo = int(sys.argv[1], 16)
    hi = int(sys.argv[2], 16) if len(sys.argv) > 2 else None
    stop = None
    for a, t in lines(lo, hi or BASE + SIZE):
        print(t[2:])
        if not hi:
            if stop == a:
                break
            if word(a) == 0x03E00008:
                stop = a + 4
    return 0


if __name__ == "__main__":
    sys.exit(main())
