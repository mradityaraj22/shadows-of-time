# Defending this project

For me, Aditya, before anyone asks. Simple words first, then the maths, then the hard questions.

## The project in simple words
A king in south India gave away a village about 1,400 years ago. The order was cut into copper plates. It gives a year (534 of the Shaka era had passed), a month and
moon day (new moon of Bhadrapada), a city (Vatapi, now Badami) and a reason: an eclipse of the Sun.

Two real eclipses nearly fit.
- **2 August 612:** the year is right, but it was night in India.
- **23 July 613:** almost total at Badami, near noon, but the year is one too late.

So either the writer got the year wrong by one, or the record names an eclipse nobody there could see. J. F. Fleet put the choice in these words in 1891. I did not find the two
dates. What I did was put numbers on the choice: I calculated all 504 solar eclipses within a century, used old counts of how often such records make each mistake, and
worked out the odds.

**Answer:** 613 with 57%, 612 with 23%, no eclipse fits with 16%, everything else 4%. My scale, fixed before I ran it, calls this "leading but open".

## The main maths, step by step
**1. Find an eclipse.** The Moon's shadow is a line from the Sun through the Moon. Measure how far that line passes from the Earth's centre, in Earth radii. The smallest distance is
called gamma. If it is under about 1, the dark shadow hits the ground.

**2. How much of the Sun was covered.** With apparent radii `r_sun`, `r_moon` and separation `s`, the covered part of the diameter is `(r_sun + r_moon - s) / (2 r_sun)`.
At Badami in 613 that is 0.98.

**3. The Earth's clock (delta-T).** The Earth turns a little unevenly, so old eclipses land east or west of where a steady clock would put them. In 613 the correction is about 4,546
seconds, uncertain by about 117. One second moves the path by 1/240 of a degree, so 117 seconds is about half a degree. That is small here, so the clock does not decide this case.

**4. Bayes' rule.** For each eclipse multiply three numbers:
- the chance before reading: 86% of the probability is shared by eclipses visible at the place, 14% by all the others;
- the chance of writing this year if that eclipse was meant;
- the chance of writing this month if that eclipse was meant.

Then add one more answer, "none of them", and scale everything so it adds to 1.

**5. Why 613 beats 612.** 612 needs an unseen eclipse (14 records in 100). 613 needs a year one too low (5 in 100). That sounds like a win for 612. But there are about 440 unseen eclipses sharing the 14% and only about 65 visible ones sharing the 86%, so any one unseen eclipse starts about 41 times less likely. The year then favours 612 by about 17 to 1. 41 divided by 17 is about 2.5, and that is the final odds.

## The 15 hardest questions

**1. Did you discover the date?**
No. Both dates were printed before 1892. New, as far as I found, is ranking every eclipse with stated error rates, a "none" answer and tests of the confidence.

**2. Your answer dropped from 69% to 57%. Did you change the rules after seeing the result?**
Yes, once, and it is written down. A re-check found two counts used with the wrong definition and one record sorted wrongly. Fixing them hurt my leading answer. Both versions are in the repository.

**3. What is the biggest weakness?**
The error rates. "Unseen eclipse" rests on 3 records out of 24, and "year one too low" on a scholar's "about 20". Modest changes in both can put 612 in front.

**4. So can you say 613 is the date?**
No. I can say it leads. By my own numbers the answer is something else more than four times in ten.

**5. Is this not just your assumptions in, your assumptions out?**
Partly, and that is why they are listed. The value is seeing which ones matter. Delta-T and the exact place do not. Three others do.

**6. You knew the two candidates before you started. Is that not bias?**
Yes, it is a risk. I also had a rough estimate that favoured 613. I fixed the numbers from published counts and committed them before the run, but this was not a blind study.

**7. Why trust counts from 1896?**
I found no newer count of the same kind. Kielhorn checked 400 Shaka dates by hand. His dates are mostly later than 613 and come from many dynasties, so the counts are a stand-in.

**8. Your blind test uses fake records made by your own model. What does it prove?**
Only that the engine is honest if the model is right, and how much it tolerates when rates are wrong. It cannot prove that the model is right.

**9. And the real records?**
The answers there are Kielhorn's, and so are the counts. It shows agreement with him, not truth. Few of those records name an unseen eclipse, which is the hard case.

**10. Your engine failed some tests. Why should I trust it?**
It misses my time limit before 500 CE because long-term Moon theories disagree. From 500 to 2100 CE it passes every limit, and 613 is in that range. I kept the failures in the table.

**11. The first outside tool disagreed with you. Did you just pick another one?**
I added a second one and kept the first failure in the record. The first tool drifts away from NASA's values too, growing with the square of time, as an older Moon theory would. The second has its own eclipse code and agrees within a minute. It is not fully independent, because its theory was fitted to an older JPL file.

**12. Why allow months to end at the full moon? That is what makes both dates work.**
True. In the other system neither date is in Bhadrapada, and "none" wins. Both systems were in use in India, and the evidence for this dynasty is thin, so I gave each one half and showed what happens at 0, 10, 25 and 100 per cent.

**13. Could the eclipse have been calculated by a priest, not seen?**
Yes. The text never says anyone saw it. That is why unseen eclipses stay in the running.

**14. Could the plates be fake or miscopied?**
I found no doubt about them in the works I read, but I worked from printed editions, not from the plates, and I do not read the script. The "none fits" answer covers part of this risk.

**15. Why does it matter?**
The grant is dated in the king's third year. If the eclipse is 613, his installation falls about a year later than with 612. More generally, it shows how to say "how sure" instead of only "which one".

## Three things never to say
- "I proved it" or "I discovered it".
- Anything that suggests the University of Edinburgh supports this project.
- "Ancient Indians predicted this eclipse." The record does not show that.
