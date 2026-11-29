"""Merge the checked new washer rows into a COPY of baths_long.csv (the original is never overwritten).

Usage (from the scripts folder), after running compare_washers.py and checking washers_new_rows.csv:
    py merge_washers.py [baths_long.csv] [washers_new_rows.csv] [data_exceptions.csv]
Defaults: ..\\data\\clean\\baths_long.csv, washers_new_rows.csv, ..\\data\\clean\\data_exceptions.csv

Writes in the current folder:
    baths_long_merged.csv        baths_long.csv plus the new rows (unit and date style copied from the existing wash-house rows)
    data_exceptions_updated.csv  data_exceptions.csv without the years that are now in the dataset
Then: check both files, copy them into data/clean/ under the original names, and run test_app.R.
"""
import csv, sys, os, re, collections

SERIES = "Washers (wash-house)"
base = sys.argv[1] if len(sys.argv) > 1 else os.path.join("..", "data", "clean", "baths_long.csv")
new_path = sys.argv[2] if len(sys.argv) > 2 else "washers_new_rows.csv"
exc_path = sys.argv[3] if len(sys.argv) > 3 else os.path.join("..", "data", "clean", "data_exceptions.csv")

def read(path):
    with open(path, newline="", encoding="utf-8-sig") as fh:
        rd = csv.DictReader(fh)
        return rd.fieldnames, list(rd)

fields, old = read(base)
if len(old) < 1000:
    sys.exit(f"STOP: {base} has only {len(old)} rows. The validated dataset has 1,029 rows or more; the automatic rebuild has 939 and lacks "
             "the values checked by hand on the page scans. Restore the validated baths_long.csv in data/clean first (RUN_STEPS, section G).")
_, new = read(new_path)
wash = [r for r in old if r["series"] == SERIES]
if not wash: sys.exit("No existing '%s' rows to copy the unit and date style from." % SERIES)
new_series = {r["series"] for r in new}

unit = collections.Counter(r.get("unit", "") for r in wash).most_common(1)[0][0]
suffixes = collections.Counter(r["date"][4:] for r in wash if re.match(r"^\d{4}-\d{2}-\d{2}$", r["date"]))
suffix = suffixes.most_common(1)[0][0] if suffixes else None
have = {(r["series"], r["facility"].strip(), r["date"][:4]) for r in old if r["series"] in new_series}

added, skipped, years = [], [], set()
for r in new:
    y = r["date"][:4]
    if (r["series"], r["facility"].strip(), y) in have:
        skipped.append((r["series"], r["facility"], y)); continue
    row = {k: r.get(k, "") for k in fields}
    if suffix: row["date"] = y + suffix
    if "unit" in row: row["unit"] = unit
    added.append(row); years.add(int(y))

with open("baths_long_merged.csv", "w", newline="", encoding="utf-8") as fh:
    w = csv.DictWriter(fh, fieldnames=fields); w.writeheader(); w.writerows(old + added)
print(f"baths_long.csv: {len(old)} rows; added {len(added)} rows for years {sorted(years)}; skipped {len(skipped)} already present")
print("added by series:", dict(collections.Counter(r["series"] for r in added)))
print(f"date style copied: year{suffix}; unit copied: {unit!r}")

if os.path.exists(exc_path):
    ef, exc = read(exc_path)
    keep = [r for r in exc if not (r.get("series") == SERIES and str(r.get("year", "")).strip().isdigit() and int(r["year"]) in years)]
    with open("data_exceptions_updated.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.DictWriter(fh, fieldnames=ef); w.writeheader(); w.writerows(keep)
    print(f"data_exceptions.csv: {len(exc)} rows -> {len(keep)} rows (removed years now in the dataset: {sorted(years)})")
else:
    print("data_exceptions.csv not found; skipped")
print("written: baths_long_merged.csv, data_exceptions_updated.csv")
