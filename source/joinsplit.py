"""Rejoin sentences that the manuscript splits around a figure, a table or drawing labels (approved 2026-12-28: F1, F2, W5, W6, E4).
The two halves become one paragraph where the first half stood; the figure or table follows it. No wording changes.
Usage: joinsplit.py in.html out.html"""
import re, sys
src, out = sys.argv[1:3]
s = open(src, encoding='utf-8').read()
PAIRS = [  # (end of the first half, start of the second half)
    ('fundamental facts about our\nUniverse: as first', 'illustrated by'),                       # F1, Section 1.2
    ('the\nevents along a light', 'beam that leaves the origin'),                                 # F2, Section 5.3
    ('represented by the “cosmological constant,” <em>Λ</em>. The', 'cosmological constant'),     # W5/E4, Table I.1
    ("doesn’t\nmake it brighter, only bigger", '(unless the object is a distant star'),           # W6, Figure 1.2.9
    ('assumed to be due to an as-', 'yet unknown form of matter'),                                # Section 1.2, hyphenated word split by Figure 1.2.12
]
for a, b in PAIRS:
    i = s.find(a); assert i >= 0 and s.count(a) == 1, a
    e = s.index('</p>', i); assert e - (i + len(a)) < 3, 'first half does not end its paragraph: ' + a
    m = re.compile(r'<p>[\u2001 ]*' + re.escape(b)).search(s, e); assert m, b
    ce = s.index('</p>', m.end())
    second = s[m.start() + 3:ce].lstrip('\u2001 ')
    s = s[:e] + ('' if a.endswith('-') else ' ') + second + s[e:m.start()] + s[ce + 4:]
open(out, 'w', encoding='utf-8').write(s)
print('joined', len(PAIRS), 'split sentences', file=sys.stderr)
