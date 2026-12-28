"""gfx.py: Japanese text drawn as graphics -> English. apply(img) edits the data track image of tools/build.py.

Small letters: 5x7 pixels, proportional, drawn for this project (SMALL below)."""
import font
SMALL = """
S .###. #.... #.... .##.. ...#. ...#. ###..
t .#. .#. ### .#. .#. .#. ..#
a .... .... .##. ...# .### #..# .###
u .... .... #..# #..# #..# #..# .###
s .... .... .### #... .##. ...# ###.
G .###. #.... #.... #.### #...# #...# .####
o .... .... .##. #..# #..# #..# .##.
l # # # # # # #
d ...# ...# .### #..# #..# #..# .###
h #... #... ###. #..# #..# #..# #..#
i # . # # # # #
e .... .... .##. #..# #### #... .###
I # # # # # # #
m ..... ..... ####. #.#.# #.#.# #.#.# #.#.#
M #...# ##.## #.#.# #.#.# #...# #...# #...#
g .... .... .### #..# #..# .### ...# ###.
c ... ... .## #.. #.. #.. .##
R ###. #..# #..# ###. #.#. #..# #..#
H #..# #..# #..# #### #..# #..# #..#
n .... .... ###. #..# #..# #..# #..#
T ##### ..#.. ..#.. ..#.. ..#.. ..#.. ..#..
p .... .... ###. #..# #..# ###. #... #...
r ... ... #.# ##. #.. #.. #..
"""
FONT = {line.split()[0]: line.split()[1:] for line in SMALL.strip().splitlines()}


def tile_get(d, o):
    return [[sum((d[o + 2 * y + p] >> (7 - x) & 1) << b for b, p in enumerate((0, 1, 16, 17))) for x in range(8)]
            for y in range(8)]


def tile_put(d, o, px):
    for y in range(8):
        for b, p in enumerate((0, 1, 16, 17)):
            d[o + 2 * y + p] = sum((px[y][x] >> b & 1) << (7 - x) for x in range(8))


def small(text, tiles):
    """8 rows of tiles * 8 pixels, 0/1"""
    rows = [[0] * tiles * 8 for _ in range(8)]
    x = 1
    for ch in text:
        g = FONT[ch]
        for y, r in enumerate(g):
            for i, c in enumerate(r):
                if c == "#":
                    rows[y][x + i] = 1
        x += len(g[0]) + 1
    assert x <= tiles * 8 + 1, (text, x)
    return rows


# status screen: (text, map column, map row, first tile, tiles used, tiles of the Japanese label)
STATUS_TILES = 0x13F780       # tile $19C
STATUS_MAP = 0x140300                               # 32 x 28 words, column 0 of row 0
STATUS = [("Status", 3, 0, 0x19C, 4, 5), ("Gold", 13, 7, 0x1A0, 3, 4), ("Shield", 22, 7, 0x1A3, 4, 4),
          ("Items", 2, 12, 0x1A7, 3, 4), ("Magic", 2, 15, 0x1AA, 3, 4),
          ("Rods", 2, 19, 0x1B7, 3, 3), ("Healing", 2, 22, 0x1BA, 4, 4), ("Teleport", 2, 25, 0x1BE, 5, 5)]


def status(img):
    for text, col, row, tile, n, old in STATUS:
        t0 = STATUS_TILES + (tile - 0x19C) * 32
        px = [c for r in tile_get(img.orig, t0) for c in r]
        back, ink = (max(set(px), key=px.count), None)
        ink = max(set(px) - {back}, key=px.count)
        rows = small(text, n)
        for i in range(n):
            tile_put(img.d, t0 + i * 32, [[ink if c else back for c in r[i * 8:i * 8 + 8]] for r in rows])
        at = STATUS_MAP + 2 * (row * 32 + col)
        pal = img.orig[at + 1] & 0xF0
        assert img.orig[at] | img.orig[at + 1] << 8 == {0: 0xD19C, 7: 0xD1A4 if col == 13 else 0xD1A1, 12: 0xD1A6,
                                                        15: 0xD1A9, 19: 0xD1B7, 22: 0xD1BA, 25: 0xD1BE}[row]
        blank = b"\x92\xD1" if row < 19 else b"\xB1\xD1"
        for i in range(old):
            img.d[at + 2 * i:at + 2 * i + 2] = (tile + i | pal << 8).to_bytes(2, "little") if i < n else blank


# loading picture in the boot program: map 32 cells wide, the text is its first two rows, cells 0-15, then a heart
BANNER_MAP, BANNER_TILES = 0x14E8, 0x17BC           # disc offsets; first tile = $700
BANNER = "Just a moment"


def banner(img):
    """white letters with the blue edge of the original (colours 15 and 5) in the 28 tiles of its letters"""
    cells = [img.orig[BANNER_MAP + 64 * r + 2 * c] for r in range(2) for c in range(16)]        # low bytes of $07xx
    tiles = sorted(set(cells))
    assert len(tiles) == 28 and all(img.orig[BANNER_MAP + 64 * r + 2 * c + 1] == 7 for r in range(2) for c in range(16))
    px = [[0] * 112 for _ in range(16)]
    x = 110 - sum(font.WIDTH[c] + 1 for c in BANNER)
    assert x > 0
    ink = set()
    for ch in BANNER:
        for r, row in font.GLYPHS[ch][1].items():
            ink |= {(r + 2, x + i) for i, c in enumerate(row) if c == "#"}
        x += font.WIDTH[ch] + 1
    for y, x in ink:
        for a in (-1, 0, 1):
            for b in (-1, 0, 1):
                px[y + a][x + b] = 5
    for y, x in ink:
        px[y][x] = 15
    for r in range(2):
        for c in range(16):
            t = tiles[14 * r + c - 2] if c > 1 else 0
            img.d[BANNER_MAP + 64 * r + 2 * c] = t
            if t:
                tile_put(img.d, BANNER_TILES + 32 * t, [row[8 * c - 16:8 * c - 8] for row in px[8 * r:8 * r + 8]])


def apply(img):
    status(img)
    banner(img)
