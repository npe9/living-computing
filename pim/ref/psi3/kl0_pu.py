#!/usr/bin/env python3
"""The PSI-III PU running the held KL0 firmware (F6 / U5): ref/pu's E-stage
simulator (ref/pu/pu.py, unchanged) on the held syspsi control store, with
a KL0 decode (sysidat.py) and a KL0 S-stage stand-in.

WHAT IS HELD AND WHAT IS STOOD IN

- HELD: every microinstruction executed is the syspsi word at that
  address (PMPSI.DIR/syspsi, 32 Kw, the PSI-III ESP/KL0 WCS; read in
  memory, never copied), decoded by ref/pu's generic field rules.  The
  start address is sysidat's (sysidat.py, MEASURED).
- CARRIED FROM KL1, NOT DISCRIMINATED ON KL0 UNTIL A RUN DOES (INFERENCE):
  ref/pu's generic rules (field meanings: DSTF 9/a/b = A[x/y/z]
  (RULES['opd_fields']), AS1F 4 = MDR1, ALF, TGIF 2's stamp, CNDF 7's
  rare conditions, the end word).  docs/pu_microcode_inference.md 5a
  found KL0 ADD / SUB / EQ / LESST to be KL1's words but for the target,
  so the same reading is expected; kl0_check.py's injections show which
  of them a KL0 run discriminates.
- GUARDED: ref/pu's word-scoped rules (every pu.*_WORDS / *_FRAMES set)
  name image-2 addresses; below 0x6800 syspsi holds different code at
  those addresses, so a KL0 run that executes one of them raises
  (KL1_SCOPED) instead of borrowing a KL1 decision.  The KL1 tag table
  (5300) is replaced by a table that raises: which of sysinit's 5280 /
  52c0 is KL0's, and which column a KL0 set-up selects, is open
  (sysidat.py item 5).  pu.py's KL1 dereference (setup.deref, KL1 tag
  numbers) is not used: the stand-in refuses a non-integer where the
  KL1 form dereferences.
- OURS: the S stage (FORMS0 below), the instruction register (the KL0
  cell's tag and value, cell tag 0x20 pmi / 0x21 blt), and the
  projection of psi/kl0.py's terms to (tag, value) words (kl0_check.py).

FORMS0: each KL0 form is the KL1 form (ref/pu/setup.FORMS) of the KL1
decode entry whose nano-code is the KL0 entry's in every field from ACF
to TDPF (the "nano twin"); the twin is checked at run time, and an entry
whose fields differ from the declared ones raises (SStageUnknown).
INFERENCE (twin): the nano-code drives the same S-stage hardware for
both languages (thesis p.125: one decode table, a KL0/KL1 flag per
entry).

    pmi a3 put_value_t A, X   PVALT 0c02  twin put_value (31da, same word)
                              MDR1 := A[y]
    pmi a7 put_integer A, n   PINT 0806   twin put_integer (31cd, same word)
                              MDR1 := (EMO2, sign-extended imm16)
    blt 40 add A, B, R        ADD 1120    twin add (3a68; ACF 5 vs 4)
    blt 41 subtract A, B, R   SUB 1130    twin subtract (3a70; ACF 5 vs 4)
                              MDR1 := A[x], MDR2 := A[y]; start | 4 unless
                              both tags are the immediate's (EMO2 0), COND
                              := both are (setup 's_odpf3_xy')
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.join(HERE, '..', '..')
sys.path.insert(0, os.path.join(PIM, 'asm'))
sys.path.insert(0, os.path.join(PIM, 'ref', 'pu'))
sys.path.insert(0, HERE)
import mekbn          # noqa: E402
import pu as PU       # noqa: E402
import pu_store       # noqa: E402
import setup as S     # noqa: E402
import sysidat        # noqa: E402

M32 = 0xffffffff
SHARED_LO = 0x6800     # syspsi words from here up are the ones ref/pu runs for KL1 too
NANO_TWIN_FIELDS = ('ACF', 'DFF', 'ODPF', 'OS1F', 'OS2F', 'ODSF', 'TDPF', 'EMO1')
# ACF (the A stage's address calculation) is not used by a register form;
# where the twin differs only there, the difference is listed per form.


def kl1_scoped():
    """Every image-2 address a ref/pu rule is scoped to."""
    out = set()
    for k, v in vars(PU).items():
        if k.isupper() and (k.endswith('WORDS') or k.endswith('FRAMES')) \
                and isinstance(v, (set, frozenset, dict, list, tuple)):
            out |= {a for a in v if isinstance(a, int)}
    return out


_SCOPED = []


class NoTGT(object):
    """The KL0 tag table: not decided (sysidat.py item 5)."""

    def __getitem__(self, k):
        raise PU.Unmodelled(PU._UPC[0], 'KL0 tag dispatch: which TGT (5280 / 52c0) and'
                            ' column KL0 uses is not decided')


# FORMS0: decode index -> (form, the KL1 twin's name, nano fields that may
# differ from the twin's)
FORMS0 = {
    0x0a3: ('y', 'put_value', ()),
    0x0a7: ('c16', 'put_integer', ()),
    0x140: ('xy_imm', 'add', ('ACF',)),
    0x141: ('xy_imm', 'subtract', ('ACF',)),
    # no KL1 twin (OURS, with support): get_variable_t's words 0454-0457
    # write DSTF a = A[y] from AS1F 4 = MDR1, so the S stage must leave
    # A[x] in MDR1 (KL1's 'x' form, b_shift_left: ODPF 2, OS1F 4; ODSF
    # 2 there, 0 here)
    0x021: ('x', None, ()),
    # add_constant / subtract_constant (OURS, with support): 11a1 / 11a7
    # are ADD's / SUB's first word (MDR1 +/- MDR2, CNDF 7 EM1 09, result
    # to A[z]), so the S stage must leave A[x] in MDR1 and the constant
    # (the y byte, tag EMO2) in MDR2.  The routine has no tag test before
    # the add (the ODPF 3 start of ADD is absent), so a non-integer A[x]
    # is refused here, not computed.
    0x145: ('x_c8', None, ()),
    0x146: ('x_c8', None, ()),
}
TAG_CNDF = (8, 9, 0xa, 0xb, 0xc, 0xd, 0xe, 0xf)   # pu.COND_RULES' tag tests
OPAQUE = 0x3f          # kl0_check.Proj's word for a term with no decided KL0 form
# injection switches (kl0_check.py --inject)
STORE = 'psi'          # 'kl1_store': the KL1 configuration (image 2 under 6800)
TWIN_CHECK = True
C16_SIGNED = True      # put_integer's immediate sign-extended (INFERENCE, as psi/kl0.py)
S_COND = True          # the S stage's COND when the tag test passes ('s_cond_false')
XY_SHIFT = 2           # the ODPF 3 start modification bit (setup.ODPF3_SHIFT)


class KL0PU(PU.PU):
    def __init__(self):
        st = pu_store.stores()
        PU.PU.__init__(self, fw=st.fw)
        self.st = st
        self.img = st.psi if STORE == 'psi' else st.kl1_wcs
        self.tgt = NoTGT()
        if not _SCOPED:
            _SCOPED.append(kl1_scoped())
        self.scoped = _SCOPED[0]

    def step(self, upc):
        if upc is not None and upc < SHARED_LO and upc in self.scoped:
            raise PU.Unmodelled(upc, 'KL1_SCOPED: a ref/pu rule scoped to image 2\'s word'
                                ' %04x; syspsi holds other code there' % upc)
        return PU.PU.step(self, upc)

    def evaluate(self, upc):
        c = PU.PU.evaluate(self, upc)
        if mekbn.field(self.img[upc], 'CNDF') in TAG_CNDF:
            seen = [v for _, v in c['reg_reads']] + list((c['alu_seen'] or ())[:2]) + \
                [getattr(self, 's1_seen', None)]
            if any(isinstance(v, tuple) and v[0] == OPAQUE for v in seen):
                raise PU.Unmodelled(upc, 'CNDF %x tag test on an opaque word (a term whose'
                                    ' KL0 tag is not decided)' % mekbn.field(self.img[upc], 'CNDF'))
        return c


def twin(st, name):
    idx, _, imm = st.fw.kl1_entries()[name]
    return S.nano(st.fw, idx), imm


def setup0(pu, idx):
    """Load MDR/MAR for the KL0 instruction pu.ir (decode index idx);
    return the microprogram start address.  Raises S.SStageUnknown for
    an entry with no form, or an operand the form does not cover."""
    st = pu.st
    if idx not in FORMS0:
        raise S.SStageUnknown('no KL0 set-up form for %03x %s' % (idx, st.mnemonic(idx)))
    form, tname, free = FORMS0[idx]
    w = st.idat[idx]
    nc = sysidat.fields(w)
    start = sysidat.start(st.idat, idx)
    paged = (w >> 35) & 3 != 0
    imm = nc['EMO2'] if paged else None
    if TWIN_CHECK and tname:
        tn, timm = twin(st, tname)
        diff = [f for f in NANO_TWIN_FIELDS if f not in free and nc[f] != tn[f]]
        if diff or (imm is None) != (timm is None):
            raise S.SStageUnknown('%03x %s: nano-code differs from its twin %s in %s' % (
                idx, st.mnemonic(idx), tname, ' '.join(diff) or 'the start form'))
    pu.tdar = None
    t, v = pu.ir
    if form == 'y':
        pu.wr[mekbn.MDR1] = operand(pu, 'y')
        return start
    if form == 'x':
        pu.wr[mekbn.MDR1] = operand(pu, 'x')
        return start
    if form == 'c8_mdr1':           # injection only: the operands the other way round
        pu.wr[mekbn.MDR2] = operand(pu, 'x')
        pu.wr[mekbn.MDR1] = (nc['EMO2'], (v >> 8) & 255)
        pu.cond, pu.cond_cycle = S_COND, 'S'
        return start
    if form == 'x_c8':
        d1 = operand(pu, 'x')
        if d1[0] != imm:
            raise S.SStageUnknown('%s on tag %02x: only an integer operand is run' % (
                st.mnemonic(idx), d1[0]))
        pu.wr[mekbn.MDR1] = d1
        pu.wr[mekbn.MDR2] = (nc['EMO2'], (v >> 8) & 255)
        # COND := the operand's tag is the immediate's (INFERENCE: as
        # 's_odpf3_xy' / ODPF3_XY_COND; 11a1's JMPF e tests a condition
        # no earlier word of the routine forms)
        pu.cond, pu.cond_cycle = S_COND, 'S'
        return start
    if form == 'c16':
        c = v & 0xffff
        if C16_SIGNED and c & 0x8000:
            c -= 0x10000
        pu.wr[mekbn.MDR1] = (nc['EMO2'], c & M32)
        return start
    if form == 'xy_imm':
        d1, d2 = operand(pu, 'x'), operand(pu, 'y')
        pu.wr[mekbn.MDR1], pu.wr[mekbn.MDR2] = d1, d2
        ok = all(d[0] & ~1 == imm & ~1 for d in (d1, d2))
        if not ok:
            raise S.SStageUnknown('%s on tags %02x, %02x: the S stage dereferences (DFF %d);'
                                  ' a KL0 dereference is not modelled' % (
                                      st.mnemonic(idx), d1[0], d2[0], nc['DFF']))
        pu.cond, pu.cond_cycle = S_COND, 'S'
        return start
    raise S.SStageUnknown('form %s' % form)


def operand(pu, which):
    r = pu.ir_field(which)
    if r not in pu.an:
        raise S.SStageUnknown('A%02x read, never set' % r)
    return pu.an[r]


def run(pu, cell_tag, value, limit=400):
    """Run one KL0 instruction: decode, S stage, the held words to the end.
    Returns (decode index, start, words)."""
    cls = {0x20: 'pmi', 0x21: 'blt'}[cell_tag]
    idx = sysidat.index(cls, value >> 24)
    pu.ir = (cell_tag, value)
    a = setup0(pu, idx)
    n = pu.run(a, limit)
    return idx, a, n
