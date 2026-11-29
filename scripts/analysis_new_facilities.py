"""New wash-houses: do they add attendances or take them from existing wash-houses? (descriptive)

Usage (from the scripts folder):  py analysis_new_facilities.py
Input : ..\\data\\clean\\baths_long_merged.csv ('Washers (wash-house)' by establishment, 'Washers by machine (wash-house)')
Output: ..\\results\\new_facilities.csv
A new establishment is one whose first year in the dataset (year ended 31 May) is after 1901; this can be a year after the opening year printed in the reports (the establishments open in 1900-1901 are the base set).
Establishments first appearing in the same year are grouped. For each first year t (previous year t-1 must be present):
  new_washers_t        washers (stalls, plus machine washing where printed) at the new establishments in year t
  others_change_t      change in the combined washers of all established establishments between t-1 and t
  displacement_share   others_change_t / new_washers_t  (negative = existing wash-houses lost attendances, -1 = all of the new
                       washers came from existing wash-houses)
The same is repeated one year later (t+1 against t-1, using the new establishments' washers in t+1) because the opening year may be a
part year. Established establishments = all establishments with data in both compared years that were not new in t.
Caution: other things change at the same time (wars, 1913 boundary change, trend), so this is not a causal estimate.
"""
import os
import numpy as np, pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "..", "results"); os.makedirs(RES, exist_ok=True)
d = pd.read_csv(os.path.join(HERE, "..", "data", "clean", "baths_long_merged.csv")); d["year"] = d["date"].str[:4].astype(int)
w = d[(d.series.isin(["Washers (wash-house)", "Washers by machine (wash-house)"])) & (d.facility != "Citywide")]
tot = w.groupby(["facility", "year"])["value"].sum().unstack("year")             # stalls plus machine washing
first = tot.apply(lambda r: r.dropna().index.min(), axis=1)
new = first[first > 1901]; years = sorted(new.unique())
rows = []
for t in years:
    fac = list(new[new == t].index); base_set = [f for f in tot.index if first[f] < t]
    for lag in (0, 1):
        a, b = t - 1, t + lag
        if a not in tot.columns or b not in tot.columns or pd.isna(tot.loc[base_set, a]).all(): continue
        ok = [f for f in base_set if pd.notna(tot.at[f, a]) and pd.notna(tot.at[f, b])]
        if not ok or any(pd.isna(tot.at[f, b]) for f in fac): continue
        nw = float(tot.loc[fac, b].sum()); oc = float(tot.loc[ok, b].sum() - tot.loc[ok, a].sum())
        rows.append(dict(first_year_in_data=t, new_establishments=", ".join(fac), compare=f"{a} to {b}", n_established=len(ok),
                         new_washers=int(nw), others_change=int(oc), others_change_pct=round(100 * oc / tot.loc[ok, a].sum(), 1),
                         displacement_share=round(oc / nw, 2)))
R = pd.DataFrame(rows); R.to_csv(os.path.join(RES, "new_facilities.csv"), index=False)
pd.set_option("display.width", 220); print(R.to_string(index=False))

# ---- Distance from each new establishment to the existing ones (needs coordinates in ..\data\clean\establishment_locations.csv) ----
# For each group of new establishments (all of which must have coordinates) and each comparison above: for every existing establishment with coordinates and data in both years,
# distance_km = distance to the nearest new establishment of the group; change_pct = its own % change in washers; relative_change_pct = change_pct minus the median
# % change of all established establishments in that comparison. If new wash-houses take attendances from nearby ones, relative change rises with distance (positive rho).
# The comparisons overlap (lag 0 and 1) and share establishments, so the pooled rho is a guide only.
from scipy import stats
LOC = os.path.join(HERE, "..", "data", "clean", "establishment_locations.csv")
if os.path.exists(LOC):
    L = pd.read_csv(LOC).dropna(subset=["lat", "lon"]).set_index("facility")
    def hav(p, q):
        la1, lo1, la2, lo2 = map(np.radians, (p.lat, p.lon, q.lat, q.lon))
        h = np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin((lo2 - lo1) / 2) ** 2
        return 2 * 6371.0 * float(np.arcsin(np.sqrt(h)))
    D = []
    skipped = []
    for t in years:
        fac = list(new[new == t].index)
        if not all(f in L.index for f in fac): skipped.append(f"{t}: {', '.join(fac)}"); continue
        base_set = [f for f in tot.index if first[f] < t]
        for lag in (0, 1):
            a, b = t - 1, t + lag
            if a not in tot.columns or b not in tot.columns: continue
            okall = [f for f in base_set if pd.notna(tot.at[f, a]) and pd.notna(tot.at[f, b])]
            if not okall or any(pd.isna(tot.at[f, b]) for f in fac): continue
            chg = {f: 100 * (tot.at[f, b] / tot.at[f, a] - 1) for f in okall}; med = float(np.median(list(chg.values())))
            for f in okall:
                if f in L.index: D.append(dict(first_year_in_data=t, new_establishments=", ".join(fac), compare=f"{a} to {b}", existing=f, distance_km=round(min(hav(L.loc[f], L.loc[g]) for g in fac), 3),
                                               change_pct=round(chg[f], 2), relative_change_pct=round(chg[f] - med, 2)))
    DD = pd.DataFrame(D); DD.to_csv(os.path.join(RES, "new_facilities_distance.csv"), index=False)
    print("\nDistance to the nearest new establishment: groups skipped because a new establishment has no coordinates:", "; ".join(skipped) or "none")
    if len(DD) >= 5:
        rho, p = stats.spearmanr(DD.distance_km, DD.relative_change_pct)
        print(f"rows: {len(DD)} from {DD.groupby(['first_year_in_data', 'compare']).ngroups} comparisons; pooled Spearman rho (distance, relative change) = {rho:.3f}, p = {p:.3f}")
    else: print("too few rows with coordinates for a correlation:", len(DD))
else: print("no establishment_locations.csv: distance analysis skipped")
