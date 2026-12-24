import json, re, sys
src, corr, out = sys.argv[1:4]
s = open(src, encoding='utf-8').read()
bad = 0
for k, it in json.load(open(corr))['approved'].items():
    old = it['old'].replace('ΛCDM (LCDM)', 'ΛCDM')  # the web source has the Greek letter only
    old = old.replace('until z > 2', 'until')
    it = dict(it, new=it['new'].replace('ΛCDM (LCDM)', 'ΛCDM').replace(' until z > 2', ' until'))
    pat = r'\s+'.join(map(re.escape, old.split()))
    n = len(re.findall(pat, s))
    if n != 1:
        print(f'MISMATCH {k}: found {n}', file=sys.stderr); bad += 1; continue
    s = re.sub(pat, lambda m: it['new'], s)
    print(f'ok {k}', file=sys.stderr)
open(out, 'w', encoding='utf-8').write(s)
sys.exit(1 if bad else 0)
