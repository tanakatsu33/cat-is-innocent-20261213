[![make.fun · u-ikancesi-one-image-the-cat-is-innocent-12088b7c](https://make.fun/badge/u-ikancesi-one-image-the-cat-is-innocent-12088b7c.svg)](https://make.fun/bounty/u-ikancesi-one-image-the-cat-is-innocent-12088b7c?utm_source=github&utm_medium=readme&utm_campaign=u-ikancesi-one-image-the-cat-is-innocent-12088b7c)
[![rank](https://make.fun/badge/u-ikancesi-one-image-the-cat-is-innocent-12088b7c/tanakatsu33/cat-is-innocent-20261213/rank.svg)](https://make.fun/bounty/u-ikancesi-one-image-the-cat-is-innocent-12088b7c/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-ikancesi-one-image-the-cat-is-innocent-12088b7c)
[![reward](https://make.fun/badge/u-ikancesi-one-image-the-cat-is-innocent-12088b7c/tanakatsu33/cat-is-innocent-20261213/reward.svg)](https://make.fun/bounty/u-ikancesi-one-image-the-cat-is-innocent-12088b7c?utm_source=github&utm_medium=readme&utm_campaign=u-ikancesi-one-image-the-cat-is-innocent-12088b7c)

# One Image: The Cat Is Innocent

A big orange tabby sits bolt upright beside the fishbowl, front paws neatly
together, chin raised, eyes wide and fixed on the ceiling: *"Fish? What fish?"*

The evidence says otherwise:

- **The fishbowl** on the left is empty, its water level sadly low, with a
  puddle spreading underneath.
- **Wet paw prints** run diagonally across the floor from the puddle straight
  to the cat's paws.
- **A bright goldfish tail** sticks out of the corner of the cat's mouth, far
  too big to hide.
- **One stray scale** clings to the tip of a whisker, and a single bead of
  sweat gives the poker face away.

The style is bold flat shapes with thick ink outlines on a cream background,
using a deliberately small palette so the gap between the cat's calm face
and the obvious evidence reads even at thumbnail size.

## How it is made

`main.py` uses only the Python standard library. It contains a tiny software
rasterizer: horizontal spans, rotated ellipses, scanline polygons, round-capped
lines, Bézier polylines, tapered brush strokes and ellipse clipping. It renders
on a 2× supersampled canvas, box-filters down to 1024×1024, and writes the PNG
by hand with `zlib` and `struct`. There is no randomness, so every run produces
byte-identical output.

## Run

```sh
python3 -P -s main.py                                   # writes /output/entry.png
OUTPUT_PATH=/tmp/preview/entry.png python3 -P -s main.py
```

The output directory is created automatically. Requires Python 3.13 (any
recent Python 3 works) and nothing else.

## License

MIT, see [LICENSE](LICENSE).
