"""Extracts the game's text to script/*.tsv. Format and files: docs/script-format.md.

    python -X utf8 tools/extract.py            write script/; English already there is kept, by id
    python -X utf8 tools/extract.py --check    compare script/ with the disc, write nothing

A row whose Japanese would change while it has English, or that would vanish with English in it, stops the run.
"""
import re
import struct
import sys
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import bpe  # noqa: E402
import disc  # noqa: E402
import gametext  # noqa: E402
import tak  # noqa: E402

SCRIPT = ROOT / "script"
COLUMNS = ("id", "box", "speaker", "en", "jp")  # jp last: a file-edit tool drops the tab of an empty last column
EXE_BASE = 0x80010000 - 0x800  # address = file offset + this

# ---- the EXE: every byte of these address ranges is a string of script/exe.tsv, an entry of DATA or zero ----
RANGES = [(0x80010000, 0x80013C08), (0x8006A18C, 0x8006A3BC)]
TABLES = [  # (first address, end, what it is)
    (0x800100E4, 0x80010168, "jump table"), (0x800120F8, 0x800122C0, "jump tables of print"),
    (0x80012634, 0x80012668, "jump table"), (0x80013463, 0x80013470, "byte tables"),
    (0x8001342C, 0x80013444, "jump table"), (0x80013660, 0x80013674, "jump table"),
    (0x8006A18C, 0x8006A194, "variables"), (0x8006A1A8, 0x8006A1AC, "bytes"),
    (0x8006A1C4, 0x8006A1C8, "bytes"), (0x8006A1C8, 0x8006A1D0, "last stage of disc 1, variables"),
    (0x8006A238, 0x8006A248, "font masks"), (0x8006A248, 0x8006A254, "codes of the four marks 、。？！ (80025A34)"),
    (0x8006A25C, 0x8006A260, "coordinates"), (0x8006A264, 0x8006A27C, "variables"),
    (0x8006A294, 0x8006A2A4, "variables, pointers to ロード and セーブ"), (0x8006A2B3, 0x8006A2B8, "variables"),
    (0x8006A2C0, 0x8006A2CC, "variables, masks"), (0x8006A2D4, 0x8006A2F8, "variables, glyph codes, pointers"),
    (0x8006A2FC, 0x8006A35C, "pointers, coordinates, colours"), (0x8006A3AC, 0x8006A3B0, "bytes"),
]
SIGNATURES = {  # strings that code compares or uses as a name
    0x800100C4: "tag after the table of the WALL1 archives", 0x800101E8: "start of DISK.ID, compared",
    0x80012338: "save file name", 0x8006A27C: "compression tag", 0x8001232C: "save file name",
    0x8006A254: "makes the format of a number (script op 34, 80026374)",
    0x800120C8: "message to the developers' console", 0x800120DC: "message to the developers' console",
    0x80010174: "message to the developers' console", 0x800122D0: "message to the developers' console",
}
BOXES = [  # box each run of strings is drawn in, from its first address on; sizes and shots: docs/boxes.tsv
    (0x80010000, "map"), (0x800101D4, "disc"), (0x80010370, "weapon_note"), (0x8001039C, "chapter"),
    (0x80010420, "quote"), (0x8001187C, "shout"), (0x80011C04, "profile"), (0x800122DC, "card_title"),
    (0x80012348, "card"), (0x80012668, "save_prompt"), (0x80012684, "save_head"), (0x800126A0, "save_free"),
    (0x800126BC, "save_page"), (0x800126C8, "save_slot"), (0x80012730, "save_chapter"), (0x8001273C, "save_slot"),
    (0x80012774, "card"), (0x80012AF8, "title_head"), (0x80012B04, "title_menu"), (0x80012B40, "push_start"),
    (0x80012B58, "replay_page"), (0x80012B68, "replay_head"), (0x80012B9C, "replay_list"), (0x80013118, "stage_end"),
    (0x800131BC, "turn_over"), (0x800131D4, "unit_menu"), (0x800131F4, "system_help"), (0x80013330, "config_menu"),
    (0x80013364, "system_menu"), (0x800133A8, "ai_prompt"), (0x800133E8, "turn_prompt"), (0x80013490, "weapon_power"),
    (0x8001349C, "weapon_effect"), (0x800134B4, "weapon_power"), (0x800134C0, "weapon_range"), (0x800134CC, "weapon_kind"),
    (0x80013524, "pilot_stats"), (0x80013594, "pilot_record"), (0x800135AC, "level"), (0x800135BC, "gauge_hp"),
    (0x800135C8, "gauge"), (0x800135E8, "status_head"), (0x80013600, "unit_stats"), (0x80013634, "unit_name"),
    (0x80013640, "level_line"), (0x80013650, "list_page"), (0x80013660, "unit_help"), (0x800136D0, "unit_cost"),
    (0x800136DC, "unit_help"), (0x800137B8, "action_menu"),
    (0x800137E4, "equip_head"), (0x800137FC, "equip_note"), (0x80013828, "equip_prompt"), (0x80013844, "equip_choice"),
    (0x80013854, "equip_prompt"), (0x80013870, "equip_choice"), (0x80013880, "exp_gain"), (0x80013898, "battle_pop"),
    (0x800138CC, "battle_gauge"), (0x80013928, "battle_text"), (0x80013984, "chant"), (0x80013B54, "forecast_one"),
    (0x80013B94, "forecast_all"), (0x80013BC0, "forecast_sum"), (0x8006A1A4, "disc"), (0x8006A1D0, "shout"),
    (0x8006A254, "save_head"), (0x8006A35C, "weapon_range"), (0x8006A374, "weapon_cost"), (0x8006A380, "weapon_count"),
    (0x8006A3A0, "action_menu"), (0x8006A3B4, "attack_line"),
]
# Who says it: tables of string pointers, indexed by bytes of the pilot records (docs/re/text.md)
QUOTES, SHOUTS, PROFILES, CHANTS = 0x80065684, 0x80065BA4, 0x80065E80, 0x80066DCC
QUOTE_SETS, SHOUT_SETS, PROFILE_COUNT, CHANT_WEAPONS = 27, 23, 19, range(13, 27)
HERO_SETS = {1: 1, 3: 2, 5: 3, 6: 4}  # quote sets of transformed heroes: pilot
QUOTE_KINDS = ("light damage", "more damage", "heavy damage", "can't move", "withdraws", "special attack")
CHANT_PILOTS = ((11, 14, 1), (15, 18, 2), (19, 22, 3), (23, 26, 4))  # weapons, pilot

RECORDS = ((34, "unit"), (50, "pilot"), (32, "weapon"))  # STATUS.BPE: record size; the name is the first 17 bytes
NAME = 17
DEV_MENUS = (120, 121)  # TALK numbers of the developers' menus: listed in keep_jp.txt


@dataclass
class Row:
    id: str
    box: str
    speaker: str
    jp: str


def exe_bytes() -> bytes:
    return (disc.tree(1) / disc.EXE[1]).read_bytes()


def archive(name: str) -> list[bytes]:
    data = (disc.tree(1) / "DATA" / name).read_bytes()
    raw = [data[o:o + s] for o, s in bpe.entries(data)]
    return [bpe.decompress(r) if bpe.is_block(r) else r for r in raw]


# ---- TALK.BPE ----
# Lines whose name plate the original forgot to change: the portrait and the words are this speaker's, the plate still has
# the one before (docs/decisions.md D28). insert.talk() adds the missing op 59.
MISSED_NAMES = {(54, 0x14C3): "草加 雫"}


def talk_rows(number: int, data: bytes) -> tuple[list[Row], list[str]]:
    """Rows of one script (the game's number: file index + 1) and the speakers it names, in order."""
    rows, speakers = [], []
    speaker, window, before = "", "", 0
    for ins in tak.parse(data)[2]:
        if ins.op in (0x00, 0x52):
            speaker = window = ""
        elif ins.op == 0x1A:
            speaker, window = "", f"win{ins.args[0][1]}"
        elif ins.op == 0x1B:
            speaker, window = "", "free"
        elif ins.op == 0x59:
            speaker = gametext.decode(ins.args[-1][1][:-1])
            speakers.append(speaker)
        elif ins.op in tak.TEXT_OPS:
            speaker = MISSED_NAMES.get((number, ins.off), speaker)
            if ins.op == 0x1F:
                box = "unit_choice" if before == 0x1B else "choice"
            elif before == 0x05:  # calls an entry that opens the window and prints the building ("place")
                box = "caption"
            elif window == "win6" and 101 <= number <= 109:
                box = "place"
            elif speaker or ins.op == 0x58:
                box = "talk"
            else:
                box = window or "print"
            rows.append(Row(f"{number:03d}:{ins.off:04x}", box, speaker, gametext.decode(ins.args[-1][1][:-1])))
        before = ins.op
    return rows, speakers


# ---- the EXE ----
def string_at(exe: bytes, address: int) -> bytes:
    at = address - EXE_BASE
    return exe[at:exe.index(b"\0", at)]


def is_text(jp: str) -> bool:
    """Japanese or Latin letters outside codes and printf fields."""
    return bool(re.search(r"[^\W\d_]", re.sub(r"%[-\d.]*[a-z]", "", gametext.plain(jp))))


def exe_strings(exe: bytes) -> tuple[list[tuple[int, bytes]], list[tuple[int, int, str]]]:
    """([(address, bytes)] of the text, [(address, end, why)] of everything in RANGES that isn't)."""
    texts, data = [], [(a, b, why) for a, b, why in TABLES]
    skip = {a: b for a, b, _why in TABLES}
    for start, stop in RANGES:
        at = start
        while at < stop:
            if at in skip:
                at = skip[at]
            elif exe[at - EXE_BASE] == 0:
                at += 1
            else:
                raw = string_at(exe, at)
                end = at + len(raw)
                if at in SIGNATURES:
                    data.append((at, end, SIGNATURES[at]))
                elif raw.isascii() and b"\\" in raw or raw in (b";1", b"DISK.ID"):  # 5C also ends 申, 能, 予, ソ
                    data.append((at, end, "file name"))
                elif not is_text(gametext.decode(raw)):
                    data.append((at, end, "format or code without words"))
                else:
                    texts.append((at, raw))
                at = end
    return texts, sorted(data)


def exe_speakers(exe: bytes, pilots: list[str], weapons: list[str], records: bytes) -> dict[int, str]:
    """{string address: "pilot (occasion)"} from the pointer tables; a line several pilots share lists them all."""
    found: dict[int, list[str]] = {}

    def add(pointer, text):
        target = struct.unpack_from("<I", exe, pointer - EXE_BASE)[0]
        if RANGES[0][0] <= target < RANGES[0][1] or RANGES[1][0] <= target < RANGES[1][1]:
            if text not in found.setdefault(target, []):
                found[target].append(text)

    size = RECORDS[1][0]
    users = {0x29: {}, 0x2A: {}}  # byte of the record -> value -> first pilot that has it
    for n, name in enumerate(pilots):
        for byte, known in users.items():
            if name:
                known.setdefault(records[n * size + byte], name)
    for n in range(QUOTE_SETS):  # value v uses set v - 1, and set v once transformed
        if n in HERO_SETS:
            who = pilots[HERO_SETS[n]] + ", transformed"
        else:
            who = users[0x29].get(n + 1, "soldier")
        for k, kind in enumerate(QUOTE_KINDS):
            add(QUOTES + 48 * n + 8 * k + 4, f"{who}: {kind}")
    for n in range(SHOUT_SETS):
        for k in range(8):
            who = users[0x2A].get(n, f"set {n}")
            add(SHOUTS + 32 * n + 4 * k, f"{who}: attack" if k < 4 else f"{who}, transformed: attack")
    for n in range(PROFILE_COUNT):
        add(PROFILES + 4 * n, f"about {users[0x2A].get(n, f'pilot {n}')}")
    for n in CHANT_WEAPONS:
        pilot = next(p for a, b, p in CHANT_PILOTS if a <= n <= b)
        add(CHANTS + 8 * n, f"{pilots[pilot]}, transformed: {weapons[n]}")
    return {a: " / ".join(t) for a, t in found.items()}


def box_of(address: int) -> str:
    return next(box for start, box in reversed(BOXES) if start <= address)


# ---- STATUS.BPE ----
def names(tables: list[bytes]) -> list[tuple[str, str, bytes]]:
    """(id, kind, 17-byte field) of every record with a name."""
    out = []
    for t, (size, kind) in enumerate(RECORDS):
        for n in range(len(tables[t]) // size):
            field = tables[t][n * size:n * size + NAME]
            if field.strip(b"\0"):
                out.append((f"sta{t}:{n:03d}", kind, field))
    return out


def extract() -> dict[str, list[Row]]:
    """{path below script/: rows} for the whole game."""
    files, speakers = {}, {}
    for index, data in enumerate(archive("TALK.BPE")):
        if data:
            rows, said = talk_rows(index + 1, data)
            if rows:
                files[f"talk/{index + 1:03d}.tsv"] = rows
            for name in said:
                speakers.setdefault(name, len(speakers))
    files["speakers.tsv"] = [Row(f"spk:{n:02d}", "speaker", "", name) for name, n in speakers.items()]
    tables = archive("STATUS.BPE")
    found = [(i, kind, gametext.decode(field.rstrip(b"\0"))) for i, kind, field in names(tables)]
    files["status.tsv"] = [Row(i, kind, "", jp) for i, kind, jp in found]
    label = {i: jp for i, _kind, jp in found}
    pilots = [label.get(f"sta1:{n:03d}", "") for n in range(len(tables[1]) // RECORDS[1][0])]
    weapons = [label.get(f"sta2:{n:03d}", "") for n in range(len(tables[2]) // RECORDS[2][0])]
    exe = exe_bytes()
    who = exe_speakers(exe, pilots, weapons, tables[1])
    files["exe.tsv"] = [Row(f"exe:{a & 0xFFFFFF:06X}", box_of(a), who.get(a, ""), gametext.decode(raw))
                        for a, raw in exe_strings(exe)[0]]
    return files


# ---- script/ ----
def read(path: Path) -> list[dict[str, str]]:
    lines = path.read_text(encoding="utf-8").split("\n")
    if tuple(lines[0].split("\t")) != COLUMNS or lines[-1]:
        raise ValueError(f"{path}: expected the columns {COLUMNS} and a newline at the end")
    rows = []
    for n, line in enumerate(lines[1:-1], 2):
        cells = line.split("\t")
        if len(cells) != len(COLUMNS):
            raise ValueError(f"{path}:{n}: {len(cells)} columns, not {len(COLUMNS)}")
        rows.append(dict(zip(COLUMNS, cells)))
    return rows


def load() -> dict[str, dict[str, str]]:
    """{id: row} of all of script/."""
    rows = {}
    for path in sorted(SCRIPT.rglob("*.tsv")):
        for row in read(path):
            if row["id"] in rows:
                raise ValueError(f"{path}: {row['id']} is in script/ twice")
            rows[row["id"]] = row
    return rows


def render(rows: list[Row], english: dict[str, str]) -> str:
    lines = ["\t".join(COLUMNS)] + ["\t".join((r.id, r.box, r.speaker, english.get(r.id, ""), r.jp)) for r in rows]
    return "\n".join(lines) + "\n"


def keep_file(files: dict[str, list[Row]]) -> str:
    lines = ["# Lines that stay Japanese: id, reason. tools/batches.py reads it."]
    for number in DEV_MENUS:
        lines += [f"{r.id} developers' menu, never shown to players" for r in files[f"talk/{number:03d}.tsv"]]
    return "\n".join(lines) + "\n"


def main() -> int:
    if sys.argv[1:] not in ([], ["--check"]):
        print(__doc__)
        return 2
    files = extract()
    old = load() if SCRIPT.is_dir() else {}
    new = {r.id: r.jp for rows in files.values() for r in rows}
    english = {i: row["en"] for i, row in old.items() if row["en"]}
    if lost := [i for i in english if new.get(i) != old[i]["jp"]]:
        print(f"these rows have English, but their Japanese changed or is gone: {' '.join(lost[:20])}")
        return 1
    want = {SCRIPT / name: render(rows, english) for name, rows in files.items()}
    want[SCRIPT / "keep_jp.txt"] = keep_file(files)
    ours = SCRIPT / "glossary_ok.txt"  # written by hand (tools/batches.py)
    have = {p for p in SCRIPT.rglob("*") if p.is_file() and p != ours} if SCRIPT.is_dir() else set()
    stale = sorted(have - set(want))
    differ = [p for p, text in want.items() if p not in have or p.read_text(encoding="utf-8") != text]
    if sys.argv[1:] == ["--check"]:
        for p in differ + stale:
            print(f"differs from the disc: {p.relative_to(ROOT).as_posix()}")
        return 1 if differ or stale else 0
    for p in differ:
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(want[p], encoding="utf-8", newline="\n")
    chars = sum(len(gametext.plain(r.jp)) for rows in files.values() for r in rows)
    print(f"{len(new)} rows, {chars} characters, {len(files)} files; {len(differ)} written"
          + (f"; not from the disc: {', '.join(p.name for p in stale)}" if stale else ""))
    return 0


if __name__ == "__main__":
    sys.exit(main())
