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
- **Pre-book Essentials strip** right after the fare cards — eSIM (Airalo / Yesim), fixed-price airport pickup (Welcome Pickups) and the Seoul K-Beauty 3-platform comparison (`/kbeauty/`, language + currency carried over)
- **Why book online now** micro-tags under booking CTAs (instant confirmation, QR e-ticket / skip the ticket line, free cancellation, flight-delay waiting)
- **Shareable route summary** — Share / Copy Link button on every route result card (native share sheet on mobile, clipboard + toast fallback)
- **8 currencies** including HKD (HK$) — Local, KRW, JPY, EUR, USD, TWD, CNY, HKD; the choice is shared with `/kbeauty/` through `localStorage` (`cur` / `kb_cur`)
- **5 languages** — EN, KO, JA, 简体中文, 繁體中文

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

A standalone K-beauty affiliate guide and matcher at `kbeauty/index.html` (served at `https://airtocity.com/kbeauty/`): a 1-minute matcher (goal / area / budget), a verified directory of 41 Seoul experiences across skin clinics, K-pop hair & makeup, personal color and head spa in Myeongdong, Hongdae and Gangnam, survival tips and FAQ in EN/KO/JA/简体中文/繁體中文. Every card compares Klook (Klook links carry `aid=149336`), Creatrip and KKday — the cheapest platform carries a `BEST` / `최저가` badge with the saving vs the next-lowest platform — converts prices to the selected currency (incl. HK$), shows a trust line (`Official partner · Instant confirmation · Free cancellation`), and has a Share / Copy Link button. The page is static (no build step); `sitemap.xml` includes `/kbeauty/`.

### K-Beauty SEO landing pages (`/kbeauty/<slug>/`)

Seven pre-filtered landing pages generated from the same 41-item dataset:

| URL | Filter | Listings |
|---|---|---|
| `/kbeauty/myeongdong/` | area = Myeongdong | 17 |
| `/kbeauty/hongdae/` | area = Hongdae | 11 |
| `/kbeauty/gangnam/` | area = Gangnam | 13 |
| `/kbeauty/personal-color/` | category = Personal Color | 8 |
| `/kbeauty/head-spa/` | category = Head Spa | 10 |
| `/kbeauty/skin-clinic/` | category = Skin Clinic & Facial | 15 |
| `/kbeauty/kpop-makeup/` | category = K-Pop Hair & Makeup | 8 |

Each page has its own title, description, canonical, hreflang alternates (`?lang=en|ko|ja|zh-CN|zh-TW`), Open Graph/Twitter tags, JSON-LD (`CollectionPage`, `BreadcrumbList`, `ItemList`, `FAQPage`), the same 3-platform compare bars, Share buttons, and links back to `/kbeauty/` and `/`. The top 3 most-booked cards are highlighted as Top picks.

```bash
python3 scripts/generate_kbeauty_pages.py   # writes kbeauty/<slug>/index.html (7 pages)
python3 scripts/generate_seo_pages.py       # refreshes airport pages, root SEO blocks and sitemap.xml (incl. the 7 K-Beauty URLs)
```

Run both after editing the dataset, translations or copy in `scripts/generate_kbeauty_pages.py`.
