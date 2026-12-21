# A modern PIM processor: design notes (not to be built yet)

**Status: notes only.** Owner, 2026-12-20: "make notes about what you
think a modern pim processor would look like but do not execute until we
have a real pim to work with." Nothing here is to be implemented, and
nothing here may change the faithful model, until the Bluespec PIM/m is
identical to the original. That means the five-stage pipeline D/A/R/S/E,
one microinstruction per 65 ns cycle, the two-cycle tag branch and the
CU's 1 K / 4 K-word direct-mapped caches (`pim_architecture.md` §1, §2,
§6), booting ipl:boot/0 to `Shell>> ` cycle for cycle. Every proposal
below is **OURS** (speculation). The PIM/m facts it starts from carry the
labels and citations of the documents named.

## Why wait for the real PIM

A modern design is worth having only against a baseline, and the honest
baseline is the PIM/m as built, running ICOT's own microcode and PIMOS.
Once that exists in Bluespec, each idea below is one change, measured on
the same boot, and the boot doubles as the correctness oracle: every
change must still reach `Shell>> ` with every memory cell equal to
`ref/pu` at the 229 checkpoints. Until then these notes cannot be
measured, only argued.

## What the boot already tells us (MEASURED, F4 thirty-third)

- 200,226,415 KL1-B instructions and 1,094,520,003 microinstructions to
  `Shell>> `: **5.47 microinstructions per instruction** on average.
- The mix is concentrated, but less than RISC folklore would suggest.
  The top kind is 16.3%, the top 5 are 40.8%, the top 10 57.3%, the top
  20 76.0%, the top 30 87.0% and the top 50 97.8% of 219 kinds. The
  leaders are put_value 16.3%, try_me_else 8.5%, read_variable 6.6%,
  put_integer 4.8%, switch_on_non_integer 4.6%, execute 3.8%, set_value
  3.5%, write_value 3.2%, wait 3.2% and switch_on_non_list 2.7%.
- Register moves, clause selection by tag (try / switch / wait) and
  structure reading and writing dominate. Arithmetic is small.
- To collect once the real PIM exists: cycles per instruction by kind,
  the stall breakdown (tag branch, cache miss, dereference chains), the
  CU hit rates, and the share of time in scheduling, suspension and GC
  routines.

How they would be modelled and compared, in KL1, is
`kl1_chip_design_plan.md`.

## Candidate directions

Each needs the measurement named before it is worth trying.

1. **Hard-wire the common instructions, keep microcode for the rest.**
   The top 30 kinds are 87% of instructions. A modern PU could execute
   them as fixed-function pipeline operations (most are a move plus a
   tag test) and trap the long tail, which includes the shoen, merger,
   SCSI and float routines, to a microcode engine running the held
   routines unchanged. The PIM/m's RAM decode table and nano-code
   (`M92` p. 428) are the natural place to mark which path a kind takes.
   *Measure:* cycles per kind on the faithful model.
2. **Tags as first-class datapath state.** The PIM/m already has 8-bit
   tags on 40-bit words, an S stage for operand set-up and multi-way tag
   branches costing two cycles. A modern version would widen the word
   (64 bits: tag plus a 56-bit value), resolve the operand pair's tags
   in the S stage so the E stage branches in zero extra cycles, and
   follow short dereference chains in the R stage.
   *Measure:* how often the two-cycle tag branch and multi-step
   dereferences occur.
3. **Fine-grained multithreading instead of out-of-order execution.**
   KL1 programs usually have plenty of ready goals. A barrel or
   switch-on-miss PU holding several goals' registers could hide memory
   latency far more cheaply than speculation, and goal switching is
   already a firmware operation.
   *Measure:* the ready-queue length over the boot, and the miss stalls.
4. **Scheduling and suspension in hardware.** The ready queue (priority
   ordered; see the F4 thirty-third scheduling correction), the goal
   records and the suspension and resumption hooks are firmware routines
   today. Small hardware queues per priority level, with goal records
   kept in a dedicated buffer, would take them off the critical path.
   *Measure:* the share of microinstructions in enqueue, dequeue,
   suspend and resume routines.
5. **Memory reclamation assisted in hardware.** KL1's MRB
   (multiple-reference bit) makes most structures reclaimable
   immediately. Doing the free-list push and pop and the MRB checks in
   the memory pipeline, with an incremental collector for the rest,
   would remove GC pauses.
   *Measure:* the share of time in collection and allocation routines.
6. **Many simple cores on a mesh, message passing, no coherence.** The
   PIM/m already has no cache-coherence protocol and joins PEs by a mesh
   network, up to 256 PEs in a 16 x 16 mesh (`pim_architecture.md` §1 and §6, from `M92` p. 425-427). A modern part would keep that
   model: hundreds of small cores, each with local SRAM, remote
   references exported and imported as in KL1's distributed
   implementation, and the network in hardware.
   *Measure:* only after the multi-PE work resumes (it is deferred).
7. **Caches sized for today.** 1 K-word I-cache and 4 K-word D-cache were
   1990 sizes. Larger and set-associative caches, with a write policy
   chosen from the measured miss mix, are the cheap win.
   *Measure:* the CU's hit rates on the boot.
8. **Implementation targets.** First an FPGA (the ULX3S's ECP5 at tens
   of MHz, then a larger part), then an ASIC estimate. In every case the
   faithful PIM/m in Bluespec stays as the reference model. A modern
   design is checked by running the same held microcode or, where it
   replaces microcode, by matching the faithful model instruction by
   instruction.

## Open questions

- Is it still worth keeping the held microcode as the slow path, or
  should a modern design re-implement the rare routines directly? The
  first keeps ICOT's code running unchanged, which is the project's
  fidelity goal.
- Which KL1 features would a modern design drop or change: priorities,
  shoen, generic objects? That is an owner decision, once measurements
  show their cost.
