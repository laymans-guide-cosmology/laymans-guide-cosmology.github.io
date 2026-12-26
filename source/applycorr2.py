"""Apply approved-2026-12-24.json style corrections to pandoc HTML.
Matching is done on the visible text (tags removed, entities decoded, <sup>2</sup> read as ²,
<sup>3</sup> as ³, other <sup>x</sup> as ^(x), <sub>x</sub> as _x, whitespace collapsed). Only the characters that differ between old and
new are replaced in the HTML, so the surrounding markup is kept."""
import json, re, sys, html, os
src, corr, out = sys.argv[1:4]
s = open(src, encoding='utf-8').read()
SUP = {'2': '²', '3': '³'}
SUPRE = re.compile(r'<sup>([23])</sup>'); ENTRE = re.compile(r'&(#?\w+);')
DIGSUB = re.compile(r'([0-9]+)</sub>')
TOSUB = str.maketrans('0123456789', '₀₁₂₃₄₅₆₇₈₉')
DIGSUP = re.compile(r'([0-9-]+)</sup>')
TOSUP = str.maketrans('0123456789-', '⁰¹²³⁴⁵⁶⁷⁸⁹⁻')
FROMSUB = str.maketrans('₀₁₂₃₄₅₆₇₈₉', '0123456789')
FROMSUP = str.maketrans('⁰¹²³⁴⁵⁶⁷⁸⁹⁻', '0123456789-')
DASH = str.maketrans({'-': '–', '−': '–', "'": '′', '₀': '0', '₁': '1', '₂': '2', '₃': '3', '₄': '4', '₅': '5', '₆': '6', '₇': '7', '₈': '8', '₉': '9'})

def project(s):
    chars, pos = [], []   # visible chars and their [start, end) span in s
    i = 0
    while i < len(s):
        m = SUPRE.match(s, i)
        if m:
            chars.append(SUP[m.group(1)]); pos.append((i, m.end())); i = m.end(); continue
        if s[i] == '<':
            j = s.index('>', i) + 1; tag = s[i:j]
            if tag == '<sub>':
                m = DIGSUB.match(s, j)
                if m:  # numeric subscript: read as Unicode subscript digits, each mapped to its own character
                    for c in range(m.start(1), m.end(1)):
                        chars.append(s[c].translate(TOSUB)); pos.append((c, c + 1))
                    i = m.end(); continue
                chars.append('_'); pos.append((i, j))
            elif tag == '<sup>':
                m = DIGSUP.match(s, j)
                if m:  # numeric superscript: read as Unicode superscript digits, each mapped to its own character
                    for c in range(m.start(1), m.end(1)):
                        chars.append(s[c].translate(TOSUP)); pos.append((c, c + 1))
                    i = m.end(); continue
                chars += ['^', '(']; pos += [(i, j), (i, j)]
            elif tag == '</sup>': chars.append(')'); pos.append((i, j))
            i = j; continue
        m = ENTRE.match(s, i)
        if m:
            chars.append(html.unescape(m.group(0))); pos.append((i, m.end())); i = m.end(); continue
        c = ' ' if s[i].isspace() else s[i]
        if c == ' ' and chars and chars[-1] == ' ':
            pos[-1] = (pos[-1][0], i + 1)
        else:
            chars.append(c); pos.append((i, i + 1))
        i += 1
    return ''.join(chars), pos

bad = 0
HTML_NEW = {
    '3b': ('<em>R</em> =\n-2<em>E</em>′<em><sub>R</sub></em>/<em>GM</em>.',
           '<em>R</em> =\n–<em>GM</em>/<em>E</em>′<em><sub>R</sub></em>.'),
    '6': ('<em>ρ</em><sub>I0</sub>(<em>a</em>/<em>a</em><sub>I0</sub>)<sup>2</sup>\u2001<em>M</em><sub>I</sub>\n= <em>M</em><sub>I0</sub><em>a</em>/<em>a<sub>S</sub></em><sub>0</sub>',
          '<em>ρ</em><sub>I0</sub>(<em>a</em><sub>I0</sub>/<em>a</em>)<sup>2</sup>\u2001<em>M</em><sub>I</sub>\n= <em>M</em><sub>I0</sub><em>a</em>/<em>a</em><sub>I0</sub>'),
    '7b': ('by a factor of 1 ×\n10<sup>20</sup><em>α</em><sub>I</sub><sup>1/2</sup> from',
           'by a factor of 7 ×\n10<sup>23</sup>/<em>α</em><sub>I</sub><sup>1/2</sup> from'),
    '8': ('is to grow as the\nuniverse expands (i.e., as <em>a</em>/<em>a<sub>I</sub></em><sub>0</sub>\ngrows), then we must have',
          'is to grow faster than <em>a</em>/<em>a</em><sub>I0</sub> as the\nuniverse expands, then we must have'),
    'A': ('must increase exactly as the Lorentz\ncontraction factor: <em>ρ\u00a0=\u00a0γρ</em><sub>0</sub>,',
          'must increase exactly as the fourth power of the Lorentz\ncontraction factor: <em>ρ\u00a0=\u00a0γ</em><sup>4</sup><em>ρ</em><sub>0</sub>,'),
    'B1': ('<sub>0</sub> = 2.74 ×\n10<sup>-4</sup> and <em>Ω<sub>M</sub></em><sub>0</sub> = 0.309, from',
           '<sub>0</sub> = 9.15 ×\n10<sup>-5</sup> and <em>Ω<sub>M</sub></em><sub>0</sub> = 0.315, from'),
    'C2': ('<em>a</em><sub>0</sub>/<em>a</em> is about 1030).', '<em>a</em><sub>0</sub>/<em>a</em> is about 1090).'),
    'C4': ('factor of (1030)<sup>3</sup> ≈ 1.1 × 10<sup>9</sup>', 'factor of (1090)<sup>3</sup> ≈ 1.3 × 10<sup>9</sup>'),
    'C6': ('<sup>3</sup>]<sup>-1/2</sup>\n≈ 5 × 10<sup>-5</sup>,', '<sup>3</sup>]<sup>-1/2</sup>\n≈ 4 × 10<sup>-5</sup>,'),
}
FORCE = {'6', '7b', '8', 'A', 'B1', 'C2', 'C4', 'C6'}  # the visible-text form of these differs from the JSON (a_S_0), so use the markup pair directly
ONLY = set(filter(None, os.environ.get('ONLY', '').split(',')))
for k, it in json.load(open(corr))['approved'].items():
    if ONLY and k not in ONLY: continue
    o = ' '.join(it['old'].split()); n = ' '.join(it['new'].split())
    if k in FORCE:
        old_html, new_html = HTML_NEW[k]
        if s.count(old_html) != 1: print(f'MISMATCH {k}', file=sys.stderr); bad += 1; continue
        s = s.replace(old_html, new_html); print(f'ok {k} (markup)', file=sys.stderr); continue
    text, pos = project(s)
    hits = [m.start() for m in re.finditer(re.escape(o), text)]
    if not hits:  # the manuscript writes minus signs as en dashes, primes sometimes as '
        hits = [m.start() for m in re.finditer(re.escape(o.translate(DASH)), text.translate(DASH))]
    alln = it.get('all_occurrences')
    if alln and len(hits) == alln and o.replace(' ', '').isalpha() and n.replace(' ', '').isalpha():
        # a plain word replaced everywhere it occurs (count checked against the approval)
        s = re.sub(r'(?<![A-Za-z])' + re.escape(o) + r'(?![A-Za-z])', n, s)
        print(f'ok {k} (x{alln})', file=sys.stderr); continue
    if len(hits) != 1:
        print(f'MISMATCH {k}: found {len(hits)}', file=sys.stderr); bad += 1; continue
    p = 0
    while p < min(len(o), len(n)) and o[p] == n[p]: p += 1
    q = 0
    while q < min(len(o), len(n)) - p and o[-1-q] == n[-1-q]: q += 1
    SS = set('⁰¹²³⁴⁵⁶⁷⁸⁹⁻₀₁₂₃₄₅₆₇₈₉')
    h = hits[0]
    # widen the changed range to whole super/subscript digit runs, in the text and in the new wording alike
    while p > 0 and o[p - 1] in SS: p -= 1
    while q > 0 and o[len(o) - q] in SS: q -= 1
    a, b = h + p, h + len(o) - q          # changed range in text
    ins = html.escape(n[p:len(n) - q], quote=False)
    if b > a:
        hs, he = pos[a][0], pos[b - 1][1]
    else:  # pure insertion: attach it to the end of the text before it, inside the same element
        hs = he = pos[a][0]
        if a > 0 and re.search(r'</?(p|div|li|figcaption|h\d|blockquote)\b', s[pos[a - 1][1]:pos[a][0]]):
            hs = he = pos[a - 1][1]  # do not let an insertion fall outside its paragraph
    for t in ('sup', 'sub'):  # take the whole tag group when the range starts or ends on one
        if b > a and text[a] in SS and s[hs - 5:hs] == f'<{t}>': hs -= 5
        if b > a and text[b - 1] in SS and s[he:he + 6] == f'</{t}>': he += 6
    ins = re.sub('[⁰¹²³⁴⁵⁶⁷⁸⁹⁻]+', lambda m: '<sup>' + m.group(0).translate(FROMSUP) + '</sup>', ins)
    ins = re.sub('[₀₁₂₃₄₅₆₇₈₉]+', lambda m: '<sub>' + m.group(0).translate(FROMSUB) + '</sub>', ins)
    if k in HTML_NEW:  # changes that need new markup: replace the whole changed run, tags included
        hs = s.rfind('>', 0, hs) + 1 if s[hs - 1:hs] == '>' else hs
        old_html, new_html = HTML_NEW[k]
        assert s.count(old_html) == 1, k
        s = s.replace(old_html, new_html); print(f'ok {k} (markup)', file=sys.stderr); continue
    # a number that replaces an italic letter is set upright
    if s[hs - 4:hs] == '<em>' and s[he:he + 5] == '</em>' and not re.search(r'[A-Za-zα-ωΑ-Ω]', ins):
        hs -= 4; he += 5
    s = s[:hs] + ins + s[he:]
    print(f'ok {k}', file=sys.stderr)
s = s.replace('<sub></sub>', '').replace('<sup></sup>', '')
open(out, 'w', encoding='utf-8').write(s)
sys.exit(1 if bad else 0)
