import re, json
from common import *
D = load(); rows=[]
HEAD = re.compile(r"bathsandwash[a-z]{0,6}houses(establishments)?yearsend", re.I)
NORM = lambda l: re.sub(r"(\d,\d{3})\s(\d00)(?![,.\d])", r"\1,\2", l)
def nums_of(l): return [n for n in (clean_num(t) for t in l.split()) if n is not None]
def has_year(l): return any(year_tok(t) for t in l.split())
for ry,(vol,p1,p2) in REPORTS.items():
    for pg in range(p1,p2+1):
        txt=D[vol][pg-1]
        letters=re.sub(r"[^a-z]","",txt[:500].lower())
        if not HEAD.search(letters[:90]): continue
        lines=[NORM(l) for l in txt.splitlines()]
        for li,line in enumerate(lines):
            toks=line.split(); yi=None
            for i,t in enumerate(toks):
                v=year_tok(t)
                if v: yi=i; yv=v; break
            if yi is None: continue
            pre=[n for n in (clean_num(t) for t in toks[:yi]) if n is not None]
            est=pre[-1] if pre and 1<=pre[-1]<=60 else None
            nums=[n for n in (clean_num(t.lstrip("£")) for t in toks[yi+1:]) if n is not None]
            if len(nums)<4:
                for j in (li-1,li+1):
                    if 0<=j<len(lines) and lines[j].strip() and not has_year(lines[j]):
                        c=nums_of(lines[j])
                        if len(c)>=4: nums=c; break
            tri=None
            for i in range(len(nums)-2):
                a,b,c=nums[i:i+3]
                if min(a,b,c)>=100:
                    if abs(a-(b+c))<=1: tri=("A",a,b,c,i); break      # exp, revenue, deficit (printed to whole pounds, so allow 1)
                    if abs(b-(a+c))<=1: tri=("B",b,a,c,i); break      # revenue, exp, deficit
            if not tri: 
                rows.append(dict(est=est,year=yv,report=ry,vol=vol,pdf_page=pg,ok=False,nums=nums,line=line.strip()[:110])); continue
            lay,exp,rev,dep,i=tri
            rec=dict(est=est,year=yv,report=ry,vol=vol,pdf_page=pg,ok=True,layout=lay,expenditure=exp,revenue=rev,deficit=dep,nums=nums)
            if lay=="A" and i>=2 and abs(nums[i-2]+nums[i-1]-exp)<=1: rec["extra_check"]=True
            if lay=="B" and i>=1 and nums[0]>=100000:
                rec["bathers"]=nums[0]
                if i>=2 and nums[1]>=10000: rec["washers"]=nums[1]
                rest=nums[i+3:]; 
                if rest and rest[0]>=100000: rec["population"]=rest[0]
            rows.append(rec)
json.dump(rows,open("fin_rows.json","w")); 
ok=[r for r in rows if r["ok"]]; print(len(rows),"rows;",len(ok),"pass the expenditure = revenue + deficit check (within 1 pound)")
import collections; print("by layout",collections.Counter(r["layout"] for r in ok)); print("rows with bathers/washers:",sum(1 for r in ok if "bathers" in r))
