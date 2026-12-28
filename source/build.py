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
# a caption that sits inside a paragraph after a run of line breaks becomes its own block
_b = []
for b in blocks:
    m = re.search(r'(?:<br />\s*){2,}(Figure \d+(?:\.\d+)*\.\s.*</p>)$', b, re.S)
    if b.startswith('<p') and m:
        head = re.sub(r'(?:<br />\s*)+$', '', b[:m.start()])
        _b += [head + '</p>', '<p>' + m.group(1)]
    else:
        _b.append(b)
blocks = _b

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
ASSETS = {}; CREDITS = []
FIGMAP = {'2.1.2': '2.1.3', '2.1.3': '2.1.4', '3.1.1': '3.1.2', **{f'1.2.{i}': f'1.2.{i + 1}' for i in range(6, 13)}}  # new figure number -> asset key (approved W-E4, W-E5)
FULL_WIDTH = {'5.4.3'}  # tall drawings shown at the full column width (no height cap)
AJ = os.environ.get('ASSETS')
if AJ:
    import shutil
    from PIL import Image
    adir = os.path.dirname(AJ); fdir = os.path.join(os.path.dirname(out), 'fig')
    KEEP_ORIG = {'7.3.1'}  # figures whose original plot is kept until an approved redraw replaces it
    for n, v in json.load(open(AJ)).items():
        src = os.path.normpath(os.path.join(adir, v['file']))
        if n in KEEP_ORIG or not os.path.exists(src): continue
        if src.endswith('.jpg'):
            dst = 'photo-%s.jpg' % n.replace('.', '-'); shutil.copy(src, os.path.join(fdir, dst))
            w, h = Image.open(src).size
            url = v.get('url') or (v.get('source_urls') or [''])[0] or ''
            if isinstance(url, list): url = url[0]
            ASSETS[n] = {'kind': 'photo', 'src': 'fig/' + dst, 'w': w, 'h': h, 'credit': v.get('credit', ''), 'long': v.get('credit_long', v.get('credit', '')), 'url': url, 'license': v.get('license', 'CC BY 4.0')}
        else:
            dst = 'd-%s.svg' % n.replace('.', '-')
            sv = open(src, encoding='utf-8').read()
            sv = re.sub(r'<metadata>.*?</metadata>', '', sv, flags=re.S)
            sv = re.sub(r'\s*xmlns:c2pa="[^"]*"', '', sv)
            open(os.path.join(fdir, dst), 'w', encoding='utf-8').write(sv)
            note = 'Redrawn as vector art from the manuscript\'s original. Draft, awaiting the editor\'s review.' if 'redrawn' in v.get('status', '') else 'New plot of published data, added for this edition. Draft, awaiting the editor\'s review.'
            ASSETS[n] = {'kind': 'svg', 'src': 'fig/' + dst, 'note': note}
TS = os.environ.get('TWOSTYLE')  # 'web' (night-sky drawings) or 'epub' (ivory engraved drawings)
TSJ = '/mnt/project-files/corrections/approved-2026-12-26.json'
FIGS2 = os.path.expanduser('~/work/figs2')
def apply_two_styles():
    import shutil
    from PIL import Image
    fdir = os.path.join(os.path.dirname(out), 'fig')
    for n, v in json.load(open(TSJ)).get('approved_drawings_two_styles', {}).items():
        slug = n.replace('.', '-')
        if TS == 'web' and v['coffee_table'].endswith('.jpg'):
            src = os.path.join(FIGS2, 'web', n + '-photo.jpg'); dst = 'photo-%s.jpg' % slug
            shutil.copy(src, os.path.join(fdir, dst)); w, h = Image.open(src).size
            lic = v.get('license', 'CC BY 4.0'); url = re.search(r'https://\S+?(?=[;,\s]|$)', lic).group(0)
            ASSETS[n] = {'kind': 'photo', 'src': 'fig/' + dst, 'w': w, 'h': h,
                         'credit': 'Credit: %s, CC BY 4.0' % v['credit'],
                         'long': 'Galaxy types arranged as a tuning fork. Credit: %s. ESA/Hubble, CC BY 4.0, %s (cropped, type names added)' % (v['credit'], url),
                         'url': url, 'license': 'CC BY 4.0'}
            continue
        ext = 'webp' if TS == 'web' else 'jpg'
        src = os.path.join(FIGS2, TS, '%s.%s' % (n, ext)); dst = '%s-%s.%s' % ('night' if TS == 'web' else 'ivory', slug, ext)
        shutil.copy(src, os.path.join(fdir, dst)); w, h = Image.open(src).size
        ASSETS[n] = {'kind': 'drawing', 'src': 'fig/' + dst, 'w': w, 'h': h}
AP = os.environ.get('APPROVED')
if AP:
    fdir = os.path.join(os.path.dirname(out), 'fig')
    for n, rel in [kv for f in AP.split(':') if os.path.exists(f) for kv in json.load(open(f)).get('approved_drawings', {}).items()]:
        src = os.path.join('/mnt/project-files', rel)
        sv = open(src, encoding='utf-8').read()
        sv = re.sub(r'<metadata>.*?</metadata>', '', sv, flags=re.S)
        sv = re.sub(r'\s*xmlns:c2pa="[^"]*"', '', sv)
        dst = 'd-%s.svg' % n.replace('.', '-')
        open(os.path.join(fdir, dst), 'w', encoding='utf-8').write(sv)
        ASSETS[n] = {'kind': 'svg', 'src': 'fig/' + dst, 'note': 'Redrawn as vector art from the manuscript\'s original.'}
# e-book: approved public-domain photographs (keys are the new figure numbers), scaled down for file size
PD = os.environ.get('PD'); PDA = {}; PDJ = {}
if TS == 'epub' and PD:
    from PIL import Image
    PDJ = json.load(open(os.path.join(PD, 'credits.json'), encoding='utf-8'))
    fdir = os.path.join(os.path.dirname(out), 'fig')
    for n, v in PDJ.items():
        if not isinstance(v, dict): continue
        im = Image.open(os.path.join(PD, v['file'])).convert('RGB')
        if im.width > 1600: im = im.resize((1600, round(im.height * 1600 / im.width)), Image.LANCZOS)
        dst = 'pd-%s.jpg' % n.replace('.', '-'); im.save(os.path.join(fdir, dst), quality=80, optimize=True)
        PDA[n] = {'kind': 'pd', 'src': 'fig/' + dst, 'w': im.width, 'h': im.height, 'credit': v['credit']}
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

# Short text alternatives (site text, not the book's): the figcaption carries the full caption, so the alt says
# what the picture shows. Figures whose pictures hold information the caption leaves out get their own description.
ALT = {
    '1.2.2': 'Galaxy types arranged as a tuning fork: four ellipticals, from round to elongated, lead to a lenticular galaxy, '
             'which branches into four spirals (top) and four barred spirals (bottom).',
    '3.1.1': 'Plot of relative size against relative time from 0 to 2. With more than enough impetus the size grows almost in a straight line, '
             'reaching about 4; with just enough impetus it grows ever more slowly, to about 2.8; with too little impetus it rises to 1 '
             'at time 1 and falls back to 0 at time 2.',
    '6.4.1': 'Plot of a(t)/a0 from 0 to 1.5 against time t from 0 to 20 billion years. Our Universe (blue) starts at 0, follows the NEWTONIAN '
             'curve (orange) at early times, passes 1 today at 13.8 billion years, and later bends upward toward the DARK curve (green), '
             'which starts at 0.5.',
    '7.2.1': 'Log-log plot of normalized angular size [c/(H0 D)] θ, from 1 to 100, against redshift z from 0.01 to 10. All four models fall '
             'together until z is about 0.5. Then flat NEWTONIAN and ΛCDM reach a minimum near z = 1 and rise again, while KINEMATIC '
             'levels off near 2 and flat DARK keeps falling toward 1.',
    '7.3.1': 'Log-log plot of LH0²/(4πc²Φ), from 0.0001 to 10,000, against redshift z from 0.01 to 10. All four models rise together '
             'until z is about 0.5, then spread: flat DARK highest, then KINEMATIC, ΛCDM and flat NEWTONIAN lowest.',
    '7.3.2': 'Log-log plot of LH0²/(4πc²Φ) against redshift z from 0.01 to about 2 for 1,590 exploding stars from the Pantheon+ '
             'observations. The points lie tightly along the best-fitting ΛCDM line.',
    '9.1': 'Plot of the microwave background power spectrum from the Planck satellite against multipole from 2 to 2,500 '
           '(angular scale about 180° divided by the multipole). The measurements follow the ΛCDM best fit: a high first peak of '
           'about 5,800 μK² near multipole 220, smaller peaks after it, and a slow fall toward 2,500.',
}
if TS == 'epub':   # the e-book shows the textbook drawing of 1.2.2, not the website's photo collage
    ALT['1.2.2'] = ('Drawing of the galaxy types as a tuning fork: ellipticals E0, E3, E5 and E7 lead to a lenticular S0, which branches into '
                    'spirals Sa, Sb and Sc (upper branch) and barred spirals SBa, SBb and SBc (lower branch), with an irregular galaxy between the branches.')
def short_alt(t):
    t = re.sub(r'\s+', ' ', t).strip()
    t = re.sub(r'^Figure\s+[\d.]+\.?\s*', '', t)
    m = re.match(r'(.+?[.!?])(\s|$)', t)
    t = m.group(1) if m and len(m.group(1)) > 25 else t
    return t if len(t) <= 400 else t[:t.rfind(' ', 0, 400)] + '…'
if TS: apply_two_styles()
for kind, b in items:
    if kind == 'fig':
        num, img, cap = b
        fid = 'fig-' + num.replace('.', '-')
        alt = html.escape(ALT.get(num) or short_alt(text(cap)))
        a = ASSETS.get(FIGMAP.get(num, num))  # renumbered figures keep their old asset keys
        if num in PDA:
            a = PDA[num]
            pic = f'<div class="photo-plate"><img src="{a["src"]}" alt="{alt}" width="{a["w"]}" height="{a["h"]}"></div>'
            if num == '1.2.5': cap += f'<small class="credit">Credit: {html.escape(a["credit"])}</small>'
            outh.append(f'<figure id="{fid}" class="fig photo">{pic}<figcaption>{cap}</figcaption></figure>')
            continue
        if a and a['kind'] == 'photo':
            pic = f'<div class="photo-plate"><img src="{a["src"]}" alt="{alt}" loading="lazy" width="{a["w"]}" height="{a["h"]}"></div>'
            cls = ' photo'
            host = re.sub(r'^https?://(www\.)?([^/]+).*', r'\2', a['url'])
            cap += f'<small class="credit">{html.escape(a["credit"])} · <a href="{html.escape(a["url"])}" aria-label="Source of Figure {num} ({html.escape(host)})">source</a></small>'
            CREDITS.append((num, a))
        elif a and a['kind'] == 'drawing':
            pic = f'<div class="photo-plate drawing"><img src="{a["src"]}" alt="{alt}" loading="lazy" width="{a["w"]}" height="{a["h"]}"></div>'
            cls = ' drawing'
        elif a and a['kind'] == 'svg':
            pic = f'<div class="plate"><img src="{a["src"]}" alt="{alt}" loading="lazy"></div>'
            cls = ''
            if num in FULL_WIDTH: cls = ' full'
            cap += '<span class="orig">' + a['note'] + '</span>'
        elif img:
            pic = f'<div class="plate"><img src="{img[0]}" alt="{alt}" loading="lazy"></div>'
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
        heads = [re.sub(r'<[^>]+>', '', h).strip() for h in re.findall(r'<th[^>]*>(.*?)</th>', b, re.S)]
        if len(heads) >= 4:   # wide tables stack into one block per row on phones; each cell carries its column name
            def lab(row):
                cells = iter(heads)
                return re.sub(r'<td([^>]*)>', lambda m: f'<td{m.group(1)} data-l="{html.escape(next(cells, ""))}">', row.group(0))
            b = re.sub(r'<tr[^>]*>.*?</tr>', lambda r: lab(r) if '<td' in r.group(0) else r.group(0), b, flags=re.S)
            b = b.replace('<table>', '<table class="stack">')
        outh.append(f'<div class="scroll tbl">{b}</div>')
        continue
    if b.startswith('<p'):
        inner = re.sub(r'^<p[^>]*>|</p>$', '', b)
        if not t:
            continue
        if t.replace('*', '').replace(' ', '') == '':
            outh.append('<p class="orn">✦</p>'); continue
        if re.match(r'^–––.*–––$', t.strip()):   # the author's small subheadings in 6.3 (T10/W7)
            outh.append(f'<p class="subhd">{inner.strip()}</p>'); continue
        outh.extend('<p class="orn">✦</p>' if re.fullmatch(r'<p>[\s\u2001*]*\*[\s*]*</p>', x) else x for x in eqsplit(inner))   # rows of asterisks after a line break (T9/W8)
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

cred_html = ''
if CREDITS:
    cred_html = '<details class="credits"><summary>Image credits</summary><p>Editors&#8217; note: The photographs in this edition were added by the editors. Those with a credit line are not part of the public-domain dedication, and reusing them requires that credit.</p><p>The photographs are not part of the public-domain dedication. Each is used under the Creative Commons licence named in its credit (most are CC BY 4.0) and keeps that licence.</p><ul>' + ''.join(f'<li><b>Figure {n}.</b> {html.escape(a["long"])}</li>' for n, a in CREDITS) + '</ul></details>'
nfig = body.count('<figure')
PUBLIC = os.environ.get('PUBLIC') == '1'
EPUB = 'downloads/a-laymans-guide-to-the-dynamics-of-cosmology.epub'
PDF = 'downloads/a-laymans-guide-to-the-dynamics-of-cosmology.pdf'
PDF_MB = round(os.path.getsize(os.path.join('/home/user/laymans-guide-cosmology.github.io', PDF)) / 1e6) if os.path.exists(os.path.join('/home/user/laymans-guide-cosmology.github.io', PDF)) else 0
if PUBLIC:
    tpl = tpl.replace('%%DL%%', f'<a href="{EPUB}" download>Download the EPUB</a>. Kindle readers can send it to their device with Amazon’s Send to Kindle. ISBN 979-8-9835597-2-1.' + (f' For printing or reading page by page, <a href="{PDF}" download>download the PDF</a> (library edition, 7 × 10 in, {PDF_MB} MB, ISBN 979-8-9835597-3-8).' if PDF_MB else '')).replace('%%DLBTN%%', f'<a class="btn alt" href="{EPUB}" download>Download e-book</a>' + (f'<a class="btn alt" href="{PDF}" download>Download PDF</a>' if PDF_MB else ''))
else:
    tpl = tpl.replace('%%DL%%', "An EPUB edition is ready. Kindle readers can send it with Amazon’s Send to Kindle. The download link goes live with the public site.").replace('%%DLBTN%%', '')
KEY = os.environ.get('W3F_KEY', '')
if PUBLIC and KEY:
    tpl = tpl.replace('%%CONTACT%%', open(os.path.join(os.path.dirname(__file__), 'contact.html'), encoding='utf-8').read().replace('%%KEY%%', KEY))
else:
    tpl = tpl.replace('%%CONTACT%%', '')
SITE = 'https://laymans-guide-cosmology.github.io/'
if PUBLIC:
    desc = "Free online book explaining the dynamics of the expanding Universe: Hubble’s law, special and general relativity, the Big Bang, inflation and dark energy, using only high-school algebra and geometry. Read it online or download the EPUB. Public domain (CC0)."
    ld = {'@context': 'https://schema.org', '@type': 'Book', 'name': "A Layman’s Guide to the Dynamics of Cosmology",
          'alternateName': "A Layman’s Guide to Cosmology", 'url': SITE, 'inLanguage': 'en',
          'author': {'@type': 'Person', 'name': 'Anonymous'}, 'description': desc,
          'about': ['Cosmology', 'Expansion of the universe', "Hubble’s law", 'Special relativity', 'General relativity', 'Big Bang', 'Dark energy'],
          'genre': 'Popular science', 'isAccessibleForFree': True, 'license': 'https://creativecommons.org/publicdomain/zero/1.0/',
          'copyrightNotice': 'Dedicated to the public domain under CC0 1.0 Universal', 'image': SITE + 'og.jpg',
          'workExample': [{'@type': 'Book', 'bookFormat': 'https://schema.org/EBook', 'encodingFormat': 'application/epub+zip', 'url': SITE + EPUB, 'isbn': '9798983559721', 'isAccessibleForFree': True},
                          *([{'@type': 'Book', 'bookFormat': 'https://schema.org/EBook', 'encodingFormat': 'application/pdf', 'url': SITE + PDF, 'isbn': '9798983559738', 'isAccessibleForFree': True}] if PDF_MB else []),
                          {'@type': 'Book', 'bookFormat': 'https://schema.org/EBook', 'encodingFormat': 'text/html', 'url': SITE, 'isAccessibleForFree': True}],
          'hasPart': [{'@type': 'Chapter', 'name': (('Chapter %s: ' % c['n']) if c['n'] else '') + c['t'], 'url': SITE + '#' + c['id']} for c in toc]}
    seo = f'''<link rel="canonical" href="{SITE}">
<meta name="robots" content="index, follow">
<meta property="og:type" content="book">
<meta property="og:site_name" content="A Layman’s Guide to the Dynamics of Cosmology">
<meta property="og:title" content="A Layman’s Guide to the Dynamics of Cosmology">
<meta property="og:description" content="{html.escape(desc)}">
<meta property="og:url" content="{SITE}">
<meta property="og:image" content="{SITE}og.jpg">
<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">
<meta property="og:image:alt" content="Cover of A Layman’s Guide to the Dynamics of Cosmology">
<meta name="twitter:card" content="summary_large_image">
<meta name="keywords" content="cosmology, expanding universe, Hubble’s law, Big Bang, dark energy, general relativity, special relativity, free book, public domain, popular science">
%%VERIFY%%
<script type="application/ld+json">{json.dumps(ld, ensure_ascii=False).replace('<', '\\u003c')}</script>'''
    seo = seo.replace('%%VERIFY%%', ''.join(f'<meta name="{k}" content="{html.escape(v)}">' for k, v in (('google-site-verification', os.environ.get('GSV', '')), ('msvalidate.01', os.environ.get('BSV', ''))) if v))
    tpl = tpl.replace('%%SEO%%', seo).replace('<title>A Layman\'s Guide to Cosmology</title>', '<title>A Layman\'s Guide to the Dynamics of Cosmology: free online book</title>').replace('content="A free, public-domain primer on the dynamics of the expanding Universe. Read online or order the hardcover."', 'content="' + html.escape(desc) + '"')
else:
    tpl = tpl.replace('%%SEO%%', '')
if PDA:   # e-book: courtesy credits for the public-domain photographs
    body += ('<section class="chap" id="photo-credits"><h2>Image credits</h2><p>The photographs in this e-book were added by the editors. '
             'They are in the public domain, and no credit is required to reuse them, except Figure 1.2.5, which carries its NASA/ESA credit. '
             'The credits below are given as a courtesy.</p><ul>'
             + ''.join(f'<li><b>Figure {n}.</b> {html.escape(PDJ[n]["subject"])}: {html.escape(PDJ[n]["credit"])}.</li>'
                       for n in sorted(PDA, key=lambda k: [int(x) for x in k.split('.')])) + '</ul></section>')
res = tpl.replace('%%BOOK%%', body).replace('%%CREDITS%%', cred_html).replace('%%TOC%%', json.dumps(toc, ensure_ascii=False))
open(out, 'w', encoding='utf-8').write(res)
print('figs', nfig, 'chapters', len(toc), 'dropped:', file=sys.stderr)
for d in dropped: print('   ', repr(d[:70]), file=sys.stderr)
print('eqs', body.count('class="eq"'), file=sys.stderr)
