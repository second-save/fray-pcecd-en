-- hang.lua: call.lua, then where the program is during frame HANG_AT: OUT/hang.txt = PCs in order of first use with
-- their counts, MPR4-6, main $853D, the stack. For screens that stop. LUADIR = tools/lua (absolute).
dofile(os.getenv("LUADIR") .. "/call.lua")
local HANG = tonumber(os.getenv("HANG_AT") or "2390")
local n, seen, order = 0, {}, {}
emu.addEventCallback(function()
  n = n + 1
  if n == HANG then
    emu.addMemoryCallback(function(a)
      if not seen[a] then order[#order + 1] = a; seen[a] = 0 end
      seen[a] = seen[a] + 1
    end, emu.callbackType.exec, 0x0000, 0xDFFF)
  elseif n == HANG + 2 then
    local f, s = io.open(os.getenv("TM2_OUT") .. "/hang.txt", "w"), emu.getState()
    for _, a in ipairs(order) do f:write(string.format("%04X:%d ", a, seen[a])) end
    f:write(string.format("| mpr4-6 %02X %02X %02X sp %02X 853D %02X | ", s["memoryManager.mpr[4]"],
      s["memoryManager.mpr[5]"], s["memoryManager.mpr[6]"], s["cpu.sp"], emu.read(0x853D, emu.memType.pceMemory)))
    for i = s["cpu.sp"] + 1, 255 do f:write(string.format("%02X ", emu.read(0x2100 + i, emu.memType.pceMemory))) end
    f:close(); emu.stop(0)
  end
end, emu.eventType.endFrame)
