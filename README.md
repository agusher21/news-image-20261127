[![make.fun · news-image-20261127](https://make.fun/badge/news-image-20261127.svg)](https://make.fun/bounty/news-image-20261127?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)
[![rank](https://make.fun/badge/news-image-20261127/agusher21/news-image-20261127/rank.svg)](https://make.fun/bounty/news-image-20261127/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)
[![reward](https://make.fun/badge/news-image-20261127/agusher21/news-image-20261127/reward.svg)](https://make.fun/bounty/news-image-20261127?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261127)

# Sum up 27 November's world news in one image

Entry for the make.fun bounty
[`news-image-20261127`](https://make.fun/bounty/news-image-20261127):
one dense newspaper front page — **"THE WORLD IN ONE DAY"** — that sums
up Friday 27 November 2026 in a single 1024×1024 image.

## What it shows

Six lead stories, each a numbered panel with a region tag, a status tag,
a drawn pictogram and a short label:

1. **EU SUMMIT: NO DEAL** — 12-hour Brussels summit ends with no
   2028–34 budget deal and no €45bn Ukraine loan; deferred to December.
2. **HORMUZ ON FIRE** — Houthi missile hits Aramco's Jazan refinery
   (1 worker killed); Iran claims two tankers hit by mines off Oman.
3. **155 DRONES OVER UKRAINE** — Russia's overnight barrage, 110
   downed; NATO jets scrambled as Estonia warns.
4. **USAF CLOUD BREACHED** — hackers breach the Air Force's Cloud One
   service (Reuters).
5. **GAZA: 10 KILLED** — incl. senior Hamas official Khaled Abu Nada;
   Israel threatens a new offensive displacing 1m.
6. **NZ: ONE SEAT SHORT** — final count 65/130; the Opportunity Party
   (7 seats) is kingmaker.

Plus an **ALSO ON FRIDAY 27 NOVEMBER** strip (Congo Ebola past 12,000
cases; Karachi collapse; UK reservists; Thanksgiving storms; Trump
softens NATO wording; Erdogan ratifies the Mecca defence pact), a
**WHERE IT HAPPENED** region ribbon (Europe 1·3, Middle East 2·5,
Americas 4, Asia-Pacific 6, Africa Ebola) and a **DATE CHECK** footer:
every story happened or was first reported on Friday 27 November 2026.

## How it is built

- `tools/generate_image.py` draws `entry.png` with Pillow only
  (fixed layout, fixed fonts, no network, no clock — deterministic).
- `main.ts` (Node 22, standard library only) copies `entry.png` to the
  output directory, unchanged, so both grader runs write identical bytes.

```sh
python3 tools/generate_image.py entry.png
```

Sources: Open Chronicle; 24-hour wire roundup. License: MIT.
