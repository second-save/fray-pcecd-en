-- slots.lua: can a subtitle of a movie scene be sprites, or map tiles below the picture? Original disc.
-- OUT/slots.txt, a line a scene: sprite slots (16 pixels wide, 16 a line at most) used on lines 160-175, 176-191, 192-207,
-- 208-223; the scroll positions (x,y) of the last raster split (the strip below the picture); black = lines 200-223 of the
-- picture were black in every frame looked at. Env: SCENE = scene start routine (4440 opening, 4289 ending).
local OUT = os.getenv("TM2_OUT")
local AT = tonumber(os.getenv("SCENE"), 16)
local vt, m = emu.memType.pceVideoRam, emu.memType.pceMemory
local f, k, first, top, pos, npos, black, splits = 0, 0, nil, {}, {}, 0, true, 0
local out = io.open(OUT .. "/slots.txt", "w")
local function word(i) return emu.read(2 * i, vt) + 256 * emu.read(2 * i + 1, vt) end
local function flush()
  if not first then return end
  local p = {}
  for s in pairs(pos) do p[#p + 1] = s end
  table.sort(p)
  out:write(string.format("scene %d from %d: splits %d slots %d %d %d %d %s positions %d: %s\n", k, first, splits, top[1], top[2],
    top[3], top[4], black and "black" or "-", npos, table.concat(p, " ", 1, math.min(#p, 6))))
  out:flush()
end
emu.addMemoryCallback(function()
  flush()
  k = k + 1; first, top, pos, npos, black = f, { 0, 0, 0, 0 }, {}, 0, true
end, emu.callbackType.exec, AT, AT)
emu.addEventCallback(function()
  f = f + 1
  if not first or f < first + 60 or f % 24 ~= 0 then return end
  splits = emu.read(0x2027, m)
  if splits > 0 and splits < 9 then
    local i = splits - 1
    local s = string.format("%d,%d", emu.read(0x30E0 + i, m) + 256 * emu.read(0x30F0 + i, m), emu.read(0x3100 + i, m) + 256 * emu.read(0x3110 + i, m))
    if not pos[s] then pos[s] = true; npos = npos + 1 end
  end
  local buf, size = emu.getScreenBuffer(), emu.getScreenSize()
  local h = size.height / 242 >= 2 and 2 or 1
  for y = 208, 228, 5 do
    for x = 40, 300, 7 do
      if black and (buf[(y * h) * size.width + x * h + 1] or 0) & 0xFFFFFF ~= 0 then black = false end
    end
  end
  local line = {}
  for i = 0, 63 do
    local o = 0xF00 + 4 * i
    local y, a = (word(o) & 1023) - 64, word(o + 3)
    if y > 60 then
      local w = ((a >> 8) & 1) + 1
      for l = math.max(y, 160), math.min(y + ({ 16, 32, 64, 64 })[((a >> 12) & 3) + 1], 224) - 1 do line[l] = (line[l] or 0) + w end
    end
  end
  for l = 160, 223 do local z = (l - 160) // 16 + 1; if (line[l] or 0) > top[z] then top[z] = line[l] end end
end, emu.eventType.endFrame)
emu.addEventCallback(function() flush(); out:close() end, emu.eventType.scriptEnded)
