"""Build, gate and package one release: release/BackGuiner_EN_vX.Y.zip (two patches and the README). Never publishes.

    python -X utf8 tools/release.py --version 1.0 [--force] [--gates-only]

1. build.py. It leaves build/backguiner_en.sha1 alone when the discs come out the same, so the QA tour stays current.
2. The gates, side by side; every one must hold:
     tests     tools/check.py: tests, lint, docs/polish.md ticked, nothing changed on the discs outside the listed files
     phase8    tools/phase8.py: QA tour newer than the build, verdicts, story pass, every string drawn and nothing in the
               game's Japanese font, centring, both discs boot
     boxes     tools/fit.py: every English string fits its measured box
     manifests qa_gate.py check on every work/qa/**/manifest.tsv, also ones phase8 doesn't know
     bugs      docs/bugs.md: every playtest report fixed or ruled on
     readme    README.md and docs/release_readme.txt have no template placeholder left
   There is no "debug tool off" gate: the debug tool is Lua that changes RAM in the emulator (docs/re/debug.md), nothing of it
   is in the build, and the tests prove that the EXE differs from the original only at the engine's own hooks and strings.
3. For each disc: xdelta patch, applied again to the clean dump and compared with the build, and patchaudit.py (no original data
   in the patch).
4. The zip: patches and docs/release_readme.txt as README.txt, with {VERSION}, {BASE} and {PATCHED} filled in.
From the skill's assets/release.py; the gates run in parallel and the discs' hashes come from the build.
"""
import argparse
import filecmp
import re
import subprocess
import sys
import tempfile
import time
import zipfile
import zlib
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import check_rom  # noqa: E402
import disc  # noqa: E402
from skill import SCRIPTS  # noqa: E402

PY = [sys.executable, "-X", "utf8"]
GAME = "BackGuiner_EN"
README = ROOT / "docs/release_readme.txt"
SUMS = ROOT / "build/backguiner_en.sha1"
OUT = ROOT / "release"
MAX_CARRY_MB = 16  # what a patch may carry of its own; raising it needs a ruling in docs/decisions.md


def image(number: int) -> Path:
    return ROOT / f"build/backguiner_en_disc{number}.bin"


def original(number: int) -> Path:
    return Path(disc.cue(number)).with_suffix(".bin")


def command(*args: str) -> str:
    """Runs a repo or skill script; "" if it passed, else the end of its output."""
    r = subprocess.run([*PY, *args], cwd=ROOT, stdin=subprocess.DEVNULL, capture_output=True, text=True, encoding="utf-8",
                       errors="replace")
    return "" if r.returncode == 0 else f"exit {r.returncode}\n" + "\n".join((r.stdout + r.stderr).strip().splitlines()[-30:])


def manifests() -> str:
    found = sorted((ROOT / "work/qa").rglob("manifest.tsv"))
    if not found:
        return "no work/qa/**/manifest.tsv: run the QA tour first (docs/re/debug.md)"
    bad = [str(m.relative_to(ROOT)) for m in found
           if command(str(Path(SCRIPTS) / "qa_gate.py"), "check", str(m), str(m.parent / "verdicts"))]
    return bad and "qa_gate.py check fails on " + ", ".join(bad) or ""


def bugs() -> str:
    path = ROOT / "docs/bugs.md"
    if not path.is_file():
        return "no docs/bugs.md: the release candidate was not playtested"
    open_ = re.findall(r"(?m)^\s*[-*]\s*\[ \].*$", path.read_text(encoding="utf-8"))
    return open_ and f"{len(open_)} open in docs/bugs.md, first: {open_[0].strip()}" or ""


def readme() -> str:
    for path in (ROOT / "README.md", README):
        if not path.is_file():
            return f"no {path.name}"
        left = re.findall(r"<[A-Z][^<>\n]*>", path.read_text(encoding="utf-8"))
        if left:
            return f"{path.name} still has template placeholders: {' '.join(left[:8])}"
    return ""


def gates() -> bool:
    jobs = {
        "tests": lambda: command("tools/check.py"),
        "phase8": lambda: command("tools/phase8.py"),
        "boxes": lambda: command("tools/fit.py"),
        "manifests": manifests,
        "bugs": bugs,
        "readme": readme,
    }

    def timed(job):
        start = time.time()
        return job(), time.time() - start

    passed = True
    with ThreadPoolExecutor(len(jobs)) as pool:
        for name, (error, secs) in zip(jobs, pool.map(timed, jobs.values())):
            passed &= not error
            print(f"{'FAIL' if error else 'ok  '} {name} ({secs:.0f}s){': ' + error if error else ''}", flush=True)
    return passed


def sums(path: Path) -> str:
    crc = 0
    with open(path, "rb") as f:
        while chunk := f.read(1 << 24):
            crc = zlib.crc32(chunk, crc)
    return f"{path.name}\n    {path.stat().st_size:,} bytes, CRC32 {crc:08X}\n    SHA-1 {check_rom.sha1(path)}"


def xdelta() -> str:
    found = sorted((ROOT / "tools/xdelta3").glob("xdelta3*"))
    if not found:
        sys.exit("release stopped at patch: no tools/xdelta3: run the skill's fetch_emu.py xdelta3")
    return str(found[0])


def make_patch(number: int, patch: Path) -> str:
    """Makes the patch of one disc, applies it to the clean dump, compares, audits. "" if all is well."""
    old, new, exe = original(number), image(number), xdelta()
    recorded = dict(line.split()[::-1] for line in SUMS.read_text(encoding="ascii").splitlines())
    if check_rom.sha1(new) != recorded.get(new.name):
        return f"{new.name} is not the disc that {SUMS.name} names and QA saw"
    # -B: by default xdelta only finds what moved less than 64 MB. -C: the skill's search (8,1,4,65536,8192,1024,1024) takes
    # 6.4 GB of memory and many minutes on these discs; a step of 16 and short chains take 1.6 GB and 15 seconds, the
    # patch is as small, and patchaudit.py finds no original data in it.
    size = str(old.stat().st_size)
    if subprocess.run([exe, "-f", "-e", "-9", "-B", size, "-C", "16,16,4,64,16,64,64", "-s", str(old), str(new),
                       str(patch)], cwd=ROOT).returncode:
        return "xdelta3 could not make the patch"
    with tempfile.TemporaryDirectory(dir=OUT) as tmp:
        out = Path(tmp) / "out.bin"
        if subprocess.run([exe, "-f", "-d", "-B", size, "-s", str(old), str(patch), str(out)], cwd=ROOT).returncode:
            return "applying the patch failed"
        if not filecmp.cmp(out, new, shallow=False):
            return "the patch applied to the clean dump does not give the build"
    return command(str(Path(SCRIPTS) / "patchaudit.py"), str(old), str(patch), "--built", str(new), "--max-carry",
                   str(MAX_CARRY_MB), "--xdelta", exe)


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--version", required=True, help="X.Y, used in the file names")
    ap.add_argument("--force", action="store_true", help="overwrite this version's files")
    ap.add_argument("--gates-only", action="store_true", help="build and gates, no patch")
    args = ap.parse_args()
    if not re.fullmatch(r"\d+\.\d+(\.\d+)?", args.version):
        ap.error("--version: X.Y")
    stem = f"{GAME}_v{args.version}"
    if (there := sorted(p.name for p in OUT.glob(f"{stem}[_.]*"))) and not args.force and not args.gates_only:
        sys.exit(f"{', '.join(there)} already there: pick a new --version, or --force to overwrite")

    start = time.time()
    if error := command("build.py"):
        sys.exit(f"release stopped at build: {error}")
    print(f"ok   build ({time.time() - start:.0f}s)", flush=True)
    if not gates():
        sys.exit("release stopped: a gate failed")
    if args.gates_only:
        print("gates ok; no patch made")
        return 0

    OUT.mkdir(exist_ok=True)
    patches = []
    for number in (1, 2):  # one after the other: each needs about 1.5 GB of memory
        start = time.time()
        patch = OUT / f"{stem}_Disc{number}.xdelta"
        if error := make_patch(number, patch):
            sys.exit(f"release stopped at disc {number}: {error}")
        print(f"ok   {patch.name}: {patch.stat().st_size:,} bytes, applied again, compared, audited "
              f"({time.time() - start:.0f}s)", flush=True)
        patches.append(patch)

    text = README.read_text(encoding="utf-8").replace("{VERSION}", args.version)
    with ThreadPoolExecutor(4) as pool:
        names = list(pool.map(sums, [original(1), original(2), image(1), image(2)]))
    text = text.replace("{BASE}", "\n".join(f"  {s}" for s in names[:2])).replace("{PATCHED}", "\n".join(f"  {s}" for s in names[2:]))
    if left := re.findall(r"\{[A-Z][A-Z0-9_]*\}", text):
        sys.exit(f"release stopped at zip: {README.name} has {' '.join(left)}")
    target = OUT / f"{stem}.zip"
    with zipfile.ZipFile(target, "w", zipfile.ZIP_DEFLATED) as z:
        for patch in patches:
            z.write(patch, patch.name)
        z.writestr("README.txt", text.replace("\n", "\r\n").encode("utf-8-sig"))
    with zipfile.ZipFile(target) as z:
        if z.testzip() or len(z.namelist()) != 3:
            sys.exit("release stopped at zip: it does not read back")
    print(f"release ok: {target.relative_to(ROOT).as_posix()}, {target.stat().st_size:,} bytes: "
          f"{', '.join(p.name for p in patches)}, README.txt")
    return 0


if __name__ == "__main__":
    sys.exit(main())
