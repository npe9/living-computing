"""pimf: family (E) of docs/pu_fast_plan.md F3, the code and module
built-ins (new_instruction, hash_on_constant, the atom guard).  See pimf.py
for the labels; ref/pu/readme/family_e.md for the write-up, and
ref/pu/synth_code.py for the harness.

(The file is named as the plan's brief asks.  It shadows the standard
library's `code` module for any program with ref/pimf first on sys.path;
pimf.py imports it by path, so a `code` already imported elsewhere does
not hide it.)

Written from the built-ins' contracts, NOT from the held words (so the
compare with ref/pu is not circular):
  HELD-SOURCE  new_instruction(^Inst, Tag, Value): PIMOS
               library/compiler/blt.kl1 611-613 (the operand order: the
               machine instruction is new_instruction(Tag, Value, ^Inst),
               x Tag, y Value, z the result; inst_tab.kl1 313: 22:D5,
               r_r_r) and its callers, which make the cell {Tag, Value}
               (library/loader/loader.kl1 254-331, library/kbn/kbn.kl1
               364-420, library/unloader/decoder.kl1 325: tag_and_value's
               inverse).  VPIM has no such built-in (PIM/m's own); the
               PIMOS manual does not list it.
  INFERENCE    Tag is a tag byte, 0..255 (state.py's 8-bit tag, the MRB
               its low bit); anything else is the built-in's exception
               (VPIM's convention: a non-integer operand is
               _ILLEGAL_INPUT_EXCP, a value out of range
               _RANGE_OVERFLOW_EXCP), Tag before Value; an unbound
               operand suspends (as every body built-in, blt.kl1's
               wait).  The exceptions and the suspension are classed,
               not modelled (Unreached naming the class, as scsi.py).
  HELD-SOURCE  the operands' dereference (vector.body_operand: the @(r1)
               / @(r2) subroutines 0d87 / 0d88 every body built-in
               uses, R03 := the position, HELD 429 / 610).
  HELD-SOURCE  hash_on_constant x, mask: VPIM klb_index.psl.c
               klb_hash_on_atom / klb_hash_on_integer (316-420; the
               precondition "Reg is dereferenced and its type decided",
               ATOM or INT only) and str_code.psl.c
               s_GetAddressHashOnValue (836-960): the slot is value &
               mask, the collision list is searched comparing VALUES
               (b_IfEqual), a hit jumps to the entry's relative address,
               a miss goes on.  The PIM/m table layout is PIMOS's:
               library/assembler/klb_opr.kl1 484-498 (r_c16_c16_16s_ha:
               {23:2D, op | reg << 16 | mask}, the else label, the table)
               and library/kbn/kbn.kl1 295-340 (out_hash_table,
               calc_offset, set_entry_part for hash_on_cnst: an empty slot
               {ATOM, 0}, else {INT, count << 16 | the pairs' offset from
               the slot}; a pair {key, {INT, target - (pair + 1) - 1}});
               pimm.py's i_hash_on_constant reads the same layout (miss =
               pc + 3 + the else cell, sx16).
  NOT MODELLED hash_on_constant on anything VPIM's precondition excludes
               (a REF, unbound, a structure): Unreached; the held words'
               exits are pinned OBSERVED in synth_code.py.
  HELD-SOURCE  atom(X): the PIMOS manual (e-builtin.tex 37-43): succeeds
               if X is an atom, fails otherwise, suspends if unbound.
               Only an operand held directly with its MRB off is
               modelled: the S stage's rows for the atom entry 3abe are
               not decided (synth_code.py, family_e.md), so an MRB-on
               word, a REF and an unbound operand are Unreached.

Every arm here is SYNTHETIC (ref/pu/synth_code.py: a pimf pre-state with
the instruction and its operands replaced, labelled SYNTHETIC and
MODEL-STARTED); the boot meets new_instruction first at instruction
523,134 and hash_on_constant at 2,445 (tools/boot_census/full_missing.tsv),
past u3e's 1157.
"""
import os as _os
import sysconfig as _sysconfig


def _library_code():
    """the standard library's `code` names (InteractiveConsole, ...) put
    here too, so a program that imports `code` with ref/pimf first on
    sys.path (pdb does) still finds them"""
    import importlib.util
    path = _os.path.join(_sysconfig.get_paths()['stdlib'], 'code.py')
    if not _os.path.exists(path):
        return
    spec = importlib.util.spec_from_file_location('_library_code', path)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    for k, v in vars(mod).items():
        if not k.startswith('_') and k not in globals():
            globals()[k] = v


_library_code()

import pimf  # noqa: E402
from pimf import routine, Unreached, sx16, fmt, M32, INT, ATOM, REF, REFx, UNDF  # noqa: E402
from vector import body_operand

TAG_MAX = 0xff          # INFERENCE: the tag byte


def _operand(m, n, pos, prior=()):
    """body_operand, or None for an unbound operand (the suspension)"""
    w = m.A(n)
    if pos == 2 and m.name == 'new_instruction' and (w[0] == REFx and m.M(w[1])[0] == 0x0b
                     # (a REFo to an unbound variable: ipl:boot/0 568909,
                     # the same exit; injection 'ni_unbound_off')
                     or w[0] == REF and m.M(w[1])[0] == UNDF
                     and 'ni_unbound_off' not in pimf.INJECTED) \
            and 'ni_hooked_off' not in pimf.INJECTED:
        # F4 twenty-third milestone (owner decision 25; OBSERVED ipl:boot/0
        # 556211, new_instruction's Value a REFx to a variable a b_and goal
        # is hooked on): 0d88 -> 0dd2 -> 0de0-0de2 (jr 2) -> 0dda 'opd9 <-
        # XR' (0de0's R11, operand 1's value) -> 0de3 'opda <- MAR1' -> 4d80,
        # the shared suspension (bodies.body_builtin_suspend).  Injection
        # 'ni_hooked_off' (the old raise)
        import bodies
        bodies.body_builtin_suspend(m, w, [w], pos, prior)
    if w[0] & ~1 == UNDF:
        return None
    if w[0] & 1 and w[0] < 0x10 and w[0] & ~1 != REF:
        # an operand held directly with its MRB on: 0d87 / 0d88's MRB arm
        # (0d92, MCF EM1 04) is not decided, so neither is what 1ead / 1eae
        # test (synth_code.py OBSERVED)
        raise Unreached('%s: an MRB-on operand %s held directly, not modelled' % (m.name, fmt(w)))
    if w[0] & ~1 == REF:
        from guards import sderef
        v, refs = sderef(m, w)
        if v is None:
            return None
    return body_operand(m, n, pos)


@routine('new_instruction')
def new_instruction_1eaa(m):
    """A[z] := {Tag, Value}: Tag = A[x] (an integer 0..255), Value = A[y]
    (an integer, its value kept); both dereferenced (R03 := 1, then 2)"""
    tx, vy = (m.y, m.x) if 'newinst_swap' in pimf.INJECTED else (m.x, m.y)
    t = _operand(m, tx, 1)
    if t is None:
        raise Unreached('new_instruction: suspend (not modelled)')
    v = _operand(m, vy, 2, (t,))
    if v is None:
        raise Unreached('new_instruction: suspend (not modelled)')
    if t[0] & ~1 != INT:
        raise Unreached('new_instruction: exception illegal 1 (not modelled)')
    if v[0] & ~1 != INT:
        raise Unreached('new_instruction: exception illegal 2 (not modelled)')
    tmax = 0x3f if 'newinst_tag6' in pimf.INJECTED else TAG_MAX
    if not 0 <= t[1] <= TAG_MAX:
        raise Unreached('new_instruction: exception range 1 (not modelled)')
    m.setA(m.z, (t[1] & tmax, v[1] & M32))


def _slot_key(w):
    return w[1] & M32


@routine('hash_on_constant')
def hash_on_constant_2437(m):
    """{23:2D, x, mask}, the else cell, mask + 1 slots, the pairs (layout
    above): A[x] an ATOM or INT held directly; slot = pc + 2 + (value &
    mask); a pair whose key's VALUE equals A[x]'s: R04 := the pair's
    second cell + 1 + its offset; else R04 := pc + 3 + the else cell"""
    w = m.A(m.x)
    if w[0] & ~1 == pimf.REF and 'hoc_ref_off' not in pimf.INJECTED:
        # F4 thirty-third milestone (OBSERVED ipl:boot/0 199977653, with the
        # S stage's dereference as switch_on_constant's, f4_count's
        # 'hoc_deref'): through a REF as switch_on_constant: the value in
        # A[x], a REFo's cell freed when its MRB is off; unbound: noted.
        # Injection 'hoc_ref_off' (the old raise)
        from guards import free_refo, note_suspension, refx_value
        v = m.M(w[1])
        m.w10 = w
        if v[0] == UNDF:
            note_suspension(m, w)
            return
        if v[0] & ~1 not in (INT, ATOM):
            raise Unreached('hash_on_constant through %s to %s, not run' % (fmt(w), fmt(v)))
        m.setA(m.x, refx_value(v))
        if w[0] == pimf.REF and not v[0] & 1:
            free_refo(m, w)
        ref, w = w, refx_value(v)
        hash_search(m, w)
        return
    if w[0] & ~1 not in (INT, ATOM):
        raise Unreached('hash_on_constant on %s: outside VPIM\'s precondition (not modelled)'
                        % fmt(w))
    # F4 eleventh milestone: the held words leave W10 := A[x] (OBSERVED at
    # ipl:boot/0 43; read by start_shoen's 46bc, the next instruction)
    m.w10 = w
    hash_search(m, w)


def hash_search(m, w):
    """hash_on_constant's table (above) for the word w"""
    mask = m.c16
    # the else cell relative to pc + 3 (pimm.py); the injection reads it
    # relative to the cell itself + 1 (klb_opr's Myaddress + 1 alone)
    miss = m.pc + (2 if 'hash_miss_pc2' in pimf.INJECTED else 3) + sx16(m.M(m.pc + 1)[1])
    slot = m.pc + 2 + (w[1] & mask)
    st = m.M(slot)
    if st[0] != INT:
        # R03 := the slot's count field with the slot's tag (see below)
        if 'hash_r03_off' not in pimf.INJECTED:
            m.setR(3, (st[0], st[1] >> 16))
        m.jump(miss)
        return
    n, off = st[1] >> 16, sx16(st[1] & 0xffff)
    for k in range(n):
        e = slot + off + 2 * k
        key = m.M(e)
        same = key == w if 'hash_compare_tag' in pimf.INJECTED else _slot_key(key) == _slot_key(w)
        if same or k == n - 1:
            # R03, the loop count (a side effect no contract names): as
            # switch_on_constant's lc (HELD 351, 356, 942, guards.py), the
            # count left, n - 2 - k, 0 at the last pair; an empty slot
            # leaves the slot's own word >> 16 (2473 loads R03 from it
            # before the test: OURS, read from the held word)
            if 'hash_r03_off' not in pimf.INJECTED:
                m.setR(3, (INT, max(n - 2 - k, 0)))
        if same:
            m.jump(e + 2 + sx16(m.M(e + 1)[1]))
            return
    m.jump(miss)


def module_walk(m, a, key):
    """pimf.module_entry's walk (TM-662 fig. 2; the firmware's 4c4c-4c5b,
    HELD 32) that gives None for a predicate the module does not hold
    (an empty slot, or no key equal in the slot's pairs): -> (code, R03)"""
    table = a + 2 + m.M(a + 1)[1]
    slot = table + 1 + (key[1] & m.M(table)[1])
    st, sv = m.M(slot)
    if st != INT:
        return None
    cnt = sv >> 16
    for k in range(cnt):
        p = slot + sx16(sv) + 2 * k
        if m.M(p) == key:
            # R03, the walk's count: n - 2 - k, 0 at the last pair, as
            # switch_on_constant's lc (HELD 351, 356, 942) and
            # hash_on_constant's; pimf.module_entry gives n - 1 - k, the
            # same at the last pair (its one HELD sample, 32), one more
            # before it (SYNTHETIC here: family_e.md, open)
            r03 = cnt - k - 1 if 'p2c_r03_entry' in pimf.INJECTED else max(cnt - 2 - k, 0)
            return (p + 1 + sx16(m.M(p + 1)[1])) & M32, r03
    return None


@routine('predicate_to_code')
def predicate_to_code_1ae4(m):
    """predicate_to_code(Module = A[x], Name = A[y], Arity = A[z], ^Code =
    A[w4]), two cells (w4 the second cell's top byte, as pimm.py and
    inst_tab.kl1's r4): the PIMOS manual (e-builtin.tex 1289-1302): the
    module's code for Name / Arity, else a 3-vector {Module, Name, Arity};
    an exception for a Module not a module, a Name not an atom, an Arity
    not a non-negative integer; suspend if one is unbound.  The key is
    pimm.py's and the loader's: arity << 24 | (atom + arity), an ATOM cell
    (library/kbn/kbnatom.kl1); the walk the external call's; Code = {COD,
    the predicate's code} (pimm.py, the manual's code_to_predicate
    "<Code address - 3>").  An Arity over 255 has no key: no such predicate
    (INFERENCE).  The 3-vector comes off f3p (VPIM's new vector; pimf.popn)"""
    ops = []
    for n, pos in ((m.x, 1), (m.y, 2), (m.z, 3)):
        w = _operand(m, n, pos)
        if w is None:
            if 'p2c_suspend_off' in pimf.INJECTED:
                raise Unreached('predicate_to_code: suspend (not modelled)')
            # F4 thirty-third milestone (owner decision 25's standing rule;
            # OBSERVED ipl:boot/0 191143235, Module unbound: 1ae4 0d87 ..
            # 0de0 0dd9 4d80): the shared suspension.  Injection
            # 'p2c_suspend_off' (the old raise)
            import bodies
            from guards import sderef
            return bodies.body_builtin_suspend(m, m.A(n), sderef(m, m.A(n))[1], pos, ops)
        ops.append(w)
    mod, name, ar = ops
    if mod[0] != pimf.MOD:
        raise Unreached('predicate_to_code: exception illegal 1 (not modelled)')
    if name[0] & ~1 != ATOM:
        raise Unreached('predicate_to_code: exception illegal 2 (not modelled)')
    if ar[0] & ~1 != INT:
        raise Unreached('predicate_to_code: exception illegal 3 (not modelled)')
    if ar[1] >> 31 and 'p2c_no_sign_check' not in pimf.INJECTED:
        raise Unreached('predicate_to_code: exception range 3 (not modelled)')
    w4 = m.M(m.pc + 1)[1] >> 24
    hit = None
    if ar[1] <= 255:
        key = (ATOM, ar[1] << 24 | (name[1] + ar[1]) & 0xffffff)
        if 'p2c_key_no_plus' in pimf.INJECTED:
            key = (ATOM, ar[1] << 24 | name[1] & 0xffffff)
        hit = module_walk(m, mod[1], key)
    if hit is not None:
        m.setA(w4, (pimf.COD, hit[0]))
        m.setR(3, (INT, hit[1]))
    else:
        c = m.popn(3)
        for i, w in enumerate((mod, name, ar)):
            m.setM(c + i, w)
        m.setA(w4, (pimf.VECT0 + 6, c))
    m.setR(4, (pimf.COD, m.pc + 2))
    m.npc = m.pc + 2


@routine('atom')
def atom_3abe(m):
    """atom(X): an atom held directly, MRB off: on; another tag held
    directly with its MRB off: the guard fails, R04 := R11 (the fail
    exit 3abf-3ac0, as integer's 3ac2-3ac3)"""
    w = m.A(m.x)
    if w[0] & 1 or w[0] & ~1 in (REF, UNDF):
        raise Unreached('atom on %s: the S stage\'s row for it is not decided (not modelled)' % fmt(w))
    if w[0] == ATOM:
        return
    from guards import fail_alt, fail_alt_plus1
    (fail_alt_plus1 if 'atom_fail_plus1' in pimf.INJECTED else fail_alt)(m)


# -- F4 thirty-third milestone (2026-12-19): the late-route kinds with no
# routine (census: past 192.5M).  Contracts: pimm.py's i_code / i_module /
# i_unbound / i_code_to_predicate (PIMOS manual, e-builtin.tex 86-109,
# 1304-1311); SYNTHETIC on the held words (f4_arms code_*, module_*,
# unbound_*, c2p_*), NOT yet met on the carried run.
def _pred_head(m, code, what):
    """(module, head word) of a code address: the head at code - 2"""
    head = m.M(code - 2)
    if head[0] != pimf.PREDH:
        raise Unreached('%s: no predicate head at %08x' % (what, code - 2))
    return (code - 2 - (head[1] & 0xffffff)) & M32, head


@routine('code')
def code_3aca(m):
    """guard code(X, ^Arity, ^Module, ^Position), two cells (w4 the second's
    top byte): a code held directly: 3acb-3acf, 3aeb: the head's top byte,
    {MOD, the module}, the head's offset + 2.  Anything else NOT run: an INTo /
    ATOMo enters 3ada, which adds 1 to an XR no word has set, so the fail row
    of the multiway at 3aca is not decided"""
    w = m.A(m.x)
    if pimf.VECT0 <= w[0] <= pimf.VECT and not w[0] & 1 and 'code_vect_off' not in pimf.INJECTED:
        # (a short vector held directly fails, 3aca 3ac6, R04 := R11 as it
        # is, with f4_count's code_at_entry reading: F4 thirty-third
        # milestone, OBSERVED ipl:boot/0 199878607, a VECT3o; injection
        # 'code_vect_off')
        from guards import fail_alt
        fail_alt(m)
        return
    if w[0] != pimf.COD or 'guard_code_off' in pimf.INJECTED:
        raise Unreached('code on %s, not run' % fmt(w))
    mod, head = _pred_head(m, w[1], 'code')
    m.setA(m.y, (INT, head[1] >> 24))
    m.setA(m.z, (pimf.MOD, mod))
    m.setA(m.M(m.pc + 1)[1] >> 24, (INT, (head[1] & 0xffffff)
                                    + (0 if 'guard_code_pos' in pimf.INJECTED else 2)))
    m.setR(4, (pimf.COD, m.pc + 2))     # 3acb, 3aeb an end word that leaves it
    m.npc = m.pc + 2


@routine('module')
def module_3ac7(m):
    """guard module(X, ^Size): a module held directly: its descriptor's low
    24 bits (3ac7-3ac9); an INTo / ATOMo / a vector held directly fails
    (3ad7-3ada).  A REF: NOT run"""
    from guards import fail_alt_plus1
    w = m.A(m.x)
    if 'guard_module_off' in pimf.INJECTED:
        raise Unreached('module on %s' % fmt(w))
    if w[0] in (INT, ATOM) or pimf.VECT0 <= w[0] <= pimf.VECT and not w[0] & 1 \
            and 'module_vect_off' not in pimf.INJECTED:
        # (a short vector too: F4 thirty-third milestone, OBSERVED
        # ipl:boot/0 199878605, a VECT3o; injection 'module_vect_off')
        fail_alt_plus1(m)
        return
    if w[0] != pimf.MOD:
        raise Unreached('module on %s, not run' % fmt(w))
    m.setA(m.y, (INT, m.M(w[1])[1] & (M32 if 'guard_module_whole' in pimf.INJECTED else 0xffffff)))


@routine('unbound')
def unbound_1df1(m):
    """unbound(X, ^Result): X bound and held directly: {X}, a one-cell
    vector off R19 (1df8-1dfa); one REFo to an unbound variable: the
    3-vector {0, the variable's address, the reference} off f3p (1dfb-1e00;
    cell 0 the word read at 1dfb, 0 here: the cluster, INFERENCE).  Chains,
    hooked variables, a REF to a value: NOT run"""
    w = m.A(m.x)
    if 'unbound_off' in pimf.INJECTED:
        raise Unreached('unbound on %s' % fmt(w))
    if w[0] & ~1 != REF and w[0] != UNDF:
        c = m.pop1()
        m.setM(c, w)
        m.setA(m.y, (0x12, c))
        m.setR(3, (INT, 0xd))
    elif (w[0] == REF or w[0] == REFx and 'unbound_refx_off' not in pimf.INJECTED) \
            and m.M(w[1])[0] in (UNDF, 0x0a, 0x0b, 0x0c, 0x28):
        # (a hooked one, a merger's input (199878307) the same; a REFx the same, the REFx as held: F4 thirty-third milestone,
        # OBSERVED ipl:boot/0 199878307; injection 'unbound_refx_off')
        c = m.popn(3)
        m.setM(c, (INT, 0))
        m.setM(c + 1, (INT, w[1]))
        m.setM(c + 2, w)
        m.setA(m.y, (0x16, c))
        m.setR(6, (INT, m.x))       # 0d78 / 0d7b: R06 := MDR2 := the x field (4 and 0e OBSERVED), on a REF
    else:
        raise Unreached('unbound on %s, not run' % fmt(w))
    if 'unbound_w10_off' not in pimf.INJECTED:
        m.w10 = w                   # 1df3 W10 := XR, the operand (OBSERVED)


@routine('code_to_predicate')
def code_to_predicate_1b09(m):
    """code_to_predicate(Code, ^Module, ^Name, ^Arity, ^Info), two cells (w4,
    w5 the second's two top bytes): Code held directly: {MOD, m}, the name
    [Code - 4], the head's top byte, [Code - 3] (1b0a-1b11).  A REF and the
    exception: NOT run"""
    from vector import end_two_cells
    w = m.A(m.x)
    if w[0] != pimf.COD or 'c2p_off' in pimf.INJECTED:
        raise Unreached('code_to_predicate on %s, not run' % fmt(w))
    mod, head = _pred_head(m, w[1], 'code_to_predicate')
    w45 = m.M(m.pc + 1)[1]
    m.setR(3, (INT, 1))
    m.setA(m.y, (pimf.MOD, mod))
    m.setA(m.z, m.M(w[1] - 4))
    m.setA(w45 >> 24, (INT, head[1] >> 24))
    m.setA(w45 >> 16 & 0xff, m.M(w[1] - 3))
    end_two_cells(m)
