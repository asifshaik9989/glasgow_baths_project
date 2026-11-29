"""Discrepancy log: every figure that is printed with different values in different reports.

Usage (from the scripts folder; needs v1.txt..v6.txt, city_rows2.json, fin_rows.json and ..\\data\\clean\\baths_long_merged.csv):
    py make_discrepancy_log.py
Writes ..\\data\\clean\\discrepancy_log.csv

Rule applied (supervisor, 2025-10): where reports print different figures for the same year,
  - difference of 1% or less (relative to the latest report's figure): take the latest report's figure and record the correction;
  - larger difference: judgement needed (which figure is the printing error?), checked on the page scan; the record is kept.
'Latest report' = the report that is last in the volume/page order (citywide series: the largest report year).
'readings_for_*' = how many printed readings (tables) carry that value; a dataset value with 0 readings was corrected on the page scan.
A difference is expressed as (other - latest) / latest, using the largest such difference when a figure has several other readings.
Scope: citywide series (all years) and wash-house washers by establishment, 1900-1927 (volumes 1 to 3).
"""
import json, csv, collections, os, sys
import pandas as pd
import extract_washers as ew

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data", "clean", "baths_long_merged.csv")
OUT = os.path.join(HERE, "..", "data", "clean", "discrepancy_log.csv")
SERIES_MAP = {"Bathers": "Bathers (all establishments)", "Washers": "Washers (all wash-houses)",
              "Population": "Population (as printed in reports)", "Expenditure": "Total expenditure (GBP)",
              "Revenue": "Revenue (GBP)", "Deficit": "Deficit met from rates (GBP)",
              "Establishments": "Establishments (baths and wash-houses, yearly summary table)"}
data = pd.read_csv(DATA)
data["year"] = data["date"].str[:4].astype(int)
ds = {(r.series, r.facility, r.year): (r.value, r.check_status) for r in data.itertuples()}

def note(dval, latest, n_ds, n_latest, st, pct):
    """context for the decision; no figure is changed here"""
    if dval is None or latest is None or int(dval) == int(latest): return ""
    out = []
    if pct is not None and abs(pct) > 1 and n_ds is not None and n_latest is not None and n_ds >= 3 and n_latest <= 2:
        out.append(f"latest figure rests on {n_latest} reading(s) against {n_ds} for the dataset value: probably an extraction or printing error in the latest report, not a correction")
    if isinstance(st, str) and ("sum" in st.lower() or "scan" in st.lower()):
        out.append("dataset value was fixed by the sum check or on the page scan (see dataset_check_status)")
    return "; ".join(out)

def rule(pct, dval, latest, tie=False):
    """supervisor's rule, stated as the outcome for this figure"""
    if tie: return "Latest report prints two values: judgement needed"
    near = abs(pct) <= 1
    if dval is None:
        return ("Within 1%: latest figure applies" if near else "Over 1%: judgement needed") + "; year not yet in dataset"
    same = int(dval) == int(latest)
    if near and same: return "Within 1%: latest figure used; record as correction"
    if near: return "Within 1%: rule says use latest figure; dataset has a different value - decide and record"
    if same: return "Over 1%: judgement needed; dataset has the latest figure - confirm on scan"
    return "Over 1%: judgement needed; dataset differs from the latest report - confirm on scan"

rows = []
status = lambda key: (ds.get(key) or (None, ""))[1]
# ---------- citywide series (same collection logic as consensus_all.py) ----------
C = json.load(open(os.path.join(HERE, "city_rows2.json"))); F = json.load(open(os.path.join(HERE, "fin_rows.json")))
read = collections.defaultdict(lambda: collections.defaultdict(list))
for r in C:
    n = r["nums"]
    if r["kind"] == "bathers":
        if n and n[0] >= 100000: read["Bathers"][r["year"]].append((n[0], r["report"]))
        if len(n) > 1 and n[1] >= 100000: read["Population"][r["year"]].append((n[1], r["report"]))
    else:
        big = [i for i, x in enumerate(n) if x >= 10000]
        if big:
            i = big[0]; read["Washers"][r["year"]].append((n[i], r["report"]))
            if i + 1 < len(n) and n[i + 1] >= 100000: read["Population"][r["year"]].append((n[i + 1], r["report"]))
for r in F:
    if r.get("est") and r["year"] >= 1886: read["Establishments"][r["year"]].append((r["est"], r["report"]))
    if not r["ok"]: continue
    y = r["year"]
    read["Expenditure"][y].append((r["expenditure"], r["report"])); read["Revenue"][y].append((r["revenue"], r["report"]))
    read["Deficit"][y].append((r["deficit"], r["report"]))
    if "bathers" in r: read["Bathers"][y].append((r["bathers"], r["report"]))
    if "washers" in r: read["Washers"][y].append((r["washers"], r["report"]))
    if "population" in r: read["Population"][y].append((r["population"], r["report"]))
for s, by in read.items():
    for y, lst in sorted(by.items()):
        vals = collections.defaultdict(list)
        for v, rp in lst: vals[v].append(rp)
        if len(vals) < 2: continue
        last = max(rp for _, rp in lst)
        latest_vals = sorted({v for v, rp in lst if rp == last})
        latest = latest_vals[0] if len(latest_vals) == 1 else None
        key = (SERIES_MAP[s], "Citywide", y)
        d = ds.get(key); dval = d[0] if d else None
        others = {v: r_ for v, r_ in vals.items() if v != latest}
        pct = max(((v - latest) / latest * 100 for v in others), key=abs) if latest else None
        rows.append(dict(series=SERIES_MAP[s], facility="Citywide", year=y, value_in_dataset=dval,
            readings_for_dataset_value=None if dval is None else len(vals.get(int(dval), [])),
            latest_report=last, latest_value=latest if latest else "/".join(map(str, latest_vals)),
            readings_for_latest_value=len(vals[latest]) if latest else None,
            other_values="; ".join(f"{v:,} ({len(r_)} reading{'s' if len(r_)>1 else ''}, reports {min(r_)}-{max(r_)})" for v, r_ in sorted(others.items())),
            max_pct_diff=None if pct is None else round(pct, 4),
            dataset_equals_latest=None if (latest is None or dval is None) else int(dval) == latest,
            rule_outcome=rule(pct, dval, latest, tie=latest is None),
            dataset_check_status=status(key), source="city_rows2.json / fin_rows.json"))
        rows[-1]["note"] = note(dval, latest, rows[-1]["readings_for_dataset_value"], rows[-1]["readings_for_latest_value"], status(key), pct)

# ---------- washers by establishment (volumes 1-3) ----------
blocks = []
for n in "123":
    blocks += ew.blocks_from(open(os.path.join(HERE, f"v{n}.txt"), encoding="utf-8", errors="ignore").read(), n)
order = {id(b): i for i, b in enumerate(blocks)}            # document order = report order
by_year = collections.defaultdict(list)
for b in blocks:
    if b["year"]: by_year[b["year"]].append(b)
for y in sorted(by_year):
    bl = by_year[y]
    names = sorted({r["name"] for b in bl for r in b["rows"]})
    for nm in names:
        rd = [(order[id(b)], b, ew.value(r["raw"])) for b in bl for r in b["rows"] if r["name"] == nm]
        if len({v for _, _, v in rd}) < 2: continue
        rd.sort(key=lambda t: t[0])
        lb = rd[-1][1]; latest = rd[-1][2]
        others = [(v, f"vol {b['vol']} pdf p{b['page']}") for _, b, v in rd[:-1] if v != latest]
        pct = max(((v - latest) / latest * 100 for v, _ in others), key=abs)
        key = ("Washers (wash-house)", nm, y)
        d = ds.get(key); dval = d[0] if d else None
        rows.append(dict(series="Washers (wash-house)", facility=nm, year=y, value_in_dataset=dval,
            readings_for_dataset_value=None if dval is None else sum(1 for _, _, v in rd if v == int(dval)),
            latest_report=f"vol {lb['vol']} pdf p{lb['page']}", latest_value=latest,
            readings_for_latest_value=sum(1 for _, _, v in rd if v == latest),
            other_values="; ".join(f"{v:,} ({src})" for v, src in others), max_pct_diff=round(pct, 4),
            dataset_equals_latest=None if dval is None else int(dval) == latest,
            rule_outcome=rule(pct, dval, latest), dataset_check_status=status(key),
            source="v1-v3.txt (extract_washers.blocks_from)"))
        rows[-1]["note"] = note(dval, latest, rows[-1]["readings_for_dataset_value"], rows[-1]["readings_for_latest_value"], status(key), pct)
        lb_vals = {r["name"]: ew.value(r["raw"]) for r in lb["rows"]}
        mix = [(v, n2) for v, _ in others for n2, v2 in lb_vals.items() if n2 != nm and v2 == v]
        if mix:
            extra = "; ".join(f"the earlier value {v:,} equals the latest table's value for {n2}: possible row mix-up" for v, n2 in mix)
            rows[-1]["note"] = (rows[-1]["note"] + "; " if rows[-1]["note"] else "") + extra
cols = ["series","facility","year","value_in_dataset","readings_for_dataset_value","latest_report","latest_value","readings_for_latest_value","other_values","max_pct_diff","dataset_equals_latest","rule_outcome","dataset_check_status","note","source"]
pd.DataFrame(rows, columns=cols).to_csv(OUT, index=False, encoding="utf-8-sig")
print("rows written:", len(rows), "->", os.path.normpath(OUT))
