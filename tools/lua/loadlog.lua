-- Log every file load through the game's loader 0x80067B80(name, flag, dest) and every script op 2D/13: frame + name.
local ffi = require("ffi")
local function str(addr)
  local m = PCSX.getMemPtr()
  local s, a = {}, addr - 0x80000000
  for i = 0, 40 do local c = m[a + i]; if c == 0 then break end; s[#s + 1] = string.char(c) end
  return table.concat(s)
end
L.on_exec(0x80067B80, function()
  local r = PCSX.getRegisters().GPR.n
  L.log(string.format("f%d load %s -> %08X", L.frame, str(r.a0), r.a2))
end)
