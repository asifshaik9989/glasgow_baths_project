"""Priority analyses for the supervisor meeting: targets 1 (war), 2 (weather), 6 (cost per attendance) and 5 (distance).

Usage (from the scripts folder):  py analysis_priority.py        Needs: pandas, numpy, scipy, matplotlib; run analysis_new_facilities.py and washers_correlation.py first (target 5 reads their outputs).
Input : ..\\data\\clean\\baths_long_merged.csv, ..\\data\\clean\\establishment_locations.csv, ..\\results\\washers_corr_distance.csv, ..\\results\\new_facilities_distance.csv
Output: ..\\results\\priority_t1_war.csv, priority_t2_weather.csv, priority_t2_pond.csv, priority_t6_cost_summary.csv, priority_t6_cost.png, priority_t1_war.png,
        priority_t5_mantel.csv, priority_t5_displacement.csv, priority_t5_openings_baseline.csv, priority_t5_distance.png
Years are years ended 31 May. Random permutations use a fixed seed (20261102), so the numbers are reproducible.
"""
import os, itertools
import numpy as np, pandas as pd
from scipy import stats
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
H = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(H, "..", "results"); CL = os.path.join(H, "..", "data", "clean")
d = pd.read_csv(os.path.join(CL, "baths_long_merged.csv")); d["year"] = d["date"].str[:4].astype(int)
def ser(n, f="Citywide"): return d[(d.series == n) & (d.facility == f)].set_index("year")["value"].astype(float).sort_index()
def dl(s): return np.log(s.reindex(range(int(s.index.min()), int(s.index.max()) + 1))).diff()
def dd(s): return s.reindex(range(int(s.index.min()), int(s.index.max()) + 1)).diff()
B, W = ser("Bathers (all establishments)"), ser("Washers (all wash-houses)")
T, TS, TW = (ser("Mean air temperature, Scotland West (degrees C)"), ser("Mean air temperature, Scotland West, summer June to August (degrees C)"),
             ser("Mean air temperature, Scotland West, winter December to February (degrees C)"))
WAR = set(range(1915, 1920)) | set(range(1940, 1946))
rng = np.random.default_rng(20261102)

def ols(y, X, names):
    """OLS with HC1 robust standard errors; returns a dict per regressor (95% CI from the t distribution with n-k df)."""
    X = np.column_stack([np.ones(len(y)), X]); b = np.linalg.lstsq(X, y, rcond=None)[0]; e = y - X @ b; n, k = X.shape
    XtXi = np.linalg.inv(X.T @ X); V = XtXi @ (X.T * e ** 2) @ X @ XtXi * n / (n - k); se = np.sqrt(np.diag(V)); tc = stats.t.ppf(0.975, n - k)
    p = 2 * stats.t.sf(abs(b / se), n - k)
    return {nm: dict(coef=b[i + 1], se=se[i + 1], lo=b[i + 1] - tc * se[i + 1], hi=b[i + 1] + tc * se[i + 1], p=p[i + 1]) for i, nm in enumerate(names)}, n

# ---------------------------------------------------------------- TARGET 1: war
rows = []
for nm, s, base_y, war in (("Bathers", B, 1939, range(1940, 1946)), ("Washers", W, 1939, range(1940, 1946)), ("Bathers", B, 1914, range(1915, 1920)), ("Washers", W, 1914, range(1915, 1920))):
    wname = "WWII" if base_y == 1939 else "WWI"
    b1 = s[base_y]; b4 = s.loc[base_y - 3:base_y].mean()
    path = (s.loc[list(war)] / b1 * 100).round(1)
    rec = [y for y in range(base_y + 1, 1962) if s.get(y, np.nan) >= b1]
    rows.append(dict(series=nm, war=wname, baseline_year=base_y, lowest_year=int(path.idxmin()), lowest_pct_of_baseline_year=path.min(),
                     lowest_pct_of_4yr_mean=(round(100 * s.loc[list(war)].min() / b4, 1) if base_y == 1939 else None),   # 1911-14 mean straddles the 1913 boundary change, so not given for WWI
                     
                     first_year_at_or_above_baseline=(rec[0] if s.loc[list(war)].min() < b1 and rec else None),
                     path_pct_of_baseline=" ".join(f"{y}:{v}" for y, v in path.items())))
R1 = pd.DataFrame(rows)
# 1940 against every other year's change, and the weather confound (winter 1939-40 was cold)
lcB = dl(B); chg1940 = lcB[1940]; others = lcB.drop(labels=[1913, 1940]).dropna()
rk = int((lcB.dropna() < chg1940).sum()) + 1
dfw = pd.DataFrame({"y": lcB, "x": dd(T)}).dropna(); dfw["w"] = [int(i in WAR) for i in dfw.index]; dfw["b13"] = [int(i == 1913) for i in dfw.index]
fit, _ = ols(dfw.y.values, dfw[["x", "w", "b13"]].values, ["x", "w", "b13"])
w_eff = fit["x"]["coef"] * dd(T)[1940]
extra = dict(bathers_1940_log_change=round(chg1940, 3), bathers_1940_pct_change=round(100 * (np.exp(chg1940) - 1), 1), rank_of_1940_among_all_changes=f"{rk} of {lcB.dropna().size} (1 = largest fall)",
             z_vs_all_other_years=round((chg1940 - others.mean()) / others.std(), 1), delta_annual_temp_1940=round(dd(T)[1940], 2), winter_1939_40_C=TW[1940], mean_winter_C_1900_1961=round(TW.mean(), 2),
             weather_model_predicted_pct_effect_1940=round(100 * (np.exp(w_eff) - 1), 1))
R1.to_csv(os.path.join(RES, "priority_t1_war.csv"), index=False); pd.Series(extra).to_csv(os.path.join(RES, "priority_t1_war_1940_detail.csv"), header=False)
print("TARGET 1\n", R1.drop(columns="path_pct_of_baseline").to_string(index=False)); print(extra)
fig, ax = plt.subplots(1, 2, figsize=(10, 3.6), sharey=True)
for a, (bs, lo, hi, tt) in zip(ax, ((1914, 1912, 1924, "First World War (baseline 1914)"), (1939, 1936, 1949, "Second World War (baseline 1939)"))):
    for nm, s in (("Bathers", B), ("Washers", W)):
        yy = [y for y in range(lo, hi + 1) if y in s.index]; a.plot(yy, [100 * s[y] / s[bs] for y in yy], color=("black" if nm == "Bathers" else "0.35"), ls=("-" if nm == "Bathers" else "--"), marker=("o" if nm == "Bathers" else "s"), ms=3.5, lw=1.3, label=nm)
    a.axhline(100, color="grey", lw=0.8); a.axvspan(1914.5 if bs == 1914 else 1939.5, 1918.9 if bs == 1914 else 1945.5, color="grey", alpha=0.15); a.set_title(tt, fontsize=9); a.set_xlabel("year ended 31 May")
ax[0].set_ylabel("% of baseline year"); ax[0].legend(); fig.tight_layout(); fig.savefig(os.path.join(RES, "priority_t1_war.png"), dpi=150); plt.close(fig)

# ---------------------------------------------------------------- TARGET 2: weather
rows = []
def run(label, series, y, xs, drop=(), war_dummy=True, b13=True):
    df = pd.DataFrame({"y": y, **{k: v for k, v in xs.items()}}).dropna(); df = df.drop(index=[i for i in df.index if i in set(drop)])
    cols = list(xs)
    if war_dummy: df["w"] = [int(i in WAR) for i in df.index]; cols.append("w")
    if b13: df["b13"] = [int(i == 1913) for i in df.index]; cols.append("b13")
    cols = [c for c in cols if df[c].abs().sum() > 0 or c in xs]
    f, n = ols(df.y.values, df[cols].values, cols)
    for k in xs: rows.append(dict(series=label[0], model=label[1], regressor=k, n_years=n, coef=round(f[k]["coef"], 4), se=round(f[k]["se"], 4), pct_per_degree=round(100 * (np.exp(f[k]["coef"]) - 1), 2),
                                  ci95_pct_lo=round(100 * (np.exp(f[k]["lo"]) - 1), 1), ci95_pct_hi=round(100 * (np.exp(f[k]["hi"]) - 1), 1), p=round(f[k]["p"], 3)))
dT, dTS, dTW = dd(T), dd(TS), dd(TW)
for nm, s in (("Bathers", B), ("Washers", W)):
    y = dl(s)
    run((nm, "A. main: war and 1913 dummies"), s, y, {"d_annual": dT})
    run((nm, "B. war years and 1913 dropped"), s, y, {"d_annual": dT}, drop=WAR | {1913}, war_dummy=False, b13=False)
    run((nm, "C. as A, also dropping 1940"), s, y, {"d_annual": dT}, drop={1940})
    run((nm, "D. as A, also dropping 1918 (+32% rise, unexplained)"), s, y, {"d_annual": dT}, drop={1918})
    run((nm, "E. 1901-1939 only (no WWII), dummies"), s, y, {"d_annual": dT}, drop=set(range(1940, 1962)))
    run((nm, "F. 1946-1961 only, no dummies"), s, y, {"d_annual": dT}, drop=set(range(1900, 1946)) | {1956, 1957}, war_dummy=False, b13=False)
    run((nm, "G. summer and winter temperature together"), s, y, {"d_summer_JJA": dTS, "d_winter_DJF": dTW})
RW = pd.DataFrame(rows); RW.to_csv(os.path.join(RES, "priority_t2_weather.csv"), index=False)
print("\nTARGET 2\n", RW.to_string(index=False))
# pond test: swimming ponds are a listed component of total attendances; same-pond changes vs the rest of the bathers
sw = d[d.series == "Swimmers (swimming ponds)"].pivot(index="year", columns="facility", values="value").astype(float)
pt = sw.sum(axis=1, min_count=1); yrs = sorted(sw.index); pond_chg, rest_chg, rest_pct = {}, {}, {}
for y in yrs:
    if y - 1 in sw.index:
        ok = sw.loc[y].notna() & sw.loc[y - 1].notna()
        pond_chg[y] = np.log(sw.loc[y][ok].sum() / sw.loc[y - 1][ok].sum())
        rest = B - pt.reindex(B.index); rest_chg[y] = np.log(rest[y] / rest[y - 1])
pc, rc = pd.Series(pond_chg), pd.Series(rest_chg); rows = []
for lab, y in (("ponds (same ponds in both years)", pc), ("rest of bathers (bathers minus pond swimmers)", rc), ("all bathers, same years", dl(B).reindex(pc.index))):
    for xn, x in (("d_annual", dT), ("d_summer_JJA", dTS)):
        df = pd.DataFrame({"y": y, "x": x}).dropna(); df["w"] = [int(i in WAR) for i in df.index]; df["b13"] = [int(i == 1913) for i in df.index]
        f, n = ols(df.y.values, df[["x", "w", "b13"]].values, ["x", "w", "b13"]); r = f["x"]
        rows.append(dict(outcome=lab, regressor=xn, n_years=n, pct_per_degree=round(100 * (np.exp(r["coef"]) - 1), 2), ci95_lo=round(100 * (np.exp(r["lo"]) - 1), 1), ci95_hi=round(100 * (np.exp(r["hi"]) - 1), 1), p=round(r["p"], 3)))
RP = pd.DataFrame(rows); RP.to_csv(os.path.join(RES, "priority_t2_pond.csv"), index=False); print("\nPOND TEST (years with pond data in consecutive years: %d to %d, 1921 missing)" % (min(pc.index), max(pc.index))); print(RP.to_string(index=False))

# ---------------------------------------------------------------- TARGET 6: cost per attendance
C = pd.read_csv(os.path.join(RES, "cost_efficiency.csv")).set_index("year")
exp, rev, dfc = ser("Total expenditure (GBP)"), ser("Revenue (GBP)"), ser("Deficit met from rates (GBP)")
gap = (exp - rev - dfc).abs(); print("\nTARGET 6\nmax |expenditure - revenue - deficit| (GBP), 1886-1961:", gap.max(), "in", int(gap.idxmax()))
pr = "_pence_per_attendance_1939_prices"
sel = [1915, 1920, 1930, 1939, 1946, 1955, 1957, 1961]
S = C.loc[sel, ["attendances", "expenditure" + pr, "revenue" + pr, "deficit_met_from_rates" + pr]].round(2); S["deficit_share_of_expenditure_pct"] = (100 * C.loc[sel, "deficit_met_from_rates" + pr] / C.loc[sel, "expenditure" + pr]).round(0)
S.to_csv(os.path.join(RES, "priority_t6_cost_summary.csv")); print(S.to_string())
print("real expenditure per attendance, 1920 -> 1939: x%.2f; 1939 -> 1961: x%.2f; real deficit per attendance 1939 -> 1961: x%.2f; real total expenditure 1939 -> 1961: x%.2f; attendances 1939 -> 1961: x%.2f" % (
    C.loc[1939, "expenditure" + pr] / C.loc[1920, "expenditure" + pr], C.loc[1961, "expenditure" + pr] / C.loc[1939, "expenditure" + pr], C.loc[1961, "deficit_met_from_rates" + pr] / C.loc[1939, "deficit_met_from_rates" + pr],
    (exp[1961] / ser("Consumer price index, UK (2015=100)")[1961]) / (exp[1939] / ser("Consumer price index, UK (2015=100)")[1939]), C.loc[1961, "attendances"] / C.loc[1939, "attendances"]))
fig, ax = plt.subplots(figsize=(8, 4)); 
for c, lab, ls, mk, col in (("expenditure", "Expenditure", "-", "o", "black"), ("revenue", "Revenue", "--", "s", "0.35"), ("deficit_met_from_rates", "Deficit met from rates", ":", "^", "black")): ax.plot(C.index, C[c + pr], label=lab, color=col, ls=ls, marker=mk, ms=3, lw=1.3)
for lo, hi in ((1914.5, 1918.9), (1939.5, 1945.5)): ax.axvspan(lo, hi, color="grey", alpha=0.15)
ax.set_ylabel("pence per attendance, 1939 prices"); ax.set_xlabel("year ended 31 May"); ax.legend(); ax.set_title("Cost per attendance (bathers + washers); no point for 1956 (no washers published)", fontsize=9)
fig.tight_layout(); fig.savefig(os.path.join(RES, "priority_t6_cost.png"), dpi=150); plt.close(fig)

# ---------------------------------------------------------------- TARGET 5: distance
Pd = pd.read_csv(os.path.join(RES, "washers_corr_distance.csv")).dropna(subset=["r", "distance_km"])
L = pd.read_csv(os.path.join(CL, "establishment_locations.csv")).dropna(subset=["lat", "lon"]).set_index("facility")
names = sorted(set(Pd.facility_a) | set(Pd.facility_b)); k = len(names); ix = {n: i for i, n in enumerate(names)}; iu = np.triu_indices(k, 1)
def mat(col):
    M = np.full((k, k), np.nan)
    for _, t in Pd.iterrows(): M[ix[t.facility_a], ix[t.facility_b]] = M[ix[t.facility_b], ix[t.facility_a]] = t[col]
    return M
Dm, Rm, Pm = mat("distance_km"), mat("r"), mat("r_partial")
def hav(la1, lo1, la2, lo2):
    la1, lo1, la2, lo2 = map(np.radians, (la1, lo1, la2, lo2)); h = np.sin((la2 - la1) / 2) ** 2 + np.cos(la1) * np.cos(la2) * np.sin((lo2 - lo1) / 2) ** 2; return 2 * 6371.0 * np.arcsin(np.sqrt(h))
NPERM = 20000; res = []
for lab, M in (("r (pairwise correlation of log changes)", Rm), ("partial r (citywide change removed)", Pm)):
    m = ~np.isnan(M[iu]); obs = stats.spearmanr(M[iu][m], Dm[iu][m])[0]; perm = []
    rM = stats.rankdata(M[iu][m])
    for _ in range(NPERM):
        pi = rng.permutation(k); Dp = Dm[np.ix_(pi, pi)][iu][m]; perm.append(np.corrcoef(rM, stats.rankdata(Dp))[0, 1])
    perm = np.array(perm); p2 = (1 + (np.abs(perm) >= abs(obs) - 1e-12).sum()) / (NPERM + 1)
    nearer = Dm[iu][m] <= np.median(Dm[iu][m])
    # leave-one-establishment-out and coordinate-jitter sensitivity
    loo = []
    for j in range(k):
        keep = [i for i in range(k) if i != j]; sub = np.ix_(keep, keep); iu2 = np.triu_indices(k - 1, 1); m2 = ~np.isnan(M[sub][iu2]); loo.append(stats.spearmanr(M[sub][iu2][m2], Dm[sub][iu2][m2])[0])
    jit = []
    for _ in range(1000):
        la = np.array([L.loc[n, "lat"] for n in names]) + rng.normal(0, 0.3 / 111.2, k); lo = np.array([L.loc[n, "lon"] for n in names]) + rng.normal(0, 0.3 / (111.2 * np.cos(np.radians(55.86))), k)
        Dj = hav(la[:, None], lo[:, None], la[None, :], lo[None, :]); jit.append(stats.spearmanr(M[iu][m], Dj[iu][m])[0])
    res.append(dict(measure=lab, n_establishments=k, n_pairs=int(m.sum()), spearman_rho=round(obs, 3), naive_p=round(stats.spearmanr(M[iu][m], Dm[iu][m])[1], 3), permutation_p_two_sided=round(p2, 4), n_permutations=NPERM,
                    mean_corr_nearer_half=round(M[iu][m][nearer].mean(), 3), mean_corr_farther_half=round(M[iu][m][~nearer].mean(), 3), leave_one_out_rho_min=round(min(loo), 3), leave_one_out_rho_max=round(max(loo), 3),
                    jitter_sd_0p3km_rho_5pct=round(np.percentile(jit, 5), 3), jitter_rho_95pct=round(np.percentile(jit, 95), 3)))
RM = pd.DataFrame(res); RM.to_csv(os.path.join(RES, "priority_t5_mantel.csv"), index=False); print("\nTARGET 5a: Mantel-type permutation test (labels of the located establishments shuffled)\n", RM.T.to_string())

# 5b: displacement by distance (existing wash-houses, distance to the nearest NEW wash-house), within-comparison permutation of distances
DD = pd.read_csv(os.path.join(RES, "new_facilities_distance.csv")); DD["lag"] = DD["compare"].str[-4:].astype(int) - DD["first_year_in_data"]; rows = []
def grp_rho(df): return np.nanmean([stats.spearmanr(g.distance_km, g.relative_change_pct)[0] for _, g in df.groupby(["first_year_in_data", "compare"])])
def _lab(sub, what):
    yrs = sorted(sub.first_year_in_data.unique()); return f"{what} ({len(yrs)} openings: {', '.join(map(str, yrs))}; {sub.groupby(['first_year_in_data', 'compare']).ngroups} comparisons)"
for lab, sub in ((_lab(DD[DD.lag == 0], "opening year only"), DD[DD.lag == 0]), (_lab(DD, "opening year and next year, overlapping"), DD)):
    obs = grp_rho(sub); groups = [g for _, g in sub.groupby(["first_year_in_data", "compare"])]; cnt = 0
    for _ in range(NPERM):
        v = np.nanmean([stats.spearmanr(rng.permutation(g.distance_km.values), g.relative_change_pct.values)[0] for g in groups]); cnt += abs(v) >= abs(obs) - 1e-12
    band = pd.cut(sub.distance_km, [0, 2, 4, 99], labels=["under 2 km", "2 to 4 km", "over 4 km"])
    rb = sub.groupby(band, observed=True).relative_change_pct.agg(["mean", "count"]).round(1)
    rows.append(dict(sample=lab, n_rows=len(sub), n_openings=sub.first_year_in_data.nunique(), mean_within_comparison_spearman_rho=round(obs, 3), permutation_p_two_sided=round((1 + cnt) / (NPERM + 1), 4),
                     mean_relative_change_pct_by_band=" | ".join(f"{i}: {r['mean']} (n={int(r['count'])})" for i, r in rb.iterrows())))
RD = pd.DataFrame(rows); RD.to_csv(os.path.join(RES, "priority_t5_displacement.csv"), index=False); print("\nTARGET 5b: displacement against distance\n", RD.T.to_string())
# 5c: growth of the combined existing wash-houses in opening years against all other years
w = d[(d.series.isin(["Washers (wash-house)", "Washers by machine (wash-house)"])) & (d.facility != "Citywide")]; tot = w.groupby(["facility", "year"])["value"].sum().unstack("year")
first = tot.apply(lambda r: r.dropna().index.min(), axis=1); openings = sorted(first[first > 1901].unique()); rows = []
for t in range(1901, 1929):
    if t - 1 not in tot.columns: continue
    ex = [f for f in tot.index if first[f] < t and pd.notna(tot.at[f, t]) and pd.notna(tot.at[f, t - 1])]
    rows.append(dict(year=t, opening_year=t in openings, war_or_1913=(t in WAR or t == 1913), pct_change_existing=100 * (tot.loc[ex, t].sum() / tot.loc[ex, t - 1].sum() - 1), n_existing=len(ex)))
Y = pd.DataFrame(rows); Y.round(2).to_csv(os.path.join(RES, "priority_t5_openings_baseline.csv"), index=False)
o_all = Y[Y.opening_year].pct_change_existing                                   # all openings, including 1916 and 1917 (war years)
o, nrm = Y[Y.opening_year & ~Y.war_or_1913].pct_change_existing, Y[~Y.opening_year & ~Y.war_or_1913].pct_change_existing   # non-war openings vs other non-war years
perm_cnt = 0; allv = pd.concat([o, nrm]).values; obsd = o.mean() - nrm.mean()
for _ in range(NPERM):
    sh = rng.permutation(allv); perm_cnt += abs(sh[:len(o)].mean() - sh[len(o):].mean()) >= abs(obsd) - 1e-12
print("\nTARGET 5c: existing wash-houses, combined %% change in opening years (%d) vs other non-war years (%d): %.1f%% vs %.1f%%; difference %.1f points, permutation p = %.3f" % (
    len(o), len(nrm), o.mean(), nrm.mean(), obsd, (1 + perm_cnt) / (NPERM + 1)))
print("openings with a rise in the existing wash-houses (opening year, all openings incl. war years):", int((o_all > 0).sum()), "of", len(o_all), "| opening years:", [int(x) for x in Y[Y.opening_year].year], "| falls:", [int(x) for x in Y[Y.opening_year & (Y.pct_change_existing <= 0)].year])
pd.DataFrame([dict(comparison="non-war openings vs other non-war years (used in the report)", n_openings=len(o), mean_opening_pct=round(o.mean(), 2), n_other_years=len(nrm), mean_other_pct=round(nrm.mean(), 2), difference_points=round(obsd, 2), permutation_p_two_sided=round((1 + perm_cnt) / (NPERM + 1), 4), openings_years=" ".join(str(int(x)) for x in Y[Y.opening_year & ~Y.war_or_1913].year)),
              dict(comparison="all openings (incl. 1916, 1917) vs other non-war years", n_openings=len(o_all), mean_opening_pct=round(o_all.mean(), 2), n_other_years=len(nrm), mean_other_pct=round(nrm.mean(), 2), difference_points=round(o_all.mean() - nrm.mean(), 2), permutation_p_two_sided=round((1 + sum(abs((lambda sh: sh[:len(o_all)].mean() - sh[len(o_all):].mean())(rng.permutation(np.concatenate([o_all.values, nrm.values])))) >= abs(o_all.mean() - nrm.mean()) - 1e-12 for _ in range(NPERM))) / (NPERM + 1), 4), openings_years=" ".join(str(int(x)) for x in Y[Y.opening_year].year))]).to_csv(os.path.join(RES, "priority_t5_openings_comparison.csv"), index=False)
fig, ax = plt.subplots(figsize=(6.5, 4)); s0 = DD[DD.lag == 0]
MK = ["o", "s", "^", "v", "D", "P", "X", "*", "h"]
for i, ((yr, nm), g) in enumerate(s0.groupby(["first_year_in_data", "new_establishments"])): ax.scatter(g.distance_km, g.relative_change_pct, s=26, marker=MK[i % len(MK)], facecolors=("black" if i % 2 == 0 else "none"), edgecolors="black", linewidths=0.9, label=f"{yr}: {nm}")
ax.axhline(0, color="grey", lw=0.8); ax.set_xlabel("distance to nearest new wash-house (km)"); ax.set_ylabel("change in washers relative to median (%points)"); ax.legend(fontsize=7); ax.set_title("Existing wash-houses in the opening year, by distance", fontsize=9)
fig.tight_layout(); fig.savefig(os.path.join(RES, "priority_t5_distance.png"), dpi=150); plt.close(fig)
