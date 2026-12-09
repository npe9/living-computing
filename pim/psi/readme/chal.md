# CHAL: the first SIMPOS-only application (2026-12-08)

CHAL (IFS No.15, `kbms-clp/simpos/chal.tar.Z`, ICOT 1992) is a
hierarchical constraint logic programming language written in ESP for
SIMPOS alone (`docs/apps_plan.md` §4 item 2). It is a language
processor: a `.cal` program is translated into an ESP class at run time,
catalogued by the Librarian and its goals run by refute/3. Code:
`psi/chal.py` (compile, run), `psi/apps_simpos.py` (the SIMPOS methods
the §4 applications need, as kl0 models), stand-ins in `psi/standin/`;
test `psi/test_chal.py`. The archive is read in memory only.

Labels as in `tools/agent_rules.md`: HELD-SOURCE, PRINTED,
RECONSTRUCTED-FROM-MANUAL, KNOWN-PLAINTEXT, INFERENCE, INTERPOLATED, OURS.

## The route

- INSTALL (2): the fourteen files `cont_inc.esp` includes, compiled
  unedited by espc into the package `chal`: 19 classes, 0 dropped, 0
  refused (171 refused and 7 dropped before this milestone).
- INSTALL (3): `{"CHAL",chal##cal_sgtart}` in login.com; `cal_sgtart` is
  taken as a slip for `cal_start` (no such class is held; INFERENCE).
  The item goes at the end of the menu's second column (OURS place).
- meeting.cal (held) is placed in `me:` (OURS, `psi/tutorial.py place`).
- The session: the system menu, the CHAL item, a click in CHAL's window,
  then the README's four inputs typed with RETURN. CHAL's window is a
  `pmacs_window`; `do/2` reads each input with `gett/4`, translates a
  file list into a `standard_io_buffer`, and has the held Librarian copy
  (cil `ds_bep.esp` package `spec_ds`, HELD-SOURCE) catalogue it, so
  `meeting` is compiled by espc and loaded into the running machine.
- About 7 s on kl0; `halt.` ends CHAL's process.

## The comparison with the README's session

The answers match (RUNS-MATCHES): for `meeting:meeting1.` and
`meeting:meeting2.`, each solution after the soft constraints is the
README's 12 equations as a set. The hard-constraint answers are the
README's equations, with these differences (pinned in
`test_chal.py Session`):

1. **Order and representatives.** The lines come in another order, and
   where two variables are equal the other one is written: ours
   `p(tue) = c(tue) .`, `c(wed)*c(tue) = 1++c(tue)++c(wed) .`; the
   README `c(tue) = p(tue) .`, `p(wed)*p(tue) = 1++p(tue)++p(wed) .`.
   SIMPOS orders atoms by their numbers (PRINTED, program-e.tex
   :7155-7179), which are not modelled; kl0 orders them by name (OURS).
2. **The time.** `0msec` against `1011msec`: the stand-in time class has
   no clock (stop_watch is RECONSTRUCTED-FROM-MANUAL, program-e.tex
   :10018-10045).
3. **The file name.** `">sys>user>pmpsi>meeting.cal" is generated.`
   against `"meeting.cal" is generated.`: `get_fullpath_name` gives the
   current directory's full name here (directory current_directory/3,
   INFERENCE).
4. **The layout.** The input is on the line after `?- ` here, on the
   same line in the README; and one blank line fewer before ` yes`. The
   README suggests the window's putl/2 starts a new line before its
   text rather than after it (KNOWN-PLAINTEXT); not changed, since the
   stand-in's putl/2 serves other pinned runs.

## What the run needed

**espc / esplex** (`psi/test_chal.py Units`, `psi/test_espc.py`):
NUL as layout; `(,)` read as the atom; an operator as a functor;
``` ``(...) ``` as a functor; local `=..`; `stack_to_heap_vector/2` and
`heap_to_stack_vector/2` (blt 3e / 3f, KNOWN-PLAINTEXT from the held
tour##tt_renew_pool); `list_to_vector/3` (blt 6f); `=:=` as identical
(blt 64, PRINTED program-e.tex:7163); `unify/2` as `=`; `mod`/`div`
(blt 44); a singleton variable as a built-in input; `Class:m(#Class,...)`
as a send (PRINTED program-e.tex:1489-1504).

**The reader** (`psi/esp_reader.py`): an operator pool starts with the
ESP manual's system operators (CHAL never adds `:-`, `public`, `/`, `=`,
`->`, which meeting.cal uses); an operator atom before `, ) | ] }` is an
atom.

**The writer** (`psi/simpos_files.py unparse`): operators written as
operators, a variable met twice named; a window's putt/2 uses its pool's
operators too (`1++c(tue)`, KNOWN-PLAINTEXT from the README).

**kl0** (`psi/kl0.py`): melt (blt 3f) makes stack vectors (KNOWN-PLAINTEXT
+ INFERENCE; without it CHAL's own `=..` failed on the stored soft
constraints and nothing was solved); `less_than` and friends compare
structures by the ESP collating sequence (PRINTED program-e.tex
:7155-7179; atoms by name OURS).

**Classes and methods** (labels counted per method):
- RECONSTRUCTED-FROM-MANUAL: stop_watch reset/start/stop/show (4).
- HELD-SOURCE: library_utility catalogue/3 hands over to the held copy (1).
- INTERPOLATED: pmacs_window putb/3, putt/2, putf/3, putc/2,
  get/set_parsing_operator/2, clear_buffer/1; standard_io_buffer putf/3,
  putc/2, end_of_input/1; library make_class_object/2 (11).
- INFERENCE: temporary_single_scrolling_menu (class), standard_input_file
  gett/3, standard_io_buffer putl/1, directory current_directory/3 (4).
- OURS: with_click_information (an empty mixin), pmacs_window
  term_of_line/6 and term_text/4, standard_io_buffer text_string/2 (4).

## Not reached

`interpreter` and `standard_menu` (the census's two classes beyond
MENDELS) are not on the README's route: `interpret/2` runs only goals
written as ESP predicates (`{...}`), and the solver and operator menus are
not opened.

## Injections

See `psi/test_chal.py`'s header (pim-inject-run, `tools/injections/chal.json`).

## Screens

The README session on our SIMPOS (`psi/chal.py run --png DIR`, 2026-12-08):
`docs/simpos/screens/chal_1_system_menu.png`, `chal_2_window.png`,
`chal_3_load_meeting_cal.png`, `chal_4_meeting1.png` (solution,
`solutionend`, `0msec`, `yes`), `chal_5_meeting2.png`, `chal_6_halt.png`.
