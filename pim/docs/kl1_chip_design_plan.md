# Plan: designing a better PIM chip with KL1

**Status: plan only.** Owner, 2026-12-20: "Make a plan to use kl1 to
model, simulate and iterate on improving the design of the chip." The
design ideas it would test are in `modern_pim_notes.md`. The owner's rule
of the same day governs both documents: no modern design is built until
the Bluespec PIM/m is identical to the original (`plan.md`, "Historical
accuracy rule"). Phases 1 to 5 below wait for that gate (owner
decision 1, section "Decisions"). Everything proposed here is
**OURS**. Facts about held software carry their sources.

## The idea

Model the chip in KL1, the language the chip was built to run, and
explore its design with KL1's own parallelism. This is also what ICOT
did. Its LSI-CAD programs were KL1 programs on PIMOS, and we hold four of
them (`icot_software_survey.md` table, IFS 57, 58, 59 and 65; the
archives are in `nonlocal/ifs/exper-apps/pimos/`):

| IFS | Program | Use here |
|---|---|---|
| 59 | Parallel logic simulator (`logisim`, Time Warp, TR-711) | gate-level simulation of small blocks |
| 57 | Standard-cell placement (`celplace`) | placement experiments |
| 58 | LSI routing (`lsirout`) | routing experiments |
| 65 | Co-HLEX hierarchical layout (`cohlex`) | layout experiments |

All four compile on our PIMOS today and stop at the run budget
(`ifs_apps.md`: NEEDS-SIMPOS, 60,000,001 instructions). None has run to
an end.

KL1 suits hardware modelling. A KL1 process reading and writing streams
is a hardware block reading and writing channels. A cycle-stepped model
is a set of processes that each take one message per cycle from each
input stream, and design points are independent goals that KL1 runs in
parallel.

## Phases

### Phase 0. The gate (in progress, not part of this plan)

The faithful PIM/m in Bluespec: the CU (the current F5 milestone), then
the D/A/R/S/E pipeline at one microinstruction per 65 ns cycle. It must
boot ipl:boot/0 to `Shell>> ` with every memory cell equal to `ref/pu`
at the 229 checkpoints, and report a cycle count and a stall breakdown.
That cycle count is the baseline every later number is measured against.

### Phase 1. ICOT's CAD programs running (after the gate)

Bring IFS 57, 58, 59 and 65 to the end of their own documented examples
on PIMOS, on the faithful machine or on the native KL1 runtime
(`ref/native`, about 50 million reductions a second on 16 threads,
`MULTICORE.md`). This is an app port under the existing rules: held code
is unchanged, and the stand-ins are labelled. It does not need the
faithful PIM/m, but the owner put it after the gate (decision 1). It gives the project historical KL1 hardware tools and a
substantial parallel workload.

### Phase 2. `kpim`: the faithful PIM/m as a KL1 timing model

- **What:** a cycle-level timing model in KL1. Each pipeline stage, the
  CU's two caches, main memory and (later) the network router is a KL1
  process, joined by streams that carry one message per cycle.
- **Driven by traces:** the Bluesim machine records, per
  microinstruction, the micro-address, the memory requests and their
  addresses, and the branch outcome. `kpim` replays the trace. It needs
  no microcode semantics, because the Bluesim run has already checked
  those against `ref/pu`.
- **Sampled traces:** the full trace is 1.09 G microinstructions. For
  exploration, use about 30 windows of 1 M instructions each, taken at
  checkpoints spread over the boot, chosen to match the boot's
  instruction mix (`modern_pim_notes.md`). Use the full trace only to
  confirm a result.
- **Calibration (done means):** on the faithful configuration, `kpim`
  reproduces Bluesim's cycle count and stall breakdown, exactly for the
  windows and within a stated tolerance for the whole boot. Until it
  does, `kpim` is not used to judge any design.
- **Where it runs:** written in the KL1 subset that runs on both PIMOS
  and `ref/native`. Exploration runs on `ref/native` for speed.
  Demonstration runs on PIMOS, on the faithful machine: the chip
  simulating its successor.
- **Cost estimate (OURS, to be measured):** at about 20 reductions per
  simulated cycle, a 30 M-instruction sample (about 165 M
  microinstructions) is 3.3 G reductions. On `ref/native` at 50 M
  reductions a second, that is about a minute per design point on all
  16 threads.

### Phase 3. Exploring the design space in KL1

- **Parameters:** one per idea in `modern_pim_notes.md`. The
  hard-wired instruction set (by kind), the S-stage tag resolution, the
  number of hardware threads, the scheduling queues, reclamation
  assists, cache sizes and associativity, and the word width.
- **Search:** an explorer in KL1 runs design points as parallel goals,
  sweeps one parameter at a time first, then searches combinations,
  pruning by a Pareto front of cycles against area. The search itself is
  the kind of parallel search KL1 was designed for.
- **Area and clock:**
  - Exact for finalists only, from yosys and nextpnr on the Bluespec
    variant (LUT4, FF, block RAM and Fmax on the ECP5).
  - An analytic SRAM and logic model for everything else (OURS,
    labelled, calibrated against the faithful design's synthesis).
- **Output:** a results table per round (design point, cycles on the
  samples, estimated area and clock, time to `Shell>> `), committed
  with the KL1 sources and the trace digests it used.

### Phase 4. A finalist in Bluespec, checked by the boot

- **Variant, not edit:** the chosen change is built as a Bluespec
  variant beside the faithful model (its own modules and build flag).
  The faithful model is never edited for it.
- **The boot is the oracle:** the variant must reach `Shell>> ` with
  every memory cell equal at the 229 checkpoints. Work that replaces
  microcode (direction 1 of the notes) must match the faithful model
  instruction by instruction.
- **Prediction check:** the variant's measured cycles must match
  `kpim`'s prediction within the stated tolerance. A miss means `kpim`
  is wrong: fix the model and re-run the round before trusting it again.
- **Gate level, optional:** ICOT's `logisim` (phase 1) simulates small
  blocks of the variant's yosys netlist, checked against Bluesim.

### Phase 5. Iterate, then scale out

- **Iterate:** repeat phases 3 and 4. Each round records what was
  predicted, what was measured, and what was kept.
- **Scale out:** multi-PE designs (the mesh, `modern_pim_notes.md`
  direction 6) wait for the multi-PE work, which is deferred. `kpim`
  then adds the network router as processes.

## Rules

- The faithful model and the held microcode are never changed for a
  design experiment.
- Every number is labelled MEASURED, DERIVED or OURS (estimate).
- No variant counts as working without the boot's equality check.
- A KL1 model is trusted only while it reproduces the faithful baseline.

## Decisions (owner, 2026-12-20)

Owner: "after the faithful pim/m, measure by chip size, kl1 can be fast
first and then move in."

1. **Phase 1 waits for the gate.** ICOT's CAD programs are brought up
   after the faithful PIM/m, not before.
2. **The cost axis is chip size.** Designs are ranked by cycles against
   area. ECP5 resources (LUT4, FF, block RAM) are the measured figure for
   finalists. The analytic model's area for the other design points is
   labelled OURS and calibrated against those syntheses.
3. **KL1 runs fast first, then moves in.** `kpim` and the explorer are
   developed and run on `ref/native` first. They then move onto PIMOS on
   the faithful machine (Bluesim, then the board), where the chip
   simulates its successor.
