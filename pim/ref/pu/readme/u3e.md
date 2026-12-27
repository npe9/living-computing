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
| `SP_SET_FRESH` (put_list / put_vector_N always set sp) | OURS | `sp_set_fresh_off`: FAIL 6 (REMOVED in the fifteenth step: no longer reachable) |
| `SET_ONE` (set_atom / set_integer / set_nil compared as argv) | OURS | `set_one_value_only`: FAIL 18 |
| `CARRY_FRESH_MRB` ('mrb' carried in registers and cells, U3d's) | OURS (declared) | `carried_mrb_off`: FAIL 7 |
| `same_carried` ('mrb' carried into set_* argv and enqueue_goal records) | OURS (declared) | `same_carried_off`: SUPERSEDED (F1 close: no marked reused list left to carry; was FAIL 29) |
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

## U3e, seventh step: put_marked_value's other row, and on to new_vector (2026-12-01)

**Pinned: 165 of 1,173 matched, 640 held words, STOP in instruction 165**
(`new_vector 2, 4` at `1e7e`: ALU input from a read of memory never
written). Was 164 / 630, the STOP in 164 (`put_marked_value 2, 1`: no
set-up form).

**Correction to the sixth step's row 164.** `3278` does not pop R19: it
pushes the cell at MAR1 onto the one-cell free list (XR, MDR2 := the old
head, R19 := {VECT0x, MAR1}; `3279` links it, `[MAR1] := MDR2`) and reads
the cell. `3278`-`327a` are a REFo chain walk: `3279`'s CNDF 9 tests the
word read for REFo (EM1 06, AS1 MDR1) and `327a` branches back to `3278`
on it. Only an operand with the immediate's tag (REFo) can enter there,
so the earlier probes (MDR1 := A[y] with or without MAR1, on A1 =
{INTo, 400}) entered the wrong row.

**The other row (`setup.ODPF0_OTHER_ROW`, INFERENCE, discriminated).**
put_marked_value's nano-code is ACF 4, DFF 0, ODPF 0, OS1F 0, ODSF 0,
TDPF 2, EMO2 6 (the tag immediate REFo). Read: an ODPF 0 entry with a tag
immediate starts at the entry for the immediate's tag and at entry | 4
for the others; there MDR1 := A[y] (no dereference, DFF 0) and TDAR :=
the TGT byte of A[y]'s tag, column 7 - TDPF = 5 (`S_TDAR`'s set-up). HELD
static support: all three ODPF 0 entries with an immediate have a second
start at entry + 4 (`put_marked_value` `327c`, `write_marked_value`
`323c`: each re-stamps MDR1 and case-branches on TDAR; `mark_element`
`30a9` (LISTo) indexes the list, `30ad` the others). `327c` is A[x],
MAR1 := mrb_on(MDR1) and the JMPF 2 case_branch to `3280` | TDAR, the
column-5 table the second step read: REFo 0 / REFx 1 follow the pointer
(`3280`/`3281`, then `327d` re-sets TDAR from the word read, `327e`
case-branches again), the constants 2 (`3282`: A[x] := mrb_off, end),
INTx .. VECT0x 4-7 (`3284`-`3287`: A[y] := mrb_off, then `3282`), UNDF
(`3292`: both {REFx, cell}). That is pimm.py's put_marked_value ("the MRB
of the destination is always set", TR-248 sec. 6) as "dereference, then
mark". Run at 164: A1 = {INTo, 400} (163's wait left the end of its chain
there, the declared `deref_reg`), so `327c`, `3282`, `3283`: A2 = A1 =
{INTo, 400}. The REFo row (`3278`, which needs MAR1 := A[y]'s value) and
REFx (entry or entry | 4: whole tag or MRB ignored, NOT decided) raise
`SStageUnknown`: not run.

**The carried `deref_reg` (`u3_goals.declare_marked_carried`, OURS
projection).** pimm.py keeps A1 = {REFo, e000822c} (its cell holds
{INT, 400}), marks it and copies it: R 1 = R 2 = {REFx, e000822c}. The
firmware holds the constant. A register `declare_deref_reg` declared is
kept in `u3_goals.CARRIED` until pimm.py writes it; put_marked_value from
such a register drops `reg i: firmware V, pimm.py W` for i = x, y when V
is the end of W's chain in pimm.py's memory (a constant, MRB off), and x
joins CARRIED. In pimm.py, A2 goes to 165 (new_vector's size, which
pimm.py dereferences) and is overwritten at 166; A1 at 170.

**165 `new_vector 2, 4` (set-up `(None, None)`, OURS, with support).**
GMI 22:d3, entry `1e7a`, nano-code ACF 0, DFF 2, ODPF 0, EMO2 7. `1e7a`
calls `0d87`, which loads MDR1 and MAR1 from opd9 (A[x]) itself, as the
`*_extended` entries' call does; DFF 2's dereference is not used on this
path (A2 held directly). `1e7b`-`1e7d` test MDR1 for INTo (the JMPF e to
`1f2d`, the exception, not taken), make MAR1 := a0000000 + EM2 2a, the
parameter cell **(10 : 42)**, and read it; `1e7e` subtracts the size and
`1e7f` takes the exception (YR 8) unless the carry. **The STOP**: (10 : 42)
was never written. No held source names it: `csp_system_address_table`'s
61 `(10 : N)` terms (decimal, in order) skip 37-44; PIMM.PARAM has no
such line; csp_sys_init's computed `kl1_heap_limit` goes to
`pseudo_memory`'s `write_kl1_heap_limit/3` -> `set_area_limit_execution/7`
(an area limit, not a `(10 : N)` cell; HELD-SOURCE, `asm/ptfdump.py
pimmcsp`). No other image-2 word reads base + 2a. Its value (a vector
size limit, by the exception it guards) is genuinely undecided; any value
given would be OURS.

| instr. | what | decision | source | injection: observed |
|---|---|---|---|---|
| 164 `put_marked_value 2, 1` | ODPF 0 other row: start entry \| 4, MDR1 := A[y], TDAR column 5 | INFERENCE | `327c`, `323c`, `30ad`; the `3280` table | `pmv_form_off` STOP 164 (no set-up form); `pmv_row_entry` STOP 164 at `3278` (MAR1 STALE); `pmv_tdar_off` STOP 164 at `327c` (JMPF 2 without a set-up); `pmv_tdar_col6`, `pmv_tdar_col7` STOP 164 at `327d` (INTo is byte 0 there: the REF row reads [400], never written) |
| 164 | the carried deref_reg (A1 / A2 the constant, pimm.py's REFx) | OURS projection | pimm.py's memory | `pmv_carried_undeclared` FAIL 164 (reg 1, reg 2: firmware 00:00000400, pimm.py 07:e000822c) |
| 165 `new_vector 2, 4` | no set-up (`0d87` reads A[x]) | OURS | `0d87` | `nv_form_off` STOP 165 (no set-up form) |
| 165 | **STOP** `1e7e`: (10 : 42) never written | not decided | | |

No pu.py rule changed: the set-up is the harness's (`setup.py`), given to
the Bluespec PU as pokes, and the JMPF 2 case_branch on the S stage's
TDAR is already mirrored (`2447`). Lockstep: `ipl` (17775, 1, '1e7e',
725), was (17765, 0, None, 718): the run's first PU stop, matched by the
Bluespec PU. Coverage 698 -> 708 (both sides).

## U3e, eighth step: new_vector's size limit, and the instruction to its end (2026-12-01)

**Pinned: 165 of 1,173 matched, 1,715 held words, FAIL in instruction 165**
(`new_vector 2, 4`: 2,056 heap differences, the vector's layout; pinned as
`IPL_FAIL`, by count and digest). Was 165 / 640, STOP in 165 at `1e7e`
((10 : 42) never written).

**What 1e7b-1e7f decide.** `1e7d` reads (10 : 42) (a0000000 + EM2 2a,
formed at `1e7c`) and takes the exception exit `1f2d` with YR 1 when the
size is not INTo. `1e7e` is [(10 : 42)] - size with CNDF 1; `1f2d` ->
`1f2e` (W10 := YR) -> `1920` is the exception path, which `1e7f`'s JMPF e
('goto long if not cond') takes with YR 8 on no carry: limit < size,
unsigned, so a negative size fails there too (there is no separate sign
test). A size limit, as VPIM's `kblt_b_new_vector` (ANALOGY, `vpim.tar.Z`
`src/interpreter/klb_body_blt_struct.psl.c` 194-210): a size below 0 or
above `D_AvailableHeapSize` raises RANGE_OVERFLOW, a non-INT size
ILLEGAL_INPUT; `D_AvailableHeapSize` is "the heap's usable words, one
side" (`src/basics/bsc_heap_page.psl.c` 310-328: (memory - heap base) / 2).

**Searched, no source for the value.** `csp_system_address_table` skips
37-44; PIMM.PARAM has no such line (`kl1_heap_limit` 16'800 is the PSI
process area's, through `pseudo_memory` `write_kl1_heap_limit/3` ->
`set_area_limit_execution/7`); no image-2 word but `1e7c` forms a0000000 +
25 .. 2c (scan of every SC2F b `EM 1a0` word and the two after it).
pimm.py's `i_new_vector` has no limit; its two new_vector calls in the
1,173 are both of 1024.

| instr. | what | decision | source | injection: observed |
|---|---|---|---|---|
| 165 | (10 : 42) := 800000 (`u3e_ipl.VECTOR_LIMIT`, written through `u3_goals.PARAM_OURS` by this run only) | meaning INFERENCE (the exception it guards; VPIM ANALOGY); value OURS (half of the PE's 16 M words, `M92` p. 426: VPIM's formula with all local memory heap) | `1e7b`-`1e7f`; VPIM | `nv_limit_off` STOP 165 at `1e7e` (never written); `nv_limit_small` (3ff) STOP 165 at `6c81` (the exception path, CCF 0e). Only "at least 400" is discriminated |
| 165 | `1e7e` CNDF 1 = carry (a >= b), `pu.CND1_WORDS` | INFERENCE (2981's reading) | rassy 'cond carry' | `nv_cnd1_off` STOP 165 at `1e7e`; `nv_cnd1_borrow` STOP 165 at `6c81`. Carry with limit >= size and borrow with limit < size are not told apart by this run; 2981 decided carry |
| 165 | `1ee8` / `1ef7` W1f shift_left (the slit-check cause register test, as `4c28`) | INFERENCE | `4c28` | `nv_shl_off` STOP 165 at `1ee8`. W1f is 0: NOT discriminated |
| 165 | `1ef5` JMPF 8 on CNDF b: 'goto short if cond' on `1ef4`'s `cond interrupt` (false, OURS) | INFERENCE (as CNDF 2 / 3 / c) | rassy jmpf/9 arm 8 | `jmpf8_cndfb_off` STOP 165 at `1ef5`. NOT discriminated |
| 165 | the CNDF of the JMPF 1 words `1ef6` / `1ef8` forms a condition (`pu.J1_CNDF_WORDS`): CNDF 7 EM1 0d, lc_zero | INFERENCE, word-scoped (made global, the boot stops: JMPF 1 words with CNDF values pu has no rule for) | rassy `special_jump/8` (@30ec) is keyed on EM3 (the sixth step's load_jr); its arms 2/3/6/7 take pool slots cc-cf, `[eop or return, [if, cond]]` and `[.., [if, [not, cond]]]` (resolved: slot = cell + c16, `kl0.read_pool`), and none marks `cndf_used` | `j1_cndf_off` STOP 165 at `1ef5`: micro step limit (the loop tests `1ef7`'s W1f sign forever) |
| 165 | **FAIL**: the vector's layout | not decided | | |

**The run of 165 (1,082 held words).** `1e80` calls `1ee8`: size > 49
(`1ee9`-`1eea`), so a block at R1f; `1eeb` W18 := size - 1; `1eec` lc :=
size >> 10 (shift_right_32m by 1); the page loop `1eef`-`1ef8` (`1ef0`:
'-- lc', 'goto 1eef if not cond'; the subroutine `1ef4`-`1ef8` checks the
interrupt flag, W18's tag and W1f, and forms lc_zero at `1ef6` / `1ef8`)
writes a page mark at the body and at body + 400, two passes for 1024
words (the second mark lies past the body: the pass count is NOT
discriminated); `1e81` -> `1f0e` fills the body with {INTo, 0}; `1e84` ->
`3331` pops a three-cell header off f3p ((10 : 3)); `1e85`-`1e88` write it
{INTo, 10} (`1e85` MDR1 := SC2F e, R0e), 400, 400, and A4 := {VECTo,
header}. pimm.py's vector is contiguous at hp: {VDESC, body}, 400, 400,
then the 1024 cells. Every one of the 2,056 differences is that layout
(the f3p pop, the header, the body and the page mark, against pimm.py's
cells). No declaration maps them: pimm.py's layout is its own, and the
header's first word ({INTo, 10} where pimm.py has {VDESC, body}) is named
by no source. The next step is that mapping, or a source for the header.

The Bluespec PU mirrors the five rules (`cndfFree` now takes the upc; the
CND1, shift_left and JMPF 8 lists): lockstep `ipl` (18850, 0, None, 725),
was (17775, 1, '1e7e', 725), every word matched; sweep (21142, 2413,
'7fff', 45461), 14 fewer stops; coverage 708 -> 747 (both sides).
put_marked_value's REFo row `3278` is not reached (the run ends in 165).

## U3e, ninth step: the vector's header and layout, and on to merge (2026-12-01)

**Pinned: 167 of 1,173 matched, 1,753 held words, FAIL in instruction 167**
(`merge 3, 3`: 20 differences, the merger's representation; pinned as
`IPL_FAIL` by count and digest). Was 165 / 1,715, FAIL in 165
(`new_vector`: 2,056 differences, the vector's layout).

**Correction to the eighth step: the header word was pu.py's misreading.**
`1e85` is SC2F e, WRBF clear, EM2 19. pu.py read select e as R0e, which
held the boot's `202e` constant {INTo, 10}: the eighth step's "header word
{INTo, 10} named by no source". rassy's `sc2f/8` arm e (`@2675`-`2794`,
`asm/ptfdump.py pimmutil rassy --list`) is a 32-way switch on EM2 (each
clause tests r0 = e and r3 = EM2; `set_up_sc2f/3` passes SC2F, WRBF, EM1,
EM2, EM3) naming cgp .. hp for EM2 0-f and wr10 .. wr1e, pstr for 10-1f;
each marks em2_not_free, none tests WRBF (HELD-SOURCE). The census of
image 2 splits exactly on WRBF: the 16 SC2F e words with an S2
destination and WRBF set all carry EM2 0-f (the U3 third step's
R(10 | EM2), `sc2_e_em2`), the 40 with WRBF clear all carry EM2 10-1f, none
em2_busy. So `pu.RULES['sc2_e_w_em2']`: SC2F e with WRBF clear reads
W(EM2) (INFERENCE, as select d's W(EM1)). At `1e85` that is W19 =
{VDESC, body}, which `1e83` set from `1ef2`'s W1c.

**The header is the linker's.** With W19 the firmware's header is {VDESC,
body}, {INTo, n}, {INTo, n}: what `library/kbn/kbnheap.kl1` 116-124
(`pimos.tar.Z`, the linker's heap writer, HELD-SOURCE) writes for a vector
of 7 or more, `{VDESCTag,Addr1},{IntTag,Len},{IntTag,Len}` with
`Vect = {VectTag,Addr0}`. Addr1 = Addr0 + 3 there is the writer's choice;
pimm.py's `vnew` copies it, and its `vbase` / `vsize` read the body
address and the size through the header, as the firmware's code must.
The firmware takes the header off the size-3 list (10 : 3) and the body
from R1f: a layout, not a different term.

| instr. | what | decision | source | injection: observed |
|---|---|---|---|---|
| 165 | SC2F e, WRBF clear = W(EM2), EM2 10-1f (`pu.RULES['sc2_e_w_em2']`) | names HELD-SOURCE; WRBF picks the half INFERENCE (census 40 / 40, 16 / 16) | rassy `sc2f/8` arm e | `sc2_e_w_off` FAIL 165 (header `e000c870` {INTo, 10}: the eighth step's lines) |
| 165 | **vector_layout** (`u3_goals.DECLARE_NEW_VECTOR`, `pair_new_vector`): when A[y] is {VECTo, h} on both sides and both headers' first words are VDESC, the 3 header cells pair by position and the n body cells (pimm.py's n) pair by position from the address each header names, BEFORE the generic compare, which then checks both sizes, every element and A[y]; the first word {VDESC, b} is taken as equal when b pairs with pimm.py's (VDESC is no pointer tag of `check_pu.Rename`). new_vector only; a failed guard or an already-paired cell pairs nothing | OURS projection (the header HELD-SOURCE, kbnheap.kl1) | `1e85`-`1e88`, `1ef2`; pimm.py `vnew` / `vbase` | `nv_layout_undeclared` FAIL 165 (the unpaired writes); `nv_body_poke` (element 5 := {INTo, 1}) FAIL 165 (heap `e000823b`); `nv_size1_poke`, `nv_size2_poke` (3ff) FAIL 165 (heap `e0008234` / `e0008235`); `nv_header_poke` (body address + 1) FAIL 165 (`e000cbb8` unpaired, pimm.py's last element against the mark) |
| 165 | the header off (10 : 3): `declare_sized_pop` on y (`NV_SIZED_POP`) | OURS (the sized_pop declaration) | `3331`-`3346` | `nv_pop_undeclared` FAIL 165 (heap `a0000003`) |
| 165 | the cell past the body, b + n = R1f after (`e000cfb8` := {02, 400}, the page loop's last mark), `DECLARE_NV_TOP` | OURS (a write to the free area past the allocation pointer); what reads it UNDECIDED | `1eef` | `nv_top_undeclared` FAIL 165 (heap `e000cfb8`); `nv_stray_poke` (a write at b + n + 1) FAIL 165 |
| 166 `put_variable 2, 3` | a cell declare_col_free put back on R19 ends its pairing (`UNPAIR_FREED`) | OURS projection (follows from col_free; `FREED` had no reader) | `31d4`-`31d8` | `freed_pairing_kept` FAIL 166 (reg 2 / 3 and the cell) |
| 166 | the R lines' new cells pair before the heap compare (`REG_PAIR_FIRST` = {put_variable}) | OURS (the harness's compare order) | `u2_append.compare` | `pv_pair_first_off` FAIL 166 (heap `f2000006`, `e0008636`) |
| 167 `merge 3, 3` | no set-up (`3e5f` reads A[x] itself) | OURS, with support | `3e54`-`3e5f` | `merge_form_off` STOP 167 (no set-up form) |
| 167 | SC2F 4-7, WRBF clear = A[op / x / y / z] (`pu.RULES['sc2_opd_4_7']`) | names HELD-SOURCE (rassy `sc2f/8` keys 4-7, pool slots a3-aa by WRBF: `@ r0`, `@ r1a0`, `@ r1`, `@ r1a1`, `@ r2`, `@ r1b0`, `@ r3`, `@ r1b1`; `kl0.read_pool`, slot k = pool k - 13); A[field] INFERENCE (dstf/5's selects 8-b carry the same names, read as `opd_fields`) | `3e5f` | `sc2_opd_off` STOP 167 at `3e5f` (read of R05). x against y NOT discriminated (x = y = 3) |
| 167 | **FAIL**: the merger | not decided | | |

**166.** `put_variable 2, 3` pops R19 (`31d4`-`31d8`): the cell is
`f2000006`, which 163's `wait` gave back to R19 (declare_col_free). Its
pairing with pimm.py's `e000822c` (A1's old chain cell) outlived the free,
so pimm.py's new cell `e0008636` was compared against the wrong one. With
the pairing ended at the free and the registers' new cells paired first,
the cell ({UNDF, 0}) and A2 = A3 = {REFo, cell} match.

**167, the merger (not decided).** `merge 3, 3` (GMI 22:f0, entry `3e54`;
nano-code ACF 0, DFF 2, ODPF 0, EMO2 0f) walks the code back from R04 to
the predicate's header (`3e54`-`3e59`: W10 the predicate, W11 the offset
43), takes a 5-cell record off (10 : 5) and a cell off R19, writes the
cell {MGHOK, record}, A3 := {REFo, cell}, and the record: A[x] (the output
`f2000006`), {goal, 1}, {FPREC, R13}, {MOD, e00031f4}, {INTo, 3f}; R16 + 1.
VPIM's merger record (ANALOGY, `vpim.tar.Z`
`src/structures/str_merger_record.psl.c` 73-84) has the same fields: ref
count / goal type, output stream, FP record, module pointer, offset in
module (then processor id, priority, attribute; size 8). pimm.py's merger
is its own (OURS, its `i_merge` comment: "HERE a merger input is a GOAL
waiting on the input stream"): a 3-cell record {output}{count}{input
variable} and a suspended `$merge_in` goal hooked on the variable, whose
later steps are pimm.py instructions the firmware never runs. All 20
differences are that representation (the record and the hook cell:
firmware {MGHOK, record} at `f2000007`, pimm.py {HOOKo, goal} at
`e0008639`). A declaration would have to map pimm.py's `merge_in` steps
onto the firmware's unify-time merger (VPIM `f_reduce_merger_unify`):
not made here.

**Other runs.** No other pinned ref/pu run executes an SC2F e WRBF-clear
or SC2F 4-7 word (u2_append, u3_goals, check_pu unchanged). Under
`nv_limit_small` / `nv_cnd1_borrow` the exception path now stops at `19c0`
(SC2F e EM2 12: W12, never set), was `6c81`.

The Bluespec PU mirrors both rules (`phase1`'s S2 bus: W(EM2), and
A[field] from the IR, stop bits 29 / 26 / 22): lockstep `ipl` (18888, 0,
None, 730), was (18850, 0, None, 725), every word matched; sweep
unchanged (21142, 2413, '7fff', 45461: the 51 words read the new
registers in both); coverage 747 -> 771 (both sides).

## U3e, tenth step: the merger record, and on to switch_on_non_list (2026-12-01)

**Pinned: 176 of 1,173 matched, 1,792 held words, FAIL in instruction 176**
(`switch_on_non_list 0`: 1 difference; `IPL_FAIL` by count and digest).
Was 167 / 1,753, FAIL in 167 (`merge 3, 3`: 20 differences, the merger).

**The merger record, from sources (not VPIM).** The firmware's record at
`merge` (3e54-3e7x) is R = {output, {GOAL, n}, {FPREC, R13}, {MOD, m},
{INTo, pc - m}}, five cells off (10 : 5), and the input cell off R19 holds
{MGHOK, R}. The order output-then-count is TR-466's (Inamura et al.,
Multi-PSI/V2; Fig. 2 "Representation of merger process", printed p. 4,
`docs/nonlocal/lit/trtm/tr0466.pdf` PDF p. 5: MHV -> MR {pointer to the
output VAR; N}, page image read) and PDSS's (`pdss.tar.Z`
`emulator/cell.h` 138-146 `merger_record` {output, count, priority, parent,
pcode, input, next}; `emulator/blt_system.c` 242-259 `blt_b_merge`: count
= 1, parent, pcode = current_predicate, `number_of_children++` at 258), not
VPIM's / TM-1044's (`str_merger_record.psl.c` 73-84, TM-1044 s7:899-927:
the count first, GOAL black). The PIM/m firmware keeps no priority,
processor or attribute word (five cells, not eight). TR-466 is Multi-PSI/V2's
and PDSS is ICOT's emulator: for PIM/m they corroborate by lineage; the
firmware's own writes are the authority. PDSS's `pcode` is a predicate and
it makes the output variable itself, so it backs the order and the child
count, not words 3-4.

| word | firmware | label | source | checked against |
|---|---|---|---|---|
| input cell | {MGHOK (28), R} | HELD-SOURCE (tag name) | PIMOS `src/debugger/inspector/tagtbl.kl1:56`; TM-1044 s7:928-932 (MHV cell) | the guard of `pair_merger` |
| 0 | A[x], the output ({REFo, f2000006}) | the firmware's write; order PRINTED for Multi-PSI/V2 (TR-466 Fig. 2) and HELD-SOURCE for PDSS (`output`), lineage corroboration for PIM/m | as above | pimm.py's rec + 0 (paired, generic compare) |
| 1 | {GOAL (3c), 1}, the input count | the firmware's write; PRINTED for Multi-PSI/V2 (N), HELD-SOURCE for PDSS (`count = 1`); the tag GOAL as the goal record's word 0 (u3_goals GOAL; TM-1044 s12: GOAL in a merger record's first slot, black there) | | pimm.py's rec + 1 {INT, 1}, the value |
| 2 | {FPREC, R13}, the foster parent | HELD-SOURCE (PDSS `parent`), TM-1044 s7:907-908 | | R13 after the instruction |
| 3 | {MOD, e00031f4} | value checked; ROLE INFERENCE: the {Mod, Offs} pair of PIMOS's merger exceptions' Info vector (HELD-SOURCE for the Info vector, not the record: `kernel/builtin/excpt_tbl.kl1:54,63`, illegal_merger_input {Pe,Mod,Offs,..}, merger_deadlock {Pe,Type,Mod,Offs,..}), whose get_builtin_name (excpt_tbl.kl1:497-503, read) takes module_element(Mod, Offset - 1) for a module address < 0 | | pimm.py's module walk (builtin_exception's, `u3_goals.code_module`) |
| 4 | {INTo, 3f} = pc - m, the merge instruction's offset | value checked; role INFERENCE as word 3 (module_element(Mod, Offs - 1) is then the merge instruction itself) | | e0003233 - e00031f4 = 3f |
| R16 | + 1 | INFERENCE, with HELD-SOURCE support (PDSS `number_of_children++`; TM-1044 s11 counts a merger record among its foster parent's children) | | `r16_check` at merge (MERGERS_IN_R16) |

Every firmware-only word is compared with an independent value, so pu.py's
reads of 3e5f-3e7x (SC2F 4-7, the ninth step's rule; R13; the module walk
3e54-3e59) are confirmed by value. **x against y**: the six merge sites in
the IPL image are 5425 (`f0000700`: x and y differ), 5427, 5429, 12851,
14773, 17393 (x = y); only 12851 runs in pimm.py's 1,173 (at 167 and
338), so x vs y stays NOT discriminated. **Searches**: pimos
(`tagtbl.kl1`, `excpt_tbl.kl1`, `pimos.vmac`, `bios.kl1` merger_close) and
pdss gave the layout above; the 395 TR/TM PDFs held have no text layer,
so a text grep of them is no result either way (TR-466 was read as an
image).

**Declared, not replaced: `merger_layout` (OURS projection).** pimm.py's
`$merge_in` is NOT replaced. Its merger differs in two halves: at creation
(the record and the input cell, 167, now decoded) and at the unification of
an input, where the firmware acts inside the unify (TM-1044 s7:976-1380;
PDSS `unify.c`) and pimm.py wakes a `$merge_in` goal whose steps are stub
instructions no firmware runs (pimm.py's stream: 338 makes a second merger,
339 binds its input to a list and wakes the goal; 350-351, 534-537 and
944-946 are `$merge_in` steps). The unify-time half has never executed on
the held microcode here, so pimm.py's merge cannot be made the firmware's
from what is decoded; replacing it would also move pimm.py's Bluespec core
(`ref/pimm/lockstep_merge.py`), the long-run pins and the PSI tapes.
**Owner decision** (before the run can pass 339): replace pimm.py's merger
by the machine's (an MGHOK cell acting at unification, the record above),
or keep `$merge_in` and declare the unify-time half too.

The declaration at merge (`u3_goals.pair_merger` / `declare_merger`): when
the firmware's A[y] cell holds {MGHOK, R}, pimm.py's A[y] is rec + 2 for its
reg 254 = rec, that cell holds {HOOKo, s} and s's goal has `$merge_in`'s
code and the arguments ({REF, cell}, {INT, rec}), the input cells pair, R
with rec and R + 1 with rec + 1, before the generic compare; words 2-4 are
checked as in the table; pimm.py's goal and suspension records, its {UNDF}
first write of the cell and reg 254 are dropped; the (10 : 5) pop by
sized_pop. merge only: no general MGHOK ~ HOOKo equivalence.

| instr. | what | decision | source | injection: observed |
|---|---|---|---|---|
| 167 `merge` | merger_layout (`DECLARE_MERGER`) | OURS projection; fields as the table | above | `merger_undeclared` FAIL 167 (the 20 lines); `merger_out_poke` FAIL 167 (heap e0008637); `merger_count_poke` FAIL 167 (heap e0008638, {GOAL, 2}); `merger_fprec_poke` / `merger_mod_poke` / `merger_offset_poke` FAIL 167 (e000c8aa / ab / ac); `merger_stray_poke` FAIL 167 (e000c8ad); `merger_hook_tag_poke` (MGHOK -> HOOKo) FAIL 167 (the guard: nothing declared) |
| 167 | R16 + 1 (`MERGERS_IN_R16`, `r16_check` now also at merge) | INFERENCE (PDSS number_of_children++) | | `merger_r16_off` FAIL 167 (R16 6, queue 4 + 1 + 0) |
| 170 `b_subtract 1, 0, 1` | set-up `('x', None)`: b_shift_left's nano-code but ACF 4 | OURS | entry 2938 | `bsub_form_off` STOP 170 |
| 170 | the ODPF 2 entry's JMPF f ('call if not cond', rassy jmpf/9 arm f) tests the S stage's tag test of A[x] against the immediate (`setup.ODPF2_S_COND`, cond_cycle 'S', as the s_tag forms) | INFERENCE | 2938 / 2980 / 2928 | `odpf2_s_cond_off` STOP 170 at 1927 (2938's call to 2979 taken on a COND an earlier instruction left, then the exception path) |
| 171-175 | put_value, put_integer x2, execute, try_me_else | existing rules | | |
| 176 `switch_on_non_list 0` | **FAIL**: A0 = {REFo, f2000006}, the merger's output, unbound; the firmware's path (3310-3311, 2447, 2444, 24b1, 24b8, 24b2, 3a34, 3a33, 3a3c-3a40) writes A0 := {REFx, f2000006}, pimm.py writes nothing | not decided | | |

**A latent reading fixed.** Before `ODPF2_S_COND`, b_shift_left's entry
2980 JMPF f tested whatever COND an earlier instruction had left: True at
every b_shift_left of the run (79-158), by chance. The S-stage test gives
the same True there (x is INTo: the other row raises), so 79-158 are
unchanged.

**176 (not decided).** Observed only: on A0 = {REFo, f2000006} with
f2000006 {UNDF, 0}, the firmware's held words (from row 3310, the S-stage
set-up's S_CHAIN_ROW, whose srp / col reports are themselves INFERENCE and
not confirmed for an all-white REFo -> UNDF chain) end with A0 = {REFx,
f2000006}; pimm.py writes nothing. Whether this path is the suspension and
what sets the MRB is NOT read yet: the next step checks the row entered
first, then 2447-24b8 and 3a33-3a40, before any declaration. No existing
declaration covers it (`deref_reg` covers a bound end of chain).

**Not discriminated here.** ODPF2_S_COND against the entry word's own
CNDF (both operands are INTo at 170); the pimm.py side of `pair_merger`'s
guard (no injection corrupts pimm.py's merge_in goal). **Hazard for
later**: at 339 pimm.py's W line (the merge_in goal woken) would route
to `cmp_wake` and count a wake while the merger stays counted in
MERGERS_IN_R16. **The owner decision does not block now**: 176 is the
blocker, and firmware evidence for the unify-time half only comes when
the run reaches 339.

The Bluespec PU needs no change (the S-stage COND reaches it as the
script's CC poke): lockstep `ipl` (18927, 0, None, 780), was (18888, 0,
None, 730), every word matched, 16 PASS; coverage 771 -> 781 (both sides).

Injections: 294 -> 305 (u3e_ipl 87 -> 98; the 11 added all caught).
`tools/inject_rediff.sh 8d041717`: 0 lost, 0 gained, 11 added, 83 changed
(all u3e_ipl; the tool's truncated lines, so the catch point of all 87
old injections was re-run on both trees: every caught one stops or fails
at the same instruction with the same first line, bsl_* / cnd1_2981_*
included; only the 4 documented-uncaught ones, alf2_em2_3_low,
console_undeclared, ipl_tdar_tdpf1_col7, lt_tested_x, move with the pin
167 -> 176), 22 uncaught in both (as documented). Quick checks PASS (27).

## U3e, eleventh step: MRP is "some MRB on", and on to the merger's unify (2026-12-01)

**Pinned: 337 of 1,173 matched, 19,029 held words, STOP in instruction 339**
(`get_value`, the merger's unify-time half: 3c46, ALU operation
`shift_left`, not decoded). Was 176 / 1,792, FAIL in 176
(`switch_on_non_list 0`, 1 difference).

**176 was a reading, not a difference.** The held path on A0 =
{REFo, f2000006}, f2000006 {UNDF, 0}, word by word (`pu.py`'s trace):
3310 (row 4: `S_CHAIN_ROW` with `S_COL_ONE_UNBOUND`'s COL false for one
pointer to an unbound word, the reading twovar discriminated) -> 3311 ->
2447 (`jmpf2` case on TDAR) -> 2444 (CNDF 7 EM1 1e: **cond MRP**) -> 24b1
(A0 := MAR1, the last pointer; JMPF b, "call if cond",
`RULES['jmpf_b_call']`) -> 24b8 (TGIF 3, the stamp EM2 = 07: MAR1 and A0
:= {REFx, ..}) -> 24b2 -> 3a34 / 3a33 / 3a3c-3a40 (the noting: R18 :=
MAR1, SUSPF set, R04 := R11). So A0 goes REFx exactly when MRP holds at
2444. The row does not decide it: 2444 forms the COND anew, and rows 4
and 5 (3310 / 3314) both reach 2447 (NOT discriminated here, as in the
fourth step).

MRP had been read as Fig. 3-23's SRP, "every MRB in the chain off"
(setup's S_CHAIN_ROW note, INFERRED, never discriminated: every word that
tests it had run on chains with an MRB on, where both readings gave the
same effect). Under that reading an all-white REFo -> UNDF is marked
shared before it is noted, and a variable reached through REFx -> REFo
is not. Both are the opposite of the MRB discipline in the sources:

| source | what it does | label |
|---|---|---|
| PDSS `emulator/deref.c` 28, 49 (MRBON) and 63 (MRBOFF), the `MRBGC_SWITCH` branch (`config.h` 109: YES); 84 / 94 in the other branch, the same | dereferencing to an unbound cell leaves `{REF, var}` MRBON if a pointer on the way had its MRB on, MRBOFF for an all-off chain | HELD-SOURCE (ICOT's emulator, lineage) |
| PDSS `emulator/emulate.c` 699-714 (`WAIT_AND_CHECK_TYPE2`, jump_on_non_list) and `pdss.h` 650 | the register is pushed on the suspension stack as it is; nothing marks it | HELD-SOURCE |
| PDSS `emulate.c` 1681 / 1684 (get_value, a list bound to a variable or a hooked one) | the value is written with `Mrbof(regx) \| Mrbof(regy)`: bound through a REFx, it is marked | HELD-SOURCE |
| `pimm.py` `deref` | marks the result only if a reference on the way had its MRB on | OURS (the oracle) |

The IPSJ MRB-GC paper (`lit/ipsj/15095`, 1990) has no text layer and was
not read for this step.

**Adopted: `setup.MRP_SOME_ON`** (INFERENCE): MRP is SRP's complement, "a
multiply referenced path" (the name rassy's, HELD-SOURCE). The S-stage
reports are unchanged; only the flag formed from the first one is
inverted. Under it:

- 176 writes nothing to A0, as `pimm.py` (and PDSS); the merger's output
  is noted REFo and its reader's suspension (178) matches.
- The `suspend` program's switch_on_non_list on {REFx, X} now calls 24b8
  (one word more: REFx stamped on a REFx, no change).
- The `stream` program's `get_bound_value` (instruction 24) on {REFx, S},
  S hooked: 0cd4 (cond MRP) now takes 0cd7 (MCF set sw00) and 0c84 binds S
  to {LISTx, ..}, as PDSS's get_value. `pimm.py` binds the dereferenced
  value as it is ({LISTo, ..}). **Declared: `u3_goals.BIND_MRB`** (OURS
  projection): at a wake, a pointer value that differs from `pimm.py`'s in
  the MRB alone, firmware on. The stream's `switch_on_non_list` then meets
  {REFx} -> {LISTx}: **`setup.S_MATCH_MRB_ON`** (INFERENCE): S_CHAIN_MATCH's
  code also when the word reached is the immediate's tag with its own MRB
  on (SRP false, row 1: 3304 re-stamps A0 LISTx, then 3301), run twice in
  the stream. The tag held directly with its MRB on is not covered (still
  raises).
- 2442 (the ipl's switch_on_non_list on {REFo} -> {STRGx}, at 51 and
  three more; MRP now true, 2460 -> 24bc where it went 2460 -> 2461)
  still matches: NOT discriminated there.

**On to 339.**

| instr. | what | decision | label | injection: observed |
|---|---|---|---|---|
| 176 | MRP = some MRB on (`MRP_SOME_ON`) | adopted | INFERENCE; PDSS deref.c / emulate.c (HELD-SOURCE) | `mrp_srp`: FAIL 176, 1 difference, sha1 ff8d1cb67c37 (the tenth step's pin, exactly) |
| 177-181 | the suspension of the merger's reader (178, pick 4), a second switch_on_non_list (180, row 4, REFo: no stamp) | existing rules | | |
| 182 `suspend` | its pick dispatches a goal whose argument is the 'mrb' structure carried since its put_list (firmware LISTo, `pimm.py` LISTx): `same_carried` now also at a pick (`u3_goals.CARRY_PICK`) | OURS projection (U3d's 'mrb', carried) | | `pick_carried_off`: FAIL 182, A0 04:f3000002, pimm.py 05:e0008204 |
| 183-335 | put_structured_constant .. put_marked_value (212-327: a counting loop through b_shift_left) | existing rules | | |
| 336 `new_vector` (4000h elements) | 16,547 words: the element loop 1f12 runs once per element. The harness's micro step limit per instruction (`u3_goals.STEP_LIMIT`: new_vector 40,000, else 2,000 as before) | OURS (a guard) | | `nv_step_limit_off`: STOP 336, 1f12: micro step limit |
| 337-338 | put_variable, `merge` (the second merger, `merger_layout` as at 167) | existing declarations | | |
| 339 `get_value` | **STOP** at 3c46: ALU operation `shift_left` (rassy's name, not decoded). The firmware's unify of the merger's input {MGHOK, R} with a list: 38b0-38b3, 0c0c-0c15 / 0e38-0e72 (the input cell read through A3), 0802 -> 0842 (W14 := {MGHOK, R}) -> 0898 -> 09ce -> 3c42 (the input cell re-read), 3c43 (W16 := R + 2), 3c45 (reads record word 2, {FPREC, ..}) | not decided | | |
| stream 24 | `BIND_MRB` | OURS projection | PDSS emulate.c 1681 / 1684 | `bind_mrb_undeclared` (u3_goals): stream FAIL 24, heap e000803a: firmware 05:e000802f, pimm.py 04:e000805b |
| stream 35 | `S_MATCH_MRB_ON` | INFERENCE | | `match_mrb_on_off` (u3_goals): stream STOP 35, switch_on_non_list tag 05 (row entry UNKNOWN) |

**Instruction 339 (the merger's unify-time half).** The run now reaches
it. `pimm.py` binds the merger's input to a list and wakes its
`$merge_in` goal; the firmware unifies into the MGHOK cell and walks the
merger record itself (3c42-3c46 so far). Comparing it needs the owner's
decision (tenth step): replace `pimm.py`'s merger by the machine's, or
declare the unify-time half. Decoding 3c46's `shift_left` and what
follows would give the firmware's side as evidence for that decision,
without a compare.

The Bluespec PU needs no change (MRP reaches it as the script's FLAG
poke): lockstep `ipl` (36164, 1, '3c46', 1462), both sides stop at 3c46
(bsv: ALU operation not modelled), was (18927, 0, None, 780); `suspend`
17362 -> 17363 and `stream` 17544 -> 17549 words; 16 PASS; coverage
781 -> 793 (both sides).

Injections: 305 -> 310 (u3_goals 116 -> 118, u3e_ipl 98 -> 101; the 5
added all caught). `tools/inject_rediff.sh d7515682`: 0 gained, 5 added,
132 changed (word counts moved by the suspend's 24b8 and the stream's
0cd7 paths, and u3e_ipl's catch lines under the new pin), 22 uncaught in
both (as documented), and 1 that would be lost, `deref_reg_marked_off`,
now SUPERSEDED (u3_goals `SUPERSEDED`): the stream consumer's A0 :=
{LISTx, ..} is the stored word, which `DEREF_REG_STORED` also accepts
(discriminated by u3e_ipl's `deref_reg_stored_off`); the marked form is
met alone by no pinned run now. `chain_mar1_bare` moved: the suspend's A0
is re-stamped by 24b8 now, so it is caught at twovar's 6 (wait_atom, reg
0 written bare) instead of the suspend's 10.

## U3e, twelfth step: the merger's unify-time half on the held firmware (2026-12-01)

**Pinned: 337 of 1,173 matched, 19,081 held words, FAIL in instruction 339**
(`get_value`, 72 words, 8 differences, sha1 ffb407c8d646: `IPL_FAIL`).
Was 337 / 19,029, STOP in 339 at 3c46 (ALU operation `shift_left`).

**rassy's form, run.** The held decoder `pimmutil##rassy` `basic_mode/4`
was run on the words of this path under `psi/kl0.py` (the loader of
`docs/simpos/subsystems/tools/ptf_stubrun.py`, an instance of the class
as A0, the word as {high, low} in A1, a hex printer standing in for
`convert_to_hex_atom/2`: an OURS runner, scratch). It prints, among
others:

| word | rassy (ccf, dstf, sc1f, sc2f, sd1f, sd2f, adf, as1, as2, alf, cndf) | reading |
|---|---|---|
| 3c44 | nop, nop, **istr**, ir, nop, .., cond nop | SC1F e, EM1 22: special register 34, istr (the CSP's 16-bit `interrupt_status_register`, `pimmcsp##pe_registers`); no destination |
| 3c45 | read(mar1, mdr2), nop, **dr**, ir, **xr**, nop, mar1, mdr1, mdr2, pass_as2, cond(tag(mdr1 = 4)) | XR := DR; MAR1 := MDR2 (the record R); MDR2 := [R + 2]; COND := A[x] is LISTo |
| 3c46 | nop, nop, dr, cfpp, nop, yr, nop, **xr, 10, shift_left**, cond(sign) | YR := cfpp (R13); the ALU XR << 16; COND := the sign |
| 3c47 / 3c4d | read(mar1, mdr2), .., yr, mdr2, yr, -, cond(slit_check) | YR := the FPREC word - cfpp; MDR2 := [R] (the output) |
| 3d02 | wait_mdr1, .., **(mdr1, mar1)**, xr, 0, +, to_DST(8) | ADF 3 writes MDR1 and MAR1: {UNDF, R19} |
| 3d83 / 3d8a | read(mar1, mdr1), wr1d, .., case_tag_setup(mdr1, 7) / wait_mdr1, .., case_tag_setup(mdr1, 2) | a dereference loop: set-up on the pointer, read its cell, dispatch |

**Decided** (all word-scoped; each in `pu.py` and mirrored in
`bsv/PimKl1Pu.bsv`):

| word | rule | label | source | injection: observed |
|---|---|---|---|---|
| 3c46 | `shift_left` = XR << EM1 (10h), COND the sign, i.e. bit 15 (`GSET_SHIFT_WORDS`) | form HELD-SOURCE (rassy); shift INFERENCE (as 4d3d); the amount NOT discriminated (XR 0) | above | `mg_shl_off`: STOP 339 at 3c46 |
| 3c45 | S1 select 0 is DR, loaded by the word before's special-register read (`DR_WORDS`, `read_dr`) | name HELD-SOURCE (rassy 'dr'); DR the interface register INFERENCE from the thesis (printed p.129: phase 1 has "DR, the register that is the interface when the sequence controller's and the other stages' registers are accessed"; Fig. 3-21 "DR: Data Reg"; page images) | census: 278 of the 326 image-2 words that load a register from select 0 directly follow an SC1F e read with no destination (14 of them istr; 3e3f / 3e40 before 3c4c's same test) | `istr_unset`: STOP 339 at 3c45 (DR: istr never set) |
| harness | istr := 0 (`u3_goals.SREG_OURS`; in the lockstep a poke `SREG`) | OURS (no interrupt status, as `SUSP_FLAGS`); the CSP sets bits of it (`csp_console_break` `istr_switch_on` tests 20000) | | `istr_bit15` (8000): STOP 339 at 3c57 (3c47 takes 3c49, the slit-check arm, whose own shift_left is not decoded) |
| 3cff | `cond alf_*` reads the previous word's ALU flags when it had an ALU operation, else the set_alf latch (`ALF_PREV_WORDS`) | INFERENCE; whether ALF follows every ALU operation (and what MCF set_alf then adds) UNDECIDED | the sibling arms: 3c4e / 3c4f (zero of p - cfpp, call 3c54 -> 3de8 unless it holds), 3c5c-3c5f (p - cfpp with set_alf, then 3c4a -> 3cff); proceed's 2214 / 2215 (call 2250 unless a goal's foster parent is cfpp); PDSS's `IsParentAborted(PrecOf(merger->parent))` heads every `active_unify_stream_*` (`unify.c` 531, 611) | `alf_prev_off`: STOP 339 at 3d00 (no usable condition: 0802's latch is MAR1 - a STALE XR); since the merger replacement caught in u3e_merger.py (the 11 reuse-arm probes STOP 3d00), not by the ipl |
| 3d02, 3d64 | ADF 3 = MDR1 and MAR1 (`ADF3_WORDS`) | HELD-SOURCE (rassy prints the pair) | 71 image-2 words use ADF 3 | `adf3_off`: STOP 339 at 3d02 |
| 3d8a | a JMPF 3 whose own CNDF 7 is a case_tag_setup branches on the TDAR the word before set up; its own set-up stands for the next branch (`CASE_OLD_TDAR_WORDS`) | INFERENCE (as COND's 'prev' timing) | 3d80 / 3d83 / 3d86 / 3d87 each call 3d8a | `case_old_tdar_off`: STOP 339 at 3d8a |

Read as 0 (`dr_sreg` off), select 0 gives the same run with istr 0: the
DR rule is discriminated by the two istr injections, not by the pinned
run.

**What the firmware does with the merger when its input is bound to a
list** (the pinned path; A[x] = {LISTo, f3000004} held directly, the
input variable's cell f200000c = {MGHOK, R}, R = e000c8ad):

| words | what | PDSS `active_unify_stream_list` (`unify.c` 605-722; lineage) |
|---|---|---|
| 38b0-0c15, 0e38-0e72, 0802-0898, 09ce | get_value's set-up; y dereferenced to the input cell (MDR2 := {MGHOK, R}); 0842 dispatches on its tag | the unify switch's `case MGHOK` |
| 3c42-3c44 | the input cell re-read; W16 := R + 2; 3c43's tag test (29h, EXMRF) not taken at 3c44 | |
| 3c44-3c46 | istr's bit 15 (set: the slit-check arm 3c49) | none (no interrupts in PDSS) |
| 3c45-3c46 | A[x] is LISTo: 3c47 (LISTx: 3c4d, NOT run) | `if (mrb == MRBOFF && Mrbof(list) == MRBOFF)`: reuse the cons cell |
| 3c47-3c48 | YR := record word 2 (the foster parent p) - cfpp; slit_check tested by 3c48 (off) | |
| 3cff-3d00 | p is cfpp: the parent-status call 3de7 (reads p's word 16, may end) skipped | `IsParentAborted(PrecOf(merger->parent))` (611) |
| 3d01-3d05 | a fresh variable off the one-cell free list R19: [f200000d] := {UNDF, f200000d}, R19 := f200000e; MDR2 := the list's cdr {REFo, f2000009} (the input's tail) | `AllocUndef(tailvar)` (686) |
| 3d08-3d0b | [f3000005] (the list's cdr) := {REFo, f200000d} | `SetAll(outcdr, REF, tailvar)` (687): the input's cons cell becomes the output's |
| 3d0c | record word 0 (the output) := {REFo, f200000d}; MDR1, MAR1 := the old output {REFo, f200000b} | `merger->output = *outcdr` (711; PDSS does it after the binding, the firmware before) |
| 3d83-3d8a, 0df6, 0e12, 3d84-3d85 | the old output dereferenced: f200000b, {UNDF, 0} | `Dereference2(outvp, outvar)` (690) |
| 3d0e-3d0f, 3d30-3d3e | dispatch on UNDF; 3d30 forms cond sw00, the path goes 3d31 -> 3d3e -> 3d63 (3d3f, not taken, would stamp the list LISTx) | `case UNDEF` |
| 3d63-3d64 | [f200000b] := {LISTo, f3000004}: the output variable bound to the list cell itself | `SetAll(outvar, LIST, cons, ..)` (693) |
| 3d87-3d89, 3d65, 3d09 | the input's tail dereferenced (f2000009 unbound); the input cell re-read; back to 3c43 | `if (Typeof(incdr) == REF && .. UNDEF)` (710) |
| 3c43-3c51 (the 3c4d arm: the tail's cell is not LISTo), 3c10, 3ccb-3cca | p is cfpp again (no call); [f2000009] := {REFo, f200000c}: the tail variable now points to the same MGHOK cell | `SetAll(Objectof(incdr), REF, strm, ..)` (712): the MGHOK cell is the new input |

So on this path the firmware writes five cells (the fresh variable, the
list's cdr, the record's output word, the old output variable, the
input's tail variable), pops one cell off R19, reads the record's words
0 and 2 only, leaves the count (word 1), R16 and the input cell as they
were, and enqueues nothing: the message is on the output inside the
unification. TR-466 (3.3, the MHV) and TM-1044 (s7, the unification of an
MHV) describe the same act at the abstract machine's level; the table is
the PIM/m firmware's own writes.

**339 FAILs against pimm.py (recorded, not declared).** The 8 lines:
pimm.py binds the input variable (heap e000c67a, where the firmware keeps
{MGHOK, R}) and wakes its `$merge_in` goal (record e000c67b, "which no
suspend made"); the five firmware writes have no pimm.py counterpart in
this instruction; R16 is 9 against pimm.py's queue 4 + 1 + 3 suspended
(its woken goal). The firmware reads one harness cell, f200000d's word
(R19's next free cell, seeded by the harness).

**Not run** (for later steps): the LISTx arm (3c4d with the list's MRB
on: 3c4f-3c54, the copying case), the slit-check / istr arm (3c49-3c5f,
0350), the parent check 3de7 (p not cfpp), an input bound to [] (count -
1, the output closed at 0), to a vector (count + n - 1) or to another
value (the exception), and an output already bound.

Lockstep `ipl` (36216, 0, None, 1462), every word matched, was (36164,
1, '3c46', 1462); sweep (21145, 2410, '7fff', 45467), 3 fewer stops, was
(21142, 2413); 16 PASS; coverage 793 -> 837 (both sides). The bench takes
istr through a new poke `SREG` (op 12h, rassy's number; `u4_lockstep`
`SREG_POKE`) and holds the previous word's special-register read and ALU
flags.

Injections: 310 -> 316 (u3e_ipl 101 -> 107; the 6 added all caught).

### For the owner's merger decision

**(a) Replace pimm.py's merger by the firmware's** (an MGHOK input cell
acting at unification, the five-cell record).
- pimm.py: `merge` writes {MGHOK, rec} and the record (the tenth step's
  layout) instead of a variable and a `$merge_in` goal; unify, get_value
  and the other binders gain an MGHOK case doing the table above (and the
  [] / vector / other cases, read on the firmware as they are reached);
  `$merge_in`, the merger's list and the stub opcode 22:00 go.
- Bluespec core (`ref/pimm/lockstep_merge.py`, the core's merger box and
  its `spread` / `close`): rebuilt to act at the unification; the order
  test stays (the three sources and the firmware bind at the
  unification, so the order is kept), its expected words change.
- Long-run pins (`ref/pimm/longrun_ipl.py`, the go_pimos1 boot) and PSI
  tapes (`psi/mendels_tapes`, `psi/fep_bridge_tapes`): instruction and
  goal counts move (no `$merge_in` reductions or wakes); the packet order
  should not (the merger's list already gives the unifications' order),
  but every count-bearing pin is re-recorded. INFERENCE, not measured.
- ref/pu: 339 compares directly (the `merger_layout` declaration at 167
  and 338 goes) and the run goes on.

**(b) Keep `$merge_in` and declare the unify-time half** (an OURS
projection, as `merger_layout` is at creation).
- pimm.py, the core, the long runs and the tapes: unchanged.
- ref/pu: a declaration at each binding of an MGHOK input that maps the
  firmware's five writes onto pimm.py's later `$merge_in` steps (350-351,
  534-537, 944-946 in this run), with the woken goal and its queue entry
  dropped from the compare and R16 not counting it. The firmware's
  writes land at 339 and pimm.py's one or more instructions later through
  a goal, so the declaration carries state across instructions (as
  `CARRIED` does), and every later binding of a merger input passes
  through it.

**Recommendation: (a)**, at the step where the ref/pu run must go past
339. The commonest case is now read on the firmware word for word and
agrees with PDSS's `active_unify_stream_list` step for step, so the
replacement is specified by the machine; (b)'s projection would span
instructions and goals and grow with every merger case, an OURS layer of
the kind the fidelity goal removes. Before (a), the cases this step did
not run (the LISTx copy, [], a vector, the parent check) should be read
on the firmware to the same depth, so that pimm.py does not trade the
stub for an inferred merger.

## The merger replacement, first part: the merger's cases on the held firmware (2026-12-01)

**Owner decision 2026-12-01: "Replace"** (the twelfth step's option (a)):
pimm.py's merger becomes the firmware's. This part reads the cases the
twelfth step did not run, before pimm.py changes. u3e_ipl's pins are
unchanged (337 / 1,173, FAIL 339).

**How: `ref/pu/u3e_merger.py`** (new, pinned). It runs the ipl to
instruction 339 (get_value 0, 3 onto the second merger's input cell),
copies the firmware's state there, changes ONE thing per probe (OURS),
runs the held words from get_value's decode entry and pins the word
count, the stop and every memory and register write (25 probes, 26 with `tail_vect2` added in the second part, about
20 s). Which cases to read came from a scratch census of pimm.py's
reference runs (the lockstep `--reference` set, `ref_scsi`, m1-m3; not
committed): lists bound to an input (about 85,000, every one LISTx:
pimm.py writes put_list's pointer MRB on, `docs/pimm_semantics.md`
put_vector_N, a known difference), `[]` with counts 1-4, vectors of 2, 3
and 7, a REFx to the input (benches only), the output waited on (HOOK)
or another merger's input (the merge bench only), an unbound variable on
either side.

| case (probe) | the firmware's writes | PDSS `unify.c` (lineage) | label |
|---|---|---|---|
| list, MRB off (`reuse`, the pinned run) | fresh var V off R19; cons cdr := {REFo, V}; record word 0 := {REFo, V}; old output := {LISTo, cons}; input's tail var := {REFo, input cell} | `active_unify_stream_list` reuse arm 236-268, 307-333 | firmware's writes (twelfth step) |
| list, MRB on (`listx`) | the car cell marked in place (18 -> 19); a new cons off R1a: car := the car marked, cdr := {REFo, V}; the old cdr cell marked in place (REFo -> REFx); old output := {LISTo, new cons}; tail var := {REFx, input cell} | copy arm 271-306 | firmware's writes |
| two messages (`tail_list`) | the list arm twice (3d65 -> 3c43 loops on the tail): V1 := {LISTo, second cons}, its cdr := {REFo, V2}, record word 0 := {REFo, V2}; tail := {REFo, input cell} | PDSS walks an SRP list to its tail in one step (264-268); the firmware goes cons by cons through a fresh variable each | firmware's writes |
| cdr `[]` (`tail_nil`, `tail_nil_count2`) | the list arm, then the `[]` arm (below) with the output V | 334-340 | firmware's writes |
| `[]`, count 1 (`nil`; `vect0` for `{}`) | the record freed onto (10 : 5) (R0 := the old head, R1 := word 0 copied); output := `[]` ({ATOMo, 0}); the input cell freed onto R19 (R19's tag 11 -> 12); R16 - 1 | `active_unify_stream_nil` 148-182, `terminate_merger` | firmware's writes |
| `[]`, count 2 (`nil_count2`) | record word 1 := {GOAL, 1}; the input cell freed onto R19 | 156, 175-177 | firmware's writes |
| vector of 2 (`vect2`) | 0b67-0b6e the size n (tag_to_value, shift_right_arithmetic, and 7); count := count + n - 1; from the LAST element (3da3: R03 := n - 1, a descending loop) a new input cell {MGHOK, R} off R19 and a goal record off R1b: {GOAL, 2}, {REFo, element}, {REFo, new cell}, word c {COD, 210}, d {INTo, ffffffff}, e {FPREC, cfpp}, f {ATOMo, 0}; R16 + 1, R15 - 1; then 4d1a (an enqueue onto R14's list) **STOPS at 4d25** (ALU operation em2_19) | `active_unify_stream_vector` 349-383: a `dc_unify` goal per element | firmware's writes to 4d25; the enqueue, and so the order the goals run, NOT decoded |
| REFx to the input cell (`strmx*`) | the old cell := the value MRB on; a new input cell off R19 := {MGHOK, R}; then (3e40 -> 3c4c) the arm the value now takes (a list: copying, tail -> {REFx, new cell}; `[]`: the new cell freed again) | 324-329 | firmware's writes; 3e40's DR read INFERENCE |
| output waited on (`out_hook`, `listx_out_hook`, `nil_out_hook`) | the output {HOOKo, g} := the value; g enqueued (g's link := R14, R14 := g) | 316-317 `wakeup_goals` | firmware's writes |
| output another merger's input (`out_input`) | a list: the vector arm's goal ({COD, 210}) of ({LISTo, cons}, {REFo, the other input}), R16 + 1: STOPS at 4d25 | 319-321 | firmware's writes to 4d25 |
| `[]` to an output that is another merger's input (`nil_out_input`) | the `[]` arm, then (3c96 -> 09fa .. 3c42) the `[]` arm on the other merger: both records and input cells freed, its output (waited on) := `[]`, the reader enqueued; R16 - 2 | 160-171 (PDSS makes a goal there) | firmware's writes |
| output already bound (`out_bound`) | STOPS at 0e02 (select d, EM1 1d) in the output's dereference | 319-321 | NOT decoded |
| foster parent not cfpp (`parent_ok`, `parent_set`) | 3d00 calls 3de7: MAR1 := p + 1 (p the record's word 2); the low 16 bits of [p + 1] zero: return, the arm goes on (`parent_ok`: the writes of `reuse`); not zero: 3dee .. 3d6a (a goal record off R1b) and the instruction ends (STOP 3e33) | `IsParentAborted(PrecOf(merger->parent))` (232, 611) | zero -> go on: firmware's; the field's meaning and the other path NOT decoded |
| an integer (`int`) | 3c00 -> 3c36 .. 1961: STOPS at 1965: the exception path | `exception_illegal_merger_input` | NOT decoded |
| an unbound variable on the other side (`var`; also instruction 168 of the pinned run) | the variable := {REFo, input cell}; the input cell untouched | emulate.c 1709-1712 | firmware's writes |
| the input with itself (`self`) | nothing | | firmware's |
| the cdr cell itself {UNDF} (`cdr_undf`, `cdr_undf_x`; pimm.py's in-cons variable) | {REF*, input cell} written INTO THE INPUT CELL (the tail's address is MAR1's): the firmware never holds a variable in a cons cell (write_variable 'indirect', check_pu) | | no meaning for the firmware; pimm.py binds its in-cell variable (OURS, its representation) |

{COD, 210} is 3d6d's immediate (YR := 210h, read from the cycle). No held
IPL or PIMOS cell lies at 210 (the image's cell 210h is e0000210, inside an
IPL predicate): what that goal runs is NOT held; PDSS's `dc_unify` (the
active unification of its two arguments) is the lineage reading.

New pu.py rules, word-scoped and run only by these probes: ADF 3 = (MDR1,
MAR1) also at 3c7f, 3d92, 3e3e, 3d5c (HELD-SOURCE form, as 3d02);
tag_to_value at 0b6c (INFERENCE, as 0f32); shift_right_arithmetic at 0b6d
(`SRA_WORDS`, a >> (32 - b), INFERENCE); 3c4c's shift_left (as 3c46); DR at
3e40 after 3e3f's istr read with WRBF set (`DR_WRB_WORDS`, INFERENCE).
3de7's note corrected: p's word 1, not 16.

| injection (`u3e_merger.py --inject`) | observed |
|---|---|
| `sra_off` | vect2 STOP 0b6d |
| `ttv_0b6c_off` | vect2 STOP 0b6c |
| `dr_wrb_off` | strmx, strmx_listx, strmx_nil STOP 3e40 |
| `shl_3c4c_off` | strmx, strmx_listx, strmx_nil STOP 3c4c |
| `adf3_3c7f_off` | tail_nil, nil, vect0, strmx_nil, nil_out_hook, nil_out_input STOP 3c7f |
| `adf3_3d92_off` | listx, strmx, strmx_listx, listx_out_hook, cdr_undf_x STOP 3d92 |
| `adf3_3e3e_off` | strmx, strmx_listx, strmx_nil STOP 3e3e |
| `adf3_3d5c_off` | out_hook, listx_out_hook STOP 3d5c |

## The merger replacement, second part: pimm.py's merger the firmware's, and on to 349 (2026-12-01)

pimm.py's merger is now the firmware's (`ref/pimm/pimm.py` "The merger",
`docs/pimm_semantics.md` `merge`): merge writes the five-cell record and
the {MGHOK, R} input cell, and the merger acts inside the unification of
that cell, arm by arm as the first part's table reads them. The stub
`merge_in` and the merger's list are gone; the vector arm's goal of the
firmware's {COD, 210} runs the stub `$merger_unify` (get_value 0, 1;
proceed: OURS code, the one case that is not loud). The Bluespec core
does the same (`bsv/PimmNBox.bsv`, the data box's `UMerge`).

**pimm.py against these readings: `u3e_merger.py`'s pimm.py pass.** The
probe state at 339, copied into a bare pimm.Machine (pimm.py's words are
the firmware's encoding), is unified there and its writes compared with
the firmware's under an allocation projection (OURS: new cells renamed
in the order reached; the firmware's free-list writes, the record when
the merger closes, word 2 and the unbound cells' value word left out).
13 probes write the same (reuse, listx, tail_list, tail_nil,
tail_nil_count2, nil, nil_count2, vect0, strmx, strmx_listx, strmx_nil,
var, self); 1 is loud on both (int). Not compared: out_bound (the
firmware stops, not decoded; pimm.py unifies by a goal, VPIM's rule,
since 2026-12-27, `ref/pimm/ref_merger_wait.py`), the
reader's wake (a waiting goal is held differently), the {COD, 210} goal
(stopped at 4d25 on the firmware), the foster-parent frame, and the
cdr cell holding a variable (no firmware case). Injections into pimm.py
(`--inject`, OBSERVED): `pimm_close_no_count` FAILs tail_nil,
tail_nil_count2, nil, nil_count2, vect0, strmx_nil; `pimm_car_unmarked`
and `pimm_reuse_always` listx, strmx, strmx_listx; `pimm_strmx_off`
strmx, strmx_listx, strmx_nil.

**A 26th probe, `tail_vect2`.** PIMOS run from the new link (longrun
`--go --fep`) binds a merger input's tail to a vector of two, which
pimm.py refused as not read. Read on the firmware: after the message
(the reuse arm) the tail goes back to the dispatch at 3c43 and takes the
vector arm exactly as `vect2` does (count 1 -> 2, from the last element
a new input cell and a {COD, 210} goal, the same stop at the enqueue
4d25; 126 words, pinned). pimm.py and the core's merger box now hand
any bound tail back to their dispatch (a list, `[]`/`{}`, a vector;
anything else loud); pimm.py's writes before the goal are the
firmware's (the goal and its input cell not compared, as for `vect2`).
With it PIMOS reaches `Shell>>`, and the typed shutdown and `cat` runs
end as documented (`ref/pimm/longrun_ipl.py`).

**The copying arm with a bound tail, and a marked vector (four more
probes, 30 in all).** `listx_tail_list` and `listx_tail_nil` (the list
MRB on, its cdr a second cons or `[]`): the copy, the tail reached
through it marked, and the loop or the close; pimm.py writes the same
(17 probes compared equal). `listx_tail_vect2` (its cdr a vector, which
the copy reaches marked: VECT2x, the case PIMOS met) and `vect2x` (an
input bound to a VECT2x, as the IPL does 6 to 13 times per ref_scsi
part) stopped at 3da2, `XR <- R19; W(EM1) <- MDR1 | jump 3da9`: a select
d with WRBF clear whose EM1 (1a) the page-relative JMPF 6 was counted as
using. rassy prints that jump's target with long/4 (EM2, EM3;
HELD-SOURCE), the reading `long_em1_free` already takes for WRBF set;
taken here for 3da2 only (`pu.LONG_EM1_FREE_W_WORDS`, RULES
`long_em1_free_w`, INFERENCE; mirrored in `bsv/PimKl1Pu.bsv`; injection
`long_em1_free_w_off`: both probes STOP 3da2). Then both run the vector
arm to the enqueue stop 4d25, with the vector's MRB on: the element cell
marked in place and the goal's a1 a REFx. pimm.py and the core's merger
box now mark each element of a marked vector (read on the last element
only, the first goal's; the others the same loop: INFERENCE). Observed
afterwards: nothing pinned moved (the 67 lockstep runs, ref_scsi, the
link and prompt checkpoints, the MENDELS tape), because the IPL's marked
vectors hold no pointer: a census of ref_scsi's first two parts found
35 of 38 elements unbound variables in the element cell itself and 3
atoms. The write is exercised by lockstep_merge's `marked vector` part
(an unmarked list pointer in a VECT2x's element cell), where it is
caught both ways: no mark in NV6, and no mark in pimm.py (each at part
19, line 20).

**A variable in the element cell (`vect2x_cellvar`, 31 probes).** The
firmware makes the element cell a REFx to the merger's input cell
(f200000c, left as it is at the stop) and the goal's a1 that REFx: the
variable is moved out of the vector onto the input cell. What it then
does with that cell, and for a second such element, lies past 4d25 and
is NOT decoded. pimm.py and the core leave the variable in the element
cell and make a1 a REFx to it: OURS. The binding is the same once the
goal runs (the element ends bound to the new input), but the layout is
different. It is not made loud because the IPL meets this case 35 times
in its first two parts, and PIMOS would stop there. This is an open
item for the next decoding step (the enqueue past 4d25).

**Injections re-run (pim-inject-rediff vs aa01f938):** "316 injections
re-run vs aa01f938: 0 lost, 1 superseded, 0 gained, 102 changed, 16
added, 0 removed" (re-run on cb322bc9). Added: the merger probes' 14
(`alf_prev_off` and `long_em1_free_w_off` among them), `merger_mrb_off`
and `deref_reg_plain_off`; changed: the run's
length 1173 -> 1157 in each u3e_ipl report. Superseded: `u3e_ipl
alf_prev_off`. The 3cff rule it breaks is on the reuse arm, which the
ipl no longer runs ('merger_mrb' sends it down the copying arm); it is
caught in `u3e_merger.py` instead (`alf_prev_off`: the 11 reuse-arm
probes STOP 3d00), named in u3e_ipl.py's SUPERSEDED.

**The ipl.** pimm.py's run is 1,157 instructions with 6 goals waiting
(1,173 and 8 before: the `$merge_in` goals). merge (167, 338) now
compares directly: the cells paired (`u3_goals.pair_merger`,
'merger_cells') and word 2 declared ('merger_fpp': the firmware's R13
frame, pimm.py's shoen record, 0 in the IPL). At 339 pimm.py's list is
MRB on (put_list's declared 'mrb'), the held run's MRB off, so pimm.py
copies where the firmware reuses: 'merger_mrb' (OURS,
`u3_goals.align_merger_mrb`, injection `merger_mrb_off`) gives the
firmware's register pimm.py's MRB before the unify, and the firmware runs
its copying arm (90 words) with the same writes under the projection
(the new cells paired through the writes, the new variable's value word,
the car marked in place where pimm.py's was marked already, the old cdr
cell re-stamped where pimm.py holds the variable in the cons). The reuse
arm stays pinned by the `reuse` probe. 340-348 match; 347's
switch_on_non_list stores the list it reached through REFo's only
(`u3_goals.DEREF_REG_PLAIN`, injection `deref_reg_plain_off`). **STOP
349 read_variable at 34a1**: the dereference set-up on a REFo (EM1 2d,
the refo row), not decoded. 347 of 1,157 instructions, 19,119 held
words (337 / 1,173, FAIL 339 before).

## The CSP-built start: u3e takes the held console processor's ihp, stadr, bmadr (2026-12-02)

P5b step 4 (`docs/pimos_roadmap.md` §9; `psi/csp_ipl.py`,
`psi/test_csp_ipl.py`) ran the held CSP's `ipl/1` and found its image
EQUAL to u3e's, but its three parameter cells not: the CSP puts bmadr
(10 : 49) {MOD, e0001e25}, ihp (10 : 4a) {REFo, e000477c} (the image's
end) and stadr (10 : 4b) {COD, e0001e81}; u3e's harness put ihp {INT,
e000c7cc} (OURS: pimm.py's heap pointer after its run, so that the
firmware's free lists lay above all pimm.py allocates) and neither of
the others. The step's rule: the CSP is the authority, the OURS loader
is corrected.

**The correction (`u3e_ipl.py` "The CSP's parameter cells").** The run
writes the CSP's three cells, tags included (`csp_params()`, from
`asm/kbn.py`'s reading of the header; test_csp_ipl compares them with the
CSP's own writes), and start's heap-top routine (204b) reads ihp from
them (`u3_goals.BOOT_PARAMS['ipl']`; the U2 / U3 runs keep their INT heap
pointer). Two harness changes follow, both OURS:
- pimm.py's built-in stubs (`asm/pimm_stubs.py`, 397 cells at the
  image's end) are no longer copied into ref/pu's memory: the firmware's
  heap starts there now. Copied in, the firmware's first fresh cell
  (e0004818, put_vector_N at 1) is a stub cell under the renaming: FAIL 1
  (injection `stubs_copied`).
- pimm.py's heap (the bench goal, the stand-in for ipl:boot0, and its own
  allocations) moves from load + 8000 to load + 100000
  (`u3e_ipl.PIMM_HEAP`), above all the firmware's heap reaches in the
  run. At load + 8000 the firmware's 16384-cell vector at 336 (e0004fc8 ..
  e0008fc7) runs through the goal's cells: FAIL 336 (injection
  `pimm_heap_default`). A line of the run checks it: R1f at the end
  e0008fc8, below e0100000.

**Result.** The same pins: 347 of 1,157 instructions, 19,119 held words,
skips 177 and 181, STOP 349 read_variable at 34a1. The firmware's heap
now begins at e0004780 (R1f tagged REFo, as ihp is) where it began at
e000c7d0: every firmware heap address shifts by -8050. The merger probes
(`u3e_merger.py`, 31) match their old pins with the addresses so
relocated, every write otherwise the same (checked by script before the
pins were rewritten; the probes' own cell FP e000f000 is not the
firmware's and did not move). The boot's harness residual is W1c and
cell a0; cell a000004a is the CSP's now. test_csp_ipl: no differing word;
what only u3e places is the bench goal, 506 cells from e0100000 (903
cells from e000477c before: stubs and goal).

Injections (u3e_ipl.py, OBSERVED): `ihp_pimm_hp` (the old ihp back: the
firmware's heap above pimm.py's, the heap line FAILs, the pins hold),
`stubs_copied` FAIL 1, `pimm_heap_default` FAIL 336; in
`tools/injections/csp_ipl.json`: `u3e_ihp_pimm_hp`, `u3e_stubs_copied`,
`u3e_bmadr_tag`, each test_ipl_params.

## U3e, thirteenth step: read_variable's refo row, and on to switch_on_constant (2026-12-02)

From the CSP-built start. 349 is `read_variable 6` on the merger's
one-message list (reached at 347 through REFo's only); its cdr cell holds
{REFo, f200000d}, an unbound variable.

**The refo row (`pu.DEREF_RUN`, INFERENCE as the row order is).** 34a1's
dereference set-up (CNDF 7 EM1 2d) on a REFo takes code 2, row 3498, as
the 2-bit code reading (thesis p.133) put it: 3498-3499 put the variable
cell on R19 and link it there (the single reference consumed), then the
3440 table on the cell's own tag; the unbound row 3452 / 3458 undoes both
(R19 := XR, the cell rewritten as it was, the element rewritten) and makes
x := {REFo, cell}. Net: no memory change, R19 as before, x the element
as stored, R02 + 1. 3452's MAR1 := select d with EM1 1d beside a JMPF 6
(rassy prints that jump with long/4 from EM2 / EM3: EM1 is free) is
W1d, the element 34a1 kept: `pu.LONG_EM1_FREE_W_WORDS` now {3da2, 3452},
word-scoped (INFERENCE, as 3da2's).

**pimm.py's x differs in the MRB alone.** pimm.py's `taken` marks what a
read_variable takes unless `sp_single`, which only `wait_vector` sets; so
on a list reached MRB off it gives {REFx, cell}. PDSS read_car marks the
car only when the pointer's MRB is on (HELD-SOURCE, as pimm.py's own
docstring cites): the firmware's reading. Declared, OURS projection
(`u3_goals.declare_read_single`, 'read_single'): x the element cell's word
as stored, MRB off, where pimm.py has it MRB on. With it 'sp_step': R02 =
the old R02 + 1 where pimm.py's sp = the cell paired with the old R02,
+ 1 (the cell after the list is not paired). Open item: pimm.py's list
reads should keep `sp_single` from the list pointer's MRB, as PDSS does;
not changed here (pimm.py's MRB changes reach every pinned run and the
MENDELS tape).

**350 switch_on_non_vector 5, 7 and 351 switch_on_constant 7, 3.** Both
entries (2401, 2425) have nano-code ACF 5, DFF 0, ODPF 2, OS1F 4, ODSF 2,
no tag immediate, TDPF 4 / 0. Set-up form 'x_tdar' (`setup.py`, OURS with
support): MDR1 := A[x], MAR1 STALE, TDAR := the TGT byte of A[x]'s tag,
column 7 - TDPF (S_TDAR's own reading of these two entries), and the chain
reports of an operand held directly: COL false, MRP its own MRB
(`X_TDAR_REPORTS`, INFERENCE as S_DIRECT_MRB_ROW). 2401 tests MRP (CNDF 7
EM1 1e); its value is NOT discriminated at 350 (MRP flipped: the same
run). 350 matches (A7 := 4, the vector's size; R02 the vector).
351's pair search 246b is a JMPF 8 with CNDF 6 (lc_one): added to
`pu.JMPF8_GOTO_CNDF` (the kind HELD-SOURCE, rassy's arm 8, as CNDF 2 / 3 /
b / c). The search finds the key (INTo 4, the third pair) and 24bb sets
R04 to pimm.py's next pc (e0003285). **STOP 351 at 2481**: 2481 reads
[MAR2] and copies MAR2 to W10 (as 2425 did at the entry); the walk after
it (2482-249f) alternates MAR1 / MAR2 down a chain and gives cells to R19.
What an ODPF 2 entry leaves in MAR2 is not decided (nothing here gives it).

349 of 1,157 instructions, 19,145 held words. The Bluespec core mirrors
the three rules (`bsv/PimKl1Pu.bsv`: the refo code 8, 3452 in longFree,
JMPF 8 on CNDF 6): lockstep PASS, ipl (36282, 1, '2481', 1518), the
sweep 13 fewer stops (21165, 2390), coverage 871 words (851 before).

Injections (u3e_ipl.py, OBSERVED): `deref_refo_off` STOP 349 at 34a1;
`long_em1_free_w_3452_off` STOP 349 at 3452; `read_single_off` FAIL 349
(reg 6 and sp); `sonv_form_off` STOP 350 (no form); `sonv_reports_off`
STOP 350 at 2401 (MRP not given); `soc_form_off` STOP 351 (no form);
`jmpf8_cndf6_off` STOP 351 at 246b.

## The enqueue past 4d25: ALF 3 EM2 19 and set_slit_check (2026-12-02)

Six merger probes stopped at 4d25 on "ALU operation em2_19": `vect2`,
`tail_vect2`, `listx_tail_vect2`, `vect2x`, `vect2x_cellvar` and
`out_input`. 4d25 is the merger's goal enqueue (4d1a-4d3e). Its word is
ALF 3 with EM2 19, and MCF EM1 0a with sub-key 19.

- **EM2 19 = 9 (or)** (`pu.RULES['alu_em2_1x']`). rassy's
  special_operation/4 (@3030, HELD-SOURCE; `asm/ptfdump.py pimmutil rassy
  --list`) hashes EM2 on 0, 2-f, 20 and 30. Its next clause (30c4-30ca)
  takes an EM2 under 20, subtracts 10 and calls itself. The 20 and 30
  clauses (30cc, 30dc) subtract 20 / 30 and wrap the result in mrb_off /
  mrb_on.
  - So EM2 1x prints as x, as byte_operation's 11-1f (ALF 2) already did.
  - That bit 4 does nothing to the value is INFERENCE: rassy prints no
    difference.
  - 19 is the only 1x key under ALF 3 in the image.
  - The value is NOT discriminated: with xor, and or pass_as2 in its place,
    all 31 probes stay as pinned.
- **MCF 0a, sub-key 19 = set_slit_check** (`pu.MCF_SUB_FLAGS`).
  - The name is HELD-SOURCE: rassy's --pairs table, 25 slit_check under
    'set_'.
  - It is INFERRED to set the flag that 'cond slit_check' (FLAG_CONDS 19)
    reads, as PMPF's pair does. A goal just enqueued is an event for the
    next slit check.
  - Only the set is admitted. reset_slit_check (20ac) is not run.

The Bluespec core mirrors both rules: EM2 'h19 is or, and set_slit_check
writes fSlit.

**New stops** (u3e_merger.py, re-pinned; the old word count in brackets):

| probe | words | stop |
|---|---|---|
| `vect2` | 117 (90) | 3c57 shift_left |
| `tail_vect2` | 153 (126) | 3c57 shift_left |
| `listx_tail_vect2` | 169 (149) | 0e36 case_branch with no set-up in the word before |
| `vect2x` | 118 (98) | 0e36 |
| `vect2x_cellvar` | 118 (98) | 0e36 |
| `out_input` | 95 (90) | 3d4d ADF 3 |

Past 4d25, every probe writes three new cells: a0000014, a000b802 and
a000bbfd. These are INFERRED to be the goal queue's links. The vector
probes then go back to the merger loop for the lower element (3d53 ->
3db2 .. 3cfb).

**`vect2x_cellvar` now shows both elements, but does not settle the open
item.**
- Element 1 (f3000101) becomes REFx f200000c, the input cell, as before.
- Element 0 (f3000100) becomes REFx e0004f48, a cell from the free list
  (R1b).
- The run stops at 0e36 before element 0's goal is built.

So the cell-variable layout stays OURS in pimm.py and in the core, as it
was.

**What did not change:**
- pimm.py is unchanged: 17 of 17 probes are still compared as the
  firmware's.
- The ipl run is unchanged (STOP 351 2481): none of its 349 instructions
  reaches 4d25.
- pu_coverage stays at 871.

Injections (u3e_merger.py, OBSERVED):
- `alu_em2_1x_off`: the six probes STOP 4d25 again (ALU operation
  em2_19), so 25 of 31 are as pinned.
- `mcf_set_slit_off`: the same six probes STOP 4d25 (MCF with EM1 0a).

## U3e, fourteenth step: switch_on_constant to put_constant, the merger probes past the slit arm (2026-12-03)

**ipl: 349 -> 388 of 1,157 matched, 19,145 -> 19,263 held words. STOP
390 `integer_to_floating_point`**: no set-up form. This is the first
floating-point built-in (nano-code ODPF 0, OS1F 1, OS2F 4). What the S
stage loads for it is not decided, and 35e8-36ac is the float unit's own
code.

| instr. | what | label | rule / declaration | injection: OBSERVED |
|---|---|---|---|---|
| 351, 356 `switch_on_constant` | MAR2 at an ODPF 2 `x_tdar` entry = A[x] as held. Support: 2425 / 2437 copy MAR2 to W10; the match exit 2470, 2439 and the REF row's 24a8 put W10 back in MAR2 and test it for REFo (CNDF 8 EM1 06); 2481 / 248d read [MAR2] and walk the chain onto R19 for a REFo. Only "not a REFo" is discriminated (2481 reads [4], unused, as 350's 2497 read the MAR2 that 349 left) | INFERENCE | `setup.X_TDAR_MAR2` | `x_tdar_mar2_off`: STOP 351 at 2481 (the old pin) |
| (scratch probe) | A[x] = {REFo, c}, c = {INTo, 4}: under x_tdar's no-dereference reading, the REF row 242c -> 24a6 -> 24a8 -> 248d takes the ELSE label, where pimm.py's g_word finds the key. What the S stage does for a REF operand of these entries is NOT decided (the ipl meets none) | open | none | |
| 355 `read_variable` | R02 is one past an element that `write_variable` filled 'indirect' (188: {REFo, f2000008}; pimm.py's element is the variable itself, U1's declared difference). The element cell is unpaired; its variable is paired | OURS projection | `u3_goals` 'sp_step_indirect' | `sp_step_indirect_off`: FAIL 355 (sp) |
| 357 `collect_list` | 30a8, one word: [MAR1] := MDR2 (CCF 12), R1a := MAR1 stamped VECT0x, so the list cell is pushed on R1a. Set-up 'collect': MAR1 := A[x]'s value ({LISTo, ..} held directly only). ODPF 1 with ODSF 2 puts the head register R(10 \| EMO1) = R1a into MDR2 as it stands | form OURS; ODSF 2 = MDR2 INFERENCE (setup's old read-only prediction, now run) | `setup.FORMS`, `setup.ODSF_MDR`; pimm.py collects nothing, so `u3_goals` 'collect_list' declares the write and R1a, and the two cells are unpaired | `collect_list_form_off`, `odsf_mdr_off`: STOP 357; `collect_list_undeclared`: FAIL 357 (heap: firmware wrote, pimm.py no write) |
| 358 `collect_vector` | collect_value's s_tag form. On {VECT4x, ..} held directly it takes row 5 (3016), the bare end. Row 4 (MRB off, a short vector) jumps to 3060 and row 0 (VECTo, a long one) calls 30bc: these rows were read, not run | OURS (pimm.py a no-op), held rows | `setup.FORMS` | `collect_vector_form_off`: STOP 358 |
| 359, 364, 369 | set_value, enqueue_goal's record cell and put_value carry 349's read_single difference (the firmware's MRB off, pimm.py's on) | OURS projection | `u3_goals` 'read_single, carried' | `read_single_carried_off`: FAIL 359 |
| 360-388 | set_variable x4, enqueue_goal, put_value x10, execute, put_marked_value, get_value, the switches, try_me_else, wait | existing rules | | |
| 389 `put_constant` | SC2F 2 = rassy's sc2f/8 key 2 `dpt_ir` (clause 25b3-25b6 'get r6, dpt_ir'; key 3 is `dpt_ir_pull`), read as the instruction's second cell. Each of the six two-cell routines (set_constant 3180, write_constant 3191, put_constant 31ca, read_constant 3437, get_constant 3860 / 3869, wait_constant 39c0 / 39c8) takes it as its constant at its first word, and each exit makes R04 + 2. The old reading was R02. Census, WRBF clear with an S2 destination: 20 words | name HELD-SOURCE; meaning INFERENCE | `pu.RULES['sc2_dpt_ir']`; put_constant's form (no set-up) | `sc2_dpt_ir_off`: FAIL 389 (reg 11) and the END_WORD_R04 side case; `put_constant_form_off`: STOP 389 |

The END_WORD_R04 side case now loads the instruction's two cells and
compares A1 (the constant). Before this step it gave MDR1 and R02.

**The merger probes past 4d25 (u3e_merger.py): 31 pinned, and 30 now run
with no stop (26 before).**

| word | what | label | rule | injection |
|---|---|---|---|---|
| 0e36 | the marking dereference's case_branch (base 0e20: per tag, W1d := MDR1 MRB on). It is reached from 3cfe, which skips 0e35, the loop's own set-up (CNDF 7 EM1 34). 3d8a made that very set-up on MDR1 (CASE_OLD_TDAR), and 3cfb (JMPF 6) and 3cfe (JMPF 1) form none | INFERENCE (held words: the skipped 0e35 is the set-up already made) | `pu.TDAR_HELD_WORDS`, `RULES['tdar_held']` | `tdar_held_off`: listx_tail_vect2, vect2x, vect2x_cellvar STOP 0e36 (the MRB-off probes never reach it) |
| 3c57, 3c5c | the slit/istr arm, taken when 3c4d's cond slit_check holds (4d25's set_slit_check makes it true). 3c57 'xr shift_left 10' on the istr (the encoding of 3c4c / 3c46). 3c5c: W1f shift_left 14 with MCF set_alf, which moves bit 17 of the slit-check cause register to the sign | INFERENCE (identical encodings; 1ee8's shape) | `pu.GSET_SHIFT_WORDS` | `shl_3c57_off`: the five vector probes STOP 3c57 |
| 3c5d | cond alf_sign on 3c5c's latch: the result's bit 31. W1f is 10000 on the probes, so it is false | name HELD-SOURCE, reading INFERENCE | `pu.ALF_LATCHED` + alf_sign | `alf_sign_poison`: the five STOP 3c5e (COND_UNKNOWN) |
| 3c5e | MDR1 := select d EM1 18 = W18 (3c58 saved MDR1 there), beside a JMPF a. Rassy's jmpf/9 arm a (2b15-2b22) prints its target with long/4, as arms 6 and e do, so EM1 is free | HELD-SOURCE (arm a), INFERENCE (W18) | `pu.LONG_JMPF_W`, `LONG_EM1_FREE_W_WORDS` | `long_em1_free_w_3c5e_off`: the five STOP 3c5e (select d EM1 18) |

`vect2`, `tail_vect2`, `listx_tail_vect2` and `vect2x` now run to the
end. Past the enqueue of the last element's goal ({COD, 210}(element 1's
variable, a new input cell)), the merger loop takes element 0 and binds
its variable to the input cell f200000c (`vect2`: {REFo, f200000c};
`vect2x`: {REFx, ..}).

**vect2x_cellvar, the open layout item: the firmware decides it; pimm.py
is NOT changed in this step.** With the element cells {UNDF} in place
(pimm.py's layout), the firmware takes another route at 3df7 (3e12 for
3e00). It makes element 0 a REFx to the new GOAL record e0004f48 and the
goal's a1 the input cell itself, then stops at 1965 (CCF: a write of MDR1
read from memory never written). That is not a coherent merge. With the
firmware's own layout (`vect2x`: each element is {REFo, variable cell},
what the held write_variable 3195-3199 writes, U1's 'indirect'), it runs
to the end. So in the firmware's layout an element holds a reference to
a separate variable cell, in vectors as in conses ("the firmware never
holds a variable in a cons cell", the merger replacement). A scratch
trial moved pimm.py's `i_write_variable` / `i_write_marked_variable` to
that layout. u3e_ipl then failed at instruction 4 (write_marked_variable:
the harness's 'indirect' projection would have to go). Every other
quick check passed, the psi tests included (31 of 33; the other failure
was the STATE file, stale by design during the trial). It is left as the next step's
decision, together with what set_vector_element copies.

**Bluespec and re-diff.** bsv/PimKl1Pu.bsv mirrors the rules: dpt_ir is a harness poke (SREG 63, OURS number), 0e36, 3c57 / 3c5c, 3c5e (JMPF a), alf_sign. The lockstep passes, 16 runs, with pokes re-pinned (one dpt_ir poke per instruction). The sweep has 17 more stops, the ipl reaches its set-up stop, and coverage moved 871 -> 876. Injections `dpt_ir_as_ir` (ipl, ipl_end_word at 31ca) and `alf_sign_inverted` (sweep at 1079) are caught. Only the sweep checks the merger-probe words, because no pinned lockstep run reaches them. `inject_rediff` vs c89c575d: 344 re-run, 0 lost, 0 gained, 13 added, 121 changed (pins that moved: the merger probes no longer stop at 0e36 / 3c57, and the ipl stop moved), 0 removed.

## U3e, fifteenth step: write_variable in the firmware's layout, the 23:FC float guards, on to hash (2026-12-03)

**ipl: 388 -> 415 of 1,157 matched, 19,263 -> 19,352 held words. STOP
417 `hash`**: no set-up form. The firmware's own hash function (entry
`26e1`, which runs into `shift_left` at `26f1`) is held. `pimm.py`'s is
PDSS's `blt_b_hash` (OURS: "PIM/m's own function is lost with the
firmware", its comment). Running `26e1` would need `pimm.py` to take the
firmware's function, which would move every hashed table PIMOS builds.
That is a decision for the owner, so the step stops here.

**Part 1: `pimm.py`'s write_variable in the firmware's layout.** The
fourteenth step decided it from the held words (vect2x_cellvar). Its
evidence is that `write_variable` (3195-3199) pops a cell off R19, makes
it {UNDF, 0}, and writes {REFo, cell} at the structure pointer and in
x. `write_marked_variable` (entry 3197) leaves {REFx, cell} in both
places: element and register are both marked (run by `check_pu.py`,
scratch probe). `pimm.py` `i_write_variable` /
`i_write_marked_variable` now do the same: `new_var()`, then the
reference in the element and in r[x] (HELD-SOURCE). The Bluespec core
mirrors it: `bsv/PimmStages.bsv` write_variable asks `gbox.newVar` and
writes in `var1`.

| what | change | label | injection: OBSERVED |
|---|---|---|---|
| `check_pu.py` write_variable, write_marked_variable | no longer declare 'indirect': compared directly | HELD-SOURCE | `wv_old_layout` (`pimm.py` back to the old layout): both cases FAIL (heap e0010100 08:00000000 vs 06/07:f2000000) |
| `u2_append.compare` | `DECLARE_INDIRECT` / `declare_indirect` removed (injection `no_indirect_decl` REMOVED). In its place `wv_pair_first`: the register's pointer pairs the new cell first, as u3_goals' REG_PAIR_FIRST does for put_variable (the order of the compare) | OURS (the harness) | `wv_pair_first_off`: FAIL 6 write_variable (heap f2000000: firmware wrote, `pimm.py` no write) |
| `u3_goals` 'read_indirect' | re-cut: only the element re-stamped MRB on in place (the firmware's write on a shared read; `pimm.py`'s taken marks the copy). The 'reg' half and its carried form are gone (`CARRY_READ_INDIRECT`, injection `read_indirect_carried_off` REMOVED) | OURS projection | `read_indirect_undeclared`: FAIL 37 (heap e0008030) as before |
| `u3_goals` 'sp_step_indirect' | removed (injection `sp_step_indirect_off` REMOVED): the element cells now pair, and 'sp_step' covers 355 | | |
| `u3e_merger.py` vect2x_cellvar | kept, pinned STOP 1965: the layout no model writes now, as evidence | | |

On the `pimm.py` side, only heap and trace-length pins moved, and both
models moved together:

- The PIM/m lockstep (`bsv/run_pimm_lockstep.sh`) has 37 tests whose
  trace-line pins grew, one M line per new variable cell. Examples are
  asf 2563 -> 2573, link 8604654 -> 8671098 and scsi 1546 -> 1547. Each
  is listed in its `lockstep_*.py`. The pimm.py and Bluespec traces
  were identical in every test, and 23 tests did not move.
- `ref_scsi.py`'s heap counts grew. The wire counts are unchanged.

These were unchanged:

- the psi tests (MENDELS, kl1graph, tutorial: quick_checks PASS);
- the MENDELS tape, re-recorded from the 2026-12-03 PROMPT.pkl: 251
  exchanges, byte for byte identical to `psi/mendels_tapes/doc.json`;
- `ifs_sweep --check` (66 rows), m1-m4, `test_jtoa` and the other
  `ref_*`.

The u2 / u3 / u3d
matched counts are unchanged, and u3e stays at 388 on this part alone.
`set_vector_element`'s OURS rule "an element cell that is itself an
unbound variable is never overwritten; that copies" now meets such a
cell only from other writers (`report`'s cons cdr, OURS). It was not
re-examined against the held routine: open.

**Part 2: the 23:FC float guards (35e8), read with rassy.** The held
decoder `pimmutil##rassy` `basic_mode/4` was run on 35e8-35ff,
3625-3648, 367f-36ad (the twelfth step's OURS runner, scratch: a hex
printer for `convert_to_hex_atom/2`, and shifts and and/or on the
unsigned word). Instruction 390 is 23:FC with x = 3. The decode
table names the entry `integer_to_floating_point`, but 23:FC is the
f_r_r(F) family, F in the x field (`docs/float.md`, `kbndis`). So
390 is `floating_point_not_less_than` A4, A11, with A4 a string and
A11 0.0 (`put_constant` 389).

| word | rassy | reading |
|---|---|---|
| 35e8 | wait_mdr2, sc2 4 -> yr, mdr2 1E shift_right_32m, cond(zero) | YR := 4; COND := (MDR2 >> 2) = 0: F < 4, a compare |
| 35e9 | wait_mdr2, wr1a, mdr2 + 0; JMPF 1 to 3625 if not COND | W1a := F; the conversions (F 4, 5) go to 3625 |
| 3625 | wait_mdr2, mdr2 - yr, cond(zero), set_exsw00 | F - 4 (not run) |
| 35ea | (wait_mdr1, mdr2), wr18 := mdr1, mdr2 := @(r3), cond(tag(mdr1 = 48)) | W18 := A[y]; MDR2 := A[z] loaded by the routine; COND := A[y] is FLTo |
| 35eb | wr19 := mdr2, xr := ap, JMPF 8 | XR := R11 (the alternative clause) |
| 35ec | @(r3) := mdr2; jump 36a7 | A[z] written back as it is |
| 36a7 | pc := xr, pipeline_cancel | R04 := the alternative: the guard fails |

| rule / form | label | where | injection: OBSERVED |
|---|---|---|---|
| `setup.FORMS['integer_to_floating_point'] = 'f_r_r'`: MDR1 := A[y] (dereferenced: NOT discriminated, a string held directly), MDR2 := {INTo, F}. Support: 35e8 / 35e9 / 3625 wait on MDR2 and compare it with 0 and 4; 35ea takes MDR1 as the first operand and loads A[z] itself, so the S stage's MDR2 is not A[z]. F is discriminated only as "under 4". The float arithmetic 3625-3648 (prior at 3634, the unpack 367f / 368d) is NOT run | INFERENCE (rassy names HELD-SOURCE) | 390 | `frr_form_off`: STOP 390 'no set-up form'; `frr_f_as_y` (MDR2 := A[y]): STOP 390 at 3625 (MCF EM1 0a) |
| `otherwise` (entry 1c00, nano-code all zero but EMO2 7): no set-up | OURS, with support | 391 | `otherwise_form_off`: STOP 391 |
| `pu.RULES['jmpf2_tdar5']`: a JMPF 2 case_branch ORs a five-bit TDAR (base & 31 & TDAR clear). Before, a TDAR over f raised. The TGT column switch_on_non_vector takes (TDPF 4, column 3) holds even codes 02-1c (STRGo / STRGx -> 16); 2416 / 2417 are 2404 / 2405 word for word, the non-vector row | INFERENCE (held words) | 413 (a string) | `jmpf2_tdar4`: STOP 413 at 2401 |
| `pu.RULES['sc2_dpt_ir_pull']`: SC2F 3 with WRBF clear = rassy's `dpt_ir_pull` (sc2f/8 key 3). The instruction's second cell goes into IR at the commit, so 24ba's `/(ir, s16)` takes the label from it. switch_on_non_vector's label is its second cell (kbndis r_r_c16_i). This is not a bus read | name HELD-SOURCE; meaning INFERENCE | 413 (2417) | `dpt_ir_pull_off`: FAIL 413, R04 e000398d (the first cell's low half 400) against `pimm.py`'s e000358f |

**Bluespec.** `bsv/PimKl1Pu.bsv` mirrors both rules. The JMPF 2 check
is `base[4:0] & TDAR[4:0]` with TDAR at most 31. On SC2F 3 with WRBF
clear, IR := dptIr at the commit (stop bit 6 when no cell is poked,
as SC2F 2). `u4_lockstep.REASONS` maps the ref's 'SC2F 3 (dpt_ir_pull)'
to bit 6. The lockstep pins moved:

- ipl: 36,400 -> 36,489 words, 2,085 -> 2,223 pokes, no PU stop.
- sweep: 21,161 -> 21,108 records, 2,394 -> 2,447 stops. The 53 more
  stops are SC2F 3 words with no instruction cell, as SC2F 2's are.

Coverage 876 -> 890, in pu.py and in the Bluespec PU. Bluespec
injections: `dpt_ir_pull_kept` is caught (ipl at 24ba, IR 400 vs 2), and
`jmpf2_tdar4_bsv` is caught (ipl at 2401, bsv #81).

**Injections re-run** (`tools/inject_rediff.sh 05516519`): 352 injections re-run vs 05516519: 0 lost, 0 superseded, 0 gained, 128 changed, 7 added, 5 removed (caught in both 328; uncaught in both 24). The 7 added are `wv_old_layout`, `wv_pair_first_off`, `frr_form_off`, `frr_f_as_y`, `otherwise_form_off`, `jmpf2_tdar4` and `dpt_ir_pull_off`. The 5 removed are the declarations this step made dead: `no_indirect_decl`, `read_indirect_carried_off`, `sp_step_indirect_off`, and `sp_set_reused_off` / `sp_set_fresh_off`. Those last two were LOST on the first rerun: with sp past each write_* cell, the new structure no longer lies at the old sp. The forced sp compare is kept, since it is stricter. The script exits 1 whenever anything is REMOVED. The 128 changed are still caught, with their message text moved (matched counts and stops).

## U3e, sixteenth step: the firmware's hash, and on to set_vector_element (2026-12-03)

**ipl: 415 -> 427 of 1,157 matched, 19,352 -> 19,421 held words. STOP
429 `set_vector_element`** (no set-up form). Owner decision 2026-12-03
("Do recommended"): `pimm.py` adopts the firmware's hash.

**Finding: the firmware's hash is PDSS's.** The fifteenth step expected
the held function to differ from `pimm.py`'s (PDSS's `blt_b_hash`,
then labelled OURS, "lost with the firmware"). Run on `ref/pu`, the
held routine gives the same value on every input `pimm.py` already
hashed: every tag `pimm.py` accepted, vectors of 0-6, strings of 0-3
words with four descriptor top bytes, and 1,000 seeded random strings
(0 to 4,095 words, MRB on and off; a scratch run of 3,000 more, seed 7,
agreed too). So no hash value `pimm.py` computed before moves, and no
pin moves with it: the PDSS goldens, the PIM/m lockstep trace pins,
the scsi pins, the psi pins and both MENDELS tapes are unchanged
(checked: see the commit). PROMPT.pkl's PIMOS heap was built with the
same function, so it needs no rebuild.

The routine, decoded with the held `pimmutil##rassy` `basic_mode/4`
(the twelfth step's OURS runner) and run on `ref/pu`:

| words | rassy (HELD-SOURCE) | reading | label |
|---|---|---|---|
| 26e1 | `wait_mdr1`, `@(r1)` -> `mdr1`, `cond(tag(@(r1) = 6) / 5)` | MDR1 := A[x]; COND := A[x] is a REF | reading INFERENCE |
| 26e2 / 26c0 | to 26c0 -> 0d87 on COND | the REF arm: a dereference subroutine | NOT run: STOP 0d95 (ADF 3) |
| 26e3 / 26e4 | `wr11 := mdr1`, `case_tag_setup(mdr1, 4)`; `@(r3) := mdr1` | W11 := X; NewX := X; branch on X's tag | rassy; the table run per tag |
| 26c2 | `@(r2) := mdr1`, `to_DST(0)` | Value := {INT, X's value}: INT, ATOM, FLT | run, = PDSS |
| 26c4-26c5 | XR := 1, YR := 0; `@(r2) := xr reverse_sub yr` | Value := -1: a list | run, = PDSS |
| 26c6-26d3 | `@(r2) := 0` / XR := n, `@(r2) := xr` | Value := n for VECTn | run, = PDSS |
| 26d4-26e8 | `mar1 := wr11`, `read(++mar1)`, `cond(tag(mdr1 = 13))`, `read(mar1, mdr2)`, `@(r2) := mdr2` | a long vector: Value := its first length cell (the cell `pimm.vsize` reads; lengths 9/8 give 9) | run, beyond PDSS; ADOPTED |
| 26d6, 26e9-26f6 | `mdr1 / (mdr1, 24)` cond zero; `mar1 := xr + yr`; `mdr1 shift_right_32m 10`; `>> 24`; `mdr1 shift_left 1`; `shift_right_32m 11`; `shift_right_32m 9`; `@(r2) := xr + yr` | h := the descriptor's low 24 bits; h += a + a >> 16 + a >> 24 + b << 1 + b >> 15 + b >> 23 (a the first word, b the last); no word: 26f7, Value := 0 | names HELD-SOURCE; shift_right_32m as 32 - b (U3); shift_left at 26f1 INFERENCE (GSET_SHIFT_WORDS); = PDSS term by term |
| 26dc-26de, 26e0 | `cond(tag(wr11 = 39 / 38 / 56))`, then `@(r2) := 0` | Value := 0 for a module (27), a code (26), a shoen record (38) | run, beyond PDSS; ADOPTED |
| 26d8-26d9 | XR := 3; `@(r2) := xr` | Value := 3 for an extended float (3e/3f) | run; NOT adopted (`pimm.py` has no EXFLT) |
| 26da, 26df | 26da = 26c2 word for word; 26df `cond(tag(dr = 45))` | Value := X's value for 08-0d, 20-25, 28-2f, 32-37, 39-3d | run; NOT adopted: 26df's CNDF a reads S1 select 0, which is DR only at DR_WORDS (`pu.py` reads 0 here); none is KL1 data `pimm.py` hashes |

| rule / form | label | where | injection: OBSERVED |
|---|---|---|---|
| `setup.FORMS['hash'] = (None, None)` (nano-code DFF 3, ODPF 0, EMO2 9): no set-up; 26e1 loads A[x] itself | OURS, with support | 417 | `hash_form_off`: STOP 417 'no set-up form' |
| `pu.GSET_SHIFT_WORDS` + 26f1 (`yr := mdr1 shift_left 1`) | INFERENCE (as 4d3d) | 417; `check_hash.py` | `hash_shl_off`: STOP 417 at 26f1 (u3e_ipl); STOP 26f1 in 5 check_hash cases and 898 of its 1,000 strings (the 102 others have no word) |
| `pimm.py` `i_hash`: the firmware's arms (above); the long vector and 27/26/38 adopted | HELD-SOURCE (executed) | `check_hash.py` | `pimm_b_shl2` (b << 2): FAIL tags 0e/0f, the 3 string shapes, 898 strings; `lvec_second` (the second length cell): FAIL 'lvect 9/8' only; `code_value`: FAIL tag 26 only |
| `u3_goals.DEREF_GUARD_OPS`: `declare_col_free` and `declare_deref_reg` also cover `switch_on_non_integer` (422: A0 = {REFo, c}, c the hash code bound by 418's get_value; the firmware frees c onto R19 and leaves the integer in A0) | OURS (projections, as for the other guards) | 422 | `soni_deref_undeclared`: FAIL 422 (reg 0, heap f2000011: firmware writes only) |
| `setup.FORMS['integer'] = ('s_tag', 'x')` (ODPF 6, OS1F 4, immediate INTo, as switch_on_non_integer's) | OURS, with support (3ac1 the match row, one word) | 424 | `integer_form_off`: STOP 424 |
| `setup.FORMS['and'] = ('s_odpf3_xy', None)` (less_than's nano-code but DFF 2) | INFERENCE (as less_than) | 425 (the hash code and the pool's mask) | `and_form_off`: STOP 425 |

`set_vector_element` (entry 5007, DFF 3) was tried as `('x', None)`:
the routine stops at 501a (ALF 2 EM2 0, `tag_to_value` of the vector
pointer, the 0b6c reading), and with that word-scoped, at 501b's JMPF 8
(bit 26 with a tag compare: not decided). Neither was taken; the stop
is the set-up form.

**`ref/pu/check_hash.py`** (new; in `run_tests.sh` and `quick_checks.sh`,
1.3 s; its injections in `tools/inject_rediff.sh`): `hash 0, 1, 2` on
`ref/pu` from the held entry against `pimm.py`'s `i_hash`, from the same
registers and memory. Pinned: 62 tags (29 the same, 33 loud in `pimm.py`
with the firmware's value pinned), 13 shapes the same, the REF operand's
stop 0d95, 1,000 seeded strings the same.

**Bluespec.** `bsv/PimKl1Pu.bsv`: 26f1 joins the shift_left words. The
U4a pins moved: ipl 36,489 -> 36,558 words and 2,223 -> 2,290 pokes, no
PU stop; sweep 21,108 -> 21,109 records and 2,447 -> 2,446 stops (26f1
runs); coverage 890 -> 914 in both (26e1-26e4, 26d6, 26e9-26f6, 0940,
32e1, 3ac1, 3b08-3b09). Injection `hash_shl_bsv`: ipl and the sweep
FAIL at 26f1 (bsv #35). `bsv/PimmStages.bsv` `op_hash`: the long vector
through the vector box (`XBHashL`), 0 for COD, MOD and SHREC. New
lockstep `ref/pimm/lockstep_hash.py` (3 parts, 297 trace lines
identical): the short arms, a long vector of 8, a code, a module and a
SHREC cell. Bluespec injections (planted, restored by cp + cmp): `bHashL`
writing 0 FAILs part 'long vector' at line 49 (R 3: 8 vs 0); COD / MOD /
SHREC giving their value FAILs part 'code, module, shoen record' at line 18.

**Unchanged (checked):** the PIM/m lockstep's other tests, `ref_scsi`,
the psi tests (quick_checks PASS, 35), and both MENDELS tapes re-recorded
live from the 2026-12-03 PROMPT.pkl: `doc.json` 251 exchanges and
`execute.json` 324 exchanges, each byte for byte identical.

**Injections re-run** (`tools/inject_rediff.sh 72199b54`): 359 injections
re-run vs 72199b54: 0 lost, 0 superseded, 0 gained, 126 changed, 9 added,
0 removed (caught in both 335; uncaught in both 24). The 9 added are the
five u3e_ipl and four check_hash injections above. The 126 changed are
u3e_ipl injections still caught, their message text moved (the pinned
counts and stop).

## U3e, seventeenth step: set_vector_element on the held words, and on to put_marked_value (2026-12-04)

**ipl: 427 -> 554 of 1,157 matched, 19,421 -> 20,310 held words. STOP
557 `put_marked_value`** on a REFo (its own-tag row, entry 3278, not run:
`setup.ODPF0_OTHER_ROW`, the open item since the seventh step).

**set_vector_element (429), read with rassy.** The held decoder
`pimmutil##rassy` `basic_mode/4` was run on 5007-503f and 0d87-0d95 (the
twelfth step's OURS runner, scratch). Instruction 429 is
`set_vector_element` A4, A0, A1 then A0, A1 (Old, V1): a long vector
{1e, e0004803} (header {VDESC, body}, n, n), index 83b, New a REF.

| words | rassy (HELD-SOURCE) | reading |
|---|---|---|
| 5007 / 5008 -> 0d87 / 0d88 | call 0d87: `@(r1)` -> mdr1, `(mdr1, mar1)`, `cond tag(@(r1) = 6) / 5`; 0d88 the same on `@(r2)` | the routine dereferences A[x] and A[y] itself: no S-stage set-up |
| 5009 | `wr12 := mdr1`, `mar1 := wr11`, to 501a | W12 the index, MAR1 the vector |
| 501a | `tag_to_value(mar1)` -> mdr2, `yr := F`, `cond tag(mar1 = 30) / 5` | MDR2 := the tag; COND := a long vector (1e/1f) |
| 501b | `mdr2 and yr`, `cond tag(mdr2 = 28) / 2`, JMPF 8 CNDF f, EM3 7 | goto 5022 on 501a's COND |
| 5022-5026, 502c | `read(++mar1)` the two length cells, `xr - mdr2`, `cond carry` | the bound check: index - length, carry = out of bounds |
| 502d-502f, 4d70 | `mar1 := mar1 + xr` (body + index), `read(mar1, mdr1)` | the old element |
| 500a-500e, 5032-5033 | 500b `dpt_ir_pull` (WRBF set: DSTF prints `wr17`), 500d `@(r0) := `, 5033 `write(mar1, mdr2)`, 500e `@(r1) := mdr1` | the second cell's w4 / w5: Old into A[w4], New written in place, V1 := V into A[w5] |

`pimm.py` writes in place too (the vector reached with every MRB off), so
429 matches with no declaration.

| rule / form | label | where | injection: OBSERVED |
|---|---|---|---|
| `setup.FORMS['set_vector_element'] = (None, None)` (DFF 3, ODPF 0, EMO2 14): 5007 / 5008 dereference their own operands | OURS, with support (rassy); `(None, None)` vs `('x', None)` NOT discriminated (0d87 loads MDR1 itself) | 429 | `sve_form_off`: STOP 429 'no set-up form' |
| `pu.TAG_TO_VALUE_WORDS` + 501a | INFERENCE (as 0f32, 0b6c); its value NOT discriminated (the long arm overwrites MDR2 at 5026; only presence) | 429 | `sve_ttv_off`: STOP 429 at 501a |
| `pu.JMPF8_GOTO_CNDF` + f: JMPF 8 'goto if cond' with CNDF f, COND the word before's | HELD-SOURCE kind (rassy arm 8), timing INFERENCE; 501b's own CNDF f condition is not tested on this path | 429 | `jmpf8_cndff_off`: STOP 429 at 501b |
| `pu.CND1_WORDS` + 502c: carry (a >= b) | INFERENCE (as 2981, 1e7e) | 429 | `sve_cnd1_borrow`: STOP 429 at 1927 (the exception path) |
| `pu.PULL_WRBF_WORDS = {500b}`: SC2F 3 is the pull with WRBF set too | HELD-SOURCE name (rassy `sc2f/8` @24b7 keyed on SC2F alone, key 3 `dpt_ir_pull`; printed for 500b); census: 67 SC2F 3 words, 15 WRBF set, none with an S2 destination; INFERENCE, word-scoped | 429 | `pull_wrbf_off`: FAIL 429 (Old / V1 written to A16 / A4, the first cell's fields) |
| `setup.FORMS['put_vector_3'] = (None, None)`: 3201 calls 3331 (put_vector_4's 3334 one earlier), 3202 `@(r1) := mdr1` to_DST(22) = VECT3o | OURS, with support (rassy) | 449 | `pv3_form_off`: STOP 449 |
| `setup.FORMS['b_add'] = ('x', None)`: b_subtract's nano-code exactly | OURS (as b_subtract) | 455 | `badd_form_off`: STOP 455 |
| `setup.S_MATCH_DIRECT_MRB = 1`: the immediate's tag held directly, MRB on (472, switch_on_non_list on {LISTx, ..}): S_CHAIN_ROW's code with no pointers, SRP false, COL false: row 1 (3304 re-stamps LISTx, then 3301) | INFERENCE (as S_DIRECT_MRB_ROW and S_MATCH_MRB_ON) | 472 | `match_direct_mrb_off`: STOP 472 (row UNKNOWN); `match_direct_mrb_row0`: STOP 472 at 3309 (CCF) |
| `setup.FORMS['new_atom'] = (None, None)` | OURS, with support: 1e40-1e47 read the supply cells, 1e44 writes `@(r1)` | 475 | `new_atom_form_off`: STOP 475 |
| `u3e_ipl.ATOM_SUPPLY`: (10 : 68) = {ATOM, the next atom}, (10 : 69) = {INT, the count left} | meaning INFERENCE (rassy: 1e40-1e42 form a0000068; 1e43 / 1e44 read them, A[x] := the atom, cond tag ATOM; 1e45 count - 1 zero; 1e46 / 1e47 write count - 1 and atom + 1; `supply_atom_number`, 1e5c-1e66, forms the same a0000068 from its two integers); VALUES OURS: pimm.py's NEW_ATOM0 (its own OURS counter), so the atoms at 475 and 492 agree BY CONSTRUCTION; the count 2^24 - NEW_ATOM0. No held source gives them (`csp_system_address_table` names (10 : N) for N = 0-36, 45-67, 72-75, 79, 159, 160, 192 decimal; PIMM.PARAM has 70-d3 only) | 475, 492 | `atom_next_off`: STOP 475 at 1e44; `atom_next_plus1`: FAIL 475; `atom_count_one`: STOP 475 at 1e4a (the exhausted arm, not run): the count only as "more than one" |
| `u3_goals.declare_atom_supply`: the two writes, (10 : 68) = {ATOM, A[x] + 1}, (10 : 69) = 2^24 - that; pimm.py's counter writes no cell | OURS projection | 475, 492 | `atom_supply_undeclared`: FAIL 475 |
| `u3_goals.CARRY_SUSPEND`: the read_single difference (thirteenth step) carried into a suspension: the record's argument cell, and the variable's hook MRB off (the noting reference's, 1c80 / 1c81) where pimm.py's is HOOKx | OURS projection of the open pimm.py gap | 470 | `suspend_carried_off`: FAIL 470 |
| `u3_goals.DECLARE_WAKE_MERGER`: the merger's copying arm reached by a wake (484, get_bound_value binds a variable a goal waits on to the message list) or a plain get_bound_value (501, the next message): prepair_merger before the compare, declare_merger_unify after (its 'firmware wrote' form too). Both traces run 3d92 (the copying arm's, u3e_merger 'listx'), not 3cff (the reuse arm's) | OURS projection (as merger_mrb) | 484, 501 | `wake_merger_undeclared`: FAIL 484 |
| `u3_goals.declare_read_deref` / `READ_DEREF`: read_variable on an element {REFo, v}, v bound (530, the copied cons's cdr): the refo row (34a0-34a2, 3498-3499, 3448) makes x := v's value, the element := it in place, v back on R19; pimm.py's read_variable does not dereference (its own comment) and marks: x := {REFx, v'}. Declared when v' (paired) holds the same value; the register difference carried (same_carried) | OURS projection | 530, 540 | `read_deref_undeclared`: FAIL 530; `read_deref_carried_off`: FAIL 540 (set_value's argument) |
| `u3_goals.declare_r19_refill`: R19 ran out (543, set_variable) and the held refill ran (318c-3190 -> 3378-337a, 3365-336a: 16 cells off R1f, {VECT0x, next}, nil-ended, one more nil at the new R1f, R19 := {REFo, the first}). pimm.py has no free list. When it runs is set by the OURS seed (`check_pu.seed_lists`); R1f's tag also goes 06 -> 11 (not compared) | OURS projection (as declare_refill for R1b) | 543 | `r19_refill_undeclared`: FAIL 543 |

**Bluespec.** `bsv/PimKl1Pu.bsv` mirrors 501a (TAG_TO_VALUE_WORDS), 502c
(CND1_WORDS), CNDF f in the JMPF 8 goto and the pull at 500b with WRBF
set. U4a pins moved: ipl 36,558 -> 37,447 words and 2,290 -> 2,993 pokes,
no PU stop; sweep 21,109 -> 21,113 records and 2,446 -> 2,442 stops;
coverage 914 -> 985 in both (`pu_coverage.py`, `u4_lockstep.py`).

**Open.** The read_single gap (`pimm.py` marks a list's element, PDSS
`read_car` and the firmware do not) now has three carried projections
(argv / record cells, picks, and the suspension with its hook's MRB);
fixing `pimm.py` instead would move PDSS goldens and tapes (an owner
decision, not taken). `supply_atom_number`'s writes to (10 : 68) /
(10 : 69) (1e5c-1e66) were read, not run: running them may settle
`docs/pimm_semantics.md`'s open question (is X a block's first number or
its end).

**Injections re-run** (`tools/inject_rediff.sh 0da953c8`): 368 injections
re-run vs 0da953c8: 0 lost, 0 superseded, 0 gained, 131 changed, 19 added,
0 removed (caught in both 344; uncaught in both 24). The 19 added are the
u3e_ipl injections above; the 131 changed are u3e_ipl injections still
caught, their message text moved (the pinned counts and stop).

## U3e, eighteenth step: the firmware's single-reference collection, and on to wait_value (2026-12-04)

**ipl: 554 -> 1,007 of 1,157 matched, 20,310 -> 22,486 held words. STOP
1012 `wait_value`** (no set-up form). The held words were read with
`asm/mekbn.py --rtl` / `--dis` (field names as rassy's where earlier steps
took them from it).

**What the held code does that pimm.py does not.** A REFo (MRB off) is the
only reference to its cell, so a routine that reads through it gives the
cell back to the one-cell free list R19 (cell := R19's old word, R19 := the
cell) and keeps the value reached: `put_marked_value` (3278-327b) and
`set_marked_value` (32ba-32bc) walk the chain, freeing each cell;
`set_vector_element`'s own dereferences (0d87 -> 0dcf / 0d95 for A[x]; 4d70
-> 0df0 -> 0e0b / 0dfb for the old element) and `b_add`'s (2928 -> 2979 ->
0ce0-0cef) do the same. `pimm.py` has no collection: it marks the reference
(TR-248 sec. 6) and keeps it. Every such difference is declared below as an
OURS projection, and the (firmware value, `pimm.py` reference) pair is
carried where the value is copied on (`u3_goals.PMV_DEREF`: 574 set_value,
584 an enqueue record cell, 601 a pick's A1, 951 put_value, 999 Old).

| rule / form | label | where | injection: OBSERVED |
|---|---|---|---|
| `setup.ODPF0_OWN_ROW`: put_marked_value's own row, the entry 3278, MAR1 := A[y]'s pointer (tag 00), MDR1 STALE, TDAR None | INFERENCE (3278 pushes MAR1 on R19 and reads [MAR1]; 3279 links, CNDF 9 REFo; 327a case_tag_setup mdr1 2 and branch back on a REFo; 327b case-branches to 3260, 3262 for an integer); MDR1 NOT discriminated; 557 is `put_marked_value 0, 0` (x = y): which of 3279 / 327a writes A[x] NOT discriminated | 557 | `pmv_own_row_off`: STOP 557 (the old raise); `pmv_own_mar1_stale`: STOP 557 at 3278 (MAR1 STALE) |
| `u3_goals` PMV_REFO_ROW: the freed cell (declare_col_free), the registers = the end of pimm.py's chain (declare_marked_carried; x and y join CARRIED), the pair carried (CARRY_PMV_REFO) | OURS projections | 557, 574, 584, 601 | `pmv_refo_free_undeclared`: FAIL 557 (heap f200000b); `pmv_refo_regs_undeclared`: FAIL 557 (reg 0); `pmv_refo_carried_off`: FAIL 574 (argv[2]) |
| `pu.ADF3_WORDS` + 0d95 (MDR1, MAR1 := MAR2, the value reached) | rassy adf/2 name (HELD-SOURCE), word-scoped | 610 | `adf3_0d95_off`: STOP 610 at 0d95 |
| `pu.CANCEL_KEEP_MAR2_WORDS` {0dcf, 0dc2}: CCF 0f 'cancel' leaves MAR2 | INFERENCE; the bit reading's `read ++ mar2` is discriminated (vector + 1); 0dc2 by check_hash's REF case, which now runs to its end and equals pimm.py (pin 'stop 0d95' -> 'same') | 610; check_hash REF | `cancel_keep_mar2_off`: STOP 610 at 501b (u3e_ipl), REF got stop 26e3 (check_hash); `cancel_step_mar2`: STOP 610 at 5029 (a read never written) |
| `u3_goals.COL_FREE_OPS` {set_vector_element, b_add} and COL_FREE_WHOLE_HEAD (the link is R19's old word whole: 0dcf leaves R19 {VECT1o, ..}, 0cef {REFo, ..}; R19's tag is not compared) | OURS projections | 610, 636 | `sve_col_free_undeclared`: FAIL 610 (heap f2000010); `badd_col_free_undeclared`, `col_free_whole_head_off`: FAIL 636 (heap f200000f) |
| `setup.ODPF2_OTHER_ENTRY` / `ODPF2_OTHER_DEREF`: an ODPF 2 entry (b_add) on another tag (REFo): the entry, MDR1 := A[x] dereferenced, COND false, so 2928's JMPF f calls 2979 (MAR1 := A[x]; 0ce0 frees the chain) | INFERENCE (0ce0-0cef write no MDR1 and 2929 adds MDR1: the value must be there); scoped to REFo | 636 | `odpf2_other_off`: STOP 636 (the old raise); `odpf2_other_deref_off`: FAIL 636 (reg 0: the pointer + 1) |
| `pu.J1_CNDF_WORDS` + 297a: the return word's CNDF 8 forms COND (A[y] INTo), as 2928's (297a repeats 2928's data part exactly) | INFERENCE (as 1ef6) | 636 | `j1_cndf_297a_off`: STOP 636 at 1927 (the exception path) |
| `setup.FORMS['wait_vector_N'] = ('s_tag', 'x')`: wait_list's entry 39e0 and nano-code, the immediate VECTko | OURS, with support | 898 | `wvn_form_off`: STOP 898 |
| `setup.FORMS['otherwise'] = ('label', None)`: suspend's form; 1c02 jumps to suspend's 1c08, which stamps MDR1 COD as cell 12 | INFERENCE | 931 | `otherwise_label_off`: FAIL 931 (cell 12 {COD, f2000001}) |
| `u3_goals.OTHERWISE_SUSPENDS`: otherwise that suspends (pimm.py writes a SUSPENDED record) compared as a suspend | OURS (the compare's choice) | 931 | `otherwise_suspend_off`: FAIL 931 (the record's cells) |
| `pu.DEREF_RUN` + 'refx': read_variable's 349c row (follow without freeing; 3472 x := {REFx, the variable}) | INFERENCE (as the row order is) | 940, 941 | `deref_refx_off`: STOP 940 at 34a1 |
| `setup.FORMS['set_marked_value'] = ('s_odpf7', 'y')`: ODPF 7 (its only user), one start, MDR1 := A[y], MAR1 := R10 + x, COND := A[y] is REFo | INFERENCE (32b8's goto on the S stage's COND to the walk 32ba; 32b9's 32a0 table writes [MAR1], the argument cell); the goto vs falling to 32a0 (whose REFo row also reaches the value) NOT discriminated by pimm.py's values, only by the freeing | 946 | `smv_form_off`: STOP 946; `smv_cond_off`, `smv_cond_inverted`: FAIL 946 (32a0's path: the value, no free, undeclared); `smv_mar1_off`: STOP 946 at 32c2 |
| `pu.JMPF8_CTS_WORDS` {32b8, 32bc}: JMPF 8 'goto if cond' in a word whose CNDF 7 is a case_tag_setup (the only two in image 2) | HELD-SOURCE kind (rassy arm 8), INFERENCE | 946 | `jmpf8_cts_off`: STOP 946 at 32b8 |
| `u3_goals.declare_set_marked` (argv[x] against pimm.py's A line; on the walk, the value against pimm.py's marked reference, carried) | OURS projection | 946, 951 | (as `pmv_refo_regs_undeclared`) |
| `pu.LONG_EM1_FREE_W_WORDS` + 0e0b (W1d := MDR1, as its sibling rows 0e03-0e07) and + 3443 (MAR1 := W1d, as 3452) | INFERENCE (as 3452) | 999, 1009 | `long_em1_free_w_0e0b_off`: STOP 999 at 0e0b; `long_em1_free_w_3443_off`: STOP 1009 at 3443 |
| `u3_goals.declare_sve_old_deref`: the R19 chain of cells freed in one instruction (each a REFo's target), Old = the end of pimm.py's chain (the end's MRB as the carried 'mrb') | OURS projection | 999 | `sve_old_deref_undeclared`: FAIL 999 (two freed cells, reg 0) |
| `u3_goals.READ_DEREF_KEPT`: read_variable on {REFo, v}, v holding an MRB-on value: row 3 (3443 -> 3455) gives v back (R19 as it was, [v] the value again), the element := the value in place | OURS projection (as READ_DEREF) | 1009 | `read_deref_kept_off`: FAIL 1009 |

**Bluespec.** `bsv/PimKl1Pu.bsv` mirrors the pu.py rules (0d95 in ADF 3,
0dcf / 0dc2 cancel keeping MAR2, 297a's CNDF, the refx dereference code,
32b8 / 32bc, 0e0b / 3443); the set-ups reach it as pokes. Lockstep: no word
differs; pins moved: ipl (37,447, 0, None, 2,993) -> (39,623, 0, None,
5,541), sweep (21,113, 2,442) -> (21,118, 2,437) records / stops, coverage
985 -> 1,026 in both (`u4_lockstep.py`, `pu_coverage.py`).

**Injections re-run** (`tools/inject_rediff.sh 7b95e136`): 387 injections
re-run vs 7b95e136: 0 lost, 0 superseded, 0 gained, 154 changed, 28 added,
0 removed (caught in both 363; uncaught in both 24). The 28 added are the
u3e_ipl injections above and check_hash's `cancel_keep_mar2_off`; the 154
changed are still caught, their message text moved (the pinned counts and
stop, check_hash's REF pin).

**Open.** `wait_value` (DFF 3, ODPF 6) has no set-up form. Not run: the
walks' second pass (a REFo to a REFo), the REFx twins of both marked
instructions, the 0dc0 / 0e00 tables' other rows (the same words at
0dc8-0dce, 0e02, 0e08-0e0f), b_add on tags other than REFo.

## U3e, nineteenth step: wait_value on two strings, and on to the priority built-in (2026-12-04)

**ipl: 1,007 -> 1,125 of 1,157 matched, 22,486 -> 23,129 held words. STOP
1131 `calculate_priority_from_minimum` at `1d94`, CNDF 1** (the prio
probe's open word; both readings, carry and borrow, reach `1d9d`'s
`shift_left` in the multiply loop, so the run does not decide it). The
held words were read with `asm/mekbn.py --rtl` / `--dis`; condition names
are rassy's `cndf_others` list (`asm/ptfdump.py pimmutil rassy --list`).

**wait_value 5, 1 (1012).** x is `{STRGx, ..}` held directly, y `{REFo, c}`
with c holding a string. The held path: `38d6` (row 5; `read opda`, CNDF c:
COND := A[y] is a REF) case-branches on x's tag to `392f`; `390a` falls to
`390b` on that COND, which calls `34be`, the freeing dereference (`34c0` /
`34d4` / `34d5` free each REFo's cell; `34c3` -> `34da` -> `34db` give the
cell back when the value reached is MRB-on, as `READ_DEREF_KEPT`); `390c`
'jump 3a36 if cond' (3a36: A[y] := MDR1, R04 := R11, the variable pushed
on R18 / R17: the suspension); `390d` -> `3548`: the two strings, re-stamped
by `em2_20`, compared (`354a` set_alf on MDR1 - MDR2, `3536` alf_same_tag,
`354c` -> `353f`-`3544` the word loop on lc), then the end at pimm.py's
next instruction.

| rule / form | label | where | injection: OBSERVED |
|---|---|---|---|
| `setup.FORMS['wait_value'] = ('s_tag', 'x')` (wait's nano-code but DFF 3; its rows read y themselves) | OURS, with support; DFF 3's dereference NOT discriminated (x held directly) | 1012 | `wait_value_form_off`: STOP 1012 |
| `pu.J1_CNDF_WORDS` + 34db: the routine's exit forms the COND it returns (CNDF 2 on XR + 0: false, bound) | INFERENCE, word-scoped. Static support: the 34c0 table's exits (after 34d5's 'W1d is a REFo') carry CNDF 1 / 2, the 34e0 table's (after 34d9 formed CNDF 1) carry none, its unbound exit 34f2 re-forms CNDF c; 34d3 does not fit simply (NOT run) | 1012 | `j1_cndf_34db_off`: FAIL 1012 (R04 = R11: suspends) |
| `pu.TDAR_HELD_WORDS` + 354a: 3548's case_tag_setup holds across 3549 (no set-up) | INFERENCE, as 0e36 | 1012 | `tdar_held_354a_off`: STOP 1012 at 354a |
| `pu.ALF_LATCHED` + `alf_same_tag` (cndf_others 4): the latch inputs' 6-bit tags equal | name HELD-SOURCE, reading INFERENCE; the MRB bit NOT discriminated (both stamped 0e) | 1012 | `alf_same_tag_poison`: STOP 1012 at 354b; `alf_same_tag_false`: FAIL 1012 (35a1, R04 := R11) |
| `u3_goals.DECLARE_GV_ATOM_MRB`: get_value binding through a REFx (0e3b sets sw01; 09d1 writes the atom again MRB on), pimm.py MRB off | OURS projection, as `DECLARE_ATOM_MRB` (cmp_wake) | 1014 | `gv_atom_mrb_undeclared`: FAIL 1014 (heap e0100206) |
| `u3_goals.CARRY_DEREF_REG` (`DEREF_PAIRS`; `PIMM_NOW`, pimm.py's registers and memory per step): a guard's dereferenced register paired with pimm.py's reference when its chain ends at the same value, carried into copies | OURS projection | 1016 | `deref_reg_carried_off`: FAIL 1016 (write_value's cell) |
| `setup.ODPF7_TAGS_RUN` + 00: set_marked_value on an INTo, COND false, 32b9 -> the 32a0 constants row 32a2 | INFERENCE, as the REFo row's set-up; the goto vs the fall-through at this instance NOT discriminated (`smv_cond_off` / `smv_cond_inverted` FAIL first at 946) | 1035 | `smv_into_off`: STOP 1035 |
| `u3_goals.CARRY_SUSPEND_DEREF`: the PMV_DEREF / DEREF_PAIRS pairs carried into a suspension record's argument cells | OURS projection, as `CARRY_SUSPEND` | 1113 | `suspend_deref_carried_off`: FAIL 1113 (cell 2) |
| `setup.FORMS['write_marked_value'] = ('s_odpf0', 'x')`: put_marked_value's start on x (323c, TDAR column 5) | OURS, with the held static support (entry \| 4); the own row 3238-323a NOT run | 1121 | `wmv_form_off`: STOP 1121 |

**Bluespec.** `bsv/PimKl1Pu.bsv` mirrors the three pu.py rules (34db in
`cndfFree`, 354a beside 0e36's held TDAR, alf_same_tag on the latch's
tags); the forms and the INTo row reach it as pokes. Lockstep: no word
differs; pins moved: ipl (39,623, 0, None, 5,541) -> (40,266, 1, '1d94',
6,234) (the PU stop at 1d94 matched on both sides), sweep records and
stops unchanged (21,118 / 2,437), its pokes 45,518 -> 45,507; coverage
1,026 -> 1,058 in both (`u4_lockstep.py`, `pu_coverage.py`).

**Injections re-run** (`tools/inject_rediff.sh 2adbf42f`): 415 injections
re-run vs 2adbf42f: 0 lost, 0 superseded, 1 gained, 177 changed, 10
added, 0 removed (caught in both 391; uncaught in both 23). The 10 added
are the table's u3e_ipl injections; the 177 changed are still caught,
their message text moved with the pin. GAINED: `ipl_tdar_tdpf1_col7`
(TDPF 1's column 7 instead of 6), NOT discriminated since the fourth step
(row 41 above), now FAIL 1012: wait_value's 38d6 case-branches on x's
STRGx through column 6 (column 7 lands elsewhere: reg 5 written {LISTx,
..}, R04 the alternative).

**Open.** 1d94 (CNDF 1) and the multiply loop's `shift_left` at 1d9d /
1da0 / 1da2; `pimm.py`'s `calculate_priority_from_minimum` is OURS (the
range 0..4096, Y = X), so the firmware's value, computed from the shoen's
range, need not equal it. Not run: 34be's unbound exits (34dc, 34d3, 34f2)
and its REFx table 34e0, write_marked_value's own row, wait_value's other
x rows.

## U3e, twentieth step: the priority built-in's multiply, and on to set_marked_value on a REFx (2026-12-05)

**ipl: 1,125 -> 1,129 of 1,157 matched, 23,129 -> 23,165 held words. STOP
1135 `set_marked_value` on a REFx** (tag 07: `setup.ODPF7_TAGS_RUN` has
no row for it). The held words were read with `asm/mekbn.py --rtl` /
`--dis`; S1 selects 5-7 are rassy's EM1-EM3 immediates (`pu.S1_IMM`),
AS1F 2 is rassy's `with_constant` (`RULES['alu_sources']`).

**The routine.** `calculate_priority_from_minimum` 1dda-1de8 reads the
current foster parent's cells 9 / 10 (R13's record; the boot's 20f5-20f7
wrote {INTo, ffffffff}, {INTo, 0}), forms (high - low) >> 12 (1de4-1de5,
shift_right_32m 14), calls 1d92 with MDR1 = that and MDR2 = X, and ends
with A[y] := low + the product (1de7-1de8). That is VPIM's
`kblt_b_calculate_priority_from_minimum` (interpreter/
klb_body_blt_cont.psl.c in `vpim.tar.Z`, HELD-SOURCE, disk-only per
`docs/nonlocal/MANIFEST.md`): `s_GetFPMaxPriority` / `s_GetFPMinPriority`,
`b_SubtractWithDNTC`, `b_ShiftRightImmediateWithDNTC` by
`_PRIO_SHIFT_AMOUNT` 12 (basics/bsc_reg_ope.psl.c -> `p_ShiftRight`, a
logical shift: DOCUMENT/6j.tex's p_ShiftRight: 'logical shift right'),
`b_MultiplyWithTag`, then `b_AddWithTag` of the low bound. 1d92-1da9 is a radix-16 shift-and-add multiply:

- 1d92-1d94: W14 := MDR1, YR := f, W15 := {INTx, MDR2}; 1d93's sign test
  (CNDF 3) and 1d94's 'jump 1d9a if not cond' take the non-negative path;
  1d94 MAR1 := 6 (S1 EM2) and forms CNDF 1 on MDR1 - MDR2.
- 1d9a: XR := 0 (S1 EM1), lc := 6; 'branch 1d9d' on 1d94's carry, else
  1d9b-1d9c swap the factors, so the smaller one is the multiplier.
- each pass: 1da1 digit := MDR2 and f (MCF, CNDF 2 zero), MDR2 := 3 (S1
  EM3), lc - 1; 1da2 MAR2 := MDR1 << 3 (8m) and jr := 1da1's digit;
  1da3 MAR1 := W16 (16m), MDR2 := MDR1 + MDR1 (2m), 'base(goto(jr),
  1D80)'; the row 1d80 | digit adds digit x m into XR from m, 2m, 8m and
  16m (row 3: 2m + m, 5: 4m + m, 6: 8m - 2m, 7: 8m - m, 9-c: 8m + ..,
  d-f: 16m - ..) and goes to 1d9f: MDR1 := 16m, MDR2 := MDR2 >> 4 (CNDF
  2: no digits left); 1da0 W16 := MDR1 << 4, 'goto 1da4 if cond'.
- 1da4-1da8 (the exit): (5 - lc) x 4 plus the top digit's bit count (the
  rows' MAR1 := EM1, 1-4) into YR; 1da6 forms sw00, tested by 1da7
  (false: 1da8); 1da7 MDR1 >> (32 - YR) with CNDF 2 (zero here); 1da8
  W14 := XR, return. Read, not run, INFERENCE: sw00 the product's sign
  (1da9 negates), 1da7's zero test an overflow check.

| rule / form | label | where | injection: OBSERVED |
|---|---|---|---|
| `pu.CND1_WORDS` + 1d94: CNDF 1 = carry (a >= b), as at 2981 / 1e7e / 502c | INFERENCE, word-scoped; the product is the same either way (borrow swaps the factors): NOT discriminated by value | 1131 | `mul_cnd1_off`: STOP 1131 at 1d94 (the old pin); `mul_cnd1_borrow`: 1129 matched, STOP 1135, 23,181 words (caught by the pinned word count alone: the larger factor as multiplier takes more passes) |
| `pu.MUL_SHIFT_WORDS` (1d9d, 1da0, 1da2, 1da5) in `GSET_SHIFT_WORDS`: shift_left by the EM1 constant (1d9d, 1da0: 4; 1da5: 2) or by MDR2 (1da2: 3) | name HELD-SOURCE, INFERENCE as 4d3d; 1d9d / 1da0 / 1da2 discriminated by the product; 1da5's amount NOT discriminated (presence only: it feeds the overflow test, zero either way here) | 1131 | `mul_shl_off`: STOP 1131 at 1d9d; `mul_shl_1da5_off`: STOP 1131 at 1da5 |
| `pu.SPECIAL_DST_WRBF_WORDS` + 1da2: DSTF e EM1 10 = jr although WRBF is set; jr := the previous word's ALU result (SPECIAL_DST_PREV_ALU) | destination HELD-SOURCE (rassy prints jr: `readme/rassy.md` "The rassy-decoding step", row 'JMPF 1 at 1da3'); previous-result timing INFERENCE (as the console words) | 1131 | `mul_jr_same_alu` (1da2's own result): STOP 1131 at 6c81 (pass 1 coincides, 8m's low bits are the digit 8; pass 2 takes row 0, 1d80's jump out of the routine); `mul_jr_wrbf_off`: FAIL 1131 (A14 aa9ff556: 1da3 reads a jr no word of this pass wrote) |
| `pu.MULTIWAY_JR_WORDS` + 1da3, `RULES['multiway_jr']`: the target's low four bits := JR's; EM & 7 = 5 is the multiway's own form (as 1c3e / 1c54, `docs/pseudo_pimm_microcode.md` section 10), not a condition | form HELD-SOURCE (rassy 'base(goto(jr), 1D80)'); OR vs + not told apart (16-aligned base); INFERENCE. Lineage: PSI-I's BJF 'indirect branch to JR' (Nakashima thesis Fig. 3-11, printed p.74) and JR among the PU's sequencer registers (Fig. 3-21, printed p.126; `docs/psi_microword.md`) | 1131 | `mul_jr_off`: STOP 1131 at 1da3; `mul_jr_plus1` (digit + 1): FAIL 1131 (A14 fe8ff017) |
| `u3_goals.DECLARE_PRIO_FORMULA`: the 'reg y' difference dropped when the firmware's A[y] = low + ((high - low) >> 12) x X on R13's record and `pimm.py`'s = X | OURS projection; the formula HELD-SOURCE (VPIM); `pimm.py`'s range OURS (`docs/pimm_semantics.md`) | 1131 | `prio_formula_undeclared`: FAIL 1131 (reg 14 ed7ff128 vs ed8); `prio_formula_shift11`: FAIL 1131 (the check refuses). **Retired 2026-12-05:** `pimm.py` now computes the same formula on the boot's range (merge 022d1dfe), so the declaration is OFF and both injections are SUPERSEDED (`u3e_ipl.SUPERSEDED`); `prio_pimm_identity` (pimm.py's old Y = X, `PRIO_HIGH` 4096): FAIL 1131, 1 difference, OBSERVED |

Values: ipl 1131 X = 3800 (ed8): (ffffffff - 0) >> 12 = fffff, A14 :=
ed7ff128 = fffff x ed8 (digits 8, d, e: rows 1d88, 1d8d -> 1d8e -> 1d88,
1d8e -> 1d88). u3_goals `prio`: X = 100 (64), A3 := 063fff9c (digits 4,
6: rows 1d84 -> 1d91, 1d86 -> 1d91); the prio run now matches 4 of 15 and
stops at `enqueue_goal_with_priority`'s set-up (no `setup.FORMS` entry;
was stop 2 at 1d94). In the ipl 1132-1134 (`set_variable`, two
`set_value`) match; nothing copies A14 before the stop.

**Bluespec.** `bsv/PimKl1Pu.bsv` mirrors the rules: 1d94 in the CNDF 1
list, the four shift words, a `jr` register written at 1da2 from
`aluPrev` (not the register file), 1da3's goto jr (a stop, bit 88, when
jr holds no value; `u4_lockstep.REASONS` maps ref's new message to it).
Lockstep PASS, no word differs; pins moved: ipl (40,266, 1, '1d94',
6,234) -> (40,302, 0, None, 6,249), prio (17,154, 1, '1d94', 40) ->
(17,181, 0, None, 45), sweep (21,118 / 2,437) -> (21,124 / 2,431);
coverage 1,058 -> 1,079 in both (`u4_lockstep.py`, `pu_coverage.py`).

**Injections re-run** (`tools/inject_rediff.sh 8863f2a7`): 425 injections
re-run vs 8863f2a7: 0 lost, 2 superseded, 1 gained, 228 changed, 10
added, 0 removed (caught in both 400; uncaught in both 22). The 10 added
are the table's u3e_ipl injections; the 228 changed are still caught,
their message text moved with the pins. SUPERSEDED: u3_goals
`cnd1_carry` and `prio_loop_carry`, the U3d probes that read CNDF 1 as
carry, are now the adopted reading at 1d94 (u3_goals.SUPERSEDED; covered
by `mul_cnd1_off` / `mul_cnd1_borrow`). GAINED: u3_goals `wrbf_low_w`
(select 3 with WRBF set as the W bank), NOT discriminated since the
rassy step, now STOP in prio at 1da0 ('MAR2 <- W03', read as R03 = lc by
`RULES['wrbf_low_r']`: lc feeds the exit's digit count 1da4). Bluespec
injections (`u4_lockstep.py inject`): `mul_jr_plus1_bsv` 3 runs FAIL
(prio, ipl, sweep at 1da3), `mul_jr_same_bsv` 2 runs FAIL (prio, ipl at
1da3), `cnd1_no_stop` now the sweep alone (0105).

**Open.** Not run: a zero digit (1da2's 'goto if cond' on 1da1's zero),
lc running out, the swap 1d9b-1d9c, the negative operands (1d95-1d98,
sw00 and 1da9's negate), the overflow exit after 1da7 (its CNDF 2's
consumer not identified), table rows 1-3, 5, 7, 9-c, f. `pimm.py`'s
builtin keeps its OURS range (ref/pimm is not this step's); the
firmware's priority reaches no compare before 1135.

## U3e, twenty-first step: set_marked_value on a REFx, and on to enqueue_goal_with_priority (2026-12-05)

**ipl: 1,129 -> 1,136 of 1,157 matched, 23,165 -> 23,182 held words.
STOP 1142 `enqueue_goal_with_priority`** (no `setup.FORMS` entry). No new
`pu.py` rule: every word on the path already had one. Words read with
`asm/mekbn.py --rtl` / `--dis`; names as `pu.RULES` took them from rassy
(`readme/rassy.md` "The rassy-decoding step"; `em2_mrb` 30 = `mrb_on`,
CNDF 7 EM1 34 = `case_tag_setup mdr1 2`, JMPF 8 = 'goto if cond').

**The path at 1135** (`set_marked_value 4, 3`, A3 = {REFx, a cell holding
an ATOMx}): 32b8, 32b9, 32a1, 3298, 3299, 32a5, 32b4 (7 words).

| word | reading | label |
|---|---|---|
| 32b8 | MAR2 := mrb_on(MDR1); case_tag_setup mdr1 2 (column 5); JMPF 8 'goto 32ba if cond', COND = the S stage's A[y] is REFo: false for tag 07 | names HELD-SOURCE; S-stage COND INFERENCE (eighteenth step) |
| 32b9 | MDR2 := MAR2; case-branch to 32a0 on TDAR: the held TGT's column 5 maps 06 -> 0, 07 -> 1, 00 / 02 -> 2, 01 -> 4, 03 -> 5 | table HELD (TGT); branch form INFERENCE (as at 946 / 1035) |
| 32a1 | W1d := MAR2; MDR1 := [MAR2] (the shared cell, read); no R19 write: nothing freed; JMPF 1 jump 3298 (its CNDF 8 has no consumer here) | read INFERENCE; CNDF 8 NOT discriminated |
| 3298 | 32b8's data part again: MAR2 := mrb_on(MDR1), case_tag_setup mdr1 2 on the word read | as 32b8 |
| 3299 | XR := W1d; MDR2 := MAR2; case-branch to 32a0 again (row 5 for the ATOMx) | XR / MDR2 have no consumer on this path: NOT discriminated |
| 32a5 | MDR1, A[y] := {ATOMo, MDR1} (TGIF 2: the MRB dropped), jump 32b4 | discriminated: the compare wants the MRB off |
| 32b4 | [MAR1] := MDR1 (argv[x], MAR1 = R10 + x from the S stage), end | discriminated (argv[4]) |

So on a REFx the firmware stores the VALUE REACHED (here the atom
00010000, MRB off) in A[y] and argv[x], and frees nothing (the cell is
shared: MRB on). `pimm.py`'s `i_set_marked_value` keeps the marked
reference {REFx, e0100206}. What differs is the dereference, not
collection: on this row nothing is collected by either side.

| rule / form | label | where | injection: OBSERVED |
|---|---|---|---|
| `setup.ODPF7_TAGS_RUN` + 07: the s_odpf7 start on a REFx | INFERENCE (as the eighteenth step's start) | 1135 | `smv_refx_off`: STOP 1135 (the old pin) |
| `u3_goals.SMV_REFX_ROW` (32a1), DECLARE_SMV_REFX: A[y] and argv[x] against the end of `pimm.py`'s chain, MRB dropped; the pair carried (PMV_DEREF). Keyed on 32a1 alone, not 32a0 / 3298 (the REFo injections `smv_cond_off` / `_inverted` reach 32a0 -> 3298 and still FAIL 946) | OURS projection (as the REFo walk's, no freed cell) | 1135 | `smv_refx_undeclared`: FAIL 1135 (reg 3 and argv[4]: firmware 02:00010000, `pimm.py` 07:e0100206) |
| COND on a REFx (`setup.ODPF7_COND_MRB_BLIND`, the tag compared without its MRB), and `u3_goals` the REFo walk's projection scoped to its premise (A[y] a REFo before the instruction, `smv_y_tag`) | the goto to the walk 32ba vs 32b9's table: INFERENCE; the premise OURS (the projection's own) | 1135 | `smv_cond_mrb_blind`: FAIL 1135 (reg 3 and argv[4]). The walk 32ba-32bd, 32c5, 32b7 on a REFx gives the same value in 7 words, R19 put back at 32b7 and no cell left changed; before the premise was added the walk was declared and the run PASSed (only its declaration lines differed), so the firmware's own state does not tell the two apart at 1135: what catches it is that the single-reference walk's projection is refused on a shared (REFx) cell |

Nothing copies A3 or argv[4] between 1135 and the stop, so the carried
pair is not exercised here.

**Injections re-run** (`tools/inject_rediff.sh b7ce4427`): 435
injections re-run vs b7ce4427: 0 lost, 0 superseded, 0 gained, 198
changed, 3 added, 0 removed (caught in both 411; uncaught in both 24, as
before). The 3 added are the table's; the 198 changed are still caught,
their message text moved with the pin. **Bluespec:** no change; lockstep PASS (16
runs), pins moved ipl (40,302, 0, None, 6,249) -> (40,319, 0, None,
6,286); coverage 1,079 -> 1,084 in both (`u4_lockstep.py`,
`pu_coverage.py`).

**Open.** Not run: a second hop (a REFx to a REF: 3299's row 0 / 1 again,
3296's R19 := XR), the 32a0 table's rows 8-f, 32b2 ({REFx, XR}). STOP
1142 `enqueue_goal_with_priority` (entry 4c5c: MDR1 := opd9, R0d := MDR1,
a call to 4caa): its set-up form is the next step; it records the
priority, where `pimm.py`'s builtin is being changed in parallel, so it
was left for after that lands.

## U3e, F1 close: put_list's MRB as the held words write it, the merger's reuse arm on u3e (2026-12-05)

**ipl: 1,136 of 1,157 matched (unchanged), 23,182 -> 23,075 held words,
STOP 1142 as before; no harness input.** Plan F1 (`docs/pu_fast_plan.md`)
had one: 'merger_mrb' (`u3_goals.align_merger_mrb`, OURS), the firmware's
A0 given `pimm.py`'s MRB before 339's get_value, so that it ran the
merger's copying arm as `pimm.py` did.

**The deciding microword.** `put_list` is 31d0-31d2 (ipl 189). 31d0
(`2090000300021000`) writes A[x] := {LISTo, MAR1}: DSTF 9 (opd9), TGIF 2,
EM1 04, the LIST tag with its MRB bit clear (MRB on would be EM1 05).
31d1 (R1a := MDR1) and 31d2 (R02 := {REFo, MAR1}) leave A[x] alone. The
list reaches 339's A0 through put_value (200), set_value (207),
enqueue_goal (209) and the pick at 332: no `*_marked_*` form, so MRB off
is the held run's state, not a misdecided field. HELD, as U1 already had
it (`check_pu.py` declared 'mrb' for it).

**Branch taken: `pimm.py` changed.** Its `i_put_list` gives {LIST} MRB
off, and `i_put_reused_structure` of a list too (481 meets one: the held
31ec-31ee give the structure MRB off; `pimm.REUSED_LIST_MRB_OFF`). Vectors
keep their declared 'mrb'. `pimm.py` already had the reuse arm
(`merger_message` 'reuse'), so both machines now reuse the cons at 339,
484, 501, ... The same two lines are in `bsv/PimmStages.bsv`
(`vectorMade`, `reuse2`). `check_pu.py`'s put_list cases declare nothing.

**What the held trajectory then runs**, each new reading or declaration:

| where | what | label | injection: OBSERVED |
|---|---|---|---|
| every put_list / reused list | the structure's other cells paired when the pointers are equal (`u3_goals.pair_fresh_same`) | harness pairing | `fresh_same_unpaired`: FAIL 8 |
| 339, 484, 501, ... | the merger's arm detected by the reuse arm's 3d01 in the trace as well as by `pimm.py`'s MGHOK writes; the new variable's value word {UNDF, own} declared ('merger_var') | OURS | `wake_merger_undeclared`: FAIL 339 |
| 358 collect_vector | a VECT4o held directly: row 4 (3012 -> 306c, 3078-307c) pushes the vector on (10 : 4): (10 : 4) := {VECT0x, v}, [v] := the old head. Needs MAR1 = the vector: `setup.S_MAR1_ODSF1`, an ODPF 6 entry with ODSF 1 (collect_vector, code, module, log_event) loads MAR1 with a directly held operand's value field (the ODSF 2 entries keep S_MAR1_DIRECT_STALE) | MAR1 INFERENCE (ODSF 1 = MAR1 as NANO_ODPF1); the push `u3_goals.declare_collect_vector` OURS projection (`pimm.py` collects nothing) | `s_mar1_odsf1_off`: STOP 358 at 307b (MDR2 STALE); `collect_vector_undeclared`: FAIL 358 |
| 484, 501, 518, 907, 924 | the input reached through a cell holding {REFo, input}, its one reference: 0d52 -> 0cf8 put it on R19 and 3d02 (ADF 3) pops it again as the reuse arm's new variable; `pimm.py` takes a new cell: the firmware cell's old pairing ends (`u3_goals.REUSE_CELL`) | OURS (pairing) | `reuse_cell_kept`: FAIL 484 |
| 525 get_value | y a REFo to the cell holding the merger input's reference: the cell back on R19 ({VECT1o, cell}), as the guards' col_free (`COL_FREE_OPS` + get_value) | OURS projection | `gv_col_free_undeclared`: FAIL 525 |
| the decided field | `pimm.py`'s put_list MRB on again | | `put_list_mrb_on`: FAIL 6 (the first put_list: reg 4 firmware 04, `pimm.py` 05) |
| | `pimm.py`'s put_reused_structure of a list MRB on again | | `reused_list_mrb_on`: FAIL 484 |

`merger_mrb_off` is SUPERSEDED (a no-op; `put_list_mrb_on` catches the
field). `alf_prev_off`, superseded since the merger replacement, is
caught here again (STOP 339 at 3d00). The copying arm (3c04, 3d8b-3d9a)
and the strmx arm (3e35-3e40) are no longer run by the ipl; they stay
pinned by `u3e_merger.py`'s probes. Coverage 1,084 -> 1,078 (47 words
lost, 41 gained: `pu_coverage.py`). Bluespec PU lockstep: no new rule,
matched word for word, pin (40,319, 0, None, 6,286) -> (40,212, 0, None,
6,265).

**ref/pimf.** `pimf_vs_u3e.py` 1136/1136 with no harness input (the
--strict mode and HARNESS_INPUTS removed; any harness write but R04
fails). pimf's new arms: collect_vector row 4 (`bodies.py`), the merger
input's reference cell freed (`unify.free_merger_refs`, then the reuse
arm's `pop1` takes it back). Injections re-pinned: single_ref 163,
merger_layout 167, r19_refill 1132 (was 543: the run's one R19 refill is
now 1132's). `routine_check.py --suite`: --strict = the default (1137
boundaries, 1131 equal, stop 1136); the N=1 sample 278 / 275 equal, 11
model-only shapes (was 279 / 276, 12).

**COND into put_structured_constant** (F2's finding): 31db's JMPF 1
'end?' tests a COND none of its words forms. `live_u3e.py` now poisons
COND before every instruction but that one (`--cond-all`: STOP at k 0,
31db). The held words do not decide its source (all u3e constants are
STRGx); `ref/pimf/state.py` "COND INTO put_structured_constant", and pimf
raises Unreached on an MRB-off constant.

**Injections re-run** (`tools/inject_rediff.sh master`, vs fd0fdeae):
439 injections, 0 lost after two were marked SUPERSEDED (the run itself
printed 2 lost, 1 superseded, 1 gained, 7 added, 0 removed): U3d's
`fresh_mrb_carried_off` and u3e's `same_carried_off` carry a declared
'mrb' list that pimm.py marked, and pimm.py's reused list is now MRB off
as the firmware's, so neither carry is met by its run; the carry is still
caught by `carried_mrb_off` (FAIL 7) and a marked list by
`reused_list_mrb_on` (FAIL 484). `merger_mrb_off` SUPERSEDED by
`put_list_mrb_on`; `alf_prev_off` GAINED (STOP 339 at 3d00: the reuse
arm now runs). The 199 CHANGED differ in pin text or first failing
boundary only.

## U3e, F3 family (C): `enqueue_goal_with_priority` (2026-12-05)

1142 runs its 45 held words and matches. 1143-1149 match. STOP 1150
`execute` at 4cc5, the slit event's arm (its first ALU `shift_left` is
not decided). 1144 of 1157 matched, 23,129 held words. The decisions,
the evidence, the injections and the arms not run are in
[`routine_check.md`](routine_check.md) "enqueue_goal_with_priority":
- setup FORMS `label_mdr1`: the label in MDR1, R15 (crr) in MDR2, so
  R15 (crr) := crr - 1 as enqueue_goal_external's; the label is
  discriminated (cell 12), the MDR2 value is not;
- `pu.RULES['s2_imm_wrbf']`: 4c5f's WRBF-set S2 select d is the
  immediate EM3 (rassy sc2f/8 arm d), word-scoped;
- 4c60 in `LONG_EM1_FREE_W_WORDS`: MDR1 := W11, the priority;
- u3_goals `cmp_enqueue_priority`: the goal onto its priority's goal
  stack entry (gseb + (priority >> gsesh) x 4), hpr and the entry links,
  pstr (W1f) bit 16 and slit_check set: VPIM's (2.a). `r16_check` counts
  the higher entries' goals.

The two pu.py rules are mirrored in `bsv/PimKl1Pu.bsv` (two word-scoped
lines), so the lockstep still matches ref/pu word for word: ipl and
`prio` stop at 4cc5 in both PUs. `prio` (u3_goals) is a second sample of
the same arm (priority 063fff9c, entry a000b818, R1b tagged REFo); it now
stops at 5, 4cc5, too. `ref/pimf`: `enqueue_goal_with_priority_4c5c`;
`pimf_vs_u3e.py` PASS 1144/1144; injection `egp_no_links` at 1142.

## U3e, F3 family (C) continued: the slit switch on the held words (2026-12-05)

**Result.** 1146 of 1157 matched, 23,357 held words. STOP 1152
`switch_on_non_vector` at 6c81: CCF 0e (rassy `set_misc_command mdr1`),
not modelled. A0 there is a REFo f2000009 to an unbound (UNDF) cell, so
the instruction takes its unbound arm 2401 -> 2400 -> 6c07 -> 6c36 ->
6c7d-6c80 -> 6c81, the first syspsi words any pinned run reaches.
`pimf_vs_u3e.py` PASS 1150/1150; u4_lockstep PASS (16 runs); routine_check
`--suite` PASS. (STOP 1150 4cc5, 1144 matched, before.)

**The pre-emption is OBSERVED** on the held words, given one INFERENCE
(cell 201, below):
- **1150 `execute`** (44 words): 4cc0's slit_check holds, 4cc1 calls 4cc5
  (JMPF b, a call). pstr (W1f) bits 18 and 21 are clear (4cc5, 4cc6), and
  `pstr & df0000` is non-zero (4ccc-4cd1). So 4cd2's return is not taken,
  and the arm requeues the goal as crr's run-out does: 4cd3 -> 4cf4 ->
  4cd4 -> 4c11 -> 4c18 -> 4c12 -> 4c25 -> 4c13-4c15.
  - Writes: R10's record holds {GOAL, n}, A0..An-1, {COD, label}, R12,
    R13 and the old R14. R14 := {HOOKo, record}. R10 := the next record
    off R1b. crr - 2 + 1. R16 + 1.
  - 4cf6-4d02 set R04 := 201 (4d00 #50 = 2 ror 24 = 200, then + 1).
  - The event stays pending.
  - 4cc1's call frame is left on the micro stack: `END_PENDING_FRAMES`.
- **1150.1 the proceed at cell 201** (74 words):
  - It undoes the requeue's R10 pop, R16 + 1 and crr + 1 (216c-2172).
  - 21d7-21fb test pstr bit by bit. Bit 16 is set, so the arm runs
    22de-22e3, the entry switch: the current entry := R14, and R14 :=
    the higher entry's (hpr) top.
  - 2200-2203 clear bit 16. 2208 MCF 02 sub 19 = `reset_slit_check`.
  - 220f-2224 dispatch the higher goal (entry a000b800, goal e00047a0).
  - This is VPIM `f_HigherPriorityGoal` + `i_DequeueNewGoal`
    (HELD-SOURCE for the algorithm).
- **1150.2 `try_me_else`, 1150.3 `wait_atom`** (12 words): the higher
  goal's A0 is unbound, so the variable is noted (SUSPF).
- **1150.4 `otherwise`** (90 words): the goal suspends. R14 is nil, so
  the empty arm runs:
  - 21b2-21b4: bit 16 is clear, so no return.
  - 21bb-21ca: the current entry and its links are emptied, and the
    lower entry's top is taken. That top is the goal 1150 requeued,
    e00047e0.
- **Rejoin at e0002872.** 1151 `try_me_else` matches pimm.py again.

`u3_goals.fw_segment` runs 1150.1-1150.4 in the firmware's order, with no
pimm.py compare. Each step is checked by `r16_check`, and the first by
`cmp_slit_switch`. pimf and `record_u3e` name these steps `K.J`.

**`prio` is the second sample.** At 5 its proceed at 201 switches (66
words, entry a000b818), then 5.2 `get_atom`, 5.3 `proceed`, and the
rejoin. Past the rejoin the firmware and pimm.py diverge: 7 `wait_atom`
FAILs. So `prio` is pinned to stop at the rejoin (`REJOIN_STOP`): matched
6, 232 words.

**Decisions.** Each is word-scoped, mirrored in `bsv/PimKl1Pu.bsv`, and
has a caught injection:
- **`shift_left` at 4cc5, 4cc6, 4c18 (`pu.SLIT_SHIFT_WORDS`).**
  - The form is AS1F 3 / AS2F 1, ALF 3, EM2 c: XR shifted by the EM1
    constant. This is the form rassy prints for 3c46 (`xr shift_left
    10`, as1f_and_as2f/6). The name is HELD-SOURCE; the operation is
    INFERENCE, as at 4d3d.
  - The sign of the result (CNDF 3) is the tested bit: pstr bit 18 at
    4cc5 (EM1 d) and bit 21 at 4cc6 (EM1 a).
  - It is discriminated only as far as bit 16 is not shifted onto the
    sign.
- **proceed's event arm (`pu.PROCEED_EVENT_SHIFT_WORDS`).**
  - The amounts EM1 c, e, 9, 8, b, f test bits 19, 17, 22, 23, 20, 16.
    They are distinct word by word, which supports the per-word EM1
    reading.
  - Only 21fb's f (bit 16) is discriminated.
  - 21c0 (priority 0) and 21b3 (pstr 0) are NOT discriminated.
- **MCF 02 sub 19 = `reset_slit_check`** (`MCF_SUB_FLAGS`): the twin of
  0a sub 19, `set_slit_check`.
- **`END_PENDING_FRAMES` {4cc2}** (INFERENCE): the MSTK is a 32-word stack
  with its own address register (thesis p.126, TM-858), so a frame left
  at an instruction's end is dropped.
- **Cell 201 = a proceed** (`u3_goals.CELL_201` {0x23, 60000000}, laid
  for the `ipl` and `prio` runs): **INFERENCE, OURS placement.**
  - No held image we load writes cell 201.
  - Support: the requeue sets R04 := 201. A proceed there exactly undoes
    the requeue's R10 pop, R16 + 1 and crr + 1. Proceed's event arm then
    runs whole on the held words, and the run rejoins pimm.py.
- **`r16_check` counts every entry below hpr** but the current one
  (`prio_goals`).

**pimf** (`ref/pimf`) follows the firmware past 1150. Its start state is
u3e's recorded boot state, which holds cell 201 as `u3_goals` lays it: so
"no harness input" in `pimf_vs_u3e.py` and routine_check's MODEL-STARTED
pre-states past 1150 rest on that OURS placement (INFERENCE) too.
pimf's routines:
- `execute_slit`: the requeue.
- `proceed_slit`: the switch at 201.
- `empty_arm`, from suspend: the lower entry.
- `wait_atom`'s unbound arm.

routine_check samples past 1151 by kind + shape in pimf's run (plan
decision 4; [`routine_check.md`](routine_check.md) "Reach").

**Injections, OBSERVED.** Run `u3e_ipl.py --inject NAME`, except
`pimf_vs_u3e.py --inject NAME` for the pimf ones and `u4_lockstep.py
inject NAME` for the Bluespec ones.

| injection | what is broken | observed |
|---|---|---|
| `slit_shl_off` | 4cc5/4cc6/4c18 not shifts | STOP 1150 4cc5 |
| `slit_shl_4cc5_f` | 4cc5 shifts by f (bit 16 on the sign) | STOP 1150 4d46 (read of memory never written) |
| `end_pending_off` | 4cc1's frame kept | STOP 1150 4c15: end with 1 return(s) pending |
| `slit_bit18` | pstr bit 18 poked | STOP 1150 4d46 |
| `slit_bit21` | pstr bit 21 poked | STOP 1150 6c21: illegal-instruction trap |
| `slit_bit16_clear` | pstr bit 16 cleared | FAIL 1150: 4cd2 returns to 4cc2 (the first held run of `jmpf_b_call`'s return), compared as a slice |
| `cell201_off` | cell 201 not laid | STOP 1151 cell 201 (slit) |
| `proceed_shl_off` | proceed's shifts off | STOP 1150.1 21d8 |
| `proceed_shl_21fb_e` | 21fb shifts by e | STOP 1150.1 2225 shift_left |
| `mcf_reset_slit_off` | MCF 02 sub 19 undecoded | STOP 1150.1 2208 MCF with EM1 02 |
| `r16_below_off` | `r16_check` counts the current entry | FAIL 1150.1 R16 count |
| `slit_no_requeue` (pimf) | execute_slit leaves R14 | first unequal boundary 1150: r 14 |
| `switch_no_save` (pimf) | the current entry not saved | first unequal boundary 1150.1: mem a000b800 |
| `empty_no_unlink` (pimf) | the emptied entry's links kept | first unequal boundary 1150.4: mem a000b802 |
| `slit_shl_bsv` (BSV) | 4cc5 not a shift | 3 runs FAIL at 4cc5: prio, sweep, ipl |
| `reset_slit_bsv` (BSV) | MCF 02 sub 19 sets the flag | 3 runs FAIL: prio and ipl at 2208, the sweep at 20ac |

**Pins moved:**
- u2_append's `EMPTY_STOP` moves 21b3 -> 21be. 21b3 now runs, and 21be
  reads the goal stack entry the snapshot does not seed.
- u4_lockstep `ipl` (40494, 1, '6c81', 6342), `prio` (17369, 0, None,
  70), the sweep and the coverage 1161 / 6 (the first syspsi words).

The two new comparers, `cmp_execute_slit` and `cmp_slit_switch`, are
not discriminated by a FAIL-type injection of their own: every
firmware-side injection above STOPs or FAILs before or around them
(`slit_bit16_clear` is compared as a slice, `r16_below_off` FAILs in
`r16_check`). The state they check is covered through the pimf
injections (`slit_no_requeue`, `switch_no_save`, `empty_no_unlink`)
against the recorded ref/pu boundaries.

**Re-diff.** `tools/inject_rediff.sh 72b67858`: 455 injections re-run, 0
lost, 0 removed, 11 added (this step's u3e_ipl ones), 262 changed. The
lines that differ (checked on `ttv_off` run whole: only the `pinned {...}`
tail) are the moved pins' text (u3e's and `prio`'s pinned
stop, u2_append's 21b3 -> 21be), with one exit status changed: u2_append
`absent_read_raise` (caught in both, by its output before) now also exits
1, the empty case stopping at 21bd's read of b7 (the empty arm now runs
past 21b3).

**Open arms past 1150:**
- 1152 `switch_on_non_vector` on an unbound variable: 6c81 CCF 0e
  (`set_misc_command mdr1`) and the syspsi words around it.
- `prio`'s order divergence past its rejoin (7 `wait_atom`).
- The 4cc7 (bit 18) and 4ccd (bit 21) event arms.
- A lowest entry with no lower link, at the empty arm.

## U3e, F3 family (C), past 1152: switch_on_non_vector's dereference and the boot pick (2026-12-06)

**Result.** 1148 of 1157 matched (was 1146), 23,421 held words. The run
reaches pimm.py's end: 1152 and 1153 match, pimm.py's 1154-1156 are the
steps the firmware ran earlier in its own order (1150.2-1150.4), and the
firmware's last pick is the boot goal. STOP 1157 `boot goal code`: the
boot goal's code is at cell 202, which no held source gives (the CSP's
ipl places only the image and three parameter cells). `pimf_vs_u3e.py`
PASS 1152/1152 (to the boot pick, no harness input); u4_lockstep PASS (16
runs, `ipl` (40558, 0, None, 6349), no stop); routine_check `--suite`
PASS (65 of 66 form kinds all equal, 281 of 284 samples; `--strict` 1152
boundaries, 1147 equal, the 5 put_structured_constant).

**6c81 is a trap, not an arm** (held words, read with rassy
`basic_mode/4`, the twelfth step's runner, scratch):
- 6c00-6c25 are all `cancel (pipeline_cancel), call 6c3N`; each 6c3N calls
  6c7d and its 6c3N+1 loads a class 0-7 into MDR1 before 6c40. 6c21 (the
  illegal-instruction trap, `pu.TRAP_ILLEGAL`) is class 7; 6c07 is class 3.
- 6c7d-6c96 write the registers out with `exec_misc_write` (a dump to the
  console processor); 6c81 is its `set_misc_command mdr1`.
- TGT column 3 (switch_on_non_vector's TDPF 4) gives REFo / REFx the byte
  00, so 2401's case_branch sends a REF in A[x] to row 2400, a JMPF 1 jump
  to 6c07. A REF reaching 2401 is a trap.
- So CCF 0e is not decoded and not needed: the path now avoids it.

**Decision: X_TDAR_DEREF** (`setup.py`, INFERENCE, word-scoped to
`switch_on_non_vector`):
- The S stage dereferences a REF A[x] (thesis printed p.137, "repeats the
  fetch until the tag is not ref", DOCUMENTED for the S stage), although
  the entry's nano-code has DFF 0.
- MDR1 := the value reached, TDAR from ITS tag; MAR1 := the last pointer
  followed (as `S_CHAIN_MAR1_PTR`); MAR2 := A[x] as held (`X_TDAR_MAR2`);
  MRP / COL from the chain (`chain_reports`).
- At 1152, A0 = {REFo, f2000009} -> {UNDF}: the UNDF row 241a (cond MRP,
  false) -> 24b1 (A[x] := MAR1, cond COL, false) -> 24b2 -> 3a34-3a40, the
  guard's noting (R18 := the variable, SUSPF), on to the alternative: the
  same as pimm.py's `g_word` (11 words).
- `switch_on_constant` has the same nano-code but TDPF 0 (column 7, whose
  REF byte 12 has a row of its own, 242c): left WITHOUT the dereference.
  The asymmetry is open.

**Accounting past the slit switch: RAN_EARLIER** (`u3_goals.py`, OURS, the
compare's choice; plan decision 4):
- 1153 `otherwise` suspends the requeued goal (e00047e0, on f2000009).
  pimm.py, with no priorities, then picks the higher goal e00047a0, which
  the firmware already ran at 1150.2-1150.4 (and suspended).
- The firmware's queue holds only the boot goal: R10 = BOOTREC e0004790,
  R04 = its cell 12 {COD, 202}, R14 nil (its link).
- Checked instead of the pick: (1) pimm.py's pick is the record
  `fw_segment` ran (`FW_RAN`); (2) pimm.py's remaining steps are that
  segment's, pc for pc and kind for kind (10162 / 10163 / 10218 =
  e00027b2 / b3 / ea); (3) pimm.py's last ends on an empty queue ('Q');
  (4) the firmware's pick passes the boot-goal checks. Checks (1) and
  (2) have injections (`ran_earlier_off`, `ran_earlier_short`); (3) and
  (4) have none of their own.
- Those three steps print as `ranb` and are pinned (`IPL_PINNED['ran']`),
  NOT counted as matched: they ran on the firmware's pre-states, which
  only pimf checks.
- pimf (`guards.switch_on_non_vector_2401`) dereferences and notes the
  same way, and reaches the boot pick on its own. routine_check's model
  run now ends at cell 202 (`REACH_STOP` 1157).

**What is not decided here:**
- MAR1 the last pointer vs A[x] itself: one hop, the same word, NOT
  discriminated.
- Not run: a REF to a bound word (vector or not), a chain of two, an MRB
  on in the chain.
- The 1150 open items stay open, none on this path: 1153's pick is an
  ordinary pick off R14 (1c00-1c80, 2209, 220a-2224; the empty arm 21b2 is
  not run), so the lowest entry's empty arm is still NOT run; 4cc7 (bit
  18) and 4ccd (bit 21) are NOT run.
- `prio` past its rejoin: still 7 `wait_atom` FAIL with the rejoin stop
  lifted (the higher goal's `get_atom` bound X before the firmware's
  `wait_atom`; pimm.py's has not run: an order divergence in data, not a
  re-ordered pick), so RAN_EARLIER does not apply; pinned as before.

**Injections, OBSERVED.** `u3e_ipl.py --inject NAME`, `pimf_vs_u3e.py
--inject NAME` for the pimf one.

| injection | what is broken | observed |
|---|---|---|
| `sonv_deref_off` | no dereference | STOP 1152 6c81: CCF 0e (the old pin) |
| `sonv_mar1_addr` | MAR1 := {INT, the cell} | FAIL 1152: reg 0 firmware wrote 00:f2000009 (24b1) |
| `sonv_mrp_true` | MRP reported true | FAIL 1152: reg 0 firmware wrote 07:f2000009 (12 words) |
| `sonv_col_true` | COL reported true | FAIL 1152: heap e00027b2 := 11:e0008fca (16 words): the COL arm pushes [W10] onto R19 (R19 was e0008fca); W10 here is a leftover (e00027b2, from 1150.2), 2401 does not load it: the COL arm's W10 source NOT decided |
| `ran_earlier_off` | the pick compared with pimm.py's | FAIL 1153: R04 26:00000202, pimm.py's next goal's code {COD, e00027b2}; R10 ... |
| `ran_earlier_short` | the segment one step short | FAIL 1153: pimm.py has 3 steps left, the firmware ran 2 |
| `sonv_ref_label` (pimf) | pimm.py's branch, no noting | first unequal boundary 1152: r 18 |

**Pins moved:** u3e_ipl (1148, 23421, STOP 1157, `ran`); u4_lockstep
`ipl` (40558, 0, None, 6349) and the Bluespec coverage syspsi 6 -> 0;
`pu_coverage` syspsi 6 -> 0 (image 2 1161 unchanged: 241a, 24b1, 24b2,
3a34-3a40 were run before); routine_check `SUITE_PIN`, `STRICT_PIN`,
`REACH_STOP`.

**Re-diff.** `tools/inject_rediff.sh 8c83441c`: 466 injections re-run, 0
lost, 0 removed, 6 added (this step's u3e_ipl ones, all caught), 227
changed: 226 u3e_ipl whose only difference is the moved pin's text in the
summary line, and u3_goals `execute_mdr1_stale` (a traceback's tree path).

## U3e, F3 family (C), cell 202: the held search (2026-12-06)

**Result: a documented negative.** No held source lays the KL1-B code
at cells 200-20c. STOP 1157 stays pinned (1148/1157, 23,421 words), and
nothing runs past it. `CELL_201` stays INFERENCE (OURS placement). One
new pinned check, `ref/pu/dcode_sites.py --check` (`DCODE_SITES`), backs
the held facts below. The run's pins, pimf, routine_check and
u4_lockstep do not move.

**What the held words do say: the firmware names a low KL1-B block.**
`dcode_sites.py` lists every word of the KL1 WCS whose S2 immediate is in
200..20f (rassy's assembled, byte-rotated SC2F 8-c immediate, the same
reading pu.py uses). There are 41 sites. Read word by word with rassy
(`basic_mode/4`, the twelfth step's runner, scratch), the ones that reach
the KL1-B pc (DSTF 4, rassy `pc`) or a goal's code are:

| words | value | what the words do |
|---|---|---|
| 201c-201d, 2025-2026 | 20c | the micro start (entries 2000 / 2001 / 2003): `pc := C + 200`, then `set_pcr`, `wait`, end. The CPU's first KL1-B instruction is fetched at 20c. |
| 201a-201b | 200 | the same path (entry 2000): `pc := 200` after a test (201a `cond(zero)`); whether 201b is conditional, and so which of 200 / 20c that path leaves, is NOT decided. Only 2025-2026 (entries 2001 / 2003) is unconditional. |
| 2107-2108 | 202 | START's boot goal record, cell 12 `{COD, 2 + 200}` (TGIF 1 stamps COD) |
| 4c4a-4c4b, 4d00-4d01 | 201 | the requeue after crr's run-out / the slit event (`CELL_201`) |
| 0320-0321 | 202 | GC region (nearest entry `COLGBG`): `pc := 202` on a zero test |
| 409a-409b, 46ae-46af, 472d-472e, 482c-482d | 202 | `pc := 202`, then a call to 0352 / 035a (xr := b / 8, then 75b6 / 7b31: a report path; the 45d0 `TRAP` area for three of them). At least 46ae's path reloads pc from a saved area afterwards (46b2-46b7), so there pc = 202 is transient. |
| 22c9-22ce | 203 | `xr := pc`, build a record off R19, `pc := 203`, call 0352, `pc := xr` |
| 05b8-05b9 | 205 | `pc := 205` (nearest entry `BIND_HK`) |
| 4dd6-4dd9 | 208 | 208 written into a record (cell + c) |
| 1af0, 1b03 | 20a | pc compared with 20a |
| 209f-20a0 | 204 | START's crr arm: 4 + 200 into rassy's `ap` (20a0). It has the same value as PIMM.PARAM's `stadr 16'204` ("Firmware debug use only"), and that match of values is the only link. |

- So 200-20c are fixed KL1-B addresses the microprogram itself uses
  (HELD words; the role of each beyond "pc := it" is NOT decided).
- The micro start loads pc := 20c, the held `boot.init`'s
  `start(pimos,"20c")`. That supports, from held words, that START (decode
  37b, `u3_goals.START_CELL`, OURS) is the instruction at cell 20c. The
  cell's content is still not given by any loader.
- The 22c9-22ce pattern (code := a fixed address, then a record and a
  call) has the shape of VPIM's D-code goals (`f_DcodeEnqueue*`): a
  goal whose code is a program preloaded in the system code area.

**The lineage: TM-1044 (VPIM, held in `vpim.tar.Z`, DOCUMENT/TM-1044.j).**
- s5.tex "Dコード": D-code is "KL1 programs loaded into the system code
  area in advance at start-up"; goals the processor makes for its own
  reasons take that code.
- s5.tex "idleゴール": each PE runs a special D-code goal, the idle goal.
  It is put on the ready-goal stack at start-up at the lowest priority,
  and runs when nothing else is left:
  `dcode_idle_goal :- idle | builtin:pims_shut_down. alternatively.
  dcode_idle_goal :- true | dcode_idle_goal.`
- The commented lines under it: "the idle goal is needed only for VPIM
  (PIM/s), not on each real machine" is followed by "That's a lie" and
  "It was a lie. Sorry". So the real machines have it too.
- s6.tex: "at physical priority 0 of each PE an idle goal is always
  linked".
- init_vpim.psl.c `i_CreateIdleGoal_Sub` (VPIM source, HELD-SOURCE for the
  algorithm): priority `_IDLE_GOAL_PRIO` (= 0, str_pr_goal_stack.psl.c),
  code `DCODE_IDLE_GOAL`, no arguments, under the dummy foster parent; a
  slave PE starts with KLB_PC at the idle goal's D-code.
- PIM/m's boot goal (2104-210b) agrees with it on what was compared (VPIM's
  record layout itself was NOT compared): priority 0 (R12 := {INTo, 0}, 2102), cell 0 {GOAL, 0} (no arguments),
  cell 14 R13 = the record 20fc stores at (10 : 4f), PIMM.PARAM's `dmfp`
  (the dummy foster parent), queued on the priority-0 entry, counted in
  R16. **INFERENCE: BOOTREC is PIM/m's idle goal, and cell 202 is the
  idle goal's D-code.** On this reading, STOP 1157 is "the PE went
  idle", the firmware's counterpart of pimm.py's empty-queue end ('Q').
  The CSP's boot goal is not this record. The pseudo CSP's
  `start_pimos_2/2` throws it as a packet (below), and the idle loop is
  what would receive it.
- **A tension, open.** The firmware also loads pc := 202 on its GC and
  trap / report paths (0321, 409b, 46af, 472e, 482d). An idle wait fits
  those badly, unless they are transient as at 46ae-46b7. So two claims
  are kept apart:
  - "BOOTREC is the idle goal" rests on the record: priority 0, no
    arguments, the dummy FP.
  - "cell 202 holds the idle goal's whole code" is weaker. 202 may be a
    D-code entry that several paths share.
- Held support for D-code on the Pseudo PIM/m: the CSP's trace-mode
  macro (csp_cstrace_mode_macro, HELD-SOURCE name) has a bit
  `ltrace_dcode_enable`, beside `ltrace_trace_on_enable`,
  `ltrace_start_enable` and `ltrace_builtin_enable`.

**The negative list: who loads the low KL1-B block (and START's cell
20c).** Searched by content, not file name:
- **The CSP's boot commands** (pimmcsp.ptf, `asm/ptfdump.py --list`,
  all 281 classes dumped):
  - `impl` writes pimm.MEkbn at 4200.. and PE words 6 and 7
    (psi/csp_impl.py, OBSERVED);
  - `ipl` writes the image at e0000000.. and the three parameter cells
    (psi/csp_ipl.py, OBSERVED);
  - `start` (csp_boot_command start_pimos/1 @2cd) turns the
    `start_adr` string ("20c") with hex_to_dec and sends
    `start_pimos/2`. The pseudo version (pseudo_csp_pes_control
    @142-175) sends `system_start`, `put(pc, Addr)` to the PE, `start`,
    then `start_pimos_2/2` @1ea. That reads parameters boot, fep,
    number_of_feps, number_of_pes and ipl_offset, and sends
    `throw_goal_and_read/6` (kl1_message_handler throw_goal/7 @21d,
    make_throw_goal_packet/7 @388: a network packet).
    *Corrected 2026-12-06 ("what the CSP sends after idle" below): these
    are alternative arms keyed on the address, not one sequence. 20c
    starts the PE with no packet; only 200 reaches `start_pimos_2/2`.*
  - Read statically, NOT run. No cell write in 200..20c was found on
    this path; the `put(pc, ..)` register path into the pseudo PE was
    not followed to its context word.
  - Content grep of all five packages' listings (pimmcsp, pimmutil,
    pimfep, pimscsi, mpsicspR):
    - integer literals 200-20c: one hit, 200 as a hash-table key in
      csp_cstrace_handler. *Corrected 2026-12-06: that grep read only
      integer cells. The put_integer immediates (KL0 `a7`) hold 20c and
      200 in pseudo_csp_pes_control start_pimos/2 (@142, @14a, @15c,
      @174) and 200 in pseudo_pe_process activate/1 @197 (the start
      code). The other a7 200 sites are in login, trace-memory and
      console-break classes (buffer/2, get_trace_memory/6, step_fail/1
      and the like: sizes or counts by their names, INFERENCE).*
    - atoms with idle / dcode: trace-mode and PE-state names only.
    - `pseudo_mpc write/6 @260` was NOT read.
  - `pseudo_memory` / `pseudo_pe_process` `start_code/3`,
    `set_start_code/3` read and write a context word (+70), not KL1-B
    memory. No sender was found in pimmcsp or pimmutil.
- **The firmware files**: pimm.MEkbn (decode table, images 1 and 2),
  sysinit (asm/pu_sysinit.py map: microprogram, TGT tables, text,
  mnemonics), sysidat, syspsi. None holds KL1-B code at 200..; the 41
  sites above only form the addresses.
  - The same immediate scan was run once over `pu_store.stores().init`
    (sysinit, 5851 words) and `.psi` (syspsi, 24414 words).
  - It found 15 and 30 words with S2 immediate 200, none 201-20f, and
    none of them writes pc.
  - So the low block is named only by the KL1 microprogram.
- **The IPL image** pimm_ipl.kbn: its cell 0 is module
  `ipl_file_decoder` (asm/kbndis.py); cell 20c is inside
  `check_GC_element/8`, as recorded before. The .sym, .ldb and pimos.ipl
  name no low block.
- **The parameter files**: PIMM.PARAM gives `stadr 16'204`, `bmadr
  16'2E6` (pre-IPL defaults in the same low range; the CSP overwrites
  both at ipl). Its area map puts nothing at area 0 200..20c. PIMM.CONFIG
  has no addresses.
- **Named, not held**: `pmpsi:pimm_patch.com` (boot.init's `patch` line;
  icot_software_survey.md §6); the primer's `pmpsi:kl1kp.kbn` (a .kbn
  IMPL file) and `pmpsi:kl1pat.com`. They are the only named files that
  could carry a KL1-B block, and none is held.
- **VPIM**: `i_LoadDCode()` calls `_On_Symmetry_load_dcode()`, "differs
  per real machine" (no body held). The D-code programs are given only
  as KL1 text, not as PIM/m KL1-B.
- **PIMOS source** (pimos.tar.Z, 636 files): no D-code or idle-goal
  program (grep `idle`, `dcode`, `d_code`; the hits are monitors and a
  shell test).
- **PDSS** (pdss.tar.Z): the emulator has no D-code area.
- **Held PDFs with a text layer** (644, pdftotext): no "Dコード", "D-code"
  or "idle goal". Page-image-only scans were NOT searched.

**For the owner (decision).** The most defensible placement for 202, if
the run is to go past 1157: **the idle goal's D-code (INFERENCE, VPIM
TM-1044 lineage).** Its PIM/m KL1-B form is not held:
- VPIM compiles it as two clauses. The first has the guard built-in
  `idle` with a fail label (kblt_idle: request goals, loop on the slit
  check, fail on an event, commit on a halt). The second is `execute`
  of itself.
- The PIM/m decode table names no `idle`. Its class-3 neighbours are
  `NOP` 370, `HALT` 371 and `START` 37b (sysinit mnemonics).
  - HALT's entry 0ef0 tests `interrupt`, pstr shifted by a and by d, and
    PMPF.
    That would fit an event wait, but it is NOT decoded.
- With no other goal and no packet, the idle loop has nothing to wake
  it. So a run past 1157 would show only the loop's first words, on a
  guessed instruction.

Options:
1. Keep STOP 1157 as the end of the IPL stream ("idle reached"), and
   reword the stop text to say so.
2. Place 202 as `HALT` (or a two-instruction idle form) as a probe, not a
   pinned match: INFERENCE, with the checks that backed cell 201
   (`r16_check`, BOOTREC kept queued, the slit arm's 201 path).
3. Look for the D-code module in further material (a PIM/m firmware
   listing, kl1kp.kbn, the patch file).

**Decided (owner, 2026-12-06): option 2.** See "U3e, F3 family (C), the
cell 202 probe" below.

`CELL_201`'s INFERENCE label stays: no source places it either. That
201 lies in the same firmware-named block, beside the idle goal's 202,
fits it being a D-code stub (proceed), but does not source it.

**Injections, OBSERVED** (`dcode_sites.py --check --inject NAME`):

| injection | what is broken | observed |
|---|---|---|
| `no_rotate` | the S2 immediate not byte-rotated | FAIL: 30 pinned sites missing (the 11 SC2F c sites stay) |
| `s1_imm_off` | the S1 immediate not read | FAIL: 8 differ (201c 2025 209f 2107 4c4a 6c49 78b9 78d5) |
| `pc_dstf_5` | DSTF 5 taken for pc | FAIL: 13 differ (the pc-writing sites) |

The census's injections are local to `dcode_sites.py`. They are not in
inject_rediff's set, which re-runs `--inject` of check_pu, u2_append,
u3_goals, u3e_ipl, u3e_merger and check_hash.

**Re-diff and suite.**
- `tools/inject_rediff.sh 316f3d0d`: 472 injections re-run: 0 lost, 0
  gained, 0 added, 0 removed. 1 changed: u3_goals `execute_mdr1_stale`,
  a traceback's tree path.
- Full suite: PASS (21 expected FAIL lines), with `dcode_sites` PASS 41,
  pimf vs u3e 1152/1152 and lockstep PASS (16 runs). No pin moved.

## U3e, F3 family (C), the cell 202 probe (2026-12-06)

**Owner decision (2026-12-06), option 2, "Probe 202".** STOP 1157 stays
the last pinned match (1148/1157, 23,421 words). Its text is reworded
"idle reached (INFERENCE)": the boot goal is read as VPIM's idle goal
(above). Past it, cell 202 is laid as a **probe**:
- KL1-B `HALT` (decode 371, entry 0ef0), INFERENCE, OURS placement. It
  is laid only when the probe starts, in the ipl run only
  (`u3_goals.PROBE_PROGS`).
- Why HALT: the idle goal's VPIM body ends in `builtin:pims_shut_down`
  once every PE is idle, and this run has one PE.
- Its steps are reported apart and never counted as matched, as
  RAN_EARLIER's `ranb` lines are not.

**Result.** `u3_goals.probe_segment` runs 1 probe step: `halt`, 27 held
words.
- It files the console halt request: code 80 at WCS 7ff8, 7ff9 := 0,
  and mcr written once.
- The CSP's reading of that request is HELD-SOURCE clauses, read and not
  run:
  - `pimmcsp##csp_halt_interrupt register_halt/3` @44a keys 80 to @4cf.
    That reads 7ff9 and calls `halt_check/3` @70c.
  - `halt_check/4` @71f keys on the 7ff9 word: 1000 `trace_begin`, 1001
    `synchronized_gc`, 3000 `memory_1_bit_error` (each answers `start`).
    Any other word writes `cpu_halt` and answers `stop`.
- So with 7ff9 = 0 the CSP stops the PE. That is where the probe ends:
  `P1 00000202 halt: ... the PE halted`.
- `u3e_ipl.py` pins it as `probe`, `probe_words` and `probe_stop`, beside
  the unchanged matched/words/stop.

**HALT's tests, decoded from rassy names** (`basic_mode/4`, the
twelfth step's runner), and the arm each one selects:

| word | rassy | here |
|---|---|---|
| 0ef0 | `yr := >>(10,18)` (1000), `cond(interrupt)` | false (OURS flag, as everywhere in u3e) |
| 0ef1 | `wait_mdr1`, `xr := pstr`, `yr := A`, `mdr1 - yr`, `cond(zero)`; JMPF e on 0ef0's interrupt | no interrupt: jump to 0ef4 |
| 0ef4 | `xr := pstr`, `yr := D` | |
| 0ef5 | `xr shift_left yr`, `cond(sign)` (pstr bit 18); JMPF c on 0ef1's zero | MDR1 is not 1000: jump to 0ef7 |
| 0ef6 | conditional end on 0ef5's sign | not run (reached only when MDR1 = 1000) |
| 0ef7 | `cond(PMPF)` | false: the boot reset it at 2014 (HELD words) |
| 0ef8-0efb | PMPF arm skipped; `set_sw01`; `yr := 80`; to 0f1f | |
| 0f1f-0f3e | the console tail (S9_LOAD_JR, SPECIAL_DST_PREV_ALU, the sixth step) | wcs0 := 80 at 7ff8, 7ff9 := MDR1, mcr := 100 |

**Decisions, labelled:**
- `PROBE_CELL_202` = {23, 71000000}: INFERENCE (OURS placement).
- `PROBE_HALT_MDR1` = {0, 0}: **OURS.** halt's nano-code is ACF 5,
  ODPF 0, ODSF 1, and its operand form is NOT decided (`setup.FORMS
  'halt'` gives none). MDR1 at 0ef1 is the code word that 0ef1 tests
  and that 7ff9 gets. {0, 0} is also what the dispatch (2224) left
  there.
  - With MDR1 STALE the run stops at 0ef5.
  - With 1000 it takes 0ef6 and the CSP answers `start`.
  - So the probe's path depends on this OURS value.
- `pu.HALT_SHIFT_WORDS` {0ef5}: 'xr shift_left yr' (AS1F 1, the amount
  from YR = d), word-scoped, mirrored in `PimKl1Pu.bsv`.
  - The operation is INFERENCE, as 4cc5's.
  - It is NOT discriminated in the pinned run: 0ef5's JMPF tests 0ef1's
    zero. The amount is discriminated only on the injected trace arm
    (`halt_trace_bit18` / `_shl_c` below).
  - 0ef2 (the interrupt arm) is not admitted.
- Not run:
  - the interrupt arm (0ef2);
  - the PMPF arm 0efc-0eff: call 0351, `xr := 8`, then 0353 -> 75b6.
    This is the same report routine as the pc := 202 sites' 0352 / 035a
    (`xr := b`), a held link that bears on the tension above;
  - the trace arm (0ef6).

**Checks at each probe step:**
- `r16_check`;
- R10 still the boot record, whose 16 cells are unchanged (the boot
  goal is kept);
- cell 201 unchanged (CELL_201, the slit arm's 201 path);
- for halt, one service request, code 80, a word at 7ff9.

`probe_separate` (`u3e_ipl.py`) checks that no step at or past pimm.py's
end is in `ok_steps` or `FW_RAN`, and that matched = `len(ok_steps)`.
`ref/pimf/record_u3e.py` sets the probe's runs aside by
`out['probe']['runs']`, so pimf_vs_u3e stays at 1152/1152 with no halt
model.

**Injections, OBSERVED** (`u3e_ipl.py --inject NAME`; every one ends FAIL):

| injection | what is broken | observed |
|---|---|---|
| `probe_off` | no probe | FAIL: no probe lines; probe () against the pin |
| `probe_as_matched` | a probe step counted as matched | FAIL: 1149 matched; probe_separate "a step past pimm.py's 1157 counted as matched" |
| `probe_as_fw` | a probe step as a firmware-order step | FAIL: fw kinds + halt; probe_separate "... counted as firmware order" |
| `probe_words_counted` | the probe's words in the pinned count | FAIL: 23448 words, probe_words 0 |
| `probe_bootrec_poke` | the boot record's cell 12 written | FAIL 1157.P1: "boot record cell 12 26:00000203, was 26:00000202" |
| `probe_cell201_poke` | cell 201 written | FAIL 1157.P1: "cell 201 23:70000000, was 23:60000000" |
| `probe_r16_poke` | R16 + 1 | FAIL 1157.P1: R16 0a, queue 0 + 1 + 8 suspended |
| `probe_csp_start` | halt_check read as `start` for 0 | FAIL: the probe goes on; stop "P2 00000203: cell 203 empty" |
| `halt_shl_off` | 0ef5 not a shift word | FAIL: STOP 1157.P1 at 0ef5 (ALU operation shift_left) |
| `halt_mdr1_stale` | halt's MDR1 STALE | FAIL: STOP 1157.P1 at 0ef5 (JMPF c on a STALE condition) |
| `halt_mdr1_1000` | halt's MDR1 1000 | FAIL: 28 words (0ef6), 7ff9 1000, the CSP `trace_begin, start`, then cell 203 empty |
| `halt_trace_bit18` | MDR1 1000 and pstr bit 18 | FAIL 1157.P1: 5 words (ends at 0ef6), no service request |
| `halt_trace_bit18_shl_c` | the same, 0ef5's amount c | FAIL: 28 words, the request filed (bit 18 not on the sign), the CSP `start` |
| `halt_interrupt` | interrupt pending | FAIL: STOP 1157.P1 at 0ef2 (not admitted) |
| `halt_pmpf` | PMPF set | FAIL: STOP 1157.P1 at 787e (the PMPF arm via 0351 -> 75b6, a read of memory never written) |

u4_lockstep (`u4_lockstep.py inject halt_shl_bsv`, 0ef5 removed from
`PimKl1Pu.bsv`'s shift list): caught, 2 runs FAIL, the sweep and ipl at
0ef5 (bsv #35, ALU operation not modelled).

**Pins moved (both PUs matched word for word, lockstep PASS, 16 runs):**
- u4_lockstep ipl (40558, 0, None, 6349) -> (40585, 0, None, 6354):
  halt's 27 words and 5 pokes.
- sweep (21264, 2291, '7fff', 45889) -> (21265, 2290, '7fff', 45891):
  0ef5 now forms a record.
- coverage 1161 -> 1170 (ref/pu and the Bluespec PU): 0ef0 0ef1 0ef4
  0ef5 0ef7-0efb.
- pimf_vs_u3e: unchanged, PASS 1152/1152.

**Re-diff and suite (probe head 0b38512f).**
- `tools/inject_rediff.sh 7723bdfa`: 472 re-run: 0 lost, 0 gained, 0
  removed, 15 added (the probe's, all caught). 233 changed, each caught
  before and after (exit 1 -> 1), with only the output text different:
  - 232 u3e_ipl: the new `probe_separate` line, the reworded stop and the
    probe summary;
  - 1 u3_goals `execute_mdr1_stale`: a traceback path.
- Full suite: PASS (21 expected FAIL lines): u3e ipl 1148/1157, dcode_sites
  PASS 41, pimf vs u3e 1152/1152, lockstep PASS (16 runs). quick_checks
  PASS (35).

## U3e, F3 family (C): what the CSP sends after idle (2026-12-06)

**Result: a documented negative. Nothing from the held CSP reaches the
PE past "idle reached".** STOP 1157 stays the last pinned match
(1148/1157, 23,421 words), and the probe stays 1 step. No u3e pin moves.
The new evidence is held CSP code run on psi/kl0.py:
`psi/csp_after_start.py`, pinned by `psi/test_csp_after_start.py`
(in run_tests.sh, 10 tests).

**The held boot throws no goal.** The pseudo `start_pimos/2` @142 (the
target of boot.init's `start(pimos,"20c")`, via csp_boot_command
start_pimos/1 @2cd) has three arms, keyed on the address. The keys are
put_integer (KL0 `a7`) immediates: 20c at @142, 200 at @15c.

| address | what the held clause does | run on kl0 (OBSERVED) |
|---|---|---|
| 20c | `system_start`, then self `put(pc, 200)`, `get_pe(0, PE)`, PE `put(pc, 20c)`, local `start/1` @f9: one_of_pe, candidate_pe, start_pe, continue, and as its last call the CSP's wait loop `pe_halt_wait_and_go/2`. No packet. | after ipl: pe_state run(0), then a stop at `pseudo_pe_process alive/1` (the pseudo PE processes, psi/csp_pmp.py, are not built in this machine); the sends after system_start are read statically. |
| 200 | `start_pimos_2/2` @1ea: parameter boot, fep, number_of_feps, number_of_pes, ipl_offset; the front end's `throw_goal_and_read/6`; `write`; `start/2` @22 (check_ipl_offset @19b, system_start, put(pc, Addr), start/1). | after ipl: two packets, then the console line "Throw_goal & read Messages were thrown from FEP1 to PE0. (Number of FEPs = 1 Offset = 16'5c)", then run(0) and the same alive/1 stop. Without ipl: "Abnormal start : IPL is not done yet !!!". |
| other | "Abnormal start address : \x ! continue (y/n) ?"; on y the 20c arm (@174-175). | 202: the prompt, then blt 81 (the console read) refuses. |

So the order, from held clauses:
- With **20c** (boot.init): the PE starts at KL1-B 20c, u3e's START. The
  CSP then sits in `pe_halt_wait_and_go/2` (csp_stream_interface @113 ->
  `$or$10/5` @3c5). On an interrupt it runs interrupt_processor and waits
  again; on control-C it stops the PEs. Read statically, the wait also
  returns when a halt is answered `stop`: `$or$11` @3a3 has a `c0; f0`
  alternative, and the pseudo `restart/3`'s stop and hard_error arms end
  in `fe` (fail). **It sends nothing while the PE idles.** In u3e the
  goals at 1157 come from the OURS bench goal, queued by the harness; the
  held 20c path queues none.
- The step from boot.init's "20c" to `pes start_pimos(20c)` (csp_boot_command
  start_pimos/1 @2cd, hex_to_dec) is read statically; the runs send
  `start_pimos` to the pes directly.
- The arms rest on eight cells, pinned as ARMS: `a7 02 02 0c` (A2 := 20c)
  @142, `f2 01 02 17` (else to @15c) @143, `62 .. -> @f9` (the last call:
  the 20c arm ends in start/1) @15b, `a7 02 02 00` (200) @15c, its test
  @15d, `61 -> @1ea` @15e, and the retry `a7 01 02 0c`, `61 -> @142` at
  @174-175.
- With **200** (GO/PIMos 200, not in boot.init): the goal packet and a
  read packet go out **first**, and then the PE starts at KL1-B 200.
- The real PIM/m clause, `csp_pe_control start_pimos/2` @f1, has no
  address arms: `start_through/3`, then `throw_goal_and_read/5`, `write`,
  the FEP's `put(mpcntset, ..)`, then `pe_halt_wait_and_go/2`. No held
  class defines `throw_goal_and_read/5` (only `pimos_front_end
  throw_goal_and_read/6` @b7, which also takes number_of_pes).

**The halt answers** (HELD; pinned as HALT_KEYS):
- Real `csp_halt_interrupt halt_check/4` @71f: 1000, 1001 and 3000
  answer `start`; any other word `cpu_halt`, `stop`. Its `restart/2` @5c
  on `stop`: start_flag_off, then `stop_command/1`, the CSP's prompt. No
  restart, nothing sent. So the probe's halt (7ff9 = 0) ends the CSP's
  part too.
- Pseudo `pseudo_csp_halt_interrupt halt_check/3` @2ca: 1000 and 1001
  only (no 3000). It is reached from `pe_halt_interrupt/5` @84's key 16,
  and `pes_halt_interrupt/6` @63 sends `system_stop/1` before it asks.
- How the pseudo's key 16 relates to the firmware's console request 80
  at 7ff8 is NOT decided (`process_interrupt/4` not traced). The probe's
  citation of the real class stands for the firmware's 7ff8 words.

**The two packets** (held code on kl0, OBSERVED). The path is
`pimos_front_end throw_goal_and_read/6` @b7 -> `kl1_message_handler
throw_goal/7` @21d -> `make_throw_goal_packet/7` @388 -> the output
network handler's `put/2`, then `read/3` -> `read/4` @a2 -> a read
packet. Byte positions were found by varying one argument at a time:
- the goal packet is 72 bytes. Byte 1 is the boot PE, byte 3 is
  80 + fep. Bytes 15-18 are number_of_pes. Byte 39 is number_of_feps,
  the goal's argument count.
- Each argument is 5 bytes `{32, boot, 20, 00, id}`, ids 1, 3, and so
  on. 32 is EXREFo in asm/kbn.py's TAGS, so these are variables the CSP
  exports (number_of_feps 1-4 run; 0, 5 and 6 fail).
- The code part, bytes 60-71, starts `{26, 34}` (COD, EXVALo) and holds
  ipl_offset at byte 69.
- The read packet (15 bytes) names export id 1: the CSP reads the goal's
  first argument back.
- Inside start(pimos, 200), after the held init and ipl, fep is 7f
  (byte 3 = ff) and ipl_offset is 5c.
- NOT decided: which code the code part names. 5c is no field of the
  image's header, and the goal has number_of_feps arguments where the
  IPL's entry `ipl:boot` (stadr e0001e81) has none.

**Exactly what is missing to run past idle on held behaviour:**
1. On the held boot (20c), no CSP clause sends anything to an idle PE.
   What starts the IPL then is NOT decided. The held ipl/1 writes stadr
   (10 : 4b) = {COD, e0001e81}, `ipl:boot/0`, but no held word reads it:
   - the scan for the parameter-cell form (a word with EM low byte N, the
     next with EM 1a0) finds 204b (ihp, 4a) and 20fc (dmfp, 4f), the known
     readers, and none for bmadr (49) or stadr (4b), in the KL1 WCS and
     in syspsi (pinned as PARAM_READERS);
   - so the reader of stadr, if the firmware has one, is in another
     address form or in the unheld low KL1-B block (PIMM.PARAM's
     pre-IPL stadr is 204, and 209f-20a0 forms 204 in START's crr arm).
2. On the 200 path, the PE starts at KL1-B **200**: the firmware-named
   low block, which no held loader writes (the cell 202 negative list).
   The micro start's 201a-201b `pc := 200` arm is NOT decided.
3. The goal packet's delivery into the PE:
   - on the pseudo machine, through `pseudo_mpsi_network_handler
     send_to_PE/2` @33 (not run);
   - on the real one, the network. The firmware routine that receives a
     packet is not identified: no held mnemonic names one (sysinit's
     class-3 table has NOP, HALT, LOGEV, .., START, the console
     instructions), and VPIM names packet arrival as slit-check flag 0
     (`_NW_MSG_PACKET_ARV_EVENT`, bsc_slit_check.psl.c); PIM/m's pstr bit
     for it is NOT known.
4. The pseudo start step itself stops at `pseudo_pe_process alive/1`. Its
   PE processes are psi/csp_pmp.py's (P5b step 5), not wired into this
   machine.
5. The `throw_goal_and_read/5` receiver of the real clause is not held.

Also corrected above (the cell 202 negative list): start_pimos/2's
arms, and the put_integer immediates 200 / 20c that the integer-literal
grep missed.

**OURS wiring** (labelled in the file): the front end and message
handler are made by their held create/2 and create/3. The output
network handler and the PE-state window's run/2 are recorders. The
console's putf/3 takes `\d` and `\x` (INFERENCE from the held texts;
psi/csp_machine.py is not changed). The main program's fep slot is set
to the front end. The argument values of the stand-alone run (boot 0,
fep 0, number_of_feps 1, number_of_pes 1, ipl_offset 0) are OURS.

**Injections, OBSERVED** (`python3 tools/inject_run.py
tools/injections/csp_after_start.json`: 9 of 9 caught, as documented):

| injection | what is broken | failed |
|---|---|---|
| `order_reads_sorted` | the send order read sorted | test_order |
| `halt_keys_drop_1000` | key 1000 not read | test_halt_keys |
| `params_first_atom_kept` | each parameter/3 given the first atom | test_params |
| `netout_drops_read` | the read packet not recorded | test_packets, test_start, test_vary |
| `packet_byte_order` | each packet's bytes reversed | test_nfeps, test_packets, test_start, test_vary |
| `putf_x_decimal` | `\x` printed in decimal | test_start |
| `start_addr_20c_as_200` | start(pimos, 20c) run as 200 | test_start |
| `arms_drop_last_call` | the @15b last call not read | test_arms |
| `param_pair_base_1a1` | the parameter-cell form read at 1a1 | test_param_readers |

**Re-diff and suite** (head rebased onto f91fce31):
- `tools/inject_rediff.sh f91fce31`: 487 re-run, 0 lost, 0 gained, 0
  added, 0 removed; 1 changed, output only (u3_goals
  `execute_mdr1_stale`, a traceback path).
- Full suite: PASS (21 expected FAIL lines); u3e ipl 1148/1157, pimf vs
  u3e 1152/1152, no pin moved. quick_checks PASS (36).

## U3e, F3 family (C): the goal packet into the PE (2026-12-06)

**Result: the held CSP's goal packet reaches PE 0's network buffer, and
the firmware's receive routine is identified. The microcode does not yet
run on the packet.** u3e's pins do not move (1148/1157, STOP 1157 idle
reached, PROBE 202 1 step). New:
- `psi/csp_after_start.py`: the 200 arm to the CSP's wait, and the
  delivery (`psi/test_csp_after_start.py`, 13 tests);
- `ref/pu/u3e_packet.py`: the routine (static) and two probes (in
  run_tests.sh and inject_rediff.sh).

**Correction to "what the CSP sends after idle".** The stop at
`pseudo_pe_process alive/1` was a missing stand-in method. It was not
unbuilt PE processes: `csp_impl.build()` has run create/8 since
2026-12-03. The fix stands in `simpos##process alive/1`
(`psi/standin/process.esp`, INTERPOLATED: a process is alive until
release/1 marks it on_release). Its held use: set_pcb_entry/4 @cd and
its two siblings test it before the PCB write. With it:
- `start(pimos, 200)` after ipl runs through start/2 and start/1:
  one_of_pe, candidate_pe, start_pe, continue. candidate_pe (pseudo_mpc
  @147-15f) puts `{candidate_pe, ..}` on the main program's packet
  stream once mpc's control stream is set. That needs init/1's sends
  @1e2-1ed, run here in an OURS order. The arm reaches the CSP's wait,
  `pe_halt_wait_and_go/2`, and stops at `csp_stream_interface @127`,
  `stream_set get/2` (not stood in). That is the CSP waiting, as the
  static reading said.
- `start(pimos, 20c)` stops at `pseudo_csp_pes_control @153`: get_pe/3
  sent to the pes slot, a `monogyny_hash_index` (not stood in).

**How send_to_PE delivers** (held code on kl0, OBSERVED, pinned by
`check_deliver`):
- The PE side's network handler is pseudo_multi_psi's slot
  `network_handler`, made by create/8. It is a
  `pimscsi##pseudo_scsi_handler`, not the older
  `pseudo_mpsi_network_handler`.
- The front end's output goes to the main program's packet send stream
  (fep_invoker goal/8 @a8). pseudo_multi_psi's process drains it:
  `goal/1` @c2 -> `loop/2` -> `$or$3/4` @5e1 get/2 -> `execute/4` @10c,
  whose `device` arm @11f-12c sends send_to_PE/2. That process is not run
  (spawn_process/1 is not), so the recorded packets go to send_to_PE/2
  directly (an OURS hop).
- The path is `send_to_PE/2` @43 -> `send_packet/3` @11c -> `pseudo_memory
  write_packet/3` @87. write_packet reads physical word a1 (blt 72), the
  CSP's `pmp_ncab` (mreg/2 @388-389, HELD).
- PE p's entry is at [a1] + 4p: start, limit, write pointer, read
  pointer. Init writes PE 0's at 30000004 (30001808, 30003008, 30001808,
  30001808), and a second entry at 30000000.
- The packet goes in one byte a word (blt 73): the first byte | 100, the
  last | 180 (fill_buffer0 @2c7, fill_buffer @26b). Then comes the new
  write pointer. The goal packet lands at 30001808-3000184f, the read
  packet at 30001850-3000185e, and the pointer ends at 3000185f.
- Each send then stops in the packet's `log/1` (pimscsi##packet32 @57;
  the front end made a pimmcsp##packet). That is after the delivery.
- **The alias is INFERENCE (OURS).** Init writes a1, a2 and the network
  table into PE 0's memory with blt 83; write_packet reads and writes
  them with blt 72/73. Here they are one store: physical a1, a2 and area
  3 are PE 0's words. The grounds: the Pseudo PIM/m runs on one PSI-III,
  and create/8 puts the network area in area 3 of context 0.

**The firmware's receive routine: 46eb** (static, `u3e_packet.py`
ROUTINE / CALLERS / GUARD).
- Its held immediates name the CSP's cells:
  - `[bb]` rpkbl and `[ba]` rpkbb (mreg/2 @3f1, @3ed);
  - `(10 : 1a)` rpkbwp. The CSP's (10 : N) list has wpkbwp 18, wpkbrp 19,
    rpkbwp 1a and rpkbrp 1b;
  - `[a1]` pmp_ncab (46f3), the cell the CSP's write_packet reads.
- The names are HELD. Their expansion (receive packet buffer base, limit,
  write pointer, read pointer) is INFERENCE.
- So is the routine's job, read statically: it copies packets from the
  network area the CSP writes (through [a1]) into the PE's receive buffer.
  The probes stop before 46f3 and the loop 46fd-470f, so the direction
  and the copy are not run.
- Callers: proceed's event arm (21dc), 02ee, 0356 / 0358 (after 035c-035d
  read (10 : a1)), 05c8, 4726 and 46a6.
- 21dc runs when pstr bit 19 is set. 21d8 tests the bit, and 21d9 jumps
  to 21e0 when it is clear, as the pinned run (bit 16 only) does.
- So pstr bit 19 = "a packet arrived": INFERENCE. VPIM's packet arrival is
  SCR flag 0, in PIM/s numbering, so it is lineage only.
- What sets bit 19 is NOT found.

**The probes.** Each starts from the 1157 state with PE 0's network
words laid as the held CSP leaves them. The entry is OURS: a micro call
to 46eb in place of 21dc's. The steps are never matched.

| probe | words | stop |
|---|---|---|
| `receive` | 5 (46eb-46ef) | 46f0: (10 : 1a) rpkbwp never written |
| `receive_after_start_net` | 24 + 6 | 46f1: CNDF 1 (rassy `cond carry`) on rpkbwp vs rpkbrp |

- START's 20ae and 20af write (10 : 1a) and (10 : 1b) (:= [ba] and
  [ba] - 1), inside START's call to 209f (209f-20c0, ending in a return).
  u3e runs only 209f-20a8 (`u3_goals.CRR_ARM_END` = 20a9).
- The second probe runs 20a9-20c0 first (OURS order: after idle, not in
  START). Its 20aa read takes the MAR of the word before (e0004780). So
  its writes to (10 : 18), (10 : 19) and the cells 44, 47, 4c, 67, 68,
  6a, 800 and 900 are not evidence.
- Neither probe reads the packet words. The injection `no_net_words`
  moves neither probe, which is the OBSERVED form of that.

**Item 4: the stadr reader is found.**
- The old scan of the 1a0 + N pairs looked for the N word first. The
  other order (the 1a0 word first, then N on the same S2 select;
  `PARAM_READERS_BASE_FIRST`) finds 2032-2033.
- That is **`execute_first_predicate`**, decode 379 (PIMOS assembler
  opcode 23 79, `docs/kl1_encoding.md`: HELD name). It loads pc (R04)
  from [(10 : 4b)] (2034-2036).
- `readme/u2.md` read that cell as bmadr, by place. The CSP's mreg/2
  names (10 : 4b) stadr.
- So ipl/1's stadr = {COD, e0001e81} (ipl:boot/0) is read by an
  instruction, not by the boot.
- No word reads bmadr (49) in either form.
- A guess, NOT taken: that cell 200 (where the 200 arm starts the PE)
  holds `execute_first_predicate`. Nothing held lays cell 200.

**The missing pieces, narrowed** (there were five):
1. The 20c path: unchanged. Nothing sends to an idle PE.
2. Cell 200: still not held. New: execute_first_predicate is the held
   instruction that turns stadr into pc.
3. Packet receive: the routine is **identified** (46eb). It is blocked
   first by START's network set-up 20a9-20c0, which u3e does not run
   (20aa's address form), then by 46f1's CNDF 1. Who sets pstr bit 19 is
   not found.
4. The PE processes: done (alive/1), and the CSP reaches its wait. The
   pseudo_multi_psi process that drains the packet stream is not run
   (an OURS hop to send_to_PE/2).
5. `throw_goal_and_read/5`: still not held.

**Injections, OBSERVED.**
- `u3e_packet.py --inject`, 7 of 7 caught:
  - no_net_words: net_words
  - entry_46ec: receive, receive_after_start_net
  - skip_start_net: receive_after_start_net
  - rpkb_swap: both probes
  - guard_bit_18: guard
  - callers_jumps_only: callers
  - routine_imm_em1: routine
- `tools/inject_run.py tools/injections/csp_after_start.json`: 14
  injections, listed in the test's header.

## U3e, F3 family (C): the packet drained (2026-12-07)

**Result: the firmware takes the held CSP's goal packet into its receive
ring, on the held words.** The network poll sets pstr bit 19, proceed's
event arm calls the receive routine 46eb, and 46eb copies the 87 bytes,
clears bit 19 and sets bit 20. The arm runs on to 4820 and stops at 4828.
These are probes (`ref/pu/u3e_packet.py`, OURS entries, never matched).
u3e's pins do not move (1148/1157, STOP 1157 idle reached, PROBE 202 one
step), and routine_check is unchanged.

**What the receive routine needed** (word-scoped readings, the `PACKET_*`
sets in u3e_packet.py, put into pu.py's sets only while a probe runs):
- **peno.** 46f4-46f5 and the poll's 035e-035f read (10 : 0) peno: PE p's
  network entry is [a1] + (peno shift_left 2). The u3e state never had it.
  The held initialize writes it: csp_sys_init `$or$2/1` @3ae-3ba, put(peno,
  pe_number), 0 for PE 0 (OBSERVED: `psi/csp_after_start.py` run_init /
  check_init, test_init). The probes lay that one word.
- **46f1 CNDF 1 (item 2).** 46f1 computes rpkbrp - rpkbwp. Its COND is
  tested by 46fa's JMPF e (`cjump_time` 'prev': the words between form
  none). Read as 'carry' (rp >= wp unsigned, as pu.CND1_WORDS), it chooses
  the contiguous arm 46fb when rp >= wp and the wrapping arm 4707 otherwise.
  - At the held state (an empty ring, rp = wp - 1) both arms give the same
    writes: NOT discriminated there.
  - The wrap probe (OURS pointers, wp a000afe0) discriminates. 'carry'
    copies 32 bytes to rpkbl, wraps and copies 55 at rpkbb (wp :=
    a0003037). 'borrow' writes 55 bytes past rpkbl into srhtb a000b000..
    (injection cnd1_46f1_borrow).
  - So what passes 46f1 is a known (10 : 1a) / (10 : 1b), which START's
    20ae / 20af write.
- **46fb / 4707 form their own CNDF 1** (free - bytes), as 297a / 34db (a
  JMPF 1 word's CNDF, pu.J1_CNDF_WORDS's reading). 46fc / 4708's 'return?
  bit0' tests it: return when there is no room. Without it, they test 46fa's
  zero (false while bytes wait), always return, and the copy loop 46fd is
  unreachable from 46eb (injection j1_46fb_4707_off: 42 words, 0 bytes).
- 4709 CNDF 1 (the room to rpkbl): carry, NOT discriminated against borrow
  at the held state. 46f5 / 035f shift_left: the amount is 2, NOT
  discriminated (peno 0). 46fe ADF 3 (rassy's pair, as pu.ADF3_WORDS):
  discriminated by the bytes landing at rpkbb. 4704 sub_with_one (a - b -
  1, as pu.SUB_WITH_ONE_WORDS): the mask is exactly ~80000, so it clears
  the bit the poll set (a - b leaves it: sub1_4704_plain).

**The run** (receive_after_start_net, 226 words):
- START's 20a9-20c0 run first (OURS order), then 46eb.
- The 87 network bytes land at a0003000..a0003056 in order.
- rpkbwp := a0003057, and the network entry's write and read pointers are
  reset to its start, 30001808.
- pstr := 100000. rpkbrp stays a0002fff: the consumer is later code.

**Item 3: who sets pstr bit 19.**
- Census: 25 image-2 words write W1f (DSTF 1f, WRBF set). Two have 80000 in
  a rassy S2 immediate of the word or the three before it: 0366 and 21a1,
  both 'or' forms. Pinned as `bit19_writers`.
- The earlier search missed them because asm/mekbn's RTL prints the raw EM
  (`#40`), not rassy's rotated immediate (80000).
- **0366, the network poll 035c-0366** (RUN):
  - 035c-0363 read PE 0's entry ([a1] + 4·peno), its write and read
    pointers;
  - 0364 CNDF 2 zero of wp - rp;
  - 0365 'return?' when no bytes wait;
  - 0366 pstr |= 80000.
  - Probe `poll`: W1f := 80000. Probe `poll_empty` (wp = rp, OURS): returns
    at 0365, W1f 0.
  - Its one caller is 0354, after 0353's call 75b6 (the FEP send path,
    family D). The chain 0350-0358 is called by the console built-ins,
    HALT's PMPF arm, 211a (increment_resource_by_one's arm, decode 37a) and
    others, and 0356 / 0358 then jump to 46eb.
  - So the PE receives after a send (INFERENCE). No idle loop reaching 035c
    was found.
- **21a1, proceed's run-out arm 219b-21a1** (213e and 217d call 219b), NOT
  run. Bit 0 of ECR cell 10 (219e; no held source gives it) decides 21a0's
  'return?'; otherwise pstr |= 80000. This reads as a poll request when the
  reductions run out (INFERENCE).
- Bit 19 is cleared by the receive routine itself (4704-4705, RUN).
- So bit 19 means "the network area has bytes, or a poll is asked"
  (INFERENCE). The other bits set: 17 (02d7, 7c73), 18 (228e), 20 (46e6,
  4706), 21 (227b), 22 (7298), 16 (4d25).

**The event arm** (probe `event_arm`, 264 words):
- START's set-up, then the poll, then 21d7 (OURS entry, standing for an
  instruction end that tests pstr).
- 21d8 sees bit 19, and 21dc calls 46eb (the drain).
- 21df tests bit 17, the same 'xr shift_left EM1' form as
  pu.PROCEED_EVENT_SHIFT_WORDS (`PACKET_SHIFT_WORDS`; injection
  event_21df_off). Then come bit 22 and bit 23 (clear) and bit 20 (set).
- 21f4 calls 130b (R13's record, R15), then 21f7 calls 4820.
- **STOP 4828.** XR := S1 select 0 with WRBF set, right after 4827's
  special-register read of istr (SC1F e, EM1 22). That shape is neither
  3c45's (WRBF clear on the select-0 word) nor 3e40's (WRBF on the reading
  word). So DR vs R00 is NOT decided and the word is not admitted. Next:
  rassy's print of 4827-4828, and what 4820-4830 do with the ring (482a
  reads [bb] rpkbl, 482c the immediate 202).

**Item 1: START's network set-up in its own order** (not run in u3e):
- 20a8 YR := b8, 20a9 MAR1 := b8, and 20aa reads [b8] = wpkbb (mreg/2 @3e4).
- No held source writes b8:
  - PIMM.PARAM has no wpkbb or wpkbl line;
  - the held initialize writes 89 words, not b8 or b9 (check_init,
    OBSERVED);
  - `clear` writes nothing: the pseudo main program holds no clear/1 (the
    send is refused), and boot.init's clear_file is "(Don't care on
    Pseudo)".
- Run so (CRR_ARM_END 20c0, a scratch run), the boot stops at 20ac (CCF:
  write of MDR1, read from memory never written).
- START's set-up also writes (10 : 68), the OURS atom supply (u3e
  ATOM_SUPPLY). So it cannot simply join the boot.
- Next: a held source for wpkbb / wpkbl (the real Multi-PSI CSP's
  parameter file, not held), or an owner decision on an OURS value.

**A finding, not adopted:** the held initialize writes [a0] (pmp_pes) :=
1, where u3_goals.PARAM_A0 is OURS 0. u3e passes with either (a scratch
run): NOT discriminated. (Adopted in F4's thirty-third milestone:
PARAM_A0 is {INT, 1}; PIMOS's timers need it.)

**Item 4** (the pseudo_multi_psi process draining the packet stream) was
not reached in this milestone: the hop to send_to_PE/2 stays OURS.

**Injections, OBSERVED.**
- `u3e_packet.py --inject`: 14 of 14 caught, each with its set in the
  file's header. Seven are new: peno_unlaid, cnd1_46f1_borrow,
  j1_46fb_4707_off, adf3_46fe_off, sub1_4704_plain, shift_035f_off and
  event_21df_off. The old ones now also move the new probes.
- `tools/inject_run.py tools/injections/csp_after_start.json`: 16
  injections. The two new ones are init_peno_pe1 and init_context_0.

## U3e, F3 family (C): the event arm past 4828 (2026-12-07)

**Result: the event arm runs past 4828 into the packet reader and its
type dispatch, and stops twice for missing values.** These are probes
(`ref/pu/u3e_packet.py`). u3e's pins do not move (1148/1157, STOP 1157
idle reached, PROBE 202 one step).

**wpkbb / wpkbl (item 1): no held value.**
- Searched by content: the held initialize's 89 words, PIMM.PARAM, and
  pimmutil's parameter-file maker.
  - The maker's area map has a Read Packet Buffer and no write buffer.
  - Every held `.ptf` class that names wpkbb / wpkbl / wpkbwp / wpkbrp is
    an address table: pimmcsp `csp_system_address_table` @3e4 / @3e8 /
    @484 / @488, and the real Multi-PSI CSP's
    `mpsicsp##csp_system_address_table` @3da / @3de.
  - The held TR/TM PDFs have no text layer, so they were NOT searched.
- Readers in image 2 (rassy immediates):
  - b8 at 20a8 (START), 7511 and 7624;
  - b9 at 7914-796d, the send side, not run;
  - 0ee9 and 1b33 load b8 as a number.
- The value is OURS: `WPKBB` / `WPKBL` = a0020000 / a0027fff, in area 10
  past the SCSI records, the read buffer's size.
  - NOT discriminated: no run reads the write buffer.
  - Presence is discriminated (injection `wpkb_unlaid`: STOP 20ac).
- The probes now run START's set-up in its own order, from 20a8. It
  writes (10 : 18) wpkbwp := wpkbb and (10 : 19) := wpkbb. The other
  writes are pinned in `START_ORDER_PINNED`.
- **Finding, an owner decision.** In u3e's boot, START 20a8-20c0 (the
  check `start_in_order`, a scratch run) writes (10 : 68) := {INT, 0}
  at 20b4. That is over the OURS atom supply {ATOM, NEW_ATOM0}.
  - u3e falls to 472 matched, STOP 475 new_atom 4e8a (CNDF 1 not known;
    1e43 reads (10 : 68) = INT 0).
  - So the held boot starts the atom supply at INT 0, and the first
    new_atom takes another arm than pimm.py's.
  - The options: keep the OURS supply laid after START, or follow the
    firmware's arm. Not tuned here. u3e keeps `CRR_ARM_END` 20a9.

**START's own 2056-2061 now run in u3e's boot.**
- Where: after 208e's call, in START's order (`u3_goals.START_CLEARS`,
  for `START_CLEAR_PROGS` = {'ipl'}).
- What they do: they fill [be] - 40 .. (240 words) through 2059's call
  209b. Through 2099, with MAR1 := a9 / ad / c9 / cb (each mask cell,
  the base the cell before), they fill the four hash tables behtb,
  bihtb, srhtb and sridhtb with {ATOMo, 0}: 6720 writes in 6750 words.
- The pins are unchanged. The packet arm's import lookup reads these
  cells (injection `start_clears_off`: STOP 1f64).

**4828 (item 2): S1 select 0 with WRBF set = DR.**
- `pu.DR_SEL_WRBF_WORDS`, filled by the probe.
- rassy's sc1f/7 prints 'dr' for select 0 with WRBF 0 and 1 alike
  (HELD-SOURCE; the note at `RULES['s1_imm_wrbf']`).
- 4828's WRBF belongs to its DSTF (W1d).
- R00 has no writer, since DSTF 0 is no destination.
- XR := istr, 4827's read (SC1F e, EM1 22, WRBF clear: the DR_SREG form).
- Discriminated:
  - istr bit 15 (OURS 0 otherwise) turns 482b's branch to 7b36, an arm
    not run (`istr_bit15`);
  - off, STOP 4828 on R00 (`dr_4828_off`).

**The chain** (word-scoped, the `PACKET_*` sets, INFERENCE unless named):
- 4829: S2 select d with WRBF set = EM3 (as 4c5f), YR := 1, and 'xr
  shift_left 10' on istr.
- 482b: sub_with_one (wp - rp - 1: 57 bytes wait).
- 482f: pstr bit 17.
- 4832: carry (rp + 200 against rpkbl).
- **STOP 4833 (event_arm): (10 : 9) never written.**
  - It is read at 482f, put {INTo, it} at 4833, and stored back at 4837.
  - No held writer: it is not among the held initialize's 89 words or
    START's writes.
  - The CSP's (10 : N) list goes 8, 10, so 9 has no name.
  - The u3e state has the free lists (10 : 3)-(10 : 8) and
    (10 : a)-(10 : d), but not 9.
- The probe `event_arm_c9` lays (10 : 9) = {INT, 0} (OURS, as cleared
  memory) and runs on:
  - 4845 calls 42d0, the packet reader. 42d1 reads the first byte (100:
    the start mark, value 0) and compares it with peno. 41ee-41f0 read
    the next bytes. 41f0 is MCF set_exsw02 (rassy name, HELD-SOURCE; one
    flag with its cond, as exsw00's pair).
  - **The packet type dispatch.** 4846 alu := the byte, 4847 jr := it
    (DSTF e EM1 10, the previous word's ALU), 4848 goto 4800 | jr & f
    (as 1da3's multiway). Type 0 -> 4800 -> 11f0 -> 4249.
  - 41fa-4200 assemble a 32-bit word from four bytes: shifts 24 / 16 / 8;
    41fd-4200 MCF EM1 30 = rassy mc1 key 3 '++ sr', R01 + 1
    (`pu.MCF_30_SR_WORDS`, HELD-SOURCE name). The words are ff00000f and
    7fffffff (41fb's amount is discriminated: `shift_41fb_16` changes
    the entry).
  - 1f5e-1f78: the black import hash table lookup (bihtb a0010c00, mask
    7ff). Slot 3 is empty, so 1f48-1f4d take an entry from (10 : 1e) and
    1f72-1f78 write it: [a0011400..] = {01:ff00000f, 7fffffff, 1, ..,
    nil}, and slot 3 := a0011400. This reads as an import of the FEP's
    exported variable (INFERENCE).
  - **STOP 4258:** JMPF 8 with CNDF 7 EM1 28, rassy's 'cond tag0'
    (`pu.COND_UNKNOWN`). Not decided.
- NOT discriminated:
  - (10 : 9)'s value: 0 against any single bit gives the same run, and
    ffff returns at 4839 (`cell9_ffff`);
  - the shifts at 41fc / 424a / 424e;
  - wpkbb's value.

**The counted path past 1157: still blocked.**
- The held boot (start(pimos, 20c)) throws no goal.
- No held idle loop reaches the poll 035c.
- So the probes still enter by OURS calls.

Next:
- 4258's 'cond tag0' (rassy keys 28 / 29), then the rest of the type-0
  packet;
- the order of top:go1/4's first `supply_atom_number` against the
  IPL's first new_atom (below);
- a path from idle to the poll (21a1's run-out arm, or HALT's PMPF arm).

**Injections, OBSERVED** (`u3e_packet.py --inject`, each failing only the
checks in the file's header): 12 new, 26 in all, all caught.

## U3e: START in the firmware's own order (owner, 2026-12-07)

**Owner decision, 2026-12-07, in-session, on the (10 : 68) question:
"Follow firmware".**

- **What changed.** u3e's boot runs START 209f-20c0 whole, in its own
  order (`u3_goals.START_FULL_PROGS`, `START_NET_END` 20c0). wpkbb / wpkbl
  are laid first (`u3_goals.WPKB`, OURS). 20b4 writes (10 : 68) := {INT,
  0} over the OURS atom supply.
- **The new pin.** 472 of 1157 matched, 19663 words, STOP 475 new_atom
  4e8a, CNDF 1 (was 1148 / 1157 idle, 23421 words). PROBE 202's halt and
  the 1150.x steps no longer run.
- **The path to the stop.**
  - 1e43 reads (10 : 68) = INT 0, and 1e45 branches to 1e54.
  - 4e4f is shared by three slow arms: 1e02, 1e54 (new_atom) and 1f28.
    It backs MAR1 up from R04 and calls 4e84.
  - 4e84-4e88 read [3200 + (R00 >> 24)]. 1980 and 1b88 index the same
    table by a top byte. Nothing in this boot writes 3200.
  - What the table is (INFERENCE): per-cluster atom counters, indexed by
    the cluster byte. **Superseded 2026-12-07** ("the atom supply",
    below): 4e85 reads rassy's 'ir', so the index is the instruction's
    opcode. It is a per-opcode table, not a counter. Source: TM-1044 (VPIM) §2 アトム, checked in the held
    LaTeX `DOCUMENT/TM-1044.j/s2.tex` lines 248-266 (printed p.23), not the
    OCR. An atom number is 32 bits:
    - the upper 8 bits are the cluster number, or 0xFF for OS-reserved
      atoms;
    - the lower 24 bits are the cluster-local number, from 1;
    - [] is 0x00000000.
    new_atom builds numbers this way, so they are unique system-wide. The
    footnote says a real machine need not use VPIM's bit layout. Here R00
    is {INT, 0}, so the index is cluster 0.
- **How the held code fills the supply.** top:go1/4 is decompiled held
  binary (`ref/pimm/lockstep_atom.py`; no held source):
  - it first calls `supply_atom_number(512, 15872, _)`;
  - then `atom_number_server(..., 16384, 8192, 16777216, ...)` hands out
    blocks of 8192.
  - supply_atom_number is entry 1e5c. Through 0d88 / 1e60 it addresses
    a0000068 ((10 : 68)).
  - In pimm.py's 1157-step stream no supply_atom_number comes before
    new_atom at 475. So which comes first in the held boot is open.
  - u3e's ATOM_SUPPLY values stay **OURS**. VPIM's i_InitNewAtomCounter
    (ATOM:0, a counter with no supply) is a comparison only.
- **What still runs the old boot (OURS order, labelled).**
  - `u3e_ipl.py` runs it second, pinned at the old figures
    (`IPL_OLD_ORDER_PINNED`: 1148 / 1157, PROBE 202), so the checks of
    instructions 476-1157 and their injections keep a run that reaches
    them (without it, 100 u3e injections were lost).
  - `u3e_packet.py`'s probes boot with START's network set-up skipped,
    the only boot that reaches 1157. Their numbers are unchanged.
  - `ref/pimf/pimf_vs_u3e.py` compares the 472 boundaries (472/472
    equal) first, then the old boot's 1152 boundaries (1152/1152) as a
    second pinned compare. Its 8 injections run on the old boot
    (`record_u3e.load(old_order=True)`, cached apart in
    `u3e_boundaries_old_order.pkl`), since 6 of them sit past 472.
  - `ref/pu/routine_check.py` samples the old boot's record (to k 1152).
- **Pins moved.**
  - `pu_coverage` 1187 -> 1220 (both runs; START's network set-up and
    new_atom's empty-supply arm are new words).
  - `u4_lockstep` ipl (43573, 1, '4e8a', 2544): the Bluespec PU matches
    the stop; the old boot is the run `ipl_old_order` (47335, 0, None,
    6354).
  - BSV coverage 1220.

## U3e, F3 family (C): the atom supply (2026-12-07)

Checks: `ref/pu/u3e_atom.py`, 3 checks, in `run_tests.sh`. u3e's pins do
not move: 472 / 1157, STOP 475 new_atom 4e8a. The old boot stays at
1148 / 1157.

**1. Which comes first in the held boot (the order).**
- pimm.py runs the held `ipl:boot0/0` whole, top:go/4 included, from a
  fresh machine. The device `ref/pimm/fep.py` is attached as
  `ref_scsi.boot` attaches it.
- The first new_atom is cell 11188 (`ipl_loader:set_ipl_atoms/3`, u3e's
  475), at instruction 61255.
- Before it, nothing of top:go/4 .. go_pimos1/2 (cells 17361-17481)
  runs, nor any supply_atom_number or priority instruction. top:go is
  not picked in the first 300,000 instructions (scratch run).
- The reason is in boot0's KL1-B code (`asm/kl1decomp.py ipl`):
  - it enqueues close, top:go, load, ipl_files, scsi and create, in
    that order (7835-7866), and executes make_boot_info;
  - the goal stack is LIFO, so all of load/4's goals run before top:go;
  - `atom_table/1 -> set_ipl_atoms/3` needs nothing from the files.
- Label: INFERENCE. pimm.py's order stands in for the firmware's. The
  two agreed to u3e 1150, the first priority event (plan decision 4).
- A SCSI command that waits can suspend only the file goals; load/4
  stays above top:go either way.
- So the firmware's first new_atom meets the supply START left empty,
  (10 : 68) = {INT, 0}. The empty-supply arm 1e54 is the held path.
  Running supply_atom_number before 475 would be OURS order.

**2. supply_atom_number on the held words (entry 1e5c).**
- Run from a copy of the firmware's own state at 475, so MODEL-STARTED
  as to the state.
- The calls:
  - (512, 15872): top:go1/4's call (HELD, decompiled).
  - (24576, 8192): atom_number_server/7's first answer {Next + Size,
    Size}, from Next 16384 (HELD, decompiled).
- Set-up form (None, None): OURS, as new_atom's. 0d87 / 0d88 load the
  operands themselves.
- Call 1 takes the empty arm, 23 words (1e64 branches on (10 : 68)'s
  tag; the arm is 1e6d-1e78):
  - (10 : 68) := {ATOM, 200h}, the next atom new_atom reads at 1e43;
    (10 : 69) := 3e00h, the count it decrements at 1e45. **So X is the
    block's first number and Y its count.** `docs/pimm_semantics.md`
    had left this open.
  - The chain at (10 : 67) is walked (1e70-1e76, calling the wake
    routine 4d1a per entry) and left [] = {ATOM, 0}. START writes it
    []; so (10 : 67) is where goals wait for atoms (INFERENCE).
  - Done (A[z]) := INT 0 at once, so the client asks for the next block
    straight away.
- Call 2 takes the full arm, 45 words (1e65-1e6c):
  - the block is held behind the first: (10 : 6a) := {ATOM, 6000h},
    (10 : 6b) := 2000h;
  - Done is a fresh variable (f2000014);
  - (10 : 67) := {06, f2000013}, a hook on a new goal record (R1b's
    e0004f48, code {COD, 210}, the firmware's low D-code block), with
    R16 9 -> a.
  - Done is bound later, by a writer not run here. That fits
    `lockstep_atom.py`'s "give me more".
- Injections, OBSERVED:
  - `order_go_first` fails order;
  - `xy_swapped` fails supply_1 only;
  - `supply_form_off` fails supply_1 and supply_2.

**3. The 3200 table is per opcode, not per cluster.**
- 4e85 `MDR1 <- S2 select 0`. rassy's sc2f/8 key 0 prints `ir`
  (`asm/ptfdump.py pimmutil rassy --list`, @25a5-25a6 'get r6, ir';
  HELD-SOURCE name).
- At 475, ref/pu's IR is 22:d2050000, so 4e86's `>> 24` gives d2 and
  the cell read is 32d2. pu.py reads select 0 as R00 (no writer, INT 0),
  hence the old reading [3200].
- 1980 indexes the same table by the opcode of an instruction word,
  read at R04 - n on the exception path 1920 -> 192b -> 197e.
- In image 1 (= syspsi), 4ea1-4ea6 index a table at 3000 the same way.
  3200 = 3000 + 200h, and 200h + opcode is the decode index of class 2
  (GMI, tag 22; `asm/psdpim.py`).
- So 3000-33ff reads as a word per decode index (INFERENCE). The
  decode table's first words (`psdpim.py --table 2`, e.g. new_atom
  4a022024:03) were compared and do not obviously fit the decoder at
  4e93-4e98 / 1984. Their role is NOT decided.
- **No held writer found:**
  - image 2's only 3200 immediates are the three reads (1980, 1b88,
    4e84);
  - the CSP's impl writes pimm.MEkbn at 4200.. only
    (`psi/csp_impl.py`);
  - START's clears do not reach it.
- Leads not run:
  - image 1's init 043f (MDR1 := 3000, a copy loop into special
    registers, reached from 000a);
  - pimm.MEkbn's descriptors 1 / 2 (lists of decode indices);
  - sysinit / sysidat.
- The 4e4f arm also backs the PC up (R04 - 1), saves the argument
  registers (4e54-4e56) and makes {HOOKo, R10} (4e91). That is a goal
  saved to be re-run, not an exception (INFERENCE).

**Blockers past 475, and the next step.**
1. The per-opcode table: there is no value for cell 32d2. No constant
   is laid, because its layout is not decided.
2. Even with the table, the firmware saves new_atom's goal (waiting at
   (10 : 67)) where pimm.py hands out NEW_ATOM0 at once. The bench
   starts load/4 without top:go, so in u3e nothing would ever supply
   atoms. Matching past 475 needs one of three:
   - (a) pimm.py modelling the supply: new_atom waits on an empty
     supply, atoms from 512. A pimm.py change, owner decision;
   - (b) F4's real ipl:boot0 route, top:go included;
   - (c) an OURS supply laid before 475, which "Follow firmware" ruled
     out.

## U3e, F3 family (C) leftovers: the builtin table, 4258, the pseudo drain (2026-12-08)

Checks: `ref/pu/u3e_blttbl.py` (8 static checks, 6 injections) and
`ref/pu/u3e_packet.py` (event_arm_c9 re-pinned, 2 injections), both in
`run_tests.sh`. u3e's pins do not move (472 / 1157, STOP 475; old boot
1148 / 1157).

**1. What 3000-33ff is, and who writes it.**
- **The CSP reads it as its builtin table** (HELD-SOURCE). pimmcsp
  `csp_cstrace_handler` make_builtin_table/1 @15c puts 3000, 33ff, 32c0
  (KL0 put_integer @16b-@16d), and make_builtin_table/5 @3b2 reads each
  word with `get(mm, ..)`, the PE's main memory. (csp_pes firm_version/3
  sends the same get/4 with `wcs`.)
  - csp_pes holds `blttbl_size` 255 and `blttbl`.
  - `csp_kl1_blt_table` names the indices: 51 of them, all in 2c0-37a,
    and **2d2 = `newatm`**.
  - So [3000 + decode index] is one word per index, and 32d2 is
    new_atom's entry. The INFERENCE of 2026-12-07 now has a held reader
    and held names.
  - The words are what the trace handler's get_invoker/4 looks up: an
    invoker per builtin (INFERENCE from the names).
  - new_atom's slow arm 4e84-4e92 puts the word in W1a and builds a saved
    goal from it.
- **sysinit's loader does not write 32d2.** The block format is
  MEASURED; the loader's mechanism is INFERENCE.
  - The init microcode 5101-5123 loads MAR1 with a destination and calls
    5171 (or 51a8). The next JMPF 1 jump goes to a source block in the
    WCS image.
  - A block's header holds the count and a flag. Flag 1: one WCS word
    per memory word. Flag 0: four data words, then a word of eight tag
    bytes.
  - Blocks: 40, 200 (twice), 400, 800, 2000, 2800, 3000 and 3c00. A
    4a00 block comes from 7fe0, past sysinit's end: open.
  - The flag-1 block 5b80 -> 800-bff is pu_sysinit's mnemonic table, one
    name per decode index. That corroborates the reading.
  - The 3000 block covers **3000-320c only**:
    - 32 tag-0c pointers into the 3c00 block;
    - exception texts ("Exception (00) : (not defined)" ..);
    - then KL0 code.
  - That is the PSI-III's own use of 3000-320c, not a per-index table.
    The INFERENCE of "the goal packet into the PE" is that the PE shares
    the PSI-III's memory. If it does, the KL1 side must lay 3000-33ff
    again, by a writer not found.
- **No held writer of 3000-33ff (or of 32d2).** Searched by content:
  - Every microword of image 2, syspsi and sysinit, by S2 immediate
    (pinned `immediates`):
    - image 2: only the three reads 1980 / 1b88 / 4e84;
    - syspsi 6e04-6e0d: walks (1800, 7ff), (3000, 3ff) and (4000, 200)
      with reads (a dump-like region walk, INFERENCE);
    - sysinit 511a: the loader's destination.
  - The five CSP-side packages, by integer and put_integer constant
    (pinned `csp_constants`):
    - the reader above;
    - csp_halt_interrupt @726: 3000;
    - pimscsi scsi_device: 3100, twice;
    - 3201, at a header-like cell of 54 classes (version-like,
      INFERENCE).
  - Every module of the decompiled IPL, and the PIMOS KL1 source
    (pimos.tar.Z), for 3000-33ff literals: none. The IPL image loads at
    e0000000 (asm/kbn.py).
  - Loaded data: on the PSI-I, dispatch tables were written by a
    table-generation program, not by microcode (TR-021 §4.5, PDF p.27;
    `docs/psi1_microassembler.md`; PRINTED for the PSI-I, INFERENCE for
    the PU). So the loaded images were checked too, and none reaches the
    region:
    - pimm.MEkbn loads at 4200 (`asm/mekbn.py`), so 4200-189ff (decode
      table, descriptors, images);
    - pimm_ipl.kbn loads at e0000000, 18300 cells;
    - sysinit's blocks are the ones above, 3000-320c and 3c00-40c8;
    - the CSP writes MEkbn at 4200 only (`psi/csp_impl.py`).
    A table-maker of the PSI-I kind is not held (cf.
    `docs/named_not_held.md`).
- **Printed design intent, TM-290** (PIMOS 第1版概念仕様書, March 1987,
  printed pp.30-31, read on the page image; PRINTED, Multi-PSI era):
  - Atoms without print names come only from built-ins.
  - To keep the PEs' numbers apart, each PE's atom-number range is fixed
    in advance: a 24-bit number with the processor number in the top
    8 bits. Front end 100000-FFFFFF, PE#01 000000-00FFFF, PE#02
    010000-01FFFF, and so on.
  - PE#64 is printed 0F0000-0FFFFF, where the rule gives 3F0000: a
    printed slip.
  - The page ends: "this must be done at the firmware level; further
    study needed".
- The held PIM/m mechanism is not that scheme:
  - atoms come in blocks from a server (atom_number_server: (512, 15872),
    then (24576, 8192)) into (10 : 68) / (10 : 69);
  - VPIM puts the cluster number at bit 24 (`_NEW_ATOM_CL_NUM_OFST`);
  - TM-290 says nothing of the 3000 + index table.
- Lineage: the PSI-I's work-file register wf2d is 'scnt', the Symbol
  Counter, beside wf2b ecr and wf2c mcr (TR-021 Table 4.1, PDF p.29;
  `docs/psi1_microassembler.md`; PRINTED for the PSI-I). Read with
  TM-290's per-PE ranges, (10 : 68) / (10 : 69) look like the multi-PE
  form of a firmware symbol counter (INFERENCE for the PU).

**What F4 needs.**
- In the held boot order, the first new_atom (475) runs before any
  supply_atom_number (u3e_atom.py `order`). So on F4's real route too it
  takes the empty arm and reads [32d2].
- So owner decision 5 does not by itself get past 475. F4 needs a value
  for 32d2, the builtin table's new_atom word: either from a held writer
  not yet found, or from an owner decision on an OURS value.
- What 4e88-4e92 consume from the word is NOT decoded (decoded since,
  "decision 8" below):
  - 4e88 jumps to 4dbd on a CNDF d tag test of EM1 13 (**superseded**:
    4e88 is a JMPF 1 word, its CNDF the low address bits; the test is
    4e86's CNDF 9, IR's tag against 23, the class-3 arm);
  - the word goes to W1a;
  - it goes into the saved goal at 4e98's {3c, ..} write.

**2. 4258 'cond tag0'.**
- The stop was the JMPF 8, not the condition. A JMPF 8 word is rassy's
  arm 8, 'goto' short 'if cond' (HELD-SOURCE kind). Here it has CNDF 7
  EM1 28.
- The reading is word-scoped in `pu.JMPF8_TAG0_WORDS`, an inert set that
  the probe fills. The timing 'prev' is INFERENCE.
- 4258 tests 4257's 'cond sw00' (a firmware flag, set) and goes to 425b.
- Its own 'cond tag0' is tag bit 0 of the S1 value, W1b = 00:ff00000f:
  clear (pu RULES['em1_28_s1_read']). It is for 4259's conditional
  return, which is not run.
- 425b-4270 write the import entry's cell 3 := {FPREC, e0004f48}, R13's
  record. 11f1-11f3 read three more packet words.
- event_arm_c9: 396 words, **STOP 11f9**: JMPF 9 'call if cond' on
  11f8's CNDF 7 EM1 03, not decided.
- Injections, OBSERVED:
  - `jmpf8_4258_off`: STOP 4258 again;
  - `jmpf8_4258_not`: 4259 returns, then STOP 11f1 on memory never
    written.

**3. The pseudo delivery.** Decided from the held listing, not run
(`pmp_drain`).
- pseudo_multi_psi execute/4's device arm @11f sends unlock_buffer/1 to
  the fep_pe_instance, then send_to_PE/2 with the packet.
- A second clause (want_to_write_pe not nil) keeps the write queue:
  maintain_write_queue/1, then execute_for_device/3.
- The suspend_pe arm sends enter_write_queue/2.
- So the OURS hop is clause 1 without its unlock_buffer/1. The two are
  equal while no writer holds the PE's buffer (INFERENCE).
- Running the held arm is blocked by two things not stood in:
  - the stream element that fep_invoker goal/8 @a8 puts;
  - the process: spawn_process/1, and stream_set get/2 in $or$3/4 @5e1.
- The alias (physical a1 = PE 0's memory) stays INFERENCE.

**Injections, OBSERVED** (`u3e_blttbl.py --inject`, 6 of 6 caught; the
sets are in the file's header): blt_index_plus1, reader_base_3100,
loader_src_next, blocks_untagged, scan_no_syspsi, drain_order_swapped.

## U3e, decision 8: the builtin table's entry format, 32d2 laid (2026-12-08)

Owner decision 8 (`docs/pu_fast_plan.md`): an OURS value at 32d2, backed
by a format. Checks: `ref/pu/u3e_blttbl.py` (7 new checks, 10 new
injections; 15 checks, 16 injections in all). u3e's pins do not move
(472 / 1157, STOP 475 at 4e8a; old boot 1148 / 1157). The readings below
are word-scoped and inert in `pu.py` (`IR_S2_WORDS` empty), filled only
by the probe (`u3e_blttbl.BLT_RULES`, `apply_blttbl()`), so the Bluespec
lockstep's `ipl` pin stays (plan decision 2).

**1. What an entry is.** One 32-bit word per decode index. Fields:

| Bits | Firmware reader (new_atom's slow arm, run) | CSP reader (HELD-SOURCE) |
|---|---|---|
| 24 | 4e91 `W1a shift_left 7` sign; 4e92 calls 4ed5: the saved goal's hook {HOOKx, rec} instead of {HOOKo, rec} | Type = (W >> 16) /\ 1ff (get_type/3 @17d-@185) |
| 23..20 | 4e94-4e95 -> R03, the lc count of the loop 4e54-4e5f that saves W11..W17 (inputs) into the record | part of Type |
| 19..16 | 4e96-4e97 -> MDR2, the count of the loop 4e70-4e7f that makes a fresh variable per output (4ecc) into opd8.. | part of Type |
| 15..0 | not read on this path | Value = W /\ ffff; is_apply/2 @a3-@a8 wants 80; convert_goal_functor/4 @584-@598 then names the D-code goal `apply` |
| 31..25, tag | not read (the tag rides into R03, a scratch count) | masked off |

- 4e98 writes the record's cell 0: {3c, inputs + outputs}. 4e85 reads
  rassy's 'ir' (S2 select 0: HELD-SOURCE name; the whole word,
  INFERENCE), so the index is the opcode. 4e86's CNDF 9 sends tag 23
  (class 3) to 4dbd.
- The CSP's 9-bit Type is exactly the firmware's three fields, and both
  split the word at bit 16. That is the format's evidence (INFERENCE from
  two held readers, one run on the held words, one held listing).
- 1984 (from 1980 and 1b88, the exception path) reads the same two
  counts with >> 20 and >> 16 and a mask: a static reading, NOT run.
- **One rule:** entry = MRB << 24 | inputs << 20 | outputs << 16 | V.
  Inputs / outputs are the instruction's operand directions in PIMOS's
  compiler table (`asm/bltdir.py`, `blt.kl1` active_builtin/6,
  HELD-SOURCE; the 1992 source for the 1994 binaries).
  - Determined for the 48 CSP-named indices with directions; 3 have no
    operands (nop, exefp, irsco).
  - V = 80 for apply / apply_tracing / apply_spying (INFERENCE from the
    CSP's naming), and not 80 elsewhere.
  - NOT determined: MRB, other V values, bits 31..25, the tag.
  - Name check: the CSP's 2ff `monmod` is `set_timer` in
    `docs/kl1_encoding.md` (open).
- The three entries to 4e4f agree: unbound (io) and new_module (io) load
  W11, new_atom (o) does not (static; not a count discrimination).
- **A second table.** 4e9a calls 4eec, which reads [300 + opcode] (3d2
  for new_atom).
  - A COD word is returned and written to the record's code cell
    (rec + c). Another tag is indexed by IR's x field and read again
    (4ef3-4ef5, NOT run).
  - The CSP reads that code as a D-code whose cell holds the builtin
    instruction itself (get_op/2 @27c on it).
  - sysinit's two blocks at 200 hold {00, 0} at 3d2 (PSI-III data). No
    held writer.

**2. Laid (OURS, rows in `boot_assumptions.md`).**
- 32d2 := {INTo, 00010000}: new_atom 'o', 0 in, 1 out; MRB 0; V 0.
- 3d2 := {COD, 2d2}: the D-code cell 2d2 is never laid, so a wake of the
  goal stops loud.
- Word-scoped readings, INFERENCE: 4e85 'ir'; 4e8a CNDF 1 carry (R04 -
  c0000000: the code-in-heap arm 4e8d-4e8e saves a frame through 3331 /
  4ed7); shift_left at 4e91, 4e94, 4e96 and 4ede (W1f << 2, CNDF 3, as
  4cc5); 4e96's ALU constant EM1, shared with its YR immediate.
- **The run** (`na_run`, from a copy of u3e's state at 475): new_atom
  runs to its end, 100 held words. The firmware defers the atom:
  - A05 := a fresh variable f2000013;
  - a goal record {3c, 1}, the variable, code {COD, 2d2}, hooked
    {HOOKo, e00047e0} at (10 : 67), where supply_atom_number wakes
    waiters (u3e_atom.py);
  - R16 + 1, crr - 1; the current goal continues at the next cell.
- **u3e past 475** (its own harness, same rules and cells): 472 matched;
  then 475 runs its 100 words, and the compare with pimm.py differs there
  by design (pimm.py hands out NEW_ATOM0 at once). The bench does not go
  on: 476 onward needs a projection of the variable onto pimm.py's atom,
  or F4's real route (decision 5), where top:go's supply_atom_number
  later wakes the goal.

**3. The patch step** (pimmcsp, HELD-SOURCE listings, read, not run).
- csp_boot_command patch/1 @25a reads the slot patch_file (default
  "pmpsi:kl1pat.com"; the held boot.init names "pmpsi:pimm_patch.com").
  It calls get_command_file_processor/2 @26f and open_command_file/3
  (@576), then patch_exe/2 @4fd loops get_command/2 + command_processor/3
  (@581-@58b). So a `.com` patch is a CSP command file: one console
  command per line.
- The command set is csp_command_table's trailer (atom, boot, change,
  clear, display, impl, initialize, ipl, load, memory, parameter, pe,
  reset, set, ... version: 46 names, no `start`); csp_command_processor
  command/7 @b5 dispatches.
- `change` (csp_change_command change/3 @15) writes:
  - a register by name (register_type/3: normal or regfile, $or$0/8 @b7);
  - a memory word at Area:Offset (memory_address/2 @a7-@b0: Area < 16
    by @ab-@ac, `blt 66` less_than against 10; Area << 28 + Offset by
    @ae-@b0);
  - a WCS word (the `wcs` arm from @7e, its atom at @7f; the next arm
    at @91).
  The PE side: csp_pes_accessor change/3 @196, change/4 @1b5 ->
  change/5 @1c1; csp_pe_fep_commands change/3 @20e (get/3, put/3,
  register_width/3). The value syntax is not read here.
- `load` (csp_micro_loader load_kl1/2 @5f) loads a .kbn as an image
  (load_kl1/5 @1df: get_code_area/2, put ihp / stadr) or as a patch
  (load_kl1_patch/5 @261: get_code_area/2, put ihp,
  revise_indirection_table/5 @4f3). Both write the code area, not
  3000-33ff (INFERENCE from get_code_area). impl_file1's default is
  "pmpsi:kl1kp.kbn".
- init and impl (csp_boot_command initialize/1 @f0, impl/1 @2a5) send
  initialize/3 and impl/3 to csp_pes. impl/3 @113 is load_micro/2 alone
  (impl_file). initialize/3 @1ec: size_of_area5/2, a `put/4` to `wcs`
  (@1f7-@1f9), load_micro/2 twice (@1fd, @201), start/2 `csp`
  `go_and_wait` (@203-@20b), syspara_init/1 (@20e), netinit/1 (@211).
  What the loaded files write depends on their contents (none held for
  the real machine; on Pseudo the defaults are "(Don't care on Pseudo)";
  psi/csp_impl.py lays the held MEkbn at 4200). syspara_init/1 is the
  parameter loader's likely home (INFERENCE, NOT read).
- So a patch `.com` CAN write 3000-33ff (change, area 0), cell 200 (area
  0), (10 : 9) (Area a: a0000009), wpkbb / wpkbl (b8 / b9) and PE
  registers. That is capability, not evidence: no patch file is held,
  and INIT / CLEAR are "(Don't care on Pseudo)" in the held defaults.

## U3e, F3 (C) leftovers, second pass: the table's held names, 11f8, the drain (2026-12-10)

Checks: `ref/pu/u3e_blttbl.py` (3 new checks, `csp_constants` widened, 4
new injections; 18 checks, 20 injections) and `ref/pu/u3e_packet.py` (the
new check `c9_ovf`, 2 new injections; 16 checks, 30 injections). No pin
moves: u3e 472 / 1157 STOP 475; `event_arm_c9` stays 396 words, STOP
11f9; the Bluespec lockstep's `pkt` pin and the mirrored word sets are
untouched.

**1. The builtin table: named, still no writer.**
- **32d2 is two things.** The F4 fourteenth milestone's 32d2 is an
  image-2 microword (set_marked_value's select-d word,
  `0996bbe0820025b2`, read as R19). new_atom's 4e84 reads memory 3200 +
  opcode, and the CSP reads the table with `get(mm, ..)` (it uses `wcs`
  only for firm_version). Same number, two stores: the question is
  unchanged (`two_stores`).
- **Held names (HELD-SOURCE, `table_macro`).** pimmcsp
  `csp_cstrace_macro` is the compile-time macro table that
  `csp_cstrace_handler` is built with: 27 macros, each clause's constant
  in the trailer, in order.
  - 3000 `klb_instruction_type_table_base`, 32c0
    `kl1_instruction_type_table_base`, 33ff
    `kl1_instruction_type_table_end`: the reader's three put_integers.
    So the region is the KL1-B **instruction type table**, one word per
    decode index.
  - 16 one-bit types: proceed 1, execute 2, execute_external 4,
    enqueue_goal 8, .._with_priority 10, .._to_processor 20,
    .._external 40, **apply 80**, suspend 100, otherwise 200,
    read_eagerly 400, body_unification 800, **body_builtin 1000**,
    guard_builtin 2000, other_klb 4000, reserved 8000.
  - is_apply's 80 is apply_type. So an entry's bits 15..0 are the
    instruction's type flag (INFERENCE from the names; decision 8 had
    "V = 80 for apply, other V not determined").
  - new_atom's flag would be body_builtin_type 1000 (INFERENCE). Laid
    since F4's sixteenth milestone (2026-12-11): 32d2 = 00011000 in
    `blt_ours_default`. new_atom's path does not read bits 15..0
    (`undetermined`), so only `rule_table` discriminates it
    (`v_body_builtin_off`).
- **PIMM.PARAM (HELD-SOURCE, `param_step_table`).** Its "Console Break
  Control Table" section has `(step_control_table, 16'3000)`, "Step
  Control Table". The CSP's csbreak address table puts that name at
  offset 72 (the (10 : 72) cell, INFERENCE as the other (10 : N) names).
  No image-2 word names that cell by immediate. This is a base, not the
  contents.
- **Searched, no writer (counts).**
  - The five CSP-side packages (pimfep, pimscsi, pimmcsp, pimmutil,
    mpsicspR): 433 classes, 268,233 cells.
    - Constants now include get_integer (pmi 27) and hash keys, with
      positive controls (3000 / 33ff / 32c0 at cstrace_handler
      @16b-@16d). One new hit: csp_halt_interrupt @73e, the halt code
      3000 in halt_check/4 (1000 trace_begin, 1001 synchronized_gc,
      3000), not an address.
    - 449 cells use the atom `mm`. The writers (put/4) are
      console_break_main (the mode / step control words), goal_converter
      @4d3 / @4e0, pseudo_csp_init (the NCA), micro_loader (the code
      area) and pe_access_program (generic). None has a constant address
      in the region.
    - set_builtin_step ORs 400 into step_control_word, not into the
      table.
  - Every held archive under `docs/nonlocal`, by content: 367 archives,
    34,875 members and 2,847 loose files (PDFs and images excepted).
    - Patterns: blttbl, newatm, instruction_type_table, kl1kp, kl1pat,
      pimm_patch, body_builtin_type, klb_instruction, op_diff_invoker,
      make_builtin_table and step_control_table, each also in the ESP
      two-byte form (`#b#l#t#t#b#l`; positive control: pimmcsp.ptf).
    - Hits outside pimmcsp:
      - PIMM.PARAM;
      - boot.init (patch on, `pmpsi:pimm_patch.com`);
      - pimos.ipl's `pimm_patch_*360E.sav`: PIMOS KL1 patches, not the
        CSP command file;
      - `kl1cmp_blttbl`, the compiler's table, in the PDSS / GDCC
        sources and pimm_library360E.sav;
      - the PIMOS primers (`ifs/manuals/pimos/primer25.tex`,
        `primer15.j.tex`). Their Pseudo Multi-PSI boot files are IMPL
        `pmpsi:kl1kp.kbn` and PATCH `pmpsi:kl1pat.com`, with the
        auto-boot Patch switch ON.
  - Microcode images:
    - image 2: the three reads, as pinned;
    - image 1 = syspsi 0..57ff (checked);
    - syspsi: the 14 immediates. 13 are ALU constants (compare, or,
      subtract) or read bases, and 6e08 is the region walk's read. None
      is followed within 8 words by a store through a MAR loaded from it
      (static RTL reading, INFERENCE);
    - sysidat: decode-table data (410 words at 6800), not microwords;
    - sysinit: the 3000 block, as pinned.
  - OCR of the held PDFs (about 1,611 in the store), with
    `tools/ocr_grep.py`:
    - blttbl: only `kl1cmp_blttbl` (TM-720 p.59, TM-945 p.85, TM-958
      pp.71 and 171);
    - no hit for builtin or instruction-type table, newatm, or the
      Japanese table terms;
    - アトム番号: TM-290 p.52 (printed 48) says only that the atoms in
      CONTROL / RESULT messages need fixed numbers. TM-1044 p.23 is
      VPIM's 8 + 24-bit atom number.
  - VPIM (238 files): no such table. new_atom reads a global counter
    (`_NEW_ATOM_COUNTER_OFST`) and ORs the cluster number in at bit 24.
- **Corroboration (VPIM, HELD-SOURCE, not a cell).** Each body
  built-in's trace builds its argument vector with
  `f_MakeExcpNArgVect_<IO>_Sub`. That gives direction patterns for 31 of
  the CSP's 51 names (a scratch comparison, not a check).
  - 20 equal bltdir's exactly, new_atom's `O` among them.
  - 3 equal in counts but not in order: new_vector, new_string,
    set_vector_element.
  - 8 differ in counts: new_module, create_shoen, consume_resource,
    current_processor, merge, module_element, create_profiling_shoen,
    and 2ff monmod / set_timer (already open).
  - FINDING: VPIM does not confirm decision 8's in/out counts for those
    8. None of them is laid.
- **Most likely writer (INFERENCE): the patch step.** The held
  `boot.init` switches patch on with `pmpsi:pimm_patch.com`, and the
  primer's auto-boot does the same with `kl1pat.com`. A patch file's
  `change` can write area 0 ("decision 8" part 3). Neither file is held.

**2. 11f9: 11f8 is alf_overflow (INFERENCE, word-scoped, `c9_ovf`).**
- 11f8's EM is 0c00, so EM1 (bits 15-10) is 03. The extraction was
  re-checked after F4's 1020 correction (EM 2033: EM1 08, not 20).
  4257's EM1 10 and 4258's EM1 28 were re-checked too.
- EM1 03 is rassy position 3, `cond alf_overflow` (HELD-SOURCE name), on
  11f7's set_alf add.
  - 11f4-11f7: MAR1 := W15 + 6, then MDR1 := [C + 6] + W1d (the packet's
    quota).
  - 11f8 writes the sum back.
- It is read as `pu.ALF_OVF_WORDS` reads 101f and 1329. 101e-101f has
  the same shape: CCF 10, CNDF 7 EM1 03, and 1020 -> 1033 calls the same
  1035 that 11f9 calls.
- 11f9 is rassy's JMPF 9 arm, 'call' 'if cond' to 1035. `mekbn --dis`
  prints its own label, 'return bit0'.
- The run: 0 + 7effffff does not overflow, so 11f9 is not taken.
  - 11fc calls 159d (C + c += the quota).
  - Then 11fe-122e and the request send 4693-4696.
  - 447 words, STOP 4697 (MCF EM1 0a), a word F4 reads in its own group.
  - With F4's readings also applied (scratch, not pinned), it runs 493
    words to the micro-trap's 6c81 CCF 0e.
- NOT discriminated: the overflow's value (one instance). Only "a
  decided COND, false here" is discriminated.
- Injections, OBSERVED:
  - `c9_ovf_off`: STOP 11f9 again, 396 words;
  - `c9_ovf_taken`: 11f9 calls 1035, 413 words.
- The reading is kept out of `admitted()` and PROBES, so the lockstep's
  `pkt` and `sweep_on` pins and `PimKl1PuWords.bsv` do not move while F4
  re-pins them. Admitting 11f8 to the pkt group is for the F5 batch.

**3. The pseudo drain arm: not needed on F4's route.**
- F4's counted run starts from u3e's boot and the held ipl:boot0/0. Its
  packets are PE-internal: start_shoen's %start and the resource packets
  go through the firmware's own send path into the own receive ring
  (f4.md, twelfth milestone).
- F4 takes only INIT values from `psi/csp_after_start.py`: peno, and
  pecx / pecy.
- The OURS hop is still used in the CSP -> PE direction: by
  u3e_packet's probes (the goal packet of start(pimos, 200)) and, later,
  by FEP replies into the PE (f4.md's scsi test_unit_ready options).
- The CSP-boot milestone (P5b, the held pimmcsp boots the machine) is
  where the held drain process (execute/4 clause 1, with
  unlock_buffer/1) would replace it.
