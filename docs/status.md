# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 7. Insert, fit, check is next (phase 6, translation, passed 2026-12-23: `tools/phase6.py`). `build.py` makes both
  discs with all text in English; the redrawn pictures and everything inside the movies are drawn but not in the build yet.
- **Done:** phase 0 setup; phase 1 recon, in `docs/re/` (start at its `README.md`); phase 2 debug tool (`docs/re/debug.md`);
  phase 3 identity build; phase 4 extraction (`docs/script-format.md`); phase 5 engine (`docs/re/engine.md`) and width gate.
  - Phase 6, text: 2242 rows of `script/` in English. Rows of only dots stay empty on purpose: the game draws its own dots
    (seen in the string viewer). `script/glossary_ok.txt` waives single glossary findings, with the reason.
  - Phase 6, movies: `movies/subs.tsv`, 417 subtitles with speaker and times, transcribed by ear (speech recognition, three
    passes, corrected by hand); `movies/cards.tsv` and `movies/credits.tsv` for the text drawn in the pictures.
  - Phase 6, graphics: G1-G17 and G20 redrawn (`docs/re/graphics.md`), G18 and G19 kept Japanese (D16).
  - Reviews by the independent agent: 18 batches, then the 10 chapters of `docs/synopsis.md`. Every Critical and Important
    finding is fixed, and nearly every Minor. The two chapters with Important findings were read again and passed. After any script or
    subtitle edit, `tools/phase6.py` says which chapters need a new verdict.
  - Harness review of phase 6 (2026-12-23): its Important finding (frame ranges of the movie cards) and all Minor ones are fixed.
    Cards measured again on every frame, with fades (D20, D21); 58 subtitles retimed, 8 shortened; the plate behind
    "Ving Co., Ltd." has no visible patch. 17 subtitles stay at 17 to 18.2 letters a second: no silence around them.
    The 5 chapters with shortened subtitles were reviewed again: ok.
  - Seen in the emulator: smoke on both discs, the changed windows and strings of this session.
- **Next (phase 7):**
  1. Import `graphics/en/WALL2_0..8`, `WALL1_89`, `WALL1_94` and the publisher card (`tools/redraw.py`, `publisher()`) in
     `build.py`. They are 8bpp TIMs with their own CLUT, index 0 see-through.
  2. Movie text at run time (D15): hook the strip callback near 8002FAA8 (`docs/re/graphics.md`, Movies). Draw subtitles
     (2 lines of 42 letters at most, outlined, no box) by frame number (15 fps), the cards from their masks as `on_frame()` in `tools/movtext.py` does (fill, fade, black frames; frames count from 0), and the credits as scrolling text.
     The scroll table comes from `tools/credits.py` (`work/mov/credits_scroll.tsv`); the build must not need `work/`.
  3. Extend `tools/check.py` (lint, `romdiff.py` ranges) and set the phase 7 `check` in `docs/status.json`.
- **Not reached by a scene:** the win and lose events of single stages (their text is in the string viewer).
- **Unsure by ear:** the first seconds of `MOV015` (radio talk under music, no subtitle), `MOV006:03` and `MOV010:09`.
- **Open bugs:** none.
- **Waiting on the user (not blocking):**
  - The emulator window's keyboard input was not tried by hand. To check: open `tools/pcsx/pcsx-redux.exe`, load a disc,
    press the keys mapped to start and circle.
  - Someone who understands spoken Japanese could check the three lines above and the five guessed name readings in the
    credits (D18).
