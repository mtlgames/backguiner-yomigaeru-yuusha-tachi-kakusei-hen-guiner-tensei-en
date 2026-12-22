-- Beside warp.lua (tools/debug/movtour.py starts both): shots of a playing movie at given frames, and its pace.
--   --var "MOVIE_SHOTS={12,340}"  movie frames, from 0, in order. Each is shot when the picture has reached the screen.
-- Logs "MOVIE_START <frame>", "M <frame> <movie frame>" for every frame the player decodes, "MOVIE_END <frame>".
local mem = PCSX.getMemPtr()
local function u32(a)
  a = bit.band(a, 0x1FFFFF)
  return mem[a] + mem[a + 1] * 256 + mem[a + 2] * 65536 + mem[a + 3] * 16777216
end
local PLAYING, NUMBER = 0x7F055, 0x8006A4A4  -- the byte is 1 while a movie runs; the number counts from 1
local LAG = 2  -- movie frames between decoding and display, with one to spare
local playing, last, at, over = false, 0, 1, nil

L.on_frame(function(n)
  local on = mem[PLAYING] == 1
  if on and not playing and not over then
    playing, last = true, 0
    L.log("MOVIE_START " .. n)
  elseif playing and not on then
    playing, over = false, n
    L.log("MOVIE_END " .. n)
  end
  if playing then
    local now = u32(NUMBER)
    if now ~= last and now > 0 and now < 10000 then
      L.log(string.format("M %d %d", n, now - 1))
      last = now
      if MOVIE_SHOTS[at] and now - 1 >= MOVIE_SHOTS[at] + LAG then
        L.shot(string.format("m%05d.png", MOVIE_SHOTS[at]))
        while MOVIE_SHOTS[at] and now - 1 >= MOVIE_SHOTS[at] + LAG do at = at + 1 end
      end
    end
  end
  if over and n > over + 60 then L.stop() end
end)
