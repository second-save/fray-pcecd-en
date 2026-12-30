# Status

Everything is in English: script, items, shops, menus, status screen, loading picture, opening, ending, staff roll,
subtitles for the voices. `tools/left.py` finds no Japanese text in the program code.
v1.0 published 2026-12-28: https://github.com/second-save/fray-pcecd-en (the user asked). Trailer and YouTube text in `dist/`.

v1.1 published 2026-12-30: a player reported subtitles up to 8 s early. All 92 movie subtitles re-timed to the voices
(plus clips 29 and 3F), two ending lines given to Millie, release check passed on this build.

Manual in English: `python3.14 tools/manual.py` -> `dist/fray-cd-manual-en.pdf` (20 pages, from the user's scans in `manual/`,
which are not in git), copied to `docs/`. Published with v1.1 on 2026-12-30 at the user's request.

## Seen in the emulator
- Every message of both script modules (`tools/tour.py`), all 14 shops and houses, buying, selling, saving, loading.
- Boss scenes of maps 1, 13, 18 played from their start (`tools/lua/warp.lua`), texts of map 28.
- Opening and ending from start to end, every subtitle (`tools/subshots.py`), staff roll pages.

## Not seen
- A playthrough from start to end. Boss scenes after the fights are won.
- Real hardware.

## Known limits
- Shopkeepers' "Welcome!" / "Thank you very much!" (clips 41-46) and Fray's shout when she teleports (clip 47) have no
  subtitle: those screens have no dialogue window.

## Next
1. Fix reports from players. 2. The YouTube upload is the user's step.

## Test shortcut trap
`warp.lua` skips the entrance of a map. Falling in the water of map 1 then resets the console or goes black: the untouched
Japanese disc does the same. Maps 25 and 40 stay black on both, map 3 resets the original.
