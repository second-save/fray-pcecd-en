# How the game is put together

Sector numbers are 2048-byte sectors of `work/t02.iso` (data track 02 after its 224-sector pregap). Track 56 = backup copy
(same bytes, stops at sector 0xB38). Tracks 1 and 3-55 are CD audio. Dead space: sectors 0x240-0x243 (now the English
engine), 0xB38-0xBCC (zeros). `$` addresses are CPU addresses.

## Boot
IPL = sector 2 (2 sectors, $C000, bank $84): $C027 opening program (sector 0x1A, 3 sectors, $4000), $C054 main game
(0x21F, 12 sectors, $3C00), $C07E ending program (0xE3, 3 sectors, $4000). The pink "loading" banner is IPL graphics
($C4E8, 0x2D4 bytes; palette and map code at $C0AB).

## Modules (`tools/extract.py` MODULES)
main $3C00; sys1 0x2AF $A000 = text printer; sys2 0x2B7 $A000 = shops, menus, save, town talk; script modules scnA 0x22C and
scnB 0x244 (20 sectors, 5 banks), loaded by $8AA8 (X = 0/1). Maps: tables at $7382/$73B0/$740C, 46 maps at $A000, map number $2000.
RAM banks $68-$7F are all in use, $84 is the IPL, $83 and $85-$87 are untouched while the game plays: the English engine is in $85.

## Script
Script opcode `C7 lo hi` prints one 00-ended string; a message = a run of consecutive C7. Each string has one reference.
Pointers are 16-bit module offsets. Text is paged through $3000-$37FF, so a string must stay under 0x200 bytes.

## Printer (sys1)
$7F4F prints ($A0). $AE16 loop: 00 ends, below $20 control codes at $AEC8 (names in `tools/textfmt.py`), else a Shift-JIS character
in a 16x16 cell. $2041 cells per line, $2043 column, $2044 line, $2045/$2046 colours, $2047 letter delay, $203F VRAM base,
$B458 bold. Window table $ADE6: 6 bytes (cells, lines, colours, VRAM address). Dialogue = 15 cells x 2 lines (240 px), scrolls.
Menu records: pointer, count, then text 9 bytes further. $DA8D centres titles by counting byte pairs.
Save names: 9 records of 14 bytes at sys2 $D89B (index table $D86B, copied by $D4C7).

## English engine (`tools/asm/vwf.s`, `tools/build.py`)
Bank $85: proportional printer, font, 85 letter pairs. The high nibble of $2043 = pixel inside the cell. Cell drawing by the game
(arrow, icons) first moves to a whole cell, so lines before {w} stay 16 px shorter.

## Voice clips
sys1 $BC60 plays clip $202C (table $BCF9, 0x40 and a few more records), mode in Y: 1 waits for the end, 2 loops (music). English
subtitles: `subs` in vwf.s, called from the stubs at main $853D and from the frame wait $3C7B. $3C76 waits for the field's screen
interrupt, which shops switch off: never wait on it in a hook.

## Test shortcuts
`tools/lua/call.lua` (shop, menu, teleport from the field), `warp.lua` (start on any map), `prints.lua` (strings printed),
`hang.lua` (where a stopped screen loops).

## Movies
Opening data: sectors 0x1D (0x47), 0x65 (0x51), 0xBC (0x15), 0xD1 (0x12). Ending: 0xE6 (0x50), 0x136 (0x36), 0x16C (0x5F), 0x1CB (0x54).
Picture slideshows over voiced CD audio. English layer: `tools/asm/movie.s` + `tools/movies.py`, one 8 KB image per movie (sectors
0xB38, 0xB3C) in RAM bank $85: subtitles as sprites (map rows in scenes whose own sprites fill the lines), text cards, staff roll.
Subtitle times: never the start times of whisper's .srt, which reach back over the silence before a line (v1.0 was up to 8 s early).
Measure with whisper-cli on overlapping 9 s windows, `-nfa -dtw large.v3 -ojf` (`t_dtw` of the first token), checked against
`whisper-vad-speech-segments`; the detector misses high voices and voices over music.
Jump to a part: `PROBE=part PART=2 AT=40EF` (opening) or `AT=4016` (ending). To reach the ending from boot: `TM2_JMP="C054:C07E:a90085fc"` and both Run presses.
