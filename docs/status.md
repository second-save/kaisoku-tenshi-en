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

- 2026-12-10: debug warp (tools/debug/warp.lua, docs/re/warp.md) + tour (tools/debug/tour.py): every character's
  scenes, stage scripts (6 per job), both endings + staff roll. Fixes from it: phone/radio window (op 13 type 6) is
  16 cells (216 lines re-wrapped); no one-word last lines (wrap.py, 239 lines); credits as ASCII pairs; staff-roll
  string buffer limit 0x800 -> 0x900 in STAFF.OL (English credits crashed with STRING BUFFER OVER at the end).
  Warp artefacts, same on the JP disc: AYA/HARU ending 42 and KARI ending 43 stop on the CON-GRATS picture,
  texture page behind HARU ending 43, game drops into a stage after the roll.

## Next
- 2026-12-10 tour visually reviewed (141 sheets, 6 reviewers); fixes after it (explicit line breaks, 2A reset, 2 text
  edits) spot-checked only, not re-toured. Release zip rebuilt. Not reached by the warp:
  stage scripts AYA 23/37, HARU 23/35, NATU 23/24 (stall even with op 05 skipped).
- Natsumi's door plate (VIS/OP/N_OPCG2.TA #1, original romaji "Natumi") redrawn as "Natsumi" on the user's ruling
  (tools/gfx_art_plate.py); seen in game.
- Not yet seen in game: area-clear results screen, TIME UP colours.
- Publishing (second-save/kaisoku-tenshi-en) waits for the user's OK.

## FMV (2026-12-10, after v1.0)
- OP0.STR (Natsumi's voiced business log, after the OPENING.STR song) had no subtitles: text/op0.ass (whisper
  large-v3 timings; surname "Takashimada" by ear only), burned in by tools/fmvsubs.py (build.py runs it; jPSXdec
  whole-frame replace, black box on the macroblock grid; partial-replace kept the coarse quantization = mush).
  Decoded back: mean error <= 3 on all 1298 frames; seen playing in PCSX-Redux (tools/routes/op_movie.txt).
  OPENING.STR is the song (not subtitled). On-screen Japanese in OP0 (signs, newspaper, graph labels) not covered.
  Released as v1.1 (build 28502c2b641453fa6f0890698f238fc45ee951a7, patch SHA-1 08bf38ae6d2d2543681f8c46739ff3eda2eb2af2).

## Best-score screen (2026-12-10, after v1.1)
- Options > View Scores (tools/routes/scores.txt). Sprites read from the GPU packets in a RAM dump
  (tools/lua/vramdump.lua): TITLE.TA #1 ばん 32x16 @224,128 -> "."; 最大HIT and 最大滞空 are 64x16 labels stored as
  two 8-row strips (top @80,168 / bottom @160,168; top @0,24 / bottom @96,24) -> "Max Hits" / "Air Time"
  (gfx_label.py style split=X,Y). The "Best Score" box was 32 px tall and erased the HIT strips: now 24 like the
  original. Seen in game. Released as v1.2 (build f1a1f2a879f34a43fb56e2aec6ddb5d99046a188, patch SHA-1
  e992b3050230742deb925329f7a32017a9408d17).

## Published (2026-12-10)
- https://github.com/second-save/kaisoku-tenshi-en, release v1.0 (build 338508878f00f895eaa97408857898f3fdbaaf94,
  patch SHA-1 8d023ff40dffdc63b522667912fee43dacff7716). QA gate passed (141 sheets).
