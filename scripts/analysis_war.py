"""War-time effects on citywide attendances (descriptive).

Usage (from the scripts folder):  py analysis_war.py
Input : ..\\data\\clean\\baths_long_merged.csv (citywide 'Bathers (all establishments)', 'Washers (all wash-houses)' and the count of establishments)
Output: ..\\results\\war_effects.csv        value, % of the pre-war baseline and year-on-year log change for each war and post-war year
        ..\\results\\war_summary.csv        mean log change in war years against the non-war years (z-score), the end-of-war level and the lowest war year
Years are years ended 31 May. Pre-war baselines: 1914 (the war began in August 1914) and 1939 (it began in September 1939).
War years: 1915-1919 and 1940-1945; post-war years: 1920-1922 and 1946-1948 (the wars ended in November 1918 and August 1945).
Non-war years for the comparison: all years 1887-1961 except 1913 (boundary change), 1914-1922 and 1939-1948, and any year whose
previous year is missing (washers 1956 is not published, so 1956 and 1957 have no change).
The z-score = (mean war-year change - mean non-war change) / standard deviation of the non-war changes: a descriptive guide, not a test.
"""
import os
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "..", "results"); os.makedirs(RES, exist_ok=True)
d = pd.read_csv(os.path.join(HERE, "..", "data", "clean", "baths_long_merged.csv")); d["year"] = d["date"].str[:4].astype(int)
SER = {"Bathers": "Bathers (all establishments)", "Washers": "Washers (all wash-houses)",
       "Establishments": "Establishments (baths and wash-houses, yearly summary table)"}   # the last is a count of establishments (closures), not attendances
WARS = {"First World War": dict(base=1914, war=range(1915, 1920), post=range(1920, 1923)),
        "Second World War": dict(base=1939, war=range(1940, 1946), post=range(1946, 1949))}
EXCLUDE = {1913} | set(range(1914, 1923)) | set(range(1939, 1949))
rows, summ = [], []
for name, s in SER.items():
    y = d[(d.series == s) & (d.facility == "Citywide")].set_index("year")["value"].astype(float).sort_index()
    full = y.reindex(range(int(y.index.min()), int(y.index.max()) + 1))
    lc = np.log(full).diff()                                  # NaN where the previous year is missing
    non = lc[[k for k in lc.index if k not in EXCLUDE]].dropna()
    for w, p in WARS.items():
        for yr in [p["base"], *p["war"], *p["post"]]:
            phase = "pre-war baseline" if yr == p["base"] else ("war" if yr in p["war"] else "post-war")
            rows.append(dict(series=name, war=w, year=yr, phase=phase, value=full.get(yr), pct_of_baseline=round(100 * full.get(yr) / full[p["base"]], 1),
                             log_change=None if pd.isna(lc.get(yr)) else round(lc.get(yr), 4)))
        wy = lc[list(p["war"])].dropna()
        summ.append(dict(series=name, war=w, war_years=f"{min(p['war'])}-{max(p['war'])}", n_war_years=len(wy), mean_log_change_war=round(wy.mean(), 4),
                         mean_log_change_non_war=round(non.mean(), 4), sd_non_war=round(non.std(), 4), n_non_war=len(non),
                         z=round((wy.mean() - non.mean()) / non.std(), 2),
                         level_end_of_war_vs_baseline_pct=round(100 * (full[max(p["war"])] / full[p["base"]] - 1), 1),
                         lowest_war_year=int((full[list(p["war"])] / full[p["base"]]).idxmin()),
                         lowest_pct_of_baseline=round(100 * float((full[list(p["war"])] / full[p["base"]]).min()), 1)))
pd.DataFrame(rows).to_csv(os.path.join(RES, "war_effects.csv"), index=False)
S = pd.DataFrame(summ); S.to_csv(os.path.join(RES, "war_summary.csv"), index=False)
print(S.to_string(index=False))
