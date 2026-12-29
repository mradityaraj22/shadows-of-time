---
number: "002"
title: Shadows of Time
status: Published
question: Given an incomplete historical account of an eclipse, which real eclipse fits it best, and how certain can we be?
summary: A king gave away a village in the seventh century because of an eclipse of the Sun. Two real eclipses almost fit his record. I calculated all 504 from two centuries and worked out the odds. The best answer is 23 July 613, at 57%. That is a lead, not a proof.
code: https://github.com/mradityaraj22/shadows-of-time
paper: /papers/002-shadows-of-time.pdf
preprint: https://doi.org/10.5281/zenodo.25646183
---

## Why it matters

The record is a copper-plate grant of Pulakeshin II, an early medieval king of the Deccan. It gives a year, a month and a city, and says the gift was made because of an eclipse of the Sun. It does not say anyone saw it. The date bears on when his reign began, and scholars have disagreed about it since the 1880s.

## Method

I calculated every solar eclipse within a century of the stated year. For each one I asked two things: could it be seen from the king's city, and how often do records like this get the year or month wrong? The error rates come mostly from counts published in 1896. I also allowed the answer that no eclipse fits.

The picture at the top is a drawing, not a photo. It shows the Sun 98% covered, as I calculated it for the king's city on 23 July 613. The sky and its colours are artistic.

## Results

- **23 July 613: 57%.** Nearly total at the city, close to noon. The year is one too late.
- **2 August 612: 23%.** The year is right, but it was night in India.
- **No eclipse fits: 16%.**
- All the others together: 4%.

On the scale I fixed in advance, this is "leading but open".

## Limitations

The error rates rest on small, old counts, and modest changes can put 612 in front. I knew both dates before I started. The engine misses two of my limits for eclipses before the year 500, and one of the two outside programs I used as a check disagreed with it. The paper is a preprint and has not been peer reviewed.
