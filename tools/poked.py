"""poked.py: code operands that point inside (not at the start of) a string: text the game edits in place.

Such strings must keep their address or their code must be patched. Candidates only: read the disassembly around each.
usage: python3 -X utf8 tools/poked.py"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import extract

OPS = {0x8D: "STA", 0x9D: "STA,X", 0x99: "STA,Y", 0x9C: "STZ", 0x9E: "STZ,X", 0x8E: "STX", 0x8C: "STY", 0xAD: "LDA",
       0xBD: "LDA,X", 0xB9: "LDA,Y", 0x73: "TII", 0xE3: "TIA", 0xEE: "INC", 0xCE: "DEC"}
iso = (extract.ROOT / "work/t02.iso").read_bytes()
for name, (s, n, base) in extract.MODULES.items():
    if name.startswith("scn"):
        continue
    m, rows = extract.image(iso, name), extract.strings(iso, name)
    text = {x for r in rows for x in range(r["at"] - base, r["end"] - base)}
    for o in range(len(m) - 6):
        if o in text or m[o] not in OPS:
            continue
        for k in (1, 3) if m[o] == 0x73 else (1,):
            v = m[o + k] | m[o + k + 1] << 8
            r = next((r for r in rows if r["at"] <= v < r["end"]), None)
            if r and 0x3C00 <= v:
                print("%s %04X %-6s %04X = %s+%d  %s" % (name, o + base, OPS[m[o]], v, r["id"], v - r["at"], r["jp"][:40]))
