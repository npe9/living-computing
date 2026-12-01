# `psi/`: ESP compiler history: the source check applied, strings, step 3f (2026-11-25)

Part of `psi/`; the index and the current state per topic are in
[`../README.md`](../README.md). Moved verbatim from the old `psi/README.md`
(base 80154f73) on 2026-11-30; dated sections are history, newest last.

<!-- verbatim: psi/README.md@80154f73 lines 1434-2063 -->
### The source check applied: labels and citations (2026-11-25)

`docs/simpos/source_check_2026-11-24.md` §5 proposed label and citation
changes for the stand-ins (P-s1 to P-s20). Each was re-checked before
it was applied: page images for the TR/TM citations, the held file and
line for source citations. The status of each is marked in that file's
§5. Only labels and comments change, so the census is unchanged
(rerun, row by row).

- Corrections of fact in a label: `semaphore` (TR-056 p11 does print a
  stream-based `:p`/`:v`/`:init`, an earlier design, cited and not
  transcribed); `message` and `as_message` (their nature and slots are
  printed in TR-056's prose, so they are `PRINTED (prose)`, the slot
  name `body` being OURS); `stream` (the classes it said had "no
  stand-in yet" have stand-ins); `time` (the count is in MILLISECONDS,
  CH_CLOCK.ESP:60); `pathname` (`remote_or_local/6`, not
  `remove_or_local/6`).
- One audit citation did not match its file: `pathname`'s
  `remote_or_local/6` is not at cil `ms_ist.esp`:251/1668/1793 or
  `ds_fep.esp`:912. It is cited from cal-esp `deb2.12/init.esp`:314
  and cil `src/ds_fep.esp`:909 instead.
- `network_listener_buffer`: TM-388 PDF p29 lists four element widths
  (1, 8, 16, 32), not the audit's "16 or 32".
- Not applied: `hash_index`'s `put_at/3` and the IPSJ citation for
  `pmacs_window`, both optional in the audit (new behaviour or a
  citation not re-read here, so out of a labels-only change).
- `required/classes.tsv`'s `time` row now has get_count/2 and
  set_count/2. The table is generated, so the generator changed:
  `asm/simpos_census/espscan.py` learns that `time` `now/2` returns an
  instance (`INSTANCE_RESULT`, READ from CH_CLOCK.ESP:33-34, 59-60). The
  whole scan was rerun: the committed generator reproduces every
  committed table byte for byte, and the change moves only `time`'s
  sends (`time` gains get_count/2, set_count/2, get_value/5, minus/3;
  the full set is 3,474 keys, was 3,470).
- P-f2: `asm/ptfdump.py`, `fepread/ptfread.py` and `fepread/README.md`
  now say that the opcode NUMBERS are printed nowhere, but the
  MNEMONICS are (TM-444, TR-236).
- `test_espc.test_source_check_labels` pins the corrected statements
  and the absence of the stale ones.

### The source check applied: the opcode table (2026-11-25)

The §5 proposals P-k0 to P-k9 for `kl0_opcodes.tsv`, each re-checked:
the witness cells re-read with `fepread/ptfread.py`, the source lines
in fresh extractions, the counts re-run by an independent clause-scoped
def-use count (each clause starts at the entry and after every try
instruction).

- Mnemonics bound to numbers (INFERENCE bindings, each with its count;
  the handler is unchanged, renamed or aliased):
  - pmi 42 `unify_value_p` (Y made by unify_variable_p in 1,277 of
    2,785 uses), 44 `unify_local_value_p` (Y never made by
    unify_variable_p, 0 of 6,805; by put_variable_p in 3,690), 43
    `unify_value_t`, 45 `unify_local_value_t` (X a head argument or its
    copy in 6,451 of 6,639): TM-444 PDF p31 ex. 8, TR-236 Fig. 1. kl0
    has no local stack, so the local forms unify as the others (OURS).
  - pmi a4 `put_local_value`, a5 `put_unsafe_value` (TM-444 PDF
    p30-31), 24 `get_builtin_variable` (TR-236 Fig. 1; 5,331 of 5,773
    follow a built-in, against at most 172 of 28,529 pmi 20), 2b
    `get_var_var_list` (TM-444 PDF p16).
  - blt 45/46/48/49 `add_constant`, `subtract_constant`,
    `multiply_constant`, `divide_constant` (held cil `cil_kl0.esp`:82,
    264, 173, 117). The census's refusal text changes with the name
    (four paragraph draw/2 rows).
- Witnesses: blt 6e's `devide_value/5` is @ab, not @ad; second
  witnesses for e6, f0, 2a, 2b, a0, blt 27, dd, e4, c5 (a non-zero
  offset, h_grade_n.esp:507-512), each settling an operand the first
  left open; d1, 60, e2, e6 and pmi 49 quote their source verbatim.
- Operands: c4/c5's first byte is n, the argument registers saved
  (TR-236 `try_me_else L,N`), the arity in 5,209 of 7,993 c4 and
  arity+1 in 2,784. The audit's rule "arity+1 when the A_arity barrier
  is live" is not exact (543 of the 2,784 are in predicates that keep no
  barrier there), so the row gives the counts and leaves it open. blt
  0b/1c's third operand is the element Size (TR-044 A.2-A.3 PDF p39).
- Behaviour: blt 19 `new_heap_vector` with V != N is witnessed
  (kappa##format_conv sv_to_hv/2 @1b `19 02 04 00`, FMT_CONV.ESP:13-16),
  so kl0 no longer refuses it. Censuses, row by row: six packages 307 /
  12 / 211 becomes 310 / 12 / 208 (booking_table, local_node_manager and
  remote_cell_table create/2 succeed; four other rows stop later); FEP
  one row, packet32 initiate/1, goes from refused to the step limit
  (787 / 123 / 476 refused / 16 / 1 step limit). No method leaves
  success. Injection recorded in `test_kl0.py`'s header.
- Not applied (P-k10): pmi c6 as an UNKNOWN row and blt 6f: each needs
  an implementation, witness entries and tests, and blt 6f's third
  argument is not settled. The other P-k10 rows were added by step 3e.

### Strings unify by storage (2026-11-25)

kl0's unification and `==` compared strings by contents. The PSI's do
not. Read from the page images:

- TM-388 PDF p79 (folio 67): `'abc'='abc'`, `'abc'=='abc'` and
  `'abc'=:='abc'` all fail; `equal_string('abc','abc')` succeeds; two
  references to one string succeed.
- TM-388 PDF p117-119 (folio 105-107): unify rule (iii)b and Table 4-3.
  Two strings are equal when they have the same logical address of the
  first element, its position in the word, element length and count.
- TM-388 PDF p169 (folio 157): in ESP, `"ABC" = "ABC"` fails. TM-115 PDF
  p97 (folio 92) says the same; the ESP manual (`program-e.tex`:7174)
  says it of `=:=`.

So kl0 now unifies a string, and holds it `==`, only with the same `Str`
object (one `Str` is one stored string). Python's `Str.__eq__` still
compares contents, for tests and tables; KL0 never uses it.

Two changes go with it:

- `string/3` (blt 0b) is a type test. TR-044 App. A.2 (PDF p39) lists
  `string(?String, ^Length, ^Size)` under "Data Type and Attributes".
  kl0 now fails on a non-string, unbound included, where it refused
  (INFERENCE: no failing call is printed).
- `list_index` compares keys with a local `equal_key/2`. TM-161 PDF p18
  names it; its body is not printed. Strings are compared by contents
  (`equal_string/2`), anything else by unification. Held callers need
  this: paragraph `p_wshell.esp` sets `"$from"` at :102 and reads it
  with another literal at :396, through `add_at`/`get_at` on a
  list_index (:95-99). The body is INTERPOLATED, and that the contents
  are compared there is INFERENCE.

A string constant in a clause stays a fresh string at each load
(`POOL_STR_PER_CELL = False`, INFERENCE: no source says whether it is
one stored string per constant).

Censuses, row by row, against the tree before this change:

- Identity alone (string/3 as before): no row changes in either census.
  The census calls methods with unbound arguments, so no two strings
  meet. One string per pool cell instead: also no change.
- With the type test, six packages: `csp_default_write write/2` goes
  from refused to the step limit. Totals 310 / 12 / 207 refused / 1 step
  limit.
- FEP, 40 rows: 789 succeed, 154 fail, 443 refused, 16 raise, 1 step
  limit (was 787 / 123 / 476 / 16 / 1).
  - Refused to failure (30): `simpos_user_device` io/4, io/5, do_io/6;
    `simpos_user` login_password/2; `remote_stream` put/2; `pimos_window`
    kl1_message/2; `pimos_window_editor` putb/4, ungetb/4;
    `fep_message_assembler` get_command/3, divide_message/4,
    connection_flag/3, get_device_id/3, disassemble/3;
    `message_converter` convert/3; `remote_pimfep_executor` open/1;
    `pimos_file` putb/4; `pimos_string_io_invoker` create_string_io/10;
    `pimos_fep_initiation_table` initialize/2,
    set_initiation_file_name/2; `net_spawn_user` server_name/3;
    `pimos_tcpip_socket` putb/5, connect/4; `pimos_standard_io_window`
    io/4, io/5, do_io/6; `pimos_fep_superviser` command_menu/2;
    `scsi_stream` put/2; `hmcb_log` message/3; `scsi_load_test`
    send_request/1, receive_request/1.
  - Refused to success (3): `remote_pimfep_executor` goal/1, receive/3,
    invoke/1.
  - Still refused, later (6): `pimos_window_process` goal/1,
    initiate/1, invoke/1 at a slot constant; `packet32` set_message/2
    at blt 0c; `scsi_handler` take_buffer/3 and take_TMSG/2 at blt 7f.
  - Success to failure (1): `pimos_file resign_core/1`. This is a census
    order effect. Run alone on a fresh machine it fails both before and
    after the change: the invocation stack it pops is empty. In the
    census it had succeeded on a program left there by an earlier call.

What the moves are: all 41 come from the string/3 type test (an
INFERENCE), none from the sourced identity rule. Twelve of them leave a
refusal `string on 0 (a slot constant)`, including the three new
successes: a census artifact of the step 3e kind (receivers made with
new/2), so 789 is not progress in itself. The two step-limit rows,
traced: FEP `packet32 initiate/1` is a long finite loop (its
`initiate/3` makes `pool_size` = 1,000 packets, the slot's template
constant, about 25 cells each, past the 20,000-step limit);
`csp_default_write write/2` does not terminate on an unbound argument
(its list clause binds the argument to a one-element list and recurses
on the unbound element; 11 cells repeat, the same at 400,000 steps).

With `Str.__eq__` and `__hash__` deleted, the only failure in both test
files is test_kl0's Python-side `assertEqual(sol[0], K.Str('3500'))`,
and neither census changes: no KL0 path compares strings by content.
The stand-ins' string constants are output arguments or held SIMPOS
source (`name`, `pathname`), so none relied on content comparison but
`list_index`.

Tests: `test_kl0.StringIdentity` and `test_espc.test_string_keys`. Four
injections are recorded in `test_kl0.py`'s header.

Open:

- Table 4-3 makes `==` element-wise on stack vectors and address-only on
  heap vectors. kl0's `==` (pmi 62, blt f0/f2) is object identity for
  both.
- kl0's unification of heap vectors is element-wise.
- A substring that shares its parent's storage is not modelled. kl0's
  string built-ins make new strings.

### Step 3f: census receivers made by their held creators (2026-11-25)

**The slot constants are census artifacts, with exceptions.** Before
this step the FEP census had 142 rows refused as `receiver a slot
constant` (not 139: the string type test moved three
`pimos_window_process` rows onto one). A scratch probe named the slot
behind each row: 22 distinct slots in 30 classes. The slot was then
looked up in the held cells, for a `set_<slot>/2` call or a `blt 2f`
slot write:

| Slot (rows before) | Held writer | Verdict |
|---|---|---|
| `as_pimos_device`'s `input_stream`, `output_stream`, `creation_status_stream` (59 in 15 classes) | the device creators: `pimos_timer create_timer/9` @19-48, `pimos_file create/9` @19-52, `pimos_directory directory/10` @17-4e and `make_directory/10` @63-9a, `pimos_tcpip_socket create_socket/9` @21-69, `pimos_window_process create_with_buffer/10` @56-86, `pimos_string_io_invoker` local `initiate_string_io_device/7` @9d-b6 | artifact |
| `pimos_window_editor` `window` (21), `pimos_window` `editor` (1) | `pimos_window create_pimos_window/3` @19-34, through the `pmacs_window` stand-in | artifact |
| `remote_pimfep_executor` `accept` (1) | its own class after-demon on new/2, @40-48 (`accept` := the class slot `socket`, whose template constant is the string `'pimos_scsi_fep_control'`) | artifact: `make_instance` runs no new/2 demon; with it, one template constant replaces another |
| `fep_scsi_output` `report_stream` (2), `pimfep_message_receiver`/`_sender` `fep` (6), `scsi_stream` `handler` (3), `pimos_socket_receiver` `data_stream` (2), `pimos_scsi_front_end` `input_stream` (1) | a creator class method that stores its caller's argument (`fep_scsi_output create/7` @16-3b, `create/8` @16-2e, `create/6` @22-30, `scsi_stream create/4` @2b-46, `pimos_socket_receiver create/5` @14-25, `pimos_scsi_front_end create/6` @41-5c) | artifact; the value is the caller's, not supplied |
| `pimos_tcpip_socket` `receive_message_stream` (2), `pimos_window_process` `device_process` and `pimos_window` (2), `pimos_login_requester` `window` (4), `simpos_user` `user` (3) | the object's own process body or set-up (`initiate/1` @a8-c3, `initiate/1` @f0-10d, local `initiate/1` @ad-b8, `setup_process/2` @e3-ed), which runs only once the process does | artifact of a process that never runs |
| `cmt`, `scsi` `channel` and `sender` (14), `scsi_device`, `scsi_device_bus_management` `handler` (8), `scsi_handler` `devices`, `request_devices`, `channel` (7), `scsi_load_test` `scsi`, `window` (5), `pseudo_scsi_handler` `memory` (1) | for `scsi_load_test` `window`, its class `create/2` and `create/4` (`blt 2f` @59, @72); `pseudo_scsi new/3` sets `sender` (@5c); the creators `scsi_common_if create/3`, `/4` need bound bus and unit numbers (`not_less_than` on the census's unbound argument) | artifact where a writer is found; for `channel`, `devices`, `request_devices` and `memory` no writer was found by name (UNKNOWN) |

**Recipes (OURS).** `kl0.RECIPES` gives the census a way to make a
receiver the way held code does: it runs the class's held creator,
through the stand-ins, and takes the object it made. No slot is written
from Python. `census --fep --recipes` uses them; plain `census --fep`
is unchanged and keeps its pins.

- The device creators share a prefix: `:create(Class, Dev)`,
  `:process(Class, .., Dev)`, `:stream(Class, S)`,
  `:set_input_stream(Dev, S)`, `:set_output_stream(Dev, A0)`, a second
  `stream/2`, `:set_creation_status_stream(Dev, S2)`,
  `:set_device_id(Dev, A3)`, then `:activate(Process, Dev)`.
  activate/2 is the PRINTED `process:activate/2` (TM-100 Fig. 3.1). It
  needs `status/3` (not printed) and the hardware `context`. So kl0
  stops the creator before that send (`Machine.stop_before`,
  `CreatorStopped`) and takes Dev, its first argument: the device as its
  creator left it, not yet running.
- The creators' A0 is the stream the device answers on, the caller's.
  INFERENCE: it is the front end's `fep_output_stream`.
  `pimos_scsi_front_end create_device/4` reads `fep_output_stream/2`
  (@42e-431) into the first of the three elements it adds to the message
  vector before `:refute` (@433-447). In each creator, A1 and A2 then
  take the device's input stream and its process, which the front end
  enters in its `device_table` (`add_at/5` @448-452). The front end's
  stream comes from `fep_scsi_output create/7` (@32-3b), whose class kl0
  resolves to `simpos##stream`. So the recipe passes a new
  `simpos##stream` (OURS: a fresh one). The other arguments are unbound,
  as in the plain census.
- Recipes run for `pimos_timer`, `pimos_file`, `pimos_directory` and
  `pimos_window_process`. `pimos_window` and `pimos_window_editor` come
  from `create_pimos_window/3` and the stand-in's `get_editor/2`.
  `remote_pimfep_executor` is made by sending `:new`, so that its
  after-demon runs.
- Not given a recipe:
  - `pimos_tcpip_socket create_socket/9` reads the calling process's
    invocation stack (`:invocation_stack(P, L)`, `:get_first(L, _)`,
    @4d-59) before activate/2. The process stand-in has no such
    accessor, and the census's process runs no program.
  - `pimos_string_io_invoker create_string_io/10` (it makes
    `pimos_remote_login_replier`, `_server`, `simpos_user_device` and
    `pimos_standard_io_window`, `fep_services.md` §6.4) stops at
    `symbolizer:enter_atom/3` and `library:assign/1`.
  - The argument-supplied slots and the process-body slots of the table
    above: a recipe would have to invent the caller's value or run a
    process.

Effect, compared method by method with plain `census --fep` (1,403
methods, 789 / 154 / 443 / 16 / 1):

- With recipes: 791 succeed, 154 fail, 441 refused, 16 exception, 1 step
  limit. 101 rows are still `receiver a slot constant`; 41 of the 142
  left it.
- Where the 41 went. None of the moves is progress in itself: each is a
  real held path that now runs further on a census receiver.
  - 30 stop at a SIMPOS call.
    - 19 `pimos_window_editor` rows stop at `pimos_window`'s missing
      `pmacs_window` protocol: `get_interpreter/2`, `set_position/3`,
      `get_position/3`, `activate/1`, `flash/1`, `beep/1`,
      `set_title/2`, `get_text_size/3`, `get_font/2`, `get_title/2`,
      `set_text_size/3`, `reshape/5`. `pimos_window_process` `goal/1`
      and `invoke/1` stop there too, at `get_interpreter/2`.
    - The device `loop_main/1` rows stop at `see/2`, which the
      `stream` stand-in lacks (timer, file, directory; the window
      process's own stream is the process itself). The timer's `goal/1`
      and `invoke/1` stop there as well.
    - `pimos_directory` `initiate/1`, `goal/1` and `invoke/1` stop at
      `simpos##directory:retrieve/4` (class not loaded).
  - 5 stop at `set_string_element` on an unbound argument (the
    `attention/1` rows; see the recomputed accounting below for what
    that argument is).
  - 4 succeed: `pimos_window set_output_stream/2`, `pimos_window_process
    initiate/1`, and `pimos_file goal/1` and `invoke/1`. pimos_file's
    goal/1 takes its error clause (`put(error)` on the creation-status
    stream). Its `initiate/1` (1 row, now `failure`) runs `open` on the
    census's unbound pathname and fails.
  - 1, `remote_pimfep_executor close/1`, is now `receiver not an
    object`: it sends `close_socket/3` to `accept`, which now holds the
    class slot `socket`'s template constant, the string
    `'pimos_scsi_fep_control'`.
  - (Not among the 41: `pimos_window_editor attention/1` is still a slot
    constant, one hop later, at the editor's `pimos_window_process`
    slot.)
- 3 move out of success:
  - `remote_pimfep_executor goal/1` and `invoke/1` stop at
    `network_node_name:to_tcpip_address/3`, and `open/1` moves there from
    failure. With the after-demon run, `accept` holds the class slot's
    value, so `open/1` gets past the test that used to fail. That value
    is itself a template constant: one template constant (0) replaced by
    another (the string `'pimos_scsi_fep_control'`). Whether a class
    method sets `socket` before new/2 in real use was not traced. The
    plain census's successes were on an instance that new/2, with its
    after-demon, could not have made.
  - `pimscsi_fep resign_core/1` is a census order effect: run alone on a
    fresh machine it fails, as it now does.

Test (`test_espc.py` `test_step3f_census_recipes`): the timer's three
streams are `simpos##stream` objects and its device id is unbound; the
editor and executor recipes; the recipe census totals and its 101 slot
constants; rows that go on (timer `loop_main/1` at `stream:see/2`, the
editor at `get_interpreter/2`) while `as_pimos_device` (no creator)
still refuses. Four injections into `kl0.py`, each from a backup copy,
restored by cp and checked with cmp. Observed: each fails only this
test, and `test_kl0.py` passes.

- The `pimos_timer` recipe dropped: errors. Measured separately, the
  census's slot constants rise from 101 to 105: the timer's `goal/1`,
  `attention/1`, `loop_main/1` and `invoke/1`.
- A0 left unbound: fails.
- No stop before activate/2: errors. The creator runs into
  `process:status/3`.
- The executor made by `make_instance`: fails.

### Step 3f: the library and the symbolizer's atom table (2026-11-25)

SIMPOS's `library` (the Librarian) and `symbolizer` are not held. Four
of their class methods cannot be ESP stand-ins: they answer from the
loader's tables and from the atom table. So kl0 models them in Python
(`SIMPOS_MODELS`, OURS). Each docstring cites its sources, and any
other method still refuses as SIMPOS.

- `:assign(#library)`. INTERPOLATED from its call sites: it is the
  first library send of its clause, before `check_info/3`,
  `get_class_object/3` or `make_package/2` (kappa2 HLCLIB.ESP:29,
  LOADCH.ESP:64, LOADER.ESP:251; the pimfep and pimscsi sends that the
  plain census stopped at, 12 rows). What it
  binds is UNKNOWN (`subsystems/gaps.md`, librarian row 4). It succeeds
  and changes nothing.
- `:check_info(#library, Name, Kind)`. INTERPOLATED from kappa2
  LOADER.ESP:252-256 and `pimos_string_io_invoker`'s local
  `get_class_object/3` (@5a-80). Both try `template_file` (then
  `make_class_object/2`) and `object`, then `get_class_object/3`.
  (Step 3g's re-check: LOADER tries `object` first, pimfep
  `template_file` first. The model answers the same in either order.)
  OURS:
  every class here is loaded as a class object, so `object` succeeds
  for a loaded class and `template_file` fails.
- `:get_class_object(#library, Name, Class)`. The class an atom names:
  `pkg##c` exactly; else `c` in the sending class's package; else the
  one loaded `*##c`. A class not loaded, or a name two packages share
  with no sender, refuses.
  - INTERPOLATED: "own package first" is the static rule for a bare
    class name (`subsystems/librarian.md` §1.4, TM-388 pp92-101).
  - INFERENCE: that the run-time lookup follows it, and that "own"
    means the sender's package, not the process's default package
    (HLCLIB.ESP:30-31 `:get_package(Process, P)`).
  - The rule is needed: pimfep and pimmcsp both define
    `pimos_remote_login_replier`, `_server`, `simpos_user_device` and
    `pimos_timer`.
- `:enter_atom(#symbolizer, Atom, String)`. PRINTED interface: TR-283
  p18 (folio 16), Table 4, lists `:enter_atom/c2` (atom <-> string).
  The argument order is from paragraph `p_wshell.esp`:211 (`substring(
  C0,1,Len-1,C1), :enter_atom(#symbolizer,Var,C1), :get_at(Obj!var,St,
  Var)`: the atom first, then used as a key) and `create_string_io/10`
  @28-2d. The atom's name is the string's text (OURS).
- `NAMED_NOT_DEFINED.md`'s `:status/2` and kl0's `process:status/3` are
  the same method. The doc counts the arguments without the receiver.

**The string-I/O recipe.** `pimos_string_io_invoker
create_string_io/10` (@15-45) makes the program PIMOS names by command
601 (`fep_services.md` §6.4):

1. It tests A8 as a 16-bit string (@1d-1e).
2. It makes the string an atom (@28-2d) and takes the class from the
   library (local `get_class_object/3`).
3. It creates the object (local `create/3`) and gives it its streams
   and device id (local `initiate_string_io_device/7` @9d-b6).
4. Then it sends activate/2.

`RECIPES` now passes the class name as that string for
`pimos_remote_login_replier`, `pimos_remote_login_server`,
`simpos_user_device` and `pimos_standard_io_window` (PIMOS's
`pass_body.kl1`:68). It stops before activate/2, as the device creators
do.

Effect, method by method:

- Plain `census --fep`: 789 / 154 / 443 becomes 790 / 154 / 442.
  - `remote_stream create_to_fep/3` goes from refused to success.
  - `create_from_fep/4` stops at an unbound receiver (its
    `convert_con_req/6` is sent to an argument).
  - 11 others stop later:
    - `create_from_remote_fep/4` at
      `network_node_name:network_type/3`;
    - `create_to_remote_fep/5` at `nline:connect/5`;
    - `initiate_to_fep/1` at `get_class_object/3` of `nline` (not
      loaded);
    - `pimscsi_fep`'s and `pseudo_scsi_fep`'s `goal/1` and `invoke/1`
      at `standard_input_file:create/3`;
    - `nise_scsi_fep`'s three at `mpsicsp##nise_scsi` (not loaded);
    - `remote_pimfep_invoker goal/1` at its `convert_con_req/6`
      (SIMPOS).
  - None leaves success.
- With recipes: 791 / 154 / 441 becomes 792 / 154 / 440, and the slot
  constants go from 101 to 85. The 16 rows of the four string-I/O
  programs move:
  - `goal/1`, `loop_main/1` and `invoke/1` (12) to `stream:see/2`;
  - `attention/1` (4) to `set_string_element` on an unbound argument.
- Not progress in itself. `stream:see/2` is now the commonest stop
  (every device `loop_main/1`), and no held or printed source defines
  it: TM-100 Fig. 3.6 prints `create/2`, `put/2` and `get/2` only, and
  the kappa2 `:see(Buffer,Size,MDU)` sends (mdu TABLE.ESP:518) are to a
  buffer.

Test (`test_espc.py` `test_step3f_library_and_symbolizer`): each model
on its own (assign, both kinds of `check_info`, `get_class_object`
qualified and ambiguous, `enter_atom` and its refusal), and the replier
made by `create_string_io/10` in pimfep with its three streams.
`test_step3f_census_recipes` pins the four programs' `loop_main/1`
refusal at SIMPOS, and the abstract `as_pimos_string_io_device` still at
a slot constant. Four injections into `kl0.py`, from a backup, restored
by cp, cmp-checked. Observed, `test_kl0.py` passing each time:

- assign/1 failing: test_fep_census, test_step3f_census_recipes and
  test_step3f_library_and_symbolizer fail.
- The own-package rule dropped: test_step3f_census_recipes fails and
  test_step3f_library_and_symbolizer errors.
- `template_file` succeeding as `object` does: test_step3f_census_recipes
  and test_step3f_library_and_symbolizer fail.
- enter_atom reading its first argument as the string:
  test_step3f_census_recipes fails and test_step3f_library_and_symbolizer
  errors.

### Step 3f: `pmacs_window`'s geometry, title and display methods (2026-11-25)

With recipes, 19 `pimos_window_editor` rows stopped at `pimos_window`
methods that `pmacs_window` should supply. `standin/pmacs_window.esp`
gains 17 of them, every one INTERPOLATED and labelled from
`subsystems/window.md` §2.1-2.3:

- PRINTED-INTERFACE: TM-125 p15-16 for `set_size/3`, `set_position/3`,
  `set_title/2`, `activate/1`, `show/1`, `hide/1` and `deactivate/1`;
  TM-115 p50 and p63-64 (the methods on p64: step 3g, source check §7) for `get_size/3` and `get_position/3`; TM-112 p16
  for `set_font/2`.
- USAGE only: `reshape/5`, `set_text_size/3`, `get_text_size/3`,
  `get_title/2`, `get_font/2`, `beep/1` and `flash/1`.

Model (OURS): each value is a slot that its setter writes and its getter
reads back. Nothing is displayed, so the display methods succeed and do
nothing. The initial values (0, an empty title) are OURS. The font
starts as 0, since no font object is stood in, and a `manipulator`
coordinate is stored like a number. Not stood in: the text protocol
(§2.4: `putl/2`, `putf/3`, `getl/2`), `get_interpreter/2`, and the
`has_been_reshaped/1` callback.

Effect, method by method:

- Plain `census --fep`: 1,403 becomes 1,420 methods. The 17 new rows
  are the new methods, inherited by `pimos_window`; they all succeed,
  which is not progress. So 790 / 154 / 442 becomes 807 / 154 / 442.
  `pimfep_message_log` `dump_log/1`, `sorted_log/1` and
  `sorted_log_string/1` stop later, past `activate/1`: at pmi ff, or at
  `sorted_sequence:create/2`. None leaves success.
- With recipes: 809 / 154 / 440, with the same 17 new successes. The
  slot constants go from 85 to 86. 17 of the 19 editor rows stop later
  (`clear/3` and `buffer_name/3` still stop at `get_interpreter/2`):
  - 11 run through the window and stop at `set_string_element` on an
    unbound argument, while building their reply. The census leaves
    the request unbound: `get_title/3`, `get_position/3`, `activate/3`,
    `show/3`, `hide/3`, `beep/3`, `set_title/4`, `get_inside_size/3`,
    `flush/3`, `set_position/5`, `set_position_by_mouse/3`.
  - 4 stop at the `has_been_reshaped/1` callback: `set_size/3`,
    `reshape/7`, `set_inside_size/5`, `reshape_by_mouse/3`.
  - 1, `getl/3`, stops at `get_interpreter/2`.
  - 1, `get_font/3`, sends `pathname/2` to the font, a slot constant.
  - The 3 message-log rows, as in the plain census.

Test (`test_espc.py` `test_step3f_window_protocol`): each setter's value
is read back, `reshape/5` sets position and size, and the six display
methods succeed. `test_step3d_window_and_timer` now expects
`dump_log/1` to stop at `putl/2`. Three injections into the stand-in,
from a backup, restored by cp, cmp-checked. Observed:

- `get_position/3` answering y, x: only test_step3f_window_protocol
  fails.
- `reshape/5` not setting the size: the same.
- `activate/1` failing: test_fep_census, test_step3d_window_and_timer,
  test_step3f_census_recipes and test_step3f_window_protocol fail.

`test_kl0.py` passes each time.

### Step 3f: pmi b7 with A != 0 (2026-11-25)

The step 3e row of pmi b7 (`put_vector_n`) refused A != 0 for want of a
witness whose source is held. A search of the six source-held packages
(MEASURED 2026-11-25) found 12 uses with A != 0, all with a zero second
byte. One is lined up with its source:

- `kappa##kappaMDM_manager set_up/2` @e6 is `b7 01 00 09`. Nine `43`
  element cells follow (@e7-ef), then `a2 00 00` and a send of
  set_up/3 (@f1-f2).
- The source is KP_MDM.ESP:89, `:set_up(DBO,OBJuser,{MS_max,MSN,RS_max,
  RSN,RS_size,MH_max,MHN,IH_max,IHN})`. The nine-element vector is the
  second argument, so it goes to A1. The two slot writes just before
  (@e1-e5) are lines 87-88, `OBJ!default_record_extent_size :=` and
  `OBJ!default_index_extent_parameter :=`.
- KNOWN-PLAINTEXT. The row now accepts any A. A non-zero second byte
  still refuses.

Census, row by row: one FEP method stops later in both modes.
`pimos_fep_superviser error_mode_menu/2` (`b7 05 00 07`) now reaches
`simpos##standard_choice_window`. Totals are unchanged, and the
six-package census is unchanged (310 / 12 / 207 / 1).

Test (`test_kl0.py` `test_vector_puts`): b7 with A = 1 makes a
nine-element vector there; the second byte still refuses; the witness's
cells are pinned. Injected into `kl0.py` from a backup, restored and
cmp-checked. Observed:

- A != 0 refused again: test_vector_puts errors.
- A non-zero second byte accepted: test_vector_puts fails.

`test_espc.py` passes both times: its census pins count the moved row
as refused either way.

### Step 3f: the census accounting, recomputed (2026-11-25)

A review after the b7 commit found the step-by-step numbers above were
partly mis-attributed. Every figure here is recomputed, row by row, from
two final TSVs of HEAD (`census --fep` and `census --fep --recipes`)
and from the plain census of master 496173b8 run on the untouched tree
at the start of step 3f. Rows are keyed by (class, section, selector).
Outcome and cause are compared, and `_G` variable numbers are ignored.

**Master plain to HEAD plain** (1,403 to 1,420 methods; 789 / 154 / 443
/ 16 / 1 to 807 / 154 / 442 / 16 / 1):

- 17 new rows, the `pmacs_window` methods inherited by `pimos_window`.
  All succeed, which is not progress.
- 13 rows keep their outcome and cause but stop later.
- 4 rows move:
  - `remote_stream create_from_fep/4`: simpos to unbound receiver.
  - `remote_stream create_to_fep/3`: simpos to success. This rests on
    the no-op `library:assign/1` (INTERPOLATED).
  - `pimfep_message_log dump_log/1`: simpos to opcode, now at pmi ff.
  - `pimos_fep_superviser error_mode_menu/2`: operand to simpos, now at
    `standard_choice_window` (b7 A != 0).

So the plain census gains 1 real success. The other 17 are new rows.

**HEAD plain to HEAD recipes** (807 / 154 / 442 to 809 / 154 / 440;
slot constants 142 to 86):

- 56 rows leave `receiver a slot constant`:
  - 30 to simpos: `stream:see/2` (10 `goal/1`/`invoke/1` rows, 7
    `loop_main/1` rows), `pimos_window_process:see/2` (the window
    process's `loop_main/1`), `get_interpreter/2` (3 editor rows, 2
    window-process rows), `has_been_reshaped/1` (4 editor rows),
    `directory:retrieve/4` (3 rows).
  - 20 to `unbound argument` at `set_string_element`: 12 editor rows and
    8 `attention/1` rows.
  - 4 to success: `pimos_file goal/1` and `invoke/1`,
    `pimos_window_process initiate/1`, `pimos_window
    set_output_stream/2`.
  - 1 to failure: `pimos_file initiate/1`.
  - 1 to `receiver not an object`: `remote_pimfep_executor close/1`
    sends `close_socket` to `accept`, which now holds the class slot
    `socket`'s template constant, the string `'pimos_scsi_fep_control'`
    (one template constant replaced by another).
- 2 rows are still slot constants but stop later: editor `attention/1`
  and editor `get_font/3`. `get_font/3` reaches the font slot of the
  `pmacs_window` stand-in, whose initial 0 is OURS. That slot constant
  is made by the stand-in, not by held code.
- Out of success, 3:
  - `remote_pimfep_executor goal/1` and `invoke/1`, to
    `to_tcpip_address/3` (simpos). Their plain successes were on an
    executor that new/2, with its after-demon, could not have made.
  - `pimscsi_fep resign_core/1`, to failure.
- 2 more rows move:
  - executor `open/1`: failure to simpos.
  - `pimos_file resign_core/1`: failure to success.

**The two `resign_core/1` rows are order effects.** On a fresh machine,
each alone, both fail in both modes (MEASURED 2026-11-25). Their census
successes, `pimscsi_fep` plain and `pimos_file` with recipes, come from
state left by earlier rows in the same run.

**Net with recipes:** 4 real successes, 1 real failure, and 51 rows on
to a named gap (30 simpos, 20 unbound request, 1 non-object). None of
the 56 is progress toward a running front end by itself: it is the
removal of a census artifact.

**The `set_string_element` stops, traced.** In editor `get_title/3` the
unbound argument is the request Id (A0). It reaches
`fep_message_assembler assemble/3` through `reply_message/2`. With Id =
7 the call goes on to `pad_string/2` and refuses at blt 48
(`multiply_constant`) with R != A, an unwitnessed operand pattern. The
other rows were not traced one by one.

**Six-package census:** identical to master row by row (530 methods,
310 / 12 / 207 / 1).

**Invented slot names.** The `pmacs_window` slots `x`, `y`, `width`,
`height`, `columns`, `rows`, `title` and `font` are OURS. A slot read or
write in compiled code names its slot with an atom (`pmi-atom put rN,
activity` before `pimos_window create_pimos_window/3`'s write is the
pattern). The pimfep and pimscsi listings were searched for those eight
atoms (MEASURED 2026-11-25). Only one is found, `pmi-atom get r76,
title` at pimscsi `scsi_load_test` @cc, and it is a unify with an atom,
not a slot access. So no held code reads or writes an invented slot.

**Rows that are called real were checked alone** (MEASURED 2026-11-25:
each method on a fresh machine). With recipes, `pimos_file goal/1` and
`invoke/1`, `pimos_window_process initiate/1` and `pimos_window
set_output_stream/2` succeed alone, and `pimos_file initiate/1` fails
alone. Plain, `remote_stream create_to_fep/3` succeeds alone. Only the
two `resign_core/1` rows are order effects.

**The 20 unbound-argument rows by class.** The 12 editor rows are the
11 named in the `pmacs_window` section plus `deactivate/3`, which that
list missed. The 8 `attention/1` rows are one per class: `pimos_timer`,
`pimos_file`, `pimos_directory`, `pimos_window_process`,
`pimos_remote_login_replier`, `pimos_remote_login_server`,
`simpos_user_device` and `pimos_standard_io_window`. The milestone
sections' partial counts are superseded by these. Only `get_title/3`
was traced to the request Id. That the other rows at
`set_string_element` stop on the same unbound request is INFERENCE,
from the shared reply path.

Test (`test_espc.py` `test_step3f_census_recipes`): the executor's
`accept` is now pinned as the string `'pimos_scsi_fep_control'`, and
`time` as 10. Both are template constants (`time` is still a slot
constant). Made by `make_instance` instead, both are 0 (MEASURED), so
both assertions fail under the step 3f "executor made by
`make_instance`" injection.

<!-- end verbatim -->
