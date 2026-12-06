#!/usr/bin/env python3
"""
lego_squid.py - random squid (or octopus) built from standard LEGO plates.

Uses the creature generator from octopus.py (keep both files in the same
folder), then turns the shape into a top-down brick mosaic on a baseplate:

  * every grid tile of the creature becomes a 2 x 2 patch of studs
  * tentacle elbows lose their outer stud, so the bends look rounded
  * eyes are white with a black pupil, set in a ring of body colour
  * tentacles at the back use a darker shade of the body colour, for depth
  * rounded parts: tentacle bends and octopus head corners use a quarter-circle
    Plate Round Corner 2x2, tentacle tips end in a Round 2x2, squid clubs and
    eye rings are Round 4x4 plates, eyes are Round 2x2 + Round 1x1 stacked
  * everything else is filled with standard rectangular plates (1x1 up to
    2x8) using a greedy packer, and a parts list with part numbers is printed

Usage:
    python lego_squid.py                         # -> lego_squid.png + parts list
    python lego_squid.py --seed 12 --colour orange
    python lego_squid.py --kind octopus --symmetric
    python lego_squid.py --parts parts.csv       # also save the parts list
"""
import argparse
import csv
import random
from collections import Counter

from PIL import Image, ImageDraw

from octopus import Creature

# LEGO colour names with approximate RGB values
COLOURS = {
    "Black": (27, 42, 52),
    "White": (244, 244, 244),
    "Blue": (0, 85, 191),
    "Red": (201, 26, 9),
    "Dark Red": (114, 14, 15),
    "Orange": (254, 138, 24),
    "Dark Orange": (169, 85, 0),
    "Bright Light Orange": (248, 187, 61),
    "Yellow": (242, 205, 55),
    "Bright Pink": (228, 173, 200),
    "Magenta": (146, 57, 120),
    "Lime": (187, 233, 11),
    "Green": (35, 120, 65),
    "Medium Lavender": (172, 120, 186),
    "Dark Purple": (63, 54, 145),
    "Coral": (255, 105, 143),
    "Dark Pink": (200, 112, 160),
    "Tan": (228, 205, 158),
}

# body colour, back-tentacle shade, spot accent
SCHEMES = {
    "red": ("Red", "Dark Red", "Bright Light Orange"),
    "orange": ("Orange", "Dark Orange", "Yellow"),
    "pink": ("Bright Pink", "Magenta", "White"),
    "coral": ("Coral", "Dark Pink", "Bright Pink"),
    "lime": ("Lime", "Green", "Yellow"),
    "purple": ("Medium Lavender", "Dark Purple", "Bright Pink"),
    "yellow": ("Yellow", "Orange", "White"),
}

# standard plate footprints (width x depth in studs) -> BrickLink part number
PLATES = {(1, 1): "3024", (1, 2): "3023", (1, 3): "3623", (1, 4): "3710",
          (1, 6): "3666", (1, 8): "3460", (2, 2): "3022", (2, 3): "3021",
          (2, 4): "3020", (2, 6): "3795", (2, 8): "3034"}
BRICKS = list(PLATES)

# rounded parts
QUARTER = ("Plate Round Corner 2 x 2", "7904")
ROUND1 = ("Plate Round 1 x 1", "4073")
ROUND2 = ("Plate Round 2 x 2", "4032")
ROUND4 = ("Plate Round 4 x 4 with Hole", "60474")
BASEPLATE = {32: "3811", 48: "4186"}


def grow(seed, kind, symmetric):
    rng = random.Random(seed)
    for _ in range(3000):
        cr = Creature(rng, kind=kind, cell=10, symmetric=symmetric)
        cr.build()
        if len(cr.tentacles) == cr.n_tentacles:
            cr.assign_depth()
            return cr, rng
    raise RuntimeError("couldn't fit 8 tentacles - try another seed")


def studs_from_creature(cr, rng, scheme):
    """Return ({(x, y): (part_id, colour)}, specials) at stud resolution
    (2 studs per tile). Specials are rounded pieces:
      ("quarter", (ix, iy), (qx, qy), colour, part)  - 3 studs, inner corner + quadrant
      ("round2", (x, y), colour, part)               - 2x2 round, top-left stud
      ("round4", (cx, cy), colour, part)             - 4x4 round centred on a stud corner
    """
    body_c, back_c, spot_c = scheme
    grid = {}
    specials = []

    def put(x, y, part, colour):
        grid[(x, y)] = (part, colour)

    # back tentacles first, so everything else paints over them
    order = sorted(range(len(cr.tentacles)), key=lambda i: i not in cr.back)
    for i in order:
        cells, dirs, club = cr.tentacles[i]
        colour = back_c if i in cr.back else body_c
        part = f"t{i}"
        for j, (cx, cy) in enumerate(cells):
            din = dirs[j]
            dout = dirs[j + 1] if j + 1 < len(cells) else din
            skip = None
            if dout != din:  # elbow: drop the outer corner stud, use a quarter circle
                ox, oy = din[0] - dout[0], din[1] - dout[1]
                skip = (2 * cx + (ox > 0), 2 * cy + (oy > 0))
                ix, iy = 2 * cx + 1 - ox, 2 * cy + 1 - oy   # inner corner (stud units)
                specials.append(("quarter", (ix, iy), (ox, oy), colour, part))
            elif j == len(cells) - 1 and not club:          # rounded tip
                specials.append(("round2", (2 * cx, 2 * cy), colour, part))
            for dx in (0, 1):
                for dy in (0, 1):
                    s = (2 * cx + dx, 2 * cy + dy)
                    if s != skip:
                        put(*s, part, colour)
        if club:
            cx, cy = cells[-1]
            specials.append(("round4", (2 * cx + 1, 2 * cy + 1), colour, part))
            for dx in range(-1, 3):
                for dy in range(-1, 3):
                    if dx in (-1, 2) and dy in (-1, 2):
                        continue
                    s = (2 * cx + dx, 2 * cy + dy)
                    if s not in grid or grid[s][0] == part:
                        put(*s, part, colour)

    # head and body
    for (x, y), corners in cr.body:
        tl, tr, _, _ = corners
        for dx in (0, 1):
            for dy in (0, 1):
                if (tl and dx == 0 and dy == 0) or (tr and dx == 1 and dy == 0):
                    continue
                put(2 * x + dx, 2 * y + dy, "body", body_c)
        if tl:
            specials.append(("quarter", (2 * x + 2, 2 * y + 2), (-1, -1), body_c, "body"))
        if tr:
            specials.append(("quarter", (2 * x, 2 * y + 2), (1, -1), body_c, "body"))

    # squid mantle point and fins: rasterise the polygons at stud level
    k = 2.0 / cr.S
    for _kind, pts in cr.extra:
        poly = [(px * k, py * k) for px, py in pts]
        xs, ys = [p[0] for p in poly], [p[1] for p in poly]
        for sx in range(int(min(xs)) - 1, int(max(xs)) + 2):
            for sy in range(int(min(ys)) - 1, int(max(ys)) + 2):
                if _inside(sx + 0.5, sy + 0.5, poly):
                    put(sx, sy, "body", body_c)

    # a few accent spots on the head
    head = [s for s, (p, _) in grid.items() if p == "body"]
    eye_rows = {2 * cr.eyes[0][1] + d for d in (-2, -1, 0, 1)}
    head = [s for s in head if s[1] < min(eye_rows)]
    for s in rng.sample(head, k=min(len(head), rng.randint(2, 5))):
        put(*s, "spots", spot_c)

    # eyes: Round 4x4 ring in body colour, Round 2x2 white on top, Round 1x1 black pupil
    for n, (vx, vy) in enumerate(cr.eyes):
        bx, by = 2 * vx, 2 * vy
        for dx in range(-2, 2):
            for dy in range(-2, 2):
                if dx in (-2, 1) and dy in (-2, 1):
                    continue
                put(bx + dx, by + dy, f"eyering{n}", body_c)
        specials.append(("round4", (bx, by), body_c, f"eyering{n}"))
        specials.append(("eye", (bx, by), n))

    # drop any rounded piece whose studs got painted over by something else
    # (round plates first, and no two pieces may share a stud)
    keep, taken = [], set()
    prio = {"eye": 0, "round4": 1, "quarter": 2, "round2": 3}
    for sp in sorted(specials, key=lambda sp: prio[sp[0]]):
        if sp[0] == "eye":
            keep.append(sp)
            continue
        studs = special_studs(sp)
        if all(grid.get(s) == (sp[-1], sp[-2]) and s not in taken for s in studs):
            keep.append(sp)
            taken.update(studs)
    return grid, keep


def special_studs(sp):
    kind = sp[0]
    if kind == "quarter":
        (ix, iy), (qx, qy) = sp[1], sp[2]
        # studs in the quadrant from the inner corner, minus the far one
        xs = [ix, ix + 1] if qx > 0 else [ix - 1, ix - 2]
        ys = [iy, iy + 1] if qy > 0 else [iy - 1, iy - 2]
        return [(x, y) for x in xs for y in ys if not (x == xs[1] and y == ys[1])]
    if kind == "round2":
        x, y = sp[1]
        return [(x, y), (x + 1, y), (x, y + 1), (x + 1, y + 1)]
    if kind == "round4":
        cx, cy = sp[1]
        return [(cx + dx, cy + dy) for dx in range(-2, 2) for dy in range(-2, 2)
                if not (dx in (-2, 1) and dy in (-2, 1))]
    return []


def _inside(x, y, poly):
    inside = False
    j = len(poly) - 1
    for i in range(len(poly)):
        xi, yi = poly[i]
        xj, yj = poly[j]
        if (yi > y) != (yj > y) and x < (xj - xi) * (y - yi) / (yj - yi + 1e-12) + xi:
            inside = not inside
        j = i
    return inside


def pack(grid, rng, used=None):
    """Greedy fill of each part with standard plates. Returns [(x, y, w, h, colour)]."""
    shapes = set()
    for w, h in BRICKS:
        shapes.add((w, h))
        shapes.add((h, w))
    shapes = list(shapes)
    used = set(used or ())
    bricks = []
    for (x, y) in sorted(grid, key=lambda s: (s[1], s[0])):
        if (x, y) in used:
            continue
        part, colour = grid[(x, y)]
        rng.shuffle(shapes)
        shapes.sort(key=lambda s: -s[0] * s[1])
        for w, h in shapes:
            cells = [(x + i, y + j) for i in range(w) for j in range(h)]
            if all(c in grid and c not in used and grid[c] == (part, colour) for c in cells):
                used.update(cells)
                bricks.append((x, y, w, h, colour))
                break
    return bricks


def shade(rgb, f):
    if f >= 1:
        return tuple(int(c + (255 - c) * (f - 1)) for c in rgb)
    return tuple(int(c * f) for c in rgb)


def draw_stud(dr, cx, cy, P, rgb, flat=False):
    r = P * 0.31
    if not flat:
        dr.ellipse([cx - r + P * 0.05, cy - r + P * 0.07, cx + r + P * 0.05, cy + r + P * 0.07],
                   fill=shade(rgb, 0.62))
    dr.ellipse([cx - r, cy - r, cx + r, cy + r], fill=shade(rgb, 1.0 if flat else 1.08),
               outline=shade(rgb, 0.8))
    hr = r * 0.55
    dr.arc([cx - hr - r * 0.2, cy - hr - r * 0.2, cx + hr - r * 0.2, cy + hr - r * 0.2],
           190, 260, fill=shade(rgb, 1.45), width=max(1, int(P * 0.06)))


def _seam_fill(dr, fn, box, rgb, **kw):
    fn([box[0] - 1, box[1] - 1, box[2] + 1, box[3] + 1], fill=shade(rgb, 0.45), **kw)
    fn(box, fill=rgb, **kw)


def draw_special(dr, sp, P, x0, y0):
    kind = sp[0]
    X = lambda v: (v - x0) * P
    Y = lambda v: (v - y0) * P
    if kind == "quarter":
        (ix, iy), (qx, qy), colour = sp[1], sp[2], sp[3]
        rgb = COLOURS[colour]
        start = {(1, 1): 0, (-1, 1): 90, (-1, -1): 180, (1, -1): 270}[(qx, qy)]
        cxp, cyp, r = X(ix), Y(iy), 2 * P - 1
        box = [cxp - r, cyp - r, cxp + r, cyp + r]
        dr.pieslice([box[0] - 1, box[1] - 1, box[2] + 1, box[3] + 1], start, start + 90,
                    fill=shade(rgb, 0.45))
        dr.pieslice(box, start, start + 90, fill=rgb)
        rr = r - P * 0.08
        dr.arc([cxp - rr, cyp - rr, cxp + rr, cyp + rr], start, start + 90,
               fill=shade(rgb, 0.8), width=max(1, int(P * 0.07)))
        studs = special_studs(sp)
    elif kind == "round2":
        (x, y), colour = sp[1], sp[2]
        rgb = COLOURS[colour]
        _seam_fill(dr, dr.ellipse, [X(x) + 1, Y(y) + 1, X(x + 2) - 2, Y(y + 2) - 2], rgb)
        studs = special_studs(sp)
    elif kind == "round4":
        (cx, cy), colour = sp[1], sp[2]
        rgb = COLOURS[colour]
        _seam_fill(dr, dr.ellipse, [X(cx - 2) + 1, Y(cy - 2) + 1, X(cx + 2) - 2, Y(cy + 2) - 2], rgb)
        dr.ellipse([X(cx) - P * 0.25, Y(cy) - P * 0.25, X(cx) + P * 0.25, Y(cy) + P * 0.25],
                   fill=shade(rgb, 0.5))  # centre hole
        studs = [s for s in special_studs(sp) if s[0] in (cx - 2, cx + 1) or s[1] in (cy - 2, cy + 1)]
    elif kind == "eye":
        (bx, by), n = sp[1], sp[2]
        white, black = COLOURS["White"], COLOURS["Black"]
        _seam_fill(dr, dr.ellipse, [X(bx - 1) + 1, Y(by - 1) + 1, X(bx + 1) - 2, Y(by + 1) - 2], white)
        pupil = (bx, by) if n == 0 else (bx - 1, by)
        for s in [(bx - 1, by - 1), (bx, by - 1), (bx - 1, by), (bx, by)]:
            if s != pupil:
                draw_stud(dr, X(s[0] + 0.5), Y(s[1] + 0.5), P, white)
        px, py = X(pupil[0] + 0.5), Y(pupil[1] + 0.5)
        r = P * 0.47
        _seam_fill(dr, dr.ellipse, [px - r, py - r, px + r, py + r], black)
        draw_stud(dr, px, py, P, black)
        return
    for sx, sy in studs:
        draw_stud(dr, X(sx + 0.5), Y(sy + 0.5), P, rgb)


def render(bricks, P, baseplate, bbox, specials=()):
    x0, y0, x1, y1 = bbox
    W, H = x1 - x0, y1 - y0
    img = Image.new("RGB", (W * P, H * P), (235, 238, 242))
    dr = ImageDraw.Draw(img)
    if baseplate:
        bp = COLOURS["Blue"]
        dr.rectangle([0, 0, W * P, H * P], fill=bp)
        for sx in range(W):
            for sy in range(H):
                draw_stud(dr, (sx + 0.5) * P, (sy + 0.5) * P, P, bp, flat=True)
    for x, y, w, h, colour in bricks:
        rgb = COLOURS[colour]
        X0, Y0 = (x - x0) * P, (y - y0) * P
        X1, Y1 = X0 + w * P - 1, Y0 + h * P - 1
        dr.rectangle([X0, Y0, X1, Y1], fill=shade(rgb, 0.45))          # seam / shadow
        dr.rectangle([X0 + 1, Y0 + 1, X1 - 1, Y1 - 1], fill=rgb)
        b = max(1, int(P * 0.07))
        dr.rectangle([X0 + 1, Y0 + 1, X1 - 1, Y0 + b], fill=shade(rgb, 1.25))  # top bevel
        dr.rectangle([X0 + 1, Y0 + 1, X0 + b, Y1 - 1], fill=shade(rgb, 1.15))  # left bevel
        dr.rectangle([X0 + 1, Y1 - b, X1 - 1, Y1 - 1], fill=shade(rgb, 0.75))  # bottom
        dr.rectangle([X1 - b, Y0 + 1, X1 - 1, Y1 - 1], fill=shade(rgb, 0.82))  # right
        for i in range(w):
            for j in range(h):
                draw_stud(dr, X0 + (i + 0.5) * P, Y0 + (j + 0.5) * P, P, rgb)
    order = {"quarter": 0, "round2": 0, "round4": 1, "eye": 2}
    for sp in sorted(specials, key=lambda s: order[s[0]]):
        draw_special(dr, sp, P, x0, y0)
    return img


def parts_list(bricks, specials):
    c = Counter()
    for _x, _y, w, h, colour in bricks:
        a, b = sorted((w, h))
        c[(colour, f"Plate {a} x {b}", PLATES[(a, b)])] += 1
    for sp in specials:
        if sp[0] == "eye":
            c[("White",) + ROUND2] += 1
            c[("Black",) + ROUND1] += 1
        else:
            name = {"quarter": QUARTER, "round2": ROUND2, "round4": ROUND4}[sp[0]]
            colour = sp[3] if sp[0] == "quarter" else sp[2]
            c[(colour,) + name] += 1
    return sorted(c.items(), key=lambda kv: (kv[0][0], kv[0][1]))


def main():
    ap = argparse.ArgumentParser(description="Random LEGO brick squid/octopus mosaic")
    ap.add_argument("-o", "--output", default="lego_squid.png")
    ap.add_argument("--kind", choices=["squid", "octopus"], default="squid")
    ap.add_argument("--seed", type=int, default=None)
    ap.add_argument("--colour", choices=sorted(SCHEMES) + ["random"], default="random")
    ap.add_argument("--stud", type=int, default=28, help="pixels per stud")
    ap.add_argument("--symmetric", action="store_true")
    ap.add_argument("--no-baseplate", action="store_true")
    ap.add_argument("--parts", default=None, help="save the parts list as CSV")
    a = ap.parse_args()

    seed = a.seed if a.seed is not None else random.randrange(10**6)
    cr, rng = grow(seed, a.kind, a.symmetric)
    scheme = SCHEMES[rng.choice(sorted(SCHEMES)) if a.colour == "random" else a.colour]
    grid, specials = studs_from_creature(cr, rng, scheme)
    claimed = {s for sp in specials for s in special_studs(sp)}
    bricks = pack(grid, rng, used=claimed)

    # fit onto a standard 32x32 or 48x48 baseplate when possible
    xs = [s[0] for s in grid]
    ys = [s[1] for s in grid]
    w, h = max(xs) - min(xs) + 1, max(ys) - min(ys) + 1
    side = next((n for n in (32, 48) if n >= max(w, h) + 2), max(w, h) + 2)
    x0 = min(xs) - (side - w) // 2
    y0 = min(ys) - (side - h) // 2
    img = render(bricks, a.stud, not a.no_baseplate, (x0, y0, x0 + side, y0 + side), specials)
    img.save(a.output)

    parts = parts_list(bricks, specials)
    total = sum(n for _, n in parts)
    print(f"saved {a.output} (seed {seed}, {scheme[0]}, {side}x{side} baseplate)")
    print(f"{total} pieces:")
    for (colour, name, pid), n in parts:
        print(f"  {n:3d} x {name:<28} {pid:>6}  {colour}")
    if a.parts:
        with open(a.parts, "w", newline="") as f:
            wtr = csv.writer(f)
            wtr.writerow(["quantity", "part", "part number", "colour"])
            for (colour, name, pid), n in parts:
                wtr.writerow([n, name, pid, colour])
            if not a.no_baseplate:
                wtr.writerow([1, f"Baseplate {side} x {side}", BASEPLATE.get(side, ""), "Blue"])
        print(f"parts list saved to {a.parts}")


if __name__ == "__main__":
    main()
