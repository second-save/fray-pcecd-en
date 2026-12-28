# Fray CD (Xak Gaiden): English translation (PC Engine Super CD-ROM²)

A fan translation of *In Magical Adventure: Fray CD - Xak Gaiden* (Micro Cabin, 1994) for the PC Engine, the CD version
of the comic spin-off of the Xak series: the young sorceress Fray leaves the magic academy to follow the hero Latok.

| | | |
|---|---|---|
| ![](docs/media/01_title.png) | ![](docs/media/02_opening.png) | ![](docs/media/03_squid.png) |
| ![](docs/media/04_pyralis.png) | ![](docs/media/05_shop.png) | ![](docs/media/06_staff_roll.png) |

## Translation status

| Part | Status |
|---|---|
| Story, townspeople, shops, items, menus, saves | English |
| Opening, ending and voiced scenes | Japanese voices, English subtitles |
| Text drawn as graphics: status screen, loading picture, opening text card | English (redrawn) |
| Staff roll | English |
| Shopkeepers' "Welcome!" and "Thank you!", Fray's shout when she teleports | Voice only, no subtitle |

No honorifics. A new translation from the Japanese. It works with an unmodified System Card 3.0.

## Applying the patch

You need your own dump of the Japanese disc (Redump layout: a `.cue` and 56 tracks). Only Track 02 changes. Its SHA-1
before patching is `b040ab335de13696adcebe7219a6b441f7068b9f`.

    xdelta3 -d -s "In Magical Adventure - Fray CD - Xak Gaiden (Japan) (Track 02).bin" fray-cd-en.xdelta "Track 02 English.bin"

Give the result the name of the original Track 02 and start the original `.cue`.

## Building from source

Put the dump in `rom/` (see `rom.sha1`), extract the data track to `work/t02.iso` with `tools/bin2iso.py`, then:

    python3 -X utf8 tools/build.py          # build/en/fray_en.cue
    python3 -X utf8 tools/release.py 1.0    # dist/: patch and README

Needs Python 3 and wla-huc6280; `xdelta3` for the release. The Japanese text and game data are not in this repository.

## Credits

Translation and tools: second-save. The game belongs to its owners. Code: MIT. Support: [Ko-fi](https://ko-fi.com/second_save)
