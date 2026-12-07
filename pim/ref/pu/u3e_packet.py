#!/usr/bin/env python3
"""The firmware's packet-receive routine, fed the held CSP's goal packet
(U3e, F3 family (C), after idle, second step, 2026-12-06;
ref/pu/readme/u3e.md "U3e, F3 family (C): the goal packet into the PE").

    python3 ref/pu/u3e_packet.py [-v]          the static readings and the probes, pinned
    python3 ref/pu/u3e_packet.py --inject NAME

THE ROUTINE (static, pinned as ROUTINE / CALLERS / GUARD).  Entry 46eb of
the KL1 WCS (pimm.MEkbn image 2).  Identified by the cells it names, each
a held immediate (rassy's SC2F 8-c reading, pu.sc2_imm_rassy) whose name
is the CSP's (csp_system_address_table, HELD-SOURCE):
  - 46eb [bb] rpkbl, 46ec [ba] rpkbb (the receive packet buffer's limit and
    base, PIMM.PARAM a000afff / a0003000; mreg/2 @3f1, @3ed);
  - 46ed (10 : 1a) rpkbwp (the CSP's (10 : N) list: rpkbwp, rpkbrp at 1a,
    1b; wpkbwp, wpkbrp at 18, 19), read at 46ef;
  - 46f3 [a1] pmp_ncab (mreg/2 @389), the word the CSP's
    pseudo_memory write_packet/3 @87 reads (blt 72) to find PE p's network
    entry at [a1] + 4p (psi/csp_after_start.py, the delivery).
INFERENCE (a static reading; the probes stop before 46f3 and the loop
46fd-470f run): the routine takes packets out of the network area the CSP
writes (through [a1]) into the PE's own receive packet buffer (rpkbb ..
rpkbl, pointers rpkbwp / rpkbrp), the receive side of the Pseudo PIM/m's
network; the direction and the copy are not run.  The expansions of the
names (receive packet buffer base / limit / write pointer / read pointer)
are INFERENCE too; the names and cells are HELD.
Callers (asm/mekbn.flow, static): 21dc (call; proceed's event arm,
21d7-21fb, which tests pstr = W1f bit by bit), 02ee (call), 0356 / 0358
(jumps, after 035c-035d read (10 : a1)), 05c8 (jump), 4726 and 46a6 (call).
GUARD: 21dc is reached when pstr bit 19 is set.  21d8 tests bit 19 (XR
shift_left by EM1 c, the sign: the reading of pu.PROCEED_EVENT_SHIFT_WORDS,
INFERENCE), and 21d9's JMPF c goes to 21e0 when it is clear (the pinned u3e
run, bit 16 only, takes 21e0).  So pstr bit 19 = "a packet arrived"
(INFERENCE; VPIM's packet arrival is SCR flag 0, bsc_slit_check.psl.c, a
PIM/s numbering: lineage only).  What sets bit 19 is NOT found.

THE PROBES (OURS set-up, HELD words run; never matched, never counted in
u3e's pins).  Each copies the firmware's state at u3e's STOP 1157 (idle
reached: the boot goal dispatched at the empty queue, R04 = {COD, 202}),
lays PE 0's network words as the held CSP leaves them after start(pimos,
200) and the two send_to_PE/2 (psi/csp_after_start.network_words(): init's
a1, a2 and the network table, then the goal packet (72 words) and the read
packet (15 words) in PE 0's buffer 30001808.., write pointer 3000185f;
pinned against the held run by psi/test_csp_after_start.py test_deliver),
and enters the routine with a micro call (pu.call: OURS entry, standing in
for 21dc's call under pstr bit 19):
  - receive: STOP 46f0, ALU input from a read of memory never written:
    (10 : 1a) rpkbwp, read at 46ef.  No held source u3e runs writes it.
  - receive_after_start_net: first START's 20a9-20c0 (OURS order: START,
    entry 37b, runs them inside its call to 209f before the boot; u3e runs
    209f-20a8 and stops at u3_goals.CRR_ARM_END = 20a9), which writes
    (10 : 1a) := [ba] (20ae) and (10 : 1b) := [ba] - 1 (20af), with
    (10 : 18), (10 : 19) and the cells 44, 47, 4c, 67, 68, 6a, 800, 900
    (20aa's read takes the MAR of the word before, an address NOT
    decided: those values are not evidence).  Then 46eb: STOP 46f1, CNDF
    1 (rassy 'cond carry'; adopted only at pu.CND1_WORDS) on rpkbwp vs
    rpkbrp, before 46f3 reads [a1].
Neither probe reaches the delivered packet words: the firmware stops in
its own buffer's bookkeeping, first on START's network set-up (not run in
u3e), then on one undecided condition word.

INJECTIONS (--inject NAME), OBSERVED 2026-12-06, each fails only the
checks named:
  - no_net_words (the network words not laid; net_words reads the state
    after lay(): 0 of 97 words there): net_words only; neither
    probe moves, which is the OBSERVED form of "the probes stop before the
    packet words"
  - entry_46ec (enter at 46ec, one word late): receive, receive_after_start_net
  - skip_start_net (receive_after_start_net without 20a9-20c0): receive_after_start_net
  - rpkb_swap (PIMM.PARAM's rpkbb / rpkbl swapped in the state): receive,
    receive_after_start_net
  - guard_bit_18 (the guard read as 31 - EM1 - 1): guard
  - callers_jumps_only (the flow scan keeps jumps only): callers
  - routine_imm_em1 (the immediates read as EM1 alone): routine
"""
import contextlib
import copy
import io
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'psi'))
sys.path.insert(0, os.path.join(HERE, '..', '..', 'asm'))
import u3e_ipl as E  # noqa: E402

U3, PU = E.U3, E.PU
ENTRY = 0x46eb
START_NET = 0x20a9            # START's network set-up, 20a9-20c0 (a return)

# word -> (bus, immediate, SD2F): the routine's naming immediates (HELD words)
ROUTINE = {0x46eb: ('S2', 0xbb), 0x46ec: ('S2', 0xba), 0x46ed: ('S2', 0xa0000000),
           0x46f3: ('S2', 0xa1)}
ROUTINE_S1 = {0x46ed: 0x1a}   # 46ed's S1 immediate: (10 : 0) + 1a, rpkbwp
CALLERS = {0x02ee: 'call', 0x0356: 'jump', 0x0358: 'jump', 0x05c8: 'jump', 0x21dc: 'call',
           0x4726: 'call', 0x46a6: 'call'}
GUARD = (0x21d8, 19)          # the word that tests pstr for 21dc, and the bit
# the state's a1 (pmp_ncab), the goal packet's first and last words once laid
LAID = ('00:30000004', '00:00000100', '00:00000180')

_STATE = {}
NO_NET = [False]              # injections
ENTRY_AT = [ENTRY]
SKIP_START_NET = [False]
RPKB_SWAP = [False]
GUARD_ADJ = [0]
CALLER_KINDS = [('call', 'jump')]
IMM_EM1 = [False]


def ws():
    import pu_store
    return pu_store.stores().kl1_wcs


def routine():
    """{word: (bus, immediate)} for ROUTINE's words, as the words give them."""
    from mekbn import field
    w = ws()
    out = {}
    for a in ROUTINE:
        x = w[a]
        v = field(x, 'EM1') if IMM_EM1[0] else PU.sc2_imm_rassy(x, field(x, 'SC2F'))
        out[a] = ('S2', v)
    return out


def routine_s1():
    from mekbn import field
    w = ws()
    return {a: field(w[a], PU.S1_IMM[field(w[a], 'SC1F')]) for a in ROUTINE_S1}


def callers():
    """{word: kind} of the KL1 WCS words whose static flow target is ENTRY."""
    from mekbn import flow
    w = ws()
    out = {}
    for a, x in enumerate(w):
        if not x:
            continue
        try:
            k, t, _f = flow(a, x)
        except Exception:
            continue
        if t == ENTRY and k in CALLER_KINDS[0]:
            out[a] = k
    return out


def guard():
    """(the word, the pstr bit it tests): 31 - EM1 of the shift (pu's
    PROCEED_EVENT_SHIFT_WORDS reading), at the word whose COND 21d9's jump
    and 21da's fall-through to 21dc rest on."""
    from mekbn import field
    a = GUARD[0]
    return a, 31 - field(ws()[a], 'EM1') + GUARD_ADJ[0]


def state():
    """The firmware's state at u3e's STOP 1157 (a deep copy, taken when
    the probe 202 begins: u3_goals.PROBE_PRE)."""
    if 'p' not in _STATE:
        old = U3.PROBE_PRE

        def pre(p):
            _STATE['p'] = copy.deepcopy(p)
            if old is not None:
                old(p)
        U3.PROBE_PRE = pre
        try:
            with contextlib.redirect_stdout(io.StringIO()):
                E.main([])
        finally:
            U3.PROBE_PRE = old
    p = copy.deepcopy(_STATE['p'])
    del p.mem[0x202]              # the probe 202's HALT (u3_goals.PROBE_CELL_202): not this probe's
    return p


def net_words():
    import csp_after_start as A
    return A.network_words()


def lay(p):
    if not NO_NET[0]:
        p.mem.update(net_words())
    if RPKB_SWAP[0]:
        p.mem[0xba], p.mem[0xbb] = p.mem[0xbb], p.mem[0xba]


def call(p, upc):
    n0 = len(p.trace)
    try:
        n = p.call(upc, limit=4000)
        return n, None, n0
    except PU.Unmodelled as e:
        return getattr(e, 'words', len(p.trace) - n0), str(e), n0


def fmt(w):
    return '%02x:%08x' % (w[0], w[1] & 0xffffffff) if isinstance(w, tuple) and len(w) == 2 \
        and isinstance(w[1], int) else repr(w)


def probe(name):
    """-> (words, stop, reads, writes, trace)."""
    p = state()
    lay(p)
    words, stop, n0 = 0, None, len(p.trace)
    if name == 'receive_after_start_net' and not SKIP_START_NET[0]:
        words, stop, _ = call(p, START_NET)
    if stop is None:
        w2, stop, _ = call(p, ENTRY_AT[0])
        words += w2
    reads = tuple('%x=%s' % (a, fmt(d)) for c in p.cycles[n0:] for a, d in c['mem_reads'])
    writes = tuple('%x:=%s' % (a, fmt(d)) for c in p.cycles[n0:] for a, d in c['mem_writes'])
    trace = tuple(c['micro_pc'] for c in p.cycles[n0:])
    return words, stop, reads, writes, trace


PROBES = ('receive', 'receive_after_start_net')
# OBSERVED 2026-12-06: (words, stop, reads, writes)
PINNED = {
    'receive': (5, '46f0: ALU input from a read of memory never written (AS1F 4, AS2F 0)',
                ('bb=00:a000afff', 'ba=00:a0003000', 'a000001a=POISON'), ()),
    'receive_after_start_net': (
        30, '46f1: CNDF 1 (condition not known)',
        ('e0004780=02:00000000', 'ba=00:a0003000', 'bb=00:a000afff', 'ba=00:a0003000',
         'a000001a=00:a0003000', 'a000001b=00:a0002fff'),
        ('a0000018:=02:00000000', 'a0000019:=02:00000000', 'a000001a:=00:a0003000',
         'a000001b:=00:a0002fff', 'a0000044:=00:00000000', 'a0000047:=02:00000000',
         'a000004c:=02:00000000', 'a0000067:=02:00000000', 'a0000068:=00:00000000',
         'a000006a:=00:00000000', 'a0000900:=00:00000007', 'a0000800:=00:00000000')),
}


def checks(verbose=False):
    out = []
    got = routine()
    out.append(('routine', got == {a: v for a, v in ROUTINE.items()} and routine_s1() == ROUTINE_S1,
                ' '.join('%04x %s %x' % (a, b, v) for a, (b, v) in sorted(got.items()))
                + '; 46ed S1 %x' % routine_s1()[0x46ed]))
    got = callers()
    out.append(('callers', got == CALLERS, ' '.join('%04x %s' % kv for kv in sorted(got.items()))))
    got = guard()
    out.append(('guard', got == GUARD, '%04x tests pstr bit %d' % got))
    nw = net_words()
    p = state()
    lay(p)
    laid = sum(1 for a, v in nw.items() if p.mem.get(a) == v)
    out.append(('net_words', len(nw) == 97 and laid == len(nw)
                and tuple(fmt(p.mem.get(a)) for a in (0xa1, 0x30001808, 0x3000184f)) == LAID,
                '%d of %d words in the state as laid; a1 = %s, 30001808 = %s, 3000184f = %s'
                % (laid, len(nw), fmt(p.mem.get(0xa1)), fmt(p.mem.get(0x30001808)),
                   fmt(p.mem.get(0x3000184f)))))
    for nm in PROBES:
        words, stop, reads, writes, trace = probe(nm)
        pin = PINNED.get(nm)
        ok = pin is not None and pin == (words, stop, reads, writes)
        out.append((nm, ok, '%d words, %s, %d reads, %d writes%s' % (
            words, 'stop %s' % stop if stop else 'no stop', len(reads), len(writes),
            '' if pin else ' (not pinned)')))
        if verbose or not ok:
            out.append(('  ' + nm + ' detail', True, 'words %s' % ' '.join('%04x' % u for u in trace)))
            out.append(('  ' + nm + ' reads', True, ' '.join(reads)))
            out.append(('  ' + nm + ' writes', True, ' '.join(writes)))
            if pin is None or not ok:
                out.append(('  ' + nm + ' got', True, repr((words, stop, reads, writes))))
    return out


INJECT = {
    'no_net_words': lambda: NO_NET.__setitem__(0, True),
    'entry_46ec': lambda: ENTRY_AT.__setitem__(0, 0x46ec),
    'skip_start_net': lambda: SKIP_START_NET.__setitem__(0, True),
    'rpkb_swap': lambda: RPKB_SWAP.__setitem__(0, True),
    'guard_bit_18': lambda: GUARD_ADJ.__setitem__(0, -1),
    'callers_jumps_only': lambda: CALLER_KINDS.__setitem__(0, ('jump',)),
    'routine_imm_em1': lambda: IMM_EM1.__setitem__(0, True),
}


def main(argv):
    if '--inject' in argv:
        name = argv[argv.index('--inject') + 1]
        INJECT[name]()
        print('injected: %s' % name)
    res = checks('-v' in argv)
    bad = 0
    for name, ok, detail in res:
        bad += not ok
        print('%s %s: %s' % ('ok  ' if ok else 'FAIL', name, detail))
    print('u3e packet: %d checks, %s' % (len([r for r in res if not r[0].startswith('  ')]),
                                         'PASS' if not bad else 'FAIL %d' % bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
