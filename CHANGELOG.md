# Changelog

Notable changes to this repo, newest first. There are no version numbers:
each section is the date the work landed on `main`. Everything before
"Unreleased" was written up retrospectively from the git history.

## Unreleased

### Added

- [`floppies/web/falling.html`](floppies/web/falling.html): an animated
  browser version of `floppies.py`. Disks fall into random columns and stack
  up until the screen is full, hold for ten seconds, then all drop off the
  bottom and it starts again. Palette and label style can be switched from a
  small bar. One HTML file, no libraries; it's on the blog as
  [Falling Floppies](https://blog.0x32.co.uk/posts/falling-floppies/).

- [`octopus/web/`](octopus/web/): the squid generator in the browser, a
  JavaScript port of `octopus.py` and `lego_squid.py` with block print and
  LEGO styles, PNG and parts-list CSV downloads and shareable links.
  `index.html` is a standalone page; `hugo-shortcode.html` is the shortcode
  the blog uses for
  [Roll Your Own Squid](https://blog.0x32.co.uk/posts/squid-generator/).

- [`cracks/cracks.py`](cracks/cracks.py): a square cracked into rounded
  pieces along rays fanning out from a random hub, with a cluster of small
  pebbles at the hub and a round-ended wedge for a sunburst look. `--grid N`
  tiles it 10 PRINT style with rotated tiles, `--halftone edge|hub` shades
  the pieces with a dot screen, and `--sheet 4x4` makes a labelled contact
  sheet of consecutive seeds. Writes a PNG, and an SVG with `--svg`.

  ```sh
  python cracks/cracks.py --seed 5 --halftone hub
  python cracks/cracks.py --seed 101 --halftone hub --sheet 4x4 -o sheet.png
  ```

- [`ripples/ripples.py`](ripples/ripples.py): a black field of rounded
  tiles broken up by clusters of hand-drawn concentric ripples, with the
  tiles shrinking to dots near the ripples and swelling into a patch of bare
  paper with ink lines bleeding out. `--foxing` ages the paper like an old
  map, `--torn` tears the edges at random, and `--monster` adds a randomly
  built sea serpent, hydra or kraken in a clear patch of tiles, scaled to fit
  or left out if there's no room. Writes an SVG, and a PNG with `cairosvg`.

  ```sh
  python ripples/ripples.py --seed 7
  python ripples/ripples.py --seed 8 --torn --monster --foxing 0.5
  ```

- [`floppies/floppies.py`](floppies/floppies.py): a 10 PRINT style tiling
  of 3.5" floppy disks, each facing one of four random directions. Every
  so often there's a putty-coloured single density disk (no HD hole, a
  printed "1S" band) or a 5.25" disk taking over a 2×2 group of cells.
  Labels can be scribbles, handwritten disk names (`--labels text`, using
  Permanent Marker and Caveat if installed) or blank. Palettes `classic`,
  `rainbow` and `mono`. Writes an SVG, and a PNG with `cairosvg`; fonts can
  be embedded in the SVG with `--embed-fonts`.

  ```sh
  python floppies/floppies.py --seed 1984
  python floppies/floppies.py --labels text --palette rainbow --gap 6
  ```

- [`mazes/maze_walk.py`](mazes/maze_walk.py): mazes from random walks,
  drawn as square passages on a pixel grid. Three carving algorithms
  (`backtrack`, `aldous`, `wilson`) and three colour modes (`mono`,
  `gradient` by carve order, `distance` from the start cell). A fourth mode,
  `--algo walkers`, grows many separate self-avoiding paths that never touch,
  with control over their spacing, straightness and density, and `--snake`
  draws them as striped snakes with tapered tails, eyes and forked tongues.

  ```sh
  python mazes/maze_walk.py --seed 3 --colour distance -o walk.png
  python mazes/maze_walk.py --algo walkers --snake --colour gradient -c 16 --wall 4 -o snakes.png
  ```

- [`octopus/octopus.py`](octopus/octopus.py): blocky octopuses and squid in
  a rubber-stamp style. A tiled head with split-ring eyes and eight
  random-walk tentacles with rounded elbows, hooked tips and over/under
  crossings; a few tentacles are pushed to the back in grey (`--fade`).
  Squid get a pointed mantle, fins and two clubbed tentacles. Options for
  mirrored tentacles (`--symmetric`), flat shapes (`--no-texture`) and
  contact sheets (`--sheet 3x3`).

  ```sh
  python octopus/octopus.py --seed 7
  python octopus/octopus.py --kind squid --symmetric --seed 12
  python octopus/octopus.py --sheet 3x3 --cell 30 -o sheet.png
  ```

- [`octopus/lego_squid.py`](octopus/lego_squid.py): builds a squid or
  octopus from `octopus.py`'s generator as a top-down mosaic of standard
  LEGO plates on a 32×32 or 48×48 baseplate. Quarter-circle corner plates
  round off tentacle bends, round plates make the tips, clubs and eyes, back
  tentacles are a darker shade, and the rest is greedily packed with 1×1 to
  2×8 plates. Seven colour schemes, and a parts list with BrickLink part
  numbers, optionally saved as CSV (`--parts`).

  ```sh
  python octopus/lego_squid.py --seed 12 --colour orange
  python octopus/lego_squid.py --kind octopus --symmetric --parts parts.csv
  ```

- Example images for all three in `mazes/screenshots/` and
  `octopus/screenshots/`, made by `python/screenshots.sh`, and README
  sections ([maze_walk.py](README.md#maze_walkpy),
  [Octopus stamps](README.md#octopus-stamps), [LEGO squid](README.md#lego-squid))
  with usage and option tables.

## 2026-11-25

### Added

- More Python fractals in `python/`:
  - `triangle_flake.py`: seeded triangle flakes, each triangle sprouting smaller ones from its sides, as a still or a growing GIF.
  - `mandelbrot_numba.py`: a Numba-compiled Mandelbrot still.
  - `fractal_tile.py`: 3D-printable STL tiles in `relief`, `lines` or `litho`
    mode, with a height-map preview (`--preview`). It imports `mandel` from
    `andromeda_zoom.py`.
  - `pixel_resolve.py`: an 8-bit style MP4 of the Mandelbrot set resolving
    from one giant pixel down to 1024×1024, each level the true average of
    the detail under it in a 16-colour palette, or split as a quadtree
    (`--mode quadtree`).
- Generative art, each in its own folder with a `screenshots/` folder
  (merged as PR #1):
  - `mazes/maze.py`: maze posters (`backtracker`, `aldous`, `wilson`) in
    `flood` or `lines` style and four palettes, with the solution drawn in.
  - `mazes/cat_maze.py`: black cats hidden in a thick-lined meander pattern,
    as SVG or PNG.
  - `City Map Generator/citymap.py`: minimalist map posters of imaginary
    cities with generated names.
  - `glyphs/glyphs.py`: sheets of hand-drawn "alien script" as SVG/PNG
    (`glyphs_v1.py` and `glyphs_v2.py` kept as earlier versions).
  - `space_city/space_city.py`: a pen-and-ink city of radial hubs, drawn
    with pycairo.
- `python/screenshots.sh` renders example images for all of the above;
  `requirements.txt` gains `pycairo`, `cairosvg`, `matplotlib` and `shapely`.
- README "More Python fractals" and "Generative art" sections, and a link
  to the blog post
  [Mazes, Maps, Glyphs and a Space City](https://blog.0x32.co.uk/posts/generative-art-scripts/).

### Changed

- `CLAUDE.md` documents the new folders, the Python commands and keeping
  the Python screenshots in sync (PR #2).

## 2026-11-17

### Added

- `c64/MANDEL.bas` and `c64/MANDEL2.bas`: Commodore 64 BASIC V2
  Mandelbrots in multicolour bitmap mode (160×200, 4 colours), drawn with
  POKEs because BASIC V2 has no graphics commands. `MANDEL` clears the
  bitmap with a BASIC loop (32.5 s); `MANDEL2` uses a 22-byte machine-code
  clear. Timed in VICE at 4056 s and 4096 s of drawing on a PAL C64. Both
  are on the `c64/mandel.d64` disc image; tokenised `.prg` files are
  gitignored.
- `bbc/MANDEL4.bas`: the `MANDEL` picture with the maths in 6502 machine
  code from BBC BASIC's built-in assembler. 4.12 fixed point, squares from a
  quarter-square table at `&900`–`&CFF` (three per iteration) and direct
  writes to MODE 2 screen memory: 104 seconds on a 2 MHz Model B, against
  39 minutes for `MANDEL`.

## 2026-11-15

### Added

- `bbc/MANDEL.bas`: a BBC BASIC Mandelbrot in MODE 2, with the
  `bbc/mandel.ssd` DFS disc image and a new README section.
- `bbc/MANDEL2.bas`: resolves progressively, starting with one block that
  fills the screen and halving the block size each pass down to single
  pixels, working out only the new points each time.
- `bbc/MANDEL3.bas`: progressive like `MANDEL2`, but with smooth escape
  counts and the Master 128's ECF patterns to dither 24 shades out of
  MODE 2's eight colours, drawing blocks with `PLOT 101` rectangle fill.
- Mid-render and finished screenshots with measured timings for each, and
  links to MacBeeb and the BBC Mandelbrot blog post.

## 2026-11-14

### Added

- `python/zoom_video.py`: renders a zoom from the whole set to the
  Andromeda Research spot (optionally spinning and zooming back out) and
  encodes it with ffmpeg. Iteration counts from the palette pass are cached
  in a temporary int16 file so frames aren't rendered twice, stats and
  colouring run in worker threads alongside Numba's rendering, and the
  palette lookup is vectorised. `--preview` renders stills.
- `python/andromeda_zoom.py`: the edge-band Mandelbrot renderer the video is
  styled on, for single stills.
- `python/requirements.txt` (NumPy, Numba, Pillow); `.venv/` and rendered
  `*.mp4` files are gitignored.
- README: zoom video section with four preview stills, a table of contents,
  Blog posts and Links sections (fractalPy, ContextFree, processing,
  Adventures in Pascal, pico_w).

### Changed

- The table of contents moved to the top of the README.

## 2026-11-13

### Added

- `python/`: seeded `koch_riff.py`, `pythagoras_tree.py` and `attractor.py`,
  which write retro-styled PNGs and animated GIFs (`--gif`, `--sheet`,
  `--size`), with `python/screenshots.sh` and example images.

### Changed

- The Pascal sources, `Makefile`, `tools/` and `screenshots/` moved into
  `pascal/`; the README now covers both languages.

### Fixed

- `attractor.py`: `--size` was silently parsed as a seed; pixels now stay
  square on non-square sizes; sheet filenames include the seeds.

## 2026-11-10

### Added

- Free Pascal terminal Mandelbrot renderers, each building on the last:
  - `mandelbrot`: plain ASCII escape-time renderer.
  - `mandelbrot2`: log-scaled ASCII gradient.
  - `mandelbrot3`: 24-bit ANSI colour with smooth escape counts.
  - `mandelbrot4`: truecolor `▀` half-block pixels with auto contrast, pan
    and zoom.
  - `mandelbrot5`: interactive explorer with keyboard pan/zoom/iterations,
    a view that follows the terminal size, a persistent thread pool, and a
    direct test that skips the main cardioid and period-2 bulb. Piped output
    is one frame identical to `mandelbrot4`'s. `s` saves the screen as
    `mandelbrot-DATE-TIME.png`.
- `tools/ansi2png.py` (renders a command's ANSI output, or stdin, to PNG)
  and `tools/screenshots.sh`, with README screenshots of every program.
- `Makefile` with `all` (the default), `check` (`--help` and a 1×1 render for every
  program, and `mandelbrot5` vs `mandelbrot4` output on a set of views),
  `screenshots` and `clean` targets.
- `CLAUDE.md`, `todo.md` (mouse support and a Julia mode planned for a
  `mandelbrot6`), MIT licence and `.gitignore`.

### Fixed

- `mandelbrot`: divide by zero for a width or height of 1; width, height
  and iterations are now clamped to at least 2, as in the other programs.
