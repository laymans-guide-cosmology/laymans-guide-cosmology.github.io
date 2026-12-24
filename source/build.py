import re, sys, html, json, os
src = open(sys.argv[1], encoding='utf-8').read()
tpl = open(sys.argv[2], encoding='utf-8').read()
out = sys.argv[3]

# start at body Preface
i = src.index('<p><strong>Preface</strong></p>')
src = src[i:].replace('\uf8f5','|').replace('\uf8f4','|')

# split into top-level blocks
blocks = re.findall(r'<(p|table|blockquote|ul|ol|div|h\d)\b.*?</\1>', src, flags=re.S)
blocks = [m.group(0) for m in re.finditer(r'<(p|table|blockquote|ul|ol|div|h\d)\b.*?</\1>', src, flags=re.S)]

def text(b):
    return html.unescape(re.sub(r'<[^>]+>', '', b)).strip()

IMG = {'image1.jpeg': ('fig/curvature.jpg', '2.3.2'),
       'image2.emf': ('fig/plot2.png', '3.1.2'), 'image3.emf': ('fig/plot3.png', '5.5.2'),
       'image4.emf': ('fig/plot4.png', '6.4.1'), 'image5.emf': ('fig/plot5.png', '7.2.1'),
       'image6.emf': ('fig/plot6.png', '7.3.1')}
PHOTO = {'1.2.1','1.2.2','1.2.3','1.2.4','1.2.5','1.2.6','1.2.7','1.2.8','1.2.9','1.2.10','1.2.11',
         '1.2.12','1.2.13','2.1.3','2.1.4','7.3.2','9.1'}

def keep(t):
    return bool(re.search(r'\(\d+\.\d+(\.\d+)?\)', t)) or '→' in t or t.strip() in ('or', 'and', 'so that', 'giving', 'where')
items = []  # (kind, html)
dropped = []
for b in blocks:
    t = text(b)
    m = re.search(r'src="media/([^"]+)"', b)
    if m:
        # drop short stray axis labels just before
        while items and items[-1][0] == 'p' and len(text(items[-1][1])) < 40 and not keep(text(items[-1][1])):
            dropped.append(text(items.pop()[1]))
        items.append(('img', IMG[m.group(1)]))
        continue
    fm = re.match(r'<p>Figure ([0-9.]+?)\.?\s', b)
    if fm:
        num = fm.group(1).rstrip('.')
        # drop stray label paragraphs / blockquotes back to last long paragraph
        k = len(items)
        while items and items[-1][0] in ('p', 'bq') and (len(text(items[-1][1])) < 60 or ('\u2001' in items[-1][1] and len(text(items[-1][1])) < 110 and not re.search(r'\(\d+\.\d+', text(items[-1][1])))) and k - len(items) < 14 and not keep(text(items[-1][1])):
            dropped.append(text(items.pop()[1]))
        cap = re.sub(r'^<p>|</p>$', '', b)
        cap = re.sub(r'^Figure ([0-9.]+)\.?', r'<b>Figure \1</b>', cap)
        img = None
        if items and items[-1][0] == 'img':
            img = items.pop()[1]
        elif os.path.exists(os.path.join(os.path.dirname(out), 'fig/f%s.png' % num.replace('.', '-'))):
            img = ('fig/f%s.png' % num.replace('.', '-'), num)
        items.append(('fig', (num, img, cap)))
        continue
    if b.startswith('<blockquote'):
        if len(t) < 60:
            items.append(('bq', b)); continue
    items.append(('p' if b.startswith('<p') else 'x', b))

# trailing stray blockquotes: drop
items = [it for it in items if it[0] != 'bq' or dropped.append(text(it[1]))]

# merge sentences split by figures: p (no terminal punct) [fig...] p(lowercase start)
merged = []
for it in items:
    if it[0] == 'p':
        t = text(it[1])
        if t and t[0].islower():
            # find previous p across figs
            j = len(merged) - 1
            while j >= 0 and merged[j][0] == 'fig': j -= 1
            if j >= 0 and merged[j][0] == 'p' and j < len(merged) - 1:
                pt = text(merged[j][1])
                if pt and pt[-1] not in '.:;?!"”)':
                    merged[j] = ('p', merged[j][1][:-4] + ' ' + it[1][3:])
                    continue
    merged.append(it)
items = merged

toc = []
outh = []
chap = None
def eqsplit(inner):
    segs = re.split(r'(?:<br\s*/>\s*){2,}', inner)
    res = []
    for s in segs:
        s = s.strip()
        if not s: continue
        st = text(s)
        if st.lstrip().startswith('→'):
            s2 = s.strip()
            if '\u2001' not in s2:
                s2 = re.sub(r'\s+(<em>z</em>\s*(?:&gt;&gt;|&lt;&lt;))', '\u2001\\1', s2)
            res.append(f'<div class="eq"><span>{s2}</span></div>')
            continue
        nw = len(re.findall(r'\b[a-z]{3,}\b', st))
        if nw >= 5 or (nw >= 4 and not re.search(r'\(\d+\.\d+', st)):
            res.append(f'<p>{s}</p>')
            continue
        lines = re.split(r'<br\s*/>', s)
        if len(st) < 260 and re.search(r'\u2001[\s\u2001]*\(\d+\.\d+(?:\.\d+)?[a-z]?\)[.,;]?\s*$', st):
            for ln in lines:
                lt = text(ln)
                mm = re.search(r'\u2001[\s\u2001]*\((\d+\.\d+(?:\.\d+)?[a-z]?)\)([.,;]?)\s*$', ln)
                if mm and len(re.findall(r'\b[a-z]{3,}\b', lt)) >= 5:
                    res.append(f'<p>{ln.strip()}</p>')
                elif mm:
                    body = ln[:mm.start()] + mm.group(2)
                    res.append(f'<div class="eq"><span>{body.strip()}</span><i>({mm.group(1)})</i></div>')
                elif lt and len(re.findall(r'\b[a-z]{3,}\b', lt)) >= 4:
                    res.append(f'<p>{ln.strip()}</p>')
                elif lt:
                    res.append(f'<div class="eq"><span>{ln.strip()}</span></div>')
        elif len(st) < 160 and len(lines) == 1 and re.search(r'[=≈≡<>∝]', st) and not re.search(r'[.?!:]\s*$', st) and len(st.split()) < 22 and st.count(' ') < 18 and not st[0].isupper() or (len(st) < 140 and re.match(r'^[^a-z]{0,3}[A-Za-zΔ∆αβγρτχΩΛΦθ]\S*\s*[=≈]', st) and len(st.split()) < 16):
            res.append(f'<div class="eq"><span>{s}</span></div>')
        else:
            res.append(f'<p>{s}</p>')
    return res

for kind, b in items:
    if kind == 'fig':
        num, img, cap = b
        fid = 'fig-' + num.replace('.', '-')
        if img:
            pic = f'<div class="plate"><img src="{img[0]}" alt="Figure {num}" loading="lazy"></div>'
            cls = ''
            if img[0].startswith('fig/f'):
                cap += '<span class="orig">Original drawing, reproduced from the manuscript. A clean redraw is planned for print.</span>'
        elif num in PHOTO:
            pic = ('<div class="ph photo"><span>Photograph not reproduced</span>'
                   '<small>The author left out images that need copyright permission and marked where they belong.</small></div>')
            cls = ' photo'
        else:
            pic = ('<div class="ph draw"><span>Diagram being redrawn</span>'
                   '<small>The original is drawn with Word shapes and will be redrawn as clean vector art.</small></div>')
            cls = ' draw'
        outh.append(f'<figure id="{fid}" class="fig{cls}">{pic}<figcaption>{cap}</figcaption></figure>')
        continue
    t = text(b)
    mch = re.match(r'<p><strong>(.*?)</strong></p>$', b, re.S)
    if mch and (re.match(r'(\d+)\.\s', t) or t in ('Preface', 'Introduction', 'Epilog')):
        mm = re.match(r'(\d+)\.\s+(.*)', t, re.S)
        if mm:
            cid = 'ch' + mm.group(1); label = mm.group(2); n = mm.group(1)
        else:
            cid = t.lower(); label = t; n = ''
        label = re.sub(r'\s+', ' ', label)
        tl = re.sub(r'^\d+\.\s+', '', re.sub(r'\s+', ' ', mch.group(1)))
        toc.append({'id': cid, 'n': n, 't': label, 's': []})
        if outh: outh.append('</section>')
        outh.append(f'<section class="chap" id="{cid}"><header class="ch">'
                    + (f'<span class="num">Chapter {n}</span>' if n else '')
                    + f'<h2>{tl}</h2></header>')
        continue
    msec = re.match(r'<p><em>(\d+\.\d+)\.?\s(.*?)</p>$', b, re.S)
    if msec and len(t) < 200:
        sid = 's' + msec.group(1).replace('.', '-')
        if any(s['id'] == sid for c in toc for s in c['s']): sid += 'b'
        body = re.sub(r'\s+', ' ', msec.group(2))
        body = re.sub(r'</?em>', '', '<em>' + body)
        toc[-1]['s'].append({'id': sid, 't': msec.group(1) + ' ' + text(body), 'h': msec.group(1) + ' ' + re.sub(r'<(?!/?(sup|sub)>)[^>]+>', '', body)})
        outh.append(f'<h3 id="{sid}"><span>{msec.group(1)}</span> {body}</h3>')
        continue
    if b.startswith('<table'):
        b = re.sub(r'<colgroup>.*?</colgroup>', '', b, flags=re.S)
        outh.append(f'<div class="scroll tbl">{b.replace("<table>", "<table class=stack>")}</div>')
        continue
    if b.startswith('<p'):
        inner = re.sub(r'^<p[^>]*>|</p>$', '', b)
        if not t:
            continue
        if t.replace('*', '').replace(' ', '') == '':
            outh.append('<p class="orn">✦</p>'); continue
        outh.extend(eqsplit(inner))
        continue
    outh.append(b)
outh.append('</section>')
body = '\n'.join(outh)
body = body.replace('<span class="math inline">', '<span>')
# wide gaps typed with runs of spaces: keep as a gap inside equations, a plain space in prose
body = re.sub(r'(<div class="eq">.*?</div>)', lambda m: m.group(1).replace('\u2001', '<b class="gap"></b>'), body, flags=re.S)
body = re.sub(r'(<p[^>]*>)[\u2001\s]+', r'\1', body)
body = re.sub(r'<span>[\u2001\s]+', '<span>', body)
body = re.sub(r'(<b class="gap"></b>\s*)+', '<b class="gap"></b>', body)
body = re.sub(r'<b class="gap"></b>\s*</span>', '</span>', body)
body = re.sub(r'[ \u2001]*\u2001[ \u2001]*', ' ', body)

nfig = body.count('<figure')
PUBLIC = os.environ.get('PUBLIC') == '1'
EPUB = 'downloads/a-laymans-guide-to-the-dynamics-of-cosmology.epub'
if PUBLIC:
    tpl = tpl.replace('%%DL%%', f'<a href="{EPUB}" download>Download the EPUB</a>. Kindle readers can send it to their device with Amazon\'s Send to Kindle.').replace('%%DLBTN%%', f'<a class="btn alt" href="{EPUB}" download>Download e-book</a>')
else:
    tpl = tpl.replace('%%DL%%', "An EPUB edition is ready. Kindle readers can send it with Amazon's Send to Kindle. The download link goes live with the public site.").replace('%%DLBTN%%', '')
KEY = os.environ.get('W3F_KEY', '')
if PUBLIC and KEY:
    tpl = tpl.replace('%%CONTACT%%', open(os.path.join(os.path.dirname(__file__), 'contact.html'), encoding='utf-8').read().replace('%%KEY%%', KEY))
else:
    tpl = tpl.replace('%%CONTACT%%', '')
res = tpl.replace('%%BOOK%%', body).replace('%%TOC%%', json.dumps(toc, ensure_ascii=False))
open(out, 'w', encoding='utf-8').write(res)
print('figs', nfig, 'chapters', len(toc), 'dropped:', file=sys.stderr)
for d in dropped: print('   ', repr(d[:70]), file=sys.stderr)
print('eqs', body.count('class="eq"'), file=sys.stderr)
