# Kappa-II: the nested relational database system on SIMPOS (2026-12-26)

Kappa-II (IFS No.12, `kbms-clp/simpos/kappa2.tar.Z`, ICOT 1992, version
V4.2) is a database management system for nested (non-normal-form)
relations, written in ESP for SIMPOS alone (`docs/apps_plan.md` §4, the
last of its list). Code: `psi/kappa2.py` (compile, run, report),
`psi/kappa2_manual.py` (the manual's examples), `psi/kappa2_simpos.py`
(SIMPOS methods as kl0 models), `psi/kappa2_esp/` (stand-in classes loaded
for this application only), `psi/kappa2_example.esp` (Table A); test
`psi/test_kappa2.py`. The archive is read in memory only.

Labels as in `tools/agent_rules.md`: HELD, PRINTED, KNOWN-PLAINTEXT,
RECONSTRUCTED-FROM-MANUAL, INFERENCE, OURS; HELD-COMPILED is a class taken
from the held package `kappa.ptf` instead of our compilation of its source.

**Verdict: RUNS-MATCHES.** The manual's session runs from the login to
TERMINATE, and what the manual prints as results comes out.  Since
2026-12-27 it also runs the rest of section 6, section 9's utilities (but
the cartridge tape's, 9.1.2) and the NF2 table interface.

## The route

    python3 -I psi/kappa2.py run --png DIR      # about 140 s
    python3 -I psi/kappa2.py run --upto STAGE

The manual is `kappa2.doc.ps` in the archive (typeset pages below).

| Stages | Manual | What is done |
|---|---|---|
| `login` | 8.2 | the user `kappa`, a super user, with the held `login.com` |
| `mop` | 3.3 | MANIPULATOR with no volume: the error window `volume_not_found` |
| `volume` .. | 8.4 | VOLUME MANIPULATOR: the logical volume DK0, 20,000 pages |
| `fmp` .. | 8.5, 8.6 | FILE MANIPULATOR: the volume initialized, four files made |
| `dbi` .. | 8.7 | DATABASE INIT: control 200, index 600, record 1,000, temporary 200 pages |
| `running` | 3.4 | MANIPULATOR, RUNNING |
| `mdu` .. | 5.1.3, 5.2 | META DATA: the manual's schema `gene` opened with C-x C-f, ENTRY SCHEMA, GET LIST, GET SCHEMA |
| `table_a_*` | 6.2.1 (b) | the schema of Table A |
| `user_def` | 8.8 | the sample user entered with M-x `entry_user_def` |
| `loading` | 5.4.3 | in the shell, `loading gene { user:gip>data>bct_gene.vl` |
| `unloading` | - | in the shell, `unloading gene`: the records written back |
| `table_a` | 6.2.1 (b), 6.6 | the manual's class `access_kappa` searches Table A |
| `backup` .. | 9.1.1 | BACKUP: Table A saved in `me:Table A.bck` |
| `primitives` | 6.1-6.5 | OURS class `primitive_example`: conditions, `search_data`, la, ld, reset_tap, temporary reading, replace, delete, roll_back |
| `restore` .. | 9.1.1 | BACKUP: Table A, which `primitives` changed, restored |
| `luu` .. | 9 | LOAD/UNLOAD: gene unloaded in `me:gene.luu`, loaded as `gene2` |
| `index` .. | 9 | INDEX MAINTENANCE: an index on `length` of gene |
| `maintained` .. | 6.2.1, 5.3.2 | Table A listed, gene searched by the new index, gene2 written out |
| `checker` .. | 9 | DATABASE CHECKER: `check c al`, `check m gene length`, `check m gene2 name` |
| `nf2` .. | - | NF2 TABLE USER I/F: Table A as a card, NEXT, EXIT |
| `report` .. | 9 | REPORTING, DATABASE, PHYSICAL |
| `shutdown` .. `terminate_ok` | 3.4 | SHUTDOWN, then TERMINATE: the kernel's process ends |

**PRINT in REPORTING** (2026-12-27) asks the format (`format_printer`: font,
left margin, line pitch; its items OURS) and prints the report's 20 lines
through SIMPOS's spooler ([`spooler.md`](spooler.md)). The remote log's and
PCN's sends to `printer` are stood in too; HARDCOPY of a table sheet is behind
the NF2 stop below.

## What matches the manual

1. **Table A (6.2.1 (b)).** The figure gives the results of two searches
   for `Attr21 = Value21-12`. Case 1 (on the attribute) answers the
   matching group alone, Case 2 (on the table) the whole record; ours are
   the figure's, value for value. The class that searches is the manual's
   (6.6, compiled as typeset); the class that enters the records and calls
   it is OURS.
2. **The records of 5.3.2.** Loaded and unloaded, both records come back
   with every value as printed, but `""`, which is `nil`: the held loading
   utility's macro bank says so (`"" => nil`, LDTPR.SHELL:6-12). This is a
   round trip: the manual's records are also the input.
3. **The error window of 3.3**: the summary `volume_not_found` and the
   supplement `[volume_name("DK0")]`.
4. **Section 9's utilities** agree with one another: Table A comes back from
   its backup as it was, gene2's records are those of 5.3.2, and the held
   DATABASE CHECKER finds no fault in the pages our disk, hash and 2-3 tree
   leave.  Its whole check (`check a`, 836 lines, about two minutes, so not
   in the session) printed 255 SUCCESS and no ERROR (OBSERVED 2026-12-27,
   before the index was made).

Kappa-II also checks its input: the manual's sample user asks for 10,000
pages, and on this 2,000-page database the kernel answers
`max_user_area_size_over_than_db_size`, `[db_size(2000)]`. The session
enters 1,000.

## Differences from the manual

- The error window's detail is `simpos_volume_not_found`; the manual
  prints `nil` (another version: HELD source V4.2).
- The menu says `VOLUME INIT` where the manual says `DISK INIT`.
- Case 2's condition needs braces, `Table ::: {Condition}`. The manual's
  line has none (its Case 1 line ends with a `}` too many). Every use in
  the held source has them, and its own error message prints that form.
  As the manual prints it, the search refuses the attribute.
- `unloading` writes `{nil,[..]}` as `nil([..])`, the shared `\q` format's
  form of the same term.
- `la` and `ld` need the value too: V4.2 refuses `la(name)`
  (`wrong_access_type`), which 6.3.2 allows.
- `replace_record` takes a tap on a Case 2 set only; a Case 1 set, with the
  places in the repeating groups, is refused (`tap_type_error`).  6.5.2
  does not say so.
- The checker's guide says `check [a|c|t|m] [al|...]`, but `check a` takes no
  second word: `check a al` is no command (DBCMIN.ESP exec_command/3).
- **A fault in V4.2 itself** (held code only): a table with an index made
  after it, unloaded and loaded, comes back with its indexes under one
  another's names.  UNLOAD writes them in the order of their numbers
  (LUUUNLD1.ESP `unload_index_loop`), LOAD numbers them as they come
  (LUULOAD1.ESP `regist_xrt`), the new table by its schema.  DATABASE
  CHECKER reports it (OBSERVED: gene's `length` index holds `definition`'s
  strings).  So the session unloads before it makes the index.
- Page counts, dates and the clock are the stand-ins' (OURS).

## The compilation

The held CATALOG.COMs, read in order through the held login.com's logical
names, name 649 files: 770 classes. 8 are HELD-COMPILED (11 until
2026-12-29, when the three that use on_backtrack/2 came to compile; below):
five whose source has a slip espc refuses, and three whose `class` line has a comment before
`has`, which the reader misses (kappaPCM_nest, _unnest,
_unnest_nest_converter). One class has two slot values that are not
constants (kappaLUU_SIMPOS_MT_interface, the tape). `CATALOG1.COM` and
`CATALOG2.COM` of `utility/` are not in the archive (order INFERENCE).
`python3 -I psi/kappa2.py compile` lists all of it.

espc's rows for Kappa-II's built-ins raise its score against `kappa.ptf`
from 2,284 to 2,310 predicates equal cell for cell (19,892 to 20,512
compared; none lost), and clear refusals elsewhere: EUODHILOS 36 to 10,
GOG 7 to 0, KWIC 151 to 148. The nine new opcode rows (blt 92, 4d, 6b,
11, 57, 58, 5b, 7d, 7f) are KNOWN-PLAINTEXT. blt 7d also runs in ICOT's
own CSP code, which stopped there before (`test_csp.py`).

Two more rows are KNOWN-PLAINTEXT since 2026-12-27: blt 89 `on_backtrack`
and 8e `reset_on_backtrack` (LUUKPIF.ESP:95-97; the held microcode names
them ON_BACK and rstONBK).  The goal runs when that point is backtracked
past: PRINTED for PSI-II by TM-354 p.1 (deep sweep follow-up, 2026-12-29).
espc emits them since then (on_backtrack/2 as a local predicate, as
bind_hook's), so kappaLUU_as_kappa_interface, kappa_delete_record_tool and
kappaUPT_ACC_KP compile from their source, and the session tests pass on
them.  Their local predicates' names differ from the held ones
(psi/test_espc.py test_kappa2, compiled-only 89 -> 95).

## What is stood in

- **The disk** (`kappa2_esp/disk.esp`, `transfer/5`): Kappa-II bypasses
  the file system and sends page requests to `disk_unit`. OURS body on the
  held messages; pages live in memory for the run.
- **Page parts share storage** (kl0 `HeapPart`, `SubStr`): Kappa-II edits
  a page through parts of it, and rereads a part as 16- or 32-bit elements
  by writing its descriptor word (KP_BFMOM.ESP; KNOWN-PLAINTEXT).
- **The editor window** inside META DATA and REPORTING, with its prompts
  and messages on its last row (OURS look).
- Hash, sorted and expandable containers, the 2-3 tree, users, alarm
  clocks, the temporary menus and choice windows: selectors USAGE, bodies
  OURS or INFERENCE, each with its source line.
- **SIMPOS files** for BACKUP and LOAD/UNLOAD: `string_buffer`,
  `binary_file_tap`, `wildcard` rename and name, `file_utility` (selectors
  USAGE, bodies OURS) over the shared binary_file.
- **The scrolling on/off menus** (INFERENCE: a click turns the item over).
- **The select notice** goes out from the coordinator's own process
  (`kappa2.py` COORDINATOR, a copy of the shared stand-in with one line
  changed).  INFERENCE: NF2 needs it so.
- A program that ends tells its class (`cut_off`), which unlocks the utility.
- Word 3 of four system processes' PCBs is 0: they take no time here (OURS),
  so the utilities' timings mean nothing.
- Fonts `scroll`, `opicon2` and `tiny_7` are the archive's own, converted
  from the PSI-II font file format (`euod.f822_of`).  `opicon`, `pb_*`,
  `demo_font`, `fgcs_demo_font`, `kanji_28` are
  not held; Kappa-II falls back to `font_13`, stood in by `test_11`.

## Where it stops, and what is missing

- **NF2** has no page of the manual.  A sheet of the type TABLE is refused
  here (`sheet_width over`, `sheet_height over`: Kappa-II's own check
  against its window, with our font sizes); CARD fits Table A but not gene.
  SEARCH, ADD, JOIN TABLE, HIGH LEVEL and the rest are not driven.  Its
  bottom label (`Cancel:C-c`) is not drawn.
- **BACKUP of the whole database** (in the shutdown state), INDEX
  MAINTENANCE's sub-index, delete and reorganize, and the utilities' SET UP
  menus are not driven.
- `kappa2d1`, `d2`, `d3` (sample databases, `.luu` images) wait for
  LOAD/UNLOAD. Their contents have no printed result.
- The network server (`kernel/net`) is not in the held catalogue.
- Floppy, tape and cartridge devices are not modelled.

## The test

`psi/test_kappa2.py` runs the whole session once and compares the text of
its windows, and what the screen alone shows (`kappa2.py` DRAWN).  All
13 injected faults are caught (its header).  Two were not until
2026-12-27, because the session ran no command that depends on them:

- the 2-3 tree's `put_contents/4` dropping a pair: used when a search joins
  two repeating groups with `or` (6.2.1 (a), `kappaPCM_unnest`);
- `hash_index` `put_contents_with_key/2` putting none: used to bring back
  the taps after `roll_back` (6.1.2, `kappaITR_tap_table`).

## Findings and questions for the owner

1. `get_atom_token/3` of `symbolizer` answers a list of character codes in
   Kappa-II (pool.esp:140-147). Decision F6-9 reads it as the atom's
   number, from CAL. Each reading fits its own program; Kappa-II's is
   loaded for Kappa-II only. Is there one that fits both?
   **Owner decision (2026-12-26, "do recommended"):** the list of codes becomes the
   shared model (`pax.md`, whose recommendation this is; six more held
   programs read it so, CAL alone does not). Not made yet.
2. `write_line/2` ends its line here (FMP.ESP:560-575); the shared
   stand-in does not (MENDELS). Kept apart as well.
   **Owner, 2026-12-27 (standing answer, "do recommended"):** it ends its line
   in the shared stand-in too (`spooler.md` decision 4). Not made yet.
3. A select notice sent later passes the NF2 stop.  It is done for Kappa-II
   alone, in its copy of the coordinator (2026-12-27).  Should the shared
   stand-in do the same?  Recommended: not until a second program needs it.
   **Owner, 2026-12-27 (standing answer, "do recommended"):** not until then;
   as now.
4. The hash function's value is OURS (the PSI's is not printed). It fixes
   only the order in which a hash index lists its contents.
