"""Apply approved-2026-12-24.json style corrections to pandoc HTML.
Words may be wrapped in tags (e.g. <em>z</em>); only the changed words are replaced."""
import json, re, sys, html
src, corr, out = sys.argv[1:4]
s = open(src, encoding='utf-8').read()
GAP = r'(?:\s|<[^>]+>)*'
def tokpat(t): return GAP.join(re.escape(html.escape(c, quote=False)) for c in [t])
bad = 0
for k, it in json.load(open(corr))['approved'].items():
    o, n = it['old'].split(), it['new'].split()
    p = 0
    while p < min(len(o), len(n)) and o[p] == n[p]: p += 1
    q = 0
    while q < min(len(o), len(n)) - p and o[-1-q] == n[-1-q]: q += 1
    pre, mid, post = o[:p], o[p:len(o)-q], o[len(o)-q:]
    part = lambda ws: (r'\s+' if False else r'(?:\s|<[^>]+>)+').join(r'(?:<[^>]+>)*' + re.escape(html.escape(w, quote=False)) + r'(?:</[^>]+>)*' for w in ws)
    J = r'(?:\s|<[^>]+>)+'
    pat = '(' + part(pre) + (J if pre else '') + ')(' + part(mid) + ')(' + (J if post else '') + part(post) + ')'
    m = list(re.finditer(pat, s))
    if len(m) != 1:
        print(f'MISMATCH {k}: found {len(m)}', file=sys.stderr); bad += 1; continue
    x = m[0]
    s = s[:x.start(2)] + html.escape(' '.join(n[p:len(n)-q]), quote=False) + s[x.end(2):]
    print(f'ok {k}', file=sys.stderr)
open(out, 'w', encoding='utf-8').write(s)
sys.exit(1 if bad else 0)
