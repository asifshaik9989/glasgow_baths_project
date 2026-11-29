import re, json, collections
from common import *
D = load()
MARK = re.compile(r"(?i)y\s?e\s?a\s?r\s+\S+\s+3\S*\s+\S+\s*([0-9A-Za-z]{4})\b")
def lead_name(tokens):
    name=[]
    for i,t in enumerate(tokens):
        if any(ch.isdigit() for ch in t) or (clean_num(t) is not None):
            return " ".join(name), tokens[i:]
        name.append(t)
    return " ".join(name), []
def nums_of(tokens): 
    return [n for n in (clean_num(t) for t in tokens) if n is not None]

swim_rows, wash_rows, swim_tot, wash_tot, issues = [], [], {}, {}, []
for ry,(vol,p1,p2) in REPORTS.items():
    if ry>1927: continue
    for pg in range(p1,p2+1):
        txt = D[vol][pg-1]
        # ---- swimming ponds: facility rows for the report's own year
        if re.search(r"Attendances\s+at\s+the\s+S\w+\W{0,2}\s*Ponds", txt):
            start = re.search(r"Attendances\s+at\s+the\s+S\w+\W{0,2}\s*Ponds", txt).end()
            body = txt[start:]
            cut = re.search(r"School\s+Children|Free\s+Admissions|It\s+should\s+be\s+noted", body)
            if cut: body = body[:cut.start()]
            seen=set()
            for line in body.splitlines():
                toks=line.split()
                if not toks: continue
                name, rest = lead_name(toks)
                n = nums_of(rest)
                if re.match(r"(?i)^[*•\s]*totals?", name):
                    tri=[(n[i],n[i+1],n[i+2]) for i in range(len(n)-2) if n[i]+n[i+1]==n[i+2]]
                    if tri: swim_tot[ry]=tri[0]
                    continue
                fac = canon_fac(name)
                if not fac or fac in seen: continue
                tri=[(n[i],n[i+1],n[i+2]) for i in range(len(n)-2) if n[i]+n[i+1]==n[i+2] and n[i+2]>=1000]
                if len(tri)>=1:
                    seen.add(fac)
                    swim_rows.append(dict(year=ry,facility=fac,male=tri[0][0],female=tri[0][1],total=tri[0][2],rowcheck=True,vol=vol,page=pg))
                else:
                    m2=list(n)
                    if m2 and 1870<=m2[0]<=1917: m2=m2[1:]
                    if m2 and m2[0]<=9: m2=m2[1:]
                    if len(m2)>=3 and m2[2]>=1000:
                        seen.add(fac)
                        swim_rows.append(dict(year=ry,facility=fac,male=m2[0],female=m2[1],total=m2[2],rowcheck=False,vol=vol,page=pg))
                    else:
                        issues.append(("swim-row-unreadable",ry,pg,fac,line.strip()[:90]))
        # ---- wash-houses: blocks by 'Year ending' markers
        if re.search(r"The\s+Wash\W{0,3}\s*houses\.", txt, re.I):
            cur=None; seen=set()
            for line in txt.splitlines():
                mk = MARK.search(line)
                if mk:
                    y = clean_num(mk.group(1))
                    if y and 1880<=y<=1917: cur=y; seen=set(); continue
                if cur is None: continue
                toks=line.split()
                if not toks: continue
                name, rest = lead_name(toks)
                n = nums_of(rest)
                if re.match(r"(?i)^[*•\s]*totals?", name):
                    big=[x for x in n if x>=100000]
                    if big: wash_tot[(cur,ry)]=big[0]
                    continue
                fac = canon_fac(name)
                if not fac or fac in seen: continue
                big=[i for i,x in enumerate(n) if x>=5000]
                if not big:
                    issues.append(("wash-row-unreadable",cur,pg,fac,line.strip()[:90])); continue
                i=big[0]; washers=n[i]
                stalls = n[i-1] if i>=1 and 10<=n[i-1]<=300 else None
                seen.add(fac)
                after=n[i+1:]
                per_ok = None
                if stalls:
                    per_ok = any(abs(washers/stalls - x)<=1.01 for x in after if 300<=x<=2500)
                wash_rows.append(dict(year=cur,facility=fac,washers=washers,stalls=stalls,per_stall_ok=per_ok,report=ry,vol=vol,page=pg))
json.dump(dict(swim_rows=swim_rows,wash_rows=wash_rows,swim_tot={str(k):v for k,v in swim_tot.items()},
               wash_tot={f"{k[0]}|{k[1]}":v for k,v in wash_tot.items()},issues=issues),open("fac_rows.json","w"))
print("swim rows",len(swim_rows),"| wash rows",len(wash_rows),"| issues",len(issues))
for i in issues[:25]: print(i)
