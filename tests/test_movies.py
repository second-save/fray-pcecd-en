"""Every subtitle of the movies is on screen, no more than 1.2 s after it is due, and for most of its time."""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import movies

subs, bad, n = movies.cues(), [], 0
for name, prog in movies.PROGRAMS.items():
    for track, call, scenes in prog[-1]:
        for a, b, rows in subs.get(track, []):
            n += 1
            # the same rule as movies.subtitles(): under 50 frames in a scene is not shown there
            on = [(max(a, (s - call) / movies.FPS), min(b, (e - call) / movies.FPS)) for s, e in scenes]
            on = [(s, e) for s, e in on if (e - s) * movies.FPS >= 50]
            if not on or on[0][0] - a > 1.2 or sum(e - s for s, e in on) < 0.7 * (b - a):
                bad.append((track, a, b, rows, [(round(s, 1), round(e, 1)) for s, e in on]))
for x in bad:
    print("not shown well:", x)
print("movies", n, "subtitles", "ok" if not bad else "BAD")
sys.exit(bool(bad))
