#!/usr/bin/env python3
"""Светлячок · роль 7 · генератор атласа.
Векторный исходник (SVG-кадры, svg/*.svg) -> atlas.png 1024x1024 + sprites.json.
Масштаб атласа 2x: кадр врага 96, босс 256, светлячок 64, спутник 16.
Запуск: python3 make_atlas.py  (нужен playwright+chromium)."""
import json, math, os, random
from playwright.sync_api import sync_playwright

OUT = os.path.dirname(os.path.abspath(__file__))
os.makedirs(f"{OUT}/svg", exist_ok=True)

BODY, LINE = "#c0506a", "#e8869a"      # враги: тело / контур (контраст 4,3:1 и 7,7:1)
SW = 2                                  # контур 1 px при 2x = 2 px

def svg(w, h, inner):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="{-w/2} {-h/2} {w} {h}">'
            f'{inner}</svg>')

def shape(tag, attrs, body=BODY, line=LINE, sw=SW):
    return f'<{tag} {attrs} fill="{body}" stroke="{line}" stroke-width="{sw}" stroke-linejoin="round"/>'

def ell(cx, cy, rx, ry, rot=0, **k):
    return shape("ellipse", f'cx="{cx}" cy="{cy}" rx="{rx}" ry="{ry}" transform="rotate({rot} {cx} {cy})"', **k)

def circ(cx, cy, r, **k):
    return shape("circle", f'cx="{cx}" cy="{cy}" r="{r}"', **k)

def poly(pts, **k):
    return shape("polygon", 'points="' + " ".join(f"{x:.1f},{y:.1f}" for x, y in pts) + '"', **k)

def path(d, **k):
    return shape("path", f'd="{d}"', **k)

def leg(x0, y0, x1, y1, x2, y2, w=4):  # нога с коленом: контур шире, тело уже
    d = f'M{x0},{y0} L{x1},{y1} L{x2},{y2}'
    return (f'<path d="{d}" fill="none" stroke="{LINE}" stroke-width="{w+3}" stroke-linecap="round" stroke-linejoin="round"/>'
            f'<path d="{d}" fill="none" stroke="{BODY}" stroke-width="{w}" stroke-linecap="round" stroke-linejoin="round"/>')

F = {}   # id -> (w, h, svg)

# ---------- враги (кадр 96x96, радиус класса: S 12, M 20, L 30 в пикселях 2x) ----------
def moth(up):
    wy, rot = (-4, 24) if up else (4, 62)
    wing = lambda s: ell(s*12, wy, 9, 13, s*rot if up else s*rot)
    return svg(96, 96, wing(-1) + wing(1) + ell(0, 0, 6, 10) + circ(0, -10, 4))
F["moth_0"] = (96, 96, moth(True)); F["moth_1"] = (96, 96, moth(False))

def gnat(open_):  # нос вправо (+x), игра поворачивает по вектору движения
    wy = 15 if open_ else 9
    wings = poly([(2, -7), (-8, -wy), (-4, -5)]) + poly([(2, 7), (-8, wy), (-4, 5)])
    return svg(96, 96, wings + poly([(15, 0), (0, -8), (-11, 0), (0, 8)]))
F["gnat_0"] = (96, 96, gnat(True)); F["gnat_1"] = (96, 96, gnat(False))

def beetle(a):
    feet = "".join(circ(x + (3 if a else -3), 21, 4) for x in (-16, 0, 16))
    sh = 1 if a else -1
    return svg(96, 96, feet + ell(0, sh, 30, 21) + circ(24, -2 + sh, 7) +
               f'<path d="M-24,{sh} L20,{sh}" stroke="{LINE}" stroke-width="2" stroke-linecap="round" opacity=".8"/>')
F["beetle_0"] = (96, 96, beetle(True)); F["beetle_1"] = (96, 96, beetle(False))

def longleg(a):
    legs = ""
    for i in range(6):
        ang = math.radians(i*60 + (0 if a else 22))
        ca, sa = math.cos(ang), math.sin(ang)
        k = math.radians(18)
        legs += leg(ca*5, sa*5, ca*15 - sa*4, sa*15 + ca*4, ca*28, sa*28)
    return svg(96, 96, legs + circ(0, 0, 8))
F["longleg_0"] = (96, 96, longleg(True)); F["longleg_1"] = (96, 96, longleg(False))

def owl(a):
    bumps = "".join(circ(math.cos(i*math.tau/12)*21, math.sin(i*math.tau/12)*21 + (1 if a else -1), 7) for i in range(12))
    ears = "".join(poly([(s*7, -22), (s*20 + (2*s if a else 0), -34), (s*15, -17)]) for s in (-1, 1))
    return svg(96, 96, ears + bumps + circ(0, 1 if a else -1, 22))
F["owl_0"] = (96, 96, owl(True)); F["owl_1"] = (96, 96, owl(False))

def hawk(a):  # серп, нос вправо
    y = 28 if a else 22
    return svg(96, 96, path(f"M22,0 Q4,-5 -18,-{y} Q-8,-5 -11,0 Q-8,5 -18,{y} Q4,5 22,0 Z"))
F["hawk_0"] = (96, 96, hawk(True)); F["hawk_1"] = (96, 96, hawk(False))

# ---------- Старая Тень (кадр 256x256) ----------
def boss(split, flap, line):
    rnd = random.Random(7 + (3 if split else 0))
    body, eye = "#1b1226", "#e8d9a0"
    def lobe(cx, cy, rx, ry, rot, n=14, jag=.18):   # рваный лоскут
        pts = []
        for i in range(n):
            t = i*math.tau/n; j = 1 + (rnd.random()-.5)*2*jag if i % 2 else 1 - rnd.random()*jag
            x, y = math.cos(t)*rx*j, math.sin(t)*ry*j
            r = math.radians(rot)
            pts.append((cx + x*math.cos(r) - y*math.sin(r), cy + x*math.sin(r) + y*math.cos(r)))
        return poly(pts, body=body, line=line, sw=4)
    parts = ""
    dy = -6 if flap else 8
    for s in (-1, 1):
        if not split:   # три рваных лоскута на сторону
            parts += lobe(s*62, -38 + dy, 46, 26, s*-35) + lobe(s*78, 4 + dy*.6, 52, 24, s*-6)
            parts += lobe(s*60, 46 + dy*.4, 40, 20, s*28)
        else:           # «похудел»: обрывки вместо лоскутов
            parts += lobe(s*58, -30 + dy, 30, 14, s*-35, n=10, jag=.3) + lobe(s*66, 14 + dy*.6, 34, 12, s*-6, n=10, jag=.3)
            parts += "".join(circ(s*(92 + i*9), -4 + (i % 2)*14 + dy, 4 - i*.6, body=body, line=line, sw=3) for i in range(3))
    core = lobe(0, 0, 38, 56, 0, n=16, jag=.08)
    eyes = "".join(f'<circle cx="{s*14}" cy="-18" r="6" fill="{eye}" fill-opacity=".5"/>' for s in (-1, 1))
    return svg(256, 256, parts + core + eyes)
for tag, line in (("", "#b9a6dc"), ("swamp_", "#8fa89a")):
    F[f"boss_{tag}0"] = (256, 256, boss(False, True, line)); F[f"boss_{tag}1"] = (256, 256, boss(False, False, line))
    F[f"boss_{tag}s0"] = (256, 256, boss(True, True, line)); F[f"boss_{tag}s1"] = (256, 256, boss(True, False, line))

# ---------- светлячок (64x64) и спутник (16x16) ----------
def firefly(up):
    wy, rot = (-8, 28) if up else (2, 62)
    wing = lambda s: f'<ellipse cx="{s*11}" cy="{wy}" rx="8" ry="15" transform="rotate({s*rot} {s*11} {wy})" fill="#fff3b0" fill-opacity=".35"/>'
    return svg(64, 64, wing(-1) + wing(1) + '<ellipse cx="0" cy="3" rx="9" ry="13" fill="#fff3b0"/>' +
               '<circle cx="0" cy="-11" r="5" fill="#2a2418"/>')
F["firefly_0"] = (64, 64, firefly(True)); F["firefly_1"] = (64, 64, firefly(False))
F["sat_0"] = (16, 16, svg(16, 16, '<ellipse cx="-4" cy="-2" rx="2" ry="4" fill="#fff3b0" fill-opacity=".35"/>'
                                    '<ellipse cx="4" cy="-2" rx="2" ry="4" fill="#fff3b0" fill-opacity=".35"/>'
                                    '<circle cx="0" cy="1" r="4.5" fill="#fff3b0"/>'))

# ---------- упаковка: полки по высоте ----------
ORDER = [["boss_0", "boss_1", "boss_s0", "boss_s1"],
         ["boss_swamp_0", "boss_swamp_1", "boss_swamp_s0", "boss_swamp_s1"],
         ["moth_0", "moth_1", "gnat_0", "gnat_1", "beetle_0", "beetle_1", "longleg_0", "longleg_1", "owl_0", "owl_1"],
         ["hawk_0", "hawk_1"],
         ["firefly_0", "firefly_1", "sat_0"]]
frames, y = {}, 0
for row in ORDER:
    x, rh = 0, max(F[n][1] for n in row)
    for n in row:
        w, h, _ = F[n]; frames[n] = dict(x=x, y=y, w=w, h=h); x += w
    y += rh
assert y <= 1024, y

for n, (w, h, s) in F.items():
    open(f"{OUT}/svg/{n}.svg", "w").write(s)

html = '<body style="margin:0;background:transparent">' + "".join(
    f'<div style="position:absolute;left:{f["x"]}px;top:{f["y"]}px;width:{f["w"]}px;height:{f["h"]}px">{F[n][2]}</div>'
    for n, f in frames.items()) + "</body>"
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport=dict(width=1024, height=1024))
    pg.set_content(html); pg.screenshot(path=f"{OUT}/atlas.png", omit_background=True, clip=dict(x=0, y=0, width=1024, height=1024)); b.close()

anims = {k: dict(frames=[f"{k}_0", f"{k}_1"], fps=6, facing="mirror", r=r)
         for k, r in (("moth", 10), ("beetle", 15), ("longleg", 10), ("owl", 15))}
anims.update({k: dict(frames=[f"{k}_0", f"{k}_1"], fps=8, facing="rotate", r=r) for k, r in (("gnat", 6), ("hawk", 10))})
anims["gnat"]["fps"] = 10
for tag in ("", "swamp_"):
    anims[f"boss_{tag}".rstrip("_")] = dict(frames=[f"boss_{tag}0", f"boss_{tag}1"], fps=2, facing="mirror", r=40)
    anims[f"boss_{tag}split"] = dict(frames=[f"boss_{tag}s0", f"boss_{tag}s1"], fps=2, facing="mirror", r=40)
anims["firefly"] = dict(frames=["firefly_0", "firefly_1"], fps=8, facing="mirror", r=8)
anims["sat"] = dict(frames=["sat_0"], fps=1, facing="none", r=4)
meta = dict(ver="0.2", atlas="atlas.png", scale=2, hitColor="#ffd6de", frames=frames, anims=anims)
json.dump(meta, open(f"{OUT}/sprites.json", "w"), ensure_ascii=False, indent=1)
print("frames:", len(frames), "atlas rows height:", y)
