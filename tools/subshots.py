"""subshots.py DIR STEP TRACK=FRAME [TRACK=FRAME ...]: the pictures of DIR (fNNNNNN.png every STEP frames) in the middle of
each subtitle of text/en/movies.tsv; FRAME = when the track started in that run (movietime.lua). For sheet.py."""
import sys
from pathlib import Path

d, step = Path(sys.argv[1]), int(sys.argv[2])
start = {int(a): int(b) for a, b in (x.split("=") for x in sys.argv[3:])}
for line in (Path(__file__).resolve().parents[1] / "text/en/movies.tsv").read_text(encoding="utf-8").splitlines():
    if line[:1] not in ("", "#"):
        t, a, b, _ = line.split("\t")
        if int(t) in start:
            f = round((start[int(t)] + (float(a) + min(float(b), float(a) + 3)) / 2 * 59.82) / step) * step
            p = d / ("f%06d.png" % f)
            if p.exists():
                print(p)
