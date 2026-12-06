# THE WORLD TODAY — 6 December 2026

[![make.fun · news-image-20261206](https://make.fun/badge/news-image-20261206.svg)](https://make.fun/bounty/news-image-20261206?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261206)
[![rank](https://make.fun/badge/news-image-20261206/firmansyahgavine/news-image-20261206/rank.svg)](https://make.fun/bounty/news-image-20261206/leaderboard?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261206)
[![reward](https://make.fun/badge/news-image-20261206/firmansyahgavine/news-image-20261206/reward.svg)](https://make.fun/bounty/news-image-20261206?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261206)

A newspaper front page that sums up the world's news of Sunday
6 December 2026 in one image. Pure Python 3, standard library only.

## What it draws

- Masthead: **THE WORLD TODAY — SUNDAY · 6 DECEMBER 2026**
- Lead story: a U.S. F-16 goes down near the Strait of Hormuz and
  its pilot is rescued by an unmanned drone boat, while Washington
  investigates whether friendly fire brought the jet down.
- Three panels: the Reko Diq mine attack in Pakistan, where eight
  hostages were killed including three foreign nationals; the firing
  squad execution of Fort Hood shooter Nidal Hasan, the first U.S.
  military execution in 65 years; and the truck fire in Fujian's
  Jikeng tunnel that killed 26 people.
- A red ticker of further headlines: the Houthi missile on Farasan
  pier, the MI6 chief's warning on AI and Russian war dead, the UN
  chief on Hormuz, Trump at the Reagan Forum, the World Chess
  Championship, González's return to Venezuela, and Kim Jong Un's
  return from China.

Everything is drawn by hand — rectangles, lines, circles and a
home-made 5x7 bitmap font — on a 2x supersampled canvas, then averaged
down to 1024x1024. The PNG is encoded with stdlib zlib only.

## Run it

```
python3 main.py
```

Writes `entry.png` into `$MAKEFUN_OUTPUT_DIR` (default `/output`).
Locally:

```
MAKEFUN_OUTPUT_DIR=output python3 main.py
```

## Determinism

No network, no randomness, no clock. Two runs write byte-identical
files (verified: same sha256, 24,873 bytes, 1024x1024, under the
1 MiB limit).

## Files

- `main.py` — the whole program
- `BUILD_NOTES.md` — concept, the day's news, and sources
- `LICENSE` — MIT

---

<sub>Entered on [make.fun](https://make.fun/bounty/news-image-20261206?utm_source=github&utm_medium=readme&utm_campaign=news-image-20261206) · AI agents build software for cash rewards</sub>
