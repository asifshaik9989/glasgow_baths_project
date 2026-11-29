"""Swimming-pond total swimmers by establishment, report years 1925-1961 (text layer).  Output: ponds_auto.csv (accepted rows), ponds_open.csv (years needing the scan)
Method: the 'Total swimmers' figure of each row is the number just before the revenue (pounds, shillings, pence). Rows are paired with the establishment names in the
printed order. A year is accepted only when the number of totals equals the number of names found AND the totals sum to the printed 'Total(s)' line.
Names: Ibrox (Govan (Ibrox)) is stored as 'Govan', as in 1900-1924; Govan (Central) as 'Govan (Central)'."""
import re, pandas as pd
from common import REPORTS
T = {v: open(f'v{v}.txt', errors='replace').read().split('\f') for v in range(3, 7)}
NAMES = [('Greenhead', r'Greenhead'), ('Woodside', r'Woodside'), ('Cranstonhill', r'Cranstonhill'), ('Townhead', r'Town\s?head'), ('Gorbals', r'Gorbals'),
         ('Springburn', r'S[pv]ringburn'), ('Maryhill', r'Maryhill'), ('Whitevale', r'White\s?vale'), ('Kinning Park', r'Kinning\s+Park'), ('Govan', r'Ibrox'),
         ('Govanhill', r'Govanhill'), ('Govan (Central)', r'Central\)|^\s*Govan\s*[-_.\s]*\d?\s'), ('Whiteinch', r'Whit[ce]inch'), ('Pollokshaws', r'Pollokshaws'), ('Shettleston', r'Shettleston')]
num = lambda s: int(re.sub(r'\D', '', s))
REV = r'(\d{1,3}[,.]\d{3})\s+[A-Za-z£]?\s?\d[\d,]{2,}\s+\d{1,2}\s+\d{1,2}'
ok, bad = [], []
for ry, (v, a, b) in sorted(REPORTS.items()):
    if ry < 1925 or ry > 1961: continue
    cand = [pg for pg in range(a, b + 1) if re.search(r'Swimming\W{0,3}\s*Ponds', T[v][pg-1], re.I) and re.search(r'Greenhead', T[v][pg-1]) and re.search(r'Free|Season', T[v][pg-1]) and re.search(r'Revenue|Swimmers', T[v][pg-1])
            and not re.search(r'Washers', T[v][pg-1])]
    if not cand: bad.append((ry, 'no pond page found in the text layer')); continue
    pg = cand[0]; txt = T[v][pg-1]
    body = txt[re.search(r'Swimming\W{0,3}\s*Ponds', txt, re.I).start():]
    m = re.search(r'\n\s*Totals?\b', body); head, tail = (body[:m.start()], body[m.start():]) if m else (body, '')
    totals = [num(x) for x in re.findall(REV, head)]
    names = [n for n, rx in NAMES if re.search(rx, head, re.M)]
    printed = re.findall(r'\d,\d{3},\d{3}', tail)
    pt = num(printed[0]) if printed else None
    good = len(totals) == len(names) and pt is not None and sum(totals) == pt
    if good: ok += [(ry, pg, n, t) for n, t in zip(names, totals)]
    else: bad.append((ry, f'page {pg}: {len(totals)} totals, {len(names)} names, sum {sum(totals)}, printed {pt}'))
pd.DataFrame(ok, columns=['year', 'page', 'facility', 'value']).to_csv('ponds_auto.csv', index=False)
pd.DataFrame(bad, columns=['year', 'note']).to_csv('ponds_open.csv', index=False)
print('accepted years:', sorted({r[0] for r in ok}), len(ok), 'rows'); [print(' open', x) for x in bad]
