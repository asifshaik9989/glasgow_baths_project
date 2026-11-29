import json, csv, collections, re, subprocess
from common import REPORTS
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.worksheet.datavalidation import DataValidation

F="Arial"
hdr_font=Font(name=F,bold=True,color="FFFFFF",size=10); hdr_fill=PatternFill("solid",start_color="1F3864")
inp=Font(name=F,color="0000FF",size=10); blk=Font(name=F,size=10); bold=Font(name=F,bold=True,size=10)
yellow=PatternFill("solid",start_color="FFFF00")
thin=Side(style="thin",color="999999"); box=Border(left=thin,right=thin,top=thin,bottom=thin)
wrap=Alignment(wrap_text=True,vertical="top")
inv=json.load(open("inventory_rows.json"))
data=list(csv.DictReader(open("baths_long.csv")))
exc=list(csv.DictReader(open("data_exceptions.csv")))

wb=Workbook()
# ---------- Legend
ws=wb.active; ws.title="Legend"
L=[("Glasgow Baths and Wash-houses annual reports: inventory workbook (all six volumes, reports 1900 to 1961)",bold),
("Purpose: record what each report contains, to see which series run 1900 to 1960 and which are usable.",blk),("",blk),
("Sheets",bold),
("Summary: counts calculated from the Inventory sheet.",blk),
("Volumes: one row per PDF volume (all six inventoried).",blk),
("Inventory: one row per table per report page for reports 1900 to 1961 (PDF volumes 1 to 6).",blk),
("Series_Shortlist: one row per extracted series, with coverage of the 1900 to 1960 target period (formulas).",blk),
("Exceptions: figures that could not be validated and need a manual check against the page image.",blk),("",blk),
("Conventions",bold),
("Blue text = values entered from the analysis. Black text = formulas or fixed labels. Yellow fill = still to fill.",blk),
("Report year = the year ended 31 May (for example, the report for year ending 31 May 1908 is report year 1908).",blk),
("PDF page = page number in the PDF viewer. Printed page = number printed on the page (blank where it could not be read). They differ because the archive removed blank pages.",blk),
("Legibility = how noisy the OCR text layer is on that page: the share of numeric tokens that mix digits and letters. Good = 2% or less, Fair = over 2% up to 6%, Poor = over 6%, n/a = too few numbers to score. It measures text-layer noise, not accuracy.",blk),
("Table detection is by heading text in the OCR layer, so a table whose heading is damaged by OCR can be missed (a gap in a table type across years may be a detection miss, not a missing table). Narrative pages are not listed. The wartime reports (1941 to 1945) are short and lack many tables.",blk),
("Volume 1 PDF pages 3 to 46 hold the 1891 and 1892 reports (pre-1900) and are not yet inventoried.",blk),
("Pages in report 1916 (PDF vol 2, p179) show the swimming table heading year as 1915 on the scan; it is filed under 1916 because it sits in the 1916 report and its totals differ from the 1915 table.",blk),
("Coverage on Series_Shortlist counts years inside 1900 to 1960 only. Citywide series are extracted for all years; per-facility series are extracted for 1900 to 1917 (plus a few later years), so their coverage is low.",blk),
("",blk),("Source",bold),
("https://www.bathsandwashhouses.co.uk/archive/your-local-buildings/glasgow/glasgow-corporation-baths-and-wash-houses-annual-reports/",blk)]
for i,(t,f) in enumerate(L,1):
    c=ws.cell(row=i,column=1,value=t); c.font=f; c.alignment=wrap
ws.column_dimensions["A"].width=130

# ---------- Volumes
wv=wb.create_sheet("Volumes")
vh=["Volume","Years covered","File name","URL","Total PDF pages","Reports inventoried","Pages scored Good / Fair / Poor","Status","Scan quality notes"]
base="https://www.bathsandwashhouses.co.uk/wp-content/uploads/2025/07/"
names={1:"Glasgow-Baths-Department-Reports-1891-1892-Annual-Reports-1900-1907.pdf",2:"Glasgow-Baths-Department-Annual-Reports-1908-1917.pdf",
3:"Glasgow-Baths-Department-Annual-Reports-1918-1927.pdf",4:"Glasgow-Baths-Department-Annual-Reports-1928-1940.pdf",
5:"Glasgow-Baths-Department-Annual-Reports-1941-1951.pdf",6:"Glasgow-Baths-Department-Annual-Reports-1952-1961.pdf"}
yrs={1:"1891, 1892 and 1900-1907",2:"1908-1917",3:"1918-1927",4:"1928-1940",5:"1941-1951",6:"1952-1961"}
def npages(fn):
    for base in ("/mnt/user-data/uploads/",""):
        try:
            o=subprocess.run(["pdfinfo",base+fn],capture_output=True,text=True).stdout
            m=re.search(r"Pages:\s+(\d+)",o)
            if m: return int(m.group(1))
        except Exception: pass
    return None
vols=[(n,yrs[n],names[n],npages(names[n])) for n in range(1,7)]
for j,h in enumerate(vh,1):
    c=wv.cell(row=1,column=j,value=h); c.font=hdr_font; c.fill=hdr_fill; c.alignment=wrap; c.border=box
for i,(n,yrs,fn,pp) in enumerate(vols,2):
    pages={}
    for r in inv:
        if r["volume"]==n: pages[r["pdf_page"]]=r["legibility"]
    cnt=collections.Counter(pages.values())
    done = True
    ry=[y for y,(v,a,b) in REPORTS.items() if v==n]; rep=f"{min(ry)}-{max(ry)}"
    vals=[n,yrs,fn,base+fn,pp,rep if done else None,
          f'{cnt["Good"]} / {cnt["Fair"]} / {cnt["Poor"]}' if done else None,
          "Inventoried (1900 onwards; 1891-1892 pages not inventoried)" if n==1 else "Inventoried",
          "Text layer present (ABBYY FineReader OCR). OCR slips such as S for 8 occur; table layouts change over the decades."]
    for j,v in enumerate(vals,1):
        c=wv.cell(row=i,column=j,value=v); c.border=box; c.alignment=wrap
        c.font=blk if j in (1,2,3,4) else inp
        if v is None: c.fill=yellow
for col,w in zip("ABCDEFGHI",[8,26,58,88,12,16,22,30,60]): wv.column_dimensions[col].width=w
wv.freeze_panes="A2"

# ---------- Inventory
wi=wb.create_sheet("Inventory")
ih=["Report year","Volume","Table name","Scope","Facility","Frequency","Units","PDF page","Printed page","Legibility","Data years in table","In dataset?","Notes"]
for j,h in enumerate(ih,1):
    c=wi.cell(row=1,column=j,value=h); c.font=hdr_font; c.fill=hdr_fill; c.alignment=wrap; c.border=box
inv.sort(key=lambda r:(r["report_year"],r["pdf_page"],r["table"]))
for i,r in enumerate(inv,2):
    vals=[r["report_year"],r["volume"],r["table"],r["scope"],r["facility"],r["frequency"],r["units"],r["pdf_page"],r["printed_page"],r["legibility"],r["data_years"],r["extracted"],r["notes"]]
    for j,v in enumerate(vals,1):
        c=wi.cell(row=i,column=j,value=v); c.font=inp; c.border=box; c.alignment=wrap
last=len(inv)+1
for col,w in zip("ABCDEFGHIJKLM",[11,8,62,13,22,16,26,10,11,11,22,12,40]): wi.column_dimensions[col].width=w
wi.freeze_panes="A2"; wi.auto_filter.ref=f"A1:M{last}"
rng=lambda col: f"{col}2:{col}{last+200}"
for formula,col in [('"Citywide,Facility,Other cities"',"D"),('"Monthly,Quarterly,Annual,Annual (snapshot),Weekly sample"',"F"),
                    ('"Good,Fair,Poor,n/a"',"J"),('"Yes,Partly,Not yet"',"L")]:
    dv=DataValidation(type="list",formula1=formula,allow_blank=True); wi.add_data_validation(dv); dv.add(rng(col))

# ---------- Series_Shortlist
wsr=wb.create_sheet("Series_Shortlist")
wsr["A1"]="Target period (first year, last year)"; wsr["A1"].font=bold
wsr["B1"]=1900; wsr["C1"]=1960; wsr["B1"].font=inp; wsr["C1"].font=inp
wsr["A2"]="Years in target period"; wsr["A2"].font=bold; wsr["B2"]="=C1-B1+1"; wsr["B2"].font=blk
wsr["A3"]="Threshold for 'meets coverage'"; wsr["A3"].font=bold; wsr["B3"]=0.9; wsr["B3"].font=inp; wsr["B3"].number_format="0%"
wsr["D1"]="Working assumptions: 1900 to 1960 inclusive (project outline); 90% screening threshold to be agreed with the supervisor."; wsr["D1"].font=blk
wsr["D2"]="Citywide series cover all six volumes; per-facility series only reach 1917 (plus some later years), so their coverage is low."; wsr["D2"].font=blk
sh=["Series","Scope","Facility","Frequency","Years with data (count)","Coverage of target period","Meets coverage threshold?","Per-facility series?","First year","Last year","Comment"]
for j,h in enumerate(sh,1):
    c=wsr.cell(row=5,column=j,value=h); c.font=hdr_font; c.fill=hdr_fill; c.alignment=wrap; c.border=box
groups=collections.defaultdict(set)
for r in data: groups[(r["series"],r["facility"])].add(int(r["date"][:4]))
allexc=collections.defaultdict(set)
for e in exc:
    if e["facility"]!="(year level)" : allexc[(e["series"],e["facility"])].add(int(e["year"]))
order=[(n,"Citywide") for n in ("Bathers (all establishments)","Washers (all wash-houses)","Population (as printed in reports)","Revenue (GBP)","Total expenditure (GBP)","Deficit met from rates (GBP)","Establishments (baths and wash-houses, yearly summary table)","Bathing establishments working (cumulative bathers table)","Bathers (five older establishments only)")]
rest=sorted(k for k in groups if k not in order)
r0=6
for i,k in enumerate(order+rest):
    yrs=sorted(y for y in groups[k] if 1900<=y<=1960); allys=sorted(groups[k])
    fac=k[1]; scope="Citywide" if fac=="Citywide" else "Facility"
    inside=[y for y in range(min(allys),max(allys)+1)]
    gaps=[y for y in inside if y not in groups[k]]
    cm=[]
    outside=[y for y in allys if y<1900 or y>1960]
    if outside: cm.append("also outside the target period: "+", ".join(f"{a}-{b}" if a!=b else str(a) for a,b in [(min(o),max(o)) for o in ([y for y in outside if y<1900],[y for y in outside if y>1960]) if o]))
    if gaps: cm.append("gap years in range: "+", ".join(map(str,gaps)))
    ex=sorted(allexc.get(k,[]))
    if ex: cm.append("unvalidated (see Exceptions): "+", ".join(map(str,ex)))
    if k[0].startswith("Bathers (five"): cm.append("like-for-like series, only 1898 to 1902 published")
    if k[0].startswith("Washers (wash-house)") and k[1]!="Citywide": cm.append("years validated by summing to the citywide total")
    row=r0+i
    vals=[k[0],scope,fac if fac!="Citywide" else "n/a","Annual",len(yrs),None,None,"Yes" if fac!="Citywide" else "No",min(allys),max(allys),"; ".join(cm)]
    for j,v in enumerate(vals,1):
        c=wsr.cell(row=row,column=j,value=v); c.border=box; c.alignment=wrap; c.font=inp
    wsr.cell(row=row,column=6,value=f'=IF(E{row}="","",E{row}/$B$2)').font=blk
    wsr.cell(row=row,column=6).number_format="0.0%"
    wsr.cell(row=row,column=7,value=f'=IF(F{row}="","",IF(F{row}>=$B$3,"Yes","No"))').font=blk
lastS=r0+len(order+rest)-1
for col,w in zip("ABCDEFGHIJK",[40,11,18,11,14,14,16,13,10,10,70]): wsr.column_dimensions[col].width=w
wsr.freeze_panes="A6"
dv=DataValidation(type="list",formula1='"Yes,No"',allow_blank=True); wsr.add_data_validation(dv); dv.add(f"H6:H{lastS+100}")

# ---------- Exceptions
we=wb.create_sheet("Exceptions")
eh=["Series","Facility","Year (ended 31 May)","Value read (if any)","Reason","Where to check","Resolved? (yes/no)","Corrected value (after checking the page)"]
for j,h in enumerate(eh,1):
    c=we.cell(row=1,column=j,value=h); c.font=hdr_font; c.fill=hdr_fill; c.alignment=wrap; c.border=box
for i,e in enumerate(exc,2):
    vals=[e["series"],e["facility"],int(e["year"]),int(e["value"]) if e["value"] else None,e["reason"],e["source"],None,None]
    for j,v in enumerate(vals,1):
        c=we.cell(row=i,column=j,value=v); c.border=box; c.alignment=wrap; c.font=inp if j<=6 else inp
        if j>=7: c.fill=yellow
        if j==4 and v is not None: c.number_format="#,##0"
for col,w in zip("ABCDEFGH",[30,18,12,14,70,22,14,22]): we.column_dimensions[col].width=w
we.freeze_panes="A2"

# ---------- Summary (formulas)
wsu=wb.create_sheet("Summary",1)
wsu["A1"]="Summary of the inventory (formulas read the Inventory sheet)"; wsu["A1"].font=bold
items=[("Inventory rows (table x page)",f"=COUNTA(Inventory!C2:C{last})"),
("Inventory rows on pages scored Good",f'=COUNTIF(Inventory!J2:J{last},"Good")'),("Inventory rows on pages scored Fair",f'=COUNTIF(Inventory!J2:J{last},"Fair")'),
("Inventory rows on pages scored Poor",f'=COUNTIF(Inventory!J2:J{last},"Poor")'),("Inventory rows on pages scored n/a",f'=COUNTIF(Inventory!J2:J{last},"n/a")'),
("Table rows fully in the dataset",f'=COUNTIF(Inventory!L2:L{last},"Yes")'),("Table rows not yet extracted",f'=COUNTIF(Inventory!L2:L{last},"Not yet")'),
("Citywide table rows",f'=COUNTIF(Inventory!D2:D{last},"Citywide")'),("Per-facility table rows",f'=COUNTIF(Inventory!D2:D{last},"Facility")'),
("Series in Series_Shortlist",f"=COUNTA(Series_Shortlist!A{r0}:A{lastS})"),("Unvalidated items on the Exceptions sheet",f"=COUNTA(Exceptions!A2:A{len(exc)+1})")]
for i,(lab,fm) in enumerate(items,3):
    wsu.cell(row=i,column=1,value=lab).font=blk; c=wsu.cell(row=i,column=2,value=fm); c.font=blk
wsu.column_dimensions["A"].width=48; wsu.column_dimensions["B"].width=14
wb.save("inventory_table.xlsx"); print("saved; inventory rows",len(inv),"series rows",len(order+rest),"exceptions",len(exc))
