# `psi/`: Open items

Part of `psi/`; the index and the current state per topic are in
[`../README.md`](../README.md). Moved verbatim from the old `psi/README.md`
(base 80154f73) on 2026-11-30; dated sections are history, newest last.

<!-- verbatim: psi/README.md@80154f73 lines 7532-7737 -->
## Open

- **espc drops a method named `div` or `mod` silently.** `:div(C,X) :-
  X = 1;` compiles to a class with no `div` predicate, no refusal and no
  failure (`mod` likewise; `quo` compiles). Found 2026-11-25; not
  investigated (the reader presumably takes them as operators). A
  construct must fail loud.
- **espc's other temporary register markings.** `arith()` and the
  comparison keep the record of a variable's own register while the
  other operand is put; `builtin()` does for a temporary only, and
  slotset and `unify` mark unconditionally. Probed 2026-11-25:
  `substring(S, H, T - H, P)`, `O!a := X + O!b` and `X = O!a + X` with
  head arguments compile; no failing shape was found, but none is proven
  absent.
- **The window environment after M7:** the manipulator's ATTRIBUTE (a
  choice window, M9), HARDCOPY (no printer) and SUPERIOR/INFERIOR (no
  window hierarchy); the look of the notify window (none printed; OURS
  now); TM-225's default permission ① wait (the stand-ins default to
  `out`); Pmacs proper (M10: done in part, section "Window M10"; open
  there: Pmacs's other commands, a prompt for C-x b, five EDITOR MENU
  items, papyrus and cal run only through their editor classes, not
  whole; the M9 leftovers, not attempted in M10: a second ATTRIBUTE while a sheet is up and
  editing a choice window's text field). `pmacs_window` getl/2 is not stood in (the
  census's dump_log/1 stops there); M8's shapes beyond lines,
  rectangles and strings, images and markers. Sections "Window M7's rest"
  and "Window M8".
- **espc drops a refused stand-in predicate silently: FIXED 2026-11-25**
  (section "Window M6's rest and M7's save areas"). The related gap, a
  clause body with no head (a comment line ate the head) compiled
  without a complaint: **FIXED 2026-11-25** (section "Window M7: the
  manipulator and keyboard focus", `test_espc_swallowed_head`).
- **espc flattens `(A ; B) ; C` into one `$or$`** (`flat/2` in
  `disjunction/3`; found 2026-11-26 by a compile probe:
  `((Y<1,!,fail ; Y>=1,!,fail) ; R=c)` gives a single local `$or$0/2` of
  three clauses). The held compiler keeps the inner disjunction its own
  `$or$` (paragraph `as_view_select_window read/2`'s rows sit one level
  deeper). A cut is local to its `$or$`, so the difference is
  behavioural: held, `A, !, X` with X failing still tries C; ours does
  not. **FIXED 2026-11-26**, section "Nested disjunctions and the cut
  in a `$or$`". The fix also found a second bug, in kl0: a `$or$` kept
  its caller's cut barrier, so a cut in any disjunction cut the whole
  clause, against TM-388 p.111. Fixed in the same section.
- **A vector stored in a slot keeps its variables** (kl0 `heap_value`
  stores it as it is; the held words refuse a stack vector there, TM-388
  PDF p110, but F6-22 names lists only): a binding undone on backtracking empties the
  stored vector's element. Found in window M4 (`pmacs_request.esp`'s
  head); how the PSI copied a slot's value is not printed. Met again in
  window M10 on a stream (`{data, X}` put by `input_data/2`), worked
  around with a heap vector (injection X1).

- **KL0 opcodes still unnamed.** blt e1 is seen only inside `$or$`
  predicates whose source is not held. The others have witnesses still
  to be found (`kl0.py census` lists them). The state of the FEP
  blockers after step 3g:
  - pmi c6: done in step 3g (with ce, c3, c1, ff and tables cd03/cd04,
    on held source). Still refused, for want of a witness: c6 on an
    integer, string or object; c6 with non-zero second or third bytes
    (5 kappa uses); ce's hi16 target (element 0 neither unbound nor an
    atom); tables cd02, cd05 and cd08 (not paired with source); a table
    after a `ce` and an `e2` (two kappa uses).
  - blt 0d (10): witnessed as `object/3`, but not added (step 3n: added
    as an INFERENCE, a type test with its outputs unbound). kappa2
    `user_if/pb/som.esp:191-194` has `Sheet = Obj!current_sheet,
    object(Sheet,_,_)`, which compiles to `0d 00 01 02` with Sheet in
    A0. What the two outputs receive is not settled.
  - blt 1a (6): witnessed as `new_stack_vector(^V, N)`, but not added.
    kappa2 `HLCANACOM.ESP:552-554` has `stack_vector(Base_attr,Len),
    new_stack_vector(Checked_attr,Len)`, which compiles to `06 00 04`,
    `1a 04 04 00`, `23 04 03`. The initial elements are not settled.
    (Step 3i: DONE, on mcd.esp:112-116; see "Step 3i: pmi 3b, 6c, c8".)
  - blt 6f: witnessed as `list_to_vector`, but not added: its third
    argument is not settled. (Step 3k: DONE, KNOWN-PLAINTEXT on four held
    source clauses; see "Step 3k".)
  - blt 0d, 1a and 6f stay refused after step 3f. Another call site
    does not settle what the outputs receive. Searched without a
    definition: `docs/simpos/required/builtins.tsv` (names and use
    counts), `source_check_2026-11-24_opcodes.tsv`, and the cil
    `cil_kl0.esp` wrapper table (names only).
  - pmi b7 with A != 0: DONE in step 3f (the section above).
  - Revealed by the step 3f recipes:
    - `stream:see/2`, the commonest stop (every device `loop_main/1`).
      No source: TM-100 Fig. 3.6 prints create/put/get only. Step 3g:
      INTERPOLATED from its call sites (with `try_to_see/2` and
      `try_to_get/2`); the 17 rows now wait in it (`would suspend`).
      Next: a request on the input stream, which stops at blt 6f.
      (Step 3k: the timer's requests round-trip; see "Step 3k".)
    - `pimos_window`'s `get_interpreter/2` and the `has_been_reshaped/1`
      callback (`pmacs_window`, not stood in). Step 3g searched again
      and found no body for either:
      - `get_interpreter/2`: USAGE only. Held ESP callers (chal
        `cal_pmacs.esp`:51, txtstrct `ctx_system.esp`:472, kwic-esp
        `src/dtCompiler.esp`:31, cil `src/ms_msm.esp`:497,
        `src/ds_brs.esp`:64, `src/ds_edt.esp`:65) send
        `:command_interpret(I)` to the answer; pimfep's editor reads its
        slot `original_buffer`. Neither the interpreter's class nor
        where the window keeps it is printed.
      - `has_been_reshaped/1`: kappa's after-demons on it
        (`subsystems/notes/ptf.tsv` 1538-1546) imply a SIMPOS primary,
        and 23 held ESP files define their own, a layout of their own
        windows (kwic-esp `src/windows.esp`:51-58, cal-esp
        `cal2.12/scawin.esp`:68; kwic-esp `doc/classSpec.IO2`:2232
        documents kwic's own). What the default primary does is not
        printed. A no-op would be a guess.
      - (Step 3o, recorded: both are stood in since the window
        milestones, `pmacs_window.esp` get_interpreter/2 since M4 and
        has_been_reshaped/1 in `pmacs_window.esp` and
        `standard_io_window.esp` since M7; INTERPOLATED selectors, OURS
        bodies. SIMPOS's own bodies are still not printed.)
    - The census's unbound request arguments: device replies refuse at
      `set_string_element` on an unbound argument (25 rows plain, 45
      with recipes). Step 3g: the recipe census gives requests (OURS
      values in held-code positions) and blt 48 R != A is witnessed; of
      the 45, 21 succeed, 9 remain (receivers with no recipe), and the
      rest stop at named gaps (see "Step 3g: census requests"). The
      plain census still leaves requests unbound (25 rows).
    - blt 36 (editor `get_title/3`'s reply assembly,
      `fep_message_assembler` @122) and put_integer's 16-bit sign
      (`ffff`, editor `get_position/3`, `get_inside_size/3`), revealed
      by step 3g. Step 3k: the sign is taken as sign extension
      (INFERENCE); both editor rows now stop at `put/2` on a slot
      constant. blt 36 is still open.
    - `process:invocation_stack/2`: stood in by step 3g
      (INTERPOLATED). Step 3g held that pushing the front end would
      invent the caller. Step 3h read the front end's `goal/1`: it runs
      `loop` in its own process (`tag_catch/9`, @c5-c9), and the
      creators are reached from that loop. So the caller is the front
      end (INFERENCE), and tcpip now has a recipe that pushes one. The
      front end itself is new/2's instance (OURS).
    - `process:status/3` (11 plain-census creator rows, 12 with
      recipes). It has one printed call, `:status(Process, dormant,
      on_activate)` in `activate/2` (TM-100 Fig. 3.1), and no
      definition. Step 3h searched every held archive again and found
      none. A stand-in would only move the rows to `entry_of_invoke/2`
      (also not printed) and then to the hardware `context`. Not added.
      Step 3j: all three are stood in (INTERPOLATED), with the boot
      process's overrides and an OURS dispatcher ("Step 3j"). The rows
      now stop at the ready queue, which the census's process lacks.
      Open from step 3j: blt 6f (every device request);
      `boot_process:request/3` (`pseudo_pe_process release/1`); the
      PROCESS typo in the printed `create/2` (`create_core/3` is sent to
      an unbound receiver; not corrected). Step 3k: blt 6f and
      `request/3` are done; the PROCESS typo is corrected, labelled,
      with the printed text kept (see "Step 3k").
    - `process:children/2`: stood in by step 3h (INTERPOLATED).
      `add_child/2` is not, so the list is always empty. (Step 3k:
      `add_child/2` and `remove_child/2` are stood in, INTERPOLATED.)
    - Step 3h's leads, not taken:
      - Step 3i settled pmi c8, pmi 6c (with 3b) and blt e0 / 00 (the
        "Step 3i: pmi 3b, 6c, c8" section). What step 3h wrote of them:
      - pmi c8 (4 recipe rows, 8 six-package rows): one word follows.
        In `runtime_monitor` local `set_attr/2` @655 (`c8 00 00 58`,
        word 0x12), cell + 2 + word lands on @669, an `e4`
        try-chain head, and the `ce` follows at cell + 2. A
        `switch_on_term` for vector-or-unbound clauses would fit. Its
        source is not held: no file of the 83 paragraph sources has
        `set_attr(` or a runtime monitor. So it needs another witness.
      - pmi 6c (5 recipe rows, 5 six-package rows): two words follow.
        1,520 uses, all in kappa and utter (none in paragraph). kappa2
        `LOADER.ESP`:118-126 `append/3` (kappa_loader local `append/3`
        @90) is a candidate witness, not yet read cell by cell.
      - blt e0 (151 held uses) and blt 00 (`atom/1`): the branch
        and plain forms of the atom test, by analogy with e1 and 01.
        They need their own witnesses. g_window.esp:148 `atom(N),!` @709
        is a candidate for blt 00.
      - The 6 `not_less_than`-on-unbound pimscsi rows and the 9
        `set_string_element` rows stay as unbound probing.
      - `pimfep_message_log dump_log/1` and `/2` stop at `vector_element`
        on an unbound element only in the census. Alone on a fresh
        machine, `dump_log/1` goes on to `pmacs_window:putl/2` (not
        stood in) and `dump_log/2` succeeds. It is a census order
        effect: an earlier row leaves the class slot `log_table` holding
        a table. (Step 3i: settled; the census drops class slots per
        row.)
      - Left by step 3i: pmi 6c into a c7 or another entry (240 held
        uses; the five six-package rows, mpsicsp
        `csp_csbreak_address_table` csp_mm_reg/3 and
        csp_logical_register/3 and `kl1_tag` integer_to_mnemonic/3,
        mnemonic_to_integer/3 and is_cdesc/2, all enter a c7
        switch_on_constant: @23, @ba, @2ac) and with a [] target that
        is another switch (15); `as_resource assigned/1` (3 pseudo_scsi
        rows), not printed. (Step 3j: stood in, INTERPOLATED; the 5
        rows now take the held `not_assigned` path.)
    - `network_node_name:node_full_name/3` (1 row, `net_spawn_user
      set_default_node/2` @29-34, which stores the answer in the class
      slot `default_spawn_node`). No held or printed source gives the
      form of a full name, so it stays refused.
- **The after-demon order.** It stays a switch until a SIMPOS trace or
  the loader's own code settles it.
- **The class `class`.** Its methods (`new`, `get_slot`, ...) are
  SIMPOS or firmware. They are not held. Only `new/2` (slot
  initialisation included) and `refute/3` are modelled (OURS).
- **The library and the symbolizer** (step 3f). Only `library`
  `assign/1`, `check_info/3` and `get_class_object/3`, and `symbolizer`
  `enter_atom/3`, are modelled (OURS, INTERPOLATED). The run-time
  lookup order is an INFERENCE.
- **The compiler's unwitnessed constructs.** These have no witnessed
  compiled form yet: `not` (`=\=` since 2026-12-01, blt 65,
  psi/readme/mendels_drives.md "MENDELS's phase drives"; `->` since 2026-11-26, section
  "If-then-else"; a bare `(C -> T)` with no `;` still refuses); of `with_macro`, the
  rules with a tail and `==>`. Vectors of one, five, six or n elements
  now have interpreter rows (pmi b1, b5, b6, b7, step 3e), but
  `espc.py` does not emit them yet.
  Each needs a known-plaintext witness, as an opcode does.
- **The package environment's priority rule** (PRG lines 5496-5501) is
  not modelled. No held nature needs it. The step 3f library lookup uses
  only the sender's package first (INFERENCE).
- **The descriptor's word layout and the atom numbering** are not held.
  They are UNKNOWN beyond Fig. A-1.
<!-- end verbatim -->
