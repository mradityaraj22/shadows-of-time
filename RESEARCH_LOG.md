# Research log

Newest last. Failures stay here.

## 2026-12-26: engine
- **First match.** 2009 July 22: greatest eclipse 0.4 s from NASA's catalogue, totality at Patna starts within 0.3 s of NASA's bulletin.
- **Bug fixed: ephemeris dates.** DE441 is stored in two halves that meet in 1969. The excerpt tool labels both with the full range, so the
  code picked the wrong half. It now reads the real range from the data.
- **Convention found: non-central eclipses.** For an umbra that only grazes the Earth, NASA prints the partial-eclipse magnitude, not the
  diameter ratio. I had assumed the ratio. Found in 1900 to 2100, before the full run, on a mix of tuning and test eclipses (2 cases).
- **FAILED: ancient time limits with DE441.** The 95% time difference before 500 CE is 309 s (limit 180 s), about 320 s in 2000 BCE. The error is a
  smooth curve with only 7.5 s of scatter, and has the same shape for solar and lunar eclipses, so it is in the Moon's long-term motion.
  I had allowed only for tidal acceleration (123 s) and guessed the rest would be small. It is not: JPL's own DE441 and DE422 differ by 291 s in
  2000 BCE, 109 s in 1000 BCE, 23 s in 1 CE and 5 s in 600 CE. The limit was not changed. The failure stands in `results/validation.json`.
- **Cross-check added after that failure.** The same code with DE422 instead of DE441 meets the original ancient limits for time, gamma, magnitude, place and duration.
  So the method is right and the ancient difference comes from the ephemeris. This check was designed after seeing the failure.
- **FAILED: ancient type check.** Agreement is above 99.9%, but one or more disagreements are outside the margin rule. They are all grazing eclipses
  (|gamma| about 1.0) where the shadow edge just touches or misses the Earth. My rule measured closeness by magnitude, which is
  the wrong measure for those. Rule not changed; still reported as failed.
- **What this means.** Everything from 500 to 2100 CE passes every limit. Work on records before 500 CE would need extra care, so I treat that as outside the tested range.

## 2026-12-26: blind test, before the ranking
- Tuning run (seed 1, 60 cases) found no bug that needed a change, and nothing was changed because of it.
- Real test (seed 2): 3,600 simulated records in 6 worlds. All limits B1 to B4 passed. As assumed: right 83.0% against 47.8% for the baseline, calibration error 0.031.
  Worst world (invisible eclipses three times as common as assumed): right 69.8%, a little overconfident (mean confidence 75.3%), calibration error 0.068.
- 39 real records: right 37 times, baseline 25. The two misses are Indian Antiquary XXIII Nos. 39 and 72. These records come from the same scholar whose counts set
  the assumptions, and his identifications are the "truth", so this is agreement with Kielhorn, not proof.

## 2026-12-26: the ranking, run once after the freeze
- 23 July 613: 69%. 2 August 612: 13%. None of them: 15%. All others together: 3%. By the labels fixed in advance this is "leading but open", not "likely".
- 613 leads in 21 of 24 sensitivity changes and in 88% of 2,000 joint random changes. It loses when visibility is ignored (612 leads), when one-year-short writing is not
  treated as a known kind of mistake (612 and "none" tie), and when months may end only at new moon ("none" leads).
- **Bug fixed after the run, no effect on the ranking:** the Sun's altitude printed for the night-time eclipse was taken at the wrong moment. The ranking was rerun and is identical.

## 2026-12-26: independent tool
- **FAILED: V4 with Astronomy Engine**, the tool named in VALIDATION.md. Greatest eclipse differs by about 700 s (limit 120 s) and local magnitude by up to 0.09 (limit 0.02).
  The difference is a few seconds in 1900 and grows with the square of time, like a Moon with 4 arcsec per century squared less tidal slowing. That is what an older lunar
  theory would give; I have not found its value stated in the tool's documents, so this is my inference. The limit was not changed.
- **Added after that failure: Swiss Ephemeris, Moshier mode.** Own eclipse code and an analytic theory. Same limits: passed for all 8 leading eclipses, time within 58 s, magnitude within 0.004.
  Its theory was fitted to an older JPL ephemeris (DE404), so it is independent code but not a fully independent observation of the Moon.
- Both tools agree on the fact that matters: at Badami the 613 eclipse covered about 0.98 of the Sun's diameter near noon, and the 612 eclipse happened at night.

## 2026-12-26: re-check from scratch, and a weaker answer
The code and sources were checked again on a copy without the results, log or conclusions, with the aim of breaking them. The check got the same ranking from the code and confirmed the astronomy and calendar for 612 and 613. Real problems found:
- **"About 20" had the wrong denominator.** It is counted in the list of 384 good dates, not in the 268 with details. Fixed. I then read the list itself: only four such dates are before Saka 1000, three marked "?" by Kielhorn.
- **"Visible" had two meanings.** Kielhorn's is "in India", mine is "0.1 of the diameter at the place". Fixed.
- **One record was counted as "no eclipse" and also given an eclipse.** Fixed.
- **A test record leaked its answer** (month worked out by the scholar). Removed.
- **Year and month could use different kinds of extra month in one record.** Fixed, no effect on 612 and 613.
- **The joint random test used ranges that were too narrow.** Widened: 613 now leads in 70% of draws, not 88%.
- **Untested assumption: which unseen eclipses count.** If only large ones do, the odds shrink to about 1.4 to 1. Now in the sensitivity table.
- Noted and disclosed, not changed: the month of 613 is only about four hours from a boundary; the blind tests are partly circular; the real test records hardly cover unseen eclipses.

Effect: 613 went from 69% to 57%, 612 from 13% to 23%, none from 15% to 16%. The label "leading but open" did not change. The corrected numbers are the result.

## 2026-12-26: rebuild from a clean copy
Cloned the public repository into an empty folder and ran `uv sync` and `scripts/reproduce.py`. It downloaded the ephemeris excerpts, ran every step and built the paper in about 21 minutes on a busy laptop. Every number matched the committed results.
