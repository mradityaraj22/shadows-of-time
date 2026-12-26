"""Read NASA's Five Millennium catalogues. Eclipse predictions by Fred Espenak and Jean Meeus (NASA's GSFC)."""
from __future__ import annotations

import re

import numpy as np

from .ephem import ROOT
from .timescale import MONTHS, jd_from_date


def _jd(date, clock):
    y, mon, d = date.split()
    h, m, s = map(int, clock.split(":"))
    return jd_from_date(int(y), MONTHS.index(mon) + 1, int(d)) + (h * 3600 + m * 60 + s) / 86400


def _deg(text, negative):
    return float(text[:-1]) * (-1 if text[-1] in negative else 1)


def _minutes(text):
    m = re.fullmatch(r"(\d+)m(\d+)s", text)
    return int(m[1]) * 60 + int(m[2]) if m else np.nan


def solar():
    rows = []
    for line in (ROOT / "data/nasa/5MKSEcatalog.txt").read_text(encoding="latin-1").splitlines():
        if not re.match(r"\s*\d+\s+\d{3}\s+-?\d+ [A-Z][a-z]{2} \d\d", line):
            continue
        f = line.split()
        lat, lon = _deg(f[13], "S"), _deg(f[14], "W")
        rows.append((int(f[0]), _jd(" ".join(f[2:5]), f[5]), int(f[2]), float(f[6]), f[9], float(f[11]), float(f[12]),
                     lat, lon, _minutes(f[-1])))
    return np.array(rows, dtype=[("num", int), ("jd", float), ("year", int), ("dt", float), ("kind", "U3"), ("gamma", float),
                                 ("mag", float), ("lat", float), ("lon", float), ("dur", float)])


def lunar():
    rows = []
    for line in (ROOT / "data/nasa/5MKLEcatalog.txt").read_text(encoding="latin-1").splitlines():
        if not re.match(r"\d{5}\s+-?\d+ [A-Z][a-z]{2} \d\d", line):
            continue
        f = line.split()
        dur = [float(x) if x != "-" else np.nan for x in f[13:16]] if len(f) >= 16 else [np.nan] * 3
        rows.append((int(f[0]), _jd(" ".join(f[1:4]), f[4]), int(f[1]), float(f[5]), f[8], float(f[10]), float(f[11]),
                     float(f[12]), *dur))
    return np.array(rows, dtype=[("num", int), ("jd", float), ("year", int), ("dt", float), ("kind", "U3"), ("gamma", float),
                                 ("pen", float), ("umb", float), ("dpen", float), ("dpar", float), ("dtot", float)])
