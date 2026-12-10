# Registry Intelligence Dashboard

Buyer-intelligence view of carbon credit retirements across **Verra**, **Climate Action Reserve (CAR)** and **Plan Vivo**. It ranks the organisations retiring credits as a sales lead list.

Live: https://registry-intelligence-dashboard.vercel.app/ (Vercel deploys on every push to `main`).

## Where the data comes from

| Registry | Source | File |
|---|---|---|
| Verra | Berkeley Carbon Trading Project, VROD **registry files** (`Verra VCS Retirements` sheet). Retirements since 2023-01-01, only rows with a beneficiary or details (the ones we can attribute to a buyer) | `public/data/verra_retirements.json` (compact: rows + project lookup) |
| CAR | Same VROD registry file (`CAR Retirements` sheet), full history | `public/data/climate_action_reserve_retirements.json` |
| Plan Vivo | Scraped from the S&P Global / Markit public retirement report | `public/data/plan_vivo_retirements.json` |

Each file has a `metadata` block (source, date range, record count). The header shows it, so you can always see how fresh the data is.

The data is in `public/data/` and the app fetches each registry's file only when you click its tab, so it's not bundled into the JavaScript.

## Refreshing the data

Berkeley publishes a new VROD roughly every two months: https://gspp.berkeley.edu/berkeley-carbon-trading-project/offsets-database

```bash
pip install openpyxl requests beautifulsoup4

# 1. Verra + CAR: download "Raw registry files, vYYYY-MM" from the page above, then
python scripts/vrod_extract.py ~/Downloads/VROD-registry-files--YYYY-MM.xlsx /tmp/vrod
python scripts/compact_verra.py /tmp/vrod/verra_retirements.json public/data/verra_retirements.json
cp /tmp/vrod/climate_action_reserve_retirements.json public/data/

# 2. Plan Vivo (~350 pages, a few minutes)
python scripts/scrape_planvivo.py

# 3. Ship it
git add public/data && git commit -m "Refresh registry data" && git push
```

`vrod_extract.py --since YYYY-MM-DD` changes how far back Verra goes (default 2023-01-01).

## Local development

```bash
npm install
npm start      # http://localhost:3000
npm run build
```
