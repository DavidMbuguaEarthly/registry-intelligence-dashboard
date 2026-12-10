"""Extract Verra + CAR retirements from a Berkeley VROD registry-files workbook
into the JSON the dashboard loads. Handles both the old (pre-2026, 'Verra VCUs')
and new (S&P-era, 'Verra VCS Retirements') sheet layouts.

usage: python vrod_extract.py VROD-registry-files--YYYY-MM.xlsx OUTDIR [--since 2023-01-01]
"""
import sys, json, os, openpyxl, argparse
ap = argparse.ArgumentParser(); ap.add_argument("src"); ap.add_argument("outdir")
ap.add_argument("--since", default="2023-01-01", help="keep Verra retirements on/after this date")
a = ap.parse_args()
wb = openpyxl.load_workbook(a.src, read_only=True)

def rows(name):
    it = wb[name].iter_rows(values_only=True)
    hdr = [str(h).strip() if h is not None else None for h in next(it)]
    for r in it:
        if r is None or all(v is None for v in r): continue
        yield dict(zip(hdr, r))

def S(v):
    if v is None: return ""
    s = str(v).strip()
    return "" if s in ("None", "nan", "N/A") else s
def D(v): return S(v)[:10]
def first(r, *keys):
    for k in keys:
        if k in r and S(r[k]): return r[k]
    return None
def num(v):
    try: return int(float(str(v).replace(",", "")))
    except Exception: return 0

verra = []
if "Verra VCS Retirements" in wb.sheetnames:
    for r in rows("Verra VCS Retirements"):
        d = D(r.get("Retirement Date"))
        if not d or d < a.since: continue
        verra.append({
            "retirement_date": d,
            "retirement_beneficiary": S(r.get("Beneficial Owner")),
            "retirement_reason": S(r.get("Retirement Reason")),
            "retirement_details": S(r.get("Retirement Reason Details")),
            "project_id": S(r.get("Project ID")), "project_name": S(r.get("Project Name")),
            "project_type": S(r.get("Sectoral Scope")), "country": S(r.get("Country")),
            "methodology": S(r.get("Methodology")), "vintage": S(r.get("Vintage")),
            "quantity": num(r.get("Retirement QTY")),
        })
else:  # legacy layout
    for r in rows("Verra VCUs"):
        d = D(r.get("Retirement/Cancellation Date"))
        if not d or d < a.since: continue
        verra.append({
            "retirement_date": d,
            "retirement_beneficiary": S(r.get("Retirement Beneficiary")),
            "retirement_reason": S(r.get("Retirement Reason")),
            "retirement_details": S(r.get("Retirement Details")),
            "project_id": S(r.get("ID")), "project_name": S(r.get("Name")),
            "project_type": S(r.get("Project Type")), "country": S(r.get("Country/Area")),
            "methodology": S(r.get("Methodology")), "vintage": D(r.get("Vintage Start"))[:4],
            "quantity": num(r.get("Quantity Issued")),
        })
verra.sort(key=lambda x: x["retirement_date"], reverse=True)

car = []
for r in rows("CAR Retirements"):
    car.append({
        "vintage_year": S(r.get("Vintage")), "serial_numbers": S(r.get("Offset Credit Serial Numbers")),
        "quantity_tonnes": num(r.get("Quantity of Offset Credits")),
        "retirement_date": D(r.get("Status Effective")),
        "project_id": S(r.get("Project ID")), "project_name": S(r.get("Project Name")),
        "project_type": S(r.get("Project Type")), "reduction_removal": S(r.get("Reduction/Removal")),
        "protocol_version": S(first(r, "Protocol and Version", "Protocol Version")),
        "project_location": S(r.get("Project Site Location")), "project_state": S(r.get("Project Site State")),
        "project_country": S(r.get("Project Site Country")), "account_holder": S(r.get("Account Holder")),
        "retirement_reason": S(r.get("Retirement Reason")), "retirement_details": S(r.get("Retirement Reason Details")),
    })
car.sort(key=lambda x: x["retirement_date"], reverse=True)

version = os.path.basename(a.src).split("--")[-1].replace(".xlsx", "")
def meta(recs, name):
    ds = [x["retirement_date"] for x in recs if x["retirement_date"]]
    return {"source": name, "data_source": f"Berkeley Carbon Trading Project VROD registry files {version}",
            "total_records": len(recs), "earliest_retirement": min(ds), "latest_retirement": max(ds)}
os.makedirs(a.outdir, exist_ok=True)
json.dump({"metadata": meta(verra, "Verra Registry") | {"since": a.since}, "retirements": verra},
          open(f"{a.outdir}/verra_retirements.json", "w"), separators=(",", ":"), ensure_ascii=False)
json.dump({"metadata": meta(car, "Climate Action Reserve Registry"), "retirements": car},
          open(f"{a.outdir}/climate_action_reserve_retirements.json", "w"), separators=(",", ":"), ensure_ascii=False)
print("verra", meta(verra, "Verra")); print("car", meta(car, "CAR"))
