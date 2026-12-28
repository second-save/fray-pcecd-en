"""voices.py: the voice clips of the game: where each is on the disc, and when somebody speaks.

usage: python3 tools/voices.py            list clips: id, track, start in the track, length, stretches of sound
The table is at $BCF9 of sys1: 0x40 records of start and end time, BCD minute second frame from the start of the disc."""
import array
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TABLE = 0x2AF * 2048 + 0x1CF9


def bcd(b):
    return (b >> 4) * 10 + (b & 15)


def frames(q):
    return (bcd(q[0]) * 60 + bcd(q[1])) * 75 + bcd(q[2])


def tracks():
    """[(first frame of the track file on the disc, frame of its index 1, file)]"""
    cue = next((ROOT / "rom").glob("*.cue")).read_text()
    pos, out = 150, []
    for m in re.finditer(r'FILE "([^"]+)"(.*?)(?=FILE "|\Z)', cue, re.S):
        p = ROOT / "rom" / m[1]
        i = [int(x) for x in re.search(r"INDEX 01 (\d+):(\d+):(\d+)", m[2]).groups()]
        out.append((pos, pos + (i[0] * 60 + i[1]) * 75 + i[2], p))
        pos += p.stat().st_size // 2352
    return out


def clips(iso):
    """{id: (track number, start in seconds inside the track file, length in seconds, file)}"""
    tr = tracks()
    out = {}
    for i in range(0x40):
        q = iso[TABLE + 6 * i:TABLE + 6 * i + 6]
        a, z = frames(q), frames(q[3:])
        n = max(k for k, t in enumerate(tr) if t[0] <= a)
        out[i] = (n + 1, (a - tr[n][0]) / 75, (z - a) / 75, tr[n][2])
    return out


def sound(path, start, length, gap=0.35):
    """Stretches of sound (from, to) in seconds, measured in 20 ms steps."""
    with open(path, "rb") as f:
        f.seek(round(start * 75) * 2352)
        a = array.array("h", f.read(round(length * 75) * 2352))
    n = 882 * 2
    level = [sum(abs(x) for x in a[i:i + n:8]) / (n / 8) for i in range(0, len(a) - n, n)]
    if not level:
        return []
    limit = max(level) * 0.06
    out = []
    for i, v in enumerate(level):
        if v > limit:
            if out and i * 0.02 - out[-1][1] < gap:
                out[-1][1] = i * 0.02 + 0.02
            else:
                out.append([i * 0.02, i * 0.02 + 0.02])
    return [(round(a, 2), round(b, 2)) for a, b in out if b - a > 0.05]


if __name__ == "__main__":
    for i, (t, a, n, p) in clips((ROOT / "work/t02.iso").read_bytes()).items():
        if t >= 22:
            print("%02X trk %d +%.2f len %.2f: %s" % (i, t, a, n, " ".join("%.2f-%.2f" % s for s in sound(p, a, n))))
