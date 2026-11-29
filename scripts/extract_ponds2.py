"""Swimming-pond total swimmers by establishment, 1925-1961, validated row by row.
Each pond row prints the number of ponds, several attendance columns, 'Total swimmers', then revenue (pounds, shillings, pence). A row is accepted only when
the columns add up exactly to Total swimmers and a plausible revenue triple follows. A year is accepted only when the number of accepted rows equals the number of
establishment names on the page and the row totals equal a figure printed on the 'Total' line. Output: ponds_rows_auto.csv, ponds_open2.csv"""
import re, pandas as pd
from common import REPORTS
T = {v: open(f'v{v}.txt', errors='replace').read().split('\f') for v in range(3, 7)}
NAMES = [('Greenhead', r'Greenhead'), ('Woodside', r'Wood\s?side'), ('Cranstonhill', r'Cranstonhill'), ('Townhead', r'Town\s?head'), ('Gorbals', r'Gorbals'),
         ('Springburn', r'S[pv]ringburn'), ('Maryhill', r'Maryhill'), ('Whitevale', r'White\s?vale'), ('Kinning Park', r'Kinning\s+Park'), ('Govan', r'Ibrox'),
         ('Govanhill', r'Govanhill'), ('Govan (Central)', r'Central\)|^\s*Govan\s*[-_.\s]*\d?\s'), ('Whiteinch', r'Whit[ce]inch'), ('Pollokshaws', r'Pollokshaws'), ('Shettleston', r'Shettleston')]
TOK = re.compile(r'\d{1,3}(?:[,.]\d{3})+|\d+')
val = lambda s: int(re.sub(r'\D', '', s))
def rows_from(text):
    t = [val(x) for x in TOK.findall(text)]; out = []; i = 0
    while i < len(t) - 5:
        if 1 <= t[i] <= 3:
            hit = None
            for k in range(2, 10):                      # k attendance columns, then the total, then revenue, shillings, pence
                j = i + 1 + k
                if j + 3 < len(t) and t[j] == sum(t[i+1:j]) and t[j] >= 1000 and t[j+1] >= 100 and t[j+2] <= 19 and t[j+3] <= 11: hit = (j, k)
                if hit: break
            if hit: out.append(t[hit[0]]); i = hit[0] + 4; continue
        i += 1
    return out
ok, bad = [], []
for ry, (v, a, b) in sorted(REPORTS.items()):
    if ry < 1928 or ry > 1961: continue
    cand = [pg for pg in range(a, b + 1) if re.search(r'Swimming\W{0,3}\s*Ponds', T[v][pg-1], re.I) and re.search(r'Greenhead', T[v][pg-1]) and re.search(r'Free|Season', T[v][pg-1]) and not re.search(r'Washers', T[v][pg-1])]
    if not cand: bad.append((ry, 'no pond page in text layer')); continue
    pg = cand[0]; txt = T[v][pg-1]; body = txt[re.search(r'Swimming\W{0,3}\s*Ponds', txt, re.I).start():]
    m = re.search(r'\n\s*Totals?\b', body); head, tail = (body[:m.start()], body[m.start():]) if m else (body, '')
    names = [n for n, rx in NAMES if re.search(rx, head, re.M)]; tot = rows_from(head); ptok = {val(x) for x in re.findall(r'\d{1,3}(?:[,.]\d{3})+', tail)}
    good = len(tot) == len(names) and sum(tot) in ptok
    if good: ok += [(ry, pg, n, x) for n, x in zip(names, tot)]
    else: bad.append((ry, f'page {pg}: {len(tot)} rows pass the column-sum test, {len(names)} names, sum {sum(tot)}, total-line figures {sorted(ptok)[-3:]}'))
pd.DataFrame(ok, columns=['year', 'page', 'facility', 'value']).to_csv('ponds_rows_auto.csv', index=False); pd.DataFrame(bad, columns=['year', 'note']).to_csv('ponds_open2.csv', index=False)
print('accepted years:', sorted({r[0] for r in ok})); [print(' open', x) for x in bad]
