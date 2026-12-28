-- prints.lua: call.lua, plus OUT/prints.txt = every string printed ($7F4F): frame, address, caller, first 24 bytes.
-- LUADIR = tools/lua (absolute).
dofile(os.getenv("LUADIR") .. "/call.lua")
local m, n = emu.memType.pceMemory, 0
local out = io.open(os.getenv("TM2_OUT") .. "/prints.txt", "w")
emu.addEventCallback(function() n = n + 1 end, emu.eventType.endFrame)
emu.addMemoryCallback(function()
  local a, sp, b = emu.read(0x20A0, m) | emu.read(0x20A1, m) << 8, emu.getState()["cpu.sp"], {}
  for i = 0, 23 do b[#b + 1] = string.format("%02X", emu.read(a + i, m)) end
  out:write(string.format("f%d %04X from %04X: %s\n", n, a,
    emu.read(0x2100 + (sp + 1 & 255), m) | emu.read(0x2100 + (sp + 2 & 255), m) << 8, table.concat(b, " ")))
  out:flush()
end, emu.callbackType.exec, 0x7F4F, 0x7F4F)
