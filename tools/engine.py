"""Builds the English executable: the text engine (tools/asm/engine.asm, movies.asm), its font and the strings of the EXE.

The payload lies between the game's BSS and its heap, so the EXE file grows to reach it (docs/re/engine.md):
CODE, FONT (tools/font.py), PTRS (u32 addresses of up to 1024 strings), the strings, then the movies' data
(tools/moviedata.py). Behind the file, up to the heap, are the MOVBUF_SIZE bytes movies.asm draws in. A string of the
original EXE stays where it is and becomes the 3-byte code [str:N]: no reference to it has to change.
"""
import struct
import subprocess
import tempfile
from pathlib import Path

import font
import gametext
import moviedata

ROOT = Path(__file__).resolve().parents[1]
FILE_BASE = 0x80010000 - 0x800  # address of file offset 0
BSS_END = 0x80093AB8
CODE = 0x80093AC0
FONT = CODE + 0x1800
PTRS = FONT + 0xA00
MAX_STRINGS = 1024
STRINGS = PTRS + 4 * MAX_STRINGS
MOVBUF_SIZE = 0x2800
LIMIT = 0x800B0000  # the heap must keep the game's one block of 0x140000 bytes below the stack at 801F8000
SCRIPT_BUFFER = 0x7C00  # bytes for a script of TALK.BPE, packed or not (0x5000 in the original)


class Strings:
    """The engine's string table: add() returns the [str:N] code of a string, one entry for equal ones."""

    def __init__(self):
        self.items: list[bytes] = []
        self.index: dict[bytes, int] = {}

    def add(self, raw: bytes) -> bytes:
        if 0 in raw or 4 in raw:  # 4: the menu's copy routine follows one level only
            raise ValueError(f"zero or nested string in {raw!r}")
        if raw not in self.index:
            self.index[raw] = len(self.items)
            self.items.append(raw)
        return gametext.number_code("str", self.index[raw])

    def layout(self) -> tuple[bytes, bytes]:
        """(pointer table, strings)"""
        if len(self.items) > MAX_STRINGS:
            raise ValueError(f"{len(self.items)} strings, the table holds {MAX_STRINGS}")
        table, body = bytearray(), bytearray()
        for raw in self.items:
            table += struct.pack("<I", STRINGS + len(body))
            body += raw + b"\0"
        return bytes(table), bytes(body)


def armips() -> Path:
    found = next((p for p in (ROOT / "tools/armips").glob("armips*") if p.is_file()), None)
    if found is None:
        raise FileNotFoundError("tools/armips is missing (see AGENTS.md)")
    return found


def assemble(exe: bytes, end: int, movies: int, listing: Path | None = None) -> bytes:
    """The EXE with the code and hooks in it. `end`: start of the heap, `movies`: address of the movies' data."""
    symbols = {"CODE": CODE, "FONT": FONT, "PTRS": PTRS, "PAYLOAD_END": end, "SCRIPT_BUFFER": SCRIPT_BUFFER, "MOVIES": movies,
               "MOVBUF": end - MOVBUF_SIZE, "MOVBUF_SIZE": MOVBUF_SIZE, "MOVIE_COUNT": moviedata.COUNT}
    (ROOT / "work").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(prefix="asm_", dir=ROOT / "work") as tmp:
        target = Path(tmp) / "exe.bin"
        target.write_bytes(exe)
        args = [str(armips()), str(ROOT / "tools/asm/engine.asm"), "-erroronwarning", "-strequ", "EXE_FILE",
                target.as_posix(), "-strequ", "MOVIES_ASM", (ROOT / "tools/asm/movies.asm").as_posix()]
        for name, value in symbols.items():
            args += ["-equ", name, f"0x{value:X}"]
        if listing:
            args += ["-sym2", str(listing)]
        r = subprocess.run(args, cwd=tmp, capture_output=True, text=True, errors="replace")
        if r.returncode:
            raise RuntimeError(f"armips failed:\n{r.stdout}{r.stderr}")
        return target.read_bytes()


def build(exe: bytes, texts: dict[int, bytes], strings: Strings, listing: Path | None = None) -> bytes:
    """The executable with the engine in it and the strings at the addresses of `texts` replaced (bytes, no zero)."""
    out = bytearray(exe)
    for address, raw in texts.items():
        at = address - FILE_BASE
        if exe.index(b"\0", at) - at < 3:
            raise ValueError(f"{address:08X}: the original string is shorter than the code that replaces it")
        code = strings.add(raw)
        out[at:exe.index(b"\0", at)] = code.ljust(exe.index(b"\0", at) - at, b"\0")
    table, body = strings.layout()
    movies = -(-(STRINGS + len(body)) // 4) * 4
    films = moviedata.layout(movies)
    size = -(-(movies + len(films) - FILE_BASE) // 0x800) * 0x800
    end = FILE_BASE + size + MOVBUF_SIZE
    if end > LIMIT:
        raise ValueError(f"payload ends at {end:08X}, over the limit {LIMIT:08X}")
    out += bytes(size - len(out))
    for address, data in ((FONT, font.table()), (PTRS, table), (STRINGS, body), (movies, films)):
        out[address - FILE_BASE:address - FILE_BASE + len(data)] = data
    struct.pack_into("<I", out, 0x1C, size - 0x800)  # header: bytes to load
    return assemble(bytes(out), end, movies, listing)
