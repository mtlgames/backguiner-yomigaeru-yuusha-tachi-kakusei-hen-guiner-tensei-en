"""Text codec: the game's Shift-JIS strings with control bytes <-> the notation of script/*.tsv. See docs/script-format.md.

encode(decode(raw)) == raw for any bytes (tests/test_extract.py). A character that the game reads as a control byte is
written with the game's own escape: a plain "," in script/ is stored as "&,", and [pause] as ",".
"""
import re

FLAGS = {"@": "n", ",": "pause", "_": "wait", "[": "half", "]": "/half", "{": "wide", "}": "/wide", "<": "f1000",
         ">": "/f1000"}
DOLLAR = {"C": "clear", "R": "home", "A": "cr", "K": "cleareol", "L": "clearline"}
DOLLAR_ARG = {"T": "type", "B": "bg", "S": "ink2"}  # one hex digit follows
LITERAL = {"[": "lb", "]": "rb"}  # these two can't stand for themselves in the notation
SPECIAL = set(FLAGS) | {"#", "$", "&"}
HEX = "0123456789ABCDEF"

FIXED = {f"[{name}]": char for char, name in FLAGS.items()}
FIXED |= {f"[{name}]": "$" + char for char, name in DOLLAR.items()}
FIXED |= {f"[{name}]": "&" + char for char, name in LITERAL.items()}
FIXED["[&]"] = "&"  # an escape in front of a character that needs none
ARG = {name: "$" + char for char, name in DOLLAR_ARG.items()} | {"c": "#"}

TOKEN = re.compile(r"\[[^\]\n]*\]")


def decode(raw: bytes) -> str:
    """A string without its zero. Bytes that are neither text nor a known code come out as [XX]."""
    out, p = [], 0
    while p < len(raw):
        char = chr(raw[p])
        after = chr(raw[p + 1]) if p + 1 < len(raw) else ""
        third = chr(raw[p + 2]) if p + 2 < len(raw) else ""
        size = 1
        if char == "#" and raw[p + 1:p + 3] == b"%c":  # printf fills the colour in
            text, size = "[c:%c]", 3
        elif char == "#" and after and after in HEX:
            text, size = f"[c:{after}]", 2
        elif char == "$" and after and after in DOLLAR:
            text, size = f"[{DOLLAR[after]}]", 2
        elif char == "$" and after and after in DOLLAR_ARG and third and third in HEX:
            text, size = f"[{DOLLAR_ARG[after]}:{third}]", 3
        elif char == "&" and after and after in SPECIAL:
            text, size = f"[{LITERAL[after]}]" if after in LITERAL else after, 2
        elif char == "&":
            text = "[&]"
        elif char in FLAGS:
            text = f"[{FLAGS[char]}]"
        elif " " <= char <= "}" and char not in SPECIAL or char == "~":
            text = char
        elif "\xa1" <= char <= "\xdf":
            text = raw[p:p + 1].decode("cp932")
        else:
            text = f"[{raw[p]:02X}]"
            pair = raw[p:p + 2]
            if "\x81" <= char <= "\x9f" or "\xe0" <= char <= "\xfc":
                try:
                    wide = pair.decode("cp932")
                    if len(wide) == 1 and wide.encode("cp932") == pair:  # cp932 has a few characters twice
                        text, size = wide, 2
                except UnicodeDecodeError:
                    pass
        out.append(text)
        p += size
    return "".join(out)


def encode(text: str) -> bytes:
    """The bytes of a line of script/, without the final zero. Raises ValueError on a code or character it can't store."""
    out, p = bytearray(), 0
    while p < len(text):
        if text[p] == "[":
            m = TOKEN.match(text, p)
            if not m:
                raise ValueError(f"unclosed [ in {text!r}")
            token, p = m[0], m.end()
            name, _, arg = token[1:-1].partition(":")
            if token in FIXED:
                out += FIXED[token].encode("ascii")
            elif arg and name in ARG and (len(arg) == 1 and arg in HEX or token == "[c:%c]"):
                out += (ARG[name] + arg).encode("ascii")
            elif re.fullmatch(r"\[[0-9A-F]{2}\]", token) and token != "[00]":
                out.append(int(name, 16))
            else:
                raise ValueError(f"unknown code {token} in {text!r}")
            continue
        char = text[p]
        p += 1
        if char in SPECIAL:  # "]" too: a stray one is stored as the character
            out += b"&" + char.encode("ascii")
        elif char < " " or char == "\x7f":
            raise ValueError(f"control character {char!r} in {text!r}")
        else:
            try:
                out += char.encode("cp932")
            except UnicodeEncodeError:
                raise ValueError(f"no Shift-JIS code for {char!r} in {text!r}") from None
    return bytes(out)


def plain(text: str) -> str:
    """The text without its codes."""
    return TOKEN.sub("", text)
