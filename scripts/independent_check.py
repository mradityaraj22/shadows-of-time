"""V4: recalculate the leading eclipses with Astronomy Engine, which does not use JPL files. Writes results/independent.json.

Only its Sun and Moon positions and its own Earth rotation are used, with the same delta-T as the main engine.
"""
import json
import math

import astronomy as ae
import astronomy.astronomy as core

from shadows import solar
from shadows.ephem import ROOT
from shadows.timescale import decimal_year, delta_t

LAT, LON = 15.92, 75.68
KM = 149597870.691


def main():
    ranking = json.loads((ROOT / "results/ranking.json").read_text())
    rows = []
    for c in ranking["top"][:8]:
        tt = c["tt"]
        dt = float(delta_t(decimal_year(tt)))
        core._TerrestrialTime = lambda ut, dt=dt: ut + dt / 86400     # same delta-T in both tools
        ut0 = tt - 2451545.0 - dt / 86400
        # Greatest eclipse: least distance of the shadow axis from the Earth's centre.
        def axis(t):
            m, s = ae.GeoMoon(t), ae.GeoVector(ae.Body.Sun, t, True)
            g = (s.x - m.x, s.y - m.y, s.z - m.z)
            n = math.sqrt(sum(x * x for x in g))
            e = [x / n for x in g]
            d = m.x * e[0] + m.y * e[1] + m.z * e[2]
            return math.sqrt(sum((v - d * k) ** 2 for v, k in zip((m.x, m.y, m.z), e))) * KM / 6378.137
        lo, hi = ut0 - 0.05, ut0 + 0.05
        for _ in range(60):
            a, b = lo + (hi - lo) / 3, hi - (hi - lo) / 3
            if axis(ae.Time(a)) < axis(ae.Time(b)):
                hi = b
            else:
                lo = a
        best = (lo + hi) / 2
        # Local magnitude at Badami, sampled each minute, with the Sun up.
        obs = ae.Observer(LAT, LON, 0)
        seen = 0.0
        for k in range(-210, 211):
            t = ae.Time(ut0 + k / 1440)
            s, m = (ae.Equator(b, t, obs, True, True) for b in (ae.Body.Sun, ae.Body.Moon))
            if ae.Horizon(t, obs, s.ra, s.dec, ae.Refraction.Airless).altitude < -0.833:
                continue
            a1, d1, a2, d2 = (math.radians(x) for x in (s.ra * 15, s.dec, m.ra * 15, m.dec))
            sep = 2 * math.asin(math.sqrt(math.sin((d1 - d2) / 2) ** 2 + math.cos(d1) * math.cos(d2) * math.sin((a1 - a2) / 2) ** 2))
            rs, rm = math.asin(696000 / (s.dist * KM)), math.asin(0.272508 * 6378.137 / (m.dist * KM))
            mag = (rs + rm - sep) / (2 * rs)
            if sep < abs(rm - rs):
                mag = 1.0 if rm > rs else rm / rs
            seen = max(seen, min(mag, 1.0))
        ours = float(solar.Local(tt, step_min=1.0).circumstances(LAT, LON, dt)["visible"])
        rows.append(dict(date=c["date"], time_difference_s=(best - ut0) * 86400, gamma=axis(ae.Time(best)), ours_gamma=float(abs(solar.elements(tt)["gamma"][0])),
                         magnitude=seen, ours_magnitude=ours))
    ok = all(abs(r["time_difference_s"]) <= 120 and abs(r["magnitude"] - r["ours_magnitude"]) <= 0.02 for r in rows)
    (ROOT / "results/independent.json").write_text(json.dumps(dict(rows=rows, passed=ok), indent=1) + "\n")
    for r in rows:
        print({k: round(v, 4) if isinstance(v, float) else v for k, v in r.items()})
    print("passed" if ok else "FAILED")
    return ok


if __name__ == "__main__":
    raise SystemExit(0 if main() else 1)
