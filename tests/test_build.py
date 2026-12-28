"""Text round trip, letter pairs and line layout. The dump is needed (work/t02.iso)."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build
import en
import extract
import font
import textfmt

iso = (ROOT / "work/t02.iso").read_bytes()
n = 0
for name in extract.MODULES:
    m, base = extract.image(iso, name), extract.MODULES[name][2]
    for r in extract.strings(iso, name):
        assert textfmt.encode_jp(r["jp"]) == m[r["at"] - base:r["end"] - base], r["id"]
        n += 1
assert n == 2117, n

# every pair code decodes to the letters it stands for
text = "Where is Latok? The quick brown fox{n}waits for the other fox{w}{c}"
pairs = en.train([text] * 3)
table = en.pair_table(pairs)
out, data = "", en.encode(text, pairs)
i = 0
while i < len(data):
    c = data[i]
    if c >= 0xA0:
        out += chr(table[(c - 0x80) * 2]) + chr(table[(c - 0x80) * 2 + 1])
    elif c < 0x20:
        out += {0x0A: "{n}", 0x0B: "{w}", 0x0C: "{c}"}[c]
    else:
        out += chr(c)
    i += 1
assert out == text, out
assert len(data) < len(text) * 0.75

# layout: at most two lines between waits, no line too wide, room for the arrow, no word lost
long = " ".join(["Once upon a time there was a girl called Fray."] * 6) + "{w}{c}"
laid = en.layout(long)
for page in laid.replace("{c}", "").split("{w}")[:-1]:
    rows = page.strip("{n}").split("{n}")
    assert len(rows) <= 2, rows
    assert all(en.width(r) <= 240 for r in rows) and en.width(rows[-1]) <= 224, rows
assert laid.replace("{w}{n}", " ").replace("{n}", " ").split() == long.split()
assert len(font.tables()[1]) == 96 * 12

# boss scenes: the speaker's name is printed by itself, and the first line leaves room for it
assert build.speakers(iso, "map01")["map01_BA69"] == "map01_BA3C"
name = en.width("Mysterious Voice: ")
assert name + en.width(en.layout("This is the Falls of the Oath, a place dear to him", used=name).split("{n}")[0]) <= 240

# the bold smear must not push a letter past the 8 columns of the engine's mask table without its guard there
assert max(font.WIDTH.values()) <= 8
print("text ok")
