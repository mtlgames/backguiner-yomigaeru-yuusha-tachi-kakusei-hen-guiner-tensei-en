# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 3. Identity build is next (phase 2, debug tool, passed 2026-12-23). No build yet.
- **Done:** phase 0 setup; phase 1 recon, all in `docs/re/` (start at its `README.md`), proven by `tests/test_formats.py`;
  phase 2 debug tool (`docs/re/debug.md`), proven by `tools/debug/regen.py`.
  - Both discs share one executable and one `DATA/`: one script to translate. Only the movies differ.
  - Text is Shift-JIS: ~38,400 characters in `TALK.BPE` scripts (54, format fully parsed), ~7,300 in the EXE, and ~280
    name records in `STATUS.BPE`.
  - Graphics text is small: 9 chapter cards, 2 title logos, the publisher card and 5 movie items (G1-G19 in
    `docs/re/graphics.md`).
  - Debug tool: 173 scenes from a cold boot (every stage, story scene, movie, room, menu and battle window; states and
    shots in `work/states/disc1`, `disc2`), 8 edited saves, and all 3278 strings in the game's own windows
    (`work/qa/view/strings.tsv`).
  - No earlier patch found (web search; MobyGames and VGMdb refused the fetch). One sequel exists, 飛翔編「うらぎりの戦場」.
- **Next (phase 3):** unpack both discs with mkpsxiso's `dumpsxiso`, repack, and compare byte for byte with the dumps, as a
  test; then `build.py`. Then the same for the `.BPE` archives.
- **For phase 5, from the debug tool:**
  - `warp.lua` patches the EXE in RAM at fixed addresses and first checks the words it expects there. If the engine work
    moves or changes that code, update them; "no PATCHED line" in the log means they no longer match.
  - Menu scenes are proven by the EXE address of a string they draw (`shows`). When strings move, map the new addresses
    back in `text_id()` of `warp.lua`.
  - `regen.py --build` runs the scenes on the English discs, but not the string viewer yet: give `view.py` the build's
    `--cue` and `--tree`.
- **Known problems ahead:** script buffers are 0x5000 bytes and the largest script already uses 0x46F1, so phase 5 must
  enlarge them (`docs/re/archives.md` §Memory). The 8 px font has no lowercase and there is no width table: plan a VWF
  through `putchar` 8002596C. In strings a plain `,` is a pause: escape it as `&,`.
- **Not reached by a scene:** the win and lose events of single stages (their text is in the string viewer), and the
  chants of special attacks (EXE 013984 on).
- **Open bugs:** none.
- **Waiting on the user (not blocking):**
  - The emulator window's keyboard input was not tried by hand. To check: open `tools/pcsx/pcsx-redux.exe`, load a disc,
    press the keys mapped to start and circle.
  - English subtitles and credits in the movies mean re-encoded footage inside the patch, likely a large download.
    Default: measure the size in phase 6 and record it before choosing.
