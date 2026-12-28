"""extract.py: every string of the game and every reference to it -> text/jp/<module>.json (gitignored: game text).

strings(iso, module) -> list of dicts:
    id    module + address of the first byte, e.g. scnA_432D
    refs  offsets in the module image of the 16-bit pointers to it, with their form:
          c7 = script opcode C7 lo hi; imm = LDA #lo/STA $A0/LDA #hi/STA $A1 (offset of the lo byte);
          word = pointer table or menu record; call = {call} token inside another string
    jp    decoded text
usage: python3 -X utf8 tools/extract.py"""
import json
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import textfmt

ROOT = Path(__file__).resolve().parents[1]
JP = ROOT / "text/jp"
MODULES = {
    "main": (0x21F, 12, 0x3C00), "sys1": (0x2AF, 8, 0xA000), "sys2": (0x2B7, 8, 0xA000),
    "scnA": (0x22C, 20, 0), "scnB": (0x244, 20, 0),
    "map01": (0x522, 4, 0xA000), "map13": (0x580, 4, 0xA000), "map17": (0x3AA, 4, 0xA000), "map18": (0x5AF, 4, 0xA000),
    "map28": (0x60D, 4, 0xA000), "map35": (0xA17, 1, 0xA000), "map44": (0x69A, 4, 0xA000),
}
# the one-line "持物がいっぱいで持てません" module copies
for i, (s, n) in {0: (0x2BF, 3), 8: (0x2EE, 3), 14: (0x31D, 3), 15: (0x34C, 3), 16: (0x37B, 3), 23: (0x408, 3),
                  27: (0x437, 3), 30: (0x466, 3), 31: (0x495, 3), 34: (0x4C4, 4), 39: (0x4F3, 2)}.items():
    MODULES["map%02d" % i] = (s, n, 0xA000)
# pointer tables no rule can tell from data: (module, address of the first entry, entries, bytes per entry)
TABLES = [("main", 0x84F7, 0x23, 2), ("sys2", 0xAB04, 13, 2), ("sys2", 0xB630, 13, 2), ("sys2", 0xD115, 8, 3)]
# words that only look like pointers
NOT_REFS = set()


def image(iso, name):
    s, n, _ = MODULES[name]
    return iso[s * 2048:(s + n) * 2048]


def scn_strings(m):
    """The text area of a script module: header word at 0x0A (start) and 0x04 (end), strings back to back."""
    start, end = struct.unpack_from("<H", m, 10)[0], struct.unpack_from("<I", m, 4)[0]
    out, i = [], start
    while i < end:
        r = textfmt.parse(m, i, end)
        if r is None:
            raise SystemExit("bad text at %X" % i)
        out.append((i, r[0], r[1]))
        i = r[1]
    refs = {a: [] for a, _, _ in out}
    for x in range(16, start - 2):
        if m[x] == 0xC7:
            t = m[x + 1] | m[x + 2] << 8
            if t in refs:
                refs[t].append(["c7", x + 1])
    return [dict(at=a, end=e, refs=refs[a], jp=t) for a, t, e in out]


def bank_strings(m, base, name):
    """Strings of a program bank, found through their references. A plain word counts only in a pointer table (two
    neighbours aimed at strings that start after a 00, after the table itself, or are already known) or in a menu
    record (the text starts 9 bytes after the word)."""
    refs, ends = {}, {}

    def text_at(o):
        if not 0 < o < len(m):
            return None
        r = textfmt.parse(m, o)
        return r if r and (textfmt.has_jp(r[0]) or "{call" in r[0]) and not set(r[0]) & set("朸乘") else None

    def add(o, kind, at):
        r = text_at(o)
        if not r or [kind, at] in refs.get(o, []):
            return
        new = o not in refs
        refs.setdefault(o, []).append([kind, at])
        ends[o] = r[1]
        i = o
        while new and i < r[1] - 1:
            if m[i] == 1:
                add((m[i + 1] | m[i + 2] << 8) - base, "call", i + 1)
            i += 2 if m[i] >= 0x80 else 1 + textfmt.CODES.get(m[i], ("", 0))[1]

    def word(x):
        return (m[x] | m[x + 1] << 8) - base

    for x in range(len(m) - 8):
        if m[x] == 0xA9 and m[x + 2:x + 5] == b"\x85\xA0\xA9" and m[x + 6:x + 8] == b"\x85\xA1":
            add((m[x + 1] | m[x + 5] << 8) - base, "imm", x + 1)
    for mod, at, n, step in TABLES:
        if mod == name:
            for k in range(n):
                add(word(at - base + step * k), "word", at - base + step * k)
    if name != "main":
        for x in range(len(m) - 4):
            if word(x) == x + 9 and m[x + 3] == 0:
                add(word(x), "word", x)
        for x in range(len(m) - 3):
            a, b = word(x), word(x + 2)
            ra, rb = text_at(a), text_at(b)
            if ra and rb and a != b and all(m[t - 1] == 0 or t in refs or x < t < x + 256 for t in (a, b)):
                add(a, "word", x)
                add(b, "word", x + 2)
    rows = []
    for o in sorted(refs):
        good = [r for r in refs[o] if not (r[0] == "word" and any(p <= r[1] < ends[p] for p in refs))
                and (name, r[1] + base) not in NOT_REFS]
        if good and not any(p < o < ends[p] for p in refs):
            rows.append(dict(at=o + base, end=ends[o] + base, refs=good, jp=textfmt.parse(m, o)[0]))
    return rows


def strings(iso, name):
    m = image(iso, name)
    base = MODULES[name][2]
    rows = scn_strings(m) if name.startswith("scn") else bank_strings(m, base, name)
    for r in rows:
        r["id"] = "%s_%04X" % (name, r["at"])
        assert textfmt.encode_jp(r["jp"]) == m[r["at"] - base:r["end"] - base], r
    return rows


if __name__ == "__main__":
    iso = (ROOT / "work/t02.iso").read_bytes()
    JP.mkdir(parents=True, exist_ok=True)
    total = 0
    for name in MODULES:
        rows = strings(iso, name)
        total += len(rows)
        kinds = {}
        for r in rows:
            for k, _ in r["refs"]:
                kinds[k] = kinds.get(k, 0) + 1
        print(name, len(rows), "strings", kinds, sum(r["end"] - r["at"] for r in rows), "bytes")
        (JP / (name + ".json")).write_text(json.dumps(rows, ensure_ascii=False, indent=1), encoding="utf-8")
    print("total", total)
