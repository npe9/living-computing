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

**Reports not on disk.** 104 of the 141 reports that name the 70 systems
are not on disk (`named_not_held.md` §4 "On disk"). A grade says what the
held context documents today; a report fetched later can raise it.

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
| `NNH: SEMACS (structure editor)` | `RCN-semacs` | **B** | SEMACS, syntax-directed extension of Pmacs | SIMPOS / ESP | TM-639 `trtm/tm0639.pdf` (9 pp. = IPSJ SE 63-3): string and structure modes, grammar notation with an if-statement example (pp. 4-5), commands (syntax guide, partial parse, area delete/restore, list insert, tree save/load, holophrasting), CAP and Kappa uses (p. 7), 64 classes / 7,000 lines over Pmacs's 81 (p. 9); IPSJ `ipsj/22404_IPSJ-SE88063003.pdf`; FGCS'88 `fgcs/1988/FGCS88en-proc1/88eRandD-4.pdf` p. 8; demo sheet `88jDEMO05a.pdf` p. 3 (a screen) | Pmacs (S3, done), a grammar reader | 93 classes, about 14,300 lines (TM-639 p. 9, via `recreation_plan.md`) | the paper's grammar and structure-mode display; the demo screen |
| `NNH: PROTON (expert-system tool)` | `RCN-proton` | **B** | PROTON, expert-system tool | SIMPOS / ESP | TR-226 `trtm/tr0226.pdf` (21 pp.): frames, inheritance, attached procedures, knowledge sources and metarules, KS description format (Fig. 6, p. 10), FC/BC inference (pp. 11-13), debugging facilities (pp. 14-16), a sample knowledge base (farmer problem, pp. 18-21); TR-281 (16 pp.): rules translated to ESP (pp. 11-12), two applications; TR-227 (5 pp.); TM-189 (IPSJ 5K-1..4) | ESP classes, a rule-to-ESP translator | not stated | the sample KB's run; TR-281's translated ESP example (p. 11) |
| `NNH: Coordinator (kernel of the PSI programming system)` | `RCN-coordinator` | **B** | Coordinator (1984 design) | SIMPOS / ESP | TR-061 `trtm/tr0061.pdf` (13 pp.): experts, `e_program`, `e_window` with a translation table, the whiteboard, commands (lull, arouse, ...; pp. 6-8), class diagrams (pp. 12-13); the held SIMPOS later calls `#coordinator` (IFS 19, 32, 47, 58, 69) | the stand-in `psi/standin/coordinator.esp` | not stated | TR-061's command list and class diagram; the IFS call sites |
| `NNH: PHI (distributed deductive database)` | `RCN-phi` | **B** | KBMS PHI, deductive database | SIMPOS / ESP | TR-716 (9 pp.): query processing, HCT/P by partial evaluation, restrictors, DBML commands, worked examples (pp. 4-7), response times (p. 8); TR-280 (distributed query processing), TR-293 (superimposed codes), TM-174, TM-292 | a relational engine with DBML-like operations | not stated | TR-716's transformed queries; the response-time figure (shape) |
| `NNH: Time Warp router (parallel gridless wiring)` | `RCN-timewarp_router` | **B** | Time Warp LSI router | PIMOS / KL1 (INFERENCE) | FGCS'94 workshop `fgcs/1994/FGCS94jp-work6/94jLOGS1.pdf` (8 pp.): the Time Warp router, conflicts between concurrently routed nets (pp. 6-7), experiments; FGCS'92 `92ePVCK-1.pdf` (11 pp.): LSI-CAD on the PIM, lookahead routing on concurrent objects | held IFS 59 Time Warp simulator, IFS 58 router | not stated | the papers' experiment tables (reduced: same method, our nets) |
| `NNH: MASCOT (protein multiple alignment)` | `RCN-mascot` | **B** | MASCOT multiple alignment | PIMOS / KL1 (Multi-PSI, 92eRERR-7 p. 6) | FGCS'92 `92eRERR-7.pdf` p. 6-7: clustering, tree, DP alignment per cluster, KL1 on the Multi-PSI, Fig. 10 | held IFS 55 `aligndp` (3-D DP), IFS 76 `editalign` | not stated | Fig. 10's pipeline; aligndp's own outputs |
| `NNH: KL1 meta library (メタライブラリ)` | `RCN-meta_library` | **B** | KL1 meta-library | PIMOS / KL1 | FGCS'92 `92eRERR-5.pdf` p. 3, p. 7: full unification with occurs check, variable management, the major functions with their arguments (`unify(X,Y,Env,NewEnv)`, ...), speed 0.25-1.25 of the built-in; `92jOUT5.pdf` p. 7; `92jDEMO13.pdf` | KL1 vectors; callers among the held MGTP provers (not checked) | not stated | the function list; the speed ratio (shape) |
| `NNH: VISTA (parallel-program transformation and visualisation)` | `RCN-vista` | **B** | VISTA, reduction-tree visualiser | other (X Windows; FGHC traces from Panda) | FGCS'92 `92ePROE-1.pdf` (9 pp., E. Tick): the condensed reduction-tree layout algorithm and its figures; the held PIMOS compiler emits "debugging information for VISTA" (`pimos.tar.Z` `compiler/com3.kl1`, `depend.kl1`) | a trace of a KL1 run (our pimm traces could feed it) | not stated | the paper's figures for its benchmarks (shape) |
| `NNH: General-purpose microprogram assembler, PSI port` | `RCN-microassembler` | **B** | general-purpose microprogram assembler | other (DEC-10 Prolog; ESP port on the PSI) | TR-021 (37 pp.): kernel, machine-definition file (about 1000 lines), pre-processor, linker; ch. 4 the PSI-I microword tables 4.1-4.9 (pp. 29-36); TM-161 porting notes (`psi1_microassembler.md`) | none held of its inputs (no PSI microprogram source) | 3 person-months for the port (TM-161) | TR-021's tables 4.1-4.9 (assemble their examples) |
| `NNH: ACE structure editor (自動カスタマイズ構造エディタ)` | `RCN-ace` | **B** | ACE, auto-customising structure editor | UNKNOWN (PSI per `simpos/trtm_table.tsv`) | TM-634 (12 pp.): grammar customisation from pretty-printed text, structure-tree generation, the inference algorithm, C examples (pp. 3-11) | a grammar inferencer | not stated | the paper's C examples and generated trees (Fig. 5) |
| `NNH: Qute` | `REC-A4` | **B** | Qute, functional language based on unification | other (DEC-2060 / TOPS-20) | FGCS'84 `fgcs/1984/FGCS84en-proc/84eFLP1-2.pdf` (9 pp.): syntax, semantics, examples | none | not stated | the paper's examples |
| `NNH: Process-oriented GHC debugger (Maeda)` | NNH | C | Maeda's process-oriented GHC debugger | UNKNOWN | `92eRERR-5.pdf` p. 10: displays processes and streams in tree views, blocks or edits an input stream | - | - | - |
| `NNH: Parallel SUP-INF linear-inequality solver` | NNH | C | parallel SUP-INF solver | PIMOS (INFERENCE) | symposium slide `web/.../R&D90jp-sld/90jSLD05.pdf` p. 6 (one line); the SUP-INF method itself is Shostak 1977 (cited in `88eQUAL-3.pdf`) | - | - | - |
| `NNH: Concurrent Prolog interpreters and compiler` | NNH | C | Concurrent Prolog interpreters and compiler | UNKNOWN | TM-1260 pp. 41-43 (history: Shapiro's interpreter, three interpreters, Ueda-Chikayama compiler on Prolog) | - | - | - |
| `NNH: DUALS (discourse understanding)` | NNH | C | DUALS I-III | SIMPOS / ESP (DUALS-III on LTB; `88eIRT-7.pdf`) | FGCS'88 `88eIRT-7.pdf` (configuration, Fig. 1), `88eRandD-5.pdf`; video frames of DUALS-V2 (`notes/video.md`); a held DUALS component: the "Disambiguation filter for DUALS-3.5" (`morphana.tar` `OBJECT/select.esp`, `icotext.tar` `src/my_select.esp`) | LTB (partly held: IFS 37, 43, 47) | - | - |
| `NNH: EPSILON, EPSILON/One, EPSILON/EM (knowledge acquisition)` | NNH | C | EPSILON | UNKNOWN | `88eRandD-6.pdf` pp. 15-16; demo sheet `88jDEMO16a.pdf` | - | - | - |
| `NNH: CTAS, CTAS2 (knowledge acquisition)` | NNH | C | CTAS | UNKNOWN | `88eRandD-6.pdf` §7.2 pp. 16-17 (rules with certainty factors from element-trait tables) | - | - | - |
| `NNH: KNOA (DNA sequence knowledge base)` | NNH | C | KNOA | other (CHI-II; `88jDEMO13.pdf`) | demo sheet `88jDEMO13.pdf`; IPSJ `ipsj/118850_KJ00001338471.pdf` (CHI-II evaluated with KNOA) | - | - | - |
| `NNH: MECHANICOT (mechanical-design tool builder)` | NNH | C | MECHANICOT | UNKNOWN | `88eIRT-8.pdf` §7 p. 15; `88jDEMO17a.pdf` | - | - | - |
| `NNH: Mandala (knowledge programming)` | NNH | C | Mandala | other (Concurrent Prolog) | FGCS'84 `84eAPGC3-1.pdf` (10 pp., a design paper; not read closely, may be B) | - | - | - |
| `NNH: POPS (OR-parallel optimizing Prolog)` | NNH | C | POPS | UNKNOWN | FGCS'84 R&D report `fgcs/1984/RandD84en-rpt/84e004.pdf` p. 5 (one paragraph) | - | - | - |
| `NNH: TELL (NL-based software development)` | NNH | C | TELL | UNKNOWN | `84e004.pdf` p. 13 (one line) | - | - | - |
| `NNH: IRIS (NL information retrieval)` | NNH | C | IRIS | UNKNOWN | demo sheet `88jDEMO09a.pdf`; refs in `88eRandD-5.pdf` p. 14. (TM-085's IRIS, a 1984 Delta demo, is another program) | - | - | - |
| `NNH: QJ, QPC, QPC2 (proof compiler)` | NNH | C | QPC | UNKNOWN | `88eRandD-4.pdf` p. 10 (QPC, a sugared subset of QJ, the CAP constructive logic) | - | - | - |
| `NNH: FLIB` | NNH | C | FLIB | Multi-PSI / KL1 (TR-533) | TR-533 pp. 3-4, 21: a Multi-PSI program built on FLIB's predicates (call sites) | - | - | - |
| `NNH: Juan (deductive object-oriented DB language)` | NNH | C | Juan | UNKNOWN | `92eRERR-3.pdf` p. 23 (one line: an extension of CRL) | - | - | - |
| `NNH: KAISER / KIM (knowledge acquisition)` | NNH | C | KAISER | UNKNOWN | `84e004.pdf` p. 7 (a paragraph) | - | - | - |
| `NNH: WIREX (VLSI wiring expert system)` | NNH | C | WIREX | UNKNOWN | FGCS'84 `84eANGC1-2.pdf` p. 3 (Fig. 4); `84jGENP3.pdf` | - | - | - |
| `NNH: GDLO (DCG-based grammar language)` | NNH | C | GDLO | UNKNOWN | `84e004.pdf` pp. 10-11 | - | - | - |
| `NNH: NOR-YOKOSYMA (polynomial system)` | NNH | C | NOR-YOKOSYMA | other (C on UNIX, SUN3 and VAX) | TM-475 `trtm/tm0475.pdf` (5 pp., image only; p. 2 read on the image): aims at the Risch algorithm; rational arithmetic, polynomial GCD, factorisation, algebraic numbers | - | - | - |
| `NNH: SUPLOG compiler` | NNH | C | SUPLOG | other (CHI) | `88eRandD-3.pdf` p. 2 (environment for SUPLOG, a Prolog dialect); TR-425 p. 3 | - | - | - |
| `NNH: PTS (temporal-logic specification language)` | NNH | C | PTS | UNKNOWN | symposium slide `web/.../R&D88jp-sld/88jSLD12.pdf` p. 6 ("Practical Temporal Specification Language") | - | - | - |
| `NNH: FREEDOM (design-object representation)` | NNH | C | FREEDOM | UNKNOWN | `88eIRT-8.pdf` §4.2 p. 8 | - | - | - |
| `NNH: POOL (parallel object-oriented language) and its test programs` | NNH | C | POOL | UNKNOWN | `88eRandD-6.pdf` p. 23 | - | - | - |
| `NNH: ASTRON (hypothetical reasoning in ESP)` | NNH | D | ASTRON | PSI, ESP (title) | none beyond the title (TM-587 not on disk) | - | - | - |
| `NNH: GCL (planning/scheduling language)` | NNH | D | GCL | UNKNOWN | none (the FGCS'94 "GCL" is Huhns's Global Context Language) | - | - | - |
| `NNH: Performance-management OS (性能管理OS)` | NNH | D | performance-management OS | UNKNOWN | none (the `92jOUT5.pdf` p. 10 hit, and the archive hits for 性能管理, are the held Strategy Management Shell 性能管理シェル, IFS 8 `strtgysh.tar.Z`, TM-1130, another author's) | - | - | - |
| `NNH: Multitask-mix OS prototype` | NNH | D | multitask-mix OS | UNKNOWN | none | - | - | - |
| `NNH: FGHC system (FGHCシステム)` | NNH | D | FGHC system (TM-177, a user's guide not on disk) | UNKNOWN | none | - | - | - |
| `NNH: KL1 software simulator` | NNH | D | KL1 software simulator | UNKNOWN | none (TR-327's pseudo-parallel KL1 simulator is not shown to be it) | - | - | - |
| `NNH: A Collection of KL1 Programs, Part 1` | NNH | D | KL1 program collection | KL1 | none | - | - | - |
| `NNH: GHC processor in Prolog, GHC benchmark programs` | NNH | D | GHC in Prolog | Prolog | none | - | - | - |
| `NNH: XP'S (extended OR-parallel Prolog) and its simulator` | NNH | D | XP'S | UNKNOWN | none | - | - | - |
| `NNH: Talos (meta-unification language)` | NNH | D | Talos | UNKNOWN | none | - | - | - |
| `NNH: T (combinatory reduction language)` | NNH | D | T | UNKNOWN | none | - | - | - |
| `NNH: YAGLR (generalized LR parser)` | NNH | D | YAGLR | UNKNOWN | none | - | - | - |
| `NNH: Drit parser` | NNH | D | Drit | UNKNOWN | none | - | - | - |
| `NNH: LIFE-II, LIFE-Ω (Boolean-valued logic programming)` | NNH | D | LIFE-II | UNKNOWN | none | - | - | - |
| `NNH: MAID (man-machine interface for domestic affairs)` | NNH | D | MAID | UNKNOWN | reference only (`84e004.pdf` p. 20) | - | - | - |
| `NNH: KCM (knowledge conversation module), concept design` | NNH | D | KCM (conversation module) | UNKNOWN | none (KCM hits are the Knowledge Crunching Machine) | - | - | - |
| `NNH: CADLOG (CAD knowledge-processing language)` | NNH | D | CADLOG | UNKNOWN | references only (`84e004.pdf` pp. 17-18) | - | - | - |
| `NNH: AMIE (algebraic manipulation)` | NNH | D | AMIE | UNKNOWN | none | - | - | - |
| `NNH: PHOENIX (expert-system builder)` | NNH | D | PHOENIX | UNKNOWN | none | - | - | - |
| `NNH: SHOOTX (switching-system diagnosis)` | NNH | D | SHOOTX | UNKNOWN | none | - | - | - |
| `NNH: EXPRESS` | NNH | D | EXPRESS | UNKNOWN | none (IPSJ 33 5K-5/5K-6 name an `<EXPRESS>` inside EXTKERNEL; identity not shown) | - | - | - |
| `NNH: IDS (dialogue system)` | NNH | D | IDS | UNKNOWN | reference only (`88eRandD-5.pdf` p. 15) | - | - | - |
| `NNH: USSR (situation-oriented semantic representation language)` | NNH | D | USSR | UNKNOWN | none | - | - | - |
| `NNH: EPS (AI-oriented programming)` | NNH | D | EPS | UNKNOWN | none (the one hit is an OCR misreading of ESP) | - | - | - |
| `NNH: ToR'92 (dialogue management)` | NNH | D | ToR'92 | UNKNOWN | none | - | - | - |
| `NNH: TOEST (Prolog benchmark)` | NNH | D | TOEST | Prolog | none | - | - | - |
| `NNH: Extended Causal Ordering (causal analysis)` | NNH | D | extended causal ordering | UNKNOWN | none | - | - | - |
| `NNH: EBG / EBL experimental systems` | NNH | D | EBG/EBL systems | UNKNOWN | none (FGCS'88 KNOA-1's EBL is another author's; IFS `examds.tar` `diag/learn_ebg.esp`, class `make_ebg_rule`, is an EBG module inside the held adaptive diagnosis system, not this system) | - | - | - |
| `NNH: Occam-to-CMOS logic design support` | NNH | D | Occam-to-CMOS | UNKNOWN | none (Occam hits are INMOS papers) | - | - | - |
| `NNH: Parallel PARI on KLIC` | NNH | D | parallel PARI | KLIC / UNIX | none | - | - | - |
| `NNH: FE'92 (visual input of GHC programs)` | NNH | D | FE'92 | UNKNOWN | none | - | - | - |
| `HELD: Drawing-support program (作図支援プログラム)` | - | HELD-AFTER-ALL | LISP Machine drawing program | other (Symbolics LISP Machine) | TM-066 pp. 2-13 manual, pp. 15-35 printed Lisp source (§2) | a LISP Machine | 2 files | - |
| `HELD: GP-PRO (graphics display library)` | - | HELD-AFTER-ALL | GP-PRO | other (DEC-10 Prolog, SEILLAC-3) | TM-025 pp. 3-169 manual, pp. 171-195 printed Prolog source (§2) | a SEILLAC-3 display | - | - |
| `REC-S18` | `REC-S18` | **B** | printer system, spooler manipulator | SIMPOS / ESP | IPSJ 33rd convention 4D-12 `ipsj/114017_KJ00001330823.pdf` pp. 1-2: `virtual_printer`, `printer_spooler` inheriting `as_spooler`, the management file surviving shut-down, the manipulator's four functions (spool/direct mode, test print, cancel, operations on waiting files), remote printing; `overview-e.tex` lines 1271-1273, 1432-1435; `login.com` item; video menu `spooler` | file system, process classes, window menus | not stated | the paper's class structure and function list; the video's menu |
| `REC-S20` | `REC-S20` | **B** | Edips; graphics editor; pattern editor; document processing; kana-kanji | SIMPOS / ESP | Edips: TR-087 p. 8 (features, kernel), TM-126 p. 6 (menu, status line), TR-057 p. 9, video (`edips` window); graphics editor: `overview-e.tex` 1467-1469, probably the PSI graphics tool of TM-785 (INFERENCE, `RCN-graphics_tool`); kana-kanji: TM-229 pp. 7-8 (prose, C); pattern editor and document processing: names (D) | Pmacs, windows | not stated | Edips' menu and status line; for the graphics editor, TM-785 |
| `REC-S22` | `REC-S22` | **B** | system fonts | SIMPOS | the `.font` format decoded (f822); glyph sources held or public by the fonts rule (`psi/fonts/README.md`) | the fonts track (rows FONT-*) | - | the held fonts read back; screens without boxes |
| `REC-E3` | `REC-E3` | **B** | Common ESP 3.3 | other (SUN4 / SunOS, X11R4) | `ifs/INFO.tar.Z` member `cesp` (and `cesp.j`): "A guide to converting ESP programs to CESP programs": environment, built-in differences (`heap_vector`/`stack_vector` vs `impure_vector`/`pure_vector`, operators, I/O); the CESP Language Manual it cites is not held; a CESP system file, the Emacs mode `cesp-disp.el` (AIR, 1990), is held inside IFS `kwic-cesp.tar.Z` (`kwic_install.tar` member `kwic_etc/cesp-disp.el`) | espc and kl0 (ESP is held and documented) | - | the held CESP packages (IFS 14, 37, 43) compiling and running |
| `REC-A3` | `REC-A3` | **B** | SAM, computer algebra on the PSI | SIMPOS / ESP | IPSJ 39th 5L-10 `ipsj/117096_KJ00001335366.pdf`; thesis `theses/kobe_D2002848_takeshima.pdf` §3.3.2 pp. 59-64; algorithm reports TR-155, 181, 194, 329, 365, 463, TM-418, 475, 698 (`recreation_plan.md` A3) | bignums and polynomial arithmetic in ESP | 600 KB (IFS 27 abstract) | the algorithm reports' worked examples (reduced: no user manual) |
| `REC-A6` | `REC-A6` | **B** | FGCS'92 PIM/m benchmarks (pentomino, best-path, 15-puzzle) | PIMOS / KL1 | FGCS'92 `92ePIM-2.pdf` pp. 8-9 (programs, problem sizes such as best-path 90 K-nodes, speed-up figures); TM-1260 p. 30; TR-742 pp. 9-11; TR-799 pp. 11, 20-22; held: append, best-path's driver, a KLIB 15-puzzle (`environment_audit.md` §7); also held (archive sweep 2026-12-12): `pdss.tar.Z` member `sample/bestpath.kl1` (module `bestpath`, `go/3`, `go/4`, `test/0`; the PIMOS manual's `bestpath(a,z,Path)` example, INFERENCE) and IFS 74 `ldlib` samples `p_15p.kl1`, `p_15pm.kl1`, `tpa_15pm.kl1`; whether these are the paper's versions is not shown; no pentomino found | KL1, the load-distribution library (IFS 74) | - | the speed-up figures (shape) and the problems' known answers |
| `REC-S15` | `REC-S15` | C | KL0 tracer | SIMPOS (KL0 level) | `overview-e.tex` line 1171 ("debugs programs written in ESP at the KL0 machine" level), Fig. line 1094; the debugger's trace (TM-181) is another tool | - | - | - |
| `REC-S17` | `REC-S17` | C | magnetic tape system and manipulator | SIMPOS | `overview-e.tex` lines 1264-1268, 1437-1440 (initialise, save and restore disk files, CMT); IPSJ DPS 31-1 `ipsj/36239_IPSJ-DPS86031001.pdf` p. 7 (one sentence) | - | - | - |
| `REC-M5` | `REC-M5` | C | the real PIM/m CSP | PIM/m | TM-1213 (prose); the held pseudo CSP boots under P5b | - | - | - |
| `REC-O3` | `REC-O3` | C | PIMOS 1.x-3.5 | PIMOS | `man15`, `man30.j` §6.1, `primer25` (manuals of older versions; 3.6 is held) | - | - | - |
| `REC-M2` | `REC-M2` | D | `pimm_patch.com` | PIM/m | the name in `boot.init` | - | - | - |
| `REC-A5` | `REC-A5` | D | CAL cross system | SIMPOS | `man30.j` §6.1 and a commented `login.com` item (names) | - | - | - |
| `APP-S:helic2` | `APP-S:helic2` | **B** | HELIC-II, the missing 390 files | PIMOS / KL1 | §2: IFS 100 new HELIC-II held whole; FGCS'92 `92eRERR-7.pdf` | IFS 100 | - | IFS 54's own README file list |

## 4. Counts, and the recommended order

**Counts** (one row per program; S20 counted once, at its best-documented
part, Edips):

| Grade | NNH (70) | recreation entries (12) | partly held | all |
|---|---|---|---|---|
| A | 3 (font editor = S19, graphics tool, formula editor) | 0 | 0 | 3 |
| B | 11 | 6 (S18, S20, S22, E3, A3, A6) | 1 (helic2) | 18 |
| C | 23 | 4 (S15, S17, M5, O3) | 0 | 27 |
| D | 31 | 2 (M2, A5) | 0 | 33 |
| HELD-AFTER-ALL | 2 (TM-066, GP-PRO) | 0 | 3 (quixote, qxt_motif, rodin: BUILD) | 5 |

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
2. **PSI graphics tool** (`RCN-graphics_tool`; TM-785). It shares the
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
3. **Formula editor** (`RCN-formula_editor`; TR-171). Not a PSI program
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

**The B list, in order.**
1. SEMACS (`RCN-semacs`): extends the Pmacs we have, and CAP and Kappa use it.
2. The spooler manipulator and printer system (`REC-S18`): a system-menu
   item (video) and a `login.com` item; HARDCOPY needs it.
3. Edips and the graphics editor (`REC-S20`): Edips' menu and status line;
   the graphics editor follows from the A list's item 2.
4. Coordinator (`RCN-coordinator`): TR-061 checks and extends the existing
   stand-in that IFS applications call.
5. PROTON (`RCN-proton`): an ESP expert-system tool with a sample KB.
6. System fonts (`REC-S22`): the fonts track's own rows carry the work.
7. The KL1 meta-library (`RCN-meta_library`).
8. The Time Warp router (`RCN-timewarp_router`), on the held IFS 59 / 58.
9. MASCOT (`RCN-mascot`), on the held IFS 55 / 76.
10. The FGCS'92 benchmarks (`REC-A6`): pentomino and best-path.
11. The missing helic2 files (`APP-S:helic2`), from IFS 100.
12. PHI (`RCN-phi`): needs a relational engine first.
13. Common ESP (`REC-E3`): opens the held CESP packages on a host.
14. SAM (`REC-A3`): algorithms only, no user manual.
15. VISTA (`RCN-vista`), the microassembler (`RCN-microassembler`), ACE
    (`RCN-ace`) and Qute (`REC-A4`): tools or languages off this machine.

## 5. Dependencies shared across the list

- **Window drawing and bitmaps** (`as_graphics`, the window classes): font
  editor, graphics tool, Edips, SEMACS's display.
- **Pmacs** (S3, done): SEMACS, Edips.
- **The Librarian's install path** (S1): the graphics tool (and every
  package delivered as a `.com`).
- **KL1 libraries held in IFS**: Time Warp (IFS 59), the routers (IFS 58),
  alignment (IFS 55, 76), load distribution (IFS 74): the KL1 B items.

## 6. What did not change

C and D programs stay ACQUIRE rows (`NNH-nn`, and `REC-S15`, `S17`, `M2`,
`M5`, `O3`, `A5`). A report fetched later (104 of the 141 naming reports
are not on disk) may raise a grade; the KL1 meta-library, Mandala, DUALS
and SUP-INF are the likeliest (TM-976, TM-882 is a user's manual).

## 7. Open items

- `ref/pimm/ifs_rows.py` (outside this task's scope) still describes
  qxt_motif as needing "quixote.sav, not held" and quixote as needing "a
  UNIX client": both are held in IFS 11 (§2).
- Whether the PSI graphics tool (TM-785) is SIMPOS's "graphics editor"
  (`overview-e.tex` 1467) is INFERENCE.
