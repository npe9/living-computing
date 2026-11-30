# `psi/`: ESP compiler history: steps 3g to 3i (2026-11-25)

Part of `psi/`; the index and the current state per topic are in
[`../README.md`](../README.md). Moved verbatim from the old `psi/README.md`
(base 80154f73) on 2026-11-30; dated sections are history, newest last.

<!-- verbatim: psi/README.md@80154f73 lines 2064-3121 -->
### Step 3g: `stream:see/2`, `try_to_see/2`, `try_to_get/2` (2026-11-25)

**The search.** No printed or held source defines `see/2` on a stream.
Searched (2026-11-25):

- the page images of TM-100 PDF p13-15 (Fig. 3.6 prints `create/2`,
  `put/2`, `get/2`; the prose names no other method) and TR-056 PDF
  p12-13 (folio 10-11: "Two major operations on a stream", `:put` and
  `:get`; a stream "looks like a tap on a pool");
- TM-009 p5-6 (OCR: a stream's operations are put and get);
- the held ESP source: the 24 IFS SIMPOS/CESP archives, kappa2, the ESP
  manuals, and `pimos`, `psdpim`, `pimosman`, `pimosobj`, `vpim`,
  `pkl1` and the other IFS and `icot-other` archives (grep `:see(`,
  `try_to_see`, `see_with_key`);
- every predicate of the eleven held packages (`see/2` and
  `try_to_see/2` sends).

What the search found:

- `see/2` sends: two, both in pimfep, whose source is not held.
  - `as_pimos_device` `$or$1/3` @215-22b, the body of every device's
    `loop_main/1`: `:see(S, _)`, with a fresh variable (@21b) never read
    again; `inhibit_forced_event/1` (@21f); `:get(S, M)` on the same
    stream (@223); the local `refute/3` on M (@227).
  - `pimos_tcpip_socket` `do_getb/3` @3b0-3c3: `allow_forced_event/1`
    (@3b9), `:see(S, _)` (@3bd, result unused), `inhibit_forced_event/1`
    (@3bf), `:get(S, M)` (@3c3).
- `try_to_see/2` sends: two, source not held, and here the result is
  used.
  - pimfep `pimos_tcpip_socket abort_loop/1` @30e-324: `:try_to_see(S,
    M)`, `fep_message_assembler get_command/3` on M, `== 210`, cut, then
    `:get(S, _)`.
  - pimmcsp `csp_stream_interface` `$or$2/1` @281-28e: `:try_to_see(S,
    X)`, `string(X,_,_)`, cut, `:get(S, _)`.
- `try_to_get/2` on a `:create(#stream, S)` stream, HELD-SOURCE: fuzclust
  `src/cliant.grape`:212-215 (`try_get(Stream,Mes) :- :try_to_get(Stream,
  Mes),!; try_get(Stream,Mes) :- Mes=none,!;`, polled in a `repeat` loop
  at 203-206; the stream made at 358-360) and icotext
  `src/bunkatu_io.esp`:24. Also kappa2 `kernel/svm/SVMSG.ESP`:132 (a
  `channel_set`) and pimfep `pimfep_message_sender`
  `clear_from_fep_stream/5` @2c3-2c4.
- In other classes, `see` looks without taking. This is ANALOGY only.
  kwic-esp `doc/classSpec.doc` (ISO-2022-JP):
  - its taps' `see_with_key/3` and `see_key/2` are "the same as the
    simpos pool tap's";
  - its own `see/4` reads the current position, "the current position
    is not changed", beside a `get/4` that advances it.

  The `:see(B, Char)` sends to text buffers (cil `ds_fep.esp`:1842-1908)
  and kappa2's `:see(Buffer,Size,MDU)` are the same idea, in buffer
  classes.

**The stand-ins (INTERPOLATED, `standin/stream.esp`).** Each copies the
printed `get/2`. The post queue's oldest object is looked at, by a new
`post_queue see_object/2` (name OURS), instead of taken out.

- `see/2` waits as `get/2` does (hook, then suspend) and removes
  nothing. That it waits and removes nothing is INTERPOLATED from the
  `see/2` call sites: forced events are allowed around it, and the
  `get/2` after it takes the object. What its second argument receives
  (the oldest object) is INFERENCE, from `try_to_see/2`, whose result is
  read.
- `try_to_see/2` is the same, and fails at once on an empty stream.
  Failing is INFERENCE from the `try_to_` prefix.
- `try_to_get/2` is `get/2` that fails at once on an empty stream: from
  the fuzclust polling loop.
- Not modelled: `put/2` resumes one waiting process. A process waiting
  in `see/2` and another in `get/2` on one stream are not distinguished.

**`process:suspend/2` refuses (OURS, kl0 `SIMPOS_MODELS`).** kl0 runs one
process and no scheduler. A process that suspends here waits for a put
or resume that nothing can make. Run, the printed body (TM-100 Fig. 3.1)
fails for the census's process: `:self(#process, P)` makes it with
new/2, its status is nil, and nothing makes it ready. So the wait would
show as a clean failure. kl0 now refuses there, with cause `would
suspend`. Before this step no census row reached `suspend/2` (MEASURED:
a dispatch probe, plain and recipes). So the only earlier behaviour that
changes is the test of `get/2` on an empty stream (`test_stream_runs`).

Effect, row by row against HEAD before the step (MEASURED 2026-11-25):

- Plain `census --fep`: identical (807 / 154 / 442 / 16 / 1).
- With recipes: totals unchanged (809 / 154 / 440 / 16 / 1). The 17 rows
  that stopped at `simpos##stream:see/2` move from `simpos` to `would
  suspend`:
  - `goal/1`, `loop_main/1` and `invoke/1` of `pimos_timer`,
    `simpos_user_device`, `pimos_remote_login_server`,
    `pimos_remote_login_replier` and `pimos_standard_io_window` (15);
  - `loop_main/1` of `pimos_file` and `pimos_directory` (2).

  Each waits in `see/2` on its device's empty input stream. That is
  what a device with no request does. It is not progress, but the gap
  is now the missing request, not a missing method.
  `pimos_window_process:see/2` (a different receiver, the window process
  itself) is still refused.
- With one message on its input stream (`test_step3g_stream_see`), a
  timer's `loop_main/1` sees it, gets it (the stream is empty after),
  and its local `refute/3` stops at `fep_message_assembler
  disassemble/3`'s blt 6f (`list_to_vector`, unwitnessed).

Test (`test_espc.py` `test_step3g_stream_see`): the empty-stream cases;
`see/2` and `try_to_see/2` leave the oldest object; `try_to_get/2` takes
it; the timer loop. `test_step3f_census_recipes` pins the 17 `would
suspend` rows. Injected from a backup, restored by cp, cmp-checked.
Observed, with `test_kl0.py` passing each time:

- `see/2` taking the object out: only `test_step3g_stream_see` fails.
- `try_to_see/2` waiting: only `test_step3g_stream_see` errors.
- `try_to_get/2` leaving the object: only `test_step3g_stream_see`
  fails.
- kl0's suspend/2 model removed: `test_step3f_census_recipes`,
  `test_step3g_stream_see` and `test_stream_runs` fail.

### Step 3g: census requests, and blt 48 with R != A (2026-11-25)

**Where a request sits, read from held code.**

- *A device command.* The device's local `refute/3` (`as_pimos_device`
  @129-145) handles it:
  - `fep_message_assembler disassemble/3` (@8f-ac) takes message
    elements 0 and 2 (@96-9b) and the argument list, and makes the list
    `[Id, Code | Args]`;
  - blt 6f (`list_to_vector`, unwitnessed) makes it a vector;
  - `convert/3` gives the command's name;
  - `:refute(Device, Name, Vector)` calls the handler.

  So a handler's A0 is the request's Id and A1 its code. The other
  readers agree:
  - `get_device_id/3` reads element 0 (@3c-44);
  - `get_command/3` reads element 2 (@14-1c);
  - `close/3` replies `{A0, 1}` (@6e-77).

  That the vector's elements arrive in order is `fep_services.md`
  §6.1's INFERENCE. A window passes its commands on to its editor the
  same way: `pimos_window kl1_message/2` (@77-98) disassembles,
  converts, calls `get_editor/2`, and sends `:refute(Editor, Name,
  Vector)`.
- *An abort handler* takes its request's Id as A0. `simpos_user_device
  io/5` (@36-4c) catches `pimos_abort` with `abort_string_io` and `{Y0}`,
  where Y0 is its own A0. `pimos_timer on_after/4` (@63-7d) does the
  same with `abort_timer` and `{Y0, X8}`.
- *A creator's device id* is the first element of the create message.
  Each creator keeps it for `:set_device_id(Dev, Y)` and for its
  creation reply `{Y, 1}`:
  - `create_timer/9`: A3 (@1d, @41-44, @52-58);
  - `directory/10`: A3;
  - `create_with_buffer/10`: A3;
  - `create_string_io/10`: A3 (@19, @3b, @4f-51);
  - `pimos_file create/9`: A4. Its callers `read_open/10` and the other
    open handlers (@67-72) put the open mode (`read`) in A0, which
    shifts the message one place.
- *PIMOS gives device ids from 16*: `scsi_fep.kl1` `create/2` (22-23)
  seeds `id_manager/3`, which answers `normal(ID, Stream)` and goes on
  with ID+1 (131-141, 157-160).

**The values (OURS), kl0 `REQUEST_ID`, `request_args`.**

- Creators: the device id is 16, the first id PIMOS gives.
- Command handlers: an instance method of an heir of `as_pimos_device`
  or of `pimos_window_editor`, whose class has a recipe, with arity 3 or
  more, and whose name the held `fep_command_code_table convert/3` maps
  to a code. It gets A0 = 16 and A1 = that code. The other arguments
  stay unbound.
- Abort handlers (`abort_string_io/2`, `abort_timer/3`, `abort_getb/3`,
  `abort_accept/3`) get A0 = 16.
- Plain `census --fep` is unchanged.

**A step 3f recipe was wrong (CONTRADICTED by the cells).** The
`pimos_file` recipe put the output stream in A0 of `create/9`. A0 is
the open mode (`set_open_mode`, @4b-4e). The output stream is A1
(@37-3a), which stayed unbound. So step 3f's `pimos_file goal/1` and
`invoke/1` successes, and its `initiate/1` failure, ran with a stream as
the open mode. `DEVICE_CREATORS` now names each creator's output-stream
and device-id arguments, and gives `pimos_file` A0 = `read` (OURS: the
mode `read_open/10` passes).

**blt 48 with R != A: KNOWN-PLAINTEXT, row widened.** The witness is
`paragraph##scroll_bar_icon` `$or$0/3`, against `p_hwin.esp`:229-236:

    :code(Icon,X,Y,Code):- Height=Icon!height/4,
        (Y=<Height,!, Code=previous_page; Y=<(Height*2),!, Code=previous_one;
         Y=<(Height*3),!, Code=next_one; Code=next_page);

- `code/4` @14-16 puts Height in A0 (`27 03 00 00`, `49 00 04 00`) and
  executes `$or$0` with Y in A1.
- @282 is `48 00 02 03`: A3 := Height * 2, in a temporary.
- @283 is `67 03 01 00`: not_less_than(A3, A1), which is `Y =< Height*2`
  with the operands swapped (as `=<` compiles; step 3c). Then the cut,
  and the atom `previous_one` into A2.
- @288-289 are the same with 3 (`48 00 03 03`) for `next_one`.
- The source is release 3200 against the object's 3500 (Inputs, above).

Effect, row by row (MEASURED 2026-11-25):

- **Six packages:** 310 / 12 / 207 / 1, totals unchanged. Four `draw/2`
  rows (`predicate_top_icon`, `predicate_bottom_icon`,
  `scroll_top_icon`, `scroll_bottom_icon`) move from `operand` to an
  `execute_graphics_command/2` sent to an unbound receiver.
- **FEP plain:** identical, 807 / 154 / 442 / 16 / 1.
- **FEP with recipes:** 809 / 154 / 440 / 16 / 1 becomes 829 / 152 /
  422 / 16 / 1. Slot constants go from 86 to 96. Of the 45 rows that
  stopped at `set_string_element` on an unbound argument, each was
  traced:
  - 21 succeed. Each was checked alone on a fresh machine.
    - `close/3` and `attention/1` of `pimos_timer`, `pimos_directory`,
      `pimos_window_process`, `simpos_user_device`,
      `pimos_remote_login_replier`, `_server` and
      `pimos_standard_io_window`;
    - `abort_timer/3`, and `abort_string_io/2` of `simpos_user_device`,
      the replier and `pimos_standard_io_window`;
    - `pimos_file` `flush/3`, `ungetb/4` and `attention/1`.

    What they do is put the reply on the device's output stream. A
    timer's `attention/1` puts `[16, 0, 3, 0]`, and its `close/3` puts
    `[16, 0, 1, 0]` then `[16, 0, 903, 0]` (`test_step3g_requests`).
    The layout `[Id, 0, Status, count]` fits the readers above. These
    are real held paths given an OURS request. They are not a running
    front end.
  - 10 `pimos_window_editor` replies reach a slot constant:
    `set_position/5`, `close/3`, `activate/3`, `hide/3`,
    `deactivate/3`, `show/3`, `beep/3`, `set_title/4`, `flush/3` and
    `set_position_by_mouse/3`. Each is a `put/2` in `as_pimos_device`
    @fc, on a window process whose output stream is unset. The window's
    `pimos_window_process` is set only by `pimos_window_process
    initiate/1` (@f0-10d), a process body that never runs. This is an
    artifact, of the kind tabled in step 3f.
  - 2 stop at an operand: editor `get_position/3` and
    `get_inside_size/3`, at `put_integer` with immediate `ffff` (the
    sign of a 16-bit immediate is unwitnessed).
  - 2 stop at an opcode:
    - editor `get_title/3` goes past `pad_string/2` and blt 48 (now
      witnessed) to blt 36 in `fep_message_assembler` @122;
    - `pimos_remote_login_server abort_string_io/2` stops at pmi ff
      (@783).
  - 1, `pimos_file close/3`, is now `receiver not an object`: it sends
    `class_object/2` to `none`, the file object that only `initiate/1`'s
    open would set.
  - 9 still stop at `set_string_element` on an unbound argument. Each
    has a receiver with no recipe, made by new/2, so it has no device
    id and gets no request:
    - `as_pimos_device close/3`;
    - `as_pimos_string_io_device` `close/3` and `abort_string_io/2`;
    - `pimos_string_io_invoker close/3`;
    - `pimos_socket_receiver close/3`;
    - `pimos_tcpip_socket` `bind/4`, `flush/3`, `abort_getb/3` and
      `abort_accept/3`. tcpip has no recipe (`invocation_stack/2`;
      step 3h gives it one, and `bind/4` and `flush/3` then succeed).
- One row outside the 45 also moves: `pimos_remote_login_server io/4`,
  from `equal_string` on an unbound argument to failure.
- **The `pimos_file` correction moves 4 more rows:**
  - `initiate/1`, `goal/1` and `invoke/1` now reach
    `simpos##directory:retrieve/3`, a class not loaded (failure,
    success and success before);
  - `getb/4`, from failure to `receiver not an object` (`end_of_input/1`
    to `none`).
- `pimscsi_fep resign_core/1` moves from failure to success. It is the
  known order effect: alone, it fails.

Tests:

- `test_espc.py` `test_step3g_requests`: `request_args`, and the timer's
  replies.
- `test_step3f_census_recipes`: the totals, 96 slot constants, the
  `pimos_file` recipe, the eight `attention/1` successes, and
  `get_title/3` at blt 36.
- `test_kl0.py` `test_result_register`: blt 48 R != A and the witness's
  cells. `test_census` pins the six-package moves.

Injected from a backup, restored by cp, cmp-checked. Observed:

- creators' device id left unbound: `test_step3g_requests` errors and
  `test_step3f_census_recipes` fails;
- `pimos_file`'s stream back in A0: `test_step3f_census_recipes`
  errors;
- the command-receiver check dropped: `test_step3f_census_recipes` and
  `test_step3g_requests` fail;
- blt 48 R != A refused again: `test_step3f_census_recipes` fails, and
  `test_result_register` (error) and `test_census` fail.

### Step 3g: pmi c6, ce, c3, c1, ff and the cd03/cd04 tables (2026-11-25)

**The jump-base reading, on predicates whose source is held.** Three
predicates were read cell by cell beside their source:

- `kappa##kappaRDM_manager` local `get_BFS_list_only/2` @6b7
  (kappa2 `kernel/rdm/RDMSOPE.ESP`:285-291: `([],[])`, a list clause,
  `(end,end)`);
- `paragraph##view_selector` local `make_com/3` @46d (`p_MAIN.esp`:479-
  689: twenty atom clauses, seventeen 3-vector clauses, two
  `make_com(Mes,...)` catch-alls);
- `paragraph##receiver` `send/3` @11c (`receiver.esp`:38-686: one atom
  clause `read_code`, vector clauses, the catch-all
  `:send(Obj,Term,Ans):- !,Ans="abnormal"` at :686).

What they settle (each target checked against the clause the source
puts there):

- **pmi c6 R; word W1; word W2** (`switch_on_term`, an INFERENCE
  binding to TM-444's indexing group). The base is the cell after the
  two words, c + 3. A_R unbound goes to base + hi16(W2), the try chain
  over every clause (RDMSOPE @6c0 `e4`; make_com @513, clause 1's
  `c2`). An atom falls through to base, a `cc` chain or a `cd00` table.
  A list goes to base + lo16(W2) (RDMSOPE @6c5, clause 2's `2b`; 9 held
  lo16 targets land on a `2a`/`2b`). A vector goes to base + W1: a `ce`
  (make_com @4bb), or an `ff` to fail where no clause takes a vector
  (RDMSOPE @6bf). MEASURED over the six packages: hi16 lands on
  e4/c4/e2/c2 in all 132 c6.
- **pmi ce R, K; word W** (`switch_on_vector`, OURS). A_R is a vector.
  Element 0 unbound goes to c + 2 + lo16(W), a retry chain over the
  vector clauses in source order (make_com @501: seventeen `c3`, kill
  first). Element 0 an atom: X_K := the key Name/N and fall through, to
  a `cc` chain testing register K or to the table cdKK. **K is a
  register, not an arity**: pimscsi's `ce 00 0b` is followed by
  `cc 0b ...`, and each of 20 cdNN tables directly follows a `ce 00 NN`
  (MEASURED over nine listings: the six source-held packages and
  pimfep, pimscsi, pimmcsp; two more follow a ce with an `e2` between).
  **N is the vector's length**, element 0 included: receiver's cd04
  table has the three keys init/4, init/2 and init/5 for `init(pe_view,
  PE,Wid)` (:669-675, a c5 c3 c3 c1 chain), `init(htree_view)` (:678) and
  `init(htree_view,{Id,Nid},Depth,Wid)` (:680). The key cell is tag 01
  with low byte N (ptfread prints it as a selector). kl0 holds it as a
  `Functor`, interned.
- **pmi c3** is the second encoding of e3 (`retry`, target = c + 2 +
  s16), and **pmi c1** of e1 (`trust`). make_com @501 `c3 00 017d`
  lands on @680, the kill clause's `33 00` just past its `c2`. MEASURED:
  864 c3, preceded by c5 or c3 in 817 and followed by c3 or c1 in 811.
- **pmi ff** (`jump`, OURS) goes to c + 2 + s16. It ends a cc chain
  when no constant matched. RDMSOPE @6bf goes to @6d4 `fe`, make_com
  @512 to @81e (the catch-all), receiver @121 to @b8b (the catch-all).
  Byte A is 00 in all 956 held uses.
- **The table's register** is the low byte of its op (cd00 after c7 R
  00 and c6 R 00; cdKK after ce K). `switch_reg` now reads it there and
  checks the switch before the table. Tables cd03 (make_com @4bd) and
  cd04 (receiver @126) get rows. cd02, cd05 and cd08 stay refused: their
  witnesses are not paired with source.

This also settles the step 3f bounded read of pimscsi `command_code/2`
@361 (Open, now removed). The selector entries were `cc` on register
2 after `ce 00 02`. The row's cell + 3 + s16 fits all three of them:
`sense` reaches @37a, `trace` @372 (a chain: trace has more than one
clause) and `read_trace` @388. The two words were W1 = 5 (@369, the ce)
and W2 = 0x150031 (hi16 @379, the `e4` chain; lo16 @395, `fe`).

**Not witnessed, so refused:**

- c6 on an integer, a string or an object (no held c6 `cc` chain tests
  an integer: MEASURED, 117 chains of atoms only);
- c6 with a non-zero second or third byte (5 held, kappa `assoc/3`,
  `set_part_value/5`, `get_node_ID/2`);
- ce on an element 0 that is neither unbound nor an atom. hi16(W) is
  the miss target in both witnesses, and what else takes it is
  UNSETTLED. pimscsi `check_argument/2` @9b sends it to an `ff`;
- ff with byte A != 0;
- a hash table not directly after c7, c6 or ce (two kappa ce have an
  `e2` between).

Effect, method by method:

- Six packages (`kl0.py census`): 310 / 12 / 207 / 1 becomes 311 / 12 /
  206 / 1. `pimmcsp##pe_registers register_type/3` succeeds; checked
  alone, its unbound first argument takes clause 1 (`nifr`).
- Plain `census --fep`: 807 / 154 / 442 becomes 808 / 163 / 432. In the
  recipe census, 829 / 152 / 422 becomes 831 / 161 / 411. Every new
  success and failure was checked alone on a fresh machine.
  - `pimos_remote_login_server device_abort/1` succeeds (both censuses);
    `abort_string_io/2` too, with its recipe and request.
  - 9 fail: pimscsi `cmt`'s and `scsi`'s `check_argument/2`, `low_if/2`,
    `send_request/5`, `receive_request/5`, and `scsi_communicator
    check_argument/2`. Not progress. The cause was traced for
    `check_argument/2` only: the census's unbound first argument takes
    clause 1, which binds it to `initiator` (`get r0`, @b8), cuts (`dc
    02`) and then fails on the slot it compares. The other six were
    checked alone but not traced.
  - 6 stop at `not_less_than` on an unbound argument (cmt and scsi
    `send_data/4`, `receive_data/4`, `request/4`).
  - `pimfep_message_log dump_log/1` and `/2` reach `vector_element` on an
    unbound argument.
  - `pimos_scsi_front_end exit/1` reaches `process:children/2`.
  - 9 more stop later at another opcode (blt e1, blt a8, blt 05, pmi
    34), and none stops at c6 any more (21 before).
  - None leaves success.

Tests (`test_kl0.py` `Step3gSwitches`):

- `test_get_bfs_list_only`: each first-argument type on RDMSOPE's
  predicate. A list reaches clause 2 and stops at the unrowed pmi 3b
  @6c9.
- `test_make_com`: an atom, a vector, a vector with element 0 unbound
  (kill first), and a vector and an atom with no clause.
- `test_receiver_send`: `goal_name`, both `view_mode` clauses, the
  catch-all for a vector, an atom and a list, clause 1 for an unbound
  message, the three init keys, and the refusals.
- `test_get_tap_type`: kappaMDM_schema_table `get_tap_type/2` @1ce
  (KP_MDMSCT.ESP:316-321), the witness for `cc` testing a vector key on
  the register ce loaded: `primitive`, `{primitive,table}` and
  `{table,id}` take their clauses; `{table,x}`, `{foo,1}` and
  `{primitive,table,z}` fail.
- `test_handlers_are_the_table` (132 rows) and `test_census` pin the
  counts; `test_espc.py` pins the FEP censuses.

Injected from a backup, restored by cp, cmp-checked. Observed:

- c6 sending a list to the atom path: `test_get_bfs_list_only` fails
  (`test_receiver_send` passes: there a list and an unknown atom both
  reach the catch-all), and `test_espc.py` passes;
- c6 sending a vector to the unbound target: `test_receiver_send`
  errors, and `test_espc.py` passes;
- ce's key length N - 1: `test_make_com` errors and `test_receiver_send`
  fails; `test_fep_census` and `test_step3f_census_recipes` fail;
- ff's target c + 3: `test_get_bfs_list_only` errors;
  `test_fep_census` and `test_step3f_census_recipes` fail;
- the hash register always A0: `test_make_com` and `test_receiver_send`
  error, and `test_espc.py` passes;
- the c3 row dropped from the table: `test_make_com` and
  `test_receiver_send` error, `test_census` and
  `test_handlers_are_the_table` fail, and `test_espc.py` passes;
- cc reading its constant with `const_cell` (no vector keys): only
  `test_get_tap_type` errors, and `test_espc.py` passes.

### Step 3g: `process:invocation_stack/2` (2026-11-25)

`standin/process.esp` gains `:invocation_stack(Process, Stack)`, the
list object itself. It is INTERPOLATED in the same way as the slot
accessors, from:

- the printed slot `invocation_stack`, a list (TM-100 Fig. 3.1, PDF
  p8);
- the held source kappa-p.tar.Z `src/emu/kappaPITR.esp`:13-14,
  `:self(#process, Proc), :get_first(Proc!invocation_stack, Prog)`,
  whose `Prog!kappa_in_stream` shows that the first element is the
  calling program;
- the held compiled caller `pimos_tcpip_socket create_socket/9`
  @4d-59, the same sequence through a method.

That it answers the list object and not a copy is OURS.

Effect: tcpip still has no recipe. A fresh census process runs no
program, so `get_first/2` fails on its empty stack and the creator
fails. A recipe would have to push the front end's program, which the
census does not run. In both censuses one row moves:
`pimos_tcpip_socket create_socket/9` now stops at `process:status/3`
(inside activate/2, like the other creators), not at
`invocation_stack/2`. That is a census order effect: the census's one
process is shared, and an earlier row's `assign/1` left a program on
its stack. Alone, on a fresh machine, the creator fails at
`get_first/2`. Totals are unchanged. Test (`test_espc.py`
`test_step3g_invocation_stack`): on the empty stack the creator fails.
With an `as_program` pushed, `invocation_stack/2` answers the stack,
and the held creator runs to activate/2 with that program as the
device's `fep_object`, the process as `fep_process` and device id 16.

Injected into the stand-in from a backup, restored by cp, cmp-checked.
Observed: with `invocation_stack/2` answering a new empty list,
`test_step3g_invocation_stack`, `test_fep_census` and
`test_step3f_census_recipes` fail, and `test_kl0.py` passes.

`get_interpreter/2` and `has_been_reshaped/1` are still not stood in
(Open).

### Step 3g: step 3f's INTERPOLATED and OURS parts, re-checked (2026-11-25)

Every page, line and cell that step 3f cited was re-read. The record is
`../docs/simpos/source_check_2026-11-24.md` §7. What changed:

- CORRECTED: `get_position/3` is on TM-115 PDF p64 (folio 59), not p63
  (`standin/pmacs_window.esp`, `subsystems/window.md`).
- CORRECTED: LOADER.ESP:252-256 tries `object` before `template_file`;
  the pimfep invoker tries them the other way round. The model's
  answers are the same in either order.
- CONTRADICTED, already fixed in step 3g: the creators' A0 is not
  always the output stream. For `pimos_file create/9` it is the open
  mode.
- UPGRADED: `get_title/2` is printed on TM-115 PDF p64 (for a menu
  window); `library:get_class_object` is printed as `/c2` in TR-283 PDF
  p18 Table 4.
- CONFIRMED: TM-125 PDF p15-16, TM-112 PDF p16, TR-283 Table 4's
  `enter_atom/c2`, `p_wshell.esp`:211, the kappa2 `assign` call sites,
  the front end's three message elements (@42e-447), `fep_scsi_output
  create/7`'s `simpos##stream` and `pass_body.kl1`:68.
- Unchanged and still OURS: the window model (slots, initial values,
  no display) and the atom name being the string's text. `assign/1`'s
  effect is still NO SOURCE FOUND.

No code path changed, so no census row moves.

### Step 3h: the six pimscsi failures, traced (2026-11-25)

Step 3g left six new failures untraced: `low_if/2`, `send_request/5`
and `receive_request/5` of `cmt` and of `scsi`. Each was run alone on a
fresh machine with a trace (MEASURED 2026-11-25). All six are **held
behaviour**, not census artifacts.

- Each method lists its arguments for scsi_communicator
  `check_arguments/2` (@130-147). That checks each element with
  `check_argument/2` (@93-10d), and on a failure it sets `status :=
  software`, `detail := arguments` (@13f-146) and fails (`fe`, @147).
- All three list the atom `initiator` (scsi_low_if `low_if/2` @f1-f5).
  Its clause (@b7-bd) unifies `Obj!lun` with `initiator`.
- The receiver is new/2's instance, so `lun` is 0, its template
  constant. 0 is a target's lun: the `target` clause (@be-c4) is
  `integer(Obj!lun)`. scsi_common_if `create/4` writes an integer there
  (@46-49), `create/3` writes `initiator` (@22-25).
- An scsi left with lun 0 is a state held code makes. scsi_handler
  `initiate_device/7` makes its scsi with `:new` and writes no lun
  (@3cb-3d3: new/2, set_device/2, add_at/3). So does `shutdown_device/4`
  (@413-41c). So the six rows are initiator methods sent to a target.
  They fail as the held code says.

The step 3g README and test comment that put this down to "the census's
unbound first argument" were right only for `check_argument/2`.

**No recipe.** A recipe through `create/3` (unit 0, as scsi
`initialize/1` @2b-30 passes it) was tried and dropped. It only swaps
the stops: the target methods (`send_data/4`, `receive_data/4`,
`transfer/6`, scsi `receive_command/3`) then fail at `target`, and the
initiator methods stop at the unit check. Which mode the census should
pick would be OURS.

**The 6 `not_less_than`-on-unbound stops** (cmt and scsi `send_data/4`,
`receive_data/4`, `request/4`): the `unit` clause (@c5-ce) tests `0 =<
Unit =< 7` on the census's unbound unit. They are artifacts of unbound
probing and stay refused (fail loud). The held callers pass a run-time
value:

- pimfep `scsi_stream`'s local `send_data_to_handler/4` (@3aa-3b3) and
  `receive_data_from_handler/4` (@354-35d) pass their own arguments
  through (from `send_data/5` @244-25b and `refute_internal_command/4`).
- cmt's own `test_unit_ready/1`, `inquiry/1` and `request_sense/2` pass
  `Obj!cmt_unit` and `Obj!cmt_lun` (`$or$4/2` @119-125, `$or$5/2`
  @12e-13a, `$or$6/3` @143-14e). Those rows are in the census already.

No single held constant is the unit, so none is invented.

Test (`test_espc.py` `test_step3h_scsi_mode`): a pin of held behaviour.
- On lun 0, the three initiator methods fail with status `software`,
  detail `arguments`.
- With `lun := initiator`, written by the held `set_lun/2`, they get
  past it: `low_if/2` to an opcode (blt e1 before the next milestone,
  blt e0 after it), the other two to the unit check.
- `send_data/4` reaches the unit check on lun 0 and fails at `target`
  on an initiator.

### Step 3h: pmi 34 and 35, `get_vector_4` and `get_vector_5` (2026-11-25)

**KNOWN-PLAINTEXT**, `paragraph##receiver send/3` beside `receiver.esp`
(release 3200 against the object's 3500):

- @b2f `34 00`, atom `init`, atom `pe_view`, `41 04`, `41 05`. That is
  :669 `:send(Obj,init(pe_view,PE,Wid),Res):-!`: the head's 4-vector in
  A0. The body's copy is `b4 00` (@b37), the witnessed put_vector_4. The
  same holds at @b3f (:672) and @b4f (:675).
- @b67 `35 00`, atom `init`, atom `htree_view`, `41 00`, `41 04`, `41 05`,
  then `32 00` on X0. That is :680 `init(htree_view,{Id,Nid},Depth,Wid)`.
  The body's copy is `b5 00` (@b76).
- A != 0:
  - receiver's local `set_pred_pool/2` @11d0 `34 01`, after `2a 01` and
    `41 01` (:1318 `set_pred_pool(L,[{Pred,R,S,Id}|Rest])`);
  - `paragraph##h` local `draw_string/6` @13d `35 01`, after `32 01`,
    atom `draw_string`, `41 01` (h.esp:193 `List =
    [{draw_string,{X,Y,S1,Font,set}}|List2]`).
- The second and third bytes are zero in all 1,755 held 34 and 689 held
  35 (MEASURED over the eleven packages). A non-zero byte refuses.

Effect, row by row (MEASURED 2026-11-25):

- Six packages: identical (311 / 12 / 206 / 1). No row stopped at 34 or
  35.
- Plain `census --fep`: 808 / 163 / 432 becomes 808 / 165 / 430. With
  recipes, 831 / 161 / 411 becomes 831 / 163 / 409. The same four rows
  move in both:
  - `net_spawn_user take_ip_address/3` goes from pmi 35 to failure. Its
    unbound A1 is bound to a vector of five unbound elements, and the
    HELD-SOURCE `e_string` stand-in fails on them.
  - scsi `receive_command/3` goes from pmi 34 to failure. check_argument's
    `string` clause (@ed-f3) tests the census's unbound string with blt
    0b. That is unbound probing.
  - `scsi_device` `do_send_request/3` and `do_receive_request/3` stop
    later, at `melt_arguments/2` sent to an unbound receiver.

  None is progress. Both failures were checked alone on a fresh
  machine.

Tests (`test_kl0.py` `Step3hRows`):
- `send/3` run end to end with the three `init/4` messages and the
  `init/5` one. Each refuses at the body's send to the unbound `d_map`,
  with the rebuilt message in A0.
- An unknown view, and an `init/5` whose element 2 is not a 2-vector,
  reach the catch-all (`"abnormal"`).
- The non-zero bytes refuse, and A != 0 reads the register named.

Injected from a backup, restored by cp, cmp-checked. Observed:
- 34 taking 3 elements: `test_get_vector_4` and
  `test_nonzero_bytes_refused` fail, and `test_espc.py` passes.
- The 35 row and handler dropped: `test_get_vector_5`,
  `test_handlers_are_the_table` and (error) `test_nonzero_bytes_refused`
  fail; so do `test_fep_census` and `test_step3f_census_recipes`.
- The byte refusal removed: only `test_nonzero_bytes_refused` fails.

### Step 3h: blt e1, `integer/1` as a test-and-branch (2026-11-25)

The census's commonest missing opcode (7 recipe rows, 14 six-package
rows). It was listed as seen only in `$or$` predicates whose source is
not held. In fact 16 of its 156 uses in the source-held packages are in
paragraph, and a `$or$`'s source is the disjunction in its parent
clause.

**KNOWN-PLAINTEXT** (release 3200 source against the 3500 object):

- `what_manipulator` `$or$3/2` @53a `e1 00 00 01`, then `74 01 02
  select/2`. That is p_what.esp:87-89 `(Code==exit,!; integer(Code),!,
  :select(W,Code); Code==previous_page,!, ...`. The `==exit` test is
  @537-539. The else lands on @53d = @53a + 2 + 1, the `previous_page`
  test.
- `g_window` `$or$12/2` @704 `e1 00 00 03`. That is g_window.esp:147-149
  `( integer(N),!, :get_number_string(#symbolizer,N,P1); atom(N),!,
  :get_atom_string(#symbolizer,N,P1))`. The integer branch @705-708
  ends in an execute. The else lands on @709 = @704 + 2 + 3, the `atom`
  test (blt 00, not rowed).
- A != 0: `view_selector` `$or$11/5` @a29 `e1 01 00 03`. That is
  p_MAIN.esp:723 `(integer(N),N>Max,!,F1=1,N1=Max;F1=F,N1=N)`, with N in
  A1. The else lands on @a2e-a2f, `F1=F` and `N1=N`.

So e1 is blt 01 (`integer/1`, which fails) as a test-and-branch: go on
if A_A is an integer, else jump to cell + 2 + u8, as f0 does for `==`.
That 0xe0 | n is the branch form of blt n is a NAMING INFERENCE only.
blt e0 (151 held uses) beside blt 00 (`atom`, unrowed) fits it, but
neither is added. The second byte is 0 in all 208 held uses; a
non-zero one refuses.

Effect, row by row (MEASURED 2026-11-25):

- Six packages: totals unchanged (311 / 12 / 206 / 1). 14 rows stop
  later:
  - 10 `csp_pe_control` rows go on to a slot write (`Obj!start := on`,
    @1af; `mpc`, @1f3 onwards) on a receiver whose class has no slots.
    The class has no natures and no slots of its own, so the slots must
    come from a class that inherits it. That is a census artifact of
    instantiating it alone.
  - 4 `state_pe` rows go on to blt f4 (unrowed).
- Plain `census --fep`: 808 / 165 / 430 becomes 809 / 165 / 429. With
  recipes, 831 / 163 / 409 becomes 832 / 163 / 408. The same seven rows
  move:
  - `pimos_fep_initiation_table set_scsi_init_list/2` succeeds. Checked
    alone: the census's unbound list becomes four unbound elements.
    Each is not an integer, so each is stored as `nil` (@149-152).
    Unbound probing, not progress.
  - cmt `test_unit_ready/1`, `inquiry/1` and `request_sense/2` go on to
    a pool constant of kind `raw` (`$or$2/2` @e6, `pmi 29 01 ff 29`, the
    else of its `e1`), which kl0 does not model.
  - cmt and scsi `transfer/6` go on to blt e0.
  - `mbus_allocator allocate_without_check/4` goes on to a SIMPOS class
    not loaded.

Test (`test_kl0.py` `test_if_integer`). Each case runs the held
`$or$` predicate:
- `exit` succeeds;
- 5 reaches `select/2`, sent to the unbound W;
- `previous_page` reaches `previous_page/1`;
- an unbound Code does not reach `select/2`;
- in view_selector, `t` takes `F1=F, N1=N` and 3 reaches blt f4.

Injected from a backup, restored by cp, cmp-checked. Observed:
- The branch inverted: `test_if_integer` and `test_census` fail; so do
  `test_espc.py`'s `test_fep_census`, `test_step3f_census_recipes` and
  `test_step3h_scsi_mode`.
- The byte refusal removed: only `test_if_integer` fails.

### Step 3h: `process:children/2`, and `status/3` searched again (2026-11-25)

**`children/2` (INTERPOLATED, `standin/process.esp`)** answers the
printed slot `children_processes`, a list, in the same way
`invocation_stack/2` answers its slot. The basis:

- the slot and `create_core/3`'s `:add_child(Self_process, Process)`
  (TM-100 Fig. 3.1, PDF p8; page image re-read 2026-11-25);
- the held source kappa2 `utility/fmp/FMP.ESP`:621-625
  (`:self(#process,SelfProcess), :children(SelfProcess,
  ChildrenProcessList), ( :empty(ChildrenProcessList),!, ...`: a list
  object) and `KFILMP.ESP`:202-203;
- the held compiled callers `pimos_scsi_front_end` local
  `exterminate_child/0` (@50e-51e: `self/2`, `children/2`,
  `get_contents/2`, then a loop sending `exterminate/1` to each) and
  pimmcsp `remote_device_manager exit/1` (@8b-97, the same).

That it answers the slot's list object is OURS. `add_child/2` is still
not stood in, so the list stays empty unless a test fills it.

Effect, row by row (MEASURED 2026-11-25):

- Six packages: identical.
- In both FEP censuses, one row moves: `pimos_scsi_front_end exit/1`
  goes from simpos to success (plain 809 / 165 / 429 to 810 / 165 /
  428; with recipes 832 / 163 / 408 to 833 / 163 / 407). Checked alone,
  it is a census artifact and not progress:
  - the front end's `fep_type` is the template constant 0, which its
    creator `create/6` overwrites (`set_fep_type/2`, @50). So
    `shutdown_scsi/2` (@4e7) takes neither the `pseudo_scsi` nor the
    `pimscsi` clause.
  - the census's process has no children.

Test (`test_espc.py` `test_step3h_children`):
- `children/2` answers the slot's list;
- `exit/1` succeeds with no children;
- with one child in the list, the held loop sends it `exterminate/1`,
  which is not stood in.

Injected into the stand-in from a backup, restored by cp, cmp-checked.
Observed:
- `children/2` answering a new empty list: only `test_step3h_children`
  fails, and `test_kl0.py` passes;
- `children/2` removed: `test_step3h_children` errors, and
  `test_fep_census` and `test_step3f_census_recipes` fail.

**`process:status/3` stays refused (12 recipe rows, every device
creator's `activate/2`).** TM-100 Fig. 3.1 (PDF p7-p10, page images
re-read 2026-11-25) prints one call, `:status(Process, dormant,
on_activate)` in `activate/2`, and no definition. The page says the
code given is "not complete". The held corpus was searched again on
2026-11-25: every member of every archive under `docs/nonlocal`
(`ifs/`, `icot-other/`, the top-level archives), in memory, for
`:status(` with `dormant`, `ready`, `suspended`, `nil` or `dead`, and
for `on_activate`, `entry_of_invoke` and `set_entry_point`. There is no
hit for any of them. The only `:status(` sends are kappa2's and Tour's
own two-argument methods, on other classes. A stand-in would be
invented, and the rows would move on only to the also unprinted
`entry_of_invoke/2`.

### Step 3h: a recipe for `pimos_tcpip_socket` (2026-11-25)

`create_socket/9` (@21-69) takes the calling program from the top of
its process's invocation stack: `:self(#process,P)`,
`:invocation_stack(P,L)`, `:get_first(L,Prog)` (@4d-59). It stores it
as the device's `fep_object`, with the process as `fep_process`. A0
goes to `set_output_stream/2` (@3d-40), A3 to `set_device_id/2`
(@49-4c).

**Which program is on top: the front end (INFERENCE).**
- The device creators are reached from `pimos_scsi_front_end`'s local
  `create_device/4` (@409; `fep_services.md` §6.1), through
  `refute_command/3` (@30b) and the local `loop` (@2bd).
- The front end's `goal/1` runs `loop` in its own process: `tag_catch/9`
  with the atom `loop` (@c5-c9). The supervisor gets a new process and
  `activate/2` (@a4-b9).
- A program's goal runs with the program pushed on its process's stack.
  TM-100 PDF p11: "On invocation of a program, the program is pushed
  onto the invocation stack of the process and the instance predicate
  :goal(Program) is called" (`as_program` `assign/1`, Fig. 3.3).
- Held code also reads the socket's `fep_object` again: `do_accept/3`
  (@419-424) passes it to the accepted socket's `set_socket/5`.

**The recipe** (kl0 `_tcpip_socket`, OURS):
1. push a front end with the printed `assign/1`;
2. run `create_socket/9` with a new stream in A0 and `REQUEST_ID` in A3,
   stopped before `activate/2`, as the other creators are;
3. pop the front end with the printed `resign_core/1`, so the census
   process's stack is left as it was found.

The front end is new/2's instance (OURS): its creator `create/6` is not
run.

Effect, row by row (MEASURED 2026-11-25). The plain census is unchanged
(it uses no recipes). With recipes, 833 / 163 / 407 becomes 836 / 164 /
403, and slot constants go from 96 to 93. Five rows move, each checked
alone on a fresh machine:

- `attention/1`, `bind/4` and `flush/3` succeed. Each puts its reply on
  the output stream, as the timer's do (`attention/1` puts `[16, 0, 3,
  0]`). They were slot constants or `set_string_element` on an unbound
  Id before. These are held reply paths given an OURS request, not a
  running front end.
- `abort_loop/1` fails: `try_to_see/2` (@30e) on the empty input
  stream fails, as stood in.
- `loop_main/1` waits in `see/2` (`would suspend`), as the other devices'
  do.

`abort_getb/3` and `abort_accept/3` still stop at `set_string_element`.
Their reply `{Id, X}` has an unbound X, which the census does not give.
`create_socket/9` itself (a class row) still stops at
`process:status/3`.

Test (`test_espc.py` `test_step3h_tcpip_recipe`):
- the socket's `fep_object` is a front end, its `fep_process` the census
  process, its device id 16 and its output stream a stream;
- the stack is empty again after the recipe;
- `attention/1` puts `[16, 0, 3, 0]`.

`test_step3f_census_recipes` pins the totals, the 93 slot constants, and
the 18 `would suspend` rows.

Injected from a backup, restored by cp, cmp-checked. Observed:
- No push: `test_step3h_tcpip_recipe` errors and
  `test_step3f_census_recipes` fails.
- No pop: only `test_step3h_tcpip_recipe` fails. No census row depends
  on the stack being emptied.

### Step 3i: the census made order-independent (2026-11-25)

Step 3h left `pimfep_message_log dump_log/1` and `/2` as "a census
order effect". The shared state is the machine's **class slots**. Until
step 3i every census row ran on one `Machine`, so a class slot written by
one row was read by every later row. The old code was run on a fresh
machine, writer row then reader row (MEASURED 2026-11-25):

- `set_log_table/2`, called with the census's unbound argument, sets
  `log_table` to that variable. `dump_log/1` and `/2` then stop at
  `vector_element on _G`. Alone, `log_table` is its template constant
  `none`.
- `log/2` makes the table, and `set_position/2` sets `position` to an
  unbound variable. `initialize/2` then stops at `index on _G`.
- `assign/1` rows push their program on the one census process, which
  is kept in `process`'s class slot `current`. Later `resign/1` and
  `resign_core/1` rows pop it and succeed. Alone, the stack is empty and
  they fail.

**The change (OURS).** `kl0.census_of` drops the class slots before
every row. Class objects then take their initial values again on first
access (TM-388 p.49), and each row gets a new census process. A row's
outcome is what it is alone on a fresh machine. The one-row body is now
`census_row/6`.

**Checked.** Every row of both FEP censuses was run alone on its own new
`fep_machine()`: 1,420 plain rows and 1,420 recipe rows. Each agrees with
the census (0 differences; the script is not kept).

**Effect, row by row (MEASURED 2026-11-25).**

- Six packages: identical, row by row (311 / 12 / 206 / 1).
- Plain FEP: 810 / 165 / 428 becomes **757 / 219 / 427** (exception 16,
  step limit 1). 70 rows move, all order effects:
  - 54 `resign/1` and `resign_core/1` rows go from success to failure:
    the row's own process has an empty program stack.
  - `pimos_socket_manager_table` and `pseudo_scsi` `locked/1` fail: no
    earlier `lock/1`.
  - `pimos_tcpip_socket create_socket/9` fails at `get_first/2` (@4d-59):
    its process's invocation stack is empty. Before, an earlier row's
    program was on top and it went on to `status/3`. The recipe pushes a
    front end first (step 3h).
  - `pseudo_scsi shutdown/1` goes from success to refused (built-in
    `class_object` of the integer 1900544). `initialize/2` and
    `pseudo_scsi_handler send_to_PE/2` change their detail.
  - `pimos_remote_login_replier` `io/4`, `io/5` and `do_io/6` go from
    failure to refused, at `class_object/2` (no primary in the held
    classes; the stand-in `as_program` is an ancestor).
  - `pimfep_message_log`: `initialize/2`, `dump_log/2`, `sorted_log/2`
    and `sorted_log_string/2` succeed, and `dump_log/1`, `sorted_log/1`
    and `sorted_log_string/1` stop at `pmacs_window:putl/2` (not stood
    in). The four successes are paths on an empty log (`log_table` is
    `none`); run after `initialize/2` the sorted ones reach
    `sorted_sequence:create/2`. Not progress.
- With recipes: 836 / 164 / 403 becomes **782 / 220 / 401**, the same
  order effects (55 resign rows; `io/4` was already refused). Slot
  constants go from 93 to 94: `pseudo_scsi_handler send_to_PE/2` used to
  meet an earlier row's unbound value.

None of the drop is lost progress. The successes removed were each
produced by a row that ran earlier.

Test (`test_espc.py` `test_step3i_census_order`): the census run
backwards (classes and each class's methods reversed) equals the forward
one row for row, plain and with recipes; and `dump_log/1` reaches
`pmacs_window:putl/2`. `test_fep_census` and
`test_step3f_census_recipes` are re-pinned.

Injected from a backup (the reset line removed), restored by cp,
cmp-checked. Observed: `test_step3i_census_order`, `test_fep_census` and
`test_step3f_census_recipes` fail; `test_kl0.py` passes.

### Step 3i: the boot process (2026-11-25)

The first step on the boot route (`../docs/simpos/boot_route.md`, B2).
TM-100 p6 and p13 and TR-056 p21 say SIMPOS starts in one process, the
boot process, which runs a boot program (`as_boot_program`) and whose
class overrides `:create` and `:activate`. The held class
`pimmcsp##pseudo_pe_process` (a `process` subclass) names it: its
`release/1` (@177-189) sends `:get_instance(#boot_process, B)` and
then `:request(B, release, Self)`.

**Stand-ins.**
- `standin/boot_process.esp` (INTERPOLATED): `nature process`, a class
  slot `instance`, `get_instance/2` (the running process, if it is the
  boot process) and `boot/2` (make it once, status `active`). The
  selector `boot/2` is OURS.
- `standin/as_boot_program.esp` (INTERPOLATED, TM-100 p13): `nature
  as_program`, no methods of its own.
- `standin/process.esp` `self/2`: the census's and the tests' first
  process is now made by `boot/2`, so it is the boot process.
- `kl0.py`: `boot_process`'s own `create/2`, `create/3` and
  `activate/2` are refused (`boot_process overrides :create and
  :activate ... the bodies are not printed`). A model keyed on a class
  now also serves its subclasses (`dispatch` walks the inheritance
  order, stopping at an ancestor that defines the method).

**`status/3` has a second held call site.** Step 3h searched source
text and found only TM-100's `:status(Process, dormant, on_activate)`.
The compiled `pseudo_pe_process release/1` sends `:status(Self,
dormant, on_release)` (@17a-17e). `status/3` stays refused: there is
still no definition, and the only held `status/3` methods are on
`pimscsi`'s `pseudo_scsi` and `scsi_communicator`, which are not
processes.

Effect, row by row (MEASURED 2026-11-25): six packages identical; plain
FEP 757 / 219 / 427 and recipes 782 / 220 / 401, unchanged. Nine rows
change detail only, from `simpos##process:X` to `simpos##boot_process:X`
(`exterminate/1`, `throwing_hook/7`, `standard_output/2`, `wait/1`,
`get_name/2`).

Test (`test_espc.py` `test_step3i_boot`): an OURS `boot_probe` (nature
`as_boot_program`) created and invoked with the printed `as_program`
methods sees itself on top of the boot process's stack, the process
`active` and `get_instance/2` answering it; afterwards the stack is
empty; the overrides refuse; a second process from `create/3` is
dormant with the boot process as parent, and its `activate/2` stops at
`status/3`; `pseudo_pe_process release/1` reaches `status/3` with
`[dormant, on_release, ...]`.

Injected from a backup, restored by cp, cmp-checked (`test_kl0.py`
passed in each). Observed:
- `self/2` back to `:new`: `test_step3i_boot` errors,
  `test_printed_process_slots` fails.
- the three override rows removed: only `test_step3i_boot` fails.
- the inheritance walk disabled: `test_step3f_census_recipes`,
  `test_step3g_stream_see` and `test_stream_runs` fail (the `suspend/2`
  model no longer reaches the boot process); `test_step3i_boot` passes.

### Step 3i: pmi 3b, 6c, c8 and blt 00, e0 (2026-11-25)

Five rows, each KNOWN-PLAINTEXT on held source (`kl0_opcodes.tsv` has
the cells; `test_kl0.py` `Step3iRows` runs each beside its source):

- **pmi 3b `get_val_var_list` A, H, T**: as 2b, but the car is unified
  with X_H before X_T := cdr. Witness: kappa2 `utility/tool/LOADER.ESP`
  :118-126 `append/3` (kappa_loader local @90), clauses 2 and 3.
- **pmi 6c `execute_local_switch`**: a last call to a local predicate
  whose first instruction is a switch, with the switch's four targets
  carried in two words after the call, relative to cell + 3. The
  dispatch follows the entry switch's rule. Witnesses: `append/3`'s two
  recursive calls (a c9 entry), RDMSOPE.ESP:285-291
  `get_BFS_list_only/2` @6cd (a c6 entry), BCMGETREC.ESP:124-160 @54,
  @5d (c8 entries). MEASURED over the held corpus: 1,556 uses; 1,133
  enter a c9, c6 00 00 00 or c8 with R 0 and the same targets as the
  entry, and are run. 423 refuse: 183 whose const target is one cell
  before their c9's (what that cell does for a constant is not
  settled), and 240 with another entry (c7, ...). (Superseded below by
  the c9 fix: 168 of the 183 are now run, 15 still refuse.)
- **pmi c8 `switch_on_vector_else`**: unbound -> cell + 2 + W, a vector
  -> cell + 2, anything else -> cell + 3 + s16. Witness:
  HLCSESITTK.ESP:408-424 `optimum_set_left_set/7` @234 (clause 1
  `@anb`, clause 2 `_`); also BCMGETREC.ESP. That a list takes the else
  target is an INFERENCE, from the 57 held 6c calls into a c8: each
  carries c8's else target as its list target.
- **blt 00 `atom` X** and **blt e0 `if_atom`**, the plain and
  test-and-branch forms (as 01 and e1). Witnesses: g_window.esp:146-149
  @709, bar2_h.esp:135 @574 (X = 2), as_pred.esp:419 and :421-422.
  `[]` counts as an atom: INFERENCE.

The step 3h leads are settled: pmi 6c on `append/3` as predicted, blt e0
on as_pred.esp (not g_window.esp:148, which is blt 00), and pmi c8 on a
held kappa2 source (step 3h had looked only in paragraph).

Effect, row by row (MEASURED 2026-11-25, recomputed after each row):

- Six packages: 311 / 12 / 206 / 1 becomes **317 / 12 / 200 / 1**. The
  five 6c rows (mpsicsp `csp_csbreak_address_table`, `kl1_tag`) enter
  another switch and still refuse, now as `operand`. Of the 8 c8 rows, 6 succeed (`csp_user_command`
  `create/5` and `set_command_name/2`, `rasm_one_word/3`,
  `graphics_item` `set_item/2` and `get_item/2`). Each meets the c8 only
  with the census's unbound argument (traced), which takes the try chain
  and is bound by the first clause: unbound probing, not progress.
- Plain FEP: 757 / 219 / 427 becomes **763 / 221 / 419**:
  - the five `pseudo_scsi` rows at 6c @13d go on into local `command/2`
    (a c6 entry). `command/2` and `command_with_hook/2` succeed: the
    unbound argument takes clause 1, `command([], _)` (@305-307). Not
    progress. `send_data/4`, `receive_data/4` and `receive_command/3`
    stop at `as_resource assigned/1`, which is not printed;
  - `cmt` and `scsi` `transfer/6` fail at `scsi_communicator
    include_item_1/3` @261-275: the unbound item is neither an integer
    (e1) nor an atom (e0). Not progress;
  - the four `expand/7` macro rows succeed on the unbound argument (c8's
    try chain, the first clause's get_constant). Not progress.
- With recipes: 782 / 220 / 401 becomes **788 / 222 / 393**, the same
  rows.

None of the successes is progress. The rows matter as opcodes no longer
in the way: `assigned/1` is the new real stop.

**blt 1a `new_stack_vector` ^V, N** (step 3h: "the initial elements are
not settled"), reattempted with a fresh search of held source. kappa2
`user_if/pb/mcd.esp`:112-116 `make_term/5` builds each condition with
`new_stack_vector(Cond,3)` and then `vector_element(Cond,0,=)` and the
like. Compiled (`pb_siki_make_cond` @bc-c9), each `vector_element` is a
`blt 20` read followed by a `get` that unifies the element with the
constant. With any bound initial element the predicate could never
succeed, so each element is a fresh unbound variable (INFERENCE from held
source). V != N: `KP_BFMOM.ESP`:181-185 `statistics/3` @93 `1a 02 00
00` (size 21 in A0, the vector to A2). Plain FEP becomes **768 / 221 /
414**, with recipes **793 / 222 / 388**: `melt_arguments/2` (3 classes)
and `melt_method/3` (2) succeed because `valid_size` is its template
slot constant 0 and the melted vector is `{}` (a census artifact, not
progress); `scsi_communicator melt_method/3` stops at `get_content/2`,
not in the class. Six packages unchanged.

**Reattempted, still blocked:**
- blt 0d `object/3`: a fresh search of kappa2, paragraph and the pimos
  sources finds 94 `object(...)` calls; every three-argument one has
  both outputs `_`. Nothing settles what they receive.
- blt a8: all 9 held uses are in pimscsi (`scsi_device_bus_management`
  check_TMSG_list/9 and free_HMCB/2, `scsi_device_interrupt_management`
  polling/1 and /3, `scsi_dummy_handler` reset_interrupt/2), whose
  source is not held. None in paragraph, kappa or fts. Stays refused.

**blt 05 `heap_vector` V, ^N (DONE, reattempted):** 428 held uses, 357
of them in packages with held source. kappa2 `kernel/flm/KPEXTENT.ESP`
:109-112 `check_last/1` @1d4 `05 00 00 00` and :118-120 `get_address/3`
@19c `05 01 02 00` (`heap_vector(Pool, L), vector_element(Pool, L-1,
end_of_extent)`: Pool in A1, L to A2, then `46 02 01 02` and `20 01 02
01`). It is the heap counterpart of blt 06 `stack_vector`: a heap vector
answers its length, anything else fails. Only a zero third byte (all
428). Census: six packages and both FEP censuses unchanged. Test
`test_heap_vector`; injection, observed: the heap check dropped (any
vector answers): only `test_heap_vector` fails; `test_espc` passes.

Injected into kl0.py from a backup, restored by cp, cmp-checked; the
observed failure sets are in `test_kl0.py`'s header (seven injections;
commit a5b10266's message says eight, which was a miscount).

**A fault in pmi c9, fixed: its first target is `[]` only.** The 183
refused 6c calls pointed at it. In 168 of them the call's [] target is
a `26 00 00 00` get_nil A0, and the c9's target is the cell after it:
the c9 skips the check. MEASURED: 520 of the 2,172 held c9s have a
`d2` (cut_proceed) as their first target. Until step 3i
`op_switch_on_list` sent every atomic value there, so a non-nil atom
succeeded where the source fails. Witness: fts##post_cts local
`post_cts_list/1` @5b (utter `source/FTS/cts_post.esp`:18-21
`post_cts_list([]):- !; post_cts_list([Tree|TRest]):- ...`), whose
first target is @66 `d2`, past the clause's get_nil @65. TM-444's
labels for the instruction, `jump_on_non_list Ai,Lnil,Lels,Lvar`, say
the same. Now `[]` takes the first target and any other constant the
"anything else" target. The 168 6c calls whose [] target is that
get_nil run (for `[]` the same path); 15 whose target is another switch
still refuse.

Effect (MEASURED 2026-11-25): six packages unchanged. Plain FEP 768 /
221 / 414 becomes **767 / 221 / 415**, with recipes 793 / 222 / 388
becomes **792 / 222 / 389**. `scsi shutdown/1` no longer succeeds:
`scsi_low_if` local `check_status/3` @115 had sent the atom
`handler_dead` to its [] target (@121 `d2`). It now takes @125 and
raises (`scsi_error raise/5`, not held). That success was the fault.

Test `test_switch_on_list_nil`: `post_cts_list/1` succeeds on `[]` and
an unbound argument, and fails on `foo`, 5 and a string. Injections,
observed: c9 sending any atomic value to its first target again:
`test_switch_on_list_nil`, `test_fep_census` and
`test_step3f_census_recipes` fail. The 6c targets-differ guard removed:
only `test_other_entries_refused` errors; no census row changes. c8's
high-half guard removed: only `test_switch_on_vector_else` fails. The
e0 second-byte and 1a third-byte guards were not injected; no held use
reaches either.

<!-- end verbatim -->
