-- Warp: when the story loads its next stage (0x8006DFE8 reads state+0x475), replace area/sub-area once.
-- Globals (--var): AREA (0-based area, +0x475), SUB (sub-area, +0x474, default 0), GOD (pin the timer/HP).
-- State struct 0x800E16A0 (docs/re/warp.md). Character comes from the route (character select).
local ST = 0x800E16A0 - 0x80000000
local done = false
L.on_exec(0x8006DFE8, function()
  if done or AREA == nil then return end
  local m = PCSX.getMemPtr()
  m[ST + 0x475] = AREA; m[ST + 0x474] = SUB or 0
  done = true
  L.log(string.format("f%d warp area=%d sub=%d", L.frame, AREA, SUB or 0))
end)
L.on_exec(0x80078364, function() L.log(string.format("f%d script %d", L.frame, PCSX.getRegisters().GPR.n.a0)) end)
-- SCRIPT=n: the first script start with index FROM (default 41 = character intro; 0 = stage start) runs n instead.
-- SWAPS='41:3,0:33': several one-shot swaps, in any order (each fires once, on the first start of its FROM index).
local swaps = {}
if SCRIPT ~= nil then swaps[FROM or 41] = SCRIPT end
if SWAPS ~= nil then for f, t in string.gmatch(SWAPS, "(%d+):(%d+)") do swaps[tonumber(f)] = tonumber(t) end end
L.on_exec(0x80078364, function()
  local r = PCSX.getRegisters().GPR.n
  local from = r.a0; local to = swaps[from]
  if to == nil then return end
  r.a0 = to; swaps[from] = nil
  L.log(string.format("f%d swap script %d -> %d", L.frame, from, to))
end)
L.on_exec(0x8007a3b0, function() L.log(string.format("f%d arc %d", L.frame, PCSX.getRegisters().GPR.n.a0)) end)
-- CHAR=n (0 Natsumi, 1 Ayane, 2 Haruna, 3 Karin, 4 Hired Sword): force the character on every load through 0x8006F4F0
-- (also sets its id word 0x801E838C), so locked characters work from a new game.
L.on_exec(0x8006F4F0, function()
  if CHAR == nil then return end
  local r = PCSX.getRegisters().GPR.n
  r.a0 = CHAR
  local m = PCSX.getMemPtr(); local a = 0x801E838C - 0x80000000
  m[a] = CHAR; m[a + 1] = 0; m[a + 2] = 0; m[a + 3] = 0
end)
-- NOWAIT=1: script ops that wait on the stage (18 event, 1A condition, 03 move, 05 native
-- handler: some never return outside their stage) become no-ops (06) when reached,
-- so a stage script swapped in out of context runs to its end. Debug only: actors may not move.
-- QUEUE='5,11,35': when the running script ends (op 01), jump to the next one in the list (pointer table 0x800E7E90).
local queue = {}
if QUEUE ~= nil then for v in string.gmatch(QUEUE, "%d+") do queue[#queue + 1] = tonumber(v) end end
local st, lastpc, lastmove = nil, 0, 0
local function jump(m, p, nx, why)
  local t = 0x800E7E90 - 0x80000000 + 4 * nx
  for i = 0, 3 do m[p - 4 + i] = m[t + i]; m[p + i] = m[t + i] end   -- +0x264 base, +0x268 PC
  L.log(string.format("f%d queue script %d%s", L.frame, nx, why))
end
-- Watchdog: a queued run whose script PC hasn't moved for 150 frames skips to the next script.
L.on_frame(function(f)
  if st == nil or #queue == 0 or f - lastmove < 150 then return end
  lastmove = f
  jump(PCSX.getMemPtr(), st, table.remove(queue, 1), " (stalled)")
end)
L.on_exec(0x80078788, function()
  local r = PCSX.getRegisters().GPR.n
  local m = PCSX.getMemPtr()
  local pc = 0
  local p = r.s3 - 0x80000000 + 0x268
  pc = m[p] + m[p + 1] * 256 + m[p + 2] * 65536 + m[p + 3] * 16777216 - 0x80000000
  local op = m[pc] + m[pc + 1] * 256
  st = p
  if pc ~= lastpc then lastpc = pc; lastmove = L.frame end
  if op == 0x01 and #queue > 0 then
    jump(m, p, table.remove(queue, 1), "")
    lastmove = L.frame
    return
  end
  if NOWAIT == nil then return end
  local n = ({[0x18] = 1, [0x1A] = 2, [0x03] = 2, [0x05] = 1})[op]
  if n == nil then return end
  for i = 0, n - 1 do m[pc + 4 * i] = 6; m[pc + 4 * i + 1] = 0 end
  L.log(string.format("f%d nowait op %02X", L.frame, op))
end)
-- ENDING=1 (script 42) / ENDING=0 (script 43): when the character's ARC loads, the intro routine 0x80066E14 is replaced
-- in RAM by a stub that runs the ending routine 0x800673A0 (it picks its pictures and 42/43 from state+0x483), then
-- loads VIS\ED\STAFF.OL and runs the staff roll 0x801D8F14, as the game does at 0x80012C38-0x80012C6C.
-- Stub source: see docs/re/warp.md (assembled with tools/mips.py at 0x80066E14).
local STUB = "e8ffbd271000bfafe89c010c000000000a80043cd83084240180053c500aa58c1380183c049f010c30050627f2cb010c00000000c563070c000000001000bf8f0800e0031800bd27"
L.on_exec(0x8007A3B0, function()
  if ENDING == nil then return end
  local m = PCSX.getMemPtr()
  m[0x800E16A0 - 0x80000000 + 0x483] = ENDING
  local a = 0x80066E14 - 0x80000000
  for i = 0, #STUB / 2 - 1 do m[a + i] = tonumber(STUB:sub(2 * i + 1, 2 * i + 2), 16) end
end)
