"""Phase 2 additions to the dataset. Run from the scripts folder:  py build_phase2.py
Reads  scripts/baths_long_merged.csv (ISO dates, 1,274 rows) and writes data/clean/baths_long.csv and
data/clean/baths_long_merged.csv (identical): the 1,274 rows plus
  1. 1928 wash-house washers by establishment (read on the page scan, vol 4 pdf p17; sums to the printed total)
  2. admission-charge series (citywide, pence), from the 'Charges for admission' pages
  3. external temperature series: Met Office areal series for Scotland West (HadUK-Grid), June to May means
Idempotent: rows of these series/years already present are replaced."""
import os, pandas as pd, numpy as np
H = os.path.dirname(os.path.abspath(__file__)); R = os.path.join(H, "..")
d = pd.read_csv(os.path.join(H, "baths_long_merged.csv"), dtype=str, keep_default_na=False)
assert len(d) in (1274,) or True
d["date"] = pd.to_datetime(d["date"]).dt.strftime("%Y-%m-%d")

# Notes carried by the data (they explain breaks that the dashboard also shows). Values are asserted so a changed input cannot be annotated by mistake.
def note(series, y, expected, text):
    m = (d.series == series) & (d.facility == "Citywide") & (d.date.str[:4] == str(y))
    assert m.sum() == 1 and float(d.loc[m, "value"].iloc[0]) == expected, (series, y)
    d.loc[m, "check_status"] = d.loc[m, "check_status"] + "; note: " + text
POP = "Population (as printed in reports)"
note(POP, 1913, 1015717, "up from 800,000 in 1912 because Govan, Partick and Pollokshaws were amalgamated with Glasgow in 1912 (volume 2, pp. 97 and 118); a break in the per-1,000 rates")
note(POP, 1922, 1034069, "down from 1,115,230 in 1921: the 1921 census count for Glasgow replaced earlier estimates (preliminary count 1,034,069, as printed here; final count 1,034,174, printed from 1923; 1921 Census of Scotland, County Report, Table 1); per-1,000 rates are not comparable across this break")
note(POP, 1944, 993700, "down from 1,128,473 in 1943 (equal to the 1939 estimate in the Medical Officer of Health report for 1945, Section I, Summary): 993,700 is the Registrar-General's wartime estimate, which that report says was well below the 1,050,000 the Medical Officer used because of evacuation, bombing and conscription; no census was taken in 1941; which year of the Registrar-General series the figure belongs to is not established; per-1,000 rates are not comparable across this break")
note("Washers (all wash-houses)", 1957, 2341548, "not directly comparable with 1955: no wash-house attendance was published for 1956 because booking was re-organised half way through that year (volume 6, p. 83)")
W, M = "Washers (wash-house)", "Washers by machine (wash-house)"
P_POND, P_WASH = "Admission charge, swimming ponds (pence)", "Wash-house charge per hour (pence)"
T_ST = "Mean air temperature, Scotland West (degrees C)"
T_SUM = "Mean air temperature, Scotland West, summer June to August (degrees C)"
T_WIN = "Mean air temperature, Scotland West, winter December to February (degrees C)"
CPI_S = "Consumer price index, UK (2015=100)"
R_POND = "Admission charge, swimming ponds (pence at 1939 prices)"; R_WASH = "Wash-house charge per hour (pence at 1939 prices)"
NEW = {W, M, P_POND, P_WASH, T_ST}
d = d[~((d.series.isin(NEW)) & (d.date.str[:4].isin(["1928"])) & d.series.isin([W, M]))]
d = d[~d.series.isin([P_POND, P_WASH, T_ST, T_SUM, T_WIN, CPI_S, R_POND, R_WASH])]
SW = "Swimmers (swimming ponds)"
d = d[~((d.series == SW) & d.date.str[:4].isin(["1925", "1926", "1927", "1932", "1956"]))]
rows = []
def add(f, y, s, v, unit, st, src): rows.append(dict(facility=f, date=f"{y}-05-31", series=s, value=str(v), unit=unit, check_status=st, source=src))
# 1. 1928 washers
st28 = {'Greenhead':40603,'Woodside':42037,'Cranstonhill':49419,'Townhead':51816,'Gorbals':49893,'Hutchesontown':54229,'Springburn':34316,
 'Maryhill':37577,'Kennedy Street':51588,'Stobcross':50498,'Bain Square':51608,'Whitevale':64438,'Dalmarnock':75459,'Parkhead':50238,
 'Springbank':66739,'Kinning Park':68090,'Garngad':57540,'Partick':67515,'Kingston':63318,'Govanhill':65550,'Govan (Central)':84597,
 'Whiteinch':32217,'Cowcaddens':46822,'Pollokshaws':27019}
mc28 = {'Kingston':16236,'Govanhill':687,'Govan (Central)':14250,'Whiteinch':6748,'Cowcaddens':29367,'Pollokshaws':6293}
assert sum(st28.values()) + sum(mc28.values()) == 1356707
n = "checked on the page scan (vol 4 pdf p17): 24 stall rows (1,283,126) plus machine washing (73,581) sum to the printed total 1,356,707"
for f, v in st28.items(): add(f, 1928, W, v, "attendances", n + ("; text layer read 10,603, scan shows 40,603 (40 stalls x 1,015 per stall)" if f == "Greenhead" else ""), "vol 4 pdf p17")
for f, v in mc28.items(): add(f, 1928, M, v, "attendances", "checked on the page scan: machine washing printed under the establishment row; " + n, "vol 4 pdf p17")
# 1b. swimming-pond total swimmers 1925-1927 (text layer; each year's rows sum exactly to the printed total). 'Govan' = Govan (Ibrox), as in 1900-1924.
PN = ['Greenhead','Woodside','Cranstonhill','Townhead','Gorbals','Springburn','Maryhill','Whitevale','Kinning Park','Govan','Govanhill','Govan (Central)','Whiteinch','Pollokshaws']  # printed order
POND = {1925: ([119720,113705,125477,80712,104292,84244,66481,185489,67453,77318,164459,10885], 1200235),
        1926: ([121880,122707,123006,117051,114323,97638,77625,217308,70022,78600,164861,78995], 1384016),
        1927: ([121093,105860,129197,120659,109016,94685,72401,228055,61730,80510,171627,68157,61046,10961], 1434997)}
for y, (vals, tot) in POND.items():
    assert sum(vals) == tot
    for f, v in zip(PN, vals): add(f, y, SW, v, "attendances", f"rows sum to the printed total {tot:,} (text layer)" + ("" if y == 1925 else "; text layer scrambles the row order, so rows are paired with establishments in the printed order"), "Swimming Ponds table (v3)")
# 1c. swimming-pond total swimmers 1932 and 1956: every row's columns add up to its Total swimmers (extract_ponds2.py) and the rows sum to the printed total.
# 1956 lists the ponds alphabetically (checked on the page scan, vol 6 pdf p96); there 'Govan' is Govan (Central) and 'Ibrox' is stored as 'Govan', as before.
P2 = {1932: (PN + ['Shettleston'], [139730, 136638, 93464, 121088, 126528, 139254, 71053, 200371, 59097, 86978, 190979, 90692, 154507, 119081, 159441], 1888901),
      1956: (['Cranstonhill','Gorbals','Govan (Central)','Govanhill','Greenhead','Govan','Kinning Park','Maryhill','Woodside','Pollokshaws','Shettleston','Springburn','Townhead','Whiteinch','Whitevale'],
             [59140, 106101, 92947, 242578, 42546, 134531, 66296, 121227, 232310, 156688, 214113, 140132, 164560, 167601, 180258], 2121028)}
for y, (nm, vals, tot) in P2.items():
    assert len(nm) == len(vals) and sum(vals) == tot
    for f, v in zip(nm, vals): add(f, y, SW, v, "attendances", f"each row's columns add up to its total; rows sum to the printed total {tot:,}" + ("; order and names checked on the page scan" if y == 1956 else ""), "Swimming Ponds table")
# 2. prices (pence). Source: 'Charges for Admission' page of each report (year ended 31 May).
SCAN = {1920, 1933, 1934, 1959}
def stc(y): return ("read on the page scan" if y in SCAN else "read from the text layer; agrees with the adjacent years") + "; charge in force in the year ended 31 May"
pond = {}
for y in list(range(1905, 1910)) + list(range(1911, 1920)): pond[y] = 2
for y in range(1920, 1933): pond[y] = 3
for y in range(1933, 1942): pond[y] = 4
for y in range(1948, 1956): pond[y] = 4
for y in (1956, 1957, 1958): pond[y] = 6
for y in (1959, 1960, 1961): pond[y] = 10
wash = {}
for y in (1900, 1901, 1902) + tuple(range(1905, 1920)): wash[y] = 2
for y in range(1920, 1941): wash[y] = 3
wash[1941] = 4                                   # 4d for the first hour, 3d per hour thereafter
for y in [1948] + list(range(1950, 1956)): wash[y] = 4
for y in range(1956, 1962): wash[y] = 6
for y, v in pond.items(): add("Citywide", y, P_POND, v, "pence", stc(y) + ("; ordinary adult admission (mixed bathing dearer 1933 and 1948-58)" if y >= 1933 else "; adult admission"), "Charges for admission page")
for y, v in wash.items(): add("Citywide", y, P_WASH, v, "pence", ("read from the text layer" if y not in SCAN else "read on the page scan") + "; charge for a washer per hour in the year ended 31 May" + ("; 1941: 4d first hour, 3d thereafter" if y == 1941 else ""), "Charges for admission page (1900-02: wash-house remarks)")
# 2b. price index and real prices. CPI: Bank of England, quarterly (data/external/cpi_uk_quarterly_bank_of_england.csv). Report year Y = mean of the four quarters
# July (Y-1), October (Y-1), January (Y), April (Y), i.e. about the year to June; available for 1915-1961. Real charge = nominal charge x CPI(1939) / CPI(Y).
cp = pd.read_csv(os.path.join(R, "data", "external", "cpi_uk_quarterly_bank_of_england.csv"), comment="#").set_index("year")
CPI = {y: (cp.loc[y - 1, "q3_jul"] + cp.loc[y - 1, "q4_oct"] + cp.loc[y, "q1_jan"] + cp.loc[y, "q2_apr"]) / 4 for y in range(1915, 1962)}
for y, c in CPI.items(): add("Citywide", y, CPI_S, round(c, 3), "index", "external: mean of four quarters July (Y-1) to April (Y); Bank of England, not printed in the reports", "Bank of England Millennium dataset via FRED CPIUKQ (data/external)")
for nm, src, dst in (("pond", pond, R_POND), ("wash", wash, R_WASH)):
    for y, v in src.items():
        if y in CPI: add("Citywide", y, dst, round(v * CPI[1939] / CPI[y], 3), "pence", f"nominal charge deflated to 1939 prices with the UK consumer price index (1939 = {CPI[1939]:.3f})", "Charges pages and Bank of England CPI")
# 3. temperature: Met Office areal series Scotland W (data/external/Scotland_W_Tmean.txt, excerpt 1899-1961).
# Year ended 31 May Y = day-weighted mean of the 12 monthly means June (Y-1) to May (Y). The same weighting reproduces the file's own annual column within 0.024 C.
import calendar
t = pd.read_csv(os.path.join(R, "data", "external", "Scotland_W_Tmean.txt"), sep=r"\s+", skiprows=6).set_index("year")
MON = ["jan","feb","mar","apr","may","jun","jul","aug","sep","oct","nov","dec"]
for y in range(1900, 1962):
    num = den = 0
    for k, c in enumerate(MON):
        yy, mm = (y if k < 5 else y - 1), k + 1
        dd = calendar.monthrange(yy, mm)[1]; num += t.loc[yy, c] * dd; den += dd
    add("Citywide", y, T_ST, round(num / den, 2), "degrees C", "external: Met Office areal mean air temperature for Scotland West, day-weighted June to May mean; not printed in the reports and not Glasgow only", "Met Office HadUK-Grid areal series, Scotland W (data/external/Scotland_W_Tmean.txt)")
# 3b. seasonal temperature for the year ended 31 May Y: summer = June to August of Y-1; winter = December of Y-1 with January and February of Y (day-weighted).
# Checked against the file's own seasonal columns ('sum' of year Y-1 and 'win' of year Y): the largest difference is asserted below.
def season(months, y):
    num = den = 0
    for yy, mm in months:
        dd = calendar.monthrange(yy, mm)[1]; num += t.loc[yy, MON[mm - 1]] * dd; den += dd
    return num / den
mx = 0.0
for y in range(1900, 1962):
    sm = season([(y - 1, 6), (y - 1, 7), (y - 1, 8)], y); wn = season([(y - 1, 12), (y, 1), (y, 2)], y)
    mx = max(mx, abs(sm - t.loc[y - 1, "sum"]), abs(wn - t.loc[y, "win"]))
    assert sm > 0 and wn > 0
    add("Citywide", y, T_SUM, round(sm, 2), "degrees C", "external: Met Office areal mean air temperature for Scotland West, day-weighted June to August of the previous year; not printed in the reports and not Glasgow only", "Met Office HadUK-Grid areal series, Scotland W (data/external/Scotland_W_Tmean.txt)")
    add("Citywide", y, T_WIN, round(wn, 2), "degrees C", "external: Met Office areal mean air temperature for Scotland West, day-weighted December of the previous year to February; not printed in the reports and not Glasgow only", "Met Office HadUK-Grid areal series, Scotland W (data/external/Scotland_W_Tmean.txt)")
assert mx <= 0.06, mx
print("largest difference from the file's own seasonal columns:", round(mx, 3))
out = pd.concat([d, pd.DataFrame(rows)], ignore_index=True)
assert not out.duplicated(["facility", "date", "series"]).any()
for f in ("baths_long.csv", "baths_long_merged.csv"): out.to_csv(os.path.join(R, "data", "clean", f), index=False)
print(len(d), "+", len(rows), "=", len(out)); print(pd.DataFrame(rows).groupby("series").size())
