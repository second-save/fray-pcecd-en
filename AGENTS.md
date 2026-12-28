# Fray CD (Xak Gaiden), PC Engine Super CD: English translation

Fresh translation from the Japanese. An older patch exists (eadmaster, GPL-2.0): never read or reuse its script.
Start every session with `docs/status.md`. User rulings: `docs/decisions.md`. Names and terms: `glossary.md`.

## Commands
- Build: `python3 -X utf8 tools/build.py` -> `build/en/fray_en.cue` (`--marker`: every message shows its id; `--allow-missing`)
- Check (also the pre-commit hook; `git config core.hooksPath tools/hooks`): `for t in tests/test_*.py; do python3 -X utf8 $t || exit 1; done`
- Show script messages in the game, page by page: `python3 -X utf8 tools/tour.py build/en/fray_en.cue work/tour/X --module scnA`
- Run headless: `[PROBE=name] TM2_FRAMES=.. TM2_KEYS="600-605:run;900-905:run" tools/run_emu.sh CUE /abs/OUTDIR`
- Release package: `python3 -X utf8 tools/release.py 1.0` -> `dist/`. Screenshots, GIF, trailer: `tools/capture.py clips`, then `python3.14 tools/trailer.py shots|gif|trailer`
- Before a release: `tools/qasheets.py` (its header lists the runs), then the skill's `qa_gate.py` on `work/qa/manifest.tsv`, reviewers with `docs/visual-qa-brief.md`
- Contact sheet: `python3.14 $(python3 tools/skill.py)/scripts/sheet.py DIR --cols 4 --out F`

## Paths
- `rom` -> the original dump, never modified (`rom.sha1`, `tools/check_rom.py`); `work/t02.iso` = data track, 2048-byte sectors
- `text/en/<module>.tsv` = the translation (format: top of `tools/en.py`); `text/jp` = extracted Japanese, not in git
- Emulator: shared Mesen through `tools/mesen` (symlink). `Saves/` holds the user's saves of every game: test runs use their own .cue name and delete only that save.

## Rules
- No honorifics, full names, no abbreviations. Everything in English: menus, items, graphics, subtitles for the voiced scenes, staff roll.
- The patch must work with an unmodified System Card 3.0.
- Edit source with Edit/Write, not heredocs or sed -i (a hook blocks them).
- Nothing is pushed or released without the user's word. Publishing goes under second-save.

## Reverse engineering notes
`docs/re/README.md`: disc layout, text engine, menus, movies.
