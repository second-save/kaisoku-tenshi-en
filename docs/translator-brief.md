# Translator brief: Kaisoku Tenshi - The Rapid Angel (PS1, 1998)

Comical beat-'em-up with fully voiced visual-novel cutscenes. Three young women (Natsumi, Ayane, Haruna) work
for Rapid Angel, a tiny express delivery company run by their boss Karin; deliveries drag them into a
conspiracy of mad scientists, corrupt bigwigs, wizards and bandits. Tone: slapstick, puns, banter, anime
energy. Each heroine has her own route (NATU = Natsumi, AYA = Ayane, HARU = Haruna, KARI = Karin's route,
YAT = the hired swordsman's short route).

## Your input and output
- Input: `text/src/NN.tsv` (id, kind, box, jp), in script order. Read `glossary.md` first.
- Output: `text/batch/NN.tsv`, one line per input id: `id<TAB>English`. Every id, no header needed.
- Check: `python3 -X utf8 tools/check_batch.py text/batch/NN.tsv` must exit 0 before you finish.
- Touch nothing else. New proper nouns: list them in your final report (Japanese, English, first id);
  don't edit glossary.md (other translators run in parallel).

## Kinds
- `name` (op 1D) / `label` (op 07): a speaker name shown on the box. Use the glossary spelling; <= 12 letters.
- `text`: one spoken line or narration. The speaker is the most recent `label`/`name` above it.
- `choice`: a player choice, one line.

## Hard limits (the game breaks or clips past them)
- ASCII only (letters, digits, punctuation, straight quotes). Use `…` for ellipsis (it becomes one glyph);
  no other Unicode, no full-width characters, no tabs.
- `scene` box: max 2 lines of 42 letters (the tool word-wraps; total about 80 letters).
- `stage` box (in-level banter): max 2 lines of 32 letters (about 60 letters). Be punchy.
- `choice`: max 32 letters, one line.
- Never more than 2 lines: longer lines broke the game's flow in testing. If it doesn't fit, rephrase
  tighter; don't drop meaning that matters for the plot, drop filler.

## Style
- Natural, playful English dialogue; keep each character's voice (Ayane's haughty "Ohohoho!", Haruna's
  naive sweetness, Natsumi's bluntness). Jokes and puns keep their punch even if the literal meaning shifts.
- No honorifics; names exactly as in the glossary. 社長 = "Boss" (address) / "the boss".
- Proverbs/idioms: an English equivalent that fits the joke.
- Sound effects and grunts: short English equivalents ("Eek!", "Hmph.", "Whoa!").
- Keep sentence-final punctuation; `…` for trailing off.
