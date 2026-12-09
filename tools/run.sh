#!/bin/sh
# run.sh OUTDIR [emu.py args...]: boot the original (or $CUE) headless in the shared native PCSX-Redux
# (~/develop/tools/pcsx-redux, linked as tools/redux) with OpenBIOS and a scratch card.
R="$(cd "$(dirname "$0")/.." && pwd)"; OUT="$1"; shift
CUE="${CUE:-$R/rom/Kaisoku Tenshi - The Rapid Angel (Japan).cue}"
SKILL="${TRANSLATE_SKILL:-$HOME/.claude/skills/translate-retro-game}"
exec python3 "$SKILL/scripts/emu.py" "$CUE" --emu "$R/tools/redux/pcsx-redux" --out "$OUT" \
  --bios "$R/tools/redux/openbios.bin" --sav "${CARD:-$R/work/qa/card1.mcd}" "$@"
