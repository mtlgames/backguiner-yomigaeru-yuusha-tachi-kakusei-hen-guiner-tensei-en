# Skill gotchas

One line each: the skill file it belongs in, then the fact.

- `references/setup.md`: `setup_repo.py --rom` lists one file; for a multi-disc game add the other discs to `rom.sha1` by hand.
- `references/setup.md`: PS1 `--selfcheck` at the default 900 frames can land on the publisher logo, where start does nothing, and fail; look at a boot sheet and pass `--frames` for a screen that takes start.
- `scripts/doctor.py`: takes one `--smoke` command; a multi-disc repo needs a wrapper (`tools/doctor_check.py`) to boot each disc.
