# KWIC in ESP (IFS No.47), the eleventh census application

KWIC is the "yourei kensaku" (example sentence search) system, version 2.
It comes from `natural-lang/simpos/kwic-esp-002.tar.Z` (ICOT 1992, ICOT
Free Software). This page covers running it on kl0 with the SIMPOS
stand-ins. It follows CAL's pattern (`readme/cal_esp.md`): espc compiles the
held source, and the session is driven from the system menu along the
routes the held INSTALL and manual print.

- Driver: `psi/kwic_esp.py`
- Test: `psi/test_kwic_esp.py`
- Injections: `tools/injections/kwic_esp.json`
- Screens: `docs/simpos/screens/kwic_esp_1-7`

The archive is read in memory only. Nothing from it is in git except short
fragments and counts.

## Verdict

**PARTIAL.** The top menu and INSTALL (4) run. The keyword sheet stops at a
labelled FINDING: the word dictionary is not made, because INSTALL (5)
cannot be compiled.

- **start route**: system menu → KWIC (OURS place) → the top menu
  "KWIC system_6" → 終了.
  - The five items match kwman.tex §2.1.1 Fig. fiKwSysRoot (p.9).
  - The figure prints the title "KWIC system"; the held code appends the
    process number, `APPEND_PROCESS_NUMBER`.
  - 終了 ends the KWIC process (§2.1.2, p.10).
- **dtc** (INSTALL (4), HELD) runs in the SIMPOS shell:
  `alias dtc yourei_v2##dbDeclTableCompiler.` then
  `dtc +s { ltbroot:source>kwic>standard.decl.`
  - dtCompiler reads the declaration, designs the tags and generates the
    kyouki table.
  - It writes the class term `declaration_table` and catalogues it in
    db29s through the held Librarian copy.
  - It saves the table, prints `% making time = 00:00:00` and the shell
    returns to `$`.
  - RUNS-NO-ORACLE: nothing printed shows dtc's output.
- **sheet route**: dtc, then KWIC → キーワードシート (§2.2.1.1, p.11).
  - The sheet's "making the window" window opens.
  - Then **FINDING**: `library: class db29s##dic is not catalogued`, in
    fncFunction get_class_object/3 (functions.esp:150-166), sent by
    dbSearch_F.
  - The word dictionary is made by INSTALL (5) `dbm`.
  - dbD_Maker's `goal/5` is refused at compile: it calls locals that use
    the machine built-ins `new_atom/1` (dbDM.esp:1619) and `value/2`
    (:575). espc has no witnessed opcode for either (`docs/esp_census.md`
    lists both as built-ins espc lacks).
  - The `dbm` route (`--route dbm`) types INSTALL (5) on the held subset
    and stops at that refusal. The subset is the smallest text, `5G.cil`
    (94,332 bytes of the 11 MB), and `db/idiom`.

## Compile

`python3 -I psi/kwic_esp.py compile` gives:

- 109 classes in 31 files, 2 of them defined twice (the later is kept, as
  the catalogue keeps it);
- 107 compiled, plus 2 OURS classes;
- 1 dropped and 0 failed;
- 205 predicates refused (206 before the F6 ninth merge, whose Class:m send compiled one more).

The 205 refusals are listed one per line by `compile`. About 50 are macro
`:-` rules with non-ground pass-through arguments, in the rsx_*_macro
banks. The rest are built-ins: new_atom/1 ×14, apply/2,
and_string_elements/5, value/2 and others.

**Census row** (`docs/apps_plan.md` §1 E5, `docs/esp_census.md`):

| row | dropped | refused | built-ins beyond |
|---|---|---|---|
| kwic_esp, before | 8 | 468 | 19 |
| kwic_esp, after | 1 | 205 | 10 |

The espc changes moved two other rows:

| row | before | after |
|---|---|---|
| desq | refused 847, lacking 7/7/44 | refused 183, lacking 3/3/4 |
| cil | dropped 2 | dropped 1 |

The total refused went from 3306 to 2380 (2375 after the F6 ninth merge).

## What changed, and where

### Shared changes (additions, each labelled in place)

- **`psi/espc.py`**, macro banks:
  - A bank's `:- inserta(c|i|l, (...))` and `insertz` clauses are now
    compiled into each class that names the bank (`inserted_clauses`). This
    is PRINTED, program-e.tex:7577-7626.
  - Before this, they were skipped as directives. The census counted the
    predicates they define as "built-ins lacking": member/2, SIZE_OF_LIST
    and others.
  - A trailing `;` before the closing parenthesis reads as a unary `;`
    (v2_macro.mac:451-454).
- **`psi/espc.py`, `shared_anonymous`**:
  - Before, a `_` passed to a macro variable that the expansion uses twice
    became two variables. Now it is one variable. The case is
    `'STANDARD_DEVICES'(_, In, Out, Msg)`, v2_tool.mac:25-29.
  - Only such bindings are renamed. Everything else compiles as before.
- **`asm/simpos_census/esplex.py`**:
  - Radix numbers `R'digits` are now read (PRINTED, program-e.tex:249-251).
  - `local` is added as an xfx operator at 1154. This is INFERENCE: the
    manual's operator row (program-e.tex:7830) is cut, and KWIC writes
    ``((class C has M local L))``.
  - The operator is added to OPS only. SYSTEM_TABLE is unchanged.
- **`psi/esp_reader.py`**:
  - A symbol-character atom now stops before a two-byte cell `<hhhh>`. So
    `#品詞` and `::品詞` read as the operator followed by the kanji atom
    (standard.decl:8-25).
  - Before, the cell's `<` and `>` were read as symbol characters. That was
    an artifact of the OURS cell form.
- **`psi/librarian_simpos.py`, `cells_as_chars`**: a class made from a term
  whose atoms are kanji is written with its characters, not cells, so espc
  can parse it. The case is the declaration table's `features([品詞, ...])`.
- **`psi/standin/shell_stream.esp`**: added get_parsing_operator/2,
  end_of_input/1, input_closed/1 and output_closed/1. They are used by
  dtCompiler get_declaration/4 (:186-200) and by `CLOSE_STANDARD_DEVICES`.

### Kept in the driver (OURS, as CAL did)

Each of these would have moved other apps' pins if made in a shared file.

- **winWithIcon's `display` slot.** A nature `kwic_icon_display_slot` is
  added through a source rewrite.
- **dtCompiler catalogue_DeclSource.** `:set_package(LibUtil, P),
  :catalogue(LibUtil, [S], Id)` is rewritten to
  `:catalogue(LibUtil, [use_package(P), S], Id)`.
  - The held Librarian copy takes the process's package
    (ds_bep.esp:3023-3040), and its set_package is commented out (:3151).
  - It does honour use_package (special_term :2808).
- **The package db29s** is made at install, empty. INSTALL makes no package
  except yourei_v2, and check_package/3 fails on an unknown one.
- **`pkg##name` read from KWIC's files** (FILES, LTBROOT) is turned into
  the term `'##'(pkg, name)`.
  - HELD: dtCompiler get_ClassName/2 (:100-104) unifies
    `declaration_class(db29s##declaration_table)` with `P ## C`.
  - The shared reader gives one atom, because the login files' menu items
    depend on that.
- **Models** (one line each in the source):
  - as_program parse_arguments/2 (kwic_arguments);
  - process standard_message/2;
  - time present/2, and the class `date` present/2;
  - hash_index stick_index_tap/2;
  - bitmap_display get_mouse/2;
  - symbolizer number, atom and float token methods;
  - as_menu_input read/2;
  - class_name/2 on yourei_v2 classes;
  - library check_info/3 and get_class_id_in_package/6 on `##` terms.
  - The last of these stops loudly on a class not catalogued, where the
    held code would fail silently and end KWIC.
- **INSTALL (6)** names `keyword_macro.def`, but the code opens
  `keyMacro.def` (sysInfo.esp:57). The held code's name is used.

## kl0 / reader questions (F6 owns kl0.py; not edited)

1. **`##` read as a term.** dtCompiler expects `P ## C` from a read file,
   so SIMPOS's reader gave `'##'(P, C)`.
   - The shared reader and kl0's class lookups take one atom `'P##C'`.
   - Recommendation: the reader gives the term, and kl0's class lookups
     accept both forms. The driver's file-scoped conversion would then go.
2. **check_info/3 and get_class_id_in_package/6 on a `##` term.** The
   recommendation is the same: accept the term in the library models.
3. **class_name/2 for a class outside simpos.** KWIC compares the result
   with bare names (windows.esp:369-372, dbFile.esp:158-161).
   - Recommendation: answer the bare name for every package, as kl0
     already does for simpos.
4. **new_atom/1 and value/2** need opcodes. Without them, INSTALL (5)
   cannot run and the sheet cannot be reached.
   - Recommendation: take both rows from the PSI-II/III machine
     instruction set when it is held. Otherwise this is an owner decision
     on an INFERENCE opcode.

## Open decisions

1. **How to reach INSTALL (5).** Option (a): an INFERENCE opcode for
   new_atom/1 (a fresh atom) and value/2. Option (b): an OURS rewrite of
   dbD_Maker's two calls, in the driver.
   - Recommendation: (b) for the route, labelled, until F6 settles (a).
2. **The full database.** Is running dbm on all 16 texts (11 MB) wanted, or
   is `5G.cil` the standing subset? Recommendation: 5G.cil.

## Fonts

- The band's row-2 box draws the KWIC process name in kanji as boxes.
- dtc's banner `“yourei kensaku"` has a full-width quote that the shell
  font draws as a box.
- Both are font coverage, not KWIC.

## Injections, OBSERVED 2026-12-12

All 9 were caught as documented (`tools/inject_run.py
tools/injections/kwic_esp.json`):

| injection | failed tests |
|---|---|
| bank_inserts_dropped | test_compile, test_dtc, test_inserted_locals, test_sheet_stop, test_start_route |
| anonymous_not_shared | test_dtc, test_shared_anonymous, test_sheet_stop |
| term_class_cells_kept | test_dtc, test_sheet_stop |
| qualified_terms_off | test_dtc, test_sheet_stop |
| set_package_rewrite_off | test_dtc, test_sheet_stop |
| decl_package_not_made | test_dtc, test_sheet_stop |
| dic_missing_silent | test_sheet_stop |
| time_present_missing | test_dtc, test_sheet_stop |
| options_dropped | test_dtc, test_sheet_stop |
