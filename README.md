# Airport → City Cheat Sheet

Cheapest vs easiest route, last train times, and transit card setup in one tap — for 20 major airports.

A single-file static web app: no build step, no dependencies. Open `index.html` in a browser or host it anywhere.

## Features

- **20 airports** — ICN, GMP, NRT, HND, KIX, FUK, TPE, BKK, SIN, DAD, DPS, MEL, SYD, LHR, CDG, FCO, BCN, JFK, LAX, YVR
- **Cheapest vs easiest route** — fare, travel time, transfers, and last train/bus times for each airport → neighborhood pair
- **Taxi / ride-hailing advice** — picks the better option based on traveler count and luggage size
- **Late-night alternatives** — what to do when the last train has gone
- **Transit card setup** — T-money, Climate Card, Suica/PASMO, and local tips
- **Luggage storage & delivery** notes for select areas
- **Departure-time calculator** — works backwards from your flight time, with a one-click calendar alert (`.ics`)
- **Local ride-hailing deep links** — Kakao T, DiDi, GO, Grab, Uber
- **Pre-arrival check & eSIM** tips
- **Shareable route summary**

## SEO landing pages

Each of the 20 airports has a dedicated clean-URL landing page (`/icn/`, `/nrt/`, `/mel/`, ...) with its own title, meta description, canonical, Open Graph/Twitter tags, `WebApplication` + `FAQPage` JSON-LD and a static crawlable summary of fares, travel times, last departures and taxi costs. The pages are generated from the app data in `index.html`:

```bash
python3 scripts/generate_seo_pages.py
```

This refreshes the `/<code>/index.html` pages, `sitemap.xml` and the SEO blocks inside the root `index.html` (`SEO_META`, JSON-LD and visible FAQ/airport links). Re-run it after editing fares or zones in `DATA`.

## Run locally

Open `index.html` in a browser, or serve the folder:

```bash
python3 -m http.server 8000
```

## Seoul K-Beauty guide (`/kbeauty/`)

A standalone K-beauty affiliate guide and matcher at `kbeauty/index.html` (served at `https://airtocity.com/kbeauty/`): a 1-minute matcher (goal / area / budget), a verified directory of Klook Seoul experiences across personal color, head spa, K-pop hair & makeup and skin clinics in Myeongdong, Hongdae and Gangnam, survival tips and FAQ in EN/KO/JA. All Klook links carry `aid=149336`. The page is static (no build step); `sitemap.xml` includes `/kbeauty/`.
