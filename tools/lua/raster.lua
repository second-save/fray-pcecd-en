-- raster.lua: OUT/raster.txt = every write to the scroll and raster registers (6, 7, 8) of the screen chip in the frames
-- RASTER="4920,4921" (scanline, register, value, PC), and how many sprites are in use. With part.lua when PART is set.
if os.getenv("PART") then dofile(os.getenv("LUADIR") .. "/part.lua") end
local want, f, reg, low = {}, 0, 0, 0
for n in os.getenv("RASTER"):gmatch("%d+") do want[tonumber(n)] = true end
local out = io.open(os.getenv("TM2_OUT") .. "/raster.txt", "w")
emu.addEventCallback(function()
  f = f + 1
  if want[f] then
    local vt, st, used, ys = emu.memType.pceVideoRam, emu.getState(), 0, {}
    local a = st["vdc.satbBlockSrc"] * 2
    for i = 0, 63 do
      local y = emu.read(a + 8 * i, vt) + 256 * emu.read(a + 8 * i + 1, vt)
      local x = emu.read(a + 8 * i + 2, vt) + 256 * emu.read(a + 8 * i + 3, vt)
      if y > 0 and y < 304 and x > 0 then used = used + 1; ys[#ys + 1] = (y - 64) .. "/" .. (x - 32) .. "/" .. string.format("%02X", emu.read(a + 8 * i + 7, vt)) end
    end
    out:write(f, " sprites ", used, ": ", table.concat(ys, " "), "\n"); out:flush()
  end
end, emu.eventType.endFrame)
emu.addMemoryCallback(function(addr, value)
  if addr == 0 then reg = value & 31; return end
  if want[f + 1] and reg >= 5 and reg <= 9 then
    if addr == 2 then low = value end
    if addr == 3 then
      local s = emu.getState()
      out:write(string.format("%d line %d R%d = %04X pc %04X\n", f + 1, s["vdc.scanline"], reg, low | value << 8, s["cpu.pc"]))
    end
  end
end, emu.callbackType.write, 0, 3)
