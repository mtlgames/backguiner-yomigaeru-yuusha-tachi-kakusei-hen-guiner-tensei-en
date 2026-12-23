# Debug tool, game flow and saves

**Verified** unless marked: every scene in `tools/debug/scenes_disc*.tsv` is reached from a cold boot by
`tools/debug/regen.py`, and edited saves load. RAM addresses; EXE file offset = address - 0x80010000 + 0x800.
`TALK` numbers here are the game's (file index + 1), as in `tools/debug/`.

## Tools
| File | Use |
|---|---|
| `tools/debug/warp.lua`, `scenes.lua` | the warp and its scene table (fields: head of `scenes.lua`) |
| `tools/debug/scenes_disc1.tsv`, `_disc2`, `_saves` | scene lists for `scene_states.py regen`; one per disc, since a run has one `--rom` |
| `tools/debug/view.py`, `view.lua` | string viewer: any `TALK`, EXE or `STATUS` string in the game's own windows, one shot per page |
| `tools/debug/save.py` | save editor |
| `tools/debug/regen.py` | runs all of the above on both discs: the phase-2 check. `--build marker` or `en`: on the discs of `build.py`, with saves those discs write; `--only scenes` or `view` |
| `build.py --marker` | discs whose every string is its own id with filler (`tools/marker.py`): `54:02fe`, `x13640` (EXE), `u12` `p12` `w12` (names), `s03` (speakers). `--qa ID=TEXT` puts a draft on a disc |
| `tools/debug/boxlog.py`, `idcheck.py` | read a marker tour: every window a group of strings is drawn in, Japanese still drawn; every string's id found in its shot |
| `tools/exedis.py` | annotated listing of a function, or of the whole EXE (`--all`) |
| `tools/debug/stress.py` | saves with extreme values (every pilot and unit name, full levels and HP, low HP, a full card) and their menus, both builds |
| `tools/debug/qasheets.py` | review sheets, English beside the original, from the shots of the tour |
| `tools/debug/cover.py` | which translated strings no scene or viewer page drew; `docs/text_unshown.tsv` waives with a reason |
| `tools/debug/cheat.lua` | agent playtests (`docs/playtester-brief.md`): the player's units don't lose HP, enemies have 1 HP |
| `tools/debug/swap.lua` | changes the disc at the "insert Disc 2" prompt: lid open, other image, lid closed |
| `tools/phase8.py` | the phase-8 check: all of these are newer than the build, verdicts, coverage, centring, story, smoke |

### QA tour
After any change to the build, in this order. At most 6 emulators of ours at once when memory is short (270 MB each); emulators run
below normal priority, so beside programs that use every core they stand still and look hung.
1. `python -X utf8 build.py`, then `tools/check.py`; `tools/story_review.py` if `tools/phase6.py` names changed chapters.
2. `tools/debug/regen.py --build en --only scenes`; `tools/debug/view.py --build en --out work/qa/view_en`;
   `tools/debug/movtour.py`; `tools/debug/stress.py --build en` (after the scenes: it uses the save they write); the publisher card of each disc:
   `emu.py build/backguiner_en_disc1.cue --out work/qa/boot/en1 --frames 850 --shots 840` (and disc 2 to `en2`).
3. `tools/debug/qasheets.py text`, `scenes`, `movies`, `stress` (four processes side by side).
4. `qa_gate.py init work/qa/manifest.tsv work/qa/tour --glob "*.png" --build build/backguiner_en.sha1`, `todo --out-dir`, `vqa.py`
   with `docs/visual-qa-brief.md`. Sheets with the same pixels keep their verdict.
5. `tools/phase8.py`.

## How the warp works
No breakpoints: `scene_states.py` starts PS1 runs without `--debugger`. Once the EXE is in RAM, `warp.lua` patches it:

| Address | Patch |
|---|---|
| 80032818, 80032494, 80032528 | title: start pressed, cursor on new game, confirmed |
| 80032554 | new game: the check for disc 1 passes |
| 80014D38 | `li $a1, stage`: first stage of a new game |
| 800156B4 | no opening movie |
| 8001ABB0 | the call that plays the chapter's story waits in a stub at 8000C100 until Lua has put the scene's own event code at offset 0x1000 of the script buffer |
| 80025E84, 80026778, 800267D0, 80027804 | the four text routines log string, caller and window to a ring at 801F0000 (0x4000 bytes): the `S` lines of a run, with `BOXES=1` also `B` lines (window, pen, cell), with `GLYPHS=1` `J` lines (2-byte characters drawn by the game's own font) |

**A build that moves or changes these instructions must keep them, or update `warp.lua`** (it waits for the original words at
8001ABB0, 80014D38 and 80032818, so a mismatch shows as "no PATCHED line"). Menu scenes are proven by the EXE address of a
string they draw (`shows`). The English engine leaves every string at its address (`engine.md`), so the ids hold on any build.
Free RAM used: 8000C000-8000DF80 (zero at the first dialogue) and the ring, in the part of RAM the game never allocates.
A scene's `swap = { from, to }` draws another string where the game draws `from`: for boxes that need a rare situation.

## Flow
main 80015098 -> title 800326D8 -> title menu 80032464 -> stage loop 8003454C. New stage (turn variable -1): 8001AAF8 loads
`TALK` 111 and plays entry 64 (story before the battle) or 6E (after it), looping while flag 30D (adventure mode) is on; then
the stage's script (`TALK` 1-10): C8 set-up, D2 start of a player turn (dialogue, and on stages 1-3, 5, 6, 8, 9 more
units), DC and E6 enemy turn, F0 won, FA objectives. Turn loop 80035780, game over 800335F0, save screen 80033CE4,
disc check 80023D94, event replay 800331EC, movie player 8003055C. Disc 1 holds stages 1-5, disc 2 6-9 (8006A1C8 = 5).
The stage number becomes 10 when stage 9 is won, and 10 or more means the game is finished: 80034954 then asks to record
the game clear (scene `record_end`). `TALK` 10 exists all the same, with no text apart from its objectives (scene `goal10`)
and no place in the event list: a test stage (guess).

| `TALK` | Content |
|---|---|
| 30-33 | story scenes; 40 lists them for the event replay |
| 54-59 | adventure mode of stages 4-9; 101-109 its rooms; 50 a test of it |
| 111 | chapter flow |
| 120, 121 | developers' menus: stage/event/movie picker, in-battle menu |

## Variables and flags
Variables: s16 at 8007B0B8 + 2n (get 8002C11C, set 8002C154). 83 turn (-1 new stage, 1000 cleared), 85 stage, 86 highest
stage, 10E room script, 10F adventure script. Flags: bit array at 8007ADD0, top bit first (set 8002BD80, clear 8002BDD4,
get 8002BE2C). 309 ask to save, 30A lost, 30B won, 30D adventure mode.

## Script engine
Run entry of a loaded script 80028EEC(entry); of another script 80028E70(script, entry), slot B; interpreter 80028A60.
Buffers 8006A630 / 634, loaded numbers u16 8006A51C / 51E, running 8007F042, context pointer 8006A274 (+0 buffer, +4 entry,
+6 offset, +8 slot). Handler table 80065F30, 8 bytes per op. Ops beyond `scripts.md`:

| Op | Meaning |
|---|---|
| 01 | exit; 04 go to script, entry; 05 call it; 06 chain to it |
| 07, 08, 09, 0A | set, clear, branch on flag set, clear |
| 0E | set variable |
| 1A | open window preset 0-6 (80065EDC: x, y, w, h); 1B free window; 52 close windows |
| 23 | wait for a key |
| 27 | place unit: side, slot, x, y, unit, level, ... |
| 2B | play movie; 2C go to stage; 2D music; 36 equipment screen; 38 background |
| 31 | face: slot, x, y, picture; no arguments: remove all |
| 3A | fade: level (0-100), frames. Nothing shows until it is up |
| 43 | wait frames |
| 58 | message; the first byte is the typing speed (frames per character) |

## Units
Pointers at 800938B0 + side * C0 + 4 * i, counts 8007F66E / 66F. Record: +0 unit data, +4 pilot data, +10 x, +11 y, +14 level,
+22 HP, +24 synchro (100 per level), +26 burning, +28 EXP, +2A state (bit 1: has acted).
ｼﾝｸﾛ needs burning 20 and synchro under 600; ﾊﾞｰﾆﾝｸﾞ burning 60; ｶﾞｲﾅｰﾁｪﾝｼﾞ (8003F540) burning 100, synchro 1200 and one of
four pilots.

## Saves
One 8 KB block per save, `BISLPS-01217BG00` up; 0x200 header and icons, then:

| Offset | Content |
|---|---|
| 004 | title, Shift-JIS, with the chapter number |
| 200-26F | copy of 8007F650; 210 turn, 220 stage: what the load screen shows |
| 27E | checksum of 200-27D |
| 280, 380 | flags (0x100 bytes), variables (0x300 bytes) |
| B00 + side * 540 + slot * 1C | units: x, y, unit, pilot, -, level, ..., +12 HP, +14 synchro, +16 burning, +18 EXP |
| 1580 | checksum of 200-157F |

Checksum (8002DB74): sum of each byte times (the byte before it + 1, low 8 bits), low 16 bits. A wrong one keeps the save
from loading. A save made at "stage cleared" (turn 1000) goes on with the story after that stage. `stage=N turn=-1`
("Opening" in the list) starts chapter N at its first scene: what the playtests start from. After stage 5's story the game
asks for disc 2; stage 5 cleared needs disc 1, stage 6 disc 2.

Disc change (80023D94, 80023B7C): the game stops the motor, waits until the drive reports the lid open and then closed
(80023688), and reads `DATA/AMOV.BIN` to tell the discs apart. PCSX-Redux never starts the motor again after the lid, so there
even the original ends at "no disc"; `swap.lua` answers that one call (CdDiskReady, 80052F78) and the rest is the game's own
check. Seen so on the English discs: disc 2 goes on with chapter 6, disc 1 again gives "This is the wrong disc".

## Leftovers
Holding L1+L2+R1+R2+select at boot (80021AE0) sets bit 7 of 8007F045: then select+L2 opens `TALK` 121 in battle, and
select+circle on a unit fills its burning. Not needed by the tools (guess: works on hardware).
