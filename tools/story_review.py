"""Story pass again for the chapters whose text changed since their verdict: the review agent reads each, side by side.

    python -X utf8 tools/story_review.py [--jobs 5]

Run it when tools/phase6.py says "chapters changed since their verdict". It cuts the chapters again (batches.py chapters),
takes them into the manifest (qa_gate.py init), sends each one that has no current verdict to the review agent of
docs/decisions.md (D8) with docs/story-reviewer-brief.md, and turns the report into its verdict file. Reports:
work/qa/story/reports/<chapter>.md. Exit 1 when a chapter has findings to fix or got no verdict.
"""
import argparse
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.append(str(ROOT / "tools"))
from skill import SCRIPTS  # noqa: E402

AGENT = "claude:claude-opus-5-6:high"
STORY = ROOT / "work/qa/story"
PY = [sys.executable, "-X", "utf8"]
GATE = [*PY, str(Path(SCRIPTS) / "qa_gate.py")]


def run(cmd, **more):
    return subprocess.run(cmd, cwd=ROOT, capture_output=True, text=True, encoding="utf-8", errors="replace", **more)


def review(chapter: Path) -> tuple[str, str]:
    report = STORY / "reports" / f"{chapter.stem}.md"
    report.parent.mkdir(exist_ok=True)
    parts = [ROOT / "docs/story-reviewer-brief.md", ROOT / "glossary.md", ROOT / "docs/synopsis.md", ROOT / "docs/style-reference.md", chapter]
    prompt = "\n\n".join(f"===== {p.name}\n{p.read_text(encoding='utf-8')}" for p in parts) + (
        "\n\nEvery file of the brief is above. Answer with the report only, ending in '### Assessment' and ok or issue.")
    r = run([*PY, str(Path(SCRIPTS) / "review_agent.py"), AGENT, "--out", str(report)], input=prompt)
    if r.returncode:
        return chapter.stem, f"no report: {r.stderr[-200:]}"
    out = STORY / "verdicts" / f"{chapter.stem}.tsv"
    run([*GATE, "verdict", str(report), str(out)])
    return chapter.stem, out.read_text(encoding="utf-8").strip().partition("\t")[2] if out.is_file() else "no verdict"


def main() -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--jobs", type=int, default=5)
    args = ap.parse_args()
    run([*PY, "tools/batches.py", "chapters"])
    print(run([*GATE, "init", str(STORY / "manifest.tsv"), str(STORY / "chapters"), "--glob", "*.txt"]).stdout.strip())
    todo = run([*GATE, "todo", str(STORY / "manifest.tsv"), str(STORY / "verdicts")]).stdout
    chapters = [p for p in sorted((STORY / "chapters").glob("*.txt")) if re.search(rf"\b{re.escape(p.stem)}\b", todo)]
    bad = 0
    with ThreadPoolExecutor(args.jobs) as pool:
        for name, verdict in pool.map(review, chapters):
            bad += not verdict.startswith("ok")
            print(f"{name}: {verdict[:300]}", flush=True)
    print(f"{len(chapters)} chapters read, {bad} to look at")
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main())
