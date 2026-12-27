# Reconstruction survey: the programs named but not held, graded by their documentation

Written 2026-12-12. The owner's standing goal (`tools/agent_rules.md`, "The
goal: everything documented, working", 2026-12-12) makes "not held" a
reason to reconstruct, not to stop. This file sorts every program that the
held context names but whose code we do not hold by how much held
documentation describes it, so that the reconstructible ones become plan
rows. A docs and research job: no application code was written.

Inputs:
- the 70 CITED-ONLY rows of `named_not_held.md` §4 as master had them
  (two of them turned out to be held in print, §2);
- the ACQUIRE rows of `gaps.md` from `recreation_plan.md` §3: S15, S17,
  S18, S20, S22, E3, A3-A6, and M2, M5, O3 for completeness;
- the partly held IFS programs helic2, rodin, quixote and qxt_motif.

`tools/gaps.py` reads §3 below: grade A or B makes a RECONSTRUCT row in the
register's "reconstruction" track (or, for a recreation entry, needs its
verdict to be recreatable or partial); C and D stay ACQUIRE.

## 1. Method, and the grades

**Search by content.** Every name was searched, with its Japanese name
where it has one, in:
- the three-engine OCR of the 1,611 held PDFs (`tools/ocr_grep.py`; TRs,
  TMs, FGCS proceedings and demo sheets, IPSJ papers, the ICOT symposium
  slides, journals, theses), one regex per program, all engines;
- the members of every held archive, full text, every name (a sweep this
  session: 392 top-level archives, 42,652 members, 113 nested archives,
  5 zip, 1 lzh opened; decoded as EUC-JP, Shift-JIS, ISO-2022-JP, UTF-8,
  UTF-16 and latin-1), the IFS abstract pages and `ifs/INFO`, `lit/web/`,
  `docs/simpos/` and `psi/readme/`. Not opened: two BinHex/StuffIt Mac
  archives in `icot-other/pub/cuprolog/`, the `.sit.hqx` manuals inside
  IFS consort and desq, 23 MS-compressed setup files in `H10-01.zip`.
  Text inside PS/DVI/PDF members is fragmented, so phrases there can be
  missed. No CITED-ONLY program was found in an archive; the component
  and fragment hits are in the rows;
- the pim docs that already read some of these reports
  (`simpos/subsystems/notes/trtm_progsys.md`, `notes/tm115.md`,
  `notes/video.md`, `psi1_microassembler.md`, `icot_databases.md`).

A hit is a lead; each grade below rests on pages opened in this session
(READ), cited by PDF page. The page reading used the Vision OCR text of
the page; figure contents were not checked on the image unless said.

**Grades.**
- **A**: a manual or user guide, with commands, screens or examples enough
  to rebuild its documented behaviour.
- **B**: a paper or report with an algorithm, examples or figures enough
  for a reduced but faithful reconstruction.
- **C**: a held text describes its purpose (beyond its report title).
- **D**: a name (and its report titles) only.
- **HELD-AFTER-ALL**: the program itself is held after all (here: printed
  whole in a held report).

**Reports not on disk.** As first written, this paragraph said 104 of
141 naming reports were not on disk; that figure does not reproduce.
`named_not_held.md` §4 as master had it names 125 distinct TR/TM numbers
for the 70 CITED-ONLY systems, 17 starred as on disk. The other 108 were
fetched on 2026-12-12 (§8): 106 are now on disk (105 fetched, TM-475
already held from the SAM search), and 2 are not in the archive. The
rows below were re-graded from them the same day (§8).

## 2. Held after all

Two of the 70 CITED-ONLY systems are printed whole in reports we hold.
Neither ran on the PSI or the PIM, so neither is a target of this
environment; each is recorded, and `named_not_held.md` is corrected.

- **Drawing-support program (作図支援プログラム), TM-066** (J. Tsuji,
  1984-04). `lit/trtm/tm0066.pdf` (35 pages, READ): pp. 2-13 the user's
  manual of a **LISP Machine** drawing program for transparencies
  (`(load '>tsuji>ohp)`, 31 numbered menu items from CREATE LINE to
  LOAD MULTIPLE SHEETS, sample sheets), pp. 15-35 the printed source
  listings `ICOT:>tsuji>ohp-system.lisp.40` (19 pages, dated 7/05/84) and
  `ohp.lisp.17`. Platform: Symbolics LISP Machine.
- **GP-PRO (graphics display library), TM-025** (H. Shimizu, 1983-08).
  `lit/trtm/tm0025.pdf` (195 pages, READ): a reference manual of a
  Prolog package driving the SEILLAC-3 graphics display (pp. 3-169: data
  types, every command with its Prolog form), and appendix 3 (pp. 171-195)
  "GP-PROリスト", the package's printed Prolog source. Platform: DEC-10
  Prolog and a SEILLAC-3.

Five more were found on 2026-12-12 in the reports fetched for this
survey (§8). Three are KL1 or GHC programs, so unlike the two above they
are targets of this environment: transcribing and running them is BUILD
work, not reconstruction (an open item for the register, §7).

- **KL1 meta-library, TM-976** (越村, 藤田, 長谷川, 1991-01).
  `lit/trtm/tm0976.pdf` (64 pages, READ on the image): pp. 2-6
  "メタライブラリ・マニュアル" (`meta#match`, `oneway_unify`, `unify_oc`,
  `unify`, `copy_term`, `shallow`, `freeze`, the object database, term
  conversion for I/O); p. 7 the simple compiler's commands; appendix B
  pp. 7-34 an OR-parallel Prolog interpreter and a Model Elimination
  prover built on it, with sessions; appendix C pp. 34-63 the library's
  source: C.1 the structure-copy version, C.2 the structure-sharing
  version, C.3 other programs, C.4 the macro expander and the standard
  macros. Platform: PIMOS 2.1 or later (p. 3).
- **A Collection of KL1 Programs, Part 1, TM-311** (S. Takagi ed.,
  1987-11). `lit/trtm/tm0311.pdf` (106 pages, READ): "All the source
  programs as well as brief documentation for each are included" (p. 2);
  15 programs (p. 3), among them four best-path variants (also for
  `REC-A6`); p. 8 on the image is bestpath's documentation, followed by
  its source. Platform: KL1-GHC on the DEC-2065, a few on the Multi-PSI.
- **GHC processor in Prolog and GHC benchmark programs, TM-439** (Takagi,
  Ueda, Chikayama, 1988-01). `lit/trtm/tm0439.pdf` (131 pages, READ):
  "Complete source programs of GHC in Prolog and small programs in GHC
  are listed in the appendix" (p. 3), 11 programs with execution samples;
  p. 100 on the image is the processor's I/O code. TM-366 (54 pages)
  prints the processor again (appendix 2) with its user's guide
  (appendix 1). Platform: GHC 1.9 on SICStus or Quintus Prolog.
- **TOEST, TM-451** (E. Tick, K. Susaki, 1988-01): a Prolog benchmark,
  printed in §6 "Source Program Listing" from p. 13 (Takizuka's
  Prolog-to-ESP translator, v0.4). Off-platform (DEC-10, Quintus,
  SICStus Prolog).
- **"EPS", TM-594**: not a program. `lit/trtm/tm0594.pdf` p. 2 (READ on
  the image) is "2-3) ESP ... ESP (Extended Self-contained Prolog)";
  `TMlist.html` misprints the title as 「EPS」. ESP is the held stack.

The partly held programs, re-checked:
- **quixote (IFS 11) and qxt_motif (IFS 83)**: the parts recorded as
  missing are held. `kbms-clp/pimos/quixote.tar.gz` holds the UNIX client
  as source, `src/QF/` (128 `.c`, 50 `.h`, 17 GNU Emacs `.el` files, its
  READMEs) beside the KL1 server; its README is "Quixote (Ver.III: June 1,
  1993)", "Quixote client on UNIX with C, X-Window(X11R5), and GNU-Emacs".
  qxt_motif's INSTALL asks for "Quixote(Ver.III)" on UNIX and PIMOS and
  `load("quixote.sav")`: that `.sav` is what IFS 11's server builds. So
  both are BUILD (a host build of the client, or a stub of its protocol),
  not reconstructions. `docs/ifs_apps.md` (from `ref/pimm/ifs_rows.py`)
  still says "quixote.sav, not held": left for that file's owner (§7).
  Since 2026-12-27 QUIXOTE runs, with a stub client (`psi/readme/quixote.md`).
- **rodin (IFS 70)**: only the saved image `rodin.sav` is damaged (4 of
  111 modules recovered, `archive_search_notes.md`); the source is held
  and compiles (`ifs_apps.md`: it stops on "heap full" while compiling).
  BUILD, not a reconstruction.
- **helic2 (IFS 54)**: about 390 of the 590 files its README lists are
  missing (`ifs_apps.md`). The later **new HELIC-II, IFS 100**, is held
  whole (`exper-apps/klic/helic2/`: `cui/`, `gui/`, `drs/`, a beginner's
  guide `beginer-j` and `FAQ-J`; abstract 100: PIMOS/UNIX, KLIC, KL1, 20
  MB). Grade **B** for the missing parts: rebuild them from IFS 100's
  counterparts where the module names match (DERIVED) and from the HELIC-II
  papers (92eRERR-7). The row stays `APP-S:helic2` (BUILD, NEEDS-OTHER).
  **CHECKED 2026-12-27: IFS 100 shares no source file with IFS 54 and
  recovers nothing.** What the English system loads was built again from IFS
  54's own source instead, and it runs (`psi/readme/helic2.md`).

## 3. The table

Key: `NNH: <name>` is a CITED-ONLY row of `named_not_held.md` §4 (the name
exactly as there); `REC-*` a recreation entry; `APP-*` an application row;
`HELD: <name>` held after all. Register row: the gap row that carries it
(`RCN-*` rows are made by `tools/gaps.py` from this table; NNH means the
generated `NNH-nn` ACQUIRE row). Evidence pages are PDF pages; paths are
under `docs/nonlocal/lit/` unless said.

| Key | Register row | Grade | Program | Platform | Evidence | Dependencies | Size | Oracle |
|---|---|---|---|---|---|---|---|---|
| `NNH: PSI font editor` | `REC-S19` | **A** | PSI font editor | SIMPOS / ESP | TM-112 `trtm/tm0112.pdf` (25 pp.): user guide, starting, "first trip", loading and saving fonts, command reference of every menu (pp. 8-25); TM-115 `tm0115.pdf` (119 pp.): implementation notes, screens (`notes/tm115.md`) | the `.font` format (decoded, f822), window bitmap methods, `psdpim/FONT.DIR` fonts | not stated | TM-112's menus and dialogues; the held fonts read back and rewritten byte-equal |
| `NNH: PSI graphics tool` | `RCN-graphics_tool` | **A** | PSI graphics tool (PSI図形ツール) | SIMPOS / ESP | TM-785 `trtm/tm0785.pdf` (40 pp.): p. 3 install through the Librarian (`fdd("drawing.com")`, the error menu); pp. 4-24 manual: drawing and image programs, menus Fig. 2-1 to 2-16, figure kinds, colours, edit and save/load formats; pp. 25-40 the drawing-class generator utility and a printed generated ESP program | Librarian install path (S1), window graphics methods (`as_graphics`), fonts, file system | not stated | the printed generated program (pp. 28-40) for its data; the menu figures |
| `NNH: Formula editor (論理式エディタ)` | `RCN-formula_editor` | **A** | Formula editor (論理式エディタ) for the CAP proof system | other (M-Prolog) | TR-171 `trtm/tr0171.pdf` (11 pp.): command set (display, replace, exchange, insert_a/b, delete, move, locate, symbol_information, end, quit; pp. 4-7) and an appendix session proving a program property (pp. 8-11) | a Prolog term reader and writer; port to ESP on SIMPOS (INFERENCE) | not stated | the appendix session (commands and printed formulas) |
| `NNH: SEMACS (structure editor)` | `RCN-semacs` | **A** | SEMACS, syntax-directed extension of Pmacs | SIMPOS / ESP | **BUILT 2026-12-27** (`psi/readme/semacs.md`): on our Pmacs, both modes, all commands but `print`, the worked examples of pp. 23-31 and Figs. 3-2, 4-2, 5-1, 5-7 match; from TM-784 `trtm/tm0784.pdf` (57 pp., READ, p. 33 on the image): p. 3 install from floppy through the Librarian (`load_package_template("semacs.>fd0>semacs.ptf")`, the Erase-existing menu), package checks; the user's description of the modes, grammar files and commands (pp. 7-45: tree-moving commands C-a, C-p, C-n, M-n, C-b, C-f, M-b, M-f with their effects, p. 33), screens (pp. 9, 28, 30, 46, 47); TM-639 `trtm/tm0639.pdf` (9 pp.): grammar notation, commands, 64 classes / 7,000 lines; IPSJ `ipsj/22404_IPSJ-SE88063003.pdf`; FGCS'88 `88eRandD-4.pdf` p. 8; demo sheet `88jDEMO05a.pdf` p. 3 | Pmacs (S3, done), the Librarian (S1), a grammar reader | 157 classes, about 21,300 lines, 64 and 7,000 of them its own beside Pmacs's 93 and 14,300 (TM-639 p. 8) | TM-784's command descriptions and screens; TM-639's if-statement grammar |
| `NNH: PROTON (expert-system tool)` | `RCN-proton` | **B** | PROTON, expert-system tool | SIMPOS / ESP | **BUILT 2026-12-27** (`psi/readme/proton.md`): the printed ESP token for token, TM-189's menus line for line, the farmer program run; from TR-226 `trtm/tr0226.pdf` (21 pp.): frames, inheritance, attached procedures, knowledge sources and metarules, KS description format (Fig. 6, p. 10), FC/BC inference (pp. 11-13), debugging facilities (pp. 14-16), a sample knowledge base (farmer problem, pp. 18-21); TR-281 (16 pp.): rules translated to ESP (pp. 11-12), two applications; TR-227 (5 pp.); TM-189 (IPSJ 5K-1..4) | ESP classes, a rule-to-ESP translator | not stated | the sample KB's run; TR-281's translated ESP example (p. 11) |
| `NNH: Coordinator (kernel of the PSI programming system)` | `RCN-coordinator` | **B** | Coordinator (1984 design) | SIMPOS / ESP | **BUILT 2026-12-27** (`psi/readme/coordinator.md`): Fig. 2's printed table, the experts, the eleven meta-commands; from TR-061 `trtm/tr0061.pdf` (13 pp.): experts, `e_program`, `e_window` with a translation table, the whiteboard, commands (lull, arouse, ...; pp. 6-8), class diagrams (pp. 12-13); the held SIMPOS later calls `#coordinator` (IFS 19, 32, 47, 58, 69) | the stand-in `psi/standin/coordinator.esp` | not stated | TR-061's command list and class diagram; the IFS call sites |
| `NNH: PHI (distributed deductive database)` | `RCN-phi` | **B** | KBMS PHI, deductive database | SIMPOS / ESP | BUILT 2026-12-27, `recon/phi/` (RECONSTRUCTED-FROM-MANUAL; KL1 on PIMOS; every transformation TR-716 and TM-255 print matches; not the distributed part). TR-716 (9 pp.): query processing, HCT/P by partial evaluation, restrictors, DBML commands, worked examples (pp. 4-7), response times (p. 8); TR-280 (distributed query processing), TR-293 (superimposed codes), TM-174, TM-292; fetched 2026-12-12: TM-255 `trtm/tm0255.pdf` (11 pp.): the query-processing model, its algorithm and execution examples (pp. 7-9); TR-299 (9 pp.): the distributed KBMS. Still no manual: B | a relational engine with DBML-like operations | not stated | TR-716's transformed queries; the response-time figure (shape) |
| `NNH: Time Warp router (parallel gridless wiring)` | `RCN-timewarp_router` | **B** | Time Warp LSI router | PIMOS / KL1 (INFERENCE) | BUILT 2026-12-27, `recon/timewarp_router/` (RECONSTRUCTED-FROM-MANUAL; KL1 on PIMOS, 1-4 PEs; TR-805 Fig. 2 and TR-830 Figs. 8-10 match). FGCS'94 workshop `fgcs/1994/FGCS94jp-work6/94jLOGS1.pdf` (8 pp.): the Time Warp router, conflicts between concurrently routed nets (pp. 6-7), experiments; FGCS'92 `92ePVCK-1.pdf` (11 pp.): LSI-CAD on the PIM, lookahead routing on concurrent objects; fetched 2026-12-12: TR-805 `trtm/tr0805.pdf` (9 pp.), TR-830 (11 pp.): the router, its algorithm and experiments; TM-1250 (5 pp.). No manual: B | held IFS 59 Time Warp simulator, IFS 58 router | not stated | the papers' experiment tables (reduced: same method, our nets) |
| `NNH: MASCOT (protein multiple alignment)` | `RCN-mascot` | **B** | MASCOT multiple alignment | PIMOS / KL1 (Multi-PSI, 92eRERR-7 p. 6) | BUILT 2026-12-27, `recon/mascot/` (RECONSTRUCTED-FROM-MANUAL, on held IFS 55, 56, 76; TR-728 Figs. 2 and 3 match, Fig. 4 not column for column). FGCS'92 `92eRERR-7.pdf` p. 6-7: clustering, tree, DP alignment per cluster, KL1 on the Multi-PSI, Fig. 10; fetched 2026-12-12: TR-725 `trtm/tr0725.pdf` (10 pp.), TR-728 (14 pp.): the 3-way DP alignment system, its algorithm and examples. No manual: B | held IFS 55 `aligndp` (3-D DP), IFS 76 `editalign` | not stated | Fig. 10's pipeline; aligndp's own outputs |
| `HELD: KL1 meta library (メタライブラリ)` | - | HELD-AFTER-ALL | KL1 meta-library | PIMOS / KL1 (TM-976 p. 3: PIMOS 2.1 macro feature) | TM-976 `trtm/tm0976.pdf` (64 pp., READ on the image): pp. 2-6 "メタライブラリ・マニュアル" (meta#match, oneway_unify, unify_oc, unify, copy_term, shallow, freeze, the object database, term conversion for I/O), p. 7 Table 1 the simple compiler's commands, appendix B pp. 7-34 two programs using it with sessions (an OR-parallel Prolog interpreter, a Model Elimination prover: "16814 reductions"), appendix C pp. 34-63 the library's source: C.1 structure-copy, C.2 structure-sharing, C.3 other programs, C.4 the macro expander and standard macros; earlier: `92eRERR-5.pdf` p. 3, 7 | PIMOS macro preprocessing, KL1 vectors | about 30 printed pages | appendix B's sessions (reduction counts are machine-specific: shape only) |
| `NNH: VISTA (parallel-program transformation and visualisation)` | `RCN-vista` | **B** | VISTA, reduction-tree visualiser | other (X Windows; FGHC traces from Panda) | FGCS'92 `92ePROE-1.pdf` (9 pp., E. Tick): the condensed reduction-tree layout algorithm and its figures; the held PIMOS compiler emits "debugging information for VISTA" (`pimos.tar.Z` `compiler/com3.kl1`, `depend.kl1`); fetched 2026-12-12: TR-464 `trtm/tr0464.pdf` (9 pp.): VISTA's visualisation techniques, commands (pp. 2, 6), a screen (p. 4). No manual: B | a trace of a KL1 run (our pimm traces could feed it) | not stated | the paper's figures for its benchmarks (shape) |
| `NNH: General-purpose microprogram assembler, PSI port` | `RCN-microassembler` | **B** | general-purpose microprogram assembler | other (DEC-10 Prolog; ESP port on the PSI) | TR-021 (37 pp.): kernel, machine-definition file (about 1000 lines), pre-processor, linker; ch. 4 the PSI-I microword tables 4.1-4.9 (pp. 29-36); TM-161 porting notes (`psi1_microassembler.md`) | none held of its inputs (no PSI microprogram source) | 3 person-months for the port (TM-161) | TR-021's tables 4.1-4.9 (assemble their examples) |
| `NNH: ACE structure editor (自動カスタマイズ構造エディタ)` | `RCN-ace` | **B** | ACE, auto-customising structure editor | UNKNOWN (PSI per `simpos/trtm_table.tsv`) | TM-634 (12 pp.): grammar customisation from pretty-printed text, structure-tree generation, the inference algorithm, C examples (pp. 3-11) | a grammar inferencer | not stated | the paper's C examples and generated trees (Fig. 5) |
| `NNH: Qute` | `REC-A4` | **A** | Qute, functional language based on unification | other (DEC-2060 / TOPS-20) | TR-106 `trtm/tr0106.pdf` (50 pp., READ): "Qute 処理系操作説明書"; Part 1 the language (syntax, unification, semantics, rewriting rules, implementation changes; pp. 2-21), Part 2 operation (start, function definition, run, errors, log, debugging commands and a debugger session, built-in functions, commands, program examples; pp. 3, 22-50); TR-016 `trtm/tr0016.pdf` (15 pp.): the language paper; FGCS'84 `84eFLP1-2.pdf` | none | not stated | TR-106's debugger session and program examples |
| `NNH: Process-oriented GHC debugger (Maeda)` | `RCN-maeda_debugger` | **B** | process- and stream-oriented GHC debugger | UNKNOWN (GHC) | TM-1172 `trtm/tm1172.pdf` (22 pp.): "A Process and Stream Oriented Debugger for GHC Programs": process and stream views, commands, examples, appendices (pp. 3-21); TM-986 (11 pp.) and TM-991 (13 pp.): the same in Japanese, execution examples and screens (TM-986 pp. 3-10, TM-991 pp. 6-9); TM-800 (10 pp.): the colour-effect GHC debugger; `92eRERR-5.pdf` p. 10; TM-1168 not in the archive | a GHC/KL1 tracer (the held PIMOS debugger as a base: INFERENCE) | not stated | the papers' example sessions |
| `NNH: Parallel SUP-INF linear-inequality solver` | `RCN-supinf` | **A** | parallel SUP-INF linear-inequality solver | Multi-PSI / KL1 (TM-882 p. 2) | TM-882 `trtm/tm0882.pdf` (11 pp., READ on the image): p. 2 "並列SUP-INF法による線形不等式制約ソルバー・ユーザーズマニュアル": six modules (supinf, put_in_dic, assign_value, formula_proc, s_util, supgo), the top-level `supgo(ExampleNum,PEs,FileN,Sw)`, the input format; p. 3 `example(21,...)` and the argument lists of `supinf/8`; pp. 4-6 the algorithm (SUP, INF, the cases of Shostak's method); pp. 7-9 the parallel process tree and sharing of partial results (figures); TM-825 `trtm/tm0825.pdf` (8 pp.): the parallel method | FLIB `fel:open_file` (TM-882 p. 3; FLIB is graded A here), KL1 | not stated | example 21's bounds on x and y, checked by an independent LP solve (DERIVED) |
| `NNH: Concurrent Prolog interpreters and compiler` | `RCN-concurrent_prolog` | **B** | Concurrent Prolog interpreters and compiler (Shapiro's interpreter printed whole) | other (DEC-10 Prolog) | TR-003 `trtm/tr0003.pdf` (78 pp.): Shapiro's subset of Concurrent Prolog, its programs, and appendix I pp. 64-72 the full interpreter listing (with trace and statistics); TR-092 (14 pp.): the Ueda-Chikayama compiler on Prolog, its scheme and figures; TM-071 (17 pp.): a sequential interpreter's and-/or-process model; TM-1260 pp. 41-43 | a Prolog | not stated | TR-003's programs run on its printed interpreter |
| `NNH: DUALS (discourse understanding)` | `RCN-duals` | **B** | DUALS I-III | UNKNOWN for DUALS I (1985); DUALS-III on LTB (`88eIRT-7.pdf`) | TM-118 `trtm/tm0118.pdf` (13 pp.): the overview and its example story; TM-122 (11 pp.): implementation and module algorithms; TM-123 (7 pp.): the situation-semantics basis; TR-117 (22 pp., p. 2 READ on the image): the object-identification module, its heuristics and examples (pp. 5-21); TM-110 (46 pp., p. 2 READ on the image): question answering, question classes, implementation, appendix run examples (pp. 10-46); TM-414 (7 pp.): the third version's plan; TM-683 (54 pp., p. 2 READ on the image): DUALS III semantic-description minutes, the meanings written for the target texts (自然を守る, 82 sentences; キュリー夫人, the first 20); `88eIRT-7.pdf`; the held "Disambiguation filter for DUALS-3.5" | LAX and LTB (partly held: IFS 37, 43, 47) | not stated | TM-110's appendix runs; TM-683's written meanings |
| `NNH: EPSILON, EPSILON/One, EPSILON/EM (knowledge acquisition)` | `RCN-epsilon` | **A** | EPSILON/One (graded at it; EPSILON and EPSILON/EM: C) | PSI-II / SIMPOS (TM-746 p. 3) | TM-746 `trtm/tm0746.pdf` (52 pp., READ): "知識獲得支援システム EPSILON/One 操作マニュアル": functions, configuration, install, start, the windows, every extraction, input, output, select, classify, sort, combine, convert, evaluation operation, structure display / save / load (p. 3 contents; commands pp. 7-8, 18, 36, 43-44; screen p. 7); TR-253 `trtm/tr0253.pdf` (7 pp.): EPSILON's expert model; `88eRandD-6.pdf` pp. 15-16; TM-688 not in the archive | a window toolkit | not stated | the manual's operation sequence |
| `NNH: CTAS, CTAS2 (knowledge acquisition)` | `RCN-ctas` | **B** | CTAS, CTAS2 | UNKNOWN | TM-669 `trtm/tm0669.pdf` (24 pp.): CTAS's evaluation, example problems (pp. 3-4), a screen (p. 17), appendices; TM-511 (9 pp.): CTAS2's design (domain models, fault trees, three refinement methods); `88eRandD-6.pdf` §7.2 pp. 16-17 | - | not stated | TM-669's example problems |
| `NNH: KNOA (DNA sequence knowledge base)` | `RCN-knoa` | **B** | KNOA | other (CHI-II; `88jDEMO13.pdf`) | TM-819 `trtm/tm0819.pdf` (11 pp.): the system, examples, appendices; TM-739, TM-759 (7 pp. each): the logic-programming approach and algorithms (pp. 2-6); demo sheet `88jDEMO13.pdf` | a Prolog | not stated | TM-819's examples |
| `NNH: MECHANICOT (mechanical-design tool builder)` | `RCN-mechanicot` | **B** | MECHANICOT | UNKNOWN | TR-424 `trtm/tr0424.pdf` (13 pp.): the tool builder's structure and an example in figures (pp. 4-12); `88eIRT-8.pdf` §7 p. 15 | - | not stated | TR-424's example |
| `NNH: Mandala (knowledge programming)` | `RCN-mandala` | **B** | Mandala | other (Concurrent Prolog) | TR-043 `trtm/tr0043.pdf` (26 pp.): the system on Concurrent Prolog, its objects and knowledge-base mechanisms in figures, a screen (p. 11), algorithms (pp. 20-21); TR-029 (11 pp.), TR-076 (11 pp.): the English papers with examples; TM-028 (11 pp.): objects in Concurrent Prolog, an execution example (p. 11); FGCS'84 `84eAPGC3-1.pdf` | the Concurrent Prolog interpreter (TR-003, printed) | not stated | the papers' examples |
| `NNH: POPS (OR-parallel optimizing Prolog)` | `RCN-pops` | **B** | POPS | other (Concurrent Prolog; TR-020) | TR-020 `trtm/tr0020.pdf` (21 pp.): POPS in Concurrent Prolog, its algorithm, an appendix program (pp. 15-21); TM-073 (16 pp.): syntactic parsing with POPS, time order, comparisons; `84e004.pdf` p. 5 | the Concurrent Prolog interpreter | not stated | TM-073's parsing examples |
| `NNH: TELL (NL-based software development)` | `RCN-tell` | **B** | TELL | UNKNOWN | TR-067 `trtm/tr0067.pdf` (12 pp.) and TR-068 (15 pp.): the language, specification and verification of concurrent systems, worked examples and figures | - | not stated | the papers' examples |
| `NNH: IRIS (NL information retrieval)` | NNH | C | IRIS | UNKNOWN | demo sheet `88jDEMO09a.pdf`; refs in `88eRandD-5.pdf` p. 14. (TM-085's IRIS, a 1984 Delta demo, is another program); fetched 2026-12-12: TR-210 `trtm/tr0210.pdf` (9 pp.): the system's structure in figures (pp. 3-8): stays C | - | - | - |
| `NNH: QJ, QPC, QPC2 (proof compiler)` | `RCN-qpc` | **B** | QJ and QPC | UNKNOWN | TR-244 `trtm/tr0244.pdf` (25 pp.): programs as QJ proofs compiled to Prolog; TR-296 (34 pp.): QPC, simple examples and analysis, appendices; TR-417 (46 pp.): a programming system based on QJ; TR-515 (35 pp.), TR-539 (23 pp.): QPC' and higher-order programming; `88eRandD-4.pdf` p. 10 | a Prolog | not stated | the reports' extracted programs |
| `NNH: FLIB` | `RCN-flib` | **A** | FLIB, a KL1 utility library | PDSS and Multi-PSI / KL1 (TR-529 p. 2) | **BUILT 2026-12-27** (`ref/flib/README.md`): the seven modules on PDSS and on PIMOS 3.6, section 9's printed programs run; from TR-529 `trtm/tr0529.pdf` (41 pp., READ): "FLIB User Manual, Version 1.0, 11/11/89" (p. 2): every predicate of its modules (fel: strings, atoms, code, version; list: sublists, ...; p. 3 contents), synchronisation and parallel-programming guidelines, examples with measurements (pp. 20-41); TR-533 pp. 3-4, 21: a program built on it | KL1, PDSS | not stated | TR-529's examples; TR-533's and TM-882's calls |
| `NNH: Juan (deductive object-oriented DB language)` | `RCN-juan` | **B** | Juan | UNKNOWN | TR-580 `trtm/tr0580.pdf` (10 pp.): the language overview with examples (pp. 3-8); `92eRERR-3.pdf` p. 23 | CRL | not stated | TR-580's examples |
| `NNH: KAISER / KIM (knowledge acquisition)` | `RCN-kaiser` | **B** | KAISER / KIM | PSI and Delta (TM-063 p. 3) | TM-063 `trtm/tm0063.pdf` (32 pp.): the knowledge interface module's architecture, its commands (pp. 5-17, 25-31), a program example (p. 12), appendices; `84e004.pdf` p. 7 | - | not stated | TM-063's command list |
| `NNH: WIREX (VLSI wiring expert system)` | NNH | C | WIREX | UNKNOWN | FGCS'84 `84eANGC1-2.pdf` p. 3 (Fig. 4); `84jGENP3.pdf`; fetched 2026-12-12: TM-083 `trtm/tm0083.pdf` (7 pp.), TM-109 (11 pp.): the interactive knowledge-based router, figures; the design knowledge is not printed: stays C | - | - | - |
| `NNH: GDLO (DCG-based grammar language)` | `RCN-gdlo` | **B** | GDLO | other (BUP on Prolog) | TM-084 `trtm/tm0084.pdf` (24 pp.): the grammar description language over DCG for BUP, examples (pp. 2-18), appendices (pp. 13-24); `84e004.pdf` pp. 10-11 | BUP (a Prolog) | not stated | the report's grammars |
| `NNH: NOR-YOKOSYMA (polynomial system)` | NNH | C | NOR-YOKOSYMA | other (C on UNIX, SUN3 and VAX) | TM-475 `trtm/tm0475.pdf` (5 pp., image only; p. 2 read on the image): aims at the Risch algorithm; rational arithmetic, polynomial GCD, factorisation, algebraic numbers | - | - | - |
| `NNH: SUPLOG compiler` | NNH | C | SUPLOG | other (CHI) | `88eRandD-3.pdf` p. 2 (environment for SUPLOG, a Prolog dialect); TR-425 p. 3; fetched 2026-12-12: TM-284 `trtm/tm0284.pdf` (3 pp.): optimisations in the compact CHI's SUPLOG compiler: stays C | - | - | - |
| `NNH: PTS (temporal-logic specification language)` | `RCN-pts` | **B** | PTS | UNKNOWN | TM-628 `trtm/tm0628.pdf` (29 pp.): procedure generation from PTS specifications, the algorithm (p. 14), examples, appendices; TM-479 (5 pp.): the language | - | not stated | TM-628's generated procedures |
| `NNH: FREEDOM (design-object representation)` | `RCN-freedom` | **B** | FREEDOM | UNKNOWN | TM-591 `trtm/tm0591.pdf` (11 pp.): object-oriented representation with constraints, class change, is-a and includes, figures (pp. 3-10); `88eIRT-8.pdf` §4.2 p. 8 | - | not stated | TM-591's examples |
| `NNH: POOL (parallel object-oriented language) and its test programs` | `RCN-pool` | **A** | POOL and the ESCOPS evaluation program | Pseudo Multi-PSI (TM-803 appendix 5) | TM-803 `trtm/tm0803.pdf` (45 pp., READ): "並列オブジェクト指向言語POOLシステムおよび評価用プログラム使用手引き": the language, system make, start, stop, compile and save, run (§2); ESCOPS (cooperative portfolio selection) make, start, operation (§3); appendices: POOL syntax, sample coding, translator and run-time error messages, the Pseudo Multi-PSI window (p. 3 contents); `88eRandD-6.pdf` p. 23 | KL1 (Pseudo Multi-PSI = PDSS: INFERENCE) | not stated | the sample coding and the error-message tables |
| `NNH: ASTRON (hypothetical reasoning in ESP)` | `RCN-astron` | **A** | ASTRON, hypothetical reasoning (ATMS) in ESP | SIMPOS / ESP (TM-587 p. 36) | **BUILT 2026-12-27** (`psi/readme/astron.md`): Figs. 9-11 reproduced node for node, §8.2's start-up typed; from TM-587 `trtm/tm0587.pdf` (44 pp., READ): ATMS (labels, nogoods, environments) and de Kleer's ATMS compared (pp. 5-17); §7 the classes (pp. 25-34); appendix B "ASTRON使用の手引" pp. 35-37: the 23 files (`user.esp` ... `librarian.com`, `atms_load.com`), start-up through the Librarian's Execute menu (`atms_load`, `atre_load`), initialisation from the debugger, the rule syntax `<rule>: if [...] then <body>` with justify / justify_assume / nogood / assertion / assume, output interface; examples test1-3, atre_test1-5 | the Librarian (S1), the debugger, ESP; the held APRICOT/0 (IFS 21) is the same group's | not stated | the appendix's rule syntax and examples; ATMS labels computed by hand for small cases |
| `NNH: GCL (planning/scheduling language)` | `RCN-gcl` | **B** | GCL (Ueda and Kunifuji) | UNKNOWN (a parallel constraint logic language: KL1 INFERENCE) | TM-1164 `trtm/tm1164.pdf` (9 pp.): the language, a program example (p. 3), algorithms; TM-1137 (5 pp.): design and implementation, an execution example (p. 4); TM-1201 (5 pp.): combinatorial and non-linear objective constraints, applications | KL1 | not stated | the reports' examples |
| `NNH: Performance-management OS (性能管理OS)` | `RCN-perf_os` | **B** | performance-management OS (Maeda, Kohda) | UNKNOWN (a parallel machine) | TM-1169 `trtm/tm1169.pdf` (9 pp.): the dynamic load-balancing scheme, its algorithm (p. 5), execution examples (pp. 2-7) | KL1 | not stated | TM-1169's examples (shape) |
| `NNH: Multitask-mix OS prototype` | `RCN-multitask_os` | **B** | multitask-mix OS prototype (Kohda) | UNKNOWN | TM-823 `trtm/tm0823.pdf` (11 pp.): performance records and dispatch strategies, the algorithms (pp. 5-9), evaluation | - | not stated | the evaluation figures (shape) |
| `NNH: FGHC system (FGHCシステム)` | `RCN-fghc_system` | **A** | FGHC system v1.33 (Miyazaki) | SIMPOS / ESP (TM-177 p. 3: "現在の処理系はESPで実現されている") | **BUILT 2026-12-27** (`psi/readme/fghc.md`): appendix 3's session and Compiler window reproduced line for line but the times; from TM-177 `trtm/tm0177.pdf` (18 pp., READ): p. 2 "FGHCシステム使用手引き (Version 1.33)": the language's rules (guard built-ins only, left-to-right passive part, top-to-bottom clause trial, deadlock detection, modules, calls to ESP); p. 3 data types; built-ins described (pp. 3-6) and listed in the appendix (pp. 11-14); commands (pp. 7-10) | ESP and the PSI (held); compare the held PDSS | not stated | the guide's example programs and its suspension cases (p. 2) |
| `NNH: KL1 software simulator` | NNH | C | KL1 software simulator | UNKNOWN | TR-164 `trtm/tr0164.pdf` (9 pp., fetched 2026-12-12): the prototype KL1 software simulator (Fujitsu and ICOT), its structure in figures (pp. 3-6); not enough to rebuild its behaviour | - | - | - |
| `HELD: A Collection of KL1 Programs, Part 1` | - | HELD-AFTER-ALL | KL1 program collection (S. Takagi ed., 1987) | KL1-GHC on DEC-2065 GHC/GHC3 and the Multi-PSI (TM-311 pp. 2, 8) | TM-311 `trtm/tm0311.pdf` (106 pp., READ: p. 2 "All the source programs as well as brief documentation for each are included", p. 3 the list of 15 programs: four bestpath variants, grad, goodpath, labeling, life (2), maxflow, pascal, queens, rucs, tep, trs; p. 8 on the image: bestpath's documentation, then its source) | KL1 | 15 programs | the programs' own documented problems; also feeds `REC-A6` (best-path) |
| `HELD: GHC processor in Prolog, GHC benchmark programs` | - | HELD-AFTER-ALL | GHC-in-Prolog processor and GHC benchmark programs | other (GHC 1.9 on SICStus / Quintus Prolog, SUN 3) | TM-439 `trtm/tm0439.pdf` (131 pp., READ: p. 3 "Complete source programs of GHC in Prolog and small programs in GHC are listed in the appendix", 11 programs, execution samples; p. 100 on the image: the processor's I/O source); TM-366 `trtm/tm0366.pdf` (54 pp.): the processor's techniques, appendix 1 its user's guide, appendix 2 the whole processor, appendix 3 the Quintus port | a Prolog | - | the printed execution samples |
| `NNH: XP'S (extended OR-parallel Prolog) and its simulator` | `RCN-xps` | **B** | XP'S and its simulator (the simulator printed whole) | other (DEC-10 Prolog) | TR-041 `trtm/tr0041.pdf` (78 pp.): the simulator, its analysis, appendix 6.1 the program list of XP'S-Simulator Version 1.0 (p. 31 onward), 6.2 a logging list, 6.3 analysis data; TR-023 (25 pp.): the language and its interpreter design with examples | a Prolog | not stated | TR-041's logging list and analysis data |
| `NNH: Talos (meta-unification language)` | `RCN-talos` | **B** | Talos | UNKNOWN | TR-151 `trtm/tr0151.pdf` (31 pp.): the language's features with many examples (pp. 2-28) | a Prolog | not stated | TR-151's examples |
| `NNH: T (combinatory reduction language)` | `RCN-t_language` | **B** | T | UNKNOWN | TR-298 `trtm/tr0298.pdf` (20 pp.): the reduction language on combinatory term rewriting, examples (pp. 4-18) | - | not stated | TR-298's examples |
| `NNH: YAGLR (generalized LR parser)` | `RCN-yaglr` | **B** | YAGLR | UNKNOWN | TR-627 `trtm/tr0627.pdf` (10 pp.): the algorithm (pp. 2-10); TR-783 (11 pp.): implementation and evaluation | a grammar and LR tables | not stated | TR-783's evaluation (shape) |
| `NNH: Drit parser` | `RCN-drit` | **B** | Drit parser | UNKNOWN | TR-782 `trtm/tr0782.pdf` (15 pp.): the generalized LR algorithm with dot-reverse items, an example | a grammar | not stated | TR-782's example |
| `NNH: LIFE-II, LIFE-Ω (Boolean-valued logic programming)` | `RCN-life` | **B** | LIFE-II / LIFE-III | UNKNOWN | TR-639 `trtm/tr0639.pdf` (149 pp.): the language scheme, semantics, completeness, remarks with examples (ch. III pp. 75-85), an appendix example program (pp. 125-149); TR-693 (15 pp.), TR-695 (11 pp.): summaries | - | not stated | TR-639's examples |
| `NNH: MAID (man-machine interface for domestic affairs)` | `RCN-maid` | **B** | MAID | other (Prolog; TM-058 p. 2) | TM-058 `trtm/tm0058.pdf` (19 pp.): the design: LFG parsing, generic frames, sentence meaning, the algorithm, examples and figures (pp. 4-17) | a Japanese LFG parser | not stated | TM-058's examples |
| `NNH: KCM (knowledge conversation module), concept design` | NNH | C | KCM (conversation module) | UNKNOWN | TM-076 `trtm/tm0076.pdf` (19 pp., fetched 2026-12-12): the concept design (v0.5): sentence analysis, context, command generation, response, dialogue management (contents p. 2); a design, no algorithm or examples | - | - | - |
| `NNH: CADLOG (CAD knowledge-processing language)` | NNH | C | CADLOG | UNKNOWN | TM-067 `trtm/tm0067.pdf` (29 pp., fetched 2026-12-12): the language's development, figures (pp. 2-16); the Vision reading of this scan is poor and was not checked on the images | - | - | - |
| `NNH: AMIE (algebraic manipulation)` | `RCN-amie` | **B** | AMIE | UNKNOWN | TR-140 `trtm/tr0140.pdf` (20 pp.): algebraic manipulation by meta-level inference on human heuristics, examples (pp. 3-16); TR-148 (13 pp.), TM-135 (5 pp.): partial evaluation applied to it | a Prolog | not stated | TR-140's examples |
| `NNH: PHOENIX (expert-system builder)` | NNH | C | PHOENIX | UNKNOWN | TM-180 `trtm/tm0180.pdf` (9 pp., fetched 2026-12-12): the tool's purpose and structure in figures | - | - | - |
| `NNH: SHOOTX (switching-system diagnosis)` | NNH | C | SHOOTX | UNKNOWN | TM-244 `trtm/tm0244.pdf` (6 pp.), TM-490 (9 pp.) (fetched 2026-12-12): a multiple-knowledge diagnosis system for the NEAX61; the domain knowledge is not printed | - | - | - |
| `NNH: EXPRESS` | NNH | C | EXPRESS | UNKNOWN | TM-254 `trtm/tm0254.pdf` (2 pp., fetched 2026-12-12): how EXPRESS understands user requests (a 2-page abstract) | - | - | - |
| `NNH: IDS (dialogue system)` | `RCN-ids` | **B** | IDS | UNKNOWN | TM-469 `trtm/tm0469.pdf` (8 pp.): the dialogue model, planning and meta-planning, cooperative responses, execution examples (pp. 5, 8) | - | not stated | TM-469's dialogue examples |
| `NNH: USSR (situation-oriented semantic representation language)` | `RCN-ussr` | **B** | USSR | UNKNOWN | TM-508 `trtm/tm0508.pdf` (11 pp.): the representation language for the ToR dialogue system, its constructs and operations, figures | - | not stated | TM-508's examples |
| `HELD: EPS (AI-oriented programming)` | - | HELD-AFTER-ALL | ESP itself: the TM list's "EPS" is a misprint | SIMPOS / ESP | TM-594 `trtm/tm0594.pdf` (13 pp., READ on the image): p. 2 "2-3) ESP ... ESP (Extended Self-contained Prolog)"; `TMlist.html` prints the title as 「EPS」. ESP is the held stack (`named_not_held.md` §0 excludes it) | - | - | - |
| `NNH: ToR'92 (dialogue management)` | `RCN-tor92` | **B** | ToR'92 | UNKNOWN | TM-1249 `trtm/tm1249.pdf` (10 pp.): the discourse management system, examples (pp. 4-10) | USSR | not stated | TM-1249's dialogues |
| `HELD: TOEST (Prolog benchmark)` | - | HELD-AFTER-ALL | TOEST, a Prolog benchmark (the Prolog-to-ESP translator, v0.4) | other (DEC-10, Quintus, SICStus Prolog; TM-451 p. 13) | TM-451 `trtm/tm0451.pdf` (38 pp., READ): pp. 3-12 the benchmark and its measurements, §6 p. 13 onward "Source Program Listing" (Takizuka's Prolog-to-ESP translator, "for academic use only") | a Prolog | - | the paper's timing tables (shape) |
| `NNH: Extended Causal Ordering (causal analysis)` | `RCN-causal_ordering` | **B** | extended causal ordering | UNKNOWN | TM-807 `trtm/tm0807.pdf` (11 pp.): the prototype on a qualitative model, algorithms (pp. 2-11); TM-864 (3 pp.), TM-947 (6 pp.): the extended algorithm and examples | - | not stated | TM-947's examples |
| `NNH: EBG / EBL experimental systems` | `RCN-ebg` | **B** | interactive EBG system | UNKNOWN | TR-471 `trtm/tr0471.pdf` (14 pp.): the interactive EBG experimental system, operations and examples (pp. 2-11), appendices; TM-787 (2 pp.) | a Prolog | not stated | TR-471's examples |
| `NNH: Occam-to-CMOS logic design support` | `RCN-occam_cmos` | **B** | Occam-to-CMOS | UNKNOWN | TR-093 `trtm/tr0093.pdf` (20 pp.): the experimental logic-design support system, an algorithm (p. 13), examples (pp. 5-20) | - | not stated | TR-093's examples |
| `NNH: Parallel PARI on KLIC` | `RCN-pari_klic` | **B** | parallel PARI | KLIC / UNIX | TM-1322 `trtm/tm1322.pdf` (9 pp.): parallelising PARI with KLIC, the algorithms and program lists (pp. 2-9) | KLIC (held), PARI (public) | not stated | TM-1322's measurements (shape) |
| `NNH: FE'92 (visual input of GHC programs)` | `RCN-fe92` | **B** | FE'92 | UNKNOWN | TR-620 `trtm/tr0620.pdf` (19 pp.): visual input of GHC programs, commands (p. 12), screens (pp. 4-13), the algorithm (p. 6) | a window system | not stated | TR-620's screens |
| `HELD: Drawing-support program (作図支援プログラム)` | - | HELD-AFTER-ALL | LISP Machine drawing program | other (Symbolics LISP Machine) | TM-066 pp. 2-13 manual, pp. 15-35 printed Lisp source (§2) | a LISP Machine | 2 files | - |
| `HELD: GP-PRO (graphics display library)` | - | HELD-AFTER-ALL | GP-PRO | other (DEC-10 Prolog, SEILLAC-3) | TM-025 pp. 3-169 manual, pp. 171-195 printed Prolog source (§2) | a SEILLAC-3 display | - | - |
| `REC-S18` | `REC-S18` | **B** | printer system, spooler manipulator | SIMPOS / ESP | **BUILT 2026-12-26 and -27** (`psi/readme/spooler.md`): the manipulator, HARDCOPY, `printer`, remote print; from IPSJ 33rd convention 4D-12 `ipsj/114017_KJ00001330823.pdf` pp. 1-2: `virtual_printer`, `printer_spooler` inheriting `as_spooler`, the management file surviving shut-down, the manipulator's four functions (spool/direct mode, test print, cancel, operations on waiting files), remote printing; `overview-e.tex` lines 1271-1273, 1432-1435; `login.com` item; video menu `spooler` | file system, process classes, window menus | not stated | the paper's class structure and function list; the video's menu |
| `REC-S20` | `REC-S20` | **B** | Edips; graphics editor; pattern editor; document processing; kana-kanji | SIMPOS / ESP | Edips: TR-087 p. 8 (features, kernel), TM-126 p. 6 (menu, status line), TR-057 p. 9, video (`edips` window); graphics editor: `overview-e.tex` 1467-1469, probably the PSI graphics tool of TM-785 (INFERENCE, `RCN-graphics_tool`); kana-kanji: TM-229 pp. 7-8 (prose, C); pattern editor and document processing: names (D) | Pmacs, windows | not stated | Edips' menu and status line; for the graphics editor, TM-785 |
| `REC-S22` | `REC-S22` | **B** | system fonts | SIMPOS | the `.font` format decoded (f822); glyph sources held or public by the fonts rule (`psi/fonts/README.md`) | the fonts track (rows FONT-*) | - | the held fonts read back; screens without boxes |
| `REC-E3` | `REC-E3` | **B** | Common ESP 3.3 | other (SUN4 / SunOS, X11R4) | `ifs/INFO.tar.Z` member `cesp` (and `cesp.j`): "A guide to converting ESP programs to CESP programs": environment, built-in differences (`heap_vector`/`stack_vector` vs `impure_vector`/`pure_vector`, operators, I/O); the CESP Language Manual it cites is not held; a CESP system file, the Emacs mode `cesp-disp.el` (AIR, 1990), is held inside IFS `kwic-cesp.tar.Z` (`kwic_install.tar` member `kwic_etc/cesp-disp.el`) | espc and kl0 (ESP is held and documented) | - | the held CESP packages (IFS 14, 37, 43) compiling and running |
| `REC-A3` | `REC-A3` | **B** | SAM, computer algebra on the PSI | SIMPOS / ESP | IPSJ 39th 5L-10 `ipsj/117096_KJ00001335366.pdf`; thesis `theses/kobe_D2002848_takeshima.pdf` §3.3.2 pp. 59-64; algorithm reports TR-155, 181, 194, 329, 365, 463, TM-418, 475, 698 (`recreation_plan.md` A3) | bignums and polynomial arithmetic in ESP | 600 KB (IFS 27 abstract) | the algorithm reports' worked examples (reduced: no user manual); built 2026-12-27, `psi/readme/sam.md` |
| `REC-A6` | `REC-A6` | **B** | FGCS'92 PIM/m benchmarks (pentomino, best-path, 15-puzzle) | PIMOS / KL1 | FGCS'92 `92ePIM-2.pdf` pp. 8-9 (programs, problem sizes such as best-path 90 K-nodes, speed-up figures); TM-1260 p. 30; TR-742 pp. 9-11; TR-799 pp. 11, 20-22; held: append, best-path's driver, a KLIB 15-puzzle (`environment_audit.md` §7); also held (archive sweep 2026-12-12): `pdss.tar.Z` member `sample/bestpath.kl1` (module `bestpath`, `go/3`, `go/4`, `test/0`; the PIMOS manual's `bestpath(a,z,Path)` example, INFERENCE) and IFS 74 `ldlib` samples `p_15p.kl1`, `p_15pm.kl1`, `tpa_15pm.kl1`; whether these are the paper's versions is not shown; no pentomino found; fetched 2026-12-12: TM-311 (`trtm/tm0311.pdf`) prints four 1987 best-path programs (layered stream, monitor, short circuit, terminal detection) and TM-439 three, with sources (§2), earlier versions than the paper's (INFERENCE) | KL1, the load-distribution library (IFS 74) | - | the speed-up figures (shape) and the problems' known answers |
| `REC-S15` | `REC-S15` | **B** | KL0 tracer | SIMPOS (KL0 level) | **BUILT 2026-12-27** (`psi/readme/system_tracer.md`), from TR-087 p. 11 §5.4 (a paragraph) and `overview-e.tex` line 1171 ("debugs programs written in ESP at the KL0 machine" level), Fig. line 1094; the debugger's trace (TM-181) is another tool | - | - | - |
| `REC-S17` | `REC-S17` | **B** | magnetic tape system and manipulator | SIMPOS | **BUILT 2026-12-27** (`psi/readme/magnetic_tape.md`), its classes as Kappa-II calls them (IFS No.12 `TGTSMT.ESP`, `BCKFIF.ESP`); `overview-e.tex` lines 1264-1268, 1437-1440 (initialise, save and restore disk files, CMT); IPSJ DPS 31-1 `ipsj/36239_IPSJ-DPS86031001.pdf` p. 7 (one sentence, and the `tape menu`, SCREENSHOT) | - | - | - |
| `REC-M5` | `REC-M5` | C | the real PIM/m CSP | PIM/m | TM-1213 (prose); the held pseudo CSP boots under P5b | - | - | - |
| `REC-O3` | `REC-O3` | C | PIMOS 1.x-3.5 | PIMOS | `man15`, `man30.j` §6.1, `primer25` (manuals of older versions; 3.6 is held) | - | - | - |
| `REC-M2` | `REC-M2` | D | `pimm_patch.com` | PIM/m | the name in `boot.init` | - | - | - |
| `REC-A5` | `REC-A5` | D | CAL cross system | SIMPOS | `man30.j` §6.1 and a commented `login.com` item (names) | - | - | - |
| `APP-S:helic2` | `APP-S:helic2` | **B** | HELIC-II, the missing 390 files | PIMOS / KL1 | §2: IFS 100 new HELIC-II held whole; FGCS'92 `92eRERR-7.pdf` | IFS 100 | - | IFS 54's own README file list |

## 4. Counts, and the recommended order

**Counts** (one row per program; S20 counted once, at its best-documented
part, Edips):

| Grade | NNH (63) | recreation entries (12) | partly held | all |
|---|---|---|---|---|
| A | 11 (font editor = S19, graphics tool, formula editor; since 2026-12-12 SEMACS, ASTRON, FGHC system, FLIB, SUP-INF, POOL, EPSILON/One, Qute = A4) | 0 | 0 | 11 |
| B | 42 | 8 (S15, S17, S18, S20, S22, E3, A3, A6) | 1 (helic2) | 51 |
| C | 10 | 2 (M5, O3) | 0 | 12 |
| D | 0 | 2 (M2, A5) | 0 | 2 |
| HELD-AFTER-ALL | 7 (TM-066, GP-PRO; since 2026-12-12 the KL1 meta-library, the KL1 program collection, GHC in Prolog, TOEST, "EPS" = ESP) | 0 | 3 (quixote, qxt_motif, rodin: BUILD) | 10 |

Before the 2026-12-12 fetch (§8) the NNH column was A 3, B 11, C 23,
D 31, HELD-AFTER-ALL 2 (70 rows). Grade changes, old to new: SEMACS B to
A; Qute B to A; SUP-INF C to A; FLIB C to A; POOL C to A; EPSILON C to A
(at EPSILON/One); ASTRON D to A; FGHC system D to A; the KL1 meta-library
B to HELD-AFTER-ALL; the KL1 program collection, GHC in Prolog, TOEST and
"EPS" D to HELD-AFTER-ALL; to B from C: Maeda's debugger, the Concurrent
Prolog implementations, DUALS, CTAS, KNOA, MECHANICOT, Mandala, POPS,
TELL, QPC, Juan, KAISER, GDLO, PTS, FREEDOM; to B from D: GCL, the
performance-management OS, the multitask-mix OS, XP'S, Talos, T, YAGLR,
Drit, LIFE, MAID, AMIE, IDS, USSR, ToR'92, extended causal ordering, EBG,
Occam-to-CMOS, parallel PARI, FE'92; to C from D: the KL1 software
simulator, KCM, CADLOG, PHOENIX, SHOOTX, EXPRESS. Unchanged with new
evidence: PHI, the Time Warp router, MASCOT, VISTA (B); WIREX, IRIS,
SUPLOG (C). The A and HELD-AFTER-ALL changes rest on pages read on the
image; the B and C grades on the Vision reading of each report's title,
abstract, contents and the pages its markers flagged (manual, command,
example, figure, algorithm), a lead the reconstruction will re-read.

Qute (NNH) and A4 are one program, counted once, under NNH. The font
editor (NNH) and S19 likewise.

**The A list, in order.** By documentation strength, value to the
environment, and shared dependencies:

1. **PSI font editor** (`REC-S19`; TM-112, TM-115). It is a SIMPOS
   system-menu item (`font_editor` in the museum video's menu,
   `notes/video.md`), its file format is already decoded, and the owner's
   font rule makes fonts a standing priority. Sketch: an ESP program on the
   window system's bitmap methods. It opens a font file from
   `psdpim/FONT.DIR`, shows the glyph table and an enlarged editing grid,
   and edits by mouse. Its main-menu commands (EXIT, save, load, character
   selection, and the rest of TM-112 appendix B) behave as the user guide's
   "first trip" (TM-112 ch. 3) walks through them. It writes the `.font`
   format back. The test: load each held font, save it unchanged and
   compare bytes; replay the first trip as a script; render the screens
   against TM-112's figures. RECONSTRUCTED-FROM-MANUAL.
2. **PSI graphics tool** (`RCN-graphics_tool`; TM-785). **Built
   2026-12-27** (`psi/readme/drawing.md`). It shares the
   window drawing primitives with the font editor (and `as_graphics`).
   It installs through the Librarian (`fdd("drawing.com")`), the
   tutorial's own path. Sketch: the selection menu `drawing` / `image`
   (Fig. 2-1) starts either program on one window. Drawing: lines and
   filled shapes, text in a chosen font (`kanji_16` default, p. 17),
   colour registration, select and edit by middle click, save and load as
   figure files. Image: the image edit menu (erase, move, copy with the
   transfer operations exclusive-or / copy / reverse, an eraser of width
   1-8, default 5), and image files with identifier `image`. Then the
   drawing-class generator (ch. 3): from a saved figure file it writes an
   ESP class drawing that figure. Its printed output for the chapter's
   example (pp. 28-40) is the oracle, text for text.
3. **Formula editor** (`RCN-formula_editor`; TR-171). **Built
   2026-12-27** (`psi/readme/formula.md`). Not a PSI program
   (M-Prolog), but the proof-support line it belongs to (CAP, EUODHILOS)
   is held on SIMPOS, so an ESP port is in scope; it is labelled INFERENCE
   for the port and RECONSTRUCTED-FROM-MANUAL for the behaviour. Sketch:
   a tree editor over Prolog terms with node numbers. `display` prints the
   whole formula or a subterm; `replace`, `exchange`, `insert_a` /
   `insert_b`, `delete` and `move` change the tree, each checking that the
   subterm is well formed. `locate` sets a current subtree named `*`;
   `symbol_information` shows the symbol declarations; `end` keeps the
   result, `quit` drops it. The appendix session (pp. 8-11) replays as a
   script.

**The A list, continued (2026-12-12, from the fetched reports, §8).**
Placed among the three above by value to the environment, the order is:
font editor, graphics tool, SEMACS, ASTRON, FGHC system, formula editor,
FLIB, SUP-INF, POOL, EPSILON/One, Qute.

4. **SEMACS** (`RCN-semacs`; TM-784, TM-639). It extends the Pmacs we
   have, installs through the Librarian (`load_package_template`, TM-784
   p. 3), and CAP and Kappa use it. Sketch: a Pmacs mode in ESP holding a
   structure tree beside the text. A grammar file (TM-639's notation)
   gives the tree; string mode edits text, structure mode moves an
   "area" over the tree with TM-784's commands (C-a top, C-p parent, C-n
   child, M-n youngest child, C-b / C-f brothers, M-b / M-f eldest /
   youngest brother, p. 33), plus partial parse, area delete and
   restore, list insert, tree save and load, and holophrasting. Test:
   replay TM-784's command descriptions on TM-639's if-statement grammar
   and compare the area after each; render its screens.
   RECONSTRUCTED-FROM-MANUAL.
5. **ASTRON** (`RCN-astron`; TM-587). Hypothetical reasoning in ESP on
   SIMPOS, next to the held APRICOT/0. Sketch: an ATMS (nodes,
   justifications, assumptions, environments, nogoods; classes as in
   §7, pp. 25-34) and a rule problem solver whose rules are
   `<name>: if [<cond>|...] then <body>` with `justify`,
   `justify_assume`, `nogood`, `assertion` and `assume` (appendix B,
   p. 36). Loaded as appendix B says: the Librarian's Execute menu runs
   `atms_load` and `atre_load`; the debugger initialises it. Test: ATMS
   labels for test1-3 and atre_test1-5, computed by hand where the report
   does not print them (INFERENCE). RECONSTRUCTED-FROM-MANUAL.
6. **FGHC system** (`RCN-fghc_system`; TM-177, v1.33, 1986). An FGHC
   interpreter written in ESP on the PSI (that it precedes the held PDSS
   is INFERENCE from the dates).
   Sketch: a reader for FGHC modules; a goal queue with suspension on
   unbound passive-part variables; guards restricted to the listed
   built-ins; left-to-right passive part and top-to-bottom clause trial;
   failure when every clause fails; deadlock only when every goal is
   suspended; calls into ESP; the commands (pp. 7-10) and the appendix's
   built-ins. Test: the guide's own cases (the always-suspending
   `p(true,D)` and the deadlocking `X=Y, p(X,Y)`, p. 2) and its examples.
   RECONSTRUCTED-FROM-MANUAL.
7. **FLIB** (`RCN-flib`; TR-529, v1.0). A KL1 utility library for PDSS
   and the Multi-PSI, used by the SUP-INF solver (`fel:open_file`,
   TM-882 p. 3) and TR-533's program. Sketch: each module (fel: strings,
   atoms, code, version; list: sublists ...) written in KL1 from the
   manual's predicate descriptions, run on the held PDSS / our PIMOS.
   Test: the manual's examples (pp. 20-41) and TR-533's calls.
   RECONSTRUCTED-FROM-MANUAL.
8. **Parallel SUP-INF solver** (`RCN-supinf`; TM-882, TM-825). Sketch:
   the six modules TM-882 names (supinf, put_in_dic, assign_value,
   formula_proc, s_util, supgo); `supgo(ExampleNum,PEs,FileN,Sw)` reads
   `example(N,Exps,Vars)` (linear inequalities over atoms, coefficients
   as floats), and `supinf/8` returns the bounds of each variable by
   Shostak's SUP and INF (pp. 4-6), forking a process per sub-problem
   across PEs and sharing partial results by message (pp. 7-9). Test:
   example 21 (p. 3: y =< x+5, x+y =< 5, y+2x =< 10, y >= 2x-14,
   x+y+5 >= 0) against an independent LP solve of each bound (DERIVED).
   RECONSTRUCTED-FROM-MANUAL. BUILT 2026-12-27 (§4a).
9. **POOL** (`RCN-pool`; TM-803). A parallel object-oriented language
   translated to KL1, with ESCOPS, a cooperative portfolio-selection
   program, as its test. Sketch: the translator from appendix 1's syntax
   and appendix 2's sample coding, its error messages (appendices 3, 4),
   the run-time on PDSS ("Pseudo Multi-PSI": INFERENCE), and ESCOPS's
   operation (§3). Test: the sample coding translates and runs; the
   error-message tables. RECONSTRUCTED-FROM-MANUAL. BUILT 2026-12-27
   (§4a), ESCOPS's screens as text.
10. **EPSILON/One** (`RCN-epsilon`; TM-746). Knowledge-acquisition
    support: extraction of operation names, pre/post relations, types,
    source and input element groups, classification items and
    evaluation expressions, then input, output, select, classify, sort,
    combine, convert, and structure display, save and load (p. 3). Host: a
    PSI-II under SIMPOS (its p. 3). Test: the manual's operation sequence
    and screens. RECONSTRUCTED-FROM-MANUAL. BUILT 2026-12-27 (§4a).
11. **Qute** (`REC-A4`; TR-106, TR-016). A functional language based on
    unification, off this machine (DEC-2060). Sketch: Part 1's syntax,
    unification and rewriting semantics; Part 2's top level (start,
    function definition, run, errors, the log), the debugger commands
    and built-ins. Test: TR-106's debugger session and program
    examples. RECONSTRUCTED-FROM-MANUAL. BUILT 2026-12-27 (§4a).

**The B list, in order.**
1. The spooler manipulator and printer system (`REC-S18`): a system-menu
   item (video) and a `login.com` item; HARDCOPY needs it. Built
   2026-12-26 and -27 (`psi/readme/spooler.md`).
2. Edips and the graphics editor (`REC-S20`; Edips **built in part
   2026-12-27**, `psi/readme/edips.md`): Edips' menu and status line;
   the graphics editor follows from the A list's item 2.
3. Coordinator (`RCN-coordinator`): TR-061 checks and extends the existing
   stand-in that IFS applications call. Built 2026-12-27
   (`psi/readme/coordinator.md`).
4. PROTON (`RCN-proton`): an ESP expert-system tool with a sample KB.
   Built 2026-12-27 (`psi/readme/proton.md`).
5. System fonts (`REC-S22`): the fonts track's own rows carry the work.
6. (The KL1 meta-library, here until 2026-12-12, is printed whole in
   TM-976: §2, a BUILD job.)
7. The Time Warp router (`RCN-timewarp_router`), on the held IFS 59 / 58.
   Built 2026-12-27: `recon/timewarp_router/README.md`.
8. MASCOT (`RCN-mascot`), on the held IFS 55 / 76.
   Built 2026-12-27: `recon/mascot/README.md`.
9. The FGCS'92 benchmarks (`REC-A6`): pentomino and best-path.
10. (The missing helic2 files, `APP-S:helic2`: not in IFS 100; the program runs
   without them since 2026-12-27, §2.)
11. PHI (`RCN-phi`): needs a relational engine first.
    Built 2026-12-27: `recon/phi/README.md`.
12. Common ESP (`REC-E3`): opens the held CESP packages on a host.
13. SAM (`REC-A3`): algorithms only, no user manual. Built 2026-12-27
    (`psi/readme/sam.md`); open: its language against the 5L-10 paper.
14. VISTA (`RCN-vista`), the microassembler (`RCN-microassembler`) and ACE
    (`RCN-ace`): tools off this machine (Qute moved to the A list).
15. Added 2026-12-12 from the fetched reports (§8), PSI- and KL1-side
    first: DUALS (`RCN-duals`, on the held LAX / LTB parts), Maeda's GHC
    debugger (`RCN-maeda_debugger`), GCL (`RCN-gcl`), the
    performance-management and multitask-mix OSes (`RCN-perf_os`,
    `RCN-multitask_os`), KAISER (`RCN-kaiser`), parallel PARI on KLIC
    (`RCN-pari_klic`), FE'92 (`RCN-fe92`); then the languages and tools
    of 1983-88 (Mandala, POPS, XP'S, the Concurrent Prolog
    implementations, TELL, GDLO, Talos, T, LIFE, QPC, Juan, PTS,
    FREEDOM, AMIE, MAID, IDS, USSR, ToR'92, CTAS, KNOA, MECHANICOT,
    extended causal ordering, EBG, Occam-to-CMOS, YAGLR, Drit), whose
    hosts are UNKNOWN or not this machine.

## 4a. Built

`tools/gaps.py` reads these lines into the register's "today" column. A
rebuilt program keeps its row and its grade: an original from a holder
would still replace it.

- `REC-A4`: built 2026-12-27 (`psi/readme/qute.md`): Qute 1.0 as a standalone interpreter (host OURS); TR-106's debugger session, error dialogues and seven example programs run, five of the seven results as printed, two differing from the print only in the report's own slips.
- `RCN-supinf`: built 2026-12-27 (`ref/rcn/readme/supinf.md`): TM-882's six KL1 modules (its printed clauses, the rest from its rules) on PIMOS and PDSS; example 21 and 80 random systems agree with an exact elimination.
- `RCN-pool`: built 2026-12-27 (`ref/rcn/readme/pool.md`): TM-803's translator and run-time system on PIMOS and PDSS; the sample class runs, 11 of 13 translator and 12 of 20 run-time messages, Fig. 21's money with the pairs given; ESCOPS as text, its ESP screens not built.
- `RCN-epsilon`: built 2026-12-27 (`psi/readme/epsilon.md`): EPSILON/One in ESP on SIMPOS's stand-ins; every command of TM-746 runs, the gear model is given by hand in kanji, evaluated, saved and simulated, and the PSI network dialogue is as printed.

## 5. Dependencies shared across the list

- **Window drawing and bitmaps** (`as_graphics`, the window classes): font
  editor, graphics tool, Edips, SEMACS's display.
- **Pmacs** (S3, done): SEMACS, Edips.
- **The Librarian's install path** (S1): the graphics tool (and every
  package delivered as a `.com`).
- **KL1 libraries held in IFS**: Time Warp (IFS 59), the routers (IFS 58),
  alignment (IFS 55, 76), load distribution (IFS 74): the KL1 B items.

## 6. What did not change

C and D programs stay ACQUIRE rows (`NNH-nn`, and `REC-M2`, `M5`, `O3`, `A5`;
`REC-S15` and `S17` went from C to B on 2026-12-27, on TR-087 p. 11 and Kappa-II's
tape calls, and were built). The naming reports not on disk when this survey was
written were fetched on 2026-12-12 (§8); the grades above include them.

## 7. Open items

- `ref/pimm/ifs_rows.py` (outside this task's scope) still describes
  qxt_motif as needing "quixote.sav, not held" and quixote as needing "a
  UNIX client": both are held in IFS 11 (§2).
- Whether the PSI graphics tool (TM-785) is SIMPOS's "graphics editor"
  (`overview-e.tex` 1467) is INFERENCE.
- The three KL1/GHC programs found printed whole on 2026-12-12 (the
  meta-library, TM-976; the KL1 program collection, TM-311; GHC in
  Prolog, TM-439) have no register row: `tools/gaps.py` makes none for a
  HELD key, and `RCN-meta_library` went with the B grade. They need
  BUILD rows (transcribe the printed source, label PRINTED, run on
  PIMOS / PDSS); adding hand-kept rows is outside the survey's edit.
- `tools/gaps.py` ORDER's acquisition item no longer names QUTE
  (2026-12-27: TR-106 is held and Qute is built, §4a).

## 8. The naming reports fetched (2026-12-12)

The 108 naming reports of the 70 CITED-ONLY systems that were not starred
as on disk in `named_not_held.md` §4 were requested from the AIST-hosted
ICOT archive (`https://www.airc.aist.go.jp/aitec-icot/ICOT/Museum/TRTM/`),
one at a time; TM-475 was already on disk (the SAM search). Record, with
URL, bytes and SHA-256 per file: `nonlocal/LIT_MANIFEST.md` addendum
2026-12-12.

- **Fetched: 105**, all PDFs (`pdfinfo` checked), into `lit/trtm/`.
  ICOT/AITEC terms (Rights group A), so committed unchanged like the
  rest of `lit/trtm/`.
- **Not found: 2.** TM-688 (EPSILON/EM) and TM-1168 (Maeda): HTTP 500 and
  no link in `lit/trtm/TMlist.html` (NOT-IN-ARCHIVE). No paywall, login
  or terms page was met.
- **Disk-only: 0.**
- **Read**: each report by macOS Vision at 300 dpi (a lead, kept in
  scratch and removed), then the pages cited for every A and
  HELD-AFTER-ALL grade on the image: TM-976 pp. 2, 3, 7, 34, 64;
  TM-882 pp. 2, 1-11 (sheet); TM-311 p. 8; TM-439 p. 100; TM-594 p. 2;
  TM-784 p. 33; TM-110, TR-117, TM-683 p. 2. The other A grades (TR-106,
  TR-529, TM-177, TM-587, TM-803, TM-746) rest on clean Vision readings
  of their title and contents pages, quoted in §3.
