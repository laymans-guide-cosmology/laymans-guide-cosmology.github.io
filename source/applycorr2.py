"""Apply approved-2026-12-24.json style corrections to pandoc HTML.
Matching is done on the visible text (tags removed, entities decoded, <sup>2</sup> read as ²,
<sup>3</sup> as ³, whitespace collapsed). Only the characters that differ between old and
new are replaced in the HTML, so the surrounding markup is kept."""
import json, re, sys, html
src, corr, out = sys.argv[1:4]
s = open(src, encoding='utf-8').read()
SUP = {'2': '²', '3': '³'}

def project(s):
    chars, pos = [], []   # visible chars and their [start, end) span in s
    i = 0
    while i < len(s):
        m = re.match(r'<sup>([23])</sup>', s[i:])
        if m:
            chars.append(SUP[m.group(1)]); pos.append((i, i + m.end())); i += m.end(); continue
        if s[i] == '<':
            i = s.index('>', i) + 1; continue
        m = re.match(r'&(#?\w+);', s[i:])
        if m:
            chars.append(html.unescape(m.group(0))); pos.append((i, i + m.end())); i += m.end(); continue
        c = ' ' if s[i].isspace() else s[i]
        if c == ' ' and chars and chars[-1] == ' ':
            pos[-1] = (pos[-1][0], i + 1)
        else:
            chars.append(c); pos.append((i, i + 1))
        i += 1
    return ''.join(chars), pos

bad = 0
for k, it in json.load(open(corr))['approved'].items():
    o = ' '.join(it['old'].split()); n = ' '.join(it['new'].split())
    text, pos = project(s)
    hits = [m.start() for m in re.finditer(re.escape(o), text)]
    if len(hits) != 1:
        print(f'MISMATCH {k}: found {len(hits)}', file=sys.stderr); bad += 1; continue
    p = 0
    while p < min(len(o), len(n)) and o[p] == n[p]: p += 1
    q = 0
    while q < min(len(o), len(n)) - p and o[-1-q] == n[-1-q]: q += 1
    a, b = hits[0] + p, hits[0] + len(o) - q          # changed range in text
    ins = html.escape(n[p:len(n) - q], quote=False)
    if b > a:
        hs, he = pos[a][0], pos[b - 1][1]
    else:
        hs = he = pos[a][0]
    s = s[:hs] + ins + s[he:]
    print(f'ok {k}', file=sys.stderr)
open(out, 'w', encoding='utf-8').write(s)
sys.exit(1 if bad else 0)
