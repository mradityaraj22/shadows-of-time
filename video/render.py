"""Draw the film frame by frame: python video/render.py START END OUT.mp4 (seconds), or `frame T OUT.png`."""
import json
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import cairo
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageFilter

ROOT = Path(__file__).resolve().parents[1]
W, H, FPS = 1080, 1920, 30
IVORY, GOLD, DIM, BG = (239, 230, 210), (212, 166, 74), (142, 134, 114), (7, 7, 9)
D = dict(np.load(ROOT / "video/build/data.npz"))
R = json.loads((ROOT / "results/ranking.json").read_text())
N = json.loads((ROOT / "results/numbers.json").read_text())
FIRST, SECOND = R["top"][:2]
LAT, LON = 15.92, 75.68
DURATION = 84.0

# (start, end, text). One list drives the captions, the script file and the voice timing.
CAPTIONS = [
    (0.8, 4.3, "Fourteen hundred years ago,\na king gave away a village."),
    (4.6, 8.2, "His reason, cut into copper:\n*an eclipse of the Sun.*"),
    (8.6, 11.8, "The record gives a year,\na month and a city."),
    (12.0, 14.0, "In 1877 an editor\nadded a footnote:"),
    (14.2, 17.6, "*“The computation of this eclipse\nwould be interesting.”*"),
    (18.0, 21.8, "Scholars never fully agreed.\nSo I went looking."),
    (22.3, 27.3, f"{N['NCand']} solar eclipses,\na century on either side."),
    (27.6, 31.0, "Only two\ncame close."),
    (31.6, 34.3, f"{N['Second']}.\nThe year is right."),
    (34.6, 38.0, "But over the king’s city\n*it was night.*"),
    (38.6, 41.0, f"{N['First']}."),
    (41.2, 45.6, f"Near noon, the Moon covered\n*{round(100 * float(N['FirstMag']))}% of the Sun* over his city."),
    (45.9, 48.4, "But the year is wrong.\nBy one."),
    (48.9, 51.2, "So where is the mistake?"),
    (51.4, 54.6, "A wrong year? Or an eclipse\nthat nobody there could see?"),
    (55.2, 59.0, "In 1896 a scholar counted\nhow often such records are wrong."),
    (59.3, 64.0, f"613 came out {float(N['Odds']):.1f} times\nlikelier than 612."),
    (64.6, 69.2, f"The best answer: *{N['First']}.*\n{N['FirstP']} sure."),
    (69.5, 73.4, "Not proof. The best answer,\nand how far to trust it."),
    (74.0, 78.4, "Perhaps the king looked up that day.\nI cannot be sure."),
]
CLIPS = [
    (18.0, 22.0, "YOUR CLIP 1", "Desk at night, laptop light on your face.\nYou open the old page."),
    (48.6, 54.9, "YOUR CLIP 2", "You look away from the screen, thinking.\nTwo dates on paper: 612 and 613."),
    (73.8, 78.8, "YOUR CLIP 3", "At the window or on the roof,\nyou look up at the sky."),
]


def ease(x):
    x = np.clip(x, 0, 1)
    return x * x * (3 - 2 * x)


def fade(t, a, b, d=0.6):
    return float(ease((t - a) / d) * ease((b - t) / d))


@lru_cache(None)
def font(size, style="Medium"):
    return ImageFont.truetype(str(ROOT / f"video/assets/EBGaramond-{style}.otf"), size)


@lru_cache(None)
def words(text, size, colour, style="Medium", spacing=1.22, shadow=True):
    """Centred text as RGBA. *Starred* parts are gold italic."""
    lines, on = [], False
    for line in text.split("\n"):
        parts = []
        for i, p in enumerate(line.split("*")):
            if i:
                on = not on
            if p:
                parts.append((p, on))
        lines.append(parts)
    f, g = font(size, style), font(size, "Italic")
    wide = [sum((g if o else f).getlength(p) for p, o in ps) for ps in lines]
    step = int(size * spacing)
    im = Image.new("RGBA", (int(max(wide)) + 80, step * len(lines) + 80), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    for k, ps in enumerate(lines):
        x = (im.width - wide[k]) / 2
        for p, o in ps:
            dr.text((x, 40 + k * step), p, font=g if o else f, fill=(GOLD if o else colour) + (255,))
            x += (g if o else f).getlength(p)
    if shadow:
        a = im.split()[3].filter(ImageFilter.GaussianBlur(14))
        back = Image.new("RGBA", im.size, (0, 0, 0, 0))
        back.putalpha(a.point(lambda v: min(255, int(v * 1.6))))
        im = Image.alpha_composite(back, im)
    return im


def put(img, layer, cx, cy, alpha=1.0):
    if alpha <= 0.003:
        return
    if alpha < 1:
        layer = layer.copy()
        layer.putalpha(layer.split()[3].point(lambda v: int(v * alpha)))
    img.paste(layer, (int(cx - layer.width / 2), int(cy - layer.height / 2)), layer)


# ---------- globe ----------
@lru_cache(None)
def texture():
    w, h = 4096, 2048
    land, edge = Image.new("L", (w, h), 0), Image.new("L", (w, h), 0)
    a, b = ImageDraw.Draw(land), ImageDraw.Draw(edge)
    for f in json.loads((ROOT / "data/map/ne_50m_land.geojson").read_text())["features"]:
        g = f["geometry"]
        for poly in ([g["coordinates"]] if g["type"] == "Polygon" else g["coordinates"]):
            xy = [((p[0] + 180) / 360 * w, (90 - p[1]) / 180 * h) for p in poly[0]]
            a.polygon(xy, fill=255)
            b.line(xy, fill=255, width=2)
    return np.asarray(land, np.float32) / 255, np.asarray(edge.filter(ImageFilter.GaussianBlur(0.8)), np.float32) / 255


def globe(lat0, lon0, rad, cx, cy, sun=None, shade=None):
    """Orthographic Earth on a black frame. sun = (lat, lon) lights it; shade = grid of eclipse magnitude."""
    y, x = np.mgrid[0:H, 0:W].astype(np.float32)
    x, y = (x - cx) / rad, (cy - y) / rad
    rho = np.sqrt(x * x + y * y)
    inside = rho < 1
    z = np.sqrt(np.clip(1 - rho**2, 0, 1))
    p0, l0 = np.radians(lat0), np.radians(lon0)
    slat = np.clip(z * np.sin(p0) + y * np.cos(p0), -1, 1)
    lat = np.arcsin(slat)
    lon = l0 + np.arctan2(x, z * np.cos(p0) - y * np.sin(p0))
    land, edge = texture()
    j = ((np.degrees(lon) + 180) % 360 / 360 * land.shape[1]).astype(int) % land.shape[1]
    i = np.clip((90 - np.degrees(lat)) / 180 * land.shape[0], 0, land.shape[0] - 1).astype(int)
    light = 0.62
    if sun is not None:
        sl, so = np.radians(sun[0]), np.radians(sun[1])
        mu = slat * np.sin(sl) + np.cos(lat) * np.cos(sl) * np.cos(lon - so)
        light = 0.13 + 0.87 * np.clip((mu + 0.06) / 0.30, 0, 1)
    if shade is not None:
        gi, gj = (np.degrees(lat) + 90) / 3, (np.degrees(lon) + 180) % 360 / 3
        a, b = np.clip(gi.astype(int), 0, 59), gj.astype(int) % 120
        u, v = gi - a, gj - b
        s = (1 - u) * ((1 - v) * shade[a, b] + v * shade[a, b + 1]) + u * ((1 - v) * shade[a + 1, b] + v * shade[a + 1, b + 1])
        light = light * (1 - 0.90 * s**1.15)
    base = np.array([21, 27, 38])[None, None] * (1 - land[i, j, None]) + np.array([96, 84, 62])[None, None] * land[i, j, None]
    base = base + edge[i, j, None] * np.array([52, 40, 16])
    limb = np.clip(z * 2.2, 0, 1) ** 0.6
    out = np.zeros((H, W, 3), np.float32)
    lit = np.broadcast_to(np.asarray(light, np.float32), rho.shape)
    out[inside] = (base * (lit * limb)[..., None])[inside]
    halo = np.exp(-np.clip(rho - 1, 0, None) * 26) * (~inside) * 0.22
    out += halo[..., None] * np.array([150, 160, 190])
    return out


def project(lat, lon, lat0, lon0, rad, cx, cy):
    la, lo, p0, l0 = np.radians(lat), np.radians(lon), np.radians(lat0), np.radians(lon0)
    c = np.sin(p0) * np.sin(la) + np.cos(p0) * np.cos(la) * np.cos(lo - l0)
    return cx + rad * np.cos(la) * np.sin(lo - l0), cy - rad * (np.cos(p0) * np.sin(la) - np.sin(p0) * np.cos(la) * np.cos(lo - l0)), c > 0.02


class Pen:
    """Cairo drawing on top of a float image."""

    def __init__(self):
        self.s = cairo.ImageSurface(cairo.FORMAT_ARGB32, W, H)
        self.c = cairo.Context(self.s)
        self.c.set_line_cap(cairo.LINE_CAP_ROUND)
        self.c.set_line_join(cairo.LINE_JOIN_ROUND)

    def line(self, x, y, ok, colour, alpha, width):
        self.c.set_source_rgba(*(v / 255 for v in colour), alpha)
        self.c.set_line_width(width)
        down = False
        for a, b, k in zip(x, y, ok):
            if not k:
                down = False
            elif down:
                self.c.line_to(a, b)
            else:
                self.c.move_to(a, b)
                down = True
        self.c.stroke()

    def dot(self, x, y, r, colour, alpha=1.0, ring=False):
        self.c.set_source_rgba(*(v / 255 for v in colour), alpha)
        self.c.arc(x, y, r, 0, 2 * np.pi)
        if ring:
            self.c.set_line_width(3)
            self.c.stroke()
        else:
            self.c.fill()

    def rect(self, x, y, w, h, colour, alpha=1.0):
        self.c.set_source_rgba(*(v / 255 for v in colour), alpha)
        self.c.rectangle(x, y, w, h)
        self.c.fill()

    def on(self, img, alpha=1.0):
        a = np.ndarray((H, W, 4), np.uint8, self.s.get_data()).astype(np.float32)
        k = a[..., 3:4] / 255 * alpha
        return img * (1 - k) + a[..., 2::-1] * alpha


def blank():
    return np.zeros((H, W, 3), np.float32) + np.array(BG, np.float32)


def as_image(a):
    return Image.fromarray(np.clip(a, 0, 255).astype(np.uint8))


# ---------- scenes: each returns an RGB PIL image ----------
@lru_cache(None)
def plate_layer():
    p = np.asarray(Image.open(ROOT / "video/assets/plate_1877.png").convert("L").filter(ImageFilter.GaussianBlur(0.8)), np.float32) / 255
    return p


def plate(t):
    """The 1877 facsimile of the last plate, lit by a moving light."""
    p = plate_layer()
    zoom = 1.32 + 0.012 * t
    h, w = int(H * 0.40), W
    ph, pw = p.shape
    x0 = 60 + 95 * t
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    sx = (x0 + xx / zoom * 1.0).astype(int)
    sy = ((yy - h / 2) / zoom * 1.0 + ph / 2 + 4).astype(int)
    ok = (sx >= 0) & (sx < pw) & (sy >= 6) & (sy < ph - 6)
    v = np.where(ok, p[np.clip(sy, 0, ph - 1), np.clip(sx, 0, pw - 1)], 0)
    lx = -250 + 330 * t
    glow = np.exp(-((xx - lx) ** 2) / (2 * 330**2)) + 0.20 * ease(t / 3)
    metal = np.array([46, 27, 14]) * (0.45 + 0.55 * np.clip(glow, 0, 1))[..., None] * ok[..., None]
    a = blank()
    y0 = int(H * 0.21)
    edge = np.clip(np.minimum(yy, h - yy) / 140, 0, 1)[..., None]
    a[y0:y0 + h] = a[y0:y0 + h] * (1 - edge) + edge * (metal + v[..., None] * np.array([238, 190, 96]) * np.clip(glow, 0, 1.1)[..., None])
    img = as_image(a)
    put(img, words("Copper plate of Pulakeshin II. Facsimile, 1877", 32, DIM, "Regular"), W / 2, 1200, 0.9 * fade(t, 1.5, 8.2))
    return img


@lru_cache(None)
def page():
    p = Image.open(ROOT / "video/assets/translation_1877.png").convert("L")
    p = p.resize((900, int(p.height * 900 / p.width)), Image.LANCZOS)
    a = np.asarray(p, np.float32) / 255
    return np.array([24, 21, 17]) + (1 - np.clip((a - 0.25) / 0.6, 0, 1))[..., None] * (np.array(IVORY) - np.array([24, 21, 17]))


# Gold underlines on the page: (start time, x0, x1, y) in page pixels, set from the scan.
MARKS = [(8.8, 635, 878, 43), (9.0, 20, 302, 92), (9.7, 730, 880, 241), (9.8, 20, 108, 290), (10.4, 695, 886, 634), (10.5, 22, 360, 684), (11.1, 490, 862, 292)]


def translation(t):
    a = blank()
    p = page()
    x0, y0 = 90, 330 + int(-8 * (t - 8.4))
    a[y0:y0 + p.shape[0], x0:x0 + p.shape[1]] = p
    pen = Pen()
    for s, u, v, y in MARKS:
        k = float(ease((t - s) / 0.6))
        if k > 0:
            pen.rect(x0 + u, y0 + y + 6, (v - u) * k, 4, GOLD, 0.95)
    img = as_image(pen.on(a))
    put(img, words("J. F. Fleet, Indian Antiquary VI, page 74 (1877)", 32, DIM, "Regular"), W / 2, y0 + p.shape[0] + 45)
    return img


@lru_cache(None)
def stars():
    rng = np.random.default_rng(7)
    a = np.zeros((H, W), np.float32)
    for x, y, b in zip(rng.integers(0, W, 420), rng.integers(0, H, 420), rng.random(420) ** 3):
        a[y, x] = 40 + 150 * b
    return np.asarray(Image.fromarray(a.astype(np.uint8)).filter(ImageFilter.GaussianBlur(0.7)), np.float32)[..., None] * np.array([1, 0.96, 0.88]) * 1.6


def footnote(t):
    img = as_image(blank() + stars() * 0.35 * ease((t - 12) / 2))
    scan = np.asarray(Image.open(ROOT / "video/assets/footnote_1877.png").convert("L")).copy()
    scan[:32, 300:] = scan[112:, 200:] = 255      # parts of the neighbouring notes
    scan = np.asarray(Image.fromarray(scan[18:123]).resize((960, 60), Image.LANCZOS), np.float32) / 255
    ink = Image.new("RGBA", (960, 60), IVORY + (0,))
    ink.putalpha(Image.fromarray((np.clip((0.75 - scan) / 0.5, 0, 1) * 255).astype(np.uint8)))
    put(img, ink, W / 2, 1010, 0.8 * float(ease((t - 14.6) / 0.8)))
    put(img, words("The note as printed. Indian Antiquary VI, page 74", 32, DIM, "Regular"), W / 2, 1090, float(ease((t - 14.8) / 0.8)))
    return img


def search(t):
    u = t - 22.0
    lat0, lon0, rad, cx, cy = 14, 20 + 7.5 * u, 455, W / 2, 700
    a = blank() + stars() * 0.5
    a = np.maximum(a, globe(lat0, lon0, rad, cx, cy))
    k = np.clip(u / 5.2, 0, 1)
    order = np.argsort(D["years"])
    n = int(len(order) * k)
    gone = float(ease((u - 5.4) / 1.2))
    pen = Pen()
    near = {int(np.abs(D["years"] - float(c["tt"] - 1721057.5) / 365.25).argmin()): c for c in (FIRST, SECOND)}
    for q, i in enumerate(order[:n]):
        x, y, ok = project(*D["lines"][i], lat0, lon0, rad, cx, cy)
        fresh = np.clip(1 - (n - q) / 14, 0, 1) if k < 1 else 0
        if i in near:
            pen.line(x, y, ok, GOLD, 0.35 + 0.65 * gone, 2 + 3 * gone)
        else:
            pen.line(x, y, ok, GOLD, (0.20 + 0.7 * fresh) * (1 - 0.93 * gone), 1.6 + 2 * fresh)
    img = as_image(pen.on(a))
    yrs = np.sort(D["all_years"])
    m = int(np.clip(round(len(yrs) * k), 1, len(yrs)))
    put(img, words(f"{int(yrs[m - 1])} CE", 54, IVORY, "Regular"), W / 2, 1218, (1 - gone) * ease(u / 0.6))
    put(img, words(f"{len(D['years'])} central shadow paths drawn, of {len(yrs)} eclipses", 30, DIM, "Regular"), W / 2, 1275, (1 - gone) * ease(u / 0.6))
    put(img, words(f"{FIRST['date'].split()[0]}  and  {SECOND['date'].split()[0]}", 60, GOLD, "Regular"), W / 2, 1225, gone)
    return img


def at(t_grid, values, s):
    return np.array([np.interp(s, t_grid, v) for v in np.atleast_2d(values)])


def shadow_run(tag, t, a0, a1, view, rad, name):
    """The Moon's shadow crossing the Earth, from the engine's own numbers."""
    f = float(np.clip((t - a0) / (a1 - a0), 0, 1))
    tg = D[f"{tag}_t"]
    s = tg[0] * 0.72 + f * (tg[-1] - tg[0]) * 0.72
    q = np.interp(s, tg, np.arange(len(tg)))
    i = min(int(q), len(tg) - 2)
    shade = D[f"{tag}_shadow"][..., i] * (1 - (q - i)) + D[f"{tag}_shadow"][..., i + 1] * (q - i)
    so = np.degrees(np.unwrap(np.radians(D[f"{tag}_sun"][1])))
    sun = (np.interp(s, tg, D[f"{tag}_sun"][0]), np.interp(s, tg, so))
    lat0, lon0 = view(f)
    cx, cy = W / 2, 700
    a = np.maximum(blank() + stars() * 0.5, globe(lat0, lon0, rad(f), cx, cy, sun, shade))
    pen = Pen()
    pt = D[f"{tag}_path_t"]
    done = pt <= s
    x, y, ok = project(*D[f"{tag}_path"], lat0, lon0, rad(f), cx, cy)
    pen.line(x, y, ok, GOLD, 0.20, 2)
    pen.line(x[done], y[done], ok[done], GOLD, 0.95, 4.5)
    if done.any() and not done.all():
        j = int(done.sum()) - 1
        if ok[j]:
            for r, al in ((26, 0.12), (15, 0.25), (7, 1.0)):
                pen.dot(x[j], y[j], r, GOLD, al)
    bx, by, bo = project(np.array(LAT), np.array(LON), lat0, lon0, rad(f), cx, cy)
    if bo:
        pen.dot(bx, by, 7, IVORY)
        pen.dot(bx, by, 17 + 3 * np.sin(5 * t), IVORY, 0.75, ring=True)
    img = as_image(pen.on(a))
    if bo:
        put(img, words("Badami", 40, IVORY, "Regular"), bx + 20, by + 48)
    return img


def night(t):
    return shadow_run("second", t, 31.2, 38.3, lambda f: (24 + 4 * f, -45 + 75 * float(ease(f))), lambda f: 455, "612")


def day(t):
    return shadow_run("first", t, 38.3, 42.3, lambda f: (16, 60 + 14 * f), lambda f: 455 + 420 * float(ease(f)), "613")


def sun_view(t):
    """The Sun from Badami on 23 July 613, from the engine. The size and path of the Moon are to scale."""
    f = float(np.clip((t - 42.0) / 6.6, 0, 1))
    s = -0.060 + 0.076 * f if f < 1 else 0.016
    # Slow down near the maximum.
    peak = D["first_sky_t"][np.hypot(*D["first_sky"][:2]).argmin()]
    s = peak - 0.052 * (1 - ease(min(f / 0.62, 1))) + 0.010 * float(ease((f - 0.75) / 0.6))
    x, y, k, alt = (float(np.interp(s, D["first_sky_t"], v)) for v in D["first_sky"])
    cx, cy, rad = W / 2, 690, 235
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    u, v = (xx - cx) / rad, (cy - yy) / rad
    r = np.sqrt(u * u + v * v)
    moon = np.sqrt((u - x) ** 2 + (v - y) ** 2)
    edge = lambda d: np.clip(d * rad + 0.5, 0, 1)
    disc = edge(1 - r) * (1 - edge(k - moon)) * (0.70 + 0.30 * np.sqrt(np.clip(1 - r * r, 0, 1)))
    d = np.hypot(x, y)
    mag = np.clip((1 + k - d) / 2, 0, 1)
    lit = max(1 - mag, 0.0)
    glow = (0.10 + 0.55 * lit**0.6) * np.exp(-np.clip(r - 1, 0, None) * 2.6)
    wide = Image.fromarray((disc * 255).astype(np.uint8)).resize((W // 6, H // 6), Image.BILINEAR).filter(ImageFilter.GaussianBlur(9)).resize((W, H), Image.BILINEAR)
    bloom = np.asarray(wide, np.float32) / 255
    a = blank() + stars() * float(ease((mag - 0.85) / 0.12)) * 0.6
    a += (glow * (1 - edge(k - moon)) * 0.55 + bloom * 0.9)[..., None] * np.array([190, 128, 48])
    a = a * (1 - disc[..., None]) + disc[..., None] * np.array([255, 226, 160])
    img = as_image(a)
    put(img, words(f"covered: {100 * min(mag, 1):.0f}%", 58, IVORY, "Regular"), W / 2, 1105)
    put(img, words("The Sun from Badami, calculated", 32, DIM, "Regular"), W / 2, 1180)
    return img


def slot(t, a, b, name, hint):
    base = blank() + stars() * 0.45
    pen = Pen()
    x, y, w, h = 150, 330, W - 300, 800
    pen.c.set_line_width(3)
    pen.c.set_source_rgba(*(v / 255 for v in GOLD), 0.9)
    for px, py, sx, sy in ((x, y, 1, 1), (x + w, y, -1, 1), (x, y + h, 1, -1), (x + w, y + h, -1, -1)):
        pen.c.move_to(px + 90 * sx, py)
        pen.c.line_to(px, py)
        pen.c.line_to(px, py + 90 * sy)
    pen.c.stroke()
    img = as_image(pen.on(base))
    put(img, words(name, 72, GOLD, "Regular"), W / 2, 650)
    put(img, words(hint, 40, DIM, "Regular"), W / 2, 780)
    put(img, words(f"{b - a:.0f} seconds. Space for your video", 32, DIM, "Regular"), W / 2, 890)
    return img


@lru_cache(4)
def eq_frames():
    raw = subprocess.run(["ffmpeg", "-loglevel", "error", "-i", str(ROOT / "video/build/equation.mp4"), "-f", "rawvideo", "-pix_fmt", "rgb24", "-"],
                         capture_output=True, check=True).stdout
    return np.frombuffer(raw, np.uint8).reshape(-1, H, W, 3)


def equation(t):
    f = eq_frames()
    i = int(np.clip((t - 54.9) * FPS, 0, len(f) - 1))
    # Move the maths up to leave room for the captions.
    a = np.roll(f[i].astype(np.float32), -180, axis=0)
    return as_image(np.maximum(blank(), a))


def answer(t):
    u = t - 64.2
    a = blank() + stars() * 0.35
    pen = Pen()
    rows = [(N["First"], FIRST["posterior"], GOLD), ("No eclipse fits", R["none"], DIM), (N["Second"], SECOND["posterior"], IVORY), (f"All {R['candidates'] - 2} others", R["others"], DIM)]
    rows.sort(key=lambda r: -r[1])
    x0, w, y0, gap = 110, 860, 440, 175
    grow = [float(ease((u - 0.3 - 0.45 * i) / 1.3)) for i in range(4)]
    for i, (name, p, c) in enumerate(rows):
        y = y0 + gap * i
        pen.rect(x0, y, w, 16, (40, 38, 36))
        pen.rect(x0, y, w * p * grow[i], 16, c)
    img = as_image(pen.on(a))
    dr = ImageDraw.Draw(img)
    for i, (name, p, c) in enumerate(rows):
        if grow[i] <= 0:
            continue
        y = y0 + gap * i
        dr.text((x0, y - 78), name, font=font(52, "Regular"), fill=c)
        s = f"{100 * p * grow[i]:.0f}%"
        dr.text((x0 + w - font(60).getlength(s), y - 86), s, font=font(60), fill=c)
    put(img, words("leading, but open", 44, GOLD, "Italic"), W / 2, 1170, float(ease((u - 5.3) / 0.8)))
    return img


def end(t):
    u = t - 78.8
    img = as_image(blank() + stars() * 0.5)
    k = float(ease(u / 1.0))
    put(img, words("SHADOWS OF TIME", 92, IVORY, "Regular"), W / 2, 760, k)
    put(img, words("ETERNITY  ·  Investigation 001", 44, GOLD, "Regular"), W / 2, 875, k)
    put(img, words("Aditya Raj\nIndependent student project\nPreprint, not peer reviewed", 38, DIM, "Regular"), W / 2, 1040, float(ease((u - 0.7) / 1.0)))
    return img


SCENES = [(0, 8.4, plate), (8.4, 12.0, translation), (12.0, 18.0, footnote), (18.0, 22.0, None), (22.0, 31.2, search), (31.2, 38.3, night), (38.3, 42.0, day),
          (42.0, 48.6, sun_view), (48.6, 54.9, None), (54.9, 64.2, equation), (64.2, 73.8, answer), (73.8, 78.8, None), (78.8, 84.0, end)]


@lru_cache(None)
def vignette():
    y, x = np.mgrid[0:H, 0:W]
    r = np.hypot((x - W / 2) / W, (y - H / 2) / H)
    return np.clip(1.12 - 0.75 * r**2 * 1.6, 0.4, 1)[..., None].astype(np.float32)


def frame(t, i=0):
    for a, b, f in SCENES:
        if a <= t < b or (b == DURATION and t >= b):
            img = f(t) if f else slot(t, *next(c for c in CLIPS if c[0] == a))
            dim = fade(t, a, b + (1 if b == DURATION else 0), 0.35)
            break
    if t > DURATION - 1:
        dim = min(dim, float(ease((DURATION - t) / 0.9)))
    x = np.asarray(img, np.float32) * dim
    x = np.asarray(as_image(x * vignette()))
    img = Image.fromarray(x)
    for a, b, text in CAPTIONS:
        if a <= t <= b:
            big = 14.2 <= a < 14.3
            put(img, words(text, 70 if big else 62, IVORY), W / 2, 800 if 12 <= a < 18 else 1400, fade(t, a, b, 0.35))
    x = np.asarray(img, np.float32)
    g = np.random.default_rng(i).normal(0, 2.2, (H // 2, W // 2)).repeat(2, 0).repeat(2, 1)[..., None]
    return np.clip(x + g, 0, 255).astype(np.uint8)


def main():
    if sys.argv[1] == "frame":
        ts = [float(v) for v in sys.argv[2].split(",")]
        ims = [Image.fromarray(frame(t)).resize((W // 3, H // 3), Image.LANCZOS) for t in ts]
        sheet = Image.new("RGB", (len(ims) * (W // 3), H // 3))
        for i, im in enumerate(ims):
            sheet.paste(im, (i * (W // 3), 0))
        return sheet.save(sys.argv[3])
    a, b = float(sys.argv[1]), float(sys.argv[2])
    p = subprocess.Popen(["ffmpeg", "-y", "-loglevel", "error", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS), "-i", "-", "-c:v", "libx264",
                          "-crf", "16", "-preset", "fast", "-pix_fmt", "yuv420p", sys.argv[3]], stdin=subprocess.PIPE)
    for i in range(round(a * FPS), round(b * FPS)):
        p.stdin.write(frame(i / FPS, i).tobytes())
    p.stdin.close()
    sys.exit(p.wait())


if __name__ == "__main__":
    main()
