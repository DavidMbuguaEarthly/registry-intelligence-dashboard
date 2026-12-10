"""Scrape Plan Vivo retirements from the S&P Global (Markit) public registry.

usage: python scripts/scrape_planvivo.py            # writes public/data/plan_vivo_retirements.json

Pages through the public retirement report (15 rows per page) until a page
comes back empty (sorted by retirement date for stable paging), captures each row's serial number from the detail row that
follows it, de-duplicates on serial number and normalises dates to ISO.
"""
import json
import time
from datetime import datetime, timezone
from pathlib import Path

import requests
from bs4 import BeautifulSoup

BASE_URL = "https://mer.markit.com/br-reg/public/index.jsp"
PARAMS_BASE = {
    "entity": "retirement", "srd": "false", "name": "plan vivo",
    "standardId": "", "acronym": "", "additionalCertificationId": "",
    # Sort by retirement_date: sorting by account_name (mostly blank) gives
    # unstable paging, so rows get duplicated across pages and others skipped.
    "unitClass": "", "sort": "retirement_date", "dir": "ASC", "categoryId": "",
}
HEADERS = {
    "User-Agent": "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 "
                  "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
    "Referer": BASE_URL,
}
OUT = Path(__file__).resolve().parent.parent / "public" / "data" / "plan_vivo_retirements.json"
MAX_PAGES = 1000


def iso(d: str) -> str:
    try:
        return datetime.strptime(d.strip(), "%d %b %Y").strftime("%Y-%m-%d")
    except ValueError:
        return d.strip()


def parse_page(html: str) -> list[dict]:
    soup = BeautifulSoup(html, "html.parser")
    table = soup.find("table", {"class": "dataTable"}) or soup.find("table")
    out, last = [], None
    if not table:
        return out
    for tr in table.find_all("tr"):
        cells = [c.get_text(strip=True) for c in tr.find_all("td")]
        if not cells:
            continue
        if len(cells) >= 7:
            last = {
                "retirement_date": iso(cells[0]), "vintage": cells[1], "project": cells[2],
                "account": cells[3], "beneficial_owner": cells[4], "standard": cells[5],
                "project_type": cells[6],
                "retirement_quantity": cells[7] if len(cells) > 7 else "",
                "measurement": cells[8] if len(cells) > 8 else "",
                "type": cells[9] if len(cells) > 9 else "",
            }
            out.append(last)
        elif last is not None and cells[0].startswith("Serial No"):
            last["serial_number"] = cells[0].split(":", 1)[-1].strip()
    return out


def main():
    records = []
    session = requests.Session()
    for page in range(MAX_PAGES):
        for attempt in range(4):
            try:
                resp = session.get(BASE_URL, params={**PARAMS_BASE, "start": page * 15},
                                   headers=HEADERS, timeout=30)
                resp.raise_for_status()
                break
            except requests.RequestException as e:
                print(f"  page {page + 1}: {e} (retry {attempt + 1})")
                time.sleep(3 * (attempt + 1))
        else:
            raise SystemExit(f"Gave up on page {page + 1}")
        rows = parse_page(resp.text)
        if not rows:
            break
        records.extend(rows)
        print(f"  page {page + 1}: +{len(rows)} (total {len(records)})")
        time.sleep(0.5)

    seen, unique = set(), []
    for r in records:
        key = r.get("serial_number") or "|".join(
            [r["retirement_date"], r["account"], r["retirement_quantity"], r["project"]])
        if key not in seen:
            seen.add(key)
            unique.append(r)
    unique.sort(key=lambda r: r["retirement_date"], reverse=True)
    dates = [r["retirement_date"] for r in unique if r["retirement_date"][:1].isdigit()]
    meta = {
        "source": "Plan Vivo (S&P Global / Markit registry)",
        "data_source": "Scraped from mer.markit.com public retirement report",
        "scraped_at": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
        "total_records": len(unique),
        "earliest_retirement": min(dates), "latest_retirement": max(dates),
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps({"metadata": meta, "retirements": unique},
                              ensure_ascii=False, separators=(",", ":")))
    print(f"Saved {len(unique)} rows -> {OUT}\n{meta}")


if __name__ == "__main__":
    main()
