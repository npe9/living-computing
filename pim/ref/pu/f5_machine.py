#!/usr/bin/env python3
"""F5: the machine around the Bluespec PU (bsv/PimKl1Machine.bsv) booting
ipl:boot/0 in Bluesim, against ref/pu (docs/pu_fast_plan.md F5).

The machine gets a start state and runs: the instruction cells from its own
memory, the held decode table, the S stage, the held microinstructions.  No
tape.  What is not Bluespec: the memory (bsv/PimKl1PuMem.c, the CU's
stand-in) and the devices.  At the idle goal with no event pending the bench
asks this driver, which plays the FEP, the SCSI bus and the alarm with
f4_count's own functions (deliver_reply, fire_alarm, ref/pimm/fep.py; OURS,
owner decisions 19-22, 30, 36, 39) on the machine's memory.

  pypy3 ref/pu/f5_machine.py
      the bounded check of run_tests.sh: from instruction 0, BOUNDED
      instructions, every microcycle record compared with ref/pu's as text,
      then the whole state and memory; and, when the checkpoint set is there,
      the last stretch of the boot, from its last checkpoint to the idle stop
  pypy3 ref/pu/f5_machine.py --trace START N
      the same from a checkpoint (f4_ckpt) or an instruction past one
  pypy3 ref/pu/f5_machine.py --pieces [--jobs N] [FROM TO]
      the boot cut at ref/pu's checkpoints: each stretch run on the machine
      from one checkpoint, its end compared with the next
  pypy3 ref/pu/f5_machine.py --counted [--check] [--resume] [--to N]
      from instruction 0 to the idle stop in one run; --check: at every
      checkpoint the registers, flags, latches, counts, every memory cell and
      the devices' log are compared with ref/pu's; --resume: from the last
      state this run saved (every SAVE_EVERY instructions, two kept)

Built and run by bsv/run_pu_machine.sh.  PyPy for anything that loads the
checkpoints (they are PyPy pickles).  Work files: build/f5_machine/
(gitignored: the tables hold words of the held stores).
"""
import array
import contextlib
import io
import multiprocessing
import os
import pickle
import shutil
import struct
import subprocess
import sys
import threading
import time
from types import SimpleNamespace as NS

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
import u4_lockstep as U4  # noqa: E402
import pu as PU  # noqa: E402
import setup as SU  # noqa: E402
import f5_segments as SEG  # noqa: E402

WORK = os.path.join(PIM, 'build', 'f5_machine')
OBJ = os.path.abspath(os.environ.get('PU_MACHINE_OBJ') or os.path.join(WORK, 'obj'))
TABLES = os.path.join(WORK, 'tables')
SAVE = os.path.join(WORK, 'save')
SAVE_EVERY = 10000000
# the runs outside run_tests.sh, OBSERVED (tools/state.py prints them):
# ref/pu/readme/f5_machine.md has the commands
COUNTED_SEEN = dict(date='2026-12-20', matched=200226415, words=1094520003, checkpoints=229,
                    stop='the idle stop at Shell>>')
# F5 CU (ref/pu/readme/f5_cu.md): the counted boot on the CU, 2026-12-22
CU_SEEN = dict(date='2026-12-22', i_hit=393572368, i_miss=6880462, d_read_hit=191293574, d_read_miss=13445886,
               d_write_hit=128924842, d_write_miss=3582264, stall=477387653, waited=356609088,
               bluesim=9352568837)
# the same since the pipeline (readme/f5_pipeline.md), the final code's counted run
PIPE_SEEN = dict(date='2026-12-22', i_hit=456538159, i_miss=7518061, stall=486314039, waited=463531099,
                 bluesim=2687992344, e_cycles=1403299640, read_stall=279563613, queue_stall=29216024,
                 d_wait=437896519, rs=646569770)
# the second step (R / S overlap E, readme/f5_pipeline.md row 16), counted run 2026-12-24
PIPE2_SEEN = dict(date='2026-12-24', i_hit=503805396, i_miss=8241897, stall=497065188, waited=483302850,
                  bluesim=2373741739, e_cycles=1412075105, read_stall=286085429, queue_stall=31469673,
                  d_wait=418707992, rs=342732227, s_ahead=193981357, s_redo=23714191, s_drop=31071079,
                  s_lockwait=3944)
# the third step (the instruction boundary, readme/f5_pipeline.md row 21), counted run 2026-12-25
PIPE3_SEEN = dict(date='2026-12-25', i_hit=503635693, i_miss=8241817, stall=497062860, waited=484906123,
                  bluesim=2284001637, e_cycles=1414633632, read_stall=286226144, queue_stall=33887485,
                  d_wait=416826374, rs=452541631, chain=16467411, runs=200226415, no_offer=160399832,
                  npc=13115538, own_write=10243634, s_ahead=189590805, s_redo=23438653, s_drop=31057234,
                  s_lockwait=14034)
# the CU's Harvard step (readme/f5_cu.md "Harvard": the I-cache served beside the D-cache over a
# shared main memory), counted run 2026-12-25
PIPE4_SEEN = dict(date='2026-12-25', i_hit=504031670, i_miss=8242036, stall=508885438, waited=467078519,
                  bluesim=2233873504, e_cycles=1405047810, read_stall=275233418, queue_stall=35294389,
                  d_wait=382796466, rs=446029228, chain=17119113, runs=200226415, dual=52332772,
                  both_miss=63664, i_mem_wait=7919834, d_mem_wait=3900779)
# F5 timing's P1 and P3 (readme/f5_timing.md "P1 and P3": rule 21 (b) from the eop word's
# fields, the end's pc the cycle after), counted run --check 2026-12-26: every count equal to
# PIPE4_SEEN's (the two changes move no cycle)
PIPE5_SEEN = dict(date='2026-12-26', i_hit=504031670, i_miss=8242036, stall=508885438, waited=467078519,
                  bluesim=2233873504, e_cycles=1405047810, read_stall=275233418, queue_stall=35294389,
                  d_wait=382796466, rs=446029228, chain=17119113, runs=200226415, dual=52332772,
                  both_miss=63664, i_mem_wait=7919834, d_mem_wait=3900779, npc=13038198,
                  own_write=10635213)
# R and S as two stages (readme/f5_pipeline.md "The split"), counted run --check 2026-12-27
PIPE6_SEEN = dict(date='2026-12-27', i_hit=535754686, i_miss=8484332, stall=518973109, waited=480710973,
                  bluesim=2101497746, e_cycles=1413482228, read_stall=280820584, queue_stall=38141641,
                  d_wait=449303594, rs=238711924, chain=36251370, runs=200226415, dual=72617147,
                  both_miss=42835, i_mem_wait=12502374, d_mem_wait=5297699, npc=13388012,
                  own_write=14351590, s_ahead=192371191, s_redo=42055708, s_drop=31457694)
# clear_D_Cache (readme/f5_cu.md "clear_D_Cache": MCR 02 and 03 in the CU, the I-cache refilling
# from main memory), counted run --check 2026-12-30 (~/pim-suites/f5dcache/counted.log)
PIPE7_SEEN = dict(date='2026-12-30', i_hit=535754700, i_miss=8484332, stall=519363883, waited=481310253,
                  bluesim=2102134977, e_cycles=1414159256, read_stall=280672056, queue_stall=38967197,
                  d_wait=449288054, rs=238687667, chain=36256357, runs=200226415, dual=72625626,
                  both_miss=43051, i_mem_wait=12495329, d_mem_wait=5308524, npc=13387973,
                  own_write=14352178, s_ahead=192374344, s_redo=42056263, s_drop=31457694,
                  misc_set=502, clears=171606, clears_idx=52275, clear_wb=65871, misc_other=0,
                  i_from_dirty_d=0)
# the bounded check's CU counts and timing, pinned (2026-12-22): 0-10000 and
# the last stretch (caches empty at its start); a change of the CU's timing,
# index or policy moves them (f5_cu.md "Injections": cu_timing_only)
# re-pinned 2026-12-27 for the split of R and S (readme/f5_pipeline.md "The split"): R / S less
# in the open (b_setup), D one bundle further ahead (I misses up), the interlock's re-reads at
# once and so more of them (b_s_redo), more eop words served (p_chain)
CU_BOUNDED = {'first': dict(i_miss=1941, d_read_miss=1855, d_read_stack_part=3, d_write_miss=792,
                            d_write_stack_noload=7627, store_back=6769, stall_cycles=164937, wait_cycles=151020,
                            bluesim=419420,
                            # F5 pipeline: the timing oracle (ref/pu/readme/f5_pipeline.md); re-pinned
                            # 2026-12-24 for the second step (R / S overlap E, row 16): the
                            # I misses rise (D two ahead while R / S holds a bundle), R / S
                            # cycles fall
                            p_cycles=248875, p_stall_read=58892, b_fetch=28708, b_setup=10578, b_refetch=1172,
                            b_s_redo=1629, b_s_ahead=9261, b_s_drop=1633,
                            # re-pinned 2026-12-25 for the CU's Harvard step (f5_cu.md "Harvard"):
                            # the I-cache served beside the D-cache over a shared main memory
                            cu_dual=1732, cu_both_miss=8, i_mem_wait=2418, d_mem_wait=2168),
              # re-pinned 2026-12-25 for the third step (the instruction boundary, row 21):
              # the first stretch is traced (a word a step, no eop chain): unchanged; the
              # last: no end record (b_run = p_cycles), 3004 eop words take S's set-up, E
              # ends sooner so R / S and D are less hidden (b_setup, b_fetch up), the
              # interlock's counts move with the earlier starts
              'last': dict(i_miss=7673, d_read_miss=5636, d_read_stack_part=2, d_write_miss=892,
                           d_write_stack_noload=199, store_back=2600, stall_cycles=258502, wait_cycles=248341,
                           bluesim=560549,
                           p_cycles=399367, p_stall_read=110919, b_fetch=118127, b_setup=43055, b_refetch=3902,
                           b_refetch_cancel=2054, b_cancel=2263, b_s_redo=4532, b_s_ahead=23188, b_s_drop=4430,
                           b_run=399367, p_chain=4261, p_chain_nooffer=18496, p_chain_npc=2160, p_chain_hz=1498,
                           # the CU's Harvard step, 2026-12-25 (as 'first')
                           cu_dual=10776, cu_both_miss=82, i_mem_wait=12658, d_mem_wait=8063)}


def cu_checks(c):
    """F5 clear_D_Cache (readme/f5_cu.md "clear_D_Cache"): the CU's counts that
    fail any run, whatever its pins -> the failures.  Count 18: an I refill
    got a word older than a dirty D line held (the I-cache refills from main
    memory; the software's clear_D_Cache must have written new code back);
    count 27: an execute_misc_write with an MCR code the CU does not model"""
    bad = []
    if c.get('i_from_dirty_d', 0):
        bad.append('i_from_dirty_d: %d I-refill words stale against a dirty D line' % c['i_from_dirty_d'])
    if c.get('cu_misc_other', 0):
        bad.append('cu_misc_other: %d execute_misc_write with an MCR code not modelled' % c['cu_misc_other'])
    return bad


def cu_pinned(which, c):
    """the bounded check's counts against CU_BOUNDED -> the differences
    (F5_PIN_SOFT=1: printed, not failed, while a timing change is made);
    cu_checks' failures always fail"""
    hard = ['%s %s' % (which, b) for b in cu_checks(c)]
    if hard:
        return hard
    if os.environ.get('F5_PIN_SOFT'):
        for k, v in CU_BOUNDED[which].items():
            if c.get(k, 0) != v:
                print('f5 machine: pin %s %s: pinned %d, now %d' % (which, k, v, c.get(k, 0)))
        return []
    return ['%s %s: pinned %d, now %d' % (which, k, v, c.get(k, 0))
            for k, v in CU_BOUNDED[which].items() if c.get(k, 0) != v]


SEGMENTS_SEEN = dict(date='2026-12-20', segments=458, words=2626717, held=5049, of=5049)
BOUNDED = 10000
W = U4.word
GO, SETPC, DUMP, SETCNT, WORDLO, WORDHI = 0x20, 0x21, 0x22, 0x23, 0x24, 0x25
EVENTS = ('limit', 'idle', 'S stage', 'PU', 'frames pending', 'next address')
SS_STOPS = {1: 'the instruction cell was never written', 2: 'the cell\'s tag names no decode class',
            3: 'no set-up form for the decode entry', 4: 'an operand not set or not a value',
            5: 'the dereference reached a cell never written', 6: 'a start row ref/pu has not run',
            7: 'An index over 63'}


class Bad(Exception):
    pass


# --- the tables of the S stage, from the held decode table and setup.py ----
FORM = {n: i for i, n in enumerate((
    'none', 'plain', 's_odpf3', 's_odpf0', 's_odpf7', 'f_r_r', 's_odpf3_xy', 'label', 'label_odsf',
    'label_cell', 'label_mdr1', 'label_mdr2', 's_tag', 'collect', 'x_tdar', 'x_tdar0', 's_odpf3_dff3',
    's_odpf3_bn', 's_bn_body', 'sp_ir'))}
SDEC = (('form', 5), ('mdr', 3), ('mar', 3), ('opsel', 2), ('start', 16), ('immv', 1), ('imm', 8),
        ('emo1', 4), ('emo2', 6), ('tcol', 3), ('odpf', 3), ('odsf', 2), ('c8', 1), ('cst', 2), ('head', 2),
        ('at_entry', 1), ('m1odpf3', 1), ('m1direct', 1), ('other_mrp', 1), ('other4', 1), ('dmrb4', 1),
        ('mmrb4', 1), ('cmatch4', 1), ('xderef', 1), ('coll_other', 1), ('g4direct', 1), ('g4match', 1),
        ('gmdr2y', 1), ('fama3', 1))
SDEC_BITS = sum(n for _, n in SDEC)
MAR = {None: 0, 'arg_x': 1, 'arg_op': 2, 'sp': 3, 'x_val': 4}
OPSEL = {'x': 0, 'y': 1, 'op': 2}


def readings():
    """setup.py's readings this S stage is written for: a switch moved (an
    injection, a new milestone) must not pass unseen"""
    import synth_check as SC
    import synth_data as SD
    want = [(SU, 'ODPF3_SHIFT', 2), (SU, 'S_TDAR_ODPF3', True), (SU, 'ODPF0_OWN_ROW', True),
            (SU, 'ODPF0_OWN_MAR1', True), (SU, 'ODPF0_REFX_ROW', 4), (SU, 'ODPF0_REFX_MAR1', True),
            (SU, 'ODPF0_TDAR', True), (SU, 'ODPF0_OTHER_ROW', 4), (SU, 'ODPF7_MAR1_ARG', True),
            (SU, 'ODPF7_COND', True), (SU, 'ODPF7_COND_MRB_BLIND', False), (SU, 'FRR_MDR2_FUNCTION', True),
            (SU, 'ODPF3_XY_TESTED', 2), (SU, 'ODPF3_XY_COND', True), (SU, 'NANO_ODPF1', True),
            (SU, 'LABEL_ODSF_MDR2_EMO1', (1,)), (SU, 'LABEL_CELL_ADDR', False), (SU, 'LABEL_CELL_MAR1', True),
            (SU, 'LABEL_CELL_COND', True), (SU, 'LABEL_MDR1_X', False), (SU, 'LABEL_MDR1_MDR2_EMO1', True),
            (SU, 'EXECUTE_MDR1_EMO1', True), (SU, 'S_TAG_MAR2', True), (SU, 'S_MAR1_ODSF1', True),
            (SU, 'S_MAR1_DIRECT_STALE', True), (SU, 'S_MDR2_OWN', True), (SU, 'S_REPORTS_DIRECT', {'COL': False}),
            (SU, 'S_ENTRY', 0), (SU, 'S_MATCH_MRB_ON', True), (SU, 'S_CHAIN_MATCH', True),
            (SU, 'S_MATCH_DIRECT_MRB', 1), (SU, 'S_OTHER_ROW_MRP_VALUE', False), (SU, 'S_OTHER_ROW', 4),
            (SU, 'S_TDAR_ODPF4', True), (SU, 'S_DIRECT_MRB_ROW', 1), (SU, 'S_CHAIN_ODPF4', True),
            (SU, 'S_CHAIN_ROW', True), (SU, 'CHAIN_SRP_TRUE', False), (SU, 'S_CHAIN_MAR1_PTR', True),
            (SU, 'COLLECT_OTHER_ROW', 4), (SU, 'X_TDAR_MAR1_PTR', True), (SU, 'X_TDAR_MAR2', True),
            (SU, 'X_TDAR_REPORTS', True), (SU, 'X_TDAR_FORCE', {}), (SU, 'ODPF2_OTHER_ENTRY', True),
            (SU, 'ODPF2_OTHER_TAGS', {6, 7}), (SU, 'ODPF2_OTHER_DEREF', True), (SU, 'ODPF2_UNBOUND_ROW', 4),
            (SU, 'ODPF2_S_COND', True), (SU, 'MRP_SOME_ON', True), (SU, 'S_COL_ONE_UNBOUND', True),
            (SU, 'UNBOUND_ROW5', 0x12), (SU, 'R_REC', 0x10), (SU, 'R_SP', 2), (SU, 'ENQ_HEAD_STALE', set()),
            (SC, 'VEC_TDAR_COL', [None]), (SC, 'FAMA3_ODPF2_ROW', [4]), (SC, 'FAMA4_EXT_DEREF', [False]),
            (SC, 'FAMA6_BN_MAR2', ['y']), (SD, 'FAMG_DIRECT_ROW', [None]), (SD, 'FAMG_TWIN_OTHER', [True]),
            (SD, 'FAMG_OTHER_PTR', [6, 7])]
    moved = ['%s %r' % (n, getattr(mod, n)) for mod, n, v in want if getattr(mod, n) != v]
    if SC.FAMA7_MODE['form'] != 'xy':
        moved.append('FAMA7_MODE')
    if [SU.TDAR_COLUMN(i) for i in range(8)] != [7 - i for i in range(8)] \
            or [SU.ODPF0_COLUMN(i) for i in range(8)] != [7 - i for i in range(8)]:
        moved.append('TDAR_COLUMN')
    if moved:
        raise Bad('setup.py reads otherwise than PimKl1Machine.bsv: %s' % ', '.join(moved))


def entry(fw, name):
    """the sdec fields of one decode entry -> (fields, tag maps)"""
    import synth_check as SC
    import synth_data as SD
    idx, start, imm = fw.kl1_entries()[name]
    b, nc = SU.base(name), SU.nano(fw, idx)
    f = dict.fromkeys([n for n, _ in SDEC], 0)
    tags = [0, 0, 0]
    form = SU.FORMS.get(b)
    if form is None:
        return f, tags
    mdr, mar = form
    kind = mdr if mdr in FORM and mdr not in ('none', 'plain') else 'plain'
    f.update(form=FORM[kind], start=start, immv=int(imm is not None), imm=imm or 0, emo1=nc['EMO1'],
             emo2=nc['EMO2'], tcol=7 - nc['TDPF'], odpf=nc['ODPF'], odsf=nc['ODSF'], c8=int(b in SU.IR_C8))
    o, s = nc['ODPF'], nc['ODSF']
    ok = {'s_odpf3': o == 3 and imm is not None, 's_odpf0': o == 0 and imm is not None,
          's_odpf7': o == 7 and imm is not None,
          'f_r_r': (o, nc['OS1F'], nc['OS2F']) == (0, 1, 4), 's_odpf3_xy': o == 3 and imm is not None,
          's_odpf3_dff3': o == 3 and imm is not None, 's_odpf3_bn': o == 3 and imm is None,
          's_bn_body': o == 2 and nc['OS1F'] == 7 and imm is None, 'label_odsf': SU.LABEL_ODSF_MAR.get(s) == 'MAR1',
          'label_mdr1': s in SU.LABEL_MDR1_ODSF and nc['OS1F'] == 2, 'label_mdr2': SU.LABEL_ODSF.get(s) == 'MDR2',
          'label_cell': imm is not None, 's_tag': imm is not None, 'collect': o == 1 and imm is not None,
          'x_tdar': o == 2 and imm is None, 'x_tdar0': o == 0 and imm is None}.get(kind, True)
    if kind in ('s_odpf3', 's_odpf0', 's_odpf7', 's_tag'):
        f['opsel'] = OPSEL[mar]
    elif kind == 'f_r_r':
        f['opsel'] = OPSEL['y']
    elif kind in ('plain', 'collect'):
        f['mar'] = MAR[mar]
        if kind == 'plain':
            f['mdr'] = {None: 0, 'c16': 1, 'c24': 2, 'a24': 3, 'x': 4, 'y': 5}[mdr]
            f['opsel'] = OPSEL['y'] if mdr == 'y' else OPSEL['x']
            if mdr == 'y' and mar == 'x_val':
                raise Bad('%s: MDR1 from y and MAR1 from x' % name)
        if o == 1:
            f['head'] = 3 if s in SU.ODSF_MDR else {'MAR1': 1, 'MAR2': 2}.get(SU.ODSF_MAR.get(s), 0)
            ok = ok and f['head'] != 0
    elif kind == 'label' and o == 1:
        f['head'] = {'MAR1': 1, 'MAR2': 2}.get(SU.ENQ_HEAD.get(s), 0)
        ok = ok and f['head'] != 0
    if not ok:
        f['form'] = 0
        return f, tags
    f['cst'] = {None: 0, 'a24': 1, 'c16': 2, 'y': 3}[SU.S_CONST.get(b)]
    f['m1direct'] = int(o == 6 and (s == 1 or s == 2 and b in SU.S_MAR1_ODSF2_ENTRIES))
    f['m1odpf3'] = int(s == 1 and b in SU.S_MAR1_ODPF3_ENTRIES)
    for n, st in (('at_entry', SU.S_OTHER_AT_ENTRY), ('other_mrp', SU.S_OTHER_ROW_MRP),
                  ('other4', SU.S_OTHER_ODPF4_ENTRIES), ('dmrb4', SU.S_DIRECT_MRB_ODPF4_ENTRIES),
                  ('mmrb4', SU.S_MATCH_MRB_ODPF4), ('cmatch4', SU.S_CHAIN_MATCH_ODPF4), ('xderef', SU.X_TDAR_DEREF),
                  ('coll_other', SU.COLLECT_OTHER_ROW_KINDS), ('g4direct', SD.FAMG_ODPF4_DIRECT),
                  ('g4match', SD.FAMG_ODPF4_MATCH), ('gmdr2y', SD.FAMG_MDR2_Y), ('fama3', SC.FAMA3_BODIES)):
        f[n] = int(b in st)
    for k, own, data in SU.ODPF2_UNBOUND:
        if k == b:
            tags[own & 1] |= 1 << data
    for k, own, data in SU.ODPF0_REFX:
        if k == b:
            if own != imm | 1:
                raise Bad('ODPF0_REFX %s on tag %02x' % (k, own))
            tags[1] |= 1 << data
    if kind == 's_odpf7':
        tags[2] = sum(1 << t for t in SU.ODPF7_TAGS_RUN)
    elif f['fama3']:
        tags[2] = sum(1 << t for t in range(64) if t & ~1 not in (0, 6) and t not in SC.FAMA3_UNBOUND)
    return f, tags


def tables(p):
    """build/f5_machine/tables: wcs, tgt, sdec, stags, anext"""
    import pu_store
    import state as ST
    readings()
    os.makedirs(TABLES, exist_ok=True)

    def put(name, width, rows):
        tmp = os.path.join(TABLES, '%s.%d' % (name, os.getpid()))
        with open(tmp, 'w') as f:
            f.write(''.join('%0*x\n' % (width, x) for x in rows))
        os.replace(tmp, os.path.join(TABLES, name))
    wcs = [x or 0 for x in pu_store.stores().kl1_wcs]
    put('wcs.hex', 16, wcs)
    put('tgt.hex', 2, [p.tgt[c][t] for c in range(8) for t in range(64)])
    names = SU.kl1_names(p.fw)
    dec, tag = [], []
    for i in range(512):
        n = names.get(0x200 + i)
        f, t = entry(p.fw, n) if n else (dict.fromkeys([k for k, _ in SDEC], 0), [0, 0, 0])
        x = 0
        for k, w in SDEC:
            if not 0 <= f[k] < 1 << w:
                raise Bad('%s: %s %r over %d bits' % (n, k, f[k], w))
            x = x << w | f[k]
        dec.append(x)
        tag.append(t[0] << 128 | t[1] << 64 | t[2])
    put('sdec.hex', (SDEC_BITS + 3) // 4, dec)
    put('stags.hex', 48, tag)
    if any(a >= 1024 for a in ST.A_STAGE_NEXT):
        raise Bad('A_STAGE_NEXT over the table')
    put('anext.hex', 9, [1 << 32 | ST.A_STAGE_NEXT[a] if a in ST.A_STAGE_NEXT else 0 for a in range(1024)])


# --- a PU's state as the bench's words ---------------------------------------
def state_words(p):
    """{(op, index): word}: the PU's whole state as PimKl1Pu.bsv's dump gives it"""
    s = U4.snap(p)
    out = [U4.vword('R', n, s['r'].get(n)) for n in range(32)]
    out += [U4.vword('W', n, s['w'].get(n)) for n in range(32)]
    out += [U4.vword('A', n, s['an'].get(n)) for n in range(64)]
    out += [U4.vword('WR', U4.WR_CODE[r], s['wr'].get(r)) for r in U4.WR_ORDER]
    for n, i in U4.FLAG_ID.items():
        out.append(W('FLAG', i, int(n in s['flags']), val=int(bool(s['flags'].get(n)))))
    c = s['cond']
    k = U4.K_NONE if c is None else U4.kind(c)[0] if isinstance(c, PU._Poison) else U4.K_VAL
    out.append(W('COND', k=k, val=int(bool(c)) if k == U4.K_VAL else 0))
    cc = s['cc']
    out.append(W('CC', aux=0 if cc is None else 1 if cc == 'S' else 2, val=cc if isinstance(cc, int) else 0))
    t = s['tdar']
    out.append(W('TDAR') if t is None else
               W('TDAR', k=1 if t[0] == 'S' else 2, tag=t[1], val=0 if t[0] == 'S' else t[0]))
    a = s['alf']
    if a is None:
        out.append(W('ALF'))
    elif isinstance(a, PU._Poison):
        out.append(W('ALFP', 3))
    else:
        x, y, v = a
        out += [U4.vword('ALFP', 0, x), U4.vword('ALFP', 1, y),
                U4.vword('ALFP', 2, v if v is None or isinstance(v, PU._Poison) else (0, v & U4.M32))]
    for n, i in U4.SREG_POKE.items():
        out.append(U4.vword('SREG', i, s['sreg'].get(n)))
    out.append(U4.vword('SREG', U4.SREG_DPT, s['dpt']))
    out.append(U4.vword('IR', 0, s['ir'], aux=int(bool(s['c8']))))
    out.append(W('MODE', val=s['mode']))
    if s['mstk']:
        raise Bad('micro stack not empty at an instruction boundary')
    return out


def keyed(words):
    """the words by (op, index), what is not state left out"""
    skip = {(U4.OP['WR'], 0), (U4.OP['WR'], 3)}
    return {(w >> 56, w >> 48 & 255): w for w in words
            if w >> 56 != 0xff and (w >> 56, w >> 48 & 255) not in skip}


def state_diff(want, got):
    a, b = keyed(want), keyed(got)
    nm = {v: k for k, v in U4.OP.items()}
    return ['%s %02x ref %s bsv %s' % (nm.get(k[0], k[0]), k[1], '%016x' % a[k] if k in a else '-',
                                        '%016x' % b[k] if k in b else '-')
            for k in sorted(set(a) | set(b)) if a.get(k) != b.get(k)]


def pack(v):
    k, t, x = U4.kind(v)
    return k << 40 | t << 32 | x


def unpack(d):
    k = d >> 40 & 15
    if k == U4.K_NONE:
        return None
    if k == U4.K_VAL:
        return d >> 32 & 255, d & U4.M32
    return {U4.K_POISON: PU.POISON, U4.K_STALE: PU.STALE, U4.K_UNKNOWN: PU.UNKNOWN}[k]


# --- the Bluesim machine -----------------------------------------------------
# F5 CU milestone: PimKl1Cu.bsv's counts, in count(i)'s order
CU_NAMES = ('i_hit', 'i_miss', 'd_read_hit', 'd_read_miss', 'd_read_stack_part', 'd_write_hit',
            'd_write_miss', 'd_write_stack_noload', 'store_back', 'flush_store_back', 'i_dropped_by_d',
            'snoop_dropped', 'snoop_dirty', 'stall_cycles', 'stack_holes', 'served', 'stack_holes_live',
            'd_block_loads', 'i_from_dirty_d', 'wait_cycles',
            # F5 CU Harvard step (readme/f5_cu.md "Harvard"): cycles an I and a D-cache
            # request were both served, cycles both caches wanted main memory, cycles an
            # I / D miss waited for main memory held by the other cache
            'cu_dual', 'cu_both_miss', 'i_mem_wait', 'd_mem_wait',
            # F5 clear_D_Cache (readme/f5_cu.md "clear_D_Cache"): clear_D_Cache commands
            # (new_module's 1edd / 1ede, MCR 02 or 03), those that wrote a dirty line back,
            # set_misc_command, execute_misc_write with an MCR code not modelled (must be 0),
            # of the clears those with MCR 03 (the line at the index, INFERENCE)
            'cu_clear_d', 'cu_clear_d_wb', 'cu_misc_set', 'cu_misc_other', 'cu_clear_idx')
CUCNT = 0x26
# F5 pipeline: PimKl1Pu.bsv's pipeline counts (count(i), NPipeCount), after the CU's
PIPE_NAMES = ('p_cycles', 'p_words', 'p_stall_read', 'p_spare', 'p_reads', 'p_cond_test',
              'p_cond_prev', 'p_runs',
              # F5 pipeline third step (readme/f5_pipeline.md row 21): eop words that took
              # S's offer (the next entry fetched in their own cycle); those that did not:
              # no offer, a read, another next address, a write R / S read, the micro stack
              'p_chain', 'p_chain_nooffer', 'p_chain_read', 'p_chain_npc', 'p_chain_hz', 'p_chain_stk',
              'b_fetch', 'b_setup', 'b_run', 'b_refetch', 'b_refetch_cancel', 'b_cancel',
              # F5 pipeline second step (readme/f5_pipeline.md row 16): R / S redone by the
              # interlock, begun while E ran, dropped, cycles held by rf_lock
              'b_s_redo', 'b_s_ahead', 'b_s_drop', 'b_s_lockwait',
              # third step: an eop word with no offer: R / S holds no bundle (D none ready), is
              # still working, its result is stale, its bundle's cells written, an S stop, the
              # limit / idle cell, R / S holds no bundle but D has one ready
              'b_eop_nos', 'b_eop_working', 'b_eop_hz', 'b_eop_stale', 'b_eop_stop', 'b_eop_other',
              'b_eop_nos_dready')


def cu_add(a, b):
    return {k: a.get(k, 0) + b.get(k, 0) for k in set(a) | set(b)}


def cu_text(c):
    """the counts in one line"""
    def rate(h, m):
        return '%.2f%%' % (100.0 * h / (h + m)) if h + m else '-'
    dr = c.get('d_read_hit', 0), c.get('d_read_miss', 0) + c.get('d_read_stack_part', 0)
    dw = c.get('d_write_hit', 0), c.get('d_write_miss', 0) + c.get('d_write_stack_noload', 0)
    return ('CU: I %d hits / %d misses (%s); D reads %d / %d (%s); D writes %d / %d (%s, %d write_stack'
            ' without a block load); %d store-backs (+%d at flushes); %d I lines dropped by D writes;'
            ' %d by device writes; %d I-refill words stale against a dirty D line; %d busy cycles (%d waited on) of %d'
            ' requests; %d Bluesim cycles; snoop of a dirty'
            ' line %d, lines stored with words never written %d (%d over a cell holding a value)' % (
                c.get('i_hit', 0), c.get('i_miss', 0), rate(c.get('i_hit', 0), c.get('i_miss', 0)),
                dr[0], dr[1], rate(*dr), dw[0], dw[1], rate(*dw), c.get('d_write_stack_noload', 0),
                c.get('store_back', 0), c.get('flush_store_back', 0), c.get('i_dropped_by_d', 0),
                c.get('snoop_dropped', 0), c.get('i_from_dirty_d', 0), c.get('stall_cycles', 0),
                c.get('wait_cycles', 0), c.get('served', 0), c.get('bluesim', 0),
                c.get('snoop_dirty', 0), c.get('stack_holes', 0), c.get('stack_holes_live', 0))
            + '; Harvard: %d cycles served an I and a D request, %d both wanted main memory (D first);'
            ' main-memory waits: I %d cycles, D %d' % (
                c.get('cu_dual', 0), c.get('cu_both_miss', 0), c.get('i_mem_wait', 0), c.get('d_mem_wait', 0))
            + '; misc: %d set_misc_command, %d clears (%d by index, MCR 03; %d wrote a dirty line back),'
            ' %d not modelled' % (
                c.get('cu_misc_set', 0), c.get('cu_clear_d', 0), c.get('cu_clear_idx', 0), c.get('cu_clear_d_wb', 0),
                c.get('cu_misc_other', 0))
            + '; ' + pipe_text(c))

def pipe_text(c):
    """the pipeline's counts in one line (F5 pipeline, ref/pu/readme/f5_pipeline.md):
    E cycles = words + read stalls + queue stalls"""
    cy, w, rd = c.get('p_cycles', 0), c.get('p_words', 0), c.get('p_stall_read', 0)
    return ('pipeline: %d E cycles for %d words (%.3f a word); stalls: %d for a read\'s answer, %d for the'
            ' CU\'s queue; %d reads; %d jumps test COND (%d formed by the word before); %d runs' % (
                cy, w, (float(cy) / w) if w else 0.0, rd, cy - w - rd, c.get('p_reads', 0),
                c.get('p_cond_test', 0), c.get('p_cond_prev', 0), c.get('p_runs', 0))
            + '; boundary: %d cycles at D, %d in R / S, %d from E\'s start to its record; %d fetched again'
            ' (%d after pipeline_cancel); %d flows with pipeline_cancel' % (
                c.get('b_fetch', 0), c.get('b_setup', 0), c.get('b_run', 0), c.get('b_refetch', 0),
                c.get('b_refetch_cancel', 0), c.get('b_cancel', 0))
            + '; R / S while E ran: %d begun, %d redone (interlock), %d dropped; %d cycles held by rf_lock' % (
                c.get('b_s_ahead', 0), c.get('b_s_redo', 0), c.get('b_s_drop', 0), c.get('b_s_lockwait', 0))
            + '; eop words: %d took S\'s offer; not: %d no offer, %d a read, %d another next address,'
            ' %d a write R / S read, %d the micro stack' % (
                c.get('p_chain', 0), c.get('p_chain_nooffer', 0), c.get('p_chain_read', 0),
                c.get('p_chain_npc', 0), c.get('p_chain_hz', 0), c.get('p_chain_stk', 0))
            + ' (no offer: %d R / S empty and D not ready, %d R / S empty and D ready, %d working, %d stale,'
            ' %d cells written, %d a stop, %d limit or idle)' % (
                c.get('b_eop_nos', 0), c.get('b_eop_nos_dready', 0), c.get('b_eop_working', 0),
                c.get('b_eop_hz', 0), c.get('b_eop_stale', 0), c.get('b_eop_stop', 0), c.get('b_eop_other', 0)))


TIMEOUT = [None]        # seconds a machine may live (f5_inject: an injected flow may never end)


class Sim:
    """sim_machine with its pipe; the script words wait in self.q"""

    def __init__(self, tag, trace=None):
        self.dir = os.path.join(WORK, 'run', '%s.%d' % (tag, os.getpid()))
        shutil.rmtree(self.dir, ignore_errors=True)
        self.d = os.path.join(self.dir, 'build', 'pu')
        os.makedirs(self.d)
        for n in ('wcs', 'tgt', 'sdec', 'stags', 'anext'):
            os.symlink(os.path.join(TABLES, n + '.hex'), os.path.join(self.d, n + '.hex'))
        r1, w1 = os.pipe()
        r2, w2 = os.pipe()
        for f in (r1, w2):
            os.set_inheritable(f, True)
        env = dict(os.environ, PU_IO='%d,%d' % (r1, w2))
        self.out = os.path.join(self.dir, 'out')
        with open(self.out, 'w') as f:
            self.proc = subprocess.Popen([os.path.join(OBJ, 'sim_machine')], cwd=self.dir, stdout=f,
                                         stderr=subprocess.STDOUT, env=env, pass_fds=(r1, w2))
        os.close(r1)
        os.close(w2)
        self.w, self.r = os.fdopen(w1, 'wb'), os.fdopen(r2, 'rb')
        self.mem = SimMem(self)
        self.timer = None
        if TIMEOUT[0]:
            self.timer = threading.Timer(TIMEOUT[0], self.proc.kill)
            self.timer.daemon = True
            self.timer.start()

    def send(self, c, d=0):
        self.w.write(struct.pack('<QQ', c, d))

    def recv(self):
        b = self.r.read(16)
        if len(b) != 16:
            self.proc.wait()
            with open(self.out) as f:
                raise Bad('the simulator ended (%s): %s' % (self.proc.returncode, f.read()[-400:]))
        return struct.unpack('<QQ', b)

    def ask(self, c, n=1):
        self.send(c << 32 if c < 1 << 20 else c)
        self.w.flush()
        got = [self.recv() for _ in range(n)]
        if any(t != 0x41 for t, _ in got):
            raise Bad('answer out of step: %r' % got[:2])
        return [v for _, v in got]

    def script(self, words):
        for w in words:
            self.send(0, w)

    def load(self, words, npc, count, nwords, kinds=None):
        """a whole state: the memory from build/pu/mem.bin"""
        self.script([U4.word('RESET'), U4.word('LOADMEM')] + [w for w in words if w >> 56 != 0xff]
                    + [SETPC << 56 | npc, SETCNT << 56 | count, WORDLO << 56 | nwords & U4.M32,
                       WORDHI << 56 | nwords >> 32])
        for i in range(512):
            self.send(6 << 32 | i, (kinds or {}).get(i, 0))

    def go(self, limit, trace=False):
        """run to the limit, the idle goal or a stop -> the event"""
        self.script([GO << 56 | int(trace) << 48 | limit])
        self.w.flush()
        e = {}
        while True:
            t, v = self.recv()
            if t == 0x45:
                break
            e[chr(t)] = v
        return NS(why=EVENTS[v], count=e['N'], words=e['W'], pc=e['P'], upc=e['U'], bits=e['R'] << 64 | e['Q'])

    def state(self):
        self.script([DUMP << 56])
        self.w.flush()
        out = []
        while True:
            t, v = self.recv()
            if t == 0x44:
                return out
            out.append(v)

    def kinds(self):
        return {i: n for i, n in enumerate(self.ask(3, 512)) if n}

    def cu(self):
        """the CU's counts since the memory was loaded (bsv/PimKl1Cu.bsv
        count(i), CU_NAMES) and the Bluesim cycles the machine ran"""
        self.script([CUCNT << 56])
        self.w.flush()
        out = []
        while True:
            t, v = self.recv()
            if t == 0x44:
                return dict(zip(CU_NAMES + PIPE_NAMES, out), bluesim=v)
            out.append(v)

    def close(self):
        if self.timer:
            self.timer.cancel()
        if self.proc.poll() is None:
            try:
                self.script([U4.word('END')])
                self.w.flush()
                self.proc.wait(timeout=20)
            except (OSError, subprocess.TimeoutExpired):
                self.proc.kill()
                self.proc.wait()
        self.r.close()
        with contextlib.suppress(OSError):
            self.w.close()

    def done(self):
        self.close()
        shutil.rmtree(self.dir, ignore_errors=True)


class SimMem:
    """the machine's memory as the dict f4_count's device functions use"""

    def __init__(self, sim):
        self.sim = sim

    def get(self, a, d=None):
        v = unpack(self.sim.ask(1 << 32 | U4.bench_addr(a))[0])
        return d if v is None else v

    def __getitem__(self, a):
        v = self.get(a)
        if v is None:
            raise KeyError(a)
        return v

    def __contains__(self, a):
        return self.get(a) is not None

    def __setitem__(self, a, v):
        self.sim.send(2 << 32 | U4.bench_addr(a), pack(v))


def device(F, sim):
    """f4_count.loop's idle goal with no event pending, on the machine ->
    None (an event is now pending), or why the run stops here"""
    st = keyed(sim.state())
    w1f = unpack(st[U4.OP['W'], 0x1f] & (1 << 48) - 1 & ~(15 << 44) | (st[U4.OP['W'], 0x1f] >> 44 & 15) << 40)
    flags = {n: bool(st[U4.OP['FLAG'], i] & 1) for n, i in U4.FLAG_ID.items() if st[U4.OP['FLAG'], i] >> 44 & 15}
    p = NS(mem=sim.mem, w={0x1f: w1f}, flags=dict(flags))
    m = NS(s=NS(mem=sim.mem, w1f=w1f, flags=dict(flags)))
    want = F.reply_wanted(m)
    if want and want[1] is None:
        F.EVENTS['replied'] = F.EVENTS.get('replied', 0) + 1
        held = F.deliver_reply(p, m)
        if held:
            return held
    elif want:
        return want[1]
    elif not F.fire_alarm(p, m):
        return 'no event pending'
    out = [U4.vword('W', 0x1f, p.w[0x1f])]
    out += [U4.word('FLAG', U4.FLAG_ID[n], 1, val=int(v)) for n, v in p.flags.items() if flags.get(n) != v]
    sim.script(out)
    return None


def stop_text(e):
    if e.why == 'S stage':
        return SS_STOPS.get(e.bits, '?')
    return 'at %04x, stop bits %s' % (e.upc, ' '.join('#%d' % i for i in range(96) if e.bits >> i & 1))


def drive(F, sim, limit, trace=False):
    """go on until the limit or a stop, the devices answered on the way"""
    while True:
        e = sim.go(limit, trace)
        if e.why != 'idle':
            return e
        held = device(F, sim)
        if held:
            e.held = held
            return e


# --- ref/pu's side -----------------------------------------------------------
def at(F, start):
    """ref/pu at instruction start of the boot -> (p, m, out0)"""
    import f4_ckpt as CK
    man = CK.manifest(F.BOOT_ENTRY, F.ckpt_flags(F.BOOT_ENTRY), check=False) if start else None
    frm = max([n for n in man['saved'] if n <= start] or [0]) if man else 0
    if frm:
        ck = CK.load(F.BOOT_ENTRY, frm)
        p, m, out0 = ck['p'], ck['m'], ck['out']
        F.events_restore(ck['events'])
    else:
        with contextlib.redirect_stdout(io.StringIO()):
            p, m = F.start(F.BOOT_ENTRY)
        out0 = None
    p.mem = U4.JDict(p.mem)
    p._ls = U4.Rec(p, '-')
    p._ls.cut = ('-', '-')
    if start > frm:
        out0 = F.loop(p, m, start, idle=F.BOOT_ENTRY, out0=out0, pcs=False)
    return p, m, out0 or dict(matched=0, words=0, kinds={}, stop=None)


def kinds_by_index(p, kinds):
    ent = p.fw.kl1_entries()
    out = {}
    for n, c in kinds.items():
        i = ent[n][0] - 0x200
        out[i] = out.get(i, 0) + c
    return out


def devices(F):
    """what the devices did, as plain values"""
    ev = F.events_state()
    fep = ev.get('fep') or {}
    return dict(replied=ev.get('replied', 0), opened=ev.get('opened', []), wire=ev.get('wire', []),
                alarms=ev.get('alarms', 0), disconnected=ev.get('disconnected', []), log=fep.get('log', []))


def expect(n, path=None):
    """ref/pu's whole state at instruction n (its own process): the memory
    to a file"""
    F = SEG.counted()
    p, m, out = at(F, n)
    if path:
        SEG.write_mem(path, p.mem)
    return dict(n=out['matched'], words=out['words'], kinds=kinds_by_index(p, out['kinds']), npc=m.npc,
                state=state_words(p), dev=devices(F), stop=out.get('stop') and tuple(out['stop'][:3]))


def compare(F, sim, e, x):
    """the machine at event e against ref/pu's state x -> the differences"""
    os.replace(x['mem'], os.path.join(sim.d, 'cmp.bin'))
    bad = []
    if (e.count, e.words, e.pc) != (x['n'], x['words'], x['npc']):
        bad.append('instructions, words, pc: ref %d %d %x, bsv %d %d %x'
                   % (x['n'], x['words'], x['npc'], e.count, e.words, e.pc))
    bad += state_diff(x['state'], sim.state())[:8]
    if sim.kinds() != x['kinds']:
        bad.append('the counts by decode entry')
    n, first = sim.ask(4, 2)
    if n:
        bad.append('%d memory cells, the first %08x' % (n, first))
    dev = devices(F)
    bad += ['devices: %s' % k for k in dev if dev[k] != x['dev'][k]]
    os.remove(os.path.join(sim.d, 'cmp.bin'))
    return bad


# --- the runs ----------------------------------------------------------------
def traced(start, n):
    """n instructions from start on the machine and on ref/pu, every record
    compared -> (words, the first difference or None)"""
    F = SEG.counted()
    p, m, out0 = at(F, start)
    tables(p)
    sim = Sim('trace%d' % start)
    SEG.write_mem(os.path.join(sim.d, 'mem.bin'), p.mem)
    sim.load(state_words(p), m.npc, out0['matched'], out0['words'], kinds_by_index(p, out0['kinds']))
    ev0 = pickle.dumps(F.events_state())
    e = drive(F, sim, start + n, True)
    got_dev = devices(F)
    F.events_restore(pickle.loads(ev0))
    r = SEG.attach(p, 'm%d' % start)
    o = F.loop(p, m, start + n, idle=F.BOOT_ENTRY, out0=out0, pcs=False)
    U4.finish(r)
    st = sim.state()
    e.cu = sim.cu()
    cells = os.path.join(sim.d, 'cmp.bin')
    SEG.write_mem(cells, p.mem)
    nbad, first = sim.ask(4, 2)
    sim.close()
    why, k = None, 0
    with open(sim.out) as f:
        for k, line in enumerate(x for x in f if x[:2] in ('W ', 'X ')):
            want = r.expect[k] if k < len(r.expect) else '(end of ref)'
            if want != line.rstrip('\n'):
                why = 'record %d\n  ref %s\n  bsv %s' % (k + 1, want[:420], line.rstrip('\n')[:420])
                break
        else:
            k = k + 1
            if k != len(r.expect):
                why = 'record %d: ref %s, bsv nothing (%s %s)' % (k + 1, r.expect[k][:200], e.why, stop_text(e))
    if why is None:
        d = state_diff(state_words(p), st)
        if d or nbad or (e.count, e.words, e.pc) != (o['matched'], o['words'], m.npc) or got_dev != devices(F):
            why = 'the end: %s; %d cells (%08x); counts ref %r bsv %r' % (
                d[:6], nbad, first, (o['matched'], o['words'], m.npc), (e.count, e.words, e.pc))
    if why is None:
        shutil.rmtree(sim.dir, ignore_errors=True)
    return k, why, e


PIECE_CU = [{}]         # the last piece's CU counts (its caches start empty)


def piece(job):
    """one stretch between two of ref/pu's checkpoints, on the machine"""
    a, b = job
    t = time.time()
    try:
        F = SEG.counted()
        p, m, out0 = at(F, a)
        sim = Sim('piece%d' % a)
        SEG.write_mem(os.path.join(sim.d, 'mem.bin'), p.mem)
        sim.load(state_words(p), m.npc, out0['matched'], out0['words'], kinds_by_index(p, out0['kinds']))
        t1 = time.time()
        del p, m
        e = drive(F, sim, b)
        dt = time.time() - t1
        dev = F.events_state()
        path = os.path.join(sim.d, 'ref.bin')
        x = expect(b, path)
        x['mem'] = path
        F.events_restore(dev)
        bad = [] if e.why == 'limit' or x['stop'] and e.why == 'idle' else ['stopped at %d: %s, %s' % (
            e.count, e.why, stop_text(e))]
        bad += compare(F, sim, e, x)
        PIECE_CU[0] = sim.cu()
        bad += cu_checks(PIECE_CU[0])
        sim.done()
        return a, e.count, e.words - out0['words'], bad, dt, time.time() - t, e.pc
    except Exception:
        import traceback
        return a, a, 0, [traceback.format_exc()], 0, time.time() - t, 0


def last_stretch():
    """the bounded check's other end: from the last checkpoint to the idle
    stop at Shell>>, when the set is there (f4_count.py --boot makes it)"""
    import f4_ckpt as CK
    F = SEG.counted()
    man = CK.manifest(F.BOOT_ENTRY, F.ckpt_flags(F.BOOT_ENTRY))
    if man is None:
        print('f5 machine: the last stretch NOT RUN: no fresh checkpoint set for this Python'
              ' (f4_count.py --boot)')
        return 0
    a, want = man['saved'][-1], man['summary']
    _a, n, w, why, _dt, _t, pc = piece((a, want['matched'] + 1))
    if n != want['matched']:
        why.append('stopped at %d, the boot\'s idle stop is %d' % (n, want['matched']))
    if why:
        print('FAIL f5 machine from %d (at %d, pc %x):\n  %s' % (a, n, pc, '\n  '.join(why)))
        return 1
    print('f5 machine: PASS: instructions %d to %d, the idle stop at Shell>>: %d microinstructions, then the'
          ' whole state, every cell and the devices equal' % (a, n, w))
    print('f5 machine: from %d, the caches empty at the start: %s' % (a, cu_text(PIECE_CU[0])))
    bad = cu_pinned('last', PIECE_CU[0])
    if bad:
        print('FAIL f5 machine: the CU\'s counts differ from the pin: %s' % '; '.join(bad))
        return 1
    return 0


def saved(F):
    import f4_ckpt as CK
    man = CK.manifest(F.BOOT_ENTRY, F.ckpt_flags(F.BOOT_ENTRY))
    if man is None:
        raise Bad('no fresh checkpoint set: pypy3 ref/pu/f4_count.py --boot')
    return man['saved'], man['summary']


def pieces(jobs, lo, hi):
    F = SEG.counted()
    with contextlib.redirect_stdout(io.StringIO()):
        p, _m = F.start(F.BOOT_ENTRY)
    tables(p)
    at_, summ = saved(F)
    marks = [0] + [n for n in at_ if n] + [summ['matched'] + 1]
    todo = [(a, b) for a, b in zip(marks, marks[1:]) if a >= lo and (hi is None or a < hi)]
    bad = words = ins = 0
    with multiprocessing.get_context('spawn').Pool(jobs, maxtasksperchild=8) as pool:
        for a, n, w, why, dt, whole, pc in pool.imap_unordered(piece, todo, 1):
            bad += bool(why)
            words += w
            ins += n - a
            if why:
                print('FAIL piece %d (stopped or compared at %d, pc %x):\n  %s' % (a, n, pc, '\n  '.join(why)))
            else:
                print('piece %9d: %7d instructions, %8d words equal (%.0f s, %.0f s with ref)' % (a, n - a, w, dt, whole))
            sys.stdout.flush()
    print('f5 pieces: %s: %d stretches, %d instructions, %d words' % ('PASS' if not bad else 'FAIL (%d)' % bad,
                                                                      len(todo), ins, words))
    return bad


def expect_job(job):
    n, path = job
    x = expect(n, path)
    x['mem'] = path
    return x


CU_BASE = [{}]          # a resumed run's counts before its resume (its caches restart empty)


def save_state(F, sim, e):
    os.makedirs(SAVE, exist_ok=True)
    sim.ask(5)
    os.replace(os.path.join(sim.d, 'mem_out.bin'), os.path.join(SAVE, '%d.bin' % e.count))
    tmp = os.path.join(SAVE, 'tmp')
    with open(tmp, 'wb') as f:
        pickle.dump(dict(n=e.count, words=e.words, pc=e.pc, kinds=sim.kinds(), state=sim.state(),
                         events=F.events_state(), cu=cu_add(CU_BASE[0], sim.cu())), f)
    os.replace(tmp, os.path.join(SAVE, '%d.pkl' % e.count))
    for n in sorted(int(x[:-4]) for x in os.listdir(SAVE) if x.endswith('.pkl'))[:-2]:
        for ext in ('.pkl', '.bin'):
            os.remove(os.path.join(SAVE, '%d%s' % (n, ext)))


def counted(check, resume, to):
    """the boot from instruction 0 to the idle stop, in one machine"""
    F = SEG.counted()
    with contextlib.redirect_stdout(io.StringIO()):
        p, m = F.start(F.BOOT_ENTRY)
    tables(p)
    sim = Sim('counted')
    n0 = 0
    if resume:
        have = sorted(int(x[:-4]) for x in os.listdir(SAVE) if x.endswith('.pkl')) if os.path.isdir(SAVE) else []
        if not have:
            raise Bad('nothing saved in %s' % SAVE)
        n0 = have[-1]
        with open(os.path.join(SAVE, '%d.pkl' % n0), 'rb') as f:
            s = pickle.load(f)
        shutil.copy(os.path.join(SAVE, '%d.bin' % n0), os.path.join(sim.d, 'mem.bin'))
        F.events_restore(s['events'])
        sim.load(s['state'], s['pc'], s['n'], s['words'], s['kinds'])
        CU_BASE[0] = s.get('cu', {})
        print('resumed at instruction %d (%d words), saved by this run' % (n0, s['words']))
    else:
        shutil.rmtree(SAVE, ignore_errors=True)
        SEG.write_mem(os.path.join(sim.d, 'mem.bin'), p.mem)
        sim.load(state_words(p), m.npc, 0, 0)
    names = SU.kl1_names(p.fw)
    del p, m
    marks, summ = ([], None)
    if check:
        marks, summ = saved(F)
    marks = [n for n in marks if n > n0 and (to is None or n <= to)]
    marks = sorted(set(marks) | {n for n in range(SAVE_EVERY, 1000000000, SAVE_EVERY)
                                 if n > n0 and (to is None or n < to)} | ({to} if to else set()))
    ckpts = set(saved(F)[0]) if check else set()
    pool = multiprocessing.get_context('spawn').Pool(1, maxtasksperchild=20) if check else None
    files = os.path.join(sim.dir, 'exp')
    os.makedirs(files)

    def ahead(n):
        return pool.apply_async(expect_job, ((n, os.path.join(files, '%d.bin' % n)),))
    due = [n for n in marks if n in ckpts] + ([summ['matched'] + 1] if check and to is None else [])
    waiting = ahead(due[0]) if due else None
    t0, busy, matched = time.time(), 0.0, n0
    w0 = None
    for n in marks:
        t = time.time()
        e = drive(F, sim, n)
        busy += time.time() - t
        w0 = e.words if w0 is None else w0
        if e.why != 'limit':
            break
        if n in ckpts:
            x = waiting.get()
            due.pop(0)
            waiting = ahead(due[0]) if due else None
            bad = compare(F, sim, e, x)
            if bad:
                print('FAIL at instruction %d (equal at %d):\n  %s' % (n, matched, '\n  '.join(bad)))
                pool.terminate()
                return 1
            matched = n
            c = cu_add(CU_BASE[0], sim.cu())
            print('instruction %9d, %10d words: equal (registers, flags, %s; %.0f s run, %.0f s all);'
                  ' I %d/%d D %d/%d %d/%d, %d stall, %d Bluesim' % (
                      n, e.words, 'every cell, the devices', busy, time.time() - t0, c['i_hit'], c['i_miss'],
                      c['d_read_hit'], c['d_read_miss'], c['d_write_hit'], c['d_write_miss'],
                      c['stall_cycles'], c['bluesim']))
            sys.stdout.flush()
        if n % SAVE_EVERY == 0:
            save_state(F, sim, e)
    else:
        if to is None:
            t = time.time()
            e = drive(F, sim, 4000000000)
            busy += time.time() - t
    print('%s at instruction %d, %d words, pc %08x%s' % (
        e.why, e.count, e.words, e.pc, ': ' + getattr(e, 'held', stop_text(e)) if e.why != 'limit' else ''))
    k = sim.kinds()
    print('the whole run%s: %s' % (' (resumed: the caches restarted empty)' if CU_BASE[0] else '',
                                   cu_text(cu_add(CU_BASE[0], sim.cu()))))
    log = devices(F)['log']
    text = ''.join(t for _d, t in log)
    print('%d instruction kinds; %.0f s in the simulator; the console ends %r' % (
        len({names[0x200 + i] for i in k}), busy, text[-60:]))
    bad = 0
    hard = cu_checks(cu_add(CU_BASE[0], sim.cu()))
    if hard:
        print('FAIL the CU: %s' % '; '.join(hard))
        bad = len(hard)
    if check and to is None:
        x = waiting.get()
        why = compare(F, sim, e, x) + hard
        if e.why != 'idle' or not x['stop'] or x['stop'][0] != 'idle' or 'Shell>> ' not in text \
                or (e.count, e.words, len(k)) != (summ['matched'], summ['words'], summ['kinds']):
            why.append('the stop: ref %r %r' % (x['stop'], (summ['matched'], summ['words'], summ['kinds'])))
        bad = len(why)
        print('FAIL at the stop:\n  %s' % '\n  '.join(why) if why else
              'equal to ref/pu at the stop: registers, flags, every cell, the devices')
    if pool:
        pool.terminate()
    print('f5 counted: %s' % ('FAIL' if bad or e.why not in ('idle', 'limit') else
                              'PASS' if check else 'done, not compared (--check)'))
    sim.done()
    return bad or e.why not in ('idle', 'limit')


def main(argv):
    a = argv[1:]

    def opt(name, n=1):
        if name not in a:
            return None
        i = a.index(name)
        v = a[i + 1:i + 1 + n]
        del a[i:i + 1 + n]
        return v
    jobs = int((opt('--jobs') or ['4'])[0])
    to = opt('--to')
    if '--pieces' in a:
        a.remove('--pieces')
        return pieces(jobs, int(a[0]) if a else 0, int(a[1]) if len(a) > 1 else None)
    if '--counted' in a:
        return counted('--check' in a, '--resume' in a, int(to[0]) if to else None)
    tr = opt('--trace', 2)
    start, n = (int(tr[0]), int(tr[1])) if tr else (0, BOUNDED)
    k, why, e = traced(start, n)
    if why:
        print('FAIL f5 machine from %d: %s' % (start, why))
        return 1
    print('f5 machine: PASS: instructions %d to %d on the Bluespec machine (no tape): %d microinstructions'
          ' equal record by record, then the whole state and memory' % (start, e.count, k))
    print('f5 machine: %s' % cu_text(e.cu))
    if cu_checks(e.cu):
        print('FAIL f5 machine from %d: %s' % (start, '; '.join(cu_checks(e.cu))))
        return 1
    if not tr and start == 0 and n == BOUNDED:
        bad = cu_pinned('first', e.cu)
        if bad:
            print('FAIL f5 machine: the CU\'s counts differ from the pin: %s' % '; '.join(bad))
            return 1
    return 0 if tr else last_stretch()


if __name__ == '__main__':
    sys.exit(1 if main(sys.argv) else 0)
