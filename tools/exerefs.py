"""Address references in the PS-X EXE: pointer words, jal targets, lui+lo pairs and $gp-relative accesses.

    python -X utf8 tools/exerefs.py EXE LO [HI]      every reference into LO..HI (hex RAM addresses)
"""
import struct
import sys
from collections import defaultdict
from pathlib import Path

BASE, HEADER = 0x80010000, 0x800
SIGNED_LO = {0x08, 0x09, 0x20, 0x21, 0x23, 0x24, 0x25, 0x28, 0x29, 0x2B}


def find_gp(words: list[int]) -> int | None:
    """$gp from the first lui $gp / addiu $gp,$gp pair of the startup code."""
    high = None
    for w in words:
        if w >> 16 == 0x3C1C:
            high = (w & 0xFFFF) << 16
        elif w >> 16 == 0x279C and high is not None:
            lo = w & 0xFFFF
            return (high + lo - (0x10000 if lo & 0x8000 else 0)) & 0xFFFFFFFF
    return None


def references(exe: bytes) -> dict[int, list[tuple[str, int]]]:
    """target -> [(kind, address of the referring instruction or word)]"""
    n = (len(exe) - HEADER) // 4
    words = list(struct.unpack_from(f"<{n}I", exe, HEADER))
    end = BASE + n * 4
    refs = defaultdict(list)
    gp = find_gp(words)
    regs: dict[int, tuple[int, int]] = {}
    for i, w in enumerate(words):
        pc = BASE + i * 4
        if BASE <= w < end:
            refs[w].append(("ptr", pc))
        op, rs, rt, imm = w >> 26, w >> 21 & 31, w >> 16 & 31, w & 0xFFFF
        if op == 3:
            refs[0x80000000 | (w & 0x3FFFFFF) << 2].append(("jal", pc))
        elif op == 0x0F:
            regs[rt] = (imm << 16, i)
        elif op in SIGNED_LO or op == 0x0D:
            simm = imm if op == 0x0D or imm < 0x8000 else imm - 0x10000
            if rs in regs and i - regs[rs][1] <= 32:
                refs[(regs[rs][0] + simm) & 0xFFFFFFFF].append(("lui", pc))
            elif rs == 28 and gp is not None and op != 0x0D:
                refs[(gp + simm) & 0xFFFFFFFF].append(("gp", pc))
            if op in (8, 9, 0x0D) and rt in regs:
                del regs[rt]
        elif op == 0 and w & 0x3F == 0x21 and (w >> 11 & 31) in regs and (rs == (w >> 11 & 31) or rt == (w >> 11 & 31)):
            pass  # addu $at,$at,$idx keeps the high half
        elif op == 0 and (w >> 11 & 31) in regs:
            del regs[w >> 11 & 31]
    return refs


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    exe = Path(sys.argv[1]).read_bytes()
    lo = int(sys.argv[2], 16)
    hi = int(sys.argv[3], 16) if len(sys.argv) > 3 else lo
    refs = references(exe)
    for target in sorted(refs):
        if lo <= target <= hi:
            print(f"{target:08x} " + " ".join(f"{k}@{a:08x}" for k, a in refs[target]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
