# `psi/`: The KL0 interpreter (step 2)

Part of `psi/`; the index and the current state per topic are in
[`../README.md`](../README.md). Moved verbatim from the old `psi/README.md`
(base 80154f73) on 2026-11-30; dated sections are history, newest last.

<!-- verbatim: psi/README.md@80154f73 lines 306-489 -->
## The KL0 interpreter (step 2, 2026-11-24)

`kl0.py` runs the method bodies of the loaded classes. It is OURS: the
PSI's KL0 firmware is lost, and nothing here emulates it. It is a
WAM-shaped machine (`../docs/simpos/layers/KL0.md` §3) whose
instruction set is exactly the rows of `kl0_opcodes.tsv`.

**Opcodes are named only from known plaintext.** Each of the 132 rows
(100 at step 2, nine more at step 3c, four at step 3d, twelve at step 3e,
seven at step 3g)
cites a predicate whose compiled cells sit next to the held ESP clause
they came from (`pkg##class pred/arity @cell`, source file, clause).
An opcode without a row is refused loudly (`Refusal`, cause
`opcode`). So is an operand pattern the witnesses never showed, such
as a 16-bit immediate with its top bit set, or a three-register
built-in whose result register is not its first operand (where no
witness shows it). The rows are
77 class-0 (`pmi`), 44 class-1 (`blt`) built-ins, 3 atom-cell forms
and 1 hash table (`cd00`). A few class-0 rows are opcodes whose
difference from a sibling is UNKNOWN (e.g. `24` beside `20`, `de`
beside `dd`). They execute alike, and their rows say so.

`fepread/witness.py`, written separately for `docs/fep_services.md`
§6, witnesses 40 readings. Where its rows and these overlap, they
agree, and 44 rows here cite it as an independent witness. Five rows
come from it: `pmi 37` (get_vector of n), and blt `25` (class object),
`62`/`64` (==) and `65` (\==). Its count of hash tables (0 misses over
142) agrees with the cell numbering above. Its finding that a `0308`
string's count is in bytes, not words, is now applied in
`librarian._term`.

**The string rows** (2026-11-24): blt `0b` string/3 (S, ^L, ^T),
`1c` new_string/3 (^S, L, T), `23` string_element/3 (S, I, ^E) and `2b`
set_string_element/3 (S, I, E), from paragraph's `time_graph_window`,
`g_dev`, `history_manipulator` and `view_select_menu`. new_string's
witnesses include S != T (`view_select_menu change/3`: `1c 04 00 01`,
the string out in A4), which settles which operand is the output. The
elements of a new string are 0 and their type is what T says (OURS:
neither is witnessed beyond the type). kl0's string object keeps its
type. In the six-package census, two methods get further:
`csp_default_write write/2` stops at `string/3` on an unbound argument,
and `state_pe reflesh/3` at a `draw_string/6` sent to an unbound
receiver.

**`:refute(Object, Method, Args)`** (TM-388 p.46, PDF p.58: class
`class`'s dynamic call) is modelled (OURS): the vector's elements become
the arguments after the receiver, and the method is sent to Object. It
is the second class-`class` method kl0 runs, after `new/2`.

MEASURED facts the witnesses settled:

- A predicate finds its entry cut barrier in register A_arity.
  kappa##kappaDBC_interface `pic/1` keeps A1 with `20 01 00`, cuts to
  it with `dd 01 01` and, after a call, reloads it from Y0 and cuts
  with `de 01 01`. Over the eleven packages:
  - in 1,464 of 1,464 `dd A n`, A is the predicate's arity and n the
    preceding allocate's size;
  - in 4,255 of 4,255 `de A n`, n is that size, and A is the arity in
    4,254.
- `blt 66 A B` succeeds if A_A < A_B, and `blt 67 A B` if A_A >= A_B.
  So `Y =< H/2` compiles to `67 H Y`.
- A hash table's entry target is the stored offset + 1.

PRINTED (since 2026-11-26): a disjunction `$or$N` (header kind 0x12) is
entered with its own barrier, so its `!` (d0) cuts only the
disjunction's alternatives, not the clause's. TM-388 §4.6 p.111
(Example 2) and App. G pp.161-162 say so ("differently from ! of
Prolog"). Held code relies on it: kappa2 stwin.esp `get_number/3`
answers `Number = abort` after an inner `!, fail`, and pb/hash.esp
`search_and_get/5` writes `!, relative_cut_and_fail(1)`, which would be
plain `fail` if `!` cut the clause. Until then kl0 kept the caller's
barrier (OURS: `pic/1`'s `$or$3/1`, `!` as d0 with A1 overwritten, fits
both readings). `test_espc.py` NestedDisjunction discriminates it.

**Method dispatch** goes through `Librarian.send` and runs TM-388
§3.4's combined method: before-demons, then the primaries as
alternatives, then after-demons. Class `class`'s `new/2` is OURS. It
builds an instance whose slots take their constant initial values. The
loader's `Slot.term` keeps a constant's pool tag, so a string initial
value stays a string (`paragraph_version` answers `string#"3500"`).

**Slots initialised by code** (2026-11-24). `new/2` runs them.

- The calling convention is MEASURED. All 424 slot-initialisation
  predicates of the eleven packages (kind 0x22: 33, kind 0x32: 391)
  have arity 1 and no receiver argument, and the value comes back in
  A0. The witness is `paragraph##time_graph_window display_pos/1`,
  compiled from p_tgraph.esp `(display_pos:=L :- :create(#list_index,L))`:
  `a9 01 ..` puts the class into A1, then `blt 25` and `pmi 74 01 02`
  send `create/2` with L still in A0. `espc.py` compiles this
  predicate cell for cell.
- The semantics are SOURCED from TM-388 §3.5, pp.49-50 (PDF pp.61-62,
  page images read).
  - An instance slot's value is computed when `new` makes the instance.
    A class slot's value is computed "when the class is generated".
  - If the predicate fails, `new` fails, or the class is not generated.
  - The order "is uncertain".
  - The predicate cannot use the object being made.
  - A slot may not hold an unbound variable (p.48).
  - `slot is Class` stores "an instance object for the class" (p.49,
    (3)). kl0 used to store the class object. It now makes the instance
    with `new/2`. Only kappa has such slots (102).
- OURS choices:
  - Each predicate runs on its own sub-machine, to its first solution.
    The sub-machine shares the code and the class slots.
  - The slots are filled in template order (the held templates list them
    in reverse source order).
  - Class slots are computed at the class's first class-slot access,
    standing in for load time.
  - An unbound value refuses (`slot init unbound`). A failing class-slot
    predicate refuses (`class not generated`).
- Tests are in `test_kl0.py` on kappa alone, against its source.
  - `kappaMDM_hash_table`'s `new_heap_vector(Table,128)` gives 128
    zeros.
  - `kappaMDM_access_right` makes two distinct hash tables, each with its
    own vector (a nested initialiser), and `faot` is
    `@max_faot_entry+1` = 21 long.
  - `kappaTBO_SDB_RUC_control`'s two-goal initialiser gives
    `{1,0,...}` of 21.
  - `kappaHLC_selection`'s `is` slots are instances, one with its own
    `is` slot.
  - `test_espc.py` checks the failure, unbound, class-slot and
    after-demon cases on compiled classes.
- No new opcode was needed. Of the 424 held predicates, 308 use only
  opcodes in the table. The other 116 use opcodes with no row: blt 1c
  (84), blt 3e (31), blt 35 (2), blt 54 and blt 2b (1 each). This is an
  ad hoc count, 2026-11-24.

**Results** (pinned in `test_kl0.py`):

- `pimfep##fep_command_code_table:convert/3`, run both ways, against
  the 104 `fep#name => code` macros of PIMOS's `pimos.vmac`:
  - 96 names agree, and none disagrees.
  - 4 names are only in the FEP table: `creation_fail` 900,
    `all_device_end` 901, `remote_echo_check` 902, `device_end` 903.
  - 8 names are only in PIMOS: `window`, `listing`, `deleted`,
    `next_filename`, `symbol`, `remote_socket`, `packet_last`,
    `packet_continued`.
  - Every clause ends in a cut. So code -> name answers one name per
    code, and 5 names lose to an earlier clause with the same code:
    `attention` (3, `control_c`), `euc` (1, `normal`), `jis`,
    `jiskanji`, `sjis`.
  - `convert(_,_)` has no solution.
- The paragraph classes against their held source:
  - `predicate_num_switch_icon` `get_code/4` gives `inc_predicate_num`
    up to Y0 = y + height/2 and `dec_predicate_num` past it
    (p_itool.esp, p_icon.esp).
  - A `list_index_buffer` goes through create, clear, add_last,
    add_first, count, get_contents(_with_key), search, search_num,
    remove (once found, then failing), get_partial_contents and
    remove_num. Every answer is the one p_buf.esp predicts.
  - `paragraph_version` gives "3500" where version.esp says "3200".
    This is the known version skew, not a fault.
  - `scroll_bottom_icon` `code/4` has two primaries, its own and
    `predicate_bottom_icon`'s. They answer as alternatives:
    `scroll_bottom`, then `bottom_predicate` (p_icon2.esp).
  - The 104 classes have no before- or after-demons, so demons are run
    but untested on held code. 14 of their methods have two primaries.
  - `time_graph_window:go/1` refuses at its send of `:create/3`,
    naming the class and its `simpos##` ancestors.
- The census. Every method of the 104 classes that need no SIMPOS (103
  have methods) is called once with unbound arguments. The receiver is
  the class, or a fresh instance. Of 530 methods, 303 succeed, 11 fail
  cleanly and 216 are refused. The refusals by cause:

  | Cause | Methods |
  |---|---|
  | no method (not in the receiver's class: a mixin's call left to the class it joins, or class `class`) | 55 |
  | no slot | 30 |
  | built-in on a bound argument of the wrong type | 24 |
  | unbound argument to a built-in | 17 |
  | unwitnessed operand | 17 |
  | unbound receiver | 13 |
  | receiver not an object (e.g. `send get_pes/2 to 0`) | 8 |
  | unnamed opcodes | 52 |

  The 52 come from 13 opcodes. The most common are blt e1 (14), pmi c8
  (8), pmi 6c (5) and pmi ca (5).
  - Most of the first five causes come from the census's own inputs
    (unbound arguments, a fresh instance of a mixin), not from the
    code.
  - No refusal is a `simpos##` call: these classes need no SIMPOS by
    construction.

<!-- end verbatim -->
