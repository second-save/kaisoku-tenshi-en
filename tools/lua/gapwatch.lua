-- Which 64-byte blocks of 0x801D8218-0x801D8EE8 (between the staff-roll string buffer and STAFF.OL) are touched
-- after frame GAP_FROM (default 4800, after the boot RAM clear)? Logs the first access per block with its PC.
local seen = {}
local function hit(kind) return function(a)
  local b = (a & 0x1fffffff) >> 6
  if L.frame > (GAP_FROM or 4800) and not seen[kind .. b] then
    seen[kind .. b] = true
    L.log(string.format("f%d %s %08x pc %08x", L.frame, kind, a, L.pc()))
  end
end end
L.on_write(0x801D8218, 0x801D8EE7, hit("w"))
L.on_read(0x801D8218, 0x801D8EE7, hit("r"))
