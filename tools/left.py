"""left.py: Japanese still in the program code and text of a build (runs of 3 or more full-width kana, kanji, signs).

usage: python3 -X utf8 tools/left.py [CUE]    exit 1 if a run is not in KNOWN. Looks at every sector the build does not
load as pictures or sound: the boot program, opening, ending, main, the script and shop modules, and the map programs."""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import extract
import tour

ROOT = Path(__file__).resolve().parents[1]
AREAS = {"ipl": (2, 4), "opening": (0x1A, 3), "ending": (0xE3, 3)}
AREAS.update({k: (v[0], v[1]) for k, v in extract.MODULES.items()})
RUN = re.compile(rb"(?:[\x81-\x83\x88-\x9f\xe0-\xea][\x40-\x7e\x80-\xfc]){3,}")
# not text the game shows: a sine table; a name with no pointer to it
KNOWN = {0x113687, 0x1142C2}
KANA = re.compile("[ぁ-んァ-ヶ]")


def runs(iso):
    for name, (s, n) in AREAS.items():
        for m in RUN.finditer(iso, s * 2048, (s + n) * 2048):
            try:
                t = m[0].decode("cp932")
            except UnicodeDecodeError:
                continue
            if m.start() not in KNOWN and len(KANA.findall(t)) >= 2:
                yield name, m.start(), t


if __name__ == "__main__":
    cue = sys.argv[1] if len(sys.argv) > 1 else ROOT / "build/en/fray_en.cue"
    found = list(runs(tour.track(cue)))
    for name, at, t in found:
        print("%s iso %X %s" % (name, at, t[:60]))
    print("%d runs left" % len(found))
    sys.exit(bool(found))
