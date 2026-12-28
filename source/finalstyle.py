"""Last text step: the editor's house style (corrections/house-style-2026-12-28/housestyle.py) on the book,
then the same style on the text built from other data: contents and side lists, page title, alt text, image credits.
Usage: finalstyle.py page.html --held EQ3,G4   (edits in place)"""
import json, re, sys, html
HS = __import__('os').environ.get('HS', '/mnt/project-files/corrections/house-style-2026-12-28')
sys.path.insert(0, HS); sys.path.insert(1, __import__('os').path.dirname(__file__))
import housestyle
page = sys.argv[1]
held = sys.argv[sys.argv.index('--held') + 1].split(',') if '--held' in sys.argv else []
s = open(page, encoding='utf-8').read()
log = []
s = housestyle.whole(s, held, log)
print('\n'.join(log), file=sys.stderr)
bad = [l for l in log if 'CHECK' in l]
def sty(frag):  # style only (no G or EQ items) on a small HTML fragment
    return housestyle.upright_done(housestyle.style(frag, []))
# contents and side lists (JSON in the page script)
m = re.search(r'const TOC=(\[.*?\]);\n', s, re.S)
if m:
    toc = json.loads(m.group(1))
    for c in toc:
        c['t'] = sty(c['t'])
        for x in c['s']: x['h'] = sty(x['h'])
    s = s[:m.start(1)] + json.dumps(toc, ensure_ascii=False) + s[m.end(1):]
# alt text and aria labels
s = re.sub(r'(<img\b[^>]*\balt=")([^"]*)(")', lambda m: m.group(1) + html.escape(re.sub(r'<[^>]+>', '', sty(html.unescape(m.group(2)))), quote=True) + m.group(3), s)
# image credits block and the page title
s = re.sub(r'<details class="credits">.*?</details>', lambda m: sty(m.group(0)), s, flags=re.S)
s = re.sub(r'(<title>)(.*?)(</title>)', lambda m: m.group(1) + re.sub(r'<[^>]+>', '', sty(m.group(2))) + m.group(3), s)
open(page, 'w', encoding='utf-8').write(s)
if bad: sys.exit('house style: passages not found: ' + '; '.join(bad))
