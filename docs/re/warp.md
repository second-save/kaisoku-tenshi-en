# Debug warp (tools/debug/warp.lua)

Cold boot, route `tools/routes/natsumi_to_intro.txt` (title -> Game Start -> Natsumi -> her intro), then the Lua hooks
change what loads. Needs `--debugger` (exec hooks run in the interpreter only). Debug only: nothing goes into the build.

```
CUE="$PWD/build/Kaisoku Tenshi - The Rapid Angel (English).cue" tools/run.sh $PWD/work/qa/w \
  --route tools/routes/natsumi_to_intro.txt --frames 9000 --debugger --mash 56 --mash-key circle \
  --script tools/debug/warp.lua --var CHAR=3 --var "SWAPS='41:42'" --var NOWAIT=1 --shot-every 30
```

| var | effect | engine fact |
|---|---|---|
| `CHAR=n` | 0 Natsumi, 1 Ayane, 2 Haruna, 3 Karin, 4 Hired Sword (Karin and Hired Sword are locked on a new game) | every character load goes through 0x8006F4F0(char, flags); id word 0x801E838C (0x801E8220+0x16C). char 3 sets 0x800D0318 (Karin's own area table 0x800B39E4), 4 sets 0x800D0354 |
| `AREA=n SUB=m` | the next stage load uses area n, sub-area m | state struct 0x800E16A0: +0x475 area, +0x474 sub-area, +0x477 = 0x80063F3C(area)+sub = index into the 120-byte area table 0x800B2724; read at 0x8006DFE8 |
| `SCRIPT=n [FROM=f]` | the first start of script f (default 41) runs n | scripts start through 0x80078364(idx); 41 = character intro, 0 = stage 1 start (called from the area overlay) |
| `SWAPS='41:3,0:33'` | several one-shot swaps | |
| `QUEUE='5,11'` | when a script ends (op 01), jump to the next listed script | script struct (s3 in the dispatcher 0x80078788): +0x264 base, +0x268 PC; pointer table 0x800E7E90 |
| `NOWAIT=1` | ops 18 (event wait), 1A (condition wait), 03 (move) become 06 no-ops when reached | lets out-of-context stage scripts run to the end |

Watchdog: in a QUEUE run, a script whose PC doesn't move for 400 frames is skipped (`queue script n (stalled)` in log.txt).

Script map (per ARC; S = scene box, s = stage box): 41 intro, 42/43 endings, 5/11/35 story scenes, most others are
in-stage talk. Hired Sword (YAT) has no intro: its stage starts with script 0.

## Tour
`python3 tools/debug/tour.py [--only NATU-scene,...]` runs every script of every character (scene scripts in the intro's
place, stage scripts from stage 1's start) and writes contact sheets to work/qa/tour/<ARC>-<kind>[~n]/. Scripts that stall
are retried from a fresh boot (`~1`, `~2`...).
