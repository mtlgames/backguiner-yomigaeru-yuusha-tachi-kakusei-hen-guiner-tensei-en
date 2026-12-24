# Decisions

The user's rulings on scope, style and trade-offs, newest last. Read before asking the user anything; if a later
decision replaces one, mark the old one "replaced by D<n>" instead of deleting it. Binding term spellings live in
`glossary.md`; this file holds the why.

D1-D9 come from the owner's standing answers for unattended runs (harness prompt, 2026-12-23).

| # | Date | Question | Options offered | Decision and reason |
|---|---|---|---|---|
| D1 | 2026-12-23 | Honorifics and name order | keep (-san), drop; JP or Western order | Keep honorifics; Western name order (given name first). |
| D2 | 2026-12-23 | Romanization source for names | official art, earlier patch, Hepburn | Official English names where they exist, else an earlier fan patch, else Hepburn without macrons. |
| D3 | 2026-12-23 | Credits | stay Japanese, translate | English. |
| D4 | 2026-12-23 | Abbreviations | engine work first (default), abbreviate | Skill default: full names and terms, engine work before shortening. |
| D5 | 2026-12-23 | Graphics text left in Japanese | none (default), list | None: translate all of it (titles, menus, banners, cards). Keep the Japanese logo only if it has no official English version. |
| D6 | 2026-12-23 | Specs and plans | need approval, pre-approved | Pre-approved; keep going through every checkpoint. |
| D7 | 2026-12-23 | Existing saves or states | any the user has | None provided; build the debug tool as usual. |
| D8 | 2026-12-23 | Review agent | agent[:model[:effort]] | `claude:claude-opus-5-6:high`, through the skill's `scripts/review_agent.py` (harness setting). |
| D9 | 2026-12-23 | Publishing | - | Commit and push to main. Never run `gh release create`, never change the repo's visibility: the run ends at a built and verified release zip. |
| D10 | 2026-12-23 | Title spelling | BackGuiner (dump name), Back Guiner (in-game logo) | Back Guiner: the English logo at the end of the game (`MOV035`) is official (D2). The repo and file names keep the dump spelling. |
| D11 | 2026-12-23 | Font (pre-approved) | the game's 8 px font, a new proportional font, a third-party font | Proportional font made from the game's own letters (`docs/fonts.md`): keeps the look, fits about 50 letters a line, no licence. |
| D12 | 2026-12-23 | Tight boxes (pre-approved, D4) | shorten, widen | Widen the windows and columns in the engine (`docs/re/engine.md` §Wider windows). Only the rows 8 px apart (level, HP, page) keep the game's 8 px capitals. |
| D13 | 2026-12-23 | Typing speed (pre-approved) | same per letter, faster | A letter waits 3/8 of a Japanese character: a full box takes as long as in the original. |
| D14 | 2026-12-23 | Names with no official Latin spelling (pre-approved) | plain Hepburn, most plausible Latin word | Most plausible Latin spelling, listed in `glossary.md` (Lucita, Zelwied, Grobex, Rigolz, Galderant...). No official spelling was found. |
| D15 | 2026-12-23 | Subtitles and text in movies (pre-approved) | re-encode the movies, draw at run time | The engine draws them into the decoded picture: outlined text, no box, no footage in the patch, no quality loss. Cards and credits: same method, on cleared rows. |
| D16 | 2026-12-23 | Markings inside the art (G18 特機/特警 on robots, G19 the 武 scroll) (pre-approved) | redraw, keep | Kept: scenery, not information. |
| D17 | 2026-12-23 | Songs over the credits (pre-approved) | subtitle, leave | Not subtitled: the screen is full of credits and the lyrics are third-party text. |
| D18 | 2026-12-23 | Credits, names with an uncertain reading (pre-approved) | keep kanji, best reading | Best reading, from anime staff databases where listed: Masayoshi Onuki, Akiko Asago, Harutsugu Ishiguro, Tadashi Ishimaru and Yun-geun Jang are guesses. |
| D19 | 2026-12-23 | Officers on foot in the unit list (pre-approved, D4) | full names, given names | Given names (Tomoe, Kaname, Shizuku): "Kaname Yashiro" is wider than the 80 px column and all three follow one rule. Their pilot column shows the full name. |
| D20 | 2026-12-23 | Movie cards that fade or dissolve (pre-approved) | cleared rows with a hard cut, fade per frame, rebuild the dissolve | Fade the English per frame (`fade` in `movies/cards.tsv`). `MOV001`: the English fades out sharp while the line above blurs. `MOV035` 45-46, 68-70 and 727-731 (zoom-in, cross-dissolves): the whole screen is black, so the picture cuts 3 to 5 frames early or late instead of showing a black band. |
| D21 | 2026-12-23 | Speed of the `MOV014` caption (pre-approved) | 4.2 px a frame as in the original, slower | 3.0 px a frame: the English is shorter, so it leaves the screen when the original does and is easier to read. |
| D22 | 2026-12-23 | Look of the movie subtitles (pre-approved) | the 12 px letters as in menus, the same in bold | Bold (each pixel twice, side by side) with a black outline, last line at row 222: one-pixel strokes were hard to read on bright scenes. |
| D23 | 2026-12-23 | Scroll speed of the credits (pre-approved) | the measured rows of every frame, evened out | Evened out over 100 frames (`movies/scroll.tsv`): the measurement jumps up to 6 rows where the screen is nearly empty, which would show as jerks. |
| D24 | 2026-12-23 | Gauge labels in battle (pre-approved) | proportional letters, the game's own 8 px capitals | `SYNCHRO`, `BURNING` and `LEVEL UP` in the game's 8 px capitals, like `HP`, `LV` and `EXP` beside them. Menu commands and help texts stay in the normal font (`Synchro`, `Burning`). |
| D25 | 2026-12-23 | Speaker's name plate and profile window (pre-approved) | one wide plate, a plate as wide as the name; larger profile window, the original one | The plate keeps the original's 96 px and grows only for a longer name. The profile window is the original's, with 4 lines of 12 px. |
| D27 | 2026-12-23 | 命中率 on the weapon screens (pre-approved) | "Accuracy", "Hit Rate" with the columns moved, "Hit" | "Hit 100%": "Accuracy 100%" is 84 px where the picture of the weapon's area leaves 76, and the columns are shared by three screens. |
| D26 | 2026-12-23 | Leftovers seen in visual QA (pre-approved) | fix, keep | Kept: the soft band behind the `MOV014` caption (removing it means re-encoding, D15); traces of at most 3 of 255 levels where movie cards were; memory-card titles without "Awakening Chapter" (the title field is full); the chapter number as `4.` in the save list and `BP` in the weapon list (box widths). |
| D28 | 2026-12-23 | `054:14c3`, Shizuku's line under Shin's name plate (owner's review note) | keep the original's slip, fix it | Fixed. The portrait changes to Shizuku and she speaks to Shin, but the original has no op 59 there, so the plate still says 水樹 慎 (seen on the original disc). `insert.talk()` adds the name (`extract.MISSED_NAMES`); scene `adv4_pool` shows it. Every other line with a portrait was compared with its plate: no second case. |
| D29 | 2026-12-23 | Pages with only dots (playtest; pre-approved) | keep the game's own dots at mid-height, `...` | `...` in all six such pages (003:08ec, 008:1397, 008:13c9, 054:0f48, 056:2eb6, 057:115a): four playtesters took the Japanese dots for untranslated text. |
| D30 | 2026-12-23 | Pilot names 特警隊員 and 陸自隊員 in battle (playtest; pre-approved) | the force ("Special Police"), one person | "Police Officer" and "Ground Soldier" (sta1:029, sta1:030): the name is the subject of "... attacks!", one pilot. |
| D31 | 2026-12-23 | xdelta3 search settings for the patches (pre-approved) | the skill's thorough search, a lighter one | The lighter one (`-C 16,16,4,64,16,64,64` in `tools/release.py`): on disc 2 it took 14 s and 1.6 GB of memory, the thorough one 6.4 GB and many minutes. The disc 2 patch is about 0.35 MB, so there is little left to gain. |
| D32 | 2026-12-23 | Disc change after chapter 5 can't be finished in PCSX-Redux (pre-approved) | change the game's disc check, leave it | Left alone: the original stops at the same "no disc" message there, so it is the emulator. The README tells players to save and start disc 2 from the save. |
| D33 | 2026-12-24 | Publishing v1.0 (the owner's word after their QA session; replaces D9 for this release) | - | Published: the repo made public, release `v1.0` with the zip. Later releases still need the owner's word. |
