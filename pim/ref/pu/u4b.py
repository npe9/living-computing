#!/usr/bin/env python3
"""U4b, stage 1 (ref/pu/readme/u4b.md): the held WCS in place of
mkPimmExec's hand-written sequencer, for the instruction kinds of
STAGE1, behind the compile-time switch PIMM_U4B (bsv/PimmUBox.bsv,
bsv/PimmStages.bsv, bsv/run_u4b_compare.sh).

  u4b.py compare OUT TEST...  [--pin]
                   bsv/run_u4b_compare.sh's outputs: per bench, the on run's
                   stdout byte-identical to the off run's, its trace passing
                   the bench's lockstep, no refusal, the PU counts as PINNED
                   (--pin: print them instead of checking)
  u4b.py table DIR  u4b.md's coverage table, from ref/pu/census_shell and
                   the lockstep's recorded runs in DIR (build/pu, after
                   bsv/run_pu_lockstep.sh)
  u4b.py hex DIR   write DIR/wcs.hex and DIR/tgt.hex (the control store
                   and the KL1 tag table, as u4_lockstep.write writes
                   them, from the held archive: gitignored, never
                   committed) and DIR/u4b_dcode.hex, the held decode
                   table's entries for the stage-1 kinds: 512 lines, one
                   per decode index 200-3ff (class 2 GMI, class 3 KLB, the
                   opcode byte), 0 for an entry the box must refuse, else
                   bit 31 valid, bits 25-24 the S-stage form (FORM below),
                   bits 21-16 the entry's EMO2 (the constant's tag), bits
                   15-0 the start microaddress.

The S-stage forms are ref/pu/setup.py's (FORMS, OURS there): the box
(PimmUBox.bsv) implements exactly these four, and this script refuses to
write the table if setup.py's reading of a stage-1 kind is not one of
them (a different FORMS entry, an ODPF 1 pop or ODPF 2 tag test, IR_C8,
an S_CONST constant): the Bluespec S stage would then be wrong without
anything failing.
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'asm'))
import pu as PU  # noqa: E402
import setup as SU  # noqa: E402

# the box's forms (PimmUBox.bsv UForm): what the S stage leaves in MDR1
FORM = {(None, None): 0,        # nothing (put_nil)
        ('y', None): 1,         # MDR1 := A[y] (put_value)
        ('c16', None): 2,       # MDR1 := {EMO2, sx16(c16)} (put_integer)
        ('a24', None): 3}       # MDR1 := {EMO2, v & ffffff} (put_atom)

# stage 1: the kinds that only move a register (bsv/PimmStages.bsv u4bKind)
STAGE1 = ('put_value', 'put_integer', 'put_atom', 'put_nil')


def check(fw):
    """The entries of the stage-1 kinds, each checked against setup.py's
    reading; raises on a reading the box does not implement."""
    out = {}
    for name, (idx, start, imm) in SU.kl1_entries(fw).items():
        b = SU.base(name)
        if b not in STAGE1:
            continue
        form = SU.FORMS.get(b)
        nc = SU.nano(fw, idx)
        why = []
        if form not in FORM:
            why.append('form %r' % (form,))
        if nc['ODPF'] in (1, 2) or (nc['ODPF'] == 6):
            why.append('ODPF %d' % nc['ODPF'])
        if b in SU.IR_C8:
            why.append('IR_C8')
        if b in SU.S_CONST:
            why.append('S_CONST')
        if why:
            raise SystemExit('u4b: %s (entry %03x) is not a stage-1 form: %s'
                             % (name, idx, ', '.join(why)))
        if idx < 0x200 or idx > 0x3ff:
            raise SystemExit('u4b: %s: decode index %03x outside 200-3ff' % (name, idx))
        out[idx] = (name, FORM[form], nc['EMO2'], start)
    for b in STAGE1:
        if not any(SU.base(v[0]) == b for v in out.values()):
            raise SystemExit('u4b: no decode entry for %s' % b)
    return out


def write_hex(d):
    import pu_store
    import pu_sysinit
    os.makedirs(d, exist_ok=True)
    st = pu_store.stores()
    with open(os.path.join(d, 'wcs.hex'), 'w') as f:
        for x in st.kl1_wcs:
            f.write('%016x\n' % (x or 0))
    tgt = pu_sysinit.tgt(st, PU.TGT_KL1)
    with open(os.path.join(d, 'tgt.hex'), 'w') as f:
        for col in range(8):
            for t in range(64):
                f.write('%02x\n' % tgt[col][t])
    import mekbn
    ent = check(mekbn.Firmware())
    with open(os.path.join(d, 'u4b_dcode.hex'), 'w') as f:
        for i in range(0x200, 0x400):
            e = ent.get(i)
            f.write('%08x\n' % (0 if e is None else
                                1 << 31 | e[1] << 24 | (e[2] & 63) << 16 | e[3]))
    starts = sorted({(SU.base(n), s) for n, _, _, s in ent.values()})
    print('u4b: %d decode entries for %s; starts %s'
          % (len(ent), ', '.join(STAGE1), ', '.join('%s %04x' % x for x in starts)))


# per bench of bsv/run_u4b_compare.sh: {entry: (instructions the PU ran,
# held words)}; measured 2026-12-09 on fa32f623 (all 68 benches, every
# stdout byte-identical), then pinned: a bench whose PU counts move FAILs.
# An empty dict: the bench runs no stage-1 kind.
PINNED = {
    'jtoa': {0x31cd: (366129, 366129)},
    'conv': {0x31cd: (1291, 1291), 0x31da: (443, 443)},
    'get4': {0x31cd: (110, 110)},
    'ccode': {0x31cd: (44, 44)},
    'asf': {0x31cd: (68, 68), 0x31da: (5, 5)},
    'repl': {},
    'ground': {0x31cd: (24, 24), 0x31cf: (20, 20), 0x31da: (201, 201)},
    'rpos': {0x31cd: (14, 14)},
    'dec0': {0x31cd: (45, 45), 0x31da: (182, 182)},
    'rss': {0x31cd: (191, 191), 0x31da: (127, 127)},
    'dect': {0x31cd: (192, 192), 0x31da: (1195, 1195)},
    'deca': {0x31cd: (994, 994), 0x31da: (4031, 4031)},
    'gca': {0x31cd: (2210, 2210), 0x31ce: (46, 46), 0x31da: (5101, 5101)},
    'modc': {0x31cd: (4385, 4385), 0x31da: (29348, 29348)},
    'lmod': {0x31cd: (10613, 10613), 0x31ce: (37, 37), 0x31da: (60898, 60898)},
    'ext': {0x31cd: (39, 39), 0x31da: (11, 11)},
    'ptab': {0x31cd: (1518, 1518), 0x31ce: (46, 46), 0x31cf: (52, 52), 0x31da: (7038, 7038)},
    'pack': {0x31cd: (934, 934), 0x31ce: (8, 8), 0x31da: (5665, 5665)},
    'newm': {0x31cd: (4958, 4958), 0x31ce: (74, 74), 0x31cf: (50, 50), 0x31da: (27362, 27362)},
    'melem': {},
    'mklist': {},
    'file': {0x31cd: (1546, 1546), 0x31ce: (8, 8), 0x31cf: (4, 4), 0x31da: (8950, 8950)},
    'file3': {0x31cd: (9773, 9773), 0x31ce: (372, 372), 0x31cf: (8, 8), 0x31da: (60466, 60466)},
    'pool': {0x31cd: (122, 122), 0x31ce: (34, 34), 0x31da: (722, 722)},
    'merge': {0x31cd: (23, 23), 0x31ce: (5, 5), 0x31da: (118, 118)},
    'load': {0x31cd: (8344, 8344), 0x31ce: (1578, 1578), 0x31cf: (8, 8), 0x31da: (24406, 24406)},
    'mrb': {},
    'atab': {0x31cd: (102640, 102640), 0x31ce: (822, 822), 0x31cf: (4, 4), 0x31da: (79187, 79187)},
    'cons': {0x31cd: (1914, 1914), 0x31ce: (9, 9), 0x31cf: (4, 4), 0x31da: (9096, 9096)},
    'run': {0x31cd: (53489, 53489), 0x31ce: (808, 808), 0x31cf: (4, 4), 0x31da: (45682, 45682)},
    'link': {0x31cd: (251511, 251511), 0x31ce: (27663, 27663), 0x31cf: (72, 72), 0x31da: (549186, 549186)},
    'unif': {0x31cd: (2, 2)},
    's32': {},
    's1': {},
    'ipll': {0x31cd: (7407, 7407), 0x31da: (11321, 11321)},
    'p2c': {},
    'apply': {0x31cd: (6269, 6269), 0x31ce: (5, 5), 0x31cf: (1, 1), 0x31da: (4300, 4300)},
    'hash': {},
    'where': {},
    'shoen': {0x31cd: (192, 192), 0x31da: (131, 131)},
    'shoen2': {0x31cd: (119, 119), 0x31da: (198, 198)},
    'shoen3': {0x31cd: (114, 114), 0x31ce: (5, 5), 0x31cf: (2, 2), 0x31da: (382, 382)},
    'alt': {0x31cd: (26, 26), 0x31da: (31, 31)},
    'body': {0x31cd: (222, 222), 0x31da: (72, 72)},
    'elw': {0x31cd: (79, 79), 0x31da: (49, 49)},
    'reuse': {0x31cd: (5, 5), 0x31da: (10, 10)},
    'prio': {0x31cd: (37, 37), 0x31da: (22, 22)},
    'atom': {0x31cd: (7, 7), 0x31ce: (1, 1), 0x31da: (82, 82)},
    'xmod': {0x31cd: (191661, 191661), 0x31ce: (26836, 26836), 0x31cf: (68, 68), 0x31da: (498756, 498756)},
    'gmul': {0x31cd: (79369, 79369), 0x31ce: (4597, 4597), 0x31cf: (5, 5), 0x31da: (111877, 111877)},
    'rdvc': {0x31cd: (191668, 191668), 0x31ce: (26846, 26846), 0x31cf: (67, 67), 0x31da: (498763, 498763)},
    'pvec': {0x31cd: (249, 249), 0x31ce: (37, 37), 0x31da: (597, 597)},
    'pstruct': {},
    'tproc': {0x31cd: (79303, 79303), 0x31ce: (4597, 4597), 0x31cf: (5, 5), 0x31da: (111891, 111891)},
    'timer': {0x31cd: (2, 2), 0x31da: (214, 214)},
    'sord': {},
    'float': {},
    'wint': {0x31cd: (79305, 79305), 0x31ce: (4597, 4597), 0x31cf: (5, 5), 0x31da: (111885, 111885)},
    'bignum': {},
    'login': {0x31cd: (13, 13), 0x31da: (1, 1)},
    'svex': {0x31cd: (56, 56), 0x31ce: (4, 4), 0x31da: (176, 176)},
    'scsi': {0x31da: (10, 10)},
    'scsi@1': {0x31cd: (62246, 62246), 0x31ce: (868, 868), 0x31cf: (6, 6), 0x31da: (52668, 52668)},
    'scsi@2': {0x31cd: (86817, 86817), 0x31ce: (5446, 5446), 0x31cf: (10, 10), 0x31da: (130917, 130917)},
    'scsi@3': {0x31cd: (86583, 86583), 0x31ce: (5442, 5442), 0x31cf: (10, 10), 0x31da: (130722, 130722)},
    'scsi@4': {0x31cd: (86817, 86817), 0x31ce: (5446, 5446), 0x31cf: (10, 10), 0x31da: (130917, 130917)},
    'scsi@5': {0x31cd: (4333, 4333), 0x31ce: (343, 343), 0x31cf: (1, 1), 0x31da: (7070, 7070)},
    'scsi@6': {0x31cd: (1725, 1725), 0x31ce: (32, 32), 0x31cf: (1, 1), 0x31da: (2024, 2024)},
}

NAMES = {0x31da: 'put_value', 0x31cd: 'put_integer', 0x31ce: 'put_atom', 0x31cf: 'put_nil'}


def counts(path):
    """The on run's stderr: {start: [n, words]}, and the refusals."""
    got, refused = {}, []
    for ln in open(path):
        f = ln.split()
        if f[:2] == ['U4B', 'REFUSED']:
            refused.append(ln.strip())
        elif f[:1] == ['U4B']:
            c = got.setdefault(int(f[1], 16), [0, 0])
            c[0] += 1
            c[1] += int(f[2])
    return {k: tuple(v) for k, v in got.items()}, refused


def compare(d, tests, pin=False):
    bad = 0
    tot_i = tot_w = 0
    kinds = {}
    pins = {}
    for t in tests:
        p = os.path.join(d, t)
        off, on = open(p + '.off', 'rb').read(), open(p + '.on', 'rb').read()
        status = open(p + '.status').read().strip()
        got, refused = counts(p + '.err')
        leak = sum(1 for ln in open(p + '.off.err') if ln.startswith('U4B'))
        pins[t] = got
        why = []
        if off != on:
            n = next((i for i, (a, b) in enumerate(zip(off.split(b'\n'), on.split(b'\n')))
                      if a != b), min(off.count(b'\n'), on.count(b'\n')))
            why.append('stdout differs from the default build at line %d' % (n + 1))
        if not off:
            why.append('empty trace')
        if status != 'ok':
            why.append('the on trace fails lockstep_%s.py (%s.check)' % (t.split('@')[0], p))
        if refused:
            why.append('%d refusals, first: %s' % (len(refused), refused[0]))
        if leak:
            why.append('the default build ran the PU (%d lines)' % leak)
        if not pin and PINNED.get(t) != got:
            why.append('PU counts %s, pinned %s' % (got, PINNED.get(t)))
        ni = sum(v[0] for v in got.values())
        nw = sum(v[1] for v in got.values())
        tot_i += ni
        tot_w += nw
        for k, v in got.items():
            kinds[k] = kinds.get(k, 0) + v[0]
        if why:
            bad += 1
            print('FAIL u4b %s: %s' % (t, '; '.join(why)))
        else:
            print('u4b %-8s on = off (%d trace lines), lockstep ok, PU %d instructions / %d held words (%s)'
                  % (t, off.count(b'\n'), ni, nw,
                     ', '.join('%s %d' % (NAMES.get(k, '%04x' % k), v[0])
                               for k, v in sorted(got.items())) or 'none'))
    if pin:
        print('PINNED = {')
        for t in tests:
            print('    %r: %r,' % (t, pins[t]))
        print('}')
    if not tot_i:
        bad += 1
        print('FAIL u4b: no instruction ran on the PU (the define did not reach the build?)')
    print('u4b: %s: %d benches, the stage-1 kinds on the held WCS: %d instructions, %d held words (%s)%s'
          % ('PASS' if not bad else 'FAIL (%d)' % bad, len(tests), tot_i, tot_w,
             ', '.join('%s %d' % (NAMES.get(k, '%04x' % k), v) for k, v in sorted(kinds.items())),
             '; every stdout byte-identical to the default build' if not bad else ''))
    return 1 if bad else 0


def ref_reached():
    """The microaddresses the pinned ref/pu runs execute, as
    pu_coverage.measure counts them (the same four programs, the same
    hooks; read, not changed)."""
    import contextlib
    import io
    ex = set()
    inst = []
    orig, oeval = PU.PU.__init__, PU.PU.evaluate

    def init(self, *a, **k):
        orig(self, *a, **k)
        inst.append(self)

    def evaluate(self, upc):
        c = oeval(self, upc)
        ex.add(c['micro_pc'])
        return c
    PU.PU.__init__, PU.PU.evaluate = init, evaluate
    try:
        import check_pu
        import u2_append
        import u3_goals
        import u3e_ipl
        for m in (check_pu, u2_append, u3_goals, u3e_ipl):
            with contextlib.redirect_stdout(io.StringIO()):
                try:
                    m.main([m.__name__])
                except SystemExit:
                    pass
    finally:
        PU.PU.__init__, PU.PU.evaluate = orig, oeval
    for p in inst:
        ex.update(u for u, _ in p.trace)
    return ex


def bsv_reached(d):
    """The microaddresses the Bluespec PU executed in lockstep: every W
    line of the recorded runs but the sweeps (u4_lockstep.compare's
    coverage set; the bench equals them when run_pu_lockstep.sh passes)."""
    import u4_lockstep as UL
    ex = set()
    for name in open(os.path.join(d, 'runs.txt')).read().split():
        if UL.group(name) in UL.SWEEPS:
            continue
        for ln in open(os.path.join(d, name + '.ref')):
            if ln[:2] == 'W ':
                ex.add(int(ln.split()[2], 16))
    return ex


def table(d):
    """u4b.md's table: per census kind (ref/pu/census_shell/full_kinds.tsv,
    pimm.py's counts), the held entry and whether the entry word is reached
    by ref/pu's pinned runs and by the Bluespec PU in lockstep."""
    import mekbn
    fw = mekbn.Firmware()
    names = SU.kl1_names(fw)
    ent = SU.kl1_entries(fw)
    ref, bsv = ref_reached(), bsv_reached(d)
    rows = [ln.rstrip('\n').split('\t') for ln in
            open(os.path.join(HERE, 'census_shell', 'full_kinds.tsv'))][1:]
    tot = sum(int(r[1]) for r in rows)
    acc = {'bsv': 0, 'ref': 0, 'none': 0}
    nk = {'bsv': 0, 'ref': 0, 'none': 0}
    out = []
    for r in sorted(rows, key=lambda r: -int(r[1])):
        first, count, kind, form, pimf, idx = r[:6]
        idx = int(idx, 16)
        name = names.get(idx)
        start = ent[name][1] if name else None
        lvl = ('bsv' if start in bsv else 'ref' if start in ref else 'none') \
            if start is not None else 'none'
        acc[lvl] += int(count)
        nk[lvl] += 1
        out.append('| %s | %s | %03x | %s | %s | %s | %s | %s |'
                   % (kind, count, idx, '%04x' % start if start is not None else '-',
                      form, pimf, 'yes' if start in ref else 'no',
                      'yes' if start in bsv else 'no'))
    print('| kind | census count | decode | entry | form | pimf | entry run, ref/pu | '
          'entry run, Bluespec lockstep |')
    print('|---|---|---|---|---|---|---|---|')
    print('\n'.join(out))
    print()
    print('%d kinds, %d instructions (pimm.py census): entry reached in the Bluespec '
          'lockstep %d kinds / %d instructions (%.1f%%); in ref/pu only %d / %d (%.1f%%); '
          'in neither %d / %d (%.1f%%)'
          % (len(rows), tot, nk['bsv'], acc['bsv'], 100.0 * acc['bsv'] / tot,
             nk['ref'], acc['ref'], 100.0 * acc['ref'] / tot,
             nk['none'], acc['none'], 100.0 * acc['none'] / tot))


def main(argv):
    if len(argv) == 2 and argv[0] == 'table':
        table(argv[1])
        return 0
    if len(argv) == 2 and argv[0] == 'hex':
        write_hex(argv[1])
        return 0
    if len(argv) >= 2 and argv[0] == 'compare':
        pin = '--pin' in argv
        rest = [a for a in argv[2:] if a != '--pin']
        return compare(argv[1], rest, pin)
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
