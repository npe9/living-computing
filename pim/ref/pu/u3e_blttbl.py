#!/usr/bin/env python3
"""The table new_atom's slow arm reads (3000 + decode index), and the
pseudo machine's packet drain (U3e, F3 family (C) leftovers, 2026-12-08;
ref/pu/readme/u3e.md "U3e, F3 family (C) leftovers: the builtin table").

    python3 ref/pu/u3e_blttbl.py [-v]
    python3 ref/pu/u3e_blttbl.py --inject NAME

The first eight checks are static readings of held files only; each pins
what was read.  The decision-8 checks (below, after the drain) also run
new_atom on the held words.  Nothing here moves a u3e pin.

The table.  u3e's firmware-order run stops at 475 in new_atom's slow arm:
4e84 reads [3200 + (IR >> 24)] = cell 32d2 (ref/pu/u3e_atom.py; 3200 =
3000 + 200h, 200h + opcode = the decode index of class 2).
  - csp_names (HELD-SOURCE): the CSP's own table of KL1 builtins,
    pimmcsp##csp_kl1_blt_table (its integer/atom fact pairs), names
    decode index 2d2 'newatm'.  All its 51 indices lie in 2c0-37a.
  - csp_reader (HELD-SOURCE): pimmcsp##csp_cstrace_handler
    make_builtin_table/1 @15c puts the integers 3000, 33ff, 32c0 (@16b-
    @16d, KL0 put_integer a7) and calls make_builtin_table/5 @3b2, which
    sends get/4 with the atom mm (@3c8-@3ca: the PE's main memory, as
    csp_pes firm_version/3 sends get/4 with wcs).  csp_pes has the slots
    blttbl_size (255) and blttbl.  So the CSP READS PE memory 32c0-33ff
    as its builtin table, one word per decode index from base 3000: the
    per-index reading of 3000-33ff (INFERENCE in u3e_atom.py) now has a
    held reader and held names.  It is a reader, not a writer.
  - sysinit_blocks (format MEASURED; the loader's mechanism INFERENCE):
    sysinit's init microcode 5100-5123 sets MAR1 := a destination, calls
    5171 (or 51a8), and the next JMPF 1 jump within four words goes to a
    source block in the WCS
    image; the block's header word holds a count (low half) and a flag
    (high half: 1 = one WCS word per memory word, 0 = four data words
    (two 32-bit values each, high half first) then one word of eight tag
    bytes).  The blocks: 0, 40, 200 (two), 400, 800, 2000, 2800, 3000,
    3c00 (and 4a00 from 7fe0, past sysinit's end: open).  3000's block
    covers 3000-320c only, so 32d2 is NOT written by sysinit.
  - sysinit_mnemonics: the flag-1 block 5b80 -> 800-bff is
    pu_sysinit's mnemonic table (count 400, name i at 5b81 + i), so
    memory 800 + i holds decode index i's mnemonic.  This corroborates
    the loader reading.
  - sysinit_3000: what the sysinit block puts at 3000-320c: 32 words
    tagged 0c pointing into the 3c00 block (3df4, 3df9, .. step 5), then
    exception texts ("Exception (00) : (not defined)" ..) and KL0 code
    (tags 20-24).  That is the PSI-III's (KL0) use of the region, not a
    per-index table: if the Pseudo PIM/m PE shares the PSI-III's memory
    (INFERENCE, u3e.md "the goal packet into the PE"), the KL1 side must
    re-lay 3000-33ff, by a writer not found.
  - immediates: every microword (image 2, syspsi, sysinit) whose S2
    immediate (rassy's sc2f/8 reading) lies in 3000-33ff, pinned.  The
    image-2 ones are the three reads 1980 / 1b88 / 4e84 (3200); syspsi
    6e04-6e0d passes (3000, 3ff) to 6e5e with (1800, 7ff), (4000, 200)
    (a region walk that reads: MDR1 <- [MAR1++], INFERENCE); sysinit 511a
    is the loader's destination.  No word writes the region by immediate.
  - csp_constants: the five CSP-side packages' integer and put_integer
    constants in 3000-33ff: the three above, csp_halt_interrupt @726
    integer 3000, pimscsi scsi_device a7 3100 (twice), and the integer
    3201 (12801) at a class-header-like cell of many classes (version-
    like, not an address: INFERENCE), counted.
  No held writer of 3000-33ff (or of 32d2) is found (the second pass below
  widens the search).  Searched: the three
  microcode images and sysinit by immediate; the CSP, FEP, SCSI and util
  packages by constant; the decompiled IPL (asm/kl1decomp.py, every
  module) and the PIMOS KL1 source (pimos.tar.Z) for 3000-33ff literals;
  the IPL image loads at e0000000 (asm/kbn.py), not in the region.

The pseudo machine's packet drain (u3e.md "the goal packet into the PE":
the recorded packets go to send_to_PE/2 directly, an OURS hop).
  - pmp_drain (HELD-SOURCE listing): pimmcsp##pseudo_multi_psi
    execute/4 @10c's device arm @11f: clause 1 sends unlock_buffer/1 to
    the fep_pe_instance (@124-@128) and then send_to_PE/2 with the packet
    (@12c); clause 2 (@12d-@142, want_to_write_pe not nil) sends
    maintain_write_queue/1 and goes on to execute_for_device/3, and the
    @144 arm (suspend_pe) enter_write_queue/2.  So the OURS hop is clause
    1 without its unlock_buffer/1: equal while no writer holds the PE's
    buffer (INFERENCE).  Running the held arm needs the stream element
    fep_invoker goal/8 @a8 puts, and the process (spawn_process/1,
    stream_set get/2 in $or$3/4 @5e1) stood in: not done here.

Decision 8 (owner, 2026-12-08, docs/pu_fast_plan.md; ref/pu/readme/u3e.md
"decision 8: the builtin table's entry format"): what an entry is, and
32d2 laid by that rule.  The readers and the rule are in the comment block
above entry(); the checks:
  - csp_format (HELD-SOURCE): get_type/3 splits a word into Type = bits
    24..16 and Value = bits 15..0; is_apply/2 wants Value 80; the goal
    converter names such a D-code goal 'apply'.
  - rule_table: the CSP's 51 names -> instruction (docs/kl1_encoding.md)
    -> directions (asm/bltdir.py, PIMOS's compiler table, HELD-SOURCE):
    48 with directions, 3 without operands; new_atom 'o' -> 00010000.
  - callers: 4e4f's three entries (unbound, new_atom, new_module) load
    W11, the first saved input, iff bltdir gives the routine an input
    (static, NOT a full discrimination of the count).
  - dcode_table: the second table 4eec reads, [300 + opcode]; sysinit's
    two blocks at 200 hold {00, 0} at 3d2.
  - na_run: new_atom at u3e's 475 (firmware order, a copy of the state)
    with BLT_RULES on (word-scoped, INFERENCE, inert in pu.py) and
    BLT_OURS laid (32d2 {INTo, 00011000}, 3d2 {COD, 2d2}: OURS, rows in
    ref/pu/readme/boot_assumptions.md): 100 held words to the end, the
    writes pinned (NA_PINNED): the argument count {3c, 1}, a fresh
    variable in A05 and the record, the code cell {COD, 2d2}, the goal
    hooked {HOOKo, rec} at (10 : 67), R16 + 1, crr - 1.
  - undetermined: bits 15..0, bits 31..25 and the tag varied: the same
    writes (the tag rides into R03, a scratch count: compared untagged).
  - u3e_past_475: u3e's own harness with the same rules and cells: 472
    matched, then 475 runs its 100 words and the pimm.py compare differs
    there by design (the firmware defers the atom).
apply_blttbl(p, on) is the hook for another run (F4) to apply both.

Second pass (2026-12-10; ref/pu/readme/u3e.md "F3 (C) leftovers, second
pass"): the table's held names, and the search widened.
  - csp_constants also scans get_integer (pmi 27) and hash keys: one more
    hit, csp_halt_interrupt @73e get_integer 3000, the halt code in
    halt_check/4's switch (1000, 1001, 3000), not an address.
  - table_macro (HELD-SOURCE): pimmcsp##csp_cstrace_macro, the
    compile-time macros csp_cstrace_handler is built with, names 3000
    klb_instruction_type_table_base, 32c0 kl1_instruction_type_table_base
    and 33ff kl1_instruction_type_table_end (the reader's three
    put_integers), and 16 one-bit instruction types: proceed_type 1 ..
    apply_type 80 (is_apply's 80) .. body_builtin_type 1000,
    guard_builtin_type 2000, other_klb_type 4000, reserved_type 8000.  So
    bits 15..0 of an entry are the instruction's type flag (INFERENCE from
    the names: the value is not read by new_atom's path).
  - param_step_table (HELD-SOURCE): PIMM.PARAM's "Console Break Control
    Table" section gives step_control_table 16'3000, "Step Control
    Table"; the CSP's csbreak address table puts it at offset 72 (the
    (10 : 72) cell, INFERENCE as the other (10 : N) names); no image-2
    word names that cell by immediate.  A base, not the contents.
  - two_stores: 32d2 is also an image-2 microword (set_marked_value's
    select-d word that F4's fourteenth milestone read as R19); 4e84 reads
    memory 3200 + opcode.  Two stores, one number: the question is
    unchanged.  Image 1 equals syspsi 0..57ff (checked).

INJECTIONS (--inject NAME), OBSERVED 2026-12-08 (re-run 2026-12-10 with the
second pass's checks: 20 of 20 caught, sets unchanged; 2026-12-11: + v_body_builtin_off, 21), each fails only the
checks named:
  - blt_index_plus1: the fact pairs read one index high.  Fails:
    csp_names, rule_table.
  - reader_base_3100: the reader's base taken as 3100.  Fails:
    csp_reader.
  - loader_src_next: the loader's source taken one word later (the
    jump's target + 1).  Fails: sysinit_blocks, sysinit_mnemonics,
    sysinit_3000.
  - blocks_untagged: every block read one WCS word per memory word.
    Fails: sysinit_3000, dcode_table.
  - scan_no_syspsi: syspsi left out of the immediate scan.  Fails:
    immediates.
  - drain_order_swapped: the arm's sends read in the other order.
    Fails: pmp_drain.
  - ir_s2_off: 4e85 back to R00.  Fails: na_run (STOP 4e8b, [3200]
    never written), u3e_past_475.
  - cnd1_borrow: 4e8a's carry read as borrow (the other arm, no frame
    saved: 63 words).  Fails: na_run, u3e_past_475.
  - n_out_0: 32d2 = 00000000 (no output: 90 words, A05 kept).  Fails:
    na_run, u3e_past_475.
  - n_in_1: 32d2 = 00110000 (W11 saved: 101 words).  Fails: na_run,
    u3e_past_475.
  - hook_mrb_on: bit 24 set ({HOOKx, rec} at (10 : 67), 102 words).
    Fails: na_run, u3e_past_475.
  - dcode_not_cod: 3d2 = {00, 2d2} (4ef5's indirect read: STOP 4e53).
    Fails: na_run, u3e_past_475.
  - dirs_swapped: bltdir's i / o swapped.  Fails: rule_table.
  - csp_mask_ff: get_type's mask read as ff.  Fails: csp_format.
  - dcode_imm_unrotated: 4eec / 4ef0's immediate not byte-rotated.
    Fails: dcode_table.
  - unread_bit16: bit 16 among the varied fields.  Fails: undetermined.
  - const_no_getint (2026-12-10): get_integer left out.  Fails:
    csp_constants.
  - macro_pairs_shifted (2026-12-10): the macro constants paired one
    clause off.  Fails: table_macro.
  - param_key_word (2026-12-10): step_control_word read for the table.
    Fails: param_step_table.
  - wcs_img1 (2026-12-10): 32d2 looked up in image 1.  Fails: two_stores.
  - v_body_builtin_off (2026-12-11, F4 sixteenth milestone): 32d2's bits
    15..0 back to 0.  Fails: rule_table (only: new_atom's path does not
    read them; na_run and u3e_past_475 unchanged).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', '..', 'asm')]
import mekbn                       # noqa: E402
import ptfdump                     # noqa: E402
import pu as PU                    # noqa: E402
import pu_store                    # noqa: E402

LO, HI = 0x3000, 0x33ff
NEW_ATOM_INDEX = 0x2d2
INIT_END = pu_store.INIT_BASE + 8286

# injections
INDEX_PLUS = [0]
READER_BASE = [0x3000]
SRC_NEXT = [0]
UNTAGGED = [False]
SCAN_IMAGES = ['img2', 'syspsi', 'sysinit']
DRAIN_SWAP = [False]

_CLASSES = {}


def cls(pkg, name):
    if pkg not in _CLASSES:
        _CLASSES[pkg] = {c['id']: c for c in ptfdump.parse(pkg)[2]}
    c = _CLASSES[pkg][name]
    return c, ptfdump.cells(c)[0]


def cell_text(c, cs, n):
    for cell in cs:
        if cell[0] == n:
            return ptfdump.show(c, cell)
    return None


# ---- the CSP's names and reader ----

def csp_names():
    c, cs = cls('pimmcsp', 'pimmcsp##csp_kl1_blt_table')
    names = {}
    for i, a in ptfdump.pairs(c, cs):
        names.setdefault(i + INDEX_PLUS[0], a)
    return names


READER_CELLS = {0x16b: 'pmi a7  02 30 00', 0x16c: 'pmi a7  01 33 ff', 0x16d: 'pmi a7  00 32 c0',
                0x16e: 'pmi 60  00 02 42   -> @3b2', 0x3c8: 'pmi-atom put r0, mm',
                0x3ca: 'selector get/4'}


def csp_reader():
    c, cs = cls('pimmcsp', 'pimmcsp##csp_cstrace_handler')
    got = {n: cell_text(c, cs, n) for n in READER_CELLS}
    lo, hi, first = (int(got[n].split()[3] + got[n].split()[4], 16) for n in (0x16b, 0x16c, 0x16d))
    p, _pcs = cls('pimmcsp', 'pimmcsp##csp_pes')
    tr = ' '.join(ptfdump.trailer(p, ptfdump.cells(p)[1]))
    slot = 'blttbl_size 16 255' in tr and 'blttbl 16 0' in tr
    return got, (lo, hi, first), slot


# ---- sysinit's loader ----

def loader_pairs():
    """(destination, source) for each call of 5171 / 51a8 in 5101-5123:
    the destination is the S2 immediate of the word before the call
    (None where MAR is loaded from a register), the source the target of
    the first JMPF 1 jump in the next four words (5119 follows 51a8 two
    words later, 5120 follows 5171 after a call of 51d0)."""
    st = pu_store.stores()
    out = []
    for a in range(0x5101, 0x5124):
        x = st.iw(a)
        if mekbn.jk(x) == 5 and mekbn.field(x, 'EM') in (0x5171, 0x51a8):
            prev = st.iw(a - 1)
            sc = mekbn.field(prev, 'SC2F')
            dst = PU.sc2_imm_rassy(prev, sc) if mekbn.field(prev, 'SD2F') and 8 <= sc <= 0xc \
                and mekbn.jk(prev) != 1 else None
            for b in range(a + 1, a + 5):
                k, tgt, _c = mekbn.flow(b, st.iw(b))
                if k == 'jump':
                    out.append((dst, tgt + SRC_NEXT[0]))
                    break
    return out


def unpack(src):
    """(flag, count, [(tag, value)]) of a sysinit block at WCS address src."""
    st = pu_store.stores()
    h = st.iw(src)
    flag, n = h >> 48, h & 0xffffffff
    out = []
    if flag == 1 or UNTAGGED[0]:
        out = [(None, st.iw(src + 1 + i) if src + 1 + i < INIT_END else None) for i in range(n)]
        return flag, n, out
    a = src + 1
    while len(out) < n:
        if a + 4 >= INIT_END:
            break
        ds = [st.iw(a + i) for i in range(4)]
        tw = st.iw(a + 4)
        vals = []
        for d in ds:
            vals += [d >> 32, d & 0xffffffff]
        out += [((tw >> (56 - 8 * i)) & 0xff, v) for i, v in enumerate(vals)]
        a += 5
    return flag, n, out[:n]


BLOCKS_PINNED = [
    (None, 0x5270, 0, 0x5), (0x0040, 0x5580, 0, 0x140),
    (0x0200, 0x5380, 0, 0x1f4), (0x0400, 0x6c10, 0, 0x2fd), (0x0800, 0x5b80, 1, 0x400),
    (0x2000, 0x5f92, 1, 0xa0), (0x2800, 0x6033, 0, 0x140), (0x0200, 0x58e0, 0, 0x280),
    (0x3000, 0x56d0, 0, 0x20d), (0x3c00, 0x6290, 0, 0x4c9), (0x4a00, 0x7fe0, None, None),
]


def sysinit_blocks():
    out = []
    for dst, src in loader_pairs():
        if src >= INIT_END:
            out.append((dst, src, None, None))
            continue
        flag, n, _ws = unpack(src)
        out.append((dst, src, flag, n))
    return out


def covers(blocks, addr):
    return [(d, s) for d, s, f, n in blocks if n is not None and d is not None and d <= addr < d + n]


# ---- the immediate scan ----

IMM_PINNED = {
    'img2': {0x1980: 0x3200, 0x1b88: 0x3200, 0x4e84: 0x3200},
    'syspsi': {0x043f: 0x3000, 0x4495: 0x2c00, 0x4ea1: 0x3000, 0x618e: 0x3000, 0x61a0: 0x3000,
               0x682f: 0x3100, 0x6835: 0x3100, 0x6a13: 0x3000, 0x6af7: 0x3000, 0x6c5a: 0x3000,
               0x6e08: 0x3000, 0x7595: 0x3000, 0x7abc: 0x3000, 0x7cbe: 0x3000},
    'sysinit': {0x511a: 0x3000},
}


def immediates():
    fw = mekbn.Firmware()
    st = pu_store.stores()
    imgs = {'img2': list(enumerate(fw.img2)), 'syspsi': list(enumerate(mekbn.syspsi())),
            'sysinit': [(a, st.iw(a)) for a in range(pu_store.INIT_BASE, INIT_END)]}
    got = {}
    for nm in SCAN_IMAGES:
        hits = {}
        for a, x in imgs[nm]:
            if not x:
                continue
            sc = mekbn.field(x, 'SC2F')
            if mekbn.field(x, 'SD2F') and 8 <= sc <= 0xc:
                v = PU.sc2_imm_rassy(x, sc)
                # 2c00 kept: 4495's table base just below the region
                if v is not None and (LO <= v <= HI or v == 0x2c00):
                    hits[a] = v
        got[nm] = hits
    return got


# ---- the CSP-side constants ----

CONST_PINNED = {('pimmcsp', 'pimmcsp##csp_cstrace_handler', 0x16b): 0x3000,
                ('pimmcsp', 'pimmcsp##csp_cstrace_handler', 0x16c): 0x33ff,
                ('pimmcsp', 'pimmcsp##csp_cstrace_handler', 0x16d): 0x32c0,
                ('pimmcsp', 'pimmcsp##csp_halt_interrupt', 0x726): 0x3000,
                ('pimscsi', 'pimscsi##scsi_device', 0x42b): 0x3100,
                ('pimscsi', 'pimscsi##scsi_device', 0x462): 0x3100,
                # second pass: get_integer 3000 in halt_check/4's switch on the
                # halt code (1000 trace_begin, 1001 synchronized_gc, 3000):
                # a halt code, not an address
                ('pimmcsp', 'pimmcsp##csp_halt_interrupt', 0x73e): 0x3000}
V3201_PINNED = 54


def csp_constants():
    """integer cells, put_integer (a7) and, since the second pass
    (2026-12-10), get_integer (pmi 27, the compiled-fact shape) and hash
    keys in 3000-33ff."""
    hits, n3201 = {}, 0
    for pkg in ('pimfep', 'pimscsi', 'pimmcsp', 'pimmutil', 'mpsicspR'):
        for c in ptfdump.parse(pkg)[2]:
            for n, t, lo, v in ptfdump.cells(c)[0]:
                if t == 0xa0:
                    for key, _a, _b in v[2]:
                        if key and isinstance(key[2], int) and LO <= key[2] <= HI:
                            hits[(pkg, c['id'], n)] = key[2]
                    continue
                if not isinstance(v, int):
                    continue
                if t == 0 and LO <= v <= HI:
                    if v == 0x3201:
                        n3201 += 1
                    else:
                        hits[(pkg, c['id'], n)] = v
                elif t in (0x20, 0x21) and v >> 24 == 0xa7 and LO <= v & 0xffff <= HI:
                    hits[(pkg, c['id'], n)] = v & 0xffff
                elif t == 0x20 and v >> 24 in GETINT_OPS and LO <= v & 0xffff <= HI:
                    hits[(pkg, c['id'], n)] = v & 0xffff
    return hits, n3201


GETINT_OPS = [0x27]                     # injection const_no_getint: []


# ---- the table's held names (second pass, 2026-12-10) ----
#
# csp_cstrace_macro is a compile-time macro table (expand/7, a 27-key hash):
# each clause names a constant whose text is in the class's trailer, in
# clause order ('# 16 "3000"' = radix 16).  csp_cstrace_handler is compiled
# with it.  HELD-SOURCE names and values.
MACRO_PINNED = [
    ('op_get_constant', 0x3b8), ('op_get_integer', 0x3b9), ('op_get_nil', 0x3ba),
    ('op_get_value', 0x3bc), ('op_get_bound_value', 0x3bd), ('op_get_atom0', 0x3c0),
    ('op_get_atom31', 0x3df), ('op_diff_invoker_type', 0x20),
    ('klb_instruction_type_table_base', 0x3000), ('kl1_instruction_type_table_base', 0x32c0),
    ('kl1_instruction_type_table_end', 0x33ff),
    ('proceed_type', 0x1), ('execute_type', 0x2), ('execute_external_type', 0x4),
    ('enqueue_goal_type', 0x8), ('enqueue_goal_with_priority_type', 0x10),
    ('enqueue_goal_to_processor_type', 0x20), ('enqueue_goal_external_type', 0x40),
    ('apply_type', 0x80), ('suspend_type', 0x100), ('otherwise_type', 0x200),
    ('read_eagerly_type', 0x400), ('body_unification_type', 0x800),
    ('body_builtin_type', 0x1000), ('guard_builtin_type', 0x2000),
    ('other_klb_type', 0x4000), ('reserved_type', 0x8000)]
MACRO_SHIFT = [0]                       # injection macro_pairs_shifted


def table_macro():
    """[(name, value)] of csp_cstrace_macro in clause order."""
    import re
    c, cs = cls('pimmcsp', 'pimmcsp##csp_cstrace_macro')
    names = [ptfdump.show(c, cell).split(', ')[1] for cell in cs
             if ptfdump.show(c, cell).startswith('pmi-atom get r0, ')]
    tr = ' '.join(ptfdump.trailer(c, ptfdump.cells(c)[1]))
    vals = [int(d, int(r)) for r, d in re.findall(r'# (\d+) "([0-9A-Fa-f]+)"', tr)]
    k = MACRO_SHIFT[0]
    return list(zip(names, vals[k:] + vals[:k]))


def param_text():
    """PIMM.PARAM (two-byte JIS, read as EUC-JP, NFKC) as lines."""
    import unicodedata
    sys.path.insert(0, os.path.join(HERE, '..', '..', 'asm'))
    import psdpim
    d = psdpim.member('SYSTEM.DIR/PIMM.PARAM')
    out, i = bytearray(), 0
    while i < len(d) - 1:
        a, b = d[i], d[i + 1]
        if 0x21 <= a < 0x7f and 0x21 <= b < 0x7f:
            out += bytes([a | 0x80, b | 0x80])
            i += 2
        else:
            if a in (0, 10, 13):
                out += b'\n'
            i += 1
    return [ln.strip() for ln in unicodedata.normalize('NFKC', out.decode('euc-jp', 'replace')).split('\n')
            if ln.strip()]


PARAM_KEY = ['step_control_table']      # injection param_key_word: step_control_word


def param_step_table():
    """(PIMM.PARAM's value line and comment for the step control table, the
    CSP csbreak address table's offset for it, image-2 words whose S2
    immediate is that (10 : N) cell)."""
    import re
    ls = param_text()
    i = [k for k, ln in enumerate(ls) if ln.startswith('(' + PARAM_KEY[0])]
    line = ls[i[0]] if i else None
    note = ls[i[0] + 1] if i else None
    sect = [ln for ln in ls[:i[0]] if 'Table' in ln][-1:] if i else []
    m = re.search(r"16.([0-9A-Fa-f]+)\)", line or '')
    val = int(m.group(1), 16) if m else None
    c, cs = cls('pimmcsp', 'pimmcsp##csp_csbreak_address_table')
    off = None
    for a, b in zip(cs, cs[1:]):
        if ptfdump.show(c, a) == 'pmi-atom get r0, ' + PARAM_KEY[0] and b[1] == 0x20 and b[3] >> 24 == 0x27:
            off = b[3] & 0xffff
    img = mekbn.Firmware().img2
    named = []
    for a, x in enumerate(img):
        sc = mekbn.field(x, 'SC2F')
        if x and mekbn.field(x, 'SD2F') and 8 <= sc <= 0xc and off is not None \
                and PU.sc2_imm_rassy(x, sc) in (off, PU.param_base() + off):
            named.append(a)
    return val, (note or '').strip('% '), (sect[0] if sect else '').strip('% '), off, named


PARAM_PINNED = (0x3000, 'Step Control Table', 'Console Break Control Table', 0x72, [])

# 32d2 is also an image-2 microword address (F4's SEL_D_LOW_R_WORDS reading,
# set_marked_value's select-d word): the WCS word and the memory cell are
# different stores.  4e84's S2 immediate 3200 is a memory address (MAR1 :=
# 3200 + the opcode at 4e85-4e86; the CSP reads it with get(mm, ..)).
WCS_32D2_PINNED = (0x0996bbe0820025b2, 0x3200)
WCS_IMAGE = ['img2']                    # injection wcs_img1


def two_stores():
    fw = mekbn.Firmware()
    img = getattr(fw, WCS_IMAGE[0])
    x = img[0x4e84]
    return img[0x32d2], PU.sc2_imm_rassy(fw.img2[0x4e84], mekbn.field(x, 'SC2F')), fw.img1 == mekbn.syspsi()[:len(fw.img1)]


# ---- the pseudo machine's drain ----

DRAIN_PINNED = {0x11f: 'pmi-atom get r0, device', 0x124: 'pmi-atom put r0, fep_pe_instance',
                0x128: 'selector unlock_buffer/1', 0x12c: 'selector send_to_PE/2',
                0x12f: 'pmi-atom put r1, want_to_write_pe', 0x13b: 'selector maintain_write_queue/1',
                0x142: 'pmi 62  00 01 22   -> @266', 0x147: 'pmi-atom put r0, suspend_pe',
                0x164: 'selector enter_write_queue/2'}


def pmp_drain():
    c, cs = cls('pimmcsp', 'pimmcsp##pseudo_multi_psi')
    got = {n: cell_text(c, cs, n) for n in DRAIN_PINNED}
    order = [got[n] for n in sorted(got) if got[n] and got[n].startswith('selector')]
    if DRAIN_SWAP[0]:
        order[0], order[1] = order[1], order[0]
    return got, order


# ---- decision 8: what an entry is, and 32d2 laid by the rule ----
#
# Owner decision 8 (docs/pu_fast_plan.md, 2026-12-08): an OURS value at
# 32d2, justified by a format.  The readers of a 3000-33ff word:
#   firmware (held words, run below with the word-scoped readings of
#   BLT_RULES): new_atom's empty-supply arm 1e54 -> 4e4f -> 4e84 reads
#   [3200 + opcode] (4e85 rassy 'ir', IR_S2_WORDS) into W1a (4e8b), then
#     4e91 W1a shift_left 7, CNDF 3: bit 24 -> 4e92 calls 4ed5 if set:
#          the saved goal's hook is {HOOKx, rec} instead of {HOOKo, rec};
#     4e94-4e95 R03 := (W1a << 8) >> 28: bits 23..20, the count of the
#          lc loop 4e54-4e5f that saves W11..W17 (the inputs) into the
#          record;
#     4e96-4e97 MDR2 := (W1a << 12) >> 28: bits 19..16, the count of the
#          loop 4e70-4e7f that makes a fresh variable per output (4ecc)
#          and sets it into opd8..opdb (A[x] of the instruction);
#     4e98 record cell 0 := {3c, bits 23..20 + bits 19..16} (the goal's
#          argument count);
#     bits 31..25 and 15..0, and the word's tag: not read on this path.
#   1984 (reached from 1980 and 1b88, NOT run): 1984 >> 20, 1985 masked
#   by W0d into R03, 1986-1987 >> 16 masked into W18: the same two
#   counts (static reading, INFERENCE).
#   CSP (HELD-SOURCE, pimmcsp csp_cstrace_handler): make_builtin_table/5
#   @3cb-@3d6 calls get_type/3 @17d-@185, Type = (W >> 16) /\ 1ff, Value
#   = W /\ ffff, and keeps {Type, Value} under the index; get_invoker/4
#   @3e9-@3f7 gives them back; is_apply/2 @a3-@a8 asks for Value = 80,
#   and csp_goal_converter convert_goal_functor/4 @584-@598 names a
#   D-code goal whose instruction passes is_apply 'apply' (the first
#   clause, atoms apply and d-code/apply), else '$D-Code:<hex>'.
# So the CSP's 9-bit Type is exactly the firmware's three fields (bit 24,
# 23..20, 19..16), and the CSP and the firmware split the word at bit 16.
# The rule (INFERENCE from the two readers; the counts' roles from the
# run): entry = MRB << 24 | inputs << 20 | outputs << 16 | V, inputs and
# outputs the instruction's operand directions in PIMOS's compiler table
# (asm/bltdir.py, library/compiler/blt.kl1 active_builtin/6, HELD-SOURCE,
# the 1992 source for the 1994 binaries).  Determined: the two counts for
# every index the CSP names; V = 80 only where the CSP's 'apply' naming
# applies (apply / apply_tracing / apply_spying, INFERENCE from the name),
# otherwise not 80 (new_atom's d-code goal would be named 'apply');
# NOT determined: MRB, V's other values, bits 31..25, the tag.
#
# A second table (also no held writer): 4e9a calls 4eec, which reads
# [300 + opcode] (4eec immediate 300, 4eed rassy ext_ir field 7, the
# opcode): a COD-tagged word goes straight to the record's code cell
# (rec + c, 4e9b); another tag is indexed by the IR's x field and read
# again (4ef3-4ef5, NOT run).  The CSP reads the code cell as a D-code
# whose cell holds the builtin instruction itself (convert_goal_functor
# reads mm at the code and calls is_apply on it: get_op/2 @27c makes the
# decode index from {tag, value}).  sysinit's two blocks at 200 (5380,
# 1f4 words, KL0 code; 58e0, 280 words, a per-index word table of the
# PSI-III) both hold {00, 0} at 3d2: nothing usable.

BLT_BIT_MRB, BLT_IN_SHIFT, BLT_OUT_SHIFT, BLT_APPLY_V = 24, 20, 16, 0x80
NEW_ATOM_DIRS = 'o'                     # asm/bltdir.py body new_atom (HELD-SOURCE)
DCODE_TABLE = 0x300                     # 4eec's immediate: [300 + opcode]
DCODE_NEW_ATOM = 0x2d2                  # OURS: the D-code cell named for new_atom (never laid)
COD_TAG = 0x26


def entry(n_in, n_out, mrb=0, v=0):
    """A 3000-33ff word by the rule (fields above)."""
    return mrb << BLT_BIT_MRB | n_in << BLT_IN_SHIFT | n_out << BLT_OUT_SHIFT | v


# OURS cells (boot-assumption register rows 32d2 and 3d2); injections vary them
BLT_OURS = {}


# F4 sixteenth milestone (the F3 (C) second pass's queued item (a), u3e.md
# "second pass"): 32d2's bits 15..0 := body_builtin_type 1000, the type flag
# of a body built-in in the held CSP macro table pimmcsp##csp_cstrace_macro
# (16 one-bit types, apply 80 = is_apply's; INFERENCE that new_atom's entry
# carries its kind's flag).  NOT discriminated: new_atom's path does not
# read bits 15..0 (only the CSP's get_type would, as Value).  Injection
# 'v_body_builtin_off' (bits 15..0 := 0, the old cell).  The rule table
# (rule(), RULE_PINNED) keeps V = 0 except apply.
BLT_BODY_BUILTIN_V = 0x1000
V_BODY_BUILTIN = [True]


def blt_ours_default():
    d = NEW_ATOM_DIRS
    v = BLT_BODY_BUILTIN_V if V_BODY_BUILTIN[0] else 0
    return {0x3000 + NEW_ATOM_INDEX: (0x00, entry(d.count('i'), d.count('o'), 0, v)),
            DCODE_TABLE + (NEW_ATOM_INDEX & 0xff): (COD_TAG, DCODE_NEW_ATOM)}


# the word-scoped readings the run needs (INFERENCE each; inert in pu.py)
BLT_RULES = {
    'IR_S2_WORDS': {0x4e85},                    # rassy 'ir': the whole IR word
    'CND1_WORDS': {0x4e8a},                     # carry, R04 - c0000000 (as 2981)
    'GSET_SHIFT_WORDS': {0x4e91, 0x4e94, 0x4e96,  # the entry's fields; 4ede W1f << 2
                         0x4ede},               # (CNDF 3, conditional return, as 4cc5)
    'ALU_CONST_EM1_SHARED_WORDS': {0x4e96},     # YR := EM1 4 and the constant 4
}


def apply_blttbl(p=None, on=True):
    """Fill pu.py's inert sets with BLT_RULES (on) or take them out (off);
    with a PU p, lay BLT_OURS (the OURS cells) in its memory.  For F4 and
    the probe: returns the cells laid."""
    for name, words in BLT_RULES.items():
        s = getattr(PU, name)
        (s.update if on else s.difference_update)(words)
    cells = BLT_OURS or blt_ours_default()
    if p is not None:
        p.mem.update(cells)
    return cells


def csp_format():
    """The CSP's reading of an entry, cell by cell (HELD-SOURCE)."""
    c, cs = cls('pimmcsp', 'pimmcsp##csp_cstrace_handler')
    g, gs = cls('pimmcsp', 'pimmcsp##csp_goal_converter')
    got = {n: cell_text(c, cs, n) for n in FORMAT_CELLS}
    got.update({('gc', n): cell_text(g, gs, n) for n in GCONV_CELLS})
    shift = int(got[0x17d].split()[-1], 16)
    mask = int(got[0x17f].split()[-2] + got[0x17f].split()[-1], 16) & 0x1ff
    if CSP_MASK[0] is not None:
        mask = CSP_MASK[0]
    apply_v = int(got[0xa3].split()[-1], 16)
    return got, shift, mask, apply_v


FORMAT_CELLS = {0x17d: 'pmi a7  03 00 10', 0x17e: 'blt 55  00 03 03', 0x17f: 'pmi a7  04 01 ff',
                0x180: 'blt 50  03 04 03', 0x181: 'pmi 23  03 01 00', 0x183: 'integer 65535 (ffff)',
                0x184: 'blt 50  00 01 00', 0x185: 'pmi 23  00 02 00',
                0x3cb: 'pmi a0  02 06 00', 0x3cc: 'pmi a0  01 07 00', 0x3d2: 'pmi a4  02 07 00',
                0x3d3: 'blt 28  00 01 02', 0x3d5: 'pmi a4  02 06 00', 0x3d6: 'blt 28  00 01 02',
                0x3f3: 'pmi 22  00 00 00', 0x3f7: 'pmi 22  00 01 00',
                0xa3: 'pmi a7  03 00 80', 0xa8: 'pmi 61  00 03 3f   -> @3e9'}
GCONV_CELLS = {0x585: 'pmi-atom get r1, apply', 0x586: 'pmi-atom get r2, d-code/apply',
               0x594: 'selector get/4', 0x598: 'selector is_apply/2',
               0x59b: 'pmi-atom get r2, d-code'}
CSP_MASK = [None]                       # injection csp_mask_ff
IMM_RAW = [False]                       # injection dcode_imm_unrotated


def rule_table():
    """{decode index: (csp name, instruction, directions, entry or None)}
    for the CSP's 51 names: the instruction from docs/kl1_encoding.md
    (class 2 = tag 22, class 3 = tag 23), the directions from bltdir."""
    import re
    import bltdir
    text = open(os.path.join(HERE, '..', '..', 'docs', 'kl1_encoding.md')).read()
    enc = {}
    for name, tag, op in re.findall(r'\| `([^`]+)` \| `16#"([0-9a-fA-F]+)"` \| `16#"([0-9a-fA-F]+)"` \|',
                                    text):
        enc.setdefault((int(tag, 16), int(op, 16)), name)
    body = {}
    for k, n, d, _s in bltdir.table()[0]:
        if k == 'body':
            body.setdefault(n, d)
    out = {}
    for i, nm in sorted(csp_names().items()):
        ins = enc.get((0x20 | i >> 8, i & 0xff))
        d = body.get(ins)
        if d is not None and DIRS_SWAP[0]:
            d = d.replace('i', 'x').replace('o', 'i').replace('x', 'o')
        v = BLT_APPLY_V if ins in ('apply', 'apply_tracing', 'apply_spying') else 0
        out[i] = (nm, ins, d, entry(d.count('i'), d.count('o'), 0, v) if d is not None else None)
    return out


DIRS_SWAP = [False]                     # injection dirs_swapped
RULE_PINNED = dict(names=51, with_dirs=48, no_operands=3, apply_v=3, new_atom=0x00010000,
                   csp_vs_encoding=['2ff monmod / set_timer'])

# the three entries to 4e4f (the slow arm): the routine, its W11 load (the
# first saved input) and bltdir's input count
CALLERS = {0x1e02: ('unbound', 0x1df1, 0x1e02), 0x1e54: ('new_atom', 0x1e40, 0x1e54),
           0x1f28: ('new_module', 0x1eb3, 0x1f28)}
CALLERS_PINNED = {'unbound': (['1df2', '1df7'], 1), 'new_atom': ([], 0), 'new_module': (['1eb4'], 1)}


def callers():
    import bltdir
    body = {n: d for k, n, d, _s in bltdir.table()[0] if k == 'body'}
    img = mekbn.Firmware().img2
    out = {}
    for call, (name, lo, hi) in sorted(CALLERS.items()):
        k, tgt, _c = mekbn.flow(call, img[call])
        w11 = ['%04x' % a for a in range(lo, hi + 1) if 'W11<-' in mekbn.rtl(a, img[a])]
        out[name] = (w11, body.get(name, '').count('i'), tgt == 0x4e4f)
    return out


# ---- the run: new_atom at u3e's 475 with the rule's 32d2 ----

class _Done(Exception):
    pass


def _fmt(w):
    import u3e_ipl as E
    return E.fmt_w(w) if w is not None else '-'


def _at_475():
    """A copy of the firmware's state at u3e's first new_atom (475), with
    the probe's word sets on, and the setup it runs from."""
    import contextlib
    import copy
    import io
    import u3e_ipl as E
    U3, SU = E.U3, E.SU
    got = {}
    orig = SU.setup

    def setup(p, name):
        if SU.base(name) == 'new_atom':
            got['q'] = copy.deepcopy(p)
            got['upc'] = orig(got['q'], name)
            raise _Done()
        return orig(p, name)

    SU.setup = setup
    U3.PARAM_OURS[E.VECTOR_LIMIT_N] = E.VECTOR_LIMIT[0]
    for k, v in zip(E.ATOM_SUPPLY_N, E.ATOM_SUPPLY):
        U3.PARAM_OURS[k] = v
    try:
        with contextlib.redirect_stdout(io.StringIO()):
            try:
                U3.run(False, prog='ipl')
            except _Done:
                pass
    finally:
        SU.setup = orig
        U3.PARAM_OURS.pop(E.VECTOR_LIMIT_N, None)
        for k in E.ATOM_SUPPLY_N:
            U3.PARAM_OURS.pop(k, None)
    return got['q'], got['upc']


def run_new_atom(q0, upc, cells):
    """new_atom from a copy of q0 with cells laid -> (words, stop, writes)."""
    import copy
    q = copy.deepcopy(q0)
    q.mem.update(cells)
    mem0, r0, an0, n0 = dict(q.mem), dict(q.r), dict(q.an), len(q.trace)
    stop = None
    apply_blttbl(on=True)
    try:
        q.run(upc, limit=3000)
    except (PU.Unmodelled, KeyError) as e:
        stop = str(e)
    finally:
        apply_blttbl(on=False)
    w = ['M %x %s -> %s' % (a, _fmt(mem0.get(a)), _fmt(q.mem.get(a)))
         for a in sorted(set(q.mem) | set(mem0)) if q.mem.get(a) != mem0.get(a)]
    for nm, d, d0 in (('R', q.r, r0), ('A', q.an, an0)):
        w += ['%s%02x %s -> %s' % (nm, n, _fmt(d0.get(n)), _fmt(d.get(n)))
              for n in sorted(set(d) | set(d0)) if d.get(n) != d0.get(n)]
    return len(q.trace) - n0, stop, w


NA_PINNED = (100, None, [
    'M a0000003 11:e0004809 -> 11:e000480c',
    'M a0000067 02:00000000 -> 0a:e00047e0',
    'M e00047e0 3c:00000003 -> 3c:00000001',
    'M e00047e1 05:e0002ce8 -> 06:f2000013',
    'M e00047ec 26:e0002bb0 -> 26:000002d2',
    'M e00047ee 39:e0004780 -> 16:e0004809',
    'M e00047ef 0a:e00047b0 -> 02:00000000',
    'M e0004809 11:e000480c -> 39:e0004780',
    'M e000480a - -> 27:e000274d',
    'M e000480b - -> 00:00000467',
    'M f2000013 11:f2000014 -> 08:f2000013',
    'R03 3c:ffffffff -> 00:ffffffff',
    'R10 0a:e00047e0 -> 0a:e0004f48',
    'R15 3c:00ffffa3 -> 3c:00ffffa2',
    'R16 00:00000009 -> 00:0000000a',
    'R17 00:a00003ff -> 06:f2000013',
    'R19 11:f2000013 -> 11:f2000014',
    'R1b 0a:e0004f48 -> 11:e0004f58',
    'A05 00:00000000 -> 06:f2000013'])

# variants of the fields no reader on this path consumes: each must leave
# the run's writes as NA_PINNED (the 'undetermined' check)
UNREAD = {'v_ffff': lambda c: (c[0], c[1] | 0xffff), 'tag_cod': lambda c: (COD_TAG, c[1]),
          'top7_set': lambda c: (c[0], c[1] | 0xfe000000)}
UNREAD_EXTRA = []                       # injection unread_bit16 adds a read field


def _untag_r03(run):
    """The word's tag rides the ALU into R03 (the save loop's count, left
    ffffffff at the end, a scratch the instruction does not read again):
    compared without R03's tag."""
    words, stop, w = run
    return words, stop, [ln[:ln.index('-> ') + 3] + ln[ln.index('-> ') + 6:]
                         if ln.startswith('R03 ') else ln for ln in w]


def u3e_past_475():
    """u3e's own harness, firmware order, with the probe's word sets and
    BLT_OURS laid after the boot: (matched, the line at 475)."""
    import contextlib
    import io
    import u3e_ipl as E
    U3 = E.U3
    ob = U3.boot

    def boot(p, *a, **k):
        r = ob(p, *a, **k)
        apply_blttbl(p, on=True)
        return r

    U3.boot = boot
    U3.PARAM_OURS[E.VECTOR_LIMIT_N] = E.VECTOR_LIMIT[0]
    for k, v in zip(E.ATOM_SUPPLY_N, E.ATOM_SUPPLY):
        U3.PARAM_OURS[k] = v
    buf = io.StringIO()
    try:
        with contextlib.redirect_stdout(buf):
            out, _n = U3.run(False, prog='ipl')
    finally:
        U3.boot = ob
        apply_blttbl(on=False)
        U3.PARAM_OURS.pop(E.VECTOR_LIMIT_N, None)
        for k in E.ATOM_SUPPLY_N:
            U3.PARAM_OURS.pop(k, None)
    line = [ln for ln in buf.getvalue().splitlines() if ln.startswith(('FAIL 475', 'STOP 475', 'ok   475'))]
    return out['matched'], (line[0].split(':')[0].split() if line else None), out


PAST_PINNED = (472, ['FAIL', '475', '11188', 'new_atom', '100', 'words'])


def checks(verbose=False):
    res = []
    names = csp_names()
    in_range = all(0x2c0 <= i <= 0x37a for i in names)
    ok = names.get(NEW_ATOM_INDEX) == 'newatm' and len(names) == 51 and in_range
    res.append(('csp_names', ok, 'csp_kl1_blt_table: %d indices, 2d2 = %s, all in 2c0-37a: %s'
                % (len(names), names.get(NEW_ATOM_INDEX), in_range)))
    got, (lo, hi, first), slot = csp_reader()
    base = READER_BASE[0]
    ok = got == READER_CELLS and (lo, hi, first) == (base, 0x33ff, 0x32c0) and slot \
        and lo + NEW_ATOM_INDEX == 0x32d2 and first <= lo + NEW_ATOM_INDEX <= hi
    res.append(('csp_reader', ok, 'make_builtin_table/1 puts %x, %x, %x, reads mm via get/4;'
                ' csp_pes blttbl_size 255: %s; %x + 2d2 = %x in %x-%x'
                % (lo, hi, first, slot, base, base + NEW_ATOM_INDEX, first, hi)))
    blocks = sysinit_blocks()
    c32d2 = covers(blocks, 0x32d2)
    ok = blocks == BLOCKS_PINNED and not c32d2 and covers(blocks, 0x320c) == [(0x3000, 0x56d0)] \
        and not covers(blocks, 0x320d)
    res.append(('sysinit_blocks', ok, '%d loader pairs; 3000 block -> 3000-%x; 32d2 covered: %s'
                % (len(blocks), 0x3000 + ([n for d, s, f, n in blocks if d == 0x3000] or [1])[0] - 1,
                   bool(c32d2))))
    if verbose or not ok:
        for b in blocks:
            res.append(('    mem %s <- wcs %04x flag %s count %s' % ('-' if b[0] is None else '%04x' % b[0], b[1], b[2],
                        '-' if b[3] is None else '%x' % b[3]), b in BLOCKS_PINNED, ''))
    st = pu_store.stores()
    mn = [s for d, s in loader_pairs() if d == 0x800]
    ok = mn == [pu_store.MNEMONIC_TABLE] and (st.iw(mn[0]) & 0xffffffff) == 0x400 if mn else False
    res.append(('sysinit_mnemonics', ok, 'memory 800 <- %s (pu_store.MNEMONIC_TABLE %x), count 400'
                % (' '.join('%x' % s for s in mn), pu_store.MNEMONIC_TABLE)))
    src = [s for d, s in loader_pairs() if d == 0x3000]
    ws = unpack(src[0])[2] if src else []
    head = ws[:32]
    ptr_ok = len(head) == 32 and all(t == 0x0c for t, v in head) and \
        [v for t, v in head] == [0x3df4 + 5 * i for i in range(32)]
    text = ws[0x20:0x22] == [(0x03, 0x3c21), (0x0e, 0x0300001e)] if len(ws) > 0x22 else False
    code = sum(1 for t, v in ws[0x1c0:] if t is not None and 0x20 <= t <= 0x24)
    ok = ptr_ok and text and code == 70 and len(ws) == 0x20d
    res.append(('sysinit_3000', ok, '3000-301f tag 0c pointers 3df4 step 5: %s; 3020 {03, 3c21}'
                ' text record: %s; KL0 words (tags 20-24) in 31c0-320c: %d'
                % (ptr_ok, text, code)))
    imm = immediates()
    ok = imm == IMM_PINNED
    res.append(('immediates', ok, '; '.join('%s %s' % (k, ' '.join('%04x' % a for a in sorted(v)))
                                           for k, v in sorted(imm.items()))))
    hits, n3201 = csp_constants()
    ok = hits == CONST_PINNED and n3201 == V3201_PINNED
    res.append(('csp_constants', ok, '%d constants in 3000-33ff besides 3201 (x%d)%s'
                % (len(hits), n3201, '' if ok else ': ' + repr(sorted(hits.items()))[:300])))
    got, order = pmp_drain()
    ok = got == DRAIN_PINNED and order[:2] == ['selector unlock_buffer/1', 'selector send_to_PE/2']
    res.append(('pmp_drain', ok, 'execute/4 device arm: %s' % ' -> '.join(order)))
    # second pass (2026-12-10): the table's held names
    mac = table_macro()
    d = dict(mac)
    ok = mac == MACRO_PINNED and d.get('apply_type') == BLT_APPLY_V \
        and (d.get('klb_instruction_type_table_base'), d.get('kl1_instruction_type_table_end'),
             d.get('kl1_instruction_type_table_base')) == (lo, hi, first)
    res.append(('table_macro', ok, 'csp_cstrace_macro: %d macros; klb_instruction_type_table_base %s,'
                ' kl1_instruction_type_table_base %s .. _end %s; apply_type %s (= is_apply\'s %x),'
                ' body_builtin_type %s' % (len(mac), *('%x' % d[k] if k in d else '-' for k in (
                    'klb_instruction_type_table_base', 'kl1_instruction_type_table_base',
                    'kl1_instruction_type_table_end', 'apply_type')), BLT_APPLY_V,
                    '%x' % d['body_builtin_type'] if 'body_builtin_type' in d else '-')))
    got = param_step_table()
    res.append(('param_step_table', got == PARAM_PINNED,
                'PIMM.PARAM %s: %s 16\'%s (%s); CSP csbreak offset %s; image-2 words naming that'
                ' cell: %s' % (got[2], PARAM_KEY[0], '-' if got[0] is None else '%x' % got[0], got[1],
                               '-' if got[3] is None else '%x' % got[3], got[4] or 'none')))
    w, imm, img1 = two_stores()
    ok = (w, imm) == WCS_32D2_PINNED and img1
    res.append(('two_stores', ok, 'WCS 32d2 = %016x (set_marked_value\'s select d word, F4); 4e84\'s'
                ' memory immediate %s; image 1 = syspsi 0..57ff: %s'
                % (w, '-' if imm is None else '%x' % imm, img1)))
    res += entry_checks(verbose)
    return res


def entry_checks(verbose=False):
    """Decision 8: the entry format and 32d2 laid by it."""
    res = []
    got, shift, mask, apply_v = csp_format()
    want = dict(FORMAT_CELLS)
    want.update({('gc', n): v for n, v in GCONV_CELLS.items()})
    ok = got == want and (shift, mask, apply_v) == (16, 0x1ff, BLT_APPLY_V)
    res.append(('csp_format', ok, 'get_type/3: Type = (W >> %d) /\\ %x (bits 24..16), Value = W /\\ ffff;'
                ' {Type, Value} per index; is_apply/2 wants Value = %x; convert_goal_functor names'
                ' such a D-code goal apply' % (shift, mask, apply_v)))
    rt = rule_table()
    dirs = [i for i, r in rt.items() if r[2]]
    none = [i for i, r in rt.items() if not r[2]]
    napply = sum(1 for r in rt.values() if r[3] is not None and r[3] & 0xffff == BLT_APPLY_V)
    mism = ['%x %s / %s' % (i, r[0], r[1]) for i, r in sorted(rt.items()) if i == 0x2ff]
    na = rt.get(NEW_ATOM_INDEX, (None,) * 4)[3]
    dflt = blt_ours_default()[0x3000 + NEW_ATOM_INDEX][1]
    got_p = dict(names=len(rt), with_dirs=len(dirs), no_operands=len(none), apply_v=napply,
                 new_atom=na, csp_vs_encoding=mism)
    # the laid cell: the rule's fields, and bits 15..0 body_builtin_type
    # 1000 (F4 sixteenth milestone; the rule itself keeps V = 0)
    ok = got_p == RULE_PINNED and na == dflt & ~0xffff and dflt & 0xffff == BLT_BODY_BUILTIN_V
    res.append(('rule_table', ok, '%d CSP names, %d with bltdir directions (entry determined but'
                ' for MRB and V), %d without operands (nop, exefp, irsco); V = 80 for %d (apply);'
                ' new_atom (2d2) %s -> %08x; 32d2 laid %08x'
                % (len(rt), len(dirs), len(none), napply, NEW_ATOM_DIRS, na or 0, dflt)))
    if verbose or not ok:
        for i, r in sorted(rt.items()):
            res.append(('    %x %-7s %-32s %-8s %s' % (i, r[0], r[1], r[2], '-' if r[3] is None
                                                       else '%08x' % r[3]), True, ''))
    cl = callers()
    ok = all(cl[n][2] and (cl[n][0], cl[n][1]) == CALLERS_PINNED[n]
             and bool(cl[n][0]) == (cl[n][1] > 0) for n in CALLERS_PINNED)
    res.append(('callers', ok, '4e4f entered from %s; W11 (the first saved input) loaded iff'
                ' bltdir gives an input' % '; '.join('%s W11 at %s, %d in' % (
                    n, ','.join(cl[n][0]) or 'none', cl[n][1]) for n in sorted(cl))))
    img = mekbn.Firmware().img2
    imm = [PU.sc2_imm_rassy(img[a], mekbn.field(img[a], 'SC2F')) if not IMM_RAW[0]
           else mekbn.field(img[a], 'EM') for a in (0x4eec, 0x4ef0)]
    at = [unpack(s)[2][0x3d2 - 0x200] for d, s in loader_pairs() if d == 0x200]
    ok = imm == [DCODE_TABLE] * 2 and at == [(0, 0), (0, 0)]
    res.append(('dcode_table', ok, '4eec / 4ef0 base %s (+ opcode: 3d2 for new_atom); sysinit\'s'
                ' %d blocks at 200 hold %s at 3d2 (PSI-III data, nothing usable)'
                % ('/'.join('%x' % v for v in imm), len(at), ', '.join(_fmt(w) if None not in w else repr(w) for w in at))))
    q0, upc = _at_475()
    cells = apply_blttbl()
    na_run = run_new_atom(q0, upc, cells)
    ok = na_run == NA_PINNED
    res.append(('na_run', ok, 'new_atom at 475, 32d2 = %s, 3d2 = %s: %d words, stop %s, %d writes'
                % (_fmt(cells[0x32d2]), _fmt(cells[0x3d2]), na_run[0], na_run[1], len(na_run[2]))))
    if verbose or not ok:
        for ln in na_run[2]:
            res.append(('    ' + ln, True, '' if ln in NA_PINNED[2] else 'NOT PINNED'))
    bad = []
    for name, f in sorted(UNREAD.items()) + UNREAD_EXTRA:
        c2 = dict(cells)
        c2[0x32d2] = f(cells[0x32d2])
        if _untag_r03(run_new_atom(q0, upc, c2)) != _untag_r03(na_run):
            bad.append(name)
    res.append(('undetermined', not bad, 'bits 15..0 set, tag COD, bits 31..25 set: the same %d'
                ' writes (not read on this path)%s' % (len(na_run[2]), '; differ: ' + ' '.join(bad)
                                                         if bad else '')))
    matched, line, _o = u3e_past_475()
    ok = (matched, line) == PAST_PINNED
    res.append(('u3e_past_475', ok, 'u3e with the rules and the OURS cells: %d matched, then %s'
                ' (the firmware defers the atom: A05 a fresh variable, the d-code goal hooked at'
                ' (10 : 67); pimm.py hands one out)'
                % (matched, ' '.join(line or ['-']).replace('FAIL', 'compare differs at'))))
    return res


INJECT = {
    'blt_index_plus1': lambda: INDEX_PLUS.__setitem__(0, 1),
    'reader_base_3100': lambda: READER_BASE.__setitem__(0, 0x3100),
    'loader_src_next': lambda: SRC_NEXT.__setitem__(0, 1),
    'blocks_untagged': lambda: UNTAGGED.__setitem__(0, True),
    'scan_no_syspsi': lambda: SCAN_IMAGES.remove('syspsi'),
    'drain_order_swapped': lambda: DRAIN_SWAP.__setitem__(0, True),
    # decision 8
    'ir_s2_off': lambda: BLT_RULES['IR_S2_WORDS'].clear(),
    'cnd1_borrow': lambda: PU.CND1_MODE.__setitem__(0x4e8a, 'borrow'),
    'n_out_0': lambda: _ours(entry(0, 0)),
    'n_in_1': lambda: _ours(entry(1, 1)),
    'hook_mrb_on': lambda: _ours(entry(0, 1, mrb=1)),
    'dcode_not_cod': lambda: _ours(None, (0x00, DCODE_NEW_ATOM)),
    'dirs_swapped': lambda: DIRS_SWAP.__setitem__(0, True),
    'csp_mask_ff': lambda: CSP_MASK.__setitem__(0, 0xff),
    'dcode_imm_unrotated': lambda: IMM_RAW.__setitem__(0, True),
    'v_body_builtin_off': lambda: V_BODY_BUILTIN.__setitem__(0, False),
    'unread_bit16': lambda: UNREAD_EXTRA.append(('bit16', lambda c: (c[0], c[1] ^ 0x10000))),
    # second pass (2026-12-10)
    'const_no_getint': lambda: GETINT_OPS.clear(),
    'macro_pairs_shifted': lambda: MACRO_SHIFT.__setitem__(0, 1),
    'param_key_word': lambda: PARAM_KEY.__setitem__(0, 'step_control_word'),
    'wcs_img1': lambda: WCS_IMAGE.__setitem__(0, 'img1'),
}


def _ours(v32d2=None, v3d2=None):
    BLT_OURS.update(blt_ours_default())
    if v32d2 is not None:
        BLT_OURS[0x32d2] = (0x00, v32d2)
    if v3d2 is not None:
        BLT_OURS[0x3d2] = v3d2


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
    n = len([r for r in res if not r[0].startswith('  ')])
    print('u3e blttbl: %d checks, %s' % (n, 'PASS' if not bad else 'FAIL %d' % bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
