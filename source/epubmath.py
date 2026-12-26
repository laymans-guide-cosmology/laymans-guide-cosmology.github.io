"""Put KaTeX's MathML into the EPUB unchanged (pandoc would round-trip it through TeX and lose upright letters).
  epubmath.py hide book.html          -> replaces each <math> with a placeholder, keeps the MathML in book.math.json
  epubmath.py restore book.html x.epub -> puts the MathML back into the EPUB and marks those pages as MathML"""
import json, re, sys, zipfile, shutil, os
mode, book = sys.argv[1:3]
store = book + '.math.json'
if mode == 'hide':
    s = open(book, encoding='utf-8').read(); ms = []
    def ph(m):
        ms.append(m.group(1)); return f'<span class="mm">MMPH{len(ms):04d}</span>'
    s = re.sub(r'<span class="katex">(<math\b.*?</math>)</span>', ph, s, flags=re.S)
    open(book, 'w', encoding='utf-8').write(s); json.dump(ms, open(store, 'w', encoding='utf-8'), ensure_ascii=False)
    print('math hidden:', len(ms), file=sys.stderr)
else:
    epub = sys.argv[3]; ms = json.load(open(store, encoding='utf-8')); tmp = epub + '.tmp'
    zin = zipfile.ZipFile(epub); zout = zipfile.ZipFile(tmp, 'w')
    names = zin.namelist(); withmath = set(); done = 0
    for n in names:
        data = zin.read(n)
        if n.endswith('.xhtml'):
            t = data.decode('utf-8')
            t2, k = re.subn(r'MMPH(\d{4})', lambda m: ms[int(m.group(1)) - 1], t)
            if k: withmath.add(os.path.basename(n)); done += k; data = t2.encode('utf-8')
        info = zipfile.ZipInfo(n, date_time=zin.getinfo(n).date_time)
        info.compress_type = zipfile.ZIP_STORED if n == 'mimetype' else zipfile.ZIP_DEFLATED
        zout.writestr(info, data)
    zout.close()
    # mark pages that hold MathML in the package file
    zin = zipfile.ZipFile(tmp); zout = zipfile.ZipFile(epub, 'w')
    for n in zin.namelist():
        data = zin.read(n)
        if n.endswith('.opf'):
            t = data.decode('utf-8')
            def mark(m):
                item = m.group(0)
                href = re.search(r'href="([^"]+)"', item).group(1)
                if os.path.basename(href) in withmath and 'mathml' not in item:
                    if 'properties="' in item: item = item.replace('properties="', 'properties="mathml ')
                    else: item = item.replace('<item ', '<item properties="mathml" ')
                return item
            data = re.sub(r'<item\b[^>]*>', mark, t).encode('utf-8')
        info = zipfile.ZipInfo(n, date_time=zin.getinfo(n).date_time)
        info.compress_type = zipfile.ZIP_STORED if n == 'mimetype' else zipfile.ZIP_DEFLATED
        zout.writestr(info, data)
    zout.close(); os.remove(tmp)
    b = open(book, encoding='utf-8').read()   # book.html gets its MathML back too
    b = re.sub(r'<span class="mm">MMPH(\d{4})</span>', lambda m: '<span class="katex">' + ms[int(m.group(1)) - 1] + '</span>', b)
    open(book, 'w', encoding='utf-8').write(b); os.remove(store)
    left = len(ms) - done
    print('math restored:', done, 'of', len(ms), 'in', len(withmath), 'pages', file=sys.stderr)
    if left: sys.exit('math placeholders lost: %d' % left)
