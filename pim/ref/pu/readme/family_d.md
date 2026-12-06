# F3 family (D): the SCSI built-ins, SYNTHETIC (2026-12-06)

`docs/pu_fast_plan.md` F3, family (D): the SCSI built-ins with the
board boundary. The harness is `ref/pu/synth_scsi.py`, and its header has
the method (family (A)'s `synth_check.py` method, in a file of its own).
The model's routines are in `ref/pimf/scsi.py`.

## F3 family (D), first milestone

**Every result on this page is SYNTHETIC and MODEL-STARTED.** The boot
meets these kinds only in its go phase: `scsi_where` at instruction
195,117,227, `scsi_init` at 195,117,705, `scsi_command` (127 times) from
195,120,797 (`tools/boot_census/full_kinds.tsv`). That is far past u3e's
1157, so `routine_check` cannot sample them. No kind counts as done until
it is re-run at a shape the boot reaches.

### The board boundary is the parameter area, not 1a0

The plan's "low-memory block at `1a0`" was read with the old 6-bit
SC2F b immediate. Under rassy's reading (`readme/rassy.md`), `EM 1a0` is
`a0 ror 8` = a0000000, the cell (10 : 0) itself. So:
- `scsi_init` 6159-615b reads (10 : 0). The CSP's
  `csp_system_address_table` mreg/2 names it **peno** (`pmi 29 01 fb d4`,
  the first '(10 : N)' trailer term). `csp_sys_init` puts it at @3ae-3bd
  (`one_of_pe`'s `pe_number`). HELD-SOURCE.
- 615f-6162 write (10 : 63) and 6168-616a write (10 : 61). Neither is
  one of the CSP table's 61 '(10 : N)' names, which stop at dmfp (10 : 4f)
  (then 9f, a0, c0). PIMM.PARAM's area-5 map leaves A:000040-00006F
  unnamed. The roles come from VPIM, which keeps the same two variables
  in the globals `D_ScsiSelectVect` and `D_ScsiInterruptStr`
  (`klb_body_blt_io.psl.c` 2219-2275, 2713; `init_vpim.psl.c` 650-651).
  INFERENCE.
- `scsi_where` 61b2-61b5 reads the plain cells a5 and a4, **pecy** and
  **pecx** (mreg/2's own constants `pmi 27 01 00 a5` / `a4`). `csp_sys_init`
  @139-150 puts them from its parameters of the same names. HELD-SOURCE.
- Neither routine touches a device. What is OURS is these cells' values:
  peno, pecx and pecy, each tagged INTo, the tag as `u3_goals`' PARAMS.
  It matters now, because `scsi_init`'s Obj takes (10 : 0)'s tag on the
  held words. That is NOT discriminated: every case seeds INTo.
  Milestone 2 adds a case with another tag.

**6c06 is a micro-trap, not a device call** (read statically with
`asm/mekbn.py`'s printer, NOT with rassy: rassy is to be run on 6c06 /
6c34 / 6c35 before `scsi_command` is modelled). `scsi_command`'s 6129 is
`call 6c06`. 6c04-6c06 all `call 6c34`, which calls 6c7d (the register
dump to the console processor) and then loads class 2 into MDR1
(`MDR1 <- R05`, EM1 2) before 6c40. This is the same table that
`readme/u3e.md` "past 1152" read with rassy (6c07 class 3, 6c21 class 7).

6129 is reached through 6126-6128 (three `call 6660`, a bare return).
Those are reached from:
- 21 of the 48 rows of the jump table 6000-602f (rows of eight; the
  returns are at 6007, 6017, 601f, 6027 and 602f). `scsi_command`'s
  60b7, 60b9, 60bb, 60bd and 60bf jump into it (JMPF 1, at 6000, 6010,
  6018, 6020 and 6028);
- 6213, 6314 and 6320, outside `scsi_command`.

So 6c06 is where these paths trap on the rows they do not handle, not
the command's path to the device (static reading, not run). 611c-6125 are
`scsi_command`'s exception exits (W10 := the argument position, then 1924),
as VPIM's `excep_arg_pos`. Where its device side is, is NOT established:
PIMM.PARAM's "SCSI" lines, `cmdrecn` 5 and `screcb` (10 : 15C00) (plain
cells d2 / d3), are the candidate. No S2 immediate of 6030-6125 is d2, d3
or 15C00 (a scan of SC2F 8-c; other address paths not read). INFERENCE.
It is not run here.

### The routines

**scsi_init 6153** (25 words of its own, 6153-616a and 6660, plus the
allocators: 42 held words over the cases). In order:
- PMPF (CNDF 7 EM1 1a, `pu.FLAG_CONDS`) is tested at 6153 / 6154. Set, it
  jumps to 6159; clear, it runs 6155-6158, four `call 6660` (returns), and
  then 6159. Both arms are run (cases 0 and 5) and are equal.
- A[x] := (10 : 0) << 16, OR 0 (615c, 615d).
- 3320 gives a variable. A[y] and (10 : 63) get it.
- 3320 gives a second variable, and 3334 gives a 4-vector from (10 : 4),
  f4p. The vector is {4000h, 1000h, 1, the second variable}. (10 : 61)
  gets the variable, and A[z] := the vector.

The contract is VPIM's PIM/s firmware, `kblt_b_simple_scsi_init`
(`klb_body_blt_simple_io.psl.c` 694-745). It gives Info = {16'4000,
16'1000, 1, V} with V kept in `D_ScsiInterruptStr`, and Obj = CL << 16 |
PE << 8 | 0. VPIM's full `kblt_b_scsi_init` gives the report variable
kept in `D_ScsiSelectVect` (PIM/s returns {0,0,0} instead). PIM/m puts
peno in the cluster field (INFERENCE).

**scsi_where 61b2** (42 words of its own in 61b2-61f3, plus the
allocators: 58 held words over the cases). It has two arms:
- **PMPF set.** 61c8 builds [{0,0,0,6}] whatever pecx and pecy hold.
- **PMPF clear.** It computes a list from pecy and pecx. For one PE it is
  [{0,0,0,6}].

The contract is PIMOS's `bios/boot/scsi_conf.kl1` (the grammar; its
`default` and one-FEP clauses give [{0,0,0,6}]) and VPIM's
`kblt_b_simple_scsi_where` (the list cell first, then the vector).
pimf models only PMPF set and the one-PE machine. The Pseudo PIM/m's one
FEP as scsi_conf's default is INFERENCE.

### Measured (`python3 ref/pu/synth_scsi.py`)

2 kinds, 28 SYNTHETIC cases, 17 equal, 0 unequal, 11 UNREACHED (pimf
does not model the case). 88 distinct held words: 67 the routines' own
(6153-616a, 61b2-61f3, 6660), 21 the shared allocators and refill (3320-3324,
332b, 332e-3330, 3334-3336, 3343-3346, 3365, 3367-336a).

| kind | cases | equal | UNREACHED | held words |
|---|---|---|---|---|
| scsi_init | 13 | 12 | 1 (f4p empty: held STOP 3345) | 42 |
| scsi_where | 15 | 5 | 10 (below) | 58 |

The `scsi_init` cases are:
- peno 0, 1, 5, 7f and 12345 (the shift, and bits past 32 lost);
- PMPF set;
- x, y, z distinct (7, 8, 9) and aliased: 7,7,7; b,c,c; b,c,b; 2,2,9;
  and 0,1,2;
- R19 at its last cell (equal: pimf's pop1 refill and 3320 agree);
- f4p empty (UNREACHED in pimf; the held words STOP at 3345 on the nil
  link).

`scsi_where`: pecx x pecy 1x1, PMPF set at 1x1, 4x4 and 16x16 (all equal,
[{0,0,0,6}]). **OBSERVED, held only, no contract** (`OBSERVED_WHERE`):
| case | held list |
|---|---|
| 2x1, 1x2, 2x2, 1x4 | [{0,0,0,6}] |
| 4x2 | [{0,0,0,6},{2,0,0,6}] |
| 8x1 | [{0,0,0,6},{2,0,0,6},{4,0,0,6},{6,0,0,6}] |
| 1x8 | STOP 61e0, shift_left |
| 16x16 | STOP 61ce, shift_left |

Read off these lists alone (OBSERVED, held only, pecy 4 or less;
INFERENCE): the firmware puts a SCSI port on every second PE in x. That is not
PIMOS's `kl1_network` table ({1,0,0,6} for more than 8 nodes with one
FEP), which counts FEPs, not ports. R1a at its last cell runs to
[{0,0,0,6}] on the held words (pimf: R1a's refill not modelled). f4p
empty STOPs at 3345.

### Decisions (each INFERENCE, word-scoped, each with an injection)

- **`pu.SCSI_SHIFT_WORDS` {615c}**: `MDR1 := MDR1 shift_left 10h`
  (AS1F 2 / AS2F 0, the EM1 constant, as at 1d9d and 1da5). Discriminated
  by peno 1, 5, 7f, 12345 against VPIM's `_SHIFT_LEN_16`. Injection
  `synth_scsi_shl_off`: 12 cases (every scsi_init case that ran) STOP at
  615c.
- **`pu.TGIF3_S1_PLAIN_WORDS` {3346}**: the sized allocator's return
  word gives MDR1 / MAR1 the S1 value (W1c, the {VECTko, cell} that 3343
  made) without the TGIF 3 EM2 stamp. EM2 there is 06, and on this JMPF 1
  word it is also return-address bits. R1f's ALU stamp stays.
  - Evidence: scsi_init's 6165 (A[z] := MDR1) and scsi_where's 61ea /
    61f2 (car := MDR1) are the only callers that use MDR1 unstamped. With
    the stamp they give {REFo, cell}, which dereferences to INTo 4000h,
    not a vector. An EM1 stamp would give VECT6o.
  - Every other caller of 3331-333f stamps MDR1 itself (new_vector 1e85,
    merge, ...), so no pinned run's result moved: u3e_ipl 1148/1157 and
    23,421 words, and every other pin unchanged.
  - The other 47 image-2 words with TGIF 3 and an S1 destination keep
    the stamp.
  - Injection `synth_scsi_3346_stamped`: 17 cases (every equal case)
    unequal. The Bluespec mirror is discriminated by the lockstep: 3346
    stamped in `PimKl1Pu.bsv` alone gives FAIL twovar, sweep and ipl
    "differs (word 3346)".
- **`setup.FORMS` scsi_init / scsi_where = (None, None)**: no S-stage
  operand. Their nano-code is zero except DFF and EMO2. OURS, and NOT
  discriminated: both routines write MAR1 and MDR1 before reading them.
  Injection `synth_scsi_form_off`: 17 cases STOP (no set-up form).
- **pimf (`scsi.py`)**, model injections:
  - `model_scsi_obj_shift8` (peno in VPIM's PE field): 8 cases. These are
    the peno-not-0 cases where A[x] is not overwritten by an aliased y
    or z.
  - `model_scsi_info_vpim` (VPIM's full firmware's 16000 / 4000 in
    place of PIM/s's 4000h / 1000h): 12 cases.
  - `model_scsi_mailbox_swap` ((10 : 61) and (10 : 63) swapped): 12
    cases.
  - `model_scsi_where_unit0` (PIM/s's {0,0,0,0}): 5 cases.

`--suite` (in `run_tests.sh`) asserts the counts, the OBSERVED lists and
the 7 injections. `tools/inject_rediff.sh` does not run these injections,
as for synth_check.

### FINDINGs against pimm.py (pimm.py untouched, owner decision 4)

pimm.py's `i_scsi_init` returns Obj 1, {0,0,0} and Info {MAX_BUFFER, 8, 4,
0}, all OURS from PIMOS's KL1 stand-in `scsi_blt.kl1`. The held words
give:
- Obj = peno << 16 (0 on PE 0);
- the report variable, unbound;
- Info = {16384, 4096, 1, an unbound variable}.

`ref_scsi.py` uses Info's element 2 (4) as ExtLUN, where the firmware
gives 1. `scsi_where` agrees: pimm.py's [{0,0,0,6}] is the held result
for one PE and for PMPF set. To be decided when pimf replaces pimm.py's
lockstep role (U3 close).

### Left (family D)

- **`scsi_command` 6030** (127 boot calls; a 1239-word static closure).
  It needs a two-cell instruction, the 7-element vector, the command
  records at screcb, and the case table 6000-602f. It is the real board
  boundary, so its records' device side will be OURS.
- `scsi_abort` 612a, `scsi_reset` 6141 and `scsi_bus_reset` 6176 (not
  in the boot census).
- In `scsi_where`: the shift_left words 61ce / 61e0 (meshes with pecy 5
  or more), and a contract for the mesh layout.
- The refills on an empty f4p (3347) and on R1a.
