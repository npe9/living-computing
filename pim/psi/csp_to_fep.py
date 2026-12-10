#!/usr/bin/env python3
"""The FEP command packets the firmware writes, read back by the held
console processor (F4 ninth milestone, 2026-12-09, owner decision 13
"Held path"; ref/pu/readme/f4.md "ninth milestone").

    python3 -I psi/csp_to_fep.py           print the run
    python3 -I psi/csp_to_fep.py --check   compare with the pins: PASS / FAIL lines

THE PACKETS (OBSERVED on the held KL1 words, ref/pu/f4_count.py: boot0's
instruction 377, scsi_command's TEST UNIT READY to unit 7, the FEP, 576
held words; pimf's scsi.FEP_PACKETS): two packets at PE -1's entry (the
host's: [a1] - 4 = 30000000, the first entry of the held initialize's
network table, csp_after_start.NET_INIT), one byte a word from its write
pointer 30000008, the first | 100, the last | 180, the write pointer then
30000019.  HOST_WORDS below are those words.

THE READ (OBSERVED: held code on psi/kl0.py, run()).  The held boot steps
initialize and ipl and start(pimos, 200), as csp_after_start.run_deliver;
the PE-side words aliased as there (INFERENCE, its SHARED); then the
firmware's words laid and the handler's held send_to_FEP/1 (pimscsi##
pseudo_scsi_handler @9a) sent:
  1. pseudo_memory read_receive_buffer/2 reads [a1], the host entry's
     write and read pointers, the limit, and every one of the 17 words in
     order (READS), then sets the write pointer back to the start
     30000008 (the area emptied: WRITES).  So the CSP finds the
     firmware's words at the entry 46be's reading gives (f4_count), by the
     pointers the firmware moved.  The head / tail marks are NOT read here
     (a tail mark 100 in place of 180 reads the same: injection below);
     find_head_and_tail/5 is past the stops.
  2. send_packet_to_fep/4 -> packet32 create/6 then refuses: the class's
     packet pool is nil (STOP_NO_POOL): packet32's initiate/1 (a class
     method, HELD) is not run by the boot steps csp_impl.build runs.
  3. With packet32 initiate/1 sent first (OURS order; HELD code), the
     handler's take_scsi/4 @28d sends get_at/3 to nil (STOP_NO_SCSI_LIST):
     pseudo_scsi's class slot scsi_list (the pseudo SCSI targets, by unit
     and LUN) is not built.
  4. pseudo_scsi initialize/1 (the class method that builds it, HELD)
     refuses in kl0: class_object of the constant [{message_in,2},
     {message_in,4}] (pimscsi##pseudo_scsi @565, STOP_PS_INIT): a ptf
     constant kl0 reads as a list where the held code expects an object.
     Past it, the target for unit 7 LUN 0 is a pseudo_scsi made by the
     FEP's own process (create/4, new/3: the front end's), not run here.
So the held route PE -> CSP is run to the read; the CSP -> FEP leg stops
at step 4, and no PE-bound reply is made by held code yet (ref/pu/readme/
f4.md "ninth milestone": the options).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

# OBSERVED (ref/pu/f4_count.py, boot0 377; pimf scsi.FEP_PACKETS)
HOST_PACKETS = ((0x00, 0xff, 0x1d, 0x06, 0xc0, 0x00, 0x00),
                (0x00, 0xff, 0x1d, 0x02, 0x00, 0x07, 0x00, 0x00, 0x00, 0x00))
HOST_ENTRY = 0x30000000
HOST_START = 0x30000008


def host_words():
    """{address: word}: the firmware's two packets and the new write pointer"""
    w, at = {}, HOST_START
    for bs in HOST_PACKETS:
        for i, b in enumerate(bs):
            w[at + i] = b | (0x100 if i == 0 else 0) | (0x180 if i == len(bs) - 1 else 0)
        at += len(bs)
    w[HOST_ENTRY + 2] = at
    return w


def run(init32=False, init_ps=False):
    """-> dict(start, steps [(step, outcome, where)], reads, writes)"""
    import kl0 as K
    import csp_impl as I
    import csp_ipl
    import csp_after_start as A
    m, psi = csp_ipl.machine(50000000)
    main = I.build(m)
    I.send(m, main, 'initialize', [])
    csp_ipl.set_boot_slot(m, main, 'ipl_file', csp_ipl.IPL_FILE)
    csp_ipl.set_boot_slot(m, main, 'sym_file', csp_ipl.SYM_FILE)
    I.send(m, main, 'ipl', [])
    log = []
    rp0, wp0 = psi.read_physical, psi.write_physical

    def rp(a):
        if A.shared(a):
            w = psi.pe.read(1, a & 0xffffffff)
            if w is None:
                raise K.Refusal('machine', 'blt 72: shared word %x never written' % (a & 0xffffffff))
            log.append(('r', a & 0xffffffff, w))
            return w
        return rp0(a)

    def wp(a, t, v):
        if A.shared(a):
            log.append(('w', a & 0xffffffff, (t, v & 0xffffffff)))
            psi.pe.write(1, a & 0xffffffff, t, v & 0xffffffff)
            return None
        return wp0(a, t, v)
    psi.read_physical, psi.write_physical = rp, wp
    m.set_slot(main, 'fep', A.wire(m, []))
    A.control_stream(m, main)
    pes = K.deref(m.get_slot(main, 'pes'))
    try:
        I.send(m, pes, 'start_pimos', [0x200])
        start = 'success'
    except I.Stopped as e:
        start = e.outcome
    pmp = K.deref(m.get_slot(I.C('pseudo_multi_psi'), 'self_instance'))
    nh = K.deref(m.get_slot(pmp, 'network_handler'))
    for a, v in host_words().items():
        psi.pe.write(1, a, 0, v)
    steps = []
    sends = []
    if init32:
        sends.append(('packet32 initiate/1', K.ClassRef('pimscsi##packet32'), 'initiate'))
    if init_ps:
        sends.append(('pseudo_scsi initialize/1', K.ClassRef('pimscsi##pseudo_scsi'), 'initialize'))
    sends.append(('send_to_FEP/1', nh, 'send_to_FEP'))
    n0 = len(log)
    for label, recv, sel in sends:
        try:
            I.send(m, recv, sel, [])
            steps.append((label, 'success', None))
        except I.Stopped as e:
            steps.append((label, e.outcome, A.where(m)))
    got = log[n0:]
    return dict(start=start, steps=steps,
                reads=tuple((a, w) for r, a, w in got if r == 'r'),
                writes=tuple((a, w) for r, a, w in got if r == 'w'))


# OBSERVED (run()): the words read in order (address, word), the one write
READS = ((0xa1, 0x30000004), (0x30000002, 0x30000019), (0x30000003, 0x30000008),
         (0xa1, 0x30000004), (0x30000001, 0x30001808), (0x30000002, 0x30000019),
         (0x30000003, 0x30000008)) + tuple(sorted((a, v) for a, v in host_words().items()
                                                 if a >= HOST_START))
WRITES = ((0x30000002, 0x30000008),)
STOP_NO_POOL = ('refused built-in: vector_element on nil', 'pimscsi##packet32 @bc')
STOP_NO_SCSI_LIST = ('refused receiver not an object: send get_at/3 to nil',
                     'pimscsi##pseudo_scsi_handler @2a5')
STOP_PS_INIT = ('refused built-in: class_object of [{message_in,2},{message_in,4}]',
                'pimscsi##pseudo_scsi @565')


def check():
    """-> [(name, ok, detail)]"""
    out = []
    r = run()
    reads = tuple((a, w[1]) for a, w in r['reads'])
    writes = tuple((a, w[1]) for a, w in r['writes'])
    out.append(('read_receive_buffer reads the 17 words', reads == READS,
                '%d reads' % len(reads)))
    out.append(('the write pointer reset to the start', writes == WRITES, repr(writes)))
    out.append(('send_to_FEP stops at packet32 create/6 (no pool)',
                r['steps'][-1][1:] == STOP_NO_POOL, repr(r['steps'][-1])))
    r = run(init32=True)
    out.append(('with packet32 initiate/1: take_scsi get_at/3 to nil',
                r['steps'] == [('packet32 initiate/1', 'success', None),
                               ('send_to_FEP/1',) + STOP_NO_SCSI_LIST], repr(r['steps'])))
    r = run(init32=True, init_ps=True)
    out.append(('pseudo_scsi initialize/1 refuses in kl0',
                r['steps'][1][1:] == STOP_PS_INIT, repr(r['steps'][1])))
    return out


def main(argv):
    if '--check' in argv:
        bad = 0
        for name, ok, detail in check():
            print('%s %s: %s' % ('PASS' if ok else 'FAIL', name, detail))
            bad += not ok
        return 1 if bad else 0
    for kw in ({}, {'init32': True}, {'init32': True, 'init_ps': True}):
        r = run(**kw)
        print('run %r: start %s' % (kw, r['start']))
        for s in r['steps']:
            print('   ', s)
        print('    reads %d, writes %r' % (len(r['reads']), r['writes']))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
