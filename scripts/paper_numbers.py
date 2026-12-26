"""Turn results/*.json into LaTeX: one macro per number and one file per table. Writes paper/generated/."""
import json
import math

from shadows.ephem import ROOT

OUT = ROOT / "paper/generated"
load = lambda n: json.loads((ROOT / f"results/{n}.json").read_text())
MONTHS = dict(Jan="January", Feb="February", Mar="March", Apr="April", May="May", Jun="June", Jul="July", Aug="August", Sep="September",
              Oct="October", Nov="November", Dec="December")


def nice(date, year=True):
    y, m, d = date.split()
    return f"{int(d)} {MONTHS[m]}" + (f" {y}" if year else "")


def pc(x, n=0):
    return f"{100 * x:.{n}f}\\%"


def clock(h):
    m = round(h * 60) % 1440
    return f"{m // 60:02d}:{m % 60:02d}"


def sig(x, n=2):
    """n significant figures, never in exponent form."""
    return "0" if x == 0 else f"{x:.{max(0, n - 1 - math.floor(math.log10(abs(x))))}f}"


def table(name, spec, head, rows):
    body = "\n".join(" & ".join(map(str, r)) + r" \\" for r in rows)
    (OUT / f"{name}.tex").write_text(f"\\begin{{tabular}}{{{spec}}}\n\\toprule\n{' & '.join(head)} \\\\\n\\midrule\n{body}\n\\bottomrule\n\\end{{tabular}}\n")


def tex(s):
    return s.replace("%", r"\%").replace("delta-T", r"$\Delta T$").replace("Delta-T", r"$\Delta T$").replace("&", r"\&").replace("|gamma|", r"$|\gamma|$").replace("< 1", "$<1$")


def main():
    OUT.mkdir(parents=True, exist_ok=True)
    v, cal, b, r, ind, reg, regb = (load(n) for n in ("validation", "calendar", "blind_test", "ranking", "independent", "ranking_registered", "blind_test_registered"))
    a, c = r["top"][:2]
    N = {}
    # Engine
    p = v["V0"]["checks"]
    N.update(VzeroTime=f"{abs(p['time_s']['value']):.1f}", VzeroDur=f"{abs(p['duration_s']['value']):.1f}", VzeroCities=v["V0"]["cities"],
             VzeroCityTime=f"{p['cities_time_s']['value']:.1f}", VzeroCityMag=f"{p['cities_magnitude']['value']:.4f}",
             VzeroPatna=f"{max(abs(p['patna_start_s']['value']), abs(p['patna_end_s']['value'])):.1f}",
             NSolar=f"{v['V1']['found']['catalogued']:,}", NLunar=f"{v['V2']['found']['catalogued']:,}",
             NAll=f"{v['V1']['found']['catalogued'] + v['V2']['found']['catalogued']:,}",
             MedTime=f"{v['V1']['medieval']['time_s']['p95']:.1f}", MedMag=sig(v['V1']['medieval']['magnitude']['worst']),
             AncTime=f"{v['V1']['ancient']['time_s']['p95']:.0f}", AncLunarTime=f"{v['V2']['ancient']['time_s']['p95']:.0f}",
             AncCrossTime=f"{v['V1_de422']['ancient']['time_s']['p95']:.0f}", AncType=pc(v['V1']['ancient']['type']['agree'], 2),
             CalDates=cal["dates"], CalMonth=pc(cal["month_ok"]))
    names = [("time_s", "Time, s"), ("gamma", r"$\gamma$"), ("magnitude", "Magnitude"), ("duration_s", "Central duration, s"), ("place_deg", "Place, degrees")]
    lun = [("time_s", "Time, s"), ("umbral_magnitude", "Umbral magnitude"), ("partial_min", "Partial phase, min")]
    rows = []
    for tag, title, items in (("V1", "Solar", names), ("V2", "Lunar", lun)):
        for key, label in items:
            row = [title, label]
            for era in ("modern", "medieval", "ancient"):
                x = v[tag][era][key]
                row += [sig(x["p95"]) + ("" if x["passed"] else r"$^{\ast}$"), x["limit_p95"]]
            rows.append(row)
    table("validation", "llrrrrrr", ["", "95th percentile of difference", r"\multicolumn{2}{c}{1600--2100}", r"\multicolumn{2}{c}{500--1599}",
                                     r"\multicolumn{2}{c}{$-1999$--499}"], [["", ""] + ["found", "limit"] * 3] + rows)
    # Blind tests
    w = b["simulated"]
    base, real = w["as assumed"], b["real"]
    N.update(BlindN=base["cases"], BlindTotal=f"{sum(x['cases'] for x in w.values()):,}", BlindTop=pc(base["top1"]), BlindBase=pc(base["baseline_top1"]), BlindECE=f"{base['ece']:.3f}",
             BlindCover=pc(base["coverage90"]), RealN=real["cases"], RealTop=pc(real["top1"]), RealBase=pc(real["baseline_top1"]),
             RealRight=round(real["top1"] * real["cases"]), RealBaseRight=round(real["baseline_top1"] * real["cases"]),
             RealLog=f"{real['log_score']:.2f}", RealBaseLog=f"{real['baseline_log_score']:.2f}", BlindWorstECE=f"{max(x['ece'] for x in w.values()):.3f}",
             RealConf=pc(real["mean_confidence"]), RealEcl=real["with_eclipse"], RealEclRight=real["right_when_eclipse_exists"],
             RealEclBase=real["baseline_right_when_eclipse_exists"], NWorlds=len(w) - 1, RegBlindTop=pc(regb["simulated"]["as assumed"]["top1"]),
             RegBlindECE=f"{regb['simulated']['as assumed']['ece']:.3f}")
    worst = max((k for k in w), key=lambda k: w[k]["ece"])
    N["BlindWorst"] = tex(worst)
    ok = lambda k: "pass" if b["checks"][k] else r"\textbf{fail}"
    rows = []
    for k, x in list(w.items()) + [("Real records", real)]:
        test = {"as assumed": "B1 calibration", "Real records": "B4 top answers"}.get(k, f"B3 {k}")
        result = ok(test) if k not in ("as assumed", "Real records") else ("pass" if all(b["checks"][q] for q in b["checks"] if q[:2] in (("B1", "B2") if k == "as assumed" else ("B4",))) else r"\textbf{fail}")
        rows.append([tex(k[0].upper() + k[1:]), x["cases"], pc(x["top1"]), pc(x["baseline_top1"]), pc(x["mean_confidence"]), f"{x['ece']:.3f}", pc(x["coverage90"]), result])
    table("blind", "lrrrrrrl", ["World", "Cases", "Engine right", "Baseline", "Confidence", "ECE", "90\\% set", "Limits"], rows)
    # Ranking
    la, lc = r["local"][a["date"]], r["local"][c["date"]]
    post = {nice(a["date"]): a["posterior"], nice(c["date"]): c["posterior"]}
    j = r["joint"]
    N.update(First=nice(a["date"]), Second=nice(c["date"]), FirstYear=a["date"].split()[0], SecondYear=c["date"].split()[0], FirstP=pc(a["posterior"]), SecondP=pc(c["posterior"]), NoneP=pc(r["none"]),
             OthersP=pc(r["others"], 1), Odds=f"{r['odds_first_to_second']:.1f}", NCand=r["candidates"], FirstMag=f"{la[1]['visible_magnitude']:.2f}",
             FirstMagLow=f"{min(x['visible_magnitude'] for x in la):.2f}", FirstMagHigh=f"{max(x['visible_magnitude'] for x in la):.2f}",
             FirstHour=clock(la[1]["local_mean_time_of_max"]), FirstAlt=f"{la[1]['altitude']:.0f}", SecondMag=f"{lc[1]['visible_magnitude']:.2f}",
             DeltaT=f"{la[1]['delta_t']:.0f}", DeltaTErr=f"{la[2]['delta_t'] - la[1]['delta_t']:.0f}", Baseline=nice(r["baseline"]),
             JointLead=pc(j["first_leads"]), JointLow=pc(j["quantiles"]["first"][0]), JointHigh=pc(j["quantiles"]["first"][2]),
             JointN=f"{j['draws']:,}", SensN=len(r["sensitivity"]), SensKeep=sum(s["leader"] == a["date"] for s in r["sensitivity"]),
             SensMin=pc(min(s["first"] for s in r["sensitivity"])), SensMax=pc(max(s["first"] for s in r["sensitivity"])))
    N.update(RegFirstP=pc(reg["top"][0]["posterior"]), RegSecondP=pc(reg["top"][1]["posterior"]), RegNoneP=pc(reg["none"]), SensLose=len(r["sensitivity"]) - N["SensKeep"])
    shorts, unseens = sorted({g[0] for g in r["grid"]}), sorted({g[1] for g in r["grid"]})
    cell = {(g[0], g[1]): g for g in r["grid"]}
    bold = lambda g: f"{100 * g[2]:.0f} / {100 * g[3]:.0f}" if g[2] >= max(g[3], g[4]) else r"\textit{" + f"{100 * g[2]:.0f} / {100 * g[3]:.0f}" + "}"
    table("grid", "lrrrrr", ["Year one too low"] + [f"unseen {u:.2f}" for u in unseens], [[f"{s:.3f}"] + [bold(cell[s, u]) for u in unseens] for s in shorts])
    curve = r["curves"]["invisible_solar"]
    flip = next((x for x, f, s, n in curve if f < max(s, n)), None)
    N["FlipInvisible"] = "none" if flip is None else f"{flip:.2f}"
    flip = next((x for x, f, s, n in r["curves"]["none_fits"] if f < max(s, n)), None)
    N["FlipNone"] = "none" if flip is None else f"{flip:.2f}"
    short = [q for q in r["curves"]["short_by_one"] if q[1] < max(q[2], q[3])]
    N["FlipShort"] = "none" if not short else f"{max(q[0] for q in short):.3f}"
    table("ranking", "rlrlrrr", ["Rank", "Eclipse (Julian)", "Saka elapsed", "Month (new moon / full moon)", r"$P$(visible)", "Magnitude", "Probability"],
          [[i + 1, nice(t["date"]), t["saka_elapsed"], f"{t['month_new_moon']} / {t['month_full_moon']}", f"{t['p_visible']:.2f}", f"{t['magnitude_there']:.2f}",
            pc(t["posterior"], 1)] for i, t in enumerate(r["top"][:6])] + [["", r"\emph{None of them}", "", "", "", "", pc(r["none"], 1)]])
    table("sensitivity", "lrrrl", ["Change", N["First"], N["Second"], "None", "Leader"],
          [[r"\emph{As fixed in advance}", pc(a["posterior"]), pc(c["posterior"]), pc(r["none"]), N["FirstYear"]]] +
          [[tex(s["change"]), pc(s["first"]), pc(s["second"]), pc(s["none"]), r"\emph{none}" if s["leader"] == "none" else s["leader"].split()[0]] for s in r["sensitivity"]])
    # Independent tool
    for tag, key in (("Ae", "astronomy_engine"), ("Sw", "swiss_moshier")):
        q = ind[key]["rows"]
        N[f"{tag}Time"] = f"{max(abs(x['time_difference_s']) for x in q):.0f}"
        N[f"{tag}Mag"] = sig(max(abs(x["magnitude"] - x["ours_magnitude"]) for x in q), 1)
        N[f"{tag}Tidal"] = f"{ind[key]['extra_tidal_arcsec_per_cy2']:.1f}"
        N[f"{tag}First"] = f"{q[0]['magnitude']:.2f}"
    N["IndN"] = len(ind["swiss_moshier"]["rows"])
    (OUT / "numbers.tex").write_text("".join(f"\\newcommand{{\\{k}}}{{{val}}}\n" for k, val in N.items()))
    (ROOT / "results/numbers.json").write_text(json.dumps({k: str(x).replace("\\%", "%") for k, x in N.items()}, indent=1) + "\n")
    for k, val in N.items():
        print(k, val)


if __name__ == "__main__":
    main()
