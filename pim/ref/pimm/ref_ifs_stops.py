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
  p({Idle, Gevc, 0, 0, Gc, Log, Mes}, C)   C = {} (it was off); on
                               (Gevc of 4 and Mes of 2: PIM/m's sizes)
  p({Idle, 0}, C)              C = the seven records of the call before
  p({}, C)                     C = {Idle, 0, 0, 0, 0, 0, 0}; off
  p(P, C)                      waits on P; P = {}: C = {}
  p({X, 0}, C)                 waits on X; X = 0: C = {}, on, all slots 0
  p({a}), p(8 slots), p({Idle of 16-bit elements}), p({Idle of 5}),
    p({0, 0, 0, 0, 0, {0}}) (log_event of 1), p({.., Mes of 1}), p(a)
                               refused, `built-in exception` (illegal
                               input or range overflow, not modelled)
  p({Idle}, C), a collection, p({}, C)   C = {Idle, 0, ..}, Idle's
                               elements kept (the records a root,
                               pimm_gc.py run)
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
processor_profile (2026-11-30, after the slot sizes of PIM/m, the same way, by a script that restores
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
    out, c = call(NULLV)
    if out is not None or term(m, c) != () or m.profile_record is not None:
        bad.append((name, 'pp({}) off', out, term(m, c)))
    # the sizes PIM/m's profiler asks (device.kl1 case(mpsi,pimm)):
    # gevc 4, message_handling_time 2
    idle, gc, mes = record(m, 7, 32), record(m, 8, 32, 11), record(m, 2, 32, 21)
    gevc, log = record(m, 4, 32, 31), vector(m, [I(0), I(0)])
    out, c = call(vector(m, [idle, gevc, I(0), I(0), gc, log, mes]))
    if out is not None or term(m, c) != ():
        bad.append((name, 'pp(7 records): {} (was off)', out, term(m, c)))
    out, c = call(vector(m, [idle, I(0)]))
    want = (term(m, idle), term(m, gevc), 0, 0, term(m, gc), (0, 0), term(m, mes))
    if out is not None or term(m, c) != want:
        bad.append((name, 'pp({Idle, 0}): the seven records back', out, term(m, c)))
    out, c = call(NULLV)
    if out is not None or term(m, c) != (term(m, idle),) + zeros[1:] \
            or m.profile_record is not None:
        bad.append((name, 'pp({}): {Idle, 0, ..}, then off', out, term(m, c)))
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
    out, c = call(vector(m, [record(m, 6, 32, 7)]))
    pimm_gc.collect(m)
    try:
        out2, c = call(NULLV)
        got = term(m, c)
    except Exception as e:      # noqa: BLE001 (a record left in the from-space)
        out2, got = None, '%s: %s' % (type(e).__name__, e)
    if out or out2 or got != ((32, [7, 8, 9, 10, 11, 12]),) + zeros[1:] \
            or getattr(m, "gc_count", 0) != 1:
        bad.append((name, 'pp({Idle}), a collection, pp({})', out, out2, got))
    return bad


def main():
    bad = []
    for name, make in (('pimm', pimm.Machine), ('pimm_pe', pe)):
        bad += check(name, make) + check_gc(name, make) + check_profile(name, make)
    if bad:
        print('ref ifs stops: FAIL %d: %r' % (len(bad), bad))
        return 1
    print('ref ifs stops: PASS (clause_info does nothing and is one cell; Goal@node(P) of 13 '
          'arguments made at once for an integer P, and waiting packed for an unbound P, '
          'spread when P is bound, a mismatch still failing; an 11-argument goal\'s vector '
          'not spread, and through a collection; two null vectors unified, {} against {a} '
          'and a failing; processor_profile on and off, waiting, its slots checked, its '
          'records through a collection; on pimm.py and pimm_pe.py, 48 parts)')
    return 0


if __name__ == '__main__':
    sys.exit(main())
