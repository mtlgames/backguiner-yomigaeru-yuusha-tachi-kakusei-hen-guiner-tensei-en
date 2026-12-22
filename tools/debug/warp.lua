-- Debug warp: from a cold boot to any scene of tools/debug/scenes_disc<N>.tsv, without a save and without playing.
--   emu.py CUE --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='stage3'" --frames 3600 --sheet
--   --var TRACE=1 logs the event script position (T <frame> <slot> <TALK entry>:<offset>) whenever it changes.
-- How it works (docs/re/debug.md): RAM patches, made once the EXE is loaded and before the code runs, make the title
-- screen start a new game by itself on the scene's stage. The call that plays the chapter's story (TALK 111) then waits
-- in a stub until this script has written the scene's own event code over it. No breakpoints, so no --debugger.
-- The byte at PROOF is 1 while the scene is on screen: the scene lists name it as every scene's flag. With a flag to
-- prove (SCENE_FLAG, from scene_states.py) the run ends scene.hold frames after that; --var NOSTOP=1 plays on.

local mem = PCSX.getMemPtr()
local function u8(a) return mem[bit.band(a, 0x1FFFFF)] end
local function u16(a) return u8(a) + u8(a + 1) * 256 end
local function u32(a) return u16(a) + u16(a + 2) * 65536 end
local function w8(a, v) mem[bit.band(a, 0x1FFFFF)] = v end
local function w16(a, v) w8(a, v % 256); w8(a + 1, math.floor(v / 256) % 256) end
local function w32(a, v) w16(a, v % 65536); w16(a + 2, math.floor(v / 65536)) end

local REQ, ACK, PROOF, STUB = 0x8000C000, 0x8000C004, 0x8000C010, 0x8000C100
local SCRIPT_PTR, SCRIPT_NO, CONTEXT = 0x8006A630, 0x8006A51C, 0x8006A274
local CODE_AT = 0x1000  -- where a scene's code goes in the script buffer: TALK 111 ends at 0x8C6
local function var(n) return 0x8007B0B8 + n * 2 end
local function flag(n)
  return math.floor(u8(0x8007ADD0 + math.floor(n / 8)) / 2 ^ (7 - n % 8)) % 2 == 1
end
local function set_flag(n, on)
  local a, bitval = 0x8007ADD0 + math.floor(n / 8), 2 ^ (7 - n % 8)
  if flag(n) ~= on then w8(a, u8(a) + (on and bitval or -bitval)) end
end

-- Units on the field: side 0 = player, 1 = enemy. Record: +22 HP, +24 synchro (100 per level), +26 burning, +28 EXP.
local function units(side)
  local out = {}
  for i = 0, u8(0x8007F66E + side) - 1 do out[#out + 1] = u32(0x800938B0 + side * 0xC0 + i * 4) end
  return out
end

local G = { units = units, u8 = u8, u16 = u16, u32 = u32, w8 = w8, w16 = w16, w32 = w32, var = var, flag = flag, set_flag = set_flag }
local SCENES = dofile(ROOT .. "tools/debug/scenes.lua")
local scene = SCENE and SCENE ~= "" and (SCENES[SCENE] or error("warp.lua: no scene " .. SCENE)) or nil

-- The running script: slot, TALK entry, offset of the current instruction. Entry 0: none running.
local function position()
  local ctx = u32(CONTEXT)
  if ctx < 0x80010000 or ctx >= 0x80200000 or u8(0x8007F042) == 0 then return 0, 0, 0 end
  local slot = u8(ctx + 8)
  return slot, u16(SCRIPT_NO + slot * 2), u16(ctx + 6)
end
G.position = position
local function entry_range(slot, n)  -- file offsets from entry point n to the next one
  local base = u32(SCRIPT_PTR + slot * 4)
  local lo, hi = u16(base + 8 + n * 2), u16(base + 4)
  for i = 0, 255 do
    local o = u16(base + 8 + i * 2)
    if o > lo and o < hi then hi = o end
  end
  return lo, hi
end

-- Draw log: the entry of each text routine jumps through a stub that puts { string, caller, words +4, +8, +C and +14 of
-- the window: x y, w h, pen, cell and line height } in a ring in RAM (32 bytes an entry). The ring is in heap that the
-- game never uses, above its one block of 0x140000 bytes; so it is in the English build (tools/engine.py, LIMIT).
-- --var BOXES=1 logs each new place a string is drawn at: B <id> <caller> <x> <y> <w> <h> <pen x> <pen y> <cell> <line>
-- --var "SWAP={0x8006A210,0x80010504}" draws the second string wherever the game draws the first: any EXE string in any
-- of the game's own boxes.
local RING, RING_POS, RING_SIZE = 0x801F0000, 0x8000C020, 0x4000
local SWAP_FROM, SWAP_TO = 0x8000C028, 0x8000C02C
local TEXT_ROUTINES = {  -- address, argument holding the string (4 = $a0, 5 = $a1)
  { 0x80025E84, 5 },  -- print(window, string)
  { 0x80026778, 4 },  -- printf into the current window
  { 0x800267D0, 5 },  -- typed message (script op 58)
  { 0x80027804, 5 },  -- menu(count, items, cursor)
}
-- --var GLYPHS=1 (builds only: the original draws too many) logs the game's own 2-byte characters, which English text
-- doesn't use: J <Shift-JIS code> <the string drawn last>
if GLYPHS then TEXT_ROUTINES[5] = { 0x8002596C, 5 } end  -- putchar(window, code)
local function patch_text_log()
  w32(RING_POS, 0)
  local swap = SWAP or scene.swap or { 0, 0 }
  w32(SWAP_FROM, swap[1]); w32(SWAP_TO, swap[2])
  for i, r in ipairs(TEXT_ROUTINES) do
    local at, stub = r[1], STUB + 0x100 * i
    local window = { 0x3C0E8007, 0x8DCEA184, 0 }        -- lw $t6, 0x8006A184: the current window
    if i == 1 or i == 5 then window ={ 0x00807021, 0, 0 } end    -- move $t6, $a0
    local code = {
      0x3C188001,                       -- lui $t8, 0x8001
      0x8F0FC028, 0,                    -- lw $t7, SWAP_FROM
      0x15E00003 + r[2] * 0x10000,      -- bne $t7, string, +3
      0x8F0FC02C, 0,                    -- lw $t7, SWAP_TO
      0x01E00025 + r[2] * 0x800,        -- move string, $t7
      0x8F19C020, 0,                    -- lw $t9, RING_POS
      0x3C0F801F, 0x01F97821,           -- $t7 = RING + $t9
      0xADE00000 + r[2] * 0x10000,      -- sw string, 0($t7)
      0xADFF0004,                       -- sw $ra, 4($t7)
      window[1], window[2], window[3],
      0x8DCD0004, 0x8DCC0008,           -- lw $t5, 4($t6); lw $t4, 8($t6)
      0xADED0008, 0xADEC000C,           -- sw $t5, 8($t7); sw $t4, 0xC($t7)
      0x8DCD000C, 0x8DCC0014,
      0xADED0010, 0xADEC0014,
      0x27390020, 0x33393FFF,           -- $t9 = ($t9 + 32) % RING_SIZE
      0xAF19C020,                       -- sw $t9, RING_POS
      u32(at), u32(at + 4),             -- the two instructions the jump replaces
      0x08000000 + bit.band(at + 8, 0x0FFFFFFF) / 4, 0,
    }
    for k, w in ipairs(code) do w32(stub + k * 4 - 4, w) end
    w32(at, 0x08000000 + bit.band(stub, 0x0FFFFFFF) / 4)
    w32(at + 4, 0)
  end
end
-- Name of a string address: "exe:012B1C", "030:0314" (TALK entry:offset), or nil for text built in RAM.
local function text_id(a)
  if a >= 0x80010000 and a < 0x8006A800 then return string.format("exe:%06X", a % 0x1000000) end
  local best, id  -- the nearest buffer below: they are 0x5000 bytes apart in the original, 0x7C00 in a build
  for slot = 0, 1 do
    local base = u32(SCRIPT_PTR + slot * 4)
    if base > 0x80000000 and a >= base and a < base + 0x7C00 and base > (best or 0) then
      best, id = base, string.format("%03d:%04x", u16(SCRIPT_NO + slot * 2), a - base)
    end
  end
  return id
end
local patched, warped, started, last_pos, last_ok, since = false, false, false, "", nil, nil
local boxes, last_id = {}, "-"
local ring_read, drawn = 0, {}  -- drawn: text id, or @<address the call returns to> -> last frame
G.drawn = drawn
local function read_text_log(n)
  local pos = u32(RING_POS)
  while ring_read ~= pos do
    local caller = string.format("@%06X", u32(RING + ring_read + 4) % 0x1000000)
    local id = text_id(u32(RING + ring_read)) or "ram" .. caller
    local code = u32(RING + ring_read)
    if code < 0x10000 then  -- from putchar
      local line = code > 0xFF and string.format("J %04X %s", code, last_id)
      if line and not boxes[line] then boxes[line] = true; L.log(line) end
    else
      last_id = id
      if not drawn[id] or n - drawn[id] > 60 then L.log(string.format("S %d %s %s", n, id, caller)) end
      drawn[id], drawn[caller] = n, n
      if warped and scene.on_text then scene.on_text(id) end
    end
    if BOXES and code >= 0x10000 then
      local w = RING + ring_read
      local box = string.format("B %s %s %d %d %d %d %d %d %d %d", id, caller, u16(w + 8), u16(w + 10), u16(w + 12), u16(w + 14),
                                u16(w + 16), u16(w + 18), u8(w + 22), u8(w + 23))
      if not boxes[box] then boxes[box] = true; L.log(box) end
    end
    ring_read = (ring_read + 32) % RING_SIZE
  end
end

local CALL_AT, CALL_WORD = 0x8001ABB0, 0x0C00A3BB  -- jal 80028EEC: play an entry of the loaded script
local function patch()
  if not scene.title then
    w32(0x80032818, 0x24020001)  -- title: start is pressed
    if not scene.menu then
      w32(0x80032494, 0xA7A00018)  -- title menu: cursor on "new game"
      w32(0x80032528, 0x24020001)  -- title menu: confirmed
      if scene.wrong_disc then
        w32(0x80023DE4, 0x24100002)  -- the disc check wants disc 2 for stages 1-5 too
      else
        w32(0x80032554, 0x24020001)  -- a new game wants disc 1: right disc
      end
    end
  end
  w32(0x80014D38, 0x24050000 + (scene.stage or 1))  -- new game: first stage
  if not scene.opening then w32(0x800156B4, 0x24020001) end  -- no opening movie
  if not scene.native then
    -- stub: REQ = $a0; wait until ACK; go on to 80028EEC
    local stub = { 0x3C088001, 0xAD04C000, 0x8D02C004, 0, 0x1040FFFD, 0, 0x0800A3BB, 0 }
    for i, w in ipairs(stub) do w32(STUB + i * 4 - 4, w) end
    w32(CALL_AT, 0x0C000000 + bit.band(STUB, 0x0FFFFFFF) / 4)
  end
  w32(REQ, 0); w32(ACK, 0); w8(PROOF, 0)
  patch_text_log()
end

-- scene.keys = "<frames to wait> <button>[*<frames to hold, default 5>];...", counted from the warp; --var PRESS="'...'" replaces them
local steps, keys = nil, 0
local spec = PRESS or scene and scene.keys
if spec then
  steps = {}
  for wait, button, hold in spec:gmatch("(%d+)%s+([%w+]+)%*?(%d*)") do
    steps[#steps + 1] = { tonumber(wait), button, tonumber(hold) or 5 }
  end
  if #steps == 0 then steps = nil end
end

local pressed = nil  -- frame the last of the scene's buttons went down (no buttons: the warp)
local function reached(n)
  if scene.ok then return scene.ok(G, n, pressed) end
  if scene.shows then return pressed and drawn[scene.shows] ~= nil and drawn[scene.shows] >= pressed end
  if scene.expect then
    local slot, no, pc = position()
    if no ~= scene.expect[1] then return false end
    if not scene.expect[2] then return true end
    local lo, hi = entry_range(slot, scene.expect[2])
    return pc >= lo and pc < hi
  end
  return u16(var(0x85)) == (scene.stage or 1) and u16(var(0x83)) >= 1 and u16(var(0x83)) < 1000
end

L.on_frame(function(n)
  if scene and not patched and u32(CALL_AT) == CALL_WORD and u32(0x80014D38) == 0x24050001
     and u32(0x80032818) == 0x0C009FAD then
    patch(); patched = true
    warped = scene.title or scene.menu or scene.native
    L.log("PATCHED frame " .. n)
  end
  if patched and u32(REQ) ~= 0 and u32(ACK) == 0 then
    local base, code = u32(SCRIPT_PTR), scene.code or { 0x01 }
    for i, b in ipairs(code) do w8(base + CODE_AT + i - 1, b) end
    w16(base + 8 + u32(REQ) * 2, CODE_AT)
    if scene.setup then scene.setup(G) end
    w32(ACK, 1)
    warped = true
    L.log("WARP " .. SCENE .. " frame " .. n)
  end
  if TRACE then
    local p = string.format("%d %03d:%04x", position())
    if p ~= last_pos then L.log("T " .. n .. " " .. p); last_pos = p end
  end
  if warped and scene.quiet then  -- entry point 0: the event doesn't exist
    local base = u32(SCRIPT_PTR)
    if u16(SCRIPT_NO) == (scene.stage or 1) and u32(base) == 0x004B4154 then
      for _, e in ipairs({ 0xD2, 0xDC, 0xE6, 0xF0 }) do w16(base + 8 + e * 2, 0) end
      if scene.turn then  -- our own first-turn event, after the end of the script
        local at = u16(base + 4)
        for i, b in ipairs(scene.turn) do w8(base + at + i - 1, b) end
        w16(base + 8 + 0xD2 * 2, at)
      end
    end
  end
  if warped and scene.start and not started and u16(var(0x85)) == (scene.stage or 1) and u16(var(0x83)) == 1 then
    started = true
    scene.start(G)
  end
  if warped and scene.frame then scene.frame(G, n) end
  if warped and not steps then pressed = pressed or n end
  if warped and steps and L.route_done() then
    keys = keys + 1
    local k = steps[keys]
    if k then L.press("-", k[1]); L.press(k[2], k[3]) end
    if keys == #steps then pressed = n + k[1] end
  end
  if patched then read_text_log(n) end
  if SCENE_FLAG then
    local here = patched and warped and reached(n)
    if patched then w8(PROOF, here and 1 or 0) end
    -- Reached: end the run a moment later, so the proof shot and the state show the scene and not what follows it.
    since = here and (since or n) or nil
    if since and n >= since + (scene.hold or 60) and not NOSTOP then L.stop() end
    local ok = (patched or not scene) and u8(SCENE_FLAG) == SCENE_VAL  -- no scene: an edited save (--sav-cases)
    if ok ~= last_ok then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last_ok = ok
    end
  end
end)
