"""Subtitles, cards and credits in the movies: the built executable's own code, in an emulated CPU, draws what the tables say."""
import struct
import sys
import unittest
from pathlib import Path

from PIL import Image, ImageChops

ROOT = Path(__file__).resolve().parents[1]
sys.path += [str(ROOT / "tools"), str(ROOT / "tools/debug"), str(ROOT / "tests")]

import disc  # noqa: E402
import engine  # noqa: E402
import extract  # noqa: E402
import font  # noqa: E402
import moviedata  # noqa: E402
import movshow  # noqa: E402
import movtext  # noqa: E402

try:
    import unicorn
except ImportError:
    unicorn = None

HAVE = disc.cue(1) and disc.cue(2)
W, H = 320, 240


def backdrop() -> Image.Image:
    """A picture whose every column and row differs."""
    return Image.merge("RGB", [Image.linear_gradient("L").rotate(turn).resize((W, H)) for turn in (0, 90, 180)])


def apart(a: Image.Image, b: Image.Image) -> int:
    return max(high for _low, high in ImageChops.difference(a, b).getextrema())


def scroll(movie: str, number: int) -> tuple[int, int] | None:
    """(strip row at the screen's row 124, strength in percent), straight lines between the points of scroll.tsv."""
    at = [(int(r["frame"]), int(r["row"]), int(r["strength"])) for r in movtext.table("scroll.tsv") if r["movie"] == movie]
    if number < at[0][0]:
        return None
    n = max(i for i, p in enumerate(at) if p[0] <= number)
    if n == len(at) - 1:
        return at[n][1], at[n][2]
    (a, row, percent), (b, end, _p) = at[n], at[n + 1]
    return int(row + (end - row) * (number - a) / (b - a) + 1e-9), percent


@unittest.skipUnless(HAVE and unicorn, "needs the dumps in rom/ and the unicorn package")
class MovieTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.exe = engine.build(extract.exe_bytes(), {}, engine.Strings())
        cls.glyphs, cls.back = font.glyphs(), backdrop()
        cls.subs = movtext.table("subs.tsv")

    def setUp(self):
        self.player = movshow.Player(self.exe)

    def lines(self, movie):
        return moviedata.spans([r for r in self.subs if r["id"].startswith(movie + ":")])

    def test_movies_without_text_stay_as_they_are(self):
        for movie in ("MOV004", "MOV030", "MOV034", "MOV099"):  # 099: over the table's end
            self.player.start(movie)
            self.assertEqual(apart(self.player.frame(self.back, 100)[0], self.back), 0, movie)

    def test_nothing_is_drawn_after_a_movie(self):
        first, _last, _text = self.lines("MOV003")[0]
        self.player.start("MOV003")
        self.assertGreater(apart(self.player.frame(self.back, first)[0], self.back), 0)
        self.player.stop()
        self.assertEqual(apart(self.player.frame(self.back, first)[0], self.back), 0)

    def subtitled(self, text):
        im, lines, ink = self.back.copy(), text.split("[n]"), Image.new("L", (W, H))
        bold = {c: (advance + 1, [r | r >> 1 for r in rows]) for c, (advance, rows) in self.glyphs.items()}
        for y, line in zip((210,) if len(lines) == 1 else (196, 210), lines):
            movtext.write(ink, (W - (sum(bold[c][0] for c in line) - 1)) // 2, y + 1, line, 255, bold)
        edge = Image.new("L", (W, H))
        for dx in (-1, 0, 1):
            for dy in (-1, 0, 1):
                edge = ImageChops.lighter(edge, ImageChops.offset(ink, dx, dy))
        im.paste((0, 0, 0), mask=edge)
        im.paste((240, 240, 240), mask=ink)
        return im

    def test_subtitles_start_and_end_on_their_frames(self):
        for movie in ("MOV003", "MOV028"):
            self.player.start(movie)
            lines = self.lines(movie)
            shown = {n: text for a, b, text in lines for n in range(a, b + 1)}
            for a, b, _text in lines[:3] + lines[-1:]:
                for n in (a - 1, a, b, b + 1):
                    with self.subTest(movie=movie, frame=n):
                        want = self.subtitled(shown[n]) if n in shown else self.back
                        self.assertEqual(apart(self.player.frame(self.back, n)[0], want), 0)

    def test_every_subtitle_fits(self):
        self.assertEqual(sum(len(self.lines(m)) for m in {r["id"][:6] for r in self.subs}), len(self.subs))
        for r in self.subs:
            self.assertTrue(moviedata.subtitle(r["en"], font.widths()))

    def test_cards(self):
        for row in movtext.cards():
            movie, ink = row["id"].split(":")[0], movtext.mask(row)[0]
            self.player.start(movie)
            subtitles = {n for a, b, _t in self.lines(movie) for n in range(a, b + 1)}
            for n in movtext.edges(row):
                with self.subTest(card=row["id"], frame=n):
                    got, want = self.player.frame(self.back, n)[0], movtext.on_frame(row, ink, self.back, n)
                    if n in subtitles:
                        got, want = got.crop((0, 0, W, 196)), want.crop((0, 0, W, 196))
                    self.assertLessEqual(apart(got, want), 20)  # 16 levels and 17 strengths for 256

    def test_credits(self):
        rows = movtext.table("credits.tsv")
        for movie, frames in (("MOV031", (133, 134, 300, 700, 2000, 3040)), ("MOV032", (0, 500, 2400, 2450, 2480))):
            self.player.start(movie)
            strip = Image.new("RGB", (W, 5200))
            for r in rows:
                if r["movie"] == movie:
                    y, colour = int(r["row"]) - 6, movtext.COLOURS[r["style"]]
                    size = lambda t: sum(self.glyphs[c][0] for c in t) - 1  # noqa: E731
                    if r["style"] == "pair":
                        left, right = r["en"].split(" | ")
                        movtext.write(strip, 152 - size(left), y, left, movtext.COLOURS["role"], self.glyphs)
                        movtext.write(strip, 168, y, right, colour, self.glyphs)
                    else:
                        movtext.write(strip, (W - size(r["en"])) // 2, y, r["en"], colour, self.glyphs)
            for n in frames:
                with self.subTest(movie=movie, frame=n):
                    want, now = self.back.copy(), scroll(movie, n)
                    self.assertEqual(now is None, n == 133)
                    if now:
                        # the engine's 8.8 speed may be a row off at the end of a long stretch
                        near = [strip.crop((0, now[0] + d, W, now[0] + d + 116)).point(lambda v: v * now[1] // 100) for d in (0, -1, 1)]
                        got = self.player.frame(self.back, n)[0]
                        self.assertEqual(apart(got.crop((0, 0, W, 124)), want.crop((0, 0, W, 124))), 0)
                        self.assertLessEqual(min(apart(got.crop((0, 124, W, 240)), part) for part in near), 4)
                    else:
                        self.assertEqual(apart(self.player.frame(self.back, n)[0], want), 0)

    def test_hooks_replace_whole_instructions(self):
        """The words the hooks overwrite are the ones the notes name, and no branch lands behind a jump that replaces two."""
        old = extract.exe_bytes()
        word = lambda exe, a: struct.unpack_from("<I", exe, a - engine.FILE_BASE)[0]  # noqa: E731
        for name, a in movshow.CALLS.items():
            self.assertEqual(word(self.exe, a) >> 26, 2 if name == "strip" else 3, name)
        self.assertEqual([word(old, a) for a in (0x8002FAE8, 0x8002FAEC)], [0x2446CDA0, 0x88C2002F])
        for a in range(0x8002F700, 0x80030700, 4):
            w = word(old, a)
            if w >> 26 in (1, 4, 5, 6, 7):
                self.assertNotEqual(a + 4 + 4 * ((w & 0xFFFF ^ 0x8000) - 0x8000), 0x8002FAEC)


if __name__ == "__main__":
    unittest.main()
