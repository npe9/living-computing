#!/usr/bin/env python3
"""The table new_atom's slow arm reads (3000 + decode index), and the
pseudo machine's packet drain (U3e, F3 family (C) leftovers, 2026-12-08;
ref/pu/readme/u3e.md "U3e, F3 family (C) leftovers: the builtin table").

    python3 ref/pu/u3e_blttbl.py [-v]
    python3 ref/pu/u3e_blttbl.py --inject NAME

Static readings of held files only (no microcode run); each check pins
what was read.  Nothing here moves a u3e pin.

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
  No held writer of 3000-33ff (or of 32d2) is found.  Searched: the three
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

INJECTIONS (--inject NAME), OBSERVED 2026-12-08, each fails only the
checks named:
  - blt_index_plus1: the fact pairs read one index high.  Fails:
    csp_names.
  - reader_base_3100: the reader's base taken as 3100.  Fails:
    csp_reader.
  - loader_src_next: the loader's source taken one word later (the
    jump's target + 1).  Fails: sysinit_blocks, sysinit_mnemonics,
    sysinit_3000.
  - blocks_untagged: every block read one WCS word per memory word.
    Fails: sysinit_3000.
  - scan_no_syspsi: syspsi left out of the immediate scan.  Fails:
    immediates.
  - drain_order_swapped: the arm's sends read in the other order.
    Fails: pmp_drain.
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
                ('pimscsi', 'pimscsi##scsi_device', 0x462): 0x3100}
V3201_PINNED = 54


def csp_constants():
    hits, n3201 = {}, 0
    for pkg in ('pimfep', 'pimscsi', 'pimmcsp', 'pimmutil', 'mpsicspR'):
        for c in ptfdump.parse(pkg)[2]:
            for n, t, lo, v in ptfdump.cells(c)[0]:
                if not isinstance(v, int):
                    continue
                if t == 0 and LO <= v <= HI:
                    if v == 0x3201:
                        n3201 += 1
                    else:
                        hits[(pkg, c['id'], n)] = v
                elif t in (0x20, 0x21) and v >> 24 == 0xa7 and LO <= v & 0xffff <= HI:
                    hits[(pkg, c['id'], n)] = v & 0xffff
    return hits, n3201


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
    return res


INJECT = {
    'blt_index_plus1': lambda: INDEX_PLUS.__setitem__(0, 1),
    'reader_base_3100': lambda: READER_BASE.__setitem__(0, 0x3100),
    'loader_src_next': lambda: SRC_NEXT.__setitem__(0, 1),
    'blocks_untagged': lambda: UNTAGGED.__setitem__(0, True),
    'scan_no_syspsi': lambda: SCAN_IMAGES.remove('syspsi'),
    'drain_order_swapped': lambda: DRAIN_SWAP.__setitem__(0, True),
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
    n = len([r for r in res if not r[0].startswith('  ')])
    print('u3e blttbl: %d checks, %s' % (n, 'PASS' if not bad else 'FAIL %d' % bad))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
