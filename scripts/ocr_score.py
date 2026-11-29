"""Accuracy of the embedded text layer (ABBYY FineReader) against Tesseract OCR, scored against values read by eye on the page scans.

Usage (from the scripts folder; needs Poppler's pdftoppm and the Tesseract command-line program on the PATH, and the PDFs in ..\\pdf):
    py ocr_score.py
Ground truth: scan_checks.csv (washers values read on the page scans, rows checked against the printed totals and per-stall figures).
Pages scored: vol 2 pdf p79 (wash-houses, year ended 31 May 1910) and vol 3 pdf p197 (wash-houses, 1927).
Method: the same line reader is applied to each text source. For every establishment row it takes the washers figure
(third number after the name: opened, stalls, washers) and counts it correct only if it equals the scan value exactly.
Writes ..\\results\\ocr_accuracy.csv (one row per establishment, engine and page) and prints a summary.
"""
import os, re, csv, subprocess, difflib, tempfile, collections, sys
HERE = os.path.dirname(os.path.abspath(__file__)); PDF = os.path.join(HERE, "..", "pdf"); RES = os.path.join(HERE, "..", "results")
PAGES = [("vol 2 pdf p79", "Glasgow-Baths-Department-Annual-Reports-1908-1917.pdf", 79, "v2.txt", 1910),
         ("vol 3 pdf p197", "Glasgow-Baths-Department-Annual-Reports-1918-1927.pdf", 197, "v3.txt", 1927)]
truth = collections.defaultdict(dict)
with open(os.path.join(HERE, "scan_checks.csv"), encoding="utf-8") as fh:
    for r in csv.DictReader(fh):
        if r["series"] == "Washers (wash-house)": truth[int(r["year"])][r["facility"]] = int(r["scan_value"])
norm = lambda s: re.sub(r"[^a-z]", "", s.lower())

def read_lines(text, year, names):
    """washers figure per establishment, first table of the page only"""
    out = {}
    for ln in text.splitlines():
        m = re.match(r"^\W*([A-Za-z][A-Za-z .()\-]*?)[,.\s\-]*(?=[\d|\[(1lI][\d|)]*)", ln)
        head = re.match(r"^[^\d]*", ln).group(0)
        best = difflib.get_close_matches(norm(head), [norm(n) for n in names], n=1, cutoff=0.8)
        if not best or norm(head) == "": continue
        name = [n for n in names if norm(n) == best[0]][0]
        toks = [t for t in re.findall(r"[^\s|]+", ln[len(head):]) if re.search(r"\d", t)]
        if len(toks) < 3: continue
        w = toks[2]
        if len(re.sub(r"\D", "", w)) <= 2 and len(toks) > 3 and re.fullmatch(r"\d{3}", re.sub(r"\D", "", toks[3])): w += toks[3]
        digits = re.sub(r"\D", "", w)
        if name not in out and digits: out[name] = int(digits)
    return out

rows = []; summary = collections.defaultdict(lambda: [0, 0])
with tempfile.TemporaryDirectory() as tmp:
    for label, pdf, page, vtxt, year in PAGES:
        names = list(truth[year])
        base = os.path.join(tmp, f"p{page}")
        subprocess.run(["pdftoppm", "-f", str(page), "-l", str(page), "-r", "300", "-png", os.path.join(PDF, pdf), base], check=True)
        png = [os.path.join(tmp, f) for f in os.listdir(tmp) if f.startswith(f"p{page}") and f.endswith(".png")][0]
        sources = {"embedded text layer": open(os.path.join(HERE, vtxt), encoding="utf-8", errors="ignore").read().split("\f")[page - 1]}
        for psm in (6, 4):
            subprocess.run(["tesseract", png, os.path.join(tmp, f"t{page}_{psm}"), "--psm", str(psm)], check=True, capture_output=True)
            sources[f"Tesseract psm {psm}"] = open(os.path.join(tmp, f"t{page}_{psm}.txt"), encoding="utf-8", errors="ignore").read()
        for eng, text in sources.items():
            if year == 1910:                      # the page holds two tables: keep the 1910 one (up to the second 'Year ending' heading)
                parts = re.split(r"Year\s+(?:ending|ended)", text, flags=re.I); text = parts[1] if len(parts) > 1 else text
            got = read_lines(text, year, names)
            for n in names:
                ok = got.get(n) == truth[year][n]
                rows.append(dict(page=label, year=year, engine=eng, facility=n, scan_value=truth[year][n], read_value=got.get(n, ""), correct=int(ok)))
                summary[(label, eng)][0] += ok; summary[(label, eng)][1] += 1
with open(os.path.join(RES, "ocr_accuracy.csv"), "w", newline="", encoding="utf-8-sig") as fh:
    w = csv.DictWriter(fh, fieldnames=list(rows[0])); w.writeheader(); w.writerows(rows)
for (label, eng), (a, b) in summary.items(): print(f"{label:15} {eng:22} {a}/{b} washers figures exactly right")
