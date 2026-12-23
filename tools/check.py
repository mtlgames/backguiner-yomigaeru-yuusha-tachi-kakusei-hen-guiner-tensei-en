"""check.py: the repo's one-command check (the pre-commit hook runs it).

    python -X utf8 tools/check.py [TEST ...]      # e.g. test_rom: only those, side by side

Runs every tests/test_*.py in its own process, several at once, beside the lints: `fit.py --text` (widths) and `batches.py lint`.
A full run also needs every line of docs/polish.md ticked. Each job's output is printed only when it fails.
Exit 1 on any failure, or when no test ran.
Tests that need the original discs skip themselves when rom/ is missing; with the discs there, a skipped test is a failure.
"""
import os
import re
import subprocess
import sys
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
import disc  # noqa: E402

WORKERS = max(2, min(6, (os.cpu_count() or 4) // 2))
LINTS = (["tools/batches.py", "lint"], ["tools/fit.py", "--text"])


def run(job):
    name, args = job
    t = time.time()
    r = subprocess.run([sys.executable, "-X", "utf8", *args], cwd=ROOT, capture_output=True, text=True,
                       encoding="utf-8", errors="replace")
    return name, r.returncode, time.time() - t, r.stdout + r.stderr


def main():
    only = sys.argv[1:]
    tests = sorted((ROOT / "tests").glob("test_*.py"))
    missing = set(only) - {p.stem for p in tests}
    if missing or not tests:
        print(f"check FAILED: no such test: {sorted(missing) or 'tests/test_*.py'}")
        return 1
    jobs = [(p.stem, ["-m", "unittest", f"tests/{p.name}"]) for p in tests if not only or p.stem in only]
    if not only:
        jobs += [(" ".join(c), c) for c in LINTS if (ROOT / c[0]).is_file()]
    ok = True
    with ThreadPoolExecutor(WORKERS) as pool:
        for name, code, secs, out in pool.map(run, jobs):
            skipped = re.search(r"skipped=(\d+)", out)
            if skipped and disc.cue(1) and disc.cue(2):  # with the dumps there, only a missing package skips a test
                code, out = 1, out + "a test was skipped: pip install unicorn numpy pillow capstone"
            print(f"{'ok  ' if code == 0 else 'FAIL'} {name} ({secs:.1f}s{f', {skipped[1]} skipped' if skipped else ''})")
            if code:
                ok = False
                print(out)
    if not only:
        polish = (ROOT / "docs/polish.md").read_text(encoding="utf-8").splitlines()
        if unticked := [ln for ln in polish if ln.startswith("- ") and not ln.startswith("- [x] ")]:
            ok = False
            print("FAIL docs/polish.md, not ticked:", *unticked, sep="\n  ")
    print("check ok" if ok else "check FAILED")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
