"""Lunar eclipses: search, type, magnitudes, phase lengths and local visibility."""
from __future__ import annotations

import numpy as np

from .ephem import EARTH_RADIUS, SUN_RADIUS, orientation, sidereal_turns, sun_moon
from .solar import _dot, _norm, _rotate, lunation_range, mean_new_moon, observer, refine_minimum

K_MOON = 0.272508
DANJON = 1.01


def shadow_geometry(jd):
    """(separation of Moon and shadow centre, umbra radius, penumbra radius, Moon radius) in radians, plus vectors."""
    moon, sun = sun_moon(jd)
    dm, ds = _norm(moon), _norm(sun)
    a = -sun / ds
    sep = 2 * np.arcsin(_norm(moon / dm - a) / 2)
    pm, ps = np.arcsin(EARTH_RADIUS / dm), np.arcsin(EARTH_RADIUS / ds)
    ss, sm = np.arcsin(SUN_RADIUS / ds), np.arcsin(K_MOON * EARTH_RADIUS / dm)
    return sep, DANJON * pm - ss + ps, DANJON * pm + ss + ps, sm, moon, a


def search(jd0, jd1, sep_max_deg=1.75):
    k = lunation_range(jd0, jd1, 0.5)
    grid = np.arange(-20, 21) / 24.0
    out = []
    for chunk in np.array_split(k, max(1, len(k) // 4000)):
        t = mean_new_moon(chunk)[:, None] + grid
        d = shadow_geometry(t)[0]
        i = d.argmin(axis=1)
        out.append(t[np.arange(len(chunk)), i][d[np.arange(len(chunk)), i] < np.radians(2.2)])
    t = np.concatenate(out)
    t = refine_minimum(lambda x: shadow_geometry(x)[0] ** 2, t, 0.5 / 24)
    sep, _, rp, sm, _, _ = shadow_geometry(t)
    return t[(sep < rp + sm) & (t >= jd0) & (t < jd1)]


def elements(tge):
    tge = np.atleast_1d(np.asarray(tge, float))
    sep, ru, rp, sm, moon, a = shadow_geometry(tge)
    M, gast0 = orientation(tge)
    moon, a = _rotate(M, moon), _rotate(M, a)
    perp = moon - _dot(moon, a) * a
    gamma = np.copysign(_norm(perp) / EARTH_RADIUS, perp[2])
    um, pen = (ru + sm - sep) / (2 * sm), (rp + sm - sep) / (2 * sm)
    kind = np.where(um >= 1, "T", np.where(um > 0, "P", "N"))
    ra, dec = np.arctan2(moon[1], moon[0]), np.degrees(np.arcsin(moon[2] / _norm(moon)))
    return dict(tge=tge, gamma=gamma, umbral=um, penumbral=pen, kind=kind, gast0=gast0, zenith_lat=dec,
                zenith_lon0=(np.degrees(ra) - 360 * gast0 + 180) % 360 - 180)


def phase_minutes(tge):
    """(penumbral, partial, total) lengths in minutes for each eclipse; nan when that phase does not happen."""
    t = np.linspace(-3.6, 3.6, 145) / 24
    sep, ru, rp, sm, _, _ = shadow_geometry(np.asarray(tge)[:, None] + t)
    out = []
    for f in (rp + sm - sep, ru + sm - sep, ru - sm - sep):
        rows = []
        for y in f:
            s = np.flatnonzero(y > 0)
            # A short phase can fall between samples, so refine with a parabola through the peak.
            i = np.clip(y.argmax(), 2, len(t) - 3)
            c = np.polyfit(t[i - 2:i + 3], y[i - 2:i + 3], 2)
            if len(s) < 4:
                disc = c[1] ** 2 - 4 * c[0] * c[2]
                rows.append(np.sqrt(disc) / abs(c[0]) * 1440 if disc > 0 else np.nan)
                continue
            a, b = s[0], s[-1]
            lo = t[a - 1] - y[a - 1] * (t[a] - t[a - 1]) / (y[a] - y[a - 1])
            hi = t[b] - y[b] * (t[b + 1] - t[b]) / (y[b + 1] - y[b])
            rows.append((hi - lo) * 1440)
        out.append(rows)
    return np.array(out)


class Local:
    """One lunar eclipse prepared for local visibility at any place and delta-T."""

    def __init__(self, tge, half_hours=3.5, step_min=2.0):
        self.tge = float(tge)
        n = int(round(2 * half_hours * 60 / step_min)) + 1
        self.t = np.linspace(-half_hours / 24, half_hours / 24, n)
        sep, ru, rp, sm, moon, _ = shadow_geometry(self.tge + self.t)
        self.umbral, self.penumbral = (ru + sm - sep) / (2 * sm), (rp + sm - sep) / (2 * sm)
        M, g = orientation([self.tge])
        self.gast0 = g[0]
        self.moon = M[:, :, 0] @ moon

    def circumstances(self, lat, lon, delta_t, min_alt=-0.3):
        lat, lon, delta_t = np.broadcast_arrays(*map(lambda x: np.asarray(x, float), (lat, lon, delta_t)))
        turns = sidereal_turns(self.gast0, self.t, delta_t[..., None])
        pos, up = observer(lat[..., None], lon[..., None], turns)
        m = self.moon.reshape((3,) + (1,) * lat.ndim + (len(self.t),)) - pos
        alt = np.degrees(np.arcsin(_dot(m, up) / _norm(m)))
        vis = np.where(alt > min_alt, np.clip(self.umbral, 0, None), 0.0)
        i = vis.argmax(axis=-1)
        return dict(magnitude=np.broadcast_to(max(self.umbral.max(), 0), lat.shape), visible=vis.max(axis=-1),
                    t_visible=self.t[i], altitude=np.take_along_axis(alt, i[..., None], -1)[..., 0])
