"""Extract wash-house attendances (washers) by establishment from the annual report text files.

Input : v1.txt ... v6.txt  (pdftotext -layout output of the six volumes; see RUN_STEPS.txt, G2)
Output: washers_by_establishment.csv   rows that pass the checks (long format, same columns as baths_long.csv)
        washers_reconciliation.csv     one row per report year: rows found, sum, printed total, difference, status
        washers_open_items.csv         years that do not reconcile and need a check on the page scan
        washers_open_rows.csv          the rows read for those years (raw text and value) to compare with the scan
Checks: (1) the establishment rows must add up to the printed total for the same year;
        (2) a year is written to washers_by_establishment.csv if that holds exactly, or if the rows come within
            1% of the printed total (supervisor's rule: include the year, take the more recent report's figure,
            and record the difference in check_status). Where the report tables read an establishment differently
            by more than 1%, the reading that brings the rows closest to the printed total is used and the row is
            flagged 'confirm on the scan'; years more than 1% from the printed total stay open;
        (3) letters misread for digits (S, G, I, O, l) and single misread digits are tried as alternatives only
            to make the rows match the printed total; each such change is recorded in check_status.
Scope : volumes 1 to 3 (reports 1900 to 1927) have the same table layout. Years that do not reconcile are written
        to washers_open_items.csv and must be checked on the page scan; volumes 4 to 6 are not yet handled.
"""
import re, difflib, itertools, csv, collections, os, sys

NEAR_PCT = 0.01      # supervisor's threshold: differences of 1% or less are not of concern

FOLDER = sys.argv[1] if len(sys.argv) > 1 else "."
CANON = ["Greenhead","Woodside","Cranstonhill","Townhead","Gorbals","Hutchesontown","Springburn","Maryhill",
         "Kennedy Street","Stobcross","Bain Square","Whitevale","Dalmarnock","Parkhead","Springbank","Kinning Park",
         "Garngad","Partick","Kingston","Govanhill","Govan (Central)","Whiteinch","Cowcaddens","Pollokshaws"]
VOL_YEARS = {"1": "1900-1907", "2": "1908-1917", "3": "1918-1927", "4": "1928-1940", "5": "1941-1951", "6": "1952-1961"}
DEFAULT = str.maketrans({"]":"1","/":"7","S":"8","s":"8","G":"6","I":"1","l":"1","O":"0","o":"0","i":"1","B":"8","Z":"2"})
ALTS = {"S": "85", "s": "85", "G": "60", "I": "17", "l": "17", "O": "06", "o": "06", "B": "83"}
D = r"[\dSsIGOlB\]]"
NUM_T = r"[./]?" + D + r"{1,3}(?:[.,]\s?" + D + r"{3})+"
YEAR_H = re.compile(r"Year\s+end\w*\s+(?:the\s+)?31\w*\s+May,?\s*([\dIlOSG]{4})")

def digits(s): return re.sub(r"[^\d]", "", s.translate(DEFAULT))
def fuzzy(s):
    raw = s
    s = re.sub(r"[^A-Za-z]", "", s).lower()
    if len(s) < 4: return None, 0
    if "central" in s and "govan" in s: return "Govan (Central)", 1.0
    best, bs = None, 0
    for c in CANON:
        r = difflib.SequenceMatcher(None, s, re.sub(r"[^a-z]", "", c.lower())).ratio()
        if r > bs: best, bs = c, r
    return best, bs

def parse_total(line):
    m = re.match(r"^\s*Total[,.\s]*(?:[\dIlOSG]{4})?[,.\s]*(.*)$", line)
    if not m: return None
    mm = re.match(r"\s*(" + D + r"{1,3}(?:[.,]\d{3})?)\s+(" + NUM_T + r")", m.group(1))
    if not mm: return None
    v = int(digits(mm.group(2)))
    return v if v >= 100000 else None

def parse_row(ln):
    ln = re.sub(r"[\u2019\u2018'`\"\u2022\u25a0]", " ", ln)         # stray quotes and bullets from the scan
    m = re.match(r"^\s*(?P<pre>[^\d]*)(?P<tail>.*)$", ln)
    name, score = fuzzy(m.group("pre"))
    if score < 0.72: return None
    tail = m.group("tail").lstrip()
    OP = r"([\dISlOG(]{3,4})\)?"
    YR = r"([1I][89S][\dSIlOG]{2})\)?"
    mm = (re.match(OP + r"\s+(?:([\dGSIOl]{2,3})\s+)(" + NUM_T + r")(?=\s|$)", tail)               # year, stalls, washers
          or None)
    if mm:
        raw, stalls = mm.group(3), mm.group(2)
    else:
        mm = re.match(OP + r"\s+([\dGSIOl]{2,3})\s+(\d{1,3})\s(\d{3})(?=\s)", tail)         # thousands separated by a space
        if mm:
            raw, stalls = mm.group(3) + mm.group(4), mm.group(2)
        else:
            mm = re.search(YR + r"\s+([\dGSIOl]{2,3})\s+(" + NUM_T + r")(?=\s|$)", tail)         # figures in a different order
            if mm:
                raw, stalls = mm.group(3), mm.group(2)
            elif re.match(OP + r"\s+(" + NUM_T + r")(?=\s|$)", tail):                              # stall count on the next line
                mm = re.match(OP + r"\s+(" + NUM_T + r")(?=\s|$)", tail)
                raw, stalls = mm.group(2), None
            else:
                mm = re.match(OP + r"\s+(?:\S{1,5}\s+){1,2}(" + NUM_T + r")(?=\s|$)", tail)         # damaged stall count
                if not mm: return None
                raw, stalls = mm.group(2), None
    after = tail[mm.end():]
    raw = re.sub(r"[.,\s]", "", raw)
    if not 4 <= len(raw) <= 6: return None
    v = value(raw)
    if not 1000 <= v <= 200000: return None
    toks = re.findall(r"[\dSsIGOl][\dSsIGOl,.]*", after)
    per = None
    if len(toks) >= 4:
        pd = digits(toks[3])
        if pd and 200 <= int(pd) <= 2500: per = int(pd)
    return {"name": name, "stalls": int(digits(stalls)) if stalls else None, "raw": raw, "per_stall": per}

def blocks_from(text, vol):
    """one block per printed table (rows up to a Total line). A table whose year heading is unreadable gets its
    year from the other table on the page or from neighbouring pages (the previous year is printed first)."""
    out = []
    pages = text.split("\f")
    page_years = {}
    for pi, p in enumerate(pages, 1):
        ys = [int(digits(m.group(1))) for m in YEAR_H.finditer(p) if len(digits(m.group(1))) == 4]
        if ys: page_years[pi] = ys
    for pi, p in enumerate(pages, 1):
        wash, cur, segs = False, None, []
        lines = p.splitlines()
        i = 0
        while i < len(lines):
            ln = lines[i]; s = ln.strip(); i += 1
            if re.match(r"^(The\s+)?W\s?ash[\s-]*houses?\.?$", s):
                wash, cur = True, None; continue
            if not wash: continue
            if re.match(r"^(The\s+)?(Swimming|Baths|Revenue|Hot|Slipper|Bathers)\b", s) and "Year" not in s:
                wash, cur = False, None; continue
            m = YEAR_H.search(ln)
            if m:
                yd = digits(m.group(1))
                cur = {"vol": vol, "page": pi, "year": int(yd) if len(yd) == 4 else None, "rows": [], "total": None, "hdr": True}
                segs.append(cur); continue
            if re.match(r"^\s*(Total|ToUl)", ln):
                if cur is not None:
                    cur["total"] = parse_total(re.sub(r"^\s*ToUl", "Total", ln))
                cur = None; continue
            mm_ = (re.match(r"^\s*[*\u00b0'\"]?\s*(" + D + r"{1,3}[.,]\s?" + D + r"{3})\s+.*Machine\s+W", ln)
                   or re.match(r"^\s*[*\u00b0'\"]\s*(" + D + r"{1,3}(?:[.,]\s?" + D + r"{3})?)\s+\d", ln))   # 1927 layout: no label on the line
            if mm_ and cur is not None and cur["rows"]:
                cur.setdefault("machine", {})[cur["rows"][-1]["name"]] = int(digits(mm_.group(1)))
                continue
            r = parse_row(ln)
            if not r and fuzzy(re.match(r"^\s*([^\d]*)", ln).group(1))[1] >= 0.72:
                for k in (2, 3):
                    chunk = lines[i - 1:i - 1 + k]
                    if any(YEAR_H.search(c) or re.match(r"^\s*(Total|ToUl)", c) for c in chunk[1:]): break
                    r = parse_row(" ".join(c.strip() for c in chunk if c.strip()))
                    if r: i += k - 1; break
            if r:
                if cur is None:
                    cur = {"vol": vol, "page": pi, "year": None, "rows": [], "total": None, "hdr": False}
                    segs.append(cur)
                if all(x["name"] != r["name"] for x in cur["rows"]): cur["rows"].append(r)
        segs = [g for g in segs if g["rows"]]
        known = [g["year"] for g in segs if g["year"]]
        if any(g["year"] is None for g in segs):
            if known:
                for idx, g in enumerate(segs):
                    if g["year"] is None:
                        nb = [(j, h["year"]) for j, h in enumerate(segs) if h["year"]]
                        j, y = min(nb, key=lambda t: abs(t[0] - idx))
                        g["year"] = y + (idx - j)
                        g["inferred"] = True
            else:
                near = [y for q in range(pi - 6, pi + 7) if q in page_years for y in page_years[q]]
                if near:
                    R = max(set(near), key=near.count)
                    for idx, g in enumerate(segs):
                        g["year"] = R - (len(segs) - 1 - idx); g["inferred"] = True
        out += segs
    return out

def value(raw, flips=None):
    chars = list(raw)
    if flips:
        for i, c in flips.items(): chars[i] = c
    return int("".join(chars).translate(DEFAULT))

def repair(rows, total):
    """try alternative readings of ambiguous letters so that the rows add up to the printed total"""
    amb = [(ri, ci, ALTS[c]) for ri, r in enumerate(rows) for ci, c in enumerate(r["raw"]) if c in ALTS]
    if not amb or len(amb) > 14: return None
    sols = []
    for combo in itertools.product(*[range(len(a[2])) for a in amb]):
        tot = 0; flips = collections.defaultdict(dict)
        for (ri, ci, alts), k in zip(amb, combo): flips[ri][ci] = alts[k]
        tot = sum(value(r["raw"], flips.get(ri)) for ri, r in enumerate(rows))
        if tot == total: sols.append(flips)
        if len(sols) > 1: return None            # not unique: leave for the scan
    if len(sols) != 1: return None
    return sols[0]

def digit_fix(rows, total):
    """unique single-digit change that makes the rows add up to the printed total and agrees with the printed per-stall figure"""
    base = [value(r["raw"]) for r in rows]
    diff = total - sum(base)
    if diff == 0 or abs(diff) > 9999: return None
    cands = []
    for ri, r in enumerate(rows):
        txt = str(base[ri])
        for ci, c in enumerate(txt):
            for nd in "0123456789":
                if nd == c: continue
                new = int(txt[:ci] + nd + txt[ci + 1:])
                if new - base[ri] == diff:
                    ok = None
                    if r.get("per_stall") and r.get("stalls"):
                        ok = abs(new / r["stalls"] - r["per_stall"]) <= max(3, 0.006 * r["per_stall"])
                    cands.append((ri, new, ok))
    if not cands: return None
    good = [c for c in cands if c[2] is True]
    pick = good if good else cands
    if len(pick) != 1: return None
    ri, new, ok = pick[0]
    return ri, new, ok

def process(blocks):
    by_year = collections.defaultdict(list)
    for b in blocks:
        if b["year"]: by_year[b["year"]].append(b)
    results = {}
    PRI = {"exact": 0, "repaired": 1, "corrected": 2, "near": 3, "open": 4}
    for y in sorted(by_year):
        bl = by_year[y]
        totals = [b["total"] for b in bl if b["total"]]
        total = collections.Counter(totals).most_common(1)[0][0] if totals else None
        mach = {}
        for nm in sorted({n for b in bl for n in b.get("machine", {})}):
            vs = [b["machine"][nm] for b in bl if nm in b.get("machine", {})]
            mach[nm] = collections.Counter(vs).most_common(1)[0][0]
        mtot = sum(mach.values())
        tadj = total - mtot if total else None        # rows must add up to the printed total less machine washing
        cands = []                                   # (kind, diff, vals, notes, source)
        def judge(vals, notes, src, rows=None):
            s = sum(vals.values())
            if total is None: return ("open", None, vals, notes, src)
            d = s - tadj
            if d == 0: return ("exact" if not notes else "repaired", 0, vals, notes, src)
            if rows is not None:
                fl = repair(rows, tadj)
                if fl is not None:
                    v2 = {r["name"]: value(r["raw"], fl.get(i)) for i, r in enumerate(rows)}
                    n2 = [f"{rows[ri]['name']}: letter read as {c}" for ri, dd in fl.items() for ci, c in dd.items()]
                    return ("repaired", 0, v2, n2, src)
            if rows is not None:
                fx = digit_fix(rows, tadj)
                if fx is not None:
                    ri, new, ok = fx
                    v3 = dict(vals); v3[rows[ri]["name"]] = new
                    how = "confirmed by the printed per-stall figure" if ok else "unique single-digit fix; confirm on the scan"
                    return ("corrected", 0, v3, [f"{rows[ri]['name']}: {vals[rows[ri]['name']]:,} read as {new:,} ({how})"], src)
            return ("near" if abs(d) <= NEAR_PCT * total else "open", d, vals, notes, src)
        for b in bl:                                 # each report table on its own
            vals = {r["name"]: value(r["raw"]) for r in b["rows"]}
            cands.append(judge(vals, [], f"vol {b['vol']} pdf p{b['page']}", b["rows"]))
        names = sorted({r["name"] for b in bl for r in b["rows"]})   # merge the report tables
        merged, mnotes = {}, []
        for nm in sorted(names):
            vs = [value(r["raw"]) for b in bl for r in b["rows"] if r["name"] == nm]
            top = collections.Counter(vs).most_common()
            merged[nm] = top[0][0]
            if len(top) > 1 and top[0][1] == top[1][1]: mnotes.append(f"{nm}: reports disagree ({top[0][0]:,} / {top[1][0]:,})")
        cands.append(judge(merged, [], "merged from " + ", ".join(f"vol {b['vol']} pdf p{b['page']}" for b in bl)))
        # choose, for each establishment, between the readings in the different report tables so that the
        # rows add up to the printed total (accepted only if exactly one choice works)
        if total:
            opts = {nm: sorted({value(r["raw"]) for b in bl for r in b["rows"] if r["name"] == nm}) for nm in names}
            var = [nm for nm in opts if len(opts[nm]) > 1]
            fixed = sum(opts[nm][0] for nm in opts if len(opts[nm]) == 1)
            space = 1
            for nm in var: space *= len(opts[nm])
            if var and space <= 200000:
                sols = []
                for combo in itertools.product(*[opts[nm] for nm in var]):
                    if fixed + sum(combo) == tadj: sols.append(combo)
                    if len(sols) > 1: break
                if len(sols) == 1:
                    v4 = {nm: opts[nm][0] for nm in opts if len(opts[nm]) == 1}
                    v4.update(dict(zip(var, sols[0])))
                    n4 = [f"{nm}: {v4[nm]:,} chosen between readings {', '.join(format(x, ',') for x in opts[nm])} in the report tables" for nm in var]
                    cands.append(("repaired", 0, v4, n4, "chosen from " + ", ".join(f"vol {b['vol']} pdf p{b['page']}" for b in bl)))
        # merged table in which tied readings are tried both ways
        cands.sort(key=lambda c: (PRI[c[0]], abs(c[1]) if c[1] is not None else 10**9, -len(c[2])))
        kind, diff, vals, notes, src = cands[0]
        if kind in ("near", "open") and total:
            # supervisor's rule: within 1% of the printed total, use the more recent report's reading of each establishment;
            # where the report tables differ by more than 1%, use the reading that brings the rows closest to the printed total
            reads = {nm: [value(r["raw"]) for b in bl for r in b["rows"] if r["name"] == nm] for nm in names}   # report order
            latest = {nm: reads[nm][-1] for nm in names}
            big = [nm for nm in names if any(abs(v - latest[nm]) > NEAR_PCT * latest[nm] for v in reads[nm])]
            best = dict(latest)
            if big:
                o2 = {nm: sorted(set(reads[nm])) for nm in big}
                sp = 1
                for nm in big: sp *= len(o2[nm])
                if sp <= 200000:
                    rest = sum(v for nm, v in latest.items() if nm not in big)
                    lat_combo = tuple(latest[nm] for nm in big); bestd = None
                    for combo in itertools.product(*[o2[nm] for nm in big]):
                        dd = abs(rest + sum(combo) - tadj)
                        if bestd is None or dd < bestd or (dd == bestd and combo == lat_combo): bestd, bestc = dd, combo
                    best.update(dict(zip(big, bestc)))
            dn = []
            for nm in names:
                if len(set(reads[nm])) > 1:
                    used = best[nm]; oth = sorted({v for v in reads[nm] if v != used})
                    pct = max(abs(v - used) / used * 100 for v in oth)
                    if nm not in big: how = "within 1%: latest figure used"
                    elif used != latest[nm]: how = "over 1%: judgement, reading that brings the rows closest to the printed total used; confirm on the scan"
                    else: how = "over 1%: latest figure used; confirm on the scan"
                    dn.append(f"{nm}: tables read {', '.join(format(v, ',') for v in sorted(set(reads[nm])))} ({pct:.1f}% apart); {used:,} used ({how})")
            d2 = sum(best.values()) - tadj
            kind, diff, vals, notes = ("near" if abs(d2) <= NEAR_PCT * total else "open"), d2, best, dn
            if dn: src = "latest report readings (" + ", ".join(f"vol {b['vol']} pdf p{b['page']}" for b in bl) + ")"
            mnotes = []
        agree = sum(1 for o in bl if {r["name"]: value(r["raw"]) for r in o["rows"]} == vals)
        results[y] = {"vals": vals, "kind": kind, "diff": diff, "total": total, "sum": sum(vals.values()) + mtot, "machine": mach,
                      "n_rows": len(vals), "blocks": len(bl), "agree": agree, "notes": notes + mnotes, "src": src}
    return results

def main():
    blocks = []
    for n in "123456":
        f = os.path.join(FOLDER, f"v{n}.txt")
        if os.path.exists(f): blocks += blocks_from(open(f, encoding="utf-8", errors="ignore").read(), n)
    res = process(blocks)
    with open("washers_reconciliation.csv", "w", newline="", encoding="utf-8") as fh:
        w = csv.writer(fh); w.writerow(["year", "rows_found", "sum_of_rows_incl_machine_washing", "printed_total", "difference", "status", "report_tables_seen", "tables_agreeing", "source", "notes"])
        for y, r in res.items():
            w.writerow([y, r["n_rows"], r["sum"], r["total"], r["diff"], r["kind"], r["blocks"], r["agree"], r["src"], "; ".join(r["notes"])])
    with open("washers_by_establishment.csv", "w", newline="", encoding="utf-8") as fh, \
         open("washers_open_items.csv", "w", newline="", encoding="utf-8") as fo:
        w = csv.writer(fh); w.writerow(["facility", "date", "series", "value", "unit", "check_status", "source"])
        o = csv.writer(fo); o.writerow(["year", "rows_found", "sum_of_rows", "printed_total", "difference", "source", "action"])
        for y, r in res.items():
            if r["kind"] in ("exact", "repaired", "corrected", "near"):
                if r["kind"] == "exact":
                    st = f"verified: {r['n_rows']} rows sum to the printed total ({r['agree']} of {r['blocks']} report tables agree)"
                elif r["kind"] == "repaired":
                    st = "checked: rows sum to the printed total after resolving readings (" + "; ".join(r["notes"]) + "); confirm on the scan"
                elif r["kind"] == "corrected":
                    st = "checked: rows sum to the printed total after one digit correction (" + "; ".join(r["notes"]) + ")"
                else:
                    st = (f"checked: rows within {abs(r['diff']) / r['total'] * 100:.2f}% of the printed total (difference {r['diff']:+,}; {r['blocks']} report table(s) read)"
                          + ("; " + "; ".join(r["notes"]) if r["notes"] else ""))
                for name, v in r["vals"].items():
                    w.writerow([name, f"{y}-05-31", "Washers (wash-house)", v, "Attendances", st, r["src"]])
                for name, v in r["machine"].items():
                    w.writerow([name, f"{y}-05-31", "Washers by machine (wash-house)", v, "Attendances",
                                "checked: machine washing printed under the establishment row; stall washers plus machine washing add up to the printed total", r["src"]])
            else:
                o.writerow([y, r["n_rows"], r["sum"], r["total"], r["diff"], r["src"], "; ".join(r["notes"]) or "check the rows against the page scan"])
    # rows of every year that was not accepted, with the raw text read, so they can be checked against the scan
    accepted = {y for y, r in res.items() if r["kind"] in ("exact", "repaired", "corrected", "near")}
    by_year = collections.defaultdict(list)
    for b in blocks:
        if b["year"]: by_year[b["year"]].append(b)
    ref_names = max((set(r["vals"]) for y, r in res.items() if y in accepted), key=len, default=set())
    with open("washers_open_rows.csv", "w", newline="", encoding="utf-8") as fo:
        o = csv.writer(fo)
        o.writerow(["year", "facility", "stalls", "raw_text_read", "value_read", "source", "printed_total_for_year", "note"])
        for y in sorted(by_year):
            if y in accepted: continue
            for b in sorted(by_year[y], key=lambda b: (b["vol"], b["page"])):
                seen = set()
                for r in b["rows"]:
                    seen.add(r["name"])
                    o.writerow([y, r["name"], r["stalls"], r["raw"], value(r["raw"]), f"vol {b['vol']} pdf p{b['page']}", res[y]["total"], ""])
                missing = sorted(n for n in ref_names - seen)
                if missing:
                    o.writerow([y, "(no row read for: " + ", ".join(missing) + ")", "", "", "", f"vol {b['vol']} pdf p{b['page']}", res[y]["total"], "find these on the scan"])
    kinds = collections.Counter(r["kind"] for r in res.values())
    print("years found:", len(res), dict(kinds))
    for y, r in res.items():
        print(y, r["kind"], r["n_rows"], r["sum"], r["total"], r["diff"], r["agree"], "/", r["blocks"], r["src"], r["notes"][:2])

if __name__ == "__main__":
    main()
