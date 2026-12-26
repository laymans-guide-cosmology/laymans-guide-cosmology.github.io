"""Wrap approved inline expressions in <span class="im" data-tex="..."> so eqs.py renders them with KaTeX.
Usage: inlinemath.py in.html square-roots-v2.json out.html
Matching is on visible text with spaces dropped, en dash and hyphen treated alike."""
import json, re, sys, html, os
sys.path.insert(0, os.path.dirname(__file__))
src, spec, out = sys.argv[1:4]
s = open(src, encoding='utf-8').read()

def project(h):
    chars, pos = [], []
    i = 0
    while i < len(h):
        if h[i] == '<':
            j = h.index('>', i) + 1; tag = h[i:j]
            if tag == '<sub>': chars.append('_'); pos.append((i, j))
            elif tag == '<sup>': chars.append('^'); pos.append((i, j))
            i = j; continue
        m = re.match(r'&(#?\w+);', h[i:i + 10])
        if m:
            chars.append(html.unescape(m.group(0))); pos.append((i, i + m.end())); i += m.end(); continue
        if not h[i].isspace():
            chars.append(h[i].replace('–', '-').replace('−', '-')); pos.append((i, i + 1))
        i += 1
    return ''.join(chars), pos

bad = 0
for sec, h, tex in json.load(open(spec, encoding='utf-8'))['inl']:
    want, _ = project(h.replace('<i>', '<em>').replace('</i>', '</em>'))
    text, pos = project(s)
    hits = [m.start() for m in re.finditer(re.escape(want), text)]
    if len(hits) != 1:
        print(f'INLINE MISMATCH {sec} {want!r}: {len(hits)}', file=sys.stderr); bad += 1; continue
    a = hits[0]; b = a + len(want)
    hs, he = pos[a][0], pos[b - 1][1]
    # include a closing tag that belongs to the last character
    while True:
        m = re.match(r'</(em|sub|sup)>', s[he:])
        if not m: break
        he += m.end()
    # include opening tags just before the first character
    while True:
        m = re.search(r'<(em|sub|sup)>$', s[:hs])
        if not m: break
        hs = m.start()
    s = s[:hs] + f'<span class="im" data-tex="{html.escape(tex)}">' + s[hs:he] + '</span>' + s[he:]
    print(f'inline ok {sec}', file=sys.stderr)
open(out, 'w', encoding='utf-8').write(s)
sys.exit(0)  # a mismatch is reported but does not stop the build
