#!/usr/bin/env python3
"""F4 scouting probes (ref/pu/readme/f4_ahead.md): the held words of the
routines the counted run meets after the resource exchange, run in
isolation from a CARRIED state of the counted run (f4_count.run, to
instruction AT), with a SYNTHETIC instruction and operands laid in.

Opt-in, NOT in the suite, no pin: it reads every reading as f4_count
applies it (apply_f4 / apply_families), changes nothing in pu.py,
setup.py, ref/pimf or f4_count, and prints the held words' path.

    python3 ref/pu/f4_ahead.py raise [--at N] [--fp child|root] [--tag-var]
                [--receive [--mask ADDR=HEX] [--trace-receive]] [--trace]
    python3 ref/pu/f4_ahead.py rvwd [--trace]          read_variable_without_deref's open rows
    python3 ref/pu/f4_ahead.py mrp [--trace]           switch_on_* at 2442 / 2440: MRP on a direct operand
    python3 ref/pu/f4_ahead.py mrp-pimf                the same compared with pimf (syn_run), MRP None / False / True
    python3 ref/pu/f4_ahead.py beyond [--boot0] [--steps N] [-v] [--lay-2d2]
                [--trace-stop] [--trace-at I,J]    past the counted run's stop,
                                                   the held words alone (NOT compared)
    python3 ref/pu/f4_ahead.py em1                 EM1 / JMPF / CNDF / ALF of the words relied on
    python3 ref/pu/f4_ahead.py all

Each case prints: name, the held words run (or the STOP), the boundary
(R / A / W1f / flags changed), R04 at the end and the microaddresses
taken (compressed runs).  The proposals of f4_ahead.md are switched on
only on the command line, for this process only:
    --preset raise,receive,beyond,twins,mrp   the named sets (PRESETS below)
    --words=SET:hex,hex   words added to pu.SET (word-scoped, as f4_count does)
    --jr6=hex,..          the probe's own six-bit goto-jr stand-in (JR6_WORDS)
--lay-2d2 lays the deferred new_atom goal's code cell 2d2 (OURS, as
decision 17 laid 2f1): new_atom, continuation an OURS proceed at 213.
No microword is printed in hex (the repository is public).
"""
import copy
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import f4_count as F  # noqa: E402
import f4_arms as FA  # noqa: E402

ST, SU, PU, RU, U3 = F.ST, F.SU, F.PU, F.RU, F.U3
mekbn = PU.mekbn
INT, ATOM, LIST, REF, UNDF, HOOK = ST.INT, ST.ATOM, ST.LIST, ST.REF, ST.UNDF, ST.HOOK
VECT0 = ST.VECT0
B = F.SYN_FREE + 0x2000         # the probes' own cells (OURS; past f4_arms' B)

_STATE = {}

# The proposals of f4_ahead.md as named presets (--preset NAME, repeatable):
# each a list of (pu set, words); 'JR6' is this file's own six-bit stand-in.
PRESETS = {
    # raise's send (1adc .. 1ae3): the packet term encoder 4473-4477 and its
    # export arms (f4_ahead.md "raise")
    'raise': [('TAG_TO_VALUE_WORDS', {0x4475, 0x4479, 0x4677}),
              ('SPECIAL_DST_WORDS', {0x4476}),
              ('JR6', {0x4477}),
              ('GSET_SHIFT_WORDS', {0x4582, 0x461d})],
    # the receive of a term (1a3f, the type-0a arm; the term decoder 4040-4043,
    # the import of an export id 4107-411a, the export entry's free 1f2f-1f37)
    'receive': [('SPECIAL_DST_WORDS', {0x4042}),
                ('JR6', {0x4043}),
                ('GSET_SHIFT_WORDS', {0x410d, 0x4113, 0x1f35, 0x1a50})],
    # item 2, past the counted stop: suspend's size dispatch 1a29 / 1a2a
    # item 2, past the counted stop on boot/0 (with --lay-2d2): the shoen
    # record pool's refill 3364 and the event tests 2225, 1c22, 1c24
    'beyond': [('LONG_EM1_FREE_W_WORDS', {0x3364}),
               ('GSET_SHIFT_WORDS', {0x2225, 0x1c22, 0x1c24})],
    # twins of decided words, met only on a mis-stepped probe path (not on
    # the route): suspend's size dispatch 1a29 / 1a2a, display_console's
    # vector size 0eb5, the dereference table's VECT2o row 0dca (0dca is
    # on the route since the F4 twenty-first milestone: the woken
    # set_vector_element at ipl:boot/0 5213, f4_count F4_STROP
    # 'sve_cancel_vect2')
    'twins': [('SPECIAL_DST_WORDS', {0x1a29}),
              ('MULTIWAY_JR_WORDS', {0x1a2a}),
              ('TAG_TO_VALUE_WORDS', {0x0eb5}),
              ('CANCEL_KEEP_MAR2_WORDS', {0x0dca})],
}


def _install_mrp_direct():
    """the 'mrp' proposal (f4_ahead.md item 5), probe-only: an s_tag
    set-up that left MRP unset (S_OTHER_ROW: another tag held directly,
    MRB off) gets the chain report of the word itself, MRP := its MRB
    (False here), COL := False, as X_TDAR_REPORTS / S_DIRECT_MRB_ROW"""
    orig = SU.setup

    def setup(pu, name):
        s = orig(pu, name)
        if 'MRP' not in pu.flags and SU.FORMS.get(SU.base(name), (None,))[0] == 's_tag':
            own = pu.an.get(pu.ir_field('x'))
            if own is not None and not PU.is_stale(own) and own[0] & ~1 != REF:
                pu.flags['MRP'] = SU.mrp_flag(not own[0] & 1)
                pu.flags.setdefault('COL', False)
        return s
    SU.setup = setup


def apply_preset(name):
    if name == 'mrp':
        _install_mrp_direct()
        return
    for setname, words in PRESETS[name]:
        if setname == 'JR6':
            JR6_WORDS.update(words)
        else:
            getattr(PU, setname).update(words)


def state_at(pred, at):
    """the counted run stopped at instruction `at` -> (p, m), cached"""
    key = (pred, at)
    if key not in _STATE:
        out = F.run(pred=pred, limit=at, order=False)
        if out['matched'] != at:
            raise SystemExit('f4_ahead: the run stopped before %d: %s' % (at, out['stop']))
        _STATE[key] = F._LAST_RUN[0]
    return _STATE[key]


def fx(v):
    if isinstance(v, tuple) and len(v) == 2 and isinstance(v[0], int) and isinstance(v[1], int):
        return '%02x:%08x' % (v[0], v[1] & 0xffffffff)
    return str(v)


def print_cycles(cycles):
    """one line per microcycle: address, register transfers (mekbn.rtl),
    and the values the cycle wrote (no microword is printed)"""
    for c in cycles:
        u, w = c['micro_pc'], c['microword']
        eff = ['%s=%s' % (k, fx(v)) for k, v in sorted(c['wr'].items(), key=str)]
        eff += ['%s%x=%s' % (f, n, fx(v)) for (f, n), v in c['reg_writes']]
        eff += ['[%08x]:=%s' % (a, fx(d)) for a, d in c['mem_writes']]
        eff += ['%s=%s' % (k, fx(v)) for k, v in c.get('sregw') or ()]
        if c.get('alu_seen'):
            eff.append('alu(%s)' % ', '.join(fx(v) for v in c['alu_seen']))
        print('    %04x  %-40s %s' % (u, mekbn.rtl(u, w)[:40], ' '.join(eff)[:220]))


def snapshot(p):
    """the boundary fields f4_count.compare_step compares, but memory"""
    return dict(R=dict(p.r), A=dict(p.an), W1f=p.w.get(0x1f), istr=p.sreg.get('istr'),
                flags={k: v for k, v in p.flags.items() if k not in ('MRP', 'COL')})


def delta(a, b):
    """-> [str]: what changed between two snapshots"""
    out = []
    for f in ('R', 'A'):
        for k in sorted(set(a[f]) | set(b[f])):
            if RU.plain(a[f].get(k)) != RU.plain(b[f].get(k)):
                out.append('%s%02x %s -> %s' % (f, k, fx(a[f].get(k)), fx(b[f].get(k))))
    for f in ('W1f', 'istr', 'flags'):
        if a[f] != b[f]:
            out.append('%s %s -> %s' % (f, a[f], b[f]))
    return out


def runs(upcs):
    """compress a microaddress list into 'a-b' runs"""
    out, s, prev = [], None, None
    for u in upcs:
        if s is None:
            s = prev = u
        elif u == prev + 1:
            prev = u
        else:
            out.append('%04x' % s if s == prev else '%04x-%04x' % (s, prev))
            s = prev = u
    if s is not None:
        out.append('%04x' % s if s == prev else '%04x-%04x' % (s, prev))
    return ' '.join(out)


def held(p0, instr, an=None, mem=None, r=None, flags=None, trace=False, limit=4000):
    """the held words alone on instr at p0's pc -> dict"""
    p = copy.deepcopy(p0)
    pc = p0.pc if p0.pc is not None else 0
    pc = PC_AT[0] or pc
    p.mem[pc] = instr
    for k, v in (an or {}).items():
        p.an[k] = v
    for k, v in (mem or {}).items():
        p.mem[k] = v
    for k, v in (r or {}).items():
        p.r[k] = v
    for k, v in (flags or {}).items():
        p.flags[k] = v
    p.ir, p.pc = instr, pc
    p.r[ST.R_PC] = ST.a_stage_r04(pc)
    pre = snapshot(p)
    del p.trace[:]
    del p.writes[:]
    del p.cycles[:]
    stop = None
    try:
        dname = SU.decode(p)
        start = SU.setup(p, dname)
        p.run(start, limit=limit)
    except (PU.Unmodelled, KeyError) as e:
        stop = str(e)
    upcs = [u for u, _w in p.trace]
    res = dict(words=len(upcs), stop=stop, path=runs(upcs), r04=p.r.get(ST.R_PC),
               writes=[(a, d) for _u, a, d in p.writes], p=p, delta=delta(pre, snapshot(p)))
    if trace:
        print_cycles(p.cycles)
    return res


PC_AT = [None]
JR6_WORDS = set()       # --jr6=hex,..: a goto jr taking SIX bits of JR (probe-only proposal)


def _install_jr6():
    """a probe-only stand-in for a six-bit 'goto base | jr' (the decoder's
    64-entry tag table 4000-403f): run the word as a five-bit one
    (MULTIWAY_JR5_WORDS) and put JR's sixth bit back into the target."""
    orig = PU.PU.evaluate

    def evaluate(self, upc):
        if upc not in JR6_WORDS:
            return orig(self, upc)
        PU.MULTIWAY_JR_WORDS.add(upc)
        PU.MULTIWAY_JR5_WORDS.add(upc)
        try:
            c = orig(self, upc)
        finally:
            PU.MULTIWAY_JR_WORDS.discard(upc)
            PU.MULTIWAY_JR5_WORDS.discard(upc)
        jr = self.sreg.get('jr')
        c['next'] = (c['next'] & ~63) | (jr[1] & 63)
        return c
    PU.PU.evaluate = evaluate


def show(name, res, more=''):
    print('%-26s %4d words  %s' % (name, res['words'],
                                   ('STOP ' + res['stop']) if res['stop'] else 'end, R04 %s' % (res['r04'],)))
    print('    path: %s' % res['path'][:600])
    if res['writes']:
        print('    writes: %s' % ' '.join('[%08x]:=%02x:%08x' % (a, d[0], d[1] & 0xffffffff)
                                          for a, d in res['writes'][:24]))
    if res.get('delta'):
        print('    boundary: %s' % '; '.join(res['delta']))
    if more:
        print('    ' + more)


# -- 3. raise ------------------------------------------------------------
def raise_cases(argv):
    at = int(argv[argv.index('--at') + 1]) if '--at' in argv else 130
    p, m = state_at(F.BOOT_ENTRY, at)
    PC_AT[0] = m.npc
    print('raise: boot/0 carried to %d (pc %08x), R13 = %s, R12 = %s'
          % (at, m.npc, p.r.get(0x13), p.r.get(0x12)))
    fp = p.r.get(0x13)
    print('    [R13] cells 0-7: %s' % ' '.join('%02x:%08x' % (c[0], c[1]) for c in
                                               (p.mem.get(fp[1] + k, (0xff, 0)) for k in range(8))))
    out = []
    instr = FA.ins('raise', 0, 1, 2)
    base = {0: (INT, 5), 1: (ATOM, 3), 2: (INT, 7)}
    out.append(('raise_child', held(p, instr, base, trace='--trace' in argv)))
    if '--tag-var' in argv:     # Tag an unbound variable (1ade -> 1b24), SYNTHETIC
        out.append(('raise_tag_unbound', held(p, instr, {**base, 0: (REF, B)},
                                              mem={B: (UNDF, 0)}, trace='--trace' in argv)))
        out.append(('raise_tag_atom', held(p, instr, {**base, 0: (ATOM, 9)},
                                           trace='--trace' in argv)))
    if '--fp' in argv and argv[argv.index('--fp') + 1] == 'root':
        root = (fp[0], 0xe0004780)
        out.append(('raise_root', held(p, instr, base, r={0x13: root}, trace='--trace' in argv)))
    for n, r in out:
        show(n, r)
    if '--receive' in argv and not out[0][1]['stop']:
        # the held words go on: a proceed laid at the next cell, on the
        # state raise left (its packet in the own-PE ring, pstr bit 20)
        q = out[0][1]['p']
        q.pc = None
        if '--mask' in argv:        # the receiving shoen's exception mask (S + 4), SYNTHETIC
            a, v = argv[argv.index('--mask') + 1].split('=')
            q.mem[int(a, 16)] = (0, int(v, 16))
        PC_AT[0] = m.npc + 1
        r = held(q, FA.ins('proceed'), trace='--trace-receive' in argv, limit=20000)
        show('raise_then_proceed', r, 'R14 %s, R16 %s, pstr %s' % (
            r['p'].r.get(0x14), r['p'].r.get(0x16), r['p'].w.get(0x1f)))
        out.append(('raise_then_proceed', r))
    return out


# -- 4. read_variable_without_deref ---------------------------------------
def rvwd_cases(argv):
    at = FA.ARMS_AT
    p, m = state_at(F.BOOT0_ENTRY, at)
    PC_AT[0] = m.npc
    instr = FA.ins('read_variable_without_deref', 0, 0, 0)
    c1 = B
    out = []
    cases = [
        # MRB off (R02 a LISTo pointer): a variable in the cell itself
        ('rvwd_plain_undf', (LIST, c1), {c1: (UNDF, 0)}),
        ('rvwd_plain_hooko', (LIST, c1), {c1: (HOOK, c1 + 8)}),
        ('rvwd_plain_hookx', (LIST, c1), {c1: (HOOK | 1, c1 + 8)}),
        ('rvwd_plain_mhook', (LIST, c1), {c1: (0x0c, c1 + 8)}),
        ('rvwd_plain_goal', (LIST, c1), {c1: (0x20, 2)}),
        # MRB on (a shared structure): the trap rows 6c21
        ('rvwd_shared_intx', (LIST | 1, c1), {c1: (INT | 1, 3)}),
        ('rvwd_shared_atomx', (LIST | 1, c1), {c1: (ATOM | 1, 3)}),
        ('rvwd_shared_undf', (LIST | 1, c1), {c1: (UNDF, 0)}),
        ('rvwd_shared_hooko', (LIST | 1, c1), {c1: (HOOK, c1 + 8)}),
    ]
    for name, r02, mem in cases:
        res = held(p, instr, mem=mem, r={2: r02}, trace='--trace' in argv and name in argv)
        out.append((name, res))
        a0 = res['p'].an.get(0)
        show(name, res, 'A0 := %s, R02 := %s' % (a0, res['p'].r.get(2)))
    return out


# -- 5. the MRP flag at 2442 / 2440 ----------------------------------------
def mrp_cases(argv):
    at = FA.ARMS_AT
    p, m = state_at(F.BOOT0_ENTRY, at)
    PC_AT[0] = m.npc
    c1, c2 = B, B + 0x10
    out = []
    lbl = FA.LBL
    cases = [
        ('sona_vect2o', 'switch_on_non_atom', {0: (VECT0 + 4, c1)}, {c1: (INT, 1)}),
        ('sona_vect2x', 'switch_on_non_atom', {0: (VECT0 + 5, c1)}, {c1: (INT, 1)}),
        ('sona_listo', 'switch_on_non_atom', {0: (LIST, c1)}, {c1: (INT, 1)}),
        ('soni_listo', 'switch_on_non_integer', {0: (LIST, c1)}, {c1: (INT, 1)}),
        ('sonl_vect2o', 'switch_on_non_list', {0: (VECT0 + 4, c1)}, {c1: (INT, 1)}),
        ('sona_refo_vect2o', 'switch_on_non_atom', {0: (REF, c2)}, {c2: (VECT0 + 4, c1), c1: (INT, 1)}),
    ]
    for name, op, an, mem in cases:
        instr = FA.ins(op, 0, 0, lbl)
        for mrp in (None, False, True):
            fl = None
            if mrp is not None:
                fl = {'MRP': mrp, 'COL': False}
            res = held(p, instr, an=an, mem=mem, trace='--trace' in argv and name in argv,
                       flags=None)
            if mrp is not None and res['stop'] and 'MRP' in res['stop']:
                res = held_flag(p, instr, an, mem, mrp, trace='--trace' in argv and name in argv)
            elif mrp is not None:
                continue
            nm = '%s%s' % (name, '' if mrp is None else (' MRP=%d' % mrp))
            out.append((nm, res))
            show(nm, res, 'A0 := %s, R19 := %s' % (res['p'].an.get(0), res['p'].r.get(0x19)))
    return out


def mrp_compare(argv):
    """the proposal compared with pimf (f4_count.syn_run at f4_arms' ARMS_AT,
    every boundary field): MRP for an operand held directly with its MRB
    off = False (mrp_flag(SRP true)), and the rival True"""
    c1 = B
    lbl = FA.LBL
    cases = []
    for name, op, tag in (('sona_vect2o', 'switch_on_non_atom', VECT0 + 4),
                          ('sona_vect3o', 'switch_on_non_atom', VECT0 + 6),
                          ('sona_vect4o', 'switch_on_non_atom', VECT0 + 8),
                          ('sona_listo', 'switch_on_non_atom', LIST),
                          ('soni_listo', 'switch_on_non_integer', LIST),
                          ('soni_vect5o', 'switch_on_non_integer', VECT0 + 10),
                          ('sonl_vect2o', 'switch_on_non_list', VECT0 + 4),
                          ('sonl_vect4o', 'switch_on_non_list', VECT0 + 8)):
        cases.append(FA.case(name, FA.ins(op, 0, 0, lbl), {0: (tag, c1)}, {c1: (INT, 1)}))
    orig = SU.setup
    for mrp in (None, False, True):
        if mrp is not None:
            def setup(pu, name, _m=mrp):
                s = orig(pu, name)
                pu.flags.setdefault('MRP', _m)
                pu.flags.setdefault('COL', False)
                return s
            SU.setup = setup
        try:
            res = F.syn_run(FA.ARMS_AT, [(n, fn) for n, fn, _f in cases])
        finally:
            SU.setup = orig
        for n, outcome, detail in res:
            print('%-14s MRP %-5s %-10s %s' % (n, mrp, outcome, detail[:150]))


def held_flag(p0, instr, an, mem, mrp, trace=False):
    """as held(), with MRP forced after the S stage (the probe's stand-in)"""
    orig = SU.setup

    def setup(pu, name):
        s = orig(pu, name)
        pu.flags.setdefault('MRP', mrp)
        pu.flags.setdefault('COL', False)
        return s
    SU.setup = setup
    try:
        return held(p0, instr, an=an, mem=mem, trace=trace)
    finally:
        SU.setup = orig


# -- 2. past the counted run's stop: the held words alone ------------------
def beyond(argv):
    """the counted run to its stop (f4_count.run; held_alone then runs the
    stop's instruction on the same PU), then the held words ALONE, one
    instruction after another by routine_check.held_npc's next-pc rule,
    until the first stop.  HELD-ONLY, NOT COMPARED with pimf: what the
    real route meets next, and in what shape."""
    import routine_check as RC
    pred = F.BOOT0_ENTRY if '--boot0' in argv else F.BOOT_ENTRY
    n = int(argv[argv.index('--steps') + 1]) if '--steps' in argv else 400
    out = F.run(pred=pred, order=False)
    p, m = F._LAST_RUN[0]
    print('counted run %s: %d matched, stop %s; held at stop: %s'
          % ('/'.join(pred), out['matched'], out['stop'][:4], out.get('held_at_stop')))
    pc = out['stop_pc']
    if '--lay-2d2' in argv:
        # the owner question of f4_ahead.md item 2 (decision 17's form for
        # new_atom's D-code): 2d2 := an OURS new_atom 0, its continuation an
        # OURS proceed at 213 by an A-stage rule (2d3 left alone).  PROBE ONLY.
        import pimm_stubs as PS
        p.mem[0x2d2] = FA.ins('new_atom', 0)
        p.mem[0x213] = (PS.PROCEED[0], PS.PROCEED[1] << 24)
        ST.A_STAGE_NEXT[0x2d2] = 0x213
    kinds = {}
    npc = RC.held_npc(p, pc)    # held_alone's cycles are still on p here
    for i in range(n):
        pc = npc
        if PU.is_stale(pc) or not isinstance(pc, int):
            print('  %4d next pc not known: %s' % (i, pc))
            break
        p.ir, p.pc = p.mem.get(pc), pc
        if p.ir is None:
            print('  %4d %08x STOP the instruction cell never written' % (i, pc))
            break
        p.r[ST.R_PC] = ST.a_stage_r04(pc)
        try:
            dname = SU.decode(p)
        except KeyError as e:
            print('  %4d %08x STOP decode %s' % (i, pc, e))
            break
        if dname == 'display_console' and '-v' in argv:
            a = p.an.get(p.ir_field('x'))
            cells = [p.mem.get(a[1] + k) for k in range(6)] if a and isinstance(a[1], int) else []
            print('       display_console A[x] = %s; cells %s' % (fx(a), ' '.join(fx(c) for c in cells)))
        try:
            w = p.run(SU.setup(p, dname), limit=U3.STEP_LIMIT.get(SU.base(dname), 20000))
        except (PU.Unmodelled, KeyError) as e:
            print('  %4d %08x %-26s STOP %s' % (i, pc, dname, e))
            print('       path: %s' % runs([u for u, _w in p.trace]))
            if '--trace-stop' in argv:
                print_cycles(p.cycles)
            break
        kinds[dname] = kinds.get(dname, 0) + 1
        if '-v' in argv:
            print('  %4d %08x %-26s %5d words  R13 %s' % (i, pc, dname, w, p.r.get(0x13)))
        if '--trace-at' in argv and str(i) in argv[argv.index('--trace-at') + 1].split(','):
            print('  -- instruction %d (%s at %08x):' % (i, dname, pc))
            print_cycles(p.cycles)
        npc = RC.held_npc(p, pc)    # before the cycles are dropped (END_WORD_R04)
        del p.trace[:]
        del p.cycles[:]
        del p.writes[:]
    print('  held-only instructions run: %d; kinds: %s' % (
        sum(kinds.values()), ', '.join('%s %d' % kv for kv in sorted(kinds.items(), key=lambda kv: -kv[1]))))


EM1_WORDS = (0x4475, 0x4476, 0x4477, 0x4479, 0x4677, 0x4582, 0x461d, 0x4042, 0x4043,
             0x410d, 0x4113, 0x4114, 0x1f35, 0x1a50, 0x1a51, 0x1a52, 0x2440, 0x2442,
             0x3364, 0x2225, 0x1c22, 0x1c24)


def em1_table(argv):
    """the named fields of every word f4_ahead.md relies on (field values
    only, no microword)"""
    import pu_store
    img = pu_store.stores().kl1_wcs
    for a in EM1_WORDS:
        x = img[a]
        print('%04x  EM1 %02x  JMPF %x  CNDF %x  ALF %x' % (
            a, mekbn.field(x, 'EM1'), mekbn.field(x, 'JMPF'), mekbn.field(x, 'CNDF'),
            mekbn.field(x, 'ALF')))


def main(argv):
    F.apply_families()      # once per process (f4_count.start does the same)
    for i, a in enumerate(argv):
        if a == '--preset':
            for nm in argv[i + 1].split(','):
                apply_preset(nm)
        if a.startswith('--jr6='):
            JR6_WORDS.update(int(w, 16) for w in a.split('=', 1)[1].split(','))
        if a.startswith('--words='):
            # --words=SET:hex,hex  a proposal: those words added to pu.SET for this probe
            name, ws = a.split('=', 1)[1].split(':')
            getattr(PU, name).update(int(w, 16) for w in ws.split(','))
    if JR6_WORDS:
        _install_jr6()
    what = argv[1] if len(argv) > 1 else 'all'
    if what == 'em1':
        return em1_table(argv)
    if what in ('raise', 'all'):
        raise_cases(argv)
    if what in ('rvwd', 'all'):
        rvwd_cases(argv)
    if what in ('mrp', 'all'):
        mrp_cases(argv)
    if what == 'beyond':
        beyond(argv)
    if what in ('mrp-pimf', 'all'):
        mrp_compare(argv)
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
