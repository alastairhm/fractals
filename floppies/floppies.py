#!/usr/bin/env python3
"""
floppies.py - a "10 PRINT" style random tiling made of 3.5" floppy disks.

Like the classic C64 one-liner  10 PRINT CHR$(205.5+RND(1)); : GOTO 10
each cell makes one random choice - here, which of 4 directions the floppy
faces (0, 90, 180, 270 degrees). The chamfered corner, shutter and label
line up into a maze-like pattern.

Usage examples (from the repo root):
    python3 floppies/floppies.py                         # 12x8 grid, classic colours
    python3 floppies/floppies.py --cols 20 --rows 12 --seed 42
    python3 floppies/floppies.py --palette rainbow --gap 6
    python3 floppies/floppies.py --palette mono --colour "#1f3a68"
    python3 floppies/floppies.py --labels blank --bg "#f2efe6"
    python3 floppies/floppies.py --labels text            # handwritten retro disk names
    python3 floppies/floppies.py --single 0.15            # more single-density disks
    python3 floppies/floppies.py --big 0.1                # more 5.25" disks (2x2 cells)

Writes FILE.png and FILE.svg (default floppies.png / floppies.svg; -o sets
the name, with or without an extension). The PNG needs cairosvg.

--labels text uses the "Permanent Marker" and "Caveat" fonts if installed
(Google Fonts / npm @fontsource), falling back to Comic Relief or cursive.
Pass --embed-fonts DIR to embed .woff files from DIR so the SVG looks the
same in any browser.
"""
import argparse
import base64
import html
import math
import os
import random

PALETTES = {
    # mostly black/grey disks with the odd coloured one, like a real disk box
    "classic": [("#1c1c1e", 6), ("#3a3d42", 3), ("#1f3a68", 1), ("#b03a2e", 1),
                ("#2e7d4f", 1), ("#d9a400", 1)],
    "rainbow": [("#d64541", 1), ("#e67e22", 1), ("#e6b800", 1), ("#2e8b57", 1),
                ("#2f6fb5", 1), ("#6c3483", 1), ("#1c1c1e", 1), ("#17a2a2", 1)],
}
LABEL_STRIPES = ["#d64541", "#2f6fb5", "#2e8b57", "#e6b800", "#e67e22", "#8e44ad"]
INKS = ["#1a2a6c", "#222222", "#1a2a6c", "#8b1a1a"]


def shade(hex_colour, factor):
    """Lighten (factor > 1) or darken (factor < 1) a #rrggbb colour."""
    h = hex_colour.lstrip("#")
    r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
    if factor >= 1:
        r, g, b = (int(c + (255 - c) * (factor - 1)) for c in (r, g, b))
    else:
        r, g, b = (int(c * factor) for c in (r, g, b))
    return "#{:02x}{:02x}{:02x}".format(*(max(0, min(255, c)) for c in (r, g, b)))


def weighted_choice(rng, items):
    total = sum(w for _, w in items)
    pick = rng.uniform(0, total)
    for value, w in items:
        pick -= w
        if pick <= 0:
            return value
    return items[-1][0]


def scribble(rng, x0, y, width, ink):
    """A wobbly 'handwriting' line sitting on a label rule."""
    pts = []
    x = x0
    end = x0 + width
    phase = rng.uniform(0, math.tau)
    while x < end:
        amp = rng.uniform(0.6, 1.6)
        pts.append(f"{x:.1f},{y - 1.6 + amp * math.sin(phase):.1f}")
        x += rng.uniform(0.8, 1.6)
        phase += rng.uniform(1.6, 2.6)
    return (f'<polyline points="{" ".join(pts)}" fill="none" stroke="{ink}" '
            f'stroke-width="0.7" stroke-linecap="round" stroke-linejoin="round"/>')


TITLES = [
    "BACKUP 1993", "TAX RETURN 94", "WORKBENCH 1.3", "KICKSTART 1.3", "DELUXE PAINT",
    "MONKEY ISLAND 2", "LEMMINGS", "ELITE", "SAVE GAMES", "DO NOT ERASE!",
    "DEMOS", "PD LIBRARY", "VIRUS?!", "ESSAY FINAL", "ESSAY FINAL (2)", "PHOTOS",
    "QBASIC", "PROJECT X", "FONTS", "DRIVERS", "BOOT DISK", "SPEEDBALL 2",
    "SENSIBLE SOCCER", "CANNON FODDER", "X-COPY", "WIN 3.1", "DOS 6.22",
    "MUM'S RECIPES", "CV + LETTERS", "MODS", "TRACKER", "DOOM", "WOLF 3D",
    "SIM CITY", "CIV", "TURRICAN II", "CHAOS ENGINE", "PRINTER DRIVER",
    "NORTON UTILS", "MISC", "???", "STUFF", "DISK DOCTOR", "COMPILERS",
    "C64 EMU", "MAGAZINE COVER DISK", "ZOOL", "FRONTIER", "HOMEWORK", "LOTUS 123",
]
SUBTITLES = [
    "DISK {n} OF {m}", "DISK {n}/{m}", "{d:02d}/{mo:02d}/{y}", "720K", "1.44MB",
    "COPY", "ORIGINAL", "v{n}.{m}", "FORMATTED", "DO NOT LEND", "BACKUP",
    "WRITE PROTECT!", "WORKS?", "BROKEN", "NEW", "SIDE A",
]
HAND_FONTS = [  # (family, approx char width in em, size factor, weight)
    ("'Permanent Marker', 'Comic Relief', cursive", 0.62, 0.85, "normal"),
    ("Caveat, 'Comic Relief', cursive", 0.5, 1.15, "bold"),
]


def subtitle(rng):
    t = rng.choice(SUBTITLES)
    m = rng.randint(2, 6)
    return t.format(n=rng.randint(1, m), m=m, d=rng.randint(1, 28),
                    mo=rng.randint(1, 12), y=rng.randint(86, 99))


def hand_text(rng, text, x, y, max_w, size, ink, font):
    family, char_w, factor, weight = font
    fs = size * factor
    est = len(text) * char_w * fs
    if est > max_w:
        fs *= max_w / est
    tilt = rng.uniform(-2.5, 2.5)
    return (f'<text x="{x}" y="{y - 0.8:.1f}" font-family="{family}" font-weight="{weight}" '
            f'font-size="{fs:.2f}" fill="{ink}" transform="rotate({tilt:.1f} {x} {y})">'
            f'{html.escape(text)}</text>')


def label_marks(rng, mode, x0, rules, width, size):
    """Scribbles or handwritten names on a label's ruled lines."""
    parts = []
    if mode == "blank":
        return parts
    ink = rng.choice(INKS)
    if mode == "scribble":
        for ry in rules[:rng.randint(0, 3)]:
            parts.append(scribble(rng, x0, ry, rng.uniform(width * 0.3, width * 0.9), ink))
        return parts
    if rng.random() < 0.08:
        return parts  # the odd unlabelled disk
    font = rng.choice(HAND_FONTS)
    lines = []
    if rng.random() < 0.15 and len(rules) > 2:
        lines.append(("strike", rng.choice(TITLES)))  # relabelled disk
    lines.append(("text", rng.choice(TITLES)))
    if rng.random() < 0.6:
        lines.append(("text", subtitle(rng)))
    for (kind, txt), ry in zip(lines, rules):
        parts.append(hand_text(rng, txt, x0, ry, width, size, ink, font))
        if kind == "strike":
            fam, cw, fac, _ = font
            sw = min(width, len(txt) * cw * size * fac)
            parts.append(f'<line x1="{x0 - 1}" y1="{ry - size * 0.35:.1f}" '
                         f'x2="{x0 + sw + 1:.1f}" y2="{ry - size * 0.3:.1f}" stroke="{ink}" '
                         f'stroke-width="{size * 0.12:.2f}" stroke-linecap="round"/>')
    return parts


SINGLE_BODIES = ["#cfc8b8", "#b8b4ab", "#d8d2c2"]  # early beige/putty disks


def floppy(rng, body, labels="scribble", single=False):
    """One floppy in a 100x100 box, label side up, shutter at the top.

    single=True draws an early single-sided/single-density style disk:
    putty-coloured, no HD hole, and a plain printed label marked "1S".
    """
    dark = shade(body, 0.7)
    light = shade(body, 1.25)
    parts = []
    # body with the chamfered top-right corner
    parts.append(f'<path d="M3,0 H92 L100,8 V97 Q100,100 97,100 H3 Q0,100 0,97 V3 Q0,0 3,0 Z" '
                 f'fill="{body}" stroke="{dark}" stroke-width="0.8"/>')
    # recess the shutter slides in
    parts.append(f'<rect x="15" y="0" width="70" height="39" rx="1.5" fill="{dark}"/>')
    # metal shutter with its head-access window
    parts.append('<rect x="22" y="0" width="50" height="37" rx="1" fill="#b9bec5" '
                 'stroke="#8d939b" stroke-width="0.6"/>')
    parts.append('<rect x="22" y="0" width="50" height="5" fill="#d3d7dc"/>')
    parts.append(f'<rect x="51" y="6" width="11" height="26" rx="1" fill="{shade(body, 0.45)}"/>')
    # insertion arrow, top-left
    parts.append(f'<path d="M8,4 L12,10 L4,10 Z" fill="{light}"/>')
    # write-protect window (bottom-left) and HD hole (bottom-right)
    wp_open = rng.random() < 0.3
    parts.append(f'<rect x="3.5" y="86" width="7" height="8" rx="0.8" fill="{shade(body, 0.4)}"/>')
    parts.append(f'<rect x="4.2" y="{86.7 if wp_open else 90}" width="5.6" height="3.3" '
                 f'fill="{light}"/>')
    if not single:  # HD hole only on high-density disks
        parts.append(f'<rect x="89.5" y="86" width="7" height="8" rx="0.8" '
                     f'fill="{shade(body, 0.4)}"/>')
    # label, wrapping off the bottom edge
    parts.append('<path d="M14,47 Q14,45 16,45 H84 Q86,45 86,47 V100 H14 Z" fill="#f4f1e8"/>')
    if single:
        # plain printed band with a "1S" density marking instead of a colour stripe
        parts.append('<rect x="14" y="47" width="72" height="8" fill="#3b4a5c"/>')
        parts.append('<text x="80" y="53.3" font-family="Helvetica, Arial, sans-serif" '
                     'font-size="6" font-weight="bold" fill="#f4f1e8" '
                     'text-anchor="end">1S</text>')
        parts.append('<rect x="18" y="49.5" width="26" height="3" fill="#f4f1e8" opacity="0.7"/>')
    elif rng.random() < 0.75:
        parts.append(f'<rect x="14" y="47" width="72" height="4" '
                     f'fill="{rng.choice(LABEL_STRIPES)}"/>')
    rules = [60, 70, 80, 90]
    for ry in rules:
        parts.append(f'<line x1="18" y1="{ry}" x2="82" y2="{ry}" stroke="#c9c4b5" '
                     f'stroke-width="0.4"/>')
    # the printed band on single-density labels covers the top line, so start lower
    parts += label_marks(rng, labels, 19, rules[1:] if single else rules, 62, 9)
    return "\n".join(parts)


BIG_BODIES = [("#18181a", 8), ("#2b2b2e", 2), ("#2a3550", 1)]


def floppy525(rng, body, bg, labels="scribble"):
    """A 5.25" floppy in a 100x100 box: sleeve, label, hub, index hole, head slot."""
    media, hub = "#5e4128", "#8a6a45"
    edge = shade(body, 1.6)
    parts = [f'<rect x="0" y="0" width="100" height="100" rx="1.2" fill="{body}" '
             f'stroke="{edge}" stroke-width="0.5"/>']
    # write-protect notch on the right edge, stress-relief notches at the bottom
    parts.append(f'<rect x="96.5" y="22" width="4" height="7" fill="{bg}"/>')
    for nx in (37, 63):
        parts.append(f'<circle cx="{nx}" cy="100" r="2" fill="{bg}"/>')
    # sleeve seam folds along the top and sides
    parts.append(f'<path d="M2.5,3 V97 M97.5,3 V20 M97.5,31 V97" stroke="{shade(body, 1.3)}" '
                 f'stroke-width="0.4" fill="none"/>')
    # label, top-left
    parts.append('<rect x="7" y="5" width="62" height="22" rx="0.6" fill="#f4f1e8"/>')
    if rng.random() < 0.7:
        parts.append(f'<rect x="7" y="5" width="62" height="3.5" fill="{rng.choice(LABEL_STRIPES)}"/>')
    rules = [14, 19.5, 25]
    for ry in rules:
        parts.append(f'<line x1="10" y1="{ry}" x2="66" y2="{ry}" stroke="#c9c4b5" '
                     f'stroke-width="0.35"/>')
    parts += label_marks(rng, labels, 11, rules, 54, 5.5)
    # hub: media showing through, reinforcement ring, spindle hole
    parts.append(f'<circle cx="50" cy="52" r="15" fill="{media}"/>')
    parts.append(f'<circle cx="50" cy="52" r="10.5" fill="{hub}"/>')
    parts.append(f'<circle cx="50" cy="52" r="7" fill="{bg}"/>')
    # index hole
    parts.append(f'<circle cx="69" cy="56" r="2.2" fill="{media}"/>')
    # head access slot
    parts.append(f'<rect x="45" y="70" width="10" height="26" rx="5" fill="{media}"/>')
    parts.append(f'<rect x="47" y="73" width="1.2" height="20" rx="0.6" fill="{hub}" opacity="0.6"/>')
    return "\n".join(parts)


def font_faces(font_dir):
    """Embed every .woff/.ttf in font_dir as @font-face rules (for portable SVGs)."""
    rules = []
    for name in sorted(os.listdir(font_dir)):
        ext = name.rsplit(".", 1)[-1].lower()
        if ext not in ("woff", "woff2", "ttf", "otf"):
            continue
        low = name.lower()
        family = ("Permanent Marker" if "marker" in low else
                  "Caveat" if "caveat" in low else name.rsplit(".", 1)[0])
        weight = "bold" if "700" in low or "bold" in low else "normal"
        with open(os.path.join(font_dir, name), "rb") as f:
            data = base64.b64encode(f.read()).decode()
        fmt = {"ttf": "truetype", "otf": "opentype"}.get(ext, ext)
        rules.append(f"@font-face{{font-family:'{family}';font-weight:{weight};"
                     f"src:url(data:font/{ext};base64,{data}) format('{fmt}');}}")
    return f"<style>{''.join(rules)}</style>" if rules else ""


def build_svg(args):
    rng = random.Random(args.seed)
    cell = args.size
    gap = args.gap
    w = args.cols * cell + (args.cols + 1) * gap
    h = args.rows * cell + (args.rows + 1) * gap
    scale = cell / 100.0
    out = [f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" '
           f'viewBox="0 0 {w} {h}">']
    if args.embed_fonts:
        out.append(font_faces(args.embed_fonts))
    out.append(f'<rect width="{w}" height="{h}" fill="{args.bg}"/>')
    taken = set()
    for row in range(args.rows):
        for col in range(args.cols):
            if (col, row) in taken:
                continue
            x = gap + col * (cell + gap)
            y = gap + row * (cell + gap)
            block = {(col, row), (col + 1, row), (col, row + 1), (col + 1, row + 1)}
            if (col + 1 < args.cols and row + 1 < args.rows and not block & taken
                    and rng.random() < args.big):
                # a 5.25" disk takes over a 2x2 group of cells
                taken |= block
                big = 2 * cell + gap
                angle = rng.choice((0, 90, 180, 270))
                out.append(f'<g transform="translate({x},{y}) scale({big / 100.0}) '
                           f'rotate({angle} 50 50)">')
                out.append(floppy525(rng, weighted_choice(rng, BIG_BODIES), args.bg,
                                     args.labels))
                out.append("</g>")
                continue
            taken.add((col, row))
            single = rng.random() < args.single
            if single:
                body = rng.choice(SINGLE_BODIES)
            elif args.palette == "mono":
                body = args.colour
            else:
                body = weighted_choice(rng, PALETTES[args.palette])
            angle = rng.choice((0, 90, 180, 270))  # the 10 PRINT coin toss, x4
            out.append(f'<g transform="translate({x},{y}) scale({scale}) rotate({angle} 50 50)">')
            out.append(floppy(rng, body, args.labels, single))
            out.append("</g>")
    out.append("</svg>")
    return "\n".join(out)


def main():
    p = argparse.ArgumentParser(description="10 PRINT style floppy disk tiling")
    p.add_argument("--cols", type=int, default=12)
    p.add_argument("--rows", type=int, default=8)
    p.add_argument("--size", type=int, default=100, help="floppy size in px")
    p.add_argument("--gap", type=int, default=4, help="gap between disks in px")
    p.add_argument("--seed", type=int, default=None)
    p.add_argument("--palette", choices=["classic", "rainbow", "mono"], default="classic")
    p.add_argument("--colour", default="#1c1c1e", help="body colour for --palette mono")
    p.add_argument("--bg", default="#14161a", help="background colour")
    p.add_argument("--single", type=float, default=0.06,
                   help="chance (0-1) of a single-density disk in each cell")
    p.add_argument("--big", type=float, default=0.04,
                   help='chance (0-1) that a free 2x2 group becomes one 5.25" disk')
    p.add_argument("--labels", choices=["scribble", "text", "blank"], default="scribble",
                   help="label style: wobbly scribbles, handwritten disk names, or blank")
    p.add_argument("--no-scribbles", action="store_true", help="same as --labels blank")
    p.add_argument("--embed-fonts", metavar="DIR",
                   help="embed the .woff/.ttf fonts in DIR into the SVG")
    p.add_argument("-o", "--out", default="floppies.png",
                   help="output file; an .svg is written alongside the .png")
    args = p.parse_args()
    if args.no_scribbles:
        args.labels = "blank"
    if args.seed is None:
        args.seed = random.randrange(1_000_000)

    stem = os.path.splitext(args.out)[0] if args.out.lower().endswith((".png", ".svg")) else args.out
    svg = build_svg(args)
    with open(f"{stem}.svg", "w") as f:
        f.write(svg)
    print(f"seed {args.seed} -> {stem}.svg")
    try:
        import cairosvg
        cairosvg.svg2png(bytestring=svg.encode(), write_to=f"{stem}.png")
        print(f"            -> {stem}.png")
    except ImportError:
        print("(pip install cairosvg for a PNG)")


if __name__ == "__main__":
    main()
