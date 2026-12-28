"""movies.py: English for the opening and the ending: subtitles (text/en/movies.tsv), text card, staff roll.

apply(img, assemble) is called by tools/build.py. Each program gets an 8 KB image (tools/asm/movie.s + data) in free
sectors, a stub that loads it to RAM bank $85, and stubs around its scene loader and its sprite routine.
The times of the scenes come from tools/lua/movietime.lua runs on the original."""
import struct
from pathlib import Path

import font

ROOT = Path(__file__).resolve().parents[1]
FPS = 59.82
BANK, SECTOR, WIDTH = 0x85, 0xB38, 224

# program: (sector, free code address, {patch address: original bytes}, scene loader, sprite routine)
# parts: (track, frame the CD call came back, [first and last frame of each scene]); scenes count down to 1 in $14
PROGRAMS = {
    "opening": (0x1A, 0x5200, 0x400A, 0x4FFC, 0x4203, 0x4440, 0x4225, 0x4C7D, 0x4CA0, [
        (3, 4132, [(4159, 4628), (4656, 5337), (5370, 5786), (5835, 6253), (6313, 6935), (6970, 7590), (7678, 8420),
                   (8455, 9282), (9304, 11865)]),
        (4, 12034, [(12059, 12779), (12804, 13486), (13541, 14239), (14301, 14887), (14964, 15605), (15639, 16069),
                    (16109, 16360), (16391, 16610), (16672, 17795)]),
        (5, 17922, [(17965, 18806), (18842, 24264), (24300, 26000)])]),
    "ending": (0xE3, 0x5100, 0x400A, 0x4EE5, 0x4174, 0x4289, 0x4192, 0x4B1C, 0x4B3F, [
        (18, 1178, [(1264, 2729), (2768, 3027), (3082, 3849), (3925, 5048), (5086, 5425), (5465, 5806), (5850, 6309)]),
        (19, 6560, [(6646, 7203), (7233, 7634), (7673, 7892), (7927, 8297), (8338, 8627), (8673, 9015)]),
        (20, 9300, [(9383, 10139), (10183, 10435), (10520, 12061), (12110, 12408), (12447, 12790), (12837, 13116),
                    (13162, 13411), (13450, 13852), (13906, 15235)]),
        (21, 15516, [(15537, 16736), (16765, 17674), (17703, 19844), (19872, 20991), (21014, 23445), (23492, 23891),
                     (23917, 24316), (24355, 24921), (24960, 25600), (25640, 26300), (26340, 28000)])]),
}
NARROW = {(4, 9), (4, 8), (5, 2)}                   # scenes 256 pixels wide, all others 320: (track, scenes left)
# scenes whose own sprites leave no room in the lines of the text (tools/lua/slots.lua; the machine shows 16 of 16 pixels a
# line): the text goes in the map, in the black strip below the picture. (track, scenes left): map row
STRIP = {(4, 4): 25, (4, 3): 25, (18, 5): 25, (18, 4): 25, (18, 1): 25, (20, 6): 25, (20, 4): 56,
         (20, 3): 25}
# scene (20, 4) shows map row 52 in the bar above the picture and in the one below: the text would appear twice. Its lower
# bar (line 224, x 0, y $01A0) gets the empty row 56 instead.
BAR = 0xD4EFF, bytes.fromhex("E00000A00180"), bytes.fromhex("E00000C00180")
TIGHT = {(3, 3): 0x7C}                  # VRAM high byte where $7800-$7EFF is taken: one line only

HEAD, NAME, WHO = 7, 15, 6              # colours of the staff roll


def wipe(col, row, w, h, tile=0x7FF):
    return struct.pack("<5BH", 1, col, row, w, h, tile)


def words(text, colour, col, row, w, pal, tile, ground=0, pen=0):
    assert width(text) + pen <= w * 8, (text, width(text) + pen, w * 8)
    return struct.pack("<6BHBB", 2, ground, col, row, w, pal << 4, tile, colour, pen) + text.encode() + b"\0"


def page(rows, w, pal, first, ground=0):
    """rows: (text, colour, column, map row) -> card lines, tiles from `first` up"""
    out = b""
    for text, colour, col, row in rows:
        n = min(w[1] - col, (width(text) + 7) // 8)
        out += words(text, colour, col, row, n, pal, first, ground)
        first += 2 * n
    assert first <= 0x780
    return out


def sprite_rows(rows, vram, n):
    """rows: (text, colour, pen, row of 16 pixels) for blocks of four 32x64 sprites, n rows; the rest are emptied"""
    out = b""
    rows = [("", 0, 0, r) for r in range(n) if r not in [x[3] for x in rows]] + rows
    for text, colour, pen, r in rows:
        assert width(text) + pen <= 128, text
        out += struct.pack("<BHBBB", 3, vram + r // 4 * 0x800 + r % 4 * 0x80, 4, colour, pen) + text.encode() + b"\0"
    return out


def width(text):
    return sum(font.WIDTH[c] for c in text)


def centre(text, col, row, pal, tile):
    w = (width(text) + 15) // 8
    left = (320 - width(text)) // 2
    return words(text, 1, left // 8, row, min(w, 40 - left // 8), pal, tile, pen=left % 8)


CARDS = {
    (3, 1): wipe(0, 5, 40, 13) + b"".join(
        centre(t, 0, 6 + 3 * i, i, 0x300 + 0x50 * i) for i, t in enumerate((
            "This is a story", "of a girl in love for the very first time,",
            "whose heart grows through an adventure of love and dreams:", "a grand, spectacular fantasy."))),
    (21, 11): wipe(22, 1, 18, 25) + page([
        ("Cast", HEAD, 22, 3),
        ("Fray", WHO, 22, 6), ("Yumiko Shibata", NAME, 28, 6), ("Mil", WHO, 22, 8), ("Toru Furuya", NAME, 28, 8),
        ("Isaac", WHO, 22, 10), ("Ichiro Nagai", NAME, 28, 10), ("Millie", WHO, 22, 12), ("Aya Hisakawa", NAME, 28, 12),
        ("Cooperation", HEAD, 22, 15), ("Aoni Production", NAME, 28, 17)], (22, 40), 8, 0x400),
    (21, 10): wipe(1, 5, 20, 17) + page([
        ("Planning", HEAD, 1, 2), ("Hitoshi Suenaga", NAME, 3, 4), ("Katsumi Ito", NAME, 3, 6),
        ("Original Concept", HEAD, 1, 8), ("Hideyuki Yanagishima", NAME, 3, 10),
        ("Original Scenario", HEAD, 1, 12), ("Yasuhiko Nakatsu", NAME, 3, 14),
        ("Character Design & Image Art", HEAD, 1, 16), ("Kokomahi", NAME, 3, 18)], (1, 21), 4, 0x400),
    (21, 9): wipe(22, 1, 16, 25, 0x3100) + sprite_rows([
        ("Game Design", HEAD, 0, 1), ("Yasuhiko Nakatsu", NAME, 16, 2), ("Hitoshi Suenaga", NAME, 16, 3),
        ("Main Program", HEAD, 0, 4), ("Katsumi Ito", NAME, 16, 5), ("Sub Program", HEAD, 0, 6), ("Go Tanaka", NAME, 16, 7),
        ("Visual Design", HEAD, 0, 8), ("Yasumitsu Okuda", NAME, 16, 9)], 0x3000, 12) + page([
        ("Music", HEAD, 22, 2), ("Tadahiro Nitta", NAME, 29, 2), ("Voice Editing", HEAD, 22, 4),
        ("Yasufumi Fukuda", NAME, 29, 6), ("Scenario", HEAD, 22, 8), ("Masato Izumi", NAME, 29, 8),
        ("Visuals", HEAD, 22, 10), ("Hitoshi Suenaga", NAME, 29, 10), ("Kenzo Furuya", NAME, 29, 12),
        ("Yasumitsu Okuda", NAME, 29, 14), ("Map Design", HEAD, 22, 16), ("Hitoshi Suenaga", NAME, 29, 18)],
        (22, 40), 3, 0x500, 0xFF),
    (21, 8): wipe(1, 8, 18, 11, 0x4100) + page([
        ("Publicity and Sales", HEAD, 1, 8), ("Etsuko Higuchi", NAME, 5, 10), ("Hideaki Ito", NAME, 5, 12),
        ("Manual Design", HEAD, 1, 15), ("Motohiro Kozuka", NAME, 5, 17)], (1, 19), 4, 0x400, 0xFF),
    (21, 7): wipe(22, 7, 16, 13, 0x4100) + sprite_rows([
        ("Produced by", HEAD, 32, 1), ("Micro Cabin Co., Ltd.", NAME, 8, 2)], 0x3000, 4) + page([
        ("Special Thanks", HEAD, 22, 7), ("Toshihide Saito", NAME, 25, 9), ("Koji Yamada", NAME, 25, 11),
        ("Yasuhiro Jinnouchi", NAME, 25, 13), ("Executive Producer", HEAD, 22, 16), ("Hitoshi Deguchi", NAME, 25, 18)],
        (22, 40), 4, 0x500, 0xFF),
}
# sprite lists of the two scenes: disc offset, entries, y of the list on screen (+64), blocks of four 32x64 sprites, their y,
# palette. The entries that are not needed go above the picture.
LISTS = [(0xEA0EB, 19, 96, 3, 8, 0), (0xEF478, 6, 144, 1, 72, 1)]


def cues():
    """{track: [(start, end, [line, line])]}"""
    out = {}
    for n, line in enumerate((ROOT / "text/en/movies.tsv").read_text(encoding="utf-8").splitlines(), 1):
        if not line or line[0] == "#":
            continue
        track, a, b, text = line.split("\t")
        a, b = float(a), float(b)
        ws, rows = text.split(), [text]
        if width(text) > WIDTH - 4:     # two lines of about the same width: few sprites side by side
            rows = min(([" ".join(ws[:i]), " ".join(ws[i:])] for i in range(1, len(ws))), key=lambda r: max(map(width, r)))
        assert max(map(width, rows)) <= WIDTH - 4, "movies.tsv:%d: %s" % (n, rows)
        got = out.setdefault(int(track), [])
        assert a < b and (not got or got[-1][1] <= a), "movies.tsv:%d: times" % n
        got.append((a, b, rows))
    return out


def subtitles(track, start, end, subs, tight):
    """entries for one scene, frames counted from its start (start, end: frames after the track started)"""
    out, last = [], None
    for a, b, rows in subs:
        a, b = a * FPS, b * FPS
        if min(b, end) - max(a, start) < 50:        # the rest of it is in the scene before or after
            continue
        if tight:                       # one line at a time
            step = (b - a) / len(rows)
            parts = [(a + i * step, [r]) for i, r in enumerate(rows)]
        else:
            parts = [(a, rows if len(rows) == 2 else ["", rows[0]])]
        if last is not None and a - last > 12:
            out.append((last - start, ["", ""]))
        for t, r in parts:
            out.append((max(1, t - start), r))
        last = b
    if last is not None and last < end:
        out.append((last - start, ["", ""]))
    data = b""
    for t, rows in out:
        data += struct.pack("<H", round(t))
        for r in (rows + [""])[:2]:
            data += bytes([(WIDTH - width(r)) // 2]) + r.encode("ascii") + b"\0"
    return data + b"\xFF\xFF"


def image(name, assemble, subs):
    code, sym = assemble(ROOT / "tools/asm/movie.s")
    code = bytearray(code[:sym["scenes"] - 0xC000].ljust(0x2000, b"\0"))
    w, rows = font.tables()
    for label, data in (("widths", w), ("font", rows)):
        o = sym[label] - 0xC000
        code[o:o + len(data)] = data
    parts = PROGRAMS[name][-1]
    keys = [(i, track, call, len(sc) - k, span) for i, (track, call, sc) in enumerate(parts) for k, span in enumerate(sc)]
    p = sym["scenes"] + 3 * len(keys) + 1
    table, body = b"", b""
    for part, track, call, left, (first, last) in keys:
        k = (track, left)
        b = subtitles(track, first - call, last - call, subs.get(track, []), k in TIGHT)
        card = CARDS.get(k, b"") + b"\0"
        table += struct.pack("<BH", part << 4 | left, p)
        cards = p + 7 + len(b)
        head = struct.pack("<BBBHH", 48 if k in NARROW else 80, TIGHT.get(k, 0x78), 1 if k in TIGHT else 2,
                           STRIP[k] * 64 + 6 if k in STRIP else 0, cards)
        body += head + b + card
        p += len(head + b + card)
    data = table + b"\xFF" + body
    o = sym["scenes"] - 0xC000
    assert o + len(data) <= 0x2000, "%s: %d bytes too many" % (name, o + len(data) - 0x2000)
    code[o:o + len(data)] = data
    return bytes(code), 0x2000 - o - len(data)


def sprite_lists(img):
    for at, n, y0, blocks, y, pal in LISTS:
        old = img.orig[at:at + 1 + 8 * n]
        assert old[0] == n and old[7] == 1 or old[8] == 1, hex(at)
        new = bytes([n])
        for i in range(n):
            if i < 4 * blocks:
                b, c = divmod(i, 4)
                new += struct.pack("<hhHH", y + 64 + 64 * b - y0, 32 * c, 0x180 + 16 * i, 0x3180 | pal)
            else:
                new += struct.pack("<hhHH", -y0, 0, 0x180, 0x0180 | pal)
        img.d[at:at + len(new)] = new


def apply(img, assemble):
    subs = cues()
    left = []
    for i, (name, prog) in enumerate(PROGRAMS.items()):
        sector, free, init, init_fn, scene, scene_fn, spr, spr_fn, first, _ = prog
        code, n = image(name, assemble, subs)
        left.append("%s %d" % (name, n))
        at = (SECTOR + 4 * i) * 2048
        assert not any(img.orig[at:at + 0x2000])
        img.d[at:at + 0x2000] = code
        base = sector * 2048 - 0x4000
        w = lambda a: a.to_bytes(2, "little")
        s = SECTOR + 4 * i
        load = (b"\x20" + w(init_fn) + bytes.fromhex("430848")                         # JSR; TMA #8; PHA
                + bytes([0xA9, BANK, 0x85, 0xFA, 0x64, 0xFC, 0xA9, s >> 8, 0x85, 0xFD, 0xA9, s & 0xFF, 0x85, 0xFE,
                         0xA9, 3, 0x85, 0xFF, 0xA9, 4, 0x85, 0xF8, 0x64, 0xF9])
                + bytes.fromhex("2009E0" "C900" "D0E1" "68" "5308" "60"))              # CD_READ, again on an error
        assert load[6 + 24 + 5] == 0xD0 and 6 + 24 + 7 - 31 == 6
        a_scene = free + len(load)
        call = b"\x20" + w(scene_fn) + bytes.fromhex("A201" "8005")                    # LDX #1; BRA common
        a_spr = a_scene + len(call)
        call += b"\x20" + w(spr_fn) + bytes.fromhex("A200")
        call += bytes.fromhex("434048" "A9%02X" "5340" "2000C0" "68" "5340" "60" % BANK)
        stub = load + call
        o = base + free
        assert not any(img.orig[o - 16:o + len(stub)]) and free + len(stub) <= 0x5800
        img.d[o:o + len(stub)] = stub
        for at, fn, new in ((init, init_fn, free), (scene, scene_fn, a_scene), (spr, spr_fn, a_spr)):
            assert img.orig[base + at:base + at + 3] == b"\x20" + w(fn), hex(at)
            img.d[base + at + 1:base + at + 3] = w(new)
        assert img.orig[base + first - 1:base + first + 4] == bytes.fromhex("A9008D7231"), hex(first)
        img.d[base + first] = 0x38                                                     # 14 sprites are ours
    sprite_lists(img)
    at, old, new = BAR
    assert img.orig[at:at + len(old)] == old
    img.d[at:at + len(old)] = new
    return left
