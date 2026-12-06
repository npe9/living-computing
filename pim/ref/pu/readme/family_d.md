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

## F3 family (D), second milestone (2026-12-06, SYNTHETIC)

`scsi_command` 6030, `scsi_abort` 612a, `scsi_reset` 6141 and
`scsi_bus_reset` 6176, plus `scsi_where`'s mesh words and the Obj tag.
Everything here is SYNTHETIC and MODEL-STARTED, as above.

**Result** (`synth_scsi.py --suite`): 6 kinds, 77 cases. 24 equal (all on
the first milestone's kinds and the abort / reset / bus-reset arms pimf
models), 37 class-equal, 5 class-unequal (the FINDINGs below), 11 not
modelled. 437 distinct held words (96 on scsi_init / scsi_where; 341 new,
293 of them in 6000-66ff), plus 6342's 220-word pool init.

| kind | cases | equal | class-equal | held words |
|---|---|---|---|---|
| scsi_init | 15 | 14 | - | 42 |
| scsi_where | 15 | 5 | - | 66 |
| scsi_command | 32 | 0 | 28 | 240 |
| scsi_abort | 5 | 2 | 3 | 53 |
| scsi_reset | 6 | 2 | 4 | 42 |
| scsi_bus_reset | 4 | 1 | 2 | 42 |

"Class-equal" means pimf does not model the arm (it raises `Unreached`
naming VPIM's class: accepted, exception illegal, exception range,
suspend), and the held words leave by the same class. The held class is
read from the trace (`held_class`): 1924 entered means an exception, with
code W10 (1 or 2 is illegal, 8 is range; INFERENCE from VPIM's
`_ILLEGAL_INPUT_EXCP` / `_RANGE_OVERFLOW_EXCP`, consistent on every case);
4d70-4d8f means a suspension; 6073 means the command record was made.

### The trap table and the jump table (rassy, HELD-SOURCE form)

- **6c06 is `cancel`, then `call 6c34`.** 6c00-6c0e are the pipeline
  cancel plus a call into 6c30-6c3e. **6c34** is `wait` and SC1F mcr,
  then a call to 6c7d. 6c7d-6c96 dump the registers to the console
  processor (`exec_misc_write`; 6c81 `set_misc_command mdr1`). **6c35**
  sets MDR1 := 2 (class 2) and goes to 6c40, which tests MDR1 (load_jr
  6cf2), writes wcs2 := 1E (6c41), and at 6c43 does `set_misc_command
  (mdr1)`. So 6c06 is the class-2 micro-trap to the console processor: a
  halt with a report, not a device call.
- **The jump table.** 60b7 / 60b9 / 60bb / 60bd / 60bf are `base(goto(jr),
  6000 / 6010 / 6018 / 6020 / 6028)`. JR comes from the words with DSTF
  jr that take the previous word's ALU result (6604, 6601, 65ff, 660b,
  660d, 6610), after the state helpers 65f5 / 6605 / 660e return a code
  0-7. Rows 1-3 go to 6126 (three calls of 6660, then 6129 calls 6c06).
  665f is `cond(lc_one) goto 6C06`, unconditional per rassy, so rows
  600b, 600c, 601a and 6023 also trap. The first milestone's "21 of 48
  rows" was counted from mekbn's printer and is superseded by this list.
  The accepted cases here reach 60b7 with the pool's fresh record and STOP
  later, at 60c7 (`cond(GMI)`, CNDF 7 EM1 1c, a flag pu does not model).
- 6660 is a bare `return`. The four consecutive calls to it (scsi_init
  6155-6158, bus_reset 6193-6196 / 619a-619d, 6126) read as stubbed
  device hooks (INFERENCE).

### cmdrecn / screcb: the link, from the held words

- **6342 builds the pools** (reached from start's 2053 -> 2062 `goto 6323`
  -> 632b / 6337; the u3 boot does not run 2056-2062). 633c-6341 clear
  (10 : 50)-(10 : 63) to {ATOM, 0}. 6343-6349 read the plain cells d2,
  d3, d4 and d5 into W17, W14, W15 and W16 (6343 is image 2's only word
  with S2 immediate d2). Then three lists are built up from W14: (10 : 5e)
  holds W15 records of 8 words, (10 : 5f) W16 records of 430h, and
  (10 : 5d) W17 records of 1030h.
- The CSP's `csp_system_address_table` (HELD-SOURCE) names d2 **cmdrecn**
  and d3 **screcb**. PIMM.PARAM's SCSI section (PRINTED) gives
  `(cmdrecn, 16'5)` and `(screcb, (10 : 16'15C00))`.
- Run on the held words with d4 = d5 = {INT, 0} (OURS: neither source
  names d4 / d5), it takes 220 words. (10 : 5d) := {VECTo, a0015c00},
  with 5 records 1030h apart; (10 : 5e) and (10 : 5f) stay empty; (10 : 25)
  := a001acf0, the pool's end. Pinned (`POOL_PIN`).
- `scsi_command`'s 6073 -> 61f4 pops (10 : 5d) (61f4 YR := 5D; 61f7 and
  61fa try 5F and 5E), and **the accepted case writes its command record
  at a0015c00 = screcb**. So `scsi_command` uses PIMM.PARAM's cmdrecn /
  screcb pool: HELD (the microcode run). d4 / d5 are OURS, and the start
  path that runs 6342 is INFERENCE. 1030h = a 1000h buffer (scsi_init's
  Info 1000h) + 30h of header (INFERENCE).
- **The device side is not established.** No `exec_misc` / `set_misc`
  word appears in 6000-66bf, 4d10-4d9f, 4e90-4ebf, 3340-335f or 7b30-7b6f
  (rassy, all read). The only misc words outside the 6c7d trap dump are
  0367-036c (a `set_misc_command` + `exec_misc_write` loop) whose caller
  is not found. 035a, which 637d calls, goes to 7b31, a memory loop. Who
  consumes the records at screcb (the CSP, by the parameter area?) is
  unproven.
- **The accepted record** (case 0, OBSERVED, held only; `RECORD`):
  a0015c00-01 ATOM 0, ATOM 0; c02 INT 5; c03 39:e0004780; c04-06 three
  0a: hooks (e0004f58 / 68 / 78); c07 the data string; c09 the unit;
  c0c 6; c13 2; c14 0ch; c17-18 the CDB bytes. The 7-element vector is
  freed (f3p := e0400100, f7p := e0400103).

### Decisions (word-scoped, inert in pu.py; synth_scsi's FAMD2_* fills them)

| decision | words | label | injection | OBSERVED |
|---|---|---|---|---|
| CND1 (the previous word's COND) | 603b 6040 6057 6071 6147 614c 617c 618f | INFERENCE | `synth_scsi_d2_cnd1_off` | 34 cases, command / reset / bus_reset |
| shift_left (CDB byte packing) | 60fb 6101 | INFERENCE | `synth_scsi_d2_cdb_shl_off` | 23 cases, command |
| ALF 3 EM2 2x / 3x = [mrb_off / mrb_on, op] (new `pu.ALU_EM2_MRB_OP_WORDS`) | 6051 | INFERENCE (rassy's field names) | `synth_scsi_d2_mrb_op_off` | 20 cases, command |
| DSTF jr := the previous word's ALU result | 65ff 6601 6604 660b 660d 6610 | INFERENCE | `synth_scsi_d2_jr_off` | 12 cases, command |
| multiway goto base \| JR | 60b7 60b9 60bb 60bd 60bf | HELD-SOURCE form (rassy) | `synth_scsi_d2_multiway_off` | 12 cases, command |
| pull WRBF | 614f | INFERENCE | `synth_scsi_d2_pull_off` | 2 cases, reset |
| shift_left (mesh) | 61ce 61d6 61d7 61e0 | INFERENCE | `synth_scsi_where_shl_off` | 2 cases, where |
| FORMS (None, None) for the four kinds | - | OURS | `synth_scsi_d2_form_off` | 47 cases, the four kinds |
| the pool from 6342, d4 = d5 = INT 0 | 6342 | OURS (d4 / d5) | `synth_scsi_pool_empty` (cmdrecn 0) | 12 cases, command (STOP 6206) |

pimf model injections (`ref/pimf/scsi.py`):

| injection | what | OBSERVED |
|---|---|---|
| `model_scsi_obj_int_tag` | Obj tagged INT, not (10 : 0)'s tag | 2 cases, init (the ATOM / INTx peno cases) |
| `model_scsi_cmd_no_cdb_check` | the CDB length check (5 / 9 / 11) dropped | 2 cases, command |
| `model_scsi_no_r03` | R03 (the operand position, 1 / 2 / 3) not set | 4 cases, abort / reset |
| `model_scsi_reset_w4_low` | NewSCSI's register from cell 2's low byte | 2 cases, reset |

The first milestone's seven are re-pinned: there are more cases, and an
injection now counts a case as changed when its result, detail (the STOP)
or held list changes. Under the old compare the jr / multiway / pool
injections changed nothing, because the accepted class is fixed at 6073.
New counts: `synth_scsi_shl_off` 15, `_3346_stamped` 27, `_form_off` 30,
`model_scsi_obj_shift8` 10, `_info_vpim` 14, `_mailbox_swap` 14,
`_where_unit0` 5.

### The model (`ref/pimf/scsi.py`, from VPIM's contracts)

- `scsi_command`: `command_class` is VPIM's `i_ScsiCommandExceptionCheck`
  (klb_body_blt_io.psl.c 401-700). The length limit is 4000h (INFERENCE:
  the PIM/s value; the full VPIM has 16000). Every arm then raises
  `Unreached` with its class; nothing past the class is modelled.
- `scsi_abort`: SCSI and ID integers, NewSCSI := SCSI, R03 := 2.
- `scsi_reset`: unit 0..7 and LUN 0..2047. NewSCSI's register is cell 2's
  top byte; R03 := 3; R04 := next and npc := pc + 2 (6150-6151).
- `scsi_bus_reset`: VPIM's checks. Only {peno, 0, 0, 6} is modelled (no
  state change; R03 := 1).
- These cover only a machine with no command pending: the pool's empty
  queues. The abort search (62cc / 62d5 / 62de over (10 : 54 / 56 / 58))
  finds nothing.

### FINDINGs against VPIM (held words vs VPIM; pimf follows VPIM)

Pinned in `FINDINGS`:
- **DataPos is never checked alone.** The firmware accepts DataPos 16 and
  17 on a 16-byte string with Length 0 (cases 25, 28, 29). VPIM 647-656:
  DataPos >= the length (DataPos not 0) is range overflow.
- **Length + DataPos is checked for every Direction.** With Direction 0,
  Length 16 and DataPos 4 the firmware gives code 8 (case 31). VPIM skips
  the check for Direction 0 (657, "revised by f-takei 91.6.24"). The
  firmware may predate that revision (INFERENCE).
- **scsi_bus_reset's Node other than this PE's (10 : 0) is code 8**
  (range; case 3). VPIM 2581-2586 gives illegal input when Node is not
  `D_CL_Number`. The firmware compares with peno at 617a-617c.
- The length limit is 4000h, not 16000 (6051-6053), consistent with the
  first milestone's Info 4000h.
- The Obj tag (item 4): scsi_init's Obj keeps (10 : 0)'s own tag. With
  peno ATOM 3 or INTx 1, both are equal (615b-615d move the cell whole
  before the shift).

### scsi_where's mesh words and the refills

With 61ce / 61d6 / 61d7 / 61e0 as shift_left, 1 x 8 gives [(4,0,0,6),
(0,0,0,6)] (it was a STOP at 61e0), and 16 x 16 now STOPs at 3347 (it was
61ce). 3347 is the sized refill's `select d` with WRBF clear and EM1 1d,
still undecoded. The R1a-empty case runs (one entry, pimf `Unreached`).
The f4p-empty case STOPs at 3345 as before.

### Left (family D)

- `scsi_command` past 60c7: the GMI condition (CNDF 7 EM1 1c), 60c9's
  calls 6380 / 630b / 6311, the queues, and what the device does with
  the record at screcb.
- The refill words 3345 / 3347 (f4p empty, 16 x 16).
- Busy-machine arms: abort / reset with commands pending, and bus reset
  on other PE / Port / ID values. Contract for the mesh layout.
- The suspension arms (STOP 4d82 / 6117 in the suspend code; pimf
  `Unreached`).
- Re-run at a boot shape: `scsi_command` first meets the boot at
  195,120,797.
