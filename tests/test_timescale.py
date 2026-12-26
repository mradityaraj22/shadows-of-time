from shadows.timescale import date_from_jd, jd_from_date


def test_known_julian_dates():
    assert jd_from_date(2000, 1, 1.5) == 2451545.0
    assert jd_from_date(1582, 10, 15) == 2299160.5
    assert jd_from_date(1582, 10, 4) == 2299159.5
    assert jd_from_date(-4712, 1, 1.5) == 0.0


def test_round_trip():
    for jd in range(990000, 2480000, 977):
        y, m, d = date_from_jd(jd + 0.5)
        assert jd_from_date(y, m, d) == jd + 0.5
