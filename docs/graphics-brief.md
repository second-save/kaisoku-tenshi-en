# Graphics brief: Kaisoku Tenshi - The Rapid Angel (PS1)

You redraw Japanese text painted into indexed textures (signs, captions, posters) in English. Repo:
/Users/antoineclerc-renaud/develop/kaisoku-tenshi. Use `.venv/bin/python` (Pillow). Do all the work yourself.

## How images work here
- `.venv/bin/python tools/gfx.py export <disc path> <entry>` writes the original as an indexed PNG to
  `gfx/<disc path>/<entry:02d>.png` (palette = the TIM's CLUT). The build re-imports exactly that file: it must stay
  mode 'P', same size, same palette, and (4-bit TIMs) only indices 0-15. Index 0 is often transparent on PS1.
- Work from the original every time: write `tools/gfx_art_<group>.py` that exports, edits and saves each image, so
  it can be rerun. Edits: inpaint the Japanese (copy/extend surrounding background, or the sign's plain fill), then
  letter English with Pillow and map every new pixel to the nearest colour in that image's palette.
- Fonts: only `fonts/MPLUS1p-Regular.ttf` / `fonts/MPLUS1p-Bold.ttf`. Draw without anti-aliasing on small text
  (< 12 px); for big lettering, draw at 3-4x, downscale, then snap to the palette.
- Byte-identical copies listed in your rows: produce the same PNG at each path.
- Names and terms: glossary.md (Rapid Angel, Hazuki Express, Hazuki Railway, Natsumi...).

## Style
- Match the original lettering's colour, weight and position; keep it readable at 1x on a 320x240 screen.
- Full words; if something cannot fit, use the shortest wording that keeps the meaning and report it.
- Do not touch pixels outside the text areas you list.

## Check every image
`.venv/bin/python ~/.claude/skills/translate-retro-game/scripts/sheet.py NEW.png --compare work/gfx/<orig png> --zoom 2 --out /private/tmp/claude-501/s/186445029265/scratchpad/<name>.png`
and look at it: all Japanese gone, English readable, no smears. Also verify mode/size/palette equal the original.

## You may write only
`tools/gfx_art_<group>.py`, the PNGs under `gfx/` for your rows, and scratch files in
/private/tmp/claude-501/s/186445029265/scratchpad. No other files, no build, no emulator, no git.

## Report (final message)
Rows done (path), rows skipped and why, wording you shortened, anything that looked wrong.
