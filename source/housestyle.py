#!/usr/bin/env python3
"""Last text step of every edition: the approved EQ and G fixes, then house style S1-S11 (the editor, 2026-12-28).
Run on the FINISHED page (after equations are placed), never before the older corrections, whose old text it would hide.
  python3 -I housestyle.py in.html out.html [--held EQ3,G4,G6]     (runs from any folder; prints a count per rule)
Formulas, scripts, drawings and animations are left alone. Running it twice changes nothing."""
import json, os, re, sys
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
from vis import Vis
APPROVED = os.path.join(HERE, '..', 'approved-2026-12-28.json')
NB = '\u00a0'
QO = set(' \u00a0(["\u201c\u2018\u2013\u2014\u2029')

def norm(s):  # match whatever quote, space or dash form the edition holds
    out = ''
    for c in s:
        if c in '"\u201c\u201d': out += '["\u201c\u201d]'
        elif c in "'\u2019": out += "['\u2019]"
        elif c == ' ': out += '[ \u00a0]+'
        elif c == '\u2013': out += '\u2013'
        else: out += re.escape(c)
    return out

def fixes(src, held, log):
    A = json.load(open(APPROVED))['approved']
    v = Vis(src)
    for k, a in A.items():
        if not re.match(r'G\d', k) or re.match(r'G\d+', k).group(0) in held or k in held: continue
        # '.' and '(' in captions may sit in another tag, which Vis already bridges
        ms = list(re.finditer(norm(a['old']), v.text))
        if len(ms) != 1:
            log.append(f'{k}: {len(ms)} matches' + (' (already done)' if not ms and re.search(norm(a['new']), v.text) else '  <-- CHECK')); continue
        m = ms[0]; old = m.group(0); new = a['new'].replace(' ', ' ')
        i = 0  # keep the unchanged beginning and end, so markup inside them survives
        while i < min(len(old), len(new)) and (old[i] == new[i] or (old[i] in '"\u201c\u201d' and new[i] in '"\u201c\u201d' and k not in ('G25a',)) or (old[i] in "'\u2019" and new[i] in "'\u2019")): i += 1
        j = 0
        while j < min(len(old), len(new)) - i and old[-1 - j] == new[-1 - j]: j += 1
        o, n = old[i:len(old) - j], new[i:len(new) - j]
        if not o and not n: log.append(f'{k}: done by S1'); continue
        s = m.start() + i
        if not o:  # pure insertion: attach to the character before
            s -= 1; o = v.text[s]; n = o + n
        v.edit(s, s + len(o), n); log.append(f'{k}: ok')
    src = v.out()
    return re.sub(r'(?<!<em>)Homo(\s+)sapiens', r'<em>Homo\1sapiens</em>', src)

def eq(src, held, log):
    def one(rx, new, k, count=1):
        nonlocal src
        v = Vis(src); ms = list(re.finditer(rx, v.text))
        log.append(f'{k}: ok' if len(ms) == count else f'{k}: {len(ms)} matches, expected {count} (0 if already done)')
        if len(ms) == count:
            for m in ms: v.edit(m.start(), m.end(), new)
            src = v.out()
    if 'EQ1' not in held:  # Chapter 7 opening; the three edits stay clear of the subscript markup
        W = r'[ \u00a0]+'
        one(r'(?<=[\u03a9\u2126]\u03b5)' + W + 'that' + W + 'we' + W + 'introduced' + W + 'in' + W + 'Section' + W + r'6\.5,(?=' + W + 'as' + W + 'we' + W + 'shall)', ', the corresponding fraction for the curvature term of Section 6.2,', 'EQ1a')
        one(r'(?<=[\u03a9\u2126]\u039b, [\u03a9\u2126]D, [\u03a9\u2126]M),' + W + 'and' + W + r'(?=[\u03a9\u2126]\u03b5)', ', which we introduced in Section 6.5, and ', 'EQ1b')
        one(r'(?<=parameters [\u03a9\u2126]\u039b, [\u03a9\u2126]D,)' + W + r'(?=[\u03a9\u2126]M, which)', ' and ', 'EQ1c')
    if 'EQ3' not in held:  # the Epilog has no number
        one(r'(?<=\u2029)9(?=[\u2029 ]+Epilog\u2029)', '\u2013', 'EQ3a')
        one(r'(?<=Figure[ \u00a0])9(?=\.1)', 'E', 'EQ3b', 3)
    return src

def style(src, log):
    n = {}
    def run(name, rx, new):
        nonlocal src
        v = Vis(src); c = 0
        for m in re.finditer(rx, v.text):
            r = new(m, v) if callable(new) else m.expand(new)
            if r is not None and r != m.group(0): v.edit(m.start(), m.end(), r); c += 1
        n[name] = n.get(name, 0) + c; src = v.out()
    # S10 primes first, so that S1 does not take them for apostrophes
    run('S10', r"(?<=[A-Za-z])[\u02b9'\u2032](?=AC\b|AE\b)", '\u2032')
    run('S10', r"(?<=\bct)'", '\u2032')
    run('S10', r"(?<=dot B)'|(?<== AB)'", '\u2032')
    # S1 quotation marks and apostrophes
    run('S1', '"', lambda m, v: '\u201c' if m.start() == 0 or v.text[m.start() - 1] in QO else '\u201d')
    run('S1', "'", lambda m, v: '\u2018' if (m.start() == 0 or v.text[m.start() - 1] in QO) and not v.text[m.end():m.end() + 2].isdigit() else '\u2019')
    # S2 dashes between phrases
    run('S2', r'(?<=[ \u00a0\u00ad])[\u2212\u2014](?=[ \u00a0,])', '\u2013')
    # S4 ranges, before S3
    run('S4', r'(?<=\d\d\d)[ \u00a0]?[-\u2013][ \u00a0]?(?=\d{4}\b)', ' \u2013 ')
    run('S4', r'(?<=\))[ \u00a0]-[ \u00a0](?=\()', ' \u2013 ')
    run('S4', r'(?<=\d\.\d\.\d)[ \u00a0]?-(?=\d\.\d)', '\u2013')
    # S3 minus signs: before a number or a single-letter quantity, and in exponents
    run('S3', r'(?<=[ \u00a0(=~\u2029])-(?=\d|c\b|c\d|ct|GM|g\b|\||\u03b5|3w)', '\u2212')
    src2, c = re.subn(r'(<sup>(?:<[^>]+>)*)-(?=\d|\w)', '\\1\u2212', src); src = src2; n['S3'] += c
    # S5, S7, S9 spellings
    run('S5', r'\blight[ \u00a0]?(year|minute)(s?)\b', r'light-\1\2')
    run('S7', r'\b([RrBb](?:ed|lue))-shift', r'\1shift')
    run('S7', r'\b([Ii])ntra-cluster', r'\1ntracluster')
    run('S7', r'\b([Nn])on-relativistic', r'\1onrelativistic')
    run('S9', r'\bdisc\b', 'disk')
    run('S9', r'(?<=\d)([ \u00a0])BC(?=\))', r'\1BCE')
    run('S9', r'\byrs\b', 'yr')
    # S6
    run('S6', r'(?<=[ \u00a0])<<(?=[ \u00a0])', '\u226a'); run('S6', r'(?<=[ \u00a0])>>(?=[ \u00a0])', '\u226b')
    # S8 a no-break space before a unit (digits may be an exponent)
    run('S8', r'(?<=\d)(K|W|AU|mph)\b', lambda m, v: NB + m.group(1))
    # S11 upright capital Lambda, Omega, Delta
    v = Vis(src); c = 0
    for i, ch in enumerate(v.text):
        if ch in '\u039b\u03a9\u2126\u0394' and v.em[i]:
            t = v.tok[v.map[i]]; t[2] = f'<span class="up">{t[2]}</span>'; c += 1
    n['S11'] = c; src = v.out()
    log.append('  '.join(f'{k}={n[k]}' for k in sorted(n, key=lambda s: int(s[1:]))))
    return src

def upright_done(src):  # do not wrap twice
    return re.sub(r'<span class="up"><span class="up">(.)</span></span>', r'<span class="up">\1</span>', src)

def whole(src, held=(), log=None):
    log = [] if log is None else log
    m = re.search(r'<article id="book"[^>]*>.*?</article>', src, re.S)
    a, b = m.span() if m else (0, len(src))
    part = upright_done(style(fixes(eq(src[a:b], set(held), log), set(held), log), log))
    return src[:a] + part + src[b:]

if __name__ == '__main__':
    held = sys.argv[sys.argv.index('--held') + 1].split(',') if '--held' in sys.argv else []
    log = []
    s = whole(open(sys.argv[1], encoding='utf-8').read(), held, log)
    open(sys.argv[2], 'w', encoding='utf-8').write(s); print('\n'.join(log))
