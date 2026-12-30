# Gotchas (for the translate-retro-game skill)

- platform PCE CD: a hook that waits for a frame must use the BIOS wait ($E07B). A frame counter kept by the game's own
  raster handler stops on screens that switch the handler off (shops here): the game hangs there and nowhere else.
- platform PCE CD: re-run every kind of screen after hooking a shared routine, not only the screen the hook is for.
- platform PCE CD: 8x bold (smear by one pixel) of an 8-pixel letter needs 9 columns.
- pipeline §Extract: "string follows a pointer table" rules need a generous distance; a 41-entry table hid its first string.
- translation: boss scenes print the speaker's name with a call of its own. Measure it before wrapping the first line.
- emulator-qa: compare a suspicious screen with the original disc through the same shortcut first; half of them were the shortcut.
- pipeline: an index past the end of a pointer table reads old text as pointers; harmless in the original, garbage once the text moved.
- platform PCE CD: two raster regions can show the same map rows: text put there appears twice.
- emulator-qa: junk seen through a shortcut on both discs is not proof that both behave the same; compare what happens after it.
- emulator-qa: a save made on a map without a save name counts as empty.
- emulator-qa: whisper .srt start times reach back over the silence before a line: subtitles came up to 8 s early. Use DTW word times + voice detection, and compare with the scene changes of the movie.
