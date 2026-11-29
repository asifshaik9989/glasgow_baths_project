import re, csv, collections, json
from common import *
D = load()
MARK = re.compile(r"(?i)y\s?e\s?a\s?r\s+\S+\s+3\S*\s+\S+\s*([0-9A-Za-z]{4})\b")
ORD = re.compile(r"^\d+(st|nd|rd|th|d|s)\.?$", re.I)
def legibility(txt):
    toks = txt.split()
    dig = [t for t in toks if any(c.isdigit() for c in t)]
    if len(dig) < 8: return "n/a", None
    mixed = [t for t in dig if re.search(r"[A-Za-z]", t) and not ORD.match(t.strip(".,;:")) ]
    rate = len(mixed)/len(dig)
    return ("Good" if rate <= 0.02 else "Fair" if rate <= 0.06 else "Poor"), rate
def printed_page(txt):
    for line in txt.splitlines():
        s=line.strip()
        if not s: continue
        m=re.match(r"^[*•\s]*(\d{1,3})(\s|$)", s)
        if m and int(m.group(1))<=60 and len(s)<60 or (m and re.match(r"^\d{1,3}\s+[A-Z]",s) and int(m.group(1))<=60):
            return int(m.group(1))
        return None
    return None
# (regex, name, scope, facility, frequency, units, extracted)
RULES = [
 (r"following\s+ta\w+\s+gives\s+the\s+number\s+o\w\s+att[\s\S]{0,40}", None, None,None,None,None,None),  # handled specially
 (r"Attendances\s+at\s+the\s+S\w+\W{0,2}\s*Ponds|^\W*\d*\s*SWIMMING\s+PONDS\W*\n\s*Year\s+(ended|ending)", "Attendances at the swimming ponds, by facility (male, female, total)", "Facility","All facilities","Annual","Swimmers (attendances)","Yes"),
 (r"(Hot|Slipper|Supper)\s+Baths\W{0,2}\s*\n?\s*Y(ear|EAR)", "Hot (later slipper) baths: number of baths, bathers (male, female) and receipts, by facility", "Facility","All facilities","Annual","Bathers; baths; GBP s d","Not yet"),
 (r"The\s+Wash\W{0,3}\s*houses\.|^\W*\d*\s*W\s?a\s?s\s?[hl]\W{0,3}\s?[hl]\s?[io]\s?o?\s?u?\s?s\s?e\s?s\W{0,3}\s*\n\s*Year\s+(ended|ending)", "Wash-houses: opened, stalls, washers and receipts, by facility", "Facility","All wash-houses","Annual","Washers (attendances); GBP s d","Yes"),
 (r"Bathers\s+Classified|Bathe\w*\s+Classified", "Bathers classified by type (swimming ponds, hot baths) with receipts", "Citywide","n/a","Annual","Persons; GBP s d","Not yet"),
 (r"How\s+the\s+Attendance\s+at\s+the\s+Baths\s+was\s+affected|HOW\s+THE\s+ATTENDANCE|JLLUIV", "Monthly attendance and weather (temperature, rainfall)", "Citywide","n/a","Monthly","Bathers; degrees; inches","Not yet"),
 (r"Monthly\s+Bathers", "Monthly bathers by type with weather", "Citywide","n/a","Monthly","Bathers","Not yet"),
 (r"Balance\s+Sheet", "Balance sheet: revenue and expenditure", "Citywide","n/a","Annual","GBP s d","Not yet"),
 (r"Establishments\s+with\s+Swimming", "Revenue, expenditure and deficit, establishments with swimming ponds", "Facility","Establishments with ponds","Annual","GBP","Not yet"),
 (r"Revenue\s+and\s+Expenditure,?\s+Year\s+ending|Revenue\s+and\s+Expenditure,\s*Y", "Revenue and expenditure by establishment", "Facility","All facilities","Annual","GBP s d","Not yet"),
 (r"^\s*\d*\s*Facilities\.?", "Facilities provided: baths, wash-houses and ponds, by establishment", "Facility","All facilities","Annual (snapshot)","Counts","Not yet"),
 (r"Swimming\W{0,3}\s*Clubs\s+between|S\s*w\s*i\s*m\s*m\s*i\s*n\s*g\W{0,3}\s*C\s*l\s*u\s*b\s*s\s*b\s*e\s*t\s*w\s*e\s*e\s*n", "Swimming clubs: attendances and receipts, by facility", "Facility","All facilities","Annual","Attendances; GBP","Not yet"),
 (r"Hours\s+during\s+which|Baths\s+open\s+from\s+7", "Public baths and wash-houses: opening hours", "Facility","All facilities","Annual (snapshot)","Hours","Not yet"),
 (r"Charges\s+for\s+Admission|Elastic\s+rates", "Charges (prices) for admission", "Citywide","n/a","Annual (snapshot)","Pence / shillings","Not yet"),
 (r"Comparative\s+Table|other\s+Towns|undernoted\s+Cities|taken\s+from\s+.{0,3}The\s+Municipal", "Comparison with other cities (revenue, deficit, population)", "Other cities","n/a","Annual","GBP; persons","Not yet"),
 (r"Sundays.{0,3}\s+Receipts|Receipts\s+each\s+day", "Daily or weekly receipts (summer and winter sample weeks)", "Facility","Selected facilities","Weekly sample","GBP s d","Not yet"),
]
def years_in(txt):
    ys=[]
    for m in MARK.finditer(txt):
        y=clean_num(m.group(1))
        if y and 1880<=y<=1917 and y not in ys: ys.append(y)
    return ys
rows=[]
for ry,(vol,p1,p2) in REPORTS.items():
    for pg in range(p1,p2+1):
        txt=D[vol][pg-1]; norm=" ".join(txt.split())
        leg,rate=legibility(txt); pp=printed_page(txt)
        hits=[]
        m=re.search(r"following\s+ta\w+\s+gives\s+the\s+number\s+o\w\s+att", txt, re.I)
        if m:
            head=txt[max(0,m.start()-80):m.start()]
            kind="Washers" if re.search(r"W\s*a\s*s\s*h\s*e\s*r\s*s", head) else "Bathers"
            since=re.search(r"since\s+(\d{4}|J?\s?\d{3}\d|1[0-9OSIl]{3})", txt[m.start():m.start()+160])
            sy = clean_num(since.group(1).replace(" ","")) if since else None
            hits.append((f"{kind}: annual attendances, all establishments, with population (cumulative table)","Citywide","n/a","Annual",
                         "Attendances; persons", f"{sy or 'earlier'} to {ry}","Yes"))
        for rx,name,scope,fac,freq,units,ext in RULES[1:]:
            if re.search(rx, txt if rx.startswith("^") else txt, re.I|re.M):
                ys=years_in(txt)
                hits.append((name,scope,fac,freq,units,", ".join(map(str,ys)) if ys else str(ry),ext))
        if re.search(r"bathsandwash[a-z]{0,6}houses(establishments)?yearsend", re.sub(r"[^a-z]","",txt[:500].lower())[:90]):
            hits.append(("Yearly summary since opening: attendances, revenue, expenditure, deficit, population","Citywide","n/a","Annual","Attendances; GBP; persons",f"since opening to {ry}","Yes"))
        seen=set()
        for h in hits:
            if h[0] in seen: continue
            seen.add(h[0])
            note=""
            if leg=="Poor": note="High OCR noise on this page; manual check needed"
            ext=h[6]
            if h[1]=="Facility" and (h[0].startswith("Attendances at the swimming") or h[0].startswith("Wash-houses")):
                ext="Yes" if ry<=1917 else ("Partly" if ry<=1927 else "Not yet")
            rows.append(dict(report_year=ry,volume=vol,table=h[0],scope=h[1],facility=h[2],frequency=h[3],units=h[4],
                             pdf_page=pg,printed_page=pp,legibility=leg,data_years=h[5],extracted=ext,notes=note))
json.dump(rows,open("inventory_rows.json","w"))
c=collections.Counter(r["table"].split(":")[0][:60] for r in rows)
print(len(rows),"inventory rows over",len({(r['volume'],r['pdf_page']) for r in rows}),"pages")
for k,v in c.most_common(): print(f"{v:4}",k)
print(collections.Counter(r["legibility"] for r in rows))
