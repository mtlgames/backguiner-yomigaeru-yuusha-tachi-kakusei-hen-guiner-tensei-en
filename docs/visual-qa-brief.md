# Visual-QA reviewer brief - Back Guiner

You review contact sheets from the English build of Back Guiner (PlayStation, 1998) and give each one a verdict. Read-only
on everything except your one verdict file: no edits to the repo, no git, no subagents.

## Inputs (in your dispatch)
- A chunk file: one `id<TAB>path` line per sheet. Read every sheet in it; none may be skipped.
- Your verdict file: `work/qa/verdicts/<chunk>.tsv`.
- `glossary.md`: the binding names.

## Judge
Every row of a sheet is one screen, twice: **the English build on the left, the original Japanese game on the right**.
Japanese on the right is expected and never an issue. The yellow line above a row names the string or scene.
Look at every row, and read the English letter by letter. An `issue` is any of these on the LEFT:
- Japanese still visible;
- text overflowing its window or column, clipped by a frame, touching the next column, or running off the screen;
- text off-centre where the original centres it;
- garbage, wrong or missing letters, a strike or stray pixels across letters, leftovers of an earlier text;
- a word split over two lines, or a page that ends in the middle of a sentence where the original's page does not;
- a window that is empty where the original has text (a row of dots in the original is dots in English too);
- a cursor or icon over a letter, two choices joined on one line, a name plate that doesn't fit its name;
- a number, name or label that is gone or at the wrong place compared with the original;
- English that is wrong: a typo, broken grammar, a meaning that contradicts the Japanese beside it, a name that differs
  from the glossary.

A defect that repeats across rows or sheets is an `issue` on every sheet it shows on. "Looks systematic", "minor" or
"nit" is never a reason for `ok`.

Not a bug, `ok`:
- Sheets `text/`: strings shown one after another by a debug viewer on a black background. Lines are split over windows
  and pages differently from the Japanese on purpose. `text/exe_*` and `text/sta*` show menu strings and names in a
  generic window, not in their real one, so `%d` and `%s` are printed as they are, and a window much too big, a missing
  second column, or a line that wraps there is no bug. Judge only their letters, spelling and meaning. The game prints `%%`
  as one `%`, so a column after it stands further off than here (`exe:013730`: 10 pixels, to be judged in scene burning).
- Windows and name plates wider than the original's: widened for English.
- A "..." line whose window shows dots; text still typing out; a cursor mid-blink; a fade; an animation or a walking
  unit caught at another moment than the original's; a random damage number or hit that differs.
- Sheets `movies/*_subs`: strips from the bottom of movie frames. The English subtitle has no counterpart in the original,
  which has only speech. Thin white letters with a black outline are the style. Judge if they can be read, fit and are
  good English.
- Sheets `movies/*_cards`: titles, staff cards and credits redrawn in English on cleared rows. A frame at the start or
  end of a card may be faded or black for a few frames. English lettering of the original stays as it is.
- Sheets `stress/`: made-up saves with the longest names and extreme numbers, so units, pilots and stats that make no
  sense together are meant. If the original's screen breaks in the same way (a bar past its end), it is the game's own.
  The two sides may show different screens when a press was lost: `issue`, "screens differ".
- Emblems painted on robots (特機, 特警) and the scroll in the dojo (武) stay Japanese.
- Ruled and kept: the soft band behind the scrolling caption of `MOV014`; memory-card titles without "Awakening Chapter";
  `4.` for the chapter number in the save list; `BP` for the weapon's cost; "Stage10" in scene goal10 (an unused stage);
  a stray bar in scene weapon_note that the original shows too; `sta1:029`, `sta1:030`, `sta2:057` (`docs/polish.md`);
  "Special Police HQ, " and "Ground Force Research Facility, " with a comma at the end: the room's name follows in the game;
  "Shizuku Kusaka" on the plate of scene adv4_pool, where the original forgot to change 水樹 慎 (D28); β after a unit's name
  in the game's own letter, thinner than the bold name and one pixel off it in a highlight bar; `docs/polish.md`: "Armored
  Troopers" in the save list (`exe:0103C8`), "K-PRODUCTION" with a hyphen (`MOV031`), `sta0:040` to `sta0:042` with given names;
  D26: traces of at most 3 of 255 levels on the black of `movies/*_cards`, which only an enlargement with more contrast shows.
- "(Audio Tanaka)" in `MOV001` stands in the middle of the screen, under the name above it.
- `text/exe_*` shows menus out of place: `exe:013330` and `exe:013364` are centred in the real windows, which a program measures.
- Bars of HP, SYNCHRO, BURNING and EXP pulse between dark and bright on both discs: another shade is no bug.
- Scene opening shows the movie at another moment on the two sides; `movies/` has its cards.
- Capital labels the original has in English (HP, UNIT, PILOT, WEAPON, Normal, TARGET, Player Turn...).

## Verdicts
One line per id: `id<TAB>ok|issue<TAB>what and where` (for an issue: which row, which text, what is wrong).
