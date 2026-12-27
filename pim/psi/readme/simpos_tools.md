# SIMPOS tools: the file manipulator and the Librarian's user side (2026-12-10)

Two of SIMPOS's own programs, rebuilt as stand-ins (SCAFFOLDING, NOT
SIMPOS: neither program is held, as source or binary) so that a user of
our SIMPOS can browse files and catalogue, save and load a package the
way the manuals show. Both start from the system menu. The test is
`psi/test_simpos_files.py` (12 tests, about 4 s); the drives are
`psi/simpos_tools.py`:

    python3 -I psi/simpos_tools.py files [--png DIR]
    python3 -I psi/simpos_tools.py librarian [--png DIR]

| piece | file |
|---|---|
| the file manipulator program | `standin/file_manipulator.esp` |
| its `type` (a Pmacs window on the file) | `standin/file_type.esp` |
| the Librarian's Execute, Load, Save, Classes, Info | `standin/librarian_commands.esp` (hooked by one clause in `standin/librarian.esp`) |
| the held library_utility's output during them | `standin/librarian_transcript.esp` |
| the class descriptor the held save/load ask for | `standin/class_descriptor.esp` |
| the Python models (every one labelled in `LABELS`; install refuses a model without one) | `psi/tools_simpos.py`, installed from the end of `apps_simpos.install()` |
| the printed screens, legible text only | `docs/simpos/printed/listings/file_manipulator_screens.txt` |
| injections (13, all caught as documented) | `tools/injections/simpos_tools.json` |

## 1. The file manipulator

Sources, all read on the page:
- TM-134 PDF p71, Fig. 6-4 (SIMPOS 1.00), SCREENSHOT: the window
  `file_manipulator_1`, a name ending `.1`, a command column `abort`,
  `parent`, `refresh`, `make`. (Since 2026-12-15 a fifth, `purge`,
  follows them: TM-401 PDF p11 (7), RECONSTRUCTED-FROM-MANUAL;
  [`simpos_disk.md`](simpos_disk.md).)
- IPSJ 36239 p7 (SIMPOS 2.50, 08-Sep-86), SCREENSHOT: the path line
  `>sys>user>...` above the listing; one file a line, `NAME.TYPE.VERSION`,
  capitals first (character-code order); a pop-up titled with the file's
  name, with the eleven items `delete`, `rename`, `copy`, `copy to fdd`,
  `append`, `describe`, `type`, `dump`, `word count`, `pattern search`,
  `to whiteboard`.
- IPSJ 114016 (4D-11), PRINTED table, TRANSLATION: what delete, copy,
  rename, describe (creation date, creator), type (to a window or a
  printer), dump (hexadecimal) and append (merge) do. TM-229 p8 and
  TM-112 p16 (PROSE): list, copy, delete, pattern search, word count;
  call it from the system menu, then list the directory.
- The held kappa2 file manipulator (IFS No.12, `kappa2/utility/fmp/
  KFILMP.ESP`, read in memory): its dialogue words, taken by ANALOGY
  (INFERENCE): `<name> Rename to > `, `Renamed !`, `Delete: <name> ?
  (yes/no) > `, `Deleted !`, `Success !`, `Fail !!`, and the describe
  lines `Size     : `, `Creation : `, `Owner    : `.

What it does now (the drive, `simpos_files_<n>_<step>.png` in
`docs/simpos/screens/`):

| n | step | what the screen shows |
|---|---|---|
| 1 | open | system menu `file` -> `file_manipulator_1`: the path `>sys>user>pmpsi`, `NOTES.TXT.1`, `boot.init.1`, `chal>`, ..., the command column; the message pane under it |
| 2 | chal | a click on `chal>` lists CHAL's 16 files |
| 3 | popup | a click on `meeting.cal.1`: the pop-up titled `meeting.cal.1`, the eleven printed items |
| 4-5 | describe, word count | `Size     : 1794 bytes`, `Creation : 20-May-93 00:00:00`, `Owner    : pmpsi`; `Lines : 28  Words : 46  Characters : 897` |
| 6-8 | copy, rename, delete | `Copy to > meet2.cal`, `Success !`; `Rename to > meet3.cal`, `Renamed !`; `Delete: meet3.cal.1 ? (yes/no) > yes`, `Deleted !`; the listing redrawn after each |
| 9 | dump | eight lines `0000: 2173 ...` (the first 64 codes; `%` is 0x2173 in the file's codes) |
| 10 | parent | back to the home directory |
| 11 | type | `NOTES.TXT.1` (ours, not a held file) in a Pmacs window titled with its full name, `Read: ...` in its echo line; Pmacs's command loop runs in it (editing there is not driven by this test) |
| 12 | make | `Directory Name > work`, `Made !`, `work>` listed |
| 13 | abort | the manipulator's two windows taken away; the Pmacs window stays (its own process) |

`copy to fdd` answers `copy to fdd: not stood in.` (OURS): there is no
floppy. `pattern search` (2026-12-26) asks `<name> Pattern > ` and writes
each line holding the string, `<number> : <line>`, then `Found : <n>`; `*`
stands for any characters (INFERENCE). `to whiteboard`
(2026-12-14) writes the file's full pathname to the SIMPOS whiteboard and
answers `Written to the whiteboard` (the object INFERENCE; shell.md §2.5).
`refresh` lists the directory again. A destination may be a name in the
same directory or a full path.

Labels (each piece also labelled in the file's head):
- RECONSTRUCTED-FROM-MANUAL: the title, path line, row form and order,
  the four commands, the eleven pop-up items in order, what each
  operation does.
- INFERENCE: directories shown `NAME>` and opened by a click; `parent`,
  `refresh`, `abort`, `make` behaviour; the dialogue words (kappa's);
  type as a Pmacs window ("to a window", IPSJ 114016; the held cil Pmacs
  visits a file chosen in a listing, ds_edt.esp:915).
- OURS: one two-column menu (TM-134 shows the commands in a pane of their
  own), the message pane and its place, the word count and dump forms,
  `Directory Name > `, `Made !`.
- ASSUMPTION, the era mix: the window and command column are 1.00's
  (TM-134), the listing and pop-up 2.50's (IPSJ 36239); no held screen
  shows both.

Not built: the `top menu` pop-up seen in `file_manipulator_2` in the
simpos.wmv video (`listing`, `world`, `mount volume`, ..., `MT utility`,
`ipl maintenance`; `docs/simpos/subsystems/notes/video.md` §5): what opens
it is not shown, and the volume operations have nothing to act on here.

## 1a. The spooler manipulator and the printer's spooler (2026-12-26)

The system menu's `spooler` opens the window `spooler manipulator` (IPSJ
36239 p7, SCREENSHOT): a `Command` column with Direct, Spool, Test,
Manipulate, Cancel and EXIT, and a `Listing` column with a job a line,
`0 : psi::one.txt.1`. All of it works by mouse (IPSJ 114017 p2).

| piece | file |
|---|---|
| the manipulator | `standin/spooler_manipulator.esp` |
| what a user prints to | `standin/virtual_printer.esp` (IPSJ 114017 p1: a spool file, sent to the spooler on close) |
| the spooler | `standin/printer_spooler.esp`, `as_spooler.esp`; models `psi/spooler.py`, each in `LABELS` |
| test (11, with pattern search) and screens (`--png DIR`) | `psi/test_spooler.py`, `simpos_spooler_<n>_*.png` |
| injections (12, all caught) | `tools/injections/spooler.json` |

| command | what it does | grade |
|---|---|---|
| Direct, Spool | switch the mode, `*` before the one in force. In spool mode the jobs wait; Direct prints them in order, and then each job as it comes | the two modes RECONSTRUCTED-FROM-MANUAL; that spooled jobs wait for Direct OURS (no printer is attached) |
| Test | a test page printed at once | RECONSTRUCTED-FROM-MANUAL; the page OURS |
| Cancel | the first job, the one being printed, taken off | RECONSTRUCTED-FROM-MANUAL |
| Manipulate, or a click on a job | delete, output parameters (copies, left margin), print first / earlier / later | the operations RECONSTRUCTED-FROM-MANUAL (114017 p2 (4)); which parameters INFERENCE |

The jobs are kept on the disk alone, in `>sys>spool>management.file` and a
spool file each, so they outlive a shut down (114017 p1). What is printed
goes to `>sys>printer>NAME`, a version a copy (OURS). The Librarian's Print
and Pmacs's `M-x print_buffer` spool a job. Remote printing to
another PSI (114017 p2), HARDCOPY and the class `printer`: since
2026-12-27, [`spooler.md`](spooler.md). Not built: the MT utility.

## 1b. The process tools and the whiteboard item (2026-12-27)

A typed login's system menu now has TM-181 p3's `user process list` and
`whiteboard`, in its order, and SIMPOS 7's `process manipulator`
(`tools/simpos.sh --login`; the live view's other starts log in by
themselves and have no system items). No picture
of any of the three windows is held: TM-181 prints the item names only. The
windows are drawn like the spooler manipulator's (OURS).

| piece | file |
|---|---|
| what the two process tools share | `standin/as_process_manipulator.esp` |
| the items | `standin/user_process_list.esp`, `process_manipulator.esp`, `whiteboard_window.esp`; `coordinator.esp` system_items/1 |
| test (9) and screens (`--png DIR`) | `psi/test_procman.py`, `simpos_process_tools_<n>_*.png` |
| injections (10, all caught) | `tools/injections/procman.json` |

| what | grade |
|---|---|
| the item names; each process started, terminated, suspended and resumed by the mouse alone; only one each of these tools | PRINTED, TM-181 p3 4(3) |
| `parent` shows every process; the process numbers; a process under the one that started it; a system process cannot be terminated | HELD, fuzclust README section 5 (7.1) |
| a suspended process keeps what is typed to it and reads it after `resume` | PRINTED, TM-100 Fig. 3.1 (suspend/2 and resume/2 by a reason), run as printed |
| the list shows the processes started from the system menu; the manipulator starts at its own process | INFERENCE |
| the whiteboard window shows the coordinator's whiteboard | INFERENCE from the name |
| the states' words, the pop-up, `redisplay`, `clear`, the class names | OURS |

`terminate` does what the system menu's `kill` does: the process ends and
its windows go. A process it started stays, as the README has them ended one
by one. Not built: window manipulator, network, kanakan initiate and login as
menu items (the window manipulator itself opens by the middle button).

## 2. The Librarian: Execute, Save, Load, Classes, Info

`librarian.esp` answered Catalogue, Compile and Print before
(`readme/librarian_program.md`). One added clause passes Execute, Load,
Save, Classes and Info to `librarian_commands.esp`; since 2026-12-13 also
Check, Uncompile, Delete and Predicates (section 2a), so no command of
the twelve answers `<Cmd>: not stood in.` any more.

The drive (`simpos_librarian_<n>_<step>.png`) catalogues, saves and loads
the held CHAL package (IFS No.15, its files placed in `me:chal>`, read in
memory) through the UI, with the held SIMPOS 6.1 library_utility
(cil `ds_bep.esp`, HELD COPY, package `spec_ds`) doing the work:

| n | step | dialogue |
|---|---|---|
| 1 | open | system menu `librarian` |
| 2 | execute | `Command>` then `[make_package(chal,simpos),use_package(chal),fxd("me:chal>cont_inc.esp")].`: the held command/2 runs the list, its catalogue prints `Catalogging ">sys>user>pmpsi>chal>cont_inc.esp.1"...` and the 19 class names; all 19 get objects |
| 3 | save | `Input Class Name.`, `@ chal##cal_start`, `Saving chal##cal_start...`, ` end.`: the template is written to `>sys>library>chal>template>cal_start.template` (librarian.md §3.8) |
| 4 | load | the same question, `Loading chal##cal_start...`: the held load/2 reads that template file back and makes the class again |
| 5 | classes | `Package: chal` and its classes, one a line |
| 6 | info | `Package: <name> (<n> classes)` for each package beside simpos and spec_ds |

Labels: Execute's `Command>` and the command file (`fxd`/`fdd`/`command`
of a `.com` file) RECONSTRUCTED-FROM-MANUAL (librarian.md §5.1); the
question `Input Class Name.` and `@ ` PRINTED (TM-134 p71); the lines
the held code writes HELD COPY; the class descriptor, template file,
abolish and make_class_template models INTERPOLATED (selectors and call
sites held, bodies OURS); Classes and Info output forms OURS ("list
packages" is mapped to Info).

## 2a. Check, Uncompile, Delete, Predicates (2026-12-13)

The drive goes on after Info (`simpos_librarian_7_compile.png` ...
`_14_classes.png`):

| n | step | dialogue |
|---|---|---|
| 7 | compile | `Compiling chal##cal_start ...`, `Compiled chal##cal_start.` (librarian.esp's Compile) |
| 8 | check | `chal##cal_start`, `source   present`, `template present`, `   interpretive`, `  file   present`, `object   present`, `   compiled` |
| 9 | uncompile | `Uncompiling chal##cal_start ...`, `Uncompiled chal##cal_start.` |
| 10 | check | the same rows, the object's line now `   interpretive` |
| 11 | predicates | `PREDICATE`, `class:`, `   goal/1`, `instance:`, `   goal/1`, `local:` |
| 12 | delete | `@ chal##solver_menu`, `Deleting chal##solver_menu...`, ` end.` |
| 13 | check | `Class chal##solver_menu not catalogued.` |
| 14 | classes | `Package: chal`, the 18 classes left |

| command | what does the work | label |
|---|---|---|
| Check | the held library_utility's check/3, answered by its unheld nature librarian_version (`tools_simpos.py` version_check: four rows `present`/`none`); the two code lines from the library's compiled/2 | rows and lines SCREENSHOT TM-181 p4 (librarian.md §5.5); check/3 INTERPOLATED (USAGE papyrus library.esp.1:84-104); owner nature INFERENCE; `present` where TM-181 prints a date OURS (no clock date is kept); `Class <c> not catalogued.` INFERENCE (the held save's words) |
| Uncompile | the held library_utility's uncompile/2 (an empty stub in the copy, ds_bep.esp:3359, sent as held), then the library's uncompile/2 (the entry's `compiled` mark cleared) | INTERPOLATED (TM-181 p4 PROSE: Compile/Uncompile switch interpretive and compiled code); body OURS: kl0 runs every class compiled, so only Check shows the change |
| Delete | the command list `[delete(Id)]` through the held command/2 (its check_command/4, ds_bep.esp:3397), so the held code calls delete/2, which lives in the unheld nature librarian_delete: `standin/librarian_delete.esp` writes `Deleting <id>...`, sends the library abolish/2 (the held copy's own way to take a class out) and forget/2, then ` end.` | delete/2 INTERPOLATED (USAGE kwic dbDM.esp:1132); its words INFERENCE (as save's); forget/2 INFERENCE (the 5.0 Delete submenu's `Forget`, IPSJ 118681 Fig.2) |
| Predicates | the library's get_predicates_with_information/4 for `c`, `i`, `l` | `PREDICATE` heading SCREENSHOT IPSJ 36239 p5 (there a Utility output; INFERENCE); the selector USAGE examds astret.esp:34-44; `c`/`i` INFERENCE; the `name/arity` lines OURS |

The questions are Compile's (`Input Class Name.`, `@ `), as for Save and
Load (INFERENCE). Tests: `test_simpos_files.py` Librarian
test_check_screen, test_uncompile_makes_interpretive, test_predicates,
test_delete; six injections, all caught (its header).

## 2b. The 5.0 menus, packages and environments (2026-12-26)

When `me:librarian.init` exists, the system menu's `librarian` starts the
Librarian in its SIMPOS 5.0 form: the command menu is read from that file
(IPSJ 118681 Fig. 2, PRINTED: `menu_list := [(Label, Command), (Label,
Name, [Item, ...]), ...]`), and the title is Fig. 1's `librarian <n> (
default: <package> )`. Without the file the 1.5x pane of section 2 runs,
unchanged. A ready file, Fig. 2's text completed from Fig. 1, is
`psi/tutorial/librarian.init`. The file's name and place are OURS (the
paper gives none).

| piece | file |
|---|---|
| the menus, questions, pop-ups | `standin/librarian_menus.esp` |
| package and environment methods of the library_utility | `standin/librarian_package.esp` |
| Abolish, Forget, Delete resource | `standin/librarian_delete.esp` |
| the models, each in `LABELS` | `psi/librarian50.py` |
| test (15) and screens (`--png DIR`) | `psi/test_librarian_menus.py`, `simpos_librarian50_<n>_*.png` |
| injections (16, all caught) | `tools/injections/librarian_menus.json` |

| command | what it does | grade |
|---|---|---|
| Set up; Save state; Check menu item | read the file again; write a new version of it with the default package; list the items and their commands | names PRINTED Fig. 2; meanings INFERENCE |
| Check, Catalogue, Save, Load, Execute | `Class Name>` / `File Name>` (SCREENSHOT IPSJ 36239 p5), then the held library_utility. Names may be a comma list, files may have `*` (PROSE euod INSTALL:43-50), and `.esp` is added | RECONSTRUCTED-FROM-MANUAL |
| an empty `Class Name>` | the pop-up `CLASS NAME`: DO IT, EXIT, ALL BUT SELECTED, FROM WHITE BOARD, the package's classes, `x` before those chosen | items SCREENSHOT IPSJ 36239 p5; that an empty answer opens it INFERENCE |
| Delete, Abolish, Forget, Delete resource | both halves; the object only; the catalogue entry only; the template files | names PRINTED Fig. 2; meanings INFERENCE |
| Package: Set default package, Define package, Define environment, Delete package, Delete environment, Retrieve | the items of Fig. 1 | names SCREENSHOT; dialogues OURS |
| Other command: Load package template | `Directory Name>`, then a pop-up with LOAD ALL (PROSE utter INSTALL:40-58). A package that exists gives TM-785 p3's error window and `Really?` ERASE / STOP | RECONSTRUCTED-FROM-MANUAL |
| Other command: Load one package, Save package template, Save environment, Define public class | PROSE papyrus INSTALL:39-41, cal-esp INSTALL:32-33; cgscmp.com:3-5 | places INFERENCE |
| Utility, ESP tool | no page shows them open: here the 1.5x commands the 5.0 top menu lacks, Save changed classes, and the inheritance and reference relations of IPSJ 118681 §2 | INFERENCE |

A command file run by Execute now does what gog-esp's `cgscmp.com` asks:
make_environment, save_environment, make_package, save_package,
use_package, fxds and save_all_classes (they were ignored in silence, as
the held command/2 ignores an unknown item). The `.ptf` and `.env` files
written are OURS text forms, not SIMPOS's compiled ones, so a held `.ptf`
is not read by them.

A class name with no package is now looked up in the default package
first when several packages hold it (librarian.md §1.4, rule 1), and then
among the public classes of the packages the environment inherits (rule
2). Before, two classes of one name were refused.

FINDING (kl0 semantics, not changed here): the held save/2, given several
classes, saves the later ones again and again. It is a failure-driven loop
(ds_bep.esp:2072-2081) over display_response_time/6, which both
library_utility (:3341-3345) and its nature librarian_read_term (:2485)
define, each `:- !`. On kl0 the two primaries are alternatives, and the
first one's cut does not drop the second. DECIDED 2026-12-26, the manuals
checked: that is right. TM-388 PDF p55 combines whole predicates, `(p1;p2;
p3;fail)`, so a cut in p1 is its own; and with a wider cut the held CSP
loses its `start(0)`. How SIMPOS's own save/2 avoided the repeats is not
known; the stand-ins go on sending one class a call. What was wrong
is the cut of an after-demon: it drops the primaries' alternatives (TM-388
PDF p55 (2); ESPtex program-e.tex Example 4), and kl0 does so now
(METHOD_CUT, `test_kl0.py` MethodCut).

## 3. Shared files touched

- `psi/apps_simpos.py`: two lines at the end of `install()` import
  `tools_simpos` (kl0.py is not edited).
- `psi/standin/librarian.esp`: one clause before the catch-all.
- `psi/esp_reader.py`: `operator_preamble`: a catalogued class's text
  gets the file's `add_operator` terms in front, so a class written with
  its file's own operators parses (CHAL's bool, alg, long). OURS.
- `psi/tools_simpos.py` wraps one existing model, the library's
  `check_info/3`: for `template_file` it succeeds when Save wrote one;
  otherwise kl0's answer is unchanged. The wrapper goes into one
  machine's own copy of the model table, when Save first writes a
  template file on that machine (`templates_seen`). kl0's shared table,
  and so the stand-in audit's row for kl0's check_info, are unchanged.
- `run_tests.sh`: the test added after test_chal.

## 4. Open decisions (recommendation first)

1. The era mix (1.00 window + 2.50 pop-up): keep it; label it, as now.
2. type as Pmacs: keep (the held cil Pmacs's find_file is the nearest
   held path).
3. The Classes/Info forms: keep OURS forms until a held screen of them
   turns up.
4. The check_info wrapper: keep it in tools_simpos.py; fold it into the
   Librarian model when PAPYRUS's changes there land.
5. The operator preamble: keep; it is what a file's own add_operator
   terms mean for its classes.
6. CHAL through the Librarian (Execute) vs INSTALL's `catalogue_and_save`
   through Pmacs: the Execute route is what the drive shows; INSTALL's
   route stays the Python loader's (`psi/chal.py`).
7. The spooler manipulator: built 2026-12-26 (section 1a). `pattern
   editor` starts the font editor, taken as the same program under its
   later name (owner decision 2026-12-26, INFERENCE;
   `standin/pattern_editor.esp`), so no item of the held login.com's first
   column is refused any more.
8. The Librarian's era: the 5.0 menu runs only with `me:librarian.init`
   (section 2b). Decided 2026-12-26: the 1.5x pane stays the default,
   which the tutorial follows.
