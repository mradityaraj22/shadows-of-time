"""Blind tests B1 to B4 of ASSUMPTIONS.md. Writes results/blind_test.json.

uv run python scripts/blind_test.py tune    # seed 1, small, for finding bugs
uv run python scripts/blind_test.py         # seed 3, the real test. Seed 2 was used before the re-check, see results/blind_test_registered.json
"""
import csv
import dataclasses
import json
import multiprocessing as mp
import os
import sys

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("VECLIB_MAXIMUM_THREADS", "1")

import numpy as np

from shadows import hindu, infer
from shadows.ephem import ROOT
from shadows.timescale import decimal_year, delta_t, jd_from_date

ENGINE = infer.Model()


@dataclasses.dataclass(frozen=True)
class World:
    """How the simulated scribes really behave. The engine never sees this."""
    invisible: float = 0.14
    invisible_lunar: float = 0.06
    year_errors: float = 1.0        # multiplies the chances of a wrong year
    wrong_month: float = 0.05
    dt_shift: float = 0.0
    none: float = 11 / 60
    short: float = 20 / 384         # a year one too low
    full_moon: float = 0.5
    central_only: bool = False      # unseen eclipses are drawn only from |gamma| < 1


WORLDS = {
    "as assumed": World(),
    "invisible eclipses rarer (0.03)": World(invisible=0.03, invisible_lunar=0.006),
    "invisible eclipses commoner (0.30)": World(invisible=0.30, invisible_lunar=0.30),
    "year errors doubled": World(year_errors=2.0),
    "month errors doubled": World(wrong_month=0.10),
    "delta-T off by 2 standard errors": World(dt_shift=2.0),
    "one-year-short errors 3 times as common": World(short=60 / 384),
    "few months end at full moon (0.10)": World(full_moon=0.10),
    "no eclipse fits twice as often": World(none=22 / 60),
    "unseen eclipses all large (|gamma| < 1)": World(invisible=0.30, central_only=True),
}


def simulate(world, rng):
    """Write one imaginary record. Returns (record, TT of the true eclipse or None)."""
    kind = "solar" if rng.random() < 0.5 else "lunar"
    table = infer.eclipses(kind)
    lat, lon = rng.uniform(10, 27), rng.uniform(72, 88)
    centre = int(rng.integers(500, 1400))
    if rng.random() < world.none:
        return infer.Record(kind, centre, int(rng.integers(12)), lat, lon), None
    sd = 0.27 if rng.random() < 0.8 else 3.0
    plat, plon = lat + rng.normal(0, sd), lon + rng.normal(0, sd) / np.cos(np.radians(lat))
    z = rng.normal() + world.dt_shift
    want_visible = rng.random() >= (world.invisible if kind == "solar" else world.invisible_lunar)
    pool = np.flatnonzero(np.abs(table["saka_true"] - centre) <= 100)
    while True:
        i = int(rng.choice(pool))
        t = float(table["tge"][i])
        y = decimal_year(t)
        c = infer._local(kind, t).circumstances(plat, plon, delta_t(y) + z * infer.dt_sigma(y))
        if (c["visible"] >= 0.1) == want_visible and (want_visible or not world.central_only or kind == "lunar" or abs(table["gamma"][i]) < 1):
            break
    motion = "mean" if rng.random() < 0.5 else "true"
    system = "purnimanta" if rng.random() < world.full_moon else "amanta"
    month, year = int(table[f"{system}_{motion}"][i]), int(table[f"saka_{motion}"][i])
    if rng.random() < world.wrong_month:
        month = (month + int(rng.integers(1, 12))) % 12
    u = rng.random()
    short, other = world.short * world.year_errors, 0.05 * world.year_errors
    if u < short:
        year -= 1
    elif u < short + other:
        year += int(rng.choice([-1, 1])) * int(rng.integers(2, 101))
    elif rng.random() < ENGINE.current_share(year):
        year += 1
    return infer.Record(kind, year, month, lat, lon), t


def score(rec, truth, cache=None):
    r = infer.rank(rec, ENGINE)
    t = r["table"]["tge"]
    p = np.append(r["posterior"], r["none"])
    hit = len(t) if truth is None else (int(np.abs(t - truth).argmin()) if np.abs(t - truth).min() < 2 else -1)
    top = int(p.argmax())
    order = np.argsort(-p)
    inside = order[: int(np.searchsorted(np.cumsum(p[order]), 0.9)) + 1]
    b = infer.baseline(rec, r)
    return dict(confidence=float(p[top]), right=top == hit, p_truth=float(p[hit]) if hit >= 0 else 0.0, covered=bool(hit in inside),
                set_size=len(inside), baseline_right=b == hit and b >= 0, none=truth is None,
                gap=float(p[order[0]] - p[order[1]]), top_none=top == len(t))


def case(job):
    name, seed, i = job
    rng = np.random.default_rng([seed, i, list(WORLDS).index(name)])
    return dict(world=name, **score(*simulate(WORLDS[name], rng)))


def calibration(conf, right, bins=10):
    """Expected calibration error with equal-width bins, and the reliability table."""
    k = np.minimum((conf * bins).astype(int), bins - 1)
    rows = [(float(conf[k == b].mean()), float(right[k == b].mean()), int((k == b).sum())) for b in range(bins) if (k == b).any()]
    return sum(abs(c - a) * n for c, a, n in rows) / len(conf), rows


def summary(rows):
    g = lambda k: np.array([r[k] for r in rows], float)
    ece, table = calibration(g("confidence"), g("right"))
    ne = g("none") == 0
    floor = 1e-4
    return dict(cases=len(rows), top1=float(g("right").mean()), top1_when_eclipse_exists=float(g("right")[ne].mean()),
                mean_confidence=float(g("confidence").mean()), ece=float(ece), coverage90=float(g("covered").mean()),
                median_set=float(np.median(g("set_size"))), log_score=float(np.log(np.maximum(g("p_truth"), floor)).mean()),
                brier=float(((g("confidence") - g("right")) ** 2).mean()),
                right_when_eclipse_exists=int(g("right")[ne].sum()), baseline_right_when_eclipse_exists=int(g("baseline_right")[ne].sum()), with_eclipse=int(ne.sum()),
                baseline_top1=float(g("baseline_right").mean()), baseline_when_eclipse_exists=float(g("baseline_right")[ne].mean()),
                # The baseline is always certain. To give it a log score at all, let it be 90% sure.
                baseline_log_score=float(np.where(g("baseline_right") > 0, np.log(0.9), np.log(floor)).mean()), reliability=table)


def real_records():
    out = []
    for r in csv.DictReader(open(ROOT / "data/records/kielhorn.csv")):
        if r["eclipse"] == "none" or r["id"] == "26:2":      # 26:2: Kielhorn worked out the month, the record does not state it
            continue
        rec = infer.Record(r["eclipse"], int(r["saka"]), hindu.MONTHS.index(r["month"]), float(r["lat"]), float(r["lon"]))
        truth = None
        if r["date"] != "none":
            y, m, d = map(int, r["date"].split("-"))
            truth = jd_from_date(y, m, d, julian=True) + 0.29
        out.append(dict(id=r["id"], **score(rec, truth)))
    return out


def main(tune):
    for k in ("solar", "lunar"):
        infer.eclipses(k)
    n, seed = (60, 1) if tune else (600, 3)
    jobs = [(w, seed, i) for w in (list(WORLDS)[:1] if tune else WORLDS) for i in range(n)]
    with mp.get_context("spawn").Pool(6) as pool:
        rows = pool.map(case, jobs, chunksize=20)
        real = [] if tune else pool.apply(real_records)
    out = {w: summary([r for r in rows if r["world"] == w]) for w in WORLDS if any(r["world"] == w for r in rows)}
    if tune:
        print(json.dumps(out, indent=1))
        return True
    re = summary(real)
    checks = {
        "B1 calibration": out["as assumed"]["ece"] <= 0.05, "B1 coverage": out["as assumed"]["coverage90"] >= 0.87,
        "B2 beats baseline": out["as assumed"]["top1"] > out["as assumed"]["baseline_top1"],
        **{f"B3 {w}": out[w]["ece"] <= 0.10 for w in list(WORLDS)[1:]},
        "B4 top answers": re["top1"] >= re["baseline_top1"], "B4 log score": re["log_score"] >= re["baseline_log_score"],
    }
    res = dict(seed=seed, simulated=out, real=re, real_cases=real, checks={k: bool(v) for k, v in checks.items()}, passed=bool(all(checks.values())))
    (ROOT / "results/blind_test.json").write_text(json.dumps(res, indent=1) + "\n")
    for w, s in {**out, "REAL": re}.items():
        print(w, {k: round(v, 3) for k, v in s.items() if k != "reliability"})
    print(res["checks"])
    print("wrong real:", [(r["id"], round(r["confidence"], 2), round(r["p_truth"], 3)) for r in real if not r["right"]])
    return res["passed"]


if __name__ == "__main__":
    sys.exit(0 if main(len(sys.argv) > 1 and sys.argv[1] == "tune") else 1)
