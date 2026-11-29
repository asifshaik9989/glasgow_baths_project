import re, difflib, io

REPORTS = {  # report year (year ended 31 May) -> (volume, first pdf page, last pdf page)
 1900:(1,47,77), 1901:(1,78,93), 1902:(1,94,111), 1903:(1,112,128), 1904:(1,129,144),
 1905:(1,145,161), 1906:(1,162,178), 1907:(1,179,197),
 1908:(2,3,21), 1909:(2,22,40), 1910:(2,41,60), 1911:(2,61,80), 1912:(2,81,101),
 1913:(2,102,122), 1914:(2,123,143), 1915:(2,144,164), 1916:(2,165,185), 1917:(2,186,205),
}
REPORTS.update({
 1918:(3,3,22), 1919:(3,23,42), 1920:(3,43,62), 1921:(3,63,82), 1922:(3,83,102),
 1923:(3,103,122), 1924:(3,123,142), 1925:(3,143,162), 1926:(3,163,182), 1927:(3,183,202),
 1928:(4,3,22), 1929:(4,23,42), 1930:(4,43,62), 1931:(4,63,82), 1932:(4,83,102), 1933:(4,103,122),
 1934:(4,123,142), 1935:(4,143,162), 1936:(4,163,182), 1937:(4,183,202), 1938:(4,203,222),
 1939:(4,223,242), 1940:(4,243,263),
 1941:(5,2,11), 1942:(5,12,16), 1943:(5,17,24), 1944:(5,25,32), 1945:(5,33,40), 1946:(5,41,60),
 1947:(5,61,80), 1948:(5,81,102), 1949:(5,103,122), 1950:(5,123,153), 1951:(5,154,172),
 1952:(6,2,20), 1953:(6,21,39), 1954:(6,40,58), 1955:(6,59,77), 1956:(6,78,101), 1957:(6,102,125),
 1958:(6,126,149), 1959:(6,150,173), 1960:(6,174,196), 1961:(6,197,219),
})
def load():
    d = {}
    for v, fn in ((1,"v1.txt"),(2,"v2.txt"),(3,"v3.txt"),(4,"v4.txt"),(5,"v5.txt"),(6,"v6.txt")):
        d[v] = open(fn, encoding="utf-8", errors="replace").read().split("\f")
    return d

_FIX = str.maketrans({"S":"8","I":"1","l":"1","O":"0","o":"0","G":"6","B":"8","Z":"2","|":"1"})
def clean_num(tok):
    """Return int or None. Accepts digits with , or . thousands separators and common OCR letter slips."""
    t = tok.strip().strip("*•.,;:()[]'\"`")
    if not t: return None
    digits = sum(ch.isdigit() for ch in t)
    conf = sum(ch in "SIlOoGBZ|" for ch in t)
    if digits + conf != len(t.replace(",","").replace(".","")) : return None
    if digits == 0: return None
    t = t.translate(_FIX)
    if re.fullmatch(r"\d{1,3}([.,]\d{3})+", t):
        return int(re.sub(r"[.,]", "", t))
    if re.fullmatch(r"\d+", t):
        return int(t)
    return None

FACILITIES = ["Plantation","Cowcaddens","Oatlands","Mile End","Shettleston","Whiteinch","Calton","Govan (Ibrox)","Govan (Central)","Greenhead","Woodside","Cranstonhill","Townhead","Gorbals","Hutchesontown","Springburn",
 "Maryhill","Kennedy Street","Stobcross","Bain Square","Whitevale","Dalmarnock","Kinning Park",
 "Parkhead","Springbank","Govan","Pollokshaws","Garngad","Partick","Kingston","Govanhill"]
_canon = {re.sub(r"[^a-z]","",f.lower()): f for f in FACILITIES}
_alias = {"northwoodside":"Woodside","nwoodside":"Woodside","ibrox":"Govan (Ibrox)","govanibrox":"Govan (Ibrox)",
          "govancentral":"Govan (Central)","govanibroxo":"Govan (Ibrox)"}
_JUNK = {"none","is","o","f","t","-","—","_","..",".","*"}
def _canon_one(name):
    k = re.sub(r"[^a-z]","",name.lower())
    if len(k) < 4: return None
    if k in _alias: return _alias[k]
    if k in _canon: return _canon[k]
    m = difflib.get_close_matches(k, list(_canon)+list(_alias), n=1, cutoff=0.74)
    if not m: return None
    return _alias.get(m[0]) or _canon[m[0]]
def canon_fac(raw):
    toks = raw.split()
    for k in range(len(toks), 0, -1):
        if k < len(toks) and toks[k].lower().strip(".,") not in _JUNK and len(toks[k])>1: break
        r = _canon_one(" ".join(toks[:k]))
        if r: return r
    return _canon_one(raw)
def year_tok(t, lo=1886, hi=1961):
    """4-character year token with no thousands separator (OCR slips fixed)."""
    t2 = t.strip(".,;:'\"`*•()[]")
    if len(t2)!=4 or not re.fullmatch(r"[0-9SIlOoGB]{4}", t2): return None
    v = clean_num(t2)
    return v if v is not None and lo<=v<=hi else None
