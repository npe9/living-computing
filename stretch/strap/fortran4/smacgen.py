"""smacgen.py -- PH1's other form: the program as SMAC I source, for the
generators of ph1.smac.  RECONSTRUCTION; everything here is CHOSEN.

C22-6729 p.7 Fig. 1 has SMAC I source going into PH1 EXPANSION.  Here each macro
of PH2-3 becomes one SMAC statement, its operands already STRAP addresses, and
SMAC (strap/smac.py, or decks/smac7030_shell.strap on the machine) with
ph1.smac's generators gives the STRAP II source.  smac1.py stays the
reference: `strap_cards` puts its output in the same card form, comments
left out, and the two must be equal card for card.

What is not a macro goes through SMAC as it stands (J28-6128 p.12: "STRAP and
SMAC statements may be freely intermixed"): the deck's head, constants and
storage, and a statement function's entry and exit.  Those tables, the
constant pool and the numbering of labels are kept by this module.
"""
import os

from .smac1 import SETS, Smac1

HERE = os.path.dirname(os.path.abspath(__file__))
FIELD = 63                              # columns 10-72


def library(edit=lambda text: text):
    """ph1.smac as a strap/smac.py library, `sources` kept for compiling it."""
    import smac
    lib, sources = smac.Library(), []
    ops, body = None, []
    for l in edit(open(os.path.join(HERE, 'ph1.smac')).read()).splitlines() + ['=']:
        if l.startswith('='):
            if ops:
                lib.add(ops, '\n'.join(body))
                sources.append((ops, '\n'.join(body)))
            ops, body = l[1:].split(',') if l[1:] else None, []
        elif not l.startswith('!'):
            body.append(l)
    lib.sources = sources
    return lib


class SmacSource(Smac1):
    def mac(self, op, *args):
        """One SMAC statement, tagged as Smac1.line tags the first card it
        becomes, on as many cards as it needs (J28-6128 p.2)."""
        for lab in self.pending[:-1]:
            self.code.append('%-8sNOP' % lab)
        lab, self.pending = (self.pending or [''])[-1], []
        cards, cur = [], op
        for a in args:
            if len(cur) + len(a) + 2 > FIELD:
                cards.append(cur + ',')
                cur = a
            else:
                cur += ',' + a
        cards.append(cur)
        assert len(cards) <= 10, 'more than nine continuation cards (p.2)'
        self.code.append('%-8s%s' % (lab, cards[0]))
        self.code += ['*%8s%s' % ('', c) for c in cards[1:]]

    def _LOD(self, t, o):
        self.mac('MLOD', t, self.addr(o))

    def _LDU(self, o):
        self.mac('MLDU', self.addr(o))

    def _STO(self, o):
        self.mac('MSTO', self.addr(o))

    def _ADD(self, t, o, op='+'):
        self.mac('MADD' if op == '+' else 'MSUB', t, self.addr(o))

    def _MUL(self, t, o):
        self.mac('MMUL', t, self.addr(o))

    def cut(self):
        ok = self.fresh()
        return ok, self.zero48(), self.words('I', '0')

    def _DIV(self, t, o):
        a = (t, self.addr(o)) + (self.cut() if t == 'I' else ())
        self.mac('MDIV', *a)
        self.pending += a[2:3]

    def truncate(self):
        a = self.cut()
        self.mac('MRTI', *a)
        self.pending.append(a[0])

    def _NEG(self):
        self.mac('MNEG')

    def _ABS(self):
        self.mac('MABS')

    def _ITR(self):
        self.mac('MITR')

    def _AIN(self):
        self.mac('MAINT', self.zero48())

    def _ROT(self):
        self.mac('MROT')
        self.last = None

    def _REM(self, t, o, p):
        z = (self.zero48(),) if t == 'R' else ()
        p = self.addr(p)
        self.mac('MREM', t, self.addr(o), p, *z)

    def _SGN(self, o):
        ok = self.fresh()
        self.mac('MSGN', self.addr(o, 60), ok)
        self.pending.append(ok)

    def _TST(self):
        if self.last not in SETS:
            self.mac('MTST')

    def _LXI(self, r, o):
        if o[0] == 'k':
            super()._LXI(r, o)          # no phase gives this now
        else:
            self.mac('MLXI', r, self.addr(o, 32))

    def _LXL(self, r):
        self.mac('MLXI', r, '$L+0.32')

    def _LXC(self, r, c):
        self.mac('MLXC', r, self.cell(c))

    def _AXC(self, r, c):
        self.mac('MAXC', r, self.cell(c))

    def _SXC(self, r, c):
        self.mac('MSXC', r, self.cell(c))

    def _AXA(self, r, base, off):
        if base != '*':
            self.mac('MAXA', r, self.addr(['m', base, off, '0']))
        else:
            self.mac('MAXA' if int(off) > 0 else 'MSXA', r, '%d.0' % abs(int(off)))

    def _SAR(self, r, lab, half):
        self.mac('MSXC', r, 'AR%05d' % int(lab) + ('+0.32' if half == '32' else ''))

    def _JMP(self, l):
        self.mac('MJMP', self.label(l))

    def _JTR(self, o, l):
        self.mac('MJTR', self.addr(o, 59), self.label(l))

    def _JFA(self, o, l):
        self.mac('MJFA', self.addr(o, 59), self.label(l))

    def _JAT(self, l):
        self.mac('MJAT', self.label(l))

    def _JAF(self, l):
        self.mac('MJAF', self.label(l))

    def _SET(self, o, v):
        self.mac('MSET', self.addr(o, 59), v)

    def _CGO(self, labs):
        self.mac('MCGO', self.fresh(), *map(self.label, labs))

    def _ASG(self, l, o):
        self.mac('MASG', self.label(l), self.addr(o))

    def _AGO(self, o):
        self.mac('MAGO', self.addr(o))

    def _CAL(self, kind, name, args):
        to = {'S': lambda: self.vector(name), 'L': lambda: self.vector(name, True),
              'F': lambda: self.function(name), 'D': lambda: '0($2)'}[kind]()
        self.flush()                    # its first card is a CNOP
        a = []
        for pair in args:
            lab = [x[1] for x in pair if x[0] == 'at']
            a += ['AR%05d' % int(lab[0]) if lab else '']
            a += ['0' if x[0] == 'at' else self.addr(x) for x in pair]
        self.mac('MCALL', to, *a)

    def _RET(self):
        if self.kind == 'MAIN':
            super()._RET()
        else:
            self.mac('MJMP', 'EXITPRG')

    def _PAU(self):
        self.mac('MPAUSE')

    def entry(self):
        self.pending.append('ENTRY00')
        self.mac('MENTRY')
        for k, d in enumerate(self.dummies):
            self.mac('MARG', str(k), d)
        if self.kind == 'MAIN':
            self._CAL('L', 'FISIP', [])

    def exit(self):
        self.pending.append('EXITPRG')
        if self.kind == 'FUNCTION':
            self.mac('MLDU', self.addr(['m'] + self.syms[self.name][2:4] + ['0']))
        self.mac('MXITP', str(len(self.dummies)))

    def jump(self, op, to):
        self.mac('M' + op.replace('EQ', 'ZE'), to)    # no Q in an operation (p.1)


def cards(text):
    """STRAP or SMAC source of this package as SMAC reads it: the name in
    columns 2-9, no comments."""
    out = []
    for l in text.splitlines():
        if l.startswith('!'):
            continue
        l = l.split('  !')[0].rstrip()
        out.append(l if l.startswith('*        ') else ' ' + l)
        assert len(out[-1]) <= 72, l
    return out


def smac_cards(lines):
    return cards(SmacSource(lines, {}).run())


def strap_cards(strap):
    return cards(strap)


def strap_text(cards):
    """SMAC's output back as strap/strap2's decks have it."""
    return '\n'.join(c[1:] for c in cards) + '\n'
