import csv

import numpy as np
import pytest

from shadows import catalog, ephem, hindu, infer, lunar, solar
from shadows.timescale import delta_t_espenak_meeus, jd_from_date

needs_data = pytest.mark.skipif(not ephem.PATH.exists(), reason="run scripts/fetch_ephemeris.py first")


@needs_data
def test_2009_eclipse_at_patna():
    j = jd_from_date(2009, 7, 10)
    t = solar.search(j, j + 30)
    e = solar.elements(t)
    assert len(t) == 1 and e["kind"][0] == "T"
    assert abs(e["gamma"][0] - 0.0698) < 0.0005 and abs(e["magnitude"][0] - 1.0799) < 0.001
    c = solar.Local(t[0], step_min=0.25).contacts(25.6, 85 + 7 / 60, 65.9)
    seconds = (c["times"][3] - c["times"][1]) * 86400
    assert abs(seconds - 223.6) < 2          # NASA: 3 min 43.6 s from the printed contact times


@needs_data
@pytest.mark.parametrize("year", [1000, 1700])
def test_half_century_against_nasa(year):
    a, b = jd_from_date(year, 1, 1), jd_from_date(year + 50, 1, 1)
    for mod, cat, size, tol in ((solar, catalog.solar(), "mag", 0.002), (lunar, catalog.lunar(), "umb", 0.003)):
        c = cat[(cat["jd"] >= a) & (cat["jd"] < b)]
        t = mod.search(a, b)
        i = np.abs(c["jd"][:, None] - t).argmin(axis=1)
        assert np.abs(t[i] - c["jd"]).max() * 86400 < 30
        e = mod.elements(t[i])
        got = e["magnitude"] if mod is solar else e["umbral"]
        assert np.abs(got - c[size]).max() < tol
        assert np.mean([k[0] == g for k, g in zip(c["kind"], e["kind"])]) > 0.98


@needs_data
def test_delta_t_is_a_longitude_shift():
    j = jd_from_date(1009, 3, 1)
    t = solar.search(j, j + 200)[0]
    loc = solar.Local(t)
    shift = 360 * ephem.ERA_RATE * 600 / 86400
    a = loc.circumstances(20.0, 80.0, 1600.0)["magnitude"]
    b = loc.circumstances(20.0, 80.0 + shift, 2200.0)["magnitude"]
    assert abs(a - b) < 1e-9


def test_delta_t_matches_nasa_column():
    c = catalog.solar()
    c = c[(c["year"] > -1999) & (c["year"] < 1950)]
    y = c["year"] + ((c["jd"] - 1721057.5) % 365.25) / 365.25
    ours = delta_t_espenak_meeus(y)
    corr = -0.000012932 * (y - 1955) ** 2        # NASA's own correction for its lunar acceleration
    assert np.abs(ours + corr - c["dt"]).max() < 25


def test_indian_dates():
    rows = [r for r in csv.DictReader(open(ephem.ROOT / "data/records/kielhorn.csv")) if r["weekday"] and "G" not in r["date"]]
    for r in rows:
        y, m, d = map(int, r["date"].split("-"))
        jd = jd_from_date(y, m, d, julian=True)
        assert hindu.WEEKDAYS[hindu.weekday(jd)] == r["weekday"], r["id"]
        assert int(r["tithi"]) in hindu.tithi(np.linspace(0, 1, 49) + jd + 0.04), r["id"]


def test_year_chances_add_up():
    m = infer.Model()
    t = m.year_table(534)
    assert abs(t[0] + t[-1] + t[1] + t["other"] * (2 * m.window - 2) - 1) < 1e-12


@needs_data
def test_posterior_is_a_probability_and_finds_a_known_record():
    r = infer.rank(infer.Record("solar", 867, hindu.MONTHS.index("Bhadrapada"), 17.2, 75.9))
    assert abs(r["posterior"].sum() + r["none"] - 1) < 1e-12
    assert infer.label(r["table"]["tge"][r["order"][0]]) == "945 Sep 09"


@needs_data
def test_quick_skip_changes_nothing():
    rec = infer.Record("lunar", 900, 3, 20.0, 80.0)
    e = infer.eclipses("lunar")
    t = e["tge"][np.abs(e["saka_true"] - 900) <= 25]
    a, b = (infer.visibility("lunar", t, rec, infer.Model(), q) for q in (False, True))
    assert np.allclose(a[0], b[0]) and np.allclose(a[1], b[1])
