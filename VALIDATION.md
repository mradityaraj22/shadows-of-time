# Validation plan and limits

This file was committed **before** the engine was compared with anything. Results are written by code to
`results/validation.json` and summarised at the bottom. Limits are never loosened to get a pass. If a limit turns out to
be wrong, the failure stays in RESEARCH_LOG.md with the reason.

## What I compare with
| Source | What it gives | Its Moon and Sun | Its delta-T |
| --- | --- | --- | --- |
| Five Millennium Catalog of Solar Eclipses, NASA/TP-2009-214174 (Espenak & Meeus) | time, type, gamma, magnitude, place, duration | ELP-2000/82 and VSOP87, lunar acceleration -25.858"/cy² | Morrison & Stephenson 2004 fits, printed per eclipse |
| Five Millennium Catalog of Lunar Eclipses, NASA/TP-2009-214173 (Espenak & Meeus) | time, type, gamma, magnitudes, durations | same | same |
| NASA 2009 Eclipse Bulletin, NASA/TP-2008-214169, Table 9 | local times and magnitudes for Indian cities | JPL ephemeris | 65.9 s |
| This engine | all of the above | JPL DE441, lunar acceleration about -25.936"/cy² | selectable, see below |

## Differences expected before testing (not bugs)
1. **Time scale.** I compare Terrestrial (Dynamical) Time with Terrestrial Time. That tests the geometry only. Places on
   Earth are tested with NASA's own delta-T for each eclipse, so a different delta-T model cannot hide or fake an error.
2. **Moon's acceleration.** The two sources differ by 0.078"/cy². The Moon in DE441 is therefore behind NASA's by
   0.039 T² arcseconds (T in centuries from about 2000), and conjunction comes later by about 0.077 T² seconds:
   about 8 s in 1000 CE, 31 s in 1 CE and 123 s in 2000 BCE. Other long-term terms of the theories may add to this in
   ancient times.
3. **Calendar.** NASA uses the Julian calendar before 1582 October 15 and year 0 = 1 BCE. So does this engine's output.
4. **Moon's radius.** NASA uses two values, k = 0.272508 (penumbra) and k = 0.272281 (umbra).
5. **Solar magnitude.** For central eclipses the catalogue prints the Moon/Sun diameter ratio, not the covered fraction.
6. **Earth's shadow.** The lunar catalogue uses Danjon's enlargement (1.01 times the Moon's parallax).

Where NASA's documents leave a convention unclear, I settle it on a **tuning set** (every 10th eclipse in the catalogue)
and report limits only on the other nine tenths.

## Limits

### V0. First check: total solar eclipse of 2009 July 22
| Quantity | Limit |
| --- | --- |
| Type | total |
| Time of greatest eclipse (TT) | 3 s |
| Gamma | 0.0005 |
| Magnitude (diameter ratio) | 0.001 |
| Place of greatest eclipse | 0.2 degrees |
| Duration there | 3 s |
| Patna, start and end of totality (UT) | 5 s each |
| Every Indian city in Table 9: maximum time / magnitude | 10 s / 0.005 |

NASA's table gives city positions only to 1 arcminute (up to 1.9 km), which is why cities get wider limits.

### V1. All solar eclipses in the catalogue, -1999 to 2100
| Quantity | Modern (1600 to 2100) | Medieval (500 to 1599) | Ancient (-1999 to 499) |
| --- | --- | --- | --- |
| Time (TT), 95% of eclipses / worst | 5 s / 15 s | 30 s / 60 s | 180 s / 300 s |
| Gamma, 95% / worst | 0.0005 / 0.002 | 0.002 / 0.004 | 0.005 / 0.010 |
| Magnitude, 95% / worst | 0.002 / 0.005 | 0.003 / 0.008 | 0.006 / 0.015 |
| Central duration, 95% | 4 s | 6 s | 10 s |
| Place of greatest eclipse (central), 95% | 0.3 deg | 0.5 deg | 1.5 deg |

- Eclipses found: no catalogued eclipse with magnitude above 0.02 missed, and no extra one above 0.02.
- Type (P, A, T, H): at least 99% agree, and every disagreement must be borderline (within 0.005 in magnitude of the boundary).

### V2. All lunar eclipses in the catalogue, -1999 to 2100
| Quantity | Modern | Medieval | Ancient |
| --- | --- | --- | --- |
| Time (TT), 95% / worst | 5 s / 15 s | 30 s / 60 s | 180 s / 300 s |
| Umbral magnitude, 95% / worst | 0.003 / 0.006 | 0.005 / 0.010 | 0.010 / 0.020 |
| Partial phase length, 95% (lengths over 30 min) | 1 min | 1.5 min | 2 min |

- Eclipses found: none missed or extra with penumbral magnitude above 0.05.
- Type (N, P, T): at least 99% agree, and every disagreement within 0.01 of the boundary.

### V3. Indian calendar module
- Checked against published dates in Sewell and Dikshit, *The Indian Calendar* (1896), or in Kielhorn's worked examples: weekday,
  lunar day and month name for at least 20 published dates. Limit: 95% of weekdays and lunar days agree. Every miss is listed.

### V4. Independent tool
- The candidate eclipses used in the final ranking are recalculated with Astronomy Engine (not based on JPL files), with the same
  delta-T. Limits: greatest eclipse within 120 s, and local magnitude within 0.02.

## Results (added 2026-12-26, after the runs; the limits above are unchanged)
| Check | Result |
| --- | --- |
| V1, V2 for 500 to 2100 CE | **Pass**, every limit |
| V1, V2 before 500 CE | **Fail** on time: 95% within 309 s (solar) and 306 s (lunar), limit 180 s. Also the worst magnitude and the rule that type differences must be borderline. With JPL DE422 in place of DE441 the time limit passes (45 s), so most of the gap is between Moon theories |
| V3 | **Pass**: 60 published dates, weekday, lunar day and year all agree, month 95% |
| V4 with Astronomy Engine, as planned | **Fail**: up to 776 s and 0.09 in magnitude |
| V4 with Swiss Ephemeris (Moshier), added after that failure | **Pass**: within 57 s and 0.004 |
| B1 to B4, first run (seed 2) | **Pass** |
| B1 to B4 after the re-check, new cases and four more worlds (seed 3) | **Pass**. Calibration error 0.031 as assumed, 0.072 in the worst world (year errors doubled) |

Numbers: `results/validation.json`, `calendar.json`, `independent.json`, `blind_test.json`.
