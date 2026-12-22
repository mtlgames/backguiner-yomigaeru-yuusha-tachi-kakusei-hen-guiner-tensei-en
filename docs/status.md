# Status

Updated at the end of every session. Keep it to what the next session needs; history is in git.

- **Phase:** 1. Research and recon is next (phase 0, setup, passed 2026-12-23). No build yet.
- **Done:** repo wired (hooks, `rom.sha1` for both discs, `tools/check.py`, `tools/doctor_check.py`); PCSX-Redux
  qa-2, SCPH-5500 BIOS, mkpsxiso, armips and xdelta3 in `tools/`; owner's standing rulings in `docs/decisions.md`.
  Emulator self-check (boot, input, Lua) passes on disc 2: `--selfcheck --frames 1300`. Disc 1 fails it at the
  default 900 frames because start does nothing during the VING logo; its input is shown working by
  `tools/routes/boot.txt`, which skips the movie and opens the title menu. The guard hook blocks the canary in-session.
- **Seen so far (original):** both discs boot on their own and show the same title menu (はじめから / データロード /
  オプション, cursor on データロード). Disc 1 plays an opening movie with English staff cards (some with small Japanese
  studio names). The load screen checks the memory card, then lists slots.
- **Next:** phase 1 per the skill: earlier patches and official English names, disc file lists for both discs, text
  encoding, pointers, control codes, compression, free space, graphics-text survey (title logo and subtitle, VING logo
  card, movie cards already seen). Confirm publisher and year for the README, whose placeholders are still unfilled.
- **Open bugs:** none.
- **Waiting on the user:** (not blocking) the emulator window's keyboard input was not tried by hand, as nobody was
  present. To check: open `tools/pcsx/pcsx-redux.exe`, load a disc, press the keys mapped to start and circle.
