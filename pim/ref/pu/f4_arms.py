#!/usr/bin/env python3
"""F4 fourth milestone (docs/pu_fast_plan.md F4; ref/pu/readme/f4.md "F4,
fourth milestone"): the guard and data arms pimf took from the distinct
sweep's MODEL-STARTED segments, each laid as a SYNTHETIC pre-state on the
carried boot0 run and run on the held words and on pimf, compared at the
boundary (f4_count.syn_run: R, A, the written cells, W1f, istr, the flags,
the next pc).

    python3 ref/pu/f4_arms.py                     the cases, pinned (ARMS_PINNED)
    python3 ref/pu/f4_arms.py --inject NAME       one pimf / set-up injection
    python3 ref/pu/f4_arms.py --injections        each injection in its own
                                                  process: the cases off their
                                                  pins must be the pinned set

Labels: the pre-states are SYNTHETIC (OURS cells at f4_count.SYN_FREE + ..,
the instruction cell laid at boot0's instruction ARMS_AT); the arms are
OBSERVED on MODEL-STARTED segments (f4.md); these cases make each arm a
pinned, discriminated check without the census route (11 GB, pypy3).
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import f4_count as F  # noqa: E402

ST = F.ST
pimf = F.pimf
SU = F.SU
M32 = 0xffffffff
ARMS_AT = 71            # boot0's instruction 71 (string_operation's), as --string-ops
PC = 0xe0002372         # its address: the instruction cell the cases replace
B = F.SYN_FREE + 0x1000  # the cases' own cells (OURS)

INT, ATOM, LIST, REF, UNDF, HOOK = ST.INT, ST.ATOM, ST.LIST, ST.REF, ST.UNDF, ST.HOOK
REFx, LISTx, ATOMx = REF | 1, LIST | 1, ATOM | 1
STRG, STRGx = ST.STRG, ST.STRGx
VECT0 = ST.VECT0
VECT, VDESC, COD = ST.VECT, ST.VDESC, ST.COD


def vect(n, mrb=False):
    return VECT0 + 2 * n + (1 if mrb else 0)


_OPS = {}


def ins(name, x=0, y=0, z=0):
    """the instruction cell of the decode table's entry `name`"""
    if not _OPS:
        for (tag, op), (nm, _b, _f) in pimf.decode_table().items():
            _OPS[nm] = (tag, op)
    tag, op = _OPS[name]
    return (tag, op << 24 | x << 16 | y << 8 | z)


def case(name, instr, an=None, mem=None, r=None, extra=None, flags=None):
    """-> (name, fn) for f4_count.syn_run"""
    def fn(_an, _mem):
        out = {('M', PC): instr}
        for k, v in (an or {}).items():
            out[('A', k)] = v
        for k, v in (mem or {}).items():
            out[('M', k)] = v
        for k, v in (r or {}).items():
            out[('R', k)] = v
        for i, v in enumerate(extra or ()):
            out[('M', PC + 1 + i)] = v
        return out
    return (name, fn, flags or {})


c1, c2, c3, c4 = B, B + 0x10, B + 0x20, B + 0x30
LBL = 5                     # a label offset (pc + 2 + 5)


def cases():
    out = []
    # switch_on_non_atom (guards.switch_on_non_atom_32f6)
    out += [
        case('sona_atom', ins('switch_on_non_atom', 0, 0, LBL), {0: (ATOM, 7)}),
        case('sona_refo_atom', ins('switch_on_non_atom', 0, 0, LBL), {0: (REF, c1)}, {c1: (ATOM, 7)}),
        case('sona_refo_vect2x', ins('switch_on_non_atom', 0, 0, LBL), {0: (REF, c1)},
             {c1: (vect(2, True), c2)}),
        case('sona_refo_unbound', ins('switch_on_non_atom', 0, 0, LBL), {0: (REF, c1)}, {c1: (UNDF, 0)}),
        case('sona_refx_atom', ins('switch_on_non_atom', 0, 0, LBL), {0: (REFx, c1)}, {c1: (ATOM, 7)}),
        case('sona_refx_int', ins('switch_on_non_atom', 0, 0, LBL), {0: (REFx, c1)}, {c1: (INT, 3)}),
        case('sona_refx_vect4x', ins('switch_on_non_atom', 0, 0, LBL), {0: (REFx, c1)},
             {c1: (vect(4, True), c2)}),
    ]
    # switch_on_non_integer
    out += [
        case('sonx_refx_vect5x', ins('switch_on_non_integer', 0, 0, LBL), {0: (REFx, c1)},
             {c1: (vect(5, True), c2)}),
        case('sonx_refo_vect5x', ins('switch_on_non_integer', 0, 0, LBL), {0: (REF, c1)},
             {c1: (vect(5, True), c2)}),
        case('sonx_refo_unbound', ins('switch_on_non_integer', 0, 0, LBL), {0: (REF, c1)},
             {c1: (UNDF, 0)}),
        case('sonx_refx_unbound', ins('switch_on_non_integer', 0, 0, LBL), {0: (REFx, c1)},
             {c1: (UNDF, 0)}),
    ]
    # switch_on_constant: two pairs {ATOM 9, fail 0x20 | off 1}, {INT 3, off 5}
    tab = [(ATOM, 9), (INT, 0x200001), (INT, 3), (INT, 0x1e0005)]
    out += [
        case('soc_match', ins('switch_on_constant', 0, 0, 2), {0: (INT, 3)}, extra=tab),
        case('soc_nomatch', ins('switch_on_constant', 0, 0, 2), {0: (INT, 4)}, extra=tab),
        case('soc_refo_atom', ins('switch_on_constant', 0, 0, 2), {0: (REF, c1)}, {c1: (ATOM, 9)},
             extra=tab),
        case('soc_refo_unbound', ins('switch_on_constant', 0, 0, 2), {0: (REF, c1)}, {c1: (UNDF, 0)},
             extra=tab),
        case('soc_refx_atom', ins('switch_on_constant', 0, 0, 2), {0: (REFx, c1)}, {c1: (ATOM, 9)},
             extra=tab),
        case('soc_refx_int_nomatch', ins('switch_on_constant', 0, 0, 2), {0: (REFx, c1)},
             {c1: (INT, 4)}, extra=tab),
        case('soc_refx_unbound', ins('switch_on_constant', 0, 0, 2), {0: (REFx, c1)}, {c1: (UNDF, 0)},
             extra=tab),
        case('soc_vect2x', ins('switch_on_constant', 0, 0, 2), {0: (vect(2, True), c2)}, extra=tab),
    ]
    # switch_on_non_vector x, y; the next cell the label offset
    sonv = [(INT, 7)]
    long_v = {c2: (VDESC, c2 + 3), c2 + 1: (INT, 4), c2 + 2: (INT, 4)}
    out += [
        case('sonv_vect0', ins('switch_on_non_vector', 0, 5), {0: (VECT0, 0)}, extra=sonv),
        case('sonv_refo_vect0', ins('switch_on_non_vector', 0, 5), {0: (REF, c1)}, {c1: (VECT0, 0)},
             extra=sonv),
        case('sonv_refx_vect0', ins('switch_on_non_vector', 0, 5), {0: (REFx, c1)}, {c1: (VECT0, 0)},
             extra=sonv),
        case('sonv_refo_vect2x', ins('switch_on_non_vector', 0, 5), {0: (REF, c1)},
             {c1: (vect(2, True), c3)}, extra=sonv),
        case('sonv_refx_vect4o', ins('switch_on_non_vector', 0, 5), {0: (REFx, c1)},
             {c1: (vect(4), c3)}, extra=sonv),
        case('sonv_long', ins('switch_on_non_vector', 0, 5), {0: (VECT, c2)}, long_v, extra=sonv),
        case('sonv_refo_long', ins('switch_on_non_vector', 0, 5), {0: (REF, c1)},
             {**long_v, c1: (VECT, c2)}, extra=sonv),
    ]
    # wait_integer, wait_atom
    out += [
        case('wint_refo_match', ins('wait_integer', 0, 0, 1), {0: (REF, c1)}, {c1: (INT, 1)}),
        case('wint_refo_fail', ins('wait_integer', 0, 0, 3), {0: (REF, c1)}, {c1: (INT, 1)}),
        case('wint_refx_match', ins('wait_integer', 0, 0, 0), {0: (REFx, c1)}, {c1: (INT, 0)}),
        case('wint_refo_unbound', ins('wait_integer', 0, 0, 1), {0: (REF, c1)}, {c1: (UNDF, 0)}),
        case('wint_neg_fail', ins('wait_integer', 0, 0xff, 0xff), {0: (INT, 0x68e)}),
        case('watom_refo', (0x23, 0x80 << 24 | 9), {0: (REF, c1)}, {c1: (ATOM, 9)}),
    ]
    # wait_vector_N[02] x
    out += [
        case('wvn_vect2x', ins('wait_vector_N[02]', 0), {0: (vect(2, True), c3)}),
        case('wvn_refo_vect2x', ins('wait_vector_N[02]', 0), {0: (REF, c1)}, {c1: (vect(2, True), c3)}),
        case('wvn_refo_vect2o', ins('wait_vector_N[02]', 0), {0: (REF, c1)}, {c1: (vect(2), c3)}),
        case('wvn_refx_vect2x', ins('wait_vector_N[02]', 0), {0: (REFx, c1)}, {c1: (vect(2, True), c3)}),
        case('wvn_refo_unbound', ins('wait_vector_N[02]', 0), {0: (REF, c1)}, {c1: (UNDF, 0)}),
        case('wvn_refx_unbound', ins('wait_vector_N[02]', 0), {0: (REFx, c1)}, {c1: (UNDF, 0)}),
        case('wvn_vect3x_mismatch', ins('wait_vector_N[02]', 0), {0: (vect(3, True), c3)}),
        case('wvn_vect3o_mismatch', ins('wait_vector_N[02]', 0), {0: (vect(3), c3)}),
        case('wvn4_vect3x_mismatch', ins('wait_vector_N[04]', 0), {0: (vect(3, True), c3)}),
    ]
    # wait
    out += [
        case('wait_refo_strgx', ins('wait', 0), {0: (REF, c1)}, {c1: (STRGx, c3)}),
        case('wait_refo_vect3x', ins('wait', 0), {0: (REF, c1)}, {c1: (vect(3, True), c3)}),
        case('wait_refo_int', ins('wait', 0), {0: (REF, c1)}, {c1: (INT, 5)}),
        case('wait_refx_hook', ins('wait', 0), {0: (REFx, c1)}, {c1: (HOOK, c4)}),
        case('wvalue_int_eq', ins('wait_value', 0, 1), {0: (INT, 1), 1: (INT, 1)}),
        case('wvalue_int_ne', ins('wait_value', 0, 1), {0: (INT, 0), 1: (INT, 1)}),
    ]
    # collect_value, collect_list
    out += [
        case('cval_listo', ins('collect_value', 0), {0: (LIST, c3)}),
        case('cval_vect1o', ins('collect_value', 0), {0: (vect(1), c3)}),
        case('cval_vect6o', ins('collect_value', 0), {0: (vect(6), c3)}),
        case('cval_refo_unbound', ins('collect_value', 0), {0: (REF, c1)}, {c1: (UNDF, 0)}),
        case('cval_refo_strgx', ins('collect_value', 0), {0: (REF, c1)}, {c1: (STRGx, c3)}),
        case('clist_listx', ins('collect_list', 0), {0: (LISTx, c3)}),
    ]
    # put_nil, get_nil, read_eagerly, put_atom (no family: A0)
    out += [
        case('put_nil', ins('put_nil', 2), {2: (INT, 9)}),
        case('get_nil_refo', ins('get_nil', 2), {2: (REF, c1)}, {c1: (UNDF, 0)}),
        case('read_eagerly', ins('read_eagerly')),
        case('put_atom_a0', (0x23, 0x40 << 24 | 0x1234), {0: (INT, 1)}),
    ]
    # read_variable_without_deref x: R02 the structure
    for nm, sp, cell in (('rvwd_listo_refo', LIST, (REF, c1)), ('rvwd_listo_int', LIST, (INT, 4)),
                         ('rvwd_listx_refo', LISTx, (REF, c1)), ('rvwd_listx_listo', LISTx, (LIST, c3)),
                         ('rvwd_listx_refx', LISTx, (REFx, c1)), ('rvwd_listx_vect4x', LISTx, (vect(4, True), c3)),
                         ('rvwd_listo_refo_bound', LIST, (REF, c2))):
        out.append(case(nm, ins('read_variable_without_deref', 3), {3: (INT, 0)},
                        {c4: cell, c1: (UNDF, 0), c2: (INT, 6)}, r={2: (sp, c4)}))
    # get_value's wake: A0 a REFo to {HOOKo, g}, g's link nil, cell 13 R12
    g = B + 0x100
    rec = {g + i: (INT, 0) for i in range(16)}
    rec[g] = (pimf.GOAL, 2)
    rec[g + 12] = (COD, PC)
    rec[g + 15] = ST.NIL
    out += [
        case('gv_var_refx_list', ins('get_value', 0, 1), {0: (REF, c1), 1: (REFx, c2)},
             {c1: (UNDF, 0), c2: (LIST, c3)}),
        case('gv_var_refx_int', ins('get_value', 0, 1), {0: (REF, c1), 1: (REFx, c2)},
             {c1: (UNDF, 0), c2: (INT, 7)}),
    ]
    out.append(case('gv_wake', ins('get_value', 0, 1), {0: (REF, c1), 1: (INT, 5)},
                    {**rec, c1: (HOOK, g)}, flags={'g13': g + 13}))
    return out


# OBSERVED 2026-12-08: every case 'equal' but these
ARMS_PINNED = {'soc_refo_atom': 'pimf-stop'}   # the open MAR2 free
ARMS_N = 67


def run():
    import copy  # noqa: F401
    cs = cases()
    fns = []
    for name, fn, fl in cs:
        if 'g13' in fl:
            # the woken goal's cell 13 := R12 as the carried state holds it
            def wrap(an, mem, fn=fn, at=fl['g13']):
                out = fn(an, mem)
                out[('M', at)] = F._LAST_RUN[0][1].s.r[0x12]
                return out
            fns.append((name, wrap))
        else:
            fns.append((name, fn))
    return F.syn_run(ARMS_AT, fns)


def check():
    res = run()
    cnt = {}
    off = []
    for name, outcome, detail in res:
        cnt[outcome] = cnt.get(outcome, 0) + 1
        want = ARMS_PINNED.get(name, 'equal')
        if outcome != want:
            off.append(name)
        print('%-4s %-20s %-10s %s' % ('ok' if outcome == want else 'FAIL', name, outcome, detail[:160]))
    ok = not off and len(res) == ARMS_N
    print('cases off their pins: %s' % (' '.join(off) or 'none'))
    print('f4_arms (SYNTHETIC at boot0 instruction %d; the fourth milestone\'s arms): %d cases, %s: %s'
          % (ARMS_AT, len(res), ', '.join('%s %d' % kv for kv in sorted(cnt.items())),
             'PASS' if ok else 'FAIL'))
    return 0 if ok else 1


# --injections: each name -> the cases that must leave their pins
# (OBSERVED 2026-12-08).  'pimf:' names go to pimf.INJECTED, 'setup:' ones
# switch a set-up reading off.
INJECT = {
    'pimf:sona_ref_off': ('sona_refo_atom', 'sona_refo_unbound', 'sona_refo_vect2x', 'sona_refx_atom', 'sona_refx_int', 'sona_refx_vect4x'),
    'pimf:sonx_ref_off': ('sonx_refo_unbound', 'sonx_refo_vect5x', 'sonx_refx_unbound', 'sonx_refx_vect5x'),
    'pimf:soc_else_off': ('soc_nomatch', 'soc_refx_int_nomatch', 'soc_vect2x'),
    'pimf:sonv_ref_keep_off': ('sonv_refo_vect2x',),
    'pimf:sonv_vect0_off': ('sonv_refo_vect0', 'sonv_refx_vect0', 'sonv_vect0'),
    'pimf:sonv_long_off': ('sonv_long', 'sonv_refo_long'),
    'pimf:wait_ref_off': ('watom_refo', 'wint_refo_fail', 'wint_refo_match', 'wint_refo_unbound', 'wint_refx_match', 'wvn_refo_unbound', 'wvn_refo_vect2o', 'wvn_refo_vect2x', 'wvn_refx_unbound', 'wvn_refx_vect2x'),
    'pimf:wait_ref_keep': ('wait_refo_strgx', 'wait_refo_vect3x', 'watom_refo', 'wint_refo_fail', 'wint_refo_match', 'wint_refx_match', 'wvn_refo_vect2o'),
    'pimf:wait_int_neg_off': ('wint_neg_fail',),
    'pimf:wait_hooked_off': ('wait_refx_hook',),
    'pimf:wait_value_int_off': ('wvalue_int_eq', 'wvalue_int_ne'),
    'pimf:wait_vect_pass_off': ('wvn_refo_vect2o', 'wvn_refo_vect2x', 'wvn_refx_vect2x', 'wvn_vect2x'),
    'pimf:collect_value_off': ('cval_listo', 'cval_refo_strgx', 'cval_refo_unbound', 'cval_vect1o', 'cval_vect6o'),
    'pimf:collect_listx_off': ('clist_listx',),
    'pimf:get_nil_off': ('get_nil_refo',),
    'pimf:put_atom_none': ('put_atom_a0',),
    'pimf:rvwd_marked_off': ('rvwd_listx_listo', 'rvwd_listx_refo'),
    'pimf:gv_wake_off': ('gv_wake',),
    'pimf:kept_free': ('wait_refo_strgx', 'wait_refo_vect3x', 'wvn_refo_vect2x', 'wvn_refx_vect2x'),
    'pimf:soc_no_deref': ('soc_refo_atom', 'soc_refo_unbound', 'soc_refx_atom', 'soc_refx_int_nomatch',
                          'soc_refx_unbound'),
    'setup:soc_no_deref': ('soc_refo_unbound', 'soc_refx_atom', 'soc_refx_int_nomatch',
                           'soc_refx_unbound'),
    'pimf:rvwd_no_writeback': ('rvwd_listx_listo', 'rvwd_listx_refo'),
    'pimf:rvwd_deref': ('rvwd_listo_refo_bound',),
    'pimf:wvn_mrb_alt_off': ('wvn_vect3x_mismatch', 'wvn4_vect3x_mismatch'),
    'pimf:gv_refx_value_off': ('gv_var_refx_list',),
    'setup:collect_other_row_entry': ('clist_listx',),
    'setup:read_eagerly_form_off': ('read_eagerly',),
}


def inject(name):
    kind, n = name.split(':', 1)
    if kind == 'pimf':
        pimf.INJECTED.add(n)
    elif n == 'collect_other_row_entry':
        SU.COLLECT_OTHER_ROW = None
    elif n == 'soc_no_deref':
        SU.X_TDAR_DEREF.discard('switch_on_constant')
    elif n == 'read_eagerly_form_off':
        SU.FORMS.pop('read_eagerly', None)
    else:
        raise SystemExit('f4_arms: no injection %s' % name)


def injections():
    import subprocess
    from concurrent.futures import ThreadPoolExecutor
    bad = 0

    def one(name):
        return subprocess.run([sys.executable, os.path.abspath(__file__), '--inject', name],
                              capture_output=True, text=True)
    with ThreadPoolExecutor(int(os.environ.get('F4_JOBS', '3'))) as ex:
        runs = list(ex.map(one, INJECT))
    for (name, want), r in zip(INJECT.items(), runs):
        off = re.findall(r'^cases off their pins: (.*)$', r.stdout, re.M)
        got = tuple(sorted(off[0].replace('none', '').split())) if off else ('CRASH',)
        ok = got == tuple(sorted(want))
        bad += not ok
        print('%s %-30s %s%s' % ('ok  ' if ok else 'FAIL', name, ' '.join(got) or 'none',
                                 '' if ok else ' (pinned %s)' % ' '.join(want)))
    print('f4_arms injections: %d, %d as pinned: %s' % (len(INJECT), len(INJECT) - bad,
                                                         'PASS' if not bad else 'FAIL'))
    return 1 if bad else 0


def main(argv):
    if '--injections' in argv:
        return injections()
    if '--inject' in argv:
        inject(argv[argv.index('--inject') + 1])
    return check()


if __name__ == '__main__':
    sys.exit(main(sys.argv))
