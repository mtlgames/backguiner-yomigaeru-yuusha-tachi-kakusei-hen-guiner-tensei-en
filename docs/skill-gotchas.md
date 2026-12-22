# Skill gotchas

One line each: the skill file it belongs in, then the fact.

- `references/setup.md`: `setup_repo.py --rom` lists one file; for a multi-disc game add the other discs to `rom.sha1` by hand.
- `references/setup.md`: PS1 `--selfcheck` at the default 900 frames can land on the publisher logo, where start does nothing, and fail; look at a boot sheet and pass `--frames` for a screen that takes start.
- `scripts/doctor.py`: takes one `--smoke` command; a multi-disc repo needs a wrapper (`tools/doctor_check.py`) to boot each disc.
- `references/platform-ps1.md`: Gage BPE (`BPEver`) blocks store the packed size little-endian here, unlike the 1994 reference code.
- `scripts/str2352.py`: ffmpeg 8 dropped `-vsync`; use `-fps_mode`. Default output of `fps=1/2,tile=10x12` gives a whole movie on one sheet in about a second.
- `references/graphics.md`: for a multi-movie PS1 game, pack all sampled frames into labelled 11x11 sheets; 35 movies read in 12 images.
- `scripts/scene_states.py`: regen passes no `--debugger`, so `L.on_exec` never fires in a PS1 warp; patch the EXE in RAM instead (poll until its words are there, then write jumps to stubs in free RAM). Works without breakpoints and at full speed.
- `scripts/scene_states.py`: one `--rom` per run; a game on several discs needs one scene list per disc and a wrapper that runs them (`tools/debug/regen.py`).
- `assets/warp.lua.template`: end the run (`L.stop()`) a moment after the scene is proven. The proof shot then shows the scene instead of what follows it, runs get much shorter, and frame budgets can be generous.
- `scripts/emu.py`: a `--var` name can shadow one of the driver's own locals (`KEYS` did, as a Lua error far from the cause); pick unusual names.
- `references/emulator-qa.md` §Debug tool: without breakpoints, log text with a stub in each text routine that writes {string, caller} to a ring in free RAM, read once per frame. The caller's address also proves menus whose text is built in RAM.
- `references/emulator-qa.md` §Debug tool, string viewer: logging that a string was drawn is not proof that it can be seen. The first run "drew" 100 of 100 strings on a faded-out screen; test each shot for the window's edge colour.
- `scripts/emu.py`: the 10 emulator slots are shared by every project on the machine, so a run can wait minutes. Start batches in the background; a foreground `timeout` kills them while they queue.
- `scripts/scene_states.py`: `--sav-cases` runs the warp script with a flag but no SCENE; a warp that only checks the flag once a scene is patched in fails every save, though they load. Handle "no scene" first.
- `references/emulator-qa.md` §Debug tool: look at every proof shot once. "The event script stands at entry N" passed for a window that never opened; prove text scenes by text drawn after the last key.
- `references/pipeline.md` §Identity build: Gage BPE packs byte-exact with his 1994 code once the parameters are read off the data: block size and byte-value limit from the block lengths, then try hash sizes (4096, 8192), which only decide ties between pairs.
- `references/platform-ps1.md`: `mkpsxiso` takes a `source` path per `<file>`, so a build can name replaced files in a temporary layout and never copy or touch the unpacked tree. Test it with a marker in the image, not only with the identity build.
- `references/pipeline.md` §Extract: never sort Shift-JIS strings by a byte search. 5C (backslash) is the second byte of 申, 能, 予, ソ, 表, so a "has a backslash = file name" rule hid 14 lines, and the coverage test passed because they were listed as data. Test the non-text list itself for Japanese, and scan the whole file apart from the extractor.
- `references/pipeline.md` §Extract: start text ranges at a table or code boundary, not at the first string a scan found; one string sat just before the range.
- `references/translation.md`: battle lines without a speaker in the script often have one in the data: follow the pointer table that holds them to the index byte in the character record.
- `references/platform-ps1.md` §Fonts: measure the lint's widths against the engine itself (run the EXE's print routine in `unicorn` and compare the pen). It showed a space is 8 px, not half a cell, in this game's 8 px windows.
- `references/pipeline.md` §Marker: the string viewer can measure too. Logging window and pen at the print call gave the box of 2,212 of 2,242 strings, and found 28 lines grouped wrongly from the code alone.
- `references/emulator-qa.md` §Debug tool: boxes behind rare conditions are quickest shown by drawing the wanted string where another one is drawn ("swap" in warp.lua) or by skipping one branch in RAM, not by building up the game state.
- `references/emulator-qa.md` §Debug tool: a debug scene that pokes a script by file offset breaks on the first build with longer text. Find the spot through the script's entry table.
- `references/emulator-qa.md`: PS1 save screens poll the memory card for many frames and miss a 5-frame press; hold the button 20 frames.
- Python: `str.splitlines()` also splits on 1C-1E, which games use as text codes. Use `split("\n")` on logs and scripts.
- `references/pipeline.md` §Width gate: `boxes.py` leaves `px` groups to the project's own lint, so an unfinished lint passes. Run it on the Japanese once: what doesn't fit is a wrong size in the table or a box that wraps.
- `references/platform-ps1.md`: strings that a menu copies through `sprintf` into a stack buffer have a byte limit next to the pixel one. List every `sprintf` call with its buffer.
- SKILL.md ground rules: Claude Code's Write tool drops blanks at line ends, so English that must end in a space ("Fixed: ") loses it; write such TSV rows with a script and compare trailing blanks with the Japanese.
- SKILL.md ground rules: an empty heredoc (`python - <<'E'` / `E`) or `python - ARGS` hangs the shell until the timeout; always give Python `< /dev/null`.
- references/translation.md: `batches.py` reads every `.tsv` in `script/` as script text; lists such as waivers need another extension (`script/glossary_ok.txt`).
- references/translation.md, story pass: every `## ` heading of the synopsis becomes a chapter file, so "Who is who" and "Late reveals" must be `###`.
- references/translation.md, voiced FMV: whisper on whole movies loses lines under music; cutting 15 s clips around each gap (`highpass=f=120,dynaudnorm`) and a second pass with VAD recovered most. An `--initial_prompt` of names is echoed back as text on short clips.
- references/translation.md, voiced FMV: `ffmpeg -ss` on PS1 `.str` files lands up to 2 frames off, so measure frame ranges by index (`select=eq(n\,N)`, no `-ss`) and preview the frame before the first and after the last.
