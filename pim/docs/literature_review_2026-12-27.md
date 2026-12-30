# Literature review and search: what we had been missing (2026-12-27)

Owner's request, 2026-12-27: "do another literature review and search to find what we had
been missing." Nobody was contacted. All accesses were made on 2026-12-27.

**The answer in short.** The biggest gap is not lost material. It is ICOT's own public
archive: **1,689 of the 2,203 TR/TM PDFs it links are not on our disk**, and several document
exactly the programs we carry as partial. Earlier passes fetched the reports of systems we do *not*
hold, and skipped those of systems we *do* hold. The second gap is material we hold and had not used:
the FGCS'88 and '92 demonstration booklets print screens, sessions, scores and one worked analysis for programs we are reconstructing.

## 0. Limits of this pass (read first)

- **No source site could be opened.** This cloud environment's network policy refuses every host
  tried (AIST, uedalab.jp, IPSJ, NDL, J-STAGE, CiNii, archive.org, bitsavers, Springer, Google
  Patents and others: proxy HTTP 403). WebFetch fails too. Only the search engine answered.
- So **nothing was downloaded**: there are no new files and no new checksums.
- About 50 web searches were run. For ICOT reports, the engine returns text from the contents page that
  the uedalab.jp mirror keeps for each report (`TRTM/TM/tm0090.html` and so on). That is how
  the contents below are known.
- The retries that `source_search_2026-12-14.md` §7 left for a browser (NDL full text, J-PlatPat) are
  **still not done**: those hosts are refused here as well. No negative is claimed for them.

Labels:
- **READ**: read on the page image of a held PDF in this pass.
- **LIST**: in the held archive lists `nonlocal/lit/trtm/TRlist.html` / `TMlist.html`; the PDF link is there.
- **INDEX**: the report's contents page, as the search engine reported it. The report was not opened.
- **INFERENCE**: this note's own conclusion.

Severity: **HIGH** = could replace an OURS or stopped part of a model; **MED** = gives an oracle or a
check; **LOW** = background.

## 1. The unfetched ICOT reports

Counted from the PDF links in the two held lists against the `trNNNN` / `tmNNNN` PDFs on disk:

| List | Linked | Held | Not held |
|---|---|---|---|
| TR | 898 | 210 | 688 |
| TM | 1,305 | 304 | 1,001 |
| Total | 2,203 | 514 | **1,689** |

Why they were missed (INFERENCE, from the notes):
- `named_not_held.md` starred and fetched the naming reports of the CITED-ONLY systems. For HELD systems it
  recorded "0/8 on disk" and similar, and no fetch followed.
- `simpos/trtm_table.tsv` matched titles by keyword. The convention collections' titles name no SIMPOS paper.

Terms: the same ICOT / AITEC terms as the 514 held ones (`nonlocal/LIT_MANIFEST.md` Rights A: free
academic use, unchanged), so they may be committed as `lit/trtm/` is.
URL form: `https://www.airc.aist.go.jp/aitec-icot/ICOT/Museum/TRTM/TM/TMpdf/tmNNNN.pdf` (TR: `TR/TRpdf/trNNNN.pdf`).

### 1.1 Fetch first

Every number here has a PDF link in the held lists and is not on disk.

| Report | Pages | What it covers | Evidence | Affects | Severity |
|---|---|---|---|---|---|
| **TM-078** IPSJ 29th convention, 37 papers (1984) | 74 | ICOT's and its contractors' papers of that convention. We list five 1984 SIMPOS papers of the 29th as NOT HELD: 4E-2 resources, 4E-6 windows, 4E-7 network, 4E-8 files, 4E-9 IPL. That they are inside was an INFERENCE from the title. **CONFIRMED 2026-12-28 on the page images: all five are** (PDF p30-31, 38-45), with 4E-3 to 4E-5 (p32-37) and the system tracer (p46-47) | LIST | network (S16, LIA-net), file system (S9), window system (S10), IPL | HIGH |
| **TM-090** IPSJ 30th convention (1985-01) | 75 | The series 「SIMPOSのプログラミング・システム」: overview, coordinator, window manipulator, editor, debugger/interpreter, library, compiler, error handling and help, kana-kanji conversion. Also PSI performance evaluation (1) and (2) | LIST, INDEX | S1-S6, S21, the kana-kanji input, E1 | HIGH |
| **TM-756** LTB操作説明書 (1989-07) | **469** | The operating manual of the Language Tool Box. TM-755 (48 pp.) is its functional description | LIST | ICOTEXT's LAX and SAX (now OURS), KWIC, CIL | HIGH |
| TR-362 LAX; TR-200 SAX; TR-367 and TM-556 SAX's debugging and development environment | 11, 16, 7, - | LAX: the dictionary's connection rules and format, and the sequential algorithm. TM-556: how SAX links to LAX and CIL | LIST, INDEX (TR-362, TM-556) | the ICOTEXT stand-ins of cloud/simpos-icotext | HIGH |
| **TM-860**, TR-795 GRAPE | 11, 18 | TM-860's appendices: **properties of the similarity matrix, and an algorithm for merging two of them**. TR-795: a fuzzy-clustering section | LIST, INDEX | GRAPE: `fuzzy_clustering` is reconstructed from Zadeh, and it stops at `make_oyako_relation/2`. `psi/readme/fuzclust.md` records all twelve GRAPE reports as not on disk | HIGH |
| **TM-433, TM-644, TM-1086** KWIC | - | A KWIC search system with flexible search; example search by structured keywords; LTB-KWIC and its problems, and its port to Kappa | INDEX | KWIC: the keyword editor that shows no window (FINDING) | HIGH |
| **TM-503** PIMOS機能設計書 (1988-05) | 102 | The PIMOS functional design: extensions to the kernel language, resource management, OS communication, exceptions, the shell, the KL1 compiler | LIST, INDEX | PIMOS semantics where only code is held; the shoen protocol | MED |
| **TR-719, TR-720, TR-837** GOG | 95, 84, 149 | The specification of 碁世代 (Japanese and English). TR-837: position recognition, local search, candidate-move generation, the parallel version, and game records of 1991 and 1992 | LIST, INDEX (TR-837) | GOG: a printed specification, and games as oracles | HIGH |
| **TR-886**, TM-673, TR-416, TR-748, TR-642, TM-1156 EUODHILOS | 73, 26, 14, 30, 48, - | A beginner's guide; functions and implementation; syntax description and parser generation (1988), revised in 1992 (TM-1156); proof on the sheet of thought; worked logics | LIST, INDEX (all but TR-886, TM-673) | EUODHILOS past the inference-rule window | HIGH |
| TM-751, TM-415, TM-428, TM-429, TM-637 COGITO | 40, 8, - | The system, context processing, the summary part, the man-machine interface, how importance is scored | LIST, INDEX | COGITO (`psi/readme/sum.md`): the runs with no oracle, and the missing `gen_menu_win` | MED |
| TR-809 PAPYRUS | 21 | Proof strategy, the proof editor, examples | LIST, INDEX | PAPYRUS's execute "fail!" | MED |
| TM-534, TM-568, TM-157, TM-241 CIL | -, -, 15, 5 | CIL's programming and debugging environment; partially specified terms and their built-ins; two CIL grammars | LIST, INDEX | CIL's hooks and tools (OURS) | MED |
| TM-434, TM-1163, TM-557, TM-944 | - | Support for writing controlled Japanese; meanings of its function words; LTB's sentence generator; topic and focus in generation | INDEX | ICOTEXT's sentence generation (FINDING), Utter | MED |
| TR-501, TM-657, TR-806, TM-1099, TM-1162, TM-1198 | -, -, 32, 9, 9, 23 | Toshiba's context-structure extraction; Oki's text-structure analysis | LIST, INDEX | DISC and TXTSTRCT: published rules and evaluation. Which report describes which package is **not established** | MED |
| TM-119 IPSJ 31st (1985); TM-351; TM-829 | 43, -, - | The PSI garbage collector and PSI evaluation (3); the PSI-II collector; SIMPOS volume compaction | LIST, INDEX | S13 (memory manager and GC), the disk model | MED |
| TM-151 IPSJ 32nd (1986); TM-132, TM-150 IEICE | 71, 13, 4 | The Multi-PSI overview and others | LIST, INDEX (TM-151) | Multi-PSI | LOW |
| TR-796 | 28 | The PIMOS load-balancing utility's manual | LIST | IFS 74 `ldlib`: a printed manual to run against | MED |
| TR-839, TR-840 | 8, 8 | PIMOS's programming environment: listener, inspector, variable monitor, performance tools | LIST, INDEX | a cross-check of the PIMOS tools | LOW |
| TM-1141, TM-1126 | 49, 111 | The IJCAI-91 booklet, with an outline of the **PSI/UX series**; the list of ICOT's demonstrations in 1991 | LIST, INDEX (TM-1141) | PSI-III; programs we may not know of | MED |
| TM-964 CAL 1.4, TM-676 APRICOT/0 | 68, 21 | User manuals | LIST | CAL; APRICOT/0's completeness, left unchecked in `named_not_held.md` | MED |
| TM-1051 LINUGA | - | An integrated environment for language analysis, with LUG and Quixote | INDEX | a system no pim document names | LOW |

The IPSJ digital library starts at the 33rd convention, so TM-078, 090, 119 and 151 are the only online
copies we know of for the 29th to 32nd.

## 2. Held but not used: the FGCS demonstration booklets

`nonlocal/lit/fgcs/1988/FGCS88jp-demo/` is in git: 30 PDFs, four pages or more per demonstration, with real
screens. Pages cited are the printed folios. Our notes cite only demos 1, 5A, 9A and 13. Read in this pass: all but
5A, 7A, 9A, 13, 14B, 15, 17B and 20 (demo 1 in part). Several were read at low resolution, so re-read a page before transcribing it.

| Demo, folio | What it shows (READ) | Cross-check against our model | Severity |
|---|---|---|---|
| **6A EUODHILOS**, 6A-3, 6A-4 | Four full desktops: intuitionistic type theory, Hoare logic, dynamic logic, and the input tools (`SOFT_KEYBOARD`, `wff_editor` drawing a formula tree, `logic_desk_calculator`). They print the syntax texts, inference and rewriting rules as laid out in their windows, axioms, and finished proofs on `SHEET_OF_THOUGHT` | Our run ends at an empty INFERENCE_RULE window. `psi/readme/euod.md` says "the only printed source for a rule's notation is the slides": **this is a second one, and it shows the finished state**. The held archive has `CALC/`, `WFFED/` and `PROOF/`, which our stage list never opens | HIGH |
| **18 GOG**, 18-2 to 18-4 | The analysis window 「解析(3.0)」: menu データ構造, 候補, 形勢, チューニング, 探索, 終了. A position with **every candidate move's score**, and one explained: Q15 = 16.30 (surrounding) + 15.00 (territory) = 31.30. A ladder read out for 40 moves | The held `ANALYSIS_M.ESP`, `CANDIDATE.ESP` and `TUNING.ESP` are this mode, and `psi/readme/gog_esp.md` never mentions it. The scores are a numeric oracle, but from the 1988 version; the held code is the 1992/93 release, so values may differ | HIGH |
| **5B CAL**, 5B-2 to 5B-4 | Four CAL 0.1 sessions with goals and answers: horse and man (3, 1), a constrained extremum (x = y = a/2), a crossing circuit, and a ones-counter, with program text | `psi/readme/cal_esp.md` runs none of them. The CESP CAL archive (No. 14) has near relatives as `ham.cal`, `lagrange.cal`, `cross.cal`, `count.cal`. The held CAL is 2.12, so the solver commands differ | MED |
| **3 DUALS-III**, 3-1 to 3-4 | The **LTB shell's icon screen**, the DUALS screen with its CPU-time monitor, a LAX segmentation, the module diagram, the text and 11 questions | The only LTB shell screen we have seen. The segmentation checks the LAX stand-in | MED |
| **9B IS3**, 9B-2 | One sentence taken through LAX, SAX and CIL, all three outputs printed | A worked example of the whole chain that ICOTEXT's stand-ins imitate | MED |
| **4A Kappa**, 4A-2 to 4A-4 | The structure editor for nested tables, the table and text sheets linked, the concept network, term retrieval | Screens for Kappa-II's front end | MED |
| **1 Performance meter**, 1-7-1 | The 64-PE display: default refresh 2 s, FEP#1 below PE01, #2 below PE05, #3 above PE62, #4 above PE58 | An oracle for pmeter's node diagram. `psi/readme/pmeter.md`: over 64 PEs it stops at blt 57 | MED |
| **1 PIMOS-S**, 1-5-1 | PIMOS on one PSI-II, each PE a software process, using the Multi-PSI's own microcode, with **pseudo-random scheduling so that a run can be repeated** | The predecessor of the held pseudo Multi-PSI. No pim note on the pseudo PIM/m mentions this scheduling | MED |
| **16A EPSILON/One**, 16A-4 | PSI network parts as a tree: LIA, DP, `nclia.d…` (cut off), NCP, switch, SP, one more | Agrees with `nclia.dat`, already found in held code (`simpos/subsystems/sweep_2026-11-24.md`) | LOW |
| 8 MENDELS ZONE, 7B Argus | MENDELS's 1988 screens with each window's purpose; Argus's worked `reverse` proof | An earlier MENDELS than the held one; an oracle for Argus/V | LOW |

### 2.1 FGCS'92 demo 22 is DISC (HIGH; run 2026-12-27)

`nonlocal/lit/fgcs/1992/FGCS92jp-demo/92jDEMO22.pdf`, pp. 117-120 (READ), 「文脈構造抽出実験システム」. The page
prints a 14-sentence text, its relation sequence, the constrained sequence after segmentation, the first structure
candidates, some preference rules with their scores, and the final structure:

`((1 ε (2 補足 3)) 詳細 (((4 補足 ((5 ε 6) 順接 7)) 並列 ((8 対比 9) 連接 10)) 順接 (11 詳細 (12 ε (13 ε 14)))))`

- **The input and the answer are both held.** Chapter 2 of `DATA/nemuri_a.data` in IFS 50 (`disc.tar.Z`) is this text,
  sentence for sentence, and `DATA/nemuri_d.data` holds this tree cut by paragraph (it says 説明 where the page says
  詳細). `nemuri` is the default file of the held `demo_menu.esp`. No note or test of ours had mentioned it.
- **What runs** (`psi/disc_nemuri.py`, `psi/readme/disc.md` "The nemuri text"): the held display draws the printed tree
  over the four paragraphs. The held generator produces every paragraph's printed tree.
- **Correction.** An earlier version of this section called the page a complete oracle for DISC. It is not, for this
  release: `segrule.tbl` is empty, `kankei.tbl` lacks some of the text's expressions (したがって, for one), and the held
  scorer puts the printed tree first for one paragraph of four. The page shows a system with more rules than were released.

## 3. Systems in no earlier list of ours

`named_not_held.md` swept report titles only, so systems shown without a named report were missed. All are from the
FGCS'88 booklet (READ). The held archives were
not searched for them in this pass.

| System | Demo | Platform as printed |
|---|---|---|
| LESSON, grammar learning from bracketed examples, with a parser generator | 6B | not stated |
| IS3, secretary's scheduling from Japanese text | 9B | LTB, CIL, ESP |
| Dialogue-model system (a car-sales dialogue, with SQL) | 10B | CIL on PSI-II |
| Operating-guidance dialogue (a video recorder) | 11A | uses LAX; machine not stated |
| Logic-device architecture design (datapath editor, pipeline simulator) | 11B | screens show SIMPOS's Pmacs |
| Map retrieval by cooperating agents (blackboard) | 19A | not stated |
| QR/ESP, qualitative reasoning (Tokyo University of Science); named once before, as a paper's platform | 19B | ESP |
| LINGUA (TM-1051; "LINUGA" in the INDEX is a misprint) | - | not stated |

## 4. Other sources

| Source | What it adds | Terms | Severity |
|---|---|---|---|
| Sato and Sakurai, "Qute: A Prolog/Lisp Type Language for Logic Programming", IJCAI 1983 ([record](https://mlanthology.org/ijcai/1983/sato1983ijcai-qute/)) | The abstract, as the search reported it, says Qute "has been implemented on **VAX/UNIX**". Our notes know only the DEC-2060 version (IFS 26). A UNIX copy is a second place a source may survive | not checked | MED |
| 『三菱AIワークステーション《MELCOM PSI/UXシリーズ》のハードウェアシステム』, Mitsubishi Denki Giho 1991-06 | Already held (Giho 9106); confirmed as the vendor's own PSI-III hardware article | - | - |
| Stanford copy of Chikayama, "Programming in ESP: Experiences with SIMPOS" ([PDF](https://stacks.stanford.edu/file/druid:bq041ps5554/bq041ps5554.pdf)) | The same title as the held TR-285. The Feigenbaum papers are a possible source of other ICOT handouts; the search found none | not checked | LOW |

**Searched, nothing new:** PSI-III microcode or pipeline; PIM/m timing beyond the known ICCD'90 paper (abstract only);
the printer, tape and mail; SAM; a surviving, restored or emulated PSI in 2025-26; PSI theses. These are search-engine
negatives only.

## 5. Missing pieces, ranked

New here, or known by title and never pursued. Value to the models, weighed against effort.

1. DISC's printed analysis of `nemuri`, with its input and answer held (§2.1; run 2026-12-27).
2. EUODHILOS's four finished screens: rule notation, proofs, formula editor, calculator (held, §2).
3. GOG's analysis mode: held code never run, with printed scores (held, §2).
4. The LTB manual (469 pages) with the LAX and SAX reports: a real source for ICOTEXT's OURS parts and KWIC. **2026-12-29:** TM-756 read for LAX and SAX, see `docs/simpos/ltb_lax_sax.md` (CIL and KWIC still to do).
5. The 1985 SIMPOS programming-system papers (TM-090).
6. The 1984 SIMPOS subsystem papers: network, files, windows, resources, IPL (TM-078, INFERENCE).
7. GRAPE's similarity-matrix appendices (TM-860) and fuzzy clustering (TR-795).
8. The three KWIC papers (TM-433, 644, 1086).
9. GOG's specification and game records (TR-719, 720, 837).
10. The EUODHILOS guide (TR-886) and the 1992 syntax revision (TM-1156).
11. CAL's four printed sessions (held, §2).
12. The LAX, SAX and CIL worked example, and the LTB shell screen (held, §2).
13. The PIMOS functional design (TM-503).
14. COGITO's five papers, including how it scores importance.
15. PIMOS-S's repeatable pseudo-random scheduling: check the pseudo PIM/m for it (held, §2).

Below the line: the discourse and text-structure reports; Kappa's front-end screens; the 64-PE meter; the PSI collectors (TM-119, TM-351); the seven systems of §3.

## 6. Acquisition asks

- **Network access, not a holder**, unblocks §1. The main computer can reach the archive and the cloud
  may not (owner, 2026-12-27), so fetch there: `python3 -I tools/fetch_trtm.py` gets the 73 reports of
  `acquisition_ask_list.md` §6 (§1.1's 56 and 17 related ones), and `--all` gets the rest.
- **Offline only:** ICOT Journal No. 25 (1991-01) has the LTB 2.1 introduction and the PSI installation team's report on
  Argonne; No. 27 (1991-07) has Kappa 2.1. Contents pages are held; the issues are print only (seven libraries, `psi_acquisition.md` §15).
- **Qute on VAX/UNIX:** ask with the existing Qute request.
- `acquisition_ask_list.md` §6 has these in its own form.

## 7. Owner decisions (2026-12-27)

The owner answered "The main computer can the cloud may not" (question 1) and "Do recommended" (the rest).

1. **Fetching** runs on the main computer: `python3 -I tools/fetch_trtm.py`.
2. **What to fetch:** the priority list first, then `--all`. The 505 held PDFs of `lit/trtm/` take 442 MB, so the rest
   would be about 1.5 GB (INFERENCE). The bulk stays on disk with checksums; commit only what a model cites.
3. **The held oracles start now:** DISC's `nemuri`, then EUODHILOS, then GOG's analysis mode.
   DONE 2026-12-27 for the FGCS'88 pages (branch `cloud/held-oracles`): 6A (`psi/readme/euod.md`; the left half of the
   dynamic logic proof is off the page), 18 (`psi/readme/gog_esp.md`; ladder and captures match, the candidate values
   are version 8.1's), 5B (`psi/readme/cal_esp.md`; all five goals match). 9B and 3 (`psi/readme/icotext.md`) and 1-7-1
   (`psi/readme/pmeter.md`) compared only: the held `pmeter` is another program than the page's.
4. **No new OURS work on LAX and SAX** until TM-756 and TR-362 are read. What is built stays, labelled OURS.
5. **§3's systems are recorded** in `named_not_held.md` §6; none is built until §5's list is done.
