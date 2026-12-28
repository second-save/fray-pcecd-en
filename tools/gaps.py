"""gaps.py: coverage check. Shift-JIS text of a program bank that no extracted string covers (work/scan.tsv runs with
two kana or more), and the raw bytes between neighbouring strings with -v. Exit 1 if any text is uncovered."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import extract
import hexview
import scan

iso = (extract.ROOT / "work/t02.iso").read_bytes()
bad = 0
for name, (s, n, base) in extract.MODULES.items():
    m = extract.image(iso, name)
    rows = extract.strings(iso, name)
    cov = set()
    for r in rows:
        cov.update(range(r["at"] - base, r["end"] - base))
    for o, t in scan.runs(m, 2):
        if sum(0x3041 <= ord(c) <= 0x30FE for c in t) >= 2 and not cov & set(range(o, o + len(t))):
            if name.startswith("scn") or len(set(t)) > 2:
                print(name, "%04X" % (o + base), t[:80])
                bad += 1
    if "-v" in sys.argv:
        prev = None
        for r in rows:
            if prev and 0 < r["at"] - prev < 400:
                print("  %s %04X-%04X %s" % (name, prev, r["at"], hexview.text_view(m[prev - base:r["at"] - base])))
            prev = r["end"]
print(bad, "uncovered runs")
sys.exit(bad > 0)
