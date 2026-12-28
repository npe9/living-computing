# The plan to close the gap with the documented 7030

Written 2026-11-23 at the owner's request ("Make a plan to fix all of
this"), after an assessment of the model against the documented
architecture. This file orders the work and gives each milestone its
sources, its oracle and its exit test. The record of how each piece is
built still goes where it always has: `microarchitecture_plan.md` (§1a
inventory, §1c rewrite), `NEXT.md`, `atlas_oracle.md`, the deck headers
and commit messages. When a milestone here is done it shrinks to a
pointer.

**The order of work is now `completion_plan.md` (2026-12-28).** This file keeps the milestones' detail. The
section below is the state of 2026-11-23: since then the units, recovery levels, VFL LAAR holds, ECC
and the maintenance console were built, and its timing figures predate most of A3-A9.

## Where the model stands (measured, not recalled)

- **Floating point, Vol. 2 PDF 42-101, 9,406 cases**, master `3997745`:
  median residual −0.00 clocks, mean +0.12; 76.8% within 1 clock,
  94.3% within 3. The worst families:
  - `*+`: mean −1.64, down to −28;
  - `D+` / `D+MG`: down to −37 on a few cases;
  - `M+` / `M+MG`: −5 … +7.3 (the EXTERNAL surplus, `atlas_oracle.md`
    item 15).
- **VFL, transmit, branches, Vol. 2 PDF 102-189, 18,249 cases**, master
  `b7187d5` (stretch/ as `3997745`), re-measured 2026-11-23 (`--jobs 6`,
  TSV in the session scratchpad, not committed): median −0.02, mean
  −1.45; 36.6% exact, 48.8% within 1 clock, 61.8% within 3.

  | Pages | n | within 1 | within 3 | median | mean |
  |---|---:|---:|---:|---:|---:|
  | 102-115 I-box, branch, transmit | 167 | 17% | 43% | −4.58 | −18.73 |
  | 116-142 VFL external | 6,290 | 52% | 67% | −0.00 | −0.61 |
  | 143-169 INTERNL / forwarding | 10,188 | 43% | 55% | −0.04 | −2.05 |
  | 170-189 IMMED. | 1,604 | 78% | 90% | −0.00 | +0.97 |

  Where it is off, by cells:
  - **Word-boundary crossover columns** (`*_wbx`, 5,390 cells): 2-10%
    within 3; external median +4.9, internal −9.1. This is A6.
  - **INVERT SIGN blocks** (8,106 cells): 54% within 3 against 68%
    elsewhere. These are Table 3's unlike-sign terms and the compare's
    early end (K family mean +3.8). This is A3.
  - **The M+ family:** M+MG median −10.4, M+1 −4.3, M+ −2.1, with tails
    to −59. These are the store path (A6) and unlike signs (A3).
  - **Transmit:** T median −48 (to −152), TI −29; 0 of 58 cells within
    3. This is A7.
  - **BAL** −32, **`/I`** +32 (A3, the data-dependent divide), **SV / SC /
    SR** −7.5, **`*I+`** −7.
  - Medians at 0 everywhere else. The FP pages are close (above). What
    remains is spread, not offset.
- **Structure** (§1c-audit, against Piccolo): 6 of 8 rows match or do
  not apply. The two that differ:
  - the E-box is still largely an interpreter. When this was written,
    `vflIntOp` was about 2,200 lines and execution made 44 direct
    state writes (`ebox_roadmap.md`). Since A2 (2026-11-25) the VFL
    writes are 0 and 18 remain outside VFL;
  - the arithmetic is only partly in multi-cycle units (`mkPAU` and
    `mkSAU` are NOT STARTED).
- **Mechanisms the pages describe and the model does differently:**
  - wrong-way branch recovery by snapshot, not recovery levels;
  - index-recovery records standing in for pseudo-store levels;
  - E-box time as budgets (`eboxClocks`), not a unit stepping;
  - the LAAR for FP only;
  - no data forwarding;
  - ECC check cycle only;
  - I/O a synchronous state machine;
  - no maintenance console.

## The rule for "done"

(Owner, 2026-12-25: "We want to get it completely done." A proposed
whole-project definition, software and console included, and an order for the
work left are in `lessons_learned.md`, not yet confirmed by the owner. The rule here is the machine's part.)

The model matches the documented architecture when all of these hold:

1. Every §1a row is **done**, or is recorded as having no source (with
   the search that was made).
2. The atlas has every family within 1 clock at the median, and 90% of
   each family's cells within 3, except on pages the volume itself
   disowns as a timing (PDF 41: the divide pages). Each such exception
   is named in `atlas_oracle.md`.
3. The §1c-audit scores 8 of 8. No execution function is longer than
   about 400 lines. Execution makes no direct state writes: results
   return as commit records, the `FpCommit` pattern.
4. The suite, the MCP boot, and the IBM diagnostic decks the project
   holds pass:
   - the I-box tests `ja_ax1a`-`jb_ax5b`;
   - the floating-point test `jb_af1c`;
   - the exchange test `ka_ex1`.

## How the work runs

- **One serial track (A) for everything that edits `StretchCore.bsv`,
  `StretchExecute.bsv`, `StretchTiming.bsv` or a box.** One agent, one
  milestone, merged when green. Parallel agents on these files have
  cost more in conflicts and stale pins than they saved.
- **A parallel track (B) for work that edits none of them:**
  - reading pages into specs;
  - refreshing the inventory;
  - the assembler;
  - the host side of the disk.
- **Every track-A milestone obeys AGENTS.md:**
  - the full suite after the last edit;
  - every moved pin attributed by injection;
  - a discriminating injection per new mechanism;
  - the atlas TSV compared with master's.
- **The atlas decides between a sourced mechanism and an unsourced
  one.** It does not decide against a source. When a sourced mechanism
  moves the atlas away from the printed values, it is built behind a
  switch, measured, and the conflict is recorded for a decision. The
  FP-box level release (`NEXT.md`, 2026-11-20) is the precedent.
- **Behaviour-neutral first, timing second.** Each structural step is
  split in two:
  - (a) the structure changes with the suite's pins and the atlas TSV
    byte-identical;
  - (b) timing moves, with every moved pin traced.

  This is §1c step 2a/2b's pattern.
- **Before an agent starts, check the disk:** at least 12 GiB free.

## Phase 0: the baseline (track B, now)

**0.1 Re-measure the whole atlas on master. DONE 2026-11-23** (above).
The order below stands: A3 (unlike signs, `/I`) and A6 (crossover, the
M+ store path) hold the most cells; A7's transmit is the largest
per-cell error. Exit: a per-family table (n,
exact, within 1, median, mean, range) in `atlas_oracle.md`. This file's
phase order is then re-checked against it.

**0.2 Refresh §1a from the code, not from the table.** Known stale
rows:
- "Decimal VFL, radix conversion, VFL multiply/divide: open"
  (`mkDecBox`, `mkCvtBox` and `mkVflBox` exist; G2.3 stages 1-3 are
  built);
- FP "divide ... open" (built 2026-11-17);
- "Interrupt system: open" (indicators, mask and interruption are
  executed, and recovery was built 2026-11-20; establish which of Ref.
  Manual pp.43-50 is still missing).

Exit: each row's status is backed by a named deck or a grep. Each
"planned" row names the milestone below that closes it.

**0.3 Read the per-cycle sources into specs, before A3/A4 need them.**
ARITHMETIC-UNIT HALF DONE 2026-11-23: `sau_pau_spec.md` (20 PAU timing
charts, Figs 3.8.1-3.8.20, PDF 225-244; the SAU flow diagrams, Figs
3.11.1-3.11.14, PDF 255-268, print no clock, so the serial unit's per-step
time is Buchholz p.209's 0.6 µs per byte pair; no figure covers the
connectives). LEFT: the LA flow diagrams and the memory timing.
LA/I-BOX/MEMORY HALF DONE 2026-11-23: `ibox_la_spec.md` (Figs 3.1.6-3.1.24, 3.2.1-3.2.27, §4 Procedure 1; no flow diagram prints a time).
- R23-9732 (7101 CE manual) Figs 3.8.1-3.8.19, the PAU/SAU per-cycle
  charts (source_audit.md G5 item 4, printed pp.225-243; Fig. 3.8.15
  and 3.8.19 already read, `ebox_roadmap.md`).
- The LA flow diagrams, pp.95 and 99-119 (G5 item 6).
- The memory timing, §4 Procedure 1, pp.273-279 (G5 item 5).
- Buchholz §14.4 (the serial and parallel units, A/B and C/D
  registers).
- CE 3.11.x (decimal).

Each figure becomes a cycle table in a new `docs/sau_pau_spec.md`. It
is read from the page image with the page cited, and each figure's
row count is checked. Exit: every figure A3/A4 builds from has a table,
or a note that it is illegible.

## Phase 1: finish the look-ahead overlap (track A)

**A1. Level release for the divide, decimal and VFL boxes.** RUNNING
(branch `rewrite-box-release`). Exit as its brief:
- one switch per box;
- the atlas decides each box;
- interlock, landing and hold-store decks per released box.

## Phase 2: the E-box stops being an interpreter

**A2. Split `vflIntOp` and the connectives, behaviour-neutral.**
- Replace the inlined arms with per-family pure functions that return
  a `VflCommit`, the `FpCommit` pattern (`ebox_roadmap.md` step 2).
  One caller applies the commit.
- Count the direct state writes before and after.
- Exit:
  - the suite and the atlas TSV are byte-identical;
  - no execution function over about 400 lines;
  - VFL direct writes go to 0, so the 44 fall to whatever is left
    outside VFL.
- It is large. Commit one family per milestone: add/load, store,
  connectives, multiply/divide, conversions, decimal.

DONE 2026-11-25, six commits, one per family, on the batch51 base
(`StretchExecute.bsv` only, plus these docs):
- `VflCommit` (accumulator trio, factor, remainder, transit, field store
  and its core tail) and `commitVfl`. `execute()` applies it after
  `vflIntOp` and after `connectiveOp`, in the same arm and rule as the
  writes it replaces. `vflFieldStore` became the pure
  `vflFieldStorePlan`, with the same DS predicate. `writeAcc`,
  `writeAccFlags` and `vflFieldStore` are deleted, since nothing calls
  them now.
- The thirteen opcode arms were moved verbatim into eight family
  functions. Each is a plain function over `VflCtx` (the preamble's
  values) and `VflArm` (the call's running state). The only text
  changed is at the write sites.
- Lines per function:

  | family | function | lines |
  |---|---|---|
  | add/load | `vflLoadAddFamily` (L, LWF, +, +MG) | 306 |
  | add/load | `vflCompareFamily` (K ... KFR) | 224 |
  | store | `vflStoreFamily` (ST, SRD) | 346 |
  | store | `vflMemAddFamily` (M+, M+1, M+MG) | 315 |
  | multiply/divide | `vflMulDivFamily` (*, LFT, *+, /) | 391 |
  | conversions | `vflConvertFamily` (LCV, CV) | 282 |
  | conversions | `vflConvertTransitFamily` (LTRCV, DCV) | 213 |
  | decimal | `vflDecimalFamily` (LTRS, decimal *, *+, /) | 110 |
  | dispatcher | `vflIntOp` (was 2,200) | 381 |
  | connectives | `connectiveOp` | 336 |

  `vflIntOp` keeps one Action, the unimplemented-code `$display`, and
  `connectiveOp` keeps two. Neither writes state.
- Direct state-write call sites, comments stripped. A site is a call of
  `st.writeWord`, `writeWordTail`, `writeIndex`, `setIndicatorBits`,
  `setConnectiveCounts` or `setLeftZerosCount`, or of a local Action
  helper that makes one.
  - VFL (`vflIntOp` + `connectiveOp`): **25 → 0**. That is 22 + 3:
    `vflIntOp`'s 22 were 13 `writeAcc`/`writeAccFlags`, 6 `writeWord`,
    1 `writeWordTail` and 2 `vflFieldStore`, which counts 1 site for 3
    words.
  - Inside execution (the plan's "44" metric: not `commitFp`, not the
    helper bodies): **43 → 18**. What is left is `execute` 9,
    `dirIndexOp` 7, `ioOpExec` 1 and `mkEBox` 1.
  - Whole file: 60 → 34. Of the 34, `commitVfl` has 8, `commitFp`
    has 7 and the `writeHWWithWord` helper has 1. (An earlier count of 40
    in this section was taken before `writeAcc` and `writeAccFlags`,
    with three sites each, were deleted.)
  - What the zero covers: `vflIntOp`, `connectiveOp` and the family
    functions. Two of `execute`'s nine remaining sites are VFL's: the
    `st.setConnectiveCounts` calls that apply `connCounts` for LTRS and
    for the connectives. They were already a return-and-apply channel
    before A2 (`VflOutcome.connCounts`), and are left as they were.
- Verified:
  - The atlas TSVs (`--tsv`) are byte-identical (`cmp`) to the
    pre-edit baseline for every family state. The VFL pages, PDF
    102-189, are 18,238 cases. The FP pages, PDF 64-101, are 6,592
    cases and were run for the first and last states.
  - The full suite was run in a frozen copy of each state: 15,139 PASS
    on each, the same as the base. The only FAIL lines are the two
    `UNREPRODUCED, expected` p359 lines, twice each. The sorted
    PASS/FAIL lines differ from the base only in temp-directory names
    and in Python's set order within two assembler messages.
  - The smoke section (`make run`, `check_schedule.py`) was run for
    each state on its own.
  - bsc's `mkStretchCore.sched` is identical to the baseline once
    generated signal numbers are normalised.
- Not met: "no execution function over about 400 lines" holds for the
  VFL functions only. `execute` (about 1,540 lines), `fpArithClass`
  (767), `ioOpExec` (495) and `dirIndexOp` (427) are outside A2's
  scope, and so is `mkEBox`, a module of 496 lines.
- No box module changed, so the F1 per-box LUT4 figures stand.
- Left open:
  - The families are plain functions, but they are not free of `st` as
    `fpStoreClass` and `fpArithClass` are. They READ through it: 11
    `st.readAccSign`, 10 `readAcc(st)`, 4 `protViolates(st, ...)`, 3
    `dfSignal(st, ...)` and 1 `st.readFactor`, plus
    `vflFieldStorePlan`'s `protViolates`. Passing those values in is the
    next step toward boxes that can be tested without storage, and
    needs its own verification run.
  - No injection has yet pinned `commitVfl`'s field-to-word mapping
    (for example, swapping `accLeft` and `accRight`). The atlas cannot
    see a swap like that. The suite's value checks are the oracle; the
    injection the roadmap asks for is still to be run.

**A3. `mkSAU`, the serial arithmetic unit.**
- One multi-cycle module, stepping a byte at a time per the 0.3
  tables and Buchholz §14.4. It absorbs `mkDecBox` (the serial adder),
  `mkVflBox` and `mkCvtBox`.
- VFL E-box time then comes from the stepping. The `eboxClocks` VFL
  arm is deleted term by term, each term measured.
- Done in two halves:
  - (a) the box with today's clock counts: atlas byte-identical;
  - (b) the counts from the stepping.
- The known trap: `NEXT.md` "THE VFL TIMING IS SOLVED EXACTLY -- AND
  APPLYING IT BREAKS THE BOOT" (2026-10-26). Cutting the budget to the
  atlas figure broke the MCP IPL, because the budget was hiding a
  memory access the model then had no look-ahead to overlap. The
  look-ahead now fetches operands (atlas items 1, 11, 13). Even so,
  (b) must run the MCP boot after each budget term it removes, and a
  term whose removal breaks the boot names the memory access it was
  covering before anything else moves.
- What falls out of the stepping, each with its own atlas columns as
  the exit:
  - Table 3's unlike-sign terms (the INVERT SIGN blocks, M+ (DU,48,4)
    INVERT −35);
  - the inverted-sign compare ending early (the K family's +28);
  - the VFL `/I` data dependence.
- Exit: the VFL pages, PDF 116-189, meet the "done" rule. Only the
  pages PDF 41 disowns are excepted.

HALF (a) DONE 2026-11-25 (`bsv/StretchSAU.bsv`; `mkEBox`'s three dispatch
sites in `StretchExecute.bsv`; the box testbenches; these docs):
- `mkSAU`: one `(* synthesize *)` module, `request(SauReq)` /
  `responseReady` / `response`, CRegs with the rules on port 0 and the
  methods on port 1 (mkDivBox's discipline), no implicit conditions.
  `SauReq` is a tagged union of the old requests (`DecReq`, `VflReq`,
  `CvtReq`), so the twelve `needsBox` sites in the VFL family functions are
  untouched. `boxKindOf` still numbers the classes 1 (adder), 2
  (converter), 3 (multiplier): StretchCore's `boxReleases` releases the
  level for 1 and 3, not 2, and needed no edit.
- Shared: one state machine, one operand register (`rg_a`: the augend, the
  converter's source, the multiplicand), one result register (`rg_r`: the
  sum, the conversion, the product register), the carry and one counter;
  the add and the recomplement pass through ONE digit-step chain (mkDecBox
  had two). Only one class is ever in flight (mkEBox holds one instruction,
  and an I-box instruction beside it is refused if it would ask a box).
- Rates unchanged, so clocks unchanged: add 8 digits a clock (4, or 8 to
  recomplement), multiply 12 bits (4), convert 16 bits to decimal (6) and 8
  digits to binary (4).
- The old `StretchDecBox.bsv`, `StretchVflBox.bsv`, `StretchCvtBox.bsv` are
  marked SUPERSEDED and are no longer imported or built. They are not
  deleted: AGENTS.md asks first for deleting files not created in the
  session. Removing them is one `git rm` of the three paths.
- Tests: the three box sections of `run_tests.sh` now build `mkSauAddTb`,
  `mkSauCvtTb` and `mkSauMulTb` (the old vectors, literal answers and clock
  counts) on `mkSAU`; a fourth, `mkSauMixTb` (`run_saumix_test.sh`), issues
  the classes back to back to catch state one class leaves for the next.
  Injections, each in a scratch copy, observed sets in the file header:
  sauComp always nines' (add 11-13, the old set); the recomplement pass
  not complementing (add 1, 7, 12 and mix 0); the multiplier's group top
  bit dropped (mul 2, 4-8 and mix 2); dabble at six (cvt 0, 3, 4 and mix
  1); the converter's request not clearing `rg_r` (cvt 1-7 and mix 1, not
  mix 4). The recomplement pass adding the addend is an equivalent mutant:
  the addend has left the register by then.
- Verified, each run in a frozen copy of the tree beside a frozen copy of
  the base (aa415e55), on a private STRETCH_TAPE, with STRETCH_HALT_REPORT=1:
  - The atlas TSVs (`atlas_oracle.py --tsv`) are byte-identical (`cmp`) to
    the base's: VFL pages PDF 102-189, 18,238 cases; FP pages PDF 64-101,
    6,592 cases.
  - The full suite: 15,155 PASS against the base's 15,146; the only FAIL
    lines are the two `UNREPRODUCED, expected` p359 lines, twice each, in
    both. The sorted PASS/FAIL lines differ only by the box testbenches'
    renamed lines (32 old box lines, 32 SAU lines, plus mkSauMixTb's 7),
    temp-directory names, Python's set order in two assembler messages,
    and two `check_schedule.py` lines that the smoke section's `tail -20`
    window shows in one log and not the other (the schedule check passes
    all 16 in direct compiles of both trees).
  - All 384 HALTREPORT lines (every program's halt clock and read count,
    pinned or not) are identical, in order.
  - bsc's `mkStretchCore.sched`, with signal numbers normalised, differs
    from the base only where the canResume predicates name `sau` for
    `decBox` / `cvtBox` / `vflBox`; the rule order lines are identical.
    `check_schedule.py` passes.
- F1 area (`fpga/synth_core.sh OUT TOP hier`, yosys `-noabc9`, each box
  and the unit measured in the same session, 2026-11-25):

  | module | LUT4 | CCU2C | TRELLIS_FF | MULT18X18D |
  |---|---|---|---|---|
  | mkDecBox | 1,099 | 84 | 401 | 0 |
  | mkVflBox | 404 | 30 | 149 | 3 |
  | mkCvtBox | 6,003 | 504 | 269 | 0 |
  | sum | 7,506 | 618 | 819 | 3 |
  | **mkSAU** | **7,001** | **574** | **406** | 3 |

  −505 LUT4 (−7%), −413 FF (−50%). (§11's figures, 1,098 and 5,987, were
  another run of the same script; abc's mapping varies by a few LUTs.)
  F1's rule is NOT met by (a): the converter's 16-bit double dabble and
  8-digit Horner chains are about 6,000 of the LUT4, and the multiplier is
  a 48 x 12 array. Both go when (b) steps them a bit or a digit a pass.

WHERE (b) STARTS: the eboxClocks terms the unit now owns. Each class below
reaches `mkSAU`; for each, `StretchTiming.bsv`'s `eboxClocks` VflInt arm
charges the whole E-box time and StretchCore's `rl_exec_resume` subtracts
`boxClocks` (the unit's own 4-8 clocks) from it. (b) replaces, per class,
the arm's term by the unit's stepping and deletes that subtraction for the
SAU kinds:
- adder (boxKind 1), the `x/y + z` and recomplement terms (Table 3, Fig.
  3.11.9 / 3.11.11 / 3.11.12):
  - `+`, `+MG`, binary and decimal (`vflLoadAddFamily`): eboxClocks'
    `000001, 100001` row, `12 + 2b`;
  - `L`, `LWF`, DECIMAL only (an add to zero): the same row;
  - `M+`, `M+1`, `M+MG`, decimal (`vflMemAddFamily`): the `001001, 101001`
    row and M+1's flat 21/22;
  - `SRD`, decimal, at a nonzero digit offset only (the round's add of
    five; `vflStoreFamily`): the `001101, 101101` row and `srdRound`;
  - `K`, `KE`, `KR`, `KF...`, decimal (`vflCompareFamily`): the `10 + 2b`
    and `8 + 2b` rows, and the immediate compares' adjustment.
- converter (boxKind 2), Table 3's `x + u/8`, `t/4`, `s` terms (Figs
  3.11.4-3.11.7, 3.11.13-14): `LCV` (`vflConvertFamily`), `CV`, `LTRCV`
  and `DCV` (`vflConvertTransitFamily`): the `000011`, `100011`, `011011`
  and `111011` rows.
- multiplier (boxKind 3): `*` and `*+` binary (`vflMulDivFamily`): the
  `011001` and `111001` rows. These move to A4's `mkPAU` with the
  multiplier, and the SAU keeps the byte-assembly loop (MPY 1, Fig.
  3.11.1) and, for `*+`, the add of the product into AB (Fig. 3.11.10).
- NOT reaching the unit, so (b) cannot yet delete their terms: binary `L`,
  `LWF`, `M+` family and K family, `ST` and every `SRD` but the decimal
  round (computed inline in the
  family functions); `LFT`, `LTRS` and decimal `*`/`*+`/`/` (the LTRS
  action); `/` (mkDivBox, the PAU's); the connectives (`connectiveOp`).
  Each must first send its byte loop through the adder.

HALF (b), FIRST STEP DONE 2026-11-25: THE ADDER TERMS OF L, LWF, + AND +MG
(`bsv/StretchSAU.bsv`, `StretchExecute.bsv`'s `vflBinAddSteps` /
`vflDecAddSteps` and `boxOwnClocks`, `StretchCore.bsv`'s `rl_exec_resume`,
`StretchTiming.bsv`'s `sauSteppedRowClocks`, `StretchVFL.bsv`'s `vflBytes`):
- What changed:
  - The four classes' requests carry their passes (`SauAddSteps`: the
    field's data bytes and sign pass, from `vflBytes`, the count
    `eboxClocks` uses; where z is looked at; os/r and x/y for the
    recomplement). The binary L and LWF arms do not reach the unit, so
    their row is untouched.
  - `mkSAU` answers such a request after 2 clocks a pass (Buchholz printed
    p.209; Table 3's .6 a byte, Vol. 1 printed p.3-7): the field's passes,
    Table 3's z (glossary printed p.3-10: a pass for each byte the carry,
    or with unlike signs the borrow, propagates into), and on "CD > AB"
    the recomplement, os/r + x/y + z + 1 for `+`, 1 for `+MG`. It reports
    that count (`ownClocks`).
  - `rl_exec_resume` then charges the `eboxClocks` row LESS its byte term
    (`sauSteppedRowClocks`, 2 clocks a byte with the sign byte) and takes
    NO box clocks off: the subtraction is dropped for these four. Every
    other class keeps half (a)'s contract (row charged whole, box clocks
    subtracted): the M+ family, the K family, decimal SRD's round, the
    converter and the multiplier.
  - The add datapath is now 16 digits a clock (was 8), so the sum is never
    later than the stepping (a one-pass field is 2 clocks). It is still
    not the byte-wide datapath the passes describe: the clock count is
    the stepping's, the width is F1's.
  - An UNSTEPPED add still answers at half (a)'s 4 clocks (8
    recomplemented). MEASURED on a first full run that let them answer at
    the new datapath's 2 / 4: M+, M+MG, M+1 and the K family moved 246
    atlas cases (88 toward, 158 away; one-digit fields 1 clock faster, the
    relocation's signature below). With half (a)'s time kept they do not
    move at all (the full-atlas table below).
- A borrow that runs off the left end (the recomplement case) is NOT
  stepped: z = 0 there. Counted, it put `+MG` INVERT (DU,64,4) 34 clocks
  over PDF 118 (16 digit passes to the end + 1), where Table 3 charges +MG
  ".6" alone. DERIVED reading: Fig. 3.11.9's EHOM1 test ends the loop.
- The three steps, measured one at a time, on the pages of these
  instructions (PDF 116, 118, 120, 121; forwarding 143, 145, 147, 148;
  immediate 171-174; 3,260 cases), each against the step before.
  "toward/away" = |residual| fell/rose by more than 0.05 clock:

  | step | within 1 before -> after | within 3 before -> after | toward | away |
  |---|---|---|---|---|
  | relocation (byte term moved into the unit, no z, no recomplement) | 1,807 -> 1,811 | 2,312 -> 2,314 | 44 | 28 |
  | + Table 3's z (`sauStepZ`) | 1,811 -> 2,066 | 2,314 -> 2,303 | 798 | 344 |
  | + the recomplement (`sauStepRecomp`) | 2,066 -> 2,106 | 2,303 -> 2,300 | 40 | 12 |
  | all three against the base | 1,807 -> 2,106 | 2,312 -> 2,300 | 858 | 376 |

  - The relocation is not neutral, and says where the hold sits: a
    one-byte field's box hold is 2 clocks now (was 4) and its level
    retires 2 clocks sooner, with the same total. 28 cases (one-byte `+`,
    `+MG` (BU,1,8) / (BU,8,8) and decimal L, LWF (DU,4,4) / (D,4,4), INDEXING
    EXTERNL) come out 1 clock faster, away from the page (-1.05 -> -2.05);
    44 forwarding cases (PDF 143-148, ix_ext) move +0.25 toward it. Not
    diagnosed further.
  - z's 344 away: 304 are in the two WB XOVR columns, where the model was
    already 3-5 clocks OVER the page before this (the crossover's own
    charge, "WB XOVR in general" in `atlas_oracle.md`), and z adds the same
    carries there as in every other column. The other 40 are signed fields,
    binary (B,n,1) 0 -> +0.53 and decimal (D,8,4) 0 -> +0.89: every one
    stays within 1 clock. No non-crossover case leaves the 1-clock band.
    KEPT, on that reading; the crossover excess is the store/fetch path's
    (A6), not the adder's. CHECKED on the TSVs: after z, `+` and `+MG`
    sit in both WB XOVR columns at a median +4.99, the same constant as L
    and LWF (+4.97, which have no z and did not move): z brings the adds
    ONTO the crossover's constant, it does not overshoot it. This keeps a
    term against the brief's per-column rule (0 toward, about 80 away in
    each WB XOVR column), and is the owner's call; the alternative,
    `sauStepZ := False`, leaves the 3,260 cases at 1,811 within 1 and
    2,314 within 3.
  - The recomplement's 12 away are WB XOVR INVERT SIGN (`+MG` (BU,64,8)
    +3 -> +5). Its 40 toward are the same instruction's other columns
    (-2 -> 0).
- MCP boot (the six `run_mcp_*` IPL / P1 sections, `STRETCH_HALT_REPORT`),
  after the relocation and after all three: every check passes both times.
  Halt clocks against the base: relocation -10, -10, -10, +8, +25; all
  three -2, -2, -2, +16, +65 (boot, decode, assign, past-move, p1deck);
  after the relocation and z alone (recomplement off, the final tree's
  unstepped timing) -2, -2, -2, +16, +33, every check passing.
  No term broke the boot, so no budget term was found covering a memory
  access.
- THE WHOLE VFL ATLAS (PDF 102-189, 18,238 cases) against the half (a)
  base: within 1 clock 8,905 -> 9,204, within 3 11,286 -> 11,274; 858
  toward, 376 away -- exactly the 3,260-case table's moves, and no case of
  any other instruction moves. Exact cases 7,099 -> 7,769, mean |residual|
  5.16 -> 5.13 clocks. Per instruction (within 1 before -> after, toward /
  away): `+` 308 -> 406, 302 / 206; `+MG` 281 -> 426, 380 / 162; `+I` 64 ->
  96, 84 / 0; `+MGI` 38 -> 62, 84 / 0; L and LWF 462 -> 462, 4 / 4 each;
  LI, LWFI unchanged.
- MOVED PINS (both MODEL pins, both from the relocation alone: the same
  count with z and the recomplement switched off, in scratch copies):
  `decks/vfl_srd.strap` CYCLES 1290 -> 1294 (its decimal L(DU,16,4) holds
  its level 8 clocks, not 4) and `decks/dec_box_release.strap` CYCLES 859
  -> 868 (its decimal L and + likewise). The atlas's own L and + pages at
  those fields do not move; no page measures these sequences.
- THE FULL SUITE, in the worktree after the merge of master (f69982ed),
  private STRETCH_TAPE, STRETCH_HALT_REPORT=1, 2026-11-25 19:57-22:04:
  "All regression tests passed"; the only FAIL lines are the two
  `UNREPRODUCED, expected` p359 lines, twice each. Halt clocks that moved
  (10 of 384 HALTREPORT lines; no read count moved): MCP-DECODE 6,304,300
  -> 6,304,298; ASSIGN 6,322,789 -> 6,322,787; PAST T MOVE 6,339,173 ->
  6,339,189; MCP p.1 IOD deck 6,734,459 -> 6,734,524; decimal-adder box
  release 859 -> 868 (pinned); Figure 14 sign-modifier deck 162 -> 168;
  MCP per-card path p.17 692 -> 694; +MG Figure 12 544 -> 548;
  look-ahead L/+/ST/V+/CB loop 924 -> 916; Figure 7 progressive indexing
  708 -> 694. None but the pinned one is pinned.
- Unit test: `mkSauStepTb` (`tests/run_saustep_test.sh`), ten literal
  vectors. Injections, each in a scratch copy: `sauStepZ` off fails 1, 2,
  3, 5 (the carry and borrow vectors); `sauStepRecomp` off fails 4 and 7
  (7 on `ownClocks`, since the datapath's recomplement still takes 4).
- NOT RE-MEASURED: mkSAU's F1 area (the 7,001 LUT4 above is half (a)'s;
  the 16-digit chain, the carry register and the request's 128-bit add are
  new); the FP atlas pages (the FP halt lines are unchanged). No suite
  check pins z or the recomplement THROUGH THE CORE: both moved pins come
  from the relocation alone (candidates: the Figure 12 `+MG` and Figure 14
  decks, whose unpinned halt clocks moved).
- LEFT for (b): the M+ family (Table 3: .6(x/y), unlike AB > CD .6(x/y +
  1); M+1 .6(c + 1)), the K family (.6(x/y + w/r) and the early exit on an
  inverted sign, the +28), decimal SRD's round (no page at a nonzero
  offset: `vfl_srd.strap`'s pin and Table 3 decide it), then the
  converter rows; the relocation's one-byte -1 (above) undiagnosed; the
  byte-wide datapath (F1). The multiplier terms are A4's.

HALF (b), STEP 2 DONE 2026-11-26: THE DECIMAL M+ FAMILY (M+, M+MG, M+1)
(`StretchSAU.bsv`'s `SauStepCls` / `SauStMem` / `SauStOne`, `StretchExecute.bsv`'s
`vflDecFieldSteps`, `StretchTiming.bsv`'s `sauRowWithUnit`, which replaces
`sauSteppedRowClocks`):
- Pins for step 1's terms through the core came first (commit 73dc325b):
  `fig14_sign_modifiers.strap` CYCLES=168 and `plus_mg.strap` CYCLES=548.
  `sauStepRecomp := False` gives 162 / 546; `sauStepZ := False` leaves both
  at 168 / 548, so z is still unpinned through the core.
- `SauAddSteps` carries a `cls`, the Table 3 row group (Vol. 1 printed p.3-7,
  PDF 25, read in the image), and the unit steps each class by its own
  equation:
  - M+, M+MG: .6(x/y); "Unlike signs AB > CD, add .6(x/y + 1)". There is no
    z.
  - M+1: .6(c + 1); unlike signs .6(x/y) for the true result, .6(2x/y + 1)
    for the complement.
  - The switches are `sauStepMemRecomp`, `sauStepOneCarry` and
    `sauStepOneComp`.
- The row's own term is now taken out per class (`sauRowWithUnit`).
  Step 1's `2b` cut would underflow M+1's flat 21/22.
  - M+ and M+MG are charged max(R, 17 - f + u). R is the row, f = 2 for a
    whole unsigned word, u = the unit's clocks. With like signs this is
    exactly R. The row's floor of 21 + b at one or two bytes stays a
    floor, which is not the adder's.
  - M+1 is charged max(R, 15 + u). The INVERT rows of PDF 126 print 16 +
    2b from (DU,16,4) up, Table 3's true-result count over a fixed 16.
- Only DECIMAL M+ reaches the unit. Binary M+, M+MG and M+1 are computed
  inline and their rows did not move. Their INVERT rows (BU and B) carry
  the same -2..-26 residuals.
- Atlas, the M+ pages (PDF 117, 119, 126; forwarding 144, 146, 153; 2,150
  cases). Each run is in a frozen copy with `--rebuild`. A first `all`
  run reused the relocation's simulator, because rsync keeps the source
  mtime, and showed no moves. It was discarded.
  - CORRECTED 2026-11-26 (step 3). The `all` run recorded at commit
    fee9be22 was ALSO partly stale. bsc's `-u` reused a `.bo` compiled
    with `sauStepOneComp` off, so that run equals a fresh run with that
    switch off, case for case.
  - The table below is the fresh re-measurement: `meas.sh` touches the
    synced sources, and the tree is 6af7078f plus step 3, which touches
    no M+ path.

  | step | within 1 before -> after | within 3 before -> after | toward | away |
  |---|---|---|---|---|
  | relocation, with M+1's unlike x/y (`sauStepMemRecomp`, `...OneCarry`, `...OneComp` off) | 572 -> 630 | 984 -> 1,046 | 151 | 75 |
  | + all three switches on | 630 -> 738 | 1,046 -> 1,157 | 271 | 13 |
  | of which `sauStepOneComp` (the M+1 complement; the rest is M+ / M+MG's recomplement) | 732 -> 738 | 1,157 -> 1,157 | 31 | 11 |
  | all against batch55 | 572 -> 738 | 984 -> 1,157 | 396 | 54 |

  - **Relocation.** M+1's unlike signs now cost .6(x/y). This takes PDF
    126's INVERT (D,32..64,4) from -10..-26 to within 0.4 (121 toward for
    M+1).
    - The 75 away are all 2 clocks or less: the one-byte hold shift of
      step 1, which is not diagnosed further, plus WB XOVR columns already
      23 or more under the page (A6).
    - 22 of the 75 stay within 1 clock.
  - **The recomplement.**
    - M+MG's decimal INVERT rows, D and DU at every field and every
      column, land within 0.75 clocks: for example (DU,48,4) ni_ext goes
      from -26.0 to -0.01.
    - M+'s unsigned INVERT rows move HALF way, for example (DU,32,4) from
      -18 to -9. M+ rewrites its own operand, and in the model the
      atlas's repetitions alternate: 0 - 444 recomplements and stores
      444, then 444 - 444 = 0 does not. The page recomplements on every
      repetition. One candidate is that the machine recomplements on
      equal magnitudes as well (a nines'-complement end-around carry).
      That candidate is NOT implemented, because no source has been
      found.
    - M+ (DU,64,4) INVERT goes from -17 to +17. In the model every
      repetition recomplements there, while the page charges half. This
      is not explained.
    - The term is KEPT: 240 toward, 2 away. The 2 away are M+ (DU,64,4),
      both inside 0.05 of the same magnitude on the other side.
  - **M+1's c term** moves no atlas case (a fresh `sauStepOneCarry :=
    False` run is identical case for case). With the atlas's operand +1,
    no M+1 repetition carries out of a digit. `mkSauStepTb` carries it.
  - **M+1's complement term** moves the unsigned INVERT rows (PDF 126,
    153): 31 toward, 11 away.
    - Toward: for example PDF 153 (DU,16,4) ni_ext goes from -1.83 to
      +0.94, and (DU,8,4) ni_ibox from -2.23 to +0.23.
    - Away, 5 cases: (DU,4,4) and (DU,8,4) cells that move by 0.5 to 3
      clocks, all still within 1.7.
    - Away, 6 cases: PDF 153's INTERNAL columns at (DU,32..64,4), which
      go from about 0 to +9..+17. Every one of those cells' operands is
      the oracle's own CHOSEN value: the accumulator's left word, which M+1
      rewrites at each repetition (`atlas_oracle.py`, "The operand is
      whatever the accumulator set-up left there ... CHOSEN"). At the same
      fields, the external and I-box columns, whose operand the page
      gives, do not move and stay within 1.
    - The term is KEPT on its source (Table 3's comment column). The
      large excess is in cells the page does not define.
- `mkSauStepTb`: vectors 10-16 (literal sums and clocks). Injections, each
  in a frozen copy:
  - `sauStepMemRecomp := False` fails 11 (4 against 10);
  - `sauStepOneCarry := False` fails 13 (2 against 8);
  - `sauStepOneComp := False` fails 16 (8 against 18);
  - nothing else fails.
- MCP boot sections (`STRETCH_HALT_REPORT=1`, private tape): every check
  passes. Halt clocks are unchanged from batch55: boot 6,321,488, decode
  6,304,298, assign 6,322,787, past-move 6,339,189, p1deck 6,734,524. MCP
  runs no decimal M+.

HALF (b), STEP 3 DONE 2026-11-26: THE DECIMAL K FAMILY (K, KE, KR, KF, KFE, KFR)
(`StretchSAU.bsv`'s `SauStCmp` / `SauStCmpF`, `sauStepCmpW`, `sauStepCmpEarly`,
`sauStepCmpWLiteral`; `StretchExecute.bsv`'s compare request):
- Source: Table 3 (Vol. 1 printed p.3-8, PDF 26, read in the image). K, KE
  and KR cost .6(x/y + w/r). KF, KFE and KFR cost .6(x/y). The glossary
  (printed p.3-10, PDF 28) defines w as "the number of accumulator
  significant bits greater than the field length".
- The decimal compare is a stepped subtraction in mkSAU. The row's K arm
  is 7 + u (`sauRowWithUnit`, from step 2). The immediate compares are
  not stepped and keep half (a)'s contract.
- **w.** It is stepped as ONE pass when the accumulator has a significant
  digit beyond the field, and none when it has none. This is DERIVED: the
  loop past the field ends at the first nonzero byte, which decides the
  compare. PDF 127-129 print K exactly one byte over KF at every field
  below 64 bits against the standard 64-bit operand, and no extra byte at
  a whole unsigned word (w = 0).
- **The literal w/r** counts every digit up to the accumulator's highest
  significant one. It is kept as a switch and REJECTED by measurement.
- **The early exit (the +28).** A compare that the signs decide (unlike
  signs, neither one zero) takes the sign pass, one data pass and K's w
  pass. PDF 127-132's INVERT SIGN blocks print 12 clocks unsigned and 14
  signed at every length. The early exit is DERIVED from sau_pau_spec.md
  section 5 (3 of the 9 paths of Fig. 3.11.12 reach TON SIR without
  EOC1/EOC2). The pass count is read off the pages.
- Atlas: the K pages (PDF 127-132; forwarding 154-159; immediate 177-182;
  4,896 cases). Each run is in a frozen copy with `--rebuild`.
  - A first `all` run was identical to the `w` run and was discarded.
    The cause was not the testbench: `rsync -a` restored StretchSAU.bsv
    with its old mtime, so bsc's `-u` reused the `.bo` compiled with the
    switch off. `meas.sh` now touches the synced sources.
  - The table's last column pair is toward / away.

  | step | within 1 before -> after | within 3 before -> after | toward | away |
  |---|---|---|---|---|
  | relocation (K's 10 against KF's 8 taken out of the row; `sauStepCmpW`, `sauStepCmpEarly` off) | 2,114 -> 1,948 | 2,816 -> 2,830 | 268 | 492 |
  | + w | 1,948 -> 2,114 | 2,830 -> 2,794 | 268 | 340 |
  | + the early exit | 2,114 -> 2,264 | 2,794 -> 3,050 | 408 | 76 |
  | all against batch55 | 2,114 -> 2,264 | 2,816 -> 3,050 | 410 | 258 |
  | literal w/r instead (against all) | 2,264 -> 1,974 | 3,050 -> 2,676 | 32 | 560 |

  - Per instruction, all against batch55: K and KR 106 toward / 62 away
    each, KF and KFR 99 / 67 each. KE, KFE and the immediates do not
    move.
  - **The relocation and w, split by cell** (`tsvdiff.py --rows`; WBX =
    the WB XOVR columns, which are A6's; INV = the INVERT SIGN block).
    - The relocation's 492 away:
      - 196 are non-WBX plain cells going from -0.0 to -2.0: K's extra
        byte taken out, which w puts back;
      - 252 are WBX;
      - 44 are non-WBX INV.
    - w's 340 away:
      - 164 are non-WBX INV, already +2..+28 above the page. Their excess
        is the early exit, which is off at that stage: with it on, those
        rows land (below).
      - 164 are WBX.
      - Only 12 are non-WBX plain cells, each within 2.05 (for example
        (D,8,4) ix_ext -1.05 -> -2.05).
    - w's 268 toward include 184 non-WBX plain cells: the relocation's
      -2s restored.
    - All three terms against batch55, 258 away: 208 WBX, 34 non-WBX INV
      (the early exit's ix_ext cells below) and 16 non-WBX plain cells,
      every one within 2.05.
    - w is KEPT: its source is Table 3's w/r, and its away cells are
      attributed (the then-absent early exit, A6's WBX columns).
  - **The early exit.**
    - The decimal INVERT rows land on the page: for example K INVERT
      (DU,16,4) ni_ext goes from +5.97 to -0.02.
    - Of the 76 away:
      - most are `_int_wbx` columns, which go to -9.1 (A6's WB XOVR
        timing);
      - the rest are ix_ext INVERT cells, which go to about -2.05. The
        page prints 16.07 there, 2 clocks over the signed direct column
        (14.0) and 4 over the unsigned (12.03); the model's indexed
        column is 2 over its direct one. The missing clocks are in the
        indexed path, not in the unit, so they are not attributed to this
        term.
    - The term is KEPT.
- `mkSauStepTb`: vectors 17-21. Injections, each in a frozen copy:
  - `sauStepCmpW := False` fails 18 and 20 (4 against 6 each);
  - `sauStepCmpEarly := False` fails 20 (10 against 6) and 21 (8 against
    2);
  - `sauStepCmpWLiteral := True` fails 18 (8 against 6);
  - nothing else fails.
- Decks: every K deck and both pins pass unchanged (vfl_decimal_compare,
  vfl_compare_field, vfl_compare_offset).
- MCP boot sections: every check passes, and the halt clocks are
  unchanged from step 2.
- Binary K is computed inline and does not reach the unit. Its rows did
  not move.

HALF (b), STEP 4 DONE 2026-11-26: DECIMAL SRD'S ROUND (`SauStRnd`, `sauRndPasses`)
- Sources:
  - Fig. 3.11.11 Part 2 (R23-9732 PDF 265; `sau_pau_spec.md`) draws the
    round as two cycles before the store loop: [TOF HK TON RSU] and [TOF
    RSU TON RND].
  - Table 3 (Vol. 1 printed p.3-7, PDF 25) charges SRD a pre-execution of
    3.0 us against ST's 1.8: 1.2 us, two 0.6 us cycles.
  - The two sources agree with each other and with eboxClocks' 4-clock
    `srdRound`.
- The decimal round (nonzero offset) is now a stepped request of two
  passes, and the row's SRD arm is R - 4 + u (`sauRowWithUnit`).
- No pin moves: `vfl_srd.strap` stays at CYCLES=1294 and the reproducer
  passes. No atlas page times SRD at a nonzero offset, so there is no
  atlas table.
- `mkSauStepTb` vector 22. Injection observed: `sauRndPasses := 1` fails
  22 alone (2 against 4).
- MCP boot sections: every check passes, and the halt clocks are
  unchanged from step 2.

HALF (b), STEP 5 DONE 2026-11-26: THE CONVERTERS (LCV, LTRCV, CV, DCV)
(`StretchVFL.bsv`'s `vflCvtFieldPasses`, `StretchSAU.bsv`'s `SauCvtSteps` /
`sauStepCvtAcc`, `sauRowWithUnit`'s converter arms):
- Source: Table 3 (Vol. 1 printed pp.3-8, 3-9, PDF 26-27, read in the
  image), in 0.6 us passes:

  | instruction | B-D | D-B |
  |---|---|---|
  | LCV | .6(x + u/8 + 1) | .6(x/y + t/4 + u/8 + 4) |
  | LTRCV | .6(x + 3), + .6(FLc/8 - 1) beyond 48 bits | .6(x/y + 16), + .6(t/8 - 1) beyond 48 bits |
  | CV | .6(s + u/8 + 1) | .6(s/4 + 1) |
  | DCV | .6(s + u/8 + 1), full word 63.0 us | .6(s/4 + 2) |

- `CvtReq` carries `SauCvtSteps {fixed, accS}`.
  - `fixed` holds the passes the FIELD decides (`vflCvtFieldPasses`).
  - With `accS`, the unit adds s from the source and, binary to decimal,
    u/8 from its result: the accumulator terms of CV and DCV.
  - The unit's time is max(2 x passes, the datapath's own clocks).
- The row's own part is taken out per class:
  - LCV and LTRCV: R - 2 x field passes + u.
  - CV and DCV: less the passes their equation counts at the accumulator
    the row was fitted to ("+1 at offset 20", PDF 113: s = 1, u/8 = 1),
    so that accumulator keeps the row's time and any other is charged
    its own s and u.
- **DCV D-B is NOT stepped from the data.** Its s/4 is held at the fitted
  1 (3 passes).
  - MEASURED: with the term on, the model's CHOSEN DCV D-B field (every
    digit from the offset to the left end) gives s/4 = 6 at the atlas's
    first DCV (the accumulator reads 0x100000). Each repetition then
    re-reads the previous binary result as BCD, so the operand grows: a
    trace of PDF 139 (D,16,4) shows v growing from 0x100000 to
    0xbc48e3997634329059a98000000 over twelve repetitions.
  - PDF 139 and 166 print a flat 18 clocks at every field. The term
    moved all 96 of those cells by +55.8 clocks.
  - Either the CHOSEN field or the term's reading is wrong. Which is
    OPEN; nothing attributes the excess elsewhere.
- Atlas, the converter pages (PDF 136-139, 163-166, 186, 187; 2,000
  cases): against batch55, within 1 1,076 -> 1,076, within 3 1,408 ->
  1,408, 0 toward, 0 away. Every atlas converter cell is at the operand
  its row was fitted to, so nothing moves by construction. The steps
  show off the atlas.
- Pins and decks:
  - `vfl_dcv.strap` CYCLES 1027 -> 1440, re-pinned. Its B-D DCVs convert
    up to 80 significant bits (10^24) and now take their s and u. The
    cause is MEASURED: `sauStepCvtAcc := False` gives 1027 again, with
    every value check passing.
  - `cwf_df_fetch_type.strap` CYCLES 6110 -> 6164, re-pinned after the
    first full suite run caught it. The switch's terms reach only the CV
    and DCV B-D requests (the only ones carrying `accS`), and the deck
    has one CV(BU) and one DCV(B); which of the two takes how much was
    not traced. The cause is MEASURED: `sauStepCvtAcc := False` gives
    6110 / 581 again, with every check passing.
  - `vfl_convert.strap` (CV and LTRCV, MCP's time conversion) has no
    cycle pin. It now reads 616 (598 at batch55) and passes.
- `mkSauStepTb` vectors 23-27 (conversions, compared on r and clocks).
  Injections observed:
  - `sauStepCvtAcc := False` fails 24 (6 against 26), 25 (4 against 10)
    and 26 (4 against 6);
  - the field term ignored (`rg_cnp` set to 1 + s instead of `fixed` +
    s) fails 26 (4 against 6) and 27 (6 against 22);
  - nothing else fails.
  - Vector 23 does not discriminate (the datapath floor).
  - No check sees `vflCvtFieldPasses`' formula THROUGH THE CORE. The
    atlas cancels it by construction, and no deck pin moves with it. The unit
  still supports a D-B `accS` (vector 26); only the core's DCV D-B
  request leaves it off.
- MCP boot sections: every check passes. The halt clocks MOVE:

  | section | batch55 | `sauStepCvtAcc` off (measured before DCV D-B's `fixed` went 2 -> 3) | final |
  |---|---|---|---|
  | boot | 6,321,488 | 6,321,488 | 6,321,488 |
  | decode | 6,304,298 | 6,304,298 | 6,304,298 |
  | assign | 6,322,787 | 6,322,787 | 6,322,807 |
  | past-move | 6,339,189 | 6,339,195 | 6,339,215 |
  | p1deck | 6,734,524 | 6,734,452 | 6,734,492 |

  - Steps 2-4 leave every MCP halt clock unchanged, so the moves are the
    converters'.
  - The accumulator terms account for the difference between the switch-
    off column and the final one: assign +20, past-move +20, p1deck +40.
  - NOT ATTRIBUTED: the moves that remain with the switch off, past-move
    +6 (memory reads -2) and p1deck -72.
    - LCV and LTRCV cancel by construction at u = 2 x passes. So those
      moves are not the field term as such, unless the datapath floor
      (max(2 x passes, the box's clocks)) exceeds the passes there.
    - MEASURED 2026-11-26, after the suite: with `boxOwnClocks` gated
      back to `boxKind == 1` (converters stepped but not unit-owned;
      reverted, no diff), assign 6,322,787 and p1deck 6,734,524 return
      to batch55.
      - So p1deck's -72 is the unit-owned charge route itself. A `sauOwn`
        instruction is charged `sauRowWithUnit` instead of the level
        path's budget against `boxK`, and drops `boxX`. This is a
        mechanism, not a sourced time.
    - Past-move stays at 6,339,195 (reads 599,502) with the gate back.
      Its +6 / -2 is outside that route and is OPEN.
  - A trace of the assign section shows seven LCVs (9 field passes, no
    accumulator term) and three CV / DCV B-D. Two of the B-D convert 34:
    s = 6 bits, u/8 = 1, so 8 passes against the fitted 3, +10 clocks
    each. That is assign's +20 exactly.
  - Past-move's memory reads go 599,504 -> 599,502.

HALF (b), WHAT IS LEFT AFTER STEP 5 (2026-11-26). This supersedes the
"LEFT for (b)" line under step 1.
- Every class the plan named now steps in mkSAU: the adds (step 1), the
  M+ family (2), the K family (3), SRD's round (4) and the converters (5).
- BINARY M+, M+MG, M+1 and K are computed inline and do not reach the
  unit. Their INVERT rows keep their residuals.
- OPEN, undiagnosed:
  - step 1's one-byte hold shift;
  - M+'s unsigned INVERT half way (the alternating repetitions) and M+
    (DU,64,4) INVERT at +17;
  - M+1's complement on PDF 153's internal columns (the CHOSEN operand);
  - the K ix_ext INVERT cells at -2 (the indexed path);
  - DCV D-B's s/4 against the CHOSEN field (step 5);
  - MCP past-move's +6 clocks / -2 reads from the converter patch,
    outside the unit-owned route (step 5);
  - the unit-owned route's own effect on p1deck (-72), a mechanism with
    no sourced time (step 5);
  - the WB XOVR columns, which are A6's.
- NOT RE-MEASURED:
  - mkSAU's F1 area;
  - the full VFL atlas in one run (each step measured its own pages);
  - z through the core (`sauStepZ` still moves no pinned deck).
- The byte-wide datapath (F1) remains. The multiplier terms are A4's.

**A4. `mkPAU`, the parallel arithmetic unit.**
- `mkFpBox` and `mkDivBox` are absorbed into one unit with its A/B and
  C/D registers (Buchholz §14.4; CE 3.8.x).
- The open decision "one parallel-unit multiplier, not two"
  (`NEXT.md`, 2026-11-19) is settled here from the charts.
- Also from the stepping: `*+`'s sum (the −28 tail), COMPARE, and the
  square root (`NEXT.md` "THE FP BOX'S REMAINING CLASSES").
- Exit: the FP pages hold or improve on today's 76.8% within 1 clock,
  and `*+` / `D+` meet the rule.

*A4 record, 2026-11-26.*

- **Step 1, RELOCATION (done).** `mkPAU` (`bsv/StretchPAU.bsv`) is
  one `(* synthesize *)` module with one `request(PauReq)`, one
  `responseReady` and one `response` (`PauRsp`, tagged FP or divide).
  It holds the FP class (mkFpBox's multiply passes and the add's
  one-clock datapath) and the divide class (mkDivBox's restoring
  steps and the 7030 reduction-loop walk).
  - Registers: `rg_ab` (96 bits, the "AB 12-107" span) is the
    multiply's product register and the divide's dividend/quotient
    register. `rg_cd` (48 bits, "C 12-59") is the multiplicand and
    the divisor. Both are shared by the two classes (Buchholz §14.4
    p.208, PDF 233; `sau_pau_spec.md` §2 item 1).
  - The FP request clears a pending divide's walk. Two separate boxes
    never had to.
  - Every class steps exactly as its old box did.
  - `mkEBox` asks one `pau` where it asked two boxes. These are the
    only `StretchExecute.bsv` lines touched.
  - `StretchFpBox.bsv` and `StretchDivBox.bsv` were removed with
    `git rm` (owner approval, 2026-11-25). Their headers are kept
    inside StretchPAU.bsv under their own headings, and the docs'
    pointers now read "StretchPAU.bsv (was ...)".
  - Verified:
    - The unit benches pass: `mkPauFpTb` (the old mkFpBoxTb vectors),
      `mkPauDivTb` and `mkFpDivSketchTb` (the old mkDivBox benches),
      47 checks in all.
    - The NEW `mkPauMixTb` passes 7/7. It runs the classes back to
      back with a stale-register order, and its vector 6 is a divide
      abandoned two clocks in.
    - Its injections were observed:
      - P (the FP request not clearing the walk): mix 6 alone fails
        (22 clocks, want 4).
      - Q (the divide not clearing the remainder): mix 3 fails, as do
        mkPauDivTb 1, 4-8 and 10-12.
    - The full suite is GREEN (2026-11-26). Its only FAIL lines are the
      two expected `UNREPRODUCED` p359 ones.
    - All 386 HALTREPORT lines are identical, in order, to a GREEN run
      of the base (e9c4b96b).
    - The FP atlas (PDF 42-101, 9,406 cases) at the base is 76.8% /
      94.3% within 1 / 3, which is the plan's baseline reproduced.
    - The relocated tree's own atlas was not run, to save machine time.
      What stands in for it is the step-3 tree's atlas: that tree
      contains the relocation, and on it every one of the 9,086 cells
      off the `*+` pages has a model time identical to the base (largest
      difference 0.0).
- **Step 2, ONE MULTIPLIER OR TWO: ONE (settled from the sources).**
  The sources were re-read for A4, and the answer is one multiplier,
  with the divider shared the same way. Decision 3 below and
  `sau_pau_spec.md` §6 already recorded it. The sources:
  - Buchholz §14.4, printed p.208 (PDF 233, text layer): "a parallel
    unit for floating-point operations and a serial unit for
    variable-field-length operations"; "The two units use the same
    arithmetic registers"; and "variable-field-length binary multiply
    and divide operations are performed by the parallel unit".
  - Buchholz Fig. 14.7, printed p.210 (PDF 235): one multiplier
    ("12 bits of the multiplier are handled in one cycle").
  - R23-9732 Fig. 3.8.18, printed 8-22 (PDF 242, left; the page is
    dated 2/1/62). Re-read on the page image 2026-11-26: "IDENTICAL TO
    FLOATING POINT MULTIPLY BETWEEN THESE POINTS FOR BOTH SAU MULTIPLY
    AND MULTIPLY AND ADD", "A CHECKER RETURNS CONTROL TO SAU", "SAU
    RESUMES CONTROL (BEGINS ADDITION)".
  - R23-9732 Figs. 3.11.1 (PDF 255) and 3.11.10 (PDF 264): the SAU
    waits for the PAU to multiply and transfer the result to AB.
    Fig. 3.11.8 (PDF 262) is the VFL divide's "PAU START VFL DIVIDE",
    and 3.8.19 gives "REDUCTION CYCLES JUST LIKE FP".
  - What it means for the model:
    - FP `*`/`D*`/`*+` and both divides are now in `mkPAU` (step 1).
    - The VFL binary multiply is still mkSAU's `rl_mul`
      (StretchSAU.bsv). Moving it into `mkPAU` changes mkSAU's
      internals, which this item was told to leave alone, so it is
      left OPEN as the one remaining piece of "one multiplier".
    - The move is SAU byte assembly, then a PAU request, then an SAU
      unload, which is the shape the VFL divide already has.
    - It changes no time while only one instruction is in the E-box.
- **Step 3, STEPPING `*+`'s SUM (done; the plain add measured, held
  off).** `*+` is now one chained `FpMulAdd` request: four multiply
  passes, then an add pass on `rg_ab`'s product (`pauChainMulAdd`).
  The answers are unchanged; `mkPauStepTb` checks them bit for bit
  against the arm's old `fpAddDouble`.
  - Table 2's `*+` execution terms (printed p.3-4, PDF 22) come from
    that pass's own counts and are charged through `fpExtra` and
    `mkEBox.boxCharge`, the divide's route:
    - "1 cycle for each additional pre-shift of 4" (`pauMaPreshift`);
    - "2 cycles for each additional norm. of 6" (`pauMaNorm`);
    - "2 cycles if recomplement is necessary" (`pauMaRecomp`).
  - A further term is CHARTED but OFF: Fig. 3.8.13's "IF ACCUMULATOR
    EXPONENT IS SMALLER USE THIS TIMING", three periods
    (`pauMaAccSmaller`). That path is the accumulator going through the
    pre-shifter, which Table 2's pre-shift term already charges. The
    chart's periods are not Table 2's cycles, and the only cells it
    moves are moved away (below).
  - Atlas, PDF 57/88 (`*+`, 320 cells), one term at a time:

    | terms on | `*+` within 1 | within 3 | median | the cells that move |
    |---|---|---|---|---|
    | none (base; chain on is within 0.05 of it everywhere) | 23.8% | 88.8% | -1.00 | |
    | + pre-shift | 25.0% | 98.8% | -1.00 | 40 toward, 0 away |
    | + normalization | 25.0% | 98.8% | -1.00 | NEG `int` 43.0 -> 63.0 (printed 56) |
    | + recomplement (shipped) | 25.0% | 98.8% | -1.00 | NEG `int` 63.0 -> 65.0 |
    | + acc-smaller (not shipped) | 26.2%* | 98.8% | -1.00 | NEG `int` 65.0 -> 68.0, away |

    \* Only the four NEG `int` cells differ in charge from the row
    above. The other four of the 84 cross the within-1 line by
    run-to-run noise: cells sit at -1.000 +- 0.001, and the line is
    exactly 1.

  - WHY THE PRE-SHIFT TERM MOVES THE NORMALIZED ROWS (worked, not
    fitted):
    - The atlas runs 10,000 `*+` into one accumulator (BODY_COPIES x
      LOOP_COUNT), so the accumulator counts 1, 2, 3, ... The product
      1 x 1 is .01 x 2^2, unnormalized (p.99), so the shift is
      e(acc) - 2.
    - ceil((s-3)/4) is 1 for acc in [32, 512), 2 for [512, 8192) and 3
      for [8192, 10001]. The mean is (480 + 2 x 7680 + 3 x 1809) /
      10000 = 2.13 clocks, which is the printed (N) - (U) difference
      exactly (7.24 us - 6.60 us = 24.13 - 22.00 clocks). The model
      moves 21.00 -> 23.13.
    - (U) does not move, and neither does IBM's: an unnormalized sum
      loses its carry (the LC indicator), so the exponent stays at 2.
    - Reading "each additional ... of 4" as a floor gives 1.57 and
      misses this, so the ceiling is kept.
  - WHAT REMAINS on `*+`:
    - Every ext/ibox row is -1.00. That is Table 2's "1 cycle if
      immediate next operation is floating point". The model charges
      this term on NO instruction: the D* and `/` calibrations carry a
      removal clock where it would be (NEXT.md "FP DIVIDE TIME"). It
      is recorded, not built: charged on `*+` alone, the same term
      would contradict D+/DL/D*, whose cells already sit at 0 without
      it.
    - The −28 tail is PDF 88's NEG `int` cells. Their internal operand
      `$R` is a CHOSEN set-up inside the accumulator's low half, so
      NEG `*+` cancels to a residue and each later add aligns it 62
      places and normalizes it back. With the three shipped terms the
      tail is +9 (65 against 56); it is not resolved.
    - FIXED 2026-11-26 (it was OPEN, found after the green run): the
      recomplement test on exact cancellation.
      - Table 2 Note 1 (printed p.3-6, PDF 24; `spec_timing.md`):
        "Recomplementing will only occur if the complemented (following
        pre-shift) fraction is larger in magnitude than unshifted
        fraction."
      - `fpBoxAddSumR`'s `recomp = sub && t[96] == 0` was also true when
        the two magnitudes are EQUAL, so an exact cancellation was
        charged 2 clocks that the note excludes. It is now
        `recomp = sub && t[96] == 0 && d.fb != fsh`. The sum is unchanged
        (~t, zero either way).
      - Bench: `mkPauStepTb` vector 10, acc -(.01 x 2^2) + 1 x 1, extra
        0, sum zero. With the old test, step 10 alone fails
        ("fpExtra = 2, want 0") and the other four PAU benches pass;
        reverted by the exact inverse edit.
      - Decks: the six `*+` decks of the table below (F216B/C/D,
        F219T-Y, Buchholz B.3, Problem 3.6) were run with and without
        the fix under STRETCH_HALT_REPORT=1. No halt moves (790, 400,
        836, 881, 986, 762 both ways), so no pin moves.
      - Suite on 3d410ee3: GREEN (only the two expected `UNREPRODUCED`
        p359 FAIL lines); 386 HALTREPORT lines identical to batch58's.
        `mkPauStepTb` is in the suite ("PAU STEPPING"), so vector 10 is
        under regression.
      - Atlas (PDF 42-101, 9,406 cells, its own build-atlas, run before and
        after on the same tree): 76.8% / 94.6% within 1 / 3 both ways
        (7,226 / 8,898 cells; the before run reproduces A4's step-3 figure
        exactly). Compared cell by cell, exactly 8 cells move, all PDF 57
        NEG `*+` ext columns ((N), A(N), (U), A(U), ni and ix), each by
        -0.0002 clock: the one exact cancellation in 10,000 adds, 2
        clocks / 10,000. Every other model time is identical.
  - **`*+` and the rule for done (item 2): HALF MET.**
    - Within 3 is met: 98.8%, against 88.8% before.
    - The median MISSES by 0.0014. It is -1.0014 before and after,
      printed -1.00 to two places, and the rule's test is |median| <= 1.
    - The missing clock is the uncharged "1 cycle if immediate next
      operation is floating point" (above). Charging it would put the
      median at 0, but it is not built, for the reason given there.
  - **Whole FP atlas, PDF 42-101, 9,406 cells:**
    - before: 76.8% within 1 (7,222), 94.3% within 3 (8,866);
    - after: 76.8% within 1 (7,226), 94.6% within 3 (8,898).
    - Only the 320 `*+` cells can move, because pauAddStep is off and a
      plain add's fpExtra is then 0.
  - **The plain add's terms (`pauAddStep`; also the forced zero,
    `pauAddForcedZero`, Table 2 printed p.3-3, PDF 21), measured and
    held OFF.** Over the `*+` step, the whole atlas goes from 76.8% to
    77.3% within 1 and from 94.6% to 95.1% within 3.
    - Toward:
      - D+: 81.2% -> 88.8% within 1, 98.8% -> 100% within 3.
      - D+'s −37 tail (PDF 74/78 NEG `int`, 13.0 -> 49.99 against the
        printed 50.03) is reproduced exactly, by 15 + 20 + 2 under the
        ceiling reading.
      - `+`: 89.1% -> 91.6% within 1.
    - Away (274 cells in all):
      - M+ / M+MG already run long (median +0.78, for a reason in the
        store path rather than this unit), and their median goes to
        +0.82 / +2.69.
      - +MG's NEG rows go from -1.0 to +3.0. The forced-zero and
        recomplement terms are the candidates; this was not traced.
    - It waits for the M+ store path. D+ already meets the rule
      (median -0.02, 98.8% within 3).
  - **Suite: GREEN** (2026-11-26). The only FAIL lines are the two
    expected `UNREPRODUCED` p359 ones, and no pin moved. Six
    STRETCH_HALT_REPORT halts moved, of 386; every other halt is
    identical, in order, to the base.
    - Each moved deck was re-run in a scratch copy:
      - (A) with every step-3 switch off (pauChainMulAdd and pauMa*),
        which gives every base value back;
      - (B) with the chain on and the terms off.
    - Each deck header records its own:

    | deck | base | (A) | (B) | shipped | cause |
    |---|---|---|---|---|---|
    | F216B | 774 | 774 | 790 | 790 | the chain |
    | F216C | 399 | 399 | 399 | 400 | the terms |
    | F216D | 834 | 834 | 836 | 836 | the chain |
    | F219T-Y | 867 | 867 | 867 | 881 | the terms |
    | Buchholz B.3 | 980 | 980 | 986 | 986 | the chain |
    | Problem 3.6 | 480 | 480 | 480 | 762 | the terms |

    - The chain's add pass makes the unit answer `*+` in 5 clocks, not
      4. Box clocks come off the budget, so the cost shows only in the
      hold behind a `*+`. That is the open hold-cost mechanism (NEXT.md
      "ONE PARALLEL-UNIT MULTIPLIER"), not a sourced time.
    - Problem 3.6's +282: its accumulator holds 2^80, and each of its
      sixteen `*+` aligns a small product about 75 places, 18 Table 2
      cycles each.
  - Unit bench `mkPauStepTb`, 10 vectors (11 since the exact-cancellation
    fix) (`tests/run_paustep_test.sh`):
    - literal clocks: 5 chained, 4 when the preparation answers, 1 for
      a plain add;
    - literal terms.
    - Each switch was injected in a scratch copy, and each failed
      exactly the vectors recorded in its header. mkPauFpTb,
      mkPauDivTb, mkFpDivSketchTb and mkPauMixTb passed every time.
- **COMPARE and the SQUARE ROOT: left undone, with the reasons.**
  - COMPARE (K, KMG, KR, KMGR) already meets the rule: 96-98% within
    1, 100% within 3, median 0.00. The atlas's operands have exponents
    +1 and -1 (`atlas_oracle.py` FP_BLOCKS), so their difference is at
    most 2, under Table 2's "pre shift <= 3", and nothing an unchanged
    compare does adds a term.
    Moving `fpCompare` into the unit is structure with no measurable
    time, and is left for the E-box arm work.
  - SRT meets the rule (60.0% within 1, 100% within 3). Fig. 3.8.10
    gives no countable time. Table 2's 2 + 106 is already charged, and
    its "+1 if begun on a B pulse" is a phase the model does not track.

**A5. `ebusy` becomes response readiness; the look-ahead's `Whole`
entries split** (`ebox_roadmap.md` steps 5 and 7).
- The look-ahead holds a level per PART of an instruction, as G1.1
  says ("a level is a PART of an instruction").
- `headReady` waits on the units' `responseReady`, not a counter.
- Exit: `ebusy` has 0 hits. The §1c-audit "expensive datapath" row
  matches.

*A5 record, 2026-11-26.*

- **Step 1, `ebusy` INTO THE UNITS (done, behaviour-preserving).**
  - The census first. `ebusy` was charged in two places only:
    - `rl_au_remove`: a branch level's Blosk fig.10 `2 * 6`, or the whole
      `eboxClocks` row for a level that completes at removal (no unit
      runs for it);
    - `rl_exec_resume`, a look-ahead level completing after a read or a
      unit: the row less the unit's clocks (`budget - boxK`), or for a
      stepped SAU add the row's fixed part (`sauRowWithUnit - u`).
    So the BOXED instructions already wait on `responseReady` for the
    part a unit steps (the level is held in `mkEBox` and `headReady`
    has `!ebox.busy()`); what `ebusy` counted after the answer is the
    part no unit steps yet, and for the unboxed paths the whole row.
  - Now: `mkSAU` and `mkPAU` each have a TERMINATION (`terminate(n)`,
    `holdTerm()`, `terminated()`, StretchSAU.bsv / StretchPAU.bsv, the
    interface note). `mkEBox.terminate(fp, n)` hands the clocks owed to
    `mkPAU` for a floating-point instruction and to `mkSAU` for every
    other one (CHOSEN: while the head waits on both units, which unit
    holds the time moves no clock). `headReady` waits on
    `ebox.unitsTerminated()`. `ebusy`, its `eb` decrement and its eleven
    writes are gone: 0 hits in `bsv/` (the history comments name it
    "the E-box countdown").
  - THE ONE NON-OBVIOUS RULE KEPT: `ebusy` counted down only in a clock
    in which an instruction-unit arm fired. With a crossing store's tail
    parked (`st.storeTailPending()` alone in `busyXfer`) no arm fires, so
    it stood still. The units' count is held the same way: each arm
    sends `eArm`, and in the clock after one with no arm `rl_term_hold`
    holds both units (the count is stored as n + 1 so that the read after
    the units' own decrement sees what `ebusy` held).
  - Verified:
    - SHADOW RUN: the new readiness beside `ebusy`, with a rule printing
      `FAIL A5 TRIPWIRE` on any clock where `ebusy == 0` and
      `unitsTerminated()` differ. The suite, run in a scratch copy of
      bsv/*.bsv, decks, strap and tests: 0 tripwire lines over 381
      HALTREPORT programs. (The copy lacked bsv/'s non-.bsv files and
      docs/, so the MCP, host-tape, smoke and OCR sections failed to
      build there; they are covered by the real run below.)
    - The tripwire is discriminating: on the SHADOW build, with
      `rl_term_hold` disabled (`False &&` in its guard), the crossing-store
      decks printed it (vfl_crossing_store, cm_crossing_field,
      vfl_cross_tomemory; the clock lists were cut by the probe's own
      `head -8` and are not recorded). That build is gone.
    - INJECTIONS ON THE SHIPPED TREE (1c140c22, in the worktree, each
      reverted by the inverse edit, `git status` clean after), six decks
      with their full run_tests.sh arguments:

      | deck | base | hold off (`rl_term_hold (False && ...)`) | count n, not n + 1 |
      |---|---|---|---|
      | vfl_crossing_store | 401 | 396 | 388 |
      | cm_crossing_field | 329 | 324 | 323 |
      | vfl_cross_tomemory | 1193 | 1193 | 1190 |
      | vfl_cross_storewait (`CYCLES=283+-0`) | 283 | 283 | 279, **FAIL** |
      | Buchholz B.3 | 986 | 986 | 986 |
      | Problem 3.6 | 762 | 762 | 729 |

      - Hold off: NO suite check fails on these decks; only the
        HALTREPORT comparison with the base sees it (-5 on two decks).
        So the hold is guarded by the HALTREPORT diff, not by a pin.
      - Off by one: the storewait CYCLES pin fails ("cycles = 279, want
        283 +- 0") and every deck that retires a level moves.
    - The six `*+` decks: halts identical (790, 400, 836, 881, 986, 762).
    - Full suite on the committed tree (1c140c22): GREEN, only the two
      expected `UNREPRODUCED` p359 FAIL lines; all 386 HALTREPORT lines
      identical, in order, to batch58's GREEN run (the base of this
      branch, the same stretch/ tree as the Step 0 run, also identical).
- **Exit, measured honestly: `ebusy` has 0 hits; the "expensive datapath"
  row does NOT yet fully match.** Piccolo's boxes own their whole
  multi-cycle time. Here the units own it as two parts: the stepped part
  (passes, reduction loops) and a termination count that is still the
  timing table's remainder. The roadmap's own wording ("Countdowns
  remain only where the machinery is not yet modelled", step 5) is what
  this is; the count now lives in the unit that will step it. The
  §1c-audit row is updated to say so.
- **WHAT IS LEFT OF A5, in order:**
  1. Unboxed paths into the units. Every instruction that completes at
     removal (`eboxClocks` row, no unit) and the branch level's 12 are
     pure termination counts. Each family moves when its unit steps it:
     the connectives and VFL logic into mkSAU's passes, as A3 did the
     adds; the plain FP add's terms are measured in A4 and held off
     (`pauAddStep`).
     **PART 4, 2026-11-27: THE CENSUS, AND A MEASURED STOP. Nothing moved.**
     - THE CENSUS. Only E-box-class levels (VflInt, Connective, Fp) and
       branch levels reach removal. A level is charged its WHOLE timing
       row as a termination, with no unit request, at one of two sites:
       `rl_au_remove` (the operand was in the level) or `rl_exec_resume`'s
       look-ahead branch with `boxK == 0` and `sauOwn` Invalid (the
       instruction bailed for a read first: a crossing field, a
       read-modify-write, a progressive refill). The time goes to mkPAU
       for FP and to mkSAU for the rest. Row sources: VFL and connective
       rows are Perf. Char. Vol. 1 Table 3 with the Vol. 2 atlas fits
       (StretchTiming `eboxClocks`); FP rows are Table 2's minimum,
       printed pp.3-3 to 3-5 (PDF 21-23); the branch level is Blosk
       fig.10's `2 * 6`.

       | family | unit | path today | clock source |
       |---|---|---|---|
       | C, CT, CM (every radix and byte size) | SAU | whole row, no request | `eboxClocks` Connective arm |
       | VFL binary L, LWF | SAU | whole row | Table 3 / atlas, `12 + 2b` |
       | VFL ST (binary; decimal without a round), SRD binary, decimal SRD with offset 0 | SAU | whole row | `18 + 2b` / `21 + b` |
       | VFL binary M+, M+MG, M+1 | SAU | whole row | same row; M+1 `21`/`22` |
       | VFL binary K, KE, KR, KF, KFE, KFR; decimal K decided at the signs (`skipCmp`) | SAU | whole row | `10 + 2b` / `8 + 2b`, immediate form |
       | VFL LFT, LTRS, and decimal `*`, `*+`, `/` (the LTRS action) | SAU | whole row | `44`/`66` (+16 over 48 bits) |
       | branch level (indicator branch's guess) | SAU | whole 12 | Blosk fig.10 |
       | FP L, LWF, DL, DLWF, LFT, K, KMG, KR, KMGR, E+ | PAU | whole row | Table 2 |
       | FP store class: ST, SRD, SLO, SHF, E+I, SRT (108) | PAU | whole row | Table 2 |
       | FP adds with an early answer (`viaDp` False: +, +MG, M+, M+MG, D+, D+MG, F+) | PAU | whole row | Table 2 |

       Already through a unit, for contrast. STEPPED (the unit owns its
       passes; the row's fixed part terminates, `sauRowWithUnit`): `+`/`+MG`
       in both radices; decimal L/LWF, the M+ family, the K family, SRD's
       round; LCV, LTRCV, CV, DCV. UNSTEPPED (the row less the unit's
       clocks, `budget - boxK`): VFL binary `*`, `*+` (mkSAU's
       multiplier), `/` (mkPAU's divider); FP `*`, `D*`, `*+`, the adds
       with `viaDp` (mkPAU, `boxCharge` adds Table 2's data terms), `/`,
       `R/`, `D/`.
       Frequencies on MCP's own bootstrap (`run_mcp_boot.sh`, a scratch
       build printing at the two charge sites): 98,507 branch levels; C
       931, CT 307, CM 317; VFL L 413, ST 304, K 40, KF 416, M+1 59, M+ and M+MG 12. No
       FP instruction.
     - THE MEASUREMENT. The only request/response the units have is the
       NeedBox hold: the removal clock sends the request and holds the
       level, and `rl_exec_resume` completes it when the unit answers,
       charging the row less the unit's clocks. A one-clock unit therefore
       keeps each instruction's total. What it changes:
       - the level retires a clock later;
       - the resume takes an arm clock;
       - the writes and indicators land a clock later.
       The binary add's move into mkDecBox (`microarchitecture_plan.md`
       §1c 5e stage 3) moved nine halt clocks the same way. Measured here,
       in a scratch copy only (never committed), with a void box kind 5
       that answers in the next clock, RELEASED like the other boxes
       (`boxReleases`; release-off was not run). Each probe built from
       f125d436:
       - PROBE 1, all three connectives: `cm_adjacent_offsets` 527 -> 528,
         `vfl_cross_tomemory` 1194 (its base is not in the suite log: the
         `tail -20` window drops its HALTREPORT; 1193 at 1c140c22, the A5
         table). Both have CM and no C or CT. Ten other decks identical
         (`cm_crossing_field`, `connective_counts`, `connective_byte_size`,
         the crossing-store decks, the three `*_box_release` decks,
         `fp_mplus_ds_not_df`, `fp_to_memory_laar`).
       - PROBE 1', C and CT only (CM at removal): `connective_counts` 514
         and `connective_byte_size` 491 identical, but MCP's bootstrap
         6,321,488 -> **6,321,529 (+41)**. MCP's HALTREPORT is not among
         the suite's 388 lines (the same window), so the suite would have
         passed this move. A real C/CT move was then written in the
         worktree (mkSAU logic class `SauLogic`, one clock, with three
         mkSauMixTb vectors, which passed), and DISCARDED before its core build finished: it is
         the probe's timing. The patch was kept outside the repo only.
       - PROBE 2, connectives at removal again, every VFL and every FP
         instruction that completes with no unit (the census rows above)
         through the same hold: six of ten decks move, two pins FAIL.
         `vfl_crossing_store` 401 -> 402, `connective_counts` 514 -> 515
         (its L and ST), `vfl_cross_storewait` 283 -> 285 (**FAIL**,
         `CYCLES=283+-0`), `fp_to_memory_laar` 786 -> 782 (**FAIL**,
         `CYCLES=786+-0`), Buchholz B.1 129 -> 130, Problem 3.6 762 -> 763.
         Unchanged: `fp_mplus_ds_not_df` 1056, `dec_box_release` 868, F216B
         790, Buchholz B.3 986. MCP's bootstrap 6,321,488 -> 6,321,803 (+315).
     - SO NO FAMILY MOVES IN THIS PART. Two other shapes were considered
       and not taken:
       - The unit DERIVING the count from a typed request while the
         datapath and the commit stay at removal. `laarRetire` and
         `eboxDoneAt` need the number in the removal clock, so the core
         would compute it anyway. That is a relocation of `eboxClocks`,
         not a request/response.
       - A combinational value method, the datapath in the unit with no
         hold. That is Piccolo's single-cycle ALU, which stays a stage
         function; it is not a box.
       What a move needs first is a SOURCED reason for the clock it costs.
       Candidates: the serial unit's own start-up, or the level's release
       timing (Buchholz §15.5's arithmetic-bus counter). With that, the
       hold becomes a timing change with a source, like A6's.
  2. The termination's rule-of-arms hold. Removing it is a TIMING change
     (a crossing store's E-box time one clock shorter when nothing else
     is pending: -5 on vfl_crossing_store and cm_crossing_field, above); measure it on the WB XOVR atlas columns (PDF 143-169)
     with A6, not here.
  3. Roadmap step 7, the `Whole` split. NOT STARTED in this session, and
     it is not a behaviour-preserving step: Table A-2's levels are parts
     (`spec_lookahead.md` §5: a VFL ST takes 3 levels, M+ crossing with
     progressive indexing 6 in a ring of 4), so level occupancy and
     look-ahead pins move. What §5 says: the E-box must consume a
     sequence of parts, not one `di` (`execute()`'s signature is the
     obstacle it names), and of its two allocation shapes it leaves the
     choice "not settled", warning that shape 2 deadlocks on six levels.
     PROPOSAL (this session's, not a source's): (a) the part sequence
     first; (b) one-at-a-time allocation with a residual count (shape
     1); (c) start with the one-level FP operations (Table A-2: one
     level, op + opnd -- not `*+`, M+, LFT or D/, which take two), then
     the two-level FP ones, then VFL (2-3, doubled on a crossing). Whether
     the one-level FP step is time-neutral is unmeasured; each step
     records the pins it moves.
     **STARTED 2026-11-27, three behaviour-preserving sub-steps, then a
     measured stop:**
     - (A) DISPATCH NO LONGER READS `kind`. The three readers of `kind ==
       LaStore` (headReady, lveBehindStore, headStore) meant "the I-box's
       own store level, retire without the E-box"; they read a new
       LaLevel field `ibox` instead. Without this, labelling an FP ST
       level "store" (Table A-2) would send it to rl_store_retire
       unexecuted. `kind` is now descriptive only.
     - (B) THE PART SEQUENCE AS DATA: `laParts(di, crosses, progressive)`
       (bsv/StretchLaParts.bsv) gives an instruction's Table A-2 levels
       from the E-box sheet (printed A-12, PDF 71, read from the page
       image) with the sheet's crossing and progressive note, Invalid for
       the I-box sheets and for codes the sheet has no row for (VFL binary
       /). New kinds appended: LaOpOpnd, LaOpCount, LaCft, LaLaop.
       mkLaPartsTb: 24 literal vectors, among them M+ crossing with
       progressive indexing = 6 (Buchholz printed p.246, PDF 271). Six
       injections, each failing only its predicted vectors (bench header).
       Readings and inferences are labelled in the file (D* as `*`; VFL M+
       in the three-level row by Buchholz; the order of doubled parts and
       of the IX Rec. level).
     - (C) ONE-LEVEL INSTRUCTIONS GET THEIR KIND. An instruction laParts
       gives one level (FP op + opnd, op + count, the FP store class) is
       loaded as that level (`kind` LaOpOpnd / LaOpCount / LaStore); the
       rest stay `Whole`. PreparedExec gained `crosses` for the call.
       Deck check (scratch copy, STRETCH_HALT_REPORT=1): ten FP, I-box
       store and crossing decks, halts identical to the batch59 base.
     - (D) STOP: TWO-LEVEL FP IS NOT BEHAVIOUR-PRESERVING. Measured in a
       scratch copy only, never committed: a two-level FP instruction (M+,
       M+MG, LFT, D/: op + opnd / store; `*+`: op + opnd / C($FT)) holding
       a second ring slot while its level is resident (every `la.count()`
       capacity test counting it). Of 20 decks, four move:
       F216B 790 -> 811, Buchholz B.3 986 -> 1026, Problem 3.6 762 -> 763,
       fp_to_memory_laar 786 -> 781 (its `CYCLES=786+-0` pin FAILS);
       F204B, F206A, F215C, F216C/D, F217A, F219T-Y and the ten decks of
       (C) do not. CAUSE: the second slot is a ring level the I-box can no
       longer load into; the experiment changes only the capacity tests,
       so every move is a level load (E-box, branch guess or I-box store
       level) made later. Which load moves the three slower decks, and
       why fp_to_memory_laar gets FASTER by 5, were not traced clock by
       clock. Nothing re-pinned: whether the
       store/C($FT) level frees at the store or with its op level, and
       when it is allocated, are not on any page read here (Table A-2
       gives occupancy, not timing). The MCP boot check was not run on it.
     - (D) TRACED AND SOURCED, 2026-11-27 (part 3; docs only, no timing
       change).
       - The trace is in `ebox_roadmap.md` step 7. The three slower decks
         share one mechanism: a `*+` refused a fifth slot (1 + LFT 2 +
         `*+` 2) loads late, and so does its operand fetch.
       - fp_to_memory_laar's -5 is an artefact: StretchStorage memCtl
         serves look-ahead fetches by ring slot, not age. In the base, one
         LFT's read is starved by three younger ones. D, holding fewer
         levels, avoids that by accident.
       - The sources are in `spec_lookahead.md` §5, "WHEN A TWO-LEVEL
         INSTRUCTION'S SECOND LEVEL IS TAKEN AND FREED". Each level is
         loaded on its own, and the op level frees at the ABC. The store
         level stays until its word is sent (Buchholz Fig 15.10; CE Fig
         3.2.25; RefMan p.9), which is also true of ST's single level.
       - So D is not the sourced rule. The sourced rule lacks two numbers
         (the FP second load's clock, the store level's hold), and it is
         not implemented.
       - Open candidates, each a timing change needing its own measure:
         (i) age-ordered look-ahead fetch arbitration; (ii) store levels,
         ST's too, held until `laarFreeAt`, if a source for the hold is
         found.
       - Suite on f446b0dd (docs only): GREEN, only the two expected
         `UNREPRODUCED` p359 lines; 388 HALTREPORT lines identical, in
         order, to batch60's GREEN run. An intervention: fp_to_memory_laar
         with the look-ahead fetch order reversed (scratch only) halts at
         798, against 786, so the slot order is load-bearing.
     - Suite on 9433a22e (A, B and C together): GREEN, only the two
       expected `UNREPRODUCED` p359 lines; 388 HALTREPORT lines identical,
       in order, to batch59's.
  4. Unit benches for the termination. DONE 2026-11-27: mkSauStepTb and
     mkPauStepTb each end with a 24-clock script (terminate(n) with n = 3,
     0, 2, 5 then 1, 4; a hold after a terminate and one while idle; a
     request beside the count) checking terminated() in every clock
     against a literal table. Four injections in each unit (n stored for
     n + 1; the hold ignored; terminate adding instead of replacing;
     responseReady waiting on the count) each fail only script lines
     (observed sets in the bench headers); the step vectors pass under all
     four, so the script is the only bench guard. Items 4 and 5 share one
     full suite (26bbde43): GREEN, only the two expected `UNREPRODUCED`
     p359 lines; 388 HALTREPORT lines identical, in order, to batch59's.
  5. Stale text. DONE 2026-11-27 (comments and docs only, annotated rather
     than rewritten, so the 2026-09-25 records stand; `ebusy` still
     appears in them as history): `tests/run_tests.sh` (the df_data_fetch_alarm
     / interrupt notes, about line 12582-12615), `decks/int_timing_bracket.strap`
     (header, lines 54-119) and `decks/df_data_fetch_alarm.strap` (line
     176) describe `ebusy` and rl_interrupt's `ebusy <= eb;` as live;
     `bsv/README.md` (lines 1399, 1882-1888) and `docs/NEXT.md` (229,
     4896-4928, 6066) likewise. In the model that decrement is now the
     arm's `eArm.send`, with the same effect.

## Phase 3: the store and fetch paths

**A6. The store path.**
- The VFL fetch-and-store to an index register (ni_ibox / ix_ibox:
  13-16 clocks short) and across a word boundary (WB XOVR: about 30
  short; Vol. 1 printed p.2-3 item 6, p.3-18).
- The LAAR for every store level, not only FP (Perf. Char. Vol. 1
  printed pp.3-19..3-21; `NEXT.md` "D/ AND THE LAAR").
- Data forwarding and store-close-to-fetch cases (2)-(3) (Buchholz
  §15.4; Perf. Char. pp.3-20..21).
- p.3-22's 0.9-1.2 µs per I-box store level.
- Exit: the WB XOVR columns and the forwarding pages, PDF 143-169,
  meet the rule.
- **Measured first, 2026-11-30** (full PDF 143-169, 10,188 cases, own
  build dir, on `a1757974`'s stretch/; TSV in the session scratchpad):
  - **The I-box store columns already meet the rule.** ni_ibox 80% within
    1, 93% within 3, median −0.00; ix_ibox 82% / 93% / −0.01. ST and SRD
    100% within 3, CM 100%, M+ 83%, M+MG 81%, M+1 87%. The "13-16 clocks
    short" above predates StretchCore's `redecodeAfterHold` (2026-11-17,
    printed p.3-21's index-store hold); this plan's bullet was not
    updated then. Nothing to build for it.
  - **What the WB XOVR columns are.** Printed, by `tests/atlas_data.py`
    (block "-", row medians, clocks), the crossing costs a constant of
    the destination, not of the field: fetch-only instructions +4.0 on
    EXTERNL (both page sets) and +10.0 on INTERNL; the to-memory family
    (ST, SRD, M+, M+MG, CM) +30.2 EXTERNL with forwarding, +33.2 without,
    +22.2 INTERNL. With and without forwarding print the same figure in
    every other column, so forwarding as such costs or saves nothing the
    pages show.
  - **The model before:** store family −20.2 (EXTERNL) and −21 to −23
    (INTERNL) on every crossing cell; fetch-only +5.0 (EXTERNL) and −9.0
    (INTERNL, −13 for LFT, LTRS, LTRCV).
- **Step 1 BUILT 2026-11-30: the crossing store's second store level.**
  - Sources, each read on the page image: Vol. 1 Table A-2's note
    (printed A-12, PDF 71: a crossing field doubles the store levels);
    printed p.3-20 (PDF 38: the LAAR busy until the operand is "fetched,
    checked, and accepted by the MBCU"); p.3-21 (PDF 39: one LAAR, a
    LAAR-requiring instruction waits); p.3-18 (PDF 36: crossover is
    "inefficient use of LA levels"); p.2-3 (PDF 10) Specifics 6-7;
    Buchholz §15.4-15.5 (printed pp.241-242, Fig. 15.7: one store-type
    operation at a time; the instruction-unit counter loads in order and
    waits at a store level for the LAAR).
  - Model: `bsv/StretchStoreTiming.bsv` holds the constants and
    `xoverStoreClocks`. StretchCore's `laarRetire` sets two holds for a
    store level with `storeAddr2`: `xoverLoadFreeAt` (the first word's
    release; with `xoverPending`, rl_prepare starts nothing while a
    crossing store is in a level or before that clock) and
    `xoverLaarFreeAt` (the second word's release; a level needing the LAAR
    is not loaded before it). The scope of the first hold (every later
    load, not only stores) is RECONSTRUCTION from Fig. 15.7's in-order
    counter. This is not A5 part 4's unsourced "hold store levels until
    laarFreeAt": no level is held at removal.
  - Numbers, FITS on PDF 151 (ST, forwarding), block "-": memory 9
    (ni_ext_wbx; = laarCheckClocks 2 + memCycleClocks 7, a split that is
    RECONSTRUCTION), internal register 21 (ni_int_wbx; no split). Fit
    trace in the scratch copy: memory 20 under a hold on later stores
    only gave −4.7; the in-order hold with 20 gave +10.8, with 9 −0.19;
    internal 10 / 20 / 21 gave −11.2 / −1.23 / −0.23.
  - Atlas PDF 143-169, before → after (within 1 / within 3 / median). Only
    940 cells moved, all four WB XOVR columns of the six to-memory
    families; every other cell's model time is identical (TSV join on
    page, instruction, block, row, column):

    | family | ni_ext_wbx | ix_ext_wbx | ni_int_wbx | ix_int_wbx |
    |---|---|---|---|---|
    | ST (40) | 0/0/−20.20 → 38/40/−0.19 | 0/0/−20.23 → 38/40/−0.23 | 0/0/−21.24 → 34/40/−0.23 | 0/0/−23.24 → 2/36/−2.23 |
    | SRD (40) | 0/0/−20.20 → 38/40/−0.19 | 0/0/−20.23 → 38/40/−0.23 | 0/0/−21.24 → 34/40/−0.23 | 0/0/−23.24 → 2/36/−2.23 |
    | M+ (40) | 0/0/−20.23 → 34/36/−0.22 | 0/0/−20.27 → 34/36/−0.26 | 0/0/−21.24 → 30/34/−0.23 | 0/0/−23.27 → 1/31/−2.26 |
    | M+MG (40) | 0/0/−20.28 → 26/28/−0.28 | 0/0/−20.33 → 26/28/−0.33 | 0/0/−21.30 → 26/31/−0.30 | 0/0/−23.27 → 1/27/−2.27 |
    | M+1 (40) | 0/0/−18.39 → 10/32/+1.61 | 0/0/−18.43 → 10/32/+1.58 | 0/0/−19.43 → 10/34/+1.57 | 0/0/−21.43 → 24/34/−0.43 |
    | CM0101 (35) | 0/0/−20.20 → 29/35/−0.19 | 0/0/−20.23 → 29/35/−0.23 | 0/0/−21.24 → 29/35/−0.23 | 0/0/−23.24 → 6/35/−2.23 |

    All 10,188 cells: 46% / 56% / −0.03 → 51% / 65% / −0.01.
  - Left on the store family: ix_int_wbx −2.2 (the page's indexed
    internal crossing is 2 more than its unindexed one; the model's is
    not); M+1 +1.6 (the page prints M+1's crossing 4 less than ST's); the
    M+MG and M+ INVERT SIGN tails (A3); the no-forwarding pages' extra 3
    (their field position is the generator's FL//2 ASSUMPTION; not
    re-measured here).
  - Checks: `tests/run_store_timing_test.sh` (8 literal vectors, four
    observed injections in the package header);
    `decks/vfl_cross_store_laar.strap` (four crossing stores each followed
    by a fetch, four each followed by a store; CYCLES 581; observed: 472
    with the load stall dropped, 545 with the second word's period or the
    store gate dropped, 463 on the model before step 1).
  - Suite effect, MEASURED: `suite_bg.sh` run on `77de7a02`, RED on
    eight cycle pins and nothing else (each printed twice; plus the two
    expected UNREPRODUCED lines): vfl_progressive_index0 164 → 180,
    vfl_decimal_refused 254 → 265, vfl_pack_cross 866 → 953,
    vfl_store_cross_fetch 263 → 291, the crossing STORE WAIT deck 283 →
    329, vfl_cross_protect 1612 → 1634, vfl_cross_special_words 557 → 661,
    vfl_word7_store 405 → 437. `HALTREPORT_ALL` against b63's 437 lines:
    408 identical, 1 added (the new deck), 29 moved: the five MCP boot/IPL
    sections (+291 to +1284; MCP's p.43 card converter stores
    `ST(V+I)(BU,6,6),.6($5)`, a crossing field, `StretchStorage`'s
    crossing note), five MCP loader sections (+12 to +413), six C22-6578
    problems (+20 to +1546), Buchholz B.5 (+66), and twelve crossing
    decks: the eight above and `vfl_crossing_store` (+99),
    `cm_crossing_field` (+66), `vfl_cross_tomemory` (+236), `vfl_refill_df`
    (MEMREADS only). Cause, by the code's
    structure: both holds are set only in `laarRetire` for a level with
    `storeAddr2`, so a section moves only if it retires a crossing store.
    MEMREADS moved in two: vfl_cross_protect 120 → 116 and vfl_refill_df
    115 → 113, fewer reads by levels that the DS/DF termination then
    discards, since nothing is loaded behind the crossing store before its
    first word's release (INFERRED from the hold's scope; not traced). The
    pins were re-pinned once, with step 2 (below).
- **Step 2 BUILT 2026-11-30: the crossing fetch's second operand level.**
  - Source: Table A-2's note again (printed A-12, PDF 71: "if opnd crosses
    over full word boundary, the no. of LA opnd and/or store levels is
    doubled") -- the second word is a look-ahead operand level, fetched
    ahead like the first. The model read it by an E-box bail at removal.
  - Model: `LaLevel` gains `da2` / `data2` / `fetch2Issued`
    (StretchTypes); rl_prepare sets `da2` for a crossing field;
    StretchLookAhead fetches it on the level's channel once the first word
    is in; the head waits for both (`headReady`); rl_au_remove hands both
    words to the E-box as prefetch slots 0 and 1. The store-close-to-fetch
    wait (`waitFor`) also tests the second word against older store
    levels (printed p.3-21, PDF 39). Its time is
    `StretchStoreTiming.xoverFetchClocks`, added to the level's E-box
    charge at both charge sites.
  - Numbers, all FITS: second operand level 4 (memory) / 10 (internal),
    on PDF 147 L ni_ext_wbx / ni_int_wbx (with no term every row was
    −4.00 / −10.0); the 4 matches two 0.6 µs steps (p.3-18's "each
    additional level ... 0.6 µs" and the I-Checker's fetch-operand check,
    p.3-19 item 4), a RECONSTRUCTION split; the 10 has none. The store
    term refitted with it, 9 / 21 → 5 / 11 on the same PDF 151 cells,
    residual unchanged; step 1's "9 = check 2 + memory cycle 7" split is
    WITHDRAWN. The 11 equals the VFL decode charge 2·iboxCycles − 1, and
    the store family's ix_int_wbx is left at −2.2, the indexed decode's 2
    more: a redecode after the internal LAAR release might fit both
    (UNTESTED), but no page says the next decode waits for it, so it is a
    candidate, not built. The other 18 fetch-only families, the indexed columns and the
    INVERT blocks were held out of both fits.
  - Atlas PDF 143-169, step 1 → step 2, the WB XOVR cells of each family
    (n / median / % within 3; only the four wbx columns moved, 3,588
    cells; every other cell identical):

    | family | step 1 | step 2 |
    |---|---|---|
    | + | 160 / −2.02 / 0% | 160 / −0.01 / 100% |
    | +MG | 158 / −8.98 / 0% | 158 / −0.03 / 97% |
    | L, LWF | 160 / −2.03 / 0% | 160 / −0.00 / 100% |
    | LFT, LTRS | 144 / −4.02 / 0% | 144 / −2.02 / 50% |
    | K, KR | 160 / +3.29 / 4% | 160 / −0.03 / 82% |
    | KE, KFE | 160 / +4.93 / 5-8% | 160 / −0.00 / 65-68% |
    | KF, KFR | 160 / +2.90 / 5% | 160 / −0.07 / 82% |
    | * | 80 / −2.02 / 0% | 80 / −0.00 / 100% |
    | / | 60 / +12.96 / 0% | 60 / +13.96 / 13% |
    | *+ | 38 / −3.04 / 0% | 38 / −8.04 / 16% |
    | LCV | 144 / +4.45 / 25% | 144 / +0.96 / 64% |
    | LTRCV | 160 / −5.03 / 5% | 160 / −3.03 / 50% |
    | C0011 | 140 / −2.03 / 0% | 140 / −0.00 / 100% |
    | CT0111 | 140 / −1.08 / 0% | 140 / −0.01 / 100% |
    | ST, SRD, CM, M+, M+MG, M+1 | as step 1 | ±0.01 |

    All 10,188 cells: 51% / 65% / −0.01 (step 1) → 69% / 84% / −0.03.
    PDF 116-142 (no forwarding), the two EXTERNL WB XOVR columns, 1,802
    cells, block "-": +, +MG, L, LWF, LFT, LTRS, M+1, *, LCV, LTRCV,
    C0011 meet the rule; the to-memory families sit at −3.22 (the page's
    extra 3, below); the K family at 65-70% within 3; `/` +52.
  - Checks: the bench (`tests/run_store_timing_test.sh`) has 13 vectors
    and six observed injections in the package header;
    `decks/vfl_cross_fetch_second_word.strap` (a crossing L reads a word an
    older ST is still storing; dropping the second-word clause of the
    store-close-to-fetch test gives FAIL RES = 0x3c11 and nothing else);
    `vfl_cross_store_laar` re-observed (553; injections 464 / 533 / 533,
    and 521 with the operand term dropped). Before the port, every
    crossing and DF deck's value checks passed on the prototype (only
    cycle pins moved).
  - Suite effect, MEASURED: `suite_bg.sh` run on `f328b3e3` (step 2 with
    every re-pin), GREEN: "All regression tests passed.", no FAIL lines but
    the two expected UNREPRODUCED ones (printed twice). `HALTREPORT_ALL`
    against step 1's run: 387 identical, 1 added (the new deck), 51
    moved, −153 to +379 clocks: the MCP boot/IPL and p.17-19 IOCD
    sections, the C22-6578 and Buchholz App. B programs, the crossing and
    DF decks, and a few others (the PAU's CHKSSR −126, whose
    CT0110(BU,48),SMANL1+.50 crosses; Figure 7 +2, progressive fields;
    I-Box 1 WEN/VEN +12 and a guessed branch +1, crossing INFERRED from
    the gating below, not located in the deck text).
    Cause, by the code's structure: every step-2 change is gated on
    `da2` (a crossing fetch) and the store term only on `storeAddr2`, so
    a section moves only if it fetches or stores a crossing field. MEMREADS
    rose in 19 of them (+1 to +20, never down): reads of a second word
    the E-box used to skip -- a level a guessed branch or an interrupt
    discarded, or an operation that ended before the second word
    (INFERRED; not traced). Against b63 (before step 1): 386 identical, 1
    + 1 added, the rest moved.
- **The exit, measured on the step-2 TSV** (per family = per page, all
  cells; the rule: median within 1 and 90% within 3). 12 of 27 families
  meet it (+, +MG, L, LWF, ST, SRD, *, CV, DCV, C0011, CM0101, CT0111);
  before step 1, 2 (CV, DCV). The exit is NOT met. Each family that
  fails, and why:
  - M+, M+MG (83%, 77%), and the K family (KE/KFE 69-73%, K/KR/KF/KFR
    82-83%): the INVERT SIGN blocks. With block "-" alone each meets (95-
    99%). That is A3's unlike-sign work.
  - M+1 (79%): block "-" meets on spread but its median is +1.56; the
    page prints M+1's crossing about 4 less than ST's, and the model
    charges M+1's crossing like the other to-memory operations.
  - LFT, LTRS, LTRCV (61%): their INTERNL columns, crossing (−4.0, the
    pages' internal crossing 4 more than L's) and not (the non-crossing
    INTERNL medians this plan already lists). No source for the 4.
  - LCV (67%): INTERNL WB XOVR +8.5, the page's internal crossing that
    much less than L's. No source.
  - `/` (61%): EXTERNL WB XOVR +52 / +14; the divide page atlas_oracle.md
    disowns.
  - `*+` (63%): WB XOVR, the model SHORT by 4 (EXTERNL) and 8 (INTERNL)
    after step 2; step 2 made this family worse (−3.04 → −8.04 on the
    mixed median). Cause not found.
  - Store family ix_int_wbx −2.2 (above), and the no-forwarding pages'
    −3.2 on the to-memory crossing (below).
- **Not built, and why:**
  - **The no-forwarding pages' extra 3 clocks** on the to-memory crossing
    (PDF 116-142). Their field position is the generator's ASSUMPTION
    (FL//2 before the boundary; `atlas_oracle.md` "What is assumed") and
    their external operand rotates over four addresses; no page says
    which of these costs the 3. Not fitted.
  - **Data forwarding (cases (2)-(3)).** (Superseded 2026-12-02 by step 3
    below: case (3) was built, and the atlas DID see it switched on.) The atlas cannot see it: every
    forwarding page prints its no-forwarding twin's figure outside the
    crossing columns, so there is no cell to fit; a model of it would be
    a behaviour change with no timing oracle. Not built.
  - **The LAAR for every store level.** Only the crossing holds were
    added. The VFL E-box charges (`eboxClocks`) are fits to the atlas
    that already contain the one-word store's LAAR queuing, so a LAAR
    period on every VFL store level would count it twice; and A5 part 4
    ruled out holding store levels until `laarFreeAt` without a source.
  - **p.3-22's 0.9-1.2 µs per I-box store level.** Not built: the I-box
    store columns (ni_ibox, ix_ibox) already meet the rule (93% within 3,
    median −0.00; "Measured first" above), so there is no residual left
    to fit it against.
  - **A5 part 4 "what is left" item 2, the termination's rule-of-arms
    hold.** Not measured here; it is still open, against the same WB
    XOVR columns.
  - **A second word in index storage (16-31) or words 13-15** gets the
    memory figures; no atlas cell crosses there; NO SOURCE.
- **Continued 2026-12-02: the terms re-read, before any code.** Each page
  below was read in its page image (pdftoppm, 100-110 dpi) unless marked.
  - **Vol. 2 PDF 115 (printed 108), "Commentary on VFL instructions".**
    - Item 3: "The number of LA data levels are doubled whenever word
      boundary crossover is present" (Table A-2's note again; steps 1-2).
    - Item 4: "VFL stores with word boundary crossover involves a
      'sequential store' situation. The second store level cannot be
      loaded into LA until the LAAR is no longer busy processing the
      first store level." This PRINTS step 1's second-store-level wait,
      which step 1 carried as RECONSTRUCTION from Buchholz Fig. 15.7. What
      stays RECONSTRUCTION is only the scope: that the wait stops every
      later load, not just the second store level (`xoverLoadFreeAt`).
    - Item 5: "Actual fetch-type forwarding action is possible only for
      consecutive fetch-type VFL instructions with no word boundary
      crossover. 'Store-close-to-fetch' forwarding is present for
      consecutive 'to memory' VFL instructions with no word boundary
      crossover." `atlas_oracle.md` quoted only the first sentence. So
      on the forwarding pages every non-crossing to-memory column (M+,
      M+MG, M+1, CM0101: each instruction fetches the word the one before
      it stores) IS case (3), and no crossing column is.
  - **Vol. 1 printed p.3-22 (PDF 40)**, case (3): "ST (n), 1007. /
    * (n), 1007. The I-box comparison with the LAAR shows that the
    operand will be in the LA prior to its arrival at the memory. A
    forwarding mechanism is activated to make the store operand available
    to the fetch level. Further LA loading in the I-box is delayed until
    the forwarding is completed." Case (2) (`ST (u), 1003.($12)` /
    `V+, $15, 1003.($12)`): "The execution of the second instruction is
    delayed until the correct operand arrives" -- the model's
    `iboxHazard` wait. Fetch-to-fetch: "Whenever a fetch-type instruction
    is decoded, the fetch address is gated into LAAR unless the latter is
    busy. This act does not make LAAR busy but can allow the forwarding
    on successive fetches." No duration is printed for either.
  - **Vol. 1 printed p.3-21 (PDF 39)**: one LAAR, "a wait must occur
    until the LAAR is free for reloading"; the index-store hold; case (1).
    **Printed p.3-20 (PDF 38)**: the LAAR "busy" from look-ahead loading
    until the operand "is fetched, checked, and accepted by the MBCU"; an
    internal fetch operand uses the LAAR, "and the LAAR is freed sooner".
  - **Buchholz §15.4 (printed pp.240-241, PDF 265-266) and Fig. 15.7
    (printed p.242, PDF 267)**, text layer this session (Fig. 15.7's
    rendered reading is `spec_lookahead.md` §2.3): the from bit; "the data
    fetch is canceled and the operand field is forwarded from the tagged
    level. This forwarding process saves memory references"; for a fetch,
    "the operand request (which had already been initiated by the
    instruction unit to save time) is canceled".
  - **Vol. 2 PDF 41 (printed 34D)**, as quoted in `atlas_oracle.md`, not
    re-read: with forwarding, "only one true memory fetch is made for the
    entire sequence of 10,000 instructions" (FP fetch-type).
  - **TR00.722 PDF 23**, as quoted in `spec_lookahead.md` §2.3, not
    re-read: the I-unit operand fetch for look-ahead that compares equal
    initiates "a 'forwarding' operation of the store operand to the
    designated fetch level, without first requiring a store to memory".
  - **p.3-22's I-box level time is CLOSED by A9**, not by A6: `iboxLevels
    = True`, `iboxLevelClocks = 3` (A9 step 4, landed 2026-12-01). The
    "Not built" bullet above is stale on this point.
  - **What the pages print about forwarding** (`atlas_data.py`, forwarding
    page minus its no-forwarding twin, same row and column, µs; PDF
    143-169 against 116-142): every non-crossing column of the to-memory
    families, median −0.01 to +0.0 (M+1 ext +0.19 / +0.30, cause not
    found); the crossing columns of ST, CM0101, M+ and M+MG −0.90 / −0.91
    on almost every row. So case (3) as such costs and saves nothing the
    pages can see; the crossing's 0.9 µs = 3 clocks is a difference of
    the address pattern.
  - **The 3 clocks: field position RULED OUT.** The no-forwarding run puts
    the field FL//2 bits before the boundary, the forwarding run at bit 60
    (`atlas_oracle.md` "What is assumed"); for a field length of 8 (rows
    (BU,8,n), (B,8,1), (D,8,4) ...) both are bit 60, and those rows show
    the same −0.90 (ST (BU,8,8) 15.95 → 15.05, PDF 124 → 151; M+ (BU,8,8)
    15.96 → 15.05, PDF 117 → 144; CM0101 (BU,8,8) 15.35 → 14.45, PDF 141
    → 168). What is left is the operand's address rotation (four
    consecutive words against one). No page says what that costs; NOT
    FITTED.
- **Step 3, 2026-12-02: store-close-to-fetch forwarding (case (3)) BUILT,
  MEASURED, LANDED SWITCHED OFF.**
  - Model (StretchCore `storeFetchForwarding`, `fwdPending`; LaLevel `fwd`;
    StretchStorage `forwardedStore`; StretchLookAhead's `collect`): a level
    fetching core word `a` (32 and up) whose newest hazard is an E-box store
    level storing exactly `a`, neither field crossing, still waits for that
    level, then takes the word the store queued (the clock after its
    retirement) instead of fetching it, or falls back to a fetch if no such
    store was made; nothing is loaded while a `fwd` level lacks its operand
    (p.3-22's "Further LA loading ... delayed"). The forwarding's duration
    (one clock) is CHOSEN: no page prints one.
  - Deck `decks/store_fetch_forwarding.strap` (case (3) as printed; two
    consecutive M+(BU,16,8); the same pair crossing): every value
    hand-derived and PASS either way. Switch off: CYCLES 220, MEMREADS 18.
    Switch on (scratch build): CYCLES 221, MEMREADS 16 -- exactly the two
    predicted forwards (parts 1 and 2), none in part 3. The pins are the
    switch-off ones; the switch on is the observed injection (FAIL cycles
    and memory reads only).
  - Atlas, own build dirs, switch off (the baseline run, PDF 116-169, and
    PDF 69, 70, 100, 101 on the structure-off tree) against switch on:
    - FP to-memory pages PDF 69, 70, 100, 101 (640 cells): none moved.
    - VFL PDF 117, 119, 126, 141 (no forwarding): none moved. PDF 144,
      146, 153, 168 (forwarding): 85 of the ext / ix_ext cells moved, all
      FASTER, by 0.00-1.25 clock per instruction (M+ and M+MG up to 1.0,
      M+1 up to 1.25). Within 1 / within 3 over the 2,710 common cells:
      1369 / 2130 → 1368 / 2125, median −0.30 both. M+1 ni_ext median
      −0.83 → −1.06 (within 1 18 → 14 of 47), ix_ext −2.80 → −3.05 (within
      3 26 → 21); M+ ix_ext −0.44 → −0.56; the rest within 0.01.
  - WHY OFF. The pages print forwarding and no-forwarding alike on these
    columns (−0.01 µs median, above); switched on, the model makes the
    forwarding pages faster than their no-forwarding twins, a difference
    the pages do not print, and moves M+1 ni_ext's median out of the rule.
    Two readings, neither on a page:
    - INFERRED: the forwarded word reaches the level no sooner on the 7030
      than a fetched one would (a forwarding duration; none is printed).
    - UNTESTED alternative: the speed-up is the unbuilt "LAAR for every
      store level" showing through. rl_prepare tests `laarBusy` for FP
      levels only, and the FP forwarding pages (PDF 100, 101) moved no
      cell; VFL store levels do not queue on the LAAR, and only VFL cells
      moved; PDF 41 and printed p.3-21 say repeated to-memory operations
      queue for the LAAR. A VFL LAAR hold would need its hold time, which
      no page read gives (spec_lookahead.md §5, 2026-11-27), so it is not
      built.
    Fitting either to the atlas is not done here. Behaviour (memory references
    saved) and timing are therefore left as before; the structure, the
    deck and the measurement stand.
  - Suites. `a6s1` on `1d7f3ee9` (structure, switch off): GREEN, "All
    regression tests passed.", no FAIL lines but the two expected
    UNREPRODUCED ones (printed twice). `HALTREPORT_ALL` against master
    5f55b373's `b64` (GREEN, 446 lines): the 446 byte-identical, in order,
    plus the one new store_fetch_forwarding line (cycles=220 memreads=18).
    `a6on`, the same tree with `storeFetchForwarding = True` in a scratch
    copy (and the new deck pinned 221 / 16): RED on two cycle pins only,
    every data check passing -- "An index write while a pending level is
    indexed by it" 2998 → 3004 and "An I-box index instruction behind a
    pending store into its index word" 1487 → 1486. Against `a6s1`, 51
    `HALTREPORT_ALL` lines move, the new deck among them (`diff`, counted
    by script): MEMREADS down in every one (−1 to −358,208
    for JA BB6B's whole pass; the FP M+ / M+MG / store-rounded /
    store-root jb_af1c sections, the MCP boot and loader sections, p.18-19,
    C22-6578 2.11 and 3.7, Figure 14, CONNECT TO MEMORY −10), CYCLES
    unchanged in most, down in some (FP M+MG F206A −121, C22-6578 3.7
    −222, F204E −22, F210C −12, BB6B −73,224 / −130,504, store-close-to-
    fetch −3) and up in three (+6, +19 MCP's own IOD deck, +1 the new
    deck). Cause: every new path is gated on a `fwd` level, which only
    the switch sets, and the two trees differ only in that switch; so
    each moved section has a fetch of a core word an E-box store level
    ahead of it stores (CHECKED for the new deck and the store-close-to-
    fetch deck by their text; the others INFERRED from the gating).

**A7. Transmit and branches.**
- Transmit. DIAGNOSED 2026-11-23 (`atlas_oracle.md` "furthest off"
  2, which gives the change with a citation for each term). Per word,
  charge by destination: 10 clocks to core or internal, 14 to index
  storage (Table 9; PDF 107). Until A7 was built (below), the model charged
  the source read instead (2 from index storage, 10 or 17 from core). Fixed cost:
  F = 38 / 32 clocks for T, F − 2 for TI, where the model has 15. The
  generator's I-BOX TO I-BOX block is fixed (18.0 → 19.0), and
  `--selftest` check 0b now covers the transmit generator.
- CB 16/15 clocks, and BXL/BAL.
- Exit: PDF 102-112 meet the rule, or the BAL environment the page
  does not spell out is recorded as the reason.
- **Transmit BUILT 2026-11-27.**
  - Page check, every term re-read on the page images: Vol. 1 Table 9
    (printed p.3-14, PDF 32) and its continuation (p.3-15, PDF 33);
    p.3-18 (PDF 36) for the 0.6 µs decode; Vol. 2 PDF 105-107; Blosk
    Fig. 9 (printed p.36, PDF 38) and pp.35, 37 (PDF 37, 39). The fits were
    recomputed from `atlas_data.py`, not read off the diagnosis: PDF 107
    T slopes 10.03-10.05 to EXTERNAL/INTERNAL and 14.06 to I-BOX, fixed
    38.15-38.21 and 32.13-32.17; PDF 106 TI 10.05 / 14.06, fixed 36.15 /
    30.19. They agree with the diagnosis. One correction: "the first
    cycle fetches the index word that contains the count" is on Blosk
    printed p.**35** (PDF 37), not p.36. Fig. 9 itself is on p.36.
  - Model: `bsv/StretchXmitTiming.bsv` holds the constants,
    `xmitFirstBudget` (F + the first word's loop − the dispatch clock) and
    `mkXmitPacer`. `mkXmitBox` (`StretchIBox.bsv`) is `rl_xmit`'s old body
    and registers. It now holds each word after the first to its own
    destination's loop: the read is issued at the start of the period and
    the write is held until the period ends. The Transmit arm records
    `ExecDone.xmitTiming`, the first destination and whether the count is
    immediate, before it writes. StretchCore's `iboxBudget` charges it at
    both commit sites. SWAP is unchanged. F's 20 / 24 remainder is FIT.
  - Atlas PDF 102-115, own build dir (`build-atlas`), before → after:
    - all 156 cells: within 1, 29 → 74; within 3, 71 → 117.
    - T (PDF 107, 30 cells): median −48.35 → −0.52; within 1, 0 → 28;
      within 3, 0 → 29.
    - TI (PDF 106, 17 cells): median −31.55 → −0.55; within 1 and 3, 0 → 17.
    - No PDF 108-115 cell moved (TSV diff: 0 of 109).
    - The model is exactly F + nL on every generated column. The −0.5
      median is the page's fractional fixed part (38.19 against the
      model's 38).
      [SINCE A11a, 2026-12-25: not on EXT to EXT of 3 words or more,
      which is F + nL + 1.25, a refill conflict on one unit (A11a). The
      other columns are unchanged. Medians now T -0.42, TI -0.15; the
      within-1 and within-3 counts are the same.]
  - Left on PDF 106-107:
    - T 50WD and 100WD EXT→EXT, −2.48 and −4.92. The page's slope is
      10.05 clocks (3.015 µs), and Table 9 prints 3.0 µs = 10. No
      integer loop fits both, and Table 9 is kept.
    - The 30 INTERNAL-operand cells are not generated. Their per-word
      figures (22 / 18 on PDF 107, 24 in Table 9) are not modelled, so
      an IR source is charged as EM.
    - PDF 106's flat TI columns are still unexplained.
  - L is a floor, not a fixed rate. Where a read takes longer than the
    loop, the memory sets the rate. Probe, 2026-11-27, with scratch decks
    and not pinned: TI,10 from 10000₈ to 50000₈ (GENER's placement)
    halts at 154 clocks. To 50001₈ it halts at 217, which is 7 more a
    word, so 17 a word. Destination word k shares a unit with source
    word k+1, and the read waits out the write's cycle (`memCycleClocks`
    7). The 7030 overlaps this (Fig. 9's next fetch at c12), and the
    model does not. It was left OPEN for A11a, the memory cycle; A11a (2026-12-25) moved it to A11.
  - The fitted remainder holds Table 9's "LA dr". After a real drain
    outside GENER's back-to-back sequence it double-charges. Blosk p.37
    says the words go through look-ahead store levels and a final IC
    level, which the model does not do.
  - Checks:
    - `tests/run_xmit_timing_test.sh`: 12 charge vectors plus the pacer
      clock by clock, with four observed injections.
    - `decks/transmit_time_to_core.strap` and
      `decks/transmit_time_to_index.strap`, one per direction, CYCLES
      pinned.
- PDF 109 (the index instructions) and PDF 112 (CB, BXL, BAL) did not
  move in this step. PDF 109 has 53 of 85 cells within 3, and PDF 112 has
  18 of 24.
- **A7's exit is therefore not met as a whole.** Transmit meets it on
  PDF 106-107, except the two long ext_ext rows recorded above. CB 16/15
  and BXL/BAL are still to do. (Part 2, below: CB and BXL meet it; BAL's
  reason is recorded.)
- Suite effect, against `b61.log` HALTREPORT_ALL:
  - 56 sections change, and only in `cycles=`. `memreads` is identical
    in every one.
  - Every changed section executes T, TI or TB.
  - In a scratch copy with the A7 charge reverted, 50 of the 56
    sections were rerun and each gave its b61 count exactly:
    - every deck whose pin moved;
    - the five MCP IPL runs and the four p.17-19 IOCD runs;
    - the seven loader runs and the problem decks;
    - three of the nine JA memory-test runs: BP6A B3 and B4, and BB6B
      CHECK.
  - The other six JA runs (BP6A A3, A4 and LOOP; BM6A UPPER and PASS;
    BB6B PASS) were not rerun, because of their length. Each JA program
    executes TI, and their memreads are unchanged.
  - `problem_1_2`, which only SWAPs, is unchanged.
  - MCP's own bootstrap moved 6321488 → 6322913 (+1425). Its IOD-deck
    IPL moved +13615. MCP's report checks pass.
  - Two non-CYCLES pins moved, with the same revert proof:
    - the STRAP II deck census, 886 → 888 (the two new decks);
    - `check_bss_mcp_go.py` stage 8's typed DTIME, 00:00:01 → 00:00:00.
- **Branches BUILT 2026-11-28 (A7 part 2).**
  - Terms, each read on the page image:
    - Vol. 1 Table 8 (printed p.3-14, PDF 32): CB (Successful) 4.2 µs +
      dec, CB (Unsuccessful) 3.6 µs + dec; dec = 0.6 µs (printed p.3-18,
      PDF 36). 16 and 14 clocks. CBR rows 6.0-6.6 + dec; the SIC to EM /
      SIC to XS columns add 2.4 / 3.0 µs to a taken CB only.
    - Vol. 2 PDF 112 (printed 105), CONSEC = NONCON on every row: CB
      4.82 / 4.52, ix 5.12 / 5.12 µs (16.07 / 15.07 / 17.07 / 17.07
      clocks); BXL 4.52 / 2.26, ix 4.67 / 2.86 (15.07 / 7.53 / 15.57 /
      9.53); BAL 19.78 / 7.20, ix 20.08 / 7.21 (65.93 / 24.00 / 66.93 /
      24.03). PDF 111 (printed 104): "Consecutive" means each branch went
      to the next instruction; the right four columns index the branch
      address.
    - Vol. 1 printed p.3-23 item 6 (PDF 41): "All successful branch
      instructions require the fetch of new instructions" (1Y, 2Y
      invalidated); item 7: CB and Bind for XF, XVLZ, XVZ, XVGZ, XCZ, XL,
      XE, XH are "executed entirely within the I-box". p.3-24 (PDF 42): any
      other conditional branch is guessed unsuccessful, four LA levels,
      wrong-way recovery. p.3-18 (PDF 36): a successful branch's refill
      delay "has been taken into account in the timing given".
    - TR00.722 Fig. 8 (printed p.34, PDF 36) and p.35 (PDF 37): the CB's
      branch-address fetch starts in its second cycle, so "the new
      instruction word has arrived and been checked by the time the CB
      instruction is completely executed". Fig. 10 (printed p.38, PDF
      40) and p.39 (PDF 41): a Bind on a non-index indicator is a test
      fetch and the four loads OP, F, ST, BR, five cycles; p.37 (PDF 39):
      on an index indicator "we would not have to guess".
    - Vol. 1 Tables 4-9 have no Bind row.
  - The model, before: "taken" was read off the address (`next !=` the
    fall-through), so a successful branch to the next instruction (all of
    PDF 112's generated cells) counted as no branch: no restart, and a
    guessed BAL was never recovered. CB was 15 either way (Table 8's 14 +
    the dispatch clock), no branch-address index term, and every branch on
    indicator a flat 6 cycles ("Blosk fig.10").
  - Built:
    - `ExecDone.branched` (StretchExecute): set wherever `next` is set to
      a branch target, cleared by IF suppression. StretchCore's
      `branchTaken` = branched or a jump, used by `commitNext` (the
      fetch restart), both I-box budget sites and the guessed branch's
      resolution in rl_au_remove. NOT for pcReg under an interruption:
      there the address test is kept. With `branched` there, C22-6578
      Problem 1.7's free instruction "SIC, 2000.0; BR, 0" (the model
      computes BR, 0 as the free instruction's fall-through) replaced
      pcReg with EIA + 1 and the deck never returned: observed in the
      first suite run, PC 2151 against 2218, `count_ran_out`, `anywh`,
      `sic_self` wrong, step cap reached. Fixed before the final run;
      the deck passes (cycles 272271 → 256272, its 16000-pass
      CB-to-itself wait one clock a pass faster).
      The commit point's IF test stays on the address (a behaviour
      change, no deck; noted there).
    - `bsv/StretchBranchTiming.bsv`, `branchBudget`, charged by
      `iboxBudget` for CB (refill 0) and index-indicator Bind:
      - CB not taken 14 (Table 8); taken 16 counted FROM the dispatch
        clock, budget 15 (RECONSTRUCTION of which clock overlaps, from
        TR00.722 p.35; the 16 is Table 8's and the page's).
      - branch-address index + 2 not taken (PDF 112's own columns; p.3-18's
        0.6 µs a indexing is about VFL and is cited as consistent only);
        taken, max(not taken, taken) (RECONSTRUCTION; it gives the page's
        +1 taken).
      - BXL: FIT to PDF 112's four cells, nothing held out. Not taken 6
        (Table 7's NOP, 1.2 + dec, CHOSEN as the analogy), taken 15 from
        the dispatch clock (Table 7's B, 3.6 + dec, + the dispatch clock;
        no source says why this differs from CB's), the same index term
        and floor. The old 6 cycles were Fig. 10's four-level load, which
        an index-indicator branch does not make.
  - Atlas PDF 102-115, own build dir, before → after (within 1 / within
    3 / median):
    - PDF 112: 4 / 18 / −2.05 → 20 / 20 / −0.05. CB all 16 cells
      −0.05; BXL −0.05, −0.52, −0.55, −0.52.
    - PDF 106, 107, 109 unchanged in every count; every cell moved by
      0.0009 clock a copy, the nine taken count branches that close
      GENER's loop (one clock each, 16 → 15 budget + dispatch).
    - All 156: 74 / 117 / −1.05 → 90 / 119 / −0.73.
    - `--selftest` all ok; check 4 now reads 16.0000 a successful CB
      (it was 15.0000, the consecutive-target artifact; atlas_oracle.md
      item 5 corrected).
  - Left, recorded and not modelled:
    - **BAL / BZAL (4 cells, −11 not taken, −50 taken).** No page
      decomposes the 24 clocks not taken or the 42 a wrong guess adds,
      and PDF 112 does not spell out its ARITH RESULT IND environment.
      Part of the old −52 was the consecutive-target artifact (no recovery
      ever ran); with `branched`, recovery runs and the model gives 16
      taken, 13 not taken. The guess load (`2 * 6`), the branch level's
      E-box charge (`2 * 6`) and rl_recover's 12 are unsourced and left.
    - CBR (16 cells, not generated: the refill word is not described)
      keeps budgetClocks' Table 8 rows.
    - A SIC-wrapped CB / Bind keeps the old charge (`Sic` = 2 +
      iboxCycles); Table 8's SIC columns have no atlas cell.
    - The NONCON columns (40 cells) are not generated; the page prints
      them equal to CONSEC.
    - PDF 109's effective-address columns: effective minus direct is
      not uniform (LX +0.60 µs; LV +0.45 / +0.60 / +0.60; SX +0.15 / +0.30
      / +0.61; SV +0.01 / 0 / +0.60; V+, V+C, V+CR, KV, RCZ ≈ +0.60; R
      +0.01 / +0.01 / +0.61), so a flat index term is not what the page
      prints. Not changed here; a separate milestone (A8's index fetch).
      (Done for the index-arithmetic rows, 2026-11-30: A8 (b) step 1.)
  - Suite effect, GREEN on `3ab1787b` (`s2.log`), against `b62.log`
    HALTREPORT_ALL: 249 lines change, plus the new deck. Split by a
    second full suite in a scratch copy of the same tree with only
    `branched` reverted (`False ||` in `branchTaken`), so every line has
    a measured cause:
    - 124 lines: `branched` alone. The scratch copy gives exactly the
      b62 cycles and memreads. These are the decks with a successful
      branch to its own fall-through, mostly the diagnostics' `BBZ, bit,
      $+1.0` (set a bit to zero) and `BD, $+.32` / `BE, $+.32`. Each now
      restarts the fetch (p.3-23 item 6), which is why memreads move:
      153 of the 249 lines change memreads, and all but 6 of those are
      here or in "both".
    - 96 lines: the budgets alone, and the final count equals the
      scratch copy's. Every one keeps b62's memreads.
    - 29 lines: both. In 6 of them the budgets alone also move
      memreads. These are polling loops whose iteration count depends on
      speed. `interval_timer_steps` 1031 → 1122: its BZXE / CB loops
      wait for the timer to step (read in the deck). The five MCP IPL
      runs, +2 to +6 (MCP's own bootstrap 6322913 → 6091661 budgets only
      → 6091680; its IOD-deck IPL 6748107 → 6510830), are UNTRACED: only
      the revert attributes them to the budgets, and which loop takes the
      extra reads was not found.
    - `problem_1_7`: 272271 → 256272 (budgets: its 16000-pass CB-to-
      itself wait), memreads 32019 → 32022 (`branched`: BD / BE, $+.32).
    - 58 pins (45 CYCLES, 13 MEMREADS) on 53 run lines re-pinned, each
      with a history comment in `run_tests.sh`. The MCP stage 8 typed
      DTIME is back to 00:00:01; the budgets-only scratch copy types
      00:00:01 too, so the budgets moved it. Two deck headers
      (`ax4b_148_immediate_indexed`, `ax4b_5b_immediate_unindexed`) were
      updated.
    - The scratch copy's own verdict was RED. Its non-pin FAILs were
      inspected: the only one is that DTIME line.
    - The re-pinned sections, b62 → final (cycles/memreads), and their
      cause:
      - A BRANCH TO AN INVALID ADDRESS IS A NO OPERATION, AD: 1567/138 → 1624/169; both (budgets alone 1549/138)
      - BOX LEVEL RELEASE: THE DECIMAL ADDER (p.3-16, p.3-18, p.48; MODEL): 868/66 → 868/76; branched
      - BOX LEVEL RELEASE: THE DIVIDER (p.3-16, p.3-18, p.48; MODEL): 866/63 → 866/73; branched
      - BOX LEVEL RELEASE: THE VFL MULTIPLIER (p.3-16, p.3-18, p.48; MODEL): 945/67 → 945/77; branched
      - COMPLETES WITHOUT FETCH: DF suppression, VFL/connective/FP: 824/62 → 848/69; branched
      - COMPLETES WITHOUT FETCH: address invalid, VFL/connective/FP: 562/38 → 550/40; both (budgets alone 550/38)
      - COMPLETES WITHOUT FETCH: progressive with X0, VFL and connective: 283/20 → 271/22; both (budgets alone 271/20)
      - DF APPLIES TO EVERY FETCH-TYPE VFL OPERATION: 6164/581 → 6331/613; branched
      - FP BOX: AN I-BOX STORE IN THE HOLD CLOCKS: 311/27 → 311/33; branched
      - FP BOX: WHERE A BOX-HELD MULTIPLY'S INTERRUPTION LANDS: 425/40 → 430/49; branched
      - FP M+ / M+MG ON A PROTECTED WORD: DS, NOT DF (printed p.51 item a): 1056/113 → 1104/128; branched
      - IBOX-4 routine 1244 TEST 4, RUN: RNX no-ops for old and new names 1-31: 116210/6550 → 109428/6550; budget
      - IBOX-4 routine 1256 TEST 1B LVS of all sixteen, ON THE MODEL (I562): 2927/166 → 2928/166; budget
      - IBOX-4 routine 1256 TEST 2A LVE to an LV in 3 memories, ON THE MODEL: 364/26 → 367/26; budget
      - IBOX-4 routine 1256 TEST 2B LVE through a second LVE, ON THE MODEL: 366/28 → 369/28; budget
      - IBOX-4 routine 1256 TEST 2C LVE in IX/ACC to an LV in ACC/IX, ON THE MODEL: 311/24 → 313/24; budget
      - IBOX-4 routine 148 CHECK INDEXING IMMEDIATE LOAD, ON THE MODEL: 5946/462 → 5833/462; budget
      - IBOX-4 routine 148 TEST 1B FP load, ON THE MODEL: 340/30 → 345/30; budget
      - IBOX-4 routine 148 TEST 1C basic VFL, ON THE MODEL (I4810: offsets): 408/39 → 412/39; budget
      - IBOX-4 routine 148 TEST 1C basic VFL, ON THE MODEL: 792/89 → 794/89; budget
      - IBOX-4 routine 148 TEST 2A right-half I, ON THE MODEL: 756/70 → 765/70; budget
      - IBOX-4 routine 148 TEST 2A right-half I, ON THE MODEL: 722/65 → 730/65; budget
      - IBOX-4 routine 148 TEST 2A right-half I, ON THE MODEL: 658/62 → 663/62; budget
      - IBOX-4 routine 148 TEST 2A right-half I, ON THE MODEL: 535/51 → 539/51; budget
      - IBOX-4 routine 148 TEST 2B left-half I, ON THE MODEL (I4822: bits 0-2): 612/57 → 618/57; budget
      - IBOX-4 routine 148 TEST 2B left-half I, ON THE MODEL (I4823: bits 3-5): 612/57 → 618/57; budget
      - IBOX-4 routine 148 TEST 2B left-half I, ON THE MODEL (I4824: bits 6-8): 612/57 → 618/57; budget
      - IBOX-4 routine 148 TEST 2B left-half I, ON THE MODEL: 612/57 → 618/57; budget
      - IBOX-4 routine 148 TEST 2B left-half I, ON THE MODEL: 612/57 → 618/57; budget
      - IBOX-4 routine 148 TEST 2B left-half I, ON THE MODEL: 612/57 → 618/57; budget
      - IBOX-4 routine 148 TEST 2B left-half I, ON THE MODEL: 612/57 → 618/57; budget
      - IBOX-4 routine 148 TEST 2B left-half I, ON THE MODEL: 612/57 → 618/57; budget
      - IBOX-4 routine 148 TEST 4 18-bit FP modification, ON THE MODEL: 309/29 → 313/29; budget
      - IBOX-4 routine 148 TEST 5A P field 000, ON THE MODEL: 219/21 → 220/21; budget
      - IBOX-4 routine 148 TEST 5B unindexed immediate walk, ON THE MODEL: 6834/512 → 6721/512; budget
      - IBOX-5 routine 1260 TEST 1A mask bits 0-19 always one, ON THE MODEL: 4747/344 → 4655/344; budget
      - IBOX-5 routine 1260 TEST 1B mask bits 48-63 always zero, ON THE MODEL: 6386/453 → 6217/453; budget
      - IBOX-5 routine 1260 TEST 1C mask bits 20-47 settable, ON THE MODEL: 13268/764 → 13300/764; budget
      - IBOX-5 routine 1260 TEST 2 IA bits 0-17 hold a one, ON THE MODEL: 2057/153 → 2058/153; budget
      - INTERRUPTION RECOVERY: a younger level, a VFL level, a progressive level: 550/46 → 550/60; branched
      - INTERRUPTION RECOVERY: an I-box store run ahead is never made: 586/49 → 586/61; branched
      - INTERRUPTION RECOVERY: what is given back runs again once: 611/60 → 611/70; branched
      - Index indicators in program order: V-ICR after a pending progressive ST: 685/30 → 682/30; budget
      - NEGATIVE EFFECTIVE ADDRESS: its magnitude is used: 858/70 → 859/72; both (budgets alone 859/70)
      - RNX executed: Problem 1.8's words, the 0-31 no-op, same word, J = 0: 578/33 → 584/37; branched
      - SIC PREFIXED TO BD STORES INTO A PROTECTED WORD: 378/31 → 378/40; branched
      - THE SECOND INDEX modifies a VFL offset: MCP's octal conversion: 426/35 → 421/35; budget
      - VFL IMMEDIATE OPERAND IS INDEXED (RefMan printed p.21, p.56): 711/47 → 715/49; branched
      - VFL crossing store: a level fetching its second word waits for it: 259/18 → 263/20; branched
      - VFL pack loop across words: BZXCZ after a progressive ST waits for its XCZ: 861/107 → 866/107; budget
      - VFL protection: crossing M+ and CM, one-word CM, DS terminates the whole operation: 1585/110 → 1612/120; branched
      - VFL refill DF suppressed with the store (printed pp.22, 32): 1465/105 → 1497/115; branched
      - printed p.72 lines 9-12: the machine-configuration clear loop: 405/49 → 399/49; budget
  - Checks:
    - `tests/run_branch_timing_test.sh`: 8 literal vectors, four observed
      injections (header of `StretchBranchTiming.bsv`).
    - `decks/branch_time_cb_bxl.strap`: every term end to end, each taken
      branch to the next instruction; CYCLES 269 pinned. With `branched`
      dropped it gives 243 (observed; −26, accounted term by term at the
      run in `run_tests.sh`).

## Phase 4: the I-box as the pages draw it

**A8. Explicit I-box register stages.**
- The Y-to-Z transfer, index fetch, modification and WBC as stages
  (Blosk pp.13-14, 31; CE Figs 3.1.6-3.1.24).
- Index storage's destructive read and two-cycle write, and word 17's
  timer path (Blosk p.11).
- The updated-indicator register, with index-indicator branches
  resolved in the I-box (Blosk p.17).
- The five look-ahead counters' separate interlocks, now collapsed
  into head/tail (Buchholz §15.3).
- Done as (a) structure, byte-identical, then (b) the timing.
- Exit: the I-box atlas pages (PDF 106-112) hold. The `ja_ax*` /
  `jb_ax*` I-box diagnostics pass on the model.
- **Part (a) BUILT 2026-11-30 (structure, byte-identical).**
  `bsv/StretchIBoxStages.bsv`: `mkYZTransfer` (Y-to-Z transfer and
  decode), `mkIndexModify` (index fetch, modification, word-boundary
  crossing: one `ZMod` bundle), `mkPrepSequencer` (the preparation time
  and its holds, the core's old `ibusy`, `redecodeAfterHold`, `xholdPc`,
  `serialPaid`, `serialPc`) and `mkIndexStore` (the index write-back
  port, the old `pendingIdxWrite`). rl_prepare now calls them
  (`microarchitecture_plan.md` §1c 5g). Verified: schedule identical
  modulo instance names; full suite on `a21cfb06` (`a8s1.log`) GREEN,
  "All regression tests passed.", no FAIL lines but the two expected
  UNREPRODUCED ones (printed twice); its 439 `HALTREPORT_ALL` lines
  byte-identical, in order, to 580bea6b's `a6s2.log` (`cmp`). Not part of
  (a): the stages do not yet take their own clocks; they all still act in
  the level's load clock, with their time charged afterwards
  (`pseq.remaining`, StretchTiming's `iboxCycles`).
- **Part (b) step 1 BUILT 2026-11-30: the modification's cycle (PDF 109's
  effective columns).** `bsv/StretchModifyTiming.bsv`: an index-arithmetic
  instruction whose address is indexed (DirIndex, idx ≠ 0, not LVE) takes
  `dirIndexModifyClocks` = 2 more I-box clocks, added at StretchCore's
  `iboxBudget`. The cycle is the MOD sequencer's (R23-9732 Figs 3.1.10,
  3.1.15, PDF 72, 79), after the Y-to-Z transfer that read the index word
  (Fig 3.1.6; Blosk Fig 6, PDF 30); its length is Perf. Char. Vol. 1
  printed p.3-18 (PDF 36), "each indexing operation requires 0.6 us",
  the sentence A7 part 2 used for the branch-address index. LVE is
  excluded by its own page: PDF 110 prints LVE's effective columns +0.5 /
  0 / 0 clocks over direct.
  - Atlas PDF 106, 107, 109, 110, 112, own build dir, before → after:
    only PDF 109's 36 effective cells move, every one by +2 (SX external
    +0.88, SV / SC / SR external +0.50: the model's store queue already
    hides that much), every one closer to the page. PDF 109 within 1 /
    within 3 / median: 25 / 53 / −2.55 → 40 / 62 / −1.05. The five pages:
    90 / 119 / −0.72 → 105 / 128 / −0.55. PDF 106, 107, 112 unchanged in
    every cell. The A7 leftover "PDF 109's effective-address columns" is
    therefore closed for LX, LV, LC, LR, V+, V+C, KV, KC (effective minus
    direct now equal to the page's to 0.5 clock) and for every index
    operand column.
  - Left, recorded and not modelled: the store rows' hiding of the cycle.
    The page prints SX +0.5 / +1 and SV / SC / SR (and SVA, PDF 110) +0 /
    +0 on the external and internal operands; the model gives SX +0.88 /
    +2 and SV +0.50 / +2. Those rows' direct cells are already 2-9 clocks
    short (−2.02, −3.02; −7.52, −9.08): the store path A6 did not build
    (the LAAR / store-level time of an I-box store, p.3-22's 0.9-1.2 µs per
    I-box store level). Once that time exists the cycle can be made to hide
    under it; without it there is nothing to hide under, and no page
    splits the 7.81 µs.
  - Suite effect, measured on `d103758e` (`a8s2.log`, before the merge of
    master's A10) against `a21cfb06` (`a8s1.log`, part (a)): 29 of the 439
    `HALTREPORT_ALL` lines move, every one slower, MEMREADS unchanged in
    every one. Cause: the only difference between the two trees is
    `modifyClocks` (StretchModifyTiming, and its one use in iboxBudget);
    with `dirIndexModifyClocks = 0` the tree is part (a)'s, whose run is
    `a8s1`, so every moved line is the MOD cycle on an indexed
    index-arithmetic instruction. The lines: IBOX-4 routine 148 TEST 3 340
    → 342, TEST 1A I482 1449 → 1455, I483 / I484 / I485 1157 → 1165, the
    prologue 1558 → 1564; IBOX-5 routine 1260 TEST 2 2058 → 2094, TEST 7
    2669 → 2741, TEST 7b 2904 → 2976; RNX executed 584 → 586, Problem 1.8
    218 → 222, Problem 2.7 3916 → 3948, Problem 2.9 8823 → 8871; "An index
    read after a pending progressive write" 1431 → 1433; the MCP runs
    (bootstrap 6092117 → 6092758, MCP-DECODE, ASSIGN, PAST T MOVE, OWN IOD
    DECK 6512493 → 6515410), the pp.17-19 IOCD sections (+2 each), the
    binary loader runs (+2 to +42) and JA BB6B one whole pass 145722797 →
    145918277. The 8 of them that are CYCLES pins are re-pinned in
    run_tests.sh with this cause (the first eight above).
  - Final suite, on `feefc11e` (master's A10, 92bb5b12, merged; the
    re-pins in): GREEN (`a8s3.log`), "All regression tests passed.", no
    FAIL lines but the two expected UNREPRODUCED ones (printed twice).
    Against A10's `a10c.log` (440 `HALTREPORT_ALL` lines): the same 29
    lines move by the same amounts as `a8s1` → `a8s2` (the two diffs are
    byte-identical); the other 411, the ECC deck's among them, are
    identical.
  - Bench `mkModifyTimingTb` (`tests/run_modify_timing_test.sh`), six
    literal vectors; observed injections in its header.
- **Part (b): the measured stop, 2026-11-30.** Not built, and why:
  - **The stages taking their own clocks** (the level loaded at the end of
    preparation, not its first clock). Every atlas I-box and VFL figure is
    fitted with the load in the first clock and the time after it
    (`iboxCycles`, `eboxClocks`); moving the load re-fits all of them, and
    no page gives the clock at which a level becomes visible to the
    look-ahead's fetch. No source for the per-stage split beyond Blosk Fig
    6's one-cycle transfer + index fetch.
  - **Index storage's destructive read and two-cycle write** (Blosk p.11,
    PDF 13: "To store the contents of the XR into XS requires two cycles.
    The first one destructively reads the selected word ... the second
    cycle writes"). The model writes an index word in one clock; the two
    cycles' time is already inside every fitted I-box budget (PDF 109's LX
    and V+ rows meet the page to 0.1 clock direct), so adding them would
    count them twice. A visible effect would need a read in the reset
    cycle, which only an index write followed at once by its read could
    show; no page times that pair. Word 17's timer path is not in the
    index array in the model (StretchStorage keeps the timer apart); not
    moved, no clock depends on it.
  - **The updated-indicator register** (Blosk p.17). The model's I-box
    sets the index indicators itself when it executes an index instruction
    ahead of the look-ahead, and `iboxHazard` / `rl_int_recover` already
    give back what ran ahead; the register would be a copy with the same
    value the I-box branch reads. Blosk p.17 says the UIR differs from the
    main indicators "by the effect of the instructions which were
    processed by the I unit and which are still in lookahead"; the model's
    one indicator register already holds that effect. Where the two could
    differ (an E-box level storing into the indicator word while an I-box
    branch tests it) was not traced. Not built.
  - **The five counters** (Buchholz §15.3; `ibox_la_spec.md` §2.2). The
    CE figures give each counter's interlock but no times (§8: "No
    times"), so splitting head/tail into five pointers would be structure
    with nothing to check it against. Not built.
  - **Fig 3.1.7 (YL-ZR) not re-read**: the index read rule per transfer
    sequencer matters only once the stages take clocks.
  - **The exit's diagnostics**: the `ja_ax*` / `jb_ax*` I-box diagnostics
    the suite holds all pass (IBOX-1, IBOX-4 routines 148 and 156, IBOX-5
    routine 1260, on the model); I-Box 2 and 3 (`jb_ax2a`, `jb_ax3a`) are
    surveyed only, not transcribed (line "I-Box 2 and 3 ... gate A8"
    below), so the exit is NOT met. The atlas exit: PDF 106, 107 and 112
    unchanged, PDF 109 closer (above); PDF 109's store rows still short.

**A9. Recovery by levels, as the machine did it.**
- Branch wrong-way recovery and interruption recovery come from
  pseudo-store levels, not snapshot records (Perf. Char. p.3-22; Blosk
  p.33; Buchholz §15.6).
- What `NEXT.md` lists after the store levels:
  - interruptions from sources other than a level;
  - a BD in the latch clocks;
  - the time housecleaning takes (record that no page gives it, if
    none does);
  - stores made ahead into words 0-31 or by T/SWAP/RNX;
  - the two untraced +1 moves;
  - the not-taken SIC's empty store level.
- Exit: the `stored` backstop is reached by a deck, or deleted as
  unreachable. Every recovery deck passes with the records gone.
- **Part (a) BUILT 2026-11-30 (structure, behaviour-preserving): the
  records are gone.** `bsv/StretchRecovery.bsv`, `mkRecoveryLevels`
  (flattened into mkStretchCore, as the A8 stages are). The per-slot
  snapshot record (`IxRecov` / `ixRec`: all sixteen index words and the
  indicator word, copied at every level's load) is deleted. What the
  model holds now:
  - a sequence of RECOVERY LEVELS (`RecLevel`). Each holds the OLD
    contents of what changed in one clock: at most two index words
    (number and old word) and the old index indicators. Nothing else.
  - per look-ahead slot a `LevelMark`. It holds the level's POSITION in
    that sequence at its load, plus the three 8-bit counts the record
    already carried (`adv`, `sto`, `oth`). No index word.
  - Recovery (`undoAdvance`, both `rl_recover` and `rl_int_recover`)
    stores back, for each index word and for the index indicators, the
    old contents held by the OLDEST recovery level after the position.
    That is where the walk back from the youngest ends (Buchholz §15.6,
    printed p.246; Perf. Char. Vol. 1 printed p.3-22, p.3-24).

  It is the snapshot's semantics, not yet the pages'. That is what keeps
  it behaviour-preserving, and part (b) is where it would change:
  - EVERY writer of the index words and index indicators loads a level,
    not only the I-box's advance. This includes an E-box level's own
    write (kept, as before, by `keepX` / `ownInd`). It also includes an
    OLDER level's write that lands after a younger level's load. The
    snapshot undid that write, so this does too. Whether the machine
    does is open; Buchholz has only "for which the instruction unit has
    previously modified an index word".
  - The words are read ONE CLOCK LATE. `rl_rec_journal` compares the
    index file and the index indicators with what it saw the clock
    before (`seen`, one copy, not per level). It hands that clock's
    level on a wire (`pend`) to a load or a recovery in the same clock,
    so positions and old contents are exactly the snapshot's. The rule
    reads only registers and writes only ConfigRegs and the wire. A
    first version also read the index words inside the recovery rules
    (the comparison build below), and StretchSmoke's `RL_setup` then
    failed to compile (`mem_readWordResp` against `mem_writeWord`): the
    restricted pair the `restoreIndex` note warns of. The final version
    does not read them there.
  - A recovery's own restore is not loaded as a level (`restored` /
    `undoReq`). Every younger level has been housecleaned by then, and
    an older position finds its own oldest level before the restore.
  - NOT the occupancy (docs/NEXT.md "AN INTERRUPTION RAISED BY A
    LEVEL" item 6): the levels take no look-ahead slot and hold nothing
    up, and Table A-2's IX-Rec levels are still not allocated. So their
    number is not bounded by four. The model keeps the last
    `RecDepth` = 32. A recovery that reaches past them, or across a
    clock that changed more than two index words (only a restore does
    that, and it is never loaded), FAILS LOUD (`FAIL StretchCore:
    recovery needs a recovery level the model no longer keeps`).
    MEASURED 2026-12-01 on the master-merged tree (scratch copy, a
    `$display` of the depth at each recovery, every line of each section
    kept): over the recovery, box-release, guess, DF, timing and MCP-boot
    sections and int_recovery_levels, the deepest recovery reached back
    3 levels (int_recovery_levels case A); the MCP boot made 222
    recoveries, none deeper than 1. The guard TRIPS: with `RecDepth` 2,
    int_recovery_levels prints the FAIL line above at its depth-3
    recovery and stops.
  - Verified:
    - A COMPARISON BUILD kept `ixRec` beside the levels. Every recovery
      compared the 16 words and the index indicators it would restore
      both ways, and stopped (`$finish`) on a difference. The 16-section
      gate (int_recovery_undo / resume / store, fp_box_interrupt_landing
      / release_interlock / hold_store, div / dec / vfl_box_release,
      la_guess_target_index, la_guess_ibox_inflight, df_fetch_suppress,
      int_timing_bracket, negative_effective_address, the MCP boot)
      found no difference (the smoke test did not compile in that build:
      the note on reading the index words, above). INJECTED: the journal drops each
      clock's first changed word (`a` never set, scratch copy): on
      int_recovery_undo the comparison stopped at its first recovery
      ("FAIL A9CHECK mismatch at clock 208"), so it does compare.
    - Final build: `check_schedule.py` passes. bsc's G0010/G0020
      warnings for mkStretchCore are the same set as master's, reordered
      only. The logical execution order changed (the new rule sits
      before `mem_writeWord`, and some rules with no shared state moved);
      that was not checked pair by pair, and the evidence that it changes
      nothing is the identical suite below. The gate's HALTREPORT lines
      all match `a8s3.log`.
    - Full suite on `81065161` (`a9s1.log`): GREEN, "All regression tests
      passed.", no FAIL lines but the two expected UNREPRODUCED ones
      (printed twice); its 440 `HALTREPORT_ALL` lines byte-identical, in
      order, to master b1daf5a8's `a8s3.log` (`cmp`).
- **Part (b) step 1 BUILT 2026-11-30: a store into an index word is given
  back, and the `stored` backstop is REACHED by a deck.** No clock moves:
  the change is which interruptions are recovered.
  - The rule. An I-box store whose word is 16-31 (SX, SV, SC, SR, SVA, Z
    or SIC into an index word) changes an index register. A recovery level
    holds the old contents, because the journal loads one for every change
    of the index words. Perf. Char. Vol. 1 printed p.3-22 (PDF 40): "an
    index recovery level containing the old contents of an index register
    to enable the restoration in case of unexpected interruptions"; printed
    p.3-24 (PDF 42): "All changes in the index registers ... due to the
    advance processing by the I-box must now be undone". So such a store
    is no longer counted as MADE ahead (`storeSeq`), and an interruption
    behind it is recovered (StretchCore `storeGivenBack`, switch
    `indexStoresByLevels`).
  - Before step 1 the store was counted, and the interruption was taken
    late, after the trail.
  - What is page-backed is the OUTCOME: the interruption lands "before
    execution of the next instruction" (Ref. Manual printed p.48, PDF 51)
    and the run-ahead leaves "no traces" (Buchholz §15.1, printed p.230).
    The MECHANISM (make the store, undo it from a recovery level) is
    MODEL. (Step 2 below: the pages settle it as the machine's own.)
  - Only SX is exercised by the deck. SV, SC, SR, SVA, Z and SIC into an
    index word take the same rule (Z and SIC through their own address
    path in `iboxStoreAddr`), and no deck pins them. (Step 2: pinned.)
  - The machine does it differently. R23-9732 Fig 3.2.27 (PDF 119) sends
    such stores through store levels made by the SCC, with a later
    pseudo-store nullifying them (microarchitecture_plan.md, row "I-box
    instructions load index-recovery pseudo-store levels"). The model
    makes the store at once and undoes it. Same effect at the
    interruption, but not the same levels; recorded, not built.
    **WITHDRAWN by step 2 (2026-12-01): a misreading of Fig 3.2.27.**
  - New deck `decks/int_recovery_levels.strap` (census 894 -> 895 in
    check_strap2_punch / check_strap2_vletable).
    - Case A: SX,$X6,$X5 ahead of an interrupting multiply. The
      interruption lands at NEXTA (4237), X5 keeps 5, and X6 and X7 stay
      0.
    - Case B: a one-word TI ahead. The `stored` backstop is reached ("NOT
      recovered: an I-box store ran ahead" at 4253), and the interruption
      is taken after the drain: WHEREB 4256, X8 1, DSTB 7.
  - Injections (observed, scratch copy, exact inverse, cmp IDENTICAL):
    - J1, `indexStoresByLevels := False`: case A back at the backstop
      (wherea 4242, x5 x6 x7 1, CYCLES 482, MEMREADS 48).
    - J2, the journal loads no index word: the recovery is made but gives
      nothing back (x5 x6 x7 1).
    - J3, `stored := False`: case B recovers to 4253 (x8 0, MEMREADS 51),
      but DSTB keeps the transmit's 7, the trace the backstop exists to
      avoid.
  - The exit's first half is met: the backstop is reached, not deleted.
    It still guards stores into words 0-15, T/SWAP and the rest of what
    isIboxStore counts.
  - FOUND on the way: the first draft of case A had no NOPs before its BD
    and LOST the interruption (WHEREA 0). That is NEXT.md item 3 ("A BD IN
    THE LATCH CLOCKS") met again; the deck carries two NOPs, as
    div_box_release case L does.
  - Full suite on `a2e3837a` (master a8ec91f4 merged; `a9s3.log`): GREEN,
    "All regression tests passed.", no FAIL lines but the two expected
    UNREPRODUCED ones (printed twice). 444 `HALTREPORT_ALL` lines: with the
    one new int_recovery_levels line (cycles=483 memreads=49, right after
    int_recovery_store's) set aside, the other 443 are byte-identical, in
    order, to master's `con_final.log` (`cmp`). (A first run, a9s2 on fd23c3b6, was stopped by
    me at 107 sections: check_strap2_oracles found STRAP II reading the
    deck's `DD, 7` as a different word; SRCB is now `DD(BU,64), 7`, the
    same value, and the check passes.)
- **Part (b) step 2, 2026-12-01: THE PAGES SETTLE THE MECHANISM, and it is
  the one the model has. No store-level route was built, because the pages
  give none.** The brief for this step was to route an I-box store into an
  index word through SCC store levels (step 1's reading of Fig 3.2.27, above).
  Read in their images, the pages say otherwise:
  - The I box writes index storage ITSELF, at once. Perf. Char. Vol. 1
    Table 4 (printed p.3-11, PDF 29): SX "Address in XS" 4.2 µs + dec, against
    1.2 µs + dec + LAAR to core; SV, SC, SR 5.4 µs + dec; SVA 5.4 µs + dec.
    Table 6 (printed p.3-12, PDF 30): Z to XS 3.6 µs + dec. Tables 7 and 8
    (printed pp.3-13, 3-14, PDF 31-32): every "SIC to XS" entry has no LAAR
    term either. No LAAR means no look-ahead store level carries the data.
  - R23-9732 Fig 3.2.27 (PDF 119, printed 2-36) and Fig 3.2.25 (PDF 117,
    printed 2-34): the LAOPs the SCC writes into index storage are 13, 17,
    23, X2 (E-box stores) and 02, 04, 06 (pseudo-stores). LAOP 33, I BOX REAL
    STORE, is not among them; Fig 3.2.25 has it only on the EXT STORE (BCU)
    branch ("STORE DATA TIMER M 31, 33, 21, 13, 23, 17, X2").
  - The pseudo-store holds the OLD contents (Buchholz §15.6) and is written
    ONLY ON RECOVERY:
    - Fig 3.2.25: "LF ON ?" YES -> "SCC DEC ADV. COND" (38.51.05.1): the SCC
      steps past the level, no store;
    - Fig 3.2.19 (PDF 111, printed 2-25/2-26): for "LAOP 02, 04" the ABC
      resets the LF tag (36.01.09.1) only on "NOOP'D ?" YES (then "02" YES)
      or "NOOP MODE ?" YES;
    - Fig 3.2.22 (PDF 114, printed 2-31): the HSCLN timer, per level,
      "PSEUDO STORE ?" YES -> "RESET ABC LF TAG".
    - Fig 3.2.26 (PDF 118, printed 2-35): the SCC sends a level to the I
      checker and the LA TO I timer only for "LAOP 51", a "REAL STORE INST."
      whose "LAAR DEC IX ADR", or, under "HSCLN MODE" YES, a "PS STORE OR BR
      RCY LEVEL" (38.52.08.1).
    So in the normal flow the SCC steps past it; on housecleaning the SCC
    writes the old contents back. (`docs/reading_notes/7101_memory_lookahead.md`
    reached the same reading independently, labelled "NOT printed".)
  - The nullify. On that write the SCC "NULLIF[IES] ANY OTHER STORE LEVELS
    THAT ARE ADDRESSED TO THIS SAME IX ADDRESS BY SETTING OP BIT 0" (Fig
    3.2.27, 35.31.03.1). Op bit 0 turns 02/04/06 into 42/44/46, which Fig
    3.2.25 steps past as "ILLEGAL PS STORE". The SCC walks the levels in
    order (a ring counter, Fig 3.2.25's "ADV. SCC"; DERIVED), so the OLDEST
    pseudo-store's old contents are the ones that stay.
  - DERIVED, not printed: that an I-box store into an index word loads a
    pseudo-store (LAOP 02) holding the word's old contents. What is printed
    is the absence of a LAAR term, the absence of LAOP 33 from the
    index-storage list, the LF / HSCLN-mode flow above, and Perf. Char.
    p.3-22's "index recovery level containing the old contents of an index
    register" for I-box instructions in general.
  - So the machine does make the store at once and undo it on recovery.
    Step 1's "make-then-undo is MODEL" and "the machine routes these through
    SCC store levels" were both a misreading (the LF tag was missed), and
    both are withdrawn. `ibox_la_spec.md` §2.4, §9 and the Fig 3.2.27 [KEY]
    note said the SCC writes every pseudo-store; corrected.
  - What the model already does, matched to the pages:
    - the store is made at once (StretchExecute's SX/SV/SC/SR/SVA/Z/SIC
      arms), with no store level, as Table 4's missing LAAR term says (the
      model's clocks for these "to XS" rows were NOT compared with Table 4's
      times in this step);
    - a recovery level holds the old contents (StretchRecovery's journal);
    - recovery stores back, for each word, the OLDEST level after the
      position (`since`): that is the nullify rule's outcome.
  - What stays MODEL (the remaining block-level gap):
    - the old contents sit in a recovery level, not in a look-ahead slot.
      The slot HAS a page time: "It takes 0.9 to 1.2 µs to process an LA
      level corresponding to I-box instructions. This time cannot be
      overlapped by concurrent E-box action" (Perf. Char. Vol. 1 printed
      pp.3-22/3-23, PDF 40-41). Not built in this step because loading a
      level per I-box index change moves clocks across the suite, and each
      move would need its cause shown section by section (as A6-A8 did),
      a step of its own (part (a)'s leftover, NEXT.md item 6);
    - they go back in one clock in `rl_int_recover`, not by the SCC level
      by level after the HSCLN walk: no page gives the housecleaning or
      write-back time (above).
  - Nothing was retired: the make-then-undo path IS the machine's route.
    `indexStoresByLevels` stays as the injection switch J1 uses.
  - New deck `decks/int_recovery_index_stores.strap` (census 895 -> 896 in
    check_strap2_punch / check_strap2_vletable; its image matches STRAP II's,
    strap2_compare). Seven cases, each case A's shape (an older divide holds
    the E-box, the trail runs ahead of the interrupting multiply, two NOPs
    before the BD), each into its own index word preset by LX with every
    field nonzero, from $X10 (XW 1234, 67, 89):
    - 1 SV into $X1, 2 SC into $X2, 3 SR into $X3 (Ref. Manual printed
      p.24, PDF 27); 4 SVA into $X4 (p.29, PDF 32); 5 Z into $X5 (p.31,
      PDF 34); 6 SIC (+B) into $X8 (p.41, PDF 44; "any available location
      with 19-bit address 16.0 or above", p.42, PDF 45); 7 LVI then SX into
      $X9: one word changed twice ahead, the nullify case. Index words are
      storage locations 16-31 (p.28, PDF 31).
    - Every case is recovered to its NEXT: WHERE1-7 = 4244, 4260, 4276,
      4292, 4308, 4324, 4341; every target keeps its preset; X6 and X7 stay
      0. CYCLES 1469, MEMREADS 156 (MODEL behaviour). SIC met no loud stop.
  - Injections (OBSERVED; exact inverse patch by script, `git diff` of bsv/
    identical before and after):
    - each of SV, SC, SR, SVA, Z (the BranchOrMisc misc arm) and SIC
      dropped from `storeGivenBack` sends exactly its own case to the
      `stored` backstop ("NOT recovered: an I-box store ran ahead" at 4244,
      4260, 4276, 4292, 4308, 4324): its WHERE moves to 4247, 4263, 4279,
      4295, 4313, 4327, its target takes the stored word (Z: 0), and X6/X7
      become 1 (SIC: X6 only); MEMREADS 155 (Z 154, SIC unchanged), CYCLES
      1466 for SR and Z. The other six cases pass in each run;
    - the nullify rule broken (StretchRecovery `since`'s word loop walked
      oldest first, so the YOUNGEST level wins): only x9 fails, holding
      0x0000200003440135, the LVI's value 1 over the preset count and
      refill. A first form of this injection (`!isValid(w)` in the loop)
      was stopped after 32 minutes of bsc elaboration, unfinished; the
      loop-order form built in the usual time.
  - Full suite on `8eef6991` (`a9s4.log`): GREEN, "All regression tests
    passed.", no FAIL lines but the two expected UNREPRODUCED ones (printed
    twice). 445 `HALTREPORT_ALL` lines: the 444 of master ab99be09's
    `a9s3.log` byte-identical, in order, plus the one new
    int_recovery_index_stores line (cycles=1469 memreads=156), right after
    int_recovery_levels' (`diff`: one added line, none changed). The bsv/
    changes of this step are comments only. The doc corrections after the
    run (the DERIVED labels, Fig 3.2.26, the slot's page time) are docs
    only.
- **Step 3, part 1, 2026-12-01: MEASURED FIRST, then the structure, switched
  off.** The page: Perf. Char. Vol. 1 printed pp.3-22/3-23 (PDF 40-41),
  "I-box Instructions" item 2 (quoted in StretchCore at `iboxLevels`).
  - The clock is 0.3 µs (`atlas_oracle.md`: residuals "in clocks of 0.3
    µs"; Table 9's 3.0 µs loop = 10 clocks, A7), so 0.9-1.2 µs is 3-4
    clocks.
  - WHERE THE MODEL CHARGED IT: nowhere. No I-box instruction loaded a
    level except an I-box store into core behind a pending level
    (`holdStoreInLevel`), and that level retired in its one arm clock; the
    note at `storeNeedsLevel` said the page's time "is not charged for any
    I-box level". Every I-box instruction completed in its dispatch clock
    and took no slot.
  - IS IT INSIDE THE FITTED BUDGETS? No, and it cannot be, by structure.
    The budgets (`iboxBudget`: `budgetClocks`, `branchBudget`,
    `modifyClocks`, `xmitFirstBudget`) are I-box time (`pseq`), serial with
    the NEXT I-box instruction. The page's time is head-side time, serial
    with E-box action, and says nothing about the I-box. The atlas cannot
    see it either: GENER repeats ONE instruction (`atlas_oracle.md`), so on
    PDF 102-112 there is never an E-box level next to an I-box level, and
    the smallest I-box budget, 6 clocks (`iboxCycles` 3, doubled), is longer
    than the level's 3-4. So each level is processed before the next
    dispatch and nothing waits on it. (PDF 102-112 before and after: part 2.)
    The A6 note "no residual left to fit" is right for a plainer reason: its
    ni_ibox / ix_ibox columns are VFL instructions with an operand in index
    storage (`atlas_oracle.md`, e.g. PDF 147 L ni_ibox), E-box instructions;
    those pages hold no I-box instruction at all. The A8 (b) note that the SX / SV
    / SC / SR direct cells are 2-9 clocks short "until that time exists" is
    therefore not closed by this time: on those pages it is hidden too.
  - So there was no time to move out of a budget, and no structure with a
    live level can be byte-identical: a live level occupies a slot, and the
    suite's recovery decks run I-box instructions ahead of pending levels by
    design (int_recovery_levels case A's SX ahead of a multiply), where a
    slot taken changes when the next level loads.
  - THE STRUCTURE (StretchCore, `iboxLevels`, `iboxLevelClocks`,
    `loadIboxLevel`, `rl_ilev_timer`): every I-box instruction completed
    outside the interruption instruction loads one level at the tail (its
    held store level, or a level with no store, kind LaIxRec / LaNoop,
    descriptive); with the look-ahead full it does not dispatch; at the head,
    once no level is in the E-box and the units have terminated, the level is
    processed for `iboxLevelClocks` = 3 (CHOSEN: the page's lower figure; no
    page splits 0.9-1.2 by level) clocks, the last its retirement, and no
    E-box level is removed meanwhile. The old index contents stay in
    StretchRecovery's levels (part (a)). Refactors that apply with the switch
    either way: `lveBehindStore` and the E-box register `waitFor` scan skip a
    level with no store; `rl_store_retire` releases a captured store only for
    a level that has one. This milestone lands it with `iboxLevels = False`.
  - FOUND on the way: the first build starved `rl_prepare` (the timer, more
    urgent, conflicted with it through `ilevFrom`; the deck ran to the step
    cap). `ilevFrom` is a ConfigReg; `bsv/check_schedule.py` passes.
  - New deck `decks/ibox_level_time.strap` (census 896 -> 897 in
    check_strap2_punch / check_strap2_vletable; strap2_compare `same`):
    eight FP divides, each followed by an LVI, an E-box-limited stream.
    Switch off: CYCLES 243, the divides removed at 51, 77, ..., 233, every
    26 clocks. Switch on (scratch build, traced): removed every 29 clocks
    (+3, the level between them; the look-ahead fills and the I-box waits
    for a slot, LVI at 2054 dispatched only after the level at 2050
    retired), CYCLES 284: +21 over the seven gaps, +20 at the end. The end:
    with the switch off the halt (`BEW, $`, which drains the levels) is
    taken 9 clocks after the last divide's removal, while the divide is
    still terminating, because no level is left to wait for it; switched on,
    the last LVI's level waits for the divide to finish (26) and takes its 3.
  - Full suite on `64e90776` (`a9s5.log`): GREEN, "All regression tests
    passed.", no FAIL lines but the two expected UNREPRODUCED ones (printed
    twice). 446 `HALTREPORT_ALL` lines: the 445 of `a9s4.log` byte-identical,
    in order, plus the new ibox_level_time line (cycles=243 memreads=19)
    after int_recovery_index_stores' (`diff`: one added line, none changed).
- **Step 3, part 2, 2026-12-01: the switch turned on, MEASURED, NOT LANDED
  (a measured stop).** `iboxLevels = True` in a scratch copy of `64e90776`,
  nothing else changed, so every difference below is the switch's.
  - Atlas, own build dirs, switch on (the copy) against switch off. The
    PDF 102-112 "before" ran on the pre-edit tree `fa02f0dc`, the divide
    "before" on `64e90776`; `a9s5` shows the two behave the same:
    - PDF 102-112 (156 cells): 152 identical. The four PDF 112 BAL BZAL
      ARITH RESULT IND cells move -0.0008 to -0.0011 clock per instruction
      (8-11 clocks over GENER's 10,000-instruction run); cause INFERRED, not
      traced: the set-up's or the end's halt now waits behind an I-box level
      (below), and the subtraction of GENER's baseline carries it.
    - The divide pages (`--instr /`, 544 cells, FP and VFL): every cell
      +0.002 to +0.018 clock per instruction, i.e. +20 to +179 clocks per
      run. Cause INFERRED, not traced: the closing CB's level between two
      divides once per pass of 1,000, and the halt waiting behind the last
      CB's level for the last divide. It does not close: that would be at
      least 10 x 3 = 30 clocks, and 64 cells moved by 20. All are under the pages' printed resolution
      (.01 µs, 0.033 clock).
    - So the atlas neither confirms nor refutes 3 clocks: GENER cannot show
      an I-box level between two E-box levels. Only a mixed stream can, and
      the volume prints none (no source for the 3-4 split either).
  - Suite (`a9s5x.log`, RED as expected): 194 of the 445 `HALTREPORT_ALL`
    lines move (189 slower, 5 faster; MEMREADS in 15), among them the MCP
    boot +315, MCP's own IOD deck +2125, the JA BB6B / BM6A whole passes
    (+1,743,420 and +245,614 clocks), the C22-6578 and recovery decks. Cause
    classes seen in the traced deck: (1) each I-box level between two E-box
    levels adds 3 clocks to the E-box's timeline and fills a slot, so the
    I-box stalls on a full look-ahead (Perf. Char. p.3-23 item 3, "The E-box
    overlapping cannot be effective unless I-box instructions are well
    dispersed"); (2) a draining instruction (B, BD, BEW, T, EX, I/O ...)
    and the interruption now wait for the I-box levels, which wait for the
    E-box to finish: before, a halt or a drain could be taken while the
    last E-box operation was still terminating; (3) an I-box store into
    core behind an I-box level is now held in a store level (`storeNeedsLevel`
    sees any level), the MEMREADS moves INFERRED to come from this and from
    reads a cancelled level no longer makes. Not attributed section by
    section; that is the work left.
  - Two data checks fail (and two sections fail on exit status: those two,
    and the smoke test, which did not run at all: my scratch copy's rsync
    excluded `bsv/build*`, which took `bsv/build.sh` with it; a tooling
    error, not a finding):
    - int_recovery_levels case B: the TI after `LVI $X8` now drains behind
      that LVI's level, which waits for the interrupting multiply, so the
      interruption lands first and is RECOVERED (whereb 4253, x8 0, dstb 0):
      class (2). The `stored` backstop is then reached by no deck: "NOT
      recovered" appears once in `a9s4.log` and `a9s5.log`, none in `a9s5x.log`. Repaired in a
      scratch copy by putting the TI first (`NEXTB TI ...` then `LVI $X8`):
      "NOT recovered: an I-box store ran ahead" at 4253 again, dstb 7, whereb
      0x0213e00000000000 (the LVI, 4255), x8 0, CYCLES 479, MEMREADS 47.
    - MCP runs GO,FORTRAN: check 8, the stop at the spooler's wait, finds the
      PC at 152236, one half-word before l.17's ,DRIO (152237). Not traced,
      no class attributed.
  - Do the recovery and box decks still discriminate with the switch on?
    (scratch builds, exact restore by copy, `cmp` identical):
    - int_recovery_levels J1 (`indexStoresByLevels` False): caught, case A
      back at the backstop (wherea 4240, where it was 4242 with the switch
      off; x5 x6 x7 1).
    - int_recovery_index_stores, SV dropped from `storeGivenBack`: caught,
      as before (NOT recovered at 4244, w1 4247, x1 x6 x7).
    - all three box releases and `liftHoldClocks` False together (one
      combined probe, not each deck's own switch alone):
      fp_box_hold_store 310 -> 312 / MEMREADS 33 -> 34, div_box_release
      926 -> 935 / 72 -> 73, dec_box_release 888 -> 895: caught.
      vfl_box_release 988 -> 988, MEMREADS 77 -> 77, every data check
      passing: NOT CAUGHT. INFERRED, not traced: its case T runs twelve
      LVIs beside the held multiply level, and with a slot each they stall
      on the full look-ahead whether or not the box releases. It needs
      reshaping before step 3 can land.
    - Not re-run with the switch on: vfl_box_release's K1 and IH,
      int_recovery_levels' J2 and J3, the other five dropped stores and the
      nullify injection of int_recovery_index_stores.
  - What landing step 3 needed (done in step 4, below): reshape case B
    and vfl_box_release case T; re-run the injections; trace check 8; the
    smoke test; attribute the moves; re-pin; the new deck's pin with its
    injections; a full suite.
- **Step 4, 2026-12-01: the I-box levels LANDED ON** (StretchCore
  `iboxLevels = True`).
  - Reshaped so that they discriminate again (each deck's header and run
    block say how):
    - int_recovery_levels case B: the TI first, then `LVI $X8` (the
      reshape step 3 found). WHEREB 4255, X8 0, DSTB 7, CYCLES 479,
      MEMREADS 47. "NOT recovered" is reached again.
    - vfl_box_release case T: ST, the box's level, LX and seven V+ICRs,
      then the SX (24 LVIs filled the look-ahead, so RVFL changed nothing;
      an LX is refused beside the held level, which the V+ICRs are not).
      PC 4286, CYCLES 914, MEMREADS 70.
    - int_recovery_index_stores case 6: the SIC + B first in its trail.
      Behind `LVI $X6` the B drained behind that LVI's level, the
      interruption landed first and the SIC injection passed every check.
      CYCLES 1469 (as before), MEMREADS 155.
  - MCP GO,FORTRAN check 8 (stop 152236, not 152237): TRACED, a bench
    sampling artefact, not a model bug. The bench stopped at the B
    (152236) and read the PC a clock later. The B drains (iboxHazard) and
    waits 3 clocks for the level of the instruction before it (loaded at
    clock 3,596,001, processed 3,596,002-004), so the PC still read
    152236. The stop is now the half-word after the B (the ,DRIO, reached
    only once the B has executed); `tests/check_bss_mcp_go.py` stage8().
  - Injections, switch on, each alone on the real file, reverted by an
    exact inverse edit, the bsv/ diff identical after each (except one
    run where a deck header was edited mid-run; the script now compares
    bsv/ only). Every one caught:
    - RDIV: div 935 / 73 only; RDEC: dec 895 only; RVFL: vfl 916 only
      (each run on all three box decks).
    - K1 (vfl): wheres 4251, stws, CYCLES 943, MEMREADS 68, case S not
      recovered. IH (vfl): zout 0x1400000 only.
    - J1: wherea 4240, x5 x6 x7 1, 490 / 46. J2: x5 x6 x7 1. J3: whereb
      4253, MEMREADS 49.
    - SV, SC, SR, SVA, Z dropped (reshaped deck): NOT recovered at 4244 /
      4260 / 4276 / 4292 / 4308, the target, x6, x7, CYCLES 1477-1481,
      MEMREADS 154. SIC dropped: NOT recovered at 4324, w6 4326, x8. The
      youngest level wins: x9 only.
    - ibox_level_time: `iboxLevelClocks` 3 -> 0 gives 276; the level not
      loaded gives 243 (the switch-off count); the overlap allowed
      (rl_ilev_timer without the E-box idle) gives 246.
  - Attribution. A scratch copy counted, per halt, six classes with
    `$display` counters (A6's method). It was rebuilt and its suite run
    (`a9i1.log`), and every HALTREPORT matched the uninstrumented run
    except the two reshaped decks. The counts:
    - lev: I-box levels loaded;
    - proc: timer clocks;
    - full (1b): the I-box stalled on a look-ahead full of I-box levels;
    - drain (2): a drain or the halt waited behind I-box levels only;
    - int (2): a due interruption waited behind them;
    - hold (3): an I-box store was held in a store level only because
      I-box levels were pending.
    A move with lev > 0 and the other four 0 is class 1a: a level
    processed between two E-box levels pushes the E-box's timeline.
    - 446 halts: 251 same, 195 moved. By class: drain only 104; 1a only
      40; drain+hold 15; drain+int 9; int 4; full 3; hold 3; full with
      drain and/or int and/or hold 9; drain+int+hold 1; no A9CLASS line 8
      (JA BM6A / BB6B, MCP's own IOD deck, Problem 2.8 as printed: benches
      that stop on a PC). Every moved halt with a class line has lev > 0.
    - So the dominant cause is (2): the halt or a drain now waits for the
      last E-box operation's units to terminate. Before, it could be taken
      while they were still running. The big movers are all drain-heavy:
      the PAU CHKSSR +267 (drain 266), Problem 2.12 +546 (450), the MCP
      loader runs (+218 to +928, drain 201-801), LTRS +133 (126), decimal
      LFT +109 (104). The JA passes (+1.7 M) have no class line.
    - Every re-pinned CYCLES / MEMREADS pin (34 sections plus the four
      decks above) carries its own counts beside it in run_tests.sh.
    - Look-ahead timing, four loads, 122 -> 152 (bound 140 -> 175, chosen):
      TRACED. The NOP's level waits 28 clocks at the head for the last
      load's units, takes 2 more, and the halt waits behind it. The L/+/ST
      loop 925 -> 1007 (bound 1000 -> 1100, chosen): drain 35 by the
      counts, the rest class 1a, INFERRED.
    - Faster than the switch-off baseline: vfl_box_release (-31, the
      reshape), int_recovery_levels (-4, the reshape: the LVI no longer
      runs before the interruption). Three are NOT traced, labelled
      INFERRED: FP BOX hold store 311 -> 310 (int 1), FP internal operand
      235 -> 234 (lev 2, nothing else), FP add double indicators F208D
      466 -> 462 (lev 10, nothing else). With no wait counted, the likely
      cause is that a level moved an E-box removal onto a different
      clock, against a fetch or a memory-unit return. A switch-on trace
      of F208D was taken; no switch-off trace was taken to compare.
      (All three TRACED in step 5 part 1, below.)
    - MEMREADS moved in 16 sections, all INFERRED, not traced (14 TRACED
      in step 5 part 1, below; MCP's two not). They are
      reads a level delays past a cancelled branch (fewer), or a fetch
      restarted once more behind a drain (more). The sections:
      - DF suppressed +2; DF address alarm -2; DF every fetch-type -2;
      - MCP's IOD deck +6; MCP IPL with options +2;
      - index read after a progressive write +1;
      - divider -1; VFL multiplier -7 (reshape);
      - recovery "runs again once" +5; "never made" +1;
      - int_recovery_levels -2 (reshape); index stores -1 (reshape);
      - decimal unsigned store +1; L/+/ST loop +1;
      - EX +2, EX address alarm +2.
  - Atlas on the landed tree (d26e072a; `atlas_oracle.py --rebuild`, its
    own build-atlas / simbuild-atlas directories): PDF 102-112 one page
    at a time, and `--instr /` (544 cells). Every TSV is byte-identical to
    step 3's switched-on run (scratchpad a9s3x `after_*.tsv`). So step 3's
    atlas numbers above hold on the final tree.
  - Full suite on d26e072a (`suite_bg.sh`, 1225 sections, smoke test
    included): GREEN, "All regression tests passed.", the only FAIL lines
    the two expected UNREPRODUCED p359 literals. Every HALTREPORT_ALL line
    equals the instrumented run's, except int_recovery_index_stores (the
    reshape came after that run).
  - "Sometimes more": Table A-2 (`spec_lookahead.md` 1.7) gives the
    multi-level I-box instructions:
    - B / BR / BE / NOP: NOOP + test; BD: test + NOOP; BEW: NOOP + two
      tests;
    - RNX and T / SWAP: test, their store(s), NOOP; EXIC: N stores;
    - SIC with BEW: store + two tests; SIC with a taken CB / CBR: IX
      recovery + store.
    RECORDED, NOT BUILT: the model loads one level per I-box instruction
    (built behind a switch in step 5, below).
- **Step 5, 2026-12-02, part 1: step 4's INFERRED moves TRACED.**
  - Method: a scratch copy of the landed tree (d26e072a's model) with two
    temporary displays: one line per clock from a read-only rule (the
    prepare pc, the look-ahead count and head, the I-box level timer, the
    E-box state, which arms are up, the read count), and one line per
    storage read in StretchMemory's MBCU (address, channel tag). Every
    traced run's HALTREPORT equals the baseline's, switch on and off. Each
    section was run with `iboxLevels` True, then False (one rebuild), and
    the two traces compared event by event (removals, I-box level
    retirements, prepare-pc changes, reads). The scratch copy was deleted;
    the committed model was not edited.
  - The three faster sections, all TRACED:
    - FP BOX hold store 311 -> 310: an arm-chain collision. Off, the SIC
      / SX store level at the head (4244) retires the clock it arrives
      (clock 255); rl_store_retire's arm excludes rl_prepare's
      (armPrepare needs !armStoreRetire), so 4248's preparation slips a
      clock (dispatch 257). On, the level must first be processed 3 clocks
      (ilevDone), so its retirement leaves that clock and 4248 dispatches
      at 256; every later event is one clock earlier.
    - FP internal operand 235 -> 234 and F208D 466 -> 462: the order of
      the look-ahead's operand fetches. StretchLookAhead `collect` issues
      one operand fetch a clock, to the LOWEST-NUMBERED SLOT that wants
      one, not to the oldest level. An I-box level (the TI's at 2049; in
      F208D an earlier I-box instruction's) moves every later level one
      slot round the ring, so two levels fetching the same word (FONE,
      word 1152; F208D's word 9242, levels 13521 / 13522) are served in
      the other order. In F208D the head's fetch now goes first (removed
      at clock 148, not 156: 4 clocks to the end); in the internal-operand
      deck the head's goes later (2060 removed 8 clocks later) but the
      younger loads' operands are then waiting and the run ends one clock
      sooner. A MODEL property, not a page: no source here says the 7030's
      look-ahead served its operand fetches in slot order rather than by
      age (Buchholz §15.5 has the I-box initiate each level's fetch when it
      loads the level). Recorded, not changed.
  - The 16 MEMREADS moves. The non-MCP 14 were traced; the read
    multisets (before the halt) differ exactly as the pins do:
    - (A) a prefetch past the halt: index read after progressive +1
      (word 1085, after the BEW, $ at 1084), decimal unsigned store +1
      (238 after 237), L/+/ST loop +1 (38 after 37). The halt waits behind
      the I-box levels, long enough for the instruction fetch to read the
      next word before the halt is reported.
    - (B) an interruption recovery that refetches: DF suppressed +2
      (2177, 2175: the I-box instruction at 4351 ran ahead of the
      interrupting E-box level, behind which an I-box level now waited;
      the recovery cancels it and refetches), recovery "runs again once"
      +5 (2120, 2121, 2124, 2125, 2127: recoveries cancel 2 / 2 / 4
      younger levels where they cancelled 1 / 0 / 2), "never made" +1
      (2118, recovery to 4236 cancels 3 levels, not 1; two operand fetches
      also swap order, the slot rule above).
    - (C) the reverse: with the look-ahead full of I-box levels the I-box
      stops earlier, so fewer instruction words are read ahead of an
      interruption: DF address alarm -2 (2131, 2132: off, the I-box at
      4262 ran ahead and was recovered and refetched), DF every
      fetch-type -2 (2493-2495 and 2512-2514 not read ahead, 2489-2490
      and 2508-2509 read after the recoveries), divider -1 (2127).
    - (D) EX +2 and EX address alarm +2 (2571 / 2572; 3351 / 3352): an
      EX drains first, and now waits for the I-box level of the
      instruction before it; in those 3 clocks the instruction fetch reads
      the next word, which the EX's own fetch restart reads again. One
      read per EX, two EXs per deck.
    - The three reshaped decks: their step-4 deltas compared the old deck
      (off) with the new (on). On the current decks: VFL multiplier 0
      (70 / 70), int_recovery_levels -1 (2122: class C), index stores -1
      (+2171, -2155, -2157: classes B and C; three operand-fetch pairs
      swap order, the slot rule).
    - MCP's IOD deck +6 and MCP IPL with options +2: NOT TRACED. Each run
      is about 6.5 million clocks; the per-clock trace would be about a
      gigabyte a run, twice, against a disk 7 GiB above its floor. By the
      classes above they are INFERRED to be A-D, not traced.
- **Step 5, 2026-12-02, part 2: Table A-2's extra I-box levels, built
  behind `iboxMultiLevels`.** Table A-2 sheet 2 (Perf. Char. Vol. 1
  printed A-11, PDF 70) was read in the image at 300 dpi. It gives the
  levels of the I-box instructions that load more than one: B, BR, BE
  and NOP "NOOP, test"; BD "test, NOOP" with "LA pre-cleared"; BEW
  "NOOP, 2 test levels"; SIC BEW "store, 2 test levels"; SIC CB and
  SIC CBR "if branch taken: IX Rec., Store". (The print reads "XK BE"
  in the SIC rows, presumably SIC BE.)
  - Model (`StretchCore.bsv`, the note at `iboxExtraLevels`):
    - `iboxExtraLevels` gives the count of extra levels for each row.
      They are owed (`ilevOwed`) when the instruction completes.
    - Their own rule, `rl_ilev_extra`, loads them one a clock. It takes
      `rl_prepare`'s place in the arm chain (`armIlevExtra`) and needs
      a free slot. Until they are loaded, the I-box prepares nothing
      (`rl_prepare`, `prepWouldAct`) and no interruption is taken
      (`armInterrupt`). This is the rule for k levels: one a clock, in
      successive clocks, each needing its slot.
    - A wrong-guess cancel or an interruption recovery clears the owed
      levels.
    - Each extra level is processed like the first: `iboxLevelClocks`
      (3, CHOSEN, no page) at the head, after the units terminate.
    - The level kind (LaTest, LaNoop, LaStore, LaIxRec) is descriptive
      only.
    - "LA pre-cleared" is the drain `iboxHazard` already makes before
      every unconditional branch but NOP. No other mechanism is cited.
  - RECORDED, NOT BUILT:
    - BD's second level. No deck shape tried sees it: BD's I-box budget
      already charges "+2 LA drains" (StretchTiming `iboxCycles` 11),
      which in this deck outlasts both levels' processing (measured:
      479 with the level and without it). That building it would count
      the same time twice is INFERRED, not sourced.
    - SIC BD's "pre-cleared by 2 test levels": the levels column prints
      one store, and the page does not say whether two test levels are
      loaded besides it.
    - RNX, T/SWAP and EXIC: their stores are not held in store levels
      (the NOT HELD note at `storeNeedsLevel`). They are blocked on that
      item (Left, "stores made ahead ... by T/SWAP/RNX").
  - Deck `ibox_multi_level_time`: FP divides with one row between each
    two, and a draining `B` after each row. The drain waits for the
    row's levels, so each extra level still pending shows as its
    processing time. The first draft had no drains, and there only NOP
    and BEW showed; the rest hid behind the branch's own I-box time and
    the next divide's operand fetch.
    - CYCLES 458 with the switch off and 479 with it on. Wait-class
      counters (scratch build, below) count 21 clocks of drain held only
      by extra levels. The split by injection: NOP 3, B 3, BE 3, BEW 6,
      SIC BEW 3, SIC CB 3.
  - Injections, OBSERVED (switch on, scratch copies; only CYCLES fails):
    - NOP, B, BE, SIC BEW (both), SIC BEW (second only), taken SIC CB:
      476 each.
    - BEW (both): 473. BEW (second only): 476.
    - BD (before it was backed out): 479, NOT CAUGHT.
    - The structural parts (part 3's scratch runs; recorded at
      `rl_ilev_extra`):
      - The slot test removed: caught by the divider box-release deck
        (921 -> 910) and CONNECT TO MEMORY (539 -> 512), not by this deck.
      - `rl_prepare`'s owed-level stall removed: not caught by the four
        decks tried (this one, CWF DF, divider, CM). INFERRED redundant:
        a level stays owed only while the look-ahead is full, when the
        next instruction has no slot either.
      - `armInterrupt`'s `ilevOwed` test removed, and either clear
        removed: not caught by the five decks tried (DS/BB, I/O status,
        branch guess, int_recovery_store, int_recovery_levels). All five
        have xfull 0, where a level is owed for one clock, so they are
        the decks least able to catch these. To try before landing: DF
        every fetch-type, FP M+ protected and vfl_refill_df (xfull > 0
        with int > 0).
    - BUILT, NOT SEEN:
      - BR and the taken SIC CBR have no deck case. Their I-box budgets
        exceed B's and CB's, which is how BD's level hid.
      - SIC BEW's second extra level: n = 1 and n = 0 both give 476.
        That it is processed inside the SIC's own I-box time is
        INFERRED.
      Landing needs a deck case for each, or a back-out.
  - Switch off: suite GREEN on 5e552821 (`scratchpad/s5/m2off.log`;
    FAIL lines only the two expected p359 ones, twice). Its 447
    HALTREPORT_ALL lines equal a9final.log's 446 plus one inserted line,
    the new deck's 458, in order (diff).
  - Schedule, switch on: `check_schedule.py` PASS on the ON core's
    `mkStretchCore.sched`. No G0010 names `rl_ilev_extra` or the
    counters' rule.
- **Step 5, 2026-12-02, part 3: switched on, measured, NOT LANDED**
  (`iboxMultiLevels` stays False). This is step 3 part 2's precedent.
  - A scratch copy (switch on, the levels marked `target: 1`) counted
    wait classes per halt, A6's and step 4's method:
    - xlev: extra levels loaded;
    - drain: an I-box instruction held by `iboxHazard` while every
      pending level is an extra one;
    - int: a due interruption waiting behind extra levels only;
    - full: the I-box held by a level owed into a full look-ahead
      (`xfull`, `xlost`);
    - ebox: an extra level at the head with an E-box level behind it.
    The rest is step 4's "1a", by elimination, not proven.
  - The suite run (`m3inst.log`): 447 halts, 400 unchanged, 47 moved.
    - The only FAIL lines are CYCLES and MEMREADS pins, in 20 sections;
      no functional check fails.
    - By class: drain 12; drain+full 6; drain+ebox 5; drain+int 4;
      full+ebox 4; drain+int+full 3; ebox 1; 1a 7; no class line 5.
    - The 16 halts whose A9X line fell outside the log's tail were rerun
      alone. The "no class line" halts are MCP-DECODE, ASSIGN, MCP's own
      IOD deck and JA BB6B CHECK and PASS. Those benches stop on a PC, so
      `haltedReg` never rises; the BB6B rerun was stopped. The counts do not sum to the deltas: for example, routine
      148's +216 is drain 72 with xfull 48.
  - Six re-pins have no proven cause, so the switch stays off.
    - Four are faster: index_after_level -8, the I-box index
      instruction behind a pending store -1, the divider box release -5
      (and 3 fewer reads), and int_recovery_index_stores -2.
    - Two are 1a, with every wait class 0: int_recovery_store +7 and
      int_recovery_levels +1.
    - index_after_level was traced on and off. Its one extra level is
      the opening NOP's test level (xlev 1). The I-box runs one clock
      earlier from then on. At 2117 the head's operand arrives 6 clocks
      earlier with the switch on (headReady at 878 against 884). This is
      the part-1 lowest-slot-first fetch order by its look; proving it
      needs a read-address trace, which this part did not rebuild. NOT
      TRACED.
  - Also open:
    - Re-running step 4's recorded injections on the switched-on tree.
    - MCP-DECODE +220, ASSIGN +238, MCP's own IOD deck +1,024, and JA
      BB6B (CHECK +666,596, PASS +1,009,964; 2.1% and 0.7% of the runs):
      no class line, NOT ATTRIBUTED. The bootstrap +232 and IPL-options
      +953 rows beside them are drain+ebox.
    - FP noisy mode -4 and the maintenance-bits register -8: faster
      sections with no pin, INFERRED (1a, and full+ebox).
    - "Look-ahead timing: four loads" moves 152 -> 155 (drain 3, the
      NOP's test level) and stays within its `CYCLES<=175` bound.
  - Schedule, switch on: `check_schedule.py` PASS on that core's
    `mkStretchCore.sched`; no G0010 names `rl_ilev_extra`.
- **Step 6, 2026-12-02/03: part 3's open items, worked in order.**
  - Method (scratch copy of the tree, `iboxMultiLevels` True, one build
    directory per variant; the committed model was not edited for any
    measurement): a per-clock trace line from a read-only rule (prepare pc,
    look-ahead count and head, the I-box level timer, which arms fire, owed
    levels), a per-clock line of the four slots (pc, I-box, data valid, and
    the ring's head), and one line per storage read in StretchMemory's MBCU
    (address, channel tag; tags 3-6 are slots 0-3). Each traced run's
    HALTREPORT equals the untraced run's, switch on and switch off.
  - FOUND first: `oweIboxLevels`' level literal had no `fwd` field (A6
    added the field after step 5), so with the switch on an owed level
    carried an unspecified `fwd`. Its only effect would be in
    StretchLookAhead `collect` (a `fwd` level is not sent its fetch; an
    I-box level has no operand) and in `fwdPending`, gated by
    `storeFetchForwarding` (False). Set to False. With the switch off the
    literal is never written (`n` is 0), so nothing moves.
  - (1) THE SIX UNPROVEN RE-PINS, TRACED (switch on against off, event
    by event):
    - Five are the part-1 SLOT-ORDER RULE (StretchLookAhead `collect`
      issues one operand fetch a clock, to the lowest-numbered slot that
      wants one; MODEL, no source for either order). Each extra level
      loaded earlier moves every later level one slot round the ring, so
      where the head and a younger level fetch from the same storage unit
      (the second read waits about 8 clocks behind the first), the two are
      served in the other order:
      - index_after_level -8 (2998 -> 2990): the opening NOP's test level
        (xlev 1) moves every later head from slot 3 to slot 0. Four heads
        that share word 1141 with younger levels (2078, 2117, 2143, 2156)
        are served first instead of 8 clocks behind a younger level's
        fetch: removals -1, -5, -1, -1.
      - the I-box index instruction behind a pending store -1 (1487 ->
        1486): the same NOP; head 2132 (word 1073, TMP, shared with the
        next two loads) moves from slot 3 to slot 0, operand valid at 1306
        not 1322, removed one clock earlier (the E-box, not the operand,
        then bounds it).
      - int_recovery_index_stores -2 (1469 -> 1467): heads 4241 and 4305
        (word 3265, NZF0) move from slot 3 to slot 0 and are fetched one
        clock before the next level's word 3264: -1 each.
      - int_recovery_store +7 (588 -> 595): head 4233 moves from slot 3 to
        0 (-1); then head 4247, the case's second `/(N), NZF0`, moves from
        slot 0 to slot 2, and the younger 4249 (`*(N), NZF0`, the same
        word) in slot 0 is served first: the head's operand comes 8 clocks
        later (valid at 338, not 331). Net +7.
      - int_recovery_levels +1 (479 -> 480): head 4250 (word 3265) moves to
        slot 3; the younger 4251 (word 3264) in slot 0 is fetched first,
        the head's operand one clock later.
    - The sixth is class 1b, the look-ahead full: the divider box release
      -5 and 3 fewer reads (926 -> 921, 72 -> 69). Case S's trail opens
      with three NOPs. With the switch on the first NOP loads NOOP + test,
      the look-ahead holds four levels (L, /, both NOP levels) and the
      I-box stops at the second NOP (from clock 300). Switched off it goes
      on to prepare 4250 (the SX). At the interruption's recovery (clock
      327 both) the off run still has that SX's I-box budget running
      (`pseq` 5) and refetches 4247's words (2123, 2124); the on run takes
      the interruption at once (6974 at 329). -8 at removal 4, the reads
      2126 (read ahead) and 2123/2124 (refetched) not made; the end delta
      -5.
    So the six moves have causes. Five rest on a MODEL rule (the slot
    order); that is recorded, not changed (Left, below).
  - (2) STEP 4'S INJECTIONS, SWITCH ON. Each in its own copy of the
    switched-on tree (scratch `bin/inj4.py`, the same edits step 4 made),
    each deck's checks compared with the uninjected switched-on run (the
    switch-off pins fail CYCLES in both; a change in the failure set or
    the counts is a catch). Every one caught:
    - RDIV: div 930 / 70 only. RDEC: dec 898 only. RVFL: vfl 919 only
      (each on all three box decks; the uninjected counts 921 / 69,
      891, 917).
    - K1: vfl wheres 4251, case S NOT recovered, 949 / 68 (as step 4);
      dec the same failure, 898 / 74. On div only CYCLES moves (921 ->
      919), where switched off K1 fails case S (NOT recovered at 4247,
      wheres, stws, 954 / 70): the switch cost the div deck its
      discrimination. Cause, from (1): case S's first NOP's test level
      fills the look-ahead, the I-box stops at the second NOP, and the SX
      never runs ahead. RESHAPED (landed with the switch, below): case S
      has one NOP, not three. Measured on scratch variants, switched on:
      0 or 1 NOP and K1 fails case S; 2, 4 or 5 NOPs and only CYCLES moves;
      three LVIs instead of the NOPs catch nothing (on or off). With one
      NOP: on 929 / 72, PC 4296; K1 NOT recovered at 4247, wheres, stws,
      x9, 957 / 70; RDIV 938 / 73 only; IH zout only. Off 925 / 72; K1 the
      same failure, 954 / 70.
    - IH: zout on div, dec and vfl (dec also 891 -> 888).
    - J1: NOT recovered at 4237, wherea, 490 / 46. J2: x5 x6 x7. J3:
      whereb, MEMREADS 49. (As step 4.)
    - SV, SC, SR, SVA dropped: NOT recovered at 4244 / 4260 / 4276 /
      4292, the target word (w1-w4), its index (x1-x4), x6, x7, CYCLES 1481 /
      1481 / 1477 / 1480, MEMREADS 154. (As step 4.)
    - Z dropped: NOT recovered at 4308, w5 x5 x6 x7, 1479 / 154. SIC
      dropped: NOT recovered at 4324, w6, x8. The youngest level wins: x9
      only. (As step 4.)
    - ibox_level_time: `iboxLevelClocks` 3 -> 0 gives 276; the level not
      loaded 243; the overlap allowed 246 (as step 4; the deck has no
      multi-level row, its uninjected count is 284 both ways).
    (A first pass ran the last nine on the wrong run lines -- the scratch
    run_tests.sh has one extra line -- and printed no count; rerun on the
    right lines.)
  - (3) CLASS LINES FOR THE FIVE BENCHES THAT STOP ON A PC. Part 3's
    counting rule printed its line only when `haltedReg` rose, which a
    bench that stops on a PC never sees. The scratch build here prints the
    line in every clock a counter moves, so the last line before the
    bench's HALTREPORT is its final count (the benches run through
    `BSV_DIR`, each with its own tape). Every HALTREPORT equals part 3's
    switched-on count. (Counters as in part 3: drain, int, full = xfull or
    xlost, ebox; counts are clocks, and do not sum to the deltas.)
    - MCP-DECODE +220: xlev 573, ebox 36, every other class 0: class ebox
      (an extra level at the head with an E-box level behind it) and 1a.
    - ASSIGN +238: xlev 601, drain 15, ebox 39: drain+ebox.
    - MCP's own IOD deck +1,024: xlev 2519, drain 94, int 58, ebox 141:
      drain+int+ebox.
    - JA BB6B CHECK +666,596: xlev 154,467, xfull 154,470 (xlost 8,130),
      ebox 414,594, int 7, drain 0: full+ebox+int. About one clock of
      full look-ahead per extra level (xfull 154,470 against xlev
      154,467): the levels are owed into a look-ahead the pattern loop
      keeps full.
    - JA BB6B PASS +1,009,964: xlev 2,410,995, xfull 309,814 (xlost
      16,306), ebox 635,334, int 7, drain 2: full+ebox+int, the rest 1a
      by elimination. Unlike CHECK, most extra levels here find a free
      slot (xfull about one in eight of xlev); their head time (xhead
      7,232,985 clocks) is mostly overlapped.
  - (4) THE THREE ROWS BUILT BUT NOT SEEN: two now have deck cases, the
    third is caught but only in part.
    - decks/ibox_multi_level_time gains two rows, each between FP
      divides with its drain as the others: C8 `BR, 0` (taken to the B
      just after it: p.40 adds 0 to the stepped counter) and C9 `SIC, W3`
      + a taken `CBR, $X2` (X2 5 -> 4). CYCLES 570 switched off (was
      458), 597 on (+27: NOP, B, BE, SIC BEW, SIC CB, BR, SIC CBR 3 each,
      BEW 6). `strap2_compare.py` on the deck: same.
    - Injections, switch on, the row's extra level not loaded: BR 594,
      the taken SIC CBR 594: both SEEN. NOP, B, BE, BEW's second only,
      SIC BEW (either) 594; BEW's two 591; the taken SIC CB 594.
    - SIC BEW: dropping its second extra level (n = 1) and both (n = 0)
      give the same 594, so the deck catches any change from n = 2 but
      cannot tell one extra level from none. That one level's time hides
      inside the SIC's own I-box time is INFERRED, not traced (as step
      5). Kept, with that recorded.
  - (5) THE INTERRUPT GATE AND THE TWO CLEARS, tried switched on, on the
    three decks part 3 named (xfull > 0 with int > 0: cwf_df_fetch_type,
    fp_mplus_ds_not_df, vfl_refill_df), with probes in a scratch
    build that print a line when (A9GATE) every armInterrupt term but
    `ilevOwed == 0` holds while a level is owed, and (A9CLR I / W) an
    interruption recovery / a wrong-guess cancel clears a non-zero
    `ilevOwed`:
    - The recovery clear: A9CLR I fires on all three (2, 1 and 3 times).
      Removed: cwf_df_fetch_type 6886 -> 6938 and MEMREADS 609 -> 611;
      vfl_refill_df 1513 -> 1554; fp_mplus_ds_not_df unchanged (1117: its
      one cleared level costs nothing visible). CAUGHT.
    - The wrong-guess clear: A9CLR W never fires on the three; removed,
      nothing moves. A new deck, decks/ilev_guess_clear.strap, reaches it:
      a NOP loaded fourth behind a wrong-guessed BRZ owes its test level
      until the cancel (A9CLR W at clock 120). Removed: CYCLES 154 -> 155.
      CAUGHT (by one clock: the stale level is mostly hidden behind the
      target's fetch).
    - The interrupt gate: A9GATE never fires on the three decks or the
      new one; removed, nothing moves. In the switched-on suite with the
      probes (`a9s6i.log`, 448 halts; a probe line reaches the log only
      where a section's whole output does, so benches whose wrappers
      print only their tail are not covered): A9GATE 0, A9CLR W 0, A9CLR
      I 8. The four PC-stop benches run alone with the probes
      (MCP-DECODE, ASSIGN, MCP's own IOD deck, JA BB6B CHECK): GATE,
      CLR I and CLR W 0 on every one. JA BB6B PASS was not probed.
      So the gate is never seen holding an interruption. The state it
      guards (look-ahead empty, a level still owed) needs the
      instruction's first level to be processed and retired before its
      extra one is loaded; an extra level is loaded the clock a slot is
      free unless a higher arm (a ready head, a recovery, a transfer)
      takes the clock, and the first level's own 3 clocks at the head
      come after that. That it cannot happen is INFERRED, not proven. Kept (it states
      the rule: an instruction still loading is not finished), recorded
      as unreached.
  - (6) MCP'S TWO UNTRACED MEMREADS MOVES, TRACED. These are step 4's
    moves, so the switch compared is `iboxLevels` (one I-box level per
    I-box instruction), `iboxMultiLevels` False in both runs (no extra
    level exists in them: the trace shows owed 0 throughout). Every
    storage read of both runs logged (address, tag), the two lists
    aligned in order (a linear aligner; most differences are the same
    reads in another order, from the slot-order rule above). What is left
    are reads the on run makes and the off run does not, always in pairs,
    an instruction word and an operand. Each pair was then traced in a
    clock window of both runs (the trace above, gated to the window):
    - IPL with options +2: word 1569 (instruction fetch) and word 1492
      (operand, slot 3), once (on clocks 6,336,633 and 6,336,635). The
      loop at half-words 3132-3137 ends with `B` back to 3132; the
      conditional branch at 3136, at the head, leaves the loop for 3140
      and cancels the look-ahead's next pass. In both runs the next pass
      has fetched 1566, 1567, 2948 and 1568 when the branch decides. Off,
      the branch decides the clock word 1568 arrives (6,336,501), before
      a further level is loaded. On, the head reaches the branch 2 clocks
      later relative to the instruction fetch (fetch of 1568 +126, the
      decision +128 against off), so one more level of the cancelled pass
      is loaded (look-ahead count 4, off 2: I-box levels still in it),
      and its operand 1492 and the next instruction word
      1569 are fetched before the cancel.
    - MCP's own IOD deck +6: the same pair at the same loop (on clocks
      6,335,860 and 6,335,862; the same 2-clock lag, fetch of 1568 +78,
      the decision +80), then word 2456 (operand) and word 2755
      (instruction) twice. The first (on clocks 6,405,021/22): the head
      at 5503 cancels at clock 6,405,019 one clock after the I-box loaded
      5506's level (its operand 2456 and the next word 2755 already
      issued), and both are fetched again after the redirect (6,405,037/
      38). The second (on clocks about 6,420,118) is the same two words;
      it was not in a traced window, so its cause is INFERRED to be the
      same, not traced.
    Class: a wrong-guess run-ahead. I-box levels (3 clocks each at the
    head; one at 3131 is processed just before the first window's
    branch) delay the head, not the instruction fetch, so at a cancel the look-ahead has gone one level
    further down the cancelled path, and that level's operand and the
    next instruction word are read and thrown away (or read again). The
    read-ahead is the model's look-ahead rule, unchanged; that the 2-clock
    lag is I-box levels' time at the head earlier in the run is INFERRED
    (the windows show the lag, not where it was gained).
  - (7) LANDED: `iboxMultiLevels` True. The re-pins are the switched-on
    scratch suite's (`a9s6i.log`, 448 halts; its only FAIL lines CYCLES /
    MEMREADS pins and the multi-level deck's pre-shift W pins), each with
    its A9X counts beside it in run_tests.sh; five carry their step 6 (1)
    trace (and the divider's old shape, traced, was reshaped); the rest
    are ATTRIBUTED by those counts, part 3's and step 4's standard, not
    traced, and on several the counts do not sum to the delta (DF every
    fetch-type +318 against 351 counted clocks; routine 148 +216 against
    120). DF every fetch-type's MEMREADS 611 -> 609 is INFERRED, not
    traced: its two A9CLR I events drop owed levels at recoveries, and
    with the recovery clear removed the count is 611 again (item 5), so
    the two reads are likely those the dropped levels' path made.
    Moved: index_after_level 2998 -> 2990, the I-box index
    instruction behind a pending store 1487 -> 1486, VFL immediate
    indexed 736 -> 739, completes without fetch 851 -> 872, DF every
    fetch-type 6568 -> 6886 (MEMREADS 611 -> 609), SIC BD protected 427 ->
    433, FP M+ protected 1105 -> 1117, FP box interlock 1143 -> 1158, the
    divider (reshaped) 926 -> 929 (PC 4298 -> 4296), the decimal adder 888
    -> 891, the VFL multiplier 914 -> 917, int_recovery_store 588 -> 595,
    int_recovery_levels 479 -> 480, int_recovery_index_stores 1469 ->
    1467, the multi-level deck 570 -> 597, vfl_refill_df 1502 -> 1513,
    routine 148 CHECK 5929 -> 6145 and TEST 5B 6841 -> 7057. New:
    decks/ilev_guess_clear (154), and the two deck census pins 899 -> 900.
    The switch-off commit before it (e91e55ed) was suite-run
    (`a9s6g.log`): every HALTREPORT_ALL line equals b65b's but the
    multi-level deck's (458 -> 570, the new rows); its three FAIL lines
    were the deck census counting decks/ilev_guess_clear.strap, then an
    untracked file in the tree (both checks PASS with it moved aside).
    Full suite on the landing commit 64bb44b7 (`a9s6l.log`): GREEN, "All
    regression tests passed.", the only FAIL lines the two expected
    UNREPRODUCED p359 literals; 449 HALTREPORT_ALL lines, every one equal
    to the instrumented switched-on run's but the reshaped divider (921 /
    69 -> 929 / 72) and the new guess-clear deck (154 / 13). Against the
    pre-step-6 baseline (b65b.log) 48 lines differ (47 moved halts and the
    new deck). Part 3's own run (m3inst.log) differs from the switched-on
    run here only at the multi-level deck (new rows) and A6's new line,
    so part 3's class lines stand for the landed tree.
    NOT RE-RUN: `atlas_oracle.py --rebuild` (step 4 recorded it
    byte-identical); the switch moves B, BR, BE, NOP and BEW's time, so
    the atlas numbers for those rows are step 4's, not the landed tree's.
    (Re-run in step 7 (a), below: 154 of 156 rows identical.)
    The injection tables in run_tests.sh for the decimal, VFL multiplier
    and int_recovery decks still give step 4's numbers; the switched-on
    sets are in (2) above. (Added beside them in step 7 (a).)
    The slot test re-tried on the landed tree (a scratch copy,
    armIlevExtra without `la.count() < 4`; the StretchCore comment still
    quotes part 3's "921 -> 910" on the old divider deck): the divider
    (reshaped) fails wherel (0x0211c... for 0x02116...), CONNECT TO
    MEMORY fails d8_29_then_31 and da_61_then_59. CAUGHT, now by data
    checks on both.
- **Step 7, 2026-12-03, part (a): step 6's housekeeping.**
  - The two stale notes fixed: StretchCore's rl_ilev_extra note now gives
    step 6 (7)'s re-try of the slot test on the reshaped divider deck
    beside part 3's "921 -> 910"; run_tests.sh's injection tables for the
    decimal adder, the VFL multiplier, int_recovery_levels and
    int_recovery_index_stores carry step 6 (2)'s switched-on sets beside
    step 4's, and int_recovery_store's says its K table was not re-run
    switched on (step 6 (2) did not cover it).
  - THE ATLAS, RE-RUN (atlas_oracle.md "Table A-2's extra I-box levels,
    re-run"): PDF 102-112, 156 cases, the landed tree against a scratch
    copy with `iboxMultiLevels` False, each in its own build-atlas. 154
    rows byte-identical; two (PDF 112 BAL BZAL `unsucc_consec`,
    `ix_unsucc_consec`) move by -0.0001 clock, one clock over the timed
    program, NOT TRACED. Before and after alike: exact 34 of 156, median
    -0.55, mean |r| 2.36 clocks. No generator builds a B, BR, BE, NOP or
    BEW case, so the atlas does not see the switch; its rows rest on
    decks/ibox_multi_level_time.strap.
- **Step 7, 2026-12-03/04, part (b): T, SWAP and RNX's pre-clearing test
  level. BUILT BEHIND A SWITCH, LEFT OFF: A MEASURED STOP**
  (StretchCore `preClearLevels` False).
  - THE PAGES. Perf. Char. Vol. 1 Table A-2 sheet 1 (printed A-10, PDF
    69, read in the page image): RNX "test, store, NOOP"; T and SWAP
    "test, stores, NOOP", "LA is pre-cleared by first level", LAAR "N
    times", "Each N is doubled in SWAP"; EXIC "N stores", its LAAR printed
    "No times" (ambiguous; spec_lookahead.md §5 reads "N times"). Printed
    p.3-18 (PDF 36): "empty the LA completely: T, TI, SWAP, SWAP I, RNX,
    BD". Printed p.3-20 (PDF 38): store operands are shipped to the LA.
    R23-9732 Fig 3.2.19 (PDF 111): LAOP 00 TEST LEVEL, LAOP 33 I BOX REAL
    STORE. TR00.722 p.37 (PDF 39): each transmitted word is loaded as a
    store level, a final level holds the IC and indicators. Buchholz
    §15.5-15.6 (printed pp.246-247, PDF 271-272): an interruption is taken
    at its level and the younger levels are housecleaned. Table 9 (cont'd)
    (printed 3-15, PDF 33, read in the page image): every S variant's
    setup is "1.2 usec + dec + LA dr"; Table 4 (spec_lookahead.md §2.2):
    RNX "9.0 + dec + LAdr + LAAR".
  - READING (StretchLookAhead's mkPreClear note): the instruction's
    stores start only once its test level has left the look-ahead; an
    interruption an older level raises is taken with the test level
    housecleaned and the instruction not started.
  - THE MODEL (all behind the switch). A stage module of its own,
    `mkPreClear` (interface `PreClear`: pending, cleared, headAt, loaded,
    atHead, retired, started, forget) in StretchLookAhead.bsv; a new arm
    `rl_preclear` (one arm clock, in rl_prepare's place: armPrepareBase,
    armIlevExtra, armPreClear, armPrepare) loads the LaTest level at the
    tail; rl_ilev_timer processes it (iboxLevelClocks, outside the
    interruption window), rl_store_retire retires it, and rl_prepare starts
    the instruction only then (`preClearHolds`). Cancels (rl_int_recover,
    the wrong-guess cancel in rl_au_remove, rl_interrupt) forget it. The
    final NOOP is the level the instruction already loads when it starts
    (A9 step 3). `rl_preclear_head` records the first clock the level is
    the head (the load clock into an empty look-ahead).
  - THE TRANSMIT'S TIME (`preClearCredits`). StretchXmitTiming's fixed
    part already holds Table 9's "LA dr" in a remainder fit to atlas PDF
    107. Four variants MEASURED on the atlas (PDF 102-112, 156 cases, own
    build dir), switch on: (1, 2) the level's wait charged on top, with or
    without the NOOP: all 47 T / TI cells +4.0 clocks; (3) credited from
    the level's load clock: atlas byte-identical, but sections with older
    work in the E-box move DOWN (suite run a9s7c below); (4) credited from
    the clock rl_ilev_timer begins the level, or (5) from its first head
    clock: every T / TI cell +1.0 (the load-to-head clock); (6, as built)
    from its first head clock, or the load clock into an empty look-ahead:
    atlas byte-identical to the switch-off tree.
  - SUITE RUN a9s7c, variant (3), switch ON, commit 369b9bdc (RED, 2026-12-03
    19:20 to 22:36): 11 FAIL sections, all CYCLES only: negative effective
    address 881 -> 870, LTRS 2138 -> 2222, DCV 2377 -> 2256, decimal LFT
    709 -> 762, decimal VFL refused 261 -> 235, FP internal operand 234 ->
    228, FP to memory 819 -> 792, VFL crossing 697 -> 688, word 7 stores
    446 -> 418, IBOX-4 RNX run 109428 -> 111908, RNX executed 586 -> 606;
    39 HALTREPORT_ALL lines moved in all (and the new deck's), every
    MEMREADS unchanged but int_recovery_levels' (47 -> 45). Of the moved
    sections run from a deck (24), every deck holds a T / TI / SWAP / RNX
    (scanned by mnemonic); the 15 run by a script (MCP's boot and IPL,
    pp.17-19, the binary loader, JA BB6B) were not scanned, and their
    SWAPs were counted by the probe below. (Commit a3fc3fd0's message says
    38: a slip.)
  - VARIANT (6), switch on, the 39 moved sections re-run in scratch
    (sub-suites, not a full run), with the 21 other sections whose deck
    holds a T / TI / SWAP / RNX: those 21 pass, the 16 that print a
    HALTREPORT unchanged; SWAP and RNX move by +4 clocks each executed (counted by a
    scratch probe: SWAP 5 -> +20, TRANSMIT's one SWAP +4, Problem 1.2 +20,
    Problem 2.12 +8, JA BB6B +48 / +128, the IBOX-4 RNX run 620 RNX ->
    +2480; the probe sat in the dispatch branch only, so an instruction
    completing in rl_exec_resume was not counted: rnx.strap's +20 against
    RNX=2 counted, and the MCP sections' SWAP counts, are NOT reconciled):
    their Table 9 / Table 4 "LA dr", which budgetClocks does not
    charge (SWAP's 7 is Blosk fig.9's set-up and per-word time; RNX's 16
    says "LAdr ... not charged"). STOP: sections that run T / TI with
    older work still move, NOT TRACED to a page: LTRS +98, binary M+ +78,
    decimal LFT +59, maintenance bits +10, decimal add +1, FP internal +1,
    progressive refill -1, VFL crossing -1, and MCP's IPL sections by -2
    to +266 beyond their SWAPs' +4 (IOD deck +769). The transmit now
    starts only after its test level has been processed, which waits for
    the E-box's units to terminate (rl_ilev_timer's condition), and no page
    read says whether a transmit may start while an older VFL operation is
    still terminating. A credit can only subtract, and variant (3), the
    largest, still raised LTRS and LFT, so the residual is in the start,
    not the credit. A further variant chosen to keep those pins still
    would be a fit: not made.
  - THE RESIDUAL, NAMED (one scratch probe run, decks/
    maintenance_bits_store.strap, its one TI, +10): switched off the TI
    starts at clock 363, the clock the look-ahead empties. Switched on its
    test level is the head at 363 (headAt) but rl_ilev_timer begins it only
    at 394 (31 clocks waiting for the E-box: busyFor(OwnerLA) /
    unitsTerminated / the window), the TI starts at 397, and the run ends 10
    clocks later (561 against 551). Whether an I-box level waits
    for an older VFL operation's termination is the open question.
  - LANDED: the code above with the switch OFF (every HALTREPORT_ALL line
    of the switch-off baseline a9s7a unchanged in run a9s7d, below), and
    `decks/preclear_test_level.strap` (cases T, S, R behind an
    interrupting multiply, N alone) pinned to the model's switch-off
    behaviour, labelled MODEL: the three instructions run ahead and reach
    the `stored` backstop. Switched on, every data check takes the pages'
    values. int_recovery_levels case B keeps its backstop pins (switched
    on it is recovered at 4253, DSTB 0, CYCLES 436, MEMREADS 45).
  - THE ORDER OF WORK, for the record: run a9s7i (an earlier design,
    started 16:04:38) was KILLED at 16:15:17 when the atlas showed its
    +4.0; a9s7a (77786c04, switch off) GREEN; a9s7c (369b9bdc, switch on,
    variant 3) RED as above; a9s7d the landing.
  - NOT BUILT: the store levels themselves (one a word, TR00.722 p.37).
    The transfer writes through mkXmitBox, paced by Table 9's loop, with
    every arm held off (busyXfer). The LAAR "N times" is not modelled (the
    model's one LAAR is FP-only).
- **Part (c): the store rows. NOT BUILT** (part (b) did not land on).
  T/SWAP's and RNX's test rows are built behind the switch and seen by
  the deck. EXIC's row waited on a recovery finding (2026-12-03, a
  scratch probe deck, EXIC in int_recovery_levels case B's place), FIXED
  2026-12-04 (below). Words 0-15: words 7-15 wait by
  eboxRegister, 16-31 are given back, 1-6 may be protected while enabled;
  p.3-20 places $Z, $IA, $MB, $RM, $FT, $TR in main memory. Recorded, not
  built.
- **Part (c) first: EXIC'S RECOVERY, FIXED 2026-12-04** (StretchCore
  `execOpsWaitWindow` True; `decks/int_recovery_exic.strap`).
  - THE FINDING, CORRECTED. The probe's two set-up instructions (LVI /
    SVA of the pseudo-IC) moved case B down two half-words: its EXIC was
    at 4255, not 4253 (the "4253" came from the TI deck). So "recovered
    to 4255" was the EXIC itself, and right. What was wrong is what stood
    behind it: the pseudo-IC was left stepped (SUBJ+1) while the subject's
    index change was given back, so a routine returning to the stored
    counter would run the EXIC again from the wrong subject.
  - TRACED (a scratch `$display` at the start, switch off, on the
    four-case draft, before case 5 was added): every EXIC started in the
    clock after the multiply's level
    retired (lastRet.at + 1, intWin, the look-ahead empty), before the
    interruption was seen; iboxHazard's EX/EXIC drain had nothing left to
    wait for. Recovery then gave back the index words and indicators only
    (undoAdvance): the step (a core-storage write in mkEBox.resume) and
    any non-index subject effect stayed. Switched off, the deck shows it
    for all three: case 2's EXIC re-runs from SUBJ2+.32 (X14 9, X12 0);
    cases 3 and 5's subject L(N) runs in the window and the interruption
    is LOST (WHERE3, WHERE5 0; that the L(N) took ZM's cause away is
    INFERRED, not traced, and so is the source of the two "interruption
    instruction at 7072 / 7076 is E-box class" lines, TBL3's entries 16
    and 18); case 4's counter in $X15 is given back by the index journal.
    The accumulator check is read at the halt, so it sees case 5 only:
    case 3 is seen by WHERE3 and PSI3.
  - THE PAGES. Ref. Manual printed p.48 (PDF 51): interruption "at the
    end of the operation during which the indicator is turned on",
    "before execution of the next instruction"; printed p.49 (PDF 52):
    the counter holds "the location plus one" of the interrupting
    instruction; printed p.50 (PDF 53): EXIC's step comes after the
    subject's fetch and before its execution; Perf. Char. Vol. 1 printed
    p.3-24 (PDF 42): the advance is undone. So the state is the EXIC's
    own address stored, the pseudo-IC unstepped, the subject not run.
    p.51 item (d) (PDF 54, the IF / AD priority for a protected and
    invalid subject address) and a Class S alert raised BY the subject
    are other questions (A13), not this one.
  - THE FIX (MODEL): an EX or EXIC does not start while intWin or a
    recovery is owed (`execOpWaits`, in rl_prepare and prepWouldAct), so
    the older level's interruption lands first and the operation has not
    begun. No page read says how the 7030 holds an execution operation
    back; the gate extends the existing EX/EXIC drain over the model's
    two latch clocks. Holding only the step in a store level (Table A-2's
    "N stores") was not taken as the fix: it would leave a non-index
    subject's effect standing (cases 3 and 5).
  - Deck: five cases, every data pin the pages' value. CYCLES 1086,
    MEMREADS 101 (MODEL). Injections, OBSERVED (deck alone, scratch
    copies): the switch off fails where3, where5, psi1, psi2, psi3, x12,
    x14, acc, CYCLES 1283, MEMREADS 125; the gate on EXIC only (EX's code
    010 dropped from isExecOp) fails where5, acc, CYCLES 1124, MEMREADS
    105; the `intRecWanted` term dropped (intWin only) passes, NOT
    CAUGHT: rl_prepare already yields to armIntRecover (armPrepareBase),
    so the term is kept as a guard, unreached.
  - Full suite on 8c01e330 (`suite_bg.sh`, scratchpad exic1): GREEN,
    "All regression tests passed.", the only FAIL lines the expected
    UNREPRODUCED p359 literals; all 450 HALTREPORT_ALL lines of the
    baseline (b67c, master 03427597's stretch/) identical and in order,
    plus the new deck's one: no other section moved.
  - EXIC'S STORE ROW (Table A-2 sheet 1, "N stores"): NOT ATTEMPTED in
    this step (a judgment, not a source stop). With the gate, every level
    older than an EX / EXIC has completed and its interruption is known
    before the operation starts (iboxHazard's drain, then the window), so
    no older level can houseclean a step held in a store level: it would
    change no datum, only the look-ahead's occupancy and the clocks of one
    more I-box level per step at the head (p.3-22's 0.9-1.2 us per I-box
    level, `iboxLevelClocks`, as decks/ibox_multi_level_time sees the
    others: so a deck case WOULD see it, in CYCLES). T/SWAP's and RNX's
    own store levels are not built either. Building it would need mkEBox.resume to name the step's word in the
    clock it writes it (StretchStorage captureStore's same-clock
    contract), one store level per execution level, and a fallback
    (made and counted in storeSeq) when the look-ahead is full. An EX /
    EXIC subject that reads its own pseudo-IC word is not reached.
- **The store rows (RNX, T/SWAP, EXIC): BUILT AND LANDED ON in step 8
  (2026-12-04/05, below).** (Until then: RECORDED, NOT BUILT; their
  stores were not held in store levels, the NOT HELD note at
  `storeNeedsLevel`.)
- **Step 8, 2026-12-04/05: the store rows, one store level per stored
  word. LANDED ON** (StretchCore `storeRowLevels` True).
  - THE PAGES. Perf. Char. Vol. 1 Table A-2 sheet 1 (printed A-10, PDF
    69, the page image, read for step 7 (b)): RNX "test, store, NOOP";
    T and SWAP "test, stores, NOOP", "Each N is doubled in SWAP"; EXIC
    "N stores". TR00.722 p.37 (PDF 39): each transmitted word is loaded
    as a store level, a final level holds the IC and indicators.
    Buchholz §15.3 (printed p.240, PDF 265), §15.5-15.6 (printed
    pp.246-247, PDF 271-272): a store reaches storage at its level's
    turn, and an interruption an older level raises housecleans it
    unmade. Ref. Manual printed p.30 (PDF 33): forward transmission takes
    each pair by incrementing, so a transmit into its own source area
    reads what it has just stored.
  - THE REPORT (the idiomatic-Bluespec part): each unit says which
    core-storage word it stored, in the clock it stores it, as a return
    value. ExecDone.rowStore: T's first word (the Transmit arm) and RNX's
    store at the old name (dirIndexOp, through IndexOutcome). mkXmitBox's
    `step`, now an ActionValue: every later T word, and both SWAP phases
    (a SWAP word is two stores, "doubled"). mkEBox.resume's second
    result: EXIC's pseudo-IC step, written in the clock its subject is
    installed. StretchStorage captureStore also catches a writeWordTail
    (RNX's store goes that way); a captured tail is not parked.
  - THE MODEL. The core holds the reported word in a store level at the
    tail in that clock (holdStoreInLevel) when a level is needed:
    storeNeedsLevel for the instruction's own store (an older level
    pending, the latch window, a recovery owed); for a transmit's later
    words also while an earlier held store of it is pending (stores in
    order). Words 0-31 are never held (StretchStorage writes them to
    registers): 16-31 are given back by the recovery levels, 0-15 are
    counted as made. A held first store owes the final NOOP (ilevOwed,
    rl_ilev_extra): stores, then NOOP. A SWAP loads its NOOP when it
    starts, before its stores (they are the box's): the table's order is
    not kept there. THE FALLBACK: with the look-ahead full the word is
    written and counted in storeSeq (the `stored` backstop). The
    dispatch-time storeSeq count of T / SWAP / RNX is replaced by a count
    of the words actually made. During a transfer: a held store at the
    head retires between words (`retireBesideXmit`; the box does not step
    that clock, so a release never meets its write); the box does not
    read or write a word a pending level holds (`xmitWaitsHeld`); an owed
    interruption is taken between words (`recoverBesideXmit`), aborting
    the rest (xbox.abort). The three keep the box from waiting on a
    level that waits on a recovery that waits on the box.
  - REACHED, AND NOT. Every hold seen in the switched-on suite (probe
    lines, scratch copy, run s8onrun) is a FIRST store made with a
    recovery owed: the TI of int_recovery_levels case B, the TI and RNX
    of decks/preclear_test_level and of the new deck. A transmit, SWAP or
    RNX reads before it stores, so by its first store the two latch
    clocks have passed, and with no interruption nothing is held; with
    one, the recovery is taken at the first clock the box is quiet, before
    a SWAP's first write (the SWAPs are aborted there, 0 store levels).
    So the later-word paths -- `xmitWaitsHeld`, `retireBesideXmit`, the
    fallback, SWAP's second store -- are BUILT, UNREACHED on the current
    tree (injections below: NOT CAUGHT). EXIC's step: with
    `execOpsWaitWindow` no level is pending and no window open when an
    EXIC runs, so it is not held either. MEASURED with the gate off
    (`execOpsWaitWindow` False, store rows on; decks/int_recovery_exic
    alone, scratch copy): the step IS held and housecleaned -- psi1, psi2,
    x12 and x14 now pass, where step 7 (c)'s gate-off run failed them --
    but where3, where5, psi3 and acc still fail (CYCLES 1240, MEMREADS
    120): a non-index subject's effect (case 3's L(N)) is in no level, as
    step 7 (c) said. So the store row does not replace the gate; both
    stay.
  - SUITE RUNS. s8off (e0257043, switch off; scratchpad s8off): GREEN,
    "All regression tests passed.", the only FAIL lines the expected
    UNREPRODUCED p359 literals; all 453 HALTREPORT_ALL lines of the
    baseline (b68, master fdbc7170) identical and in order, plus the new
    deck's. s8onrun (a scratch copy of e0257043 with the switch on and
    probe displays; RED only by the pins below and two census pins the
    copy predated): 451 of 453 HALTREPORT_ALL lines identical; the two
    moved are the two backstop decks, every MCP and transmit section
    unmoved. No section printed "an I-box store ran ahead" in its log
    window (one did, switch off).
  - THE MOVES, each TRACED (a read-trace display, switch on and off, the
    three decks; scratch copy):
    - int_recovery_levels case B: the TI is recovered (WHEREB 4253, the
      TI; DSTB 0), the pages' values. MEMREADS 47 -> 49: words 2126 /
      2127, the instruction fetch restarted at the TI by rl_int_recover
      (its "refetch" note). CYCLES 480 unchanged.
    - preclear_test_level, the three cases: the pages' values (step 7
      (b)'s, now without the test level). MEMREADS 67 -> 71: +2 per
      recovery (2119/2120, 2126/2127, 2133/2134), -2 for the SWAP's two
      reads (3333, 3334) never made; the other reads are the same words,
      some in other look-ahead slots. CYCLES 785 -> 771: each
      interruption is taken at the recovery instead of after the
      instruction ran (the backstop); the split by case is not measured.
    - store_row_levels (new): the same three cases, 949 -> 943, 79 -> 83
      by the same reads.
    So every moved halt is the pages' data and the recovery that gives
    it; the clocks are MODEL timing (no page times the housecleaning).
  - DECK `decks/store_row_levels.strap` (cases T, S, R as in
    preclear_test_level with the test level off; P a three-word fill
    behind a multiply that does not interrupt; N a TI alone). Every data
    pin is the pages' value; CYCLES 943, MEMREADS 83 (MODEL).
    Injections, OBSERVED (the deck alone, the switch on, in the worktree,
    each reversed by its exact inverse, the files byte-identical after):
    - StretchStorage's tail capture off (RNX's storeTailW not held):
      CAUGHT, oldn 0x0000a00000000000, CYCLES 944, MEMREADS 83.
    - `xbox.abort` removed from rl_int_recover: CAUGHT, swa 4, swb 3
      (the SWAP finishes after the recovery), CYCLES 964, MEMREADS 85.
    - `recoverBesideXmit` := False: CYCLES 964, MEMREADS 85 only, data
      pass (the recovery waits for the transmit to finish).
    - `storeRowLevels` := False: the switch-off values (wheret/s/r, dstt,
      swa, swb, oldn, x0, x1 fail; CYCLES 949, MEMREADS 79).
    - NOT CAUGHT (943 / 83, every check passes): `xmitWaitsHeld` off;
      `retireBesideXmit` off; the fallback count when the look-ahead is
      full; SWAP's phase-2 report; the owed I-box NOOP level. No deck
      reaches them: a hold happens only at a FIRST stored word with a
      recovery owed (case P never holds, since T reads before it stores
      and the window has passed). Recorded as unreached, not as tested.
  - preclear_test_level and int_recovery_levels case B re-pinned to the
    pages' values (their headers). The pre-clearing test level stays OFF
    (step 7 (b)'s stop is unchanged: it is about when a transmit may
    start, which the store levels do not decide).
  - NOT BUILT: a store level for every word whether needed or not (the
    table's occupancy: Table 9's loop, fit to atlas PDF 107, already
    holds the transmit's time, and step 7 (b) measured a level's time
    on top as +4.0 on every T cell; that it would double-count is
    INFERRED, not sourced); the LAAR "N times" (the model's one LAAR is
    FP-only); EXIC's LAAR, printed "No times" (ambiguous).
- **Left, in the order of the list above:**
  - (A9 step 6) the re-pins
    attributed by wait counts but not traced (all but six), and DF every
    fetch-type's MEMREADS 611 -> 609 (INFERRED); part 3's FP noisy mode
    -4 and maintenance-bits -8 (unpinned, INFERRED);
  - (A9 steps 5-6) Table A-2's extra I-box levels LANDED ON in step 6
    (`iboxMultiLevels` True; every item part 3 left is done, step 6
    (1)-(6) above). Still open from them: SIC BEW's two extra levels look
    like one on the deck (INFERRED hidden in the SIC's I-box time); the
    interrupt gate is never reached (kept, unreached); the third MCP IOD
    deck read pair is INFERRED, not windowed; the attributed re-pins are
    by wait counts (1a by elimination where the counts do not sum), as in
    step 4. BD's second level and SIC BD are recorded, not built. RNX's
    and T/SWAP's test level is built behind `preClearLevels`, OFF (step 7
    (b)'s measured stop); their store levels and EXIC's are LANDED ON
    (step 8);
  - (A9 step 5 part 1) the look-ahead serves its operand fetches lowest
    slot first, not oldest level first (StretchLookAhead `collect`): no
    source for either order is cited; it moved two of the faster sections;
  - interruptions from other sources (NEXT.md item 4);
  - the BD in the latch clocks (item 3; reached again by this deck's
    first draft);
  - the housecleaning time: no page gives a number (Perf. Char. Vol. 1
    PDF 11 and 63 list the steps only; R23-9732 Figs 3.2.22-3.2.23 print
    no duration, ibox_la_spec.md §11 item 4). Recorded as no-source, not
    charged;
  - stores made ahead into words 0-15 (still the backstop). T/SWAP,
    RNX and EXIC hold their stores in store levels since step 8
    (2026-12-05); their later-word paths are built and unreached, and the
    fallback (look-ahead full) still counts toward the backstop. The test
    level of T/SWAP/RNX is built, OFF (step 7 (b)): switching it on needs
    a source for when a transmit may start relative to an older E-box
    operation's termination;
  - the two untraced +1 moves (NEXT.md item 9);
  - the not-taken SIC's empty store level (NEXT.md item 1, backed out
    2026-11-23 because no deck could see it).
  - Part (a)'s own leftovers: every writer loads a level, where Buchholz
    names only the I-box's changes; the levels' occupancy (NEXT.md item
    6).

## Phase 5: the rest of the machine

**A10. ECC: correction and its indicators, and the I-checker
conflicts** (Blosk p.15; Perf. Char. p.3-19). Exit: a deck that
injects a single-bit error in a storage word, sees it corrected and
the indicator set, and a double-bit error detected.
- **Correction and MK BUILT 2026-11-30.** Every page below was read in
  its image, not the OCR.
  - The word: 64 data bits and 8 check bits, single-error correction,
    double-error detection (Ref. Manual printed p.7, PDF 10; p.16,
    PDF 19).
  - The code: R23-9695 (CE Intro. to Programming Vol. 3) §7.5, printed
    pp.43-45 (PDF 43-45) and Figure 7.5-1 (PDF 46).
    - Check bits C0, C1, C2, C4, C8, C16, C32 and CT. C1-C32 are the
      binary number of the data position. C0 covers positions 0-32.
      Position 0 adds C32, and position 32 adds C1. CT is odd parity
      over all 71 other bits.
    - A single error, in data or in a check bit, is corrected. A double
      error is one where "the ECC bits differ but the parity bits are
      alike".
    - Inferred, and labelled so in `bsv/StretchEcc.bsv`: odd polarity
      for C0-C32 (p.44's example uses odd), the bits' order in positions
      64-71, and three-or-more errors reported as uncorrectable.
  - The indicators:
    - **There is no program indicator for a corrected error.** R23-9695
      printed p.43: "Single-bit errors which occur during data
      transmission are automatically corrected and no indication is
      made". Ref. Manual printed p.128 (PDF 131) says the same of the
      exchange. **So the plan's exit, "the indicator set", has no source
      for a single error.** The machine "recorded [it] on a maintenance
      output device" (Buchholz §14.5, printed p.216, PDF 241). The
      model stands in
      for that device with an `ECC CORRECTED` console line and a count
      (OURS), which gen_tb's `ECCCOR=` pins.
    - **A double error sets MK.** R23-9695 printed p.43 says "results in
      the setting of the machine check indicator". R23-9732 printed 7-1
      (PDF 205) says MK is set from NIDC, item b, "A conditional
      uncorrectable error (refer to table 3.7.2)".
    - Table 3.7.2 (printed 7-6, PDF 210), first column, ANDs four
      rows: "TMTD + TMTI + SWPD + SWPI", "LDX3 E", "EMF3 M" and
      "UNCORR ERROR".
    - Our reading, labelled: TMTD/TMTI/SWPD/SWPI are TRANSMIT and SWAP,
      direct and immediate. LDX3 E / EMF3 M is the step at which
      TRANSMIT's data word is checked. Table 3.7.7 (the IJ route) has
      no TRANSMIT row.
    - So TRANSMIT is the path the pages come closest to settling, and
      the deck uses it.
  - Model:
    - `bsv/StretchEcc.bsv`: `eccGen` and `eccCheck`, pure functions.
    - `StretchMemory.bsv`: a unit holds 72 bits. The MBCU generates the
      check bits on a write and checks them in `route` on every read
      channel. The check adds no clock, because the I checker's 0.6 µs
      was already inside the I-box and look-ahead charges.
    - The stored word is not rewritten with the correction. Each unit
      regenerates from its own register (Buchholz §14.1), and the
      checker is downstream (Blosk printed pp.15-16, PDF 17-18).
    - `StretchStorage.commitIndicators` ORs MK on. No change to
      StretchCore or StretchExecute.
    - The check is `eccCheck` applied to each unit's output inside
      `route`: six copies of a combinational function, not one shared
      I-checker box with request/response methods. A shared box is what
      the conflicts (below) would need.
    - Channels observed in the deck run: TRANSMIT's data words came on
      channel 0 (the operand channel), not through 1Y/2Y. The LOADs'
      channel was not printed. The instruction-word fault is in word
      1287 position 20, which is the LX half of that word (the T
      starts at 1287.32).
    - Board cost, inferred and not measured: a unit packs as one
      DP16KD per data bit (`fpga_feasibility.md`, 64 per unit), so 72
      bits make 72 per unit, 432 for six units against 384 before (208
      on the 85F).
  - Power-on (OURS): Bluesim's BRAM powers on to 'hAA... in all 72 bits
    (measured). That pattern is not a codeword, so the stored check byte
    is XORed with a constant that makes it one.
    - Unwritten reads therefore deliver exactly the data they did
      before, and they are clean.
    - A synthesized core powers on at zero instead, and needs the
      constant recomputed (`eccPowerOnBias`).
    - The constant is load-bearing. With it zeroed (injection,
      2026-11-30) the deck saw an unplanted uncorrectable word at 1295,
      a channel-1 read one word past PASS, and failed on `ECCUNC` 2
      against 1.
  - Test hook (OURS): `StretchStorage.writeWordFault`, which gen_tb
    calls for `ECCFLIP=WORD:P,...`. It plants a word with the named
    72-bit positions inverted after its check bits are generated.
  - Decks and tests:
    - `decks/ecc_storage_word.strap` corrects single errors at data
      positions 0, 32 and 33 (VFL LOAD, the look-ahead), at C2 and at
      CT (TRANSMIT, the I-box), and in an instruction word. Its result
      words equal the words as written, and MK stays off.
    - In the same deck, a double error at positions 1 and 33 met by
      TRANSMIT turns MK on, and the word arrives unaltered (inferred
      from the exchange's rule, p.128). Its syndrome is position 0's,
      so a checker that took it for a single error would visibly
      invert a third bit. `ECCCOR=6`, `ECCUNC=1`.
    - Every other deck asserts `ECCCOR=0 ECCUNC=0` by default (gen_tb),
      so no run meets a fault it did not plant.
    - `tests/run_ecc_test.sh` (`bsv/StretchEccTest.bsv`) sweeps four
      data words exhaustively: all 72 single errors are corrected, all
      2,556 double errors are detected, and p.45's coverage facts hold.
    - The injections and their observed failure sets are in
      `tests/run_tests.sh`.
  - NOT BUILT. Each uncorrectable word prints "the IJ/IK routes are NOT
    BUILT" on the console.
    - The IDC → IJ route for an uncorrectable error (R23-9732 7-1, IJ
      item b; Table 3.7.7, printed 7-11, PDF 215: EXID, R, RCZ, EX/EXID
      OP, ICR, PX and SIC rows). Its columns are I-unit sequence
      triggers (LDX3 E, EMF4 M, ...) that the model does not have.
    - The E-box operand's route. No Error Analysis table covers it, and
      Ref. Manual p.128 says only "an instruction-reject or an
      instruction-check indication". The model sets MK there too, after
      R23-9695 p.43's general statement.
    - The time MK rises. It rises when the word leaves storage, even for
      a fetch made ahead and never used.
    - The exchange's double error, which should end the operation at the
      end of the block (p.128). An exchange WRITE reads through the
      operand channel and gets MK instead.
    - The memory check (the unit's own check bit, Blosk printed p.10,
      PDF 12; R23-9732 Tables 3.7.4 and 3.7.5, PDF 212-213).
    - The maintenance error scan. R23-9732 printed 11-1 to 11-2 (PDF
      49-50): with the stop-on-single-error switch on, an error stops
      the machine and is scanned to a punched card. Table 2.11.1,
      "Sigma Errors", lists UNCOR ECC and ECC PERM error triggers with
      their scan-card positions.
  - **I-checker conflicts: not settled by the sources, and not
    modelled.**
    - Perf. Char. Vol. 1 printed p.3-19 (PDF 37): "The situation has not
      been completely studied ... When an I-Checker conflict occurs, the
      processing of one piece of data may have to be delayed by 0.3 to
      0.6 µs". That is a range with no rule for which side waits.
    - R23-9732 Figs 3.2.3 and 3.2.26 print the checker priorities 3 and
      4 only (§1a). Blosk p.16 (PDF 18) says only that "a fast priority
      system" exists.
    - Building it needs the priorities 1-2 page or a timed listing
      that separates the conflict. Timing is also A6's ground this
      round.

**A11a. The memory cycle, before the exchange.** `memCycleClocks = 7`
(2.1 µs, Buchholz) against the CE procedure's Busy trigger of 1800 ns =
6 clocks (§4 Procedure 1, PDF 274) and Perf. Char.'s 2.2 µs recycle and
1 µs readout (p.3-15); `memReadClocks = 5` against the CE's 5th sample
pulse for an LA level and 5th-6th for 1Y/2Y (`ibox_la_spec.md` §12 item
7). `NEXT.md` §5f measured the cycle at 2.4 µs once. Settle which
figure the shipped machine had, with the atlas as the arbiter only
between readings the sources allow; every pin will move.
- **THE CYCLE: SETTLED FROM THE SOURCES, 2026-12-25: 7 clocks (2.1 µs)
  between two selections of one unit.** The 6 and the 7 are two
  different quantities, not a conflict.
  - Buchholz printed p.3 (PDF 28): the memories work at 2.0 µs "but
    computer timing dictates a slightly longer cycle of 2.1 µsec"; 2.1
    again on printed p.17 (PDF 42) and p.202 (PDF 227).
  - R23-9732 printed 1-3 (PDF 274): the Busy trigger is "on for 1800
    nanosec", 6 clocks. That is how long the unit is busy.
  - L. O. Ulfsparre, "Sigma Bus Control Unit", Sigma Computer Memo #20,
    Dec. 1958 (CHM 102632590), Fig. 2 (PDF 18) and printed pp.5-8:
    priority is decided in the slot before the transfer, and the memory's
    busy reset is timed to that slot. M1 is busy 0.2 to 2.0 and is
    selected again at 2.2: period = busy + one slot.
  - DERIVED: the memo's slot is 0.2 µs. With the shipped machine's 0.3 µs
    slot, 1.8 + 0.3 = 2.1 µs. No page read states this sum for the shipped
    bus control unit; it is what makes the two printed figures agree.
  - Left over: the Reference Manual p.7 (PDF 10) 2.18 µs and Perf. Char.
    3-15 / 3-17 2.2 µs are not whole numbers of slots. No page gives 8.
  - The model reselected a unit every **8** clocks, because `busy` was
    loaded with 7 on the request clock and counted down from the next
    (`NEXT.md` §5f). It is now loaded with 6.
    `tests/run_memcycle_test.sh` measures 7.
  - The atlas, 17 pages, 2,492 cells: 345 moved, 327 of them closer to the
    printed time and 16 farther; mean |residual| 1.247 -> 1.206 clocks.
    L with forwarding from external storage (PDF 95) +1.30 -> +0.15.
  - The 16 cells that are farther: 9 were already too fast and got faster
    by 0.25 to 1.4 clocks (PDF 109 SC, SR, SV, SX to external storage;
    four PDF 147 L cells). The other 7 are among the 16 that got SLOWER:
    every EXT to EXT transmit of 3 words or more (PDF 106-107), by 1.25
    clocks (7 of them farther, 9 closer or level). Traced on T 3WD: in
    one copy of four the instruction refill now finds the transmit's
    destination unit free and gets in 2 clocks before the store is due,
    and the store waits 5 clocks (periods 68 68 68 73; before, 68
    throughout, the store having won). It is a conflict on one unit, set
    by where GENER's body and operands lie. Fig. 9's overlap is A11's.
  - The suite against batch70's (461 programs): 455 faster, 4 unmoved, 2
    slower; no result, stop address or data check moved; the MCP boot
    6,518,559 -> 6,513,123 clocks. 112 CYCLES pins and 3 MEMREADS pins
    re-pinned, each with its old and new value at the run. The 2 slower
    (`index_after_level` +4, `int_recovery_index_stores` +11) are traced
    there: a request that now gets in a clock sooner is ahead of one it
    used to follow. Two unpinned read counts also moved, NOT TRACED: the
    MCP boot 636,637 -> 636,639 and C22-6578 Problem 2.4 520 -> 521.
  - The pins that rest on a printed figure (the two TRANSMIT TIME decks,
    F + 5L; VFL SRD's Table 3 term) keep it. The model change is one
    line, the clock a unit comes free, and no charge table is touched;
    `run_xmit_timing_test.sh` passes unchanged, and the atlas cells for
    index storage to core and core to index storage (PDF 106-107) are
    identical before and after. By that argument their 3 or 4 clocks are
    fetch and refill waits; those three decks were not traced. The A9
    step 8 decks' "pages' values" are data checks, and none moved.
    Injection counts written before this date are the
    8-clock model's.
- **THE READ LATENCY: LEFT AS BUILT (owner, 2026-12-25).** The sources
  do not settle it. `memReadClocks` stays 5 and the fetch path is
  unchanged. Reopen only if a page fixes the CE figures' pulse 0.
  - Two sources bear on it. R23-9732 printed 1-4 (PDF 275) has the data
    pulses at 1Y and at look-ahead level 4 overlap the 6th SP pulse after
    gate I (Fig 4.1.1; drawn alike on PDF 279). Buchholz p.206 (PDF 231): 1.6 µs to return the
    word, 5.3 clocks.
  - DERIVED: with the 0.6 µs check a word is usable at about 8 clocks
    from the request. The look-ahead path takes 8. The instruction path
    takes 10. Which edge of the request clock is the figures' pulse 0 is
    not printed, so the reading is good to one clock either way.
  - Tried 2026-12-25 on the same 17 pages, with the I-checker's 2 clocks
    taken off the instruction path (`StretchIBox.bsv`, `chk` 2 -> 0): 131
    cells moved, 64 closer (L, PDF 64) and 67 farther (64 of them DL,
    PDF 66); mean |residual| 1.206 -> 1.211. `memReadClocks` 4 was tried
    2026-11-18 (`atlas_oracle.md` item 15), with a mixed result too.
    The atlas does not arbitrate.
  - The choice was: (a) leave both, which is what is built; (b) take
    the 2 clocks off the instruction path, on the CE figures' reading.
    The owner took the recommendation, (a), until a page fixes pulse 0.
- **Moved to A11**, because both are about the bus and not the cycle:
  the transmit's overlap of a read with the write before it (A7's note,
  the destination unit shared with the next source word), and the A
  boxes at the low addresses (`ja_bp6a`, `ja_bm6a`, `ja_bb6b` and Perf.
  Char. PDF 108, against Buchholz §14.1's map).

**A11. The exchange as a bus requester with real overlap.**
- Memory-cycle stealing, the priority order and the byte-demand weights
  (`exchange_and_io.md` §4, Buchholz ch.16).
- The disk synchronizer's timing (`disk_subsystem.md` §4).
- I/O stops being a synchronous state machine.
- Exit:
  - `ka_ex1` (BX-0) passes. It has no instruction stream: an operator works
    it from the exchange's maintenance console (KA EX1 printed p.2). So a
    Bluespec bench does the operator's part through methods for that
    console's functions, and checks the printed outcomes of its forty or so
    tests (`bx0_exchange_decks.md` §5, §8, §9);
  - a deck shows computing continue under a tape read, with the
    printed cycle-stealing cost;
  - the MCP boot still passes.

**A12. The maintenance console** (Blosk p.6): start/stop,
display/store, single step, repeat mode, the index-storage test. It
goes as far as the pages specify, as testbench-visible controls.
- STATUS 2026-11-30 (docs/console.md §2-§3 has every control with its
  R23-9713 page). BUILT as `bsv/StretchMaintConsole.bsv`, a module
  outside the core that drives the core's existing interfaces, bench
  `bsv/StretchMaintConsoleTest.bsv` (tests/run_maint_console_test.sh):
  panel keys with the set-up switches (p.24's nine positions), address
  keys, Maintenance Mode, Display, Consecutive Display, Store,
  Consecutive Store (through
  `core.mem`; external, index and internal storage checked), Enter Instruction (into 1Y only, as p.27 says), Start
  Clock and Stop Clock (the core's run latch), with registers W, 1Y, 2Y
  and X visible to the bench.
- STEP 2, BUILT 2026-12-05: the controls that act on the instruction
  unit and look-ahead. Six small StretchCore methods, all off at reset
  (the note above `yz` in `StretchCore.bsv`): `programHalt`,
  `singleOperation`, `haltStatus`, `panelWord`, `enterInstruction`,
  `disableLookahead`; the look-ahead full tests read `laFull`
  (`la.count() >= laCap`, 4 at reset). The console drives Program Halt
  D26 / Start D24 (p.25), Single Operation B26 (p.26, p.28's procedure),
  1/2/3 Pulse C20-C24 (p.25), Multiple Operation F58 at the Multi-Op
  key's 10 a second (p.23, p.28), Repeat Instruction F56 with p.23's
  cross-over, Enter Instruction's execution (p.27), Disable Lookahead
  F52-F55 (p.23; bypassed per R23-9732 printed 1-5, PDF 276) and the
  index-storage test F61-F64 / A16 (p.24, p.27). Bench sections 8-13,
  injections in its header. INFERENCES, each in `console.md` §2: which
  address an entered word is for; Single Operation turning the trigger on;
  one instruction, not one level, per press; a disabled level as one slot
  fewer; the index test's start address, wrap, write data and pacing.
  MEASURED: pulse stepping is not clock-exact (101 1-pulses against 109
  straight clocks on the bench's program): the storage units count their
  time on every simulator clock, stopped or not (`console.md` §3).
- NOT BUILT, each with its reason:
  - AXXB Mode and a pulse's A/B phase: the model's clock is a count of
    pulse slots, with no frequency or phase (`clock_unit.md`).
  - F64's error stop: index storage and the I checker have no check
    circuits, so the test never finds an error.
  - Master, Error Trigger and Computer Reset, and the pulsed modes F69 /
    F70: p.25 names what each resets, not the state; the CPU sequences
    are in R23-9698 / R23-9699 (p.16), not held.
  - Option keys 28, 30, 31 (`console.md` §1.9): traced to MCP printed
    p.30 lines 6 and 19 and p.33 line 53; no bench runs them.
  - END on WRITE (p.155): `StretchIO.bsv`, owned by the FORTRAN session
    at this date, and it moves the PAST T MOVE run's pins.
  - 1Y with its ECC check bits: the storage interface returns the
    corrected word only.
  - The error-stop and feature-inhibit switches (p.23-24): the model
    has no check circuits for most of them to stop on.
  - Power on/off, marginal check, the scanner, the format rollers: these
    are electrical, with no logical effect to model.
  - The display/store clock-stopped interlock is an INFERENCE (no page
    says a press is refused while the clock runs).

**A13. The rest of the interrupt and execute rules** (rows §1a had no
milestone for, found by the 2026-11-24 refresh; Ref. Manual pp.43-51):
- IK, IJ and EK are defined and never set, and CBJ is never set. (MK is
  set since A10, 2026-11-30, by an uncorrectable storage word. No deck
  takes an MK interruption with the system enabled.)
- An E-box-class instruction at the interruption address (p.49, "may be
  of any type"; `rl_prepare` says it is unbuilt).
- p.50's two disabled-state exceptions.
- A Class S alert during an EX/EXIC subject instruction.
- EX/EXIC's 1 ms USA end (LVE has one).
- AD for an instruction counter stepped past the end of storage.
- EXIC's p.51 item (d); IF beside EXE under EXECUTE.
- The stale "IF is not implemented at all" comment in `StretchCore.bsv`
  (IF is built).
Exit: a deck per item, with its injection; §1a's interrupt and EXIC rows
done.

*Status, 2026-12-24.* Pages are Ref. Manual printed (PDF); the observed
injections are at each deck's line in `tests/run_tests.sh`.

| Item | State |
|---|---|
| IJ | **built** for an instruction word (1Y / 2Y; R23-9732 printed 7-1 item d and Table 3.7.9, PDF 205, 217) and for the I-box operands Table 3.7.7 names (PDF 215: EX / EXIC, R / RCZ, the direct index operations but RNX, the immediate ones). An uncorrectable instruction word no longer raises MK. `mkFetchAlert`, `identifiedOperand`; `decks/fetch_alerts.strap`. OPEN: an E-box operand's error (Ref. Manual p.128, PDF 131, "instruction-reject or instruction-check", no table), a bare CBR's refill and BRANCH ON BIT's word stay MK |
| IK | **OPEN.** No page read says what sets it. Searched: R23-9732's Error Analysis (printed 7-1 to 7-4, PDF 205-208), which defines MK, IJ, AD, USA, IF and has no IK entry, and its whole OCR text, where IK is only an ALD line ("IND REG POS 01-IK INSTRUCTION CHECK", page 37.12.00.1) |
| EK | **OPEN.** An exchange malfunction (p.111, PDF 114); the model has no exchange fault to report, and a planted one would be an invented source in `StretchIO.bsv` |
| CBJ | **built** (`StretchExecute.busyRejects`; p.118, PDF 121; Figure 40, p.123, PDF 126): READ, WRITE, CONTROL and LOCATE while status bits wait in the control word. With it, RELEASE SEOP now turns off a waiting EOP as printed p.121 (PDF 124) says; the model left it on. `decks/io_channel_busy_reject.strap`. MCP's own bootstrap meets none (6,093,305 cycles, unchanged). Eleven of the project's I/O decks ran operation after operation disabled and were given a RELEASE SEOP between them (`io_tape_control_modes`, `io_tape_mark`, `io_tape_unit_ready`, `console_write_lights`, `console_keyboard`, `io_tape`, `io_disk`, `io_disk_image`, `io_reader_printer`, `card_reader`, `host_tape/io_tape_reels`). The "still connected" half cannot arise: a transfer holds the CPU |
| E-box-class interruption instruction | **built.** `mkIntEntry`, `rl_int_ebox`; `decks/int_ebox_instr.strap` |
| p.50's two exceptions | **built** (`execOpExceptions`): p.50 (PDF 53). `decks/exec_op_disabled.strap`, and IBM's own TEST 1CA / 1CB / 2CA / 2CB run (`decks/ax5b_162_test_c_run.strap`). Five decks read AD or EXE itself after a disabled EX / EXIC, which p.50 has turned off by then; they now read a mark their table entry leaves (`ex_exe`, `ex_exe_bind`, `exic_addr`, `exic_subject`, `branch_invalid_address`) |
| Class S during a subject | **built**: p.53 (PDF 56) examples 2, 4 and item 2b. `decks/ex_subject_alerts.strap`. Example 1 (a protected SWAP address sets DS *and* DF) is **built** too, 2026-12-25: `decks/mvm_xmit_protect.strap` |
| USA for EX / EXIC | **built** in `mkEBox.resume`; p.45 item 17 (PDF 48). `decks/ex_usa.strap`. R23-9732 printed 7-3 (PDF 207) gives the mechanism as two time-clock pulses (PUSA, then USA), so the real limit falls between one and two pulse periods; the model counts 1 ms from the start, as LVE does. A TRANSMIT subject running past 1 ms is not ended |
| AD past the end of storage | **built**: AD, or IF if protected; p.52's third example (PDF 55). `rl_fetch_alert`; `decks/fetch_alerts.strap` |
| p.51 item (d); IF beside EXE | **built**: `subjectStops`, `exeAlerts`; p.51 (PDF 54), p.52's SIC + CBR example. `decks/ex_subject_alerts.strap`. A main-program SIC whose own address is uninstalled is still not AD |
| The stale IF comment | done |

Seen while building A13 and NOT built, beside the residuals in the table
(reported by the A13 agent, no deck yet):
- a main-program instruction at a protected location, with IF masked on, is
  not suppressed (BUILT 2026-12-25: `decks/mvm_ifetch.strap`);
- the second word of a subject instruction that straddles two words is
  not monitored.

One of A13's 26 injections is not caught: an interruption instruction
that leaves a recovery point behind (nothing is prepared behind it). The
other 25 were caught on an instrumented copy made before the last timing
and deck edits; they were not repeated on the merged tree.

## The board: the model must also FIT (added 2026-11-24)

The project's target is the ULX3S-85F (`fpga_feasibility.md`), and this
plan said nothing about it. The last whole-core place-and-route
(2026-10-16, §9.3.6a) measured:
- `TRELLIS_COMB` at 375,223 against 83,640 (448%);
- `DP16KD` at 384 against 208 (184%);
- `TRELLIS_IO` at 1,066%, from the unwrapped ports.

A model that matches every page and does not fit has not met the goal.

- **F0. Re-measure on master.** Every multi-cycle box since 2026-10-16
  should have moved COMB. Run it when no suite is running: it took about
  3 hours at full load. Record per-module LUT4 in `fpga_feasibility.md`.
  **RUN 2026-11-25** (`fpga_feasibility.md` §11, `fpga/synth_core.sh`,
  reconstructed). Per-module yosys figures: 686,817 LUT4 (`-noabc9`,
  an upper bound) and 102,219 FF in all. 82% of the core's flip-flops
  are two fixtures held in registers: `mkDiskSourceSmall` (65,536) and
  the console capture `consoleImg` (16,384). Move them out (D3, a BRAM
  or UART console), then re-run F0 fixture-free to read the core's own
  logic. nextpnr was not run.
  **FIXTURES MOVED TO BLOCK RAM, 2026-11-25** (`fpga_feasibility.md`
  §11.1). Both are now `BRAMCore`s with a written mask. The disk read
  keeps its one-clock latency, so no cycle count moved. The console's
  testbench read became a request and a response. The re-run gives
  369,181 LUT4, 21,517 FF and 392 DP16KD for the whole design; the
  core's own logic is 344,369 LUT4 and 19,310 FF. The fixtures were 48%
  of the core's LUT4. Still in registers: the reader, printer and tape
  images (5,120 bits).
- **F1. A design rule for A3/A4.**
  - The units are built at the machine's own widths: the SAU a byte pair
    per 0.6 µs step (Buchholz p.209), the PAU's one shared multiplier
    tree (Fig. 14.7).
  - A unit that wraps a combinational 64-bit function in a request and
    response does not count.
  - Each A-milestone reports its LUT4 delta (per-module `yosys stat`,
    minutes, not the 3-hour run) beside its atlas delta.
- **F2. Core storage to SDRAM.** This is the 184% DP16KD, done the
  same way as the disk plan's D3 (`~/.claude/plans/zazzy-noodling-sloth.md`).
- **F3. The I/O boundary.** The 1,066% IO is unwrapped ports. Write a
  ULX3S top (D4's). The console paper's testbench port
  (`io.readConsoleReq`/`readConsoleResp`, since 2026-11-25) is the port
  a UART drain would read on the board.
- Exit: nextpnr places and routes the six-unit core on an 85F. If it
  cannot, partitioning is recorded as an owner decision with the
  measured numbers.

**MCP: from stubs to MCP's own paths (added 2026-11-24).** IPL
completes, and MCP runs a job card through UNCODE, its loader and job end
(`boot_plan.md`; `NEXT.md` "THE BSS PROCESSOR, RECONSTRUCTED"). The run
leans on stubs: the dispatcher, `$RET`, and `$SCR`/`$FETCH` over core
images instead of the disk.
- **M-a. DONE 2026-11-24.** `check_bss_mcp_go.py` passes with the stub
  deleted. Every `$FETCH` is now DISK FETCH (pp.311-318), run against the
  disk saved by the same post-IPL run. BSS, PCBSS and the LB areas are on
  the tape (PROSA_EXTRA, RECONSTRUCTION). TWS's words are planted
  (SCAFFOLD). The remaining stubs are listed in the test header. As
  first written:
  Replace `$FETCH`'s core-image stub with MCP's own fetch from
  the 353. The simulated disk now holds what IPL writes (D2, merged
  `19b7234`: P1 writes arcs 0-32, 33 arcs, measured), so the stub's
  reason is gone. Exit: `check_bss_mcp_go.py` passes with the stub
  deleted.
- **M-b.** Then `$SCR`, `$RET` and the dispatcher, each the same way.
- **M-c.** A warm start needs C22-6678-1 p.32's "Disk IPL" card deck,
  which the repo does not hold. Search for it (G5), and reconstruct it
  only if it is lost, labelled RECONSTRUCTION.
- STRAP II and FORTRAN IV compiling under MCP, and the DCP (boot plan
  M4), follow. Their code status is in `archival_inventory.md`.

**IBM's own diagnostics as oracles, not yet run** (`archival_inventory.md`):
- The three memory tests, `ja_bp6a` (6 pp), `ja_bm6a` and `ja_bb6b`,
  gate A11a, the memory cycle. `ja_bp6a` is RUN (2026-11-24,
  `decks/ja_bp6a_memory_patterns.strap`, bit-exact against
  `verify_ja_bp6a_listing.py`; details in `archival_inventory.md`). It
  gives A11a no timing: the document states no unit-busy or cycle time.
  Its PDF p.1 puts the two A boxes at 40 (octal) and the four B boxes at
  100000, the reverse of `StretchMemory.bsv`'s map. That is open for
  A11 (moved there by A11a, 2026-12-25), and the model is not changed yet. `ja_bm6a` is RUN (2026-11-25,
  `decks/ja_bm6a_unique_adr.strap`, bit-exact against
  `verify_ja_bm6a_listing.py`, 264 checks). It gives A11a no timing
  either. Its limits put the lower memories at 100-77777 and the upper
  at 100000-277777 (PDF pp.4-8), agreeing with `ja_bp6a`, and its error
  message takes the box number from the address's low two bits (PDF
  pp.5, 9). It types on channel 39 (`TYPE SYN,19.32`, PDF p.11), where
  the model has no unit, so its run reads the message it builds in core.
  Upper memories and one whole pass are clean on the model; the
  100-pass O.K. is not reached. `ja_bb6b` is RUN (2026-11-26,
  `decks/ja_bb6b_worst_pattern.strap`, bit-exact against
  `verify_ja_bb6b_listing.py`, 574 checks, no row torn). It gives A11a
  no timing either. It writes runs of all-ones and all-zeros words, 8
  long in the upper memories and 4 in the lower, re-phased at 200000
  and 40000 (PDF pp.5, 12-13, 20), checks them, inverts them and checks
  again; a bad word makes it hang on `BRGZ,$`, and X14 counts passes
  (writeup PDF pp.1-2). That the runs are two words per interleaved box
  is an inference; the document states no interleaving. Its second
  half drives the machine's ERROR INJECTION (bit 58 of location 3,
  R23-9695 section 9, printed pp.114-115) for single ECC errors, and
  the model has no ECC or injection, so that half runs as plain stores.
  The checkerboards and one whole pass are clean on the model, and X14
  steps. An injected stuck-at-0 data bit (150000-150777) is caught:
  the program hangs on its `BRGZ,$` naming 150000. Observed, cause
  not investigated: the model's `halted()` does not rise on that hang. All three tests are now run; none states a memory timing, and
  all three put the A boxes low, the reverse of `StretchMemory.bsv`'s
  map.
- I-Box 2 and 3 (`jb_ax2a`, `jb_ax3a`, surveyed only) gate A8.
- BX-0 (`ka_ex1`) gates A11.

Transcribe and check each against its printed machine-code column with
`listing_oracle.py` (track B) before its milestone starts.

**Tooling:** `atlas_oracle.py` builds into the shared `bsv/build`, and a
suite run after it in the same tree failed the smoke test's schedule
check (2026-11-23, transmit diagnosis). Give it its own `-bdir`.

## Track B, beside track A

- 0.2 and 0.3 above.
- G3, the assembler (`strap/`; `NEXT.md` "ASSEMBLER COMPLETENESS"):
  - the blank after a radix specifier;
  - decimal-mode `DD`;
  - a blanked name followed by anything;
  - the integer in parentheses on a plain symbol;
  - printed p.166's label printed twice.
- G5, the render-and-mine queue (`source_audit.md`), feeding 0.3.
- The 353 disk plan (`~/.claude/plans/zazzy-noodling-sloth.md`
  D1-D6):
  - D2 (the host image file) and D4 (board bring-up) touch no core
    file, so they run here;
  - D1 and D3 edit `rl_io` and go on track A, after A11 settles
    `rl_io`'s shape.

## Decisions that are the owner's

Each is listed with a recommendation. None blocks the work: the
recommendation is built behind a switch until it is decided.

1. **D/ and the LAAR** (`NEXT.md` "D/ AND THE LAAR", atlas item 14):
   the sources say D/ takes the LAAR, and the atlas has room only if
   the divide is 2 clocks shorter. *Recommend:* follow the sources, and
   settle the divide's length from Fig. 3.8.16 in A4. Read 2026-11-23
   (`sau_pau_spec.md` §7): Fig. 3.8.16 gives D/ = `/` + 5 for one
   remainder-normalization pass (+2 a further pass), one clock under
   Table 2's `/` + 6; the chart draws no wait for the remainder's store.
2. **The shipped machine's two LAARs** (`NEXT.md` 2026-10-25):
   *recommend:* model the shipped machine, the one MCP ran on. Keep
   the one-LAAR reading of Perf. Char. as a switch. Read 2026-11-23 (`ibox_la_spec.md`): Fig 3.2.2
   sheet 2 (PDF 94, printed 2-4) assigns LAAR 1 if free, else LAAR 2
   (spot-checked on the image), and the level's FROM bit picks which LAAR
   the TBC sends (Fig 3.2.12). Perf. Char. p.3-21 (PDF 39) says one.
3. **One parallel multiplier or two: SETTLED BY THE SOURCES, one**
   (`sau_pau_spec.md` §6, 2026-11-23). Fig. 3.8.18 says the SAU multiply
   is "IDENTICAL TO FLOATING POINT MULTIPLY"; Figs. 3.11.1 and 3.11.10
   say "WAIT FOR PAU TO MULT AND XFER RESULT TO AB"; Buchholz p.208 and
   Fig. 14.7 show one CSA tree. The divider is shared the same way
   (3.11.8; 3.8.19). A3/A4 build VFL `*` and `/` as an SAU
   byte-assembly, a PAU request, then an SAU unload. No longer the
   owner's decision.
4. **CE Vol. III's word-4 contradiction:** *recommend:* keep the
   Reference Manual's reading (current behaviour), and record the CE
   reading.
5. **The multi-computer word-6 option:** *recommend:* leave it out.
   The project models a single-CPU installation; build it only if a
   source shows MCP depending on it.

## Order, and why

Phase 0 runs now. Then A1 → A2 → A3 → A6 → A7 → A4 → A5 → A8 → A9 →
A10 → A11 → A12, with A13 taken when a core slot is free between
them (its items are small and independent).

- A3 comes early because the VFL family is the largest remaining
  timing gap, and the serial unit is also the rewrite's largest
  structural gap: one piece of work closes both.
- A6 and A7 follow because their residuals are measured and their
  causes diagnosed.
- A4 after them: FP is already close.
- A8 and A9 change mechanism more than numbers, so they come once the
  numbers are settled and can show a regression.
- I/O last: MCP already runs on today's I/O, and A11 can be checked
  against a stable core.

The order is re-checked against step 0.1's numbers when they land.
