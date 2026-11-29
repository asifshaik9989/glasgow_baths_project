"""Fill the addresses of Partick, Whiteinch, Govan (Central) and Cowcaddens in data/clean/establishment_locations.csv, without touching any existing coordinates.
Usage (from the scripts folder):  py patch_locations.py   then   py geocode_locations.py   (internet needed; check every hit on a map).
Partick and Whiteinch were read on the page scan (vol 4 pdf p6, list of establishments). Govan (Central) and Cowcaddens failed with the district in the query, so the query is a bare street name."""
import os, pandas as pd
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "clean", "establishment_locations.csv")
d = pd.read_csv(F, dtype=str, keep_default_na=False)
SRC = "Baths Department annual report, list of establishments with opening dates (vol 4 pdf p6, read on the page scan)"
U = {"Partick": ("Douglas Street (opened 26 Jan 1914)", "Douglas Street, Partick, Glasgow"),
     "Whiteinch": ("130 George Street (opened 28 Oct 1926)", "George Street, Whiteinch, Glasgow"),
     "Govan (Central)": ("Wallace Street (opened 17 Apr 1925)", "Wallace Street, Glasgow"),
     "Cowcaddens": ("Water Street (opened 11 Feb 1927)", "Water Street, Glasgow")}
for f, (a, q) in U.items():
    i = d.index[d.facility == f][0]
    if d.at[i, "lat"] and d.at[i, "lon"]: print(f, "already has coordinates: left unchanged"); continue
    d.loc[i, ["address", "geocode_query", "address_source"]] = [a, q, SRC]; print(f, "->", q)
d.to_csv(F, index=False, lineterminator="\r\n")
