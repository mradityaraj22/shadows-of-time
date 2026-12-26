"""Indian lunisolar calendar, after the (modern) Surya Siddhanta.

It gives the month and Saka year of a new or full moon in the way an almanac maker could have done, instead of using modern
positions. The constants are those of the Surya Siddhanta: revolutions in 4,320,000 years of 1,577,917,828 days.
"""
from __future__ import annotations

import numpy as np

EPOCH = 588465.5 - 75.769 / 360      # midnight at Ujjain, 17/18 February 3102 BCE, as a UT Julian Date
DAYS = 1577917828.0
YEAR = DAYS / 4320000.0
MONTHS = ("Chaitra Vaishakha Jyeshtha Ashadha Shravana Bhadrapada Ashvina Karttika Margashirsha Pausha Magha Phalguna").split()
WEEKDAYS = ("Mon Tue Wed Thu Fri Sat Sun").split()
SAKA = 3179                          # expired Kali year minus expired Saka year


def _mean(jd, revolutions, start=0.0):
    return (360.0 * ((np.asarray(jd, float) - EPOCH) * revolutions / DAYS) + start) % 360.0


def _equation(anomaly, epicycle):
    """Equation of the centre, with an epicycle that shrinks by a third of a degree at the quadrants."""
    s = np.sin(np.radians(anomaly))
    return np.degrees(np.arcsin((epicycle - np.abs(s) / 3.0) / 360.0 * s))


def sun(jd):
    """True sidereal longitude of the Sun in degrees."""
    m = _mean(jd, 4320000)
    return (m + _equation(77.2833 - m, 14.0)) % 360.0


def moon(jd):
    m = _mean(jd, 57753336)
    return (m + _equation(_mean(jd, 488203, 90.0) - m, 32.0)) % 360.0


def phase(jd):
    """Moon minus Sun, degrees."""
    return (moon(jd) - sun(jd)) % 360.0


def tithi(jd):
    """Running lunar day at a moment: 1 to 15 bright half, 16 to 30 dark half (30 is new moon)."""
    return np.floor(phase(jd) / 12.0).astype(int) + 1


def _mean_phase(jd):
    return (_mean(jd, 57753336) - _mean(jd, 4320000)) % 360.0


def conjunction(jd, target=0.0, mean=False):
    """The Surya Siddhanta time, nearest to `jd`, at which Moon minus Sun equals `target` degrees."""
    phase = _mean_phase if mean else globals()["phase"]
    t = np.asarray(jd, float).copy() + 0.0
    for _ in range(12):
        gap = (phase(t) - target + 180.0) % 360.0 - 180.0
        t = t - gap / 12.190749
    return t


def month(jd, half="dark", mean=False):
    """Month facts for the lunar month that holds the moment `jd`.

    `half="dark"`: jd is close to the new moon that ends the month (a solar eclipse).
    `half="bright"`: jd is close to a full moon (a lunar eclipse).
    `mean=True` uses mean Sun and Moon to place intercalary months, the older practice (Sewell and Dikshit 1896, Art. 47).
    Returns (amanta month 0-11, purnimanta month 0-11, intercalary?, expired Saka year).
    """
    if half == "dark":
        end = conjunction(jd, 0.0, mean)
        start = conjunction(end - 29.53, 0.0, mean)
    else:
        full = conjunction(jd, 180.0, mean)
        start, end = conjunction(full - 14.77, 0.0, mean), conjunction(full + 14.77, 0.0, mean)
    lon = (lambda t: _mean(t, 4320000)) if mean else sun
    a, b = np.floor(lon(start) / 30).astype(int), np.floor(lon(end) / 30).astype(int)
    intercalary = a == b
    amanta = (a + 1) % 12
    # Expired Kali years at the solar new year that belongs to this lunar year.
    solar_year = np.floor((start - EPOCH) / YEAR - lon(start) / 360.0 + 0.5).astype(int)
    kali = solar_year + (a == 11)
    purnimanta = (amanta + 1) % 12 if half == "dark" else amanta
    if half == "dark":
        # In an intercalary pair the dark half before the first month's bright half still carries the regular name.
        purnimanta = np.where(intercalary, amanta, purnimanta)
    return amanta, purnimanta, intercalary, kali - SAKA


def weekday(jd_midnight):
    """Weekday (0 = Monday) of the civil day that starts at this Julian Date."""
    return int(np.floor(jd_midnight + 0.5)) % 7
