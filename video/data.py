"""Everything the video shows, taken from the project's own results. Run: uv run python video/data.py"""
import json

import numpy as np

from shadows import infer, paths, solar
from shadows.ephem import ROOT, sidereal_turns
from shadows.timescale import decimal_year, delta_t

OUT = ROOT / "video/build"
LAT, LON = 15.92, 75.68


def subsolar(loc, dt):
    """Latitude and longitude where the Sun is overhead, for each time."""
    s = loc.sun / np.linalg.norm(loc.sun, axis=0)
    turns = sidereal_turns(loc.gast0, loc.t, dt)
    return np.degrees(np.arcsin(s[2])), (np.degrees(np.arctan2(s[1], s[0])) - 360 * turns + 180) % 360 - 180


def sky(loc, dt):
    """The Moon's place on the Sun as seen at Badami: right and up in solar radii, radius ratio, altitude."""
    pos, up = solar.observer(np.full(len(loc.t), LAT), np.full(len(loc.t), LON), sidereal_turns(loc.gast0, loc.t, dt))
    m, s = loc.moon - pos, loc.sun - pos
    dm, ds = np.linalg.norm(m, axis=0), np.linalg.norm(s, axis=0)
    mu, su = m / dm, s / ds
    pole = np.array([0, 0, 1.0])[:, None]                      # celestial north up: steady even with the Sun near the zenith
    y = pole - (su * pole).sum(0) * su
    y /= np.linalg.norm(y, axis=0)
    x = np.cross(su, y, axis=0)                                # west to the right, as seen from the ground
    rs, rm = np.arcsin(solar.SUN_RADIUS / ds), np.arcsin(solar.K_PENUMBRA * solar.EARTH_RADIUS / dm)
    d = mu - su
    return (d * x).sum(0) / rs, (d * y).sum(0) / rs, rm / rs, np.degrees(np.arcsin((su * up).sum(0)))


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    r = json.loads((ROOT / "results/ranking.json").read_text())
    full = infer.eclipses("solar")
    keep = np.abs(full["saka_true"] - 534) <= 100
    lines, years = [], []
    for t in full["tge"][keep]:
        ends = solar.path_ends(float(t))
        if len(ends) < 2:
            continue
        _, la, lo = paths.central_line(float(t), float(delta_t(decimal_year(t))), 60)
        lines.append(np.array([la, lo])), years.append(decimal_year(t))
    out = dict(lines=np.array(lines), years=np.array(years), all_years=decimal_year(full["tge"][keep]))
    la, lo = np.arange(-90, 90.1, 3.0), np.arange(-180, 180.1, 3.0)
    for tag, c in zip(("first", "second"), r["top"][:2]):
        tt = c["tt"]
        dt = float(delta_t(decimal_year(tt)))
        loc = solar.Local(tt, half_hours=2.8, step_min=4.0)
        frames = []
        for a in la:
            sep, rs, rm, alt, _ = loc.series(np.full(len(lo), a), lo, dt)
            frames.append(np.where(alt > -1, np.clip((rs + rm - sep) / (2 * rs), 0, 1), 0))
        t, pla, plo = paths.central_line(tt, dt, 300)
        ss = subsolar(loc, dt)
        fine = solar.Local(tt, half_hours=2.0, step_min=0.5)
        out.update({f"{tag}_shadow": np.array(frames, np.float32), f"{tag}_t": loc.t, f"{tag}_sun": np.array(ss), f"{tag}_path_t": t - tt,
                    f"{tag}_path": np.array([pla, plo]), f"{tag}_sky_t": fine.t, f"{tag}_sky": np.array(sky(fine, dt)), f"{tag}_dt": dt})
        print(tag, c["date"], "central tracks", len(lines))
    np.savez_compressed(OUT / "data.npz", **out)
    x, y, k, alt = out["first_sky"]
    print("least distance in solar radii", np.hypot(x, y).min(), "ratio", k.mean(), "magnitude", ((1 + k - np.hypot(x, y)) / 2).max())


if __name__ == "__main__":
    main()
