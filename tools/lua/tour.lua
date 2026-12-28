-- tour.lua: show script messages one after the other, from the field, and shoot every page.
-- Run through tools/tour.py. Env: TOUR_LIST = file with "id address(hex)" lines; TOUR_MOD = 0 (script module A) or 1 (B);
-- TOUR_OUT = folder. Needs a savestate-free start: tools/boot.lua gets the game to the field (TM2_KEYS), then at frame
-- TOUR_AT this takes over the main loop ($3C0D) with a stub in the free end of the item-name area ($86A0).
-- TOUR_MAP = map number: load the program of that map and print its strings (each by itself, no paging), never running it.
local OUT = os.getenv("TOUR_OUT")
local AT = tonumber(os.getenv("TOUR_AT") or "1700")
local MOD = tonumber(os.getenv("TOUR_MOD") or "0")
local MAP = tonumber(os.getenv("TOUR_MAP") or "")
local m = emu.memType.pceMemory
local list, k = {}, 0
for line in io.lines(os.getenv("TOUR_LIST")) do
  local id, a = line:match("(%S+) (%x+)")
  list[#list + 1] = { id, tonumber(a, 16) }
end
local STUB, LOOP = 0x8690, 0x3C0D
local frame, page, press, busy, loaded = 0, 0, 0, false, false
local log = io.open(OUT .. "/tour.txt", "w")

local function shot(tag)
  local f = io.open(string.format("%s/%s_%s.png", OUT, list[k][1], tag), "wb")
  f:write(emu.takeScreenshot()); f:close()
end
local function run(code)
  for i, b in ipairs(code) do emu.write(STUB + i - 1, b, m) end
  emu.setState({ ["cpu.pc"] = STUB })
end
local pending = nil            -- take the shot a few frames after the event, when the picture is out

emu.addEventCallback(function()
  frame = frame + 1
  if pending then
    pending[2] = pending[2] - 1
    if pending[2] == 0 then
      shot(pending[1])
      if pending[1] ~= "end" then press = 6 else busy = false end
      pending = nil
    end
  end
  if frame > tonumber(os.getenv("TM2_FRAMES")) - 5 then log:write("OUT OF TIME at ", tostring(k), "\n"); log:close() end
end, emu.eventType.endFrame)
emu.addEventCallback(function()
  if press > 0 then
    press = press - 1
    if press < 4 then emu.setInput({ i = true }, 0) end
  end
end, emu.eventType.inputPolled)

-- the game waits for a button ({w}: $B1C3 loop entry)
emu.addMemoryCallback(function()
  if busy and not pending and press == 0 and k > 0 then page = page + 1; pending = { "p" .. page, 14 } end
end, emu.callbackType.exec, 0xB1C3, 0xB1C3)

local function step()
  if frame < AT or busy then return end
  if not loaded then
    loaded = true
    if MAP then run({ 0xA9, MAP, 0x8D, 0x00, 0x20, 0x20, 0x23, 0x6E, 0x80, 23 }); return end
    if MOD == 1 then run({ 0xA2, 1, 0x20, 0xA8, 0x8A, 0x9C, 0xCD, 0x92, 0x9C, 0xCC, 0x92, 0x4C, 0x0D, 0x3C }); return end
  end
  if k >= #list then
    log:write("DONE ", #list, "\n"); log:close()
    emu.stop(0)
    return
  end
  k = k + 1; page = 0; busy = true
  local a = list[k][2]
  log:write(string.format("%s %04X f%d\n", list[k][1], a, frame)); log:flush()
  if MAP then
    -- the map program: banks ($206F) + $13, $14 at $A000, $C000
    run({ 0xAD, 0x6F, 0x20, 0x18, 0x69, 0x13, 0x53, 0x20, 0x1A, 0x53, 0x40, 0xA2, 1, 0x20, 0x47, 0x7F, 0x20, 0x65, 0x7F,
      0xA9, a & 255, 0x85, 0xA0, 0xA9, a >> 8, 0x85, 0xA1, 0x20, 0x4F, 0x7F, 0xEA, 0xEA, 0xEA, 0x80, 0xFE })
    return
  end
  -- LDX #1 / JSR open window / clear window / B7 = text offset / page the text in / print / JMP back
  run({ 0xA2, 1, 0x20, 0x47, 0x7F, 0x20, 0x65, 0x7F, 0xA9, a & 255, 0x85, 0xB7, 0xA9, a >> 8, 0x85, 0xB8, 0x20, 0xBD, 0x91,
    0x20, 0x73, 0x92, 0xA5, 0xB7, 0x85, 0xA0, 0xA5, 0xB8, 0x85, 0xA1, 0x20, 0x4F, 0x7F, 0x4C, 0x0D, 0x3C })
end
emu.addMemoryCallback(step, emu.callbackType.exec, LOOP, LOOP)
-- the print returned: the stub's last JMP
emu.addMemoryCallback(function()
  if busy and not pending then pending = { "end", 20 } elseif MAP and not busy then step() end
end, emu.callbackType.exec, STUB + 33, STUB + 33)
