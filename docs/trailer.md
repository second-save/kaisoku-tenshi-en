# Trailer

`dist/Kaisoku-Tenshi-EN-Trailer.mp4` (73.5 s, 1080p30), built by `.venv/bin/python tools/trailer.py` (~35 s).
PCSX-Redux here records no sound, so the soundtrack comes from the disc: the opening song (OPENING.STR) as the bed,
the subtitled intro log (OP0.STR) with its own audio in the middle, the song again from 66 s so the finale shot
(movie 74-80 s) lands on "Light my heart".

Sources (all from the English build, regenerate after a rebuild):
- `work/qa/tr_nat`: `CUE=... tools/run.sh $PWD/work/qa/tr_nat --route tools/routes/trailer_natsumi.txt --shot-every 2 --timeout 3000`
  (title, character select, Natsumi's intro scene, stage 1 with dialogue and a fight).
- `work/qa/tour/NATU-ending42` (ending, staff roll; tools/debug/tour.py), `work/qa/scores/final.png`
  (`tools/routes/scores.txt`).
- `work/trailer/{OPENING,OP0}.mkv`: the STR files' raw sectors from the built Track 1 (tools/disc.py), then
  `ffmpeg -f psxstr -i X.STR.raw -c:v libx264 -crf 12 -pix_fmt yuv444p -c:a pcm_s16le X.mkv`.
Story text boxes stay up about a second, so story beats are held stills (frame numbers in the script, picked where
the text is complete).
