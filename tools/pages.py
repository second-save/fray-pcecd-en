"""pages.py: contact sheets of the text window from a tools/tour.py folder, in script order, each cell with its id.

usage: python3.14 tools/pages.py work/tour/A [--cols 3 --rows 24]   -> work/tour/A/sheet_NN.png
Blank "end" pictures (the window was cleared) are left out."""
import argparse
import re
from pathlib import Path

from PIL import Image, ImageDraw

a = argparse.ArgumentParser()
a.add_argument("dir")
a.add_argument("--cols", type=int, default=3)
a.add_argument("--rows", type=int, default=24)
a = a.parse_args()
d = Path(a.dir)
BOX = (0, 184, 256, 232)
cells = []
for p in d.glob("job*/*_*.png"):
    gid, tag = re.match(r"(\w+?_[0-9A-F]{4})_(\w+)", p.name).groups()
    im = Image.open(p).convert("RGB")
    if im.width != 256:
        im = im.resize((256, round(im.height * 256 / im.width)))
    im = im.crop(BOX)
    if tag == "end" and max(im.crop((10, 6, 246, 42)).convert("L").getdata()) < 60:
        continue
    cells.append((gid, 999 if tag == "end" else int(tag[1:]), im))
cells.sort(key=lambda c: c[:2])
per = a.cols * a.rows
for old in d.glob("sheet_*.png"):
    old.unlink()
for n in range(0, len(cells), per):
    part = cells[n:n + per]
    sheet = Image.new("RGB", (a.cols * 260, (len(part) + a.cols - 1) // a.cols * 60), (60, 0, 60))
    dr = ImageDraw.Draw(sheet)
    for i, (gid, k, im) in enumerate(part):
        x, y = i % a.cols * 260, i // a.cols * 60
        sheet.paste(im, (x, y + 11))
        dr.text((x + 2, y), "%s p%s" % (gid, "end" if k == 999 else k), fill=(255, 255, 0))
    sheet.save(d / ("sheet_%02d.png" % (n // per)))
print(len(cells), "pages,", (len(cells) + per - 1) // per, "sheets")
