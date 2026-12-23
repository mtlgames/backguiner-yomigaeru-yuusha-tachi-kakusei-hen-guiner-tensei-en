Back Guiner: The Heroes Reborn - Awakening Chapter "Guiner Reincarnation" (PlayStation)
English translation patch v{VERSION}
========================================================================================

Unofficial fan translation of "BackGuiner: Yomigaeru Yuusha-tachi - Kakusei-hen - Guiner Tensei"
(バックガイナー よみがえる勇者たち 覚醒編「ガイナー転生」), a story-driven strategy game on two discs,
Ving, 1998. This zip holds only two patches and this file. No game data is included, and patched
discs are not distributed: you need your own dump of both Japanese discs.

The discs it applies to
  One MODE2/2352 track each.
{BASE}

The patched discs
{PATCHED}

How to patch
  1. Check that your two .bin files match the first set of hashes. Other dumps don't work.
  2. Apply BackGuiner_EN_v{VERSION}_Disc1.xdelta to disc 1 and BackGuiner_EN_v{VERSION}_Disc2.xdelta to disc 2,
     with xdelta3 or a program built on it, such as Delta Patcher. On the command line:
       xdelta3 -d -B 741007008 -s "original disc 1.bin" BackGuiner_EN_v{VERSION}_Disc1.xdelta "Back Guiner (English) (Disc 1).bin"
       xdelta3 -d -B 720779808 -s "original disc 2.bin" BackGuiner_EN_v{VERSION}_Disc2.xdelta "Back Guiner (English) (Disc 2).bin"
  3. Beside each patched .bin, make a text file with the same name and the ending .cue. For disc 1:
       FILE "Back Guiner (English) (Disc 1).bin" BINARY
         TRACK 01 MODE2/2352
           INDEX 01 00:00:00
     and the same for disc 2 with its own name in the first line.
  4. Open the .cue of disc 1 in your emulator and start the game.

Playing
  - Start from a fresh boot, not from a savestate: savestates of the Japanese discs or of another version of
    the patch hold old text and code. Memory card saves of the Japanese version work.
  - Circle confirms, cross cancels. On the battlefield, cross on an empty tile opens the system menu (save,
    settings, end turn).
  - The game asks for disc 2 after chapter 5. If your emulator doesn't take the new disc ("There is no disc";
    PCSX-Redux does this with the Japanese discs too), save when the game offers it just before, start disc 2
    and load that save.

Tested in PCSX-Redux with a Japanese BIOS (SCPH-5500): all nine chapters and the ending were played, one by
one, by AI playtesters with a cheat that shortens the battles. Not tested on a real console.

Translation status
  Story, adventure mode, battles .. translated
  Menus, help, names, weapons ..... translated
  Movies .......................... English subtitles; captions and cards translated
  Title, chapter cards, logos ..... translated
  Credits ......................... translated
  Songs ........................... not subtitled
  Voices .......................... Japanese

Known issues
  - The readings of five staff names in the credits, and a few movie lines understood by ear, are best guesses.
  - Signs and markings that are part of the art stay Japanese.
  Report bugs at
  https://github.com/mtlgames/backguiner-yomigaeru-yuusha-tachi-kakusei-hen-guiner-tensei-en/issues
  A memory card or savestate helps most.

Credits
  Translation, hacking and tools: minhnhattonthat.
  Made with extensive AI assistance (Claude by Anthropic). Corrections are very welcome.
  Pictures drawn with Abril Fatface, Russo One and Liberation Sans (SIL Open Font License 1.1).
  Back Guiner is (c) 1998 Ving. This project is not affiliated with them.
