import json, sys, html
eqs = json.load(open(sys.argv[1])); R = {r['id']: r for r in json.load(open(sys.argv[2]))}
rows = []
for k, e in enumerate(eqs, 1):
    num = html.escape(e['number']) if e['number'] else 'continued'
    orig = e['original_html'].replace('<b class="gap"></b>', '<span class="gap"></span>')
    rows.append(f'''<li class="row" data-id="{e['id']}"><div class="no"><b>({num})</b><span>{k} of {len(eqs)}</span></div>
<div class="orig">{orig}</div><div class="ts">{R[e['id']]['html']}</div>
<div class="act"><label><input type="radio" name="{e['id']}" value="ok"> Matches</label><label><input type="radio" name="{e['id']}" value="fix"> Needs a fix</label>
<textarea id="n-{e['id']}" placeholder="What should change?" rows="2"></textarea></div>
<details><summary>LaTeX</summary><code>{html.escape(e['latex'])}</code></details></li>''')
tpl = open(sys.argv[3]).read()
open(sys.argv[4], 'w').write(tpl.replace('%%ROWS%%', '\n'.join(rows)).replace('%%N%%', str(len(eqs))).replace('%%MAP%%', open(sys.argv[5]).read()))
