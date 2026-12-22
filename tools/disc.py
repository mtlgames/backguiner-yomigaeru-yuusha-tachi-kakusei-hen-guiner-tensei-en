"""Unpack the original discs with dumpsxiso into work/disc<N>/ (tree/ and layout.xml), once; pack() rebuilds an image.

    python -X utf8 tools/disc.py [1|2 ...]        (default: both)
"""
import struct
import subprocess
import sys
import tempfile
import xml.etree.ElementTree as ET
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
EXE = {1: "SLPS_012.17", 2: "SLPS_012.18"}


def cue(disc: int) -> Path | None:
    return next((ROOT / "rom").glob(f"*(Disc {disc}).cue"), None)


def tool(name: str) -> Path:
    found = next((p for p in (ROOT / "tools" / "mkpsxiso").rglob(f"{name}*") if p.stem == name and p.is_file()), None)
    if found is None:
        raise FileNotFoundError(f"tools/mkpsxiso has no {name} (see AGENTS.md)")
    return found


def tree(disc: int) -> Path:
    """work/disc<N>/tree, unpacking it first when it isn't there. Paths in layout.xml stay relative."""
    out = ROOT / "work" / f"disc{disc}"
    done = out / "layout.xml"
    if not done.is_file():
        image = cue(disc)
        if image is None:
            raise FileNotFoundError("the dump in rom/ is missing (see AGENTS.md)")
        out.mkdir(parents=True, exist_ok=True)
        part = f"work/disc{disc}/layout.part.xml"
        r = subprocess.run([str(tool("dumpsxiso")), "-x", f"work/disc{disc}/tree", "-s", part, str(image)], cwd=ROOT,
                           capture_output=True, text=True, errors="replace")
        if r.returncode:
            raise RuntimeError(f"dumpsxiso failed on disc {disc}:\n{r.stdout[-1500:]}{r.stderr[-500:]}")
        (ROOT / part).replace(done)
    return out / "tree"


def pack(disc: int, files: dict[str, bytes], image: Path) -> None:
    """Write image (.bin) and its .cue: the original disc with `files` ({"DATA/TALK.BPE": bytes}) replaced.

    The unpacked tree is never touched: replaced files go to a temporary folder that the layout names one by one.
    """
    source = tree(disc)
    image.parent.mkdir(parents=True, exist_ok=True)
    layout = ET.parse(source.parent / "layout.xml")
    root = layout.getroot().find("track/directory_tree")
    with tempfile.TemporaryDirectory(prefix=f"pack{disc}_", dir=ROOT / "work") as tmp:
        root.set("source", f"../disc{disc}/tree")
        layout.getroot().find("track/license").set("file", f"../disc{disc}/tree/license_data.dat")
        for n, (path, data) in enumerate(files.items()):
            *dirs, name = path.split("/")
            node = root
            for d in dirs:
                node = node.find(f"dir[@name='{d}']") if node is not None else None
            node = node.find(f"file[@name='{name}']") if node is not None else None
            if node is None:
                raise KeyError(f"disc {disc} has no file {path}")
            new = Path(tmp) / f"{n:03d}.bin"
            new.write_bytes(data)
            node.set("source", new.as_posix())
        xml = Path(tmp) / "layout.xml"
        layout.write(xml, encoding="utf-8")
        r = subprocess.run([str(tool("mkpsxiso")), "-y", "-o", str(image), "-c", str(image.with_suffix(".cue")), str(xml)],
                           cwd=ROOT, capture_output=True, text=True, errors="replace")
        if r.returncode:
            raise RuntimeError(f"mkpsxiso failed on disc {disc}:\n{r.stdout[-1500:]}{r.stderr[-500:]}")


def files(sectors: np.ndarray) -> dict[str, tuple[int, int]]:
    """{path: (first sector, number of sectors)} of an image, given as an array of 2352-byte sectors (sectors())."""
    def data(first: int, size: int) -> bytes:
        return sectors[first:first + -(-size // 2048), 24:24 + 2048].tobytes()

    def folder(first: int, size: int, path: str) -> dict[str, tuple[int, int]]:
        out, raw, p = {}, data(first, size), 0
        while p < len(raw):
            if not raw[p]:  # records don't cross a sector's edge
                p = (p // 2048 + 1) * 2048
                continue
            at, length = struct.unpack_from("<I", raw, p + 2)[0], struct.unpack_from("<I", raw, p + 10)[0]
            name = raw[p + 33:p + 33 + raw[p + 32]]
            if name not in (b"\0", b"\1"):
                full = path + name.decode("ascii").split(";")[0]
                out |= folder(at, length, full + "/") if raw[p + 25] & 2 else {full: (at, -(-length // 2048))}
            p += raw[p]
        return out

    root = data(16, 2048)[156:]
    return folder(struct.unpack_from("<I", root, 2)[0], struct.unpack_from("<I", root, 10)[0], "")


def sectors(image: Path) -> np.ndarray:
    return np.memmap(image, np.uint8, "r").reshape(-1, 2352)


if __name__ == "__main__":
    for n in [int(a) for a in sys.argv[1:]] or [1, 2]:
        print(tree(n))
