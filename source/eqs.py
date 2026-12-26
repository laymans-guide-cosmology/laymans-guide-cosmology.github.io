import re, json, sys, subprocess, os, html
sys.path.insert(0, os.path.dirname(__file__))
import tolatex
page, outjson, outpage = sys.argv[1:4]
s = open(page, encoding='utf-8').read()
eqs = []
def grab(m):
    n = len(eqs) + 1
    num = m.group(2)
    eqs.append({'id': 'eq-%d' % n, 'number': num, 'original_html': m.group(1).strip(), 'latex': tolatex.typeset(m.group(1))})
    return '@@EQ%d@@' % n
s2 = re.sub(r'<div class="eq"><span>(.*?)</span>(?:<i>\(([^)]+)\)</i>)?</div>', grab, s, flags=re.S)
seen = {}; base = 'eq-0'; c = 0
for e in eqs:
    if e['number']:
        k = seen.get(e['number'], 0) + 1; seen[e['number']] = k
        e['id'] = base = 'eq-' + e['number'].replace('.', '-') + ('' if k == 1 else '-dup%d' % k); c = 0
    else:
        c += 1; e['id'] = base + '-c%d' % c
# layout fixes approved in the editor's equation review live in the shared file as latex_layout
SHARED = '/mnt/project-files/web-edition/equations.json'
if os.path.exists(SHARED):
    lay = {x['id']: x['latex_layout'] for x in json.load(open(SHARED, encoding='utf-8')) if x.get('latex_layout')}
    for e in eqs:
        if e['id'] in lay: e['latex'] = lay[e['id']]
# approved inline math (marked by inlinemath.py) is rendered inline with KaTeX
inl = []
def grab_inl(m):
    inl.append({'id': 'inl-%d' % (len(inl) + 1), 'number': '', 'latex': html.unescape(m.group(1)), 'display': False})
    return '@@IN%d@@' % len(inl)
s2 = re.sub(r'<span class="im" data-tex="([^"]*)">.*?</span>', grab_inl, s2, flags=re.S)
# side notes after a top-level \qquad become their own pieces, so on a narrow screen they drop below the formula
def split_qquad(t):
    parts, depth, env, lr, last = [], 0, 0, 0, 0
    for m in re.finditer(r'\\qquad|\\begin|\\end|\\left|\\right|[{}]', t):
        g = m.group(0)
        if g == '{': depth += 1
        elif g == '}': depth -= 1
        elif g == '\\begin': env += 1
        elif g == '\\end': env -= 1
        elif g == '\\left': lr += 1
        elif g == '\\right': lr -= 1
        elif depth == 0 and env == 0 and lr == 0:
            parts.append(t[last:m.start()].strip()); last = m.end()
    parts.append(t[last:].strip())
    return [p for p in parts if p]
pieces = []
for e in eqs:
    e['parts'] = split_qquad(e['latex'])
    if len(e['parts']) > 1:
        for k, p in enumerate(e['parts']): pieces.append({'id': f"{e['id']}~{k}", 'latex': p})
json.dump(eqs + inl + pieces, open(outjson, 'w', encoding='utf-8'), ensure_ascii=False, indent=1)
subprocess.run(['node', os.path.join(os.path.dirname(__file__), 'render.js'), os.path.expanduser('~/work/katex'), outjson, '/tmp/rendered.json'], check=True)
R = {r['id']: r for r in json.load(open('/tmp/rendered.json'))}
errs = [(r['id'], r['err']) for r in R.values() if r['err']]
for n, e in enumerate(eqs, 1):
    r = R[e['id']]
    num = f'<i>({e["number"]})</i>' if e['number'] else ''
    if os.environ.get('EQ_OUTPUT') == 'mathml':   # EPUB: MathML, whole formula, readers wrap it themselves
        body = r['html']
    elif len(e['parts']) > 1 and not any(R[f"{e['id']}~{k}"]['err'] for k in range(len(e['parts']))):
        body = '<span class="eqparts">' + ''.join(R[f"{e['id']}~{k}"]['html'] for k in range(len(e['parts']))) + '</span>'
    else:
        body = r['html']
    s2 = s2.replace('@@EQ%d@@' % n, f'<div class="eq" id="{e["id"]}">{body}{num}</div>', 1)
for n, e in enumerate(inl, 1):
    r = R[e['id']]
    s2 = s2.replace('@@IN%d@@' % n, f'<span class="im">{r["html"]}</span>', 1)
open(outpage, 'w', encoding='utf-8').write(s2)
print(len(eqs), 'equations;', len(errs), 'errors', file=sys.stderr)
for e in errs: print(e, file=sys.stderr)
