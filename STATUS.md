# Status

Updated 2026-12-26. Read this first if you are picking the project up.

| Phase | State |
| --- | --- |
| 1 Engine against NASA | Done. 500 to 2100 CE passes every limit. Before 500 CE the time limit and the type-margin rule **fail**, and stay reported as failed |
| 2 Historical record | Done. Hyderabad plates of Pulakeshin II, see `docs/RECORD.md` |
| 3 Bayesian ranking | Done, then corrected once after a re-check: 613 at 57%, 612 at 23%, no eclipse 16%. First version kept in `results/*_registered.json` |
| 4 Checks | Done. Passes and failures are in the results table of `VALIDATION.md`. A clean clone rebuilt every number |
| 5 Paper | `paper/shadows-of-time.pdf`. Published as a preprint on Zenodo, https://doi.org/10.5281/zenodo.25646183. Not submitted to a journal |
| 6 Video | Dropped. Aditya decided on 2026-12-26 not to make one |
| 7 Handover | `README.md`, `DEFENCE.md`, `website-handover/` |

## Next
1. Aditya reviews everything.
2. Only after Aditya says yes: a GitHub release, the website update, any post.

## How to run
```bash
uv sync
uv run python scripts/reproduce.py
```
Single steps are listed in `scripts/reproduce.py`.

## Rules that must not change
Limits live in `VALIDATION.md` and `ASSUMPTIONS.md` and are never loosened. Failures stay in `RESEARCH_LOG.md`.
No release, website change or post without Aditya's yes.
