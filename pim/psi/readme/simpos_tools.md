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
  `parent`, `refresh`, `make`.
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

`copy to fdd`, `pattern search` and `to whiteboard` answer `<item>: not
stood in.` (OURS): there is no floppy, search dialogue or whiteboard.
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

## 2. The Librarian: Execute, Save, Load, Classes, Info

`librarian.esp` answered Catalogue, Compile and Print before
(`readme/librarian_program.md`). One added clause passes Execute, Load,
Save, Classes and Info to `librarian_commands.esp`; Check, Uncompile,
Delete and Predicates still answer `<Cmd>: not stood in.`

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
7. The spooler manipulator (IPSJ 36239 p7 screen, IPSJ 114017): not built
   (time). `spooler` stays a refused system-menu item.
