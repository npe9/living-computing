# `psi/`: ESP compiler history: the pimfep/pimscsi census, steps 3c to 3e (2026-11-24/25)

Part of `psi/`; the index and the current state per topic are in
[`../README.md`](../README.md). Moved verbatim from the old `psi/README.md`
(base 80154f73) on 2026-11-30; dated sections are history, newest last.

<!-- verbatim: psi/README.md@80154f73 lines 725-1433 -->
### The census of pimfep and pimscsi (`kl0.py census --fep`)

Every method of the 71 pimfep and pimscsi classes is called once, as
the census above calls the 104. The stand-ins are loaded. Before is
the tree at a214477a; after is the slot initialisation and the
stand-ins above. Both were run 2026-11-24 and compared method by
method.

| | methods | success | failure | refused | `slot init by code` |
|---|---|---|---|---|---|
| before | 1,215 | 486 | 50 | 679 | 195 |
| after | 1,228 | 501 | 50 | 677 | 0 |
| after the string built-ins, `string`, `:refute`, `tag_catch` | 1,228 | 515 | 51 | 662 | 0 |

- The 13 new methods are `list`'s, now inherited by
  `pimscsi##scsi_device`, which has `simpos##list` as a nature. All 13
  refuse, because its instances stop at a slot initialiser's SIMPOS
  call.
- Of the 195 that stopped at `new/2`:
  - 14 now succeed: the `stream/2` class method of 14 pimfep classes;
  - 112 reach a SIMPOS call;
  - 69 reach an opcode with no row.
- `pimfep##remote_stream`: `message_buffer/2` succeeds, and `get/2`
  now refuses on a receiver that is not an object (`receive/2` sent to
  `none`).
- No method changed between success and failure.
- After, the refusals rank: SIMPOS calls 301, receiver not an object
  81, missing opcodes 257 (blt 1c 78, blt 06 53, blt 0b 27, pmi b0
  19, ...), unbound receiver 24.
- The SIMPOS calls they stop at, by class and selector, name the next
  blockers:
  - `simpos##channel:create/2` (69);
  - `simpos##hash_index:create/3` (58);
  - `simpos##list_index:create/2` (20);
  - `simpos##process:create/3` (14);
  - `simpos##process:allow_forced_event/1` (6);
  - `simpos##process:tag_catch/9` (4).
- With the string built-ins, `string`, `:refute` and `tag_catch`
  (third row): 14 methods that stopped at `new_string/3` in a slot
  initialiser or body now succeed (`pimscsi##packet`'s four getters,
  `packet32`'s, `pseudo_scsi_handler:create/4`, ...); `packet32
  is_used/1` now fails cleanly. No method changed between success and
  failure. Of the 105 that stopped at blt 1c (78) or 0b (27), 50 reach
  a SIMPOS call, 23 an unbound argument and 9 another unnamed opcode. The refusals now rank: SIMPOS calls
  349, missing opcodes 161 (blt 06 53, pmi b0 19, blt 9a 12, pmi b4
  10, ...), receiver not an object 82, unbound receiver 25, unbound
  argument 24. The next blockers, by methods stopped:
  - `simpos##channel:create/2` (114);
  - `simpos##hash_index:create/3` (58);
  - `pimfep##pimos_window_editor:get_window/2` (21, a partial class);
  - `simpos##list_index:create/2` (20);
  - `simpos##process:create/3` (14);
  - `simpos##process:allow_forced_event/1` (9).
  
  21 more stop at `pimfep##pimos_window_editor:get_window/2`. That class
  is partial, so the method is in an unloaded ancestor.
- With step 3c's stand-ins (fourth row, 2026-11-24; each step rerun and
  compared method by method, nothing changed between success and
  failure):

  | step | methods | success | failure | refused |
  |---|---|---|---|---|
  | before (third row) | 1,228 | 515 | 51 | 662 |
  | `channel` | 1,228 | 558 | 51 | 619 |
  | `list_index`, `hash_index`, `process` `create/3`, `allow_forced_event/1` | 1,228 | 590 | 63 | 575 |
  | `process` accessors | 1,228 | 604 | 63 | 561 |
  | `standard_editor` | 1,229 | 605 | 63 | 561 |

  - 90 methods moved from refused to success, 12 from refused to
    failure (`scsi_device`'s `get_first/2`, `remove/2`, ... on an empty
    index; `pimos_socket_manager`'s `get_at/3`, `remove_at/3`;
    `as_pimos_string_io_device do_io/6`, `pimos_tcpip_socket accept/4`,
    `do_accept/3`), and `pimos_window_editor get_window/2` is a new method
    (it is the stand-in's, inherited).
  - `pimos_timer on_after/4` now gets through `allow_forced_event/1` and
    stops at blt 01.
  - The refusals now rank: SIMPOS calls 128, receiver not an object
    107, missing opcodes (blt 06 65, pmi b0 29, pmi b4 21, blt 9a 12,
    pmi ca 12, blt 54 12, blt 01 11, ...), unbound receiver 39, unbound
    argument 27.
  - The SIMPOS calls rank: the `lock/1` of four pimfep tables (7, 6, 5,
    5; partial classes: the method is in a `simpos##` ancestor),
    `trace:trace/1`, `common_network:is_installed/1`,
    `network_listener_buffer:create/4` (5 each), `library:assign/1`,
    `network_node_name:get_my_node/2`, `pimos_file:create/2`,
    `pmacs_window:create/3` (4 each), and class `message`'s
    `get_sender/2` (6, from pimscsi's `cmt` and `scsi`).
  - "Receiver not an object" grew by 21: the `pimos_window_editor`
    methods, whose window is 0 until `pmacs_window` is stood in.
- With step 3c's opcode rows and HELD-SOURCE classes (2026-11-24, the
  next section): 1,229 methods, 607 success, 101 failure, 521 refused.
  - 2 moved from refused to success: `pimscsi##packet` and `packet32`
    `get_message/2`, through `substring/4`.
  - 38 moved from refused to failure. Of these, 27 stopped at blt 06: the
    `reply_message/2`s and `assemble/3` in `fep_message_assembler`, and
    the `scsi_communicator` family. The other 11 stopped at blt 01: `pimos_timer`
    `on_after/4`, the `pimos_fep_initiation_table` setters, and others.
  - Every one of the 38 fails because the census passes unbound
    arguments: `integer/1` and `stack_vector/2` fail on an unbound
    variable. They are tests, so this is their answer, not a refusal. `on_after/4` given
    an integer gets to `alarm_watch:create/2`, which is not stood in.
  - No method moved between success and failure.
  - The refusals now rank: SIMPOS calls 128, receiver not an object
    108, unbound receiver 39, missing opcodes: blt 6e 38
    (`fep_message_assembler @50`, right after the `stack_vector`), pmi b0
    29, pmi b4 21, blt 9a 12, pmi ca 12, blt 54 12, ...; unbound
    argument 35.
  - The SIMPOS calls rank as in the fourth row: the four tables'
    `lock/1`, `trace:trace/1`, `common_network:is_installed/1`, and so on.

### Step 3c's opcode rows and HELD-SOURCE classes (2026-11-24)

- **Nine rows** (`kl0_opcodes.tsv`). Each comes from a single-construct
  held predicate whose only unrowed opcode is the one named, found by a
  miner over paragraph, kappa2 and utter:
  - blt 40 `add`;
  - blt 01 `integer`, blt 10 `unbound`, blt 16 `bound`: tests that fail;
  - blt 06 `stack_vector`;
  - blt 68 `equal_string`;
  - blt 33 `string_tail`;
  - blt 32 `substring` and blt 5c `search_character`. These two are two
    cells long: the fourth and fifth operands are the high bytes of the
    `integer` cell that follows.
- **Effect on `espc.py check`.**

  | Program | Compared / exact | Before |
  |---|---|---|
  | paragraph | 1,234 / 256 | 1,051 / 247 |
  | kappa2 | 12,479 / 1,485 | 10,641 / 1,361 |
  | utter | 559 / 109 | 521 / 101 |

  Compared method by method, no exact predicate was lost.
  - Two kappa2 `pic_up_log_data` clauses, reached now that `substring/4`
    compiles, refuse as `internal` (`temporary ... lost its register`). This is the
    same known weakness as the PCM pair, and it is there with the fixes
    below reverted.
  - kl0's census of the six held packages (530 methods) keeps 303 / 11
    / 216.
- **Two more espc register bugs**, found by `substring(S,H,T-H,P)` and
  `(S+1)-S`. `builtin()` and `arith()` marked a variable's register as a
  value while later operands were put, so a later operand reading the
  same variable raised KeyError. A variable's register now stays the
  variable's; its uncounted uses keep it live.
- **pmi b0**: this step reported no witness, naming only two held
  predicates with source. That was wrong: 12 kappa predicates use it, and
  `typewin.esp:259` and `PCAACCA.ESP:93` settle it as `{}` (step 3d,
  below).
- **HELD-SOURCE stand-ins.** `standin/name.esp`, `e_string.esp` and
  `pathname.esp` are morphana's `_simpos/` files: ICOT Free Software,
  (C)1992 ICOT, `ifs/natural-lang/cesp/morphana.tar.Z`.
  - Their stamps name SIMPOS's `world` directory, so they are SIMPOS's
    own classes as copied for Common ESP.
  - They are byte for byte as held except for:
    - the character set (EUC-JP to UTF-8);
    - one `% HELD-SOURCE: file:line` label above each method;
    - in `pathname`, the CESP port's changes undone where SIMPOS's form
      is evidenced, each marked `% [SIMPOS form restored N]`: the `/`
      separator back to `>`, and three commented-out clauses (logical
      names, `]`, Patch 6.13).
  - Kept and labelled `% [CESP, kept]`: `use_package(lax).` and
    `append/4`'s `convert_to_8(#cesp##string, ...)`. Its SIMPOS form is
    not evidenced, and kl0 refuses the send.
  - What runs:
    - `name`'s `ident/3`, `type/3`, `version/3` and `ident_type/3`;
    - `e_string`'s `split/4`.
  - What does not:
    - `pathname`'s `get_last/4` refuses. It searches backwards (B > E),
      which no witness shows. (Runs since 2026-12-01: kl0 blt 5c
      searches from the rear when B > E, PRINTED for KL1's built-in,
      INFERENCE for KL0; `mendels_drives.md` "The EXPAND drive's
      accessor and census-30 seed 40".)
    - `set_names/3` (`set_substring/4`) is refused, and pinned. The
      `qsort`/`partition` pair (`->`) compiles since 2026-11-26
      (section "If-then-else").
- **Symbolizer** (INTERPOLATED). `get_number/3` (number out, string in)
  and `get_number_string/3` (number in, string out) work on integers,
  in decimal with a leading `-`, from their call sites (cil
  `ms_cdn.esp:613`, morphana `name.esp:138`, ...).
  - A `.`, or a number that is not an integer, sends `float_number/3`,
    which kl0 refuses.
  - The atom methods (`enter_atom/3`, `get_atom/3`, ...) stay unstood:
    cil's KL0 list (`cil/src/cil_kl0.esp`) has only `new_atom/1` for
    atoms.
- **Next blockers**, by methods stopped:
  - blt 6e (38; `fep_message_assembler @50`, no source);
  - pmi b0 (29) and pmi b4 (21);
  - the `simpos##` `lock/1` of four pimfep tables;
  - `trace:trace/1`, `common_network:is_installed/1`,
    `network_listener_buffer:create/4`;
  - `message` `get_sender/2`;
  - `pmacs_window`;
  - `alarm_watch:create/2`.

### Step 3d's opcode rows (2026-11-24)

The step 3c blockers blt 6e, pmi b0 and pmi b4 all have witnesses in
kappa2, paragraph and utter. They were found by listing every held use
of each opcode (43, 85 and 346 uses) and reading the source of the
predicates in packages with source. Four rows were added, and three
rows gained a witnessed operand pattern:

- **blt 6e `vector_to_list(V, Tail, ^L)`.**
  - Witness: utter `dict_io.esp:53-56` (`sancho_dict get_value/4`,
    `6e 00 03 00` after `put r3, []`).
  - The operand roles are settled by kappa2 `BCMSEQUEN.ESP:432`
    (`devide_value/5`, `6e 03 00 00`: the vector in X3, the list out in
    A0).
  - TR-044 App A.8 (p.A-4) lists the 1984 two-argument form
    `vector_to_list(Vector, ^List)`. The held code's middle argument is
    the tail. That is INFERENCE: every call site passes `[]` or `_`.
  - Only `[]` is run. Another tail, and a heap vector, refuse.
  - The pimfep use, `fep_message_assembler @50`, passes `[]`.
- **blt 34 `set_subvector(V, P, L; S)`.** Two cells long, as substring.
  - Witness: `p_tgraph.esp:299` `set_subvector(Hv,0,4,{X,Y,W,H})`.
  - The argument order is TR-044 App A.4 (p.A-3).
- **pmi b0: put `{}`.** Witnesses: `typewin.esp:259`
  `:refute(PBEDIT,Item,{})` (`b0 01`) and `PCAACCA.ESP:93`
  `set_status(...,{})` (`b0 03`). Two more kappa uses agree.
  - sancho5's `b0 02` sits beside a `bind_hook/2` (blt 8a, no row) with
    no `{}` in its source. It neither confirms nor contradicts.
  - espc now puts `{}` with b0, not as a pool constant (OURS: only in a
    body put position).
- **pmi b4: put a four-element vector.** Witness: the same
  `p_tgraph.esp:299` goal, `b4 03` and four unify_value_p. espc now
  builds four-element vectors.
- **Wider operand patterns on old rows:**
  - blt 45 add_immediate with R != A: `bar_v.esp:384`, `45 00 01 06`.
  - blt 46 subtract_immediate with R != A: `as_pred.esp:254-256`,
    `46 04 0b 00`.
  - pmi a1 put_variable_t with A != X: `p_tgraph.esp:70-72`, `a1 00 02`.
    The one new variable goes into both registers.
- **Not extended by analogy.** pmi b1, b5, b6 and b7 have no row; each
  needs its own witness. Neither does `list_to_vector` (blt 6f).
- **Effect on `espc.py check`** (compared predicate by predicate, no
  exact predicate lost):

  | Program | Compared / exact | Before |
  |---|---|---|
  | paragraph | 1,241 / 258 | 1,234 / 256 |
  | kappa2 | 12,816 / 1,513 | 12,479 / 1,485 |
  | utter | 568 / 110 | 559 / 109 |

  - In `espc.py behave`, `array_index_buffer` and `wshell_buffer`
    `put_contents_with_key/2` now compile and agree with the held code.
  - The six-package census keeps 303 / 11 / 216. Six methods stop
    later: five at divide_immediate with R != A, still unwitnessed.
- **Effect on the FEP census.** The totals stay 607 / 101 / 521, but
  93 refused methods get further:
  - Of the 38 that stopped at blt 6e, 25 now run `assemble/3` to the
    string built-ins. They stop there on the census's own unbound
    message elements (`set_string_element` on an unbound argument). The
    other 13 get through `assemble/3` (after subtract_immediate with
    R != A) and stop at a `put/2` sent to 0, an unset stream slot.
  - The 29 that stopped at pmi b0: 16 reach
    `simpos##undefined_method:raise/2`, 3
    `process:throwing_hook/7`, 8 pmi ca and 2 an unbound receiver.
  - The 21 that stopped at pmi b4: 11 reach pmi c6, 3 pmi ca, 6 a
    `check_arguments/2` that is not in their class, 1
    `standard_temporary_menu:create/3`.
  - The 5 that stopped at pmi a1 with A != X reach an unbound receiver.

### Step 3d's stand-ins (2026-11-24)

No PRINTED or HELD-SOURCE body was found for any of the step 3c class
blockers: `finds.md` §1-3 and §5a-5b, the TR/TM OCR and the printed
listings name them at most. Ten classes were added, every method
INTERPOLATED and labelled with its sources. What is OURS is marked in
each file and in the last column:

| Class | Methods | Interpolated from | OURS |
|---|---|---|---|
| `as_class_with_lock` | `lock/1`, `unlock/1`, `locked/1` (class) | kappa2 `LOADER.ESP:133-153`, whose comment says `:lock` has `:unlock` as its alternative, so no `!` may follow it | a count in a class slot; a lock never waits (one process); `unlock/1` of an unlocked class succeeds |
| `with_lock` | the same, on instances | pimfep `fep_device_table` and `fep_node_table`, which bracket each method with `:lock` and a last-call `:unlock`; kappa2 `KP_DBOBF.ESP` | as above; the alternative unlock is INFERENCE from the class form |
| `as_message` | slots `sender`, `receiver`; `set_sender/2`, `get_sender/2` | TR-056 p.12 (PDF p14): a sender slot, a receiver slot and a body, and class `message` inherits `as_message`; TM-100 Fig. 3.7 | no receiver accessor (no caller) |
| `message` | nature `as_message`, slot `body`; `set_content/2`, `get_content/2` | TR-056 p.12; `required/classes.tsv`; pimscsi `cmt` | the body slot's name |
| `trace` | `trace/1` | pimfep `trace_string_io/1` (`:trace(#trace)`) | does nothing: no tracer |
| `common_network` | `is_installed/1` | pimfep `remote_stream`'s four create methods: none handles an uninstalled network | succeeds: no network is modelled |
| `network_listener_buffer` | `create/4` | gog-kl1 `COMMU.ESP:124-135`; pimfep `buffer/2` (`Buf, 2, 16`) and `sline_scsi_stream` (`Buf, 16250, 32`) | the two integers kept, meaning UNKNOWN |
| `alarm_watch` | `create/2`, `on_after/2`, `wait/1` | gog-kl1 `PLAYSLOT.ESP:81-86` ("timer wait"); pimfep `pimos_timer on_after/4` | `wait/1` returns at once: no clock |
| `time` | `create/2`, `set_count/2` | pimfep `pimos_timer on_after/4`; gog-kl1 `PLAYSLOT.ESP:83` | the count's unit UNKNOWN |
| `pmacs_window` | `create/3`, `create/4`, `get_editor/2` | `window.md` §2.11 (`disc/exshow.esp:23-35`); pimfep `pimfep_message_log`, `pimos_fep_superviser` | window and `standard_editor` made together; options ignored; no window protocol |

Not stood in, with the reason:

- `simpos##undefined_method:raise/2` (16 methods, pimscsi `cmt` and
  `scsi_low_if`, reached through pmi b0). TM-388 p.59 says
  `:undefined_method(...)` generates an exception. kl0 models no
  exceptions, so any answer would be a guess.
- `library:assign/1` (9): the Librarian class is large and not held;
  cil's `ds_bep.esp` `library_utility` (`:assign(#library)` at :3155)
  and `INSTALL.esp` only call it.
- `pmacs_window`'s window protocol (`activate/1` and the rest).
- `pimos_window_editor`'s 21 methods: their window slot stays 0 because
  the census makes the editor with `new/2`, not through
  `pmacs_window:create/3`.

Effect on the FEP census (each class added and rerun, compared method
by method against the census after step 3d's rows; no method moved out
of success):

| | methods | success | failure | refused |
|---|---|---|---|---|
| after step 3d's rows | 1,229 | 607 | 101 | 521 |
| with the ten stand-ins | 1,265 | 665 | 113 | 487 |

- 36 methods are new: the tables' inherited `lock/1`, `unlock/1`,
  `locked/1` (32 succeed; the 4 `locked/1` fail on an unlocked table).
- 26 moved from refused to success: the `buffer/2`s and
  `trace_string_io/1`s, `fep_device_table add_at/5` and two more under
  `lock/1`, `pimos_remote_login_socket_table`'s three class methods,
  `pimos_fep_superviser log_window/2`, `pimscsi##cmt` and `scsi`
  `command/2,3` and `set_command/2`, `packet create/2`,
  `pseudo_scsi shutdown/1`.
- 8 moved from refused to failure: `get_at/5`, `remove_at/5`,
  `remove_stream/3` and the socket tables' getters, past `lock/1` on an
  empty table. That is their answer, not a refusal.
- `pimos_timer on_after/4` given an integer now gets past
  `alarm_watch:create/2` to `fep_message_assembler @5b`
  (`set_string_element` on an unbound argument).
- The refusals now rank: receiver not an object 128, missing opcodes
  118 (pmi ca 23, pmi c6 18, blt 9a 12, blt 54 12, blt f2 10, ...),
  SIMPOS calls 102 (`undefined_method:raise/2` 16, `library:assign/1`
  9, `network_node_name:node_name/2` 6, `get_my_node/2` 4,
  `pimos_file:create/2` 4, `pmacs_window:activate/1` 3, ...), unbound
  argument 60, unbound receiver 46.

### Step 3e: pmi ca, the first-clause guard (2026-11-24)

pmi ca was the first missing opcode of the FEP census (23 methods). Its
row is witnessed in paragraph, with source:

- `h draw_string/6` @122, `ca 00 00 05`, atom `nil`, then a try chain
  (h.esp:189-190 `draw_string(nil,...):-!; draw_string(S,...):- ...`);
- `color_grade_example set_pattern/4`, `ca 00 00 01`, integer 256, then
  `get_integer`, `proceed` and no try chain (c_grade_ex.esp:125-126
  `set_pattern(256,_,_,_):-!; set_pattern(N,S,P1,P2):- ...`);
- `what_manipulator_shell show/2` (p_wshell.esp:370-374, `[]` against a
  list).

The reading: if A0 is bound and not the constant, jump to cell + 3 +
s16, which is the second clause; if it is the constant, or unbound, fall
through into the first clause. The unbound case is INFERENCE from the
source: both witnesses must bind an unbound first argument to the
constant, and a jump would skip that. MEASURED over the eleven packages
(a scratch survey, 2026-11-24): 1,025 uses, all with R = 0. The target
is always the cell after the first clause's last instruction. kl0 runs
only R = 0 and refuses any other register.

Tests (`test_kl0.py` `test_if_not_constant`): the handler on its
operands; `array_index_buffer set_all_at/2`, through `set_all/5`, the
form with no try chain (p_buf4.esp:98-102), sets one element of every
row; `h draw_string/6` takes clause 1 for `nil` and for an unbound
argument, and clause 2 for a string.

Effect, compared method by method:

- Six-package census: 303 / 11 / 216 becomes 307 / 12 / 211.
  `array_index_buffer` and `wshell_buffer` `set_all_at/2` and
  `reset_all_at/2` succeed. `csp_fep_main_program get/4` fails.
- `espc.py behave`: those four methods now agree with the compiled code
  (same outcome 94 -> 98). `espc.py check` is unchanged: espc does not
  emit ca.
- FEP census: 1,265 methods, 665 / 113 / 487 becomes 666 / 113 / 486.
  - `remote_pimfep_executor check_status/3` succeeds.
  - 22 refused methods stop later: 10 at "receiver not an object" (8
    in the `scsi_communicator` family, `cmt` and `scsi`, which send to a
    0 slot), 3 at blt 51, 3 at blt 3e, 2 at blt 50, 2 at `string/3` on
    0, 1 at an unbound receiver, and `pimos_window
    create_pimos_window/3` at the slot `activity` of the window, which
    is not in the `pmacs_window` stand-in.
  - No method moved out of success.

### Step 3e: blt f2, `==` as a test-and-branch (2026-11-24)

blt f2 (10 FEP methods) has 3,067 held uses. It is witnessed in
paragraph by `g_window.esp:15-17` and `:24-27`, two disjunctions of the
form `( X == c, !, Then ; Else )`:

- `$or$0/3`: put `color`, `f2 02 03 00`, then the execute of
  `create_pairs`. The jump lands on the `true` branch's `f0`.
- `$or$1/3`: put `act`, `f2 02 03 02`. The jump lands on the else
  branch's allocate.

In the same file, `Obj!color = color,!` (`=`) compiles to get_atom and a
cut, so f2 is `==`. It reads exactly as blt f0, `if_identical`: equal
goes on, anything else jumps to cell + 2 + c. How f2 differs from f0 is
UNKNOWN. Both usually follow a constant put into B, and they execute
alike, as 62 and 64 do. MEASURED (a scratch survey of all 3,067 uses):

- A != B in every use;
- the cell before the target is a proceed, an execute, a `fail` or a
  send's selector in all but about 130 uses, which are data cells that
  were not examined.

Test: `test_kl0.py` `test_if_identical_f2` runs both disjunctions on the
held code, for an equal and for an unequal value.

Effect on the FEP census (compared method by method): 666 / 113 / 486
becomes 667 / 120 / 478.

- 2 methods move from refused to success: `pimos_window_editor
  abort_getl/1` and `cmt show_status/1`.
- 6 move from refused to failure: the socket table's `add_at/3`,
  `get_at/3` and `remove_at/3` on an empty table, `scsi_device close/1`
  and `polling/1`, and `scsi_load_test create/4`.
- 2 stop later: `net_spawn_user spawn/7,8` at
  `network_node_name:get_my_node/2`.
- 1 moves from success to failure: `pimos_remote_login_socket_table
  locked/1`. This is a census order effect.
  - Before, `add_at/3` ran first and refused at f2 with the table still
    locked, so `locked/1` then succeeded.
  - Now `add_at/3` fails, its `:unlock` alternative runs, and `locked/1`
    fails.
  - On a fresh machine, `locked/1` fails with or without f2, as the
    other tables' `locked/1` do.

### Step 3e: `as_program`, PRINTED, and the program stack (2026-11-24)

`simpos##as_program` was the largest single SIMPOS blocker. Grouped by
ancestor, 30 FEP refusals were sends that fell to it: `create/2` 19,
`exit/1` 5, `class_object/2` 3, and others. A body is printed: TM-100
Figure 3.3, "Part of class 'as_program'" (PDF p11, transcribed in
`docs/simpos/printed/listings/tm0100_p11.esp`).

- **`standin/as_program.esp`** is that figure verbatim: `create/2`,
  and the instance methods `goal/1` (the default, a fact), `assign/1`,
  `resign/1`, `resign_core/1` and `invoke/1`. Every method is labelled
  PRINTED; nothing is corrected.
- **`process`** gains four INTERPOLATED methods, which the figure sends:
  - `add_program/2` and `remove_program/2` push and pop the printed
    `invocation_stack` list, with the top first (OURS);
  - `no_program/1` tests that the stack is empty;
  - `die/1` sets the status to `nil`, the printed slot comment's
    "nil(=dead)". Nothing is released.

  The sources are TM-100 p11's prose ("pushed onto the invocation stack
  ... popped ... If the stack becomes empty, the process terminates")
  and the figure's own comments.
- **kl0: a missing primary under a stand-in ancestor stays SIMPOS.** A
  stand-in is only part of the lost class. So when a class with a
  stand-in in its inheritance order has no primary for a selector, kl0
  now refuses the send as `simpos` ("no primary in the held classes;
  stand-in ancestors ..."), as it does for an unloaded ancestor.
  - Without this rule, loading `as_program` turned 7 refusals (the
    demon-only `exit/1`, `reset/4`, `carriage_return/1`) into failures,
    and one (`as_pimos_login_requester goal/1`) into "no method".
  - On the tree before `as_program`, the rule changes no census row.

Tests (`test_espc.py` `test_step3e_as_program`):

- `assign/1` pushes and leaves the process alive.
- `resign_core/1` pops and leaves it alive.
- `invoke/1` of the printed default goal pushes, runs it, pops, and
  kills the process (status `nil`).
- `create/2` inherited by `pimos_timer` makes a `pimos_timer`.
- `pimos_window_editor carriage_return/1` (demons only) refuses as
  SIMPOS.

Effect on the FEP census, compared method by method: 1,265 / 667 / 120
/ 478 becomes 1,403 / 782 / 121 / 500 (methods / success / failure /
refused).

- **138 new methods**: the inherited `create/2` (26 classes),
  `assign/1`, `invoke/1`, `resign/1` and `resign_core/1` (28 each).
  - 109 succeed.
  - 28 refuse, all `invoke/1`. They stop in the class's own `goal/1`:
    13 at a `put/2` to an unset 0 slot, 3 at `library:assign/1`, and
    others.
  - 1 fails: `pimos_timer resign_core/1`. The census runs every method
    on the one process. `pimos_timer`'s `resign/1` has just emptied the
    stack, so `resign_core/1` finds it empty. Later classes'
    `resign_core/1` succeed, because each refused `invoke/1` leaves its
    program on the stack.
- **6 move from refused to success**: the create methods that stopped at
  `create/2`. These are `fep_scsi_output create/7`,
  `pimfep_message_receiver create/8`, `pimfep_message_sender create/6`,
  `pimos_fep_superviser create/5`, `pimos_socket_receiver create/5` and
  `pimscsi_fep create/3`.
- **24 stop later**:
  - 11 at `process:status/3`, which the printed `activate/2` sends
    (`directory/10`, `create/9`, the `*_open/10`, `create_timer/9`,
    ...);
  - 11 at the stand-in rule above;
  - 1 at `process:invocation_stack/2` and 1 at
    `abort_handler:create/2`.
- No method moved out of success.

### Step 3e: the interrupt brackets, the vector puts, the bit operations (2026-11-24)

Ten rows, and R != A for two old ones. Each has a held predicate whose
cells sit beside their held source (re-read here; the merged
`docs/simpos/source_check_2026-11-24.md` listed most of them as leads).
MEASURED counts are scratch surveys of the eleven packages.

| Row | Reading | Witness (held source) |
|---|---|---|
| blt 9a, 9b | `inhibit_interrupt`, `allow_interrupt`: no-ops here (OURS: no interrupts are modelled) | TERMCODE.ESP:181-193, two brackets in source order; 14 and 17 uses, all `00 00 00` |
| pmi b1 | `put_vector_1` A | HLCAPRSUB.ESP:426-427 `{Group}`; 342 uses, one element cell after each |
| pmi b5 | `put_vector_5` A | receiver.esp:680-681 (A = 0), KP_MDMUGT.ESP:92-94 (A = 1); 144 uses, five elements after each |
| pmi b6 | `put_vector_6` A | p_MAIN.esp:443-444 (A = 0), KP_MDMSCT.ESP:142-144 (A = 1); 174 uses, six elements |
| pmi b7 | `put_vector_n` A, 0, n | p_icon.esp:226-229, n = 7; 67 uses, n elements after each, second byte 0 in all. A != 0 is not witnessed with source and refuses |
| blt 50 | `and` A, B, ^R | TERMCODE.ESP:188 (R = A), :85 (R = B) |
| blt 51 | `or` A, B, ^R | KP_TIMER.ESP:44, CONVERTER.ESP:41-45 (R != A) |
| blt 54 | `shift_left` X, N, ^R | CONVERTER.ESP:41-45 (R != X), KP_TIMER.ESP:43 |
| blt 55 | `shift_right` X, N, ^R | KP_TIMER.ESP:45 |
| blt 49, R != A | as before | c_grade_ex.esp:26 `49 00 0a 07` |
| blt 40, R != A | as before | p_wwin.esp:418-422 `40 00 01 01`, `40 00 02 02` |

What the 32-bit word does at its edges is not printed, so the bit rows
refuse it rather than guess. A negative operand refuses, as does a
shift count outside 0..31 and a left shift whose result reaches 2**31.
Two held idioms depend on it: KP_TIMER.ESP:43 `shift_left(Time1,31,T1)`
and the `set_integer` of KP_DBOFE.ESP:376-378. They are leads, not
witnesses.

Not added:

- blt 6f, `list_to_vector`, is witnessed (BCMSETSEQ.ESP:346-348, hash.esp:152,
  sancho1.esp:102), but what its third argument receives is not settled
  (NO SOURCE FOUND in the merged source check).
- The 9a/9b pairs of `pimmcsp##pseudo_pe_process` were not examined. In
  six of its predicates, a 9a has no 9b after it, or a 9b has none
  before it.

Tests (`test_kl0.py` `Step3eRows`):

- `test_interrupt_brackets`: the no-ops, and `pimfep_message_log log/2`
  run to its one solution.
- `test_vector_puts`: HLCAPRSUB.ESP's `make_nest_vector(2, a, F)` gives
  `{{a}}` on the held code. The handlers for b5, b6 and b7 are checked
  for length, the element pointer and b7's refusals.
- `test_bit_operations`: `kappa_converter`'s `get_integer` (CONVERTER.ESP:41-45) on the held code is
  `(H << 16) | L`, and `0x8000 << 16` refuses. TERMCODE.ESP's `and(Count,1,0)`
  disjunction gives 4 for 4 and 6 for 5. The handlers for shift_right,
  and, or and the refusals are checked too.
- `test_result_register`: R != A for 49 and 40.

Effect on the FEP census, compared method by method: 1,403 / 782 / 121
/ 500 becomes 1,403 / 784 / 123 / 496.

- 2 methods move from refused to success: `pimfep_message_log log/2`
  and `cmt make_CDB/3`.
- 2 move from refused to failure: `io/5` of `as_pimos_string_io_device`
  and `pimos_remote_login_replier`.
- 32 stop later, at pmi c6, `process:wait/1`, an unbound argument, and
  others.
- No method moved out of success.

The six-package census keeps its totals (211 / 307 / 12). The six
`draw/2` icons that stopped at divide_immediate's R != A now stop
later. Four stop at multiply_immediate's R != A, which is still
unwitnessed. Two stop at a `draw_line/8` sent to an unbound window.

### Step 3e: the census's slot constants and uncaught exceptions (2026-11-24)

Two FEP refusal causes turned out to be the census's own doing, or not a
gap at all.

**"Receiver not an object": 153, of which 139 are a census artifact.**
The census makes each receiver with new/2, not through the method that
creates it in SIMPOS. So a slot that the creator would have filled still
holds its template constant. A send to it, or a slot read from it, then
stops. A scratch probe (2026-11-24) measured the cases:

- 124 were sends to an integer slot that still held its template
  constant;
- 13 were sends to a slot whose constant is the atom `none`, and 1 to a
  `nil` slot.

(The probe ran before this milestone's opcode rows, when the total was
138. After the rows it is 153, and 139 of them are slot constants.)

kl0 now marks an integer that a slot's template constant put there
(`SlotConstant`, an `int` subclass, OURS). Arithmetic on it gives plain
integers. Only the refusal changes: a send to it, or a slot read from
it, is refused as **`receiver a slot constant`**.

- After this milestone's rows, 139 FEP refusals carry the new cause.
  The 14 atom cases stay `receiver not an object`: an atom slot is not
  marked, since `none` and `nil` are values a program also assigns.
- The six-package census's 8 such refusals are all slot constants.
- The fix the cause points at is to make the receivers through their
  creators. That is not done yet: it is per class (for example
  `pimos_window create_pimos_window/3` for `pimos_window_editor`).

**`undefined_method:raise/2` (16) is an exception, not a gap.**
`scsi_low_if`'s class `reset`, `initialize` and `shutdown` send
`:raise(#undefined_method, {Class, undefined_method, Class, {Method,
ArgVec, Addr}})` unless a subclass overrides them. TM-388 p.59 says a
missing method "generates an exception" through `:undefined_method/4`.
No exception handler, and no situation stack (TR-285 p.10), is modelled,
so nothing can catch it.

- kl0 now ends such a send with `Raised` (OURS), carrying the
  information term.
- The census records it as a new outcome, **`exception`**, an uncaught
  exception. Like success and failure, it counts as running to
  completion.

Tests (`test_kl0.py` `Step3eCensus`):

- `test_slot_constant`: an `array_index_buffer`'s `size` is marked, and
  `size + 1` is a plain int. A send to it gets the new cause; a send to a
  plain 0 gets the old one.
- `test_uncaught_exception`: `cmt`'s inherited class `reset/1` raises,
  with `undefined_method` and `reset` in its information. The census
  rows of `reset/1` and `initialize/1` are `exception`.

Effect on the FEP census, compared method by method: 1,403 / 784 / 123
/ 496 becomes 1,403 / 784 / 123 / 480, plus 16 `exception`.

- The 16 move from refused to exception.
- 148 change only their refusal's cause or detail. 139 take the new
  cause. In 9 built-in refusals (`string on 0`) the detail now names the
  slot constant.
- No method moved out of success.

The six-package census keeps its totals. 32 rows change only their
refusal: 8 take the new cause, and 24 have details that now name a slot
constant.

### Step 3e: `network_node_name`, and `pmacs_window`'s editor option (2026-11-24)

Two INTERPOLATED stand-ins; every method is labelled.

- **`standin/network_node_name.esp`** (new): one class slot holding
  this PSI's node name. Both `get_my_node/2` and `node_name/2` give it.
  - Sources: shell.md §2.3 and fixpoint.tsv, for PIMOS's
    `xrmonitor.esp:27-31` (held IFS source, USAGE: the node name as a
    host name). Also the held cells of `pimfep##fep_node_table`: its
    `initiate/1` stores `get_my_node`'s answer, and `local_node_name/2`
    stores `node_name`'s the same way.
  - That the two selectors name the same thing is INFERENCE from those
    two call sites.
  - The value `"psi"` is OURS. `fkpsi602` in shell.md is one site's
    name, not a default.
  - Not stood in: `node_full_name/3` and `node_type/3`.
- **`standin/pmacs_window.esp`** gains two things, from the held cells
  of `pimfep##pimos_window create_pimos_window/3`:
  - an `{editor, Class}` option. That method creates a window with
    `[{size,70,110}, {editor,#pimos_window_editor}]`. The editor is now
    made in that class, and in `standard_editor` without the option. An
    unbound option list, or an unbound option, is not an editor option.
  - an `activity` slot, which the same method sets to 1.
    `pimos_window` declares no such slot, so it is `pmacs_window`'s.
    Its meaning is UNKNOWN.
- **The header citations are corrected** (merged source check, rows
  SA36 and SA42). `exshow.esp:24` sends create/3, not create/4. The
  create/4 sends are kwic-esp `inEditor1.esp:151` and mendels
  `comp_win.esp:54-62`, as `subsystems/window.md` §2.11 now cites them
  (not re-read here). `standard_editor.esp`'s header no longer says
  that `pmacs_window` has no stand-in.

Test (`test_espc.py` `test_step3e_node_and_editor`):

- both selectors give `"psi"`, and `fep_node_table initiate/1` runs;
- `create_pimos_window/3` makes a window whose editor is a
  `pimos_window_editor` and whose activity is 1, and the editor points
  back at the window;
- `create/3` with an unbound option list makes a `standard_editor`, with
  activity 0.

Effect on the FEP census, compared method by method: 784 / 123 / 480 /
16 becomes 787 / 123 / 477 / 16 (success / failure / refused /
exception).

- 3 move from refused to success: `fep_node_table initiate/1` and
  `local_node_name/2`, and `pimos_window create_pimos_window/3`.
- 13 stop later. Five `fep_node_table` methods stop at an unbound
  argument, and the others at `nline` (not loaded), at
  `node_full_name/3` and at slot constants.
- No method moved out of success. A first draft without the unbound
  guard moved `pimos_window create/3` and `create/4` out of success: the
  census's unbound options matched `{editor, Class}` and left the class
  unbound.

### Step 3e: witness citations corrected, and the census after the merge (2026-11-25)

Three witness citations were re-read against the held kappa2 source
(`held.src_files('kappa2')`) and corrected. Only the citations change;
no handler does.

- `kappa##kappa_converter get_integer/4` (blt 51 R != A, blt 54) is
  `kernel/cnv/CONVERTER.ESP:41-45`, a four-argument class method of
  `kappa_converter`. The 3-argument `get_integer` at KP_DBO.ESP:400-404
  belongs to `kappaDBO_obj`, so it was the wrong file.
- `kappa##kappaMDM_schema_table search_record/5` (pmi b6, A != 0) is
  `kernel/mdm/KP_MDMSCT.ESP:132, 142-144`. The KP_MDMART.ESP clause is
  `kappaMDM_access_right_table`'s.
- blt 49's R != A cells in `color_grade_example draw/2` are at @3f-41
  (read from the loaded template), not @19.

After merging master at 296806e2, both censuses were rerun and compared
row by row with the tree before the merge (6c2fe38c, from `git
archive`). Both are identical: FEP 1,403 methods, 787 succeed / 123 fail
/ 477 refused / 16 exception, and the six-package census 530 methods,
307 / 12 / 211. The later merge of master at 710f3933 changed nothing in
`pim/`, and the totals were the same after it.

Step 3e as a whole, compared method by method with the tree at step 3d
(4e6a69ad, from `git archive`):

- FEP: 1,265 methods, 665 / 113 / 487 becomes 1,403, 787 / 123 / 477
  / 16 exception.
  - 138 methods are new (109 succeed, 28 refuse, 1 fails).
  - 14 move from refused to success, 8 from refused to failure, and 16
    from refused to exception.
  - One method moves out of success: `pimos_remote_login_socket_table
    locked/1`, the census order effect of blt f2 (above).
- Six packages: 303 / 11 / 216 becomes 307 / 12 / 211. Four refused
  methods succeed, one fails, and none moves out of success.

<!-- end verbatim -->
