"""syntax.py -- PH3, SYNTAX (C22-6729 p.7 Fig. 1): FORTRAN IV cards to
statements in prefix form.  RECONSTRUCTION: IBM's phase is lost, and its
output language (SMAC II statements, by the figure) is not documented; the
text written here is CHOSEN (sx.py).

The language is C22-6751 Part I, read in the page images; page numbers in
the code are its printed pages.  Each output line is

    (STMT card label (OP ...))          label 0 when there is none

Expressions: (I 5) (R 5.0E3) (L 1) (H "TEXT") constants, a bare NAME,
(REF NAME arg ...) for NAME(...) -- a subscripted variable or a function
reference, which PH2-1 decides --, (+ a b) (- a b) (* a b) (/ a b) (** a b)
(NEG a), (GT a b) and the other five relations, (NOT a) (AND a b) (OR a b).
"""
import re

from .common import CompileError
from .sx import dump

# ---- cards to statements (p.5) -------------------------------------------


def statements(cards, first=1):
    """[(card number, label, text)] of one source program; text is columns
    7-72 of the initial card and its continuations, each filled to 66."""
    out = []
    for k, card in enumerate(cards, first):
        card = card.rstrip('\n')
        if card[:1] == 'C' or not card[:72].strip():
            continue
        card = card[:72].ljust(72)
        if card[5] not in ' 0':
            if not out:
                raise CompileError('a continuation card with no statement', k)
            if card[:5].strip():
                raise CompileError('columns 1-5 of a continuation card are used (p.5)', k)
            out[-1][2] += card[6:]
            out[-1][3] += 1
            if out[-1][3] > 9:
                raise CompileError('more than nine continuation cards (p.5)', k)
            continue
        lab = card[:5].replace(' ', '')
        if lab and not lab.isdigit():
            raise CompileError('statement number %r' % lab, k)
        out.append([k, int(lab or 0), card[6:], 0])
    return [(k, lab, text) for k, lab, text, _ in out]


def squeeze(text, card=None):
    """Blanks out (p.5) and each nH field replaced by "i", its place in the
    returned list.  An nH field starts at a number that does not continue a
    name or a number."""
    out, fields, i, n = [], [], 0, len(text)
    while i < n:
        c = text[i]
        if c == ' ':
            i += 1
            continue
        if c.isdigit() and not (out and (out[-1].isalnum() or out[-1] == '.')):
            j = i
            digits = ''
            while j < n and (text[j].isdigit() or text[j] == ' '):
                digits += text[j].strip()
                j += 1
            if j < n and text[j] == 'H':
                w = int(digits)
                f = text[j + 1:j + 1 + w]
                if w == 0 or len(f) < w:
                    raise CompileError('an alphameric field runs past the statement', card)
                out.append('"%d"' % len(fields))
                fields.append(f)
                i = j + 1 + w
                continue
            out.extend(digits)
            i = j
            continue
        out.append(c)
        i += 1
    return ''.join(out), fields


def close_paren(s, i):
    d = 0
    for j in range(i, len(s)):
        d += {'(': 1, ')': -1}.get(s[j], 0)
        if d == 0:
            return j
    raise CompileError('parentheses do not balance')


def split_top(s, ch=','):
    out, d, last = [], 0, 0
    for i, c in enumerate(s):
        if c == '(':
            d += 1
        elif c == ')':
            d -= 1
        elif c == ch and d == 0:
            out.append(s[last:i])
            last = i + 1
    return out + [s[last:]]


# ---- expressions (pp.6-7) -------------------------------------------------
_REL = ('GT', 'GE', 'LT', 'LE', 'EQ', 'NE')
_TOK = re.compile(
    r'(?P<dot>\.(?:GT|GE|LT|LE|EQ|NE|NOT|AND|OR|TRUE|FALSE)\.)'
    # a point that opens an operator is not the number's: 16.GT.L (p.8)
    r'|(?P<real>(?:\d+\.(?!(?:GT|GE|LT|LE|EQ|NE|NOT|AND|OR)\.)\d*|\.\d+)(?:E[+-]?\d+)?)'
    r'|(?P<int>\d+)|(?P<name>[A-Z][A-Z0-9]*)|(?P<h>"\d+")|(?P<op>\*\*|[-+*/(),=])')


def tokens(s):
    out, at = [], 0
    while at < len(s):
        m = _TOK.match(s, at)
        if not m:
            raise CompileError('cannot read %r' % s[at:at + 20])
        out.append((m.lastgroup, m.group()))
        at = m.end()
    out.append(('end', ''))
    return out


def name_ok(n):
    if len(n) > 6:
        raise CompileError('the name %s has more than six characters (p.5)' % n)
    return n


class Expr:
    def __init__(self, s, fields=()):
        self.t, self.i, self.fields = tokens(s), 0, fields

    def peek(self):
        return self.t[self.i][1]

    def next(self):
        self.i += 1
        return self.t[self.i - 1]

    def expect(self, x):
        k, v = self.next()
        if v != x:
            raise CompileError('%r where %r is needed' % (v or 'the end', x))

    def done(self):
        if self.t[self.i][0] != 'end':
            raise CompileError('%r after an expression' % self.peek())

    # p.7: arithmetic, then relations, .NOT., .AND., .OR.
    def expr(self):
        a = self.conj()
        while self.peek() == '.OR.':
            self.next()
            a = ['OR', a, self.conj()]
        return a

    def conj(self):
        a = self.neg()
        while self.peek() == '.AND.':
            self.next()
            a = ['AND', a, self.neg()]
        return a

    def neg(self):
        if self.peek() == '.NOT.':
            self.next()
            return ['NOT', self.neg()]
        a = self.arith()
        op = self.peek().strip('.')
        if op in _REL:
            self.next()
            a = [op, a, self.arith()]
        return a

    # p.6: ** first, then the unary minus, * and /, + and -; each from the left
    def arith(self):
        a = self.term(self.sign())
        while self.peek() in ('+', '-'):
            op = self.next()[1]
            if self.peek() in ('+', '-'):
                raise CompileError('two operators in sequence (p.6)')
            a = [op, a, self.term(None)]
        return a

    def sign(self):
        if self.peek() in ('+', '-'):
            return self.next()[1]
        return None

    def term(self, sign):
        a = self.power()
        if sign == '-':
            a = ['NEG', a]
        while self.peek() in ('*', '/'):
            op = self.next()[1]
            a = [op, a, self.power()]
        return a

    def power(self):
        a = self.primary()
        while self.peek() == '**':      # p.6 NOTE: A**B**C is ((A**B)**C)
            self.next()
            a = ['**', a, self.primary()]
        return a

    def primary(self):
        k, v = self.next()
        if k == 'int':
            if len(v) > 11 and len(v.lstrip('0')) > 11:
                raise CompileError('a fixed point constant has more than 11 digits (p.5)')
            return ['I', str(int(v))]
        if k == 'real':
            return ['R', v]
        if k == 'h':
            return ['H', self.fields[int(v[1:-1])]]
        if v in ('.TRUE.', '.FALSE.'):
            return ['L', '1' if v == '.TRUE.' else '0']
        if k == 'name':
            name_ok(v)
            if self.peek() == '(':
                self.next()
                args = [self.expr()]
                while self.peek() == ',':
                    self.next()
                    args.append(self.expr())
                self.expect(')')
                return ['REF', v] + args
            return v
        if v == '(':
            a = self.expr()
            self.expect(')')
            return a
        raise CompileError('%r where a quantity is needed' % (v or 'the end'))


def expression(s, fields=()):
    p = Expr(s, fields)
    a = p.expr()
    p.done()
    return a


# ---- lists (p.10) ----------------------------------------------------------
def io_list(s, fields=()):
    """A list: items are NAME, (REF NAME sub ...), (DO (item ...) i m1 m2 m3);
    parentheses with no indexing only group (p.10's K,(A(K)))."""
    return [item(x, fields) for x in split_top(s)] if s else []


def item(s, fields):
    if s[:1] == '(':
        if close_paren(s, 0) != len(s) - 1:
            raise CompileError('cannot read the list item %r' % s)
        parts = split_top(s[1:-1])
        for k, p in enumerate(parts):
            m = re.fullmatch(r'([A-Z][A-Z0-9]*)=([A-Z0-9]+)', p)
            if m:
                lim = [m.group(2)] + parts[k + 1:]
                if k == 0 or len(lim) not in (2, 3):
                    raise CompileError('cannot read the indexing of %r (p.10)' % s)
                return ['DO', [item(x, fields) for x in parts[:k]], m.group(1)] + limits(lim)
        return ['LIST'] + [item(x, fields) for x in parts]
    e = expression(s, fields)
    if isinstance(e, str) or e[0] == 'REF':
        return e
    raise CompileError('only variables may be listed (p.10): %r' % s)


def limits(xs):
    """m1, m2, m3 of a DO (p.8): unsigned constants or names; m3 is 1."""
    out = []
    for x in xs:
        if re.fullmatch(r'\d+', x):
            out.append(['I', str(int(x))])
        elif re.fullmatch(r'[A-Z][A-Z0-9]*', x):
            out.append(name_ok(x))
        else:
            raise CompileError('a DO parameter must be a constant or a variable (p.8): %r' % x)
    return out + [['I', '1']] * (3 - len(out))


def unit_of(s):
    if re.fullmatch(r'\d+', s):
        return ['I', str(int(s))]
    if re.fullmatch(r'[A-Z][A-Z0-9]*', s):
        return name_ok(s)
    raise CompileError('an input-output unit must be a constant or a variable (p.13)')


def fmt_of(s):
    if re.fullmatch(r'\d+', s):
        return ['FMT', str(int(s))]
    if re.fullmatch(r'[A-Z][A-Z0-9]*', s):
        return name_ok(s)
    raise CompileError('a format must be a statement number or an array name (p.13)')


# ---- statements --------------------------------------------------------------
def declared(s):
    """A NAME or NAME(d1,...) of DIMENSION or COMMON."""
    m = re.fullmatch(r'([A-Z][A-Z0-9]*)(?:\(([A-Z0-9,]+)\))?', s)
    if not m:
        raise CompileError('cannot read the declaration of %r' % s)
    dims = m.group(2).split(',') if m.group(2) else []
    if len(dims) > 3:
        raise CompileError('more than three dimensions (p.18)')
    return [name_ok(m.group(1))] + dims


def names(s):
    out = s.split(',')
    for n in out:
        if not re.fullmatch(r'[A-Z][A-Z0-9]*', n):
            raise CompileError('cannot read the name %r' % n)
        name_ok(n)
    return out


def is_assignment(sq):
    eq = split_top(sq, '=')
    if len(eq) != 2 or len(split_top(eq[1])) != 1:
        return False
    m = re.match(r'[A-Z][A-Z0-9]*', eq[0])
    if not m:
        return False
    rest = eq[0][m.end():]
    return not rest or (rest[0] == '(' and close_paren(rest, 0) == len(rest) - 1)


def parse_format_statement(text, card):
    """The text from the ( on, blanks and all: the object-time scanner reads
    it (p.12: the same form as an array read at object time)."""
    return text[text.index('('):].rstrip()


def parse(text, card=None):
    """(kind, [op ...]).  kind is the name tests/verify_fortran_decks.py's
    classifier gives the statement."""
    flat = text.replace(' ', '')
    if flat.startswith('FORMAT(') and flat.endswith(')'):
        return 'FORMAT', ['FORMAT', parse_format_statement(text, card)]
    sq, h = squeeze(text, card)
    if is_assignment(sq):
        lhs, rhs = split_top(sq, '=')
        return 'assignment', ['ASSIGN', expression(lhs, h), expression(rhs, h)]
    m = re.fullmatch(r'GOTO(\d+)', sq)
    if m:
        return 'GO TO', ['GOTO', str(int(m.group(1)))]
    m = re.fullmatch(r'GOTO\(([\d,]+)\),?([A-Z][A-Z0-9]*)', sq)     # p.8
    if m:
        return 'GO TO computed', ['CGOTO', name_ok(m.group(2)),
                                  [str(int(x)) for x in m.group(1).split(',')]]
    m = re.fullmatch(r'GOTO([A-Z][A-Z0-9]*)(?:,\(([\d,]+)\))?', sq)
    if m:
        return 'GO TO assigned', ['AGOTO', name_ok(m.group(1)),
                                  [str(int(x)) for x in (m.group(2) or '').split(',') if x]]
    m = re.fullmatch(r'ASSIGN(\d+)TO([A-Z][A-Z0-9]*)', sq)
    if m:
        return 'ASSIGN', ['ASG', str(int(m.group(1))), name_ok(m.group(2))]
    if sq.startswith(('GOTO', 'ASSIGN')):
        raise CompileError('cannot read the GO TO or ASSIGN statement (p.8)', card)
    if sq.startswith('IF('):
        j = close_paren(sq, 2)
        cond, tail = expression(sq[3:j], h), sq[j + 1:]
        m = re.fullmatch(r'(\d+),(\d+),(\d+)', tail)                 # App. B p.34
        if m:
            return 'IF arithmetic', ['AIF', cond] + [str(int(x)) for x in m.groups()]
        kind, op = parse_squeezed(tail, h)
        if kind in ('DO', 'IF logical', 'IF arithmetic', 'FORMAT') or kind in DECLARATIVE:
            raise CompileError('a logical IF may not hold this statement (p.8)', card)
        return 'IF logical', ['LIF', cond, op]
    return parse_squeezed(sq, h)


DECLARATIVE = ('COMMON', 'DIMENSION', 'EQUIVALENCE', 'EXTERNAL', 'FREQUENCY', 'INTEGER',
               'REAL', 'LOGICAL', 'DATA', 'SUBROUTINE', 'FUNCTION', 'END', 'BLOCK DATA')


def parse_squeezed(sq, h):
    if is_assignment(sq) or sq.startswith(('GOTO', 'ASSIGN', 'IF(')):
        return parse(respell(sq, h))
    m = re.fullmatch(r'DO(\d+)([A-Z][A-Z0-9]*)=(.*)', sq)
    if m:
        lim = m.group(3).split(',')
        if len(lim) not in (2, 3):
            raise CompileError('cannot read the DO statement (p.8)')
        return 'DO', ['DO', str(int(m.group(1))), name_ok(m.group(2))] + limits(lim)
    if sq in ('CONTINUE', 'PAUSE', 'STOP', 'END', 'RETURN'):
        return sq, [sq]
    m = re.fullmatch(r'(PRINT|PUNCH|READ)(\d+|[A-Z][A-Z0-9]*)(?:,(.*))?', sq)
    if m:
        kind = 'READ system' if m.group(1) == 'READ' else m.group(1)
        return kind, [m.group(1), ['SYS'], fmt_of(m.group(2)), io_list(m.group(3) or '', h)]
    m = re.match(r'(READ|WRITE)\(', sq)
    if m:
        j = close_paren(sq, m.end() - 1)
        inner, lst = sq[m.end():j].split(','), sq[j + 1:]
        if len(inner) == 1:
            return m.group(1) + ' binary', [m.group(1), unit_of(inner[0]), ['BIN'], io_list(lst, h)]
        if len(inner) == 2:
            return m.group(1) + ' decimal', [m.group(1), unit_of(inner[0]), fmt_of(inner[1]),
                                             io_list(lst, h)]
    m = re.fullmatch(r'(REWIND|BACKSPACE|ENDFILE)([A-Z0-9]+)', sq)
    if m:
        return {'ENDFILE': 'END FILE'}.get(m.group(1), m.group(1)), [m.group(1), unit_of(m.group(2))]
    m = re.fullmatch(r'(REAL|INTEGER|LOGICAL)?(SUBROUTINE|FUNCTION)([A-Z][A-Z0-9]*)(?:\((.*)\))?', sq)
    if m and not (m.group(1) and m.group(2) == 'SUBROUTINE'):
        args = names(m.group(4)) if m.group(4) else []
        if m.group(2) == 'FUNCTION':
            if not args:
                raise CompileError('a FUNCTION has at least one argument (p.16)')
            return 'FUNCTION', ['FUNCTION', (m.group(1) or '-')[0], name_ok(m.group(3)), args]
        return 'SUBROUTINE', ['SUBROUTINE', name_ok(m.group(3)), args]
    if sq == 'BLOCKDATA':
        return 'BLOCK DATA', ['BLOCKDATA']
    m = re.fullmatch(r'CALL([A-Z][A-Z0-9]*)(?:\((.*)\))?', sq)
    if m:
        args = [expression(x, h) for x in split_top(m.group(2))] if m.group(2) else []
        return 'CALL', ['CALL', name_ok(m.group(1)), args]
    if sq.startswith('COMMON'):
        return 'COMMON', ['COMMON'] + common(sq[6:])
    if sq.startswith('DIMENSION'):
        out = [declared(x) for x in split_top(sq[9:])]
        if any(len(x) == 1 for x in out):
            raise CompileError('a DIMENSION entry has no subscripts (p.18)')
        return 'DIMENSION', ['DIMENSION'] + out
    if sq.startswith('EQUIVALENCE'):
        return 'EQUIVALENCE', ['EQUIVALENCE'] + [equiv(x) for x in split_top(sq[11:])]
    if sq.startswith('EXTERNAL'):
        return 'EXTERNAL', ['EXTERNAL'] + names(sq[8:])
    if sq.startswith('FREQUENCY'):                                   # p.20
        for x in split_top(sq[9:]):
            if not re.fullmatch(r'\d+\([\d,]+\)', x):
                raise CompileError('cannot read the FREQUENCY entry %r (p.20)' % x)
        return 'FREQUENCY', ['FREQUENCY']
    for kw in ('INTEGER', 'REAL', 'LOGICAL'):
        if sq.startswith(kw):
            return kw, ['TYPE', kw[0]] + names(sq[len(kw):])
    if sq.startswith('DATA'):
        return 'DATA', ['DATA'] + data(sq[4:], h)
    raise CompileError('not a statement of C22-6751: %r' % sq[:40])


def respell(sq, h):
    return re.sub(r'"(\d+)"', lambda m: '%dH%s' % (len(h[int(m.group(1))]), h[int(m.group(1))]), sq)


def common(s):
    """p.19: blocks between slashes, // or none for blank common."""
    out, name = [], ''
    if not s.startswith('/'):
        s = '//' + s
    parts = re.split(r'/([A-Z0-9]*)/', s)
    if parts[0]:
        raise CompileError('cannot read the COMMON statement (p.19)')
    for k in range(1, len(parts), 2):
        body = parts[k + 1].strip(',')      # p.19 prints both C/X/ and none
        out.append([parts[k] or '//'] + [declared(x) for x in split_top(body)])
    return out


def equiv(s):
    if not (s[:1] == '(' and s[-1:] == ')'):
        raise CompileError('cannot read the EQUIVALENCE statement (p.18)')
    out = []
    for x in split_top(s[1:-1]):
        m = re.fullmatch(r'([A-Z][A-Z0-9]*)(?:\((\d+(?:,\d+)*)\))?', x)
        if not m:
            raise CompileError('cannot read the EQUIVALENCE entry %r (p.18)' % x)
        out.append([name_ok(m.group(1))] + (m.group(2).split(',') if m.group(2) else []))
    if len(out) < 2:
        raise CompileError('an EQUIVALENCE set has one entry (p.19)')
    return out


def data(s, h):
    """p.20: List (d1,d2/k/d3,...), List (...).  A name's parentheses are a
    subscript only when other parentheses follow them."""
    out, at = [], 0
    while at < len(s):
        lst, vals = [], None
        while vals is None:
            if s[at:at + 1] == '(':
                j = close_paren(s, at)
                lst.append(item(s[at:j + 1], h))
                at = j + 1
            else:
                m = re.compile(r'[A-Z][A-Z0-9]*').match(s, at)
                if not m:
                    raise CompileError('cannot read the DATA statement at %r (p.20)' % s[at:at + 20])
                at = m.end()
                if s[at:at + 1] == '(':
                    j = close_paren(s, at)
                    if s[j + 1:j + 2] == '(':
                        lst.append(expression(s[m.start():j + 1], h))
                        at = j + 1
                    else:
                        lst.append(name_ok(m.group()))
                else:
                    lst.append(name_ok(m.group()))
            if s[at:at + 1] == ',':
                at += 1
            elif s[at:at + 1] == '(':
                j = close_paren(s, at)
                vals = values(s[at + 1:j], h)
                at = j + 1
            else:
                raise CompileError('a DATA list has no data (p.20)')
        out.append([lst, vals])
        if at < len(s):
            if s[at] != ',':
                raise CompileError('cannot read the DATA statement at %r (p.20)' % s[at:at + 20])
            at += 1
    return out


def values(s, h):
    out = []
    s = re.sub(r'(?<!,)/(\d+)/', r',/\1/', s) if not s.startswith('/') else s
    for x in split_top(s.lstrip(',')):
        rep = 1
        m = re.match(r'/(\d+)/', x)
        if m:
            rep, x = int(m.group(1)), x[m.end():]
        e = expression(x, h)
        neg = e[0] == 'NEG'
        c = e[1] if neg else e
        if isinstance(c, str) or c[0] not in 'IRLH' or (neg and c[0] not in 'IR'):
            raise CompileError('a DATA literal must be a constant (p.20): %r' % x)
        out.append([str(rep), c[0], ('-' if neg else '') + c[1]])
    return out


def run(cards, first=1):
    """PH3 over one source program.  Returns the text lines."""
    out = []
    for k, lab, text in statements(cards, first):
        try:
            _, op = parse(text, k)
        except CompileError as e:
            raise CompileError(e.text, e.card or k) from None
        out.append(dump(['STMT', str(k), str(lab), op]))
    return out
