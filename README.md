# Shadows of Time

**Given an incomplete historical account of an eclipse, which real eclipse fits it best, and how certain can we be?**

ETERNITY, Investigation 001. By Aditya Raj. This is an independent student project. The University of Edinburgh, where I study, has not reviewed, funded or endorsed it.

![The two candidate eclipses](docs/maps.png)

## The answer
A copper-plate grant of the early medieval king Pulakeshin II says he gave away a village on account of an eclipse of the Sun, at the new moon of Bhadrapada, when 534 years of the Shaka era had passed.

| Eclipse | Probability | Why |
| --- | --- | --- |
| **23 July 613** | **57%** | nearly total at his capital Badami, close to noon, but the year is one too late |
| 2 August 612 | 23% | the year is right, but it was night in India |
| No eclipse fits | 16% | the record itself may be wrong |
| All 502 others | 4% | |

On a scale fixed before the ranking this is **leading but open**. It is not proof. Both dates were proposed by scholars long ago; what is new here is the ranking and the measured uncertainty.

My first result was 69%. A re-check then found two counts used with the wrong definition and one record sorted wrongly. Fixing them brought it down to 57%. Both versions are kept.

## What passed and what failed
| Check | Result |
| --- | --- |
| Engine against 19,612 NASA eclipses, 500 to 2100 CE | passed every limit |
| The same before 500 CE | **failed** the time limit (309 s, limit 180 s) and one rule about eclipse types |
| Indian calendar against 60 published dates | passed |
| Blind test, 6,000 made-up records in ten "worlds" | passed every limit. When the model's assumptions hold, right 82% of the time (simple baseline 53%) and 84% sure on average |
| 38 real dated records | right on 37. Of the 32 that name a real eclipse, 31 right (baseline 25). The answers come from the same scholar as my error rates, so this is weaker than it looks |
| Outside tool 1, Astronomy Engine | **failed**: up to 776 s and 0.09 in magnitude |
| Outside tool 2, Swiss Ephemeris, added after that failure | passed: within 60 s and 0.004 |

Details: [VALIDATION.md](VALIDATION.md), [ASSUMPTIONS.md](ASSUMPTIONS.md) and the failures in [RESEARCH_LOG.md](RESEARCH_LOG.md).

## Rebuild everything
Needs [uv](https://docs.astral.sh/uv/), and LaTeX with `latexmk` for the PDF.
```bash
uv sync
uv run python scripts/reproduce.py
```
It downloads small excerpts of two JPL files, runs every test, rebuilds every number, table and figure and the paper, and compares them with the results stored here. Allow 10 to 30 minutes.

## Where things are
| Path | What |
| --- | --- |
| `paper/shadows-of-time.pdf` | the paper (preprint, not peer reviewed) |
| `docs/RECORD.md` | the record, its wording and what scholars said |
| `src/shadows/` | eclipses, calendar, probabilities |
| `scripts/` | one script per result |
| `results/` | every number, as JSON |
| `DEFENCE.md` | the project in simple words, and hard questions |

## Cite the paper
Raj, A. (2026). *Shadows of Time: Which solar eclipse does the Hyderabad grant of Pulakeshin II mean, and how certain can we be?* Preprint, not peer reviewed. Zenodo. [doi:10.5281/zenodo.25646183](https://doi.org/10.5281/zenodo.25646183)

## Credits and licence
Eclipse predictions used for testing are by Fred Espenak and Jean Meeus (NASA's GSFC). Ephemerides: JPL. Coastlines: Natural Earth. The dates come from the work of J. F. Fleet and Franz Kielhorn.

Code: MIT, see [LICENSE](LICENSE). One check uses Swiss Ephemeris, which has its own licence (AGPL or commercial) and is installed separately. The paper: (c) 2026 Aditya Raj, [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/), as published on Zenodo.
