#!/bin/bash
# Full public rebuild: corrections -> site (KaTeX) -> EPUB. Run from ~/work.
set -e
R=/home/user/laymans-guide-cosmology.github.io
A=/mnt/project-files/corrections/approved-2026-12-24.json
AD=$A:/mnt/project-files/corrections/approved-2026-12-25.json
# Symbol-font absolute-value bars (private-use U+F8F4/U+F8F5) become a plain |
python3 -I -c "import sys;s=open(sys.argv[1],encoding='utf-8').read();open(sys.argv[2],'w',encoding='utf-8').write(s.replace(chr(0xF8F5),'|').replace(chr(0xF8F4),'|'))" src/body_corr.html /tmp/bc_0.html
python3 -I scripts/applycorr2.py /tmp/bc_0.html $A /tmp/bc_a.html
B=/mnt/project-files/corrections/approved-2026-12-25.json
python3 -I scripts/applycorr2.py /tmp/bc_a.html $B /tmp/bc_b.html
C=/mnt/project-files/corrections/approved-2026-12-26.json
# cleared for building: P1-P4 and batch 4 (W-), except the renumberings W-C*, which renumber.py applies
ONLY=$(python3 -I -c "import json,sys;print(','.join(k for k in json.load(open(sys.argv[1]))['approved'] if k[0]=='P' or (k.startswith('W-') and not k.startswith(('W-C','W-E')))))" $C) python3 -I scripts/applycorr2.py /tmp/bc_b.html $C /tmp/bc_c0.html
python3 -I scripts/renumber.py /tmp/bc_c0.html $C /tmp/bc_c.html
python3 -I scripts/inlinemath.py /tmp/bc_c.html /mnt/project-files/corrections/square-roots-2026-12-26/square-roots-v2.json /tmp/bc_d.html
# formula readability (2026-12-26): inline layouts, then upright letter styles; displayed layouts come from equations.json
FR=/mnt/project-files/corrections/formula-readability-2026-12-26
python3 -I scripts/inlinemath.py /tmp/bc_d.html $FR/approved.json /tmp/bc_e.html
python3 -I scripts/letters.py /tmp/bc_e.html $FR/approved-letters.json /tmp/bc_f.html
python3 -I scripts/parens.py /tmp/bc_f.html $FR/approved-parentheses.json /tmp/bc_g.html
# batch G1-G5 (approved 2026-12-26); G2 reverses W-B3, so it comes last
python3 -I scripts/applycorr2.py /tmp/bc_g.html /mnt/project-files/corrections/approved-2026-12-26-b.json /tmp/bc_h.html
# file c: drop Figure 1.2.6 (H1-H3, H6, H8 here; H5 and H7 share one old text, so dropfig.py does both), then renumber 1.2.7-1.2.13 in one pass; PH1-PH3 wait for the e-book photos
ONLY=H1,H2,H3,H6,H8 python3 -I scripts/applycorr2.py /tmp/bc_h.html /mnt/project-files/corrections/approved-2026-12-26-c.json /tmp/bc_i.html
python3 -I scripts/dropfig.py /tmp/bc_i.html /mnt/project-files/corrections/approved-2026-12-26-c.json /tmp/bc_j.html
# the increment sign U+2206 becomes the Greek letter Delta U+0394, so screen readers say "Delta" (approved 2026-12-27)
python3 -I -c "import sys; open(sys.argv[2],'w',encoding='utf-8').write(open(sys.argv[1],encoding='utf-8').read().replace(chr(0x2206),chr(0x394)))" /tmp/bc_j.html /tmp/bc_k.html
# sentences the manuscript splits around a figure, a table or drawing labels become one paragraph again (approved 2026-12-28: F1, F2, W5, W6)
python3 -I scripts/joinsplit.py /tmp/bc_k.html src/body_corr2.html
# website only: Figure 1.2.6 caption fits its whole-sky photo (approved 2026-12-27); the e-book keeps the original
python3 -I -c "
import sys,re
s=open(sys.argv[1],encoding='utf-8').read()
s,k=re.subn(r'Milky Way galaxy taken\s+from the northern hemisphere\. The large glow to the right is the nuclear', 'Milky Way galaxy, covering the whole sky. The large glow at the center is the nuclear', s)
assert k==1, 'caption 1.2.6 not found'
open(sys.argv[2],'w',encoding='utf-8').write(s)" src/body_corr2.html src/body_web.html
PUBLIC=1 TWOSTYLE=web APPROVED=$AD ASSETS=/mnt/project-files/print-edition/web-assets/web-assets.json W3F_KEY=e9adb7ac-6267-4fc0-9e73-8b99e7b22bff python3 -I scripts/build.py src/body_web.html scripts/template.html $R/pre.html | head -1
python3 -I scripts/eqs.py $R/pre.html /tmp/eq_pub.json $R/index.html | tail -1; rm $R/pre.html
python3 -I scripts/animations.py $R/index.html ~/work/anim/manifest.json
# house style, the last text step (approved 2026-12-28; held items stay as written)
python3 -I scripts/finalstyle.py $R/index.html --held EQ3,G4,G6,G11,G14,G20a
# e-book only: captions PH1-PH3 go with the public-domain photographs (old numbers 1.2.8, 1.2.12, 1.2.13 = new 1.2.7, 1.2.11, 1.2.12)
ONLY=PH1,PH2,PH3 python3 -I scripts/applycorr2.py src/body_corr2.html /mnt/project-files/corrections/approved-2026-12-26-c.json src/body_epub.html
PD=/mnt/project-files/figures/public-domain-2026-12-26/final TWOSTYLE=epub APPROVED=$AD python3 -I scripts/build.py src/body_epub.html scripts/template.html ebuild/pre.html >/dev/null
EQ_OUTPUT=mathml python3 -I scripts/eqs.py ebuild/pre.html /tmp/eq_ep.json ebuild/pre_mm.html
python3 -I scripts/finalstyle.py ebuild/pre_mm.html --held EQ3,G4,G6,G11,G14,G20a
python3 -I scripts/mkepub.py ebuild/pre_mm.html ebuild/book.html; rm ebuild/pre_mm.html
cd ebuild
for f in $(grep -o 'fig/d-[0-9-]*\.svg' book.html | sort -u); do
  n=$(basename $f .svg | sed 's/^d-//; s/-/./g'); convert /mnt/project-files/figures/proposed-2026-12-24/fig-$n.png -strip ${f%.svg}.png; sed -i "s|$f|${f%.svg}.png|" book.html; done
python3 -I ../scripts/epubmath.py hide book.html
pandoc book.html -f html -o cosmology.epub --metadata-file meta.yaml --css epub.css --epub-cover-image cover.jpg --toc --split-level=1 --resource-path=.
python3 -I ../scripts/epubmath.py restore book.html cosmology.epub
cp cosmology.epub $R/downloads/a-laymans-guide-to-the-dynamics-of-cosmology.epub
cp cosmology.epub "/mnt/project-files/web-edition/A Laymans Guide to the Dynamics of Cosmology.epub"
cp book.html ../epub/book.html
cd ..; cp scripts/build.py scripts/applycorr2.py scripts/mkepub.py scripts/publish.sh scripts/template.html scripts/eqs.py scripts/render.js scripts/inlinemath.py scripts/rasterize.js scripts/renumber.py scripts/letters.py scripts/epubmath.py scripts/parens.py scripts/contact.html scripts/animations.py scripts/dropfig.py scripts/joinsplit.py scripts/finalstyle.py $R/source/
# the public copy of the house-style script says "the editor" instead of a name
sed -E "s/\(([A-Z][a-z]+), 2026-12-28\)/(the editor, 2026-12-28)/" /mnt/project-files/corrections/house-style-2026-12-28/housestyle.py > $R/source/housestyle.py
cp scripts/build.py scripts/applycorr2.py scripts/mkepub.py scripts/publish.sh scripts/template.html scripts/eqs.py scripts/render.js scripts/inlinemath.py scripts/rasterize.js scripts/renumber.py scripts/letters.py scripts/epubmath.py scripts/parens.py scripts/contact.html scripts/animations.py scripts/dropfig.py scripts/joinsplit.py scripts/finalstyle.py /mnt/project-files/corrections/house-style-2026-12-28/housestyle.py /mnt/project-files/web-edition/build/
# drop figure files the page no longer uses
(cd $R && for f in fig/*; do grep -q "$f" index.html || rm -f "$f"; done)
~/work/private/namecheck.sh   # private pre-push check, kept outside the repo
