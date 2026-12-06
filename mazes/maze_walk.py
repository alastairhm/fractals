#!/usr/bin/env python3
"""
maze_walk.py - generate a maze-like picture from a random walk.

Algorithms:
  backtrack  Random walk that backs up when stuck (depth-first search).
             Long, winding corridors with few dead ends.
  aldous     Aldous-Broder: a pure random walk that carves a passage the
             first time it enters a cell. Uniform, more "branchy" mazes.
  wilson     Wilson's: loop-erased random walks. Uniform like Aldous-Broder
             but much faster on big grids.

Colour modes:
  mono       White passages on black.
  gradient   Passages coloured by the order the walk carved them.
  distance   Passages coloured by path distance from the start cell.

Examples:
  python3 maze_walk.py
  python3 maze_walk.py -W 120 -H 80 -c 6 --algo wilson --colour distance
  python3 maze_walk.py --seed 42 --wall 0 --colour gradient -o pretty.png
"""
import argparse
import colorsys
import math
import random
import sys
from collections import deque

from PIL import Image, ImageDraw

DIRS = [(0, -1), (1, 0), (0, 1), (-1, 0)]


# ---------------------------------------------------------------- generators
# Each yields (from_cell, to_cell) edges in the order they are carved.

def backtrack(w, h, rng, start):
    visited = {start}
    stack = [start]
    while stack:
        x, y = stack[-1]
        options = [(x + dx, y + dy) for dx, dy in DIRS
                   if 0 <= x + dx < w and 0 <= y + dy < h
                   and (x + dx, y + dy) not in visited]
        if options:
            nxt = rng.choice(options)
            visited.add(nxt)
            stack.append(nxt)
            yield (x, y), nxt
        else:
            stack.pop()


def aldous_broder(w, h, rng, start):
    visited = {start}
    cur = start
    total = w * h
    while len(visited) < total:
        x, y = cur
        options = [(x + dx, y + dy) for dx, dy in DIRS
                   if 0 <= x + dx < w and 0 <= y + dy < h]
        nxt = rng.choice(options)
        if nxt not in visited:
            visited.add(nxt)
            yield cur, nxt
        cur = nxt


def wilson(w, h, rng, start):
    in_tree = {start}
    cells = [(x, y) for y in range(h) for x in range(w)]
    rng.shuffle(cells)
    for cell in cells:
        if cell in in_tree:
            continue
        # Random walk until we hit the tree, remembering the last exit
        # direction from each cell (this erases loops automatically).
        nxt_of = {}
        cur = cell
        while cur not in in_tree:
            x, y = cur
            options = [(x + dx, y + dy) for dx, dy in DIRS
                       if 0 <= x + dx < w and 0 <= y + dy < h]
            nxt_of[cur] = rng.choice(options)
            cur = nxt_of[cur]
        cur = cell
        while cur not in in_tree:
            in_tree.add(cur)
            yield cur, nxt_of[cur]
            cur = nxt_of[cur]


ALGOS = {"backtrack": backtrack, "aldous": aldous_broder, "wilson": wilson}


def walkers(w, h, rng, count=None, min_len=8, max_len=200, gap=1,
            straight=0.5, fill=1.0):
    """Many separate self-avoiding random walks that never touch.

    gap      0 = paths may sit in neighbouring cells (wall still between),
             1 = at least one empty cell between different paths,
             2 = as 1 but diagonal neighbours also count.
    straight probability of carrying on in the same direction.
    Returns a list of paths, each a list of cells.
    """
    owner = [[-1] * w for _ in range(h)]
    near = DIRS if gap < 2 else DIRS + [(1, 1), (1, -1), (-1, 1), (-1, -1)]

    def free(c, pid):
        x, y = c
        if not (0 <= x < w and 0 <= y < h) or owner[y][x] != -1:
            return False
        if gap:
            for dx, dy in near:
                nx, ny = x + dx, y + dy
                if 0 <= nx < w and 0 <= ny < h and owner[ny][nx] not in (-1, pid):
                    return False
        return True

    seeds = [(x, y) for y in range(h) for x in range(w)]
    rng.shuffle(seeds)
    seeds = seeds[:max(1, int(len(seeds) * fill))]
    paths = []
    for s in seeds:
        if count is not None and len(paths) >= count:
            break
        pid = len(paths)
        if not free(s, pid):
            continue
        path = [s]
        owner[s[1]][s[0]] = pid
        d = rng.choice(DIRS)
        while len(path) < max_len:
            x, y = path[-1]
            opts = [dd for dd in DIRS if free((x + dd[0], y + dd[1]), pid)]
            if not opts:
                break
            if d in opts and rng.random() < straight:
                nd = d
            else:
                nd = rng.choice(opts)
            d = nd
            c = (x + d[0], y + d[1])
            owner[c[1]][c[0]] = pid
            path.append(c)
        if len(path) < min_len:
            for x, y in path:
                owner[y][x] = -1
        else:
            paths.append(path)
    return paths


def render_paths(w, h, paths, cell, wall, mode, bg, fg, hue_span, rng):
    pitch = cell + wall
    img = Image.new("RGB", (w * pitch + wall, h * pitch + wall), bg)
    draw = ImageDraw.Draw(img)

    def box(c):
        x0, y0 = wall + c[0] * pitch, wall + c[1] * pitch
        return x0, y0, x0 + cell - 1, y0 + cell - 1

    for k, path in enumerate(paths):
        base = rng.random()
        n = max(len(path) - 1, 1)
        for i, c in enumerate(path):
            if mode == "mono":
                col = fg
            elif mode == "gradient":   # colour runs along each path
                col = hue_colour(base + hue_span * 0.4 * i / n)
            else:                      # "distance"/default: one colour per path
                col = hue_colour(base)
            if i == 0:
                draw.rectangle(box(c), fill=col)
                continue
            a, b = box(path[i - 1]), box(c)
            draw.rectangle((min(a[0], b[0]), min(a[1], b[1]),
                            max(a[2], b[2]), max(a[3], b[3])), fill=col)
    return img


# ---------------------------------------------------------------- colouring

def hue_colour(t, sat=0.75, val=1.0):
    r, g, b = colorsys.hsv_to_rgb(t % 1.0, sat, val)
    return int(r * 255), int(g * 255), int(b * 255)


def distances(edges, start):
    adj = {}
    for a, b in edges:
        adj.setdefault(a, []).append(b)
        adj.setdefault(b, []).append(a)
    dist = {start: 0}
    q = deque([start])
    while q:
        c = q.popleft()
        for n in adj.get(c, ()):
            if n not in dist:
                dist[n] = dist[c] + 1
                q.append(n)
    return dist


# ---------------------------------------------------------------- rendering

def render(w, h, edges, start, cell, wall, mode, bg, fg, hue_span):
    pitch = cell + wall
    img_w = w * pitch + wall
    img_h = h * pitch + wall
    img = Image.new("RGB", (img_w, img_h), bg)
    draw = ImageDraw.Draw(img)

    def box(c):
        x0 = wall + c[0] * pitch
        y0 = wall + c[1] * pitch
        return x0, y0, x0 + cell - 1, y0 + cell - 1

    if mode == "distance":
        dist = distances(edges, start)
        maxd = max(dist.values()) or 1
        colour_of = lambda a, b, i: hue_colour(hue_span * dist[b] / maxd)
    elif mode == "gradient":
        n = max(len(edges), 1)
        colour_of = lambda a, b, i: hue_colour(hue_span * i / n)
    else:
        colour_of = lambda a, b, i: fg

    if mode == "mono":
        draw.rectangle(box(start), fill=fg)
    else:
        draw.rectangle(box(start), fill=hue_colour(0))

    for i, (a, b) in enumerate(edges):
        col = colour_of(a, b, i)
        ax0, ay0, ax1, ay1 = box(a)
        bx0, by0, bx1, by1 = box(b)
        # Fill both cells and the gap between them in one rectangle.
        draw.rectangle((min(ax0, bx0), min(ay0, by0),
                        max(ax1, bx1), max(ay1, by1)), fill=col)
    return img


def chaikin(pts, rounds):
    """Corner-cutting smoothing; keeps the two end points fixed."""
    for _ in range(rounds):
        if len(pts) < 3:
            break
        out = [pts[0]]
        for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
            out.append((0.75 * x0 + 0.25 * x1, 0.75 * y0 + 0.25 * y1))
            out.append((0.25 * x0 + 0.75 * x1, 0.25 * y0 + 0.75 * y1))
        out.append(pts[-1])
        pts = out
    return pts


def resample(pts, step):
    """Evenly spaced points along a polyline, roughly `step` apart."""
    out = [pts[0]]
    carry = 0.0
    for (x0, y0), (x1, y1) in zip(pts, pts[1:]):
        seg = math.hypot(x1 - x0, y1 - y0)
        if seg == 0:
            continue
        d = step - carry
        while d <= seg:
            t = d / seg
            out.append((x0 + (x1 - x0) * t, y0 + (y1 - y0) * t))
            d += step
        carry = seg - (d - step)
    if out[-1] != pts[-1]:
        out.append(pts[-1])
    return out


def shade(col, f):
    return tuple(max(0, min(255, int(c * f))) for c in col)


def render_snakes(w, h, paths, cell, wall, mode, bg, fg, hue_span, rng,
                  smooth=2, ss=3, stripes=True, head_scale=1.3):
    """Draw each path as a snake: tail at the start, head at the end."""
    pitch = (cell + wall) * ss
    off = wall * ss + cell * ss / 2.0
    img = Image.new("RGB", ((w * (cell + wall) + wall) * ss,
                            (h * (cell + wall) + wall) * ss), bg)
    draw = ImageDraw.Draw(img)
    body_r = cell * ss * 0.5
    tail_r = max(1.0, body_r * 0.12)
    head_r = body_r * head_scale
    step = max(1.0, body_r * 0.35)

    def dot(x, y, r, col):
        draw.ellipse((x - r, y - r, x + r, y + r), fill=col)

    for path in paths:
        pts = [(off + x * pitch, off + y * pitch) for x, y in path]
        pts = resample(chaikin(pts, smooth), step)
        n = len(pts) - 1 or 1
        base = rng.random()
        if mode == "mono":
            body_col = lambda t: fg
        elif mode == "gradient":
            body_col = lambda t, b=base: hue_colour(b + hue_span * 0.4 * t)
        else:
            body_col = lambda t, b=base: hue_colour(b)

        # body: tail (t=0) thin -> full width by ~40% -> slight neck before head
        band = max(2, int(body_r * 1.6 / step))
        # taper over a fixed distance (about 4 cells), capped at 45% of the snake
        taper = max(1, min(int(n * 0.45), int(4 * pitch / step)))
        neck = max(1, min(int(n * 0.1), int(0.8 * pitch / step)))
        for i, (x, y) in enumerate(pts):
            t = i / n
            if i < taper:
                r = tail_r + (body_r - tail_r) * (i / taper) ** 0.8
            elif i > n - neck:
                r = body_r * (1 - 0.15 * (i - (n - neck)) / neck)
            else:
                r = body_r
            col = body_col(t)
            if stripes and (i // band) % 2:
                col = shade(col, 0.7)
            dot(x, y, r, col)

        # head direction from the last few points
        hx, hy = pts[-1]
        px, py = pts[max(0, len(pts) - 4)]
        ang = math.atan2(hy - py, hx - px)
        ux, uy = math.cos(ang), math.sin(ang)
        vx, vy = -uy, ux
        hcol = body_col(1.0)
        cx, cy = hx + ux * head_r * 0.3, hy + uy * head_r * 0.3

        # tongue (drawn first so the head sits over its root)
        tl = head_r * 1.1
        root = (cx + ux * head_r * 0.8, cy + uy * head_r * 0.8)
        tip = (root[0] + ux * tl, root[1] + uy * tl)
        lw = max(1, int(ss * 0.8))
        draw.line([root, tip], fill=(230, 30, 50), width=lw)
        for s in (-1, 1):
            fork = (tip[0] + ux * tl * 0.35 + vx * s * tl * 0.3,
                    tip[1] + uy * tl * 0.35 + vy * s * tl * 0.3)
            draw.line([tip, fork], fill=(230, 30, 50), width=lw)

        # head: an ellipse stretched along the direction of travel
        poly = []
        for k in range(24):
            a = 2 * math.pi * k / 24
            ex, ey = math.cos(a) * head_r * 1.15, math.sin(a) * head_r * 0.95
            poly.append((cx + ux * ex + vx * ey, cy + uy * ex + vy * ey))
        draw.polygon(poly, fill=hcol)

        # eyes
        er = head_r * 0.28
        for s in (-1, 1):
            ex = cx + ux * head_r * 0.35 + vx * s * head_r * 0.5
            ey = cy + uy * head_r * 0.35 + vy * s * head_r * 0.5
            dot(ex, ey, er, (255, 255, 255))
            dot(ex + ux * er * 0.3, ey + uy * er * 0.3, er * 0.55, (0, 0, 0))

    if ss > 1:
        img = img.resize((img.width // ss, img.height // ss), Image.LANCZOS)
    return img


def parse_rgb(s):
    s = s.lstrip("#")
    if len(s) != 6:
        raise argparse.ArgumentTypeError("colour must be like #ffffff")
    return tuple(int(s[i:i + 2], 16) for i in (0, 2, 4))


def main(argv=None):
    p = argparse.ArgumentParser(description=__doc__,
                                formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("-W", "--width", type=int, default=60, help="cells across (60)")
    p.add_argument("-H", "--height", type=int, default=40, help="cells down (40)")
    p.add_argument("-c", "--cell", type=int, default=10, help="passage width in px (10)")
    p.add_argument("--wall", type=int, default=None, help="wall thickness in px (default = cell)")
    p.add_argument("--algo", choices=list(ALGOS) + ["walkers"], default="backtrack")
    g = p.add_argument_group("walkers (isolated paths)")
    g.add_argument("--count", type=int, default=None, help="max number of paths (no limit)")
    g.add_argument("--min-len", type=int, default=8, help="drop paths shorter than this (8)")
    g.add_argument("--max-len", type=int, default=200, help="stop a path at this length (200)")
    g.add_argument("--gap", type=int, choices=[0, 1, 2], default=1,
                   help="spacing between paths: 0 touching, 1 one cell, 2 incl. diagonals (1)")
    g.add_argument("--straight", type=float, default=0.5,
                   help="0..1 chance a path keeps going straight (0.5)")
    g.add_argument("--fill", type=float, default=1.0,
                   help="0..1 fraction of cells tried as start points; lower = sparser (1.0)")
    g.add_argument("--snake", action="store_true",
                   help="draw paths as snakes: tapered tail, head with eyes and tongue")
    g.add_argument("--smooth", type=int, default=2,
                   help="snake curve smoothing rounds, 0 = square corners (2)")
    g.add_argument("--no-stripes", action="store_true", help="plain snake bodies")
    g.add_argument("--head", type=float, default=1.3,
                   help="head size relative to body width (1.3)")
    p.add_argument("--colour", "--color", dest="mode",
                   choices=["mono", "gradient", "distance"], default="mono")
    p.add_argument("--hue-span", type=float, default=0.8,
                   help="how far round the colour wheel to go (0.8)")
    p.add_argument("--bg", type=parse_rgb, default="#000000", help="wall colour")
    p.add_argument("--fg", type=parse_rgb, default="#ffffff", help="passage colour (mono)")
    p.add_argument("--seed", type=int, default=None)
    p.add_argument("--start", choices=["corner", "centre", "random"], default="corner")
    p.add_argument("-o", "--output", default="maze.png")
    a = p.parse_args(argv)

    if a.width < 1 or a.height < 1 or a.cell < 1:
        p.error("width, height and cell must be positive")
    wall = a.cell if a.wall is None else a.wall
    seed = a.seed if a.seed is not None else random.randrange(1 << 30)
    rng = random.Random(seed)

    if a.start == "centre":
        start = (a.width // 2, a.height // 2)
    elif a.start == "random":
        start = (rng.randrange(a.width), rng.randrange(a.height))
    else:
        start = (0, 0)

    if a.algo == "aldous" and a.width * a.height > 40000:
        print("note: aldous is slow on big grids; try --algo wilson", file=sys.stderr)

    if a.algo == "walkers":
        paths = walkers(a.width, a.height, rng, a.count, a.min_len, a.max_len,
                        a.gap, a.straight, a.fill)
        if a.snake:
            img = render_snakes(a.width, a.height, paths, a.cell, wall, a.mode,
                                a.bg, a.fg, a.hue_span, rng, smooth=a.smooth,
                                stripes=not a.no_stripes, head_scale=a.head)
        else:
            img = render_paths(a.width, a.height, paths, a.cell, wall, a.mode,
                               a.bg, a.fg, a.hue_span, rng)
        img.save(a.output)
        print(f"saved {a.output}  ({img.width}x{img.height}px, "
              f"{len(paths)} paths, seed={seed})")
        return

    edges = list(ALGOS[a.algo](a.width, a.height, rng, start))
    img = render(a.width, a.height, edges, start, a.cell, wall,
                 a.mode, a.bg, a.fg, a.hue_span)
    img.save(a.output)
    print(f"saved {a.output}  ({img.width}x{img.height}px, algo={a.algo}, seed={seed})")


if __name__ == "__main__":
    main()
