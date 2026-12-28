"""shops.py: open shops, houses and menus of a build straight from the field and shoot them.

usage: python3 -X utf8 tools/shops.py CUE OUTDIR NAME=HEX:KEYS ...   (HEX = code for tools/lua/call.lua)
       python3 -X utf8 tools/shops.py CUE OUTDIR --shops             every shop 0-13, button I every 45 frames
Each run: its own .cue name and folder, 6 at a time."""
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SAVES = ROOT / "tools/mesen/Mesen.app/Contents/MacOS/Saves"
START = "600-605:run;900-905:run"


def shot(cue, out, name, code, keys, frames=3600, every=30):
    d = out / name
    shutil.rmtree(d, ignore_errors=True)
    d.mkdir(parents=True)
    c = cue.parent / ("fray_menu_%s.cue" % name)
    shutil.copy(cue, c)
    env = dict(os.environ, PROBE="call", CALL_HEX=code, TM2_KEYS=START + (";" + keys if keys else ""),
               TM2_FRAMES=str(frames), TM2_EVERY=str(every), TM2_FROM="1700", TM2_TIMEOUT="110")
    subprocess.run([ROOT / "tools/run_emu.sh", c, d], env=env, check=False)
    c.unlink()
    (SAVES / (c.stem + ".sav")).unlink(missing_ok=True)
    for p in d.glob("*.png"):                       # keep what comes after the call
        n = "".join(ch for ch in p.stem if ch.isdigit())
        if n and int(n) < 1700:
            p.unlink()


def main():
    cue, out = Path(sys.argv[1]).resolve(), Path(sys.argv[2]).resolve()
    jobs = []
    if "--shops" in sys.argv:
        press = ";".join("%d-%d:i" % (f, f + 3) for f in range(2000, 3600, 45))
        for s in range(14):
            jobs.append(("shop%02d" % s, "a9%02x8d4a20a9008d4b2020cb7f" % s, press))
    for a in sys.argv[3:]:
        if "=" in a:
            name, rest = a.split("=", 1)
            code, _, keys = rest.partition(":")
            jobs.append((name, code, keys))
    with ThreadPoolExecutor(6) as ex:
        list(ex.map(lambda j: shot(cue, out, *j), jobs))
    print(", ".join("%s %d" % (j[0], len(list((out / j[0]).glob("*.png")))) for j in jobs))


if __name__ == "__main__":
    main()
