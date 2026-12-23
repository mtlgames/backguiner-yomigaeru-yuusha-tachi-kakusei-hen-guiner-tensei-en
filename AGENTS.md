# BackGuiner: Yomigaeru Yuusha-tachi - Kakusei-hen "Guiner Tensei" (PS1, 2 discs) English translation

Skill: translate-retro-game (Claude Code: plugin, enabled in .claude/settings.json; other agents: `~/.claude/plugins/marketplaces/retro-translation/skills/translate-retro-game/SKILL.md`; the skill directory is what `python tools/skill.py` prints). Read it before ROM, text or QA work. One-time after clone: `git config core.hooksPath tools/hooks`.

## Commands (run from repo root)
- Build:    `python -X utf8 build.py`        -> build/backguiner_en_disc1.cue, build/backguiner_en_disc2.cue (checks the dumps against `rom.sha1` first; changed files go in its `edits()`)
- Check:    `python -X utf8 tools/check.py`  (disc hashes + tests + lint; the pre-commit hook runs this; needs `pip install unicorn numpy pillow capstone`)
- Fit:      `python -X utf8 tools/fit.py` (width gate: every English string in its measured box, `docs/boxes.tsv`); `tools/fit.py ID "TEXT"` measures a draft
- Text:     `python -X utf8 tools/phase6.py` (script lint, story verdicts, redraws); `tools/batches.py fix FILE --since none` applies id<TAB>English rows
- Drawn:    `python -X utf8 tools/redraw.py` (cards, logos), `tools/movtext.py` (text in the movies; needs `tools/movies.py` and `tools/credits.py` run once)
- Movies:   `python -X utf8 tools/debug/movshow.py OUT.png MOV001:530 ...` (what the engine makes of single frames, in seconds), `tools/debug/movtour.py [MOV003 ...]` (plays them: a shot of every subtitle, card and credit page, and the pace; `--rom` for the original)
- Marker:   `python -X utf8 build.py --marker` (every string shows its id), then `tools/debug/regen.py --build marker`, `boxlog.py`, `idcheck.py`; `build.py 1 --qa ID=TEXT` for one draft
- Smoke:    `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/backguiner_en_disc1.cue --out work/qa/smoke1 --route tools/routes/boot.txt --smoke` (and disc 2; originals: `python -X utf8 tools/doctor_check.py`)
- Warp:     `python -X utf8 "$(python tools/skill.py)/scripts/emu.py" build/backguiner_en_disc1.cue --out work/qa/warp --script tools/debug/warp.lua --var "SCENE='<name>'" --frames 3600 --sheet` (scene names: `tools/debug/scenes_disc1.tsv`, `scenes_disc2.tsv`, defined in `scenes.lua`; originals in `rom/` work too; never ask the user to play to a scene)
- Scenes:   `python -X utf8 tools/debug/regen.py` (every scene, edited saves, every string; run it in the background: the 10 emulator slots are shared with other projects)
- Some:     `python -X utf8 tools/debug/probe.py 1 unit_menu goal3` (disc, scenes: one summary line each and a sheet of their last frames)
- Strings:  `python -X utf8 tools/debug/view.py 054:02fe` (any string id in the game's own window) · Saves: `python -X utf8 tools/debug/save.py show|edit`
- QA:       `python -X utf8 tools/phase8.py` (is the tour newer than the build, reviewed and complete); how to redo the tour after a change: `docs/re/debug.md` §QA tour; `tools/story_review.py` re-reads changed chapters
- Playtest: dispatch `playtester` agents with `docs/playtester-brief.md` (one per chapter, on a copy of the discs outside `build/`); reports: `docs/bugs.md`
- Release:  `python -X utf8 tools/release.py --version X.Y [--force]` (builds, runs every gate, writes `release/*.zip`; never publish without the user)
- Clean:    `python -X utf8 tools/clean.py` (published projects: lists rebuildable/downloadable files; `--yes` deletes)

## Paths
- Original discs: `rom/BackGuiner - ... (Japan) (Disc 1|2).bin/.cue`, one MODE2/2352 track each (gitignored; SHA-1s in `rom.sha1`, checked by `tools/check_rom.py`). Emulator: this repo's own PCSX-Redux QA fork in `tools/pcsx/` (release `qa-2`, URL in its `SOURCE.txt`; gitignored), BIOS `tools/bios/scph5500.bin`; disc tools `tools/mkpsxiso/` (v2.30), `tools/armips/` (v0.11.0), `tools/xdelta3/` (v3.1.0); restore any with the skill's `fetch_emu.py --version`. Savestates: `work/states/`. Proof shots: `work/qa/shots/`; `docs/screenshots/` holds only the 4 project-page images.
- Text: `script/` (TSV; format and codes: `docs/script-format.md`; `python -X utf8 tools/extract.py` refreshes it and keeps the English). Glossary: `glossary.md`. RE notes index: `docs/re/README.md`. Fonts and their licences: `docs/fonts.md`.

## Rulings
- Edit source files (.py .lua .asm .tbl .json) only with the file-edit tool; scripts here read and analyse, never `.replace()` and write back.
- Subagents: dispatch the agent types (translator, reviewer, visual-qa, playtester, graphics) shipped by the plugin as `translate-retro-game:<type>` (Claude Code), `.codex/agents/` (Codex) or `.opencode/agents/` (opencode), never general-purpose: their short tool list cuts each agent's start-up context from ~43k to ~9k tokens.
- The user's decisions, with the options and reasons: `docs/decisions.md`. Read it before asking the user anything; add each new ruling there the same session.
- Player bug reports: GitHub issues (`gh issue list --label bug`). Copy the attached save into `work/states/`, reproduce in the emulator, fix, commit with `Fixes #N`, and update `docs/status.md`.
- Boot: disc 1 plays an opening movie after the VING logo (start skips it), disc 2 goes straight to the title. Start opens the title menu, whose cursor starts on データロード (load), not はじめから (new game); circle confirms.
- Never pipe `emu.py` through tail/head: redirect to a file and read its exit code.

## Status
`docs/status.md`: done, next, open bugs. `docs/status.json`: each phase's check and whether it passed (rules inside); flip `passes` only after its check exits 0. Update both at the end of every session.
