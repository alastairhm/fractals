#!/usr/bin/env python3
"""
cracks.py - random "cracked tiles" generator.

Rays fan out from near a random hub to the edges of a square, and the
square is cut into pieces along them. Each piece is shrunk and its corners
rounded, so the background shows through as cracks. Where the lines meet near
the hub you get a cluster of small pebble-shaped pieces, and one optional
round-ended piece makes the whole tile look like a sunburst.

Use --halftone edge to have each piece fade in from its edges in halftone
dots, or --halftone hub to have pieces go from pale dots near the hub to solid
further out.

Use --grid N for a 10 PRINT style grid of N x N tiles, each one random and
turned 0/90/180/270 degrees.

Needs: shapely, pillow, numpy
    pip install shapely pillow numpy

Examples:
    python cracks.py                          # one tile, orange on black
    python cracks.py --grid 4 --seed 42       # 4x4 grid of tiles
    python cracks.py --halftone edge          # pieces fade in from their edges
    python cracks.py --halftone hub --grid 3  # pale near each hub
    python cracks.py --halftone hub --sheet 4x4 --seed 101 -o sheet.png
    python cracks.py --fg "#111" --bg "#f2e8d5" --svg
"""

import argparse
import math
import random

import numpy as np
import shapely
from PIL import Image, ImageDraw
from shapely import affinity
from shapely.geometry import LineString, MultiPolygon, Point, Polygon, box
from shapely.ops import polygonize, unary_union


# ----------------------------------------------------------------------------
# Geometry
# ----------------------------------------------------------------------------

def long_line(p, angle, length):
    """A line through point p at the given angle, long enough to cross the tile."""
    dx, dy = math.cos(angle) * length, math.sin(angle) * length
    return LineString([(p[0] - dx, p[1] - dy), (p[0] + dx, p[1] + dy)])


def make_tile(rng, size, n_lines, spread, cuts, blob_chance):
    """
    Cut a size x size square into pieces. Returns a list of shapely Polygons
    (before shrinking and rounding).
    """
    frame = box(0, 0, size, size)
    L = size * 3

    # Hub somewhere off centre, but not too near the edges.
    hx = rng.uniform(0.25, 0.6) * size
    hy = rng.uniform(0.3, 0.7) * size
    hub = (hx, hy)

    lines = []

    # Rays heading out from near the hub. Each one starts a little behind its
    # own point, so it overshoots the hub and crosses its neighbours there,
    # which is what makes the cluster of small pebbles in the middle.
    jitter = spread * size
    base = rng.uniform(0, 2 * math.pi)
    for i in range(n_lines):
        a = base + (i + rng.uniform(-0.3, 0.3)) * 2 * math.pi / n_lines
        px, py = hx + rng.gauss(0, jitter), hy + rng.gauss(0, jitter)
        back = rng.uniform(0.04, 0.12) * size
        dx, dy = math.cos(a), math.sin(a)
        lines.append(LineString([(px - dx * back, py - dy * back),
                                 (px + dx * L, py + dy * L)]))

    # A few cuts right across the tile, roughly horizontal.
    for _ in range(cuts):
        y = rng.uniform(0.15, 0.85) * size
        a = rng.uniform(-0.08, 0.08)
        lines.append(long_line((size / 2, y), a, L))

    # Optional round-ended piece: a disc next to the hub that the lines avoid.
    disc = None
    if rng.random() < blob_chance:
        r = size * rng.uniform(0.09, 0.14)
        ang = rng.uniform(0, 2 * math.pi)
        c = (hx + math.cos(ang) * r * 1.25, hy + math.sin(ang) * r * 1.25)
        disc = Point(c).buffer(r, quad_segs=32)
        if frame.buffer(-size * 0.05).contains(disc):
            lines = [ln.difference(disc) for ln in lines]
            lines.append(disc.exterior)
        else:
            disc = None

    lines = [ln.intersection(frame) for ln in lines]
    lines.append(frame.exterior)
    pieces = list(polygonize(unary_union(lines)))

    # Join the disc to the biggest piece it shares a long edge with,
    # pointing away from the hub, giving the round-ended wedge.
    if disc is not None:
        inside = [p for p in pieces if p.representative_point().within(disc)]
        if inside:
            core = inside[0]
            hub_pt = Point(hub)
            best, best_score = None, 0
            for p in pieces:
                if p is core:
                    continue
                shared = p.boundary.intersection(core.boundary).length
                if shared < core.length * 0.08:
                    continue
                # favour big pieces on the far side from the hub
                away = p.centroid.distance(hub_pt) - core.centroid.distance(hub_pt)
                score = p.area * (1.5 if away > 0 else 0.5)
                if score > best_score:
                    best, best_score = p, score
            if best is not None:
                merged = unary_union([core, best])
                pieces = [p for p in pieces if p is not core and p is not best]
                pieces.append(merged)

    return pieces, hub


def soften(poly, gap, radius):
    """Shrink a piece by half the gap and round its corners."""
    shrunk = poly.buffer(-(gap / 2 + radius), join_style="mitre", mitre_limit=10)
    if shrunk.is_empty:
        return []
    rounded = shrunk.buffer(radius, quad_segs=16)
    if rounded.is_empty:
        return []
    if isinstance(rounded, MultiPolygon):
        return list(rounded.geoms)
    return [rounded]


def build(args, rng):
    """All the finished pieces for the whole picture, in pixel coordinates."""
    W = args.size
    n = args.grid
    margin = args.gap / 2  # outer border matches the cracks
    cell = (W - 2 * margin) / n

    shapes, hubs = [], []
    for gy in range(n):
        for gx in range(n):
            lines = args.lines or rng.randint(9, 14)
            pieces, hub = make_tile(rng, cell, lines, args.spread, args.cuts, args.blob)
            rot = rng.choice([0, 90, 180, 270]) if n > 1 else 0
            ox = margin + gx * cell
            oy = margin + gy * cell
            h = Point(hub)
            if rot:
                h = affinity.rotate(h, rot, origin=(cell / 2, cell / 2))
            hubs.append((h.x + ox, h.y + oy))
            tile_shapes = []
            for p in pieces:
                for q in soften(p, args.gap, args.radius):
                    if q.area < (args.gap * 0.6) ** 2:
                        continue
                    if rot:
                        q = affinity.rotate(q, rot, origin=(cell / 2, cell / 2))
                    tile_shapes.append(affinity.translate(q, ox, oy))
            shapes.append(tile_shapes)
    return shapes, hubs, cell


# ----------------------------------------------------------------------------
# Halftone
# ----------------------------------------------------------------------------

def halftone_dots(tiles, hubs, cell, args):
    """
    Dots on a rotated grid, one list per piece: (x, y, r). Each dot's size comes
    from a tone between 0 (no dot) and 1 (dots big enough to merge into solid).

    edge: pieces fade in from their edges, solid in the middle
    hub:  pieces near the hub are pale dots, getting solid further out
    """
    W = args.size
    sp = args.dot
    a = math.radians(args.angle)
    ca, sa = math.cos(a), math.sin(a)

    # rotated grid big enough to cover the canvas
    n = int(W * 1.5 / sp) + 2
    i, j = np.meshgrid(np.arange(-n, n), np.arange(-n, n))
    u, v = i.ravel() * sp, j.ravel() * sp
    xs = W / 2 + u * ca - v * sa
    ys = W / 2 + u * sa + v * ca
    keep = (xs > -sp) & (xs < W + sp) & (ys > -sp) & (ys < W + sp)
    xs, ys = xs[keep], ys[keep]

    fade = args.fade * cell
    out = []
    for tile, hub in zip(tiles, hubs):
        for shp in tile:
            minx, miny, maxx, maxy = shp.bounds
            m = (xs >= minx - sp) & (xs <= maxx + sp) & (ys >= miny - sp) & (ys <= maxy + sp)
            px, py = xs[m], ys[m]
            # include dots just outside: they get clipped to the piece anyway
            pts = shapely.points(px, py)
            d_in = shapely.distance(shp.boundary, pts)
            inside = shapely.contains_xy(shp, px, py)
            near = inside | (d_in < sp)
            px, py, d_in, inside = px[near], py[near], d_in[near], inside[near]
            if args.halftone == "edge":
                t = np.where(inside, d_in, -d_in) / fade
            else:  # hub
                t = np.hypot(px - hub[0], py - hub[1]) / fade
            t = np.clip(t, 0, 1) ** args.gamma
            r = 0.72 * sp * np.sqrt(t)
            ok = r > sp * 0.05
            out.append((shp, list(zip(px[ok], py[ok], r[ok]))))
    return out


# ----------------------------------------------------------------------------
# Output
# ----------------------------------------------------------------------------

def _poly(d, s, ss, fill, holes):
    d.polygon([(x * ss, y * ss) for x, y in s.exterior.coords], fill=fill)
    for hole in s.interiors:
        d.polygon([(x * ss, y * ss) for x, y in hole.coords], fill=holes)


def render_png(shapes, dots, size, fg, bg, path, ss=3):
    """Draw at ss x size then scale down, for smooth edges."""
    mask = Image.new("L", (size * ss, size * ss), 0)
    d = ImageDraw.Draw(mask)
    for s in shapes:
        _poly(d, s, ss, 255, 0)
    if dots is not None:
        ink = Image.new("L", mask.size, 0)
        di = ImageDraw.Draw(ink)
        for _, ds in dots:
            for x, y, r in ds:
                di.ellipse(((x - r) * ss, (y - r) * ss, (x + r) * ss, (y + r) * ss), fill=255)
        mask = Image.fromarray(np.minimum(np.asarray(mask), np.asarray(ink)))
    img = Image.composite(Image.new("RGB", mask.size, fg), Image.new("RGB", mask.size, bg), mask)
    img.resize((size, size), Image.LANCZOS).save(path)


def write_svg(shapes, dots, size, fg, bg, path):
    def ring(coords):
        pts = list(coords)
        return "M" + " L".join(f"{x:.2f},{y:.2f}" for x, y in pts) + " Z"

    def pathd(s):
        return ring(s.exterior.coords) + "".join(" " + ring(h.coords) for h in s.interiors)

    out = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{size}" height="{size}" '
        f'viewBox="0 0 {size} {size}">',
        f'<rect width="100%" height="100%" fill="{bg}"/>',
    ]
    if dots is None:
        out.append(f'<g fill="{fg}" fill-rule="evenodd">')
        out += [f'<path d="{pathd(s)}"/>' for s in shapes]
        out.append("</g>")
    else:
        out.append(f'<defs><clipPath id="pieces" clip-rule="evenodd">')
        out += [f'<path d="{pathd(s)}"/>' for s in shapes]
        out.append(f'</clipPath></defs><g fill="{fg}" clip-path="url(#pieces)">')
        for _, ds in dots:
            out += [f'<circle cx="{x:.2f}" cy="{y:.2f}" r="{r:.2f}"/>' for x, y, r in ds]
        out.append("</g>")
    out.append("</svg>")
    with open(path, "w") as f:
        f.write("\n".join(out))


# ----------------------------------------------------------------------------

def make_sheet(args, seed, thumb=480, pad=24, label=36):
    """A grid of pictures with consecutive seeds, each labelled with its seed."""
    import os
    import tempfile
    from PIL import ImageFont

    cols, rows = (int(v) for v in args.sheet.lower().split("x"))
    W = cols * thumb + (cols + 1) * pad
    H = rows * (thumb + label + pad) + pad + 60
    sheet = Image.new("RGB", (W, H), "#111111")
    d = ImageDraw.Draw(sheet)

    def font(names, size):
        for n in names:
            try:
                return ImageFont.truetype(n, size)
            except OSError:
                pass
        return ImageFont.load_default()

    small = font(["DejaVuSansMono.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono.ttf"], 22)
    big = font(["DejaVuSansMono-Bold.ttf", "/usr/share/fonts/truetype/dejavu/DejaVuSansMono-Bold.ttf"], 28)
    title = "cracks.py" + (f"  --halftone {args.halftone}" if args.halftone != "off" else "")
    if args.grid > 1:
        title += f"  --grid {args.grid}"
    d.text((pad, pad + 8), title, font=big, fill=args.bg)

    tmp = os.path.join(tempfile.mkdtemp(), "t.png")
    for i in range(cols * rows):
        s = seed + i
        rng = random.Random(s)
        tiles, hubs, cell = build(args, rng)
        shapes = [p for t in tiles for p in t]
        dots = halftone_dots(tiles, hubs, cell, args) if args.halftone != "off" else None
        render_png(shapes, dots, args.size, args.fg, args.bg, tmp)
        x = pad + (i % cols) * (thumb + pad)
        y = 60 + pad + (i // cols) * (thumb + label + pad)
        sheet.paste(Image.open(tmp).resize((thumb, thumb), Image.LANCZOS), (x, y))
        d.text((x, y + thumb + 6), f"seed {s}", font=small, fill="#dddddd")
    os.remove(tmp)
    sheet.save(args.out)
    print(f"wrote {args.out}  (seeds {seed}-{seed + cols * rows - 1})")


def main():
    ap = argparse.ArgumentParser(description="Random cracked-tile generator")
    ap.add_argument("--size", type=int, default=1080, help="image size in pixels (default 1080)")
    ap.add_argument("--grid", type=int, default=1, help="N x N grid of tiles (default 1)")
    ap.add_argument("--lines", type=int, default=0, help="lines per tile (default random 9-14)")
    ap.add_argument("--cuts", type=int, default=2, help="roughly horizontal cuts per tile (default 2)")
    ap.add_argument("--spread", type=float, default=0.05,
                    help="how loosely lines bunch round the hub, as a fraction of the tile (default 0.05)")
    ap.add_argument("--gap", type=float, default=None, help="crack width in pixels (default scales with tile)")
    ap.add_argument("--radius", type=float, default=None, help="corner radius in pixels (default scales with tile)")
    ap.add_argument("--blob", type=float, default=0.8,
                    help="chance of the round-ended piece in each tile, 0-1 (default 0.8)")
    ap.add_argument("--fg", default="#000000", help="piece colour (default black)")
    ap.add_argument("--bg", default="#ff7f00", help="crack/background colour (default orange)")
    ap.add_argument("--halftone", choices=["off", "edge", "hub"], default="off",
                    help="halftone shading: edge = pieces fade in from their edges, "
                         "hub = pale near the hub, solid further out (default off)")
    ap.add_argument("--fade", type=float, default=None,
                    help="how far the fade reaches, as a fraction of the tile "
                         "(default 0.08 for edge, 0.6 for hub)")
    ap.add_argument("--dot", type=float, default=None, help="halftone dot spacing in pixels (default size/110)")
    ap.add_argument("--angle", type=float, default=45, help="halftone screen angle in degrees (default 45)")
    ap.add_argument("--gamma", type=float, default=1.0, help="tone curve: >1 keeps more of each piece pale (default 1)")
    ap.add_argument("--seed", type=int, default=None, help="random seed")
    ap.add_argument("-o", "--out", default="cracks.png", help="output PNG (default cracks.png)")
    ap.add_argument("--sheet", default=None,
                    help="contact sheet, e.g. 4x4: consecutive seeds from --seed, each labelled")
    ap.add_argument("--svg", action="store_true", help="also write an SVG next to the PNG")
    args = ap.parse_args()

    seed = args.seed if args.seed is not None else random.randrange(1_000_000)
    rng = random.Random(seed)
    np.random.seed(seed)

    cell = args.size / args.grid
    if args.gap is None:
        args.gap = max(3.0, cell * 0.016)
    if args.radius is None:
        args.radius = max(2.0, cell * 0.022)

    if args.fade is None:
        args.fade = 0.08 if args.halftone == "edge" else 0.6
    if args.dot is None:
        args.dot = max(3.0, args.size / 110)

    if args.sheet:
        make_sheet(args, seed)
        return

    tiles, hubs, cell = build(args, rng)
    shapes = [s for t in tiles for s in t]
    dots = halftone_dots(tiles, hubs, cell, args) if args.halftone != "off" else None
    render_png(shapes, dots, args.size, args.fg, args.bg, args.out)
    print(f"wrote {args.out}  (seed {seed}, {len(shapes)} pieces)")
    if args.svg:
        svg = args.out.rsplit(".", 1)[0] + ".svg"
        write_svg(shapes, dots, args.size, args.fg, args.bg, svg)
        print(f"wrote {svg}")


if __name__ == "__main__":
    main()
