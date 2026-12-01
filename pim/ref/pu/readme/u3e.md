# `ref/pu/`: U3e: the IPL's own stream, ALF 2 decoded

Part of `ref/pu/`; the index and the current state per topic are in
[`../README.md`](../README.md). Moved verbatim from the old `ref/pu/README.md`
(base 80154f73) on 2026-11-30; dated sections are history, newest last.

<!-- verbatim: ref/pu/README.md@80154f73 lines 1836-1941 -->
## U3e, first step: the IPL's own stream (2026-11-30)

`u3e_ipl.py` (in `run_tests.sh`, about 1 s): `ipl_loader:load/4` on the
held `pimos.ipl` list (20 files), the goal made as
`lockstep_link.one` makes it (OURS), run on a fresh `pimm.Machine` to
its first open request (1,173 instructions, 8 goals waiting), then the
same stream through `u3_goals.run` after the held boot. Nothing of the
IPL image or the list is committed. `go_pimos1` (after the link) needs
the 1.1 GB link checkpoint and is not run.

**Pinned: 32 of 1,173 matched, 106 held words, stop in instruction 32**
(`enqueue_goal_external ipl_link_table:link/1`) at `4c52`: **ALF 2**.
Every special operation the pinned runs had run (18 words) is ALF 3;
`4c52`/`4c53` are the first ALF 2 words. Read as ALF 3 they take the
entry-table slot `{INT, 10001}` (count and offset, both 1) whole: lc :=
10002, MAR1 += 10001, off the table (stop `4c56`). The image census
differs too (ALF 2 EM2 mostly 0-7, ALF 3 mostly 8-e, 20, 30). So ALF 2
is undecided and stops (`RULES['alf2_as_alf3']` False; the Bluespec PU
stops too, bit 36). This instance (count = offset = 1) cannot say which
half goes where. Open: ALF 2.

Before it, held: `put_structured_constant` (`31db`-`31dc`), `put_vector_4`
(`3203` -> the size-4 list), `write_*`, `put_list`, `set_*`, two
`enqueue_goal`s, and `enqueue_goal_external`'s cache-field read and
module dereference (`4c0d`-`4c34`, `0e20`-`0e36`, `4d70`-`4d7b`).

| rule / declaration | label | injection: observed |
|---|---|---|
| FORMS `put_structured_constant` ('label_cell': MDR1 := [label]) | OURS (pimm.py the only witness; ODPF 4 / tag 05 not used, NOT discriminated) | `psc_form_label`: FAIL 0 |
| `LABEL_CELL_MAR1` (the fetch leaves MAR1 = label; `31dc` rewrites it MRB on) | INFERENCE (as S_ENTRY's MAR1) | `psc_mar1_off`: FAIL 0 (stale write) |
| FORMS `put_vector_4` (none) | OURS, as put_vector_1/2 | `pv4_form_off`: STOP 1 |
| `FRESH_CELLS`: U1's 'mrb' declared at put_list / put_vector_N, cells paired | OURS (declared) | `fresh_cells_undeclared`: FAIL 1 |
| `declare_sized_pop`: the (10 : N) head moved to the popped record's link | OURS (declared) | `sized_pop_undeclared`: FAIL 1 |
| `SP_SET_FRESH` (put_list / put_vector_N always set sp) | OURS | `sp_set_fresh_off`: FAIL 6 |
| `SET_ONE` (set_atom / set_integer / set_nil compared as argv) | OURS | `set_one_value_only`: FAIL 18 |
| `CARRY_FRESH_MRB` ('mrb' carried in registers and cells, U3d's) | OURS (declared) | `carried_mrb_off`: FAIL 7 |
| `same_carried` ('mrb' carried into set_* argv and enqueue_goal records) | OURS (declared) | `same_carried_off`: FAIL 29 |
| FORMS `enqueue_goal_external` ('label_odsf': ODSF 1 -> MAR1; MDR2 STALE) | INFERENCE (ODSF_MAR's reading) | `ege_label_mar2`: FAIL 32; `ege_form_off`: STOP 32 |
| `JMPF8_GOTO_CNDF` + c | kind HELD-SOURCE (rassy arm 8), timing INFERENCE | `jmpf8_cndfc_off`: STOP 32 at `4c34` |
| `RULES['alf2_as_alf3']` False | INFERENCE (use and census) | `alf2_as_alf3`: STOP 32 at `4c56` |

Routed, not executed: `set_integer`, `put_vector_1/2/3/5/6`. The 106 held
words include 27 of the unmatched instruction 32. Seen, not yet declared (after the stop): `4c33` writes the dereferenced
module `{MOD, ..}` back into the descriptor's module field (label + 1);
pimm.py writes nothing there.

Bluespec lockstep: run `ipl` 17,241 words, stop `4c52` matched; check_pu
(34 PUs) and u2_append (26) replayed too. Coverage 566 -> 596 of 18,343
(ref/pu and the Bluespec PU equal). Sweep: 119 more words stop (ALF 2).

## U3e, second step: ALF 2 decoded (2026-11-30)

**ALF 2 is rassy's `byte_operation`, a one-operand field extract of the
AS1 input** (`RULES['alf2']` 'byte_operation'; HELD-SOURCE for the
names and numbering, INFERRED that the hardware does what rassy prints).
`ptfdump.py pimmutil rassy --list`: `set_up_alf/5` (@d34) takes ALF
(bits 28-27), EM1 and EM2 (bits 9-4) to `alf/7` (@2a05), a switch on
ALF: 0 '+', 1 '-', 3 `special_operation/4` (@3030, ALF 3's table,
`RASSY_ALU`), and 2 five clauses on EM2: 0 and 20 print `tag_to_value`,
10 and 30 `value_to_tag`, every other EM2 goes to `byte_operation/3`
(@2f3c): 1 `/16`, 2 `/24`, 3 `>>16 /16`, 4 `/8`, 5 `>>8 /8`, 6
`>>16 /8`, 7 `>>24 /8`, 8 `prior`, 9-f the same with `s16` / `s24` /
`s8`; 11-1f as 1-f, 2x / 3x wrapped in `mrb_off` / `mrb_on`. Keys 1-7
and 9-f are `ext_ir/2`'s numbering arm for arm (`pu.EXT_IR`, executed
for SC2F 1 at `4c00`, `32f0`). Census (image 2): all 438 ALF 2 words
have AS2F 0 and AS1F XR / MDR1 / MDR2 / MAR1 / MAR2 (one operand, never
a constant form); EM2 only 0-c and 10 (ALF 3: 2-f, 19, 20, 30, 34). No
TM/TR in `docs/` names ALF's values beyond "ALF 0 add, 1 subtract, 2/3
the operation in EM2" (`docs/pim_architecture.md`).

At `4c52`, R03 (lc) := the slot's high half (EM2 3, the count); `4c53`
and `4c59` take s16 of the low half (EM2 9: the offset, then the
entry's code offset 5). The walk finds the entry, and the code address
the firmware forms, `e00025ba`, is the one pimm.py's goal record holds.
Executed: EM2 1-7, 9-f (the result tag AS1's or the TGIF stamp, as for
every ALU word: INFERENCE, rassy prints no tag; NOT discriminated).
Still stopping, named: EM2 0 / 10 `tag_to_value` / `value_to_tag`, 8
`prior`, anything above f or with an AS2 input. The `em2_mrb` row
above is ALF 3's only (ALF 2 never has EM2 20 / 30; rassy would print
them `tag_to_value` / `value_to_tag`). `mekbn.rtl` prints ALF 2 words
by `RASSY_BYTE` (`R03<-(MDR1)>>16/16`).

**Pinned: 32 of 1,173 matched, 130 held words, FAIL in instruction 32**
(`u3e_ipl.IPL_FAIL`): `enqueue_goal_external` now runs to its end (51
words) and its writes differ from pimm.py's: the descriptor's cached
code `{DREF, ..}` (`4c3a`, `e0002753`) and the dereferenced module
(`4c33`, `e0002754`), and a goal record taken from R10's list
(`e000c830` .., `4c0f`-`4c2e`) where pimm.py allocates `e000821a`-`e`
on the heap. Neither is declared yet: that is the next item (open,
`IPL_FAIL`).

| injection | observed |
|---|---|
| `alf2_off` (every ALF 2 word stops, the first step) | STOP 32 at `4c52`, 106 words |
| `alf2_as_alf3` | STOP 32 at `4c56` (ALU input from a read never written), 110 words |
| `alf2_em2_9_high` (EM2 9 the high half) | FAIL 32: code address `e00025b5`, pimm.py's `e00025ba` |
| `alf2_em2_3_low` (EM2 3 the low half) | PASS: NOT discriminated (the slot is `{INT, 10001}`) |
| `alf2_em2_9_byte` (EM2 9 as s8) | PASS: NOT discriminated (values 1 and 5) |

So which half is the count rests on rassy's table alone; no pinned run
has an asymmetric slot. Bluespec PU (`PimKl1Pu.bsv`, the same rule via
`extIr`): lockstep PASS, run `ipl` 17,265 words, no stop (ref's FAIL is
the harness's comparison with pimm.py); sweep 21,119 records and 2,436
stops (was 20,642 / 2,913: 477 fewer stop); coverage 596 -> 609 of
18,343 (equal). Bluespec injections: `alf2_all_stop` caught (ipl `4c52`,
sweep `0126`), `alf2_em2_9_high` caught (ipl `4c59`, sweep `2439`).
<!-- end verbatim -->

## U3e, third step: enqueue_goal_external's writes declared (2026-11-30)

**Pinned: 34 of 1,173 matched, 132 held words, stop in instruction 34**
(`execute_external`: no set-up form in `setup.FORMS`; a harness stop,
the Bluespec PU has none). Instruction 32 (`enqueue_goal_external
ipl_link_table:link/1`) is now compared as `enqueue_goal` is
(`u3_goals.cmp_enqueue_external`), and 33 (`set_value`) matches.

| write | decision | source | check / injection: observed |
|---|---|---|---|
| goal record from R10's list (`e000c830`: cells 0, 12, 14, 15; cell 1 from 31's `set_value`) against pimm.py's heap record `e000821a`-`e` | the U3 declaration, unchanged: the firmware's record is R10, popped off R1b; pimm.py has no goal-record free list and allocates on the heap; the two mapped through `fw2pg` / `pg2fw` | U3 (`u3_goals.py` header, `cmp_enqueue`; held words `4c0f`-`4c15`, `4c25`-`4c2e`) | {GOAL, 1}, the argument, {COD, pimm.py's code}, the old R14, R14 / R10 / R16 as `enqueue_goal`'s; cells 13 / 14 = R12 / R13 (as the slice's requeue, which `4c25`-`4c2e` also build). `ege_generic_compare` (U2.compare, the second step's pin): FAIL 32; `ege_cells_13_14_swapped`: FAIL 32 |
| `4c3a`, descriptor + 0 (`e0002753`), the cache field := `{DREF, e00025ba}` | DECLARED, checked: the value must be `{DREF, pimm.py's code address}`. pimm.py looks up at every call and writes nothing (OURS, kept: its traces are every run's oracle) | PRINTED for Multi-PSI/V2: TM-662 p. 2 sec. 2.3 ("キャッシュフィールド": the called predicate's code address stored directly, cached at the first call so later calls are fast, cleared at GC; `docs/nonlocal/lit/trtm/tm0662.pdf`, page image read). HELD-SOURCE for PIM/m: `4c38` stamps DREF, `4c3a` writes, CCF 12 `write mar1 mdr2` (rassy, `pu.CCF_RASSY`; the rtl's `?` on bit 59 is the printer's old caveat) | `ege_cache_undeclared`: FAIL 32 (heap e0002753); `ege_cache_cod` (want COD): FAIL 32; `alf2_em2_9_high`: FAIL 32, now also on the cache value |
| `4c33`, descriptor + 1 (`e0002754`), the module field := `{MOD, e0002599}` | DECLARED, checked: the value must be pimm.py's dereference of the field as it was (`{REFx, e0004774}` -> `{MOD, e0002599}`). pimm.py writes nothing (OURS) | HELD-SOURCE only: `4c31` reads the field, `4d70` dereferences, `4c33` writes it back (CCF 12). TM-662 p. 2 says only that the field holds "the pointer to the called module" (呼び出し先モジュールへのポインタ), which `{MOD, ..}` still is: INFERENCE, a shortened chain to the same module | `ege_module_undeclared`: FAIL 32 (heap e0002754); `ege_module_raw` (want the field unchanged): FAIL 32 |

Still open, named: **R15 (crr) is STALE after instruction 32.** `4c0e`
`R15 <- MDR2 - YR` reads what the S stage leaves in MDR2, which the
`label_odsf` form does not decide (STALE). By `execute`'s reading
(`setup.EXECUTE_MDR1_EMO1`: the S stage loads R(10 | EMO1), EMO1 5 =
crr) it would be crr - 1, as `enqueue_goal`'s `4c02` and `execute`'s
`4cc0`; NOT adopted, since nothing reads R15 before the stop and no run
would discriminate it. The next item is `execute_external`'s set-up form
(the same operand type, `assembler/klb_opr.kl1` `p(c8_c16_ext)`).

Old injections re-observed: `alf2_em2_3_low` and `alf2_em2_9_byte` still
PASS (NOT discriminated: the run reaches the same stop in 34); every
other u3e injection's first FAIL / STOP is in the same instruction as
before (`ege_label_mar2` FAIL 32 now names the cache and module fields).
Bluespec lockstep: run `ipl` 17,267 words (was 17,265), 152 pokes (147),
no stop; PASS, 15 runs. Coverage unchanged (609 of 18,343).

## U3e, fourth step: execute_external, crr, and on to wait_integer (2026-11-30)

**Pinned: 44 of 1,173 matched, 222 held words, FAIL in instruction 44**
(`wait_integer 3, 16`; IPL_FAIL, printed as `diff ... (as pinned)`).
Was 34 / 132, stop in 34 (`execute_external`, no set-up form).

| instr. | what | decision | source | injection: observed |
|---|---|---|---|---|
| 34 `execute_external` | set-up: the label's address in MAR1 (ODSF 3, `setup.LABEL_ODSF_MAR`), MDR2 STALE (`4cdd` loads it from R15 first) | INFERENCE | HELD: `4cdc` is `4c0d`'s word without the YR load ([MAR1++], W15 := MAR1, call `4c2f`) | `eex_form_off` STOP 34; `eex_label_mar2` FAIL 34 |
| 34 | compare (`u3_goals.cmp_execute_external`): generic compare + next pc ({COD, pimm.py's code} in R04, `4cdd`), the descriptor's cache and module writes declared and checked as 32's (`declare_descriptor`); the slow path `4ce2` (crr run out) a loud FAIL, not met | the third step's declarations, reused | TM-662 p. 2 sec. 2.3 (cache, PRINTED); held `4c31`/`4d70`/`4c33` (module) | `eex_generic_compare` FAIL 34 (heap e0002759, e000275a); `alf2_em2_9_byte` now FAIL 34 (code e000436d) |
| after 32 | **R15 (crr) := crr - 1**: the S stage loads R(10 \| EMO1) = R15 into MDR2 for `enqueue_goal_external` (ODSF 1, EMO1 5; `setup.LABEL_ODSF_MDR2_EMO1`), so `4c0e` R15 := MDR2 - 1 counts one per goal enqueued, as `enqueue_goal`'s held `4c01`-`4c02` do (R15 read directly; observed 1000000 -> ffffff -> fffffe, then 32's fffffd) | INFERENCE (as `execute`'s EXECUTE_MDR1_EMO1) | PRINTED for the mechanism only: thesis (PSI-III) printed p.128, sec. 3.3.3.4 (page image read): S-stage set-up source (4), the control / scratch-pad register file WR, "not operands as such, set up to use the pipeline's parallelism" (deallocate's E and B for an immediate comparison in E). Which WR entry EMO1 names: not printed | `ege_mdr2_stale` STOP 34 at `4ce1` (crr STALE, tested). The VALUE is NOT discriminated: crr is near 2^24 (the held quota), any known value takes `4ce1`'s end |
| 34 | `4cde` R15 := crr - 2 (EM2 2), `4ce0`-`4ce1` the run-out test, the end | held words under the decided ALU rules | | |
| 39 `switch_on_non_list`, 40 `switch_on_non_atom`, 41 `wait` | an operand of another tag held directly with its MRB ON ({STRGx, ..} in A0): row 4 \| 1 (`setup.S_DIRECT_MRB_ROW`): SRP false (the word reached counted, as `chain_reports`), COL false | INFERENCE: S_CHAIN_ROW's code for a chain of no pointers | thesis printed p.138 Fig. 3-23 (SRP, COL) | `direct_mrb_row_off` STOP 39; `direct_mrb_row4` NOT discriminated (PASS: rows 4/5 both compute the label, `3310`/`3314`, `32f2`/`32f6`; `wait`'s `38d0` and `38d4`->`38ef` both end with x := MDR1) |
| 40, 41 | set-up forms `switch_on_non_atom x` (entry `32e2`, switch_on_non_list's nano-code, immediate ATOMo) and `wait x` (`38c0`, wait_nil's nano-code, immediate INTo): `('s_tag', 'x')` | OURS (pimm.py's operand) | rows interleave `switch_on_non_integer`'s / `wait_value`'s (two words apart) | `sona_form_off` STOP 40; `wait_form_off` STOP 41 |
| 41 | TDPF 1's TDAR column (first met: `38d4`'s case branch) | S_TDAR's 7 - TDPF, unchanged | | `ipl_tdar_tdpf1_col7` NOT discriminated (PASS: lands on `38e3`, x := MDR1, end); `ipl_tdar_col_tdpf` FAIL 39, `ipl_tdar_col6` STOP 39 at `244e` |
| 43 `string 0, 2, 3` | set-up `('x', None)`: MDR1 := A[x] (DFF 3, ODPF 2, no tag immediate; entry `3ad7` as it is, `b_string` at `3adb`) | OURS; dereference first or not NOT discriminated (A0 held directly) | `3ad7`-`3ad8` read [A[x]], the descriptor, as pimm.py's `string()` | `string_form_off` STOP 43 |
| 43 | `shift_left` at `3ae3` (z := 1 << size code = 8) and `3ae7` (3 words << 2 = 12; `3ae8` length := 12 - 1 unused = 11) | INFERENCE (rassy's name, as `4d3d`), `pu.GSET_SHIFT_WORDS` | descriptor {25, 0b000003}; A3 {INT, 8}, A2 {INT, 11} equal pimm.py's | `string_shl_off` STOP 43 at `3ae3` |
| 44 `wait_integer 3, 16` | set-up `('s_tag', 'x')`, MDR2 := c16 (`setup.S_CONST`) | OURS (wait_atom's reading) | `39a0`-`39a3` are `3960`-`3963` but for the operand field (opd9 = x) | `wait_integer_form_off` STOP 44; `wait_integer_const_own` NOT discriminated (8 against 16 fails either way); since the fifth step FAIL 47 (the passing `wait_integer 3, 8`) |

**The pinned FAIL (instruction 44), named, not decided.** Both sides
fail the guard (A3 = 8, the constant 16): `39a0` MDR1 - MDR2, `39a1`'s
CNDF 7 EM1 0 (alf_zero) false, so `3985` does not end, and `3986`-`3987`
make R04 := R11 + 1 = {REFo, e00044b3} (AS1F 3 / AS2F 1: XR + EM2 1,
rassy's `as1f_and_as2f`, HELD). pimm.py goes to the alternative itself,
e00044b2, the next clause's `try_me_else` (whose label, 17591, R11
should then take); the firmware lands one cell past it. The noting exit
(`3a33`, `guard_to_alt`) makes R04 := R11 exactly. Whether the fail exit
really skips the alternative's `try_me_else`, or R11 / R04 mean
something else there (an A-stage pc offset, a REFo-tagged R04), no held
source here decides: the stop.

Old injections re-observed: every u3e injection's first FAIL / STOP is
where it was, except `alf2_em2_9_byte` (now FAIL 34: execute_external's
walk meets a slot offset of 165, so EM2 9 as a byte is caught);
`alf2_em2_3_low` still PASS (NOT discriminated).

## U3e, fifth step: the end word's R04, and on to display_console (2026-11-30)

**Pinned: 56 of 1,173 matched, 288 held words, STOP in instruction 56**
(`display_console 0`: no set-up form, a harness stop). Was 44 / 222,
the FAIL in 44 (`wait_integer 3, 16`).

**The FAIL in 44 decided: a representation, not a difference
(`u2_append.END_WORD_R04`, INFERENCE, HELD static support).** An R04
written by the instruction's END word itself (the word whose flow is
end) holds the next instruction's address + 1, which is the value the A
stage gives R04 while that instruction is in E (`A_STAGE_R04`, pc + 1).
An R04 written by an earlier word is the address itself (execute
`4cc2` -> `4cc3`, the switch label `2461` -> `241d`, the noting exit
`3a33` -> `3a40`: all run and matched before). So `3987`'s R04 :=
R11 + 1 is R11, `try_me_else`'s label, e00044b2, the alternative
pimm.py goes to; the firmware then runs that `try_me_else` (45, R11 :=
17591), as pimm.py does. Support, image 2 (`asm/mekbn.py --rtl`): of the
54 end words that write R04, the two-cell instructions' exits make R04
:= R04 + 2 (pc + 3) where pimm.py's next instruction is pc + 2:
`set_constant` `3181`, `put_constant` `31cc`, `get_constant`
`3861`/`3865`/`386a`/`386e`, `wait_constant` `39c3`/`39c6`, and the
floating-point routines `36d0`..`37eb`; `code` (two cells too, `3aca`)
adds 1 at `3acb`, not an end word, and lands on pc + 2 itself. All the
guards' fail exits are XR := R11, then R04 := XR + 1 in the end word
(`3967`, `3983`, `3987`, `398b`, `39a7`, `39ce`, `391a`, `3ada`, ...).
Read as "skip the alternative's first word" instead, they would leave
R11 at the label they skipped, and a second failure would come back to
the same clause. The mechanism (why an end word's write is
pc-relative) is not printed in the sources read. No pinned run before
this step ran an end word that writes R04 (checked on the `-v` traces
of `u3_goals.py`, `u2_append.py`, `u3e_ipl.py`). The tag is the
source's: {REFo, ..} from R11 at a fail exit (216a's stamp, as
`guard_to_alt` takes it), compared by address.

Both halves are run: the R11 half at 44, the two-cell half by a side
case (`u3e_ipl.end_word_case`: the held `put_constant` `31ca`-`31cc`
from its decode entry, R04 = pc + 1 given, only R04 compared; the
operand's set-up, a two-word instruction's second cell, is not decided,
so MDR1 / R02 are given (OURS) and A[x] is not compared). The Bluespec
PU runs it in lockstep as its own run, `ipl_end_word`.

| instr. | what | decision | source | injection: observed |
|---|---|---|---|---|
| 44 `wait_integer 3, 16` | the fail exit `3986`-`3987`: next instruction = R04 - 1 = e00044b2 | INFERENCE (`END_WORD_R04` 1) | held words above | `end_word_r04_off`: FAIL 44 (the old pin) and the side case FAILs (R04 503, pimm.py 502); `end_word_r04_2`: FAIL 44 and the side case FAILs; `end_word_r04_all` (every R04 write read so): FAIL 34 (execute_external's R04, written before its end word) |
| 45-49 | the alternative clause: `try_me_else` @17591, `string 0,2,3`, `wait_integer 3, 8` (passes: `39a0`, `39a1`, `3985`), `get_value 1,0`, `proceed` (pick 1) | existing rules | | |
| 50-55 | `display_console_0/1`'s first clause: `try_me_else`, `switch_on_non_list`, `switch_on_non_atom`, `wait`, `string`, `wait_integer 2, 8` | existing rules, and below | | |
| 51 `switch_on_non_list` on {REFo, cell}, the cell {STRGx, ..} | S_CHAIN_ROW row 5 (`3314`; SRP false, COL false), then `2442` A0 := MDR1, the word the S stage read, whole: {STRGx, e0002c97}, where pimm.py keeps the REFo. Declared as a third form of `deref_reg` (`u3_goals.DEREF_REG_STORED`): the word reached with its own MRB on, through references with theirs off, kept as stored (pimm.py's own dereference result); the MRB-off form stays for the constants (`2440` re-stamps them) | OURS (a projection) | held `2442` | `deref_reg_stored_off`: FAIL 51 (reg 0: firmware wrote 0f:e0002c97, pimm.py no write) |
| 56 `display_console 0` | **STOP**: no set-up form. Nano-code ACF 5, DFF 0, ODPF 0, ODSF 1, EMO2 3: nothing names the operand's place. Probes, not adopted: MDR1 := A[x] stops inside the routine at `0ecf` (ALU input from a read of memory never written), nothing at `0f1f` (JMPF 1 EM 7fff, special form UNKNOWN) | not decided | | |

Lockstep: `ipl` (17423, 0, None, 259), was (17357, 0, None, 204);
`ipl_end_word` (3, 0, None, 0), new. Coverage 635 -> 643 (both sides).

## U3e, sixth step: display_console's console request, and on to put_marked_value (2026-12-01)

**Pinned: 164 of 1,173 matched, 630 held words, STOP in instruction 164**
(`put_marked_value 2, 1`: no set-up form, a harness stop). Was 56 / 288,
the STOP in 56 (`display_console 0`).

**display_console's operand (`setup.FORMS` `('x', 'x_val')`, INFERENCE).**
MDR1 := A[x] and MAR1 := A[x]'s value. The routine reads the operand in
both places: `0e99`-`0e9c` test MDR1's tag (VECTo, the vector family,
STRGo) and the string arm `0ec2` reads `[MAR1++]`, the descriptor.
`put_console` and `halt` carry the same nano-code (ACF 5, DFF 0, ODPF 0,
ODSF 1, EMO2 3); `put_console` reads the same two places (`0ed8`,
`0ee4`), `halt` MDR1 (`0ef1`). PRINTED for the mechanism only: TM-862
(ICCD'90; no text layer, OCR) printed p.4 / PDF p.6, the A stage
"calculates the operand address by adding two of" an operand field, the
program counter, "An/Xn specified by an operand field"; printed p.6 /
PDF p.8, the S stage selects operands from, among others, "the operand
fetched by the R stage and its address" and "An/Xn specified by an
operand field". KL1-B (`kl1_encoding.md`: `23:7F`, `r`) and pimm.py
(`deref(reg[x])`) name only the register. Discriminated: with MAR1 so,
`0ecf`-`0ed6` (with `0ed5`'s shift_left, as string's `3ae7`) give MDR2 =
{INTo, 11}, the length pimm.py's `string()` gives for the descriptor
{25, 0b000003}. Dereference first or not: NOT discriminated (A0 holds
the string directly).

**The console request (HELD-SOURCE names and the CSP's reader; two
INFERENCEs, discriminated together).** PMPF is reset (the cold start), so
the string arm goes `0ec4`-`0ec8` -> `0f1f`, the tail shared by all five
console routines, with YR = the request code. The tail is not jumps:
- rassy (`pimmutil##rassy` `special_jump/8` @30e8) keys a JMPF 1 word on
  EM3 and prints key f as `load_jr`: the S9 words (EM 7fff) load the
  jump register. rassy's `special_registers/3` (@2d40) names DSTF / SC1F e
  by EM1: 10 jr, 18-1b wcs0-wcs3, 1e mcr, 1f msr (and 1c/1d gevc, 20 bpr,
  ...), so `0f21`, `0f31`-`0f33` write wcs0-wcs2 and `0f2a` / `0f2e` mcr,
  not R0e (the old reading, still applied outside these words).
- The CSP: `pimmcsp##csp_halt_interrupt` `register_halt/2` (@42f) reads the
  WCS word at 7ff8 and keys `register_halt/3` (@44a) on its low byte. The
  nine codes the console routines put in YR before the tail (`0e9f` a4,
  `0eac`/`0eb9` a8, `0ec7` ac, `0ede` b4, `0ee9` b8, `0efa` 80, `0f04` b0,
  `0f12` a0, read through pu's own immediate decoding) are all keys, each
  in the routine of its name: a4 `display_console_word` (reads 7ff9), a8
  `display_console_vector`, aa `display_console_mutable_vector`, ac
  `display_console` (reads 7ff9, 7ffa, then main memory), b0
  `get_console` and a0 `read_console` (put the answer at 7ff9), b4 / b8
  `put_console`, 80 (halt).
- INFERENCE `S9_LOAD_JR`: JR := 7ff8 | CNDF & 7 (`0f1f` 8, `0f22` 9,
  `0f25` a), and the word goes on to upc + 1.
- INFERENCE `SPECIAL_DST_PREV_ALU`: a special register written through
  DSTF e takes the PREVIOUS word's ALU result (every such write follows a
  word whose only work is an ALU read: `0f20`, `0f30`, `0f3e`; the other
  S9 sites `3483`/`3484`, `4d05`/`4d06` have the same shape). Read so,
  the code word's wcs0 is ac, and for MDR1 / MDR2 wcs0 the low half,
  wcs1 the high half (`0f31`'s shift_right 16), wcs2 the tag (`0f32`'s
  `tag_to_value`, modelled at that word only: the value := the AS1
  input's tag); mcr := 100 (`0f3d`'s YR) asks for the service.
- The compare (`u3_goals.cmp_console`, OURS projection; pimm.py's `C` /
  `S` lines now kept in the step's lines): code ac, 7ff9 = {REFo,
  e0002c98} (the string + 1, its words equal pimm.py's S lines), 7ffa =
  {INTo, 11}, one mcr write. Matched. Not modelled: the WCS word's
  assembly from the pieces (OURS: value = wcs1 << 16 | wcs0, tag wcs2),
  the halt, the CSP's service (its display clauses write nothing the PE
  reads), the reply path (`0f35`, SC1F e reads: raises). Other S9 words
  still raise; all of it is word-scoped (`pu.S9_LOAD_JR_WORDS`,
  `SPECIAL_DST_WORDS`, `TAG_TO_VALUE_WORDS`).

| instr. | what | decision | source | injection: observed |
|---|---|---|---|---|
| 56 `display_console 0` | set-up MDR1 := A[x], MAR1 := its value | INFERENCE | above | `dc_form_off` STOP 56 (no set-up form); `dc_mar1_off` STOP 56 at `0ecf` |
| 56 | `0ed5` shift_left (`GSET_SHIFT_WORDS`) | INFERENCE (as `3ae7`) | MDR2 = {INTo, 11} | `dc_shl_off` STOP 56 at `0ed5` |
| 56 | S9 load_jr; special registers from the previous ALU result; `0f32` tag_to_value | HELD names, INFERENCE values | rassy, pimmcsp | `s9_off` STOP 56 at `0f1f`; `special_dst_r0e` FAIL 56 (no request: 0 mcr writes, code and 7ff9/7ffa missing); `special_dst_same_alu` FAIL 56 (code 0, 7ff9 (0, 6e000), 7ffa (0, 0)); `ttv_off` STOP 56 at `0f32` |
| 57-64 | collect_value, proceed (pick 2), set_value, set_variable, enqueue_goal, put_integer, execute_external, try_me_else | existing rules | | |
| 65 `switch_on_non_integer` | set-up `('s_tag', 'x')` | OURS (switch_on_non_atom's nano-code but the immediate INTo; rows interleave, `32e0`/`32e2`) | | `soni_form_off` STOP 65 |
| 67, 77 `less_than`; 159 `not_less_than` | set-up `'s_odpf3_xy'`: MDR1 / MDR2 := A[x] / A[y] dereferenced (pu_smt's operands, INFERRED there), start + 4 unless both are INTo (ODPF 3, `ODPF3_SHIFT`), and the S stage's COND := that test (as the S-stage tag test of `s_tag`; `3a48`'s JMPF e to the fail exit `3a4d` is taken on COND false) | INFERENCE | `3a48`-`3a4e`, `3a50`-`3a56` | `lt_form_off` STOP 67; `nlt_form_off` STOP 159; `lt_cond_false` FAIL 67 (R04 06:e0003218, the fail exit); `lt_cond_none` (COND as left) FAIL 159; `lt_tested_x` (x alone tested) NOT discriminated (PASS) |
| 79 `b_shift_left` (and its loop to 158) | set-up `('x', None)`, MDR1 := A[x] (`2980` loads MDR2 := A[y] itself); the other ODPF 2 row (x not INTo) raises; `2983` shift_left (`GSET_SHIFT_WORDS`) | OURS / INFERENCE | pimm.py's results 2, 4, 8, ... | `bsl_form_off` STOP 79; `bsl_shl_off` STOP 79 at `2983` |
| 79 | `2981` CNDF 1 (rassy 'cond carry') after count - 32: carry = a >= b unsigned (the Am29332's no-borrow), word-scoped (`pu.CND1_WORDS`, `RULES['cnd1_scoped']`); `2982` goes to the exception exit `29c3` on COND | INFERENCE, DISCRIMINATED (1 - 32: carry false, the result; borrow true, the exception) | | `cnd1_2981_borrow` STOP 79 at `1927` (the exception path); `cnd1_2981_off` STOP 79 at `2981`. `1d94` (prio) stays the open stop |
| 164 `put_marked_value 2, 1` | **STOP**: no set-up form. Nano-code ACF 4, DFF 0, ODPF 0, TDPF 2, immediate REFo; the held entry `3278` pops R19 (MAR2, R19 := {VECT0x, MAR1}) and reads `[MAR1]`, where pimm.py only marks y (REFo e000822c) and copies it. Probes, not adopted: MDR1 := A[y] FAIL 164 (A1, A2 10:f2000007); with MAR1 := its value STOP at `3279` (a cell never written); `('s_tag', 'y')` STOP (row for INTo, TDPF 2, unknown) | not decided | | |

Lockstep: `ipl` (17765, 0, None, 718), was (17423, 0, None, 259); the
sweep (21128, 2427, '7fff', 45414), 7 fewer stops (`0f1f`, `0f22`,
`0f25`, `0f32`, `0ed5`, `2983`, `2981`), was (21121, 2434). The Bluespec
PU mirrors the word-scoped rules (`bsv/PimKl1Pu.bsv`: load_jr as next,
no RF write at the special words, tag_to_value at `0f32`, the two shift
words, CNDF 1 at `2981`); the special registers' values are ref/pu's
only (the harness reads them). Coverage 643 -> 698 (both sides).

`tools/inject_rediff.sh 2eb566f1`: 249 re-run, 0 lost, 17 added (16
caught; `lt_tested_x` not), 1 gained: `direct_mrb_row4` now STOPs in 57
(`collect_value`, `30b9` CNDF 1, condition not known), because row 4's
path reaches an undecided word the run now gets to; that is a stop on an
unmodelled field, not a value difference, so S_DIRECT_MRB_ROW stays NOT
discriminated from row 4.

Limits of the console compare: a special-register write whose previous
word had no known ALU result does not raise; it records STALE (so the
lockstep sweep, where such words run in isolation, agrees with the
Bluespec PU, which drops special-register values), and only
`cmp_console` catches it, as a FAIL on wcs0-wcs2. mcr's value (100) is
NOT compared, only the number of mcr writes (one). `0f32`'s
tag_to_value result is ref/pu's only, like the other special-register
values. `console_undeclared` (the compare off): NOT caught (PASS), as
expected; the compare is the discriminating check. No Bluespec-only
injection was run for the mirror; the lockstep compares it word for word
(the sweep's 7 fewer stops are the mirrored words).
