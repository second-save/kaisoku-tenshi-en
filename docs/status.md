# Status

## Done (2026-12-09)
- Engine: script parser, KANJI.OL 12-px ASCII-pair hook (scenes), stage hook (16-px BIOS path). Script ARCs, YAT and
  STAFF.SCR relocated into the gap after the EXE (LBA 410-482 of 501); RAM buffer at 0x801EC800 (cap 0xC000).
- Rule: every message max 2 rows (3+ rows broke the game flow: "forest bug"). Boxes: scene 42, stage 32, choice 32.
- Script: all 2480 units translated (8 batches), reviewed (no Critical), Important fixes + polish pass merged
  (docs/polish.md all ticked).
- EXE strings (text/exe.tsv, full-width; yes/no prompts as OK/No aligned to the cursor cells).
- Credits (text/staff.tsv -> STAFF.SCR, full-width, Western order; KANJI.OL isn't resident in the staff roll).
- Graphics: tools/gfx.py (RUNL codec, TA rebuild, indexed PNG round trip), tools/gfx_label.py + gfx/labels.tsv
  (menu lettering): title menu, options, pause, TIME UP, character-select names, results labels. Verified in game.
- Writer guard: files may not overwrite directory sectors (build asserts).
- Release: tools/make_patch.py (xdelta, re-apply check, gates on check.py + polish.md), docs/release_readme.txt.

## In progress
- Art redraws by graphics agents (docs/graphics-brief.md): intro signs/captions, ending shop signs, stage signs
  (survey: 28 high-importance textures; low ones like food-stall flags stay Japanese).

## Next
- Re-import art, check TA sizes fit in place, cold-boot QA of intro scenes, then release zip (needs the user's OK
  to publish under second-save).
- Unverified in game: staff roll (full-width credits), area-clear results labels, TIME UP colours.
