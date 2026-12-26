"""smac1.py -- PH1, EXPANSION (C22-6729 p.7 Fig. 1; the box SMAC I source
enters): the macros become STRAP II source.  RECONSTRUCTION: no object
listing of the compiler is held, so every instruction here is CHOSEN.  The same
as SMAC I generators: smacgen.py and ph1.smac, which must agree with this.

Followed from C22-6751: the subprogram deck (PUNREL, PUNFPC / ENTER, PUNCDC /
COMBLOCK, pp.30-31, App. C pp.34-35); XW,,n (written XW,0,n) and the transfer vector of A8
names from cell 1 (p.31); 16 words after it for the index registers (p.32);
B,n.0($15) to return (p.32); a function's value in $L (p.32); integers
with exponent 38 (p.24); logical quantities in bit 59, set by CONNECT (p.24);
double precision for the fixed point product (p.24).
Followed from the library decks/fortran_lib (its README): FISIP first in a main
program, FIRET for its RETURN, FISTP for STOP, B,$MCP / ,$HOLD for PAUSE.
Followed from AD0642331 pp.58-59 by the project's R3a ruling: the call is
CNOP / LVI,$15,$+1.0 / B,name / VF,a1 / VF,a2.

LABELS (CHOSEN): a FORTRAN name (6 characters at most) is its own symbol;
everything of the compiler's has 7 characters.
"""
from .common import int_word, real_word, text_words
from .sx import load

WORDS = {'I': lambda v: [int_word(int(v))], 'R': lambda v: [real_word(v)],
         'L': lambda v: [int(v) << 4], 'H': text_words}
SETS = {'LOD', 'LDU', 'ADD', 'SUB', 'MUL', 'DIV', 'NEG', 'ABS', 'ITR', 'RTI', 'AIN', 'REM'}
JUMPS = {'JLT': 'BRLZ', 'JEQ': 'BRZ', 'JGT': 'BRGZ', 'JGE': 'BZRLZ', 'JNE': 'BZRZ',
         'JLE': 'BZRGZ'}


def unit_name(lines):
    for x in lines:
        if x.startswith('(UNIT'):
            return load(x)[2]


class Smac1:
    def __init__(self, lines, source):
        self.source = source
        self.syms, self.blocks, self.formats, self.code = {}, [], [], []
        self.macros, self.consts, self.temps, self.scratch = [], {}, set(), set()
        self.cells, self.tv, self.pending, self.gen, self.last = {}, {}, [], 0, None
        for x in map(load, lines):
            if x[0] == 'UNIT':
                self.kind, self.name, self.type, self.dummies = x[1:]
            elif x[0] == 'SYM':
                self.syms[x[1]] = x[2:]
            elif x[0] == 'BLOCK':
                self.blocks.append(x[1:])
            elif x[0] == 'FORMAT':
                self.formats.append(x[1:])
            else:
                self.macros.append(x)

    # ---- text ---------------------------------------------------------------------
    def line(self, op, *args, note=None):
        if op == 'CNOP' and self.pending:
            self.flush()
        for lab in self.pending[:-1]:
            self.code.append('%-8sNOP' % lab)
        lab = self.pending[-1] if self.pending else ''
        self.pending = []
        self.put(lab, op, *args, note=note)

    def put(self, lab, op, *args, note=None):
        s = '%-8s%s' % (lab, op) + ''.join(', ' + a for a in args)
        self.code.append(s + ('  !' + note if note else ''))

    def flush(self):
        for lab in self.pending:
            self.code.append('%-8sNOP' % lab)
        self.pending = []

    def label(self, l):
        return {'S': 'LN%05d', 'G': 'GL%05d'}[l[0]] % int(l[1:])

    def fresh(self):
        self.gen += 1
        return 'HL%05d' % self.gen

    def words(self, t, v):
        w = tuple(WORDS[t](v))
        if w not in self.consts:
            self.consts[w] = ('KC%05d' % (len(self.consts) + 1), t, v)
        return self.consts[w][0]

    def addr(self, o, bit=0):
        k = o[0]
        if k == 'k':
            return self.words(o[1], o[2])
        if k == 'h':
            return self.words('H', o[1])
        if k == 'tv':
            return self.vector(o[1])
        if k == 'fm':
            return 'FM%05d' % int(o[1])
        if k == '0':
            return '0'
        if k == '1':
            return '1.0'
        _, base, off, reg = o
        off = int(off)
        if base == '%T':
            self.temps.add(off)
            base, off = 'TP%05d' % off, 0
        elif base == '%X':
            self.scratch.add(off)
            base, off = 'TX%05d' % off, 0
        r = '' if reg == '0' else '($%s)' % reg
        n = 64 * off + bit
        t = '%d.%d' % divmod(abs(n), 64)
        if base == '*':
            return ('-' if n < 0 else '') + t + r
        if n == 0:
            return base + r
        return base + ('-' if n < 0 else '+') + t + r

    def cell(self, c):
        """An address cell: a temporary, a dummy argument's, or a statement
        function's dummy's."""
        if isinstance(c, list):
            self.temps.add(int(c[1]))
            return 'TP%05d' % int(c[1])
        if '.' in c:
            if c not in self.cells:
                self.cells[c] = 'SD%05d' % (len(self.cells) + 1)
            return self.cells[c]
        return c

    def vector(self, name, system=False):
        """The transfer vector word of a lower level routine (p.31)."""
        if name not in self.tv:
            self.tv[name] = name.replace('*', '').ljust(5, '0') + 'TV' if system else name
        return self.tv[name]

    # ---- the macros -----------------------------------------------------------------
    def _LOD(self, t, o):
        self.line('L(U)' if t == 'I' else 'L(N)', self.addr(o))

    def _LDU(self, o):
        self.line('L(U)', self.addr(o))

    def _STO(self, o):
        self.line('ST(U)', self.addr(o))

    def _ADD(self, t, o, op='+'):
        self.line(op + ('(U)' if t == 'I' else '(N)'), self.addr(o))

    def _SUB(self, t, o):
        self._ADD(t, o, '-')

    def _MUL(self, t, o):
        if t == 'R':
            self.line('*(N)', self.addr(o))
            return
        self.line('D*(U)', self.addr(o))        # p.24: exponent 76, the
        self.line('SHFL(U)', '38')              # product 38 places down
        self.line('E-I(U)', '38')

    def _DIV(self, t, o):
        self.line('/(N)', self.addr(o))
        if t == 'I':
            self.truncate()

    def _NEG(self):
        self.line('LN(U)', '$L')

    def _ABS(self):
        self.line('LA(U)', '$L')

    def _ITR(self):
        self.line('L(N)', '$L')

    def _RTI(self):
        self.truncate()

    def truncate(self):
        """The integer part (p.7, truncated toward zero) in p.24's form.  An
        unnormalized add of a zero with exponent 48 drops the fraction; the
        integer, normalized, then comes down to exponent 38 the same way with
        nothing lost.  (One add of a zero with exponent 38 would leave ten
        bits below the point.  A shift would bring in the accumulator's right
        half, which the single precision operations do not clear.)  A zero
        keeps the larger exponent, so it is replaced: p.24, "the fixed
        exponent of +38 is always preserved, including the case of zero"."""
        ok = self.fresh()
        self.line('+(U)', self.zero48())
        self.line('L(N)', '$L')
        self.line('+(U)', self.words('I', '0'))
        self.line('BZRZ', ok)
        self.line('L(U)', self.words('I', '0'))
        self.pending.append(ok)

    def _AIN(self):
        self.line('+(U)', self.zero48())
        self.line('L(N)', '$L')

    def zero48(self):
        """A zero with exponent 48: an unnormalized add of it drops the
        fraction."""
        w = (48 << 53,)
        if w not in self.consts:
            self.consts[w] = ('KC%05d' % (len(self.consts) + 1), 'zero', 'exponent 48')
        return self.consts[w][0]

    def _ROT(self):
        self.line('SRT(N)', '$L')
        self.last = None

    def _REM(self, t, o, p):
        """arg1 - [arg1/arg2] arg2 (p.15 Fig. 2 Note), the quotient in the
        accumulator, the product and difference in double precision."""
        if t == 'R':
            self.line('+(U)', self.zero48())
            self.line('L(N)', '$L')
            self.line('D*N(N)', self.addr(p))
            self.line('D+(N)', self.addr(o))
            return
        self.line('D*N(U)', self.addr(p))
        self.line('SHFL(U)', '38')
        self.line('E-I(U)', '38')
        self.line('+(U)', self.addr(o))

    def _SGN(self, o):
        ok = self.fresh()
        self.line('BZB', self.addr(o, 60), ok)
        self.line('LN(U)', '$L')
        self.pending.append(ok)

    def _TST(self):
        if self.last not in SETS:
            self.line('L(U)', '$L')

    def _LXI(self, r, o):
        if o[0] == 'k':
            self.line('LVI', '$' + r, o[2] + '.0')
        else:
            self.line('LV', '$' + r, self.addr(o, 32))

    def _LXL(self, r):
        self.line('LV', '$' + r, '$L+0.32')

    def _LXC(self, r, c):
        self.line('LV', '$' + r, self.cell(c))

    def _AXC(self, r, c):
        self.line('V+', '$' + r, self.cell(c))

    def _SXC(self, r, c):
        self.line('SV', '$' + r, self.cell(c))

    def _AXA(self, r, base, off):
        if base != '*':
            self.line('V+I', '$' + r, self.addr(['m', base, off, '0']))
        else:
            n = int(off)
            self.line('V+I' if n > 0 else 'V-I', '$' + r, '%d.0' % abs(n))

    def _SAR(self, r, lab, half):
        self.line('SV', '$' + r, 'AR%05d' % int(lab) + ('+0.32' if half == '32' else ''))

    def jump(self, op, to):
        self.line(JUMPS[op], to)

    def _LAB(self, l):
        self.pending.append(self.label(l))

    def _JMP(self, l):
        self.line('B', self.label(l))

    def _JTR(self, o, l):
        self.line('BB', self.addr(o, 59), self.label(l))

    def _JFA(self, o, l):
        self.line('BZB', self.addr(o, 59), self.label(l))

    def _JAT(self, l):
        self.line('BB', '$L+0.59', self.label(l))

    def _JAF(self, l):
        self.line('BZB', '$L+0.59', self.label(l))

    def _SET(self, o, v):
        self.line('CM1111(BU,1)' if v == '1' else 'CM0000(BU,1)', self.addr(o, 59))

    def _CGO(self, labs):
        """p.8: a branch into a table of branches, one to a word."""
        t = self.fresh()
        self.line('B', t + '-1.0($1)')
        self.line('CNOP')
        for k, l in enumerate(labs):
            self.put(t if k == 0 else '', 'B', self.label(l))
            self.put('', 'NOP')

    def _ASG(self, l, o):
        """The variable's left half-word holds the statement's address."""
        self.line('LVI', '$2', self.label(l))
        self.line('SV', '$2', self.addr(o))

    def _AGO(self, o):
        self.line('LV', '$2', self.addr(o))
        self.line('B', '0($2)')

    def _CAL(self, kind, name, args):
        to = {'S': lambda: self.vector(name), 'L': lambda: self.vector(name, True),
              'F': lambda: self.function(name), 'D': lambda: '0($2)'}[kind]()
        self.line('CNOP')
        self.put('', 'LVI', '$15', '$+1.0')
        self.put('', 'B', to)
        for a1, a2 in args:
            lab = [x[1] for x in (a1, a2) if x[0] == 'at']
            t1, t2 = ('0' if x[0] == 'at' else self.addr(x) for x in (a1, a2))
            # on two cards: a ; ends the text a generator's skeleton is kept in
            self.put('AR%05d' % int(lab[0]) if lab else '', 'VF', t1)
            self.put('', 'VF', t2)

    def function(self, name):
        if name not in self.cells:
            self.cells[name] = 'SF%05d' % (len(self.cells) + 1)
        return self.cells[name]

    def _ENT(self, name, dummies):
        """A statement function: a closed routine inside the program (p.16),
        called as a subprogram is."""
        self.pending.append(self.function(name))
        self.line('SX', '$15', 'SFSAVE0+%d.0' % self.save(name))
        for k, (d, _) in enumerate(dummies):
            self.line('LV', '$1', '%d.0($15)' % k)
            self.line('SV', '$1', self.cell(d))

    def save(self, name):
        self.saves = getattr(self, 'saves', {})
        return self.saves.setdefault(name, len(self.saves))

    def _EXF(self, name, n):
        self.line('LX', '$15', 'SFSAVE0+%d.0' % self.save(name))
        self.line('B', n + '.0($15)')

    def _RET(self):
        if self.kind == 'MAIN':
            self._CAL('L', 'FIRET', [])
        else:
            self.line('B', 'EXITPRG')

    def _STP(self):
        self._CAL('L', 'FISTP', [])

    _OFF = _STP                         # CHOSEN: the last statement passed

    def _PAU(self):
        self.line('B', '$MCP')          # C22-6678-1 p.23, in line so that the
        self.put('', '', '$HOLD')       # console shows the statement's address

    # ---- the program ------------------------------------------------------------------
    def entry(self):
        self.pending.append('ENTRY00')
        for r in range(16):
            self.line('SX', '$%d' % r, 'SAVEXRS+%d.0' % r)
        for k, d in enumerate(self.dummies):
            self.line('LV', '$1', '%d.0($15)' % k)
            self.line('SV', '$1', d)
        if self.kind == 'MAIN':         # p.23
            self._CAL('L', 'FISIP', [])

    def exit(self):
        self.pending.append('EXITPRG')
        if self.kind == 'FUNCTION':
            self.line('L(U)', self.addr(['m'] + self.syms[self.name][2:4] + ['0']))
        for r in range(16):
            self.line('LX', '$%d' % r, 'SAVEXRS+%d.0' % r)
        self.line('B', '%d.0($15)' % len(self.dummies))

    def block(self, label, size, runs):
        """A storage block: its data words (p.20) and the words left between."""
        at, out, lab = 0, [], label
        for off, *ws in runs:
            if int(off) > at:
                out.append('%-8sDR(N), (%d)' % (lab, int(off) - at))
                lab = ''
            for w in ws:
                out.append('%-8sDD(BU,64,8), (8)%s' % (lab, w))
                lab = ''
            at = int(off) + len(ws)
        if int(size) > at:
            out.append('%-8sDR(N), (%d)' % (lab, int(size) - at))
        return out

    def members(self, label):
        return [(n, s) for n, s in self.syms.items() if s[1] in ('SCALAR', 'ARRAY') and s[2] == label]

    def data(self):
        out = ['        CNOP']
        for ws, (lab, t, v) in self.consts.items():
            for k, w in enumerate(ws):
                out.append('%-8sDD(BU,64,8), (8)%022o%s' % (lab if k == 0 else '', w,
                                                          '  !%s %s' % (t, v) if k == 0 else ''))
        for n, text in self.formats:
            for k, w in enumerate(text_words(text)):
                out.append('%-8sDD(BU,64,8), (8)%022o  !%s' % ('FM%05d' % int(n) if k == 0 else '',
                                                              w, text[8 * k:8 * k + 8]))
        for t in sorted(self.temps):
            out.append('TP%05d DR(N), (1)' % t)
        for t in sorted(self.scratch):
            out.append('TX%05d DR(N), (1)' % t)
        if getattr(self, 'saves', None):
            out.append('SFSAVE0 DR(N), (%d)' % len(self.saves))
        for c, lab in self.cells.items():
            if '.' in c:
                out.append('%-8sXW, 0, 0, 0  !the address of %s' % (lab, c))
        for d in self.dummies:
            out.append('%-8sXW, 0, 0, 0  !the address of the argument' % d)
        for label, region, size, runs in self.blocks:
            if region == 'LOCAL':
                for n, s in self.members(label)[1:]:
                    out.append('!       %s is %s+%s.0 (EQUIVALENCE)' % (n, label, s[3]))
                out += self.block(label, size, runs)
        return out

    def run(self):
        if self.kind != 'BLOCKDATA':
            self.entry()
        done = False
        for x in self.macros:
            if x[0] == 'ENT' and not done:
                self.exit_if_needed()
                done = True
            if x[0] == '*':
                self.last = None
                if x[1] in self.source:
                    self.code.append('! %s' % self.source[x[1]])
                continue
            if x[0] in JUMPS:
                self.jump(x[0], self.label(x[1]))
            else:
                getattr(self, '_' + x[0])(*x[1:])
            if x[0] != 'ROT':
                self.last = x[0]
        if not done:
            self.exit_if_needed()
        self.flush()
        data = self.data()
        blank = [b for b in self.blocks if b[1] == '//']
        named = [b for b in self.blocks if b[1] not in ('//', 'LOCAL')]
        head = ['! %s %s: STRAP II SOURCE WRITTEN BY strap/fortran4, A RECONSTRUCTION'
                % (self.kind, self.name), '        PUNREL',
                '        PUNFPC, LASTWRD, %s' % (blank[0][2] if blank else '0')]
        if self.kind != 'BLOCKDATA':
            head.append('%-8sENTER, ENTRY00' % self.name)
        if named:
            head.append('        PUNCDC')
            head += ['%-8sCOMBLOCK, %s' % (b[1].strip('/'), b[2]) for b in named]
        head.append('        XW, 0, %d' % len(self.tv))
        # p.31 prints (A*)DD(BU,64,8),GLOB and an *; = ends a name with an * in it
        head += ['%-8s(A=)DD(BU,64,8),%s=' % (lab, n.ljust(8)) for n, lab in self.tv.items()]
        if self.kind != 'BLOCKDATA':
            head.append('SAVEXRS DR(N), (16)')
        tail = ['        CNOP', 'LASTWRD SYN, $']
        for b in blank + named:
            tail.append('        SLCRCOM' + ('' if b[1] == '//' else ', ' + b[1].strip('/')))
            for n, s in self.members(b[0]):
                tail.append('!       %s+%s.0 is %s' % (b[0], s[3], n))
            tail += self.block(b[0], b[2], b[3])
        if blank or named:
            tail.append('        SLC, LASTWRD')
        return '\n'.join(head + self.code + data + tail + ['        END']) + '\n'

    def exit_if_needed(self):
        if self.kind in ('SUBROUTINE', 'FUNCTION'):
            self.exit()


def run(lines, source=None):
    return Smac1(lines, source or {}).run()
