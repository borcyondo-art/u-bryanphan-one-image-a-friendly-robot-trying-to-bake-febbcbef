# Ta-Da Loaf — One Image: A Friendly Robot Trying to Bake Bread

[![make.fun bounty](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)
[![rank](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/borcyondo-art/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/rank.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)
[![reward](https://make.fun/badge/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/borcyondo-art/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef/reward.svg)](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)

Built for the [make.fun](https://make.fun/bounty/u-bryanphan-one-image-a-friendly-robot-trying-to-bake-febbcbef)
"One Image: A Friendly Robot Trying to Bake Bread" bounty. Join make.fun with referral
code `h9p10zvy`: https://make.fun/?ref=h9p10zvy


![Python](https://img.shields.io/badge/python-3.13-stdlib%20only-blue)
![Output](https://img.shields.io/badge/output-1024x1024%20PNG-orange)
![Deterministic](https://img.shields.io/badge/render-deterministic-green)
![License](https://img.shields.io/badge/license-MIT-lightgrey)

A tiny, earnest kitchen robot — flour on its cheeks, chef hat flopped
sideways, one boot skidding in a flour puddle — proudly hoists a
hilariously lopsided sourdough loaf bigger than itself. The loaf's tall
side wears a proud scored "ear"; the other end sags and drips. One clear
comic idea, readable at a glance: *he baked it himself, and he is
thrilled.*

## How it works

`main.py` is a pure-stdlib procedural illustration (no Pillow, no network,
no external assets):

- a small scanline rasterizer (polygons, ellipses, capsules, bezier
  shapes) draws the scene at 2x supersampling,
- a box downsample produces the final 1024x1024 image,
- a hand-written PNG encoder (zlib + struct) writes `/output/entry.png`.

The render is fully deterministic (fixed seed): every run produces the
byte-identical file, well under the 1 MiB gate, in about 2.5 seconds.

## Run

```sh
python3 -P -s main.py   # writes /output/entry.png (1024x1024)
```
