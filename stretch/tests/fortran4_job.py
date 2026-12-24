#!/usr/bin/env python3
"""fortran4_job.py -- load and run a job compiled by strap/fortran4: a
TEST-SIDE STAND-IN for BSS and MCP, used by tests/check_fortran4_*.py.

>>> SCAFFOLD.  IBM's path is BSS (docs/bss_loader_spec.md; the project's
>>> reconstruction is decks/bss_7030.strap) and MCP's loader and I-O.  Nothing
>>> here is a claim about them. <<<

LOADING.  Each subprogram is strap2's relocatable deck: this program reads
the punched cards (FORTRAN program, common definition, relocatable
instruction and data) and nothing else of the assembly.
  - Subprograms go one after another from 33.0 (41 octal), the library after them, as
    C28-6379 pp.7, 9 lays them out; blank common goes highest (its top is
    CORETOP here, not the machine's), the named commons below it.
  - Relocation codes as bss_loader_spec.md 4.5: 0; 1xa0 the program; 1xa10
    blank common; 1xa11i named common i; a the half-word's left or right 18
    bits.  Data cards by their loading base.
  - The transfer vector's n names (cell 0's count field, cells 1..n) are
    replaced by B,entry / NOP (C28-6379 Fig. 3).
  - Storage nothing is loaded into is left as the machine has it (the model
    and the emulator: AAAA..., an exponent flag on), or gets the word `fill`.
THE LIBRARY is one more relocatable subprogram: the fragments of
decks/fortran_lib a job needs, the hooks they ask of the loading deck
(FIOPUT, FIOGET, FIODSK, FIOTAB, FIOREW, FLIBER), and STAND-INS for routines
decks/fortran_lib does not have (each in STANDINS below, marked so).
MCP.  B,$MCP / ,$EOJ and B,$MCP / ,$ABEOJ become branches to the scaffold's
stops.  A run ends at HALT with a reason in STOPCD: 1 $EOJ (RETURN in the main
program, p.23), 2 $ABEOJ (STOP), 3 FLIBER (a library routine's error exit, $15
in STOP15), 4 the system reader has no more cards (a good stop, p.23).
Cards, tape records and printed lines are core images.
"""
import os
import re
import subprocess
import sys
import tempfile
from fractions import Fraction

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.join(HERE, '..', 'strap')):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import fortran4                                                  # noqa: E402
from fortran4 import assembly                                    # noqa: E402
from fortran4.common import int_word, text_words                 # noqa: E402
from fortran4.sx import load                                     # noqa: E402

LIBDIR = os.path.join(HERE, '..', 'decks', 'fortran_lib')
M18 = (1 << 18) - 1
# the model has 98304 words (bsv/StretchMemory.bsv); the images take the last
# 32768: cards, tape records, 34 disk arcs, 601 printed lines
CORETOP = 65536
READER, TAPE, DISK, PRINT = 65536, 68000, 70000, 88000
STOPS = {1: '$EOJ', 2: '$ABEOJ', 3: 'FLIBER', 4: 'no more cards'}
IOCS = ['iocs_fmt', 'iocs_out', 'iocs_in', 'iocs_bin']
IOENTRY = ['IOWS', 'IOWI', 'IOWE', 'IORS', 'IORI', 'IORE', 'IOBWS', 'IOBWI', 'IOBWE',
           'IOBRS', 'IOBRI', 'IOBRE', 'IOREW']

# ---- stand-ins: NOT library routines, never to be copied to decks/fortran_lib ----
STANDINS = {
    'FISIP*': """
! STAND-IN for the initializing routine (C22-6751 p.23; fortran_bss_plan.md
! R3b: the FORTRAN mask's bits are not held): it does nothing.
FISIPS  B, 0.0($15)
""",
    'PAUSE': """
! STAND-IN: PAUSE counts itself and goes on (the operator resumes, p.9).
PAUSES  L(N), PAUSEN
        +(N), PAUSE1
        ST(U), PAUSEN
        B, 0.0($15)
        CNOP
PAUSEN  DD(BU,64), 0
PAUSE1  DD(BU,64,8), (8)0000500000000000000000
""",
    'IPOWI': """
! STAND-IN for I**J, J >= 0, by J multiplications.
IPOWIS  SX, $1, PWISV
        SX, $2, PWISV+1.0
        LV, $1, 0.0($15)
        LV, $2, 1.0($15)
        LV, $2, 0.32($2)
        L(U), PWIONE
        B, PWI2
PWI1    D*(U), 0.0($1)
        SHFL(U), 38
        E-I(U), 38
        V-I, $2, 1.0
PWI2    KVI, $2, 0
        BXH, PWI1
        LX, $1, PWISV
        LX, $2, PWISV+1.0
        B, 2.0($15)
        CNOP
PWISV   DR(N), (2)
PWIONE  DD(BU,64,8), (8)0023000000000000040000
""",
    'RPOWI': """
! STAND-IN for A**J, by |J| multiplications; J < 0 gives the reciprocal.
RPOWIS  SX, $1, PWRSV
        SX, $2, PWRSV+1.0
        SX, $3, PWRSV+2.0
        LV, $1, 0.0($15)
        LV, $3, 1.0($15)
        LV, $2, 0.32($3)
        L(N), PWRONE
        B, PWR2
PWR1    *(N), 0.0($1)
        V-I, $2, 1.0
PWR2    KVI, $2, 0
        BXH, PWR1
        BZB, 0.60($3), PWR3
        R/(N), PWRONE
PWR3    LX, $1, PWRSV
        LX, $2, PWRSV+1.0
        LX, $3, PWRSV+2.0
        B, 2.0($15)
        CNOP
PWRSV   DR(N), (3)
PWRONE  DD(BU,64,8), (8)0000500000000000000000
""",
}
STANDIN_ENTRY = {'FISIP*': 'FISIPS', 'PAUSE': 'PAUSES', 'IPOWI': 'IPOWIS', 'RPOWI': 'RPOWIS'}

HOOKS = """
! ---- the loading deck's hooks (SCAFFOLD) ----
FLIBER  SX, $15, STOP15
        L(BU,64), STOP3
        B, HALT1
STOPG   L(BU,64), STOP1                 !$EOJ
        B, HALT1
STOPB   L(BU,64), STOP2                 !$ABEOJ
        B, HALT1
NOCARD  L(BU,64), STOP4
HALT1   ST(BU,64), STOPCD
HALT    BEW, $
FIOREW  SX, $1, HKSV                    !REWIND of the decimal tape
        LVI, $1, TAPEAD.0
        SV, $1, TPX
        LX, $1, HKSV
        B, 1.0($15)
FIOGET  SX, $1, HKSV                    !the next card or tape record
        SX, $2, HKSV+1.0
        SX, $3, HKSV+2.0
        LV, $1, 0.32($15)               !a2: IOUNIT
        LV, $1, 0($1)
        KVI, $1, 0
        BXE, FIOG1
        LV, $1, 0.32($1)                !the unit's number
READUNITS
        LVI, $1, 1.0
        LV, $2, TPX
        KV, $2, TPEND
        BXE, NOCARD
        BXH, NOCARD
        B, FIOG2
FIOG1   LVI, $1, 0
        LV, $2, RDX
        KV, $2, RDEND
        BXE, NOCARD
        BXH, NOCARD
FIOG2   LV, $3, 0.0($15)
""" + ''.join('        L(BU,64), %d.0($2)\n        ST(BU,64), %d.0($3)\n' % (k, k) for k in range(10)) + """
        V+I, $2, 10.0
        KVI, $1, 0
        BXE, FIOG3
        SV, $2, TPX
        B, FIOG4
FIOG3   SV, $2, RDX
FIOG4   LX, $1, HKSV
        LX, $2, HKSV+1.0
        LX, $3, HKSV+2.0
        B, 1.0($15)
FIOPUT  SX, $2, HKSV+1.0                !the printed line, kept in core
        SX, $3, HKSV+2.0
        LV, $3, 0.0($15)
        LV, $2, PRX
""" + ''.join('        L(BU,64), %d.0($3)\n        ST(BU,64), %d.0($2)\n' % (k, k) for k in range(17)) + """
        V+I, $2, 17.0
        SV, $2, PRX
        LX, $2, HKSV+1.0
        LX, $3, HKSV+2.0
        B, 1.0($15)
! FIODSK: a1 the 512-word buffer, a2 IOBDA (the arc, n.0) with IOBDD after
! it, bit 0 = 1 to write.  Only the first arcs of each file are kept.
FIODSK  SX, $1, HKSV
        SX, $2, HKSV+1.0
        SX, $3, HKSV+2.0
        SX, $4, HKSV+3.0
        LV, $1, 0.32($15)
        LV, $2, 0($1)
        LVI, $3, 0
FIOD1   KVI, $3, DISKNS.0
        BXE, FLIBER                     !an arc with no room here
        KV, $2, DKTAB($3)
        BXE, FIOD2
        V+I, $3, 1.0
        B, FIOD1
FIOD2   LV, $4, DKADR($3)
        LV, $3, 0.0($15)
        LVI, $2, 512.0
        BB, 1.0($1), FIOD4
FIOD3   L(BU,64), 0($4)
        ST(BU,64), 0($3)
        V+I, $4, 1.0
        V+I, $3, 1.0
        V-I, $2, 1.0
        KVI, $2, 0
        BXH, FIOD3
        B, FIOD5
FIOD4   L(BU,64), 0($3)
        ST(BU,64), 0($4)
        V+I, $4, 1.0
        V+I, $3, 1.0
        V-I, $2, 1.0
        KVI, $2, 0
        BXH, FIOD4
FIOD5   LX, $1, HKSV
        LX, $2, HKSV+1.0
        LX, $3, HKSV+2.0
        LX, $4, HKSV+3.0
        B, 1.0($15)
        CNOP
HKSV    DR(N), (4)
STOPCD  XW, 0, 0, 0
STOP15  XW, 0, 0, 0
STOP1   XW, 1.0, 0, 0
STOP2   XW, 2.0, 0, 0
STOP3   XW, 3.0, 0, 0
STOP4   XW, 4.0, 0, 0
RDX     XW, READAD.0, 0, 0
RDEND   XW, READEN.0, 0, 0
TPX     XW, TAPEAD.0, 0, 0
TPEND   XW, TAPEEN.0, 0, 0
PRX     XW, PRINTA.0, 0, 0
"""
KEPT = 8                            # arcs kept of each disk file


def lib_source(needed, cards, tape, files, extra=None, readers=()):
    """STRAP II source of the library subprogram.  files: [(unit, arcs)] of
    the disk IODs, in deck order; readers: the units whose IOD is $READER (every
    other unit read under a FORMAT is the tape)."""
    extra = extra or {}
    entry, text = {}, []
    frag = []
    for n in needed:
        if n in IOENTRY:
            for f in IOCS:
                if f not in frag:
                    frag.append(f)
            entry[n] = n
        elif n in extra:
            entry[n] = extra[n][0]
            text.append(extra[n][1])
        elif n in STANDINS:
            entry[n] = STANDIN_ENTRY[n]
            text.append(STANDINS[n])
        elif os.path.exists(os.path.join(LIBDIR, n.lower() + '.strap')):
            frag.append(n.lower())
            entry[n] = n
        else:
            raise KeyError(n)
    if 'iocs_fmt' not in frag:
        frag = IOCS + frag
    # no ENTER cards: a fragment's entry label is its name, and one symbol
    # cannot be both; the entries are taken from the symbol table
    src = ['        PUNREL', '        PUNFPC, LASTWRD, 0']
    body = HOOKS
    for k, v in {'READAD': READER, 'READEN': READER + 10 * len(cards), 'TAPEAD': TAPE,
                 'TAPEEN': TAPE + 10 * len(tape), 'PRINTA': PRINT,
                 'DISKNS': KEPT * len(files)}.items():
        body = body.replace(k + '.0', '%d.0' % v)
    body = body.replace('READUNITS\n', ''.join('        KVI, $1, %d.0\n        BXE, FIOG1\n' % u
                                               for u in readers))
    src += [body]
    arcs, first = [], 0
    tab = ['FIOTAB  XW, %d.0, 0, 0' % len(files)]
    for unit, n in files:
        arcs += [first + k for k in range(KEPT)]
        tab += ['        DD(BU,64,8), (8)%022o' % int_word(unit), '        XW, %d.0, 0, 0' % first,
                '        XW, %d.0, 0, 0' % n] + ['        XW, 0, 0, 0'] * 5
        first += n
    src += tab
    src += ['%-8sXW, %d.0, 0, 0' % ('DKTAB' if k == 0 else '', a) for k, a in enumerate(arcs or [0])]
    src += ['%-8sXW, %d.0, 0, 0' % ('DKADR' if k == 0 else '', DISK + 512 * k)
            for k in range(len(arcs) or 1)]
    src += text
    for f in frag:
        src.append('! ---- decks/fortran_lib/%s.strap ----' % f)
        src.append(open(os.path.join(LIBDIR, f + '.strap')).read())
    src += ['        CNOP', 'LASTWRD SYN, $', '        END']
    return '\n'.join(src) + '\n', entry


# ---- the loader -----------------------------------------------------------------
class Sub:
    """One relocatable deck, read from its punched cards."""

    def __init__(self, name, p2):
        self.name, self.cards = name, p2.punch.cards
        self.size = self.blank = 0
        self.entries, self.named = [], []
        for c in self.cards:
            if c.kind == 'fprog':
                self.size, self.blank = self.size or c.size, self.blank or c.common or 0
                self.entries += c.entries
            elif c.kind == 'comdef':
                self.named += c.entries

    def load(self, mem, origin, blank, named):
        """named: this deck's commons' addresses in card order."""
        w = len(self.named).bit_length()
        for c in self.cards:
            if c.kind == 'rinstr':
                codes, at = c.codes, 0
                halves = -(-c.nbits // 32)
                v = c.value << (32 * halves - c.nbits)
                for h in range(halves):
                    x = (v >> (32 * (halves - 1 - h))) & 0xFFFFFFFF
                    base, right = 0, False
                    if codes[at] == '1':
                        right, at = codes[at + 2] == '1', at + 3
                        if codes[at] == '0':
                            base, at = origin, at + 1
                        elif codes[at + 1] == '0':
                            base, at = blank, at + 2
                        else:
                            base, at = named[int(codes[at + 2:at + 2 + w], 2) - 1], at + 2 + w
                        sh = 0 if right else 14
                        f = ((x >> sh) + base) & M18
                        x = x & ~(M18 << sh) | f << sh
                    else:
                        at += 1
                    self.half(mem, 2 * origin + c.origin // 32 + h, x)
            elif c.kind == 'rdata':
                base = origin if not c.base else named[c.base - 1]
                skip = c.skip if not c.after else 0
                if c.nbits % 64 or (c.origin + skip) % 64:
                    # fields of other lengths: bit by bit
                    for k in range(c.nbits):
                        a = c.origin + skip + k
                        bit = c.value >> (c.nbits - 1 - k) & 1
                        q = base + a // 64
                        mem[q] = mem.get(q, 0) & ~(1 << (63 - a % 64)) | bit << (63 - a % 64)
                    continue
                n = c.nbits // 64
                for k in range(n):
                    mem[base + (c.origin + skip) // 64 + k] = \
                        c.value >> (64 * (n - 1 - k)) & 0xFFFFFFFFFFFFFFFF

    @staticmethod
    def half(mem, h, x):
        w = mem.get(h // 2, 0)
        mem[h // 2] = w & 0xFFFFFFFF << 32 | x if h & 1 else w & 0xFFFFFFFF | x << 32


def symbols(p2):
    st = p2.st
    return {n: (st.get(f, 'ZVALB') + st.get(f, 'ZVALI')) for n, f in st.dictionary.items()
            if st.get(f, 'ZST26')}


def encode(text):
    """The words of a few STRAP lines."""
    import strap_asm
    w = strap_asm.assemble('        SLC, 100.0\n' + text + '        END, 100.0\n').words
    return [w[a] for a in sorted(w)]


def a8_name(w):
    from charsets import A
    inv = {v: k for k, v in A.items()}
    return ''.join(inv.get(w >> (56 - 8 * k) & 0xFF, '?') for k in range(8)).rstrip()


class Job:
    """units: fortran4.Unit's.  cards, tape: the data; files: [(unit, arcs)];
    extra: {name: (entry label, STRAP text)} more stand-ins; lib_sub: [(old,
    new)] replaced in the library's text."""

    def __init__(self, units, cards=(), tape=(), files=(), extra=None, lib_sub=(), readers=(), fill=None):
        self.units = units
        self.p2 = {u.name: assembly.assemble(u.strap) for u in units}
        subs = [Sub(u.name, self.p2[u.name]) for u in units]
        defined = {n for s in subs for n, _ in s.entries}
        self.needed = []
        for u in units:
            for l in u.strap.splitlines():
                m = re.match(r'\S+\s+\(A=\)DD\(BU,64,8\),([^=]*)=', l)
                if m and m.group(1).strip() not in defined | set(self.needed):
                    self.needed.append(m.group(1).strip())
        cards, tape = [c.ljust(80)[:80] for c in cards], [c.ljust(80)[:80] for c in tape]
        self.lib_text, entry = lib_source(self.needed, cards, tape, list(files), extra, readers)
        for old, new in lib_sub:        # an experiment, in this run's copy only
            assert self.lib_text.count(old) == 1, (old, self.lib_text.count(old))
            self.lib_text = self.lib_text.replace(old, new)
        lp = assembly.assemble(self.lib_text)
        lib = Sub('*LIBRARY*', lp)
        self.map, at = {}, 33            # 41 octal, above $0-$15
        entries = {}
        for s in subs + [lib]:
            self.map[s.name] = at
            for n, h in s.entries:
                entries[n] = (2 * at + h) / 2
            at += s.size
        self.sym = {n: v / 64 + self.map['*LIBRARY*'] for n, v in symbols(lp).items()}
        for n, lab in entry.items():
            entries[n] = self.sym[lab]
        top = CORETOP - max([s.blank for s in subs] + [0])
        self.blank, self.common = top, {}
        sizes = {}
        for s in subs:
            for n, q in s.named:
                sizes[n] = max(sizes.get(n, 0), q)
        for n, q in sizes.items():
            top -= q
            self.common[n] = top
        if at > top:
            raise SystemExit('the job does not fit: programs end at %o, commons begin at %o' % (at, top))
        self.end = at
        mem = {}
        for s in subs + [lib]:
            s.load(mem, self.map[s.name], self.blank, [self.common[n] for n, _ in s.named])
        eoj, = encode('        B, $MCP\n        , $EOJ\n')
        abeoj, = encode('        B, $MCP\n        , $ABEOJ\n')
        bnop, = encode('        B, 0.0\n        NOP\n')
        halves = {2 * a + k: (w >> 32 * (1 - k)) & 0xFFFFFFFF for a, w in mem.items() for k in (0, 1)}
        for s in subs:
            o = self.map[s.name]
            for h in range(2 * o, 2 * (o + s.size)):
                for pat, stop in ((eoj, 'STOPG'), (abeoj, 'STOPB')):
                    if halves.get(h) == pat >> 32 and halves.get(h + 1) == pat & 0xFFFFFFFF:
                        Sub.half(mem, h, (bnop >> 32) | int(2 * self.sym[stop]) << 13)
            for k in range(1, (mem[o] >> 18 & M18) + 1):
                name = a8_name(mem[o + k])
                if name not in entries:
                    raise SystemExit('%s calls %s, which is nowhere' % (s.name, name))
                mem[o + k] = bnop | int(entries[name] * 2) << 45
        for base, recs in ((READER, cards), (TAPE, tape)):
            for r, c in enumerate(recs):
                for k, w in enumerate(text_words(c)):
                    mem[base + 10 * r + k] = w
        if fill is not None:
            for a in list(range(33, at)) + list(range(top, CORETOP)):
                mem.setdefault(a, fill)
        self.mem = mem
        main = [n for n, _ in subs[0].entries if n == '*MAIN*'] or [subs[0].entries[0][0]]
        self.start = entries[main[0]]

    def deck(self):
        """The core image as an absolute STRAP deck, for run_program.sh."""
        out, last = ['! A LOADED FORTRAN JOB: tests/fortran4_job.py'], None
        for a in sorted(self.mem):
            if a != last:
                out.append('        SLC, %d.0' % a)
            out.append('        DD(BU,64,8), (8)%022o' % self.mem[a])
            last = a + 1
        out.append('        END, %d.%d' % (int(self.start), 32 * int(self.start * 2 % 2)))
        return '\n'.join(out) + '\n'

    def run(self, module, dumps=(), steps=30000000):
        """Run to HALT by ./run_program.sh.  dumps: [(first word, words)], one
        range covering them is asked for.  Sets .stop, .steps, .out, .core."""
        lo = min([a for a, _ in dumps] + [int(self.sym['STOPCD'])])
        hi = max([a + n for a, n in dumps] + [int(self.sym['STOP15']) + 1])
        with tempfile.TemporaryDirectory() as tmp:
            deck = os.path.join(tmp, 'job.strap')
            with open(deck, 'w') as f:
                f.write(self.deck())
            env = dict(os.environ, STRETCH_HALT_REPORT='1')
            r = subprocess.run(['./run_program.sh', deck, module, 'PC=%d' % int(2 * self.sym['HALT']),
                                'DUMP=%d,%d' % (lo, hi - lo), 'STEPS=%d' % steps,
                                'FASTLOAD=' + os.path.join(tmp, module + '.hex')],
                               cwd=HERE, capture_output=True, text=True, env=env)
        self.out = r.stdout + r.stderr
        self.core = {int(a): int(v, 16) for a, v in
                     re.findall(r'^MEMDUMP (\d+) ([0-9a-f]{16})$', r.stdout, re.M)}
        m = re.search(r'^(?:HALTREPORT cycles=|stretch-emu: )(\d+)', self.out, re.M)
        self.steps = int(m.group(1)) if m else None
        self.halted = 'ALL TESTS PASSED' in r.stdout
        self.stop = STOPS.get(self.core.get(int(self.sym['STOPCD']), 0) >> 46) if self.halted else None
        return self


    def place(self, unit, name):
        """(first word, words) of a variable, by the unit's PH2-1 storage map."""
        u = [x for x in self.units if x.name == unit][0]
        lines = [load(x) for x in u.ph21 if x.startswith(('(SYM', '(BLOCK'))]
        _, _, _, cls, base, off, dims = [x for x in lines if x[:2] == ['SYM', name]][0]
        if cls not in ('SCALAR', 'ARRAY'):
            raise KeyError(name)
        region = [x[2] for x in lines if x[:2] == ['BLOCK', base]][0]
        if region == 'LOCAL':
            at = self.map[unit] + symbols(self.p2[unit])[base] // 64
        else:
            at = self.blank if region == '//' else self.common[region.strip('/')]
        n = 1
        for d in dims:
            n *= int(d)
        return at + int(off), n

    def words(self, unit, name):
        a, n = self.place(unit, name)
        return [self.core[a + k] for k in range(n)]

    def span(self):
        """Every program and common: what words() may look at."""
        return [(33, self.end - 33), (min([self.blank] + list(self.common.values())),
                                      CORETOP - min([self.blank] + list(self.common.values())))]

    def lines(self):
        """The printed lines, carriage character first."""
        n = ((self.core[int(self.sym['PRX'])] >> 46) - PRINT) // 17
        return [decode_line([self.core[PRINT + 17 * k + i] for i in range(17)]).rstrip()
                for k in range(n)]


def number(w):
    """A floating point or fixed point word's exact value."""
    if w >> 63:
        return None                     # exponent flag: out of range or never set
    e = (w >> 53) & 0x3FF
    v = Fraction((w >> 4) & (1 << 48) - 1, 1 << 48) * Fraction(2) ** (-e if w >> 52 & 1 else e)
    return -v if w >> 3 & 1 else v


def is_integer_form(w):
    """C22-6751 p.24: exponent +38, nothing below the binary point."""
    return w >> 52 == 38 << 1 and not w >> 4 & 0x3FF


def decode_line(words):
    from check_fortran_iocs_out import decode_line as d
    return d(words)


def compile_text(text, first=1):
    return fortran4.compile_cards(text.strip('\n').split('\n'), first)
