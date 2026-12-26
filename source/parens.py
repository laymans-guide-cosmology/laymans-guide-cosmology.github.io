"""Add approved parentheses around denominators (formula readability, 2026-12-26).
Usage: parens.py in.html approved-parentheses.json out.html
Matching is on visible text with spaces, '_' and tags dropped; super/subscript digits read as plain digits."""
import json, re, sys, html
src, spec, out = sys.argv[1:4]
s = open(src, encoding='utf-8').read()
SUP = str.maketrans('⁰¹²³⁴⁵⁶⁷⁸⁹₀₁₂₃₄₅₆₇₈₉', '01234567890123456789')
NORM = {'–': '-', '−': '-', '\u2126': 'Ω', '\u2001': '', "'": '′', '’': '′'}
def project(h):
    chars, pos = [], []; i = 0
    while i < len(h):
        if h[i] == '<': i = h.index('>', i) + 1; continue
        m = re.match(r'&(#?\w+);', h[i:i + 10])
        if m: chars.append(html.unescape(m.group(0))); pos.append(i); i += m.end(); continue
        c = NORM.get(h[i], h[i]).translate(SUP)
        if c and not c.isspace(): chars.append(c); pos.append(i)
        i += 1
    return ''.join(chars), pos
f = lambda t: ''.join(NORM.get(c, c) for c in t.translate(SUP) if not c.isspace() and c != '_')
bad = 0
for x in json.load(open(spec, encoding='utf-8'))['items']:
    text, pos = project(s)
    ctx, old, new = f(x['passage_before']), f(x['old']), f(x['new'])
    assert new.replace('(', '', 1).replace(')', '', 1) == old, x['key']
    hits = [m.start() for m in re.finditer(re.escape(ctx), text)]
    if len(hits) != 1:
        print('NO UNIQUE MATCH', x['key'], len(hits), file=sys.stderr); bad += 1; continue
    a = hits[0] + ctx.index(old); p = new.index('(')           # '(' goes before old[p], ')' after the end
    hs = pos[a + p]; he = pos[a + len(old) - 1] + 1
    if s[pos[a + len(old) - 1]] == '&': he = s.index(';', he) + 1
    while True:
        m = re.match(r'</(em|sub|sup|span)>', s[he:])
        if not m: break
        he += m.end()
    while True:
        m = re.search(r'<(em|sub|sup)>$', s[:hs])
        if not m: break
        hs = m.start()
    s = s[:hs] + '(' + s[hs:he] + ')' + s[he:]
    print(x['key'], 'ok', file=sys.stderr)
open(out, 'w', encoding='utf-8').write(s)
if bad: sys.exit(1)
