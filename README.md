# Kaisoku Tenshi - The Rapid Angel (PlayStation): English translation

An unofficial fan translation of Techno Soleil's 1998 PlayStation game *Kaisoku Tenshi - The Rapid Angel*
(快速天使, SLPS-01553), a comical beat-'em-up with voiced story scenes. The patch holds no game data: you need
your own copy of the Japanese disc.

![Opening](docs/media/intro.gif)

| | |
|---|---|
| ![Title](docs/media/title.png) | ![Character select](docs/media/select.png) |
| ![Letter home](docs/media/night.png) | ![Bedroom](docs/media/bedroom.png) |
| ![Studying](docs/media/office.png) | ![Rapid Angel](docs/media/shop.png) |
| ![Door plate](docs/media/plate.png) | ![Ending](docs/media/ending.png) |
| ![Staff roll](docs/media/credits.png) | |

## Translation status

| Part | Status |
|---|---|
| Story scenes and in-stage dialogue, every route (Natsumi, Ayane, Haruna, Karin, the Hired Sword), choices | English (about 2,500 lines) |
| Menus drawn as pictures (title, options, best-score table, pause, character select, stage results, TIME UP) | English |
| Signs, captions and props in story scenes and endings, readable signs in the stages | English |
| Memory card and item messages | English |
| Staff credits | English, Western name order |
| Voiced intro video (Natsumi's business log) | English subtitles (v1.1) |
| Voices in story scenes | Japanese, unsubtitled (as in the original) |
| The 快速天使 logo, small background clutter in a few stages, on-screen text in the intro video (newspaper, signs, graph labels) | Japanese |

Names follow Japanese order with no honorifics; 社長 is "Boss Karin" or "President Karin" by context.

## Patching

Download the release zip: one xdelta patch plus `README.txt` with step-by-step instructions. Only Track 1
changes. Apply the patch to Track 1 with any xdelta3 patcher (Delta Patcher, xdelta UI, or
`xdelta3 -d -B 1073741824 -s ORIGINAL PATCH OUTPUT`), put the result in place of Track 1 under the original file
name, and load your original `.cue`. A single-`.bin` dump won't work.

Base image ([Redump](http://redump.org/), BIN/CUE, two tracks):

| Track | File | Size | CRC32 | SHA-1 |
|---|---|---|---|---|
| 1 | Kaisoku Tenshi - The Rapid Angel (Japan) (Track 1).bin | 252,087,360 | 4d764ac0 | 70b46818d132af4559aa5b143a3543189536b048 |
| 2 | Kaisoku Tenshi - The Rapid Angel (Japan) (Track 2).bin | 41,296,416 | 9dc04291 | e7d858ebd9c058ee3aa2165763716d5ce184778a |

The patched Track 1's hashes are in the zip's README.

Tested in PCSX-Redux. Start from a cold boot: savestates made before patching keep the old code and won't show
the translation.

## Known issues

- Tested headless with a scene-warp tool (`tools/debug/`), not by a full human playthrough. Six stage scripts
  could not be reached that way (Ayane 23 and 37, Haruna 23 and 35, Natsumi 23 and 24); their text passes the
  width checks but hasn't been seen in game.
- Lettering on the background clutter listed above is still Japanese.

## Building from source

Needs Python 3 (with capstone and Pillow), `xdelta3`, and the original disc in `rom/` (hashes in `rom.sha1`).

    python3 tools/disc.py "rom/Kaisoku Tenshi - The Rapid Angel (Japan) (Track 1).bin" x work/disc
    python3 -X utf8 tools/check.py         # tests + text lint
    .venv/bin/python tools/build.py        # -> build/Kaisoku Tenshi - The Rapid Angel (English).cue
    .venv/bin/python tools/make_patch.py   # -> build/release

How it works: `docs/re/` and `docs/status.md` (script bytecode, ASCII-pair glyph hooks, graphics re-import,
the debug warp).

## Credits

- Translation, hacking and testing: Antoine Clerc-Renaud.
- Made with the help of AI (Anthropic's Claude) for reverse engineering, tools, translation drafts and review.
- Fonts: [M+ 1p](https://github.com/coz-m/MPLUS_FONTS) by the M+ FONTS Project (SIL OFL 1.1).

If you enjoy it: [ko-fi.com/second_save](https://ko-fi.com/second_save)

*Kaisoku Tenshi - The Rapid Angel* belongs to Techno Soleil and its other rights holders. This is an
unofficial, non-commercial fan work, not affiliated with or endorsed by them. No pre-patched images, please.

## Licence

Tools and docs: MIT (see LICENSE). Fonts: their own licence (`fonts/OFL.txt`). The game itself is not included.
