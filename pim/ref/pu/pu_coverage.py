#!/usr/bin/env python3
"""How much of the held control store the pinned ref/pu runs execute:
distinct microaddresses executed by check_pu.py, u2_append.py,
u3_goals.py and u3e_ipl.py (every PU they make; a word evaluated and not committed, as
check_pu's case_branch landing 2d3f, counts: U3e first item, so that the
Bluespec PU's count, which commits every word, can equal it), against the non-zero words of image 2
(0..67ff of the KL1 WCS) and of syspsi (6800 up).  The gate U4 puts on
removing mkPimmExec's sequencer (docs/pu_microcode_plan.md, U4) is read
against this.  About 15 s.

  pu_coverage.py          print the counts
  pu_coverage.py --check  FAIL if they differ from COVERAGE_PINNED
                          (tools/state.py prints the pin)

The Bluespec PU's own count (the words it executed in lockstep) is
u4_lockstep.BSV_COVERAGE_PINNED, measured from the bench's output.
"""
import contextlib
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'asm'))
import pu  # noqa: E402

# 596 -> 609 (U3e second step, 2026-11-30: ALF 2 decoded, instruction 32
# runs to its end); 609 -> 635 (U3e fourth step: instructions 34-44);
# 635 -> 643 (U3e fifth step: instructions 44-55, put_constant's side case);
# 643 -> 698 (U3e sixth step: instructions 56-163, display_console's console
# request 0e97-0f3e, less_than, b_shift_left); 698 -> 708 (U3e seventh step:
# put_marked_value 327c / 3282 / 3283, new_vector 1e7a-1e7d with 0d87's);
# 708 -> 747 (U3e eighth step: new_vector 1e7e-1e88, 1ee8-1ef8, 1f0e-,
# 3331-3346, to its end); 747 -> 771 (U3e ninth step: put_variable 31d4-31d8
# at 166, merge 3e54-3e64 with 3325-3328 / 3337-3339 at 167); 771 -> 781
# (U3e tenth step: b_subtract 2938-293a at 170, and to 176's switch_on_non_list
# suspend path 2447, 2444, 24b1, 24b2, 24b8, 3a33-3a40); 781 -> 793 (U3e
# eleventh step: MRP_SOME_ON, instructions 177-338 and 339's merger
# unify path to 3c46, and the stream program's changed paths); 793 -> 837
# (U3e twelfth step: 339's merger unify-time half to its end, 3c46-3d8a,
# 0df6, 0e12, 3c4d-3c51, 3c10, 3cca / 3ccb); 837 -> 851 (the merger
# replacement: 339 runs the copying arm under merger_mrb, 340-348 and
# 349's read_variable to 34a1); 851 -> 871 (U3e thirteenth step: 349's
# refo row and 3440 table, 350 switch_on_non_vector, 351
# switch_on_constant's pair search to 2481); 871 -> 876 (U3e fourteenth step: 352-389 to put_constant, the dpt_ir words)
# 876 -> 890 (U3e fifteenth step: 390-415, the 23:FC set-up words 35e8-35ec, 36a7, the switch_on_non_vector string row 2416-2417, 24ba-24bc)
# 890 -> 914 (U3e sixteenth step: 417-428: the hash routine 26e1-26e4, 26d6, 26e9-26f6; get_value 0940 (418); switch_on_non_integer 32e1 (422); integer 3ac1; and 3b08-3b09)
# 914 -> 985 (U3e seventeenth step: instructions 429-554 of the ipl run)
# 1026 -> 1058 (U3e nineteenth step: instructions 1008-1131 of the ipl run: wait_value 38d6-3a40, 34be-34db, the string compare 3536-354d, 0e3b / 09d0 / 09d1, 323c / 3243, 1d88-1d94)
# 1058 -> 1079 (U3e twentieth step: calculate_priority_from_minimum 1dda-1de8 to its end, the multiply 1d9a-1da8 and the table rows 1d84 / 1d86 / 1d88 / 1d8d / 1d8e / 1d91)
# 1079 -> 1084 (U3e twenty-first step: set_marked_value's REFx row 32a1, 3298, 3299, the ATOMx row 32a5, 32b4)
# 1084 -> 1078 (F1 close, 2026-12-05: the ipl runs the merger's reuse arm on
# the held MRB; 47 words lost, the copying arm 3c04, 3d8b-3d9a, the strmx arm
# 3e35-3e40 and their callers; 41 gained, the reuse arm 3c47/3c48, 3cff-3d09,
# get_value's chain col_free 0cda-0cf9 / 0d52, collect_vector's row 4 3012,
# 306c, 3078-307c)
# 1078 -> 1098 (F3 family (C), 2026-12-05: enqueue_goal_with_priority 4c5c-4c66,
# 4d1a-4d3e on the ipl's 1142 and prio's 4, and execute's 4cc5 up to the stop)
# 1098 -> 1161, syspsi 0 -> 6 (F3 family (C) continued, 2026-12-05: execute's
# slit arm 4cc5-4d02, proceed's event arm 21d7-2224 and empty arm 21b2-21ca,
# the firmware-order steps' words, and 1152's unbound arm 2400, 6c07-6c81)
# syspsi 6 -> 0 (F3 family (C) continued past 1152, 2026-12-06: 1152's S stage
# dereferences (setup.X_TDAR_DEREF), so 2401 takes the UNDF row 241a -> 24b1,
# words already run elsewhere; 2400 and the trap words 6c07-6c81 are no longer
# reached; image 2 unchanged at 1161)
# 1161 -> 1170 (PROBE 202, 2026-12-06, u3_goals.probe_segment: halt's
# 0ef0 0ef1 0ef4 0ef5 0ef7-0efb; its console tail 0f1f-0f3e was run before)
# 1170 -> 1187 (F3 (C), the event arm past 4828, 2026-12-07: START's own
# 2056-2061 in u3e's boot, u3_goals.START_CLEARS, with 2099-209e and 209b)
# 1187 -> 1220 (owner, 2026-12-07, "Follow firmware": START 20a8-20c0 in
# its own order, u3e stops at 475 new_atom 4e8a; START's network set-up and
# new_atom's empty-supply arm are new words; u3e_ipl's second run, the old
# boot with the set-up skipped, OURS order, keeps the 476-1157 words)
# 1220 -> 1284 (MC-OPEN-1, 2026-12-30: CCF 1b at the cold start's 2038 read
# as plain writes, u3_goals.ECR_FILL; 2038 runs to its return and
# crr_proceed_short carries 219f -> 2278.  OBSERVED: with u3_goals.ECR_ON off
# the count is 1220 again)
# 1284 -> 1286 (MC-RUN short runs, 2027-01-01: both carried to the end,
# 2278 read as F4's pk_jmpf8 and the run-out arm run).
COVERAGE_PINNED = dict(img2_run=1286, img2_nz=18343, psi_run=0, psi_nz=5213)
PSI_FROM = 0x6800


def nonzero(img):
    kl1 = sum(1 for i in range(min(len(img), PSI_FROM)) if img[i])
    return kl1, sum(1 for i in range(PSI_FROM, len(img)) if img[i])


def measure():
    inst = []
    orig, oeval = pu.PU.__init__, pu.PU.evaluate
    evaluated = set()

    def init(self, *a, **k):
        orig(self, *a, **k)
        inst.append(self)

    def evaluate(self, upc):
        c = oeval(self, upc)
        evaluated.add(c['micro_pc'])        # also a word evaluated and not committed
        return c
    pu.PU.__init__, pu.PU.evaluate = init, evaluate
    try:
        import check_pu
        import u2_append
        import u3_goals
        import u3e_ipl
        for m in (check_pu, u2_append, u3_goals, u3e_ipl):
            with contextlib.redirect_stdout(io.StringIO()):
                try:
                    m.main([m.__name__])
                except SystemExit:
                    pass
    finally:
        pu.PU.__init__, pu.PU.evaluate = orig, oeval
    ex = set(evaluated)
    for p in inst:
        ex.update(u for u, _ in p.trace)
    kl1, psi = nonzero(inst[0].img)
    return dict(img2_run=len([u for u in ex if u < PSI_FROM]), img2_nz=kl1,
                psi_run=len([u for u in ex if u >= PSI_FROM]), psi_nz=psi)


def line(c):
    return ('image 2: %d of %d non-zero words executed (%.1f%%); syspsi: %d of %d'
            % (c['img2_run'], c['img2_nz'], 100.0 * c['img2_run'] / c['img2_nz'],
               c['psi_run'], c['psi_nz']))


def main(argv):
    c = measure()
    print('ref/pu pinned runs: ' + line(c))
    if '--check' in argv and c != COVERAGE_PINNED:
        print('FAIL coverage moved: %s, pinned %s' % (c, COVERAGE_PINNED))
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
