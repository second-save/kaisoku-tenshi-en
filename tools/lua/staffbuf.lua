-- Log the staff roll's string-buffer write pointer (struct 0x801CD9C8 +0x14; buffer 0x801D7A18, error at +0x800).
local last = 0
L.on_frame(function(f)
  local m = PCSX.getMemPtr(); local a = 0x801CD9DC - 0x80000000
  local v = m[a] + m[a + 1] * 256 + m[a + 2] * 65536 + m[a + 3] * 16777216
  if v ~= last then last = v; L.log(string.format("f%d buf +0x%x", f, (v - 0x801D7A18) % 0x100000000)) end
end)
