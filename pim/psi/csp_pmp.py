#!/usr/bin/env python3
"""Milestone P5b step 5 (2026-12-02): the held console processor
(pimmcsp.ptf on psi/kl0.py) makes its pseudo PE processes, as its main
program's init/1 @1e1 does, against the interface model psi/csp_machine.py:
`initiate_pseudo_multi_psi/1` -> `pseudo_multi_psi create/8`.

    python3 -I psi/csp_pmp.py            run it, print the outcome and the stop

WHAT RUNS (labels as psi/csp_impl.py: HELD = the held CSP's own code;
OURS = wiring done here)

The machine and the main program are csp_impl's (csp_impl.machine(),
csp_impl.build(), the OURS wiring listed there; build() also writes the
OURS pe_number_table, which the held initiate/4 below replaces).  Added:
  - OURS  the boot process gets its context, as SIMPOS's bootstrap gives
          it: `:create(#boot_process, Boot)` (psi/standin/boot_process.esp,
          the stand-in the B3 route runs), so the class slot
          #process!instance_array exists for the printed create_core/3 and
          the boot process holds context 0; the pseudo PEs' contexts are
          then 1, 2, ..., the PseudoPSI's numbering (csp_machine
          new_context);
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
    slot pe_number, then activate/1 @18e: process get_number/3, and
    set_start_code/2 @2ae-2b6.

THE STOP (OBSERVED 2026-12-02, pinned in psi/test_csp_pmp.py): set_start_code/2
@2af reads physical word 5 (blt 72) of the CSP's own PSI-III, which
neither the CSP nor any held firmware image gives (docs/simpos/
csp_boundary.md §10).  It is reached for PE 0, the only PE PIMM.CONFIG's
map names, after its context (1) and system area (87 pages) are made, and
before pe_number_table gets its entry (blt 28 @2de, after activate/1).
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kl0 as K  # noqa: E402
import csp_impl as I  # noqa: E402

STOP = ('refused machine: blt 72: physical word 5 neither written by the CSP nor read from held firmware '
        '(a question for syspsi/sysinit, csp_boundary.md §7)')


def boot_context(m):
    """OURS wiring (module docstring): the boot process's context."""
    return I.send(m, K.ClassRef('simpos##boot_process'), 'create', [K.Var()])[0]


def run(max_steps=50000000, log=None):
    """-> dict(outcome, psi, m, main, steps)."""
    m, psi = I.machine(max_steps)
    t = time.time()
    out = dict(psi=psi, m=m)
    try:
        main = out['main'] = I.build(m, log)
        boot_context(m)
        if log:
            log('OURS  :create(#boot_process, Boot): the boot process\'s context (0)')
        I.send(m, main, 'initiate_pseudo_multi_psi', [])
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
