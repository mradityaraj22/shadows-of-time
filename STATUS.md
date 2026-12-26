# Status

Updated 2026-12-26. Read this first if you are picking the project up.

| Phase | State |
| --- | --- |
| 1 Engine against NASA | Done. 500 to 2100 CE passes every limit. Before 500 CE the time limit and the type-margin rule **fail**, and stay reported as failed |
| 2 Historical record | Done. Hyderabad plates of Pulakeshin II, see `docs/RECORD.md` |
| 3 Bayesian ranking | Code and assumptions frozen. Real blind test (seed 2) runs first, then `scripts/investigate.py` once |
| 4 Checks | Calendar check passed. Next: blind test, sensitivity, independent tool, fresh review, clean rebuild |
| 5 Paper | Not started |
| 6 Video | Not started |
| 7 Handover | Not started |

## How to run
```bash
uv sync
uv run python scripts/fetch_ephemeris.py     # small excerpts of JPL files, not committed
uv run pytest
uv run python scripts/validate.py            # NASA catalogue, about 3 minutes
uv run python scripts/validate_calendar.py
uv run python scripts/blind_test.py
uv run python scripts/investigate.py
uv run python scripts/independent_check.py
```

## Rules that must not change
Limits live in `VALIDATION.md` and `ASSUMPTIONS.md` and are never loosened. Failures stay in `RESEARCH_LOG.md`.
No release, website change or post without Aditya's yes.
