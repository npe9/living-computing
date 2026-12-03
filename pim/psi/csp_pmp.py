#!/usr/bin/env python3
"""Milestone P5b step 5 (2026-12-02): the held console processor
(pimmcsp.ptf on psi/kl0.py) makes its pseudo PE processes, as its main
program's init/1 @1e1 does, against the interface model psi/csp_machine.py:
`initiate_pseudo_multi_psi/1` -> `pseudo_multi_psi create/8`.

    python3 -I psi/csp_pmp.py            run it, print the outcome and the stop
    python3 -I psi/csp_pmp.py --word5    the search of the held firmware for word 5

WHAT RUNS (labels as psi/csp_impl.py: HELD = the held CSP's own code;
OURS = wiring done here)

The machine and the main program are csp_impl's (csp_impl.machine(),
csp_impl.build(), the OURS wiring listed there).  Since 2026-12-03
build() itself ends with what this module first ran alone (and the OURS
pe_number_table is retired):
  - OURS  the boot process gets its context, as SIMPOS's bootstrap gives
          it: `:create(#boot_process, Boot)` (psi/standin/boot_process.esp,
          the stand-in the B3 route runs), so the class slot
          #process!instance_array exists for the printed create_core/3 and
          the boot process holds context 0; the pseudo PEs' contexts are
          then 1, 2, ... (csp_impl.boot_context);
Then `initiate_pseudo_multi_psi/1` runs as held code (pseudo_mpsi_csp_main_
program @140-166): the main program's streams (initiate_streams/1, run in
build()), pes:size_of_area2_5/4, and pseudo_multi_psi create/8 @1c-8d:
  - pseudo_multi_psi new/2 and its class slot self_instance;
  - pseudo_memory get_kl1_network_area_environment/2 @20d-22c: area
    get_common_heap_area/3 (model), memory_manager submit/3
    allocate_kl1_network_area (model), Area!in_use, blt c3 (model);
  - kl1_network_area create/1, stream create/2, stream_set add/2,
    pimscsi##pseudo_scsi_handler create/4, the class slots
    network_handler, to_fep_stream, csp_stream, pmp_stream,
    total_pe_count, stop_pe_count, idle_flag_array, reset_pattern_array;
  - pseudo_pe_process initiate/4 @32-6a: the pool list, the pseudo_pe
    instance, the pe_number_table vector (0x41 elements), then
    generate_pe_processes/4 @2bc-2e2 for each PE: create/3 (process
    self/2, `\\+ is_terminal_process` (model), inhibit_interrupt,
    context create_for_pseudo_pe_process/7 and create_core/4 (stand-ins,
    P5b step 5), allow_interrupt), pseudo_memory set_pe_system_area_top/3
    (memory_manager submit/3 set_pe_system_area_top (model), blt c3), the
    slot pe_number, then activate/1 @18e: process get_number/3,
    set_start_code/2 @2ae-2b6 (physical word 5, OURS base 0x8000:
    csp_machine.CONTEXT_BLOCKS; the start code 0x200 lands at 8170),
    process add_program/2, create_name/1, set_status/2 (stand-ins), its
    own set_pe_status/2, process suspend/2 (printed); then the entry of
    pe_number_table (blt 28 @2de: PE 0 -> context 1);
  - get_pe_process_pool/2, get_contents/2, get_fep_pe_instance/2;
  - yield_trap_handler initiate/2 @17-37: trap_process create/2 (stand-in,
    nature process), yield_trap_handler create/2 (as_trap_program
    stand-in, nature as_program), activate/4 (stand-in).

OUTCOME (OBSERVED 2026-12-03, pinned in psi/test_csp_pmp.py): create/8
SUCCEEDS.  Contexts: 0 the boot process, 1 PE 0's pseudo_pe_process
(suspended for pmp_scheduler), 2 the trap process (ready).  Physical
memory: word 5 = 8000 (OURS), 8170 = {INT, 200} (PE 0's start code).

WORD 5 (owner decision 2026-12-03): the held firmware was searched first;
word5_search() below redoes it (docs/simpos/csp_boundary.md §11).
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kl0 as K  # noqa: E402
import csp_impl as I  # noqa: E402

STOP = 'success'      # since 2026-12-03 (was: blt 72 of physical word 5 @2af)


def word5_search():
    """The search of the held PSI-III firmware for physical word 5 (owner
    decision 2026-12-03).  -> dict:
      reads   syspsi words that load MAR1/MAR2 := 5 (SC1F 5 = the EM1
              immediate on S1, WRBF clear; SD1F 6/7 or the pairs 2/3),
              each with the KL0 decode entries (sysidat) that reach it by
              asm/mekbn.flow, the common trap path 7a96 left out;
      writes  of those, the words whose CCF (rassy's table, ref/pu/pu.py
              CCF_RASSY) is a write and whose MAR is the one loaded with 5
              in that word.  pu.py's CCF rule addresses memory with the
              MAR of the word before (old[MAR]), so such a word does not
              write word 5;
      init_imm  the sysinit initialisation microprogram's (5000-523f,
              7000-705d) memory operations whose MAR was loaded from an
              immediate in the word before: {address: [words]};
      init_ops  all its memory operations."""
    sys.path.insert(0, os.path.join(HERE, '..', 'asm'))
    import pu_store
    from mekbn import field, flow
    S = pu_store.stores()
    mars = {6: 6, 7: 7, 2: 6, 3: 7}
    ccf_mar = {0x08: 6, 0x09: 7, 0x0a: 6, 0x0b: 7, 0x0c: 6, 0x0d: 7, 0x10: 6, 0x11: 7, 0x12: 6, 0x13: 7,
               0x14: 6, 0x15: 7, 0x16: 6, 0x17: 7}
    writes_ccf = range(0x10, 0x18)

    def imm_mar(x):
        if field(x, 'SD1F') in mars and field(x, 'SC1F') == 5 and not (x >> 57) & 1:
            return mars[field(x, 'SD1F')], field(x, 'EM1')
        return None

    hits = [a for a, x in enumerate(S.psi) if x and imm_mar(x) and imm_mar(x)[1] == 5]
    writes = [a for a in hits if field(S.psi[a], 'CCF') in writes_ccf
              and ccf_mar[field(S.psi[a], 'CCF')] == imm_mar(S.psi[a])[0]]
    reach = {a: [] for a in hits}
    for r, name in sorted(S.kl0_roots().items()):
        seen, todo = set(), [r]
        while todo and len(seen) <= 4000:
            a = todo.pop()
            if a in seen or a >= len(S.psi) or not S.psi[a] or a == 0x7a96:
                continue
            seen.add(a)
            k, t, falls = flow(a, S.psi[a])
            if t is not None:
                todo.append(t)
            if falls:
                todo.append(a + 1)
        for a in hits:
            if a in seen:
                reach[a].append(name)
    init_imm, init_ops = {}, 0
    for lo, hi in ((0x5000, 0x5240), (0x7000, 0x705e)):
        for a in range(lo, hi):
            x = S.iw(a)
            c = field(x, 'CCF') if x else None
            if c not in ccf_mar:
                continue
            init_ops += 1
            y = S.iw(a - 1)
            im = imm_mar(y) if y else None
            if im and im[0] == ccf_mar[c] and not field(y, 'ADF'):
                init_imm.setdefault(im[1], []).append(a)
    return dict(reads=reach, writes=writes, init_imm=init_imm, init_ops=init_ops)


def boot_context(m):
    """OURS wiring (module docstring), csp_impl.boot_context."""
    return I.boot_context(m)


def run(max_steps=50000000, log=None):
    """-> dict(outcome, psi, m, main, steps).  Since 2026-12-03
    csp_impl.build() runs initiate_pseudo_multi_psi/1 itself (after the
    boot context); this runs build() and reports."""
    m, psi = I.machine(max_steps)
    t = time.time()
    out = dict(psi=psi, m=m)
    try:
        out['main'] = I.build(m, log)
        out['outcome'] = 'success'
    except I.Stopped as e:
        out['outcome'] = e.outcome
    out['steps'] = m.steps
    out['seconds'] = time.time() - t
    return out


def class_slot(m, cls, name):
    return K.resolve(m.get_slot(I.C(cls), name))


def main(argv):
    log = print if '--steps' in argv else None
    if '--word5' in argv:
        w = word5_search()
        print('syspsi words loading MAR := 5: %d; writes to the MAR loaded: %s' % (
            len(w['reads']), ['%04x' % a for a in w['writes']]))
        for a, names in sorted(w['reads'].items()):
            print('  %04x  %s' % (a, ' '.join(names) or '-'))
        print('sysinit memory operations %d; immediate addresses written or read: %s' % (
            w['init_ops'], {'%x' % k: ['%04x' % a for a in v] for k, v in sorted(w['init_imm'].items())}))
        return 0
    r = run(log=log)
    m, psi = r['m'], r['psi']
    print('initiate_pseudo_multi_psi: %s (%d steps, %.0f s)' % (r['outcome'], r['steps'], r['seconds']))
    print('memory_manager requests: %s' % (psi.requests,))
    pmp = K.deref(m.get_slot(I.C('pseudo_multi_psi'), 'self_instance'))
    table = K.deref(m.get_slot(I.C('pseudo_pe_process'), 'pe_number_table'))
    print('pseudo_multi_psi total_pe_count %s; pseudo_pe_process total_pe_count %s; pe_number_table %d '
          'elements, nonzero %s' % (K.resolve(m.get_slot(pmp, 'total_pe_count')),
                                    class_slot(m, 'pseudo_pe_process', 'total_pe_count'), len(table.args),
                                    [(i, K.resolve(a)) for i, a in enumerate(table.args) if K.resolve(a) != 0]))
    return 0 if r['outcome'] == STOP else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
