"""script/ holds all of the game's text: it encodes back to the original bytes, and nothing Japanese is left out."""
import random
import re
import struct
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))

import disc  # noqa: E402
import exerefs  # noqa: E402
import extract  # noqa: E402
import gametext  # noqa: E402
import tak  # noqa: E402

HAVE = disc.cue(1) and disc.cue(2)
JAPANESE = re.compile(r"[぀-ヿ一-鿿ｦ-ﾟ]")
# a zero-ended run of two or more kana / kanji (JIS level 1), or of four half-width kana
RUN = re.compile(rb"(?:(?:\x82[\x9f-\xf1]|\x83[\x40-\x7e\x80-\x96]|\x81[\x41-\x7e\x80-\xac]"
                 rb"|[\x88-\x97][\x40-\x7e\x80-\xfc]){2,}|[\xa6-\xdf]{4,})\0")


class CodecTest(unittest.TestCase):
    def test_any_bytes_roundtrip(self):
        rng = random.Random(1)
        codes = b"@,_[]{}<>#$&%cCRAKLTBS0F\x81\x82\x83\xa0\xb1\xeb\xfc\x5c"
        for _ in range(20000):
            raw = bytes(rng.choice(codes) if rng.random() < 0.7 else rng.randrange(1, 256) for _ in range(rng.randrange(12)))
            self.assertEqual(gametext.encode(gametext.decode(raw)), raw, raw)

    def test_notation(self):
        for raw, text in ((b"$C[A]@{%d}", "[clear][half]A[/half][n][wide]%d[/wide]"), (b"a,b_", "a[pause]b[wait]"),
                          (b"#%c%s#F$T6", "[c:%c]%s[c:F][type:6]"), (b"%3d&%%", "%3d[&]%%"), (b"\x1dA\t", "[1D]A[09]"),
                          ("予約".encode("cp932"), "予約")):
            self.assertEqual((gametext.decode(raw), gametext.encode(text)), (text, raw))
        self.assertEqual(gametext.encode("Yes, sir: a_b #1 & $2"), b"Yes&, sir: a&_b &#1 && &$2")
        for bad in ("[nope]", "a[n", "[c:x]", "[00]", "é", "a\tb"):
            with self.assertRaises(ValueError, msg=bad):
                gametext.encode(bad)

    def test_english_encodes(self):
        for row in extract.load().values():
            gametext.encode(row["jp"])
            gametext.encode(row["en"])


@unittest.skipUnless(HAVE, "no dumps in rom/")
class CoverageTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.rows = extract.load()
        cls.exe = extract.exe_bytes()
        cls.scripts = {i + 1: d for i, d in enumerate(extract.archive("TALK.BPE")) if d}

    def raw(self, key):
        return gametext.encode(self.rows[key]["jp"])

    def test_script_matches_the_disc(self):
        found = {r.id: (r.box, r.speaker, r.jp) for rows in extract.extract().values() for r in rows}
        self.assertEqual(found, {i: (r["box"], r["speaker"], r["jp"]) for i, r in self.rows.items()})

    def strings(self, number, data):
        """{offset: bytes from script/} for every text instruction of a script."""
        speakers = {r["jp"]: i for i, r in self.rows.items() if r["box"] == "speaker"}
        out = {}
        for ins in tak.parse(data)[2]:
            if ins.op == 0x59:
                out[ins.off] = self.raw(speakers[gametext.decode(ins.args[-1][1][:-1])])
            elif ins.op in tak.TEXT_OPS:
                out[ins.off] = self.raw(f"{number:03d}:{ins.off:04x}")
        return out

    def test_scripts_rebuild_from_script_folder(self):
        seen = 0
        for number, data in self.scripts.items():
            new = self.strings(number, data)
            self.assertEqual(tak.build(data, new), data, number)
            seen += len(new)
        self.assertEqual(seen, 2566)  # as test_formats counts them
        ids = {i for i in self.rows if re.match(r"\d{3}:", i)}
        self.assertEqual(len(ids), 2566 - 1062)

    def test_grown_scripts_keep_their_structure(self):
        for number, data in self.scripts.items():
            new = {o: s + b"x" * (1 + o % 7) for o, s in self.strings(number, data).items()}
            built = tak.build(data, new)
            (count, slots, code), (count2, slots2, code2) = tak.parse(data), tak.parse(built)
            moved = {a.off: b.off for a, b in zip(code, code2)}
            self.assertEqual((count2, slots2, len(code2)), (count, [moved[s] if s else 0 for s in slots], len(code)))
            for a, b in zip(code, code2):
                self.assertEqual((a.op, a.flags, len(a.args)), (b.op, b.flags, len(b.args)))
                jumps = tak.targets(a)
                for n, ((kind, old), (kind2, now)) in enumerate(zip(a.args, b.args)):
                    self.assertEqual(kind, kind2)
                    want = new[a.off] + b"\0" if kind == "s" else moved[old] if n in jumps and old >= 0x100 else old
                    self.assertEqual(now, want, f"{number} {a.off:#x}")

    def exe_rows(self):
        return {0x80000000 | int(i[4:], 16): self.raw(i) for i in self.rows if i.startswith("exe:")}

    def test_exe_ranges_are_covered(self):
        rows = self.exe_rows()
        _texts, data = extract.exe_strings(self.exe)
        spans = sorted([(a, a + len(raw)) for a, raw in rows.items()] + [(a, b) for a, b, _why in data])
        for a, raw in rows.items():
            self.assertEqual(extract.string_at(self.exe, a), raw)
        for start, stop in extract.RANGES:
            at = start
            for a, b in [s for s in spans if start <= s[0] < stop]:
                self.assertGreaterEqual(a, at, f"{a:#x} overlaps")
                self.assertFalse(any(self.exe[at - extract.EXE_BASE:a - extract.EXE_BASE]), f"gap {at:#x}-{a:#x}")
                at = b
            self.assertFalse(any(self.exe[at - extract.EXE_BASE:stop - extract.EXE_BASE]), f"gap at {at:#x}")

    def test_no_japanese_among_the_data(self):
        tables = {a for a, _b, _why in extract.TABLES}
        for a, b, why in extract.exe_strings(self.exe)[1]:
            if a not in tables and a not in extract.SIGNATURES:
                text = gametext.decode(self.exe[a - extract.EXE_BASE:b - extract.EXE_BASE]).replace("　", "")
                self.assertIsNone(JAPANESE.search(text), f"{a:#x} {why}: {text}")

    def test_no_japanese_elsewhere_in_the_exe(self):
        """Scans the whole file, whatever the extractor made of it."""
        inside = sorted((a, a + len(raw)) for a, raw in self.exe_rows().items())
        inside += [(a, a + 32) for a in extract.SIGNATURES]
        loose = []
        for m in RUN.finditer(self.exe):
            a = m.start() + extract.EXE_BASE
            if not any(x <= a < y for x, y in inside):
                loose.append((a, m[0][:-1].decode("cp932", "replace")))
        # machine code that happens to read as half-width kana, and the font's table of code ranges
        self.assertEqual([x for x in loose if not 0x80013C08 <= x[0] < 0x80062000], [], loose)

    def test_no_reference_into_a_string(self):
        """Every pointer into the text area is to the start of a string, so strings can move."""
        inside = {k: a for a, raw in self.exe_rows().items() for k in range(a + 1, a + len(raw))}
        words = [struct.unpack_from("<I", self.exe, o)[0] for o in range(0x800, len(self.exe) - 3, 4)]
        self.assertEqual([hex(w) for w in words if w in inside], [])
        refs = exerefs.references(self.exe)
        self.assertEqual([hex(a) for a in refs if a in inside], [])

    def test_names(self):
        tables = extract.archive("STATUS.BPE")
        self.assertEqual(len(tables), 3)
        found = extract.names(tables)
        self.assertEqual({i for i, _k, _f in found}, {i for i in self.rows if i.startswith("sta")})
        for key, _kind, field in found:
            self.assertEqual(self.raw(key).ljust(extract.NAME, b"\0"), field, key)

    def test_only_the_developers_menus_stay_japanese(self):
        lines = (extract.SCRIPT / "keep_jp.txt").read_text(encoding="utf-8").splitlines()
        ids = {line.split(None, 1)[0] for line in lines if not line.startswith("#")}
        self.assertEqual(ids, {i for i in self.rows if i[:4] in ("120:", "121:")})


if __name__ == "__main__":
    unittest.main()
