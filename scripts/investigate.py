"""Rank every solar eclipse against the Hyderabad record, then change each assumption. Writes results/ranking.json."""
import dataclasses
import json

import numpy as np

from shadows import hindu, infer, solar
from shadows.ephem import ROOT
from shadows.timescale import decimal_year, delta_t

RECORD = infer.Record("solar", 534, hindu.MONTHS.index("Bhadrapada"), 15.92, 75.68)
BASE = infer.Model()

CHANGES = {  # name: changed settings
    "All numbers as fixed before the re-check": dict(invisible_solar=0.10, short_by_one=20 / 268, none_fits=0.20),
    "A1: strict count, no odd records (0.026)": dict(invisible_solar=0.5 / 19),
    "A1: unseen eclipses twice as common (0.28)": dict(invisible_solar=0.28),
    "A1: visibility ignored (0.83, their share of all eclipses)": dict(invisible_solar=0.83),
    "A1: unseen eclipses counted only if central (|gamma| < 1)": dict(invisible_pool="central"),
    "A1: visible means magnitude 0.02 or more": dict(visible_from=0.02),
    "A1: visible means magnitude 0.5 or more": dict(visible_from=0.5),
    "A1: larger visible eclipses favoured": dict(size_power=1.0),
    "A2: year one too low, only early dates, low count (0.035)": dict(short_by_one=0.035),
    "A2: year one too low, only checkable early dates (0.094)": dict(short_by_one=0.094),
    "A2: year one too low is no special class": dict(short_by_one=0.05 / 199),
    "A2: other wrong years 0.01": dict(other_year=0.01),
    "A2: other wrong years 0.15": dict(other_year=0.15),
    "A2: current years as common as after Saka 1000 (0.42)": dict(current=30 / 71),
    "A3: months end at new moon only": dict(full_moon_months=0.0),
    "A3: one month in ten ends at full moon": dict(full_moon_months=0.1),
    "A3: one month in four ends at full moon": dict(full_moon_months=0.25),
    "A3: months end at full moon only": dict(full_moon_months=1.0),
    "A3: true motions only": dict(mean_months=0.0),
    "A3: mean motions only": dict(mean_months=1.0),
    "A3: wrong month 0.15": dict(wrong_month=0.15),
    "A4: none fits 0.05": dict(none_fits=0.05),
    "A4: none fits 0.50": dict(none_fits=0.50),
    "A5: delta-T of Espenak and Meeus": dict(dt_model="em2006"),
    "A5: delta-T 3 standard errors higher": dict(dt_shift=3.0),
    "A5: delta-T 3 standard errors lower": dict(dt_shift=-3.0),
    "A6: place spread over the whole kingdom": dict(near=0.0),
    "Window: 50 years either side": dict(window=50),
}


def top(res, n=8):
    t = res["table"]
    rows = []
    for i in res["order"][:n]:
        rows.append(dict(date=infer.label(t["tge"][i]), tt=float(t["tge"][i]), posterior=float(res["posterior"][i]), kind=str(t["kind"][i]),
                         p_visible=float(res["p_visible"][i]), magnitude_there=float(res["size"][i]), saka_elapsed=int(t["saka_true"][i]),
                         month_new_moon=hindu.MONTHS[int(t["amanta_true"][i])], month_full_moon=hindu.MONTHS[int(t["purnimanta_true"][i])],
                         month_new_moon_mean=hindu.MONTHS[int(t["amanta_mean"][i])], month_full_moon_mean=hindu.MONTHS[int(t["purnimanta_mean"][i])],
                         extra_month_true=bool(t["extra_true"][i]), extra_month_mean=bool(t["extra_mean"][i]),
                         prior=float(res["prior"][i]), p_year=float(res["year"][i]), p_month=float(res["month"][i])))
    return rows


def local(tt):
    """Local circumstances at Badami with the default delta-T and one standard error either side."""
    y = decimal_year(tt)
    out = []
    for z in (-1, 0, 1):
        dt = float(delta_t(y) + z * infer.dt_sigma(y))
        place = solar.Local(tt, step_min=0.5)
        c = place.circumstances(RECORD.lat, RECORD.lon, dt)
        height = place.contacts(RECORD.lat, RECORD.lon, dt)["altitude"]       # of the Sun at the local maximum, also at night
        hour = lambda t: float(((tt + t - dt / 86400 + RECORD.lon / 360 + 0.5) % 1) * 24)
        out.append(dict(delta_t=dt, visible_magnitude=float(c["visible"]), altitude=float(height), geometric_magnitude=float(c["magnitude"]),
                        total=bool(c["total"]), local_mean_time_of_max=hour(float(c["t_max"]))))
    return out


def main():
    base = infer.rank(RECORD, BASE)
    leaders = top(base)
    a, b = leaders[0], leaders[1]
    out = dict(record=dataclasses.asdict(RECORD), model=dataclasses.asdict(BASE), candidates=len(base["order"]), none=float(base["none"]),
               top=leaders, odds_first_to_second=a["posterior"] / b["posterior"],
               others=float(1 - base["none"] - a["posterior"] - b["posterior"]),
               local={r["date"]: local(r["tt"]) for r in leaders[:3]},
               baseline=infer.label(base["table"]["tge"][infer.baseline(RECORD, base)]))
    rows = []
    for name, change in CHANGES.items():
        m = dataclasses.replace(BASE, **change)
        r = infer.rank(RECORD, m)
        lead = top(r, 1)[0]
        post = {infer.label(t): float(p) for t, p in zip(r["table"]["tge"], r["posterior"])}
        rows.append(dict(change=name, settings=change, first=post.get(a["date"], 0.0), second=post.get(b["date"], 0.0), none=float(r["none"]),
                         leader=lead["date"] if lead["posterior"] > r["none"] else "none", leader_p=max(lead["posterior"], float(r["none"]))))
    out["sensitivity"] = rows
    # Where does the answer flip? Vary the three assumptions that matter most, one at a time.
    flips = {}
    for key, grid in (("invisible_solar", np.linspace(0.01, 0.95, 95)), ("short_by_one", np.linspace(0.001, 0.2, 100)),
                      ("none_fits", np.linspace(0.02, 0.9, 89))):
        vis = (base["p_visible"], base["size"])
        curve = []
        for x in grid:
            r = infer.rank(RECORD, dataclasses.replace(BASE, **{key: float(x)}), vis)
            post = dict(zip([infer.label(t) for t in r["table"]["tge"]], r["posterior"]))
            curve.append((float(x), float(post[a["date"]]), float(post[b["date"]]), float(r["none"])))
        flips[key] = curve
    out["curves"] = flips
    # Two assumptions at once: how often unseen eclipses are named, against how often the year is one too low.
    grid = []
    for short in (0.02, 0.035, 20 / 384, 0.075, 0.094):
        for unseen in (0.03, 0.07, 0.14, 0.20, 0.30):
            r = infer.rank(RECORD, dataclasses.replace(BASE, short_by_one=short, invisible_solar=unseen), (base["p_visible"], base["size"]))
            post = dict(zip([infer.label(t) for t in r["table"]["tge"]], r["posterior"]))
            grid.append((short, unseen, float(post[a["date"]]), float(post[b["date"]]), float(r["none"])))
    out["grid"] = grid
    # Random joint changes: draw every uncertain number at once.
    rng = np.random.default_rng(3)
    draws = []
    for _ in range(2000):
        m = dataclasses.replace(BASE, invisible_solar=float(rng.beta(3.5, 21.5)), short_by_one=float(rng.beta(6, 102)),
                                other_year=float(rng.beta(2, 38)), current=float(rng.beta(1.5, 40.5)), full_moon_months=float(rng.beta(1, 1)),
                                mean_months=float(rng.beta(1, 1)), wrong_month=float(rng.beta(2, 38)), none_fits=float(rng.beta(11.5, 49.5)), invisible_pool=("all", "central")[int(rng.integers(2))])
        r = infer.rank(RECORD, m, (base["p_visible"], base["size"]))
        post = dict(zip([infer.label(t) for t in r["table"]["tge"]], r["posterior"]))
        draws.append((post[a["date"]], post[b["date"]], r["none"]))
    d = np.array(draws)
    out["joint"] = dict(draws=len(d), first_leads=float((d[:, 0] >= d.max(axis=1)).mean()),
                        quantiles={k: [float(q) for q in np.quantile(d[:, i], [0.05, 0.5, 0.95])] for i, k in enumerate(("first", "second", "none"))})
    (ROOT / "results/ranking.json").write_text(json.dumps(out, indent=1) + "\n")
    for r in leaders:
        print(f"{r['date']}  {r['posterior']:.4f}  {r['kind']}  P(visible) {r['p_visible']:.2f}  mag {r['magnitude_there']:.2f}  Saka {r['saka_elapsed']}  "
              f"{r['month_new_moon']}/{r['month_full_moon']}")
    print(f"none fits    {out['none']:.4f}   odds {out['odds_first_to_second']:.2f}   baseline {out['baseline']}")
    print(json.dumps(out["local"], indent=1))
    for r in rows:
        print(f"{r['change']:62s} {r['first']:.2f} {r['second']:.2f} {r['none']:.2f}  {r['leader']}")
    for g in out["grid"]:
        print("grid", [round(x, 3) for x in g])
    print(out["joint"])


if __name__ == "__main__":
    main()
