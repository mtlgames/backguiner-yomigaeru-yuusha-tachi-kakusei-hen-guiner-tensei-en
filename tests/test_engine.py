"""The English text engine: the built executable's own text routines run in an emulated CPU and draw into a fake VRAM."""
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))

import disc  # noqa: E402
import engine  # noqa: E402
import extract  # noqa: E402
import fit  # noqa: E402
import font  # noqa: E402
import gametext  # noqa: E402
import insert  # noqa: E402

try:
    import unicorn
    from unicorn import mips_const as reg
except ImportError:
    unicorn = None

HAVE = disc.cue(1) and disc.cue(2)
PRINT, PRINTF, MESSAGE, SPRINTF = 0x80025E84, 0x80026778, 0x800267D0, 0x800208A4
FILL, LOAD_IMAGE, STORE_IMAGE, DRAW_SYNC, WAIT_KEY = 0x800248B4, 0x8004BB60, 0x8004BBC0, 0x8004B8B4, 0x8002C8E0
MENU_COPY = 0x80027874  # menu()'s call of strcpy
CURRENT, SURFACE, WINDOW = 0x8006A184, 0x80180000, 0x80180100
TEXT, OUT, STACK, STOP = 0x80181000, 0x80182000, 0x801F7000, 0x80183000
INK, SHADOW, PAPER, EMPTY = 15, 1, 2, 7


class Machine:
    """The executable in RAM; the GPU library's calls are answered here. vram[y][x] = colour of a pixel of the surface."""

    def __init__(self, exe: bytes):
        self.uc = unicorn.Uc(unicorn.UC_ARCH_MIPS, unicorn.UC_MODE_MIPS32 | unicorn.UC_MODE_LITTLE_ENDIAN)
        self.uc.ctl_set_tcg_buffer_size(16 << 20)  # its default is so large that a few machines beside emulators use up the memory
        self.uc.mem_map(0, 0x200000)
        self.write(0x80010000, exe[0x800:])
        self.vram = [[EMPTY] * 320 for _ in range(240)]
        self.waits = []  # frames of each wait
        for address, call in ((FILL, self.fill), (LOAD_IMAGE, self.load), (STORE_IMAGE, self.store), (DRAW_SYNC, None),
                              (WAIT_KEY, self.wait)):
            self.write(address, struct.pack("<2I", 0x03E00008, 0x00001021))  # jr $ra; $v0 = 0
            if call:
                self.uc.hook_add(unicorn.UC_HOOK_CODE, lambda uc, at, size, data, c=call: c(), None, address, address)
        self.write(SURFACE, struct.pack("<I6h", 0, 0, 0, 320, 240, PAPER, 0))
        self.write(CURRENT, struct.pack("<I", WINDOW))

    def write(self, address, data):
        self.uc.mem_write(address & 0x1FFFFF, bytes(data))

    def read(self, address, size):
        return bytes(self.uc.mem_read(address & 0x1FFFFF, size))

    def argument(self, n):
        if n < 4:
            return self.uc.reg_read(reg.UC_MIPS_REG_A0 + n)
        return struct.unpack("<I", self.read(self.uc.reg_read(reg.UC_MIPS_REG_SP) + 4 * n, 4))[0]

    def fill(self):
        x, y, w, h, colour = [self.argument(n) & 0xFFFF for n in range(1, 6)]
        for row in self.vram[y:y + h]:
            row[x:x + w] = [colour & 15] * len(row[x:x + w])

    def rectangle(self):
        x, y, w, h = struct.unpack("<4h", self.read(self.argument(0), 8))
        return x * 4, y, w * 4, h

    def store(self):
        x, y, w, h = self.rectangle()
        pixels = [p for row in self.vram[y:y + h] for p in row[x:x + w]]
        self.write(self.argument(1), bytes(a | b << 4 for a, b in zip(pixels[::2], pixels[1::2])))

    def load(self):
        x, y, w, h = self.rectangle()
        data = self.read(self.argument(1), w * h // 2)
        pixels = [p for b in data for p in (b & 15, b >> 4)]
        for n in range(h):
            self.vram[y + n][x:x + w] = pixels[n * w:n * w + w]

    def wait(self):
        self.waits.append(self.argument(1))

    def window(self, x=16, y=16, w=280, h=64, cell=12, delay=0):
        self.write(WINDOW, struct.pack("<I6h2i", SURFACE, x, y, w, h, 0, 0, 0, 0)[:0x10])
        self.write(WINDOW + 0x10, struct.pack("<3h4BH", INK, SHADOW, -1, cell, 16, 14, 0, delay)[:12])
        self.write(WINDOW + 0x1A, bytes([delay, 0, 0, 0]))

    def pen(self):
        return struct.unpack("<2h", self.read(WINDOW + 0xC, 4))

    def flags(self):
        return struct.unpack("<H", self.read(WINDOW + 0x1C, 2))[0]

    def call(self, address, *args):
        """Runs a function; more than four arguments go on the stack, strings are put into RAM."""
        at, values = TEXT, []
        for a in args:
            if isinstance(a, bytes):
                self.write(at, a + b"\0")
                values.append(at)
                at += len(a) + 1
            else:
                values.append(a)
        for n, v in enumerate(values):
            if n < 4:
                self.uc.reg_write(reg.UC_MIPS_REG_A0 + n, v)
            else:
                self.write(STACK + 4 * n, struct.pack("<I", v))
        saved = {r: 0x1111 * (n + 1) for n, r in enumerate(range(reg.UC_MIPS_REG_S0, reg.UC_MIPS_REG_S0 + 8))}
        for r, v in saved.items():
            self.uc.reg_write(r, v)
        self.uc.reg_write(reg.UC_MIPS_REG_SP, STACK)
        self.uc.reg_write(reg.UC_MIPS_REG_GP, 0x80064240)
        self.uc.reg_write(reg.UC_MIPS_REG_RA, STOP)
        self.uc.emu_start(address, STOP, count=20_000_000)
        assert self.uc.reg_read(reg.UC_MIPS_REG_PC) & 0x1FFFFF == STOP & 0x1FFFFF, "the routine did not return"
        assert self.uc.reg_read(reg.UC_MIPS_REG_SP) == STACK, "stack pointer changed"
        for r, v in saved.items():
            assert self.uc.reg_read(r) == v, "a saved register changed"


def expected(text, x, y, bold=False, vram=None):
    """The picture of one line: letters with a shadow one pixel right and down, on the paper colour."""
    vram = vram or [[EMPTY] * 320 for _ in range(240)]
    glyphs = font.glyphs()
    for char in text:
        advance, rows = glyphs[char]
        advance += bold
        rows = [r | r >> 1 for r in rows] if bold else rows
        for n in range(12):
            for i in range(advance):
                on, above = rows[n] >> 15 - i & 1, n and i and rows[n - 1] >> 16 - i & 1
                vram[y + 2 + n][x + i] = INK if on else SHADOW if above else PAPER
        x += advance
    return vram


@unittest.skipUnless(HAVE and unicorn, "needs the dumps in rom/ and the unicorn package")
class EngineTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.strings = engine.Strings()
        cls.hello = cls.strings.add(gametext.encode("Hello"))
        cls.caps = cls.strings.add(gametext.encode("HP"))
        cls.score = cls.strings.add(gametext.encode("Unit %s: %d%%"))
        cls.exe = engine.build(extract.exe_bytes(), {0x80012B04: gametext.encode("Event replay[n]Music")}, cls.strings)

    def setUp(self):
        self.m = Machine(self.exe)
        self.m.window()

    def print(self, text):
        self.m.call(PRINT, WINDOW, gametext.encode(text))

    def width(self, text):
        return sum(font.widths()[c] for c in text)

    def test_letters_at_every_x(self):
        for x in range(16, 24):
            m = Machine(self.exe)
            m.window(x=x)
            m.call(PRINT, WINDOW, gametext.encode("Wait, it's 100% me_&[lb]x[rb]"))
            text = "Wait, it's 100% me_&[x]"
            self.assertEqual(m.vram, expected(text, x, 16), x)
            self.assertEqual(m.pen(), (self.width(text), 0))

    def test_every_character(self):
        text = "".join(map(chr, range(0x20, 0x7F)))
        for part in (text[:32], text[32:64], text[64:]):
            m = Machine(self.exe)
            m.window()
            m.call(PRINT, WINDOW, gametext.encode("[vwf]" + part.replace("[", "[lb]").replace("]", "[rb]")
                                                  .replace("[lb[rb]", "[lb]")))
            self.assertEqual(m.vram, expected(part, 16, 16), part)

    def test_bold(self):
        self.print("[f1000]Bold[/f1000]")
        self.assertEqual(self.m.vram, expected("Bold", 16, 16, bold=True))

    def test_capitals_only_need_the_code(self):
        self.print("HP 12")
        self.assertEqual(self.m.pen(), (4 * 8 + 6, 0))  # the game's 8 px cells and 6 px space
        self.m.window()
        self.m.call(PRINT, WINDOW, gametext.encode(gametext.english("HP 12")))
        self.assertEqual(self.m.pen(), (self.width("HP 12"), 0))

    def test_font_switches(self):
        self.print("abc[mono]12[vwf]abc")
        even = self.width("abc") + 1 & ~1
        self.assertEqual(self.m.pen(), (even + 16 + self.width("abc"), 0))
        self.print("[x:100]")
        self.assertEqual(self.m.pen()[0], 100)
        self.print("i漢")  # the game draws its own characters at even x only
        self.assertEqual(self.m.pen()[0], 102 + 12)
        self.m.call(PRINT, WINDOW, b"LV")
        self.assertFalse(self.m.flags() & 0x100)

    def test_inserted_strings(self):
        self.m.call(PRINT, WINDOW, self.hello)
        self.assertEqual(self.m.pen()[0], self.width("Hello"))
        self.m.window()
        self.m.call(PRINT, WINDOW, self.hello + b"[" + self.caps + b"]12")  # the outer string goes on in its own font
        self.assertEqual(self.m.pen()[0], (self.width("Hello") + 1 & ~1) + 4 * 8)
        self.m.window()
        self.m.call(PRINT, WINDOW, b"ab" + self.caps + b"c")
        self.assertEqual(self.m.pen()[0], self.width("abHPc"))

    def test_lines(self):
        self.print("One[n]two")
        self.assertEqual(self.m.pen(), (self.width("two"), 16))
        self.m.window(w=self.width("abc"))
        self.print("abcd")  # the window's edge breaks a line, wherever it is
        self.assertEqual(self.m.pen(), (self.width("d"), 16))

    def test_printf_and_sprintf(self):
        name = b"Jell"
        self.m.call(PRINTF, self.score, name, 75)
        self.assertEqual(self.m.vram, expected("Unit Jell: 75%", 16, 16))
        self.m.call(SPRINTF, OUT, self.score, name, 75)
        self.assertEqual(self.m.read(OUT, 15), b"Unit Jell: 75%\0")
        self.m.window(w=320 - 16, h=200)
        self.m.call(PRINTF, b"%s" + b"abcdefghij" * 45, name)  # over the original's buffer of 0x100 bytes
        self.assertGreater(self.m.pen()[1], 100)

    def test_numbers_of_scripts(self):
        self.m.call(0x8002635C, 7, 2)  # op 34: value, digits
        self.assertEqual(self.m.vram, expected(" 7", 16, 16))

    def test_width_gate_measures_like_the_engine(self):
        samples = ["The quick brown fox, 12:30.", "HP 100/250", "LV 12", "[mono]LV 12", "[mono]EXP  5 a", "A[half] B C[/half] d e",
                   "[c:D]Range[c:F]  3[x:104]Aim", "one[mono]ab c[vwf]two", "[lb]x[rb]", "[half]HP 5[/half][wide]7[/wide]", "Two[n]lines"]
        for cell in (12, 8):
            for text in samples:
                with self.subTest(text=text, cell=cell):
                    self.setUp()
                    self.m.window(cell=cell)
                    self.print(gametext.english(text))
                    self.assertEqual(fit.layout(text, cell)[0][-1], self.m.pen()[0])

    def test_menu_copy_expands(self):
        word = struct.unpack("<I", self.m.read(MENU_COPY, 4))[0]
        self.assertEqual(word >> 26, 3)
        copy = 0x80000000 | (word & 0x3FFFFFF) << 2
        self.m.call(copy, OUT, b"A" + self.hello + b"@" + gametext.encode("[x:9]b") + self.caps)
        want = b"AHello@" + gametext.encode("[x:9]b") + b"HP\0"
        self.assertEqual(self.m.read(OUT, len(want)), want)

    def test_message(self):
        self.m.call(MESSAGE, 10,gametext.encode("Say \"hi\"[c:A], now[x:200]ok"))
        self.assertEqual(self.m.pen(), (200 + self.width("ok"), 0))
        self.assertEqual(self.m.waits, [4] * len('Say "hi", nowok'))  # 3/8 of 10 frames for each letter
        self.m.window()
        self.m.call(MESSAGE, 0, gametext.encode("Hello [str:0][n]漢"))
        self.assertEqual(self.m.pen(), (12, 16))

    def test_exe_strings_stay_in_place(self):
        self.m.call(PRINT, WINDOW, 0x80012B04)
        self.assertEqual(self.m.pen(), (self.width("Music"), 16))
        same = extract.exe_bytes()
        at = 0x12B04 - 0x10000 + 0x800
        end = same.index(b"\0", at)
        self.assertEqual(self.exe[at:end], self.exe[at:at + 3].ljust(end - at, b"\0"))

    def test_header_and_payload(self):
        exe, old = self.exe, extract.exe_bytes()
        size = struct.unpack_from("<I", exe, 0x1C)[0]
        self.assertEqual((size % 0x800, size + 0x800), (0, len(exe)))
        self.assertLessEqual(0x80010000 + size, engine.LIMIT)
        self.assertFalse(any(exe[len(old):engine.CODE - engine.FILE_BASE]))  # the BSS

    def test_no_load_delay_hazard(self):
        """The console reads the old value of a register in the instruction after its load; the emulated CPU doesn't."""
        start, stop = engine.CODE - engine.FILE_BASE, engine.FONT - engine.FILE_BASE
        words = struct.unpack(f"<{(stop - start) // 4}I", self.exe[start:stop])
        self.assertGreater(sum(map(bool, words)), 400)
        for n, (a, b) in enumerate(zip(words, words[1:])):
            if a >> 29 != 4:  # lb lh lwl lw lbu lhu lwr
                continue
            loaded, op, rs, rt = a >> 16 & 31, b >> 26, b >> 21 & 31, b >> 16 & 31
            reads = {rs} if op not in (2, 3, 15) else set()
            reads |= {rt} if op in (0, 4, 5) or op >> 3 == 5 else set()
            self.assertFalse(loaded and loaded in reads, f"{engine.CODE + 4 * n:08X}: {a:08X} {b:08X}")


class EnglishTest(unittest.TestCase):
    def test_lines_without_lowercase_get_the_code(self):
        for text, want in (("Yes[n]NO", "Yes[n][vwf]NO"), ("HP %4d", "[vwf]HP %4d"), ("[mono]HP[n]LV", "[mono]HP[n]LV"),
                           ("[mono]HP[vwf][n]LV", "[mono]HP[vwf][n][vwf]LV"), ("[c:%c]Go[n]", "[c:%c]Go[n]"), ("", "")):
            self.assertEqual(gametext.english(text), want)

    def test_engine_codes(self):
        for text, raw in (("[vwf]A[mono]", b"\x01A\x02"), ("[x:0][x:1023]", b"\x03\x60\x60\x03\x7f\x7f"),
                          ("[str:33]", b"\x04\x61\x61")):
            self.assertEqual((gametext.encode(text), gametext.decode(raw)), (raw, text))
        for bad in ("[x:1024]", "[x:]", "[str:-1]"):
            with self.assertRaises(ValueError):
                gametext.encode(bad)

    def test_width_gate_finds_problems(self):
        box = {"width": 60, "lines": 2, "mono": False}
        for name, text, wrong in (("exe:0131D4", "Move[n]Status", 0), ("exe:0131D4", "A line that is too wide", 1),
                                  ("exe:0131D4", "a[n]b[n]c", 1), ("exe:0131D4", "a[n]b[wait][clear]c[n]d", 0),
                                  ("exe:0131D4", "a" * 90, 2), ("exe:0131D4", "Retreats[x:40]1", 1), ("exe:0131D4", "[f1000]HP %4d", 0)):
            with self.subTest(text=text):
                self.assertEqual(len(fit.problems(name, text, box)), wrong)
        self.assertTrue(fit.problems("exe:0135AC", "Lv %2d", box | {"mono": True}))
        self.assertFalse(fit.problems("exe:0135AC", "[mono]LV %2d", box | {"mono": True}))

    def test_save_title(self):
        raw = insert.encode("Guiner - Data %s", insert.TITLE_BOX)
        self.assertEqual(raw.decode("cp932"), "Ｇｕｉｎｅｒ　\uff0d　Ｄａｔａ　%s")
        with self.assertRaises(ValueError):
            insert.encode("x" * 33, insert.TITLE_BOX)


if __name__ == "__main__":
    unittest.main()
