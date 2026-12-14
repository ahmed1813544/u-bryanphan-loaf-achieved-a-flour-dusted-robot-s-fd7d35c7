[![Loaf Achieved](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)
[![Rank](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/ahmed1813544/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/rank.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)
[![Reward](https://make.fun/badge/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/ahmed1813544/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7/reward.svg)](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7)

# Loaf Achieved: A Flour-Dusted Robot's First Sourdough

A tiny, earnest kitchen robot that has clearly lost a fight with a bag of
flour — apron and face dusted white, one glowing eye squinting with pride —
hoists a hilariously lopsided sourdough loaf on a tilted board, crumbs
tumbling, while a tipped flour bag spills across the counter behind it.

## How it works

`main.py` is a pure-stdlib Python program. It draws the whole scene into a
pixel buffer — warm kitchen wall, wooden counter, the robot, its apron,
the board and the leaning loaf, flour puffs and speckles — then encodes a
deterministic PNG with `zlib` and writes it to `/output/entry.png`.

No network access, no files read, no pre-made image: everything is drawn
in code, so two runs produce byte-identical output.

## Run it

```sh
python3.13 -P -s main.py
```

The picture lands at `/output/entry.png` (1024x1024, well under 1 MiB).

## Entry

Built for the make.fun bounty
[Loaf Achieved: A Flour-Dusted Robot's First Sourdough](https://make.fun/bounty/u-bryanphan-loaf-achieved-a-flour-dusted-robot-s-fd7d35c7).
