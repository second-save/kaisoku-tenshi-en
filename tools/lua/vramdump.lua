-- At frame DUMP_AT: dump VRAM (OUT/vram.vram.bin, 1024x512 halfwords in the first 1 MB) and main RAM (OUT/ram.bin).
L.on_frame(function(n) if n == DUMP_AT then L.dump_ppu("vram"); L.dump_ram("ram.bin") end end)
