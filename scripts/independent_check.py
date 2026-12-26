"""V4: recalculate the leading eclipses with outside tools and the same delta-T. Writes results/independent.json.

1. Astronomy Engine: the tool named in VALIDATION.md. Its Moon follows an older theory (see RESEARCH_LOG.md).
2. Swiss Ephemeris in Moshier mode: added after the first tool failed. An analytic theory, its own eclipse code, no JPL file read.
"""
import json
import math

import astronomy as ae
import astronomy.astronomy as core
import numpy as np
import swisseph as swe

from shadows import solar
from shadows.ephem import ROOT
from shadows.timescale import decimal_year, delta_t, jd_from_date

LAT, LON = 15.92, 75.68
KM = 149597870.691
XYZ = swe.FLG_MOSEPH | swe.FLG_EQUATORIAL | swe.FLG_XYZ | swe.FLG_J2000


def axis(moon, sun):
    """Distance of the shadow axis from the Earth's centre, in Earth radii."""
    e = (sun - moon) / np.linalg.norm(sun - moon)
    return float(np.linalg.norm(moon - (moon @ e) * e) * KM / 6378.137)


def ae_axis(tt):
    core._TerrestrialTime = lambda ut: ut           # hand it TT directly
    t = ae.Time(tt - 2451545.0)
    m, s = ae.GeoMoon(t), ae.GeoVector(ae.Body.Sun, t, True)
    return axis(np.array([m.x, m.y, m.z]), np.array([s.x, s.y, s.z]))


def swiss_axis(tt):
    return axis(*(np.array(swe.calc(tt, b, XYZ)[0][:3]) for b in (swe.MOON, swe.SUN)))


def greatest(f, tt):
    lo, hi = tt - 0.05, tt + 0.05
    for _ in range(45):
        a, b = lo + (hi - lo) / 3, hi - (hi - lo) / 3
        lo, hi = (lo, b) if f(a) < f(b) else (a, hi)
    return (lo + hi) / 2


def ae_magnitude(tt, dt):
    core._TerrestrialTime = lambda ut: ut + dt / 86400
    obs, seen = ae.Observer(LAT, LON, 0), 0.0
    for k in range(-210, 211):
        t = ae.Time(tt - 2451545.0 - dt / 86400 + k / 1440)
        s, m = (ae.Equator(b, t, obs, True, True) for b in (ae.Body.Sun, ae.Body.Moon))
        if ae.Horizon(t, obs, s.ra, s.dec, ae.Refraction.Airless).altitude < -0.833:
            continue
        a1, d1, a2, d2 = (math.radians(x) for x in (s.ra * 15, s.dec, m.ra * 15, m.dec))
        sep = 2 * math.asin(math.sqrt(math.sin((d1 - d2) / 2) ** 2 + math.cos(d1) * math.cos(d2) * math.sin((a1 - a2) / 2) ** 2))
        rs, rm = math.asin(696000 / (s.dist * KM)), math.asin(0.272508 * 6378.137 / (m.dist * KM))
        mag = (1.0 if rm > rs else rm / rs) if sep < abs(rm - rs) else (rs + rm - sep) / (2 * rs)
        seen = max(seen, min(mag, 1.0))
    return seen


def swiss_magnitude(tt, dt):
    """Uses the Swiss Ephemeris eclipse routine itself."""
    swe.set_delta_t_userdef(dt / 86400)
    seen = 0.0
    for k in range(-210, 211):
        _, attr = swe.sol_eclipse_how(tt - dt / 86400 + k / 1440, (LON, LAT, 0), swe.FLG_MOSEPH)
        if attr[5] > -0.833:
            seen = max(seen, min(attr[0], 1.0))
    return seen


def main():
    ranking = json.loads((ROOT / "results/ranking.json").read_text())
    out = {}
    for name, f, mag in (("astronomy_engine", ae_axis, ae_magnitude), ("swiss_moshier", swiss_axis, swiss_magnitude)):
        rows = []
        for c in ranking["top"][:8]:
            tt, dt = c["tt"], float(delta_t(decimal_year(c["tt"])))
            t = greatest(f, tt)
            ours = float(solar.Local(tt, step_min=1.0).circumstances(LAT, LON, dt)["visible"])
            rows.append(dict(date=c["date"], time_difference_s=(t - tt) * 86400, gamma=f(t), ours_gamma=float(abs(solar.elements(np.array([tt]))["gamma"][0])),
                             magnitude=mag(tt, dt), ours_magnitude=ours))
        # How the difference grows into the past, one eclipse every two centuries.
        drift = []
        for y in range(500, 2100, 200):
            t = solar.search(jd_from_date(y, 1, 1), jd_from_date(y + 2, 1, 1))
            t = float(t[solar.elements(t)["magnitude"] > 0][0])
            drift.append((y, (greatest(f, t) - t) * 86400))
        k = np.array([((y - 1955) / 100) ** 2 for y, _ in drift])
        d = np.array([x for _, x in drift])
        quad = float((k * d).sum() / (k * k).sum())          # s per century squared; the Moon gains 0.5085 arcsec per second on the Sun
        ok = all(abs(r["time_difference_s"]) <= 120 and abs(r["magnitude"] - r["ours_magnitude"]) <= 0.02 for r in rows)
        out[name] = dict(rows=rows, drift=drift, extra_tidal_arcsec_per_cy2=-2 * quad * 0.5085, passed=ok)
        print(name, "passed" if ok else "FAILED", "tidal difference", round(out[name]["extra_tidal_arcsec_per_cy2"], 2))
        for r in rows:
            print("  ", {q: round(v, 4) if isinstance(v, float) else v for q, v in r.items()})
        print("  ", [(y, round(x)) for y, x in drift])
    (ROOT / "results/independent.json").write_text(json.dumps(out, indent=1) + "\n")


if __name__ == "__main__":
    main()
