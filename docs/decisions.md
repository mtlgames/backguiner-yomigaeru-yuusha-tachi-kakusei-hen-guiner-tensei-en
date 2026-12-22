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