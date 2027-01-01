# Deep sweep phase 2: what was done with it (2026-12-30)

Acts on `docs/deep_sweep_phase2_2026-12-30.md` (its §3 findings, §4 contradictions and §5
action list), from master 29bed9078. The pages this pass acted on were read on their page
images, rendered here at 150-200 dpi with `pdftoppm`: TM-388 pp.160-162, TM-364 p.38,
IPSJ 115459 p.2, WINCS p.7, TM-503 pp.36, 39, 40 and 65, TR-478 p.6, TM-1260 p.35,
FGCS'84 ANGC2-2 p.5, TR-044 p.42. Nothing below rests on the OCR alone.

Outcome labels: **FIXED** (code or data changed, with a test where behaviour changed),
**LABEL** (the label or citation corrected, behaviour unchanged), **LISTED** (a check or
finding recorded, nothing to change), **DEFERRED** (left for the agent who owns the file).

## A. The key codes (owner decision 2026-12-30: adopt TM-388 App. E whole)

**Source.** TM-388 (ESP Guide, Uchida, September 1987) App. E "KEYBOARD CODE ENTRY TABLE",
PDF pp.160-162 (folios 148-150). p.160: per letter the JIS kanji, ASCII, control, meta and
control-meta codes; p.161: digits and punctuation, JIS, ASCII, meta; p.162: pf#, keypad#,
the named keys with their meta column, mouse#.

**The table as adopted** (hex; `psi/espc.py` key_constant, `ref/psinative/src/espc.rs`):

| macro | value | page |
|---|---|---|
| `key#bell` `bs` `tab` `lf` `cr` `esc` `del` | 7 8 9 A D 1B 7F | p.162 |
| `key#help` `abort` | 88 89 | p.162 |
| `key#up` `down` `left` `right` | 8F 90 91 92 | p.162 |
| `key#enter` | FF | p.162 |
| `pf#N`, N 0..18 | 80 + N (so help = pf#8, abort = pf#9, the arrows = pf#15..18) | p.162 |
| `keypad#"0"`..`"9"`, `","`, `"-"`, `"."` | B0..B9, AC, AD, AE | p.162 |
| `control#"c"` | ASCII & 1F, either case (@ [ \ ] ^ _ -> 0 1B 1C 1D 1E 1F) | p.160 |
| `meta#"c"` | ASCII \| 80, every printing character | pp.160-161 |
| `meta#<named key>` | the p.162 meta column: code \| 80 for bell..del (del FF), the code itself for help..enter | p.162 |
| `control_meta#"c"` | control \| 80 (letters and @ [ \ ] ^ _) | p.160 |
| `mouse#B` | the atom `'mouse#B'` | p.162 |
| `key#etx` | 3 (= control#"c") | not printed: OURS |
| `keypad#` / `control_meta#` of other characters | the same rule | not printed: INFERENCE |

The table is not all distinct (help = pf#8 = meta#bs; enter = meta#del; keypad#"0" =
meta#"0"; control_meta#"a".."r" = pf#1..18, so control_meta#"h" = help and "o".."r" = the
arrows). The held EUODHILOS code_man table (below) is the same table, so later releases
kept it (HELD, for that release). Characters reach a
program as their JIS codes (p.160's first column, 16#2121..16#7E7E), so every code above is
below every character.

**The CIL shim: dropped.** `psi/cil.py` rewrote ds_fep.esp check_token/2's
`Code < key#enter` ("white character skipping") to `Code < 32` (OURS) because key#enter was
16#8007, above every JIS code. With FF the held text reads as written: controls (00-1F)
and meta codes (80-FE) are below it, characters (JIS, 16#2121..) above; es_trc.esp
pmacs_command/1's `Code < key#enter`, commented "allows control_code and meta_code", says
the same and is the strongest held witness for FF. `psi/test_cil.py` (39 tests) passes
without the rewrite (observed, 839 s, in a scratch worktree). It ALSO passes with the old
16#8007 bound planted in the rewrite's place (observed, 1726 s): ds_fep's lex/7 is not
reached, because it needs move_to_nonblank/1 and see/2 on a text buffer and no stand-in
has them (`standin/editor_text_buffer.esp` has see/3 only). So the drop is untested by any
route (kept dropped by the owner's answer, 2026-12-31: NO TEST REACHES IT); the buffers hold JIS codes (insert_string/load_file store a string's JIS cells), the
case the printed reading needs. Changed meaning: es_trc's pmacs_command/1 let every JIS
character through at 16#8007 and lets none through at FF (the tracer's goal window now
gives a typed character to the editor only when it is a control or meta code, as its
comment says).

**Re-pins (old -> new), each only the key value** (no tape moved):

| file:line | old | new |
|---|---|---|
| `psi/test_pmacs.py:70` | PF1, PF2 = 0x8101, 0x8102 | 0x81, 0x82 |
| `psi/test_pmacs.py:323, :328` | `0x8300 + ord('>')`, `0x8300 + ord('f')` (meta) | `0x80 \| ord(..)` |
| `psi/test_pmacs_followups.py:54` | PF0..PF7 = range(0x8100, 0x8108) | range(0x80, 0x88) |
| `psi/test_pmacs_kanji.py:58` | PF10, PF16 = 0x810a, 0x8110 | 0x8a, 0x90 |
| `psi/test_pmacs_kanji.py:237` | pf#7 0x8107 | 0x87 |
| `psi/test_espc.py` (three Pmacs runs) | key#help 0x8006; pf#11 0x8100 + 11; pf#N 0x8100 + n | 0x88; 0x80 + 11; 0x80 + n |
| `psi/test_euod.py:726-727` | meta#"<" 0x8300 + ord('<'); keypad#"1" 0x8200 + ord('1') | 0x80 \| ord('<'); 0xB1 |
| `psi/euod.py` SUBSTITUTES, keypad_code | 0x8200 + c | 0x80 \| c (B0..B9, AC, AD, AE) |
| `psi/standin/standard_editor.esp` execute_command/2 meta range | 16#8300..16#837F, minus 16#8300 | 16#A1..16#FE, minus 16#80 |
| `ref/psinative/loading.py` PORTED espc.py | 83fdd7c3… | c49f977c… (`loading.py pins`, after espc_check and lockstep_all) |
| `tools/injections/euod.json` espc_meta_unmapped | anchor `MODIFIED_BASE = {...}` | `MODIFIED_FAMILIES = (...)`; re-run: caught, the documented set |

Not moved, checked: `tools/mendels_retape.py ~/pim-checkpoints/PROMPT.pkl`: "251
exchanges ... identical to psi/mendels_tapes/doc.json (byte for byte)"; no app tape in
`psi/app_tapes/` carries a key event; `test_espc`'s held-cell comparisons (kappa2,
paragraph and the rest; 184 tests OK) did not move, so no held predicate became or stopped
being exact with the printed values (the held cells witness only key#lf and mouse#r, as
before).

**One fix found by the change.** The printed table has no meta code for the space, and
the first cut refused `meta#" "`. EUODHILOS's software keyboard names it (DEF/def.esp:1390,
the meta key list), so vkey_window failed to compile and `test_euod` failed 35 tests
(draw_frame/2 not found). `meta#" "` is now A0 by the same rule, labelled INFERENCE
(espc.py, espc.rs, KeyCodes test_modified); test_euod 47 OK.

**Held corroboration found: the whole table is in a held program.** EUODHILOS
DEF/def.esp's class code_man (`code_man.esp (v1) 86.9.1`) holds `jacmcm(Key, Code,
Control, Meta, ControlMeta)`, 145 rows (:2036-2188 in `euod.py` text/1's numbering): every
letter's control, meta and control-meta codes, the digits' and punctuation's meta codes,
pf#0..18 = 80..92, keypad# = B0..B9, AC, AD, AE, and key#bell..key#enter with their meta
column (key#enter FF, meta FF; key#help 88, meta 88). All 280-odd given cells agree with
the printed table as adopted; `psi/test_euod.py` HeldKeyTable checks each against espc
(HELD, this release). It has no row for the space, so `meta#" "` stays INFERENCE. So the
claim "later releases kept the 1987 table" is now held, for the EUODHILOS release at least.

Also: EUODHILOS DEF/def.esp's default key table (vkey4_table1,
:1565-1681) gives each key the glyph code it is drawn with: pf#0..pf#7 16#0080..16#0087 and
pf#10..pf#14 16#008A..16#008E, which are the printed pf codes; and vkey4_table1's
`maxkey := key#enter` treats key#enter as the largest key code, which FF is and 16#8007
(below the JIS characters) was not. Comments at :1570-1571 (euod.py text/1's numbering;
`window.md` §3.5 cites them as :1553-1554) call pf#8 help and pf#9 abort. INFERENCE that
this release's table is the 1987 one, now with held support.

**Aliases now meet: a mechanical sweep.** Every `family#name` token (comments stripped)
in the 4,270 units compiled here (the stand-ins and every ESP member of the IFS archives)
expanded with `espc.key_constant` and grouped by value per file. Four files have two
names for one code:
- `standin/as_pmacs_commands.esp`, `kbms-clp cal-esp deb2.12/input.esp`: control#"h" =
  key#bs (08), ASCII and the same under the old values: nothing new.
- `standin/standard_editor.esp`: key#down (next_line) and pf#16 (kana-kanji choice), both
  90, the PSI's down-arrow key being PF16. They are in different dispatches (the editor's
  command table and the kana-kanji choice loop), so no clause shadows another.
- EUODHILOS DEF/def.esp: control_meta#"a".."r" = pf#1..18 (and help, abort, the arrows),
  keypad# = meta# digits and `, - .`, and the ASCII control pairs. These meet in the
  software keyboard: draw_frame/2 takes a key's position from the unmodified list and its
  title from the current mode's code (get_title_code: key_assign, then the table), so in
  control-meta mode the a..r keys would be titled as pf#1..18, and in meta mode the digit
  row as the ten-key pad (whose titles def.esp:433-442 assign as `tenkey`); def.esp:453's
  `keypad#"0" =< Code, Code =< keypad#"9"` takes a typed meta digit as a ten-key. That is
  how the held program reads under its own jacmcm table, so it is listed, not changed;
  no test renders those modes (test_keyboard checks the ten-key pad's titles only).
The meta range of standard_editor's execute_command/2 (A1-FE, OURS) also takes keypad codes
(B0-B9, AC-AE). Its lower bound leaves out meta#" " (A0): no stand-in or held PMACS source
binds meta#" " (grep), so nothing is lost.

**Rust against Python on the whole table.** All 426 tokens (key# and meta# of the 15 named
keys, pf#0..18, keypad#, meta#, control# and control_meta# of every printing character,
two mouse#) compiled by espc.py and by the ported engine (`loading.install_espc`): no
difference (scratch script; espc_check covers only the tokens the archives use).

**Docs.** `docs/simpos/subsystems/window.md` §3.5 (gap G2 settled by print; CIL's two
`Code < key#enter` uses explained), `docs/simpos/window_hardware_plan.md` (twice),
`docs/simpos/window_environment_plan.md` Q2, `docs/recreation_plan.md` S23 (verdict done;
the §8 counts), `tools/simpos_live.py`'s header, `psi/euod.py` (the keypad glyph
substitutes now keyed B0.., AC, AD, AE), the stand-ins' comments
(`standard_editor.esp`, `editor_command_interpreter.esp`).

**Tests.** `psi/test_espc.py` KeyCodes (new): the table through compiled ESP;
`psi/test_euod.py` HeldKeyTable (new): espc against the held code_man jacmcm table. Injections in
`tools/injections/keys.json`, OBSERVED with `tools/inject_run.py` in one batch, all caught,
each failing only the predicted tests: keys_enter_ours -> test_named_keys + HeldKeyTable
test_jacmcm; keys_pf_base_ours -> test_pf_keys + test_jacmcm; keys_meta_add,
keys_ctlmeta_bit -> test_modified + test_jacmcm; keys_space_refused -> test_modified;
se_meta_range_ours -> test_pmacs.py test_execute_command_forms.

## B. The other phase-2 items

| item | outcome | what and why |
|---|---|---|
| TM-364 p.38: `standard_io_window`'s nature list (`standin/standard_io_window.esp`) | LABEL | Read: `class standard_io_window has nature as_standard_io_window, labeled_sash, as_scroll, as_output, as_graphics, as_markers, reshape_notifier, as_input, as_mouse_input, inferior_window; end.` and the tree. Transcribed into `docs/simpos/printed/parts/ESP-manuals.classes.tsv` (13 rows, PRINTED-INTERFACE / NAMED; `classes.tsv` regenerated by `asm/simpos_layers/printed_merge.py`). The stand-in keeps its own self-contained bodies and does NOT take the list: every application window runs on it, and rebuilding it from the mixin stand-ins (whose methods overlap it) is a change of its own, not a relabel. The printed list and that decision are in the stand-in's header. Owner question 1. |
| TM-364 p.38 against `standin/as_standard_io_window.esp:38-39` (C7) | LABEL | The page gives as_standard_io_window an unnamed "del key" mixin, as_standard_input (<- v2_as_esp_parser) and as_standard_output (<- with_formatted_output `:putf/3`, v2_as_esp_unparser). Our `nature as_input, with_bell` stays (INFERENCE, the cbcdss route needs read/2 and beep/1), now labelled against the print. Adding two new stand-in classes would change the compiled class set (`test_espc` test_compiled_whole) for no behaviour; part of owner question 1. |
| with_cwi as an output mixin (`standin/with_cwi.esp:24`, C11) | LABEL | IPSJ 115459 PDF p.2 (folio 907) Fig. 3: `window_class(with_cwi, output, sequence(precede,[input]), prohibition([output, as_markers]), joint([]))`, with the format `window_class(Class, Meta, Order, prohibition([Class, Exception]..), joint(..))` printed above it. with_cwi is itself of the output metaclass and excludes the other output classes but as_markers (INTERPRETATION). The `nature as_graphics` is kept as an OURS implementation device (update/3 draws with it), labelled so. |
| shared_window / one_window (`notes/ipsj.md:771`, C10) | LABEL | WINCS (JSSST 8(1)) PDF p.7 (folio 60): `node_tbl(t1, construct(one_window), ...)` "one window, not divided"; `node_tbl(t2, construct(shared_window), ...)` "one window divided into several". The 「プロセス間共有」 item is not shared_window; with_shared_window (held cil nature, `notes/ifs_window.tsv:234`) is the likelier name (INFERENCE). Both lines of the note fixed. |
| gaps.md:397-398 substring match (C9) | FIXED (tool) | `tools/gaps.py` SUBSTRING_ONLY: a report that `required/classes.tsv` lists for a class only because a longer name contains it is dropped from "named only in" and shown as "tm0364 names only v2_as_esp_parser (PDF p.38)". TM-161's `as-esp_unparser` (the name itself) kept. `gaps.py --write`. |
| TM-503 Table 6.1, file-version open rules (`ref/pimm/fep_fs.py:33-36`) | LABEL | PDF p.65 (folio 64), rotated table, read: no version given: write = version + 1 (also when the newest is deleted), append = the newest non-deleted at its end, a name not held = version 1. Version given: write makes that version emptied; append opens it at its end, else makes it. Our no-version rules are the printed ones (labelled PRINTED for PIMOS-1). The explicit-version rows are NOT adopted: PIMOS-1 (1988) is another era, the held 3.x handler (`fep_services.md` 202, `make_only/3`) is this machine's oracle, and no held caller is known to give a version. Recorded in the module doc. Owner question 2. |
| TM-503 pp.36-40, window-creation defaults (`docs/fep_services.md:977-980`) | LABEL | PDF p.36 (folio 35): Initiation `inside_size`, `size(manipulator)`, `position(X,Y)`, `position(manipulator)`, `title`, `buffer(Name)` (made if absent), `deactivate`; defaults size = the screen, position 0,0, title none, a new buffer. get_position (0,0) and get_title (empty) relabelled PRINTED for PIMOS-1 (held 3.x INFERENCE); buffer_name's meaning cited. |
| TR-478 merger clauses; stale `environment_audit.md:214`, `gap_analysis.md:148` (C16) | LABEL | TR-478 PDF p.6 (folio 5) Fig. 1 read: the clauses (clause 2's `merge(I,NewOut)` a misprint for `In`) added to `literature_gaps.md` §2.4 (the clauses PRINTED; the N decrement still INFERENCE). The two stale lines now say the firmware's merger replaced the goal on 2026-12-01 (`pimm_semantics.md` row `merge`). |
| TM-1260 microcode size as an oracle for the held `pimm.MEkbn` | LISTED | PDF p.35 (folio 32) read: Multi-PSI kl1 15,672 (3D38) 95.7 %; PIM/m kl1 "23,754 (5AD6)" 71.0 % (0x5AD6 = 23,254: the decimal is the misprint); PSI/UX kl0 25,859 (6503) 78.9 %; 11.2 % of PIM/m's is SCSI. Counted on the held file (a count only, no ref/pu code touched): image 2, the KL1 microprogram (0x6800 words), has 18,343 non-zero microinstructions; image 1 (PSI-III system firmware, 0x5800) 17,496; together 35,839. None is 23,254: the print does not confirm the held file as the build TM-1260 measured (the held file is the Pseudo PIM/m firmware for the PSI-III store; what "used" counts is not printed). Recorded at `docs/literature_gaps.md` beside the existing TM-1260 citation. |
| FGCS'84 call-level rule | LABEL | ANGC2-2 PDF p.5 (folio 414) §3.3 read: the level counter "is incremented whenever a goal is called", saved in the control stack and reset to the caller's level; `succeed(4)` from s (level 6) continues p's (level 4) next goal. TR-044 PDF p.42 (folio 38, "KL0 BUILT-IN PREDICATES") §A.11 read: level(^N), success(Level), absolute/relative_cut(Level, Size), absolute/relative_cut_and_fail(Level), cut(Size), cut_and_fail. Cited at `psi/kl0.py` op_level and, through `tools/gaps.py` PRINTED_BUILTINS, in the gap rows BLT-cut_and_fail_0 (C13: "named by neither" was wrong) and BLT-succeed_1. The kl0_opcodes.tsv rows `:133`, `:209`, `:210` are DEFERRED (below). |

## C. Deferred (other agents are in these files)

- `psi/kl0_opcodes.tsv`: the TR-236 Fig. 2 cut rows (d1/d3 = cut_allocated_me / cut_normal,
  rows `:5`, `:6`, `:9`, `:120`, `:131`, `:132`; action 10), put_local_value (C1, `:85`;
  action 11), the level rows `:133`, `:209`, `:210` and the 1984 arities (actions 12-13).
- Edips (`psi/edips.py`, `psi/readme/edips.md`): the target after a kill (C8, action 14).
- `ref/pu/` and `bsv/`: the MCF 06/07 pairing (C2, action 1), MDR2 / the `+ 2` (C3, action
  2), `u2.md:85` (C4, action 3), further TM-1260 pages (action 5).
- `ref/pimm/`: `pimm_semantics.md:134` priority range (C14, action 15), scsi_init Info (C15,
  action 18). Only `fep_fs.py`'s module doc was touched here (a comment).
- MENDELS: the lift system (TR-792, action 20), the 2-philosopher numberings (action 21).
- Not in this brief and not done: `literature_gaps.md:572` TM-883 Multi-PSI column (action
  19), TM-210 -> IPSJ 113880 (action 22), `deep_sweep_2026-12-29.md` §5 page numbers (action
  23), `fep_services.md:1267` (action 18's first half).
  Actions 15, 18, 19, 22 and 23 were done on 2026-12-31: see §G.

## D. Gap-register delta

`tools/gaps.py --write`: 759 -> 758 rows on this branch (after the merge of master
9194af17b, which had 757 with its own follow-up's rows: 756). Gone: REC-S23 (the `#` constants' values; the
recreation entry's verdict is now "done", and done entries have no row). Changed evidence,
no type change: CLS-as_esp_parser ("named only in tm0364" -> "no held report names it;
tm0364 names only v2_as_esp_parser (PDF p.38)"), CLS-as_esp_unparser (tm0161 kept, tm0364
moved to "names only v2_as_esp_unparser"), BLT-cut_and_fail_0 ("named by neither ..." ->
"named by TR-044 (1984) PDF p.42 §A.11 (PRINTED)"; the "named by no held text" count 9 ->
8), BLT-succeed_1 (+ TR-044 success(Level), FGCS'84 ANGC2-2 p.5 §3.3).
`docs/simpos/standin_audit.tsv` moved by line numbers only (the stand-in headers grew).
`tools/test_gaps.py` gained five checks for the three rules; three injections (one per rule, `inject_run.py`) all caught.

## E. Owner questions (answered 2026-12-31: "do recommended")

Answers: (1) standard_io_window stays labelled, not rebuilt; (2) the held 3.x handler stays
the oracle, TM-503 Table 6.1 is a label only; and the CIL shim stays dropped, with the note
that no test reaches ds_fep's lex/7 (§A). The questions as asked:


1. **standard_io_window built from its printed natures.** TM-364 p.38 prints the class's
   nature list and the tree under it. Our stand-in is one self-contained class, and
   as_standard_io_window uses as_input and with_bell where the page has as_standard_input
   and as_standard_output. *Recommendation:* leave the stand-ins as they are (labelled now);
   rebuild standard_io_window from the mixins only if a held program needs a method that
   only the mixin route would give, as its own milestone with the window benches and every
   screen re-rendered.
2. **Explicit file versions (TM-503 Table 6.1).** The 1988 table says write with a version
   makes that version, emptied, and append opens or makes it; we drop a given version.
   *Recommendation:* keep the held 3.x handler as the oracle and change nothing until a held
   caller gives a version; then follow the table (PRINTED, PIMOS-1).

## F. Checks

All on the final tree (the commit that adds this file):

- `QC_WIN=1 tools/quick_checks.sh`: `quick_checks: PASS (145 checks)`.
- `ref/psinative/espc_check.py`: all 50 archives SAME; `lockstep_all.py`: 33 runs IDENTICAL
  (371,814,873 instructions), exit 0; the espc.py PORTED pin re-taken after both.
- `tools/gaps.py --check` PASS (758 rows); `tools/state.py --check` PASS;
  `tools/run_everything.py --check` PASS (411 rows).
- `tools/mendels_retape.py`: identical to the pinned tape (251 exchanges), re-run on the
  final tree.
- Injections: keys.json 6/6 caught (KeyCodes, HeldKeyTable, test_pmacs); euod.json espc_meta_unmapped caught (the documented set);
  test_gaps 3/3 caught.
- Full suite: one run, detached, log `~/pim-suites/keys/` (verdict in the hand-back report;
  the log is the record).

## G. The remaining citation and label items (2026-12-31)

From master bd7307e61 (after the KL0/Edips merge). Each page below was read on its image
(`pdftoppm`, 110-400 dpi), not taken from the OCR or the sweep's row. Docs and one gaps
citation only; no behaviour changed.

- **15. LABEL.** `pimm_semantics.md` row `calculate_priority_from_current`: the top-of-range
  rule (a new shoen's top goal at the shoen's maximum; no pragma = the parent's priority) is
  PRINTED, FGCS'88 IRT-3 PDF p.8 (folio 237) and TR-483 PDF p.12 (folio 9) §2.4.2; that every
  goal here sits at the top stays ours (priorities dropped). n/4095 (IRT-3 p.8, TR-483 PDF
  p.13) and the held `pimos.logins` MaxPrio 4095 noted against the manual's and firmware's 4096
  (C14); the model keeps 4096.
- **18. LABEL.** `fep_services.md` (the "presumably" paragraph): disconnect, then reconnection
  seen at a slit check, is PRINTED for VPIM (TM-1044 PDF p.266, folio 257, §13.3), INFERENCE for
  the PIM/m firmware; ^ID and ^NewSCSI at the reservation (PDF p.268, folio 259); POSP-1 PDF p.7
  (folio 275) cited for "only reserves the operation"; its "instantiated only after completing
  the operation" reads against p.268, and that it means the reservation is INTERPRETATION, open
  (POSP-1 prints the 13-argument form, p.268 VPIM's 7-argument one). **C15:** TM-1044 PDF p.268 prints Info as
  {command record buffer size, transfer record buffer size, extended-message flag 0/1, unused};
  the held `scsi_handler.kl1` reads the third cell as `Ext_LUN` (`Max_LUN := 2048 * Ext_LUN`;
  `check_lun` LUN =< Ext_LUN * 2040 + 7, i.e. 2047 at 1, TM-1044's LUN_I / LUN_T range, PDF pp.267-268). The held stand-in's
  4 is outside 0/1; recorded in `pimm_semantics.md` row `scsi_init`, kept (LUN 0 and 1 pass
  either way; `pimm.py` not touched), not decided.
- **19. DONE.** `literature_gaps.md` boot table: two TM-883 rows (PIMOS速修マニュアル 第1.5版,
  May 1990, §3.2, PDF pp.13-14), Pseudo Multi-PSI and Multi-PSI, with the `mpsi:` names as
  printed (the sweep row dropped the prefix), and a note: 2000 with a `.mbn` IMPL and 202 with
  a `.kbn` IMPL is PRINTED; that they are the help text's Micro / KL1 Start Address is INFERENCE;
  the help text's 200 differs from the 202 both panels print.
- **22. DONE.** `pu_acquisition_targets.md` "Confirmed facts": TM-210 is the same sheet as
  IPSJ 113880 (same paper and layout, own pagination; both PDF p.2 compared); Fig. 2 at 400 dpi: Dispatch Memory 3K, MIR 52..0, WCS
  16K, address generator 13..0, micro stack 16, trace 1K (PRINTED), with §3.4's 64 -> 53 bits.
- **23. DONE.** `deep_sweep_2026-12-29.md` §5: dated corrections on the rows (TM-503 Table 6.1
  = PDF p.65, a file-version table; TM-090 Fig. 1 = PDF p.52; TR-478 pp.5-6 = the merger), and
  the TM-210 and TM-503 rows marked as since read. Old text kept, corrections appended.
- **Item 13's leftover, collect_garbage. LABEL (tool).** TR-044 PDF p.41 (folio 37) §A.9 prints
  `collect_garbage` with no arguments. `tools/gaps.py` PRINTED_BUILTINS gained one entry, so the
  row BLT-collect_garbage_1 now says so (VERSION DIFFERENCE against cil's /1). `gaps.py --write`:
  one row's evidence changed, 729 rows.
- **Not done (code, other owners):** `psi/kl0.py:4308-4309`'s "each may globalise" comment
  (item 11's leftover; `psi/kl0.py` is the census agent's); the `ref/pu/readme` citations of
  actions 1-3 and 5 (C2-C4; the PU owner's). Actions 20-21 (MENDELS) are new drives, not labels.

Checks. On ca44616ea (the §G commit): `tools/quick_checks.sh` PASS (145 checks); one full
suite, detached, log `~/pim-suites/p2docs/suite.log` (names this worktree), judged by
`tools/suite_verdict.py`: PASS (21 expected FAIL lines). `gaps.py --check` PASS (729 rows),
`state.py --check` PASS, `run_everything.py --check` PASS (411 rows). The wording fix-up after
it (docs only, no generated doc or tool) re-ran quick_checks and the three `--check` tools.
