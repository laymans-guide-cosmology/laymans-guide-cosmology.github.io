"""Set named subscripts upright (letter styles approved by the editor, 2026-12-26).
Usage: letters.py in.html approved-letters.json out.html
Each inline entry gives a context with the subscript marked [_X]. The context is matched on visible text
with spaces, '_' and '^' dropped; the matching <sub> is wrapped in <span class="up"> (or, inside a KaTeX span, \\mathrm{})."""
import json, re, sys, html
src, spec, out = sys.argv[1:4]
s = open(src, encoding='utf-8').read()
NORM = {'–': '-', '−': '-', '\u2126': 'Ω', '\u2001': '', '“': '"', '”': '"', '’': "'"}

def project(h):
    chars, pos = [], []
    i = 0
    while i < len(h):
        if h[i] == '<':
            i = h.index('>', i) + 1; continue
        m = re.match(r'&(#?\w+);', h[i:i + 10])
        if m:
            chars.append(html.unescape(m.group(0))); pos.append(i); i += m.end(); continue
        c = NORM.get(h[i], h[i])
        if c and not c.isspace(): chars.append(c); pos.append(i)
        i += 1
    return ''.join(chars), pos

def norm_ctx(c):
    a, b = c.split('[_', 1); lab, b = b.split(']', 1)
    f = lambda t: ''.join(NORM.get(ch, ch) for ch in t if not ch.isspace() and ch not in '_^')
    return f(a), lab, f(b)

bad = 0
for x in json.load(open(spec, encoding='utf-8'))['inline']:
    ctx = x['context']
    if '[_' not in ctx:   # context cut at a '<' sign: the marked symbol is the one right after it
        ctx = ctx.rstrip() + '<' + x['base'] + '[_' + x['label'] + ']'
    before, lab, after = norm_ctx(ctx)
    text, pos = project(s)
    found = None
    hits = []
    # contexts skip displayed equations, so try the words before and after the symbol separately too
    for nb, na in ((len(before), len(after)), (14, 10), (14, 0), (0, 12), (8, 6), (10, 0), (0, 8), (5, 3)):
        b = before[-nb:] if nb else ''
        pat = b + x['base'] * (nb == 0) + lab + after[:na]
        hits = [m.start() for m in re.finditer(re.escape(pat), text)]
        if len(hits) == 1: found = hits[0] + len(b) + (nb == 0) * len(x['base']); break
    if found is None:
        print('NO MATCH', x['section'], x['context'], len(hits) if 'hits' in dir() else 0, file=sys.stderr); bad += 1; continue
    hp = pos[found]
    # inside a KaTeX inline span?
    o = s.rfind('<span class="im"', 0, hp); c = s.rfind('</span>', 0, hp)
    if o > c:
        m = re.match(r'<span class="im" data-tex="([^"]*)"', s[o:])
        tex = html.unescape(m.group(1))
        base = {'Ω': r'\Omega', 'ρ': r'\rho', 'λ': r'\lambda'}.get(x['base'], x['base'])
        new = re.sub(re.escape(base) + r'_(?:\{' + lab + r'\}|' + lab + r'(?![A-Za-z]))', lambda _: base + r'_{\mathrm{' + lab + '}}', tex, count=1)
        if new == tex and r'\mathrm{' + lab not in tex: print('TEX MISS', x['context'], tex, file=sys.stderr); bad += 1; continue
        s = s[:o] + m.group(0).replace(m.group(1), html.escape(new)) + s[o + m.end():]
        continue
    t = s.rfind('<sub', 0, hp); ct = s.rfind('</sub>', 0, hp)
    if t < 0 or ct > t:
        print('NOT A SUBSCRIPT', x['context'], repr(s[hp-60:hp+20]), file=sys.stderr); bad += 1; continue
    tag_end = s.index('>', t) + 1; tag = s[t:tag_end]
    if s[max(0, t - 17):t] == '<span class="up">': continue
    # the label may share a <sub> with a following plain subscript (ρ<sub>R0</sub>): split it
    inner_end = s.index('</sub>', tag_end); inner = s[tag_end:inner_end]
    if inner.startswith(lab) and inner != lab:
        rep = f'<span class="up"><sub>{lab}</sub></span><sub>{inner[len(lab):]}</sub>'
    else:
        rep = f'<span class="up"><sub>{inner}</sub></span>'
    s = s[:t] + rep + s[inner_end + 6:]
open(out, 'w', encoding='utf-8').write(s)
print('letters: misses', bad, file=sys.stderr)
