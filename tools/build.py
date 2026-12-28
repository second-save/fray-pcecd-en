"""build.py: original Track 02 + text/en -> build/en/ (a playable .cue; only Track 02 differs).

usage: python3 -X utf8 tools/build.py [--marker] [--allow-missing] [--out DIR]
    --marker         every message shows its own id (to see what each screen prints)
    --allow-missing  untranslated messages stay Japanese instead of failing the build"""
import argparse
import re
import subprocess
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import bin2iso
import check_rom
import disc
import en
import extract
import font
import gfx
import groups
import movies
import textfmt
import voices

ROOT = Path(__file__).resolve().parents[1]
ISO = ROOT / "work/t02.iso"
ENGINE_SECTOR = 0x240           # 4 sectors after script module A: leftovers no code reads
SHAPE = {"sys2": {"lines": 6, "over": "{w}{c}"}}     # talk in shops and houses: six lines, no scrolling
FPS = 59.82
MAIN_CODE = 0x853D              # start of the item names in main: loader and align code go first, names after


def sjis(s):
    return s.encode("cp932")


# text the game edits in place, at its original address: (first bytes of the original as a check, new bytes)
PLACES = ["Arzal", "Reysia Village", "Valua", "Castle Terrace", "Barrier Tree", "Prison 1F", "Prison 4F", "Ritual Altar",
          "Valua's Feast"]
FIXED = {
    # yes/no: the game writes the bold flags and colours at bytes 5, 7, 19 and 21
    "sys1_B4ED": bytes.fromhex("0F00") + b"  " + bytes.fromhex("04010E0F") + b"Yes " + bytes.fromhex("04000E05") + b"  "
    + bytes.fromhex("04000E05") + b"No    " + bytes.fromhex("04000E0F0F05") + b"\0",
    # gold: five Shift-JIS digits go to byte 10; the words are in three other strings (01 + original address)
    "sys2_A89C": bytes.fromhex("0E0F" "0166C6" "016FC6" "0E0A") + sjis("\u3000" * 5) + bytes.fromhex("0E0F" "017BC6")
    + b" \0",
    # save list: rows of 23 bytes, a call to the spaces at C682, the place name (14 bytes) goes to byte 8
    "sys2_C7CE": b"\n".join(b"\x01\x82\xC6 " + sjis(d) + b". " + b"-" * 14 for d in "１２３") + b"\0",
}


def original():
    check_rom.check()
    if not ISO.exists():
        ISO.parent.mkdir(exist_ok=True)
        bin2iso.convert(disc.DATA_TRACK, ISO, disc.PREGAP)
    return ISO.read_bytes()


def assemble(src):
    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        subprocess.run(["wla-huc6280", "-o", t / "a.o", src.name], cwd=src.parent, check=True)
        (t / "a.link").write_text("[objects]\n%s\n" % (t / "a.o"))
        subprocess.run(["wlalink", "-S", "-r", t / "a.link", t / "a.bin"], check=True, capture_output=True)
        sym = {}
        for line in (t / "a.sym").read_text().splitlines():
            p = line.split()
            if len(p) == 2 and ":" in p[0]:
                sym[p[1]] = int(p[0].split(":")[1], 16)
        return bytearray((t / "a.bin").read_bytes()), sym


class Image:
    """The data track being built. Every code patch names the bytes it replaces."""

    def __init__(self, orig):
        self.orig, self.d = orig, bytearray(orig)

    def off(self, module, addr):
        s, _, base = extract.MODULES[module]
        return s * 2048 + addr - base

    def patch(self, module, addr, old, new):
        o = self.off(module, addr)
        old, new = bytes.fromhex(old), bytes.fromhex(new) if isinstance(new, str) else bytes(new)
        assert self.orig[o:o + len(old)] == old, "%s %04X: %s" % (module, addr, self.orig[o:o + len(old)].hex())
        assert len(new) <= len(old), (module, hex(addr))
        self.d[o:o + len(new)] = new


def subtitles(iso):
    """text/en/voices.tsv -> {clip id: [(frame, text laid out or "")]}, closed at the end of the clip"""
    length = {i: c[2] for i, c in voices.clips(iso).items()}
    out = {}
    for line in (en.EN / "voices.tsv").read_text(encoding="utf-8").splitlines():
        if line and line[0] != "#":
            i, t, s = line.split("\t")
            s = re.sub(r"^([A-Z][\w ]+: )", lambda m: "{col:%s}%s{col:0F}" % ("07" if m[1] == "Fray: " else "0A", m[1]), s)
            s = en.layout(s.replace("//", "{n}")) if s else ""
            assert s.count("{n}") < 2 and "{w}" not in s, "subtitle too long: " + line
            assert float(t) < length[int(i, 16)], line
            out.setdefault(int(i, 16), []).append((round(float(t) * FPS) + 1, s))
    for i, cues in out.items():
        assert cues == sorted(cues), "%02X: lines out of order" % i
        cues.append((round(length[i] * FPS) + 20, ""))
    return out


def subtitle_data(subs, pairs, code, at, table):
    """Write the lists at `at` in the engine bank and their addresses in `table`."""
    p, names = at, {}
    tag = re.compile(r"^\{col:0[7A]\}.*?: \{col:0F\}")
    for name in sorted({m[0] for cues in subs.values() for _, s in cues if (m := tag.match(s))}):
        names[name] = b"\x01" + (0xC000 + p).to_bytes(2, "little")     # printed by a call: they come back often
        b = en.encode(name, pairs) + b"\0"
        code[p:p + len(b)] = b
        p += len(b)
    for i, cues in subs.items():
        code[table + 2 * i:table + 2 * i + 2] = (0xC000 + p).to_bytes(2, "little")
        for frame, s in cues:
            m = tag.match(s)
            b = (names[m[0]] + en.encode(s[m.end():], pairs) if m else en.encode(s, pairs)) + b"\0"
            b = frame.to_bytes(2, "little") + bytes([len(b) + 3]) + b
            code[p:p + len(b)] = b
            p += len(b)
        code[p:p + 2] = b"\xFF\xFF"
        p += 2
    assert len(code) == 0x2000, "%d bytes of subtitles too many" % (len(code) - 0x2000)
    return 0x2000 - p


def engine(img, pairs, subs):
    code, sym = assemble(ROOT / "tools/asm/vwf.s")
    assert sym["code_end"] <= sym["widths"]
    w, rows = font.tables()
    for name, data in (("widths", w), ("pairs", en.pair_table(pairs)), ("font", rows)):
        o = sym[name] - 0xC000
        code[o:o + len(data)] = data
    left = subtitle_data(subs, pairs, code, sym["subtext"] - 0xC000, sym["clips"] - 0xC000)
    o = ENGINE_SECTOR * 2048
    img.d[o:o + 0x2000] = code

    # main, for the subtitles: flag; tick = the game's frame wait + one step of the subtitles; play = a clip started;
    # open = first bytes of the window routine
    word = lambda a: a.to_bytes(2, "little").hex()
    on = MAIN_CODE
    tick, play = on + 1, on + 16
    far, opened = play + 2, play + 16
    assert sym["SUBS_ON"] == on if "SUBS_ON" in sym else True
    stubs = bytes.fromhex(
        "00" "207BE0" "AD%s" "F006" "DA82" "20%s" "FA" "60" "A201" % (word(on), word(far)) +
        "434048" "A9855340" "20%s" "68534060" % word(sym["subs"]) +
        "AD%s" "F006" "9C%s" "9C2E20" "8A3A0A60" % (word(on), word(on)))
    assert len(stubs) == opened - on + 15
    img.patch("main", 0x3C7B, "207BE0", "20" + word(tick))
    img.patch("sys1", 0xBCB1, "ACF8BC", "4C" + word(play))
    img.patch("sys1", 0xAB16, "8A3A0A", "20" + word(opened))
    # main: after script module A is read at game start, read the engine to bank $85 the same way
    loader = bytes.fromhex(
        "20A88A"            # JSR $8AA8
        "432048"            # TMA #$20 / PHA
        "64FCA90285FD" "A9%02X85FE" "A90585FFA98585FAA90485F864F9"  # sector, MPR5, bank $85, 4 sectors
        "2009E0C900D0E1"    # JSR CD_READ / CMP #0 / BNE retry
        "68532060" % (ENGINE_SECTOR & 0xFF))
    assert loader[35] == 0xD0 and 37 + loader[36] - 256 == 6, "the retry goes back to STZ $FC"
    align = bytes.fromhex(
        "AD4320C910" "9006" "290F1A8D4320" "AD442060")  # a half-used cell counts as used; returns LDA $2044
    at_loader = MAIN_CODE + len(stubs)
    at_align = at_loader + len(loader)
    img.patch("main", 0x3E54, "20A88A", b"\x20" + at_loader.to_bytes(2, "little"))
    # sys1: print loop. The new token routine moves the pen itself.
    img.patch("sys1", 0xAE28, "2072B02044AE80E6", "2072B080E9EAEAEA")
    img.patch("sys1", 0xB072, "20AE7E85F98D59B4E6A0D002E6A120AE7E85F88D5AB4E6A0D002E6A1",
              "434048" "A9855340" "2000C0" "685340" "B00160" "4405" "4C44AE" + "EA" * 7)
    img.patch("sys1", 0xB14C, "AD4420", b"\x20" + at_align.to_bytes(2, "little"))
    # item get message: only the template is printed, with the item number at its bytes 4 (name) and 7 (icon)
    img.patch("sys1", 0xBB75, "A5B70A1869F785F862698485F9B2F885A0A001B1F885A1204F7F",
              "8018" "A5B7A00491A0A00791A0" "4C4F7F")
    img.patch("sys1", 0xBBA4, "A5B7A00391A0204F7F60", "4C77BB")
    # sys2: place names of the save list
    old = "アーザルの町　レイジアの村　ヴァルアの町　空中城テラス　結界樹の下　　牢屋１階　　　牢屋４階　　　いけにえの祭壇ヴァルアの祝宴"
    img.patch("sys2", 0xD89B, sjis(old).hex(), b"".join(p.encode().ljust(14) for p in PLACES))
    # sys2: titles centred by counting two-byte characters; the English carries its own spaces
    img.patch("sys2", 0xDA8D, "20A1DAAD4120", "9C43204C4F7F")
    return stubs + loader + align, left


def english(name, marker, missing):
    """{group id: (English or None, string ids, Japanese)}"""
    src = en.read_tsv(en.EN / (name + ".tsv"))
    common = en.read_tsv(en.EN / "common.tsv")
    out = {}
    for gid, ids, jp in groups.groups(name):
        t = src.pop(gid.split("_")[1], None)
        if t is None:
            t = common.get(re.sub(r"\{[^}]*\}|［[^］]*］", "", jp))
        if marker:
            t = "[%s]" % gid[-4:]
            if name.startswith("scn"):
                t += " The quick brown fox jumps over the lazy dog. 0123456789"
            m = en.TAIL.search(jp)
            t += m[1] if m else ""
        elif t is None:
            missing.append(gid)
        out[gid] = (t, ids, jp)
    assert not src, "%s.tsv: unknown ids %s" % (name, list(src)[:5])
    return out


def place(blobs, free):
    """First fit, biggest first; equal strings share one copy. {id: address}"""
    free = [list(r) for r in free]
    where, seen = {}, {}
    for k, b in sorted(blobs.items(), key=lambda x: (-len(x[1]), x[0])):
        if b in seen:
            where[k] = seen[b]
            continue
        r = next((r for r in free if r[1] - r[0] >= len(b)), None)
        if r is None:
            raise SystemExit("no room for %s (%d bytes), %d left in pieces" % (k, len(b), sum(q[1] - q[0] for q in free)))
        where[k] = seen[b] = r[0]
        r[0] += len(b)
    return where, sum(r[1] - r[0] for r in free)


def merged(ranges):
    out = []
    for a, b in sorted(ranges):
        if out and a <= out[-1][1]:
            out[-1][1] = max(out[-1][1], b)
        else:
            out.append([a, b])
    return out


def empty_shops(img, m, free):
    """Shops 10 and 11 have no entry in the table of item texts ($AC11, 7 shops): the original reads old text as pointers
    and happens to print nothing. The English text there prints garbage and stops, so check the number first.
    m = image offset of address 0 of the module; returns the free ranges without the bytes used."""
    at, old = 0xA765, bytes.fromhex("0AAABD11AC")                               # ASL A; TAX; LDA $AC11,X
    assert img.orig[m + at:m + at + 5] == old
    last = max(free, key=lambda r: r[1] - r[0])
    last[1] -= 24
    a = last[1]
    empty = a + 23
    code = (bytes.fromhex("0AAA" "C90E" "B006" "BD11AC" "4C6AA7")               # CMP #14; BCS +6; LDA $AC11,X; JMP $A76A
            + bytes([0xA9, empty & 0xFF, 0x85, 0xA0, 0xA9, empty >> 8, 0x85, 0xA1, 0x4C, 0x8D, 0xA7, 0]))   # print ""
    assert len(code) == 24
    img.d[m + a:m + a + 24] = code
    img.d[m + at:m + at + 5] = b"\x4C" + a.to_bytes(2, "little") + b"\xEA\xEA"
    return free


def tag_width(texts, gid):
    """Pixels of a speaker tag printed by itself; 0 for a message that is not one."""
    if gid is None or texts[gid][1] is None or not re.search(r"］(?:\{[^}]*\})*$", texts[gid][3]):
        return 0
    return en.width(en.compose(texts[gid][3], texts[gid][1]))


def speakers(iso, name):
    """{message id: id of the speaker tag} of a map program: it prints both by number, LDA #tag / JSR print / LDA #message /
    JSR print (CLA for number 0), so the tag takes room on the first line of the message. (A9 62 is the end of an address
    and a CLA: no table is that long.)"""
    m, base = extract.image(iso, name), extract.MODULES[name][2]
    out = {}
    for f in re.finditer(rb"\x48\xA2\x01\x20\x47\x7F\x68\x0A\xAA\xBD(..)\x85\xA0", m, re.S):
        table = int.from_bytes(f[1], "little") - base
        word = lambda i: "%s_%04X" % (name, int.from_bytes(m[table + 2 * i:table + 2 * i + 2], "little"))
        call = rb"(?:\xA9([^\x62])|\x62)" + re.escape(b"\x20" + (f.start() + base).to_bytes(2, "little"))
        for x in re.finditer(call + rb"(?=" + call + rb")", m, re.S):
            out[word(x[2][0] if x[2] else 0)] = word(x[1][0] if x[1] else 0)
    return out


def build(marker=False, allow_missing=False, out=ROOT / "build/en"):
    iso = original()
    img = Image(iso)
    missing, texts, rows = [], {}, {}
    sub = {}
    for name in extract.MODULES:
        rows[name] = {r["id"]: r for r in extract.strings(iso, name)}
        for gid, (t, ids, jp) in english(name, marker, missing).items():
            texts[gid] = [name, t, ids, jp]
    # what {name:XX} and {call:XXXX} print, to measure lines
    table = img.off("main", 0x84F7)
    for i in range(0x23):
        k = "main_%04X" % int.from_bytes(iso[table + 2 * i:table + 2 * i + 2], "little")
        if k in texts and texts[k][1] is not None:
            sub["{name:%02X}" % i] = texts[k][1]
    final = {}
    tags = {k: v for name in extract.MODULES if name.startswith("map") for k, v in speakers(iso, name).items()}
    for gid, (name, t, ids, jp) in texts.items():
        if t is None:
            for i in ids:
                final[i] = (name, None)
            continue
        local = dict(sub)
        local.update({"{call:%s}" % k[-4:]: v[1] if marker else en.compose(v[3], v[1]) for k, v in texts.items()
                      if v[0] == name and v[1] is not None})
        s = t if marker else en.compose(jp, t)
        hand = t[:1] in ("~", "=")
        final[ids[0]] = (name, s if hand or marker and not name.startswith("scn") else en.layout(
            s, sub=local, used=0 if marker else tag_width(texts, tags.get(gid)), **SHAPE.get(name, {})))
        for i in ids[1:]:
            final[i] = (name, "")
    if missing and not allow_missing:
        raise SystemExit("%d messages without English, e.g. %s" % (len(missing), missing[:5]))
    subs = subtitles(iso)
    pairs = en.train([s for _, s in final.values() if s] + [s for c in subs.values() for _, s in c])
    main_code, left = engine(img, pairs, subs)
    fixed = {k: (final.pop(k)[0], rows[k.split("_")[0]].pop(k)) for k in FIXED}
    report = ["subtitles %d" % left]
    for name in extract.MODULES:
        base = extract.MODULES[name][2]
        blobs = {}
        for i, r in rows[name].items():
            s = final[i][1]
            blobs[i] = (textfmt.encode_jp(r["jp"]) if s is None else en.encode(s, pairs) + b"\0")
            assert len(blobs[i]) < 0x1F0 or not name.startswith("scn"), "%s: %d bytes, the script text window holds 512" % (i, len(blobs[i]))
        if name.startswith("scn"):
            free = [[min(r["at"] for r in rows[name].values()), extract.MODULES[name][1] * 2048]]
        else:
            free = merged([r["at"], r["end"]] for r in rows[name].values())
        if name == "main":
            free[0][0] += len(main_code)
            o = img.off(name, MAIN_CODE)
            assert free[0][0] < free[0][1]
        m0 = img.off(name, base)
        if name == "sys2":
            free = empty_shops(img, m0 - base, free)
        where, left = place(blobs, free)
        for a, b in free:
            img.d[m0 + a - base:m0 + b - base] = bytes(b - a)
        for i, b in blobs.items():
            img.d[m0 + where[i] - base:m0 + where[i] - base + len(b)] = b
        if name == "main":
            img.d[o:o + len(main_code)] = main_code
        for i, r in rows[name].items():
            for kind, at in r["refs"]:
                lo, hi = where[i] & 0xFF, where[i] >> 8
                old = r["at"]
                step = 4 if kind == "imm" else 1
                if kind == "call":              # inside a string that moved: found again below
                    continue
                assert iso[m0 + at] == old & 0xFF and iso[m0 + at + step] == old >> 8, (i, kind, hex(at))
                img.d[m0 + at], img.d[m0 + at + step] = lo, hi
        for k, (mod, r) in fixed.items():
            if mod == name:
                b = FIXED[k]
                assert len(b) == r["end"] - r["at"], (k, len(b), r["end"] - r["at"])
                blobs[k], where[k] = b, r["at"]
                img.d[m0 + r["at"] - base:m0 + r["end"] - base] = b
        # {call:XXXX} tokens carry the original address: turn it into the new one
        for i, b in blobs.items():
            p, end = m0 + where[i] - base, m0 + where[i] - base + len(b) - 1
            while p < end:
                c = img.d[p]
                if c == 1:
                    old = "%s_%02X%02X" % (name, b[p + 2 - (m0 + where[i] - base)], b[p + 1 - (m0 + where[i] - base)])
                    img.d[p + 1], img.d[p + 2] = where[old] & 0xFF, where[old] >> 8
                if c < 0x20:
                    p += 1 + textfmt.CODES[c][1]
                else:
                    p += 2 if 0x81 <= c <= 0x9F or 0xE0 <= c <= 0xEA else 1
        report.append("%s %d" % (name, left))
    gfx.apply(img)
    report += movies.apply(img, assemble)
    cue, changed = disc.build(bytes(img.d), out, iso)
    print("%d messages missing; bytes left: %s" % (len(missing), ", ".join(report)))
    print("wrote %s (%d sectors changed)" % (cue, changed))
    return cue


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("--marker", action="store_true")
    a.add_argument("--allow-missing", action="store_true")
    a.add_argument("--out", default=str(ROOT / "build/en"))
    a = a.parse_args()
    build(a.marker, a.allow_missing, Path(a.out).resolve())
