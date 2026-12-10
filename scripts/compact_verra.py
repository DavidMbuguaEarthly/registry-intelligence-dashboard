"""Turn the extractor's Verra JSON into the compact form the app fetches:
rows as arrays + a project lookup. Drops rows with no beneficiary and no
details (the dashboard can't attribute those to a buyer anyway)."""
import json, sys
src, dst = sys.argv[1], sys.argv[2]
d = json.load(open(src))
projects, rows = {}, []
FIELDS = ["retirement_date", "retirement_beneficiary", "retirement_reason", "retirement_details", "project_id", "vintage", "quantity"]
for r in d["retirements"]:
    if not (r["retirement_beneficiary"] or r["retirement_details"]): continue
    projects.setdefault(r["project_id"], [r["project_name"], r["project_type"], r["country"], r["methodology"]])
    rows.append([r[f] for f in FIELDS])
meta = d["metadata"] | {"rows_with_buyer_info": len(rows)}
json.dump({"metadata": meta, "fields": FIELDS, "project_fields": ["project_name", "project_type", "country", "methodology"],
           "projects": projects, "rows": rows}, open(dst, "w"), separators=(",", ":"), ensure_ascii=False)
print(meta)
