"""Shadow paths and magnitude maps, for figures and the video."""
from __future__ import annotations

import json

import numpy as np

from . import solar
from .ephem import EARTH_RADIUS, FLATTENING, ROOT, orientation, sidereal_turns


def central_line(tge, delta_t, n=400):
    """(TT, lat, lon) where the shadow axis meets the ground."""
    ends = solar.path_ends(tge)
    t = np.linspace(ends[0], ends[-1], n + 2)[1:-1]
    e, moon, _, _ = solar.axis_geometry(t)
    M, g0 = orientation([tge])
    R = M[:, :, 0]
    e, moon = R @ e, R @ moon
    q = np.array([1, 1, 1 / (1 - FLATTENING)])[:, None] / EARTH_RADIUS
    a, b = moon * q, e * q
    A, B, C = (b * b).sum(0), (a * b).sum(0), (a * a).sum(0) - 1
    s = (-B + np.sqrt(np.maximum(B * B - A * C, 0))) / A
    lat, lon = solar.geodetic((a + s * b) / q, sidereal_turns(g0[0], t - tge, delta_t))
    return t, lat, lon


def magnitude_map(tge, delta_t, lats, lons, step_min=1.0):
    """Largest magnitude with the Sun up, and whether it is total, on a grid."""
    loc = solar.Local(tge, step_min=step_min)
    size, total = np.empty((len(lats), len(lons))), np.empty((len(lats), len(lons)), bool)
    for i, la in enumerate(lats):
        c = loc.circumstances(np.full(len(lons), la), lons, delta_t)
        size[i], total[i] = c["visible"], c["total"]
    return size, total


def land():
    """Coastline polygons as a list of (n, 2) arrays of longitude and latitude. Natural Earth, public domain."""
    out = []
    for f in json.loads((ROOT / "data/map/ne_50m_land.geojson").read_text())["features"]:
        g = f["geometry"]
        for poly in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]):
            out.append(np.array(poly[0])[:, :2])
    return out
