# Status

## Done (2026-12-09)
- Recon, script parser (roundtrip-exact), KANJI.OL glyph hook (12-px scenes) + stage hook (16-px BIOS path, ASCII pairs).
- Archives NATU/AYA/HARU/KARI relocated into the gap after the EXE (LBA 410-463), RAM buffer moved to 0x801EC800 (cap 0xC000).
- "Forest bug" solved: a message of 3+ rows broke the game flow (intro jumped to a broken stage). Rule: every message
  max 2 rows. Boxes: scene 42 letters/line, stage 32 letters/line, choice 1 line of 32 (`extract.py` box column).
- EXE strings (text/exe.tsv) in full-width English; memory card text verified at boot.
- Translation: 8 parallel batches (text/src/NN.tsv -> text/batch/NN.tsv, `tools/check_batch.py`).

## Next
- Merge batches (`check_batch.py --merge text/batch/*.tsv`), harmonize names (Dolce surname, Kongou Heavy Industries,
  Hazuki company name, Tank Commander > 12 letters), reviewer pass.
- Build, intro route QA (scene + stage boxes), graphics-text survey (title, area cards, pause menu).
- Release patch (xdelta of Track 1) + README.
