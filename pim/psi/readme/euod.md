# EUODHILOS (euod): the tenth SIMPOS-only application (2026-12-10)

EUODHILOS (IFS No.28, `solver-prover/simpos/euod.tar.Z`, IIAS, 1987-89)
is a general reasoning system for a variety of logics. The user defines
a logic and then reasons in it. To define a logic, you write its syntax
as a DCG, from which EUODHILOS generates a parser and unparser. You then
add its inference rules, rewriting rules and axioms. Proofs are built on
"sheets of thought".

- Code: `psi/euod.py` (compile, install, run, report). The reconstructed
  app classes are in `psi/euod_esp/`. The SIMPOS stand-ins are in
  `psi/standin/`.
- Test: `psi/test_euod.py`. Injections: `tools/injections/euod.json`.
- The archive is read in memory only. Nothing from it is in the
  repository. The test pins ASCII fragments and counts. Without the
  archive on disk, the session and install tests are skipped.

Labels as in `tools/agent_rules.md`.

## Verdict

**RUNS-MATCHES on the worked sessions of its manual (2026-12-28).** The manual
is held since then: TR-886, "A Beginner's Guide to EUODHILOS" (Minami, Sawamura,
Ohtani, August 1994; 73 page images; "folio" is the printed page, the PDF page
less 2). Its menus of the held classes are the held program's item for item. The
routes (`psi/euod.py run --route`), each ending in what the source prints:

| route | source | what is compared |
|---|---|---|
| `guide` | TR-886 section 2, Figures 3-35, 38-40, 45 | a logic made, its syntax (Fig. 6, letter for letter), =>I and =>E, the proof of A=>(A=>B)=>(A=>B) step by step, the theorem `contraction`, the logic copied to `mylogic`, out |
| `mylogic` | TR-886 section 9, Figures 62-77 | forward and backward derivation, an assumption discharged or left (`*`), instantiate, delete |
| `types` | TR-748 section 4 (PDF pp.16-22), TM-673 Fig. 9 | Martin-Löf's type theory: syntax, four rules, the rewriting rule def, the proof of ~~(p\/~p) to its last line |
| `p107`, `start` | the 1989 slides p105, p107 | as below |
| `intu_type`, `hoare`, `hoare_printed`, `dynamic`, `keyboard`, `calculator` | FGCS'88 demonstration 6A, folios 6A-3 and 6A-4 (2026-12-27) | the four desktops: the type theory and Hoare proofs whole, the dynamic logic proof's visible half, the ten-key, the formula tree and the calculator's answer (section "FGCS'88 demonstration 6A" below) |
| `tools`, `print` | none | the calculator (valid, invalid), the formula tree, the software keyboard; the prints |

The proofs are read from the program's own objects (`euod.sheet_trees`) and, for
the figures named in `test_euod.py`, from the letters on the drawn sheet
(`euod.cell_text`; the 6A routes with `euod.drawn`, the held font.font's glyphs). The screens' dots have no oracle: the guide's figures are
redrawn, not photographed.

Not driven: quantifiers and side conditions (TR-886 sections 7, 9.4), DERIVED_RULE
used in a proof, PROVER (its menu opens), the pattern editor (`** font_editor **`
opens the held notice), the keyboard's `assign`.
Integration round 5 (2026-12-29) put the two lines of work together (FGCS'88
6A on master, TR-886 on cloud/trtm-read): one install, both sets of routes;
see docs/integrate_5.md.

- Compiled from the held source by espc. The archive holds no compiled
  code: 162 classes, 0 failed, 42 refused predicates (36 since 2026-12-15: espc's set_slot/3 row, added for CIL, compiles kk_delete). The repairs are
  below.
- Before 2026-12-28 the only printed procedure held was T. Minami's slides for
  the 1989 R&D symposium
  (`docs/nonlocal/lit/web/www.airc.aist.go.jp/Museum/SYMPO/R&D89jp-sld/89jSLD11.pdf`,
  p103-p109), an older version of the menus: the LOGIC menu ended `** end **`
  and the functions menu had SHEET_OF_THOUGHT and FONT where the guide has PROOF.
- The held top-level class `euodhilos` is lost. Nothing held builds the LOGIC
  menu or starts a theory. RECONSTRUCTED-FROM-MANUAL (`euod_esp/euodhilos.esp`)
  from TR-886 Figures 2-5, 39, 40 and folios 7-8, 23, 26-27, and from the held
  interfaces it must call. TR-642 (1991) shows the same functions menu without
  PROVER, so PROVER is the later addition.

## What the guide corrected (2026-12-28)

| ours before | TR-886 |
|---|---|
| LOGIC menu `** new **`, `** end **`, names last | `** new **`, `** font_editor **`, `** calculator **`, `** exit **`, then the logics in order (Fig. 2) |
| the name asked in a window of ours | `theory_name>` in the window INPUT (Fig. 3) |
| ACTIVATE, DELETE, RENAME, COPY; three "not reconstructed" | information, activate, rename, copy, delete (Fig. 4), all wired; copy's menu ITEMS TO BE COPIED (Fig. 40) |
| FONT, SOFT_KEYBOARD ... SHEET_OF_THOUGHT, exit | INFORMATION ... PROVER, DERIVED_RULE, THEOREM, PROOF, `** EXIT **` (Fig. 5) |
| a proof editor per click | one editor, its three menus PROOF, THEOREM, DERIVED_RULE (the held activate_*_menu/2) |
| windows stay after exit | all the logic's windows go (folio 23) |
| INPUT titled with the logic; the default in brackets; the answer on the next line | INPUT; the old text put on the line to be edited (folio 37); the answer after its prompt (Figs. 45, 74) |
| ask_which: a menu titled with the question | the window WHICH? (Fig. 34) |
| menus one cell from the left | centred, or with room at both sides when they scroll (Figs. 2-5, 53, 60) |
| the discharge marker a diagonal | an underline (Figs. 29, 66; folio 47) |
| the sheet's name not shown | `sheet_1` in a strip at its foot (Figs. 19, 22) |
| the icon windows' last icon missing; the rule's box one dot | both whole (Figs. 8, 11): the margins given are kept and answered |
| the middle button always the window manipulator | a pane's own click (folios 18, 47) |

The held generator needed one more thing for Fig. 6: a character range
(`"a"-"z"`) writes the class object `#symbolizer` with putt/2, which was refused.
The calculator's class did not compile: its logical signs are codes 0x01xx of the
held font (`euod.text`, `espc.USER_ROW`); refused predicates 10 -> 0.

The software keyboard's keypad was boxes (the font has no glyph for the keypad's
codes, whose values are ours): now the keys' characters (`euod.SUBSTITUTES`,
OURS-SUBSTITUTE). Its layout is TM-673 Fig. 2's (PDF p.23).

FINDINGS from the papers:
- **The syntax notation is the 1992 one.** TM-1156 (6G-4, PDF pp.1-2) describes
  it: `:left` / `:right` after an operator in the constructor definition, the
  rules left ambiguous, a number added to each nonterminal, and the
  "priority lowering clause". The held generator is that one (BUP/bup.esp
  :1829-1850 put_last_methods1/2 writes that clause; :901-930 reads `Op:Assoc`).
  TR-416 (1988) is the first design, `yfx, 100` and the like: not the held one.
- **`;` and `,` between operators.** Held: `;` goes to the next, weaker priority,
  `,` stays (bup.esp:896-906), as TM-1156 and TR-642 use them.
- **A binding operator is named by its nonterminal** in the operator line
  (`bind_op`: TM-1156 Fig. 2, TR-642 folio 6). TR-748 Fig. 3 gives the
  sign itself; with that the held generator fails here (OBSERVED; whether it did
  on the PSI is not known).
- The held unparser writes no brackets where => groups to the left; TR-748 Fig. 9
  prints them.

## FGCS'88 demonstration 6A (2026-12-27)

The oracle is ICOT's demonstration booklet, `88jDEMO06a.pdf`, folios 6A-3
and 6A-4. `psi/fgcs88_demo6a.py` is the transcription, and says which text is
PRINTED, RECONSTRUCTED or OURS. Routes `intu_type`, `hoare`, `dynamic`,
`keyboard`, `calculator` (`psi/euod.py run --route`). The theories are entered
as saved files. The proofs are made on the sheet of thought with the mouse
and the keys.

| desktop | result |
|---|---|
| type theory (6A-3) | nine steps, the same judgements, rule names, dependency numbers and layout; one parenthesis differs (finding 1) |
| Hoare logic (6A-4) | the whole proof: seven axiom instances, nine steps to `true{(z:=1;y:=0);(while~y=xdoy:=y+1;z:=z*yod)}z=x!`; every judgement begins where the page has it (one scale, within 3%); finding 1 on one line, finding 2 on one axiom |
| dynamic logic (6A-4), right half | five steps, letter for letter as far as the page's window shows them |
| dynamic logic, left half and the joined end | NOT reproduced: only line ends are visible |
| SOFT_KEYBOARD | the ten-key symbols on the printed keys; the title is SOFTWARE_KEYBOARD and the letters are lower case (page: SOFT_KEYBOARD, upper case) |
| wff_editor | the same formula tree, each label over its letters; drawn by `show_structure`, whose window is narrower and cuts off the last `P` |
| logic_desk_calculator | `~~(p∨~p).` gives `valid`, as printed; the title is `logic_calculator`, the close box on the left (page: right) |

RECONSTRUCTED: the syntax below each window's edge; ⊃E, inlI, inrI, comp,
conseq1, comp2, which the pages only name; the constructors' priorities, from
the printed parentheses. OURS: the names conseq2 and dn (cut off on the
page), the first leaf of the dynamic proof entered as an axiom, and `×` on
the ten-key 0.

Findings:

1. **`~~`.** The pages have `~(~(P∨~P))` and `~(~y=x`. The held (1992)
   unparser puts no parentheses about a prefix constructor under itself
   (BUP/bup.esp make_string/7 asks `1 < Pos`): `~~(P∨~P)`, `~~y=x`. A
   difference of version, not of our model.
2. **The assignment axiom.** The page prints `P(T){X:=T}P(X)`. The held version
   answers "This isn't an axiom/theorem.": its matcher needs the place named,
   `P(T/X){X:=T}P(X)` (PROOF/proof2.esp get_search_occ1/6). So written, it
   matches, and the TEMPLATE menu asks which occurrences are meant.
3. **The page's own `*`.** The joined line reads
   `<((z:=1;((x>0?;z:=x×z);x:=x-1))*;x=0?)>`: as written the `*` repeats `z:=1`
   too. The line above it (invar) has `*` on the loop's body, as the program
   needs.
4. **The held calculator had never compiled here.** Its symbol tables use the
   user's own characters (0x01xx, 0x02xx), which our reader took for two control
   bytes. OURS, fixed in `esplex.jis_decode`, `espc.jis_code` and
   `ref/psinative`: 10 refused predicates to 0.

## The run

`python3 -I psi/euod.py run [--png DIR] [--report]`, about 10 s.
`--report` writes no PNGs; run it again with `--png` for the screens.

| # | stage | what happens (screens checked by eye) |
|---|---|---|
| 1 | menu | the system menu, with EUODHILOS (OURS item, INSTALL 2) |
| 2 | euod | the LOGIC menu (TR-886 Figure 2) |
| 3 | new | `theory_name>` in the window INPUT (Figure 3) |
| 4 | name | `pred`; ras:THEORY>pred made; the functions menu `pred` (Figure 5) |
| 5 | syntax | "SYNTAX : pred" with save, make, test, structure, print, reshape, exit (held ras_syntax_pmacs_editor; p103/p109 show the same menu) |
| 6 | type_syntax | the p105 syntax typed (below) |
| 7 | save | `" saved "`; ras:THEORY>pred>syntax written |
| 8 | make | the held generator (BUP/bup.esp) writes `parser.esp`, `unparser.esp` and `fb.esp`. The held Librarian copy catalogues the three, and they are created: `" Generated "` |
| 9 | test | "Syntax_Test : pred", "Input an expression" (held ras_syntax_test) |
| 10 | expression | `A&(A>B)`; "Input its syntax" |
| 11 | all_syntax | an empty line: **`formula, formula1, formula2 ... success.`** |
| 12 | test_exit | `exit` ends the test loop |
| 13 | inference_rule | INFERENCE_RULE (two clicks, see below): the rule name menu, `** new **`, `** exit **` |
| 14 | rule_new | `** new **`: "INFERENCE_RULE:pred", with the held ifr_icon.font icons (arrows, pencil), its name, rule and condition panes a font cell high |
| 15 | rule_name | the name pane clicked, `>E` typed in the INPUT window: `name:>E` |
| 16 | premise1 | the rule pane clicked at the premise place, RETURN, `A` typed |
| 17 | premise2 | beside it, `A>B` |
| 18 | conclusion | below the bar, `B`: `A A>B` over `B` (p105's ⊃E) |
| 19 | rule_save | the save icon (the cylinder): `" saved "`; ras:THEORY>pred>inference_rule holds `>E` |
| 20 | sheet | PROOF: the proof name menu "PROOF:pred" (`** new **`, `** exit **`, `** work **`) |
| 21 | sheet_new | `** new **`: "SHEET_OF_THOUGHT:pred" with its icons and `sheet_1` |
| 22 | assume_a | a click in the sheet (the to-click), RETURN: the COMMAND menu; `assumption`, `A` typed: `[A]` numbered 1 |
| 23 | assume_ab | the same to the right: `[A>B]` numbered 2 |
| 24 | forward | the right button on `[A]` and on `[A>B]` (the from-clicks), RETURN: deduce_forward's rule menu: INFERENCE_RULE (`>E`), REWRITING_RULE, DERIVED_RULE, COMMAND (cancel, discharge, search_rule(input), search_rule, --call_prover--) |
| 25 | apply_rule | `>E` chosen: **`B` under the premises, with `(>E{1,2})`** (p107) |

**The end.** Every process waits for input
(`would suspend: no process is ready`) after the forward derivation.
The bar under the premises is short and the rule's name is drawn over
its right part; that is the held layout (PROOF/proof1.esp:498-521
calculate_line: the name starts at the node's width less its own), not
a stand-in's.

The route's input is OURS where nothing prints it: the click places
(read off the screens), the INPUT window clicked before typing (the
held editors read it with getl, ras_with_input_window), and a click that
selects the sheet again after the INPUT window (the first click on
another window only selects it, as observed for the function menu).

**Printing** (`--route print`, 2026-12-27). `print` in SYNTAX's menu runs
the held `hardcopy_use` (`DEF/def.esp:899-916`): current_buffer, then
saved_syntax, each a page with the text drawn twice as large. The held
file listing (`WFFED/wffed2.esp:1046-1125` kk_print, sent from the debugger,
OURS) prints the saved file with the
date, time, name and page number. Both go through the spooler
([`spooler.md`](spooler.md)). `hardcopy_use` counts its window in characters
and takes write_line/2 to end the line; both are models of `euod.py` for that
class alone (INFERENCE from its own arithmetic).

The syntax typed is the p105 example with these changes (each OURS or
INFERENCE):
- `⊃` is typed as `>`;
- `basic_formula` is given the two words `"A"` and `"B"`;
- the last rule and the `operator` line end in `.`, not `;`. The
  generator reads the file as two terms with gett/2: the rules, then
  the operator declaration (BUP/bup.esp:332-353, 529-541, 899).

### The route p107 (2026-12-27)

The syntax gets p107's letters C, D and E too (OURS: rows of
`basic_formula`), so that the last figure is run letter for letter. The
rules written are >E, &I (`A B / A&B`), and for the fragments, whose rules
p107 does not name, r1 (`B / C`) and r2 (`C D / E`) (names OURS). In the
rules the letters are constants: a metasymbol is a nonterminal named
`meta_*` (DB/db1.esp:816-818), which the slides' syntax does not show.

| p107 | what is done | the proof after it |
|---|---|---|
| 後ろ向き(上への)導出 | sheet_1: [A&B]; the arrow icon turned up; the from-click; RETURN; `&I` in the rule menu | `([A] [B]) /&I/ A&B` |
| 補間導出, from the conclusion | sheet_2: [A&B] from-clicked; RETURN; `search_rule(input)`; "Input expressions to be deduced>" A, B | the same: the held search finds `&I` |
| 補間導出, from the premises | sheet_3: the arrow down; [A] and [B] from-clicked; `search_rule(input)`; "conclusion expression>" A&B | the same |
| 証明断片, before | sheet_4: the two fragments derived | `([A] [A>B]) /r/ B` and `(([B]) /r1/ C [D]) /r2/ E` |
| Bで結合 | the to-click on [B], the from-click on B, the copy icon turned to move, RETURN | `((([A] [A>B]) /r/ B) /r1/ C [D]) /r2/ E`, one tree |
| Bで分離 | the from-click on B, the to-click left of the tree, RETURN | the two fragments again, [B] an assumption with a new number |

- p107's figure for 補間導出 has A, B and A&B on the sheet and
  規則を探索. The held program has that as `search_rule(input)`, in either
  direction (PROOF/proof2.esp:1049-1081, :1149-1167); both are run.
- 結合 and 分離 are the held execute_move/1 (proof2.esp:3200-3216):
  connect/4 unifies the root with the leaf, and delete_tree/4 leaves the
  leaf as an assumption. The archive also holds a class with
  connect_same_wff/2 and separate_proof/2 (prf_with_proof_manipulator),
  but the held prf_editor has it commented out (proof1.esp:1160), so it
  is not what the 1992 program ran.

## FINDINGS

1. **The top-level class `euodhilos` is lost.** Also lost: `ras_text_utility`,
   `ras_with_input_window` and `kk_qsort`. Each is sent to by held code
   and defined nowhere in the archive. All four are in `psi/euod_esp/`
   (labels at each).
2. **Three held-source defects are repaired in memory** (euod.py
   REPAIRS, each a missing character):
   - DEF/def.esp:97 `end` → `end.` (without it the next class,
     ras_with_font_key_assignment, was swallowed);
   - DEF/def.esp:887 a missing `,` after `!`;
   - WFFED/wffed2.esp:1652 the same.
   The "1 dropped" that remains is three editor stamp lines in
   WFFED/wffed1.esp (`>sys>user>kaoru>k_key_t.esp.17, 13-Feb-87 ...`,
   lines 601, 659 and 1523). The classes after them compile.
3. **The PSI-II font layout (MEASURED on the four held fonts, which
   account for their sizes exactly).**
   - Header: 16 32-bit words. w2 is the number of records in strip A,
     w3 strip A's width, w4 the rows, w5 the number of records in
     strip B, w6 strip B's width.
   - Then 8-word records (code, x, y, w, h, bias, 0, 0), then strip A's
     rows, then strip B's.
   - `euod.f822_of` converts this layout to f822.
4. **`syntax..`.** The generator reads the theory's syntax as
   `ras:THEORY>Name>syntax..` (bup.esp:376, def.esp:792), but it is
   saved as `syntax` (db1.esp:1180). TR-524 PDF p9 (PRINTED): "If only
   an identifier and an extension are specified in opening a file, its
   latest version is retrieved". So `syntax..` is the identifier with
   an empty extension and version, the latest version (INFERENCE).
   kl0's fs_walk reads `x..` as a name of its own.
   - `euod.dotted_names` wraps fs_walk for this session only (OURS).
   - It belongs in kl0.py, which was another agent's file; see open
     decision 2.
5. **The generator writes its classes with putt/2.** Each clause is
   written as the postfix term `{(;),Clause}`, and each class name is
   quoted (`class 'pred_parser' has`). Its class texts are string
   literals that run over lines. Three shared readers and writers took
   none of these; each now does (below).
6. **The marker type `reverse`.** The held set_marker_type/3 callers
   use `box` and `reverse`. TM-125 p17 lists box and line, so
   `reverse` comes from a SIMPOS later than TM-125's 1.0.

## Stand-ins and models added or changed

### New

- `standin/messenger.esp`: show/2,3, confirm/2,3 (INFERENCE from 86+
  held sends; one window, kept in a class slot, OURS).
- `standin/port_set.esp`: a stream_set; receive/2 is get/2
  (INFERENCE).
- `standin/standard_window.esp`: essential_window's nature list
  (INFERENCE, as standard_temporary_window).
- `euod_esp/euodhilos.esp`: euodhilos, euodhilos_theory
  (RECONSTRUCTED-FROM-MANUAL, TR-886 since 2026-12-28).
- `euod_esp/ras_text_utility.esp`, `euod_esp/ras_with_input_window.esp`
  (INFERENCE from the held callers).
- `euod_esp/kk_qsort.esp`: an empty class. quick_sort/3 is the Python
  model `euod.quick_sort`: ascending by character codes, duplicates
  kept (INFERENCE; the order is OURS).
- Python models in `euod.py`, OURS:
  - `euodhilos_theory directory/2`, `make_theory_directory/2`, and since
    2026-12-28 `defined/3`, `copy_theory/4`, `rename_theory/3`, `delete_theory/2`;
  - `dotted_names`.
- Python models in `simpos_files.py`:
  - `directory find_with_wildcard/3`;
  - class `delete/3` (delete/4's body factored into
    `class_delete_path`; delete/4 is unchanged);
  - class `rename/5` (INFERENCE; the last two arguments are left
    unbound, OURS).

### 2026-12-27 (the route p107)

- `euod_esp/ras_with_input_window.esp`: ask_what_multi/3 (INFERENCE from
  its one held caller, proof2.esp:1151: a list of lines under one prompt;
  an empty line ends it, OURS). It was a missing method of the lost class.
- `standin/as_markers.esp`: reshape_marker/7 takes its place and size in
  the window's inside units, as both held callers give them. Before, the
  sheet's click markers were a few dots at its top left; now they lie on
  the formulas (euod_24_forward re-rendered).

### New 2026-12-26 (the rule editor and the sheet of thought)

- `standin/standard_popup_superior_window.esp`,
  `standard_temporary_scrolling_menu.esp`,
  `standard_popup_scrolling_menu.esp`,
  `standard_popup_multi_select_scrolling_menu.esp`: nature lists only
  (INFERENCE; USAGE PROOF/proof2.esp:81, :3332, :2782, :30, :4694;
  proof1.esp:84). The last three are cbcdss's and sme's since the merge of
  2026-12-27 (richer: scrolling, several items chosen); the session draws
  the same dots with them.
- `euod_esp/euodhilos.esp`: `command(sheet_of_thought, Obj)` creates the
  prf_editor, sends `activate_proof_name_menu(E, 0)` and starts its
  process (INFERENCE: the editor's port set is empty, and nothing held
  sends activate_proof_name_menu/2; proof2.esp:3476, 3558-3576). Without
  it the editor's receive loop spins on an empty port set.
- Models in `euod.py`:
  - `symbolizer get_atom/3` as kl0's enter_atom (PRINTED
    program-e.tex:6748-6753 get_atom; the failing branch not modelled,
    INFERENCE);
  - `process get_package/2` answers login.com's package `euodhilos`
    (INFERENCE: the stand-in login does not read login.com's
    `package :-` line; without it the generated unparser, catalogued into
    `user`, named simpos##unparser_algorithm);
  - `two_three_tree` (the shared `psi/two_three_tree.py`, as KWIC and
    CIL install it): the sheet's rule index, proof2.esp:1203-1209.
- Class switches set by `euod.py` install, off for every other run:
  - `basic_window font_cell_units`: a `dots` window's inside units are
    its font's cell (TM-115's font_13 cell unit; window.md's version
    table), so the rule window's panes are a line high, not 1-2 dots
    (ruled1.esp:710-716), and the sheet draws its proof rows in cells
    (proof1.esp:392-394, 536). INFERENCE.
  - `basic_window right_button`: the right button on a window that binds
    nothing to it is that window's input `mouse#r` (TM-125 p18 2); the
    rule editor and the sheet bind it to the from-click (ruled1.esp:987,
    proof1.esp:1120). INFERENCE.

### Changed (additive)

- 2026-12-26:
  - `as_superior`: read_with_code/4 (`{Source, Data, Code, _, _}` from
    the buffer; INFERENCE, USAGE RULED/ruled1.esp:855, kwic-esp
    inEditor1.esp:120, kwMan.esp:163).
  - `list`: add_after/3, add_before/3, remove_at/3 (PRINTED TR-056
    pp7-8 for selectors and argument order; failing when no element is
    at N, INFERENCE).
  - `list_tap`: get_except_void/2 (as get/2; INTERPOLATED, USAGE
    db1.esp:519-526, db3.esp:66, :253).
  - `as_menu`: retrieve_all_strings/2 (the items' strings; INFERENCE,
    USAGE def.esp:2394-2398).
  - `as_markers`: get_marker_type/3, reshape_marker/7 (INFERENCE, USAGE
    proof1.esp:395-397, wffed1.esp:2232-2236).
  - `labeled_sash`: get_title/2, the converse of set_title/2 (INFERENCE,
    USAGE proof2.esp:146, :3256).
  - `essential_window`: get_inside_size/3 in cells under
    font_cell_units (above).

- `set`: put_contents/2, in/2.
- `monogyny_hash_index`: put_contents_with_key/2.
- `operator_pool`: remove_operator/3.
- `as_message`: class create/2.
- `standard_editor`: `meta#"<"` bound to goto_beginning.
- `as_markers`: set_marker_type/3 (TM-125 p17), and the type `reverse`
  (drawn as the whole rectangle inverted, OURS).
- `espc.py`:
  - `keypad#"c"`, `meta#"c"` and `control_meta#"c"` are constants
    (0x8200, 0x8300, 0x8400 + the code; the values were OURS until 2026-12-30, now PRINTED, TM-388 App. E: keypad and meta ASCII | 0x80, control_meta (ASCII & 0x1F) | 0x80);
  - a newline inside a string literal is code 10 (INFERENCE).
- `asm/simpos_census/esplex.py`: `(|)` is an atom, as `(,)` is.
- `esp_reader.py`: CLASS_HEAD takes a quoted class name.
- `simpos_files.unparse`: a postfix operator term is written `X;`.

## Open decisions (recommendation first)

1. **The reconstructed top level.** Done 2026-12-28 from TR-886 (above).
2. **`syntax..` in kl0.py fs_walk.** Recommended: move
   `euod.dotted_names` into kl0.py's fs_walk, as TR-524 p9 reads.
   kl0.py was another agent's file, so the wrapper is session-scoped.
3. **`read_with_code/4`.** Done 2026-12-26 (as_superior.esp, from its
   three held callers; cbcdss, 2026-12-27, stood it in the same way).
5. **login.com's package line.** The stand-in login does not read
   `package :- X .`; EUODHILOS answers it with a session model.
   Recommended: have the login stand-in set the process's package from
   login.com for every session (it moves no other run that does not
   catalogue classes, but it is a shared change). Note: the model sits
   in kl0's module-wide SIMPOS_MODELS, so it also answers for any machine
   built later in the same Python process (the tests run euod.py in a
   child process; nothing else shares one with it today).
7. **The four new session switches (2026-12-28)**: line_first (putl/2 begins a
   line, pmacs_window.esp), later_menus (basic_window.esp), middle_button,
   keep_margins. They follow a 1994 manual (SIMPOS II A20) and EUODHILOS's own
   arithmetic; other programs' screens were pinned without them. Recommended:
   per-session, as the two before.
6. **The two class switches.** Owner decision 2026-12-27: they stay
   per-session as they are. font_cell_units and right_button are
   per-session because turning them on for every run moves other apps'
   screens (font_cell_units for every window blanked Pmacs's SYNTAX
   pane). Recommended: keep them per-session until the window system's
   unit rule (TM-115 vs TM-125) is settled for every app.
   Since 2026-12-27 every window that is no menu gets `mouse#r` (cbcdss);
   right_button now only makes the click take the keys too.
4. **The keypad#/meta# values.** They are OURS, chosen only to be
   distinct from key codes. Recommended: keep them until a held table
   gives the real values.

**Owner, 2026-12-27 (standing answer, "do recommended"):** the recommended
option on each. 1, 4 and 6 are how it is now; 2 (`euod.dotted_names` into
kl0.py's fs_walk) and 5 (the login stand-in reads login.com's `package`
line for every session) are not made yet.

Also noted, not driven:
- The typed syntax is saved correctly, but the SYNTAX pane stayed blank
  (euod_6 and euod_7 had the same dots as euod_5). Fixed 2026-12-14:
  pmacs_window refresh/1 drew the window's first buffer, not the one the
  editor visits (`../docs/simpos/subsystems/pmacs.md` §9.6 (d)). The
  pane now shows the syntax; euod_6 onwards were drawn again.
- The function menu needs two clicks once another window has been
  used. The first click selects the window (OURS, as observed).
- The rule name menu is drawn narrower than its items. Its size comes
  from the held ras_window_utility.

## Screens

`docs/simpos/screens/`, all drawn again 2026-12-28 (the menus, INPUT, the
sheet's foot): `euod_1_menu.png` ... `euod_25_apply_rule.png` (route `start`,
the table above); `euod_26_back_menu` ... `35_separated` (route `p107`); new:
`euod_guide_1_f15` ... `12_mylogic` (TR-886 Figures 15, 17, 25, 29, 31, 35, the
theorem menu, WHICH?, 38, 40), `euod_mylogic_1_f67` ... `5_f75` (Figures 67, 69,
73-75), `euod_types_1_def` ... `4_def3` (TR-748, TM-673), `euod_tools_1_structure`
... `4_invalid` (the formula tree, the software keyboard, the calculator).
FGCS'88 6A (2026-12-27): euod_36_intu_type_proof, 37_wff_tree,
38_soft_keyboard, 39_calculator_valid, 40_hoare_proof, 41_dynamic_proof.

## Pins moved (2026-12-10, on this branch)

- `psi/test_euod.py`: new.
- esp_census (apps_plan §1 E5, `docs/esp_census.md`). Every move is
  from this change:
  - **SIMPOS provided** +3 distinct (150 → 153; missing 184 → 181):
    messenger, port_set and standard_window are new stand-ins. They
    move euod (18 → 15 missing), cil, fuzclust, gog-esp, kappa2,
    kwic-esp, utter and the PIMOS rows that name them.
  - **refused** 3440 → 3307: string literals that run over lines
    (kappa2 916 → 869, cal-esp, kwic-esp, cil, gog_kl1 ...) and the
    keypad#/meta# constants (euod 68 → 41).
  - **dropped** 264 → 260: the esplex `(|)` atom (euod 6 → 4, cil,
    kwic-esp).
  - **built-ins lacking** 236 → 234, and **no method** down in euod,
    cil and gog-esp: the new set and directory methods. fuzclust's
    no-method count rises 3 → 4: a send to a newly provided class that
    lacks the method.
- `psi/test_csp.py`: 10,996 → 10,997 rows, refused 5,739 → 5,740,
  artefact 5,485 → 5,486. Compared row by row against e6efcefe (with
  variable names normalised), there is one row more and no row changed
  or gone: the new as_markers set_marker_type/3, inherited by
  csp_boot_redio_back_window. It is refused (unbound receiver), as that
  window's draw_marker/2 rows are.
- `psi/test_esp_census.py` test_simpos_qualified: aligndp's example
  missing class was standard_window, which is now provided. The
  example is now font_13.
- `psi/test_espc.py`:
  - test_fep_census 860 / 268 / 459 → 860 / 269 / 458, and
    test_step3f_census_recipes 918 / 292 / 377 → 918 / 293 / 376.
    Compared row by row against e6efcefe, one row changed and none is
    new: remote_pimfep_executor message/3 used to be refused at
    messenger show/2 (class not loaded). It now fails past the
    stand-in.
  - test_kappa2 19,724 / 2,000 → 19,770 / 2,011 compared / exact. Row
    by row: the refusal causes "character" 20 → 0 (newlines in strings)
    and "meta#" 2 → 0. 46 rows leave refused, and no exact row is lost.
  - test_compiled_whole: messenger, port_set and standard_window
    added.
  - test_methods_labelled: per-method labels added to messenger,
    port_set and as_message create/2.
- `psi/test_gog_esp.py` test_compile: 17 → 11 refused. The keypad#
  refusal and the five locals that called it are gone.
- `psi/test_mendels.py` Menus: the test's recorder class `messenger`
  now replaces the stand-in on its own machine (before, it was "loaded
  twice").
- After merging master 220bcd2c (kl0's illegal_input trap), the pins
  were compared row by row with master and only the two rows above
  differ:
  - test_csp: 10,997 rows, 3,858 / 1,369 / 5,709, exception 32;
  - FEP census: 860 / 269 / 457, exception 17;
  - step3f: 918 / 293 / 375, exception 17.
  The full suite then passed on 9b654430, with the 21 expected FAIL
  lines.
- run_everything: the E:euod row (NOT-RUN → PARTIAL). gaps: the
  APP-E:euod row and standin_audit.tsv (regenerated).

## Injections

**Integration round 5 (2026-12-29), OBSERVED:** the table is the union of
master's (FGCS'88 demo 6A routes) and the cloud's (TR-886 top level). The
cloud's `calculator_clicks_not_read` and `user_font_row_refused` went with
the code the merge dropped (the OURS calculator item, the USER_ROW regex).
The first run on the merged tree ran 76: 73 caught, 3 not. Two of the three
planted against duplicate mechanisms whose twin still delivered the
behaviour: master's `own_middle` ADDITION (the cloud's `middle_button`
switch, TR-886 folios 18 and 47, delivers `m`/`mm`) and master's
disable_abort_key/disable_help_key model loop (basic_window.esp holds them).
Those two mechanisms and their injections (`middle_button_not_owned`,
`abort_key_model_missing`) were removed. The third, `abort_key_selector_missing`,
is caught once the loop is gone. A re-run of the changed rows
(`~/pim-suites/round5/euod_inject.log`, `euod_inject2.log`) leaves **74
injections, all caught**, and every `expect` set in
`tools/injections/euod.json` equals the observed failed set (checked row by
row against both logs). The earlier history follows.

`python3 tools/inject_run.py tools/injections/euod.json`: **46
injections, all caught** (OBSERVED 2026-12-27, the whole table re-run on
the merged tree; 23 from 2026-12-10, 17 from 2026-12-26, 6 new for p107).
The failed set is in the JSON's `expect` for each. Whatever stops the route
before the sheet now fails the four p107 tests as well (test_backward,
test_interpolation, test_join_and_separate, test_screens). Three injections
were rewritten because the merge had made them harmless: hash_index has a
put_contents_with_key/2 of its own now, which a missing one falls back to
(the injection takes out both), a right click is delivered to every window since cbcdss
(right_click_not_delivered replaces right_button_off), and the popup
scrolling menu names its natures itself. In short:
- the route (`test_route`, `test_sheet_of_thought`, and
  `test_theory_files` where the run stops before the rule is saved)
  catches every model, switch, stand-in method and reconstruction; the
  2026-12-10 ones now also fail `test_sheet_of_thought` (the run stops
  before the sheet);
- the ones that act only on the sheet of thought (right_button,
  default_package, two_three_tree, retrieve_all_strings, the markers,
  get_title, the sheet's cell size, the popup menu's nature) fail
  `test_route` and `test_sheet_of_thought` but not `test_theory_files`:
  the rule is saved before them;
- two route injections check the result, not a stop: the rule's
  conclusion typed `A` (route_conclusion_a) and the second from-click
  dropped (route_second_from_click_dropped) each fail `test_route` and
  `test_sheet_of_thought`;
- the units catch set, operator_pool, monogyny_hash_index, messenger,
  the markers, espc, the reader and putt;
- `standard_window_without_markers` is caught by the unit only. The
  route's marker sends go to an essential_window.
