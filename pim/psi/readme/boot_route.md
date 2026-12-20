# `psi/`: The boot route: steps 3j to 3o (supervisor, FEP timer, login through the held front end, the debugger's listener)

Part of `psi/`; the index and the current state per topic are in
[`../README.md`](../README.md). Moved verbatim from the old `psi/README.md`
(base 80154f73) on 2026-11-30; dated sections are history, newest last.

<!-- verbatim: psi/README.md@80154f73 lines 3122-3803 -->
### Step 3j: the supervisor, route step B3 (2026-11-25)

`../docs/simpos/boot_route.md` B3: the boot process comes under the
supervisor, and a second process runs. Step 3i left four gates, none
with a printed or held body: `process:status/3`, `entry_of_invoke/2`,
class `context`, and the dispatcher. Step 3j stands each in, as
INTERPOLATED or (where marked) OURS. It adds three more that the printed
`activate/2` and the boot process's overrides need: `clear_masks/1`,
and `boot_process` `create/2` and `activate/2`.

**Bases gathered first.**
- Page images re-read on 2026-11-25:
  - TM-100 PDF p5-p13 (§2.1, Fig. 3.1 to 3.4, the boot process).
  - TR-056 PDF p18-p21 (folios 16-19). This gives the four states;
    "the dispatcher and the scheduler"; the limit of 63 processes;
    activation, which places an ordinary process "in the ready queue by
    the supervisor"; resume, which "calls the software scheduler"; and
    the boot process.
  - TR-055 PDF p5 (folio 2): 63 contexts, four stacks, "process
    dispatching must be controlled by software".
  - TR-285 PDF p11 (folio 8): resources are released on termination by
    one method.
- A sweep of the compiled cells of all eleven held packages.
  - Selectors swept: `status/3`, `entry_of_invoke/2`,
    `set_entry_point/2`, `clear_masks/1`, `set_status/2`,
    `get_process/3`, `alive/1`, `add_child/2`, `context/2`,
    `get_number/2,3`, `request/3`, `get_instance/2`, `assigned/1`,
    `assign/1`, `resign/1`, `terminate_core/1`, `create_core/4`. Classes
    swept: `#simpos##context` and `#simpos##boot_process`. The script is
    not kept.
  - New: two more `status/3` sends, in `pimmcsp##pseudo_pe_process`
    `$or$5/2` @3a9-3bc (reached from `terminate_core/1`). Step 3h's
    source-text search could not see them.
  - There is no `entry_of_invoke/2`, `set_entry_point/2` or
    `clear_masks/1` send outside the printed `activate/2`.
- Held source, as ANALOGY for what a SIMPOS caller expects, not as
  SIMPOS:
  - kappa2 `kernel/itr/ITRSES.ESP`:111-116, and
    `utility/mop/MOPMANAGER.ESP`:165-172 (CORRECTED step 3k: first
    cited :162-168; source_check §10.4) with `MOPKAPPA.ESP` `goal/1`
    (:31-37).
    A parent makes a stream and a process, activates it and `:get`s;
    the child's goal `:put`s.
  - `utility/tool/LOADER.ESP`:53-68, `kernel/svm/SVCTL.ESP`:271-276,
    Tour `MAN.esp`:69-71.
- USAGE: the KL0 built-ins `create_process/3`, `initialize_process/2`,
  `change_process/1` and `kill_process/1`, and the zero-argument
  `inhibit_interrupt` and `allow_interrupt` (cil
  `src/cil_kl0.esp`:87-158, names only).
- Also read for this step: the four other documents in the brief. Each
  was OCRed whole into scratch, and the hits were read on the page image.
  - TR-087 PDF p4 (§3.2). "A process executes a given program, which is
    an instance of a program class. The main goal of the program is
    defined as an instance predicate". Also, a stream's "retrieve
    operation is suspended until some object is put". These support the
    entry's `{Program, invoke}` reaching the program's goal, and a
    `get/2` that suspends. Nothing on status, contexts or the
    dispatcher.
  - TR-059 PDF p30 (folio 28, §5). A device handler is "an interrupt
    process", which "is dispatched differently from ordinary processes".
    The hardware dispatches it on an interrupt; a message to its channel
    "raises a trap to activate" it; finished, it "releases the processor
    so as to re-dispatch the other processes". Device handlers are
    "instantiated and activated during a system boot-up procedure". This
    concerns the file system's disk handlers, not the FEP device
    processes. The dispatcher here runs the FEP device processes as
    ordinary processes (OURS). Whether they were interrupt processes is
    not settled.
  - TM-388 PDF p18 (§1). The class slot and class method exist to limit
    or manage instance generation, for instance when "a limited number of
    resources" is defined. This supports `context`'s class-slot counter
    and its 63 limit as a pattern. It says nothing about SIMPOS
    contexts.
  - TM-115 (the window manual). Nothing on processes, status, contexts
    or resources; its "dispatch" is input dispatching to windows.

**The stand-ins, method by method.**

| method | file | basis | label |
|---|---|---|---|
| `process:status(P, Old, New)` | `standin/process.esp` | printed call in `activate/2`, `(dormant, on_activate)` (TM-100 Fig. 3.1, PDF p8); held `pseudo_pe_process release/1` @17a-17e, `(dormant, on_release)`; held `$or$5/2` @3af `(suspended, dormant)` and @3b8 `(ready, dormant)`, two clauses of a try_me_else, so a mismatch fails; TR-056 PDF p18 (dormant "when it has just been created or terminated") | INTERPOLATED; the interrupt bracket OURS |
| `process:clear_masks/1` | `standin/process.esp` | its one call in the printed `activate/2`; the printed slot `mask_count := 0`, "The number of interrupt mask nestings" | INTERPOLATED |
| `process:create/3` (now makes a context) | `standin/process.esp` | the printed `create/2`'s `:create(#context, N, S, Ctx)` and `create_core/3`'s `Process!context := Context` | INTERPOLATED (step 3c's method, extended) |
| `as_program:entry_of_invoke/2` | `standin/as_program.esp` | its one call in the printed `activate/2`; TM-100 PDF p6 (the program must be pushed on the NEW process's stack, which the printed `invoke/1` does when the new process runs it) | INTERPOLATED; the entry's form `{Program, invoke}` OURS |
| `context:create/4` | `standin/context.esp` | the printed call in `create/2` and its comment ("If hardware processes are exhausted, then fail"); TR-055 PDF p5 and TR-056 PDF p19 (63) | INTERPOLATED; numbering from 0 and never reusing a number, OURS |
| `context:get_number/2` | `standin/context.esp` | the printed `create_core/3`; held `pseudo_pe_process terminate_core/1` @1e0, `$or$2/1` @347 | INTERPOLATED |
| `context:set_entry_point/2`, `activate/1`, `set_priority/2` | `standin/context.esp` | their calls in the printed `activate/2`; the slot comment "Hardware PCB" (CORRECTED 2026-11-25, step 3k: this row first read it "Hardware PC"; the page image of TM-100 PDF p8 was re-read, `docs/simpos/source_check_2026-11-24.md` §10.2) | INTERPOLATED; the slot names OURS |
| `boot_process:create/2` | `standin/boot_process.esp` | TM-100 PDF p13 and TR-056 PDF p21 (it overrides `:create`; the boot process calls it itself); the printed `create/2` and `create_core/3` without `:new` and without a parent (TM-100 p6) | INTERPOLATED; making the ready queue here, as a list, OURS |
| `boot_process:activate/2` | `standin/boot_process.esp` | the same prose; the printed `activate/2` without the entry point (the boot program is already running) | INTERPOLATED; Program unused, OURS |
| the dispatcher (`kl0.py` `Machine.yield_processor`, the `suspend/2` model, the `yield` and `exit` steps) | `kl0.py` | TR-055 PDF p5; TR-056 PDF p18, p21; TR-087 PDF p4 (a stream's retrieve "is suspended"); TR-059 PDF p30 differs for interrupt processes (not modelled); the printed `suspend/2` (takes the running process out of the ready queue) and `get/2` (reads the stream right after `suspend/2`) | OURS |
| `as_resource:assign/1`, `assigned/1`, `resign/1` | `standin/as_resource.esp` | held `pseudo_scsi` `create/4` @71, `close/1` @150-16d, `aborted/1` @26c, `$or$3/1` @5bf and its string "SCSI is not assigned to process"; held source kappa2 `KP_POOL.ESP` (`:assign(Obj)` in its creators, `:resign(Obj)` in `terminate/1` and `kill/1`, `check_resource` reading `Process!resources`, :285-290) and `ITRAPP.ESP`:28-33, :106; the printed slot `resources` (TM-100 Fig. 3.1); TR-285 PDF p11 | INTERPOLATED; that `assigned` asks about the calling process is INFERENCE; appending OURS |

**The dispatcher (OURS).**
- Each process that is not running keeps its registers in
  `Machine.saved`: pc, argument registers, environment, continuation,
  choice points and trail.
- The running process gives up the processor when it is no longer
  ready:
  - after the printed `suspend/2` has made it suspended (a `yield` step
    after the printed body);
  - when its program has ended (an `exit` step under its first goal).
    A choice point at its base means a program that fails also ends the
    process.
- The next process is the first ready one in the ready queue, other
  than the one leaving. A process started for the first time begins at
  its context's entry, as `:invoke(Program)`.
- The running process is kept in the class slot `current`, which
  `self/2` reads.
- If no process is ready, the dispatcher refuses `would suspend` ("no
  process is ready").
- There is no preemption and no time slice, and priority is ignored.
- A process the supervisor does not know still refuses `would suspend`
  at once, as before. Such a process has a status that is neither
  `ready` nor `suspended`; the census's process (the boot process before
  its own `create` and `activate`) is one.
- The census drops `Machine.saved`, along with the class slots, before
  every row.

**Tests** (`test_espc.py`):
- `test_step3j_supervisor`. A probe boot program (OURS), shaped like
  the kappa2 handshake above, comes under the supervisor. It makes a
  stream, a child program and a process, activates the process and
  `:get`s. It checks:
  - in the child, `:self(#process, P)` is the child's process, its
    program is on top of that process's stack, and its parent is the
    boot process;
  - the boot process gets `created`, and is `ready` afterwards;
  - the child has died (`nil`, stack empty);
  - the contexts are numbered 0 and 1, and the child's is `active`
    with entry `{Program, invoke}`;
  - `status/3` sets on a match and fails on a mismatch, so a second
    `activate/2` fails;
  - the held `pseudo_pe_process release/1`, on a dormant PE process,
    passes `status/3` and stops at `boot_process:request/3`. With
    status `nil` it fails (step 3k: it now runs to its end, "Step 3k");
  - a boot program that waits on an empty stream, with nothing ready,
    is refused `would suspend`;
  - the 64th context is not made.
- `test_step3j_fep_device`. The held `pimos_timer create_timer/9` runs
  to its end under the supervisor:
  - it activates the device process, the device process runs its held
    `goal/1` and puts `normal`, and the creator replies `{16, 1}`;
  - the device process then waits in `see/2` on its input stream,
    suspended, with the device on top of its stack;
  - a request (OURS: close, code 60, a 32-bit string) is taken by the
    device process and stops at blt 6f in `fep_message_assembler
    disassemble/3` @a9 (step 3k: it now round-trips, "Step 3k").

  `b4_timer` is an OURS subclass of the held class. Its `create/2` also
  records the device, so the probe can reach the device's input stream.
- `test_step3j_as_resource`. Before `assign/1`, the held `pseudo_scsi
  close/1` takes its `not_assigned` path. After it, `close/1` takes the
  held path: status `closed`, then `resign/1`, which leaves the
  process's `resources` empty again.
- `test_step3i_boot`, re-pinned. Only `create/3` refuses as an
  override. A plain process's `activate/2` now stops at the ready
  queue, which is missing because the boot process has not come under
  the supervisor.

**Injections, observed** (2026-11-25). Each was injected from a backup
copy, then `test_espc.py` and `test_kl0.py` were run, and the file was
restored by copy and checked clean with cmp. `test_kl0.py` stayed OK in
every one.
- J1 `status/3` does not set the new status: `test_step3j_supervisor`
  FAIL, nothing else.
- J2 `status/3` succeeds on a mismatch: `test_step3j_supervisor` FAIL,
  nothing else.
- J3 the `yield` step does not switch processes (`kl0.py`):
  `test_step3j_supervisor` and `test_step3j_fep_device` ERROR.
- J4 the entry is `{Program, goal}`: `test_step3j_supervisor` and
  `test_step3j_fep_device` ERROR.
- J5 the boot process's `activate/2` does not join the ready queue: the
  same two ERROR.
- J6 `assigned/1` always succeeds: `test_step3j_as_resource`,
  `test_fep_census` and `test_step3f_census_recipes` FAIL, nothing
  else.
- J7 the dispatcher does not update `current` (`kl0.py`): the same two
  as J3 ERROR.
- J8 no limit of 63 contexts: `test_step3j_supervisor` FAIL, nothing
  else.
- J9 the `boot_process` `create/3` refusal row deleted from
  SIMPOS_MODELS: `test_step3i_boot` FAIL, nothing
  else.

A second set (same method) covers what J1-J9 left untested. A direct
`clear_masks/1` check was added to `test_step3j_supervisor` first. No
existing assertion read `mask_count` after it, and J13 was not run
without the check:
- J10 the `exit` step halts instead of dispatching (`kl0.py`):
  `test_step3j_supervisor` ERROR, nothing else.
- J11 `assign/1` a no-op: `test_step3j_as_resource` ERROR, nothing else.
- J12 `resign/1` a no-op: `test_step3j_as_resource`, `test_fep_census`
  and `test_step3f_census_recipes` FAIL, nothing else.
- J13 `clear_masks/1` a no-op: `test_step3j_supervisor` FAIL, nothing
  else.
- J14 `context:activate/1` a no-op: `test_step3j_supervisor` and
  `test_step3j_fep_device` ERROR, nothing else.
- J15 `process:create/3` does not store the context:
  `test_step3j_supervisor` and `test_step3j_fep_device` ERROR,
  `test_step3i_boot` FAIL, nothing else.

Not injected: `context:set_priority/2` and `context:get_number/2`. No
test reads the priority. `get_number/2` is reached only by the held
`terminate_core/1`, which no test runs.

**Census, recomputed row by row** (MEASURED 2026-11-25; since step 3i,
every row is run alone on fresh class objects).
- Six packages: identical, row by row (317 / 12 / 200 / 1).
- Plain FEP: 1,420 rows become 1,466. The 46 new rows are inherited
  stand-in methods, not held ones:
  - `entry_of_invoke/2` in the 28 `as_program` classes, all success;
  - `as_resource` `assign/1`, `assigned/1` and `resign/1` in 6 classes:
    6 success, 12 failure.

  Of the 1,420 held rows, 16 change. None changes outcome (767 / 221 /
  415, as before):
  - The `activate/2` of each of the 11 device creators passes
    `status/3`, `entry_of_invoke/2` and the context. It then stops at
    `:add(#process!ready_queue, Process)` on the slot's template
    constant (`receiver a slot constant`). The creators are
    `pimos_timer create_timer/9`, `remote_pimfep_executor go/1` and
    `execute/3`, `pimos_file`'s four opens, `pimos_directory`'s two and
    `pimos_window_process`'s two. The census's process has not come
    under the supervisor, so there is no ready queue.
    `test_step3j_fep_device` shows the same creator running to its end
    once the boot process has come under the supervisor.
  - The 5 `pseudo_scsi` rows that stopped at `assigned/1` find nothing
    assigned and take the `not_assigned` path. They are `close/1`,
    `send_data/4`, `receive_data/4`, `aborted/1` and
    `receive_command/3`. The path stops at `class_object` of 1900544, a
    pimscsi pool term (the pimscsi pools are not relied on). This is
    not progress.

  Totals: **801 / 233 / 415** (exception 16, step limit 1). Slot
  constants go from 143 to 154. `process:status/3` is no longer a stop.
- With recipes: the same 46 rows and the same 16 changes. Totals are
  **826 / 234 / 389**, and slot constants go from 94 to 105. The 18
  `would suspend` rows stay; their detail now says the process is not
  under the supervisor.

No held row moved to success, and none is claimed as progress. The
progress is what the census cannot show: two processes running, and a
held creator completing its handshake with the device process it made
(`test_step3j_fep_device`).

### Step 3k: route step B4 for the FEP timer (2026-11-25)

Route step B4 of `../docs/simpos/boot_route.md` (§4.3) is done for the
FEP timer: a request to its device process round-trips under the
supervisor. The owner's instruction of 2026-11-25, "It's okay to infer
what you don't have", applies: where no source is held, the choice is
made and labelled INFERENCE or OURS. Step 3j's stand-ins were re-read
against their cited pages (`../docs/simpos/source_check_2026-11-24.md`
§10): of 29 rows, 26 CONFIRMED, 2 CORRECTED ("Hardware PC" is printed
"Hardware PCB"; the kappa2 handshake is `MOPMANAGER.ESP`:165-172, not
:162-168), 1 superseded (list_to_vector's third argument), 0
CONTRADICTED.

**What was added, and its basis.**

| what | file | basis | label |
|---|---|---|---|
| blt 6f `list_to_vector(L, ^V, ^Tail)` | `kl0.py`, `kl0_opcodes.tsv` | held source with held cells: kappa2 `KP_UPTACC.ESP`:224-227 (`$or$9/2` @6eb `6f 01 02 00`, @6ed `6f 00 03 00`), `HLCEXTSEL.ESP`:170-173 (`delete_temp/1` @720-723), `ROCHECK.ESP`:119-121 (`check_list/1` @a4), `hash.esp`:152 (@1a9 `6f 00 00 02`). TR-044 A.8 (PDF p41) prints only the 2-argument form; TM-388 ch. 4 and TM-444 have none. 75 uses | KNOWN-PLAINTEXT; an improper list's tail, and shared elements, INFERENCE |
| blt 90 `pcb(N, I, ^V)` | `kl0.py`, `kl0_opcodes.tsv` | held source with held cells: kappa2 `LUUTIME.ESP`:105-108 `pcb(Class!s_memory_mgr_no,3,MEM)`, `kappaLUU_timer` `start_timer/2` @59-5d (`a7 01 00 03`, `90 00 01 00`, `24 00 03`); the same in `BCKTIME.ESP`; `pseudo_pe_process` `pcb_entry/4` @7b-84. 34 uses: kappa 32, pimmcsp 2 | KNOWN-PLAINTEXT operands; the value (what blt 94 wrote; a word never written refuses) INFERENCE |
| blt 94 `set_pcb_entry(N, I, V)` | `kl0.py`, `kl0_opcodes.tsv` | `pseudo_pe_process` `set_pcb_entry/4` @b9-d2 and `pcb_entry/4` (blt 90), their uses in `$or$2/1` and `$or$4/2`; the slot comment "Hardware PCB" (TM-100 p8). Kept in `Machine.pcb`, reset per census row. 6 uses | INFERENCE (the only INFERENCE row) |
| pmi a7 `put_integer`: the immediate is sign-extended | `kl0.py` | `packet_generator abs/2` @280-287; the -1 length word in every integer reply; 49 uses with the immediate ≥ 0x8000 | INFERENCE |
| a negative element of a 32-bit string is stored in two's complement | `kl0.py` `op_set_string_element` | the -1 length word in the 32-bit replies (`fep_services.md` §2.4) | INFERENCE |
| `heap_value`: a list is stored only frozen (F6-22, 2026-12-20; until then `resolve_value` copied its cells) | `kl0.py` | TM-388 PDF p110 (folio 98), p138; the held words 137f (682c, code 2) | PRINTED and HELD |
| `boot_process:request(Boot, release, P)` calls `release_core(P)`; any other request refuses `unsupported_request` | `standin/boot_process.esp` | the one held send, `pseudo_pe_process release/1` @184-189; no held cell sends `release_core/1`; no held page names a request (TM-100 PDF p6, p13, TR-056 PDF p21 re-read 2026-12-09) | INFERENCE (was INTERPOLATED until the 2026-12-09 spot check); synchronous OURS |
| `process:add_child/2`, `remove_child/2`; `create/3` calls `add_child` | `standin/process.esp` | the printed slot `children_processes` (TM-100 Fig. 3.1); `remove_child`'s held send `$or$3/1` @36c-374 | INTERPOLATED |
| `context:release/1` (state `released`) | `standin/context.esp` | held send @35f-361 | INTERPOLATED; the state's name OURS |
| `time:now/2`, `get_count/2`; class `date_time`, `now/2`, `get_count/3` | `standin/time.esp`, `standin/date_time.esp` | `pimos_timer` `get_count/3` @86-8e and `get_date_time/3` @be-d0; `fep_services.md` §2.4 | INTERPOLATED; the clock class attributes OURS |
| `create/2`'s `:create_core(PROCESS, ...)` runs as `:create_core(Class, ...)` | `standin/process.esp` | TM-100 PDF p8, re-read: `PROCESS` is no variable of the clause | CORRECTED, the printed line kept in a comment |
| the class slot `instance_array` made as a heap vector of 63 by `boot_process:create/2`, the boot process at its context's number | `standin/boot_process.esp` | the printed slot and its comment (TM-100 p7), the printed `create_core/3`'s `set_vector_element`; 63 contexts (TR-055 p5, TR-056 p19) | OURS; the boot process's entry INTERPOLATED |

**Tests.**
- `test_kl0.py` `test_list_to_vector`: the held `check_list/1` on a
  proper and an improper list, and the operands one by one.
- `test_kl0.py` `test_pcb`: the held `pseudo_pe_process pcb_entry/4`
  reads back words in `Machine.pcb` (index 32 fails the held check; a
  word never written refuses), and the operands one by one.
- `test_espc.py` `test_step3k_b4`: on a fresh machine the boot process
  creates the timer with the held `create_timer/9`, puts a request on the
  device's input stream and waits for the reply:
  - 60 `close` → `[16, 0, 1, 0]`;
  - 301 `get_count`, clock 1234 → `[16, 0, 1, 1, 0xffffffff, 1234]`;
  - 304 `get_date_time`, date 33000, time 45678 →
    `[16, 0, 1, 2, 0xffffffff, 0xffffffff, 33000, 45678]`.

  After 301 and 304 the device process waits in `see/2` again.
- `test_step3j_supervisor`, extended. The boot process's children are
  `[child]`. The held `release/1` on a dormant PE process now runs to its
  end:
  - context, parent, world and user become `nil`;
  - the context's state becomes `released`;
  - the PCB entries `(n, 24)` and `(n, 8)` become 0, and `(n, 12)`
    becomes `nil`;
  - the child is no longer in the boot process's children.

  Any other request refuses `unsupported_request`. The printed
  `create/2`, corrected, makes a dormant process whose parent is the boot
  process, entered in `instance_array` at its context's number.
- `test_step3g_stream_see`: the `close` round trip now succeeds
  (`close_flag` `closed`, reply `[16, 0, 1, 0]`).

**Injections, observed** (2026-11-25). Each was injected from a backup
copy, then `test_espc.py` and `test_kl0.py` were run, and the file was
restored by copy and checked clean with cmp (script: the session's
`inject.py`):
- K1 `list_to_vector` swaps V and Tail (`kl0.py`): `test_step3g_stream_see`
  and `test_step3k_b4` ERROR; `test_kl0` `test_list_to_vector` FAIL;
  nothing else.
- K2 `list_to_vector` makes a heap vector: `test_list_to_vector` FAIL,
  nothing else (`test_espc.py` OK: no held path on the route tells the
  two kinds of vector apart).
- K3 `put_integer` not sign-extended (`u16`, as before):
  `test_step3k_b4` ERROR, `test_step3f_census_recipes` FAIL, `test_kl0`
  `test_census` FAIL, nothing else.
- K4 (until F6-22; now `k4_frozen_uncopied` in
  `tools/injections/kl0_slot_lists.json`)
  `resolve_value` returns its argument dereferenced, uncopied:
  `test_step3k_b4` ERROR, `test_step3j_supervisor` FAIL, nothing else.
- K5 `request(Boot, release, P)` does nothing: `test_step3j_supervisor`
  FAIL, nothing else.
- K6 `date_time:get_count/3` swaps date and time: `test_step3k_b4` FAIL,
  nothing else.
- K7 `set_pcb_entry` records nothing (`kl0.py`): `test_step3j_supervisor`
  FAIL, nothing else.
- K8 `remove_child/2` a no-op: `test_step3j_supervisor` FAIL, nothing
  else.
- K9 `context:release/1` a no-op: `test_step3j_supervisor` FAIL, nothing
  else.
- K10 `time:now/2` ignores the clock: `test_step3k_b4` FAIL, nothing
  else.
- K11 a negative 32-bit string element not masked (`kl0.py`):
  `test_step3k_b4` FAIL, nothing else.
- K12 `create/3` without `add_child`: `test_step3j_supervisor` FAIL,
  nothing else.

- K13 the `create/2` line put back as printed (`PROCESS`):
  `test_step3j_supervisor` ERROR, nothing else.

- K14 `boot_process:create/2` makes no `instance_array` entry for the
  boot process: `test_step3j_supervisor` FAIL, nothing else.
- K15 any other request succeeds silently (no `unsupported_request`):
  `test_step3j_supervisor` FAIL, nothing else.

- K16 blt 90 reads `(I, N)`, an unwritten word as 0: `test_kl0`
  `test_pcb` FAIL, nothing else.
- K17 blt 90 does not refuse a word never written: `test_pcb` ERROR
  (KeyError), nothing else.

`test_kl0.py` stayed OK in K4-K15.

Open, an OURS choice: `create/3` (INTERPOLATED) sends `add_child` where
the printed `create_core/3` does, but makes no `instance_array` entry.
The census's process is not under the supervisor, so `instance_array`
is not made there. An entry in `create/3` would meet a slot with no
vector in every census row that creates a process (predicted, not
measured, so it was left out). **Step 3l: MEASURED** (2026-11-25, at
fb5187d5, the entry `set_vector_element(#process!instance_array, N,
Process)` after `Process!context := Context`, then reverted by copy):
six packages unchanged; plain FEP 802 / 234 / 413 → 788 / 233 / 428;
with recipes 829 / 235 / 385 → 578 / 164 / 707; in `test_espc.py` 8
ERROR and 2 FAIL, all at `set_vector_element on 0 (a slot constant)`
(`instance_array` is made only under the supervisor). The prediction
holds; the entry stays out.

**Census, recomputed row by row** against b62208d4 (MEASURED
2026-11-25, each row alone on a fresh machine; `_G` numbering
normalised).
- Six packages: 317 / 12 / 200 → **318 / 12 / 199**. Two rows change:
  - `csp_deref_utility` `deref/4` succeeds. It probes an unbound
    argument, so this is not progress;
  - `collect_vars/5` goes on to `no method` `get/4`.

  In both rows the `ffff` immediate no longer refuses (`operand` 9 → 7).
- Plain FEP: **801 / 233 / 415**, unchanged. The timer's `get_count/3`
  and `get_date_time/3` move their stop to `set_string_element` on an
  unbound argument. The plain census leaves the request unbound.
- With recipes: 826 / 234 / 389 → **828 / 234 / 387**:
  - the timer's `get_count/3` and `get_date_time/3` succeed (checked
    alone on a fresh machine);
  - the editor's `get_position/3` and `get_inside_size/3` go on to
    `put/2` on a slot constant.

  Slot constants: 105 → 107.
- No rows are new. blt 6f, `add_child/2` and the context release change
  no census row: the census's process is not under the supervisor.
- The `create/2` correction and `instance_array`: all three censuses
  re-run after them, row by row: no row changes.

### Step 3l: route steps B5 to B8, the directory, login, the coordinator (2026-11-25)

Under the owner's rule of 2026-11-25 ("It's okay to infer what you don't
have"), the boot route (`../docs/simpos/boot_route.md`) is taken from B5
to B8 with labelled stand-ins. Every inference is listed with its basis
in `../docs/simpos/source_check_2026-11-24.md` §11. Six commits: four with their tests (`test_espc.py`), one of docs,
and one re-observing the injections. The tests:

| Step | What runs | Label | Test |
|---|---|---|---|
| B5 | `directory:retrieve/3,4` (kl0 models), `root/2`, `is_directory/1`, `not_directory/1`, `size/2`, `full_name/2` (`standin/directory.esp`, `binary_file.esp`) over the file tree of `simpos_fs.py` | interface PRINTED (TR-056 PDF p22-p23, TR-524 PDF p9, p36-p37); argument order and miss = failure from HELD cells; tree OURS, its placement and contents HELD (`psdpim/INSTALL`, the archive) | `test_step3l_b5` |
| B5 | `network_node_name:node_full_name/3` | INFERENCE from the two held senders | `test_step3l_b5` |
| B7 | the held `pimfep##simpos_user` `create/4` and `setup_process/2` run to their ends on `user`, `world`, `password_list` (new stand-ins) | USAGE (held sends); registry, password, rank OURS; `pathname append/4`'s CESP `convert_to_8` replaced (INFERENCE: SIMPOS strings are 16-bit) | `test_step3l_b7` |
| B6 | a coordinator process (`coordinator.esp`, `coordinator_program.esp`) reads the HELD `me:login.com` through `standard_input_file` `gett/2` (kl0 model; reader `esp_reader.py` OURS), applies its `define`, holds its `menu`, answers `information/3` | INTERPOLATED from TR-061, TR-046 PDF p26-p28, TM-181 p3, TM-229 p5-p6; state, selectors and events OURS | `test_step3l_b6_b8` |
| B8 | `invoke_system_menu`, then `{select, "Login PIMOS"}`: the item's class is created and activated in a new process (TM-134 p71's printed dialogue) | events OURS; the started program HELD | `test_step3l_b6_b8` |
| B8 | the started `pimos_login_requester` runs its held `initiate/1` and `read/4` on `standard_io_window` and `font` (new stand-ins) and `process:get_number/3`: it titles its window `Pimos remote login N`, puts `Enter FEP node name--------->` and waits in `read/2` | window and font bodies OURS (a transcript and an input stream; a font is its name), selectors and argument order HELD (cells @af-d7, @dc-f3); `get_number/3` INFERENCE (the context's number) | `test_step3l_b8_prompt` |

**Where it stops.** The started process runs the held
`pimfep##pimos_login_requester` `goal/1`, `initiate/1` and `read/4` to
its first prompt, `Enter FEP node name--------->`, and waits in the
window's `read/2` for a node name. Every other process (the coordinator,
the boot program) waits on its stream, so the machine refuses `would
suspend` ("no process is ready"): SIMPOS's top level with the Login
PIMOS program waiting for its user. Until the window stand-ins it
stopped at the first window send, `:create(#standard_io_window, Opts,
W)` (@af-b4). Its next steps, given an answer, are `feps_menu/2`,
`check_code/4` and `getl/2` (not reached: no keyboard input is
modelled).

**Injections, observed** (each from a backup copy, restored by copy, `cmp`
clean; `test_kl0.py` OK in all; all eighteen re-run at fb5187d5, so the
later tests count; the full lists are in each test's header):

- L1 (version ignored), L4 (`not_directory/1` failing): `test_step3l_b5`
  FAIL only. L2 (a miss returning the parent) and L3 (a full name
  without its version, `simpos_fs.py`): `test_step3l_b5`, `_b7` and
  `_b6_b8` FAIL. L5 (`node_full_name/3` for any name): `test_step3l_b5`,
  `test_fep_census`, `test_step3f_census_recipes` FAIL.
- M1-M3 (password ignored, `define/3` appending, no default logical
  name): `test_step3l_b7` FAIL only. M4 (`convert_to_8` back):
  `test_step3l_b7` ERROR, `_b6_b8` and `_b8_prompt` FAIL.
- N1 (`gett/2` not advancing): `test_step3l_b6_b8` and `_b8_prompt`
  ERROR (step limit). N2, N3, N5 (`define` taken as an item, a select
  without the menu shown, `information/3` for an absent key):
  `test_step3l_b6_b8` FAIL only. N4 (`##` not in atoms): `_b6_b8` and
  `_b8_prompt` FAIL.
- P1 (`putl/2` keeps nothing): `test_step3l_b8_prompt` FAIL only. P2
  (`read/2` succeeds at once): that test and `_b6_b8` FAIL. P3
  (`get_number/3` gives 0) and P4 (`font:create/3`'s arguments swapped):
  that test, `test_fep_census` and `test_step3f_census_recipes` FAIL
  (the requester's census rows go further).

**Census, recomputed row by row** against the step 3k merge a74f2fd6
(MEASURED 2026-11-25, `_G` numbering normalised; no row new or gone):

- Six packages: 318 / 12 / 199, unchanged.
- Plain FEP: 801 / 233 / 415 → **801 / 234 / 414**. The one outcome
  change is `simpos_user` `create/4`, refused → failure: the census
  machine registers no user, so `identify/4` fails. Not progress. Ten
  more rows move their stop: `set_default_node/2` to `equal_string` on
  its unbound name; nine to `directory retrieve: no file system is
  mounted` (the census mounts none).
- With recipes: 828 / 234 / 387 → **828 / 235 / 386**: the same
  `create/4` move; 16 rows move their stop, the six recipe rows of
  `pimos_directory` and `pimos_file` to `retrieve` on an unbound
  pathname.
- Then the window stand-ins (step 3l's fourth commit), against the
  above: plain FEP 801 / 234 / 414 → **802 / 234 / 413**, recipes 828 /
  235 / 386 → **829 / 235 / 385**. `pimos_fep_superviser`
  `log_size_input_window/2` makes its window and succeeds; that is a run
  on an OURS window, not evidence about SIMPOS's. The login requester's
  three rows move to `get_number/2` on their process's context, unset in
  a census row (slot constants 154 → 157 plain, 107 → 110 with
  recipes).
- Otherwise no census row reaches further because of B5-B8: the route's
  progress is in the four tests, which mount the file system and log
  in.

### Step 3m: the login requester's dialogue and a local login to the held server (2026-11-25)

This step follows the owner's rule of 2026-11-25. Every inference is in
`../docs/simpos/source_check_2026-11-24.md` §12, and the path is in
`../docs/simpos/boot_route.md` §4.5 and §6. The work is in two commits
with their tests (`test_espc.py`):

| What runs | Label | Test |
|---|---|---|
| Keyboard input: coordinator `{key, Code}` events go to a keyboard stream, which the window last shown reads. `read/2`, `getl/2`, `input_data/2`, `inhibit_echo/1`, `permit_echo/1`, `beep/1`, `clear_buffer/1`, `kill/1` | the path is OURS; `read/2` and `getl/2` are INFERENCE (§12 #1-2) | `test_step3m_keyboard` |
| The held requester's three prompts, `check_code/4`, `read_password/3`, `get_fep_address/4` and `create_message/3` (the login record); `user_password/2` | held; the user is INTERPOLATED | `test_step3m_keyboard` |
| No server running: the held `local_server_socket/2` fails, and the requester writes `Network error.` | held | `test_step3m_keyboard` |
| A local login: the held replier, server and socket table on `port` (TM-100 Fig. 3.8, CORRECTED twice), `message create/2`, `alarm_watch on_after/5` and `wait_and_return/2`, `network_subsystem` (not installed), and kl0's `class_object/2` and `class_name/2` | PRINTED / INTERPOLATED / INFERENCE (§12 #5-11); the probe for PIMOS is OURS | `test_step3m_local_login` |
| The rows blt 42, 43, 35, 36, f4, f5, pmi d6, a8, and blt 41 with R != A | KNOWN-PLAINTEXT, each on held source (its row gives it) | `test_kl0.py` (row count 153), and the two tests above |

**The dialogue reached** (`test_step3m_local_login`):

```
Enter FEP node name--------->   local
Enter your PIMOS user name-->   pimos
Enter your PIMOS password--->   (not echoed)
Your request is accepted.
Login procedure starts.
OK. Your initial program starts.<000a>
Good luck!<000a>
beep, beep: the requester waits for a key, and a key ends its process
```

The server's answer to the held `io(1)`, NI, equals the output of
`ref/pimm/fep.py` `login_record(id=0, node='local', rn='pmpsi',
rp='pmpsi', un='pimos', up='')`, compared in the test by a read-only
import. It does not equal `fep.LOGIN`, whose RP is `''`. Both values
are OURS, and they differ in RP only (`boot_route.md` §6.3).

**Where it stops.** The requester has done its work and waits for a
key, as does every other process. The probe called the server's and the
replier's held `io/4` directly. The real path goes through
`fep_message_assembler`'s 620 frames, and that still stops at
`substring/7` from 16 to 32 bits (@122, unwitnessed). No clock is
modelled, so no timeout fires.

**Injections, observed.** Each injection was made from a backup copy and
restored by copy, and `cmp` was clean afterwards. `test_kl0.py` stayed
OK unless stated.

- K1-K5, on the keyboard path, re-run on the final tree: each makes
  `test_step3m_keyboard` and `test_step3m_local_login` FAIL, and nothing
  else. The details are in `test_step3m_keyboard`'s header.

- C1-C16, on the local login's pieces. The full list is in
  `test_step3m_local_login`'s header.
  - C1 (connect/2 one way), C2 (a port sends to itself), C3 (the alarm
    waits on the peer), C6 (`class_name/2` keeps the package), C9 (the
    substring/7 byte order), C10 (`copy_string_elements` rotated), C12
    (pmi d6 without its cut) and C16 (subtract into A): that test FAILS,
    and nothing else.
  - C4 (`message create/2` fails) and C7 (`class_object/2` fails): that
    test, `test_fep_census` and `test_step3f_census_recipes` FAIL. C7
    also fails `test_kl0` `test_census`.
  - C5 (the network installed): that test ERRORS and `test_fep_census`
    FAILS.
  - C13 (multiply adds) and C14 (divide swapped): that test and
    `test_step3m_keyboard` FAIL.
  - C8 (pmi a8 truncated), C11 (f5 strict) and C15 (f4 not strict):
    `test_espc.py` is OK, so the run does not discriminate them.
    `test_kl0.py` `Step3mRows` was added for them (set_x_unit0/2 at its
    boundaries; view_selector `$or$11` with N = Max), and it then FAILS
    (C8 ERRORS).

**Census, recomputed row by row** against 167ea83d (MEASURED
2026-11-25, `_G` numbering normalised). Three held rows go from refused
to success, and each gets there only through kl0's INTERPOLATED
`class_object/2`. Those are runs on an inference, NOT progress, in the
same way as the two artifact rows.

- **Six packages:** 318 / 12 / 199 becomes **319 / 12 / 198**.
  - pimmcsp `dummy_kl1_value_cell free/1` goes from refused to success,
    past the instance `class_object/2`. No source is held for that
    class.
  - Nine rows move their stop past blt f4 and f5.
    - Five go to an unbound argument of `if_less_than` or
      `if_not_less_than`: `array_index_buffer` and `wshell_buffer`
      `set_to/4` and `reset_to/4`, and `scroll_bar_icon code/4`.
    - Four go to an unbound receiver: the `state_pe` rows, at
      `draw_string/6`.
    - All of these are the census's own unbound inputs.
- **Plain FEP:** 802 / 234 / 413 becomes **806 / 234 / 411**, and the
  rows go from 1,466 to 1,468.
  - The two new rows are `message create/2`, inherited by pimscsi `cmt`
    and `scsi` (nature `simpos##message`). Both succeed. They are
    artifacts.
  - Two rows go from refused to success, both past `class_object/2`:
    the replier's `io/4` and `scsi_handler exit/1`.
  - Six rows move their stop:
    - the replier's `io/5` and `do_io/6`, to `set_string_element` on an
      unbound argument;
    - `scsi_handler goal/1`, `open/1` and `invoke/1`, to the lost
      `mbus_allocator`;
    - pimscsi `packet free/1`, past blt 35, to `add_first/2` on `nil`.
- **With recipes:** 829 / 235 / 385 becomes **832 / 235 / 384**.
  - The same two artifact rows.
  - `scsi_handler exit/1` goes from refused to success.
  - The replier's `io/5` moves to substring/7 from 16 to 32 bits, and
    its `do_io/6` to `set_string_element`.
  - The editor's `get_title/3` moves from blt 36 to the same
    unwitnessed substring/7 width.
  - The other three `scsi_handler` rows and `packet free/1` move as in
    the plain census.
- Slot constants are unchanged (157 plain, 110 with recipes). The step's
  progress is in its two tests, not in the census.

### Step 3n: the held requester logs into PIMOS through the held front end (2026-11-25)

Step 3m's probe is replaced by PIMOS itself. PIMOS runs on
`ref/pimm/pimm.py` from the IPL's link checkpoint. The PSI side is the
held `pimos_scsi_front_end` on kl0. `fep_bridge.py` (OURS) is the
bridge between them. The boundary and the message table are in
`../docs/simpos/boot_route.md` §6.5, the transcript in §4.6, and every
inference in `../docs/simpos/source_check_2026-11-24.md` §13.

**The transcript in the requester's window** (all PIMOS's texts come
from `login.kl1` through the held replier):
`Enter FEP node name--------->` `local`, `Enter your PIMOS user
name-->` `pimos`, `Enter your PIMOS password--->`, `Your request is
accepted.`, `Login procedure starts.`, `OK. Your initial program
starts.<LF>`, `Good luck!<LF>`, then two beeps. PIMOS's shell window is
still `fep.py`'s. With `pwd` typed there it shows `Shell>> `, ` The value
of task: directory is ">sys>user>pmpsi" . <LF>` and `Shell>> `, the
pinned `lockstep_shell.APPS['pwd']`.

**What kl0 needed** (each labelled at its place):
- `substring/7` from 16 to 32 bits and back (INFERENCE: the high half
  first; U = 0, V = N).
- A 32-bit string element read signed, and `get_integer`'s immediate
  sign-extended (INFERENCE, `take_argument/5` @17b-17d).
- Rows blt 30 `subvector` and pmi 36 `get_vector_6`
  (KNOWN-PLAINTEXT), and blt 0d `object/3` (INFERENCE: a type test; its
  outputs are left unbound). `kl0_opcodes.tsv` has 156 rows.
- The idle interrupt (OURS): when every process waits, the bridge's
  packets are put on the front end's stream with the printed `put/2`.
- `exterminate/1` (`standin/process.esp`, INTERPOLATED). A process that
  kills itself gives up the processor (OURS).
- `world root_path/3` and `pathname remote_or_local/6` (kl0 models,
  INFERENCE).

**Stand-ins**:
- New: `abort_handler`, `tcpip_network_subsystem` (is_installed fails:
  no Ethernet, OURS), `monogyny_list_index` (one object per key,
  INFERENCE).
- Added to: `process` (`set_area_limit_execution/7`, `set_package/2`,
  `exterminate/1`), `stream` (`grant_stream/2`) and `world`
  (`default_logical_name/2`), each INTERPOLATED.
- Corrected: `string append/3` takes the first string's element size,
  and `list_index` keeps its entries in heap vectors. The front end's
  failure-driven loop had undone them.

**RP.** It stays `pmpsi`, the PSI user's registered password (OURS,
step 3l). The held requester sends it, and the held
`simpos_user_device` identifies with it. Both values, this one and
`fep.LOGIN`'s `''` (not changed), are still unsourced.

**Tests** (`test_fep_bridge.py`, 4 in the suite in 4 s, 1 opt-in):
- `Assembler`: the held assemble/3 equals `fep.pack_message` on five
  messages. Disassemble/3 decodes eight packets of PIMOS's.
- `Scripted`: PIMOS's messages of the pinned run fed to the PSI alone.
  The answers are `fep.py`'s, then the NI.
- `Tape`: the live run's 12 exchanges replayed. The window is checked,
  and the shell texts against `APPS['pwd']`.
- `test_live` (`FEP_BRIDGE_PKL=...`): the live run against the tape.
  Measured: 38 s, 15.5 GB resident.

Eleven injections were made against `test_fep_bridge.py`, each into
the file from a backup copy, copied back, and checked with cmp. The
observed failures are in the test's header. Nine are discriminated
there. Two change nothing on this path, as traced: blt 0d always
failing (it meets only the atom `nil` here) and `exterminate/1` not
yielding (each dying process calls it last). They are discriminated by
new unit tests:
- `test_kl0.py` `Step3nRows`: `get_vector_6`, `object/3` and
  `subvector` on held code, with four injections.
- `test_espc.py` `test_step3n_exterminate`: a process that kills itself
  runs nothing after.
- `test_espc.py` `test_step3n_monogyny_list_index`: `put_at/3`
  replaces.
Each has its observed failures in its header.

**Census, recomputed row by row** against 2eda555c (MEASURED
2026-11-25, `_G` numbering normalised):
- **Six packages:** 319 / 12 / 198 becomes **322 / 12 / 195**.
  paragraph `graph_status_element create/3`, `get/2` and `set/2` go from
  refused at pmi 36 to success. That is unbound probing past an opcode
  that was missing. The compiled-against-held comparison
  (`test_espc.py` `test_census`) goes from 98 / 86 / 40 / 3 to
  101 / 86 / 40 / 0.
- **Plain FEP:** 806 / 234 / 411 becomes **810 / 238 / 403** (1,468
  rows). 15 rows change:
  - Real: the front end's `create/6` goes from refused to success. It
    is the path of the bridged run.
  - blt 0d's 10 rows go on. 3 succeed and 1 fails. Traced: in these
    rows `object/3` meets only a slot's initial value (the atoms `none`
    and `nil`, or a census slot constant) and fails on it. These are
    census artifacts, not progress. The other 6 stop later.
  - simpos_user `identify/4`, `regist/4` and `setup_process/4` go from
    refused to failure: an empty index in a census row.
  - `exterminate_fep/1` moves to the census's missing ready queue.
- **With recipes:** 832 / 235 / 384 becomes **837 / 239 / 375**. 17
  rows change.
  - The same 15 rows.
  - The replier's `io/5` goes from refused to success: the assembler's
    16-to-32 path, real.
  - The editor's `get_title/3` moves to an unset output stream (a slot
    constant).
- Slot constants: 157 plain (unchanged), 110 to 111 with recipes.

<!-- end verbatim -->
<!-- verbatim: psi/README.md@80154f73 lines 5226-5294 -->
### Step 3o: the debugger's listener, TM-134's dialogue typed into it (2026-11-26)

The boot route's B8 (`../docs/simpos/boot_route.md` §4.9) had one top
level, the system menu. SIMPOS has a second (§1 of that page): the
debugger, "for debugging but also an ESP listener" (`shell.md` §5.4),
and the dialogue that starts a program in a new process is typed there
(TM-134 PDF p71, folio 67). The step's recorded next item, keyboard
input past the requester's prompt, was already done by step 3m (and
per-window focus by window M7); the menu path's create, create
(#process), activate was already `coordinator.esp` `start/2` (step 3l).
What step 3o adds is the listener. Every inference is in
`../docs/simpos/source_check_2026-11-24.md` §14. Tests:
`test_boot_route.py` (a new file; in `../run_tests.sh`).

| What runs | Label | Test |
|---|---|---|
| The held login.com's first item, `{"debugger", simpos##debugger}`, chosen with the mouse on the SYSTEM MENU, starts `standin/debugger.esp` in a new process (the coordinator's `start/2`, step 3l) | item HELD; the class lost, the stand-in OURS | `test_step3o_dialogue` |
| The window `debugger_1` (the count INFERENCE), the prompt `:- ` on the line of the goal typed (`debugger_window.esp` `putt/2`, INFERENCE), `> Success !!` / `> Fail !!` and a blank line, a `Variable Window` of `Name = $class,` ... `;` | SCREENSHOT TM-134 PDF p68, p71; TM-125 Fig 4 | `test_step3o_dialogue`, `test_step3o_variables` |
| A line read with the window's `getl/2` (window M1's path: `{key, Code}` to the selected window), read as a goal by `kl0.py` `debugger_read_goal` (`esp_reader.py` `read_goal`, the prefixes `:` and `#`), run with `refute/3`; variables kept from goal to goal | reader and run OURS; persistence INFERENCE (Fig. 6-4) | all four |
| TM-134 p71's three goals with the held `pimfep##pimos_login_requester` for the printed-in-part `hypocycloid_drawer`: `:activate` returns at once and the prompt comes back while the requester runs in `Proc`, a child of the debugger's process; its dialogue then equals the menu path's (`test_step3m_keyboard`) | PRINTED dialogue and prose; the requester HELD | `test_step3o_dialogue` |
| `:create(#process,Proc).` again: `> Fail !!` (Proc keeps its value); a line that does not read: `> Syntax error !!` (OURS text); a new variable joins the Variable Window | INFERENCE / OURS | `test_step3o_variables` |
| The subroutine form `:create(#c,R), :goal(R).` runs in the debugger's process: no prompt comes back | PROSE TM-134 PDF p69; TM-786 p5 | `test_step3o_subroutine_form` |
| B4: the held `pimos_timer` alarm 303 already ran on the earlier stand-ins and is pinned now; `alarm_watch on_at/2` is new, so 302 runs too; both reply `{Id, 1, 9}` (9 = wake_up), at once (no clock) | INTERPOLATED from the held send @14e; the reply HELD (@12b-131) | `test_step3o_timer_alarms` |

The screen (`test_step3o_dialogue`, pinned by its PBM sha256;
`../docs/simpos/screens/debugger_dialogue.png`, written by
`python3 -I psi/test_boot_route.py --png DIR`): `debugger_1` at the right
with the three goals and their answers and the prompt again, the
Variable Window under it, and the requester's window, cleared after the
password, showing `Network error.`.

Open item 4 of step 3l (`boot_route.md` §5 item 2), where the sources
allow: blt 0d was done in step 3n; `get_interpreter/2` and
`has_been_reshaped/1` have been stood in since window M4 and M7 (recorded
now in "Open"); 303 ran already and is now pinned, 302 is new, but a delayed alarm needs a clock (open); blt
a8 (9 held uses, all in pimscsi without source) and `terminate_core`'s
PCB word 15 (read at `pseudo_pe_process` @3bb and given to
`remove_only/2`, written by no held cell) stay blocked.

**Injections, OBSERVED** (2026-11-26; each in a private copy of `psi/`,
the worktree untouched; `test_boot_route.py`, `test_espc.py` and
`test_kl0.py` run; all else OK):

| | injection | fails |
|---|---|---|
| D1 | `bind/2` gives no name its earlier value | `_dialogue`, `_variables` (refused at the third goal: activate/2 to an unbound receiver) |
| D2 | a send of activate/2 runs the object's goal/1 in the debugger's process | `_dialogue`, `_variables` |
| D3 | `;` after every binding in the Variable Window | `_dialogue`, `_variables` |
| D4 | the reader takes a method call's arguments in reverse | `_reader`, `_dialogue`, `_variables`, `_subroutine_form` |
| D5 | a failed goal answered `> Success !!` | `_variables` |
| T1 | `alarm_watch on_at/2` fails | `test_step3o_timer_alarms` |

test_espc.py and test_kl0.py stayed OK in all six. Then, with
`test_boot_route.py` only:

| | injection | fails |
|---|---|---|
| S1 | a send of goal/1 succeeds without running the goal | `_subroutine_form` (ERROR: no requester window) |
| P1 | `putt/2` ends its line | `_dialogue` (the cells and the frame's sha) |
| T2 | `alarm_watch on_after/2` fails | `test_step3o_timer_alarms` |

**Census.** Unchanged: `test_espc.py`'s and `test_kl0.py`'s census pins
pass with the two new classes and `on_at/2` (2026-11-26). No held class
inherits `debugger` or `debugger_window`, and the census's
`pimos_timer` rows never reach `on_at/2` (`kl0.py census --fep`, rerun
2026-11-26: `on_at/4` and `on_after/4` fail on their unbound count,
`do_on_at/4` and `do_on_after/4` refuse at `allow_forced_event/1` to an
unbound receiver, as before).

<!-- end verbatim -->
