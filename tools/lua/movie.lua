-- movie.lua: one line per scene of the opening and ending programs ($4000 programs): frames, map size register, most
-- sprites, and the tile ranges of VRAM (16 words each) that neither the map nor the sprites showed at any moment.
-- Output OUT/movie.txt. Env: SCENE = hex address of the scene start routine (4440 opening, 4289 ending).
local OUT = os.getenv("TM2_OUT")
local AT = tonumber(os.getenv("SCENE") or "4440", 16)
local vt = emu.memType.pceVideoRam
local f, reg, mwr, maxspr, first, ref, sizes = 0, 0, 0, 0, nil, {}, {}
local out = io.open(OUT .. "/movie.txt", "w")
local function word(i) return emu.read(2 * i, vt) + 256 * emu.read(2 * i + 1, vt) end

local function flush()
  if not first then return end
  local u, a = {}, nil
  for t = 0x100, 0x7C0 do
    local free = t < 0x7C0 and not ref[t]
    if free and not a then a = t
    elseif a and not free then
      if t - a > 63 then u[#u + 1] = string.format("%03X-%03X", a, t - 1) end
      a = nil
    end
  end
  local m = {}
  for k in pairs(sizes) do m[#m + 1] = string.format("%02X", k) end
  out:write(string.format("f%d-%d mwr %s sprites %d unused %s\n", first, f, table.concat(m, "/"), maxspr, table.concat(u, " ")))
  out:flush()
end
emu.addMemoryCallback(function() flush(); first, ref, sizes, maxspr = f, {}, {}, 0 end, emu.callbackType.exec, AT, AT)
emu.addMemoryCallback(function(addr, value)
  if addr == 0 then reg = value & 31 elseif reg == 9 and addr == 2 then mwr = value end
end, emu.callbackType.write, 0, 3)
emu.addEventCallback(function()
  f = f + 1
  if not first or f < first + 40 or f % 16 ~= 0 then return end
  sizes[mwr] = true
  for i = 0, ((mwr & 0x40) ~= 0 and 60 or 32) * 64 - 1 do ref[word(i) & 0x7FF] = true end
  local n = 0
  for i = 0, 63 do
    local o = 0xF00 + 4 * i
    if word(o) & 1023 > 0 then
      n = n + 1
      local c, at = (word(o + 2) & 0x7FF) >> 1, word(o + 3)
      local k = (((at >> 8) & 1) + 1) * ({ 1, 2, 4, 4 })[((at >> 12) & 3) + 1]
      c = c - c % k
      for t = c * 4, (c + k) * 4 - 1 do ref[t] = true end
    end
  end
  if n > maxspr then maxspr = n end
end, emu.eventType.endFrame)
emu.addEventCallback(function() flush(); out:close() end, emu.eventType.scriptEnded)
