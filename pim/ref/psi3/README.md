# `ref/psi3/`: the PSI-III's held KL0 firmware, executed (F6 / U5)

`docs/pu_fast_plan.md` F6 (`docs/pu_microcode_plan.md` rung U5): the
method of `ref/pu/` and `ref/pimf/` applied to the PSI-III that SIMPOS
runs on. The held control store is `PMPSI.DIR/syspsi` (32 Kw, the
PSI-III ESP/KL0 WCS). The higher-level model is `psi/kl0.py` (OURS). The
held stores are third-party and stay out of git: they are read in memory
from `docs/nonlocal/psdpim.tar.Z`, and no table or dump of them is
committed (the tools print rows at run time and pin counts and a digest).

    python3 ref/psi3/sysidat.py --check          the decode table's pins (in run_tests.sh)
    python3 ref/psi3/sysidat.py --injections     its injections (in run_tests.sh)
    python3 ref/psi3/sysidat.py --row 140        one entry decoded; --table all; --names vs kl0_opcodes.tsv
    python3 ref/psi3/kl0_check.py                the census table
    python3 ref/psi3/kl0_check.py --suite        the pins, one line (in run_tests.sh, ~2 s)
    python3 ref/psi3/kl0_check.py --seq          the longest held stretches in lockstep
    python3 ref/psi3/kl0_check.py --injections --check   every injection against its OBSERVED set (~25 s)

Files: `sysidat.py` (the decode table), `kl0_pu.py` (the KL0 PU: ref/pu's
`PU` on syspsi, unchanged, plus the KL0 S-stage stand-in), `kl0_check.py`
(the harness). Nothing in `ref/pu/` or `psi/` was changed.

## Current state (2026-12-06, first milestone)

- **sysidat decoded** (`sysidat.py`; source `PMPSI.DIR/sysidat`): the
  KL0 half of the decode table of `pimm.MEkbn`, in the same 56-bit
  nano-code, indexed by class << 8 | opcode. Pinned (below).
- **Held KL0 code on syspsi against `psi/kl0.py`**: 473 samples of 7
  instruction kinds from the held six-package workload, **387 equal, 0
  differ, 86 STOP**; a 32-instruction held stretch, `paragraph##
  predicate_bottom_icon` `draw_box/7` @39-@58 (`p_icon2.esp:43-51`, the
  `X+W-1` ... coordinates), **32 of 32 matched in lockstep, STOP @59
  `get_list` (no set-up form)**.
- **sysinit**: not re-decoded here. `asm/pu_sysinit.py` and
  `docs/pu_microcode_inference.md` 5 hold its map (init microcode at
  5000, three tag tables 5280 / 52c0 / 5300, messages, the mnemonic
  table at 5b81 + index, the decode-table copy at 6800). One KL0 fact is
  added (sysidat.py item 5): 5280 and 52c0 both carry a column that
  steps by 2 over KL0 tags 17..22 (svct1..svct6), so both are read as
  KL0 tables (INFERENCE). Open: which one a KL0 machine loads, which
  column each set-up selects, what the init microcode at 5000
  initialises.

## sysidat (step 1)

| Item | Finding | Label |
|---|---|---|
| Packing | `sysidat[i] = (v1 & 0xffff) << 48 \| t2 << 32 \| v2` of `pimm.MEkbn`'s entry i, classes 0/1, in 496 of 512 entries; bits 47-40, 56, 61-63 zero in all 1040 words; so the 56-bit nano-code is `(w >> 48) << 40 \| w & (2^40 - 1)`, the value `ref/pu/setup.nano` reads for KL1, and Fig. 3-22 (thesis p.127) lies on it as `setup.NANO` | MEASURED (HELD-SOURCE comparison) |
| The other 16 | 0x1a0-0x1af (putBYTE .. getwTAG, the byte / vector / string I/O built-ins) differ; `pimm.MEkbn`'s versions of all 16 are sysidat 0x400-0x40f, in order | MEASURED; "two variants of the I/O built-ins" INFERENCE |
| Index | class << 8 \| opcode, class 0 = pmi (cell tag 0x20), 1 = blt (0x21): all 177 pmi / blt rows of `psi/kl0_opcodes.tsv` land on populated entries (170 with blt as class 0), and sysinit's mnemonic for each names the row (put_value_t PVALT, add ADD, proceed PROC, allocate ALLOC, get_integer GINT, ...; `--names`) | MEASURED (two witnesses) |
| Start | bits 36-35 zero: the low 15 bits; else (index >> 7) << 11 \| the low 10 bits (MAF): 471 of 471 populated entries land on non-zero syspsi words; the KL1 table's rule on the same bits | MEASURED (`docs/psi_microword.md` 4.4) |
| Field meanings | ODPF, ODSF, OS1F / OS2F, EMO1 / EMO2 read as for KL1 (the nano twin, below) | INFERENCE |

Pins: 471 populated (455 KL0 + 16), digest `9db1d85d19e57f27`, the
counts above, the six named rows, the svct columns (5280 col 5, 52c0 col
1).

Found in passing (not acted on; `psi/` is another agent's critical
path): sysinit's names read some kl0_opcodes.tsv rows differently, for
example pmi c4 / e4 (both `try_me_else` in the tsv) are TRYM / FTRYM,
pmi d0 / d2 / dc are CUTM / CUTMP / MCUTM, blt 25 (`class_object`) is
LOCelm. A follow-up for the PSI side.

## The harness (step 3, first part)

The method is `ref/pu/routine_check.py`'s (F2). `psi/kl0.py` runs a
held workload and drives itself through `Machine.trace` (kl0.py is not
edited). Each executed instruction is censused by decode index and
operand shape. For a kind with a set-up form, the model's register
file before and after it go into a FRESH PU (MODEL-STARTED). The held
syspsi words run from sysidat's start to the end word, and the PU's
registers are compared with the model's.

- **Workload (HELD-SOURCE).** `kl0.census()`: every method of the
  classes of the six held packages (`pimfep`, `pimscsi`, `pimmcsp`,
  `pimmutil`, `mpsicspR`, `paragraph`) that need no SIMPOS class, each
  called once. These are compiled ESP programs that ran under SIMPOS.
  SIMPOS's own classes are not held (`docs/simpos/README.md`). 24,718
  pmi / blt instructions of 98 kinds are executed; 819 of them are of a
  kind with a form.
- **Projection (OURS).** int -> (0, v mod 2^32) (KL0 tag 0 = int,
  layers/KL0.md 2 anchor; PINT's own nano immediate EMO2 is 0). atom ->
  (1, serial). Anything else -> (3f, serial), an opaque word. An
  unset register is STALE.
- **Compared.** Every A register (0..31) after the instruction; no
  memory written; the routine reached its end word with no micro
  return pending.
- **Agreement by construction.** The routing of operands into MDR1 /
  MDR2 is the stand-in's (OURS). What the held words decide is the
  destination (DSTF 9 / a / b = A[x] / A[y] / A[z]), the value passed
  or computed (ALU add / subtract, CNDF 7 EM1 09 overflow), the result
  tag (TGIF 2 stamp), and the routine's path and end (sysidat's start,
  the conditional ends 0455 / 1121 / 1131 / 11a2 / 11a8). An opaque
  word that reaches a tag condition (CNDF 8-f) is a STOP, not an arm
  picked by the projection.

### The KL0 PU and S stage (`kl0_pu.py`)

- `KL0PU` is `ref/pu/pu.py`'s `PU` with the WCS set to syspsi.
  `pu.py`'s 121 word-scoped addresses (every `*_WORDS` / `*_FRAMES`
  set, all image-2 addresses below 6800) raise if a KL0 run executes
  one (KL1_SCOPED); none is executed on the paths run. The tag table
  raises (which KL0 table and column: open). The KL1 dereference is
  not used.
- FORMS0. Each form is the KL1 form (`ref/pu/setup.FORMS`) of the KL1
  entry with the same nano-code from ACF to EMO1 (the "nano twin"),
  checked at run time. Otherwise it is OURS, with the support named:

| KL0 kind | Start | Form | Basis |
|---|---|---|---|
| pmi a3 put_value_t A, X | 0c02 | MDR1 := A[y] | twin put_value, the same nano-code and the same word (31da): INFERENCE |
| pmi a7 put_integer A, n | 0806 | MDR1 := (EMO2, sign-extended n) | twin put_integer (31cd, the same word): INFERENCE; the sign extension INFERENCE as kl0.py's |
| blt 40 add, 41 subtract | 1120, 1130 | MDR1 := A[x], MDR2 := A[y]; COND := both int | twin add / subtract (ACF 5 vs 4): INFERENCE; a non-integer operand is a STOP (the S-stage dereference, DFF 2, is not modelled) |
| pmi 21 get_variable_t A, X | 0454 | MDR1 := A[x] | no twin: OURS, with support (0454 writes A[y] from MDR1) |
| blt 45 add_constant, 46 subtract_constant | 11a1, 11a7 | MDR1 := A[x], MDR2 := (EMO2, the y byte); COND := A[x] int | no twin: OURS, with support (11a1 / 11a7 are ADD's / SUB's first word); COND INFERENCE as ADD's |

Of the 455 populated KL0 entries, 116 have an exact nano twin in KL1
(93 of them with a KL1 form). The kinds executed most often (GVARP,
ALLOC, UVART, TRYM, ...) have none. They need the environment and
choice-point frames in memory, which is the next step.

### Census (`--suite`, pinned)

| Kind | Run | Equal | Stop | Held words (equal runs) | Stop reason |
|---|---|---|---|---|---|
| pmi a3 PVALT | 196 | 196 | 0 | 0c02 | |
| pmi a7 PINT | 42 | 42 | 0 | 0806 (2 negative immediates) | |
| blt 40 ADD | 61 | 40 | 21 | 1120 1121 | bound-variable operand: S-stage dereference not modelled |
| blt 41 SUB | 11 | 1 | 10 | 1130 1131 | the same |
| blt 45 ADDcnst | 48 | 40 | 8 | 11a1 11a2 | the same |
| blt 46 SUBcnst | 45 | 40 | 5 | 11a7 11a8 | the same |
| pmi 21 GVART | 70 | 28 | 42 | 0454 0455 | 0454 CNDF 9 tag test on an opaque word (a variable, vector or instance: KL0 tag not decided) |

Samples are capped at 40 per shape. No sample differs.

**Lockstep (`--seq`).** The longest stretch of consecutive held
instructions all of a formed kind is `paragraph##predicate_bottom_icon`
(and `predicate_top_icon`) `draw_box/7` @39-@58: ADD / SUBcnst / ADDcnst,
32 instructions. Source: `p_icon2.esp:43-51`, held in
`pimos.tar.Z src_util/paragraph` (KNOWN-PLAINTEXT). It runs in one PU,
registers carried and never re-seeded, every register compared at every
boundary: **32 of 32 matched**. **STOP @59: pmi 2a get_list** (GLIST),
which has no set-up form.

## Injections, OBSERVED (`--injections --check`, `sysidat.py --injections`)

| Injection | What it plants | Moves (observed) |
|---|---|---|
| sysidat `pack_shift40` | high half read at bit 40 (the KL1 compaction) | equal_kl1_table |
| sysidat `start_low15` | always the low 15 bits | start_lands |
| sysidat `blt_class0` | blt indexed as class 0 | tsv_populated, named |
| `kl1_store` | WCS = the KL1 configuration (image 2 under 6800) | all 7 kinds, seq |
| `start_low15` | the same in the harness | ADD, SUB, ADDcnst, SUBcnst, PINT, seq |
| `blt_class0` | the same in the harness | ADD, SUB, ADDcnst, SUBcnst, GVART, seq, total |
| `opd_xy_swap` | DSTF/SC1F 9 <-> a (A[x] <-> A[y]) | GVART, PVALT, PINT |
| `opd_b_is_x` | DSTF/SC1F b = A[x] | ADD, ADDcnst, SUBcnst, seq (SUB's one sample has R = A) |
| `c16_unsigned` | put_integer's immediate not sign-extended | PINT |
| `int_tag1` | the projection's int tag 1 (atom 0) | ADD, ADDcnst, SUBcnst, PINT, seq |
| `twin_off_put_value_as_integer` | put_value_t given put_integer's form | PVALT |
| `s_cond_false` | the S stage's COND false | ADD, SUB, ADDcnst, SUBcnst, seq |
| `c8_in_mdr1` | add/subtract_constant's operands swapped | ADDcnst, SUBcnst, seq |
| `opaque_guard_off` | opaque words may reach a tag test | GVART: all 70 "equal", the 42 opaque samples taking 0454's not-undefined arm, an agreement the projection makes (why the guard exists) |
| `no_scope_guard` | the KL1_SCOPED guard off | nothing: no word-scoped address is on the paths run (expected) |

## INFERENCE list

- Packing and field reading: the KL1 table's 56-bit nano-code and
  `setup.NANO` (Fig. 3-22 right-aligned), carried to sysidat. The 496
  equal entries make the packing a measurement; the field meanings are
  KL1's.
- 0x1a0-0x1af against 0x400-0x40f: two variants of the I/O built-ins.
  Which one a machine loads is not stated.
- sysinit 5280 / 52c0 are KL0 tag tables (svct columns).
- The nano-twin forms (put_value_t, put_integer, add, subtract). The
  S-stage COND of add / subtract (KL1's ODPF3_XY_COND) and of
  add/subtract_constant.
- put_integer's sign extension (as `psi/kl0.py`).
- The KL0 tag numbers used by the projection: int 0, atom 1 (anchors of
  layers/KL0.md 2). They are consistent with PINT's EMO2 0 and ADD's
  result stamp (1121 TGIF 2 EM1 0).
- ref/pu's generic field rules on syspsi words (DSTF 9/a/b, AS1F 4,
  ALF, TGIF 2, CNDF 7 EM1 09, CNDF 9, the conditional end). They are
  discriminated on KL0 by the injections above, where they move a pin.

## Next

- Environment and choice-point frames (Y registers in memory: GVARP,
  PVALP, ALLOC, PROC, TRYM, RETRYM) and the S-stage dereference (DFF 2
  / 3), with KL0's ref / undef tags. That needs the KL0 tag table
  (sysinit 5280 / 52c0) decided.
- A longer lockstep: `draw_box/7` continues with `get_list` @59 and
  `unify_*`.
- sysinit's init microcode (5000-523f) on the PU: what it writes.
