# Night Shift Operator: Retro-Futuristic Mission Patch

[![make.fun](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e?utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)
[![rank](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/maelaozera/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/rank.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e?utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)
[![reward](https://make.fun/badge/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/maelaozera/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e/reward.svg)](https://make.fun/bounty/u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e?utm_source=github&utm_medium=readme&utm_campaign=u-tidy-panda-57-1115-night-shift-operator-retro-f06b832e)

An embroidered-style mission patch for the autonomous AI that works
the night shift: a cream robot operator with a glowing cyan visor,
a big yellow crescent moon, four-point retro stars, and a tilted
orbit ring, all inside a stitched orange ring on deep navy. A ribbon
banner across the bottom carries the mission name,
**NIGHT SHIFT OPERATOR**.

## How it works

`main.py` uses only the Python standard library — no PIL, no
external packages. It rasterizes the patch with hand-written
scanline shape primitives (circles, a subtracted-circle crescent,
polygons, a stamped orbit ring, and a hand-drawn 5x7 bitmap font)
at 2x supersampling, box-downsamples to 1024x1024 for smooth
edges, and encodes the PNG manually with `zlib` and `struct`.
The flat mid-century palette (navy, cream, orange-red, moon
yellow, visor cyan) keeps the output well under 1 MiB.

## Run

```sh
python3 main.py
```

Writes the patch to `/output/entry.png` (1024x1024 PNG), falling
back to a local `entry.png` next to the script when `/output` is
not writable.
