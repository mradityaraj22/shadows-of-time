# Dated Indian inscriptions worked out by Franz Kielhorn

`kielhorn.csv` holds dates copied by hand from Kielhorn's lists. `id` is the volume of the *Indian Antiquary* and his number, so `23:59` is
vol. XXIII, No. 59. The lists are in vol. XXIII (1894) pp. 113 to 134, vol. XXIV (1895) pp. 1 to 17 and vol. XXVI (1897) pp. 329 to 335.

- `year_read_as`: how Kielhorn had to read the stated Saka year to make the date work.
- `date`: his European date in the Julian calendar (`G` marks a Gregorian one). `none` means he found no eclipse on the stated day.
- `weekday` is filled only when the inscription states it correctly.
- Places are rough, good enough to ask whether an eclipse was above the horizon.
- The text was read from machine-made transcriptions of scans, checked by recalculating each weekday from the date.
