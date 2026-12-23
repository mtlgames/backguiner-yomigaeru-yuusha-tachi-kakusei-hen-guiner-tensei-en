"""String viewer: draws any string of the game in the game's own windows and shoots every page of it.

    python -X utf8 tools/debug/view.py                      every string, in parallel blocks
    python -X utf8 tools/debug/view.py 054 030:0314 exe:01  only ids that start with one of these
    --out DIR (work/qa/view)   --jobs N (6)
    --build en|marker|qa    the English discs as build.py left them in build/ and work/build/ (default: the originals)

String ids (always the original's, also for a build): 054:02fe = TALK script 54 (the game's number, file index + 1), instruction offset; exe:013640 = address in
the EXE; sta1:012 = record 12 of STATUS.BPE table 1 (0 units, 1 pilots, 2 weapons and items).
Shots: <out>/<block>/<id>_<page>.png. <out>/strings.tsv lists every id with its shots and text. Exit 1 unless each was
drawn and shot.

How: a block is an event script made of the text instructions of the real ones (windows, faces, names, messages, choices),
with the branches left out, which warp.lua plays as the scene "view". EXE strings and names go through the message window
as print instructions, so a "%d" shows as such; the screens that really draw them are scenes.
"""
import argparse
import hashlib
import re
import shutil
import struct
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[2]
sys.path.append(str(ROOT / "tools"))
import bpe  # noqa: E402
import disc  # noqa: E402
import insert  # noqa: E402
import tak  # noqa: E402
from skill import SCRIPTS  # noqa: E402

sys.path.append(str(SCRIPTS))
from pool import run_cmd, run_pool  # noqa: E402

CODE_AT, CODE_MAX = 0x1000, 0x3E00  # warp.lua's CODE_AT; script buffers hold 0x5000 bytes
BLOCK_STRINGS = 150
FRAMES = 24000
FRAME_COLOUR = (90, 255, 255)  # a window's edge: a shot without it shows no window
WINDOW, CLOSE, FACE, PRINT, CHOICE, MESSAGE, NAME = 0x1A, 0x52, 0x31, 0x1C, 0x1F, 0x58, 0x59
KEEP = {WINDOW, 0x1B, CLOSE, FACE, PRINT, CHOICE, MESSAGE, NAME, 0x34}
EXE_BASE = 0x80010000 - 0x800
EXE_TEXT = [(0x800, 0x4400), (0x5A9AC, 0x5ABC0)]  # file ranges with strings (docs/re/text.md)


def op(code, *args):
    """One instruction; ints are bytes, the last argument may be a string."""
    width = (len(args) + 7) // 8
    kinds = sum(1 << (width * 8 - 1 - i) for i, a in enumerate(args) if isinstance(a, int))
    body = b"".join(bytes([a]) if isinstance(a, int) else a for a in args)
    size = 4 + 2 * width + len(body)
    return struct.pack("<BBH", code, len(args), size) + bytes(width) + kinds.to_bytes(width, "big") + body


PAUSE = op(0x43, 24)  # long enough for view.lua to see that the text stands still
START = op(0x44, 0) + op(0x54) + op(FACE) + op(CLOSE) + op(0x3A, 0, 0) + op(0x3A, 100, 10)  # as the story scenes do


def unpacked(raw):
    return bpe.decompress(raw) if bpe.is_block(raw) else raw


def entries(path):
    data = path.read_bytes()
    return [unpacked(data[o:o + s]) if s else b"" for o, s in bpe.entries(data)]


def script_groups(number, data, original):
    """Runs of text instructions that belong together: [(bytes, [(offset in bytes, id, text)])]."""
    _count, slots, code = tak.parse(data)
    named = {new.off: old.off for new, old in insert.paired(number, data, original) if old}
    starts = {s for s in slots if s}
    groups, out, ids, window = [], b"", [], False

    def end():
        nonlocal out, ids, window
        if ids:
            groups.append((out + op(FACE) + op(CLOSE), ids))
        out, ids, window = b"", [], False

    before = 0
    for ins in code:
        if ins.off in starts or ins.op in (0x00, 0x02) or (ins.op == CLOSE and ids):
            end()
        if ins.op in KEEP and not (ins.op == CLOSE):
            raw = bytearray(data[ins.off:ins.off + ins.length])
            if ins.op in tak.TEXT_OPS:
                caption = before == 0x05  # a room's caption routine opened window 6 and wrote the building
                if ins.op in (PRINT, CHOICE) and (caption or not window):
                    if ids:
                        end()
                    out += op(WINDOW, 6 if caption else 3)
                    window = True
                text = ins.args[-1][1]
                if ins.op == CHOICE:  # every answer goes on behind the choice: fix_choices() fills in the targets
                    raw = op(CHOICE, *[b"\0\0"] * (len(ins.args) - 1), text)
                if ins.op in (PRINT, MESSAGE):  # a plain comma is only a pause, in which the line looks finished
                    text = re.sub(rb"(?<!&),", b"", text)
                    raw = op(PRINT, text)
                if ins.op == MESSAGE:  # the byte is the typing speed, frames per character
                    raw = op(MESSAGE, 1, text)
                if ins.off in named:  # a name the build added has no id
                    ids.append((len(out) + len(raw) - len(text), f"{number:03d}:{named[ins.off]:04x}", text))
                window = window or ins.op in (NAME, MESSAGE)
                out += bytes(raw)
                if ins.op in (PRINT, MESSAGE) and not text.rstrip(b"\0").endswith(b"_"):
                    out += PAUSE
            else:
                window = window or ins.op in (WINDOW, 0x1B)
                out += bytes(raw)
        before = ins.op
    end()
    return groups


def exe_strings(exe, original):
    """The original's Japanese strings as `exe` has them: a build keeps their addresses."""
    data, new, out = original.read_bytes(), exe.read_bytes(), []
    for at, stop in EXE_TEXT:
        while at < stop:
            end = data.index(b"\0", at)
            text = data[at:end]
            try:
                if len(text) > 1 and any(ord(c) > 0x7F for c in text.decode("cp932")):
                    out.append((f"exe:{(at + EXE_BASE) & 0xFFFFFF:06X}", new[at:new.index(b"\0", at) + 1]))
            except UnicodeDecodeError:
                pass
            at = end + 1
    return out


def names(tables):
    out = []
    for t, size in enumerate((34, 50, 32)):
        for i in range(len(tables[t]) // size):
            text = tables[t][i * size:i * size + 17].split(b"\0")[0]
            if text:
                out.append((f"sta{t}:{i:03d}", text + b"\0"))
    return out


def all_groups(build):
    tree, groups = disc.tree(1), []

    def file(path):
        new = ROOT / "work/build" / (build or "-") / path
        return new if new.is_file() else tree / (disc.EXE[1] if path == "EXE" else path)

    for i, (data, old) in enumerate(zip(entries(file("DATA/TALK.BPE")), entries(tree / "DATA/TALK.BPE"), strict=True)):
        if data:
            groups += script_groups(i + 1, data, old)
    for name, text in exe_strings(file("EXE"), tree / disc.EXE[1]) + names(entries(file("DATA/STATUS.BPE"))):
        out = op(WINDOW, 3)
        show = op(PRINT, text)
        groups.append((out + show + PAUSE + op(CLOSE), [(len(out) + len(show) - len(text), name, text)]))
    return groups


def blocks(groups):
    """Packs groups into scripts: [(code, {offset in the script buffer: id})]."""
    out, code, at = [], START, {}
    for raw, ids in groups:
        if at and (len(code) + len(raw) > CODE_MAX or len(at) + len(ids) > BLOCK_STRINGS):
            out.append((code, at))
            code, at = START, {}
        base = CODE_AT + len(code)
        at.update({base + o: name for o, name, _text in ids})
        code += fix_choices(raw, base)
    return out + [(code, at)] if at else out


def fix_choices(raw, base):
    raw, p = bytearray(raw), 0
    while p < len(raw):
        argc, size = raw[p + 1], struct.unpack_from("<H", raw, p + 2)[0]
        if raw[p] == CHOICE:
            for k in range(argc - 1):
                struct.pack_into("<H", raw, p + 4 + 2 * ((argc + 7) // 8) + 2 * k, base + p + size)
        p += size
    return bytes(raw)


def write_block(path, code, at):
    end = CODE_AT + len(code)
    tail = op(0x43, 60) + struct.pack("<BBHBBH", 0x02, 1, 8, 0, 0, end)
    names_ = ",".join(f'[{o}]="{name}"' for o, name in at.items())
    path.write_text(f'return {{ stop = {end}, code = "{(code + tail).hex()}", at = {{{names_}}} }}\n', encoding="ascii")


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("ids", nargs="*")
    ap.add_argument("--out", type=Path, default=ROOT / "work/qa/view")
    ap.add_argument("--jobs", type=int, default=6)
    ap.add_argument("--build", choices=("en", "marker", "qa"))
    args = ap.parse_args()
    cue = ROOT / f"build/backguiner_{args.build}_disc1.cue" if args.build else disc.cue(1)
    groups = [g for g in all_groups(args.build)
              if not args.ids or any(name.startswith(tuple(args.ids)) for _o, name, _t in g[1])]
    if not groups:
        sys.exit("no string has such an id")
    if args.out.exists():
        old = [p for p in args.out.iterdir() if not re.fullmatch(r"b\d\d|strings\.tsv", p.name)]
        if old:
            sys.exit(f"{args.out} holds something else ({old[0].name}): give another --out")
    args.out.mkdir(parents=True, exist_ok=True)
    todo = []
    for i, (code, at) in enumerate(blocks(groups)):
        todo.append(f"b{i:02d}")
        (args.out / todo[-1]).mkdir(exist_ok=True)
        write_block(args.out / todo[-1] / "block.lua", code, at)
    for p in args.out.glob("b??"):
        if p.name not in todo:
            shutil.rmtree(p)
    engine = b"".join((ROOT / "tools/debug" / f).read_bytes() for f in ("warp.lua", "view.lua"))
    image = cue.with_suffix(".bin").stat()
    engine += f"{cue} {image.st_size} {image.st_mtime_ns}".encode()

    def key(name):
        return hashlib.sha1(engine + (args.out / name / "block.lua").read_bytes()).hexdigest()

    def run(name):
        d = args.out / name
        shutil.rmtree(d / "run", ignore_errors=True)
        code = run_cmd([sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "emu.py"), str(cue), "--out", str(d / "run"),
                        "--frames", str(FRAMES), "--script", str(ROOT / "tools/debug/warp.lua"), "--var", "SCENE='view'",
                        "--var", f"VIEW='{(d / 'block.lua').resolve().as_posix()}'",
                        "--var", "BOXES=1"], d / "emu.txt", 240)
        log = d / "run/log.txt"
        return code or (0 if log.is_file() and "VIEW END" in log.read_text(encoding="utf-8", errors="replace") else 3)

    results = run_pool(todo, run, workers=args.jobs, key=key, marker=lambda n: args.out / n / "done")
    shots, blank = {}, []
    for name in todo:
        log = args.out / name / "run/log.txt"
        text = log.read_text(encoding="utf-8", errors="replace") if log.is_file() else ""
        for m in re.finditer(r"^V (v_(\S+?)_\d+\.png)(.*)$", text, re.M):
            with Image.open(log.parent / m[1]) as im:
                colours = {c: n for n, c in im.convert("RGB").getcolors(1 << 17)}
            if colours.get(FRAME_COLOUR, 0) < 20:
                blank.append(m[1])
                continue
            for sid in {m[2].replace("-", ":"), *m[3].split()}:
                shots.setdefault(sid, []).append(f"{name}/run/{m[1]}")
    rows, missing = [], []
    for _raw, ids in groups:
        for _o, sid, text in ids:
            rows.append(f"{sid}\t{' '.join(shots.get(sid, []))}\t{text.rstrip(bytes(1)).decode('cp932', 'backslashreplace')}")
            if sid not in shots:
                missing.append(sid)
    (args.out / "strings.tsv").write_text("id\tshots\ttext\n" + "\n".join(rows) + "\n", encoding="utf-8", newline="\n")
    bad = [n for n in todo if results.get(n) not in ("ok", "skipped")]
    print(f"{len(rows) - len(missing)} of {len(rows)} strings shot, {sum(map(len, shots.values()))} pages, {len(todo)} blocks"
          + (f"; failed runs: {' '.join(bad)}" if bad else ""))
    if missing:
        print("not shown: " + " ".join(missing[:40]) + (" ..." if len(missing) > 40 else ""))
    if blank:
        print("no window in: " + " ".join(blank[:20]) + (" ..." if len(blank) > 20 else ""))
    return 1 if missing or bad or blank else 0


if __name__ == "__main__":
    sys.exit(main())
