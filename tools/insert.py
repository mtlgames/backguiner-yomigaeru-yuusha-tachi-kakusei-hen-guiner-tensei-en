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


def wider(script: bytes) -> bytes:
    """The windows for a name under a portrait (op 1B) from 84 to 112 pixels, to the left: "Superintendent Suda"."""
    out = bytearray(script)
    for ins in tak.parse(script)[2]:
        if ins.op == 0x1B and [value for _kind, value in ins.args[:4]] == list(NAME_WINDOW):
            at = script.index(bytes(NAME_WINDOW), ins.off, ins.off + ins.length)
            out[at:at + 4] = bytes(NAME_WINDOW_EN)
    return bytes(out)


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
            script = tak.build(wider(script), new)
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
