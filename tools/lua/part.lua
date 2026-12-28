-- part.lua: start the opening or the ending at part PART (0-3). Env: PART, AT = hex address where $16 is first read
-- (40EF opening, 4016 ending). Later passes are left alone. OUT/part.txt: frame of every CD_PLAY call.
local part, at = tonumber(os.getenv("PART")), tonumber(os.getenv("AT"), 16)
local f, done = 0, false
local out = io.open(os.getenv("TM2_OUT") .. "/part.txt", "w")
emu.addEventCallback(function() f = f + 1 end, emu.eventType.endFrame)
emu.addMemoryCallback(function()
  if not done and emu.read(at, emu.memType.pceMemory) == 0xA5 then emu.write(0x2016, part, emu.memType.pceMemory); done = true end
end, emu.callbackType.exec, at, at)
emu.addMemoryCallback(function() out:write("play called ", f, "\n"); out:flush() end, emu.callbackType.exec, 0xE012, 0xE012)
