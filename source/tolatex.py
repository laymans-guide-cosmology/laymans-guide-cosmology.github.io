"""Convert the book's plain-text equations (HTML with em/sup/sub) to LaTeX, keeping every symbol."""
import re, html, json, sys

GREEK = {'α':r'\alpha','β':r'\beta','γ':r'\gamma','δ':r'\delta','ε':r'\varepsilon','θ':r'\theta','λ':r'\lambda',
 'μ':r'\mu','ν':r'\nu','π':r'\pi','ρ':r'\rho','σ':r'\sigma','τ':r'\tau','φ':r'\phi','χ':r'\chi','ω':r'\omega',
 'Δ':r'\Delta','∆':r'\Delta','Λ':r'\Lambda','Ω':r'\Omega','Ω':r'\Omega','Φ':r'\Phi','Θ':r'\Theta','Μ':'M'}
SYM = {'≈':r'\approx ','≡':r'\equiv ','≤':r'\le ','≥':r'\ge ','±':r'\pm ','×':r'\times ','→':r'\to ','∞':r'\infty ',
 '≠':r'\neq ','–':'-','−':'-','—':'-','′':"'",'\u02b9':"'",'\u0374':"'",'\u2032':"'",'\u00b4':"'",'\u2019':"'",'\u2126':r'\Omega ','°':r'^{\circ}','·':r'\cdot ','∝':r'\propto ','|':r'\lvert ',
 '[':'[',']':']','{':r'\{','}':r'\}','%':r'\%','#':r'\#','&':r'\&','_':r'\_','~':r'\sim '}
FUNCS = {'exp','cos','sin','tan','tanh','sinh','cosh','ln','log'}
UNITS = {'sec','yr','yrs','lyr','Glyr','Mlyr','Gyr','rad','m','AU','arcsec','km','min','minutes','s'}

def tokens(h):
    # yields (kind, value): 'open'/'close' tags, 'text'
    for m in re.finditer(r'<(/?)(em|sup|sub|i|b)\b[^>]*>|([^<]+)|<[^>]*>', h):
        if m.group(3) is not None:
            yield ('text', html.unescape(m.group(3)))
        elif m.group(2):
            yield ('close' if m.group(1) else 'open', m.group(2), m.group(0))

def conv_text(t, italic, insub=False):
    t = t.replace('\xad', '').replace('\n', ' ')
    out = []
    i = 0
    while i < len(t):
        c = t[i]
        if t.startswith('<<', i): out.append(r'\ll '); i += 2; continue
        if t.startswith('>>', i): out.append(r'\gg '); i += 2; continue
        m = re.match(r'[A-Za-z]+', t[i:])
        if m:
            w = m.group(0)
            if w == 'm' and not italic and re.fullmatch(r'[\s.,;]*', t[i+1:]):
                out.append(r'\text{ m}')
            elif italic:
                out.append(w)
            elif w in FUNCS:
                out.append('\\' + w + ' ')
            elif len(w) == 1 and w.islower() and not insub:
                out.append(w)
            elif len(w) == 1:
                out.append(r'\mathrm{%s}' % w)
            elif w.isupper() and len(w) <= 3 and w not in ('AU',):
                out.append(r'\mathrm{%s}' % w)
            else:
                # words and units: keep a space before if source had one
                pre = ' ' if i > 0 and t[i-1] == ' ' else ''
                post = ' ' if i + len(w) < len(t) and t[i+len(w)] == ' ' else ''
                out.append(r'\text{%s%s%s}' % (pre, w, post))
            i += len(w); continue
        if c == '√':
            out.append(r'\surd '); i += 1; continue
        if c == '\u2001':
            out.append(r'\qquad '); i += 1; continue
        if c in GREEK: out.append(GREEK[c] + ' ')
        elif c in SYM: out.append(SYM[c])
        elif c == ' ': pass
        elif c == '\xa0': pass
        else: out.append(c)
        i += 1
    return ''.join(out)

def to_latex(h):
    h = re.sub(r'<b class="gap"></b>', '\u2001', h)
    out = []
    stack = []  # 'em','sup','sub'
    for tk in tokens(h):
        if tk[0] == 'text':
            out.append(conv_text(tk[1], 'em' in stack or 'i' in stack, 'sub' in stack or 'sup' in stack))
        elif tk[0] == 'open':
            stack.append(tk[1])
            if tk[1] == 'sup': out.append('^{')
            elif tk[1] == 'sub': out.append('_{')
        else:
            if tk[1] in stack:
                # pop to matching
                while stack:
                    x = stack.pop()
                    if x in ('sup', 'sub'): out.append('}')
                    if x == tk[1]: break
    while stack:
        if stack.pop() in ('sup', 'sub'): out.append('}')
    s = ''.join(out)
    s = re.sub(r'\^\{\}|_\{\}', '', s)
    for _ in range(3):
        s = re.sub(r'_\{([^{}]*)\}\s*_\{([^{}]*)\}', r'_{\1\2}', s)
        s = re.sub(r'\^\{([^{}]*)\}\s*\^\{([^{}]*)\}', r'^{\1\2}', s)
    s = re.sub(r"(\\[A-Za-z]+|[A-Za-z])\s*('+)", r"{\1\2}", s)
    s = re.sub(r'\\qquad\s*\}', r'}\\qquad ', s)
    s = re.sub(r'\\text\{([^{}]*?)\s*\}\s*\\text\{\s*([^{}]*)\}', r'\\text{\1 \2}', s)
    s = re.sub(r'\\surd\s*(\\[A-Za-z]+\s*(?:_\{[^{}]*\})?)', r'\\sqrt{\1}', s)
    s = re.sub(r'(\\lvert )(.*?)(\\lvert )', r'\\lvert \2\\rvert ', s)
    s = re.sub(r'\s+', ' ', s).strip()
    s = re.sub(r'(\\qquad\s*)+$', '', s)
    s = re.sub(r'^(\\qquad\s*)+', '', s)
    return s

if __name__ == '__main__':
    print(to_latex(sys.argv[1]))

# ---------- stacked fractions for top-level slashes ----------
DELIMS = {'+','-','=',',',';','<','>',r'\pm',r'\times',r'\approx',r'\equiv',r'\le',r'\ge',r'\ll',r'\gg',r'\to',r'\neq',r'\propto',r'\qquad'}
OPEN = {'(':')','[':']',r'\lvert':r'\rvert'}

def atoms(s):
    """split latex into atoms; scripts attach to previous atom"""
    out = []; i = 0
    def group(i):
        d = 0; j = i
        while j < len(s):
            if s[j] == '{' and (j == 0 or s[j-1] != '\\'): d += 1
            elif s[j] == '}' and s[j-1] != '\\':
                d -= 1
                if d == 0: return j + 1
            j += 1
        return j
    while i < len(s):
        c = s[i]
        if c == ' ': i += 1; continue
        if c in '^_':
            j = group(i + 1) if i + 1 < len(s) and s[i+1] == '{' else i + 2
            if out: out[-1] += s[i:j]
            else: out.append(s[i:j])
            i = j; continue
        if c == '\\':
            m = re.match(r'\\([A-Za-z]+|.)', s[i:])
            j = i + len(m.group(0))
            if m.group(1) in ('text', 'mathrm', 'sqrt') and j < len(s) and s[j] == '{':
                j = group(j)
            out.append(s[i:j]); i = j; continue
        if c == '{':
            j = group(i); out.append(s[i:j]); i = j; continue
        m = re.match(r'\d+(?:\.\d+)?', s[i:])
        if m:
            out.append(m.group(0)); i += len(m.group(0)); continue
        out.append(c); i += 1
    return out

def base(a):
    m = re.match(r'(\\[A-Za-z]+|.)', a)
    return m.group(1)

def strip_parens(seq):
    if len(seq) >= 2 and ((base(seq[0]) == '(' and seq[-1] == ')') or (base(seq[0]) == '[' and seq[-1] == ']')):
        d = 0
        for k, a in enumerate(seq):
            b = base(a)
            if b in '([': d += 1
            elif b in ')]' or a[:1] in ')]': d -= 1
            if d == 0 and k < len(seq) - 1: return seq
        return seq[1:-1]
    return seq

def fracify(s):
    A = atoms(s)
    # mark depth
    out = []; depth = 0; term_start = 0
    k = 0
    res = []  # list of atoms, with frac atoms built
    d = 0
    for a in A:
        b = base(a)
        if b in ('(', '[', r'\lvert'): d += 1
        if b in (')', ']', r'\rvert') : d -= 1
        if a == '/' and d == 0:
            # numerator: back to last delimiter at depth 0
            j = len(res); dd = 0
            while j > 0:
                bb = base(res[j-1])
                if bb in (')', ']', r'\rvert'): dd += 1
                elif bb in ('(', '[', r'\lvert'):
                    if dd == 0: break
                    dd -= 1
                elif dd == 0 and (res[j-1] in DELIMS or bb in DELIMS): break
                j -= 1
            num = res[j:]; del res[j:]
            res.append(('FRAC', num)); continue
        res.append(a)
    # now resolve FRAC markers: denominator = following atoms to next depth-0 delimiter
    final = []; i = 0
    def render(seq):
        return ' '.join(x if isinstance(x, str) else x for x in seq)
    while i < len(res):
        x = res[i]
        if isinstance(x, tuple):
            num = x[1]
            j = i + 1; dd = 0; den = []
            while j < len(res):
                y = res[j]
                if isinstance(y, tuple): break
                by = base(y)
                if by in ('(', '[', r'\lvert'): dd += 1
                elif by in (')', ']', r'\rvert') or y.startswith(')'):
                    if dd == 0: break
                    dd -= 1
                elif dd == 0 and (y in DELIMS or by in DELIMS): break
                elif dd == 0 and den and y.startswith('\\text'): break
                den.append(y); j += 1
            if not num or not den:
                final.extend(num); final.append('/'); i += 1; continue
            # numerator may itself be a previous frac (chain a/b/c)
            fr = r'\frac{%s}{%s}' % (render(strip_parens(num)), render(strip_parens(den)))
            # chained slash: next item is a FRAC whose numerator is empty -> use this frac as numerator
            if j < len(res) and isinstance(res[j], tuple) and not res[j][1]:
                res[j] = ('FRAC', [fr]); i = j; continue
            final.append(fr); i = j; continue
        final.append(x); i += 1
    return ' '.join(final)

def typeset(h):
    lat = to_latex(h)
    m = re.search(r'\s*([.,;])\s*$', lat)
    tail = ''
    if m:
        tail = m.group(1); lat = lat[:m.start()]
    segs = re.split(r'\s*\\qquad\s*', lat)
    out = []
    for n, sg in enumerate(segs):
        cond = n > 0 and (r'\text{' in sg or re.match(r'w\b|w\s*=', sg) or r'\ll' in sg or r'\gg' in sg or not re.search(r'=|\\equiv|\\approx', sg))
        out.append(sg if cond else fracify(sg))
    return r' \qquad '.join(out) + tail
