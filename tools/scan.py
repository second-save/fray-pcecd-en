"""scan.py: list Shift-JIS runs of the data track -> work/scan.tsv (offset, bytes before, text).

usage: python3 -X utf8 tools/scan.py [MIN_CHARS]
A run = consecutive valid double-byte codes and printable ASCII; it must hold MIN_CHARS (default 2) double-byte
characters, most of them kana or common punctuation or level-1 kanji. For recon; the extractor proper is extract.py."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def ch(d, i):
    a = d[i]
    if 0x20 <= a < 0x7F:
        return 1, chr(a)
    if i + 1 < len(d) and (0x81 <= a <= 0x9F or 0xE0 <= a <= 0xEA) and 0x40 <= d[i + 1] <= 0xFC and d[i + 1] != 0x7F:
        try:
            return 2, d[i:i + 2].decode("cp932")
        except UnicodeDecodeError:
            pass
    return 0, ""


def runs(d, least=2):
    i = 0
    while i < len(d):
        n, c = ch(d, i)
        if not n:
            i += 1
            continue
        s, out, wide, good = i, [], 0, 0
        while i < len(d):
            n, c = ch(d, i)
            if not n:
                break
            if n == 2:
                wide += 1
                good += 0x81 <= d[i] <= 0x83 or 0x88 <= d[i] <= 0x97
            out.append(c)
            i += n
        if wide >= least and good >= wide * 0.8 and wide * 2 >= (i - s) * 0.5:
            yield s, "".join(out)


if __name__ == "__main__":
    data = (ROOT / "work/t02.iso").read_bytes()
    least = int(sys.argv[1]) if len(sys.argv) > 1 else 2
    with open(ROOT / "work/scan.tsv", "w", encoding="utf-8") as f:
        for s, t in runs(data, least):
            f.write("%06X\t%s\t%s\n" % (s, data[max(0, s - 4):s].hex(" "), t))
