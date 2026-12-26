"""Which eclipse does a record mean? Exact Bayesian sums over a list of real eclipses, as set out in ASSUMPTIONS.md."""
from __future__ import annotations

import dataclasses
import functools

import numpy as np

from . import hindu, lunar, solar
from .ephem import ROOT
from .timescale import decimal_year, delta_t, fmt_date, jd_from_date

# Standard error of delta-T (s) by century, as printed by NASA from Morrison and Stephenson (2004).
_SE_YEAR = np.arange(-500, 1601, 100)
_SE = np.array([430, 390, 360, 330, 290, 260, 240, 210, 180, 160, 140, 120, 100, 80, 70, 55, 40, 30, 20, 20, 20, 20.0])


@dataclasses.dataclass(frozen=True)
class Model:
    """Every number here is explained in ASSUMPTIONS.md under the same label."""
    invisible_solar: float = 3.5 / 25     # A1 (2.5 / 25 before the re-check)
    invisible_lunar: float = 1.5 / 25     # A1 (0.5 / 25 before the re-check)
    visible_from: float = 0.1             # A1: smallest magnitude that counts as visible
    short_by_one: float = 20 / 384        # A2 (20 / 268 before the re-check)
    other_year: float = 0.05              # A2
    current: float | None = None          # A2: None = Kielhorn's share for the period
    full_moon_months: float = 0.5         # A3
    mean_months: float = 0.5              # A3
    wrong_month: float = 0.05             # A3
    none_fits: float = 11 / 60            # A4 (12 / 60 before the re-check)
    window: int = 100                     # years either side
    dt_model: str = "smh2016"             # A5
    dt_shift: float = 0.0                 # A5, in standard errors
    dt_scale: float = 1.0                 # A5
    near: float = 0.8                     # A6
    near_deg: float = 0.27                # A6: 30 km
    far_deg: float = 3.0                  # A6
    invisible_pool: str = "all"           # sensitivity only: "central" = invisible eclipses count only if |gamma| < 1
    size_power: float = 0.0               # sensitivity only: favour larger visible eclipses

    def current_share(self, saka):
        if self.current is not None:
            return self.current
        for limit, share in ((1000, 1 / 41), (1200, 30 / 71), (1400, 5 / 31)):
            if saka <= limit:
                return share
        return 2 / 36

    def year_table(self, saka):
        """P(stated year | true year) for true minus stated = 0, -1, +1, and each other year."""
        rest = 1 - self.short_by_one - self.other_year
        c = self.current_share(saka)
        return {0: rest * (1 - c), -1: rest * c, 1: self.short_by_one, "other": self.other_year / (2 * self.window - 2)}


@dataclasses.dataclass(frozen=True)
class Record:
    eclipse: str          # "solar" or "lunar"
    saka: int             # stated year
    month: int            # stated month, 0 = Chaitra
    lat: float
    lon: float


def dt_sigma(year):
    return np.interp(year, _SE_YEAR, _SE)


@functools.lru_cache(maxsize=4)
def eclipses(kind, y0=380, y1=1800):
    """All eclipses of one kind in a period, with their Indian month and year. Cached on disk."""
    path = ROOT / "cache" / f"list_{kind}_{y0}_{y1}.npz"
    if path.exists():
        return dict(np.load(path))
    mod = solar if kind == "solar" else lunar
    t = np.concatenate([mod.search(jd_from_date(a, 1, 1), jd_from_date(min(a + 100, y1), 1, 1)) for a in range(y0, y1, 100)])
    e = mod.elements(t)
    # A solar eclipse needs the penumbra to touch the Earth; a lunar one here needs the umbra (nobody notices the rest).
    keep = e["magnitude"] > 0 if kind == "solar" else e["umbral"] > 0
    out = dict(tge=t[keep], mag=(e["magnitude"] if kind == "solar" else e["umbral"])[keep], kind=e["kind"][keep], gamma=e["gamma"][keep])
    t = out["tge"]
    ut = t - delta_t(decimal_year(t)) / 86400
    half = "dark" if kind == "solar" else "bright"
    for tag, mean in (("true", False), ("mean", True)):
        am, pu, inter, saka = hindu.month(ut, half, mean)
        out.update({f"amanta_{tag}": am, f"purnimanta_{tag}": pu, f"extra_{tag}": inter, f"saka_{tag}": saka})
    np.savez(path, **out)
    return out


@functools.lru_cache(maxsize=6000)
def _local(kind, tge):
    return solar.Local(tge, step_min=3.0) if kind == "solar" else lunar.Local(tge, step_min=4.0)


def _nodes(sigma, n=5):
    """Gauss-Hermite points and weights for a normal distribution."""
    x, w = np.polynomial.hermite_e.hermegauss(n)
    return x * sigma, w / w.sum()


def places(rec, model):
    """Weighted sample places: (lat, lon, weight)."""
    out = []
    for share, sd in ((model.near, model.near_deg), (1 - model.near, model.far_deg)):
        x, w = _nodes(sd, 3)
        for a, wa in zip(x, w):
            for b, wb in zip(x, w):
                out.append((rec.lat + a, rec.lon + b / np.cos(np.radians(rec.lat)), share * wa * wb))
    return np.array(out).T


def _could_be_seen(kind, local, rec, dt):
    """Cheap test with wide margins, to skip eclipses that cannot be seen from any sample place at any likely delta-T."""
    if kind == "lunar":
        return local.circumstances(rec.lat, rec.lon, dt, min_alt=-15)["visible"] > 0
    sep, rs, rm, alt, _ = local.series(rec.lat, rec.lon, dt)
    return ((rs + rm - sep > -0.5 * rs) & (alt > -15)).any()


def visibility(kind, tge, rec, model, quick=True):
    """For each eclipse: P(visible) and the mean visible magnitude, over delta-T and place."""
    lat, lon, w = places(rec, model)
    p, size = np.empty(len(tge)), np.empty(len(tge))
    years = decimal_year(tge)
    base = delta_t(years, model.dt_model)
    for i, t in enumerate(tge):
        near = _local(kind, float(t))
        if quick and not _could_be_seen(kind, near, rec, base[i]):
            p[i] = size[i] = 0.0
            continue
        s = dt_sigma(years[i]) * model.dt_scale
        x, wd = _nodes(s, 5)
        dt = base[i] + model.dt_shift * dt_sigma(years[i]) + x
        c = near.circumstances(lat[:, None], lon[:, None], dt[None, :])
        weight = w[:, None] * wd
        p[i] = (weight * (c["visible"] >= model.visible_from)).sum()
        size[i] = (weight * c["visible"]).sum()
    return p, size


def date_likelihood(table, saka, month, model):
    """P(stated year and month | eclipse), and the two factors alone. One scribe uses one kind of extra month for both."""
    ty = model.year_table(saka)
    both, year, mon = (np.zeros(len(table["tge"])) for _ in range(3))
    for tag, w in (("true", 1 - model.mean_months), ("mean", model.mean_months)):
        d = table[f"saka_{tag}"] - saka
        y = np.select([d == 0, d == -1, d == 1, np.abs(d) <= model.window], [ty[0], ty[-1], ty[1], ty["other"]], 0.0)
        m = sum(v * np.where(table[f"{system}_{tag}"] == month, 1 - model.wrong_month, model.wrong_month / 11)
                for system, v in (("purnimanta", model.full_moon_months), ("amanta", 1 - model.full_moon_months)))
        both, year, mon = both + w * y * m, year + w * y, mon + w * m
    return both, year, mon


def rank(rec, model=Model(), vis=None):
    """Posterior over all eclipses in the window, and over "none of them"."""
    full = eclipses(rec.eclipse)
    m = np.abs(full["saka_true"] - rec.saka) <= model.window
    table = {k: v[m] for k, v in full.items()}
    p_vis, size = visibility(rec.eclipse, table["tge"], rec, model) if vis is None else vis
    r = model.invisible_solar if rec.eclipse == "solar" else model.invisible_lunar
    seen = p_vis * np.maximum(size, 1e-9) ** model.size_power
    unseen = (1 - p_vis) * (np.abs(table["gamma"]) < 1 if model.invisible_pool == "central" else 1)
    prior = (1 - r) * seen / seen.sum() + r * unseen / unseen.sum()
    both, ly, lm = date_likelihood(table, rec.saka, rec.month, model)
    joint = (1 - model.none_fits) * prior * both
    none = model.none_fits / (2 * model.window + 1) / 12
    total = joint.sum() + none
    order = np.argsort(-joint)
    return dict(order=order, posterior=joint / total, none=none / total, prior=prior, year=ly, month=lm, p_visible=p_vis, size=size,
                table=table, evidence=total)


def baseline(rec, result):
    """Take the stated year as written and choose the largest eclipse visible at the place; any eclipse of that year if none is visible."""
    t = result["table"]
    same = np.flatnonzero(t["saka_true"] == rec.saka)
    if len(same) == 0:
        return -1
    size = result["size"][same]
    return int(same[size.argmax()] if size.max() > 0 else same[t["mag"][same].argmax()])


def label(t):
    return fmt_date(t)
