-- Scene table of warp.lua. Fields:
--   stage   stage the new game starts on (default 1)
--   code    event script bytes played instead of the chapter's story (docs/re/scripts.md); default: none, so the
--           stage's battle starts at once
--   expect  { TALK entry [, entry point] } that must be running for the scene to count as reached
--   ok      own check, ok(G, frame); without expect and ok: the stage's battle has begun
--   setup   setup(G) at the warp; frame(G, n): every frame after it
--   keys    { { wait, button }, ... } pressed after the warp
--   title / menu  stop at the title screen / title menu; opening: play the opening movie; native: change no script
local S = {}

-- Event script assembler: op(code, arg, ...): a number is a byte, { n } a 16-bit word, a string text (last argument).
local function op(code, ...)
  local args, out = { ... }, {}
  local n = #args
  local width = math.ceil(n / 8)
  local kinds, body = 0, {}
  for i, a in ipairs(args) do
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
  for _ = 1, width do out[#out + 1] = 0 end  -- no variables
  for i = width - 1, 0, -1 do out[#out + 1] = math.floor(kinds / 256 ^ i) % 256 end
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

for n = 1, 10 do S["stage" .. n] = { stage = n } end

-- Story events: TALK 40 is the developers' own list of them, one entry point each.
for n = 1, 0x25 do S[string.format("ev%02x", n)] = { code = code(op(0x05, 0x28, n)), expect = { 0x28 } } end

return S
