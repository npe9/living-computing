# `ref/pu/`: the boot-assumption register

Every OURS value on a boot path has a row here (docs/pu_fast_plan.md,
"Boot milestones and the boot-assumption register", owner 2026-12-08).
Each row gives:
- the value;
- its first consumer (address / instruction);
- the invariants it must satisfy;
- the candidate original producer;
- the injection that shows what depends on it.

Rows are appended, never rewritten. A row is closed by a later row that
names the held producer.

| value | first consumer | invariants | candidate original producer | injection | added by |
|---|---|---|---|---|---|
| the counted run's entry `ipl:boot0/0` (cell 7833), in place of stadr's `ipl:boot/0` (e0001e81) | f4_count.py instruction 0 (boot0's first cell) | the PU state is u3e's CSP-built start and START, whole; the bench goal's cells are dropped; A0-A15 := {INT, 0} | stadr -> cell 200 execute_first_predicate (not held); boot/0's shoen executes boot0 | `f4_count.py --boot` runs stadr's own entry (27 matched, stop create_shoen): the two entries' results are reported apart | F4 second milestone, 2026-12-08 (decision 9) |
| peno, (10 : 0) := {INT, 0} (a0000000), PE 0's number | boot0 instruction 83, enqueue_goal_to_processor: 4c6f reads it (MAR1 := (0a + N) << 28) | an integer; equal to the N the boot goal names for this PE (0); the only PE (single-PE run) | the held CSP initialize writes it (psi/csp_after_start.pe0_param_words, INIT_PENO; its check_init proves the held run writes it); u3e's start, which this route carries, lacks it, so the value is HELD and its placement here OURS | `f4_count.py --inject peno_unlaid`: pimf STOP at 83 (peno STALE) | F4 second milestone, 2026-12-08 |
