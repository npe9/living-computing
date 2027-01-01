#!/usr/bin/env python3
"""A host-side reference model of the PIM/m KL1-B machine (scaffold).

It executes the PIMOS binaries' own cells: the 40-bit tagged words,
tag values (debugger/inspector/tagtbl.kl1), relative labels and
instruction encodings of the IPL image, loaded by asm/kbn.py.  It is
not the deliverable (docs/pimos_roadmap.md decision 3): the Bluespec
model is, and this exists to find out what the instructions do and to
be diffed against it.

All machine state is registers and memory cells, so that the Bluespec
core can hold the same state and be compared write for write: goal
records, the ready queue, suspension records and hooked variables are
cells on the heap (layouts in docs/pimm_semantics.md "Runtime state";
they are this project's design, the firmware being lost).  One
processor (several, each a Machine of its own: pimm_pe.py, rung M1 of
docs/multi_pe.md), a LIFO ready queue without priorities, 8- and 16-bit
strings.  Garbage collection when collect_garbage asks for it, and
(R7G stage 5) when the heap reaches Machine.heap_limit, if one is set
(pimm_gc.py, INFERENCE/OURS; otherwise the heap only grows); the MRB is
kept (docs/pimm_semantics.md "The MRB") but nothing is reclaimed on
it beyond deadlock detection (Machine.dl_*); the shoen (create_shoen,
start_shoen, termination, shoen_statistics, remove_shoen: "the shoen"
below; stage 3's exceptions, stop and abort since).  An instruction
this file does not implement raises Unimplemented: it never guesses.

The SCSI built-ins scsi_init and scsi_command run against a device
that is a Python object (Machine.fep, ref/pimm/fep.py); on the core
they are bsv/PimmScsiBox.bsv, the device on a port answered from the
tape this model records (lockstep_scsi.py, with ref_scsi.py's IPL
parts).  Nothing is on this model alone now (Machine.ahead).  Not
gated by it, because the IFS sweep runs with it off, and not on the
core (no lockstep reaches them): wait_value on a module, a code or a
shoen's handle (ref_wait_value.py), and wait_value of one variable
twice, Goal@node(N) for N other than 0 and set_heap_alert
(ref_node_alert.py), 2026-11-27; processor_profile, waiting on a slot
of its vector too (ref_ifs_stops.py), 2026-11-30; deadlock detection,
the exceptions deadlock and merger_deadlock (Machine.dl_*, docs/
pimm_semantics.md "Deadlock detection"), 2026-12-04, not gated by it
(the machine's semantics; off with Machine.deadlocks = False).  The core has
since been given read_eagerly, not_equal and wait_vector_1/4/6
(lockstep_alt.py), b_divide, b_modulo, b_string and
enqueue_goal_to_processor (lockstep_body.py), string_operation
waiting on an element of its vector (lockstep_elw.py),
put_reused_structure of a long vector (lockstep_reuse.py) and a
merger input bound to a vector (lockstep_atom.py: this model now
makes those goals through the argument registers, as the core does).

Every instruction's operand reading is taken from object code paired
with its KL1 source; docs/pimm_semantics.md records which.
"""
import array
import math
import os
import struct
from fractions import Fraction
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'asm'))
import kbn  # noqa: E402,F401
import kbndis  # noqa: E402
import pimm_stubs  # noqa: E402
from census import atom_base, opcode_table  # noqa: E402

INT, ATOM, REF, UNDF, HOOK, STRG, CDESC = 0x00, 0x02, 0x06, 0x08, 0x0a, 0x0e, 0x25
MOD = 0x27                  # a module object: {MOD, a} -> {CDESC, 06 << 24 | n}, n cells
# A code object: {COD, the address of a predicate's first instruction}
# (the tag from debugger/inspector/tagtbl.kl1; where it points is
# ASSUMED, see i_predicate_to_code).  COD and MOD differ only in the
# low bit, which is NOT an MRB for tags from 20h: compare whole tags.
COD = 0x26
PREDH = 0x24                # a predicate head: arity << 24 | offset from the module
VDESC = 0x0d                # kbnheap.kl1 tag(vdesc)
LIST = 0x04                 # {LIST, address} -> car, cdr; nil is the atom 0
NIL = (ATOM, 0)
FLT = 0x30                  # a floating point number (kbn.TAGS FLTo): {FLT, IEEE single}, docs/float.md
M32 = 0xffffffff
EXFLT = 0x3f                # an extended floating point (kbn.TAGS, kbnheap.kl1): not modelled
NEW_ATOM0 = 0x10000         # the first atom new_atom gives: ours
VECT0 = 0x10                # VECTn (n = 1..6) is VECT0 + 2n, low bit as o/x
# A shoen's handle: {SHREC, the address of its shoen record}.  The tag
# is PIM/m-sourced (PIMOS debugger/inspector/tagtbl.kl1, 16#"38" SHREC);
# what it points at is OURS (asm/pimm_layout.py).  From 20h: no MRB bit.
SHREC = 0x38
# The merger (2026-12-01, the firmware's: i_merge): the input cell's tag
# MGHOK (PIMOS debugger/inspector/tagtbl.kl1:56), the record's count tag
# GOAL and foster-parent tag FPREC (the held microcode's writes at merge,
# ref/pu u3_goals), and the record's size
MGHOK, GOAL, FPREC = 0x28, 0x3c, 0x39
MERGER_SIZE = 5
# The priority range calculate_priority_from_minimum reads: the boot's
# foster-parent record, cells 9 / 10 = {INTo, ffffffff} / {INTo, 0} (held
# firmware 20f5-20f7, ref/pu/readme/u3e.md "U3e, twentieth step").
PRIO_HIGH, PRIO_LOW = 0xffffffff, 0
# put_reused_structure of a list gives the new cons MRB off, as put_list
# (F1 close, 2026-12-05; False only for ref/pu's 'reused_list_mrb_on')
REUSED_LIST_MRB_OFF = True
# THE CLOCK (system_timer, set_timer; fep.py's time of day): it advances
# with the instructions both models execute, one tick of the system
# timer (1/16 msec, PIMOS manual e-builtin.tex:1537-1549) every
# INSTRUCTIONS_PER_TICK instructions, counted before the instruction
# that reads it.  The rate: 615 KLIPS on append for one PIM/m processor
# (FGCS'92, M92 p. 425; docs/pim_architecture.md), the image's own
# append/3 (scsi_fep_module) taking 11 instructions a reduction, so
# 615000 * 11 instructions a second, 62.5 usec * 6.765e6 = 422.8 per
# tick.  That every instruction costs the same is OURS.
INSTRUCTIONS_PER_TICK = 423
from pimm_layout import (G_LINK, G_STATUS, G_CODE, G_ARGN, G_ARGS,  # noqa: E402
                         READY, SUSPENDED, TAKEN, S_NEXT, S_GOAL, S_SIZE,
                         MEMORY_CELLS, HEAP, HEAP_INSURANCE)
from pimm_layout import (SH_COUNT, SH_STATUS, SH_PARENT, SH_REPORT,  # noqa: E402
                         SH_GOAL, SH_SIZE, DORMANT, STARTED, TERMINATED,
                         REPORT_STARTED, REPORT_TERMINATED)
from pimm_layout import (SH_REDUCTIONS, SH_REMOVE, REMOVED,  # noqa: E402
                         REPORT_STATISTICS_STARTED, REPORT_STATISTICS,
                         REPORT_RETURN_RESOURCE)
from pimm_layout import (SH_MASK, STOPPED, REPORT_ABORTED,  # noqa: E402
                         REPORT_EXCEPTION, REPORT_STOPPED,
                         EXC_REDUCTION_FAILURE, EXC_RAISED, REPORT_RESOURCE_ADDED,
                         REPORT_RESOURCE_REPORT_ALLOWED)
from pimm_layout import (SH_RSC_HI, SH_RSC_LO, SH_RSC_FLAGS,  # noqa: E402
                         RSC_REPORT_DISALLOWED, REPORT_RESOURCE_LOW, RSC_NEAR)


class Unimplemented(Exception):
    pass


class BuiltinException(Unimplemented):
    """A body built-in's exception, raised inside the function a
    Machine.builtin call runs (2027-01-01; before, each was refused).
    Machine.builtin catches it and reports it (Machine.builtin_exception):
    num the firmware's exception number (EXC_*), pos the 1-origin
    argument position in register order, or None for the forms with no
    position (excpt_tbl.kl1 "FIRMWARE FORMAT" 41-52: only illegal_input
    has one there), or `word` the offending input, whose position
    Machine.builtin finds.  Met anywhere else it stays a refusal, with
    the old message."""
    def __init__(self, msg, num, pos=None, word=None):
        Unimplemented.__init__(self, msg)
        self.num, self.pos, self.word = num, pos, word


class Suspend(Exception):
    """The ready queue is empty and goals are still suspended."""


class Fail(Exception):
    """No clause applies (a reduction failure), or a body unification
    fails; then `terms` is the pair that would not unify."""
    terms = None


def unify_fail(text, a, b):
    e = Fail(text)
    e.terms = (a, b)
    return e


# unification_failure, exception number 10, Info {Pe, DataX, DataY}
# "without Caller" (PIMOS kernel/builtin/excpt_tbl.kl1 "FIRMWARE FORMAT"
# 56, translate 209-215; VPIM functions/f_reduce_exception_handler.psl.c
# 79-96 and the number, 2257, its tag bit 0x04000000, 2283)
EXC_UNIFICATION_FAILURE = 10
# illegal_input 0 and out_of_bounds 2, Info {Pe, Pos, Mod, Offs, ArgV}
# (excpt_tbl.kl1 "FIRMWARE FORMAT" 41-45; Machine.builtin_exception)
EXC_ILLEGAL_INPUT, EXC_OUT_OF_BOUNDS = 0, 2
# range_overflow 1, integer_overflow 3, integer_zero_division 4 and
# invalid_floating_point_operation 5, Info {Pe, Mod, Offs, ArgV}, no
# position (excpt_tbl.kl1 "FIRMWARE FORMAT" 46-50, translate 88-145)
EXC_RANGE_OVERFLOW, EXC_INTEGER_OVERFLOW, EXC_ZERO_DIVISION, EXC_INVALID_FLOAT = 1, 3, 4, 5
# deadlock 11 and merger_deadlock 12, their tag bits 16'8000000 and
# 16'10000000 (PIMOS macro/pimos/pimos/pimos.vmac 343-344, 364-365), Info
# in the firmware format (excpt_tbl.kl1 "FIRMWARE FORMAT" 58-66):
# Machine.dl_* below
EXC_DEADLOCK, EXC_MERGER_DEADLOCK = 11, 12
# the register the held compiler names for a reference nothing uses
# again: a variable with no register is given 31 (library/compiler/
# outp.kl1 convert_register_number 233-235), and the allocator wraps
# before it (regass.kl1 incrementRegister 253: at 30 back to 0)
R_VOID = 31
# the one-cell body unifications whose failure inside a shoen is reported
# and the body goes on (Machine.reduce); get_constant (two cells, the
# constant the second: a float or a wide integer) since 2027-01-01, met
# in the B3 PDSS test get_cnst_e (Get_Float), refused before
UNIFY_GOES_ON = ('get_atom', 'get_integer', 'get_value', 'get_bound_value', 'get_nil',
                 'get_constant')


def sx24(v):
    return v - (1 << 24) if v & 0x800000 else v


def sx16(v):
    v &= 0xffff
    return v - 0x10000 if v & 0x8000 else v


def signed(v):
    return v - (1 << 32) if v >> 31 else v


def f32(bits):
    """The IEEE single in a float word's 32 bits (docs/float.md)."""
    return struct.unpack('>f', struct.pack('>I', bits & M32))[0]


def to_f32(v):
    """A Python float rounded to IEEE single, to nearest even (the C
    cast inside struct.pack); a finite value beyond the largest single
    becomes the infinity of its sign.  The bits.  Used for constants
    only: the machine's operations round with round_f32 (ties away)."""
    try:
        return struct.unpack('>I', struct.pack('>f', v))[0]
    except OverflowError:
        return 0xff800000 if v < 0 else 0x7f800000


# The float built-ins follow the held PIM/m microcode (owner, 2026-12-07,
# in-session: "Match the firmware"; docs/float.md "The held behaviour").
# The held words (pimm.MEkbn, run by ref/pu/synth_float.py, HELD and
# SYNTHETIC) compute single floats on the integer ALU, and differ from
# IEEE's default in five ways (ref/pu/readme/family_f.md "FINDINGs"):
#   1 ties round away from zero (pack 369b-369c: + half an ulp, then a
#     truncating shift), subnormal results too;
#   2 a NaN operand fails every compare, not_equal included;
#   3 + - * / pass a NaN operand through (two NaN operands fail);
#   4 two infinities of the same sign fail every compare;
#   5 floating_point_to_integer fails for |x| >= 2^31, -2^31 included.
def round_f32(q, neg_zero=False):
    """The exact rational q rounded to single, ties away from zero (HELD,
    FINDING 1); beyond the largest single, the infinity of its sign (a
    tie at the top rounds away too).  q == 0 gives +0, or -0 with
    neg_zero.  The bits."""
    if q == 0:
        return 0x80000000 if neg_zero else 0
    sign = 0x80000000 if q < 0 else 0
    a = abs(q)
    e = a.numerator.bit_length() - a.denominator.bit_length()
    if Fraction(2) ** e > a:
        e -= 1                              # 2^e <= a < 2^(e+1)
    ulp = Fraction(2) ** (max(e, -126) - 23)
    n = a / ulp
    r = (n + Fraction(1, 2)).__floor__()    # half an ulp, then truncate
    v = r * ulp
    if v >= 2 ** 128:
        return sign | 0x7f800000
    return sign | struct.unpack('>I', struct.pack('>f', float(v)))[0]


def f32_exact(bits):
    """a finite single's exact value"""
    return Fraction(f32(bits))


def is_nan32(bits):
    return bits & 0x7f800000 == 0x7f800000 and bits & 0x7fffff != 0


def int_to_f32(i):
    """integer_to_floating_point: the 32-bit integer rounded to single,
    ties away from zero (HELD: 16777217 gives 4b800001)."""
    return round_f32(Fraction(i))


def f32_to_int(bits):
    """floating_point_to_integer: "ignoring decimal" (e-builtin.tex:582),
    towards zero; None on the overflow: an infinity, a NaN, or |x| >=
    2^31, -2^31 included (HELD: the range check 363a-363c is symmetric,
    an exponent field of 9e or more fails for either sign)."""
    if bits >> 23 & 0xff >= 0x9e:
        return None
    return int(f32(bits))


def f32_compare(fn, a, b):
    """The four compares (fn 0 equal, 1 not_equal, 2 less_than, 3
    not_less_than) of two singles' bits.  Fails (False) on a NaN operand
    (HELD: the class exits 35fa-35ff, 36a7) and on two infinities of the
    same sign (HELD: 3671 -> 35f9 compares the mantissas, 35ff the class
    fail); otherwise IEEE's order (+0 = -0)."""
    if is_nan32(a) or is_nan32(b):
        return False
    if a & 0x7fffffff == 0x7f800000 and a == b:
        return False
    x, y = f32(a), f32(b)
    return (x == y, x != y, x < y, x >= y)[fn]


def f32_op(fn, a, b):
    """floating_point_add/subtract/multiply/divide (function fn 0-3) of
    two singles' bits: the bits of the result, or None for an invalid
    operation, the cases the PIMOS manual lists as Fail, Exception
    (e-builtin.tex:508-573: inf + -inf, inf - inf, 0 * inf, 0/0 and
    inf/inf).  A NaN operand is passed through (HELD, FINDING 3: 36ca
    MDR1 <- the NaN operand), before the invalid cases (0 * NaN, inf -
    NaN give the NaN): its exponent and mantissa, the sign its own for
    add, flipped for subtract's second operand, the signs' exclusive or
    for multiply and divide; two NaN operands fail (HELD for 7fc00000
    with 7f800001, either order).  Finite results are the exact value
    rounded once, ties away from zero (round_f32).  x/0 for x not 0 is
    the infinity of the signs (e-builtin.tex:561)."""
    na, nb = is_nan32(a), is_nan32(b)
    if na and nb:
        return None
    if na or nb:
        n = a if na else b
        if fn == 0:
            s = n & 0x80000000
        elif fn == 1:
            s = (n if na else n ^ 0x80000000) & 0x80000000
        else:
            s = (a ^ b) & 0x80000000
        return s | n & 0x7fffffff
    x, y = f32(a), f32(b)
    inf = math.inf
    if fn == 0:
        if math.isinf(x) and math.isinf(y) and (x > 0) != (y > 0):
            return None
        if math.isinf(x) or math.isinf(y):
            return to_f32(x + y)
        q = f32_exact(a) + f32_exact(b)
        return round_f32(q, x + y == 0 and math.copysign(1, x + y) < 0)
    if fn == 1:
        if math.isinf(x) and math.isinf(y) and (x > 0) == (y > 0):
            return None
        if math.isinf(x) or math.isinf(y):
            return to_f32(x - y)
        q = f32_exact(a) - f32_exact(b)
        return round_f32(q, x - y == 0 and math.copysign(1, x - y) < 0)
    neg = (a ^ b) & 0x80000000 != 0
    if fn == 2:
        if (x == 0 and math.isinf(y)) or (math.isinf(x) and y == 0):
            return None
        if math.isinf(x) or math.isinf(y):
            return to_f32(-inf if neg else inf)
        return round_f32(f32_exact(a) * f32_exact(b), neg)
    if (x == 0 and y == 0) or (math.isinf(x) and math.isinf(y)):
        return None
    if y == 0 or math.isinf(x):
        return to_f32(-inf if neg else inf)
    if math.isinf(y):
        return 0x80000000 if neg else 0
    return round_f32(f32_exact(a) / f32_exact(b), neg)


def marked(w):
    """The word with its MRB on: a reference or a pointer that is, or
    may be, held more than once.  Integers and atoms are left alone
    (PDSS marks them too; nothing reads their bit), as are the tags
    from 20h, which have no such bit."""
    return (w[0] | 1, w[1]) if 4 <= w[0] < 0x20 and w[0] & ~1 not in (UNDF, HOOK) else w


# E1 (docs/speed_e1.md): trace sinks that read only a line's first
# character (ifs_sweep.Capped counts the lines and the `I` lines) are
# registered here by their exact class.  Such a sink is given the
# line's letter alone, as many lines and in the same order, so the
# counts and the budget's stop are the same; the text, never read, is
# not formatted (and n such lines at once by its many(letter, n)).
# Every other sink (a list, a file, a lockstep's) gets
# the whole line as before.  OURS, a speed measure, not machine state.
TERSE = set()
_list_get = list.__getitem__
_INAME = {}            # reduce(): an instruction's name -> its method's name
_BITS = bytes.maketrans(b'01', b'\x00\x01')     # string(): '0'/'1' to 0/1


class _Regs(list):
    """A register file; every write is traced."""

    def __setitem__(self, i, w):
        list.__setitem__(self, i, w)
        tr = self.machine.tr
        if tr is not None:
            if tr.__class__ in TERSE:
                tr.append(self.letter)
            else:
                tr.append('%s %d %02x%08x' % (self.letter, i, w[0], w[1]))


class _Code(list):
    """The code as loaded; an index past it is a cell of the heap."""

    def __getitem__(self, i):
        if isinstance(i, int) and i >= len(self):
            m = self.machine
            return m.mem[m.load + i]
        return list.__getitem__(self, i)


class _Mem(dict):
    """Memory; every write is traced."""

    def __setitem__(self, a, w):
        m = self.machine
        if not m.load <= a < m.load + m.size:
            raise RuntimeError('write outside memory: %x' % a)
        dict.__setitem__(self, a, w)
        tr = m.tr
        if tr is not None:
            if tr.__class__ in TERSE:
                tr.append('M')
            else:
                tr.append('M %d %02x%08x' % (a - m.load, w[0], w[1]))

    def block(self, a, ws):
        """ws written to a, a + 1, ...: the same as one write per cell,
        in order, each traced (E1: one call for a string's words)."""
        m = self.machine
        n = len(ws)
        if not (m.load <= a and a + n <= m.load + m.size):
            for i, w in enumerate(ws):
                self[a + i] = w
            return
        tr = m.tr
        if tr is None:
            dict.update(self, zip(range(a, a + n), ws))
        elif tr.__class__ in TERSE:
            dict.update(self, zip(range(a, a + n), ws))
            tr.many('M', n)
        else:
            put, ap, base = dict.__setitem__, tr.append, a - m.load
            for i, w in enumerate(ws):
                put(self, a + i, w)
                ap('M %d %02x%08x' % (base + i, w[0], w[1]))


class Machine:
    # the tags (MRB off) of an unbound cell: a variable, one with goals
    # waiting (a PE adds its exported variables', pimm_pe.py)
    VAR_TAGS = (UNDF, HOOK, MGHOK)

    # the merger's list (2026-11-24 to 2026-12-01): ready goals of the
    # stub merge_in, taken before the ready queue.  The merger is the
    # firmware's since 2026-12-01 (i_merge) and nothing goes on this list;
    # mq, mwh, mwt stay 0 (pick and the collectors still read them).
    mq = mwh = mwt = 0

    # PIM/m's ready-queue priorities (pimm_pe.py "The scheduler", rows 9,
    # 20, 21 of docs/native_full_support.md): a PE of a System only; None
    # here, so a one-PE Machine (and every checkpoint, which has no such
    # attribute) is untouched.  Read below only by builtin()'s waiting
    # record and create_shoen.
    prio = None

    def __setstate__(self, state):
        """Unpickling a checkpoint: one made before the merger replacement
        (2026-12-01) holds goals of the stub merge_in, whose cells
        $merger_unify now occupies, and merger inputs that are variables
        with such goals, not {MGHOK} cells: it would run on silently
        wrong.  Refused; remake it (longrun_ipl.py --reference --save)."""
        if '$merge_in' in state.get('stubs', {}):
            raise RuntimeError('a checkpoint made before the merger replacement (2026-12-01;'
                               ' its stubs name $merge_in): remake it (ref/pimm/longrun_ipl.py'
                               ' --reference --save, then --go --fep --save-prompt)')
        self.__dict__.update(state)

    def __init__(self, image=None, heap=HEAP, size=MEMORY_CELLS):
        self.im = image or kbndis.Image()
        self.load = self.im.load
        self.size = size
        # The lockstep trace (docs/pimm_semantics.md "Trace"): None, or a
        # list that receives one line per event.
        self.tr = None
        # code = the image, then the built-in stubs
        stubs, self.stubs = pimm_stubs.build(len(self.im.cells))
        # code is fetched from here: the image and the stubs as loaded,
        # and beyond them the heap, where a module the IPL builds lies
        self.cells = _Code(list(self.im.cells) + stubs)
        self.cells.machine = self
        assert len(self.cells) <= heap
        self.mem = _Mem({self.load + i: c for i, c in enumerate(self.cells)})
        self.mem.machine = self
        self.reg = _Regs([(INT, 0)] * 256)
        self.reg.machine, self.reg.letter = self, 'R'
        self.argv = _Regs([(INT, 0)] * 256)   # arguments of the goal being built
        self.argv.machine, self.argv.letter = self, 'A'
        self.hp = self.load + heap            # heap pointer: the next free cell
        self.rq = 0                           # ready queue: the newest goal record
        # the current shoen: the shoen record of the goal taken from the
        # ready queue; 0 for the root (no record) and between runs
        self.shoen = 0
        # the reductions of the goal in hand so far (shoen stage 2): one
        # for each execute and for its proceed (end_reduction)
        self.chain = 0
        self.next_atom = NEW_ATOM0            # new_atom's counter (ours)
        self.supplied = []                    # supply_atom_number's calls: not machine state
        self.sp = 0                           # structure pointer: where write_* stores next
        self.optab = opcode_table()
        self.optab[(0x22, 0x01)] = ('unify_step',)   # ours: asm/pimm_stubs.py
        self.optab[(0x22, 0x02)] = ('to_processor',)  # ours: asm/pimm_stubs.py
        # instruction names by code address; for code in the heap this
        # assumes a heap cell is never reused for other code
        self.names = {}
        # statistics, not machine state
        self.nsusp = 0
        self.steps = 0
        self.reductions = 0
        self.builtin_waits = 0
        self.goal_waits = 0
        # the SCSI device (ref/pimm/fep.py), None if there is none; its
        # commands that wait for the device; counts
        self.fep = None
        self.scsi_waiting = []
        self.scsi_commands = 0
        self.scsi_deferred = 0
        # every answer the device gave, in order: what driver.py writes
        # into a script as the bench's device tape (docs/pimm_semantics.md
        # "Trace", the B line)
        self.scsi_tape = []

    def event(self, text):
        if self.tr is not None:
            self.tr.append(text)

    # ---- data ----------------------------------------------------
    # The structure pointer.  sp_single: it was set by wait_vector_N
    # from a vector reached with every MRB off, so that read_variable
    # takes the elements as they are; anything else that sets it
    # clears that.
    @property
    def sp(self):
        return self._sp

    @sp.setter
    def sp(self, a):
        self._sp = a
        self.sp_single = False

    # R7G stage 5 (2026-11-25): the heap limit, in cells, 0 for none (the
    # memory alone bounds the heap).  INFERENCE/OURS, the rule in
    # pimm_gc.py's header ("When memory runs out"): an allocation that
    # takes the heap past the limit less HEAP_INSURANCE asks for a
    # collection, as collect_garbage does (VPIM b_IfHeapLimitWarning, the
    # _PAGE_ALLOC_FAIL_EVENT, f_RequestLocalGC at the next goal switch);
    # once the heap has been collected, one past the limit itself is the
    # end (VPIM's "PANIC Heap Overflow").  A class default: a machine
    # pickled before it has none.  The core's: PimmGBox.bsv take, RESTORE 5
    heap_limit = 0
    # bind's rule for any variable bound to another (OURS, a switch)
    mark_bound = False

    def alloc(self, n):
        a = self.hp
        if a + n >= self.load + self.size:
            raise RuntimeError('heap full')
        if self.heap_limit:
            lo = getattr(self, 'heap_lo', None)
            used = a + n - (lo or self.load + HEAP)
            if n > HEAP_INSURANCE:
                # larger than the margin the request below leaves (a string
                # of 65,535 characters copied: HELIC-II, IFS No.54): not an
                # overrun before the collection it asks for (OURS, as the
                # limit is)
                big = getattr(self, 'heap_big', (lo, 0))
                self.heap_big = (lo, n + (big[1] if big[0] == lo else 0))
            if lo and used > self.heap_limit:
                big = getattr(self, 'heap_big', (lo, 0))
                if big[0] != lo or used - big[1] > self.heap_limit:
                    raise RuntimeError('heap full: past the heap limit')
            if used > self.heap_limit - HEAP_INSURANCE:
                self.gc_request = True
                # on a PE (pimm_pe.py), a chain that would run past the
                # limit before the goal switch that collects ends at its
                # next execute, the slit check (machine.rs alloc)
                if used > self.heap_limit - HEAP_INSURANCE // 2:
                    self.slit_at = 0
        self.hp += n
        return a

    def new_var(self):
        a = self.alloc(1)
        self.mem[a] = (UNDF, 0)
        return (REF, a)

    def deref(self, w):
        """Follow references; the result is a value, or the reference to
        an unbound cell (UNDF, or HOOK when goals wait on it), or to a
        merger's input cell (MGHOK).  If any
        reference on the way has its MRB on, so has the result (PDSS
        emulator/deref.c: SetAll(reg, ..., MRBON))."""
        on = False
        while w[0] & ~1 == REF:
            on = on or bool(w[0] & 1)
            c = self.mem[w[1]]
            if c[0] == UNDF or c[0] & ~1 == HOOK or c[0] == MGHOK:
                break
            w = c
        return marked(w) if on else w

    def unbound(self, w):
        return w[0] & ~1 == REF               # after deref

    # The MRB of a variable's new value is the OR of the value's and of the
    # path's that reached the variable (HELD-SOURCE: VPIM functions/
    # f_reduce_active_unify.psl.c 15-49, f_IfSuccessActUnifyWithPtrMRBX;
    # PDSS emulator/unify.c, `Mrbof(reg)|Mrbof(list)` at every bind): the
    # variable's other references may be unmarked.  Without it a structure
    # two paths reach is read as held once: an update in place that the
    # other path sees, or a deadlock that is none (rodin_run on 8 PEs, 4 of
    # 4 schedules, 2026-12-27; docs/pimm_semantics.md "The MRB").  On in
    # pimm_pe.PE and in ref/native's Systems.  OFF here: the Bluespec core
    # does not do it, and the lockstep compares the two line for line; to be
    # turned on with the core's (docs/ifs_apps.md 9)
    bind_marks = False

    def bind(self, ref, w):
        """Write w over the unbound cell, then wake every goal hooked on
        it, in list order (the most recently hooked first).  A merger's
        input cell is not written: the merger acts (merger_bind).  A
        variable goals wait on, met with one: merger_wait."""
        old = self.mem[ref[1]]
        if old[0] == MGHOK:
            self.merger_bind(ref, w)
            return
        if old[0] & ~1 == HOOK and w[0] & ~1 == REF and self.mem[w[1]][0] == MGHOK:
            self.merger_wait(ref, w)
            return
        if self.bind_marks and ref[0] & 1:
            w = marked(w)
        if self.mark_bound and ref[0] & 1 and w[0] == REF:
            # a variable bound to another: the cell written is MRB on if
            # either path is (HELD-SOURCE, VPIM f_reduce_active_unify.psl.c
            # f_IfSuccessActUnifyWithPtrMRBX: "the MRB of the variable is
            # the OR of the pointer register's and the new value's").  The
            # variable's was dropped until 2026-12-27, OBSERVED in QUIXOTE
            # (IFS No.11): a stream given to a merger and to a goal went to
            # the merger alone, and two goals reading one list were
            # reported as a deadlock.  A bound value keeps its own tag as
            # before (OURS, left: whoever reads it comes through a REFx).
            # Only with mark_bound on: the pinned counts of the runs so far
            # were made without it (ref_scsi.py's move)
            w = marked(w)
        self.mem[ref[1]] = w
        if old[0] & ~1 == HOOK:
            alone = self.__dict__.get('_dl_alone')
            s = old[1]
            while s:
                g = self.mem[s + S_GOAL][1]
                st = self.mem[g + G_STATUS][1]      # shoen << 2 | status
                if st & 3 == SUSPENDED and self.parked(g, st):
                    # S4's stale-hook fix (ported 2026-12-10 from
                    # ref/native src/machine.rs bind_base; owner decision 7,
                    # docs/multicore_plan.md section 7).  A goal parked by
                    # taken_check on a stopped or exhausted shoen is
                    # SUSPENDED too, so a hook left from an earlier
                    # suspension on two or more variables would wake it
                    # while it is still on the parked list, and the
                    # shoen's release would queue it again (a cycle in
                    # the ready queue).  Every hook of a parked goal is
                    # stale (it was taken to run), so it wakes nothing.
                    # INFERENCE from VPIM (HELD-SOURCE
                    # f_reduce_susp_resume.psl.c f_WakeUpProcess_Sub,
                    # about line 1013: a goal waiting on several variables
                    # is woken once, the shared flag's goal pointer swapped
                    # to EOL); the parked case and the parked-list lookup
                    # (not VPIM's one-shot flag) are OURS.
                    self.ran_stale_wake()
                elif st & 3 == SUSPENDED:
                    self.event('W %d' % (g - self.load))
                    if alone:
                        alone.pop(g, None)
                    self.mem[g + G_STATUS] = (INT, st & ~3 | READY)
                    self.ready(g)
                    self.nsusp -= 1
                s = self.mem[s + S_NEXT][1]

    def ran_stale_wake(self):
        """Counts the stale-hook path (bind): not in the trace, as on
        ref/native's one machine.  PIMM_STALE_NOTE=FILE in the
        environment appends one line to FILE each time (for a
        re-verification run; forked children and captured output
        included)."""
        self.stale_wakes = self.__dict__.get('stale_wakes', 0) + 1
        note = os.environ.get('PIMM_STALE_NOTE')
        if note:
            with open(note, 'a') as f:
                f.write('PIMM_STALE_WAKE pid %d count %d argv %s\n'
                        % (os.getpid(), self.stale_wakes, ' '.join(sys.argv)[:200]))

    def parked(self, g, st):
        """Goal g (status st, SUSPENDED) is on the parked list of a
        shoen at or above its own (taken_check's park), not waiting on a
        variable.  ref/native Machine::parked, the same walk (reads
        only; a goal of no shoen is never parked)."""
        if not st >> 2:
            return False
        mem = self.mem
        sh = self.load + (st >> 2)
        while sh:
            p = mem[sh + SH_GOAL][1]
            n = 0
            while p and n < 1 << 24:
                if p == g:
                    return True
                p = mem[p + G_LINK][1]
                n += 1
            sh = mem[sh + SH_PARENT][1]
        return False

    def ready(self, g):
        """A woken goal goes on the ready queue.  (Until the merger
        became the firmware's, 2026-12-01, a woken goal of the stub
        merge_in went on the merger's list, mq; nothing goes there now.)"""
        self.mem[g + G_LINK] = (INT, self.rq)
        self.rq = g

    def unify(self, a, b):
        a, b = self.deref(a), self.deref(b)
        if self.unbound(a):
            if not (self.unbound(b) and b[1] == a[1]):
                if self.deadlocks and self.unbound(b) and self.dl_unify(a, b):
                    return
                self.bind(a, b)
            return
        if self.unbound(b):
            self.bind(b, a)
            return
        if a[0] & ~1 != b[0] & ~1:
            raise unify_fail('unify %r %r' % (a, b), a, b)
        if a[0] & ~1 in (INT, ATOM, FLT):    # a float by its bits (atomic())
            if a[1] != b[1]:
                raise unify_fail('unify %r %r' % (a, b), a, b)
            return
        if a[0] & ~1 == VECT0:
            # Two null vectors {} (the size, 0, in the tag; no cells,
            # put_vector_0): unified, nothing to compare.  VPIM's active
            # unification of two vectors compares their sizes and, equal,
            # forks the element unifier for that many elements, here none
            # (functions/f_reduce_active_unify.psl.c 446-471,
            # f_Unify_Vect_Vect); pimm.py's passive form already takes
            # them so (equal_other, `the null vector`).  Refused
            # here before (`unify of (17, 0) and (16, 0)`, the IFS
            # sweep's gdcc in its algebraic solver after the query,
            # OBSERVED 2026-11-28)
            return
        if a[0] & ~1 == STRG:
            # Two string objects (since 2027-01-01; refused before, and
            # the Bluespec core still stops there): unified when their
            # descriptors (element size, length) and all their words are
            # equal, else a failure (VPIM i_KlbUnifyBound_Sub,
            # interpreter/klb_unify_bound.psl.c 286-292: p_IfTypeEQ, then
            # f_IfStringEqual, else FailActiveUnify; wait_value's
            # comparison here).  Met in the B3 PDSS test get_val_e and
            # the KLIC atomfunc and vecstr
            if a[1] != b[1]:
                n = self.mem[a[1]][1] & 0xffffff
                if self.mem[a[1]] != self.mem[b[1]] or any(
                        self.mem[a[1] + i][1] != self.mem[b[1] + i][1] for i in range(1, n + 1)):
                    raise unify_fail('unify %r %r' % (a, b), a, b)
            return
        if a[0] & ~1 == LIST or VECT0 + 2 <= a[0] & ~1 <= VECT0 + 14:
            # Two lists, or two vectors of the same size (of up to six:
            # the size is in the tag, so the tags were equal).  Not
            # unified here: a goal is made that unifies the elements
            # when it runs, as PDSS does (emulator/unify.c
            # make_unify_list_list_goal_and_enqueue,
            # make_unify_vector_vector_goal_and_enqueue).  What PIM/m's
            # firmware did is not known.  The goal's code is the stub
            # unify_step (asm/pimm_stubs.py).  The same object against
            # itself makes a goal too, as in PDSS.  Two vectors of seven
            # or more (2026-11-24): their sizes are in memory, so they
            # are compared in the goal's steps, not here (OURS; PDSS
            # active_unify_with_vector compares the lengths first: a
            # failure either way)
            self.record(READY, self.stubs['$unify_step']['addr'], [a, b, (INT, 0)])
            return
        # a module, anything else
        raise Unimplemented('unify of %r and %r' % (a, b))

    # strings: {STRG, address} -> {CDESC, pad << 27 | type << 24 | words},
    # then `words` cells of 32 bits, elements packed from the top.
    # type 3 = 8-bit elements, 4 = 16-bit, 5 = 32-bit, 0 = 1-bit
    # (kbnheap.kl1 string_cdesc:168-175).  The pad is two bits at 27
    # for types 3..5 and five bits at 27 for type 0: (32 - Len mod 32)
    # << 27, the 32 of a whole last word falling out of the word.
    # VPIM: "the element sizes are 1, 8, 16 and 32"
    # (interpreter/klb_body_blt_struct.psl.c kblt_b_search_character,
    # its PreCondition); element 0 is the top bit of the first word, as
    # for the other sizes (2026-11-25, met compiling the primer's
    # sample1: compiler/reg.kl1 new_string(Str, Size, 1)).
    def string(self, w):
        t, v = self.mem[w[1]]
        if t != CDESC:
            raise RuntimeError('string without a descriptor at %x' % w[1])
        typ, words = (v >> 24) & 7, v & 0xffffff
        pad = (v >> 27) & (31 if typ == 0 else 3)
        if typ not in (0, 3, 4, 5):
            raise Unimplemented('string element type %d' % typ)
        size = 1 << typ if typ else 1
        mem = self.mem
        a = w[1] + 1
        # E1: the words unpacked whole (struct, a bit string), the
        # elements as the shifts per element gave them: only a word's
        # low 32 bits are read
        xs = [mem[a + i][1] & M32 for i in range(words)]
        if size == 8:
            out = list(struct.pack('>%dI' % words, *xs))
        elif size == 16:
            out = list(struct.unpack('>%dH' % (2 * words), struct.pack('>%dI' % words, *xs)))
        elif size == 32:
            out = xs
        else:
            out = list(''.join([format(x, '032b') for x in xs]).encode().translate(_BITS))
        return size, out[:len(out) - pad]

    def string_length(self, w):
        """(size, len(elements)) of string(w), from its descriptor: the
        same checks and the same answer, the elements not read (E1)."""
        t, v = self.mem[w[1]]
        if t != CDESC:
            raise RuntimeError('string without a descriptor at %x' % w[1])
        typ, words = (v >> 24) & 7, v & 0xffffff
        pad = (v >> 27) & (31 if typ == 0 else 3)
        if typ not in (0, 3, 4, 5):
            raise Unimplemented('string element type %d' % typ)
        size = 1 << typ if typ else 1
        n = words * (32 // size)
        return size, len(range(n)[:n - pad])

    def string_element(self, w, i):
        """string(w)[1][i], or None when i is not an element's index:
        one word read (E1)."""
        size, n = self.string_length(w)
        if not 0 <= i < n:
            return None
        per = 32 // size
        x = self.mem[w[1] + 1 + i // per][1]
        return (x >> (32 - size * (i % per + 1))) & ((1 << size) - 1)

    def new_string(self, n, size):
        """A new string of n zero elements of `size` bits."""
        if size not in (1, 8, 16, 32) or n < 0:
            raise Unimplemented('new_string(%d, %d)' % (n, size))
        return self.make_string(size, [0] * n)

    def set_element(self, s, i, e):
        """A copy of string s with element i set to e.  The machine may
        update in place when s is singly referenced; this model always
        copies."""
        size, elems = self.string(s)
        if not 0 <= i < len(elems):
            raise Unimplemented('built-in exception: string index %d' % i)
        elems = list(elems)
        elems[i] = e & ((1 << size) - 1)
        return self.make_string(size, elems)

    def element(self, s, i):
        e = self.string_element(s, i)
        if e is None:
            raise Unimplemented('built-in exception: string index %d' % i)
        return (INT, e)

    def make_string(self, size, elems):
        typ = {1: 0, 8: 3, 16: 4, 32: 5}[size]
        per = 32 // size
        words = (len(elems) + per - 1) // per
        pad = words * per - len(elems)
        a = self.alloc(1 + words)
        self.mem[a] = (CDESC, (pad << 27) | (typ << 24) | words)
        padded = list(elems) + [0] * pad
        # E1: packed whole (struct, a bit string), each element masked
        # to its size as the shifts did
        if size == 8:
            try:
                b = bytes(padded)             # every element 0..255
            except (ValueError, TypeError):
                b = bytes([e & 0xff for e in padded])
            xs = struct.unpack('>%dI' % words, b)
        elif size == 16:
            try:
                b = struct.pack('>%dH' % len(padded), *padded)
            except struct.error:
                b = struct.pack('>%dH' % len(padded), *[e & 0xffff for e in padded])
            xs = struct.unpack('>%dI' % words, b)
        elif size == 32:
            xs = [e & M32 for e in padded]
        else:
            bits = ''.join(['1' if e & 1 else '0' for e in padded])
            xs = [int(bits[32 * i:32 * i + 32], 2) for i in range(words)]
        self.mem.block(a + 1, [(INT, x) for x in xs])
        return (STRG | 1, a)

    # vectors: {VECTn, address} -> n element cells, n = 1..6, no header
    # (library/kbn/kbnheap.kl1 heap/10; a functor term f(a,b) is the
    # vector {f, a, b}).  Longer vectors have a descriptor: not modelled.
    def term(self, w):
        """A term read out of memory, for tests: an integer, an atom's
        name, a tuple for a vector, a string as (bits, elements), or
        None for an unbound variable."""
        w = self.deref(w)
        t = w[0] & ~1
        if self.unbound(w) or t in self.VAR_TAGS:    # the latter: an element cell
            return None
        if t == INT:
            return signed(w[1])
        if t == ATOM:
            return [] if w[1] == 0 else self.im.atom(w[1])
        if t == LIST:
            # a Python list when the tail is one, else ('|', car, cdr)
            car, cdr = self.term(self.mem[w[1]]), self.term(self.mem[w[1] + 1])
            return [car] + cdr if isinstance(cdr, list) else ('|', car, cdr)
        if t == STRG:
            return self.string(w)
        if w[0] == COD:
            return ('COD', w[1] - self.load)
        if w[0] == MOD:                      # tags from 20h have no MRB bit
            return ('MOD', self.mem[w[1]][1] & 0xffffff)
        if w[0] == SHREC:
            return ('SHREC', w[1] - self.load)
        if w[0] == FLT:
            return ('FLT', w[1])
        if VECT0 <= t <= VECT0 + 14:
            n, a = self.vsize(w), self.vbase(w)
            return tuple(self.term(self.mem[a + i]) for i in range(n))
        raise Unimplemented('term with tag %02x' % w[0])

    # ---- goals -----------------------------------------------------
    def record(self, status, code, args, shoen=None):
        """Write a goal record; code is a cell index.  It belongs to the
        current shoen and is counted there; with `shoen` (a shoen
        record: create_shoen's first goal) to that one, not counted."""
        g = self.alloc(G_ARGS + len(args))
        self.mem[g + G_LINK] = (INT, self.rq if status == READY else 0)
        self.mem[g + G_STATUS] = self.gstatus(status, shoen)
        self.mem[g + G_CODE] = (INT, self.load + code)
        self.mem[g + G_ARGN] = (INT, len(args))
        for i, a in enumerate(args):
            self.mem[g + G_ARGS + i] = a
        if shoen is None:
            self.counted()
        if status == READY:
            self.rq = g
        elif status == SUSPENDED and self.deadlocks:
            self.dl_known('susp_known', g)
        return g

    # ---- the shoen ---------------------------------------------------
    # Stages 1 and 2: create_shoen, start_shoen, termination,
    # shoen_statistics, remove_shoen.  What is
    # PIM/m-sourced is said at each place; the record, the count, the
    # parked first goal and when a message is reported are not (they
    # are carried over from PDSS and VPIM, or ours): docs/
    # pimm_semantics.md "Shoen".
    def gstatus(self, status, shoen=None):
        """A goal record's status cell: {INT, shoen << 2 | status}, the
        shoen as its record's address relative to the load address; the
        root is 0, so a goal outside every shoen has the plain status
        (OURS, asm/pimm_layout.py)."""
        sh = self.shoen if shoen is None else shoen
        return (INT, ((sh - self.load) << 2 if sh else 0) | status)

    def counted(self):
        """A goal record has been written while a shoen is current: one
        more on its count.  Nothing for the root.  (Carried over from
        PDSS: record.h number_of_children, counted up where a goal
        record is made.)"""
        if self.shoen:
            a = self.shoen + SH_COUNT
            self.mem[a] = (INT, self.mem[a][1] + 1)

    def report(self, sh, code, car=None):
        """A message on a shoen's report stream: its unbound tail is
        bound to [code | NewTail] (or [car | NewTail]), waking the
        goals that wait on it, and NewTail is the tail from now on
        (OURS).  The tail is followed through references (create_shoen
        run from its stub has its Report bound to the caller's
        variable); a tail that someone has bound to a value (or that
        remove_shoen has closed) is refused."""
        c = self.alloc(2)
        self.mem[c] = (INT, code) if car is None else car
        self.mem[c + 1] = (UNDF, 0)
        tail = self.deref(self.mem[sh + SH_REPORT])
        if not self.unbound(tail):
            raise Unimplemented('the report stream of a shoen is bound to %r' % (tail,))
        self.unify(tail, (LIST, c))
        self.mem[sh + SH_REPORT] = (REF, c + 1)

    def report3(self, sh, code, h, lo):
        """A message {code, H, L} on the report stream: the vector's
        three cells, then the list cell as report() makes it."""
        v = self.alloc(3)
        self.mem[v] = (INT, code)
        self.mem[v + 1] = (INT, h & 0xffffffff)
        self.mem[v + 2] = (INT, lo & 0xffffffff)
        self.report(sh, None, car=(VECT0 + 6, v))

    def remove(self, sh):
        """A terminated shoen is removed: {14, H, L}, return_resource
        with the resource left (R7L, 2026-11-25: "The remaining amount
        of the resource when the shoen execution terminated is reported
        with this message", manual e-shoen.tex:246; a shoen that went
        past its bound has none left, 0), then the report stream is
        closed (its tail unified with []) and the record marked
        REMOVED.  VPIM's order (f_shoen_control.psl.c:547-575,
        f_shoen_with_fp.psl.c:69-71: return_resource, close, reclaim),
        not PIM/m-sourced.  (Until R7L this was {14, 0, 0}, no resource
        being modelled.)"""
        left = max(self.rsc_left(sh), 0)
        self.report3(sh, REPORT_RETURN_RESOURCE, left >> 32, left)
        tail = self.deref(self.mem[sh + SH_REPORT])
        if not self.unbound(tail):
            raise Unimplemented('the report stream of a shoen is bound to %r' % (tail,))
        self.unify(tail, NIL)
        self.mem[sh + SH_STATUS] = (INT, REMOVED)

    def end_reduction(self):
        """The run of a goal has ended (proceed or suspend; not
        execute, which goes on with the same goal).  First its
        reductions (self.chain: each execute, and the proceed) are
        added to its shoen's SH_REDUCTIONS.  Then one less on the
        shoen's count.  A suspension wrote its record first (+1), so it
        nets nothing.  At 0 the shoen has terminated: its status says
        so, 12 (terminated) is reported (and if remove_shoen came
        first, it is removed now: 14, the close), and its parent, of
        which it was one, gets its reductions added and loses one in
        turn.  Nothing for the root.

        What a reduction is: the PIMOS manual (e-shoen.tex:388-395, the
        profile's counts) has reductions = dequeues and executes less
        suspensions, which is one per execute and one per proceed; PDSS
        counts there too (emulator/emulate.c:333-365, KL1B_PROCEED,
        KL1B_EXECUTE, KL1B_EXECUTE_EXTERNAL).  That a statistic covers
        the descendant shoen is the manual's (e-shoen.tex:234); adding
        a child's total to its parent at its termination is PDSS's
        (shoen.c:293).  Writing the cell once per run, at its end, is
        OURS.

        Carried over from PDSS (emulator/emulate.c:340 "if(--number_
        of_children == 0){ terminate_shoen(); }"; shoen.c:280-309: the
        parent's count, the report, recursing) and VPIM (functions/
        f_shoen_with_fp.psl.c:86: `terminated` alone while the control
        stream is open); not PIM/m-sourced.  The code 12 is
        (asm/pimm_layout.py).

        Before that (R7L, 2026-11-25), the resource: 2 for each of the
        run's reductions ("1 for goal creation and 1 for termination of
        the reduction, thus 2 is taken for each reduction", manual
        e-shoen.tex:42) is taken from the resource left of the goal's
        shoen and of every shoen above it, innermost first (a shoen's
        consumption includes its descendants', e-shoen.tex:234; VPIM
        supplies a child shoen's resource from its parent's foster
        parent, f_shoen_with_fp.psl.c f_CheckShoenResourceLeftMargin).
        Taking it once per run, at its end, without VPIM's supply
        units, is OURS.  Nothing for the root, nor for a run of no
        reduction."""
        if self.chain:
            cls = type(self)
            if cls.rsc_left is Machine.rsc_left and cls.set_rsc_left is Machine.set_rsc_left \
                    and cls.chain_of is Machine.chain_of:
                # E1: chain_of, rsc_left and set_rsc_left inlined: the
                # same reads and writes in the same order
                mem, d, sh = self.mem, 2 * self.chain, self.shoen
                while sh:
                    v = mem[sh + SH_RSC_HI][1] << 32 | mem[sh + SH_RSC_LO][1]
                    if v >> 63:
                        v -= 1 << 64
                    v -= d
                    if not -(1 << 63) <= v < 1 << 63:
                        raise Unimplemented('the resource left of a shoen past 64 bits: %d' % v)
                    v &= (1 << 64) - 1
                    mem[sh + SH_RSC_HI] = (INT, v >> 32)
                    mem[sh + SH_RSC_LO] = (INT, v & M32)
                    sh = mem[sh + SH_PARENT][1]
            else:
                for sh in self.chain_of(self.shoen):
                    self.set_rsc_left(sh, self.rsc_left(sh) - 2 * self.chain)
        self.ended(self.shoen, self.chain)

    def ended(self, sh, red):
        """The end of one of shoen sh's goals (or of a child shoen whose
        total is red): as end_reduction says, from sh up."""
        while sh:
            red = self.mem[sh + SH_REDUCTIONS][1] + red & 0xffffffff
            self.mem[sh + SH_REDUCTIONS] = (INT, red)
            n = self.mem[sh + SH_COUNT][1] - 1 & 0xffffffff
            self.mem[sh + SH_COUNT] = (INT, n)
            if n:
                break
            self.terminate(sh)
            sh = self.mem[sh + SH_PARENT][1]

    def terminate(self, sh):
        """A shoen terminates: TERMINATED, 12, and the removal if a
        remove_shoen came first."""
        self.mem[sh + SH_STATUS] = (INT, TERMINATED)
        self.report(sh, REPORT_TERMINATED)
        if self.mem[sh + SH_REMOVE][1]:
            self.remove(sh)

    # ---- shoen stage 3: exceptions, stop, abort -------------------------
    def chain_of(self, sh):
        """The shoen sh and those above it, innermost first (reads only)."""
        while sh:
            yield sh
            sh = self.mem[sh + SH_PARENT][1]

    def exception(self, num, tag, *slots):
        """An exception: reported to the innermost shoen, from the
        current one up, whose mask AND tag is not 0 (PIM/m-sourced: the
        PIMOS manual e-shoen.tex:57 "the innermost parent shoen for
        which AND of the exception tag and the mask pattern is not 0";
        its raise/3 hint, :776, says "is 0", taken as a slip: with
        execute/4's mask -1 nothing would ever be reported.  VPIM's
        s_IfExceptionMasked accepts only if mask AND tag = tag, which
        differs for a tag of several bits).  None accepts it: refused
        (OURS: what the machine did is not sourced).

        What is done, in VPIM's order (f_reduce_exception_handler.psl.c
        f_Failure_Sub, f_Raise_Sub: carried over, not PIM/m-sourced):
        two fresh variables NewCode and NewArgv; a READY goal
        apply(NewCode, NewArgv) of the CURRENT shoen, counted there (so
        the shoen does not terminate until the handler binds them: the
        manual, e-shoen.tex:59-60); the Info vector {Pe, Slot, ..}
        (three slots for a reduction or unification failure and a
        raise, five for a built-in's exception: builtin_exception), Pe = 0,
        the one processor (OURS; the image's exception_table:translate/4
        turns it into a node number); then the message {2, num, Info,
        NewCode, NewArgv} (pimos.vmac shoen#exception, the image's
        report/2) on the report stream of the shoen found.  A slot may be
        a function that makes it, called after the goal (the ArgV of a
        reduction failure: VPIM makes it there)."""
        target = 0
        for sh in self.chain_of(self.shoen):
            if self.mem[sh + SH_MASK][1] & tag:
                target = sh
                break
        if not target:
            raise Unimplemented('an exception (tag %x) no shoen accepts' % tag)
        nc, na = self.new_var(), self.new_var()
        self.record(READY, self.stubs['apply']['addr'], [nc, na])
        slots = [c() if callable(c) else c for c in slots]
        info = self.alloc(1 + len(slots))
        self.mem[info] = (INT, 0)
        for k, c in enumerate(slots):
            self.mem[info + 1 + k] = c
        iw = (VECT0 + 2 + 2 * len(slots), info)
        m = self.alloc(5)
        self.mem[m] = (INT, REPORT_EXCEPTION)
        self.mem[m + 1] = (INT, num)
        self.mem[m + 2] = iw
        self.mem[m + 3] = nc
        self.mem[m + 4] = na
        self.report(target, None, car=(VECT0 + 10, m))

    def builtin_exception(self, num, pos, pc, argv):
        """A body built-in's exception (2026-11-30, the IFS sweep's
        p_chal_gdcc3: set_vector_element), number num, its tag bit
        16 + num (PIMOS manual e-shoen.tex 818-830: illegal_input 16,
        out_of_bounds 18), by the path of the others (exception()).
        Info in PIM/m's FIRMWARE FORMAT, KNOWN from its one reader,
        PIMOS's kernel/builtin/excpt_tbl.kl1 (exception_table, "for
        PIM/m (Multi-PSI)", 36-62, translate/6 74-117):
        {Pe, Pos, Mod, Offs, ArgV} for illegal_input ("Pos is 1
        origin") and for out_of_bounds' form with a position (the form
        without one, {Pe, Mod, Offs, ArgV}, is not made here: INFERENCE,
        accepted by the owner 2026-11-30 ("Do recommended"; the
        manual's out_of_bounds names "the structure index (ArgPos'th
        argument)", e-shoen.tex 512-521, and VPIM passes a position,
        klb_body_blt_struct.psl.c 487-640).  Kept after the comparison
        of 2026-11-30 (owner's decision, "Yes to all";
        docs/ifs_apps.md 8): the IPL image's exception_table:
        translate1/4 reads out_of_bounds only as four slots, but it
        serves the IPL's own shoens; the translator user programs
        reach is the kernel's (pimm_kernel360E.sav, the source's 16
        predicates, both out_of_bounds forms).  Mod and Offs: the module
        holding the built-in's instruction and its offset, read back as
        module_element(Mod, Offs - 1) (excpt_tbl.kl1 get_builtin_name/5,
        495-512, the opcode's top byte then the name from
        builtin_table/6: a module address is negative there, as here,
        0xE0000000 up).  ArgV: the operands in the instruction's
        register order (excpt_tbl.kl1 replace_argument/5 reorders them
        to the predicate's), each output a fresh variable that the
        output register gets too (VPIM f_MakeExcp5ArgVect_IIOIO_Sub,
        f_reduce_exception_handler.psl.c 1498-1506): the handler's
        goal stands for the built-in and binds them.  Returns the
        output variables.  A built-in resumed from its stub (VPIM's
        D-code; excpt_tbl.kl1 names it `unknown`) is refused, not
        modelled.  The Bluespec core reports the same exception since
        174ff86d (bsv/PimmStages.bsv svScan..svOut2; lockstep part
        ref/pimm/lockstep_svex.py); processor_profile is still on this
        model alone (docs/ifs_apps.md 9)"""
        a, m = self.builtin_site(pc, num)
        outs = []
        words = []
        for w in argv:
            if w is None:
                w = self.new_var()
                outs.append(w)
            words.append(w)
        av = self.alloc(len(words))
        for k, w in enumerate(words):
            self.mem[av + k] = w
        slots = [] if pos is None else [(INT, pos)]
        self.exception(num, 1 << 16 + num, *slots, (MOD, m), (INT, a - m),
                       (VECT0 + 2 * len(words), av))
        return outs

    def builtin_raise(self, e, operands, dirs, vals):
        """Machine.builtin's exception e (BuiltinException) reported:
        ArgV the operands in register order, the inputs as dereferenced,
        each output a fresh variable (builtin_exception).  The position
        of an illegal_input is e.pos, or that of the first input that is
        e.word.  Returns the output words.  OURS, the order: every input
        is waited for before any is checked (VPIM's
        i_BodyBltArith3Arg_Sub, klb_body_blt_arith.psl.c 1062-1108,
        raises on a bad first input without waiting for the second)"""
        argv, pos, it = [], e.pos, iter(vals)
        for k, d in enumerate(dirs[:len(operands)]):
            if d == 'i':
                w = next(it)
                if pos is None and e.word is not None and w is e.word:
                    pos = k + 1
                argv.append(w)
            else:
                argv.append(None)
        if e.num == EXC_ILLEGAL_INPUT and pos is None:
            raise Unimplemented('%s (no position found)' % e)
        return self.builtin_exception(e.num, pos, self.pc, argv)

    def builtin_site(self, pc, num):
        """(a, m): the absolute address of the built-in's instruction at
        pc and its module (builtin_exception's walk back to the
        predicate head); refused for a built-in resumed from its stub,
        or with no module before it"""
        a = self.load + pc
        if len(self.im.cells) <= pc < len(self.cells):
            raise Unimplemented('built-in exception %d from a stub (D-code), not modelled' % num)
        h = a
        while self.mem.get(h, (0, 0))[0] != PREDH and h > a - 0x100000:
            h -= 1
        m = h - (self.mem.get(h, (0, 0))[1] & 0xffffff)
        if self.mem.get(h, (0, 0))[0] != PREDH or self.mem.get(m, (0, 0))[0] != CDESC:
            raise Unimplemented('built-in exception %d: no module before %x' % (num, a))
        return a, m

    def rsc_left(self, sh):
        """The resource left of shoen sh, a signed 64-bit integer from
        its two cells (asm/pimm_layout.py SH_RSC_HI, SH_RSC_LO)."""
        v = self.mem[sh + SH_RSC_HI][1] << 32 | self.mem[sh + SH_RSC_LO][1]
        return v - (1 << 64) if v >> 63 else v

    def set_rsc_left(self, sh, v):
        """Write the resource left of shoen sh, high cell first."""
        if not -(1 << 63) <= v < 1 << 63:
            raise Unimplemented('the resource left of a shoen past 64 bits: %d' % v)
        v &= (1 << 64) - 1
        self.mem[sh + SH_RSC_HI] = (INT, v >> 32)
        self.mem[sh + SH_RSC_LO] = (INT, v & M32)

    def taken_check(self, g):
        """A goal of a shoen taken from the ready queue (after its
        arguments are loaded): 'run', or 'aborted' if a shoen at or above
        its own is TERMINATED or REMOVED (only an abort leaves a goal
        there: a shoen that ends by itself has none), or 'park' if one is
        STOPPED or EXHAUSTED.  A parked goal is SUSPENDED and put on the
        parked list of the innermost such shoen; start_shoen releases a
        stopped one's, add_shoen_resource an exhausted one's.
        Carried over from PDSS (emulator/goal.c:302-335: at dequeue, a
        goal whose shoen is aborted is freed, one whose shoen is
        suspended is hooked on the shoen's queue); where the check is
        made and the list are OURS.

        Exhausted (R7L, 2026-11-25): no resource left, the shoen's
        consumption at or past its bound.  "When resource consumption
        actually exceeds the upper bound, execution is suspended.  ...
        If the upper bound value is increased when execution is
        suspended due to trespassing the upper bound, shoen execution
        resumes" (manual e-shoen.tex:31).  If the innermost shoen that
        stops the goal is an exhausted one (not a stopped one) and its
        reports are allowed, resource_low (6) is reported to it and its
        reports are disallowed (e-shoen.tex:179, 218-224; VPIM
        f_ReplicateSupplyResourceDestinations, f_shoen_with_fp.psl.c:
        560-590: _RESOURCE_LIMIT_OVER reports _RSC_LOW_REP when the
        disallowed flag is off and sets it).  "How close the resource
        consumption has come to the upper bound when this report is
        made depends on the processing system" (e-shoen.tex:224): here
        it is made when the goal is taken with under RSC_NEAR left
        (near_report, since 2026-12-30), or else when none is left and
        the goal parks.  A task
        that PIMOS starts with no resource parameter has a bound of 0
        (kernel/task/int_hdl.kl1:191 {0,0}, zero_check 560-566 sends
        `start` alone), so its first goal reports resource_low: the
        Listener's task monitor waits for exactly that
        (debugger/listener/task_mon.kl1:13)."""
        park = near = 0
        for sh in self.chain_of(self.shoen):
            st = self.mem[sh + SH_STATUS][1]
            if st in (TERMINATED, REMOVED):
                return 'aborted'
            if not park:
                left = self.rsc_left(sh)
                if st == STOPPED or left <= 0:
                    park = sh
                elif not near and left < RSC_NEAR:
                    near = sh
        if not park:
            if near:
                self.near_report(near)
            return 'run'
        if self.mem[park + SH_STATUS][1] != STOPPED \
                and not self.mem[park + SH_RSC_FLAGS][1] & RSC_REPORT_DISALLOWED:
            self.mem[park + SH_RSC_FLAGS] = (INT, self.mem[park + SH_RSC_FLAGS][1] | RSC_REPORT_DISALLOWED)
            self.report(park, REPORT_RESOURCE_LOW)
        st = self.mem[g + G_STATUS][1]
        self.mem[g + G_STATUS] = (INT, st & ~3 | SUSPENDED)
        self.mem[g + G_LINK] = self.mem[park + SH_GOAL]
        self.mem[park + SH_GOAL] = (INT, g)
        self.nsusp += 1
        return 'park'

    def near_report(self, sh):
        """Near the limit (deep sweep C11, the owner's decision 2026-12-30):
        a goal taken to run, no shoen at or above it stopped or exhausted,
        and the innermost of them with some resource left but less than
        RSC_NEAR is shoen sh; if its reports are allowed, the flag is set
        and resource_low (6) reported to it, and the goal runs.
        PRINTED: TR-556 PDF p4 (folio 3) §2.3, PIM's KL1 (1990): "when a
        shoen has consumed resource up to near its limit, a resource-low
        report is made on its report stream".  How near is not printed;
        RSC_NEAR = 10000h is the resource supply unit: Pseudo PIM/m PARAM
        rscsu 16'10000 (PRINTED, docs/multi_pe.md 5; pimm_pe.RSC_SUPPLY,
        which the project already prefers to VPIM's 2^24), the same as the
        held firmware's quota [c3] = 10000h seen in the F4 counted run
        (ref/pimf/shoen.py QUOTA_C, OBSERVED), where a shoen that cannot
        cover a quota from its limit reports resource_low instead of
        supplying it.  One supply unit as one PE's margin is INFERENCE
        (VPIM's 2^24 unit is the other reading).  Checked when
        a goal is taken, as exhaustion is, and only the innermost such
        shoen: OURS.  A shoen that runs out parks its goal as before; its
        report was made here if it passed through the margin with its
        reports allowed."""
        f = self.mem[sh + SH_RSC_FLAGS][1]
        if not f & RSC_REPORT_DISALLOWED:
            self.mem[sh + SH_RSC_FLAGS] = (INT, f | RSC_REPORT_DISALLOWED)
            self.report(sh, REPORT_RESOURCE_LOW)

    def hook(self, g, var):
        """Add goal record g to the goals waiting on the unbound cell.
        On a merger's input cell (IFS No.11 QUIXOTE, 2026-12-27) the
        merger moves to a new input cell and a unifier goal of the two
        waits first, so that both are served when it is bound.
        HELD-SOURCE: VPIM f_reduce_susp_resume.psl.c
        f_HookSingleSuspendGoal_Sub case StreamGrp, f_WaitMGHOK; PIM/m's
        firmware is not read here.  VPIM reports a perpetual suspension
        when the path is MRB off, which a cell's address does not tell
        here: left to the collector's detection (OURS)"""
        old = self.mem[var]
        if old[0] == MGHOK:
            c = self.alloc(1)
            self.mem[c] = old
            self.mem[var] = (UNDF, 0)
            self.merger_wait((REF | 1, var), (REF, c))
            old = self.mem[var]
        s = self.alloc(S_SIZE)
        self.mem[s + S_NEXT] = (INT, old[1] if old[0] & ~1 == HOOK else 0)
        self.mem[s + S_GOAL] = (INT, g)
        self.mem[var] = (HOOK, s)

    def spawn(self, pc, args):
        """Make a ready goal, as enqueue_goal does: arguments through the
        argument registers (from 1), then the record."""
        for i, a in enumerate(args):
            self.argv[i + 1] = a
        self.record(READY, pc, self.argv[1:len(args) + 1])

    call = spawn

    def run(self, pc=None, args=(), limit=10000000):
        """Run until the ready queue is empty.  Raises Suspend if goals
        are left suspended."""
        if pc is not None:
            self.spawn(pc, args)
        before = self.steps
        while self.goal_switch(before + limit):
            pass
        self.shoen = 0                # what a bench makes between runs is the root's
        self.event('Q')
        if self.nsusp:
            raise Suspend('%d goals still suspended' % self.nsusp)
        return self.steps - before

    def goal_switch(self, limit):
        """One goal switch of run(): the collection asked for, the alarm,
        then the next goal taken and reduced (limit: the step count at
        which the run stops).  False when there was no goal to take.
        Split out of run() on 2026-11-26 for the multi-PE reference
        (pimm_pe.py), which calls it once per goal; run() is unchanged."""
        if self.gc_request:
            # R7G: the collection collect_garbage asked for, at the
            # goal switch, before the alarm (pimm_gc.py: INFERENCE)
            self.gc_request = False
            import pimm_gc
            pimm_gc.collect(self)
        if self.heap_alert_var is not None and self.heap_alert_due():
            self.fire_heap_alert()  # set_heap_alert's, after the collection
        if self.alarm_var is not None and self.alarm_due():
            self.fire_alarm()       # R7L: before the next goal is taken
        g = self.pick()
        if not g:
            return False
        self.event('G %d' % (g - self.load))
        st = self.mem[g + G_STATUS][1]        # shoen << 2 | status
        self.shoen = self.load + (st >> 2) if st >> 2 else 0
        self.mem[g + G_STATUS] = (INT, st & ~3 | TAKEN)
        code = self.mem[g + G_CODE][1] - self.load
        for i in range(self.mem[g + G_ARGN][1]):
            self.reg[i] = self.mem[g + G_ARGS + i]
        if self.shoen:
            how = self.taken_check(g)
            if how != 'run':
                self.event('E ' + how)
                return True
        self.chain = 0
        self.reduce(code, limit)              # the limit is the run's
        self.end_reduction()
        return True

    def pick(self):
        """The next goal to run, taken off its list, or 0.  The goals
        made ready since the last pickup go to the front of the
        merger's list (in the order they were made ready), and that
        list is taken before the ready queue."""
        if self.mwh:
            self.mem[self.mwt + G_LINK] = (INT, self.mq)
            self.mq, self.mwh, self.mwt = self.mwh, 0, 0
        if self.mq:
            g = self.mq
            self.mq = self.mem[g + G_LINK][1]
        else:
            g = self.rq
            if g:
                self.rq = self.mem[g + G_LINK][1]
        return g

    def abandon(self):
        """Forget that goals are suspended (a test's way of ending a run).
        Their records and hooks stay in memory."""
        self.nsusp = 0

    def opname(self, pc):
        name = self.names.get(pc)
        if name is None:
            if pc < len(self.im.cells):
                name = self.im.dis(pc).split()[0]
            elif pc < len(self.cells):       # a built-in's stub
                t, v = self.cells[pc]
                name = self.optab[(t, v >> 24)][0]
                # an f_r_r / f_r_r_r stub (the float forms): numbered by x
                fn = kbndis.functions().get((t, v >> 24))
                if fn:
                    if (v >> 16) & 255 not in fn:
                        raise Unimplemented('%s function %d at %d' % (name, (v >> 16) & 255, pc))
                    name = fn[(v >> 16) & 255][0]
            else:
                # code in the heap, named as asm/kbndis.py names the
                # image's: the atom forms carry a register in the
                # opcode, two opcodes are numbered by their x field
                t, v = self.cells[pc]
                k = (t, v >> 24)
                if k not in self.im.key:
                    name = self.im.key[(0x23, atom_base(v >> 24))][0]
                else:
                    name = self.im.key[k][0]
                    fn = kbndis.functions().get(k)
                    if fn:
                        if (v >> 16) & 255 not in fn:
                            raise Unimplemented('%s function %d at %d' % (name, (v >> 16) & 255, pc))
                        name = fn[(v >> 16) & 255][0]
            self.names[pc] = name
        return name

    def reduce(self, pc, limit):
        self.reductions += 1
        self.alt = None                       # next clause on guard failure
        self.waiting = []                     # variables guards wanted bound, in order
        cells = self.cells
        # E1: the I event written here, as event() would, unless event
        # is replaced on this machine (u2_append, u3_goals, r8_entry_trace)
        own_event = 'event' not in self.__dict__ and type(self).event is Machine.event
        # and opname's cache read here first (opname fills it)
        names = self.names if type(self).opname is Machine.opname else {}
        # and cells[pc] as _Code.__getitem__ reads it (the loaded code,
        # then the heap)
        code = type(cells) is _Code
        if code:
            ncode, cmem, cload = len(cells), cells.machine.mem, cells.machine.load
        try:
            while True:
                self.steps += 1
                if self.steps > limit:
                    raise RuntimeError('step limit')
                self.pc = pc                  # for a message; not machine state
                if code and 0 <= pc:
                    t, v = _list_get(cells, pc) if pc < ncode else cmem[cload + pc]
                else:
                    t, v = cells[pc]
                if t not in (0x22, 0x23):
                    raise RuntimeError('pc %d is not an instruction: %02x:%08x' % (pc, t, v))
                name = names.get(pc)
                if name is None:
                    name = self.opname(pc)
                if own_event:
                    tr = self.tr
                    if tr is not None:
                        if tr.__class__ in TERSE:
                            tr.append('I')
                        else:
                            tr.append('I %d %02x%08x' % (pc, t, v))
                else:
                    self.event('I %d %02x%08x' % (pc, t, v))
                attr = _INAME.get(name)
                if attr is None:
                    attr = _INAME[name] = 'i_' + name
                fn = getattr(self, attr, None)
                if fn is None:
                    raise Unimplemented('%s at %d' % (name, pc))
                try:
                    nxt = fn(pc, (v >> 16) & 255, (v >> 8) & 255, v & 255, v & 0xffff)
                except Fail as e:
                    # A failed body unification inside a shoen (2026-11-27):
                    # the exception unification_failure, Info {Pe, DataX,
                    # DataY}, the pair that would not unify, by the path a
                    # reduction failure takes (Machine.exception, VPIM's
                    # order), and the body GOES ON at the next instruction:
                    # VPIM's active unification calls f_FailActiveUnify_Sub
                    # and returns to the instruction stream (interpreter/
                    # klb_unify_bound.psl.c 263-269, 371-374; functions/
                    # f_reduce_active_unify.psl.c 469; the handler's
                    # apply(NewCode, NewArgv) stands for the failed
                    # unification, f_reduce_exception_handler.psl.c 67-96).
                    # Only the one-cell get_* instructions are taken so;
                    # a failure elsewhere (a structure's unify_step, a
                    # built-in's output) is still refused below.  Met by
                    # the IFS sweep's cohlex and dulcinea before the runner
                    # served the root directory (docs/ifs_apps.md 4)
                    if not (self.shoen and e.terms is not None and name in UNIFY_GOES_ON):
                        raise
                    self.exception(EXC_UNIFICATION_FAILURE, 1 << 16 + EXC_UNIFICATION_FAILURE,
                                   e.terms[0], e.terms[1])
                    self.event('E unify fail')
                    nxt = pc + 2 if name == 'get_constant' else None
                if nxt == 'done':
                    return
                pc = pc + 1 if nxt is None else nxt
        except Fail:
            if self.shoen:
                # inside a shoen a failure is reported to the shoen (the
                # exception path).  A reduction failure is (i_suspend);
                # a failed body unification is above; any other is
                # refused
                raise Unimplemented('a goal failed inside a shoen')
            self.event('E fail')
            raise

    def guard_fail(self):
        if self.alt is None:
            raise RuntimeError('guard failed with no alternative')
        return self.alt

    def suspend_goal(self, pc, arity, c16):
        """Write the goal back as a suspended record, entry = the label,
        arguments = r[0..arity), and hook it on every variable a guard
        noted, in the order noted (a variable noted twice is hooked
        twice; the status cell makes the goal wake once).  First the
        deadlock check (dl_goal_suspend): a deadlock reported, the goal
        is not suspended."""
        if self.deadlocks and self.dl_goal_suspend(pc, arity, c16):
            return 'done'
        self.goal_waits += 1
        self.nsusp += 1
        g = self.record(SUSPENDED, pc + 2 + sx16(c16), self.reg[:arity])
        for var in self.waiting:
            self.hook(g, var)
        if self.deadlocks and len(set(self.waiting)) == 1:
            self.dl_tables()[1][g] = self.waiting[0]
        self.event('E susp')
        return 'done'

    # guard helpers: a value, or None after noting the variable / failing
    def g_word(self, r):
        w = self.deref(self.reg[r])
        if self.unbound(w):
            self.waiting.append(w[1])
            return None
        return w

    def g_int(self, r):
        w = self.g_word(r)
        if w is None or w[0] & ~1 != INT:
            return None
        return signed(w[1])

    # ---- body built-ins ----------------------------------------------
    def builtin(self, name, operands, f, nowait=(), elements=None):
        """A body built-in with register operands, directions from the
        stub table.  f takes the dereferenced inputs and returns the
        output words.  If an input is unbound the built-in becomes a
        suspended goal of its stub (asm/pimm_stubs.py), waiting on the
        first such input; each output operand's argument is a fresh
        variable, which the register also gets.  `elements`, for a
        built-in whose input is a vector of arguments: called with the
        inputs once they are all bound, it returns the addresses of
        the unbound cells among the elements it needs, and the
        built-in waits on the first of those the same way."""
        stub = self.stubs.get(name)
        if stub is None:
            raise Unimplemented('%s: no stub in asm/pimm_stubs.py' % name)
        dirs = stub['dirs']
        ins = [r for r, d in zip(operands, dirs) if d == 'i']
        outs = [r for r, d in zip(operands, dirs) if d == 'o']
        vals = [self.deref(self.reg[r]) for r in ins]
        wait = [w[1] for k, w in enumerate(vals) if self.unbound(w) and k not in nowait]
        if not wait and elements is not None:
            wait = elements(*vals)
            if wait and name not in ('string_operation', 'scsi_command', 'processor_profile'):
                self.alone(name + ' waiting on a vector element')
        if not wait:
            try:
                res = f(*vals)
            except BuiltinException as e:
                res = self.builtin_raise(e, operands, dirs, vals)
            for r, w in zip(outs, res):
                self.reg[r] = w
            return
        if self.deadlocks and elements is None and self.dl_builtin(operands, dirs, vals, wait[0]):
            return
        self.builtin_waits += 1
        self.nsusp += 1
        if self.prio is not None:
            # a PE's (pimm_pe.py "The scheduler"): the priority cell after
            # the arguments, as ref/native's machine.rs builtin writes it
            g = self.alloc(G_ARGS + len(operands) + 1)
            self.mem[g + G_ARGS + len(operands)] = (self.PRIO_CELL, self.new_prio())
        else:
            g = self.alloc(G_ARGS + len(operands))
        self.mem[g + G_LINK] = (INT, 0)
        self.mem[g + G_STATUS] = self.gstatus(SUSPENDED)
        self.mem[g + G_CODE] = (INT, self.load + stub['addr'])
        self.mem[g + G_ARGN] = (INT, len(operands))
        for k, (r, d) in enumerate(zip(operands, dirs)):
            if d == 'i':
                self.mem[g + G_ARGS + k] = self.reg[r]
            else:
                var = self.new_var()
                self.mem[g + G_ARGS + k] = var
                self.reg[r] = var
        self.counted()
        if self.deadlocks:
            self.dl_known('susp_known', g)
            pc = self.__dict__.get('pc')
            if pc is not None and not len(self.im.cells) <= pc < len(self.cells):
                self.dl_known('blt_known', g, self.load + pc)
        self.hook(g, wait[0])

    # ---- deadlock detection (2026-12-04, owner-approved) ---------------
    # PRINTED, the PIMOS manual: exception `deadlock`, "A deadlock
    # (perpetual suspension) occurred", Info {Node, Predicate, ArgV,
    # Type[, Collector]}, and `merger_deadlock`, Info {Node, Builtin,
    # Inputs, Type[, Collector]} (Eman/e-shoen.tex 636-676); the types
    # detected at an instruction (e-shoen.tex 649-659):
    #   10  "An attempt was made to reclaim a HOOKo (MGHOKo) variable.
    #       (collect_value instruction)"
    #   11  "An attempt was made to suspend on a HOOKo (MGHOKo) variable.
    #       (suspend instruction)"
    #   12  "An attempt was made to unify a pair of HOOKo (MGHOKo)
    #       variables. (unify instruction)"
    #   13  "An attempt was made to suspend on a VOID variable."
    #   14  "An attempt was made to unify a a VOID variable and a HOOKo
    #       variable."
    #   (15, "For a HOOKO variable", %release: not met, not made here.)
    # The Listener's examples of each, with which goal is reported and
    # what it is reported "With" (the Collector), and that a suspend or
    # unify deadlock is "reported separately to the Shoen to which each
    # goal causing the deadlock belongs.  (Two deadlocks are always
    # reported.)": Eman/e-listener.tex 1576-1813.  The firmware's Info:
    # HELD-SOURCE, PIMOS kernel/builtin/excpt_tbl.kl1 "FIRMWARE FORMAT"
    # 58-66 and translate/6 225-311: deadlock {Pe,Type,Code,ArgV[,
    # Collector]} for a goal, {Pe,Type,Mod,Offs,ArgV[,Collector]} for a
    # built-in; merger_deadlock {Pe,Type,Mod,Offs,Inputs[,Collector]};
    # Collector {Code} | {Mod,Offs} | {}.  The Listener's words for each
    # type: debugger/listener/exception.kl1 523-575.
    #
    # INFERENCE (the firmware's detector is not read; these rules are
    # this model's reading of the manual's words with the MRB, docs/
    # pimm_semantics.md "Deadlock detection"):
    # - "o" is a reference whose MRB is off: the variable has at most
    #   two references, and the one being used is one of them.
    # - HOOKo: a variable one goal G alone waits on (it waits on nothing
    #   else, so nothing but this variable wakes it), G's record holding
    #   it by one argument, MRB off, and G not a built-in's stub goal.
    #   Then G holds the variable's other reference.
    # - VOID: a variable with one reference left: made by put_variable,
    #   set_variable or write_variable with the other reference to
    #   R_VOID (the compiler's register for a reference nothing uses),
    #   or a variable whose other reference collect_value reclaimed.
    #   This is not machine state of the firmware's that we know: kept
    #   here in a table beside the memory (OURS), as is which goal waits
    #   on one variable alone; both are dropped at a collection
    #   (pimm_gc.collect), which moves cells: a deadlock met after it
    #   is not detected at the instruction (the next collection finds it,
    #   type 0: report_lost, 2026-12-27).
    # - MGHOKo: a merger's input cell reached MRB off: i_merge gives out
    #   one reference to it.
    # - Only a goal that suspends on one variable alone, held by one of
    #   its arguments, is a suspend deadlock.  A deadlock is reported
    #   only if every shoen it is reported to has one above it whose
    #   mask takes the exception (Machine.exception); otherwise nothing
    #   is detected and the goal suspends as before.  A reported goal
    #   ends (it is not suspended): the exception's handler goal,
    #   apply(NewCode, NewArgv), stands for it (Machine.exception).
    # - The merger's report goes to the shoen that made it (its foster
    #   parent, R + 2); an abandoned input is given back as a new input
    #   cell of the same merger in Inputs ("It is possible to connect
    #   an arbitrary stream to these variables, or to close them with
    #   []", e-shoen.tex 675); a merger input waited on (type 11) is not
    #   abandoned: Inputs {} (e-listener.tex 1700).  The merger's report
    #   comes first where both are made (e-listener.tex 1696-1708,
    #   1774-1785).
    # Not on the Bluespec core.
    deadlocks = True        # off: no detection (a bench, an injection)
    dl_off = ()             # detection types turned off (injections)

    def dl_tables(self):
        """(void, alone): the variables with one reference left, and
        goal record -> the one variable it waits on (OURS, see above)"""
        d = self.__dict__
        if '_dl_void' not in d:
            d['_dl_void'] = set()
            d['_dl_alone'] = {}
        return d['_dl_void'], d['_dl_alone']

    def dl_known(self, name, *addresses):
        """The batch collector's candidates for a goal nobody can wake
        (pimm_gc.py lost_goals; row 15 of docs/native_full_support.md):
        susp_known, every goal suspended since the last collection and
        those it kept; merger_known, the mergers; blt_known, a suspended
        built-in's goal and its instruction, by twos.  Beside the memory,
        not machine state (OURS)"""
        d = self.__dict__
        if name not in d:
            d[name] = array.array('I')
        d[name].extend(addresses)

    def report_lost(self):
        """Row 15: the maximal goals and the mergers the batch collector
        found nobody can wake (pimm_gc.py), reported as VPIM's
        f_ReportMaximalGoals_Sub does (HELD-SOURCE, functions/
        f_gc_in_cluster.psl.c 765-816, 237-336, 387-470): exception 11
        type 0, no collector, and the goal ends; for a merger exception
        12 type 0 with as many new inputs as it had, and it stays.  Only
        where a shoen above takes it (OURS, as dl_suspend); the same
        writes in the same order as ref/native's machine.rs report_lost"""
        d = self.__dict__
        lost, d['gc_lost'] = d.get('gc_lost', []), []
        mergers, d['gc_lost_mergers'] = d.get('gc_lost_mergers', []), []
        for g in lost:
            sh = self.dl_shoen(g)
            if self.mem[g + G_STATUS][1] & 3 != SUSPENDED or not sh or not self.dl_accepts(sh, EXC_DEADLOCK):
                continue
            site = d['blt_sites'].pop(g, None)
            if site is None and len(self.im.cells) <= self.mem[g + G_CODE][1] - self.load < len(self.cells):
                # a stub's goal with no built-in's site (a merger input's
                # unifier, merger_wait): no predicate PIMOS could name, so
                # it stays suspended, not reported (OURS)
                continue
            av = self.dl_vector(self.dl_args(g))
            self.dl_raise(sh, EXC_DEADLOCK, 0,
                          *([self.dl_code(g)] if site is None else [(MOD, site[0]), (INT, site[1])]), av)
            self.dl_end(g)
        for rec in mergers:
            msh, n = self.mem[rec + 2][1], self.mem[rec + 1][1]
            if not msh or not n or not self.dl_accepts(msh, EXC_MERGER_DEADLOCK):
                continue
            ins = []
            for _ in range(min(n, 4096)):
                c = self.alloc(1)
                self.mem[c] = (MGHOK, rec)
                ins.append((REF, c))
            iv = self.dl_vector(ins)
            self.dl_raise(msh, EXC_MERGER_DEADLOCK, 0, *self.dl_merger_site(rec), iv)

    def dl_void(self, w):
        """w, a new variable's reference, is its only one"""
        if self.deadlocks:
            self.dl_tables()[0].add(w[1])

    def dl_shoen(self, g):
        st = self.mem[g + G_STATUS][1]
        return self.load + (st >> 2) if st >> 2 else 0

    def dl_accepts(self, sh, num):
        tag = 1 << 16 + num
        return any(self.mem[s + SH_MASK][1] & tag for s in self.chain_of(sh))

    def dl_vector(self, words):
        if not words:
            return (VECT0, 0)
        # more than six: a long vector (vnew; examds's check_uni2/8, whose
        # report had the tag 0x20, 2026-12-27)
        (t, v), a = self.vnew(len(words))
        for k, w in enumerate(words):
            self.mem[a + k] = w
        return t & ~1, v

    def dl_held_once(self, args, var):
        """Exactly one of args reaches var, by a path with every MRB off"""
        n, off = 0, False
        for a in args:
            if a[0] & ~1 == REF:
                d = self.deref(a)
                if self.unbound(d) and d[1] == var:
                    n += 1
                    off = not d[0] & 1
        return n == 1 and off

    def dl_args(self, g):
        n = self.mem[g + G_ARGN][1]
        return [self.mem[g + G_ARGS + i] for i in range(n)]

    def dl_waiter(self, var):
        """The goal that waits on the HOOK cell var alone and holds its
        other reference (HOOKo), or 0"""
        live = set()
        s = self.mem[var][1]
        while s:
            g = self.mem[s + S_GOAL][1]
            if self.mem[g + G_STATUS][1] & 3 == SUSPENDED:
                live.add(g)
            s = self.mem[s + S_NEXT][1]
        if len(live) != 1:
            return 0
        g = live.pop()
        code = self.mem[g + G_CODE][1] - self.load
        if self.dl_tables()[1].get(g) != var or len(self.im.cells) <= code < len(self.cells) \
                or not 0 <= self.mem[g + G_ARGN][1] <= 6 or not self.dl_held_once(self.dl_args(g), var):
            return 0
        return g

    def dl_kind(self, w):
        """What the dereferenced reference w reaches, for detection:
        ('void', cell), ('hook', cell, G), ('merger', cell, R) or None"""
        if not self.unbound(w) or w[0] & 1:
            return None
        c = self.mem[w[1]]
        if c[0] == UNDF:
            return ('void', w[1]) if w[1] in self.dl_tables()[0] else None
        if c[0] & ~1 == HOOK:
            g = self.dl_waiter(w[1])
            return ('hook', w[1], g) if g else None
        if c[0] == MGHOK:
            return ('merger', w[1], c[1])
        return None

    def dl_code(self, g):
        return (COD, self.mem[g + G_CODE][1])

    def dl_here(self):
        """{Code} of the predicate the current goal is running: the
        instruction's predicate head, PREDH, found as builtin_site finds
        it, and the code two cells after it (i_code reads the head two
        cells before a code), or {} if none is found"""
        if self.__dict__.get('pc') is None:
            return (VECT0, 0)
        a = self.load + self.pc
        h = a
        while self.mem.get(h, (0, 0))[0] != PREDH and h > a - 0x100000:
            h -= 1
        if self.mem.get(h, (0, 0))[0] != PREDH:
            return (VECT0, 0)
        return self.dl_vector([(COD, h + 2)])

    def dl_merger_site(self, rec):
        return [self.mem[rec + 3], self.mem[rec + 4]]

    def dl_new_input(self, rec):
        c = self.alloc(1)
        self.mem[c] = (MGHOK, rec)
        return self.dl_vector([(REF, c)])

    def dl_raise(self, sh, num, typ, *slots):
        """Report one deadlock (num 11) or merger deadlock (12) of type
        typ to shoen sh, by Machine.exception's path as from a goal of
        sh"""
        saved = self.shoen
        self.shoen = sh
        try:
            self.exception(num, 1 << 16 + num, (INT, typ), *slots)
        finally:
            self.shoen = saved
        self.event('E deadlock %d %d' % (num, typ))

    def dl_end(self, g):
        """The suspended goal g, reported, ends: its handler goal (made
        in its shoen first) stands for it"""
        st = self.mem[g + G_STATUS][1]
        self.mem[g + G_STATUS] = (INT, st & ~3 | TAKEN)
        self.nsusp -= 1
        self.dl_tables()[1].pop(g, None)
        self.ended(self.dl_shoen(g), 0)

    def dl_suspend(self, me, var, mine):
        """The current goal is about to suspend on var alone, held by
        one of its arguments MRB off.  me(collector) gives the slots it
        is reported with, mine() its {Code} or {Mod,Offs} as another's
        collector; both allocate, so they are called only when a
        deadlock is reported (nothing on the heap otherwise).  True if a
        deadlock was reported (the goal is not suspended)"""
        k = self.dl_kind((REF, var))
        if k is None:
            return False
        sh = self.shoen
        if k[0] == 'void':
            if 13 in self.dl_off or not self.dl_accepts(sh, EXC_DEADLOCK):
                return False
            self.dl_raise(sh, EXC_DEADLOCK, 13, *me(None))
            return True
        if k[0] == 'hook':
            g = k[2]
            gsh = self.dl_shoen(g)
            if 11 in self.dl_off or not (self.dl_accepts(sh, EXC_DEADLOCK)
                                         and self.dl_accepts(gsh, EXC_DEADLOCK)):
                return False
            self.dl_raise(sh, EXC_DEADLOCK, 11, *me(self.dl_vector([self.dl_code(g)])))
            self.dl_raise(gsh, EXC_DEADLOCK, 11, self.dl_code(g), self.dl_vector(self.dl_args(g)), mine())
            self.dl_end(g)
            return True
        rec = k[2]
        msh = self.mem[rec + 2][1]
        if 11 in self.dl_off or not (self.dl_accepts(msh, EXC_MERGER_DEADLOCK)
                                     and self.dl_accepts(sh, EXC_DEADLOCK)):
            return False
        self.dl_raise(msh, EXC_MERGER_DEADLOCK, 11, *self.dl_merger_site(rec), (VECT0, 0), mine())
        self.dl_raise(sh, EXC_DEADLOCK, 11, *me(self.dl_vector(self.dl_merger_site(rec))))
        return True

    def dl_goal_suspend(self, pc, arity, c16):
        """suspend_goal's check: the goal waits on one variable alone,
        held by one argument MRB off; reported as {Code, ArgV}, Code the
        label the suspension would resume at (i_suspend's reduction
        failure takes the same)"""
        vs = set(self.waiting)
        if len(vs) != 1 or not 0 <= arity <= 6:
            return False
        var = vs.pop()
        args = list(self.reg[:arity])
        if not self.dl_held_once(args, var):
            return False
        code = (COD, self.load + pc + 2 + sx16(c16))

        def me(collector):
            words = [code, self.dl_vector(args)]
            return words if collector is None else words + [collector]
        return self.dl_suspend(me, var, lambda: self.dl_vector([code]))

    def dl_builtin(self, operands, dirs, vals, var):
        """builtin()'s check before it suspends on var: its inputs reach
        var once, MRB off.  Reported as builtin_exception reports a
        built-in: Mod, Offs, ArgV in register order, an output a fresh
        variable the register gets too"""
        pc = self.__dict__.get('pc')     # None: called outside reduce (a bench)
        if pc is None or len(self.im.cells) <= pc < len(self.cells) or len(operands) > 6:
            return False
        hits = [w for w in vals if self.unbound(w) and w[1] == var]
        if len(hits) != 1 or hits[0][0] & 1:
            return False
        a, m = self.builtin_site(pc, EXC_DEADLOCK)
        site = [(MOD, m), (INT, a - m)]

        def me(collector):
            words = []
            for r, d in zip(operands, dirs):
                if d == 'i':
                    words.append(self.reg[r])
                else:
                    v = self.new_var()
                    self.reg[r] = v
                    words.append(v)
            out = site + [self.dl_vector(words)]
            return out if collector is None else out + [collector]
        return self.dl_suspend(me, var, lambda: self.dl_vector(site))

    def dl_unify(self, a, b):
        """unify()'s check of two unbound cells (dereferenced), before
        one is bound to the other.  True if a deadlock was reported
        (nothing is bound)"""
        ka, kb = self.dl_kind(a), self.dl_kind(b)
        if ka is None or kb is None:
            return False
        kinds = sorted([ka[0], kb[0]])
        if kinds == ['hook', 'void']:
            g = (ka if ka[0] == 'hook' else kb)[2]
            gsh = self.dl_shoen(g)
            if 14 in self.dl_off or not self.dl_accepts(gsh, EXC_DEADLOCK):
                return False
            self.dl_raise(gsh, EXC_DEADLOCK, 14, self.dl_code(g), self.dl_vector(self.dl_args(g)),
                          self.dl_here())
            self.dl_end(g)
            return True
        if kinds == ['hook', 'hook']:
            g1, g2 = ka[2], kb[2]
            s1, s2 = self.dl_shoen(g1), self.dl_shoen(g2)
            if g1 == g2 or 12 in self.dl_off or not (self.dl_accepts(s1, EXC_DEADLOCK)
                                                     and self.dl_accepts(s2, EXC_DEADLOCK)):
                return False
            self.dl_raise(s1, EXC_DEADLOCK, 12, self.dl_code(g1), self.dl_vector(self.dl_args(g1)),
                          self.dl_vector([self.dl_code(g2)]))
            self.dl_raise(s2, EXC_DEADLOCK, 12, self.dl_code(g2), self.dl_vector(self.dl_args(g2)),
                          self.dl_vector([self.dl_code(g1)]))
            self.dl_end(g1)
            self.dl_end(g2)
            return True
        if kinds == ['hook', 'merger']:
            g = (ka if ka[0] == 'hook' else kb)[2]
            rec = (ka if ka[0] == 'merger' else kb)[2]
            gsh, msh = self.dl_shoen(g), self.mem[rec + 2][1]
            if 12 in self.dl_off or not (self.dl_accepts(gsh, EXC_DEADLOCK)
                                         and self.dl_accepts(msh, EXC_MERGER_DEADLOCK)):
                return False
            self.dl_raise(msh, EXC_MERGER_DEADLOCK, 12, *self.dl_merger_site(rec), (VECT0, 0),
                          self.dl_vector([self.dl_code(g)]))
            self.dl_raise(gsh, EXC_DEADLOCK, 12, self.dl_code(g), self.dl_vector(self.dl_args(g)),
                          self.dl_vector(self.dl_merger_site(rec)))
            self.dl_end(g)
            return True
        if kinds == ['merger', 'void']:
            rec = (ka if ka[0] == 'merger' else kb)[2]
            msh = self.mem[rec + 2][1]
            if 14 in self.dl_off or not self.dl_accepts(msh, EXC_MERGER_DEADLOCK):
                return False
            self.dl_raise(msh, EXC_MERGER_DEADLOCK, 14, *self.dl_merger_site(rec),
                          self.dl_new_input(rec), self.dl_here())
            return True
        if kinds == ['merger', 'merger']:
            r1, r2 = ka[2], kb[2]
            s1, s2 = self.mem[r1 + 2][1], self.mem[r2 + 2][1]
            if r1 == r2 or 12 in self.dl_off or not (self.dl_accepts(s1, EXC_MERGER_DEADLOCK)
                                                     and self.dl_accepts(s2, EXC_MERGER_DEADLOCK)):
                return False
            self.dl_raise(s1, EXC_MERGER_DEADLOCK, 12, *self.dl_merger_site(r1), self.dl_new_input(r1),
                          self.dl_vector(self.dl_merger_site(r2)))
            self.dl_raise(s2, EXC_MERGER_DEADLOCK, 12, *self.dl_merger_site(r2), self.dl_new_input(r2),
                          self.dl_vector(self.dl_merger_site(r1)))
            return True
        return False

    def dl_collect(self, w):
        """collect_value's check of the reference w (dereferenced) it
        reclaims: a variable left with one reference becomes VOID; a
        HOOKo or MGHOKo one is a deadlock of type 10"""
        if not self.unbound(w) or w[0] & 1:
            return
        c = self.mem[w[1]]
        if c[0] == UNDF:
            void = self.dl_tables()[0]
            if w[1] in void:
                void.discard(w[1])          # its last reference: garbage
            else:
                void.add(w[1])
            return
        k = self.dl_kind(w)
        if k is None or 10 in self.dl_off:
            return
        if k[0] == 'hook':
            g = k[2]
            gsh = self.dl_shoen(g)
            if self.dl_accepts(gsh, EXC_DEADLOCK):
                self.dl_raise(gsh, EXC_DEADLOCK, 10, self.dl_code(g), self.dl_vector(self.dl_args(g)),
                              self.dl_here())
                self.dl_end(g)
        elif k[0] == 'merger':
            rec = k[2]
            msh = self.mem[rec + 2][1]
            if self.dl_accepts(msh, EXC_MERGER_DEADLOCK):
                self.dl_raise(msh, EXC_MERGER_DEADLOCK, 10, *self.dl_merger_site(rec),
                              self.dl_new_input(rec), self.dl_here())

    # What only this model has (see the module's header) is refused
    # unless a bench asks for it, so that the lockstep tests, which
    # enter whatever this model can run, stay within what the Bluespec
    # core has too.  ref/pimm/ref_scsi.py sets it.  The list shrinks
    # as each piece is given to the core with a lockstep test.
    ahead = False

    def alone(self, what):
        if not self.ahead:
            raise Unimplemented(what + ': on the reference model alone (Machine.ahead)')

    def unbound_elements(self, v):
        """The addresses of the unbound cells among a vector's elements,
        in order."""
        out = []
        for i in range(self.vsize(v)):
            c = self.deref(self.taken(self.vbase(v) + i))
            if self.unbound(c):
                out.append(c[1])
        return out

    # An input of the wrong type: illegal_input at its position (PIMOS
    # manual e-builtin.tex, each body built-in's "Exception: if ... is
    # not an integer"; VPIM klb_body_blt_arith.psl.c 1062-1108), reported
    # when the built-in runs through Machine.builtin (builtin_raise)
    def need_int(self, w):
        if w[0] & ~1 != INT:
            raise BuiltinException('built-in exception: not an integer: %r' % (w,),
                                   EXC_ILLEGAL_INPUT, word=w)
        return signed(w[1])

    def need_string(self, w):
        if w[0] & ~1 != STRG:
            raise BuiltinException('built-in exception: not a string: %r' % (w,),
                                   EXC_ILLEGAL_INPUT, word=w)
        return self.string(w)

    # ---- instructions ------------------------------------------------
    # clause selection
    def i_try_me_else(self, pc, x, y, z, c16):
        self.alt = pc + 2 + sx16(c16)

    def i_jump(self, pc, x, y, z, c16):
        # 23:67 c16_exe: an unconditional branch to the label, the
        # label as try_me_else's (assembler/klb_opr.kl1 p(c16_exe),
        # cal_location_address: Label - (pc + 2)).  The compiler puts
        # it after a branch of register shortage (compiler/regass.kl1
        # insertBranch); VPIM klb_control.psl.c klb_jump and PDSS
        # emulate.c KL1B_JUMP branch with nothing else
        return pc + 2 + sx16(c16)

    def i_otherwise(self, pc, x, y, z, c16):
        # Clauses after `otherwise` apply only when none before can:
        # if an earlier guard was waiting on a variable, suspend instead.
        if self.waiting:
            return self.suspend_goal(pc, x, c16)
        self.alt = None

    def i_suspend(self, pc, x, y, z, c16):
        if self.waiting:
            return self.suspend_goal(pc, x, c16)
        if self.shoen:
            # No clause applies inside a shoen: reduction_failure (number
            # 9, tag 1 << 25: pimos.vmac, the manual's tag table), Info
            # {Pe, Code, ArgV} (PIMOS kernel/builtin/excpt_tbl.kl1
            # "FIRMWARE FORMAT" 9; VPIM f_Failure_Sub).  Code: the code
            # of the predicate, {COD, the label}, which is the entry a
            # suspension would resume at; ArgV: a vector of r[0..x) as
            # they stand (OURS: VPIM takes the goal record's).  The goal
            # ends; that counts as one reduction (OURS, as a proceed:
            # the manual's profile counts reductions as dequeues and
            # executes less suspensions).  An arity of 0 or above 6 (a
            # long vector) is refused.
            if not 1 <= x <= 6:
                raise Unimplemented('reduction failure of arity %d inside a shoen' % x)
            def argv():
                v = self.alloc(x)
                for i in range(x):
                    self.mem[v + i] = self.reg[i]
                return (VECT0 + 2 * x, v)
            self.exception(EXC_REDUCTION_FAILURE, 1 << 16 + EXC_REDUCTION_FAILURE,
                           (COD, self.load + pc + 2 + sx16(c16)), argv)
            self.chain += 1
            self.event('E fail')
            return 'done'
        raise Fail('no clause of the predicate at %d applies' % (pc + 2 + sx16(c16)))

    def i_switch_on_non_integer(self, pc, x, y, z, c16):
        w = self.g_word(x)
        if w is None or w[0] & ~1 != INT:
            return pc + 2 + sx16(c16)

    def i_tag_and_value(self, pc, x, y, z, c16):
        # guard tag_and_value(X, ^Tag, ^Value): the cell's tag and its
        # value, as integers (PDSS emulator/blt_system.c; the unloader
        # writes instruction cells with it, encoder.kl1 encode_code,
        # and the .sav files hold their tags as the image has them).
        # Function 4 of opcode 76; two cells, the third register in
        # the next cell's top byte.  For a tag that has an MRB bit,
        # whether that bit is returned is not established: the tag is
        # returned as it stands.
        if x != 4:
            raise Unimplemented('opcode 76 function %d' % x)
        w = self.g_word(y)
        if w is None:
            return self.guard_fail()
        self.reg[z] = (INT, w[0])
        self.reg[self.cells[pc + 1][1] >> 24] = (INT, w[1])
        return pc + 2

    def i_switch_on_non_atom(self, pc, x, y, z, c16):
        w = self.g_word(x)
        if w is None or w[0] & ~1 != ATOM:
            return pc + 2 + sx16(c16)

    def i_wait_nil(self, pc, x, y, z, c16):
        w = self.g_word(x)
        if w is None or (w[0] & ~1, w[1]) != NIL:
            return self.guard_fail()

    def i_wait_list(self, pc, x, y, z, c16):
        # a list: the structure pointer is set to its car, for read_*
        w = self.g_word(x)
        if w is None or w[0] & ~1 != LIST:
            return self.guard_fail()
        self.sp = w[1]

    def i_read_atom(self, pc, x, y, z, c16):
        # the element at the structure pointer must be the atom in the
        # low 24 bits; an unbound one is noted and the guard fails
        w = self.deref(self.taken(self.sp))
        if self.unbound(w):
            self.waiting.append(w[1])
            return self.guard_fail()
        if (w[0] & ~1, w[1]) != (ATOM, self.cells[pc][1] & 0xffffff):
            return self.guard_fail()
        self._sp += 1

    def i_add(self, pc, x, y, z, c16):           # guard arithmetic
        # an overflow fails the guard (PIMOS manual, add)
        a, b = self.g_int(x), self.g_int(y)
        if a is None or b is None or not -(1 << 31) <= a + b < 1 << 31:
            return self.guard_fail()
        self.reg[z] = (INT, (a + b) & 0xffffffff)

    def i_multiply(self, pc, x, y, z, c16):      # guard arithmetic
        # multiply(Integer1, Integer2, ^NewInteger), 23:F6 r_r_r
        # (inst_tab.kl1:209; directions iio, blt.kl1:29-30): "Fail,
        # Exception: if either ... is not an integer; if an overflow
        # occurs" (PIMOS manual, e-builtin.tex:268-283): as a guard,
        # the guard fails; an unbound operand is noted
        a, b = self.g_int(x), self.g_int(y)
        if a is None or b is None or not -(1 << 31) <= a * b < 1 << 31:
            return self.guard_fail()
        self.reg[z] = (INT, (a * b) & 0xffffffff)

    def i_switch_on_non_list(self, pc, x, y, z, c16):
        # a list: the structure pointer is set to its car, for read_*
        w = self.g_word(x)
        if w is None or w[0] & ~1 != LIST:
            return pc + 2 + sx16(c16)
        self.sp = w[1]

    def i_switch_on_non_vector(self, pc, x, y, z, c16):
        # two cells: the label is the second (klb_opr.kl1 r_r_c16_i).
        # Only the branch is modelled: what r[y] gets for a vector is
        # not established.
        w = self.g_word(x)
        if w is None or self.vsize(w) is None:
            return pc + 2 + sx16(self.cells[pc + 1][1])
        # a vector: r[y] := its number of elements ("Ari", the arity,
        # in the compiler's index.kl1), the structure pointer at the
        # first
        self.reg[y] = (INT, self.vsize(w))
        self.sp = self.vbase(w)
        return pc + 2

    def vsize(self, w):
        """The number of elements of a vector word, None if it is not
        one.

        A vector of 7 or more is {VECT, a} -> {VDESC, a+3}, {INT, n},
        {INT, n}, then the n elements (library/kbn/kbnheap.kl1, the
        linker's heap writer: the only source; the IPL image holds no
        such vector).  Why the length is there twice is not known;
        this model reads the first and writes both."""
        t = w[0] & ~1
        if t == VECT0 + 14:
            return self.mem[w[1] + 1][1]
        return (t - VECT0) // 2 if VECT0 <= t <= VECT0 + 12 else None

    def vbase(self, w):
        """The address of a vector's first element."""
        return self.mem[w[1]][1] if w[0] & ~1 == VECT0 + 14 else w[1]

    def vnew(self, n):
        """(word, address of the first element) of a new vector of n
        cells, n >= 1, the elements not written."""
        if n <= 6:
            a = self.alloc(n)
            return (VECT0 + 2 * n + 1, a), a
        a = self.alloc(n + 3)
        self.mem[a] = (VDESC, a + 3)
        self.mem[a + 1] = self.mem[a + 2] = (INT, n)
        return (VECT0 + 15, a), a + 3

    def taken(self, a, single=False, mark=False):
        """What is taken from the cell at a: its value, or a reference
        to it if it is an unbound variable.  The cell goes on holding
        it, so what is taken has its MRB on, unless the structure is
        `single`: reached by a path with every MRB off, and read by
        read_variable (PDSS read_car/read_element: "if(Mrbof(ptr) ==
        MRBON) SetMrbof(car, MRBON)").  With `mark` the cell itself is
        marked too (PDSS b_vector_element, mark_element), written only
        if that changes it."""
        c = self.mem[a]
        if c[0] & ~1 in self.VAR_TAGS:
            return (REF, a) if single else (REF + 1, a)
        if mark and marked(c) != c:
            self.mem[a] = marked(c)
        return c if single else marked(c)

    def i_vector(self, pc, x, y, z, c16):
        # guard vector(X, ^Size)
        w = self.g_word(x)
        if w is None or self.vsize(w) is None:
            return self.guard_fail()
        self.reg[y] = (INT, self.vsize(w))

    def i_vector_element(self, pc, x, y, z, c16):
        # guard vector_element(Vector, Position, ^Element)
        v, i = self.g_word(x), self.g_word(y)
        if v is None or i is None or self.vsize(v) is None or i[0] & ~1 != INT \
                or not i[1] < self.vsize(v):
            return self.guard_fail()
        self.reg[z] = self.taken(self.vbase(v) + i[1])

    def i_mark_element(self, pc, x, y, z, c16):
        # mark_element(Vector, Position): the element's MRB on, in the
        # vector (PDSS emulate.c KL1B_MARK_ELEMENT; TR-733's "MRBを
        # オンにする").  It follows a guard vector_element whose
        # vector is used again.
        #
        # On a list cell (R9, 2026-11-26): Position 0 is the car's cell
        # and 1 the cdr's.  HELD-SOURCE: PIMOS's own compiler emits
        # `put_constant(0, Rpos), mark_element(Rlist, Rpos)` for a
        # car(List) the body refers to, and the same with 1 for a
        # cdr(List) (library/compiler/body.kl1:437-460,
        # generate_add_ref_), so the list word is the instruction's
        # operand.  A list's two cells are at its address with no
        # header, as a short vector's are, and the firmware routine
        # (30a9, docs/pseudo_pimm_microcode.md: 30aa reads, 30ab
        # writes) is too short for a dispatch on the tag: INFERENCE
        # that it is the same address + Position for both.  PDSS's emulator (emulate.c:2636) indexes
        # a vector only, its compiler emitting it for vectors; VPIM
        # deleted klb_mark_element (klb_mark.psl.c, 90.02.14): no
        # source there.  Another Position on a list is refused.
        v, i = self.deref(self.reg[x]), self.deref(self.reg[y])
        if v[0] & ~1 == LIST and i[0] & ~1 == INT and i[1] < 2:
            self.taken(v[1] + i[1], mark=True)
            return
        if self.vsize(v) is None or i[0] & ~1 != INT or not i[1] < self.vsize(v):
            raise Unimplemented('mark_element of %r, %r' % (v, i))
        self.taken(self.vbase(v) + i[1], mark=True)

    def i_hash_on_constant(self, pc, x, y, z, c16):
        # word 1: register, mask.  word 2: the miss label, relative to
        # itself.  Then mask+1 slots: {atom,0} empty, or {integer,
        # count << 16 | offset from the slot} to `count` {key, offset}
        # pairs; a pair's target is offset-cell + 1 + offset (kbn.kl1
        # out_hash_table / set_entry_part, hash_on_cnst).
        cells = self.cells
        miss = pc + 1 + 2 + sx16(cells[pc + 1][1])
        w = self.g_word(x)
        if w is None:
            return miss
        slot = pc + 2 + (w[1] & c16)
        st, sv = cells[slot]
        if st != INT:
            return miss
        count, off = sv >> 16, sv & 0xffff
        for k in range(count):
            e = slot + off + 2 * k
            if cells[e] == (w[0] & ~1, w[1]):
                return e + 1 + 1 + sx16(cells[e + 1][1])
        return miss

    def i_switch_on_constant(self, pc, x, y, z, c16):
        # word 1: register, the number of pairs.  Then `c16` pairs
        # {key, {INT, else << 16 | offset}}, both 16-bit fields relative
        # to the pair's second cell + 2 (klb_opr.kl1 r_c16_c16_16s_sw /
        # make_label).  Every pair carries the else label; an unbound
        # key takes the first pair's, as hash_on_constant takes its
        # miss label, and the variable is noted.
        cells = self.cells
        w = self.g_word(x)
        for k in range(c16):
            e = pc + 2 + 2 * k
            v = cells[e][1]
            if w is None or (k == c16 - 1 and cells[e - 1] != (w[0] & ~1, w[1])):
                return e + 2 + sx16(v >> 16)
            if cells[e - 1] == (w[0] & ~1, w[1]):
                return e + 2 + sx16(v)
        raise Unimplemented('switch_on_constant with no pairs at %d' % pc)

    # guards
    def i_wait(self, pc, x, y, z, c16):
        if self.g_word(x) is None:
            return self.guard_fail()

    def i_display_console(self, pc, x, y, z, c16):
        # display_console(X): "displays the current value of X on the
        # console window, even if this variable is unbound" (PDSS
        # manual); it does not wait and cannot fail.  What the console
        # is given is traced: the value, and for a string its
        # descriptor and words.  How PIM/m's console showed a value
        # (an integer's digits, the end of a line) is not known and
        # not modelled.
        w = self.deref(self.reg[x])
        self.event('C %02x%08x' % w)
        if w[0] & ~1 == STRG:
            for i in range((self.mem[w[1]][1] & 0xffffff) + 1):
                self.event('S %02x%08x' % self.mem[w[1] + i])

    def i_wait_integer(self, pc, x, y, z, c16):
        if self.g_int(x) != sx16(c16):
            return self.guard_fail()

    @staticmethod
    def atomic(w):
        # a float too (2026-11-26): unified by its bits, "by comparing
        # the bit patterns of the inner representation" (PIMOS manual,
        # e-syntax.tex:247), so +0.0 and -0.0 are not equal here
        return w[0] & ~1 in (INT, ATOM, FLT)

    def i_wait_value(self, pc, x, y, z, c16):
        # the guard X = Y on two arguments (TR-246 p. 5).  Modelled for
        # atomic values and strings: two strings are equal when their
        # descriptors and all their words are (PDSS emulator/passive.c
        # passive_unify, case STRING), a string and an atomic value
        # are not.  Lists and vectors as below.  One unbound variable
        # twice (2026-11-27, the IFS sweep's: ldlib, mssd, aya, H9-07)
        # waits on it, as an unbound X always does: VPIM klb_equal,
        # "when undefined, it suspends even if both point to the same
        # variable" (interpreter/klb_compare.psl.c 36-43, REF -> UNDF
        # <- REF "===> suspend"), and PDSS passive_unify case REF
        # (PushToSuspensionStack2(x)).  PIM/m's microcode is not held:
        # INFERENCE that it does the same.  The variable is noted once
        a, b = self.deref(self.reg[x]), self.deref(self.reg[y])
        if self.unbound(a) and self.unbound(b) and a[1] == b[1]:
            self.waiting.append(a[1])
            return self.guard_fail()
        a, b = self.g_word(x), self.g_word(y)
        if a is None or b is None:
            return self.guard_fail()
        sa, sb = a[0] & ~1 == STRG, b[0] & ~1 == STRG
        if sa and sb:
            n = self.mem[a[1]][1] & 0xffffff
            if self.mem[a[1]] != self.mem[b[1]] or any(
                    self.mem[a[1] + i][1] != self.mem[b[1] + i][1] for i in range(1, n + 1)):
                return self.guard_fail()
            return
        if (sa or self.atomic(a)) and (sb or self.atomic(b)) and (sa or sb):
            return self.guard_fail()
        if self.structure(a) or self.structure(b):
            # lists and vectors: the general passive unification,
            # VPIM's (passive below; 2026-11-25, before: two vectors of
            # 0..6 atomic elements, after PDSS).  The Bluespec's is
            # PimmPBox.bsv, step for step
            if not self.passive(a, b):
                return self.guard_fail()
            return
        if not (self.atomic(a) and self.atomic(b)):
            return self.equal_other(a, b)
        if (a[0] & ~1, a[1]) != (b[0] & ~1, b[1]):
            return self.guard_fail()

    # the tags from 20h VPIM's f_EqualStruct compares by tag and value
    # (a shoen's handle, a module, a code)
    BY_VALUE = (SHREC, MOD, COD)

    def equal_other(self, a, b):
        """wait_value on two bound words, neither a list, a vector nor a
        string, not both atomic (2026-11-27, the IFS sweep's top first
        stop: ldlib, dulcinea, consort, desq, kappa_p).  VPIM's klb_equal
        (interpreter/klb_compare.psl.c 91-97): an atomic X is compared
        with Y by tag and value (b_IfTypeValueNotEq), so an atomic X and
        a Y that is not are not equal; any other X goes to f_EqualStruct
        (functions/f_reduce_passive_unify.psl.c 45-105): two types that
        differ are not equal (p_IfTypeNE), and SHREC, MOD and COD are
        equal when tag and value are (b_IfTypeValueNotEq).  Whole tags:
        from 20h the low bit is part of the tag, not an MRB (MOD 27h and
        COD 26h differ there).  Its default, any other type, is VPIM's
        DEBUG "Illegal type": refused here, loud."""
        if self.atomic(a) or self.atomic(b) or (a[0] in self.BY_VALUE) != (b[0] in self.BY_VALUE):
            return self.guard_fail()                   # two types
        if a[0] in self.BY_VALUE:
            if a != b:
                return self.guard_fail()
            return None
        if a[0] & ~1 != b[0] & ~1:
            return self.guard_fail()
        raise Unimplemented('wait_value on a %02x word' % a[0])

    def structure(self, w):
        return w[0] & ~1 == LIST or self.vsize(w) is not None

    # VPIM's unify stack: _LOCAL_MEM_UNIFY_STACK_AREA_SIZE 0x800 words
    # (basics/bsc_mem_map.psl.c:90), a frame of 4 (crp, size, X's and
    # Y's first element; structures/str_passive_unify.psl.c
    # C_U_STACK_FRAME_SIZE), so 512 frames.  VPIM's bound, not PIM/m's
    # (its microcode is not held)
    PASSIVE_FRAMES = 512

    def passive(self, a, b):
        """Two bound words, at least one a list or a vector: whether
        they are equal (wait_value), as VPIM's f_EqualStruct and
        f_Equal_Sub take them (functions/f_reduce_passive_unify.psl.c
        41-109, 166-312): words of two types are not equal; two null
        vectors are; two long vectors of different sizes are not; two
        lists or vectors are compared element by element, depth first,
        with an explicit stack of frames (crp, size, X's and Y's first
        element; structures/str_passive_unify.psl.c).  Each pair of
        elements, dereferenced: an unbound X is noted and the answer is
        False (s_PushSuspendStack, Lsusp), then an unbound Y; a module
        or a code is equal only to the same tag and value (MOD 27h and
        COD 26h differ in the bit other tags keep for the MRB); other
        types that differ are not equal; integers and atoms by tag and
        value; strings by descriptor and words; a null
        vector is equal; a list or vector (a long one after its size)
        pushes the frame in hand, even one at its end (so a list's cdr
        takes a frame), and its elements are compared next.  Refused,
        loud: a 513th frame (VPIM suspends there with a DEBUG warning
        and no variable, which would hang the goal) and a type the
        model does not compare (a float: VPIM compares its value; or
        any other).  VPIM's deref writes the result back into the
        structure: not carried over (PIM/m's microcode is not held).
        2026-11-25, met by the compiler on the primer's sample1
        (pimos::keyed_bag if_empty/4, utility/pool/k_bag.kl1:155, the
        keys {car, {arg, 1}} of library/compiler/index.kl1:787); before,
        two short vectors of atomic elements only."""
        stack = []
        frame = None
        x, y = a, b
        while True:
            if self.unbound(x):
                self.waiting.append(x[1])
                return False
            if self.unbound(y):
                self.waiting.append(y[1])
                return False
            tx, ty = x[0] & ~1, y[0] & ~1
            expand = None
            if x[0] in (MOD, COD) or y[0] in (MOD, COD):
                if x != y:                             # tags from 20h: no MRB bit
                    return False
            elif tx != ty:
                return False
            elif tx in (INT, ATOM, FLT):              # a float by its bits (atomic())
                if x[1] != y[1]:
                    return False
            elif tx == STRG:
                k = self.mem[x[1]][1] & 0xffffff
                if self.mem[x[1]] != self.mem[y[1]] or any(
                        self.mem[x[1] + i][1] != self.mem[y[1] + i][1] for i in range(1, k + 1)):
                    return False
            elif tx == VECT0:
                pass                                   # the null vector
            elif tx == LIST:
                expand = (x[1], y[1], 2)
            elif self.vsize(x) is not None:
                n = self.vsize(x)
                if n != self.vsize(y):
                    return False                       # long vectors of two sizes
                expand = (self.vbase(x), self.vbase(y), n)
            else:
                raise Unimplemented('wait_value: an element %r' % (x,))
            if expand:
                if frame is not None:
                    if len(stack) == self.PASSIVE_FRAMES:
                        raise Unimplemented('wait_value: the unify stack full (%d frames)'
                                            % self.PASSIVE_FRAMES)
                    stack.append(frame)
                frame = [0, expand[2], expand[0], expand[1]]
            else:
                while frame is None or frame[0] == frame[1]:
                    if not stack:
                        return True
                    frame = stack.pop()
            crp, _n, xa, ya = frame
            x = self.deref(self.taken(xa + crp))
            y = self.deref(self.taken(ya + crp))
            frame[0] = crp + 1

    def i_diff(self, pc, x, y, z, c16):
        # the guard diff(X, Y), X \= Y, 23:F9 r_r (inst_tab.kl1:212;
        # both inputs, blt.kl1:239-244): "Succeeds if it is assured
        # that X is not equal to Y ... X or Y must be an atomic term";
        # suspends on an unbound one, fails if they are equal (PIMOS
        # manual, e-builtin.tex:114-143).  A term that is not atomic
        # is "Illegal DIFF!!!" on the CSP (the same page): refused.
        # Atomic here: an integer or an atom (the manual's empty
        # vector is refused, not met)
        a, b = self.g_word(x), self.g_word(y)
        if a is None or b is None:
            return self.guard_fail()
        if not self.atomic(a) and not self.atomic(b):
            raise Unimplemented('diff on two terms that are not atomic')
        if not (self.atomic(a) and self.atomic(b)):
            # one atomic (one word), the other a structure, string or
            # the like: never equal, diff succeeds.  The manual: "X or
            # Y must be an atomic term"; KLIC (include/klic/gb.h
            # gblt_diff: "isatomic(y) || isatomic(x) ? (x) == (y)")
            # and PDSS (emulator/emulate.c KL1B_G_DIFF, passive_unify)
            # agree.  Met in pim:go/4 (task_handler)
            return None
        if (a[0] & ~1, a[1]) == (b[0] & ~1, b[1]):
            return self.guard_fail()

    def i_wait_constant(self, pc, x, y, z, c16):
        # two cells: the constant is the whole next cell (r_c40), as
        # put_constant's.  Atomic values only
        w, k = self.g_word(x), self.cells[pc + 1]
        if w is None:
            return self.guard_fail()
        if not self.atomic(k) and k[0] & ~1 != VECT0:
            raise Unimplemented('wait_constant of a constant cell %r' % (k,))
        if not self.atomic(w) and w[0] & ~1 != VECT0:
            # 2027-01-01: a list, a vector with elements, a string (any
            # structure) against a one-cell constant: never equal, the
            # guard fails (VPIM klb_equal, interpreter/klb_compare.psl.c
            # 91-97: an atomic operand is compared by tag and value, so
            # an atomic value and one that is not are not equal, as
            # equal_other below reads it; PDSS
            # emulator/emulate.c 797-812 KL1B_WAIT_ATOM: a bound value
            # of another type goes to the next alternative, not a
            # suspension);
            # refused here before: the B3 PDSS tests check_cnst, jnon_type,
            # jnon_type_s, test_cnst, wait_cnst, wait_cnst_s)
            return self.guard_fail()
        if (w[0] & ~1, w[1]) != (k[0] & ~1, k[1]):
            return self.guard_fail()
        return pc + 2

    def compare(self, x, y, f):
        a, b = self.g_int(x), self.g_int(y)
        if a is None or b is None or not f(a, b):
            return self.guard_fail()

    def i_not_less_than(self, pc, x, y, z, c16):
        return self.compare(x, y, lambda a, b: a >= b)

    def i_less_than(self, pc, x, y, z, c16):
        return self.compare(x, y, lambda a, b: a < b)

    def i_equal(self, pc, x, y, z, c16):
        return self.compare(x, y, lambda a, b: a == b)

    def i_not_equal(self, pc, x, y, z, c16):
        # guard not_equal(Integer1, Integer2), X =\= Y: "Succeeds if
        # Integer1 is not equal to Integer2"; suspends on an
        # uninstantiated one, fails on a non-integer (PIMOS manual,
        # e-builtin.tex line 206)
        return self.compare(x, y, lambda a, b: a != b)

    # ---- floating point (docs/float.md) -------------------------------
    # A float is the immediate word {FLT, IEEE single}; the operations
    # are f32_op's.  The guards: 23:FC functions 0-5 (f_r_r: inputs y,
    # z, or input y and output z) and 23:FD functions 0-3 (f_r_r_r:
    # inputs y, z, the output the next cell's top byte, two cells).  An
    # unbound input is noted; anything but floats (an integer for
    # integer_to_floating_point), an invalid operation, or an integer
    # overflow fails the guard ("Fail, Exception": PIMOS manual,
    # e-builtin.tex:20, 423-610).
    def g_float(self, r):
        w = self.g_word(r)
        if w is None or w[0] & ~1 != FLT:
            return None
        return w[1]

    def float_compare(self, y, z, fn):
        a, b = self.g_float(y), self.g_float(z)
        if a is None or b is None or not f32_compare(fn, a, b):
            return self.guard_fail()

    def i_floating_point_equal(self, pc, x, y, z, c16):
        return self.float_compare(y, z, 0)

    def i_floating_point_not_equal(self, pc, x, y, z, c16):
        return self.float_compare(y, z, 1)

    def i_floating_point_less_than(self, pc, x, y, z, c16):
        return self.float_compare(y, z, 2)

    def i_floating_point_not_less_than(self, pc, x, y, z, c16):
        # (before 2026-11-26 two floats were refused here: the IPL's
        # pool tries it on every key that is neither atom nor integer)
        return self.float_compare(y, z, 3)

    def i_floating_point_to_integer(self, pc, x, y, z, c16):
        a = self.g_float(y)
        v = None if a is None else f32_to_int(a)
        if v is None:
            return self.guard_fail()
        self.reg[z] = (INT, v & M32)

    def i_integer_to_floating_point(self, pc, x, y, z, c16):
        a = self.g_int(y)
        if a is None:
            return self.guard_fail()
        self.reg[z] = (FLT, int_to_f32(a))

    def float_arith(self, pc, x, y, z):
        a, b = self.g_float(y), self.g_float(z)
        r = None if a is None or b is None else f32_op(x, a, b)
        if r is None:
            return self.guard_fail()
        self.reg[self.cells[pc + 1][1] >> 24] = (FLT, r)
        return pc + 2

    def i_floating_point_add(self, pc, x, y, z, c16):
        return self.float_arith(pc, x, y, z)

    i_floating_point_subtract = i_floating_point_add
    i_floating_point_multiply = i_floating_point_add
    i_floating_point_divide = i_floating_point_add

    # The body forms, 22:CE functions 0-1 and 22:CF functions 0-3, the
    # same operands.  What fails a guard is the built-in's exception
    # in a body (invalid_floating_point_operation, e-shoen.tex:544,
    # or illegal_input / integer_overflow): not modelled, refused, as
    # b_divide's.  An unbound input suspends the built-in
    # (e-builtin.tex:18, PRINTED): a goal of its stub, as every body
    # built-in's (asm/pimm_stubs.py FLOAT_FORMS, since 2026-11-30;
    # before, refused "waiting on an unbound input (no stub)").  The
    # operands are y, z and for f_r_r_r the next cell's top byte.
    # Since 2027-01-01 each is reported (Machine.builtin_raise): a
    # non-float input illegal_input at its position (VPIM
    # klb_body_blt_floating_point.psl.c 280-325, the arith form's
    # Exception_0 / Exception_1); an invalid operation (the manual's
    # (+inf) + (-inf) and the like, e-builtin.tex 509-) its
    # invalid_floating_point_operation, and a float_to_integer overflow
    # its integer_overflow (e-builtin.tex 581-590 "If an overflow
    # occurs"; the class INFERENCE: the manual names no exception type,
    # VPIM raises none), neither with a position
    def need_float(self, name, w):
        if w[0] & ~1 != FLT:
            raise BuiltinException('built-in exception: %s of a non-float %r' % (name, w),
                                   EXC_ILLEGAL_INPUT, word=w)
        return w[1]

    def i_b_floating_point_to_integer(self, pc, x, y, z, c16):
        def f(a):
            v = f32_to_int(self.need_float('b_floating_point_to_integer', a))
            if v is None:
                raise BuiltinException('built-in exception: floating_point_to_integer overflow',
                                       EXC_INTEGER_OVERFLOW)
            return [(INT, v & M32)]
        self.builtin('b_floating_point_to_integer', [y, z], f)

    def i_b_integer_to_floating_point(self, pc, x, y, z, c16):
        self.builtin('b_integer_to_floating_point', [y, z],
                     lambda a: [(FLT, int_to_f32(self.need_int(a)))])

    def i_b_floating_point_add(self, pc, x, y, z, c16):
        name = ('b_floating_point_add', 'b_floating_point_subtract',
                'b_floating_point_multiply', 'b_floating_point_divide')[x]

        def f(a, b):
            r = f32_op(x, self.need_float(name, a), self.need_float(name, b))
            if r is None:
                raise BuiltinException('built-in exception: invalid_floating_point_operation',
                                       EXC_INVALID_FLOAT)
            return [(FLT, r)]
        self.builtin(name, [y, z, self.cells[pc + 1][1] >> 24], f)
        return pc + 2

    i_b_floating_point_subtract = i_b_floating_point_add
    i_b_floating_point_multiply = i_b_floating_point_add
    i_b_floating_point_divide = i_b_floating_point_add

    def i_exclusive_or(self, pc, x, y, z, c16):  # guard arithmetic
        a, b = self.g_int(x), self.g_int(y)
        if a is None or b is None:
            return self.guard_fail()
        self.reg[z] = (INT, (a ^ b) & 0xffffffff)

    def i_complement(self, pc, x, y, z, c16):    # guard arithmetic
        # complement(Integer, ^NewInteger), 23:ED r_r (docs/kl1_encoding.md):
        # every bit inverted; a non-integer fails the guard, an unbound
        # one is noted (PIMOS manual, e-builtin.tex 405-419; the firmware
        # model's routine, ref/pimf/arith.py complement_3b20).  Met in
        # colodex's test_ex:t (2026-12-15)
        a = self.g_int(x)
        if a is None:
            return self.guard_fail()
        self.reg[y] = (INT, ~a & 0xffffffff)

    def i_and(self, pc, x, y, z, c16):           # guard arithmetic
        a, b = self.g_int(x), self.g_int(y)
        if a is None or b is None:
            return self.guard_fail()
        self.reg[z] = (INT, (a & b) & 0xffffffff)

    def i_or(self, pc, x, y, z, c16):            # guard arithmetic
        # or(Integer1, Integer2, ^NewInteger), beside and and exclusive_or
        # (PIMOS manual, e-builtin.tex); met 2026-12-26 in logisim's
        # table_cmp.kl1, whose guards join two 16-bit halves
        a, b = self.g_int(x), self.g_int(y)
        if a is None or b is None:
            return self.guard_fail()
        self.reg[z] = (INT, (a | b) & 0xffffffff)

    def i_shift_right(self, pc, x, y, z, c16):   # guard arithmetic, logical
        a, b = self.g_int(x), self.g_int(y)
        if a is None or b is None or not 0 <= b < 32:
            return self.guard_fail()
        self.reg[z] = (INT, (a & 0xffffffff) >> b)

    def i_shift_left(self, pc, x, y, z, c16):    # guard arithmetic
        # as the body b_shift_left: bits shifted out are lost; a count
        # outside 0..31 fails the guard, as shift_right
        a, b = self.g_int(x), self.g_int(y)
        if a is None or b is None or not 0 <= b < 32:
            return self.guard_fail()
        self.reg[z] = (INT, (a << b) & 0xffffffff)

    def i_modulo(self, pc, x, y, z, c16):        # guard arithmetic
        # the remainder has the dividend's sign, as PDSS's C % (not
        # established for PIM/m); a zero divisor fails the guard
        a, b = self.g_int(x), self.g_int(y)
        if a is None or b is None or b == 0:
            return self.guard_fail()
        r = abs(a) % abs(b)
        self.reg[z] = (INT, (-r if a < 0 else r) & 0xffffffff)

    def i_divide(self, pc, x, y, z, c16):        # guard arithmetic
        # "The result of the division is unified with NewInteger ...
        # if overflow is detected, or if Integer2 is bound to 0,
        # failure or exception occurs" (PDSS manual): in a guard, a
        # failure.  The quotient is truncated towards zero, as PDSS's
        # C / (not established for PIM/m, as for modulo); the one
        # overflow is the least integer divided by -1.
        a, b = self.g_int(x), self.g_int(y)
        if a is None or b is None or b == 0 or (a == -1 << 31 and b == -1):
            return self.guard_fail()
        q = abs(a) // abs(b)
        self.reg[z] = (INT, (-q if (a < 0) != (b < 0) else q) & 0xffffffff)

    def i_extended_floating_point(self, pc, x, y, z, c16):
        # guard extended_floating_point(X, ^NewX), function 8 of 23:6E
        # f_r_r (assembler/inst_tab.kl1:104), registers y and z; X an
        # input waited for before it, NewX an output (compiler/blt.kl1
        # builtin(extended_floating_point(X1, X2)): In [X1], Out [X2],
        # Pre [wait]).  The type test: an extended floating point has
        # its own tag, 3Fh (library/kbn/kbnheap.kl1, asm/kbn.py TAGS
        # ex_float).  Anything else fails (2026-11-24, met in pim:go/4
        # after the login, on a non-float); an unbound X is noted.  An
        # extended float is refused: none can be made here, and what
        # NewX is is not documented
        w = self.g_word(y)
        if w is None or w[0] != EXFLT:
            return self.guard_fail()
        raise Unimplemented('extended_floating_point of an extended float')

    def ext_float_compare(self, y, z):
        """The guards extended_floating_point_less_than (function 2 of
        23:6E f_r_r) and extended_floating_point_not_less_than (3),
        registers y and z (assembler/inst_tab.kl1:98-99; compiler/
        blt.kl1:417-424, both inputs waited for, class user): the
        compiler's `$$<` and `$$>=` in a guard (macro/pimos/pimos/
        pimos.smac:390-405).  Neither the PIMOS manual nor VPIM nor PDSS
        has them.  Two arguments that are not both extended floats
        (tag 3Fh) fail the guard: the held sorter relies on it, its
        comparator trying the integer, float and extended-float
        comparisons, then atoms, then strings, then `otherwise` for
        anything else (utility/sorter/sorter.kl1:51-71), as the float
        comparison fails on anything but two floats (PDSS manual,
        i_floating_point_not_less_than).  Two extended floats are
        refused: none can be made here (R7L, 2026-11-25: met in the
        Listener, the sort of the goal's variables)."""
        a, b = self.g_word(y), self.g_word(z)
        if a is None or b is None or a[0] != EXFLT or b[0] != EXFLT:
            return self.guard_fail()
        raise Unimplemented('extended floating point comparison')

    def i_extended_floating_point_less_than(self, pc, x, y, z, c16):
        return self.ext_float_compare(y, z)

    def i_extended_floating_point_not_less_than(self, pc, x, y, z, c16):
        return self.ext_float_compare(y, z)

    def i_floating_point(self, pc, x, y, z, c16):
        # guard floating_point(X): "If X is a floating point, this
        # predicate succeeds, otherwise it fails" (PDSS manual); an
        # unbound X is noted
        w = self.g_word(x)
        if w is None or w[0] & ~1 != FLT:
            return self.guard_fail()

    def i_atom(self, pc, x, y, z, c16):          # guard type check
        # "If X is an atom, this predicate succeeds, otherwise it
        # fails" (PDSS manual); an unbound X is noted
        w = self.g_word(x)
        if w is None or w[0] & ~1 != ATOM:
            return self.guard_fail()

    def i_list(self, pc, x, y, z, c16):          # guard type check
        # list(X), 23:E3 r (PIMOS library/assembler/inst_tab.kl1 190):
        # "Succeeds if X is a list.  Suspend: If X is uninstantiated.
        # Fail: If X is anything other than a list" (PIMOS manual
        # e-builtin.tex 62-68, PRINTED).  A list cell only: [] is the
        # atom 0 here (NIL), not a list, as in PDSS (emulate.c 685
        # KL1B_LIST: WAIT_AND_CHECK_TYPE1(LIST), 669-677; [] is the
        # atom NIL, atom.h 8, its tag ATOM, cell.h 45, 48) and VPIM (interpreter/klb_index.psl.c 117-127
        # klb_is_list, s_IfNotLIST).  2026-11-27, the IFS sweep's mmi
        w = self.g_word(x)
        if w is None or w[0] & ~1 != LIST:
            return self.guard_fail()

    def i_integer(self, pc, x, y, z, c16):       # guard type check
        if self.g_int(x) is None:
            return self.guard_fail()

    def i_subtract(self, pc, x, y, z, c16):      # guard arithmetic
        # an overflow fails the guard, as add's (PIMOS manual
        # e-builtin.tex 248-260; VPIM klb_guard_blt_arith.psl.c 670,
        # ref/pimf/arith.py subtract_3a70; since 2027-01-01: it wrapped,
        # the B3 PDSS test g_arith's checks j and k)
        a, b = self.g_int(x), self.g_int(y)
        if a is None or b is None or not -(1 << 31) <= a - b < 1 << 31:
            return self.guard_fail()
        self.reg[z] = (INT, (a - b) & 0xffffffff)

    def i_string_element(self, pc, x, y, z, c16):
        # guard string_element(String, Position, ^Element); anything
        # but a string and a position inside it fails the guard
        w, i = self.g_word(x), self.g_int(y)
        if w is None or i is None or w[0] & ~1 != STRG:
            return self.guard_fail()
        e = self.string_element(w, i)
        if e is None:
            return self.guard_fail()
        self.reg[z] = (INT, e)

    def i_string(self, pc, x, y, z, c16):
        # guard string(S, Length, ElementSize): r[y] := length, r[z] := size
        w = self.g_word(x)
        if w is None or w[0] & ~1 != STRG:
            return self.guard_fail()
        size, n = self.string_length(w)
        self.reg[y] = (INT, n)
        self.reg[z] = (INT, size)

    # moves and unification
    def i_put_nil(self, pc, x, y, z, c16):
        self.reg[x] = NIL

    def i_put_constant(self, pc, x, y, z, c16):
        # two cells: the constant is the whole next cell (klb_opr.kl1 r_c40)
        self.reg[x] = self.cells[pc + 1]
        return pc + 2

    def i_put_integer(self, pc, x, y, z, c16):
        self.reg[x] = (INT, sx16(c16) & 0xffffffff)

    def i_put_value(self, pc, x, y, z, c16):
        self.reg[x] = self.reg[y]

    # save r, POS and restore r, POS, 23:19 and 23:1A r_c16
    # (inst_tab.kl1:23, 25): the KL1 compiler's spill of a register it
    # has run out of (library/compiler/regass.kl1 outputCode/6,
    # saveRegisters, restoreRegisters: save(Y, W) after the register Y
    # is written, restore(Y, W) before it is read again, W the virtual
    # register).  TM-1044 names them save(Reg, POS) and restore(POS,
    # Reg) on "work memory" (作業用メモリ, TM-1044.j_s3.tex:1559-1567, as
    # listed in docs/literature_gaps.md), in each processor's local
    # fixed area.  HERE (OURS) that area is 256 slots of its own,
    # traced as V lines; a POS of 256 or more is refused
    def work(self):
        if 'wk' not in self.__dict__:
            self.wk = _Regs([(INT, 0)] * 256)
            self.wk.machine, self.wk.letter = self, 'V'
        return self.wk

    def i_save(self, pc, x, y, z, c16):
        if c16 >= 256:
            raise Unimplemented('save to work slot %d' % c16)
        self.work()[c16] = self.reg[x]

    def i_restore(self, pc, x, y, z, c16):
        if c16 >= 256:
            raise Unimplemented('restore from work slot %d' % c16)
        self.reg[x] = self.work()[c16]

    def i_put_marked_value(self, pc, x, y, z, c16):
        # "the same functions as those without it except that the MRB
        # of the destination is always set.  They are for reference
        # duplication" (TR-248 sec. 6); PDSS marks the source first
        self.reg[y] = marked(self.reg[y])
        self.reg[x] = self.reg[y]

    def i_put_variable(self, pc, x, y, z, c16):
        var = self.new_var()
        self.reg[x] = var
        self.reg[y] = var
        if x == R_VOID or y == R_VOID:
            self.dl_void(var)       # one reference used: VOID (deadlock detection)

    def i_put_marked_variable(self, pc, x, y, z, c16):
        # as put_variable, both references with the MRB on (PDSS
        # emulate.c KL1B_PUT_MARKED_VARIABLE: SetAll(reg, REF, undef,
        # MRBON), then the second register a copy)
        var = self.new_var()
        self.reg[x] = (REF + 1, var[1])
        self.reg[y] = (REF + 1, var[1])

    def i_get_constant(self, pc, x, y, z, c16):
        # get_constant(X, C), 23:B8 r_c40 (assembler/inst_tab.kl1:174):
        # r[x] unified with the constant, the whole next cell, as
        # put_constant's.  The compiler writes it for an atomic constant
        # that is not an atom nor [] (library/compiler/comp.kl1
        # compile_put_valuable, instrtbl.kl1 convert_instr)
        self.unify(self.reg[x], self.cells[pc + 1])
        return pc + 2

    def i_get_integer(self, pc, x, y, z, c16):
        self.unify(self.reg[x], (INT, sx16(c16) & 0xffffffff))

    def i_get_value(self, pc, x, y, z, c16):
        self.unify(self.reg[x], self.reg[y])

    def i_get_bound_value(self, pc, x, y, z, c16):
        self.unify(self.reg[x], self.reg[y])   # as get_value; r[y] is known bound

    def i_get_atom(self, pc, x, y, z, c16):
        # one cell: opcode byte = c0 | register, low 24 bits = the atom
        v = self.cells[pc][1]
        self.unify(self.reg[(v >> 24) & 31], (ATOM, v & 0xffffff))

    def i_put_atom(self, pc, x, y, z, c16):
        # one cell: opcode byte = 40 | register, low 24 bits = the atom
        v = self.cells[pc][1]
        self.reg[(v >> 24) & 31] = (ATOM, v & 0xffffff)

    def i_wait_atom(self, pc, x, y, z, c16):
        # one cell: opcode byte = 80 | register, low 24 bits = the atom
        v = self.cells[pc][1]
        w = self.g_word((v >> 24) & 31)
        if w is None or (w[0] & ~1, w[1]) != (ATOM, v & 0xffffff):
            return self.guard_fail()

    def i_get_nil(self, pc, x, y, z, c16):
        self.unify(self.reg[x], NIL)

    def i_put_list(self, pc, x, y, z, c16):
        # two cells, car then cdr, filled by the two write_* that follow.
        # The pointer MRB off, the one reference, as the held 31d0 writes
        # it ({LISTo, MAR1}: TGIF 2, EM1 04; F1 close, 2026-12-05, ref/pu/
        # readme/u3e.md "F1 close"); it was MRB on (U1's declared 'mrb').
        # A second reference is marked by the compiler's *_marked_* forms,
        # and an MRB-off list reaching a merger is reused (merger_message)
        a = self.alloc(2)
        self.sp = a
        self.reg[x] = (LIST, a)

    # Building a vector: put_vector_N takes N cells and points r[x] at
    # them; the N write_* instructions that follow fill them in order.
    def put_vector(self, n, x):
        a = self.alloc(n)
        self.sp = a
        self.reg[x] = (VECT0 + 2 * n + 1, a)

    def i_put_vector(self, pc, x, y, z, c16):
        # the general form: the size is the low 16 bits (load_module
        # builds module/9, ten cells, with put_vector r, 10).  The
        # image uses it for 7, 8 and 10 only; below 7 it is refused
        n = self.cells[pc][1] & 0xffff
        if n < 7:
            raise Unimplemented('put_vector of %d' % n)
        self.reg[x], self.sp = self.vnew(n)

    def i_put_vector_0(self, pc, x, y, z, c16):
        self.reg[x] = (VECT0, 0)              # the empty vector: no cells

    def i_put_vector_1(self, pc, x, y, z, c16):
        self.put_vector(1, x)

    def i_put_vector_5(self, pc, x, y, z, c16):
        self.put_vector(5, x)

    def i_put_vector_6(self, pc, x, y, z, c16):
        self.put_vector(6, x)

    def i_put_vector_2(self, pc, x, y, z, c16):
        self.put_vector(2, x)

    def i_put_vector_3(self, pc, x, y, z, c16):
        self.put_vector(3, x)

    def i_put_vector_4(self, pc, x, y, z, c16):
        self.put_vector(4, x)

    def i_write_atom(self, pc, x, y, z, c16):
        self.mem[self.sp] = (ATOM, self.cells[pc][1] & 0xffffff)
        self._sp += 1

    def i_write_integer(self, pc, x, y, z, c16):
        # the integer is the low 24 bits, SIGNED: the PIMOS assembler
        # writes an integer constant in -2^23..2^23-1 (16#"FF800000"
        # ..16#"007FFFFF") in this c24 form, masked to 24 bits, and any
        # other in the two-cell c40 form (library/assembler/klb_opr.kl1
        # p(c24, ..), lines 50-54, and p(c40, ..), 60-81).  A real -1:
        # scsi_fep's check_data_size1/6, `L = [-1|NL]`
        # (bios/fep_module/scsi_fep.kl1:429-433)
        v = sx24(self.cells[pc][1] & 0xffffff)
        self.mem[self.sp] = (INT, v & 0xffffffff)
        self._sp += 1

    def i_write_constant(self, pc, x, y, z, c16):
        # write_constant(C), 23:20 c40 (library/assembler/inst_tab.kl1
        # 35): two cells, the constant the whole next cell, as
        # put_constant's; it is written at the structure pointer, which
        # moves on one, as write_integer's.  HELD-SOURCE, the assembler
        # (klb_opr.kl1 59-86): a constant in -2^23..2^23-1 goes out as
        # write_integer (opcode + 1, c24), so the two-cell form holds a
        # float or an integer outside 24 bits; [] and an atom never
        # reach it (compiler/instrtbl.kl1 109-110, 130-131: write_nil,
        # write_atom).  The compiler writes it for an atomic argument of
        # a structure built in a body or a guard (comp.kl1 259, 426).
        # PRINTED: TR-246 p. 7 `write_constant C`, (HP) = C, HP advanced
        # (as listed in docs/kl1_model_status.md; the report not
        # reopened); PDSS splits it per type and place
        # (compiler/outp.kl1 434-465, emulator/emulate.c 1217-1222
        # write_car_float etc.).  The microcode's routine is pimm.MEkbn
        # 3191 (ref/pu/readme/u3e.md, the two-cell routines), not run
        self.mem[self.sp] = self.cells[pc + 1]
        self._sp += 1
        return pc + 2

    def i_write_nil(self, pc, x, y, z, c16):
        self.mem[self.sp] = NIL
        self._sp += 1

    def i_write_marked_value(self, pc, x, y, z, c16):
        # as write_value, both copies marked (see put_marked_value)
        self.reg[x] = marked(self.reg[x])
        return self.i_write_value(pc, x, y, z, c16)

    def i_write_value(self, pc, x, y, z, c16):
        self.mem[self.sp] = self.reg[x]
        self._sp += 1

    def i_write_variable(self, pc, x, y, z, c16):
        # The firmware's layout (U3e fifteenth step, 2026-12-03): a new
        # variable cell {UNDF, 0}, and the element and r[x] both a
        # reference to it.  HELD-SOURCE: pimm.MEkbn 3195-3199 pops a cell
        # off R19, makes it UNDF and writes {REFo, cell} at the structure
        # pointer and in r[x] (run by ref/pu/check_pu.py; the merger's
        # vect2x_cellvar probe, ref/pu/u3e_merger.py, stops at 1965 on
        # the element-is-the-variable layout this replaced, "our choice"
        # until then).  The compiler names r31 when the variable is not
        # used again.
        var = self.new_var()
        self.mem[self.sp] = var
        self.reg[x] = var
        self._sp += 1
        if x == R_VOID:
            self.dl_void(var)       # the element its only reference: VOID

    def i_write_marked_variable(self, pc, x, y, z, c16):
        # as write_variable; the variable is referenced more than once,
        # so the reference has its MRB on, in the element as in r[x]
        # (HELD-SOURCE: the marked entry 3197 leaves {REFx, cell} in both)
        var = self.new_var()
        self.mem[self.sp] = (REF + 1, var[1])
        self.reg[x] = (REF + 1, var[1])
        self._sp += 1

    # Reading a vector: wait_vector_N checks r[x] and points the
    # structure pointer at its first element; each read_variable takes
    # the next element.  An element that is an unbound variable is
    # taken as a reference to it.
    def wait_vector(self, n, x):
        w = self.g_word(x)
        if w is None or w[0] & ~1 != VECT0 + 2 * n:
            return self.guard_fail()
        self.sp = w[1]
        self.sp_single = not w[0] & 1

    def i_wait_vector(self, pc, x, y, z, c16):
        # the general form, 23:AF r_vector: a vector of 7 or more, the
        # length in the low bits (assembler klb_opr.kl1 p(r_vector, ..)
        # Length>6: Op \/ Reg<<16 \/ Length; read as 16 bits, as
        # put_vector's).  Below 7 the assembler writes wait_vector_N
        n = c16
        if n < 7:
            raise Unimplemented('wait_vector of %d' % n)
        w = self.g_word(x)
        if w is None or w[0] & ~1 != VECT0 + 14 or self.vsize(w) != n:
            return self.guard_fail()
        self.sp = self.vbase(w)
        self.sp_single = not w[0] & 1

    def i_wait_vector_2(self, pc, x, y, z, c16):
        return self.wait_vector(2, x)

    def i_wait_vector_3(self, pc, x, y, z, c16):
        return self.wait_vector(3, x)

    def i_wait_vector_5(self, pc, x, y, z, c16):
        return self.wait_vector(5, x)

    def i_wait_vector_0(self, pc, x, y, z, c16):
        # the empty vector {} (no element is read after it)
        return self.wait_vector(0, x)

    def i_wait_vector_1(self, pc, x, y, z, c16):
        return self.wait_vector(1, x)

    def i_wait_vector_4(self, pc, x, y, z, c16):
        return self.wait_vector(4, x)

    def i_wait_vector_6(self, pc, x, y, z, c16):
        return self.wait_vector(6, x)

    def i_read_variable(self, pc, x, y, z, c16):
        self.reg[x] = self.taken(self.sp, single=self.sp_single)
        self._sp += 1

    def i_read_variable_without_deref(self, pc, x, y, z, c16):
        # The compiler writes this for read_variable when the clause
        # collects the structure and not the element (library/compiler/
        # regass.kl1 convertIfNotCollected); same operands, same data
        # movement.  The machine's read_variable dereferences what it
        # takes at once and this one does not; here neither does (the
        # instruction that uses the register dereferences), so the
        # two are the same.
        return self.i_read_variable(pc, x, y, z, c16)

    def i_put_reused_structure(self, pc, x, y, z, c16):
        # r[x] := a structure of z cells to be filled by write_*, which
        # the machine takes from r[y]'s cells when nothing else refers
        # to them (MRB).  No reference counts here, so nothing is ever
        # reused: new cells, under the tag r[y]'s structure has.
        # A vector of seven or more has its descriptor (vsize): the
        # new one gets its own.
        w = self.deref(self.reg[y])
        if w[0] & ~1 == VECT0 + 14:
            if z < 7:       # a long vector's tag on fewer than seven cells
                raise Unimplemented('put_reused_structure of %d cells from a long vector' % z)
            new, self.sp = self.vnew(z)
            self.reg[x] = (w[0], new[1])
            return
        a = self.alloc(z)
        self.sp = a
        # a list's new cons MRB off, the one reference, as put_list (F1
        # close: the held 31ec-31ee give x the structure MRB off; vectors
        # keep r[y]'s tag, U1's declared 'mrb')
        self.reg[x] = (LIST if REUSED_LIST_MRB_OFF and w[0] & ~1 == LIST else w[0], a)

    def i_collect_value(self, pc, x, y, z, c16):
        # MRB reclamation of what r[x] points at: no GC here.  Deadlock
        # detection's type 10 and its VOID variables (dl_collect)
        if self.deadlocks:
            self.dl_collect(self.deref(self.reg[x]))

    # building and starting goals
    def i_set_value(self, pc, x, y, z, c16):
        self.argv[x] = self.reg[y]

    def i_set_marked_value(self, pc, x, y, z, c16):
        self.reg[y] = marked(self.reg[y])     # see put_marked_value
        self.argv[x] = self.reg[y]

    def i_set_atom(self, pc, x, y, z, c16):
        # one cell: opcode byte = the goal argument (0..15), low 24
        # bits = the atom (assembler/inst_tab.kl1: set_atom_1..15)
        v = self.cells[pc][1]
        self.argv[v >> 24] = (ATOM, v & 0xffffff)

    def i_calculate_priority_from_minimum(self, pc, x, y, z, c16):
        # calculate_priority_from_minimum(X, ^Y): "the logical priority
        # corresponding to X is calculated from the logical priority
        # range for the shoen"; X is 0..4096 (manual).  The formula is
        # VPIM's (HELD-SOURCE, vpim.tar.Z, docs/nonlocal/MANIFEST.md:
        # src/interpreter/klb_body_blt_cont.psl.c 1137-1142, 1191-1201,
        # kblt_b_calculate_priority_from_minimum): Y = low + ((high -
        # low) >> 12) * X, the shift logical (p_ShiftRight), 32 bits.
        # The held firmware computes the same (ref/pu/readme/u3e.md "U3e,
        # twentieth step": 1dda-1de8 and the multiply 1d92-1da9, run on
        # the held words: X = 3800 gives ed7ff128, X = 100 063fff9c).
        # high / low are the current foster parent's cells 9 / 10, which
        # the boot writes as ffffffff / 0 (20f5-20f7, same section).
        # There is no shoen here (create_shoen drops its priorities), so
        # every goal is taken to run under the boot's foster parent:
        # exact for the root, OURS inside a created shoen.  So Y = X *
        # fffff.  Outside 0..4096 is the built-in's range_overflow at X
        # (PIMOS manual e-builtin.tex, calculate_priority_from_minimum:
        # "Exception: ... range"; VPIM kblt_b_calculate_priority_from_
        # minimum, klb_body_blt_cont.psl.c 1174-1190; since 2027-01-01,
        # refused before)
        def f(vw):
            v = self.need_int(vw)
            if not 0 <= v <= 4096:
                raise BuiltinException('calculate_priority_from_minimum of %d' % v,
                                       EXC_RANGE_OVERFLOW, word=vw)
            return [(INT, (PRIO_LOW + ((PRIO_HIGH - PRIO_LOW) >> 12) * v) & 0xffffffff)]
        self.builtin('calculate_priority_from_minimum', [x, y], f)

    def i_calculate_priority_from_current(self, pc, x, y, z, c16):
        # calculate_priority_from_current(X, ^Y), 22:EC r_r: "the
        # logical priority corresponding to X is calculated from the
        # logical priority of this predicate"; X is -4096..4096
        # (PIMOS manual, e-builtin.tex calculate_priority_from_current).
        # The manual gives no formula; this is PDSS's (emulator/
        # blt_system.c blt_b_rltv): for X >= 0 the current priority
        # plus X/4096 of the way to the shoen's maximum, for X < 0
        # minus -X/4096 of the way to its minimum.  There is no shoen
        # here: the range is 0..4096, as for _from_minimum (ours), and
        # the current priority is the range's top, 4096 (ours; PDSS
        # starts a shoen's goals at its maximum, emulator/shoen.c:100,
        # 166).  So Y = 4096 + X for X < 0, 4096 for X >= 0, and
        # shoen:execute/7's X = C - 4096 gives C.  NOT moved to the
        # boot's range with _from_minimum (2026-12-05): VPIM's formula
        # (klb_body_blt_cont.psl.c 1253-1320: Cp + ((high - Cp) >> 12) *
        # X for X >= 0, Cp + ((Cp - low) >> 12) * X for X < 0) needs the
        # current goal's priority Cp, which the firmware keeps per goal
        # (R12, cpr; the boot goal's is 0, ref/pu/readme/u3.md 20e7-210b)
        # and this model does not (enqueue_goal_with_priority drops it).
        # The firmware's routine is not run; the value is read by nothing
        # (create_shoen drops it).
        # Outside -4096..4096 is the built-in's range_overflow at X, as
        # _from_minimum's (since 2027-01-01, refused before)
        def f(vw):
            v = self.need_int(vw)
            if not -4096 <= v <= 4096:
                raise BuiltinException('calculate_priority_from_current of %d' % v,
                                       EXC_RANGE_OVERFLOW, word=vw)
            return [(INT, 4096 + v if v < 0 else 4096)]
        self.builtin('calculate_priority_from_current', [x, y], f)

    def i_system_timer(self, pc, x, y, z, c16):  # guard, no input
        # system_timer(^X1, ^X2), 23:78 r_r (blt.kl1:287-288, both
        # outputs): "The upper 16 bits of the time (in 1/16 msec units)
        # that has passed since the processor ... was booted is unified
        # with X1, and the lower 32 bits ... with X2. Suspend,
        # Exception: None" (manual, e-builtin.tex:1537-1549).  VPIM
        # gives X1 = 0 and X2 the current time (klb_pimos.psl.c
        # kblt_system_timer, "just for PIM/s").  The clock (2026-11-24;
        # it stood at 0 before): self.timer(), 48 bits, X1 its upper 16,
        # X2 its lower 32, written r[x] then r[y]
        t = self.timer()
        self.reg[x] = (INT, (t >> 32) & 0xffff)
        self.reg[y] = (INT, t & 0xffffffff)

    def timer(self):
        """The system timer, in 1/16 msec: the instructions executed
        before this one, INSTRUCTIONS_PER_TICK to a tick (OURS rate,
        above), 48 bits; plus the ticks the clock was moved on while the
        machine waited for an alarm (tick_skip, R7L)."""
        return ((self.steps - 1) // INSTRUCTIONS_PER_TICK + self.tick_skip) & 0xffffffffffff

    # The alarm (R7L, 2026-11-25): set_timer's request still to come, one
    # for the processor (VPIM klb_pimos.psl.c kblt_b_set_timer: the PE's
    # AlarmTimerVar and _SetAlarmTimer).  Class attributes, so that a
    # machine pickled before R7L has none.
    alarm_time = None       # the time asked for, 32 bits
    alarm_var = None        # the Wakeup variable it binds
    tick_skip = 0           # ticks the clock was moved on, idle (alarm_skip)

    @staticmethod
    def reached(t, now):
        """A time t is reached at now (both 32 bits): "T2 is after T1 :-
        T2 &- T1 < 2^(W-1)" (VPIM klb_pimos.psl.c, before
        kblt_system_timer; &- unsigned, mod 2^W, W = 32)."""
        return (now - t) & 0xffffffff < 1 << 31

    def alarm_due(self):
        return self.alarm_var is not None and self.reached(self.alarm_time, self.timer() & 0xffffffff)

    def alarm_bind(self, value):
        """The armed alarm's Wakeup bound to value, waking its goals,
        and the alarm cleared.  A Wakeup that someone else has bound is
        refused (VPIM unifies it, i_KlbUnifyBound: not modelled)."""
        v = self.deref(self.alarm_var)
        self.alarm_var = self.alarm_time = None
        if not self.unbound(v):
            raise Unimplemented('the Wakeup of set_timer is bound to %r' % (v,))
        self.unify(v, value)

    def fire_alarm(self):
        """The alarm's time has come: Wakeup = the timer's low 32 bits
        now (VPIM functions/f_event_external_int.psl.c
        f_WakeupGoalByAlarmClock: b_GetCurrentTime, then the unify and
        the wake).  Checked when the next goal is to be taken (run: VPIM
        takes its event flags between reductions; at the goal switch is
        OURS)."""
        self.alarm_bind((INT, self.timer() & 0xffffffff))

    def alarm_skip(self):
        """The machine has nothing to run and the device nothing to
        give (lockstep_shell.py play, the driver's ALARM): the clock is
        moved on to the alarm's time, whole ticks, so the next run's
        first goal switch fires it.  Time passing while the machine
        waits is what a real machine does; that it passes at once is
        OURS (the model's clock counts instructions)."""
        now = self.timer() & 0xffffffff
        self.tick_skip += (self.alarm_time - now) & 0xffffffff

    def i_set_timer(self, pc, x, y, z, c16):
        # set_timer(Time, ^Wakeup), 22:FF r_r (blt.kl1:702-704: input
        # X1, output X2; class pimos).  VPIM's account (klb_pimos.psl.c,
        # the comment before kblt_system_timer, for its three-argument
        # form): an alarm; "if the specified time (in system timer
        # values) has already come, Wakeup is unified at once with the
        # system timer's value", else at the earliest time after; "T2
        # is after T1 :- T2 &- T1 < 2^(W-1)" (&- unsigned, mod 2^W).
        # The clock is self.timer() (2026-11-24; it stood at 0): a time
        # reached gives Wakeup = the timer's low 32 bits, now.  R7L
        # (2026-11-25), as VPIM's kblt_b_set_timer (klb_pimos.psl.c,
        # after the time is read): an alarm already armed is cancelled
        # first, its Wakeup bound to [] ("the cancelling of the earlier
        # request is shown by []"); then a time reached gives Wakeup =
        # now, and one still to come arms the alarm with a fresh
        # variable as Wakeup, bound when the time comes (fire_alarm).
        # Time's high half is not an operand of this two-argument form
        # (VPIM warns "TimeHigh not ZERO ignored")
        def f(t):
            t = self.need_int(t) & 0xffffffff
            if self.alarm_var is not None:
                self.alarm_bind(NIL)
            now = self.timer() & 0xffffffff
            if self.reached(t, now):
                return [(INT, now)]
            self.alarm_var = self.new_var()
            self.alarm_time = t
            return [self.alarm_var]
        self.builtin('set_timer', [x, y], f)

    def i_current_node(self, pc, x, y, z, c16):
        # current_node(^NodeNumber, ^TotalNode), 22:EE r_r: "NodeNumber
        # is unified with the number of node on which this predicate is
        # running and TotalNode is unified with the total number of
        # nodes.  The node number will be a value between 0 and
        # (TotalNode - 1) inclusive" (PIMOS manual, e-builtin.tex
        # current_node).  One node here (ours), so 0 and 1, the values
        # PDSS gives (emulator/blt_system.c blt_b_current_node).  No
        # input: it never waits (no stub), and r[x] is written first.
        self.reg[x] = (INT, 0)
        self.reg[y] = (INT, 1)

    def i_unbound(self, pc, x, y, z, c16):
        # unbound(X, ^Result), 22:EF r_r (assembler/inst_tab.kl1:348):
        # "If X is an undefined variable ... a vector {Id, Address,
        # NewX} is unified with Result ... If X has been instantiated,
        # a vector composed of only one element {NewX}"; it neither
        # suspends nor raises (PIMOS manual, e-builtin.tex 102-109).
        # As VPIM (klb_body_blt_cont.psl.c kblt_b_unbound): X
        # dereferenced; unbound, {the cluster number, the variable's
        # address as an integer, the reference}; else {X}.  The
        # cluster is 0, one here (ours, as current_node).  Not a
        # waiting built-in: its stub is never used
        v = self.deref(self.reg[x])
        if self.unbound(v):
            w, a = self.vnew(3)
            self.mem[a], self.mem[a + 1], self.mem[a + 2] = (INT, 0), (INT, v[1]), v
        else:
            w, a = self.vnew(1)
            self.mem[a] = v
        self.reg[y] = w

    def i_enqueue_goal_with_priority(self, pc, x, y, z, c16):
        # two cells: the priority's register, the label; the arity in
        # the next cell's top byte (assembler/klb_opr.kl1
        # p(r_c16_c8_exe)).  The priority must be an integer and is
        # then DROPPED: there is one ready queue here, where the
        # machine has a goal stack per priority.  More than 11
        # arguments (2026-11-27, the IFS sweep's H9-07: a goal of 12
        # with @priority(3000)): the arguments from the 11th on are in
        # a vector in the 11th, as for enqueue_goal, and spread the same
        # way.  The compiler packs a goal with a pragma as it packs a
        # plain one (PIMOS library/compiler/newnorm.kl1 907-909:
        # normalize_body_goal(Goal@Pragma) calls pack_body_goal before
        # normalize_with_pragma; the instruction's arity is the
        # unpacked goal's, the Label F/A of pack.kl1 15-19, passed to
        # normalize_with_priority_or_alloc as its fourth argument,
        # newnorm.kl1 893-901)
        n = self.cells[pc + 1][1] >> 24
        w = self.reg[x] if self.reg[x][0] & ~1 == INT else self.deref(self.reg[x])
        if self.unbound(w) and self.prio is None and n <= pimm_stubs.TO_PROCESSOR_MAX:
            # an unbound priority (2026-12-26, aligndp's makeGrid:
            # `getPri(..,Pri), call_p_I00(..)@priority(*,Pri)`): waited
            # for, as VPIM waits (HELD-SOURCE klb_fork.psl.c 919-993
            # i_Enqueue_Sub: a pragma not bound suspends a D-code goal
            # enqueue_with_priority).  The priority is dropped here and the node is
            # this one, so the waiting goal is the stub to_processor N's
            # (i_enqueue_goal_to_processor below: it waits for an integer
            # and makes the goal here).  OURS, the stub shared; the
            # multi-PE model has priorities and a wait of its own
            # (pimm_pe.py, PRIO_VAR)
            self.argv[n + 1] = w
            self.argv[n + 2] = (INT, self.load + pc + 2 + sx16(c16))
            g = self.record(SUSPENDED, self.stubs['$to_processor%d' % n]['addr'], self.argv[1:n + 3])
            self.nsusp += 1
            self.hook(g, w[1])
            return pc + 2
        if w[0] & ~1 != INT:
            raise Unimplemented('enqueue_goal_with_priority %r, %d arguments' % (w, n))
        self.spread_args(n, 'enqueue_goal_with_priority')
        self.record(READY, pc + 2 + sx16(c16), self.argv[1:n + 1])
        return pc + 2

    def i_set_nil(self, pc, x, y, z, c16):
        self.argv[x] = NIL

    def i_set_integer(self, pc, x, y, z, c16):
        self.argv[x] = (INT, sx16(c16) & 0xffffffff)

    def i_set_constant(self, pc, x, y, z, c16):
        # set_constant(Gi, C), 23:10 c8_c40 (docs/kl1_encoding.md): goal
        # argument x is the whole next cell.  The compiler writes it for
        # a constant set_atom/set_integer cannot hold, a float among them
        # (PDSS compiler/outp.kl1:429-432 maps set_constant to set_float
        # there); met first on a float argument (docs/float.md)
        self.argv[x] = self.cells[pc + 1]
        return pc + 2

    def i_clause_info(self, pc, x, y, z, c16):
        # clause_info(CN), 23:1B c24 (library/assembler/inst_tab.kl1
        # 29), one cell: the assembler writes c24 as one word, the
        # number in the low 24 bits (klb_opr.kl1 50-54), and in
        # dpool.sav each of its 387 is followed by the next instruction
        # one cell on (asm/unlsav.py --disasm: `0093: clause_info 1`,
        # `0096: execute_external`).  The Pseudo PIM/m firmware's decode
        # table has an entry for it (23:1B, asm/psdpim.py --table 3),
        # so it is an instruction there.  The compiler writes
        # it, with compile:profile on, before a clause's execute,
        # execute_external or proceed (library/compiler/com3.kl1
        # 315-331), the committed clause's number (1 origin) for the
        # tracer: "DebugInfo is debugging data added by the compiler,
        # and is currently used to report the clause number ... that
        # was committed" in a trace exception (PIMOS manual e-shoen.tex
        # 691-693; e-compiler.tex 667-674; the tracer's `#N`,
        # e-listener.tex 4543-4546, debugger/listener/tr_output.kl1
        # 383).  This model traces no goal (no apply_tracing), so the
        # number has no reader here and the instruction does nothing
        # (INFERENCE; the microcode at 1bb3 is not decoded).  Met by
        # Distributed Pool's dpool.sav (1995) at dp_bench:test_pool
        # (docs/ifs_apps.md 4); no 3.6 object has it.  bsv/ names no
        # case for it (no lockstep reaches it)
        pass

    def i_collect_vector(self, pc, x, y, z, c16):
        pass        # MRB reclamation of the vector r[x] of c16 cells: no GC here

    def i_collect_list(self, pc, x, y, z, c16):
        pass        # MRB reclamation of the list cell r[x]: no GC here

    def i_put_structured_constant(self, pc, x, y, z, c16):
        # r[x] := the cell at the label, a place in the module's GC
        # area that holds the pointer to a constant built outside the
        # module (TM-662).  A {REFx} there is module#M: in the image a
        # reference to the module table's cell (ipl:boot/0 gives it to
        # predicate_to_code as module#ipl), in a module the IPL loaded
        # a reference to the variable its linker binds to the module
        # object.  The register gets the cell as it stands, and
        # whatever uses a reference dereferences it.
        self.reg[x] = self.mem[self.load + pc + 2 + sx16(c16)]

    def i_set_variable(self, pc, x, y, z, c16):
        var = self.new_var()
        self.argv[x] = var
        self.reg[y] = var
        if y == R_VOID:
            self.dl_void(var)       # the argument its only reference: VOID

    def i_set_marked_variable(self, pc, x, y, z, c16):
        # as set_variable, the argument and the register with the MRB
        # on (23:15 c8_r, assembler/inst_tab.kl1:18; PDSS emulate.c
        # KL1B_SET_MARKED_VARIABLE: SetAll(arg, REF, undef, MRBON), the
        # register a copy), as put_marked_variable
        var = self.new_var()
        self.argv[x] = (REF + 1, var[1])
        self.reg[y] = (REF + 1, var[1])

    def i_enqueue_goal(self, pc, x, y, z, c16):
        # A goal has 11 argument slots; the compiler packs the
        # arguments from the 11th on into a vector, which is the 11th
        # (library/compiler/pack.kl1: max_goal_slots, "for V2").  The
        # called predicate uses r10, r11, ... with no code to unpack
        # them, so the firmware must spread the vector; where it does
        # is not known.  Here it is spread as the goal is made, and
        # this model's record holds every argument.
        self.spread_args(x, 'enqueue_goal')
        self.record(READY, pc + 2 + sx16(c16), self.argv[1:x + 1])

    def spread_args(self, x, what):
        """Arguments 11 on, packed by the compiler into a vector in the
        11th, spread into the argument registers (enqueue_goal).  A
        vector of 7 or more (more than 16 arguments; 2026-11-24, met in
        pim:go/4 after the login) is spread the same way, from its
        descriptor's first element; its size must be the arguments
        left over."""
        if x > 11:
            v = self.argv[11]
            if self.vsize(v) != x - 10:
                raise Unimplemented('%s %d without its argument vector' % (what, x))
            base = self.vbase(v)
            for i in range(x - 10):
                self.argv[11 + i] = self.taken(base + i)

    def i_execute(self, pc, x, y, z, c16):
        # the same goal goes on as a reduction of the predicate at the label
        self.reductions += 1
        self.chain += 1
        self.alt = None
        self.waiting = []
        return pc + 2 + sx16(c16)

    def i_execute_external(self, pc, x, y, z, c16):
        # The operand locates a four-cell predicate descriptor in the
        # calling module's GC area (TM-662 fig. 2; asm/kbndis.py
        # Image.external): the cache field, {REFx} to a cell holding
        # {REFo} to the called module, the key {atom, arity << 24 |
        # name}, the module's name.  The called module's code area
        # begins with its predicate entry table (TM-662), which in the
        # image is: {INT, mask}, mask + 1 slots indexed by key AND
        # mask, a slot {INT, count << 16 | offset from the slot} to
        # `count` pairs {key, {INT, off}}; the predicate's code is at
        # the off cell + off.  Read from the image and checked on all
        # 59 entries of its 20 modules (docs/pimm_semantics.md).
        #
        # TM-662 (Multi-PSI/V2, p. 2 sec. 2.3) says the cache field is
        # filled with the code address on the first call.  The held PIM/m
        # microcode writes {DREF, the code address} there (enqueue_goal_
        # external 4c38-4c3a) and writes the module field back as the
        # module object it dereferences to (4c33); ref/pu/u3_goals.py
        # declares both (ref/pu/readme/u3e.md "U3e, third step").  This
        # model looks the predicate up at every call and writes nothing
        # (OURS), and refuses a cache field that is not 0.
        target = self.external(pc, c16, 'execute_external')
        self.reductions += 1
        self.chain += 1
        self.alt = None
        self.waiting = []
        return target

    def i_enqueue_goal_external(self, pc, x, y, z, c16):
        # enqueue_goal with the predicate found as execute_external
        # finds it (the same operand type, assembler/klb_opr.kl1
        # p(c8_c16_ext)).  More than 11 arguments: the vector of those
        # from the 11th on spread as enqueue_goal spreads it
        # (2026-11-24; met in pim:go/4 after the login), before the
        # predicate is looked up
        self.spread_args(x, 'enqueue_goal_external')
        self.record(READY, self.external(pc, c16, 'enqueue_goal_external'), self.argv[1:x + 1])

    def external(self, pc, c16, what):
        """The code address of the predicate whose descriptor is at the
        label."""
        mem, e = self.mem, self.load + pc + 2 + sx16(c16)
        if mem[e] != (INT, 0):
            raise Unimplemented(what + ': a filled cache field')
        via = mem[e + 1]
        # the module field, dereferenced, is the module object {MOD,
        # its descriptor cell}: in the image through the module table's
        # reference to a cell {MOD, the next cell}; in a module the IPL
        # loaded through the variable its linker bound
        # (ipl_link_table:unify_modules/1 as decompiled)
        head = self.deref(via)
        if via[0] & ~1 != REF or head[0] != MOD:
            raise Unimplemented(what + ': the module field')
        target = self.entry(head[1], mem[e + 2])
        if target is None:
            raise Unimplemented(what + ': no such predicate')
        return target - self.load

    def entry(self, a, key):
        """The address of the first instruction of the predicate with
        this key in the module whose descriptor cell is at a ({MOD, a}),
        or None.  After the descriptor: {INT, GC-area size}, then that
        area; the code area begins with the predicate entry table
        (TM-662 fig. 2, read from the image): {INT, mask}, mask + 1
        slots indexed by key AND mask, a slot {INT, count << 16 | off}
        leading to `count` pairs {key, {INT, off}}, the code at the off
        cell + off."""
        mem = self.mem
        table = a + 2 + mem[a + 1][1]
        slot = table + 1 + (key[1] & mem[table][1])
        st, sv = mem[slot]
        if st == INT:
            for k in range(sv >> 16):
                p = slot + (sv & 0xffff) + 2 * k
                if mem[p] == key:
                    return p + 1 + mem[p + 1][1]
        return None

    def i_proceed(self, pc, x, y, z, c16):
        self.chain += 1
        self.event('E done')
        return 'done'

    # body arithmetic: r[z] := r[x] op r[y].  An overflow is the
    # built-in's exception integer_overflow, no position (PIMOS manual
    # e-builtin.tex 232-283 "Fail, Exception: ... If an overflow
    # occurs"; VPIM klb_body_blt_arith.psl.c kblt_b_integer_add
    # p_IfOverflow, i_ExecuteBodyArith3Arg 1120-1215; the held words'
    # redone add / subtract 2933 / 2943 end at the exception 1924,
    # ref/pu/readme/family_a.md).  Since 2027-01-01; before, the sum
    # wrapped and a product was refused
    @staticmethod
    def int_result(v, name):
        if not -(1 << 31) <= v < 1 << 31:
            raise BuiltinException('built-in exception: %s overflow' % name, EXC_INTEGER_OVERFLOW)
        return [(INT, v & 0xffffffff)]

    def i_b_add(self, pc, x, y, z, c16):
        self.builtin('b_add', [x, y, z], lambda a, b: self.int_result(
            self.need_int(a) + self.need_int(b), 'add'))

    def i_b_subtract(self, pc, x, y, z, c16):
        self.builtin('b_subtract', [x, y, z], lambda a, b: self.int_result(
            self.need_int(a) - self.need_int(b), 'subtract'))

    def i_b_multiply(self, pc, x, y, z, c16):
        self.builtin('b_multiply', [x, y, z], lambda a, b: self.int_result(
            self.need_int(a) * self.need_int(b), 'multiply'))

    def i_b_divide(self, pc, x, y, z, c16):
        # divide(Integer1, Integer2, ^NewInteger), guard and body:
        # "Divides Integer1 by Integer2 and unifies the quotient with
        # NewInteger" (PIMOS manual, e-builtin.tex line 285).  As the
        # guard here (truncated towards zero, PDSS's C /, not
        # established for PIM/m); a zero divisor is the built-in's
        # exception integer_zero_division, the one overflow its
        # integer_overflow, neither with a position (VPIM
        # i_ExecuteBodyArith3Arg 1120-1215; since 2027-01-01, refused
        # before)
        def f(a, b):
            a, b = self.need_int(a), self.need_int(b)
            if b == 0:
                raise BuiltinException('built-in exception: divide %d by 0' % a, EXC_ZERO_DIVISION)
            if a == -1 << 31 and b == -1:
                raise BuiltinException('built-in exception: divide %d by -1' % a, EXC_INTEGER_OVERFLOW)
            q = abs(a) // abs(b)
            return [(INT, (-q if (a < 0) != (b < 0) else q) & 0xffffffff)]
        self.builtin('b_divide', [x, y, z], f)

    def i_b_modulo(self, pc, x, y, z, c16):
        # modulo(Integer1, Integer2, ^NewInteger), guard and body:
        # "unifies the remainder with NewInteger" (PIMOS manual,
        # e-builtin.tex line 303).  As the guard here (the remainder
        # has the dividend's sign, PDSS's C %, not established for
        # PIM/m); a zero divisor is the built-in's exception
        # integer_zero_division (as b_divide's, since 2027-01-01)
        def f(a, b):
            a, b = self.need_int(a), self.need_int(b)
            if b == 0:
                raise BuiltinException('built-in exception: modulo by 0', EXC_ZERO_DIVISION)
            r = abs(a) % abs(b)
            return [(INT, (-r if a < 0 else r) & 0xffffffff)]
        self.builtin('b_modulo', [x, y, z], f)

    def i_b_and(self, pc, x, y, z, c16):
        self.builtin('b_and', [x, y, z], lambda a, b: [
            (INT, (self.need_int(a) & self.need_int(b)) & 0xffffffff)])

    def i_b_exclusive_or(self, pc, x, y, z, c16):
        self.builtin('b_exclusive_or', [x, y, z], lambda a, b: [
            (INT, (self.need_int(a) ^ self.need_int(b)) & 0xffffffff)])

    def i_b_or(self, pc, x, y, z, c16):
        self.builtin('b_or', [x, y, z], lambda a, b: [
            (INT, (self.need_int(a) | self.need_int(b)) & 0xffffffff)])

    def i_b_shift_left(self, pc, x, y, z, c16):
        # a count outside 0..31 is the built-in's exception
        # range_overflow at the count, position 2 (VPIM
        # i_ExecuteBodyArith3Arg: _RANGE_OVERFLOW_EXCP, _ONE, 0-origin;
        # excpt_tbl.kl1's range_overflow form with a position, 1-origin
        # as illegal_input's; since 2027-01-01, refused before).  The
        # integer is checked first (need_int), as VPIM's A1
        def f(a, b):
            self.need_int(a)
            n = self.need_int(b)
            if not 0 <= n < 32:
                raise BuiltinException('built-in exception: shift count %d' % n, EXC_RANGE_OVERFLOW, pos=2)
            return [(INT, (self.need_int(a) << n) & 0xffffffff)]
        self.builtin('b_shift_left', [x, y, z], f)

    def i_b_shift_right(self, pc, x, y, z, c16):
        # logical (manual, shift_right: "Logically shifts Integer to
        # the right"); the count as for b_shift_left
        def f(a, b):
            self.need_int(a)
            n = self.need_int(b)
            if not 0 <= n < 32:
                raise BuiltinException('built-in exception: shift count %d' % n, EXC_RANGE_OVERFLOW, pos=2)
            return [(INT, (self.need_int(a) & 0xffffffff) >> n)]
        self.builtin('b_shift_right', [x, y, z], f)

    # strings.  The fourth register of a four-register built-in is the
    # top byte of the following cell (klb_opr.kl1 p(r4,...)).
    def i_change_element_size(self, pc, x, y, z, c16):
        # change_element_size(String, NewElemSize, ^NewString): "the
        # smallest index element occupies the highest order bits";
        # widening pads with zero elements to the boundary (manual).
        # To 8, 16 and 32 bits, from any of 1, 8, 16, 32; a change to
        # 1 bit is refused.
        def f(s, new):
            size, elems = self.need_string(s)
            new = self.need_int(new)
            if new not in (8, 16, 32):
                raise Unimplemented('change_element_size to %d' % new)
            if new > size:
                per = new // size
                elems = list(elems) + [0] * (-len(elems) % per)
                out = []
                for i in range(0, len(elems), per):
                    v = 0
                    for e in elems[i:i + per]:
                        v = v << size | e
                    out.append(v)
            else:
                per = size // new
                out = [(e >> new * (per - 1 - k)) & ((1 << new) - 1)
                       for e in elems for k in range(per)]
            return [self.make_string(new, out)]
        self.builtin('change_element_size', [x, y, z], f)

    # The 16 general string operations (manual, table "General String
    # Operations"), by number: the output for inputs S1 and S2.
    STRING_OPS = [
        lambda a, b: 0,          lambda a, b: a & b,     lambda a, b: ~a & b,
        lambda a, b: b,          lambda a, b: a & ~b,    lambda a, b: a,
        lambda a, b: a ^ b,      lambda a, b: a | b,     lambda a, b: ~(a | b),
        lambda a, b: ~(a ^ b),   lambda a, b: ~a,        lambda a, b: ~a | b,
        lambda a, b: ~b,         lambda a, b: a | ~b,    lambda a, b: ~(a & b),
        lambda a, b: -1]

    def i_string_operation(self, pc, x, y, z, c16):
        # string_operation(Op, Vector, ^NewS1, ^NewS2), what the compiler
        # makes of binary_string_operation(Op, Str1, Pos1, Len, Str2,
        # Pos2, NewS1, NewS2): Vector = {Pos1, Str1, Len, Pos2, Str2}
        # (library/compiler/blt.kl1 specialPredicate).  The operation
        # on Len elements of Str1 from Pos1 and of Str2 from Pos2;
        # NewS1 is Str1 with those elements replaced (a copy here),
        # NewS2 is Str2 (manual).  The vector of three is the unary
        # form, unary_string_operation(Op, Str1, Pos1, Len, NewS1):
        # {Pos1, Str1, Len}, NewS2 a new variable of the compiler's
        # (blt.kl1:937-939); VPIM's f_UnaryStringOpe_Sub
        # (functions/f_reduce_string_ope.psl.c:1206-1229) is the
        # binary one with String1 and Position1 in place of the second
        # string's ("Dummy"), so op(e, e) for each element; NewS2 gets
        # Str1 here (OURS: VPIM's unary built-in has no such output).
        # The vector of four is the shifting form,
        # shifting_string_operation(Op, Str1, Pos1, Len, Pos2, NewS1):
        # {Pos1, Str1, Len, Pos2} (blt.kl1:934-936), both operands in
        # Str1; the elements at Pos2 are read as they were before the
        # operation, the ranges overlapping or not (manual,
        # e-builtin.tex 995-1015: "elements in String1 starting at
        # Position2"; the overlap HELD-SOURCE: VPIM's
        # f_ShiftingStringOpe_Sub goes forward or backward so that a
        # replaced element is not read, f_reduce_string_ope.psl.c 1077;
        # builtin#move_string_elements, a shift, is made of it).  NewS2
        # gets Str1, as in the unary form (OURS).  An
        # element of the vector that is not yet a value is waited for
        # (the manual says the built-in waits; builtin_utility:
        # append_string/2 gives it a new_string whose length is not
        # yet known): the goal of the stub waits on the first such
        # element, as it would on an operand.
        w4 = self.cells[pc + 1][1] >> 24

        def f(op, v):
            op = self.need_int(op)
            if self.vsize(v) not in (3, 4, 5) or not 0 <= op <= 15:
                raise Unimplemented('string_operation %d on %r' % (op, v))
            e = [self.deref(self.mem[self.vbase(v) + i]) for i in range(self.vsize(v))]
            if len(e) == 3:
                e = e + [e[0]]
            if len(e) == 4:
                e = e + [e[1]]
            p1, n, p2 = self.need_int(e[0]), self.need_int(e[2]), self.need_int(e[3])
            size1, s1 = self.need_string(e[1])
            size2, s2 = self.need_string(e[4])
            if size1 != size2 or min(p1, n, p2) < 0 or p1 + n > len(s1) or p2 + n > len(s2):
                raise Unimplemented('built-in exception: string_operation')
            # as the string box does it: the copy, then one word
            # rewritten per element
            fn, mask, per = self.STRING_OPS[op], (1 << size1) - 1, 32 // size1
            new = self.make_string(size1, s1)
            for i in range(n):
                a = new[1] + 1 + (p1 + i) // per
                sh = size1 * (per - 1 - (p1 + i) % per)
                w = self.mem[a][1]
                self.mem[a] = (INT, w & ~(mask << sh) & 0xffffffff
                               | (fn(s1[p1 + i], s2[p2 + i]) & mask) << sh)
            return [new, e[4]]
        self.builtin('string_operation', [x, y, z, w4], f, elements=lambda op, v: (
            self.unbound_elements(v) if self.vsize(v) in (3, 4, 5) else []))
        return pc + 2

    def i_multiply_bignum_word(self, pc, x, y, z, c16):
        # multiply_bignum_by_word(BigX, Y, ^BigZ), 22:B8 r_r_r
        # (assembler/inst_tab.kl1:247; compiler/blt.kl1 the inputs X, Y,
        # the output Z): "The result of multiplying BigX by Y seen as a
        # 32-bit unsigned integer"; a bignum is a 32-bit string read as
        # unsigned, "The MSB is the zeroth element and is zero
        # suppressed" (PIMOS manual e-builtin.tex 703-741).  As VPIM
        # (interpreter/klb_body_blt_bignum.psl.c
        # kblt_b_multiply_bignum_by_word, functions/f_reduce_bignum.psl.c
        # f_Multiply_BIGNUM_By_Word_Sub, structures/str_bignum.psl.c
        # s_Multiply_BIGNUM_By_Word): the empty X is the answer itself;
        # Y = 0 gives the empty string; otherwise the product, one word
        # longer only when the last carry is not 0.  A leading zero word,
        # or BigX not a 32-bit string, or Y not an integer: the
        # built-in's exception (VPIM's too), refused.  The words are
        # written from the least significant up into a new string of
        # zeros (OURS: the Bluespec's order)
        def f(big, w):
            size, elems = self.need_string(big)
            yv = self.need_int(w) & 0xffffffff
            if size != 32 or (elems and elems[0] == 0):
                raise Unimplemented('built-in exception: multiply_bignum_word of %r' % (elems[:2],))
            if not elems:
                return [big]
            v = 0
            for e in elems:
                v = (v << 32) | e
            p = v * yv
            n = 0 if yv == 0 else len(elems) + (1 if p >> (32 * len(elems)) else 0)
            out = self.new_string(n, 32)
            for i in reversed(range(n)):
                self.mem[out[1] + 1 + i] = (INT, (p >> (32 * (n - 1 - i))) & 0xffffffff)
            return [out]
        self.builtin('multiply_bignum_word', [x, y, z], f)

    # The guards bignum_less_than(B1, B2), 23:B6, and
    # bignum_not_less_than(B1, B2), 23:B7, r_r (assembler/inst_tab.kl1:
    # 171-172; compiler/blt.kl1:399-404, both waited for): "32-bit
    # strings ... handled as though they represented unsigned integer
    # values.  The MSB is the zeroth element and is zero suppressed";
    # succeeds if B1 < B2 (B1 >= B2); "Fail: If either ... is anything
    # other than a 32-bit string multiple precision integer" (PIMOS
    # manual, e-builtin.tex 665-697).  As VPIM (klb_guard_blt_bignum.
    # psl.c, str_bignum.psl.c s_IfBignumLessThan, s_CompareBIGNUM): an
    # element size other than 32 or a leading zero word fails either
    # guard; then the longer is the larger, equal lengths compared word
    # by word from element 0, unsigned.  An unbound one is noted and
    # the guard fails (as every two-operand guard here).  2026-11-24,
    # met in pim:go/4 after the login
    def bignum_order(self, x, y):
        a, b = self.g_word(x), self.g_word(y)
        if a is None or b is None:
            return None
        nums = []
        for w in (a, b):
            if w[0] & ~1 != STRG or (self.mem[w[1]][1] >> 24) & 7 != 5:
                return None
            _, e = self.string(w)
            if e and e[0] == 0:
                return None
            nums.append(e)
        ea, eb = nums
        if len(ea) != len(eb):
            return -1 if len(ea) < len(eb) else 1
        return (ea > eb) - (ea < eb)

    def i_bignum_less_than(self, pc, x, y, z, c16):
        o = self.bignum_order(x, y)
        if o is None or o >= 0:
            return self.guard_fail()

    def i_bignum_not_less_than(self, pc, x, y, z, c16):
        o = self.bignum_order(x, y)
        if o is None or o < 0:
            return self.guard_fail()

    def string_order(self, x, y):
        """string_less_than and string_not_less_than's order of the
        strings in r[x], r[y]: -1, 0 or 1; None if the guard fails (an
        unbound argument noted, so the goal suspends, or one that is not
        a string).  The PIMOS manual: "If the bit widths of the elements
        differ, the string with the wider elements is `larger'.
        Otherwise the strings are compared element by element starting
        at the first character. During the comparison, if it is found
        that one string is longer than the other, the longer string is
        `larger'" (e-builtin.tex:813, string comparison; Suspend if
        either is uninstantiated, Fail if either is not a string,
        816-837).  As VPIM computes it (structures/str_string.psl.c
        s_WhichIsLessString, called by f_StringLessThan_Sub,
        functions/f_reduce_string_ope.psl.c:251): the element sizes,
        then the words from the first, compared as unsigned (its
        sign-split compare, :1855-1960), a string whose words run out
        first being the smaller, and two of the same words ordered by
        their element counts.  With the elements packed from the top
        and the pad zero that is the manual's order (R7L, 2026-11-25:
        met in the Listener, the goal typed at its prompt)."""
        a, b = self.g_word(x), self.g_word(y)
        if a is None or b is None:
            return None
        if a[0] & ~1 != STRG or b[0] & ~1 != STRG:
            return None
        da, db = self.mem[a[1]][1], self.mem[b[1]][1]
        ta, tb = (da >> 24) & 7, (db >> 24) & 7
        if ta != tb:
            return -1 if ta < tb else 1
        na, nb = da & 0xffffff, db & 0xffffff
        for i in range(min(na, nb)):
            wa, wb = self.mem[a[1] + 1 + i][1], self.mem[b[1] + 1 + i][1]
            if wa != wb:
                return -1 if wa < wb else 1
        if na != nb:
            return -1 if na < nb else 1
        la, lb = self.string_length(a)[1], self.string_length(b)[1]
        return (la > lb) - (la < lb)

    def i_string_less_than(self, pc, x, y, z, c16):
        # guard string_less_than(S1, S2), 23:FE r_r (inst_tab.kl1:227;
        # blt.kl1:392-394, both inputs waited for, class user)
        o = self.string_order(x, y)
        if o is None or o >= 0:
            return self.guard_fail()

    def i_string_not_less_than(self, pc, x, y, z, c16):
        # guard string_not_less_than(S1, S2), 23:FF r_r (inst_tab.kl1:229;
        # blt.kl1:395-397)
        o = self.string_order(x, y)
        if o is None or o < 0:
            return self.guard_fail()

    def i_add_bignum(self, pc, x, y, z, c16):
        # add_bignum(BigX, BigY, ^BigZ), 22:B6 r_r_r (assembler/
        # inst_tab.kl1:245; compiler/blt.kl1:718-719 the inputs X, Y,
        # the output Z): "Adds BigX and BigY and unifies the result with
        # BigZ" (manual e-builtin.tex 710-717; bignums as
        # multiply_bignum_word's).  As VPIM (klb_body_blt_bignum.psl.c
        # kblt_b_add_bignum, f_reduce_bignum.psl.c f_Add_BIGNUM_Sub,
        # str_bignum.psl.c s_Add_BIGNUM): either not a 32-bit string, or
        # a leading zero word (X checked first), is the exception,
        # refused; X empty gives Y itself, Y empty X itself; otherwise
        # the sum, as long as the longer, one word longer when the last
        # carry is 1.  The words are written from the least significant
        # up into a new string of zeros, the carry word last (OURS: the
        # Bluespec's order).  2026-11-25, met in the shell's `ts`
        def f(bx, by):
            sx, ex = self.need_string(bx)
            sy, ey = self.need_string(by)
            if sx != 32 or sy != 32 or (ex and ex[0] == 0) or (ey and ey[0] == 0):
                raise Unimplemented('built-in exception: add_bignum of %r, %r' % (ex[:2], ey[:2]))
            if not ex:
                return [by]
            if not ey:
                return [bx]
            vx = vy = 0
            for e in ex:
                vx = (vx << 32) | e
            for e in ey:
                vy = (vy << 32) | e
            nl = max(len(ex), len(ey))
            s = vx + vy
            extra = 1 if s >> (32 * nl) else 0
            out = self.new_string(nl + extra, 32)
            for i in reversed(range(nl)):
                self.mem[out[1] + 1 + i + extra] = (INT, (s >> (32 * (nl - 1 - i))) & 0xffffffff)
            if extra:
                self.mem[out[1] + 1] = (INT, 1)
            return [out]
        self.builtin('add_bignum', [x, y, z], f)

    def i_subtract_bignum(self, pc, x, y, z, c16):
        # subtract_bignum(BigX, BigY, ^Borrow, ^BigZ), 22:B7 r4
        # (assembler/inst_tab.kl1:246; compiler/blt.kl1 inputs X, Y,
        # outputs Borrow, Z): "The difference between BigX and BigY is
        # calculated and the absolute value of that result is unified
        # with BigZ.  If the result was non-negative 0, otherwise 1, is
        # unified with Borrow" (manual e-builtin.tex 720-727; bignums as
        # multiply_bignum_word's).  The edges as VPIM's
        # (klb_body_blt_bignum.psl.c kblt_b_subtract_bignum,
        # f_reduce_bignum.psl.c f_Subtract_BIGNUM_Sub, str_bignum.psl.c
        # s_Subtract_BIGNUM): a leading zero word in either (checked X
        # then Y), or either not a 32-bit string, is the exception,
        # refused; Y empty gives X itself and 0; X empty, Y itself and 1;
        # equal, the empty string and 0; otherwise the difference of the
        # larger and the smaller, its leading zero words dropped.  The
        # kept words are written from the least significant up into a
        # new string of zeros (OURS: the Bluespec's order)
        w4 = self.cells[pc + 1][1] >> 24

        def f(bx, by):
            sx, ex = self.need_string(bx)
            sy, ey = self.need_string(by)
            if sx != 32 or sy != 32 or (ex and ex[0] == 0) or (ey and ey[0] == 0):
                raise Unimplemented('built-in exception: subtract_bignum of %r, %r' % (ex[:2], ey[:2]))
            if not ey:
                return [(INT, 0), bx]
            if not ex:
                return [(INT, 1), by]
            vx = vy = 0
            for e in ex:
                vx = (vx << 32) | e
            for e in ey:
                vy = (vy << 32) | e
            if vx == vy:
                return [(INT, 0), self.new_string(0, 32)]
            borrow = 1 if vx < vy else 0
            n = len(ey) if borrow else len(ex)
            d = abs(vx - vy)
            words = [(d >> (32 * (n - 1 - i))) & 0xffffffff for i in range(n)]
            k = next(i for i, w in enumerate(words) if w)
            out = self.new_string(n - k, 32)
            for i in reversed(range(k, n)):
                self.mem[out[1] + 1 + i - k] = (INT, words[i])
            return [(INT, borrow), out]
        self.builtin('subtract_bignum', [x, y, z, w4], f)
        return pc + 2

    # The double-precision integer built-ins, 22:B2..B5 (assembler/
    # inst_tab.kl1:241-244; directions compiler/blt.kl1:706-717), the
    # operands read as 32-bit unsigned: "the lower 32 bits of their sum
    # is unified with Zl and the carry with Zh"; "Y is subtracted from
    # X ... Borrow"; "the upper 32 bits of the product are unified with
    # Zh and the lower 32 bits with Zl"; the 64-bit Xh:Xl divided by Y,
    # quotient Z and remainder Mod, a quotient wider than 32 bits or Y
    # = 0 the exception (PIMOS manual, e-builtin.tex 615-660, where it
    # is spelt devide_extended).  As VPIM (klb_body_blt_bignum.psl.c
    # kblt_b_*_extended): Z of subtract_extended is X - Y modulo 2^32;
    # divide_extended's exception is Xh >= Y, unsigned.  A non-integer
    # is the exception: refused.  2026-11-24, met in pim:go/4 after
    # the login.  Zh (Borrow, Z) is written first
    def i_add_extended(self, pc, x, y, z, c16):
        w4 = self.cells[pc + 1][1] >> 24

        def f(a, b):
            s = (self.need_int(a) & M32) + (self.need_int(b) & M32)
            return [(INT, s >> 32), (INT, s & M32)]
        self.builtin('add_extended', [x, y, z, w4], f)
        return pc + 2

    def i_subtract_extended(self, pc, x, y, z, c16):
        w4 = self.cells[pc + 1][1] >> 24

        def f(a, b):
            a, b = self.need_int(a) & M32, self.need_int(b) & M32
            return [(INT, 1 if a < b else 0), (INT, (a - b) & M32)]
        self.builtin('subtract_extended', [x, y, z, w4], f)
        return pc + 2

    def i_multiply_extended(self, pc, x, y, z, c16):
        w4 = self.cells[pc + 1][1] >> 24

        def f(a, b):
            p = (self.need_int(a) & M32) * (self.need_int(b) & M32)
            return [(INT, p >> 32), (INT, p & M32)]
        self.builtin('multiply_extended', [x, y, z, w4], f)
        return pc + 2

    def i_divide_extended(self, pc, x, y, z, c16):
        w = self.cells[pc + 1][1]

        def f(h, lo, d):
            h, lo, d = self.need_int(h) & M32, self.need_int(lo) & M32, self.need_int(d) & M32
            if d == 0 or h >= d:
                raise Unimplemented('built-in exception: divide_extended %d:%d by %d' % (h, lo, d))
            q, r = divmod(h << 32 | lo, d)
            return [(INT, q), (INT, r)]
        self.builtin('divide_extended', [x, y, z, w >> 24, w >> 16 & 0xff], f)
        return pc + 2

    def i_new_string(self, pc, x, y, z, c16):
        # new_string(^S, Length, ElementSize): r[z] := string of r[x] zeros.
        # Its exceptions (since 2027-01-01, refused before) in VPIM's
        # order (kblt_b_new_string, klb_body_blt_struct.psl.c 803-975):
        # Length not an integer, illegal_input; negative,
        # range_overflow; then ElementSize not an integer,
        # illegal_input; not 1, 8, 16 or 32, range_overflow; each at
        # its own position
        def f(nw, sw):
            n = self.need_int(nw)
            if n < 0:
                raise BuiltinException('new_string(%d, _)' % n, EXC_RANGE_OVERFLOW, word=nw)
            size = self.need_int(sw)
            if size not in (1, 8, 16, 32):
                raise BuiltinException('new_string(%d, %d)' % (n, size), EXC_RANGE_OVERFLOW, word=sw)
            return [self.new_string(n, size)]
        self.builtin('new_string', [x, y, z], f)

    def i_b_string(self, pc, x, y, z, c16):
        # body string(X, ^Size, ^ElementSize, ^NewString): "The size
        # of string X is unified with Size, the element bit width is
        # unified with ElementSize, and X is unified with NewString"
        # (PIMOS manual, e-builtin.tex line 844; directions also in
        # library/compiler/blt.kl1 active_builtin(string(X1,X2,X3,
        # X4))).  Anything but a string is the built-in's exception:
        # refused
        w4 = self.cells[pc + 1][1] >> 24

        def f(s):
            size, elems = self.need_string(s)
            return [(INT, len(elems)), (INT, size), s]
        self.builtin('b_string', [x, y, z, w4], f)
        return pc + 2

    def i_b_string_element(self, pc, x, y, z, c16):
        # string_element(S, I, ^E, ^S1): r[z] := element, r[w] := the string.
        # Its exceptions (since 2027-01-01, refused before) in VPIM's
        # order (kblt_b_string_element, klb_body_blt_struct.psl.c
        # 975-1090): S not a string, illegal_input at 1; I not an
        # integer, illegal_input at 2; outside S, out_of_bounds at 2
        w4 = self.cells[pc + 1][1] >> 24

        def f(s, iw):
            self.need_string(s)
            i = self.need_int(iw)
            if self.string_element(s, i) is None:
                raise BuiltinException('built-in exception: string index %d' % i,
                                       EXC_OUT_OF_BOUNDS, pos=2)
            return [self.element(s, i), s]
        self.builtin('b_string_element', [x, y, z, w4], f)
        return pc + 2

    def i_search_character(self, pc, x, y, z, c16):
        # search_character(String, Start, End, CharacterCode, ^Position,
        # ^NewString), 22:D9 r6 (assembler/inst_tab.kl1:321): the first
        # element equal to CharacterCode from Start to End, End
        # included, searching from the rear when End < Start; -1 if
        # none; NewString is String (PIMOS manual, e-builtin.tex
        # 928-942; VPIM kblt_b_search_character, the same, operands
        # A1..A6 in that order).  Start or End outside the string, or a
        # code too wide for its elements (negative only for 32-bit
        # strings), is the built-in's exception: refused
        w = self.cells[pc + 1][1]
        ops = [x, y, z, w >> 24, w >> 16 & 0xff, w >> 8 & 0xff]

        def f(s, a, b, c):
            size, elems = self.need_string(s)
            a, b, c = self.need_int(a), self.need_int(b), self.need_int(c)
            if not (0 <= a < len(elems) and 0 <= b < len(elems)):
                raise Unimplemented('built-in exception: search_character range')
            if size == 32:
                c &= 0xffffffff
            elif not 0 <= c < 1 << size:
                raise Unimplemented('built-in exception: search_character code')
            step = 1 if b >= a else -1
            for i in range(a, b + step, step):
                if elems[i] == c:
                    return [(INT, i), s]
            return [(INT, 0xffffffff), s]
        self.builtin('search_character', ops, f)
        return pc + 2

    # The merger (2026-12-01: the firmware's, owner decision "Replace";
    # ref/pu/readme/u3e.md "The merger replacement").  merge(In, ^Out)
    # "creates a built-in constant time merger" (manual); the compiler
    # makes it merge(Out, ^In): the first operand is the output stream as
    # given, the second receives the input (library/compiler/blt.kl1
    # active_builtin(merge(X1,X2))).  As the held KL1 microcode does it
    # (merge 3e54-3e7x, the tenth step; the unify-time arms read on the
    # firmware by ref/pu/u3e_merger.py's probes), the input is a cell of
    # its own tag, {MGHOK, R}, and R a five-cell merger record
    #   R + 0  the output (A[x] as given)
    #   R + 1  {GOAL, n}, the number of inputs
    #   R + 2  {FPREC, the foster parent}: here the current shoen's record (0 the root)
    #   R + 3  {MOD, m}, R + 4 {INT, pc - m}: the merge instruction's module and offset
    # The merger acts when its input cell is unified (bind -> merger_bind),
    # inside that unification.  The firmware takes R off its size-5 free
    # list and the input cell off R19, and gives them back when the merger
    # closes; this model has no free lists (heap cells, never reused, OURS).
    # The output is written as given, A[x], unchecked (the firmware's
    # writes, the tenth step): what it is matters when the merger writes
    # to it (merger_output: a variable, one waited on, or another merger's
    # input; a bound one is not decoded).
    def i_merge(self, pc, x, y, z, c16):
        mod = self.code_module(self.load + pc)
        if mod is None:
            raise Unimplemented('merge at %x: no module before it' % (self.load + pc))
        rec = self.alloc(MERGER_SIZE)
        self.mem[rec] = self.reg[x]
        self.mem[rec + 1] = (GOAL, 1)
        self.mem[rec + 2] = (FPREC, self.shoen)
        self.mem[rec + 3] = (MOD, mod)
        self.mem[rec + 4] = (INT, self.load + pc - mod)
        if self.deadlocks:
            self.dl_known('merger_known', rec)
        c = self.alloc(1)
        self.mem[c] = (MGHOK, rec)
        self.reg[y] = (REF, c)
        self.counted()          # R16 + 1 (PDSS number_of_children++)

    def code_module(self, a):
        """The module of the instruction at a: back to its predicate
        head, the module's CDESC its offset before it (builtin_exception's
        walk).  None if there is none."""
        h = a
        while self.mem.get(h, (0, 0))[0] != PREDH and h > a - 0x100000:
            h -= 1
        m = h - (self.mem.get(h, (0, 0))[1] & 0xffffff)
        if self.mem.get(h, (0, 0))[0] != PREDH or self.mem.get(m, (0, 0))[0] != CDESC:
            return None
        return m

    def merger_bind(self, strm, w):
        """The merger input cell strm[1] ({MGHOK, R}) unified with w: what
        the firmware's get_value does from 0842 / 0844 / 0848 (the input's
        tag dispatch) through 3c42 .. 3dxx (u3e_merger.py's probes, each
        named below).  strm's MRB is the MRB of the path that reached the
        cell.  Cases the firmware was not read on are refused (loud)."""
        c = strm[1]
        rec = self.mem[c][1]
        v = self.deref(w)
        if self.unbound(v):
            cell = self.mem[v[1]]
            if v[1] == c:
                return                              # 'self': nothing written
            if cell[0] == UNDF:
                # 'var': the variable := {REF, the input cell}, the input untouched
                self.mem[v[1]] = (REF | (v[0] | strm[0]) & 1, c)
                return
            if cell[0] & ~1 == HOOK:
                self.merger_wait(v, strm)
                return
            self.merger_merger(strm, v)
            return
        self.merger_parent_check(rec)
        if strm[0] & 1:
            # 'strmx*' (3e35-3e40): the old cell := the value MRB on, a new
            # input cell; the value goes on as reached through a REFx
            v = (v[0] | 1, v[1]) if v[0] < 0x20 else v    # an atom too (the firmware's ATOMx)
            self.mem[c] = v
            c = self.alloc(1)
            self.mem[c] = (MGHOK, rec)
        while True:
            t = v[0] & ~1
            if t == LIST:
                v = self.merger_message(c, rec, v)
                if v is None:
                    return
                continue
            if (t, v[1]) == NIL or t == VECT0:          # {} with either MRB
                self.merger_close_input(rec)        # 'nil', 'vect0', 'tail_nil'
                return
            n = self.vsize(v)
            if n is not None:
                self.merger_vector(rec, v, n)
                return
            raise Unimplemented('merger input bound to %r: illegal_merger_input, the'
                                ' firmware\'s exception path not decoded' % (v,))

    def merger_wait(self, var, strm):
        """The merger input strm unified with the variable var goals wait
        on (IFS No.11 QUIXOTE's streams, 2026-12-27): a unifier goal of
        the two is hooked on var, and so runs when var is bound.
        HELD-SOURCE (VPIM functions/f_reduce_merger_unify.psl.c
        f_Unify_MGHOK_HookGrp_Sub, f_reduce_active_unify.psl.c
        f_HookUnifier_Sub, f_MakeUnifier_Sub): with the input's MRB
        on, its cell becomes a REFx to var and a new input cell is the
        goal's argument; with it off VPIM uses the cell itself.  Here the
        first always (OURS, ExReps, IFS No.6: this machine's MRB is no
        proof that no other goal holds the cell).  The goal is
        the current foster parent's.  PIM/m's own firmware is not read
        here.  VPIM reports a perpetual suspension when both paths and
        the hook are MRB off; this model's HOOK cell has no MRB of its
        own, so that is left to the collector's detection (OURS)"""
        c = strm[1]
        rec = self.mem[c][1]
        self.mem[c] = (REF | 1, var[1])
        c = self.alloc(1)
        self.mem[c] = (MGHOK, rec)
        # the variable's path marked MRB on: other goals read it (they wait
        # on it), so the merger must copy the conses it is given, not reuse
        # them (IFS No.42 dulcinea, 2026-12-26; VPIM passes the path's own
        # MRB; always on is OURS, the safe side)
        self.argv[1], self.argv[2] = marked(var), (REF, c)
        g = self.record(SUSPENDED, self.stubs['$merger_unify']['addr'], self.argv[1:3])
        self.nsusp += 1
        self.hook(g, var[1])

    def merger_merger(self, a, b):
        """Two merger inputs unified (2026-12-27): both mergers move to new
        input cells and a unifier goal for each waits on the variable the
        two become, so that each is given what it is bound to.
        HELD-SOURCE: VPIM f_reduce_merger_unify.psl.c
        f_Unify_MGHOK_MGHOK_Sub, f_Unify_MGHOKo_MGHOKx,
        f_Unify_MGHOKx_MGHOKx (the path from the higher address to the
        lower).  Both reached MRB off, VPIM reports a merger deadlock of
        the two: refused here (dl_unify raises it where detection is on)"""
        if a[1] == b[1]:
            return
        if not (a[0] | b[0]) & 1:
            raise Unimplemented('two merger inputs unified, both MRB off: a deadlock')
        if a[0] & b[0] & 1:
            low, high = sorted((a, b), key=lambda r: r[1])
            other = self.mem[high[1]]
            self.mem[high[1]] = (REF | 1, low[1])
            c = self.alloc(1)
            self.mem[c] = other
            keep = (REF, c)
        else:
            low, keep = (a, b) if a[0] & 1 else (b, a)
        c = self.alloc(1)
        self.mem[c] = self.mem[low[1]]
        self.mem[low[1]] = (UNDF, 0)
        self.merger_wait(low, keep)
        self.merger_wait(low, (REF, c))

    def merger_parent_check(self, rec):
        """3cff / 3d00: the record's foster parent is the current one, or
        3de7: [p + 1]'s low 16 bits are 0 and the arm goes on
        ('parent_ok').  Here p is a shoen record; 'running' is taken for
        that field 0 (INFERENCE: PDSS IsParentAborted, unify.c 232); any
        other shoen status is the path not decoded ('parent_set')."""
        p = self.mem[rec + 2][1]
        if p == self.shoen or not p:
            return
        if self.mem[p + SH_STATUS][1] != STARTED:
            raise Unimplemented('merger whose foster parent %x is not running (status %d):'
                                ' not decoded' % (p, self.mem[p + SH_STATUS][1]))

    def merger_message(self, c, rec, v):
        """One message: the list v bound to the input cell c.  Returns the
        input's tail when it is bound (the firmware's loop 3d65 -> 3c43,
        'tail_list', 'tail_nil', 'tail_vect2'), else None (done)."""
        if v[0] & 1 or self.mem[v[1] + 1][0] & ~1 in (UNDF, HOOK):
            # 'listx' (3c04 -> 3d8b-3d97): a new cons; the car cell and the
            # old cdr cell marked in place (their pointers; a variable held
            # in the cell itself is left, OURS: the firmware has none there).
            # A list MRB off whose cdr cell holds the variable itself
            # (pimm.py's in-cons variable, which the firmware never has:
            # probe cdr_undf) is copied too: its cons cannot become the
            # output's, the variable stays the input's tail (OURS, pimm.py's
            # representation; met in ref_scsi)
            cons = v[1]
            car = self.taken(cons, mark=True)       # a variable in the cell: {REFx, the cell}
            if self.mem[cons + 1][0] & ~1 not in self.VAR_TAGS:
                self.mem[cons + 1] = marked(self.mem[cons + 1])
            new = self.alloc(2)
            self.mem[new] = car
            var = self.new_var()
            self.mem[new + 1] = var
            tail_at, out_cons = cons + 1, new
        else:
            # 'reuse' (3d01-3d0c): the cons is the output's
            cons = v[1]
            tail = self.mem[cons + 1]
            var = self.new_var()
            self.mem[cons + 1] = var
            tail_at, out_cons = None, cons
        old = self.mem[rec]
        self.mem[rec] = var
        self.merger_output(old, (LIST, out_cons))
        # the input's tail (3d87-3d89, then 3c43 again)
        if tail_at is not None:
            tw = self.mem[tail_at]
            marked_path = True
        else:
            tw = tail
            marked_path = False
        if tw[0] == UNDF or tw[0] & ~1 == HOOK:
            # a variable held in the cdr cell itself (pimm.py's in-cons
            # variable; the firmware's cons holds a REF to one: probes
            # 'cdr_undf*' show it has no such case): that cell is the tail
            # variable (OURS)
            tref = (REF | 1, tail_at)
        else:
            tref = self.deref(marked(tw) if marked_path else tw)
        if self.unbound(tref):
            cell = self.mem[tref[1]]
            if cell[0] != UNDF:
                return self.merger_tail_other(tref, c, cell)
            self.mem[tref[1]] = (REF | tref[0] & 1, c)
            return None
        # a bound tail goes back to the dispatch (3d89 -> 3c43) as an input
        # value would: a list another message ('tail_list'), [] or {} the
        # close ('tail_nil'), a vector the vector arm ('tail_vect2', met by
        # PIMOS after the link: the count + n - 1 and a goal per element,
        # as 'vect2'), anything else illegal_merger_input (loud)
        return tref

    def merger_tail_other(self, tref, c, cell):
        """merger_message's unbound tail tref (input cell c) when it is not
        a plain variable: refused here (one machine); pimm_pe.PE takes an
        external cell (S0, 2026-12-10).  One goals wait on: merger_wait
        (VPIM's dispatch is the same for a tail).  Returns None (done)."""
        if cell[0] & ~1 == HOOK:
            self.merger_wait(tref, (REF, c))
            return None
        if cell[0] == MGHOK:
            self.merger_merger((REF, c), tref)
            return None
        raise Unimplemented('merger: the input\'s tail %r is not a plain variable: not'
                            ' read on the firmware' % (cell,))

    def merger_output(self, out, w):
        """Bind the merger's output (the record's old word 0) to w: an
        unbound one is written, one waited on wakes its goals ('out_hook'),
        another merger's input takes it as an input ('nil_out_input' for
        []; a list there is 'out_input', a goal, below).  A bound output
        ('out_bound', not decoded): VPIM's, a goal that unifies the two
        (HELD-SOURCE f_reduce_merger_unify.psl.c f_Unify_MGHOK_NIL_Sub
        and f_Unify_MGHOK_LIST_Sub, `default: f_UnifyRetryByDcode_Sub`,
        and f_UnifyRetryMergerOutputInOtherFP), in the current shoen
        (2026-12-26, met by dulcinea; the PIM/m firmware the same:
        INFERENCE).  [] on an output that is [] needs no goal (QUIXOTE's
        `shutdown`, 2026-12-27)."""
        o = self.deref(out)
        if not self.unbound(o):
            if o[0] & ~1 == ATOM and (o[0] & ~1, o[1]) == (w[0] & ~1, w[1]):
                return
            self.merger_goal(self.shoen, o, w)
            return
        if self.mem[o[1]][0] == MGHOK and w[0] & ~1 == LIST:
            # 'out_input': the vector arm's goal, ({LIST, cons}, {REF, input})
            self.merger_goal(self.mem[self.mem[o[1]][1] + 2][1], w, (REF, o[1]))
            return
        self.bind(o, w)

    def merger_close_input(self, rec):
        """[] on an input ('nil', 'nil_count2'): one input less; at 0 the
        output is closed with [] and the merger ends: one less on its
        foster parent's count (R16 - 1, PDSS terminate_merger).  The
        firmware frees the input cell (and at 0 the record); not here."""
        n = self.mem[rec + 1][1] - 1
        if n:
            self.mem[rec + 1] = (GOAL, n)
            return
        self.merger_output(self.mem[rec], NIL)
        self.ended(self.mem[rec + 2][1], 0)

    def merger_vector(self, rec, v, n):
        """A vector of n bound to an input ('vect2'): count + n - 1, then
        from the last element to the first a new input cell and a goal
        (3da3-3db1, 3d6a-3d73): its arguments {REF, the element's cell}
        and {REF, the new input cell}, its code the firmware's {COD, 210}
        (3d6d's immediate), which no held source gives: here the stub
        $merger_unify (get_value 0, 1; proceed: PDSS dc_unify's active
        unification, OURS code).  The firmware's enqueue (4d1a, the goal's
        priority word ffffffff) is NOT decoded past 4d25: here each goal
        goes on the ready queue as made (OURS)."""
        self.mem[rec + 1] = (GOAL, self.mem[rec + 1][1] + n - 1)
        base = self.vbase(v)
        p = self.mem[rec + 2][1]
        for i in range(n - 1, -1, -1):
            if v[0] & 1:
                # the vector MRB on ('listx_tail_vect2', under pu.py's
                # long_em1_free_w at 3da2): the element cell marked in
                # place (a pointer; a variable in the cell left, as the
                # copying arm's car), the goal's a1 a REFx.  Read on the
                # last element only (the probe stops at 4d25); each
                # element the same: INFERENCE (the same loop).  A
                # variable IN the element cell (the IPL's marked vectors
                # hold 35 of 38 so): the firmware makes the element cell
                # a REFx to the merger's input cell and a1 that REFx
                # (probe 'vect2x_cellvar', first goal only; the input
                # cell's later use, past 4d25, not decoded).  Here the
                # variable stays in the element cell, a1 a REFx to it:
                # OURS, the same binding once the goal runs (the element
                # ends bound to the new input), a different layout
                e = self.mem[base + i]
                if e[0] & ~1 not in self.VAR_TAGS and marked(e) != e:   # written only if it changes
                    self.mem[base + i] = marked(e)
            c = self.alloc(1)
            self.mem[c] = (MGHOK, rec)
            self.merger_goal(p, (REF | v[0] & 1, base + i), (REF, c))

    def merger_goal(self, p, a1, a2):
        """A READY goal of $merger_unify(a1, a2) of the foster parent p
        (counted there: R16 + 1), made through the argument registers."""
        sh = self.shoen
        self.shoen = p
        try:
            self.argv[1], self.argv[2] = a1, a2
            self.record(READY, self.stubs['$merger_unify']['addr'], self.argv[1:3])
        finally:
            self.shoen = sh

    def i_unify_step(self, pc, x, y, z, c16):
        """Ours, only at its stub: element r[z] of the structures r[x]
        and r[y] is unified, r[z] goes up by one and the instruction is
        taken again; at the size it is passed.  An element is taken
        with its MRB on if its structure's is (PDSS
        dc_unify_vector_vector2: "Dereference(vp1+i); if(mrb1 ==
        MRBON) SetMrbof(vp1+i, MRBON)"), else as it is.  PDSS does all
        the elements in one reduction and frees a structure whose MRB
        is off; here nothing is freed."""
        if pc != self.stubs['$unify_step']['addr']:
            raise Unimplemented('unify_step at %d' % pc)
        a, b, i = self.reg[x], self.reg[y], self.reg[z][1]
        if a[0] & ~1 == VECT0 + 14:
            # vectors of seven or more: the sizes, compared at every
            # step, and the elements from the descriptors
            n = self.vsize(a)
            if self.vsize(b) != n:
                raise unify_fail('unify of vectors of %d and %d' % (n, self.vsize(b)), a, b)
            ba, bb = self.vbase(a), self.vbase(b)
        else:
            n = 2 if a[0] & ~1 == LIST else (a[0] & ~1) - VECT0 >> 1
            ba, bb = a[1], b[1]
        if i == n:
            return None
        ea = self.taken(ba + i, single=not a[0] & 1)
        eb = self.taken(bb + i, single=not b[0] & 1)
        self.reg[z] = (INT, i + 1)
        self.unify(ea, eb)
        return pc

    def i_new_instruction(self, pc, x, y, z, c16):
        # new_instruction(Tag, Value, ^Cell): the cell with that tag
        # and value, tag_and_value's inverse (library/unloader
        # decoder.kl1 decode_atomic, encoder.kl1 decode_pred_hash_key).
        # Tags of references and pointers are refused: only atomic
        # cells (0..3) and tags from 20h (instructions, descriptors)
        def f(t, v):
            t = self.need_int(t)
            if not (0 <= t <= 3 or 0x20 <= t <= 0xff):
                raise Unimplemented('new_instruction with tag %x' % t)
            return [(t, self.need_int(v) & 0xffffffff)]
        self.builtin('new_instruction', [x, y, z], f)

    def i_new_module(self, pc, x, y, z, c16):
        # new_module(Vector, ^Module): the vector becomes a module
        # object.  library/loader/loader.kl1: "First Element is for
        # CDESC created by new_module", and its caller puts
        # 06000000h \/ (size - 1) there.  The result has the shape of
        # every module of the IPL image: {MOD, a} -> {CDESC, 06 << 24 |
        # n}, then the n other elements as they are (module_element
        # counts from the cell after the descriptor,
        # library/unloader/encoder.kl1).  Whether the machine converts
        # in place is not known; this model copies, as everywhere.
        # An element may be a reference to a variable: the loader puts
        # one where another module will be (loader.kl1 encode_gc_area,
        # "set_vector_element(ModVec1,P1,_,Module,ModVec2)"), which is
        # the {REF} of TM-662's predicate descriptor; it is copied as
        # it is.  Refused: an element 0 that is not that integer, and
        # an unbound cell in the vector itself.
        def f(v):
            n = self.vsize(v)
            if not n:
                raise Unimplemented('new_module of %r' % (v,))
            base = self.vbase(v)
            e0 = self.mem[base]
            if e0[0] & ~1 != INT or e0[1] != (6 << 24 | n - 1):
                raise Unimplemented('new_module: element 0 is %r' % (e0,))
            a = self.alloc(n)
            self.mem[a] = (CDESC, e0[1])
            for i in range(1, n):
                c = self.mem[base + i]
                if c[0] & ~1 in self.VAR_TAGS:
                    raise Unimplemented('new_module: element %d is unbound in place' % i)
                self.mem[a + i] = c
            return [(MOD, a)]
        self.builtin('new_module', [x, y], f)

    def i_predicate_to_code(self, pc, x, y, z, c16):
        # predicate_to_code(Module, Name, Arity, ^Code), 22:F3, r4.
        # "Unifies a code denoting module Module, predicate name Name
        # and argument count Arity with Code.  If a corresponding
        # predicate is absent in the module ... unifies a 3-element
        # vector {Module, Name, Arity}" (PIMOS manual, e-builtin.tex
        # predicate_to_code; PDSS takes an atom for the module and
        # gives [], which is not this machine).  Module is a module
        # object; anything else is the built-in's exception: refused.
        # The predicate is found in the module's entry table as an
        # external call finds it; its key is arity << 24 | (atom +
        # arity) (library/kbn/kbnatom.kl1; an ATOM cell, as the table
        # holds it).  The code object is {COD, the address of the
        # predicate's first instruction}.  That target is ASSUMED for
        # PIM/m: it agrees with code_to_predicate's "contents of <Code
        # address - 3>" (manual) and with the image header's start
        # address, two cells after a predicate head.
        w4 = self.cells[pc + 1][1] >> 24

        # Since 2027-01-01 the exceptions are reported (Machine.
        # builtin_raise): Module not a module, illegal_input at 1; Name
        # not an atom, at 2; Arity not an integer, at 3; outside 0..255,
        # range_overflow at 3 (the checks' order and the last kind
        # INFERENCE: the manual names no order, VPIM's kblt_b_predicate_
        # to_code is another form; met in the B3 PDSS tests b_code,
        # b_code_s, b_code_e, which give an atom, PDSS's form)
        def f(mod, name, arity):
            if mod[0] != MOD:
                raise BuiltinException('built-in exception: predicate_to_code(%r, %r, %r)'
                                       % (mod, name, arity), EXC_ILLEGAL_INPUT, pos=1)
            if name[0] & ~1 != ATOM:
                raise BuiltinException('built-in exception: predicate_to_code(%r, %r, %r)'
                                       % (mod, name, arity), EXC_ILLEGAL_INPUT, pos=2)
            n = self.need_int(arity)
            if not 0 <= n <= 255:
                raise BuiltinException('built-in exception: predicate_to_code(%r, %r, %r)'
                                       % (mod, name, arity), EXC_RANGE_OVERFLOW, pos=3)
            key = (ATOM, n << 24 | (name[1] + n) & 0xffffff)
            code = self.entry(mod[1], key)
            if code is not None:
                return [(COD, code)]
            w, a = self.vnew(3)
            self.mem[a], self.mem[a + 1], self.mem[a + 2] = mod, name, arity
            return [w]
        self.builtin('predicate_to_code', [x, y, z, w4], f)
        return pc + 2

    def i_apply(self, pc, x, y, z, c16):
        # apply(Code, Args), 22:F1.  "Calls a predicate corresponding
        # to Code with argument environment Args.  Suspend: Code or
        # Args uninstantiated.  Exception: Code other than a code, Args
        # other than a vector, the number of arguments to Code and the
        # number of elements in Args do not agree" (PIMOS manual,
        # e-builtin.tex apply).  A new ready goal of the code, as PDSS
        # makes one (emulator/blt_system.c blt_b_apply: a goal record,
        # each element dereferenced and its MRB set if the vector's
        # is, enqueue).  The arguments go through the argument
        # registers, as for enqueue_goal.  The exceptions are refused;
        # so is a vector of seven or more (its size is in memory).  The
        # empty vector makes a goal of no argument (2026-11-24: met in
        # pim:go/4 with the device).
        # A vector of 7 to 31 elements (16 until 2026-12-27: QUIXOTE, IFS
        # No.11, applies a predicate of 20; 2026-11-24, met in pim:go/4
        # after the login): its elements from the descriptor's first,
        # every one into an argument register, as enqueue_goal's
        # spread leaves a goal of more than 11 (OURS).  Up to 31, the
        # registers a goal can fill, since 2026-12-27 (16 before): cbcdss's
        # coordinator applies a predicate of 22 arguments (adamain.kl1
        # adact/22, by inference.kl1 call_user_func1/2)
        def f(code, args):
            n = self.vsize(args)
            head = self.mem[code[1] - 2] if code[0] == COD else None
            if head is None or head[0] != PREDH or n is None or n > 31 or n != head[1] >> 24:
                raise Unimplemented('built-in exception: apply(%r, %r)' % (code, args))
            base = self.vbase(args) if n else 0
            for i in range(n):
                self.argv[i + 1] = self.taken(base + i, single=not args[0] & 1)
            self.record(READY, code[1] - self.load, self.argv[1:n + 1])
            return []
        self.builtin('apply', [x, y], f)

    def i_create_shoen(self, pc, x, y, z, c16):
        # create_shoen(MinPrio, MaxPrio, ExcepMask, Code, Argv, ^Report,
        # ^Shoen), 22:E0, r7: two cells, the last four registers in the
        # second (PIMOS library/assembler/inst_tab.kl1:332-362,
        # klb_opr.kl1:144-154; directions library/compiler/blt.kl1:
        # 567-569; meanings kernel/builtin/shoen.kl1:40-48).  All that
        # is PIM/m-sourced, and so is that the outputs may be the input
        # registers: the image's shoen:execute/4 (cell 15553) has
        # 22:e0040506, 00:00010001, Code and Report both r0, Argv and
        # Shoen both r1, so every input is read before an output is
        # written.  The PIMOS manual does not document the built-in.
        #
        # What it DOES is not PIM/m-sourced:
        #  - MinPrio, MaxPrio and ExcepMask are waited for, must be
        #    integers (or two 2-vectors, shoen:execute1/7's, below) and
        #    are then DROPPED: no priorities and no exceptions here
        #    (OURS, as enqueue_goal_with_priority drops its priority);
        #  - a shoen record (OURS, asm/pimm_layout.py): dormant, count
        #    1, its parent the current shoen, which counts it as one
        #    (carried over from PDSS, emulator/shoen.c:123-178: "prec->
        #    number_of_children = 1; ... prec->parent = parent;
        #    number_of_children++");
        #  - Report is a fresh variable, the handle {SHREC, the record}
        #    (OURS);
        #  - ONE goal, apply(Code, Argv), of the new shoen, its code
        #    apply's stub (PDSS: "grec->code = (OBJ *)dc_apply;
        #    grec->argn = 2"), its arguments through the argument
        #    registers.  It is PARKED: suspended, on no queue and on no
        #    variable, until start_shoen (PDSS hooks the goals of a
        #    shoen that is not ready on the shoen, goal.c:310-334; the
        #    PIMOS manual has a shoen dormant until `start`,
        #    e-shoen.tex:117-262).  Code and Argv are not waited for:
        #    apply waits itself.
        # No resource is counted and resource_low (6) is NEVER reported
        # (OURS.  VPIM reports it for a shoen with no limit left, and
        # the callers of execute/4 grant resource only when they get
        # it, so the machine probably did report it).
        r7 = self.cells[pc + 1][1]
        regs = [x, y, z, r7 >> 24, r7 >> 16 & 255, r7 >> 8 & 255, r7 & 255]

        # The distributed form (2026-11-24, met in pim:go/4 after the
        # login): shoen:execute1/7 passes {MinPrio, MaxPrio} and
        # {MinNode, NumNode} in place of MinPrio and MaxPrio
        # (kernel/builtin/shoen.kl1 execute/9, execute1/7).  Two
        # 2-vectors there are accepted and dropped as the integers are,
        # their elements not read (OURS: one node, no priorities)
        def f(lo, hi, mask, _code, _argv):
            two = self.vsize(lo) == 2 and self.vsize(hi) == 2
            for w in (mask,) if two else (lo, hi, mask):
                if w[0] & ~1 != INT:
                    raise Unimplemented('create_shoen(%r, %r, %r, ..)' % (lo, hi, mask))
            self.argv[1] = self.reg[regs[3]]          # as they are
            self.argv[2] = self.reg[regs[4]]
            sh = self.alloc(SH_SIZE)
            self.mem[sh + SH_COUNT] = (INT, 1)
            self.mem[sh + SH_STATUS] = (INT, DORMANT)
            self.mem[sh + SH_PARENT] = (INT, self.shoen)
            var = self.new_var()
            self.mem[sh + SH_REPORT] = var
            if self.prio is not None:
                # a PE's (pimm_pe.py "The scheduler", row 9; VPIM
                # f_CreateShoenByKind_Sub): the range kept, the initial
                # goal queued now at the shoen's maximum, parked by
                # taken_check while the shoen is dormant
                self.shoen_created(sh, lo, hi, two)
                self.record(READY, self.stubs['apply']['addr'], self.argv[1:3], shoen=sh)
                self.mem[sh + SH_GOAL] = (INT, 0)
            else:
                g = self.record(SUSPENDED, self.stubs['apply']['addr'], self.argv[1:3], shoen=sh)
                self.mem[sh + SH_GOAL] = (INT, g)
            self.mem[sh + SH_REDUCTIONS] = (INT, 0)
            self.mem[sh + SH_REMOVE] = (INT, 0)
            self.mem[sh + SH_MASK] = (INT, mask[1])   # stage 3: kept, for exceptions
            self.mem[sh + SH_RSC_HI] = (INT, 0)       # R7L: no resource yet,
            self.mem[sh + SH_RSC_LO] = (INT, 0)       # reports allowed
            self.mem[sh + SH_RSC_FLAGS] = (INT, 0)
            self.counted()                # the child is one of its parent's
            if self.prio is None:
                self.nsusp += 1
            return [var, (SHREC, sh)]
        self.builtin('create_shoen', regs, f, nowait=(3, 4))
        return pc + 2

    def i_start_shoen(self, pc, x, y, z, c16):
        # start_shoen(Shoen, ^NewShoen), 22:E1, r_r (inst_tab.kl1,
        # blt.kl1:537-601: PIM/m-sourced; the image's control/2, cell
        # 15755, has start_shoen 1,1).  A dormant shoen: 8 (started) is
        # reported FIRST, then the status changes (VPIM functions/
        # f_shoen_control.psl.c:324-330 reports before it changes the
        # state: carried over, not PIM/m-sourced), and the parked goal
        # goes on the ready queue as a woken goal does.  NewShoen is
        # the same handle (OURS).  A shoen that is not dormant
        # (started twice, or terminated) is refused, as is anything
        # but a handle.
        #
        # Stage 3: a STOPPED shoen is started again the same way ("This
        # message is also used to restart the execution suspended by the
        # stop message", manual e-shoen.tex:139: PIM/m-sourced): every
        # goal on its parked list (asm/pimm_layout.py) is released, in
        # the list's order, then the list is emptied (SH_GOAL := 0).
        def f(h):
            if h[0] != SHREC:
                raise Unimplemented('start_shoen(%r)' % (h,))
            sh = h[1]
            if self.mem[sh + SH_STATUS][1] not in (DORMANT, STOPPED):
                raise Unimplemented('start_shoen of a shoen that is not dormant or stopped')
            self.report(sh, REPORT_STARTED)
            self.mem[sh + SH_STATUS] = (INT, STARTED)
            self.release(sh)
            return [h]
        self.builtin('start_shoen', [x, y], f)

    def release(self, sh):
        """Every goal on shoen sh's parked list goes on the ready queue
        as a woken goal does, in the list's order, then the list is
        emptied (SH_GOAL := 0): start_shoen's, and add_shoen_resource's
        (R7L)."""
        g = self.mem[sh + SH_GOAL][1]
        while g:
            nxt = self.mem[g + G_LINK][1]
            st = self.mem[g + G_STATUS][1]
            self.event('W %d' % (g - self.load))
            self.mem[g + G_STATUS] = (INT, st & ~3 | READY)
            self.mem[g + G_LINK] = (INT, self.rq)
            self.rq = g
            self.nsusp -= 1
            g = nxt
        self.mem[sh + SH_GOAL] = (INT, 0)

    def i_stop_shoen(self, pc, x, y, z, c16):
        # stop_shoen(Shoen, ^NewShoen), 22:E2, r_r (inst_tab.kl1:334,
        # blt.kl1: PIM/m-sourced; the image's control/2 for `stop`).
        # "Suspends a shoen execution", acknowledged by `stopped`, 11
        # (manual e-shoen.tex:143-150, 254-262; pimos.vmac).  11 is
        # reported first, then a STARTED shoen becomes STOPPED; on any
        # other (dormant, stopped, terminated) only 11 (VPIM
        # f_shoen_control.psl.c:392-450 f_StopShoen_Sub, carried over;
        # VPIM's dormant shoen is itself "stopped by control").  A
        # stopped shoen's goals are parked as they are taken from the
        # ready queue (taken_check); the goal running is not stopped
        # (the manual's caution: "even if a stopped message has been
        # reported, it cannot be inferred that the shoen internal
        # processing has already been suspended").  NewShoen is the
        # same handle (OURS).  Refused: anything but a handle; a removed
        # shoen (its report stream is closed).
        def f(h):
            if h[0] != SHREC:
                raise Unimplemented('stop_shoen(%r)' % (h,))
            sh = h[1]
            self.report(sh, REPORT_STOPPED)
            if self.mem[sh + SH_STATUS][1] == STARTED:
                self.mem[sh + SH_STATUS] = (INT, STOPPED)
            return [h]
        self.builtin('stop_shoen', [x, y], f)

    def i_abort_shoen(self, pc, x, y, z, c16):
        # abort_shoen(Shoen, ^NewShoen), 22:E3, r_r (inst_tab.kl1:335,
        # blt.kl1: PIM/m-sourced; the image's control/2 for `abort`).
        # "Aborts a shoen execution ... execution cannot be restarted
        # later", acknowledged by `aborted`, 1; `terminated` comes after
        # it, and whether `aborted` is ahead of it tells a forced end
        # from a normal one (manual e-shoen.tex:152-158, 212-218:
        # PIM/m-sourced).  1 is reported first (VPIM f_AbortShoen_Sub,
        # carried over); then a shoen not yet terminated terminates AT
        # ONCE (OURS: VPIM tells its foster parents, which end their
        # goals and then report termination; PDSS frees the parked
        # goals, aborts the sons and takes the shoen off its parent's
        # count, shoen.c:237-267, and reports no termination): status
        # TERMINATED, 12, the removal if one is pending, its reductions
        # to its parent and one off the parent's count, as at an
        # ordinary end.  Its goals, and those of the shoen inside it,
        # are discarded as they are taken from the ready queue
        # (taken_check: PDSS goal.c:328-331); those waiting on a
        # variable or parked stay in memory, never run.  The shoen
        # inside it report nothing (OURS; PDSS aborts each with
        # `aborted`): their report/2 and monitors are goals of the
        # aborted shoen.  On a terminated shoen only 1 (VPIM: "abort to
        # terminated shoen" is no error).  NewShoen is the same handle
        # (OURS).  Refused: anything but a handle; a removed shoen; a
        # shoen at or above the goal's own (its end would count in a
        # terminated shoen: not modelled).
        def f(h):
            if h[0] != SHREC:
                raise Unimplemented('abort_shoen(%r)' % (h,))
            sh = h[1]
            if sh in self.chain_of(self.shoen):
                raise Unimplemented('abort_shoen of the shoen the goal is in')
            st = self.mem[sh + SH_STATUS][1]
            self.report(sh, REPORT_ABORTED)
            if st != TERMINATED:
                red = self.mem[sh + SH_REDUCTIONS][1]
                self.terminate(sh)
                self.ended(self.mem[sh + SH_PARENT][1], red)
            return [h]
        self.builtin('abort_shoen', [x, y], f)

    def i_raise(self, pc, x, y, z, c16):
        # raise(Tag, Info, Data), 22:F2, r_r_r, three inputs (inst_tab.kl1
        # :351, blt.kl1:537: PIM/m-sourced; shoen:raise/3 calls it once
        # Info is ground, the image's control/2 directly).  A `raised`
        # exception, number 16, its tag the Tag given, Info {Pe, Info,
        # Data} (excpt_tbl.kl1 "FIRMWARE FORMAT" 16; the manual,
        # e-shoen.tex:738-746, 766-777), reported as exception() says;
        # the goal goes on (raise is a body built-in), and the goal
        # apply(NewCode, NewArgv) is the one "to be executed in place of
        # raise" (manual).  Only Tag is waited for, Info and Data are
        # taken as the registers hold them (VPIM kblt_b_raise:
        # f_ActiveDeref of Tag only; carried over).  Since 2027-01-01: a
        # Tag that is not an integer is the built-in's illegal_input at
        # 1 (VPIM kblt_b_raise, _ZERO 0-origin; PDSS blt_system.c
        # 192-199); a Tag of 0 its range_overflow at 1 (INFERENCE: PDSS
        # blt_system.c 202-206; PIMOS's own shoen:raise/3 refuses 0,
        # "Illegal mask data 0", held kernel/builtin/shoen.kl1 263-265;
        # VPIM raises it, and by its s_IfExceptionMasked every shoen
        # would accept it; the manual is silent.  Refused before: no
        # shoen accepts a tag of 0 by exception()'s rule).  Refused: an
        # exception no shoen accepts (outside every shoen too).
        def f(tag, _info, _data):
            if tag[0] & ~1 != INT:
                raise BuiltinException('raise with tag %r' % (tag,), EXC_ILLEGAL_INPUT, pos=1)
            if tag[1] == 0:
                raise BuiltinException('raise with tag 0', EXC_RANGE_OVERFLOW, pos=1)
            self.exception(EXC_RAISED, tag[1], self.reg[y], self.reg[z])
            return []
        self.builtin('raise', [x, y, z], f, nowait=(1, 2))

    def i_current_processor(self, pc, x, y, z, c16):
        # current_processor(^Current, ^X, ^Y), 22:EB r_r_r, three outputs
        # (inst_tab.kl1:343, blt.kl1:552: PIM/m-sourced).  Not in the
        # PIMOS manual; PIMOS's macros use it as current_processor(
        # Cluster, X, Y) with X * Y the number of processors (pimos.vmac
        # :381, shell/main/comexe.kl1:220); the image's exception_table:
        # translate/4 subtracts Current from the exception's Pe.  One
        # processor here: 0, 1, 1, PDSS's values (emulator/blt_system.c
        # blt_b_current_processor: carried over).  No input: never
        # waits; r[x], r[y], r[z] written in that order.
        self.reg[x] = (INT, 0)
        self.reg[y] = (INT, 1)
        self.reg[z] = (INT, 1)

    def i_shoen_statistics(self, pc, x, y, z, c16):
        # shoen_statistics(Shoen, ^NewShoen), 22:E6, r_r (inst_tab.kl1,
        # blt.kl1:537-601: PIM/m-sourced; the image's control/2 calls it
        # for `statistics`).  10 (statistics_started) is reported, then
        # {9, H, L} (statistics(H, L)): H and L the high and low 32 bits
        # of twice the shoen's reductions (PIM/m-sourced: the PIMOS
        # manual, e-shoen.tex:234, "twice of the number of reductions
        # ... including the descendent shoens"; the count is
        # SH_REDUCTIONS, see end_reduction).  10 first and {9, ..} at
        # once on a terminated shoen is VPIM's (f_shoen_control.psl.c:
        # 691-727); on a shoen not terminated VPIM asks its processors
        # and reports later, this model reports the count as it stands
        # (the goal in hand's reductions not yet in it), which the
        # manual allows ("should not exceed the actual consumption"):
        # OURS.  NewShoen is the same handle (OURS).
        def f(h):
            if h[0] != SHREC:
                raise Unimplemented('shoen_statistics(%r)' % (h,))
            sh = h[1]
            self.report(sh, REPORT_STATISTICS_STARTED)
            red = self.mem[sh + SH_REDUCTIONS][1]
            self.report3(sh, REPORT_STATISTICS, red >> 31, red << 1)
            return [h]
        self.builtin('shoen_statistics', [x, y], f)

    def i_add_shoen_resource(self, pc, x, y, z, c16):
        # add_shoen_resource(Shoen, High, Low, ^NewShoen), 22:E5 r4
        # (inst_tab.kl1:337; blt.kl1 active_builtin(add_shoen_resource(
        # X1,X2,X3,X4)), class pimos): the shoen's add_resource(H, L),
        # "A value of which the upper 32 bits are expressed in Amount_h
        # and the lower 32 bits ... in Amount_l is added to the upper
        # bound value of the resource consumption amount", acknowledged
        # by resource_added (manual e-shoen.tex:166-172, 254-262), 5
        # (pimos.vmac).  VPIM (f_shoen_control.psl.c
        # f_AddShoenResource_Sub) reports 5 first, then adds, and
        # reports return_resource only when the bound passes 2^63;
        # NewShoen is the handle.  R7L (2026-11-25): the amount, High
        # and Low as two 32-bit halves, is added to the resource left
        # (asm/pimm_layout.py SH_RSC_HI, SH_RSC_LO) after the report
        # (VPIM's order); a sum of 2^63 or more is refused (VPIM and the
        # manual, e-shoen.tex:246, then report return_resource: not
        # modelled).  If the shoen is STARTED and now has resource left,
        # the goals parked on it are released, in the list's order, as
        # start_shoen releases them ("If the upper bound value is
        # increased when execution is suspended due to trespassing the
        # upper bound, shoen execution resumes", e-shoen.tex:31); a
        # dormant shoen's parked list is its first goal, kept for
        # start_shoen, and a stopped one's waits for start_shoen too.
        # Refused: anything but a handle, High or Low not an integer
        # (the exception); a closed report stream
        w4 = self.cells[pc + 1][1] >> 24

        def f(h, hi, lo):
            if h[0] != SHREC:
                raise Unimplemented('add_shoen_resource(%r)' % (h,))
            hi = self.need_int(hi) & M32
            lo = self.need_int(lo) & M32
            sh = h[1]
            self.report(sh, REPORT_RESOURCE_ADDED)
            left = self.rsc_left(sh) + (hi << 32 | lo)
            if left >= 1 << 63:
                raise Unimplemented('add_shoen_resource past 2^63 (return_resource)')
            self.set_rsc_left(sh, left)
            if left > 0 and self.mem[sh + SH_STATUS][1] == STARTED:
                self.release(sh)
            return [h]
        self.builtin('add_shoen_resource', [x, y, z, w4], f)
        return pc + 2

    def i_allow_shoen_resource_report(self, pc, x, y, z, c16):
        # allow_shoen_resource_report(Shoen, ^NewShoen), 22:E7 r_r
        # (inst_tab.kl1:339; blt.kl1:595 In [X1], Out [X2], class
        # pimos): the shoen's allow_resource_report (shoen.kl1:131),
        # "Allows a report to be sent as the amount of consumed
        # resource has nearly reached its upper bound", acknowledged
        # by resource_report_allowed (manual e-shoen.tex:174-180,
        # 254-262), 7 (pimos.vmac).  VPIM (f_shoen_control.psl.c
        # f_AllowShoenResourceReport_Sub) reports it, then clears the
        # shoen's report-disallowed flag (R7L, 2026-11-25:
        # asm/pimm_layout.py SH_RSC_FLAGS; until then no flag was
        # kept); NewShoen is the handle.  VPIM then supplies any foster
        # parent still asking; here a goal parked on an exhausted shoen
        # stays parked until add_shoen_resource (OURS).  Refused:
        # anything but a handle (the exception); a closed report
        # stream.  2026-11-24, met in pim:go/4 after the login
        def f(h):
            if h[0] != SHREC:
                raise Unimplemented('allow_shoen_resource_report(%r)' % (h,))
            sh = h[1]
            self.report(sh, REPORT_RESOURCE_REPORT_ALLOWED)
            self.mem[sh + SH_RSC_FLAGS] = (INT, self.mem[sh + SH_RSC_FLAGS][1] & ~RSC_REPORT_DISALLOWED)
            return [h]
        self.builtin('allow_shoen_resource_report', [x, y], f)

    def i_remove_shoen(self, pc, x, y, z, c16):
        # remove_shoen(Shoen), 22:E4, r (inst_tab.kl1, blt.kl1: PIM/m-
        # sourced; the image's control/2 calls it when the control
        # stream is []).  A terminated shoen is removed at once (remove:
        # 14, the close).  One not yet terminated (dormant or started)
        # is marked, SH_REMOVE = 1, and removed when it terminates
        # (end_reduction): VPIM's (f_shoen_control.psl.c:547-575 sets
        # its no_more_external_event flag; f_shoen_with_fp.psl.c:69-71
        # then reports terminated, return_resource and closes), not
        # PIM/m-sourced.  A shoen removed already is refused.
        def f(h):
            if h[0] != SHREC:
                raise Unimplemented('remove_shoen(%r)' % (h,))
            sh = h[1]
            st = self.mem[sh + SH_STATUS][1]
            if st == REMOVED:
                raise Unimplemented('remove_shoen of a shoen removed already')
            if st == TERMINATED:
                self.remove(sh)
            else:
                self.mem[sh + SH_REMOVE] = (INT, 1)
            return []
        self.builtin('remove_shoen', [x], f)

    def i_module(self, pc, x, y, z, c16):
        # guard module(X, ^Size), 23:FB r_r (assembler/inst_tab.kl1:
        # 214): "Unifies the size of the module X with Size.  Suspend:
        # X uninstantiated.  Fail: X anything other than a module"
        # (PIMOS manual, e-builtin.tex 86-92).  Size is the count in
        # the module's descriptor, the elements after it: the
        # unloader writes it as the module's length and reads
        # module_element 0 .. Length - 1 (library/unloader/
        # encoder.kl1 encode_module/7), the loader puts 06000000h \/
        # (vector size - 1) there (i_new_module).  VPIM reads its own
        # header's size word (kblt_module).  2026-11-24, met in
        # pim:go/4 after the login
        w = self.g_word(x)
        if w is None or w[0] != MOD:
            return self.guard_fail()
        d = self.mem[w[1]]
        if d[0] != CDESC:
            raise Unimplemented('module: no descriptor at %x' % w[1])
        self.reg[y] = (INT, d[1] & 0xffffff)

    def i_module_element(self, pc, x, y, z, c16):
        # module_element(Module, Position, ^Element), 22:F7 r_r_r
        # (assembler/inst_tab.kl1:356; compiler/blt.kl1:617-618 the
        # inputs X1, X2, the output X3).  Element i is the cell i + 1
        # after the module's descriptor, 0 <= i < the descriptor's
        # count: the unloader writes {CDESC, 06 << 24 | Length} and
        # then module_element 0 (the GC size) and on
        # (library/kbn/kbn.kl1 encode_module:140-158), as i_module
        # reads the count.  VPIM (interpreter/klb_body_blt_cont.psl.c
        # kblt_b_module_element) reads the element at the module
        # pointer plus Position under its own header, with Position
        # checked against the module's size; a Position out of range,
        # or a Module not a module, is the built-in's exception there:
        # refused here.  2026-11-25, met compiling the primer's
        # sample1 (module_utility, ground_module/3)
        def f(md, i):
            i = self.need_int(i)
            if md[0] != MOD:
                raise Unimplemented('built-in exception: module_element of %r' % (md,))
            d = self.mem[md[1]]
            if d[0] != CDESC:
                raise Unimplemented('module_element: no descriptor at %x' % md[1])
            if not 0 <= i < d[1] & 0xffffff:
                raise Unimplemented('built-in exception: module_element %d' % i)
            return [self.mem[md[1] + 1 + i]]
        self.builtin('module_element', [x, y, z], f)

    def i_code(self, pc, x, y, z, c16):
        # guard code(X, ^Arity, ^Module, ^Position), 23:FA, r4.
        # "Unifies the number of arguments of the code X with Arity,
        # the module to which the code belongs with Module and the
        # position from the beginning of the module with Position.
        # Suspend: X uninstantiated.  Fail: X anything other than a
        # code" (PIMOS manual, e-builtin.tex code).  The predicate head
        # {PREDH, arity << 24 | offset} is two cells before the code
        # and its offset leads back to the module's descriptor cell;
        # Position is counted from that cell (library/kbn/kbnlink.kl1:
        # the start address is the module's address + the offset
        # code/4 gave).
        w = self.g_word(x)
        if w is None or w[0] != COD:
            return self.guard_fail()
        head = self.mem[w[1] - 2]
        m = w[1] - 2 - (head[1] & 0xffffff)
        if head[0] != PREDH or self.mem[m][0] != CDESC:
            raise Unimplemented('code: no predicate head or module before %x' % w[1])
        self.reg[y] = (INT, head[1] >> 24)
        self.reg[z] = (MOD, m)
        self.reg[self.cells[pc + 1][1] >> 24] = (INT, w[1] - m)
        return pc + 2

    def i_scsi_where(self, pc, x, y, z, c16):
        # scsi_where(^Info), 22:A0: "Info ::= [] | [SCSI_Info | Info],
        # SCSI_Info ::= {Cluster, Processor, SCSI_PORT, MY_UNIT}" (the
        # built-in's stand-in in PIMOS source, bios/boot/scsi_conf.kl1,
        # whose header gives that grammar; its compiler entry
        # library/compiler/blt.kl1 has one output, no input).  The
        # value is the stand-in's for one front-end processor on eight
        # or fewer nodes, [{0, 0, 0, 6}]: one SCSI port on cluster 0,
        # processor 0, port 0, this machine's own unit 6.  What PIM/m's
        # firmware read it from (the machine's configuration) is not
        # known; the single-FEP value is the stand-in's, labelled as
        # such.
        w, a = self.vnew(4)
        for k, v in enumerate((0, 0, 0, 6)):
            self.mem[a + k] = (INT, v)
        c = self.alloc(2)
        self.mem[c], self.mem[c + 1] = w, NIL
        self.reg[x] = (LIST + 1, c)

    def i_new_atom(self, pc, x, y, z, c16):
        # new_atom(^Atom): "creates a new atom ... The atom has no
        # printing name" (PDSS manual, pdss.tex).  Which number is
        # OURS: a counter up from NEW_ATOM0, clear of the image's own
        # atoms.  PDSS counts down from the top of its table; PIM/m
        # gave each processor a range (supply_atom_number, the server
        # in pimos::top), whose first value is not known.
        if self.next_atom > 0xffffff:
            raise Unimplemented('new_atom: out of atom numbers')
        self.reg[x] = (ATOM, self.next_atom)
        self.next_atom += 1

    def i_supply_atom_number(self, pc, x, y, z, c16):
        # supply_atom_number(X, Y, ^Done), 22:B9 r_r_r, two inputs and
        # an output (PIMOS library/assembler/inst_tab.kl1:249,
        # library/compiler/blt.kl1:747-750).  No manual entry; nothing
        # in PDSS, VPIM or the PIMOS source says what it does.  Its
        # callers (top:throw_atom_number_client/7, atom_number_client/5,
        # ref/pimm/lockstep_atom.py) force only this much: X and Y are
        # integers (a block of atom numbers from the server in
        # pimos::top, which numbers is not inferred) and Done is waited
        # for, each binding making the processor ask for another block,
        # so the machine binds it later, not at once.  OURS, the
        # narrowest: the integers are dropped, Done is a fresh variable
        # no model binds (new_atom, a counter of ours, draws on no
        # block).  supplied records the calls, for tests.
        def f(a, b):
            a, b = self.need_int(a), self.need_int(b)
            v = self.new_var()
            self.supplied.append((a, b, v))
            return [v]
        self.builtin('supply_atom_number', [x, y, z], f)

    def i_hash(self, pc, x, y, z, c16):
        # hash(X, ^Value, ^NewX): "unifies Value with a hash code
        # computed according to X, and also unifies NewX with X" (PDSS
        # manual).  The function is the held firmware's (pimm.MEkbn
        # image 2, entry 26e1, GMI 22:f6), executed on ref/pu and
        # compared arm by arm and on seeded strings by
        # ref/pu/check_hash.py (U3e sixteenth step, 2026-12-03; owner
        # decision 2026-12-03 "Do recommended": pimm.py takes the
        # firmware's hash).  It is the same function as PDSS's
        # (emulator/blt_system.c blt_b_hash), which this code was
        # first taken from: the value of an atom, integer or float
        # (26c2), -1 for a list (26c4-26c5), a vector's length
        # (26c6-26d3), and for a string the descriptor's low 24 bits
        # (the word count) plus a mix of its first word a and last
        # word b (26e9-26f6).  Taken from the firmware beyond PDSS: a
        # long vector gives its first length cell (26d4-26e8, the
        # cell vsize reads); a code, a module and a shoen record give
        # 0 (26dc-26de's tag tests, then 26e0).  Still refused (the
        # firmware's arm not decided or not reachable here): an
        # extended float (26d8: 3, not modelled), and the other tags
        # (26da: the value, or through 26df, whose CNDF a reads S1
        # select 0, not decided there).
        def f(w):
            t = w[0] & ~1
            if t in (INT, ATOM, FLT):   # 26c2 (a float by its bits)
                h = w[1]
            elif t == LIST:             # 26c4-26c5
                h = 0xffffffff
            elif t == STRG:             # 26d6, 26e9-26f6
                d = self.mem[w[1]]
                if d[0] != CDESC:
                    raise RuntimeError('string without a descriptor at %x' % w[1])
                h = d[1] & 0xffffff
                if h:
                    a, b = self.mem[w[1] + 1][1], self.mem[w[1] + h][1]
                    h += a + (a >> 16) + (a >> 24) + (b << 1) + (b >> 15) + (b >> 23)
            elif VECT0 <= t <= VECT0 + 14:  # 26c6-26d3; a long vector 26d4-26e8
                h = self.vsize(w)
            elif w[0] in (COD, MOD, SHREC):    # 26dc-26de, 26e0
                h = 0
            else:
                raise Unimplemented('hash of %r' % (w,))
            return [(INT, h & 0xffffffff), w]
        self.builtin('hash', [x, y, z], f)

    def i_code_to_predicate(self, pc, x, y, z, c16):
        # code_to_predicate(Code, ^Module, ^Name, ^Arity, ^Info), 22:F4
        # r5 (assembler/inst_tab.kl1:353): "Unifies a module to which
        # Code belongs with Module, a predicate atom with Name, argument
        # count with Arity, and 1-word information (contents of <Code
        # address - 3>) for software with Info.  Exception: If Code is
        # anything other than a code" (PIMOS manual, e-builtin.tex
        # 1304-1311, "for the Multi-PSI and PIM/m"): refused.  The
        # predicate is laid out Name, 0, the head, the length, then the
        # code (assembler/assemble.kl1 make_pred_head), so Name is Code
        # - 4 and Info Code - 3; the module as the guard code finds it.
        # VPIM (klb_body_blt_cont.psl.c kblt_b_code_to_predicate) gives
        # Name the atom tag and Arity the integer tag, MRB off
        w4, w5 = self.cells[pc + 1][1] >> 24, self.cells[pc + 1][1] >> 16 & 0xff

        def f(c):
            if c[0] != COD:
                raise Unimplemented('built-in exception: code_to_predicate(%r)' % (c,))
            head = self.mem[c[1] - 2]
            m = c[1] - 2 - (head[1] & 0xffffff)
            name = self.mem[c[1] - 4]
            if head[0] != PREDH or self.mem[m][0] != CDESC or name[0] & ~1 != ATOM:
                raise Unimplemented('code_to_predicate: no predicate head before %x' % c[1])
            return [(MOD, m), (ATOM, name[1]), (INT, head[1] >> 24), self.mem[c[1] - 3]]
        self.builtin('code_to_predicate', [x, y, z, w4, w5], f)
        return pc + 2

    def i_b_vector(self, pc, x, y, z, c16):
        # body vector(X, ^Size, ^NewVector), 22:CA r_r_r (assembler/
        # inst_tab.kl1:298): "The size of the vector X is unified with
        # Size, and X is unified with NewVector.  Exception: If X is
        # anything other than a vector" (PIMOS manual, e-builtin.tex
        # 750-755): illegal_input at 1 (VPIM kblt_b_vector_size,
        # klb_body_blt_struct.psl.c 92-130, _ZERO 0-origin; since
        # 2027-01-01, refused before).  r[y] := the size, then r[z] := X.  VPIM
        # (kblt_b_vector_size) copies a vector whose MRB is on, to give
        # NewVector a single reference; the same term, so OURS: X itself
        def f(v):
            n = self.vsize(v)
            if n is None:
                raise BuiltinException('built-in exception: vector', EXC_ILLEGAL_INPUT, pos=1)
            return [(INT, n), v]
        self.builtin('b_vector', [x, y, z], f)

    def i_b_vector_element(self, pc, x, y, z, c16):
        # vector_element(V, I, ^E, ^V1): r[z] := element, r[w] := the vector
        w4 = self.cells[pc + 1][1] >> 24

        def f(v, iw):
            # the built-in's exception (since 2027-01-01, refused
            # before), in VPIM's order (HELD-SOURCE, klb_body_blt_struct.
            # psl.c kblt_b_vector_element 308-430; set_vector_element's
            # too): Position not an integer, illegal_input at 2;
            # negative, out_of_bounds at 2; V not a vector (the null
            # vector too), illegal_input at 1; past its end,
            # out_of_bounds at 2
            n = self.vsize(v)
            bad = (EXC_ILLEGAL_INPUT, 2) if iw[0] & ~1 != INT else \
                (EXC_OUT_OF_BOUNDS, 2) if signed(iw[1]) < 0 else \
                (EXC_ILLEGAL_INPUT, 1) if not n else \
                (EXC_OUT_OF_BOUNDS, 2) if signed(iw[1]) >= n else None
            if bad:
                raise BuiltinException('built-in exception: vector_element', bad[0], pos=bad[1])
            i = signed(iw[1])
            return [self.taken(self.vbase(v) + i, mark=True), v]
        self.builtin('b_vector_element', [x, y, z, w4], f)
        return pc + 2

    def i_set_string_element(self, pc, x, y, z, c16):
        # set_string_element(S, I, E, ^S1): r[w] := S with element I = r[z]
        w4 = self.cells[pc + 1][1] >> 24

        # Its exceptions (since 2027-01-01, refused before; an element
        # too wide was masked) in VPIM's order (kblt_b_set_string_element,
        # klb_body_blt_struct.psl.c 1141-1300): S not a string,
        # illegal_input at 1; I not an integer, illegal_input at 2;
        # outside S, out_of_bounds at 2; E not an integer, illegal_input
        # at 3; outside 0 .. 2^size - 1 (not checked for 32-bit
        # elements), range_overflow at 3
        def f(s, iw, ew):
            size, n = self.string_length(self.need_string(s) and s)
            i = self.need_int(iw)
            if not 0 <= i < n:
                raise BuiltinException('built-in exception: string index %d' % i,
                                       EXC_OUT_OF_BOUNDS, pos=2)
            e = self.need_int(ew)
            if size != 32 and not 0 <= e < 1 << size:
                raise BuiltinException('built-in exception: string element %d of %d bits' % (e, size),
                                       EXC_RANGE_OVERFLOW, pos=3)
            return [self.set_element(s, i, e)]
        self.builtin('set_string_element', [x, y, z, w4], f)
        return pc + 2

    def i_move_string_elements(self, pc, x, y, z, c16):
        # move_string_elements(S, Position, Length, ShiftCount, ^S1),
        # 22:D8 r5 (assembler/inst_tab.kl1 16#"d8"): S1 is S with its
        # Length elements from Position written ShiftCount positions
        # further (left when negative) (PIMOS manual e-builtin.tex
        # 1193-1211); the elements moved are S's own, also where the two
        # runs overlap, and the others stay (HELD, pimos.vmac:281-282:
        # the string operation s2 on S from P + ShiftCount with S from
        # P).  A copy, as set_element's.  A run outside S either way: the
        # built-in's exception, refused.  Met in alignsa's move
        # (2026-12-26)
        w4, w5 = self.cells[pc + 1][1] >> 24, self.cells[pc + 1][1] >> 16 & 0xff

        def f(s, p, n, d):
            size, elems = self.need_string(s)
            p, n, d = self.need_int(p), self.need_int(n), self.need_int(d)
            if min(p, n, p + d) < 0 or max(p, p + d) + n > len(elems):
                raise Unimplemented('built-in exception: move_string_elements(%d of them, '
                                    '%d, %d, %d)' % (len(elems), p, n, d))
            new = list(elems)
            new[p + d:p + d + n] = elems[p:p + n]
            return [self.make_string(size, new)]
        self.builtin('move_string_elements', [x, y, z, w4, w5], f)
        return pc + 2

    def i_copy_string_elements(self, pc, x, y, z, c16):
        # copy_string_elements(S1, P1, Length, S2, P2, ^N1, ^N2), 22:D7 r7
        # (assembler/inst_tab.kl1): N1 is S1 with its Length elements from
        # P1 replaced by those of S2 from P2, N2 is S2 (PRINTED, the PIMOS
        # manual e-builtin.tex, "copy_string_elements"; met 2026-12-26 in
        # argus_v's utility8.kl1).  A new string always, as set_element.
        # The manual's six exceptions are refused, as search_character's
        w = self.cells[pc + 1][1]
        ops = [x, y, z] + [w >> k & 0xff for k in (24, 16, 8, 0)]

        def f(s1, p1, n, s2, p2):
            (size, e1), (size2, e2) = self.need_string(s1), self.need_string(s2)
            p1, n, p2 = self.need_int(p1), self.need_int(n), self.need_int(p2)
            if size != size2:
                raise Unimplemented('built-in exception: copy_string_elements widths')
            if not (0 <= p1 and 0 <= p2 and 0 <= n and p1 + n <= len(e1) and p2 + n <= len(e2)):
                raise Unimplemented('built-in exception: copy_string_elements range')
            e1 = list(e1)
            e1[p1:p1 + n] = e2[p2:p2 + n]
            return [self.make_string(size, e1), s2]
        self.builtin('copy_string_elements', ops, f)
        return pc + 2

    def i_new_vector(self, pc, x, y, z, c16):
        # new_vector(Size, ^V): n cells of integer 0 (PIMOS manual).  A
        # negative Size is the built-in's range_overflow at the Size
        # (VPIM kblt_b_new_vector, klb_body_blt_struct.psl.c 182-255:
        # _RANGE_OVERFLOW_EXCP, position _ONE of (V, Size), 0-origin;
        # since 2027-01-01, refused before)
        def f(nw):
            n = self.need_int(nw)
            if n < 0:
                raise BuiltinException('new_vector of %d elements' % n, EXC_RANGE_OVERFLOW, word=nw)
            if n == 0:
                return [(VECT0, 0)]
            w, a = self.vnew(n)
            for k in range(n):
                self.mem[a + k] = (INT, 0)
            return [(w[0] & ~1, w[1])]        # the only reference: MRB off
        self.builtin('new_vector', [x, y], f)

    def i_set_vector_element(self, pc, x, y, z, c16):
        # set_vector_element(V, I, New, ^Old, ^V1).  It does not wait
        # for New.  In place when the vector was reached with every
        # MRB off ("providing the path to the vector is single", M92
        # p. 430; PDSS blt_b_set_vector_element: "if(Mrbof(vect) ==
        # MRBOFF){ ... *x = newelem"), and V1 is V.  Otherwise a copy
        # whose elements are marked, an unbound one copied as a
        # reference to the old cell; that the copy is whole is ours
        # (Multi-PSI/V2 had a mutable-array scheme, TR-466 4.1.1).
        # Ours too: an element cell that is itself an unbound variable
        # is never overwritten (Old would become New); that copies.
        w4, w5 = self.cells[pc + 1][1] >> 24, self.cells[pc + 1][1] >> 16 & 0xff

        def f(v, iw, e):
            # the built-in's exception (2026-11-30, met in the IFS
            # sweep's p_chal_gdcc3; refused before), in VPIM's order
            # (HELD-SOURCE, klb_body_blt_struct.psl.c
            # kblt_b_set_vector_element 487-640): Position not an
            # integer, illegal_input at 2; negative, out_of_bounds at
            # 2; Vector not a vector (the null vector {} too),
            # illegal_input at 1; Position past its end, out_of_bounds
            # at 2.  The positions 1-origin, in register order, as
            # excpt_tbl.kl1 reads them (replace_position/5 553-554 maps
            # the firmware's 3 and 4, New and Old, to the predicate's 4
            # and 3); Info PIM/m's (Machine.builtin_exception); Old and
            # V1 fresh variables, in ArgV too
            n = self.vsize(v)
            bad = (EXC_ILLEGAL_INPUT, 2) if iw[0] & ~1 != INT else \
                (EXC_OUT_OF_BOUNDS, 2) if signed(iw[1]) < 0 else \
                (EXC_ILLEGAL_INPUT, 1) if not n else \
                (EXC_OUT_OF_BOUNDS, 2) if signed(iw[1]) >= n else None
            if bad:
                return self.builtin_exception(bad[0], bad[1], pc, [v, iw, e, None, None])
            i = iw[1]
            src = self.vbase(v)
            if not v[0] & 1 and self.mem[src + i][0] & ~1 not in self.VAR_TAGS:
                old = self.mem[src + i]
                self.mem[src + i] = e
                return [old, v]
            w, a = self.vnew(n)
            old = None
            for k in range(n):
                c = self.taken(src + k)
                if k == i:
                    old = c
                self.mem[a + k] = e if k == i else c
            return [old, (v[0] & ~1, w[1])]   # a new vector: MRB off
        self.builtin('set_vector_element', [x, y, z, w4, w5], f, nowait=(2,))
        return pc + 2

    # ---- one processor ------------------------------------------------
    def i_enqueue_goal_to_processor(self, pc, x, y, z, c16):
        # Goal@processor(N).  Two cells, as enqueue_goal_with_priority
        # (assembler/klb_opr.kl1 p(r_c16_c8_exe)): the processor's
        # register, the label; the arity in the next cell's top byte.
        # TM-1044's enqueue_to_processor(.., Rprocessor, ARITY) (as
        # listed in docs/literature_gaps.md, line 2441).  There
        # is ONE processor here, number 0 (ours).  Any integer N makes
        # the goal here, as enqueue_goal makes it (2026-11-27, the IFS
        # sweep's mgtp_n, mmi, H9-07, multialign: Goal@node(1); before,
        # a number other than 0 was refused).  The single-processor
        # systems do so: PDSS compiles enqueue_to_node and
        # enqueue_to_processor to a plain enqueue_goal (compiler/
        # outp.kl1 360-363; "Because PDSS is a single processor system,
        # there is no processor pointing function", doc.e/pdss.tex
        # 71-72), and KLIC built for one node (neither DIST nor SHM)
        # enqueues a goal for any other node number here (runtime/
        # sched.c enqueue_throw_goal 277-289).  DECLARED DIFFERENCE,
        # OURS: on PIM/m a node outside the shoen's range is the
        # exception range_overflow (PIMOS manual e-shoen.tex 491-514,
        # enqueue_goal_to_node; VPIM klb_fork.psl.c 1068-1070
        # s_IfNodeOutOfBounds), which the multi-PE model keeps
        # (pimm_pe.py node_number, refused there).  This model stands
        # for a machine whose every node is this one.  A number that
        # is not an integer is refused (illegal_input, not modelled;
        # KLIC "inter cluster pragma error", sched.c 291).
        # An unbound number is waited for (carried over from VPIM,
        # agreeing with KLIC; the PIM/m firmware's behaviour is not
        # held: asm/pimm_stubs.py TO_PROCESSOR): P and the code address
        # are put after the arguments, and a goal of the stub
        # to_processor N is hooked on P.
        n = self.cells[pc + 1][1] >> 24
        w = self.deref(self.reg[x])
        if self.unbound(w) and n <= pimm_stubs.TO_PROCESSOR_MAX:
            self.argv[n + 1] = w
            self.argv[n + 2] = (INT, self.load + pc + 2 + sx16(c16))
            g = self.record(SUSPENDED, self.stubs['$to_processor%d' % n]['addr'], self.argv[1:n + 3])
            self.nsusp += 1
            self.hook(g, w[1])
            return pc + 2
        # A goal of more than 11 arguments (2026-11-28, the IFS sweep's
        # mmi: initializeBlockDB/13 @node(No), DIS/SIM/sim_init.kl1
        # 113-115, No bound later by the PE server's get_node(No)).  The
        # compiler packs it as any goal, arguments 11 on in a vector in
        # the 11th (library/compiler/newnorm.kl1 907-909, pack.kl1
        # 13-29), and the arity in the instruction is the unpacked
        # goal's (newnorm.kl1 893-901), as for enqueue_goal_with_priority
        # (ref_prio_list.py).  An integer node: spread and made here, as
        # enqueue_goal makes it.  An unbound one: the stubs go to 11
        # (TO_PROCESSOR_MAX; the table is fixed, shared with the core and
        # held by every saved machine), so the goal waits PACKED on the
        # stub to_processor 11, its 11 slots as the compiler left them,
        # and the code word, r12, is the 2-vector {code, arity} where it
        # is otherwise the integer code: i_to_processor spreads the 11th
        # when P is bound.  OURS, the form of the waiting goal only
        # (VPIM too makes the arguments a vector for the wait,
        # klb_fork.psl.c 406-447); unambiguous, the code word of an
        # 11-argument goal being an integer.  The core has no such form:
        # it refuses more than 11 arguments here
        if self.unbound(w):
            if self.vsize(self.argv[11]) != n - 10:
                raise Unimplemented('enqueue_goal_to_processor %d without its argument vector' % n)
            k = pimm_stubs.TO_PROCESSOR_MAX
            cw, ca = self.vnew(2)
            self.mem[ca] = (INT, self.load + pc + 2 + sx16(c16))
            self.mem[ca + 1] = (INT, n)
            self.argv[k + 1], self.argv[k + 2] = w, cw
            g = self.record(SUSPENDED, self.stubs['$to_processor%d' % k]['addr'], self.argv[1:k + 3])
            self.nsusp += 1
            self.hook(g, w[1])
            return pc + 2
        if w[0] & ~1 != INT:
            raise Unimplemented('enqueue_goal_to_processor %r, %d arguments' % (w, n))
        self.spread_args(n, 'enqueue_goal_to_processor')
        self.record(READY, pc + 2 + sx16(c16), self.argv[1:n + 1])
        return pc + 2

    def to_processor_goal(self, y, z):
        """(code, arguments) of the goal waiting at the stub
        to_processor z, r[y] its code word: the integer code address, or
        the packed form {code, arity} of a goal of more than 11
        arguments (i_enqueue_goal_to_processor), whose 11th slot is then
        spread as enqueue_goal spreads it"""
        c = self.deref(self.reg[y])
        if c[0] & ~1 == INT:
            return c[1] - self.load, self.reg[:z]
        if self.vsize(c) != 2 or z != pimm_stubs.TO_PROCESSOR_MAX:
            raise Unimplemented('to_processor with the code word %r' % (c,))
        b = self.vbase(c)
        code, n = self.mem[b][1], self.mem[b + 1][1]
        args = list(self.reg[:z])
        v = self.deref(args[10])
        if self.vsize(v) != n - 10:
            raise Unimplemented('to_processor %d without its argument vector' % n)
        args[10:] = [self.taken(self.vbase(v) + i) for i in range(n - 10)]
        return code - self.load, args

    def i_to_processor(self, pc, x, y, z, c16):
        """Ours, only at its stub: the waiting goal of Goal@processor(P),
        r0.. the goal's z arguments, r[x] = P, r[y] = the goal's code
        address.  P still unbound: the goal waits again.  P an integer:
        the goal is made ready here (VPIM's
        dcode_apply(Code,Argv)@processor(P); any number, as
        i_enqueue_goal_to_processor above, since 2026-11-27).  Not an
        integer: refused."""
        if pc != self.stubs.get('$to_processor%d' % z, {}).get('addr'):
            raise Unimplemented('to_processor at %d' % pc)
        w = self.deref(self.reg[x])
        if self.unbound(w):
            g = self.record(SUSPENDED, pc, self.reg[:z + 2])
            self.nsusp += 1
            self.hook(g, w[1])
            return None
        if w[0] & ~1 != INT:
            raise Unimplemented('enqueue_goal_to_processor %r' % (w,))
        self.record(READY, *self.to_processor_goal(y, z))
        return None

    # collect_garbage, 23:77, no operands (inst_tab.kl1; the shell's
    # gc, shell/utils/gc.kl1: `gcCall :- collect_garbage | true`).
    # R7G, INFERENCE (pimm_gc.py, its header): its microcode, 02d5-02d7,
    # writes one cell and a work register and ends, so it only asks;
    # the collection is made at the next goal switch (run).  The guard
    # succeeds.  The request is not machine memory: no trace line until
    # the collection's K line.  The core's: PimmGcBox.bsv, the same
    # collection step for step (lockstep_shell APPS gc, gc_listener)
    gc_request = False

    def i_collect_garbage(self, pc, x, y, z, c16):
        self.gc_request = True

    def i_get_heap_size(self, pc, x, y, z, c16):
        # get_heap_size(^Size, ^Used), 22:FE r_r (inst_tab.kl1:370;
        # blt.kl1:672: two outputs): "the memory usage state for the node
        # on which the predicate is running ... in word units ... on
        # Multi-PSI and PIM/m" (e-builtin.tex get_heap_size, PRINTED);
        # Size "the size of one half of the copying collector's heap",
        # the same once the system is up (VPIM klb_pimos.psl.c:157-158,
        # kblt_b_get_heap_size).  Here: half of the cells from the
        # heap's first cell to the end of memory, and the cells from the
        # heap in use's first cell to the heap pointer (OURS).  The
        # multi-PE model's since M2 (pimm_pe.py, which logs it); on one
        # machine since 2026-11-27 (the IFS sweep's h907_nseq, H9-07's
        # mgtp_gc:allocate(80)), the same values.  The sweep's heap
        # limit (heap_limit, R7G) is not what Size reports: OURS
        size, used = self.heap_size()
        self.reg[x] = (INT, size)
        self.reg[y] = (INT, used)

    # set_heap_alert's request still to come, one for the processor
    # (VPIM's HeapAlertVar and HeapAlertSize, basics/bsc_heap_page.psl.c
    # 368-388).  Class attributes, so that a machine pickled before
    # 2026-11-27 has none
    heap_alert_var = None   # the Alarm variable it binds
    heap_alert_size = None  # the use it waits to be passed

    def i_set_heap_alert(self, pc, x, y, z, c16):
        # set_heap_alert(Size, ^Alarm), 22:FD r_r (inst_tab.kl1:367;
        # blt.kl1:669-670: input X1, output X2; body, system).  VPIM
        # (interpreter/klb_pimos.psl.c 163-181, kblt_b_set_heap_alert
        # 209-351): "when the use passes / has passed Size, Alarm is
        # bound to the use then"; "if a request is already waiting for
        # its binding, [] is given to the earlier one"; Size at or above
        # the heap's Size is an exception (range_overflow), as is a Size
        # not an integer (illegal_input): both refused here, loud.  An
        # unbound Size waits (the stub, as VPIM's f_DcodeEnqueue2Ope_IO).
        # The use already past Size (Used > Size, strictly): Alarm = Used
        # at once.  Else the alert is armed with a fresh variable as
        # Alarm (VPIM's own variable and a unifier goal with Alarm: one
        # variable here, OURS), bound when the use passes Size
        # (heap_alert_due, at the goal switch).  Size and Used are
        # get_heap_size's (heap_size, OURS values: the sweep's heap
        # limit is not what Size reports)
        def f(s):
            if s[0] & ~1 != INT:
                raise Unimplemented('set_heap_alert of %r: illegal_input, not modelled' % (s,))
            s = signed(s[1])
            size, used = self.heap_size()
            if s >= size:
                raise Unimplemented('set_heap_alert(%d) of a heap of %d: range_overflow, '
                                    'not modelled' % (s, size))
            if self.heap_alert_var is not None:
                self.heap_alert_bind(NIL)
            if used > s:
                return [(INT, used)]
            self.heap_alert_var = self.new_var()
            self.heap_alert_size = s
            return [self.heap_alert_var]
        self.builtin('set_heap_alert', [x, y], f)

    def heap_alert_due(self):
        return self.heap_alert_var is not None and self.heap_size()[1] > self.heap_alert_size

    def heap_alert_bind(self, value):
        """The armed heap alert's Alarm bound to value, waking its goals,
        and the alert cleared.  An Alarm the program has bound itself is
        refused (VPIM: a unification failure reported to the shoen,
        klb_pimos.psl.c 177-179; not modelled)."""
        v = self.deref(self.heap_alert_var)
        self.heap_alert_var = self.heap_alert_size = None
        if not self.unbound(v):
            raise Unimplemented('the Alarm of set_heap_alert is bound to %r' % (v,))
        self.unify(v, value)

    def fire_heap_alert(self):
        """The use has passed the alert's Size: Alarm = the use now
        (VPIM functions/f_event_self_int.psl.c f_CheckHeapAlert_Sub
        67-116: under the lock, Used > HeapAlertSize, the unify with
        resume, the reset).  VPIM tests at each growth of the heap top
        (bsc_heap_page.psl.c 99, 209, b_CheckHeapAlert 394-402) and
        binds in the event handler between reductions, after the
        collection's request (f_event_handler_main.psl.c 276-290);
        here at the goal switch, after the collection (INFERENCE: the
        use only grows between collections, so the first goal switch
        after it passes Size is where VPIM's next event check is, to
        within a reduction)."""
        self.heap_alert_bind((INT, self.heap_size()[1]))

    def heap_size(self):
        """get_heap_size's (Size, Used), above."""
        return ((self.size - HEAP) // 2,
                self.hp - (getattr(self, 'heap_lo', None) or self.load + HEAP))

    # processor_profile's measurement record installed: None while the
    # profile is off, else the seven slots' words (2026-11-30, the IFS
    # sweep's p_chal).  A class attribute, so that a machine pickled
    # before has none; a collection root (pimm_gc.py run)
    profile_record = None
    # the slots (server/profiler/process.kl1 152-158, item_index/2) and
    # each one's record: a 32-bit string ('s'), a vector ('v'), its
    # element count's bounds: VPIM's (structures/
    # str_processor_profiler.psl.c 42, 57-70) but where PIM/m's profiler
    # asks otherwise (server/profiler/device.kl1, `case(mpsi,pimm)`):
    # gevc, a NOP on VPIM, is measured there (gevc(4) and more, 207-219:
    # kept here, its bounds INFERENCE), and message_handling_time is 2
    # elements there, 4 on VPIM (263-271: bounds 2 to 4, INFERENCE;
    # met in p_chal's run, 2026-11-30)
    PROFILE_SLOTS = {0: ('s', 6, 0x100000),      # idling_time
                     1: ('s', 4, 0x100000),      # gevc
                     2: ('s', 32, 32),           # encoded_message_frequency
                     3: ('s', 32, 32),           # decoded_message_frequency
                     4: ('s', 6, 0x100000),      # local_gc
                     5: ('v', 2, 0x100000),      # log_event
                     6: ('s', 2, 4)}             # message_handling_time

    def i_processor_profile(self, pc, x, y, z, c16):
        # processor_profile(Next, ^Current), 22:FC r_r (inst_tab.kl1
        # 372; blt.kl1 651-652: input X1, output X2; excpt_tbl.kl1 740).
        # Its callers: PIMOS's profiler (server/profiler/process.kl1
        # 160, prof/2, Next the 7-vector make_measurement_record builds;
        # handler.kl1 64 and pmeterio.kl1 29, Next = {}): p_chal's
        # `rmonitor &` asks it through request(profiling_device)
        # (debugger/paragraph/processor/rmonitorio.kl1 240-262,
        # server/profiler/device.kl1 61, handler.kl1 22-27).
        # Semantics HELD-SOURCE from VPIM (interpreter/
        # klb_body_blt_profile.psl.c 48-120, functions/
        # f_reduce_processor_profiler.psl.c 59-123, 415-533): "turns the
        # processor profile on or off".  Next unbound: wait.  Next {}:
        # the profile off.  Next a vector of at most 7 slots, each 0 or
        # a record (an unbound slot: wait): the slots' records installed
        # (slots past its end 0) and the profile on.  Current: {} if the
        # profile was off, else a new 7-vector of the records installed
        # until now (0 where none).  On PIM/m a slot holds the record
        # itself, a 32-bit string (a vector for log_event), not VPIM's
        # vector of one record per processor of the cluster
        # (converter.kl1 18-27, "MPSI,PIM/m"; process.kl1 116-129):
        # INFERENCE that PIM/m's firmware takes that form.  A 7-vector
        # is a long vector here (vsize; VPIM refuses a long one, which on
        # PIM/m would refuse the profiler's own call): checked by size,
        # INFERENCE.  Illegal input and range overflow are exceptions,
        # refused here (not modelled).  Since 2026-11-30 (owner's
        # decision, "Do recommended") each record is installed as VPIM's
        # firmware installs it, HELD-SOURCE: a copy (VPIM copies a record
        # whose MRB is on, f_MakeWhiteMeasurementRecordOnTempArea_Sub;
        # here always, the same to the caller, whose record is a fresh
        # new_string reached only through Next: server/profiler/
        # process.kl1 set_record), initialised, and the record it
        # replaces terminated (profile_copy, profile_init, profile_terminate,
        # below).  OURS still: nothing is measured while the profile is
        # on (no idle, message or GC events are logged).  The Bluespec
        # core has no processor_profile (refused there, docs/ifs_apps.md 9)
        def elements(nxt):
            return self.unbound_elements(nxt) if self.vsize(nxt) else []

        def f(nxt):
            n = self.vsize(nxt)
            if n is None:
                raise Unimplemented('built-in exception: processor_profile of %r: '
                                    'illegal_input, not modelled' % (nxt,))
            if n > 7:
                raise Unimplemented('built-in exception: processor_profile of %d slots: '
                                    'range_overflow, not modelled' % n)
            new = None
            if n:
                new = [(INT, 0)] * 7
                for i in range(n):
                    w = self.deref(self.taken(self.vbase(nxt) + i))
                    if i in self.PROFILE_SLOTS and not (w[0] & ~1 == INT and w[1] == 0):
                        if not self.profile_record_ok(w, *self.PROFILE_SLOTS[i]):
                            raise Unimplemented('built-in exception: processor_profile slot '
                                                '%d %r: illegal_input, not modelled' % (i, w))
                        new[i] = w
            old = self.profile_record
            # VPIM's order (f_DoProcessorProfileBuiltin_Sub): every new
            # record copied first (f_MakeWhiteMeasurementRecordOnTemp
            # Area_Sub), then Current made (when the profile was on), then
            # slot 6 down to 0 each new record initialised and the one it
            # replaces terminated (f_ReplaceMeasuremetRecordAndCreate
            # CurrentVect_Sub, f_MoveFromTempAreaToMeasurementRecord
            # PointerArea_Sub 672-750); off ({}) too
            if new is not None:
                new = [r if r[0] & ~1 == INT else self.profile_copy(r) for r in new]
            if old is None:
                cur = (VECT0, 0)
            else:
                cur, a = self.vnew(7)
                for i, r in enumerate(old):
                    self.mem[a + i] = r
            for i in range(6, -1, -1):
                if new is not None and new[i][0] & ~1 != INT:
                    self.profile_init(i, new[i])
                if old is not None and old[i][0] & ~1 != INT:
                    self.profile_terminate(i, old[i])
            self.profile_record = None if new is None else tuple(new)
            return [cur]
        self.builtin('processor_profile', [x, y], f, elements=elements)

    def profile_put(self, w, i, v):
        """Element i of a 32-bit string record set to v, in place (the
        firmware's s_Put32BitStringElement)."""
        if not 0 <= i < self.profile_len(w):
            raise Unimplemented('processor_profile: record element %d of %d' % (i, self.profile_len(w)))
        self.mem[w[1] + 1 + i] = (INT, v & 0xffffffff)

    def profile_get(self, w, i):
        return self.mem[w[1] + 1 + i][1]

    def profile_len(self, w):
        return self.string_length(w)[1]

    def profile_copy(self, w):
        """A record's copy, its MRB off (VPIM copies a record whose MRB
        is on, f_CopyStringMRB, f_Copy..VectorMRB; here every record:
        the caller's records are fresh and reached only through Next,
        server/profiler/process.kl1 set_record, so the two are one to
        the caller)."""
        n = self.vsize(w)
        if n is not None:
            c, a = self.vnew(n)
            for k in range(n):
                self.mem[a + k] = self.mem[self.vbase(w) + k]
        else:
            c = self.make_string(32, self.string(w)[1])
        return (c[0] & ~1, c[1])

    def profile_init(self, slot, c):
        """processor_profile's record c for slot, initialised as VPIM's
        firmware initialises it when it installs it (HELD-SOURCE,
        vpim.tar.Z src/functions/f_reduce_processor_profiler.psl.c
        672-750, the s_Init.. routines of structures/
        str_processor_profiler.psl.c), in place.  `now` is
        b_GetCurrentTime, the model's clock (self.timer(), its low 32
        bits, as fire_alarm reads it); the heap top
        s_GetCurrentLogicalHeapTop's, the heap used (heap_size, in
        cells: INFERENCE, VPIM's unit is its address), after the copies
        and Current are made (VPIM's order)."""
        now = self.timer() & 0xffffffff
        if self.PROFILE_SLOTS[slot][0] == 'v':
            # log_event (s_InitLogEventLogMeasurementRecord 1333-1353):
            # every element integer 0
            for k in range(self.vsize(c)):
                self.mem[self.vbase(c) + k] = (INT, 0)
            return
        n = self.profile_len(c)
        if slot == 0:
            # idle (s_InitIdleLogMeasurementRecord 639-668): Offset 3
            # (the PE running: it is executing the built-in; 4 for an
            # idling PE), total running and idling time 0, the start
            # time now
            for k, v in enumerate((3, 0, 0, now)):
                self.profile_put(c, k, v)
        elif slot in (2, 3):
            # the message counts (s_InitMsgCountLogMeasurementRecord
            # 964-974): the 32 elements 0
            for k in range(32):
                self.profile_put(c, k, 0)
        elif slot == 4:
            # local_gc (s_InitLocalGCLogMeasurementRecord 1168-1194):
            # index 5, GC count, GC time and the largest heap top after
            # a GC 0, the start time, the heap top
            for k, v in enumerate((5, 0, 0, 0, now, self.heap_size()[1])):
                self.profile_put(c, k, v)
        elif slot == 6:
            # message_handling_time (s_InitMsgEncDecTimeMeasurementRecord
            # 1561-1574): encode and decode time 0, the start time at 2.
            # PIM/m's record has 2 elements (device.kl1 case(mpsi,pimm)):
            # the start time is written only where there is room
            # (INFERENCE)
            for k in range(min(2, n)):
                self.profile_put(c, k, 0)
            if n > 2:
                self.profile_put(c, 2, now)
        # slot 1, gevc: VPIM does not measure it (a Multi-PSI hardware
        # count, str_processor_profiler.psl.c "GEVC") and writes nothing;
        # PIM/m's firmware for it is lost: the copy as given (OURS)

    def profile_terminate(self, slot, w):
        """The record slot had installed, terminated as VPIM's firmware
        terminates it when it is replaced (HELD-SOURCE, as
        profile_init): idle, local_gc and message_handling_time get
        their stop times; the others nothing.  Idle's and local_gc's
        index then moved past what was written (1, 2), which VPIM's
        does not do (INFERENCE, owner's decision 2026-11-30)."""
        now = self.timer() & 0xffffffff
        if slot == 0:
            # s_TerminateIdleLogMeasurementRecord 670-735, the PE
            # running: the stop time after the last time recorded (or
            # over the last element when the index has overflowed), the
            # time since added to the total running time.  VPIM does not
            # move the index; here it is moved onto the stop time
            # (owner's decision 2026-11-30, "Yes to all"; INFERENCE from
            # PIM/m's reader, server/profiler/converter.kl1 merge_data3
            # 194-199, "Index indicates time of stop", read at the
            # index); not on overflow (the reader takes the last element)
            idx, n = self.profile_get(w, 0), self.profile_len(w)
            if n - 1 > idx:
                prev = self.profile_get(w, idx)
                self.profile_put(w, idx + 1, now)
                self.profile_put(w, 0, idx + 1)
            else:
                prev = self.profile_get(w, n - 1)
                self.profile_put(w, n - 1, now)
            self.profile_put(w, 1, self.profile_get(w, 1) + now - prev)
        elif slot == 4:
            # s_TerminateLocalGCLogMeasurementRecord 1196-1222 with
            # s_GetIndexOfLocalGCLogStart 1236-1249: the stop time and
            # the heap top after the index (on overflow at the length
            # rounded down to 4, less 2).  VPIM does not move the index;
            # here it is moved by 2, onto the heap top (owner's decision
            # 2026-11-30, "Yes to all"; INFERENCE from PIM/m's reader,
            # converter.kl1 get_time1 Gc[Idx-1] the stop time, gc/4
            # Idx >= 7, merge_data4 242-246 the stop at Idx-1 and Idx);
            # not on overflow (the reader takes the last two elements)
            idx, n = self.profile_get(w, 0), self.profile_len(w)
            over = idx >= n - 2
            idx = (n & ~3) - 2 if over else idx + 1
            self.profile_put(w, idx, now)
            self.profile_put(w, idx + 1, self.heap_size()[1])
            if not over:
                self.profile_put(w, 0, idx + 1)
        elif slot == 6 and self.profile_len(w) > 3:
            # s_TerminateMsgEncDecTimeMeasurementRecord 1576-1583: the
            # stop time at 3 (PIM/m's 2 elements have no room: INFERENCE)
            self.profile_put(w, 3, now)

    def profile_record_ok(self, w, kind, lo, hi):
        """A processor_profile record: a string of 32-bit elements or a
        vector, its element count in [lo, hi]."""
        t = w[0] & ~1
        if kind == 'v':
            n = self.vsize(w)
            return n is not None and lo <= n <= hi
        if t != STRG:
            return False
        d = self.mem[w[1]][1]
        typ, words, pad = (d >> 24) & 7, d & 0xffffff, (d >> 27) & 3
        return typ == 5 and lo <= words - pad <= hi

    def i_read_eagerly(self, pc, x, y, z, c16):
        # What the compiler writes for `alternatively.` (library/
        # compiler/indexornot.kl1 compile_one_block: "&code <<=
        # [read_eagerly]").  The clauses after it are tried "not only
        # when the first clause fails but also when it suspends"
        # (TR-483 2.4.4); the instruction itself: "if external
        # references are on the suspension stack, perform Eager Read
        # on them", no branch (TM-1044 s3, alternatively()); both as
        # quoted in docs/literature_gaps.md, lines 1534 and 2259.  One
        # processor has no external references: nothing is done, the
        # variables noted so far stay noted, and the next clause is
        # tried.
        pass

    # ---- the SCSI built-ins --------------------------------------------
    # The firmware that ran them is lost.  What is known: the operand
    # directions (library/compiler/blt.kl1 active_builtin(scsi_init /
    # scsi_command)), the callers (bios/scsi/scsi_handler.kl1 =
    # scsi:create/2, command_executer/2 in the image; scsi_common.kl1,
    # scsi_processor.kl1) and the stand-in for a machine without the
    # built-ins, bios/scsi/scsi_blt.kl1, which is also in the IPL image
    # (scsi_builtin:scsi_init/3 at cell 13952).  The device is a Python
    # object, Machine.fep (ref/pimm/fep.py): NOT machine state.  On the
    # core: bsv/PimmScsiBox.bsv, the device on a port (lockstep_scsi.py).
    def i_scsi_init(self, pc, x, y, z, c16):
        # scsi_init(^Obj, ^TargetInterruptVector, ^Info): three
        # outputs, so it never waits.  OURS, all three values, taken
        # from the stand-in (scsi_blt.kl1: "SCSI_Obj = 1,
        # TargetInterruptVector = {0,0,0}, Info = {16000,8,4,0}").
        # What the callers need: Obj bound (scsi:object_manager/2
        # waits for it), Info a vector of four with integers at 0 (the
        # largest transfer: scsi_fep_module makes its packet buffers
        # that long) and 2.
        if getattr(self, 'fep', None) is None:
            raise Unimplemented('scsi_init: no device attached')
        self.reg[x] = (INT, 1)
        # the buffer size is the device's: asked here (a bench's tape)
        size = self.fep.MAX_BUFFER
        self.event('B init')
        self.scsi_tape.append(('init', size))
        for r, elems in ((y, (0, 0, 0)), (z, (size, 8, 4, 0))):
            w, a = self.vnew(len(elems))
            for k, e in enumerate(elems):
                self.mem[a + k] = (INT, e)
            self.reg[r] = (w[0] & ~1, w[1])      # the only reference: MRB off

    def i_scsi_command(self, pc, x, y, z, c16):
        # scsi_command(Obj, {Unit, LUN, CDB, Length, Dir, Buffer, 0},
        # ^Data, ^TransferredLength, ^Id, ^Result, ^NewObj): seven
        # registers, the last four in the next cell (klb_opr.kl1 r7).
        # From the callers: Dir 0 none, 1 out, 2 in; Result 0 is
        # success (scsi_common:analyze_scsi_command_result/7); Data is
        # an 8-bit string the caller uses as its next buffer
        # (scsi_fep_module:next_send/7, receive_packet*/9), so it is
        # the WHOLE buffer with the bytes received written in (a copy
        # here; the same string for a command that receives nothing).
        # OURS:
        #  - it waits for every element of the vector, as
        #    string_operation waits for its vector's.  Run only by
        #    lockstep_scsi.py ("element"): in the IPL's runs the
        #    elements were all bound when the command was made;
        #  - Id is the count of commands so far (no caller reads it);
        #  - NewObj is Obj;
        #  - a command the device cannot finish yet (a RECEIVE with no
        #    reply made: the IPL asks for the reply when it queues the
        #    request, not when the request has gone) gives Id and
        #    NewObj at once and leaves Data, TransferredLength and
        #    Result unbound until the device has the reply, since the
        #    next command (the SEND) is only issued once NewObj is
        #    bound.  The waiting commands are in Python
        #    (self.scsi_waiting), not in memory.
        # The seventh element (0 from every caller) is not understood
        # and must be the integer 0.
        r7 = self.cells[pc + 1][1]
        regs = [x, y, z, r7 >> 24, r7 >> 16 & 255, r7 >> 8 & 255, r7 & 255]

        def f(obj, v):
            if getattr(self, 'fep', None) is None:
                raise Unimplemented('scsi_command: no device attached')
            if self.vsize(v) != 7:
                raise Unimplemented('scsi_command on %r' % (v,))
            e = [self.deref(self.taken(self.vbase(v) + i)) for i in range(7)]
            unit, lun, length, direction = (self.need_int(e[i]) for i in (0, 1, 3, 4))
            cs, cdb = self.need_string(e[2])
            bs, buf = self.need_string(e[5])
            if cs != 8 or bs != 8 or self.need_int(e[6]) != 0 or not 0 <= length <= len(buf):
                raise Unimplemented('scsi_command arguments %r' % (e,))
            # cdbw: the CDB's string, kept for a checkpoint of a waiting
            # command (lockstep_shell.py gives it to the core, whose
            # waiting list holds the cells); not read here
            cmd = dict(unit=unit, lun=lun, cdb=cdb, length=length, dir=direction, buf=buf,
                       word=e[5], cdbw=e[2])
            ident = (INT, self.scsi_commands)
            self.scsi_commands += 1
            done = self.scsi_do(cmd)
            if done is None:
                cmd['outs'] = [self.new_var() for _ in range(3)]
                self.scsi_waiting.append(cmd)
                self.scsi_deferred += 1
                done = cmd['outs']
            else:
                self.scsi_poll()      # the device has moved
            return [done[0], done[1], ident, done[2], obj]
        self.builtin('scsi_command', regs, f, elements=lambda obj, v: (
            self.unbound_elements(v) if self.vsize(v) == 7 else []))
        return pc + 2

    def scsi_poll(self):
        """Give the device the commands that wait for it again, oldest
        first; the outputs of one that finishes are bound (waking
        whatever waits for them).  Returns how many finished.  Called
        after any command that finishes, and by a bench when the
        machine has nothing left to run (the device's interrupt, as
        it were)."""
        n = 0
        for c in list(self.scsi_waiting):
            got = self.scsi_do(c)
            if got is not None:
                self.scsi_waiting.remove(c)
                for var, w in zip(c['outs'], got):
                    self.unify(var, w)
                n += 1
        return n

    def scsi_do(self, cmd):
        """Give the command to the device: (Data, TransferredLength,
        Result) words, or None if the device cannot finish it yet.
        Each call is one B line in the trace (what the core puts on the
        bus) and one entry of the device tape (what it is answered)."""
        out = bytes(cmd['buf'][:cmd['length']])
        self.event('B %d %d %s %d %d%s' % (cmd['unit'], cmd['lun'], bytes(cmd['cdb']).hex(),
                                           cmd['dir'], cmd['length'],
                                           ' ' + out.hex() if cmd['dir'] == 1 and out else ''))
        self.fep.ticks = self.timer()     # the FEP's time of day follows the clock
        got = self.fep.command(cmd['unit'], cmd['lun'], bytes(cmd['cdb']), cmd['length'],
                               cmd['dir'], out)
        self.scsi_tape.append(got)
        if got is None:
            return None
        result, data = got
        word = cmd['word']
        if data:
            if len(data) > cmd['length']:
                raise RuntimeError('the device gave %d bytes for %d' % (len(data), cmd['length']))
            word = self.make_string(8, list(data) + cmd['buf'][len(data):])
        n = len(data) if cmd['dir'] == 2 else cmd['length']
        return [word, (INT, n), (INT, result)]


def predicate(im, module, pred):
    for m in im.mods:
        if m['name'] == module:
            for n, _ln, addr in m['preds']:
                if n == pred:
                    return addr
    raise KeyError('%s:%s' % (module, pred))
