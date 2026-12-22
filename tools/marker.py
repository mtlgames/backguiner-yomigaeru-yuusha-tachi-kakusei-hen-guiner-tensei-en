"""Marker text: every line of the game replaced by its own id and filler as wide as the Japanese (build.py --marker).

Codes, printf fields and line breaks stay where the Japanese has them, so the screens work and each box names the string it
shows. What still shows Japanese isn't extracted. Ids are short: 54:02fe = talk script 54, x13640 = EXE 80013640,
u12 p12 w12 = unit, pilot, weapon name, s03 = speaker.
"""
import re

import extract
import font
import gametext
import insert
import tak

FILLER = "the quick brown fox jumps over the lazy dog and runs away from the pack " * 4
SPACING = ("half", "/half", "wide", "/wide")  # cell widths of the Japanese: no use in the proportional font
WIDTHS = font.widths()


def label(name: str) -> str:
    kind, _, rest = name.partition(":")
    if kind == "exe":
        return f"x{int(rest, 16):x}"
    if kind.startswith("sta"):
        return f"{'upw'[int(kind[3])]}{int(rest)}"
    return f"s{rest}" if kind == "spk" else f"{int(kind)}:{rest}"


def width(text: str) -> int:
    """Pixels in the proportional font."""
    return sum(WIDTHS[c] for c in text)


def cells(text: str) -> int:
    """Pixels of Japanese text in the game's 12 px window."""
    return sum(12 if len(c.encode("cp932")) == 2 else 8 for c in text)


def fill(start: str, pixels: int) -> str:
    """`start`, then words up to `pixels` wide."""
    out = start
    for word in FILLER.split():
        longer = f"{out} {word}" if out else word
        if width(longer) > pixels:
            break
        out = longer
    return out


def text(name: str, jp: str, box: str) -> str:
    if box == insert.TITLE_BOX:
        return f"{label(name)} {' '.join(gametext.FIELD.findall(jp))}"
    pieces = re.split(rf"({gametext.TOKEN.pattern}|{gametext.FIELD.pattern})", jp)
    out, mark = [], label(name)
    for n, piece in enumerate(pieces):
        if n % 2:  # a code or a printf field
            out.append("" if piece[1:-1] in SPACING else piece)
        elif piece.strip():
            out.append(fill(mark, cells(piece)))
            mark = ""
        else:
            out.append(piece)
    return "".join(out)


def speaker_ids(speakers: dict[str, str]) -> dict[str, str]:
    """{id of a "speaker" instruction: spk id of its name}"""
    out = {}
    for index, script in enumerate(extract.archive("TALK.BPE")):
        for ins in tak.parse(script)[2] if script else ():
            if ins.op == 0x59:
                out[f"{index + 1:03d}:{ins.off:04x}"] = speakers[gametext.decode(ins.args[-1][1][:-1])]
    return out


def texts() ->dict[str, str]:
    return {name: text(name, row["jp"], row["box"]) for name, row in extract.load().items()}
