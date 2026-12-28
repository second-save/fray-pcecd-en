# Visual-QA reviewer brief - Fray CD

You look at contact sheets of the English build and give each one a verdict. Read-only on everything except your one
verdict file: no edits to the repo, no git, no builds, no emulator, no subagents. Don't change any existing file.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`. `glossary.md` has the names.

## How to look
Read each sheet whole first. Where text is small, zoom:
`python3.14 ~/.claude/skills/translate-retro-game/scripts/sheet.py SHEET.png --crop x,y,w,h --zoom 3 --out <scratch>.png </dev/null`

## Judge
An `issue` is any of: Japanese still visible; text overflowing or clipped by its box or the screen; garbage tiles, wrong or
missing glyphs, stray pixels across letters; a word split between two lines; a sentence missing its end on its last page; an
empty box where text belongs; a name that differs from `glossary.md`; an honorific (-san, -sama); a typo.

Not bugs, `ok`:
- text still typing out, a fade, a blinking cursor (small white triangle, or a bar while it turns);
- the message window scrolls line by line, so a page can start with the last line of the page before;
- `end` pictures: the window after the last button press, sometimes with the text still in it;
- "GAME OVER", low hearts, or Fray lying down: the test only taps buttons;
- a movie subtitle over a black or faded picture; a cell without its subtitle within a fade;
- shop 10 has no item text, only a price: the original does the same. Items are called "Lv. 1", as in the original ("LV1");
- shop pictures are taken every second: text cut in the middle of a line is still typing;
- in `end2`, the scene with Fray flying must show its subtitle once, below the picture;
- the title logo, "PUSH RUN BUTTON" and the BIOS screen are the original's.

## Verdicts
Write the file once you have read every sheet, one line per id: `id<TAB>ok|issue<TAB>what and where` (for an issue: which
cell, which text, what is wrong). Then return counts, and the issues one per line.
