"""Draw every figure of the paper from results/ and the engine. Writes paper/figures/*.pdf."""
import json

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from shadows import paths
from shadows.ephem import ROOT
from shadows.timescale import decimal_year, delta_t

OUT = ROOT / "paper/figures"
INK, GOLD, BLUE, GREY = "#1b1b1b", "#a8760c", "#2f6bb0", "#8a8a8a"
plt.rcParams.update({"font.family": "serif", "font.serif": ["STIXGeneral"], "mathtext.fontset": "stix", "font.size": 9, "axes.spines.top": False,
                     "axes.spines.right": False, "axes.edgecolor": INK, "axes.labelcolor": INK, "xtick.color": INK, "ytick.color": INK,
                     "legend.frameon": False, "pdf.fonttype": 42})


def save(fig, name):
    fig.savefig(OUT / f"{name}.pdf", bbox_inches="tight", metadata={"CreationDate": None, "Producer": None, "Creator": None})
    plt.close(fig)


def nice(date):
    y, m, d = date.split()
    names = dict(Jan="January", Feb="February", Mar="March", Apr="April", May="May", Jun="June", Jul="July", Aug="August", Sep="September",
                 Oct="October", Nov="November", Dec="December")
    return f"{int(d)} {names[m]} {y}"


def validation():
    z = np.load(ROOT / "cache/validation_residuals.npz")
    fig, ax = plt.subplots(1, 2, figsize=(6.3, 2.5))
    for name, colour, text in (("de441", BLUE, "DE441 (engine)"), ("de422", GOLD, "DE422 (cross-check)")):
        ax[0].plot(z[f"{name}_solar_year"], z[f"{name}_solar_time_s"], ".", ms=1.2, color=colour, label=text, rasterized=True)
    for a, b, lim in ((-1999, 500, 180), (500, 1600, 30), (1600, 2100, 5)):
        ax[0].plot([a, b, b, a, a], [lim, lim, -lim, -lim, lim], color=INK, lw=0.7)
    ax[0].set(xlabel="Year", ylabel="Engine minus NASA, seconds", title="Time of greatest eclipse")
    ax[0].legend(markerscale=6, fontsize=7.5, loc="upper right")
    m = z["de441_solar_year"] >= 500
    ax[1].hist(z["de441_solar_magnitude"][m] * 1e4, bins=60, color=BLUE)
    ax[1].set(xlabel=r"Engine minus NASA, $10^{-4}$", ylabel="Solar eclipses, 500 to 2100", title="Magnitude")
    fig.tight_layout()
    save(fig, "validation")


def reliability():
    b = json.loads((ROOT / "results/blind_test.json").read_text())
    fig, ax = plt.subplots(1, 2, figsize=(6.3, 3.3))
    ax[0].plot([0, 1], [0, 1], color=GREY, lw=0.8, ls="--")
    for name, colour in (("as assumed", BLUE), ("unseen eclipses all large (|gamma| < 1)", GOLD)):
        r = np.array(b["simulated"][name]["reliability"])
        r = r[r[:, 2] >= 10]
        ax[0].plot(r[:, 0], r[:, 1], "o-", color=colour, ms=4, lw=1, label={"as assumed": "As assumed"}.get(name, "Unseen commoner and large"))
    ax[0].set(xlabel="Confidence of the engine", ylabel="Share that was right", title="Is its confidence honest?", xlim=(0, 1.02), ylim=(0, 1.02))
    ax[0].legend(fontsize=7.5, loc="lower right")
    names = list(b["simulated"]) + ["real"]
    ours = [b["simulated"][n]["top1"] for n in names[:-1]] + [b["real"]["top1"]]
    base = [b["simulated"][n]["baseline_top1"] for n in names[:-1]] + [b["real"]["baseline_top1"]]
    y = np.arange(len(names))[::-1]
    ax[1].barh(y + 0.19, ours, 0.36, color=BLUE, label="Engine")
    ax[1].barh(y - 0.19, base, 0.36, color=GREY, label="Baseline")
    short = {"as assumed": "As assumed", "invisible eclipses rarer (0.03)": "Invisible rarer", "invisible eclipses commoner (0.30)": "Invisible commoner",
             "year errors doubled": "Year errors x2", "month errors doubled": "Month errors x2", "delta-T off by 2 standard errors": r"$\Delta T$ off by 2 s.e.", "one-year-short errors 3 times as common": "Year one low x3",
             "few months end at full moon (0.10)": "Full-moon months rare", "no eclipse fits twice as often": "None fits x2",
             "unseen eclipses all large (|gamma| < 1)": "Unseen: common, large", "real": "Real records"}
    ax[1].set_yticks(y, [short[n] for n in names], fontsize=8)
    ax[1].set(xlabel="Share of right answers", title="Blind test", xlim=(0, 1))
    ax[1].legend(fontsize=7.5, loc="upper center", bbox_to_anchor=(0.4, -0.22), ncol=2)
    fig.tight_layout()
    save(fig, "blind")


def maps():
    r = json.loads((ROOT / "results/ranking.json").read_text())
    fig, ax = plt.subplots(1, 2, figsize=(6.3, 3.5))
    shapes, contours = paths.land(), []
    for a, c in zip(ax, r["top"][:2]):
        lon, lat = (np.arange(60, 100.1, 0.25), np.arange(0, 40.1, 0.25))
        wide = c["p_visible"] < 0.5
        if wide:
            lon, lat = np.arange(-180, 180.1, 2.0), np.arange(-60, 80.1, 2.0)
        dt = float(delta_t(decimal_year(c["tt"])))
        size, _ = paths.magnitude_map(c["tt"], dt, lat, lon, 2.0)
        for s in shapes:
            a.fill(s[:, 0], s[:, 1], color="#ece7dc", ec="#b9b2a3", lw=0.3)
        cs = a.contour(lon, lat, size, levels=[0.01, 0.25, 0.5, 0.75, 0.9] if not wide else [0.01, 0.5], colors=BLUE, linewidths=0.6)
        contours.append((a, cs))
        for z, style in ((-1, ":"), (0, "-"), (1, ":")):
            sig = r["local"][c["date"]][1 + z]["delta_t"]
            _, pla, plo = paths.central_line(c["tt"], sig)
            brk = np.flatnonzero(np.abs(np.diff(plo)) > 180) + 1
            plo, pla = np.insert(plo, brk, np.nan), np.insert(pla, brk, np.nan)
            if z == 0 or not wide:
                a.plot(plo, pla, color=GOLD, lw=1.6 if z == 0 else 0.9, ls=style)
        a.plot(75.68, 15.92, "o", color=INK, ms=4)
        a.annotate("Badami", (75.68, 15.92), xytext=(5, -9), textcoords="offset points", fontsize=8)
        a.set(xlim=(lon[0], lon[-1]), ylim=(lat[0], lat[-1]), title=f"{nice(c['date'])} CE", xlabel="Longitude (degrees east)")
        a.set_box_aspect(1)
    ax[0].set_ylabel("Latitude (degrees north)")
    fig.tight_layout()
    fig.canvas.draw()
    for a, cs in contours:      # only now, because the labels are placed by the final axis size
        a.clabel(cs, fontsize=6, inline_spacing=2, fmt=lambda v: "edge" if v < 0.1 else f"{v:g}")
    save(fig, "maps")
    fig.savefig(ROOT / "docs/maps.png", dpi=200)


def posterior():
    r = json.loads((ROOT / "results/ranking.json").read_text())
    fig, ax = plt.subplots(1, 2, figsize=(6.3, 2.6), gridspec_kw={"width_ratios": [1, 1.25]})
    a, b = r["top"][:2]
    names = [nice(a["date"]), nice(b["date"]), "None of them", "All others"]
    vals = [a["posterior"], b["posterior"], r["none"], r["others"]]
    y = np.arange(4)[::-1]
    ax[0].barh(y, vals, 0.6, color=[GOLD, BLUE, GREY, "#cfcfcf"])
    for yy, v in zip(y, vals):
        ax[0].text(v + 0.015, yy, f"{100 * v:.0f}%", va="center")
    ax[0].set_yticks(y, names)
    ax[0].set(xlim=(0, 1), xlabel="Probability", title="Which eclipse?")
    c = np.array(r["curves"]["invisible_solar"])
    for k, colour, n in ((1, GOLD, names[0]), (2, BLUE, names[1]), (3, GREY, "None of them")):
        ax[1].plot(c[:, 0], c[:, k], color=colour, label=n)
    ax[1].axvline(r["model"]["invisible_solar"], color=INK, lw=0.7, ls=":")
    ax[1].text(r["model"]["invisible_solar"] + 0.01, 0.95, "used here", fontsize=7.5, va="top")
    ax[1].set(xlabel="Chance that a record names an unseen eclipse", ylabel="Probability", ylim=(0, 1), title="What the answer hangs on")
    ax[1].legend(fontsize=7.5)
    fig.tight_layout()
    save(fig, "posterior")


if __name__ == "__main__":
    OUT.mkdir(parents=True, exist_ok=True)
    validation(); reliability(); maps(); posterior()
    print("figures:", sorted(p.name for p in OUT.glob("*.pdf")))
