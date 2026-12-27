#!/usr/bin/env python3
"""The reference models alone, one PE (pimm.py) and the multi-PE model
(pimm_pe.py, a System of one PE): the IFS sweep's one-row model stops
of 2026-11-28 (docs/ifs_apps.md 4), after ref_prio_list.py's.

    python3 ref/pimm/ref_ifs_stops.py      ends `ref ifs stops: PASS ...`

1. `clause_info` (dpool: `clause_info at ..`), 23:1B c24, one cell
   (library/assembler/inst_tab.kl1 29, klb_opr.kl1 50-54; the
   firmware's decode table has an entry, asm/psdpim.py --table 3; in
   dpool.sav the next instruction one cell on).  The compiler writes it with
   compile:profile on, before a clause's execute or proceed
   (library/compiler/com3.kl1 315-331): the committed clause's number,
   reported only in a trace exception's DebugInfo (PIMOS manual
   e-shoen.tex 691-693).  No goal is traced here: it does nothing
   (INFERENCE).
2. `Goal@node(P)` of more than 11 arguments with P unbound (mmi:
   `enqueue_goal_to_processor (7, ..), 13 arguments`).  The stubs
   to_processor N go to 11 (asm/pimm_stubs.py TO_PROCESSOR_MAX, a fixed
   table), so the goal waits packed on to_processor 11 with the code
   word the 2-vector {code, arity} (OURS, pimm.py
   i_enqueue_goal_to_processor and to_processor_goal), and the 11th
   slot is spread when P is bound; with P an integer the goal is
   spread and made at once, as enqueue_goal makes it.
3. A body unification of two null vectors {} (gdcc, its query in
   GDCC's window: `unify of (17, 0) and (16, 0)`): unified, nothing to
   compare (the size, 0, is in the tag), as VPIM's active unification
   of two vectors of one size unifies their elements, here none
   (functions/f_reduce_active_unify.psl.c 446-471).

4. `processor_profile` (p_chal, its shell.com's `rmonitor &`:
   `processor_profile at ..`, 2026-11-30), 22:FC r_r, processor_profile(
   Next, ^Current): the profile on with Next's records installed, off
   with {}; Current {} if it was off, else the 7-vector of the records
   installed until now (VPIM klb_body_blt_profile.psl.c, functions/
   f_reduce_processor_profiler.psl.c; the record shape PIM/m's,
   server/profiler/converter.kl1 18-27; pimm.py i_processor_profile).
   Since 2026-11-30 each record is installed as VPIM's firmware
   installs it (HELD-SOURCE, f_MoveFromTempAreaToMeasurementRecord
   PointerArea_Sub 672-750 and the s_Init../s_Terminate.. routines of
   structures/str_processor_profiler.psl.c): a copy, initialised (idle
   {3, 0, 0, Now, ..}, the message counts 32 zeros, local_gc {5, 0, 0,
   0, Now, HeapTop, ..}, log_event zeros, message_handling_time {0, 0}
   (PIM/m's 2 elements: VPIM's start time at 2 has no room), gevc as
   given), and the record it replaces terminated (idle: the stop time
   after its index, the run time added; local_gc: the stop time and
   heap top after its index, or at the length rounded down to 4 less 2
   when it has overflowed).  Since 2026-11-30 (owner's decision, "Yes
   to all") the index is then moved past what terminate wrote, idle's
   by 1 and local_gc's by 2, not on overflow: INFERENCE from PIM/m's
   reader (server/profiler/converter.kl1 get_time1, gc/4, merge_data3
   194-199, merge_data4 242-246); VPIM's terminate does not move it.  The clock is set well off 0 (tick_skip)
   so that a time not written shows.
5. `set_vector_element`'s exception (p_chal_gdcc3: `built-in exception:
   set_vector_element`, 2026-11-30): reported to the shoen as PIM/m's
   firmware gives it (pimm.py Machine.builtin_exception: Info {Pe, Pos,
   Mod, Offs, ArgV}, PIMOS kernel/builtin/excpt_tbl.kl1 36-117, kept
   after the comparison with the IPL image's translator, 2026-11-30,
   docs/ifs_apps.md 8; the
   kinds and their order VPIM's, klb_body_blt_struct.psl.c 487-640):
   Position not an integer illegal_input at 2, negative or past the end
   out_of_bounds at 2, Vector not a vector (or {}) illegal_input at 1;
   Old and V1 fresh variables, in ArgV too; the handler's goal waits.
6. The guard `complement` (colodex's test_ex:t: `complement at ..`,
   2026-12-15), 23:ED r_r, complement(Integer, ^NewInteger): every bit
   inverted; a non-integer fails the guard, an unbound one is waited on
   (PIMOS manual e-builtin.tex 405-419; the firmware model's routine,
   ref/pimf/arith.py complement_3b20, itself SYNTHETIC from the manual:
   VPIM deleted kblt_integer_complement, so the manual is the contract).
7. A merger's input unified with a variable goals wait on (ppss's
   andor_top:go: `a variable goals wait on bound to a merger input`,
   2026-12-27): a unifier of the two waits on the variable (HELD-SOURCE,
   VPIM functions/f_reduce_merger_unify.psl.c
   f_Unify_MGHOK_HookGrp_Sub; pimm.py merger_wait).  The input O's
   merger has, V the variable, W the goal V waits with (R = V):
     var     V = input: V := [1] gives O = [1], closed, and R = [1]
     input   input = V, the same
     shared  V = input, the input reached MRB on: its cell is the path
             to V (HELD-SOURCE, the routine's (i)), a new input cell
     tail    input = [1 | V]: V := [2] gives O = [1, 2], closed
   ref/native's is the same code (ppss ends alike on both).
8. A variable bound through a path with its MRB on (rodin_run on 8 PEs:
   a false `Deadlock occurred. [unify(HOOKo,VOID)]`, 2026-12-27), on
   pimm_pe.py: its value is marked, the OR of the two (HELD-SOURCE,
   VPIM f_IfSuccessActUnifyWithPtrMRBX, PDSS unify.c), so what the
   other, unmarked reference reaches is not taken for held once; an
   unmarked path leaves the value as it is; an integer is never marked.
   pimm.py leaves the value unmarked (bind_marks, off with the core): its
   part checks that, so that turning it on is seen.
   Injections, OBSERVED (2026-12-27, a private copy; FAIL parts on both
   models): bind refusing as before: var, shared (4); the MRB not looked
   at: shared (2); the tail refused: tail (2); the unifier made ready,
   not waiting: every part, one goal waiting and not two (8).  bind
   without part 8's rule: `marked path` on pimm_pe (1); marking whatever
   the path: 13, part 5's vectors and `unmarked path` on both among them.

The code, cells in the heap of a bare machine of each model:
  c(R, S) :- true | R = 1, S = 2, with clause_info before each unify:
      clause_info 3; get_integer r0, 1; clause_info 4; get_integer r1, 2;
      proceed
  q(P, V) :- true | t(1, .., 10, V)@node(P)   (V the packed vector of
      t's 11th to 13th arguments, {11, 12, R}):
      set_integer 1..10, 1..10; set_value 11, r1;
      enqueue_goal_to_processor r0, @t (arity 13); proceed
  t(A1, .., A10, A11, A12, R) :- true | A1 = 1, A10 = 10, A11 = 11,
      A12 = 12, R = 1: get_integer r0, 1; r9, 10; r10, 11; r11, 12;
      r12, 1; proceed
  e(P, V) :- true | u(1, .., 10, V)@node(P), arity 11 (V a vector in
      the 11th slot, NOT packed): u(.., A11) :- true | A11 = 11:
      get_integer r10, 11; proceed
  g(X, Y) :- true | X = Y: get_value r1, r0
  p(N, C) :- true | processor_profile(N, C0), C = C0, below the heap:
      processor_profile r0, r2; get_value r2, r1; proceed
  k(X, R) :- complement(X, Y) | R = Y, else suspend:
      try_me_else L; complement r0, r2; get_value r2, r1; proceed;
      L: suspend 2, k
  s(V, I, New, Old, V1) :- true | set_vector_element(V, I, Old, New, V1),
      in a module of its own in the heap (place_module):
      set_vector_element r0, r1, r2, r5, r6; get_value r5, r3;
      get_value r6, r4; proceed
The parts, worked by hand:
  c(R, S)                      R = 1, S = 2, one reduction
  q(0, {11, 12, R})            R = 1 at once
  q(P, {11, 12, R})            waits on P (R unbound); P = 0: R = 1
  q(P, {11, 13, R})            P = 0: t fails (A12 = 12 against 13)
  e(P, {11, 12, 13})           P = 0: u fails (A11 the vector, not 11:
                               an 11-argument goal is not spread)
  g({}, {}) g({}, {} MRB on)   unified
  g({}, {a}) g({}, a)          fail
  p({}, C)                     C = {}, the profile off
  p({Idle, Gevc, Enc, Dec, Gc, Log, Mes}, C)   C = {} (it was off); on
                               (Gevc of 4 and Mes of 2: PIM/m's sizes),
                               the records installed copies, initialised
                               at T1 (Idle {3, 0, 0, T1, 5, 6, 7}, Gc
                               {5, 0, 0, 0, T1, H1, 17, 18}, Enc and Dec
                               32 zeros, Log {0, 0}, Mes {0, 0}, Gevc as
                               given); the caller's records untouched
  p({Idle, 0}, C) at T2        C = the seven records of the call before,
                               terminated: Idle {4, T2-T1, 0, T1, T2, 6,
                               7}, Gc {7, 0, 0, 0, T1, H1, T2, H2} (the
                               index past the stop: 3+1, 5+2)
  p({}, C) at T3               C = {Idle', 0, 0, 0, 0, 0, 0}, Idle' {4,
                               T3-T2, 0, T2, T3, 6, 7}; off
  p({0, 0, 0, 0, Gc of 6}, C) at T4, p({}, C) at T5   C = {0, 0, 0, 0,
                               {5, 0, T5, H5, T4, H4}, 0, 0} (the stop
                               overflowed: written at 2, the index not
                               moved)
  p(P, C)                      waits on P; P = {}: C = {}
  p({X, 0}, C)                 waits on X; X = 0: C = {}, on, all slots 0
  p({a}), p(8 slots), p({Idle of 16-bit elements}), p({Idle of 5}),
    p({0, 0, 0, 0, 0, {0}}) (log_event of 1), p({.., Mes of 1}), p(a)
                               refused, `built-in exception` (illegal
                               input or range overflow, not modelled)
  p({Idle}, C), a collection, p({}, C)   C = {Idle, 0, ..}, Idle's
                               elements kept, initialised and
                               terminated (the records a root,
                               pimm_gc.py run)
  s({1,2,3}, 1, x) in a shoen  Old = 2, V1 = {1, x, 3}, no report
  s({1,2,3}, 3, x), s({1,2,3}, -1, x)   the shoen's report {2, 2, {0, 2,
                               Mod, Offs, {V, I, x, Old, V1}}, NewCode,
                               NewArgv} (out_of_bounds at 2), Mod the
                               module, module_element(Mod, Offs - 1) the
                               instruction, Old and V1 unbound and the
                               caller's; the handler's goal waits
  s(a, 0, x), s({}, 0, x)       {2, 0, {0, 1, ..}, ..} (illegal_input at 1)
  s({1}, a, x)                  {2, 0, {0, 2, ..}, ..} (illegal_input at 2)
  k(5, R) k(0, R) k(-1, R) k(2^31-1, R)   R = -6, -1, 0, -2^31
  k(a, R)                      fails
  k(X, R)                      waits on X; X = 7: R = -8
  s({1,2,3}, 3, x) in a shoen whose mask lacks bit 18, and outside a
      shoen                     refused, `an exception (tag 40000) no
                               shoen accepts`
  q(P, {11, 12, R}) parked, a collection (pimm_gc.collect; q and t
      placed below the heap, a ready goal holding P and R the root),
      then P = 0                R = 1: the packed code word's code
                               relocated (pimm_gc.py fix_record)

Observed fault injections (each into a private copy of ref/pimm/pimm.py
or pimm_gc.py,
this script run on it, the copy restored from a backup and cmp'd,
2026-11-28; the failures listed are all of them):
  clause_info not there (the sweep's    c(R, S) refused, `clause_info at
    stop)                               ..`, each model (2 lines)
  clause_info two cells long            c(R, S): R and S unbound (each
                                        get_integer after it skipped),
                                        each model (2 lines)
  the old refusal (unbound P, n > 11)   the three q(P) parts refused, `13
                                        arguments`, each model (6 lines)
  the packed slot not spread when P     q(P, {11, 12, R}), P = 0, and the
    is bound (the args as parked)       collection part: t fails, `unify`
                                        of the vector with 11 (its r10),
                                        each model (4 lines; the
                                        {11, 13, R} part fails either way)
  an 11-argument goal's vector spread   e(P), P = 0: u succeeds, each
    too                                 model (2 lines)
  null vectors not unified (the old     g({}, {}) and g({}, {} MRB on)
    refusal)                            refused, `unify of (16, 0) and
                                        (16, 0)`, each model (4 lines)
  null vectors: the MRB compared        g({}, {} MRB on) fails, each
                                        model (2 lines)
  pimm_gc.py: the packed code word      the collection part: `pc .. is not
    relocated as an integer code        an instruction` (the vector's
    (the old rule)                      address taken for the code), each
                                        model (2 lines)
processor_profile (2026-11-30, after the slot sizes of PIM/m and BEFORE the records were
installed as VPIM's firmware installs them: re-run counts below; the same way, by a script that restores
each file from a backup and cmp's it; the failures listed are all):
  i_processor_profile not there (the    every p part refused, `processor_
    sweep's stop)                       profile at ..`, each model (28
                                        lines)
  Current the records just given (old  p(7 records), p({Idle, 0}), p({}),
    and new swapped)                    p({X, 0}) and the collection part,
                                        each model (10 lines)
  no wait on an unbound slot           p({X, 0}) refused, illegal_input
                                        (the slot an unbound variable),
                                        each model (2 lines)
  7 slots refused (VPIM's long-vector  p(7 records) and p({.., Mes of 1})
    rule; here 7 is a long vector)      refused range_overflow, and so
                                        p({Idle, 0}) gives {}, each model
                                        (6 lines)
  the slots' records unchecked         p({a}), p({16-bit Idle}), p({Idle
                                        of 5}), p(log_event of 1), p({..,
                                        Mes of 1}) answered, each model
                                        (10 lines)
  pimm_gc.py: the records not roots    the collection part, `KeyError`
                                        (the record left in the from-space),
                                        each model (2 lines)
processor_profile's record installation (2026-11-30, VPIM's firmware's;
each into a private copy of ref/pimm/pimm.py, restored from a backup and
cmp'd; the failures listed are all, line counts both models):
  init absent (the records as given)   7 records installed, {Idle, 0}
                                        terminated, {} then off, the Gc of
                                        6 overflow, the collection part
                                        (10)
  local_gc index 0 (the sweep's old    7 records installed, {Idle, 0}
    stop)                               terminated, the Gc of 6 overflow
                                        (6)
  idle Offset 4 (an idling PE)         7 records installed, {Idle, 0}
                                        terminated, {} then off, the
                                        collection part (8)
  idle start time not written          the same four (8)
  terminate absent                     {Idle, 0} terminated, {} then off,
                                        the Gc of 6 overflow, the
                                        collection part (8)
  local_gc's overflowed stop written   the Gc of 6 overflow (refused,
    after the index                     element 6 of 6), and so pp(P),
                                        P = {} and pp({X, 0}), X = 0 (6)
  no copy (installed in place)         the caller's records untouched,
                                        {Idle, 0} terminated (4)
  pimm_gc.py: the records not roots    the collection part, KeyError (2)
The earlier processor_profile injections re-run on it (the same way,
2026-11-30): i_processor_profile not there, every p part (32); Current
the records just given, {Idle, 0} terminated (2); no wait on an unbound
slot, pp({X, 0}) waiting (2); 7 slots refused, 7 records installed and
{} (was off), {.., Mes of 1}, {Idle, 0} terminated (8); the slots
unchecked, the five refusal parts (10).
processor_profile's terminate moving the index (2026-11-30, owner's
decision "Yes to all"; the same way, into ref/pimm/pimm.py restored from
a backup and cmp'd; the failures listed are all, both models):
  idle's index not moved (VPIM's)      {Idle, 0} terminated, {} then off,
                                        the collection part (6)
  idle's index moved by 2              the same three (6)
  local_gc's index not moved (VPIM's)  {Idle, 0} terminated (2)
  local_gc's index moved by 1          {Idle, 0} terminated (2)
  local_gc's index moved on overflow   the Gc of 6 overflow (2)
set_vector_element's exception (2026-11-30, the same way, into a private
copy of ref/pimm, restored from a backup and cmp'd; the failures listed
are all, parts named once for both models):
  the old refusal                       s({1,2,3}, 3), s({1,2,3}, -1),
                                        s(a, 0), s({}, 0), s({1}, a)
                                        refused; the mask and root parts
                                        refused with the old text, each
                                        model (14 lines)
  out_of_bounds numbered 1             s({1,2,3}, 3), s({1,2,3}, -1) the
    (range_overflow)                    number; the mask and root parts
                                        the tag (20000), each model (8)
  a non-vector at 0 (VPIM's 0-origin)  s(a, 0), s({}, 0), each model (4)
  Old not a fresh variable in ArgV     the five reported parts, each
                                        model (10)
  Offs one on                          the five reported parts (the
                                        instruction not at Offs - 1),
                                        each model (10)
the guard complement (2026-12-15, the same way, into a private copy of
ref/pimm/pimm.py restored from a backup and cmp'd; the failures listed
are all, both models):
  i_complement absent (colodex's       every k part refused, `complement
    stop)                               at ..` (12 lines)
  negate, not invert                   the four values and X = 7 (10)
  the result to the z field            k(5), k(0), k(2^31-1) and X = 7
                                        (8; k(-1)'s 0 matches by chance)
  an unbound X not noted               k(X, R) fails, not waiting (2)
9. `copy_string_elements` (argus_v's utility8: `copy_string_elements at
   ..`, 2026-12-26), 22:D7 r7: the PIMOS manual's (e-builtin.tex).
   Injections, OBSERVED (private copies of pimm.py, both models each):
   absent: all 8 parts but the bind after the wait (7); P2 ignored:
   c(3, 2, 1) and P = 1; N1 is S1: c(0, 3, 0), c(3, 2, 1) and P = 1;
   N2 is S1: the three values; no range check: past S1, past S2; no
   width check: two widths.  ref/native's is tests/tiny.rs.
10. The guard `or` (logisim's table_cmp: `or at ..`, 2026-12-26), 23:EB
   r_r_r, or(Integer1, Integer2, ^NewInteger) (PIMOS manual, e-builtin.tex).
   Injections, OBSERVED (as 7's): absent: 6 parts; `and` for `or`: three
   values and Y = 7; exclusive or: o(5, 3, R).
13. `string_operation` on a vector of four (kappa_p's `string_operation 3
   on ..`, 2026-12-26), 22:B0: shifting_string_operation (PIMOS manual,
   e-builtin.tex; compiler/blt.kl1:935 the vector {Pos1, Str1, Len, Pos2};
   VPIM f_ShiftingStringOpe_Sub), each element read before it is replaced.
   ref/native's is tests/tiny.rs.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'asm'))
import pimm  # noqa: E402
import pimm_gc  # noqa: E402
import pimm_pe  # noqa: E402

I = lambda v: (pimm.INT, v & 0xffffffff)           # noqa: E731
KLB = 0x23


def klb(op, x=0, y=0, c16=0):
    return (KLB, op << 24 | x << 16 | (y << 8 if y else c16 & 0xffff))


CCODE = [(KLB, 0x1b << 24 | 3),              # clause_info 3
         klb(0xb9, 0, c16=1),                # get_integer r0, 1
         (KLB, 0x1b << 24 | 4),              # clause_info 4
         klb(0xb9, 1, c16=2),                # get_integer r1, 2
         klb(0x60)]                          # proceed
CNAMES = ['clause_info', 'get_integer', 'clause_info', 'get_integer', 'proceed']

QCODE = ([klb(0x11, k, c16=k) for k in range(1, 11)]       # set_integer k, k
         + [klb(0x14, 11, 1),                             # set_value 11, r1
            klb(0x65, 0, c16=1),                          # enqueue_goal_to_processor r0, @t
            (KLB, 13 << 24),                              # its arity
            klb(0x60),                                    # proceed
            klb(0xb9, 0, c16=1),                          # t: get_integer r0, 1
            klb(0xb9, 9, c16=10),                         # get_integer r9, 10
            klb(0xb9, 10, c16=11),                        # get_integer r10, 11
            klb(0xb9, 11, c16=12),                        # get_integer r11, 12
            klb(0xb9, 12, c16=1),                         # get_integer r12, 1
            klb(0x60)])                                   # proceed
QNAMES = ['set_integer'] * 10 + ['set_value', 'enqueue_goal_to_processor', None, 'proceed'] \
    + ['get_integer'] * 5 + ['proceed']
ECODE = ([klb(0x11, k, c16=k) for k in range(1, 11)]
         + [klb(0x14, 11, 1),                             # set_value 11, r1
            klb(0x65, 0, c16=1),                          # enqueue_goal_to_processor r0, @u
            (KLB, 11 << 24),                              # arity 11
            klb(0x60),
            klb(0xb9, 10, c16=11),                        # u: get_integer r10, 11
            klb(0x60)])
ENAMES = ['set_integer'] * 10 + ['set_value', 'enqueue_goal_to_processor', None, 'proceed',
                                 'get_integer', 'proceed']
GCODE = [klb(0xbc, 1, 0),                   # get_value r1, r0
         klb(0x60)]                          # proceed
GNAMES = ['get_value', 'proceed']
NULLV = (pimm.VECT0, 0)                     # {} (put_vector_0's word)
PCODE = [(0x22, 0xfc << 24 | 0 << 16 | 2 << 8),  # processor_profile r0, r2
         klb(0xbc, 2, 1),                   # get_value r2, r1
         klb(0x60)]                          # proceed
PNAMES = ['processor_profile', 'get_value', 'proceed']


def pe():
    return pimm_pe.System(pimm.Machine(), 1).pes[0]


def place(m, code, names):
    a = m.alloc(len(code))
    for i, c in enumerate(code):
        m.mem[a + i] = c
    pc = a - m.load
    got = [m.opname(pc + i) for i, n in enumerate(names) if n]
    assert got == [n for n in names if n], got
    return pc


def place_static(m, code, names):
    """code below the heap, past the image and the stubs (where the
    collector leaves it: pimm_gc.where 'static'), for the collection
    part: code in the heap would need a module around it"""
    at = getattr(m, '_static', len(m.cells) + 64)
    m._static = at + len(code)
    assert m._static < pimm.HEAP
    for i, c in enumerate(code):
        m.mem[m.load + at + i] = c
    got = [m.opname(at + i) for i, n in enumerate(names) if n]
    assert got == [n for n in names if n], got
    return at


def check_gc(name, make):
    """q(P, {11, 12, R}) parked, a collection, then P = 0: R = 1, the
    packed code word relocated (pimm_gc.py fix_record)"""
    m = make()
    q = place_static(m, QCODE, QNAMES)
    pr = place_static(m, [klb(0x60)], ['proceed'])
    p, r = m.new_var(), m.new_var()
    out = go(m, q, [p, vector(m, [I(11), I(12), r])])
    if not (out or '').startswith('Suspend'):
        return [(name, 'gc: q(P) waiting', out)]
    m.record(pimm.READY, pr, [p, r])          # the root holding P and R
    pimm_gc.collect(m)
    g = m.rq
    p, r = m.mem[g + pimm.G_ARGS], m.mem[g + pimm.G_ARGS + 1]
    m.unify(p, I(0))
    out = go(m, None, [])
    if out is not None or term(m, r) != 1 or m.gc_counts.get('to_processor_packed') != 1:
        return [(name, 'gc: q(P) parked, collected, P = 0', term(m, r), out,
                 m.gc_counts.get('to_processor_packed'))]
    return []


def term(m, w):
    w = m.deref(w)
    return None if m.unbound(w) else m.term(w)


def go(m, pc, args):
    """run to the end; the refusal's or the failure's text, or None"""
    try:
        m.run(pc, args)
    except pimm.Unimplemented as e:
        return 'refused: %s' % e
    except pimm.Fail as e:
        return 'failed: %s' % e
    except Exception as e:      # Suspend: goals left waiting
        return '%s: %s' % (type(e).__name__, e)
    return None


def vector(m, cells):
    w, a = m.vnew(len(cells))
    for i, c in enumerate(cells):
        m.mem[a + i] = c
    return w


def check(name, make):
    bad = []
    m = make()
    c = place(m, CCODE, CNAMES)
    r, s = m.new_var(), m.new_var()
    red = m.reductions
    out = go(m, c, [r, s])
    if out is not None or term(m, r) != 1 or term(m, s) != 2 or m.reductions - red != 1:
        bad.append((name, 'c(R, S)', term(m, r), term(m, s), m.reductions - red, out))

    q = place(m, QCODE, QNAMES)
    r = m.new_var()
    out = go(m, q, [I(0), vector(m, [I(11), I(12), r])])
    if out is not None or term(m, r) != 1:
        bad.append((name, 'q(0, {11, 12, R})', term(m, r), out))
    for label, k12, want, fails in (('q(P, {11, 12, R})', 12, 1, False),
                                    ('q(P, {11, 13, R})', 13, None, True)):
        p, r = m.new_var(), m.new_var()
        out = go(m, q, [p, vector(m, [I(11), I(k12), r])])
        if not (out or '').startswith('Suspend') or term(m, r) is not None:
            bad.append((name, label + ', waiting', term(m, r), out))
            continue
        m.unify(p, I(0))
        out = go(m, None, [])
        if term(m, r) != want or (out is not None and out.startswith('failed')) != fails \
                or (out is not None and not fails):
            bad.append((name, label + ', P = 0', term(m, r), out))

    e = place(m, ECODE, ENAMES)
    p = m.new_var()
    out = go(m, e, [p, vector(m, [I(11), I(12), I(13)])])
    if not (out or '').startswith('Suspend'):
        bad.append((name, 'e(P), waiting', out))
    else:
        m.unify(p, I(0))
        out = go(m, None, [])
        if not (out or '').startswith('failed'):
            bad.append((name, 'e(P), P = 0: u must fail', out))

    g = place(m, GCODE, GNAMES)
    for label, x, y, fails in (('g({}, {})', NULLV, NULLV, False),
                               ('g({}, {} MRB on)', NULLV, (NULLV[0] | 1, 0), False),
                               ('g({}, {a})', NULLV, vector(m, [(pimm.ATOM, 0x55)]), True),
                               ('g({}, a)', NULLV, (pimm.ATOM, 0x55), True)):
        out = go(m, g, [x, y])
        if (out is not None and out.startswith('failed')) != fails \
                or (out is not None and not fails):
            bad.append((name, label, out))
    return bad


def record(m, n, size, first=1):
    """a measurement record: a string of n 32-bit elements first, first+1, .."""
    return m.make_string(size, list(range(first, first + n)))


def check_profile(name, make):
    """processor_profile(Next, ^Current), p(N, C): processor_profile(N,
    C0), C = C0, part 4 of the header"""
    bad = []
    m = make()
    pp = place_static(m, PCODE, PNAMES)

    def call(nxt):
        c = m.new_var()
        return go(m, pp, [nxt, c]), c

    zeros = (0,) * 7

    def now():
        return m.timer() & 0xffffffff

    # the clock well off 0, so that a time not written shows (the
    # instructions of one call are fewer than a tick, 423)
    m.tick_skip = 0x12345
    out, c = call(NULLV)
    if out is not None or term(m, c) != () or m.profile_record is not None:
        bad.append((name, 'pp({}) off', out, term(m, c)))
    # the sizes PIM/m's profiler asks (device.kl1 case(mpsi,pimm)):
    # gevc 4, message_handling_time 2; the message counts 32
    idle, gc, mes = record(m, 7, 32), record(m, 8, 32, 11), record(m, 2, 32, 21)
    gevc, log = record(m, 4, 32, 31), vector(m, [I(5), I(6)])
    enc, dec = record(m, 32, 32, 41), record(m, 32, 32, 81)
    given = [term(m, r) for r in (idle, gevc, enc, dec, gc, log, mes)]
    out, c = call(vector(m, [idle, gevc, enc, dec, gc, log, mes]))
    t1, h1 = now(), m.heap_size()[1]
    if out is not None or term(m, c) != ():
        bad.append((name, 'pp(7 records): {} (was off)', out, term(m, c)))
    # installed as VPIM's firmware installs them (pimm.py profile_copy, profile_init):
    # copies, initialised; the caller's records untouched
    inst = m.profile_record and tuple(term(m, r) for r in m.profile_record)
    want = ((32, [3, 0, 0, t1, 5, 6, 7]), (32, [31, 32, 33, 34]), (32, [0] * 32),
            (32, [0] * 32), (32, [5, 0, 0, 0, t1, h1, 17, 18]), (0, 0), (32, [0, 0]))
    if inst != want:
        bad.append((name, 'pp(7 records): installed initialised', inst, want))
    if [term(m, r) for r in (idle, gevc, enc, dec, gc, log, mes)] != given:
        bad.append((name, 'pp(7 records): the caller\'s records untouched'))
    m.tick_skip += 100
    out, c = call(vector(m, [idle, I(0)]))
    t2, h2 = now(), m.heap_size()[1]
    # the records replaced, terminated (pimm.py profile_terminate): idle's
    # stop time after its index (3), the run time added, the index moved
    # onto it (4); local_gc's stop time and heap top after its index (5),
    # the index moved by 2 (7: INFERENCE, owner 2026-11-30); the others
    # as installed
    want = ((32, [4, t2 - t1, 0, t1, t2, 6, 7]), (32, [31, 32, 33, 34]), (32, [0] * 32),
            (32, [0] * 32), (32, [7, 0, 0, 0, t1, h1, t2, h2]), (0, 0), (32, [0, 0]))
    if out is not None or term(m, c) != want or t2 - t1 < 100:
        bad.append((name, 'pp({Idle, 0}): the seven records back, terminated', out,
                    term(m, c), want))
    m.tick_skip += 100
    out, c = call(NULLV)
    t3 = now()
    if out is not None or term(m, c) != ((32, [4, t3 - t2, 0, t2, t3, 6, 7]),) + zeros[1:] \
            or m.profile_record is not None:
        bad.append((name, 'pp({}): {Idle, 0, ..}, then off', out, term(m, c)))
    # local_gc of 6 (VPIM's least): its stop overflows (s_GetIndexOf
    # LocalGCLogStart: the length rounded down to 4, less 2, so 2)
    out, c = call(vector(m, [I(0)] * 4 + [record(m, 6, 32, 51)]))
    t4, h4 = now(), m.heap_size()[1]
    m.tick_skip += 100
    out2, c = call(NULLV)
    t5, h5 = now(), m.heap_size()[1]
    if out or out2 or term(m, c) != zeros[:4] + ((32, [5, 0, t5, h5, t4, h4]),) + zeros[5:]:
        bad.append((name, 'pp({0, 0, 0, 0, Gc of 6}), pp({}): the stop overflowed', out, out2,
                    term(m, c)))
    p = m.new_var()
    out, c = call(p)
    if not (out or '').startswith('Suspend'):
        bad.append((name, 'pp(P): waiting', out))
    else:
        m.unify(p, NULLV)
        out = go(m, None, [])
        if out is not None or term(m, c) != ():
            bad.append((name, 'pp(P), P = {}', out, term(m, c)))
    x = m.new_var()
    out, c = call(vector(m, [x, I(0)]))
    if not (out or '').startswith('Suspend'):
        bad.append((name, 'pp({X, 0}): waiting on X', out))
    else:
        m.unify(x, I(0))
        out = go(m, None, [])
        if out is not None or term(m, c) != () or m.profile_record != ((pimm.INT, 0),) * 7:
            bad.append((name, 'pp({X, 0}), X = 0: on, nothing kept', out, term(m, c)))
    for label, nxt, want in (('pp({a})', lambda: vector(m, [(pimm.ATOM, 0x55)]), 'illegal_input'),
                             ('pp(8 slots)', lambda: vector(m, [I(0)] * 8), 'range_overflow'),
                             ('pp({16-bit Idle})', lambda: vector(m, [record(m, 6, 16)]),
                              'illegal_input'),
                             ('pp({Idle of 5})', lambda: vector(m, [record(m, 5, 32)]),
                              'illegal_input'),
                             ('pp({0, 0, 0, 0, 0, {0}})',
                              lambda: vector(m, [I(0)] * 5 + [vector(m, [I(0)])]),
                              'illegal_input'),
                             ('pp({.., Mes of 1})',
                              lambda: vector(m, [I(0)] * 6 + [record(m, 1, 32)]),
                              'illegal_input'),
                             ('pp(a)', lambda: (pimm.ATOM, 0x55), 'illegal_input')):
        out, c = call(nxt())
        if not (out or '').startswith('refused: built-in exception') or want not in out:
            bad.append((name, label, out))
    # the records through a collection (pimm_gc.py run: a root while on)
    m = make()
    pp = place_static(m, PCODE, PNAMES)
    m.tick_skip = 0x12345
    out, c = call(vector(m, [record(m, 6, 32, 7)]))
    t1 = now()
    pimm_gc.collect(m)
    m.tick_skip += 100
    try:
        out2, c = call(NULLV)
        got = term(m, c)
    except Exception as e:      # noqa: BLE001 (a record left in the from-space)
        out2, got = None, '%s: %s' % (type(e).__name__, e)
    t2 = now()
    if out or out2 or got != ((32, [4, t2 - t1, 0, t1, t2, 12]),) + zeros[1:] \
            or getattr(m, "gc_count", 0) != 1:
        bad.append((name, 'pp({Idle}), a collection, pp({})', out, out2, got))
    return bad


# s(V, I, New, Old, V1) :- true | set_vector_element(V, I, Old, New, V1):
# set_vector_element r0, r1, r2, r5, r6 (22:D0, its outputs Old and V1
# in r5 and r6 by the next cell's top bytes); get_value r5, r3;
# get_value r6, r4; proceed.  In a module of its own (builtin_exception
# reads the module back from the predicate head before the code)
SCODE = [(0x22, 0xd0 << 24 | 0 << 16 | 1 << 8 | 2),
         (pimm.INT, 5 << 24 | 6 << 16),
         klb(0xbc, 5, 3),
         klb(0xbc, 6, 4),
         klb(0x60)]
SNAMES = ['set_vector_element', None, 'get_value', 'get_value', 'proceed']


def place_module(m, code, names):
    """code in a module of its own in the heap: {CDESC, length}, the GC
    size, then Name, 0, {PREDH, arity << 24 | offset}, the length, then
    the code (pimm.py i_code_to_predicate's layout); the code's pc and
    the module's address"""
    md = m.alloc(6 + len(code))
    m.mem[md] = (pimm.CDESC, 6 << 24 | 5 + len(code))
    m.mem[md + 1] = I(0)
    m.mem[md + 2] = (pimm.ATOM, 0x57)
    m.mem[md + 3] = I(0)
    m.mem[md + 4] = (pimm.PREDH, 5 << 24 | 4)
    m.mem[md + 5] = I(len(code))
    for i, c in enumerate(code):
        m.mem[md + 6 + i] = c
    pc = md + 6 - m.load
    got = [m.opname(pc + i) for i, n in enumerate(names) if n]
    assert got == [n for n in names if n], got
    return pc, md


def shoen(m, mask):
    """a started shoen of the root, as ref_prio_list.py's: its record
    and the report stream's variable"""
    sh = m.alloc(pimm.SH_SIZE)
    for k, v in ((pimm.SH_COUNT, 0), (pimm.SH_STATUS, pimm.STARTED), (pimm.SH_PARENT, 0),
                 (pimm.SH_GOAL, 0), (pimm.SH_REDUCTIONS, 0), (pimm.SH_REMOVE, 0),
                 (pimm.SH_MASK, mask), (pimm.SH_RSC_HI, 0), (pimm.SH_RSC_LO, 1 << 30),
                 (pimm.SH_RSC_FLAGS, 0)):
        m.mem[sh + k] = I(v)
    rep = m.new_var()
    m.mem[sh + pimm.SH_REPORT] = rep
    return sh, rep


def check_sve(name, make):
    """set_vector_element's exception, part 5 of the header"""
    bad = []
    m = make()
    sc, md = place_module(m, SCODE, SNAMES)
    X = (pimm.ATOM, 0x58)
    for label, v, i, want in (
            ('s({1,2,3}, 1)', [1, 2, 3], I(1), None),
            ('s({1,2,3}, 3)', [1, 2, 3], I(3), (2, 2)),
            ('s({1,2,3}, -1)', [1, 2, 3], I(-1), (2, 2)),
            ('s(a, 0)', 'a', I(0), (0, 1)),
            ('s({}, 0)', 'null', I(0), (0, 1)),
            ('s({1}, a)', [1], (pimm.ATOM, 0x55), (0, 2)),
            ('s({1,2,3}, 3), the mask without bit 18', [1, 2, 3], I(3), 'refused'),
            ('s({1,2,3}, 3) outside a shoen', [1, 2, 3], I(3), 'root')):
        vw = (pimm.ATOM, 0x55) if v == 'a' else NULLV if v == 'null' else \
            vector(m, [I(k) for k in v])
        old, v1 = m.new_var(), m.new_var()
        if want == 'root':
            out = go(m, sc, [vw, i, X, old, v1])
            if not (out or '').startswith('refused: an exception (tag 40000) no shoen'):
                bad.append((name, label, out))
            continue
        sh, rep = shoen(m, 1 << 25 if want == 'refused' else 0xffffffff)
        m.record(pimm.READY, sc, [vw, i, X, old, v1], shoen=sh)
        m.mem[sh + pimm.SH_COUNT] = I(1)
        out = go(m, None, [])
        if want == 'refused':
            if not (out or '').startswith('refused: an exception (tag 40000) no shoen'):
                bad.append((name, label, out))
            continue
        r = m.deref(rep)
        if want is None:
            # no exception: Old = 2, V1 = {1, X, 3} (X atom 0x58, its
            # name as the image's atom table has it)
            if out is not None or term(m, old) != 2 \
                    or term(m, v1) != (1, m.term(X), 3):
                bad.append((name, label, term(m, old), term(m, v1), out))
            continue
        if m.unbound(r) or r[0] & ~1 != pimm.LIST:
            bad.append((name, label, 'no report', out))
            continue
        msg = m.deref(m.mem[r[1]])
        el = [m.deref(m.mem[m.vbase(msg) + k]) for k in range(m.vsize(msg) or 0)]
        info = [m.deref(m.mem[m.vbase(el[2]) + k]) for k in range(m.vsize(el[2]) or 0)] \
            if len(el) == 5 else []
        num, pos = want
        argv = [m.deref(m.mem[m.vbase(info[4]) + k]) for k in range(m.vsize(info[4]) or 0)] \
            if len(info) == 5 else []
        if len(el) != 5 or el[0] != I(2) or el[1] != I(num) or len(info) != 5 \
                or info[:4] != [I(0), I(pos), (pimm.MOD, md), I(m.load + sc - md)] \
                or m.mem[md + 1 + info[3][1] - 1] != SCODE[0] \
                or len(argv) != 5 or argv[:3] != [vw, i, X] \
                or not all(m.unbound(w) for w in argv[3:]) \
                or m.deref(old) != argv[3] or m.deref(v1) != argv[4] \
                or not (out or '').startswith('Suspend'):
            bad.append((name, label, el, info, argv, out))
    return bad


KCODE = [klb(0x68, c16=2),                  # try_me_else +2 (the label: pc + 2 + 2)
         klb(0xed, 0, 2),                    # complement r0, r2
         klb(0xbc, 2, 1),                    # get_value r2, r1
         klb(0x60),                          # proceed
         klb(0x69, 2, c16=-6)]               # suspend 2, the entry (4 + 2 - 6)
KNAMES = ['try_me_else', 'complement', 'get_value', 'proceed', 'suspend']


def check_complement(name, make):
    """k(X, R) :- complement(X, Y) | R = Y: every bit inverted, a
    non-integer failing the guard, an unbound X waited on"""
    bad = []
    m = make()
    k = place(m, KCODE, KNAMES)
    for x, want in ((5, -6), (0, -1), (-1, 0), (0x7fffffff, -0x80000000)):
        r = m.new_var()
        out = go(m, k, [I(x), r])
        if out is not None or term(m, r) != want:
            bad.append((name, 'k(%d, R)' % x, term(m, r), out))
    r = m.new_var()
    out = go(m, k, [(pimm.ATOM, 0x55), r])
    if not (out or '').startswith('failed') or term(m, r) is not None:
        bad.append((name, 'k(a, R) must fail', term(m, r), out))
    x, r = m.new_var(), m.new_var()
    out = go(m, k, [x, r])
    if not (out or '').startswith('Suspend') or term(m, r) is not None:
        bad.append((name, 'k(X, R), waiting', term(m, r), out))
    else:
        m.unify(x, I(7))
        out = go(m, None, [])
        if out is not None or term(m, r) != -8:
            bad.append((name, 'k(X, R), X = 7', term(m, r), out))
    return bad


OCODE = [klb(0x68, c16=2),                  # try_me_else, as KCODE
         (KLB, 0xeb << 24 | 0 << 16 | 1 << 8 | 3),  # or r0, r1, r3
         klb(0xbc, 3, 2),                    # get_value r3, r2
         klb(0x60),                          # proceed
         klb(0x69, 3, c16=-6)]               # suspend 3, the entry
ONAMES = ['try_me_else', 'or', 'get_value', 'proceed', 'suspend']


def check_or(name, make):
    """o(X, Y, R) :- or(X, Y, Z) | R = Z, else suspend: the bits of both,
    a non-integer failing the guard, an unbound one waited on"""
    bad = []
    m = make()
    o = place(m, OCODE, ONAMES)
    for x, y, want in ((5, 3, 7), (0x12340000, 0x5678, 0x12345678), (0, 0, 0), (-0x80000000, 1, -0x7fffffff)):
        r = m.new_var()
        out = go(m, o, [I(x), I(y), r])
        if out is not None or term(m, r) != want:
            bad.append((name, 'o(%d, %d, R)' % (x, y), term(m, r), out))
    r = m.new_var()
    out = go(m, o, [I(1), (pimm.ATOM, 0x55), r])
    if not (out or '').startswith('failed') or term(m, r) is not None:
        bad.append((name, 'o(1, a, R) must fail', term(m, r), out))
    y, r = m.new_var(), m.new_var()
    out = go(m, o, [I(8), y, r])
    if not (out or '').startswith('Suspend') or term(m, r) is not None:
        bad.append((name, 'o(8, Y, R), waiting', term(m, r), out))
    else:
        m.unify(y, I(7))
        out = go(m, None, [])
        if out is not None or term(m, r) != 15:
            bad.append((name, 'o(8, Y, R), Y = 7', term(m, r), out))
    return bad


XCODE = [(0x22, 0xd7 << 24 | 0 << 16 | 1 << 8 | 2),  # copy_string_elements r0, r1, r2,
         (pimm.INT, 3 << 24 | 4 << 16 | 7 << 8 | 8),  # r3, r4, r7, r8
         klb(0xbc, 7, 5),                   # get_value r7, r5
         klb(0xbc, 8, 6),                   # get_value r8, r6
         klb(0x60)]                          # proceed
XNAMES = ['copy_string_elements', None, 'get_value', 'get_value', 'proceed']


def check_copy_string(name, make):
    """c(S1, P1, N, S2, P2, N1, N2) :- copy_string_elements(...): N1 is S1
    with N elements replaced, S1 itself unchanged, N2 is S2; outside the
    strings or of two widths refused; an unbound position waited on"""
    bad = []
    m = make()
    c = place(m, XCODE, XNAMES)
    s1, s2 = m.make_string(16, [1, 2, 3, 4, 5]), m.make_string(16, [10, 20, 30])

    def text(w):
        w = m.deref(w)
        return None if m.unbound(w) else list(m.string(w)[1])
    for p1, n, p2, want in ((0, 3, 0, [10, 20, 30, 4, 5]), (3, 2, 1, [1, 2, 3, 20, 30]),
                            (5, 0, 3, [1, 2, 3, 4, 5])):
        r, q = m.new_var(), m.new_var()
        out = go(m, c, [s1, I(p1), I(n), s2, I(p2), r, q])
        if out is not None or text(r) != want or text(s1) != [1, 2, 3, 4, 5] or m.deref(q)[1] != s2[1]:
            bad.append((name, 'c(%d, %d, %d)' % (p1, n, p2), text(r), text(s1), out))
    for label, args in (('past S1', [s1, I(4), I(2), s2, I(0)]), ('past S2', [s1, I(0), I(2), s2, I(2)]),
                        ('two widths', [s1, I(0), I(1), m.make_string(8, [7]), I(0)])):
        out = go(m, c, args + [m.new_var(), m.new_var()])
        if 'built-in exception: copy_string_elements' not in (out or ''):
            bad.append((name, label, out))
    p, r = m.new_var(), m.new_var()
    out = go(m, c, [s1, p, I(1), s2, I(2), r, m.new_var()])
    if not (out or '').startswith('Suspend') or text(r) is not None:
        bad.append((name, 'c(S1, P, ...), waiting', text(r), out))
    else:
        m.unify(p, I(1))
        out = go(m, None, [])
        if out is not None or text(r) != [1, 30, 3, 4, 5]:
            bad.append((name, 'c(S1, P, ...), P = 1', text(r), out))
    return bad


STR_CODE = [(0x22, 0xb0 << 24 | 0 << 16 | 1 << 8 | 4), (pimm.INT, 5 << 24),   # string_operation r0, r1, r4, r5
         klb(0xbc, 4, 2), klb(0xbc, 5, 3), klb(0x60)]
STR_NAMES = ['string_operation', None, 'get_value', 'get_value', 'proceed']


def check_shifting(name, make):
    """s(Op, {P1, S, N, P2}, N1, N2): N1 is S with its N elements from P1
    op(themselves, those from P2), overlapping either way, S unchanged;
    past the string refused; an unbound length waited on"""
    bad = []
    m = make()
    c = place(m, STR_CODE, STR_NAMES)
    s = m.make_string(16, [1, 2, 3, 4, 5])

    def text(w):
        w = m.deref(w)
        return None if m.unbound(w) else list(m.string(w)[1])
    for op, p1, n, p2, want in ((3, 0, 3, 2, [3, 4, 5, 4, 5]), (3, 2, 3, 0, [1, 2, 1, 2, 3]),
                                (6, 1, 3, 0, [1, 3, 1, 7, 5])):
        r = m.new_var()
        out = go(m, c, [I(op), vector(m, [I(p1), s, I(n), I(p2)]), r, m.new_var()])
        if out is not None or text(r) != want or text(s) != [1, 2, 3, 4, 5]:
            bad.append((name, 's(%d, %d, %d, %d)' % (op, p1, n, p2), text(r), text(s), out))
    out = go(m, c, [I(3), vector(m, [I(0), s, I(3), I(3)]), m.new_var(), m.new_var()])
    if 'built-in exception: string_operation' not in (out or ''):
        bad.append((name, 'past S', out))
    n, r = m.new_var(), m.new_var()
    out = go(m, c, [I(3), vector(m, [I(0), s, n, I(4)]), r, m.new_var()])
    if not (out or '').startswith('Suspend') or text(r) is not None:
        bad.append((name, 's(.., N, ..), waiting', text(r), out))
    else:
        m.unify(n, I(1))
        out = go(m, None, [])
        if out is not None or text(r) != [5, 2, 3, 4, 5]:
            bad.append((name, 's(.., N, ..), N = 1', text(r), out))
    return bad


def check_merger_hook(name, make):
    """part 7: the unifier of a merger's input and a variable goals wait on"""
    bad = []
    for case in ('var', 'input', 'shared', 'tail'):
        m = make()
        goal = place(m, GCODE, GNAMES)
        o, v, r = m.new_var(), m.new_var(), m.new_var()
        rec = m.alloc(pimm.MERGER_SIZE)             # as i_merge makes it, at the root
        for i, w in enumerate((o, (pimm.GOAL, 1), (pimm.FPREC, 0), I(0), I(0))):
            m.mem[rec + i] = w
        c = m.alloc(1)
        m.mem[c] = (pimm.MGHOK, rec)
        g = m.record(pimm.SUSPENDED, goal, [v, r])
        m.nsusp += 1
        m.hook(g, v[1])

        def cons(x, y):
            a = m.alloc(2)
            m.mem[a], m.mem[a + 1] = I(x), y
            return (pimm.LIST, a)
        try:
            if case == 'var':
                m.unify(v, (pimm.REF, c))
            elif case == 'input':
                m.unify((pimm.REF, c), v)
            elif case == 'shared':
                m.unify(v, (pimm.REF | 1, c))
                if m.mem[c] != (pimm.REF | 1, v[1]):
                    bad.append((name, case, 'the input cell', m.mem[c]))
            else:
                m.unify((pimm.REF, c), cons(1, v))
        except pimm.Unimplemented as e:
            bad.append((name, case, 'refused: %s' % e))
            continue
        waiting = m.nsusp
        m.unify(v, cons(2 if case == 'tail' else 1, pimm.NIL))
        out = go(m, None, [])
        want = [1, 2] if case == 'tail' else [1]
        got = (waiting, out, term(m, o), term(m, r))
        if got != (2, None, want, want[-1:]):
            bad.append((name, case) + got)
    return bad


def check_bind_marks(name, make):
    """part 8: the value's MRB after a bind"""
    bad = []
    marks = name == 'pimm_pe'
    for case, path, val, want in (('marked path', pimm.REF | 1, pimm.LIST, pimm.LIST | marks),
                                  ('unmarked path', pimm.REF, pimm.LIST, pimm.LIST),
                                  ('marked value', pimm.REF, pimm.LIST | 1, pimm.LIST | 1),
                                  ('marked path, an integer', pimm.REF | 1, pimm.INT, pimm.INT)):
        m = make()
        v, a = m.new_var(), m.alloc(2)
        m.mem[a], m.mem[a + 1] = I(1), pimm.NIL
        m.unify((path, v[1]), (val, a))
        if m.mem[v[1]] != (want, a):
            bad.append((name, case, m.mem[v[1]], (want, a)))
    return bad


MCODE = [(0x22, 0xf0 << 24 | 0 << 16 | 2 << 8),   # merge r0, r2
         klb(0xbc, 2, 1),                    # get_value r2, r1
         klb(0x60)]                          # proceed
MNAMES = ['merge', 'get_value', 'proceed']


def check_merger(name, make):
    """part 11 (2026-12-27; voronoi, ppss).  m(Out, In) :- merge(In0, Out),
    In = In0, and a goal c(R, S) that waits on In: before the merger's
    input is unified with it (PDSS active_unify_stream_hook), after (VPIM
    f_WaitMGHOK), and with the input reached MRB on.  In := [7 | T], T :=
    []: c ran, and Out = [7]; and with T waited on by another c"""
    bad = []
    for how in ('waiting before', 'waiting before, In = In0 the other way', 'waiting after', 'MRB on',
                'the tail waited on'):
        m = make()
        code = [MCODE[0], klb(0xbc, 1, 2) if 'other way' in how else MCODE[1], MCODE[2]]
        pc, _md = place_module(m, code, MNAMES)
        c = place(m, CCODE, CNAMES)
        inp, outp, r, s = [m.new_var() for _ in range(4)]

        def wait():
            g = m.record(pimm.SUSPENDED, c, [r, s])
            m.nsusp += 1
            m.hook(g, m.deref(inp)[1])
        if how.startswith('waiting before') or how.startswith('the tail'):
            wait()
            go(m, pc, [outp, inp])
        elif how == 'waiting after':
            go(m, pc, [outp, inp])
            wait()
        else:
            other = m.new_var()
            go(m, pc, [outp, other])
            wait()
            cell = m.deref(other)
            m.unify((pimm.REF | 1, cell[1]), inp)
        if term(m, r) is not None or term(m, outp) is not None:
            bad.append((name, 'merger, %s: too early' % how, term(m, r), term(m, outp)))
        a, t = m.alloc(2), None
        m.mem[a] = I(7)
        m.mem[a + 1] = (pimm.UNDF, 0)
        t = (pimm.REF, a + 1)
        if how == 'the tail waited on':
            r2, s2 = m.new_var(), m.new_var()
            g = m.record(pimm.SUSPENDED, c, [r2, s2])
            m.nsusp += 1
            m.hook(g, a + 1)
        m.unify(inp, (pimm.LIST, a))
        out = [go(m, None, [])]
        got = m.deref(outp)
        if term(m, r) != 1 or got[0] & ~1 != pimm.LIST or term(m, m.mem[got[1]]) != 7:
            bad.append((name, 'merger, %s: In = [7|T]' % how, term(m, r), got, out))
            continue
        m.unify(t, pimm.NIL)
        out.append(go(m, None, []))
        end = m.deref(m.taken(got[1] + 1))
        if end != pimm.NIL or out[1] is not None:
            bad.append((name, 'merger, %s: T = []' % how, end, out))
    return bad


def check_unify_mrb():
    """part 12 (celplace on 4 PEs, 2026-12-27), pimm_pe.py alone: the value a
    PE sends for a cell of another PE.  The cell keeps pointing at it when
    the path to the cell is marked (VPIM f_IfSuccessActUnifyWithPtrMRBX: the
    MRB the OR of both), or when a goal waits on the cell's reply, so it
    goes marked then, and as it is otherwise"""
    bad = []
    for path, waits, want in ((0, None, 0), (1, None, 1), (0, 77, 1)):
        m = pe()
        c = m.alloc(1)
        m.mem[c] = (pimm_pe.EXREF, 5)
        v, sent = (pimm.LIST, m.alloc(2)), []
        m.drop_import = lambda i: dict(id=(1 << 24) | 9, tag=pimm_pe.EXREF, read=waits, black=False, multi=False)
        m.level1 = lambda w, dst: sent.append(w) or [I(0)]
        m.send = lambda *a: None
        waits = waits and m.new_var()[1]
        m.unify((pimm.REF | path, c), v)
        if [w[0] & 1 for w in sent[:1]] != [want]:
            bad.append((path, waits, sent))
    return bad


def main():
    bad = check_unify_mrb()
    for name, make in (('pimm', pimm.Machine), ('pimm_pe', pe)):
        bad += check(name, make) + check_gc(name, make) + check_profile(name, make) \
            + check_sve(name, make) + check_complement(name, make) + check_merger_hook(name, make) \
            + check_bind_marks(name, make) + check_copy_string(name, make) + check_or(name, make) \
            + check_merger(name, make) + check_shifting(name, make)
    if bad:
        print('ref ifs stops: FAIL %d: %r' % (len(bad), bad))
        return 1
    print('ref ifs stops: PASS (clause_info does nothing and is one cell; Goal@node(P) of 13 '
          'arguments made at once for an integer P, and waiting packed for an unbound P, '
          'spread when P is bound, a mismatch still failing; an 11-argument goal\'s vector '
          'not spread, and through a collection; two null vectors unified, {} against {a} '
          'and a failing; processor_profile on and off, waiting, its slots checked, its '
          'records installed and terminated as VPIM\'s firmware does, through a collection; set_vector_element\'s exceptions reported as PIM/m\'s '
          'firmware gives them, Old and V1 left to the handler; the guard complement inverting '
          'every bit, failing on a non-integer, waiting on a variable; copy_string_elements making '
          'a new string, refusing a range or width mismatch, waiting on a position; the guard or, the same as complement; a merger\'s input and a variable '
          'goals wait on; a value bound through a marked path marked, on pimm_pe.py; a merger input waited on by a goal; the MRB of a value unified across PEs; string_operation on a vector of four; on pimm.py and pimm_pe.py)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
