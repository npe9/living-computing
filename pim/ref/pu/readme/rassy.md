# `ref/pu/`: The rassy-decoding step

Part of `ref/pu/`; the index and the current state per topic are in
[`../README.md`](../README.md). Moved verbatim from the old `ref/pu/README.md`
(base 80154f73) on 2026-11-30; dated sections are history, newest last.

<!-- verbatim: ref/pu/README.md@80154f73 lines 1665-1755 -->
## The rassy-decoding step (2026-11-28)

Owner decision 2026-11-28: one rassy-decoding step, then U4. The seven
open fields of "U3d, fourth step" were decoded by running the held
decoder itself: `pimmutil##rassy` (KL0, v1.3), executed under
`psi/kl0.py` through `docs/simpos/subsystems/tools/ptf_stubrun.py`.
Each field was put to rassy over every select value and both WRBF
settings, and over every image-2 word that uses it (`basic_mode/4`,
`jmpf/9`). The runner is scratch work (OURS: a hex printer stands in for
`convert_to_hex_atom/2`, and shift_left is taken on the unsigned 32-bit
word where kl0 refuses past 2^31); no image word is printed here.

| field | reading | label | rule (`pu.RULES`) | injection: observed |
|---|---|---|---|---|
| SC2F c (`2039` "R0c"), and 8-b | An immediate built from nibbles and rotated right by 8k: 8 (EM1&f, k = EM1>>4), 9 (EM2&f, EM2>>4), a ((EM2&f)<<4 \| EM1&f, EM1>>4), b ((EM2&f)<<4 \| EM3, EM2>>4), c ((EM1&f)<<8 \| (EM2&f)<<4 \| EM3, EM1>>4) | assembly HELD-SOURCE (rassy prints v >> 8k); rotate INFERENCE (PSI-II's byte-rotated constants, DOCUMENTED), corroborated four ways below | `sc2_imm` = 'rassy' | `sc2_imm_6bit`: every program moves |
| SC1F 5 with WRBF set (`33a4`, W05) | The EM1 immediate, as with WRBF clear: rassy's sc1f table is the same for selects 0-7 and c-f under either WRBF; WRBF changes only 8-b and 10-1f | HELD-SOURCE | `s1_imm_wrbf` | `s1_imm_wrbf_off`: twovar STOP 11 at `33a4` (read of R05, never set) |
| CNDF e / f (`0ae2`) | rassy: `cond tag(opd = EM1 & 1c) / (4 - (EM1 & 3))`. Read as a compare of the tag's top bits: (tag & 3f) >> (2 + k) == EM1 >> (2 + k), k = EM1 & 3, EM1 bit 5 included | form HELD-SOURCE; bit 5 INFERENCE (0ae2/0ae4/0ae6, 1810/1814 read sensibly only so); discriminated only through `declare_msr_release`'s projection (OURS) | `cndf_ef_upper` = 'em1' | `cndf_ef_off`: STOP 11 at `0ae2`; `cndf_ef_rassy_literal` (EM1 & 1c): FAIL 11, Y := {EUNDFo, 0} |
| ALU 13 (`33af`) | rassy's `shift_left_rotate`: a 32-bit rotate left | name HELD-SOURCE; rotate INFERENCE (33a1-33b5 turn each size code into (10 : 3) .. (10 : d), f3p .. f256p) | `alu_rotate` | `alu_rotate_off`: STOP 11 at `33af` |
| CCF 1b (`203a`) | rassy names CCF 18-1b `unify_write(marN, mdrN)` (the full CCF table: 0 nop .. 1f exec_misc_write). Its rule on the cell's old contents is not given. Of the 20 CCF 1b words only 6 decode under `basic_mode` (the rest are another mode) | name HELD-SOURCE; semantics UNDECIDED. 2026-12-30 (MC-OPEN-1): TR-709 Table 1 (PDF p. 24) prints unify_write (18) as a write plus an unconditional trail-buffer push, no compare; 203a-203d read as plain writes of MDR2 at MAR2 (INFERENCE, word-scoped, `u3_goals.ECR_FILL`), the push not modelled | none | the ECR probe runs 2038 to its return; `crr_proceed_short` 219f -> 2278 (`ref/pu/readme/f4.md` "F4, the gap rows MC-F4 / MC-OPEN" section 2) |
| JMPF 1 at `1da3` | rassy's jmpf/9 arm 1 prints `base(goto(jr), 1D80)` (70 words so; 35 `load_jr`, 29 `base(goto(N), jr)`), and `1da2`'s DSTF e with EM1 10 writes `jr` (rassy names DSTF e/f by EM1: special registers) | the low bits' source JR: HELD-SOURCE. How base and JR combine: UNDECIDED (the probes give JR = 7ffff8 and 320, so "base \| JR, JR < 16" does not hold); not modelled | none | `prio_loop_carry` / `_borrow`: STOP at `1da3` as before |
| CNDF 1 (`1d94`) | rassy: `cond carry` | name HELD-SOURCE; value UNDECIDED (on the Am29332, carry after a subtract is no-borrow, a >= b; here it only swaps a multiply's factors) | none (`cnd1_carry` None) | prio STOP `1d94` as before |
| cell 33 (slice stop) | An artifact of the 6-bit SC2F 9 reading: `4d00`'s #50 is 2 ror 24 = 200, so R04 := 201 (the boot goal's cell 12 is {COD, 202} likewise) | follows from SC2F (above) | `SLICE_R04` = 201 | `slice_short` stops at cell 201 |

SC2F's rotate, four corroborations: (a) the old INFERENCE "(10 : N) at
1a0 + N" is a0 ror 8 = a0000000 = (10 : 0), the CSP's
`area_address(10, 0)`, so parameter cells now sit at a0000000 + N
(`pu.param_base()`); (b) `2085`'s EM1 31 is 100, and 58 calls x 100 =
bets + bits + wets + wits (1200 + 800 + 1000 + 1000); (c) `20a6`'s EM1 11
is 1000000, PIMM.PARAM's wtcsu; (d) 33a1-33b5's immediates rotated left
by 29 give (10 : 3) .. (10 : d). Census (image 2): the top digit is
non-zero in 105 of 718 SC2F 8 words, 39 of 211 SC2F 9, 39 of 84 SC2F a,
370 of 704 SC2F b, 15 of 72 SC2F c.

New stand-ins and declared differences, each with an injection:
- `pu.FLAG_CONDS[22]` trcmd (rassy position 34, HELD-SOURCE name), a
  hardware flag, OURS false (as csbrk); formed at `4cf8`, on the
  PMPF-set arm of the slow path only (no pinned run reaches it).
- `u3_goals.CRR_SHORT`: crr := 17 after the boot (OURS, the old value; a
  residual R15), for `slice_short` and `crr_proceed_short`.
- `u3_goals.RCNT` / `RCNT_SHORT`: (10 : 16) is rcnt (the CSP's
  `csp_system_address_table`, HELD-SOURCE), which the PMPF-set boot reads
  for crr (`20a1`-`20a3`). PIMM.PARAM gives no value, so the PMPF-set run
  sets it to 17 (OURS).
- `declare_msr_release` (OURS projection; `msr_release_undeclared`: FAIL
  11): waking a goal that waited on several variables puts its ring
  records back on f4p and writes {UNDF, 0} into the other variables.
- `declare_col_free` (OURS projection; `col_free_undeclared`: FAIL 14):
  a guard that dereferences through a single REFo frees the cell onto R19.

Observed (pins in `u3_goals.py`):
- append2 41/41, APPEND16 16/16, suspend 22/23, stream 64/68: unchanged.
  Boot words: 2065 817 (was 610), 2070 15222 (was 3216). The boot's
  residual reads (10 : 4a) ihp where it read 1ea.
- Under the held quota (crr 1000000, from `20a6`'s immediate) execute and
  proceed never run out: `slice` 33/33 (16 picks), `crr_proceed` 26/26 (12
  picks), no stop. The run-out paths are kept as `slice_short` and
  `crr_proceed_short`, with crr 17 (CRR_SHORT, OURS):
  - `slice_short` 16/33, the slow path compared (31 words, as before),
    stop cell 201 (was 33);
  - `crr_proceed_short` 16/26, the old stop: `219f` on cell 10.
  - (2027-01-01: both carried to the end, 33/33 and 26/26: `f4.md` "F4,
    the gap rows MC-F4 / MC-RUN / MC-OPEN, second pass", section 1.)
- Not pinned, entered at 2003 with rcnt 17 (the Pseudo-Multi-PSI arm,
  deferred by the owner): `slice` takes `4cf6`'s PMPF branch to `4cf8`
  (trcmd), 32 words, the same stop cell 201; `crr_proceed`'s run-out arm
  reads (10 : 16) rcnt and stops at `2269`, ALU operation `em2_01`
  (not decoded). (2027-01-01: 2269 is ALF 2 EM2 1, byte_operation
  '/16', decided since; with 2278 read as F4 reads it this run passes
  2269 and stops at the run-out's heap writes, `f4.md` second pass,
  section 2.)
- `twovar` 18/18, 3 picks, no stop (was 11/18 at `0ae2`).
- `prio` 2/15, still `1d94`.
- The PMPF-set append2 run (rcnt 17): 41/41, 8 arm words (20a5 -> 20a8).
- `u2_append` 15/16 and `check_pu` PASS: unchanged.
- The probe `cndf_f_false` now gives the adopted reading's run (0ae2 is
  false under it), so it is no longer caught; `cndf_f_true` FAILs 11.

Injections marked SUPERSEDED (kept; each runner's `SUPERSEDED` dict, which
`tools/inject_rediff.sh` prints as SUPERSEDED rather than LOST):

| injection | what it turned off | now covered by |
|---|---|---|
| `wide_em1_raise`, `wide_em1_16`, `wide_mcf_off`, `wide_cndf7_off` (u3_goals) | the old 10-bit SC2F b reading's EM1 cases | `sc2_imm_6bit` (`RULES['sc2_imm']`) |
| `sc2_a_opd` (u3_goals) | the old SC2F a immediate EM2 << 4 \| EM1 | `sc2_imm_6bit` |
| `wide_em1em2` (u2_append) | the old SC2F b EM1:EM2 reading | `sc2_imm_6bit` |
| `wrbf_low_w` (u3_goals) | the R reading of SC1F 6 with WRBF set | `s1_imm_wrbf_off` (`RULES['s1_imm_wrbf']`) |
| `cndf_f_false` (u3_goals, a probe) | CNDF f forced false | the adopted reading gives the same run at `0ae2`; `cndf_ef_off`, `cndf_ef_rassy_literal` bite |

`csbrk_set` and `gset_219c_off` are caught again through the `_short`
runs.

For U4: the open fields left are CCF 1b's rule (cell 10, the ECR
set-up, and `crr_proceed_short`'s stop), the `1da3` base/JR combination
and CNDF 1 (prio), and `em2_01` (PMPF-set only). None of them is on
twovar's path, the suspend/stream paths, or the held-quota runs.

<!-- end verbatim -->
