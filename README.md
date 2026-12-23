# Back Guiner: Yomigaeru Yuusha-tachi - Kakusei-hen "Guiner Tensei" English translation

Unofficial English fan translation of **Back Guiner: Yomigaeru Yuusha-tachi - Kakusei-hen "Guiner Tensei"** (PlayStation,
2 discs, Ving, 1998): the source text and tools that build the patch. In English: *Back Guiner: The Heroes Reborn -
Awakening Chapter "Guiner Reincarnation"*.

**Just want to play?** Download the patch from [Releases](../../releases) and follow its README. This repository holds
no game data you can play; you need your own dump of the Japanese game.

**Found a bug?** [Report it](../../issues/new/choose): untranslated text, typos, overflow, crashes. Attaching a savestate
or memory card helps most.

## Translation status

| Part | Status |
|---|---|
| Story, adventure mode, battle dialogue | Translated |
| Menus, help texts, units, weapons, profiles, system messages | Translated |
| Movies | English subtitles; cards and captions translated |
| Title screen, logos, chapter cards | Translated (signs and markings inside the art stay Japanese) |
| Credits | Translated |
| Songs | Not subtitled |
| Voices | Japanese |

Tested in PCSX-Redux with a Japanese BIOS: all nine chapters and the ending were played, one by one, by AI playtesters with a
cheat that shortens the battles. Not tested on a real console.

Known issues: the readings of five staff names in the credits and a few movie lines understood by ear are best guesses. In
PCSX-Redux the disc change after chapter 5 doesn't work, with the Japanese discs either: save when the game offers it, start
disc 2, load that save. See also [Issues](../../issues).

## The discs it needs

| Disc (Japan), one MODE2/2352 track | Size | CRC32 | SHA-1 |
|---|---|---|---|
| Disc 1 | 741,007,008 bytes | `269B6A9F` | `847f599a4966e4ee706572e6a5078a4c68a42ee7` |
| Disc 2 | 720,779,808 bytes | `A30FB7AF` | `45ab6ce32712af716627b86004854359e0065258` |

Memory card saves of the Japanese version work with the patch. Savestates don't: they hold the old text and code, so start
from a fresh boot.

## What's here

| Path | What it is |
|---|---|
| `script/` | Every text block: original Japanese and English. Translation fixes go here. |
| `movies/`, `graphics/` | Movie subtitles, cards and credits; the redrawn pictures. |
| `glossary.md` | Binding names, terms and style rules. |
| `build.py`, `tools/` | Python build chain: extract, insert, lint, emulator QA, release. |
| `tests/` | Tests (those that need the discs skip when they are absent). |
| `docs/re/` | Reverse-engineering notes. |
| `docs/decisions.md`, `docs/status.md`, `docs/status.json` | Rulings with their reasons; current progress and open bugs; each phase's check and whether it passed. |
| `docs/fonts.md` | Fonts used and their licences. |
| `AGENTS.md` | Instructions for coding agents (`CLAUDE.md` points to it). |
| `.codex/agents/`, `.opencode/agents/` | Subagent types (translator, reviewer, visual QA, playtester, graphics) for Codex and opencode; Claude Code gets them from the plugin. |

## Build your own patched discs

Needs Python 3.12+ and your own dump of the Japanese game.

```sh
git clone https://github.com/mtlgames/backguiner-yomigaeru-yuusha-tachi-kakusei-hen-guiner-tensei-en
cd backguiner-yomigaeru-yuusha-tachi-kakusei-hen-guiner-tensei-en
pip install unicorn numpy pillow capstone
# copy both discs (.bin and .cue) to rom/, named as in rom.sha1; the build refuses any other dump
python -X utf8 build.py                                # -> build/backguiner_en_disc1.cue and _disc2.cue
python -X utf8 tools/check.py                          # tests + text lint
```

## Support

If you enjoy this translation, you can support my work on Ko-fi:

[![Support me on Ko-fi](https://ko-fi.com/img/githubbutton_sm.svg)](https://ko-fi.com/minhnhattonthat)

## Licence

Tools and English translation: MIT. The original Japanese text in `script/` is Ving's and is included only so
the translation can be checked against it. Back Guiner is (c) 1998 Ving; this project is not affiliated with them.
Do not share patched ROMs.

The translation was made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
