---
number: "001"
title: Shadows of Time
status: Published
question: Given an incomplete historical account of an eclipse, which real eclipse fits it best, and how certain can we be?
summary: A king gave away a village in the seventh century because of an eclipse of the Sun. Two real eclipses almost fit his record. I calculated all 504 from two centuries and worked out the odds. The best answer is 23 July 613, at 57%. That is a lead, not a proof.
code: https://github.com/mradityaraj22/shadows-of-time
paper: /papers/001-shadows-of-time.pdf
timeline:
  - date: 2026-12-26
    text: Matched the eclipse engine against NASA's catalogues. It misses two limits before the year 500.
  - date: 2026-12-26
    text: Chose the record, then fixed the assumptions before ranking anything.
  - date: 2026-12-26
    text: First result, 69% for 613. A critical review found faults in my counts. Fixing them brought it down to 57%.
---

## Why it matters

The record is a copper-plate grant of Pulakeshin II, an early medieval king of the Deccan. It gives a year, a month and a city, and says the gift was made because of an eclipse of the Sun. It does not say anyone saw it. The date bears on when his reign began, and scholars have disagreed about it since the 1880s.

## Method

I calculated every solar eclipse within a century of the stated year. For each one I asked two things: could it be seen from the king's city, and how often do records like this get the year or month wrong? The error rates come mostly from counts published in 1896. I also allowed the answer that no eclipse fits.

## Results

- **23 July 613: 57%.** Nearly total at the city, close to noon. The year is one too late.
- **2 August 612: 23%.** The year is right, but it was night in India.
- **No eclipse fits: 16%.**
- All the others together: 4%.

On the scale I fixed in advance, this is "leading but open".

## Limitations

The error rates rest on small, old counts, and modest changes can put 612 in front. I knew both dates before I started. The engine misses two of my limits for eclipses before the year 500, and one of the two outside programs I used as a check disagreed with it. The paper is a preprint and has not been peer reviewed.
