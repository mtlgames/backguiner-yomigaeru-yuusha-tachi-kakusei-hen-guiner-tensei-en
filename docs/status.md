# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 2. Debug tool is next (phase 1, recon, passed 2026-12-23). No build yet.
- **Done:** phase 0 setup; phase 1 recon, all in `docs/re/` (start at its `README.md`), proven by `tests/test_formats.py`.
  - Both discs share one executable and one `DATA/`: one script to translate. Only the movies differ.
  - Text is Shift-JIS: ~38,400 characters in `TALK.BPE` scripts (54, format fully parsed), ~7,300 in the EXE, and ~280
    name records in `STATUS.BPE`.
  - Graphics text is small: 9 chapter cards, 2 title logos, the publisher card and 5 movie items (G1-G19 in
    `docs/re/graphics.md`).
  - No earlier patch found (web search; MobyGames and VGMdb refused the fetch). One sequel exists, 飛翔編「うらぎりの戦場」.
- **Next (phase 2):** build the warp from the developers' own menu: `TALK` entry 120 (`ＳＬＧモード`) lists every stage, map,
  event and movie (`docs/re/text.md` §Debug leftovers). First try: force the path at 80021B78 (script 0x79), or load
  entry 120. Hook example: `tools/debug/charlog.lua`; state `work/states/first_dialogue.state` (disc 1, first line).
- **Known problems ahead:** script buffers are 0x5000 bytes and the largest script already uses 0x46F1, so phase 5 must
  enlarge them (`docs/re/archives.md` §Memory). The 8 px font has no lowercase and there is no width table: plan a VWF
  through `putchar` 8002596C. In strings a plain `,` is a pause: escape it as `&,`.
- **Open bugs:** none.
- **Waiting on the user (not blocking):**
  - The emulator window's keyboard input was not tried by hand. To check: open `tools/pcsx/pcsx-redux.exe`, load a disc,
    press the keys mapped to start and circle.
  - English subtitles and credits in the movies mean re-encoded footage inside the patch, likely a large download.
    Default: measure the size in phase 6 and record it before choosing.
