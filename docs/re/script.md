# Event scripts (CHR/*_EV.ARC → .SCR)

Tool: `tools/scr.py` (`parse`, `build`, `read_arc`, `build_arc`; `--selftest`; `dis ARC [idx]`).

## Container: TSar archive

```
0x00 "TSar"  0x04 u8 0x80  0x05 u8 0x02  0x06 u16 count  0x08 u32 0  0x0C u32 0
0x10 + 32*i: u32 offset (from ARC start), u32 size, 24-byte name (not used by the engine)
data: scripts in entry order, each padded to 4 bytes
```
Loader 0x8007a3b0 (arg = character 0..4, name table 0x800b5c7c: NATU, AYA, HARU, KARI, YAT):
reads the file to the temp buffer 0x80130530, **aborts with "SCRIPT BUFFER **** OVER"
(fatal error screen 0x80012f78) if size > 0x8800**, copies it to 0x801b80dc, then
0x800a196c checks the header and fills the pointer table 0x800e7e90 (45 slots) with
`buf + offset`. 0x801b80dc + 0x8800 = 0x801c08dc is the start of another heavily used
structure, so 0x8800 (34816) bytes is a hard limit for the whole ARC.

| ARC | size | free |
|---|---|---|
| AYA_EV | 34452 | **364** |
| HARU_EV | 30744 | 4072 |
| KARI_EV | 31384 | 3432 |
| NATU_EV | 29180 | 5636 |
| YAT_EV | 2996 | 31820 |

Raising it means patching the 0x8800 compare (0x8007a414) *and* moving the buffer
(0x8007a440 lui/addiu 0x801b80dc) somewhere free; not investigated.

Scripts are started by index (0x80078364(idx): PC = base = table[idx]). Nothing else
points into the ARC or into a script: the only writes to the script PC (struct
0x801cda68: +0x264 base, +0x268 PC) are in the interpreter and that start routine.
Per-index byte tables 0x800b5b48 / 0x800b5b74 exist, so keep entry order and count.

## Script encoding

Stream of little-endian u16 words. Jump targets are **absolute byte offsets from the
start of the script** (PC = base + off), always even. Only ops 0x10 and 0x11 hold them.
Op 0x16 skips a fixed 2 words (the following op, always a 0x10) — size-stable.

Text payload is plain Shift-JIS bytes in file order (e.g. `88 BA 89 B9` = 絢音). LEN counts u16 words (2 bytes each) and is
followed by a 0x0000 word. The copier 0x80076ed4 copies 2 bytes at a time and stops at
the first 0 lead byte; LEN is only used to advance the PC.

Control codes inside text: none in the original data (every char is SJIS 0x81xx-0x9fxx /
0xe0xx-0xefxx). The copier does honour a lead byte 0x0D (copies the pair, i.e. `0D 0A`,
as a new line). Explicit newline is op 0x15. The text box auto-wraps by width (struct
0x801cd9c8+0x2a) with a kinsoku table at 0x800b57b8. Single-byte ASCII support in the
renderer 0x80077174 was not checked.

## Opcodes (size in u16 words, opcode included)

Dispatcher 0x80078788, table 0x80010888. "var sel" = 0:+270 1:+272 2:+27a 3:fn 0x8006e978
4:+274 (last menu choice) 5:+276 6:+278 (sub-tables 0x80010940/60/80).

| op | size | meaning / operands |
|---|---|---|
| 00 | 1 | never executed (invalid → error); dead padding after every 0x11 (9 or 11 words) |
| 01 | 1 | end of script (no advance) |
| 02 | LEN+3 | **text**: `02 LEN text 0000` |
| 03 | 4 | move/approach, 3 args, waits |
| 04 | 2 | wait n frames |
| 05 | 2 | call native handler n (table 0x800b5c1c) |
| 06 | 2 | (no-op, skip) |
| 07 | LEN+3 | **text**: literal name label `07 LEN text 0000` |
| 08, 24 | – | re-dispatch without advancing (hang); unused |
| 09-0B,17,19,1B,25-27,2B | – | invalid (error print); unused |
| 0C | 2 | 0x80063cdc(n) |
| 0D | 2 | var1 = *table 0x800b5bb4[n] |
| 0E | 1 | clear text box |
| 0F | 3 | set var: sel, value |
| 10 | 2 | **goto**: `10 OFF` (absolute byte offset) |
| 11 | 4+2N | **switch**: `11 sel N ffff (value OFF)*N`; no match → falls into the 0000 padding |
| 12 | 1 | wait for button |
| 13 | 2 | open/close message window (sub 0x8007980c) |
| 14 | 2+Σ(LEN+3) | **choice menu**: `14 N` then N × `0002 LEN text 0000`; result in var4 |
| 15 | 1 | newline |
| 16 | 3 | `16 sel value`: if var==value skip next 2 words (the following 0x10) |
| 18 | 2 | wait for external event n (advanced by game code via 0x800784dc) |
| 1A | 4 | wait on condition (sel, a, b) |
| 1C | 4 | actor command (slot, cmd, arg) |
| 1D | LEN+4 | **text**: actor name `1D slot LEN text 0000` |
| 1E | 2 | set speaker slot (ffff = none), draws its name |
| 1F | 2 | voice / wait cue n |
| 20 | 2 | set +26c |
| 21 | 2 | 0x8007ce64(n), ffff→0x64 (BGM?) |
| 22 | 1 | 0x8007bdf0 |
| 23 | 3 | 0x8007dbb4(a,b) |
| 28 | 4 | set 3 display params |
| 29 | LEN+4 | **text**: `29 a LEN text 0000` (handler exists; unused in data) |
| 2A | 3 | effect (a,b) |
| 2C | 5 | effect slot setup (4 args) |
| 2D | 2 | load/wait |
| 2E | 3 | effect slot param |

Strings therefore live in ops 02, 07, 14 (items), 1D (and 29, unused). Selftest
(`python3 tools/scr.py --selftest`): all 220 scripts in the 5 ARCs parse exactly to their
end, rebuild byte-identical (ARCs too), and with every string doubled all 340 jump
targets still land on the same logical op.
