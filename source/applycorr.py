import json, re, sys, collections
src, corr, out = sys.argv[1:4]
s = open(src, encoding='utf-8').read()
d = json.load(open(corr))['approved']
items = [d['1.5']] + d['spelling_S1_S60'] + d['doubled_D1_D6']
groups = collections.OrderedDict()
for it in items: groups.setdefault((it['old'], it['new']), []).append(it)
log = []
for (old, new), its in groups.items():
    pat = r'(?<![A-Za-z])' + r'\s+'.join(map(re.escape, old.split())) + r'(?![A-Za-z])'
    n = len(re.findall(pat, s))
    if n != len(its):
        log.append(f'MISMATCH {old!r}: found {n}, approved {len(its)}')
        continue
    s = re.sub(pat, new, s)
    log.append(f'ok {old!r} -> {new!r} x{n}')
open(out, 'w', encoding='utf-8').write(s)
print('\n'.join(l for l in log if l.startswith('MISMATCH')) or 'all matched', file=sys.stderr)
print(sum(1 for l in log if l.startswith('ok')), 'groups applied', file=sys.stderr)
