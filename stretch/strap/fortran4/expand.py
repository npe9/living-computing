"""expand.py -- PH2-2, EXPANSION (C22-6729 p.7 Fig. 1): each executable
statement becomes elementary macros on one accumulator.  RECONSTRUCTION; the
macros are CHOSEN, and so is the order of evaluation: no page gives it.

Declarative lines pass through.  A statement's macros follow a line
(* card label); (LAB L) sets a label.  Operands:

  (v NAME)  (t n)       a variable; temporary n
  (c I 5)  (c R 5.0)    a constant; (h "TEXT") the first word of one
  (e NAME sub ...)      an element with subscripts of p.6's seven forms
  (x NAME n)            the element whose offset (INX ...) left in cell n

Macros (a type letter is I or R; "acc" is $L):

  LOD t o     acc = o, for arithmetic       LDU o     acc = o, bits unchanged
  ADD SUB MUL DIV t o                       acc = acc op o
  STO o       o = acc                       NEG  ABS  acc = -acc, |acc|
  ITR  RTI    acc fixed <-> floating        AIN       acc = AINT(acc)
  ROT         acc = SQRT(acc)               REM t o p acc = o - [acc] p (MOD)
  SGN o       acc takes the sign of o       TST       set the indicators from acc
  INX NAME n (sub ...)     the offset of NAME(sub,...) into index cell n
  LAB L   JMP L   JLT JEQ JGT JGE JNE JLE L (by the last arithmetic result)
  JTR o L   JFA o L        by the logical variable o; SET o 0/1
  JAT L   JAF L            acc is .TRUE., .FALSE.
  CGO o (L ...)   AGO o   ASG L o
  CAL kind name (arg ...)  kind S a subprogram, F a statement function, L
        IOCS; an argument is an operand, (a NAME) an array, (p NAME) a
        procedure, (fm n) a FORMAT, (w NAME n) the element of NAME whose
        number, all subscripts together, is in temporary n, (0) none, and
        (o1 o2) gives a1 and a2 apart
  RET  STP  PAU  OFF (the last statement passed)
  ENT NAME (dummy ...) / EXF NAME n: a statement function's ends
"""
from .common import CompileError
from .index import clobbers
from .sx import dump, load

INVERSE = {'GT': 'JLE', 'GE': 'JLT', 'LT': 'JGE', 'LE': 'JGT', 'EQ': 'JNE', 'NE': 'JEQ'}
DIRECT = {'GT': 'JGT', 'GE': 'JGE', 'LT': 'JLT', 'LE': 'JLE', 'EQ': 'JEQ', 'NE': 'JNE'}


def is_zero(e):
    return e[0] == 'c' and e[1] in 'IR' and float(e[2].replace('E', 'e')) == 0


class Expand:
    def __init__(self, lines):
        self.head, self.stmts, self.stfns, self.syms = [], [], [], {}
        for x in map(load, lines):
            if x[0] == 'STMT':
                self.stmts.append(x[1:])
            elif x[0] == 'STFN':
                self.stfns.append(x[1:])
            else:
                self.head.append(x)
                if x[0] == 'SYM':
                    self.syms[x[1]] = x[2:]
                elif x[0] == 'UNIT':
                    self.unit = x[1:]
        self.out, self.temps, self.maxt, self.labels, self.cells = [], 0, 0, 0, 0
        self.card, self.dos, self.sfdepth = None, [], 0
        self.formats = {lab: op[1] for _, lab, op in self.stmts if op[0] == 'FORMAT'}
        self.defined = {lab for _, lab, op in self.stmts if lab != '0' and op[0] != 'FORMAT'}

    def err(self, text):
        raise CompileError(text, self.card)

    def m(self, *x):
        self.out.append(list(x))

    def temp(self):
        self.temps += 1
        self.maxt = max(self.maxt, self.temps)
        return ['t', str(self.temps)]

    def label(self):
        self.labels += 1
        return 'G%d' % self.labels

    def to(self, lab):
        if lab not in self.defined:
            self.err('statement number %s is not defined' % lab)
        return 'S' + lab

    # ---- operands -----------------------------------------------------------
    def active(self):
        return [d[1] for d in self.dos]

    def operand(self, e):
        """The operand of e if it is addressable with the accumulator left
        alone, else None."""
        if e[0] == 'c':
            return e
        if e[0] == 'h':
            return e
        if e[0] == 'v':
            return ['v', e[2]]
        if e[0] == 'e' and not clobbers(self.syms, e[2], e[3:], self.active()):
            return ['e', e[2]] + e[3:]
        return None

    def prepare(self, e):
        """An operand for e, an addressable quantity; code that uses the
        accumulator is put out first."""
        o = self.operand(e)
        if o:
            return o
        subs = []
        for s in e[3:]:
            if not canonical(s):        # beyond p.6's forms: its value first
                t = self.temp()
                self.gen(s)
                self.m('STO', t)
                s = ['v', 'I', '#' + t[1]]
            subs.append(s)
        x = self.temp()
        self.m('INX', e[2], x[1], subs)
        return ['x', e[2], x[1]]

    # ---- values ----------------------------------------------------------------
    def addressable(self, e):
        return e[0] in ('c', 'v', 'e', 'h')

    def gen(self, e, move=False):
        """e into the accumulator; move: only to be stored or passed, so its
        bits are carried unchanged."""
        k = e[0]
        if self.addressable(e):
            o = self.prepare(e)
            if move or k == 'h':
                self.m('LDU', o)
            else:
                self.m('LOD', e[1], o)
        elif k == 'op':
            self.binary(e[1], e[2], e[3], e[4])
        elif k == 'neg':
            self.gen(e[2])
            self.m('NEG')
        elif k == 'f':
            self.call('S', e[2], e[3:])
        elif k == 's':
            self.call('F', e[2], e[3:])
        elif k == 'b':
            self.builtin(e[1], e[2], e[3:])
        elif k in ('rel', 'not', 'and', 'or'):
            t = self.temp()
            self.set_logical(t, e)
            self.m('LDU', t)
        else:
            self.err('%s is not a value here' % (e,))

    def binary(self, t, op, a, b):
        if op == '**':
            return self.power(t, a, b)
        name = {'+': 'ADD', '-': 'SUB', '*': 'MUL', '/': 'DIV'}[op]
        o = self.operand(b)
        if o is None and self.addressable(b):
            o = self.prepare(b)
        if o is None:
            if op in '+*' and self.operand(a):
                self.gen(b)             # the other order: one bit pattern
                self.m(name, t, self.operand(a))
                return
            self.gen(b)
            o = self.temp()
            self.m('STO', o)
        self.gen(a)
        self.m(name, t, o)

    def power(self, t, a, b):
        """CHOSEN: a constant exponent 1 to 8 in line, by squaring; any other
        by a closed routine, named here (IBM's names are not held): IPOWI
        (I**J), RPOWI (A**J), RPOWR (A**B)."""
        if b[0] == 'c' and b[1] == 'I' and 1 <= int(b[2]) <= 8:
            n = int(b[2])
            o = self.operand(a)
            if o is None:
                self.gen(a)
                o = self.temp()
                self.m('STO', o)
            self.m('LOD', t, o)
            for bit in bin(n)[3:]:
                s = self.temp()
                self.m('STO', s)
                self.m('MUL', t, s)
                if bit == '1':
                    self.m('MUL', t, o)
            return
        tb = b[1]
        self.call('S', {'II': 'IPOWI', 'RI': 'RPOWI', 'RR': 'RPOWR'}[t + tb], [a, b])

    def builtin(self, t, name, args):
        def held(e):
            o = self.operand(e)
            if o is None:
                if self.addressable(e):
                    return self.prepare(e)
                self.gen(e)
                o = self.temp()
                self.m('STO', o)
            return o
        ta = 'I' if name in ('IABS', 'MOD', 'AMAX0', 'MAX0', 'AMIN0', 'MIN0', 'FLOAT', 'ISIGN',
                             'IDIM') else 'R'
        if name in ('ABS', 'IABS'):
            self.gen(args[0])
            self.m('ABS')
        elif name == 'AINT':
            self.gen(args[0])
            self.m('AIN')
        elif name in ('INT', 'IFIX'):
            self.gen(args[0])
            self.m('RTI')
        elif name == 'FLOAT':
            self.gen(args[0])
            self.m('ITR')
        elif name == 'SQRT':
            self.gen(args[0])
            self.m('ROT')
        elif name in ('AMOD', 'MOD'):
            p = held(args[1])
            o = held(args[0])
            self.m('LOD', ta, o)
            self.m('DIV', ta, p)
            self.m('REM', ta, o, p)
        elif name in ('SIGN', 'ISIGN'):
            p = held(args[1])
            self.gen(args[0])
            self.m('ABS')
            self.m('SGN', p)
        elif name in ('DIM', 'IDIM'):
            self.binary(ta, '-', args[0], args[1])
            done = self.label()
            self.m('JGE', done)
            self.m('LOD', ta, ['c', ta, '0' if ta == 'I' else '0.'])
            self.m('LAB', done)
        else:                           # the maxima and minima
            os = [held(a) for a in args]
            best = self.temp()
            self.m('LDU', os[0])
            self.m('STO', best)
            for o in os[1:]:
                skip = self.label()
                self.m('LOD', ta, best)
                self.m('SUB', ta, o)
                self.m('JGE' if 'MAX' in name else 'JLE', skip)
                self.m('LDU', o)
                self.m('STO', best)
                self.m('LAB', skip)
            self.m('LOD', ta, best)
            if ta != t:
                self.m('ITR' if t == 'R' else 'RTI')

    # ---- logical quantities -------------------------------------------------------
    def jump(self, e, when, lab):
        """Go to lab when e is `when`, else on.  CHOSEN: .AND. and .OR. stop
        at the operand that decides (p.7 gives no order)."""
        k = e[0]
        if k == 'not':
            self.jump(e[1], not when, lab)
        elif k in ('and', 'or'):
            if (k == 'and') != when:
                self.jump(e[1], when, lab)
                self.jump(e[2], when, lab)
            else:
                on = self.label()
                self.jump(e[1], not when, on)
                self.jump(e[2], when, lab)
                self.m('LAB', on)
        elif k == 'rel':
            _, t, r, a, b = e
            if is_zero(b):
                self.gen(a)
                self.m('TST')
            else:
                self.binary(t, '-', a, b)
            self.m((DIRECT if when else INVERSE)[r], lab)
        elif k == 'c':
            if (e[2] == '1') == when:
                self.m('JMP', lab)
        elif self.addressable(e):
            o = self.prepare(e)
            self.m('JTR' if when else 'JFA', o, lab)
        else:
            self.gen(e)
            self.m('JAT' if when else 'JAF', lab)

    def set_logical(self, o, e):
        if e[0] == 'c':
            self.m('SET', o, e[2])
            return
        no, end = self.label(), self.label()
        self.jump(e, False, no)
        self.m('SET', o, '1')
        self.m('JMP', end)
        self.m('LAB', no)
        self.m('SET', o, '0')
        self.m('LAB', end)

    # ---- calls (pp.17, 31) ------------------------------------------------------------
    def call(self, kind, name, args):
        ops = []
        for a in args:
            if a[0] in ('a', 'p'):
                ops.append([a[0], a[2] if a[0] == 'a' else a[1]])
            elif self.addressable(a):
                ops.append(self.prepare(a))
            else:
                t = self.temp()
                if a[0] in ('rel', 'not', 'and', 'or'):
                    self.set_logical(t, a)
                else:
                    self.gen(a)
                    self.m('STO', t)
                ops.append(t)
        self.m('CAL', kind, name, ops)

    # ---- input-output (pp.10, 13-14), the calls of decks/fortran_lib -------------------
    def transmit(self, op):
        k, unit, fmt, lst = op
        u = ['0'] if unit == ['SYS'] else self.operand(unit)
        if fmt == ['BIN']:
            pre = 'IOBR' if k == 'READ' else 'IOBW'
            self.m('CAL', 'L', pre + 'S', [u])
        else:
            pre = 'IOR' if k == 'READ' else 'IOW'
            if k == 'PUNCH':            # CHOSEN: the unit -1, the system punch
                u = ['c', 'I', '-1']
            if fmt[0] == 'FMT':
                if fmt[1] not in self.formats:
                    self.err('FORMAT %s is not defined' % fmt[1])
                f = ['fm', fmt[1]]
            else:
                f = ['a', fmt[2]]
            self.m('CAL', 'L', pre + 'S', [[f, u]])
        for x in lst:
            self.item(pre + 'I', x)
        self.m('CAL', 'L', pre + 'E', [['0']])

    def item(self, entry, x):
        base = self.temps
        if x[0] == 'LIST':
            for y in x[1:]:
                self.item(entry, y)
        elif x[0] == 'DO':
            self.begin(None, x[2], x[3:])
            for y in x[1]:
                self.item(entry, y)
            self.finish()
        elif x[0] == 'a':
            # p.10: "all of the elements of the array", by columns
            self.whole(entry, x)
        else:
            self.m('CAL', 'L', entry, [self.prepare(x)])
        self.temps = base

    def whole(self, entry, x):
        dims = self.syms[x[2]][4]
        cnt, size = self.temp(), None
        for d in dims:
            c = ['c', 'I', d] if d.isdigit() else ['v', d]
            if size is None:
                size = c
            elif size[0] == 'c' and c[0] == 'c':
                size = ['c', 'I', str(int(size[2]) * int(d))]
            else:
                self.m('LOD', 'I', size)
                self.m('MUL', 'I', c)
                size = self.temp()
                self.m('STO', size)
        top = self.label()
        self.m('LDU', ['c', 'I', '1'])
        self.m('STO', cnt)
        self.m('LAB', top)
        self.m('CAL', 'L', entry, [['w', x[2], cnt[1]]])
        self.m('LOD', 'I', cnt)
        self.m('ADD', 'I', ['c', 'I', '1'])
        self.m('STO', cnt)
        self.m('SUB', 'I', size)
        self.m('JLE', top)

    # ---- DO (pp.8-9) --------------------------------------------------------------------
    def begin(self, lab, i, lim):
        for d in self.dos:
            if d[1] == i[2]:
                self.err('the index %s is already in use (p.9)' % i[2])
        self.m('LDU', self.operand(lim[0]))
        self.m('STO', self.operand(i))
        top = self.label()
        self.m('LAB', top)
        self.dos.append((lab, i[2], top, i, lim))

    def finish(self):
        """After the range: index + m3; again while it does not exceed m2.
        The range is always executed once (p.8: "the first time, the
        statements are executed with i = m1")."""
        _, _, top, i, lim = self.dos.pop()
        self.m('LOD', 'I', self.operand(i))
        self.m('ADD', 'I', self.operand(lim[2]))
        self.m('STO', self.operand(i))
        self.m('SUB', 'I', self.operand(lim[1]))
        self.m('JLE', top)

    # ---- statements -------------------------------------------------------------------------
    def statement(self, op):
        k = op[0]
        if k == 'ASSIGN':
            lhs, rhs = op[1], op[2]
            tl, tr = lhs[1], self.type(rhs)
            o = self.prepare(lhs)
            if tl == 'L':
                self.set_logical(o, rhs)
                return
            # A=B carries the word's bits (all but the three flag bits, which
            # STORE takes from the accumulator); see the doc on alphameric data
            self.gen(rhs, move=(tl == tr))
            if tl != tr and tr != 'H':
                self.m('ITR' if tl == 'R' else 'RTI')
            self.m('STO', o)
        elif k == 'GOTO':
            self.m('JMP', self.to(op[1]))
        elif k == 'CGOTO':
            self.m('CGO', self.operand(op[1]), [self.to(x) for x in op[2]])
        elif k == 'AGOTO':
            for x in op[2]:
                self.to(x)
            self.m('AGO', self.operand(op[1]))
        elif k == 'ASG':
            self.m('ASG', self.to(op[1]), self.operand(op[2]))
        elif k == 'AIF':
            self.gen(op[1])
            self.m('TST')
            lt, eq, gt = (self.to(x) for x in op[2:])
            if lt == eq:
                self.m('JLE', lt)
            elif lt == gt:
                self.m('JNE', lt)
                gt = eq
            else:
                self.m('JLT', lt)
                if eq == gt:
                    pass
                else:
                    self.m('JEQ', eq)
            self.m('JMP', gt)
        elif k == 'LIF':
            if op[2][0] == 'GOTO':
                self.jump(op[1], True, self.to(op[2][1]))
                return
            skip = self.label()
            self.jump(op[1], False, skip)
            self.statement(op[2])
            self.m('LAB', skip)
        elif k == 'DO':
            self.begin(op[1], op[2], op[3:])
        elif k in ('CONTINUE', 'FORMAT'):
            pass
        elif k == 'CALL':
            self.call('S', op[1], op[2])
        elif k in ('PRINT', 'PUNCH', 'READ', 'WRITE'):
            self.transmit(op)
        elif k in ('REWIND', 'BACKSPACE', 'ENDFILE'):
            # CHOSEN names; only IOREW exists in decks/fortran_lib
            self.m('CAL', 'L', {'REWIND': 'IOREW', 'BACKSPACE': 'IOBSP', 'ENDFILE': 'IOEOF'}[k],
                   [self.operand(op[1])])
        elif k == 'RETURN':
            self.m('RET')
        elif k == 'STOP':
            self.m('STP')
        elif k == 'PAUSE':
            self.m('PAU')
        else:
            self.err('statement %s' % k)

    def type(self, e):
        return {'c': lambda: e[1], 'h': lambda: 'H', 'not': lambda: 'L', 'and': lambda: 'L',
                'or': lambda: 'L', 'rel': lambda: 'L'}.get(e[0], lambda: e[1])()

    def run(self):
        for n, (card, lab, op) in enumerate(self.stmts):
            self.card = card
            if op[0] == 'FORMAT':
                if lab == '0':
                    self.err('a FORMAT without a statement number')
                continue
            self.temps = 0
            self.m('*', card, lab)
            if lab != '0':
                if ['LAB', 'S' + lab] in self.out:
                    self.err('statement number %s is defined twice' % lab)
                self.m('LAB', 'S' + lab)
            self.statement(op)
            while self.dos and self.dos[-1][0] == lab and lab != '0':
                self.finish()
        if self.dos:
            self.err('the range of DO %s has no end' % self.dos[-1][0])
        if self.stmts and self.unit[0] != 'BLOCKDATA':
            self.m('OFF')               # the end of the program is reached
        for name, t, dummies, e in self.stfns:
            self.temps = 1000 * (1 + [x[0] for x in self.stfns].index(name))
            self.card = 'statement function ' + name
            self.m('ENT', name, dummies)
            if t == 'L':
                r = self.temp()
                self.set_logical(r, e)
                self.m('LDU', r)
            else:
                self.gen(e, move=True)
                te = self.type(e)
                if te != t:
                    self.m('ITR' if t == 'R' else 'RTI')
            self.m('EXF', name, str(len(dummies)))
        fm = [['FORMAT', n, t] for n, t in self.formats.items()]
        return [dump(x) for x in self.head + fm + self.out]


def canonical(s):
    """p.6: v, c, v+c, v-c, c*v, c*v+c', c*v-c'."""
    def const(x):
        return x[0] == 'c'

    def var(x):
        return x[0] == 'v'
    if const(s) or var(s):
        return True
    if s[0] != 'op':
        return False
    _, _, op, a, b = s
    if op == '*':
        return const(a) and var(b)
    return op in '+-' and const(b) and \
        (var(a) or a[0] == 'op' and a[2] == '*' and const(a[3]) and var(a[4]))


def run(lines):
    return Expand(lines).run()
