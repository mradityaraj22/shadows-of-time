"""The real equation of the project with its real numbers. Rendered by video/make.sh with Manim."""
import json
from pathlib import Path

from manim import *

ROOT = Path(__file__).resolve().parents[1]
IVORY, GOLD, DIM = "#EFE6D2", "#D4A64A", "#8E8672"
config.background_color = "#000000"
config.frame_width, config.frame_height = 9.6, 9.6 * 16 / 9


def num(x):
    """Two significant figures, so the products on screen can be checked by hand."""
    from math import floor, log10
    return f"{x:.{1 - floor(log10(x))}f}"


class Equation(Scene):
    def construct(self):
        r = json.loads((ROOT / "results/ranking.json").read_text())
        a, b = r["top"][:2]
        tex = lambda s, c=IVORY, k=1.0: MathTex(s, color=c).scale(k)
        eq = MathTex(r"P(E\mid\text{record})", r"\;\propto\;", r"\pi(E)", r"\;P(\text{year}\mid E)", r"\;P(\text{month}\mid E)", color=IVORY)
        eq.scale_to_fit_width(7.4).move_to(UP * 3.1)
        self.play(FadeIn(eq[:2]), run_time=1.0)
        self.play(LaggedStart(*[FadeIn(p, shift=UP * 0.12) for p in eq[2:]], lag_ratio=0.45), run_time=1.8)
        heads = VGroup(*[Tex(t, color=DIM).scale(0.75) for t in ("before reading", "year fits", "month fits")])
        rows = VGroup()
        xs = (-1.15, 1.15, 3.05)
        for h, x in zip(heads, xs):
            h.move_to([x, 1.75, 0]).align_to(heads[0], UP)
        for c, y, colour in ((a, 0.85, GOLD), (b, -0.25, IVORY)):
            name = tex(c["date"].split()[0], colour, 1.25).move_to([-3.3, y, 0])
            vals = [tex(num(v), colour, 1.0).move_to([x, y, 0]) for v, x in zip((c["prior"], c["p_year"], c["p_month"]), xs)]
            times = [tex(r"\times", DIM, 0.8).move_to([(xs[i] + xs[i + 1]) / 2, y, 0]) for i in (0, 1)]
            rows.add(VGroup(name, *vals, *times))
        self.play(FadeIn(heads), FadeIn(rows[0]), run_time=1.0)
        self.play(FadeIn(rows[1]), run_time=0.9)
        self.wait(1.5)
        ratio = r["odds_first_to_second"]
        odds = tex(rf"{a['date'].split()[0]} : {b['date'].split()[0]} \;=\; {ratio:.1f} : 1", GOLD, 1.25).move_to(DOWN * 1.75)
        self.play(FadeIn(odds, shift=UP * 0.15), run_time=0.9)
        self.wait(2.6)
