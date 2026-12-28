"""en.py: English text -> game bytes. Script format, line wrap, letter pairs.

text/en/<module>.tsv: one message a line, `id<TAB>English`. # starts a comment line. Inside a message:
    |        wait for a button, then a new line (the game's {w}{n})
    //       forced line break
    @        stands for the Japanese speaker tag and its codes (added in front by itself when the Japanese has one and
             the English has no @); names come from text/en/names.tsv
    {..}     any control code of tools/textfmt.py. Codes at the very end of the Japanese ({w}{c}...) are added
             by themselves when the English has no code at its end.
    ~~ at the start = lay out by hand: no wrap, no added codes; // breaks lines
    == at the start = every line centred in the window, no wrap; =192= the same for a window 192 px wide
    \\128 (in ~~ text) = spaces up to pixel 128 of the line
    _        a space that must stay (ends of lines)
Codes in front of the Japanese (colour, speed) are kept too.
layout(): wraps to the window, never more than `lines` new lines between two waits."""
import re
import sys
from collections import Counter
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import font
import textfmt

ROOT = Path(__file__).resolve().parents[1]
EN = ROOT / "text/en"
TOK = re.compile(r"\{[^}]*\}|.", re.S)
TAG = re.compile(r"^((?:\{[^}]*\})*)［([^］]+)］((?:\{(?!n)[^}]*\})*)")
LEAD = re.compile(r"^(?:\{(?:col|spd|sh|snd):..\})+")
TAIL = re.compile(r"((?:\{(?:w|c|n|wait:..|spd:..|snd:..|col:..)\})+)$")
PAIR_CODES = list(range(0xA0, 0xE0)) + list(range(0xEB, 0x100))
SPEED = {0x05: 2, 0x07: 3, 0x0A: 5, 0x0C: 6, 0x0F: 8}      # English has twice the letters: halve the letter delay


def read_tsv(path):
    out = {}
    if path.exists():
        for n, line in enumerate(path.read_text(encoding="utf-8").splitlines(), 1):
            if line.strip() and not line.startswith("#"):
                k, tab, v = line.partition("\t")
                assert tab, "%s:%d no tab" % (path.name, n)
                assert k not in out, "%s:%d %s twice" % (path.name, n, k)
                out[k] = v
    return out


NAMES = read_tsv(EN / "names.tsv")


def width(text, sub=None):
    """Pixels. sub: {token: English text it prints} for {name:XX} and {call:XXXX}."""
    n = 0
    for t in TOK.findall(text):
        if len(t) > 1:
            if t.startswith(("{name", "{call")):
                n += width(sub[t], sub) if sub and t in sub else 80
            elif t.startswith("{num"):
                n += 35
            elif t.startswith("{tile"):
                n += 16
        elif t in font.WIDTH:
            n += font.WIDTH[t]
        elif ord(t) > 0x2E7F:
            n += 16
        else:
            raise ValueError("no glyph for %r in %r" % (t, text))
    return n


def centred(text, px):
    out = []
    for row in text.split("{n}"):
        code, body = re.match(r"((?:\{[^}]*\})*)(.*)", row, re.S).groups()
        out.append(code + " " * max(0, round((px - width(body)) / 2 / font.WIDTH[" "])) + body)
    return "{n}".join(out)


def padded(text):
    out = []
    for row in text.split("{n}"):
        parts = re.split(r"\\(\d+)", row)
        s = parts[0]
        for px, more in zip(parts[1::2], parts[2::2]):
            assert width(s) <= int(px), row
            s += " " * round((int(px) - width(s)) / font.WIDTH[" "]) + more
        out.append(s)
    return "{n}".join(out)


def compose(jp, en):
    """English message with the codes it takes from the Japanese (see the module text)."""
    en = en.replace("_", " ")
    if en.startswith("~~"):
        return padded(en[2:].replace("//", "{n}"))
    t = TAIL.search(jp)
    lead = LEAD.match(jp)
    c = re.match(r"=(\d*)=", en)
    if c:
        return (lead[0] if lead else "") + centred(en[c.end():].replace("//", "{n}"), int(c[1] or 240)) + (t[1] if t else "")
    m = TAG.match(jp)
    tag = ""
    if m:
        assert m[2] in NAMES, "no English for the speaker " + m[2]
        tag = m[1] + NAMES[m[2]] + ":" + m[3] + " "
        en = en if "@" in en else "@" + en
    elif lead and lead[0] != jp:
        en = lead[0] + en
    en = en.replace("@", tag).replace("|", "{w}{n}").replace("//", "{n}")
    if t and not TAIL.search(en):
        en += t[1]
    return en


def layout(text, px=240, lines=2, sub=None, over="{w}{n}", used=0):
    """Wrap at spaces. used = pixels already taken on the first line. The wait arrow needs a free cell, so a line before {w} is 16 px shorter."""
    out, line, count = [], "", 1       # count = lines since the last wait or clear
    words = re.findall(r"\{(?:n|w|c|ask)\}|(?:\{(?!n\}|w\}|c\}|ask\})[^}]*\}|[^ {])+|[ ]|\{", text)

    def brk(code):
        nonlocal line, used
        out.append(line.rstrip(" ") + code)
        line, used = "", 0

    for i, w in enumerate(words):
        if w == "{n}":
            if count >= lines and out and not out[-1].endswith("{w}{n}") and "{w}" not in line[-3:]:
                brk(over)
                count = 1
            else:
                fresh = line.endswith("{w}")
                brk("{n}")
                count = 1 if fresh else count + 1
        elif w in ("{w}", "{c}", "{ask}"):
            line = line.rstrip(" ") + w if w != "{ask}" else line + w
            if w == "{c}":
                used, count = 0, 1
        elif w == " ":
            if used or line:
                line, used = line + " ", used + font.WIDTH[" "]
        else:
            n = width(w, sub)
            nxt = next((x for x in words[i + 1:] if x != " "), "")
            room = px - (16 if nxt == "{w}" else 0)
            if used and used + n > room:
                if count >= lines:
                    # the line that ends here gets a wait arrow: it must leave a free cell itself
                    cut = line.rstrip(" ")
                    carry = ""
                    while width(cut, sub) > px - 16 and " " in cut:
                        cut, _, last = cut.rpartition(" ")
                        carry = last + " " + carry
                    line = cut
                    brk(over)
                    line, used, count = carry, width(carry, sub), 1
                else:
                    brk("{n}")
                    count += 1
            line, used = line + w, used + n
    out.append(line)
    return "".join(out)


def tokens(text):
    """[bytes of a control code or None, letter]: the units the pair coder works on."""
    for t in TOK.findall(text):
        if len(t) > 1:
            name, _, arg = t[1:-1].partition(":")
            if name == "spd":
                arg = "%02X" % SPEED.get(int(arg, 16), int(arg, 16))
            yield textfmt.encode_jp("{%s%s}" % (name, ":" + arg if arg else ""))[:-1], None
        elif t in font.CODES:
            yield None, font.CODES[t]
        else:
            yield t.encode("cp932"), None


def train(texts):
    """The 85 letter pairs that save most, picked one by one on what the earlier ones leave."""
    runs = Counter()
    for t in texts:
        cur = []
        for code, ch in list(tokens(t)) + [(b"", None)]:
            if ch is None:
                if len(cur) > 1:
                    runs[tuple(cur)] += 1
                cur = []
            else:
                cur.append(ch)
    pairs = []
    for _ in PAIR_CODES:
        c = Counter()
        for r, n in runs.items():
            i = 0
            while i < len(r) - 1:
                if r[i] < 256 and r[i + 1] < 256:
                    c[r[i], r[i + 1]] += n
                    if r[i] == r[i + 1]:
                        i += 1
                i += 1
        if not c:
            break
        best = min(c, key=lambda k: (-c[k], k))
        pairs.append(best)
        new = Counter()
        for r, n in runs.items():
            out, i = [], 0
            while i < len(r):
                if r[i:i + 2] == best:
                    out.append(256 + len(pairs))
                    i += 2
                else:
                    out.append(r[i])
                    i += 1
            new[tuple(out)] += n
        runs = new
    return pairs


def encode(text, pairs):
    """Bytes without the closing 00. Shortest pair split of every run of letters."""
    code = {p: PAIR_CODES[i] for i, p in enumerate(pairs)}
    out, run = bytearray(), []

    def flush():
        n = len(run)
        best = [0] * (n + 2)
        for i in range(n - 1, -1, -1):
            best[i] = 1 + min(best[i + 1], best[i + 2] if tuple(run[i:i + 2]) in code else 1 << 20)
        i = 0
        while i < n:
            if tuple(run[i:i + 2]) in code and best[i] == 1 + best[i + 2]:
                out.append(code[tuple(run[i:i + 2])])
                i += 2
            else:
                out.append(run[i])
                i += 1
        run.clear()

    for c, ch in tokens(text):
        if ch is None:
            flush()
            out.extend(c)
        else:
            run.append(ch)
    flush()
    return bytes(out)


def pair_table(pairs):
    t = bytearray(256)
    for i, (a, b) in enumerate(pairs):
        k = (PAIR_CODES[i] - 0x80) * 2
        t[k], t[k + 1] = a, b
    return bytes(t)
