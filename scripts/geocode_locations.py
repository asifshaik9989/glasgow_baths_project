"""Fill lat and lon in data/clean/establishment_locations.csv from the addresses, using OpenStreetMap Nominatim (needs internet; run on your own computer).
Usage (from the scripts folder):  py geocode_locations.py     Uses the geocode_query column (a clean street name) when present. Only rows with an address and an empty lat/lon are filled; existing coordinates are never overwritten.
Every filled row is marked in coordinate_source and MUST be checked on a map: the baths were demolished or renamed and some streets no longer exist, so a hit may be a
different street of the same name. A row whose coordinate_source starts with "NOT GEOCODED" is skipped. Delete a lat/lon you do not trust (the distance analysis then skips that establishment). Then run py washers_correlation.py."""
import os, time, json, urllib.parse, urllib.request, pandas as pd
F = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "clean", "establishment_locations.csv")
d = pd.read_csv(F, dtype=str, keep_default_na=False)
for i, r in d.iterrows():
    if not r.address or (r.lat and r.lon): continue
    if str(r.get("coordinate_source", "")).startswith("NOT GEOCODED"): print(r.facility, "skipped (coordinate_source starts with NOT GEOCODED)"); continue
    street = r.get("geocode_query") or (r.address.split("(")[0] + ", Glasgow")
    # bounded to the City of Glasgow so a street of the same name elsewhere (e.g. Clydebank) cannot match
    q = urllib.parse.urlencode({"q": street, "format": "json", "limit": 1, "viewbox": "-4.36,55.91,-4.12,55.79", "bounded": 1})
    req = urllib.request.Request("https://nominatim.openstreetmap.org/search?" + q, headers={"User-Agent": "glasgow-baths-project/1.0 (student research)"})
    try: hit = json.load(urllib.request.urlopen(req, timeout=30))
    except Exception as e: print(r.facility, "failed:", e); continue
    if hit: d.loc[i, ["lat", "lon", "coordinate_source"]] = [f"{float(hit[0]['lat']):.5f}", f"{float(hit[0]['lon']):.5f}", "Nominatim geocode of the street address: CHECK ON A MAP"]; print(r.facility, hit[0]["lat"], hit[0]["lon"], hit[0]["display_name"][:70])
    else: print(r.facility, "not found")
    time.sleep(1.2)
d.to_csv(F, index=False)
