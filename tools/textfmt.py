"""textfmt.py: the game's string format (resident printer, $AE16 in the bank image at sector 0x2AF).

A string is Shift-JIS + control codes, ended by 00. decode() gives readable text with {..} tokens, encode() the bytes.
    {n} 0A newline   {w} 0B wait for a button   {c} 0C clear window   {ask} 08 yes/no choice
    {name:XX} 02 item name XX   {call:XXXX} 01 string at that address   {wait:XX} 03 pause   {sh:XX} 04 shadow
    {bg:XX} 05   {num:XX} 06   {snd:XX} 07 sound   {tile:XX} 09   {col:XX} 0E text colour   {spd:XX} 0F letter delay
Unknown bytes decode as {xXX}."""
import re

CODES = {0x01: ("call", 2), 0x02: ("name", 1), 0x03: ("wait", 1), 0x04: ("sh", 1), 0x05: ("bg", 1), 0x06: ("num", 1),
         0x07: ("snd", 1), 0x08: ("ask", 0), 0x09: ("tile", 1), 0x0A: ("n", 0), 0x0B: ("w", 0), 0x0C: ("c", 0),
         0x0E: ("col", 1), 0x0F: ("spd", 1)}
BYNAME = {n: (c, k) for c, (n, k) in CODES.items()}


def parse(d, i, end=None):
    """Decode the string at d[i]. Returns (text, offset after its 00) or None if it is not text."""
    out = []
    end = len(d) if end is None else end
    while i < end:
        c = d[i]
        if c == 0:
            return "".join(out), i + 1
        if c in CODES:
            name, n = CODES[c]
            arg = d[i + 1:i + 1 + n]
            if name == "call":
                arg = arg[::-1]
            out.append("{%s%s}" % (name, ":" + arg.hex().upper() if n else ""))
            i += 1 + n
        elif 0x81 <= c <= 0x9F or 0xE0 <= c <= 0xEA:
            try:
                out.append(d[i:i + 2].decode("cp932"))
            except UnicodeDecodeError:
                return None
            i += 2
        elif 0x20 <= c < 0x7F and c not in b"{}":
            out.append(chr(c))
            i += 1
        else:
            return None
    return None


def encode_jp(text):
    out = bytearray()
    for tok in re.findall(r"\{[^}]*\}|.", text, re.S):
        if tok[0] == "{" and len(tok) > 1:
            name, _, arg = tok[1:-1].partition(":")
            c, n = BYNAME[name]
            a = bytes.fromhex(arg)
            assert len(a) == n, tok
            out.append(c)
            out += a[::-1] if name == "call" else a
        else:
            out += tok.encode("cp932")
    out.append(0)
    return bytes(out)


def has_jp(t):
    return bool(re.search(r"[\u3000-\u30ff\u4e00-\u9fff\uff00-\uffef]", re.sub(r"\{[^}]*\}", "", t)))
