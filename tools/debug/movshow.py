"""What the English EXE makes of single movie frames, without playing the movie: its own code (tools/asm/movies.asm) runs in an
emulated CPU on frames decoded by ffmpeg. Needs tools/movies.py run once and the unicorn package.

    python -X utf8 tools/debug/movshow.py OUT.png MOV001:530 MOV035:760 MOV031:1200-1210 ...    movie:frame from 0, or a range
    python -X utf8 tools/debug/movshow.py OUT.png --subs MOV003 [MOV005 ...]                      the middle of every subtitle

Prints the instructions spent on the costliest frame and strip: a frame lasts 2.26 million CPU cycles, most of them the decoder's.
"""
import struct
import sys
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[2]
sys.path += [str(ROOT), str(ROOT / "tools"), str(ROOT / "tests")]

import moviedata  # noqa: E402
import movtext  # noqa: E402

W, H, STRIPS, ROW = 320, 240, 20, 48
FRAME, DEC, PIXELS, STOP = 0x8006A4A4, 0x8006CDA0, 0x80170000, 0x80183000
CALLS = {"begin": 0x800305E0, "end": 0x80030660, "frame": 0x8002FFD0, "strip": 0x8002FAE8}  # where the player calls the engine
RETURNS = (0x8004A20C, 0x8002FAF0, 0x80058558, 0x800208A4)  # where the engine goes on in the game: nothing happens here


class Player:
    def __init__(self, exe: bytes, count: bool = False):
        from test_engine import Machine
        self.m, self.spent = Machine(exe), 0
        self.at = {name: 0x80000000 | (struct.unpack("<I", self.m.read(a, 4))[0] & 0x3FFFFFF) << 2 for name, a in CALLS.items()}
        for address in RETURNS:
            self.m.write(address, struct.pack("<2I", 0x03E00008, 0))
        if count:
            import unicorn
            self.m.uc.hook_add(unicorn.UC_HOOK_BLOCK, self.block)

    def block(self, _uc, _at, size, _data):
        self.spent += size // 4

    def start(self, movie: str) -> None:
        self.m.call(self.at["begin"], 0, 0, int(movie[3:]))

    def stop(self) -> None:
        self.m.call(self.at["end"], 0)

    def frame(self, im: Image.Image, number: int) -> tuple[Image.Image, int, int]:
        """(the frame as shown, instructions in all, instructions in the costliest strip); frames count from 0."""
        self.m.write(FRAME, struct.pack("<I", number + 1))
        self.spent = 0
        self.m.call(self.at["frame"], 0, 0)
        total, most, out = self.spent, 0, Image.new("RGB", (W, H))
        half = number & 1  # the player changes buffers and screen halves
        self.m.write(DEC + 0x0C, struct.pack("<2I", PIXELS, PIXELS + ROW * H))
        self.m.write(DEC + 0x18, struct.pack("<8h", 0, 0, 480, 240, 0, 240, 480, 240))
        self.m.write(DEC + 0x28, struct.pack("<I", half))
        for n in range(STRIPS):
            buffer = PIXELS + (n & 1) * ROW * H
            self.m.write(DEC + 0x14, struct.pack("<I", n & 1))
            self.m.write(DEC + 0x2C, struct.pack("<4h", n * 24, half * 240, 24, 240))
            self.m.write(buffer, im.crop((n * 16, 0, n * 16 + 16, H)).tobytes())
            self.spent = 0
            self.m.call(self.at["strip"])
            total, most = total + self.spent, max(most, self.spent)
            out.paste(Image.frombytes("RGB", (16, H), self.m.read(buffer, ROW * H)), (n * 16, 0))
        return out, total, most


def main() -> int:
    if len(sys.argv) < 3:
        print(__doc__)
        return 2
    import build
    want: dict[str, list[int]] = {}
    if sys.argv[2] == "--subs":
        for movie in sys.argv[3:]:
            rows = [r for r in movtext.table("subs.tsv") if r["id"].startswith(movie + ":")]
            want[movie] = [(a + b) // 2 for a, b, _t in moviedata.spans(rows)]
    else:
        for arg in sys.argv[2:]:
            movie, part = arg.split(":")
            a, _dash, b = part.partition("-")
            want.setdefault(movie, []).extend(range(int(a), int(b or a) + 1))
    player, shots, worst = Player(build.files()["EXE"], count=True), [], (0, 0, "")
    for movie, numbers in want.items():
        player.start(movie)
        decoded = movtext.frames(movie, numbers)
        for n in sorted(decoded):
            im, total, most = player.frame(decoded[n], n)
            worst = max(worst, (total, most, f"{movie}:{n}"))
            shots.append((f"{movie}:{n}", im))
    across = min(4, len(shots))
    sheet = Image.new("RGB", (across * (W + 4), -(-len(shots) // across) * (H + 12)), (0, 90, 0))
    for k, (name, im) in enumerate(shots):
        x, y = k % across * (W + 4), k // across * (H + 12)
        sheet.paste(im, (x, y + 12))
        ImageDraw.Draw(sheet).text((x, y), name, (255, 255, 0))
    sheet.save(sys.argv[1])
    print(f"{len(shots)} frames; costliest {worst[2]}: {worst[0]} instructions, {worst[1]} in one strip")
    return 0


if __name__ == "__main__":
    sys.exit(main())
