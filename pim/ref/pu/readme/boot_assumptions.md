# The boot-assumption register (owner, 2026-12-08)

Every OURS value on a boot path has one row here (`docs/pu_fast_plan.md`
"Boot milestones and the boot-assumption register"). B3, the historically
faithful boot, is reached when no row is left on its path. A row names the
value, where it is laid, its first consumer, the invariants it must
satisfy, the candidate original producer, and the injection that shows
what depends on it. Values are copied from the sources named; none is
invented here. The rows are the ones found on the ipl / F4 paths
(u3_goals, u3e_ipl, u3e_packet, f4_count, u3e_blttbl) as of 2026-12-08,
not yet a census of every bench. Not rowed yet: u3_goals.py's own list
"What is still OURS" (the PMPF entry 2001 vs 2003, START_CELL, W1c
STALE, the GSEB encoding) and the U3 scheduler benches' RCNT /
CRR_SHORT, which are off these paths.

Candidate producers, none held (`docs/pu_acquisition_targets.md`):
- `pmpsi:pimm_patch.com`, the patch line of the held `boot.init`. It is a
  CSP command file. Its `change` command writes memory at Area:Offset,
  registers and WCS words, so it CAN lay every row below but the entry
  (`readme/u3e.md` "decision 8", part 3).
- the real machine's INIT / CLEAR `.mbn`, "(Don't care on Pseudo)" in the
  held CSP defaults;
- `pmpsi:kl1kp.kbn` (impl_file1) and `pmpsi:kl1pat.com` (the CSP's default
  patch_file). A `.kbn` loads into the code area (load_kl1_patch/5).

Columns: Value | Laid by (source) | Path | First consumer | Invariants | Candidate producer | Injection.
Append new rows at the end. Keep one line per row and nothing after the table.

| Value | Laid by (source) | Path | First consumer | Invariants | Candidate producer | Injection |
|---|---|---|---|---|---|---|
| entry `ipl:boot0/0` (cell 7833), A0-A15 {INT, 0}, the bench goal removed | `f4_count.BOOT0_ENTRY` | F4 counted run (B2) | pc := boot0's code, the first S-stage set-up after START | the held stadr names `ipl:boot/0` (e0001e81), whose body makes a shoen running boot0 | cell 200 (execute_first_predicate, decode 379, entry 2032 reads stadr): its code not held | `f4_count.py --boot` (stadr's boot/0: stops at instruction 4, predicate_to_code, `F4_BOOT_PINNED`) |
| cell 202 := {23, 71000000} (KL1-B HALT, decode 371); halt's MDR1 {0, 0} | `u3_goals.PROBE_CELL_202`, `PROBE_HALT_MDR1` | u3e old boot, PROBE 202 only (not matched) | the idle goal's dispatch to pc 202 -> 0ef0; 0ef1 tests MDR1 | tag 23 (KL1-B); the low block 200-20c is formed by the firmware itself (`dcode_sites.py`, 41 sites), its contents not held | the patch `.com` (`change` at area 0) or INIT `.mbn` | u3e_ipl `halt_mdr1_1000`, `halt_mdr1_stale`, `halt_shl_off`, `halt_interrupt`, `halt_pmpf` |
| [b8] wpkbb := a0020000, [b9] wpkbl := a0027fff | `u3_goals.WPKB` | u3e firmware-order boot (START 209f-20c0), u3e_packet probes, F4 | 20aa reads [b8] -> (10 : 18) wpkbwp, (10 : 19) wpkbrp | presence discriminated; the value NOT (no run reads the write buffer); the PARAM area 70-d3 has no line for b8 / b9 | the CSP's initialize / PARAM loader, or the patch `.com` (`change` 0:b8) | u3e_packet `wpkb_unlaid` (6 probes fail) |
| (10 : 9) = [a0000009] := {INT, 0} | `u3e_packet.CELL9_VALUE` | u3e_packet `event_arm_c9` only | the event arm 482f-4833 (4833 {INTo, ..}, 4835 bit 17, 4837 stored back) | bits other than the low half all ones NOT discriminated (ffff returns at 4839); not among the held initialize's 89 words, START's writes, or the CSP's (10 : N) list | the patch `.com` (`change` a:9) or INIT `.mbn` | u3e_packet `cell9_ffff` |
| (10 : 68) := {ATOM, NEW_ATOM0}, (10 : 69) := {INT, 1000000 - NEW_ATOM0} (the atom-supply seed) | `u3e_ipl.ATOM_SUPPLY` | u3e (both orders), u3e_packet probes, F4 (`f4_count` lays it too): in firmware order START 20b4 writes (10 : 68) := {INT, 0} over it, (10 : 69) stays laid, so new_atom takes the empty arm (row 32d2) | new_atom 1e43-1e45 | next atom = pimm.py's NEW_ATOM0, so the atoms agree by construction; count > 1 | the held supply_atom_number (top:go1/4: (512, 15872)), which runs after the first new_atom in held order (`u3e_atom.py` order) | u3e_ipl `atom_next_off`, `atom_next_plus1`, `atom_count_one` |
| 32d2 := {INTo, 00010000} (builtin table, index 2d2 new_atom) | `u3e_blttbl.BLT_OURS` / `apply_blttbl()` | u3e_blttbl probe (`na_run`, `u3e_past_475`); for F4 when it reaches the first new_atom | 4e84-4e85 (read [3200 + opcode], 4e85 the IR), into W1a at 4e8b; fields at 4e91 (bit 24), 4e94-4e95 (23..20), 4e96-4e97 (19..16) | by the entry rule: inputs 0, outputs 1 (bltdir `o`); bits 15..0 not 80 (else the CSP names the goal apply); bit 24, bits 31..25, 15..0 and the tag NOT determined (not read on the path) | none held; the patch `.com` (`change` 0:32d2) | u3e_blttbl `n_out_0`, `n_in_1`, `hook_mrb_on`, `unread_bit16` |
| 3d2 := {COD, 2d2} (D-code table [300 + opcode], new_atom) | `u3e_blttbl.BLT_OURS` / `apply_blttbl()` | as 32d2 | 4eec-4ef4 (a COD word is returned), the record's code cell (rec + c) written at 4e9b | tag COD (else 4ef5's x-indexed read); cell 2d2 must hold the builtin instruction (the CSP reads it as one), NOT laid, so a wake stops loud; the value NOT discriminated | none held; sysinit's two blocks at 200 hold {00, 0} there (PSI-III data) | u3e_blttbl `dcode_not_cod` |
| (10 : 42) := {INT, 800000} (new_vector's size limit, 8 M words) | `u3e_ipl.VECTOR_LIMIT` (via `U3.PARAM_OURS`) | u3e (both orders), F4, u3e_blttbl's probe | 1e7e ([(10 : 42)] - size, CNDF 1; 1e7f takes the exception on limit < size) | at least the largest size made (two vectors of 1024 in the run); the exact number NOT discriminated; no held source names the cell (csp_system_address_table skips 37-44, PIMM.PARAM none) | the CSP's syspara_init/1 (csp_pes initialize/3 @1ec) or the patch `.com` (`change` a:42) | u3e_ipl `nv_limit_off`, `nv_limit_small` |
| [a0] pmp_pes := {INT, 0} | `u3_goals.PARAM_A0` (boot()) | every u3_goals boot: u3e, F4 | 20e7 reads it into W1a (the foster parent's cell 15) | the CSP's table names it pmp_pes; PIMM.PARAM has no line for it; the value NOT discriminated | the CSP's parameter loader (syspara_init/1) or the patch `.com` | none named |
| peno, (10 : 0) = [a0000000] := {INT, 0} (PE 0's number) | `f4_count.peno_words()` = `psi/csp_after_start.pe0_param_words()` (INIT_PENO, the held CSP initialize's word) | F4 counted run (boot0, from instruction 83) | enqueue_goal_to_processor 4c6a-4c6f (MAR1 := (0a + N) << 28, read peno) | an integer equal to the N the boot goal names (0); one PE; the value is the held initialize's (check_init proves the held run writes it), its placement on this route OURS: u3e's start lacks it | the CSP's initialize (held, not run on this route) | f4_count `peno_unlaid` (pimf STOP at 83) |
| cells 210, 211 := {23, bc000100} get_value 0, 1; {23, 60000000} proceed (pimm.py's `$merger_unify`) | `f4_count.code210_words()` (from `asm/pimm_stubs.py`; owner decision 11, 2026-12-09) | F4 counted run (B2) and the segments laid from its start | the dispatch of the merger's vector / out_input goal {COD, 210} (made at boot0 257, 3d6d; on the goal stack at priority ffffffff, not yet dispatched at the run's stop 266) | a2 is the new merger input cell {REFo, {MGHOK, rec}}, a1 the element; the code unifies a1 with a2 (PDSS dc_unify's active unification, the lineage reading); 210 must not overlap cells the firmware forms (200-20c) | none held; kl1kp.kbn's low block or the CSP's code-area load (not found in held sources) | f4_count `code210_unlaid` (NOT yet caught: the goal is not dispatched before the stop) |
