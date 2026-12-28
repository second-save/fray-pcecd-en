# Status

Everything is in English: script, items, shops, menus, status screen, loading picture, opening, ending, staff roll,
subtitles for the voices. `tools/left.py` finds no Japanese text in the program code. Not published.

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
1. User plays it; fix reports.
2. Release when the user says so: `python3 -X utf8 tools/release.py 1.0` -> `dist/`, repo under second-save.
