#!/usr/bin/env python3
"""Lockstep: set_vector_element's exception.

    python3 ref/pimm/lockstep_svex.py --script FILE     write the script
    sim_pimm_driver | python3 ref/pimm/lockstep_svex.py compare
    python3 ref/pimm/lockstep_svex.py --reference       the reference alone
    python3 ref/pimm/lockstep_svex.py --dump            each part's values

set_vector_element(V, I, New, ^Old, ^V1)'s exception (2026-11-30, owner
decision "Do recommended", item 4), the Bluespec core against the
reference model (pimm.py i_set_vector_element, Machine.builtin_exception,
merge 39e705f8).  Where each thing comes from:
  HELD-SOURCE   the kinds and their order, VPIM klb_body_blt_struct.psl.c
                kblt_b_set_vector_element 487-640: Position not an
                integer, illegal_input at 2; negative, out_of_bounds at
                2; Vector not a vector or {}, illegal_input at 1;
                Position past the end, out_of_bounds at 2.  Old and V1
                fresh variables, in ArgV too (f_MakeExcp5ArgVect_IIOIO_Sub)
  KNOWN         Info {Pe, Pos, Mod, Offs, ArgV}, PIMOS kernel/builtin/
                excpt_tbl.kl1 "FIRMWARE FORMAT" 36-62 (PIM/m's reader);
                the tag bit 16 + kind (e-shoen.tex 818-830)
  INFERENCE     out_of_bounds in that five-slot form (owner-accepted;
                the header lists {Pe, Mod, Offs, ArgV} for it); kept
                after the comparison of 2026-11-30 (owner's decision,
                "Yes to all"; docs/ifs_apps.md section 8): the IPL
                image's translate1/4 below serves the IPL's shoens
                only; PIMOS's kernel translator, which user programs
                reach (pimm_kernel360E.sav, HELD object: the source's
                16 predicates), reads both forms
  OURS          Pe = 0; the bench's shoens and arguments

The site is the image's ipl_module:deref_and_set/4, last clause
(lockstep_mrb.py): deref_and_set(V, I, 77, D) as a shoen's goal, mask
illegal_input | out_of_bounds.  Eight parts:
  illegal_input 2, illegal_input 1 (not a vector; {}), order: illegal_
  input 2 first (V and I both bad)
                through shoen:execute/7 and top:bios_monitor/3: the
                image's exception_table:translate/4 reads the Info
                (translate1/4, kind 0: the position mapped, the name
                read back from Mod and Offs, `set_vector_element`, the
                ArgV in the predicate's order) and the monitor answers
                top:dummy/2; the shoen terminates
  out_of_bounds 2 (negative; past the end of {1, 2, 3}; past the end
  of a vector of seven, the vector box's bound check), order:
  out_of_bounds 2 before 1 ({} with I = -1)
                on a raw Report (create_shoen and start_shoen's stubs,
                the bench funding the shoen): [8, 6, 5, {2, 2, Info,
                NewCode, NewArgv} | _], nobody answering.  Not through
                the image: the IPL image's translate1/4 takes a kind it
                does not list (1 to 6) only as {Pe, Mod, Offs, ArgV}
                (its last clause, the kind named by kind_table/2) and
                FAILS on the five-slot form (tried: the root goal
                fails, `E fail`, in both models).  It lists kind 0
                (five slots), 7 (three forms), 8, 9, 10, 11, 12, 13,
                14, 15, 16 (asm/kl1decomp.py exception_table
                translate1/4)
check() takes the expected Info from this header, not from a model:
Pe 0, the position, Mod ipl_module's module object, Offs the
set_vector_element instruction's distance from it, ArgV {V, I, 77,
Old, V1} with Old and V1 unbound, and D unbound after.

Observed fault injections into the Bluespec, 2026-11-30, one at a
time (backup cp, restore cp, cmp), `run_pimm_lockstep.sh svex`, the
first difference (part, line of its trace).  All twelve caught:
  illegal_input 2 at position 1             part 0, line 606 (Pos 1 for 2)
  out_of_bounds negative as illegal_input   part 4, line 230 (kind 0 for 2)
  out_of_bounds past the end as ill._input  part 5, line 230
  past a long vector's end refused (as before)  part 6, line 222 (E unimp)
  illegal_input 1 at position 2             part 1, line 600
  {} not illegal_input (falls to oob)       part 2, line 600 (kind 2 for 0)
  V checked before I                        part 3, line 600 (Pos 1 for 2)
  Offs one on                               part 0, line 608 (467 for 466)
  Old not fresh in ArgV (New there)         part 0, line 594
  Old and V1 to the output registers swapped  part 0, line 619 (R 0)
  Info tagged as three slots (PimmShBox)    part 0, line 612
  tag bit 1 << kind, not 16 + kind          part 0, line 596 (E unimp: no
                                            shoen accepts it)
All are trace mismatches, met before check() runs.

Not run: a built-in resumed from its stub (both models refuse it; the
reference raises, so no lockstep part can hold it); an exception no
shoen accepts (refused on both); a Mod/Offs lookup from code with no
module before it (bench code in the heap); the IPL image's handling of
the five-slot out_of_bounds (it fails, above); PIMOS's own
excpt_tbl.kl1 (not in the IPL image); the IFS sweep's p_chal_gdcc3 row
(the sweep is model-only, ifs_sweep.py)
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'asm'))
import driver  # noqa: E402
import pimm  # noqa: E402

# U3e fifteenth step (2026-12-03): pimm.py's write_variable in the firmware's
# layout (a separate variable cell, its M line, per element written), 6998 -> 7058 trace
# lines in both models; every trace identical
PINNED = dict(parts=8, lines=7058)
I = lambda v: (pimm.INT, v & 0xffffffff)           # noqa: E731
NULL = (pimm.VECT0, 0)                             # {}
MASK = 1 << 16 | 1 << 18                           # illegal_input, out_of_bounds
#        label                                 path     V        I
CASES = (('illegal_input 2',                   'image', 'v3',    'shut'),
         ('illegal_input 1, not a vector',     'image', 'shut',  0),
         ('illegal_input 1, {}',               'image', NULL,    0),
         ('order: illegal_input 2 first',      'image', 'shut',  'shut'),
         ('out_of_bounds 2, negative',         'raw',   'v3',    -1),
         ('out_of_bounds 2, past the end',     'raw',   'v3',    3),
         ('out_of_bounds 2, past a long end',  'raw',   'v7',    7),
         ('order: out_of_bounds 2 before 1',   'raw',   NULL,    -1))


def script():
    im = pimm.kbndis.Image()
    names = {name: n for n, name in im.sym.items()}
    A = lambda n: (pimm.ATOM, names[n])            # noqa: E731
    P = lambda m, p: pimm.predicate(im, m, p)      # noqa: E731
    stubs = pimm.Machine().stubs
    execute7 = P('shoen', 'execute/7')
    bios_monitor = P('top', 'bios_monitor/3')
    site = P('ipl_module', 'deref_and_set/4')
    s = driver.Script()
    for label, how, v, i in CASES:
        s.label(label)
        if v == 'v3':
            s.vector(1, 2, [I(1), I(2), I(3)])
            v = ('slot', 1)
        elif v == 'v7':
            # a vector of seven, ten cells in a row (lockstep_reuse.py)
            for k in range(10):
                s.newvar(2 + k)
            s._op(driver.PTR, 1, 2, (pimm.VECT0 + 15, 0))
            s.live()
            base = s.live_slot[2][1]
            s.unifyc(2, (pimm.VDESC, base + 3))
            s.unifyc(3, I(7))
            s.unifyc(4, I(7))
            for k in range(7):
                s.unifyc(5 + k, I(10 + k))
            v = ('slot', 1)
        else:
            v = A(v) if isinstance(v, str) else v
        i = A(i) if isinstance(i, str) else I(i)
        # the shoen's goal deref_and_set(V, I, 77, D), D in slot 6
        s.vector(2, 3, [v, i, I(77), None])
        s.setslot(0, (pimm.COD, im.load + site))
        s.newvar(8)                                # Report
        if how == 'image':
            # shoen:execute/7, mask illegal_input | out_of_bounds; the
            # image's top:bios_monitor/3 reads the Report
            s.cons(7, 11, A('start'), None)        # C in 12
            s.setslot(13, I(0))
            s.setslot(14, I(4096))
            s.setslot(15, I(MASK))
            for n, k in enumerate((0, 2, 13, 14, 15, 7, 8)):
                s.arg(n + 1, k)
            s.spawn(execute7, 7)
            s.newvar(9)                            # Shut
            for n, k in enumerate((8, 12, 9)):
                s.arg(n + 1, k)
            s.spawn(bios_monitor, 3)
            s.run()
            outs = (8, 9, 6)
        else:
            # the raw Report: create_shoen and start_shoen's stubs at
            # the root (lockstep_shoen.py, waiting), the bench funding
            # the shoen; nothing answers the exception
            s.argc(1, I(0))
            s.argc(2, I(4096))
            s.argc(3, I(MASK))
            s.arg(4, 0)
            s.arg(5, 2)
            s.arg(6, 8)
            s.newvar(10)                           # Shoen
            s.arg(7, 10)
            s.spawn(stubs['create_shoen']['addr'], 7)
            s.newvar(11)
            s.arg(1, 10)
            s.arg(2, 11)
            s.spawn(stubs['start_shoen']['addr'], 2)
            s.run()
            s.fund_parked(12)
            outs = (8, 6)
        for k in outs:
            s.out(k)
    return s


def expected(m, want_v, want_i, kind, pos):
    """The Info {Pe, Pos, Mod, Offs, ArgV} this test expects, as terms:
    Mod the module object of ipl_module (its descriptor one cell past
    the module's entry, as lockstep_shoen3.py modobj), Offs the
    set_vector_element instruction's distance from it, found by
    walking deref_and_set/4's code."""
    im = pimm.kbndis.Image()
    mod = [x for x in im.mods if x['name'] == 'ipl_module'][0]['addr'] + 1
    site = pimm.predicate(im, 'ipl_module', 'deref_and_set/4')
    at = [pc for pc in range(site, site + 42) if m.opname(pc) == 'set_vector_element']
    return (0, pos, m.term((pimm.MOD, im.load + mod)), at[0] - mod,
            (want_v, want_i, 77, None, None))


def check(s, m):
    got = {}
    for label, w in s.outs:
        got.setdefault(label, []).append(None if m.unbound(w) else m.term(w))
    bad = []
    for label, how, v, i in CASES:
        want_v = {'v3': (1, 2, 3), 'v7': tuple(range(10, 17))}.get(v, v)
        want_v = () if want_v == NULL else want_v
        kind = 'out_of_bounds' if label.startswith(('out', 'order: out')) else 'illegal_input'
        pos = 1 if label.startswith('illegal_input 1') else 2
        info = expected(m, want_v, i, kind, pos)
        vals = got.get(label)
        if vals is None:
            bad.append((label, 'no values'))
            continue
        if vals[-1] is not None:
            bad.append((label, 'D bound', vals[-1]))
        if how == 'image':
            # the image's exception_table:translate1/4 (kind 0, five
            # slots): {Pe, Pos', Mod, Offs, Name, ArgV'}, the name read
            # back from the module, ArgV in the predicate's order (Old
            # and New swapped: replace_argument/3)
            exc = [x for x in vals[0] if isinstance(x, tuple) and x[0] == 'exception']
            argv = (info[4][0], info[4][1], None, 77, None)
            want = ('exception', kind, info[:4] + ('set_vector_element', argv))
            if len(exc) != 1 or exc[0][:3] != want:
                bad.append((label, 'report', exc, want))
            if vals[1] != 'shut':
                bad.append((label, 'shut', vals[1]))
        else:
            # the raw Report [8, 6, 5, {2, 2, Info, NewCode, NewArgv} | _]
            r, items = vals[0], []
            while isinstance(r, tuple) and r[0] == '|':
                items.append(r[1])
                r = r[2]
            want = [8, 6, 5, (2, 2, info, None, None)]
            if items != want or r is not None:
                bad.append((label, 'report', items, want))
    return bad


def main(argv):
    s = script()
    if '--script' in argv:
        s.write(argv[argv.index('--script') + 1])
        return 0
    if '--dump' in argv or '--reference' in argv:
        n = 0
        for what, lines in s.play():
            m = s.machine
            n += len(lines)
            print('==', what, len(lines))
            for k, w in s.outs:
                if k == what:
                    print('  ', None if m.unbound(w) else m.term(w))
            if '--dump' in argv:
                for ln in lines:
                    if ln[0] in 'EC':
                        print('    ', ln)
        bad = check(s, s.machine)
        print('lines', n, bad)
        return 1 if bad else 0
    ok, m = driver.compare(s, sys.stdin, 'pimm lockstep svex', PINNED)
    if not ok:
        return 1
    bad = check(s, m)
    if bad:
        print('pimm lockstep svex: FAIL %r' % (bad[:3],))
        return 1
    print('pimm lockstep svex: PASS (set_vector_element\'s exception on the Bluespec core, '
          '%d parts, %d trace lines identical to the reference model: illegal_input at 2 and '
          'at 1 (a non-vector, {}) through the image\'s bios_monitor, out_of_bounds at 2 '
          '(negative, past the end, past a long vector\'s end) on a raw Report, the order of '
          'the checks; Info {Pe, Pos, Mod, Offs, ArgV})' % (s.counts['parts'], s.counts['lines']))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
