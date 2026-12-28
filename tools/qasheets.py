"""qasheets.py: the release check's contact sheets, from runs of the build in build/en.

usage: python3.14 tools/qasheets.py      needs, all on that build:
  tools/tour.py CUE work/qa/run/scnA --module scnA (and scnB), tools/pages.py on both
  tools/shops.py CUE work/qa/run/shops --shops ; tools/capture.py qa ; tools/capture.py clips
Writes work/qa/tour/*sheet*.png for the skill's qa_gate.py: message pages, then whole screens at full size."""
import shutil
from pathlib import Path

from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
OUT, CAP, RUN = ROOT / "work/qa/tour", ROOT / "work/cap", ROOT / "work/qa/run"
# first frame of a movie part's CD track in its run: after the last CD call (part.txt) + seek, see movietime.lua
SEEK = {"op0": 51, "op1": 51, "op2": 51, "end0": 100, "end1": 100, "end2": 100, "end3": 106}
TRACK = {"op0": 3, "op1": 4, "op2": 5, "end0": 18, "end1": 19, "end2": 20, "end3": 21}


def sheet(name, pics, cols=4, rows=4, cell=344):
    for n in range(0, len(pics), cols * rows):
        part = pics[n:n + cols * rows]
        im = Image.new("RGB", (cols * cell, -(-len(part) // cols) * 256), (60, 0, 60))
        d = ImageDraw.Draw(im)
        for i, (label, p) in enumerate(part):
            x, y = i % cols * cell, i // cols * 256
            im.paste(Image.open(p).convert("RGB"), (x, y + 13))
            d.text((x + 2, y), label, (255, 255, 0))
        im.save(OUT / ("%s_sheet_%02d.png" % (name, n // (cols * rows))))


def main():
    shutil.rmtree(OUT, ignore_errors=True)
    OUT.mkdir(parents=True)
    for m in ("scnA", "scnB", "map28"):
        for p in (RUN / m).glob("sheet_*.png"):
            shutil.copy(p, OUT / ("%s_%s" % (m, p.name)))
    for d in sorted((RUN / "shops").iterdir()):
        sheet(d.name, [("%s %s" % (d.name, p.stem), p) for p in sorted(d.glob("*.png"))
                       if int(p.stem[1:]) >= 1920 and int(p.stem[1:]) % 60 == 0], 6, 5, 260)
    lines = [x.split("\t") for x in (ROOT / "text/en/movies.tsv").read_text(encoding="utf-8").splitlines() if x[:1] not in ("", "#")]
    for part, track in TRACK.items():
        d = CAP / "qa" / part
        calls = [int(x.split()[-1]) for x in (d / "part.txt").read_text().splitlines()]
        start = calls[0 if part.startswith("op") else 2] + SEEK[part]
        pics = []
        for t, a, b, text in lines:
            if int(t) == track:
                for s in (float(a) + 1, max(float(a) + 1.5, float(b) - 0.8)):       # early and late: one may be a fade
                    p = d / ("f%06d.png" % (round((start + s * 59.82) / 30) * 30))
                    pics.append(("%s %.1f: %s" % (part, s, text[:44]), p))
                    assert p.exists(), p
        sheet(part, pics)
    for part, first in (("end3", 1200),):               # the whole staff roll, every 4 seconds
        sheet("staff", [(p.stem, p) for p in sorted((CAP / "qa" / part).glob("*.png")) if int(p.stem[1:]) >= first][::8])
    for c, step in (("alseides", 60), ("squid", 60), ("pyralis", 100), ("dragon", 100), ("chief", 60), ("menu", 200), ("title", 200)):
        sheet(c, [("%s %s" % (c, p.stem), p) for p in sorted((CAP / c).glob("f*.png")) if int(p.stem[1:]) % step == 0 and int(p.stem[1:]) > 900])
    print(len(list(OUT.glob("*.png"))), "sheets")


if __name__ == "__main__":
    main()
