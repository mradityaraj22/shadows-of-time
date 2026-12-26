"""Apparent geocentric Sun and Moon from JPL DE441, and the orientation of the Earth.

Vectors are in kilometres. Times are Julian Dates in Terrestrial Time (TT); the difference between TT and TDB
(under 2 milliseconds) is ignored.
"""
from __future__ import annotations

import functools
import pathlib

import numpy as np
from jplephem.spk import SPK
from skyfield.api import load

ROOT = pathlib.Path(__file__).resolve().parents[2]
PATH = ROOT / "cache" / "de441_excerpt.bsp"
C_KM_DAY = 299792.458 * 86400.0
EARTH_RADIUS = 6378.137            # km, WGS84 equatorial
FLATTENING = 1 / 298.257223563
SUN_RADIUS = 696000.0              # km, the conventional 959.63" at 1 au
ERA_RATE = 1.00273781191135448     # rotations of the Earth per UT1 day
J2000 = 2451545.0
EPHEMERIS_SPAN = (990572.5, 2488436.5)


@functools.lru_cache(maxsize=1)
def _segments():
    if not PATH.exists():
        raise FileNotFoundError("Run: uv run python scripts/fetch_ephemeris.py")
    pairs: dict = {}
    for seg in SPK.open(str(PATH)).segments:
        # DE441 is split in 1969, and the excerpt labels both halves with the full date range. Read the real range
        # from the polynomials themselves.
        init, length, coefficients = seg._data
        n = coefficients.shape[-1]
        seg.real_start, seg.real_end = J2000 + init / 86400.0, J2000 + (init + n * length) / 86400.0
        pairs.setdefault((seg.center, seg.target), []).append(seg)
    return pairs


def _pv(pair, jd, velocity=False):
    """Position (3, n) of one ephemeris segment, joining files split by date."""
    segs = _segments()[pair]
    out = np.empty((3, jd.size))
    vel = np.empty((3, jd.size)) if velocity else None
    todo = np.ones(jd.size, bool)
    for seg in segs:
        m = todo & (jd >= seg.real_start) & (jd <= seg.real_end)
        if m.any():
            p, v = seg.compute_and_differentiate(jd[m])
            out[:, m] = p[:3]
            if velocity:
                vel[:, m] = v[:3]
            todo &= ~m
    if todo.any():
        raise ValueError("date outside the ephemeris")
    return (out, vel) if velocity else out


def use(name):
    """Switch ephemeris: "de441" (default) or "de422" (cross-check, before 520 CE only)."""
    global PATH
    PATH = ROOT / "cache" / f"{name}_excerpt.bsp"
    _segments.cache_clear()


def _norm(v):
    return np.sqrt((v * v).sum(axis=0))


def sun_moon(jd_tt):
    """Apparent geocentric vectors (moon, sun), shape (3, ...), ICRF axes.

    Light-time and annual aberration are included. Light bending by the Sun is not: it is the same for the Moon's and
    the Sun's limb to well under the accuracy needed here.
    """
    jd_tt = np.asarray(jd_tt, float)
    jd = jd_tt.ravel()
    emb, vemb = _pv((0, 3), jd, True)
    e, ve = _pv((3, 399), jd, True)
    earth, vearth = emb + e, vemb + ve

    def apparent(position):
        r = position(jd) - earth
        for _ in range(2):
            r = position(jd - _norm(r) / C_KM_DAY) - earth
        d = _norm(r)
        u = r / d + vearth / C_KM_DAY
        return u / _norm(u) * d

    moon = apparent(lambda t: _pv((0, 3), t) + _pv((3, 301), t))
    sun = apparent(lambda t: _pv((0, 10), t))
    shape = (3,) + jd_tt.shape
    return moon.reshape(shape), sun.reshape(shape)


@functools.lru_cache(maxsize=1)
def _ts0():
    return load.timescale(delta_t=0.0)


def orientation(jd_tt):
    """(matrix ICRF -> true equator and equinox of date, Greenwich apparent sidereal angle in turns if UT1 = TT)."""
    t = _ts0().tt_jd(np.atleast_1d(np.asarray(jd_tt, float)))
    return t.M, np.asarray(t.gast) / 24.0


def sidereal_turns(gast0, dt_days, delta_t):
    """Sidereal angle at `dt_days` after the reference moment.

    A delta-T of d seconds just turns the Earth back by d seconds of rotation. This is why an error in delta-T acts
    exactly like a shift in longitude.
    """
    return gast0 + ERA_RATE * (np.asarray(dt_days) - np.asarray(delta_t) / 86400.0)
