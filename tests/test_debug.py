"""The debug tools' data: viewer blocks hold every string of the game, saves keep their checksums (docs/re/debug.md)."""
import struct
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path += [str(ROOT / "tools"), str(ROOT / "tools/debug")]

import disc  # noqa: E402
import save  # noqa: E402
import tak  # noqa: E402
import view  # noqa: E402


@unittest.skipUnless(disc.cue(1), "no dump in rom/")
class ViewerTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tree = disc.tree(1)
        cls.groups = view.all_groups(cls.tree)

    def test_every_script_string_has_an_id(self):
        want = set()
        for i, data in enumerate(view.entries(self.tree / "DATA/TALK.BPE")):
            if data:
                want |= {f"{i + 1:03d}:{ins.off:04x}" for ins in tak.parse(data)[2] if ins.op in tak.TEXT_OPS}
        ids = [name for _raw, texts in self.groups for _o, name, _t in texts]
        self.assertEqual(len(ids), len(set(ids)))
        self.assertEqual(want, {i for i in ids if i[:3].isdigit()})

    def test_blocks_are_valid_scripts(self):
        for code, at in view.blocks(self.groups):
            self.assertLessEqual(len(code), view.CODE_MAX)
            head = tak.MAGIC + struct.pack("<HH", tak.CODE + len(code), 1) + bytes(tak.SLOTS * 2)
            shift = view.CODE_AT - tak.CODE
            strings = {}
            starts = set()
            for ins in tak.parse(head + code)[2]:
                starts.add(ins.off + shift)
                if ins.op in tak.TEXT_OPS:
                    strings[ins.off + ins.length - len(ins.args[-1][1]) + shift] = ins
            self.assertEqual(set(strings), set(at))
            for ins in strings.values():
                for k in tak.targets(ins):
                    self.assertIn(ins.args[k][1], starts | {view.CODE_AT + len(code)})


class SaveTest(unittest.TestCase):
    def test_edit_keeps_checksums(self):
        card = bytearray(0x20000)
        card[:2] = b"MC"
        card[128] = 0x51
        card[128 + 10:128 + 10 + len(save.NAME)] = save.NAME
        title = "データ０１：第４話".encode("cp932")
        card[save.BLOCK + 4:save.BLOCK + 4 + len(title)] = title
        card[save.BLOCK + save.UNITS + save.RECORD] = 1  # unit slot 1 is in use
        for at, (a, z) in ((save.SUM_HEAD, save.HEAD), (save.SUM_ALL, save.ALL)):  # in the order save.Save checks them
            struct.pack_into("<H", card, save.BLOCK + at, save.checksum(card[save.BLOCK + a:save.BLOCK + z]))
        with tempfile.TemporaryDirectory() as d:
            a, b = Path(d) / "a.mcd", Path(d) / "b.mcd"
            a.write_bytes(card)
            save.edit(a, b, {"stage": 10, "turn": 1000, "flag:30b": 1, "unit:1.exp": 99})
            new = save.Save(b)  # raises when a checksum is wrong
            self.assertEqual((new.var(0x85), new.var(0x83), new.flag(0x30B), new.title()),
                             (10, 1000, 1, "データ０１：第１０話"))
            with self.assertRaises(ValueError):
                save.edit(a, b, {"unit:2.exp": 1})
            broken = bytearray(b.read_bytes())
            broken[save.BLOCK + save.VARS] ^= 1
            b.write_bytes(broken)
            with self.assertRaises(ValueError):
                save.Save(b)


if __name__ == "__main__":
    unittest.main()
