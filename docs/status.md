# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 9, the last one, passed 2026-12-23: `tools/release.py --version 1.0 --force`. `build.py` makes
  both discs with everything in English: text, pictures, and the subtitles, cards and credits of the movies.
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
  - Phase 7, pictures: `tools/pictures.py` puts the redrawn cards, logos and publisher card into `WALL1`-`WALL3`.
  - Phase 7, movies: drawn by the engine while a movie plays (`tools/asm/movies.asm`, `docs/re/engine.md` §Movies; D22, D23).
    Played in the emulator from start to end with a shot of every subtitle, card and credit page (`tools/debug/movtour.py`,
    sheets in `work/qa/movies/`). The pace equals the original's, within 9 screen frames a movie.
  - Phase 7, checks: `tools/check.py` now also proves that the EXE changes only at hooks, strings and new memory, that every
    translated string is in the build, that archives change only in the listed entries, and that every other file on both discs
    is the original's, sector by sector. It also needs `docs/polish.md` ticked.
  - `tools/asm/` was hidden by `.gitignore` until phase 7: commits before it can't build the English discs.
  - Phase 8: every scene, edited save, string, movie line and stress save seen on both discs beside the original, on about 500
    sheets judged by the review agent. Fixed on the way: name plates and place windows cut off or too narrow, names touching
    `EXP`, menu alignment, wording. How to redo the tour after any change to the build (about 10 minutes): `docs/re/debug.md` §QA tour.
  - Owner's review note (2026-12-23), three lines: `032:178b` (one person with two sets of memories) and `030:2203` reworded;
    `054:14c3` is the original's own slip, Shizuku's words under Shin's name plate, fixed in the build (D28).
  - Phase 9, playtest: nine agents played chapters 1 to 9 and the ending on the release candidate, each from the chapter's first
    scene, with `tools/debug/cheat.lua` (short battles). No freeze and no dead end. Every report is fixed or ruled on in
    `docs/bugs.md`; the fixes were looked at on the final build. Also tried: a Japanese memory card save, the change to disc 2
    (`tools/debug/swap.lua`; D32), the "Game Cleared" save.
  - Phase 9, tour: done again on the final build; the changed sheets were reviewed twice each.
  - Phase 9, release: `tools/release.py` builds, runs every gate and writes `release/BackGuiner_EN_v1.0.zip` (gitignored): two
    xdelta patches, applied again and compared with the build, and the README.
- **Published 2026-12-24:** v1.0, after a short human QA session of the owner's with no reports (D33). Rebuildable files were
  then removed with `tools/clean.py`; get the emulator back with the skill's `fetch_emu.py` (AGENTS.md, Paths).
- **Next:** bug reports on GitHub. After any change to the text or the build: `docs/re/debug.md` §QA tour, then `tools/release.py` again.
- **Not played:** the lose events of the stages; two of the rubble piles in chapter 7; "Ask her to
  wait" and Kaname and Shizuku boarding their Shells in chapter 9. Their text is in the string viewer. No battle was played
  without the cheat, and no one went through all chapters in one run.
- **Not tried on a console:** the text in movies costs up to 384,000 instructions a frame (the caption of `MOV014`), subtitles
  about 85,000; a frame has 2.26 million cycles. The emulator shows no slowdown, but it may be more generous than a PlayStation.
- **Unsure by ear:** the first seconds of `MOV015` (radio talk under music, no subtitle), `MOV003` at 133 to 151 s (an officer's
  mouth moves under battle noise, no subtitle), `MOV006:03` and `MOV010:09`.
- **Open bugs:** none.
- **Waiting on the user (not blocking):**
  - The emulator window's keyboard input was not tried by hand. To check: open `tools/pcsx/pcsx-redux.exe`, load a disc,
    press the keys mapped to start and circle.
  - Someone who understands spoken Japanese could check the four places above and the five guessed name readings in the
    credits (D18).
