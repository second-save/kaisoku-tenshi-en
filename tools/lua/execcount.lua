-- Count executions of text routines (EXEC_LIST overrides): BIOS 16px glyph, KANJI 12px glyph, Krom2RawAdd wrapper, box renderer.
local addrs = {0x8006D484, 0x8006D6A4, 0x80098E04, 0x80077174, 0x80076ED4}
local n = {}
for _, a in ipairs(addrs) do
  n[a] = 0
  L.on_exec(a, function() n[a] = n[a] + 1 end)
end
L.on_frame(function(f)
  if f % 100 == 0 then
    local s = {}
    for _, a in ipairs(addrs) do s[#s + 1] = string.format("%X=%d", a, n[a]) end
    L.log("f" .. f .. " " .. table.concat(s, " "))
  end
end)
