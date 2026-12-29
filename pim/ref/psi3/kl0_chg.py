#!/usr/bin/env python3
"""change_process (blt 99 chgPROC, start 4593) on the held PSI-III microcode
(F6 fifteenth milestone, owner decision F6-26).

    python3 ref/psi3/kl0_chg.py --census     chgPROC once on a scratch PU, every
                                             PCB word it reads and writes
    python3 ref/psi3/kl0_chg.py --ini        iniPROC and crePROC once each (F6 sixteenth, eighteenth)
    (kl0_count.py --check pins the census's lines after its own)

kl0_count.py's counted boot runs the held chgPROC at every process switch
of the boot (KERNEL_CHG, on only in kl0_count.run_simpos), where it used to
swap Python register files (Lock.switch).  This module holds what that
needs: the readings of the held words chgPROC runs that kl0_count did not
have, the process control block (PCB) the words read and write, and the
switch itself.  At a switch from suspend/2 the switch is a blt 99 of the boot
(kl0.py's kernel dispatcher, KERNEL_CHG_ESP: change_process/1), run from
its compiled cell; at the one after the idle interrupt (kl0.py's
dispatch_after_interrupt) it is a cell of OURS at the Syn step.

WHAT THE HELD WORDS DO (MEASURED, --census; 976 microcycles, 304 distinct
words, chgPROC 4593-45bf and its calls 79b8-7bc3, 76d0-7758)

- 4593-4598: the operand N (an integer: an object takes 4625, code 1) is
  checked against low memory: N above [2b] takes code 4 (4628); N equal
  to [27] takes code 22 (16 hex).  So [2b] is the highest process number
  and [27] the running process's (INFERENCE from the arms; the codes are
  the held words').
- 4599-459a: the PCB address is (N << 8) + [5]: a PCB is 256 words, the
  table's base in [5] (MEASURED with [5] = 100000).
- 459b-459d: word 0 of the new PCB, shifted left by 2, must be negative:
  bit 29 set (clear: 462a, code 24).  We call it "the process is made"
  (INFERENCE, the name OURS: crePROC would set it; not run).
- 79c9-7b8e, 79dc-7a02: the running process is saved into the PCB at
  [1e]: low memory [30-37] into words 0-7, A0-A1f into 40-5f, the
  registers into 60-75, special registers into 7c-7f, the areas' tops
  into e0-e6, special register 1a's eight entries into e8-ef.
- 7a1c-7a25: low memory [40-48] is walked and [40] := N (a list of
  process numbers; meaning not decided).
- 7a28-7a54: the misc unit (set_misc_command, exec_misc_read,
  exec_misc_write: CCF 0e / 1d / 1f) is driven over 2 x 33 and 2 x 32
  entries: read as a purge of the address translation (INFERENCE; the
  2 x 32 fits TR-709 Table 3's TLBs, 32 entries x 2 ways for each cache).
  The MCR codes set (observed in kl0_count --check, 2026-12-29): 08, 18,
  19, 14, 01, 11, 04.  TR-709 Table 2 (the PIM/m CU, shared by INFERENCE,
  "part of" the set) names only 19, read_IPC / write_IPC; the others have
  no row, so r6's "gives 0" stays OURS (docs/pimm_pipeline_spec.md 8.13).  The
  harness switches the process-local memory (80000000 up, Mem.hi) at
  the end of the instruction (OURS).
- 7a57-7a5a: [27] := N, [1e] := the new PCB.
- 7a5d-7a9a, 7aa9-7af4: the new PCB is loaded: the areas' tops (e0-e6),
  special registers 18-1a (e8-ff), low memory [30-37] (0-7), A0-A1f,
  the registers, low memory [11-16] (76-7b); R1c is exchanged through
  the cell [5] + [31] + e0 (the heap's top).  R04 := {1c, word 70}: the
  new process goes on at the address its PCB holds.
- 76d0-7758: ECR cells [08] [0a] [18] [1c] written from [35] (the timer
  and interrupt set-up: INFERENCE, not decided).

READINGS (taken only while a chgPROC cell runs: CHG_ON)
  r1 S2 select d with WRBF is the immediate EM3 (459b YR := 1) -- HELD-SOURCE
     rassy sc2f/8 arm d (ref/pu RULES['s2_imm_wrbf'], there word-scoped to
     4c5f).  Discriminated: 459c shifts PCB word 0 by YR + 1.
  r2 CNDF 7 EM1 by rassy's condition list (HELD-SOURCE names: 0b excond_0,
     0c excond_1, 0f mm_trap, 18 micro_trap, 1b non_KL0, 1c GMI, 1d KL1F,
     24-27 ic_trap, dc_trap_d, dc_trap_e, ovf_trap); every value false (OURS:
     a KL0 process, no trap pending).
  r3 7b78's select d (WRBF clear) is W(EM1) though its JMPF 6 takes EM's
     low ten bits (ref/pu LONG_EM1_FREE_W_WORDS) -- INFERENCE.
  r4 DR after a WRBF special-register read (7a01 and on) -- HELD-SOURCE
     rassy sc1f/7 prints 'dr' for WRBF 0 and 1 alike (ref/pu DR_WRB_WORDS).
  r5 7b7d 7b81 7b83 7b85 7b87 7b89 7b8b 7b8d: their JMPF 1 jump is not
     taken; each reads special register 1a, entry EM bits 7-4 (8..f), into
     DR for the next word (INFERENCE: the restore's twins 7a62-7a8f carry
     the same index 8..f in CNDF and write special registers 1a / 19 / 18;
     ref/pu's JR_PLUS_N reading lands at 0668).  Injection 'chg_r5_jump'.
  r6 set_misc_command / exec_misc_write change no register or cell (ref/pu
     MISC_NOP_WORDS, F4's reading) -- INFERENCE; exec_misc_read gives 0, in
     MDR2 and in the DR the next word reads (OURS: no entry to purge).
  (r7, dropped: CCF 1b at 76d3 as ref/pu's ECR_WRITE_WORDS plain write.  The
     injection changed nothing: 76d3 is in kl0_count's unify_write set
     (uw_words, kl0_pu.UNIFY_WRITE_WORDS), which takes it first.  So the ECR
     write at 76d3 runs as unify_write, a write at MAR2 that may push the
     trail buffer (the census ends with 1 entry), INFERENCE inherited.)
  r8 a special register never written reads 0 (bpr, istr, sw, alf_cc, mstk,
     wcs2 at the first switch) -- OURS.
"""
import collections
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

CHG_ON = [False]
KERNEL_CHG = [False]        # on only in kl0_count.run_simpos (kl0.KERNEL_NEW was too, until F6 seventeenth: now kl0.py's default)
OP = 0x99                   # blt 99 chgPROC (sysidat entry 199, start 4593)
OPREG = 0x1f                # OURS: the operand register the harness gives N in
PCB_SIZE = 0x100            # MEASURED: 4599 shifts N left by 8
MADE = 0x20000000           # PCB word 0 bit 29 (459b-459d), OURS name "made"
MAXPROC = 62                # [2b]: context.esp numbers processes 0..62 (TR-055 p5's 63); OURS value
PCB0 = 0x00100000           # [5]: OURS place (lo memory no other OURS area uses)
# [31] (PCB word 1): the restore takes R1c from [5] + [31] + e0 and puts the
# old R1c at that word + R1c's area (7a96-7a9a).  OURS: every process's [31]
# names PCB 63, which no process owns (numbers 0..62), so the heap is one, as
# kl0.py's; the harness writes the live heap top there before each switch.
HEAP_OWNER = 0x3f00
LO_BASE, LO_MAX, LO_RUN, LO_RUNPCB = 0x05, 0x2b, 0x27, 0x1e
# the low words chgPROC reads (MEASURED, --census) besides [5] [1e] [27] [2b]
LO_READ = (0x00, 0x0f) + tuple(range(0x10, 0x17)) + tuple(range(0x30, 0x3b)) + tuple(range(0x40, 0x49))
# the low words the held restore loads from the PCB: (low word, PCB word)
HEAPFREE_LO = 0x32
LO_RESTORED = ((0x10, 0xe0),) + tuple((0x11 + k, 0x76 + k) for k in range(6)) + \
    tuple((0x30 + k, k) for k in range(8))
R5_WORDS = (0x7b7d, 0x7b81, 0x7b83, 0x7b85, 0x7b87, 0x7b89, 0x7b8b, 0x7b8d)

# The PCB, word by word (MEASURED by --census: what the held save writes and
# the held restore reads).  (offset, what, label)
PCB_LAYOUT = [
    (0x00, 'low memory [30]; bit 29 "made" (459b)', 'HELD (save 79df, restore 7a94); the bit OURS name'),
    (0x01, 'low memory [31]; the heap cell is [5] + it + e0 (7a96-7a99)',
     'HELD (the census runs [31] = 0 only); the boot lays HEAP_OWNER 3f00 in every PCB, OURS'),
    (0x02, 'low memory [32-37] (2-7); [32] is the free heap words (nwOBJ 23a2)',
     'HELD; the boot lays the live words before each switch (one low memory, OURS)'),
    (0x40, 'A0-A1f (40-5f)', 'HELD (save 79d9-79db, restore 7aaa)'),
    (0x60, 'R10 R11 R12 R13 R14 R15 (60-65)', 'HELD (save 79db-79e5, restore 7aab-7ab0)'),
    (0x67, 'R17 R18 R19 (67-69), R1e (6a, saved only)', 'HELD'),
    (0x6c, 'W1d (restore 7ab5)', 'HELD'),
    (0x70, 'the address the process goes on at; restore R04 := {1c, it} (7ab6)', 'HELD (save 7b7c)'),
    (0x71, 'R01 (saved with tag 00, 7b7b)', 'HELD'),
    (0x73, 'R1a; 74: saved from R0e (79ee-79ef), restored into R07 with tag 00 (7ab9)',
     'HELD (census markers R07 5307, R0e 530e)'),
    (0x76, 'low memory [11-16] (76-7b, restore 7abb-7ac2)', 'HELD'),
    (0x7c, 'special registers sw, istr, bpr, alf_cc (7c-7f)', 'HELD'),
    (0xaf, 'special register jr (restore)', 'HELD'),
    (0xe0, 'low memory [10] (restored {06, it}); e2 R02, e4 R1d, e6 R1f', 'HELD (save 7a19-7b7e, restore 7a5d-7a66)'),
    (0xe8, 'special registers 1a (e8-ef), 19 (f0-f7), 18 (f8-ff)',
     'HELD; saved e8-ef only; ref/pu has one wcs0/1/2 register each, so the index (EM bits 7-4) is'
     ' not modelled: the census\'s e8-ef all read the one wcs2 (r5)'),
]
# registers the held restore loads (compared with the context's own, MEASURED)
RESTORED_R = (0x01, 0x02, 0x10, 0x11, 0x12, 0x13, 0x14, 0x15, 0x17, 0x18, 0x19, 0x1a, 0x1c,
              0x1d, 0x1f)
TAG_ZEROED = (0x01,)        # saved / restored with tag 00 (7b7b / 7ab7): the value compared
# R07 := PCB word 74 (7ab9), the word the save fills from R0e's (79ee-79ef),
# the argument-register mask the shallow failure puts back in R07 (08c8):
# the held value kept (INFERENCE), and compared with the context's saved R0e
# (decision F6-33, 2026-12-26; Lock.chg_r07, the 'process switches' line)
HELD_KEPT_R = (0x07,)
RESTORED_W = (0x1d,)
RCOND = ('alf_zero alf_sign alf_carry alf_overflow alf_same_tag alf_equal alf_less alf_high alf_less_zero '
         'over_flow less excond_0 excond_1 lc_zero branch_condition mm_trap sw00 sw01 sw02 CGCF SUSPF '
         'exsw00 exsw01 exsw02 micro_trap slit_check PMPF non_KL0 GMI KL1F MRP COL interrupt interrupt_all '
         'trcmd csbrk ic_trap dc_trap_d dc_trap_e ovf_trap').split()
R2_CONDS = (0x0b, 0x0c, 0x0f, 0x18, 0x1b, 0x1c, 0x1d, 0x24, 0x25, 0x26, 0x27)
SREG_SEEDS = ('bpr', 'istr', 'sw', 'alf_cc', 'mstk')


class During(set):
    """A ref/pu word set, taken for every word while a chgPROC cell runs."""
    def __init__(self, old, name):
        set.__init__(self, old)
        self.name = name

    def __contains__(self, a):
        if CHG_ON[0] and ('chg_%s_off' % self.name) not in INJ():
            return True
        return set.__contains__(self, a)


class ChgFlags(dict):
    """FLAG_CONDS with r2's names, only while a chgPROC cell runs."""
    def __contains__(self, k):
        return dict.__contains__(self, k) or self._on(k)

    @staticmethod
    def _on(k):
        return CHG_ON[0] and k in R2_CONDS and 'chg_r2_off' not in INJ()

    def __getitem__(self, k):
        if not dict.__contains__(self, k) and self._on(k):
            return RCOND[k]
        return dict.__getitem__(self, k)

    def get(self, k, d=None):
        return self[k] if k in self else d


def INJ():
    import kl0_count as K
    return K.INJ


_INSTALLED = []


def install():
    """The readings r1-r7, scoped by CHG_ON (kl0_count.install_rules has run)."""
    if _INSTALLED:
        return
    import kl0_count as K
    PU = K.PU
    for name, key in (('S2_IMM_WRBF_WORDS', 'r1'), ('DR_WRB_WORDS', 'r4'), ('MISC_NOP_WORDS', 'r6')):
        setattr(PU, name, During(getattr(PU, name), key))
    if 'chg_r3_off' not in K.INJ:
        PU.LONG_EM1_FREE_W_WORDS.add(0x7b78)    # r3 (one word, never run outside chgPROC)
    PU.FLAG_CONDS = ChgFlags(PU.FLAG_CONDS)
    _INSTALLED.append(True)


# --------------------------------------------------------------------------
# F6 eighteenth (decision F6-34): the WCS as data, for crePROC.  A JMPF 1 word
# with EM3 f is rassy's load_jr (HELD-SOURCE name): JR := (EM & 7ff0) | CNDF,
# no jump (ref/pu's LOAD_JR reading).  A JMPF 1 word with EM3 c that reads a
# special register 18-1b (wcs0-wcs3) reads that 16-bit part (wcs0 the low
# one) of the WCS word at JR + N, N = EM2, for the next word's DR, and goes on
# at the next word; DSTF e with EM1 18-1b writes a part of the word at JR.
# READING, INFERENCE: every one of these reads in syspsi follows a load_jr,
# and rassy's `base(goto(N), jr)' is then the data word's address, not a jump.
# Support, MEASURED (census line 'chgPROC with the WCS as data'): chgPROC's
# save reads N = 8..f over JR 7fe0 (7a19), the restore writes 7fe8-7fef by
# load_jr (7a62-7a93): the same eight words, so PCB words e8-ff come back.
# On only while a crePROC cell or that census line runs (WCS_ON); chgPROC at
# the boot keeps r5 (decision F6-31).
WCS_ON = [False]
WCS_PARTS = {0x18: ('wcs0', 0), 0x19: ('wcs1', 16), 0x1a: ('wcs2', 32), 0x1b: ('wcs3', 48)}
WCS_BIT = {n: b for n, b in WCS_PARTS.values()}


def wcs_word(cpu, a):
    """WCS word A: what was written, else the held image's."""
    a &= 0x7fff
    v = cpu.__dict__.setdefault('wcs', {}).get(a)
    return cpu.held_wcs[a] if v is None else v


def wcs_evaluate(cpu, upc, plain):
    import kl0_count as K
    x = cpu.held[upc]
    f = K.mekbn.field
    jump, key, em1 = f(x, 'JMPF') == 1, f(x, 'EM3'), f(x, 'EM1')
    load = jump and key == 0xf
    read = jump and key == 0xc and f(x, 'SC1F') == 0xe and em1 in WCS_PARTS
    jr = cpu.sreg.get('jr')
    if load or read:
        y = x
        for k in ('JMPF', 'CNDF') if load else ('JMPF',):       # (CNDF is the address's low digit)
            hi, lo = K.mekbn._SPAN[k]
            y &= ~(((1 << (hi - lo + 1)) - 1) << lo)
        held, img = cpu.held, cpu.img
        cpu.held = cpu.img = K._Word(held, upc, y)
        try:
            c = chg_evaluate(cpu, upc, plain)
        finally:
            cpu.held, cpu.img = held, img
        c['microword'], c['next'] = x, upc + 1
        if load:
            to = f(x, 'EM') & 0x7ff0 | (f(x, 'CNDF') if 'cre_jr_plain' not in K.INJ else 0)
            c['sregw'] = list(c['sregw']) + [('jr', (0, to))]
            return c
        if jr is None:
            raise K.PU.Unmodelled(upc, 'a WCS read with no JR')
        name, bit = WCS_PARTS[em1]
        at = jr[1] + f(x, 'EM2')
        cpu.__dict__.setdefault('wcs_read', []).append(at)
        c['sregw'] = list(c['sregw']) + [(name, (0, wcs_word(cpu, at) >> bit & 0xffff))]
        return c
    c = chg_evaluate(cpu, upc, plain)
    for name, v in c.get('sregw') or ():
        if name in WCS_BIT:
            if jr is None:
                raise K.PU.Unmodelled(upc, 'a WCS write with no JR')
            a, bit = jr[1] & 0x7fff, WCS_BIT[name]
            cpu.wcs[a] = wcs_word(cpu, a) & ~(0xffff << bit) | (v[1] & 0xffff) << bit
    return c


# 4642-4645 read parts 3 and 2 of WCS word 7ff1.  In syspsi's image 7ff1 is
# the filler (DBGF alone, 8000000000000000), as 7fe0-7ffb all are: a firmware
# variable, written when the machine is initialised.  Its writer is held too:
# sysinit 5097-509c.  sysinit takes the memory's size in pages from the word
# the console leaves at WCS 7ff9 (5088-508c -> W11), and 5092-509c write 7ff1:
# parts 1 0 := the pages << 10 (the words), parts 3 2 := 10400 (65 pages of
# 1024 words) for a memory of 65 pages or more, else the pages << 10 | 3ff.
# Run here on the held words (MEASURED; the page count OURS), so crePROC
# reads 10400 on any machine of 65 pages or more: DERIVED.  Support for it
# against the filler (80000000): crePROC refuses an area whose half is over
# this value - 401; from 10400 that is ffff, what the map word's 16 bits hold;
# from the filler it is 7ffffbff, which they do not.
WCS_VAR = 0x7ff1
SYSINIT_AT, SYSINIT_LAST = 0x5092, 0x509d
SYSINIT_BASE = 0x5000
PAGES = 0x1000              # OURS: 4,096 pages of 1,024 words


class _Sysinit(object):
    """sysinit as a control store (its load address 5000)."""
    def __init__(self, img):
        self.img = img

    def __getitem__(self, a):
        return self.img[a - SYSINIT_BASE]

    def __len__(self):
        return SYSINIT_BASE + len(self.img)


def sysinit_var(pages=PAGES):
    """WCS word 7ff1 as the held sysinit words leave it for a memory of PAGES."""
    import kl0_count as K
    lock = scratch()
    pu = lock.pu
    pu.held = pu.img = _Sysinit(pu.st.init)
    pu.w[0x11] = (K.INT, pages)
    pu.trace, pu.cycles, pu.writes, pu.sreg_log, pu.mcf_log = [], [], [], [], []
    pu.mstk, pu.alf, pu.alf_ovf, pu.alu_prev, pu.alu_seen_prev = [], None, None, None, None
    pu.tdar = pu.cond = None
    pu.mem.undo = []
    CHG_ON[0] = WCS_ON[0] = True
    at = SYSINIT_AT
    try:
        for _ in range(SYSINIT_LAST - SYSINIT_AT + 1):
            if at == SYSINIT_LAST:
                break
            at = pu.step(at)
    finally:
        CHG_ON[0] = WCS_ON[0] = False
        pu.mem.undo = None
    if at != SYSINIT_LAST or set(pu.wcs) != {WCS_VAR}:
        raise K.Gap('sysinit: at %x, WCS words %s written' % (at, ' '.join('%x' % a for a in pu.wcs)))
    return pu.wcs[WCS_VAR]


_VAR = {}


def lay_wcs(pu):
    """The WCS variables crePROC reads, once per PU: 7ff1 as sysinit's.
    7ff0 (parts 3 2 the pages left, 1 0 the pages taken: one each an area,
    MEASURED) keeps the image's filler as its start (OURS): no PCB word
    depends on it."""
    import kl0_count as K
    if 'cre_7ff1_image' in K.INJ or WCS_VAR in pu.__dict__.setdefault('wcs', {}):
        return
    if PAGES not in _VAR:
        on = CHG_ON[0], WCS_ON[0]
        _VAR[PAGES] = sysinit_var(PAGES)
        CHG_ON[0], WCS_ON[0] = on
    pu.wcs[WCS_VAR] = _VAR[PAGES]


def evaluate(cpu, upc, plain):
    if WCS_ON[0]:
        return wcs_evaluate(cpu, upc, plain)
    return chg_evaluate(cpu, upc, plain)


def chg_evaluate(cpu, upc, plain):
    """CPU.evaluate's chgPROC readings r5 and r6 (exec_misc_read)."""
    import kl0_count as K
    x = cpu.held[upc]
    f = K.mekbn.field
    r5 = upc in R5_WORDS and 'chg_r5_jump' not in K.INJ
    misc = f(x, 'CCF') == 0x1d and 'chg_r6read_off' not in K.INJ
    if not (r5 or misc):
        return plain(cpu, upc)
    y = x
    if r5:
        hi, lo = K.mekbn._SPAN['JMPF']
        y &= ~(((1 << (hi - lo + 1)) - 1) << lo)
    if misc:
        hi, lo = K.mekbn._SPAN['CCF']
        y &= ~(((1 << (hi - lo + 1)) - 1) << lo)
    held, img = cpu.held, cpu.img
    cpu.held = cpu.img = K._Word(held, upc, y)
    try:
        c = plain(cpu, upc)
    finally:
        cpu.held, cpu.img = held, img
    c['microword'] = x
    if r5:
        c['next'] = upc + 1
    if misc:
        c['wr'] = dict(c['wr'])
        c['wr'][K.MDR2] = (0, 0)
    return c


def read_dr(cpu, upc, plain):
    """r6's DR after exec_misc_read; r8's never-written special register."""
    import kl0_count as K
    y = cpu.trace[-1][1] if cpu.trace else 0
    f = K.mekbn.field
    if f(y, 'CCF') == 0x1d and 'chg_r6read_off' not in K.INJ:
        cpu._reads.append(('dr_misc', (0, 0)))
        return (0, 0)
    name = K.PU.SREG_READ_NAMES.get(f(y, 'EM1'))
    if name is not None and name not in cpu.sreg and 'chg_r8_off' not in K.INJ:
        cpu.sreg[name] = (0, 0)
        SEEDED[name] += 1
    return plain(cpu, upc)


SEEDED = collections.Counter()


# --------------------------------------------------------------------------
def pcb(lo, n):
    return lo[LO_BASE][1] + (n << 8)


def lay_low(lock, running):
    """[5], [2b], [27], [1e], [30]'s bit 29: OURS values, laid at the
    first switch (the hardware makes the boot process: TM-100 p6)."""
    import kl0_count as K
    lo = lock.pu.mem.lo
    # the low words the held save and restore read (--census) that nothing
    # wrote: 0 (OURS); every other low word keeps the Gap on a read of
    # memory never written
    for a in LO_READ:
        lo.setdefault(a, (K.INT, 0))
    lo[LO_BASE] = (K.INT, PCB0)
    lo[LO_MAX] = (K.INT, MAXPROC)
    lo[LO_RUN] = (K.INT, running)
    lo[LO_RUNPCB] = (K.INT, pcb(lo, running))
    w = lo.get(0x30, (K.INT, 0))
    lo[0x30] = (w[0], w[1] | MADE)
    lo[0x31] = (K.INT, HEAP_OWNER)


def lay_pcb(lock, n, regs, pos):
    """A process never run: its PCB laid from the registers kl0_count gives
    a new context (Lock.enter, OURS), in the held layout (PCB_LAYOUT)."""
    import kl0_count as K
    lo = lock.pu.mem.lo
    b = pcb(lo, n)
    an, r, w = regs
    for k in range(PCB_SIZE):
        lo[b + k] = (K.INT, 0)
    lay_live_low(lo, b)
    for i in range(32):
        if i in an and not K.PU.is_stale(an[i]):
            lo[b + 0x40 + i + ('chg_pcb_offset' in K.INJ)] = an[i]
    for k, reg in ((0x60, 0x10), (0x61, 0x11), (0x62 + 4 * ('chg_r_offset' in K.INJ), 0x12), (0x63, 0x13), (0x64, 0x14), (0x65, 0x15),
                   (0x67, 0x17), (0x68, 0x18), (0x69, 0x19), (0x73, 0x1a),
                   (0x6a, 0x1e)):
        v = r.get(reg)
        if v is not None and not K.PU.is_stale(v):
            lo[b + k] = v
    # word 74: the save fills it from R0e (79ee-79ef), so a new context's
    # is its R0e (decision F6-33; Lock.enter gives R07 and R0e both {06, 0})
    for k, reg in ((0x71, 0x01), (0x74, 0x0e)):
        v = r.get(reg)
        if v is not None and not K.PU.is_stale(v):
            lo[b + k] = (K.INT, v[1] + (k == 0x74 and 'chg_pcb74_wrong' in K.INJ))
    v = w.get(0x1d)
    if v is not None and not K.PU.is_stale(v):
        lo[b + 0x6c] = v
    lo[b + 0x70] = (K.CADR, pos + ('chg_pc_off' in K.INJ))
    for k, reg in ((0xe2, 0x02), (0xe4, 0x1d), (0xe6, 0x1f)):
        v = r.get(reg)
        if v is not None and not K.PU.is_stale(v):
            lo[b + k] = (K.INT, v[1])


# --------------------------------------------------------------------------
# F6 sixteenth (decision F6-32): iniPROC (blt 97, decode entry 197, 1888 ->
# 4664) for a process's first run.  MEASURED (kl0_chg.py --ini): on a made
# PCB (word 0 bit 29) iniPROC N, Code writes PCB words 60-80, bf and e0-e7:
# the registers a new process starts with, and word 70 := {1c, Code}.  Its
# values are the KL0 boot's (0410-0430, the ones Lock.enter gives) but for
# R11 and the words Lock.enter does not set.
KERNEL_INI = [False]        # on only in kl0_count.run_simpos
INI = 0x97
INI_REGS = (0x1e, 0x1f)     # OURS: the registers the harness gives N and Code in
# PCB words that the one-low-memory rule (lay_live_low, OURS) lays after the
# held words: iniPROC's values there are overwritten, so not compared
LIVE_WORDS = frozenset([0, 1] + [k for _a, k in LO_RESTORED])
# compared by value: the hand image lays them as {00, v} (e2 e4 e6, 71 74)
BY_VALUE = frozenset((0x71, 0x74, 0xe2, 0xe4, 0xe6))


# F6 eighteenth (decision F6-34): crePROC (blt 98) makes the PCB of a process
# about to run for the first time; iniPROC then runs on the PCB it made.
CRE_REGS = (0x1d, 0x1e, 0x1f)       # OURS: the registers of N, Code, Vector
CRE_VEC = 0x000f0000                # OURS: the vector's place (no other area's)
# OURS: the vector's eight elements, the areas' sizes.  MEASURED what the held
# words take: exactly 8 elements (46fb-46fd, else code 2 at 4725), each even
# and with its half no more than 7ff1's upper half - 401 (four values tried;
# with sysinit's 10400: ffff, the most the 16-bit map word f8+i holds), or -1,
# an area with no map, which areas 2, 4 and 6 may not be (the global, local and
# trail stacks: R02, R1d, R1f); PCB words e8+i, f0+i, f8+i := 1, ffff, half
# the element, or 0, 0, -1.  The unit is not decided
CRE_AREAS = (0x800,) * 8
KERNEL_CRE = [False]                # on only in kl0_count.run_simpos


def lay_vec(lo, areas):
    import kl0_count as K
    lo[CRE_VEC] = (0x0e, len(areas))        # the size word (GVCT writes tag 0e: 0044)
    for i, v in enumerate(areas):
        lo[CRE_VEC + 1 + i] = (K.INT, v & 0xffffffff)


def cre_first(lock, n, pos):
    """The held crePROC N, Code, Vector on a PCB in the held free image; ->
    the PCB it leaves.  The registers are put back (OURS: the running
    process's own)."""
    import kl0_count as K
    pu, lo = lock.pu, lock.pu.mem.lo
    b = pcb(lo, n)
    for k in range(PCB_SIZE):
        lo[b + k] = (K.INT, 0)
    for k, v in FREE_IMAGE if 'cre_free_off' not in K.INJ else ():
        lo[b + k] = (K.INT, v)
    lay_vec(lo, CRE_AREAS)
    keep = (dict(pu.an), dict(pu.r), dict(pu.w), dict(pu.flags), list(pu.trb), dict(pu.sreg))
    vals = ((K.INT, n), (K.CODE, pos), (K.SVECT, CRE_VEC))
    word = 0
    for r, v in zip(CRE_REGS, vals):
        pu.an[r] = v
        word = word << 8 | r
    lay_wcs(pu)
    CHG_ON[0] = True
    WCS_ON[0] = 'cre_wcs_off' not in K.INJ
    upcs, ours, at = set(lock.upcs), lock.ours_words, lock.pos
    try:
        lock.cellrun(pos, (0x21, (INI + 1) << 24 | word), ours=True)
    finally:
        CHG_ON[0] = WCS_ON[0] = False
        lock.cre_upcs.update(a for a, _ in pu.trace)
        lock.upcs, lock.ours_words, lock.pos = upcs, ours, at
        pu.an, pu.r, pu.w, pu.flags, pu.trb, pu.sreg = keep
        c = lock.ctx
        c.an, c.r, c.w, c.flags, c.trb = pu.an, pu.r, pu.w, pu.flags, pu.trb
    lock.cre += 1
    lock.cre_words += len(pu.trace)
    out = [a for _u, a, _d in pu.writes if not b <= a < b + PCB_SIZE]
    if out:
        raise K.Diff('crePROC wrote outside its PCB: %x' % out[0])
    lock.cre_made += bool(lo[b][1] & MADE)
    return {k: lo[b + k] for k in range(PCB_SIZE)}


def cre_line(lock):
    """The pinned line of decision F6-34 at the boot."""
    return ('crePROC at first runs: %d, %d held words, %d distinct; the PCB made by the held words (word 0 bit 29)'
            ' %d of %d; iniPROC on it writes the same words %d of %d%s; map words e8-ef %s f0-f7 %s f8-ff %s' % (
                lock.cre, lock.cre_words, len(lock.cre_upcs), lock.cre_made, lock.cre, lock.cre_same[0],
                lock.cre_same[1], ''.join(' [%02x=%02x,%x/%02x,%x]' % ((k,) + g + h)
                                          for k, (g, h) in sorted(lock.cre_diff.items())),
                *[' '.join(sorted({'%x' % v for v in lock.cre_map[i]})) or '-' for i in range(3)]))


def ini_first(lock, n, pos):
    """A process's first run: the harness's PCB (lay_pcb, from Lock.enter's
    registers) is the oracle; the held iniPROC lays its own on a PCB that is
    only made (zeros, word 0 bit 29, the live low words), and every word it
    writes is compared with the hand image.  Words that differ keep the
    hand image's value (the model's continuation is the harness's HALT);
    the words iniPROC does not write keep the hand image's (the A
    registers and the rest: OURS).  Both counted (Lock.ini)."""
    import kl0_count as K
    pu, lo = lock.pu, lock.pu.mem.lo
    b = pcb(lo, n)
    hand = {k: lo[b + k] for k in range(PCB_SIZE)}
    # F6 eighteenth: the PCB crePROC made (its "made" bit too), else a PCB
    # that is only made by hand
    cre = cre_first(lock, n, pos) if KERNEL_CRE[0] else None
    if cre is None:
        for k in range(PCB_SIZE):
            lo[b + k] = (K.INT, 0)
    lay_live_low(lo, b)
    keep = (dict(pu.an), dict(pu.r), dict(pu.w), dict(pu.flags), list(pu.trb), dict(pu.sreg))
    pu.an[INI_REGS[0]] = (K.INT, n)
    pu.an[INI_REGS[1]] = (K.CODE, pos + ('ini_code_off' in K.INJ))
    # W1b: crePROC writes it (4702, from its area vector); iniPROC's last
    # words (467e-4680) end when its tag is 00, else write a hook {0a, R06}
    # at it.  crePROC is not run (decision F6-32's open part), so W1b is
    # seeded {00, 0}: OURS, as r8's unwritten registers
    if 'ini_w1b_off' not in K.INJ:
        pu.w[0x1b] = (K.INT, 0)
    word = (0x21, INI << 24 | INI_REGS[0] << 16 | INI_REGS[1] << 8)
    CHG_ON[0] = True
    upcs, ours, at = set(lock.upcs), lock.ours_words, lock.pos
    try:
        lock.cellrun(pos, word, ours=True)
    finally:
        CHG_ON[0] = False
        lock.ini_upcs.update(a for a, _ in pu.trace)
        lock.upcs, lock.ours_words, lock.pos = upcs, ours, at
        pu.an, pu.r, pu.w, pu.flags, pu.trb, pu.sreg = keep
        c = lock.ctx
        c.an, c.r, c.w, c.flags, c.trb = pu.an, pu.r, pu.w, pu.flags, pu.trb
    lock.ini_words += len(pu.trace)
    wrote = sorted({a - b for _u, a, _d in pu.writes if b <= a < b + PCB_SIZE})
    lock.ini += 1
    if cre is not None:
        for k in wrote:
            lock.cre_same[1] += 1
            lock.cre_same[0] += lo[b + k] == cre[k]
            if lo[b + k] != cre[k]:
                lock.cre_diff.setdefault(k, (cre[k], lo[b + k]))
        for i in range(3):
            lock.cre_map[i].update(lo[b + 0xe8 + 8 * i + j][1] for j in range(8))
        hand.update({0xe8 + k: lo[b + 0xe8 + k] for k in range(24)})     # the map words: crePROC's
    for k in wrote:
        got, h = lo[b + k], hand[k]
        if k in LIVE_WORDS:
            lock.ini_cmp['live'].add(k)
            continue
        same = got[1] == h[1] if k in BY_VALUE else got == h
        if same:
            lock.ini_cmp['equal'].add(k)
        elif h == (K.INT, 0):
            lock.ini_cmp['held only'].add(k)
        else:
            lock.ini_cmp['differ'].add(k)
            lock.ini_diff.setdefault(k, (got, h))
            lo[b + k] = h           # the hand image's (OURS, counted)
    for k in range(PCB_SIZE):
        if k not in wrote and hand[k] != (K.INT, 0) and k not in LIVE_WORDS and k < 0xe8:
            lock.ini_cmp['hand only'].add(k)
            lo[b + k] = hand[k]
    lay_live_low(lo, b)


def ini_line(lock):
    """The pinned line of decision F6-32."""
    c = lock.ini_cmp

    def ks(name):
        return '%d (%s)' % (len(c[name]), ' '.join('%02x' % k for k in sorted(c[name])))
    return ('iniPROC at first runs: %d, %d held words, %d distinct; PCB words it writes equal to the hand '
            'image %s, differ %s [%s], held only %s, live low words %d; laid by hand still %s' % (
                lock.ini, lock.ini_words, len(lock.ini_upcs), ks('equal'), ks('differ'),
                ' '.join('%02x={%02x,%x}/{%02x,%x}' % ((k,) + g + h) for k, (g, h) in sorted(lock.ini_diff.items())),
                ks('held only'), len(c['live']), ks('hand only')))


def lay_live_low(lo, b):
    """Low memory is one, as kl0_count's (Lock.switch keeps it across a
    switch): the PCB the restore reads gets the live low words it loads
    (LO_RESTORED; OURS), word 0 with bit 29 ("made"), word 1 HEAP_OWNER.
    [32] is the heap's free words (nwOBJ 23a2-23a3): without this a resumed
    process went on with the count it had when it left (MEASURED before the
    fix: the 4th and 6th switches put [32] back by 105 and 72 words)."""
    import kl0_count as K
    for a, k in LO_RESTORED:
        if a == HEAPFREE_LO and 'chg_low_unlaid' in K.INJ:
            continue                # injection: [32] not laid
        v = lo.get(a, (K.INT, 0))
        lo[b + k] = (K.INT, v[1]) if a == 0x10 else v
    lo[b] = (lo[b][0], lo[b][1] & ~MADE if 'chg_made_off' in K.INJ else lo[b][1] | MADE)
    lo[b + 1] = (K.INT, HEAP_OWNER)


def seed_out(lock):
    """What the held save reads that the running context never set: A
    registers and registers read as 0 (OURS); the names are kept so the
    context's own registers are put back unset when it runs again."""
    import kl0_count as K
    pu = lock.pu
    unset = []
    for i in range(32):
        if i not in pu.an or K.PU.is_stale(pu.an[i]):
            unset.append(('A', i))
            pu.an[i] = (K.INT, 0)
    for n in range(32):
        if K.PU.is_stale(pu.r.get(n, K.STALE)) and n not in (3, 6):
            unset.append(('R', n))
            pu.r[n] = (K.INT, 0)
    for k in R2_CONDS:
        pu.flags.setdefault(RCOND[k], False)
    for name in SREG_SEEDS:
        if name not in pu.sreg and 'chg_r8_off' not in K.INJ:
            pu.sreg[name] = (K.INT, 0)
            SEEDED[name] += 1
    return unset


def _with_heap(r, live):
    r = dict(r)
    for n in (0x1b, 0x1c):
        if n in live:
            r[n] = live[n]
    return r


def snapshot(pu):
    return dict(pu.an), dict(pu.r), dict(pu.w), dict(pu.flags), list(pu.trb)


def run_cell(lock, pos, n, word=None):
    """The held chgPROC: the compiled cell WORD at POS (a blt 99 of the
    kernel's dispatcher, its operand in the register it names), or else a
    cell of OURS with N in OPREG."""
    import kl0_count as K
    pu = lock.pu
    if word is None:
        pu.an[OPREG] = (K.INT, n)
        reg = OPREG - ('chg_opreg' in K.INJ)
        word = (0x21, OP << 24 | reg << 16)
    CHG_ON[0] = True
    upcs, ours = set(lock.upcs), lock.ours_words
    try:
        nxt = lock.cellrun(pos, word, ours=True)
    finally:
        CHG_ON[0] = False
        # counted apart from the boot's own words (the SIMPOS line)
        lock.chg_upcs.update(a for a, _ in pu.trace)
        lock.upcs, lock.ours_words = upcs, ours
    lock.chg_words += len(pu.trace)
    return nxt


def switch(lock, m, at, cell=None):
    """The model switched processes at a combined-method step (kl0.py's
    dispatcher, Python): the PU runs the held chgPROC at the step's last
    cell, from the running process's PCB to the next one's.  What the held
    restore loads must equal the registers the context had (or, for a
    process never run, the ones Lock.enter gives); the registers it does not
    load are put back from the context (OURS, counted)."""
    import kl0_count as K
    pu, lo = lock.pu, lock.pu.mem.lo
    leaving, nxt, first = lock.chg_pending
    lock.chg_pending = None
    if m.running_process() is not nxt:
        raise K.Diff('change_process: kl0.py runs %r, its dispatcher chose %r' % (m.running_process(), nxt))
    n_in = context_number(m, nxt)
    out = lock.ctx
    if not lock.chg:
        lay_low(lock, context_number(m, leaving))
    # the incoming context, and what it must get back
    inc = next((c for c in lock.ctxs if c.trail is m.trail), None)
    if inc is None:
        lock.enter(m)               # a process never run: Lock.enter's registers (OURS)
        inc = lock.ctx
        want = snapshot(pu) + (lock.pos,)
        lock.switch(out)
        lay_pcb(lock, n_in, want[:3], want[5])
        if KERNEL_INI[0]:
            ini_first(lock, n_in, want[5])
    else:
        want = (inc.an, inc.r, inc.w, inc.flags, inc.trb, inc.pos)
        if getattr(inc, 'chg_n', None) != n_in:
            raise K.Diff('change_process: %r is context %d, its PCB was written as %s'
                         % (nxt, n_in, getattr(inc, 'chg_n', None)))
    # the running context: its registers kept as they are, the save's reads seeded
    keep = snapshot(pu)
    n_out = lo[LO_RUN][1]
    # one heap (Lock.switch's rule): the incoming context goes on from the live top
    want = (want[0], _with_heap(want[1], pu.r), want[2], want[3], want[4], want[5])
    # a blt 99 cell of the kernel's dispatcher runs at its own address (the
    # saved address the next cell's); a Syn step's at its last cell (the
    # saved address the next step's)
    pos = at if cell is not None else at + K.OP_CELLS - 1
    opreg = cell[3] >> 16 & 255 if cell is not None else OPREG
    word = lo.get(at) if cell is not None else None
    if cell is not None:
        lock.chg_cells += 1
        if 'chg_operand_wrong' in K.INJ:
            pu.an[opreg] = (K.INT, n_in + 1)     # injection: the PU's operand not kl0.py's
        if pu.an.get(opreg) != (K.INT, n_in):
            raise K.Diff('change_process: the PU\'s A%02x is %s, kl0.py went to context %d'
                         % (opreg, pu.an.get(opreg), n_in))
    seed_out(lock)
    # the heap: one, as kl0.py's (OURS): the cell the restore exchanges R1c
    # through holds the heap's top
    b = pcb(lo, n_in)
    lay_live_low(lo, b)
    if 'chg_heap_unlaid' not in K.INJ:
        lo[lo[LO_BASE][1] + lo[b + 1][1] + 0xe0] = pu.r[0x1c]
    low = {a: lo.get(a) for a, _k in LO_RESTORED}
    lock.chg += 1
    nxt_pos = run_cell(lock, pos, n_in, word)
    if 'chg_save74_wrong' in K.INJ:
        lo[pcb(lo, n_out) + 0x74] = (K.INT, 0x55)   # injection: the save's R0e word overwritten
    # the leaving context keeps its own registers (the oracle when it runs again)
    out.an, out.r, out.w, out.flags, out.trb = keep
    out.pos, out.chg_n = pos + 1, n_out
    # compare what the held restore loaded with the incoming context's own
    an, r, w = dict(pu.an), dict(pu.r), dict(pu.w)
    bad = []
    # decision F6-33 (owner question 6 of the fifteenth milestone): R07 :=
    # PCB word 74, which the held save fills from R0e, is the held rule
    # (INFERENCE); R07 is compared, by value (7ab9 zeroes the tag), with
    # the R0e the incoming context had when it was saved (a new context:
    # Lock.enter's R0e; one never set: 0, as seed_out gives the save)
    v = want[1].get(0x0e)
    r0e = 0 if v is None or K.PU.is_stale(v) else v[1]
    got = r.get(0x07)
    lock.chg_r07.append((first, got and got[1], r0e))
    if got is None or got[1] != r0e:
        bad.append('R07 %s, the context\'s saved R0e is %x' % (got, r0e))
    for i in range(32):
        v = want[0].get(i)
        if v is not None and not K.PU.is_stale(v) and (cell is not None or i != OPREG) and an.get(i) != v:
            bad.append('A%02x %s, the context has %s' % (i, an.get(i), v))
    for n in RESTORED_R:
        v = want[1].get(n)
        if v is None or K.PU.is_stale(v):
            continue
        got = r.get(n)
        same = got is not None and (got[1] == v[1] if n in TAG_ZEROED else got == v)
        if not same:
            bad.append('R%02x %s, the context has %s' % (n, got, v))
    for n in RESTORED_W:
        v = want[2].get(n)
        if v is not None and not K.PU.is_stale(v) and w.get(n) != v:
            bad.append('W%02x %s, the context has %s' % (n, w.get(n), v))
    for a, _k in LO_RESTORED:
        v, got = low[a], lo.get(a)
        if v is not None and (got is None or (got[1] != v[1] if a == 0x10 else got != v)):
            bad.append('low [%02x] %s, it was %s' % (a, got, v))
    if bad:
        raise K.Diff('change_process to context %d: the held restore loaded %s' % (n_in, '; '.join(bad[:4])))
    # the registers the held words do not load, and the tags 7b7b / 79ef zero:
    # the context's own (OURS, counted)
    new_an = {}
    for i in range(32):
        if i in want[0]:
            new_an[i] = want[0][i] if (i == OPREG and cell is None) else an[i]
    new_r = dict(want[1])
    new_r[4] = r[4]                 # R04: the address, compared below
    for n in HELD_KEPT_R:
        new_r[n] = r[n]
    for n in RESTORED_R:
        if n in want[1] and not K.PU.is_stale(want[1][n]) and n not in TAG_ZEROED:
            new_r[n] = r[n]
    new_w = dict(want[2])
    for n in RESTORED_W:
        if n in want[2] and not K.PU.is_stale(want[2][n]):
            new_w[n] = w[n]
    lock.chg_kept += sum(1 for n in want[1] if n not in RESTORED_R) + sum(1 for n in want[2] if n not in RESTORED_W)
    regs = K.Regs()
    regs.update(new_an)
    inc.an, inc.r, inc.w, inc.flags, inc.trb = regs, new_r, new_w, dict(want[3]), list(want[4])
    inc.chg_n = n_in
    lock.ctx = inc
    pu.mem.hi = inc.hi
    pu.an, pu.r, pu.w, pu.flags, pu.trb = inc.an, inc.r, inc.w, inc.flags, inc.trb
    if nxt_pos != want[5] or nxt_pos != lock.addr(m.pc):
        raise K.Diff('change_process to context %d: the held words go on at %x, the context at %s, the model at %s'
                     % (n_in, nxt_pos, want[5] and '%x' % want[5], lock.show(lock.addr(m.pc))))
    lock.pos = nxt_pos


def r07_line(lock):
    """The pinned line of decision F6-33: R07 against the saved R0e, the
    first runs and the resumes apart (crePROC moves only the first runs)."""
    def part(xs):
        return '%d of %d (%s)' % (sum(g == e for _f, g, e in xs), len(xs),
                                  ' '.join('%x' % g if g == e else '%s/%x' % (g, e) for _f, g, e in xs))
    rs = lock.chg_r07
    return 'process switches: R07 equals the saved R0e at resumes %s, at first runs %s' % (
        part([x for x in rs if not x[0]]), part([x for x in rs if x[0]]))


def context_number(m, proc):
    """The process's hardware context number: Process!context!number
    (context.esp, the printed create/2's Context_number)."""
    import kl0_count as K
    c = m.get_slot(proc, 'context')
    n = m.get_slot(c, 'number') if isinstance(c, K.Instance) else None
    if not isinstance(n, int):
        raise K.Gap('change_process: %r has no context number (%r)' % (proc, c))
    return n


# --------------------------------------------------------------------------
# --census: chgPROC once on a scratch PU, from process 2 (PCB at 100200) to
# process 5 (100500, every word a marker 60000 + offset)
def scratch():
    """A scratch PU, as the census's (process 2 running, PCB at 100200)."""
    import kl0_count as K
    lock = K.Lock()
    K.install_rules()
    install()
    K.K0.UNIFY_WRITE_WORDS = K.uw_words()
    c = K.Ctx([])
    lock.ctxs.append(c)
    lock.switch(c)
    pu = lock.pu
    pu.r.update({1: (K.REF, K.GSTK), 2: (K.REF, K.GSTK), 4: (K.CADR, 0), 7: (K.REF, 0x5307), 0x0e: (K.REF, 0x530e),
                 6: (0, 0), 0x10: (K.REF, K.LSTK + 12), 0x11: (K.CADR, K.HALT), 0x12: (K.REF, K.LSTK),
                 0x13: (K.REF, K.GSTK), 0x14: (0x34, 1), 0x1d: (K.REF, K.LSTK + 12), 0x1f: (K.REF, K.TRAIL),
                 0x1c: (K.REF, K.HEAP0 + 0x123), 0x1b: (K.REF, 0)})
    pu.w[0x1f] = (K.INT, K.W1F)
    pu.flags.update({'COL': False, 'SUSPF': True, 'PMPF': False, 'WMODE': False, 'exsw00': False,
                     'sw00': False, 'sw01': False, 'sw02': False, 'CGCF': False, 'interrupt': False, 'ASAVE': ()})
    pu.flags.update({RCOND[k]: False for k in R2_CONDS})
    lo = pu.mem.lo
    for a in range(0x100):
        lo[a] = (K.INT, 0)
    lo[K.HEAPFREE] = (K.INT, 0x1000000)
    lo[LO_BASE], lo[LO_MAX], lo[LO_RUN], lo[LO_RUNPCB] = (K.INT, 0x100000), (K.INT, 0x3f), (K.INT, 2), (K.INT, 0x100200)
    for o in range(PCB_SIZE):
        lo[0x100500 + o] = (K.INT, 0x60000 + o)
    lo[0x100500], lo[0x100501] = (K.INT, MADE), (K.INT, 0)
    lo[0x1000e0] = (K.REF, K.HEAP0)
    for n in range(32):
        if K.PU.is_stale(pu.r.get(n, K.STALE)):
            pu.r[n] = (K.INT, 0x5200 + n)
        if K.PU.is_stale(pu.w.get(n, K.STALE)):
            pu.w[n] = (K.INT, 0x5700 + n)
    for n in range(32):
        pu.an[n] = (K.INT, 0x5a00 + n)
    for i, name in enumerate(SREG_SEEDS):
        pu.sreg[name] = (K.INT, 0x5b00 + i)
    pu.sreg['wcs2'] = (K.INT, 0x5b00 + len(SREG_SEEDS))
    return lock


def census():
    import kl0_count as K
    lock = scratch()
    pos = 0x24000100
    lock.chg_words = 0
    why = None
    try:
        nxt = run_cell(lock, pos, 5)
    except (K.Gap, K.Diff, K.PU.Unmodelled) as e:
        nxt, why = None, '%s: %s' % (type(e).__name__, e)
    return lock, nxt, why


# --ini: iniPROC and crePROC once each on the scratch PU (F6 sixteenth)
FREE_IMAGE = tuple((k, 0) for k in range(0xe8, 0xf8)) + tuple((k, 0xffffffff) for k in range(0xf8, 0x100))
CRE_CODE = 0x24000040


def ini_cell(op, regs, vals, pcb_words, areas=None, var=None):
    """One blt 97 / 98 cell on the scratch PU, PCB 5 laid from PCB_WORDS
    (the rest 0); -> (lock, the next address or None, why, PCB 5's writes)."""
    import kl0_count as K
    lock = scratch()
    pu, lo = lock.pu, lock.pu.mem.lo
    for o in range(PCB_SIZE):
        lo[0x100500 + o] = (K.INT, 0)
    for k, v in pcb_words:
        lo[0x100500 + k] = (K.INT, v)
    pu.w[0x1b] = (K.INT, 0)         # as the boot's iniPROC cell (ini_first)
    if op == INI + 1:
        # F6 eighteenth: crePROC with the WCS as data (VAR: word 7ff1 instead
        # of sysinit's), its vector of AREAS laid
        lay_wcs(pu)
        if var is not None:
            pu.wcs[WCS_VAR] = var
        if areas is not None:
            lay_vec(lo, areas)
    word = op << 24
    for i, (r, v) in enumerate(zip(regs, vals)):
        pu.an[r] = v
        word |= r << (16 - 8 * i)
    CHG_ON[0] = True
    WCS_ON[0] = op == INI + 1 and 'cre_wcs_off' not in K.INJ
    why = nxt = None
    try:
        nxt = lock.cellrun(0x24000100, (0x21, word), ours=True)
    except (K.Gap, K.Diff, K.PU.Unmodelled) as e:
        why = '%s: %s' % (type(e).__name__, e)
    finally:
        CHG_ON[0] = WCS_ON[0] = False
    w = {a - 0x100500: d for _u, a, d in pu.writes if 0x100500 <= a < 0x100600}
    return lock, nxt, why, w


def wcs_round_trip():
    """chgPROC 5 from 2, then 2 from 5, on the scratch PU with the WCS as
    data (r5's eight reads as reads of WCS 7fe8-7fef)."""
    import kl0_count as K
    lock = scratch()
    pu, lo = lock.pu, lock.pu.mem.lo
    for o in range(24):
        lo[0x1005e8 + o] = (K.INT, 0x6b00 + o)      # markers of 16 bits
    lock.chg_words = 0
    WCS_ON[0] = 'cre_wcs_off' not in K.INJ
    why = None
    try:
        run_cell(lock, 0x24000100, 5)
        got = ' '.join('%04x' % (pu.wcs.get(0x7fe8, 0) >> b & 0xffff) for b in (32, 16, 0))
        lo[0x100200] = (K.INT, lo[0x100200][1] | MADE)
        for o in range(PCB_SIZE):
            lo.setdefault(0x100200 + o, (K.INT, 0))
        for o in range(24):
            lo[0x1005e8 + o] = (K.INT, 0)
        run_cell(lock, 0x24000100, 2)
    except (K.Gap, K.Diff, K.PU.Unmodelled) as e:
        why = '%s: %s' % (type(e).__name__, e)
    finally:
        WCS_ON[0] = False
    if why:
        return 'chgPROC with the WCS as data: ' + why
    back = [lo[0x1005e8 + o][1] for o in range(8)]
    return 'chgPROC with the WCS as data: the restore writes %d words, 7fe8 parts 2 1 0 := %s (PCB e8 f0 f8); the' \
        ' next save writes e8-ef back %d of 8' % (
            sum(0x7fe8 <= a <= 0x7fef for a in pu.wcs), got, sum(v == 0x6b00 + o for o, v in enumerate(back)))


def ini_census_lines():
    import kl0_count as K
    out = []
    # iniPROC 5, Code on a made PCB (word 0 bit 29), W1b {00, 0} as the boot's
    lock, nxt, why, w = ini_cell(INI, (1, 2), ((K.INT, 5), (K.CODE, CRE_CODE)), ((0, MADE),))
    t = lock.pu.trace
    out.append('iniPROC 5 on a made PCB: %s; %d microcycles, %d distinct words; writes %s' % (
        why or 'goes on at %x' % nxt, len(t), len({a for a, _ in t}),
        ' '.join('%02x={%02x,%x}' % ((k,) + w[k]) for k in sorted(w) if w[k] != (0, 0)) +
        '; %d words 0' % sum(1 for k in w if w[k] == (0, 0))))
    # crePROC 5, Code, Vector on a PCB in the held free image (4714-471c:
    # e8-f7 0, f8-ff ffffffff), not made.  F6 eighteenth: past 4642
    INT5, CODE, VEC = (K.INT, 5), (K.CODE, CRE_CODE), (K.SVECT, CRE_VEC)
    mixed = (0xffffffff, 0, 0x100, 2, 0x800, 0xffffffff, 0x1000, 0x1fffe)
    over = (0x20000,) + mixed[1:]
    iw = w
    lock, nxt, why, w = ini_cell(INI + 1, (1, 2, 3), (INT5, CODE, VEC), FREE_IMAGE, mixed)
    t = lock.pu.trace
    same = [k for k in iw if w.get(k) == iw[k]]
    out.append('crePROC 5 on a free PCB: %s; %d microcycles, %d distinct words, last %s; WCS words read %s; iniPROC\'s'
               ' words %d of %d; other words %s; areas %s: e8-ef %s, f0-f7 %s, f8-ff %s' % (
                   why or 'goes on at %x' % nxt, len(t), len({a for a, _ in t}),
                   ' '.join('%x' % a for a, _ in t[-4:]) or '-',
                   ' '.join('%x' % a for a in sorted(set(getattr(lock.pu, 'wcs_read', ())))) or '-', len(same), len(iw),
                   ' '.join('%02x={%02x,%x}' % ((k,) + w[k]) for k in sorted(w) if k not in iw and k < 0xe8 and w[k] != (0, 0)),
                   ' '.join('%x' % v for v in mixed),
                   *[' '.join('%x' % w.get(b + i, (0, 0xdead))[1] for i in range(8)) for b in (0xe8, 0xf0, 0xf8)]))
    # the variable: sysinit's for four memory sizes, and crePROC on the image's filler
    try:
        var = ' '.join('%x pages %016x' % (p, sysinit_var(p)) for p in (0x40, 0x41, 0x1000, 0x4000))
    except (K.Gap, K.PU.Unmodelled) as e:
        var = '%s: %s' % (type(e).__name__, e)
    lim = []
    for v in (None, lock.pu.held_wcs[WCS_VAR]):
        n2, why2 = ini_cell(INI + 1, (1, 2, 3), (INT5, CODE, VEC), FREE_IMAGE, over, var=v)[1:3]
        lim.append('taken' if n2 else 'refused' if '682c' in why2 else why2)
    out.append('WCS 7ff1 by the held sysinit 5092-509c: %s; an area of 20000: %s, with the image\'s filler %s'
               % (var, lim[0], lim[1]))
    # chgPROC again with the WCS as data: what the restore loads from e8-ff,
    # the next save writes back
    out.append(wcs_round_trip())
    # the arms: a non-integer N (the |4 entries), a made PCB, a PCB not free
    arms = []
    even = (0x10,) * 8
    for name, op, pw, n, areas in (('97 N atom', INI, ((0, MADE),), (K.ATOM, 5), None),
                            ('98 N atom', INI + 1, FREE_IMAGE, (K.ATOM, 5), even),
                            ('97 not made', INI, (), (K.INT, 5), None),
                            ('98 made', INI + 1, FREE_IMAGE + ((0, MADE),), (K.INT, 5), even),
                            ('98 f9 not free', INI + 1, FREE_IMAGE[:-7] + ((0xf9, 0),) + FREE_IMAGE[-6:], (K.INT, 5), even),
                            ('98 7 areas', INI + 1, FREE_IMAGE, (K.INT, 5), even[:7]),
                            ('98 9 areas', INI + 1, FREE_IMAGE, (K.INT, 5), even + (0x10,)),
                            ('98 an odd area', INI + 1, FREE_IMAGE, (K.INT, 5), (0x11,) + even[1:]),
                            ('98 area 2 -1', INI + 1, FREE_IMAGE, (K.INT, 5), even[:2] + (0xffffffff,) + even[3:])):
        lock, nxt, why, w = ini_cell(op, (1, 2, 3), (n, CODE, VEC), pw, areas)
        wr = {}
        for cy in lock.pu.cycles:
            wr.update(cy['reg_writes'])
        arms.append('%s: %s at %x, W10 %x W11 %x' % (
            name, 'exception' if why and '682c' in why else why or 'ends',
            lock.pu.trace[-1][0] if lock.pu.trace else 0,
            wr.get(('W', 0x10), (0, 0))[1], wr.get(('W', 0x11), (0, 0))[1]))
    none = [i for i in range(8) if ini_cell(INI + 1, (1, 2, 3), (INT5, CODE, VEC), FREE_IMAGE,
                                            even[:i] + (0xffffffff,) + even[i + 1:])[1] is not None]
    out.append('arms: ' + '; '.join(arms) + '; 98 -1 taken for areas ' + ' '.join('%d' % i for i in none))
    return out


def name_of(v):
    t, x = v
    for base, nm in ((0x5200, 'R'), (0x5700, 'W'), (0x5a00, 'A')):
        if base <= x < base + 32:
            return '%s%02x' % (nm, x - base)
    if 0x5300 <= x < 0x5320:
        return 'R%02x' % (x - 0x5300)
    if 0x5b00 <= x < 0x5b00 + len(SREG_SEEDS):
        return SREG_SEEDS[x - 0x5b00]
    if x == 0x5b00 + len(SREG_SEEDS):
        return 'wcs2'
    return '{%02x,%x}' % v


def census_lines():
    import kl0_count as K
    lock, nxt, why = census()
    pu = lock.pu
    out = []
    cyc = pu.cycles
    out.append('chgPROC 5 from 2: %s; %d microcycles, %d distinct words' % (
        why or 'goes on at %x' % nxt, len(cyc), len({c['micro_pc'] for c in cyc})))
    save = {}
    for u, a, d in pu.writes:
        if 0x100200 <= a < 0x100300:
            save[a - 0x100200] = name_of(d)
    out.append('save: ' + ' '.join('%02x=%s' % kv for kv in sorted(save.items())))
    rest = []
    for f, st in (('A', pu.an), ('R', pu.r), ('W', pu.w)):
        for n, v in sorted(st.items()):
            if isinstance(v, tuple) and 0x60000 <= v[1] < 0x60100:
                rest.append('%s%02x=%02x%s' % (f, n, v[1] - 0x60000, '' if v[0] == 0 else '/%02x' % v[0]))
    for a in range(0x100):
        v = lo_get(pu, a)
        if isinstance(v, tuple) and 0x60000 <= v[1] < 0x60100:
            rest.append('[%02x]=%02x%s' % (a, v[1] - 0x60000, '' if v[0] == 0 else '/%02x' % v[0]))
    for nm, v in sorted(pu.sreg.items()):
        if isinstance(v, tuple) and 0x60000 <= v[1] < 0x60100:
            rest.append('%s=%02x' % (nm, v[1] - 0x60000))
    out.append('restore: ' + ' '.join(rest))
    lw = sorted({a for _u, a, _d in pu.writes if a < 0x100})
    out.append('low memory written: ' + ' '.join('%02x' % a for a in lw) +
               '; [27]=%x [1e]=%x R1c=%s cell=%s; trail buffer %d' % (
                   pu.mem.lo[0x27][1], pu.mem.lo[0x1e][1], name_of(pu.r[0x1c]),
                   name_of(pu.mem.lo.get(0x1000e3, (0, 0))), len(pu.trb)))
    return out


def lo_get(pu, a):
    return pu.mem.lo.get(a)


# kl0_count --check pins these after its own (kl0_count.PINS)
CENSUS_PINS = [
    'chgPROC 5 from 2: goes on at 60070; 976 microcycles, 304 distinct words',
    'save: 00={00,0} 01={00,0} 02={00,1000000} 03={00,0} 04={00,0} 05={00,0} 06={00,0} 07={00,0} 40=A00 41=A01 42=A02 43=A03 44=A04 45=A05 46=A06 47=A07 48=A08 49=A09 4a=A0a 4b=A0b 4c=A0c 4d=A0d 4e=A0e 4f=A0f 50=A10 51=A11 52=A12 53=A13 54=A14 55=A15 56=A16 57=A17 58=A18 59=A19 5a=A1a 5b=A1b 5c=A1c 5d=A1d 5e=A1e 5f={00,5} 60={06,c000000c} 61={1c,30000000} 62={06,c0000000} 63={06,a0000020} 64={34,1} 65=R15 67=R17 68=R18 69=R19 6a=R1e 6c={00,0} 6f={00,0} 70={1c,24000101} 71={00,a0000020} 73=R1a 74=R0e 75={00,0} 76={00,0} 77={00,0} 78={00,0} 79={00,0} 7a={00,0} 7b={00,0} 7c=sw 7d=istr 7e=bpr 7f=alf_cc bf={00,0} e0={00,0} e2={06,a0000020} e4={06,c000000c} e6={06,e0000000} e8=wcs2 e9=wcs2 ea=wcs2 eb=wcs2 ec=wcs2 ed=wcs2 ee=wcs2 ef=wcs2',
    'restore: A00=40 A01=41 A02=42 A03=43 A04=44 A05=45 A06=46 A07=47 A08=48 A09=49 A0a=4a A0b=4b A0c=4c A0d=4d A0e=4e A0f=4f A10=50 A11=51 A12=52 A13=53 A14=54 A15=55 A16=56 A17=57 A18=58 A19=59 A1a=5a A1b=5b A1c=5c A1d=5d A1e=5e A1f=5f R01=71 R02=e2/06 R03=72 R04=70/1c R07=74 R10=60 R11=61 R12=62 R13=63 R14=64 R15=65 R17=67 R18=68 R19=69 R1a=73 R1d=e4/06 R1f=e6/06 W1d=6c [10]=e0/06 [11]=76 [12]=77 [13]=78 [14]=79 [15]=7a [16]=7b [32]=02 [33]=03 [34]=04 [35]=05 [36]=06 [37]=07 jr=af sreg08=7f sreg09=7c sreg22=7d wcs0=ff wcs1=f7 wcs2=ef',
    'low memory written: 08 0a 10 11 12 13 14 15 16 18 1c 1e 27 30 31 32 33 34 35 36 37 38 39 40 41 42 43 44 45 46 47; [27]=5 [1e]=100500 R1c={06,3c000000} cell={06,3c000123}; trail buffer 1',
]


# kl0_count --check pins these after CENSUS_PINS (F6 sixteenth; crePROC past 4642,
# the 7ff1, round-trip lines and four arms: F6 eighteenth)
INI_PINS = [
    'iniPROC 5 on a made PCB: goes on at 24000101; 95 microcycles, 74 distinct words; writes 60={06,c000000c} 61={1c,400} 62={06,c0000000} 63={06,a0000020} 64={34,1} 67={06,e0000000} 70={1c,24000040} 7c={00,10} e0={06,80000000} e1={06,90000000} e2={06,a0000020} e3={06,b0000000} e4={06,c000000c} e5={06,d0000000} e6={06,e0000000} e7={06,f0000000}; 26 words 0',
    "crePROC 5 on a free PCB: goes on at 24000101; 638 microcycles, 164 distinct words, last 465b 465c 465d 465e; WCS words read 7ff0 7ff1; iniPROC's words 42 of 42; other words 00={00,20000000} 01={00,2} 02={00,3ffffff}; areas ffffffff 0 100 2 800 ffffffff 1000 1fffe: e8-ef 0 1 1 1 1 0 1 1, f0-f7 0 ffff ffff ffff ffff 0 ffff ffff, f8-ff ffffffff 0 80 1 400 ffffffff 800 ffff",
    "WCS 7ff1 by the held sysinit 5092-509c: 40 pages 000403ff00010000 41 pages 0001040000011000 1000 pages 0001040000400000 4000 pages 0001040001000000; an area of 20000: refused, with the image's filler taken",
    'chgPROC with the WCS as data: the restore writes 8 words, 7fe8 parts 2 1 0 := 6b00 6b08 6b10 (PCB e8 f0 f8); the next save writes e8-ef back 8 of 8',
    'arms: 97 N atom: exception at 188f, W10 2 W11 1; 98 N atom: exception at 188f, W10 2 W11 1; 97 not made: exception at 4725, W10 18 W11 0; 98 made: exception at 4639, W10 2 W11 1; 98 f9 not free: exception at 4639, W10 2 W11 1; 98 7 areas: exception at 4725, W10 2 W11 3; 98 9 areas: exception at 4725, W10 2 W11 3; 98 an odd area: exception at 4725, W10 2 W11 3; 98 area 2 -1: exception at 4725, W10 2 W11 3; 98 -1 taken for areas 0 1 3 5 7',
]


def main(argv):
    if argv[:1] == ['--census']:
        for x in census_lines():
            print(x)
        return 0
    if argv[:1] == ['--ini']:
        for x in ini_census_lines():
            print(x)
        return 0
    print(__doc__.strip())
    return 2


if __name__ == '__main__':
    import kl0_chg       # one module: kl0_count imports it too
    sys.exit(kl0_chg.main(sys.argv[1:]))
