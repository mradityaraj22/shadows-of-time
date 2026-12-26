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
