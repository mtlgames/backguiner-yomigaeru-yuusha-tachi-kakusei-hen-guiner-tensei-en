"""Phase 0 check: the skill's doctor with --guard and a smoke boot of each original disc, side by side.

`python -X utf8 tools/doctor_check.py`: no "$(...)" in the command itself, so a harness without a POSIX shell can
run it too. Both boots follow tools/routes/boot.txt and must end on a drawn screen (the title menu).
Doctor takes one smoke command, so it runs disc 1's; disc 2's runs beside it. Exit 1 if either fails.
"""
import subprocess
import sys
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
from skill import SCRIPTS

REPO = Path(__file__).resolve().parents[1]
NAME = "BackGuiner - Yomigaeru Yuusha-tachi - Kakusei-hen - Guiner Tensei (Japan)"
EMU = (Path(SCRIPTS) / "emu.py").as_posix()


def smoke(disc):
    return [sys.executable, "-X", "utf8", EMU, f"rom/{NAME} (Disc {disc}).cue",
            "--out", f"work/qa/smoke_jp{disc}", "--route", "tools/routes/boot.txt", "--smoke"]


if __name__ == "__main__":
    disc2 = subprocess.Popen(smoke(2), cwd=REPO, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                             text=True, encoding="utf-8", errors="replace")
    doctor = subprocess.run([sys.executable, "-X", "utf8", str(Path(SCRIPTS) / "doctor.py"), str(REPO),
                             "--guard", "--smoke", " ".join(f'"{a}"' for a in smoke(1))], cwd=REPO).returncode
    out = disc2.communicate()[0]
    print(f"{'PASS' if disc2.returncode == 0 else 'FAIL'} disc 2 smoke")
    if disc2.returncode:
        print(out)
    sys.exit(1 if doctor or disc2.returncode else 0)
