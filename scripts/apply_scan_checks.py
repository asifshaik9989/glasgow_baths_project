"""Record values read by eye on the page scans: scan_checks.csv -> baths_long_merged.csv (same folder).

Usage (from the scripts folder, after merge_washers.py):  py apply_scan_checks.py
For each row of scan_checks.csv (series, facility, year, scan_value, scan_source, mode, note) the matching row of
baths_long_merged.csv is found. If the dataset value equals the scan value, check_status is extended (mode 'append')
or replaced (mode 'replace') with the note. If the values differ, the value is replaced by the scan value and
check_status says so. The script can be run repeatedly: a note already recorded is not added twice.
"""
import os, csv
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
PATH = os.path.join(HERE, "baths_long_merged.csv")
m = pd.read_csv(PATH, dtype=str, keep_default_na=False)
changed = corrected = missing = 0
with open(os.path.join(HERE, "scan_checks.csv"), encoding="utf-8") as fh:
    for r in csv.DictReader(fh):
        sel = (m["series"] == r["series"]) & (m["facility"] == r["facility"]) & (m["date"].str[:4] == r["year"])
        if sel.sum() != 1:
            print("no single matching row:", r["series"], r["facility"], r["year"], "matches:", int(sel.sum())); missing += 1; continue
        i = m.index[sel][0]
        if int(float(m.at[i, "value"])) != int(r["scan_value"]):
            m.at[i, "check_status"] = (f"corrected on the page scan ({r['scan_source']}): the extracted value {m.at[i, 'value']} "
                                       f"was replaced by the scan value {r['scan_value']}")
            m.at[i, "value"] = r["scan_value"]; corrected += 1; continue
        old = m.at[i, "check_status"]
        if r["note"] in old: continue
        m.at[i, "check_status"] = r["note"] if r["mode"] == "replace" else (old + "; " + r["note"] if old else r["note"])
        changed += 1
m.to_csv(PATH, index=False)
print(f"rows updated: {changed}; values corrected: {corrected}; rows not found: {missing}")
