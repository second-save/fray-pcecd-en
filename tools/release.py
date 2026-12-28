"""release.py: build, patch, verify -> dist/fray-cd-en-vX.zip (the xdelta of Track 02 + README.txt).

usage: python3 -X utf8 tools/release.py 1.0
Stops if a test fails, Japanese text is left, or the patch does not give the build back."""
import hashlib
import subprocess
import sys
import zipfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import build
import disc
import left
import tour

ROOT = Path(__file__).resolve().parents[1]
DIST = ROOT / "dist"


def sums(p):
    b = p.read_bytes()
    return "MD5 %s\r\n  SHA-1 %s" % (hashlib.md5(b).hexdigest(), hashlib.sha1(b).hexdigest())


def main():
    version = sys.argv[1]
    for t in sorted((ROOT / "tests").glob("test_*.py")):
        subprocess.run([sys.executable, "-X", "utf8", t], check=True)
    cue = build.build()
    found = list(left.runs(tour.track(cue)))
    if found:
        raise SystemExit("Japanese left: %s" % found[:5])
    DIST.mkdir(exist_ok=True)
    new = Path(cue).parent / disc.DATA_TRACK.name
    patch, back = DIST / "fray-cd-en.xdelta", DIST / "check.bin"
    # -A: no file names of this machine in the header
    subprocess.run(["xdelta3", "-e", "-9", "-f", "-S", "none", "-A", "-s", disc.DATA_TRACK, new, patch], check=True)
    subprocess.run(["xdelta3", "-d", "-f", "-s", disc.DATA_TRACK, patch, back], check=True)
    same = back.read_bytes() == new.read_bytes()
    back.unlink()
    if not same:
        raise SystemExit("the patch does not give the build back")
    readme = (ROOT / "docs/README-release.txt").read_text(encoding="utf-8").format(
        version=version, original=sums(disc.DATA_TRACK), patched=sums(new))
    out = DIST / ("fray-cd-en-v%s.zip" % version)
    with zipfile.ZipFile(out, "w", zipfile.ZIP_DEFLATED) as z:
        z.write(patch, patch.name)
        z.writestr("README.txt", readme)
    print("%s, %d bytes" % (out, out.stat().st_size))


if __name__ == "__main__":
    main()
