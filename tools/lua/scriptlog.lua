-- Log script starts 0x80078364(idx), ARC loads 0x8007a3b0(chr) and file loads, with caller ra.
local function str(addr)
  local m = PCSX.getMemPtr(); local s, a = {}, addr - 0x80000000
  for i = 0, 40 do local c = m[a + i]; if c == 0 then break end; s[#s + 1] = string.char(c) end
  return table.concat(s)
end
L.on_exec(0x80078364, function() local r = PCSX.getRegisters().GPR.n
  L.log(string.format("f%d script %d ra=%08X", L.frame, r.a0, r.ra)) end)
L.on_exec(0x8007a3b0, function() local r = PCSX.getRegisters().GPR.n
  L.log(string.format("f%d arc %d ra=%08X", L.frame, r.a0, r.ra)) end)
L.on_exec(0x80067B80, function() local r = PCSX.getRegisters().GPR.n
  L.log(string.format("f%d load %s ra=%08X", L.frame, str(r.a0), r.ra)) end)
L.on_exec(0x80063a00, function() local r = PCSX.getRegisters().GPR.n
  L.log(string.format("f%d areasnd %d ra=%08X", L.frame, r.a0, r.ra)) end)
L.on_exec(0x80062e14, function() local r = PCSX.getRegisters().GPR.n; local m = PCSX.getMemPtr()
  L.log(string.format("f%d areaload a0=%08X idx=%d ra=%08X", L.frame, r.a0, m[r.a0 - 0x80000000 + 0x477], r.ra)) end)
