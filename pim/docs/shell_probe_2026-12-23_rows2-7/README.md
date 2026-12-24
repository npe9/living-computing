# Shell probe, rows 2 and 7 (2026-12-23)

Sessions at PIMOS's console on `ref/native` (`demo.py none --shell --n 4`,
the released `pimos36-slim-c05ec9cb.pkl` as `M5_CACHE`) for rows 2 (a job
on another node, `G@node(K)` at the Listener) and 7 (trace and spy) of
`docs/native_full_support.md`. `script_NAME.txt` is what was typed;
`run.sh NAME` runs one again (through `ref/native/shell_check.py
--script`, which types the lines without waiting), `run.sh check_node`
runs `shell_check.py`'s `node` case (with waits and ordered checks).
Local paths in the outputs are written `<repo>` and `~`.

## Row 2

| Session | What it shows |
|---|---|
| setnode1 | the rows 3-4 session again: `set node = 1`, then `cn` prints `Current node   = 1`, `Number of node = 4`, twice (before: nothing, and the console dead) |
| lis_node | the rows 3-4 session again: `where:show@node(3).` prints `[{0,4},{1,4},{2,4},{3,4}]` and the Listener comes back; `cn:go@node(2).` prints `Current node   = 2`; `X = alive.` answers (before: dead after the show line) |
| lis_atom | the smallest case found: `atom_table:get_atom_name(abc, S)@node(3).` answers `S = normal("abc")` as the local call does (before: dead) |
| node_compile | with `set node = 1` the compiler runs on node 1 (klicshim, where), then `work::where:show` and `cn` there; `set node = 0`, `cn` prints `Current node   = 0` |
| check_node | `shell_check.py --case node`: all of the above with waits, 12 ordered checks, PASS |
| fail_node_run17 | (not made by run.sh) run 17 of 40 of the `node` case, the one that failed: after `where:show@node(3).` printed and the Listener showed `[5]`, `cn:go@node(2).` ran 0 reductions and nothing answered. Open |

The cause (found with heap dumps of the suspended goals, by predicate
name, at the end of each typed line): on the remote PE, the atom table's
cache sent `add_resource(atom, "atom", Res)` to the general-request
handler through a merger whose output was read on PE 0. The emulator's
merger wrote the message into the output's import cell instead of
sending `%unify`, so `Res` was never bound and the job's shoen never
terminated. Two more stops showed once the first was fixed: a merger
tail that was an exported variable (EUNDF, about one session in 25), and
a module word sent as code (the compiler on node 1). All three now
follow VPIM (`f_reduce_merger_unify.psl.c`, see `MULTICORE.md`
"Parallelism" and `docs/multicore_demo.md`).

## Row 7

`sample.kl1` is a small quicksort module (OURS) for the manual's own
example (`sample:qsort([5,1,4,2,3],List)`, e-listener.tex 4227-4240);
`run.sh tr_sample 4 sample.kl1` and `run.sh sp_sample 4 sample.kl1` use it.

| Session | What it shows |
|---|---|
| tr_sample | `trace.`, then `sample:app([1,2],[3],L).`: each reduction printed (`@0@4096   2   sample: append([1,2],[3],L)`, `L =[1|B]`, `(1)  append([2],[3],B)?`), Return after each, `L =[1,2,3]`; `notrace.` and the same goal untraced; `trace.` again, `sample:qsort([3,1,2],L3).` and `ntr`, which ends tracing and lets the goal answer `L3 =[1,2,3]` |
| sp_sample | `spy(sample, part, *).`, `spying.`, `sr.`, then `sample:qsort([3,1,2],L).`: each reduction of part/4 reported as `<1> sample: qsort/ 2 -->`, `@0@4096     + part([1,2],3,B,C)` and traced; `L =[1,2,3]` |
| tr_node | `trace.`, then `where:go(2, L).`: the goal `here(G)` thrown with `@node(1)` is traced on node 1 (`@1@4096   5   where: here(G)`), `L =[{0,4},{1,4}]`. Then `spy(where, here, *).`, `sr.`, `where:go(2, L2).`: the Listener job fails (`Reduction failure` in `listener_tracer_manager:spy_reduction(.., node(..), ..)`), the open item of row 7 |
| check_trace | `shell_check.py --case trace`: trace, notrace and spy_reduction on where.kl1's count/2, 22 ordered checks, PASS |

What the firmware has to do, and where it is written down: the
built-ins `apply_tracing(Code, ArgV, Id)` and `apply_spying(Code, ArgV,
SpiedCodeVect, Id)` (VPIM `interpreter/klb_body_blt_cont.psl.c`, TM-1044
s12 via `docs/literature_gaps.md` 2306-2314); exception 13 with the Info
forms PIMOS reads (`kernel/builtin/excpt_tbl.kl1` 316-338, 413-490). The
rest is PIMOS's own code: the Listener's tracer (`debugger/listener/
tr_driver.kl1`, `man_tr.kl1`, `tracer.kl1`) prints the lines and applies
the reported subgoals again.
