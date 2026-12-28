"""groups.py: script strings joined into messages, as the game shows them.

The script modules print a message as a run of `C7 ptr` opcodes back to back, one per 15-cell line. groups() returns
[(id of the first string, [string ids], joined Japanese)] in script order; a group also ends after {c} (clear).
usage: python3 -X utf8 tools/groups.py scnA [FIRST LAST]   prints them"""
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def groups(name):
    rows = json.loads((ROOT / "text/jp" / (name + ".json")).read_text(encoding="utf-8"))
    if not name.startswith("scn"):
        return [(r["id"], [r["id"]], r["jp"]) for r in rows]
    order = sorted((x[1], r) for r in rows for x in r["refs"])
    out, prev = [], None
    for at, r in order:
        if prev is not None and at == prev + 3 and not out[-1][1][-1]["jp"].endswith("{c}"):
            out[-1][1].append(r)
        else:
            out.append((at, [r]))
        prev = at
    return [(g[0]["id"], [r["id"] for r in g], "".join(r["jp"] for r in g)) for _, g in out]


if __name__ == "__main__":
    g = groups(sys.argv[1])
    lo, hi = (int(x) for x in sys.argv[2:4]) if len(sys.argv) > 3 else (0, len(g))
    if len(sys.argv) == 2:
        print(len(g), "groups", sum(len(x[2]) for x in g), "chars")
    else:
        for x in g[lo:hi]:
            print(x[0].split("_")[1], x[2])
