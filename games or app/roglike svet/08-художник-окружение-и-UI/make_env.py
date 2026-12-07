#!/usr/bin/env python3
"""Светлячок · роль 8 · окружение и иконки.
Выход: bg_glade/swamp/ruins.png (бесшовные 512x512, показ 256 при 2x), env.png (иконки 80x80 + декор 96x96), env.json,
отчёт контраста env_report.txt. Запуск: python3 make_env.py"""
import json, math, os, random
import numpy as np
from PIL import Image, ImageDraw
from playwright.sync_api import sync_playwright

OUT = os.path.dirname(os.path.abspath(__file__)); os.makedirs(f"{OUT}/svg_env", exist_ok=True)
C, D = "#efe6cf", "#a99d82"   # глиф иконки: основной тёплый / тень

# ---------------- фоны ----------------
N = 512
def pn(cut, seed, beta=1.4):
    F = np.fft.fft2(np.random.default_rng(seed).standard_normal((N, N)))
    f = np.sqrt(np.fft.fftfreq(N)[:, None]**2 * N**2 + np.fft.fftfreq(N)[None, :]**2 * N**2); f[0, 0] = 1
    a = 1 / f**beta; a[f > cut] = 0; a[0, 0] = 0
    x = np.real(np.fft.ifft2(F * a)); return x / np.abs(x).max()

def wrapped(draw, fn):  # рисуем со сдвигами ±N, чтобы тайл был бесшовным
    for dx in (-N, 0, N):
        for dy in (-N, 0, N): fn(draw, dx, dy)

def finish(base, name):
    im = Image.fromarray(np.clip(base, 0, 255).astype("uint8"), "RGB"); return im

def tile_glade(rng):
    b = np.zeros((N, N, 3)) + (13, 20, 25)
    b += pn(5, 1)[..., None] * (4, 6, 5) + pn(60, 2, .6)[..., None] * (2, 2, 2)
    im = finish(b, "g"); d = ImageDraw.Draw(im, "RGBA")
    for _ in range(260):   # тёмные кочки
        x, y, r = rng.uniform(0, N), rng.uniform(0, N), rng.uniform(10, 26)
        wrapped(d, lambda d, dx, dy: d.ellipse([x+dx-r, y+dy-r*.6, x+dx+r, y+dy+r*.6], fill=(8, 13, 17, 40)))
    for _ in range(1700):  # травинки
        x, y, l = rng.uniform(0, N), rng.uniform(0, N), rng.uniform(6, 13); a = math.radians(-90 + rng.uniform(-28, 28))
        col = (rng.randint(26, 40), rng.randint(46, 64), rng.randint(46, 58), rng.randint(110, 190))
        wrapped(d, lambda d, dx, dy: d.line([x+dx, y+dy, x+dx+math.cos(a)*l, y+dy+math.sin(a)*l], fill=col, width=2))
    return im

def tile_swamp(rng):
    b = np.zeros((N, N, 3)) + (14, 23, 20)
    w = pn(4, 3); mud = pn(14, 4, 1.0)
    b += mud[..., None] * (4, 6, 4)
    water = np.clip((-w - .12) * 6, 0, 1)[..., None]; b = b * (1 - water) + np.array((9, 17, 16)) * water
    rim = np.exp(-((w + .12) / .05)**2)[..., None]; b += rim * (9, 14, 10)
    im = finish(b, "s"); d = ImageDraw.Draw(im, "RGBA")
    for _ in range(70):    # круги на воде
        x, y, r = rng.uniform(0, N), rng.uniform(0, N), rng.uniform(8, 20)
        wrapped(d, lambda d, dx, dy: d.ellipse([x+dx-r, y+dy-r*.45, x+dx+r, y+dy+r*.45], outline=(54, 78, 66, 60), width=2))
    for _ in range(900):   # осока
        x, y, l = rng.uniform(0, N), rng.uniform(0, N), rng.uniform(6, 14); a = math.radians(-90 + rng.uniform(-20, 20))
        col = (rng.randint(24, 36), rng.randint(40, 54), rng.randint(28, 38), 150)
        wrapped(d, lambda d, dx, dy: d.line([x+dx, y+dy, x+dx+math.cos(a)*l, y+dy+math.sin(a)*l], fill=col, width=2))
    return im

def tile_ruins(rng):
    b = np.zeros((N, N, 3)) + (22, 20, 30)
    b += pn(8, 5)[..., None] * (4, 4, 5) + pn(70, 6, .5)[..., None] * (2, 2, 3)
    im = finish(b, "r"); d = ImageDraw.Draw(im, "RGBA"); y = 0
    for row in range(4):   # плиты четырьмя рядами, швы бесшовные по краям
        h = 128; cuts = sorted(rng.sample(range(40, N - 40, 8), 4)); xs = [0] + cuts + [N]
        for i in range(len(xs) - 1):
            sh = rng.randint(-5, 4)
            d.rectangle([xs[i], y, xs[i+1], y+h], fill=(22+sh, 20+sh, 30+sh+1, 120), outline=(10, 9, 15, 255), width=3)
        y += h
    for _ in range(26):    # трещины
        x, y0 = rng.uniform(0, N), rng.uniform(0, N); pts = [(x, y0)]
        for _ in range(5):
            x += rng.uniform(-14, 14); y0 += rng.uniform(4, 16); pts.append((x, y0))
        wrapped(d, lambda d, dx, dy: d.line([(px+dx, py+dy) for px, py in pts], fill=(11, 10, 17, 230), width=2))
    for _ in range(180):   # мох
        x, y0, r = rng.uniform(0, N), rng.uniform(0, N), rng.uniform(2, 6)
        wrapped(d, lambda d, dx, dy: d.ellipse([x+dx-r, y0+dy-r*.7, x+dx+r, y0+dy+r*.7], fill=(32, 46, 32, 90)))
    return im

tiles = {}
for name, fn in (("glade", tile_glade), ("swamp", tile_swamp), ("ruins", tile_ruins)):
    tiles[name] = fn(random.Random(hash(name) % 1000 + 11 if False else {"glade": 1, "swamp": 2, "ruins": 3}[name]))
    tiles[name].save(f"{OUT}/bg_{name}.png")

# ---------------- SVG: иконки и декор ----------------
def svg(w, inner): return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{w}" viewBox="{-w/2} {-w/2} {w} {w}">{inner}</svg>'
def star(cx, cy, s, fill=C, op=1):
    return (f'<path transform="translate({cx} {cy}) scale({s})" d="M0,-30 L6,-6 L30,0 L6,6 L0,30 L-6,6 L-30,0 L-6,-6Z" fill="{fill}" fill-opacity="{op}"/>')
def drop(s=1, fill=C):
    return f'<path transform="scale({s})" d="M0,-28 C14,-8 20,2 20,12 a20,20 0 0 1 -40,0 C-20,2 -14,-8 0,-28Z" fill="{fill}"/>'
def cir(x, y, r, fill=C, op=1): return f'<circle cx="{x}" cy="{y}" r="{r}" fill="{fill}" fill-opacity="{op}"/>'
def ln(x1, y1, x2, y2, w=4, col=C, op=1): return f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" stroke="{col}" stroke-width="{w}" stroke-linecap="round" stroke-opacity="{op}"/>'

ICONS = {
 "beam": cir(-24, 16, 7) + f'<polygon points="-18,12 26,-22 30,-18 -14,19" fill="{C}"/>' + star(30, -26, .35) + ln(-14, 24, 20, -4, 2, D),
 "swarm": f'<circle r="24" fill="none" stroke="{D}" stroke-width="2"/>' + cir(0, 0, 6) + "".join(cir(24*math.cos(math.radians(a)), 24*math.sin(math.radians(a)), 5) for a in (20, 140, 260)),
 "flash": cir(0, 0, 8) + f'<circle r="19" fill="none" stroke="{C}" stroke-width="3" stroke-opacity=".8"/>' + "".join(ln(26*math.cos(math.radians(a)), 26*math.sin(math.radians(a)), 34*math.cos(math.radians(a)), 34*math.sin(math.radians(a))) for a in range(0, 360, 45)),
 "trail": "".join(cir(x, y, r, C, o) for x, y, r, o in ((-26, 18, 9, 1), (-10, 6, 8, .85), (6, -2, 7, .65), (20, -14, 5, .45), (30, -26, 3, .3))),
 "bright": star(0, 0, 1) + star(24, -24, .3) + star(-24, 24, .3, D),
 "wings": f'<ellipse cx="-14" cy="-6" rx="12" ry="22" transform="rotate(25 -14 -6)" fill="{C}"/><ellipse cx="14" cy="-6" rx="12" ry="22" transform="rotate(-25 14 -6)" fill="{C}"/><ellipse cx="0" cy="8" rx="4" ry="15" fill="{D}"/>',
 "rate": f'<circle cy="4" r="22" fill="none" stroke="{C}" stroke-width="4"/><rect x="-5" y="-32" width="10" height="7" fill="{C}"/>' + ln(0, 4, 0, -12) + ln(0, 4, 11, 11) + star(26, -22, .22),
 "magnet": f'<path d="M-18,-20 v24 a18,18 0 0 0 36,0 v-24" fill="none" stroke="{C}" stroke-width="12"/><rect x="-24" y="-32" width="12" height="12" fill="{D}"/><rect x="12" y="-32" width="12" height="12" fill="{D}"/>',
 "heart": f'<path d="M0,24 C-34,0 -26,-26 0,-12 C26,-26 34,0 0,24Z" fill="{C}"/>' + cir(-10, -10, 3, D),
 "cloak": f'<path d="M-22,-24 Q0,-32 22,-24 Q26,6 0,30 Q-26,6 -22,-24Z" fill="{C}"/>' + "".join(cir(x, y, 3, D) for x, y in ((-7, -10), (7, -6), (-2, 6), (9, 12), (-10, 14))),
 "dew": drop(1) + f'<ellipse cx="-7" cy="8" rx="3" ry="7" transform="rotate(20 -7 8)" fill="{D}"/>',
 "circle": f'<circle r="27" fill="none" stroke="{C}" stroke-width="4" stroke-dasharray="4 7"/><circle r="15" fill="none" stroke="{C}" stroke-width="3" stroke-opacity=".6"/>' + cir(0, 0, 5),
 "dust": star(-6, 4, .6) + star(18, -18, .3) + star(20, 20, .25, D) + star(-24, -20, .2, D),
 "heal": drop(1.1) + f'<rect x="-3" y="2" width="6" height="18" fill="{D}"/><rect x="-9" y="8" width="18" height="6" fill="{D}"/>',
 "comet": cir(14, -12, 12) + f'<path d="M8,-24 L-32,22 L22,-2Z" fill="{C}" fill-opacity=".55"/><path d="M14,-24 L-8,26 L26,2Z" fill="{C}" fill-opacity=".3"/>',
 "round": f'<circle r="24" fill="none" stroke="{D}" stroke-width="2"/>' + cir(0, 0, 5) + "".join(cir(24*math.cos(math.radians(a)), 24*math.sin(math.radians(a)), 5.5) for a in range(0, 360, 60)),
 "dawn": ln(-32, 14, 32, 14, 4) + f'<path d="M-16,14 A16,16 0 0 1 16,14Z" fill="{C}"/>' + "".join(ln(23*math.cos(math.radians(a)), 14 - 23*math.sin(math.radians(a)), 31*math.cos(math.radians(a)), 14 - 31*math.sin(math.radians(a)), 4) for a in (25, 55, 90, 125, 155)),
 "milky": f'<polygon points="-34,16 -24,26 34,-16 24,-26" fill="{C}" fill-opacity=".3"/>' + "".join(cir(x, y, r) for x, y, r in ((-20, 12, 3), (-6, 6, 2.5), (6, -4, 3.5), (18, -10, 2.5), (28, -20, 2))) + star(-12, -18, .22) + star(14, 16, .2),
}
ORDER_ICONS = ["beam", "swarm", "flash", "trail", "bright", "wings", "rate", "magnet", "heart", "cloak", "dew", "circle", "dust", "heal", "comet", "round", "dawn", "milky"]
assert set(ORDER_ICONS) == set(ICONS) and len(ICONS) == 18

def blades(cs, col, w=3): return "".join(f'<path d="{c}" fill="none" stroke="{col}" stroke-width="{w}" stroke-linecap="round"/>' for c in cs)
def blob(x, y, rx, ry, col, op=1, rot=0): return f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}" transform="rotate({rot} {x} {y})" fill="{col}" fill-opacity="{op}"/>'
def poly(pts, fill, stroke): return f'<polygon points="{pts}" fill="{fill}" stroke="{stroke}" stroke-width="2" stroke-linejoin="round"/>'
DECOR = {
 "g_tuft_a": blades(["M-10,12 Q-12,-6 -14,-20", "M-4,12 Q-4,-10 0,-26", "M3,12 Q6,-6 14,-20", "M10,12 Q14,0 20,-10"], "#2d4b43"),
 "g_tuft_b": blades(["M-8,10 Q-9,-2 -12,-12", "M0,10 Q1,-8 4,-18", "M8,10 Q10,0 16,-8"], "#26413a"),
 "g_pebbles": blob(-10, 4, 9, 6, "#2b303b") + blob(8, 8, 7, 5, "#2f3541") + blob(2, -6, 5, 4, "#272c37"),
 "g_flower": blades(["M0,16 Q2,2 0,-10"], "#2d4b43", 2) + "".join(blob(7*math.cos(a), -14 + 7*math.sin(a), 4, 4, "#6c6590", .85) for a in [i*math.tau/5 for i in range(5)]) + blob(0, -14, 3, 3, "#847a68"),
 "s_reeds": blades(["M-14,16 Q-16,-4 -18,-26", "M-5,16 Q-5,-8 -2,-30", "M5,16 Q8,-6 14,-26", "M14,16 Q18,0 24,-14"], "#2b4a37", 3) + blob(-2, -22, 3, 8, "#3a3226", 1, 8) + blob(14, -20, 3, 8, "#3a3226", 1, 14),
 "s_puddle": blob(0, 0, 32, 15, "#0d1917", .9) + f'<ellipse rx="32" ry="15" fill="none" stroke="#2c4339" stroke-width="2"/><ellipse rx="19" ry="8" fill="none" stroke="#344c42" stroke-width="2" stroke-opacity=".7"/>',
 "s_moss": blob(-8, 2, 16, 9, "#2b4430", .7) + blob(10, 6, 12, 7, "#2d4832", .6) + blob(0, -8, 9, 6, "#27402c", .7),
 "s_stick": f'<rect x="-30" y="-3" width="60" height="7" rx="3" transform="rotate(-18)" fill="#2d2b25"/>' + blob(14, -10, 3, 2, "#2b4430", .8),
 "r_crack": f'<polyline points="-30,-14 -16,-6 -8,-12 2,2 14,-2 22,12" fill="none" stroke="#0b0a12" stroke-width="3" stroke-linejoin="round"/><polyline points="2,2 6,16 -2,26" fill="none" stroke="#0b0a12" stroke-width="2"/>',
 "r_rubble": poly("-24,8 -14,-4 -4,6 -8,16 -22,16", "#2b283a", "#373348") + poly("2,10 10,-6 22,4 18,16", "#2d2a3d", "#393550") + poly("-6,-12 4,-20 10,-10 0,-6", "#27243a", "#34304a"),
 "r_moss": blob(-6, 2, 18, 8, "#2c4230", .7) + blob(12, 8, 10, 6, "#2f4633", .6) + blob(-14, -8, 8, 5, "#283e2c", .7),
 "r_slab": poly("-30,10 -20,-10 26,-10 34,10", "#262338", "#332f46") + f'<line x1="-4" y1="-10" x2="2" y2="10" stroke="#0e0d16" stroke-width="2"/>',
}
DEC_ORDER = list(DECOR)
frames, html = {}, []
for i, k in enumerate(ORDER_ICONS):
    x, y = (i % 12) * 80, (i // 12) * 80; frames[f"ic_{k}"] = dict(x=x, y=y, w=80, h=80)
    html.append(f'<div style="position:absolute;left:{x}px;top:{y}px">{svg(80, ICONS[k])}</div>')
    open(f"{OUT}/svg_env/ic_{k}.svg", "w").write(svg(80, ICONS[k]))
for i, k in enumerate(DEC_ORDER):
    x, y = (i % 8) * 96, 160 + (i // 8) * 96; frames[k] = dict(x=x, y=y, w=96, h=96)
    html.append(f'<div style="position:absolute;left:{x}px;top:{y}px">{svg(96, DECOR[k])}</div>')
    open(f"{OUT}/svg_env/{k}.svg", "w").write(svg(96, DECOR[k]))
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport=dict(width=1024, height=1024))
    pg.set_content('<body style="margin:0;background:transparent">' + "".join(html) + "</body>")
    pg.screenshot(path=f"{OUT}/env.png", omit_background=True, clip=dict(x=0, y=0, width=1024, height=1024)); b.close()

json.dump(dict(ver="0.1", atlas="env.png", scale=2, frames=frames, icons=ORDER_ICONS,
               decor={"glade": [k for k in DEC_ORDER if k[0] == "g"], "swamp": [k for k in DEC_ORDER if k[0] == "s"], "ruins": [k for k in DEC_ORDER if k[0] == "r"]},
               bg={n: f"bg_{n}.png" for n in tiles}, seed=dict(glade=11, swamp=22, ruins=33), decorCount=34),
          open(f"{OUT}/env.json", "w"), ensure_ascii=False, indent=1)

# ---------------- отчёт контраста (WCAG) ----------------
def lum(rgb):
    c = np.asarray(rgb, float) / 255; c = np.where(c <= .03928, c / 12.92, ((c + .055) / 1.055)**2.4)
    return c @ (.2126, .7152, .0722)
def cr(a, b): hi, lo = max(a, b), min(a, b); return (hi + .05) / (lo + .05)
glow = np.array((255, 220, 120)); lines = []
body, outl = lum((0xc0, 0x50, 0x6a)), lum((0xe8, 0x86, 0x9a))
for n, im in tiles.items():
    a = np.asarray(im, float); L = lum(a); p99 = np.percentile(L, 99); mean = L.mean()
    lit = lum(np.clip(a.reshape(-1, 3) * (1 - .17) + glow * .17, 0, 255)); lit99 = np.percentile(lit, 99)
    lines.append(f"{n}: средняя яркость L={mean:.3f}, 99-й процентиль L={p99:.3f}; под пиком света L={lit99:.3f}; "
                 f"контур врага/фон {cr(outl, lit99):.1f}:1, тело/фон {cr(body, lit99):.1f}:1 (тело вне света {cr(body, p99):.1f}:1)")
open(f"{OUT}/env_report.txt", "w").write("\n".join(lines)); print("\n".join(lines))
