#!/usr/bin/env python3
"""
ripples.py - random "ripples and tiles" ink drawing generator.

Inspired by a pen sketch: a black field of rounded paper-coloured tiles,
broken up by clusters of concentric ripple circles, with the tiles
shrinking to dots as they crowd the ripples, and a patch where the
grid dissolves into bare paper with fine ink lines bleeding out.

Optional extras: --foxing ages the paper like an old map or book (rusty
spots, speckles, toned edges, the odd tide-mark), --torn rips the sheet's
edges at random, and --monster adds a randomly built sea serpent, hydra or
kraken in a patch of plain tiles (scaled to fit, or left out if there's no
room). Each extra has its own random stream, so a seed's drawing is the same
with or without them.

Usage examples (from the repo root):
    python3 ripples/ripples.py                       # random seed, printed
    python3 ripples/ripples.py --seed 42 --cols 40 --rows 56
    python3 ripples/ripples.py --count 6             # a batch of six seeds
    python3 ripples/ripples.py --foxing 0.6          # aged, foxed paper
    python3 ripples/ripples.py --torn --monster      # torn sheet with a sea monster
    python3 ripples/ripples.py --seed 7 -o art.png   # art.png and art.svg

Writes ripples_<seed>[_monster][_foxed][_torn].svg in the current directory
(or -o FILE), and a PNG alongside if cairosvg is installed. The monster
needs shapely.
"""
import argparse
import math
import random

import numpy as np

INK = "#141414"
PAPER = "#f1e9d6"


# --------------------------------------------------------------- noise ----
def value_noise(rows, cols, scale, rng):
    """Smooth 0..1 noise field via bicubic-ish (smoothstep) value noise."""
    gr = int(rows / scale) + 3
    gc = int(cols / scale) + 3
    grid = rng.random((gr, gc))
    out = np.zeros((rows, cols))
    for r in range(rows):
        for c in range(cols):
            y, x = r / scale, c / scale
            y0, x0 = int(y), int(x)
            fy, fx = y - y0, x - x0
            fy = fy * fy * (3 - 2 * fy)
            fx = fx * fx * (3 - 2 * fx)
            a = grid[y0, x0] * (1 - fx) + grid[y0, x0 + 1] * fx
            b = grid[y0 + 1, x0] * (1 - fx) + grid[y0 + 1, x0 + 1] * fx
            out[r, c] = a * (1 - fy) + b * fy
    out -= out.min()
    out /= max(out.max(), 1e-9)
    return out


def sample(field, x, y, s):
    r = min(max(int(y / s), 0), field.shape[0] - 1)
    c = min(max(int(x / s), 0), field.shape[1] - 1)
    return field[r, c]


# ------------------------------------------------------------- helpers ----
def wobbly_ring(cx, cy, r, rnd, wobble, n=72):
    """Closed path for a slightly hand-drawn circle."""
    a2, a3 = rnd.uniform(0, wobble), rnd.uniform(0, wobble * 0.6)
    p2, p3 = rnd.uniform(0, 6.3), rnd.uniform(0, 6.3)
    pts = []
    for i in range(n):
        t = 2 * math.pi * i / n
        rr = r * (1 + a2 * math.sin(2 * t + p2) + a3 * math.sin(3 * t + p3))
        pts.append(f"{cx + rr * math.cos(t):.2f},{cy + rr * math.sin(t):.2f}")
    return "M" + " L".join(pts) + " Z"


def fmt(v):
    return f"{v:.2f}"


# ----------------------------------------------------------- torn edge ----
def _noise1d(length, step, rnd):
    knots = [rnd.uniform(-1, 1) for _ in range(int(length / step) + 3)]
    def f(p):
        i = int(p / step)
        t = p / step - i
        t = t * t * (3 - 2 * t)
        return knots[i] * (1 - t) + knots[i + 1] * t
    return f


def torn_outline(TW, TH, margin, s, rnd):
    """Polygon for a randomly torn sheet: each side gets its own roughness,
    with the odd deep bite and maybe a corner ripped off."""
    per = 2 * (TW + TH)
    big = _noise1d(per, rnd.uniform(60, 140), rnd)
    mid = _noise1d(per, rnd.uniform(12, 25), rnd)
    fine = _noise1d(per, rnd.uniform(5, 9), rnd)
    # roughness per side: 0 = clean-ish cut, 1 = ragged tear
    amp = [rnd.choice([0.1, 0.5, 1.0, 1.0, 1.6]) for _ in range(4)]
    bites = []
    for _ in range(rnd.choice([0, 1, 1, 2, 2, 3])):
        bites.append((rnd.uniform(0, per), rnd.uniform(15, 80),
                      margin * 0.5 + s * rnd.uniform(0.5, 5)))
    corners = [(0, 0), (TW, 0), (TW, TH), (0, TH)]
    sides = [((0, 0), (TW, 0), (0, 1)), ((TW, 0), (TW, TH), (-1, 0)),
             ((TW, TH), (0, TH), (0, -1)), ((0, TH), (0, 0), (1, 0))]
    lens = [TW, TH, TW, TH]
    pts, p0 = [], 0.0
    for k, ((x0, y0), (x1, y1), (nx, ny)) in enumerate(sides):
        L = lens[k]
        n = int(L / 2.5)
        for i in range(n):
            t = i / n
            p = p0 + t * L
            # blend amplitude into neighbouring sides near corners
            a = amp[k]
            if t < 0.06:
                a = amp[k - 1] + (amp[k] - amp[k - 1]) * (0.5 + t / 0.12)
            elif t > 0.94:
                a = amp[k] + (amp[(k + 1) % 4] - amp[k]) * ((t - 0.94) / 0.12)
            d = margin * 0.45 + a * (margin * 0.45 * big(p) + margin * 0.2 * mid(p)) \
                + (0.5 + 2.0 * a) * fine(p) + rnd.uniform(-0.6, 0.6) * (0.3 + a)
            for (bp, bw, bd) in bites:
                dd = min(abs(p - bp), per - abs(p - bp))
                if dd < bw * 2.5:
                    d += bd * math.exp(-(dd / bw) ** 2) * (1 + 0.15 * fine((p * 3) % (per - 4)))
            d = max(d, 1.0)
            pts.append((x0 + (x1 - x0) * t + nx * d, y0 + (y1 - y0) * t + ny * d))
        p0 += L
    # rip off a corner sometimes
    if rnd.random() < 0.35:
        ci = rnd.randrange(4)
        cx, cy = corners[ci]
        cut = margin + s * rnd.uniform(1, 5)
        out = []
        for (x, y) in pts:
            dist = abs(x - cx) + abs(y - cy)
            if dist < cut:
                # push the point onto the tear line, with jitter
                f = (cut + rnd.uniform(-2, 2)) / max(dist, 1e-6)
                x, y = cx + (x - cx) * f, cy + (y - cy) * f
            out.append((x, y))
        pts = out
    return pts


def poly_d(pts):
    return "M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in pts) + " Z"


# --------------------------------------------------------- sea monster ----
class Monster:
    """A very random sea monster, built facing right with the waterline at
    y=0 in local units, then scaled/mirrored into place."""

    def __init__(self, rnd, bw):
        self.rnd = rnd
        self.bw = bw            # body thickness (local units)
        self.ripples = []       # (x, rx) water-entry points
        self.parts = []         # [polygon pts, [detail fns]]

    # -- geometry helpers --
    @staticmethod
    def tube(pts, ws):
        L, R, N = [], [], []
        for i, (x, y) in enumerate(pts):
            x0, y0 = pts[max(i - 1, 0)]
            x1, y1 = pts[min(i + 1, len(pts) - 1)]
            dx, dy = x1 - x0, y1 - y0
            n = math.hypot(dx, dy) or 1
            nx, ny = -dy / n, dx / n
            w = ws[i] / 2
            L.append((x + nx * w, y + ny * w))
            R.append((x - nx * w, y - ny * w))
            N.append((nx, ny))
        return L + R[::-1], L, R, N

    @staticmethod
    def bezier(p0, p1, p2, p3, n=40):
        out = []
        for i in range(n + 1):
            t = i / n
            a, b, c, d = (1 - t) ** 3, 3 * t * (1 - t) ** 2, 3 * t * t * (1 - t), t ** 3
            out.append((a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0],
                        a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1]))
        return out

    def smooth(self, pts, r):
        from shapely.geometry import Polygon
        g = Polygon(pts).buffer(0)
        g = g.buffer(r, join_style=1).buffer(-r, join_style=1)
        if g.geom_type == "MultiPolygon":
            g = max(g.geoms, key=lambda q: q.area)
        return list(g.exterior.coords)

    def union(self, polys, r=0):
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        g = unary_union([Polygon(p).buffer(0) for p in polys])
        if r:
            g = g.buffer(r, join_style=1).buffer(-r, join_style=1)
        if g.geom_type == "MultiPolygon":
            g = max(g.geoms, key=lambda q: q.area)
        return list(g.exterior.coords)

    def add(self, pts, details=None):
        self.parts.append([pts, details or []])
        return self.parts[-1]

    # -- body decoration --
    def decorate(self, pts, ws, L, R, N, up, part, pattern, spikes):
        rnd = self.rnd
        mid = len(pts) // 2
        # which side is the "back"?
        nx, ny = N[mid]
        back, sign = (L, 1) if nx * up[0] + ny * up[1] > 0 else (R, -1)
        if spikes:
            spike_pts = []
            step = max(2, len(pts) // spikes[0])
            for i in range(step // 2, len(pts) - 1, step):
                if ws[i] < self.bw * 0.3:
                    continue
                a, b = back[max(i - step // 3, 0)], back[min(i + step // 3, len(pts) - 1)]
                nxi, nyi = N[i]
                h = ws[i] * spikes[1] * rnd.uniform(0.8, 1.2)
                tip = (back[i][0] + sign * nxi * h, back[i][1] + sign * nyi * h)
                spike_pts.append([a, tip, b, back[i]])
            # spikes go behind the body
            for sp in spike_pts:
                self.parts.insert(self.parts.index(part), [sp, []])

        def detail(sw, pts=pts, ws=ws, N=N, pattern=pattern, sign=sign):
            o = []
            if pattern == "stripes":
                for i in range(3, len(pts) - 3, 4):
                    (x, y), (nx, ny), w = pts[i], N[i], ws[i] / 2 * 0.85
                    o.append(f'<path d="M{x + nx * w:.2f},{y + ny * w:.2f} '
                             f'L{x - nx * w:.2f},{y - ny * w:.2f}" stroke="{INK}" '
                             f'stroke-width="{sw * 2.2:.2f}" stroke-linecap="round"/>')
            elif pattern == "spots":
                for i in range(2, len(pts) - 2, 3):
                    (x, y), (nx, ny), w = pts[i], N[i], ws[i] / 2
                    off = rnd.uniform(-0.5, 0.5) * w
                    o.append(f'<circle cx="{x + nx * off:.2f}" cy="{y + ny * off:.2f}" '
                             f'r="{w * rnd.uniform(0.12, 0.3):.2f}" fill="{INK}"/>')
            elif pattern == "scales":
                for i in range(2, len(pts) - 2, 2):
                    (x, y), (nx, ny), w = pts[i], N[i], ws[i] / 2
                    for off in (-0.45, 0.0, 0.45):
                        cx, cy = x + nx * off * w, y + ny * off * w
                        r = w * 0.22
                        o.append(f'<path d="M{cx - r:.2f},{cy:.2f} Q{cx:.2f},{cy + r * 1.5:.2f} '
                                 f'{cx + r:.2f},{cy:.2f}" fill="none" stroke="{INK}" '
                                 f'stroke-width="{sw * 0.8:.2f}"/>')
            # belly line along the front side, very old-map
            if pattern in ("belly", "stripes", "scales") or rnd.random() < 0.4:
                line = [(x - sign * nx * w * 0.55, y - sign * ny * w * 0.55)
                        for (x, y), (nx, ny), w in zip(pts, N, [q / 2 for q in ws])]
                line = line[2:-2]
                if len(line) > 2:
                    o.append(f'<path d="M' + " L".join(f"{a:.2f},{b:.2f}" for a, b in line) +
                             f'" fill="none" stroke="{INK}" stroke-width="{sw:.2f}"/>')
            return o
        part[1].append(detail)

    def body_tube(self, pts, ws, up=(0, -1), spikes=None, pattern=None):
        poly, L, R, N = self.tube(pts, ws)
        part = self.add(poly)
        self.decorate(pts, ws, L, R, N, up, part, pattern, spikes)
        return part

    # -- pieces --
    def hump(self, xa, xb, h, w0, w1, **kw):
        n = 34
        pts, ws = [], []
        for i in range(n + 1):
            t = math.pi * i / n
            pts.append((xa + (xb - xa) * (1 - math.cos(t)) / 2, -math.sin(t) * h))
            ws.append(w0 + (w1 - w0) * i / n)
        self.ripples += [(xa, w0), (xb, w1)]
        self.body_tube(pts, ws, **kw)

    def tail(self, x, w, **kw):
        rnd = self.rnd
        h = w * rnd.uniform(2.5, 5)
        lean = -w * rnd.uniform(0.5, 2.5)
        pts = self.bezier((x, 0), (x, -h * 0.6), (x + lean, -h * 0.8), (x + lean * 1.4, -h), 26)
        ws = [w * (1 - 0.7 * i / 26) for i in range(27)]
        self.ripples.append((x, w))
        self.body_tube(pts, ws, up=(1, 0), **kw)
        # fluke / fin at the tip
        tx, ty = pts[-1]
        dx, dy = pts[-1][0] - pts[-3][0], pts[-1][1] - pts[-3][1]
        a = math.atan2(dy, dx)
        fl = w * rnd.uniform(1.4, 2.6)
        style = rnd.choice(["fork", "fork", "spade", "fan"])
        if style == "fork":
            spread = rnd.uniform(0.5, 0.9)
            p = [(tx, ty),
                 (tx + fl * math.cos(a + spread), ty + fl * math.sin(a + spread)),
                 (tx + fl * 0.45 * math.cos(a), ty + fl * 0.45 * math.sin(a)),
                 (tx + fl * math.cos(a - spread), ty + fl * math.sin(a - spread))]
        elif style == "spade":
            p = [(tx + fl * 0.5 * math.cos(a + 1.4), ty + fl * 0.5 * math.sin(a + 1.4)),
                 (tx + fl * math.cos(a), ty + fl * math.sin(a)),
                 (tx + fl * 0.5 * math.cos(a - 1.4), ty + fl * 0.5 * math.sin(a - 1.4)),
                 (tx - fl * 0.1 * math.cos(a), ty - fl * 0.1 * math.sin(a))]
        else:
            p = [(tx, ty)]
            k = rnd.randint(4, 7)
            for j in range(k + 1):
                aa = a - 1.0 + 2.0 * j / k
                r = fl * (1.0 if j % 2 == 0 else 0.6)
                p.append((tx + r * math.cos(aa), ty + r * math.sin(aa)))
        self.parts.insert(len(self.parts) - 1, [self.smooth(p, w * 0.08), self.fin_lines(p, (tx, ty))])

    def fin_lines(self, p, root):
        def f(sw):
            return [f'<path d="M{root[0]:.2f},{root[1]:.2f} L{x:.2f},{y:.2f}" stroke="{INK}" '
                    f'stroke-width="{sw * 0.8:.2f}"/>' for (x, y) in p[1:]]
        return [f]

    def neck_and_head(self, x, w, **kw):
        rnd = self.rnd
        nh = w * rnd.uniform(2.8, 5.5)
        nl = w * rnd.uniform(0.8, 2.8)
        P = (x + nl, -nh)
        pts = self.bezier((x, 0), (x - w * rnd.uniform(0, 1.2), -nh * 0.7),
                          (P[0] - nl * 0.9, P[1] + w * rnd.uniform(-0.3, 0.6)), P, 30)
        ws = [w * (1 - 0.35 * i / 30) for i in range(31)]
        self.ripples.append((x, w))
        self.body_tube(pts, ws, up=(-1, -1), **kw)
        self.head(P, w * 0.65, rnd.uniform(-0.45, 0.25))

    def head(self, P, w, tilt):
        rnd = self.rnd
        hl = w * rnd.uniform(2.4, 4.0)
        hh = w * rnd.uniform(1.3, 2.0)
        ca, sa = math.cos(tilt), math.sin(tilt)

        def T(pts):
            return [(P[0] + x * ca - y * sa, P[1] + x * sa + y * ca) for x, y in pts]

        def ell(cx, cy, rx, ry, n=36):
            return [(cx + rx * math.cos(2 * math.pi * i / n), cy + ry * math.sin(2 * math.pi * i / n))
                    for i in range(n)]

        snout_up = rnd.uniform(-0.25, 0.15) * hh
        upper = [(-w * 0.4, -hh * 0.45), (hl * 0.5, -hh * 0.4), (hl, -hh * 0.08 + snout_up),
                 (hl * 0.97, hh * 0.1), (hl * 0.1, hh * 0.12), (-w * 0.4, hh * 0.3)]
        skull = ell(hl * 0.12, -hh * 0.05, hl * 0.33, hh * 0.52)
        gape = rnd.uniform(0.15, 0.65)
        hx, hy = hl * 0.05, hh * 0.12
        lower0 = [(hx, hy), (hl * 0.88, hh * 0.12), (hl * 0.82, hh * 0.34), (hl * 0.08, hh * 0.45)]
        cg, sg = math.cos(gape), math.sin(gape)
        lower = [(hx + (x - hx) * cg - (y - hy) * sg, hy + (x - hx) * sg + (y - hy) * cg)
                 for x, y in lower0]

        # horns, frill (behind the head)
        for _ in range(rnd.choice([0, 0, 1, 2, 2, 3])):
            bx = rnd.uniform(-0.1, 0.3) * hl
            by = -hh * rnd.uniform(0.35, 0.5)
            ang = rnd.uniform(-2.9, -1.9)
            curl = rnd.uniform(-0.12, 0.12)
            L = hh * rnd.uniform(0.8, 2.0)
            hp, a = [], ang
            for i in range(16):
                hp.append((bx + 0, by))
                bx += math.cos(a) * L / 15
                by += math.sin(a) * L / 15
                a += curl
            hp.append((bx, by))
            poly, *_ = self.tube(T(hp), [hh * 0.28 * (1 - i / 17) + 0.5 for i in range(17)])
            self.add(poly, [self.horn_rings(T(hp))] if rnd.random() < 0.5 else [])
        if rnd.random() < 0.45:
            fr = [(-w * 0.2, -hh * 0.3)]
            k = rnd.randint(3, 6)
            for j in range(k + 1):
                aa = -2.6 + 1.6 * j / k
                r = hh * (1.1 if j % 2 == 0 else 0.7)
                fr.append((-w * 0.2 + r * math.cos(aa), -hh * 0.1 + r * math.sin(aa)))
            fr.append((-w * 0.2, hh * 0.2))
            self.add(T(fr), self.fin_lines(T(fr), T([(-w * 0.2, -hh * 0.05)])[0]))

        # barbels / whiskers
        for _ in range(rnd.choice([0, 0, 1, 2])):
            bp, a = [], rnd.uniform(0.6, 1.4)
            x, y = hl * rnd.uniform(0.75, 0.95), hh * 0.05
            for i in range(14):
                bp.append((x, y))
                x += math.cos(a) * hh * 0.12
                y += math.sin(a) * hh * 0.12
                a += rnd.uniform(-0.25, 0.1)
            poly, *_ = self.tube(T(bp), [hh * 0.1 * (1 - i / 15) + 0.4 for i in range(14)])
            self.add(poly)

        # jaws: lower first, then upper jaw + skull as one shape
        teeth_n = rnd.randint(3, 9)
        fang = rnd.random() < 0.5
        tsz = hh * rnd.uniform(0.09, 0.16)

        def teeth(sw, upper=upper, lower=lower):
            o = []
            for j in range(teeth_n):
                t = 0.25 + 0.7 * (j + 0.5) / teeth_n
                big = 1.8 if fang and j == teeth_n - 2 else 1.0
                # upper row along the upper-jaw bottom edge
                x = hl * 0.1 + (hl * 0.97 - hl * 0.1) * t
                y = hh * 0.12 + (hh * 0.1 - hh * 0.12) * t
                tri = T([(x - tsz * 0.5, y), (x + tsz * 0.5, y), (x, y + tsz * 1.6 * big)])
                o.append(f'<path d="{poly_d(tri)}" fill="{PAPER}" stroke="{INK}" stroke-width="{sw * 0.7:.2f}"/>')
                # lower row
                ax, ay = lower[0]
                bx, by = lower[1]
                lx, ly = ax + (bx - ax) * t, ay + (by - ay) * t
                ex, ey = (bx - ax), (by - ay)
                n_ = math.hypot(ex, ey)
                ex, ey = ex / n_, ey / n_
                tri = T([(lx - ex * tsz * 0.5, ly - ey * tsz * 0.5),
                         (lx + ex * tsz * 0.5, ly + ey * tsz * 0.5),
                         (lx + ey * tsz * 1.4, ly - ex * tsz * 1.4)])
                o.append(f'<path d="{poly_d(tri)}" fill="{PAPER}" stroke="{INK}" stroke-width="{sw * 0.7:.2f}"/>')
            return o

        tongue = rnd.random() < 0.4

        def tongue_f(sw):
            if not tongue:
                return []
            x0, y0 = hl * 0.3, hh * 0.25
            x1, y1 = hl * 1.25, hh * (0.25 + gape * 0.4)
            pts = T([(x0, y0), ((x0 + x1) / 2, y0 + hh * 0.2), (x1, y1)])
            fork = T([(x1 + hh * 0.3, y1 - hh * 0.15), (x1, y1), (x1 + hh * 0.3, y1 + hh * 0.18)])
            return [f'<path d="M{pts[0][0]:.2f},{pts[0][1]:.2f} Q{pts[1][0]:.2f},{pts[1][1]:.2f} '
                    f'{pts[2][0]:.2f},{pts[2][1]:.2f} M{fork[0][0]:.2f},{fork[0][1]:.2f} '
                    f'L{fork[1][0]:.2f},{fork[1][1]:.2f} L{fork[2][0]:.2f},{fork[2][1]:.2f}" '
                    f'fill="none" stroke="{PAPER}" stroke-width="{sw * 2.5:.2f}" stroke-linecap="round"/>']

        self.add(self.smooth(T(lower), hh * 0.06), [teeth, tongue_f])
        n_eyes = rnd.choice([1, 1, 1, 1, 2, 3])
        eyes = []
        for j in range(n_eyes):
            ex = hl * rnd.uniform(0.08, 0.4) + j * hh * 0.35
            ey = -hh * rnd.uniform(0.1, 0.3)
            eyes.append((T([(ex, ey)])[0], hh * rnd.uniform(0.13, 0.22) / (1 + 0.25 * j)))
        slit = rnd.random() < 0.4
        nost = T([(hl * 0.88, -hh * 0.05 + snout_up)])[0]

        def face(sw):
            o = []
            for (x, y), r in eyes:
                o.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}" fill="{PAPER}" '
                         f'stroke="{INK}" stroke-width="{sw * 1.2:.2f}"/>')
                if slit:
                    o.append(f'<ellipse cx="{x + r * 0.15:.2f}" cy="{y:.2f}" rx="{r * 0.22:.2f}" '
                             f'ry="{r * 0.85:.2f}" fill="{INK}"/>')
                else:
                    o.append(f'<circle cx="{x + r * 0.25:.2f}" cy="{y:.2f}" r="{r * 0.5:.2f}" fill="{INK}"/>')
                # heavy brow
                o.append(f'<path d="M{x - r * 1.3:.2f},{y - r * 1.1:.2f} Q{x:.2f},{y - r * 1.9:.2f} '
                         f'{x + r * 1.4:.2f},{y - r * 0.9:.2f}" fill="none" stroke="{INK}" '
                         f'stroke-width="{sw * 1.4:.2f}" stroke-linecap="round"/>')
            o.append(f'<circle cx="{nost[0]:.2f}" cy="{nost[1]:.2f}" r="{hh * 0.05:.2f}" fill="{INK}"/>')
            return o

        self.add(self.union([T(upper), T(skull)], hh * 0.12), [face])

    def horn_rings(self, pts):
        def f(sw):
            o = []
            for i in range(2, len(pts) - 3, 3):
                (x0, y0), (x1, y1) = pts[i - 1], pts[i + 1]
                dx, dy = x1 - x0, y1 - y0
                n = math.hypot(dx, dy) or 1
                nx, ny = -dy / n, dx / n
                w = 4 * (1 - i / len(pts))
                x, y = pts[i]
                o.append(f'<path d="M{x + nx * w:.2f},{y + ny * w:.2f} L{x - nx * w:.2f},{y - ny * w:.2f}" '
                         f'stroke="{INK}" stroke-width="{sw * 0.8:.2f}"/>')
            return o
        return f

    def tentacle(self, x, w, curl_dir, L):
        rnd = self.rnd
        n = 48
        pts, a = [], -math.pi / 2 + rnd.uniform(-0.5, 0.5)
        px, py = x, 0.0
        for i in range(n + 1):
            t = i / n
            pts.append((px, py))
            seg = L / n * (1.15 - 0.6 * t)
            px += math.cos(a) * seg
            py += math.sin(a) * seg
            a += curl_dir * (0.01 + 0.42 * t ** 2.6) + rnd.uniform(-0.03, 0.03)
        ws = [w * (1 - 0.88 * i / n) for i in range(n + 1)]
        poly, Ls, Rs, N = self.tube(pts, ws)
        inner = Ls if curl_dir > 0 else Rs
        sgn = 1 if curl_dir > 0 else -1

        def suckers(sw, pts=pts, ws=ws, N=N, sgn=sgn):
            o = []
            for i in range(3, n - 2, 2):
                (x, y), (nx, ny), ww = pts[i], N[i], ws[i] / 2
                cx, cy = x + sgn * nx * ww * 0.55, y + sgn * ny * ww * 0.55
                r = ww * 0.3
                o.append(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r:.2f}" fill="{PAPER}" '
                         f'stroke="{INK}" stroke-width="{sw * 0.8:.2f}"/>')
                o.append(f'<circle cx="{cx:.2f}" cy="{cy:.2f}" r="{r * 0.35:.2f}" fill="{INK}"/>')
            return o
        self.ripples.append((x, w))
        self.add(poly, [suckers])

    # -- whole creatures --
    def build_serpent(self):
        rnd, bw = self.rnd, self.bw
        pattern = rnd.choice(["stripes", "spots", "scales", "belly", None])
        spikes = (rnd.randint(4, 9), rnd.uniform(0.35, 0.8)) if rnd.random() < 0.7 else None
        x = 0.0
        if rnd.random() < 0.8:
            self.tail(x, bw * 0.55, pattern=pattern,
                      spikes=(3, spikes[1]) if spikes else None)
            x += bw * rnd.uniform(0.9, 1.6)
        n = rnd.randint(1, 3)
        for i in range(n):
            ln = bw * rnd.uniform(2.4, 3.8)
            h = ln * rnd.uniform(0.55, 0.95)
            w0 = bw * (0.6 + 0.4 * i / max(n, 1))
            w1 = bw * (0.6 + 0.4 * (i + 1) / max(n, 1))
            self.hump(x, x + ln, h, w0, w1, pattern=pattern, spikes=spikes)
            x += ln + bw * rnd.uniform(0.5, 1.3)
        heads = rnd.choice([1, 1, 1, 1, 1, 2, 3])
        for j in range(heads):
            self.neck_and_head(x + j * bw * rnd.uniform(1.6, 2.4), bw * (1 - 0.12 * j),
                               pattern=pattern, spikes=spikes)

    def build_kraken(self):
        rnd, bw = self.rnd, self.bw
        k = rnd.randint(3, 8)
        span = bw * rnd.uniform(9, 16)
        xs = sorted(rnd.uniform(0, span) for _ in range(k))
        mantle = rnd.random() < 0.65
        if mantle:
            mx = span / 2
            mw, mh = bw * rnd.uniform(2.5, 4), bw * rnd.uniform(2, 4.5)
            dome = [(mx + mw * math.cos(t), -mh * math.sin(t) * (1.2 if t < math.pi / 2 else 1.0))
                    for t in [math.pi * i / 30 for i in range(31)]]
            eyes = [(mx + d * mw * 0.45, -mh * rnd.uniform(0.25, 0.4))
                    for d in ((-1, 1) if rnd.random() < 0.7 else (0,))]
            er = bw * rnd.uniform(0.35, 0.6)

            def mface(sw):
                o = []
                for (x, y) in eyes:
                    o.append(f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{er:.2f}" fill="{PAPER}" '
                             f'stroke="{INK}" stroke-width="{sw * 1.3:.2f}"/>')
                    o.append(f'<ellipse cx="{x:.2f}" cy="{y + er * 0.1:.2f}" rx="{er * 0.6:.2f}" '
                             f'ry="{er * 0.28:.2f}" fill="{INK}"/>')
                for _ in range(rnd.randint(4, 12)):
                    o.append(f'<circle cx="{mx + rnd.uniform(-0.8, 0.8) * mw:.2f}" '
                             f'cy="{-mh * rnd.uniform(0.5, 0.95):.2f}" r="{bw * rnd.uniform(0.08, 0.2):.2f}" '
                             f'fill="{INK}"/>')
                return o
            self.ripples.append((mx, mw * 1.6))
            self.add(self.smooth(dome, bw * 0.2), [mface])
        for x in xs:
            if mantle and abs(x - span / 2) < bw * 1.5:
                x += bw * 3 * (1 if x >= span / 2 else -1)
            cd = 1 if x < span / 2 else -1
            if rnd.random() < 0.3:
                cd = -cd
            self.tentacle(x, bw * rnd.uniform(0.6, 1.0), cd, bw * rnd.uniform(5, 11))

    def place(self, W, H, s, free):
        """Fit the beast into a patch of plain full-size tiles (the 'water').
        `free` is a bool grid of such cells. Scales down to fit; returns
        False if even the smallest size won't go anywhere."""
        rnd = self.rnd
        allp = [p for part in self.parts for p in part[0]]
        xs = [p[0] for p in allp]
        ys = [p[1] for p in allp]
        bw = self.bw
        # footprint in local units, including surface rings and the halo
        x0, x1 = min(xs) - bw * 1.2, max(xs) + bw * 1.2
        top, bot = min(ys) - bw * 0.4, bw * 0.75
        wm, hm = x1 - x0, bot - top
        rows, cols = free.shape
        sat = np.zeros((rows + 1, cols + 1), int)
        sat[1:, 1:] = free.astype(int).cumsum(0).cumsum(1)
        k_hi = min(max(W * rnd.uniform(0.45, 0.7) / wm, rnd.uniform(1.4, 2.0)), W * 0.85 / wm)
        k_lo = 0.75   # smaller than this and the detail turns to mush
        k = k_hi
        while k >= k_lo:
            wc = int(math.ceil(wm * k / s))
            hc = int(math.ceil(hm * k / s))
            if wc <= cols and hc <= rows:
                full = sat[hc:, wc:] - sat[:-hc, wc:] - sat[hc:, :-wc] + sat[:-hc, :-wc]
                rr, cc = np.nonzero(full == wc * hc)
                if len(rr):
                    i = rnd.randrange(len(rr))
                    r0, c0 = rr[i], cc[i]
                    # centre the beast in the chosen block of cells
                    bx0 = c0 * s + (wc * s - wm * k) / 2
                    by0 = r0 * s + (hc * s - hm * k) / 2
                    self.k = k
                    self.flip = rnd.choice([-1, 1])
                    if self.flip == 1:
                        self.cx = x0
                        self.ax = bx0
                    else:
                        self.cx = x0
                        self.ax = bx0 + wm * k
                    self.ay = by0 - top * k
                    return True
            k *= 0.93
        return False

    def svg(self, W, H, s):
        rnd, k, ax, ay, flip, cx = self.rnd, self.k, self.ax, self.ay, self.flip, self.cx
        sw = s * 0.08 / k
        o = [f'<g transform="translate({ax:.2f},{ay:.2f}) scale({flip * k:.4f},{k:.4f}) '
             f'translate({-cx:.2f},0)">']
        # concentric water rings where the beast breaks the surface
        for (x, rx) in self.ripples:
            rx *= rnd.uniform(1.2, 1.7)
            o.append(f'<ellipse cx="{x:.2f}" cy="0" rx="{rx:.2f}" ry="{rx * 0.32:.2f}" fill="{INK}"/>')
            r = rx - s * 0.15 / k
            while r > rx * 0.55:
                o.append(f'<ellipse cx="{x:.2f}" cy="0" rx="{r:.2f}" ry="{r * 0.32:.2f}" fill="none" '
                         f'stroke="{PAPER}" stroke-width="{s * 0.2 / k:.2f}"/>')
                r -= s * 0.45 / k
        # ink halo so the creature stands clear of the tiles and ripples
        o.append(f'<g fill="{INK}" stroke="{INK}" stroke-width="{s * 0.5 / k:.2f}" stroke-linejoin="round">')
        for pts, _ in self.parts:
            o.append(f'<path d="{poly_d(pts)}"/>')
        o.append("</g>")
        for pts, details in self.parts:
            o.append(f'<path d="{poly_d(pts)}" fill="{PAPER}" stroke="{INK}" '
                     f'stroke-width="{sw:.2f}" stroke-linejoin="round"/>')
            for d in details:
                o.extend(d(sw))
        o.append("</g>")
        return o


def make_monster(rnd, s):
    m = Monster(rnd, s)
    if rnd.random() < 0.6:
        m.build_serpent()
    else:
        m.build_kraken()
    return m


def foxing_layer(TW, TH, amount, rnd, s):
    """Old-paper ageing: edge toning, rusty foxing blotches, speckles and
    the odd tide-mark ring. Drawn on top of everything with transparency."""
    out = ['<defs>',
           '<radialGradient id="tone" cx="50%" cy="50%" r="72%">'
           '<stop offset="55%" stop-color="#9a6a32" stop-opacity="0"/>'
           f'<stop offset="100%" stop-color="#7a4a1e" stop-opacity="{0.55 * amount:.3f}"/>'
           '</radialGradient>']
    browns = ["#8b5a2b", "#a0672e", "#6e4220", "#b07a3c"]
    for i, col in enumerate(browns):
        out.append(f'<radialGradient id="fox{i}">'
                   f'<stop offset="0%" stop-color="{col}" stop-opacity="0.55"/>'
                   f'<stop offset="45%" stop-color="{col}" stop-opacity="0.3"/>'
                   f'<stop offset="100%" stop-color="{col}" stop-opacity="0"/>'
                   '</radialGradient>')
    out.append('</defs>')

    # overall yellowing + darker toned edges
    out.append(f'<rect width="{fmt(TW)}" height="{fmt(TH)}" fill="#c8a060" '
               f'opacity="{0.10 * amount:.3f}"/>')
    out.append(f'<rect width="{fmt(TW)}" height="{fmt(TH)}" fill="url(#tone)"/>')

    def edge_biased_point():
        # foxing tends to gather towards the edges of a page
        x, y = rnd.random(), rnd.random()
        if rnd.random() < 0.6:
            if rnd.random() < 0.5:
                x = rnd.choice([rnd.random() ** 2, 1 - rnd.random() ** 2])
            else:
                y = rnd.choice([rnd.random() ** 2, 1 - rnd.random() ** 2])
        return x * TW, y * TH

    # blotch clusters
    for _ in range(int(14 * amount) + 1):
        cx, cy = edge_biased_point()
        spread = s * rnd.uniform(1, 6)
        for _ in range(rnd.randint(2, 9)):
            x = cx + rnd.gauss(0, spread)
            y = cy + rnd.gauss(0, spread)
            r = s * rnd.uniform(0.3, 2.4) * (0.6 + 0.6 * amount)
            g = rnd.randrange(len(browns))
            op = rnd.uniform(0.35, 0.9) * min(1.0, 0.4 + amount)
            out.append(f'<path d="{wobbly_ring(x, y, r, rnd, 0.18, 36)}" '
                       f'fill="url(#fox{g})" opacity="{op:.3f}"/>')
            if rnd.random() < 0.35:  # dark rusty core
                out.append(f'<circle cx="{fmt(x + rnd.uniform(-r, r) * 0.2)}" '
                           f'cy="{fmt(y + rnd.uniform(-r, r) * 0.2)}" '
                           f'r="{fmt(r * rnd.uniform(0.06, 0.18))}" fill="#5a3416" '
                           f'opacity="{rnd.uniform(0.3, 0.7) * amount:.3f}"/>')

    # fine speckles
    out.append('<g fill="#6b4019">')
    for _ in range(int(900 * amount)):
        x, y = edge_biased_point() if rnd.random() < 0.5 else (rnd.uniform(0, TW), rnd.uniform(0, TH))
        out.append(f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="{fmt(s * rnd.uniform(0.02, 0.11))}" '
                   f'opacity="{rnd.uniform(0.15, 0.6) * min(1, amount + 0.3):.3f}"/>')
    out.append('</g>')

    # tide-mark rings (an old coffee cup or damp stain)
    for _ in range(sum(rnd.random() < 0.35 * amount for _ in range(3))):
        x, y = rnd.uniform(0, TW), rnd.uniform(0, TH)
        r = s * rnd.uniform(3, 9)
        out.append(f'<path d="{wobbly_ring(x, y, r, rnd, 0.06)}" fill="#a87838" '
                   f'opacity="{0.08 * amount:.3f}" stroke="#7a4a1e" '
                   f'stroke-width="{fmt(s * rnd.uniform(0.08, 0.2))}" '
                   f'stroke-opacity="{0.45 * amount:.3f}"/>')
    return out


# ---------------------------------------------------------------- main ----
def generate(seed, cols, rows, s, wobble, circle_amount, paper_amount, foxing=0.0,
             torn=False, monster=False, desk="#2f2a26"):
    rng = np.random.default_rng(seed)
    rnd = random.Random(seed)
    margin = s * 1.5
    W, H = cols * s, rows * s

    # Fields: where ripples cluster, and where the grid dissolves to paper.
    ripple_f = value_noise(rows, cols, rnd.uniform(7, 12), rng)
    paper_f = value_noise(rows, cols, rnd.uniform(6, 10), rng)

    # ---- bare-paper region -------------------------------------------
    # One coherent patch, grown from a random point on the frame edge,
    # with a ragged noisy boundary.
    side = rnd.choice("tblr")
    if side in "tb":
        ar, ac = (0 if side == "t" else rows - 1), rnd.uniform(0, cols - 1)
    else:
        ar, ac = rnd.uniform(0, rows - 1), (0 if side == "l" else cols - 1)
    rr_, cc_ = np.mgrid[0:rows, 0:cols]
    radial = np.hypot((rr_ - ar) / rows, (cc_ - ac) / cols)
    patch = radial + 0.22 * paper_f
    thr = 0.32 * paper_amount
    paper = patch < thr if paper_amount > 0 else np.zeros((rows, cols), bool)
    # keep the ripples away from it
    ripple_f = ripple_f * np.clip((patch - thr) / 0.25, 0, 1)

    # BFS distance (in cells) of each paper cell to the nearest ink cell
    INF = 10 ** 6
    dist = np.where(paper, INF, 0)
    frontier = [(r, c) for r in range(rows) for c in range(cols) if not paper[r, c]]
    while frontier:
        nxt = []
        for r, c in frontier:
            for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                rr, cc = r + dr, c + dc
                if 0 <= rr < rows and 0 <= cc < cols and dist[rr, cc] > dist[r, c] + 1:
                    dist[rr, cc] = dist[r, c] + 1
                    nxt.append((rr, cc))
        frontier = nxt

    # Distance of each ink cell to the paper patch: tiles there swell
    # until their gaps are just thin lines.
    pdist = np.where(paper, 0, INF)
    frontier = [(r, c) for r in range(rows) for c in range(cols) if paper[r, c]]
    while frontier:
        nxt = []
        for r, c in frontier:
            for dr, dc in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                rr, cc = r + dr, c + dc
                if 0 <= rr < rows and 0 <= cc < cols and pdist[rr, cc] > pdist[r, c] + 1:
                    pdist[rr, cc] = pdist[r, c] + 1
                    nxt.append((rr, cc))
        frontier = nxt

    # ---- ripple circles -----------------------------------------------
    circles = []  # (x, y, R)
    gap = s * 0.22
    attempts = int(9000 * circle_amount)
    for i in range(attempts):
        x, y = rnd.uniform(0, W), rnd.uniform(0, H)
        d = sample(ripple_f, x, y, s)
        if rnd.random() > ((d - 0.42) / 0.58) ** 1.3 if d > 0.42 else True:
            continue
        if paper[min(int(y / s), rows - 1), min(int(x / s), cols - 1)]:
            continue
        # big ones first, then smaller fillers as attempts go on
        progress = i / attempts
        rmax = s * (0.9 + 3.2 * d) * (1.0 - 0.7 * progress)
        R = rnd.uniform(0.55, 1.0) * rmax
        # fit inside the frame
        R = min(R, x - s * 0.3, W - x - s * 0.3, y - s * 0.3, H - y - s * 0.3)
        for (cx, cy, cr) in circles:
            R = min(R, math.hypot(x - cx, y - cy) - cr - gap)
            if R < s * 0.45:
                break
        if R < s * 0.45:
            continue
        # don't spill into paper area
        bad = False
        for ang in range(0, 360, 30):
            px = x + R * math.cos(math.radians(ang))
            py = y + R * math.sin(math.radians(ang))
            if paper[min(max(int(py / s), 0), rows - 1), min(max(int(px / s), 0), cols - 1)]:
                bad = True
                break
        if not bad:
            circles.append((x, y, R))

    C = np.array(circles) if circles else np.zeros((0, 3))

    def edge_dist(x, y):
        if len(C) == 0:
            return 1e9
        return float(np.min(np.hypot(C[:, 0] - x, C[:, 1] - y) - C[:, 2]))

    # ---- tiles ----------------------------------------------------------
    tiles = []  # (x, y, half, corner)
    h0 = s * 0.40
    for r in range(rows):
        for c in range(cols):
            if paper[r, c]:
                continue
            x, y = (c + 0.5) * s, (r + 0.5) * s
            D = edge_dist(x, y)
            # shrink as tiles approach the ripples
            k = min(max((D / s - 0.3) / 1.6, 0.0), 1.0)
            k = k * k * (3 - 2 * k)
            # swell near the paper patch (gaps shrink towards hairlines)
            pd = pdist[r, c]
            swell = max(0.0, 1.0 - (pd - 1) / 4.0) if pd < INF else 0.0
            hb = h0 + (s * 0.47 - h0) * swell
            h = hb * (0.35 + 0.65 * k)
            h = min(h, (D - gap) * (0.75 if k > 0.6 else 1.0))
            if h < s * 0.09:
                continue
            h *= rnd.uniform(0.96, 1.03) if swell < 0.5 else 1.0
            # round squares become circles as they shrink, squarer as they swell
            if h < h0 * 0.8:
                corner = h * (0.35 + 0.65 * (1 - k))
            else:
                corner = h * (0.32 - 0.22 * swell)
            tiles.append((x, y, h, min(corner, h)))

    # ---- sea monster: only in plain full-size tile areas --------------
    beast = None
    if monster:
        free = np.zeros((rows, cols), bool)
        for (x, y, h, cr) in tiles:
            if h >= h0 * 0.95:
                free[int(y // s), int(x // s)] = True
        free &= ~paper
        beast = make_monster(random.Random(seed * 6151 + 11), s)
        if not beast.place(W, H, s, free):
            beast = None   # no room: leave it out

    # ---- filler dots in the leftover black gaps -------------------------
    T = np.array([(t[0], t[1], t[2] * 1.25) for t in tiles]) if tiles else np.zeros((0, 3))
    dots = []
    for _ in range(int(14000 * circle_amount)):
        x, y = rnd.uniform(s * 0.2, W - s * 0.2), rnd.uniform(s * 0.2, H - s * 0.2)
        if paper[min(int(y / s), rows - 1), min(int(x / s), cols - 1)]:
            continue
        avail = edge_dist(x, y) - gap * 0.8
        if len(T):
            avail = min(avail, float(np.min(np.hypot(T[:, 0] - x, T[:, 1] - y) - T[:, 2])) - gap * 0.6)
        for (dx, dy, dr) in dots:
            if abs(dx - x) < s and abs(dy - y) < s:
                avail = min(avail, math.hypot(dx - x, dy - y) - dr - gap * 0.6)
        if avail < s * 0.09:
            continue
        dots.append((x, y, min(avail, s * rnd.uniform(0.14, 0.26))))

    # ---- build SVG ------------------------------------------------------
    out = []
    TW, TH = W + 2 * margin, H + 2 * margin
    pad = s * 1.5 if torn else 0.0
    out.append(f'<svg xmlns="http://www.w3.org/2000/svg" width="{fmt(TW + 2 * pad)}" '
               f'height="{fmt(TH + 2 * pad)}" viewBox="0 0 {fmt(TW + 2 * pad)} {fmt(TH + 2 * pad)}">')
    if torn:
        # own RNG so tearing doesn't change the drawing for a given seed
        edge = torn_outline(TW, TH, margin, s, random.Random(seed * 104729 + 3))
        out.append(f'<rect width="100%" height="100%" fill="{desk}"/>')
        out.append(f'<g transform="translate({fmt(pad)},{fmt(pad)})">')
        out.append(f'<defs><clipPath id="tear"><path d="{poly_d(edge)}"/></clipPath></defs>')
        # soft drop shadow (a few offset layers)
        for k, op in ((7, 0.18), (5, 0.22), (3, 0.3)):
            out.append(f'<path d="{poly_d(edge)}" transform="translate({k * 0.8:.1f},{k:.1f})" '
                       f'fill="#000" opacity="{op}"/>')
        out.append('<g clip-path="url(#tear)">')
    out.append(f'<rect width="{fmt(TW)}" height="{fmt(TH)}" fill="{PAPER}"/>')
    out.append(f'<g transform="translate({fmt(margin)},{fmt(margin)})">')
    out.append(f'<rect width="{fmt(W)}" height="{fmt(H)}" fill="{INK}"/>')

    # paper cells (merge into a blank patch)
    out.append(f'<g fill="{PAPER}">')
    for r in range(rows):
        for c in range(cols):
            if paper[r, c]:
                out.append(f'<rect x="{fmt(c * s - 0.3)}" y="{fmt(r * s - 0.3)}" '
                           f'width="{fmt(s + 0.6)}" height="{fmt(s + 0.6)}"/>')
    out.append("</g>")

    # ink lines bleeding into the paper patch, along grid lines
    lw = s * 0.07
    out.append(f'<g stroke="{INK}" stroke-width="{fmt(lw)}" stroke-linecap="round" fill="none">')
    def reach():
        return rnd.choice([0, 0, 0, 1, 1, 2, 2, 3, 4, 6, 9])
    # horizontal grid lines: boundary between row r-1 and r
    for r in range(1, rows):
        R_ = reach()
        run = []
        for c in range(cols + 1):
            ok = (c < cols and paper[r - 1, c] and paper[r, c]
                  and min(dist[r - 1, c], dist[r, c]) <= R_)
            if ok:
                run.append(c)
            elif run:
                x1, x2, y = run[0] * s, (run[-1] + 1) * s, r * s
                out.append(f'<path d="M{fmt(x1)},{fmt(y)} H{fmt(x2)}"/>')
                for tip in (x1, x2):
                    if rnd.random() < 0.3:
                        out.append(f'<path d="M{fmt(tip)},{fmt(y - s * 0.4)} V{fmt(y + s * 0.4)}"/>')
                run = []
    # vertical grid lines
    for c in range(1, cols):
        R_ = reach()
        run = []
        for r in range(rows + 1):
            ok = (r < rows and paper[r, c - 1] and paper[r, c]
                  and min(dist[r, c - 1], dist[r, c]) <= R_)
            if ok:
                run.append(r)
            elif run:
                y1, y2, x = run[0] * s, (run[-1] + 1) * s, c * s
                out.append(f'<path d="M{fmt(x)},{fmt(y1)} V{fmt(y2)}"/>')
                for tip in (y1, y2):
                    if rnd.random() < 0.3:
                        out.append(f'<path d="M{fmt(x - s * 0.4)},{fmt(tip)} H{fmt(x + s * 0.4)}"/>')
                run = []
    out.append("</g>")

    # tiles and dots
    out.append(f'<g fill="{PAPER}">')
    for (x, y, h, cr) in tiles:
        jx, jy = rnd.uniform(-0.03, 0.03) * s, rnd.uniform(-0.03, 0.03) * s
        out.append(f'<rect x="{fmt(x - h + jx)}" y="{fmt(y - h + jy)}" width="{fmt(2 * h)}" '
                   f'height="{fmt(2 * h)}" rx="{fmt(cr)}"/>')
    for (x, y, r) in dots:
        out.append(f'<circle cx="{fmt(x)}" cy="{fmt(y)}" r="{fmt(r)}"/>')
    out.append("</g>")

    # ripples: alternating paper rings on an ink disc, drifting off-centre
    ring_w = s * 0.24
    out.append(f'<g fill="none" stroke="{PAPER}" stroke-width="{fmt(ring_w)}">')
    for (x, y, R) in circles:
        rad = R - ring_w / 2
        cx, cy = x, y
        drift_a = rnd.uniform(0, 2 * math.pi)
        while rad > ring_w * 0.9:
            out.append(f'<path d="{wobbly_ring(cx, cy, rad, rnd, wobble)}"/>')
            step = ring_w * rnd.uniform(1.8, 2.3)
            off = step * rnd.uniform(0.0, 0.22)
            cx += off * math.cos(drift_a)
            cy += off * math.sin(drift_a)
            rad -= step
        # tiny paper dot in the centre sometimes
        if rad > ring_w * 0.35 and rnd.random() < 0.35:
            out.append(f'<circle cx="{fmt(cx)}" cy="{fmt(cy)}" r="{fmt(ring_w * 0.3)}" '
                       f'fill="{PAPER}" stroke="none"/>')
    out.append("</g>")

    # thin frame line round the black field
    out.append(f'<rect width="{fmt(W)}" height="{fmt(H)}" fill="none" stroke="{INK}" '
               f'stroke-width="{fmt(s * 0.08)}"/>')
    if beast is not None:
        out.extend(beast.svg(W, H, s))
    out.append("</g>")
    if foxing > 0:
        # separate RNG so foxing doesn't change the drawing for a given seed
        out.extend(foxing_layer(TW, TH, foxing, random.Random(seed * 7919 + 1), s))
    if torn:
        out.append("</g>")
        # pale fibrous torn edge, with a browned rim if foxed
        out.append(f'<path d="{poly_d(edge)}" fill="none" stroke="#fbf6ea" stroke-width="2.2" '
                   f'stroke-linejoin="round" opacity="0.9"/>')
        if foxing > 0:
            out.append(f'<path d="{poly_d(edge)}" fill="none" stroke="#7a4a1e" '
                       f'stroke-width="{5 * foxing:.2f}" opacity="{0.25 * foxing:.3f}" '
                       f'clip-path="url(#tear)"/>')
        out.append("</g>")
    out.append("</svg>")
    return "\n".join(out)


def main():
    ap = argparse.ArgumentParser(description="Random ripples & tiles ink drawing")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--cols", type=int, default=36)
    ap.add_argument("--rows", type=int, default=52)
    ap.add_argument("--cell", type=float, default=20.0, help="grid cell size in px")
    ap.add_argument("--wobble", type=float, default=0.045, help="hand-drawn wobble of rings")
    ap.add_argument("--circles", type=float, default=1.0, help="ripple amount multiplier")
    ap.add_argument("--paper", type=float, default=1.0, help="blank-paper patch amount (0 = none)")
    ap.add_argument("--foxing", type=float, default=0.0,
                    help="age the paper like an old map/book (0 = off, 1 = heavy; try 0.5)")
    ap.add_argument("--torn", action="store_true", help="random torn paper edges")
    ap.add_argument("--desk", default="#2f2a26", help="background colour behind torn paper")
    ap.add_argument("--monster", action="store_true", help="add a random sea monster on the tiled background")
    ap.add_argument("--count", type=int, default=1, help="number of images")
    ap.add_argument("--scale", type=float, default=2.0, help="PNG scale factor")
    ap.add_argument("--no-png", action="store_true", help="write the SVG only")
    ap.add_argument("-o", "--out", default=None,
                    help="output PNG path (the .svg goes alongside); with --count, "
                         "the seed is added to each name")
    a = ap.parse_args()

    base = a.seed if a.seed is not None else random.randrange(1_000_000)
    for i in range(a.count):
        seed = base + i
        svg = generate(seed, a.cols, a.rows, a.cell, a.wobble, a.circles, a.paper, a.foxing,
                       a.torn, a.monster, a.desk)
        if a.out:
            name = a.out[:-4] if a.out.lower().endswith((".png", ".svg")) else a.out
            if a.count > 1:
                name += f"_{seed}"
        else:
            name = (f"ripples_{seed}" + ("_monster" if a.monster else "")
                    + ("_foxed" if a.foxing > 0 else "") + ("_torn" if a.torn else ""))
        with open(name + ".svg", "w") as f:
            f.write(svg)
        msg = name + ".svg"
        if not a.no_png:
            try:
                import cairosvg
                cairosvg.svg2png(bytestring=svg.encode(), write_to=name + ".png", scale=a.scale)
                msg += " + .png"
            except ImportError:
                msg += " (pip install cairosvg for PNG)"
        print(f"seed {seed}: {msg}")


if __name__ == "__main__":
    main()
