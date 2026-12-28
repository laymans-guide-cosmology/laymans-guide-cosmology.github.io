"""Place the approved animations (CC0) beside their passages in the built web page.
Usage: animations.py index.html manifest.json   (edits index.html in place; copies files to anim/)
Each goes after its figure if the entry names one in its section, otherwise after the first paragraph of the section."""
import json, re, sys, html, os, shutil

import re as _re
_US = {'labelled': 'labeled', 'labelling': 'labeling', 'centre': 'center', 'centred': 'centered', 'centres': 'centers',
       'grey': 'gray', 'greys': 'grays', 'colour': 'color', 'colours': 'colors', 'coloured': 'colored', 'neighbour': 'neighbor', 'neighbours': 'neighbors', 'travelling': 'traveling', 'travelled': 'traveled', 'traveller': 'traveler'}
def us(t):
    """Editors' wording only: American spelling (W10) and curly quotes and apostrophes (S1)."""
    t = _re.sub(r'\b(' + '|'.join(_US) + r')\b', lambda m: _US[m.group(1).lower()] if m.group(1).islower() else _US[m.group(1).lower()].capitalize(), t, flags=_re.I)
    t = _re.sub(r"(?<=\w)'", '\u2019', t)
    t = _re.sub(r"'(?=\w)", '\u2018', t).replace("'", '\u2019')
    t = _re.sub(r'(^|[\s(\[])"', '\\1\u201c', t).replace('"', '\u201d')
    return t
page, man = sys.argv[1:3]
SRC = os.path.dirname(os.path.abspath(man))
# approved by the editor 2026-12-27: the 17 that agree with the corrected text
LEAVE_OUT = {'6-4-scale.mp4', '7-2-angular.mp4', '7-3-candles.mp4', '8-1-first-minutes.mp4'}
s = open(page, encoding='utf-8').read()
dst = os.path.join(os.path.dirname(page), 'anim'); os.makedirs(dst, exist_ok=True)
keep = set(); n = 0
for x in json.load(open(man, encoding='utf-8')):
    if x['video'] in LEAVE_OUT: continue
    base = x['video'][:-4]; e = html.escape
    for f in (x['video_narrated'], x['vtt_narrated']): shutil.copy(os.path.join(SRC, f), os.path.join(dst, f)); keep.add(f)
    from PIL import Image
    Image.open(os.path.join(SRC, x['poster'])).convert('RGB').save(os.path.join(dst, base + '.jpg'), quality=82); keep.add(base + '.jpg')
    block = (f'<figure class="anim" id="anim-{e(base)}"><video controls preload="none" playsinline width="1280" height="720" poster="anim/{e(base)}.jpg">'
             f'<source src="anim/{e(x["video_narrated"])}" type="video/mp4">'
             f'<track kind="captions" src="anim/{e(x["vtt_narrated"])}" srclang="en" label="English" default></video>'
             f'<figcaption><b>Animation.</b> {e(us(x["title"]))} <span class="len">({round(x["seconds_narrated"])} s, narrated, with captions)</span>'
             f'<details><summary>Text description</summary><p>{e(us(x["description"].replace(chr(0x2206), chr(0x394))))}</p></details></figcaption></figure>\n')
    sec = x['anchor']; num = x['section'].split('–')[0]
    figs = re.findall(r'Figures? ([\d.]+)(?: and ([\d.]+))?', x.get('figure') or '')
    figs = [f for t in figs for f in t if f and f.startswith(num + '.') or (f and f == num)]
    pos = -1
    if figs:
        m = re.search(r'<figure id="fig-%s"[^>]*>.*?</figure>\n?' % re.escape(figs[-1].replace('.', '-')), s, re.S)
        if m:
            pos = m.end()
            while s.startswith('<figure class="anim"', pos): pos = s.index('</figure>', pos) + len('</figure>\n')
    if pos < 0:
        h = s.index(f'<h3 id="{sec}">'); pos = s.index('</p>', h) + 4
    s = s[:pos] + block + s[pos:]; n += 1
for f in os.listdir(dst):
    if f not in keep: os.remove(os.path.join(dst, f))
open(page, 'w', encoding='utf-8').write(s)
print('animations placed:', n, file=sys.stderr)
