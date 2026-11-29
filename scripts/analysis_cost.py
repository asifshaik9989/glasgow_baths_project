"""Cost per attendance (descriptive; target 6 of the analysis suggestions).

Usage (from the scripts folder):  py analysis_cost.py
Input : ..\\data\\clean\\baths_long_merged.csv  (citywide 'Total expenditure (GBP)', 'Revenue (GBP)', 'Deficit met from rates (GBP)', 'Bathers (all establishments)',
        'Washers (all wash-houses)' and 'Consumer price index, UK (2015=100)')
Output: ..\\results\\cost_efficiency.csv
Years are years ended 31 May, 1915-1961 (the consumer price index starts in 1915). Attendances = bathers + washers; 1956 is missing because no wash-house attendance was published.
Money is converted from pounds to pence (x 240) per attendance, and to 1939 prices as nominal x CPI(1939) / CPI(year).
Limits: the financial series are citywide and are not split between baths and wash-houses; the printed washers figure for 1957 may not be comparable with 1955 (booking re-organised in 1956).
"""
import os
import pandas as pd
HERE = os.path.dirname(os.path.abspath(__file__)); RES = os.path.join(HERE, "..", "results"); os.makedirs(RES, exist_ok=True)
d = pd.read_csv(os.path.join(HERE, "..", "data", "clean", "baths_long_merged.csv")); d["year"] = d["date"].str[:4].astype(int)
def s(name): return d[(d.series == name) & (d.facility == "Citywide")].set_index("year")["value"].astype(float).sort_index()
exp, rev, dfc = s("Total expenditure (GBP)"), s("Revenue (GBP)"), s("Deficit met from rates (GBP)")
bath, wash, cpi = s("Bathers (all establishments)"), s("Washers (all wash-houses)"), s("Consumer price index, UK (2015=100)")
yrs = [y for y in range(1915, 1962) if y in cpi.index]
R = pd.DataFrame(index=yrs); R.index.name = "year"
R["attendances"] = (bath.reindex(yrs) + wash.reindex(yrs))            # NaN where washers are missing (1956)
for name, ser in (("expenditure", exp), ("revenue", rev), ("deficit_met_from_rates", dfc)):
    R[f"{name}_pence_per_attendance"] = ser.reindex(yrs) * 240 / R.attendances
    R[f"{name}_pence_per_attendance_1939_prices"] = R[f"{name}_pence_per_attendance"] * cpi[1939] / cpi.reindex(yrs)
R.round(3).to_csv(os.path.join(RES, "cost_efficiency.csv"))
pd.set_option("display.width", 220)
print(R.loc[[1915, 1920, 1930, 1939, 1946, 1950, 1955, 1957, 1961], ["attendances", "expenditure_pence_per_attendance", "expenditure_pence_per_attendance_1939_prices", "deficit_met_from_rates_pence_per_attendance_1939_prices"]].round(2).to_string())
