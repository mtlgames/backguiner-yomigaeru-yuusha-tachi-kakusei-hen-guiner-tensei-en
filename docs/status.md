# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 5. Engine spike and marker build is next (phase 4, extract, passed 2026-12-23). `build.py` works; its discs
  still equal the dumps, because `edits()` is empty.
- **Done:** phase 0 setup; phase 1 recon, all in `docs/re/` (start at its `README.md`), proven by `tests/test_formats.py`;
  phase 2 debug tool (`docs/re/debug.md`), proven by `tools/debug/regen.py`; phase 3 identity build, proven by
  `tests/test_identity.py` (archives, compression) and `tests/test_identity_discs.py`.
  - Repacking is byte-exact at every level: discs (`disc.pack`), archives (`bpe.pack`), compressed entries
    (`bpe.compress`). Files and entries may grow and move (`docs/re/archives.md` §Rebuilding the discs).
  - Both discs share one executable and one `DATA/`: one script to translate. Only the movies differ.
  - Phase 4: all text is in `script/` (2243 rows, about 43,200 characters: 1504 script lines, 485 EXE strings, 226 names,
    28 speakers), format in `docs/script-format.md`, proven by `tests/test_extract.py`. Battle quotes, shouts, chants and
    profiles are labelled with their speaker from the game's own tables. `tak.build()` writes scripts of any length.
  - Graphics text is small: 9 chapter cards, 2 title logos, the publisher card and 5 movie items (G1-G19 in
    `docs/re/graphics.md`).
  - Debug tool: 173 scenes from a cold boot (every stage, story scene, movie, room, menu and battle window; states and
    shots in `work/states/disc1`, `disc2`), 8 edited saves, and all 3278 strings in the game's own windows
    (`work/qa/view/strings.tsv`).
  - No earlier patch found (web search; MobyGames and VGMdb refused the fetch). One sequel exists, 飛翔編「うらぎりの戦場」.
- **Next (phase 5):** an inserter in `build.py` `edits()` (`extract.load()`, `gametext.encode()`, `tak.build()`,
  `bpe.compress()`, `bpe.pack()`; EXE strings moved to new RAM with every reference patched), the font and VWF, bigger
  script buffers, then the marker build and a measured `docs/boxes.tsv`. The `box` column is only a first grouping.
  - The references that `exerefs.py` misses are listed in `docs/re/text.md` §Strings in the EXE.
  - The save titles (`card_title`) are drawn by the BIOS memory card screen, not by the game's print: Shift-JIS only, no
    codes and no `&` escapes.
- **For phase 5, from the debug tool:**
  - `warp.lua` patches the EXE in RAM at fixed addresses and first checks the words it expects there. If the engine work
    moves or changes that code, update them; "no PATCHED line" in the log means they no longer match.
  - Menu scenes are proven by the EXE address of a string they draw (`shows`). When strings move, map the new addresses
    back in `text_id()` of `warp.lua`.
  - `regen.py --build` runs the scenes on the English discs, but not the string viewer yet: give `view.py` the build's
    `--cue` and `--tree`.
- **Known problems ahead:** script buffers are 0x5000 bytes and the largest script already uses 0x46F1, so phase 5 must
  enlarge them (`docs/re/archives.md` §Memory). The 8 px font has no lowercase and there is no width table: plan a VWF
  through `putchar` 8002596C. `gametext.encode()` escapes `,` and the other control characters as `&,`; not checked yet:
  that the three other text routines (80026778, 800267D0, 80027804) honour the `&` as `print` does.
- **Not reached by a scene:** the win and lose events of single stages (their text is in the string viewer), and the
  chants of special attacks (EXE 013984 on).
- **Open bugs:** none.
- **Waiting on the user (not blocking):**
  - The emulator window's keyboard input was not tried by hand. To check: open `tools/pcsx/pcsx-redux.exe`, load a disc,
    press the keys mapped to start and circle.
  - English subtitles and credits in the movies mean re-encoded footage inside the patch, likely a large download.
    Default: measure the size in phase 6 and record it before choosing.
