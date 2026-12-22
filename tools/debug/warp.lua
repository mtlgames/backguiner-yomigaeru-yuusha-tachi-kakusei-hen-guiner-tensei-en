-- Debug warp: from a cold boot to any scene of tools/debug/scenes_disc<N>.tsv, without a save and without playing.
--   emu.py CUE --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='stage3'" --frames 3600 --sheet
--   --var TRACE=1 logs the event script position (T <frame> <slot> <TALK entry>:<offset>) whenever it changes.
-- How it works (docs/re/debug.md): RAM patches, made once the EXE is loaded and before the code runs, make the title
-- screen start a new game by itself on the scene's stage. The call that plays the chapter's story (TALK 111) then waits
-- in a stub until this script has written the scene's own event code over it. No breakpoints, so no --debugger.
-- The byte at PROOF is 1 while the scene is on screen: the scene lists name it as every scene's flag.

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

local G = { u8 = u8, u16 = u16, u32 = u32, w8 = w8, w16 = w16, w32 = w32, var = var, flag = flag, set_flag = set_flag }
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

local CALL_AT, CALL_WORD = 0x8001ABB0, 0x0C00A3BB  -- jal 80028EEC: play an entry of the loaded script
local function patch()
  if not scene.title then
    w32(0x80032818, 0x24020001)  -- title: start is pressed
    if not scene.menu then
      w32(0x80032494, 0xA7A00018)  -- title menu: cursor on "new game"
      w32(0x80032528, 0x24020001)  -- title menu: confirmed
      w32(0x80032558, 0x24020001)  -- "insert disc N": right disc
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
end

local patched, warped, last_pos, last_ok = false, false, "", nil
local keys = 0

local function reached(n)
  if scene.ok then return scene.ok(G, n) end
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
  if warped and scene.frame then scene.frame(G, n) end
  -- scene.keys: { frames to wait after the previous step, button }, counted from the warp
  if warped and scene.keys and L.route_done() then
    keys = keys + 1
    local k = scene.keys[keys]
    if k then L.press("-", k[1]); L.press(k[2], 5) end
  end
  if SCENE_FLAG then
    if patched then w8(PROOF, warped and reached(n) and 1 or 0) end
    local ok = patched and u8(SCENE_FLAG) == SCENE_VAL
    if ok ~= last_ok then
      L.log((ok and "SCENE_OK " or "SCENE_FAIL ") .. (SCENE or "-") .. " frame " .. n)
      last_ok = ok
    end
  end
end)
