import json, collections
C=json.load(open("city_rows2.json")); F=json.load(open("fin_rows.json"))
read=collections.defaultdict(lambda: collections.defaultdict(list))   # series -> year -> [(value,report,src)]
for r in C:
    n=r["nums"]
    if r["kind"]=="bathers":
        if n and n[0]>=100000: read["Bathers"][r["year"]].append((n[0],r["report"],"cum"))
        if len(n)>1 and n[1]>=100000: read["Population"][r["year"]].append((n[1],r["report"],"cum"))
    else:
        big=[i for i,x in enumerate(n) if x>=10000]
        if big:
            i=big[0]; read["Washers"][r["year"]].append((n[i],r["report"],"cum"))
            if i+1<len(n) and n[i+1]>=100000: read["Population"][r["year"]].append((n[i+1],r["report"],"cum"))
for r in F:
    if r.get("est") and r["year"]>=1886: read["Establishments"][r["year"]].append((r["est"],r["report"],"fin"))
    if not r["ok"]: continue
    y=r["year"]
    read["Expenditure"][y].append((r["expenditure"],r["report"],"fin")); read["Revenue"][y].append((r["revenue"],r["report"],"fin"))
    read["Deficit"][y].append((r["deficit"],r["report"],"fin"))
    if "bathers" in r: read["Bathers"][y].append((r["bathers"],r["report"],"fin"))
    if "washers" in r: read["Washers"][y].append((r["washers"],r["report"],"fin"))
    if "population" in r: read["Population"][y].append((r["population"],r["report"],"fin"))
final={}
for s,by in read.items():
    for y,lst in by.items():
        c=collections.Counter(v for v,_,_ in lst); (v,n),=c.most_common(1)
        others={k:m for k,m in c.items() if k!=v}; tie=any(m==n for m in others.values())
        rec=dict(value=v,votes=n,readings=len(lst),others=others,tie=tie)
        # genuine revision: two values with 3+ readings each, one only in earlier reports, the other only in later reports
        top=[(val,m) for val,m in c.most_common(2) if m>=3]
        if len(top)==2:
            ra=[rp for val,rp,_ in lst if val==top[0][0]]; rb=[rp for val,rp,_ in lst if val==top[1][0]]
            if max(ra)<min(rb) or max(rb)<min(ra):
                newer,older=(top[0][0],top[1][0]) if min(ra)>max(rb) else (top[1][0],top[0][0])
                nr=[rp for val,rp,_ in lst if val==newer]; orr=[rp for val,rp,_ in lst if val==older]
                rec.update(value=newer,votes=c[newer],revised_from=older,revised_in=min(nr),older_reports=f"{min(orr)} to {max(orr)}")
        final[(s,y)]=rec
json.dump({f"{k[0]}|{k[1]}":v for k,v in final.items()},open("city_consensus_all.json","w"))
for s in ("Bathers","Washers","Population","Expenditure","Revenue","Deficit","Establishments"):
    ys=sorted(y for (ss,y) in final if ss==s)
    weak=[(y,final[(s,y)]["votes"],final[(s,y)]["readings"],final[(s,y)]["others"]) for y in ys if final[(s,y)]["votes"]<2 or final[(s,y)]["tie"]]
    print(f"{s:12} years {ys[0]}-{ys[-1]} n={len(ys)} missing in range={[y for y in range(ys[0],ys[-1]+1) if y not in ys]}")
    print("    weak (votes<2 or tie):",weak)
