-- Log any execution inside candidate dead functions (NEVER_LIST = {{lo, hi}, ...}); proves free space is unused.
local list = NEVER_LIST or {{0x80075CCC, 0x80076728}, {0x80068890, 0x80068E64}, {0x800682D4, 0x80068890}}
for _, r in ipairs(list) do
  L.on_exec(r[1], function() L.log(string.format("f%d EXEC %08X", L.frame, r[1])) end)
  L.on_exec(r[1] + 0x40, function() L.log(string.format("f%d EXEC %08X", L.frame, r[1] + 0x40)) end)
end
