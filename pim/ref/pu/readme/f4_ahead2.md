# F4 ahead, second scout: past the boot record's 202, the FEP's first reply, the D-code unifiers

A scouting page for the F4 line (`readme/f4.md`, `docs/pu_fast_plan.md`),
written 2026-12-10 on master d4239ab7, while F4's fifteenth milestone lays
2d2. It follows `readme/f4_ahead.md` (scout 1), which ended at the dispatch
of the boot record's code {COD, 202}.

**Everything here is a proposal.** No pin, no `pu.py` word set, no
`ref/pimf/`, `f4_count.py`, `f4_arms.py`, `pimm.py` or Bluespec file was
changed. The readings are switched on only inside the opt-in probe
`ref/pu/f4_ahead2.py`, which is not in the suite. Its options are listed in
its docstring. No microword is shown in hex (the repository is public).
Field values are printed by `python3 ref/pu/f4_ahead2.py em1`.

Labels as everywhere in ref/pu: HELD-SOURCE, PRINTED, DERIVED, INFERENCE,
OURS. VPIM is cited by its member path inside the held `vpim.tar.Z`. All
commands run from `pim/`.

## How far, in one paragraph

On ipl:boot/0, past 202 and through the FEP's TEST UNIT READY reply, the
held words run **531 instructions**. They go through the SCSI driver
(scsi_common, scsi, scsi_processor), the FEP module's creation
(scsi_fep_module create3 .. create5) and the firmware's own vector unifier.
Most of the way is held words, but it stands on OURS layers (below). pimm.py
(the order oracle) enters the same eleven predicates in the same order and
then its `$unify_step` stub at the point where the firmware makes its 21d
D-code goal. Past that, the data_out / data_in arms (6410 on) and the first
FEP file request are **not run**.

## The OURS layers past 202

Each route row below names the layers it stands on.

| # | layer | what | label | option |
|---|---|---|---|---|
| L0 | 2d2 | 2d2 := new_atom, continuation an OURS proceed at 213: scout 1's `--lay-2d2` form (decision 18's text is not in this tree) | OURS | always on |
| L1 | 202 | the idle goal's D-code := `execute 0` to itself (VPIM's second clause, below) | OURS form, INFERENCE role | `--cell` |
| L2 | wake | pstr bit 19 and slit_check set by hand when the reply is laid; neither held writer (0366, 21a1) was run from idle | OURS | `--no-wake`, `--no-slit` |
| L3 | reply bytes | two packets, status then message_in (TUR_REPLY) | OURS bytes in a held frame | `--bytes` |
| L4 | packet readings | `u3e_packet.admitted()`'s word-scoped readings for the network receive 46eb (u3e.md "the packet drained") | INFERENCE (u3e_packet's) | always on in `reply` |
| L5 | reply twins | the `reply` preset (table below) | INFERENCE | `--preset reply` |
| L6 | odpf4_other | S_OTHER_ROW's rule at ODPF 4 | INFERENCE | `--preset odpf4_other` |
| L7 | 21d body | the OURS vector-unifier body at 21d | OURS | `--lay 21d` |

## 1. The state at 202: who waits

```
python3 ref/pu/f4_ahead2.py idle            # boot/0: 410 held-only instructions to 202
python3 ref/pu/f4_ahead2.py idle --boot0    # boot0: 148
```

- **R10** is the boot record e0004790: {GOAL, 0}, prio 0, under the dummy
  foster parent e0004780 (u3_goals' BOOTREC; u3e.md "cell 202": the idle
  goal, INFERENCE).
- **R14** is nil. R15 (crr) = 70f8ffe3 on boot/0.
- **29 goals suspended** on boot/0 (26 on boot0), every one on the FEP's
  answer or downstream of it:
  - the TUR command record a0015c00 on (10 : 5c) holds three code-210
    goals in c04-c06 (pimf `scsi.fep_command`'s layout);
  - scsi_common:analyze_scsi_command_result/7 waits on Result;
  - behind it: scsi:check_test_unit_ready/3, scsi_processor:processor_manager/4,
    scsi_fep_module:create3/7, ipl_scsi:wait_file_request0/5,
    ipl:ipl_files/4, ipl_loader:load_files/10, the shoen monitors and
    top:go_pimos/3.
- The network entry of PE 0 (30000004) is empty, as is the receive ring.
- Goal-stack entry cell 0 is printed as left: the dequeue does not clear
  it.

**So past 202 the next event on the real route is the FEP's reply to
boot0's TEST UNIT READY.** That is decision 13's reply, which no held code
makes yet (f4.md ninth milestone §4).

## 2. What 202 can be (L1)

```
python3 ref/pu/f4_ahead2.py loop --cell proceed -n 1   # STOP 21ca after 21 words
python3 ref/pu/f4_ahead2.py loop --cell halt -n 2      # 27 words, the PE halts (u3_goals' PROBE 202)
python3 ref/pu/f4_ahead2.py loop --cell execute -n 4   # 4 words a loop, no write
```

- **proceed** (cell 201's word). The firmware frees the idle record
  (216c-216d: [e0004790] := the R1b list) and empties the priority-0
  entry. It then reads the lower entry's cell through nil: STOP 21ca, a
  read of [nil + 2]. This is the lowest entry's empty arm, which STATE
  lists as not run.
  - So the idle goal's code **cannot end in proceed**. HELD words,
    OBSERVED.
- **HALT** is u3_goals' probe. The console halt request makes the CSP stop
  the PE (u3e.md "the cell 202 probe"). That is a dead end for the route.
- **execute 0, to 202 itself** (`EXEC_SELF`: label = here + 2 + offset, as
  asm/kbndis reads labels) is VPIM's
  `dcode_idle_goal :- true | dcode_idle_goal`
  (`vpim/DOCUMENT/TM-1044.j/s5.tex` "idleゴール", HELD-SOURCE for the
  clause).
  - It runs 4cc0-4cc3 per loop, with no memory write, and keeps the record.
  - With slit_check and a pstr bit set it takes execute's event arm
    4cc5-4d02 (requeue). It then takes the requeue 4c11-4c2e, R04 := 201,
    and the proceed's event arm.
  - With pstr bit 19 set but slit_check clear it never leaves the loop
    (`--no-slit`: 40 loops, W1f 00080000). So **the wake needs
    slit_check**.

**Recommendation (owner decision A, below):** lay 202 as the OURS execute
to itself. Keep HALT as the probe for u3_goals only.

**The wake (L2) is OURS.** The idle loop never polls. The held route that
sets bit 19 runs through crr's run-out:

```
python3 ref/pu/f4_ahead2.py reply --preset reply,odpf4_other --no-wake --crr 3 -n 40
```

- With crr made 3, the run is execute, then the requeue, then proceed
  201's run-out path 217a-217d 219b-219e.
- It STOPs at **219f**, the known crr_proceed_short stop (ECR cell 10, the
  open 203a CCF 1b unify_write).
- With the boot's crr (70f8ffe3) that run-out is about 1.9 x 10^9 loops
  away. So on the machine the idle PE is woken by the `interrupt` condition
  (OURS false everywhere in ref/pu; HALT's 0ef0 tests it), not by the
  run-out: INFERENCE.

Decision B is the wake.

## 3. The FEP's reply on the PE side (L2-L5)

```
python3 ref/pu/f4_ahead2.py reply --preset reply -n 5000 -q            # boot/0: 499 instructions, STOP get_bound_value
python3 ref/pu/f4_ahead2.py subtypes --preset reply                    # each phase 0-7 alone
```

**The phase numbers.** `pimscsi##pseudo_scsi_macro` (`asm/ptfdump.py
pimscsi pseudo_scsi_macro --list`; the CSP's own macro class) lists the
names fep_no, fep_nca (computed), fep_id, pe_no, pe_nca, pe_id, exit,
data_out, data_in, command, status, message_out, message_in, packet_id and
dummy_interrupter. Its clauses give 255, 0, 0, 0, 0, 'EXIT', 0, 1, 2, 3, 6,
7 and 1d.

- Paired **by position** (INFERENCE): data_out 0, data_in 1, command 2,
  status 3, message_out 6, message_in 7, packet_id 1d, fep_no 255. These
  are the SCSI bus phases.
- Corroborated three ways by held words:
  - the firmware's own outgoing packets carry 06 (with c0, the IDENTIFY
    message) and 02 (the CDB);
  - the type table 4800-481f sends type 1d to 6400;
  - the phase table 6408-640f accepts only 1 (6410), 3 (659c) and 7 (65a4).
    Phases 0, 2, 4, 5 and 6 go to 6661 and trap (6c20 -> 6c81), as
    inbound packets of those phases should (`subtypes`).

**The frame** (OBSERVED on the parse, 659c / 65a4 / 42e2):
`[head 00, destination PE 00, type 1d, phase, byte, 00, end 00]`.

- Byte 1 = ff traps at 41f1 (6c20): the destination check. 00 is only
  "not ff".
- 42e2 reads two more bytes and requires the second to be the end mark
  (R0c = 180), so a status or message packet is seven bytes.
- The sixth byte is **not discriminated**: 05 runs the same as 00.

**The route (L1-L5), boot/0:**

| step | held words | what |
|---|---|---|
| execute at 202 | 4cc0-4cc1 4cc5-4cc6 4ccc 4cd1-4d02 4c11-4c2e | the event arm, the idle goal requeued, R04 := 201 |
| proceed 201 | 21d7-21dc, 46eb-4706 | the receive copies both packets (14 bytes) into the ring; bit 19 off, bit 20 on (u3e_packet's readings) |
| | 21dd-21f7, 4820-4848, 481d | the packet event arm, the type dispatch (five-bit, decision 16) |
| status (3) | 6400 6402-6404 640b 659c 42e2 659e 65da 659f-65a3 | the record from (10 : 5c), the status byte stored |
| message_in (7) | 65a4-65aa, 65b0 -> 65c7 ... | the message dispatch 65b0-65bc: 0 COMMAND COMPLETE -> 65c7, 2 / 3 / 4 -> 65ce / 65d0 / 65d2, the rest -> 65e2 |
| | 21f8 22de 2200-2224 | the command's goals resumed (the high-priority exit), the code-210 goals dispatched |
| 210 / 211 x 3 | | decision 11's merger-unify stub binds the three outputs |
| 6 .. 498 | | analyze_scsi_command_result, check_completion_code, check_test_unit_ready, create3 / create4, request_manager, processor_manager, test_unit_ready, scsi_driver / sender / receiver, ipl_pool keyed_set, receive_packet, id_manager, fep_manager, request_device_process, create5 |
| 498 | get_bound_value 3, 0 (scsi_fep_module:create5/4) | A3 a VECT2o held directly at ODPF 4: STOP "row entry UNKNOWN" (L6 below) |

**Discriminated:**
- **Status 02** (CHECK CONDITION) diverges:
  analyze_scsi_command_result1 -> check_condition/6 ->
  analyze_request_sense_command_status/9 -> command_executer. 171
  instructions, a different stop.
- **message_in without status first** diverges too: 96 instructions, a
  get_value stop at 0811.
- **The four-bit rival at 4848** (`--drop=MULTIWAY_JR5_WORDS:4848`):
  type 1d lands on 480d, `call 6c20`, the trap, STOP 6c81 after 2
  instructions.
  - This is the discriminating case decision 16's five-bit reading lacked
    (`off_pk_dispatch5` was not caught by the resource packets).
  - Recorded only. Decision 16 is not to be re-opened.

**Readings proposed** (preset `reply`; each a twin of a reading pu.py
already uses):

| word | EM1 | set | reading | twin of | discriminated |
|---|---|---|---|---|---|
| 4210 | 30 | MCF_30_SR_WORDS | '++ sr' (the byte reader's R01 + 1) | 420c, 41fd-4200 | off: STOP 4210 |
| 6403, 6428, 6445, 6524, 65a9 | 10 | SPECIAL_DST_WORDS | jr := the previous word's ALU result | 4847 | off: STOP at the next goto jr |
| 6404, 6429, 6446, 6526, 65aa | 19 | MULTIWAY_JR_WORDS (four bits) | goto base \| jr | 4848 / 1da3 | the phase (3, 7) and message (0) indexes only; four vs fewer bits **not discriminated** (tables of 8, 4, 4, 4 and 13 entries) |
| 65a6, 65a7 | 0d, 00 | CND1_WORDS | carry (message >= the immediate) | 46f1 | off: STOP 65a6; the value only "message 0" |
| 0e0d | 1d | LONG_EM1_FREE_W_WORDS | select d = W1d | 0e0b, 3452, 3364 | vector_element (on L7's body only) |

**What decision 13 now has, and what it lacks.**
- **Fixed** from the PE side: the type (1d), the phases accepted, the
  destination byte, the end-mark check, and that a status packet then a
  message_in packet completes a command.
- **Not read**: the CSP side that would build such a packet.
  - pseudo_scsi_handler send_to_PE/2 @3a / @43 and
    send_packet_with_conversion/4 @19a are read for their sends only;
  - pseudo_scsi is still refused by kl0 at @565 (f4.md ninth milestone).
- So TUR_REPLY's bytes are OURS until the held CSP builds one.

## 4. The firmware's own D-code unifiers: 21d, and 212 (L6, L7)

```
python3 ref/pu/f4_ahead2.py reply --preset reply,odpf4_other -n 5000 -q          # 503: STOP cell 21d
python3 ref/pu/f4_ahead2.py unify --preset odsf2_direct                           # get_value on two lists / two atoms
python3 ref/pu/f4_ahead2.py dsites                                                # S2 immediates 20d-2bf
python3 ref/pu/f4_ahead2.py oracle                                                # pimm.py's order
```

**L6, get_bound_value on a vector held directly at ODPF 4.**
- The row is taken by S_OTHER_ROW's rule: row 4, 3890 'jump 0cd0', the
  general unify. setup.py applies that rule at ODPF 6 only.
- Run under L6, it takes 38 words and makes a D-code goal.
- INFERENCE.
- Discriminated only against the stop: row 0 (3880) would bind A3 as an
  unbound variable.

**21d, the vector unifier (HELD immediate, VPIM HELD-SOURCE clause).**
- 0810-081e builds {GOAL, 3} with:
  - A0 = {INT, 2}, the size, compared at 081a (081b goes to 081f on
    unequal sizes);
  - A1 = V1, A2 = V2;
  - code {COD, 21d}, from 081d's SC2F c immediate (dsites: `21d: 081d`).
- It enqueues the goal on R14 (080a-080e), and the next proceed dispatches
  21d: **STOP, cell 21d never written**.
- VPIM `vpim/src/interpreter/klb_unify_main.psl.c`, `_Dcode_vect_unifier`,
  gives the same three arguments:
  `uni_v(0,V1,V2) :- true | true. uni_v(N,V1,V2) :- N > 0, N1 := N-1,
  vector_elem(V1,N1,E1), vector_elem(V2,N1,E2) | E1 = E2, uni_v(N1,V1,V2).`
- pimm.py's counterpart is its `$unify_step` stub (asm/pimm_stubs.py).
- **Order oracle** (`oracle`): pimm.py on held boot0 enters the same
  eleven predicates, analyze_scsi_command_result (363) .. create5/4 (888),
  and then **`$unify_step` at 904**. That is the point where the held words
  make the 21d goal. Its next predicates are ipl_scsi:scsi/4 (920),
  initiate_device/3, wait_and_unify_nil/2,
  scsi_fep_general:request_device_io/5, ipl_scsi:wait_file_request0/5,
  wait_file_request/6, scsi_fep_file:request_device_process/4,
  request_device_io/6 and send_message/4 (1088): **the first FEP file
  request**.

**L7, an OURS body for 21d** (`unify_vector_words`, 17 cells 21d-22d).
- The compiler's shape is jis_to_ascii:convert_loop/4's: try_me_else,
  switch_on_non_integer, wait_integer 0 / proceed, then put_integer,
  less_than, subtract, vector_element + mark_element twice, get_value,
  execute, suspend.
- Under L7 the loop runs element 1 (an unbound variable bound) and then
  element 0. Element 0 is 'normal' against 'normal', two atoms held
  directly. get_value 3, 4 STOPs at **0860**:
  - 0802 (JMPF 3) takes row 0840;
  - 0840 is CNDF 7 EM1 31 (name not found);
  - 0841 is CNDF 7 EM1 05 (`alf_equal` in pu.ALF_CONDS, on 0802's
    XR - MDR1);
  - 0860's end? tests a condition the harness does not know.
- At ODSF 2 setup.py also leaves MAR1 STALE for a directly held operand
  (S_MAR1_DIRECT_STALE). The probe's `odsf2_direct` (MAR1 := the value)
  only changes the stop text at 0860, so it is **not** proposed as decided.
  It is needed to see 212 below.

**212, the list unifier: a collision with decision 17 (FINDING).**
- `dsites` finds **212 as 0808's immediate**. 0803-0809 builds {GOAL, 2}
  with A0, A1 the two operands and code {COD, 212}.
- `unify --preset odsf2_direct` runs get_value 3, 4 on two LISTo held
  directly. The held words go 0802 -> 0842-0843 -> 0882 -> 0804-080f,
  write [rec] := {GOAL, 2}, the two lists and {COD, 212}, and enqueue the
  goal. Two lists that differ (car 'normal' against 7) take the same arm,
  so the elements are unified later, by the D-code.
- Without odsf2_direct the run stops at 0804 before the writes. The code
  cell itself is the held immediate either way.
- So 212 is the firmware's **list-list D-code** (lineage: VPIM
  `_Dcode_list_unifier`, `p([X1|Y1],[X2|Y2]) :- true | X1 = Y1, X2 = Y2`,
  two arguments). It is the list case: both operands LISTo. Whether the
  firmware also uses 212 for VPIM's two-argument `dcode_unify_retry`
  (TM-1044 s5) is **NOT decided**.
- **Decision 17 put an OURS proceed at 212** (`f4_count.apply_words`,
  boot_assumptions row "code cell 212"). Once a counted run unifies two
  lists through the general unify, that proceed would **silently drop the
  unification**, not stop.
- Neither run has reached 0803 yet. pimm.py's `$unify_step` (21
  instructions in its first 62,000) covers lists and vectors both.

Other immediates `dsites` lists:
- 210 (017e, 02ac, 2c83, 3d6d: decision 11's cell; 02ac is a W0c select,
  not an immediate);
- 22e (6f37) and 23f (2057, START);
- 258 / 2ba (1a5a / 1b98 / 1ba2): W0c selects, not immediates.
- None of these was run here.

## 5. boot0 at 202 (a consequence of the OURS entry)

```
python3 ref/pu/f4_ahead2.py reply --boot0 --preset reply,odpf4_other -n 5000 -q --census
```

On boot0, the same reply runs only 11 instructions: the three code-210
goals, then back to 202.

- analyze_scsi_command_result's record is resumed onto the priority-0
  entry (a000b800's cell 0 := it), but R14 stays nil, and the idle loop
  never looks at its own entry.
- Every boot0 goal has priority **0**, the idle goal's (the OURS entry
  runs boot0 outside a shoen). On boot/0 the same goals have ffffffff,
  from the shoen's range.
- So this is the **OURS boot0 entry plus the OURS idle form (L1)**, not a
  firmware finding. STATE lists enqueue_goal_with_priority's same / lower
  arms as not run.

The route past 202 is boot/0's (decision C).

## Decode table (every word relied on past 202)

| word(s) | field | reading | label | status |
|---|---|---|---|---|
| 4cc0-4d02, 4c11-4c2e | execute's event arm and requeue | held, already in pu.py | HELD | run (L1, L2) |
| 46eb-4706, 4820-4848 | network receive, packet arm | u3e_packet PACKET_* (admitted) + F4 pk_* | INFERENCE (existing) | run (L4); needs the PACKET_* sets on F4, not only in u3e_packet |
| 4210 | MCF EM1 30 | '++ sr' | INFERENCE | proposed (L5) |
| 6403 / 6428 / 6445 / 6524 / 65a9 | DSTF e EM1 10 | jr := previous ALU | INFERENCE | proposed (L5) |
| 6404 / 6429 / 6446 / 6526 / 65aa | JMPF 1 | goto base \| jr, four bits | INFERENCE | proposed; width not discriminated |
| 65a6, 65a7 | CNDF 1 | carry | INFERENCE | proposed |
| 41f1 / 6c20 / 6c81 | the destination check; the trap | held | HELD | run; CCF 0e set_misc_command not modelled (the trap's body) |
| 659c-65a3, 42e2-42f3, 65c7 .. | status store, end-mark check, COMMAND COMPLETE | held | HELD | run |
| 6410-6526 (data_in) | the transfer arm | partly read (offset byte -> W1d, count byte, [rec + 13] / [rec + 10], copy 644c-644d into rec + 1c..) | | **not run with a real frame** |
| 3890 (get_bound_value row 4, ODPF 4) | S stage | S_OTHER_ROW at ODPF 4 | INFERENCE | proposed (L6) |
| 0810-081e | general unify, vectors | held; 081d immediate 21d | HELD | run |
| 0803-0809 | general unify, lists | held; 0808 immediate 212 | HELD | run under odsf2_direct only |
| 0e0d | select d EM1 1d | W1d | INFERENCE | proposed (L7 only) |
| 0840 / 0842 | CNDF 7 EM1 31 / 33 | **UNKNOWN** | | open (get_value on two atoms / two lists held directly) |
| 0841 | CNDF 7 EM1 05 | alf_equal (named) | name HELD | not modelled at this word |
| ODPF 6 ODSF 2, a direct operand | MAR1 | **not given** (STALE) | | open |

## Decisions for the owner (recommendation first)

**A. Cell 202 (the idle goal's D-code).** The coordinator's question was:
(a) lay 202 OURS, or (b) carry the run into a later CSP packet that writes
it. Recommended: **(a)**, in the form of an OURS `execute 0` to 202 itself,
not PROBE_CELL_202's HALT.
- **No later packet writes 200+.** HELD-SOURCE, held CSP code run on kl0
  (u3e.md "what the CSP sends after idle", psi/csp_after_start.py, 10
  pinned tests):
  - boot.init's `start(pimos, 20c)` arm sends no packet and sits in
    `pe_halt_wait_and_go/2`;
  - the 200 arm throws the goal packet and a read packet BEFORE the start,
    and no code;
  - the real `csp_pe_control start_pimos/2` @f1 has the same shape.
- **The loaders do not lay it either.** u3e.md "cell 202: the held search"
  finds no loader of 200-20c: the CSP's impl / ipl, sysinit, the IPL
  image, PIMM.PARAM. The named files that could (kl1kp.kbn,
  pimm_patch.com) are not held.
- **The only packets after idle are the FEP's replies**, of type 1d,
  section 3. They write the command record and the ring, never code.
- **pimm.py and pimf have no 202 code.** pimm.py ends a run on an empty
  ready queue ('Q', Suspend), and its bench then calls `scsi_poll` ("the
  device's interrupt, as it were"). That is an idle wait for the device,
  which is the role (a) gives 202.
- **HALT** ends the CSP's part (halt_check: 7ff9 = 0 -> stop), so it is
  off the route. **proceed** crashes at 21ca.
- So (a) with execute-self keeps the run on the real route: idle until the
  FEP's TUR reply, then the 531 instructions of section 3-4.
- Evidence:
  - VPIM's idle clause (TM-1044 s5, HELD-SOURCE for the clause);
  - proceed crashes at 21ca, freeing the idle record (HELD, OBSERVED);
  - HALT stops the PE.
- It would be a boot_assumptions row plus injections: `idle_proceed` (STOP
  21ca) and `idle_unlaid` (STOP 202).
- u3_goals' PROBE 202 (HALT) stays as it is.

**B. The wake.** Recommended: read the `interrupt` condition and the
network poll (0353-0366, which sets bit 19) as the wake, and until then set
bit 19 and slit_check at the reply's arrival as an OURS boundary
(INFERENCE).
- The held alternative is crr's run-out. It reaches the open 219f / 203a
  (ECR cell 10) and, at the boot's crr, is about 10^9 loops away.

**C. The route past 202 is boot/0's** (stadr's entry).
- On boot0 the goals sit at the idle goal's priority 0 and stay unrun under
  an execute idle (section 5).
- Alternative: keep boot0 and give its goals a priority above 0 (OURS).

**D. Code cell 21d, the vector unifier.** Recommended: lay it OURS, with
VPIM's clause as the body (`unify_vector_words`'s form, or pimm.py's
`$unify_step` order), as decisions 11, 17 and 18 laid 210, 2f1 and 2d2.
- Evidence: HELD immediate 081d; VPIM `_Dcode_vect_unifier` HELD-SOURCE
  with the same argument order; pimm.py's order meets `$unify_step` at the
  same point.
- Injection `unify_vector_unlaid`: the stop at 21d.

**E. 212: move decision 17's continuation off it.** Recommended: put the
apply continuation at another unused low cell, and lay 212 as the list
unifier (VPIM `_Dcode_list_unifier`), as D lays 21d.
- 213 is decision 18's. The cells named by held immediates are 210, 212,
  21d, 22e and 23f.
- Evidence: HELD immediate 0808; the goal {GOAL, 2} (LIST, LIST) {COD, 212}
  was run under odsf2_direct.
- Today the collision is silent. No run has reached 0803 yet.

**F. The TUR reply's bytes** (decision 13 stays). Recommended: keep the
held CSP as the target. Use the frame of section 3 only as the probe's and
pimf's model of what the CSP must deliver, and pin it once the CSP's
send_to_PE builds one.

## Estimate (measured anchors, uncertain)

Anchors:
- `census_shell/summary.txt` (pimm.py on boot0, 2026-12-08):
  - "Shell>>" at 201,655,693 instructions;
  - the IPL link to supply_atom_number at 193,102,782;
  - 1,717 SCSI commands (SEND 859, RECEIVE 849, TUR 8), 859 FEP requests;
  - raise 73 times from 193,120,962;
  - 35 kinds lacking at the time (many closed since).
- The F4 sweep: 211 GAP / DIFF rows (distinct); 38 on the 201 spread
  starts to "Shell>>".
- This scout mapped about **530 held instructions past idle** (boot/0); the
  counted runs stand at about 1,800.

**To the first file read** (the FEP's first read_open answered, pimm.py's
send_message at 1088): **3 to 4 milestones.**
1. Decisions A-C, the packet readings on F4 (L4, L5), the type-1d status /
   message_in arms in pimf, the reply at the network boundary (F): about 1.
2. Decisions D-E, L6, the 0840 / 0842 conditions and MAR1 at ODSF 2,
   pimf's unify D-codes, the counted compare through create5: about 1.
3. The first SEND / RECEIVE pair: the PE's data_out packets (46be known),
   the data_in arm 6410-6526 with a real frame (offset and count), and the
   FEP answer for read_open: 1 to 2.

**From there to "Shell>>": 4 to 7 more.**
- The link runs about 10^8 pimm.py instructions, mostly kinds pimf already
  has. At F4's about 100k held words a second a counted run that long takes
  hours, so the engine or a segment strategy is about 1.
- The kinds met only after the link (code, module, modname_to_module,
  code_to_predicate, unbound 2ef, set_marked_variable, get_atom 0c-11): 1
  to 2.
- raise and its receive under a child foster parent (73; scout 1 decoded
  both): about 1.
- The sweep's spread rows and the console / getb device traffic: 1 to 3.

**Total: 7 to 11 milestones, uncertain.** That is above F4 fourteenth's 4
to 8, because the device traffic (1,717 commands through packets, each a
reply) was not counted there, and the D-code cells 21d / 212 are new.

## Checks

- quick_checks, `tools/state.py --check` and `tools/gaps.py --check`:
  PASS (run on this branch).
- The full suite was **not** run: two opt-in files and one index line,
  nothing the suite reads.
