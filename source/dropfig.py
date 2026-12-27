"""Drop Figure 1.2.6 (approved 2026-12-26, file c) and renumber 1.2.7-1.2.13 as 1.2.6-1.2.12 in one pass.
Usage: dropfig.py in.html approved-2026-12-26-c.json out.html  (run after H1-H3, H6 and H8 are applied; it does H5 and H7 itself)"""
import json, re, sys
src, spec, out = sys.argv[1:4]
s = open(src, encoding='utf-8').read()
d = json.load(open(spec, encoding='utf-8'))
n0 = len(s)
s, k = re.subn(r'<p>Figure 1\.2\.6\. The fourth of four "deep sky" Hubble photographs\.</p>\n?', '', s)
assert k == 1, 'Figure 1.2.6 caption not found'
# H5 and H7: the same old text twice in Section 1.2, both with the same new text
s, k = re.subn(r'(Figures\s+)1\.2\.3-1\.2\.6(?!\d)', r'\g<1>1.2.3-1.2.5', s)
assert k == 2, 'H5/H7: expected 2, found %d' % k
mp = d['renumber_last']['map']
s, k = re.subn(r'(Figures?\s+)(1\.2\.\d+)(?![\d])', lambda m: m.group(1) + mp.get(m.group(2), m.group(2)), s)
vis = re.sub(r'\s+', ' ', re.sub(r'<[^>]+>', '', s))
left = [x for x in (r'\bof four "?deep', r'\bother three deep', r'1\.2\.13', r'1\.2\.3 ?[-–] ?1\.2\.6') if re.search(x, vis)]
open(out, 'w', encoding='utf-8').write(s)
print('figure 1.2.6 dropped; figure references scanned:', k, '; leftovers:', left or 'none', file=sys.stderr)
if left: sys.exit(1)
