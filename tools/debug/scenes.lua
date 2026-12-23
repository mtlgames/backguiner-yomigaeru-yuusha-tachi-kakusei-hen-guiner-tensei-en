-- Scene table of warp.lua. Fields:
--   stage   stage the new game starts on (default 1)
--   code    event script bytes played instead of the chapter's story (docs/re/scripts.md); default: none, so the
--           stage's battle starts at once
--   expect  { TALK entry [, entry point] } that must be running for the scene to count as reached
--   ok      own check, ok(G, frame); without expect and ok: the stage's battle has begun
--   shows   text that must be drawn after the last key: "exe:<address>", or "@<address>" of the code that draws it
--   setup   setup(G) at the warp; start(G) once, at the battle's turn 1; frame(G, n) every frame after the warp
--   quiet   the stage's own turn events are left out; turn: script bytes for its first turn instead
--   keys    "<frames to wait> <button>[*<frames held>];..." pressed after the warp
--   hold    frames from being reached to the end of a run that proves the scene (default 60)
--   wrong_disc  the disc check asks for disc 2 on disc 1
--   title / menu  stop at the title screen / title menu; opening: play the opening movie; native: change no script
local S = {}

-- Event script assembler: op(code, arg, ...): a number is a byte, { n } a 16-bit word, { n, var = true }
-- the variable n, a string text (last argument).
local function op(code, ...)
  local args, out = { ... }, {}
  local n = #args
  local width = math.ceil(n / 8)
  local kinds, vars, body = 0, 0, {}
  for i, a in ipairs(args) do
    if type(a) == "table" and a.var then vars = vars + 2 ^ (width * 8 - i) end
    if type(a) == "number" then
      kinds = kinds + 2 ^ (width * 8 - i)
      body[#body + 1] = a
    elseif type(a) == "table" then
      body[#body + 1] = a[1] % 256
      body[#body + 1] = math.floor(a[1] / 256)
    else
      for c in a:gmatch(".") do body[#body + 1] = c:byte() end
      body[#body + 1] = 0
    end
  end
  local len = 4 + 2 * width + #body
  out = { code, n, len % 256, math.floor(len / 256) }
  for _, bits in ipairs({ vars, kinds }) do
    for i = width - 1, 0, -1 do out[#out + 1] = math.floor(bits / 256 ^ i) % 256 end
  end
  for _, b in ipairs(body) do out[#out + 1] = b end
  return out
end
-- Joins instructions and ends in an endless wait, so a finished scene can't run on into the next one.
local function code(...)
  local out = {}
  for _, ins in ipairs({ ... }) do for _, b in ipairs(ins) do out[#out + 1] = b end end
  local loop = 0x1000 + #out
  for _, ins in ipairs({ op(0x43, 60), op(0x02, { loop }) }) do for _, b in ipairs(ins) do out[#out + 1] = b end end
  return out
end
S.op, S.code = op, code

for n = 1, 10 do
  S["stage" .. n] = { stage = n, hold = 130 }  -- the chapter card
  S["talk" .. n] = { stage = n, shows = "@02BBA8", hold = 150 }  -- the first line of the battle: a speaker name is drawn
  S["battle" .. n] = { stage = n, quiet = true, hold = 330 }
end
S.talk6.frame = function(G)  -- nobody speaks before turn 3: turn 1 jumps to its event
  -- Entry point 210 starts with "if turn 2 ... jump A", "if turn 3 jump B": A = B. By entry point, as builds move offsets.
  local base = G.u32(0x8006A630)
  local at = base + G.u16(base + 8 + 210 * 2)
  if G.u16(0x8006A51C) == 6 and G.u8(at) == 0x17 and G.u8(at + 10) == 0x14 then G.w16(at + 8, G.u16(at + 18)) end
end

-- Battle with enemies beside the unit under the cursor (stage 4: Baisch at 35,21), full burning and synchro, 1 EXP short.
local function boost(G)
  for _, u in ipairs(G.units(0)) do
    G.w16(u + 0x24, 2000); G.w16(u + 0x26, 100); G.w16(u + 0x28, 99)
  end
end
local function weak(G)
  boost(G)
  for _, u in ipairs(G.units(1)) do G.w16(u + 0x22, 1) end
end
local function place(n, x, y) return op(0x27, 1, n, x, y, 0x44, 4, 0, 0, 2, 0, 0, 0, 0, 0) end
local near = {}
for _, ins in ipairs({ place(0x0B, 0x34, 0x21), place(0x0C, 0x35, 0x20) }) do
  for _, b in ipairs(ins) do near[#near + 1] = b end
end
near[#near + 1] = 0
S.fight9 = { stage = 9, quiet = true, start = boost }
S.win9 = { stage = 9, quiet = true, start = function(G) G.set_flag(0x30B, true) end }
S.fight = { stage = 4, quiet = true, turn = near, start = boost }
S.kill = { stage = 4, quiet = true, turn = near, start = weak }
S.win = { stage = 4, quiet = true, start = function(G) G.set_flag(0x30B, true) end }
S.lose = { stage = 4, quiet = true, start = function(G) G.set_flag(0x30A, true) end }
S.equip = { code = code(op(0x36, 0x0B, 1, 2, 3, 4)), shows = "exe:0137E4" }

-- Menus. A scene on top of another one: its fields plus the keys that go on from there and the string that proves it.
local function on(base, keys, shows, more)
  local s = {}
  for k, v in pairs(base) do s[k] = v end
  s.hold = nil
  s.keys = (base.keys and base.keys .. ";" or "") .. keys
  s.shows, s.ok, s.expect = shows, nil, nil
  for k, v in pairs(more or {}) do s[k] = v end
  return s
end
-- The event list shows what the saves on the card have reached (8007F04B): read 27, the last one, instead.
local function seen_all(G) G.w32(0x80032F8C, 0x2404001B) end
local function after(frames)  -- no string to go by: this long after the last key
  return { ok = function(G, n, pressed) return pressed and n > pressed + frames end }
end

S.title = { title = true, ok = function(G, n) return n > 1300 end }
S.menu = { menu = true, shows = "exe:012B1C" }
S.load = on(S.menu, "1200 circle", "exe:012760")
S.options = on(S.menu, "1200 down;60 circle", "exe:012B04", { frame = seen_all })
S.events = on(S.options, "400 circle", "exe:012B80")
S.events2 = on(S.events, "100 right", "exe:012B58")
S.events3 = on(S.events2, "100 right", "exe:012B58")
S.events4 = on(S.events3, "100 right", "exe:012B58")
S.songs = on(S.options, "400 down;60 circle", "exe:012B68")
S.songs2 = on(S.songs, "100 right", "exe:012B58")
S.songs3 = on(S.songs2, "100 right", "exe:012B58")

S.equip_note = on(S.equip, "400 up;40 up", "exe:0137FC")
S.equip_prompt = on(S.equip, "400 circle", "exe:013828")
S.unit_menu = on(S.battle4, "600 circle", "exe:013634")
S.unit_move = on(S.unit_menu, "100 circle", nil, after(30))
S.weapons = on(S.unit_menu, "60 down;60 circle", "exe:0134E8")
S.status = on(S.unit_menu, "60 down;40 down;60 circle", "exe:01360C")
S.status_weapons = on(S.status, "100 right", "exe:0134E8")
S.status_pilot = on(S.status, "100 left", "exe:013594")
S.unit_list = on(S.battle4, "600 triangle", "exe:013650")
S.system = on(S.battle4, "600 cross", "exe:013364")
S.save = on(S.system, "60 down;40 down;60 circle", "exe:012760")
S.saved = on(S.save, "400 circle*20", "exe:01239C")  -- held: the screen misses short presses while it checks the card
S.config = on(S.system, "60 down;40 down;40 down;60 circle", "exe:013330")
S.config_sound = on(S.config, "60 circle", "exe:01327C")
S.config_voice = on(S.config, "60 down;60 circle", "exe:01324C")
S.config_grid = on(S.config, "60 down;40 down;60 circle", "exe:013220")
S.config_quit = on(S.config, "60 down;40 down;40 down;60 circle", "exe:0131F4")
S.ai_attack = on(S.system, "60 up;60 up;60 circle", "exe:0133A8")
S.map = on(S.battle4, "600 start", nil, after(60))
S.enemy_turn = on(S.fight, "600 cross;60 up;60 circle", "exe:013B94", { hold = 40 })  -- an attack on several units
S.enemy_hit = on(S.enemy_turn, "", "exe:0138A8", { hold = 20 })
S.turn_over = on(S.fight, "", "exe:0131BC", { hold = 40, frame = function(G)  -- turn 1000 is the last
  if G.u16(0x8006A51C) == 4 then G.w16(G.var(0x83), 1000) end
end })
S.end_turn = on(S.battle4, "", "exe:0133E8", { frame = function(G)  -- every unit has acted
  for _, u in ipairs(G.units(0)) do G.w8(u + 0x2A, bit.bor(G.u8(u + 0x2A), 2)) end
end })
local function goal_drawn(no)  -- the stage's script wrote text after the last key
  return { ok = function(G, _, pressed)
    for id, at in pairs(G.drawn) do
      if pressed and at >= pressed and id:sub(1, 4) == string.format("%03d:", no) then return true end
    end
    return false
  end }
end
S.objectives = on(S.battle4, "600 cross;60 down;60 circle", nil, goal_drawn(4))
for n = 1, 10 do  -- the same window for every stage, without its battle
  S["goal" .. n] = { code = code(op(0x44, 0), op(0x3A, 100, 1), op(0x0E, { 0x85, var = true }, n),
                     op(0x0E, { 0x83, var = true }, 1), op(0x05, n, 0xFA)), ok = goal_drawn(n).ok }
end
S.goal7_child = { code = S.goal7.code, ok = S.goal7.ok, frame =function(G) G.set_flag(534, true) end }  -- after the rescue
S.goal9 = on(S.battle9, "600 cross;60 down;60 circle", nil, goal_drawn(9))  -- pans over the map first: needs the battle

-- Attacks of stage 4's Baisch on the enemy to the left: weapon list row, then the pointer.
local AIM = "60 left*12;20 down*6"
S.forecast = on(S.fight, "600 circle;60 down;60 circle;60 circle;" .. AIM, "exe:013B6C")
S.attack = on(S.forecast, "60 circle;120 circle", "exe:013968")
-- A string in a box that is on screen anyway ("swap" of warp.lua): what decides whether the game shows it is rare.
S.quote = on(S.forecast, "60 circle;120 circle", "exe:010420", { swap = { 0x80013968, 0x80010420 } })
S.weapon_note = on(S.unit_menu, "60 down;60 circle", "exe:010370", { swap = { 0x800134B4, 0x80010370 } })
S.weapon_cost = on(S.equip, "", "exe:06A374", { swap = { 0x8006A380, 0x8006A374 } })
S.exp = on(S.forecast, "60 circle;120 circle", "exe:013880")
S.level_up = on(S.forecast, "60 circle;120 circle", "exe:01388C")
S.destroy = on(S.kill, "600 circle;60 down;60 circle;60 circle;" .. AIM .. ";60 circle;120 circle", "exe:01388C")
S.forecast_mind = on(S.fight, "600 circle;60 down;60 circle;60 down;60 circle;" .. AIM, "exe:013B54")
S.attack_mind = on(S.forecast_mind, "60 circle;120 circle", "exe:013948")
S.repair = on(S.fight, "600 circle;60 down;60 circle;60 down;40 down;40 down;60 circle", "exe:013B80")
S.repaired = on(S.repair, "60 circle;120 circle", "exe:01388C")
-- The screen before a transformed hero's special attack or healing: no hero here, so the test is skipped, a chant given.
S.chant = on(S.forecast, "60 circle;120 circle", "exe:013AFC", { hold = 150, frame = function(G)
  if G.u32(0x8003E548) == 0x10400039 then G.w32(0x8003E548, 0) end           -- beqz: this attack is a special one
  if G.u32(0x80041068) == 0x1040004F then G.w32(0x80041068, 0) end           -- beqz: this attack has a chant
  if G.u32(0x80041094) == 0x02308021 then G.w32(0x80041094, 0x24100002) end  -- number of the chant and its picture
end })
local ROW5 = "600 circle;60 down;60 circle;60 down;40 down;40 down;40 down"
S.burning = on(S.fight, ROW5 .. ";40 down", nil, after(30))
S.burnt = on(S.burning, "60 circle;120 circle", nil, after(120))
S.synchro = on(S.fight, ROW5, nil, { start = function(G)
  for _, u in ipairs(G.units(0)) do G.w16(u + 0x24, 500); G.w16(u + 0x26, 100) end
end, ok = after(30).ok })
S.synchroed = on(S.synchro, "60 circle;120 circle", nil, after(120))

-- Disc 2: the seventh mecha pilots, all of them with a change to come (stage 9).
S.list9 = on(S.fight9, "600 triangle", "exe:013650")
S.gainer_menu = on(S.list9, "100 circle;200 circle;60 down;60 circle", nil, after(30))
S.gainer = on(S.gainer_menu, "60 down;40 down;40 down;40 down", "exe:0136F4")
S.gainer_change = on(S.gainer, "60 circle;120 circle", nil, after(400))
-- "Record the finished game?" comes after stage 9's story, the ending (scene s32_fa); stage 10 has none to sit through.
S.record_end = on(S.win9, "1100 down;60 circle", "exe:013188", { start = function(G)
  G.set_flag(0x30B, true); G.w16(G.var(0x85), 10)
end })
S.opening = { title = true, opening = true, hold = 1, ok = function(G, n) return n > 1700 and not G.drawn["exe:012B40"] end }
S.disc_prompt = { native = true, wrong_disc = true, shows = "@023C38" }  -- disc 1: a new game asks for disc 2
S.save_clear = on(S.win, "1100 circle", "exe:012760")
S.saved_clear = on(S.save_clear, "500 circle*20", "exe:01239C", { hold = 120 })
S.saved_list = on(S.saved_clear, "700 circle*20", "exe:012730", { hold = 60 })  -- the list again, now with a save in it
S.retry = on(S.lose, "", "exe:013118")
S.record = on(S.win, "", "exe:013164")

-- Story scenes: every entry point of TALK 30-33, named as in the listing of tools/tak.py (s30_0a).
-- The stage only has to be one of the right disc: the check runs before the story.
for no, entries in pairs({ [30] = "0a 14 1e 28 32 3c 46 50 5a 64 6e", [31] = "78 82 8c 96 a0 a1 aa b4 be bf c0 c1 c8",
                           [32] = "d2 d3 d4 dc e6 f0 fa", [33] = "0a 14" }) do
  for e in entries:gmatch("%x+") do
    local n = tonumber(e, 16)
    S[string.format("s%d_%s", no, e)] = { stage = (no >= 32 or no == 31 and n >= 0xBE) and 6 or 1, hold = 200,
                                          code = code(op(0x05, no, n)), expect = { no, n } }
  end
end

-- Movies: the script stands right behind the play instruction (7 bytes) while one runs.
for n = 1, 35 do
  S[string.format("mov%02d", n)] = { stage = n > 19 and 6 or 1, hold = 300, code = code(op(0x2B, n)), ok = function(G)
    local _, no, pc = G.position()
    return no == 111 and pc == 0x1007
  end }
end
S.mov23.hold = 420  -- white at 300

-- Adventure mode: flag 30D on, variable 10F = the chapter's script (54-59), entry point 1; as TALK 111 does it.
local V10F = { 0x10F, var = true }
local function adventure(chapter, entry)
  return op(0x07, { 0x30D }), op(0x0E, V10F, 50 + chapter), op(0x04, V10F, entry)
end
for n = 4, 9 do S["adv" .. n] = { stage = n, hold = 300, code = code(adventure(n, 1)), expect = { 50 + n, 1 } } end
-- Chapter 4 played on to 054:14c3, whose name plate the original forgot to change (extract.MISSED_NAMES). The script then waits
-- in front of the next face (31: slot 0, x 224, y 80, picture 114), which is there once.
S.adv4_pool = { stage = 4, hold = 8, code = S.adv4.code, keys = ("20 circle;"):rep(260), ok = function(G)
  local slot, no, pc = G.position()
  local at = G.u32(0x8006A630 + slot * 4) + pc
  return no == 54 and G.u32(at) == 0x000A0431 and G.u32(at + 4) == 0xE000F000 and G.u16(at + 8) == 0x7250
end }
S.adv9_f0 = { stage = 9, hold = 200, code = code(adventure(9, 0xF0)), expect = { 59, 0xF0 } }
-- The rooms, from the developers' room menu (TALK 120, entry point 6E): TALK 111 loads the graphics, 101-109 the room.
for i, r in ipairs({ { 0xC8, 0xC9 }, { 0xC8, 0xC9 }, { 0xC8, 0xC9 }, { 0xC8, 0xC9 }, { 0xC8, 0xC9 }, { 0xC8, 0xCA },
                     { 0xD2, 0xC9 }, { 0xD2, 0xC9 }, { 0xD2, 0xC9 } }) do
  local seen = false  -- the room's script draws it and goes back to the chapter's
  S["room" .. i] = { stage = i > 6 and 8 or 4, hold = 200, ok = function(G)
    local _, no = G.position()
    seen = seen or no == 100 + i
    return seen
  end, code = code(op(0x07, { 0x30D }), op(0x0E, V10F, 54),
                     op(0x05, 0x6F, r[1]), op(0x06, 100 + i, r[2])) }
end

if VIEW then S.view = dofile(ROOT .. "tools/debug/view.lua") end  -- one block of the string viewer (view.py)

return S
