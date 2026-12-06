#!/usr/bin/env python3
"""
octopus.py - random blocky octopus / squid generator in a rubber-stamp style.

Everything is built on a square grid: the head is a block of tiles with
rounded top corners, the eyes are split rings, and each tentacle is a
random walk of tiles that bends with chunky quarter-circle elbows and
usually ends in a hook. A noise pass then roughens the edges and speckles
the ink so it looks hand-stamped.

Usage:
    python octopus.py                       # one random creature -> octopus.png
    python octopus.py --kind squid --seed 7
    python octopus.py --sheet 3x3 -o sheet.png
    python octopus.py --symmetric --no-texture
"""
import argparse
import math
import random

import numpy as np
from PIL import Image, ImageDraw, ImageFilter

DOWN, UP, LEFT, RIGHT = (0, 1), (0, -1), (-1, 0), (1, 0)


def cw(d):
    return (-d[1], d[0])


def ccw(d):
    return (d[1], -d[0])


class Creature:
    def __init__(self, rng, kind="octopus", grid=17, cell=60, symmetric=False):
        self.rng = rng
        self.kind = kind
        self.G = grid
        self.S = cell
        self.symmetric = symmetric
        self.W = cell * 0.80          # tentacle band width
        self.gap = max(3, cell * 0.12)
        self.occ = set()
        self.body = []                # list of (cell, corners) filled squares
        self.extra = []               # callables drawing fins / points
        self.eyes = []                # eye centre vertices
        self.tentacles = []           # list of (cells, dirs_in, club)
        self.n_tentacles = 8
        self.piece = {}               # tentacle cell -> direction, for straight tiles
        self.crossed = set()          # cells where two tentacles cross
        self.crossings = []           # [cell, top direction, top index, under index]
        self.owner = {}               # tentacle cell -> tentacle index
        self.back = set()             # indices of tentacles pushed to the back

    # ---------- layout ----------
    def free(self, c):
        x, y = c
        return 0 <= x < self.G and 0 <= y < self.G and c not in self.occ

    def build(self):
        r = self.rng
        G = self.G
        squid = self.kind == "squid"
        hw = 3 if squid else r.choice([3, 3, 3, 5])
        hh = r.randint(3, 4) if squid else r.randint(2, 3)
        top = 2 if squid else 1
        c0 = (G - hw) // 2
        self.c0, self.hw = c0, hw

        # head / mantle
        for y in range(top, top + hh):
            for x in range(c0, c0 + hw):
                corners = (False, False, False, False)
                if y == top and not squid:
                    corners = (x == c0, x == c0 + hw - 1, False, False)
                self.body.append(((x, y), corners))
                self.occ.add((x, y))
        if squid:
            self._squid_top(top, c0, hw)

        # eye rows + lower body
        e = top + hh
        bh = 1 if not squid else r.randint(1, 2)
        for y in range(e, e + 2 + bh):
            for x in range(c0, c0 + hw):
                self.body.append(((x, y), (False,) * 4))
                self.occ.add((x, y))
        self.eyes = [(c0, e + 1), (c0 + hw, e + 1)]
        for c in [(c0 - 1, e), (c0 - 1, e + 1), (c0 + hw, e), (c0 + hw, e + 1)]:
            self.occ.add(c)
        bottom = e + 2 + bh  # first row below body
        self.body_cells = set(self.occ)
        self.root_cells = set()       # first tiles of each tentacle

        # ports where tentacles can leave the body: (cell, direction)
        ports = []
        for x in range(c0, c0 + hw):
            ports.append(((x, bottom), DOWN))
        for y in range(e + 2, bottom):
            ports.append(((c0 - 1, y), LEFT))
            ports.append(((c0 + hw, y), RIGHT))
        # corners under the body, and arms off the outside of the eyes
        ports.append(((c0 - 1, bottom), DOWN))
        ports.append(((c0 + hw, bottom), DOWN))
        ports.append(((c0 - 1, bottom), LEFT))
        ports.append(((c0 + hw, bottom), RIGHT))
        ports.append(((c0 - 2, e + 1), LEFT))
        ports.append(((c0 + hw + 1, e + 1), RIGHT))
        self.ports = ports
        self._grow_tentacles()

    def _squid_top(self, top, c0, hw):
        S = self.S
        x0, x1 = c0 * S, (c0 + hw) * S
        ytop = top * S
        apex = ((x0 + x1) / 2, ytop - S * 1.6)
        self.extra.append(("poly", [(x0, ytop), (x1, ytop), apex]))
        # fins
        fy0, fy1 = ytop + S * 0.2, ytop + S * 2.2
        self.extra.append(("poly", [(x0, fy0), (x0 - S * 1.1, fy0 - S * 0.4), (x0, fy1)]))
        self.extra.append(("poly", [(x1, fy0), (x1 + S * 1.1, fy0 - S * 0.4), (x1, fy1)]))
        for y in range(top, top + 2):
            self.occ.add((c0 - 1, y))
            self.occ.add((c0 + hw, y))
        for x in range(c0, c0 + hw):
            self.occ.add((x, top - 1))

    def _grow_tentacles(self):
        r = self.rng
        squid = self.kind == "squid"
        n = self.n_tentacles
        ports = self.ports[:]
        if self.symmetric:
            mid = self.G - 1  # mirror x -> mid - x
            left = [p for p in ports if p[0][0] * 2 < mid]
            centre = [p for p in ports if p[0][0] * 2 == mid]
            r.shuffle(left)
            for (c, d) in left:
                if len(self.tentacles) >= n:
                    break
                mc, md = (mid - c[0], c[1]), (-d[0], d[1])
                for _ in range(40):
                    t = self._walk(c, d, self._length(), mirror_of=None)
                    if not t:
                        continue
                    m = ([(mid - x, y) for x, y in t[0]], [(-dx, dy) for dx, dy in t[1]], t[2],
                         {(mid - x, y) for x, y in t[3]})
                    tset = set(t[0])
                    bad = False
                    for cc, dd in zip(m[0], m[1]):
                        if cc in m[3]:
                            if cc in tset or not self._crossable(cc, dd):
                                bad = True
                            continue
                        if cc in self.occ or cc in tset or any(
                                (cc[0] + dx, cc[1] + dy) in tset - t[3]
                                for dx, dy in (UP, DOWN, LEFT, RIGHT)):
                            bad = True
                    if bad:
                        continue
                    self._commit(t)
                    self._commit(m)
                    break
            return

        r.shuffle(ports)
        long_left = 2 if squid else 0
        for (c, d) in ports:
            if len(self.tentacles) >= n:
                break
            club = long_left > 0 and d == DOWN
            for _ in range(40):
                L = self._length() + (r.randint(3, 5) if club else 0)
                t = self._walk(c, d, L, club=club)
                if t:
                    self._commit(t)
                    if club:
                        long_left -= 1
                    break

    def _crossable(self, c, d):
        # another tentacle runs straight through c at right angles to d
        pd = self.piece.get(c)
        return (pd is not None and c not in self.crossed
                and pd[0] * d[0] + pd[1] * d[1] == 0)

    def _clear(self, c, prev, step, d=None):
        # keep a one-tile space from other tentacles (and from the body after the
        # first tiles) - except straight ahead, where we may cross over a tentacle
        for nd in (UP, DOWN, LEFT, RIGHT):
            n = (c[0] + nd[0], c[1] + nd[1])
            if n == prev or n not in self.occ:
                continue
            if step < 2 and (n in self.body_cells or n in self.root_cells):
                continue
            if d is not None and nd == d and self._crossable(n, d):
                continue
            return False
        return True

    def _length(self):
        return self.rng.randint(5, 10) if self.kind == "squid" else self.rng.randint(4, 8)

    def _commit(self, t):
        cells, dirs, club, xs = t
        idx = len(self.tentacles)
        self.tentacles.append((cells, dirs, club))
        self.root_cells.update(cells[:2])
        self.occ.update(cells)
        for i, c in enumerate(cells):
            if c in xs:
                self.crossed.add(c)
                self.crossings.append([c, dirs[i], idx, self.owner[c]])
            else:
                self.owner[c] = idx
                if i + 1 < len(cells) and dirs[i + 1] == dirs[i]:
                    self.piece[c] = dirs[i]

    def assign_depth(self):
        """Pick 3-4 tentacles to sit behind. Ones that pass under another go first,
        then the weave is fixed so a front tentacle is never drawn under a back one."""
        r = self.rng
        n = len(self.tentacles)
        unders = {cr[3] for cr in self.crossings}
        if self.symmetric:  # tentacles were added as mirrored pairs
            groups = [[i, i + 1] for i in range(0, n - 1, 2)]
            want = 2
        else:
            groups = [[i] for i in range(n)]
            want = r.randint(3, 4)
        r.shuffle(groups)
        groups.sort(key=lambda gp: not any(i in unders for i in gp))
        for gp in groups[:want]:
            self.back.update(gp)
        for cr in self.crossings:
            c, d, top, under = cr
            if top in self.back and under not in self.back:
                cr[1], cr[2], cr[3] = cw(d), under, top

    def _walk(self, start, d, length, club=False, straightish=False, mirror_of=None):
        r = self.rng
        if not self.free(start) or not self._clear(start, None, 0, d):
            return None
        squid = self.kind == "squid"
        cells, dirs = [start], [d]
        seen = {start}
        xs = set()
        cur, curd = start, d
        curl = r.choice([cw, ccw])
        for i in range(length - 1):
            near_end = i >= length - 3 and not club
            opts = []
            for turn, base in ((None, 2.2), (cw, 1.5), (ccw, 1.5)):
                nd = curd if turn is None else turn(curd)
                w = base
                if straightish or squid:
                    w *= 2.0 if turn is None else 0.6
                if nd == DOWN:
                    w *= 2.2
                elif nd == UP:
                    w *= 0.15
                if near_end:  # bias to a hook at the tip
                    w = 4.0 if turn is curl else 0.3
                # don't run into the body straight away with a reversed elbow
                if len(cells) == 1 and turn is not None and r.random() < 0.5:
                    w *= 0.4
                opts.append((w, nd))
            # weighted shuffle
            opts.sort(key=lambda o: -o[0] * r.random())
            moved = False
            for w, nd in opts:
                nxt = (cur[0] + nd[0], cur[1] + nd[1])
                if nd == curd and self._crossable(nxt, nd) and nxt not in seen:
                    # hop over the other tentacle and land on the far side
                    nxt2 = (nxt[0] + nd[0], nxt[1] + nd[1])
                    if self.free(nxt2) and nxt2 not in seen and self._clear(nxt2, nxt, len(cells), nd):
                        cells += [nxt, nxt2]
                        dirs += [nd, nd]
                        seen.update((nxt, nxt2))
                        xs.add(nxt)
                        cur, curd = nxt2, nd
                        moved = True
                        break
                    continue
                if self.free(nxt) and nxt not in seen and self._clear(nxt, cur, len(cells), nd):
                    cells.append(nxt)
                    dirs.append(nd)
                    seen.add(nxt)
                    cur, curd = nxt, nd
                    moved = True
                    break
            if not moved:
                break
        if len(cells) < 3:
            return None
        return (cells, dirs, club, xs)

    # ---------- drawing ----------
    def render(self, margin=1):
        S = self.S
        size = (self.G + 2 * margin) * S
        off = margin * S
        img = Image.new("L", (size, size), 0)
        dr = ImageDraw.Draw(img)
        g = self.gap

        def cxy(c):
            return off + (c[0] + 0.5) * S, off + (c[1] + 0.5) * S

        # body tiles
        rad = S * 0.9
        for (x, y), corners in self.body:
            box = [off + x * S + g / 2, off + y * S + g / 2,
                   off + (x + 1) * S - g / 2, off + (y + 1) * S - g / 2]
            if any(corners):
                dr.rounded_rectangle(box, radius=rad, fill=255, corners=corners)
            else:
                dr.rectangle(box, fill=255)

        for kind, pts in self.extra:
            dr.polygon([(px + off, py + off) for px, py in pts], fill=255)

        # eyes: rings
        ro, ri = S * 0.98, S * 0.50
        for vx, vy in self.eyes:
            X, Y = off + vx * S, off + vy * S
            dr.ellipse([X - ro, Y - ro, X + ro, Y + ro], fill=255)

        # tentacles
        W = self.W
        for cells, dirs, club in self.tentacles:
            for i, c in enumerate(cells):
                din = dirs[i]
                dout = dirs[i + 1] if i + 1 < len(cells) else None
                X, Y = cxy(c)
                if dout is None or dout == din:
                    if din[0] == 0:
                        dr.rectangle([X - W / 2, Y - S / 2, X + W / 2, Y + S / 2], fill=255)
                    else:
                        dr.rectangle([X - S / 2, Y - W / 2, X + S / 2, Y + W / 2], fill=255)
                else:
                    self._elbow(img, X, Y, din, dout)
            if club:
                X, Y = cxy(cells[-1])
                cr = S * 0.75
                dr.ellipse([X - cr, Y - cr, X + cr, Y + cr], fill=255)

        # eye holes
        for vx, vy in self.eyes:
            X, Y = off + vx * S, off + vy * S
            dr.ellipse([X - ri, Y - ri, X + ri, Y + ri], fill=0)
            # split ring into quarters
            dr.rectangle([X - ro - 2, Y - g / 2, X + ro + 2, Y + g / 2], fill=0)
            dr.rectangle([X - g / 2, Y - ro - 2, X + g / 2, Y + ro + 2], fill=0)

        # squid mantle gaps
        if self.kind == "squid":
            for x in range(self.c0 + 1, self.c0 + self.hw):
                X = off + x * S
                dr.rectangle([X - g / 2, 0, X + g / 2, off + (self.eyes[0][1] - 1) * S], fill=0)

        self._draw_crossings(dr, cxy)

        # gaps between tentacle tiles (and where they meet the body)
        for cells, dirs, club in self.tentacles:
            prev = (cells[0][0] - dirs[0][0], cells[0][1] - dirs[0][1])
            chain = [prev] + cells
            for j in range(len(chain) - 1):
                a, b = chain[j], chain[j + 1]
                if j > 0 and self.rng.random() < 0.25:
                    continue  # leave some longer bars
                if club and j == len(chain) - 2:
                    continue
                ax, ay = cxy(a)
                bx, by = cxy(b)
                mx, my = (ax + bx) / 2, (ay + by) / 2
                if ax == bx:
                    dr.rectangle([mx - S / 2, my - g / 2, mx + S / 2, my + g / 2], fill=0)
                else:
                    dr.rectangle([mx - g / 2, my - S / 2, mx + g / 2, my + S / 2], fill=0)
        return img

    def _draw_crossings(self, dr, cxy):
        # over/under weave: the top tentacle runs through, the lower one is cut short
        S, W, g = self.S, self.W, self.gap * 1.3

        def rect(x0, y0, x1, y1):
            if x1 > x0 and y1 > y0:
                dr.rectangle([x0, y0, x1, y1], fill=255)

        for c, d, _top, _under in self.crossings:
            X, Y = cxy(c)
            dr.rectangle([X - S / 2, Y - S / 2, X + S / 2, Y + S / 2], fill=0)
            if d[0] == 0:   # top tentacle vertical, lower one horizontal
                rect(X - W / 2, Y - S / 2, X + W / 2, Y + S / 2)
                rect(X - S / 2, Y - W / 2, X - W / 2 - g, Y + W / 2)
                rect(X + W / 2 + g, Y - W / 2, X + S / 2, Y + W / 2)
            else:
                rect(X - S / 2, Y - W / 2, X + S / 2, Y + W / 2)
                rect(X - W / 2, Y - S / 2, X + W / 2, Y - W / 2 - g)
                rect(X - W / 2, Y + W / 2 + g, X + W / 2, Y + S / 2)

    def back_region(self, margin=1):
        """Mask of the tiles that belong to back-layer tentacles."""
        S, W = self.S, self.W
        size = (self.G + 2 * margin) * S
        off = margin * S
        img = Image.new("L", (size, size), 0)
        dr = ImageDraw.Draw(img)
        front_top = {cr[0]: cr[1] for cr in self.crossings if cr[2] not in self.back}
        for i in self.back:
            cells, dirs, club = self.tentacles[i]
            for c in cells:
                X, Y = off + (c[0] + 0.5) * S, off + (c[1] + 0.5) * S
                dr.rectangle([X - S / 2, Y - S / 2, X + S / 2, Y + S / 2], fill=255)
                if c in front_top:  # a front tentacle runs over this tile
                    d = front_top[c]
                    if d[0] == 0:
                        dr.rectangle([X - W / 2, Y - S / 2, X + W / 2, Y + S / 2], fill=0)
                    else:
                        dr.rectangle([X - S / 2, Y - W / 2, X + S / 2, Y + W / 2], fill=0)
            if club:
                X, Y = off + (cells[-1][0] + 0.5) * S, off + (cells[-1][1] + 0.5) * S
                dr.ellipse([X - S, Y - S, X + S, Y + S], fill=255)
        return img

    def _elbow(self, img, X, Y, din, dout):
        S, W = self.S, self.W
        cx = X + S / 2 * (-din[0] + dout[0])
        cy = Y + S / 2 * (-din[1] + dout[1])
        ro, ri = S / 2 + W / 2, max(0.0, S / 2 - W / 2)
        a1 = math.degrees(math.atan2(-dout[1], -dout[0])) % 360
        a2 = math.degrees(math.atan2(din[1], din[0])) % 360
        if (a2 - a1) % 360 != 90:
            a1, a2 = a2, a1
        layer = Image.new("L", img.size, 0)
        ld = ImageDraw.Draw(layer)
        ld.pieslice([cx - ro, cy - ro, cx + ro, cy + ro], a1, a2, fill=255)
        if ri > 0:
            ld.ellipse([cx - ri, cy - ri, cx + ri, cy + ri], fill=0)
        img.paste(255, mask=layer)


# ---------- stamp texture ----------
def _blur(arr, radius):
    im = Image.fromarray(np.clip(arr * 255, 0, 255).astype(np.uint8))
    return np.asarray(im.filter(ImageFilter.GaussianBlur(radius)), dtype=np.float32) / 255.0


def _norm(a):
    a = a - a.min()
    return a / (a.max() + 1e-9)


def stamp(mask_img, rng, strength=1.0):
    nprng = np.random.default_rng(rng.randrange(2**32))
    m = np.asarray(mask_img, dtype=np.float32) / 255.0
    h, w = m.shape
    # ragged edges
    soft = _blur(m, 1.4)
    edge_noise = _norm(_blur(nprng.random((h, w)), 1.2)) - 0.5
    ink = (soft + edge_noise * 0.55 * strength) > 0.5
    # speckle: fine white flecks, denser in blotchy low-frequency patches
    blotch = _norm(_blur(nprng.random((h, w)), max(8, w / 25)))
    fleck = _norm(_blur(nprng.random((h, w)), 1.0))
    thresh = 0.85 - 0.35 * strength * blotch ** 2
    ink &= fleck < thresh
    # a few tiny ink dots outside, like stray stamp marks
    dots = _norm(_blur(nprng.random((h, w)), 0.8)) > 0.985
    near = _blur(m, 6) > 0.05
    ink |= dots & near & (nprng.random((h, w)) < 0.15)
    out = np.where(ink, 0, 255).astype(np.uint8)
    return Image.fromarray(out)


def make_one(seed, kind, cell, symmetric, texture, fade=0.55):
    rng = random.Random(seed)
    if kind == "random":
        kind = rng.choice(["octopus", "octopus", "squid"])
    # regrow until exactly 8 tentacles fit
    for _ in range(3000):
        cr = Creature(rng, kind=kind, cell=cell, symmetric=symmetric)
        cr.build()
        if len(cr.tentacles) == cr.n_tentacles:
            break
    else:
        raise RuntimeError("couldn't fit 8 tentacles - try another seed")
    if fade > 0:
        cr.assign_depth()
    mask = cr.render()
    region = cr.back_region()

    # centre and crop both layers the same way
    bbox = mask.getbbox()
    pad = cell
    side = max(bbox[2] - bbox[0], bbox[3] - bbox[1]) + 2 * pad
    cxm, cym = (bbox[0] + bbox[2]) // 2, (bbox[1] + bbox[3]) // 2
    target = cell * 14

    def frame(im):
        sq = Image.new("L", (side, side), 0)
        sq.paste(im, (side // 2 - cxm, side // 2 - cym))
        return sq.resize((target, target), Image.LANCZOS) if side > target else sq

    m = np.asarray(frame(mask)) > 127
    reg = np.asarray(frame(region)) > 127
    front, back = m & ~reg, m & reg
    to_img = lambda a: Image.fromarray(np.where(a, 255, 0).astype(np.uint8))
    if texture:
        front_ink = np.asarray(stamp(to_img(front), rng)) < 128
        back_ink = np.asarray(stamp(to_img(back), rng, strength=1.6)) < 128
    else:
        front_ink, back_ink = front, back
    grey = int(round(255 * min(max(fade, 0.0), 0.9)))
    arr = np.full(m.shape, 255, np.uint8)
    arr[back_ink] = grey
    arr[front_ink] = 0
    out = Image.fromarray(arr)
    if out.size != (target, target):
        canvas = Image.new("L", (target, target), 255)
        canvas.paste(out, ((target - out.width) // 2, (target - out.height) // 2))
        out = canvas
    return out


def main():
    ap = argparse.ArgumentParser(description="Random blocky octopus/squid stamp generator")
    ap.add_argument("-o", "--output", default="octopus.png")
    ap.add_argument("--kind", choices=["octopus", "squid", "random"], default="random")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--cell", type=int, default=60, help="tile size in pixels")
    ap.add_argument("--sheet", default=None, help="e.g. 3x3 for a contact sheet")
    ap.add_argument("--symmetric", action="store_true", help="mirror tentacles left/right")
    ap.add_argument("--no-texture", action="store_true", help="clean flat shapes")
    ap.add_argument("--fade", type=float, default=0.55,
                    help="how pale the back tentacles are: 0 = no depth, 0.9 = very faint")
    a = ap.parse_args()

    seed = a.seed if a.seed is not None else random.randrange(10**6)
    if a.sheet:
        cols, rows = (int(v) for v in a.sheet.lower().split("x"))
        tiles = [make_one(seed + i, a.kind, a.cell, a.symmetric, not a.no_texture, a.fade)
                 for i in range(cols * rows)]
        tw, th = tiles[0].size
        sheet = Image.new("L", (tw * cols, th * rows), 255)
        for i, t in enumerate(tiles):
            sheet.paste(t, ((i % cols) * tw, (i // cols) * th))
        sheet.save(a.output)
        print(f"saved {a.output} (seeds {seed}..{seed + cols * rows - 1})")
    else:
        make_one(seed, a.kind, a.cell, a.symmetric, not a.no_texture, a.fade).save(a.output)
        print(f"saved {a.output} (seed {seed})")


if __name__ == "__main__":
    main()
