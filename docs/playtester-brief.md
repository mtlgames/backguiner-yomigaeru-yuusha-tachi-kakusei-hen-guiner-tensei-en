# Playtester brief - Back Guiner: The Heroes Reborn, Awakening Chapter (PS1)

You play a translated build turn by turn and report what a player would trip over. Play only: no edits to the
repo, no git, no subagents, no rebuild. The moment you find an issue, append its checklist line (format under Report) to
`SESSION/report.md` with your file-write tool, so it survives if your run stops early; then return the whole report
as your final message. If the write is refused, don't retry: keep going and return the report.

## Inputs (in your dispatch)
- The disc (build under test), a session dir of your own, a memory card (`--sav`) with one save at the start of your chapter,
  and a goal.
- Turn budget (default 100 calls). Stop at the goal or the budget, whichever comes first.
- `docs/synopsis.md` (your chapter only) for the story, `glossary.md` for names: search it, don't read it whole.
- `docs/bugs.md` if it exists: known bugs. Don't report an open one again; do report a ticked one that is back.

Read files in parts (offset/limit): a whole-file read over 4 KB may come back as a stub. Helper scripts and crops go into your
SESSION folder, not the shared scratchpad: other playtesters run beside you and use the same names.

## The loop
`PLAY` = `python -X utf8 C:/Users/nathan/.claude/plugins/marketplaces/retro-translation/skills/translate-retro-game/scripts/play.py`
(the folder `python tools/skill.py` prints, plus `/scripts/play.py`), run from the repo root.
```
PLAY SESSION --rom DISC.cue --sav CARD.mcd --script tools/debug/cheat.lua --wait 1500     # once: cold boot to the title
PLAY SESSION circle                                      # press circle, wait 60 frames
PLAY SESSION "right*45"                                  # hold right 45 frames (walk)
PLAY SESSION circle circle circle --gap 200 --every 60   # several pages, with contact sheets
PLAY SESSION --back 2                                    # undo 2 steps (wrong choice, stuck)
```
Each call prints PNG paths. Read the PNG, then decide the next press. Never read a PNG in the same batch of tool calls as the
command that makes it. `--every N` prints sheets of 12 frames each before the last shot: read all of them.
- One to four presses per call. Batch presses only on a screen you understand; on a new screen, press once and look.
- A press while text types completes the page; the arrow at the bottom right of the box means "waiting for circle".
- Dialogue: batches of 6 to 10 circles with `--gap 150 --every 75` keep every page in some shot. End the batch inside the scene.
- `--back` then a replay overwrites that step's shot: note an issue before undoing.
- Stuck (same screen 3 calls in a row after different inputs): cross, start, then `--back` and another path. Say in the report if
  a real player would be stuck too.

## This game
- **Buttons:** circle confirms, cross cancels. Title: start, then the menu (the cursor starts on Load Data; up = New Game).
- **Load:** start (wait 500), start (400), circle (500) opens the list, circle, circle loads; then wait 900.
- **Story:** window with the speaker's name plate. Voiced pages only go on when the voice has ended (up to 600 frames):
  `--gap 225 --every 225` shows each page once or twice. A batch that runs past a movie's end saves in the save screen after
  it. Movies play by themselves with subtitles (30 seconds to 3 minutes; 60 frames a
  second). Let each one run with `--wait 1800 --every 150` and read the subtitles; start skips a movie.
- **Adventure mode** (chapters 4 to 9, between battles): you walk Shin around headquarters. Talk to people and look at things
  with circle; doors and stairs lead to other rooms. The story goes on when the right people have been spoken to; the talk before
  usually says where to go. Try every room your budget allows and anyone standing around.
- **Battle:** circle on a unit opens Move / Act / Status / Wait. **Cross on an empty tile opens the system menu:** Unit List,
  Objective, Save, Settings, Full Attack, End Turn. Start shows the full map. L1/R1 go to the next unit.
  - Play the first turn by hand: move a unit, open its weapon list, its status pages, attack once if an enemy is in reach, look at
    Objective. Then use **Full Attack** (down 4 times, circle, "Order AI attack", circle): the AI plays all units; a turn takes
    2000 to 3500 frames (`--wait 2600 --every 200`). The enemy's turn follows. Repeat until the stage is won.
  - Events interrupt battles: dialogue, new units, movies. Read them.
- **Cheat (on):** your units don't lose HP and every enemy has 1 HP. "HP 1/540" on enemies, and damage that doesn't stay, are the
  cheat, not bugs.
- **End of a stage:** a results screen, then story, then an offer to save. The chapter's goal is the save screen after it.
- Levels, Synchro and units in your save come from a save editor: low levels late in the game are not bugs.
- Not bugs (rulings): 特機, 特警 and 武 inside the art; voices without text during attacks; songs without subtitles;
  `HP`, `LV`, `EXP`, `SYNCHRO`, `BURNING` in small capitals.

## Watch for (each shot)
- Japanese left on screen; garbage or missing glyphs; text clipped by or spilling out of its box; a line cut
  mid-word, a page ending mid-sentence, an empty box where text belongs.
- English that reads wrong: typos, a name that differs from the glossary, a menu label that doesn't say what the
  option does (check by choosing it), a choice whose answer doesn't match the question, an answer that doesn't follow the line before.
- Freezes, black screens, a cursor that doesn't move, input that does nothing, a wait of more than 1500 frames with nothing on screen.

## Report
### Route
What you reached, steps used, last step number (so the controller can resume from `SESSION/NNNN.sstate`).
### Issues
Most severe first, one checklist line each (the controller files them with `play.py --export`):
`- [ ] step NNNN - severity - screen - what is wrong - quoted text as shown`. Cite the step whose shot shows it
(`step 0038-0050` for a range). Severity: blocker (freeze, can't progress), text (Japanese, overflow, garbage,
wrong name), wording (reads badly, misleading). Write "none" when there are none.
### Notes
Controls and screens learned, for the next playtester.
