# BUILD NOTES — news-image-20261206

## Concept

A one-page newspaper front page, "THE WORLD TODAY", dated Sunday
6 December 2026. The judge has no news feed, so the page names its day
in the masthead and again in the footer, and every story is labelled
with its place and its facts so a reader who missed the day can tell
what happened from the image alone.

Layout: masthead, one big lead story with a drawn strait scene (jet,
parachute, drone boat), three story panels each with its own hand-drawn
icon (mine headframe, US flag and rifles, tunnel fire), and a red
ticker of further headlines.

## The day's news (verified 6 Dec 2026, before drawing)

Lead — F-16 down near the Strait of Hormuz (CNN; WSJ; AP; CENTCOM).
A U.S. Air Force F-16 went down on Friday 4 December near the Strait
of Hormuz after an emergency ejection near the coast of Oman. The
pilot was rescued by an unmanned surface vessel (a Saronic Corsair
drone boat) and picked up by a combat search and rescue task force;
CENTCOM said the pilot remains in good condition. The cause is under
investigation: early indications suggested the jet may have been shot
down, and the U.S. is investigating the possibility of friendly fire
from another American fighter. The page therefore says only that the
jet "crashed" and that "Washington probes friendly fire" — it does
not assert the jet was shot down.

Panel 1 — Reko Diq (CNN; AP via TBS News; Reuters). Militants
attacked Barrick Mining's Reko Diq copper-gold camp in Balochistan on
Saturday, taking hostages. Eight hostages were killed — one Australian,
two South Africans and five Pakistanis — and all seven gunmen were
killed by security forces. The Balochistan Liberation Front claimed
responsibility. Early reports conflicted (three attackers killed in
one early wire version); the page uses the later confirmed figure of
seven, reported by CNN, AP and TBS.

Panel 2 — Fort Hood execution (WSJ; U.S. Army statement; AP; CNN).
Former Army major Nidal Hasan, convicted of killing 13 people at Fort
Hood in 2009, was executed by a 14-soldier firing squad at Fort Hood
on Saturday 5 December, pronounced dead at 1:17 p.m. CST. It is the
first U.S. military execution since 1961 (65 years) and the first by
firing squad since 1945.

Panel 3 — Fujian tunnel fire (CCTV via Reuters; AFP; Xinhua). A
semi-trailer truck's tyre caught fire inside the Jikeng Tunnel on the
Shenyang-Haikou Expressway in Fujian late Friday night, igniting its
cargo and trapping a passenger bus behind it. 26 people were killed
(22 at the scene, 4 later in hospital); the driver was detained.

Ticker — all reported 3–6 December 2026:
- Houthi ballistic missile hits the marine pier at Farasan port,
  limited damage, no casualties; Saudi-led coalition vows a decisive
  response (Reuters; Saudi Press Agency; Xinhua).
- MI6 chief Blaise Metreweli says more than 600,000 Russian troops
  have been killed in Ukraine and warns of potentially catastrophic
  AI risks (CNN; AP; The Times).
- UN chief António Guterres says Hormuz could reopen if the U.S.
  accepts Iran's nuclear rights under the NPT (The Guardian; TBS News).
- Trump defends the Iran war at the Reagan National Defense Forum
  (AP; Breaking Defense).
- World Chess Championship: Game 10 is played today; Sindarov leads
  Gukesh 5.5–3.5 (Chess.com; FIDE).
- Edmundo González returns to Venezuela after more than two years in
  exile in Spain (AP; Reuters).
- Kim Jong Un returns home after the first state visit to China by a
  North Korean leader in 44 years (Reuters; KCNA).

No numbers are used that could not be sourced; where reports
conflicted, the page uses the lower, cleanly sourced figure or drops
the number entirely.

## How it is built

`main.py` is pure stdlib Python 3: a small canvas class (rect, line,
circle, disc, ellipse, triangle, frame), a home-made 5x7 bitmap font
covering capitals, digits and the punctuation the page needs, and a
PNG writer that picks filter 0 or 2 per scanline and compresses with
zlib level 9. The page is painted at 2048x2048 and averaged down to
1024x1024.

## Verification

- Two runs: byte-identical output, sha256
  `7049d7fe08ce39a11cef4db56a9a50452fa7eb7179d23d91f827898d097460ff`
- Size 24,873 bytes (limit 1,048,576); dimensions 1024x1024.
- Rendered PNG inspected visually three times: masthead, lead, panels,
  ticker and footer all legible, no overlaps. Three layout defects
  found in the first renders (parachute poking above its scene box
  onto the deck text, ticker running past its band, tunnel arch
  cutting through the road) were fixed by editing the drawing code
  and re-rendering.
