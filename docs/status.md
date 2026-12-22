# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 6. Translate is next (phase 5, engine and marker build, passed 2026-12-23). `build.py` makes both English discs
  from `script/`; nothing is translated yet, so they still show Japanese, drawn by the new engine.
- **Done:** phase 0 setup; phase 1 recon, all in `docs/re/` (start at its `README.md`), proven by `tests/test_formats.py`;
  phase 2 debug tool (`docs/re/debug.md`), proven by `tools/debug/regen.py`; phase 3 identity build, proven by
  `tests/test_identity.py` (archives, compression) and `tests/test_identity_discs.py`; phase 4 all text in `script/`
  (`docs/script-format.md`), proven by `tests/test_extract.py`; phase 5 engine and width gate, proven by `tools/fit.py`.
  - Both discs share one executable and one `DATA/`: one script to translate, 2242 rows, about 43,200 characters. Only the
    movies differ.
  - Engine (`docs/re/engine.md`, `tools/asm/engine.asm`, `tests/test_engine.py`): proportional font made from the game's own
    letters, strings and scripts of any length, wider windows, faster typing. Tested on the emulated CPU and in the game.
  - Marker discs (`build.py --marker`): every scene reached on both, no Japanese character drawn from text, the id of every
    string found in its shot (`idcheck.py`), and the window of 2,200 strings logged (`boxlog.py`).
  - Width gate (`tools/fit.py`, `docs/boxes.tsv`): 74 groups with a measured box and a shot. Its layout is checked against the
    engine's code. The two titles of the save files are not in it: the console draws them, `tools/insert.py` checks their size.
  - Graphics text is small: 9 chapter cards, 2 title logos, the publisher card and 6 movie items (G1-G20 in
    `docs/re/graphics.md`). The marker tour was the second pass of the survey and found one more, G20.
  - Debug tool: 183 scenes from a cold boot, 8 edited saves, and all 3278 strings in the game's own windows.
  - No earlier patch found (web search; MobyGames and VGMdb refused the fetch). One sequel exists, 飛翔編「うらぎりの戦場」.
- **Next (phase 6):** copy the skill's `assets/batches.py` into `tools/`, settle the glossary, then translate `script/` in
  batches with the `en` column, and redraw G1-G20 beside them. For the translators:
  - A message box holds 3 lines of 278 px, about 50 letters each; `[wait][clear]` goes on to a second page (seen in the game).
  - `python -X utf8 tools/fit.py ID "TEXT"` measures a draft. Digits are 7 px, so `%3d` keeps columns aligned.
  - Boxes marked "mono" in `docs/boxes.tsv` (level, HP, page) have 8 px lines: only the game's capitals fit, with `[mono]`.
  - `docs/script-format.md` says which strings are pieces of a line, and has layouts that work for the tight screens.
- **Not reached by a scene:** the win and lose events of single stages (their text is in the string viewer).
- **Open bugs:** none.
- **Waiting on the user (not blocking):**
  - The emulator window's keyboard input was not tried by hand. To check: open `tools/pcsx/pcsx-redux.exe`, load a disc,
    press the keys mapped to start and circle.
  - English subtitles and credits in the movies mean re-encoded footage inside the patch, likely a large download.
    Default: measure the size in phase 6 and record it before choosing.
