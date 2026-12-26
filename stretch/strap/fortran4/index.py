"""index.py -- PH2-3, INDEXING (C22-6729 p.7 Fig. 1): every operand gets a
machine address, and a subscript the index instructions that go before it.
RECONSTRUCTION, all CHOSEN: IBM's indexing phase is lost, and this one keeps
no value in an index register from one macro to the next (correct first).

A FORTRAN integer has its binary point at bits 49/50 (p.24), so the value
field of its right half-word is the integer in full words, modulo 2**18
("Where a fixed point constant is used for the value of a subscript, it is
treated modulo 2**18", p.5); App. C (p.34) loads it so, LV,$0,$L+0.32.  The
field holds the MAGNITUDE, so a variable that may be negative (I in I+3) goes
through the accumulator first.

Operands become (m BASE off reg): word off of BASE, modified by index reg (0
none); BASE * is no label, the index register holds the address.  (k I 5),
(k R 5.0), (h "TEXT") constants.  New macros:

  LXI r o     index r = the integer at o        LXL r   = the integer in $L
  LXC r c     index r = the address in cell c   AXC r c  the same, added
  AXA r BASE off   index r + the address        SXC r c  store it in cell c
  SAR r label half   store index r in a call's argument word
  CAL kind name ((a1 a2) ...)   a1, a2: (0), (1), (m ..), (k ..), (h ..), (tv
        NAME), (fm n); a1 or a2 that SAR fills is (at label)
"""
from .sx import dump, load


def strides(dims):
    """Words between neighbours in each subscript; None where a variable
    dimension makes it unknown."""
    out, s = [], 1
    for d in dims:
        out.append(s)
        s = s * int(d) if s is not None and d.isdigit() else None
    return out


def linear(s):
    """(c, variable or None, c'): the subscript c*v+c'."""
    if s[0] == 'c':
        return 0, None, int(s[2])
    if s[0] == 'v':
        return 1, s[2], 0
    _, _, op, a, b = s
    if op == '*':
        return int(a[2]), b[2], 0
    c, v, _ = linear(a)
    return c, v, int(b[2]) if op == '+' else -int(b[2])


def split(dims, subs):
    """The offset as (constant, [(coefficient, variable, may be negative)]),
    or None with a variable dimension in the way."""
    const, terms = 0, []
    for s, k in zip(subs, strides(dims)):
        c, v, d = linear(s)
        if k is None:
            return None
        const += (d - 1) * k
        if v is not None and c:
            terms.append((c * k, v, d > 0))
    return const, terms


def clobbers(syms, name, subs, active):
    """Does the indexing of NAME(subs) need the accumulator?"""
    from .expand import canonical
    if not all(canonical(s) for s in subs):
        return True
    x = split(syms[name][4], subs)
    if x is None:
        return True
    _, terms = x
    if len(terms) > 1:
        return True
    return any(k != 1 or neg and v not in active for k, v, neg in terms)


class Index:
    def __init__(self, lines):
        self.out, self.syms, self.args = [], {}, 0
        self.lines = [load(x) for x in lines]

    def m(self, *x):
        self.out.append(list(x))

    def scalar(self, name, r):
        """The operand of a scalar; r is free to use."""
        if name[0] == '#':              # a temporary
            return ['m', '%T', name[1:], '0']
        if '.' in name:                 # a statement function's dummy
            self.m('LXC', r, name)
            return ['m', '*', '0', r]
        _, cls, base, off, _ = self.syms[name]
        if cls == 'DSCALAR':
            self.m('LXC', r, name)
            return ['m', '*', '0', r]
        return ['m', base, off, '0']

    def operand(self, o, r='1'):
        k = o[0]
        if k == 'c':
            return ['k', o[1], o[2]]
        if k == 'h':
            return o
        if k == 't':
            return ['m', '%T', o[1], '0']
        if k == 'v':
            return self.scalar(o[1], r)
        if k == 'e':
            const, terms = split(self.syms[o[1]][4], o[2:])
            if terms:
                self.m('LXI', r, self.scalar(terms[0][1], r))
            return self.at(o[1], const, r, bool(terms))
        if k == 'w':
            self.m('LXI', r, ['m', '%T', o[2], '0'])
            return self.at(o[1], -1, r, True)
        if k == 'x':
            self.m('LXC', r, ['T', o[2]])
            return self.at(o[1], 0, r, True)
        raise ValueError(o)

    def at(self, name, const, r, indexed):
        _, cls, base, off, _ = self.syms[name]
        if cls == 'DARRAY':
            self.m('AXC' if indexed else 'LXC', r, name)
            return ['m', '*', str(const), r]
        return ['m', base, str(int(off) + const), r if indexed else '0']

    def offset(self, name, n, subs):
        """INX: the offset by fixed point arithmetic, from the last subscript
        to the first: ((s3-1)*d2 + s2-1)*d1 + s1-1."""
        dims = self.syms[name][4]
        lin = [linear(s) for s in subs]
        for k, (c, v, _) in enumerate(lin[:-1]):
            if v is not None and c not in (0, 1):
                self.product(c, v)
                self.m('STO', ['m', '%X', str(k + 1), '0'])
        const = 0
        c, v, d = lin[-1]
        started = False
        if v is not None and c:
            self.product(c, v)
            started = True
        const = d - 1
        for k in range(len(lin) - 2, -1, -1):
            c, v, d = lin[k]
            if dims[k].isdigit():
                if started and dims[k] != '1':
                    self.m('MUL', 'I', ['k', 'I', dims[k]])
                const = const * int(dims[k])
            else:
                if started and const:
                    self.m('ADD', 'I', ['k', 'I', str(const)])
                elif not started:
                    self.m('LOD', 'I', ['k', 'I', str(const)])
                self.m('MUL', 'I', self.scalar(dims[k], '1'))
                started, const = True, 0
            if v is not None and c:
                o = self.scalar(v, '1') if c == 1 else ['m', '%X', str(k + 1), '0']
                self.m('ADD' if started else 'LOD', 'I', o)
                started = True
            const += d - 1
        if not started:
            self.m('LOD', 'I', ['k', 'I', str(const)])
        elif const:
            self.m('ADD', 'I', ['k', 'I', str(const)])
        self.m('LXL', '1')
        self.m('SXC', '1', ['T', n])

    def product(self, c, v):
        self.m('LOD', 'I', self.scalar(v, '1'))
        if c != 1:
            self.m('MUL', 'I', ['k', 'I', str(c)])

    # ---- argument words (p.31) ----------------------------------------------------
    def address(self, a):
        """(static operand, its a2) or (None, a2) with the address in $1."""
        k = a[0]
        if k in ('0', '1', 'fm'):
            return a, a
        if k == 'p':
            if self.syms[a[1]][1] == 'DPROC':
                self.m('LXC', '1', a[1])
                return None, ['0']
            return ['tv', a[1]], ['tv', a[1]]
        if k == 'a':
            _, cls, base, off, _ = self.syms[a[1]]
            if cls == 'DARRAY':
                self.m('LXC', '1', a[1])
                return None, ['0']
            o = ['m', base, off, '0']
            return o, o
        o = self.operand(a)
        if o[0] != 'm' or o[3] == '0':
            if a[0] == 'e':
                return o, self.first(a[1])
            return o, o
        if o[1] != '*' or o[2] != '0':
            self.m('AXA', '1', o[1], o[2])
        return None, self.first(a[1]) if a[0] in 'exw' else ['0']

    def first(self, name):
        _, cls, base, off, _ = self.syms[name]
        return ['0'] if cls == 'DARRAY' else ['m', base, off, '0']

    def call(self, kind, name, args):
        words = []
        for a in args:
            pair = isinstance(a[0], list)
            a1, a2 = self.address(a[0] if pair else a)
            lab = None
            if a1 is None:
                self.args += 1
                lab = str(self.args)
                self.m('SAR', '1', lab, '0')
                a1 = ['at', lab]
            if pair:
                a2, _ = self.address(a[1])
                if a2 is None:
                    if lab is None:
                        self.args += 1
                        lab = str(self.args)
                    self.m('SAR', '1', lab, '32')
                    a2 = ['at', lab]
            words.append([a1, a2])
        if kind == 'S' and self.syms.get(name, ['', ''])[1] == 'DPROC':
            self.m('LXC', '2', name)
            kind = 'D'
        self.m('CAL', kind, name, words)

    def run(self):
        for x in self.lines:
            k = x[0]
            if k == 'SYM':
                self.syms[x[1]] = x[2:]
                self.out.append(x)
            elif k in ('LOD', 'ADD', 'SUB', 'MUL', 'DIV'):
                self.m(k, x[1], self.operand(x[2]))
            elif k in ('LDU', 'STO', 'SGN'):
                self.m(k, self.operand(x[1]))
            elif k == 'REM':
                o = self.operand(x[2], '1')
                self.m(k, x[1], o, self.operand(x[3], '2'))
            elif k in ('JTR', 'JFA', 'SET'):
                self.m(k, self.operand(x[1]), x[2])
            elif k == 'INX':
                self.offset(x[1], x[2], x[3])
            elif k == 'CGO':
                self.m('LXI', '1', self.scalar(x[1][1], '1'))
                self.m('CGO', x[2])
            elif k == 'AGO':
                self.m('AGO', self.scalar(x[1][1], '1'))
            elif k == 'ASG':
                self.m('ASG', x[1], self.scalar(x[2][1], '1'))
            elif k == 'CAL':
                self.call(x[1], x[2], x[3])
            else:
                self.out.append(x)
        return [dump(x) for x in self.out]


def run(lines):
    return Index(lines).run()
