-- warp.lua: a new game starts on map WARP (0-45) instead of the first one. Boss maps begin their scene by themselves.
-- Every button prompt of a message is shot (OUT/map_NNNN_p1.png, for tools/pages.py) and answered.
-- Use: PROBE=warp WARP=13 TM2_KEYS="600-605:run;900-905:run" tools/run_emu.sh CUE OUT/job0
local map, done = tonumber(os.getenv("WARP")), false
local page, hold = 0, 0
emu.addMemoryCallback(function()
  if not done then emu.write(0x2000, map, emu.memType.pceMemory); done = true end
end, emu.callbackType.exec, 0x6E23, 0x6E23)

emu.addEventCallback(function()
  if hold == 0 then return end
  hold = hold - 1
  if hold == 7 then
    page = page + 1
    local out = io.open(string.format("%s/map_%04d_p1.png", os.getenv("TM2_OUT"), page), "wb")
    out:write(emu.takeScreenshot()); out:close()
  end
end, emu.eventType.endFrame)
emu.addEventCallback(function()
  if hold > 0 and hold < 5 then emu.setInput({ i = true }, 0) end
end, emu.eventType.inputPolled)
-- the printer waits for a button: loop entry $B1C3 of sys1
emu.addMemoryCallback(function()
  if hold == 0 then hold = 20 end
end, emu.callbackType.exec, 0xB1C3, 0xB1C3)
