# Shell probe, rows 13 and 14 (2026-12-23)

Sessions at PIMOS's console on `ref/native` (`demo.py none --shell --n 4`,
the released `slim.pkl`, `where.kl1` from `../shell_probe_2026-12-23/`
served as a home file) for rows 13 (the primer's pipe) and 14
(`shutdown`) of `docs/native_full_support.md`. They are the outputs of
`ref/native/shell_check.py --case pipe --case shutdown --out` this
directory (both PASS). `script_NAME.txt` is what was typed (`<^C>` the
attention key, `<wait TEXT S>` a wait for TEXT, `<kill-stopped>` types
`kill N`, `<wait-exit S>` waits for the session to end by itself, stdin
still open). `run.sh NAME` runs one again. Local paths in the outputs
are written `<repo>` and `~`.

New in `demo.py --shell` with these rows (OURS): PIMOS's system console,
the values it gives `display_console`, is printed as `PEnn console>`
lines (an integer in the manual's `(  INTo) 00 XXXXXXXX` form,
e-sysman.tex 141-142; an atom made at link time as `atom #N`, its name
not being in the boot image's table; a vector as `vector`). Every
session now shows the boot's lines (`PIMOS V 3.600 20-May-93`,
`LOCAL  LOGIN SERVICE STARTS ***`, `CANNOT MAKE A TCPIP LOGIN
SERVICE!!`), which were always written but never shown.

| Session | What it shows |
|---|---|
| pipe | Row 13, HELD behaviour. `grep(":-") <= file("where.kl1") \| lc` prints no count; the system console shows `EXCEPTION WAS OCCURRED in PIMOS : error code:`, `atom #10014`, `vector` (the BIOS's monitor, `bios/boot/bios.kl1` 157-165). Control-C gives the console back with the job `stopped`, `kill N` aborts it, and the manual's form with `=> window("out")` counts 22 (where.kl1's lines holding `:-`) |
| shutdown | Row 14. `shutdown`, `no`: back at `Shell>>`, `cn` answers. `shutdown`, `maybe`: `Enter yes or no !!` and the question again. `yes`: `Shutdown started`, `User Server End`, `Statistics in PIMOS:` with two integers, `PIMOS END********` on the system console, then the session ends by itself, exit status 0 |

## Row 13: why it is PIMOS's own behaviour

The job has `<=` and no `=>`, so its stdio is `{in, out_inter}`, served by
`task_std_handler:in_outInter`. lc asks only for `in` and inherits
`out_inter`: `make_branch(out_inter)`, which `in_outInter` answers with
`out(...)` (`kernel/stdio/stdhdl.kl1` 299-305, where the in_out_inter
clause below it answers `out_inter`). lc's vector is then `{in, out, *}`
and `task_stdio:invoke_std_handler/3` has no clause for it
(`kernel/stdio/std.kl1` 281-296): a reduction failure. The linked binary
agrees (`ref/pimm/r7p_pipe.py`: on the reference, the failing goal's
vector is `{in(..), out(..), *}`, and changing that one `write_atom out`
to `out_inter` makes the line count; not re-run for this probe, the
machine being loaded). On `ref/native` a one-off print in `instr.rs`
`suspend` (not committed) showed exactly one reduction failure during
the pipe: arity 3, argument 1 a 3-vector of two 3-argument structures
with functors atom 0x10142 and 0x10143 and the atom 0x100f9, argument 2
the integer 0: the shape `invoke_std_handler({in(..), out(..), *}, 0, _)`
(the names of link-time atoms are INFERENCE: consecutive numbers for
`in` and `out`). PIMOS's kernel runs in the top task's shoen, so the
exception goes up to `bios_monitor`, which writes it on the system
console; the type atom #10014 is INFERENCE `reduction_failure`
(excpt_tbl.kl1 202-204). The real machine would show the same; the
emulator is not at fault, and nothing is changed for this row.

## Row 14: what PIMOS does on shutdown

HELD, all in ICOT's code, nothing changed in the emulator's semantics:
`shutdown_body` (`server/user/shutdown_b.kl1`) asks `Really(yes/no)?` in
the `pimos_standard_io_window` (lines 39-53; this login has neither
`task:make_window = no` nor `task:top_task`, so the window form, with no
`Shutdown procedure starts.` line) and on `yes` raises `shut_down`
(72-73). init's monitor writes `Shutdown started` and aborts the top
tasks (`kernel/init/init.kl1` 312-316); the user server manager writes
`User Server End` (`server/login/init/usersvman.kl1` 195; the manual,
e-sysman.tex 140, shows `login Server End`, another version's text). The
servers close their FEP devices (`{Id, 60}`, `{Id, 70}` on devices 16,
23, 24, 28, 34), the BIOS's monitor gets `terminated`, asks for
`statistics` and writes `Statistics in PIMOS:` and the two words, then
`PIMOS END********` (`bios/boot/bios.kl1` 77-80, 144-147, 166-170). The
`Will you reboot (Y/N)?` that follows goes to the BIOS's console device,
a stub that answers `abnormal` to everything (`bios/boot/console.kl1`),
so it never shows and `check_reboot0` ends the BIOS (bios.kl1 182-200).
Last, the FEP link's sender sends `{-1, 80}`, fep#terminate
(`bios/fep_module/scsi_fep.kl1` 232-235), which `ref/pimm/fep.py`
already notes as `Fep.terminated`. OURS: `demo.py --shell` ends the
session on that packet once the run is dry, exit status 0. The fix was
only to show the console and to end on the FEP's terminate; before it,
the same run went dry after `yes` and the session sat there.
