# Shell probe, rows 3 and 4 (2026-12-23)

Sessions at PIMOS's console on `ref/native` (`demo.py none --shell --n 4`,
the released `slim.pkl`) after rows 3 (the attention key) and 4
(built-in exceptions) of `docs/native_full_support.md`, and rows 23 and 45
(undefined module or predicate; illegal merger input). `script_NAME.txt`
is what was typed; `<^C>` is the attention key (SIGINT to the session's
process group, as a terminal sends it), `<sleep S>` a pause, `<wait TEXT
S>` a wait for TEXT in the output, `<kill-stopped>` types `kill N` for
the job `status` last listed as stopped. `run.sh NAME` runs one again
(through `ref/native/shell_check.py --script`). Local paths in the
outputs are written `<repo>` and `~`.

| Session | What it shows |
|---|---|
| check_lis, check_shell, check_undef | `ref/native/shell_check.py`'s three cases (all PASS) |
| undef | rows 23 and 45 (`umtest.kl1`, linked with `!link_error warning`): `Undefined module> shtest_no_such_module: p/ 1`, `Undefined predicate> um2: nope/ 2`, `Illegal merger input> bad`; then the same three inside a shoen (`umsh:t/2`) come on its report stream and it goes on to `terminated` |
| lb3 | the second probe's lb3 again: `out(O).` with `O = used` now gives `Illegal merger input> used`, `New merger input> B` instead of stopping the run |
| err | the 2026-12-23 `err` script again: `X := 1/0` gives `Exception> integer_zero_division`, `X := a+1` gives `Exception> illegal_input_at_arg1`; the Listener goes on (the script's tail answers the `Exception[5.15]` prompt with goals, which PIMOS reads as commands, as before) |
| loop | `where:loop.`, Control-C: ` ?? Interruption`; `h` lists the keys (interrupt.kl1); Return continues the loop; Control-C and `a` abort it; `X = after_loop.` answers |
| dead | `where:w(_).`, Control-C, `g` (gc:go): no deadlock report, the goal waits on; Control-C and `a` end it |
| lis_wx | `where:w(X).`: the same (X is in the Listener's pool, never a deadlock, e-listener.tex 1496-1507) |
| exc | `exception(9)`, `(10)`, `(11)` reported as before; `exception(13)` (merger deadlock) still unreported, but Control-C now gives the console back: the job is listed `stopped`, and `cn` answers |
| exc5 | `exception(5)`: `Integer zero division occurred !!`, `Builtin : divide(1,0,A)`, `Job 1 was aborted .`; `cn` answers |
| job | `work::where:lp`, Control-C: `stopped`; `fore` runs it again, Control-C stops it again; `kill N` then Control-C: `Job 2 was aborted .`; `cn` answers |
| setnode1, lis_node | row 2, unchanged: `set node = 1` then `cn` prints nothing; `where:show@node(3).` prints its line and the Listener does not come back |
