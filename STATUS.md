# Status

Updated 2026-12-26. Read this first if you are picking the project up.

| Phase | State |
| --- | --- |
| 1 Engine against NASA | Done. 500 to 2100 CE passes every limit. Before 500 CE the time limit and the type-margin rule **fail**, and stay reported as failed |
| 2 Historical record | Done. Hyderabad plates of Pulakeshin II, see `docs/RECORD.md` |
| 3 Bayesian ranking | Done, then corrected once after a re-check: 613 at 57%, 612 at 23%, no eclipse 16%. First version kept in `results/*_registered.json` |
| 4 Checks | Done. Passes and failures are in the results table of `VALIDATION.md`. A clean clone rebuilt every number |
| 5 Paper | `paper/shadows-of-time.pdf`. Not submitted anywhere |
| 6 Film | Built by `video/make.sh` into `video/shadows-of-time.mp4` (about 80 MB, so kept out of git), with marked spaces for three clips. Script and shot list in `video/SCRIPT.md` |
| 7 Handover | `README.md`, `DEFENCE.md`, `website-handover/` |

## Next
1. Aditya reviews everything.
2. Aditya films the three clips and records the voice; they go into the marked spaces in `video/render.py`.
3. Only after Aditya says yes: a GitHub release, the website update, any post.

## How to run
```bash
uv sync
uv run python scripts/reproduce.py    # everything except the film
sh video/make.sh                      # the film; needs ffmpeg and Manim
```
Single steps are listed in `scripts/reproduce.py`.

## Rules that must not change
Limits live in `VALIDATION.md` and `ASSUMPTIONS.md` and are never loosened. Failures stay in `RESEARCH_LOG.md`.
No release, website change or post without Aditya's yes.
