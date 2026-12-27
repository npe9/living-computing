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

## Screens (2026-12-27)

`run.sh` ends by drawing four screens from `out_strio.txt` with
`ref/native/winpng.py` (OURS: windows.py's stream replayed up to a
transcript line, each open window framed at the place and size fep.py
gave it, in the HELD test_11 font, every glyph found; the login's
console has no geometry in the stream and is not drawn):

| PNG | after line | What it shows |
|---|---|---|
| [`native_strio_1_menu.png`](../simpos/screens/native_strio_1_menu.png) | 63 | the manual's example: MENU (10 x 5 at 224,224) and ECHO WINDOW (36 x 13 at 180,0), `PLEASE SELECT MENU` |
| [`native_strio_2_session_end.png`](../simpos/screens/native_strio_2_session_end.png) | 92 | each item's `start ... end`, then `SESSION END` and `Terminate Device` |
| [`native_strio_3_edges.png`](../simpos/screens/native_strio_3_edges.png) | 142 | `siot:edges`: the Listener's `abnormal` answers, two menus and the echo window |
| [`native_strio_4_twice.png`](../simpos/screens/native_strio_4_twice.png) | 165 | `siot:twice`: two devices at once (the second echo window over the first, both at 180,0) |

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

## The Bluespec FEP emulator (done at the merge, 2026-12-26)

The cloud sandbox this was made in had no `bsc`, so the branch left
`bsv/PimmFepEmu.bsv` unchanged and `bsv/run_fepemu.sh` failed on
`direct_kernel` (observed at the merge: commands 381-386, the first 601
of an unknown name refused why 7 where the tape has `{Id, 5}`, then why
10). The change was made when the branch was merged:

1. In the `create_string_io` branch an integer name stays
   `perr <= whyRequest`; a string that names none of `nm[0]`, `nm[1]`,
   `nm[2]`, `nm[5]` is answered `queue(plain(pdev, stAbnormal))`, with
   no `setDev` (`local` and `tcpip`, `nm[3]` and `nm[4]`, are no
   classes, so they too are 5).
2. fep.py serves two names the emulator does not have,
   `paragraph##performance_meter` and
   `my_device_package##string_io_example`; they are `nameOf` 6 and 7
   (`NNames` 6 to 8, both in the `while` of `names`, `#` (JIS 21 74)
   added to `unjisChar`) and stay refused as a limit of the emulator
   (`whyLimit`), not answered 5.
3. The header comment says both.

Neither name of step 2 is on a tape, so the tapes check step 1 only.
`bsv/run_fepemu.sh` after the change: PASS (9 tapes, on the three
builds).
