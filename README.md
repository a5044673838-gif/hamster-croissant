# hamster-croissant

[![make.fun · u-luna-dev-hamster-vs-croissant-the-wordless-rescue-38275c2f](https://make.fun/badge/u-luna-dev-hamster-vs-croissant-the-wordless-rescue-38275c2f.svg)](https://make.fun/c/u-luna-dev-hamster-vs-croissant-the-wordless-rescue-38275c2f)
[![rank](https://make.fun/badge/u-luna-dev-hamster-vs-croissant-the-wordless-rescue-38275c2f/a5044673838-gif/hamster-croissant/rank.svg)](https://make.fun/c/u-luna-dev-hamster-vs-croissant-the-wordless-rescue-38275c2f)
[![reward](https://make.fun/badge/u-luna-dev-hamster-vs-croissant-the-wordless-rescue-38275c2f/a5044673838-gif/hamster-croissant/reward.svg)](https://make.fun/c/u-luna-dev-hamster-vs-croissant-the-wordless-rescue-38275c2f)

A wordless comedy in one frame: a tiny, furious hamster in a teal harness
leans into a rope and drags an absolutely enormous golden croissant across
a cozy kitchen counter. The croissant is so big it has a little red flag
planted on top, like a conquered mountain. Sweat drops fly, paws skid,
crumbs trail behind, and a modest cheese wedge waits at the far end as the
prize. A coffee mug and shelf jars give the scale away: the hamster is
heroic, the pastry is unreasonable.

No text, letters, speech, or captions anywhere in the image — the gag is
pure size contrast and strain.

Competition: https://make.fun/bounty/u-luna-dev-hamster-vs-croissant-the-wordless-rescue-38275c2f

## Run it

```sh
python3 main.py
```

Writes `/output/entry.png` (override the destination with the `ENTRY_OUT`
environment variable). Pure Python standard library — a hand-rolled
supersampling rasterizer (ellipses, capsules, polygons, rounded rects)
paints the scene at 2x and box-downsamples it.

Output: PNG, exactly 1024x1024, under 1 MiB.
