"""V3: compare the Indian calendar module with published dates (Kielhorn). Writes results/calendar.json."""
import csv
import json
import sys

import numpy as np

from shadows import hindu
from shadows.ephem import ROOT
from shadows.timescale import jd_from_date


def parse(text):
    g = text.endswith("G")
    y, m, d = map(int, text.rstrip("G").split("-"))
    return jd_from_date(y, m, d, julian=not g)


def main():
    rows = [r for r in csv.DictReader(open(ROOT / "data/records/kielhorn.csv")) if r["date"] != "none"]
    misses, n_wd = {"weekday": [], "tithi": [], "month": [], "year": []}, 0
    offset = {"expired": 0, "current": -1, "short by 1": 1}
    for r in rows:
        jd = parse(r["date"])
        want = int(r["tithi"])
        day = np.linspace(0, 1, 49) + jd + 0.25 - 75.77 / 360   # sunrise to sunrise at Ujjain
        if r["weekday"]:
            n_wd += 1
            if hindu.WEEKDAYS[hindu.weekday(jd)] != r["weekday"]:
                misses["weekday"].append(r["id"])
        tithis = hindu.tithi(day)
        if want not in tithis:
            misses["tithi"].append((r["id"], want, sorted(set(tithis.tolist()))))
        inside = day[tithis == want] if want in tithis else day[:1]
        half = "bright" if want <= 15 else "dark"
        mid = float(np.median(inside))
        anchor = mid + (15 - want) * 0.9843 if half == "bright" else mid + (30.4 - want) * 0.9843
        am, pu, inter, saka = (x.item() if hasattr(x, "item") else x for x in hindu.month(np.float64(anchor), half))
        m = hindu.MONTHS.index(r["month"])
        if am != m:
            misses["month"].append((r["id"], r["month"], hindu.MONTHS[am], "ok if months end at full moon" if pu == m else "", r["note"]))
        if saka != int(r["saka"]) + offset[r["year_read_as"]]:
            misses["year"].append((r["id"], int(r["saka"]), saka))
    n = len(rows)
    out = dict(dates=n, weekday_ok=1 - len(misses["weekday"]) / n_wd, tithi_ok=1 - len(misses["tithi"]) / n,
               month_ok=1 - len(misses["month"]) / n, year_ok=1 - len(misses["year"]) / n, misses=misses)
    out["passed"] = bool(n >= 20 and out["weekday_ok"] >= 0.95 and out["tithi_ok"] >= 0.95)
    (ROOT / "results/calendar.json").write_text(json.dumps(out, indent=1) + "\n")
    print(json.dumps(out, indent=1))
    return out["passed"]


if __name__ == "__main__":
    sys.exit(0 if main() else 1)
