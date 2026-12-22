# Skill gotchas

One line each: the skill file it belongs in, then the fact.

- `references/setup.md`: `setup_repo.py --rom` lists one file; for a multi-disc game add the other discs to `rom.sha1` by hand.
- `references/setup.md`: PS1 `--selfcheck` at the default 900 frames can land on the publisher logo, where start does nothing, and fail; look at a boot sheet and pass `--frames` for a screen that takes start.
- `scripts/doctor.py`: takes one `--smoke` command; a multi-disc repo needs a wrapper (`tools/doctor_check.py`) to boot each disc.
- `references/platform-ps1.md`: Gage BPE (`BPEver`) blocks store the packed size little-endian here, unlike the 1994 reference code.
- `scripts/str2352.py`: ffmpeg 8 dropped `-vsync`; use `-fps_mode`. Default output of `fps=1/2,tile=10x12` gives a whole movie on one sheet in about a second.
- `references/graphics.md`: for a multi-movie PS1 game, pack all sampled frames into labelled 11x11 sheets; 35 movies read in 12 images.
