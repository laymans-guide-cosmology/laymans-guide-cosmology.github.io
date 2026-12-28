"""Make epub/book.html from a non-KaTeX site build (pre.html). Usage: mkepub.py pre.html book.html"""
import re, sys, html
s = open(sys.argv[1], encoding='utf-8').read()
a = s.index('<section class="chap"'); b = s.index('</article>')
body = s[a:b]
body = re.sub(r'<header class="ch"><span class="num">(Chapter \d+)</span><h2>(.*?)</h2></header>', r'<h1>\1: \2</h1>', body, flags=re.S)
body = re.sub(r'<header class="ch"><h2>(.*?)</h2></header>', r'<h1>\1</h1>', body, flags=re.S)
body = re.sub(r'<h3 id="([^"]+)"><span>([\d.]+)</span>\s*(.*?)</h3>', r'<h2 id="\1">\2 \3</h2>', body, flags=re.S)
body = re.sub(r'</?section[^>]*>', '', body)
body = body.replace('<i>(', '<span class="num">(').replace(')</i></div>', ')</span></div>')
body = re.sub(r'(<span class="num">\([^<]*\))</i>', r'\1</span>', body)
body = body.replace(' loading="lazy"', '')
front = ('<div class="legal"><p>This book is in the public domain. To the extent possible under law, '
         'the author has waived all copyright and related rights to this work (Creative Commons CC0 1.0). The author has chosen to remain anonymous.</p>\n'
         '<p>Published by Lucretius Press. E-book ISBN 979-8-9835597-2-1. DOI 10.5281/zenodo.25672562. '
         'Library of Congress Control Number 2026974352.</p></div>\n<h1 class="unnumbered unlisted dedication">In honor of Lucretius</h1>')
out = ('<!DOCTYPE html><html><head><meta charset="utf-8"><title>A Layman\'s Guide to the Dynamics of Cosmology</title></head><body>'
       + front + body + '</body></html>')
# pandoc drops classes on <p>, so the ornament and the small subheadings travel in a classed <div>
out = re.sub(r'<p class="(orn|subhd)">(.*?)</p>', r'<div class="\1"><p>\2</p></div>', out)
open(sys.argv[2], 'w', encoding='utf-8').write(out)
