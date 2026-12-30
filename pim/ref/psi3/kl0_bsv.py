#!/usr/bin/env python3
"""The Bluespec PSI-III PU (bsv/Psi3Pu.bsv) in lockstep with ref/psi3, one
held microinstruction at a time (gap G4; docs/psi3_hw_spec.md).  The method
is ref/pu/u4_lockstep.py's (rung U4a), with one difference: the Bluespec PU
sequences itself.  The harness's pokes (the S stage's set-up, the model's
side of the registers and memory: OURS) come only between two KL0
instructions; inside one, the PU runs from its entry address to its end, and
every word's record is compared.

    kl0_bsv.py record JOB DIR     play JOB's harness, write DIR/JOB.script, .ref, .meta
    kl0_bsv.py compare JOB DIR    DIR/JOB.out (the bench's lines) against .ref, and the pins
    kl0_bsv.py images DIR         DIR/wcs.hex, tgt.hex from the held archive (never committed)

The jobs (bsv/run_psi3_lockstep.sh runs them):
  check    kl0_check's census samples, every one it runs (3,724), each arm
  synth    kl0_check's SYNTHETIC sweep and its int -> single cases
  simpos   kl0_count's counted boot of our recreated SIMPOS
  held     kl0_count's held census (522 methods, a fresh PU each)
  sweep    every non-zero syspsi word from synthetic states, up to six words
           on (OURS states): the words and the operand pairs no run reaches
  rest     kl0_count's two whole held predicates, freeze / melt,
           search_string_difference, and kl0_chg's chgPROC / iniPROC census

No line of ref/psi3 or ref/pu is changed: their classes are wrapped here, in
this process.  A record (canon) is the word's reads, the phase-2 and
register-file writes, memory, COND and the word that formed it, TDAR, MCF,
the flag, the ALF latch, push / pop, the special register written, the trail
buffer's depth and the next microaddress the PU computed.

A Python-only stop (a KeyError on memory never written, kl0_count's Gap on an
argument register a shallow failure cannot give back) has no hardware side:
the bench is told to halt after the words both ran (RUN's limit), and the
stop is counted apart ('harness stops').

Injections: kl0_bsv_inject.py.
"""
import array
import collections
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kl0_pu as K0          # noqa: E402
import pu as PU              # noqa: E402  (ref/pu, via kl0_pu's path)
import u4_lockstep as U      # noqa: E402  (its value kinds, script words and stop reasons)

M32 = 0xffffffff
OP = dict(U.OP, SPACE=0x16, START=0x17, RUN=0x18, TRBCLR=0x19, TRBPUSH=0x1a)
# Psi3Types.bsv's order (pCGCF 0 ... pWMODE 14)
FLAGS = ('CGCF', 'COL', 'MRP', 'PMPF', 'SUSPF', 'csbrk', 'exsw00', 'interrupt', 'interrupt_all',
         'slit_check', 'sw00', 'sw01', 'sw02', 'trcmd', 'WMODE')
FLAG_ID = {n: i for i, n in enumerate(FLAGS)}
SREG_ID = {n: k for k, n in PU.SREG_READ_NAMES.items()}
SPECIAL = {n: k for k, n in PU.SPECIAL_REGS.items()}
M_CHECK, M_CHG = 1, 2

# Python's messages kl0_count and kl0_pu add -> the PU's stop bits
# (Psi3Types.bsv); then u4_lockstep.REASONS
REASONS = [(r'special register \w+ read$', 7), (r'undo with an empty', 8), (r'value_to_tag on', 10),
           (r'the trap', 11), (r'the carry of ALU operation', 50), (r'CNDF 1 without', 50),
           (r'CNDF 4 on', 49), (r'CNDF 5 on', 52), (r'base\(goto\(N\), jr\) with no JR', 88),
           (r'An index over 31', 63)]


def word(op, idx=0, k=0, aux=0, tag=0, val=0):
    return OP[op] << 56 | (idx & 255) << 48 | (k & 15) << 44 | (aux & 15) << 40 | (tag & 255) << 32 | val & M32


def vword(op, idx, v):
    k, t, x = U.kind(v)
    return word(op, idx, k, 0, t, x)


def sreg_num(name):
    if name in SREG_ID:
        return SREG_ID[name]
    if name in SPECIAL:
        return SPECIAL[name]
    return int(re.match(r'sreg([0-9a-f]{2})$', name).group(1), 16)


def rname(n):
    """A read's name as the bench prints it."""
    if re.match(r'[RWA][0-9a-f]{2}$|EM[123]$|IR$', n):
        return n
    return 'Sff' if n == 'dr_misc' else 'S3f' if n == 'dpt_ir' else 'S%02x' % sreg_num(n)


fv = U.fv


def canon(c, drop, trb):
    td, a = c['tdar'], c.get('alf')
    sw = c.get('sregw') or ()
    if len(sw) > 1:
        raise U.Bad('two special registers written at %04x' % c['micro_pc'])
    return 'W %d %04x r[%s] w[%s] g[%s] mr[%s] mw[%s] c=%s cc=%s t=%s m=%s f[%s] a=%s p=%s o=%d s[%s] b=%d n=%s' % (
        c['cycle'], c['micro_pc'],
        ' '.join('%s=%s' % (rname(n), fv(v)) for n, v in c['reg_reads']),
        ' '.join('%s=%s' % (U.WR_NAME[r], fv(c['wr'][r])) for r in U.WR_ORDER if r in c['wr']),
        ' '.join('%s%02x=%s' % (f, n, fv(v)) for (f, n), v in c['reg_writes']),
        ' '.join('%08x=%s' % (x, fv(v)) for x, v in c['mem_reads']),
        ' '.join('%08x=%s' % (x, fv(v)) for x, v in c['mem_writes']),
        U.fcond(c['cond']), U.fcc(c['cond_cycle']),
        '-' if td is None else '%s/%02x' % (td[0], td[1]),
        '-' if c['mcf'] is None else '%02x' % c['mcf'],
        ' '.join('%d=%d' % (FLAG_ID[n], bool(v)) for n, v in sorted((c.get('flags') or {}).items())),
        U.falf(a), '-' if c['push'] is None else '%04x' % c['push'],
        1 if c['pop'] else 2 if drop else 0,
        ' '.join('%02x=%s' % (sreg_num(n), fv(v)) for n, v in sw), trb,
        '-' if c['next'] is None else '%04x' % (c['next'] & 0xffff))


# --------------------------------------------------------------------------
# The recorder
class Stream(object):
    """One PU's script and its expected lines, from RESET on."""

    def __init__(self, label):
        self.label = label
        self.words, self.expect = array.array('Q'), []
        self.r, self.w, self.an, self.wr, self.fl, self.sr = {}, {}, {}, {}, {}, {}
        self.mem, self.trb, self.depth = {}, [], 0
        self.ir = self.dpt = self.mode = None
        self.space, self.spaces = 0, 0
        self.over = False
        self.pokes, self.runs, self.hstops = collections.Counter(), 0, []

    # -- the harness's side, before an instruction
    def begin(self, p, upc):
        if p.trace or p.mstk:
            raise U.Bad('an instruction begun with a word or a return pending')
        out = []
        for op, mine, now in (('R', self.r, p.r), ('W', self.w, p.w), ('A', self.an, _regs(p.an))):
            for n in sorted(set(mine) | set(now)):
                if n not in mine or n not in now or not _same(mine[n], now[n]):
                    if not 0 <= n < 32:
                        raise U.Bad('%s index %r' % (op, n))
                    out.append(vword(op, n, now.get(n)))
        for r in U.WR_ORDER:
            if not _same(self.wr.get(r), p.wr.get(r)):
                out.append(vword('WR', U.WR_CODE[r], p.wr.get(r)))
        for n, v in p.flags.items():
            if n not in FLAG_ID:
                if n != 'ASAVE' and v:
                    raise U.Bad('flag %s given' % n)
                continue
            if n not in self.fl or self.fl[n] != bool(v):
                out.append(word('FLAG', FLAG_ID[n], U.K_VAL, val=int(bool(v))))
        for name, v in p.sreg.items():
            if name in SREG_ID and not _same(self.sr.get(SREG_ID[name]), v):
                self.pokes['SREG'] += 1
                out.append(vword('SREG', SREG_ID[name], v))
                self.sr[SREG_ID[name]] = v
        dpt = None if p.pc is None else p.mem.get((p.pc + 1) & M32)
        if not _same(dpt, self.dpt):
            out.append(vword('SREG', U.SREG_DPT, dpt))
            self.dpt = dpt
        if p.ir != self.ir:
            out.append(vword('IR', 0, p.ir))
        mode = M_CHECK if CHG is None else M_CHG if CHG[0] else 0
        if mode != self.mode:
            out.append(word('MODE', val=mode))
            self.mode = mode
        # the trail buffer, where the harness changed it (a switch, a stop undone)
        trb = getattr(p, 'trb', None)
        if trb is not None and trb != self.trb:
            out.append(word('TRBCLR'))
            for a in trb:
                out += [word('MEMA', val=a), word('TRBPUSH')]
        out += self.memory(p.mem)
        for w in out:
            self.pokes[w >> 56] += 1
        out.append(word('START'))
        c = p.cond
        out.append(word('COND', k=U.K_NONE if c is None else U.K_VAL, val=int(bool(c))))
        out.append(word('CC', aux=0 if p.cond_cycle is None else 1))
        if p.cond_cycle not in (None, 'S') or (p.tdar is not None and p.tdar[0] != 'S') or c not in (None, True, False):
            raise U.Bad('the set-up is not the S stage\'s: %r %r %r' % (c, p.cond_cycle, p.tdar))
        out.append(word('TDAR') if p.tdar is None else word('TDAR', k=1, tag=p.tdar[1]))
        self.words.extend(out)
        self.at = len(self.words)
        self.words.append(word('RUN', val=upc & 0xffff))
        self.n0 = len(self.expect)
        self.runs += 1

    def memory(self, m):
        out = []
        if isinstance(m, dict):                 # kl0_check: a small dict, compared whole
            for a in sorted(set(m) | set(self.mem)):
                if not _same(m.get(a), self.mem.get(a)):
                    out += [word('MEMA', val=a), vword('MEMV', 0, m.get(a))]
            return out
        for d in (m.lo, m.hi):                  # kl0_count: the cells written since
            if d is m.hi:
                if d.space is None or d.stream is not self:
                    d.space, d.stream = self.spaces, self
                    d.dirty.update(d)
                    self.spaces += 1
                if d.space != self.space:
                    out.append(word('SPACE', val=d.space))
                    self.space = d.space
            for a in d.dirty:
                out += [word('MEMA', val=a), vword('MEMV', 0, d.get(a))]
            d.dirty.clear()
        return out

    # -- one word
    def ran(self, p, c, drop):
        if any(re.match('A', n) and int(n[1:], 16) > 31 for n, _v in c['reg_reads']) \
                or any(f == 'A' and n > 31 for (f, n), _v in c['reg_writes']):
            # RFAR past A1f (the sweep's state): ref/psi3's dict has a cell
            # there, the register file none.  The bench stops without the
            # word, so what it holds is not ref's: everything is poked again
            self.expect.append('X %04x An index over 31' % c['micro_pc'])
            self.r, self.w, self.an, self.wr, self.fl, self.sr = {}, {}, {}, {}, {}, {}
            self.ir, self.over = None, True
            return
        x = c['microword']
        ccf = PU.field(x, 'CCF')
        if getattr(p, 'trb', None) is not None:
            self.depth = len(p.trb)
        elif 0x18 <= ccf <= 0x1b:
            self.depth += 1
        self.expect.append(canon(c, drop, self.depth))
        for n, v in c.get('sregw') or ():
            self.sr[sreg_num(n)] = v
        if c['next'] is None:
            self.end(p)
        elif not isinstance(p.mem, dict):
            p.mem.lo.dirty.clear()
            p.mem.hi.dirty.clear()

    def end(self, p):
        """What the bench holds now is what ref/psi3 holds."""
        self.r, self.w, self.an, self.wr = dict(p.r), dict(p.w), _regs(p.an), dict(p.wr)
        self.fl = {n: bool(v) for n, v in p.flags.items() if n in FLAG_ID}
        self.ir = p.ir
        for n, v in p.sreg.items():             # r8's reads of a register never written
            if n in SREG_ID and SREG_ID[n] not in self.sr:
                self.sr[SREG_ID[n]] = v
        if getattr(p, 'trb', None) is not None:
            self.trb = list(p.trb)
        if isinstance(p.mem, dict):
            self.mem = dict(p.mem)
        else:
            p.mem.lo.dirty.clear()
            p.mem.hi.dirty.clear()

    def lost(self):
        """Words were run that the bench was not given."""
        self.r, self.w, self.an, self.wr, self.fl, self.sr = {}, {}, {}, {}, {}, {}
        self.ir = self.mode = self.trb = None
        self.dpt = 'not known'
        self.fresh = False

    def stopped(self, p, line):
        """A stop: LINE the bench's too, or None, the harness's alone."""
        self.end(p)
        if line is not None:
            self.expect.append(line)
            return
        n = len(self.expect) - self.n0
        if n:
            self.words[self.at] |= n << 16
        else:
            self.words[self.at] = word('START')


def _same(a, b):
    return a is b or (type(a) is tuple and a == b)


def _regs(an):
    """kl0_count's Regs reads an A register never set as unknown, not absent."""
    if type(an) is dict:
        return dict(an)
    return {n: an[n] for n in range(32)}


CHG = None              # kl0_chg.CHG_ON in the kl0_count jobs
# kl0_chg.WCS_ON there: crePROC and sysinit's words (F6 eighteenth) read and
# write the control store as data, which the Bluespec PU does not (its WCS is
# read for the next word alone).  They run on ref/psi3 only, counted, and the
# bench is given everything again before the next instruction
WCS = [False]
LEFT = [0]
STREAMS = []
LABEL = [lambda: '']


def stream(p):
    s = p.__dict__.get('_stream')
    if s is None:
        s = p._stream = Stream(LABEL[0]())
        STREAMS.append(s)
    return s


def install():
    orun, ostep = PU.PU.run, K0.KL0PU.step

    def run(self, upc, limit=2000):
        stream(self).fresh = True
        return orun(self, upc, limit)

    def step(self, upc):
        if WCS[0]:
            LEFT[0] += 1
            if '_stream' in self.__dict__:
                self._stream.lost()
            return ostep(self, upc)
        s = stream(self)
        if s.fresh:
            s.fresh = False
            s.begin(self, upc)
        n = len(self.cycles)
        try:
            nxt = ostep(self, upc)
        except PU.Unmodelled as e:
            if 'opaque word' in str(e) or ('zero micro' in str(e) and self.st.psi[upc]):
                # tag 3f is kl0_check's marker, not a tag; and a word that is
                # exec_misc_read alone is empty once kl0_chg's r6 has taken
                # its CCF out: neither is the machine's stop
                s.hstops.append('%04x %s' % (upc, 'opaque' if 'opaque' in str(e) else 'r6'))
                s.stopped(self, None)
                raise
            s.stopped(self, 'L %04x' % upc if upc in (0x682c, 0x682d) else 'X %04x %s' % (upc & 0xffff, e))
            raise
        except Exception as e:
            s.hstops.append('%04x %s' % (upc, type(e).__name__))
            s.stopped(self, None)
            raise
        if len(self.cycles) == n:               # kl0_pu.LEAVE: the word is not run
            s.stopped(self, 'L %04x' % upc)
        else:
            s.ran(self, self.cycles[-1], nxt is None and bool(self.mstk))
        return nxt
    PU.PU.run, K0.KL0PU.step = run, step


class Cells(U.JDict):
    """One half of kl0_count's memory, with u4_lockstep's journal."""
    space = stream = None


def install_count():
    global CHG, WCS
    import kl0_count as K
    import kl0_chg
    CHG, WCS = kl0_chg.CHG_ON, kl0_chg.WCS_ON
    omem, octx = K.Mem.__init__, K.Ctx.__init__

    def mem(self):
        omem(self)
        self.lo, self.hi = Cells(), Cells()

    def ctx(self, trail):
        octx(self, trail)
        self.hi = Cells()
    K.Mem.__init__, K.Ctx.__init__ = mem, ctx
    return K


# --------------------------------------------------------------------------
# The jobs: each plays a harness as it is, and returns its own result line
def job_check():
    import kl0_check as C
    orig, res = C.run_sample, []

    def run_sample(ct, v, *a, **k):
        res.append(None)
        r = orig(ct, v, *a, **k)
        res[-1] = [ct << 32 | v, r[0]]
        return r
    C.run_sample = run_sample
    LABEL[0] = lambda: str(len(res) - 1)
    C.census()
    return res


def job_synth():
    import kl0_check as C
    samples = C.workload()
    LABEL[0] = lambda: 'synth'
    out, _rows = C.synth(samples)
    LABEL[0] = lambda: 'float'
    n = collections.Counter(C.float_state(C.floats())[0])
    for c in out.values():
        n.update(c)
    return dict(n)


def job_simpos():
    K = install_count()
    LABEL[0] = lambda: 'simpos'
    lock, why, _idle = K.run_simpos()
    return dict(instructions=lock.n, words=lock.words, stop=why)


def job_held():
    K = install_count()
    n = [0]
    LABEL[0] = lambda: 'held'
    rows = K.run_held()
    for cid, sect, name, out, why, lock in rows:
        s = lock.pu.__dict__.get('_stream')
        if s is not None:
            s.label = '%s %s %s' % (cid, sect, name)
    return dict(methods=len(rows), instructions=sum(r[5].n for r in rows), words=sum(r[5].words for r in rows))


def job_rest():
    K = install_count()
    import kl0_chg
    for name, f in (('paragraph', K.run_paragraph), ('freeze', K.run_freeze), ('ssd', K.run_ssd),
                    ('chg', kl0_chg.census_lines), ('ini', kl0_chg.ini_census_lines)):
        LABEL[0] = lambda name=name: name
        f()
    return {}


SWEEP_WORDS = 6
SWEEP_TAGS = (0, 0, 0, 1, 2, 3, 4, 5, 6, 7, 0xa, 0xd, 0x17, 0x18, 0x1c, 0x26)
SWEEP_VALUES = (0, 1, 2, 5, 31, 32, 0x81, 0x12345678, 0x7fffffff, 0x80000000, 0xffffffff)
SWEEP_MEM = 0x24000000


def job_sweep():
    """Every non-zero syspsi word (but the exception and trap entries) as the
    first of up to SWEEP_WORDS words, twice, from a synthetic state (OURS,
    seeded by the address): the words no other job reaches, and tags and
    values the runs do not pair.  The second time as a chgPROC cell."""
    import random
    K = install_count()
    K.K0.UNIFY_WRITE_WORDS = K.uw_words()
    LABEL[0] = lambda: 'sweep'
    p = K.CPU()
    p.mem.lo.update({SWEEP_MEM + i: (SWEEP_TAGS[i % 16], SWEEP_MEM + (i * 37 & 255) if i & 1 else i) for i in range(256)})
    p.pc = SWEEP_MEM + 7
    calls = jmpf9_f()
    ended = collections.Counter()
    for turn in (0, 1):
        CHG[0] = bool(turn)
        for upc, x in enumerate(p.held):
            if not x:
                continue
            g = random.Random(upc * 2 + turn)

            def v():
                t = g.choice(SWEEP_TAGS)
                return (t, g.choice(SWEEP_VALUES) if g.random() < .5 else SWEEP_MEM + g.randrange(16))
            a, b = v(), v()
            for r in U.WR_ORDER:
                p.wr[r] = g.choice((a, b, (b[0], a[1]), v()))       # equal words, equal values, others
            for n in (1, 2, 3, 6, g.randrange(8, 32), g.randrange(8, 32)):
                p.r[n] = v()
            p.r[6] = (0, g.randrange(32))
            for n in range(32):
                if type(p.r[n]) is not tuple:
                    p.r[n] = v()
                if type(p.w[n]) is not tuple:
                    p.w[n] = v()
                if n not in dict.keys(p.an) or type(p.an[n]) is not tuple:
                    p.an[n] = v()
            p.an[g.randrange(32)] = v()
            for n in [n for n in dict.keys(p.an) if n > 31]:
                del p.an[n]
            p.sreg = {name: v() for name in SREG_ID}
            for n in FLAGS:
                p.flags[n] = g.random() < .5
            p.flags.update(ASAVE=(), **{K.kl0_chg.RCOND[k]: False for k in K.kl0_chg.R2_CONDS})
            p.ir = (0x21, g.randrange(1 << 8) << 24 | g.randrange(32) << 16 | g.randrange(32) << 8 | g.randrange(32))
            p.cond, p.cond_cycle, p.tdar = g.random() < .5, 'S', ('S', g.choice((0, 4, 8, 12, 0x10)))
            p.trb = []
            p.trace, p.cycles, p.writes, p.sreg_log, p.mcf_log, p.mstk = [], [], [], [], [], []
            p.alf = p.alf_ovf = p.alu_prev = p.alu_seen_prev = None
            s = stream(p)
            s.fresh, s.over, at, n = True, False, upc, 0
            try:
                while at is not None and n < SWEEP_WORDS:
                    if '%04x' % at in calls and p.cond is True:
                        break                       # G4-1, taken: ref would skip the call
                    at = p.step(at)
                    n += 1
                    if s.over or any(name[:4] == 'sreg' for name, _v in p.cycles[-1]['sregw']):
                        break                       # G4-2: ref would not read back what it wrote
                if n and at is not None and not s.over:
                    s.stopped(p, None)              # the limit: the bench halts after as many
                ended['ran'] += 1
            except PU.Unmodelled:
                ended['stop'] += 1
            except Exception as e:                  # ref/pu itself fails on the synthetic state
                ended[type(e).__name__] += 1
    CHG[0] = False
    return dict(ended)


JOBS = dict(sweep=job_sweep, check=job_check, synth=job_synth, simpos=job_simpos, held=job_held, rest=job_rest)


def record(job, d):
    install()
    result = JOBS[job]()
    meta = []
    with open(os.path.join(d, job + '.script'), 'wb') as f, open(os.path.join(d, job + '.ref'), 'w') as g:
        for i, s in enumerate(STREAMS):
            array.array('Q', [word('RESET', val=i)]).tofile(f)
            s.words.tofile(f)
            g.write('RUN %d\n' % i)
            g.writelines(x + '\n' for x in s.expect)
            meta.append([s.label, s.runs, s.hstops, s.pokes['SREG']])
    json.dump(dict(result=result, streams=meta, left=LEFT[0]), open(os.path.join(d, job + '.meta'), 'w'))
    print('%s: %d PUs, %d instructions, %d words recorded' % (
        job, len(STREAMS), sum(s.runs for s in STREAMS), sum(x[0] == 'W' for s in STREAMS for x in s.expect)))


def images(d):
    os.makedirs(d, exist_ok=True)
    st = K0.pu_store.stores()
    tgt = K0.pu_sysinit.tgt(st, K0.KL0_TGT)
    with open(os.path.join(d, 'wcs.hex'), 'w') as f:
        f.writelines('%016x\n' % (x or 0) for x in list(st.psi) + [0] * (0x8000 - len(st.psi)))
    with open(os.path.join(d, 'tgt.hex'), 'w') as f:
        f.writelines('%02x\n' % tgt[c][t] for c in range(8) for t in range(64))


# --------------------------------------------------------------------------
def stop_match(e, g):
    """ref's 'X upc message' against the bench's 'X upc #bit text; ...'"""
    if g[:2] != 'X ' or e[:6] != g[:6]:
        return False
    bits = {int(b) for b in re.findall(r'#(\d+) ', g)}
    want = next((b for rx, b in REASONS if re.search(rx, e)), None) or U.reason_bit(e[7:])
    return want in bits


# FINDING G4-1, a declared difference.  kl0_count takes ref/pu's LOAD_JR (a
# JMPF 1 word with EM3 f: jr := the target, no jump) at every word whose JMPF is
# 1 in its low three bits, so also at JMPF 9, the conditional long call, when the
# called address ends in f.  Seven syspsi words are such calls (JMPF9_F); most
# of the addresses they name (691f, 786f, 534f) are called by other words too,
# so they are calls.  A run reaches one, 2212, always with COND false: ref/psi3
# then sets jr where the PU goes on.  Were COND true it would skip the call.
# The PU keeps JMPF 9 as ref/pu's own rule (RULES['jmpf9_call_if']) has it; the
# comparison drops ref's jr write at these words and counts them.
def jmpf9_f():
    f = PU.field
    return {'%04x' % a for a, x in enumerate(K0.pu_store.stores().psi)
            if f(x, 'JMPF') == 9 and f(x, 'EM3') == 0xf}


# FINDING G4-2, met by the sweep alone.  A special register written through DSTF
# e is kept under the name pu.SPECIAL_REGS gives its number and read back (DR)
# under SREG_READ_NAMES's: the same name only for 10 and 18-1f.  So ref/psi3
# never reads back what a word wrote to 08 09 0a 0c 11-14 20-22 (kl0_chg's
# restore writes 08 09 22: always 0 in the boot).  The PU has one register a
# number.  The sweep ends a run after such a write.


# what each job is pinned to: (PUs, instructions, words, stops, harness
# stops, words equal but for G4-1, cycles E held a word or waited for its
# read, words left to ref/psi3: crePROC's, WCS above).  2026-12-27.  The
# cycles: one a word, one a stop, and one a read that an instruction's last
# word issues.  Pinned again on cloud/integrate-2 (F6 eighteenth's samples;
# its and the applications' stand-ins), and on cloud/integrate-3 (F6-45 to
# F6-47: check and held lose the census's stores of an unbound argument, rest
# has freeze / melt's cases 6 7 15-29, simpos the longer boot; and 682d, the
# second exception entry, is a stop on both sides: 343 more in the sweep.
# Before Psi3Pu.bsv had that stop, OBSERVED, sweep and rest failed there)
PINNED = {
    'check': (4775, 4775, 13984, 78, 0, 0, 14062, 0),
    'synth': (1142, 1142, 21843, 190, 0, 0, 22033, 0),
    'simpos': (1, 77210, 370610, 0, 0, 0, 370622, 3476),  # standard_input_file's parsing_op_pool (APRICOT/0, integration round 5, 2026-12-29): 77161 -> 77210, as kl0_count's 75815 -> 75858; putl newline first (2026-12-28): 77865 -> 77161
    'held': (530, 31433, 211549, 92, 0, 0, 211660, 0),
    'sweep': (1, 48821, 199492, 17390, 51, 64, 219742, 0),  # trail entries are addresses (2026-12-29): a unify_write no longer reads the cell's old word, so 635 harness stops (memory never written) run on; was 198119 words, 17389 stops, 686 harness, 218372 cycles
    'rest': (60, 2761, 23758, 14, 0, 28, 23772, 7379),
}


def runs_of(path):
    """The lines of each 'RUN n', in order."""
    cur = None
    for ln in open(path):
        ln = ln.rstrip('\n')
        if ln[:4] == 'RUN ':
            if cur is not None:
                yield cur
            cur = []
        elif cur is not None and ln[:2] in ('W ', 'X ', 'L '):
            cur.append(ln)
    if cur is not None:
        yield cur


def compare(job, d, out=None):
    meta = json.load(open(os.path.join(d, job + '.meta')))
    out = out or os.path.join(d, job + '.out')
    got = runs_of(out)
    words = stops = bad = declared = 0
    calls = jmpf9_f()
    upcs, badlab, whys, shown = set(), set(), collections.Counter(), 0
    for (label, _n, _h, _p), ref in zip(meta['streams'], runs_of(os.path.join(d, job + '.ref'))):
        g = next(got, [])
        for k in range(max(len(ref), len(g))):
            e = ref[k] if k < len(ref) else '(end of ref)'
            b = g[k] if k < len(g) else '(nothing)'
            if e != b and e[0] == 'W' and e.split(None, 3)[2] in calls:
                e = re.sub(r' s\[10=\S+\]', ' s[]', e)
                declared += e == b
            if e == b:
                if e[0] == 'W':
                    words += 1
                    upcs.add(e.split(None, 3)[2])
                else:
                    stops += 1
            elif e[:2] == 'X ' and stop_match(e, b):
                stops += 1
            else:
                bad += 1
                badlab.add(label)
                at = e.split()[2] if e[:2] == 'W ' else e[2:6]
                whys[at] += 1
                if shown < 5:
                    shown += 1
                    print('FAIL %s [%s] line %d\n  ref %s\n  bsv %s' % (job, label, k + 1, e[:420], b[:420]))
                break
    pus, ins = len(meta['streams']), sum(s[1] for s in meta['streams'])
    hs = sum(len(s[2]) for s in meta['streams'])
    end = next((ln for ln in reversed(open(out).read()[-400:].split('\n')) if ln[:3] == 'END'), None)
    pin = (pus, ins, words, stops, hs, declared, int(end.split()[4]) if end else None, meta['left'])
    line = 'psi3 lockstep %s: %d PUs, %d instructions, %d words equal (%d distinct), %d stops equal, %d harness stops' % (
        job, pus, ins, words, len(upcs), stops, hs)
    if job == 'check':
        res = meta['result']
        eq = sum(1 for i, r in enumerate(res) if r[1] == 'equal' and str(i) not in badlab)
        line += '; %d of %d samples equal' % (eq, len(res))
    if declared:
        line += '; %d of the words but for G4-1' % declared
    if meta['left']:
        line += '; %d words with the WCS as data not given to it' % meta['left']
    sp = sum(s[3] for s in meta['streams'])
    print(line + ('; special registers poked %d' % sp if sp else ''))
    if end is None:
        bad += 1
        print('FAIL %s: the bench did not reach the script\'s end' % job)
    else:
        w, c = int(end.split()[2]), int(end.split()[4])
        print('  %s; %d cycles for %d words in E' % (json.dumps(meta['result']) if job != 'check' else 'each arm a PU', c, w))
    if whys:
        print('DIFFER %s %d' % (job, sum(whys.values())))
        print('  first differences by word: %s' % ' '.join('%s:%d' % kv for kv in whys.most_common(12)))
    if tuple(PINNED.get(job, ())) != pin:
        bad += 1
        print('FAIL %s moved: %s, pinned %s' % (job, pin, PINNED.get(job)))
    print('%s psi3 lockstep %s' % ('FAIL' if bad else 'PASS', job))
    return bad


def main(argv):
    if len(argv) == 3 and argv[0] == 'record' and argv[1] in JOBS:
        return record(argv[1], argv[2])
    if len(argv) in (3, 4) and argv[0] == 'compare' and argv[1] in JOBS:
        return 1 if compare(*argv[1:]) else 0
    if len(argv) == 2 and argv[0] == 'images':
        return images(argv[1])
    print(__doc__.strip())
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
