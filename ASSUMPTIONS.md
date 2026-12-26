# Assumptions, fixed before the final ranking

Committed before the engine was run on the Hyderabad record. Later changes go in the table at the end, with the reason.

**What I already knew.** The two leading eclipses, 2 August 612 and 23 July 613, are in the published literature, so this is not a blind
choice. While choosing the model I also made a rough hand estimate with Kielhorn's counts, which put 613 ahead and left a real share for "612" and for "no
eclipse fits". I did not adjust any number after that. To limit my freedom, the numbers below come from published counts wherever such counts exist.

## The question as probability
Candidates: every solar eclipse on Earth within 100 years either side of the stated year, plus one more answer, **none of them**.

    P(eclipse | record)  is proportional to  P(eclipse is named as an occasion) x P(stated year | eclipse) x P(stated month | eclipse)

### A1. Seen or only calculated
Some records name eclipses that nobody in India could see. Kielhorn (*Ind. Ant.* XXV, 1896, pp. 291-292) checked 34 Saka dates that mention solar eclipses.
Leaving out spurious records **and this record itself**, 22 name an eclipse visible in India (two of these if the year is read as expired) and 2 name one that was not. With a Beta(0.5, 0.5) prior
the chance that a record names an invisible eclipse is 2.5/25 = **0.10**.
For lunar eclipses (used only in tests) he found all 24 genuine, correct ones visible: 0.5/25 = 0.02.
- Within "visible" and within "not visible" every eclipse is equally likely beforehand.
- "Visible" means at least 0.1 of the Sun's diameter covered at the place, with the Sun up.

### A2. Year
Stated: N years elapsed. True elapsed year of the eclipse: Y.
| Case | Chance | Source |
| --- | --- | --- |
| Y = N + 1 (writer one short) | 20/268 = 0.075 | Kielhorn, XXV pp. 267-268: "about 20" of 400 dates; 268 dates are not spurious and have details to check |
| some other wrong year within 100 | 0.05, spread evenly | my assumption |
| Y = N - 1 (really a current year) | 1/41 of the rest = 0.021 | Kielhorn p. 267: 40 elapsed to 1 current before Saka 1000 |
| Y = N | the rest = 0.854 | |

For test records after Saka 1000 the current-year share is Kielhorn's for that period: 30/71, 5/31, 2/36.

### A3. Month
- Months may end at new moon or at full moon: 0.5 each. For this dynasty the evidence is thin, and part of it is this very record, so I do not use that evidence.
- Extra months placed by true or by mean motions: 0.5 each (Sewell and Dikshit 1896, Art. 47: mean motions were in use until about Sripati's time, 11th century).
- Wrong month written: 0.05, spread over the other 11.

### A4. None of them
Kielhorn found 5 of 29 genuine solar records and 7 of 31 genuine lunar ones naming an eclipse that did not happen on the stated day (this record left out). Chance beforehand: 12/60 = **0.20**.
If none fits, the stated year and month are treated as random: 1/201 and 1/12.

### A5. Delta-T
Stephenson, Morrison and Hohenkerk (2016) values adjusted to DE441, with the standard errors printed by NASA from Morrison and Stephenson (2004), about 118 s around 612.
That is wider than the newer paper's own error, on purpose.

### A6. Place
80%: at Badami (15.92 N, 75.68 E), within about 30 km. 20%: somewhere in the kingdom, spread 3 degrees.

### A7. Left out on purpose
The "third year" of the reign is not used. The date of the king's accession is usually worked out from this same record, so using it would be circular.
The answer instead gives an accession date as a result.

## What would count as a strong answer
- Above 0.95: strong. 0.80 to 0.95: likely. 0.50 to 0.80: leading but open. Below 0.50: not identified.

## Blind tests, limits written before running
Cases are made by drawing a real past eclipse, writing a record with random mistakes, and hiding the answer.
Tuning cases (seed 1) are for finding bugs. Test cases (seed 2) are run once the code is frozen. 600 test cases per setting.
- **B1.** World behaves as assumed: expected calibration error at most 0.05, and the 90% answer set holds the truth in at least 87% of cases.
- **B2.** The engine's top answer is right more often than the baseline (take the stated year as written, choose the largest eclipse visible there).
- **B3.** Wrong-world tests (invisible eclipses 0.03 or 0.30, year errors doubled, month errors doubled, delta-T off by 2 standard errors): calibration error at most 0.10 in each.
- **B4.** Real records: 33 dated inscriptions with a known eclipse from Kielhorn and 6 where he found none, hiding weekday, year name and answer. The engine must do at least as well as the
  baseline in top answers and in log score. Note: A1, A2 and A4 use counts from the same scholar's lists, so this test is not fully independent.

## Changes after this point
| Date | Change | Why | Effect on the answer |
| --- | --- | --- | --- |
| 2026-12-26 | A5 text said 137 s; the printed table gives 118 s | my arithmetic slip, found while writing the code, before any run | none, the rule is unchanged |
