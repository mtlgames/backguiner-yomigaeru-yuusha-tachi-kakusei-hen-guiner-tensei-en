"""Puts English into the game's files: {id: text} in the notation of script/ -> {path on the disc: new bytes}.

Ids without a text keep the Japanese, so a half-translated game builds and runs. build.py calls files().
"""
import re

import bpe
import disc
import engine
import extract
import gametext
import tak

TITLE_BYTES = 64  # the BIOS memory card screen shows 32 full-width characters
TITLE_BOX = "card_title"
NAME_WINDOW, NAME_WINDOW_EN = (220, 100, 84, 12), (192, 100, 112, 12)  # x, y, w, h
MAPS = range(101, 110)  # scripts of the floors the player walks through
# Elsewhere, windows with a place name over 192 pixels: script -> op 1A. None has a portrait at the top right, which the wide one
# covers. 240F, 370B and 38DB have short names, but nothing erases the wide window before them (240F: the one of the map the player
# just walked, 108): a narrow one would leave its end. No other script opens a place without op 52 after a wide one.
LONG_PLACES = {30: (0x1140, 0x17C1), 31: (0x254,), 59: (0x20E8, 0x21FA, 0x240F, 0x24E7, 0x2E17, 0x367D, 0x370B, 0x38DB)}
NAME_BYTES = extract.NAME - 1
WEAPONS, WEAPON_BYTES = 2, 8  # the unit menu (8003CAE0) puts four names with their colours into one %s of 0x50 bytes


def full_width(text: str) -> str:
    """ASCII as full-width Shift-JIS, for the BIOS screen. printf fields stay."""
    out, at = "", 0
    for field in [*gametext.FIELD.finditer(text), None]:
        part = text[at:field.start() if field else len(text)]
        out += "".join("\u3000" if c == " " else {'"': "\u201d", "'": "\u2019"}.get(c, chr(ord(c) + 0xFEE0))
                       if " " <= c < "\x7f" else c for c in part)
        if field:
            out, at = out + field[0], field.end()
    return out


def encode(text: str, box: str) -> bytes:
    if box != TITLE_BOX:
        return gametext.encode(gametext.english(text))
    raw = gametext.encode(full_width(text))
    longest = len(re.sub(rb"%s", b"0000", raw))  # two full-width digits
    if longest > TITLE_BYTES:
        raise ValueError(f"save title of {longest} bytes, at most {TITLE_BYTES}: {text!r}")
    return raw


def wider(script: bytes, number: int) -> bytes:
    """Windows of the script (game's number) that English needs wider: (op, its first bytes, new ones).

    Op 1B opens the name under a portrait, from 84 to 112 pixels to the left: "Superintendent Suda". Op 52 erases it, frame
    included. Op 1A opens a preset: on the maps the building and the room share a line, in preset 2 (engine.asm); so do long places."""
    swaps = [(0x1B, NAME_WINDOW, NAME_WINDOW_EN), (0x52, framed(NAME_WINDOW), framed(NAME_WINDOW_EN)), (0x1A, (6,), (2,))]
    out = bytearray(script)
    for ins in tak.parse(script)[2]:
        if ins.op == 0x1A and number not in MAPS and ins.off not in LONG_PLACES.get(number, ()):
            continue
        for op, old, new in swaps:
            if ins.op == op and tuple(value for _kind, value in ins.args[:len(old)]) == old:
                at = script.index(bytes(old), ins.off + 1, ins.off + ins.length)
                out[at:at + len(old)] = bytes(new)
    return bytes(out)


def framed(window: tuple[int, int, int, int]) -> tuple[int, int, int, int]:
    x, y, w, h = window
    return x - 8, y - 8, w + 16, h + 16


def paired(number: int, script: bytes, original: bytes) -> list[tuple[tak.Ins, tak.Ins | None]]:
    """The instructions of a script of either build beside the original's; None beside a name that talk() added."""
    new, old = tak.parse(script)[2], tak.parse(original)[2]
    if len(new) != len(old):
        for off in sorted((o for n, o in extract.MISSED_NAMES if n == number), reverse=True):
            old.insert(next(k for k, ins in enumerate(old) if ins.off == off), None)
    return list(zip(new, old, strict=True))


def talk(texts: dict[str, str]) -> bytes | None:
    """DATA/TALK.BPE with the lines and speaker names in `texts`."""
    data = (disc.tree(1) / "DATA/TALK.BPE").read_bytes()
    items = [data[o:o + s] for o, s in bpe.entries(data)]
    speakers = {row["jp"]: texts[i] for i, row in extract.load().items() if i.startswith("spk:") and i in texts}
    changed = False
    for index, raw in enumerate(items):
        if not raw:
            continue
        script, new = bpe.decompress(raw) if bpe.is_block(raw) else raw, {}
        for ins in tak.parse(script)[2]:
            text = texts.get(f"{index + 1:03d}:{ins.off:04x}")
            if ins.op == 0x59:
                text = speakers.get(gametext.decode(ins.args[-1][1][:-1]))
            if ins.op in tak.TEXT_OPS and text is not None:
                new[ins.off] = encode(text, "")
        if new:
            missed = {off: tak.speaker(encode(speakers.get(name, name), ""))
                      for (number, off), name in extract.MISSED_NAMES.items() if number == index + 1}
            script = tak.build(wider(script, index + 1), new, missed)
            items[index] = bpe.compress(script)
            if max(len(script), len(items[index])) > engine.SCRIPT_BUFFER:
                raise ValueError(f"script {index + 1:03d} grew to {len(script):#x} bytes ({len(items[index]):#x} packed): "
                                 f"the buffer holds {engine.SCRIPT_BUFFER:#x}")
            changed = True
    return bpe.pack(items, 0x800) if changed else None


def status(texts: dict[str, str], strings: engine.Strings) -> bytes | None:
    """DATA/STATUS.BPE with the names in `texts`. One over 16 bytes (a weapon: 8) goes to the engine's string table."""
    data = (disc.tree(1) / "DATA/STATUS.BPE").read_bytes()
    items = [data[o:o + s] for o, s in bpe.entries(data)]
    tables = [bytearray(bpe.decompress(r) if bpe.is_block(r) else r) for r in items]
    changed = set()
    for name, _kind, field in extract.names(tables):
        if name not in texts:
            continue
        table, record = int(name[3]), int(name[5:])
        raw = encode(texts[name], "")
        if len(raw) > (WEAPON_BYTES if table == WEAPONS else NAME_BYTES):
            raw = strings.add(raw)
        at = record * extract.RECORDS[table][0]
        tables[table][at:at + len(field)] = raw.ljust(len(field), b"\0")
        changed.add(table)
    for t in changed:
        items[t] = bpe.compress(bytes(tables[t])) if bpe.is_block(items[t]) else bytes(tables[t])
    return bpe.pack(items, 4 if any(o % 0x800 for o, _s in bpe.entries(data)) else 0x800) if changed else None


def files(texts: dict[str, str]) -> dict[str, bytes]:
    """Every changed file but the EXE's name, which differs per disc: it is under "EXE"."""
    rows, strings = extract.load(), engine.Strings()
    out = {"DATA/STATUS.BPE": status(texts, strings), "DATA/TALK.BPE": talk(texts)}
    exe = {}
    for name, text in texts.items():
        if name.startswith("exe:"):
            exe[0x80000000 + int(name[4:], 16)] = encode(text, rows[name]["box"])
    out["EXE"] = engine.build(extract.exe_bytes(), exe, strings)
    return {path: data for path, data in out.items() if data is not None}
