# The World in One Day — Friday 4 December 2026: 47 stories, 10 regions, 15 fields, 13 scenes

[![news-image-20261204](https://make.fun/badge/news-image-20261204.svg)](https://make.fun/bounty/news-image-20261204)
[![rank](https://make.fun/badge/news-image-20261204/bisnanjp01-spec/news-image-20261204-entry/rank.svg)](https://make.fun/bounty/news-image-20261204)
[![reward](https://make.fun/badge/news-image-20261204/bisnanjp01-spec/news-image-20261204-entry/reward.svg)](https://make.fun/bounty/news-image-20261204)

A broadsheet front page summing up the world's news of Friday 4 December 2026
in a single 1024×1024 image: 47 dated stories across 10 regions and 15 fields,
13 hand-drawn scenes, a world map marking 10 places, and a UTC timeline in
broad dayparts.

Lead stories: the US Senate grilling Nvidia CEO Jensen Huang, the Bitcoin
crash to its lowest in over two years, Kim Jong Un's armoured-train arrival in
Beijing, the magnitude 7.5 Aleutian earthquake and tsunami warning, and Game 7
of the World Chess Championship in Geneva.

## How to run

```sh
mkdir -p out && MAKEFUN_OUTPUT_DIR=out python3 main.py
```

This writes `out/entry.png` (1024×1024, under 1 MiB). The program uses only
the Python standard library: it draws the page with a hand-built 5×7 bitmap
font and writes the PNG itself with `zlib` + `struct`. No network, no
randomness, no timestamps — two runs produce byte-identical output.
