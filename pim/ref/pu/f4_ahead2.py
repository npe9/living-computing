#!/usr/bin/env python3
"""F4 second scout (ref/pu/readme/f4_ahead2.md): the held words from the
dispatch of the boot goal record's code {COD, 202} onward, toward PIMOS's
"Shell>>".  Opt-in, NOT in the suite, no pin: it changes nothing in pu.py,
setup.py, ref/pimf, f4_count or the Bluespec, and switches proposals on only
for its own process (as ref/pu/f4_ahead.py, whose machinery it reuses).

    python3 ref/pu/f4_ahead2.py idle [--boot0]      the state at 202: who waits, on what
    python3 ref/pu/f4_ahead2.py loop [--boot0] [--cell proceed|halt|execute] [-n N] [--trace]
                                    202 laid as a candidate idle form, N instructions
    python3 ref/pu/f4_ahead2.py reply [--boot0] [--bytes A,B,..[;A,B,..]] [--cell C] [-n N]
                [-q] [--census] [--show-stop] [--trace | --trace-at I,J]
                                    202 := execute-self, the TEST UNIT READY reply
                                    (TUR_REPLY, or --bytes) in PE 0's network entry, pstr
                                    bit 19 + slit_check set: the held words on it
    python3 ref/pu/f4_ahead2.py subtypes [--boot0]  each SCSI phase 0-7 in a one-packet reply
    python3 ref/pu/f4_ahead2.py unify [--boot0]     get_value on two lists / two atoms held directly
    python3 ref/pu/f4_ahead2.py oracle [-n N]       pimm.py's order on boot0 past the TUR answer
    python3 ref/pu/f4_ahead2.py dsites              S2 immediates 20d-2bf (the firmware's own D-code cells)
    python3 ref/pu/f4_ahead2.py em1 [hex,..]        fields of the words relied on

Proposals, switched on only on the command line:
    --preset reply          the twins in PRESETS2 (word-scoped, INFERENCE)
    --preset odpf4_other    S_OTHER_ROW's rule at ODPF 4 (_install_setup)
    --preset odsf2_direct   MAR1 := a directly held operand at ODPF 6 ODSF 2
    --lay 21d               the OURS vector-unifier body at 21d (unify_vector_words)
    --words=SET:hex,..      words added to pu.SET;  --drop=SET:hex,..  words taken out (a rival)
    --preset beyond is always applied (f4_ahead.md's 3364 / 2225 / 1c22 / 1c24).

The route up to 202 is f4_ahead.py's `beyond --lay-2d2 --preset beyond`
(2d2 an OURS new_atom, continuation an OURS proceed at 213: scout 1's form).
Everything past the counted stop is HELD-ONLY, NOT COMPARED with pimf.  No
microword is printed in hex (the repository is public).
"""
import copy
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import f4_ahead as FA  # noqa: E402

F, ST, SU, PU, U3 = FA.F, FA.ST, FA.SU, FA.PU, FA.U3
INT, ATOM, HOOK = ST.INT, ST.ATOM, ST.HOOK
M32 = 0xffffffff

PSTR_NET, PSTR_PACKET = 1 << 19, 1 << 20
NET_ENTRY = 0x30000004            # PE 0's network entry [a1] + 4 (u3e_packet)
NET_WP, NET_RP = NET_ENTRY + 2, NET_ENTRY + 3
NET_AT = 0x30001808               # where the held CSP's write_packet/3 put the goal packet (u3e_packet)
TYPE_SCSI = 0x1d                  # 481d -> 6400 (the type table 4800-481f); the FEP command's type byte
PROCEED = (0x23, 0x60000000)      # u3_goals.CELL_201: the proceed word (pimm_stubs' encoding)
HALT = (0x23, 0x71000000)         # u3_goals.PROBE_CELL_202 (decode 371)
EXEC_SELF = (0x23, 0x6100fffe)    # execute 0 to itself (label = here + 2 + offset, asm/kbndis): VPIM's
                                  # 'dcode_idle_goal :- true | dcode_idle_goal' (TM-1044 s5), OURS form
CANDS = {'proceed': PROCEED, 'halt': HALT, 'execute': EXEC_SELF}

# The proposals of f4_ahead2.md, by name (--preset NAME): (pu set, words).
# Each word is a twin of a reading pu.py or u3e_packet already uses (named
# in the table of f4_ahead2.md), word-scoped, INFERENCE.
PRESETS2 = {
    # the SCSI reply's arm 6400.. (type 1d): the byte reader's '++ sr' (as
    # 420c / 41fd-4200), the sub-type dispatch 6402-6404 and the
    # field dispatch 6427-6429 (as 4847 / 4848)
    'reply': [('MCF_30_SR_WORDS', {0x4210}),
              ('CND1_WORDS', {0x65a6, 0x65a7}),
              ('LONG_EM1_FREE_W_WORDS', {0x0e0d}),
              ('SPECIAL_DST_WORDS', {0x6403, 0x6428, 0x6445, 0x6524, 0x65a9}),
              ('MULTIWAY_JR_WORDS', {0x6404, 0x6429, 0x6446, 0x6526, 0x65aa})],
}

DROPS = []        # --drop=SET:hex,..: words taken OUT of a pu set after F4's readings (a rival)
SETUP_PROPOSALS = set()       # --preset odpf4_other: see _install_setup()


def _install_setup():
    """probe-only S-stage proposals (f4_ahead2.md), wrapped round setup.setup:
      odpf4_other  an s_tag operand of ANOTHER tag held directly with MRB
                   off at ODPF 4 takes row 4 (S_OTHER_ROW's rule, today
                   ODPF 6 only), COND := the tag test, MRP / COL unset as
                   S_OTHER_ROW leaves them.  INFERENCE.
      odsf2_direct an s_tag operand held directly (not a REF) at ODPF 6 ODSF 2:
                   MAR1 := its value (S_MAR1_ODSF1's rule, today ODSF 1 only),
                   where setup leaves MAR1 STALE.  INFERENCE."""
    orig = SU.setup

    def setup(pu, name):
        try:
            st = orig(pu, name)
            if 'odsf2_direct' in SETUP_PROPOSALS and SU.FORMS.get(SU.base(name), (None,))[0] == 's_tag':
                idx, _s, _i = SU.kl1_entries(pu.fw)[name]
                nc = SU.nano(pu.fw, idx)
                own = pu.an.get(pu.ir_field('x'))
                if nc['ODPF'] == 6 and nc['ODSF'] == 2 and own is not None and not PU.is_stale(own) \
                        and own[0] & ~1 != ST.REF and PU.is_stale(pu.wr.get(PU.mekbn.MAR1, PU.STALE)):
                    pu.wr[PU.mekbn.MAR1] = (0, own[1])
            return st
        except SU.SStageUnknown as e:
            if 'odpf4_other' not in SETUP_PROPOSALS or 'row entry UNKNOWN' not in str(e):
                raise
            idx, start, imm = SU.kl1_entries(pu.fw)[name]
            nc = SU.nano(pu.fw, idx)
            own = pu.an.get(pu.ir_field('x'))
            if nc['ODPF'] != 4 or own is None or PU.is_stale(own) or own[0] & 1 \
                    or own[0] & ~1 in (ST.REF, imm & ~1):
                raise
            pu.cond, pu.cond_cycle = own[0] == imm, 'S'
            return start | SU.S_OTHER_ROW << 2
    SU.setup = setup


_IM = [None]


def image():
    if _IM[0] is None:
        sys.path.insert(0, os.path.join(HERE, '..', '..', 'asm'))
        import kbndis
        _IM[0] = kbndis.Image()
    return _IM[0]


def pname(a):
    """a heap code address -> 'module:pred/n' (pimm_ipl.kbn, asm/kbndis)"""
    if not isinstance(a, int):
        return str(a)
    if a >> 28 != 0xe:
        return 'cell %x' % a
    m, p = image().where(a & 0xffffff)
    return '%s:%s' % (m['name'], p[0]) if m and p else '%08x' % a


def fx(v):
    return FA.fx(v)


def _lab(here, target):
    return (target - (here + 2)) & 0xffff


def unify_vector_words(base=0x21d):
    """an OURS KL1-B body for the vector unifier the held 0810-081e enqueues
    ({GOAL, 3} (N, V1, V2), code {COD, 21d}: 081d's immediate), in the
    compiler's shape (jis_to_ascii:convert_loop/4's), of VPIM's D-code
    (klb_unify_main.psl.c _Dcode_vect_unifier, HELD-SOURCE for the clause):
        uni_v(0, V1, V2) :- true | true.
        uni_v(N, V1, V2) :- 0 < N, N1 := N - 1, vector_element(V1, N1, E1),
                            vector_element(V2, N1, E2) | E1 = E2, uni_v(N1, V1, V2).
    OURS encoding; mark_element after each vector_element, as pimm.py's
    comment says the compiler emits when the vector is used again."""
    n = 17
    c = [None] * n
    b, susp = base, base + n - 1
    c[0] = (0x23, 0x68000000 | _lab(b + 0, susp))           # try_me_else 0, susp
    c[1] = (0x23, 0x28000000 | _lab(b + 1, susp))           # switch_on_non_integer 0, susp
    c[2] = (0x23, 0x68000000 | _lab(b + 2, b + 5))          # try_me_else 0, clause 2
    c[3] = (0x23, 0xa1000000)                               # wait_integer 0, 0
    c[4] = (0x23, 0x60000000)                               # proceed
    c[5] = (0x23, 0x68000000 | _lab(b + 5, susp))           # try_me_else 0, susp
    c[6] = (0x23, 0x31030000)                               # put_integer 3, 0
    c[7] = (0x23, 0xf0030000)                               # less_than 3, 0
    c[8] = (0x23, 0x31030001)                               # put_integer 3, 1
    c[9] = (0x23, 0xf5000300)                               # subtract 0, 3, 0
    c[10] = (0x23, 0xee010003)                              # vector_element 1, 0, 3
    c[11] = (0x23, 0x1c010000)                              # mark_element 1, 0
    c[12] = (0x23, 0xee020004)                              # vector_element 2, 0, 4
    c[13] = (0x23, 0x1c020000)                              # mark_element 2, 0
    c[14] = (0x23, 0xbc030400)                              # get_value 3, 4
    c[15] = (0x23, 0x61030000 | _lab(b + 15, b))            # execute 3, uni_v
    c[16] = (0x23, 0x69030000 | _lab(b + 16, b))            # suspend 3, uni_v
    return {b + i: w for i, w in enumerate(c)}


LAYS = set()      # --lay 21d,...: OURS cells laid after the idle state (f4_ahead2.md)


def to_idle(pred, quiet=False):
    """the counted run to its stop, then the held words alone (f4_ahead
    beyond's loop, 2d2 laid, preset beyond) up to the first cell never
    written -> (p, pc, n, kinds)"""
    import routine_check as RC
    import pimm_stubs as PS
    out = F.run(pred=pred, order=False)
    p, _m = F._LAST_RUN[0]
    if not quiet:
        print('counted run %s: %d matched, stop %s' % ('/'.join(pred), out['matched'], out['stop'][:4]))
    p.mem[0x2d2] = FA.FA.ins('new_atom', 0)
    p.mem[0x213] = (PS.PROCEED[0], PS.PROCEED[1] << 24)
    ST.A_STAGE_NEXT[0x2d2] = 0x213
    kinds = {}
    npc = RC.held_npc(p, out['stop_pc'])
    n = 0
    while True:
        pc = npc
        if p.mem.get(pc) is None:
            return p, pc, n, kinds
        res = step(p, pc)
        if res['stop']:
            raise SystemExit('f4_ahead2: held stop before idle at %08x: %s' % (pc, res['stop']))
        kinds[res['kind']] = kinds.get(res['kind'], 0) + 1
        npc = res['npc']
        n += 1


def apply_drops():
    for d in DROPS:
        name, ws = d.split(':')
        getattr(PU, name).difference_update(int(w, 16) for w in ws.split(','))


def step(p, pc, trace=False):
    """one instruction at pc on the held words -> dict(kind, words, stop, npc, writes, path)"""
    import routine_check as RC
    p.ir, p.pc = p.mem.get(pc), pc
    p.r[ST.R_PC] = ST.a_stage_r04(pc)
    del p.trace[:]
    del p.cycles[:]
    del p.writes[:]
    kind, stop, w = None, None, 0
    try:
        kind = SU.decode(p)
        w = p.run(SU.setup(p, kind), limit=U3.STEP_LIMIT.get(SU.base(kind), 20000))
    except (PU.Unmodelled, KeyError) as e:
        stop = str(e)
    upcs = [u for u, _w in p.trace]
    if trace:
        FA.print_cycles(p.cycles)
    res = dict(kind=kind, words=w or len(upcs), stop=stop, path=FA.runs(upcs),
               writes=[(a, d) for _u, a, d in p.writes], upcs=upcs)
    res['npc'] = None if stop else RC.held_npc(p, pc)
    return res


def ready_goals(p):
    """the goal stack: every priority entry from gseb (b6) by gsesh (b7) ->
    [(entry, priority index, [records])]"""
    gseb, gsesh = p.mem.get(0xb6), p.mem.get(0xb7)
    out = []
    if not gseb or not isinstance(gseb[1], int):
        return out, gseb, gsesh
    for k in range(64):
        e = (gseb[1] + 4 * k) & M32
        top = p.mem.get(e)
        if not top or top[0] not in (HOOK, HOOK | 1) or not isinstance(top[1], int):
            continue
        recs, r = [], top[1]
        for _ in range(64):
            recs.append(r)
            ln = p.mem.get(r + 15)
            if not ln or ln[0] not in (HOOK, HOOK | 1) or not isinstance(ln[1], int) or ln[1] == r:
                break
            r = ln[1]
        out.append((e, k, recs))
    return out, gseb, gsesh


def hooked(p):
    """the variables a goal is hooked on: {cell: (tag, record)} for every
    HOOKo / HOOKx / MHOOK cell whose record holds a {GOAL, n} head"""
    out = {}
    for a, v in p.mem.items():
        if not (isinstance(v, tuple) and len(v) == 2 and v[0] in (ST.HOOK, ST.HOOKx, ST.MHOOK)
                and isinstance(v[1], int)):
            continue
        out[a] = v
    return out


def rec_desc(p, r):
    head, code = p.mem.get(r), p.mem.get(r + 12)
    fp = p.mem.get(r + 14)
    n = head[1] if head and isinstance(head[1], int) and head[1] < 16 else 0
    c = code[1] if code and code[0] == ST.COD else None
    return '%08x {%s} %s prio %s fp %s args %s' % (r, fx(head), pname(c) if c else fx(code), fx(p.mem.get(r + 13)), fx(fp),
                                           ' '.join(fx(p.mem.get(r + 1 + i)) for i in range(n)))


def census(p, brief=False):
    """print who waits: the dispatched record, the goal stack entries (cell 0
    as left: the dequeue does not clear it), the goals named by a HOOK cell,
    the SCSI command record, the network entry and the receive ring"""
    print('  R10 %s  R14 %s  R13 %s  R12 %s  R15 %s  R16 %s  W1f %s  slit_check %s' % tuple(
        fx(x) for x in (p.r.get(0x10), p.r.get(0x14), p.r.get(0x13), p.r.get(0x12),
                        p.r.get(0x15), p.r.get(0x16), p.w.get(0x1f), p.flags.get('slit_check'))))
    r10 = p.r.get(0x10)
    if r10 and isinstance(r10[1], int):
        print('  the record dispatched: %s' % rec_desc(p, r10[1]))
    rg = ready_goals(p)
    if rg and not brief:
        ents, gseb, gsesh = rg
        print('  goal stack (gseb %s, gsesh %s): %d entries with a HOOK top (cell 0 as left)'
              % (fx(gseb), fx(gsesh), len(ents)))
        for e, k, recs in ents:
            print('    entry %08x (index %d): %s' % (e, k, '; '.join(rec_desc(p, r) for r in recs)))
    hk = hooked(p)
    recs = {}
    for a, v in hk.items():
        recs.setdefault(v[1], []).append(a)
    goals = [r for r in recs if (p.mem.get(r) or (None,))[0] == 0x3c]
    print('  suspended goals (a {GOAL, n} record named by a HOOK cell): %d' % len(goals))
    if not brief:
        for r in sorted(goals):
            print('    on %s: %s' % (' '.join('%08x' % a for a in sorted(recs[r])), rec_desc(p, r)))
        other = sorted(r for r in recs if r not in goals)
        print('  HOOK cells naming a non-goal record: %d (%s)' % (
            len(other), ' '.join('%08x<-%s' % (r, ','.join('%x' % a for a in recs[r][:2])) for r in other[:12])))
    # the SCSI command records pushed on (10 : 5c) (pimf scsi.fep_command: c04-c06 the goals)
    q = p.mem.get(0xa000005c)
    print('  (10 : 5c) the commands sent: %s' % fx(q))
    if q and isinstance(q[1], int) and q[1]:
        r = q[1]
        print('    record %08x: %s' % (r, ' '.join(fx(p.mem.get(r + i)) for i in range(16))))
    print('  network entry PE 0 (%08x..): %s' % (NET_ENTRY, ' '.join(fx(p.mem.get(NET_ENTRY + i)) for i in range(4))))
    print('  rpkbwp / rpkbrp: %s %s' % (fx(p.mem.get(0xa000001a)), fx(p.mem.get(0xa000001b))))
    return goals


def idle(argv):
    pred = F.BOOT0_ENTRY if '--boot0' in argv else F.BOOT_ENTRY
    p, pc, n, kinds = to_idle(pred)
    print('held-only instructions to %08x: %d' % (pc, n))
    census(p)
    return p


def loop(argv):
    pred = F.BOOT0_ENTRY if '--boot0' in argv else F.BOOT_ENTRY
    cell = argv[argv.index('--cell') + 1] if '--cell' in argv else 'proceed'
    nmax = int(argv[argv.index('-n') + 1]) if '-n' in argv else 8
    p, pc, n, _k = to_idle(pred)
    p.mem[0x202] = CANDS[cell]
    print('202 := %s (OURS placement, INFERENCE); from %08x' % (cell, pc))
    seen = []
    for i in range(nmax):
        if p.mem.get(pc) is None:
            print('  %2d %08x STOP the instruction cell never written' % (i, pc))
            break
        snap = (dict(p.r), dict(p.an), p.w.get(0x1f), dict(p.flags))
        res = step(p, pc, trace='--trace' in argv)
        print('  %2d %08x %-14s %4d words  %s  writes %d  R04 %s  W1f %s' % (
            i, pc, res['kind'], res['words'], ('STOP ' + res['stop'][:90]) if res['stop'] else 'end',
            len(res['writes']), fx(p.r.get(ST.R_PC)), fx(p.w.get(0x1f))))
        print('      path: %s' % res['path'][:300])
        if res['writes']:
            print('      writes: %s' % ' '.join('[%08x]:=%s' % (a, fx(d)) for a, d in res['writes'][:12]))
        if res['stop']:
            break
        same = snap == (dict(p.r), dict(p.an), p.w.get(0x1f), dict(p.flags))
        seen.append((pc, same, len(res['writes'])))
        pc = res['npc']
    fixed = [s for s in seen if s[0] == 0x202]
    print('  202 steps: %d, of which state-unchanged and write-free: %d' % (
        len(fixed), len([s for s in fixed if s[1] and s[2] == 0])))
    return p


def lay_reply(p, body):
    """the reply as the held CSP's write_packet/3 lays a packet (u3e_packet:
    one byte a word, the first | 100, the last | 180) at NET_AT, the entry's
    write pointer past it, pstr bit 19 set (as the network poll 0366 sets it;
    OURS: who raises it when the PE idles is not run).  body: one packet's
    bytes, or a list of packets laid one after another"""
    pkts = body if body and isinstance(body[0], (list, tuple)) else [body]
    at = NET_AT
    for pk in pkts:
        for i, b in enumerate(pk):
            p.mem[at + i] = (0, b | (0x100 if i == 0 else 0) | (0x180 if i == len(pk) - 1 else 0))
        at += len(pk)
    p.mem[NET_RP] = (0, NET_AT)
    p.mem[NET_WP] = (0, at)
    if NO_WAKE[0]:
        return
    w = p.w.get(0x1f) or (0, 0)
    p.w[0x1f] = (w[0], w[1] | PSTR_NET)
    if not NO_SLIT[0]:
        p.flags['slit_check'] = True      # as the held send path sets it with a pstr bit (MCF set_slit_check)


NO_SLIT = [False]
NO_WAKE = [False]     # --no-wake: neither pstr bit 19 nor slit_check set (the held writers must)
CRR = [None]          # --crr N: R15's value at the idle state (its tag kept), OURS


def reply_run(pred, body, nmax=40, trace=False, verbose=True, cell='execute'):
    p, pc, _n, _k = to_idle(pred, quiet=not verbose)
    p.mem[0x202] = CANDS[cell]
    if CRR[0] is not None:
        p.r[0x15] = (p.r.get(0x15, (0, 0))[0], CRR[0])
    if '21d' in LAYS:
        for a, w in unify_vector_words().items():
            assert p.mem.get(a) is None, 'cell %x already written' % a
            p.mem[a] = w
    lay_reply(p, body)
    out = []
    import u3e_packet as UP
    with UP.admitted():
        apply_drops()
        _reply_steps(p, pc, out, nmax, trace, verbose)
    return p, out


def _reply_steps(p, pc, out, nmax, trace, verbose):
    for i in range(nmax):
        res = step(p, pc, trace=trace is True or (isinstance(trace, set) and i in trace))
        out.append((pc, res))
        if verbose:
            print('  %2d %08x %-22s %4d words  %s' % (
                i, pc, res['kind'], res['words'], ('STOP ' + res['stop'][:110]) if res['stop'] else
                'end, R04 %s W1f %s' % (fx(p.r.get(ST.R_PC)), fx(p.w.get(0x1f)))))
            if i == 0 or res['stop'] or res['words'] > 60:
                pth = res['path']
                print('      path: %s' % (pth if len(pth) < 700 else '...' + pth[-700:]))
        if res['stop'] or pc == 0x202 and i > 0 and not res['writes'] and not (p.w.get(0x1f) or (0, 0))[1]:
            break
        pc = res['npc']
        if p.mem.get(pc) is None:
            if verbose:
                print('  %2d %08x STOP the instruction cell never written' % (i + 1, pc))
            out.append((pc, dict(kind=None, words=0, stop='the instruction cell never written',
                                 path='', writes=[], upcs=[], npc=None)))
            break


def parse_bytes(s):
    """'a,b,c' one packet; 'a,b;c,d' packets one after another"""
    pk = [[int(x, 16) for x in q.split(',')] for q in s.split(';')]
    return pk if len(pk) > 1 else pk[0]


# The TEST UNIT READY reply, OURS bytes in the firmware's own frame: two
# packets, [head 00, destination PE 00, type 1d, SCSI phase, byte, 00, end 00]
# (the phase numbers HELD-SOURCE: pimscsi##pseudo_scsi_macro data_in 1,
# command 2, status 3, message_out 6, message_in 7, packet_id 1d, fep_no 255;
# the frame as 659c / 65a4 / 42e2 parse it, OBSERVED): status GOOD (00),
# then message_in COMMAND COMPLETE (00)
TUR_REPLY = [[0x00, 0x00, TYPE_SCSI, 3, 0x00, 0x00, 0x00],
             [0x00, 0x00, TYPE_SCSI, 7, 0x00, 0x00, 0x00]]


def summarize(out):
    """-> (kinds {name: n}, [(index, pred name)] in order of first entry)"""
    kinds, preds, seen, last = {}, [], set(), None
    for i, (pc, res) in enumerate(out):
        if res['kind']:
            kinds[res['kind']] = kinds.get(res['kind'], 0) + 1
        nm = pname(pc) if isinstance(pc, int) and pc >> 28 == 0xe else 'cell %x' % pc
        if nm != last and nm not in seen:
            preds.append((i, nm))
            seen.add(nm)
        last = nm
    return kinds, preds


def reply(argv):
    pred = F.BOOT0_ENTRY if '--boot0' in argv else F.BOOT_ENTRY
    body = parse_bytes(argv[argv.index('--bytes') + 1]) if '--bytes' in argv else TUR_REPLY
    pk = body if isinstance(body[0], list) else [body]
    print('reply packets: %s' % ' | '.join(' '.join('%02x' % b for b in q) for q in pk))
    cell = argv[argv.index('--cell') + 1] if '--cell' in argv else 'execute'
    nmax = int(argv[argv.index('-n') + 1]) if '-n' in argv else 40
    tr = '--trace' in argv
    if '--trace-at' in argv:
        tr = {int(x) for x in argv[argv.index('--trace-at') + 1].split(',')}
    _p, out = reply_run(pred, body, nmax=nmax, trace=tr, cell=cell,
                        verbose='-q' not in argv)
    kinds, preds = summarize(out)
    pc, res = out[-1]
    print('instructions: %d; last %08x %s: %s' % (len(out), pc, res['kind'],
                                                ('STOP ' + res['stop']) if res['stop'] else 'end'))
    print('kinds: %s' % ', '.join('%s %d' % kv for kv in sorted(kinds.items(), key=lambda kv: -kv[1])))
    print('predicates entered, in order: %s' % '; '.join('%d %s' % ip for ip in preds))
    if '--census' in argv:
        print('after the reply:')
        census(_p)
    if '--show-stop' in argv and res['stop'] and res['kind']:
        show_stop(_p, pc, res['kind'])


def show_stop(p, pc, kind):
    """the stopped instruction: its cell, nano-code fields, operands and their chains"""
    idx, start, imm = SU.kl1_entries(p.fw)[kind]
    nc = SU.nano(p.fw, idx)
    print('  stop cell %08x %s (%s), decode %x entry %04x imm %s; form %s' % (
        pc, fx(p.mem.get(pc)), pname(pc), idx, start, imm, SU.FORMS.get(SU.base(kind))))
    print('  nano: %s' % ' '.join('%s %x' % kv for kv in sorted(nc.items()) if isinstance(kv[1], int)))
    p.ir = p.mem.get(pc)
    for f in ('x', 'y', 'z'):
        try:
            r = p.ir_field(f)
        except Exception:     # noqa: BLE001  (a field the form has not)
            continue
        v, chain = p.an.get(r), []
        while v and v[0] in (ST.REF, ST.REF | 1) and isinstance(v[1], int) and len(chain) < 6:
            v = p.mem.get(v[1])
            chain.append(fx(v))
        print('  A[%s] = A%d %s %s' % (f, r, fx(p.an.get(r)), ('-> ' + ' -> '.join(chain)) if chain else ''))


def subtypes(argv):
    pred = F.BOOT0_ENTRY if '--boot0' in argv else F.BOOT_ENTRY
    for sub in range(8):
        body = [0x00, 0x00, TYPE_SCSI, sub, 0x00, 0x00, 0x00]
        p, out = reply_run(pred, body, nmax=5000, verbose=False)
        pc, res = out[-1]
        print('sub %d: %d instructions, last %08x %s %d words %s' % (
            sub, len(out), pc, res['kind'], res['words'], ('STOP ' + res['stop'][:100]) if res['stop'] else 'end'))
        print('    path: %s' % res['path'][:400])


def unify_cases(argv):
    """get_value 3, 4 on two structures held directly (SYNTHETIC operands in
    the probes' own cells, f4_ahead.B) from the idle state: which general-
    unify arm the held words take and the goal it makes (0803-0809: code
    {COD, 0808's immediate}; 0810-081e: {COD, 21d})"""
    pred = F.BOOT0_ENTRY if '--boot0' in argv else F.BOOT_ENTRY
    p, _pc, _n, _k = to_idle(pred, quiet=True)
    B = FA.B
    mem = {B: (ATOM, 0x0c), B + 1: (ST.NIL[0], 0),          # [normal]
           B + 2: (ATOM, 0x0c), B + 3: (ST.NIL[0], 0),      # [normal]
           B + 4: (INT, 7), B + 5: (ST.NIL[0], 0),
           B + 8: (0x0d, B + 9)}
    cases = {
        'list_list': {3: (ST.LIST, B), 4: (ST.LIST, B + 2)},
        'list_list_diff': {3: (ST.LIST, B), 4: (ST.LIST, B + 4)},
        'atom_atom': {3: (ATOM, 0x0c), 4: (ATOM, 0x0c)},
    }
    instr = (0x23, 0xbc030400)          # get_value 3, 4
    PC_SAVE = FA.PC_AT[0]
    FA.PC_AT[0] = 0xe0f10000            # a code cell no run reaches (OURS)
    try:
        for name, an in cases.items():
            res = FA.held(p, instr, an=an, mem=mem, trace='--trace' in argv)
            FA.show(name, res)
            goal = [(a, d) for a, d in res['writes'] if isinstance(d, tuple) and d[0] == ST.COD]
            if goal:
                a = goal[0][0]
                print('    goal record %08x: head %s, code %s' % (
                    a - 12, fx(res['p'].mem.get(a - 12)), fx(res['p'].mem.get(a))))
    finally:
        FA.PC_AT[0] = PC_SAVE


ROUTE_PREDS = ('scsi_common:analyze_scsi_command_result/7', 'scsi:check_test_unit_ready/3',
               'scsi_fep_module:create3/7', 'scsi:request_manager/3',
               'scsi_processor:processor_manager/4', 'scsi_fep_module:scsi_driver/7',
               'scsi_fep_module:receive_packet/6', 'scsi_fep_module:id_manager/3',
               'scsi_fep_module:fep_manager/1', 'scsi_fep_general:request_device_process/3',
               'scsi_fep_module:create5/4')


def oracle(argv):
    """the order oracle past 202: pimm.py on held ipl:boot0/0 with the device
    (f4_count.pimm_order): where it first enters each predicate of the
    reply route, the scsi_command instructions, and its $unify_step stub
    (pimm.py's counterpart of the firmware's 21d / 212 D-code goals)"""
    n = int(argv[argv.index('-n') + 1]) if '-n' in argv else 62000
    pcs = F.pimm_order(n)
    m = F._LAST_PIMM[0]
    stubs = {0xe0000000 + v['addr']: k for k, v in getattr(m, 'stubs', {}).items()}
    first, order, last = {}, [], None
    for i, a in enumerate(pcs):
        nm = stubs.get(a) or pname(a)
        if nm != last and nm not in first:
            first[nm] = i
            order.append((i, nm))
        last = nm
    print('pimm.py, first %d instructions of ipl:boot0/0 (device attached)' % len(pcs))
    for nm in ROUTE_PREDS:
        print('  %-48s %s' % (nm, first.get(nm, '-')))
    us = [i for i, a in enumerate(pcs) if stubs.get(a) == '$unify_step']
    c5 = first.get('scsi_fep_module:create5/4')
    print('  $unify_step: %d instructions, first at %s; first after create5/4: %s' % (
        len(us), us[0] if us else '-', next((i for i in us if c5 is not None and i > c5), '-')))
    if c5 is not None:
        print('  entered after create5/4 (first 12): %s' % '; '.join(
            ['%d %s' % x for x in order if x[0] > c5][:12]))


def dsites(argv):
    """the KL1 WCS words whose S2 immediate is a low-block cell 20d..2bf
    (dcode_sites.py's scan, wider; 2c0-2ff are the blttbl's D-code cells):
    candidates for the D-code goals the firmware itself makes"""
    import dcode_sites as DS
    import pu_store
    wcs = pu_store.stores().kl1_wcs
    by = {}
    for a, x in enumerate(wcs):
        if not x:
            continue
        v = DS.s2_imm(x)
        if v is not None and 0x20d <= v <= 0x2bf:
            by.setdefault(v, []).append(a)
    for v in sorted(by):
        print('%03x: %s' % (v, ' '.join('%04x' % a for a in by[v][:16])))


EM1_WORDS = (0x4210, 0x6402, 0x6403, 0x6404, 0x6427, 0x6428, 0x6429, 0x6444, 0x6445, 0x6446,
             0x6523, 0x6524, 0x6525, 0x6526, 0x65a6, 0x65a7, 0x65a8, 0x65a9, 0x65aa, 0x0e0d,
             0x0802, 0x0840, 0x0841, 0x0842, 0x0843, 0x0860, 0x4cc2)


def em1_table(argv):
    import pu_store
    img = pu_store.stores().kl1_wcs
    m = PU.mekbn
    ws = [int(x, 16) for x in argv[2].split(',')] if len(argv) > 2 and not argv[2].startswith('-') else EM1_WORDS
    for a in ws:
        x = img[a]
        print('%04x  EM1 %02x  JMPF %x  CNDF %x  ALF %x' % (
            a, m.field(x, 'EM1'), m.field(x, 'JMPF'), m.field(x, 'CNDF'), m.field(x, 'ALF')))


def main(argv):
    F.apply_families()
    FA.apply_preset('beyond')
    for i, a in enumerate(argv):
        if a == '--preset':
            for nm in argv[i + 1].split(','):
                if nm in ('odpf4_other', 'odsf2_direct'):
                    SETUP_PROPOSALS.add(nm)
                elif nm in PRESETS2:
                    for setname, words in PRESETS2[nm]:
                        getattr(PU, setname).update(words)
                else:
                    FA.apply_preset(nm)
        if a.startswith('--words='):
            name, ws = a.split('=', 1)[1].split(':')
            getattr(PU, name).update(int(w, 16) for w in ws.split(','))
        if a.startswith('--drop='):
            DROPS.append(a.split('=', 1)[1])
        if a.startswith('--jr6='):
            FA.JR6_WORDS.update(int(w, 16) for w in a.split('=', 1)[1].split(','))
    if FA.JR6_WORDS:
        FA._install_jr6()
    NO_SLIT[0] = '--no-slit' in argv
    NO_WAKE[0] = '--no-wake' in argv
    if '--crr' in argv:
        CRR[0] = int(argv[argv.index('--crr') + 1], 0)
    if '--lay' in argv:
        LAYS.update(argv[argv.index('--lay') + 1].split(','))
    if SETUP_PROPOSALS:
        _install_setup()
    what = argv[1] if len(argv) > 1 else 'idle'
    fn = {'idle': idle, 'loop': loop, 'reply': reply, 'subtypes': subtypes, 'em1': em1_table,
          'dsites': dsites, 'unify': unify_cases, 'oracle': oracle}[what]
    fn(argv)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
