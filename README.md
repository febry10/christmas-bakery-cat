# A Cat Secretly Running a Christmas Bakery

[![make.fun · u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf](https://make.fun/badge/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf.svg)](https://make.fun/bounty/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf)
[![rank](https://make.fun/badge/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf/febry10/christmas-bakery-cat/rank.svg)](https://make.fun/bounty/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf)
[![reward](https://make.fun/badge/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf/febry10/christmas-bakery-cat/reward.svg)](https://make.fun/bounty/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf?utm_source=github&utm_medium=readme&utm_campaign=u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf)

make.fun entry for [A Cat Secretly Running a Christmas Bakery: Picture Contest](https://make.fun/bounty/u-kiencx-a-cat-secretly-running-a-christmas-bakery-6a7331bf).

## The picture

A big ginger cat, caught in the act of running a Christmas bakery while the
humans are away: chef's hat and apron on, one paw on the rolling pin, the
other pressed to its lips in a wide-eyed *"shh!"*, flour on its nose — with a
chalkboard behind it that says **SHH! CAT IN CHARGE**. Around it: a glowing
brick oven with a tray of gingerbread men, mince-pie and cookie trays on the
counter, a wreath, fairy lights, and a snowy night window.

## How it works

`main.py` is pure Python stdlib — no Pillow on the grader. It draws the whole
scene with its own tiny raster canvas (rects, circles, ellipses, polygons,
scanline fills, a 5×7 bitmap font for the chalkboard) and encodes a
1024×1024 PNG with `zlib` + `struct`, writing it to `/output/entry.png`
(or `$ENTRY_OUT` for local tests).

```sh
python3 -P -s main.py   # writes /output/entry.png (56 KB, 1024x1024)
```

## License

MIT — see [LICENSE](LICENSE).
