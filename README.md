# ERG 2024 Quick Lookup

A fast, **offline** field reference for the [PHMSA 2024 Emergency Response Guidebook (ERG)](https://www.phmsa.dot.gov/training/hazmat/erg/emergency-response-guidebook-erg).
Built for trained first responders — type a material name in plain English (typos OK)
or a 4-digit UN/NA ID and get the correct response guide in seconds, faster than
flipping through the book.

> **Reference finder, not advice.** This tool surfaces the official ERG text; it does
> not provide response or medical guidance. Always verify against the official ERG.

## Features

- **Plain-English search** with typo tolerance (`gasolne` → Gasoline) and instant 4-digit
  **UN/NA ID** lookup (handles materials with multiple IDs).
- **Full numbered guides (111–174)** rendered faithfully (potential hazards, public
  safety, emergency response), with the exact **book page** to verify and a
  **View source page** button that opens the official PDF at that page.
- **Green Table 1** — initial isolation & protective-action distances (small/large spill,
  day/night) shown right in the guide for toxic-inhalation-hazard (TIH) materials, which
  are flagged with a **TIH** badge.
- **Placard ID** — identify the response guide from the hazard-class placard you see on
  scene (color / class / division), based on the ERG Table of Placards.
- **Recent & Favorites** for quick recall during an incident.
- **Settings** — distance units (US feet/miles default, or metric) and a **High-VIS**
  high-contrast, large-text theme for daylight and accessibility.
- **Installable PWA.** Add it to your phone's home screen; it runs full-screen and works
  offline (app + data cached; the PDF caches on first source view).
- **Fully offline.** Self-contained `index.html` (plus the PDF for source viewing).

## Use it

Open `index.html` in any modern browser — no server needed. Or host it (see below) and
add it to your phone's home screen.

Type a material name or UN/NA ID, or use **Placard ID**. Pick a result to see its guide.

## Host on GitHub Pages

1. Push this repository to GitHub.
2. Repo **Settings → Pages → Build and deployment → Source: Deploy from a branch**,
   branch `main`, folder `/ (root)`.
3. Your app will be served at `https://<user>.github.io/<repo>/` (served over HTTPS,
   which also enables installing it as an offline app on a phone).

## Install on your phone (PWA)

Once hosted over HTTPS (e.g. GitHub Pages), open the site in your phone browser:

- **Android/Chrome:** menu → *Add to Home screen* / *Install app*.
- **iOS/Safari:** Share → *Add to Home Screen*.

It then launches full-screen from its own icon and works offline. A service worker
(`sw.js`) caches the app and data; the source PDF caches the first time you tap
*View source page*.

## How it's built

The app is generated from the official ERG PDF by a small Python pipeline:

| Step | Script | Output |
|------|--------|--------|
| Parse the yellow (ID) & blue (name) indexes + reconcile | `parse_indexes.py` | `erg_yellow.json`, `erg_blue.json`, `reconciliation.txt` |
| Parse the numbered guides 111–174 | `parse_guides.py` | `erg_guides.json` |
| Parse Green Table 1 distances | `parse_table1.py` | `erg_table1.json` |
| Merge everything into the self-contained app | `build_app.py` | `index.html` |
| Generate PWA icons | `make_icons.py` | `icon-192.png`, `icon-512.png`, `apple-touch-icon.png` |

Rebuild:

```bash
pip install pymupdf
python parse_indexes.py
python parse_guides.py
python parse_table1.py
python build_app.py
```

## Data source & legal

The corpus is the **PHMSA 2024 Emergency Response Guidebook**, a work of the U.S.
government in the public domain, free to index and distribute. The PDF is included for
offline source verification.

## Author

Built by a part-time firefighter & EMT as a side project — to give first responders more
accessible ways to interact with the resources provided to us, with the goal of providing
better care.

## License

Application code: MIT (see `LICENSE`). ERG content is U.S. government public domain.
