"""Year-to-year variation of wash-house washers by establishment: correlations between establishments and with the citywide total.

Usage (from the scripts folder):
    py washers_correlation.py [--start 1900] [--end 1928] [--min-overlap 10]
Input : ..\\data\\clean\\baths_long_merged.csv  (series 'Washers (wash-house)' by establishment; 'Washers (all wash-houses)' citywide)
        ..\\data\\clean\\establishment_locations.csv  OPTIONAL, columns: facility, lat, lon (decimal degrees) -> distance analysis
Output: ..\\results\\washers_log_changes.csv        year-to-year log change per establishment and citywide
        ..\\results\\washers_corr_pairs.csv         Pearson r between every pair of establishments (n = common years of change), and the partial r controlling for the citywide change
        ..\\results\\washers_corr_matrix.csv, washers_corr_heatmap.png
        ..\\results\\washers_corr_citywide.csv      each establishment against the citywide total (all years, and excluding 1913)
        ..\\results\\washers_corr_distance.csv      only if establishment_locations.csv exists
Method: change = ln(value in year t / value in year t-1), computed only for consecutive years (a missing year breaks the chain,
        so no change is calculated across a gap). Pairs need at least --min-overlap common years of change.
        p-values are two-sided Pearson tests and are NOT adjusted for the many pairs tested.
Caution: the citywide total includes the establishment being compared, and it jumps in 1913 when the city boundary changed
        (Govan joined), so the citywide correlation is also given excluding 1913.
"""
import os, argparse, itertools
import numpy as np, pandas as pd
from scipy import stats
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ap = argparse.ArgumentParser()
ap.add_argument("--start", type=int, default=1900); ap.add_argument("--end", type=int, default=1928)
ap.add_argument("--min-overlap", type=int, default=10)
a = ap.parse_args()
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "..", "data", "clean", "baths_long_merged.csv")
LOC = os.path.join(HERE, "..", "data", "clean", "establishment_locations.csv")
RES = os.path.join(HERE, "..", "results"); os.makedirs(RES, exist_ok=True)

d = pd.read_csv(DATA); d["year"] = d["date"].str[:4].astype(int)
years = list(range(a.start, a.end + 1))
fac = (d[d.series == "Washers (wash-house)"].pivot(index="year", columns="facility", values="value").reindex(years))
city = d[(d.series == "Washers (all wash-houses)") & (d.facility == "Citywide")].set_index("year")["value"].reindex(years)
fac = fac.dropna(axis=1, how="all")
chg = np.log(fac.astype(float)).diff()            # NaN wherever the previous calendar year is missing
cchg = np.log(city.astype(float)).diff()
out = chg.copy(); out["Citywide"] = cchg; out.index.name = "year"
out.round(5).to_csv(os.path.join(RES, "washers_log_changes.csv"))

def pear(x, y, mask=None):
    ok = x.notna() & y.notna()
    if mask is not None: ok &= mask
    n = int(ok.sum())
    if n < a.min_overlap or x[ok].std() == 0 or y[ok].std() == 0: return n, np.nan, np.nan
    r, p = stats.pearsonr(x[ok], y[ok]); return n, r, p

names = sorted(chg.columns)
pairs = []
def partial(x, y, z):
    """Partial correlation of x and y controlling for z (the citywide change), on the years where all three exist; p-value with n-3 degrees of freedom."""
    ok = x.notna() & y.notna() & z.notna(); n = int(ok.sum())
    if n < a.min_overlap or min(x[ok].std(), y[ok].std(), z[ok].std()) == 0: return n, np.nan, np.nan
    rxy, rxz, ryz = np.corrcoef(x[ok], y[ok])[0, 1], np.corrcoef(x[ok], z[ok])[0, 1], np.corrcoef(y[ok], z[ok])[0, 1]
    den = np.sqrt((1 - rxz ** 2) * (1 - ryz ** 2))
    if den == 0: return n, np.nan, np.nan
    r = (rxy - rxz * ryz) / den; t = r * np.sqrt((n - 3) / (1 - r ** 2)); return n, r, 2 * stats.t.sf(abs(t), n - 3)

for f, g in itertools.combinations(names, 2):
    n, r, p = pear(chg[f], chg[g]); n3, rp, pp = partial(chg[f], chg[g], cchg)
    pairs.append(dict(facility_a=f, facility_b=g, n_common_changes=n, r=r, p=p, n_partial=n3, r_partial=rp, p_partial=pp))
P = pd.DataFrame(pairs); P.round({"r": 4, "p": 4, "r_partial": 4, "p_partial": 4}).to_csv(os.path.join(RES, "washers_corr_pairs.csv"), index=False)
M = pd.DataFrame(np.nan, index=names, columns=names)
for _, t in P.iterrows(): M.loc[t.facility_a, t.facility_b] = M.loc[t.facility_b, t.facility_a] = t.r
for f in names: M.loc[f, f] = 1.0
M.round(4).to_csv(os.path.join(RES, "washers_corr_matrix.csv"))

A = M.values.astype(float).copy(); np.fill_diagonal(A, np.nan)   # the diagonal (r = 1 by definition) is shown as a dash
fig, ax = plt.subplots(figsize=(7.4, 6.6)); im = ax.imshow(A, vmin=-1, vmax=1, cmap="Greys")   # greyscale: white = -1, black = +1; no colour coding
for i in range(len(names)):
    for j in range(len(names)):
        v = A[i, j]
        if i == j: ax.text(j, i, "-", ha="center", va="center", fontsize=6, color="0.4")
        elif not np.isnan(v):
            lab = f"{v:.2f}"; lab = "0.00" if lab == "-0.00" else lab.replace("-", "\u2212")
            ax.text(j, i, lab, ha="center", va="center", fontsize=5.2, color=("white" if v > 0.25 else "black"))
ax.set_xticks(range(len(names))); ax.set_xticklabels(names, rotation=90, fontsize=7); ax.set_yticks(range(len(names))); ax.set_yticklabels(names, fontsize=7)
fig.colorbar(im, label="Pearson r of year-to-year log changes"); ax.set_title(f"Washers by establishment, {a.start}-{a.end} (blank = fewer than {a.min_overlap} common years; - = same wash-house)", fontsize=8)
fig.tight_layout(); fig.savefig(os.path.join(RES, "washers_corr_heatmap.png"), dpi=150); plt.close(fig)

rows = []
for f in names:
    n, r, p = pear(chg[f], cchg); n2, r2, p2 = pear(chg[f], cchg, mask=pd.Series(chg.index != 1913, index=chg.index))
    rows.append(dict(facility=f, n_changes=n, r_citywide=r, p=p, n_excl_1913=n2, r_excl_1913=r2, p_excl_1913=p2))
pd.DataFrame(rows).round(4).to_csv(os.path.join(RES, "washers_corr_citywide.csv"), index=False)

print(f"establishments: {len(names)}; years {a.start}-{a.end}; pairs with n >= {a.min_overlap}: {int(P.r.notna().sum())} of {len(P)}")
print(f"median r between establishments: {P.r.median():.3f}; median partial r (citywide change removed): {P.r_partial.median():.3f}")
print(pd.DataFrame(rows).round(3).to_string(index=False))

if os.path.exists(LOC):
    L = pd.read_csv(LOC).set_index("facility")
    def hav(p, q):
        la1, lo1, la2, lo2 = map(np.radians, (p.lat, p.lon, q.lat, q.lon))
        h = np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin((lo2 - lo1) / 2) ** 2
        return 2 * 6371.0 * np.arcsin(np.sqrt(h))
    P["distance_km"] = [hav(L.loc[f], L.loc[g]) if f in L.index and g in L.index else np.nan for f, g in zip(P.facility_a, P.facility_b)]
    Q = P.dropna(subset=["r", "distance_km"])
    rho, p = stats.spearmanr(Q.distance_km, Q.r)
    near = Q.distance_km <= Q.distance_km.median()
    summ = dict(pairs_used=len(Q), spearman_rho_r_vs_distance=rho, p=p, mean_r_nearer_half=Q.r[near].mean(), mean_r_farther_half=Q.r[~near].mean())
    P.round({"r": 4, "p": 4, "r_partial": 4, "p_partial": 4, "distance_km": 3}).to_csv(os.path.join(RES, "washers_corr_distance.csv"), index=False)
    print("distance analysis:", {k: round(v, 4) if isinstance(v, float) else v for k, v in summ.items()})
    Q2 = P.dropna(subset=["r_partial", "distance_km"]); rho2, p2_ = stats.spearmanr(Q2.distance_km, Q2.r_partial); near2 = Q2.distance_km <= Q2.distance_km.median()
    print("distance analysis, citywide change removed (partial r):", dict(pairs_used=len(Q2), spearman_rho=round(float(rho2), 4), p=round(float(p2_), 4),
          mean_r_nearer_half=round(float(Q2.r_partial[near2].mean()), 4), mean_r_farther_half=round(float(Q2.r_partial[~near2].mean()), 4)))
else:
    print("no establishment_locations.csv: distance analysis skipped (columns needed: facility, lat, lon)")
