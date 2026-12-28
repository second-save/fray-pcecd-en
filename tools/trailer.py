"""trailer.py: release media from the captures of the patched build (tools/capture.py clips -> work/cap/NAME, every 2nd frame).

usage: python3.14 tools/trailer.py shots | gif | trailer [preview]
  shots   docs/media/NN_name.png
  gif     docs/media/fray-cd-en.gif, at most 1 MB
  trailer dist/fray-cd-en-trailer.mp4, 1920x1080, 30 fps: a voiced scene of the opening with its own sound (track 5), then
          footage cut on the bars of the title theme (track 6). preview = one picture per cut, work/cap/cuts.png
Needs Pillow, ffmpeg and gifsicle."""
import os
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

ROOT = Path(__file__).resolve().parents[1]
W, H, GW, FPS = 1920, 1080, 1440, 30
BEAT, PHASE = 0.4359, 0.06                          # title theme, measured on its onsets
OP5 = 224                                           # capture frame at which track 5 starts
NAVY, BLUE, GOLD, WHITE = (17, 22, 84), (44, 92, 200), (255, 214, 66), (255, 255, 255)
FONT = ROOT / "tools/fonts/LilitaOne.ttf"
AUDIO = "rom/In Magical Adventure - Fray CD - Xak Gaiden (Japan) (Track %02d).bin"

SHOTS = [("01_title", "title", 1500), ("02_opening", "op5", 1960), ("03_latok", "op3", 2660), ("04_village", "chief", 2820),
         ("05_alseides", "alseides", 4460), ("06_squid", "squid", 3500), ("07_dragon", "dragon", 5620),
         ("08_volcano", "cart", 2140), ("09_pyralis", "pyralis", 4960), ("10_shop", "shop", 2680), ("11_status", "menu", 2100),
         ("12_staff_roll", "staff", 3000)]
GIF = [("title", 1400, 1.2), ("op3", 2600, 1.6), ("chief", 2740, 1.8), ("alseides", 4380, 1.5), ("squid", 3310, 1.8),
       ("pyralis", 5480, 1.3)]
VOICE = [(27.9, 38.1), (43.3, 52.1)]                # seconds of track 5


def shot(run, f):
    return Image.open(ROOT / ("work/cap/%s/f%06d.png" % (run, f // 2 * 2))).convert("RGB")


def sharp(im, w, h):
    """whole-pixel enlargement first, so the 4:3 stretch stays crisp"""
    return im.resize((im.width * 6, im.height * 5), Image.NEAREST).resize((w, h), Image.LANCZOS)


def game(run, f):
    out, x = Image.new("RGB", (W, H), NAVY), (W - GW) // 2
    ImageDraw.Draw(out).rectangle((x - 8, 0, x + GW + 7, H), fill=GOLD)
    out.paste(sharp(shot(run, f), GW, H), (x, 0))
    return out


def card(*lines):
    im = Image.new("RGB", (W, H), BLUE)
    d = ImageDraw.Draw(im)
    for y in (0, H - 80):
        d.rectangle((0, y, W, y + 80), fill=NAVY)
        d.rectangle((0, 80 if y == 0 else y - 10, W, 90 if y == 0 else y), fill=GOLD)
    gap = 36
    y = (H - sum(s + gap for _, s, _ in lines) + gap) // 2
    for t, s, c in lines:
        d.text((W // 2, y + s // 2), t, c, ImageFont.truetype(str(FONT), s), "mm", stroke_width=max(3, s // 14), stroke_fill=NAVY)
        y += s + gap
    return im


def timeline():
    """[(what, frames)]: what = a card picture or (capture, first frame)"""
    cuts = [(("op5", round(OP5 + a * 59.82)), round((b - a) * FPS)) for a, b in VOICE]
    small = lambda t: (t, 64, WHITE)
    bars = [(("title", 1330), 2), (card(("The whole story in English", 118, GOLD), small("translated from the Japanese")), 1),
            (("op3", 2480), 2), (("field", 2060), 2), (("chief", 2690), 2),
            (card(("Voices subtitled", 130, GOLD), small("opening, ending and scenes during play")), 1),
            (("squid", 3230), 2), (("squid", 4990), 2), (("alseides", 4260), 2), (("alseides", 4790), 2),
            (("dragon", 5440), 2), (("cart", 1930), 2), (("pyralis", 5030), 2), (("pyralis", 5450), 2),
            (card(("Shops, items, menus", 130, GOLD), small("and the staff roll too")), 1),
            (("shop", 2440), 2), (("menu", 2000), 1), (("staff", 4440), 2), (("op3", 3860), 2),
            (card(("Fray CD", 190, GOLD), ("Xak Gaiden", 80, WHITE), ("English patch v1.0", 80, WHITE),
                  ("github.com/second-save/fray-pcecd-en", 70, GOLD), ("Fan translation by Second Save", 48, WHITE),
                  ("Patch only: bring your own copy of the game", 42, WHITE)), 5)]
    start, n, at = sum(x for _, x in cuts), 0, 0
    for what, b in bars:
        n += b
        end = round((PHASE + n * 4 * BEAT) * FPS)
        cuts.append((what, end - at))
        at = end
    return cuts, start


def trailer(preview=False):
    cuts, music = timeline()
    if preview:
        sheet = Image.new("RGB", (6 * 400, -(-2 * len(cuts) // 6) * 229))
        for k, (what, n) in enumerate(cuts):
            for j, i in enumerate((8, n - 3)):
                im = game(what[0], what[1] + 2 * i) if isinstance(what, tuple) else what
                q = 2 * k + j
                sheet.paste(im.resize((396, 223)), (q % 6 * 400, q // 6 * 229))
        sheet.save(ROOT / "work/cap/cuts.png")
        return
    total = sum(n for _, n in cuts) / FPS
    out = ROOT / "dist/fray-cd-en-trailer.mp4"
    raw = lambda t: ["-f", "s16le", "-ar", "44100", "-ac", "2", "-i", str(ROOT / (AUDIO % t))]
    voice = "".join("[1:a]atrim=%f:%f,asetpts=PTS-STARTPTS,afade=in:d=0.08,afade=out:st=%f:d=0.25[v%d];" % (a, b, b - a - 0.25, i)
                    for i, (a, b) in enumerate(VOICE))
    graph = voice + "[v0][v1]concat=n=2:v=0:a=1,volume=4dB[v];[2:a]volume=5dB,adelay=%d:all=1[m];" % round(music / FPS * 1000) + \
        "[v][m]amix=inputs=2:duration=longest:normalize=0,alimiter=limit=0.95:level=0,afade=out:st=%f:d=3[a]" % (total - 3)
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", "%dx%d" % (W, H),
                          "-r", str(FPS), "-i", "-", *raw(5), *raw(6), "-filter_complex", graph, "-map", "0:v", "-map", "[a]",
                          "-t", str(total), "-c:v", "libx264", "-preset", "medium", "-crf", "17", "-pix_fmt", "yuv420p",
                          "-c:a", "aac", "-b:a", "256k", "-movflags", "+faststart", str(out)], stdin=subprocess.PIPE)
    black = Image.new("RGB", (W, H))
    for k, (what, n) in enumerate(cuts):
        for i in range(n):
            im = game(what[0], what[1] + 2 * i) if isinstance(what, tuple) else what
            a = min((i + 1) / 10 if k == 0 else 1, (n - i) / 25 if k == len(cuts) - 1 else 1)
            p.stdin.write((Image.blend(black, im, a) if a < 1 else im).tobytes())
    p.stdin.close()
    if p.wait():
        raise SystemExit("ffmpeg failed")
    print(out, "%.1f s" % total, out.stat().st_size)


def shots():
    for name, run, f in SHOTS:
        sharp(shot(run, f), 640, 480).quantize(256, dither=Image.NONE).save(ROOT / ("docs/media/%s.png" % name), optimize=True)


def gif():
    out, raw, step = ROOT / "docs/media/fray-cd-en.gif", ROOT / "work/cap/raw.gif", 6       # 10 pictures a second
    fr = [sharp(shot(r, f + i * step), 400, 300) for r, f, s in GIF for i in range(round(s * 60 / step))]
    pal = Image.new("RGB", (1600, 1200))
    for i in range(16):
        pal.paste(fr[i * len(fr) // 16], (i % 4 * 400, i // 4 * 300))
    pal = pal.quantize(128)
    fr = [x.quantize(palette=pal, dither=Image.NONE) for x in fr]
    fr[0].save(raw, save_all=True, append_images=fr[1:], duration=100, loop=0)
    for lossy in range(0, 201, 20):
        subprocess.run(["gifsicle", "-O3", "--lossy=%d" % lossy, raw, "-o", out], check=True, stderr=subprocess.DEVNULL)
        if os.path.getsize(out) <= 1_000_000:
            return print(out, os.path.getsize(out), "lossy", lossy, len(fr), "pictures")
    raise SystemExit("the GIF is over 1 MB: shorten it")


if __name__ == "__main__":
    {"shots": shots, "gif": gif, "trailer": trailer}[sys.argv[1]](*(["preview"] if "preview" in sys.argv else []))
