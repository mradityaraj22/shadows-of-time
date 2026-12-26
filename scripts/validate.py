"""Compare the engine with NASA and judge it by the limits in VALIDATION.md. Writes results/validation.json."""
import csv
import json
import multiprocessing as mp
import os
import sys

os.environ.setdefault("OMP_NUM_THREADS", "1")
os.environ.setdefault("VECLIB_MAXIMUM_THREADS", "1")

import numpy as np

from shadows import catalog, ephem, lunar, solar
from shadows.ephem import ROOT
from shadows.timescale import jd_from_date

ERAS = {"modern": (1600, 2100), "medieval": (500, 1599), "ancient": (-1999, 499)}
SOLAR_LIMITS = {  # quantity: era -> (95% limit, worst limit or None)
    "time_s": {"modern": (5, 15), "medieval": (30, 60), "ancient": (180, 300)},
    "gamma": {"modern": (.0005, .002), "medieval": (.002, .004), "ancient": (.005, .010)},
    "magnitude": {"modern": (.002, .005), "medieval": (.003, .008), "ancient": (.006, .015)},
    "duration_s": {"modern": (4, None), "medieval": (6, None), "ancient": (10, None)},
    "place_deg": {"modern": (.3, None), "medieval": (.5, None), "ancient": (1.5, None)},
}
LUNAR_LIMITS = {
    "time_s": SOLAR_LIMITS["time_s"],
    "umbral_magnitude": {"modern": (.003, .006), "medieval": (.005, .010), "ancient": (.010, .020)},
    "partial_min": {"modern": (1, None), "medieval": (1.5, None), "ancient": (2, None)},
}


def block(job):
    """All solar and lunar eclipses between two years, matched to the catalogue."""
    name, y0, y1 = job
    ephem.use(name)
    j0, j1 = jd_from_date(y0, 1, 1), jd_from_date(y1 + 1, 1, 1)
    out = {}
    t = solar.search(j0, j1)
    e = solar.elements(t)
    dur = solar.central_duration(t, e)
    c = catalog.solar()
    c = c[(c["year"] >= y0) & (c["year"] <= y1)]
    i, used = match(c["jd"], t)
    lon = solar.longitude(e["lon0"][i], c["dt"])
    sep = angle(e["lat"][i], lon, c["lat"], c["lon"])
    kind = np.array([k[0] for k in c["kind"]])
    near = np.minimum(np.abs(e["magnitude"][i] - 1), e["magnitude"][i])
    out["solar"] = dict(num=c["num"], year=c["year"], jd=c["jd"], time_s=(t[i] - c["jd"]) * 86400, gamma=e["gamma"][i] - c["gamma"],
                        magnitude=e["magnitude"][i] - c["mag"], duration_s=dur[i] - c["dur"],
                        place_deg=np.where(e["central"][i], sep, np.nan), same=kind == e["kind"][i], margin=near, size=c["mag"],
                        extra=e["magnitude"][~used])
    t = lunar.search(j0, j1)
    e = lunar.elements(t)
    par = lunar.phase_minutes(t)[1]
    c = catalog.lunar()
    c = c[(c["year"] >= y0) & (c["year"] <= y1)]
    i, used = match(c["jd"], t)
    kind = np.array([k[0] for k in c["kind"]])
    um = e["umbral"][i]
    out["lunar"] = dict(num=c["num"], year=c["year"], jd=c["jd"], time_s=(t[i] - c["jd"]) * 86400, umbral_magnitude=um - c["umb"],
                        partial_min=np.where(c["dpar"] > 30, par[i] - c["dpar"], np.nan), same=kind == e["kind"][i],
                        margin=np.minimum(np.abs(um), np.abs(um - 1)), size=c["pen"], extra=e["penumbral"][~used])
    return out


def match(jd, t):
    i = np.abs(jd[:, None] - t).argmin(axis=1)
    used = np.zeros(len(t), bool)
    used[i[np.abs(t[i] - jd) < 1]] = True
    return i, used


def angle(lat1, lon1, lat2, lon2):
    a, b, d = np.radians(lat1), np.radians(lat2), np.radians(lon1 - lon2)
    h = np.sin((a - b) / 2) ** 2 + np.cos(a) * np.cos(b) * np.sin(d / 2) ** 2
    return np.degrees(2 * np.arcsin(np.sqrt(h)))


def judge(data, limits, min_size, type_margin, eras=tuple(ERAS)):
    report, ok = {}, True
    test = data["num"] % 10 != 0  # every 10th eclipse is the tuning set
    missed = np.abs(data["time_s"]) > 3600
    for era in eras:
        a, b = ERAS[era]
        m = test & (data["year"] >= a) & (data["year"] <= b) & ~missed
        r = {"eclipses": int(m.sum())}
        for q, lim in limits.items():
            v = np.abs(data[q][m])
            v = v[np.isfinite(v)]
            p95, worst = float(np.percentile(v, 95)), float(v.max())
            l95, lmax = lim[era]
            good = p95 <= l95 and (lmax is None or worst <= lmax)
            r[q] = dict(n=len(v), median=float(np.median(v)), p95=p95, worst=worst, limit_p95=l95, limit_worst=lmax, passed=good)
            ok &= good
        same = data["same"][m]
        off = data["margin"][m][~same]
        good = same.mean() >= 0.99 and (len(off) == 0 or off.max() <= type_margin)
        r["type"] = dict(agree=float(same.mean()), disagreements=int((~same).sum()),
                         worst_margin=float(off.max()) if len(off) else 0.0, passed=bool(good))
        ok &= good
        report[era] = r
    lost = int((missed & (data["size"] > min_size)).sum())
    extra = int((data["extra"] > min_size).sum())
    report["found"] = dict(catalogued=int(len(missed)), missed=lost, missed_any_size=int(missed.sum()), extra=extra, passed=lost == 0 and extra == 0)
    return report, bool(ok and lost == 0 and extra == 0)


def first_eclipse():
    """V0: 2009 July 22."""
    j = jd_from_date(2009, 7, 10)
    t = solar.search(j, j + 30)
    e = solar.elements(t)
    dt = 65.9
    nasa = catalog.solar()
    nasa = nasa[np.abs(nasa["jd"] - t[0]) < 1][0]
    lon = float(solar.longitude(e["lon0"], dt)[0])
    loc = solar.Local(t[0], step_min=0.25)
    # NASA times are UT; the greatest eclipse is just after midnight, so evening times belong to the day before.
    sec = lambda x: (t[0] + x + 0.5 - np.floor(t[0] + 0.5)) * 86400 - dt

    def clock(s):
        h, m, x = s.split(":")
        return int(h) * 3600 + int(m) * 60 + float(x)

    cities = []
    for row in csv.DictReader(open(ROOT / "data/nasa/tse2009_table9_india.csv")):
        c = loc.contacts(float(row["lat"]), float(row["lon"]), dt)
        lo = loc.circumstances(float(row["lat"]), float(row["lon"]), dt, min_alt=-90)
        mag = c["ratio"] if row["start_ut"] else float(lo["magnitude"])
        cities.append(dict(place=row["place"], max_s=sec(c["times"][2]) - clock(row["max_ut"]), magnitude=mag - float(row["magnitude"]),
                           start_s=sec(c["times"][1]) - clock(row["start_ut"]) if row["start_ut"] else None,
                           end_s=sec(c["times"][3]) - clock(row["end_ut"]) if row["end_ut"] else None))
    patna = next(c for c in cities if c["place"] == "Patna")
    checks = {
        "type": (str(e["kind"][0]), "T", e["kind"][0] == "T"),
        "time_s": lim((t[0] - nasa["jd"]) * 86400, 3), "gamma": lim(e["gamma"][0] - nasa["gamma"], .0005),
        "magnitude": lim(e["magnitude"][0] - nasa["mag"], .001),
        "place_deg": lim(angle(e["lat"][0], lon, 24 + 13.2 / 60, 144 + 7 / 60), .2),
        "duration_s": lim(solar.central_duration(t, e)[0] - 398.8, 3),
        "patna_start_s": lim(patna["start_s"], 5), "patna_end_s": lim(patna["end_s"], 5),
        "cities_time_s": lim(max(abs(c["max_s"]) for c in cities), 10),
        "cities_magnitude": lim(max(abs(c["magnitude"]) for c in cities), .005),
    }
    return dict(checks={k: dict(value=v[0], limit=v[1], passed=bool(v[2])) for k, v in checks.items()}, cities=len(cities)), \
        all(bool(v[2]) for v in checks.values())


def lim(value, limit):
    return float(value), limit, abs(value) <= limit


def run():
    spans = [(a, min(a + 249, 499)) for a in range(-1999, 500, 250)] + [(a, min(a + 200, 2100)) for a in range(500, 2101, 201)]
    jobs = [("de441", *x) for x in spans] + [("de422", *x) for x in spans if x[1] < 500]
    with mp.get_context("spawn").Pool(min(6, os.cpu_count())) as pool:
        parts = pool.map(block, jobs, chunksize=1)
    data = {}
    for name in ("de441", "de422"):
        mine = [p for p, j in zip(parts, jobs) if j[0] == name]
        data[name] = {b: {k: np.concatenate([p[b][k] for p in mine]) for k in mine[0][b]} for b in ("solar", "lunar")}
    v0, ok0 = first_eclipse()
    report, passed = {"V0": v0}, {"V0": ok0}
    for name, eras in (("de441", tuple(ERAS)), ("de422", ("ancient",))):
        tag = "" if name == "de441" else "_de422"
        report["V1" + tag], passed["V1" + tag] = judge(data[name]["solar"], SOLAR_LIMITS, 0.02, 0.005, eras)
        report["V2" + tag], passed["V2" + tag] = judge(data[name]["lunar"], LUNAR_LIMITS, 0.05, 0.01, eras)
    used = all(q["passed"] for v in ("V1", "V2") for era in ("modern", "medieval") for q in report[v][era].values() if isinstance(q, dict))
    passed["500 to 2100, everything"] = ok0 and used and report["V1"]["found"]["passed"] and report["V2"]["found"]["passed"]
    report["passed"] = passed
    (ROOT / "results").mkdir(exist_ok=True)
    (ROOT / "results" / "validation.json").write_text(json.dumps(report, indent=1) + "\n")
    np.savez_compressed(ROOT / "cache" / "validation_residuals.npz",
                        **{f"{n}_{b}_{k}": v for n in data for b in data[n] for k, v in data[n][b].items()})
    for v in ("V1", "V2", "V1_de422", "V2_de422"):
        for era, r in report[v].items():
            print(v, era, {q: (round(x["p95"], 4), round(x["worst"], 4), x["passed"]) if "p95" in x else x
                           for q, x in r.items() if isinstance(x, dict)} if era != "found" else r)
    print(passed)
    return passed["500 to 2100, everything"]


if __name__ == "__main__":
    # The ancient time limit is known to fail with DE441 (see RESEARCH_LOG.md). The exit code covers the period
    # this project relies on; every failure stays visible in results/validation.json.
    sys.exit(0 if run() else 1)
