"""Compare the draft washers-by-establishment rows with the validated dataset.

Usage (from the scripts folder):
    py compare_washers.py [baths_long.csv] [washers_by_establishment.csv]
Defaults: ..\\data\\clean\\baths_long.csv and washers_by_establishment.csv

Writes:
    washers_mismatches.csv  rows present in both files with different values (should be empty)
    washers_new_rows.csv    rows in the draft that are not in baths_long.csv (candidates to merge after checking)
"""
import csv, sys, os

base = sys.argv[1] if len(sys.argv) > 1 else os.path.join("..", "data", "clean", "baths_long.csv")
draft = sys.argv[2] if len(sys.argv) > 2 else "washers_by_establishment.csv"

def year_of(date):
    return int(str(date).strip()[:4])

def load(path, series=None):
    out = {}
    with open(path, newline="", encoding="utf-8-sig") as fh:
        for r in csv.DictReader(fh):
            if series is not None and r["series"] not in series: continue
            out[(r["series"], r["facility"].strip(), year_of(r["date"]))] = (float(r["value"]), r)
    return out

new = load(draft)
SERIES = {k[0] for k in new}
old = load(base, SERIES)
both = sorted(set(old) & set(new))
mism = [(k, old[k][0], new[k][0]) for k in both if old[k][0] != new[k][0]]
only_new = sorted(set(new) - set(old))
only_old = sorted(set(old) - set(new))

print(f"series in the draft: {sorted(SERIES)}")
print(f"validated rows for these series: {len(old)}; draft rows: {len(new)}")
print(f"in both: {len(both)}; identical: {len(both) - len(mism)}; different: {len(mism)}")
for (ser, fac, y), a, b in mism:
    print(f"  DIFFERENT {y} {fac} [{ser}]: validated {a:,.0f}  draft {b:,.0f}")
yrs_new = sorted({k[2] for k in only_new})
print(f"draft rows not in the validated data: {len(only_new)} in years {yrs_new}")
yrs_old = sorted({k[2] for k in only_old})
print(f"validated rows not in the draft (years the draft did not accept): {len(only_old)} in years {yrs_old}")

with open("washers_mismatches.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(["series", "facility", "year", "validated", "draft"])
    for (ser, fac, y), a, b in mism: w.writerow([ser, fac, y, a, b])
with open("washers_new_rows.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.writer(fh); w.writerow(["facility", "date", "series", "value", "unit", "check_status", "source"])
    for k in only_new:
        r = new[k][1]
        w.writerow([r["facility"], r["date"], r["series"], r["value"], r["unit"], r["check_status"], r["source"]])
print("written: washers_mismatches.csv, washers_new_rows.csv")
