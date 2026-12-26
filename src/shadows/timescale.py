"""Calendars and delta-T models."""
from __future__ import annotations

import functools

import numpy as np
from skyfield.api import load

GREGORIAN_START = 2299160.5  # 1582 October 15
NDOT_DE441 = -25.936         # Moon's tidal acceleration in DE440/DE441, arcsec/cy^2 (value used by Swiss Ephemeris 2.10, from J. Giorgini of JPL; not printed in Park et al. 2021)


def jd_from_date(y, m, d, julian=None):
    """Julian Date at 0h. Julian calendar before 1582 October 15 unless told otherwise. Year 0 is 1 BCE."""
    if julian is None:
        julian = (y, m, d) < (1582, 10, 15)
    a = (14 - m) // 12
    yy, mm = y + 4800 - a, m + 12 * a - 3
    base = int(np.floor(d)) + (153 * mm + 2) // 5 + 365 * yy + yy // 4
    jdn = base - 32083 if julian else base - yy // 100 + yy // 400 - 32045
    return jdn - 0.5 + (d - np.floor(d))


def date_from_jd(jd):
    """(year, month, day with fraction). Julian calendar before 1582 October 15."""
    z = int(np.floor(jd + 0.5))
    f = jd + 0.5 - z
    if jd >= GREGORIAN_START:
        a = z + 32044
        b = (4 * a + 3) // 146097
        c = a - 146097 * b // 4
    else:
        b, c = 0, z + 32082
    d = (4 * c + 3) // 1461
    e = c - 1461 * d // 4
    m = (5 * e + 2) // 153
    return 100 * b + d - 4800 + m // 10, m + 3 - 12 * (m // 10), e - (153 * m + 2) // 5 + 1 + f


MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def fmt_date(jd):
    y, m, d = date_from_jd(jd)
    return f"{y} {MONTHS[m - 1]} {int(d):02d}"


def decimal_year(jd):
    return 2000.0 + (np.asarray(jd, float) - 2451544.5) / 365.25


def ndot_correction(year, ndot_from, ndot_to):
    """Change a delta-T found with one lunar acceleration into the value that fits another (Morrison & Ward 1975 form)."""
    return -0.91072 * (ndot_to - ndot_from) * ((np.asarray(year, float) - 1955.0) / 100.0) ** 2


def delta_t_espenak_meeus(year):
    """Espenak and Meeus (2006) polynomials, from Morrison and Stephenson (2004), for lunar acceleration -26."""
    y = np.atleast_1d(np.asarray(year, float))
    p = np.polynomial.polynomial.polyval
    pieces = [
        (-np.inf, -500, lambda y: -20 + 32 * ((y - 1820) / 100) ** 2),
        (-500, 500, lambda y: p(y / 100, [10583.6, -1014.41, 33.78311, -5.952053, -0.1798452, 0.022174192, 0.0090316521])),
        (500, 1600, lambda y: p((y - 1000) / 100, [1574.2, -556.01, 71.23472, 0.319781, -0.8503463, -0.005050998, 0.0083572073])),
        (1600, 1700, lambda y: p(y - 1600, [120, -0.9808, -0.01532, 1 / 7129])),
        (1700, 1800, lambda y: p(y - 1700, [8.83, 0.1603, -0.0059285, 0.00013336, -1 / 1174000])),
        (1800, 1860, lambda y: p(y - 1800, [13.72, -0.332447, 0.0068612, 0.0041116, -0.00037436, 0.0000121272, -0.0000001699, 0.000000000875])),
        (1860, 1900, lambda y: p(y - 1860, [7.62, 0.5737, -0.251754, 0.01680668, -0.0004473624, 1 / 233174])),
        (1900, 1920, lambda y: p(y - 1900, [-2.79, 1.494119, -0.0598939, 0.0061966, -0.000197])),
        (1920, 1941, lambda y: p(y - 1920, [21.20, 0.84493, -0.076100, 0.0020936])),
        (1941, 1961, lambda y: p(y - 1950, [29.07, 0.407, -1 / 233, 1 / 2547])),
        (1961, 1986, lambda y: p(y - 1975, [45.45, 1.067, -1 / 260, -1 / 718])),
        (1986, 2005, lambda y: p(y - 2000, [63.86, 0.3345, -0.060374, 0.0017275, 0.000651814, 0.00002373599])),
        (2005, 2050, lambda y: p(y - 2000, [62.92, 0.32217, 0.005589])),
        (2050, np.inf, lambda y: -20 + 32 * ((y - 1820) / 100) ** 2 - 0.5628 * np.maximum(2150 - y, 0)),
    ]
    out = np.empty_like(y)
    for lo, hi, f in pieces:
        m = (y >= lo) & (y < hi)
        out[m] = f(y[m])
    return out if np.ndim(year) else float(out[0])


@functools.lru_cache(maxsize=1)
def _ts():
    return load.timescale(builtin=True)


def delta_t_smh2016(year):
    """Stephenson, Morrison and Hohenkerk (2016, with the 2020 addendum), as shipped in Skyfield; lunar acceleration -25.82."""
    jd = 2451544.5 + (np.asarray(year, float) - 2000.0) * 365.25
    return np.asarray(_ts().tt_jd(jd).delta_t)[()]


def delta_t(year, model="smh2016"):
    """Delta-T in seconds, adjusted to go with the lunar acceleration of DE441."""
    year = np.asarray(year, float)
    old = year < 1955  # later values are measured directly and need no lunar correction
    if model == "smh2016":
        return delta_t_smh2016(year) + np.where(old, ndot_correction(year, -25.82, NDOT_DE441), 0.0)
    if model == "em2006":
        return delta_t_espenak_meeus(year) + np.where(old, ndot_correction(year, -26.0, NDOT_DE441), 0.0)
    raise ValueError(model)
