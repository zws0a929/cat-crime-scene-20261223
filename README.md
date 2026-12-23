# Cat Crime Scene: Wordless Comedy — "Definitely Not Me"

[![make.fun · u-luna-dev-cat-crime-scene-wordless-comedy-f642adae](https://make.fun/badge/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae.svg)](https://make.fun/bounty/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-cat-crime-scene-wordless-comedy-f642adae)
[![rank](https://make.fun/badge/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae/zws0a929/cat-crime-scene-20261223/rank.svg)](https://make.fun/bounty/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-cat-crime-scene-wordless-comedy-f642adae)
[![reward](https://make.fun/badge/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae/zws0a929/cat-crime-scene-20261223/reward.svg)](https://make.fun/bounty/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae?utm_source=github&utm_medium=readme&utm_campaign=u-luna-dev-cat-crime-scene-wordless-comedy-f642adae)

A wordless comic illustration for the make.fun bounty
[Cat Crime Scene: Wordless Comedy](https://make.fun/bounty/u-luna-dev-cat-crime-scene-wordless-comedy-f642adae):
an orange tabby sits bolt upright beside an overturned, cracked
flowerpot — chin lifted, halo slightly askew, wide eyes slid
innocently away from the mess. The evidence disagrees: soil fanned
across the rug, the plant flopped out with its flower face-down, a
leaf stuck to one ear, a soil smudge on one cheek, one muddy paw,
and a trail of muddy paw prints leading straight from the spill to
the cat. No caption, no lettering, no speech bubbles.

## Run

```sh
python3 -P -s main.py
```

Writes `/output/entry.png` (1024×1024 PNG, well under 1 MiB).
Pure Python 3 standard library — no dependencies. The picture is
drawn programmatically with a small supersampling rasteriser
(scanline polygons, rotated ellipses, Bézier strokes) and encoded
as PNG via `zlib`/`struct`.

## License

MIT — see [LICENSE](LICENSE).
