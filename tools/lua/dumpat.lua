-- dumpat.lua: VRAM (64 KB) + palette (1 KB) + picture at chosen frames. Env: DUMP_AT = "100,200". OUT/vNNNNNN.bin, .png
local OUT = os.getenv("TM2_OUT")
local want, f = {}, 0
for n in (os.getenv("DUMP_AT") or ""):gmatch("%d+") do want[tonumber(n)] = true end
emu.addEventCallback(function()
  f = f + 1
  if not want[f] then return end
  local t = {}
  for i = 0, 0xFFFF do t[#t + 1] = string.char(emu.read(i, emu.memType.pceVideoRam)) end
  for i = 0, 0x3FF do t[#t + 1] = string.char(emu.read(i, emu.memType.pcePaletteRam)) end
  local h = io.open(string.format("%s/v%06d.bin", OUT, f), "wb"); h:write(table.concat(t)); h:close()
  h = io.open(string.format("%s/v%06d.png", OUT, f), "wb"); h:write(emu.takeScreenshot()); h:close()
end, emu.eventType.endFrame)
