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

Since the fourth milestone the fifth's and sixth's arms are here too; the
sixth's (f4.md "F4, sixth milestone"): the two-noting suspend (st*,
st_dup_*), one noting on an MHOOKed variable (one_mhook_*, one_mh_older_*),
the wake through MHOOK (gv_mh*, gbv_mh, gat_mh, gv_ring3, gv_two_mh, ..;
gv_mh_mid held-stop at 0ab8), the guards / read_variable / the marked
moves on an MHOOKed variable (*_mh_o / *_mh_x), read_eagerly's walk
(re*), the module walk's R03 (eex_walk_*), set_marked_variable (smvar*).
OBSERVED 2026-12-09: 251 cases, 240 equal, 11 held-stop; 65 injections,
each failing only its pinned cases.
The seventh's (f4.md "F4, seventh milestone"): put_vector by size (pv_7
.. pv_100; pv_100 held-stop, (10 : c) empty), the middle unlink
(gv_mh_mid now equal), switch_on_non_list through a REF to a LIST
(sonl_refo_listx, sonl_refx_*), collect_value of VECT0o / a REFo to an
MHOOK (cval_vect0o, cval_refo_mhook), set_vector_element on an MRB-on
vector (sve_*x: pimf-stop, the real states copy; f4.md), get_value's REFo
free against a hooked variable (gv_refo_listo_mh, gv_mh_refo_listo).
OBSERVED 2026-12-09: 276 cases, 260 equal, 11 held-stop, 5 pimf-stop; 74
injections, each failing only its pinned cases.
The tenth's (f4.md "F4, tenth milestone"): read_variable_without_deref's
column-5 table under a shared structure (rvwd_listx_strgo .. _atomx;
atomx held-stop, the trap), get_value on two variables (gv_vv, gv_vv_same,
gv_hook_var, gv_var_hook); pv_17 / pv_32 now {VDESC, body}.
OBSERVED 2026-12-09: 291 cases, 274 equal, 12 held-stop, 5 pimf-stop; 84
injections, each failing only its pinned cases.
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
HOOKx = HOOK | 1
REFx, LISTx, ATOMx = REF | 1, LIST | 1, ATOM | 1
STRG, STRGx = ST.STRG, ST.STRGx
VECT0 = ST.VECT0
VECT, VDESC, COD = ST.VECT, ST.VDESC, ST.COD


# F4 twenty-second milestone (owner decision 32): the REFx -> INTo triple is
# laid only here (SYNTHETIC, f4_arms pmv_refx_into); the counted run's
# triples are f4_count F4_SETUP 'odpf0_refx_*'.  Added in run(), not at
# import, so f4_ahead (which imports this module) does not carry it
PMV_REFX_INTO = ('put_marked_value', REFx, INT)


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


def case(name, instr, an=None, mem=None, r=None, extra=None, flags=None, fl=None, dyn=None, w=None):
    """-> (name, fn) for f4_count.syn_run (dyn: mem -> more cells to lay;
    w: W registers, the held words' only)"""
    def fn(_an, _mem):
        out = {('M', PC): instr}
        for k, v in (w or {}).items():
            out[('W', k)] = v
        for k, v in (dyn(_mem) if dyn else {}).items():
            out[('M', k)] = v
        for k, v in (fl or {}).items():
            out[('F', k)] = v
        for k, v in (an or {}).items():
            out[('A', k)] = v
        for k, v in (mem or {}).items():
            out[('M', k)] = v
        for k, v in (r or {}).items():
            out[('R', k)] = v(_mem) if callable(v) else v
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
        # F4 fifth milestone: the MAR2 free (setup.S_TAG_MAR2)
        case('sona_refo_int', ins('switch_on_non_atom', 0, 0, LBL), {0: (REF, c1)}, {c1: (INT, 3)}),
        case('sona_refo_listo', ins('switch_on_non_atom', 0, 0, LBL), {0: (REF, c1)}, {c1: (LIST, c3)}),
        case('sonx_refo_atom', ins('switch_on_non_integer', 0, 0, LBL), {0: (REF, c1)}, {c1: (ATOM, 7)}),
        case('sonl_refo_atom', ins('switch_on_non_list', 0, 0, LBL), {0: (REF, c1)}, {c1: (ATOM, 7)}),
        case('sonl_refo_int', ins('switch_on_non_list', 0, 0, LBL), {0: (REF, c1)}, {c1: (INT, 2)}),
        # F4 seventh milestone: a REFo to a LISTx (the distinct sweep's top
        # GAP, 69 segments), the REFo's cell MRB on / off
        case('sonl_refo_listx', ins('switch_on_non_list', 0, 0, LBL), {0: (REF, c1)},
             {c1: (LISTx, c3)}),
        case('sonl_refx_listx', ins('switch_on_non_list', 0, 0, LBL), {0: (REFx, c1)},
             {c1: (LISTx, c3)}),
        case('sonl_refx_listo', ins('switch_on_non_list', 0, 0, LBL), {0: (REFx, c1)},
             {c1: (LIST, c3)}),
        case('sonl_refo_klb', ins('switch_on_non_list', 0, 0, LBL), {0: (REF, c1)},
             {c1: (0x23, 0x400101db)}),
    ]
    # F4 seventh milestone: put_vector x, n (the general form, n >= 7)
    out += [case('pv_%d' % n, (0x23, 0x3f << 24 | 2 << 16 | n), {})
            for n in (7, 8, 9, 10, 11, 12, 13, 14, 16, 17, 32, 100)]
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
        case('soc_refo_int', ins('switch_on_constant', 0, 0, 2), {0: (REF, c1)}, {c1: (INT, 3)},
             extra=tab),
        case('soc_refo_int_nomatch', ins('switch_on_constant', 0, 0, 2), {0: (REF, c1)},
             {c1: (INT, 4)}, extra=tab),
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
        case('watom_refx_hooked', (0x23, 0x82 << 24 | 9), {2: (REFx, c1)}, {c1: (HOOK, c4)}),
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
        case('wait_refo_atom', ins('wait', 0), {0: (REF, c1)}, {c1: (ATOM, 5)}),
        # R19 left with the REFo tag by a switch row's free: the stamp is VECT0x
        case('wait_refo_int_r19refo', ins('wait', 0), {0: (REF, c1)}, {c1: (INT, 5)}, r={0x19: (REF, c4)}),
        case('wmv_refo_listo_r19refo', ins('write_marked_value', 0), {0: (REF, c1)}, {c1: (LIST, c3)},
             r={2: (LIST, c2), 0x19: (REF, c4)}),
        case('wait_refo_strgo', ins('wait', 0), {0: (REF, c1)}, {c1: (STRG, c3)}),
        case('wait_refx_hook', ins('wait', 0), {0: (REFx, c1)}, {c1: (HOOK, c4)}),
        case('wvalue_int_eq', ins('wait_value', 0, 1), {0: (INT, 1), 1: (INT, 1)}),
        case('wvalue_int_ne', ins('wait_value', 0, 1), {0: (INT, 0), 1: (INT, 1)}),
    ]
    # collect_value, collect_list
    out += [
        case('cval_listo', ins('collect_value', 0), {0: (LIST, c3)}),
        case('cval_vect1o', ins('collect_value', 0), {0: (vect(1), c3)}),
        case('cval_vect6o', ins('collect_value', 0), {0: (vect(6), c3)}),
        # F4 seventh milestone: the distinct sweep's collect_value GAPs
        case('cval_vect0o', ins('collect_value', 0), {0: (VECT0, 0)}),
        case('cval_refo_mhook', ins('collect_value', 0), {0: (REF, c1)},
             {c1: (ST.MHOOK, c3), c3: (ST.DREF, c1), c3 + 1: ST.NIL, c3 + 2: (HOOK, c4),
              c3 + 3: (ST.MHOOK, c3)}),
        # set_vector_element on a vector with its MRB on (the copy arm)
        case('sve_vect3x', ins('set_vector_element', 0, 1, 2), {0: (vect(3, True), c1), 1: (INT, 1),
             2: (INT, 9)}, {c1: (INT, 4), c1 + 1: (INT, 5), c1 + 2: (INT, 6)},
             extra=[(0, 3 << 24 | 4 << 16)]),
        case('sve_vect1x', ins('set_vector_element', 0, 1, 2), {0: (vect(1, True), c1), 1: (INT, 0),
             2: (INT, 9)}, {c1: (INT, 4)}, extra=[(0, 3 << 24 | 4 << 16)]),
        case('sve_vect2x', ins('set_vector_element', 0, 1, 2), {0: (vect(2, True), c1), 1: (INT, 1),
             2: (INT, 9)}, {c1: (INT, 4), c1 + 1: (INT, 5)}, extra=[(0, 3 << 24 | 4 << 16)]),
        case('sve_vect6x', ins('set_vector_element', 0, 1, 2), {0: (vect(6, True), c1), 1: (INT, 5),
             2: (INT, 9)}, {c1 + k: (INT, k) for k in range(6)}, extra=[(0, 3 << 24 | 4 << 16)]),
        case('sve_vectx', ins('set_vector_element', 0, 1, 2), {0: (VECT | 1, c2), 1: (INT, 2),
             2: (INT, 9)}, {c2: (VDESC, c1), c2 + 1: (INT, 8), c2 + 2: (INT, 8),
                            **{c1 + k: (INT, k) for k in range(8)}}, extra=[(0, 3 << 24 | 4 << 16)]),
        case('sve_vect3o', ins('set_vector_element', 0, 1, 2), {0: (vect(3), c1), 1: (INT, 1),
             2: (INT, 9)}, {c1: (INT, 4), c1 + 1: (INT, 5), c1 + 2: (INT, 6)},
             extra=[(0, 3 << 24 | 4 << 16)]),
        case('cval_refo_unbound', ins('collect_value', 0), {0: (REF, c1)}, {c1: (UNDF, 0)}),
        case('cval_refo_strgx', ins('collect_value', 0), {0: (REF, c1)}, {c1: (STRGx, c3)}),
        case('clist_listx', ins('collect_list', 0), {0: (LISTx, c3)}),
        case('cval_refo_int', ins('collect_value', 0), {0: (REF, c1)}, {c1: (INT, 8)}),
        case('cval_refo_atom', ins('collect_value', 0), {0: (REF, c1)}, {c1: (ATOM, 8)}),
        case('cval_refo_listo', ins('collect_value', 0), {0: (REF, c1)}, {c1: (LIST, c3)}),
    ]
    # F4 fifth milestone: set_marked_value / put_marked_value /
    # write_marked_value on other tags (A[y] / A[x] held directly or a REFo)
    for t, nm, val in ((ATOM, 'atomo', (ATOM, 5)), (STRGx, 'strgx', (STRGx, c3)),
                       (LISTx, 'listx', (LISTx, c3)), (LIST, 'listo', (LIST, c3)),
                       (vect(2, True), 'vect2x', (vect(2, True), c3)), (vect(2), 'vect2o', (vect(2), c3)),
                       (STRG, 'strgo', (STRG, c3)), (INT | 1, 'intx', (INT | 1, 4)),
                       (0, 'vect1o', (vect(1), c3)), (0, 'vect1x', (vect(1, True), c3)),
                       (0, 'vect3o', (vect(3), c3)), (0, 'vect4o', (vect(4), c3)),
                       (0, 'vect5o', (vect(5), c3)), (0, 'vect6o', (vect(6), c3)),
                       (0, 'vecto', (VECT, c3)), (0, 'vectx', (VECT | 1, c3))):
        out.append(case('smv_' + nm, ins('set_marked_value', 2, 0), {0: val}))
        out.append(case('pmv_' + nm, ins('put_marked_value', 1, 0), {0: val}))
        out.append(case('wmv_' + nm, ins('write_marked_value', 0), {0: val}, r={2: (LIST, c2)}))
    out += [
        case('smv_refo_unbound', ins('set_marked_value', 2, 0), {0: (REF, c1)}, {c1: (UNDF, 0)}),
        case('pmv_refo_unbound', ins('put_marked_value', 1, 0), {0: (REF, c1)}, {c1: (UNDF, 0)}),
        case('wmv_refo_unbound', ins('write_marked_value', 0), {0: (REF, c1)}, {c1: (UNDF, 0)},
             r={2: (LIST, c2)}),
        case('wmv_refx_unbound', ins('write_marked_value', 0), {0: (REFx, c1)}, {c1: (UNDF, 0)},
             r={2: (LIST, c2)}),
        case('smv_refo_strgx', ins('set_marked_value', 2, 0), {0: (REF, c1)}, {c1: (STRGx, c3)}),
        case('smv_refo_listo', ins('set_marked_value', 2, 0), {0: (REF, c1)}, {c1: (LIST, c3)}),
        case('pmv_refo_listo', ins('put_marked_value', 1, 0), {0: (REF, c1)}, {c1: (LIST, c3)}),
        case('wmv_refo_listo', ins('write_marked_value', 0), {0: (REF, c1)}, {c1: (LIST, c3)},
             r={2: (LIST, c2)}),
        case('pmv_refo_strgx', ins('put_marked_value', 1, 0), {0: (REF, c1)}, {c1: (STRGx, c3)}),
        # F4 twenty-second milestone (owner decision 32, setup.ODPF0_REFX_ROW):
        # put_marked_value on a REFx, the other row 327c.  To a HOOKo (the
        # boot/0 66757 shape) and, SYNTHETIC only, to an INTo, where the
        # rival row 0 (the freeing walk) frees the shared cell onto R19
        case('pmv_refx_hooko', ins('put_marked_value', 1, 0), {0: (REFx, c1)}, {c1: (HOOK, c2)}),
        case('pmv_refx_into', ins('put_marked_value', 1, 0), {0: (REFx, c1)}, {c1: (INT, 5)}),
        # MC-F4 (2026-12-30): write_marked_value on a REFx to an INTo, the
        # other row (f4_count odpf0_refx_wmv_into; the sweep's row, census 3660)
        case('wmv_refx_into', ins('write_marked_value', 0), {0: (REFx, c1)}, {c1: (INT, 5)},
             r={2: (LIST, c2)}),
        # MC-F4 (2026-12-30), the sweep's pimf rows (shapes as the segments'
        # held effects: census 200707573, 200853491, 201153280, 193124594)
        case('smv_refx2_undf', ins('set_marked_value', 2, 0), {0: (REFx, c1)},
             {c1: (REFx, c4), c4: (UNDF, 0)}),
        case('smv_refx_listo', ins('set_marked_value', 2, 0), {0: (REFx, c1)}, {c1: (LIST, c3)}),
        case('smv_refx_strgx', ins('set_marked_value', 2, 0), {0: (REFx, c1)}, {c1: (STRGx, c3)}),
        case('wmv_refx2_atomo', ins('write_marked_value', 0), {0: (REFx, c1)},
             {c1: (REFx, c4), c4: (ATOM, 7)}, r={2: (LIST, c2)}),
        case('wmv_refx_listo', ins('write_marked_value', 0), {0: (REFx, c1)}, {c1: (LIST, c3)},
             r={2: (LIST, c2)}),
        case('wmv_refx_vect3o', ins('write_marked_value', 0), {0: (REFx, c1)}, {c1: (vect(3), c3)},
             r={2: (LIST, c2)}),
        # read_variable on a shared structure (R02 MRB on), the ends of the
        # sweep's 227-segment row (pimf structs.RV_SHARED_MCF4)
        case('rvs_vect4x', ins('read_variable', 3), {3: (INT, 0)}, {c2: (vect(4, True), c3)},
             r={2: (LISTx, c2)}),
        case('rvs_refo_vectx', ins('read_variable', 3), {3: (INT, 0)},
             {c2: (REF, c1), c1: (VECT | 1, c3)}, r={2: (LISTx, c2)}),
        case('rvs_refo_code', ins('read_variable', 3), {3: (INT, 0)},
             {c2: (REF, c1), c1: (COD, 0x1234)}, r={2: (LISTx, c2)}),
        case('rvs_refx_mhook', ins('read_variable', 3), {3: (INT, 0)},
             {c2: (REFx, c1), c1: (0x0c, c4)}, r={2: (LISTx, c2)}),
        case('wvn3_refx_vect3o', ins('wait_vector_N[03]', 0), {0: (REFx, c1)}, {c1: (vect(3), c3)}),
        case('sonl_refx_refo_listo', ins('switch_on_non_list', 0, 0, LBL), {0: (REFx, c1)},
             {c1: (REF, c4), c4: (LIST, c3)}),
        case('sonl_refx_refo_atomo', ins('switch_on_non_list', 0, 0, LBL), {0: (REFx, c1)},
             {c1: (REF, c4), c4: (ATOM, 7)}),
        case('sonl_refx_refo_vect4o', ins('switch_on_non_list', 0, 0, LBL), {0: (REFx, c1)},
             {c1: (REF, c4), c4: (vect(4), c3)}),
        case('watom_refo_atomx', (0x23, 0x80 << 24 | 9), {0: (REF, c1)}, {c1: (ATOMx, 9)}),
        case('watom_refx_atomo_fail', (0x23, 0x81 << 24 | 9), {1: (REFx, c1)}, {c1: (ATOM, 8)}),
        case('wvect_refx_longo', ins('wait_vector', 0, 0, 4), {0: (REFx, c1)},
             {c1: (VECT, c2), c2: (VDESC, c2 + 3), c2 + 1: (INT, 4), c2 + 2: (INT, 4)}),
        case('wmv_refo_strgx', ins('write_marked_value', 0), {0: (REF, c1)}, {c1: (STRGx, c3)},
             r={2: (LIST, c2)}),
    ]
    # put_nil, get_nil, read_eagerly, put_atom (no family: A0)
    out += [
        case('put_nil', ins('put_nil', 2), {2: (INT, 9)}),
        case('get_nil_refo', ins('get_nil', 2), {2: (REF, c1)}, {c1: (UNDF, 0)}),
        case('read_eagerly', ins('read_eagerly')),
        case('eex_cached', ins('execute_external', 2, 0, 0), extra=[(INT, 0), (ST.DREF, PC + 0x40)]),
        # a reduction's end with a noting left (the goal took another clause):
        # SUSPF reset (MCF 07, 'usage' reading: 4cc1, 4ce0 / 4ced / 4cf3, 2170)
        case('exec_suspf', ins('execute', 2, 0, LBL), r={0x17: lambda mem: (INT, mem[0xb4][1] - 1 & M32),
                                                        0x18: (REF, c1)},
             mem={c1: (UNDF, 0)}, fl={'SUSPF': True}),
        case('eex_cached_suspf', ins('execute_external', 2, 0, 0), extra=[(INT, 0), (ST.DREF, PC + 0x40)],
             r={0x17: lambda mem: (INT, mem[0xb4][1] - 1 & M32), 0x18: (REF, c1)},
             mem={c1: (UNDF, 0)}, fl={'SUSPF': True}),
        case('proceed_suspf', ins('proceed'), r={0x17: lambda mem: (INT, mem[0xb4][1] - 1 & M32),
                                                0x18: (REF, c1)},
             mem={c1: (UNDF, 0)}, fl={'SUSPF': True}),
        case('psc_listo', ins('put_structured_constant', 2, 0, 0), extra=[(INT, 0), (LIST, c3)]),
        case('psc_vect3o', ins('put_structured_constant', 2, 0, 0), extra=[(INT, 0), (vect(3), c3)]),
        case('psc_strgx', ins('put_structured_constant', 2, 0, 0), extra=[(INT, 0), (STRGx, c3)]),
        case('psc_strgo', ins('put_structured_constant', 2, 0, 0), extra=[(INT, 0), (STRG, c3)]),
        case('psc_vect1o', ins('put_structured_constant', 2, 0, 0), extra=[(INT, 0), (vect(1), c3)]),
        case('psc_vect6o', ins('put_structured_constant', 2, 0, 0), extra=[(INT, 0), (vect(6), c3)]),
        case('psc_vecto', ins('put_structured_constant', 2, 0, 0), extra=[(INT, 0), (VECT, c3)]),
        case('read_eagerly_noted', ins('read_eagerly'), mem={c1: (UNDF, 0)},
             r={0x18: (REF, c1), 0x17: lambda mem: (INT, (mem[0xb4][1] - 1) & M32)},
             fl={'SUSPF': True}),
        case('put_atom_a0', (0x23, 0x40 << 24 | 0x1234), {0: (INT, 1)}),
    ]
    # read_variable_without_deref x: R02 the structure
    for nm, sp, cell in (('rvwd_listo_refo', LIST, (REF, c1)), ('rvwd_listo_int', LIST, (INT, 4)),
                         ('rvwd_listx_refo', LISTx, (REF, c1)), ('rvwd_listx_listo', LISTx, (LIST, c3)),
                         ('rvwd_listx_refx', LISTx, (REFx, c1)), ('rvwd_listx_vect4x', LISTx, (vect(4, True), c3)),
                         ('rvwd_listo_refo_bound', LIST, (REF, c2)),
                         # F4 fifth milestone: atomic and vector elements
                         ('rvwd_listx_int', LISTx, (INT, 0)), ('rvwd_listx_atom', LISTx, (ATOM, 5)),
                         ('rvwd_listx_intx', LISTx, (INT | 1, 3)),
                         ('rvwd_listx_vect3o', LISTx, (vect(3), c3)), ('rvwd_listx_vecto', LISTx, (VECT, c3)),
                         ('rvwd_listx_vect1o', LISTx, (vect(1), c3)),
                         # F4 tenth milestone: the column-5 table's other rows
                         # (pimf structs._rvwd_row)
                         ('rvwd_listx_strgo', LISTx, (STRG, c3)), ('rvwd_listx_strgx', LISTx, (STRGx, c3)),
                         ('rvwd_listx_vect0o', LISTx, (0x10, c3)), ('rvwd_listx_vect0x', LISTx, (0x11, c3)),
                         ('rvwd_listx_vectx', LISTx, (VECT | 1, c3)), ('rvwd_listx_flto', LISTx, (0x30, 9)),
                         ('rvwd_listx_mod', LISTx, (0x27, c3)), ('rvwd_listx_cod', LISTx, (COD, c3)),
                         ('rvwd_listx_atomx', LISTx, (ATOM | 1, 5))):
        out.append(case(nm, ins('read_variable_without_deref', 3), {3: (INT, 0)},
                        {c4: cell, c1: (UNDF, 0), c2: (INT, 6)}, r={2: (sp, c4)}))
    # get_value's wake: A0 a REFo to {HOOKo, g}, g's link nil, cell 13 R12
    g = B + 0x100
    rec = {g + i: (INT, 0) for i in range(16)}
    rec[g] = (pimf.GOAL, 2)
    rec[g + 12] = (COD, PC)
    rec[g + 15] = ST.NIL
    # F4 tenth milestone: get_value on two variables (boot0 378 / 381)
    out += [
        case('gv_vv', ins('get_value', 0, 1), {0: (REF, c1), 1: (REF, c2)},
             {c1: (UNDF, 0), c2: (UNDF, 0)}),
        case('gv_vv_same', ins('get_value', 0, 1), {0: (REF, c1), 1: (REF, c1)}, {c1: (UNDF, 0)}),
        case('gv_hook_var', ins('get_value', 0, 1), {0: (REF, c1), 1: (REF, c2)},
             {**rec, c1: (HOOK, g), c2: (UNDF, 0)}),
        case('gv_var_hook', ins('get_value', 0, 1), {0: (REF, c1), 1: (REF, c2)},
             {**rec, c1: (UNDF, 0), c2: (HOOK, g)}),
    ]
    out += [
        case('gv_var_refx_list', ins('get_value', 0, 1), {0: (REF, c1), 1: (REFx, c2)},
             {c1: (UNDF, 0), c2: (LIST, c3)}),
        case('gv_var_refx_int', ins('get_value', 0, 1), {0: (REF, c1), 1: (REFx, c2)},
             {c1: (UNDF, 0), c2: (INT, 7)}),
    ]
    out += [
        case('gv_refo_var_vect', ins('get_value', 0, 1), {0: (REF, c1), 1: (VECT, c3)}, {c1: (UNDF, 0)}),
        case('gv_refo_var_int', ins('get_value', 0, 1), {0: (REF, c1), 1: (INT, 3)}, {c1: (UNDF, 0)}),
        case('gv_refo_var_listo', ins('get_value', 0, 1), {0: (REF, c1), 1: (LIST, c3)}, {c1: (UNDF, 0)}),
        case('gv_refo_vect_refo_var', ins('get_value', 0, 1), {0: (REF, c1), 1: (REF, c2)},
             {c1: (VECT, c3), c2: (UNDF, 0)}),
        case('gv_refo_int_refo_var', ins('get_value', 0, 1), {0: (REF, c1), 1: (REF, c2)},
             {c1: (INT, 9), c2: (UNDF, 0)}),
        case('gv_refo_listx_refo_var', ins('get_value', 0, 1), {0: (REF, c1), 1: (REF, c2)},
             {c1: (LIST | 1, c3), c2: (UNDF, 0)}),
        case('gv_refo_listo_refo_var', ins('get_value', 0, 1), {0: (REF, c1), 1: (REF, c2)},
             {c1: (LIST, c3), c2: (UNDF, 0)}),
        case('gv_refo_var_refo_int', ins('get_value', 0, 1), {0: (REF, c2), 1: (REF, c1)},
             {c1: (INT, 9), c2: (UNDF, 0)}),
        case('gv_refo_atom_refx_var', ins('get_value', 0, 1), {0: (REF, c1), 1: (REFx, c2)},
             {c1: (ATOM, 9), c2: (UNDF, 0)}),
        case('gbv_refo_int_refo_var', ins('get_bound_value', 0, 1), {0: (REF, c1), 1: (REF, c2)},
             {c1: (INT, 9), c2: (UNDF, 0)}),
    ]
    out.append(case('gv_wake', ins('get_value', 0, 1), {0: (REF, c1), 1: (INT, 5)},
                    {**rec, c1: (HOOK, g)}, flags={'g13': g + 13}))
    # F4 fifth milestone: the multi-goal hook chain (cell 15 {HOOKx, the
    # next older}, the oldest's nil; suspend's 1c73-1c86), woken newest first
    for nm, kind, reg, n in (('gv_wake2_refx', 'get_value', REFx, 2),
                             ('gv_wake3_refo', 'get_value', REF, 3),
                             ('gbv_wake2_refx', 'get_bound_value', REFx, 2)):
        gs = [B + 0x200 + 0x20 * i for i in range(n)]
        lay = {}
        for i, a in enumerate(gs):
            lay.update({a + k: (INT, 0x100 * i + k) for k in range(16)})
            lay[a] = (pimf.GOAL, 1)
            lay[a + 12] = (COD, PC)
            lay[a + 15] = ST.NIL if i == 0 else (HOOKx, gs[i - 1])
        lay[c1] = (HOOKx, gs[-1])
        out.append(case(nm, ins(kind, 0, 1), {0: (reg, c1), 1: (INT, 5)}, lay,
                        flags={'g13': [a + 13 for a in gs]}))
    out.append(case('gbv_wake_chain2', ins('get_bound_value', 0, 1), {0: (REF, c2), 1: (vect(2), c3)},
                    {**rec, c2: (REFx, c1), c1: (HOOK, g)}, flags={'g13': g + 13}))
    # MC-F4 (2027-01-01): the merger rows (pimf unify.merger_output REFx,
    # heap.merge REFx output, get_nil REFo-REFx to a merger input).  The
    # record {Out, {GOAL, k}, R13, {MOD, ..}, {INT, ..}} (heap.merge_3e54)
    # at B + 0x100, R13 := {FPREC, B + 0x140} (OURS), the input's count 2
    mr, fpr = B + 0x100, (0x39, B + 0x140)
    mrec = {mr: None, mr + 1: (pimf.GOAL, 2), mr + 2: fpr, mr + 3: (ST.MOD, PC - 0x10),
            mr + 4: (INT, 0x10)}
    out += [
        # get_bound_value on an input through two REFo, the value a LISTo
        # cons whose cdr is a REFo to an unbound variable (the reuse arm),
        # the old output a REFx to a variable one goal waits on
        case('gbv_merger_out_refx_hook', ins('get_bound_value', 0, 1), {0: (REF, c1), 1: (LIST, c3)},
             {**rec, **mrec, c1: (REF, c2), c2: (pimf.MGHOK, mr), mr: (REFx, c4), c4: (HOOK, g),
              c3: (INT, 5), c3 + 1: (REF, c3 + 2), c3 + 2: (UNDF, c3 + 2)},
             r={0x13: fpr}, flags={'g13': g + 13}),
        case('merge_out_refx', ins('merge', 0, 1), {0: (REFx, c1), 1: (INT, 0)}, {c1: (UNDF, c1)}),
        case('gbv_merger_out_refx_var', ins('get_bound_value', 0, 1), {0: (REF, c1), 1: (LIST, c3)},
             {**mrec, c1: (REF, c2), c2: (pimf.MGHOK, mr), mr: (REFx, c4), c4: (UNDF, c4),
              c3: (INT, 5), c3 + 1: (REF, c3 + 2), c3 + 2: (UNDF, c3 + 2)},
             r={0x13: fpr}),
        case('gv_var_refx_hook', ins('get_value', 0, 1), {0: (REF, c1), 1: (REFx, c2)},
             {**rec, c1: (UNDF, c1), c2: (HOOK, g)}),
        case('gv_var_refo_refx_var', ins('get_value', 0, 1), {0: (REF, c1), 1: (REF, c2)},
             {c1: (UNDF, c1), c2: (REFx, c4), c4: (UNDF, c4)}),
        case('wvn3_refx_into', ins('wait_vector_N[03]', 0), {0: (REFx, c1)}, {c1: (INT, 0)}),
        case('wvn3_refo_atomx', ins('wait_vector_N[03]', 0), {0: (REF, c1)}, {c1: (ATOMx, 9)}),
        case('wvn3_refx_vect2x', ins('wait_vector_N[03]', 0), {0: (REFx, c1)}, {c1: (vect(2, True), c3)}),
        case('wvn3_refx_vect4o', ins('wait_vector_N[03]', 0), {0: (REFx, c1)}, {c1: (vect(4), c3)}),
        # set_vector_element's copy arm (a VECT3x) with REFo elements to
        # unbound variables (two REFs each), W1b STALE as the projection's
        case('sve_copy_refo2_undf', ins('set_vector_element', 0, 1, 2), {0: (vect(3, True), B + 0x80),
             1: (INT, 2), 2: (INT, 0)},
             {B + 0x80: (REF, c1), B + 0x81: (REF, c2), B + 0x82: (REF, c3),
              c1: (REF, c1 + 8), c1 + 8: (UNDF, c1 + 8), c2: (REF, c2 + 8), c2 + 8: (UNDF, c2 + 8),
              c3: (REF, c3 + 8), c3 + 8: (UNDF, c3 + 8)},
             extra=[(0, 4 << 24 | 6 << 16)], w={0x1b: F.PU.STALE}),
        case('sve_copy_refo_undf', ins('set_vector_element', 0, 1, 2), {0: (vect(3, True), B + 0x80),
             1: (INT, 2), 2: (INT, 0)},
             {B + 0x80: (REF, c1), B + 0x81: (REF, c2), B + 0x82: (REF, c3),
              c1: (UNDF, c1), c2: (UNDF, c2), c3: (UNDF, c3)},
             extra=[(0, 4 << 24 | 6 << 16)], w={0x1b: F.PU.STALE}),
        case('sve_copy_refx_refo_merger', ins('set_vector_element', 0, 1, 2), {0: (vect(3, True), B + 0x80),
             1: (INT, 1), 2: (INT, 0)},
             {**mrec, mr: (REF, c4), c4: (UNDF, c4),
              B + 0x80: (REF, c1), B + 0x81: (REFx, c2), B + 0x82: (REF, c3),
              c1: (UNDF, c1), c2: (REF, c2 + 8), c2 + 8: (pimf.MGHOK, mr), c3: (UNDF, c3)},
             extra=[(0, 4 << 24 | 6 << 16)], w={0x1b: F.PU.STALE}),
        case('sve_copy_refo2_merger', ins('set_vector_element', 0, 1, 2), {0: (vect(3, True), B + 0x80),
             1: (INT, 1), 2: (INT, 0)},
             {**mrec, mr: (REF, c4), c4: (UNDF, c4),
              B + 0x80: (REF, c1), B + 0x81: (REF, c2), B + 0x82: (REF, c3),
              c1: (REF, c1 + 8), c1 + 8: (pimf.MGHOK, mr), c2: (REF, c2 + 8), c2 + 8: (pimf.MGHOK, mr),
              c3: (REF, c3 + 8), c3 + 8: (UNDF, c3 + 8)},
             extra=[(0, 4 << 24 | 6 << 16)], w={0x1b: F.PU.STALE}),
        # set_vector_element on a long MRB-on vector, the old element a REFx
        # (sve_version's _version_old) to an unbound variable / a STRGx
        case('sve_vers_refx_undf', ins('set_vector_element', 0, 1, 2), {0: (VECT | 1, c2), 1: (INT, 2),
             2: (INT, 9)}, {c2: (VDESC, c1), c2 + 1: (INT, 8), c2 + 2: (INT, 8),
                            **{c1 + k: (INT, k) for k in range(8)}, c1 + 2: (REFx, c4), c4: (UNDF, c4)},
             extra=[(0, 3 << 24 | 4 << 16)], w={0x1b: F.PU.STALE}),
        case('sve_vers_refx_strgx', ins('set_vector_element', 0, 1, 2), {0: (VECT | 1, c2), 1: (INT, 2),
             2: (INT, 9)}, {c2: (VDESC, c1), c2 + 1: (INT, 8), c2 + 2: (INT, 8),
                            **{c1 + k: (INT, k) for k in range(8)}, c1 + 2: (REFx, c4), c4: (STRGx, c3)},
             extra=[(0, 3 << 24 | 4 << 16)], w={0x1b: F.PU.STALE}),
        case('gv_var_refo_refx_hook', ins('get_value', 0, 1), {0: (REF, c1), 1: (REF, c2)},
             {**rec, c1: (UNDF, c1), c2: (REFx, c4), c4: (HOOK, g)}),
        case('gv_var2_refx_var', ins('get_value', 0, 1), {0: (REF, c1), 1: (REFx, c2)},
             {c1: (REF, c3), c3: (UNDF, c3), c2: (UNDF, c2)}),
        case('gv_var_refx_refo_var', ins('get_value', 0, 1), {0: (REF, c1), 1: (REFx, c2)},
             {c1: (UNDF, c1), c2: (REF, c4), c4: (UNDF, c4)}),
        case('get_nil_merger_refx_refo', ins('get_nil', 0), {0: (REFx, c1)},
             {**mrec, c1: (REF, c2), c2: (pimf.MGHOK, mr), mr: (REF, c4), c4: (UNDF, c4)},
             r={0x13: fpr}),
        case('get_nil_refx_var', ins('get_nil', 0), {0: (REFx, c1)}, {c1: (UNDF, c1)}),
        case('get_nil_refo_refx_var', ins('get_nil', 0), {0: (REF, c1)}, {c1: (REFx, c2), c2: (UNDF, c2)}),
        case('get_nil_merger_refo_refx', ins('get_nil', 0), {0: (REF, c1)},
             {**mrec, c1: (REFx, c2), c2: (pimf.MGHOK, mr), mr: (REF, c4), c4: (UNDF, c4)},
             r={0x13: fpr}),
    ]
    # get_atom[01] (register 1 from the opcode c1)
    for nm, a1, extra_mem in (('gat_refo_unbound', (REF, c1), {c1: (UNDF, 0)}),
                              ('gat_refx_unbound', (REFx, c1), {c1: (UNDF, 0)}),
                              ('gat_atom_eq', (ATOM, 12), {}),
                              ('gat_refo_atom_eq', (REF, c1), {c1: (ATOM, 12)}),
                              ('gat_refo_hooked', (REF, c1), {**rec, c1: (HOOK, g)}),
                              ('gat_refx_hooked', (REFx, c1), {**rec, c1: (HOOK, g)})):
        out.append(case(nm, (0x23, 0xc1 << 24 | 12), {1: a1}, extra_mem,
                        flags={'g13': g + 13} if 'hooked' in nm else None))
    # a second noting: the same variable, another one (the stack push)
    for nm, w0 in (('wait_second_same', (REF, c1)), ('wait_second_other', (REF, c2))):
        out.append(case(nm, ins('wait', 0), {0: w0}, {c1: (UNDF, 0), c2: (UNDF, 0)},
                        r={0x18: (REF, c1), 0x17: lambda mem: (INT, (mem[0xb4][1] - 1) & M32)},
                        fl={'SUSPF': True}))
    # suspend with a second variable on the suspension stack (1c65 -> 1d20)
    out.append(case('suspend_stacked', ins('suspend', 1, 0, LBL), {0: (INT, 77)}, {c1: (UNDF, 0), c2: (UNDF, 0)},
                    r={0x18: (REF, c1), 0x17: lambda mem: (INT, mem[0xb4][1] & M32)},
                    fl={'SUSPF': True}, dyn=lambda mem: {mem[0xb4][1] & M32: (REF, c2)}))
    # suspend on a variable already hooked, noted through a REFx (the chain
    # grows at the variable: 1c73 -> 1c82-1c83, 1c86 -> 1c81)
    for nm, h in (('suspend_hooked_x', HOOKx), ('suspend_hooked_o', HOOK)):
        lay = {g + k: (INT, k) for k in range(16)}
        lay[g] = (pimf.GOAL, 1)
        lay[g + 12] = (COD, PC)
        lay[g + 15] = ST.NIL
        lay[c1] = (h, g)
        out.append(case(nm, ins('suspend', 1, 0, LBL), {0: (INT, 77)}, lay,
                        r={0x18: (REFx, c1),
                           # R17 'ssp' as the noting leaves it, [b4] - 1
                           0x17: lambda mem: (INT, (mem[0xb4][1] - 1) & M32)}, fl={'SUSPF': True}))
    out += mhook_cases(g)
    out += read_eagerly_cases(g)
    out += walk_cases()
    # set_marked_variable (F4 sixth milestone): set_variable's, REFx
    out += [case('smvar', ins('set_marked_variable', 2, 3), {3: (INT, 9)}),
            case('smvar_r0', ins('set_marked_variable', 0, 1), {1: (INT, 9)})]
    # F4 eighth milestone: current_processor reads peno, pecx, pecy (a4 / a5
    # laid by f4_count.start from the held initialize: injection pecxy_unlaid)
    out += [case('cur_proc', ins('current_processor', 0, 1, 2), {}),
            case('cur_proc_same', ins('current_processor', 3, 3, 3), {})]
    # F4 thirty-third milestone: the late route's kinds with no pimf routine
    # (code, module, unbound, code_to_predicate)
    mod, code = B + 0x40, B + 0x66
    cells = {mod: (ST.CDESC, 0x06000040), code - 4: (ATOM, 0x123), code - 3: (INT, 0x77),
             code - 2: (ST.PREDH, 3 << 24 | 0x24), code - 1: (INT, 9), code: (0x23, 0)}
    two = ((INT, 7 << 24 | 8 << 16),)
    out += [case('code_direct', ins('code', 4, 5, 6), {4: (COD, code)}, cells, extra=two),
            case('module_direct', ins('module', 4, 5), {4: (ST.MOD, mod)}, cells),
            case('module_int', ins('module', 4, 5), {4: (INT, 5)}),
            case('module_atom', ins('module', 4, 5), {4: (ATOM, 5)}),
            case('unbound_int', ins('unbound', 4, 5), {4: (INT, 7)}),
            case('unbound_atom', ins('unbound', 4, 5), {4: (ATOM, 5)}),
            case('unbound_var', ins('unbound', 4, 5), {4: (REF, c1)}, {c1: (UNDF, c1)}),
            case('c2p_direct', ins('code_to_predicate', 4, 5, 6), {4: (COD, code)}, cells, extra=two)]
    return out


def walk_cases():
    """F4 sixth milestone: execute_external's module walk (4c4c-4c5b), a
    one-slot table of cnt entries, the key at each entry: R03 after it
    (pimf.module_entry).  The module, its table and the code offsets
    SYNTHETIC at B + 0x200"""
    out = []
    mod = B + 0x200
    for cnt in (1, 2, 3, 4):
        for k in range(cnt):
            lay = {mod: (ST.MOD, 0), mod + 1: (INT, 0), mod + 2: (INT, 0),
                   mod + 3: (INT, cnt << 16 | 1)}
            for j in range(cnt):
                lay[mod + 4 + 2 * j] = (ATOM, 0x100 + j)
                lay[mod + 5 + 2 * j] = (INT, 0x40 + j)
            out.append(case('eex_walk_c%dk%d' % (cnt, k), ins('execute_external', 2, 0, 0), None, lay,
                            extra=[(INT, 0), (INT, 0), (ST.MOD, mod), (ATOM, 0x100 + k)]))
        if cnt in (2, 3):
            out.append(case('eex_walk_c%d_absent' % cnt, ins('execute_external', 2, 0, 0), None, lay,
                            extra=[(INT, 0), (INT, 0), (ST.MOD, mod), (ATOM, 0x1ff)]))
    return out


def read_eagerly_cases(g):
    """F4 sixth milestone: read_eagerly with SUSPF set walks the
    suspension stack and writes nothing (pimf read_eagerly_1ce2)"""
    def re(nm, cells, n_stack=0):
        stk = [(REF, c) for c in [c2, c3, c4][:n_stack]]

        def dyn(mem):
            b = mem[0xb4][1] & M32
            return {b + i: a for i, a in enumerate(stk)}
        return case(nm, ins('read_eagerly'), None, cells,
                    r={0x18: (REF, c1), 0x17: lambda mem, n=n_stack: (INT, (mem[0xb4][1] + n - 1) & M32)},
                    fl={'SUSPF': True}, dyn=dyn)
    base = {c1: (UNDF, 0), c2: (UNDF, 0), c3: (UNDF, 0), c4: (UNDF, 0)}
    return [re('re1', base, 1), re('re3', base, 3), re('re_r18_hookx', {**base, c1: (HOOKx, g)}),
            re('re_r18_mhook', {**base, c1: (MHOOK, B + 0x80)}),
            re('re1_mhook', {**base, c2: (MHOOK, B + 0x80)}, 1), re('re2_int', {**base, c3: (INT, 3)}, 2)]


MHOOK, DREF = ST.MHOOK, ST.DREF


def mhook_cases(g):
    """F4 sixth milestone: the two-noting MHOOK form (pimf heap.suspend_multi,
    unify.bind_mhook): the suspend with 1-3 variables on the suspension
    stack, each unbound / hooked / MHOOKed; one noting on an MHOOKed
    variable; the wake through MHOOK blocks (SYNTHETIC pre-states)"""
    out = []
    NIL = ST.NIL
    g2 = B + 0x120
    b1, b2, b3, b4 = B + 0x80, B + 0x84, B + 0x88, B + 0x8c

    def rec(a, link=NIL):
        lay = {a + k: (INT, k) for k in range(16)}
        lay[a] = (pimf.GOAL, 1)
        lay[a + 12] = (COD, PC)
        lay[a + 15] = link
        return lay

    def blk(b, back, older, goal, ring):
        return {b: back, b + 1: older, b + 2: (HOOK, goal), b + 3: (MHOOK, ring)}

    def stacked(nm, cells, n_stack=1, r18=(REF, c1)):
        stk = [c2, c3, c4][:n_stack]

        def dyn(mem):
            b = mem[0xb4][1] & M32
            return {b + i: (REF, a) for i, a in enumerate(stk)}
        return case(nm, ins('suspend', 1, 0, LBL), {0: (INT, 77)}, cells,
                    r={0x18: r18, 0x17: lambda mem, n=n_stack: (INT, (mem[0xb4][1] + n - 1) & M32)},
                    fl={'SUSPF': True}, dyn=dyn)
    base = {c1: (UNDF, 0), c2: (UNDF, 0), c3: (UNDF, 0), c4: (UNDF, 0)}
    ring1 = blk(b1, (DREF, c1), NIL, g, b1)
    out += [
        stacked('st3', base, 2),
        stacked('st4', base, 3),
        stacked('st_hooko', {**base, **rec(g), c1: (HOOK, g)}),
        stacked('st_hookx', {**base, **rec(g), c1: (HOOKx, g)}, r18=(REFx, c1)),
        stacked('st_mhook', {**base, **rec(g), **ring1, c1: (MHOOK, b1)}),
        stacked('st_mhook_x', {**base, **rec(g), **ring1, c1: (MHOOK, b1)}, r18=(REFx, c1)),
        stacked('st_stack_hooko', {**base, **rec(g), c2: (HOOK, g)}),
        stacked('st_stack_mhook', {**base, **rec(g), **ring1, c2: (MHOOK, b1)}),
    ]
    def stk(nm, entries):
        def dyn(mem):
            b = mem[0xb4][1] & M32
            return {b + i: a for i, a in enumerate(entries)}
        return case(nm, ins('suspend', 1, 0, LBL), {0: (INT, 77)}, base,
                    r={0x18: (REF, c1), 0x17: lambda mem, n=len(entries): (INT, (mem[0xb4][1] + n - 1) & M32)},
                    fl={'SUSPF': True}, dyn=dyn)
    # a stack entry naming R18's cell: no block, its slot nil (1d32-1d34)
    out += [stk('st_dup_r18', [(REF, c2), (REF, c1)]), stk('st_dup_r18_first', [(REF, c1), (REF, c2)]),
            stk('st_dup_x', [(REFx, c1)]), stk('st_dup_stack', [(REF, c2), (REF, c2)])]
    for nm, reg in (('one_mhook_o', REF), ('one_mhook_x', REFx)):
        out.append(case(nm, ins('suspend', 1, 0, LBL), {0: (INT, 77)},
                        {**base, **rec(g), **ring1, c1: (MHOOK, b1)},
                        r={0x18: (reg, c1), 0x17: lambda mem: (INT, (mem[0xb4][1] - 1) & M32)},
                        fl={'SUSPF': True}))
    # one noting on an MHOOKed variable whose head block has an older block
    # (cell 1 {MHOOK, b2}): b2 cell 0 := {HOOK, record} too (1c8d); an
    # older record: no more
    older2 = {**rec(g2), **blk(b2, (MHOOK, b1), NIL, g2, b2)}
    for nm, reg, cells in (('one_mh_older_mh', REF, {**ring1, b1 + 1: (MHOOK, b2), **older2}),
                           ('one_mh_older_mh_x', REFx, {**ring1, b1 + 1: (MHOOK, b2), **older2}),
                           ('one_mh_older_hk', REF, {**ring1, b1 + 1: (HOOKx, g2), **rec(g2)})):
        out.append(case(nm, ins('suspend', 1, 0, LBL), {0: (INT, 77)},
                        {**base, **rec(g), **cells, c1: (MHOOK, b1)},
                        r={0x18: (reg, c1), 0x17: lambda mem: (INT, (mem[0xb4][1] - 1) & M32)},
                        fl={'SUSPF': True}))
    # the wake: goal g hooked on c1 (b1) and c3 (b2), the ring b1 <-> b2
    w = []
    ring = {**blk(b1, (DREF, c1), NIL, g, b2), **blk(b2, (DREF, c3), NIL, g, b1)}
    for nm, kind, reg in (('gv_mh', 'get_value', REF), ('gv_mh_x', 'get_value', REFx),
                          ('gbv_mh', 'get_bound_value', REF)):
        w.append(case(nm, ins(kind, 0, 1), {0: (reg, c1), 1: (INT, 5)},
                      {**rec(g), **ring, c1: (MHOOK, b1), c3: (MHOOK, b2)}))
    # F4 seventh milestone: the distinct sweep's get_value DIFF (A[x] a REFo
    # to a LISTo, A[y] a REFo to an MHOOKed variable: 27 segments)
    w.append(case('gv_refo_listo_mh', ins('get_value', 0, 1), {0: (REF, c2), 1: (REF, c1)},
                  {**rec(g), **ring, c1: (MHOOK, b1), c3: (MHOOK, b2), c2: (LIST, c4)}))
    w.append(case('gv_mh_refo_listo', ins('get_value', 0, 1), {0: (REF, c1), 1: (REF, c2)},
                  {**rec(g), **ring, c1: (MHOOK, b1), c3: (MHOOK, b2), c2: (LIST, c4)}))
    w.append(case('gat_mh', (0x23, 0xc1 << 24 | 12), {1: (REF, c1)},
                  {**rec(g), **ring, c1: (MHOOK, b1), c3: (MHOOK, b2)}))
    # the other variable's block not at its head: ref/pu stops (0ab8)
    ring2 = {**blk(b1, (DREF, c1), NIL, g, b2), **blk(b2, (MHOOK, b3), NIL, g, b1),
             **blk(b3, (DREF, c3), (MHOOK, b2), g2, b4), **blk(b4, (DREF, c4), NIL, g2, b3)}
    w.append(case('gv_mh_mid', ins('get_value', 0, 1), {0: (REF, c1), 1: (INT, 5)},
                  {**rec(g), **rec(g2), **ring2, c1: (MHOOK, b1), c3: (MHOOK, b3), c4: (MHOOK, b4)}))
    ring3 = {**blk(b1, (DREF, c1), (HOOKx, g2), g, b2), **blk(b2, (DREF, c3), NIL, g, b1)}
    w.append(case('gv_mh_then_hook', ins('get_value', 0, 1), {0: (REF, c1), 1: (INT, 5)},
                  {**rec(g), **rec(g2), **ring3, c1: (MHOOK, b1), c3: (MHOOK, b2)}))
    w.append(case('gv_hook_then_mh', ins('get_value', 0, 1), {0: (REFx, c1), 1: (INT, 5)},
                  {**rec(g), **rec(g2, (MHOOK, b1)), **ring, c1: (HOOKx, g2), c3: (MHOOK, b2)}))
    for nm, older in (('gv_mh_other_older', (HOOKx, g2)), ('gv_mh_other_older_hooko', (HOOK, g2))):
        r4 = {**blk(b1, (DREF, c1), NIL, g, b2), **blk(b2, (DREF, c3), older, g, b1)}
        w.append(case(nm, ins('get_value', 0, 1), {0: (REF, c1), 1: (INT, 5)},
                      {**rec(g), **rec(g2), **r4, c1: (MHOOK, b1), c3: (MHOOK, b2)}))
    r3 = {**blk(b1, (DREF, c1), NIL, g, b2), **blk(b2, (DREF, c3), NIL, g, b3),
          **blk(b3, (DREF, c4), NIL, g, b1)}
    w.append(case('gv_ring3', ins('get_value', 0, 1), {0: (REF, c1), 1: (INT, 5)},
                  {**rec(g), **r3, c1: (MHOOK, b1), c3: (MHOOK, b2), c4: (MHOOK, b3)}))
    r5 = {**blk(b1, (DREF, c1), (MHOOK, b3), g, b2), **blk(b2, (DREF, c3), NIL, g, b1),
          **blk(b3, (MHOOK, b1), NIL, g2, b4), **blk(b4, (DREF, c4), NIL, g2, b3)}
    w.append(case('gv_two_mh', ins('get_value', 0, 1), {0: (REF, c1), 1: (INT, 5)},
                  {**rec(g), **rec(g2), **r5, c1: (MHOOK, b1), c3: (MHOOK, b2), c4: (MHOOK, b4)}))
    r6 = {**blk(b1, (DREF, c1), NIL, g, b2), **blk(b2, (DREF, c3), (MHOOK, b3), g, b1),
          **blk(b3, (MHOOK, b2), NIL, g2, b4), **blk(b4, (DREF, c4), NIL, g2, b3)}
    w.append(case('gv_other_older_mh', ins('get_value', 0, 1), {0: (REF, c1), 1: (INT, 5)},
                  {**rec(g), **rec(g2), **r6, c1: (MHOOK, b1), c3: (MHOOK, b2), c4: (MHOOK, b4)}))
    for c in w:
        c[2]['g13'] = [g + 13, g2 + 13]
    # the guards and read_variable on an MHOOKed variable (one block)
    mh = {**rec(g), **ring1, c1: (MHOOK, b1)}
    for reg, rn in ((REF, 'o'), (REFx, 'x')):
        w += [case('wait_mh_' + rn, ins('wait', 0), {0: (reg, c1)}, mh),
              case('watom_mh_' + rn, (lambda t: (t[0], t[1] | 7))(ins('wait_atom[01]')), {1: (reg, c1)}, mh),
              case('smv_mh_' + rn, ins('set_marked_value', 2, 0), {0: (reg, c1)}, mh),
              case('pmv_mh_' + rn, ins('put_marked_value', 1, 0), {0: (reg, c1)}, mh),
              case('wmv_mh_' + rn, ins('write_marked_value', 0), {0: (reg, c1)}, mh, r={2: (LIST, c2)}),
              case('sona_mh_' + rn, ins('switch_on_non_atom', 0, 0, LBL), {0: (reg, c1)}, mh),
              case('sonl_mh_' + rn, ins('switch_on_non_list', 0, 0, LBL), {0: (reg, c1)}, mh),
              case('wint_mh_' + rn, ins('wait_integer', 0), {0: (reg, c1)}, mh),
              case('rv_mh_' + rn, ins('read_variable', 3), {3: (INT, 0)}, {**mh, c2: (reg, c1)},
                   r={2: (LIST, c2)})]
    return out + w


# OBSERVED 2026-12-08: every case 'equal' but these
# (the fifth milestone's MAR2 free made soc_refo_atom equal)
# (fourteenth milestone: smv_refo_unbound and smv_mh_o, held-stop at 32d2,
# now equal with f4_count's 'smv_mhook_r19' reading and heap.marked's
# REFo arm)
ARMS_PINNED = {'rvwd_listx_intx': 'held-stop',   # an INTx element: the held words trap (6c21)
               'rvwd_listx_atomx': 'held-stop',  # an ATOMx element: the same trap (35c5; tenth milestone)
               'wmv_refx_unbound': 'equal',  # F4 twenty-second: decision 32's odpf0_refx_wmv_undf (was held-stop: the immediate's row not run)
               # ('gat_atom_eq', 'sve_vectx', 'pmv_mh_x', 'wmv_mh_x' equal since F4 33rd)
               #       # ODPF 4 on the atom held directly: row entry UNKNOWN
               'gbv_refo_int_refo_var': 'held-stop',  # 0d42 frees, then 1946 CNDF 1 (ref/pu)
               # (sixth milestone: suspend_stacked, 1c65 -> 1d20, now equal)
               # (seventh milestone: gv_mh_mid, the middle unlink 0ab8, now equal)
               # MRB-on vectors: in place on this state, copied on real ones (not
               # read; pimf refuses unless 'sve_mrb_on', structs.set_vector_element)
               # F4 twenty-third milestone: with 502f's J1_CNDF reading
               # (f4_count 'sve_walk_j1': 5032 tests V's MRB) the held words
               # take the copy arm for the short MRB-on vectors and stop at
               # 5034 (W1b never set: the copy not read); were pimf-stop
               'sve_vect1x': 'held-stop', 'sve_vect2x': 'held-stop', 'sve_vect3x': 'held-stop',
               'sve_vect6x': 'held-stop',
               'pv_100': 'pimf-stop',            # put_vector of 100: (10 : c) empty; since owner decision 18's 3364 reading (na_refill_w1d) the held refill runs and pimf's size class over 32 is not run (was held-stop at 3364)
               'eex_walk_c2_absent': 'held-stop',   # the key in no entry: 4c59 -> 4c38 -> 4c3b, the
               'eex_walk_c3_absent': 'held-stop',
               # (pmv_mh_x: ODPF 0 on a REFx, owner decision 32)
               }   # undefined-predicate path; ref/pu stops at 4d12         # a ring block not at its variable's head: 0ab8 select d
ARMS_N = 341            # MC-F4 2027-01-01: + sve_copy_refx_refo_merger, gbv_merger_out_refx_var, get_nil_refx_var, get_nil_refo_refx_var, gv_var_refo_refx_hook, gv_var2_refx_var, gv_var_refx_refo_var, get_nil_merger_refx_refo, sve_copy_refo_undf, sve_copy_refo2_merger, gbv_merger_out_refx_hook, merge_out_refx, get_nil_merger_refo_refx, gv_var_refx_hook, gv_var_refo_refx_var, wvn3_refx_into / _refo_atomx / _refx_vect2x / _refx_vect4o, sve_copy_refo2_undf, sve_vers_refx_undf / _strgx; MC-F4 2026-12-30: + wvn3_refx_vect3o, sonl_refx_refo_listo / _atomo / _vect4o, watom_refo_atomx, watom_refx_atomo_fail, rvs_vect4x, rvs_refo_vectx, rvs_refo_code, rvs_refx_mhook, wmv_refx_listo, wmv_refx_vect3o, wvect_refx_longo, wmv_refx_into, smv_refx2_undf, smv_refx_listo, smv_refx_strgx, wmv_refx2_atomo; thirty-third milestone: + 8 code_* / module_* / unbound_* / c2p_*
#                                   # tenth milestone: + 9 rvwd_* (the column-5 table), + 4 gv_vv / hook-var


def run():
    import copy  # noqa: F401
    # (PMV_REFX_INTO is f4_count's F4_SETUP 'odpf0_refx_into' since MC-F4,
    # 2026-12-30: the sweep's segments meet it; no longer laid here)
    cs = cases()
    fns = []
    for name, fn, fl in cs:
        if 'g13' in fl:
            # the woken goal's cell 13 := R12 as the carried state holds it
            def wrap(an, mem, fn=fn, at=fl['g13']):
                out = fn(an, mem)
                for a in (at if isinstance(at, list) else [at]):
                    out[('M', a)] = F._LAST_RUN[0][1].s.r[0x12]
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


MH_WAKE = ('gat_mh', 'gbv_mh', 'gv_hook_then_mh', 'gv_mh', 'gv_mh_refo_listo', 'gv_refo_listo_mh',
           'gv_mh_other_older',
                        'gv_mh_other_older_hooko', 'gv_mh_then_hook', 'gv_mh_x', 'gv_other_older_mh',
                        'gv_ring3', 'gv_two_mh')


# --injections: each name -> the cases that must leave their pins
# (OBSERVED 2026-12-08).  'pimf:' names go to pimf.INJECTED, 'setup:' ones
# switch a set-up reading off.
INJECT = {
    # F4 eighth milestone: pecx / pecy not laid (f4_count.pecxy_words)
    'f4:pecxy_unlaid': ('cur_proc', 'cur_proc_same'),
    # F4 thirty-third milestone: the late route's four kinds
    'pimf:guard_code_off': ('code_direct',), 'pimf:guard_code_pos': ('code_direct',),
    'pimf:guard_module_off': ('module_atom', 'module_direct', 'module_int'),
    'pimf:guard_module_whole': ('module_direct',),
    'pimf:unbound_off': ('unbound_atom', 'unbound_int', 'unbound_var'),
    'pimf:c2p_off': ('c2p_direct',),
    'setup:c2p_const_em2_off': ('c2p_direct',),
    'pimf:sona_ref_off': ('sona_mh_o', 'sona_mh_x', 'sona_refo_atom', 'sona_refo_int', 'sona_refo_listo',
                          'sona_refo_unbound', 'sona_refo_vect2x', 'sona_refx_atom',
                          'sona_refx_int', 'sona_refx_vect4x'),
    'pimf:sonx_ref_off': ('sonx_refo_unbound', 'sonx_refo_vect5x', 'sonx_refx_unbound',
                          'sonx_refx_vect5x'),
    'pimf:soc_else_off': ('soc_nomatch', 'soc_refo_int_nomatch', 'soc_refx_int_nomatch',
                          'soc_vect2x'),
    'pimf:sonv_ref_keep_off': ('sonv_refo_vect2x',),
    'pimf:sonv_vect0_off': ('sonv_refo_vect0', 'sonv_refx_vect0', 'sonv_vect0'),
    'pimf:sonv_long_off': ('sonv_long', 'sonv_refo_long'),
    'pimf:wait_ref_off': ('wint_mh_o', 'wint_mh_x', 'watom_refo', 'wint_refo_fail', 'wint_refo_match', 'wint_refo_unbound',
                          'wint_refx_match', 'wvn_refo_unbound', 'wvn_refo_vect2o',
                          'wvn_refo_vect2x', 'wvn_refx_unbound', 'wvn_refx_vect2x', 'watom_refo_atomx', 'watom_refx_atomo_fail', 'wvn3_refx_vect3o',
                          # MC-F4 2027-01-01 (OBSERVED): the wvn_ref_mismatch cases too
                          'wvn3_refo_atomx', 'wvn3_refx_into', 'wvn3_refx_vect2x', 'wvn3_refx_vect4o'),
    'pimf:wait_ref_keep': ('wait_refo_strgx', 'wait_refo_vect3x', 'watom_refo', 'wint_refo_fail',
                           'wint_refo_match', 'wvn_refo_vect2o'),
    'pimf:wait_int_neg_off': ('wint_neg_fail',),
    'pimf:wait_hooked_off': ('wait_refx_hook',),
    'pimf:wait_value_int_off': ('wvalue_int_eq', 'wvalue_int_ne'),
    'pimf:wait_vect_pass_off': ('wvn_refo_vect2o', 'wvn_refo_vect2x', 'wvn_refx_vect2x',
                                'wvn_vect2x', 'wvn3_refx_vect3o'),
    'pimf:collect_value_off': ('cval_listo', 'cval_refo_atom', 'cval_refo_int', 'cval_refo_listo', 'cval_refo_mhook', 'cval_vect0o',
                               'cval_refo_strgx', 'cval_refo_unbound', 'cval_vect1o', 'cval_vect6o'),
    'pimf:collect_listx_off': ('clist_listx',),
    'pimf:get_nil_off': ('get_nil_refo',),
    'pimf:put_atom_none': ('put_atom_a0',),
    'pimf:rvwd_marked_off': ('rvwd_listx_flto', 'rvwd_listx_listo', 'rvwd_listx_refo',
                             'rvwd_listx_strgo', 'rvwd_listx_vect0x', 'rvwd_listx_vect1o',
                             'rvwd_listx_vect3o', 'rvwd_listx_vecto'),
    'pimf:gv_wake_off': ('gv_hook_then_mh', 'gv_mh', 'gv_mh_mid', 'gv_mh_refo_listo', 'gv_refo_listo_mh',
                         'gv_mh_other_older',
                         'gv_mh_other_older_hooko', 'gv_mh_then_hook', 'gv_mh_x',
                         'gv_other_older_mh', 'gv_ring3', 'gv_two_mh', 'gv_wake', 'gv_wake2_refx',
                         'gv_wake3_refo'),
    'pimf:kept_free': ('wait_refo_strgx', 'wait_refo_vect3x', 'wvn_refo_vect2x', 'wvn_refx_vect2x', 'watom_refo_atomx'),
    'pimf:soc_no_deref': ('soc_refo_atom', 'soc_refo_int', 'soc_refo_int_nomatch',
                          'soc_refo_unbound', 'soc_refx_atom', 'soc_refx_int_nomatch',
                          'soc_refx_unbound'),
    'setup:soc_no_deref': ('soc_refo_atom', 'soc_refo_int', 'soc_refo_int_nomatch',
                           'soc_refo_unbound', 'soc_refx_atom', 'soc_refx_int_nomatch',
                           'soc_refx_unbound'),
    'pimf:rvwd_no_writeback': ('rvwd_listx_listo', 'rvwd_listx_refo', 'rvwd_listx_strgo', 'rvwd_listx_vect1o',
                               'rvwd_listx_vect3o', 'rvwd_listx_vecto'),
    'pimf:rvwd_deref': ('rvwd_listo_refo_bound',),
    'pimf:wvn_mrb_alt_off': ('wvn4_vect3x_mismatch', 'wvn_vect3x_mismatch'),
    'pimf:gv_refx_value_off': ('gv_var_refx_list',),
    'setup:collect_other_row_entry': ('clist_listx',),
    'setup:read_eagerly_form_off': ('re1', 're1_mhook', 're2_int', 're3', 're_r18_hookx',
                                    're_r18_mhook', 'read_eagerly', 'read_eagerly_noted'),
    # F4 fifth milestone: the MAR2 free
    'setup:s_tag_mar2_off': ('cval_refo_atom', 'cval_refo_int', 'cval_refo_listo', 'sona_refo_int',
                             'sona_refo_listo', 'sonl_refo_atom', 'sonl_refo_int',
                             'sonx_refo_atom', 'wait_refo_atom', 'wait_refo_strgo'),
    'setup:soc_cancel_mdr2_off': ('soc_refo_atom', 'soc_refo_int', 'soc_refo_int_nomatch'),
    'pimf:mar2_free_off': ('sona_refo_int', 'sona_refo_listo', 'sonl_refo_atom', 'sonl_refo_int',
                           'sonx_refo_atom', 'wait_refo_atom', 'wait_refo_strgo'),
    'pimf:soc_refo_off': ('soc_refo_atom', 'soc_refo_int', 'soc_refo_int_nomatch'),
    # (+ gbv_merger_out_refx_hook: MC-F4 2027-01-01, OBSERVED; its arm is bind_hook's shared form)
    'pimf:hook_chain_off': ('gat_refx_hooked', 'gbv_wake2_refx', 'gbv_wake_chain2',
                            'gv_hook_then_mh', 'gv_mh_x', 'gv_wake2_refx', 'gv_wake3_refo',
                            'gbv_merger_out_refx_hook'),
    'pimf:hook_chain_mark_off': ('gat_refx_hooked', 'gbv_wake2_refx', 'gbv_wake_chain2',
                                 'gv_hook_then_mh', 'gv_mh_x', 'gv_wake2_refx', 'gv_wake3_refo',
                                 'gbv_merger_out_refx_hook'),
    'pimf:read_eagerly_walk_off': ('re1', 're1_mhook', 're2_int', 're3', 're_r18_hookx',   # sixth: the walk
                                   're_r18_mhook'),
    'pimf:mv_more_off': ('pmv_mh_o', 'wmv_mh_o', 'pmv_listo', 'pmv_listx', 'pmv_refo_listo', 'pmv_refo_strgx',
                         'pmv_refo_unbound', 'pmv_strgo', 'pmv_strgx', 'pmv_vect1o', 'pmv_vect1x',
                         'pmv_vect2o', 'pmv_vect2x', 'pmv_vect3o', 'pmv_vect4o', 'pmv_vect5o',
                         'pmv_vect6o', 'pmv_vecto', 'pmv_vectx', 'smv_listo', 'smv_listx',
                         'smv_refo_listo', 'smv_refo_strgx', 'smv_strgo', 'smv_strgx',
                         'smv_vect1o', 'smv_vect1x', 'smv_vect2o', 'smv_vect2x', 'smv_vect3o',
                         'smv_vect4o', 'smv_vect5o', 'smv_vect6o', 'smv_vecto', 'smv_vectx',
                         'wmv_listo', 'wmv_listx', 'wmv_refo_listo', 'wmv_refo_listo_r19refo',
                         'wmv_refo_strgx', 'wmv_refo_unbound', 'wmv_strgo', 'wmv_strgx',
                         'wmv_vect1o', 'wmv_vect1x', 'wmv_vect2o', 'wmv_vect2x', 'wmv_vect3o',
                         'wmv_vect4o', 'wmv_vect5o', 'wmv_vect6o', 'wmv_vecto', 'wmv_vectx', 'smv_refx_listo', 'smv_refx_strgx', 'wmv_refx_listo', 'wmv_refx_vect3o'),
    'pimf:cval_refo_atomic_off': ('cval_refo_atom', 'cval_refo_int', 'cval_refo_listo'),
    'setup:smv_tags5_off': ('smv_atomo', 'smv_intx', 'smv_listo', 'smv_listx', 'smv_strgo',
                            'smv_strgx', 'smv_vect1o', 'smv_vect1x', 'smv_vect2o', 'smv_vect2x',
                            'smv_vect3o', 'smv_vect4o', 'smv_vect5o', 'smv_vect6o', 'smv_vecto',
                            'smv_vectx'),
    'pimf:rvwd_more_off': ('rvwd_listx_atom', 'rvwd_listx_cod', 'rvwd_listx_flto', 'rvwd_listx_int',
                           'rvwd_listx_mod', 'rvwd_listx_strgo', 'rvwd_listx_strgx', 'rvwd_listx_vect0o',
                           'rvwd_listx_vect0x', 'rvwd_listx_vect1o', 'rvwd_listx_vect3o',
                           'rvwd_listx_vecto', 'rvwd_listx_vectx'),
    'pimf:rvwd_vect_off': ('rvwd_listx_vect1o', 'rvwd_listx_vect3o', 'rvwd_listx_vecto'),
    # F4 tenth milestone: get_value on two variables
    'pimf:gv_var_var_off': ('gv_vv', 'gv_vv_same'),
    'pimf:gv_var_var_swap': ('gv_vv',),
    'pimf:gv_vv_same_off': ('gv_vv_same',),
    'pimf:gv_hook_var_off': ('gv_hook_var',),
    'pimf:gv_hook_var_swap': ('gv_hook_var',),
    'pimf:gv_var_hook_off': ('gv_var_hook',),
    # F4 tenth milestone: only the arms before the column-5 table
    'pimf:rvwd_table_off': ('rvwd_listx_cod', 'rvwd_listx_flto', 'rvwd_listx_mod', 'rvwd_listx_strgo',
                            'rvwd_listx_strgx', 'rvwd_listx_vect0o', 'rvwd_listx_vect0x', 'rvwd_listx_vectx'),
    'pimf:watom_hooked_off': ('watom_refx_hooked',),
    'pimf:suspend_hooked_off': ('suspend_hooked_o', 'suspend_hooked_x'),
    'pimf:hook_chain2_off': ('gbv_wake_chain2',),
    'pimf:psc_mrb_off_off': ('psc_listo', 'psc_strgo', 'psc_vect1o', 'psc_vect3o', 'psc_vect6o',
                             'psc_vecto'),
    'pimf:external_cached_off': ('eex_cached', 'eex_cached_suspf'),
    'pimf:get_atom_off': ('gat_atom_eq', 'gat_mh', 'gat_refo_atom_eq', 'gat_refo_hooked', 'gat_refo_unbound',
                          'gat_refx_hooked', 'gat_refx_unbound'),
    'pimf:second_noting_off': ('wait_second_other', 'wait_second_same'),
    # F4 sixth milestone: the two-noting MHOOK form (OBSERVED 2026-12-09)
    'pimf:suspend_stack_off': ('st3', 'st4', 'st_dup_r18', 'st_dup_r18_first', 'st_dup_stack', 'st_dup_x',
                               'st_hooko', 'st_hookx', 'st_mhook', 'st_mhook_x', 'st_stack_hooko',
                               'st_stack_mhook', 'suspend_stacked'),
    'pimf:mhook_r18_dup_keep': ('st_dup_r18', 'st_dup_r18_first', 'st_dup_x'),
    'pimf:mhook_single_off': ('one_mhook_o', 'one_mhook_x', 'one_mh_older_mh', 'one_mh_older_mh_x', 'one_mh_older_hk'),
    'pimf:mhook_single_back_off': ('one_mh_older_mh', 'one_mh_older_mh_x'),
    'pimf:mhook_ring_reverse': ('st_dup_stack', 'st3', 'st4'),     # a ring of two is the same either way
    'pimf:mhook_older_nil': ('st_dup_stack', 'st_hooko', 'st_hookx', 'st_mhook', 'st_mhook_x', 'st_stack_hooko',
                             'st_stack_mhook'),
    'pimf:mhook_wake_off': MH_WAKE + ('gv_mh_mid',),
    'pimf:smvar_refo': ('smvar', 'smvar_r0'),
    'pimf:mhook_guard_off': ('sona_mh_o', 'sona_mh_x', 'sonl_mh_o', 'sonl_mh_x', 'wait_mh_o', 'wait_mh_x',
                             'watom_mh_o', 'watom_mh_x', 'wint_mh_o', 'wint_mh_x'),
    'pimf:rv_mhook_off': ('rv_mh_o',),
    'pimf:mhook_marked_off': ('pmv_mh_o', 'smv_mh_o', 'smv_mh_x', 'smv_refo_unbound', 'wmv_mh_o'),
    # F4 fourteenth milestone: set_marked_value through a REFo (32d2)
    'pimf:smv_mhook_o_off': ('smv_mh_o', 'smv_refo_unbound'),
    'pimf:smv_unbound_o_off': ('smv_refo_unbound',),
    'setup:smv_mhook_r19_off': ('smv_mh_o', 'smv_refo_unbound'),
    'pimf:walk_r03_plain': ('eex_walk_c2k0', 'eex_walk_c3k0', 'eex_walk_c3k1', 'eex_walk_c4k0',
                            'eex_walk_c4k1', 'eex_walk_c4k2'),
    'pimf:walk_r03_fifth': ('eex_walk_c2k0', 'eex_walk_c2k1', 'eex_walk_c3k0', 'eex_walk_c4k0',
                            'eex_walk_c4k2', 'eex_walk_c4k3'),
    'pimf:mhook_unlink_off': MH_WAKE,
    'pimf:mhook_free_off': MH_WAKE + ('gv_mh_mid',),
    'pimf:reduction_end_suspf_off': ('eex_cached_suspf', 'exec_suspf', 'proceed_suspf'),
    'pimf:gv_free_off': ('gv_mh_refo_listo', 'gv_refo_listo_mh', 'gv_refo_atom_refx_var', 'gv_refo_int_refo_var', 'gv_refo_listo_refo_var',
                         'gv_refo_var_refo_int', 'gv_refo_vect_refo_var'),
    'pimf:free_stamp_r19': ('wait_refo_int_r19refo', 'wmv_refo_listo_r19refo'),
    'pimf:hook_chain_reverse': ('gbv_wake2_refx', 'gv_wake2_refx', 'gv_wake3_refo'),
    # F4 seventh milestone: the middle unlink (0ab8's S2 immediate)
    'pimf:mhook_mid_unlink_off': ('gv_mh_mid',),
    'pimf:put_vector_off': ('pv_7', 'pv_8', 'pv_9', 'pv_10', 'pv_11', 'pv_12', 'pv_13', 'pv_14',
                            'pv_16', 'pv_17', 'pv_32'),
    'pimf:pv_class_7': ('pv_8', 'pv_9', 'pv_10', 'pv_11', 'pv_12', 'pv_13', 'pv_14', 'pv_16',
                        'pv_17', 'pv_32',
                        'pv_100'),      # owner decision 18: pv_100 now reaches pimf's size class
    'pimf:pv_big_ref': ('pv_17', 'pv_32'),             # tenth milestone: the old {REFo, body}
    'f4:pop32_plain_off': ('pv_17', 'pv_32'),          # 3363 stamping EM2 06 again
    'pimf:sonl_refo_listx_off': ('sonl_refo_listx',),
    'pimf:cval_seventh_off': ('cval_vect0o', 'cval_refo_mhook'),
    'pimf:gv_free_hook_off': ('gv_refo_listo_mh', 'gv_mh_refo_listo'),
    'pimf:sve_mrb_on': ('sve_vectx', 'sve_copy_refo2_undf', 'sve_vers_refx_strgx', 'sve_vers_refx_undf',
                        'sve_copy_refo2_merger', 'sve_copy_refo_undf', 'sve_copy_refx_refo_merger'),   # MC-F4 2027-01-01: + the three W1b-STALE cases (OBSERVED)   # F4 twenty-third: the copy arms (sve_vect1x-6x) now stop in the held words at 5034 (502f's J1_CNDF reading), so pimf's refusal no longer shows there (was + sve_vect1x sve_vect2x sve_vect3x sve_vect6x)
    'pimf:sve_r03_int': ('sve_vect3o',),
    'setup:mid_unlink_s2_off': ('gv_mh_mid',),
    # F4 twenty-second milestone (owner decision 32)
    'pimf:pmv_refx_hook_off': ('pmv_refx_hooko',),
    # MC-F4 2026-12-30: + wmv_refx_into in the three below (OBSERVED)
    'setup:odpf0_refx_row0': ('pmv_refx_into', 'wmv_refx_into', 'wmv_refx_listo', 'wmv_refx_vect3o'),
    'setup:odpf0_refx_row3': ('pmv_mh_x', 'pmv_refx_hooko', 'pmv_refx_into', 'wmv_mh_x', 'wmv_refx_unbound',
                              'wmv_refx_into', 'wmv_refx2_atomo', 'wmv_refx_listo', 'wmv_refx_vect3o'),
    'setup:odpf0_refx_off': ('pmv_mh_x', 'pmv_refx_hooko', 'pmv_refx_into', 'wmv_mh_x', 'wmv_refx_unbound',
                             'wmv_refx_into', 'wmv_refx2_atomo', 'wmv_refx_listo', 'wmv_refx_vect3o'),
    'f4:odpf0_refx_wmv_into_off': ('wmv_refx_into',),
    'f4:odpf0_refx_into_off': ('pmv_refx_into',),
    'pimf:smv_refx2_undf_off': ('smv_refx2_undf',),          # MC-F4 2026-12-30 (OBSERVED)
    'pimf:wmv_refx2_atomic_off': ('wmv_refx2_atomo',),
    'pimf:smv_refx_ptr_off': ('smv_refx_listo', 'smv_refx_strgx'),
    'pimf:wvect_refx_o_off': ('wvect_refx_longo',),
    'pimf:wmv_refx_ptr_o_off': ('wmv_refx_listo', 'wmv_refx_vect3o'),
    'pimf:rv_shared_mcf4_off': ('rvs_vect4x', 'rvs_refo_vectx', 'rvs_refo_code', 'rvs_refx_mhook'),
    'pimf:rv_shared_code_stamp': ('rvs_refo_code',),
    'pimf:wvn_refx_o_off': ('wvn3_refx_vect3o',),
    'pimf:sonl_refx_refo_off': ('sonl_refx_refo_listo', 'sonl_refx_refo_atomo', 'sonl_refx_refo_vect4o'),
    'pimf:watom_refo_atomx_off': ('watom_refo_atomx',),
    'pimf:watom_refx_atomo_fail_off': ('watom_refx_atomo_fail',),
    'f4:odpf0_refx_wmv_listo_off': ('wmv_refx_listo',),
    'f4:odpf0_refx_wmv_vect3o_off': ('wmv_refx_vect3o',),
    # MC-F4 2027-01-01 (OBSERVED)
    'pimf:merger_out_refx_off': ('gbv_merger_out_refx_hook',),
    'pimf:merge_out_refx_off': ('merge_out_refx',),
    'pimf:merger_out_var_refx_off': ('gbv_merger_out_refx_var',),
    'pimf:get_nil_merger_refo_refx_off': ('get_nil_merger_refo_refx',),
    'pimf:wvn_ref_mismatch_off': ('wvn3_refo_atomx', 'wvn3_refx_into', 'wvn3_refx_vect2x', 'wvn3_refx_vect4o'),
    'pimf:gv_var_yshared_off': ('gv_var2_refx_var', 'gv_var_refo_refx_hook', 'gv_var_refo_refx_var',
                                'gv_var_refx_hook', 'gv_var_refx_refo_var'),
    'pimf:get_nil_merger_refx_refo_off': ('get_nil_merger_refx_refo',),
    'pimf:get_nil_refx_var_off': ('get_nil_refo_refx_var', 'get_nil_refx_var'),
    'pimf:sve_copy_undf_off': ('sve_copy_refo2_undf', 'sve_copy_refo_undf', 'sve_copy_refo2_merger',
                              'sve_copy_refx_refo_merger'),
    'pimf:sve_old_version_refx_off': ('sve_vers_refx_strgx', 'sve_vers_refx_undf'),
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
    elif n == 'smv_tags5_off':
        F.F4_OFF.add('smv_tags5')
    elif n == 's_tag_mar2_off':
        F.F4_OFF.add('s_tag_mar2')
    elif n == 'soc_cancel_mdr2_off':
        F.F4_OFF.add('soc_cancel_mdr2')
    elif n == 'mid_unlink_s2_off':
        F.F4_OFF.add('mid_unlink_s2')
    elif n == 'pecxy_unlaid':
        F.NO_PECXY[0] = True
    elif n == 'pop32_plain_off':
        F.F4_OFF.add('pop32_plain')
    elif n == 'odpf0_refx_row0':
        SU.ODPF0_REFX_ROW = 0
    elif n == 'odpf0_refx_row3':
        SU.ODPF0_REFX_ROW = 3
    elif n == 'odpf0_refx_off':
        SU.ODPF0_REFX_ROW = None
    elif n == 'smv_mhook_r19_off':
        F.F4_OFF.add('smv_mhook_r19')
    elif n == 'c2p_const_em2_off':
        F.F4_OFF.add('c2p_const_em2')
    elif n in ('odpf0_refx_wmv_into_off', 'odpf0_refx_into_off', 'odpf0_refx_wmv_listo_off',
               'odpf0_refx_wmv_vect3o_off'):
        F.F4_OFF.add(n[:-len('_off')])          # MC-F4 2026-12-30: f4_count F4_SETUP rows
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
