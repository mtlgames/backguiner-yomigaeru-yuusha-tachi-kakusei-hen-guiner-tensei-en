-- Scene "view" of warp.lua: plays one block of tools/debug/view.py (--var VIEW='<block.lua>') and shoots every page.
-- A page is done when nothing was drawn and the text cursor stood still for STILL frames; circle then goes on.
-- Log: V <shot> <id> ... = the strings that shot is the first one of.
local block = dofile(VIEW)
local STILL, AGAIN = 10, 40
local WINDOW = 0x8006A184  -- current text window; +C, +E: cursor

local code = {}
for b in block.code:gmatch("%x%x") do code[#code + 1] = tonumber(b, 16) end

local current, fresh, page, cursor, still, shot_done = nil, {}, 0, -1, 0, true
local scene = { code = code, expect = { 111 } }

function scene.on_text(id)  -- called for every string drawn
  local at = id:match("^111:(%x+)$")
  local name = at and block.at[tonumber(at, 16)]
  if name then
    if name ~= current then page = 0 end
    current, still, shot_done = name, 0, false
    fresh[#fresh + 1] = name
  end
end

function scene.frame(G, n)
  local w = G.u32(WINDOW)
  local c = (w >= 0x80010000 and w < 0x80200000) and G.u32(w + 0xC) or -1
  if c ~= cursor then
    -- the cursor also moves when a page goes on after a key
    cursor, still = c, 0
    if current then shot_done = false end
  else
    still = still + 1
  end
  if current and still == STILL and not shot_done then
    page, shot_done = page + 1, true
    local file = string.format("v_%s_%d.png", current:gsub(":", "-"), page)
    L.shot(file)
    if TRACE then L.log("STILL " .. n) end
    L.log("V " .. file .. " " .. table.concat(fresh, " "))
    fresh = {}
    L.press("circle", 4)
  elseif still > STILL and still % AGAIN == 0 then
    L.press("circle", 4)
  end
  local _, no, pc = G.position()
  if no == 111 and pc >= block.stop then
    L.log("VIEW END")
    L.stop()
  end
end

return scene
