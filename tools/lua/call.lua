-- call.lua: from the field, run a few bytes of code at the main loop, once. Use: PROBE=call with
-- CALL_HEX = machine code (it is followed by JMP $3C0D), CALL_AT = frame (default 1700).
-- Shops and houses: a9 SHOP 8d4a20 a9 EVENT 8d4b20 20cb7f. Menu: 20ce7f. Teleport: 20d67f.
local AT = tonumber(os.getenv("CALL_AT") or "1700")
local m = emu.memType.pceMemory
local frame, done = 0, false
emu.addEventCallback(function() frame = frame + 1 end, emu.eventType.endFrame)
emu.addMemoryCallback(function()
  if done or frame < AT then return end
  done = true
  local code = {}
  for b in (os.getenv("CALL_HEX") .. "4c0d3c"):gmatch("%x%x") do code[#code + 1] = tonumber(b, 16) end
  -- the stack page is free enough at its bottom, and nothing the game shows lives there
  for i, b in ipairs(code) do emu.write(0x2101 + i - 1, b, m) end
  emu.setState({ ["cpu.pc"] = 0x2101 })
end, emu.callbackType.exec, 0x3C0D, 0x3C0D)
