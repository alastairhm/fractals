# fractals

**Contents**

- [Screenshots](#screenshots)
  - [mandelbrot5: interactive explorer](#mandelbrot5-interactive-explorer)
  - [mandelbrot4: truecolor half blocks](#mandelbrot4-truecolor-half-blocks)
  - [mandelbrot3: coloured ASCII](#mandelbrot3-coloured-ascii)
  - [mandelbrot2: ASCII gradient](#mandelbrot2-ascii-gradient)
  - [mandelbrot: plain ASCII](#mandelbrot-plain-ascii)
- [Requirements](#requirements)
- [Building](#building)
- [Usage](#usage)
  - [mandelbrot, mandelbrot2, mandelbrot3](#mandelbrot-mandelbrot2-mandelbrot3)
  - [mandelbrot4](#mandelbrot4)
  - [mandelbrot5](#mandelbrot5)
- [How it works](#how-it-works)
- [Python scripts](#python-scripts)
  - [Example images](#example-images)
  - [Mandelbrot zoom video](#mandelbrot-zoom-video)
  - [More Python fractals](#more-python-fractals)
- [Generative art](#generative-art)
  - [Mazes](#mazes)
  - [City maps](#city-maps)
  - [Glyphs](#glyphs)
  - [Space city](#space-city)
  - [Octopus stamps](#octopus-stamps)
  - [LEGO squid](#lego-squid)
  - [Floppy disks](#floppy-disks)
  - [Ripples](#ripples)
  - [Cracked tiles](#cracked-tiles)
- [BBC Micro BASIC](#bbc-micro-basic)
  - [MANDEL3: ECF shading on the Master 128](#mandel3-ecf-shading-on-the-master-128)
  - [MANDEL4: 6502 assembler](#mandel4-6502-assembler)
- [Commodore 64 BASIC](#commodore-64-basic)
- [Blog posts](#blog-posts)
- [Links](#links)
- [License](#license)

Fractal toys in three languages:

- [`pascal/`](pascal/): Mandelbrot set renderers for the terminal, written
  in Free Pascal (most of this README).
- [`python/`](python/): seeded Koch-curve, Pythagoras-tree and
  strange-attractor image generators that write retro-styled PNGs and
  animated GIFs (see [Python scripts](#python-scripts)), plus a Mandelbrot
  deep-zoom video renderer (see [Mandelbrot zoom video](#mandelbrot-zoom-video)),
  triangle flakes, 3D-printable tiles and a pixel-resolve animation (see
  [More Python fractals](#more-python-fractals)).
- [`mazes/`](mazes/), [`City Map Generator/`](City%20Map%20Generator/),
  [`glyphs/`](glyphs/), [`space_city/`](space_city/),
  [`octopus/`](octopus/), [`floppies/`](floppies/),
  [`ripples/`](ripples/) and [`cracks/`](cracks/): other seeded
  generative art in Python (see [Generative art](#generative-art)). The
  squid and floppy disks also have browser versions in `octopus/web/` and
  `floppies/web/`.
- [`bbc/`](bbc/): Mandelbrot sets in BBC BASIC for the BBC Micro, drawn in
  MODE 2 (see [BBC Micro BASIC](#bbc-micro-basic)).
- [`c64/`](c64/): Mandelbrot sets in Commodore BASIC V2 for the C64, drawn
  in multicolour bitmap mode (see [Commodore 64 BASIC](#commodore-64-basic)).

There are five Pascal programs. Each one builds on the one before it, going
from plain ASCII art to an interactive, multithreaded truecolor explorer.
Their sources, `Makefile` and tools live in `pascal/`, and every Pascal
command in this README is run from that directory (`cd pascal` first).

| Program        | Output                         | What it adds                                                    |
| -------------- | ------------------------------ | --------------------------------------------------------------- |
| `mandelbrot`   | Plain ASCII                    | The basic escape-time algorithm; characters cycle by iteration  |
| `mandelbrot2`  | ASCII gradient                 | Log-scaled character gradient, separate interior character      |
| `mandelbrot3`  | Coloured ASCII (24-bit ANSI)   | Smooth (fractional) escape count and a cosine colour gradient   |
| `mandelbrot4`  | Truecolor half blocks (`▀`)    | Two square pixels per cell, auto contrast, pan and zoom         |
| `mandelbrot5`  | Interactive truecolor explorer | Keyboard pan/zoom, fits the terminal, uses every CPU core       |

## Screenshots

### mandelbrot5: interactive explorer

`./mandelbrot5 120 36 3000 -0.1011 0.9563 300 | cat`: a single frame of
the branching filaments near the top bulb (piped output draws one frame
instead of starting the explorer)

![mandelbrot5 showing branching filaments near the top bulb](pascal/screenshots/mandelbrot5-filaments.png)

### mandelbrot4: truecolor half blocks

`./mandelbrot4 120 36 1000`

![mandelbrot4 showing the whole set](pascal/screenshots/mandelbrot4.png)

`./mandelbrot4 120 36 2000 -0.7436 0.1318 200`: zoomed into Seahorse Valley

![mandelbrot4 zoomed into Seahorse Valley](pascal/screenshots/mandelbrot4-seahorse.png)

### mandelbrot3: coloured ASCII

`./mandelbrot3 100 36 500`

![mandelbrot3 coloured ASCII output](pascal/screenshots/mandelbrot3.png)

### mandelbrot2: ASCII gradient

`./mandelbrot2 100 36`

![mandelbrot2 ASCII gradient output](pascal/screenshots/mandelbrot2.png)

### mandelbrot: plain ASCII

`./mandelbrot 100 36`

![mandelbrot plain ASCII output](pascal/screenshots/mandelbrot.png)

The screenshots are each program's real output, drawn to PNG with the
JetBrains Mono font on a dark background by
[`tools/ansi2png.py`](pascal/tools/ansi2png.py). To regenerate them all (needs
Python with Pillow, `sudo pacman -S python-pillow`):

```sh
make screenshots                                      # default font
tools/screenshots.sh --font /path/to/SomeMono.ttf     # another monospace font
```

To render any command's colour output yourself, either name the command
after `--` or pipe its output in:

```sh
tools/ansi2png.py out.png -- ./mandelbrot4 160 50 3000 -0.1011 0.9563 300
./mandelbrot4 160 50 3000 -0.1011 0.9563 300 | tools/ansi2png.py out.png
```

In `mandelbrot5`, pressing `s` does this for the view on screen.

## Requirements

- [Free Pascal](https://www.freepascal.org/) 3.x. On Arch Linux:
  `sudo pacman -S fpc`
- For `mandelbrot3`, `mandelbrot4` and `mandelbrot5`, a terminal with
  24-bit colour (kitty, alacritty, foot, wezterm, ...). `mandelbrot4` and
  `mandelbrot5` also need a font with the `▀` (U+2580) character, which
  almost every monospace font has.
- `mandelbrot5` is Linux only (it uses termios and `sysconf`).

## Building

```sh
cd pascal
make                # build every program
make mandelbrot4    # build one
make check          # quick tests (below)
make screenshots    # regenerate the README screenshots
make clean          # remove binaries and build output
```

Without `make`, build a program directly with `fpc -O2 mandelbrot4.pas`.

`mandelbrot5` links against libc for threading, so `fpc` prints two
harmless warnings about `crtbeginS.o` and `crtendS.o` not being found. The
program still links and runs.

`make check` runs every program with `--help` and at 1×1. It also checks
that piped `mandelbrot5` output matches `mandelbrot4` byte for byte across
a set of views, including odd arguments.

## Usage

Every program supports `-h` / `--help`.

### mandelbrot, mandelbrot2, mandelbrot3

```sh
./mandelbrot3 [width] [height] [max_iterations]
```

| Argument         | Meaning          | Default |
| ---------------- | ---------------- | ------- |
| `width`          | output columns   | 100     |
| `height`         | output rows      | 40      |
| `max_iterations` | iteration limit  | 200     |

### mandelbrot4

```sh
./mandelbrot4 [width] [rows] [max_iter] [centre_x] [centre_y] [zoom]
```

| Argument   | Meaning                                   | Default |
| ---------- | ----------------------------------------- | ------- |
| `width`    | terminal columns                          | 120     |
| `rows`     | terminal rows (pixel height is 2 × rows)  | 40      |
| `max_iter` | iteration limit                           | 500     |
| `centre_x` | real part of the view centre              | -0.75   |
| `centre_y` | imaginary part of the view centre         | 0       |
| `zoom`     | magnification; 1 shows the whole set      | 1       |

Some views to try:

```sh
./mandelbrot4 $(tput cols) $(($(tput lines)-1)) 1000    # fill the terminal
./mandelbrot4 160 50 2000 -0.7436 0.1318 200            # Seahorse Valley
./mandelbrot4 160 50 3000 -0.1011 0.9563 300            # spiral near the top bulb
```

Deep zooms need a higher `max_iter` to bring out detail near the edge of
the set.

### mandelbrot5

```sh
./mandelbrot5 [width] [rows] [max_iter] [centre_x] [centre_y] [zoom]
```

The arguments are the same as `mandelbrot4`'s, except that `width` and
`rows` default to 0, which means "fit the terminal" (one row is kept for a
status line). The view then follows the terminal when it is resized.

| Key                 | Action                                           |
| ------------------- | ------------------------------------------------ |
| arrows, `h j k l`   | pan by a tenth of the view                       |
| `+` / `=`           | zoom in (×1.5)                                   |
| `-` / `_`           | zoom out                                         |
| `]` / `[`           | more / fewer iterations (×1.5)                   |
| `s`                 | save the view as `mandelbrot-DATE-TIME.png`      |
| `r`                 | reset to the whole set                           |
| `q`, Esc, Ctrl-C    | quit                                             |

The status line shows the centre, zoom, iteration limit, how long the last
frame took and the thread count. It warns when the zoom is so deep that
double precision can no longer tell neighbouring pixels apart. On quit,
the program prints a command line that reopens the same view.

```sh
./mandelbrot5                                  # explore from the whole set
./mandelbrot5 0 0 2000 -0.7436 0.1318 200      # start in Seahorse Valley
./mandelbrot5 160 50 3000 -0.1011 0.9563 300 > view.ans     # save one frame
```

When its output isn't a terminal, `mandelbrot5` draws one frame (120×40
unless given) and exits, producing exactly the same output as
`mandelbrot4` with the same arguments.

Rendering uses one thread per online CPU. Set `MANDELBROT_THREADS` to
change that, for example `MANDELBROT_THREADS=1` to compare speeds.

Pressing `s` pipes the frame on screen (without the status line) through
`tools/ansi2png.py`. The PNG is written to the current directory, and the
status line shows its name or the error. This needs `python3` with Pillow.
The script is looked for in `tools/` next to the `mandelbrot5` binary; set
`MANDELBROT_ANSI2PNG` to its path if you run a copy of the binary from
somewhere else.

## How it works

Each pixel is a point *c* in the complex plane. The program repeats
*z ← z² + c*, starting from *z = 0*. If |*z*| stays bounded for
`max_iter` steps, *c* is treated as inside the set. Otherwise the number
of steps it took to escape decides the pixel's character or colour.

- **mandelbrot2** spreads `ln(iterations)` across the palette, so the
  gradient is smooth rather than wrapping round.
- **mandelbrot3** and **mandelbrot4** use a large escape radius and the
  fractional count `n + 1 − log₂(log|z|)`, which removes visible colour
  bands.
- **mandelbrot4** works out every pixel first, then stretches the gradient
  between the lowest and highest values on screen, so zoomed-in views keep
  full contrast.
- **mandelbrot5** shares rows out between a pool of worker threads, both
  for working out pixels and for building the output. It also spots points
  in the main cardioid and the period-2 bulb with a direct formula. Those
  points never escape, so this skips the most expensive pixels in the
  picture. A 400×120 frame of the whole set at 20000 iterations drops from
  about 2.4 s with `mandelbrot4` to about 0.35 s on a 2-core/4-thread
  laptop.

## Python scripts

The first three standalone scripts in `python/` draw fractals as images. All of them
need Python 3 with Pillow (`sudo pacman -S python-pillow`), and
`attractor.py` also needs NumPy (`sudo pacman -S python-numpy`). They write
their output to the current directory. The commands below are run from the
repo root.

| Script               | Draws                                                               |
| -------------------- | ------------------------------------------------------------------- |
| `koch_riff.py`       | Koch-style curves on a 3–8 sided polygon: classic, Cesàro or square bumps, flipped in or out at random |
| `pythagoras_tree.py` | Pythagoras trees of squares and right triangles, with varied branch angle, wobble and lean |
| `attractor.py`       | Clifford and de Jong strange attractors as glowing density plots    |

Each image comes from a **seed**. The seed picks the shape (or the
attractor's parameters), depth and colour palette (amber CRT, green
phosphor, ice, and so on), so the same seed always gives the same picture. A seed can be a number or any text, and a
random one is used if you don't give any. The script prints each seed's
settings as it goes.

```sh
python3 python/koch_riff.py [--gif] [--sheet] [--size WxH|N] [seed ...]
python3 python/pythagoras_tree.py [--gif] [--sheet] [--size WxH|N] [seed ...]
python3 python/attractor.py [--gif] [--sheet] [--size WxH|N] [seed ...]
```

| Option         | Effect                                                                         |
| -------------- | ------------------------------------------------------------------------------ |
| *(none)*       | One PNG per seed: `koch_SEED.png` / `tree_SEED.png` / `attractor_SEED.png`     |
| `--gif`        | Animate the fractal growing one depth at a time (for attractors, the points piling up), as a looping GIF |
| `--sheet`      | A contact sheet with 3 columns of every seed (9 random ones if none given), saved as `sheet_SEEDS.png` / `sheet_tree_SEEDS.png` / `sheet_attractor_SEEDS.png` |
| `--size WxH`   | Output size in pixels, or `N` for N×N (default 1080×1080). For `--sheet` this is the whole sheet |

`--gif` and `--sheet` can be combined, giving an animated sheet where every
tile grows in step. `attractor.py --sheet` always writes both the still
`.png` and the animated `.gif`. Single images are drawn at a third of the
size and scaled up with nearest-neighbour, which gives the chunky, low-res
look.
Sheet tiles are drawn at full resolution.

`attractor.py` iterates one of these maps from 20,000 random starting
points, 300 steps each, and counts how many points land in each pixel:

- Clifford: *x′ = sin(a·y) + c·cos(a·x)*, *y′ = sin(b·x) + d·cos(b·y)*
- de Jong: *x′ = sin(a·y) − cos(b·x)*, *y′ = sin(c·x) − cos(d·y)*

The counts are log-scaled and coloured from black through the palette's mid
colour to its hot colour. Parameters that collapse to a few dots are
rejected and re-rolled. Each image takes a second or two.

Examples:

```sh
python3 python/koch_riff.py 42                   # koch_42.png
python3 python/koch_riff.py --gif hello          # a text seed, animated
python3 python/pythagoras_tree.py --sheet        # 9 random trees on one sheet
python3 python/pythagoras_tree.py --sheet --gif --size 1920x1080 1 2 3 4 5 6
python3 python/attractor.py --gif 42             # attractor_42.gif
```

### Example images

These are made by
[`python/screenshots.sh`](python/screenshots.sh), which renders them into
`python/screenshots/`, along with the example images for the other Python
scripts further down. Run it again to regenerate them all (it takes about
a minute; everything from the zoom stills onwards needs the virtual
environment described there, plus `ffmpeg`).

#### koch_riff.py

`koch_riff.py --size 720 17`: a pentagon with square bumps

![Koch riff seed 17, a green pentagon with square bumps](python/screenshots/koch.png)

`koch_riff.py --sheet 1 2 3 4 5 6 7 8 9`

![Contact sheet of Koch riffs for seeds 1 to 9](python/screenshots/koch-sheet.png)

#### pythagoras_tree.py

`pythagoras_tree.py --size 720 6`

![Pink Pythagoras tree for seed 6](python/screenshots/tree.png)

`pythagoras_tree.py --gif --size 540 9`: growing one level at a time

![Animated blue Pythagoras tree for seed 9 growing level by level](python/screenshots/tree-grow.gif)

#### attractor.py

`attractor.py --size 720 14`

![Amber de Jong attractor for seed 14](python/screenshots/attractor.png)

`attractor.py --sheet --size 720 11 13 14 15 17 18 2 5 6`

![Contact sheet of nine Clifford and de Jong attractors](python/screenshots/attractor-sheet.png)

`attractor.py --gif --size 540 11`: points piling up

![Animated magenta de Jong attractor for seed 11 filling in](python/screenshots/attractor-grow.gif)

### Mandelbrot zoom video

`zoom_video.py` renders an MP4 that dives from the whole Mandelbrot set to
the spot used by the Andromeda Research demo (−1.74747070750 +
0.00087953063i, magnification 11.1 million). It uses the edge-band look of
`andromeda_zoom.py`: only the boundaries between iteration bands are drawn,
coloured by iteration count, on black. Each frame is rendered at 640×480 and
scaled up 2× with nearest-neighbour, giving a 1280×960, 30 fps video.

It needs NumPy, Numba, Pillow and `ffmpeg` (`sudo pacman -S ffmpeg`). The
Python packages are listed in `python/requirements.txt`, so a virtual
environment is the easiest way to get them:

```sh
cd python
python3 -m venv .venv
.venv/bin/pip install -r requirements.txt
source .venv/bin/activate
```

Then, from `python/`:

```sh
python zoom_video.py                                   # mandel_zoom.mp4, 20 s
python zoom_video.py --turns 1 -o mandel_zoom_spin.mp4  # one clockwise turn
python zoom_video.py --turns 1 --roundtrip -o mandel_roundtrip.mp4  # in and back out, loops
python zoom_video.py --preview 0 0.5 0.8 1             # PNG stills at those points
```

| Option        | Effect                                                                    |
| ------------- | ------------------------------------------------------------------------- |
| `--turns N`   | Rotate the view clockwise N times over the video (default 0)              |
| `--roundtrip` | Zoom in, then back out (twice as long). The rotation keeps going the same way, so the video loops |
| `--preview U ...` | Instead of a video, save `preview_U.png` stills at points U along the zoom (0 = start, 1 = end) |
| `-o FILE`     | Output file (default `mandel_zoom.mp4`)                                   |

The zoom speed is exponential with a smooth start and stop, and the centre
glides onto the target during the first 30% of the dive. The iteration limit
rises from 300 to 1356 as the view narrows. The palette blends from log-scaled
(wide views) to linear (deep views), and each frame's colour range is smoothed
over neighbouring frames so the colours don't flicker.

Rendering takes two passes. The first renders every frame with Numba across
all cores, keeps the iteration counts in a temporary `.iters.tmp` file next to
the output (about 370 MB for the default video, deleted afterwards), and
works out each frame's colour range in worker threads. The second colours the
frames in parallel and pipes them to `ffmpeg`. On a 2-core / 4-thread laptop
the default video takes about 30 seconds and the round trip about a minute.
`ZOOM_WORKERS=N` sets the number of worker threads (default: CPU count).

Stills from along the default zoom, made by
`zoom_video.py --preview 0 0.35 0.8 1` in
[`python/screenshots.sh`](python/screenshots.sh):

<table>
<tr>
<td><img src="python/screenshots/zoom-0.00.png" alt="Zoom start: the whole Mandelbrot set outlined in green, cyan and violet bands"></td>
<td><img src="python/screenshots/zoom-0.35.png" alt="Zoom at 0.35: the main cardioid and the antenna toward the target, in yellow and green bands"></td>
</tr>
<tr><td align="center">0: the whole set</td><td align="center">0.35: heading down the antenna (42×)</td></tr>
<tr>
<td><img src="python/screenshots/zoom-0.80.png" alt="Zoom at 0.8: a spiral mini-structure with red and orange filaments"></td>
<td><img src="python/screenshots/zoom-1.00.png" alt="Zoom end: a ring of spirals in red, orange, green and pink at 11.1 million times magnification"></td>
</tr>
<tr><td align="center">0.8: 4.3 million×</td><td align="center">1: the target, 11.1 million×</td></tr>
</table>

`andromeda_zoom.py` renders a single still in the same style:

```sh
python andromeda_zoom.py                               # andromeda_zoom.png at the target
python andromeda_zoom.py --cx -0.65 --cy 0 --mag 0.9 --iter 300 --log -o whole.png
```

### More Python fractals

These use the same [virtual environment](#mandelbrot-zoom-video). The
commands are run from `python/` with it activated.

#### triangle_flake.py

Seeded flakes where each triangle sprouts a smaller one from the midpoint of
each side. Like the scripts above it takes seeds (numbers or text), `--gif`
and `--sheet`, but not `--size`. `--sheet` writes `sheet_flake.png` and
`sheet_flake.gif`.

`triangle_flake.py 3`

<img src="python/screenshots/flake.png" width="480" alt="Amber triangle flake for seed 3">

`triangle_flake.py --gif 8`

<img src="python/screenshots/flake-grow.gif" width="480" alt="Animated triangle flake for seed 8 growing level by level">

#### mandelbrot_numba.py

`mandelbrot_numba.py` renders the whole set at 1920×1080 to
`mandelbrot.png`, using Numba across all cores. It takes no arguments;
the view is set by constants at the top of the file.

![Mandelbrot set on a red background](python/screenshots/mandelbrot-numba.png)

#### fractal_tile.py

Turns a Mandelbrot view (by default the Andromeda target) into a
3D-printable tile, as a closed binary STL. `--preview` also saves the height
map as a PNG, as shown here (brighter is taller).

```sh
python fractal_tile.py --preview                         # fractal_relief.stl
python fractal_tile.py --cx -0.65 --cy 0 --mag 0.75 --mode lines -o full_set.stl
```

| Option                    | Effect                                                     |
| ------------------------- | ---------------------------------------------------------- |
| `--mode MODE`             | `relief` (default): terraced height map; `lines`: raised line art; `litho`: lithophane to backlight |
| `--cx`, `--cy`, `--mag`   | Centre and magnification of the view                       |
| `--iter N`                | Iteration limit (default 3000)                             |
| `--size MM`               | Tile width in mm (default 100)                             |
| `--res N`                 | Grid points per side (default 400)                         |
| `--base MM`, `--relief MM` | Base thickness and relief height (defaults depend on mode) |
| `--preview`               | Also save a `_heights.png` height map                      |
| `-o FILE`                 | Output file (default `fractal_MODE.stl`)                   |

<table>
<tr>
<td><img src="python/screenshots/tile-relief.png" alt="Height map of the relief tile: a ring of spirals"></td>
<td><img src="python/screenshots/tile-lines.png" alt="Height map of the lines tile: white line art on black"></td>
<td><img src="python/screenshots/tile-litho.png" alt="Height map of the lithophane tile: black lines on white"></td>
</tr>
<tr><td align="center">relief</td><td align="center">lines</td><td align="center">litho</td></tr>
</table>

#### pixel_resolve.py

An MP4 that starts as one giant pixel and splits into 4, 16, 64 … up to
1024×1024, in a 16-colour palette. It needs `ffmpeg`.

```sh
python pixel_resolve.py                                        # pixel_resolve.mp4
python pixel_resolve.py --cx -0.7436 --cy 0.1318 --mag 60 -o seahorse.mp4
python pixel_resolve.py --order spiral -o pixel_resolve_spiral.mp4
```

| Option                  | Effect                                                       |
| ----------------------- | ------------------------------------------------------------ |
| `--mode MODE`           | `grid` (default): every block splits; `quadtree`: only blocks that still hide detail |
| `--order ORDER`         | `raster` (default), `random`, `spiral` (inwards) or `spiral-out` |
| `--shape SHAPE`         | `square` (default) or `circle`                               |
| `--cx`, `--cy`, `--mag` | Centre and magnification of the view                         |
| `--iter N`              | Iteration limit (default 512)                                |
| `--fps`, `--draw`, `--hold`, `--final` | Frame rate, most frames to draw a level, frames to hold each level, frames to hold the last |
| `--seed N`              | Seed for `--order random` (default 1)                        |
| `--no-grid`, `--no-hud` | Leave out the quadtree outlines / the label                  |
| `-o FILE`               | Output file (default `pixel_resolve.mp4`)                    |

<table>
<tr>
<td><img src="python/screenshots/pixel-resolve.gif" alt="Animation of the Mandelbrot set resolving from one pixel to full resolution"></td>
<td><img src="python/screenshots/pixel-resolve-quadtree.gif" alt="The same animation with only detailed blocks splitting"></td>
</tr>
<tr><td align="center">grid</td><td align="center">quadtree</td></tr>
</table>

## Generative art

Not fractals, but in the same spirit: seeded Python generators, where the
same seed gives the same picture. The packages they need are in
`python/requirements.txt` (see [Mandelbrot zoom video](#mandelbrot-zoom-video)
for setting up the virtual environment). The commands are run from the repo
root with it activated. The images are made by
[`python/screenshots.sh`](python/screenshots.sh).

### Mazes

[`mazes/maze.py`](mazes/maze.py) draws maze posters with exactly one route
between any two cells, [`mazes/cat_maze.py`](mazes/cat_maze.py) hides
black cats in a thick-lined meander pattern, and
[`mazes/maze_walk.py`](mazes/maze_walk.py) turns random walks into
pixel-grid maze pictures, or into a tangle of separate paths drawn as snakes.

```sh
python mazes/maze.py --algo wilson --size 40 60 --seed 3
python mazes/maze.py --algo all                       # one poster per algorithm
python mazes/cat_maze.py -o cats.png --seed 11
python mazes/cat_maze.py --fg "#f2f0ea" --bg "#161616"  # inverted, cats.svg
```

`maze.py` options:

| Option          | Effect                                                              |
| --------------- | ------------------------------------------------------------------- |
| `--algo ALGO`   | `backtracker` (default), `aldous`, `wilson` or `all`                |
| `--style STYLE` | `flood` (default): coloured by distance from the entrance; `lines`: walls only |
| `--palette P`   | `classic` (default), `night`, `mint` or `blush`                     |
| `--size W H`    | Size in cells (default 30 45)                                       |
| `--no-solution` | Leave out the solution path                                         |
| `--title TEXT`  | Title (default: the algorithm's name)                               |
| `--seed N`, `--out FILE`, `--dpi N` | Seed, output file (default `maze.png`), resolution (default 200) |

`cat_maze.py` options:

| Option           | Effect                                                    |
| ---------------- | --------------------------------------------------------- |
| `-W N`, `-H N`   | Grid columns and rows (default 20 × 36)                   |
| `--cats N`       | Number of cats (default: by area)                         |
| `--scale N`      | Pixels per grid cell (default 40)                         |
| `--thickness F`  | Line thickness as a fraction of a cell (default 0.62)     |
| `--fg`, `--bg`   | Colours                                                   |
| `--count N`      | How many images to make                                   |
| `--seed N`, `-o FILE` | Seed, and output `.svg` or `.png` (default `cats.svg`) |

<table>
<tr>
<td><img src="mazes/screenshots/maze-backtracker.png" alt="Backtracker maze poster"></td>
<td><img src="mazes/screenshots/maze-aldous.png" alt="Aldous-Broder maze poster"></td>
<td><img src="mazes/screenshots/maze-wilson.png" alt="Wilson maze poster"></td>
</tr>
<tr><td align="center">--algo backtracker --seed 3</td><td align="center">--algo aldous --seed 3</td><td align="center">--algo wilson --seed 3</td></tr>
</table>

<table>
<tr>
<td><img src="mazes/screenshots/maze-lines.png" width="400" alt="Night-palette maze drawn as lines with its solution in yellow"></td>
<td><img src="mazes/screenshots/cat-maze.png" width="334" alt="Black cats hidden in a meander pattern"></td>
</tr>
<tr><td align="center">maze.py --style lines --palette night --seed 3</td><td align="center">cat_maze.py --seed 11</td></tr>
</table>

#### maze_walk.py

`maze_walk.py` carves a maze on a grid with a random walk and draws it as
square passages, coloured by how far each cell is from the start or by the
order the walk carved it. Its `walkers` mode is different: it starts many
short self-avoiding walks that never touch, and `--snake` draws each one as a
striped snake with a tapered tail, eyes and a forked tongue. Without a seed it
picks one and prints it, so a picture you like can be made again.

```sh
python mazes/maze_walk.py                                   # 60 × 40 mono maze, maze.png
python mazes/maze_walk.py -W 120 -H 80 -c 6 --algo wilson --colour distance
python mazes/maze_walk.py --seed 8 --start centre --colour gradient --wall 5 -o walk.png
python mazes/maze_walk.py --algo walkers --snake --colour gradient -c 16 --wall 4 -o snakes.png
python mazes/maze_walk.py --algo walkers --gap 0 --straight 0.8 --fill 0.3   # sparse, straighter paths
```

| Option             | Effect                                                              |
| ------------------ | ------------------------------------------------------------------- |
| `--algo ALGO`      | `backtrack` (default): long winding corridors; `aldous`: Aldous–Broder, uniform but slow on big grids; `wilson`: uniform and fast; `walkers`: separate paths |
| `--colour MODE`    | `mono` (default), `gradient` (carve order, or along each walker) or `distance` (from the start; one colour per walker) |
| `-W N`, `-H N`     | Grid size in cells (default 60 × 40)                                |
| `-c PX`, `--wall PX` | Passage width (default 10) and wall thickness (default: same as the passage) |
| `--start WHERE`    | `corner` (default), `centre` or `random`                            |
| `--hue-span F`     | How far round the colour wheel to go (default 0.8)                  |
| `--bg`, `--fg`     | Wall and mono passage colours, as `#rrggbb`                         |
| `--seed N`, `-o FILE` | Seed, output file (default `maze.png`)                           |

Options for `--algo walkers`:

| Option              | Effect                                                             |
| ------------------- | ------------------------------------------------------------------ |
| `--count N`         | Most paths to draw (default: as many as fit)                       |
| `--min-len N`, `--max-len N` | Drop paths shorter than N (default 8); stop a path at N (default 200) |
| `--gap N`           | Spacing between paths: 0 touching, 1 one empty cell (default), 2 also diagonals |
| `--straight F`      | 0–1 chance a path keeps going straight (default 0.5)               |
| `--fill F`          | 0–1 fraction of cells tried as start points; lower is sparser (default 1.0) |
| `--snake`           | Draw paths as snakes                                               |
| `--smooth N`        | Rounds of curve smoothing for snakes, 0 for square corners (default 2) |
| `--no-stripes`      | Plain snake bodies                                                 |
| `--head F`          | Head size relative to the body (default 1.3)                       |

<table>
<tr>
<td><img src="mazes/screenshots/maze-walk-distance.png" alt="Rainbow maze coloured by distance from the top-left corner"></td>
<td><img src="mazes/screenshots/maze-walk-gradient.png" alt="Maze carved from the centre, coloured by carve order"></td>
</tr>
<tr><td align="center">--seed 3 --colour distance</td><td align="center">--seed 8 --start centre --colour gradient -W 48 -H 32 --wall 5</td></tr>
</table>

`maze_walk.py --seed 5 --algo walkers --snake --colour gradient -W 40 -H 28 -c 16 --wall 4`

![Dozens of striped rainbow snakes winding between each other on black](mazes/screenshots/maze-walk-snakes.png)

### City maps

[`citymap.py`](City%20Map%20Generator/citymap.py) draws minimalist posters
of imaginary cities, with a random name unless you give one.

```sh
python "City Map Generator/citymap.py" --seed 42 --name Dishforth --out dishforth.png
python "City Map Generator/citymap.py" --palette night --count 4
```

| Option        | Effect                                                             |
| ------------- | ------------------------------------------------------------------ |
| `--name NAME` | City name (default random)                                         |
| `--palette P` | `classic` (default), `night`, `mint` or `blush`                    |
| `--align F`   | 0–1 (default 0.9): how strictly districts follow the street grid; lower is more of a patchwork |
| `--count N`   | How many posters to make                                           |
| `--seed N`, `--out FILE`, `--dpi N` | Seed, output file (default `city.png`), resolution (default 200) |

<table>
<tr>
<td><img src="City%20Map%20Generator/screenshots/city.png" alt="Map poster of Dishforth in the classic palette"></td>
<td><img src="City%20Map%20Generator/screenshots/city-night.png" alt="Map poster of Ravenhythe in the night palette"></td>
</tr>
<tr><td align="center">--seed 42 --name Dishforth</td><td align="center">--seed 7 --name Ravenhythe --palette night</td></tr>
</table>

### Glyphs

[`glyphs/glyphs.py`](glyphs/glyphs.py) draws sheets of hand-drawn "alien
script" as SVG, and as PNG too with `--png`. `glyphs_v1.py` and
`glyphs_v2.py` are earlier versions.

```sh
python glyphs/glyphs.py --seed 42 --lines --png glyphs.png
python glyphs/glyphs.py --rows 1 --cols 1 --size 400 --color "#1e8c2b"
```

| Option               | Effect                                                  |
| -------------------- | ------------------------------------------------------- |
| `--rows N`, `--cols N` | Sheet size (default 3 × 4)                            |
| `--size PX`          | Glyph width (default 240)                               |
| `--color HEX`        | Shades of one colour (default: a random hue per glyph)  |
| `--outline`          | Thick outlines only                                     |
| `--lines`            | Ruled-paper lines behind the glyphs                     |
| `--l-chance F`       | Chance a column becomes an L (default 0.35)             |
| `--ellipse-chance F` | Chance a circle becomes a tilted ellipse (default 0.5)  |
| `--seed N`, `--out FILE`, `--png FILE` | Seed, SVG output (default `glyphs.svg`), optional PNG output |

`glyphs.py --seed 42 --lines`

![Sheet of twelve coloured glyphs on ruled paper](glyphs/screenshots/glyphs.png)

`glyphs.py --seed 7 --outline`

![Sheet of twelve outlined glyphs](glyphs/screenshots/glyphs-outline.png)

### Space city

[`space_city/space_city.py`](space_city/space_city.py) draws a pen-and-ink
city of radial hubs, 1400×2300. The seed defaults to the current UTC time,
and the output to `space_city_SEED.png`. `space_city_old.py` is an earlier
version. It needs `pycairo`, which may be compiled on install, so have a C
compiler and the `cairo` library (`sudo pacman -S cairo`) ready.

```sh
python space_city/space_city.py [seed] [out.png]
```

`space_city.py 42`

<img src="space_city/screenshots/space-city.png" width="600" alt="Black and white space city with radial hubs for seed 42">

### Octopus stamps

[`octopus/octopus.py`](octopus/octopus.py) makes blocky octopuses and squid
that look like rubber-stamp prints. Everything sits on a square grid: the
head is a block of tiles with rounded top corners, the eyes are split rings,
and each of the eight tentacles is a random walk of tiles that bends with
quarter-circle elbows and usually ends in a hook. Tentacles can cross, with
an over/under weave, and three or four are pushed to the back in grey. Squid
get a pointed mantle, fins and two long clubbed tentacles. A final noise pass
roughens the edges and speckles the ink. Without a seed it picks one and
prints it.

```sh
python octopus/octopus.py                         # one random creature, octopus.png
python octopus/octopus.py --kind squid --seed 7
python octopus/octopus.py --sheet 3x3 --cell 30 -o sheet.png
python octopus/octopus.py --symmetric --no-texture --fade 0
```

| Option           | Effect                                                          |
| ---------------- | --------------------------------------------------------------- |
| `--kind KIND`    | `octopus`, `squid` or `random` (default; two-thirds octopus)    |
| `--sheet CxR`    | Contact sheet of C × R creatures, seeds counting up from `--seed` |
| `--cell PX`      | Tile size (default 60; each creature is 14 tiles square)        |
| `--symmetric`    | Mirror the tentacles left to right                              |
| `--no-texture`   | Clean flat shapes, no stamp texture                             |
| `--fade F`       | How pale the back tentacles are: 0 no depth, up to 0.9 very faint (default 0.55) |
| `--seed N`, `-o FILE` | Seed, output file (default `octopus.png`)                  |

<table>
<tr>
<td><img src="octopus/screenshots/octopus.png" width="320" alt="Stamped black octopus with grey back tentacles"></td>
<td><img src="octopus/screenshots/squid.png" width="320" alt="Symmetric stamped squid with fins and clubbed tentacles"></td>
</tr>
<tr><td align="center">--seed 7</td><td align="center">--seed 12 --kind squid --symmetric</td></tr>
</table>

`octopus.py --seed 1 --sheet 3x3 --cell 30`

<img src="octopus/screenshots/octopus-sheet.png" width="600" alt="Contact sheet of nine stamped octopuses and squid">

### LEGO squid

[`octopus/lego_squid.py`](octopus/lego_squid.py) grows a creature with the
same generator as `octopus.py` (it imports `Creature` from it, so keep the two
files together) and builds it as a top-down mosaic of standard LEGO plates on
a blue baseplate, 32×32 or 48×48 studs where it fits. Each grid tile becomes
2×2 studs. Tentacle bends and the octopus's head corners use Plate Round
Corner 2×2 quarter circles, tentacle tips end in a Round 2×2, and squid clubs
and eye rings are Round 4×4 plates, with a white Round 2×2 and black Round 1×1
for each eye. Back tentacles are a darker shade, and a few accent studs are
dotted on the head. Everything else is filled with rectangular plates from
1×1 to 2×8 by a greedy packer. It prints a parts list with BrickLink part
numbers, and can save it as CSV.

```sh
python octopus/lego_squid.py                              # random squid, lego_squid.png
python octopus/lego_squid.py --seed 12 --colour orange
python octopus/lego_squid.py --kind octopus --symmetric --parts parts.csv
```

| Option            | Effect                                                         |
| ----------------- | -------------------------------------------------------------- |
| `--kind KIND`     | `squid` (default) or `octopus`                                 |
| `--colour SCHEME` | `red`, `orange`, `pink`, `coral`, `lime`, `purple`, `yellow` or `random` (default): body, back-tentacle and accent colours |
| `--symmetric`     | Mirror the tentacles left to right                             |
| `--stud PX`       | Pixels per stud (default 28)                                   |
| `--no-baseplate`  | Leave out the baseplate                                        |
| `--parts FILE`    | Also save the parts list as CSV, including the baseplate      |
| `--seed N`, `-o FILE` | Seed, output file (default `lego_squid.png`)               |

Part of the printed list for `--seed 12 --colour orange` (79 pieces):

```text
saved lego_squid.png (seed 12, Orange, 48x48 baseplate)
79 pieces:
    2 x Plate Round 1 x 1              4073  Black
    1 x Plate 1 x 1                    3024  Dark Orange
    ...
```

<table>
<tr>
<td><img src="octopus/screenshots/lego-squid.png" width="400" alt="Orange LEGO squid with dark orange back tentacles on a blue baseplate"></td>
<td><img src="octopus/screenshots/lego-octopus.png" width="400" alt="Symmetric lavender LEGO octopus on a blue baseplate"></td>
</tr>
<tr><td align="center">--seed 12 --colour orange</td><td align="center">--kind octopus --symmetric --seed 7 --colour purple</td></tr>
</table>

#### Squid generator in the browser

[`octopus/web/`](octopus/web/) is a JavaScript port of `octopus.py` and
`lego_squid.py` that runs in the browser, with no server and no libraries.
Open [`index.html`](octopus/web/index.html) (straight from disk works) and
pick block print or LEGO, squid, octopus or either, a seed and symmetric
tentacles. Block print has ink colours, the back-tentacle fade and the stamp
texture; LEGO has the colour schemes, the baseplate and the full parts list
with BrickLink numbers. It downloads the picture as a PNG and the parts list
as a CSV. The seed and settings go in the address, so **Copy link** shares a
creature, and **N** rolls a new one. It uses its own random number generator,
so a seed doesn't give the same creature as the Python scripts.

| File | What it is |
| ---- | ---------- |
| `squid-generator.js`, `squid-generator.css` | The generator and its styles (scoped to `.sqg`, so they don't clash with a page's own CSS) |
| `index.html` | A standalone page around them |
| `hugo-shortcode.html` | The same markup as a Hugo shortcode, as used on the [blog](https://blog.0x32.co.uk/posts/squid-generator/) (`layouts/_shortcodes/squid-generator.html`, with the JS and CSS in `static/squid-generator/`) |

<img src="octopus/screenshots/web.png" width="600" alt="The squid generator web page showing a coral LEGO squid on a blue baseplate beside its controls">

### Floppy disks

[`floppies/floppies.py`](floppies/floppies.py) is a riff on the C64's
`10 PRINT CHR$(205.5+RND(1)); : GOTO 10`, tiled with 3.5" floppy disks instead
of slashes. Each cell picks one of four directions for its disk to face, and
the cut corner, metal shutter and label make the pattern. Each disk has a
shutter with its window, an insertion arrow, a write-protect tab (sometimes
left open) and the HD hole. Every so often there's an older putty-coloured
single density disk with no HD hole and a printed "1S" band, and now and
again a 2×2 group of cells is taken over by one 5.25" disk with its hub,
index hole, head slot and notches. It writes an SVG and, with `cairosvg`, a
PNG. Without a seed it picks one and prints it.

Labels are wobbly scribbles by default. `--labels text` hand-writes them
instead, in felt-tip or biro, with names like `WORKBENCH 1.3`,
`DO NOT ERASE!` and `MUM'S RECIPES`, often with a second line such as
`DISK 2 OF 5`, a date or `720K`. A few have the old name crossed out and a
few are left blank. This uses the free
[Permanent Marker](https://fonts.google.com/specimen/Permanent+Marker) and
[Caveat](https://fonts.google.com/specimen/Caveat) fonts if they're
installed, falling back to Comic Relief or any cursive font. `--embed-fonts
DIR` builds the `.woff`/`.ttf` files in `DIR` into the SVG so it looks the
same in any browser (the PNG always uses the installed fonts).

```sh
python floppies/floppies.py                                  # floppies.png and .svg
python floppies/floppies.py --labels text --seed 1984
python floppies/floppies.py --palette mono --colour "#1f3a68"
python floppies/floppies.py --cols 20 --rows 12 --big 0.1 -o big.png
```

| Option              | Effect                                                         |
| ------------------- | -------------------------------------------------------------- |
| `--cols N`, `--rows N` | Grid size in disks (default 12 × 8)                         |
| `--size PX`, `--gap PX` | Disk size and gap between disks (default 100 and 4)        |
| `--palette NAME`    | `classic` (default; mostly black and grey), `rainbow` or `mono` |
| `--colour HEX`      | Disk colour for `--palette mono` (default `#1c1c1e`)           |
| `--bg HEX`          | Background colour (default `#14161a`)                          |
| `--single P`        | Chance of a single density disk in each cell (default 0.06)    |
| `--big P`           | Chance that a free 2×2 group becomes a 5.25" disk (default 0.04) |
| `--labels STYLE`    | `scribble` (default), `text` or `blank`                        |
| `--embed-fonts DIR` | Embed the fonts in `DIR` into the SVG                          |
| `--seed N`, `-o FILE` | Seed, output file (default `floppies.png`; the `.svg` goes alongside) |

<table>
<tr>
<td><img src="floppies/screenshots/floppies.png" width="400" alt="Grid of mostly black floppy disks facing random directions, with a few beige single density disks and one 5.25 inch disk"></td>
<td><img src="floppies/screenshots/labels.png" width="400" alt="Floppy disks with handwritten labels"></td>
</tr>
<tr><td align="center">--seed 1984</td><td align="center">--seed 1984 --labels text</td></tr>
<tr>
<td><img src="floppies/screenshots/rainbow.png" width="400" alt="Floppy disks in rainbow colours"></td>
<td><img src="floppies/screenshots/blank-light.png" width="400" alt="Floppy disks with blank labels on a cream background"></td>
</tr>
<tr><td align="center">--seed 1984 --palette rainbow --gap 6</td><td align="center">--seed 1984 --labels blank --bg "#f2efe6"</td></tr>
</table>

#### Falling floppies

[`floppies/web/falling.html`](floppies/web/falling.html) is an animated
browser version: one HTML file with no libraries (just the two Google fonts
for handwritten labels). Disks fall slowly into random columns and stack up
from the bottom. When the screen is full it holds for ten seconds, then every
disk tumbles off the bottom and a new random box starts. The drawing is a
port of `floppies.py` to the canvas, with the same disks, palettes and
labels; each disk is drawn once, already rotated, into its own small canvas,
and the animation just moves those around. A column takes one falling disk at
a time, and a 5.25" disk only drops onto two neighbouring columns of the same
height. Disk size follows the screen, and the drop rate is set so a full
screen takes about 30 seconds. With reduced motion turned on, the box fills
straight away.

Move the mouse or tap to show a small bar for the `classic` or `rainbow`
palette, scribbled, handwritten (`Names`) or blank labels, and Restart. It's
running on the [blog](https://blog.0x32.co.uk/posts/falling-floppies/).

<img src="floppies/screenshots/falling.png" width="600" alt="A screen completely filled with fallen 3.5 inch and 5.25 inch floppy disks">

### Ripples

[`ripples/ripples.py`](ripples/ripples.py) is based on a pen drawing: a
black field of rounded paper-coloured tiles, broken up by clusters of
concentric ripple circles, slightly wobbly and off-centre as if drawn by
hand. The tiles shrink to dots as they crowd the ripples, and small dots fill
the gaps between them. In one patch, grown in from a random point on the
edge, the tiles swell until the gaps between them are hairlines and then
dissolve into bare paper, with fine ink lines bleeding out along the grid
(some ending in a little cross). It writes an SVG and, with `cairosvg`, a
PNG. Without a seed it picks one and prints it.

Three extras can be added, each with its own random numbers, so a seed
draws the same picture with or without them:

- `--foxing AMOUNT` ages the paper like an old map or book: a yellowed
  tone, darker edges, clusters of rusty spots gathered towards the edges,
  fine specks and now and then a faint tide-mark ring. 0.4 to 0.6 looks
  most natural.
- `--torn` puts the sheet on a dark desk with a shadow and tears its edges.
  Each side is torn differently, from nearly clean to ragged, sometimes with
  a deep bite into the drawing or a corner ripped off.
- `--monster` adds a sea monster built from random parts in a patch of plain
  tiles, the "water". Most are serpents: a tail fin, one to three humps and
  sometimes two or three heads, with any of spikes, stripes, spots, scales,
  horns, a frill, whiskers, fangs, a forked tongue and one to three eyes.
  The rest are krakens, with curling tentacles and suckers and sometimes a
  head peering out. It breaks the surface in flattened rings, is scaled down
  to fit the biggest clear patch, and is left out if there's no room. This
  needs `shapely`.

```sh
python ripples/ripples.py                                    # ripples_<seed>.png and .svg
python ripples/ripples.py --seed 7 -o ripples.png
python ripples/ripples.py --seed 8 --torn --monster --foxing 0.5
python ripples/ripples.py --count 6 --circles 1.5 --paper 0
```

| Option              | Effect                                                         |
| ------------------- | -------------------------------------------------------------- |
| `--cols N`, `--rows N` | Grid size in tiles (default 36 × 52)                        |
| `--cell PX`         | Tile cell size (default 20)                                    |
| `--circles X`       | How many ripples, as a multiplier (default 1)                  |
| `--paper X`         | Size of the bare-paper patch (default 1; 0 for none)           |
| `--wobble X`        | How hand-drawn the rings look (default 0.045)                  |
| `--foxing AMOUNT`   | Age the paper, 0 (off, default) to 1 (heavy)                   |
| `--torn`, `--desk HEX` | Torn edges, and the colour behind them (default `#2f2a26`) |
| `--monster`         | Add a sea monster if there's room                              |
| `--count N`         | Make N pictures with consecutive seeds                         |
| `--scale X`, `--no-png` | PNG scale (default 2), or write only the SVG               |
| `--seed N`, `-o FILE` | Seed, output file (default `ripples_<seed>.png`, with `_monster`, `_foxed` and `_torn` added for the extras; the `.svg` goes alongside) |

<table>
<tr>
<td><img src="ripples/screenshots/ripples.png" width="400" alt="Black field of cream rounded tiles with clusters of concentric ripple circles and a patch of bare paper"></td>
<td><img src="ripples/screenshots/foxed.png" width="400" alt="The same style on aged paper with brown foxing spots"></td>
</tr>
<tr><td align="center">--seed 7</td><td align="center">--seed 8 --foxing 0.6</td></tr>
<tr>
<td><img src="ripples/screenshots/serpent.png" width="400" alt="Torn, foxed sheet with a spiky sea serpent rising from the tiles"></td>
<td><img src="ripples/screenshots/kraken.png" width="400" alt="Torn, foxed sheet with kraken tentacles rising from the tiles"></td>
</tr>
<tr><td align="center">--seed 8 --torn --monster --foxing 0.5</td><td align="center">--seed 11 --torn --monster --foxing 0.5</td></tr>
</table>

### Cracked tiles

[`cracks/cracks.py`](cracks/cracks.py) cuts a square into pieces along rays
that fan out from a random hub to the edges, plus a couple of cuts right
across. Each ray starts a little behind its own point, so the rays cross
each other near the hub and leave a cluster of small pebble-shaped pieces
there. Every piece is shrunk and its corners rounded with
[Shapely](https://shapely.readthedocs.io/) buffers, so the background shows
through as cracks. Most tiles also get a disc next to the hub, joined to a
neighbouring piece to make one round-ended wedge, which gives the sunburst
look. `--grid N` tiles the picture 10 PRINT style with N × N random tiles,
each turned 0, 90, 180 or 270 degrees.

`--halftone` shades the pieces with a rotated screen of dots that swell
until they merge into solid colour: `edge` fades each piece in from its
edges, and `hub` makes pieces pale near the hub and solid further out. The
dots are clipped to the pieces, in the PNG and in the SVG (`--svg`).
`--sheet 4x4` makes a labelled contact sheet of consecutive seeds. Without a
seed it picks one and prints it.

```sh
python cracks/cracks.py                                     # cracks.png
python cracks/cracks.py --seed 5 --halftone hub --svg
python cracks/cracks.py --seed 42 --grid 4
python cracks/cracks.py --seed 101 --halftone hub --sheet 4x4 -o sheet.png
python cracks/cracks.py --fg "#1a1a1a" --bg "#efe4cf" --halftone edge
```

| Option              | Effect                                                         |
| ------------------- | -------------------------------------------------------------- |
| `--size PX`         | Image size (default 1080)                                      |
| `--grid N`          | N × N grid of rotated tiles (default 1)                        |
| `--lines N`         | Rays per tile (default random 9–14)                            |
| `--cuts N`          | Roughly horizontal cuts per tile (default 2)                   |
| `--spread X`        | How loosely the rays bunch round the hub, as a fraction of the tile (default 0.05) |
| `--gap PX`, `--radius PX` | Crack width and corner radius (default 1.6% and 2.2% of the tile) |
| `--blob X`          | Chance of the round-ended piece in each tile (default 0.8)     |
| `--fg HEX`, `--bg HEX` | Piece and crack colours (default black on orange)           |
| `--halftone MODE`   | `off` (default), `edge` or `hub`                               |
| `--fade X`          | How far the halftone fade reaches, as a fraction of the tile (default 0.08 for `edge`, 0.6 for `hub`) |
| `--dot PX`, `--angle DEG`, `--gamma X` | Dot spacing (default size/110), screen angle (default 45) and tone curve (default 1) |
| `--sheet CxR`       | Contact sheet of C × R consecutive seeds                       |
| `--seed N`, `-o FILE`, `--svg` | Seed, output PNG (default `cracks.png`), and an SVG alongside |

<table>
<tr>
<td><img src="cracks/screenshots/cracks.png" width="400" alt="Black rounded pieces separated by thin orange cracks fanning out from a hub, with small pebbles near the hub"></td>
<td><img src="cracks/screenshots/halftone-hub.png" width="400" alt="The same picture with the pieces shaded in halftone dots, pale near the hub and solid further out"></td>
</tr>
<tr><td align="center">--seed 5</td><td align="center">--seed 5 --halftone hub</td></tr>
<tr>
<td><img src="cracks/screenshots/halftone-edge.png" width="400" alt="The same picture with each piece fading in from its edges in halftone dots"></td>
<td><img src="cracks/screenshots/grid.png" width="400" alt="A 4 by 4 grid of small cracked tiles, each rotated at random"></td>
</tr>
<tr><td align="center">--seed 5 --halftone edge</td><td align="center">--seed 42 --grid 4</td></tr>
</table>

<img src="cracks/screenshots/sheet.png" width="800" alt="Contact sheet of 16 cracked tiles in hub halftone, seeds 101 to 116">

`--seed 101 --halftone hub --sheet 4x4`

## BBC Micro BASIC

Four Mandelbrot programs for the BBC Micro in BBC BASIC, drawn in MODE 2
(160×256 pixels, 8 colours):

| Program   | Listing                               | Draws the picture                                          |
| --------- | ------------------------------------- | ---------------------------------------------------------- |
| `MANDEL`  | [`MANDEL.bas`](bbc/MANDEL.bas)   | a row at a time, from the top and bottom edges inwards     |
| `MANDEL2` | [`MANDEL2.bas`](bbc/MANDEL2.bas) | one big block first, then halving the block size each pass |
| `MANDEL3` | [`MANDEL3.bas`](bbc/MANDEL3.bas) | like `MANDEL2`, with smooth ECF-dithered shading (Master 128) |
| `MANDEL4` | [`MANDEL4.bas`](bbc/MANDEL4.bas) | like `MANDEL`, in 6502 machine code from BASIC's assembler  |

`bbc/mandel.ssd` is an Acorn DFS disc image with all four programs on it.
`MANDEL`, `MANDEL2` and `MANDEL4` run on any BBC Micro. `MANDEL3` needs a
Master 128 (or a BBC with the Graphics Extension ROM) for ECF patterns and
rectangle fill.

![BBC Micro MODE 2 Mandelbrot set](bbc/screenshots/mandel.png)

They were typed in, run and timed in the
[MacBeeb](https://github.com/acorn-playground/macbeeb) emulator. To run
them in MacBeeb or another emulator such as
[b2](https://github.com/tom-seddon/b2) or [jsbeeb](https://bbc.xania.org/),
load `mandel.ssd` into drive 0 and type:

```basic
CHAIN "MANDEL"
CHAIN "MANDEL2"
CHAIN "MANDEL3"
CHAIN "MANDEL4"
```

Or paste a listing at the `>` prompt and type `RUN`.
Press any key when it's finished to return to MODE 7.

How it works:

- The view runs from −2.2 to 0.98 on the real axis and ±1.28 on the
  imaginary axis, so each pixel covers 0.02 × 0.01 to match MODE 2's wide
  pixels and keep the set round.
- The set is symmetric about the real axis, so it computes only the top
  128 rows and plots each pixel twice, filling in from the top and
  bottom towards the middle.
- Like `mandelbrot5`, it skips points in the main cardioid and the period-2
  bulb with a direct formula, since they would run the full 32 iterations.
- Escaping points are coloured `1 + n MOD 7`, cycling through the seven
  non-black colours. Points that never escape are black.

`MANDEL2` resolves the picture progressively, the way image viewers used to
show a slow download:

![MANDEL2 part-way through its 4-pixel pass](bbc/screenshots/mandel2-resolving.png)

![MANDEL2 finished](bbc/screenshots/mandel2.png)

- The first pass works out one point and fills the whole screen with its
  colour. Each later pass halves the block size (256, 128, 64 … 2, 1
  pixels) and fills each block with the colour of its corner point.
- A pass only works out the points that are new. Points on the previous
  pass's grid are skipped, because their blocks are already the right
  colour. So every pixel is still calculated just once.
- OS 1.20 on the Model B has no rectangle fill, so each block is drawn as
  two filled triangles (`PLOT 85`). The last pass plots single points.

The finished picture is the same as `MANDEL`'s. Measured in emulated time
on a 2 MHz Model B, a full screen takes about 39 minutes with `MANDEL` and
about 43 with `MANDEL2`. The extra 4 minutes go on drawing the blocks, but
`MANDEL2` shows a recognisable set within the first minute or so.

### MANDEL3: ECF shading on the Master 128

MODE 2 only has eight solid colours. `MANDEL3` gets smooth gradients from
them with the Master 128's Extended Colour Fill (ECF) patterns, which the
Graphics Extension ROM added to earlier BBCs. It was run on a Master 128
with a Master Turbo (a 4 MHz 65C102 second processor).

![MANDEL3 finished, with ECF-dithered gradients](bbc/screenshots/mandel3.png)

- Like `mandelbrot3` and `mandelbrot4`, it uses escape radius 256 and the
  fractional count `n + 1 − log₂(log|z|)`, with up to 64 iterations.
- The count picks a place on a ramp of blue, cyan, white, yellow, red and
  magenta. Between each pair of neighbouring colours there are three dither
  mixes (25%, 50% and 75%), so the ramp has 24 shades instead of 6.
- A mix is an ECF pattern, defined with `VDU 23,12` as a 2×4 pixel tile of
  the two colours and selected with `GCOL 16,0`. Only one pattern slot is
  used. It's redefined only when the shade changes, which is rarely,
  because neighbouring pixels are usually the same shade.
- The pattern is fixed to the screen, so filling a single pixel with it
  picks out that pixel's colour in the tile. Plotting pixel by pixel still
  gives an even dither.
- It resolves progressively like `MANDEL2`, but draws each block with the
  Master's rectangle fill (`MOVE` then `PLOT 101`) instead of two triangles.
  Big early blocks show the dither too:

![MANDEL3 part-way through its 8-pixel pass](bbc/screenshots/mandel3-resolving.png)

A full screen took about 27½ minutes (emulated time) on the Master Turbo,
despite twice the iterations and a much larger escape radius than
`MANDEL2`.

### MANDEL4: 6502 assembler

`MANDEL4` draws the same picture as `MANDEL`, but the maths runs as 6502
machine code, written with BBC BASIC's built-in assembler (the `[ ... ]`
block). BASIC sets things up, runs the two assembler passes and then
`CALL`s the machine code once per row.

![MANDEL4 finished, the same picture as MANDEL](bbc/screenshots/mandel4.png)

- Numbers are 16-bit fixed point with 12 fractional bits (4.12), so the
  range is ±8 and the resolution 1/4096. The view and colours are
  `MANDEL`'s, with the pixel steps rounded to whole units (82 for 0.02,
  and 40.96 per row computed in BASIC).
- The 6502 has no multiply instruction, so squares come from a
  quarter-square table, `f(n) = n²/4` for n = 0 to 510, which BASIC builds
  at &900–&CFF (two 511-byte tables, low and high bytes). For a 14-bit
  value `v = 256h + l`, `v² = 65536·h² + 512·h·l + l²`, with `h² = f(2h)`,
  `l² = f(2l)` and `h·l = f(h+l) − f(|h−l|)`.
- Each iteration only needs three squares, because
  `2·zr·zi = (zr+zi)² − zr² − zi²`. Before squaring it checks that
  |zr| and |zi| are below 2, which keeps every square in the table's range
  and is also an early escape test.
- Pixels are written straight into MODE 2 screen memory, two to a byte,
  to the row and its mirror image at once. A table converts each colour
  to its bit pattern for the left pixel, and the right pixel is that
  shifted one bit.
- Unlike `MANDEL` it doesn't skip the main cardioid and period-2 bulb, so
  it does all 199,000 or so iterations instead of 89,000.

Rounding in the fixed-point maths changes the escape count of about 4% of
the pixels by one, all near the edge of the set, so the picture is very
slightly different from `MANDEL`'s.

On a 2 MHz Model B it takes **104 seconds**, compared with 39 minutes for
`MANDEL`: about 22 times faster, despite doing more than twice the
iterations.

## Commodore 64 BASIC

Two Mandelbrot programs for the Commodore 64 in BASIC V2, drawn in
multicolour bitmap mode (160×200 pixels, 4 colours):

| Program   | Listing                           | Clears the bitmap with                      |
| --------- | --------------------------------- | ------------------------------------------- |
| `MANDEL`  | [`MANDEL.bas`](c64/MANDEL.bas)   | a BASIC `POKE` loop (32½ seconds)            |
| `MANDEL2` | [`MANDEL2.bas`](c64/MANDEL2.bas) | a 22-byte machine-code routine (`SYS 49152`) |

Apart from the clear they're the same program, and they draw the same
picture as the BBC `MANDEL`: 32 iterations, filling in from the top and
bottom edges towards the middle.

![C64 multicolour Mandelbrot set](c64/screenshots/mandel.png)

`c64/mandel.d64` is a 1541 disk image with both programs on it. They were
typed in, run and timed in [VICE](https://vice-emu.sourceforge.io/)
(`x64sc`). To run them, attach `mandel.d64` to drive 8 and type:

```basic
LOAD"MANDEL",8
RUN
```

(or `LOAD"MANDEL2",8`). Press any key when it's finished to get back to
the text screen, which shows the drawing time in seconds.

The listings are in upper case for readability. To build a `.prg` from one
with VICE's `petcat`, lower-case it first, since petcat reads unshifted
PETSCII as lower case:

```sh
tr 'A-Z' 'a-z' < c64/MANDEL.bas | petcat -w2 -o mandel.prg --
```

How it works:

- BASIC V2 has no graphics commands, so everything is `POKE`s. Lines
  60–70 turn on bitmap mode (53265), multicolour mode (53270) and point
  the VIC-II at a bitmap at 8192 (53272). `POKE 55,0:POKE 56,32:CLR` on
  line 20 lowers the top of BASIC memory so variables can't grow into the
  bitmap.
- In multicolour mode each byte holds four 2-bit pixels. Bit pair `00` is
  the background colour (black, for inside the set). `01` and `10` come
  from the cell's byte in screen RAM (blue and light blue), and `11` from
  colour RAM (white). Line 80 sets every cell to the same three colours.
- The bitmap is laid out in 8×8 character cells, not scan lines, so the
  byte for pixel (x, y) is `8192 + INT(y/8)*320 + INT(x/4)*8 + (y AND 7)`.
  The pixel's bits are ORed into that byte, with the shift looked up in
  `W()`.
- The view runs from −2.48 to 0.95 on the real axis and ±1.14 on the
  imaginary axis. Each pixel covers 0.0216 × 0.0115, because multicolour
  pixels are about twice as wide as they are tall.
- Escaping points are coloured `1 + n MOD 3`. BASIC V2 has no `MOD`, so a
  table `K()` is filled in with `I-INT(I/3)*3` at the start.
- The speed tricks are standard C64 ones. The variables used most are
  defined first on line 30, because BASIC V2 finds variables by searching
  them in the order they were created. Constants like 4 live in
  variables, because BASIC re-parses a number from its text every time it
  meets one. The inner loop is one line ending `IF A+B<F THEN NEXT`: when
  the point escapes, the `IF` fails and execution drops to the next line,
  leaving `N` as the escape count.

Measured with the C64's `TI` jiffy clock on a PAL machine, the drawing (not
counting the clear) takes 4056 seconds, about **67½ minutes**, compared
with 39 minutes for the BBC `MANDEL` on a 2 MHz Model B. BASIC V2's
floating point is slower than BBC BASIC's, the C64's 6510 runs at
0.985 MHz, and working out each pixel's address in BASIC costs more on top.
`MANDEL2`'s clear takes a fraction of a second instead of 32½ seconds, but
its drawing takes 4096 seconds, 40 seconds longer, so overall it comes out
slightly slower. Its `READ D` creates one more variable before the drawing
starts. BASIC V2 searches variables in the order they were created, so
every variable made after `D` (`T0`, `Y`, `C2`, `Q`, `V`, `O`) is a little
slower to find, and that adds up over the whole picture.

## Blog posts

I've written about this repo as it grew, on my blog
[0x32](https://blog.0x32.co.uk/):

- [Vibe Coding Mandelbrots in Pascal](https://blog.0x32.co.uk/posts/vibe-coding-pascal-fractals/):
  the first four Pascal programs, from plain ASCII to truecolor half blocks.
- [Retro Fractal Zoom](https://blog.0x32.co.uk/posts/retro-fractal-zoom/):
  the retro-styled Mandelbrot zoom video.
- [More Fractals: An Interactive Explorer and Some Python](https://blog.0x32.co.uk/posts/more-fractals-explorer-and-python/):
  the `mandelbrot5` explorer and the Koch, Pythagoras-tree and attractor scripts.
- [The Fractal Zoom Video, Now in the Repo](https://blog.0x32.co.uk/posts/fractal-zoom-video-script/):
  `zoom_video.py`, its spin and round-trip options, and making it faster.
- [Mandelbrots on the BBC Micro](https://blog.0x32.co.uk/posts/bbc-micro-mandelbrot/):
  the three BBC BASIC programs in `bbc/`, ECF shading on the Master 128,
  and how long they really take.
- [A BBC Owner's Mandelbrot on the Commodore 64](https://blog.0x32.co.uk/posts/c64-mandelbrot/):
  the two C64 BASIC programs in `c64/`, as seen by someone who grew up
  on BBC BASIC.
- [Mazes, Maps, Glyphs and a Space City](https://blog.0x32.co.uk/posts/generative-art-scripts/):
  the generative art scripts, and the pixel-resolve, 3D tile, triangle-flake
  and Numba Mandelbrot scripts in `python/`.
- [Snakes, Squid and LEGO](https://blog.0x32.co.uk/posts/snakes-and-squid/):
  `mazes/maze_walk.py`, and the octopus stamps and LEGO squid in `octopus/`.
- [Roll Your Own Squid](https://blog.0x32.co.uk/posts/squid-generator/):
  the browser squid generator in `octopus/web/`, running in the post.
- [10 PRINT with Floppy Disks](https://blog.0x32.co.uk/posts/floppy-disk-10-print/):
  `floppies/floppies.py`.
- [Cracks and Ripples](https://blog.0x32.co.uk/posts/cracks-and-ripples/):
  `ripples/ripples.py` and `cracks/cracks.py`.
- [Falling Floppies](https://blog.0x32.co.uk/posts/falling-floppies/):
  the animated `floppies/web/falling.html`, running in the post.

And about the related repos listed under [Links](#links):

- [Vibe Coding fractalPy with Claude](https://blog.0x32.co.uk/posts/fractalpy/):
  building [fractalPy](https://github.com/alastairhm/fractalPy).
- [Generative Art with Context Free](https://blog.0x32.co.uk/posts/contextfree-generative-art/):
  the [ContextFree](https://github.com/alastairhm/ContextFree) scripts.
- [Raspberry Pi Pico W Mandelbrot Set](https://blog.0x32.co.uk/posts/pico4/):
  the Mandelbrot scripts in [pico_w](https://github.com/alastairhm/pico_w).

## Links

My other generative-art, fractal and Pascal repos:

- [fractalPy](https://github.com/alastairhm/fractalPy): a small
  Numba-accelerated Mandelbrot set renderer in Python.
- [ContextFree](https://github.com/alastairhm/ContextFree): scripts for
  [Context Free Art](https://www.contextfreeart.org/), a grammar for
  generating images from drawing rules, with their rendered output and a
  Docker image to run them.
- [processing](https://github.com/alastairhm/processing): sketches for
  [Processing](https://processing.org/): Truchet tiles, circle and
  rectangle filling, pixel painting and shapes.
- [pascal](https://github.com/alastairhm/pascal): Adventures in Pascal,
  relearning Pascal with [Free Pascal](https://www.freepascal.org/) by
  working through exercises from classic Pascal books.
- [pico_w](https://github.com/alastairhm/pico_w): MicroPython examples for
  the Raspberry Pi Pico W, including a Mandelbrot set in ASCII
  (`mandelbrot.py`) and on an OLED display (`mand_oled.py`).

## License

MIT. See [LICENSE.md](LICENSE.md).
