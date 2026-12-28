"""tour.py: show script messages on a build, page by page, from a cold boot, and collect the pictures.

usage: python3 -X utf8 tools/tour.py CUE OUTDIR [--module scnA|scnB|map01...] [--ids 432D,4363] [--first N --last M] [--jobs 6]
Splits the messages over parallel Mesen runs (own .cue name each, so their saves never meet). Exit 1 if a message did
not finish. Then: tools/pages.py OUTDIR makes contact sheets of the text window."""
import argparse
import os
import shutil
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import disc
import extract
import groups

ROOT = Path(__file__).resolve().parents[1]
MESEN = ROOT / "tools/mesen/Mesen.app/Contents/MacOS"


def track(cue):
    """2048-byte sectors of the build's data track."""
    raw = (Path(cue).parent / disc.DATA_TRACK.name).read_bytes()
    return b"".join(raw[o + 16:o + 2064] for o in range(disc.PREGAP * 2352, len(raw), 2352))


def main():
    a = argparse.ArgumentParser()
    a.add_argument("cue")
    a.add_argument("out")
    a.add_argument("--module", default="scnA")
    a.add_argument("--ids")
    a.add_argument("--first", type=int, default=0)
    a.add_argument("--last", type=int, default=9999)
    a.add_argument("--jobs", type=int, default=6)
    a = a.parse_args()
    cue, out = Path(a.cue).resolve(), Path(a.out).resolve()
    if out.exists():
        shutil.rmtree(out)
    out.mkdir(parents=True)
    iso = track(cue)
    m = extract.image(iso, a.module)
    rows = {r["id"]: r for r in extract.strings((ROOT / "work/t02.iso").read_bytes(), a.module)}
    is_scn = a.module.startswith("scn")
    todo = []
    for gid, ids, _ in groups.groups(a.module)[a.first:a.last]:
        if a.ids and gid.split("_")[1] not in a.ids.split(","):
            continue
        at = rows[gid]["refs"][0][1]
        if not is_scn and "［" in rows[gid]["jp"] and rows[gid]["jp"].endswith("}"):
            continue                    # a speaker tag by itself
        high = 4 if rows[gid]["refs"][0][0] == "imm" else 1     # LDA #lo / STA $A0 / LDA #hi
        todo.append((gid, m[at] | m[at + high] << 8))
    jobs = min(a.jobs, len(todo))

    def run(j):
        part = todo[j::jobs]
        d = out / ("job%d" % j)
        d.mkdir()
        (d / "list.txt").write_text("".join("%s %X\n" % x for x in part))
        c = cue.parent / ("fray_tour_%s_%d.cue" % (a.module, j))
        shutil.copy(cue, c)
        env = dict(os.environ, TOUR_LIST=str(d / "list.txt"), TOUR_OUT=str(d), PROBE="tour", TM2_OUT=str(d),
                   TOUR_MOD="1" if a.module == "scnB" else "0", TM2_EVERY="999999", TM2_KEYS="600-605:run;900-905:run",
                   TM2_FRAMES=str(2500 + 700 * len(part)), TM2_TIMEOUT="110")
        if not is_scn:
            env["TOUR_MAP"] = a.module[3:]
        subprocess.run([ROOT / "tools/run_emu.sh", c, d], env=env, check=False)
        c.unlink()
        (MESEN / "Saves" / (c.stem + ".sav")).unlink(missing_ok=True)
        log = (d / "tour.txt").read_text().splitlines() if (d / "tour.txt").exists() else []
        return bool(log) and log[-1].startswith("DONE"), log[-1:] or ["no log"], j

    with ThreadPoolExecutor(jobs) as ex:
        res = list(ex.map(run, range(jobs)))
    for ok, last, j in res:
        if not ok:
            print("job %d stopped: %s" % (j, last[0]))
    print("%d messages, %d pictures in %s" % (len(todo), len(list(out.glob("job*/*_*.png"))), out))
    sys.exit(not all(r[0] for r in res))


if __name__ == "__main__":
    main()
