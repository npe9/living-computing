# `ref/pu/`: U4b: the held WCS in place of `mkPimmExec`'s sequencer

Part of `ref/pu/`; the index and the current state per topic are in
[`../README.md`](../README.md). Plan: `docs/pu_fast_plan.md` "U4" and F5.

## The plan (2026-12-09)

### What `mkPimmExec` does today

`bsv/PimmCore.bsv` is the PIM/m core that `bsv/run_pimm_lockstep.sh`
(63 benches, `ref/pimm/lockstep_*.py`) checks line for line against
`ref/pimm/pimm.py`. Its two stages are in `bsv/PimmStages.bsv`:
`mkPimmFetch` reads a code cell and the cell after it, and
`mkPimmExec` decodes the instruction and carries it out.

`mkPimmExec` is the hand-written sequencer that U4 replaces. One
`decode` rule (about 400 lines of `if (op == ...)` arms) covers every
KL1-B kind `pimm.py` has. About 170 further states (`XState`) follow
for the multi-cycle kinds. The exec stage drives the core's boxes over
request/response interfaces:
- data (`PimmDBox`: dereference, unify);
- hash (`PimmHBox`) and goal (`PimmGBox`: heap pointer, ready queue,
  goal and suspension records);
- string (`PimmSBox`), vector (`PimmVBox`), multiply/divide
  (`PimmMBox`) and merger (`PimmNBox`);
- shoen (`PimmShBox`), SCSI (`PimmScsiBox`), passive unify
  (`PimmPBox`), timer (`PimmTBox`), GC (`PimmGcBox`) and float
  (`PimmFBox`).

Its own state:
- the register files `PimmRegs` r (the A registers, 256), a (the
  arguments of the goal being built) and v (the work slots);
- the structure pointer `sp`;
- the clause-selection state `alt` / `noted`;
- the clock.

The runtime layouts (goal record, suspension record, shoen record) are
`asm/pimm_layout.py`'s. They are OURS, except where `pimm.py` already
follows the firmware: the merger record, write_variable, put_list.

### What the held WCS already runs, per kind

The table below is generated, not hand-counted, by `python3 ref/pu/u4b.py
table build/pu` after `bsv/run_pu_lockstep.sh`; this section shows its
top 30 rows and its summary line. Its columns:
- the census: `ref/pu/census_shell/full_kinds.tsv`, **pimm.py's**
  counts on the boot0 route to "Shell>>", 201,661,171 instructions;
- the held decode entry;
- whether that entry word is executed by ref/pu's pinned runs
  (`pu_coverage.py`'s four programs);
- whether it is executed by the Bluespec PU in lockstep (every W line
  of `run_pu_lockstep.sh`'s 23 runs, the sweeps left out).

"Entry run" is only that: the kind's first word ran at least once. It
does not mean the kind is covered. The census has 5,500 kind x tag
shapes, and only some arms of each routine are run (STATE.md, "Open
undecoded fields").

| kind | census count | decode | entry | form | pimf | entry run, ref/pu | entry run, Bluespec |
|---|---|---|---|---|---|---|---|
| put_value | 32582613 | 334 | 31da | Y | Y | yes | yes |
| try_me_else | 16894396 | 368 | 216a | Y | Y | yes | yes |
| read_variable | 13191467 | 3b4 | 34a0 | Y | Y | yes | yes |
| put_integer | 9665535 | 331 | 31cd | Y | Y | yes | yes |
| switch_on_non_integer | 9179274 | 328 | 32e0 | Y | Y | yes | yes |
| execute | 7671699 | 361 | 4cc0 | Y | Y | yes | yes |
| set_value | 6984328 | 314 | 3187 | Y | Y | yes | yes |
| write_value | 6472019 | 325 | 31c9 | Y | Y | yes | yes |
| wait | 6384411 | 3e0 | 38c0 | Y | Y | yes | yes |
| switch_on_non_vector | 5276112 | 32b | 2401 | Y | Y | yes | yes |
| switch_on_non_list | 5218761 | 32a | 3300 | Y | Y | yes | yes |
| write_variable | 4712925 | 324 | 3195 | Y | Y | yes | yes |
| wait_integer | 4640385 | 3a1 | 39a0 | Y | Y | yes | yes |
| less_than | 4100417 | 3f0 | 3a48 | Y | Y | yes | yes |
| get_value | 3800238 | 3bc | 38a0 | Y | Y | yes | yes |
| put_marked_value | 3608547 | 336 | 3278 | Y | Y | yes | yes |
| get_bound_value | 3187056 | 3bd | 3880 | Y | Y | yes | yes |
| otherwise | 2998153 | 36a | 1c00 | Y | Y | yes | yes |
| add | 2973457 | 3f4 | 3a68 | Y | Y | no | yes |
| switch_on_non_atom | 2835359 | 329 | 32e2 | Y | Y | no | no |
| b_add | 2781716 | 2c0 | 2928 | Y | Y | yes | yes |
| switch_on_constant | 2773447 | 32c | 2425 | Y | Y | yes | yes |
| string | 2623699 | 3e5 | 3ad7 | Y | Y | yes | yes |
| b_string_element | 2493009 | 2cd | 505c | Y | Y | no | yes |
| set_variable | 2141121 | 313 | 318b | Y | Y | yes | yes |
| collect_list | 2085847 | 31e | 30a8 | Y | Y | yes | yes |
| put_list | 2078339 | 32e | 31d0 | Y | Y | yes | yes |
| collect_vector | 2062718 | 31f | 3002 | Y | Y | no | yes |
| put_atom[05] | 1744303 | 345 | 31ce | Y | Y | yes | yes |
| proceed | 1605975 | 360 | 216c | Y | Y | yes | yes |

Summary (2026-12-09, master fa32f623): 244 census rows (kinds, with
`put_atom[..]` and the `pimm.py stub` rows apart), 201,661,171
instructions.
- Entry run in the Bluespec lockstep: 175 rows, 195,304,040
  instructions (96.8%).
- Entry run in ref/pu only: 0.
- Entry run in neither: 69 rows, 6,357,131 (3.2%). The largest are
  switch_on_non_atom (2.84M), exclusive_or (1.39M),
  put_reused_structure (0.97M), new_instruction (0.75M),
  register_tag_and_value, shift_right, subtract, read_atom,
  vector_element and floating_point.

### Where PimmCore's state and the firmware's differ

The interface between the two is `mkKl1Pu`'s, unchanged. It takes
`reset`, the `poke*` methods (registers, IR, COND, TDAR, the flags),
`exec(upc, cont)` and `result`. A `PuRes` per held word carries every
effect: the An / R / W writes, `memr` / `memw`, the flags, the next
micro-PC and the stop bits. The memory sits behind `PuMem`.

| PimmCore | firmware (the PU) | needed by |
|---|---|---|
| `PimmRegs.r` 0..255 | An 0..63 (`an`; the PU stops on an index over 63, stop 63) | every kind |
| `PimmRegs.a` (a register file) | the goal record in memory, `[R10 + i]` | set_* |
| `sp` (exec register) | R02 | write_*, read_variable |
| `PimmMem` ports: request, then a later response | `PuMem.read`: an ActionValue answered in the same commit rule | every kind that reads memory |
| `gbox` bump allocation from the heap pointer | the free lists R19 / R1a / R1b, refilled from R1f (3365-337f) | set_variable, put_variable, put_list, write_variable, put_vector_N |
| `gbox` ready queue, `pimm_layout` goal records | R14 and the goal stack entry table, R13 / R12 / R16 (u3.md) | enqueue_goal, execute, proceed |
| `alt` / `noted` | R04 / SUSPF / R18 (sst) and the hook chain | try_me_else, otherwise, suspend, the waits |
| the S stage | `setup.py` (OURS: FORMS, the ODPF forms, TDAR from the TGT, deref) | every kind |

Byte-identity with the hand-written path (the oracle of the stages
below) holds only while the firmware's effects map onto PimmCore's
state one to one. It ends at the first kind that allocates. The
firmware takes cells from its free lists and the core takes them from
the heap top, so the addresses differ from that point on. That
comparison needs check_pu's address renaming, or the whole core on the
firmware's layouts.

### The staged swap

At each stage, the kinds of that stage go to the held WCS behind the
compile-time switch `PIMM_U4B` (`bsv/PimmStages.bsv`). The hand-written
arm stays and remains the default build, and the default build is the
oracle: the switched build's stdout must be byte-identical to it on
every bench of `run_pimm_lockstep.sh`. The runner is
`bsv/run_u4b_compare.sh`.

1. **Register moves** (done, below): put_value, put_integer, put_atom,
   put_nil. 44.4M census instructions (22.0%). No memory, one held
   word each.
   - Done: every bench byte-identical; the PU's counts per bench
     pinned (`u4b.PINNED`); injections caught.
2. **Goal-argument and structure writes**: set_value, set_integer,
   set_atom, set_nil, write_value, write_integer, write_atom,
   write_nil. 14.1M (7.0%).
   - Needs a write-only CU adapter onto a `PimmMem` port. Writes are
     posted, so `PuMem.write` can keep its interface.
   - [R10 + i] is projected onto `PimmRegs.wa(i)` (OURS projection,
     declared).
   - R02 is poked from `sp`, and its write is returned to it.
   - Done: as stage 1, with the M / A trace lines in the same order.
3. **Reads without allocation**: read_variable, get_value,
   get_bound_value, the switches and waits (the S stage's tag dispatch
   from the TGT, deref), less_than, add, the guards.
   - Needs a split-phase `PuMem` read (an interface change to
     `mkKl1Pu`; the BDPI store gets the same interface, so
     `run_pu_lockstep.sh` stays at 23 runs PASS).
   - Needs a Bluespec S stage for the `s_tag`, `x_tdar`, `s_odpf*`
     forms in place of `setup.py`'s pokes, with the data box as the S
     stage's dereference.
   - Needs the reading groups. The box's `reset` leaves MODE at 0, so
     a kind whose reading is word-scoped under blt / fam / pkt
     (`PimKl1PuWords.bsv`) stops in the core. The box must set MODE as
     `u4_lockstep.mode_of` does, or the readings must be made
     unconditional first.
   - Done: byte-identical, per kind.
4. **Clause selection and suspension**: try_me_else, otherwise,
   suspend, the hook chain.
   - Needs PimmExec's `alt` / `noted` replaced by the firmware's
     R04 / SUSPF / sst state.
   - Done: byte-identical, since the trace shows only registers,
     memory and ends.
5. **Allocators and the scheduler**: set_variable, put_variable,
   put_list, write_variable, put_vector_N, enqueue_goal, execute,
   proceed.
   - Needs the core on the firmware's layouts: free lists, goal records,
     goal stack.
   - The oracle changes here. It is ref/pu (u3_goals.py's per-pick
     compare, with renaming) or pimf, no longer the hand path.
   - Done: per kind, the u3_goals / f4 runs on the Bluespec core.
6. **Built-ins**: the rest, family by family, behind F3's readings.
   Then the hand-written arms go where a held routine exists, and
   `mkPimmExec` becomes the D/A/S stages around the PU.

What becomes of each box (the boxes are the core's, not the firmware's):

| box | taken over by | stays because |
|---|---|---|
| `PimmDBox` (deref, unify) | stage 3: the S stage's deref; the routines' own unify (get_value 38a0, 0802 ...) | its S-stage deref may stay as the S stage's |
| `PimmHBox` (hash_on_constant) | stage 6, the held hash 26e1 (check_hash.py: the same function) | |
| `PimmGBox` (heap, queue, records) | stage 5, the firmware's allocators and goal stack | |
| `PimmSBox`, `PimmVBox` (strings, vectors) | stage 6, F3 family (B) | |
| `PimmMBox` (multiply, divide) | stage 6, F3 family (A) (the ALU loops 24d4, 2525 ...) | |
| `PimmNBox` (merger) | stage 6: the firmware's merger arms (u3e_merger.py) | |
| `PimmShBox` (shoen) | stage 6, F3 family (H) in part | create_shoen and the exception path are not run on the held words |
| `PimmScsiBox` | | its firmware is lost (the box header: OURS); F3 family (D) ends at the board boundary |
| `PimmPBox` (passive unify) | stage 6, wait_value's routines (38d6-3a40) | |
| `PimmTBox` (timer) | | the alarm is the PE's (VPIM); set_timer was left by F3 family (H) (`family_h.md`) |
| `PimmGcBox` | | INFERENCE / OURS throughout (the box header); the firmware's GC is not run |
| `PimmFBox` (float) | stage 6, F3 family (F) (no FPU chip: the integer ALU) | |

## Stage 1: the register moves on the held WCS (2026-12-09)

- `bsv/PimmUBox.bsv` (`mkPimmUBox`, synthesized on its own) is the
  held WCS as a box of the core. `req` takes the instruction cell and
  A[y]; `resp` answers with the routine's one An write, or a refusal.
  - Its S stage is `setup.setup`'s for the four forms: MDR1 := A[y],
    {EMO2, sx16(c16)}, {EMO2, v & ffffff}, or nothing.
  - It then runs `mkKl1Pu` (unchanged) from the held decode entry to
    the routine's `end`.
  - The memory behind the PU is a stub: a read is "never written",
    and a write is refused from `PuRes.memw`.
  - Any effect PimmCore has no place for is a loud refusal (stderr
    `U4B REFUSED ... why N`, then `E error`), never a fall-back: a
    memory access, an R / W / flag write, a second An write, more than
    16 words, a PU stop (an An index over 63 among them).
- `bsv/PimmStages.bsv`, under `ifdef PIMM_U4B` only:
  - the decode rule sends the stage-1 kinds to the box after the trace
    line and the clock, as every arm does;
  - rule `u4bDone` writes the An result through `regs.wr` and prints
    `U4B start words` to stderr.

  The default build is unchanged.
- `ref/pu/u4b.py hex DIR` writes the WCS, TGT and stage-1 decode
  entries (start, EMO2, form) from the held archive into the run
  directory's `build/pu/`, which is gitignored. It refuses if
  `setup.py`'s reading of a stage-1 kind is not one of the box's four
  forms. The starts are 31da put_value, 31cd put_integer, 31ce
  put_atom (35 decode entries, 340-35f), and 31cf put_nil.
- `bsv/run_u4b_compare.sh` builds the core twice, off and on (`-D
  PIMM_U4B`, each in its own bdir under `bsv/build_u4b/`). For every
  bench it runs both simulators and compares stdout with cmp. It checks
  the on trace with the bench's own `lockstep_*.py` and counts the PU's
  instructions and words from stderr. `u4b.py compare` checks the
  counts against `PINNED`.
- Result (2026-12-09, master fa32f623, all 68 benches, 43 min with
  both builds):
  - PASS. Every stdout is byte-identical to the default build, and
    every on trace passes its bench's lockstep.
  - 55 benches run a stage-1 kind on the PU: 4,629,282 instructions,
    one held word each (put_value 2,724,506, put_integer 1,787,747,
    put_atom 116,612, put_nil 417). Pinned per bench in `u4b.PINNED`.
    jtoa alone is put_integer x 366,129.
  - No refusal.
  - `run_tests.sh` runs the subset `ground merge ptab pool conv` (all
    four kinds, 11,657 instructions) on `run_pimm_lockstep.sh`'s
    simulator as the off side. The full set is the stage's done run,
    by hand: `bsv/run_u4b_compare.sh`.
- Injections into a private copy (`U4B_SRC`), OBSERVED; the runner's
  header has them:
  - the box given A[x] for put_value's A[y]: conv, asf and ground fail;
  - put_integer's c16 zero-extended: ptab fails, the subset's one
    negative constant;
  - put_atom's tag 0 in place of EMO2: merge, ptab and pool fail;
  - the decode arm's `ifdef` renamed (the define does not reach the
    build): every bench fails on its pinned counts, plus "no
    instruction ran on the PU".
- The refusal path, injected (`d[31]` test inverted: every stage-1
  instruction refused, why 9): ground and merge fail, with "U4B
  REFUSED" on stderr, "E error" in the trace, and "no instruction ran".
- `bsv/PimKl1Pu.bsv`'s interface and `run_pu_lockstep.sh` are
  unchanged (23 runs, PASS).

### What blocks stage 2

Nothing in the PU. Stage 2's set_* / write_* routines (3187, 3182,
3188, 3189-318a, 31c9, 31c7, 31c8, 3193-3194) write memory, and those
writes must land somewhere in the core:
1. A CU adapter from `PuMem.write` onto a `PimmMem` port, traced as the
   hand path traces its writes. It is write-only, so `PuMem` keeps its
   interface; reads stay refused.
2. The goal record. The firmware writes `[R10 + x]`, while the core
   keeps the argument registers in `PimmRegs.a`. This needs a declared
   projection (an OURS R10 base whose writes become `regs.wa`), or the
   core's argument record moved into memory (a change to the default
   path).
3. R02 = `sp`: poked in, and its write (`sp + 1`) returned to the
   exec stage.
4. The trace order: the hand path writes the M line and then moves sp.
   The box must keep that order.

Stage 3's blocker is the split-phase memory read (a `mkKl1Pu`
interface change) and a Bluespec S stage. (2026-12-22: both exist now, in
the F5 machine: `PuMemPort` on the CU, `f5_cu.md`; `mkSStage`, `f5_machine.md`.) Stage 5's is the layouts.
