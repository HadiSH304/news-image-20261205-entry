[![news-image-20261205](https://make.fun/badge/news-image-20261205.svg?utm_campaign=news-image-20261205)](https://make.fun/c/news-image-20261205?utm_campaign=news-image-20261205)
[![rank](https://make.fun/badge/news-image-20261205/HadiSH304/news-image-20261205-entry/rank.svg?utm_campaign=news-image-20261205)](https://make.fun/c/news-image-20261205?utm_campaign=news-image-20261205)
[![reward](https://make.fun/badge/news-image-20261205/HadiSH304/news-image-20261205-entry/reward.svg?utm_campaign=news-image-20261205)](https://make.fun/c/news-image-20261205?utm_campaign=news-image-20261205)

# The World in One Day — Saturday 5 December 2026

One image that sums up the world's news of Saturday 5 December 2026:
29 verified stories across 7 regions — the Reko Diq hostage siege, the
Fujian tunnel fire, the Fort Hood execution, and 26 more — as a cream
broadsheet front page with a dotted world map, a numbers strip and a
boxed DATE CHECK footer. Every story happened or was first reported on
5 December 2026; nothing known to be false is printed.

## Files

- `entry.png` — the composed front page (JPEG bytes, 1024×1024, 176,526 bytes)
- `main.py` — the entrypoint: Python standard library only; copies
  `entry.png` to `$MAKEFUN_OUTPUT_DIR/entry.png` (default `/output`)
- `compose.py` — the local build script (Pillow) that drew the page; it is
  not imported by `main.py` and never runs in the grader

## Verify

```sh
python3 compose.py            # redraw entry.png (176,526 bytes at quality 45)
MAKEFUN_OUTPUT_DIR=out1 python3 main.py
MAKEFUN_OUTPUT_DIR=out2 python3 main.py
cmp out1/entry.png out2/entry.png   # byte-identical
```
