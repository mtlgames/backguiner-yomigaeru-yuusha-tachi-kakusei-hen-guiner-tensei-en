# Bugs

Tick `- [x] (fixed in <build>)` once re-checked from the cited state. `tools/release.py` needs every line ticked.

## 2026-12-23 agent playtest of the release candidate
Nine playtesters (`docs/playtester-brief.md`) played chapters 1 to 9 and the ending on the discs of phase 8 (sha1 d026f70b6dcf,
7b8ad73ed91b), with `tools/debug/cheat.lua`. Every chapter was played to its end: no freeze, no place to get stuck, no garbage. The fixes
are in the discs of v1.0 and were looked at there. Evidence: `work/playtest/c1` to `c9`, sessions in `work/playtest/rc1/`.

### Layout
- [x] c9 step 0055: "Research Facility, Computer Room" in a narrow window over the end of the wide one of the map before it. Fixed: wide window (`insert.LONG_PLACES`, 059:240f); every other place window checked, no second case.
- [x] c7 step 0145: "Natsumi Midorikawa" over "Kills" on her pilot page. Fixed: the label starts 17 px further right (`exe:013594`). `tools/debug/stress.py` had photographed the weapon page instead; it now opens the pilot page.
- [x] c3 0025, c5 0072, c7 0105: "Overwrite it?Yes". Fixed: a gap, as in the Japanese (`exe:01294C`).
- [x] c3 0069, c4 0015, c6 0065, c7 0066: silent pages with the game's own dots at mid-height. Fixed: `...` in all six (003:08ec, 008:1397, 008:13c9, 054:0f48, 056:2eb6, 057:115a).

### Wording
- [x] c1 0030: "Wipe out the demon Rigolz!" read as one demon. Now "the Rigolz demons" (001:0ba0, 010:02ac).
- [x] c2 0027: the question before quitting had no question mark (`exe:0131F4`).
- [x] c2 0019, c4 0047: Burning's "damage halved" read as damage dealt. Now "and half damage taken" (`exe:013730`).
- [x] c2 0055: "Special Police attacks!" for one pilot. Now "Police Officer", and "Ground Soldier" (sta1:029, sta1:030).
- [x] c4 0008: Yata's "Nothing at all" didn't answer Masamitsu. Now "What did you just say to me!?" (030:302d).
- [x] c4 0013: "work as our hands and feet". Now "come and do our legwork" (030:2a2e).
- [x] c5 0069: "Mt." and "Asami" on two lines (031:0ad3).
- [x] c5 0040: "if one gets right up close" after "anyone" (055:303c).
- [x] c6 0023: the training sounded as if it were over (056:3243).
- [x] c6 0145: "learn more" for "faster" (MOV019:15).
- [x] c7 0025: "Ding-dong!" for a quiz chime. Now "Ding ding ding!" (057:26e9).
- [x] c8 0076: "All aboard the Tortoise!" while driving. Now "Let's roll, Tortoise!" (MOV025:08).
- [x] c9 0054: "Kaname sure is pushy" after she knocked out two guards. Now "doesn't mess around" (059:2247).
- [x] c3, note: "Move it! Stay back!" sounded like two opposite orders (MOV009:09).

### Ruled: not a bug
- [x] c5 0034: Shin says Aida-san, then Hibiki-san, in one talk: the Japanese does the same (055:3288, 055:335d).
- [x] c1, note: in the scripted rescue two police units hit themselves: the cheat's 1 HP enemies die before their turn in the script. The build changes no battle code (`tests/test_build.py`).
- [x] c1, note: an officer opens his mouth at `MOV003` 133 to 151 s with no subtitle: loud battle sound there, and neither of the two speech transcripts found a word.
- [x] c7, note: Full Attack doesn't carry out rescues or walk to an exit: the original's AI; the Objective window says what to do.
- [x] Disc change ends at "There is no disc" in PCSX-Redux: the original does the same there (`docs/re/debug.md` §Saves). With the drive reported as ready, disc 2 goes on with chapter 6.
