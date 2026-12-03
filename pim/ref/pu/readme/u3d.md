# `ref/pu/`: U3d: a compiled KL1 program, the held paths, the unwritten cells, past collect_value

Part of `ref/pu/`; the index and the current state per topic are in
[`../README.md`](../README.md). Moved verbatim from the old `ref/pu/README.md`
(base 80154f73) on 2026-11-30; dated sections are history, newest last.

<!-- verbatim: ref/pu/README.md@80154f73 lines 1123-1664 -->
## U3d, first step: a compiled KL1 program to its answer (2026-11-28)

**A program compiled by the held PIMOS compiler runs on the held firmware
to its answer, and the answer is `pimm.py`'s.** The program is a producer
and two consumers of one stream (`u3_goals.STREAM_SOURCE`, 7 lines, OURS):

    :- module pc.
    :- public go/3.
    go(L, A, B) :- c(S, A), c(S, B), g(L, S).
    g([], S) :- S = [].
    g([X|L], S) :- S = [X|S1], g(L, S1).
    c([], R) :- R = [].
    c([X|S], R) :- R = [X|R1], c(S, R1).

It was chosen because it is the smallest program that needs what U3 had
not run: a second goal suspending on a variable another goal already
waits on, and one bind waking two goals. nrev was rejected: its compiled
body is `enqueue_goal append; execute nrev`, and with a newest-first queue
each `append` is picked only after its input is bound, so it never
suspends (seen on `pimm.py`).

**The code is the compiler's, not ours.** PIMOS 3.6's KL1 compiler
(`library/compiler`) ran on `pimm.py` from the prompt checkpoint with
the lines `compile`, `!package work`, `pc`, `!exit`, as R7 / R8 compile.
It answered `Compile Succeeded : pc` and `"work:: pc" Loaded`. The module
`work::pc` has 62 cells. Its cells 15-61, the code of the three
predicates, are pinned as `u3_goals.STREAM_CELLS`, 47 cells with their
disassembly. The descriptor (cells 0-14) is left out: it holds an
absolute pointer.

`ref/pu/u3d_compile.py PROMPT.pkl` makes them again and checks them. It is
out of the suite because it needs the 1.1 GB checkpoint (md5
`75c7b1c62509fdf1d6926b0719f10dc5`); it takes 30 s and 0.97 M `pimm.py`
instructions. It checks the cells are position free: `go([1], A, B)` and
`go([1, 2], A, B)` at two placements give the same answer and the same
counts. Observed: PASS.

The compiler made three choices of its own:

- `g` and `c` compile to the same code;
- `go`'s body enqueues `g(L, S)`, then `c(S, B)`, and executes `c(S, A)`;
- `S` is made by `set_marked_variable`.

**The run** (`u3_goals.py`, third program, `go([1], A, B)` after the
199-word boot):

- **The consumers suspend.** `c(S, A)` suspends on S (`1c70`-`1c81`, as in
  U3's third step). Then `c(S, B)`, dispatched by that suspend, notes S,
  which is now `{HOOKx, record}`, and suspends too. This is new held
  code: `1c66`'s tag case takes `1c73` on the HOOK, and `1c82`-`1c83`
  write the new record's cell 15 := the variable's old hook. `1c86` /
  `1c81` then write S := `{HOOKx, new record}`. So the waiters are a chain
  of goal records linked through cell 15, newest first: the ready
  queue's own link. No new rule was needed for this.
- **The producer binds S and wakes both.** `g([1], S)` runs, and its
  `get_bound_value 1,6` binds S to `[1|S1]` (67 words: `3894` row 5,
  `0cd4`, `0c0a` -> `0c60`, the unifier, then the wake path `4d1a`-`4d1e`
  twice). The two woken records go on R14 in the order `pimm.py` gives:
  the oldest waiter is the head. No new rule was needed for the wake
  order either.
- **To the end.** The producer runs on to its end. Then the two
  consumers run, one after the other, to theirs. The second takes the
  stream the first has re-stamped. Then the boot goal runs.

**Counts** (`STREAM_PINNED`):

- instructions: 68 on `pimm.py`, 64 executed and matched, 4 skipped as
  declared (`guard_to_alt`);
- 407 held microinstructions after the boot;
- 5 picks, 4 compared with `pimm.py`, and the boot goal's;
- 2 suspends, and 1 bind that wakes 2 goals;
- the answer, read out of the firmware's memory by `fw_term`:
  `A = [1], B = [1]`, `pimm.py`'s.

The append2 and suspend runs are unchanged (41 of 41, 22 of 23 + 1),
except their boot residual (R0d -> W1c, below).

**Rules decided in this step** (`pu.py` / `setup.py`; the observed
injection result follows each one, from `--inject`, on the stream run):

| Rule | Label | Decided at | Injection: observed |
|---|---|---|---|
| `pu.RULES['wsel_d_w_em1']`: select d (DSTF, SC1F) with WRBF clear names W(EM1), EM1 10-1f; EM1 under 10, or EM1 used by another field (`pu.em1_other_field`), raises | INFERRED (census) | `3894` (W18 := MDR2, the value; `0c0a` reads W18 back after the call), `3375` (boot: W1c, read into w2 and unused) | `wsel_d_w_off` (R0d again): STOP 24 at `0c0a` (W18 never set); append2 and suspend MOVED (boot residual) |
| `setup.S_CHAIN_ODPF4`: S_CHAIN_ROW's rows (4 \| (SRP false) \| COL << 1) for an ODPF 4 entry reached through pointers on another tag | INFERRED | `get_bound_value` on `{REFx, S}`, S hooked: row 5 (`3894`) | `chain_odpf4_off`: STOP 24 (row UNKNOWN) |
| `setup.S_CHAIN_MATCH`: on the immediate's side, an ODPF 6 operand reached through a chain with an MRB on takes row 1 \| COL << 1 | INFERRED | the resumed consumer's `switch_on_non_list` on `{REFx, S}`, S a list: `3304` (A0 := `{LISTx, cell}`) | `chain_match_off`: FAIL 35 (the entry `3300` -> `3305`-`3309` frees S's cell, which the other consumer still holds) |
| `setup.S_TDAR_ODPF3`: the ODPF 3 start loads TDAR from the TGT, column 7 - TDPF, as S_TDAR | INFERRED | `put_reused_structure` on a shared list: `31ee` -> `31a1`'s case_branch -> `31a4` (the R1a pair list) | `tdar_odpf3_off`: STOP 38 at `31a1` |
| `FORMS['read_variable_without_deref']` = read_variable's (MAR1 := R02) | OURS (`pimm.py`'s reading), support `345a` | `345a` | `rvwd_form_arg`: FAIL 19 |
| `FORMS['wait_atom']` (the register in the opcode's low 5 bits), `S_CONST` MDR2 := the atom | OURS, support `3960` (MDR1 - MDR2) | `3960` | `wait_atom_plus1`: FAIL 31 (R04); `wait_atom_own`: unchanged (the operand is the constant here): NOT discriminated |
| `FORMS['get_nil']` (x) | OURS, support rows `3820`-`382e` | `3820` | `get_nil_form_y`: STOP 32 at `0d22` |
| `u3_goals` boot: W1c STALE | OURS (stand-in, replaces R0d) | `3375` | `w1c_unset`: STOP in the boot at `3375` (all three runs) |

For `wsel_d_w_em1`, the census of image 2 is as follows (scratch, every
word):

- **DSTF-d words with WRBF clear:** 47 of 47 carry EM1 10-1d (34 of them
  admitted by `em1_other_field`).
- **SC1F-d words with WRBF clear:** 151 of 152 carry EM1 10-1f (122
  admitted). The exception is `32d2`, EM1 09.
- **With WRBF set:** all 4 DSTF-d words and all 62 SC1F-d words carry
  EM1 0-f (`wsel_d_em1`).

Two words are executed through the new branch: `3375` and `3894`. Read,
not run: `3888` (row 2's W18 :=) and `0cf8` (W1d, which `3889` writes).

No word now reads R0d on any path run: `4cc0`'s select d is SC2F, the
EM3 immediate. The "47 writers" of R0d that `u2_append` counted are
these DSTF-d words.

**Declarations and checks in `u3_goals.py`** (observed):

- `guard_to_alt` now also skips the next clause's `try_me_else` when its
  alternative is the firmware's R04 (`RETRY_SAME_ALT`; the compiled code
  puts one between the switch and `wait_atom`). `guard_alt_retry_off`:
  FAIL 8.
- `cmp_suspend` takes a variable with waiters already. Cell 15 must be
  the variable's old hook (`chain_link_nil`: FAIL 16). The firmware's
  chain, followed through cell 15, must be `pimm.py`'s hook list with
  each goal once (`waiters_raw`: FAIL 11; it also moves `suspend`, whose
  `pimm.py` hooks X twice).
- `cmp_suspend` also checks the variable through the address renaming,
  and declares a given-back record's cell 0 restamped `{VECT0x, the same
  link}`, as proceed's freed record. `free_undeclared` now FAILs at 11.
- `cmp_wake`: the woken records are walked in `pimm.py`'s W order. The
  third step's loop ran reversed, which is right for one waiter only
  (`wake_loop_reversed`: FAIL 24). The heap is compared through the
  renaming.
- `cmp_set_variable`: `set_marked_variable`'s record cell against
  `pimm.py`'s argv, which pairs the new variable cells (`setvar_form_op`:
  FAIL 1).
- **Declared: `read_indirect`.** U1's `indirect` (`write_variable`'s
  `{REF, new cell}`) met again by a reader of a shared structure. The
  firmware's register is `{REFx, new cell}` and the element is re-stamped
  MRB on in place; `pimm.py` takes the value. `read_indirect_undeclared`:
  FAIL 37. It is carried by copies (`put_value`):
  `read_indirect_carried_off`: FAIL 42.
- **Declared: `mrb`.** U1's declaration, met in `put_reused_structure`
  on a shared list. The firmware takes two new cells and gives x the
  pointer MRB off; `pimm.py` gives it MRB on. The two structures' cells
  are paired one by one. `fresh_mrb_undeclared`: FAIL 38. It is carried
  by copies: `fresh_mrb_carried_off`: FAIL 41.
- `put_reused_structure` always sets sp (`SP_SET_REUSED`): the new cells
  lay where the old sp pointed. `sp_set_reused_off`: FAIL 38 (REMOVED in the U3e fifteenth step: no longer reachable, the check kept).
- `deref_reg` also accepts the end MRB on when the chain had an MRB on
  (`pimm.py`'s deref marks so; `3304`). `deref_reg_marked_off`: FAIL 35.
- The answer: `answer_poke` (the car of A's list 2 after the run): FAIL
  at the answer.

**Provenance.** The pick walks are empty (`STREAM_PICK_RESIDUAL_PINNED`).
What the suspends and the wake read last written by the harness
(`STREAM_RESIDUAL_PINNED`):

- the first suspend reads A01, `go`'s A (the program's input, OURS, as
  the driver's arguments), and `b4`;
- the second suspend reads `b4`;
- the wake reads `b6` and `b7`.

The rest of the program reads (`STREAM_PROG_RESIDUAL_PINNED`):

- R17 and R18 (STALE);
- R19 and R1a, and the seeded cells `f2000000`-`f2000003`, `f3000000` and
  `f3000002` (`check_pu.seed_lists`). R1a is new: the consumers'
  `put_reused_structure` takes pairs from it;
- `b4`, `b6` and `b7`.

The boot residual is now W1c (was R0d) for all three runs.

**Open tension, recorded:**

- `S_CHAIN_MATCH` is applied only when SRP is false. With SRP true,
  `switch_on_non_list` and `wait_nil` free the same cell whether row 0
  (COND false) or row 2 is taken. For `get_nil` (`3828`),
  `get_bound_value` (`3888`) and `get_value` (`38a8`), however, row 2
  first calls `0cf1` / `0cf0`, a walk that frees a pointer cell.
- The stream run takes row 0 through a REFo at `get_nil` (instructions
  32, 49, 66) and at `get_bound_value` (41, 58). `pimm.py` frees nothing,
  so this is NOT discriminated.

**Re-diff of the existing injections** against a clean 3901e926 snapshot:
the outputs of `check_pu.py`, `u2_append.py`
and `u3_goals.py` under the 145 injections that existed, compared by
content (the new stream section cut, R0d -> W1c in the boot residual
normalised): 140 unchanged, 5 changed, each still caught:

- `u2_append em1_29_off`: was STOP 4 at `31a1` (case_branch without a
  set-up), now FAIL 6 at `write_variable` (`S_TDAR_ODPF3` gives `31a1`
  its set-up);
- `u2_append em_imm_off`: the 216d stops now say "select d with EM1 01
  not decided" (was "R0d never set"); the append run stops at 10, `4cc0`
  (EM1 19 then used by another field), where it stopped at 15;
- `u3_goals chain_row_srp`: append2 and suspend unchanged, stream STOP
  24 at `0c74` (row 4 for row 5): no longer WEAK;
- `u3_goals double_hook_undeclared`: the message only ("once per goal");
- `u3_goals with_one_plain`: still FAIL at the boot check; R10 now reads
  `{HOOKo, e000804f}` where it read STALE.

On stream, 49 of the 55 existing `u3_goals` injections move it; 6 leave
it unchanged (`alf_high_signed`, `atom_mrb_undeclared`, `enq_head_mar1`,
`rec_poke`, `reverse_sub_plain`, `shr_by_b`), each already caught on
append2 or suspend, or recorded weak there.

**Not reached** (the program does not need them):

- `execute`'s slit check `4cc5` and the goal switch `4c11`: no event is
  pending on one PE, and the flags are not forced;
- the many-variable suspend (`1d20`-`1d61`, the 4-cell allocator `3334`);
- a woken goal of another priority (`4d1f`-`4d23`);
- `sp_single`: the consumers read a shared stream, met as the declared
  differences above, and `pimm.py` and PimmCore are unchanged.

## U3d, second step: the held paths U3 had not run (2026-11-28)

Three paths that the first step did not reach, each driven by a program
compiled by the held PIMOS 3.6 compiler on `pimm.py`. The sources are
OURS. `u3d_compile.py` re-makes each program's cells, each on a fresh
load of the prompt checkpoint, and checks them; the runs are in
`u3_goals.py`. **None of the three runs to its end.** Each stops,
pinned, at the first word that no held source or decided rule carries
further. No scheduler state is seeded. The stops:

| path | program (`u3_goals`) | held words executed | pinned stop |
|---|---|---|---|
| (a) crr run out in `execute` | `slice`: `go(A) :- b(A), a` x 15 | 15 `enqueue_goal`s (the 5th's refill `4c0b` -> `3380`, 141 words, declared), then `execute` at crr 2: `4cc0`-`4cc2`, `4cc4`, `4cd3`, `4cf4`, `1c2c`-`1c32`, `4cf6`-`4cf7`, `4d02`, `4d00`-`4d01`, `4cd4`, the goal switch `4c11`-`4c12`, `4c25`-`4c2e`, `4c13`-`4c15` (31 words) | cell 33: `4c15` ends with R04 = 33 (`4d00`-`4d01`) and nothing writes that cell or gives it |
| (a) crr run out in `proceed` | `crr_proceed`: `go(A) :- a` x 11`, b(A)` | 3 proceeds that pick; the 4th at crr 1: `216d`-`217d`, `217d`'s JMPF d calls `219b`, `219c` makes 10, and `219e` reads it | `219f`: cell 10 (area 5's Extended Control Registers, constant area) was never written |
| (b) suspend on two variables | `twovar`: `p([], _, A)`, `p(_, [], A)`, `q(X, _)` | the first `wait_atom` notes X (`3978`-`3979` -> `3950` -> `3a38`-`3a3f`); the second notes Y and pushes X onto the suspension stack (`3a3c`, `3a41`-`3a43`, `[10000400] := X`, declared); then `suspend` runs `1c08`-`1c10` and `1c60`-`1c65` (stack not empty), the many-variable path `1d20`-`1d21`, `1d3a` "call 3334", and the allocator `3334`-`3336` | `3343`: cell 1a4 (the size-4 free list, f4p, in the table at 1a0; not the MPQ, which PIMM.PARAM puts at 180; U3d third step: written by start's `3384`) was never written |
| (c) another priority | `prio`: `q(X)@priority(*, 100)` | `put_integer`, then the builtin `calculate_priority_from_minimum` (entry `1dda`): `1dda`-`1de6` (range check, cells 9 and 10 of R13's record, the shoen's range, written by the boot), "call 1d92", `1d92`-`1d93` | `1d94`: CNDF 1, rassy's "cond carry", whose value for that ALU operation no rule gives |

Of the words the brief names, these ran: `4c11` and `3334`, plus
`1d20`-`1d21` and `1d3a` of `1d20`-`1d61`. These did not: `4cc5`,
`1d22`-`1d61` and `4d1f`-`4d23`.

- `4cc5`, execute's slit-check arm, is reached only with slit_check set.
  Seven held words set it (`W1f |= mask` with `set_slit_check`, all EM2
  19). On the paths run, `21a1` sits behind cell 10 (the `crr_proceed`
  stop), and `4d25` sits behind (c), the wake of another priority's goal.
  The flag is not poked.
- `1d22`-`1d61` lie behind cell 1a4.
- `4d1f`-`4d23` lie behind `1d94`: `prio`'s q never runs.

**Answers.** No run reaches `b(A)` or the clause bodies, so none has an
answer to compare. `u3d_compile.py` checks `pimm.py`'s own answers
(slice and crr_proceed: A = ok; twovar and prio: A = x) at two
placements. `twovar` checks that `pimm.py`'s suspend hooks two distinct
variable cells (`TWOVAR_PIMM_HOOKS`). The pinned runs check that the
firmware's writes up to the stop are `pimm.py`'s, or declared.

**(a), what execute's slow path does.** Under the goto reading of JMPF 8
(below), `execute` with crr below 3 (4cc0's EM2 2 taken off, 4cc1's CNDF
3) leaves the fast path. The running goal's record R10 becomes a ready
goal:

- cell 0 is {GOAL, n};
- cells 1..n are A0..An-1, copied by suspend's counted copy `1c2c`;
- cell 12 is {COD, label};
- cell 13 is R0e, checked equal to R12;
- cell 14 is R13;
- cell 15 is the old R14.

R14 becomes {HOOKo, record}, R10 a fresh record off R1b, R16 + 1, and
R15 4cc0's 0 plus 1. Then R04 := {INT, 33}. `cmp_execute_slice` compares
all of this with `pimm.py`'s execute, which runs on in the same goal, as
the requeue of that goal.

The slow path gives no new quota: an OURS proceed tried at cell 33 met
crr 1, and so proceed's own run-out arm. The reload is the work of the
code at 33, as the boot's is (`20a6`, from R05 + b0).

`4cf6`-`4d02` read cell 70, the Console Break Control Table, for the
csbrk flag (`pu.FLAG_CONDS[0x23]`, OURS false). It is the run's one
residual, and its value meets nothing tested.

`1c31` reads W15, left by the last `enqueue_goal`'s `4c01`. `1c32`
overwrites the MAR1 that read makes, unread. A program with no enqueue
before its run-out execute stops at `1c31`: W15 is never written.

**(b), the suspension stack.** The second noting compares R18, the cache,
with the new variable. When they differ it pushes R18 at R17 + 1 and
moves R17 there. That cell is in area 5's suspension stack (A:000400,
PIMM.PARAM's map; SSPB), which `pimm.py` keeps as a Python list. The
write is declared (`declare_susp_push`, OURS), only for exactly that
cell and value.

`1c64` then finds R17 = [b4]: the stack is not empty, so suspend takes
the many-variable path. `1d3a` calls the allocator's size-4 row `3334`:
MAR1 := R05 (4), MDR1 := 1a0, MDR2 := R06 (3). `3335` makes W1d :=
{VECT4o, 1a4}, `3336` makes lc := 3, and MDR1 := [1a4]. The boot's
heap-top routine reads the same table at 1a0 + 4a (cell 1ea, given by
the harness, OURS). The table's size-4 entry has no source.

**(c), the pragma.** The held compiler compiles `@priority(*, 100)` to
`put_integer 3, 100; calculate_priority_from_minimum 3, 3;
enqueue_goal_with_priority 3, @35`. `pimm.py` drops the priority: it has
one ready queue, and its `calculate_priority_from_minimum` has no shoen
(Y = X, OURS). The firmware's builtin reads the shoen's range from the
foster parent's record, cells 9 and 10, held from the boot: {INT,
ffffffff} and {INT, 0}. It scales max - min (shift_right_32m 20) and
calls the step routine `1d92`, which stops at CNDF 1 (carry).

X = 2000 instead takes `1def` (W10 := 8, `1924`), read as the range
check's error exit (310) and not followed.

**New rules.** Each was run under its injection, with the observed
result below.

| rule | label | where executed | injection: observed |
|---|---|---|---|
| `RULES['jmpf8_flag']` = goto (JMPF 8 in a flag word: short goto if cond) | kind HELD-SOURCE (rassy jmpf/9 arm 8); in flag words INFERENCE (fall-through lets crr go negative without bound in an execute chain) | `4cc2` | `jmpf8_fall`: slice MOVED (the fast path runs on; STOP 17 at `219f`) |
| `RULES['jmpf_d_call_ifnot']` (JMPF d: call vlong if not cond) | kind HELD-SOURCE (rassy arm d, vlong, pmi 49 'if not cond'); timing INFERENCE | `217d`, `1ddc` | `jmpf_d_off`: crr_proceed STOP 16 at `217d`, prio STOP at `1ddc` |
| `RULES['sc2_wide_cndf7']` (wide SC2F b with CNDF 7: EM2:EM3) | INFERENCE | `4cf6` | `wide_cndf7_off`: slice STOP 15 at `4cf6` |
| `FLAG_CONDS[0x23]` csbrk | name HELD-SOURCE (rassy cond position 35); meaning INFERENCE; value OURS (false) | `4cf7` | `csbrk_set`: slice STOP 15 at `4d03` (cell 70's value read) |
| shift_left at `4c28` (GSET_SHIFT_WORDS) | INFERENCE | `4c28` | `gset_4c28_off`: slice STOP 15 at `4c28`; the value (W1f = 0) is NOT discriminated |
| shift_left at `219c` | INFERENCE | `219c` | `gset_219c_off`: crr_proceed STOP 16 at `219c` |
| `declare_refill` (the R1b refill `4c0b` -> `3380` checked and declared) | OURS | the 5th `enqueue_goal` | `refill_undeclared`: slice FAIL 4, crr_proceed FAIL 5 |
| `cmp_execute_slice` (the slow path compared as a requeue) | OURS | slice, instruction 15 | caught by the existing injections that move slice (see the re-diff) |
| `u2_append.EXECUTE_CRR` = 8 | OURS (a crr seed) | U2's `execute` | `execute_crr_stale`: STOP 10 at `4cc2` |
| `RULES['jmpf3_s_tdar']` (JMPF 3 takes the S stage's TDAR) | INFERENCE (the 3940 table lands UNDF on the noting `3a38`) | `3979` | `jmpf3_s_tdar_off`: twovar STOP 6 at `3979` |
| `setup.S_TDAR_ODPF4` (ODPF 4 chain rows load TDAR) | INFERENCE | `3978` | `tdar_odpf4_off`: twovar STOP 6 at `3979` |
| `guard_to_alt` with nothing skipped (`ALT_FIRST_SKIP` 0) | OURS (declared difference) | twovar's two `wait_atom`s | `alt_first_skip`: twovar FAIL 6 (R04 {REFo, alt}) |
| `declare_susp_push` (the suspension-stack push) | OURS (declared) | `3a42` | `susp_push_undeclared`: twovar FAIL 8 (heap 10000400) |
| `RULES['sc2_wide_em1']` (a free EM1 in a wide word ignored) | INFERENCE (rows `3331`-`333a`: EM1 3-6 beside the same 1a0) | `3334` | `wide_em1_raise`: twovar STOP 9 at `3334`; `wide_em1_16`: twovar MOVED (reads cell 11a4) |
| `RULES['wrbf_low_r']` (WRBF switches only selects 10-1f) | INFERENCE (rassy's name lists; the `++ rfar` pattern after the static 'W06' writers) | `3335`, `4c12`, `4c27` | `wrbf_low_w`: twovar STOP 9 at `3335` (W06) |
| `JMPF8_GOTO_CNDF` + 3 | kind HELD-SOURCE (arm 8); timing INFERENCE | `1d93` | `jmpf8_cndf3_off`: prio STOP at `1d93` |
| `setup.FORMS` calculate_priority_from_minimum ('x', None) | OURS (nano-code ACF 5, DFF 2 undecided) | `1dda` | `prio_form_off`: prio STOP at the builtin |

**Residuals pinned** (last writer the harness, read on the path):

- slice: cell 70 (program walk);
- crr_proceed: cell 10 (the 4th pick's walk);
- twovar: suspend cells 1a4 and b4; program R17, R18, R19, 1a4, b4,
  f2000000, f2000001;
- prio: none.

The boot residual (W1c, cells 1ea, a0, b6) is unchanged.

**The u2_append seed.** `u2_append`'s `execute` now needs crr, which its
standalone run does not hold. `EXECUTE_CRR = 8` is an OURS seed of R15,
named here because it stands beside the owner's "never seed scheduler
state". Without it, `execute_crr_stale` stops at 10, `4cc2`. U2's pin is
unchanged.

**Re-diff of the existing injections** against a clean 1a4c11ba snapshot.
The outputs of `check_pu.py`, `u2_append.py` and `u3_goals.py` were
compared by content under the 166 injections that existed, with the four
new programs' sections cut. 152 are unchanged. 14 changed, and each is
still caught:

- `u2_append cjump_same`: `execute` now passes, since crr is given; the
  proceed side cases still FAIL.
- `u2_append cnd3_off`: now STOP 10 at `4cc1`, where it passed (stronger).
- `u2_append execute_mdr1`: STOP 10 at `1c31` (W15), where it FAILed on R04.
- `u2_append interrupt_pending`: the same STOP at `22a5`, now reported by
  CNDF 7 (the wide immediate before it is read).
- `u3_goals crr_two`: STOP 8 at `219f`, cell 10 (was `217d`).
- `u3_goals susp_flags_rassy`, `sc2_a_opd`, `sspb_zero`: STOP at `3343`,
  cell 1a4 (were `3331` / `3334`, the wide immediate).
- `u3_goals alf_high_reversed`: STOP at `1c36` reads R05 (was W05).
- `u3_goals interrupt_pending`: suspend now passes `1c18`, whose wide
  immediate is read. It moves twovar only.
- `u3_goals adf2_none`, `sc2_e_off`: FAIL at 16, where they stopped.
- `u3_goals execute_mdr1_stale`: STOP 19 at `4cc2` (stronger).
- `u3_goals wsel_d_off`: `enqueue_goal` passes (R0d by `wrbf_low_r`);
  STOP at 8 in proceed, and stream STOP 6 at `4cc2`.

Of the existing `u3_goals` injections, 25 also move one or more of the
new programs (the re-diff's summary, scratch).

## U3d, third step: the cells the boot never wrote (2026-11-28)

U3d's stops read memory the held boot never wrote. For each cell, this
step looked for a writer, in this order:
1. `start`'s unrun parts;
2. image 2 (a scan for writers, including MAR loads from R05-R07);
3. the held PIMOS sources: PIMM.PARAM and the CSP `pimmcsp`.

Those sources are third-party, so they stay on disk only. Only their
names and numbers are cited.

**Parameters.**
- The boot loads PIMM.PARAM's plain-cell values (`u3_goals.PARAMS`,
  provenance `param`). The cells come from the CSP's
  `csp_system_address_table` and `csp_csbreak_address_table`. The
  encoding comes from `init_reg/3` and `area_address/3`, (A:N) =
  A<<28 | N, so sspb is a0000400 and gseb a000b800. U3's area<<24 is
  withdrawn, but not discriminated (`area_shift_24` changes nothing).
- 13 of the loaded cells are read by some run (observed):
  - 70;
  - aa ab ae af b0-b3 (2070's BET);
  - b4, b6, b7;
  - c0.
- The `(10:N)` values are not loaded. No run reads them, and placing
  them at 1a0 + N is an INFERENCE that has not been reconciled with the
  pseudo CSP's `(10:112)` csbreak entries.
- wpkbb (b8) has no PIMM.PARAM value, so 20a9-20c0 stays unrun.

**`start`, further.** The boot now also runs 2065's refills (610 words),
2070 (the black export table, 3216) and 208e (the GSET clear, 1031), for
4924 held words in all.
- `RULES['ccf_load_over_step']` (INFERENCE; 24 image words load and step
  one MAR): the load wins. The sized lists come out linked, nil-ended
  N-cell records (`sized_check`).
- GSET shift_left is modelled at 2093.
- Still not run: 2063/2064 (`seed_lists`, OURS), 2056-2062 (R0c), 20c2.

| cell | finding |
|---|---|
| 1a4 | f4p, the size-4 free list. Written by `start`'s 3384, which is now run. |
| 70 | PIMM.PARAM mode_control_word 16'0, at 70 per `csp_csbreak_address_table`. Loaded. |
| 10 | Writer found: the cold start's 2038 (203c writes [10] := 318). Run where the harness enters, it stops at 203a, where CCF 1b ("unify_write mar2 mdr2") is not modelled (`ECR_PINNED`). No plain-write reading is taken: the name says a unifying write. 2039 also reads R0c, which nothing gives. |
| 33 | Not found. Searched: image 2 (immediates 33/34, writers of 30-3f), the CSP tables, PIMM.PARAM, the IPL, boot.init (`pimm_patch.com` is not held). |

**Programs.**
- `twovar`: the suspend runs whole (1d20-1d61). It takes two 4-cell
  records off [1a4]:
  - cell 0: {DREF, variable} (VPIM's suspendrecord also DREF-points);
  - cell 1: the next waiter;
  - cell 2: {HOOKo, goal};
  - cell 3: {MHOOK, next}, closing a ring.

  Each variable becomes {MHOOK, its record}. `cmp_suspend` compares this
  as a projection of `pimm.py`'s hooks (OURS). The run picks and matches
  10 instructions, then stops at `collect_value` (no set-up form).
- `slice` (cell 33) and `crr_proceed` (cell 10): the stops are
  unchanged and the residuals are empty.
- `prio`: the stop stays at 1d94. 1d92-1d9c set up the multiply that
  VPIM's `kblt_b_calculate_priority_from_minimum` implies,
  ((max - min) >> 12) * ratio + min. Both readings of CNDF 1 ("cond
  carry") reach 1d9d, the unmodelled multiply loop. Of the image's 357
  CNDF 1 words, only 1d94 runs, so `RULES['cnd1_carry']` stays None.
- PMPF-set run: c0 (wtctu 400) is now given, and crr := min([c0], 17) =
  {INTo, 0x11}. append2 runs 41 of 41.
- check_pu: the last-cell alloc runs R19's refill. "Refill with hp"
  stops at 336a.

| rule / check | label | injection: observed |
|---|---|---|
| `ccf_load_over_step` | INFERENCE | `step_over_load`: boot FAIL, every run |
| shift_left at 2093 | INFERENCE | `gset_2093_off`: boot STOP 2093 |
| PARAMS | HELD-SOURCE | `params_off`: boot STOP 2082; `area_shift_24`: unchanged (not discriminated) |
| 2065 / 2070 / 208e run | held code | `refills_off`: twovar STOP 9 at 3343 |
| MSR projection | OURS | `msr_undeclared`: twovar FAIL 9; `msr_poke` (ring cut): twovar FAIL 9 |
| `cnd1_carry` | HELD-SOURCE name | `cnd1_carry` / `cnd1_borrow`: prio STOP 1d9d (19 / 21 words) |

A slit_check MCF rule was tried and removed: no run executes it.

**Existing injections, re-diffed** against 43bc194d (186 runs):
- 122 are unchanged.
- 46 differ only by twovar's new stop.
- 3 differ only by word counts.
- None lost its catch.
- Now caught: `shr_by_b` (boot STOP 208b) and check_pu `const_em3`.
- Now boot STOPs:
  - `adf2_none`, `adf2_pair` (2095);
  - `gset_ops_off` (2084);
  - `sc2_a_opd` (3374);
  - `wide_em1_16` (2082);
  - `wide_em1_raise` (3382);
  - `wsel_d_off` (3367).
- Other moves:
  - `c_on_true`: past the boot; FAIL 16 / 24.
  - `enq_head_mar1`: FAIL 3.
  - `free_undeclared`, `r16_queue_only`: also twovar FAIL 9.
  - `tgif3_em1`, `write_same_word`: also FAIL in the alloc case.

## U3d, fourth step: past `collect_value` (2026-11-28)

Each path was carried one rule at a time, in the order of the brief.

**(i) `twovar`: 11 of 18 matched, stop `0ae2`.**
- `collect_value x` runs (`3010` -> `303a` -> `30c5`-`30c9` -> `303b`, 8
  words). The operand is a REFo to the hooked Y; the tag cases at `30c5`-`30c8` (EXVAL, HOOK,
  MGHOK) all miss, so the run writes nothing, as `pimm.py`'s no-op. The
  compare checks every register and heap write.
- `get_nil 0` (X = []) binds X (`3830` -> `0cd8` -> `0d32` -> `0c26` ->
  `09fa`). Then it walks the MHOOK ring (`0a05`-`0ab1`): X's record, then
  cell 3 (the next record, Y's), then its DREF to Y, where [Y] = {MHOOK, record}.
- The stop is `0ae2`, on CNDF f, rassy's cndf/7 arm f. That arm compares a
  tag under a mask, and both the mask and the value come from EM1; how
  EM1 packs them is not decoded. Census: 16 words, all with an ALU input.
- `0ae2`'s JMPF 6 jumps whatever the COND. The COND picks what `0af7`
  writes into Y: {UNDF, 0}, or {EUNDFo, 0} through `0ace`. The probes
  `cndf_f_true` and `cndf_f_false` both reach `33a4`. That word reads
  SC1F 5 with WRBF set (W05), which `RULES['wrbf_low_r']` takes as the
  register R05, never written. With WRBF clear (`33a3`) the same select
  is the EM1 immediate; whether `S1_IMM` holds with WRBF set is not
  decided.

| rule | label | injection: observed |
|---|---|---|
| `setup.FORMS['collect_value']` = ('s_tag', 'x') | OURS (support: `3010`/`3018` read opd9 and test REFo; rows 5 and 7 are bare ends) | `collect_value_form_off`: twovar STOP 10 (no set-up form) |
| CNDF d: tag / 5 of the AS1 input == EM1 (`pu.RULES['cndd_tag5']`) | HELD-SOURCE (rassy arm d, @8f2); the operand INFERENCE, as for CNDF 9 | `cndd_off`: STOP 10 at `30c5`; `cndd_exact`: unchanged (the mask is NOT discriminated) |
| `setup.S_COL_ONE_UNBOUND`: COL is false for one pointer to a TGT column 5 row 12 word | INFERENCE (`0d52` -> `0cf8` frees the cell the operand points at; `0d32` frees nothing; row 4 tests the operand for REFo) | `col_one_unbound_off`: STOP 11 at `6c21` (X's cell is freed, so the bind reads the free-list link) |

- Side effect: both of twovar's wait_atoms now take row 4 (`3970`-`3972`,
  one word more each, still matched).
- `tdar_odpf4_off` and `jmpf3_s_tdar_off` now STOP at `3972` (was
  `3979`).
- The rule also settles S_CHAIN_MATCH's open tension for {REFo, UNDF}:
  the entry row is the COL-false reading.

**(ii) cell 10: still pinned (`ECR_PINNED`).**
- CCF 1b ('unify_write mar2 mdr2') is the only unify_write code in image
  2: 20 words, all dumped. Their MAR2 is an S1 immediate (EM1, or EM3)
  naming cells 08-3c (the ECR area), set in the word or the one before,
  except `2a24` (W05). CCF 18-1a, undo and reset_TRB have no words.
- "R0c" at `2039` (and `2057`) is SC2F c. rassy's sc2f/8 arm c (@264d)
  prints it as a hex immediate built from EM1, EM2 and EM3, not as a
  register (HELD-SOURCE that it is an immediate; the bit assembly is not
  decoded, so the model is unchanged). So R0c needs no writer; the gap
  is CCF 1b's rule alone.

**(iii) `prio`: still `1d94`.**
- The probes `prio_loop_carry` / `_borrow` read CNDF 1 one way each.
  Each admits shift_left at `1d9d`/`1da0`/`1da2` and JMPF 8 with CNDF 6.
  Both stop at `1da3` (22 / 24 words), a JMPF 1 multiway whose low-bit
  source is unknown.
- Run: CNDF 1 only chooses whether the factors are swapped (`1d9b`-
  `1d9c`): W15 is 100 (the smaller) under 'carry', 1048575 under
  'borrow'; lc (R03) := 6 at `1d9a`.
- Read, not run (`1d9f`/`1da0` never execute): the loop looks like a
  radix-16 shift-and-add (W15 shifted right and masked with 15, W16
  shifted left by 4), which would give the same product either way, 6
  digits holding both factors here. So this run is not expected to
  decide CNDF 1 by value. 'carry' fits the design (the smaller factor as
  the multiplier), but that reading by use is not adopted.

**(iv) cell 33:** no new lead.

**Re-diff:** all 192 existing injections (check_pu, u2_append,
u3_goals) were re-run against e107947c. No injection lost its catch.
- 89 runs are unchanged.
- 100 u3_goals runs differ only in the twovar section, which now has a
  new pin and stop. Their verdicts are the same.
- Compared per run on the twovar outcome too (stop, fail): beyond the
  new stop, 4 runs change, all still caught: `jmpf3_s_tdar_off` and
  `tdar_odpf4_off` (STOP 6 at `3972`, was `3979`), `c_on_true` (FAIL 6,
  wait_atom's R04, was STOP 10), `f_jump_raise` (STOP 6 at `3971`, was
  `3978`).
- In 3 runs a CNDF d stop moves on, still caught:
  - `ccf_bits` (append2): STOP 8 now at `2267`, was `2250`;
  - u2_append `parent_other` and `jmpf9_cndf_off` (proceed side cases):
    STOP now at `2258`, was `2250`.


<!-- end verbatim -->
