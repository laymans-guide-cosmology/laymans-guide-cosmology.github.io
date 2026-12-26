"""Apply approved equation renumberings (W-C keys): the equation's own number, the equations listed in
also_renumber, and each listed reference. Usage: renumber.py in.html corrections.json out.html
Contexts are matched on visible text with spaces dropped (² as ^2, ₀ as _0, en dash as hyphen)."""
import json, re, sys, html
src, corr, out = sys.argv[1:4]
s = open(src, encoding='utf-8').read()
SUP = str.maketrans({'⁰': '0', '¹': '1', '²': '2', '³': '3', '⁴': '4', '⁻': '-'})
def norm_want(t):
    t = re.sub(r'([⁰¹²³⁴⁻]+)', lambda m: '^' + m.group(1).translate(SUP), t)
    t = re.sub(r'([₀₁₂])', lambda m: '_' + str('₀₁₂'.index(m.group(1))), t)
    return re.sub(r'\s+', '', t).replace('–', '-').replace('−', '-').replace('∆', 'Δ')
def project(h):
    chars, pos = [], []
    i = 0
    while i < len(h):
        if h[i] == '<':
            j = h.index('>', i) + 1; tag = h[i:j]
            if tag == '<sub>': chars.append('_'); pos.append((i, i))
            elif tag == '<sup>': chars.append('^'); pos.append((i, i))
            i = j; continue
        m = re.match(r'&(#?\w+);', h[i:i + 10])
        if m:
            chars.append(html.unescape(m.group(0))); pos.append((i, i + m.end())); i += m.end(); continue
        if not h[i].isspace():
            chars.append(h[i].replace('–', '-').replace('−', '-').replace('∆', 'Δ')); pos.append((i, i + 1))
        i += 1
    return ''.join(chars), pos
def renum(context, old, new, label):
    global s
    text, pos = project(s)
    w = norm_want(context)
    k = w.rfind(old) if w.endswith(old) else w.find(old)
    if k < 0:
        print(f'RENUMBER {label}: {old} not in context', file=sys.stderr); return False
    head = w[:k].rstrip('.,;')
    pat = re.escape(head) + r'[.,;]?(' + re.escape(old) + ')' + re.escape(w[k + len(old):])
    hits = list(re.finditer(pat, text))
    if len(hits) != 1:
        print(f'RENUMBER MISMATCH {label}: {context!r} found {len(hits)}', file=sys.stderr); return False
    a = hits[0].start(1); b = a + len(old)
    hs, he = pos[a][0], pos[b - 1][1]
    assert s[hs:he] == old, (label, s[hs:he])
    s = s[:hs] + new + s[he:]
    print(f'renumber ok {label}', file=sys.stderr); return True
bad = 0
for key, it in json.load(open(corr, encoding='utf-8'))['approved'].items():
    if not key.startswith('W-C'): continue
    old, new = it['old'], it['new']
    # also_renumber first, then references, then the equation itself
    for eq, (o, n) in it.get('also_renumber', {}).items():
        bad += not renum(eq + ' ' + o, o, n, f'{key} {eq}')
    for sec, ctx, n in it.get('references', []):
        bad += not renum(ctx, old if old in ctx else re.search(r'\(\d+\.\d+\.\d+\)', ctx).group(0), n, f'{key} ref {sec}')
    bad += not renum(it['passage_before'], old, new, f'{key} equation')
for key, it in json.load(open(corr, encoding='utf-8'))['approved'].items():
    if key == 'W-E1' or (it.get('whole_word_only') and key.startswith('W-E')):
        pat = r'(?<![A-Za-z])' + re.escape(it['old']) + r'(?![A-Za-z])'
        n = len(re.findall(pat, s)); s = re.sub(pat, it['new'], s)
        print(f'renumber ok {key}: {it["old"]} -> {it["new"]} x{n}', file=sys.stderr)
    elif 'map' in it:  # renumber a run in one pass, so nothing moves twice
        m = it['map']
        if all(k.startswith('(') for k in m):
            nums = {k.strip('()'): v.strip('()') for k, v in m.items()}
            pat = r'\(\s*(' + '|'.join(re.escape(k) for k in nums) + r')\s*\)'
            rep = lambda x: '(' + nums[x.group(1)] + ')'
        else:
            nums = {k.split()[-1]: v.split()[-1] for k, v in m.items()}
            pat = r'(Figures?\s+)(' + '|'.join(re.escape(k) for k in nums) + r')(?![\d])'
            rep = lambda x: x.group(1) + nums[x.group(2)]
        n = len(re.findall(pat, s)); s = re.sub(pat, rep, s)
        print(f'renumber ok {key}: {n} changed', file=sys.stderr)
open(out, 'w', encoding='utf-8').write(s)
sys.exit(1 if bad else 0)
