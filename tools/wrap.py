"""Breaks English into the lines and pages of its window, with the engine's own widths (tools/fit.py).

    python -X utf8 tools/wrap.py ID "TEXT"      prints the line as script/ will hold it

A translator writes the text of a window without line breaks. flow() puts [n] where the lines are most even, and
[wait][clear] between pages when the text is longer than the window. A text that has an [n] of its own is left alone: its
writer chose the lines. Only the windows in FLOW are wrapped; menus and stat lines are laid out by hand.
"""
import re
import sys
from functools import cache
from pathlib import Path

sys.path.append(str(Path(__file__).resolve().parent))
import fit  # noqa: E402
import gametext  # noqa: E402

FLOW = {"talk", "quote", "profile", "card", "chant", "save_prompt", "shout"}
PAGED = {"talk", "card"}  # their pages may be split; the others have one page
SENTENCE = re.compile(r"[.!?][\"')]*$")


@cache
def boxes():
    return fit.boxes()


def width(name: str, text: str) -> int:
    return max(max(page) for page in fit.layout(fit.filled(name, "[vwf]" + text)))


def lines(name: str, words: list[str], limit: int) -> list[str]:
    """The fewest lines the words fit on, with the breaks that leave the least uneven space."""
    @cache
    def wide(i: int, j: int) -> int:
        return width(name, " ".join(words[i:j]))

    best = [(0, 0.0, 0)] + [(10**9, 0.0, 0)] * len(words)  # lines, unevenness, start of the last line
    for j in range(1, len(words) + 1):
        for i in range(j - 1, -1, -1):
            w = wide(i, j)
            if w > limit and i < j - 1:
                break
            slack = ((limit - w) / limit) ** 2
            if SENTENCE.search(gametext.plain(words[j - 1])):  # a line that ends with a sentence reads best
                slack *= 0.5
            best[j] = min(best[j], (best[i][0] + 1, best[i][1] + slack, i))
    out, j = [], len(words)
    while j:
        i = best[j][2]
        out.insert(0, " ".join(words[i:j]))
        j = i
    return out


def flow(name: str, box: str, text: str) -> str:
    if box not in FLOW or "[n]" in text or not text.strip():
        return text
    size, pages = boxes()[box], []
    for page in text.split("[clear]"):  # "" before a leading [clear]
        words = page.split(" ")
        rows = lines(name, words, size["width"]) if page else [""]
        if len(rows) > size["lines"] and box in PAGED:
            pages += split(name, words, size)
        else:
            pages.append("[n]".join(rows))
    return "[clear]".join(pages)


def split(name: str, words: list[str], size: dict) -> list[str]:
    """Pages of whole sentences where that is possible. Each but the last waits for the button."""
    ends = [n + 1 for n, w in enumerate(words) if SENTENCE.search(gametext.plain(w))]
    out, at = [], 0
    while at < len(words):
        fits = [n for n in range(at + 1, len(words) + 1) if len(lines(name, words[at:n], size["width"])) <= size["lines"]]
        end = max((n for n in fits if n in ends or n == len(words)), default=max(fits))
        out.append("[n]".join(lines(name, words[at:end], size["width"])) + ("[wait]" if end < len(words) else ""))
        at = end
    return out


if __name__ == "__main__":
    row = fit.rows()[sys.argv[1]]
    print(flow(row["id"], row["box"], sys.argv[2] if len(sys.argv) > 2 else row["en"].replace("[n]", " ")))
