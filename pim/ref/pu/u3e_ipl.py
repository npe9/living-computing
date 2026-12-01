#!/usr/bin/env python3
"""U3e (docs/pu_microcode_plan.md, "PIMOS boot"): the IPL's own KL1-B
instruction stream on the held KL1 microcode, instruction by instruction
against pimm.py (the oracle), as far as it goes.

    python3 ref/pu/u3e_ipl.py [-v]          the run, pinned (IPL_PINNED)
    python3 ref/pu/u3e_ipl.py --inject NAME

The plan's U3 is "the IPL image (pimm_ipl.kbn, the same cells pimm.py
runs) executes on the simulator up to the point pimm.py's long runs
reach (longrun_ipl.py)".  This run starts where that long run starts:
ipl_loader:load/4 on the held pimos.ipl file list (longrun_ipl.names(),
20 files), its goal made as lockstep_link.one makes it (the list as
strings of 16-bit JIS, four fresh variables; OURS, the bench's stand-in
for ipl:boot0, which reads the list from the FEP).  pimm.py runs it on a
fresh Machine until it waits for the first open request (1,173
instructions, 8 goals waiting: the file service is the FEP's, not run).
Both the IPL image and the list are read from the held archives at run
time; nothing of them is committed.

ref/pu then runs the same stream through u3_goals.run (the held boot,
then each instruction's held routine from its decode entry, compared
with pimm.py's registers and heap writes), and stops at the first
instruction no held source or decided rule carries.  The go_pimos1 boot
(after the link, longrun_ipl.go) needs the 1.1 GB link checkpoint and is
not run here.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'pimm'))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'asm'))
import pimm  # noqa: E402
import driver  # noqa: E402
import longrun_ipl as lr  # noqa: E402
import lockstep_cons as cons  # noqa: E402
import u3_goals as U3  # noqa: E402
import setup as SU  # noqa: E402
import pu as PU  # noqa: E402

PIMM_INSTRUCTIONS = 1173      # pimm.py's run to the first open request (observed)
PIMM_WAITING = 8
# The pinned run (2026-11-30): 32 of the 1173 instructions matched, 106
# held microinstructions, the stop in the 33rd, enqueue_goal_external
# ipl_link_table:link/1, at 4c52: the first ALF 2 special operation met
# (pu.RULES['alf2_as_alf3']), in the walk of the module's entry table.
#
# Second step (2026-11-30): ALF 2 decoded (pu.RULES['alf2']
# 'byte_operation', rassy alf/7 -> byte_operation/3).  4c52 is lc :=
# the slot's high half (count), 4c53 / 4c59 s16 of the low half (the
# offset, then the entry's code offset 5): the walk finds the entry and
# the firmware's code address e00025ba is pimm.py's.  Instruction 32
# now runs to its end (51 held words, 130 in all) and FAILs against
# pimm.py: pinned below (IPL_FAIL).  The firmware writes the
# descriptor's cached code ({DREF, ..} at 4c3a, e0002753) and the
# dereferenced module (4c33, e0002754), and its goal record is taken
# from R10's list (e000c830 ..; 4c0f-4c2e) where pimm.py allocates
# e000821a-e000821e on the heap: neither is declared yet.
#
# Third step (2026-11-30): instruction 32 compared as enqueue_goal is
# (u3_goals.cmp_enqueue_external): the record is R10's (pimm.py's heap
# record mapped to it, the U3 declaration), cells 13 / 14 R12 / R13, and
# the descriptor's cache field ({DREF, code}, 4c3a; TM-662 p. 2) and
# module field (the dereferenced {MOD, ..}, 4c33; held words only)
# declared, each checked against pimm.py's lookup.  It matches, so does
# 33 (set_value); the run stops in 34, execute_external, which has no
# set-up form yet (setup.FORMS).  R15 (crr) is STALE after 32: 4c0e's
# R15 := MDR2 - 1 reads the S stage's MDR2, not decided (nothing reads
# R15 before the stop).
IPL_PINNED = dict(steps=PIMM_INSTRUCTIONS, matched=34, words=132,
                  stop="34 execute_external 'no set-up form for execute_external'")
IPL_FAIL = None


def ipl_machine():
    """A fresh pimm.Machine with ipl_loader:load(Files, Open, Close,
    Loaded) ready: lockstep_link.one's goal on the held list (OURS: the
    bench's way of making it)."""
    im = pimm.kbndis.Image()
    s = driver.Script()
    s.setslot(0, (pimm.ATOM, 0))
    for f in reversed(lr.names()):
        s.string(4, 16, cons.jis(f))
        s.cons(5, 6, ('slot', 4), ('slot', 0))
        s.setslot(0, (0, 0))
        s.newvar(0)
        s.unify(0, 5)
    for i in (1, 2, 3):
        s.newvar(i)
    for a in (1, 2, 3, 4):
        s.arg(a, a - 1)
    s.spawn(pimm.predicate(im, 'ipl_loader', 'load/4'), 4)
    return s.live()


def ipl_trace():
    m = ipl_machine()
    out = {}

    def go():
        try:
            m.run()
        except pimm.Suspend:
            out['waiting'] = m.nsusp
    m, snap, steps = U3.pimm_trace(m, go)
    if len(steps) != PIMM_INSTRUCTIONS or out.get('waiting') != PIMM_WAITING:
        raise SystemExit('u3e: pimm.py ran %d instructions, %s waiting; pinned %d, %d'
                         % (len(steps), out.get('waiting'), PIMM_INSTRUCTIONS, PIMM_WAITING))
    return m, snap, steps, None


U3.PIMM_RUNS['ipl'] = ipl_trace
U3.PROGRAMS['ipl'] = (None, None)

def _set(mod, **kw):
    return lambda: [setattr(mod, k, v) for k, v in kw.items()]


# Fault injections (each a rule or declaration of this run turned off),
# OBSERVED 2026-11-30 (the first STOP / FAIL; ref/pu/readme/u3e.md "U3e, first step").
INJECT = {
    # put_structured_constant's MDR1 the label's address (try_me_else's
    # form): FAIL 0 (reg 4 01:e0002751, and the label cell rewritten)
    'psc_form_label': _set(SU, LABEL_CELL_ADDR=True),
    # its MAR1 left as the harness had it: FAIL 0 (31dc writes e000c810)
    'psc_mar1_off': _set(SU, LABEL_CELL_MAR1=False),
    # no set-up form for put_vector_4: STOP 1; for enqueue_goal_external: STOP 32
    'pv4_form_off': lambda: SU.FORMS.pop('put_vector_4'),
    'ege_form_off': lambda: SU.FORMS.pop('enqueue_goal_external'),
    # enqueue_goal_external's label in MAR2 for ODSF 1: FAIL 32 (writes
    # through the stale MAR1)
    'ege_label_mar2': _set(SU, LABEL_ODSF_MAR={1: 'MAR2'}),
    # U1's 'mrb' not declared at put_list / put_vector_N: FAIL 1
    'fresh_cells_undeclared': _set(U3, FRESH_CELLS={}),
    # the (10 : N) pop not declared: FAIL 1 (heap a0000004)
    'sized_pop_undeclared': _set(U3, DECLARE_SIZED_POP=False),
    # put_list / put_vector_N's sp compared only when pimm.py's moved: FAIL 6
    'sp_set_fresh_off': _set(U3, SP_SET_FRESH=False),
    # set_atom compared by the generic compare (no argv): FAIL 18
    'set_one_value_only': _set(U3, SET_ONE={'set_value': 'x'}),
    # the declared 'mrb' not carried at all (U3d's switch): FAIL 7 (write_value)
    'carried_mrb_off': _set(U3, CARRY_FRESH_MRB=False),
    # not carried into set_* argv / enqueue_goal records (same_carried): FAIL 29
    'same_carried_off': _set(U3, CARRY_SAME=False),
    # JMPF 8 with CNDF c not a goto: STOP 32 at 4c34
    'jmpf8_cndfc_off': lambda: PU.JMPF8_GOTO_CNDF.discard(0xc),
    # ALF 2 read as ALF 3 (the old reading): STOP 32 at 4c56 (off the
    # table: ALU input from a read of memory never written), 110 words
    'alf2_as_alf3': lambda: PU.RULES.update(alf2_as_alf3=True),
    # ALF 2 not decoded (the first step's reading): STOP 32 at 4c52, 106 words
    'alf2_off': lambda: PU.RULES.update(alf2=False),
    # EM2 3 the low half (count and offset swapped at 4c52): NOT
    # discriminated (PASS: the slot is {INT, 10001}, both halves 1)
    'alf2_em2_3_low': lambda: PU.ALF2_FIELDS.update({3: (0, 16, False)}),
    # EM2 9 the high half (4c53's offset, 4c59's code offset): FAIL 32,
    # the firmware's code address e00025b5 where pimm.py's is e00025ba
    'alf2_em2_9_high': lambda: PU.ALF2_FIELDS.update({9: (16, 16, True)}),
    # EM2 9 a byte (s8, as EM2 c): NOT discriminated (PASS: 1 and 5)
    'alf2_em2_9_byte': lambda: PU.ALF2_FIELDS.update({9: (0, 8, True)}),
    # U3e third step (instruction 32 compared as enqueue_goal, the
    # descriptor's two writes declared; u3_goals.cmp_enqueue_external):
    # the generic compare (the second step's pin): FAIL 32
    'ege_generic_compare': _set(U3, EGE_AS_ENQUEUE=False),
    # the cache field's write not declared: FAIL 32 (heap e0002753)
    'ege_cache_undeclared': _set(U3, EGE_CACHE=False),
    # the cache field wanted {COD, code}: FAIL 32
    'ege_cache_cod': _set(U3, EGE_CACHE_TAG=0x26),
    # the module field's write-back not declared: FAIL 32 (heap e0002754)
    'ege_module_undeclared': _set(U3, EGE_MODULE=False),
    # the module field wanted unchanged (no dereference): FAIL 32
    'ege_module_raw': _set(U3, EGE_MODULE_DEREF=False),
    # cells 13 / 14 wanted R13 / R12 (swapped): FAIL 32
    'ege_cells_13_14_swapped': _set(U3, EGE_CELLS_13_14=((13, 0x13), (14, 0x12))),
}
SUPERSEDED = {}


def main(argv):
    if '--inject' in argv:
        name = argv[argv.index('--inject') + 1]
        INJECT[name]()
        print('injected: %s' % name)
    import contextlib
    import io
    buf = io.StringIO()
    with contextlib.redirect_stdout(buf):
        out, n = U3.run('-v' in argv, prog='ipl')
    pinned = out['fail'] and IPL_FAIL and tuple(out['fail'][:3]) + (list(out['fail'][3]),) == IPL_FAIL
    for ln in buf.getvalue().splitlines():
        # the pinned difference is not a failure of this check (suite_verdict
        # counts every FAIL line): printed as 'diff' when it is IPL_FAIL
        if pinned and ln.startswith('FAIL %2d ' % IPL_FAIL[0]):
            ln = 'diff' + ln[4:] + '  (as pinned)'
        print(ln)
    got = dict(steps=n, matched=out['matched'], words=out['words'],
               stop=out['stop'] and '%d %s %s' % (out['stop'][0], out['stop'][2],
                                                  ':'.join(out['stop'][3].split(':')[:2])))
    fail = out['fail'] and tuple(out['fail'][:3]) + (list(out['fail'][3]),)
    ok = got == IPL_PINNED and fail == IPL_FAIL
    print('u3e ipl: %d of %d instructions matched, %d held microinstructions, stop %s,'
          ' fail in %s: %s'
          % (got['matched'], n, got['words'], got['stop'], fail and fail[0], 'PASS' if ok else
             'FAIL (pinned %s; fail %s)' % (IPL_PINNED, out['fail'])))
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
