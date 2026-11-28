#!/usr/bin/env python3
"""U4a: the Bluespec PU (bsv/PimKl1Pu.bsv) in lockstep with ref/pu, one
held microinstruction at a time (docs/pu_microcode_plan.md, rung U4a).

ref/pu is not free-running: its harnesses (u3_goals.py's boot and
driver, setup.py's D/A/R/S stand-in, u2_append.py's seeds) write PU
state between held words.  So the lockstep REPLAYS the harness and
lets the Bluespec PU COMPUTE the firmware:

  record   every pinned u3_goals.py run is played with PU.__init__ /
           evaluate / commit wrapped from here (no line of ref/pu is
           changed).  Before each evaluate, whatever the harness wrote
           since the last commit (a register, a memory cell, COND, TDAR,
           a flag, IR, the micro stack) becomes a POKE in a script, then
           EXEC upc ("cont" when upc is the previous word's own next).
           A poke is never firmware-written state: the commit's effects
           are the PU's to compute.  ref's own cycle record (README
           "Trace format") is kept as the expected line, and an
           Unmodelled raised by evaluate as an expected STOP.
  script   build/pu/script.hex (64-bit words, layout below) for the
           bench bsv/PimKl1PuTb.bsv, which applies the pokes and
           runs each word on mkKl1Pu from its own WCS (build/pu/wcs.hex,
           image 2 then syspsi, from the held archive at build time,
           never committed) and its own TGT (build/pu/tgt.hex).
  compare  the bench's lines against ref's, field by field: the reads,
           the work-register and register-file writes, memory, COND
           and the cycle that formed it, TDAR, MCF, flags, the alf
           latch, push / pop and the next micro-PC the PU computed.  A
           STOP compares the microaddress (both reasons are shown).

Values carry a kind (none / value / POISON / STALE / UNKNOWN): ref's
markers for a value nobody knows, carried through the Bluespec PU as
bench instrumentation (OURS, like X bits) so that it stops where ref
stops for the same reason.

Usage: u4_lockstep.py record DIR    (scripts, expected lines, wcs/tgt hex)
       u4_lockstep.py compare DIR SIMOUT
       u4_lockstep.py inject [NAME ...]   (INJECT, into a private copy of bsv/)

Injections into the Bluespec PU, OBSERVED (2026-11-28; the first word
that differs, in every run that reaches it; the ECR probe's 3 words reach
none of them):
  sc2_rotate_4k      10 runs FAIL at 204c (line 3: the boot's SC2F b
                     immediate a0000000, the parameter base)
  cnd5_inverted      8 runs FAIL at 2214 (proceed's CNDF 5 foster-parent
                     test; slice_short and prio stop before it)
  cjump_ab_reversed  10 runs FAIL at 336e (line 15: the refill's counted
                     loop, JMPF b)
  cts_column_k       5 runs FAIL: append2 and append2_pmpf_set at 0c0c
                     (get_value's case_tag_setup mdr2 7), suspend,
                     stream and twovar at 1c65
"""
import contextlib
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'asm'))
import pu as PU  # noqa: E402

M32 = 0xffffffff
RUNS = ('append2', 'suspend', 'stream', 'slice', 'crr_proceed', 'slice_short',
        'crr_proceed_short', 'twovar', 'prio', 'ecr_probe', 'append2_pmpf_set')
# The pinned lockstep table (compare FAILs on any change): run -> (held
# words matched, stops matched, the upc of the stop, the harness's pokes
# between held words).  U4a, 2026-11-28: every word of every run matched.
# The stops: crr_proceed_short 219f and the ECR probe's 203a are ref/pu's
# provenance / undecided-field stops (a read of memory never written;
# CCF 1b), prio's 1d94 the undecided CNDF 1; slice_short's pinned stop
# ("16 cell 201") is the harness's own, not a PU stop, so its script
# ends there.  The ECR probe and the PMPF-set append2 are u3_goals.main's
# two runs after the nine.
PINNED = {
    'append2': (17310, 0, None, 212),
    'suspend': (17362, 0, None, 136),
    'stream': (17544, 0, None, 356),
    'slice': (17801, 0, None, 132),
    'crr_proceed': (17569, 0, None, 113),
    'slice_short': (17554, 0, None, 94),
    'crr_proceed_short': (17426, 1, '219f', 91),
    'twovar': (17420, 0, None, 134),
    'prio': (17154, 1, '1d94', 37),
    'ecr_probe': (3, 1, '203a', 2),
    'append2_pmpf_set': (17312, 0, None, 212),
}
# distinct microaddresses the Bluespec PU executed in lockstep (u3_goals'
# runs only; pu_coverage.COVERAGE_PINNED counts check_pu and u2_append too)
BSV_COVERAGE_PINNED = dict(img2_run=515, psi_run=0)

# script ops ([63:56]); [55:48] index, [47:44] kind, [43:40] aux,
# [39:32] tag, [31:0] value
OP = dict(END=0, RESET=1, R=2, W=3, A=4, WR=5, MEMA=6, MEMV=7, COND=8, CC=9, TDAR=0xa,
          FLAG=0xb, ALF=0xc, IR=0xd, STKCLR=0xe, STKPUSH=0xf, CYC=0x10, EXEC=0x11)
OP_NAME = dict((v, 'MEM' if k == 'MEMA' else k) for k, v in OP.items())
K_NONE, K_VAL, K_POISON, K_STALE, K_UNKNOWN = 0, 1, 2, 3, 4
WR_CODE = {PU.XR: 1, 'YR': 2, PU.MDR1: 4, PU.MDR2: 5, PU.MAR1: 6, PU.MAR2: 7}
WR_NAME = {PU.XR: 'XR', 'YR': 'YR', PU.MDR1: 'MDR1', PU.MDR2: 'MDR2', PU.MAR1: 'MAR1',
           PU.MAR2: 'MAR2'}
WR_ORDER = (PU.XR, 'YR', PU.MDR1, PU.MDR2, PU.MAR1, PU.MAR2)
# the flags the PU holds, by id (the bench's numbering; sorted by name)
FLAGS = sorted(set(PU.FLAG_CONDS.values()) | {n for n, _ in PU.MCF_FLAG_OPS.values()}
               | {n for d in PU.SUSP_FLAG_OPS.values() for n, _ in d.values()}
               | {n for n, _ in PU.MCF_SUB_FLAGS.values()})
FLAG_ID = {n: i for i, n in enumerate(FLAGS)}


class Bad(Exception):
    pass


def kind(v):
    if v is None:
        return K_NONE, 0, 0
    if v is PU.POISON:
        return K_POISON, 0, 0
    if v is PU.STALE:
        return K_STALE, 0, 0
    if v is PU.UNKNOWN:
        return K_UNKNOWN, 0, 0
    t, x = v
    if not (0 <= t < 256 and 0 <= x <= M32):
        raise Bad('value %r outside 8 + 32 bits' % (v,))
    return K_VAL, t, x


def word(op, idx=0, k=0, aux=0, tag=0, val=0):
    return OP[op] << 56 | (idx & 255) << 48 | (k & 15) << 44 | (aux & 15) << 40 \
        | (tag & 255) << 32 | (val & M32)


def vword(op, idx, v, aux=0):
    k, t, x = kind(v)
    return word(op, idx, k, aux, t, x)


# --- canonical text, the same for ref's record and the bench's line
def fv(v):
    if v is None:
        return '-'
    if v is PU.POISON:
        return 'P'
    if v is PU.STALE:
        return 'S'
    if v is PU.UNKNOWN:
        return 'U'
    return '%02x:%08x' % (v[0], v[1] & M32)


def fcond(c):
    if c is None:
        return '-'
    if c is PU.POISON:
        return 'P'
    if c is PU.STALE:
        return 'S'
    if c is True or c is False:
        return '1' if c else '0'
    raise Bad('COND %r' % (c,))


def fcc(cc):
    return '-' if cc is None else ('S' if cc == 'S' else '%d' % cc)


def falf(a):
    if a is None:
        return '-'
    if a is PU.POISON:
        return 'P'
    x, y, v = a
    vv = 'S' if v is PU.STALE else ('-' if v is None else '%08x' % (v & M32))
    return '(%s,%s,%s)' % (fv(x), fv(y), vv)


def canon(c):
    rd = ' '.join('%s=%s' % (n, fv(v)) for n, v in c['reg_reads'])
    wr = ' '.join('%s=%s' % (WR_NAME[r], fv(c['wr'][r])) for r in WR_ORDER if r in c['wr'])
    rg = ' '.join('%s%02x=%s' % (f, n, fv(v)) for (f, n), v in c['reg_writes'])
    mr = ' '.join('%08x=%s' % (a, fv(v)) for a, v in c['mem_reads'])
    mw = ' '.join('%08x=%s' % (a, fv(v)) for a, v in c['mem_writes'])
    td = c['tdar']
    tdar = '-' if td is None else '%s/%02x' % ('S' if td[0] == 'S' else '%d' % td[0], td[1])
    fl = ' '.join('%s=%d' % (n, bool(v)) for n, v in sorted((c.get('flags') or {}).items()))
    nxt = c['next']
    return ('W %d %04x r[%s] w[%s] g[%s] mr[%s] mw[%s] c=%s cc=%s t=%s m=%s f[%s] a=%s p=%s o=%d n=%s'
            % (c['cycle'], c['micro_pc'], rd, wr, rg, mr, mw, fcond(c['cond']), fcc(c['cond_cycle']),
               tdar, '-' if c['mcf'] is None else '%02x' % c['mcf'], fl, falf(c.get('alf')),
               '-' if c['push'] is None else '%04x' % c['push'], bool(c['pop']),
               '-' if nxt is None else '%04x' % (nxt & 0xffff)))


# --- the recorder
def snap(p):
    return dict(r=dict(p.r), w=dict(p.w), an=dict(p.an), wr=dict(p.wr), cond=p.cond,
                cc=p.cond_cycle, tdar=p.tdar, flags=dict(p.flags), alf=p.alf, ir=p.ir,
                c8=p.ir_c8, mstk=list(p.mstk), ntr=len(p.trace))


class JDict(dict):
    """A dict that notes the keys set or removed (the memory's journal)."""

    def __init__(self, *a, **k):
        dict.__init__(self, *a, **k)
        self.dirty = set()

    def __setitem__(self, k, v):
        self.dirty.add(k)
        dict.__setitem__(self, k, v)

    def __delitem__(self, k):
        self.dirty.add(k)
        dict.__delitem__(self, k)

    def update(self, *a, **k):
        d = dict(*a, **k)
        self.dirty.update(d)
        dict.update(self, d)

    def pop(self, k, *d):
        self.dirty.add(k)
        return dict.pop(self, k, *d)

    def setdefault(self, k, v=None):
        self.dirty.add(k)
        return dict.setdefault(self, k, v)

    def clear(self):
        self.dirty.update(self)
        dict.clear(self)

    def popitem(self):
        k, v = dict.popitem(self)
        self.dirty.add(k)
        return k, v


class Rec:
    def __init__(self, p, label):
        self.label = label
        self.base = snap(p)
        self.words = []         # the script after RESET
        self.expect = []        # canonical lines and STOP lines
        self.pokes = 0          # pokes between held words (the harness's)
        self.init = 0           # pokes before the first word (initial state)
        self.kinds = {}         # the pokes between held words, by kind
        self.next = None        # the previous committed word's next
        self.mem = p.mem

    def pokes_for(self, p):
        b, s = self.base, snap(p)
        out = []
        for f, op in (('r', 'R'), ('w', 'W'), ('an', 'A')):
            for n in sorted(set(b[f]) | set(s[f])):
                if b[f].get(n) != s[f].get(n) or (n in b[f]) != (n in s[f]):
                    if not 0 <= n < (64 if f == 'an' else 32):
                        raise Bad('%s index %r' % (f, n))
                    out.append(vword(op, n, s[f].get(n)))
        for r in WR_ORDER:
            if b['wr'].get(r) != s['wr'].get(r):
                out.append(vword('WR', WR_CODE[r], s['wr'].get(r)))
        if b['cond'] != s['cond'] or type(b['cond']) != type(s['cond']):
            c = s['cond']
            k = K_NONE if c is None else K_POISON if c is PU.POISON else \
                K_STALE if c is PU.STALE else K_VAL
            if k == K_VAL and c is not True and c is not False:
                raise Bad('harness COND %r' % (c,))
            out.append(word('COND', k=k, val=int(bool(c)) if k == K_VAL else 0))
        if b['cc'] != s['cc']:
            cc = s['cc']
            out.append(word('CC', aux=0 if cc is None else (1 if cc == 'S' else 2),
                            val=cc if isinstance(cc, int) else 0))
        if b['tdar'] != s['tdar']:
            t = s['tdar']
            out.append(word('TDAR') if t is None else
                       word('TDAR', k=1 if t[0] == 'S' else 2, tag=t[1],
                            val=0 if t[0] == 'S' else t[0]))
        for n in sorted(set(b['flags']) | set(s['flags'])):
            if (n in b['flags']) != (n in s['flags']) or b['flags'].get(n) != s['flags'].get(n):
                if n not in FLAG_ID:
                    raise Bad('flag %s' % n)
                v = s['flags'].get(n)
                if v is not None and v not in (True, False, 0, 1):
                    raise Bad('flag %s = %r' % (n, v))
                out.append(word('FLAG', FLAG_ID[n], K_NONE if n not in s['flags'] else K_VAL,
                                val=int(bool(v))))
        if b['alf'] != s['alf']:
            if s['alf'] is not None:
                raise Bad('harness writes the alf latch: %r' % (s['alf'],))
            out.append(word('ALF'))
        if b['ir'] != s['ir'] or b['c8'] != s['c8']:
            out.append(vword('IR', 0, s['ir'], aux=int(bool(s['c8']))))
        if b['mstk'] != s['mstk']:
            out.append(word('STKCLR'))
            for e in s['mstk']:
                out.append(word('STKPUSH', val=e & 0xffff))
        if b['ntr'] != s['ntr']:
            out.append(word('CYC', val=s['ntr']))
        if p.mem is not self.mem:
            raise Bad('the harness replaced PU.mem')
        for a in sorted(p.mem.dirty):
            if not 0 <= a <= M32:
                raise Bad('memory address %r' % (a,))
            out += [word('MEMA', val=a), vword('MEMV', 0, p.mem.get(a))]
        p.mem.dirty.clear()
        return out


RECS = []
LABEL = ['?']


def install():
    oinit, oeval, ocommit = PU.PU.__init__, PU.PU.evaluate, PU.PU.commit

    def init(self, *a, **k):
        oinit(self, *a, **k)
        self.mem = JDict(self.mem)
        self._ls = Rec(self, LABEL[0])
        RECS.append(self._ls)

    def evaluate(self, upc):
        r = self._ls
        pk = r.pokes_for(self)
        items = [w for w in pk if w >> 56 != OP['MEMV']]     # a cell is MEMA + MEMV
        if r.words:
            r.pokes += len(items)
            for w in items:
                k = OP_NAME[w >> 56]
                r.kinds[k] = r.kinds.get(k, 0) + 1
        else:
            r.init += len(items)
        r.words += pk
        r.words.append(word('EXEC', aux=int(upc == r.next), val=upc & 0xffff))
        r.base = snap(self)
        try:
            c = oeval(self, upc)
        except PU.Unmodelled as e:
            r.expect.append('X %04x %s' % (upc & 0xffff, e))
            r.next = None
            raise
        r.pending = c
        return c

    def commit(self, c):
        nxt = ocommit(self, c)
        r = self._ls
        if c is not getattr(r, 'pending', None):
            raise Bad('a commit of a record this evaluate did not make')
        r.pending = None
        r.expect.append(canon(c))
        r.next = c['next']
        self.mem.dirty.clear()          # the commit's writes are the PU's own
        r.base = snap(self)
        return nxt

    PU.PU.__init__, PU.PU.evaluate, PU.PU.commit = init, evaluate, commit


def record():
    install()
    import u3_goals as U3
    orun = U3.run

    def run(verbose=False, entry=None, prog=None):
        LABEL[0] = (prog or 'append2') + ('_short' if U3.CRR_SHORT[0] is not None else '')
        if U3.COLD_ECR:
            LABEL[0] = 'ecr_probe'          # crr_proceed with the cold start's 2038
        if entry == U3.PMPF_SET_ENTRY:
            LABEL[0] = 'append2_pmpf_set'   # entered at 2003 (2022 set_PMPF)
        try:
            return orun(verbose, entry, prog)
        finally:
            LABEL[0] = '?'
    U3.run = run
    with contextlib.redirect_stdout(io.StringIO()):
        U3.main(['u3_goals.py'])
    got = [r.label for r in RECS]
    if tuple(got) != RUNS:
        raise Bad('PU instances %s, expected one per run %s' % (got, RUNS))
    return RECS


def write(d):
    os.makedirs(d, exist_ok=True)
    import pu_store
    import pu_sysinit
    st = pu_store.stores()
    with open(os.path.join(d, 'wcs.hex'), 'w') as f:
        for x in st.kl1_wcs:
            f.write('%016x\n' % (x or 0))
    tgt = pu_sysinit.tgt(st, PU.TGT_KL1)
    with open(os.path.join(d, 'tgt.hex'), 'w') as f:
        for col in range(8):
            for t in range(64):
                f.write('%02x\n' % tgt[col][t])
    recs = record()
    ws = []
    for i, r in enumerate(recs):
        ws.append(word('RESET', i))
        ws += r.words
        with open(os.path.join(d, r.label + '.ref'), 'w') as f:
            f.write('\n'.join(r.expect) + '\n')
    ws.append(word('END'))
    with open(os.path.join(d, 'script.hex'), 'w') as f:
        for w in ws:
            f.write('%016x\n' % w)
    with open(os.path.join(d, 'pokes.txt'), 'w') as f:
        for r in recs:
            f.write('%s %d %d %s\n' % (r.label, r.init, r.pokes, ','.join(
                '%s:%d' % kv for kv in sorted(r.kinds.items()))))
    print('recorded %d runs, %d script words, %s' % (len(recs), len(ws),
          ', '.join('%s %d words %d pokes' % (r.label, sum(1 for e in r.expect if e[0] == 'W'),
                                              r.pokes) for r in recs)))
    print('(pokes: script words between held words; initial-state words apart)')


def compare(d, simout):
    runs, cur = {}, None
    with open(simout) as f:
        for ln in f:
            ln = ln.rstrip('\n')
            if ln.startswith('RUN '):
                cur = RUNS[int(ln.split()[1])]
                runs[cur] = []
            elif cur and ln[:2] in ('W ', 'X '):
                runs[cur].append(ln)
    pokes = {}
    for ln in open(os.path.join(d, 'pokes.txt')):
        f = ln.split()
        pokes[f[0]] = (int(f[2]), f[3] if len(f) > 3 else '')
    bad = 0
    ex = set()
    for name in RUNS:
        ref = open(os.path.join(d, name + '.ref')).read().split('\n')[:-1]
        got = runs.get(name, [])
        stop, why = None, None
        for k, e in enumerate(ref):
            g = got[k] if k < len(got) else '(nothing)'
            if e[:2] == 'X ' and g[:2] == 'X ' and e.split()[1] == g.split()[1]:
                stop = (e.split()[1], e[7:], g[7:])
                continue
            if e != g:
                why = (k, e, g)
                break
            ex.add(int(e.split()[2], 16))
        if why is None and len(got) > len(ref):
            why = (len(ref), '(end of ref)', got[len(ref)])
        words = sum(1 for e in ref if e[:2] == 'W ')
        nstops = sum(1 for e in ref if e[:2] == 'X ')
        if why:
            bad += 1
            print('FAIL lockstep %s: line %d of %d differs (word %s)\n  ref %s\n  bsv %s'
                  % (name, why[0] + 1, len(ref), why[1].split()[2] if why[1][:2] == 'W ' else
                     why[1][2:6], why[1][:300], why[2][:300]))
            continue
        got_pin = (words, nstops, stop and stop[0], pokes[name][0])
        print('lockstep %-17s %5d words, %d stop%s matched%s; %d pokes (%s)'
              % (name, words, nstops, '' if nstops == 1 else 's',
                 ' at %s (ref: %s; bsv: %s)' % stop if stop else '', pokes[name][0],
                 pokes[name][1]))
        if PINNED.get(name) != got_pin:
            bad += 1
            print('FAIL lockstep %s moved: %s, pinned %s' % (name, got_pin, PINNED.get(name)))
    cov = dict(img2_run=len([u for u in ex if u < 0x6800]),
               psi_run=len([u for u in ex if u >= 0x6800]))
    print('Bluespec PU in lockstep: image 2: %d distinct words executed, syspsi: %d'
          % (cov['img2_run'], cov['psi_run']))
    if not bad and cov != BSV_COVERAGE_PINNED:
        bad += 1
        print('FAIL lockstep coverage moved: %s, pinned %s' % (cov, BSV_COVERAGE_PINNED))
    print('lockstep: %s' % ('PASS (%d runs, every word and stop matched)' % len(RUNS)
                            if not bad else 'FAIL (%d)' % bad))
    return bad


# Fault injections into a PRIVATE COPY of the Bluespec PU (the sources in
# bsv/ are never touched): name -> (file, old text, new text).  OBSERVED
# results are in the module docstring.
INJECT = {
    # SC2F 8-c: rotate by 4k instead of rassy's 8k
    'sc2_rotate_4k': ('PimKl1Pu.bsv', "return ror32(v, {k, 3'b0});",
                      "return ror32(v, {1'b0, k, 2'b0});"),
    # CNDF 5 (the ALU result is zero) inverted
    'cnd5_inverted': ('PimKl1Pu.bsv', 'c = cvOf(al.v.v == 0);', 'c = cvOf(al.v.v != 0);'),
    # JMPF a / b taken on a false COND (CJUMP_TAKEN_ON reversed for a, b)
    'cjump_ab_reversed': ('PimKl1Pu.bsv', "Bool on = jf == 'hb || jf == 'ha;",
                          "Bool on = !(jf == 'hb || jf == 'ha);"),
    # case_tag_setup's TGT column k instead of 7 - k
    'cts_column_k': ('PimKl1Pu.bsv', "Bit#(3) col = 7 - truncate((em1 - 'h30) >> 1);",
                     "Bit#(3) col = truncate((em1 - 'h30) >> 1);"),
}


def inject(name):
    import shutil
    import subprocess
    import tempfile
    pim = os.path.join(HERE, '..', '..')
    f, old, new = INJECT[name]
    tmp = tempfile.mkdtemp(prefix='pu_inject_', dir=os.path.join(pim, 'build', 'pu'))
    src = os.path.join(tmp, 'src')
    os.makedirs(src)
    for fn in ('PimKl1Pu.bsv', 'PimKl1PuTb.bsv', 'PimKl1PuMem.c'):
        shutil.copy(os.path.join(pim, 'bsv', fn), src)
    text = open(os.path.join(src, f)).read()
    if text.count(old) != 1:
        raise Bad('injection %s: the text is not in %s once' % (name, f))
    open(os.path.join(src, f), 'w').write(text.replace(old, new))
    env = dict(os.environ, PU_LOCKSTEP_KEEP='1', PU_LOCKSTEP_SRC=src,
               PU_LOCKSTEP_OBJ=os.path.join(tmp, 'obj'))
    r = subprocess.run([os.path.join(pim, 'bsv', 'run_pu_lockstep.sh')], env=env,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    fails = [ln for ln in r.stdout.splitlines() if ln.startswith('FAIL')]
    shutil.rmtree(tmp)
    print('injection %s: %s' % (name, 'caught, %d run(s) FAIL' % len(fails) if fails
                                 else 'NOT caught'))
    for ln in fails:
        print('  ' + ln)
    return 0 if fails else 1


def main(argv):
    if argv[1] == 'inject':
        return max(inject(n) for n in (argv[2:] or sorted(INJECT)))
    if argv[1] == 'record':
        write(argv[2])
        return 0
    if argv[1] == 'compare':
        bad = compare(argv[2], argv[3])
        return 1 if bad else 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
