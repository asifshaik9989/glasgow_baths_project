"""Report Figures 1, 2, 6 and 7, drawn without colour coding (black, grey, marker shapes, line styles).

Usage (from the scripts folder):  py make_report_figures.py
        Run washers_correlation.py first (Figure 2 reads washers_corr_distance.csv).
Input : ..\\data\\clean\\baths_long_merged.csv, ..\\data\\clean\\establishment_locations.csv, ..\\results\\washers_corr_distance.csv
Output: ..\\results\\report_fig1_map.png, report_fig2_corr_distance.png, report_fig6_bathers_temp.png, report_fig7_ponds_temp.png
Figures 3, 4, 5 and 8 are drawn by washers_correlation.py and analysis_priority.py.
Same definitions as analysis_priority.py: years end 31 May; change = log change; temperature change = change in the annual mean
(Scotland West); war years = 1915-1919 and 1940-1945; 1913 = boundary change.
"""
import os
import numpy as np, pandas as pd
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt

H = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(H, "..", "results"); CL = os.path.join(H, "..", "data", "clean")
d = pd.read_csv(os.path.join(CL, "baths_long_merged.csv")); d["year"] = d["date"].str[:4].astype(int)
def ser(n, f="Citywide"): return d[(d.series == n) & (d.facility == f)].set_index("year")["value"].astype(float).sort_index()
def dl(s): return np.log(s.reindex(range(int(s.index.min()), int(s.index.max()) + 1))).diff()
def dd(s): return s.reindex(range(int(s.index.min()), int(s.index.max()) + 1)).diff()
WAR = set(range(1915, 1920)) | set(range(1940, 1946))
plt.rcParams.update({"font.size": 9})

# ------------------------------------------------------------------ Figure 1: map of located establishments
L = pd.read_csv(os.path.join(CL, "establishment_locations.csv")).dropna(subset=["lat", "lon"]).set_index("facility")
w = d[(d.series == "Washers (wash-house)") & (d.facility != "Citywide")]; first = w.groupby("facility").year.min()
def grp(f):
    if f == "Shettleston": return "opened 1929 (swimming ponds only)"
    return "open by 1900" if first.get(f, 9999) <= 1901 else "opened 1902-1927"
STY = {"open by 1900": dict(marker="o", facecolors="black", edgecolors="black"),
       "opened 1902-1927": dict(marker="^", facecolors="white", edgecolors="black"),
       "opened 1929 (swimming ponds only)": dict(marker="s", facecolors="0.6", edgecolors="black")}
OFF = {"Cowcaddens": (-6, -11), "Dalmarnock": (6, -8), "Woodside": (-6, 6), "Stobcross": (-6, 6), "Cranstonhill": (6, -9), "Govan (Central)": (-6, -11),
       "Whiteinch": (-4, 7), "Kingston": (6, 4), "Gorbals": (6, -10), "Bain Square": (6, 5), "Greenhead": (-6, -11)}
fig, ax = plt.subplots(figsize=(7, 5.6))
for g, sty in STY.items():
    sub = L[[grp(f) == g for f in L.index]]
    ax.scatter(sub.lon, sub.lat, s=38, linewidths=1.1, label=g, **sty)
for f, r in L.iterrows():
    dx, dy = OFF.get(f, (5, 4)); ax.annotate(f, (r.lon, r.lat), xytext=(dx, dy), textcoords="offset points", fontsize=7, ha=("right" if dx < 0 else "left"))
ax.set_xlabel("longitude"); ax.set_ylabel("latitude"); ax.legend(loc="lower right", fontsize=7)
ax.set_title("Located establishments (street level or map position; Partick approximate;\nGorbals, Springbank, Govan (Central) and Cowcaddens are map-centre positions)", fontsize=8.5)
ax.set_xlim(L.lon.min() - 0.012, L.lon.max() + 0.014)
fig.tight_layout(); fig.savefig(os.path.join(RES, "report_fig1_map.png"), dpi=150); plt.close(fig)

# ------------------------------------------------------------------ Figure 2: correlation against distance
P = pd.read_csv(os.path.join(RES, "washers_corr_distance.csv")).dropna(subset=["r", "distance_km"])
M = pd.read_csv(os.path.join(RES, "priority_t5_mantel.csv")).iloc[0]
fig, ax = plt.subplots(figsize=(7, 3.9))
ax.axhline(0, color="0.6", lw=0.8)
ax.scatter(P.distance_km, P.r, s=14, color="0.25", alpha=0.75, linewidths=0)
gp = P[((P.facility_a == "Garngad") & (P.facility_b == "Partick")) | ((P.facility_a == "Partick") & (P.facility_b == "Garngad"))]
ax.scatter(gp.distance_km, gp.r, s=70, facecolors="none", edgecolors="black", linewidths=1.2)
ax.annotate("Garngad-Partick", (gp.distance_km.iloc[0], gp.r.iloc[0]), xytext=(-8, -3), textcoords="offset points", ha="right", fontsize=7.5)
b, a0 = np.polyfit(P.distance_km, P.r, 1); xs = np.array([P.distance_km.min(), P.distance_km.max()]); ax.plot(xs, a0 + b * xs, "k--", lw=1.1)
ax.set_xlabel("distance between wash-houses (km)"); ax.set_ylabel("correlation of year-to-year log changes")
ax.set_title(f"{len(P)} pairs; Spearman rho = {M.spearman_rho:+.3f}, permutation p = {M.permutation_p_two_sided:.2f}", fontsize=9)
fig.tight_layout(); fig.savefig(os.path.join(RES, "report_fig2_corr_distance.png"), dpi=150); plt.close(fig)

# ------------------------------------------------------------------ Figure 6: bathers against temperature
B = ser("Bathers (all establishments)"); T = ser("Mean air temperature, Scotland West (degrees C)")
df = pd.DataFrame({"y": 100 * dl(B), "x": dd(T)}).dropna(); df["war"] = [(i in WAR) or i == 1913 for i in df.index]
fig, ax = plt.subplots(figsize=(7, 4.1))
ax.axhline(0, color="0.6", lw=0.8); ax.axvline(0, color="0.6", lw=0.8)
o, wv = df[~df.war], df[df.war]
ax.scatter(o.x, o.y, s=18, color="black", marker="o", label="other years")
ax.scatter(wv.x, wv.y, s=34, facecolors="white", edgecolors="black", marker="s", linewidths=1.1, label="war years and 1913")
b6, a6 = np.polyfit(o.x, o.y, 1); xs = np.array([df.x.min(), df.x.max()]); ax.plot(xs, a6 + b6 * xs, "k--", lw=1.1)
for yr in (1918, 1940): ax.annotate(str(yr), (df.x[yr], df.y[yr]), xytext=(5, 2), textcoords="offset points", fontsize=8)
ax.set_xlabel("change in annual mean temperature on previous year (°C)"); ax.set_ylabel("change in bathers (log %)")
ax.set_title("Bathers and temperature, year on year (main model: +6.0% per °C)", fontsize=9); ax.legend(loc="upper right", fontsize=7.5)
fig.tight_layout(); fig.savefig(os.path.join(RES, "report_fig6_bathers_temp.png"), dpi=150); plt.close(fig)
print("Figure 6: least-squares slope excluding war years and 1913 = %.2f log%% per degree (n = %d)" % (b6, len(o)))

# ------------------------------------------------------------------ Figure 7: ponds and other bathers against temperature
sw = d[d.series == "Swimmers (swimming ponds)"].pivot(index="year", columns="facility", values="value").astype(float)
pt = sw.sum(axis=1, min_count=1); pc, rc = {}, {}
for y in sorted(sw.index):
    if y - 1 in sw.index:
        ok = sw.loc[y].notna() & sw.loc[y - 1].notna(); pc[y] = np.log(sw.loc[y][ok].sum() / sw.loc[y - 1][ok].sum())
        rest = B - pt.reindex(B.index); rc[y] = np.log(rest[y] / rest[y - 1])
dT = dd(T); fig, axs = plt.subplots(1, 2, figsize=(8, 3.9), sharey=True); slopes = {}
for a, (lab, s) in zip(axs, (("Pond swimmers (same ponds)", pd.Series(pc)), ("Rest of bathers", pd.Series(rc)))):
    z = pd.DataFrame({"y": 100 * s, "x": dT}).dropna(); z["war"] = [(i in WAR) or i == 1913 for i in z.index]
    a.axhline(0, color="0.6", lw=0.8)
    a.scatter(z.x[~z.war], z.y[~z.war], s=18, color="black", marker="o")
    a.scatter(z.x[z.war], z.y[z.war], s=34, facecolors="white", edgecolors="black", marker="s", linewidths=1.1)
    bb, aa = np.polyfit(z.x[~z.war], z.y[~z.war], 1); bb_all, aa_all = np.polyfit(z.x, z.y, 1)
    xs = np.array([z.x.min(), z.x.max()]); a.plot(xs, aa + bb * xs, "k--", lw=1.1); slopes[lab] = (round(bb, 2), round(bb_all, 2))
    a.set_title(lab, fontsize=9); a.set_xlabel("change in annual mean temperature (°C)")
axs[0].set_ylabel("year-on-year change (log %)")
fig.suptitle("Ponds and other bathers, 1901 to 1927 (squares: war years and 1913)", fontsize=9)
fig.tight_layout(); fig.savefig(os.path.join(RES, "report_fig7_ponds_temp.png"), dpi=150); plt.close(fig)
print("Figure 7 slopes (excluding war years and 1913, all years):", slopes)
