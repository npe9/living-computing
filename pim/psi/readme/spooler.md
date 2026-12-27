# The printer system: spooler, printer, pages (REC-S18)

A program prints; the job is spooled to the disk and survives a shut down;
the spooler's process prints it page by page while the user works; each page
comes out as a PNG on the host. The print commands of EUODHILOS, Kappa-II,
KWIC and COGITO (sum) all print through it (2026-12-27).

**No SIMPOS printer code is held.** The 298 held archives were searched by
content for the class definitions of `printer`, `laser_printer`,
`format_printer`, `virtual_printer`, `printer_spooler`, `as_spooler` and
`spooler_manipulator`: only callers, and the held `login.com`'s menu item.
So every class here is a stand-in. The IPSJ papers themselves (114017,
36239) are not in git; the notes in `docs/simpos/subsystems/notes/ipsj.md`
are what was used.

| piece | file | basis |
|---|---|---|
| what programs print to | `standin/printer.esp`, `laser_printer.esp`, `format_printer.esp` | selectors USAGE (held callers), bodies OURS |
| a job being written | `standin/virtual_printer.esp` | RECONSTRUCTED-FROM-MANUAL (114017 p1) |
| the spooler, a process | `standin/as_spooler.esp`, `printer_spooler.esp`; models `psi/spooler.py` (`LABELS`) | RECONSTRUCTED-FROM-MANUAL; bodies OURS |
| its window | `standin/spooler_manipulator.esp` ([`simpos_tools.md`](simpos_tools.md) §1a) | SCREENSHOT (36239 p7) |
| remote print | `standin/net_print*.esp` | RECONSTRUCTED-FROM-MANUAL (114017 p2) |
| the dots of a window, the net print files | `psi/printing.py` (`LABELS`) | OURS |
| the paper | `psi/printer_page.py` | OURS, its measures DERIVED (below) |

## The spooler

- On `close/1` a `virtual_printer` writes its spool file and an entry in
  `>sys>spool>management.file` (114017 p1). Both are on the disk alone, so a
  job outlives a shut down; one cut off within a job is printed again from
  its first page.
- The spooler is a process of its own. SIMPOS runs it at low priority; the
  dispatcher here has no priorities, so **the printer finishes a page only at
  a quiet moment**, when every other process waits (`fep_bridge.py`'s idle
  hook). In a live session that is about 4 s a page (OURS).
- **Spool and Direct.** In Spool mode queued jobs print in the background.
  Until 2026-12-27 they waited for Direct; `overview-e.tex:1432-1435` says
  only that output goes to a disk first "when the spooler is used". Direct
  prints a new job at once, with no spool file; jobs already queued still
  come out.
- Cancel takes off the job being printed; the pages already out stay out.
  The job being printed stays first when jobs are reordered (INFERENCE).
- What is printed is the file `>sys>printer>NAME`, a version a copy (OURS).

## The page

Set `SIMPOS_PRINTER=DIR` and each page is written to `DIR/NAME.VERSION.pN.png`.
`python3 -I psi/printer_page.py FILE --png DIR` draws a printed file kept on a
host disk (`simpos_disk.md`).

- **Paper: 13.5 x 11 inches, 66 lines at 1/6 inch.** DERIVED: KWIC's held
  `outPrinter` counts 66 lines and 135 columns of font `an` or 90 of `kanji`
  (`outDev.esp:223-234`), one width if they are 1/10 and 3/20 inch. That the
  lines are 1/6 inch is INFERENCE.
- **Line pitch**: 150 is 1/6 inch and 300 double (INFERENCE: COGITO prints at
  300 and puts 150 back, `you_edit.v32:1390-1405`).
- **Left margin**: columns of 1/10 inch (INFERENCE: COGITO's 60 then puts its
  47-character lines on the right half of the sheet). In mm they would be on
  the left. Open decision 1.
- 120 dots an inch, so a dot of the screen is a dot of the page (OURS).
- The printer's fonts are not held; the fonts of `fonts/README.md` are used.
  A code none of them holds is refused, never drawn as a box.
- A picture (HARDCOPY) is a page of its own. The settings, underlines and
  pictures are coded in the job by escapes (OURS, head of `printer_page.py`).

## What the held programs print

| program | the manual's steps | what comes out |
|---|---|---|
| EUODHILOS | `print` in SYNTAX's menu; `print` in the file listing | a picture of current_buffer and of saved_syntax, twice as large; the file with date, name and page number |
| Kappa-II | REPORTING, PRINT, then the format window (`format_printer`) | the report's 20 lines |
| COGITO | MAN.j 2 (2): 印刷 in the editor, 切り替え, 印刷 | the text, what is over the borderline underlined; then the extract |
| KWIC | `kwod.tex`: middle button in the output window, ウインドウ以外へ出力する, プリンタ出力 | the keyword and all 837 cases, matched words underlined: 53 pages |

No printed sheet of any of them is held, so the content is checked against
the programs' own data and the look is OURS (RUNS-NO-ORACLE).
Kappa-II's other print command, HARDCOPY of a table sheet, is not reached:
the session stops earlier (`kappa2.md`, "Where it stops"). `hard_copy/9`,
which it would send, is stood in and tested by itself.

What each needed beside the printer is on its own page: `euod.md`,
`kappa2.md`, `sum.md`, `kwic_esp.md`.

## HARDCOPY

TM-125 PDF p8 9) "take the window's hardcopy": an item of the middle button's
window manipulator. The window is read whole: windows over it are lifted
first and laid back after. Programs send `:hardcopy(W)`, `:hardcopy(W,
laser_printer)` (euod `DEF/def.esp:910`) or `:hardcopy(W,X,Y,Wd,Ht)`
(cbcdss). A window not shown is drawn off screen for it.

## Remote print, and the hook for PSI-NET

IPSJ 114017 p2. `:get(#laser_printer, P, [dest("mjpsi307")])` (kappa2) makes
a net print file with an entry in the net print management file; the send
process opens a circuit; the receive process at the other end files it in
that PSI's spool directory. A job for a PSI that is not up waits, also over a
shut down.

There is no other PSI here. `:set_node(#net_print, "mjpsi307", up)` (OURS)
says one is up; its receive process then runs in this machine, its disk being
`>sys>net>mjpsi307`. **When LIA-net carries PSI-NET, two places change**:
`circuit/3` in `net_print_send.esp` (what it connects to) and `set_node/3`
(who says a node is up). The files, the queue and the block protocol stay.

## Not drawn, not built

- `with_two_labels`: the bottom label is kept, not drawn. `with_cwi`: shades
  (amikake), markers and half-size characters are not drawn.
- `expand/9` of a shown window refuses; EUODHILOS prints one not shown.

## Tests

| file | checks |
|---|---|
| `test_printer.py` (14) | the page, `format_printer`, `hard_copy/9`, a job cut off, the PNGs, the live window |
| `test_spooler.py` | the queue, the process, the manipulator |
| `test_printing.py` | HARDCOPY, `printer`, remote print |
| `test_euod.py` Print, `test_kappa2.py` test_report_printed, `test_sum.py` test_edit_printed, `test_kwic_esp.py` test_print (5.5 min) | the four programs |

Injections: `tools/injections/{printer,spooler,printing}.json` (19, 18, 11), and
1 to 3 each in `euod`, `kappa2`, `sum` and `kwic_esp` (7): all 55 caught, each by
just the tests its `expect` names (OBSERVED 2026-12-27).

## Screens

`docs/simpos/screens/printer_*.png`; `simpos_spooler_1..4` are the
manipulator and HARDCOPY's menu.

| file | what |
|---|---|
| printer_1_kappa2_format.png | the format window `format_printer` opens, over REPORTING |
| printer_2_kappa2_report.png | the report on paper |
| printer_3_euod_syntax.png | EUODHILOS: saved_syntax, twice as large |
| printer_4_euod_listing.png | EUODHILOS: the held file listing |
| printer_5_sum_extract.png | COGITO: the extract (left margin 60, double pitch); the editor printing it is `sum_8_edit_print.png` |
| printer_6_kwic_output_menu.png | KWIC: the output window and its middle-button menu |
| printer_7_kwic_output_to.png | KWIC: 出力先指定 |
| printer_8_kwic_page_1.png | KWIC: page 1 of 53 |

## Decisions (recommendation first)

**Owner, 2026-12-27: "do recommended"**, for all four. 1 to 3 are as built.
4 is decided and not made yet; it also answers Kappa-II's question
(`kappa2.md` 2): `write_line/2` ends its line.

1. **The left margin's unit.** Keep 1/10 inch columns until a printed sheet
   or manual page says otherwise; the rival is mm. One constant
   (`printer_page.COLUMN`).
2. **Spool prints in the background.** Keep it. The other reading, jobs wait
   until Direct is chosen, was the first one here and has no text behind it.
3. **The pace of a page.** Keep one a quiet moment (about 4 s live). No
   printer speed is printed anywhere held.
4. **`write_line/2` ends its line** in the shared stand-in, and
   `get_inside_size/3` answers cells, not dots, on text windows: EUODHILOS
   and KWIC both need these, and COGITO and Kappa-II the first. They are
   still per-program models here. Recommend making both shared, in a change
   of its own that re-runs every app.
