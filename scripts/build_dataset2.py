import json, collections, itertools, csv
F=json.load(open("fac_rows.json")); C=json.load(open("city_consensus_all.json")); CR=json.load(open("city_rows2.json"))
out=[]; exc=[]
d=lambda y: f"{y}-05-31"
SER={"Bathers":("Bathers (all establishments)","attendances"),"Washers":("Washers (all wash-houses)","attendances"),
     "Population":("Population (as printed in reports)","persons"),"Revenue":("Revenue (GBP)","GBP"),
     "Expenditure":("Total expenditure (GBP)","GBP"),"Deficit":("Deficit met from rates (GBP)","GBP"),
     "Establishments":("Establishments (baths and wash-houses, yearly summary table)","establishments")}
FIN={"Revenue","Expenditure","Deficit"}
SRC={"Bathers":"Cumulative bathers table and yearly summary table","Washers":"Cumulative washers table and yearly summary table",
     "Population":"Cumulative tables and yearly summary table","Revenue":"Yearly summary table (baths and wash-houses)",
     "Expenditure":"Yearly summary table (baths and wash-houses)","Deficit":"Yearly summary table (baths and wash-houses)",
     "Establishments":"Yearly summary table (baths and wash-houses)"}
for key,v in sorted(C.items(), key=lambda kv:(kv[0].split("|")[0],int(kv[0].split("|")[1]))):
    s,y=key.split("|"); y=int(y); name,unit=SER[s]
    if v["tie"]: exc.append(dict(series=name,facility="Citywide",year=y,value="",reason=f"tie between readings {v['others']}",source="check against page image")); continue
    if "revised_from" in v:
        st=f"verified: {v['votes']} later readings agree; reprinted corrected from the {v['revised_in']} report (earlier reports, {v['older_reports']}, printed {v['revised_from']:,})"
    elif v["votes"]>=2:
        st=f"verified: {v['votes']} of {v['readings']} report readings agree"
    elif y in (1960,1961):
        st="single report (1961): checked against the page scan"
    elif s in FIN:
        st="single report: expenditure = revenue + deficit (within 1 pound) check only"
    else:
        st="single report: per-1,000 population check only"
    out.append(dict(facility="Citywide",date=d(y),series=name,value=v["value"],unit=unit,check_status=st,source=SRC[s]))
exc.append(dict(series="Washers (all wash-houses)",facility="Citywide",year=1956,value="",reason="printed as a dash in the yearly summary table (not published)",source="vol 6 pdf p93 and later reports"))
# bathing establishments (cumulative bathers table), read from the 1917 and 1900 report tables
est={1886:5,1887:5,1888:5,1889:5,1890:5,1891:5,1892:5,1893:5,1894:5,1895:5,1896:5,1897:5,1898:7,1899:8,1900:8,1901:8,1902:8,1903:9,1904:10,1905:10,1906:11,
     1907:13,1908:13,1909:13,1910:13,1911:13,1912:13,1913:15,1914:17,1915:17,1916:18,1917:19}
for y,v in est.items():
    out.append(dict(facility="Citywide",date=d(y),series="Bathing establishments working (cumulative bathers table)",value=v,unit="establishments",
        check_status="read from the cumulative bathers table; scan reading and OCR text agree" if 1889<=y<=1912 else ("read from the 1900 report table" if y<1889 else "read from the 1917 report scan; OCR text agrees"),
        source="Cumulative bathers table (vol 1 pdf p54; vol 2 pdf p202)"))
five={1898:658111,1899:600483,1900:637247,1901:573742,1902:503426}
for y,v in five.items():
    n=sum(1 for r in CR if r["kind"]=="bathers" and r["year"]==y and r["nums"] and r["nums"][0]==v)
    out.append(dict(facility="Citywide",date=d(y),series="Bathers (five older establishments only)",value=v,unit="attendances",
                    check_status=f"verified: {n} report readings agree",source="Cumulative bathers table, rows marked 5 establishments"))
# ---------- swimming ponds (per facility) ----------
by=collections.defaultdict(list)
for r in F["swim_rows"]: by[r["year"]].append(r)
for y,rows in sorted(by.items()):
    tot=F["swim_tot"].get(str(y)); s=sum(r["total"] for r in rows)
    year_ok = tot is not None and s==tot[2]
    for r in rows:
        if year_ok:
            st="verified: facility totals sum to the printed total" + ("" if r["rowcheck"] else " (male+female check failed for this row, total confirmed by the sum)")
        elif r["rowcheck"]:
            st="row check only: male + female = total"
        else:
            exc.append(dict(series="Swimmers (swimming ponds)",facility=r["facility"],year=y,value=r["total"],reason="male+female does not equal total and year total not confirmed",source=f"vol {r['vol']} pdf p{r['page']}")); continue
        out.append(dict(facility=r["facility"],date=d(y),series="Swimmers (swimming ponds)",value=r["total"],unit="attendances",check_status=st,source=f"vol {r['vol']} pdf p{r['page']}"))
    if tot is None or s!=tot[2]:
        exc.append(dict(series="Swimmers (swimming ponds)",facility="(year level)",year=y,value=s,reason=f"sum of parsed facilities {s:,} vs printed total {tot[2]:,}" if tot else f"printed total not read; {len(rows)} facilities parsed",source="check against page image"))
for t in F["issues"]:
    if t[0]=="swim-row-unreadable" and t[3] and len(t[4])>14 and t[1]<=1927 and t[1] in by:
        exc.append(dict(series="Swimmers (swimming ponds)",facility=t[3],year=t[1],value="",reason="row not readable from text layer",source=f"pdf p{t[2]}"))
# ---------- wash-houses (per facility) ----------
wash={int(k.split("|")[1]):v["value"] for k,v in C.items() if k.startswith("Washers|")}
wy=collections.defaultdict(lambda: collections.defaultdict(list))
for r in F["wash_rows"]: wy[r["year"]][r["facility"]].append(r)
for y in sorted(wy):
    cw=wash.get(y); facs=sorted(wy[y]); cands={f:sorted({r["washers"] for r in wy[y][f]}) for f in facs}
    multi=[f for f in facs if len(cands[f])>1]; sols=[]
    for combo in itertools.product(*[cands[f] for f in multi]):
        pick={f:cands[f][0] for f in facs}; pick.update(dict(zip(multi,combo)))
        if cw is not None and sum(pick.values())==cw: sols.append(pick)
    if not multi:
        pick={f:cands[f][0] for f in facs}
        sols=[pick] if cw is not None and sum(pick.values())==cw else []
    if len(sols)==1:
        how="verified: facility washers sum to the verified citywide total"+(" (conflicting readings resolved by the sum)" if multi else "")
        for f,v in sols[0].items():
            r0=wy[y][f][0]; out.append(dict(facility=f,date=d(y),series="Washers (wash-house)",value=v,unit="attendances",check_status=how,source=f"vol {r0['vol']} pdf p{r0['page']}"))
    elif y<=1917:
        s=sum(cands[f][0] for f in facs)
        exc.append(dict(series="Washers (wash-house)",facility="(year level)",year=y,value=s,reason=f"{len(facs)} facilities parsed, sum {s:,} vs verified citywide {cw:,}" if cw else "no citywide total",source="check against page image"))
out.sort(key=lambda r:(r["series"],r["facility"],r["date"]))
cols=["facility","date","series","value","unit","check_status","source"]
with open("baths_long.csv","w",newline="",encoding="utf-8") as fh:
    w=csv.DictWriter(fh,fieldnames=cols); w.writeheader(); w.writerows(out)
ecols=["series","facility","year","value","reason","source"]
exc.sort(key=lambda r:(r["series"],str(r["year"]),r["facility"]))
with open("data_exceptions.csv","w",newline="",encoding="utf-8") as fh:
    w=csv.DictWriter(fh,fieldnames=ecols); w.writeheader(); w.writerows(exc)
print("accepted rows:",len(out),"| exceptions:",len(exc))
for k,v in sorted(collections.Counter(r["series"] for r in out).items()): print(f"  {v:4} {k}")
