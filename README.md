# Fray CD: In Magical Adventure - Xak Gaiden (PC Engine), English translation

English fan translation of **Fray CD** (フレイCD サーク外伝, Micro Cabin, 1994, Super CD-ROM²), the comic spin-off of the
Xak series. Fray has just finished three years at the magic academy to travel with the hero Latok. Then she hears that he
is wanted as a kidnapper, skips her own graduation and runs off to find out the truth.

![Fray CD in English](docs/media/fray-cd-en.gif)

| | | |
|---|---|---|
| ![Title](docs/media/01_title.png) | ![Opening](docs/media/02_opening.png) | ![Latok](docs/media/03_latok.png) |
| ![Village](docs/media/04_village.png) | ![Alseides](docs/media/05_alseides.png) | ![Squid](docs/media/06_squid.png) |
| ![Water dragon](docs/media/07_dragon.png) | ![Volcano](docs/media/08_volcano.png) | ![Pyralis](docs/media/09_pyralis.png) |
| ![Shop](docs/media/10_shop.png) | ![Status](docs/media/11_status.png) | ![Staff roll](docs/media/12_staff_roll.png) |

## Translation status

| Part | Status |
|---|---|
| Story, townspeople, shops, items, menus, saves | English |
| Opening, ending and voiced scenes | Japanese voices, English subtitles |
| Text drawn as graphics: status screen, loading picture, opening text card | English (redrawn) |
| Staff roll | English |
| Shopkeepers' "Welcome!" and "Thank you!", Fray's shout when she teleports | Japanese voice only |

A new translation from the Japanese, without honorifics. It is separate from eadmaster's earlier patch for this game and
uses none of its script. It is made for an unmodified System Card 3.0.

The [instruction manual](docs/fray-cd-manual-en.pdf) is in English too (PDF, 20 pages).

## Applying the patch

You need your own dump of the Japanese disc (Redump layout: one `.cue` and 56 tracks). Only Track 02 changes.

| Track 02 | Size | CRC32 | MD5 | SHA-1 |
|---|---|---|---|---|
| Original | 7,632,240 | `f4306872` | `c5421b0308124f096d15dc2dbf458d4c` | `b040ab335de13696adcebe7219a6b441f7068b9f` |
| Patched | 7,632,240 | `bfbad14d` | `b8b0cd185c3580d784b1bac4c4dbee03` | `2675b8c56fe00e5845b962c76ebec91978767367` |

Download the zip from the [Releases page](https://github.com/second-save/fray-pcecd-en/releases/latest) and apply
`fray-cd-en.xdelta` with [Delta Patcher](https://github.com/marco-calautti/DeltaPatcher) or
[xdelta3](https://github.com/jmacd/xdelta):

```
xdelta3 -d -s "In Magical Adventure - Fray CD - Xak Gaiden (Japan) (Track 02).bin" fray-cd-en.xdelta "Track 02 English.bin"
```

Give the result the name of the original Track 02 (keep a copy of the original) and start the original `.cue`.

## Known issues

- Tested in the Mesen emulator only, not on real hardware. The story messages, the shops, saving and loading, both movies and
  the start of three boss fights were checked on screen, but the game was not played through from start to finish.
- The subtitles were written from speech recognition of the voices, so a few lines may be slightly off.
- Two staff names are best readings of the kanji: Hideaki Ito (栄晃) and, in the manual, Masashi Kato (雅史).

Please [report](https://github.com/second-save/fray-pcecd-en/issues) anything odd, with a screenshot.

## Building from source

Put your dump in `rom/` (see `rom.sha1`) and turn the data track into `work/t02.iso` with `tools/bin2iso.py`, then:

```
python3 -X utf8 tools/build.py          # build/en/fray_en.cue
python3 -X utf8 tools/release.py 1.1    # dist/: patch and README
```

Needs Python 3 and wla-huc6280; xdelta3 for the release. How the disc works: `docs/re/README.md`. The Japanese script is
not in this repository.

Unofficial fan work, not affiliated with the game's owners. No game data is included in this repository; do not ask for ROMs
or pre-patched images. Translated with AI assistance (Claude) and checked in the emulator. Code: MIT. Fonts:
`docs/fonts.md`.

If you enjoy it: [ko-fi.com/second_save](https://ko-fi.com/second_save)
