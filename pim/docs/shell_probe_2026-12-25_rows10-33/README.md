# Shell probe, rows 10 and 33 (2026-12-25)

Sessions at PIMOS's console on `ref/native` (`demo.py none --shell --n 4`,
the released `slim.pkl`) for rows 10 (windows) and 33 (the window
messages) of `docs/native_full_support.md`: the outputs of
`ref/native/shell_check.py --case windows --case winmsg --out` this
directory (both PASS); `run.sh [NAME ...]` runs them again.
`script_NAME.txt` is what was typed (`<wait TEXT S>` waits for TEXT;
`%window ..` is demo.py's, not PIMOS's). `wmt.kl1` is an OURS test module,
served as a home file. Local paths in the outputs are written `<repo>`.

| Session | Row | What it shows |
|---|---|---|
| windows | 10 | `cat <= file("wmt.kl1") => window("out")` in window 2; the Listener in window 3; two windows of a program written in turn; one text buffer in two windows, drawn with `%window b2`; a line typed into a program's window; `monitor(S, s)` reporting in the Listener's window, `monitor_and_fork(S, f)` in one of its own, answered there |
| winmsg | 33 | each window message of e-ioctrl.tex 413-580 and its answer: `normal` for the set messages, `normal("asks")`, `normal(40,9)`, `normal(12,34)`, `normal("font:kanji_16.font")`, `normal("notes")` for the questions; `get_max_size` `normal(107,60)`; a size of 0 characters `abnormal`; a new window 6 x 7 |

The FEP's answers are described, with their labels, in
`docs/fep_services.md` 2.6 and 6.8a; how the windows are shown (OURS) in
`ref/native/windows.py` and `MULTICORE.md` "Windows".

What the second probe took for a missing window, `monitor(S, s), S =
[a,b,c|T]` showing nothing, is HELD behaviour: the monitor reports in the
Listener's window, and only while the goal typed with it runs
(e-inspecto.tex "Validation term for monitoring process";
`debugger/inspector/monitor.kl1`). `S = [..]` ends at once; with a goal
that binds S after 1.5 s (`wmt:late`) the reports come.
