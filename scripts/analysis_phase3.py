"""Phase 3: weather and price effects on citywide attendances (descriptive, exploratory).
Usage (from the scripts folder):  py analysis_phase3.py     Input: ..\\data\\clean\\baths_long_merged.csv (after build_phase2.py)
Output: ..\\results\\weather_effects.csv, price_events.csv, price_regression.csv
Method: year-on-year log changes of citywide bathers and washers (years ended 31 May; a change needs both years present).
Weather: change in the 12-month mean temperature (Met Office Scotland West) as regressor, with dummies for 1913 (boundary change) and the war years
1915-1919 and 1940-1945; heteroskedasticity-robust (HC1) standard errors.
Price: the swimming-pond admission charge against bathers, the wash-house hourly charge against washers. (a) event table: the log change in the year of each
printed price change and the next year, against the mean and standard deviation of all other usable years; (b) regression of the log change on the log price change
(same dummies), with the nominal price and with the price deflated to 1939 prices by the UK consumer price index."""
import os, numpy as np, pandas as pd
from scipy import stats
H = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(H, "..", "results"); os.makedirs(RES, exist_ok=True)
d = pd.read_csv(os.path.join(H, "..", "data", "clean", "baths_long_merged.csv")); d["year"] = d["date"].str[:4].astype(int)
def ser(s): return d[(d.series == s) & (d.facility == "Citywide")].set_index("year")["value"].astype(float).sort_index()
Y = {"Bathers": ser("Bathers (all establishments)"), "Washers": ser("Washers (all wash-houses)")}
T = ser("Mean air temperature, Scotland West (degrees C)")
P = {"Bathers": ser("Admission charge, swimming ponds (pence)"), "Washers": ser("Wash-house charge per hour (pence)")}
PR = {"Bathers": ser("Admission charge, swimming ponds (pence at 1939 prices)"), "Washers": ser("Wash-house charge per hour (pence at 1939 prices)")}
def dl(s):
    f = s.reindex(range(int(s.index.min()), int(s.index.max()) + 1)); return np.log(f).diff()
def dd(s):
    f = s.reindex(range(int(s.index.min()), int(s.index.max()) + 1)); return f.diff()
WAR = set(range(1915, 1920)) | set(range(1940, 1946))
def ols(y, X):
    X = np.column_stack([np.ones(len(y)), X]); b = np.linalg.lstsq(X, y, rcond=None)[0]; e = y - X @ b; n, k = X.shape
    XtXi = np.linalg.inv(X.T @ X); V = XtXi @ (X.T * e ** 2) @ X @ XtXi * n / (n - k); se = np.sqrt(np.diag(V))
    t = b / se; p = 2 * stats.t.sf(abs(t), n - k); r2 = 1 - (e @ e) / ((y - y.mean()) @ (y - y.mean())); return b, se, p, n, r2
def frame(name, x):
    df = pd.DataFrame({"y": dl(Y[name]), "x": x}).dropna()
    df["w"] = [int(i in WAR) for i in df.index]; df["b13"] = [int(i == 1913) for i in df.index]; return df
rw, rp, ev = [], [], []
for name in Y:
    df = frame(name, dd(T))
    b, se, p, n, r2 = ols(df.y.values, df[["x", "w", "b13"]].values)
    rw.append(dict(series=name, n_years=n, coef_per_degree=round(b[1], 4), se=round(se[1], 4), p=round(p[1], 3), pct_change_per_degree=round(100 * (np.exp(b[1]) - 1), 2), r2=round(r2, 3)))
    # price
    pc = dl(P[name]); df = frame(name, pc)
    changes = pc[pc.abs() > 1e-9].dropna()
    ok = df.drop(index=[i for i in df.index if i in WAR or i == 1913])
    for yr, v in changes.items():
        for lag, lab in ((0, "year of change"), (1, "next year")):
            t = yr + lag; c = dl(Y[name]).get(t, np.nan)
            others = ok[(ok.x == 0) & (~ok.index.isin([yr, yr + 1]))].y
            ev.append(dict(series=name, price_change_year=yr, log_price_change=round(v, 3), compare=lab, usable=not (pd.isna(c) or t in WAR or t == 1913), log_attendance_change=None if pd.isna(c) else round(c, 4),
                           mean_other=round(others.mean(), 4), sd_other=round(others.std(), 4), z=None if pd.isna(c) else round((c - others.mean()) / others.std(), 2)))
    if len(df) > 4:
        b, se, p, n, r2 = ols(df.y.values, df[["x", "w", "b13"]].values)
        rp.append(dict(series=name, price_basis="nominal", n_years=n, n_price_changes=int((df.x != 0).sum()), coef=round(b[1], 3), se=round(se[1], 3), p=round(p[1], 3), r2=round(r2, 3)))
    dr = frame(name, dl(PR[name]))          # real price: nominal charge deflated to 1939 prices (1915-1961), so it also moves in years with no printed change
    cols = [c for c in ("x", "w", "b13") if dr[c].abs().sum() > 0]   # drop a dummy with no observations in the sample
    b, se, p, n, r2 = ols(dr.y.values, dr[cols].values)
    rp.append(dict(series=name, price_basis="real (1939 prices)", n_years=n, n_price_changes=int((dr.x.abs() > 1e-9).sum()), coef=round(b[1], 3), se=round(se[1], 3), p=round(p[1], 3), r2=round(r2, 3)))
pd.DataFrame(rw).to_csv(os.path.join(RES, "weather_effects.csv"), index=False); pd.DataFrame(ev).to_csv(os.path.join(RES, "price_events.csv"), index=False); pd.DataFrame(rp).to_csv(os.path.join(RES, "price_regression.csv"), index=False)
for f in ("weather_effects", "price_regression", "price_events"): print(f); print(pd.read_csv(os.path.join(RES, f + ".csv")).to_string(index=False))
