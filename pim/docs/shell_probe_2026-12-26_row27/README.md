# Shell probe, row 27 (2026-12-26)

One session at PIMOS's console on `ref/native` (`demo.py none --shell
--n 4`, the released `slim.pkl`) for row 27 of
`docs/native_full_support.md`, a string I/O device. `run.sh` runs it
again (`ref/native/shell_check.py --case strio`). `script_strio.txt` is
what was typed (`<wait TEXT S>` waits for TEXT; `%window ..` is
demo.py's, not PIMOS's), `out_strio.txt` the transcript. In `strio.kl1`,
module `string_io_example` is the manual's program, unchanged; `siot` is
an OURS test module.

| Part of the session | What it shows |
|---|---|
| `work::string_io_example:go` | the manual's example end to end: its menu, a word that is no item, each of the five items, `SESSION END`, `Terminate Device` |
| the same, Control-C at the menu, `kill` | the job is stopped, then aborted; the device closes and the shell answers `cn` |
| `siot:missing("paragraph##receiver", R)` | `create` of a class the FEP does not have: `abnormal`; the same request device then makes the manual's class |
| `siot:early(R)` | commands 2 and 1 before the initialization, and 9: `abnormal` each |
| `siot:edges(R)` | one element in place of four at the initialization, `abnormal`; a right one; a command with no clause, `abnormal`; the device goes on |
| `siot:twice(R)` | two devices at once, the first menu answered first |

## Sources

`Eman/` is in `docs/nonlocal/pimosman.tar.Z`, `src/` in
`docs/nonlocal/pimos.tar.Z`.

- A missing class is `abnormal`: `Eman/e-ioctrl.tex` 1014. PIMOS's side:
  `src/bios/fep_module/strio_dvc.kl1` 60-63 (a status other than normal
  makes no device), `src/server/fep/string_io/strioRdvc.kl1` 135-137.
- The example class: `Eman/e-strio.tex` 91-150 (ESP), its KL1 program
  155-198. A clause that fails is `abnormal`: `e-strio.tex`, "Method to
  be defined", and `e-ioctrl.tex`, `io/3`.

OURS in the stand-in (`ref/pimm/fep.py` `Fep.example_io`,
`ref/native/windows.py`): an item's name typed in place of the mouse's
click; the menu's place; the echo window's 400 x 190 dots shown as
36 x 13 characters of an 11 x 14 cell; both windows gone when the device
closes; `:trace_string_io` does nothing.

## The Bluespec FEP emulator: a change still to make

There is no `bsc` in the sandbox this was made in, so
`bsv/PimmFepEmu.bsv` is NOT changed. `ref/pimm/record_fep.py` and
`fep_tapes/direct_kernel.tape` follow fep.py, so **`bsv/run_fepemu.sh`
is expected to fail on `direct_kernel` until this is done**: at the first
601 of an unknown name the emulator refuses (why 7) where the tape has
`{Id, 5}`. The change:

1. In the `create_string_io` branch (`mcmd == reqCreateStrIo`), split
   the refusal: an integer name stays `perr <= whyRequest`; a string
   that matches none of `nm[0]`, `nm[1]`, `nm[2]`, `nm[5]` is answered
   `queue(plain(pdev, stAbnormal))`, with no `setDev` (`local` and
   `tcpip`, `nm[3]` and `nm[4]`, are no classes, so they too are 5).
2. fep.py serves two names the emulator does not have,
   `paragraph##performance_meter` and
   `my_device_package##string_io_example`. With step 1 alone they would
   be answered 5, which is not fep.py's answer. To keep them refused as
   a limit of the emulator (`whyLimit`), add both to `nameOf` (`NNames`
   6 to 8), to the `while` condition in `names`, and add `#` (JIS 21 74)
   to `unjisChar`, which does not decode it now.
3. The header comment: 601 of another name, and the example class under
   STILL MISSING.

Neither name of step 2 is on a tape, so the tapes check step 1 only.
