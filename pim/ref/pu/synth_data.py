#!/usr/bin/env python3
"""F3 family (G) of docs/pu_fast_plan.md: data, unify and wait, run on the
held words from SYNTHETIC pre-states (ref/pu/readme/family_g.md).

    python3 ref/pu/synth_data.py [KIND ...] [-v]   the cases, one line per kind
    python3 ref/pu/synth_data.py --suite           pins and injections (run_tests.sh)
    python3 ref/pu/synth_data.py --inject NAME [KIND ...]
    python3 ref/pu/synth_data.py --observe         print the values to pin
    python3 ref/pu/synth_data.py --words           the distinct held words run
    python3 ref/pu/synth_data.py --new-words [KIND ...]  those run by no other run
                     (check_pu, u2_append, u3_goals, u3e_ipl, synth_check,
                     synth_scsi, synth_code, synth_shoen; each in its own process; about 1 min)

The method is ref/pu/synth_check.py's (family (A)): each case takes the
model's (ref/pimf) state at one of synth_check's bases (u3e's step 67, a
guard, or 455, a body: boundaries the model reaches, so the free lists,
R19, R1a and R1f are as the boot leaves them) and replaces
  - the instruction cell at the next pc: the kind's opcode (decode table
    tag 22 / 23, the opcode byte) and the case's low 24 bits;
  - the second cell, the argument registers, R02 (the structure
    pointer) and the cells the case plants above e0400000.
Nothing else is touched.  The held words run through
routine_check.held_run (a fresh PU, the dead parts poisoned, the S stage
from setup.FORMS), pimf (ref/pimf/data.py, written from VPIM, PDSS and
pimm.py's readings, NOT from the held words) steps the same state, and
routine_check.compare compares R, A, all memory, W1f, istr, the flags and
the next pc, no field masked.

DECISIONS.  Every reading the held words need here (the S-stage forms,
word-scoped pu.py sets) is applied by apply_famg() in main() only: pu.py,
setup.py, the pinned runs and the lockstep sweep do not see them (plan
F5 moves them).  Each has an injection in INJECTIONS, pinned in INJECT.

LABELS.  Every result here is SYNTHETIC and MODEL-STARTED.  No kind is
done until it is re-run at a shape the boot reaches (the census's first:
get_integer 1382, read_atom 1483, tag_and_value 523141, mark_element
523168; tools/boot_census/full_missing.tsv).  The kinds' census operand
shapes were NOT measured (form_shapes.tsv covers only formed kinds).
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import routine_check as RC  # noqa: E402
import synth_check as SC  # noqa: E402
import setup as SU  # noqa: E402
import pu as PU  # noqa: E402
import pimf  # noqa: E402
import state as ST  # noqa: E402

INT, ATOM, LIST, REF, REFx, UNDF = ST.INT, ST.ATOM, ST.LIST, ST.REF, ST.REFx, ST.UNDF
ATOMx, LISTx = ST.ATOMx, ST.LISTx
H = 0xe0400100          # the planted cells (above the bases' heap, as family (B)'s)


def I(n):
    return (INT, n & 0xffffffff)


def C(kind, which, v24, **ext):
    """a case: the kind (the decode table's name), the base, the
    instruction's low 24 bits, and ext: 'an' {reg: word}, 'r' {reg: word},
    'mem' ((address, word), ..), 'cell2' the second cell's value"""
    return (kind, which, v24, tuple(sorted((k, tuple(sorted(v.items())) if isinstance(v, dict) else v)
                                           for k, v in ext.items())))


def xyz(x, y, z):
    return x << 16 | y << 8 | z


def xc16(x, c):
    return x << 16 | (c & 0xffff)


# -- milestone 1: tag_and_value, get_integer, read_atom, mark_element ------
TAV = 'register_tag_and_value'
V = H                   # an unbound variable's cell
TAV_CASES = [C(TAV, 'body', xyz(4, 7, 8), an={7: w}, cell2=0x09000000) for w in (
    I(5), I(-1), (ATOM, 0x123), (ATOMx, 0x123), (LIST, H + 8), (LISTx, H + 8), (REF, V), (REFx, V),
    (ST.STRG, H + 0x10), (0x26, 0xe0001234))] + [
    C(TAV, 'body', xyz(4, 7, 7), an={7: (ATOMx, 0x55)}, cell2=0x09000000),
    C(TAV, 'body', xyz(4, 7, 8), an={7: (ATOMx, 0x55)}, cell2=0x07000000),
    C(TAV, 'body', xyz(4, 7, 8), an={7: (ATOMx, 0x55)}, cell2=0x08000000),
    C(TAV, 'guard', xyz(4, 2, 0), cell2=0x01000000)]
UV = ((V, (UNDF, V)),)
GI_CASES = [C('get_integer', 'body', xc16(7, c), an={7: (REF, V)}, mem=UV) for c in (5, 0, -5, 0x7fff, 0x8000)] + [
    C('get_integer', 'body', xc16(7, 5), an={7: (REFx, V)}, mem=UV),
    C('get_integer', 'body', xc16(7, 5), an={7: (REF, V + 1)}, mem=UV + ((V + 1, (REF, V)),)),
    C('get_integer', 'body', xc16(7, 5), an={7: (REF, V + 1)}, mem=UV + ((V + 1, (REFx, V)),)),
    C('get_integer', 'body', xc16(7, 5), an={7: I(5)}),
    C('get_integer', 'body', xc16(7, 5), an={7: I(6)}),
    C('get_integer', 'body', xc16(7, 5), an={7: (REF, V)}, mem=((V, I(5)),)),
    C('get_integer', 'body', xc16(7, 5), an={7: (ATOM, 5)}),
    C('get_integer', 'body', xc16(7, 5), an={7: (ATOMx, 5)}),
    C('get_integer', 'body', xc16(7, 5), an={7: (INT | 1, 5)}),
    C('get_integer', 'guard', xc16(2, 3), an={2: (REF, V)}, mem=UV)]
L = H + 0x20            # a structure for the reads
RA = 0x1234             # the atom read_atom is given


def ra(cell, which='guard', atom=RA, more=()):
    return C('read_atom', which, atom, r={2: (LIST, L)}, mem=((L, cell), (L + 1, I(9))) + UV + more)


RA_CASES = [ra((ATOM, RA)), ra((ATOMx, RA)), ra((ATOM, RA + 1)), ra(I(RA)), ra((REF, V)),
            ra((REFx, V)), ra((REF, V + 1), more=((V + 1, (ATOM, RA)),)),
            ra((REF, V + 1), more=((V + 1, (ATOMx, RA)),)), ra((REF, V + 1), more=((V + 1, (ATOM, 7)),)),
            ra((LIST, L)), ra((ATOM, 0xffffff), atom=0xffffff), ra((ATOM, RA), which='body')]
VS = H + 0x40           # a short vector of 3, a long one of 8, a list
VL = H + 0x50
ME_MEM = ((VS, I(1)), (VS + 1, (ATOM, 2)), (VS + 2, (LIST, L)), (L, (ATOM, RA)), (L + 1, I(9)),
          (VL, (ST.VDESC, VL + 3)), (VL + 1, I(8)), (VL + 2, I(8))) + tuple((VL + 3 + i, I(i)) for i in range(8)) + UV


def me(vec, pos, which='body', regs=(7, 8)):
    return C('mark_element', which, xyz(regs[0], regs[1], 0), an={regs[0]: vec, regs[1]: pos}, mem=ME_MEM)


VP = H + 0x60           # a 4-vector of pointers: a REFo, a LISTo, a VECT3o, a STRGo
ME_MEM += ((VP, (REF, V)), (VP + 1, (LIST, L)), (VP + 2, (ST.VECT0 + 6, VS)), (VP + 3, (ST.STRG, VL)),
           (L + 2, (ST.VECT0 + 6, VS)))
VX = H + 0x70           # a 2-vector of MRB-on atomic words: ATOMx, INTx
ME_MEM += ((VX, (ATOMx, 5)), (VX + 1, (INT | 1, 6)))
VS3 = (ST.VECT0 + 6, VS)
VP4 = (ST.VECT0 + 8, VP)
ME_CASES = [me(VS3, I(0)), me(VS3, I(1)), me(VS3, I(2)), me((ST.VECT0 + 7, VS), I(1)),
            me((ST.VECT, VL), I(3)), me((ST.VECT, VL), I(7)), me((LIST, L), I(0)), me((LIST, L), I(1)),
            me((LISTx, L + 1), I(1)), me(VS3, I(1), which='guard'),
            me(VP4, I(0)), me(VP4, I(1)), me(VP4, I(2)), me(VP4, I(3)), me((ST.VECT0 + 9, VP), I(2)),
            me((LIST, L + 1), I(1)), me((REF, VP), I(0)),
            me((ST.VECT0 + 4, VX), I(0)), me((ST.VECT0 + 4, VX), I(1))]
CASES = {TAV: TAV_CASES, 'get_integer': GI_CASES, 'read_atom': RA_CASES, 'mark_element': ME_CASES}
NAME = {TAV: 'tag_and_value'}

# -- milestone 2: the waits and the short ones ------------------------------
W_MEM = ME_MEM + ((H + 0x80, (REF, V)), (H + 0x81, (LIST, L)), (H + 0x82, (ATOM, 3)),
                  (H + 0x90, (ST.VDESC, H + 0x93)), (H + 0x91, I(9)), (H + 0x92, I(9)))
RV, RL, RA3 = (REF, V), (REF, H + 0x81), (REF, H + 0x82)    # to unbound, to a list, to ATOMo 3
VL8, VL9 = (ST.VECT, VL), (ST.VECT, H + 0x90)


def g(kind, x, v24=0, which='guard', cell2=None, y=None, **ext):
    an = {7: x}
    if y is not None:
        an[8] = y
    if cell2 is not None:
        ext['cell2'] = cell2
    return C(kind, which, 7 << 16 | (8 << 8 if y is not None else 0) | v24, an=an, mem=W_MEM, **ext)


WL_CASES = [g('wait_list', w) for w in ((LIST, L), (LISTx, L), (ATOM, 0), I(3), VS3, VL8, RV, (REFx, V), RL)]
WV0_CASES = [g('wait_vector_0', w) for w in ((ST.VECT0, 0), (ST.VECT0 + 1, 0), VS3, (ATOM, 0), I(0), RV)]
WV_CASES = [g('wait_vector', w, 8) for w in (VL8, (ST.VECT | 1, VL), VL9, VS3, (ATOM, 3), RV)] + [
    g('wait_vector', VL9, 9)]
A3 = (ATOM, 3)
WC_CASES = [g('wait_constant', w, cell2=(ATOM, 3)) for w in (A3, (ATOMx, 3), (ATOM, 4), I(3), RV, RA3)] + [
    g('wait_constant', w, cell2=I(5)) for w in (I(5), I(6), (INT | 1, 5))]
GC_CASES = [g('get_constant', w, cell2=(ATOM, 3), which='body') for w in (RV, (REFx, V), A3, (ATOM, 4))] + [
    g('get_constant', RV, cell2=I(-1), which='body'), g('get_constant', RV, cell2=(ATOMx, 3), which='body')]
JUMP_CASES = [C('jump', which, c & 0xffff) for which in ('guard', 'body') for c in (0x10, 0, -4)]
DIFF_CASES = [g('diff', a, y=b) for a, b in ((A3, (ATOM, 4)), (A3, A3), (I(5), I(5)), (I(5), (ATOM, 5)),
                                             ((LIST, L), A3), (A3, (LIST, L)), (RV, A3), (A3, RV),
                                             ((ATOMx, 3), A3), (I(5), I(6)), ((LIST, L), VS3))]
CASES.update({'wait_list': WL_CASES, 'wait_vector_0': WV0_CASES, 'wait_vector': WV_CASES,
              'wait_constant': WC_CASES, 'get_constant': GC_CASES, 'jump': JUMP_CASES, 'diff': DIFF_CASES})

# -- the readings (each INFERENCE unless said; apply_famg) -------------------
FAMG_FORMS = {
    TAV: ('y', None),
    'get_integer': ('s_tag', 'x'),
    'read_atom': ('sp_ir', None),
    'mark_element': ('s_odpf0', 'x'),
    # milestone 2: the S-stage tag test on x (wait_vector_N's form: the
    # same entry and nano-code but the immediate, setup.py's note)
    'wait_list': ('s_tag', 'x'), 'wait_vector_0': ('s_tag', 'x'), 'wait_vector': ('s_tag', 'x'),
    'wait_constant': ('s_tag', 'x'),    # wait's nano-code (ODPF 6, immediate INTo)
    'get_constant': ('s_tag', 'x'),     # get_nil's nano-code (ODPF 6, immediate UNDF)
    'jump': ('label_mdr2', None),       # execute's: ODSF 2, the label in MDR2
    'diff': ('x', None),                # MDR1 := A[x] (ODPF 0, DFF 3; OURS)
}
FAMG_MDR2_Y = {'mark_element'}     # ... and MDR2 := A[y] (OS1F 3, as get_bound_value's)
FAMG_TWIN_OTHER = [True]            # mark_element on LISTx: the other row (injection: off)
FAMG_OTHER_PTR = [SU.mekbn.MAR1, SU.mekbn.MAR2]      # the other row: both get the pointer
FAMG_S_CONST = {'get_integer': 'c16'}
FAMG_JR_WORDS = {0x1872}            # DSTF e jr := the previous word's ALU result
FAMG_MULTIWAY_WORDS = {0x1873}      # base(goto(jr), 1868)
FAMG_TTV_WORDS = {0x18dd}           # tag_to_value, its TGIF 2 stamp (pu.TTV_STAMP_WORDS)
FAMG_ODPF4_MATCH = {'get_integer'}  # the ODPF 4 match side's chain rows, as S_CHAIN_MATCH's
FAMG_ODPF4_DIRECT = {'get_integer'}  # another tag held directly: the ODPF 6 rows
FAMG_DIRECT_ROW = [None]            # injection: that row, not S_OTHER_ROW
FAMG_DEREF_WORDS = {0x3439: 0x2f}   # CNDF 7 EM1 2f: the dereference set-up (pu.DEREF_SETUP_WORDS)
_SETUP = SU.setup


def _setup_famg(pu, name):
    """setup.setup, then family (G)'s word-scoped readings of the start"""
    b = SU.base(name)
    form = SU.FORMS.get(b, (None,))
    if form[0] == 'sp_ir':
        idx, entry, imm = pu.fw.kl1_entries()[name]
        pu.tdar = None
        for k in ('MRP', 'COL'):
            pu.flags.pop(k, None)
        pu.ir_c8 = False
        sp = pu.r.get(SU.R_SP)
        pu.wr[SU.mekbn.MAR2] = (0, sp[1])
        pu.wr[SU.mekbn.MDR2] = (0, pu.ir[1])
        pu.wr[SU.mekbn.MDR1] = PU.STALE
        pu.wr[SU.mekbn.MAR1] = PU.STALE
        return entry
    if b in FAMG_ODPF4_DIRECT and SU.FORMS.get(b, (None,))[0] == 's_tag':
        idx, entry, imm = pu.fw.kl1_entries()[name]
        own = pu.an[pu.ir_field('x')]
        if not PU.is_stale(own) and own[0] & ~1 not in (REF, imm & ~1):
            # another tag held directly: S_OTHER_ROW / S_DIRECT_MRB_ROW's
            # rows, as an ODPF 6 entry's
            pu.wr[SU.mekbn.MDR1] = own
            pu.wr[SU.mekbn.MDR2] = (0, SU.sx16(pu.ir[1]) & 0xffffffff)
            pu.wr[SU.mekbn.MAR1] = PU.STALE
            pu.cond, pu.cond_cycle = False, 'S'
            if own[0] & 1:
                pu.flags.update(MRP=SU.mrp_flag(False), COL=False)
                return entry | (4 | SU.S_DIRECT_MRB_ROW) << 2
            return entry | (SU.S_OTHER_ROW if FAMG_DIRECT_ROW[0] is None else FAMG_DIRECT_ROW[0]) << 2
    if b in FAMG_MDR2_Y and FAMG_TWIN_OTHER[0]:
        idx, entry, imm = pu.fw.kl1_entries()[name]
        own = pu.an[pu.ir_field('x')]
        if not PU.is_stale(own) and own[0] == imm | 1 and own[0] != imm:
            # the immediate's MRB-on twin (LISTx): the other row (entry | 4)
            pu.tdar = None
            for k in ('MRP', 'COL'):
                pu.flags.pop(k, None)
            pu.ir_c8 = False
            pu.wr[SU.mekbn.MDR1] = own
            pu.tdar = ('S', pu.tgt[SU.ODPF0_COLUMN(SU.nano(pu.fw, idx)['TDPF'])][own[0] & 63])
            start = entry | SU.ODPF0_OTHER_ROW
        else:
            start = _SETUP(pu, name)
    else:
        start = _SETUP(pu, name)
    if b in FAMG_MDR2_Y:
        pu.wr[SU.mekbn.MDR2] = pu.an[pu.ir_field('y')]
        idx, entry, imm = pu.fw.kl1_entries()[name]
        own = pu.an[pu.ir_field('x')]
        if start != entry and not PU.is_stale(own):
            for r in FAMG_OTHER_PTR:     # the other row: the operand's pointer
                pu.wr[r] = (0, own[1])
    if b in FAMG_ODPF4_MATCH and SU.FORMS.get(b, (None,))[0] == 's_tag':
        idx, entry, imm = pu.fw.kl1_entries()[name]
        own = pu.an[pu.ir_field('x')]
        data, last = SU.deref(pu, own)
        if start == entry and data[0] == imm and last is not None:
            srp, col = SU.chain_reports(pu.mem, own, data, pu.tgt[5])
            if not srp:
                pu.flags.update(MRP=SU.mrp_flag(srp), COL=col)
                return entry | (1 | (2 if col else 0)) << 2
    return start


def apply_famg():
    SU.setup = _setup_famg
    SU.FORMS.update(FAMG_FORMS)
    SU.S_CONST.update(FAMG_S_CONST)
    PU.SPECIAL_DST_WORDS.update(FAMG_JR_WORDS)
    PU.MULTIWAY_JR_WORDS.update(FAMG_MULTIWAY_WORDS)
    PU.TAG_TO_VALUE_WORDS.update(FAMG_TTV_WORDS)
    PU.TTV_STAMP_WORDS.update(FAMG_TTV_WORDS)
    PU.DEREF_SETUP_WORDS.update(FAMG_DEREF_WORDS)


FULL = [False]          # --full: every difference, not the first three
_PRE = {}


def make(case):
    kind, which, v24, ext = case
    ext = dict(ext)
    pre = SC.base_pre(which)[0]
    st = pre.copy()
    st.npc = pre.npc
    tag, op = SC.opcode(kind)
    st.mem[pre.npc] = (tag, op << 24 | v24)
    if 'cell2' in ext:
        c2 = ext['cell2']
        st.mem[pre.npc + 1] = c2 if isinstance(c2, tuple) else (0, c2)
    for k, w in ext.get('an', ()):
        st.an[k] = w
    for k, w in ext.get('r', ()):
        st.r[k] = w
    for a, w in ext.get('mem', ()):
        st.mem[a] = w
    return st


def run_case(case):
    """-> (result, words, detail)"""
    st = make(case)
    kind = case[0]
    p, pc, n, stop = RC.held_run(st, kind)
    words = {u for u, _ in p.trace}
    post = st.copy()
    post.npc = st.npc
    try:
        pimf.Machine(post, st.npc).step()
    except pimf.Unreached as e:
        return 'UNREACHED', words, 'pimf: %s%s' % (e, '; ' + stop if stop else '')
    if stop:
        return 'STOP', words, stop
    d = RC.compare(post, p, pc)
    return ('equal' if not d else 'unequal'), words, '; '.join(d[:3] if not FULL[0] else d)


def fmt_case(c):
    kind, which, v24, ext = c
    e = dict(ext)
    out = ['%s %s %06x' % (NAME.get(kind, kind), which, v24)]
    for k, w in e.get('an', ()):
        out.append('A%x %s' % (k, ST.fmt(w)))
    for k, w in e.get('r', ()):
        out.append('R%02x %s' % (k, ST.fmt(w)))
    if 'cell2' in e:
        c2 = e['cell2']
        out.append(('cell2 %s' % ST.fmt(c2)) if isinstance(c2, tuple) else 'w4=%x' % (c2 >> 24))
    if kind == 'read_atom':
        mem = dict(e['mem'])
        w = mem[L]
        out.append('[sp] %s' % ST.fmt(w))
        if w[0] & ~1 == REF and w[1] != V:
            out.append('-> %s' % ST.fmt(mem[w[1]]))
    return ' '.join(out)


def run_kind(kind, verbose=False, quiet=False):
    res, words = [], set()
    for c in CASES[kind]:
        r, w, det = run_case(c)
        words |= w
        res.append((c, r, det))
        if verbose or (r != 'equal' and not quiet):
            print('   %-60s %s%s' % (fmt_case(c), r, ': ' + det if det else ''))
    eq = sum(1 for x in res if x[1] == 'equal')
    return len(res), eq, len(words), res


def report(kinds, verbose=False, quiet=False):
    out = {}
    for k in kinds:
        n, eq, nw, _ = run_kind(k, verbose, quiet)
        out[k] = (n, eq, nw)
        if not quiet:
            print('%-16s %2d SYNTHETIC cases, %2d equal, %3d held words' % (NAME.get(k, k), n, eq, nw))
    return out


def held_words(kinds=None):
    w = set()
    for k in kinds or CASES:
        for c in CASES[k]:
            w |= run_case(c)[1]
    return w


OTHER_RUNS = ('check_pu', 'u2_append', 'u3_goals', 'u3e_ipl', 'synth_check', 'synth_scsi',
              'synth_code', 'synth_shoen')
_OTHER = r"""
import contextlib, importlib, io, sys
sys.path.insert(0, %r)
import pu
seen, ev = set(), pu.PU.evaluate
def evaluate(self, upc):
    c = ev(self, upc)
    seen.add(c['micro_pc'])  # every word evaluated, as pu_coverage.py
    return c
pu.PU.evaluate = evaluate
m = importlib.import_module(%r)
with contextlib.redirect_stdout(io.StringIO()):
    try:
        m.main([%r])
    except SystemExit:
        pass
print(' '.join('%%x' %% u for u in sorted(seen)))
"""


def other_words():
    """the words every other run evaluates, each run in its own process (the
    synth harnesses' apply_* sets are module-global)"""
    import subprocess
    w = set()
    for name in OTHER_RUNS:
        out = subprocess.run([sys.executable, '-c', _OTHER % (HERE, name, name)],
                             capture_output=True, text=True, check=True).stdout
        w |= {int(x, 16) for x in out.split()}
    return w


# OBSERVED 2026-12-06: kind -> (cases, equal, distinct held words run)
PIN = {'register_tag_and_value': (14, 14, 9), 'get_integer': (15, 9, 24),
       'read_atom': (12, 10, 25), 'mark_element': (19, 8, 26),
       # milestone 2
       'wait_list': (9, 9, 23), 'wait_vector_0': (6, 6, 15), 'wait_vector': (7, 7, 25),
       'wait_constant': (9, 7, 29), 'get_constant': (6, 3, 16), 'jump': (6, 6, 1), 'diff': (11, 8, 29)}
# OBSERVED 2026-12-06: the cases (kind, index) whose held result differs
# from the contract, each a FINDING (the firmware differs from the
# contract, the reading that shows it decided) or OPEN (it rests on a
# reading not decided); ref/pu/readme/family_g.md "first milestone"
ME_F = 'FINDING: an atomic element is not marked, an MRB-on one is turned off (3df6 case_tag_setup mdr1 2, TGT column 5 -> 3e02 return / 3e04-3e05; PDSS SetMrbof sets it on; VPIM s_TurnMRBoffIfAtomic agrees with the held words)'
GI_F = 'FINDING: an unbound variable reached through an MRB-on pointer is bound to {INTx, c16} (row 1, 3844; PDSS Mrbof(reg) agrees; VPIM s_TurnMRBoffIfAtomic gives INTo); rests on FAMG_ODPF4_MATCH'
RA_O = "OPEN: an integer element with the atom's number passes (3438 CNDF 5 zero on the values, pu._cnd5); the contract fails it.  Either the firmware does, or CNDF 5 there compares the tags too: not decided"
KNOWN_UNEQUAL = {
    ('get_integer', 5): GI_F, ('get_integer', 7): GI_F, ('read_atom', 3): RA_O}
KNOWN_UNEQUAL.update({('mark_element', i): ME_F for i in (0, 1, 3, 4, 5, 6, 7, 9, 17, 18)})
# milestone 2
CV_O = "OPEN: an integer and an atom with the same number compare equal (CNDF 5 on the values, as read_atom's RA_O): wait_constant INTo 3 against the atom 3 passes, diff INTo 5 / ATOMo 5 fails; the contract has the tags differ"
GC_F = "FINDING: an unbound variable reached through a REFx is bound to {ATOMx, C} (the MRB of the path kept, as get_integer's GI_F; VPIM s_TurnMRBoffIfAtomic gives ATOMo)"
GC_O = "OPEN: a constant cell held with the MRB on (ATOMx, OURS: the assembler emits it off) is copied with its tag; VPIM turns it off"
KNOWN_UNEQUAL.update({('wait_constant', 3): CV_O, ('diff', 3): CV_O,
                      ('get_constant', 1): GC_F, ('get_constant', 5): GC_O})
# OBSERVED 2026-12-06: the cases pimf does not model (UNREACHED) or the held
# words STOP: (kind, index) -> the result and the held words' end
NOT_EQUAL = {
    ('get_integer', 9): 'UNREACHED, held ref/pu STOP 1946',     # INTo 6: the failure
    ('get_integer', 11): 'UNREACHED, held end 0c16',            # ATOMo 5: the failure
    ('get_integer', 12): 'UNREACHED, held ref/pu STOP 0d65',    # ATOMx 5 (row 5)
    ('get_integer', 13): 'STOP, held ref/pu STOP 0d64',         # INTx 5 (row 5)
    ('read_atom', 4): 'STOP, held ref/pu STOP 3412',            # a REFo to an unbound cell
    ('mark_element', 16): 'UNREACHED, held ref/pu STOP 6c21',   # a REF operand: the trap
    ('wait_constant', 5): 'UNREACHED, held end 3940',           # a REFo to ATOMo 3: not modelled
    ('get_constant', 3): 'UNREACHED, held ref/pu STOP 1946',    # ATOMo 4 against 3: the failure
    ('diff', 7): 'STOP, held ref/pu STOP 347e',                 # the second operand unbound: ADF 3
    ('diff', 10): 'UNREACHED, held ref/pu STOP 3483'}           # two terms not atomic


def held_end(case):
    st = make(case)
    p, pc, n, stop = RC.held_run(st, case[0])
    if stop:
        return stop.split(':')[0]
    return 'end %04x' % p.trace[-1][0] if p.trace else 'none'


def classify():
    """-> (unequal set, {(kind, i): result and held end} for UNREACHED / STOP)"""
    uneq, other = set(), {}
    for k in CASES:
        for i, c in enumerate(CASES[k]):
            r = run_case(c)[0]
            if r == 'unequal':
                uneq.add((k, i))
            elif r != 'equal':
                other[(k, i)] = '%s, held %s' % (r, held_end(c))
    return uneq, other


# -- injections (each a decision of this family; OBSERVED in INJECT) ---------
def _inj_model(name):
    return lambda: pimf.INJECTED.add(name)


INJECTIONS = {
    'synth_tav_form_off': lambda: SU.FORMS.pop(TAV, None),
    'synth_tav_jr_off': lambda: PU.SPECIAL_DST_WORDS.difference_update(FAMG_JR_WORDS),
    'synth_tav_multiway_off': lambda: PU.MULTIWAY_JR_WORDS.difference_update(FAMG_MULTIWAY_WORDS),
    'synth_tav_stamp_off': lambda: PU.TTV_STAMP_WORDS.difference_update(FAMG_TTV_WORDS),
    'synth_gi_form_off': lambda: SU.FORMS.pop('get_integer', None),
    'synth_gi_match_rows_off': lambda: FAMG_ODPF4_MATCH.clear(),
    'synth_gi_direct_rows_off': lambda: FAMG_ODPF4_DIRECT.clear(),
    'synth_gi_direct_row5': lambda: FAMG_DIRECT_ROW.__setitem__(0, 5),
    'synth_ra_form_off': lambda: SU.FORMS.pop('read_atom', None),
    'synth_ra_deref_off': lambda: [PU.DEREF_SETUP_WORDS.pop(u, None) for u in FAMG_DEREF_WORDS],
    'synth_me_form_off': lambda: SU.FORMS.pop('mark_element', None),
    'synth_me_mdr2_off': lambda: FAMG_MDR2_Y.clear(),
    'synth_me_ptr_mar1_only': lambda: FAMG_OTHER_PTR.remove(SU.mekbn.MAR2),
    'synth_me_ptr_mar2_only': lambda: FAMG_OTHER_PTR.remove(SU.mekbn.MAR1),
    'synth_me_twin_off': lambda: FAMG_TWIN_OTHER.__setitem__(0, False),
    'model_tav_deref': _inj_model('tav_deref'),
    'model_tav_tag_mrb_off': _inj_model('tav_tag_mrb_off'),
    'model_gi_mrb_reg': _inj_model('gi_mrb_reg'),
    'model_gi_no_free': _inj_model('gi_no_free'),
    'model_ra_sp_fail_kept': _inj_model('ra_sp_fail_kept'),
    'model_ra_no_collect': _inj_model('ra_no_collect'),
    'model_me_off': _inj_model('me_off'),
    # milestone 2
    'synth_wl_form_off': lambda: SU.FORMS.pop('wait_list', None),
    'synth_wv0_form_off': lambda: SU.FORMS.pop('wait_vector_0', None),
    'synth_wv_form_off': lambda: SU.FORMS.pop('wait_vector', None),
    'synth_wc_form_off': lambda: SU.FORMS.pop('wait_constant', None),
    'synth_gc_form_off': lambda: SU.FORMS.pop('get_constant', None),
    'synth_jump_form_off': lambda: SU.FORMS.pop('jump', None),
    'synth_diff_form_off': lambda: SU.FORMS.pop('diff', None),
    'model_wl_no_collect': _inj_model('wl_no_collect'),
    'model_wv0_keep_mrb': _inj_model('wv0_keep_mrb'),
    'model_wv_sp_on_fail_off': _inj_model('wv_sp_on_fail_off'),
    'model_wc_keep_mrb': _inj_model('wc_keep_mrb'),
    'model_end_word_r04_off': _inj_model('end_word_r04_off'),
}
# OBSERVED 2026-12-06: (cases changed in result or detail, the kinds)
INJECT = {
    'synth_tav_form_off': (14, ['tag_and_value']), 'synth_tav_jr_off': (14, ['tag_and_value']),
    'synth_tav_multiway_off': (14, ['tag_and_value']), 'synth_tav_stamp_off': (10, ['tag_and_value']),
    'synth_gi_form_off': (15, ['get_integer']), 'synth_gi_match_rows_off': (2, ['get_integer']),
    'synth_gi_direct_rows_off': (5, ['get_integer']), 'synth_gi_direct_row5': (3, ['get_integer']),
    'synth_ra_form_off': (12, ['read_atom']), 'synth_ra_deref_off': (7, ['read_atom']),
    'synth_me_form_off': (18, ['mark_element']), 'synth_me_mdr2_off': (18, ['mark_element']),
    'synth_me_ptr_mar1_only': (2, ['mark_element']), 'synth_me_ptr_mar2_only': (13, ['mark_element']),
    'synth_me_twin_off': (1, ['mark_element']),
    'model_tav_deref': (2, ['tag_and_value']), 'model_tav_tag_mrb_off': (5, ['tag_and_value']),
    'model_gi_mrb_reg': (2, ['get_integer']), 'model_gi_no_free': (1, ['get_integer']),
    'model_ra_sp_fail_kept': (5, ['read_atom']), 'model_ra_no_collect': (3, ['read_atom']),
    'model_me_off': (16, ['mark_element']),
    'synth_wl_form_off': (9, ['wait_list']), 'synth_wv0_form_off': (6, ['wait_vector_0']),
    'synth_wv_form_off': (7, ['wait_vector']), 'synth_wc_form_off': (9, ['wait_constant']),
    'synth_gc_form_off': (6, ['get_constant']), 'synth_jump_form_off': (6, ['jump']),
    'synth_diff_form_off': (11, ['diff']),
    'model_wl_no_collect': (1, ['wait_list']), 'model_wv0_keep_mrb': (1, ['wait_vector_0']),
    'model_wv_sp_on_fail_off': (1, ['wait_vector']), 'model_wc_keep_mrb': (2, ['wait_constant']),
    'model_end_word_r04_off': (7, ['get_constant', 'wait_constant'])}

_SAVE = {}
SAVED_SETS = ('SPECIAL_DST_WORDS', 'MULTIWAY_JR_WORDS', 'TAG_TO_VALUE_WORDS', 'TTV_STAMP_WORDS')
LOCAL = ('FAMG_ODPF4_MATCH', 'FAMG_ODPF4_DIRECT', 'FAMG_MDR2_Y')
LOCAL_LISTS = ('FAMG_DIRECT_ROW', 'FAMG_TWIN_OTHER', 'FAMG_OTHER_PTR')


def save():
    _SAVE['forms'] = dict(SU.FORMS)
    _SAVE['deref'] = dict(PU.DEREF_SETUP_WORDS)
    for name in SAVED_SETS:
        _SAVE[name] = set(getattr(PU, name))
    g = globals()
    for name in LOCAL:
        _SAVE[name] = set(g[name])
    for name in LOCAL_LISTS:
        _SAVE[name] = list(g[name])


def clear_injections():
    SU.FORMS.clear()
    SU.FORMS.update(_SAVE['forms'])
    PU.DEREF_SETUP_WORDS.clear()
    PU.DEREF_SETUP_WORDS.update(_SAVE['deref'])
    for name in SAVED_SETS:
        getattr(PU, name).clear()
        getattr(PU, name).update(_SAVE[name])
    g = globals()
    for name in LOCAL:
        g[name].clear()
        g[name].update(_SAVE[name])
    for name in LOCAL_LISTS:
        g[name][:] = _SAVE[name]
    pimf.INJECTED.clear()


def all_cases():
    """(kind, i) -> (result, detail)"""
    out = {}
    for k in CASES:
        for i, c in enumerate(CASES[k]):
            r, _, det = run_case(c)
            out[(k, i)] = (r, det)
    return out


def injection_table(base):
    out = {}
    for name in INJECTIONS:
        clear_injections()
        INJECTIONS[name]()
        try:
            got = all_cases()
        finally:
            clear_injections()
        new = sorted(kc for kc in got if got[kc] != base[kc])
        out[name] = (len(new), sorted({NAME.get(k, k) for k, _ in new}))
    return out


def suite():
    t0 = time.time()
    good = True
    out = report(list(CASES), quiet=True)
    ok = out == PIN
    good &= ok
    print('%-4s synth_data: %d kinds, %d SYNTHETIC cases, %d equal, %d held words (MODEL-STARTED)%s'
          % ('ok' if ok else 'FAIL', len(out), sum(v[0] for v in out.values()),
             sum(v[1] for v in out.values()), len(held_words()), '' if ok else '; got %s' % out))
    uneq, other = classify()
    ok = uneq == set(KNOWN_UNEQUAL)
    good &= ok
    nf = sum(1 for v in KNOWN_UNEQUAL.values() if v.startswith('FINDING'))
    print('%-4s synth_data: %d cases unequal to the contract (%d FINDING, %d OPEN; OBSERVED)%s'
          % ('ok' if ok else 'FAIL', len(uneq), nf, len(KNOWN_UNEQUAL) - nf,
             '' if ok else '; got %s' % sorted(uneq)))
    ok = other == NOT_EQUAL
    good &= ok
    print('%-4s synth_data: %d cases UNREACHED in pimf or STOPped on the held words (OBSERVED)%s'
          % ('ok' if ok else 'FAIL', len(other), '' if ok else '; got %s' % other))
    base = all_cases()
    got = injection_table(base)
    for name in INJECTIONS:
        ok = INJECT is not None and INJECT.get(name) == got[name] and got[name][0] > 0
        good &= ok
        print('%-4s injection %-26s %d cases changed, kinds %s%s'
              % ('ok' if ok else 'FAIL', name, got[name][0], ' '.join(got[name][1]) or 'none',
                 '' if ok else ' (pinned %s)' % (INJECT.get(name) if INJECT else None,)))
    print('synth_data suite: %s (%.1f s)' % ('PASS' if good else 'FAIL', time.time() - t0))
    return 0 if good else 1


def main(argv):
    apply_famg()
    save()
    FULL[0] = '--full' in argv
    if '--suite' in argv:
        return suite()
    verbose = '-v' in argv
    args = [a for a in argv[1:] if not a.startswith('-')]
    if '--inject' in argv:
        name = argv[argv.index('--inject') + 1]
        args.remove(name)
        INJECTIONS[name]()
    if '--words' in argv:
        print(' '.join('%04x' % u for u in sorted(held_words())))
        return 0
    if '--new-words' in argv:
        mine = held_words([TAV if a == 'tag_and_value' else a for a in args])
        new = sorted(mine - other_words())
        print(' '.join('%04x' % u for u in new))
        print('synth_data: %d distinct held words run, %d run by no other run (%s)'
              % (len(mine), len(new), ', '.join(OTHER_RUNS)))
        return 0
    kinds = [TAV if a == 'tag_and_value' else a for a in args] or list(CASES)
    t0 = time.time()
    out = report(kinds, verbose)
    print('synth_data: %d kinds, %d SYNTHETIC cases, %d equal (%.1f s)'
          % (len(out), sum(v[0] for v in out.values()), sum(v[1] for v in out.values()), time.time() - t0))
    if '--observe' in argv:
        print('PIN', out)
        uneq, other = classify()
        print('UNEQUAL', sorted(uneq))
        print('NOT_EQUAL', other)
        print('INJECT', injection_table(all_cases()))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
