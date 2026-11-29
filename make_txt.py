import os, glob
try:
    import pymupdf as fitz   # current PyMuPDF name
except ImportError:
    import fitz               # older installs

root = os.path.dirname(os.path.abspath(__file__))
pdf_dir = os.path.join(root, "pdf")
out_dir = os.path.join(root, "scripts")
os.makedirs(out_dir, exist_ok=True)   # avoids FileNotFoundError on a fresh clone

# volume number -> text that identifies its file name
keys = {1: "1900-1907", 2: "1908-1917", 3: "1918-1927",
        4: "1928-1940", 5: "1941-1951", 6: "1952-1961"}

pdfs = glob.glob(os.path.join(pdf_dir, "*.pdf"))
print("PDFs found in", pdf_dir, ":", len(pdfs))

for n, key in keys.items():
    match = [p for p in pdfs if key in os.path.basename(p)]
    if not match:
        print(f"MISSING: volume {n} (no file name containing {key})")
        continue
    out = os.path.join(out_dir, f"v{n}.txt")
    with fitz.open(match[0]) as doc, open(out, "w", encoding="utf-8") as f:
        f.write("\f".join(p.get_text("text", sort=True) for p in doc))
        pages = len(doc)
    print(f"v{n}.txt written from {os.path.basename(match[0])}, {pages} pages")