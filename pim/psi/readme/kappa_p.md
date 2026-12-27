# `psi/`: Kappa-P (IFS No.13) on PIMOS and SIMPOS together (2026-12-26)

Part of `psi/`; the index is [`../README.md`](../README.md). Kappa-P is ICOT's
parallel database management system (1992-93), nested relations on PIM. Archive
`docs/nonlocal/ifs/kbms-clp/pimos/kappa-p.tar.Z`, read in memory. The run:
`../kappa_p.py` on `../app_link.py`; tape `../app_tapes/kappa_p.json.gz`; test
`../test_kappa_p.py`.

**State: done, RUNS-MATCHES**, on one PE with one local DBMS. PIMOS compiles
all 276 modules without an error, INSTALL's session runs from the installation
to `exit`, and what the documents print is met as the next section says. The
database's five files are on SIMPOS, read and written by Kappa-P's own ESP class
`kappaP##kappa_file_io`, and hold their records after a shutdown.

    python3 psi/kappa_p.py live SNAP --record psi/app_tapes/kappa_p.json.gz --window FILE
    python3 psi/kappa_p.py replay psi/app_tapes/kappa_p.json.gz
    python3 psi/kappa_p.py compare FILE

SNAP is `native_pim.py`'s. The live run takes 3 minutes (4.7 billion
instructions, nearly all of it the compilation) and 5 GB; a replay 13 s.
Screen: `docs/simpos/screens/kappa_p_1_su.png`, PIMOS's `su` window.

## Against what is printed

- `doc/manipulator.doc` 3.1 and 3.2: `?` answers `running` and `state`
  `{"LDBMS000",running}` under `** system message **`, as printed (the example's
  LDBMS is named `LDBMS1`). 3.3 prints `{"LDBMS1",running}` for
  `state("LDBMS1")`; the program answers `running` alone (`dm_mop.kl1`
  `set_command(state(LDBMSid),..)`): the document and the program differ.
- `doc/reporting.doc` 3 prints three reports: of a database, of its tables, and
  of a table `test3` with 300 records. The start-up file and the tables are made
  as they show. Of 74 fields 40 are as printed: every heading (with its
  `OCT informatio`), the record and RID counts, the kinds and the number of
  values in the index, the extents' sizes, the overflow area to the page (988
  pages free; one extent, at 805306378), and the internal schema, whole.

The other 34, and why:

| field | printed | here | why |
|---|---|---|---|
| dates and times (5) | 1992 | 20-May-93 | PIMOS's clock in this system |
| page size (1) | 2048 | 4096 | the same size: elements, bytes since 93-1-19 (`rep_dbinfo.kl1`'s own change note) |
| the owner, the tables counted (2) | `super_pimos+00`, 5 (7) | `+02`, 5 (5) | tables made and deleted before, on the authors' system |
| the five lines of the table list | | | their dates, owners and numbers, as above; the names are as printed |
| control file, free pages (1) | none | 922 | the column is newer than the document |
| page addresses (12), free pages of the index and record files (2) | | | they follow the tables made before |
| highest attribute, indexes counted (2) | 2, 2 | 3, 3 | one more in every table here (`srv_tbl1` has 20 attributes and says 21): a newer version. INFERENCE |
| space used by the records and the index (4) | 15 and 5 pages | 14 and 6 pages | the example's records are not printed; ours are OURS. The example's record area is in two extents, a line more; ours is in one of the same total, 20 |

`test_kappa_p.py` holds both lists exactly, so a change in either shows. It
also reads the record area as it is on SIMPOS: all 1800 strings of the 300
records are there, in just the pages the report says are used.

## What it needed

| piece | where | label |
|---|---|---|
| `string_operation` on a vector of four, `shifting_string_operation` | `ref/pimm/pimm.py`, `ref/native/src/instr.rs`; checked by `ref/pimm/ref_ifs_stops.py` 9 and `tests/tiny.rs` | HELD-SOURCE (manual, VPIM) |
| a program with a timer always armed (the watch over its DBMSs, 5 minutes): what waits for the PSI goes before the clock is moved, and after N alarms the user acts | `pimnative run --alarms N` (`src/play.rs`), `App.alarms` | OURS |
| `binary_file`'s `open/4`, `new_buffer/3`, `move/2`, `put_data/2`, `write/1`, `read/1`, `get_data/2`, `volume/2`, `sync/1`, `close/1` | `../kappa_p.py`, for this application only | bodies OURS |
| 111 and 112 on a file opened to append (the manipulator's log) | `AppendFiles`, `App.fep` | HELD (`fep_services.md` 2.2) |
| the `su` window's `putc/2`, and no echo by its `read/2` | `../esp_c_standins.py`, `../kappa_p.py` | INFERENCE |
| the start-up file, `database.init`, the group `kappa`, the records | `../kappa_p.py` | OURS, from the samples |

**Three faults of the archive.** `KL1comp.com` takes `cmp>update.com`, which is
not there: one line, OURS. `tbpds_fmt.kl1` is older than its caller; the
archive's `tbpds_fmt.kl1.1` is the one that fits (INFERENCE), and is served in
its place. `tbp.kl1` hands the command log `normal(Name)` where the log takes a
name, so the DBMS fails in `clm: make_table_string/6` at the first shutdown
after a table was read; `mends` takes the name out, as `sri_tbl.kl1` does
(OURS).

**INSTALL's order refuses its own database.** The manipulator opens the
database's files when it starts (6.1), and KL1 keeps the size it was told, 0 for
files not there yet. `initialize` (6.2) then makes the pages through files it
opens itself, so `running` (6.3) is refused with `File Size Error`. The run
shows this, then `exit` and the manipulator started again, after which `running`
is accepted.

**`read/2` and echo.** The held class `pimfep##pimos_standard_io_window` types
back what it reads by itself (`put_code/3`) and reads a password without turning
any echo off, so SIMPOS's `read/2` cannot echo there. The shared stand-in
echoes, as the login's window needs; this application's copy does not.

## Not run

- The second LDBMS of the sample files: it is on node 1, and this is one PE.
- `kappaPITR.esp`, Kappa-II's interface for ESP programs: compiled, not called.
  The archive has no program that calls it, and leaves the class of its link,
  `src/emu/string_io.esp`, out of `ESPcatalog.com`.
- Loading and unloading a table, index maintenance, schema changes.
- A database of 2048-byte pages (a try, not needed for the example): the report
  of it fails in `lib:get_integer`. Not looked into.
