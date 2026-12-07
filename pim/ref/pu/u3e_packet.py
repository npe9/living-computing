#!/usr/bin/env python3
"""The firmware's packet-receive routine, fed the held CSP's goal packet
(U3e, F3 family (C), after idle, second step, 2026-12-06; the packet
drained, 2026-12-07; ref/pu/readme/u3e.md "U3e, F3 family (C): the goal
packet into the PE" and "U3e, F3 family (C): the packet drained").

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
Callers (asm/mekbn.flow, static): 21dc (call; proceed's event arm,
21d7-21fb, which tests pstr = W1f bit by bit), 02ee (call), 0356 / 0358
(jumps, after 035c-035d read (10 : a1)), 05c8 (jump), 4726 and 46a6 (call).
GUARD: 21dc is reached when pstr bit 19 is set (21d8 the shift, 21d9's
JMPF c to 21e0 when clear).

THE ROUTINE RUN (2026-12-07, the probes below; HELD words, readings
word-scoped to this file's PACKET_* sets, filled into pu.py's sets only
while a probe runs, as synth_check.py fills its own):
  46eb-46f0  W1d := rpkbl - rpkbb (7fff); R03 := rpkbwp; MDR1 := rpkbrp
  46f1       MDR1 - YR = rpkbrp - rpkbwp, CNDF 1 (PACKET_CND1_WORDS:
             'carry', rp >= wp unsigned, as pu.CND1_WORDS)
  46f2       W1d := 7fff and (rp - wp): the free count of the ring
  46f3-46f9  [a1] + (peno shift_left 2) (46f5, PACKET_SHIFT_WORDS): PE 0's
             network entry 30000004; its write / read pointers (+2, +3)
  46fa       R03 := wp - rp (57, the bytes waiting), CNDF 2 zero; its JMPF
             e tests 46f1's COND (pu.RULES['cjump_time'] 'prev'): rp >=
             wp -> 46fb (one contiguous free run), else 4707 (the free
             run wraps past rpkbl)
  46fb/4707  'return?' on 46fa's zero (no bytes: return); each forms its
             own CNDF 1, free - bytes (PACKET_J1_CNDF_WORDS +
             PACKET_CND1_WORDS), which 46fc / 4708's 'return? bit0' tests
             (no room: return)
  4708-470a  the room to rpkbl against the bytes (4709 CNDF 1), 470a's
             branch 46fd when it fits, else 470b-4710 copy to rpkbl,
             wrap to rpkbb, copy the rest
  46fd-46fe  the copy loop: a network word into [MAR1], ADF 3's pair
             (MDR1, MAR1 := MAR1 + 1: PACKET_ADF3_WORDS, rassy adf/2's
             name, as pu.ADF3_WORDS), lc counts the bytes
  46ff-4703  (10 : 1a) rpkbwp := the new write pointer; the network
             entry's write and read pointers := its start (the area
             emptied)
  4704-4706  pstr := pstr and (0 sub_with_one 80000) (PACKET_SUB1_WORDS,
             a - b - 1 as pu.SUB_WITH_ONE_WORDS) -- bit 19 cleared --
             or 100000 (bit 20 set); return.
Labels: the arithmetic readings are INFERENCE (each the reading pu.py
already uses elsewhere, here word-scoped); the names HELD; the run of the
words OBSERVED.  DISCRIMINATED:
  - 46fb / 4707 forming their own COND: without it 46fc / 4708 test 46fa's
    zero (bytes present: false), 'return? bit0' always returns, and the
    copy loop 46fd is unreachable from 46eb (injection j1_46fb_4707_off:
    returns at 4708, 0 bytes copied);
  - 46f1's carry: by the wrap probe (OURS pointers wp = a000afe0): carry
    copies to rpkbl and wraps to rpkbb (wp := a0003037); 'borrow' takes
    the contiguous arm and writes past rpkbl into srhtb a000b000..
    (injection cnd1_46f1_borrow).  At the held state (empty ring, rp = wp
    - 1) both arms give the same writes: there it is NOT discriminated;
  - 4704's a - b - 1: the mask is ~80000 exactly, so bit 19, which the
    poll set, is cleared (a - b leaves it: event_arm, sub1_4704_plain);
  - 46fe's ADF 3: by the bytes landing at rpkbb.. (adf3_46fe_off).
  NOT discriminated: the shift amounts at 46f5 / 035f (peno is 0); 4709's
  carry against borrow at the held state.

PSTR BIT 19 (item 3 of 6887f074's list; static, pinned as BIT19_WRITERS).
Every word that writes W1f (DSTF 1f, WRBF set): 25 in image 2
(PSTR_WRITERS).  Those whose S2 immediates in the word or the three
before it (rassy's reading) hold 80000 (bit 19): 0366 and 21a1, both 'or'
forms.  The earlier search missed them because asm/mekbn's RTL prints
the raw EM ('#40'), not rassy's rotated immediate.
  - 0366, the network poll 035c-0366: MAR1 := [a1] + (peno shift_left 2)
    (035f, PACKET_SHIFT_WORDS), wp, rp := the entry's +2, +3; 0364 CNDF 2
    zero of wp - rp, 0365 'return?' when no bytes wait, else 0366 pstr |=
    80000.  RUN by the probe 'poll' (W1f := 80000) and 'poll_empty' (wp =
    rp, OURS: returns at 0365, W1f 0).  Its one caller is 0354 (POLL_CALLERS),
    after 0353's call 75b6 (the FEP send path, family D), on the chain
    0350-0358 that the console built-ins, HALT's PMPF arm, 211a
    (increment_resource_by_one's arm) and others call; 0356 / 0358 then
    jump to 46eb.  So the receive follows a send (INFERENCE); no idle loop
    reaching 035c is found.
  - 21a1, proceed's run-out arm 219b-21a1 (213e, 217d call 219b): bit 0 of
    the ECR cell 10 (219e; no held source gives it) decides 21a0's
    'return?', else pstr |= 80000: a poll request when the reductions run
    out (INFERENCE; NOT run).
  - Bit 19 is cleared by the receive routine itself (4704-4705, RUN).
So pstr bit 19 = "the network area has bytes, or a poll is asked"
(INFERENCE, from the two setters and the routine's early return on no
bytes).

THE PROBES (OURS set-up, HELD words run; never matched, never counted in
u3e's pins).  Each copies the firmware's state at u3e's STOP 1157, lays
PE 0's network words as the held CSP leaves them after start(pimos, 200)
and the two send_to_PE/2 (psi/csp_after_start.network_words()) and peno
(10 : 0) = 0 as the held initialize writes it (pe0_param_words(), pinned
by psi/test_csp_after_start.py test_init), and enters with micro calls
(OURS entries):
  - receive: 46eb alone: STOP 46f0, (10 : 1a) rpkbwp never written.
  - receive_after_start_net: START's network set-up 20a9-20c0 first (OURS
    order; START, entry 37b, runs it inside its call to 209f before the
    boot, u3e stops at u3_goals.CRR_ARM_END = 20a9), which writes (10 :
    1a) := [ba] (20ae), (10 : 1b) := [ba] - 1 (20af).  Out of START's
    order 20aa's read takes the MAR of the word before (e0004780), so its
    writes to (10 : 18), (10 : 19), 44, 47, 4c, 67, 68, 6a, 800, 900 are
    not evidence.  Then 46eb runs to its return: the 87 network bytes
    land at rpkbb a0003000..a0003056 in order, rpkbwp := a0003057, the
    entry's pointers := 30001808, pstr := 100000.
  - receive_wrap / receive_ahead: the same with OURS ring pointers after
    START (wp a000afe0, rp a000afdf: the 4707 arm, split copy; wp
    a0003000, rp a0004000: the 46fb arm).
  - poll / poll_empty: 035c alone (above).
  - event_arm: START's set-up, the poll, then proceed's event arm 21d7
    (OURS entry, standing for an instruction end that tests pstr): bit 19
    -> 21dc call 46eb (the drain, bit 19 cleared, bit 20 set), 21df (bit
    17, PACKET_SHIFT_WORDS: the same 'xr shift_left EM1' form as
    pu.PROCEED_EVENT_SHIFT_WORDS), bit 22, bit 23 clear, bit 20 set: 21f4
    call 130b, then 21f7 call 4820: STOP 4828, S1 select 0 with WRBF set
    right after 4827's istr read (SC1F e EM1 22).  Not 3c45's shape (WRBF
    clear on the select-0 word) nor 3e40's (WRBF on the reading word): DR
    vs R00 NOT decided, so not admitted.

START IN ITS OWN ORDER (item 1; not run in u3e): 20a8 YR := b8, 20a9
MAR1 := b8, 20aa reads [b8] = wpkbb (mreg/2 @3e4).  No held source writes
b8: PIMM.PARAM has no wpkbb / wpkbl line, the held initialize writes 89
words and not b8 / b9 (psi/csp_after_start.check_init), `clear` writes
nothing on the pseudo CSP.  Run so (u3_goals.CRR_ARM_END 20c0, scratch),
the boot stops at 20ac (CCF: write of MDR1, read from memory never
written).  START's set-up also writes (10 : 68), the OURS atom supply
(u3e ATOM_SUPPLY), so it cannot simply be added to the boot.

INJECTIONS (--inject NAME), OBSERVED 2026-12-07, 14 of 14 caught, each
fails only the checks named:
  - no_net_words (the network words not laid): net_words, poll, poll_empty,
    receive_after_start_net, receive_wrap, receive_ahead, event_arm
  - entry_46ec (enter at 46ec, one word late): receive,
    receive_after_start_net, receive_wrap, receive_ahead (event_arm enters
    through 21dc's held call, so it does not move)
  - skip_start_net (no 20a9-20c0 before the routine): receive_after_start_net,
    receive_wrap, receive_ahead, event_arm
  - rpkb_swap (PIMM.PARAM's rpkbb / rpkbl swapped in the state): receive,
    receive_after_start_net, receive_wrap, receive_ahead, event_arm
  - guard_bit_18 (the guard read as 31 - EM1 - 1): guard
  - callers_jumps_only (the flow scan keeps jumps only): callers,
    poll_callers
  - routine_imm_em1 (the immediates read as EM1 alone): routine,
    bit19_writers
  - peno_unlaid (peno not laid): poll, poll_empty, receive_after_start_net,
    receive_wrap, receive_ahead, event_arm
  - cnd1_46f1_borrow: receive_after_start_net, receive_wrap, receive_ahead,
    event_arm (the arms swap: 224 / 226 words, the same writes, except
    receive_wrap: 32 bytes to rpkbl, 55 past it into srhtb a000b000..,
    rpkbwp := a000b037)
  - j1_46fb_4707_off: receive_after_start_net, receive_wrap,
    receive_ahead (each returns at 4708 after 42 words, 0 bytes copied),
    event_arm (STOP 21ca, pstr keeps bit 19)
  - adf3_46fe_off: receive_after_start_net, receive_wrap, receive_ahead,
    event_arm
  - sub1_4704_plain (a - b): event_arm
  - shift_035f_off: poll, poll_empty, event_arm
  - event_21df_off: event_arm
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
POLL = 0x035c                 # the network poll, 035c-0366 (a return)
EVENT_ARM = 0x21d7            # proceed's event arm (pstr tested bit by bit)

# word -> (bus, immediate, SD2F): the routine's naming immediates (HELD words)
ROUTINE = {0x46eb: ('S2', 0xbb), 0x46ec: ('S2', 0xba), 0x46ed: ('S2', 0xa0000000),
           0x46f3: ('S2', 0xa1)}
ROUTINE_S1 = {0x46ed: 0x1a}   # 46ed's S1 immediate: (10 : 0) + 1a, rpkbwp
CALLERS = {0x02ee: 'call', 0x0356: 'jump', 0x0358: 'jump', 0x05c8: 'jump', 0x21dc: 'call',
           0x4726: 'call', 0x46a6: 'call'}
POLL_CALLERS = {0x0354: 'call'}
GUARD = (0x21d8, 19)          # the word that tests pstr for 21dc, and the bit
# the state's a1 (pmp_ncab), the goal packet's first and last words once laid
LAID = ('00:30000004', '00:00000100', '00:00000180')
# every W1f writer (DSTF 1f, WRBF set) in image 2, and those with bit 19 in
# an S2 immediate of the word or the three before it (rassy's reading)
PSTR_WRITERS = (0x02d7, 0x030e, 0x034b, 0x0366, 0x0620, 0x20a8, 0x21a1, 0x21e8, 0x21ef, 0x21fe,
                0x2203, 0x227b, 0x227d, 0x2282, 0x228e, 0x2293, 0x2817, 0x42f2, 0x46e6, 0x4706,
                0x4d25, 0x7298, 0x72a7, 0x75be, 0x7c73)
BIT19_WRITERS = (0x0366, 0x21a1)
BIT19 = 1 << 19

# word-scoped readings (module docstring "THE ROUTINE RUN"), put into pu.py's
# sets only while a probe runs (admitted())
PACKET_CND1_WORDS = {0x46f1, 0x46fb, 0x4707, 0x4709}
PACKET_J1_CNDF_WORDS = {0x46fb, 0x4707}
PACKET_SHIFT_WORDS = {0x035f, 0x46f5, 0x21df}
PACKET_ADF3_WORDS = {0x46fe}
PACKET_SUB1_WORDS = {0x4704}
CND1_46F1_MODE = ['carry']
SUB1_PLAIN = [False]

_STATE = {}
NO_NET = [False]              # injections
NO_PENO = [False]
ENTRY_AT = [ENTRY]
SKIP_START_NET = [False]
RPKB_SWAP = [False]
GUARD_ADJ = [0]
CALLER_KINDS = [('call', 'jump')]
IMM_EM1 = [False]


def ws():
    import pu_store
    return pu_store.stores().kl1_wcs


def s2_imm(x):
    from mekbn import field
    return field(x, 'EM1') if IMM_EM1[0] else PU.sc2_imm_rassy(x, field(x, 'SC2F'))


def routine():
    """{word: (bus, immediate)} for ROUTINE's words, as the words give them."""
    w = ws()
    return {a: ('S2', s2_imm(w[a])) for a in ROUTINE}


def routine_s1():
    from mekbn import field
    w = ws()
    return {a: field(w[a], PU.S1_IMM[field(w[a], 'SC1F')]) for a in ROUTINE_S1}


def flow_callers(target):
    """{word: kind} of the KL1 WCS words whose static flow target is TARGET."""
    from mekbn import flow
    out = {}
    for a, x in enumerate(ws()):
        if not x:
            continue
        try:
            k, t, _f = flow(a, x)
        except Exception:
            continue
        if t == target and k in CALLER_KINDS[0]:
            out[a] = k
    return out


def callers():
    return flow_callers(ENTRY)


def guard():
    """(the word, the pstr bit it tests): 31 - EM1 of the shift (pu's
    PROCEED_EVENT_SHIFT_WORDS reading), at the word whose COND 21d9's jump
    and 21da's fall-through to 21dc rest on."""
    from mekbn import field
    a = GUARD[0]
    return a, 31 - field(ws()[a], 'EM1') + GUARD_ADJ[0]


def pstr_writers():
    """(every W1f writer, those with bit 19 in a nearby S2 immediate)."""
    import mekbn
    from mekbn import field
    w = ws()
    wr = tuple(a for a, x in enumerate(w) if x and field(x, 'DSTF') == 0x1f
               and x >> mekbn.WRB_BIT & 1)
    b19 = []
    for a in wr:
        for b in range(a - 3, a + 1):
            v = s2_imm(w[b]) if w[b] else None
            if v is not None and v & 0xffffffff == BIT19:
                b19.append(a)
                break
    return wr, tuple(b19)


@contextlib.contextmanager
def admitted():
    """PACKET_* into pu.py's word sets for one probe, then out again."""
    adds = ((PU.CND1_WORDS, PACKET_CND1_WORDS), (PU.J1_CNDF_WORDS, PACKET_J1_CNDF_WORDS),
            (PU.GSET_SHIFT_WORDS, PACKET_SHIFT_WORDS), (PU.ADF3_WORDS, PACKET_ADF3_WORDS),
            (PU.SUB_WITH_ONE_WORDS, PACKET_SUB1_WORDS))
    new = [(s, set(w) - s) for s, w in adds]
    old_mode = PU.CND1_MODE.get(0x46f1)
    old_commit = PU.PU.commit
    for s, w in new:
        s.update(w)
    if CND1_46F1_MODE[0] != 'carry':
        PU.CND1_MODE[0x46f1] = CND1_46F1_MODE[0]
    if SUB1_PLAIN[0]:
        # injection: 4704 as a - b (its result, MDR2, one more than a - b - 1)
        def commit(self, c):
            if c['micro_pc'] in PACKET_SUB1_WORDS and PU.MDR2 in c['wr']:
                t, v = c['wr'][PU.MDR2]
                c = dict(c, wr=dict(c['wr'], **{}))
                c['wr'][PU.MDR2] = (t, (v + 1) & 0xffffffff)
            return old_commit(self, c)
        PU.PU.commit = commit
    try:
        yield
    finally:
        for s, w in new:
            s.difference_update(w)
        if old_mode is None:
            PU.CND1_MODE.pop(0x46f1, None)
        else:
            PU.CND1_MODE[0x46f1] = old_mode
        PU.PU.commit = old_commit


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


def param_words():
    import csp_after_start as A
    return A.pe0_param_words()


def lay(p):
    if not NO_NET[0]:
        p.mem.update(net_words())
    if not NO_PENO[0]:
        for a, v in param_words().items():
            assert a not in p.mem, 'the u3e state already holds %x' % a
            p.mem[a] = v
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


RPKBWP, RPKBRP = 0xa000001a, 0xa000001b
NET_WP, NET_RP = 0x30000006, 0x30000007     # PE 0's entry [a1] + 2, + 3
PACKET_AT, PACKET_END = 0x30001808, 0x3000185f
# name -> (START's set-up first, OURS (rpkbwp, rpkbrp) after it, the entry
# emptied (wp := rp), the calls in order)
PROBES = {
    'receive': (False, None, False, (ENTRY,)),
    'receive_after_start_net': (True, None, False, (ENTRY,)),
    'receive_wrap': (True, (0xa000afe0, 0xa000afdf), False, (ENTRY,)),
    'receive_ahead': (True, (0xa0003000, 0xa0004000), False, (ENTRY,)),
    'poll': (False, None, False, (POLL,)),
    'poll_empty': (False, None, True, (POLL,)),
    'event_arm': (True, None, False, (POLL, EVENT_ARM)),
}


def probe(name):
    """-> (words, stop, summary, trace).  summary: (reads, writes, buffer,
    pointers, pstr): buffer = (bytes written into rpkbb..rpkbl and past it,
    the first and last address, whether the values are the network words
    from 30001808 in order); pointers = rpkbwp, rpkbrp, the entry's wp, rp
    at the end."""
    start, ptrs, empty, calls = PROBES[name]
    p = state()
    lay(p)
    if empty and NET_WP in p.mem:
        p.mem[NET_WP] = p.mem.get(NET_RP)
    words, stop, n0 = 0, None, len(p.trace)
    with admitted():
        if start and not SKIP_START_NET[0]:
            words, stop, _ = call(p, START_NET)
        if stop is None and ptrs:
            p.mem[RPKBWP], p.mem[RPKBRP] = (0, ptrs[0]), (0, ptrs[1])
        for c in calls:
            if stop is not None:
                break
            w2, stop, _ = call(p, ENTRY_AT[0] if c == ENTRY else c)
            words += w2
    cyc = p.cycles[n0:]
    reads = [(a, d) for c in cyc for a, d in c['mem_reads']]
    writes = [(a, d) for c in cyc for a, d in c['mem_writes']]
    lo, hi = 0xa0003000, 0xa000afff
    buf = [(a, d) for a, d in writes if lo <= a & 0xffffffff and a >> 28 == 0xa
           and a & 0xffffffff not in (RPKBWP, RPKBRP)]
    src = [p.mem.get(a) for a in range(PACKET_AT, PACKET_END)]
    vals = [d for _a, d in buf]
    buffer = (len([a for a, _ in buf if a <= hi]), len([a for a, _ in buf if a > hi]),
              '%x' % buf[0][0] if buf else '-', '%x' % buf[-1][0] if buf else '-',
              vals == src[:len(vals)] if buf else None)
    pointers = tuple(fmt(p.mem.get(a)) for a in (RPKBWP, RPKBRP, NET_WP, NET_RP))
    summary = ('%d reads' % len(reads), '%d writes' % len(writes), buffer, pointers,
               fmt(p.w.get(0x1f)))
    if name == 'receive':
        summary = (tuple('%x=%s' % (a, fmt(d)) for a, d in reads),
                   tuple('%x:=%s' % (a, fmt(d)) for a, d in writes))
    return words, stop, summary, tuple(c['micro_pc'] for c in cyc)


# OBSERVED 2026-12-07: (words, stop, summary)
PINNED = {
    'receive': (5, '46f0: ALU input from a read of memory never written (AS1F 4, AS2F 0)',
                (('bb=00:a000afff', 'ba=00:a0003000', 'a000001a=POISON'), ())),
    'receive_after_start_net': (226, None, (
        '98 reads', '102 writes', (87, 0, 'a0003000', 'a0003056', True),
        ('00:a0003057', '00:a0002fff', '00:30001808', '00:30001808'), '00:00100000')),
    'receive_wrap': (230, None, (
        '99 reads', '102 writes', (87, 0, 'a000afe0', 'a0003036', True),
        ('00:a0003037', '00:a000afdf', '00:30001808', '00:30001808'), '00:00100000')),
    'receive_ahead': (224, None, (
        '98 reads', '102 writes', (87, 0, 'a0003000', 'a0003056', True),
        ('00:a0003057', '00:a0004000', '00:30001808', '00:30001808'), '00:00100000')),
    'poll': (11, None, (
        '4 reads', '0 writes', (0, 0, '-', '-', None),
        ('None', 'None', '00:3000185f', '00:30001808'), '00:00080000')),
    'poll_empty': (10, None, (
        '4 reads', '0 writes', (0, 0, '-', '-', None),
        ('None', 'None', '00:30001808', '00:30001808'), '00:00000000')),
    'event_arm': (264, '4828: read of R00, never set', (
        '103 reads', '104 writes', (87, 0, 'a0003000', 'a0003056', True),
        ('00:a0003057', '00:a0002fff', '00:30001808', '00:30001808'), '00:00100000')),
}


def checks(verbose=False):
    out = []
    got = routine()
    out.append(('routine', got == {a: v for a, v in ROUTINE.items()} and routine_s1() == ROUTINE_S1,
                ' '.join('%04x %s %x' % (a, b, v) for a, (b, v) in sorted(got.items()))
                + '; 46ed S1 %x' % routine_s1()[0x46ed]))
    got = callers()
    out.append(('callers', got == CALLERS, ' '.join('%04x %s' % kv for kv in sorted(got.items()))))
    got = flow_callers(POLL)
    out.append(('poll_callers', got == POLL_CALLERS,
                ' '.join('%04x %s' % kv for kv in sorted(got.items()))))
    got = guard()
    out.append(('guard', got == GUARD, '%04x tests pstr bit %d' % got))
    wr, b19 = pstr_writers()
    out.append(('bit19_writers', wr == PSTR_WRITERS and b19 == BIT19_WRITERS,
                '%d W1f writers; bit 19 in an immediate at %s'
                % (len(wr), ' '.join('%04x' % a for a in b19) or 'none')))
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
        words, stop, summary, trace = probe(nm)
        pin = PINNED.get(nm)
        ok = pin is not None and pin == (words, stop, summary)
        out.append((nm, ok, '%d words, %s; %s' % (
            words, 'stop %s' % stop if stop else 'no stop',
            repr(summary) if nm != 'receive' else '%d reads, %d writes' % tuple(map(len, summary)))
            + ('' if pin else ' (not pinned)')))
        if verbose or not ok:
            out.append(('  ' + nm + ' detail', True, 'words %s' % ' '.join(
                '%04x' % u for u in trace if u not in (0x46fd, 0x46fe, 0x470c, 0x470d))))
            if pin is None or not ok:
                out.append(('  ' + nm + ' got', True, repr((words, stop, summary))))
    return out


INJECT = {
    'no_net_words': lambda: NO_NET.__setitem__(0, True),
    'entry_46ec': lambda: ENTRY_AT.__setitem__(0, 0x46ec),
    'skip_start_net': lambda: SKIP_START_NET.__setitem__(0, True),
    'rpkb_swap': lambda: RPKB_SWAP.__setitem__(0, True),
    'guard_bit_18': lambda: GUARD_ADJ.__setitem__(0, -1),
    'callers_jumps_only': lambda: CALLER_KINDS.__setitem__(0, ('jump',)),
    'routine_imm_em1': lambda: IMM_EM1.__setitem__(0, True),
    'peno_unlaid': lambda: NO_PENO.__setitem__(0, True),
    'cnd1_46f1_borrow': lambda: CND1_46F1_MODE.__setitem__(0, 'borrow'),
    'j1_46fb_4707_off': lambda: PACKET_J1_CNDF_WORDS.clear(),
    'adf3_46fe_off': lambda: PACKET_ADF3_WORDS.clear(),
    'sub1_4704_plain': lambda: SUB1_PLAIN.__setitem__(0, True),
    'shift_035f_off': lambda: PACKET_SHIFT_WORDS.discard(0x035f),
    'event_21df_off': lambda: PACKET_SHIFT_WORDS.discard(0x21df),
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
