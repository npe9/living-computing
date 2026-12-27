# The printer system: the spooler, HARDCOPY, remote print (REC-S18)

Two parts, built the same day by two sessions:

1. the spooler manipulator (the system menu's `spooler`, login.com's
   `spooler_manipulator`), `virtual_printer`, `printer_spooler` and the
   management file: [`simpos_tools.md`](simpos_tools.md) §1a, test
   `test_spooler.py` (2026-12-26);
2. what that page listed as not built, here (2026-12-27): HARDCOPY, the
   classes `printer` and `laser_printer`, and remote print.

| piece | file |
|---|---|
| what programs print to | `standin/printer.esp`, `standin/laser_printer.esp` |
| remote print | `standin/net_print.esp`, `net_print_send.esp`, `net_print_receive.esp` (the two processes) |
| the dots of a page, the net print files | `psi/printing.py`, each model in `LABELS` |
| test (8), injections (11) | `psi/test_printing.py`, `tools/injections/printing.json` |

The sources are the notes on two IPSJ papers, `docs/simpos/subsystems/notes/
ipsj.md` (114017, 36239); **the papers themselves are not in git and were not
reached in this session**, so nothing here goes beyond the notes. TM-125 PDF
p8 is the printed listing `tm0125_p08.txt`. The calls are the held
programs' own (USAGE).

## HARDCOPY

TM-125 PDF p8 9) "take the window's hardcopy". The middle button's window
manipulator now offers it, in the page's order, before EXIT. The window is
read whole: the windows over it are lifted first and laid back after. A
program sends `:hardcopy(W)`, `:hardcopy(W, laser_printer)` (euod
`DEF/def.esp:910`) or `:hardcopy(W,X,Y,Wd,Ht)` (cbcdss). The page is a job
like any other, its text the plain PBM form (OURS), so with a host disk
kept (`simpos_disk.md`) a printed page is a picture file.

## `printer`

`:get(#printer,P)`, put_line/2, new_line/1, new_page/1, `:release(P)`, as
wffed2.esp and REMLOG.ESP send them, give the spooler one job at release/1.
INFERENCE: the papers have users print to a `virtual_printer`, and no held
program names that class. set_font/2, set_left_margin/2 and
set_line_pitch/2 are kept, not acted on: their units are unknown.

## Remote print

IPSJ 114017 p2. kappa2 shows the call: `:get(#laser_printer, P,
[dest("mjpsi307")])`. The job becomes a net print file with an entry in the
net print management file; the send process opens a circuit; the receive
process at the other end files it in that PSI's spool directory. A job for a
PSI that is not up waits, also over a shut down.

There is no other PSI here. `:set_node(#net_print, "mjpsi307", up)` (OURS)
says one is up; its receive process then runs in this machine and its disk is
`>sys>net>mjpsi307`.

## Not built

kappa2's `hard_copy/9` of a saved bitmap; `format_printer`; a hardcopy of a
window that is not shown; the spooler as a low-priority process of its own
(in Direct mode a job is printed when it comes).

## Shared files touched

`standin/coordinator.esp` (the item and one clause), `standin/
standard_io_window.esp` (hardcopy/1, /2, /5), `standin/virtual_printer.esp`
(create/4), `psi/spooler.py` (a form feed kept as one code),
`psi/tools_simpos.py` (one install call), `psi/test_espc.py` (the
manipulator menu's pins, EXIT one row lower).
