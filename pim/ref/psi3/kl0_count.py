#!/usr/bin/env python3
"""The counted run (F6 twelfth milestone): whole KL0 methods on the held
PSI-III microcode (syspsi), instruction by instruction beside psi/kl0.py.

kl0_check.py runs ONE instruction at a time from a projected state.  Here
the PU keeps its registers, its stacks and its memory from instruction to
instruction (the PSI analogue of ref/pu/f4_count.py): the held control
words build the frames, the choice points and the trail, and the next
instruction is the one the held words leave in R04.

    python3 ref/psi3/kl0_count.py --check         the pins (in run_tests.sh, ~15 s)
    python3 ref/psi3/kl0_count.py --held [TEXT]   the held census's methods (with TEXT in
                                                  their name), call to return
    python3 ref/psi3/kl0_count.py --simpos [N]    our recreated SIMPOS's boot (at most
                                                  N instructions) [--ahead: go on past a gap]
    python3 ref/psi3/kl0_count.py --inject [NAME ...]    the injections, observed (~5 min)

WHAT IS COMPARED, after each instruction (a difference stops the run with
the class, the cell and the micro-addresses):
- the next instruction's address (the PU's against the model's pc);
- every argument register both sides hold, every environment cell the
  instruction wrote, each structure element as it is consumed;
- every variable the model bound or unbound (the trail's entries), and
  every word the PU wrote into a cell that stands for a model variable;
- the environment register R10 and the choice-point register R12 against
  the frames the same held words built for the model's environment and its
  youngest choice point.
Frames, continuations, the trail's and the choice points' contents have no
counterpart in the model (it keeps Python objects): they are checked by
where a return or a failure goes, not word by word.

WHAT IS STOOD IN (OURS, counted apart)
- the S stage (sstage): what the machine's set-up stage leaves in the MAR /
  MDR registers, by the decode entry's nano fields; see S_RULES;
- addresses of code, pool constants, class and instance objects (lo
  memory); the layouts are the ones the held routines read (dispatch
  03a0-03ba, slot access 10b0-10d4), their contents are the loader's;
- the trail buffer (TRB): the cells unify_write wrote, newest first;
- what psi/kl0.py runs as Python: its SIMPOS models, process switches, new
  objects.  They act for both sides and are counted, and their effects are
  written into the PU's memory (sync);
- a combined method's code (psi/kl0.py's Syn): run on the PU as KL0 cells
  of OURS, counted apart.
This is our recreated SIMPOS on the held PSI-III microcode, not ICOT's.
"""
import collections
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kl0_pu as K0      # noqa: E402
import mekbn             # noqa: E402
import pu as PU          # noqa: E402
import sysidat           # noqa: E402
PIM = K0.PIM
sys.path.insert(0, os.path.join(PIM, 'psi'))
# kl0's own collector (psi/psigc.py, 2026-12-27) stays out of the lockstep:
# it takes entries off the trail that the held words' trail still has
os.environ['PSI_GC'] = 'off'
import kl0               # noqa: E402
# kl0_chg imports this module by name: run as a script, it is __main__, and
# a second copy would have its own INJ and exception classes
sys.modules.setdefault('kl0_count', sys.modules[__name__])
import kl0_chg           # noqa: E402

MAR1, MAR2, MDR1, MDR2, XR = mekbn.MAR1, mekbn.MAR2, mekbn.MDR1, mekbn.MDR2, mekbn.XR
M32 = 0xffffffff
STALE = PU.STALE
Var, Atom, Cons, Vec, Flt, Str = kl0.Var, kl0.Atom, kl0.Cons, kl0.Vec, kl0.Flt, kl0.Str
Instance, ClassRef, Barrier, Syn, deref = kl0.Instance, kl0.ClassRef, kl0.Barrier, kl0.Syn, kl0.deref

# KL0 tags (docs/simpos/layers/KL0.md 2, kl0_tag; object 0d, vectors 11-16
# and 17 / 18, code 1c: read from the held words that stamp or test them)
INT, ATOM, LIST, STRG, GUNDF, LUNDF, REF, FLT, LOC, OBJ, SVECT, HVECT, HEAD, CODE, CADR = (
    0, 1, 2, 3, 4, 5, 6, 0xa, 0xb, 0xd, 0x17, 0x18, 0xe, 0xc, 0x1c)

# The areas (HELD: the KL0 boot words 0410-0430, read not run): W1f :=
# 20000000 (below it the slot words 1371-137b read physical memory), R02 =
# R13 := a0000020 (the global stack), R12 := c0000000, R1d := c000000c, R1f
# := e0000000, R14 := {34, 1}.  Addresses from 80000000 up are the running
# process's own (INFERENCE: one set of constants, every process starts so).
W1F = 0x20000000
GSTK, LSTK, TRAIL, HI = 0xa0000020, 0xc0000000, 0xe0000000, 0x80000000
# lo memory, OURS places: code, our combined methods' code, objects, terms the model makes
CODE0, STUB0, OBJ0, HOST0, HEAP0 = 0x24000000, 0x30000000, 0x34000000, 0x38000000, 0x3c000000
TEMPLATE = 0x1e             # an instance template's element 0 (nwOBJ 2397; Lock.infovec)
FROZEN = 0x1d               # what blt 3e gives for a list or a stack vector (Lock.same_frozen)
HEAPFREE = 0x32
HALT, FAILED = STUB0, STUB0 + 8
OP_CELLS = 64           # cells per combined-method step
BASE_ALT = FAILED


class Diff(Exception):
    """The PU and the model disagree."""


class Gap(Exception):
    """The PU cannot run the instruction (no form, or a word not modelled)."""


class Mem(object):
    """Memory: lo shared by every process, hi (80000000 up) the context's."""
    __slots__ = ('lo', 'hi', 'undo')

    def __init__(self):
        self.lo, self.hi, self.undo = {}, {}, None

    def __getitem__(self, a):
        return (self.hi if a >= HI else self.lo)[a]

    # The trail's words read as cleared before they are written (OURS): the
    # store of a shallow frame (68f3-68f9) reads the word at the trail's
    # top and writes the same word back.  By TR-709 (the PIM/m CU, shared by
    # INFERENCE) 68f8 is not a memory read: 68f4 loads MDR1 := EM1 09, 68f7
    # sets MCR 09 and 68f8 is exec_misc_read, Table 2's pop TRB (PDF p. 25;
    # "read data from TRB; -1 is registered in TRBAR", p. 17), and 68f9's
    # write_stack puts a word on the trail: the buffer spilled onto the
    # trail stack.  Not executed in kl0_count --check's runs (probe
    # 2026-12-29) and not modelled (docs/psi3_hw_spec.md section 8 item 3).
    def get(self, a, d=None):
        return (self.hi if a >= HI else self.lo).get(a, (0, 0) if a >= 0xe0000000 else d)

    def __contains__(self, a):
        return a >= 0xe0000000 or a in (self.hi if a >= HI else self.lo)

    def __setitem__(self, a, v):
        m = self.hi if a >= HI else self.lo
        if self.undo is not None:
            self.undo.append((m, a, m.get(a)))
        m[a] = v


# --------------------------------------------------------------------------
# Readings of the held words this run needs beyond kl0_pu.py's.  INJ holds
# the injections' switches.
INJ = set()


class Every(set):
    """A ref/pu word-scoped rule taken for every syspsi word a KL0 run
    evaluates (INFERENCE: one PU; each word it decided is recorded)."""

    def __init__(self, ends_only=False, when=None):
        set.__init__(self)
        self.ends_only, self.when, self.used = ends_only, when, set()

    name = None

    def __contains__(self, a):
        if 'rule:%s' % self.name in INJ:
            return False
        if self.ends_only:
            x = K0.pu_store.stores().psi[a]
            if mekbn.flow(a, x)[0] not in ('end', 'return'):
                return False
            if mekbn.field(x, 'CNDF') == 7 and mekbn.field(x, 'EM1') == 0x2b:
                return False        # a set-up of unknown meaning: none formed
        if self.when is not None and not self.when(K0.pu_store.stores().psi[a]):
            return False
        self.used.add(a)
        return True


# (1) CNDF 1 is the carry of an add / subtract at every word (kl0_pu.CND1_WORDS
#     took it word by word).
# (2) A JMPF 1 word that ends or returns forms its CNDF's condition or TDAR:
#     decision F6-5's one rule.  In a JMPF 1 jump CNDF is the target's low
#     four bits.
EVERY = {}
SHARED_D = set()


def install_rules():
    """Make ref/pu's tables syspsi's for this process (no KL1 run follows)."""
    if EVERY:
        return
    for k, v in list(vars(PU).items()):
        if k.isupper() and (k.endswith('WORDS') or k.endswith('FRAMES')) \
                and isinstance(v, (set, dict)) and not isinstance(v, Every):
            for a in [a for a in v if isinstance(a, int) and a < K0.SHARED_LO]:
                v.discard(a) if isinstance(v, set) else v.pop(a)
    for name, ws in K0.KL0_WORDS.items():
        getattr(PU, name).update(ws)
    EVERY['carry'] = PU.CND1_WORDS = Every()
    EVERY['ends'] = PU.J1_CNDF_WORDS = Every(ends_only=True)
    # MCF keys (rassy's set_ / reset_ list, HELD-SOURCE names): 1e / 1f set
    # and reset two flags the S stage reads, 1f 'COL' (tested by name)
    PU.MCF_SUB_FLAGS.update({(0x0a, 0x1f): ('COL', True), (0x02, 0x1f): ('COL', False),
                             (0x0a, 0x1e): ('WMODE', True)})
    PU.MCF_SUB.update({(0x02, 0x03): 'deref_unlock', (0x0a, 0x03): 'deref_lock'})
    PU.DEREF_SETUP[0x2c] = 4
    PU.MCF_30_SR_WORDS = Every()
    EVERY['sr'] = PU.MCF_30_SR_WORDS
    # MCF EM1 11, '-- lc' and set_alf in one word (ref/pu's reading, F3 family
    # (F)); eighteenth milestone: EQSTR's 279a, the word-by-word compare of
    # strings of three characters or more.  Injection 'rule:lc_alf'
    EVERY['lc_alf'] = PU.MCF_LC_ALF_WORDS = Every()
    # CCF 0f 'cancel' keeps MAR2 and MDR2 (F4's reading at four words; here
    # every send's return address goes through 03b5's MAR2)
    EVERY['cancel2'] = PU.CANCEL_KEEP_MAR2_WORDS = Every()
    # JMPF 8 is 'goto if c' whatever CNDF its word holds (F4: word by word)
    EVERY['jmpf8'] = PU.JMPF8_SETUP_GOTO_WORDS = Every()
    # ALU operations ref/pu takes word by word: shift_left, sub_with_one
    # (a - b - 1), shift_right_arithmetic
    EVERY['shl'] = PU.GSET_SHIFT_WORDS = Every()
    EVERY['sub1'] = PU.SUB_WITH_ONE_WORDS = Every()
    EVERY['sra'] = PU.SRA_WORDS = Every()
    EVERY['alf_eq'] = PU.ALF_EQUAL_WORDS = Every()
    EVERY['alf_lz'] = PU.ALF_LESS_ZERO_WORDS = Every()
    EVERY['alf_ovf'] = PU.ALF_OVF_WORDS = Every()
    # tag_to_value with a TGIF stamp: the result's tag is the stamp's (ref/pu:
    # word by word).  HELD: stack_vector/2's size (1075 {00, tag}, 1078 and 7)
    # goes to get_integer in 97 held places, so it is an integer
    EVERY['ttv'] = PU.TTV_STAMP_WORDS = Every()
    # CNDF 4: the two ALU inputs' tags are equal (INFERENCE: 020f-0219 and
    # the general unify's 02ce-02d8, the same-size vectors; rassy's ALF
    # conditions have 'same_tag' at 4 too, HELD-SOURCE)
    PU.COND_RULES[4] = same_tag
    PU.COND_RULES[1], PU.COND_RULES[5] = cnd_carry, eq_tagged
    old = PU.alf_cond

    def alf_cond(latch, name):
        if name != 'alf_carry' or latch is None or PU.is_poison(latch) or any(
                PU.is_stale(v) for v in latch):
            return old(latch, name)
        c = carry(None, latch, ALF_OP[0])
        # thirteenth milestone: 'alf_borrow' (rival: alf_carry read as the
        # borrow, the opposite); it turns schSTdf's sign at 26ef
        return (not c) if 'alf_borrow' in INJ and isinstance(c, bool) else c
    PU.alf_cond = alf_cond
    for k in ('ADF3_WORDS', 'CASE_OLD_TDAR_WORDS', 'TDAR_HELD_WORDS', 'TAG_TO_VALUE_WORDS',
              'VALUE_TO_TAG_WORDS', 'ALU_CONST_EM1_SHARED_WORDS', 'ALU_CONST_EM2_SHARED_WORDS',
              'END_DROPS_MSTK_WORDS', 'LOAD_JR_WORDS', 'JR_PLUS_N_WORDS', 'MULTIWAY_JR_WORDS',
              'SPECIAL_DST_WORDS', 'SPECIAL_DST_WRBF_WORDS', 'DR_WORDS', 'DR_SEL_WRBF_WORDS',
              'PRIOR_WORDS'):
        # (EM2 is the constant only where it is not the ALU operation)
        EVERY[k] = Every(when=(lambda x: mekbn.field(x, 'ALF') < 2) if 'EM2_SHARED' in k else None)
        setattr(PU, k, EVERY[k])
    for k in range(64):     # written and never read back by the words run
        PU.SPECIAL_REGS.setdefault(k, 'sreg%02x' % k)
    # 05-07: the trail buffer (CPU.evaluate), no memory operation
    for k in (5, 6, 7):
        PU.CCF_RASSY[k] = ('wait', 6, 4, False)
    EVERY['cancelm'] = PU.CANCEL_KEEP_MDR2_WORDS = Every()
    for k, v in EVERY.items():
        v.name = k


ALF_OP = [None]         # the operation set_alf latched


def alu_op(x):
    alf = mekbn.field(x, 'ALF')
    if alf < 2:
        return '+-'[alf]
    return mekbn.RASSY_ALU.get(mekbn.field(x, 'EM2') & 15) if alf == 3 else None


def carry(upc, seen, op):
    """The carry out of the word's ALU operation: a subtract's is 'no
    borrow' (ref/pu's CNDF 1 for + and -; add_with_one, sub_with_one and
    reverse_sub by the same arithmetic, INFERENCE)."""
    a, b = seen[0][1] & M32, seen[1][1] & M32
    v = {'+': a + b, 'add_with_one': a + b + 1, '-': a + (M32 ^ b) + 1, 'sub_with_one': a + (M32 ^ b),
         'reverse_sub': b + (M32 ^ a) + 1}.get(op)
    if v is None:
        raise PU.Unmodelled(upc or 0, 'the carry of ALU operation %s' % op)
    return v > M32


def cnd_carry(pu, upc, x, a):
    if pu.alu_seen is None or pu.alu_seen[2] is None:
        raise PU.Unmodelled(upc, 'CNDF 1 without an ALU operation')
    return carry(upc, pu.alu_seen, alu_op(x))


def same_tag(pu, upc, x, a):
    a1, b1, _v = pu.alu_seen
    if 'same_tag_off' in INJ:
        return False
    if any(not isinstance(w, tuple) for w in (a1, b1)):
        raise PU.Unmodelled(upc, 'CNDF 4 on a value not known')
    return (a1[0] ^ b1[0]) & 63 == 0


def eq_tagged(pu, upc, x, a):
    """(3) CNDF 5 on a compare: the two words are equal, tag and value
    (INFERENCE; ref/pu reads the value alone).  JVAL 08a5 and EQ 1000 have
    no other tag test."""
    if pu.alu_seen is None:
        raise PU.Unmodelled(upc, 'CNDF 5 with no ALU operation')
    a1, b1, v = pu.alu_seen
    if any(not isinstance(w, tuple) for w in (a1, b1)):
        raise PU.Unmodelled(upc, 'CNDF 5 on a value not known')
    if mekbn.field(x, 'ALF') != 1 or mekbn.alu_in(x)[0] in (2, 3) or 'eq_value_only' in INJ:
        return v & M32 == 0
    return a1[1] & M32 == b1[1] & M32 and (a1[0] ^ b1[0]) & 63 == 0


class _Word(object):
    """The control store with one word replaced."""

    def __init__(self, img, a, x):
        self.img, self.a, self.x = img, a, x

    def __getitem__(self, k):
        return self.x if k == self.a else self.img[k]

    def __len__(self):
        return len(self.img)


# Held-word injections (F6 fourteenth milestone): {name: (address, field,
# value)}, the held word with that field changed.  nwOBJ's object stamp
# 0e for 0d (23a4); its word 0 left as 23a3 laid it, {25, n} (23ac CCF 0);
# and 23a3's stamp itself (25 -> 26), which 23ac writes over.  (A heap top
# not stepped is 'nwobj_top_restored', in Lock.made: 23a8's destination
# field also names the count 23cb-23d1 loops on, so a field change there
# loops instead.)
WORD_INJ = {'nwobj_tag_0e': (0x23a4, 'EM1', 0x0e), 'nwobj_header_kept': (0x23ac, 'CCF', 0), 'nwobj_stamp_26': (0x23a3, 'EM1', 0x26),
            # F6 sixteenth, iniPROC: 46ab stamps R13's word (PCB 63) 07, not 06;
            # 46ac (R14's word, PCB 64) neither writes nor steps MAR1, so the
            # words after it land one lower
            'ini_tag_46ab': (0x46ab, 'EM1', 0x07), 'ini_store_46ac': (0x46ac, 'CCF', 0)}


# The trail buffer holds ADDRESSES, and undo writes a word made from the
# address (2026-12-29).  PRINTED for the PIM/m CU, which PSI-III shares by
# INFERENCE (docs/pimm_pipeline_spec.md section 8, "Which machine"): TR-709
# PDF p. 26 Table 3 "Trail Buffer 16 entry x 32 bit" (an entry has no room
# for a 40-bit word); PDF p. 10 "the address of the variable is pushed ...
# When backtrack occurres, the address data pops to the address bus from
# TRBDR, and the variable is reset by the address data"; PDF p. 15, undo:
# "pop Trail Buffer(TRB); then data and address buses input data to Data
# Cache Memory".  The word's TAG is not printed, and no PU register holds
# it at the held undo words 08c7-08c9: MDR1 (their MDR select, bit 59
# clear) holds 08c4's read_TRBAR count, MDR2 whatever came before
# (measured over --check's runs, 1,805 undos).  INFERENCE: lundf in the
# local stack (LSTK up to the trail), gundf elsewhere; it gives back the
# word the cell held before at every undo of those runs (each a {gundf or
# lundf, its own address}).  The model had stored the old word (OURS) until
# then; the two differ only for a cell whose old word was not an unbound
# variable of its own address (22 unify_writes in --check, none undone).
# Injection 'trb_reset_gundf' (the tag always gundf).
def trb_reset_word(a):
    if LSTK <= a < TRAIL and 'trb_reset_gundf' not in INJ:
        return (LUNDF, a)
    return (GUNDF, a)


class CPU(K0.KL0PU):
    """The PU, its state kept between instructions."""

    def __init__(self):
        install_rules()
        kl0_chg.install()
        K0.KL0PU.__init__(self)
        self.scoped = ()        # install_rules emptied ref/pu's image-2 scopes
        self.mem = Mem()
        self.trb = []           # the trail buffer: cell addresses (trb_reset_word)
        self.trb_max = 0
        pat = [WORD_INJ[n] for n in sorted(INJ) if n in WORD_INJ]
        if pat:
            # an injection: held words with one field changed (this process only)
            self.img = list(self.img)
            for a, f, v in pat:
                hi, lo = mekbn._SPAN[f]
                self.img[a] = self.img[a] & ~(((1 << (hi - lo + 1)) - 1) << lo) | v << lo
        self.held = self.held_wcs = self.img
        self.wcs = {}           # F6 eighteenth: WCS words written as data (kl0_chg.wcs_word)
        self.nc = {}
        for i in range(0x200):
            if self.st.idat[i]:
                n = sysidat.nano56(self.st.idat[i])
                d = dict(sysidat.fields(self.st.idat[i]))
                d.update(start=sysidat.start(self.st.idat, i), hi=n >> 50 & 63, MDF=n >> 23 & 3,
                         LNF=n >> 36 & 3, ASF=n >> 46 & 1)
                self.nc[i] = d
        self.words = 0

    def step_kl0(self, upc):
        if upc == 0x682d:       # stsubVC's way in (2529), its code in W16 not read (INFERENCE)
            raise PU.Unmodelled(upc, 'the exception entry 682d')
        if upc == 0x682c:
            raise PU.Unmodelled(upc, 'the exception entry 682c, code %s' % (self.w.get(0x10),))
        if 0x6c05 <= upc <= 0x6c0f:
            raise PU.Unmodelled(upc, 'the trap %04x' % upc)
        return PU.PU.step(self, upc)

    def alu(self, upc, x, old):
        if mekbn.field(x, 'ALF') == 2 and mekbn.field(x, 'EM2') == 0x10:
            # (8) value_to_tag: the tag is the ALU input's value, the value
            # the destination register's old word.  HELD: 18c3-18c4 set XR
            # := W15, MDR2 := W16 and then MDR2 <= it(XR); 287c-287d and
            # 29c8-29c9 alike; 26a0-26a4 make {10 | size, R02} so.  ref/pu
            # (F4, 147d / 147f) keeps the input's own value, its value half
            # `not discriminated' there.  Injection 'v2t_own_value'
            as1 = {XR: XR, MDR1: MDR1, MDR2: MDR2, MAR1: MAR1, MAR2: MAR2}.get(mekbn.alu_in(x)[0])
            dst = mekbn.field(x, 'ADF')
            if as1 is None or dst not in (XR, MDR1, MDR2, MAR1) or PU.is_stale(old[as1]) or PU.is_stale(old[dst]):
                raise PU.Unmodelled(upc, 'value_to_tag on a value not known')
            v = old[as1][1] if 'v2t_own_value' in INJ else old[dst][1]
            self.alu_seen = (old[as1], old[dst], v & M32)
            return (old[as1][1] & 0x3f, v & M32)
        return K0.KL0PU.alu(self, upc, x, old)

    def evaluate(self, upc):
        if kl0_chg.CHG_ON[0]:
            return kl0_chg.evaluate(self, upc, CPU.evaluate_plain)
        return self.evaluate_plain(upc)

    def read_dr(self, upc):
        if kl0_chg.CHG_ON[0]:
            return kl0_chg.read_dr(self, upc, K0.KL0PU.read_dr)
        return K0.KL0PU.read_dr(self, upc)

    def evaluate_plain(self, upc):
        x = self.held[upc]
        f = mekbn.field
        mc2 = None
        if PU.bit(x, 18) and f(x, 'EM1') in (0x17, 0x1a):
            # (4) MCF's key is two fields (rassy set_up_mcf: mc1 = EM1 5-4,
            # mc2 = EM1 3-0, HELD-SOURCE): 17 is '-- lc' with mc2 7, 1a with
            # mc2 a.  Run as mc1 alone, mc2's flag after it
            mc2 = f(x, 'EM1') & 15
            self.img = _Word(self.held, upc, x & ~(0x1f << mekbn_em1_shift()) | 0x10 << mekbn_em1_shift())
        try:
            c = K0.KL0PU.evaluate(self, upc)
        finally:
            self.img = self.held
        if mc2 == 7:
            c['flags'] = dict(c['flags'], SUSPF=False)
        if PU.bit(x, 18) and f(x, 'EM1') in (1, 0x11):
            ALF_OP[0] = alu_op(x)
        if PU.bit(x, 18) and f(x, 'EM1') == 2 and f(x, 'EM2') & 31 == 3 and self.flags['COL']:
            # (7) the shallow failure.  No word of FTRYM reads its operand n
            # (0d41-0d44) and none of the failure (08c5-08cd) writes an A
            # register, so the held words do not give the arguments back; the
            # held compiler never needs it (0 of 6,656 shallow clauses) and
            # espc.py no longer does (SHALLOW_ARGS).  Code that does stops
            if any(self.an.get(i) != w for i, w in self.flags['ASAVE']):
                raise Gap('a shallow failure after a write of an argument register: nothing gives it back')
        ccf = f(x, 'CCF')
        if ccf == 5:            # undo
            if not self.trb:
                raise PU.Unmodelled(upc, 'undo with an empty trail buffer')
            a = self.trb.pop()
            if 'trb_undo_off' not in INJ:
                c['mem_writes'] = list(c['mem_writes']) + [(a, trb_reset_word(a))]
        elif ccf == 6:          # reset_TRB
            if 'trb_reset_off' not in INJ:
                del self.trb[:]
        elif ccf == 7:          # read_TRB_top mdr1
            if MDR1 in c['wr']:
                raise PU.Unmodelled(upc, 'read_TRB_top and a load of MDR1')
            c['wr'][MDR1] = (0, len(self.trb))
        elif 0x18 <= ccf <= 0x1b and c['mem_writes']:
            a = c['mem_writes'][0][0]
            if 'trb_push_off' not in INJ:
                self.trb.append(a)
                self.trb_max = max(self.trb_max, len(self.trb))
        return c

    def sel_name(self, x, sel):
        # (5) select d with EM1 0-f is R(10 | EM1) whatever else the word does
        # with EM1 (one field feeding both, as ref/pu's shared constants):
        # 08d8, deep failure, writes R1d and tests lc0, both EM1 d
        if sel == 0xd and mekbn.field(x, 'EM1') <= 0xf:
            SHARED_D.add(self._upc)
            return ('R', 0x10 | mekbn.field(x, 'EM1'))
        return K0.KL0PU.sel_name(self, x, sel)

    def deref_code(self, upc, x):
        """(6) CNDF 7 EM1 2c / 2d, the dereference set-up (F4's DEREF_SETUP,
        codes 0 the tag EM2, 1 other, 2 REFo, 3 REFx) with KL0's reference
        tag: 0c40 / 0c44 / 0c48 and 0c60 / 0c64 / 0c68 are the cut's rows
        for an environment whose choice-point word is 08 (pushed in this
        predicate), 09 (cut already) and 06 (none)."""
        if self.as1_seen is None or PU.is_stale(self.as1_seen):
            raise PU.Unmodelled(upc, 'dereference set-up on no known value')
        t = self.as1_seen[0] & 63
        return {REF: 2, REF | 1: 3}.get(t, 0 if t == mekbn.field(x, 'EM2') & 63 else 1)

    def deref(self, w):
        """The S stage's dereference: follow reference words (PRINTED,
        thesis p.137)."""
        n = 0
        while w[0] & 63 == REF:
            w = self.mem[w[1]]
            n += 1
            if n > 100000:
                raise Diff('a reference cycle')
        return w

    def save_args(self, n):
        """FTRYM / FTRY's hardware half (reading (7), OURS)."""
        self.flags['ASAVE'] = tuple((i, self.an[i]) for i in range(n) if i in self.an)
        self.r[0xe] = (0, (1 << n) - 1 if 'amask_off' not in INJ else 0)

    def read_sel(self, upc, x, sel, bus=1):
        if sel == 0xe and bus == 1 and not PU.bit(x, mekbn.WRB_BIT):
            # (9) a special-register read (rassy's SC1F e, the number EM1).
            # Number 1 is the mask of the argument registers in use:
            # FTRYM keeps it (0d43), the shallow failure writes it back to
            # R07 (08c8-08cd) and 68fc-690f saves the registers whose bit
            # it has (INFERENCE); FTRYM's operand n gives it (OURS)
            k = mekbn.field(x, 'EM1')
            if k != 1:
                raise PU.Unmodelled(upc, 'special register %02x read' % k)
        return K0.KL0PU.read_sel(self, upc, x, sel, bus)

    def reg(self, n):
        if n not in self.an:
            raise Gap('A%02x read, never set' % n)
        return self.an[n]

    def operand(self, n):
        """A[n] dereferenced, as an operand (the register is unchanged)."""
        return self.deref(self.reg(n))

    def yaddr(self, n):
        return self.r[0x10][1] + n


_EM1_SHIFT = []


def mekbn_em1_shift():
    """Bit position of EM1 in the microword."""
    if not _EM1_SHIFT:
        for s in range(64):
            if mekbn.field(1 << s, 'EM1') == 1:
                _EM1_SHIFT.append(s)
                break
    return _EM1_SHIFT[0]


def uw_words():
    """unify_write (CCF 18-1b) is a write at every word, as kl0_pu's
    UNIFY_WRITE_WORDS reads it at the words the samples run."""
    img = K0.pu_store.stores().psi
    return {a for a in range(len(img)) if mekbn.field(img[a], 'CCF') in K0.UW_REGS}


# --------------------------------------------------------------------------
# The S stage (OURS; INFERENCE, each from the first held words of the
# routine, which read the registers it must have left).
def _s16(v):
    v &= 0xffff
    return v - 0x10000 if v & 0x8000 else v


S_RULES = """\
hi (nano 55-50), the address the A stage forms: 0 the cell's own (pc + 2 +
  s16; with ASF, nano 46, pc + s16: a pool constant), 1 R10, 2 R10 + b,
  3 R10 + a, 5 A[a]'s value
MDF (nano 24-23): 1 the unify mode from A's tag, 2 write mode, 3 the
  shallow choice is committed (COL off)
LNF (nano 37-36) 1: the start address is ORed with 4 in write mode (the
  unify_*) or with a shallow choice pending (cut, trust, retry)
"""


def sstage(pu, idx, v):
    nc = pu.nc.get(idx)
    if nc is None:
        raise Gap('decode entry %03x is empty' % idx)
    a, b, c = v >> 16 & 255, v >> 8 & 255, v & 255
    wr, r = pu.wr, pu.r
    for k in (XR, 'YR', MAR1, MAR2, MDR1, MDR2):
        wr[k] = STALE
    start, pc, op = nc['start'], pu.pc, idx & 255
    rel = (0, (pc + 2 + _s16(v)) & M32)
    tdar = None
    pu.cond, pu.cond_cycle = True, 'S'

    def col(t):
        return ('S', pu.tgt[K0.TGT_COLUMN(nc['TDPF'])][t & 63])

    if idx < 0x100:
        wm = pu.flags['WMODE']
        shallow = pu.flags['COL']
        if op < 0x20 or 0x80 <= op < 0xa0:              # atom cells
            imm = (ATOM, v & 0xffffff)
            if op < 0x20:
                wr[MDR1] = d = pu.operand(op)
                wr[MAR1] = addr(d)
                wr[MDR2] = imm
                tdar = col(d[0])
            else:
                wr[MDR1] = imm
        elif 0x20 <= op <= 0x25:
            wr[MDR1] = w = pu.reg(a)
            if op in (0x20, 0x24):
                wr[MAR1] = (0, pu.yaddr(b))
                if op == 0x24:
                    wr[MDR2] = r[0x12]
            elif op in (0x22, 0x23):
                wr[MDR1] = d = pu.deref(w)
                wr[MAR1] = addr(d)
                wr[MDR2] = pu.reg(b) if op == 0x23 else pu.mem[pu.yaddr(b)]
                tdar = col(d[0])
            elif op == 0x25:
                wr[MAR1], wr[MDR2] = (0, pu.yaddr(b)), (0, a)
        elif op in (0x26, 0x27, 0x29, 0x2a, 0x2b, 0x2c, 0x2e, 0x30, 0x31, 0x32, 0x33, 0x34, 0x35, 0x36,
                    0x37, 0x3b, 0x3c):
            wr[MDR1] = d = pu.operand(a)
            wr[MAR1] = wr[MAR2] = addr(d)
            tdar = col(d[0])
            unb = d[0] & 63 in (GUNDF, LUNDF)
            if op == 0x27:
                wr[MDR2] = (INT, _s16(v) & M32)
            elif op == 0x29:
                wr[MDR2] = (REF, (pc + _s16(v)) & M32)
            elif op == 0x37:
                wr[MDR2] = (0, v & 0xffff)
            if op not in (0x27, 0x29) and (d[0] & 63) != nc['EMO2'] | (0x10 if 0x30 <= op <= 0x37 else 0) & 0:
                start |= 4
                if op == 0x2a:
                    wr[MDR2] = r[0x12]
                elif op in (0x2b, 0x2c, 0x2e, 0x3b, 0x3c):
                    wr[MAR2] = r[2]
                elif 0x30 <= op <= 0x36:
                    wr[MDR2] = r[2]
            if nc['MDF'] == 1:
                pu.flags['WMODE'] = unb
        elif 0x40 <= op <= 0x4c:
            sr, gr = r[1], r[2]
            start |= 4 if wm else 0
            new = (GUNDF, gr[1])
            if op in (0x40, 0x46):
                wr[MAR1] = (0, pu.yaddr(a))
                wr[MDR2] = new if wm else sr
                wr[MAR2] = gr if wm else STALE
                if op == 0x46 and 'utrvar_off' not in INJ:
                    wr[MDR1] = r[0x12]      # 014c, 014d: trailed unless Y lies above the choice point
            elif op == 0x41:
                wr[MAR1] = gr if wm else sr
                wr[MDR1] = new
            elif op in (0x42, 0x43, 0x44, 0x45):
                start &= ~4
                w = pu.reg(a) if op in (0x43, 0x45) else pu.mem[pu.yaddr(a)]
                d = pu.deref(w)
                unb = d[0] & 63 in (GUNDF, LUNDF)
                start |= (8 if wm else 0) | (0 if unb else 4)
                wr[MDR2] = d
                wr[MAR1] = addr(d)
                wr[MAR2] = gr if wm else sr
                tdar = col(d[0])
            elif op in (0x47, 0x4b, 0x4c):
                wr[MDR1] = (ATOM, v & 0xffffff) if op == 0x4c else (INT, v & 0xffff)
                wr[MAR1], wr[MAR2] = (gr if wm else sr), (gr if wm else sr)
            elif op in (0x48, 0x49, 0x4a):
                wr[MAR2] = gr if wm else sr
                if op == 0x49:
                    wr[MDR1] = pu.mem[(pc + _s16(v)) & M32]
        elif op == 0x5f:
            # allocate: MDR1 := R10, the caller's environment, which 0460 /
            # 0461 stamp {VECT2o, .} into the header's first cell and the
            # return reads back.  Thirteenth milestone: discriminated
            # (injections 'alloc_mdr1_r1d', 'alloc_mdr1_r11': the boot stops)
            wr[MDR1], wr[MAR2] = r[0x10], r[0x10]
            if 'alloc_mdr1_r1d' in INJ:
                wr[MDR1] = r[0x1d]
            elif 'alloc_mdr1_r11' in INJ:
                wr[MDR1] = r[0x11]
        elif op in (0x60, 0x61, 0x62):
            wr[MAR1], wr[MDR2] = rel, r[0x14]
        elif op == 0x6e:
            wr[MDR2] = r[0x10]
        elif op in (0x73, 0x74, 0x75):
            d = pu.operand(a)
            if d[0] & 63 != OBJ:
                raise Gap('a send to a word of tag %02x' % (d[0] & 63))
            wr[MDR1], wr[MAR1] = d, addr(d)
        elif op == 0xa6:
            wr[MAR1], wr[MDR2] = (0, pu.yaddr(b)), (0, a)
        elif op in (0xa0, 0xa2):
            wr[MDR1] = pu.mem[pu.yaddr(b)]
            if op == 0xa2 and 'pvalp_deref' in INJ:     # rival: the S stage dereferences Y
                wr[MDR1] = pu.deref(wr[MDR1])
        elif op == 0xa1:
            wr[MAR1], wr[MDR2] = r[2], (0, a)
        elif op == 0xa3:
            wr[MDR1] = pu.reg(b)
        elif op == 0xa4:
            # HELD: two rows, 0800 A[x] := {06, MAR1} and, |4, 0804 A[x] :=
            # MDR1; the nano tag EMO2 5 chooses: an unbound local cell gives
            # a reference to it, a bound one its word.  'plval_one_row'
            wr[MAR1], wr[MDR1] = (0, pu.yaddr(b)), pu.mem[pu.yaddr(b)]
            if wr[MDR1][0] & 63 != nc['EMO2'] and 'plval_one_row' not in INJ:
                start |= 4
        elif op == 0xa5:
            wr[MDR1] = d = pu.deref(pu.mem[pu.yaddr(b)])
            wr[MAR1] = addr(d)
            tdar = col(d[0])
        elif op == 0xa7:
            wr[MDR1] = (INT, _s16(v) & M32)
        elif op == 0xa9:
            wr[MDR1] = pu.mem[(pc + _s16(v)) & M32]
        elif op == 0xaa or 0xb0 <= op <= 0xb7:
            if nc['MDF'] == 2:
                pu.flags['WMODE'] = True
            wr[MDR1] = r[2]
        elif op in (0xc0, 0xd1):
            wr[MAR1] = r[0x12]
        elif op in (0xc4, 0xc5):
            wr[MAR1], wr[MAR2] = rel, r[0x1d]
        elif op in (0xc2, 0xc3, 0xe2, 0xe3):
            wr[MDR1], wr[MDR2], wr[MAR1] = r[0x12], (CADR, rel[1]), rel
        elif op in (0xc1, 0xe1, 0xe5, 0xff):
            wr[MAR1] = rel
            if op == 0xe5:
                wr[MDR1] = r[2]
                pu.save_args(a)
        elif op in (0x6c, 0xc6, 0xc7, 0xc8, 0xc9, 0xca, 0xcb, 0xcc, 0xcf):
            wr[MDR1] = d = pu.operand(a)
            wr[MAR1] = addr(d)
            wr[MDR2] = (0, _s16(v) & M32)
            if nc['TDPF']:
                tdar = col(d[0])
            if op == 0xca and d[0] & 63 not in (GUNDF, LUNDF):
                start |= 4
        elif op in (0xd0, 0xd5, 0xe0):
            pass
        elif op == 0xd2:
            wr[MAR1], wr[MDR1] = r[0x10], r[0x11]
        elif op == 0xd3:
            wr[MDR1], wr[MAR1] = r[0x10], (0, pu.yaddr(a))
        elif op in (0xd4, 0xd6):
            wr[MAR1] = r[0x10]
        elif op in (0xdc, 0xdd, 0xde):
            d = pu.reg(a)
            wr[MAR1], wr[MDR1] = addr(d), r[0x12]
        elif op == 0xe4:
            wr[MAR1], wr[MDR1] = rel, r[2]
            pu.save_args(a)
        elif op == 0xf0:
            wr[MAR1], wr[MDR1] = r[0x10], r[0x11]
        elif op == 0xf1:
            wr[MDR1], wr[MDR2] = r[0x10], r[0x12]
        elif op == 0xfe:
            wr[MAR1] = r[0x18] if shallow else r[0x18]
        else:
            raise Gap('no S-stage form')
        if nc['LNF'] == 1 and not 0x40 <= op <= 0x4c and shallow:
            start |= 4
        if nc['MDF'] == 3 and 'commit_off' not in INJ:
            pu.flags['COL'] = False
    else:
        form = S_BLT.get(op)
        if form is None:
            raise Gap('no S-stage form')
        start, tdar = form(pu, nc, a, b, c, start, col)
    pu.tdar = tdar
    return start


def addr(d):
    """An operand as an address: MAR1 / MAR2 keep its tag.  HELD:
    VCTelm's heap arm adds the index to MAR1 and tests that ALU input's tag
    against 18 (129a), the exception (2, 1) otherwise; injection
    'mar_tag_off'."""
    return (0, d[1]) if 'mar_tag_off' in INJ else d


def _imm(w):
    return w[0] & 62 == 0


def _jump1(pu, nc, a, b, c, start, col):
    """jmpU<test>: go on when A[a] passes, else the |4 entry, which jumps.
    The tag compared is EMO2; jmpUUNB's and jmpUBND's |4 entries test the
    other undefined tag themselves (1865, 1866: bit 2 of the tag)."""
    d1 = pu.operand(a)
    pu.wr[MDR1], pu.wr[MAR1] = d1, addr(d1)
    if d1[0] & 63 != nc['EMO2'] and 'jump1_4_off' not in INJ:
        start |= 4
    return start, None


def _case1(pu, nc, a, b, c, start, col):
    d1 = pu.operand(a)
    pu.wr[MDR1], pu.wr[MAR1] = d1, addr(d1)
    return start, col(d1[0])


def _arith(pu, nc, a, b, c, start, col):
    d1, d2 = pu.operand(a), pu.operand(b)
    pu.wr[MDR1], pu.wr[MDR2] = d1, d2
    pu.cond = d1[0] & 63 == INT and d2[0] & 63 == INT
    return (start if pu.cond else start | 4), None


def _arith_c(pu, nc, a, b, c, start, col):
    d1 = pu.operand(a)
    pu.wr[MDR1], pu.wr[MDR2] = d1, (INT, b)
    pu.cond = d1[0] & 63 == INT
    return start, None


def _order(pu, nc, a, b, c, start, col):
    d1, d2 = pu.operand(a), pu.operand(b)
    pu.wr[MDR1], pu.wr[MDR2] = d1, d2
    pu.wr[MAR1] = addr(d1)
    pu.cond = d1[0] & 63 == INT and d2[0] & 63 == INT
    return (start if pu.cond else start | 4), col(d1[0])


def _ident(pu, nc, a, b, c, start, col):
    d1, d2 = pu.operand(a), pu.operand(b)
    pu.wr[MDR1], pu.wr[MDR2] = d1, d2
    pu.wr[MAR1], pu.wr[MAR2] = addr(d1), addr(d2)
    pu.cond = False
    return start, col(d1[0])


def _one(pu, nc, a, b, c, start, col):
    """A type test or a built-in on A[a]: MDR1 := it dereferenced, MAR1 :=
    its value; the entry's own row for the tag EMO2, | 4 otherwise."""
    d1 = pu.operand(a)
    pu.wr[MDR1], pu.wr[MAR1] = d1, addr(d1)
    if d1[0] & 63 != nc['EMO2']:
        start |= 4
    return start, col(d1[0]) if nc['TDPF'] else None


def _two(pu, nc, a, b, c, start, col):
    s, t = _one(pu, nc, a, b, c, start, col)
    pu.wr[MDR2] = pu.reg(b)
    return s, t


def _two_c(pu, nc, a, b, c, start, col):
    """stSTelm: MDR2 := A[c], the value; the held words take the index
    from A[b] themselves (15cc: MAR2 := A[y], W13 <= MDR2).  Its nano code
    differs from STRelm's in EMO1 1 (INFERENCE: EMO1 1 under OS1F 3
    chooses the third operand); injection 'ststelm_index'."""
    s, t = _one(pu, nc, a, b, c, start, col)
    pu.wr[MDR2] = pu.reg(b if 'ststelm_index' in INJ else c)
    return s, t


def _vec(pu, nc, a, b, c, start, col):
    """A structure and an index: MDR1 := A[a] (the held words dereference
    it: 12a8, 12e0), MAR1 := its value; MDR2 := A[b] dereferenced, the |4
    entry (exception code 2, argument 2) when it is no integer."""
    d1, d2 = pu.operand(a), pu.operand(b)
    pu.wr[MDR1], pu.wr[MAR1], pu.wr[MDR2] = d1, addr(d1), d2
    return start if d2[0] & 63 == INT else start | 4, col(d1[0]) if nc['TDPF'] else None


def _vec1(pu, nc, a, b, c, start, col):
    d1 = pu.operand(a)
    pu.wr[MDR1], pu.wr[MAR1] = d1, addr(d1)
    return start, col(d1[0]) if nc['TDPF'] else None


def _size(pu, nc, a, b, c, start, col):
    """nwHVCT, nwSVCT: MDR1 := A[b], the size."""
    pu.wr[MDR1] = pu.operand(b)
    return start, None


def _size2(pu, nc, a, b, c, start, col):
    """nwSTRG: MDR2 := A[b], the length; MDR1 := A[c], the element size."""
    pu.wr[MDR1], pu.wr[MDR2] = pu.reg(c), pu.operand(b)
    return start, None


def _eqstr(pu, nc, a, b, c, start, col):
    """EQSTR: MAR2 := A[b] as it is (1104 follows its references when COND,
    'a string', is false)."""
    d1, w = pu.operand(a), pu.reg(b)
    pu.wr[MDR1], pu.wr[MAR1], pu.wr[MAR2], pu.wr[MDR2] = d1, addr(d1), w, w
    pu.cond = w[0] & 63 == STRG
    return start if d1[0] & 63 == STRG else start | 4, None


def _eqstr_swapped(pu, nc, a, b, c, start, col):
    """Injection 'ssd_operands_swapped' (thirteenth milestone): schSTdf's S
    stage with A[a] and A[b] the other way round (EQSTR, symmetric, never
    tested the order)."""
    return _eqstr(pu, nc, b, a, c, start, col)


def _bare(pu, nc, a, b, c, start, col):
    return start, None


def _nwobj_swapped(pu, nc, a, b, c, start, col):
    """Injection 'nwobj_operands_swapped' (fourteenth milestone): nwOBJ's
    S stage with the template from the first byte, not the second."""
    return _size(pu, nc, b, a, c, start, col)


S_BLT = {0x1e: _size,
         0x9a: _bare, 0x9b: _bare, 0x20: _vec, 0x24: _vec, 0x28: _vec, 0x21: _vec1, 0x22: _vec1, 0x2a: _vec1,
         0x19: _size, 0x1a: _size, 0x1c: _size2, 0x68: _eqstr, 0x69: _eqstr, 0x25: _one, 0x10: _one,
         0x16: _one, 0x0c: _one, 0x0d: _one, 0x0e: _one, 0x00: _one, 0x01: _one, 0x11: _one,
         0x40: _arith, 0x41: _arith, 0x42: _arith, 0x43: _arith,
         0x45: _arith_c, 0x46: _arith_c, 0x48: _arith_c, 0x49: _arith_c,
         0x66: _order, 0x67: _order, 0x62: _ident, 0x63: _ident, 0x64: _ident, 0x65: _ident,
         0x3e: _vec1, 0x3f: _vec1,
         0x27: _two, 0x2f: _two, 0x0b: _one, 0x23: _two, 0x2b: _two_c, 0x32: _two_c, 0x33: _two, 0x29: _vec1, 0x34: _vec1, 0x44: _arith,
         0x05: _one, 0x06: _one, 0xe0: _jump1, 0xe1: _jump1, 0xe2: _jump1, 0xe3: _jump1, 0xe4: _jump1,
         0xe5: _jump1, 0xe6: _jump1, 0xe7: _jump1, 0xeb: _jump1, 0xe8: _case1, 0xe9: _case1, 0xea: _case1,
         0xf0: _ident, 0xf2: _ident, 0xf1: _ident, 0xf3: _ident, 0xf4: _order, 0xf5: _order}
# F6 fifteenth: chgPROC (blt 99) has stFRST's / stSCND's S stage (_vec1):
# decode entry 199 equals 129 and 12a in every routing field (ACF 5, DFF 0,
# ODPF 0, OS1F 0, OS2F 0, ODSF 1, TDPF 0, EMO1 0; EMO2 11 against 18 and
# the start differ: `sysidat.py --row 199`), and its first words read the
# operand in MAR1 (4593 MDR1 := MAR1, 4595 tests its tag).  INFERENCE


def _chg_s(pu, nc, a, b, c, start, col):
    if 'chg_sblt_off' in INJ:
        raise Gap('no S-stage form')
    return _vec1(pu, nc, a, b, c, start, col)


S_BLT[0x99] = _chg_s


# F6 eighteenth: search_character (blt 5c schCHA, entry 15c, start 2d8c) loads
# nothing in the S stage: every routing field of its nano-code is 0 (ACF, ODPF,
# OS1F, OS2F, ODSF, as inhbINT's and alowINT's), and its first words fetch the
# second cell (2d8c, by R04) and all four operands themselves (2d8e ^P's row,
# 2d98 A[a], 2dab A[b], 2db7 the next cell's).  INFERENCE
def _sch_s(pu, nc, a, b, c, start, col):
    if 'schcha_off' in INJ:
        raise Gap('no S-stage form')
    return _bare(pu, nc, a, b, c, start, col)


S_BLT[0x5c] = _sch_s


# F6 sixteenth: iniPROC (blt 97) and crePROC (blt 98) have INTE?'s S stage
# (_one: MDR1 := A[a] dereferenced, the |4 entry unless an integer): decode
# entries 197 / 198 equal 101 in every routing field (ACF 5, DFF 0, ODPF 0,
# OS1F 0, OS2F 0, ODSF 0, TDPF 0, EMO1 0, EMO2 0; `sysidat.py --row 197`),
# their |4 entries 188c / 188d take exception 682c with code 2, argument 1
# (MEASURED, kl0_chg.py --ini), and the start words 1888 / 1889 read MDR1
# (W10 := MDR1).  INFERENCE (the twin); injections 'ini_sblt_off',
# 'ini_sblt_no4' (stFRST's _vec1: no |4 entry).
def _ini_s(pu, nc, a, b, c, start, col):
    if 'ini_sblt_off' in INJ:
        raise Gap('no S-stage form')
    if 'ini_sblt_no4' in INJ:
        return _vec1(pu, nc, a, b, c, start, col)     # injection: no |4 entry for a non-integer
    return _one(pu, nc, a, b, c, start, col)


S_BLT[0x97] = S_BLT[0x98] = _ini_s


# --------------------------------------------------------------------------
class Regs(dict):
    """The argument registers: one never set reads as an unknown word (the
    arithmetic reads the old destination, 1120, before it writes it)."""
    def __contains__(self, n):
        return True

    def __missing__(self, n):
        return STALE


class Ctx(object):
    """One process's (or one slot-initialising sub-machine's) registers,
    stacks and correspondence."""

    def __init__(self, trail):
        self.trail = trail      # the model's trail list, the context's key
        self.hi = {}
        self.an, self.r, self.w, self.flags, self.trb = {}, {}, {}, {}, []
        self.an = Regs()
        self.own, self.cell, self.st = {}, {}, {}       # hi halves of Lock's maps
        self.frames, self.choices = {}, {}
        self.seen, self.dead = {}, {}


class Lock(object):
    """The held words and the model, side by side."""

    def __init__(self, ahead=False, log=None, limit=None):
        self.pu = CPU()
        self.ahead, self.log, self.limit = ahead, log, limit
        self.atoms, self.names = {kl0.NIL: 0}, {0: kl0.NIL}
        self.base, self.code_top = {}, CODE0
        self.syn_base, self.stub_top = {}, STUB0 + 64
        self.obj_top, self.host_top = OBJ0, HOST0
        self.info, self.tables = {}, {}
        self.own, self.cell, self.st = {}, {}, {}
        self.objs = []          # (instance or class id, address, the slot values last written)
        self.kobjs = {}         # id(instance) -> its objs record, for the objects the kernel's new made
        self.knew = 0           # the kernel's new/2 calls (F6 fourteenth)
        self.clsobj = {}
        self.ctxs = []
        self.ctx = None
        self.pos = None         # the PU's next instruction address
        self.n = 0              # KL0 instructions matched
        self.kinds, self.gaps = collections.Counter(), collections.Counter()
        self.ours, self.models = collections.Counter(), collections.Counter()
        self.devices, self.guards = collections.Counter(), collections.Counter()     # F6-38
        self.words = self.ours_words = 0
        self.dropped = self.redeep = 0
        self.refused, self.values, self.trapped = (collections.Counter() for _ in range(3))
        self.ctx_made = self.deepened = self.chains = 0
        self.upcs = set()
        self.where = ''
        # F6 fifteenth: change_process at the boot's process switches (kl0_chg)
        self.chg = self.chg_words = self.chg_kept = self.chg_cells = 0
        self.chg_upcs = set()
        self.chg_pending = None
        self.chg_r07 = []           # F6 sixteenth: (first run?, R07 loaded, the saved R0e) per switch
        self.ini = self.ini_words = 0   # F6 sixteenth: iniPROC at first runs (kl0_chg.ini_first)
        self.ini_upcs = set()
        self.cre = self.cre_words = self.cre_made = 0   # F6 eighteenth: crePROC at first runs (kl0_chg.cre_first)
        self.cre_upcs, self.cre_same, self.cre_diff = set(), [0, 0], {}
        self.cre_map = [set(), set(), set()]
        self.ini_cmp = collections.defaultdict(set)
        self.ini_diff = {}

    # -- addresses -----------------------------------------------------------
    def atom(self, a):
        if isinstance(a, str):
            a = Atom(a)
        n = self.atoms.get(a)
        if n is None:
            n = self.atoms[a] = len(self.atoms)
            self.names[n] = a
        return n

    def word_of(self, code, c):
        off, tag, lo, val = c
        if tag in (0x20, 0x21):
            return (tag, val)
        if tag == 0x60:
            return (0x20, lo << 24 | self.atom(code.sym(val)))
        if tag == 1:
            return (ATOM, (lo & 255) << 24 | self.atom(code.sym(val)))
        if tag in (0, 0x0a):
            return (tag, val)
        return None             # a table or a data cell: read only by a form that knows it

    def load(self, code):
        b = self.base.get(id(code))
        if b is not None:
            return b[0]
        b = self.code_top
        self.base[id(code)] = (b, code)
        top = max(code.cells) if code.cells else 0
        self.code_top = b + top + 64
        lo = self.pu.mem.lo
        for off, c in code.cells.items():
            w = self.word_of(code, c)
            if w is not None:
                lo[b + off] = w
        code.pool_term(13) if code.pool is None and any(
            c[1] == 0x20 and c[3] >> 24 in (0x29, 0x49, 0xa9) for c in code.cells.values()) else None
        for k, x in enumerate(code.pool or ()):
            try:
                t = kl0.build(code, x)
                w = self.encode(t)
                if isinstance(t, ClassRef):
                    # LOCelm (blt 25) reads the class object through a
                    # location {0b, cell} (its entry tests tag 0b)
                    c = self.host(1)
                    lo[c], w = w, (LOC, c)
                lo[b + 13 + k] = w
            except kl0.Refusal:
                pass
        return b

    def addr(self, pc):
        if pc is None:
            return FAILED
        if pc == ('halt',):
            return HALT
        code, off = pc[0], pc[1]
        if isinstance(code, Syn):
            key = (code.id, tuple(o[0] for o in code.ops))
            b = self.syn_base.get(key)
            if b is None:
                b = self.syn_base[key] = self.stub_top
                self.stub_top += OP_CELLS * (len(code.ops) + 1)
            return b + OP_CELLS * off
        return self.load(code) + off

    def show(self, a):
        for b, code in self.base.values():
            if b <= a and a - b in code.cells:
                return '%s @%x' % (code.id, a - b)
        return '%x' % a

    # -- terms ---------------------------------------------------------------
    def maps(self, a):
        return self.ctx if a >= HI else self

    def find(self, w):
        """(word, the last cell) at the end of W's references."""
        a, mem = None, self.pu.mem
        while w[0] & 63 == REF:
            a = w[1]
            w = mem.get(a)
            if w is None:
                raise Diff('a reference to a cell never written, %x' % a)
        return w, a

    def owner(self, v):
        o = self.ctx.own.get(id(v)) or self.own.get(id(v))
        return o[0] if o else None

    def pair(self, v, a):
        m = self.maps(a)
        m.own[id(v)] = (a, v)
        m.cell[a] = v

    def freed(self, a):
        """Is A above the stack tops (a cell given back)?"""
        r = self.pu.r
        return r[2][1] <= a < LSTK or r[0x1d][1] <= a < TRAIL

    def unpair(self, v, a):
        m = self.maps(a)
        m.own.pop(id(v), None)
        if m.cell.get(a) is v:
            del m.cell[a]

    def same(self, w, t):
        """Does the PU's word W stand for the model's term T?"""
        todo, n = [(w, t)], 0
        while todo:
            w, t = todo.pop()
            n += 1
            t = deref(t)
            if PU.is_stale(w) or PU.is_poison(w):
                return False
            if isinstance(t, Barrier):
                b = self.barrier(t)
                while w is not None and w[0] & 63 == REF and w[1] != b:
                    w = self.pu.mem.get(w[1])
                if w is None or w[0] & 63 != REF:
                    return False
                continue
            w, _a = self.find(w)
            tag, val = w[0] & 63, w[1]
            if isinstance(t, Var):
                if tag not in (GUNDF, LUNDF):
                    return False
                o = self.owner(t)
                if o is not None:
                    e, _ = self.find((REF, o))
                    if e[0] & 63 not in (GUNDF, LUNDF) or e[1] != val:
                        return False
                    continue
                r = self.maps(val).cell.get(val)
                if r is not None and deref(r) is not t:
                    return False
                self.pair(t, val)
                continue
            if tag in (GUNDF, LUNDF):
                return False
            if isinstance(t, int):
                if tag != INT or val != t & M32:
                    return False
            elif isinstance(t, Atom):
                if tag != ATOM or val != self.atom(t):
                    return False
            elif isinstance(t, Flt):
                if tag != FLT or val != t.bits:
                    return False
            elif isinstance(t, ClassRef) and tag == LOC:
                if self.pu.mem.get(val) != (OBJ, self.objaddr(t)):
                    return False
            elif isinstance(t, (Instance, ClassRef)):
                if tag != OBJ or val != self.objaddr(t):
                    return False
            elif isinstance(t, kl0.Template):
                if tag != HVECT or val != self.infovec(t.cid, 'instance'):
                    return False
            else:
                m = self.maps(val)
                o = m.st.get(id(t))
                if o is not None and o[0] == w:
                    continue
                if getattr(t, 'frozen', False):
                    if not self.same_frozen(w, t):
                        return False
                    m.st[id(t)] = (w, t)
                    continue
                if o is not None:
                    self.redeep += 1
                if isinstance(t, (Cons, Vec)):
                    els = self.elements(w, t)
                    if els is None:
                        return False
                    m.st[id(t)] = (w, t)
                    todo += els
                elif isinstance(t, Str):
                    if tag != STRG or self.codes(val) != (t.type, t.code_list()):
                        return False
                    m.st[id(t)] = (w, t)
                else:
                    return False
        return True

    def same_frozen(self, w, t):
        """Does W stand for T, a term blt 3e froze?  HELD (the words from
        202f run on lists, vectors, variables and nested frozen terms,
        2026-12-20): {1d, A}, A the number of variables, A + 1 the term,
        each variable {34, its number}; a heap vector or a frozen term
        inside is the same word as before."""
        if w[0] & 63 != FROZEN:
            return False
        mem, a, num = self.pu.mem, w[1], {}
        todo = [(mem.get(a + 1), Var() if isinstance(t, kl0.FrozenVar) else t)]
        while todo:
            e, x = todo.pop()
            x = deref(x)
            if e is None:
                return False
            if isinstance(x, Var):
                if e[0] & 63 != 0x34 or num.setdefault(e[1], x) is not x:
                    return False
            elif x is t or isinstance(x, Cons) and not getattr(x, 'frozen', False) or isinstance(x, Vec) and not x.heap:
                els = self.elements(e, x)
                if els is None:
                    return False
                todo += els
            elif not self.same(e, x):
                return False
        n = mem.get(a)
        return n is not None and n[0] & 63 == INT and n[1] == len(num)

    def freeze_word(self, t):
        """A {1d, A} block for T, a frozen term the model made (Python, or a
        slot's initial value), in same_frozen's form."""
        mem, num = self.pu.mem, {}

        def body(x):
            x = deref(x)
            if isinstance(x, Var):
                return (0x34, num.setdefault(id(x), len(num)))
            if not (x is t or isinstance(x, Cons) and not getattr(x, 'frozen', False)
                    or isinstance(x, Vec) and not x.heap):
                return self.encode(x)
            es, n = [body(e) for e in x.args], len(x.args)
            long = not isinstance(x, Cons) and n > 6
            b = self.host(n + long) if n else 0
            if long:
                mem[b] = (HEAD, n)
            for i, e in enumerate(es):
                mem[b + long + i] = e
            return (LIST if isinstance(x, Cons) else SVECT if long else 0x10 | n, b)
        w, a = body(Var() if isinstance(t, kl0.FrozenVar) else t), self.host(2)
        mem[a], mem[a + 1] = (INT, len(num)), w
        self.st[id(t)] = ((FROZEN, a), t)
        return (FROZEN, a)

    def elements(self, w, t):
        """[(word, element)] of structure W against T's elements already
        filled (write mode: the model's cursor S); None if not its shape."""
        tag, a = w[0] & 63, w[1]
        mem = self.pu.mem
        n = len(t.args)
        if isinstance(t, Cons):
            if tag != LIST:
                return None
        elif tag in (SVECT, HVECT):
            h = mem.get(a)
            if h is None or h[0] & 63 != (HEAD if n or tag == SVECT else 0xf) or h[1] != n:     # 2698: size 0
                return None
            a += 1
        elif tag != 0x10 | n:
            return None
        s = self.m.S
        k = s[1] if s is not None and s[0] is t.args and len(s) > 2 else n
        out = []
        for i in range(k):
            e = mem.get(a + i)
            if e is None:
                return None
            out.append((self.cellword(a + i, e), t.args[i]))
        return out

    @staticmethod
    def cellword(a, e):
        return (REF, a) if e[0] & 63 in (GUNDF, LUNDF) else e

    def codes(self, a):
        """(element type, codes) of the string descriptor at A."""
        h = self.pu.mem.get(a)
        if h is None:
            return None
        bits = 1 << (h[1] >> 24 & 7)
        n = h[1] & 0xffffff
        per, out = 32 // bits, []
        first, a = 0, a + 1
        if h[0] & 63 == 0xf:
            # a shared substring (subSTR, 162a-164a, HELD): {0f, bit offset
            # << 27 | type << 24 | length}, {06, the first data word}
            first, a = (h[1] >> 27) // bits, self.pu.mem[a][1]
        for i in range(first, first + n):
            w = self.pu.mem.get(a + i // per)
            if w is None:
                return None
            out.append(w[1] >> (32 - bits * (i % per + 1)) & ((1 << bits) - 1))
        return bits, out

    def barrier(self, t):
        return self.top_choice(t.b)

    def top_choice(self, n):
        for ch in reversed(self.m.stack[:n]):
            a = self.ctx.choices.get(id(ch))
            if a is None:
                raise Diff('a choice point the held words did not make')
            if a[0]:
                return a[0]
        return LSTK

    def objaddr(self, t):
        if isinstance(t, ClassRef):
            o = self.clsobj.get(t.cid)
            if o is None:
                o = self.clsobj[t.cid] = self.new_obj(t.cid, 'class', None)
            return o
        o = self.st.get(id(t))
        if o is None:
            a = self.new_obj(t.cid, 'instance', t)
            return a
        return o[0][1]

    def new_obj(self, cid, sec, inst):
        """OURS layout, as 03a0-03ba and 10b0-10d4 read it: [a] = {18, the
        class's information vector}, the slots from a + 1."""
        n = 512 if inst is None else len(inst.slots)
        a = self.obj_top
        self.obj_top += n + 2
        lo = self.pu.mem.lo
        if inst is not None:
            self.st[id(inst)] = ((OBJ, a), inst)
        lo[a] = (HVECT, self.infovec(cid, sec))
        rec = [inst if inst is not None else cid, a, []]
        self.objs.append(rec)
        self.sync_obj(rec)
        return a

    def infovec(self, cid, sec):
        v = self.info.get((cid, sec))
        if v is None:
            v = self.info[(cid, sec)] = self.obj_top
            self.obj_top += 8
            lo = self.pu.mem.lo
            lo[v] = (HEAD, 6)
            # element 0: {1e, the slot count} for an instance (F6
            # fourteenth: nwOBJ 2395-2398 reads it, tests its tag against
            # 1e at 2397 and takes the count + 1 as the object's size;
            # HELD words, run.  That the word holds the slot count is
            # INFERENCE, from the size nwOBJ allocates); the class's own
            # vector keeps {0, 0} (OURS: no held word made here reads it)
            lo[v + 1] = (INT, 0)
            if sec == 'instance' and 'template_int' not in INJ:
                lo[v + 1] = (TEMPLATE, len(self.m.lib.build(cid).instance_slots) + ('template_count_plus1' in INJ))
            lo[v + 2] = lo[v + 4] = (INT, 15)
            for k, which in ((3, 'm'), (5, 's')):
                t = self.obj_top
                self.obj_top += 0x2000
                self.tables[(cid, sec, which)] = (t, {})
                lo[v + k] = (HVECT, t)
                lo[t] = (HEAD, 0x2000)
                self.fill(t, {})
        return v

    def fill(self, t, d):
        """The hash table at T: t + 1 + h = count << 16 | offset, the keys
        and values from there (the held search's layout)."""
        lo = self.pu.mem.lo
        rows = collections.defaultdict(list)
        for k, v in d.items():
            rows[k[1] & 15].append((k, v))
        p = t + 32
        for h in range(16):
            lo[t + 1 + h] = (INT, len(rows[h]) << 16 | (p - (t + 1 + h)))
            for k, v in rows[h]:
                lo[p], lo[p + 1] = k, v
                p += 2
            p += 2              # the search reads one pair ahead
            lo[p - 2] = lo[p - 1] = (INT, 0)

    def table_add(self, cid, sec, which, key, val):
        self.infovec(cid, sec)
        t, d = self.tables[(cid, sec, which)]
        if d.get(key) != val:
            d[key] = val
            self.fill(t, d)

    def sync_obj(self, rec):
        """Write the slots the model changed itself into the object."""
        o, a, seen = rec
        slots = o.slots if isinstance(o, Instance) else (self.m.class_slots.get(o) or ())
        for i, v in enumerate(slots):
            if i >= len(seen):
                seen.append(None)
            if v is None or (seen[i] is v):
                continue
            seen[i] = v
            self.pu.mem[a + 1 + i] = self.encode(v)

    def host(self, n):
        a = self.host_top
        self.host_top += n
        return a

    def encode(self, t):
        """A word for the model's term T, built in lo memory if the PU has
        none (OURS: the model made it)."""
        t = deref(t)
        mem = self.pu.mem
        if isinstance(t, Var):
            a = self.owner(t)
            if a is None:
                a = self.host(1)
                mem[a] = (GUNDF, a)
                self.pair(t, a)
            return (REF, a)
        if isinstance(t, Barrier):
            return (REF, self.barrier(t))
        if isinstance(t, int):
            return (INT, t & M32)
        if isinstance(t, Atom):
            return (ATOM, self.atom(t))
        if isinstance(t, Flt):
            return (FLT, t.bits)
        if isinstance(t, (Instance, ClassRef)):
            return (OBJ, self.objaddr(t))
        if isinstance(t, kl0.Template):
            return (HVECT, self.infovec(t.cid, 'instance'))
        o = (self.ctx.st.get(id(t)) if self.ctx else None) or self.st.get(id(t))
        if o is not None:
            return o[0]
        if getattr(t, 'frozen', False):
            return self.freeze_word(t)
        if isinstance(t, (Cons, Vec)):
            n = len(t.args)
            if isinstance(t, Cons):
                a = self.host(2)
                w = (LIST, a)
            elif t.heap:
                a = self.host(n + 1)
                mem[a] = (HEAD, n)
                w = (HVECT, a)
                a += 1
            elif 0 < n <= 6:
                a = self.host(n)
                w = (0x10 | n, a)
            elif n == 0:
                a, w = 0, (0x10, 0)
            else:
                a = self.host(n + 1)
                mem[a] = (HEAD, n)
                w = (SVECT, a)
                a += 1
            self.st[id(t)] = (w, t)
            for i, e in enumerate(t.args):
                d = deref(e)
                if isinstance(d, Var) and self.owner(d) is None:
                    mem[a + i] = (GUNDF, a + i)
                    self.pair(d, a + i)
                else:
                    mem[a + i] = self.encode(d)
            return w
        if isinstance(t, Str):
            codes, bits = t.code_list(), t.type
            per = 32 // bits
            a = self.host(1 + (len(codes) + per - 1) // per)
            mem[a] = (HEAD, {1: 0, 8: 3, 16: 4, 32: 5}[bits] << 24 | len(codes))
            for i, x in enumerate(self.strwords(t)):
                mem[a + 1 + i] = (INT, x)
            self.st[id(t)] = ((STRG, a), t)
            return (STRG, a)
        a = self.host(1)        # a term with no decided KL0 form: a handle
        self.st[id(t)] = ((K0.OPAQUE, a), t)
        return (K0.OPAQUE, a)

    # -- contexts ------------------------------------------------------------
    def enter(self, m):
        """The machine M's context is the running one from here."""
        self.m = m
        if self.ctx is not None and self.ctx.trail is m.trail:
            return
        for c in self.ctxs:
            if c.trail is m.trail:
                return self.switch(c)
        c = Ctx(m.trail)
        self.ctxs.append(c)
        self.ctx_made += 1
        self.switch(c)
        pu = self.pu
        pu.mem.hi[LSTK] = (0x26, 0)
        alt = self.addr(m.stack[0].alt) if m.stack else BASE_ALT
        cont = self.addr(m.cont) if m.cont else HALT
        for k, w in enumerate(((INT, TRAIL), (REF, GSTK), (CADR, alt), (0x34, 1), (REF, LSTK + 12),
                               (CADR, cont), (INT, 0))):
            pu.mem.hi[LSTK + 1 + k] = w
        # the environment that stands for the model's None
        pu.mem.hi[LSTK + 8] = (0x26, LSTK + 12)
        pu.mem.hi[LSTK + 9], pu.mem.hi[LSTK + 10] = (CADR, cont), (REF, LSTK)
        pu.mem.hi[LSTK + 11] = (0x34, 1)
        pu.r.update({1: (REF, GSTK), 2: (REF, GSTK), 4: (CADR, 0), 7: (REF, 0), 0x0e: (REF, 0), 6: (0, 0),
                     0x10: (REF, LSTK + 12), 0x11: (CADR, cont), 0x12: (REF, LSTK), 0x13: (REF, GSTK),
                     0x14: (0x34, 1), 0x1d: (REF, LSTK + 12), 0x1f: (REF, TRAIL)})
        pu.w[0x1f] = (INT, W1F)
        # the heap: R1c its top, [32] its free words (nwSTRG 2350-2360,
        # nwHVCT 265a-2676), one for every process
        if HEAPFREE not in pu.mem.lo:
            pu.mem.lo[HEAPFREE] = (INT, 0x1000000)
            # the interrupt words (44c0-44c8, 45b9-45c0): no masks, none pending
            for a in list(range(1, 0x20)) + [0x30]:
                pu.mem.lo[a] = (INT, 0)
            pu.r[0x1c] = (REF, HEAP0)
            pu.r[0x1b] = (REF, 0)       # 72bc's count of the words taken
        pu.flags.update({'COL': False, 'SUSPF': True, 'PMPF': False, 'WMODE': False, 'exsw00': False,
                         'sw00': False, 'sw01': False, 'sw02': False, 'CGCF': False, 'interrupt': False, 'ASAVE': ()})
        for ch in m.stack:
            c.choices[id(ch)] = (LSTK, ch, 0, ())
        if m.env is not None:
            raise Gap('a context that starts inside an environment')
        self.pos = self.addr(m.pc)
        self.registers()

    def switch(self, c):
        pu = self.pu
        if self.ctx is not None:
            o = self.ctx
            o.an, o.r, o.w, o.flags, o.trb, o.pos = pu.an, pu.r, pu.w, pu.flags, pu.trb, self.pos
        self.ctx = c
        pu.mem.hi = c.hi
        heap = pu.r.get(0x1c), pu.r.get(0x1b)
        if not c.r:
            base = CPU.__new__(CPU)     # a fresh register file as KL0PU.__init__ seeds it
            c.r = {n: STALE for n in range(32)}
            c.w = {n: STALE for n in range(32)}
            for z in PU.RULES['zero_regs']:
                c.r[z] = (0, 0)
            del base
        pu.an, pu.r, pu.w, pu.flags, pu.trb = c.an, c.r, c.w, c.flags, c.trb
        if heap[0] is not None and not PU.is_stale(heap[0]):
            pu.r[0x1c], pu.r[0x1b] = heap       # one heap
        self.pos = getattr(c, 'pos', None)

    def leave(self, m):
        """A sub-machine (or a finished run) is gone: drop its context."""
        self.ctxs = [c for c in self.ctxs if c.trail is not m.trail]

    def registers(self):
        """Write every argument register from the model (OURS)."""
        for i, t in self.m.x.items():
            self.pu.an[i] = self.encode(t)
        self.ctx.seen.clear()
        self.ctx.dead.clear()

    # -- one held instruction ------------------------------------------------
    def cellrun(self, pos, cell, ours=False, limit=200000):
        """Run the instruction word CELL at POS; -> the next address."""
        pu = self.pu
        pu.trace, pu.cycles, pu.writes, pu.sreg_log, pu.mcf_log = [], [], [], [], []
        pu.mstk, pu.alf, pu.alf_ovf, pu.alu_prev, pu.alu_seen_prev = [], None, None, None, None
        pu.tdar = pu.cond = None
        pu.pc, pu.ir = pos, cell
        pu.r[4] = (CADR, pos + 1)
        idx = (0x100 if cell[0] == 0x21 else 0) | cell[1] >> 24
        save = (dict(pu.an), dict(pu.r), dict(pu.w), dict(pu.flags), list(pu.trb))
        pu.mem.undo = []
        try:
            upc = sstage(pu, idx, cell[1])
            n = pu.run(upc, limit)
        except (Gap, PU.Unmodelled, Diff, KeyError) as e:
            self.trail_upc = [a for a, _ in pu.trace][-12:]
            pu.an, pu.r, pu.w, pu.flags, pu.trb = save
            c = self.ctx
            c.an, c.r, c.w, c.flags, c.trb = save
            for m, a, old in reversed(pu.mem.undo):
                if old is None:
                    m.pop(a, None)
                else:
                    m[a] = old
            if isinstance(e, Diff):
                raise
            raise Gap(str(e) if not isinstance(e, KeyError) else 'memory %x never written' % e.args[0]
                      if isinstance(e.args[0], int) else repr(e))
        finally:
            pu.mem.undo = None
        self.trail_upc = [a for a, _ in pu.trace]
        self.upcs.update(self.trail_upc)
        if ours:
            self.ours_words += n
        else:
            self.words += n
        # R04 (the advance): the held words that end on the same word as they
        # write R04 leave the address after the target (the set-up stage has
        # taken the target already), an earlier word the target itself
        last = pu.cycles[-1]
        if isinstance(pu.r[4], PU._Poison):
            raise Gap('R04 was never written by this instruction')
        r4 = pu.r[4][1]
        ended = any(k == ('R', 4) for k, _ in last['reg_writes'])
        if ended and 'r04_plain' not in INJ:
            return r4 - 1
        if any(k == ('R', 4) for c in pu.cycles for k, _ in c['reg_writes']):
            return r4
        return pos + 1

    def two_cells(self, cell):
        return False


# --------------------------------------------------------------------------
def kind_of(c):
    if c[1] in (0x20, 0x21):
        return K0.pu_store.stores().mnemonic((0x100 if c[1] == 0x21 else 0) | c[3] >> 24)
    if c[1] == 0x60:
        return 'PATOM' if c[2] & 0x80 else 'UATOM' if c[2] == 0x4c else 'GATOM'
    return 'table'


SENDS = (0x73, 0x74, 0x75)
# FINDING 1: a store into a slot or a heap vector whose value is a list, a stack
# vector or an unbound variable takes the exception 682c with code 2
# (137f-138f).  TM-388 (PDF p110, p138) prints the same rule: such a value
# `cannot be saved in a slot'.  A list (decision F6-22) and an unbound variable
# (F6-47, 2026-12-20): kl0.py refuses it too, and both sides must
# (both_refuse).  A stack vector kl0.py still stores (CAL's held text does):
# the model's effect stands for both sides there, each one counted (none on the
# boot, none in the census).
HEAPSTORE = ('stSLOT', 'stFRST', 'stSCND', 'stVelm')
# melt/2 of a list or stack vector that is not frozen (F6-45): the same trap
TRAPS = HEAPSTORE + ('MELT', 'stsubVC')
LOCALS = (0x60, 0x61, 0x62, 0x6c)
YSTORE = (0x20, 0x21, 0x24, 0x25, 0x2c, 0x2e, 0x3c, 0x40, 0x42, 0x44, 0x46)
# a gap may be stepped over (look-ahead) only where the model's change is in
# registers, variables, environment cells and slots, not in the stacks
CONTROL = set(range(0xc0, 0xc6)) | set(range(0xd0, 0xe6)) | {0x5f, 0x6e, 0xf0, 0xf1, 0xfe} | set(range(0x60, 0x7f))


def step(self, m):
    """One step of the model M and the PU's own."""
    pu = self.pu
    code, off = m.pc
    self.m = m
    if self.limit is not None and self.n >= self.limit:
        raise Stop('the limit of %d instructions' % self.limit)
    at = self.addr(m.pc)
    if self.pos != at:
        raise Diff('next instruction: the PU at %s, the model at %s' % (self.show(self.pos), self.show(at)))
    ctx = self.ctx
    if isinstance(code, Syn):
        return self.syn_step(m, code, off, at)
    cell = code.cells.get(off)
    self.where = '%s @%x' % (code.id, off)
    if cell is None:
        return m.exec1()
    op = cell[3] >> 24 if cell[1] == 0x20 else None
    kind = kind_of(cell)
    # -- the model first (it names a send's target); what it changed is kept
    tl, env, stack, S0 = len(m.trail), m.env, list(m.stack), m.S
    s0 = S0[1] if S0 is not None else None
    ys = list(env.y) if env is not None else ()
    tail = m.trail[stack[-1].trail:] if stack else m.trail[:]
    self.failed = self.entered = None
    xs = dict(m.x)
    mc = sum(self.models.values())
    given = given_cut(self, m, code, off, cell)
    try:
        m.exec1()
    except kl0.Trapped:
        if kind.split()[-1] in TRAPS:
            self.both_refuse(m, cell, xs, at, kind)
        raise
    except kl0.Refusal as e:
        if e.cause == 'frozen list':
            self.not_a_list(m, code, off, cell, at, kind)
        raise
    if self.ctx is not ctx:
        # the model switched processes inside the instruction, or ran a
        # sub-machine: back to this context
        if ctx in self.ctxs:
            self.switch(ctx)
        self.m = m
    if cell[1] == 0x21 and cell[3] >> 24 == 0x99 and self.chg_pending is not None:
        # change_process (blt 99, F6 fifteenth): the held chgPROC switches
        # the PU to the process kl0.py's change_process went to
        kl0_chg.switch(self, m, at, cell)
        self.kinds[kind] += 1
        self.n += 1
        return
    nxt = m.pc
    if op in SENDS:
        self.prepare_send(m, code, off, cell, xs, nxt)
    if self.slot_kind(cell):
        self.prepare_slot(m, cell, xs)
    r2, rd = pu.r[2][1], pu.r[0x1d][1]
    heap0 = (pu.r.get(0x1c), pu.mem.lo.get(HEAPFREE))
    try:
        w = self.pu.mem.lo.get(at)
        if w is None:
            raise Gap('cell of tag %02x' % cell[1])
        pos = self.cellrun(at, w) if given is None else given()
    except Gap as e:
        val = deref(xs.get(cell[3] & 255 if kind.split()[-1] in ('stSLOT', 'stVelm') else cell[3] >> 8 & 255))
        refused = (kind.split()[-1] in HEAPSTORE and str(e).startswith('682c')
                   and isinstance(val, Vec) and not val.heap)
        (self.refused if refused else self.gaps)[(kind, str(e))] += 1
        if refused:
            self.values[type(val).__name__] += 1
        if not (self.ahead or refused) or op in CONTROL:
            raise Gap('%s %s: %s [%s]' % (self.where, kind, e, ' '.join('%04x' % a for a in self.trail_upc[-6:])))
        self.sync(m, tl, xs, env, ys)
        self.pos = self.addr(nxt)
        if self.failed:
            raise Gap('%s %s: the model fails at an instruction stepped over' % (self.where, kind))
        self.after(m, op, kind, stack, env, ys, tl, (), None, r2, rd, S0, s0, gap=True)
        return
    if op in (0xc7, 0xc8, 0xc9) and pos != self.addr(nxt):
        nxt = self.whole_chain(m, code, off, cell, xs, nxt, pos)
    self.kinds[kind] += 1
    self.n += 1
    if self.n == 60 and INJ & SEEDS:
        self.seed()
    writes = [(a, d) for _u, a, d in pu.writes]
    if op in SENDS and self.direct is None:
        # (the barrier it left in A_arity: no register of the model's)
        n = code.cells[off + 1][2]
        if n in m.x:
            self.ctx.dead[n] = (pu.an[n], id(m.x[n]))
        # the method is not one predicate: the PU is at the entry the class
        # table gave; what stands there acts for both sides
        if pos != self.entry:
            raise Diff('%s %s: the held dispatch went to %x, not the entry %x' % (self.where, kind, pos, self.entry))
        self.pos = pos
        if isinstance(nxt, tuple) and isinstance(nxt[0], Syn) and nxt[1] == 0:
            self.pos = self.addr(nxt)
        else:
            self.model_call(m, tl, xs, env, ys)
        if self.chg_pending is not None:
            raise Diff('%s: kl0.py switched processes in a model call; change_process runs at a Syn step only'
                       % self.where)
        if self.ctx.trail is not m.trail:
            self.enter(m)
        return
    self.pos = pos
    if cell[1] == 0x21 and cell[3] >> 24 == 0x1e:
        self.made(m, cell, heap0)
    elif self.slot_kind(cell) and cell[3] >> 24 == 0x2f:
        self.kernel_slot(m, cell)
    self.after(m, op, kind, stack, env, ys, tl, writes, tail, r2, rd, S0, s0)


def made(self, m, cell, heap0):
    """After new_object/2 (blt 1e) ran on the held words (F6 fourteenth):
    the model's new instance is the object the PU made, and the object is
    what nwOBJ makes: word 0 {18, the template}, every slot 0, the heap top
    R1c stepped by its size and the free words [32] down by it."""
    a = cell[3] >> 16 & 255
    inst, w = deref(m.x[a]), self.pu.an.get(a)
    if not isinstance(inst, Instance) or w is None or w[0] & 63 != OBJ:
        raise Diff('%s new_object: A%d is %s, the model has %r' % (self.where, a, w, inst))
    mem, n = self.pu.mem, len(inst.slots)
    tv = self.infovec(inst.cid, 'instance')
    top, free = heap0
    got = [mem.get(w[1] + i) for i in range(n + 1)]
    want = [(HVECT, tv)] + [(INT, 0)] * n
    if got != want:
        raise Diff('%s new_object: the object at %x is %s, nwOBJ makes %s' % (self.where, w[1], got, want))
    if w[1] != top[1] or self.pu.r[0x1c][1] != top[1] + n + 1 or \
            mem.lo.get(HEAPFREE) != (INT, (free[1] - n - 1) & M32):
        raise Diff('%s new_object: R1c %s -> %s, [32] %s -> %s, the object %x of %d words' % (
            self.where, top, self.pu.r[0x1c], free, mem.lo.get(HEAPFREE), w[1], n + 1))
    if 'nwobj_top_restored' in INJ:
        self.pu.r[0x1c] = top       # the injection: as if nwOBJ left the heap top
    self.st[id(inst)] = (w, inst)
    self.objs.append([inst, w[1], list(inst.slots)])
    self.kobjs[id(inst)] = self.objs[-1]


def kernel_slot(self, m, cell):
    """After set_slot/3 (blt 2f) on an object the kernel made: the slot's
    word is the model's value.  Then the value counts as written, so the
    sync after a Python model does not write it again."""
    v = cell[3]
    obj = deref(m.x.get(v >> 16 & 255))
    rec = self.kobjs.get(id(obj))
    if rec is None or rec[0] is not obj:
        return
    _co, _sec, k = m.slot_index(obj, deref(m.x[v >> 8 & 255]).name)
    e = self.pu.mem.get(rec[1] + 1 + k)
    if e is None or not self.same(self.cellword(rec[1] + 1 + k, e), obj.slots[k]):
        raise Diff('%s set_slot: slot %d of %x is %s, the model has %r' % (self.where, k, rec[1], e, obj.slots[k]))
    rec[2][k] = obj.slots[k]


def slot_kind(self, cell):
    return cell[1] == 0x21 and cell[3] >> 24 in (0x27, 0x2f)


def prepare_slot(self, m, cell, xs):
    """The class's slot table holds the slot this instruction names (OURS:
    the loader's numbers)."""
    v = cell[3]
    obj, name = deref(xs[v >> 16 & 255]), deref(xs[v >> 8 & 255])
    if not isinstance(obj, (Instance, ClassRef)) or not isinstance(name, Atom):
        return
    co, sec, k = m.slot_index(obj, name.name)
    self.objaddr(obj)
    self.table_add(obj.cid, sec, 's', (ATOM, self.atom(name)), (INT, k))
    if v >> 24 == 0x27 and sec == 'class':
        for rec in self.objs:
            if rec[0] == obj.cid:
                self.sync_obj(rec)


def prepare_send(self, m, code, off, cell, xs, nxt):
    """The receiver's method table holds the selector and where it goes."""
    sel = code.cells.get(off + 1)
    self.target(m, deref(xs[cell[3] >> 16 & 255]), code.sym(sel[3]), sel[2], nxt)


def target(self, m, recv, name, arity, nxt):
    sec = 'class' if isinstance(recv, ClassRef) else 'instance'
    self.direct = None
    self.objaddr(recv)
    if self.entered is not None and not isinstance(nxt[0], Syn) and nxt[0].preds.get(nxt[1]) is self.entered \
            and (self.entered.name, self.entered.arity) == (name, arity) and not self.modelled:
        self.direct = self.addr(nxt)
        val = (CODE, self.direct)
    else:
        key = ('entry', recv.cid, sec, name, arity)
        b = self.syn_base.get(key)
        if b is None:
            b = self.syn_base[key] = self.stub_top
            self.stub_top += OP_CELLS
        self.entry = b
        val = (CODE, b)
    self.table_add(recv.cid, sec, 'm', (ATOM, arity << 24 | self.atom(name)), val)


def model_call(self, m, tl, xs, env, ys):
    """What the model did in Python stands for the method; then the held
    PROC or FAIL goes back."""
    if self.ctx.trail is not m.trail:
        return
    self.sync(m, tl, xs, env, ys)
    nxt = m.pc
    if self.entered is not None and not self.failed and isinstance(nxt, tuple) and not isinstance(nxt[0], Syn) \
            and nxt[0].preds.get(nxt[1]) is self.entered:
        self.registers()        # class `class`'s refute/3: another method, its arguments moved
        self.pos = self.addr(nxt)
        self.ours['refute'] += 1
        return
    self.ours['model return'] += 1
    self.pos = self.cellrun(self.pos, (0x20, 0xfe000000 if self.failed else 0xf0000000), ours=True)
    self.check(m)


def sync(self, m, tl, xs, env, ys):
    """Write the model's own changes into the PU's state (OURS)."""
    pu = self.pu
    if not self.failed:
        for v in m.trail[tl:]:
            if not isinstance(v, Var):
                raise Gap('a hook')
            a = self.owner(v)
            if a is None:
                continue
            old, cell = self.find((REF, a))
            if old[0] & 63 not in (GUNDF, LUNDF):
                continue
            new = self.encode(v)
            if new == (REF, cell) or new == (REF, old[1]):
                continue
            pu.trb.append(cell if cell is not None else a)
            top = pu.r[0x1f]
            pu.mem[top[1]] = old
            pu.r[0x1f] = (top[0], top[1] + 1)
            pu.mem[old[1]] = new
    for i, t in m.x.items():
        if i not in xs or xs[i] is not t:
            pu.an[i] = self.encode(t)
            self.ctx.dead.pop(i, None)
    if env is not None:
        a = self.ctx.frames.get(id(env))
        for i, t in enumerate(env.y):
            if a is not None and (i >= len(ys) or ys[i] is not t):
                d = deref(t)
                if isinstance(d, Var) and self.owner(d) is None:
                    self.pair(d, a[0] + i)
                    pu.mem[a[0] + i] = (LUNDF, a[0] + i)
                else:
                    pu.mem[a[0] + i] = self.encode(t)
    for rec in self.objs:
        self.sync_obj(rec)
    for t, a in self.strings():
        for i, e in enumerate(self.strwords(t)):
            pu.mem[a + 1 + i] = (INT, e)


SEEDS = {'seed_areg', 'seed_ycell', 'seed_frame'}


def seed(self):
    """One wrong bit on the PU's side (the injections seed_*)."""
    pu = self.pu
    a = pu.r[0x10][1]
    if 'seed_areg' in INJ:
        n = min(pu.an)
        pu.an[n] = (pu.an[n][0], pu.an[n][1] ^ 1)
    elif 'seed_ycell' in INJ:
        pu.mem[a] = (INT, 0x55555)
    else:
        pu.mem[a - 3] = (CADR, pu.mem[a - 3][1] + 1)    # the continuation


def both_refuse(self, m, cell, xs, at, kind):
    """kl0.py refused a store into a slot or a heap vector (a list, F6-22;
    an unbound variable, F6-47) or a melt (F6-45): the held words must take
    the exception 682c on it, code 2."""
    if self.slot_kind(cell):
        self.prepare_slot(m, cell, xs)
    try:
        self.cellrun(at, self.pu.mem.lo[at])
    except Gap as e:
        if str(e).startswith('682c') and 'code (0, 2)' in str(e) or kind.split()[-1] == 'stsubVC' and str(e).startswith('682d'):
            self.trapped[kind] += 1
            return
        raise
    raise Diff('%s %s: kl0.py refuses it, the held words do it' % (self.where, kind))


def not_a_list(self, m, code, off, cell, at, kind):
    """kl0.py refused to read a frozen list (F6-46): the held words must not
    take it as a list, that is, not go where a list goes (the next cell; the
    list target of a switch_on_term)."""
    op = cell[3] >> 24 if cell[1] == 0x20 else None
    to = off + (2 if op == 0xc9 else 3 + (code.cells[off + 2][3] & 0xffff) if op == 0xc6 else 1)
    try:
        pos = self.cellrun(at, self.pu.mem.lo[at])
    except Gap as e:
        if not (str(e).startswith('682c') and 'code (0, 2)' in str(e)):
            raise
        pos = None
    if pos == self.addr((code, to)) and not (op == 0xc9 and _s16(code.cells[off + 1][3]) == 0):
        # (a JNLST whose chain over every clause starts at the list clause has
        # one address for both: 70 of the held 485 at a predicate's start)
        raise Diff('%s %s: kl0.py refuses the frozen list, the held words read it' % (self.where, kind))
    self.trapped[kind] += 1


def whole_chain(self, m, code, off, cell, xs, nxt, pos):
    """FINDING (owner question): JNC, JNVCT and JNLST on a word whose row of
    the held decode column 3 is 12 (a string, a float, an object, a heap
    vector ...) go to the target of an unbound argument, the chain over every
    clause (0d1c, 0cdc, 0d0c); psi/kl0.py goes to its `other' target.  The
    clauses that can match are the same, so the result is; the choice points
    are not.  The model follows the held words here, counted."""
    t = deref(xs[cell[3] >> 16 & 255])
    to = off + 2 + _s16(code.cells[off + 1][3])
    if 'other_target' in INJ or isinstance(t, (Var, Atom, int, Cons)) or pos != self.addr((code, to)):
        return nxt
    self.chains += 1
    m.pc = (code, to)
    return m.pc


def strings(self):
    """[(string, its address)] of the strings the model changed in place
    since the last call, as far as the PU's side holds them."""
    out = []
    for t in CHANGED.values():
        r = self.st.get(id(t)) or self.ctx.st.get(id(t))
        if r is not None:
            out.append((t, r[0][1]))
    CHANGED.clear()
    return out


def strwords(self, t):
    codes, bits = t.code_list(), t.type
    per = 32 // bits
    for i in range(0, len(codes), per):
        x = 0
        for k in range(per):
            x = x << bits | (codes[i + k] if i + k < len(codes) else 0)
        yield x


def after(self, m, op, kind, stack, env, ys, tl, writes, tail, r2, rd, S0, s0, regs=True, gap=False):
    """The comparisons after one instruction."""
    if self.failed and m.pc is None:
        return      # no choice point is left: the call has failed (_drive)
    pu, ctx = self.pu, self.ctx
    # new frames and choice points: named by the registers the held words left
    if op == 0x5f and not gap:
        ctx.frames[id(m.env)] = (pu.r[0x10][1], m.env)
        for i, v in enumerate(m.env.y):
            self.pair(v, pu.r[0x10][1] + i)
    if op in (0xc4, 0xc5, 0xe4, 0xe5) and len(m.stack) == len(stack) + 1 or \
            op in (0xc4, 0xc5, 0xe4, 0xe5) and m.stack and m.stack[-1] not in stack:
        ch = m.stack[-1]
        ctx.choices[id(ch)] = (pu.r[0x12][1] if op in (0xc4, 0xc5) else 0, ch, pu.ir[1] >> 16 & 255, frozenset(ctx.dead))
        if op in (0xe4, 0xe5):
            ctx.touched = set()
    # cells the PU wrote that stand for model variables
    for a, d in writes or ():
        mp = self.maps(a)
        v = mp.cell.get(a)
        if v is None:
            continue
        fresh = r2 <= a < LSTK or rd <= a < TRAIL or \
            (env is not None and op in YSTORE and 0 <= a - ctx.frames[id(env)][0] < len(env.y))
        if fresh and not self.failed:
            del mp.cell[a]
            o = mp.own.get(id(v))
            if o is not None and o[0] == a:
                del mp.own[id(v)]
        elif not self.same((REF, a), v):
            raise Diff('%s %s: the PU wrote %s into %x, the cell of %r' % (self.where, kind, d, a, v))
    # environment cells the instruction wrote
    if env is not None and not gap:
        fa = ctx.frames[id(env)][0]
        for i, t in enumerate(env.y):
            if i >= len(ys) or ys[i] is not t:
                e = pu.mem.get(fa + i)
                if e is None or not self.same(self.cellword(fa + i, e), t):
                    raise Diff('%s %s: Y%d is %s, the model has %r' % (self.where, kind, i, e, t))
    # bindings made, or undone by a failure
    if self.failed:
        for v in tail or ():
            o = self.owner(v) if isinstance(v, Var) else None
            if o is not None and self.freed(o):
                self.unpair(v, o)       # the failure gave its stack back
            elif o is not None and deref(v) is v and not self.same((REF, o), v):
                raise Diff('%s %s: %r is unbound again, its cell %x holds %s' % (
                    self.where, kind, v, o, pu.mem.get(o)))
    else:
        for v in m.trail[tl:]:
            o = self.owner(v) if isinstance(v, Var) else None
            if o is not None and not self.same((REF, o), v):
                raise Diff('%s %s: %r, its cell %x holds %s, the model bound it to %r' % (
                    self.where, kind, v, o, pu.mem.get(o), deref(v)))
    # the strings it changed in place (the gap's own were written by sync)
    for t, a in self.strings():
        if self.codes(a) != (t.type, t.code_list()):
            raise Diff('%s %s: the string at %x is %.80s, the model has %.80s' % (
                self.where, kind, a, self.codes(a), t.code_list()))
    # the structure elements it consumed or filled
    if S0 is not None and s0 is not None and not gap and not self.failed and S0[1] > s0 and len(S0) > 2:
        self.filled(S0, s0, kind)
    if regs:
        self.check(m, failed=self.failed, stack=stack, local=op in LOCALS or op in SENDS)


def filled(self, S0, s0, kind):
    a = getattr(S0[0], 'pu_addr', None) or self.ctx.st.get(('S', id(S0[0])))
    if a is None:
        return
    for i in range(s0, S0[1]):
        e = self.pu.mem.get(a + i)
        if e is None or not self.same(self.cellword(a + i, e), S0[0][i]):
            raise Diff('%s %s: element %d is %s, the model has %r' % (self.where, kind, i, e, S0[0][i]))


def check(self, m, failed=False, stack=None, local=False):
    """Registers: A, R10, R12."""
    pu, ctx = self.pu, self.ctx
    want = ctx.frames[id(m.env)][0] if m.env is not None else LSTK + 12
    if pu.r[0x10][1] != want:
        raise Diff('%s: R10 (environment) %x, the model\'s frame is %x' % (self.where, pu.r[0x10][1], want))
    if m.stack and not pu.flags['COL'] and ctx.choices.get(id(m.stack[-1]), (1,))[0] == 0:
        # the held words made the shallow choice a frame (68f0-6907, before
        # the general unify): its link must be the choice below
        a = pu.r[0x12][1]
        if pu.mem.get(a) != (0x26, self.top_choice(len(m.stack) - 1)):
            raise Diff('%s: the shallow choice is gone and R12 %x is no frame on the choice below' % (
                self.where, a))
        ctx.choices[id(m.stack[-1])] = (a, m.stack[-1]) + ctx.choices[id(m.stack[-1])][2:]
        self.deepened += 1
    want = self.top_choice(len(m.stack))
    if pu.r[0x12][1] != want:
        raise Diff('%s: R12 (choice point) %x, the model\'s youngest is %x' % (self.where, pu.r[0x12][1], want))
    S = m.S
    if S is not None and len(S) > 2 and S[1] == 0 and S is not getattr(self, 'lastS', None):
        self.lastS = S          # a structure being built: its elements lie from the heap top on
        ctx.st[('S', id(S[0]))] = pu.r[2][1]
    seen, dead, an = ctx.seen, ctx.dead, pu.an
    for i, t in m.x.items():
        if i >= 32:
            continue
        w = an.get(i)
        if w is None:
            continue
        k = (w, id(t))
        if seen.get(i) == k:
            continue
        if dead.get(i) == k:
            continue
        if self.same(w, t):
            seen[i] = (w, id(t), ) if False else k
            ctx.keep = t
            dead.pop(i, None)
            continue
        if failed and i < self.nargs(m) and i not in ctx.choices[id(m.stack[-1])][3]:
            raise Diff('%s: after the failure A%d is %s, the model has %r' % (self.where, i, self.describe(w), t))
        if failed or (local and isinstance(t, Barrier)):
            # a failure restores the registers the choice point saved (the
            # model keeps all of them); a local call leaves no barrier
            dead[i] = k
            self.dropped += 1
            continue
        raise Diff('%s: A%d is %s, the model has %r' % (self.where, i, self.describe(w), t))


def nargs(self, m):
    """The argument registers the choice point failed to had saved (its
    try's operand n)."""
    if not m.stack:
        return 0
    return self.ctx.choices[id(m.stack[-1])][2]


def describe(self, w):
    try:
        e, a = self.find(w)
    except Diff as x:
        return '%s (%s)' % (w, x)
    return '{%02x, %x}%s' % (w[0], w[1], '' if e == w else ' -> {%02x, %x}' % (e[0], e[1]))


class Stop(Exception):
    pass


# The cuts by which psi/espc.py leaves a primary, as the held compiler writes
# them (gap G1, 2026-12-27): opcode -> (the cut to the barrier in A_arity, the
# cell after it).  MEASURED (psi/method_cuts.py): the eleven held packages'
# primaries have dc / dd / de only, their demons and locals d0-d6 only.  On
# the held words d0-d6 cut to the predicate's own entry (0c3c: the frame's
# saved R12), so a primary cannot drop the next class's with them.
GIVEN = {0xd0: (0xdc, None), 0xd2: (0xdc, 0xf0), 0xd5: (0xdc, 0xfe),
         0xd1: (0xdd, None), 0xd3: (0xde, None), 0xd4: (0xde, 0xf1), 0xd6: (0xde, 0xfe)}


def given_cut(self, m, code, off, cell):
    """For a cut of GIVEN in a primary: what runs it as the held compiler's
    cells, the barrier kl0.py cuts to in A_arity (the held code keeps it in a
    Y register and loads it; OURS here, espc keeps none).  Else None."""
    op = cell[3] >> 24 if cell[1] == 0x20 else None
    if op not in GIVEN:
        return None
    pred = code.preds[max(p for p in code.preds if p <= off)]
    if pred.role != 'primary':
        return None
    cut, then = GIVEN[op]
    env = cut != 0xdc
    a, at, pu = cell[3] >> 16 & 255, self.addr((code, off)), self.pu
    bar = (REF, self.top_choice(m.env.b0 if env else m.b0))
    n = len(m.env.y) if env else 0

    def run():
        old = pu.an.get(pred.arity)
        pu.an[pred.arity] = bar
        pos = self.cellrun(at, (0x20, cut << 24 | pred.arity << 16 | n << 8))
        if old is None:
            pu.an.pop(pred.arity, None)
        else:
            pu.an[pred.arity] = old
        return pos if then is None else self.cellrun(at, (0x20, then << 24 | (a << 16 if then == 0xf1 else 0)))
    return run


# -- a combined method's steps, as KL0 cells of OURS --------------------------
def syn_step(self, m, code, off, at):
    op = code.ops[off]
    k = op[0]
    self.where = '%s step %d %s' % (code.id, off, k)
    tl, env, stack = len(m.trail), m.env, list(m.stack)
    ys = list(env.y) if env is not None else ()
    tail = m.trail[stack[-1].trail:] if stack else m.trail[:]
    xs = dict(m.x)
    ctx = self.ctx
    self.failed = self.entered = None
    m.exec1()
    self.ours[k] += 1
    if self.ctx is not ctx and ctx in self.ctxs:
        self.switch(ctx)
    self.m = m
    pu = self.pu
    n = op[1] if k in ('save', 'restore') else 0

    def cell(v, pos=at):
        return self.cellrun(pos, (0x20, v), ours=True)
    if self.ctx.trail is not m.trail:
        # a process switch (Python): the other context goes on; under
        # KERNEL_CHG on the held chgPROC (F6 fifteenth, kl0_chg.switch)
        if self.chg_pending is not None:
            return kl0_chg.switch(self, m, at)
        self.enter(m)
        if self.pos != self.addr(m.pc):
            self.pos = self.addr(m.pc)
        return
    if k == 'save':
        cell(0x5f000000 | n << 16)
        fa = pu.r[0x10][1]
        ctx.frames[id(m.env)] = (fa, m.env)
        for i in range(n):
            cell(0x20000000 | i << 16 | i << 8)
        for i in range(n):
            self.maps(fa + i).cell.pop(fa + i, None)
            if not self.same(self.cellword(fa + i, pu.mem[fa + i]), m.env.y[i]):
                raise Diff('%s: Y%d' % (self.where, i))
    elif k == 'restore':
        for i in range(n):
            cell(0xa2000000 | i << 16 | i << 8)
    elif k == 'call':
        # the call itself (OURS: no held cell calls another class's code
        # by address), then the predicate's held cells
        pu.r[0x11] = (CADR, at + OP_CELLS)
        pu.r[0x14] = (pu.r[0x14][0], pu.r[0x14][1] + 1)
        # the barrier kl0 gives the part: the youngest choice point, or for a
        # part of kl0.METHOD_CUT the one there was at the send
        pu.an[self.entered.arity] = (REF, self.barrier(m.x[self.entered.arity]))
        pu.flags['SUSPF'] = True
    elif k == 'isend':
        # the idle interrupt's :put (OURS): the arguments, then the held
        # send word on a cell of OURS
        _k, recv, name, args = op
        nxt, n = m.pc, len(args) + 1
        for i, t in enumerate(list(args) + [recv]):
            pu.an[i] = self.encode(t)
        ctx.seen.clear()
        ctx.dead.clear()
        self.target(m, recv, name, n, nxt)
        pu.mem.lo[at + 1] = (ATOM, n << 24 | self.atom(name))
        pos = cell(0x73000000 | n - 1 << 16 | n << 8)
        pu.r[0x11] = (CADR, at + OP_CELLS)
        if self.direct is None:
            if pos != self.entry:
                raise Diff('%s: the held dispatch went to %x' % (self.where, pos))
            self.pos = pos
            if isinstance(nxt, tuple) and isinstance(nxt[0], Syn) and nxt[1] == 0:
                self.pos = self.addr(nxt)
            else:
                self.model_call(m, tl, xs, env, ys)
            return
        self.pos = pos
        if pos != self.addr(nxt):
            raise Diff('%s: the held dispatch went to %x' % (self.where, pos))
        return self.after_syn(m, tail, stack)
    elif k in ('try', 'retry'):
        d = self.addr((code, op[1])) - (at + (3 if k == 'try' else 2))
        nargs = max([i for i in m.x if i < 32] + [-1]) + 1
        unmatched = frozenset(ctx.dead)
        cell((0xc4000000 | nargs << 16 if k == 'try' else 0xc2000000) | d & 0xffff)
        if k == 'try':
            ctx.choices[id(m.stack[-1])] = (pu.r[0x12][1], m.stack[-1], nargs, unmatched)
    elif k == 'trust':
        cell(0xc0000000)
    elif k == 'fail':
        self.pos = cell(0xfe000000)
        return self.after_syn(m, tail, stack)
    elif k == 'return':
        self.pos = cell(0xf1000000 | 8 + len(env.y) << 16)
        return self.after_syn(m, tail, stack)
    elif k == 'new' and kl0.KERNEL_NEW[0]:
        # the kernel's new (F6 fourteenth): its four arguments (OURS: the
        # model's initial values, the class's template), then a call of
        # make/4, the kernel's ESP on the held words
        if self.failed:
            self.pos = cell(0xfe000000)
            return self.after_syn(m, tail, stack)
        for i in range(4):
            pu.an[i] = self.encode(m.x[i])
        ctx.seen.clear()
        ctx.dead.clear()
        self.knew += 1
        pu.r[0x11] = (CADR, at + OP_CELLS)
        pu.r[0x14] = (pu.r[0x14][0], pu.r[0x14][1] + 1)
        pu.an[self.entered.arity] = (REF, pu.r[0x12][1])
        pu.flags['SUSPF'] = True
    elif k == 'new':
        self.models['new %s' % op[1]] += 1
        self.sync(m, tl, xs, env, ys)
        if self.failed:
            self.pos = cell(0xfe000000)
            return self.after_syn(m, tail, stack)
    elif k in ('jump', 'halt', 'yield', 'ifdead'):
        pass
    else:
        raise Gap('%s: no form' % self.where)
    self.pos = self.addr(m.pc)
    self.after_syn(m, tail, stack)


def after_syn(self, m, tail, stack):
    if self.failed:
        for v in tail:
            o = self.owner(v)
            if o is not None and self.freed(o):
                self.unpair(v, o)
            elif o is not None and deref(v) is v and not self.same((REF, o), v):
                raise Diff('%s: %r is unbound again, its cell holds %s' % (self.where, v, self.pu.mem.get(o)))
    self.check(m, failed=self.failed, stack=stack, local=True)


for _f in (seed, both_refuse, not_a_list, whole_chain, strings, strwords, step, made, kernel_slot, slot_kind, prepare_slot, prepare_send, target, model_call, sync, after, filled, check, nargs, describe, syn_step,
           after_syn):
    setattr(Lock, _f.__name__, _f)


# --------------------------------------------------------------------------
# psi/kl0.py under the lock
LOCK = [None]


def _drive(self):
    """Machine.solve's loop, each step taken by the lock (OURS)."""
    lock = LOCK[0]
    lock.enter(self)
    try:
        while True:
            pc = self.pc
            if pc is None:
                if lock.pos != FAILED:
                    raise Diff('%s: the model has no more solutions, the PU is at %s' % (
                        lock.where, lock.show(lock.pos)))
                return
            if self.wake:
                raise Gap('hooks')
            if pc == ('halt',):
                if lock.pos != HALT:
                    raise Diff('%s: the model halts, the PU is at %s' % (lock.where, lock.show(lock.pos)))
                yield True
                return          # the first solution only (every caller here takes one)
            self.steps += 1
            if self.steps > self.max_steps:
                raise kl0.StepLimit(self.steps)
            lock.step(self)
    finally:
        lock.leave(self)


def _solve(self, start, args, limit=None):
    if LOCK[0] is None:
        yield from _SOLVE(self, start, args, limit)
        return
    self.reset()
    for i, a in enumerate(args):
        self.x[i] = a
    self.pc = (start, 0) if isinstance(start, Syn) else start
    self.cont, self.b0 = ('halt',), 0
    yield from _drive(self)


def _solve_send(self, recv, name, regs):
    if LOCK[0] is None:
        yield from _SOLVE_SEND(self, recv, name, regs)
        return
    self.reset()
    for i, a in enumerate(regs):
        self.x[i] = a
    self.cont, self.b0, self.pc = ('halt',), 0, None
    self.dispatch(recv, name, len(regs))
    yield from _drive(self)


CHANGED = {}        # the strings the model changed in place (id -> Str)


def _logged(name):
    plain = getattr(kl0.Str, name)

    def f(self, *a):
        CHANGED[id(self)] = self
        return plain(self, *a)
    return f


for _n in ('set_code', 'set_codes', 'set_slice'):
    setattr(kl0.Str, _n, _logged(_n))


def _fail(self):
    if LOCK[0] is not None:
        LOCK[0].failed = True
    return _FAIL(self)


def _enter_pred(self, p):
    if LOCK[0] is not None:
        LOCK[0].entered = p
    return _ENTER(self, p)


def _dispatch(self, recv, name, arity, named=None):
    lock = LOCK[0]
    if lock is not None:
        lock.modelled = False
        if not getattr(self.models, 'counted', False):
            self.models = Counted(self.models)
    return _DISPATCH(self, recv, name, arity, named)


# decision F6-38 (owner, 2026-12-27): the bitmap display's primitives stand for
# hardware (psi/windev.py), so their calls are a DEVICE's, not a Python
# model's; suspend_guard is a guard (F6-36).  Each has its own counter.
DEVICES = ('simpos##bitmap_display',)


# The Python guards that only refuse (F6-36): suspend/2's, and since the
# eighteenth milestone retrieve/3, /4's and end_of_input/1's (kl0.ESP_ROUTE)
GUARDS = ('suspend_guard', 'retrieve_guard', 'end_guard')


def _guarded(name):
    plain = getattr(kl0.Machine, name)

    def g(self, *a):
        if LOCK[0] is not None:
            LOCK[0].guards[name] += 1
        return plain(self, *a)
    g.counted = True
    return g


class Counted(dict):
    """The model table, each call counted (a device's apart)."""
    counted = True

    def get(self, k, d=None):
        f = dict.get(self, k)
        if f is None or LOCK[0] is None:
            return d if f is None else f

        def g(m):
            LOCK[0].modelled = True
            to = LOCK[0].devices if k[0] in DEVICES else LOCK[0].models
            to['%s:%s/%d' % (k[0], k[2], k[3])] += 1
            return f(m)
        return g


_SOLVE, _SOLVE_SEND = kl0.Machine.solve, kl0.Machine.solve_send
_FAIL, _ENTER, _DISPATCH = kl0.Machine.fail, kl0.Machine.enter_pred, kl0.Machine.dispatch
_SWITCH_TO = kl0.Machine.switch_to


def _switch_to(self, nxt):
    """kl0.py's dispatcher gives the processor to NXT (Python): under
    KERNEL_CHG the lock runs the held chgPROC for it at the step's end."""
    lock = LOCK[0]
    if lock is not None and kl0_chg.KERNEL_CHG[0]:
        lock.chg_pending = (self.running_process(), nxt, id(nxt) not in self.saved)
    return _SWITCH_TO(self, nxt)


def attach(lock):
    LOCK[0] = lock
    M = kl0.Machine
    M.solve, M.solve_send, M.fail, M.enter_pred, M.dispatch = _solve, _solve_send, _fail, _enter_pred, _dispatch
    M.switch_to = _switch_to
    for n in GUARDS:
        if not getattr(getattr(M, n), 'counted', False):
            setattr(M, n, _guarded(n))
    K0.UNIFY_WRITE_WORDS = uw_words()


def report(lock, out=print):
    out('matched %d KL0 instructions, %d kinds, %d held words (%d distinct); combined-method steps (OURS cells'
        ' on held words) %d, %d words; Python models %d, device calls %d, guard calls %d; contexts %d; registers not restored by a failure or'
        ' a local call %d' % (lock.n, len(lock.kinds), lock.words, len(lock.upcs), sum(lock.ours.values()),
                              lock.ours_words, sum(lock.models.values()),
                              sum(lock.devices.values()), sum(lock.guards.values()), lock.ctx_made, lock.dropped))
    out('  switches sent over every clause by the held words, to `other\' by kl0.py: %d; shallow choices made'
        ' frames: %d' % (lock.chains, lock.deepened))
    for (k, e), n in lock.refused.most_common():
        out('  stores refused by the held words, done by the model %d: %s' % (n, k))
    for (k, e), n in lock.gaps.most_common():
        out('  stepped over %d: %s %s' % (n, k, e))


def run_simpos(limit=None, ahead=False):
    """Our recreated SIMPOS, booted from psi/standin by psi/fep_bridge.py."""
    import fep_bridge as FB
    psi = FB.PsiSide()
    user, psi.user = psi.user, []
    idle = []
    lock = Lock(ahead=ahead, limit=limit)
    attach(lock)
    knew = kl0.KERNEL_NEW[0]
    kl0.KERNEL_NEW[0] = 'kernel_new_off' not in INJ
    kl0_chg.KERNEL_CHG[0] = 'kernel_chg_off' not in INJ
    kl0.KERNEL_CHG[0] = kl0_chg.KERNEL_CHG[0] and 'kernel_dispatch_off' not in INJ
    # F6 sixteenth (decision F6-28): suspend/2 routed by the printed body and
    # the stand-in's allow_interrupt/1 (kl0.KERNEL_ROUTE, on by default);
    # 'kernel_route_off' puts the fifteenth milestone's model back,
    # 'kernel_dispatch_off' the fourteenth's (the Python dispatcher)
    route = kl0.KERNEL_ROUTE[0]
    kl0.KERNEL_ROUTE[0] = route and not INJ & {'kernel_route_off', 'kernel_dispatch_off'}
    kl0_chg.KERNEL_INI[0] = kl0_chg.KERNEL_CHG[0] and 'kernel_ini_off' not in INJ
    kl0_chg.KERNEL_CRE[0] = kl0_chg.KERNEL_INI[0] and 'cre_first_off' not in INJ
    S_BLT[0x1e] = _nwobj_swapped if 'nwobj_operands_swapped' in INJ else _size

    def exchange(out):
        idle.append((lock.n, sum(lock.ours.values()), sum(lock.models.values())))
        if len(idle) == 1:
            psi.user = user
        return []
    try:
        stop = psi.run(exchange)
        why = '%s: %s' % (stop.cause, stop.detail)
    except (Diff, Gap, Stop) as e:
        why = '%s: %s' % (type(e).__name__, e)
    finally:
        kl0.KERNEL_NEW[0] = knew
        kl0_chg.KERNEL_CHG[0] = False
        kl0.KERNEL_CHG[0] = False
        kl0_chg.KERNEL_INI[0] = kl0_chg.KERNEL_CRE[0] = False
        kl0.KERNEL_ROUTE[0] = route
    LOCK[0] = None
    return lock, why, idle


def held_rows():
    """kl0.census(): every method of the classes of the six held packages
    that need no SIMPOS, called once with unbound arguments.  ICOT's own
    compiled code; the arguments are the census's."""
    m = kl0.Machine(kl0.load_six(), max_steps=20000)
    for cid in m.lib.free_of_simpos(list(m.lib.templates), 'union'):
        co = m.lib.build(cid)
        for section, table in (('class', co.class_methods), ('instance', co.instance_methods)):
            for name, n in table:
                m.class_slots, m.saved, m.pcb = {}, {}, {}
                yield m, cid, section, name, n


def run_held(only=None):
    """The held census in lockstep, a fresh PU for each method.
    -> [(class, section, selector, the model's outcome or None, why, Lock)]"""
    rows = []
    for m, cid, section, name, n in held_rows():
        if only is not None and only not in '%s %s/%d' % (cid, name, n):
            continue
        lock = Lock(ahead=False, limit=None)
        attach(lock)
        out, why = None, ''
        try:
            r = kl0.census_row(m, cid, section, name, n)
            out, why = r[3], ('%s %s' % r[4:]).strip()
        except (Diff, Gap) as e:
            why = '%s: %s' % (type(e).__name__, e)
        finally:
            LOCK[0] = None
        rows.append((cid, section, '%s/%d' % (name, n), out, why, lock))
    return rows


# Two held local predicates (kind 11) with real arguments (OURS), from the
# call to the return.  draw_box/7: X, Y, width, height, a fourth integer, the
# unbound list of drawing commands, its end [] (predicate_top_icon has the
# same cells).  get_at/7: the rows of a table whose column 1 is 7 (index,
# rows left, row size, column, key, table, the unbound list): three shallow
# clauses, a failure that undoes a binding, a call, recursion.
def _rows():
    V = kl0.Vec
    return V([V([1, 7, 9]), V([2, 5, 4]), V([3, 7, 8]), V([4, 0, 0])])


PARAGRAPH = [('paragraph##predicate_bottom_icon', 'draw_box/7', 0x39, lambda: [40, 30, 200, 60, 240, None, kl0.NIL]),
             ('paragraph##array_index_buffer', 'get_at/7', 0x15f, lambda: [0, 4, 3, 1, 7, _rows(), None])]


def run_paragraph():
    """-> [(class and predicate, what it gave, the Lock)]"""
    out = []
    m = kl0.Machine(kl0.load_six(), max_steps=20000)
    for cid, sel, off, args in PARAGRAPH:
        lock = Lock(ahead=False, limit=None)
        attach(lock)
        v, why = kl0.Var(), 'no solution'
        try:
            for _ in m.solve((m.code(cid), off), [v if a is None else a for a in args()]):
                n, t = 0, deref(v)
                while isinstance(t, kl0.Cons):
                    n, t = n + 1, deref(t.args[1])
                why = 'returns a list of %d' % n
        except (Diff, Gap, kl0.Refusal, kl0.Trapped) as e:
            why = '%s: %s' % (type(e).__name__, e)
        finally:
            LOCK[0] = None
        out.append(('%s %s' % (cid, sel), why, lock))
    return out


# freeze/2, melt/2 and the stores F6-22 refuses (the program OURS, compiled by
# psi/espc.py; the words that run are held): each case's answer is R.
# Variables that occur twice, a nested frozen term, a heap vector inside a
# frozen list (the same vector after, not a copy: R is read from V), a frozen
# vector, stack_vector/2 and melt/2 of what is not frozen; list/1 on a frozen
# list and a whole set_subvector/4; then four stores of a list; then the
# refusals of F6-45 to F6-47 (2026-12-20): melt/2 of a list and a stack
# vector (F6-45: 15, 16), a frozen list met by a pattern, unify, == and a
# nested pattern (F6-46: 17-20), an unbound variable stored (F6-47: 21-25), a
# list by set_subvector (26).
FREEZE = """class zf has
:go(C,K,R) :- :new(C,O), :put(O,K,R);
instance
attribute s := nil;
:put(O,1,R) :- !, L=[[a,X],[X|Y],{1,X,{3,Y}},O,"abc",{1,2,3,4,5,6,7}], freeze(L,F), O!s:=F, melt(O!s,R);
:put(O,2,R) :- !, freeze([1,X],F), freeze([{F,9},F],G), O!s:=G, melt(O!s,[_,E]), O!s:=E, melt(O!s,R);
:put(O,3,R) :- !, new_heap_vector(V,2), set_first(V,5), set_second(V,6), freeze([V],G), O!s:=G,
        melt(O!s,[E|_]), set_first(E,7), first(V,R);
:put(O,4,R) :- !, freeze({1,X,[X]},F), O!s:=F, melt(O!s,R);
:put(O,5,R) :- !, stack_vector({a,b,c},N), melt(nil,A), melt([],B), melt("s",D), R=[N,A,B,D];
:put(O,6,R) :- !, freeze([1,2],F), lt(F,R);
:put(O,7,R) :- !, new_heap_vector(V,2), set_subvector(V,0,1,{5}), first(V,R);
:put(O,11,R) :- !, O!s:=[1];
:put(O,12,R) :- !, new_heap_vector(V,2), set_first(V,[1]);
:put(O,13,R) :- !, new_heap_vector(V,2), set_second(V,[1]);
:put(O,14,R) :- !, new_heap_vector(V,2), set_vector_element(V,1,[1]);
:put(O,15,R) :- !, melt([1],R);
:put(O,16,R) :- !, melt({1,2},R);
:put(O,17,R) :- !, freeze([1,2],F), ix(F,R);
:put(O,18,R) :- !, freeze([1,2],F), eq(F,[1,2],R);
:put(O,19,R) :- !, freeze([1,2],F), eqq(F,[1,2],R);
:put(O,20,R) :- !, freeze([1,2],F), nest([F],R);
:put(O,21,R) :- !, ss(O,_);
:put(O,22,R) :- !, new_heap_vector(V,2), s1(V,_);
:put(O,23,R) :- !, new_heap_vector(V,2), s2(V,_);
:put(O,24,R) :- !, new_heap_vector(V,2), sv(V,_);
:put(O,25,R) :- !, new_heap_vector(V,2), sb(V,_);
:put(O,26,R) :- !, new_heap_vector(V,2), set_subvector(V,0,1,{[1]});
:put(O,27,R) :- !, fz(_,F), melt(F,R);
:put(O,28,R) :- !, new_heap_vector(V,2), fs(V,_), second(V,F), melt(F,R);
:put(O,29,R) :- !, fz(_,F), O!s:=F, freeze([O!s,O!s],G), melt(G,[A|_]), melt(A,R);
local
ss(O,X) :- O!s := X;
fz(X,F) :- freeze(X,F);
fs(V,X) :- freeze(X,F), set_vector_element(V,1,F);
s1(V,X) :- set_first(V,X);
s2(V,X) :- set_second(V,X);
sv(V,X) :- set_vector_element(V,1,X);
sb(V,X) :- set_subvector(V,0,1,{X});
lt(X,yes) :- list(X), !;
lt(_,other);
ix([],nil) :- !;
ix([A|_],A) :- !;
ix(_,other);
eq(X,X,yes) :- !;
eq(_,_,other);
eqq(X,Y,yes) :- X==Y, !;
eqq(_,_,other);
nest([[A|_]],A) :- !;
nest(_,other);
end.
"""


# Thirteenth milestone: search_string_difference/3 (blt 6a schSTdf), for
# decision F6-11's sign (the program OURS; the words that run are held).
# schSTdf's nano-code is EQSTR's but DFF (sysidat 16a against 168), so its
# S stage is EQSTR's (_eqstr; INFERENCE).  Cases: the first character
# differs (both orders), one string a prefix of the other (both orders),
# equal strings, a difference at index 0 (both orders), a difference past
# the first word (both orders).  Injection 'ssd_operands_swapped': A[a]
# and A[b] the other way round in the S stage turns every sign.
SSD = """class zs has
:go(C,K,R) :- :new(C,O), :put(O,K,R);
instance
:put(O,1,R) :- !, search_string_difference("abc","abd",R);
:put(O,2,R) :- !, search_string_difference("abd","abc",R);
:put(O,3,R) :- !, search_string_difference("ab","abc",R);
:put(O,4,R) :- !, search_string_difference("abc","ab",R);
:put(O,5,R) :- !, search_string_difference("abc","abc",R);
:put(O,6,R) :- !, search_string_difference("xbc","abc",R);
:put(O,7,R) :- !, search_string_difference("abc","xbc",R);
:put(O,8,R) :- !, search_string_difference("abcdefgh","abcdefgx",R);
:put(O,9,R) :- !, search_string_difference("abcdefgx","abcdefgh",R);
end.
"""
S_BLT_SSD = (0x6a, '_eqstr')


def run_ssd():
    """-> [(case, outcome)]: the held words' answer against kl0.py's.  A
    result whose value equals the model's but whose tag is not the
    integer's is 'value equal, tag XX' (FINDING 11)."""
    import espc
    ts, failed = espc.compile_text(SSD, 'simpos')
    assert not failed, failed
    S_BLT[S_BLT_SSD[0]] = _eqstr_swapped if 'ssd_operands_swapped' in INJ else globals()[S_BLT_SSD[1]]
    out = []
    try:
        for k in range(1, 10):
            m = kl0.Machine(kl0.load_six(), max_steps=3000)
            for t in ts:
                m.lib.add(t)
            lock = Lock(ahead=False, limit=None)
            attach(lock)
            try:
                sols = kl0.call_class_method(m, 'simpos##zs', 'go', [k, kl0.Var()])
                why = '; '.join(repr(x[1]) for x in sols) or 'fails on both sides'
            except Diff as e:
                g = re.search(r'A0 is \{(\w+), (\w+)\}, the model has (-?\d+)$', str(e))
                v = int(g.group(2), 16) if g else None
                if g and (v - (1 << 32) if v >> 31 else v) == int(g.group(3)):
                    why = '%s value equal, tag %s' % (g.group(3), g.group(1))
                else:
                    why = 'Diff: %s' % e
            except Gap as e:
                why = 'Gap: %s' % e
            finally:
                LOCK[0] = None
            out.append((k, why))
    finally:
        S_BLT.pop(S_BLT_SSD[0], None)
    return out


def run_freeze():
    """-> [(case, the answer or why it stopped, the Lock)]"""
    import espc
    ts, failed = espc.compile_text(FREEZE, 'simpos')
    assert not failed, failed
    out = []
    for k in list(range(1, 8)) + list(range(11, 30)):
        m = kl0.Machine(kl0.load_six(), max_steps=3000)
        for t in ts:
            m.lib.add(t)
        lock = Lock(ahead=False, limit=None)
        attach(lock)
        try:
            sols = kl0.call_class_method(m, 'simpos##zf', 'go', [k, kl0.Var()])
            why = re.sub(r'_G[0-9]+', '_', '; '.join(repr(s[1]) for s in sols)) or 'fails'
        except (kl0.Trapped, kl0.Refusal) as e:
            if isinstance(e, kl0.Refusal) and e.cause != 'frozen list':
                raise
            why = 'refused on both sides' if sum(lock.trapped.values()) == 1 else 'refused by kl0.py alone'
        except (Diff, Gap) as e:
            why = '%s: %s' % (type(e).__name__, e)
        finally:
            LOCK[0] = None
        out.append((k, why, lock))
    return out


def run_switches():
    """F6-46 at ICOT's own switches: every predicate of the six held packages
    whose first cell is a switch on argument 1 (JNLST, SWT), called with the
    frozen list [1,2] there and the rest unbound.  Both sides refuse it or the
    run stops (Diff).  -> Counter of (kind, what ended it)"""
    m = kl0.Machine(kl0.load_six(), max_steps=2000)
    out = collections.Counter()
    for cid in list(m.lib.templates):
        code = m.code(cid)
        for off, p in code.preds.items():
            c = code.cells.get(off)
            if not c or c[1] != 0x20 or c[3] >> 24 not in (0xc6, 0xc9) or c[3] >> 16 & 255:
                continue
            lock = Lock(ahead=False, limit=None)
            attach(lock)
            f = kl0.frozen_copy(kl0.Cons(1, kl0.Cons(2, kl0.NIL)))
            try:
                for _ in m.solve((code, off), [f] + [kl0.Var() for _ in range(p.arity - 1)]):
                    pass
                why = 'ran'
            except kl0.Refusal as e:
                why = 'refused' if e.cause == 'frozen list' and sum(lock.trapped.values()) == 1 else e.cause
            except (Diff, Gap) as e:
                why = type(e).__name__
            finally:
                LOCK[0] = None
            out[('JNLST' if c[3] >> 24 == 0xc9 else 'SWT', why)] += 1
    return out


def summary(which='all'):
    """The pinned lines."""
    out = []
    if which != 'simpos':
        for cid, why, k in run_paragraph():
            out.append('%s: %s; %d instructions, %d kinds, %d held words, %d distinct' % (
                cid, why, k.n, len(k.kinds), k.words, len(k.upcs)))
        fr = run_freeze()
        out.append('freeze and melt: %s; %d instructions, %d held words, %d distinct' % (
            ', '.join('%d %s' % r[:2] for r in fr), sum(r[2].n for r in fr), sum(r[2].words for r in fr),
            len(set().union(*(set(r[2].upcs) for r in fr)))))
        out.append("a frozen list at ICOT's switches: " + ', '.join('%s %s %d' % (k + (n,)) for k, n in sorted(run_switches().items())))
        out.append('search_string_difference: %s' % ', '.join('%d %s' % r for r in run_ssd()))
        rows = run_held()
        c = collections.Counter(r[3] or r[4].split(':')[0] for r in rows)
        alike = [r for r in rows if r[3]]
        out.append('held census: %s; %d of %d end alike with no store refused; %d instructions of %d kinds, %d held words, %d distinct; %d stores refused' % (
            ', '.join('%s %d' % x for x in sorted(c.items())), sum(not r[5].refused for r in alike),
            len(alike), sum(r[5].n for r in rows),
            len(set().union(*(set(r[5].kinds) for r in rows))), sum(r[5].words for r in rows),
            len(set().union(*(set(r[5].upcs) for r in rows))), sum(sum(r[5].refused.values()) for r in rows)))
    if which != 'held':
        k, why, idle = run_simpos()
        out.append('our recreated SIMPOS: %d instructions of %d kinds, %d held words, %d distinct; combined steps %d;'
                   ' Python models %d (device calls %d, guard calls %d); the kernel\'s new %d; change_process %d (%d blt 99, %d held words, %d distinct,'
                   ' %d registers kept); stores refused %d; every clause %d; quiet at %s; %s' % (
                       k.n, len(k.kinds), k.words, len(k.upcs), sum(k.ours.values()), sum(k.models.values()),
                       sum(k.devices.values()), sum(k.guards.values()), k.knew, k.chg, k.chg_cells, k.chg_words, len(k.chg_upcs), k.chg_kept, sum(k.refused.values()),
                       k.chains,
                       ' '.join(str(i[0]) for i in idle), why[:230]))
        out.append(kl0_chg.r07_line(k))
        out.append(kl0_chg.ini_line(k))
        out.append(kl0_chg.cre_line(k))
    if which == 'all':
        out += kl0_chg.census_lines()     # chgPROC once, the PCB census (F6 fifteenth)
        out += kl0_chg.ini_census_lines()     # iniPROC and crePROC once (F6 sixteenth)
    return out


# --check, 2026-12-20; the SIMPOS line 2026-12-24 (change_process, F6 fifteenth)
# F6 eighteenth (2026-12-27, decision F6-38): the 642 model calls counted
# apart: 630 are the bitmap display's (DEVICES), 12 a Python model's;
# then retrieve/3, /4 and end_of_input/1 as stand-in ESP: 12 -> 4
# F6 seventeenth (2026-12-26, decision F6-37): the kernel's new is kl0.py's
# default, so the freeze-and-melt and held-census methods make their objects
# by blt 1e / set_slot/3 on the held words too: freeze and melt 321 -> 546
# instructions, the held census 28,504 -> 31,258 of 98 -> 99 kinds (the
# same outcomes); re-pinned by tools/repin.py --kl0-count
# cloud/integrate-1 (2026-12-27; superseded by integrate-2 and -3's pin below): our recreated SIMPOS 71580 -> 72425
# instructions, 986 -> 983 distinct held words, combined steps 1291 -> 1292,
# Python models 642 -> 643, the same end; MEASURED merge by merge on the
# integration's first-parent chain: simpos-kappa2 +8, pimos-esp-gog -4
# (986 -> 983 distinct), rcn-b1 +20, pimos-esp-b +62 and +9 (SMS, Voronoi),
# pimos-esp-examds +460, pimos-esp-d +234, pimos-esp-cbcdss +56 (the
# step and the model), each the shared stand-ins growing; the cloud
# sessions had no held PSI-III microcode to re-pin with
# F6-45 to F6-47 (a7a0's change, on this tree 2026-12-27): freeze and melt gained
# cases 6, 7, 15-29 (546 -> 1,908 instructions); the switches' line is new; the held
# census refuses its 192 stores of an unbound argument on both sides (433 -> 522 of
# 522 alike, 192 -> 0 stores refused); the boot 75,738 -> 76,326 (post_queue's cell
# has a third element, one kind more), then 76,513 on cloud/integrate-3
# (coordinator.esp offer/1 asks for a waiting window's sweep, PAPYRUS's P_TERM)
PINS = [
    'paragraph##predicate_bottom_icon draw_box/7: returns a list of 6; 109 instructions, 13 kinds, 195 '
    'held words, 28 distinct',
    'paragraph##array_index_buffer get_at/7: returns a list of 2; 154 instructions, 22 kinds, 660 held '
    'words, 109 distinct',
    "freeze and melt: 1 [[a,_],[_|_],{1,_,{3,_}},<simpos##zf>,string#'abc',{1,2,3,4,5,6,7}], 2 [1,_], "
    "3 7, 4 {1,_,[_]}, 5 [3,nil,[],string#'s'], 6 other, 7 5, 11 refused on both sides, 12 refused on "
    'both sides, 13 refused on both sides, 14 refused on both sides, 15 refused on both sides, 16 '
    'refused on both sides, 17 refused on both sides, 18 refused on both sides, 19 refused on both '
    'sides, 20 refused on both sides, 21 refused on both sides, 22 refused on both sides, 23 refused '
    'on both sides, 24 refused on both sides, 25 refused on both sides, 26 refused on both sides, 27 '
    '_, 28 _, 29 _; 1908 instructions, 18193 held words, 647 distinct',
    "a frozen list at ICOT's switches: JNLST refused 485, SWT operand 1, SWT pool 1, SWT refused 27",
    'search_string_difference: 1 -3 value equal, tag 03, 2 2 value equal, tag 03, 3 -3 value equal, tag 0e, '
    '4 2 value equal, tag 0e, 5 fails on both sides, 6 0 value equal, tag 03, 7 -1 value equal, tag 03, '
    '8 -8 value equal, tag 03, 9 7 value equal, tag 03',
    'held census: Diff 5, Gap 3, exception 102, failure 13, refused 161, step limit 1, success 245; 522 of '
    '522 end alike with no store refused; 30889 instructions of 98 kinds, 208417 held words, 703 '
    'distinct; 0 stores refused',
    # putl/2 newline first (docs/simpos/putl_order.md, 2026-12-28): the boot's putl on an
    # empty window draws no newline: 76513 -> 75815, steps 1280 -> 1274, device calls 630 -> 624
    # the printer system (integrate-2, 2026-12-27): the coordinator's start wakes the
    # spooler and the net printer, whose waiting/1 and next_job/5 are models: 4 -> 6
    # APRICOT/0 (cloud/trtm-read, integration round 5, 2026-12-29): a new
    # standard_input_file has its parsing_op_pool from the start (TM-676,
    # trans.esp:27): 75815 -> 75858, steps 1274 -> 1279, the kernel's new 88 -> 89
    "our recreated SIMPOS: 75858 instructions of 107 kinds, 359672 held words, 1109 distinct; combined steps 1279; Python models 6 (device calls 624, guard calls 16); the kernel's new 89; change_process 7 (6 blt 99, 5398 held words, 279 distinct, 336 registers kept); stores refused 0; every clause 1; quiet at 32543 75858; would suspend: no process is ready: <simpos##process> is suspended",
    # (74,017 instructions, 352,335 words, 1,097 distinct before the stand-ins of
    # integrate-1 and TXTSTRCT, GRAPE and ICOTEXT beside it, integrate-2, 2026-12-27)
    # F6 sixteenth (decision F6-33): R07 against the saved R0e
    'process switches: R07 equals the saved R0e at resumes 2 of 2 (7 7), at first runs 5 of 5 (0 0 0 0 0)',
    # F6 sixteenth (decision F6-32): iniPROC at the first runs, against the hand-laid PCB
    'iniPROC at first runs: 5, 475 held words, 74 distinct; PCB words it writes equal to the hand image 27 (60 62 63 64 65 66 68 69 6a 6b 6c 6d 6e 6f 70 72 73 74 75 7d 7e 7f 80 bf e2 e4 e6), differ 2 (61 71) [61={1c,400}/{1c,300029c0} 71={00,0}/{00,a0000020}], held only 6 (67 7c e1 e3 e5 e7), live low words 7; laid by hand still 2 (40 41)',
    # F6 eighteenth (decision F6-34): crePROC makes each first run's PCB, iniPROC runs on it
    'crePROC at first runs: 5, 3465 held words, 158 distinct; the PCB made by the held words (word 0 bit 29) 5 of 5; iniPROC on it writes the same words 210 of 210; map words e8-ef 1 f0-f7 ffff f8-ff 400',
]
PINS += kl0_chg.CENSUS_PINS + kl0_chg.INI_PINS


ESPC = {'espc_shallow': 'SHALLOW_ARGS', 'espc_unsafe': 'UNSAFE_KEPT', 'espc_try_f': 'TRY_KIND', 'espc_local_dc': 'LOCAL_CUT', 'espc_class_loc': 'CLASS_LOC',
        'espc_gvct': 'VEC_SIZED'}


def _list_kept(t, what, name=''):
    return deref(t)


def _heap_copied(old):
    """Freeze and melt copy a heap vector (kl0.py before F6-22)."""
    def f(t, seen):
        t = deref(t)
        if isinstance(t, Vec) and t.heap and not getattr(t, 'frozen', False):
            return Vec([f(e, seen) for e in t.args], heap=True)
        if isinstance(t, Cons) and not getattr(t, 'frozen', False):
            return Cons(f(t.args[0], seen), f(t.args[1], seen))
        return old(t, seen)
    return f


# wrong behaviours put into kl0.py (this process's module only)
KL0INJ = {'kl0_list_in_slot': lambda: setattr(kl0, 'heap_value', _list_kept),
          # F6-45 to F6-47: kl0.py's behaviour before them
          'kl0_melt_copies': lambda: setattr(kl0, 'MELT_REFUSES', False),
          'kl0_frozen_read': lambda: setattr(kl0, 'FROZEN_LIST_REFUSED', False),
          'kl0_unbound_stored': lambda: setattr(kl0, 'UNBOUND_STORE_REFUSED', False),
          # thirteenth milestone: decision F6-11's rival in kl0.py (the opposite sign)
          'kl0_ssd_sign_swapped': lambda: setattr(kl0, 'SSD_SIGN_SWAPPED', True),
          'kl0_freeze_copies_heap': lambda: setattr(kl0, '_struct_copy', _heap_copied(kl0._struct_copy)),
          # fifteenth milestone: the kernel's dispatcher passes the next context's number + 1
          'kl0_dispatch_n_plus1': lambda: _standin_patch('N = C!number, change_process(N)',
                                                         'M = C!number, increment(M, N), change_process(N)'),
          # sixteenth milestone: the dispatcher's idle wait without blt 9a / 9b
          # (a suspended process with nothing ready goes on running)
          'route_no_alow': lambda: _standin_patch('L!status == suspended, !,\n        inhibit_interrupt, allow_interrupt ;',
                                                  'L!status == suspended, ! ;'),
          # no after demon: the printed suspend/2 alone (nothing gives the processor away)
          'route_no_demon': lambda: _standin_patch('after:suspend(Process, Reason) :- kernel_dispatch(#process) ;', ''),
          # the dispatcher picks the running process itself (no `P \\== L`)
          'route_pick_self': lambda: _standin_patch('kernel_pick([P | _], L, P) :- P \\== L, ',
                                                    'kernel_pick([P | _], L, P) :- '),
          # suspend/2's guard off: a process the supervisor does not know runs the printed body
          'route_guard_off': lambda: setattr(kl0.Machine, 'suspend_guard', lambda self: None),
          # eighteenth milestone: the ESP routes of retrieve/3, /4 and end_of_input/1
          'esp_route_off': lambda: kl0.ESP_ROUTE.__setitem__(0, False),
          # the world's frozen alias list not melted (kl0.py's get_list takes it)
          'retrieve_no_melt': lambda: _standin_patch('melt(W!aliases, As), alias(As,', 'alias(W!aliases,'),
          # a version ignored: the oldest entry wins
          'retrieve_oldest': lambda: _standin_patch('better(_, V0, V1) :- V1 > V0', 'better(_, V0, V1) :- V1 < V0'),
          # end_of_input/1 never true after gett/2
          'end_never': lambda: _standin_patch('In!unread == 0', 'In!unread == -1')}


def _standin_patch(old, new):
    """An injection into psi/standin/process.esp's text as espc compiles it
    (this process only; the file is not touched)."""
    import espc
    plain = espc.compile_text

    def compile_text(text, *a, **k):
        if old in text:
            text = text.replace(old, new)
            PATCHED.append(old)
        return plain(text, *a, **k)
    espc.compile_text = compile_text


PATCHED = []


def injections():
    install_rules()
    return ['eq_value_only', 'same_tag_off', 'trb_undo_off', 'trb_reset_off', 'trb_push_off', 'trb_reset_gundf',
            'amask_off', 'plval_one_row', 'utrvar_off', 'commit_off', 'mar_tag_off', 'jump1_4_off',
            'ststelm_index', 'v2t_own_value', 'r04_plain', 'other_target', 'alloc_mdr1_r1d',
            'alloc_mdr1_r11', 'pvalp_deref', 'alf_borrow', 'ssd_operands_swapped',
            # fourteenth milestone: the kernel's new
            'nwobj_operands_swapped', 'template_int', 'template_count_plus1', 'nwobj_top_restored',
            # fifteenth milestone: change_process (kl0_chg)
            'kernel_chg_off', 'chg_sblt_off', 'chg_r1_off', 'chg_r2_off', 'chg_r3_off', 'chg_r4_off',
            'chg_r5_jump', 'chg_r6_off', 'chg_r6read_off', 'chg_r8_off', 'chg_made_off',
            'chg_pcb_offset', 'chg_heap_unlaid', 'chg_low_unlaid', 'chg_opreg', 'chg_pc_off',
            'chg_r_offset', 'kernel_dispatch_off', 'chg_operand_wrong',
            # sixteenth milestone: R07 at a switch (decision F6-33)
            'chg_save74_wrong', 'chg_pcb74_wrong',
            # sixteenth milestone: iniPROC at first runs (decision F6-32)
            'kernel_ini_off', 'ini_sblt_off', 'ini_sblt_no4', 'ini_code_off', 'ini_w1b_off',
            # sixteenth milestone: suspend/2's route (decision F6-28)
            'kernel_route_off',
            # eighteenth milestone: crePROC (decision F6-34)
            'schcha_off', 'cre_first_off', 'cre_wcs_off', 'cre_7ff1_image', 'cre_jr_plain', 'cre_free_off'] + sorted(WORD_INJ) + sorted(KL0INJ) + sorted(SEEDS) + sorted(ESPC) + \
        ['rule:%s' % k for k in EVERY]


def caught_on(line):
    """Whose compiled code a changed summary line ran: the freeze / melt
    program is OURS, and so is the boot where it stops in a simpos class."""
    if line.startswith(('freeze', 'search_string', 'chgPROC', 'save:', 'restore:', 'low memory', 'process switches',
                         'iniPROC', 'crePROC', 'arms:', 'WCS')):
        return 'our cells'
    if line.startswith('our'):
        m = re.search(r'(\w+)##', line)
        return 'our cells' if m is None or m[1] == 'simpos' else 'held code'
    return 'held code'


def run_injections(names):
    """Each in a process of its own, three at a time: what changes."""
    import concurrent.futures
    import subprocess

    def one(n):
        r = subprocess.run([sys.executable, os.path.abspath(__file__), '--summary', n], capture_output=True, text=True)
        return n, r.stdout.splitlines() or ['ERROR ' + r.stderr.strip().splitlines()[-1]]
    with concurrent.futures.ThreadPoolExecutor(3) as ex:
        plain = one('none')[1]
        n = 0
        for name, got in ex.map(one, names or injections()):
            diff = [g for g in got if g not in plain]
            n += bool(diff)
            by = sorted({caught_on(g) for g in diff})
            print('%-28s %s' % (name, 'caught by ' + ' and '.join(by) if diff else 'NOT CAUGHT'))
            for g in diff:
                print('      ' + g)
    print('%d caught of %d' % (n, len(names or injections())))
    return 0


def main(argv):
    if argv[:1] == ['--summary']:
        for n in argv[1:]:
            if n in ESPC:
                import espc
                assert getattr(espc, ESPC[n]) is True
                setattr(espc, ESPC[n], False)
            if n in KL0INJ:
                KL0INJ[n]()
            INJ.add(n)
        for x in summary():
            print(x)
        return 0
    if argv[:1] == ['--check']:
        lines = summary()
        bad = len(lines) != len(PINS)
        for got, pin in zip(lines, PINS):
            bad += got != pin
            print(('ok    ' if got == pin else 'FAIL  pinned: %s\n      got: ' % pin) + got)
        print('%s kl0_count: our recreated SIMPOS and the held methods on the held PSI-III microcode' % (
            'FAIL' if bad else 'PASS'))
        return bool(bad)
    if argv[:1] == ['--inject']:
        return run_injections(argv[1:])
    if argv[:1] == ['--held']:
        rows = run_held(argv[1] if len(argv) > 1 else None)
        c = collections.Counter(r[3] or r[4].split(':')[0] for r in rows)
        kinds = set().union(*(set(r[5].kinds) for r in rows))
        print('%d held methods: %s; %d KL0 instructions of %d kinds on %d held words, %d distinct' % (
            len(rows), dict(c), sum(r[5].n for r in rows), len(kinds), sum(r[5].words for r in rows),
            len(set().union(*(set(r[5].upcs) for r in rows)))))
        why = collections.Counter(' '.join(r[4].split()[0:1] + r[4].split()[3:12]) for r in rows if r[3] is None)
        for k, v in why.most_common(40):
            x = next(r for r in rows if r[3] is None and ' '.join(r[4].split()[0:1] + r[4].split()[3:12]) == k)
            print('  %4d %s   [%s %s]' % (v, k[:150], x[0], x[2]))
        return 0
    if argv[:1] == ['--simpos']:
        n = [int(a) for a in argv[1:] if a.isdigit()]
        lock, why, idle = run_simpos(n[0] if n else None, '--ahead' in argv)
        report(lock)
        print('quiet moments (instructions, combined steps, models):', idle)
        print('STOP', why)
        return 0
    print(__doc__.strip())
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
