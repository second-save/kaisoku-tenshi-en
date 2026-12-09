# Kaisoku Tenshi - The Rapid Angel (PS1, SLPS-01553) English translation

- Read `docs/status.md` (progress), `docs/decisions.md` (rulings), `glossary.md` before working.
- Original disc: `rom/` (hard links, sha1 in rom.sha1, never commit). Extracted files: `work/disc/`.
- Python: `python3 -X utf8`; `.venv/bin/python` when capstone/Pillow are needed (symlink to Segare Ijiri's venv).
- Skill: `python3 tools/skill.py` (non-plugin install at ~/.claude/skills/translate-retro-game).
- Hooks: `git config core.hooksPath tools/hooks` (pre-commit runs `tools/check.py`).

## Commands
- Extract disc: `python3 tools/disc.py "rom/Kaisoku Tenshi - The Rapid Angel (Japan) (Track 1).bin" x work/disc`
- Extract strings (keeps English): `python3 -X utf8 tools/extract.py` -> `text/script.tsv` (id, kind, jp, en)
- Check (tests + lint): `python3 -X utf8 tools/check.py`
- Build: `python3 tools/build.py` (`--marker` = ids + ruler) -> `build/Kaisoku Tenshi - The Rapid Angel (English).cue`
- Boot/QA: `CUE="$PWD/build/...(English).cue" tools/run.sh $PWD/work/qa/NAME --route tools/routes/natsumi_intro.txt --frames 7000 --shot-every 30`
  (shared native PCSX-Redux: `ln -s ~/develop/tools/pcsx-redux tools/redux`; OpenBIOS; scratch card work/qa/card1.mcd).
  Japanese games confirm with circle; Start at character select skips the intro scene.

## Engine facts (details in docs/re/)
- Story text = event scripts `CHR/{NATU,AYA,HARU,KARI,YAT}_EV.ARC` (TSar archives of .SCR bytecode), `tools/scr.py`.
  ARC cap 0x8800 bytes (fatal "SCRIPT BUFFER OVER" above it). Files may not move: the EXE has a file table (name, LBA, size).
- Text drawn 2 bytes per cell with the 12-px font in `BIN/KANJI.OL`. Hook (`tools/hook.py`, in the overlay's last-sector
  slack) draws a cell whose first byte < 0x80 as two 6-px ASCII letters (`tools/font6.py`; 0x7F = ellipsis).
- Scene box: 21 cells = 42 letters per line; consecutive 02 ops are one paragraph (merged into one unit by extract.py).
  Line breaks = cell `0D 0A`, inserted by `tools/wrap.py`; never at a full 21-cell line (engine wraps by itself).
- EXE strings use the BIOS 16-px font: English as full-width SJIS (`tools/exetext.py`, `text/exe.tsv`).
