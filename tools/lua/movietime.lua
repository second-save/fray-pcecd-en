-- movietime.lua: when each scene of a movie starts against its CD track. OUT/time.txt: "play f" (CD_PLAY returned),
-- "scene k from f to g steps n" (first and last pass of the frame loop; n = passes). tools/movies.py reads it.
-- Env: LOOP = hex address of the last routine the loop calls, SCENE = scene start routine.
local OUT = os.getenv("TM2_OUT")
local LOOP, SCENE = tonumber(os.getenv("LOOP"), 16), tonumber(os.getenv("SCENE"), 16)
local out = io.open(OUT .. "/time.txt", "w")
local m = emu.memType.pceMemory
local f, k, first, last, n, bios = 0, 0, nil, nil, 0, false
local function flush()
  if first then out:write(string.format("scene %d from %d to %d steps %d\n", k, first, last, n)); out:flush() end
  first, n = nil, 0
end
emu.addEventCallback(function() f = f + 1 end, emu.eventType.endFrame)
emu.addMemoryCallback(function() flush(); k = k + 1 end, emu.callbackType.exec, SCENE, SCENE)
emu.addMemoryCallback(function() if k > 0 then first = first or f; last = f; n = n + 1 end end, emu.callbackType.exec, LOOP, LOOP)
emu.addMemoryCallback(function()
  local s = emu.getState()["cpu.sp"]
  local r = emu.read(0x2100 + ((s + 1) & 255), m) + 256 * emu.read(0x2100 + ((s + 2) & 255), m) + 1
  local msf = string.format("%02X:%02X:%02X", emu.read(0x20F8, m), emu.read(0x20F9, m), emu.read(0x20FA, m))
  local ref
  ref = emu.addMemoryCallback(function()
    emu.removeMemoryCallback(ref, emu.callbackType.exec, r, r)
    out:write("play ", msf, " called, back at ", f, "\n")
  end, emu.callbackType.exec, r, r)
  out:write("call ", f, "\n")
end, emu.callbackType.exec, 0xE012, 0xE012)
emu.addEventCallback(function() flush(); out:close() end, emu.eventType.scriptEnded)
