"""survey.py: one character per sector of work/t02.iso: . empty, T/t much/some Shift-JIS kana, digit = entropy."""
import math
import re
from collections import Counter
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
KANA = re.compile(rb"(?:\x82[\x9f-\xf1]|\x83[\x40-\x96]|\x81[\x40-\x9b])")

d = (ROOT / "work/t02.iso").read_bytes()
out = []
for s in range(len(d) // 2048):
    b = d[s * 2048:s * 2048 + 2048]
    e = -sum(v / 2048 * math.log2(v / 2048) for v in Counter(b).values())
    k = len(KANA.findall(b))
    out.append("." if e < 0.5 else "T" if k > 200 else "t" if k > 60 else str(min(8, int(e))))
for i in range(0, len(out), 128):
    print("%4X" % i, "".join(out[i:i + 128]))
