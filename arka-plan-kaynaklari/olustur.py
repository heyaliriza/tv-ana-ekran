#!/usr/bin/env python3
"""24 özgün arka plan (1920x1080 SVG): 12 manzara, 12 oyun temalı."""
import math, random, os, sys

W, H = 1920, 1080
OUT = sys.argv[1]
os.makedirs(OUT, exist_ok=True)


# ---------- yardımcılar ----------
def svg(body, defs=""):
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" '
            f'preserveAspectRatio="xMidYMid slice"><defs>{defs}</defs>{body}</svg>')


def stops(st):
    o = []
    for s in st:
        a = s[2] if len(s) > 2 else 1
        o.append(f'<stop offset="{s[0]}" stop-color="{s[1]}" stop-opacity="{a}"/>')
    return "".join(o)


def lin(i, st, x1=0, y1=0, x2=0, y2=1, units=None):
    u = f' gradientUnits="{units}"' if units else ""
    return f'<linearGradient id="{i}" x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}"{u}>{stops(st)}</linearGradient>'


def rad(i, st, cx=.5, cy=.5, r=.5, units=None):
    u = f' gradientUnits="{units}"' if units else ""
    return f'<radialGradient id="{i}" cx="{cx}" cy="{cy}" r="{r}"{u}>{stops(st)}</radialGradient>'


def blur(i, sd):
    return f'<filter id="{i}" x="-50%" y="-50%" width="200%" height="200%"><feGaussianBlur stdDeviation="{sd}"/></filter>'


def ridge(rng, base, amp, rough=.52, iters=8, x0=-20, x1=W + 20):
    pts = [base + rng.uniform(-amp, amp) * .4, base + rng.uniform(-amp, amp) * .4]
    d = amp * .7
    for _ in range(iters):
        n = []
        for i in range(len(pts) - 1):
            n += [pts[i], (pts[i] + pts[i + 1]) / 2 + rng.uniform(-d, d)]
        n.append(pts[-1])
        pts, d = n, d * rough
    k = len(pts) - 1
    return [(x0 + (x1 - x0) * i / k, y) for i, y in enumerate(pts)]


def ground(pts, bottom=H):
    d = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    return d + f" L{pts[-1][0]:.1f},{bottom} L{pts[0][0]:.1f},{bottom} Z"


def smooth(pts, move=True):
    d = f"M{pts[0][0]:.1f},{pts[0][1]:.1f}" if move else ""
    for i in range(len(pts) - 1):
        p0 = pts[i - 1] if i > 0 else pts[i]
        p1, p2 = pts[i], pts[i + 1]
        p3 = pts[i + 2] if i + 2 < len(pts) else p2
        c1 = (p1[0] + (p2[0] - p0[0]) / 6, p1[1] + (p2[1] - p0[1]) / 6)
        c2 = (p2[0] - (p3[0] - p1[0]) / 6, p2[1] - (p3[1] - p1[1]) / 6)
        d += f" C{c1[0]:.1f},{c1[1]:.1f} {c2[0]:.1f},{c2[1]:.1f} {p2[0]:.1f},{p2[1]:.1f}"
    return d


def stars(rng, n, y0=0, y1=H, rmin=.5, rmax=1.6, colors=("#ffffff",), amin=.3, amax=.95):
    return "".join(
        f'<circle cx="{rng.uniform(0, W):.1f}" cy="{rng.uniform(y0, y1):.1f}" r="{rng.uniform(rmin, rmax):.2f}" '
        f'fill="{rng.choice(colors)}" opacity="{rng.uniform(amin, amax):.2f}"/>' for _ in range(n))


class Pix:
    """Piksel ızgarası; aynı renkli yatay komşuları tek dikdörtgende birleştirir."""
    def __init__(s, p):
        s.P, s.g = p, {}

    def set(s, x, y, c):
        s.g[(int(x), int(y))] = c

    def has(s, x, y):
        return (x, y) in s.g

    def render(s):
        rows, out, P = {}, [], s.P
        for (x, y), c in s.g.items():
            rows.setdefault(y, []).append((x, c))
        for y, cells in rows.items():
            cells.sort()
            sx, pc = cells[0]
            px = sx
            for x, c in cells[1:] + [(None, None)]:
                if x is not None and x == px + 1 and c == pc:
                    px = x
                    continue
                out.append(f'<rect x="{sx * P}" y="{y * P}" width="{(px - sx + 1) * P}" height="{P}" fill="{pc}"/>')
                if x is None:
                    break
                sx, pc, px = x, c, x
        return '<g shape-rendering="crispEdges">' + "".join(out) + "</g>"


def disc(px, cx, cy, R, color):
    for y in range(int(cy - R) - 1, int(cy + R) + 2):
        for x in range(int(cx - R) - 1, int(cx + R) + 2):
            if (x - cx) ** 2 + (y - cy) ** 2 <= R * R:
                px.set(x, y, color)


def cloud(px, cx, cy, s, light, shade):
    cells = set()
    for (ox, oy, rr) in [(0, 0, s), (s * 1.2, s * .35, s * .8), (-s * 1.1, s * .4, s * .7)]:
        for y in range(int(cy - s * 2), int(cy + s * 2)):
            for x in range(int(cx - s * 3), int(cx + s * 3)):
                if (x - cx - ox) ** 2 + (y - cy - oy) ** 2 <= rr * rr and y <= cy + s * .7:
                    cells.add((x, y))
    for (x, y) in cells:
        px.set(x, y, shade if (x, y + 1) not in cells else light)


def sprite(px, ox, oy, rows, cmap):
    for y, row in enumerate(rows):
        for x, ch in enumerate(row):
            if ch in cmap:
                px.set(ox + x, oy + y, cmap[ch])


# ---------- manzaralar ----------
def dag_gunbatimi():
    r = random.Random(1)
    defs = lin("sky", [(0, "#141b3a"), (.45, "#5b2a5e"), (.75, "#d1566a"), (1, "#f6a65a")])
    defs += rad("sun", [(0, "#ffe6b8", .95), (.25, "#ffc48a", .45), (1, "#ff9a6a", 0)], 1180, 640, 600, "userSpaceOnUse")
    b = f'<rect width="{W}" height="{H}" fill="url(#sky)"/><rect width="{W}" height="{H}" fill="url(#sun)"/>'
    b += '<circle cx="1180" cy="640" r="86" fill="#fff0cf"/>'
    for base, amp, col in [(600, 190, "#9a4a6e"), (690, 170, "#6c3060"), (790, 140, "#45204c"),
                           (880, 120, "#2a1636"), (990, 80, "#160c22")]:
        b += f'<path d="{ground(ridge(r, base, amp))}" fill="{col}"/>'
    return svg(b, defs)


def kuzey_isiklari():
    r = random.Random(2)
    hz = 800
    defs = lin("sky", [(0, "#020814"), (.6, "#05233a"), (1, "#0b3a4a")]) + blur("b30", 30)
    defs += lin("lake", [(0, "#06283a"), (1, "#01060d")])
    defs += lin("au1", [(0, "#7c5cff", 0), (.55, "#36e0a0", .5), (1, "#a8ffd6", .9)])
    defs += lin("au2", [(0, "#ff5ca8", 0), (.6, "#7c5cff", .35), (1, "#36e0a0", .7)])
    defs += f'<clipPath id="lc"><rect y="{hz}" width="{W}" height="{H - hz}"/></clipPath>'
    bands = ""
    for base, thick, amp, ph, g in [(430, 300, 90, .3, "au1"), (330, 230, 70, 2.1, "au2"), (530, 190, 60, 4.0, "au1")]:
        top, bot = [], []
        for k in range(41):
            x = -100 + k * (W + 200) / 40
            y = base + amp * math.sin(x / 260 + ph) + amp * .5 * math.sin(x / 97 + ph * 2)
            top.append((x, y - thick))
            bot.append((x, y))
        d = smooth(top) + f" L{bot[-1][0]:.1f},{bot[-1][1]:.1f}" + smooth(bot[::-1], False) + " Z"
        bands += f'<path d="{d}" fill="url(#{g})"/>'
    mtn = [(x, min(y, hz - 4)) for x, y in ridge(r, 720, 90)]
    b = f'<rect width="{W}" height="{H}" fill="url(#sky)"/>' + stars(r, 320, 0, 720, .4, 1.5)
    b += f'<g id="au" filter="url(#b30)">{bands}</g>'
    b += f'<path id="mt" d="{ground(mtn)}" fill="#03121c"/>'
    b += f'<rect y="{hz}" width="{W}" height="{H - hz}" fill="url(#lake)"/>'
    b += (f'<g clip-path="url(#lc)"><g opacity=".32" transform="translate(0,{2 * hz}) scale(1,-1)">'
          f'<use href="#au"/><use href="#mt"/></g></g>')
    for y in range(hz + 10, H, 14):
        b += f'<rect x="{r.uniform(0, W):.0f}" y="{y}" width="{r.uniform(80, 400):.0f}" height="2" fill="#8fffd0" opacity="{r.uniform(.04, .12):.2f}"/>'
    b += f'<path d="{ground(ridge(r, 1015, 35))}" fill="#010409"/>'
    return svg(b, defs)


def okyanus_ay():
    r = random.Random(3)
    hz = 640
    defs = lin("sky", [(0, "#070b1f"), (.7, "#1d2a5c"), (1, "#4a5a8f")]) + lin("sea", [(0, "#1c2a5a"), (1, "#04071a")])
    defs += rad("mg", [(0, "#fffbe8", .4), (1, "#fffbe8", 0)], 1380, 280, 460, "userSpaceOnUse")
    b = f'<rect width="{W}" height="{hz}" fill="url(#sky)"/>' + stars(r, 150, 0, hz - 80, .4, 1.3)
    b += f'<rect width="{W}" height="{hz}" fill="url(#mg)"/><circle cx="1380" cy="280" r="64" fill="#f6f3e4"/>'
    isl = ridge(r, hz - 30, 34, x0=-20, x1=760, iters=7)
    isl = [(x, hz - (hz - y) * math.sin(math.pi * i / (len(isl) - 1))) for i, (x, y) in enumerate(isl)]
    b += f'<path d="{ground(isl, hz)}" fill="#0a1029"/>'
    b += f'<rect y="{hz}" width="{W}" height="{H - hz}" fill="url(#sea)"/>'
    for y in range(hz + 20, H, 22):
        for _ in range(5):
            b += f'<rect x="{r.uniform(0, W):.0f}" y="{y + r.uniform(-6, 6):.0f}" width="{r.uniform(60, 260):.0f}" height="2" fill="#8fa3d9" opacity="{r.uniform(.05, .12):.2f}"/>'
    for y in range(hz + 4, H, 7):
        t = (y - hz) / (H - hz)
        for _ in range(2):
            w = r.uniform(30, 150) * (.6 + t * 2.2)
            cx = 1380 + r.gauss(0, 40 + 150 * t)
            b += (f'<rect x="{cx - w / 2:.1f}" y="{y}" width="{w:.1f}" height="{2 + t * 3:.1f}" rx="1.5" '
                  f'fill="#f6f3e4" opacity="{r.uniform(.12, .55) * (1 - t * .5):.2f}"/>')
    return svg(b, defs)


def col_kumullari():
    r = random.Random(4)
    defs = lin("sky", [(0, "#2b3f73"), (.55, "#e3a06c"), (1, "#f7d79a")])
    defs += rad("sun", [(0, "#fff4d6", .9), (1, "#ffd28a", 0)], 640, 540, 460, "userSpaceOnUse")
    b = f'<rect width="{W}" height="{H}" fill="url(#sky)"/><rect width="{W}" height="{H}" fill="url(#sun)"/>'
    b += '<circle cx="640" cy="540" r="54" fill="#fff6dc"/>'
    layers = [(580, "#eab07a", "#d48f5c"), (660, "#de9a63", "#bf7546"), (750, "#cf844f", "#a65f37"),
              (850, "#b86c3e", "#8a4a2a"), (970, "#94532f", "#5f3220")]
    for i, (base, c1, c2) in enumerate(layers):
        pts = [(-100 + k * (W + 200) / 6, base + r.uniform(-70, 70)) for k in range(7)]
        defs += lin(f"d{i}", [(0, c1), (1, c2)], 0, 0, 1, .35)
        b += f'<path d="{smooth(pts)} L{W + 100},{H} L-100,{H} Z" fill="url(#d{i})"/>'
        b += f'<path d="{smooth(pts)}" fill="none" stroke="#fff1d6" stroke-opacity=".28" stroke-width="3"/>'
    return svg(b, defs)


def pine(x, by, h, w):
    top = by - h
    right = []
    for k in range(1, 6):
        y, hw = top + h * k / 5, w / 2 * k / 5
        right.append((x + hw, y))
        if k < 5:
            right.append((x + hw * .45, y))
    left = [(2 * x - px, py) for px, py in reversed(right)]
    pts = [(x, top)] + right + left
    return "M" + " L".join(f"{px:.1f},{py:.1f}" for px, py in pts) + "Z"


def sisli_orman():
    r = random.Random(5)
    defs = lin("sky", [(0, "#e3ece8"), (1, "#a3b8b4")]) + lin("fog", [(0, "#e6eeea", 0), (1, "#e6eeea", .6)])
    b = f'<rect width="{W}" height="{H}" fill="url(#sky)"/><circle cx="1320" cy="300" r="120" fill="#f6f8f2" opacity=".7"/>'
    layers = [(560, "#a9bdb8", 70, 150), (660, "#86a19c", 60, 190), (780, "#5f7e7a", 45, 240),
              (910, "#3b5755", 34, 300), (1075, "#1d302f", 20, 400)]
    for i, (base, col, n, hm) in enumerate(layers):
        d = "".join(pine(r.uniform(-50, W + 50), base + r.uniform(-15, 15), h, h * r.uniform(.3, .4))
                    for h in (r.uniform(hm * .55, hm) for _ in range(n)))
        b += f'<path d="{d}" fill="{col}"/><rect y="{base}" width="{W}" height="{H - base}" fill="{col}"/>'
        if i < len(layers) - 1:
            b += f'<rect y="{base - 220}" width="{W}" height="280" fill="url(#fog)"/>'
    return svg(b, defs)


def samanyolu():
    r = random.Random(6)
    a = math.radians(-28)
    defs = lin("sky", [(0, "#04050f"), (.7, "#0c1230"), (1, "#1b1838")]) + blur("b40", 40)
    defs += rad("core", [(0, "#c9d2ff", .5), (.5, "#8f9cff", .18), (1, "#8f9cff", 0)])
    defs += rad("warm", [(0, "#ffd2a8", .38), (1, "#ffd2a8", 0)])
    b = f'<rect width="{W}" height="{H}" fill="url(#sky)"/>'
    b += ('<g transform="rotate(-28 960 480)" filter="url(#b40)"><ellipse cx="960" cy="480" rx="1250" ry="170" fill="url(#core)"/>'
          '<ellipse cx="1060" cy="490" rx="520" ry="110" fill="url(#warm)"/>'
          '<ellipse cx="820" cy="472" rx="420" ry="34" fill="#05060f" opacity=".5"/></g>')
    b += stars(r, 450, 0, H, .4, 1.2)
    s = ""
    for _ in range(1000):
        t, off = r.uniform(-1300, 1300), r.gauss(0, 100)
        x = 960 + t * math.cos(a) - off * math.sin(a)
        y = 480 + t * math.sin(a) + off * math.cos(a)
        s += f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r.uniform(.4, 1.3):.2f}" fill="{r.choice(["#fff", "#fff", "#ffd7b0", "#b8c6ff"])}" opacity="{r.uniform(.3, .95):.2f}"/>'
    b += s + f'<path d="{ground(ridge(r, 965, 55))}" fill="#030308"/>'
    return svg(b, defs)


def balonlar():
    r = random.Random(7)
    defs = lin("sky", [(0, "#7fa6d6"), (.6, "#f2c3b4"), (1, "#ffe2c0")])
    defs += rad("sun", [(0, "#fff3dc", .85), (1, "#ffd9b0", 0)], 1300, 780, 620, "userSpaceOnUse")
    pals = [("#e94f4f", "#f6c445", "#3f8fd1"), ("#2f9e8f", "#f2efe6", "#2f9e8f"), ("#f08a3c", "#7b3fa0", "#f08a3c"),
            ("#3b5bd6", "#f6c445", "#e94f4f"), ("#f6c445", "#e94f4f", "#f6c445")]
    for i, (a1, a2, a3) in enumerate(pals):
        defs += lin(f"bp{i}", [(0, a1), (.34, a1), (.34, a2), (.66, a2), (.66, a3), (1, a3)], 0, 0, 1, 0)
    defs += rad("shine", [(0, "#ffffff", .35), (1, "#ffffff", 0)], .35, .3, .6)

    def balloon(cx, cy, R, p, op):
        d = (f"M{cx - R:.1f},{cy:.1f} A{R:.1f},{R:.1f} 0 0 1 {cx + R:.1f},{cy:.1f} "
             f"C{cx + R:.1f},{cy + R * .9:.1f} {cx + R * .25:.1f},{cy + R * 1.35:.1f} {cx + R * .18:.1f},{cy + R * 1.5:.1f} "
             f"L{cx - R * .18:.1f},{cy + R * 1.5:.1f} C{cx - R * .25:.1f},{cy + R * 1.35:.1f} {cx - R:.1f},{cy + R * .9:.1f} {cx - R:.1f},{cy:.1f}Z")
        bw = R * .32
        return (f'<g opacity="{op}"><path d="{d}" fill="url(#bp{p})"/><path d="{d}" fill="url(#shine)"/>'
                f'<path d="M{cx - R * .18:.1f},{cy + R * 1.5:.1f} L{cx - bw / 2:.1f},{cy + R * 1.65:.1f} M{cx + R * .18:.1f},{cy + R * 1.5:.1f} L{cx + bw / 2:.1f},{cy + R * 1.65:.1f}" stroke="#6b4a2f" stroke-width="{max(1, R * .03):.1f}"/>'
                f'<rect x="{cx - bw / 2:.1f}" y="{cy + R * 1.65:.1f}" width="{bw:.1f}" height="{R * .24:.1f}" rx="{R * .04:.1f}" fill="#6b4a2f"/></g>')

    def chimney(x, base, h, w, cap):
        return (f'<path d="M{x - w / 2:.1f},{base} C{x - w / 2:.1f},{base - h * .5:.1f} {x - w * .18:.1f},{base - h * .85:.1f} {x:.1f},{base - h:.1f} '
                f'C{x + w * .18:.1f},{base - h * .85:.1f} {x + w / 2:.1f},{base - h * .5:.1f} {x + w / 2:.1f},{base}Z"/>'
                f'<ellipse cx="{x:.1f}" cy="{base - h + 4:.1f}" rx="{w * .2:.1f}" ry="{w * .08:.1f}" fill="{cap}"/>')

    b = f'<rect width="{W}" height="{H}" fill="url(#sky)"/><rect width="{W}" height="{H}" fill="url(#sun)"/>'
    far = sorted([(r.uniform(80, W - 80), r.uniform(120, 520), r.uniform(14, 28), r.randrange(5)) for _ in range(9)], key=lambda t: t[2])
    near = sorted([(r.uniform(120, W - 120), r.uniform(150, 480), r.uniform(42, 70), r.randrange(5)) for _ in range(4)], key=lambda t: t[2])
    b += "".join(balloon(x, y, R, p, .8) for x, y, R, p in far)
    for li, (base, col, cap, n, h0, h1) in enumerate([(830, "#e7b79a", "#d9a184", 10, 160, 300),
                                                       (920, "#cf946f", "#b57a58", 8, 200, 360),
                                                       (1020, "#a96d4e", "#8d573c", 7, 240, 420)]):
        g = "".join(chimney(r.uniform(-40, W + 40), base, r.uniform(h0, h1), r.uniform(90, 170), cap) for _ in range(n))
        b += f'<g fill="{col}">{g}</g><rect y="{base}" width="{W}" height="{H - base}" fill="{col}"/>'
        if li == 0:
            b += "".join(balloon(x, y, R, p, 1) for x, y, R, p in near)
    return svg(b, defs)


# ---------- oyun temalı ----------
def retro_ufuk():
    r = random.Random(8)
    hz = 600
    defs = lin("sky", [(0, "#0b0220"), (.55, "#2a0a4f"), (1, "#8a1f73")]) + lin("sun", [(0, "#ffe45c"), (.5, "#ff9a3d"), (1, "#ff2d78")])
    defs += lin("floor", [(0, "#1a0433"), (1, "#05010d")]) + blur("g6", 6) + blur("g20", 20)
    m = f'<rect width="{W}" height="{H}" fill="#fff"/>'
    for i in range(8):
        m += f'<rect y="{478 + i * 26}" width="{W}" height="{4 + i * 3:.1f}" fill="#000"/>'
    defs += f'<mask id="sm">{m}</mask>'
    b = f'<rect width="{W}" height="{hz}" fill="url(#sky)"/>' + stars(r, 120, 0, 380, .5, 1.4)
    b += '<circle cx="960" cy="470" r="250" fill="#ff5ca8" opacity=".35" filter="url(#g20)"/>'
    b += '<circle cx="960" cy="470" r="250" fill="url(#sun)" mask="url(#sm)"/>'
    for x0, x1 in [(-20, 720), (1200, W + 20)]:
        pts = ridge(r, hz - 70, 110, .5, 5, x0, x1)
        n = len(pts) - 1
        pts = [(x, hz - (hz - y) * math.sin(math.pi * i / n) ** .6) for i, (x, y) in enumerate(pts)]
        b += f'<path d="{ground(pts, hz)}" fill="#14042c" stroke="#d23cff" stroke-width="2" stroke-opacity=".8"/>'
    b += f'<rect y="{hz}" width="{W}" height="{H - hz}" fill="url(#floor)"/>'
    g = ""
    for k in range(1, 19):
        y = hz + (H - hz) * (k / 18) ** 2.1
        g += f"M0,{y:.1f} L{W},{y:.1f} "
    for i in range(-26, 27):
        g += f"M{960 + i * 6},{hz} L{960 + i * 150},{H} "
    b += f'<path d="{g}" stroke="#ff3fd8" stroke-width="5" opacity=".6" filter="url(#g6)" fill="none"/>'
    b += f'<path d="{g}" stroke="#ff7be6" stroke-width="1.6" fill="none"/>'
    b += f'<rect y="{hz - 3}" width="{W}" height="6" fill="#ff8ae6" filter="url(#g6)"/><rect y="{hz - 1}" width="{W}" height="2" fill="#ffd1f5"/>'
    return svg(b, defs)


def piksel_tepeler():
    r = random.Random(9)
    px = Pix(24)
    bands = ["#3b8de0", "#4c9ce8", "#5fadf0", "#76bdf6", "#91cefa", "#acdcfc"]
    for y in range(45):
        bi = min(len(bands) - 1, y // 5)
        for x in range(80):
            c = bands[bi]
            if y % 5 == 4 and bi + 1 < len(bands) and (x + y) % 2 == 0:
                c = bands[bi + 1]
            px.set(x, y, c)
    for y in range(0, 16):
        for x in range(56, 74):
            d = math.hypot(x - 64, y - 7)
            if d <= 3.6:
                px.set(x, y, "#ffe066")
            elif d <= 4.6:
                px.set(x, y, "#fff2a8")
    for cx, cy, s in [(12, 6, 2.6), (34, 10, 2.2), (48, 4, 1.8), (76, 14, 2.0), (24, 16, 1.6)]:
        cloud(px, cx, cy, s, "#ffffff", "#d6ebfb")
    back = [int(24 + 4 * math.sin(x / 7 + 1) + 3 * math.sin(x / 3.3)) for x in range(80)]
    front = [int(33 + 3 * math.sin(x / 9 + 2) + 2 * math.sin(x / 4.1)) for x in range(80)]
    for x in range(80):
        for y in range(back[x], 45):
            px.set(x, y, "#7fd18c" if y == back[x] else "#5cb86e")
        for y in range(front[x], 45):
            c = "#4cbb67" if y == front[x] else "#2f9a4f"
            if y >= 41:
                c = "#6f4630" if (x * 3 + y * 5) % 7 == 0 else "#8a5a3b"
            px.set(x, y, c)
        if r.random() < .12:
            px.set(x, front[x], r.choice(["#ffd84d", "#ff6b8b", "#ffffff"]))
    for tx in [6, 19, 31, 52, 66]:
        top = front[tx]
        px.set(tx, top - 1, "#6b4226"); px.set(tx, top - 2, "#6b4226")
        for dy in range(-2, 3):
            for dx in range(-2, 3):
                if abs(dx) + abs(dy) <= 2:
                    px.set(tx + dx, top - 5 + dy, "#33994f" if dx + dy < 0 else "#1f7a3c")
    return svg(px.render())


def piksel_uzay():
    r = random.Random(10)
    px = Pix(12)
    defs = lin("bg", [(0, "#090722"), (.6, "#1a0d3b"), (1, "#2a0f45")])
    for _ in range(280):
        px.set(r.randrange(160), r.randrange(90), r.choice(["#ffffff", "#8fb8ff", "#ffd27a", "#6d6aa8", "#6d6aa8"]))
    for _ in range(14):
        x, y = r.randrange(4, 156), r.randrange(4, 86)
        px.set(x, y, "#ffffff")
        for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            px.set(x + dx, y + dy, "#8fb8ff")
    cx, cy, R = 118, 34, 20
    rot = math.radians(-15)
    ring = []
    for y in range(cy - 16, cy + 17):
        for x in range(cx - 40, cx + 41):
            u = (x - cx) * math.cos(rot) + (y - cy) * math.sin(rot)
            v = -(x - cx) * math.sin(rot) + (y - cy) * math.cos(rot)
            d = (u / 35) ** 2 + (v / 8) ** 2
            if .72 < d < 1.0:
                ring.append((x, y, v > 0, "#ffd8a3" if d < .86 else "#d9a066"))
    for x, y, front, c in ring:
        if not front:
            px.set(x, y, c)
    tones = ["#3c1d4f", "#6e2f5e", "#b04a5c", "#e2725a", "#ffa36c"]
    L = (-.6, -.5, .62)
    ln = math.sqrt(sum(a * a for a in L))
    for y in range(cy - R, cy + R + 1):
        for x in range(cx - R, cx + R + 1):
            dx, dy = (x - cx) / R, (y - cy) / R
            if dx * dx + dy * dy <= 1:
                dz = math.sqrt(max(0.0, 1 - dx * dx - dy * dy))
                s = (dx * L[0] + dy * L[1] + dz * L[2]) / ln
                i = max(0, min(4, int((s + .25) * 4)))
                if int((y - cy + (x - cx) * .3) / 4) % 2 == 0:
                    i = max(0, i - 1)
                px.set(x, y, tones[i])
    for x, y, front, c in ring:
        if front:
            px.set(x, y, c)
    disc(px, 142, 66, 4, "#7d78a8")
    disc(px, 141, 65, 2.6, "#b8b4d6")
    for ax, ay, s in [(70, 20, 2.5), (88, 72, 3.2), (150, 82, 2)]:
        disc(px, ax, ay, s, "#4a4568")
        px.set(int(ax - 1), int(ay - 1), "#77709c")
    ship = ["....kkk.............",
            "....kwwk............",
            "..kkkwwwkkkkkk......",
            "yokwwwwwwwwwwwbbk...",
            "yykwwwwwwwwwwwwbbbk.",
            "yokwwwwwwwwwwwwwwwwk",
            "..kkkwwwkkkkkkkkkkk.",
            "....kwwk............",
            "....kkk............."]
    sprite(px, 24, 56, ship, {"k": "#1b1f3a", "w": "#dfe6f5", "b": "#4fd6ff", "y": "#ffe45c", "o": "#ff9a3d"})
    for x0, x1 in [(46, 54), (60, 66), (72, 76)]:
        for x in range(x0, x1):
            px.set(x, 60, "#6effff")
    return svg(f'<rect width="{W}" height="{H}" fill="url(#bg)"/>' + px.render(), defs)


def kumanda_deseni():
    r = random.Random(11)
    icons = [
        '<path d="M-38,-14 C-46,-14 -50,-6 -50,6 C-50,22 -44,30 -36,30 C-28,30 -24,20 -16,18 L16,18 C24,20 28,30 36,30 C44,30 50,22 50,6 C50,-6 46,-14 38,-14 Z M-30,2 h14 M-23,-5 v14"/><circle cx="24" cy="-2" r="3.5"/><circle cx="33" cy="6" r="3.5"/>',
        '<path d="M-10,-30 h20 v20 h20 v20 h-20 v20 h-20 v-20 h-20 v-20 h20 Z"/>',
        '<path d="M0,-32 L9,-11 L31,-10 L14,4 L20,26 L0,14 L-20,26 L-14,4 L-31,-10 L-9,-11 Z"/>',
        '<path d="M0,28 C-40,0 -36,-30 -14,-30 C-4,-30 0,-20 0,-16 C0,-20 4,-30 14,-30 C36,-30 40,0 0,28 Z"/>',
        '<circle r="28"/><circle r="17"/>',
        '<rect x="-34" y="16" width="68" height="16" rx="6"/><path d="M0,16 V-12"/><circle cy="-22" r="11"/>',
        '<path d="M6,-32 L-18,4 L0,4 L-6,32 L18,-6 L0,-6 Z"/>',
    ]
    defs = "".join(f'<g id="i{i}">{s}</g>' for i, s in enumerate(icons))
    defs += lin("bg", [(0, "#24175e"), (1, "#5d2cb8")], 0, 0, 1, 1)
    defs += rad("gl", [(0, "#ff6bd6", .35), (1, "#ff6bd6", 0)], 1500, 260, 700, "userSpaceOnUse")
    defs += rad("gl2", [(0, "#38d6ff", .25), (1, "#38d6ff", 0)], 300, 900, 700, "userSpaceOnUse")
    b = f'<rect width="{W}" height="{H}" fill="url(#bg)"/><rect width="{W}" height="{H}" fill="url(#gl)"/><rect width="{W}" height="{H}" fill="url(#gl2)"/>'
    b += '<g fill="none" stroke-width="6" stroke-linecap="round" stroke-linejoin="round">'
    step = 190
    for row, y in enumerate(range(40, H + 100, step)):
        for x in range(-40 + (row % 2) * step // 2, W + 100, step):
            accent = r.random() < .18
            b += (f'<use href="#i{r.randrange(len(icons))}" transform="translate({x + r.uniform(-14, 14):.0f},{y + r.uniform(-14, 14):.0f}) '
                  f'rotate({r.uniform(-25, 25):.0f}) scale({r.uniform(.8, 1.1):.2f})" '
                  f'stroke="{"#ffd24a" if accent else "#ffffff"}" stroke-opacity="{".55" if accent else ".22"}"/>')
    return svg(b + "</g>", defs)


def neon_sehir():
    r = random.Random(12)
    px, neon = Pix(12), Pix(12)
    defs = lin("sky", [(0, "#0d0726"), (.45, "#2a0f4d"), (.8, "#7a1d63"), (1, "#c43a6b")]) + blur("n8", 8)
    for _ in range(130):
        px.set(r.randrange(160), r.randrange(45), r.choice(["#8e7bb8", "#c9b8ff", "#ffffff"]))
    for y in range(8, 26):
        for x in range(120, 140):
            if math.hypot(x - 128, y - 16) <= 8 and math.hypot(x - 131, y - 14) > 7:
                px.set(x, y, "#ffe9c4")
    x = 0
    while x < 160:
        w, h = r.randint(6, 13), r.randint(28, 56)
        for xx in range(x, x + w):
            for yy in range(90 - h, 90):
                lit = (xx - x) % 3 == 1 and yy % 4 == 1 and r.random() < .25
                px.set(xx, yy, "#6a3a8f" if lit else "#2b1347")
        if r.random() < .4:
            ax = x + w // 2
            for yy in range(90 - h - r.randint(3, 7), 90 - h):
                px.set(ax, yy, "#2b1347")
            px.set(ax, 90 - h - 7, "#ff4d6d")
        x += w + r.randint(0, 2)
    x, k = 0, 0
    while x < 160:
        w, h = r.randint(7, 14), r.randint(18, 42)
        for xx in range(x, x + w):
            for yy in range(90 - h, 86):
                win = (xx - x) % 3 == 1 and yy % 3 == 1
                c = "#140a26"
                if win:
                    c = r.choice(["#ffd36b", "#ffb347", "#6ff3ff"]) if r.random() < .38 else "#24143d"
                px.set(xx, yy, c)
        if k % 2 == 0:
            col = r.choice(["#ff3fa4", "#36f1ff", "#b45cff"])
            sx, sy = x + w - 1, 90 - h + 3
            for yy in range(sy, sy + 8):
                neon.set(sx, yy, col); neon.set(sx + 1, yy, col)
        x += w + r.randint(1, 3)
        k += 1
    for xx in range(160):
        for yy in range(86, 90):
            px.set(xx, yy, "#ffcf5c" if yy == 87 and xx % 6 == 0 else "#0a0614")
    nr = neon.render()
    return svg(f'<rect width="{W}" height="{H}" fill="url(#sky)"/>' + px.render() +
               f'<g filter="url(#n8)" opacity=".9">{nr}</g>' + nr, defs)


def platform_oyunu():
    r = random.Random(13)
    px = Pix(24)
    bands = ["#5ec2f7", "#72cbf8", "#88d5fa", "#a0dffb", "#b8e8fc"]
    for y in range(45):
        bi = min(len(bands) - 1, y // 7)
        for x in range(80):
            c = bands[bi]
            if y % 7 == 6 and bi + 1 < len(bands) and (x + y) % 2 == 0:
                c = bands[bi + 1]
            px.set(x, y, c)
    for cx, cy, s in [(10, 5, 2.2), (30, 9, 1.8), (55, 4, 2.6), (72, 11, 1.7)]:
        cloud(px, cx, cy, s, "#ffffff", "#d8f0fd")
    for x in range(80):
        top = int(30 + 3 * math.sin(x / 6) + 2 * math.sin(x / 2.7 + 1))
        for y in range(top, 38):
            px.set(x, y, "#b8e6a8" if y == top else "#9ad98f")
        for y in range(38, 45):
            if y == 38:
                c = "#5bc236"
            elif y == 39:
                c = "#3f9a2a" if x % 3 == 0 else "#5bc236"
            else:
                c = "#9a5a2e" if (x + 2 * y) % 5 == 0 else "#b7713e"
            px.set(x, y, c)
    for bx in [4, 40, 58]:
        for dy in range(-2, 1):
            for dx in range(-3, 4):
                if dx * dx / 9 + dy * dy / 4 <= 1.1:
                    px.set(bx + dx, 37 + dy, "#57b84a" if dy < -1 else "#3f9a2a")
    plats = [(9, 30, 6), (21, 25, 6), (35, 20, 5), (47, 27, 7), (62, 21, 5)]
    for x0, y0, w in plats:
        for xx in range(x0, x0 + w):
            px.set(xx, y0, "#e08a4a" if (xx - x0) % 2 else "#cf7a3e")
            px.set(xx, y0 + 1, "#7a3f1e" if (xx - x0) % 3 == 2 else "#b0612f")
    for yy in range(18, 38):
        px.set(74, yy, "#e6e6e6")
    for yy, w in [(18, 3), (19, 2), (20, 1)]:
        for xx in range(75, 75 + w):
            px.set(xx, yy, "#ff4d6d")
    px.set(74, 17, "#ffd23f")
    hero = ["..kkkk..", ".kooook.", "kowwowwk", "kowpowpk", "kooooook", "kcoooock", ".kooook.", ".kk..kk."]
    sprite(px, 22, 17, hero, {"k": "#3a1f12", "o": "#ff8a3d", "w": "#ffffff", "p": "#1b1b2f", "c": "#ff5d6c"})
    vec = ""
    for x0, y0, w in plats:
        for i in range(0, w, 2):
            cx, cy = (x0 + i + .5) * 24 + 12, (y0 - 2) * 24 + 12
            if r.random() < .75:
                vec += f'<circle cx="{cx}" cy="{cy}" r="9" fill="#ffd23f" stroke="#c98f00" stroke-width="3"/><rect x="{cx - 2}" y="{cy - 5}" width="3" height="8" fill="#fff3a6"/>'
    for gx, gy in [(43, 14), (66, 15), (14, 24)]:
        cx, cy = gx * 24, gy * 24
        vec += f'<path d="M{cx},{cy - 16} L{cx + 14},{cy} L{cx},{cy + 16} L{cx - 14},{cy} Z" fill="#4de8ff" stroke="#1aa3c9" stroke-width="3"/>'
    return svg(px.render() + vec)


def neon_labirent():
    r = random.Random(14)
    cols, rows, cs = 26, 14, 62
    ox, oy = (W - cols * cs) / 2, (H - rows * cs) / 2
    opened = set()
    seen = {(0, 0)}
    stack = [(0, 0)]
    while stack:
        c = stack[-1]
        nb = [(c[0] + dx, c[1] + dy) for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]
              if 0 <= c[0] + dx < cols and 0 <= c[1] + dy < rows and (c[0] + dx, c[1] + dy) not in seen]
        if nb:
            n = r.choice(nb)
            opened.add(frozenset((c, n)))
            seen.add(n)
            stack.append(n)
        else:
            stack.pop()
    d = ""
    for x in range(cols):
        for y in range(rows):
            X, Y = ox + x * cs, oy + y * cs
            if y == 0 or frozenset(((x, y), (x, y - 1))) not in opened:
                d += f"M{X:.0f},{Y:.0f} h{cs} "
            if (x == 0 and y != 0) or (x > 0 and frozenset(((x, y), (x - 1, y))) not in opened):
                d += f"M{X:.0f},{Y:.0f} v{cs} "
    d += f"M{ox:.0f},{oy + rows * cs:.0f} h{cols * cs} M{ox + cols * cs:.0f},{oy:.0f} v{(rows - 1) * cs} "
    prev, q = {(0, 0): None}, [(0, 0)]
    while q:
        c = q.pop(0)
        for dx, dy in [(1, 0), (-1, 0), (0, 1), (0, -1)]:
            n = (c[0] + dx, c[1] + dy)
            if n not in prev and frozenset((c, n)) in opened:
                prev[n] = c
                q.append(n)
    path, c = [], (cols - 1, rows - 1)
    while c:
        path.append(c)
        c = prev[c]
    sol = "M" + " L".join(f"{ox + x * cs + cs / 2:.0f},{oy + y * cs + cs / 2:.0f}" for x, y in reversed(path))
    defs = rad("bg", [(0, "#1b0b3d"), (1, "#05040f")], .5, .5, .75) + blur("g8", 7) + blur("g16", 16)
    sx, sy = ox + cs / 2, oy + cs / 2
    ex, ey = ox + (cols - .5) * cs, oy + (rows - .5) * cs
    b = f'<rect width="{W}" height="{H}" fill="url(#bg)"/>'
    b += f'<path d="{d}" stroke="#22e4ff" stroke-width="10" stroke-linecap="round" fill="none" opacity=".75" filter="url(#g8)"/>'
    b += f'<path d="{d}" stroke="#b5f8ff" stroke-width="3.5" stroke-linecap="round" fill="none"/>'
    b += f'<path d="{sol}" stroke="#ff4fd8" stroke-width="5" stroke-linecap="round" stroke-dasharray="1 20" fill="none" opacity=".9"/>'
    b += f'<circle cx="{sx}" cy="{sy}" r="22" fill="#ff4fd8" filter="url(#g16)"/><circle cx="{sx}" cy="{sy}" r="11" fill="#ffc2f2"/>'
    b += f'<circle cx="{ex}" cy="{ey}" r="30" fill="#ffe14d" filter="url(#g16)"/><circle cx="{ex}" cy="{ey}" r="15" fill="#fff6c2"/>'
    return svg(b, defs)

# ---------- ek manzaralar ----------
def gol_yansima():
    r = random.Random(15)
    hz = 650
    defs = lin("sky", [(0, "#4f6fa8"), (.5, "#c9a3b8"), (.85, "#f4c9a8"), (1, "#fde3c2")])
    defs += rad("sun", [(0, "#fff4dc", .9), (1, "#ffe2bd", 0)], 1100, hz - 40, 560, "userSpaceOnUse")
    defs += lin("lake", [(0, "#c7b3c4"), (.3, "#6d7fa6"), (1, "#1d2a45")])
    defs += f'<clipPath id="lc"><rect y="{hz}" width="{W}" height="{H - hz}"/></clipPath>'
    defs += f'<clipPath id="snow"><rect width="{W}" height="350"/></clipPath>'
    fd = ground([(x, min(y, hz)) for x, y in ridge(r, 400, 230, .55, 8)], hz)
    land = f'<path d="{fd}" fill="#7f86ad"/><path d="{fd}" fill="#eef0fa" clip-path="url(#snow)" opacity=".92"/>'
    land += f'<path d="{ground([(x, min(y, hz)) for x, y in ridge(r, 530, 120, .5, 8)], hz)}" fill="#55608a"/>'
    land += f'<path d="{ground([(x, min(y, hz)) for x, y in ridge(r, 610, 50, .5, 8)], hz)}" fill="#36405f"/>'
    xs = [r.uniform(-30, 640) for _ in range(45)] + [r.uniform(1360, W + 30) for _ in range(40)]
    trees = "".join(pine(x, hz + 2, h, h * r.uniform(.32, .42))
                    for x in xs for h in [r.uniform(50, 150) * (1.25 if x < 220 or x > 1700 else .8)])
    land += f'<path d="{trees}" fill="#1c2438"/>'
    b = f'<rect width="{W}" height="{hz}" fill="url(#sky)"/><rect width="{W}" height="{hz}" fill="url(#sun)"/>'
    b += f'<g id="land">{land}</g>'
    b += f'<rect y="{hz}" width="{W}" height="{H - hz}" fill="url(#lake)"/>'
    b += f'<g clip-path="url(#lc)"><g opacity=".45" transform="translate(0,{2 * hz}) scale(1,-1)"><use href="#land"/></g></g>'
    for y in range(hz + 6, H, 9):
        t = (y - hz) / (H - hz)
        for _ in range(4):
            b += (f'<rect x="{r.uniform(-100, W):.0f}" y="{y}" width="{r.uniform(80, 360) * (1 + t):.0f}" '
                  f'height="{1.5 + t * 2:.1f}" fill="#fff1e0" opacity="{r.uniform(.05, .16):.2f}"/>')
    b += f'<rect y="{hz - 1}" width="{W}" height="3" fill="#fde9d0" opacity=".5"/>'
    return svg(b, defs)


def lavanta():
    r = random.Random(16)
    hz = 560
    vx = 960
    defs = lin("sky", [(0, "#3b2d6e"), (.45, "#a0559a"), (.8, "#f08a6c"), (1, "#ffc98a")])
    defs += rad("sun", [(0, "#fff0c8", .95), (.3, "#ffc48a", .5), (1, "#ff9a6a", 0)], 1240, hz - 30, 560, "userSpaceOnUse")
    defs += lin("row", [(0, "#a88ad8"), (1, "#6a43a8")])
    b = f'<rect width="{W}" height="{hz}" fill="url(#sky)"/><rect width="{W}" height="{hz}" fill="url(#sun)"/>'
    b += f'<circle cx="1240" cy="{hz - 30}" r="70" fill="#fff2cf"/>'
    b += f'<path d="{ground([(x, min(y, hz)) for x, y in ridge(r, hz - 40, 45, .5, 7)], hz)}" fill="#7a4f7f"/>'
    b += f'<path d="{ground([(x, min(y, hz)) for x, y in ridge(r, hz - 12, 20, .5, 7)], hz)}" fill="#55395e"/>'
    # yalnız ağaç
    b += (f'<rect x="512" y="{hz - 70}" width="10" height="72" fill="#2a1c35"/>'
          + "".join(f'<circle cx="{517 + dx}" cy="{hz - 92 + dy}" r="{rr}" fill="#2a1c35"/>'
                    for dx, dy, rr in [(0, 0, 34), (-28, 12, 24), (28, 10, 26), (-12, -22, 24), (16, -20, 22)]))
    b += f'<rect y="{hz}" width="{W}" height="{H - hz}" fill="#2c3a26"/>'
    rows, dots = "", ""
    for i in range(-30, 31):
        xb = vx + i * 150
        xt = vx + i * 1.4
        rows += f"M{xt - .5:.1f},{hz} L{xt + .5:.1f},{hz} L{xb + 52:.1f},{H} L{xb - 52:.1f},{H} Z "
        for _ in range(30):
            t = r.uniform(.08, 1) ** .7
            x = xt + (xb - xt) * t + r.uniform(-48, 48) * t
            y = hz + (H - hz) * t
            dots += (f'<circle cx="{x:.1f}" cy="{y + r.uniform(-6, 6) * t:.1f}" r="{1 + 5 * t:.1f}" '
                     f'fill="{r.choice(["#c7a8f0", "#b48ae6", "#e0c8ff"])}" opacity="{r.uniform(.5, .95):.2f}"/>')
    b += f'<path d="{rows}" fill="url(#row)"/>' + dots
    b += f'<rect y="{hz}" width="{W}" height="40" fill="#f2a07a" opacity=".18"/>'
    return svg(b, defs)


def karli_daglar():
    r = random.Random(17)
    defs = lin("sky", [(0, "#0b1430"), (.6, "#2b4a7c"), (1, "#7d9cc8")])
    defs += rad("mg", [(0, "#e8eeff", .45), (1, "#e8eeff", 0)], 1500, 190, 300, "userSpaceOnUse")
    defs += rad("win", [(0, "#ffcf6b", .7), (1, "#ffcf6b", 0)], 760, 905, 120, "userSpaceOnUse")
    defs += lin("snow", [(0, "#e7eef9"), (1, "#a9bad6")])
    b = f'<rect width="{W}" height="{H}" fill="url(#sky)"/>' + stars(r, 220, 0, 520, .4, 1.4)
    b += '<rect width="1920" height="1080" fill="url(#mg)"/><circle cx="1500" cy="190" r="46" fill="#f4f6ff"/>'

    def jag(a, c, n=9, amp=18):
        pts = []
        for k in range(n + 1):
            t = k / n
            off = r.uniform(-amp, amp) if 0 < k < n else 0
            pts.append((a[0] + (c[0] - a[0]) * t + off, a[1] + (c[1] - a[1]) * t + off * .4))
        return pts

    for base, peaks, lit, shade in [(760, [(260, 300), (720, 250), (1180, 330), (1660, 270)], "#c9d5ec", "#7d8fb5"),
                                    (860, [(80, 470), (520, 420), (980, 470), (1440, 430), (1880, 480)], "#e3eaf7", "#8fa2c6")]:
        for px_, py in peaks:
            wl, wr = r.uniform(300, 420), r.uniform(300, 420)
            sx = px_ + r.uniform(-40, 40)
            left, right = jag((px_, py), (px_ - wl, base)), jag((px_, py), (px_ + wr, base))
            spine = jag((px_, py), (sx, base), 6, 26)
            b += '<path d="M' + " L".join(f"{x:.1f},{y:.1f}" for x, y in left + spine[::-1]) + f'Z" fill="{lit}"/>'
            b += '<path d="M' + " L".join(f"{x:.1f},{y:.1f}" for x, y in right + spine[::-1]) + f'Z" fill="{shade}"/>'
        b += f'<rect y="{base - 2}" width="{W}" height="{H - base}" fill="{shade}"/>'
    hill = [(-100 + k * (W + 200) / 6, 880 + r.uniform(-40, 40)) for k in range(7)]
    b += f'<path d="{smooth(hill)} L{W + 100},{H} L-100,{H} Z" fill="url(#snow)"/>'
    d = "".join(pine(x, 900 + r.uniform(-20, 30), h, h * .38)
                for x, h in [(r.uniform(-40, W + 40), r.uniform(60, 170)) for _ in range(55)] if not 640 < x < 900)
    b += f'<path d="{d}" fill="#16233b"/>'
    b += '<rect width="1920" height="1080" fill="url(#win)"/>'
    b += ('<rect x="700" y="870" width="130" height="80" fill="#3b2a2a"/><path d="M684,872 L765,810 L846,872 Z" fill="#eef3fb"/>'
          '<rect x="745" y="892" width="34" height="30" fill="#ffcf6b"/><rect x="760" y="892" width="3" height="30" fill="#3b2a2a"/>'
          '<rect x="800" y="822" width="16" height="34" fill="#3b2a2a"/>')
    b += f'<path d="{smooth([(-100, 990), (500, 960), (1100, 1000), (W + 100, 970)])} L{W + 100},{H} L-100,{H} Z" fill="#eef3fb"/>'
    b += "".join(f'<circle cx="{r.uniform(0, W):.0f}" cy="{r.uniform(0, H):.0f}" r="{r.uniform(1, 3.2):.1f}" fill="#fff" opacity="{r.uniform(.3, .85):.2f}"/>'
                 for _ in range(260))
    return svg(b, defs)


def palm(x, base, h, lean, col):
    tx, ty = x + lean, base - h
    o = (f'<path d="M{x},{base} Q{x + lean * .15:.0f},{base - h * .55:.0f} {tx},{ty}" stroke="{col}" '
         f'stroke-width="{h * .045:.1f}" fill="none" stroke-linecap="round"/>')
    for a in [-170, -140, -110, -75, -40, -15, 15]:
        ar = math.radians(a)
        L = h * .42
        ex, ey = tx + math.cos(ar) * L, ty + math.sin(ar) * L * .55 + L * .35
        mx, my = tx + math.cos(ar) * L * .5, ty + math.sin(ar) * L * .5 - L * .12
        nx, ny = -math.sin(ar) * L * .09, math.cos(ar) * L * .09
        o += (f'<path d="M{tx:.0f},{ty:.0f} Q{mx + nx:.0f},{my + ny:.0f} {ex:.0f},{ey:.0f} '
              f'Q{mx - nx:.0f},{my - ny:.0f} {tx:.0f},{ty:.0f}Z" fill="{col}"/>')
    return o


def tropik_ada():
    r = random.Random(18)
    hz = 700
    sx = 820
    defs = lin("sky", [(0, "#2a1b5e"), (.45, "#c2477a"), (.8, "#ff8a52"), (1, "#ffc46b")])
    defs += lin("sea", [(0, "#ff9a62"), (.12, "#a8467a"), (1, "#1d1240")])
    defs += rad("sun", [(0, "#fff0c0", .95), (.3, "#ffb36b", .55), (1, "#ff7a5a", 0)], sx, hz - 20, 640, "userSpaceOnUse")
    b = f'<rect width="{W}" height="{hz}" fill="url(#sky)"/><rect width="{W}" height="{hz}" fill="url(#sun)"/>'
    b += f'<circle cx="{sx}" cy="{hz - 30}" r="110" fill="#fff1c9"/>'
    b += f'<rect y="{hz}" width="{W}" height="{H - hz}" fill="url(#sea)"/>'
    for y in range(hz + 3, H, 6):
        t = (y - hz) / (H - hz)
        for _ in range(2):
            w = r.uniform(30, 170) * (.5 + t * 2.4)
            cx = sx + r.gauss(0, 50 + 170 * t)
            b += (f'<rect x="{cx - w / 2:.1f}" y="{y}" width="{w:.1f}" height="{2 + t * 3:.1f}" rx="1.5" '
                  f'fill="#ffd8a0" opacity="{r.uniform(.15, .6) * (1 - t * .5):.2f}"/>')
    col = "#1a0d22"
    isl = [(1180 + k * 50, hz - 40 * math.sin(math.pi * k / 16) - r.uniform(0, 8)) for k in range(17)]
    b += '<path d="M' + " L".join(f"{x:.0f},{y:.0f}" for x, y in isl) + f' L{W + 20},{hz} L{W + 20},{hz + 14} L1180,{hz + 14} Z" fill="{col}"/>'
    b += f'<rect x="1580" y="{hz - 14}" width="360" height="30" fill="{col}"/>'
    for x, h, lean in [(1330, 330, -60), (1450, 420, 30), (1560, 300, 80), (1760, 380, -40), (1880, 280, 40)]:
        b += palm(x, hz - 20, h, lean, col)
    b += (f'<path d="M300,{hz - 8} L360,{hz - 8} L352,{hz} L308,{hz} Z M330,{hz - 10} L330,{hz - 70} L362,{hz - 14} Z" fill="{col}" opacity=".85"/>')
    for bx, by, s in [(560, 300, 14), (610, 330, 10), (520, 350, 9), (1040, 240, 12)]:
        b += f'<path d="M{bx - s},{by} Q{bx - s / 2},{by - s * .6} {bx},{by} Q{bx + s / 2},{by - s * .6} {bx + s},{by}" stroke="{col}" stroke-width="3" fill="none"/>'
    return svg(b, defs)


def kiraz_bahcesi():
    r = random.Random(19)
    defs = lin("sky", [(0, "#9cc7ee"), (.65, "#f6d6e2"), (1, "#fde9ef")])
    b = f'<rect width="{W}" height="{H}" fill="url(#sky)"/>'
    b += f'<path d="{ground(ridge(r, 470, 110, .5, 8))}" fill="#c3cbe6"/>'
    blossom = ["#ffc1d6", "#ff9fbf", "#ffd9e6", "#f7a8c8", "#ffe6ee"]

    def tree(x, base, s):
        o = f'<path d="M{x},{base} C{x - 6 * s:.0f},{base - 60 * s:.0f} {x + 8 * s:.0f},{base - 100 * s:.0f} {x},{base - 140 * s:.0f}" stroke="#5b3a3a" stroke-width="{10 * s:.1f}" fill="none" stroke-linecap="round"/>'
        ends = []
        for a in [-150, -115, -70, -35]:
            ar = math.radians(a)
            ex, ey = x + math.cos(ar) * 110 * s, base - 120 * s + math.sin(ar) * 80 * s
            o += f'<path d="M{x},{base - 100 * s:.0f} Q{(x + ex) / 2:.0f},{base - 140 * s:.0f} {ex:.0f},{ey:.0f}" stroke="#5b3a3a" stroke-width="{5 * s:.1f}" fill="none" stroke-linecap="round"/>'
            ends.append((ex, ey))
        ends.append((x, base - 160 * s))
        for ex, ey in ends:
            for _ in range(16):
                o += (f'<circle cx="{ex + r.gauss(0, 34 * s):.0f}" cy="{ey + r.gauss(0, 22 * s):.0f}" r="{r.uniform(10, 24) * s:.1f}" '
                      f'fill="{r.choice(blossom)}" opacity="{r.uniform(.75, 1):.2f}"/>')
        return o

    for i, (base, col, n, s0) in enumerate([(640, "#bcd9a8", 5, .45), (760, "#9cc98a", 4, .7), (880, "#7db46f", 3, 1.0), (1000, "#5f9a58", 2, 1.4)]):
        pts = [(-100 + k * (W + 200) / 5, base + r.uniform(-50, 50)) for k in range(6)]
        b += f'<path d="{smooth(pts)} L{W + 100},{H} L-100,{H} Z" fill="{col}"/>'
        for _ in range(n):
            x = r.uniform(60, W - 60)
            k = min(4, max(0, int((x + 100) / ((W + 200) / 5))))
            t = (x - pts[k][0]) / ((W + 200) / 5)
            y = pts[k][1] + (pts[min(5, k + 1)][1] - pts[k][1]) * t + 14
            b += tree(x, y, s0 * r.uniform(.85, 1.15))
    for _ in range(170):
        x, y = r.uniform(0, W), r.uniform(0, H)
        b += (f'<ellipse cx="{x:.0f}" cy="{y:.0f}" rx="{r.uniform(3, 7):.1f}" ry="{r.uniform(2, 4):.1f}" '
              f'transform="rotate({r.uniform(0, 180):.0f} {x:.0f} {y:.0f})" fill="{r.choice(blossom)}" opacity="{r.uniform(.5, .9):.2f}"/>')
    return svg(b, defs)


# ---------- ek oyun temalı ----------
def sky_bands(px, colors, rows_per, w=160, h=90):
    for y in range(h):
        bi = min(len(colors) - 1, y // rows_per)
        for x in range(w):
            c = colors[bi]
            if y % rows_per == rows_per - 1 and bi + 1 < len(colors) and (x + y) % 2 == 0:
                c = colors[bi + 1]
            px.set(x, y, c)


def piksel_kale():
    r = random.Random(20)
    px = Pix(12)
    sky_bands(px, ["#0c0b2a", "#141236", "#1d1942", "#28204f", "#352a5c", "#45336a", "#55407a"], 10)
    for _ in range(140):
        px.set(r.randrange(160), r.randrange(55), r.choice(["#ffffff", "#c9c2ff", "#8f86c9"]))
    disc(px, 30, 18, 9, "#f3efd2")
    for cx, cy, rr in [(27, 15, 1.6), (33, 21, 1.2), (31, 13, 1)]:
        disc(px, cx, cy, rr, "#d9d3ad")
    for x in range(160):
        top = int(62 + 4 * math.sin(x / 11) + 2 * math.sin(x / 4.3))
        for y in range(top, 90):
            px.set(x, y, "#231c45")
    for x in range(160):
        top = int(74 - 9 * math.exp(-((x - 104) / 30) ** 2) + 1.5 * math.sin(x / 5))
        for y in range(top, 90):
            px.set(x, y, "#16112d" if y > top else "#2c2452")
    wall, dark, roof = "#2f2752", "#0d0a1f", "#5a2f6e"
    for x in range(84, 126):
        for y in range(46, 66):
            px.set(x, y, wall)
        if x % 3 != 1:
            px.set(x, 45, wall)
    for x0, x1, top in [(78, 88, 34), (122, 132, 34), (98, 112, 26)]:
        for x in range(x0, x1):
            for y in range(top, 66):
                px.set(x, y, wall)
        mid, half = (x0 + x1 - 1) / 2, (x1 - x0) / 2 + 1
        for k in range(int(half) + 3):
            for x in range(int(mid - half + k * .75), int(mid + half - k * .75) + 1):
                px.set(x, top - 1 - k, roof)
        fy = top - int(half) - 5
        for y in range(fy, fy + 5):
            px.set(int(mid), y, "#cfc8e8")
        for x in range(int(mid) + 1, int(mid) + 4):
            px.set(x, fy, "#ff4d6d"); px.set(x, fy + 1, "#ff4d6d")
    for x in range(101, 109):
        for y in range(56, 66):
            if (x - 105) ** 2 / 16 + (y - 66) ** 2 / 100 <= 1:
                px.set(x, y, dark)
    for _ in range(16):
        x, y = r.choice([(r.randrange(80, 87), r.randrange(37, 60)), (r.randrange(124, 131), r.randrange(37, 60)),
                         (r.randrange(100, 111), r.randrange(30, 52)), (r.randrange(88, 122), r.randrange(48, 56))])
        if (x + y) % 2 == 0:
            px.set(x, y, "#ffcc5c"); px.set(x, y + 1, "#ffb347")
    for bx, by in [(50, 30), (58, 26), (64, 33)]:
        sprite(px, bx, by, ["k...k", "kk.kk", ".kkk."], {"k": "#0a0818"})
    return svg(px.render())


def piksel_zindan():
    r = random.Random(21)
    px = Pix(12)
    bricks = ["#3b3f5c", "#363a55", "#41456a", "#33364f"]
    for y in range(72):
        for x in range(160):
            row = y // 5
            off = 5 if row % 2 else 0
            mortar = y % 5 == 4 or (x + off) % 10 == 9
            px.set(x, y, "#202237" if mortar else bricks[(row * 7 + (x + off) // 10 * 3) % 4])
    for y in range(72, 90):
        for x in range(160):
            band = (y - 72) // 4
            seam = (y - 72) % 4 == 3 or (x + band * 3) % 12 == 0
            px.set(x, y, "#1a1b2c" if seam else ("#2c2e44" if band % 2 else "#30324a"))
    for x in range(160):
        px.set(x, 72, "#4a4e70")
    for tx in (40, 120):
        sprite(px, tx - 2, 32, ["kkkkk", ".kkk.", "..k..", "..k..", ".kkk."], {"k": "#1b1d2e"})
        sprite(px, tx - 3, 23, ["...y...", "..yoy..", ".yoroy.", ".yorry.", "yorrroy", ".yorry.", "..yoy..", "...k..."],
               {"y": "#ffe66b", "o": "#ff9a3d", "r": "#ff4d3d", "k": "#1b1d2e"})
    chest = ["..kkkkkkkkkkkk..", ".kbbbbbbbbbbbbk.", "kbbbbbbbbbbbbbbk", "kggggggggggggggk", "kbbbbbbyybbbbbbk",
             "kbbbbbbyybbbbbbk", "kbbbbbbbbbbbbbbk", "kggggggggggggggk", "kbbbbbbbbbbbbbbk", "kkkkkkkkkkkkkkkk"]
    sprite(px, 72, 62, chest, {"k": "#2a1608", "b": "#9a5a2e", "g": "#f2c14e", "y": "#fff2a8"})
    for cx in (60, 100):
        for y in range(0, 22):
            if y % 3 != 2:
                px.set(cx, y, "#8a8fb0")
    defs = (rad("t1", [(0, "#ffb347", .55), (.4, "#ff8a3d", .18), (1, "#ff8a3d", 0)], 480, 330, 460, "userSpaceOnUse")
            + rad("t2", [(0, "#ffb347", .55), (.4, "#ff8a3d", .18), (1, "#ff8a3d", 0)], 1440, 330, 460, "userSpaceOnUse")
            + rad("vig", [(0, "#000000", 0), (.65, "#000000", .1), (1, "#000000", .7)], .5, .5, .75)
            + rad("gold", [(0, "#ffe27a", .4), (1, "#ffe27a", 0)], 960, 790, 220, "userSpaceOnUse"))
    over = ''.join(f'<rect width="{W}" height="{H}" fill="url(#{g})"/>' for g in ("t1", "t2", "gold", "vig"))
    return svg(px.render() + over, defs)


def voksel_ada():
    r = random.Random(22)
    s = 48
    ox, oy = 960, 300
    defs = lin("sky", [(0, "#5fb4ee"), (.7, "#bfe3fb"), (1, "#e6f5ff")]) + blur("cb", 18)
    defs += lin("fall", [(0, "#7fd4ff", .9), (1, "#7fd4ff", 0)])

    def P(i, j, k):
        return (ox + (i - j) * s, oy + (i + j) * s / 2 - k * s)

    def poly(pts, c):
        return '<path d="M' + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts) + f'Z" fill="{c}"/>'

    def cube(i, j, k, top, left, right):
        return (poly([P(i, j, k + 1), P(i + 1, j, k + 1), P(i + 1, j + 1, k + 1), P(i, j + 1, k + 1)], top)
                + poly([P(i, j + 1, k + 1), P(i + 1, j + 1, k + 1), P(i + 1, j + 1, k), P(i, j + 1, k)], left)
                + poly([P(i + 1, j, k + 1), P(i + 1, j + 1, k + 1), P(i + 1, j + 1, k), P(i + 1, j, k)], right))

    N, C, R = 13, 6, 6.2
    blocks = {}
    tops = {}
    for i in range(N):
        for j in range(N):
            d = math.hypot(i - C, j - C) + r.uniform(-.4, .4)
            if d > R:
                continue
            h = 3 + (1 if d < 3 and r.random() < .5 else 0)
            depth = int((R - d) * 1.4) + 1
            tops[(i, j)] = h
            for k in range(-depth, h + 1):
                if k == h:
                    c = ("#86df5f", "#5cb04a", "#4a9a3c")
                elif k >= h - 2:
                    c = ("#a06a45", "#8b5a3c", "#6f4630")
                else:
                    c = ("#8c91a3", "#6f7487", "#5a5f72")
                blocks[(i, j, k)] = c
    for (i, j) in [(5, 7), (6, 7)]:
        if (i, j) in tops:
            h = tops[(i, j)]
            blocks[(i, j, h)] = ("#6fd0ff", "#4fb0e0", "#3c96c6")
    for (ti, tj) in [(4, 4), (8, 5), (6, 9)]:
        if (ti, tj) not in tops:
            continue
        h = tops[(ti, tj)]
        for k in (h + 1, h + 2):
            blocks[(ti, tj, k)] = ("#a8774e", "#8a5f3c", "#6e4a2e")
        for di in (-1, 0, 1):
            for dj in (-1, 0, 1):
                for k in (h + 3, h + 4):
                    if k == h + 4 and (di or dj) and r.random() < .5:
                        continue
                    blocks[(ti + di, tj + dj, k)] = ("#4cc060", "#36a04a", "#2a843c")
    items = sorted(blocks.items(), key=lambda kv: (kv[0][0] + kv[0][1] + kv[0][2], kv[0][2]))
    body = "".join(cube(i, j, k, *c) for (i, j, k), c in items
                   if not ((i + 1, j, k) in blocks and (i, j + 1, k) in blocks and (i, j, k + 1) in blocks))
    b = f'<rect width="{W}" height="{H}" fill="url(#sky)"/>'
    b += '<g filter="url(#cb)" fill="#ffffff" opacity=".85">' + "".join(
        f'<ellipse cx="{x}" cy="{y}" rx="{rx}" ry="{ry}"/>' for x, y, rx, ry in
        [(260, 220, 180, 50), (360, 250, 140, 40), (1600, 160, 200, 55), (1500, 190, 130, 40), (900, 120, 160, 36), (1750, 820, 200, 50), (180, 880, 220, 60)]) + "</g>"
    for cx, cy, sc in [(250, 600, .7), (1680, 420, .8)]:
        g = ""
        for (i, j, k) in [(0, 0, 0), (1, 0, 0), (0, 1, 0), (1, 1, 0), (0, 0, -1), (1, 1, -1), (0, 0, 1)]:
            pts = lambda a, b_, c_: (cx + (a - b_) * s * sc, cy + (a + b_) * s * sc / 2 - c_ * s * sc)
            g += ('<path d="M' + " L".join(f"{x:.1f},{y:.1f}" for x, y in [pts(i, j, k + 1), pts(i + 1, j, k + 1), pts(i + 1, j + 1, k + 1), pts(i, j + 1, k + 1)]) + 'Z" fill="#9bdc84"/>'
                  + '<path d="M' + " L".join(f"{x:.1f},{y:.1f}" for x, y in [pts(i, j + 1, k + 1), pts(i + 1, j + 1, k + 1), pts(i + 1, j + 1, k), pts(i, j + 1, k)]) + 'Z" fill="#8aa0b8"/>'
                  + '<path d="M' + " L".join(f"{x:.1f},{y:.1f}" for x, y in [pts(i + 1, j, k + 1), pts(i + 1, j + 1, k + 1), pts(i + 1, j + 1, k), pts(i + 1, j, k)]) + 'Z" fill="#7488a0"/>')
        b += f'<g opacity=".7">{g}</g>'
    fx, fy = P(C + 6.3, C, 3)
    b += f'<rect x="{fx - 14:.0f}" y="{fy:.0f}" width="28" height="{H - fy:.0f}" fill="url(#fall)"/>'
    b += body
    return svg(b, defs)


def tel_daglar():
    r = random.Random(23)
    hz = 520
    defs = lin("sky", [(0, "#02060f"), (.7, "#06243a"), (1, "#0b4a5a")]) + blur("g5", 5) + blur("g30", 30)
    defs += lin("floor", [(0, "#04202b"), (1, "#010509")])
    b = f'<rect width="{W}" height="{hz}" fill="url(#sky)"/>' + stars(r, 160, 0, hz - 60, .4, 1.4, ("#ffffff", "#9ffcff"))
    b += '<circle cx="1420" cy="250" r="110" fill="#5ff3ff" opacity=".35" filter="url(#g30)"/><circle cx="1420" cy="250" r="92" fill="#04121c" stroke="#8ffcff" stroke-width="4"/>'
    for k in range(1, 7):
        b += f'<rect x="1328" y="{250 + k * 12}" width="184" height="{2 + k * .6:.1f}" fill="#5ff3ff" opacity=".35"/>'
    b += f'<rect y="{hz}" width="{W}" height="{H - hz}" fill="url(#floor)"/>'

    def height(x, z):
        side = max(0.0, (abs(x) - 1.5) / 9) ** 1.3
        return (1.5 * math.sin(x * .45 + z * .21) + 1.1 * math.sin(x * .17 - z * .33) + .9 * math.sin(z * .55 + 1) + 2.2) * side * 1.25

    F, cam = 820, 2.6
    zs = [1.4 * 1.09 ** n for n in range(46)]
    xs = [x * .5 for x in range(-44, 45)]

    def proj(x, z):
        return 960 + x / z * F, hz + (cam - height(x, z)) / z * F

    d = ""
    for z in zs:
        pts = [proj(x, z) for x in xs]
        d += "M" + " L".join(f"{px_:.1f},{py:.1f}" for px_, py in pts) + " "
    for x in xs[::2]:
        pts = [proj(x, z) for z in zs]
        d += "M" + " L".join(f"{px_:.1f},{py:.1f}" for px_, py in pts) + " "
    b += f'<g clip-path="url(#fl)"><path d="{d}" stroke="#14e3ff" stroke-width="5" opacity=".45" filter="url(#g5)" fill="none"/>'
    b += f'<path d="{d}" stroke="#9ffcff" stroke-width="1.3" fill="none" opacity=".9"/></g>'
    defs += f'<clipPath id="fl"><rect y="{hz - 400}" width="{W}" height="{H}"/></clipPath>'
    b += f'<rect y="{hz - 2}" width="{W}" height="4" fill="#9ffcff" opacity=".6" filter="url(#g5)"/>'
    return svg(b, defs)


def piksel_kis():
    r = random.Random(24)
    px = Pix(12)
    sky_bands(px, ["#2d2a5e", "#3f3470", "#5a3f80", "#83508a", "#b8668a", "#e48a82", "#f6b28a"], 8)
    for x in range(160):
        top = int(48 + 7 * math.sin(x / 13 + 1) + 3 * math.sin(x / 5))
        for y in range(top, 90):
            px.set(x, y, "#e9eefb" if y < top + 2 else "#7b7fae")
    for x in range(160):
        top = int(66 + 2 * math.sin(x / 9) + math.sin(x / 3.1))
        for y in range(top, 90):
            px.set(x, y, "#f4f7ff" if y == top else ("#dfe7f8" if (x + y) % 9 else "#c9d4ee"))

    def house(x0, w, h, wall, base=72):
        top = base - h
        for x in range(x0, x0 + w):
            for y in range(top, base):
                px.set(x, y, wall)
        half = w // 2 + 2
        for k in range(half + 1):
            for x in range(x0 - 2 + k, x0 + w + 2 - k):
                px.set(x, top - 1 - k, "#f4f7ff" if k < 2 or x in (x0 - 2 + k, x0 + w + 1 - k) else "#7a3b3b")
        for wx in range(x0 + 2, x0 + w - 2, 5):
            for y in range(top + 3, top + 6):
                px.set(wx, y, "#ffd36b"); px.set(wx + 1, y, "#ffb347")
        cx = x0 + w - 4
        for y in range(top - half + 1, top - 1):
            px.set(cx, y, "#4a3030")
        for k in range(6):
            px.set(cx + k // 2, top - half - 1 - k, r.choice(["#c9c2d8", "#a9a2bd"]))

    for x0, w, h, wall in [(14, 16, 10, "#8a5a3b"), (46, 20, 12, "#6b4a7a"), (96, 14, 9, "#8a3b3b"), (124, 18, 11, "#5a6b8a")]:
        house(x0, w, h, wall)
    for tx in [6, 38, 74, 86, 114, 150]:
        for k in range(12):
            hw = k // 2 + 1
            for x in range(tx - hw, tx + hw + 1):
                px.set(x, 60 + k, "#f4f7ff" if k % 4 == 0 and abs(x - tx) == hw else "#1f4a3a")
        px.set(tx, 72, "#4a3020"); px.set(tx, 73, "#4a3020")
    for _ in range(260):
        px.set(r.randrange(160), r.randrange(88), r.choice(["#ffffff", "#e6ecff", "#cfd9ff"]))
    return svg(px.render())


SCENES = [
    ("dag-gunbatimi", dag_gunbatimi), ("kuzey-isiklari", kuzey_isiklari), ("okyanus-ay", okyanus_ay),
    ("col-kumullari", col_kumullari), ("sisli-orman", sisli_orman), ("samanyolu", samanyolu), ("balonlar", balonlar),
    ("retro-ufuk", retro_ufuk), ("piksel-tepeler", piksel_tepeler), ("piksel-uzay", piksel_uzay),
    ("kumanda-deseni", kumanda_deseni), ("neon-sehir", neon_sehir), ("platform-oyunu", platform_oyunu),
    ("neon-labirent", neon_labirent),
    ("gol-yansima", gol_yansima), ("lavanta", lavanta), ("karli-daglar", karli_daglar), ("tropik-ada", tropik_ada),
    ("kiraz-bahcesi", kiraz_bahcesi), ("piksel-kale", piksel_kale), ("piksel-zindan", piksel_zindan),
    ("voksel-ada", voksel_ada), ("tel-daglar", tel_daglar), ("piksel-kis", piksel_kis),
]

if __name__ == "__main__":
    for name, fn in SCENES:
        data = fn()
        with open(os.path.join(OUT, name + ".svg"), "w") as f:
            f.write(data)
        print(f"{name}.svg  {len(data) // 1024} KB")
    with open(os.path.join(OUT, "_onizleme.html"), "w") as f:
        f.write('<!doctype html><body style="margin:0;background:#111;display:grid;grid-template-columns:repeat(4,1fr);gap:8px;padding:8px">'
                + "".join(f'<img src="{n}.svg" style="width:100%;aspect-ratio:16/9;object-fit:cover" title="{n}">' for n, _ in SCENES)
                + "</body>")
