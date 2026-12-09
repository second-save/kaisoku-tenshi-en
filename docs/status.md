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

- Art redraws (intro signs/captions/slip, ending signs/wreaths, stage signs) by graphics agents; intro visual QA ok
  after the continued-text newline fix and OK/No padding.
- Release v1.0 zip built locally: build/release/Kaisoku_Tenshi_EN_v1.0.zip (not published).

## Next
- Not yet seen in game: staff roll, endings, Ayane/Haruna/Karin/Hired Sword routes past their first scene,
  area-clear results screen, TIME UP colours. No debug warp tool yet (phase 2 skipped): add one before deeper QA.
- Publishing (second-save/kaisoku-tenshi-en) waits for the user's OK.
