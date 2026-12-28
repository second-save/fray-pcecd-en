"""capture.py: emulator runs for the release media, 8 at a time, each with its own .cue name and folder.

usage: python3 -X utf8 tools/capture.py maps [FIRST LAST]   work/cap/map/NN: a look at every map
       python3 -X utf8 tools/capture.py clips [NAME ...]    work/cap/NAME: the runs tools/trailer.py cuts from, every 2nd frame
       python3 -X utf8 tools/capture.py qa                  work/cap/qa/PART: both movies, for the release check"""
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CUE = ROOT / "build/en/fray_en.cue"
SAVES = ROOT / "tools/mesen/Mesen.app/Contents/MacOS/Saves"
START = "600-605:run;900-905:run"
END = "C054:C07E:a90085fc"                          # new game -> ending


def taps(first, last, every, btn="i"):
    return "".join(";%d-%d:%s" % (f, f + 3, btn) for f in range(first, last, every))


CLIPS = {
    "op3": dict(PROBE="part", PART=0, AT="40EF", TM2_FRAMES=4700),
    "op5": dict(PROBE="part", PART=2, AT="40EF", TM2_FRAMES=3500),
    "title": dict(TM2_FRAMES=1800, TM2_KEYS="600-605:run"),
    "field": dict(TM2_FRAMES=3300, TM2_KEYS=START + ";1900-2050:up;2080-2130:left;2160-2260:up;2280-2330:right;2350-3300:up",
                  TM2_MASH="i:1800-3300:14"),
    "dragon": dict(PROBE="warp", WARP=1, TM2_FRAMES=6000, TM2_KEYS=START + ";5200-5260:left;5300-5400:right;5440-5500:left;5540-5640:right",
                   TM2_MASH="i:4950-6000:12"),
    "alseides": dict(PROBE="cdlog", WARP=4, TM2_FRAMES=5200, TM2_KEYS=START + taps(2600, 5200, 170)),
    "squid": dict(PROBE="cdlog", WARP=13, TM2_FRAMES=5200, TM2_KEYS=START + taps(2300, 5200, 150)),
    "pyralis": dict(PROBE="warp", WARP=18, TM2_FRAMES=5800, TM2_KEYS=START + ";5100-5160:right;5200-5300:left;5340-5420:right",
                    TM2_MASH="i:5000-5800:12"),
    "cart": dict(PROBE="cdlog", WARP=17, TM2_FRAMES=3800, TM2_KEYS=START + ";2100-3800:up", TM2_MASH="i:1900-3800:14"),
    "chief": dict(PROBE="cdlog", WARP=5, TM2_FRAMES=4200, TM2_KEYS=START + taps(2500, 4200, 160)),
    "shop": dict(PROBE="call", CALL_HEX="a9018d4a20a9008d4b2020cb7f", TM2_FRAMES=3200, TM2_KEYS=START + taps(2000, 3200, 110)),
    "menu": dict(PROBE="call", CALL_HEX="20ce7f", TM2_FRAMES=2500, TM2_KEYS=START),
    "staff": dict(PROBE="part", PART=3, AT="4016", TM2_JMP=END, TM2_FRAMES=5400, TM2_KEYS=START),
}
# release check (tools/subshots.py picks the subtitles): both movies part by part, one picture every 30 frames
QA = {"qa/op%d" % p: dict(every=30, PROBE="part", PART=p, AT="40EF", TM2_FRAMES=n) for p, n in enumerate((8200, 6300, 7000))}
QA |= {"qa/end%d" % p: dict(every=30, PROBE="part", PART=p, AT="4016", TM2_JMP=END, TM2_FRAMES=n, TM2_KEYS=START)
       for p, n in enumerate((6200, 3900, 7400, 13800))}
CLIPS_ALL = CLIPS | QA


def run(name, every=2, **env):
    d = ROOT / "work/cap" / name
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    cue = CUE.with_name("fray_cap_%s.cue" % name.replace("/", "_"))
    shutil.copy(CUE, cue)
    try:
        subprocess.run([ROOT / "tools/run_emu.sh", cue, d], check=False,
                       env=dict(os.environ, TM2_EVERY=str(every), TM2_TIMEOUT="110", **{k: str(v) for k, v in env.items()}))
    finally:
        cue.unlink()
        (SAVES / (cue.stem + ".sav")).unlink(missing_ok=True)
    return "%s %d" % (name, len(list(d.glob("*.png"))))


def main():
    if sys.argv[1] == "maps":
        first, last = (int(x) for x in sys.argv[2:4]) if len(sys.argv) > 3 else (0, 45)
        jobs = [("map/%02d" % n, dict(every=300, PROBE="cdlog", WARP=n, TM2_FRAMES=3000, TM2_KEYS=START, TM2_MASH="i:2000-3000:40"))
                for n in range(first, last + 1)]
    else:
        jobs = [(n, CLIPS_ALL[n]) for n in (QA if sys.argv[1] == "qa" else sys.argv[2:] or CLIPS)]
    with ThreadPoolExecutor(8) as ex:
        print(", ".join(ex.map(lambda j: run(j[0], **j[1]), jobs)))


if __name__ == "__main__":
    main()
