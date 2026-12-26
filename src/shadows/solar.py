"""Solar eclipses: search, type, magnitude, greatest eclipse and local circumstances."""
from __future__ import annotations

import numpy as np

from .ephem import (EARTH_RADIUS, EPHEMERIS_SPAN, ERA_RATE, FLATTENING, SUN_RADIUS, orientation, sidereal_turns, sun_moon)

K_PENUMBRA = 0.272508
K_UMBRA = 0.272281
SYNODIC = 29.530588861


def _dot(a, b):
    return (a * b).sum(axis=0)


def _norm(v):
    return np.sqrt(_dot(v, v))


def mean_new_moon(k):
    """Rough TT of new moon number k (k = 0 is 2000 January 6), good to about 15 hours. Mean terms from Meeus."""
    T = np.asarray(k) / 1236.85
    return 2451550.09766 + SYNODIC * k + 0.00015437 * T**2 - 0.00000015 * T**3


def lunation_range(jd0, jd1, phase=0.0):
    k0 = int(np.floor((jd0 - 2451550.1) / SYNODIC)) - 2
    k1 = int(np.ceil((jd1 - 2451550.1) / SYNODIC)) + 2
    k = np.arange(k0, k1 + 1) + phase
    t = mean_new_moon(k)
    return k[(t > EPHEMERIS_SPAN[0] + 2) & (t < EPHEMERIS_SPAN[1] - 2)]


def axis_geometry(jd):
    """Shadow axis geometry: (axis unit vector towards Sun, Moon vector, distance of axis from Earth's centre in km)."""
    moon, sun = sun_moon(jd)
    g = sun - moon
    e = g / _norm(g)
    perp = moon - _dot(moon, e) * e
    return e, moon, _norm(g), _norm(perp)


def refine_minimum(f, t0, step, rounds=3, shrink=20.0):
    """Minimise a smooth function of time for many events at once, by parabolas through 5 points."""
    t = np.asarray(t0, float).copy()
    u = np.array([-2.0, -1.0, 0.0, 1.0, 2.0])
    for _ in range(rounds):
        y = f(t[:, None] + u * step)
        # least-squares parabola on -2..2
        c2 = (y @ np.array([2.0, -1, -2, -1, 2])) / 14.0
        c1 = (y @ u) / 10.0
        t = t + np.clip(-c1 / (2 * c2), -2, 2) * step
        step /= shrink
    return t


def search(jd0, jd1, gamma_max=1.6):
    """TT of closest approach of the Moon's shadow axis to the Earth's centre, for every new moon that could eclipse."""
    k = lunation_range(jd0, jd1)
    grid = np.arange(-20, 21) / 24.0
    out = []
    for chunk in np.array_split(k, max(1, len(k) // 4000)):
        t = mean_new_moon(chunk)[:, None] + grid
        d = axis_geometry(t)[3]
        i = d.argmin(axis=1)
        keep = d[np.arange(len(chunk)), i] < 2.2 * EARTH_RADIUS
        out.append(t[np.arange(len(chunk)), i][keep])
    t = np.concatenate(out)
    t = refine_minimum(lambda x: axis_geometry(x)[3] ** 2, t, 0.5 / 24)
    m = (axis_geometry(t)[3] < gamma_max * EARTH_RADIUS) & (t >= jd0) & (t < jd1)
    return t[m]


def _cones(e, moon, g, point=None):
    """Penumbra and umbra radii (km) at `point` (default: the plane through the Earth's centre). Umbra < 0 means total."""
    z = _dot(moon, e) if point is None else _dot(moon - point, e)
    k1, k2 = K_PENUMBRA * EARTH_RADIUS, K_UMBRA * EARTH_RADIUS
    s1, s2 = (SUN_RADIUS + k1) / g, (SUN_RADIUS - k2) / g
    l1 = z * s1 / np.sqrt(1 - s1**2) + k1 / np.sqrt(1 - s1**2)
    l2 = z * s2 / np.sqrt(1 - s2**2) - k2 / np.sqrt(1 - s2**2)
    return l1, l2


def _rotate(M, v):
    return np.einsum("ij...,j...->i...", M, v)


def elements(tge, moon=None):
    """Everything about each eclipse that does not depend on delta-T. `tge` is TT of greatest eclipse, shape (n,)."""
    tge = np.atleast_1d(np.asarray(tge, float))
    e, moon, g, dist = axis_geometry(tge)
    M, gast0 = orientation(tge)
    e, moon = _rotate(M, e), _rotate(M, moon)
    perp = moon - _dot(moon, e) * e
    gamma = np.copysign(dist / EARTH_RADIUS, perp[2])
    # Squash z so that the ellipsoid becomes a sphere of radius 1, then intersect the axis with it.
    q = np.array([1, 1, 1 / (1 - FLATTENING)])[:, None] / EARTH_RADIUS
    a, b = moon * q, e * q
    A, B, C = _dot(b, b), _dot(a, b), _dot(a, a) - 1
    disc = B * B - A * C
    central = disc > 0
    s = (-B + np.sqrt(np.where(central, disc, 0))) / A     # the hit on the Sun side; closest point if there is none
    p = a + s * b
    p = p / np.where(central, 1.0, _norm(p))               # non-central: point of the surface nearest the axis
    point = p / q
    if (~central).any():
        point[:, ~central] = _nearest_limb(e[:, ~central], perp[:, ~central])
    d_axis = point - moon
    off = _norm(d_axis - _dot(d_axis, e) * e)              # distance of the point from the axis
    l1, l2 = _cones(e, moon, g, point)
    ratio = (l1 - l2) / (l1 + l2)
    magnitude = np.where(central, ratio, (l1 - off) / (l1 + l2))
    umbral = central | (off < np.abs(l2))
    kind = np.where(umbral, np.where(l2 < 0, "T", "A"), "P").astype("<U1")
    # Hybrid: total where greatest, annular at a sunrise or sunset end of the path (or the other way round).
    for i in np.flatnonzero(central):
        if abs(l2[i]) > 60:            # km; the umbra changes by less than this along any path
            continue
        ends = path_ends(tge[i])
        le = _cones(*[x for x in axis_geometry(ends)[:3]])[1]
        if (np.sign(le) != np.sign(l2[i])).any():
            kind[i] = "H"
    lat, lon0 = geodetic(point, gast0)
    return dict(tge=tge, gamma=gamma, magnitude=magnitude, kind=kind, central=central, lat=lat, lon0=lon0, l2=l2,
                gast0=gast0, M=M, point=point)


def _nearest_limb(e, perp):
    """Point on the ellipsoid's outline (seen along e) that is nearest to the axis."""
    n = e.shape[1]
    i = np.array([-e[1], e[0], np.zeros(n)])
    i /= _norm(i)
    j = np.cross(e, i, axis=0)
    x, y = _dot(perp, i), _dot(perp, j)
    th = np.linspace(0, 2 * np.pi, 721)[:, None]
    b2 = (1 - FLATTENING) ** 2
    cosd2 = 1 - e[2] ** 2
    ax, by = 1.0, np.sqrt(cosd2 * b2 + e[2] ** 2)          # outline is an ellipse with half-axes 1 and by
    cx, cy = x / EARTH_RADIUS, y / EARTH_RADIUS
    centre = np.arctan2(cy, cx)
    span = 1.0
    best = np.zeros(n)
    for _ in range(4):
        w = centre + best + (th / (2 * np.pi) - 0.5) * span
        d = (ax * np.cos(w) - cx) ** 2 + (by * np.sin(w) - cy) ** 2
        best = (w - centre)[d.argmin(axis=0), np.arange(n)]
        span /= 100
    u, v = ax * np.cos(centre + best) * EARTH_RADIUS, by * np.sin(centre + best) * EARTH_RADIUS
    base = u * i + v * j
    # Slide along e onto the ellipsoid.
    q = np.array([1, 1, 1 / (1 - FLATTENING)])[:, None]
    A, B = _dot(e * q, e * q), _dot(base * q, e * q)
    return base - (B / A) * e


def path_ends(tge, half=2.6 / 24, n=313):
    """The two TT when the axis first and last touches the Earth (central eclipses)."""
    t = tge + np.linspace(-half, half, n)
    disc = _axis_disc(t)
    idx = np.flatnonzero(np.diff(np.sign(disc)))
    ends = [t[i] - disc[i] * (t[i + 1] - t[i]) / (disc[i + 1] - disc[i]) for i in idx]
    return np.array(ends) if ends else np.array([tge])


def _axis_disc(t):
    e, moon, _, _ = axis_geometry(t)
    M, _ = orientation([t.mean()])
    R = M[:, :, 0]
    e, moon = R @ e, R @ moon
    q = np.array([1, 1, 1 / (1 - FLATTENING)])[:, None] / EARTH_RADIUS
    a, b = moon * q, e * q
    return _dot(a, b) ** 2 - _dot(b, b) * (_dot(a, a) - 1)


def geodetic(point, gast_turns):
    """Geodetic latitude and east longitude (degrees) of a surface point in the true equator frame."""
    lon = np.degrees(np.arctan2(point[1], point[0])) - 360.0 * gast_turns
    lat = np.degrees(np.arctan2(point[2] / (1 - FLATTENING) ** 2, np.hypot(point[0], point[1])))
    return lat, (lon + 180) % 360 - 180


def longitude(lon0, delta_t):
    """Longitude for a real delta-T, from the longitude computed as if UT = TT."""
    return (np.asarray(lon0) + 360 * ERA_RATE * np.asarray(delta_t) / 86400 + 180) % 360 - 180


def observer(lat, lon, turns, height=0.0):
    """Observer vectors (km) in the true equator frame, plus the unit vector to the zenith. Broadcasts."""
    phi = np.radians(lat)
    th = np.radians(lon) + 2 * np.pi * turns
    phi, th = np.broadcast_arrays(phi, th)
    e2 = FLATTENING * (2 - FLATTENING)
    N = EARTH_RADIUS / np.sqrt(1 - e2 * np.sin(phi) ** 2)
    h = height / 1000.0
    up = np.array([np.cos(phi) * np.cos(th), np.cos(phi) * np.sin(th), np.sin(phi)])
    pos = up * np.array([N + h, N + h, N * (1 - e2) + h])
    return pos, up


class Local:
    """One eclipse prepared for fast local calculations at any place and any delta-T."""

    def __init__(self, tge, half_hours=3.5, step_min=1.0):
        self.tge = float(tge)
        n = int(round(2 * half_hours * 60 / step_min)) + 1
        self.t = np.linspace(-half_hours / 24, half_hours / 24, n)
        moon, sun = sun_moon(self.tge + self.t)
        M, g = orientation([self.tge])
        self.M, self.gast0 = M[:, :, 0], g[0]
        self.moon, self.sun = self.M @ moon, self.M @ sun

    def series(self, lat, lon, delta_t, height=0.0):
        """Separation, solar and lunar radii (rad) and Sun's true altitude (deg), shape (..., time)."""
        lat, lon, delta_t = np.broadcast_arrays(*map(lambda x: np.asarray(x, float), (lat, lon, delta_t)))
        turns = sidereal_turns(self.gast0, self.t, delta_t[..., None])
        pos, up = observer(lat[..., None], lon[..., None], turns, height)
        shape = (3,) + (1,) * lat.ndim + (len(self.t),)
        m, s = self.moon.reshape(shape) - pos, self.sun.reshape(shape) - pos
        dm, ds = _norm(m), _norm(s)
        mu, su = m / dm, s / ds
        sep = 2 * np.arcsin(np.clip(_norm(mu - su) / 2, 0, 1))
        alt = np.degrees(np.arcsin(np.clip(_dot(su, up), -1, 1)))
        return sep, np.arcsin(SUN_RADIUS / ds), np.arcsin(K_PENUMBRA * EARTH_RADIUS / dm), alt, \
            np.arcsin(K_UMBRA * EARTH_RADIUS / dm)

    def circumstances(self, lat, lon, delta_t, height=0.0, min_alt=-0.833):
        """Largest magnitude, the largest with the Sun up, and times (days from tge).

        magnitude: covered fraction of the Sun's diameter (never above 1 here; `total` flags totality).
        """
        sep, rs, rm, alt, rmu = self.series(lat, lon, delta_t, height)
        mag = np.clip((rs + rm - sep) / (2 * rs), 0, None)
        central = sep < np.abs(rmu - rs)
        mag = np.where(central, np.where(rmu > rs, 1.0, rm / rs), np.minimum(mag, 1.0))
        up = alt > min_alt
        best = _peak(sep, self.t)
        vis = np.where(up, mag, 0.0)
        iv = vis.argmax(axis=-1)
        take = lambda a: np.take_along_axis(a, iv[..., None], -1)[..., 0]
        return dict(magnitude=mag.max(axis=-1), visible=vis.max(axis=-1), t_max=best, t_visible=self.t[iv],
                    altitude=take(alt), total=(central & (rmu > rs) & up).any(axis=-1),
                    annular=(central & (rmu < rs) & up).any(axis=-1))

    def contacts(self, lat, lon, delta_t, height=0.0):
        """Times (days from tge) of contacts 1 to 4 and the maximum for a single place. nan when there is none."""
        sep, rs, rm, alt, rmu = self.series(lat, lon, delta_t, height)
        c1 = _crossings(rs + rm - sep, self.t)
        c2 = _crossings(np.abs(rmu - rs) - sep, self.t)
        out = [c1[0], c2[0], _peak(sep, self.t), c2[1], c1[1]]
        i = np.interp(out[2], self.t, np.arange(len(self.t)))
        at = lambda a: np.interp(i, np.arange(len(self.t)), a)
        return dict(times=out, altitude=at(alt), ratio=at(rm) / at(rs))


def _peak(sep, t):
    """Moment of least separation, by a parabola through the three samples around the minimum of sep squared."""
    y = sep**2
    i = np.clip(y.argmin(axis=-1), 1, len(t) - 2)
    g = lambda k: np.take_along_axis(y, (i + k)[..., None], -1)[..., 0]
    a, b, c = g(-1), g(0), g(1)
    off = np.where(a - 2 * b + c > 0, 0.5 * (a - c) / np.where(a - 2 * b + c == 0, 1, a - 2 * b + c), 0)
    return t[i] + np.clip(off, -1, 1) * (t[1] - t[0])


def _crossings(f, t):
    """First upward and last downward zero crossing of f(t)."""
    s = f > 0
    if not s.any():
        return np.nan, np.nan
    i, j = s.argmax(), len(s) - 1 - s[::-1].argmax()
    lo = t[i] if i == 0 else t[i - 1] - f[i - 1] * (t[i] - t[i - 1]) / (f[i] - f[i - 1])
    hi = t[j] if j == len(t) - 1 else t[j] - f[j] * (t[j + 1] - t[j]) / (f[j + 1] - f[j])
    return lo, hi


def central_duration(tge, el):
    """Seconds of totality or annularity at the place of greatest eclipse (nan if the eclipse is not central)."""
    n = len(tge)
    out = np.full(n, np.nan)
    c = np.flatnonzero(el["central"])
    t = np.linspace(-9, 9, 73) / 1440.0
    moon, sun = sun_moon(tge[c][:, None] + t)
    M = el["M"][:, :, c]
    moon, sun = np.einsum("ijk,jkl->ikl", M, moon), np.einsum("ijk,jkl->ikl", M, sun)
    turn = 2 * np.pi * ERA_RATE * t
    p = el["point"][:, c][:, :, None]
    pos = np.array([p[0] * np.cos(turn) - p[1] * np.sin(turn), p[0] * np.sin(turn) + p[1] * np.cos(turn),
                    np.broadcast_to(p[2], (len(c), len(t)))])
    m, s = moon - pos, sun - pos
    dm, ds = _norm(m), _norm(s)
    sep = 2 * np.arcsin(_norm(m / dm - s / ds) / 2)
    f = np.abs(np.arcsin(K_UMBRA * EARTH_RADIUS / dm) - np.arcsin(SUN_RADIUS / ds)) - sep
    for row, i in enumerate(c):
        lo, hi = _crossings(f[row], t)
        out[i] = (hi - lo) * 86400
    return out
