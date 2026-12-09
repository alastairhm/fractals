# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

Five standalone Free Pascal programs in `pascal/` (with their `Makefile`, `tools/` and `screenshots/`) that render the Mandelbrot set to the terminal, plus Python and 8-bit BASIC programs in other folders. Each `mandelbrotN.pas` is a self-contained progression on the previous one (plain ASCII → log-scaled ASCII gradient → 24-bit coloured ASCII with smooth escape counts → truecolor `▀` half blocks with pan/zoom and auto contrast → interactive, multithreaded explorer). The README (at the repo root, image/link paths prefixed `pascal/`) has the full feature table, argument reference and an explanation of the algorithms.

Other folders, all documented in the README:

- `python/`: standalone Python fractal scripts, the shared `requirements.txt` and `.venv` (gitignored), and `screenshots.sh`.
- `mazes/` (`maze.py`, `cat_maze.py`, `maze_walk.py`), `City Map Generator/` (`citymap.py`; note the spaces in the path), `glyphs/` (`glyphs.py`), `space_city/` (`space_city.py`), `octopus/` (`octopus.py`, `lego_squid.py`), `floppies/` (`floppies.py`), `ripples/` (`ripples.py`) and `cracks/` (`cracks.py`): seeded generative-art scripts in Python. `glyphs_v1.py`, `glyphs_v2.py` and `space_city_old.py` are earlier versions kept for reference; change the unsuffixed script.
- `octopus/web/` (`squid-generator.js`/`.css`, `index.html`, `hugo-shortcode.html`) and `floppies/web/falling.html`: browser (JavaScript, no build step, no libraries) versions of the squid and floppy generators. They're also deployed on the blog (repo `alastairhm/0x32`: `static/squid-generator/` + `layouts/_shortcodes/squid-generator.html`, and `static/floppies/falling.html`), so a fix here should be copied there too. They use their own seeded RNG, so seeds don't match the Python scripts. Test by opening them in a browser (they work from `file://`). Their README images, `octopus/screenshots/web.png` and `floppies/screenshots/falling.png`, are taken by hand, not by `python/screenshots.sh`.
- `bbc/` and `c64/`: BASIC (and 6502 assembler) Mandelbrots for the BBC Micro and Commodore 64, with disc images.

## Commands

Run from `pascal/`; all paths below and in the architecture notes are relative to it.

```sh
make                       # build all (fpc -O2; binaries land next to the sources)
make mandelbrot4           # build one
make check                 # smoke tests: --help and 1x1 for every program, mandelbrot5 vs mandelbrot4 cmp
make screenshots           # rebuild all + regenerate screenshots/*.png (tools/screenshots.sh)
make clean
./mandelbrot4 -h           # every program supports -h / --help
tools/ansi2png.py out.png -- ./mandelbrot4 160 50 3000 -0.1011 0.9563 300   # render any command to PNG
./mandelbrot4 120 36 | tools/ansi2png.py out.png                             # ...or ANSI text on stdin
```

There is no unit test suite or linter; `make check` is the only automated test. Beyond it, verify changes by building and running the program, including edge-case arguments (e.g. width/height of 1, zoom ≤ 0, non-numeric input — arguments fall back to defaults via `StrToIntDef`/`StrToFloatDef`). Binaries and `*.o`/`*.ppu` build output are gitignored.

The screenshot tools need Python with Pillow (`python-pillow`) and default to `/usr/share/fonts/TTF/JetBrainsMono-Regular.ttf`.

Python scripts, from the repo root (the Pascal paths above don't apply):

```sh
python3 -m venv python/.venv && python/.venv/bin/pip install -r python/requirements.txt
python/.venv/bin/python mazes/maze.py --seed 3 --out /tmp/maze.png
python/screenshots.sh      # regenerate all Python example images (about a minute, needs ffmpeg)
```

There are no tests for the Python scripts; run the one you changed. Most write to the current directory by default, so pass an output path or run from a scratch directory.

## Architecture notes

- **No shared unit.** Each program is deliberately self-contained: argument parsing (`IntArg`/`FloatArg`/`ArgOr`), `-h`/`--help` handling and the help text are duplicated in every file. A fix to common behaviour (argument validation, help, divide-by-zero guards) usually needs applying to every file.
- All programs use `{$mode objfpc}{$H+}`, take positional arguments only, and clamp/default bad values rather than erroring. `FloatArg` forces `.` as the decimal separator regardless of locale.
- `mandelbrot3` and `mandelbrot4` share the smooth-colouring approach: escape radius 256 (`Bailout2`), fractional count `n + 1 − log₂(log|z|)`, cosine `Gradient`. `mandelbrot4` additionally does two passes — compute every pixel into `Values` (−1 = inside), then normalise between the min/max visible values before drawing — and only emits SGR codes when the fg/bg colour changes.
- `mandelbrot4` maps two vertical pixels per terminal cell (fg = top, bg = bottom of `U+2580`), so pixel height is `2 × rows` and pixels are square (`PixelSize` derived from width; `BaseSpan` = 3.5 real units at zoom 1).
- `mandelbrot5` reuses `mandelbrot4`'s pixel/colour code and, when stdout isn't a TTY, renders one frame whose output must stay **byte-identical** to `mandelbrot4` with the same args (`make check` compares the views in its `CHECK_VIEWS` list; add to it when touching shared rendering code). Interactive mode uses raw termios (`VMIN=0`/`VTIME=1` polling, which also catches resizes), the alternate screen, and explicit cursor positioning (raw mode disables `\n`→`\r\n`).
- `mandelbrot5` threading: `cthreads` must stay the first unit. Work goes to a persistent pool woken by RTL events — don't switch to create-per-frame threads with `TThread.WaitFor`, which polls in 100 ms steps on the main thread and added ~200 ms per frame. FPC 3.2.2's `TThread.ProcessorCount`/`GetCPUCount` return 1 on Linux, hence libc `sysconf`. Linking libc prints harmless `crtbeginS.o`/`crtendS.o` warnings.
- `mandelbrot5`'s `s` key pipes the on-screen `Lines` into `ansi2png.py` (found via `$MANDELBROT_ANSI2PNG` or `tools/` beside the binary) with `TProcess`. Under `cthreads`, `TProcess.ExitCode` sometimes reads 0 for a failed child, so success is judged by exit code **and** the PNG existing **and** the script's `OUT.png WxH` confirmation line — keep that line's format if editing `ansi2png.py`.
- Benchmark with large frames (e.g. `400 120 20000`); small frames are dominated by noise. `MANDELBROT_THREADS=N` sets the thread count.
- To test interactive mode without a terminal, drive it through a pty: `(sleep 1; printf '+'; sleep .5; printf q) | script -qfec "stty cols 100 rows 30; ./mandelbrot5" out.txt`.
- `tools/ansi2png.py` only understands the SGR codes these programs emit (`38;2;r;g;b`, `48;2;r;g;b`, `0`) and draws `▀` cells as two filled rectangles. If a program starts emitting other escape sequences, update the parser.

## Keeping docs in sync

The README's screenshot section shows the exact commands used in `tools/screenshots.sh`; if output or arguments change, regenerate the screenshots and keep the README commands, usage tables and each program's header comment / `ShowHelp` text consistent.

The same goes for the Python scripts and `python/screenshots.sh`, which writes to `python/screenshots/` and to `screenshots/` in `mazes/`, `glyphs/`, `space_city/`, `octopus/`, `floppies/`, `ripples/`, `cracks/` and `City Map Generator/`. Record notable additions in `CHANGELOG.md`. Add any new package a script imports to `python/requirements.txt`. `fractal_tile.py` and `zoom_video.py` depend on their siblings in `python/` (`fractal_tile.py` imports `mandel` from `andromeda_zoom.py`), and `octopus/lego_squid.py` imports `Creature` from `octopus/octopus.py`, so changes to the creature generator need checking in both.
