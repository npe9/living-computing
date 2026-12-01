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
