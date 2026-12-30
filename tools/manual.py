"""manual.py: the instruction manual in English, set over the scans in manual/ -> dist/fray-cd-manual-en.pdf

usage: python3.14 tools/manual.py [PAGE ...]    (page names below, e.g. p6; no names: all pages and the PDF)
Pages also go to work/man/out/NAME.jpg. Coordinates: half a scan (one page) = 1500 x 1524 units.
Stops when a text does not fit its box. The PDF pages are pictures with the text behind them, so it can be searched."""
import sys
from functools import lru_cache
from pathlib import Path

from PIL import Image, ImageDraw, ImageFilter, ImageFont

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "work/man/out"
S = 2860 / 1500             # scan pixels per unit
INK, PAPER = 16, 255


def px(*v):
    return tuple(round(a * S) for a in v)


@lru_cache(None)
def font(size, bold):
    return ImageFont.truetype(ROOT / ("tools/fonts/MPLUS1p-%s.ttf" % ("Bold" if bold else "Regular")), round(size * S))


def scan(name, side):
    im = Image.open(ROOT / ("manual/%s.jpg" % name))
    return im.crop((0, 0, 2860, im.height) if side == "L" else (im.width - 2860, 0, im.width, im.height))


class Page:
    def __init__(self, name, spread, side):
        self.name, self.said = name, []
        im = scan(spread, side)
        if spread == "covers":
            self.im = im.convert("RGB").point([min(255, round(v * 1.2)) for v in range(256)] * 3)
            self.crop = (20, 24, 1490, 1494) if side == "L" else (8, 24, 1478, 1494)
        else:           # grey paper -> white, ink -> black: this also drops the print that shines through
            self.im = im.convert("L").point([max(0, min(255, round((v - 40) * 255 / 137))) for v in range(256)])
            a, b = (62, 1468) if side == "L" else (46, 1440)
            edge = {"p8": 82, "p9": 60, "p11": 70, "p12": 76, "p13": 61, "p15": 64, "p17": 82}.get(name, a)
            self.clear(0, 0, edge, 1524)            # edges of the sheets below, shadow of the fold
            self.crop = (a - 35, 40, a + 1415, 1490)
            for r in ((0, 0, a, 1524), (b, 0, 1500, 1524), (0, 0, 1500, 70), (0, 1450, 1500, 1524)):
                self.clear(*r)
        self.draw = ImageDraw.Draw(self.im)

    def clear(self, x0, y0, x1, y1, fill=PAPER):
        self.im.paste(fill if self.im.mode == "L" else (fill,) * 3, px(x0, y0, x1, y1))

    def text(self, x, y, w, h, s, size=31, bold=False, align="l", lead=1.32, fill=INK, halo=0, mid=False):
        """s in the box (x, y, w, h), wrapped; "\\n" starts a line. Returns the bottom."""
        f, rows = font(size, bold), []
        for para in s.split("\n"):
            row = ""
            for word in para.split(" "):
                if row and f.getlength(row + " " + word) > w * S:
                    rows.append(row)
                    row = word
                else:
                    row = row + " " + word if row else word
            rows.append(row)
        step = size * lead
        need = step * len(rows)
        wide = max(f.getlength(r) for r in rows) / S
        assert need <= h + 1 and wide <= w + 1, "%s: %dx%d in a box of %dx%d: %s" % (self.name, wide, need, w, h, s[:50])
        if mid:
            y += (h - need) / 2
        for i, r in enumerate(rows):
            dx = {"l": 0, "c": .5, "r": 1}[align] * (w - f.getlength(r) / S)
            at = px(x + dx, y + step * (i + .5) + size * .36)
            self.draw.text(at, r, font=f, fill=fill, anchor="ls", stroke_width=round(halo * S), stroke_fill=PAPER)
            if r:
                self.said.append((x + dx, y + step * (i + .5) + size * .36, size, f.getlength(r) / S, r))
        return y + need

    def star(self, x, y, s, w=1340):
        """page heading over its rule"""
        self.text(x, y, w, 70, "★%s★" % s, 50, True, lead=1.3)

    def sub(self, x, y, s, w=900):
        self.text(x, y, w, 50, "●" + s, 36, True)

    def head(self, x, y, w, s, size=33):
        self.text(x, y, w, 48, "◇%s◇" % s, size, True, "c")

    def rows(self, x, x2, y, right, bottom, items, size=30, gap=9):
        """numbered explanations: label at x, text at x2"""
        for n, (label, s) in enumerate(items):
            self.text(x, y, x2 - x - 12, 50, "①②③④⑤⑥⑦⑧"[n] + label, size, lead=1.3)
            y = self.text(x2, y, right - x2, bottom - y, s, size, lead=1.3) + gap

    def table(self, xs, ys, items, size=30):
        """xs: left of the names, line, right; ys: the lines"""
        a, m, b = xs
        for (name, s), y0, y1 in zip(items, ys, ys[1:]):
            self.clear(a + 6, y0 + 8, m - 6, y1 - 8)
            self.clear(m + 8, y0 + 8, b - 8, y1 - 8)
            self.text(a + 6, y0 + 6, m - a - 12, y1 - y0 - 12, name, size, align="c", mid=True)
            self.text(m + 22, y0 + 6, b - m - 34, y1 - y0 - 12, s, size, mid=True)


def back():
    p = Page("back", "covers", "L")
    paper = p.im.crop(px(990, 1130, 1492, 1290))        # clean paper above the address
    mark = p.im.crop(px(994, 1334, 1066, 1408))
    p.im.paste(paper, px(990, 1332)[:2])
    p.im.paste(mark, px(994, 1334)[:2])
    purple, ink = (92, 48, 140), (28, 26, 34)
    p.text(1076, 1330, 408, 84, "MICRO CABIN®", 48, True, fill=purple, mid=True)
    p.text(1000, 1410, 480, 38, "Micro Cabin Co., Ltd.", 23, fill=ink)
    p.text(1000, 1440, 486, 38, "2-9-12 Yasujima, Yokkaichi, Mie 510   TEL. 0593(51)6482", 17.4, fill=ink)
    return p


def front():
    p = Page("front", "covers", "R")
    ox, oy = 4350 - 2861, 2500                          # the zone around the subtitle, in scan pixels

    def cut(x0, y0, x1, y1):
        return p.im.crop((ox + x0, oy + y0, ox + x1, oy + y1))
    left = cut(-112, 74, 74, 222)                       # picture, red frame (it climbs to the right) and paper
    red = cut(940, 76, 1070, 200)
    soft = Image.new("L", left.size, 255)               # top edge fades into the picture
    for i in range(12):
        soft.paste(i * 21, (0, i, left.width, i + 1))
    p.im.paste(left, (ox + 495, oy + 68), soft)
    for x in (682, 812):
        p.im.paste(red, (ox + x, oy + 76))
    f = ImageFont.truetype(ROOT / "tools/fonts/MPLUS1p-Bold.ttf", 152)
    m = Image.new("L", (800, 220), 0)
    ImageDraw.Draw(m).text((10, 160), "Gaiden～", font=f, fill=255, anchor="ls", stroke_width=2, stroke_fill=255)
    m = m.resize((round(m.width * .82), m.height), Image.LANCZOS).filter(ImageFilter.GaussianBlur(.8))
    p.im.paste((30, 62, 142), (ox + 510, oy + 200 - 160 - 2), m)
    p.said.append((840, 1412, 66, 420, "IN MAGICAL ADVENTURE FRAY CD ~Xak Gaiden~"))
    return p


def p0():
    p = Page("p0", "p0-1", "L")
    sup, old = p.im.crop(px(668, 1160, 1032, 1212)), p.im.crop(px(330, 1216, 698, 1258))
    p.clear(142, 132, 1406, 1128)
    p.clear(216, 1152, 1320, 1304)
    p.clear(120, 1410, 1115, 1449)
    x, w = 178, 1200
    y = p.text(x, 152, w, 90, "Thank you very much for buying a Micro Cabin game. Before use, please read this instruction "
               "manual carefully and use the game correctly.", 28)
    y = p.text(x, y + 14, w, 60, "Notes on Using Super CD-ROM² Software", 40, lead=1.4)
    for n, s in zip("①②③④", (
            "For how to connect and operate the PC Engine, CD-ROM² and other hardware, be sure to read the manual "
            "supplied with each device.",
            "CD-ROM discs have a front and a back. Always load the disc with the side printed with the game title facing up.",
            "Do not open the lid of the CD-ROM² player or shake the CD-ROM² unit during play. The game may not run properly, "
            "and the unit or the software may be damaged.",
            "Do not play CD-ROM² discs in a music CD player. The computer data may harm audio equipment.")):
        p.text(x + 20, y + 6, 40, 40, n, 28)
        y = p.text(x + 58, y + 6, w - 58, 160, s, 28)
    y = p.text(x, y + 24, w, 60, "Health Notes", 40, lead=1.4)
    y = p.text(x + 20, y + 4, w - 20, 160, "As far as possible, avoid playing when you are tired, and sit as far from the TV screen as you can. "
               "When playing for a long time, for your health take a break of 10 to 15 minutes every hour.", 28)
    p.text(x + 20, y + 8, w - 20, 1128 - y, "In very rare cases, strong light or flashing light has been reported to cause "
           "temporary muscle spasms, loss of consciousness and similar symptoms. Anyone who has had such symptoms must consult "
           "a doctor before playing video games. If such symptoms occur during play, stop playing and consult a doctor.", 28)
    a = "This CD-ROM² disc is only for the"
    b = "Please note that it does not run on the earlier"
    p.text(228, 1156, 520, 46, a, 30)
    p.im.paste(sup, px(238 + font(30, False).getlength(a) / S, 1155)[:2])
    p.text(228 + font(30, False).getlength(a) / S + 376, 1173, 30, 46, ".", 30)
    p.text(228, 1205, 740, 46, b, 30)
    p.im.paste(old, px(238 + font(30, False).getlength(b) / S, 1207)[:2])
    p.text(228 + font(30, False).getlength(b) / S + 380, 1214, 30, 46, ".", 30)
    for s, y, name in ((a, 1186, "SUPER CD-ROM²"), (b, 1235, "CD-ROM² SYSTEM")):         # the logos, for the hidden text
        p.said.append((238 + font(30, False).getlength(s) / S, y, 30, 360, name))
    p.text(228, 1254, 1080, 46, "A SUPER SYSTEM CARD is required to run it.", 30)
    p.text(130, 1410, 1250, 40, "* If the product is defective through our fault, we will replace it with a new one.", 27)
    return p


def p1():
    p = Page("p1", "p0-1", "R")
    p.clear(46, 112, 1440, 345)
    p.text(66, 118, 1360, 230, "Thank you very much for buying\n“FRAY CD ~Xak Gaiden~” for the PC Engine.\n"
           "Reading this instruction manual before you start\nwill make the game even more fun to play.", 36, True, lead=1.45)
    # the emblem behind the text: the printed one has letters over it, so take the clean one from the back cover
    # (only between the lines 552 and 950: above and below, the print has no letters)
    p.clear(200, 552, 1270, 950)
    em = scan("covers", "L").crop(px(500, 338, 960, 1092)).convert("L")
    em = em.point([max(0, min(255, round((v - 20) * 255 / 162))) for v in range(256)])
    shape = [(62, 6), (185, 100), (235, 108), (290, 100), (382, 6), (394, 90), (384, 165), (420, 190), (456, 250), (430, 290),
             (456, 420), (455, 520), (400, 590), (250, 640), (246, 750), (226, 750), (222, 640), (80, 590), (4, 520), (4, 420),
             (30, 290), (4, 250), (40, 190), (78, 165), (56, 90)]
    mask = Image.new("L", em.size, 0)
    ImageDraw.Draw(mask).polygon([px(*q) for q in shape], fill=255)
    em = em.point([80 + v * 175 // 255 for v in range(256)])
    size = px(460 * .85, 754 * .85)
    mid = 0, px(552 - 392)[0], size[0], px(950 - 392)[0]
    p.im.paste(em.resize(size, Image.LANCZOS).crop(mid), px(732 - 230 * .85, 552)[:2], mask.resize(size).crop(mid))
    p.text(200, 556, 1070, 420, "“FRAY CD ~Xak Gaiden~” is\na comical fantasy action game.\nYou become Fray, a girl who uses magic,\n"
           "and set out for lands where fearsome monsters live.\nCome on, there’s no time to dawdle!\n"
           "Be brave and leap into the world of “FRAY”\nthat lies before you!", 36, align="c", lead=1.6, halo=4)
    p.clear(600, 1062, 877, 1108)
    p.text(565, 1058, 347, 54, "★Contents★", 38, align="c")
    p.clear(92, 1122, 726, 1310)
    p.clear(748, 1122, 1392, 1310)
    for x, w, rows in ((100, 595, (("Story", 2), ("Controls", 3), ("Screens", 4))),
                       (768, 615, (("Main Characters", 8), ("How to Play", 10), ("Items", 12)))):
        for i, (s, n) in enumerate(rows):
            y = 1126 + 64 * i
            p.text(x, y, w, 52, s, 38)
            p.text(x, y, w, 52, "P%d" % n, 38, align="r")
            a = x + font(38, False).getlength(s) / S + 14
            b = x + w - font(38, False).getlength("P%d" % n) / S - 14
            while a < b:
                p.draw.ellipse(px(a, y + 30, a + 3.4, y + 33.4), fill=INK)
                a += 14
    return p


def p2():
    p = Page("p2", "p2-3", "L")
    p.clear(62, 70, 520, 140)
    p.star(76, 72, "Story")
    p.clear(62, 160, 1468, 1330)
    y = 166
    for gap, s in (
            (0, "In the year 753 of the holy calendar, evil was creeping up on the world of Xak."),
            (0, "The demon Badu, sealed away 250 years before by Duel, the God of War, was showing signs of coming back."),
            (0, "To crush Badu’s wicked ambition, a hero who carried the blood of Duel stood up."),
            (30, "His name was Latok Kart."),
            (30, "After overcoming many hardships, Latok finally defeated Badu..."),
            (30, "Three years later—"),
            (30, "Peace had returned to the world of Xak, and the days passed gently."),
            (30, "Spring. At the magic academy here in Milseia, the time had come once again for many young people to leave "
                 "the nest as magic users."),
            (0, "Freya Jerbain was one of them."),
            (0, "Fray had fallen in love with the hero Latok while he was on his way to defeat Badu, and for his sake she "
                "had made up her mind to train as a magic warrior."),
            (0, "“I want to travel with my beloved Latok.”"),
            (0, "With that burning wish in her heart, she endured long, hard days of training—"),
            (0, "And now Fray’s stormy adventure is about to begin...")):
        y = p.text(78, y + gap, 1350, 1335 - y - gap, s, 35, lead=1.45)
    return p


def p3():
    p = Page("p3", "p2-3", "R")
    for r in ((46, 80, 430, 148), (46, 176, 455, 226), (97, 246, 295, 290), (46, 303, 428, 340), (428, 316, 444, 338),
              (97, 386, 398, 425), (46, 440, 392, 478), (97, 524, 315, 561), (46, 577, 430, 686), (1088, 243, 1250, 285),
              (1049, 300, 1410, 334), (1242, 286, 1410, 304), (918, 522, 1080, 558), (878, 576, 1420, 820), (46, 838, 805, 888),
              (97, 926, 296, 965), (46, 981, 422, 1054), (97, 1196, 390, 1233), (46, 1250, 458, 1357), (1070, 920, 1230, 955),
              (1027, 973, 1405, 1044), (1070, 1196, 1230, 1231), (1027, 1249, 1400, 1320)):
        p.clear(*r)
    p.star(60, 84, "Controls")
    p.sub(60, 176, "Controls on the Normal Screen")

    def item(x, y, label, tx, ty, w, h, s):
        p.text(x, y, 330, 44, label, 32)
        p.text(tx, ty, w, h, s, 27, lead=1.27)
    item(102, 247, "Directional Pad", 61, 303, 360, 40, "Moves Fray.")
    item(102, 385, "SELECT Button", 61, 438, 330, 40, "Opens the window.")
    item(102, 523, "RUN Button", 61, 577, 400, 110, "Switches between rods without opening the window.")
    item(1093, 243, "Button I", 1052, 301, 380, 40, "Fray jumps.")
    item(923, 520, "Button II", 883, 575, 540, 245, "Attacks enemies with the rod. Hold the button down to raise the Force Meter. "
         "When the meter is full, Scroll Magic is used automatically.\nIf you have no Scroll Magic, it becomes a Force Shot attack.")
    p.sub(60, 838, "Controls on the Window and Shop Screens")
    item(102, 925, "Directional Pad", 61, 981, 340, 74, "Moves the cursor.")
    item(102, 1195, "SELECT Button", 61, 1249, 400, 110, "Cancels the item you chose, and closes the window.")
    item(1075, 918, "Button II", 1031, 973, 390, 74, "Cancels the item you chose.")
    item(1075, 1194, "Button I", 1031, 1248, 390, 74, "Confirms the item you chose.")
    return p


LIFE = ("Fray’s health. It drops when she touches enemy shots, enemies, traps or some kinds of terrain. When it reaches 0, "
        "the game is over.")
FORCE = "Shows how much power you have built up. You need it to use Force Shots and Scroll Magic."
FIELD = "The field where Fray moves around."


def p4():
    p = Page("p4", "p4-5", "L")
    p.clear(80, 88, 470, 153)
    p.clear(80, 193, 320, 243)
    p.clear(62, 808, 1468, 1372)
    p.star(92, 90, "Screens")
    p.sub(92, 194, "Normal Screen")
    p.rows(92, 385, 808, 1448, 1385, (
        ("Game Field", FIELD),
        ("Face Meter", "Fray’s expression changes with her condition."),
        ("Rods", "The rods you have. The one at the top is the one equipped now."),
        ("Scroll Magic", "The scrolls that will be used next, up to three, in order from the top."),
        ("Gold", "The money you have now."), ("Life Meter", LIFE), ("Force Meter", FORCE)))
    return p


def p5():
    p = Page("p5", "p4-5", "R")
    p.clear(55, 188, 290, 240)
    p.clear(46, 808, 1440, 1222)
    p.sub(66, 191, "Boss Screen")
    p.rows(64, 357, 808, 1420, 1385, (
        ("Game Field", FIELD), ("Life Meter", LIFE), ("Force Meter", FORCE),
        ("Rod", "The rod equipped now. You can switch with the RUN button."),
        ("Scroll Magic", "The scroll that will be used next.")))
    return p


def p6():
    p = Page("p6", "p6-7", "L")
    p.clear(100, 183, 460, 234)
    p.clear(62, 800, 1468, 1364)
    p.sub(110, 186, "Window Screen")
    # the words of the printed screenshot, replaced by the same places of the English one (docs/media/manual_status.png)
    shot = Image.open(ROOT / "docs/media/manual_status.png").convert("L")
    p.clear(736, 313, 762, 316, 40)                     # an accent of the old message that touches the white line
    light, dark, black =(960, 482), (800, 612), (930, 316)      # empty places of the print, to cover the old words with
    for cover, (fx, fy), (x0, y0, x1, y1), ink in (
            ((474, 257, 624, 281), light, (17, 11, 58, 16), 20), ((686, 314, 930, 349), black, (90, 33, 230, 47), 255),
            ((716, 384, 820, 413), light, (100, 62, 128, 74), 20), ((914, 385, 1020, 413), light, (174, 62, 206, 74), 20),
            ((468, 483, 572, 511), light, (16, 102, 44, 113), 20), ((468, 540, 572, 569), light, (16, 126, 44, 138), 20),
            ((468, 619, 550, 649), dark, (16, 158, 44, 170), 245), ((470, 677, 572, 707), dark, (16, 182, 52, 194), 245),
            ((468, 737, 594, 765), dark, (16, 206, 58, 218), 245)):
        a, b, c, d = cover
        for x in range(a, c, 100):
            w = min(100, c - x)
            p.im.paste(p.im.crop(px(fx, fy, fx + w, fy + d - b)), px(x, b)[:2])
        box = px(424 + 2.875 * x0, 228.7 + 2.465 * y0, 424 + 2.875 * x1, 228.7 + 2.465 * y1)
        cut = shot.crop((x0, y0, x1, y1))
        bg = max(cut.getcolors())[1]
        m = cut.point([255 if abs(v - bg) > 40 else 0 for v in range(256)])
        p.im.paste(ink, box, m.resize((box[2] - box[0], box[3] - box[1]), Image.BICUBIC))
    p.rows(110, 465, 802, 1448, 1390, (
        ("Message", "Changes with Fray’s condition."),
        ("Shield Durability", "How many more hits the shield can take."),
        ("Shield", "The shield you have now."),
        ("Event Items", "Special items you get during the game."),
        ("Scroll Magic", "The scrolls you have. You can carry up to eight."),
        ("Rods", "The rods you have. You can also change the equipped rod on this screen."),
        ("Healing Items", "The healing items you have. You can also choose one with the cursor to use it directly."),
        ("Teleport", "If you have Teleport Magic, it is shown here. Choose it with the cursor to see the places you can "
                     "teleport to.")), 29, 8)
    return p


def p7():
    p = Page("p7", "p6-7", "R")
    p.clear(56, 176, 368, 228)
    p.sub(62, 179, "Shop Screen")
    shot = Image.open(ROOT / "docs/media/manual_shop.png").convert("L").point([min(255, round(v * 1.25) + 22) for v in range(256)])
    full = Image.new("L", (264, 219), 22)
    full.paste(shot.crop((0, 9, 256, 228)), (4, 0))
    p.im.paste(full.resize(px(711, 524), Image.BICUBIC), px(366, 246)[:2])
    for x, y, n in ((421, 311, "1"), (676, 300, "2")):
        p.draw.ellipse(px(x - 17, y - 17, x + 17, y + 17), fill=235, outline=INK, width=3)
        p.draw.text(px(x, y + 10), n, font=font(28, False), fill=INK, anchor="ms")
    p.clear(46, 800, 1440, 935)
    p.rows(62, 300, 802, 1400, 985, (
        ("Portrait", "The shopkeeper’s face."),
        ("Commands", "What Fray can do in the shop. Choose what to do with the cursor.")))
    p.clear(396, 982, 1046, 1034)
    for x, to in ((275, 390), (1056, 932)):             # the frame, longer: the English heading is shorter
        p.im.paste(p.im.crop(px(x, 985, x + 118, 1030)), px(to, 985)[:2])
    p.text(396, 980, 650, 56, "★Face Meter System★", 38, True, "c")
    p.clear(90, 1040, 1370, 1084)
    p.text(90, 1036, 1280, 52, "Fray’s expression changes as she takes damage!", 37, align="c")
    p.clear(84, 1296, 1374, 1344)
    for x, s in ((193, "I feel great!"), (457, "No sweat!"), (725, "Hmm..."), (991, "This is rough..."), (1258, "I’m done for...")):
        p.text(x - 132, 1298, 264, 44, s, 30, True, "c")
    return p


def p8():
    p = Page("p8", "p8-9", "L")
    p.clear(105, 90, 900, 153)
    p.star(116, 90, "Main Characters")
    p.clear(195, 173, 700, 266)
    p.clear(940, 190, 1290, 242)
    p.head(147, 172, 600, "Freya Jerbain")
    p.text(147, 216, 600, 46, "(Fray)", 33, True, "c")
    p.head(864, 192, 500, "Latok Kart")
    p.clear(195, 1180, 700, 1338)
    p.clear(862, 1178, 1360, 1338)
    p.text(172, 1184, 580, 190, "The heroine of this game. By chance she met the hero Latok, and has adored him ever since. "
           "A brand-new magic warrior, now a blooming 16 years old.", 28)
    p.text(842, 1184, 580, 190, "The hero of the “Xak” series. Three years ago he saved the world from a crisis, and people call him "
           "a hero, but has he noticed Fray’s feelings...? Age 19.", 28)
    return p


def p9():
    p = Page("p9", "p8-9", "R")
    p.clear(75, 177, 500, 264)
    p.clear(555, 195, 910, 247)
    p.clear(1032, 195, 1350, 247)
    p.head(60, 174, 445, "Miriam Sweet")
    p.text(60, 217, 445, 46, "(Millie)", 33, True, "c")
    p.head(510, 196, 445, "Mil Glard")
    p.head(968, 196, 445, "Alseides")
    p.clear(46, 1183, 505, 1375)
    p.clear(505, 1183, 958, 1342)
    p.clear(958, 1189, 1410, 1342)
    p.text(68, 1186, 430, 220, "Lives with her grandfather, who runs an item shop. She hates being treated like a child, and always "
           "says “I’m a genius!” A growing, cheeky 10-year-old.", 26, lead=1.3)
    p.text(518, 1186, 430, 220, "A teacher at the magic academy Fray attended. Very capable, but blunders at the crucial moment, so he "
           "never quite looks cool. Age 24, single.", 26, lead=1.3)
    p.text(972, 1190, 440, 220, "Mistress of a quiet temple on a lake. The groans of men heard from deep inside every night make "
           "the nearby townspeople fear her. Age unknown.", 26, lead=1.3)
    return p


def tint(p, x0, y0, x1, y1):
    p.draw.polygon([px(x0, y0), px(x1, y0), px(x0, y1)], fill=196)


def p10():
    p = Page("p10", "p10-11", "L")
    p.clear(85, 92, 650, 163)
    p.star(94, 94, "How to Play")
    for y, h, end, title, s in (
            (212, 206, 465, "Mow down monsters and press on!", "At the start, Fray only has a weak weapon. Fight the monsters "
             "carefully as you move forward. Basically, all you have to do is keep heading for the top of the screen."),
            (572, 206, 783, "Master your jumps!", "Even fierce attacks can be dodged with a well-timed jump. Once you can jump in "
             "a flash when enemies surround you and you are in a pinch, you have nothing to fear."),
            (892, 392, 1300, "Watch your step on footholds!", "Jumps are not only for dodging attacks: you also need them to leap "
             "from foothold to foothold. If Fray falls into the water or misses a step high up, she takes damage and is sent back "
             "to a certain point. But falling with only 1 health left does not end the game, so as long as you watch out for "
             "enemy attacks, you can try again and again.")):
        p.clear(692, y - 6, 1468, end)
        p.head(704, y - 6, 745, title)
        tint(p, 707, y + 44, 1448, y + 44 + h)
        p.text(718, y + 46, 730, h + 60, s, 31, lead=1.3)
    return p


def p11():
    p = Page("p11", "p10-11", "R")
    for y, h, end, title, s in (
            (206, 202, 462, "Beat the bosses!", "Each stage has a boss who stands in Fray’s way. Bosses are far stronger than ordinary "
             "enemies, but you cannot go on until you beat them. Try different attacks and find your own way to win."),
            (470, 357, 878, "Gear up in towns and villages!", "The towns and villages along the way are very important. Besides buying "
             "items and recovering health, this is where you save your game.\nThe people there also know all sorts of things. If you "
             "feel stuck, it is a good idea to listen to what they have to say.")):
        p.clear(682, y - 4, 1440, end)
        p.head(692, y - 6, 740, title)
        tint(p, 692, y + 44, 1430, y + 44 + h)
        p.text(702, y + 46, 730, h + 40, s, 30, lead=1.3)
    p.clear(362, 890, 1149, 936)
    for x, to in ((205, 355), (1156, 1003)):
        p.im.paste(p.im.crop(px(x, 895, x + 150, 936)), px(to, 895)[:2])
    p.text(362, 886, 787, 56, "★Continuing and Saving★", 38, True, "c")
    p.clear(100, 942, 1412, 1106)
    p.text(112, 940, 1290, 166, "Even if Fray’s health reaches 0, you can continue the game. On the continue screen, choose whether to "
           "start from the beginning of the stage or from your last save. To save, choose “Stay the Night” at an inn in a town or "
           "village. Note that this costs some money.", 30, lead=1.3)
    p.clear(362, 1336, 560, 1378)
    p.clear(900, 1336, 1185, 1378)
    p.text(333, 1334, 260, 48, "Waaah!", 34, True, "c")
    p.text(898, 1334, 300, 48, "I’m baaack!", 34, True, "c")
    return p


def p12():
    p = Page("p12", "p12-13", "L")
    p.clear(95, 80, 595, 144)
    p.star(102, 78, "Items")
    three = " Changes in three stages according to its power."
    p.clear(92, 170, 1460, 217)
    p.text(105, 172, 140, 46, "Rods:", 33, True)
    p.text(205, 172, 1240, 46, "Fray’s main weapon. You can carry up to three at once.", 32)
    p.table((247, 492, 1441), (230, 353, 478, 609, 739, 861), (
        ("Normal Rod", "The rod you have at the start of the game."), ("Arrow Rod", "Attacks enemies with magic arrows." + three),
        ("Thunder Rod", "Hurls magic lightning at enemies." + three), ("Fire Rod", "Burns enemies up with magic flames." + three),
        ("3-Way Rod", "Attacks in three directions in front of Fray." + three)))
    p.clear(92, 874, 1460, 966)
    p.text(105, 876, 170, 46, "Shields:", 33, True)
    p.text(245, 876, 1200, 90, "Protect Fray from damage a set number of times. You can only carry one at a time.", 32)
    p.table((247, 492, 1441), (976, 1101, 1225, 1352), (
        ("Small Shield", "Protects you from some damage."),
        ("Round Shield", "Protects you from more damage than the Small Shield."),
        ("Knight Shield", "The strongest shield. It is expensive, but its power is immense.")))
    return p


def p13():
    p = Page("p13", "p12-13", "R")
    p.clear(60, 168, 1440, 300)
    p.text(75, 170, 260, 46, "Scroll Magic:", 33, True)
    p.text(300, 170, 1115, 130, "Fray’s secondary attack. Take care: scrolls are used in the order in which you got them. You can carry "
           "up to eight.", 32)
    p.table((216, 465, 1413), (311, 435, 559, 691, 817, 937, 1057, 1177), (
        ("Fire", "Throws flames at monsters near Fray."),
        ("Thunder", "Drops lightning on monsters near Fray."),
        ("Water Dragon", "Summons a water dragon that damages the enemies around Fray."),
        ("Flame Dragon", "A dragon of fire flies around the screen and damages enemies."),
        ("Big Wave", "Calls a giant tidal wave that damages every enemy on the screen."),
        ("Shooting Star", "Attacks enemies by filling the screen with falling stars."),
        ("Flame Bird", "Summons a crimson firebird that damages the enemies on the screen.")))
    return p


def p14():
    p = Page("p14", "p14-15", "L")
    p.clear(400, 95, 430, 122)
    p.clear(80, 180, 1468, 268)
    p.text(95, 180, 300, 46, "Healing Items:", 33, True)
    p.text(345, 180, 1100, 90, "Restore the health Fray has lost to damage. You can carry up to three.", 32)
    p.table((239, 488, 1450), (293, 418, 544, 674), (
        ("Bread", "Restores a little of Fray’s health."), ("Jerky", "Restores more health than bread."),
        ("Gemil Potion", "A medicine made from special herbs. It works wonders.")))
    p.clear(80, 688, 1468, 866)
    p.text(95, 690, 260, 46, "Event Items:", 33, True)
    p.text(315, 690, 1130, 176, "You get these as the game goes on, and cannot use them whenever you like. The ones shown here are not "
           "all the event items there are.", 32)
    p.table((239, 488, 1450), (879, 1003, 1129), (
        ("Leaf Elixir", "A wonder drug said to cure any illness, but very hard to come by nowadays."),
        ("Seal Key", "Seems to have been made when something incredibly powerful was sealed away.")))
    p.clear(610, 1320, 650, 1345)
    return p


def p15():
    p = Page("p15", "p14-15", "R")
    p.clear(68, 72, 760, 137)
    p.star(78, 72, "Enemy Characters")
    return p


STAFF = (("Planning", "Hitoshi Suenaga"), ("", "Katsumi Ito"), ("Original Concept", "Hideyuki Yanagishima"),
         ("Original Scenario", "Yasuhiko Nakatsu"), ("Character Design", "Kokomahi"), ("Visual Design", "Hitoshi Suenaga"),
         ("", "Yasumitsu Okuda"), ("Main Program", "Katsumi Ito"), ("Sub Program", "Go Tanaka"), ("Music", "Tadahiro Nitta"),
         ("Music Editing", "Yasufumi Fukuda"), ("Scenario", "Masato Izumi"), ("Visuals", "Hitoshi Suenaga"),
         ("", "Yasumitsu Okuda"), ("", "Kenzo Furuya"), ("Map Design", "Hitoshi Suenaga"), ("Game Design", "Yasuhiko Nakatsu"),
         ("", "Hitoshi Suenaga"), ("Publicity", "Etsuko Higuchi"), ("", "Motohiro Kozuka"), ("Sales", "Hideaki Ito"),
         ("Manual Design", "Masato Izumi"))
THANKS = (("Special Thanks", "Toshihide Saito"), ("", "Akira Misoda"), ("", "Masashi Kato"), ("", "Koji Yamada"),
          ("", "Yasuhiro Jinnouchi"), ("Executive Producer", "Hitoshi Deguchi"), None, ("CAST", None), ("   Fray", "Yumiko Shibata"),
          ("   Mil", "Toru Furuya"), ("   Isaac", "Ichiro Nagai"), ("   Millie", "Aya Hisakawa"), None,
          ("Cooperation", "Aoni Production"))


def p16():
    p = Page("p16", "p16-17", "L")
    p.clear(75, 90, 1468, 172)
    p.star(90, 98, "“FRAY CD ~Xak Gaiden~” Staff")
    p.clear(70, 192, 780, 1245)
    p.clear(780, 192, 1468, 862)
    for x, x2, w, rows in ((90, 395, 335, STAFF), (780, 1125, 330, THANKS)):
        for i, row in enumerate(rows):
            if not row:
                continue
            y, a = 196 + 47.4 * i, x
            if row[0]:
                a = x + 60 * row[0].startswith(" ")
                p.text(a, y, x2 - a, 46, row[0].strip(), 30, True)
                a += font(30, True).getlength(row[0].strip()) / S + 10
            if row[1]:
                p.text(x2, y, w, 46, row[1], 30)
                a = max(a, x2 - 160)
                while a < x2 - 14:
                    p.draw.ellipse(px(a, y + 22, a + 3, y + 25), fill=INK)
                    a += 11
    return p


def p17():
    p = Page("p17", "p16-17", "R")
    for r in ((108, 120, 775, 180), (322, 263, 501, 310), (514, 266, 983, 534), (1050, 265, 1377, 313), (1162, 312, 1377, 361),
              (155, 546, 440, 592), (514, 550, 983, 820), (1032, 552, 1345, 601), (338, 834, 500, 912), (513, 837, 982, 1108),
              (1034, 838, 1348, 887), (150, 1120, 460, 1168), (511, 1124, 981, 1390), (998, 1125, 1368, 1171),
              (85, 1411, 975, 1446)):
        p.clear(*r)
    p.text(116, 122, 1000, 60, "CD-ROM Discs ● Storage Notes", 40, True, lead=1.4)
    p.text(318, 262, 183, 78, "Don’t get me\ndirty!", 27, True, "c", lead=1.25)
    p.text(996, 264, 378, 36, "When I’m dirty, wipe me", 27, True, "r", lead=1.25)
    p.text(1130, 298, 244, 36, "with a soft cloth!", 27, True, "r", lead=1.25)
    p.text(104, 550, 396, 42, "I scratch easily!", 30, True, "c")
    p.text(996, 554, 378, 42, "Take me in and out gently!", 28, True, "c")
    p.text(290, 834, 210, 78, "Don’t write\non me!", 28, True, "r", lead=1.25)
    p.text(996, 842, 378, 42, "Don’t make my hole bigger!", 27, True, "c")
    p.text(104, 1124, 396, 42, "Treasure me always!", 30, True, "c")
    p.text(990, 1128, 384, 42, "Mind heat and damp, too!", 27, True, "c")
    for y, h, s in (
            (264, 270, "Take care not to soil the signal side (the shiny side, opposite the label). If it gets dirty, wipe it "
             "lightly with a soft cloth, straight from the center to the edge."),
            (550, 270, "Do not scratch the CD-ROM disc. Take special care not to scrape it when you take it out of its case or put "
             "it back."),
            (836, 272, "Do not write on the label with a pencil or ballpoint pen, or put stickers on it. This may scratch the signal "
             "side. Do not bend the CD-ROM disc or enlarge its center hole."),
            (1123, 268, "After playing, put the disc back in its case. Do not keep CD-ROM discs in hot or humid places.")):
        p.text(520, y, 456, h, "●" + s, 28, lead=1.32, mid=True)
    p.text(88, 1409, 1290, 40, "★ Copying this disc without permission and using it for rental are prohibited.", 27)
    return p


PAGES = (front, p0, p1, p2, p3, p4, p5, p6, p7, p8, p9, p10, p11, p12, p13, p14, p15, p16, p17, back)


def pdf(pages, out):
    """one JPEG per page, 120 mm wide like the booklet, with its text in invisible letters behind it"""
    side = 340.0
    objs = [b"<< /Type /Catalog /Pages 2 0 R /Lang (en) >>",
            b"<< /Type /Pages /Count %d /Kids [%s] >>" % (len(pages), b" ".join(b"%d 0 R" % (5 + 3 * i) for i in range(len(pages)))),
            b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica /Encoding /WinAnsiEncoding >>",
            b"<< /Title (Fray CD ~Xak Gaiden~ - Instruction Manual \\(English\\)) >>"]
    helv = ImageFont.load_default(100)      # only its widths, to stretch the hidden letters to the printed ones
    for p, jpg, (w, h) in pages:
        k = side / (p.crop[2] - p.crop[0])
        t = [b"q %.2f 0 0 %.2f 0 0 cm /I Do Q BT 3 Tr" % (side, side)]
        for x, y, size, width, s in p.said:
            s = s.translate(str.maketrans({c: str(i + 1) + ") " for i, c in enumerate("①②③④⑤⑥⑦⑧")}
                                          | {"★": "", "◇": "", "●": "", "～": "~"})).strip()
            raw = s.encode("cp1252").replace(b"\\", b"\\\\").replace(b"(", b"\\(").replace(b")", b"\\)")
            if s:
                t.append(b"/F %.2f Tf %.0f Tz 1 0 0 1 %.2f %.2f Tm (%s) Tj" % (
                    size * k, 100 * width / (helv.getlength(s) * size / 100), (x - p.crop[0]) * k, side - (y - p.crop[1]) * k, raw))
        body = b"\n".join(t) + b"\nET"
        n = len(objs) + 1
        objs += [b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 %d %d] /Resources << /Font << /F 3 0 R >> /XObject << /I %d 0 R >> >> "
                 b"/Contents %d 0 R >>" % (side, side, n + 1, n + 2),
                 b"<< /Type /XObject /Subtype /Image /Width %d /Height %d /ColorSpace /Device%s /BitsPerComponent 8 "
                 b"/Filter /DCTDecode /Length %d >>\nstream\n%s\nendstream"
                 % (w, h, b"Gray" if p.im.mode == "L" else b"RGB", len(jpg), jpg),
                 b"<< /Length %d >>\nstream\n%s\nendstream" % (len(body), body)]
    data, at = b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n", []
    for i, o in enumerate(objs, 1):
        at.append(len(data))
        data += b"%d 0 obj\n%s\nendobj\n" % (i, o)
    xref = len(data)
    data += b"xref\n0 %d\n0000000000 65535 f \n" % (len(objs) + 1) + b"".join(b"%010d 00000 n \n" % a for a in at)
    data += b"trailer\n<< /Size %d /Root 1 0 R /Info 4 0 R >>\nstartxref\n%d\n%%%%EOF\n" % (len(objs) + 1, xref)
    out.write_bytes(data)
    print(out, len(pages), "pages", len(data) // 1024, "KB")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    want, done = sys.argv[1:], []
    for f in PAGES:
        if want and f.__name__ not in want:
            continue
        p = f()
        im = p.im.crop(px(*p.crop)).resize((1000, 1000), Image.LANCZOS)
        path = OUT / (p.name + ".jpg")
        im.save(path, quality=25, optimize=True, progressive=True)     # small download; the letters stay sharp
        done.append((p, path.read_bytes(), im.size))
    if not want:
        (ROOT / "dist").mkdir(exist_ok=True)
        pdf(done, ROOT / "dist/fray-cd-manual-en.pdf")


if __name__ == "__main__":
    main()
