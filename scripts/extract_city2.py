import re, json
from common import *
D = load(); rows=[]
pat = re.compile(r"gives\s+the\s+number\s+o\w\s+att", re.I)
NORM = lambda l: re.sub(r"(\d,\d{3})\s(\d00)(?![,.\d])", r"\1,\2", l)
def nums_of(l): return [n for n in (clean_num(t) for t in l.split()) if n is not None]
def has_year(l): return any(year_tok(t) for t in l.split())
for ry,(vol,p1,p2) in REPORTS.items():
    for pg in range(p1,p2+1):
        txt=D[vol][pg-1]; m=pat.search(txt)
        if not m: continue
        head=txt[max(0,m.start()-80):m.start()]
        kind="washers" if re.search(r"W\s*a\s*s\s*h\s*e\s*r\s*s", head, re.I) else ("bathers" if re.search(r"B\s*a\s*t\s*h\s*e\s*[rn]\s*s", head, re.I) else None)
        if kind is None: print("UNKNOWN heading",ry,pg,repr(head[-40:])); continue
        lines=[NORM(l) for l in txt[m.end():].splitlines()]
        for li,line in enumerate(lines):
            toks=line.split(); yi=None
            for i,t in enumerate(toks):
                v=year_tok(t)
                if v: yi=i; yv=v; break
            if yi is None: continue
            nums=[n for n in (clean_num(t) for t in toks[yi+1:]) if n is not None]
            shifted=False
            if not nums:
                for j in (li-1,li+1):
                    if 0<=j<len(lines) and lines[j].strip() and not has_year(lines[j]):
                        c=nums_of(lines[j])
                        if len(c)>=3: nums=c; shifted=True; break
            rows.append(dict(shifted=shifted,kind=kind,year=yv,nums=nums,report=ry,pdf_page=pg,vol=vol,line=line.strip()))
json.dump(rows,open("city_rows2.json","w")); print(len(rows),"candidate rows")
