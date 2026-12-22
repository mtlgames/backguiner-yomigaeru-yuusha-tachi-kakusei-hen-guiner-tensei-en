-- Log what the text engine draws (docs/re/text.md). Needs emu.py --debugger.
--   P <frame> <string address> <hex bytes>      print(window, string) at 80025E84
--   C <frame> <char hex>/<cell size> ...        putchar(window, code) at 8002596C, one line per frame
local mem = PCSX.getMemPtr()
local function u8(a) return mem[bit.band(a, 0x1FFFFF)] end
local frame, line = 0, {}

L.on_exec(0x80025E84, L.safe(function()
  local a = tonumber(PCSX.getRegisters().GPR.n.a1)
  local out = {}
  for i = 0, 200 do
    local b = u8(a + i)
    if b == 0 then break end
    out[#out + 1] = string.format("%02x", b)
  end
  L.log(string.format("P %d %08x %s", frame, a % 0x100000000, table.concat(out)))
end))

L.on_exec(0x8002596C, L.safe(function()
  local r = PCSX.getRegisters().GPR.n
  line[#line + 1] = string.format("%x/%d", bit.band(tonumber(r.a1), 0xFFFF), u8(tonumber(r.a0) + 0x16))
end))

L.on_frame(function()
  frame = frame + 1
  if #line > 0 then
    L.log("C " .. frame .. " " .. table.concat(line, " "))
    line = {}
  end
end)
