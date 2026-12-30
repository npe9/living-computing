# Systems the ICOT TR/TM titles name, checked against what we hold

Written 2026-12-04. `icot_software_survey.md` §4 and `apps_plan.md` §6
list system software that is lost. They miss research systems that only
the titles of ICOT reports name, such as APRICOT/0 (TR-363, TM-667,
TM-676). This file sweeps every title in the two ICOT report lists for
named systems, programs, tools and languages. Each one is checked against
the archives on disk. A docs-only job: nothing was downloaded, built or
run.

## 0. Counts

- **Titles swept**: `docs/nonlocal/lit/trtm/TRlist.html`, 908 TR
  entries, and `TMlist.html`, 933 TM entries, in Japanese and English.
  The entries include 18 withdrawn or renumbered numbers (登録抹消, 欠番),
  2 blank TR entries and some TM entries that only stand for a
  conference collection. The lists print each title cut to a fixed column
  width, so some titles stop mid-phrase (TR-020 "... (POPS) in").
- **Systems found: 108** (one table row each; §4)
  - **HELD: 38.** The system is in `docs/nonlocal/`, verified by listing
    the archive member in this session; 2 of the 38 (TM-066's
    drawing-support program, GP-PRO) are printed whole in a held report,
    found by `reconstruction_survey.md` on 2026-12-12 (§2), and 5 more
    were found the same day in the reports fetched for the survey
    (`LIT_MANIFEST.md` addendum 2026-12-12): the KL1 meta-library
    (TM-976), A Collection of KL1 Programs (TM-311), the GHC processor in
    Prolog with its benchmarks (TM-439), TOEST (TM-451) printed whole, and
    "EPS" (TM-594), which is the list's misprint for ESP. For 4 of the 31 found by the sweep, the identity
    of the package with the named system is INFERENCE: the package never
    uses the name, and the match rests on its description and
    references. These are COGITO, Consort, the PIMOS load-balancing
    utility and the multiple-alignment editor.
  - **HELD-PART: 7.** One component, one version or one sub-module is on
    disk; the rest is not.
  - 9 of the 38 the 2026-12-04 sweep found held are held under another catalogue title, and the survey
    never names them (§2): 4 HELD, 5 HELD-PART.
  - **PUBLIC: 0.** The whole IFS tree (`ifs/`, fetched 2026-11-20) and the
    rest of the ICOT archive's software (`icot-other/`) are now on disk.
    So an IFS package counts as HELD here, not PUBLIC as it did in the
    survey's §3. No system in the table was found downloadable but not
    on disk.
  - **CITED-ONLY: 63** (70 until 2026-12-12, then 68). Only the reports name it;
    no copy was found in any held archive. `reconstruction_survey.md`
    grades each by how much held text documents it (A to D).
- **Naming reports**: 290 distinct TR/TM numbers name the 108 systems;
  139 of them are on disk (`lit/trtm/`, `tm/`, `tr/`, top level): 33 at
  the sweep, 106 more starred on 2026-12-12 (105 fetched for
  `reconstruction_survey.md`, and TM-475 from the SAM search). Of the 125
  that name the 70 systems CITED-ONLY at the sweep, 123 are on disk;
  TM-688 and TM-1168 are not in the archive (HTTP 500, no link in
  `TMlist.html`).
  - 74 systems have at least one naming report on disk (15 at the sweep).
  - 63 of those 74 are CITED-ONLY: every CITED-ONLY system now has one.
- **The stack itself is excluded from the 108**: SIMPOS, ESP, KL0, PIMOS,
  PDSS, VPIM, KLIC and ParaGraph. About 65 titles name them. They are the
  subject of the survey's §1-§2 and are all HELD or already listed in §4.

Labels as in `icot_software_survey.md`.
- **READ**: opened in this session (the README, the abstract page or the
  member listing named in the row).
- **CATALOGUE**: from a title alone. Every report in the table is
  CATALOGUE evidence unless its row says otherwise.
- **SECONDARY**: from another pim document, not re-opened here.
- **INFERENCE**: this file's own conclusion, labelled where made.

The "ran on" column says where each platform claim comes from: the title,
an IFS page, an archive README, or another pim doc. UNKNOWN means no held
evidence says.

## 1. Method (so the counts can be re-derived)

1. **Rows.** Every entry of both lists was parsed by display column (East
   Asian wide characters count 2). Unlinked entries, the ones with no PDF
   on the site, were included: TM-688 "EPSILON/EM", TM-1168, TR-221,
   TR-305, TR-542, TR-900.
2. **Reading.** Every title was read once in full. A second pass listed
   the titles that no system name had matched but that carry a tool word
   (manual, guide, 手引, 説明書, tool, editor, debugger, simulator,
   compiler, 処理系, 環境, OS, solver, prover). This pass added TR-164,
   TM-066, TR-171, TM-634, TR-471/TM-787, TM-1322, the Consort and
   alignment-editor titles, and the Maeda debugger series.
3. **A name's reports.** Each row has one title pattern: the name, or for
   an unnamed tool its title words. The report column is every title that
   matches. A title matched by description rather than by name is said so
   in the row's note.
4. **Holdings.** Every tar archive under `docs/nonlocal/` (`.tar.Z`,
   `.tgz`, `.tar.gz`) was listed with Python `tarfile`. That covers the
   eight top-level archives, `klic-2.002.tgz`, `ifs/`, `icot-other/`,
   `cmu/` and `pim-m/`.
   - 363 of the 364 archives listed. The exception,
     `icot-other/Museum/FinalEval/GIF/tm1216.tgz`, is a report archive.
   - The listing gave 42,731 file and member paths. Each name was
     searched in those paths.
   - Not opened: `.lzh` and `.zip` files, single-file `.Z` files, and
     archives nested inside archives. About 100 such files exist; they
     count only by their own names.
   - A path hit is not a status. `makefile.iris`, `siflib`, `pool.kl1`,
     `expression.c`, `individuals/*.gif` and `missfont.log` were all
     false.
   - So each archive's documentation members were also searched by name
     and by TR/TM number: README, DOC, INSTALL, MAN, `*.tex`, `*.j`.
   - So were the 100 IFS abstract pages (`ifs/_catalogue/abst/NNN.html`).
   - For the CITED-ONLY systems, the full text of every archive member
     under 1.5 MB was searched as well, in two passes. Both passes kept
     one hit per name per archive.
   - **Pass 1**, case-sensitive: GCL, SUP-INF, KNOA, EPSILON, CTAS, DUALS,
     Mandala, MECHANICOT, PHOENIX, SHOOTX, WIREX, COGITO, Juan, YAGLR,
     QPC and Talos.
   - **Pass 2**, case-insensitive, for every name in §3's top 10: proton,
     astron, semacs, mascot, "time warp router", font_editor/"font
     editor", microassembler, マイクロプログラム・アセンブラ, 図形ツール,
     coordinator, and "kbms phi"/"phi system".
   - No copy of any of these turned up. The hits that matter are quoted
     in the rows.
   - Two of the hits show SIMPOS classes being called, not their code.
     `#coordinator` is used by the ESP code of IFS 19, 32, 47, 58 and 69
     (`:whiteboard`, `:information`, `:login_user`), and EUODHILOS uses
     `#font_editor`.
   - The other hits were dictionary entries (a tagger lexicon, PROSITE
     `proton_translocation`, a CIL word list), flex's `SYM_EPSILON`, and
     bytes inside audio files.
5. **On disk.** A report counts as on disk if a PDF named `trNNNN`/`tmNNNN`
   or `TR-NNNN`/`TM-NNNN` exists anywhere under `pim/`. There are 395 such
   files, most of them in `docs/nonlocal/lit/trtm/`. Their contents were
   not read for this file: they have no text layer.
6. **Survey column.** It says whether the system's name occurs anywhere in
   `icot_software_survey.md` or `apps_plan.md`.

**Excluded, by rule.**
- **Machines**: PSI, PSI-II, PSI/UX, CHI, Multi-PSI, PIM-D, PIM-R,
  PIM/m, PIM/p, PIM/c, PIM/i, PIM/k, Delta, Mu-X, MPPM, HPM, Bagel and the
  switching-unit chip. Their software (KL0, the PIM KL1 back ends) is in
  the survey.
- **Outside systems that ICOT only reported on**: OBJ2 (TR-097), EKL
  (TM-101), UNIX netnews (TM-404, a user's guide; SECONDARY, per
  `simpos/subsystems/notes/trtm_progsys.md`) and PARI itself. The ICOT
  parallel port of PARI is a row.
- **Methods, theories and formalisms**: KABU-WAKE, MRB, Piling GC, WTC,
  LK-to-NK, Alexander templates, JPSG, LFG, GPSG, DCKR, SFTB, logic μ,
  Ascription.
- **Documents that are not about one system**: proceedings and
  conference collections, and the KL1 and ESP primers.
- **Unnamed one-off experiments** whose title is a research question
  rather than a program. The unnamed tools kept are those with a manual
  or user's guide, or that belong to the PSI or PIMOS environment.

## 2. Held under another title: what the survey had missed

The survey lists these packages by their catalogue titles, which do not
name the system. Each is backed by the evidence in its row (READ unless
the row says otherwise).

- **APRICOT/0** is inside IFS 21 KNOV (`kbms-clp/simpos/knov.tar.Z`).
  - The KNOV README lists 14 ESP files under `<< Apricot/0 >>`:
    `src/system/atms.esp`, `ratms.esp`, `net.esp`, `node.esp`, `env.esp`
    and the rest.
  - It cites the APRICOT/0 Users Manual as TM-0676.
  - It runs on PSI-II, SIMPOS 5.1.
  - So APRICOT/0, previously recorded as not held (TR-363, TM-667, TM-676
    with no copy), is held as embedded in KNOV.
  - **Complete** (checked 2026-12-28): TM-676 PDF p20 lists 22 files. The 14
    are those KNOV uses; the other 8 and the manual's two examples are in the same
    directory. It runs and gives the printed results (`psi/readme/apricot.md`).
- **SAX** = IFS 41 "The Syntactic Analyzer" (`synana.tar.Z`, `PARSER/sax`;
  abstract 041).
- **LAX** = IFS 37 "Morphological Analyzing Program" (`morphana.tar.Z`
  README "What is LAX system?").
- **COGITO** = IFS 45 "Summarizing Support System". Its README's
  references are the three COGITO papers. That this package is COGITO is
  INFERENCE.
- **ANDOR-II** is the language of IFS 30 PPSS (`ppss.tar.Z` README:
  "ANDOR-II program is compiled and executed on Multi-PSI").
- **Metis, Multi-PSI version**, is `metis/` inside IFS 61 MENDELS ZONE
  (18 ESP/KL1 files). It is the term-rewriting Metis (READ):
  - `metcpc.kl1` is headed "superposition process for Knuth-Bendix";
  - `metis_command.` defines "Knuth - Bendix (automatic execution)";
  - the files use rewrite, narrowing and equations throughout.
- **GRAPE**: IFS 29 is "a sub-module of ... GRAPE".
- **LTB** in parts:
  - IFS 47 is LTB-KWIC.
  - IFS 37's `doc/overview.tex` is the LTB/LAX overview.
  - IFS 43 is a CESP port of LTB v2.1's sentence generator.
- **BUP**: `BUP/bup.esp` is in IFS 28 EUODHILOS, and `sample/bup.kl1` is in
  PDSS.
- Report-to-package links the survey did not make (the packages were
  already rows):
  - IFS 24 BMTP is TM-086 (its README cites it).
  - IFS 52/53 GOG is "Go Generation"/GOSEDAI (TR-545, TR-717 to TR-720,
    TR-837).
  - IFS 63 Consort is the solver of TR-738/TM-1199 (INFERENCE).
  - IFS 74 is probably TR-796's "PIMOS load-balancing utility"
    (INFERENCE).
- Printed whole in a held report (found 2026-12-12 by
  `reconstruction_survey.md` §2, READ on the OCR of every page):
  - the **drawing-support program** of TM-066, a LISP Machine program:
    manual pp. 2-13, Lisp listings pp. 15-35;
  - **GP-PRO**, TM-025, a DEC-10 Prolog package for the SEILLAC-3
    display: manual pp. 3-169, Prolog listing pp. 171-195.
  Neither ran on the PSI or the PIM.

## 3. Which CITED-ONLY systems matter for this machine

Ranked by what they ran on, and then by how close they are to work under
way: SIMPOS usable for a tutorial, PIMOS applications, the microcode.
Systems with a stated PSI or PIMOS platform come first. Those whose
platform is only an INFERENCE come next. UNKNOWN platforms are below the
list.

1. **General-purpose microprogram assembler, PSI port** (TR-021, TM-161;
   both on disk).
   - TR-021 (1983) is a general-purpose microprogram assembler. TM-161
     (1986) ports a general-purpose assembler to the PSI.
   - It is the only ICOT microcode tool that a title names. No
     microassembler is held for the PSI or for the PU
     (`literature_gaps.md`).
   - READ 2026-12-08 (`psi1_microassembler.md`): TR-021 chapter 4 prints
     the PSI-I microword's fields and encodings (lineage for the PU's
     DSTF/SC1F/SC2F/ALF, not its encoding); TM-161 is porting notes only.
2. **PSI font editor** (TM-112, TM-115 on disk).
   - It is on the EXPERTS menu of SIMPOS 2.10 (TM-181; SECONDARY, per
     `trtm_progsys.md`).
   - EUODHILOS calls `#font_editor`.
   - Being reconstructed: `recreation_plan.md` S19.
3. **SEMACS** (TM-639 and, since 2026-12-12, TM-784 on disk: TM-784 is its install guide and command reference, survey grade A). The
   structure-editing extension of Pmacs, in ESP.
4. **PSI graphics tool** (TM-785 on disk, read in `trtm_progsys.md`).
5. **Coordinator** (TR-061 on disk). A 1984 design for the kernel of the
   PSI programming system. Cited in `simpos/source_notes.md`.
6. **PROTON**, the expert-system tool on the PSI (TR-226, TR-281 on disk;
   TR-227, TM-189 related).
7. **PHI**, the distributed deductive database on PSI/SIMPOS (4 of 6
   reports on disk; `icot_databases.md` §2.3).
8. **ASTRON**, hypothetical reasoning in ESP (TM-587, on disk since
   2026-12-12: its appendix B is a usage guide, survey grade A). The
   same field as the held APRICOT/0.
9. **Time Warp router** (TR-805, TR-830, TM-1250). From the group that
   wrote the held IFS 59 Time Warp logic simulator. It ran under PIMOS:
   INFERENCE.
10. **MASCOT** (TR-725, TR-728). Protein alignment by 3-dimensional DP,
    the method of the held IFS 55. That it ran under PIMOS is INFERENCE.

Next in line:
- GCL (TM-1137, TM-1164, TM-1201), a parallel planning language,
  probably PIMOS.
- The parallel SUP-INF solver (TM-825; TM-882 is its user's manual; both on disk since 2026-12-12, survey grade A).
- The KL1 meta library (TM-976, a manual). Held after all (2026-12-12):
  TM-976's appendix C prints its source.
- The Maeda process-oriented GHC debugger series (TM-800 to TM-1172).
- The drawing-support program (TM-066 on disk; its author wrote TM-125
  on the SIMPOS window system). Held after all (2026-12-12): TM-066 is a
  LISP Machine program, printed whole in the report (§2).

Two groups do not matter for this machine:
- **1983-84 reports** that predate the SIMPOS papers (TR-055 to TR-059,
  1984-04): Mandala, XP'S, POPS, TELL, GDLO, CADLOG, WIREX, MAID,
  KAISER/KIM, GP-PRO, the Concurrent Prolog implementations. No held
  evidence gives their hosts. That they did not run on the PSI is
  INFERENCE.
- **UNIX and KLIC systems**: the PARI port (title) and, probably, YAGLR
  and Drit.

## 4. The table

Report column: number, list date (yy.mm; "n.d." where the list prints
none), first author as printed. `*` means the report's PDF is on disk.
"On disk" is naming reports on disk out of naming reports. "Survey"
means the name occurs in `icot_software_survey.md` or `apps_plan.md` as
they were at master `8fb13eec`, before the links to this file were added.

| System | Reports naming it | On disk | Status | Where held / evidence | Ran on | Survey | Note |
|---|---|---|---|---|---|---|---|
| APRICOT, APRICOT/0 (hypothetical reasoning) | TR-363 (88.04, 井上克已); TM-667 (89.06, 井上克已); TM-676 (89.06, 太田好彦) | 0/3 | **HELD** | inside IFS 21 `knov.tar.Z`: README file list `<< Apricot/0 >>`, 14 ESP files in `src/system/` (`atms.esp`, `ratms.esp`, `net.esp`, ...), reference "APRICOT/0 Users Manual ... TM-0676" (READ). TR-363's 1988 APRICOT = the /0 version: INFERENCE | PSI-II / SIMPOS 5.1, ESP (KNOV README, READ) | no | previously recorded as not held; held as embedded in KNOV, completeness against TM-676 not checked |
| SAX (Sequential Analyzer for syntaX and semantics) | TR-200 (86.09, 松本裕治); TR-367 (88.04, 山崎重一郎) | 0/2 | **HELD** | IFS 41 `synana.tar.Z` ("The Syntactic Analyzer"): abstract 041 "SAX ... system is a syntactic a[nalyzer]", member `PARSER/sax` (READ); SAX grammar also in IFS 34 `lug-fse.tar.Z` `FSE/SAX-Grm/` | PSI / SIMPOS, ESP (IFS 41 page) | no | TR-367's SAX debugging environment: not identified |
| LAX (Japanese lexical analyser) | TR-362 (88.03, 杉村領一) | 0/1 | **HELD** | IFS 37 `morphana.tar.Z` ("Morphological Analyzing Program"): README "What is LAX system?", `doc/overview.tex` "A Japanese Lexical Analyzer LAX" (READ); used by IFS 44 and 46 (abstracts) | UNIX / CESP; `_simpos/` files also present (READ) | no | |
| COGITO (summarising support system) | TM-415 (87.11, 小松英二); TM-751 (n.d., 安原 宏) | 0/2 | **HELD** | IFS 45 `sum.tar.Z` ("Summarizing Support System"): README references are three COGITO papers, the last "Summarizing Support System COGITO" (1989) (READ). Identity: INFERENCE (the README never says "this is COGITO") | PSI / SIMPOS, ESP (IFS 45 page) | no | |
| Go Generation / GOSEDAI / GOG (Go) | TR-545 (90.04, N Sanetika(AIR)); TR-669 (91.07, S.Sei); TR-717 (91.12, N.Sanechika); TR-718 (91.12, S.Sei); TR-719 (91.12, 実近憲昭); TR-720 (91.12, N.Sanechika); TR-837 (93.04, 清 慎一); TM-618 (88.11, 実近憲昭) | 0/8 | **HELD** | IFS 52 `gog-esp.tar.Z` (abstract cites TR-717, TR-720), IFS 53 `gog-kl1.tar.Z` (abstract cites TR-718) (READ) | PSI / SIMPOS ESP; Multi-PSI / PIMOS KL1 (IFS pages) | yes | |
| Boyer-Moore theorem prover in Prolog (BMTP) | TM-049 (84.03, 藤田 博); TM-086 (84.11, no author printed) | 0/2 | **HELD** | IFS 24 `bmtp.tar.Z`: README cites "... Theorem Prover in Prolog User's Manual. ICOT TM-086, 1984" (READ) | UNIX, SICStus Prolog (IFS 24 page) | yes | |
| Consort (combined nonlinear-inequality solver) | TR-738 (92.02, 大木 優); TM-1199 (92.08, 大木 優) | 0/2 | **HELD** | IFS 63 `consort.tar.Z`: README "Consort ... solve nonlinear inequalities by combining three primitive constraint solvers" (READ). Identity with the two Japanese titles: INFERENCE (titles match the README; the titles do not say Consort) | Multi-PSI / PIMOS, KL1 (IFS 63 page) | yes | both titles matched by description, not by name |
| Kappa, Kappa-II, Kappa-P | TM-674* (89.06, 河村元夫); TM-1041* (91.05, 五十嵐務); TM-1246* (93.03, 椿野宣行); TM-1258 (93.04, 阿比留幸展); TM-1266* (93.05, 河村元夫) | 4/5 | **HELD** | IFS 12, 13, 87 | PSI / SIMPOS; PIM / PIMOS; KLIC (IFS pages) | yes | |
| Quixote, micro-Quixote | TR-601* (91.01, 森田幸伯); TR-845* (93.05, K.Yokota); TR-889* (94.08, K.Yokota); TR-890 (94.09, S.Tojo); TM-1142* (91.12, 横田一正); TM-1202 (92.08, 安川秀樹); TM-1272* (93.07, 高橋千恵); TM-1275* (93.07, 西岡利博); TM-1282 (93.08, H.Tsuda); TM-1285 (93.09, 津田 宏); TM-1305* (94.07, 高橋 千恵); TM-1307* (94.07, 新部 裕); TM-1319* (95.01, C.Takahashi) | 9/13 | **HELD** | IFS 11, 79, 80; `icot-other/Museum/SOFTWARE/QUIXOTE/` | Multi-PSI / PIMOS; KLIC; UNIX (IFS pages) | yes | |
| CAL, Set CAL | TR-364 (88.04, K.Sakai); TR-419 (88.09, 相場 亮); TR-537 (90.02, K.Sakai); TR-729 (92.01, R.Aiba); TM-422 (87.12, K.Sakai); TM-464 (88.02, 坂井 公); TM-963 (91.01, Y.Sato); TM-964 (91.01, 相馬 亮); TM-1032 (91.02, S.Sato) | 0/9 | **HELD** | IFS 14 (CESP), 19 (ESP); Set CAL: `cal2.12/setgb212.slv` in IFS 19 (INFERENCE from the file name) | PSI / SIMPOS; UNIX / CESP (IFS pages) | yes | |
| CHAL, P-CHAL | TR-592 (90.09, K.Sato) | 0/1 | **HELD** | IFS 15, 17 | PSI / SIMPOS; Multi-PSI / PIMOS | yes | |
| GDCC | TR-713 (91.11, David J.Hawley); TR-750 (92.03, S.Terasaki); TM-1251 (93.03, A.Aiba) | 0/3 | **HELD** | IFS 18, 88 | Multi-PSI / PIMOS; KLIC | yes | |
| CIL (linguistic knowledge description language) | TM-157 (86.03, 奥西稔幸); TM-241 (86.11, 郡司隆男); TM-242* (86.11, 天沼敏幸); TM-715* (89.06, 鈴木隆之) | 2/4 | **HELD** | IFS 40 `cil.tar.gz` | PSI-II / SIMPOS, ESP | yes | TM-242, TM-715 manuals on disk |
| KNOV (knowledge verification) | TM-927* (90.07, 田中立二) | 1/1 | **HELD** | IFS 21 `knov.tar.Z` | PSI-II / SIMPOS, ESP | yes | |
| EUODHILOS | TR-416 (88.07, 沢村 一); TR-426 (88.10, H.Sawamura); TR-430 (88.10, T.Minami); TR-492 (89.10, T.Minami); TR-505 (89.09, T.Minami); TR-637 (91.03, H.Sawamura); TR-642 (91.05, H.Sawamura); TR-748 (92.03, H.Sawamura); TR-886 (94.08, T.Minami); TM-576 (88.07, H.Sawamura); TM-615 (88.10, T.Minami); TM-673 (n.d., 佐藤 かおる); TM-810 (89.10, T.Minami); TM-812 (89.10, 南 俊朗); TM-839 (89.12, 南 俊朗) | 0/15 | **HELD** | IFS 28 `euod.tar.Z` | PSI / SIMPOS, ESP | yes | |
| PAPYRUS | TR-809 (92.10, H.Kawada) | 0/1 | **HELD** | IFS 23 | PSI / SIMPOS, ESP | yes | |
| Argus/V | TR-176 (86.05, T.Kanamori) | 0/1 | **HELD** | IFS 31 | Multi-PSI / PIMOS, SIMPOS | yes | |
| ExReps | TR-506 (89.09, J.Tanaka); TR-509 (89.09, J.Tanaka) | 0/2 | **HELD** | IFS 6 | PSI / PIMOS, pseudo Multi-PSI | yes | |
| AYA | TR-635 (91.03, 近山 隆); TR-652 (91.05, 寿崎かすみ); TR-831 (93.02, K.Susaki); TM-1206 (92.08, 寿崎かすみ); TM-1242 (93.02, 寿崎かすみ); TM-1256 (93.04, 石田茂) | 0/6 | **HELD** | IFS 73 (README cites TM-1206) | Multi-PSI, PIM/m / PIMOS 3.5+ | yes | |
| co-LODEX | TR-375 (88.05, F.Maruyama); TM-1129 (91.10, 澤田秀穂) | 0/2 | **HELD** | IFS 66 `colodex.tar.Z` | PIM, Multi-PSI / PIMOS | yes | |
| Co-HLEX | TR-707 (91.10, T.Watanabe); TR-759 (92.04, 渡辺俊典); TR-771 (92.04, T.Watanabe) | 0/3 | **HELD** | IFS 65 (README cites TR-631) | Multi-PSI, PIM / PIMOS | yes | |
| HELIC-II, new HELIC-II | TR-743 (92.03, K.Nitta); TM-1114 (91.09, 新田克己); TM-1150 (92.01, 新田 克己); TM-1297 (94.05, 新田克己); TM-1301 (94.06, K.Nitta) | 0/5 | **HELD** | IFS 54, 100 | PIM, Multi-PSI / PIMOS; KLIC | yes | |
| MGTP, CMGTP | TR-761 (92.04, R.Hasegawa); TR-763 (92.04, 井上克已); TR-868 (94.04, 長谷川隆三); TR-873 (94.04, 赤植淳一); TR-885 (94.08, R.Hasegawa); TR-894 (94.10, M.Fujita); TM-1271 (93.06, 長谷川隆三); TM-1286 (93.10, 長谷川隆三); TM-1294 (94.04, 長谷川隆三); TM-1303 (94.06, R.Hasegawa) | 0/10 | **HELD** | IFS 22, 81, 82, 90, 91, 92 | PIM / PIMOS; UNIX | yes | |
| MENDEL, MENDELS ZONE | TR-785 (92.07, 本位田真一); TM-144 (85.11, S.Honiden); TM-152 (86.01, 内平直志); TM-624 (n.d., 伊藤 美香子); TM-1241 (92.12, 内平直志) | 0/5 | **HELD** | IFS 61 `mendels.tar.Z` (abstract: "MENDEL objects are represented by high-level Petri nets"); the 1985 Prolog MENDEL (TM-144) as such: not identified | Multi-PSI / PIMOS, SIMPOS | yes | |
| cu-Prolog | TR-857 (93.11, H.Tsuda); TM-754 (89.07, H.Tsuda); TM-801 (n.d., 津田 宏); TM-804 (89.09, 津田 宏); TM-952 (91.01, 津田 宏); TM-984 (91.01, H.Tsuda); TM-1117 (91.10, 津田 宏); TM-1160 (92.02, 津田 宏) | 0/8 | **HELD** | IFS 9; `icot-other/pub/cuprolog/` (README cites TM-1160) | UNIX (and MS-DOS builds in `pub/`) | yes | |
| Distributed Pool | TR-908 (95.02, M.Yamauchi) | 0/1 | **HELD** | IFS 86 | PIM / PIMOS; KLIC | yes | |
| Helios | TM-1317 (94.10, 和住 誠一郎); TM-1318 (95.01, H.Tsuda) | 0/2 | **HELD** | IFS 89 | UNIX | yes | |
| PerformanceMonitor | TM-887 (90.08, 田口 毅); TM-1064 (91.06, 谷 葭) | 0/2 | **HELD** | IFS 62 `pmonitor.tar.Z` = TM-1064 by title; TM-887 (a meta-interpreter monitor, 1990) the same tool: INFERENCE | pseudo Multi-PSI / PIMOS | yes | |
| Strategy Management Shell | TM-1130 (91.11, Y.Kanda) | 0/1 | **HELD** | IFS 8 | PIM / PIMOS 3.0 | yes | |
| PIMOS load-balancing utility | TR-796 (92.08, 古市昌一) | 0/1 | **HELD** | IFS 74 `ldlib.tar.Z` (README: "load distribution utility"); identity with TR-796: INFERENCE | PIM / PIMOS, KL1 | yes | |
| Multiple-alignment editor | TR-877 (94.05, M.Ishikawa); TM-1287 (93.10, M.Hirosawa) | 0/2 | **HELD** | IFS 76 `editalign.tar.Z`: abstract 076 "three functions: Alignment Editor, Automatic Alignment, and Reference to a Data Base PROSITE"; README "editor and a constraint-oriented partial aligner", cites TR-793 (READ). Identity with the titles: INFERENCE, from the matching description | PIM/m / PIMOS + UNIX | yes | |
| ANDOR-II (AND/OR-parallel problem-solving language) | TR-235 (87.03, 竹内彰一); TR-558 (90.05, K.Takahashi); TR-608 (91.01, K.Takahashi); TM-817 (89.10, 坂本忠昭) | 0/4 | **HELD-PART** | IFS 30 `ppss.tar.Z` (Parallel Problem Solving System): README "ANDOR-II program is compiled and executed on Multi-PSI"; `tandor.kl1`, `andor_io.kl1` (READ). The TR-608 debugger: not found | Multi-PSI / PIMOS, KL1 (README, READ) | no | |
| A'UM, A'UM-90 | TR-308 (87.10, K.Yoshida); TR-335 (88.01, K.Yoshida); TR-388 (88.06, K.Yoshida); TR-561 (90.05, K.Yoshida); TR-643 (91.05, 小西弘一); TM-664 (89.06, 吉田かおる); TM-690 (89.06, 吉田かおる); TM-1138 (91.12, 小西弘一); TM-1139 (91.12, 小西弘一); TM-1140 (91.12, 小西弘一); TM-1149 (92.01, 丸山 勉) | 0/11 | **HELD-PART** | IFS 5 `aum-1.2c.tar.Z` (UNIX); it has no `.kl1` member, so the A'UM-90 parallel version of TM-1139/1140 and the V.1 system of TM-690 are not identified | UNIX (IFS 5); parallel version: UNKNOWN | yes | |
| Metis, Metis-AS (term-rewriting system generator) | TR-753 (92.03, A.Ohsuga); TR-853 (93.08, 大須賀明彦); TR-899 (94.11, A.Oosuga); TM-226 (86.08, A.Ohsuga); TM-806 (89.09, 大須賀昭彦) | 0/5 | **HELD-PART** | `metis/` in IFS 61 `mendels.tar.Z`: 18 files, ESP + KL1, `metis.kl1` "Metis MAIN, Multi-PSI version 1.0, 09-Mar-91", `INSTALL.j` "Multi-PSI版Metis" (READ); abstract 061 cites Ohsuga's Metis paper; `metcpc.kl1` "superposition process for Knuth-Bendix" and the command table's "Knuth - Bendix (automatic execution)" show it is the term-rewriting Metis (READ). Metis-AS: not found | Multi-PSI / PIMOS + SIMPOS (READ) | no | TM-806 is on Metis's extended unification |
| GRAPE (knowledge-acquisition groupware) | TR-640 (91.04, 國藤進); TR-795 (92.08, H.Ueda); TM-820 (89.10, 国藤 進); TM-860 (90.02, 国藤 進); TM-934 (90.08, 国藤 進); TM-935 (90.08, 国藤 進); TM-982 (91.01, 上田晴康); TM-983 (91.01, 國藤 進); TM-997 (91.01, 國藤 進); TM-1040 (91.04, 上田晴康); TM-1135 (91.11, 國藤 進); TM-1136 (91.11, 國藤 進) | 0/12 | **HELD-PART** | IFS 29 `fuzclust.tar.Z`: abstract 029 "a sub-module of ... GRAPE"; `INSTALL` "install GRAPE", `*.grape` files (READ). The rest of GRAPE (planning support, TM-982): not found | PSI-II / SIMPOS, ESP (IFS 29 page) | no | |
| LTB (Language Tool Box) | TR-521 (89.11, K.Akasaka); TM-755 (89.07, 田中裕一); TM-756 (89.07, 田中裕一) | 0/3 | **HELD-PART** | LTB-KWIC = IFS 47 `kwic-esp.tar.Z` (`INSTALL.j`: `ltbroot:source>kwic`); IFS 37 `doc/overview.tex` is the LTB/LAX overview; IFS 43 README "based on the sentence generation sub-system of LTB v2.1" (CESP port) (READ). LTB as released: not found | PSI / SIMPOS, ESP (IFS 47 INSTALL.j, READ) | no | |
| BUP (bottom-up parser) | TR-038 (84.12, 森下太朗); TR-490 (89.07, H.Hirakawa) | 0/2 | **HELD-PART** | `BUP/bup.esp` in IFS 28 `euod.tar.Z`; `sample/bup.kl1` in `pdss.tar.Z` (a KL1 benchmark). That these are BUP-method parsers: INFERENCE from file names. The 1984 BUP system: not found | 1984 system: UNKNOWN; the held copy: PSI / SIMPOS ESP | no | |
| KORE, KORE/IE | TR-167 (86.04, 新谷虎松); TM-214 (86.08, 新谷虎松); TM-295 (87.04, 新谷虎松); TM-495 (88.05, 新谷虎松); TM-496 (88.05, T.Shintani) | 0/5 | **HELD-PART** | KORE/IE = IFS 25 `kore-ie.tar.Z`; the KORE environment of TR-167 and TM-214: not found | UNIX, Quintus Prolog (IFS 25) | yes | |
| PROTON (expert-system tool) | TR-226* (87.06, Y.Nagai); TR-281* (87.07, S.Sindo) | 2/2 | **CITED-ONLY** | none; related titles TR-227, TM-189 (`simpos/subsystems/notes/trtm_progsys.md` groups them as PROTON, SECONDARY) | PSI (title) | no | |
| PHI (distributed deductive database) | TR-280* (87.07, 高杉哲朗); TR-299* (87.09, 宮崎収兄); TR-716* (91.12, H.Haniuda); TM-174* (86.07, 宮崎収兄); TM-255* (87.02, 羽生田博美); TM-292* (87.03, 羽生田博美) | 6/6 | **CITED-ONLY** | none (`icot_databases.md` §2.3: papers only) | PSI / SIMPOS, ESP (`icot_databases.md`, SECONDARY) | no | in `icot_databases.md` |
| SEMACS (structure editor) | TM-639* (88.12, 吉武 淳); TM-784* (89.08, 東 吉郎) | 2/2 | **CITED-ONLY** | none; `recreation_plan.md`, `trtm_progsys.md` describe it | PSI / SIMPOS, ESP (title) | no | |
| PSI font editor | TM-112* (85.05, Herve Touati); TM-115* (85.05, Herve Touati) | 2/2 | **CITED-ONLY** | none; `recreation_plan.md` S19 reconstructs it | PSI / SIMPOS, ESP (title) | no | EUODHILOS (IFS 28 `DEF/def.esp`) does `:create(#font_editor, ...)`: it calls the SIMPOS class, it does not contain it |
| PSI graphics tool | TM-785* (89.08, 東 吉郎) | 1/1 | **CITED-ONLY** | none; TM-785 is read in `trtm_progsys.md` | PSI / SIMPOS (title) | no | |
| ASTRON (hypothetical reasoning in ESP) | TM-587* (88.08, 藤原 遠) | 1/1 | **CITED-ONLY** | none | PSI, ESP (title) | no | |
| Coordinator (kernel of the PSI programming system) | TR-061* (84.04, T.Kurokawa) | 1/1 | **CITED-ONLY** | none. `man/coordinator.tex` in IFS 40 is CIL's own tool coordinator (abstract 040), a different program | PSI (title) | no | |
| General-purpose microprogram assembler, PSI port | TR-021* (83.08, 高木茂行); TM-161* (86.03, 立野裕和) | 2/2 | **CITED-ONLY** | none (`literature_gaps.md`: PU microassembler not found) | PSI (TM-161 title) | no | |
| Drawing-support program (作図支援プログラム) | TM-066* (84.07, 辻順一郎) | 1/1 | **HELD** | printed in TM-066 (`lit/trtm/tm0066.pdf`, READ 2026-12-12): pp. 2-13 the user's manual, pp. 15-35 the Lisp source listings `ICOT:>tsuji>ohp-system.lisp.40` and `ohp.lisp.17` | Symbolics LISP Machine (TM-066 p. 3, `(load '>tsuji>ohp)`; was UNKNOWN; author also wrote TM-125 on the SIMPOS window system) | no | |
| ACE structure editor (自動カスタマイズ構造エディタ) | TM-634* (88.12, 高田裕志) | 1/1 | **CITED-ONLY** | none (`trtm_progsys.md`: "Fujitsu ACE") | PSI (`simpos/trtm_table.tsv` class, SECONDARY) | no | |
| Formula editor (論理式エディタ) | TR-171* (86.04, 南 俊朗) | 1/1 | **CITED-ONLY** | none | not PSI-specific (`simpos/trtm_table.tsv`, SECONDARY) | no | |
| GP-PRO (graphics display library) | TM-025* (83.08, H.Shimizu) | 1/1 | **HELD** | printed in TM-025 (`lit/trtm/tm0025.pdf`, READ 2026-12-12): pp. 3-169 the reference manual, appendix 3 pp. 171-195 "GP-PROリスト", the Prolog source | DEC-10 Prolog driving a SEILLAC-3 display (TM-025 p. 4); Prolog, not PSI-specific (`simpos/trtm_table.tsv`, SECONDARY) | no | |
| MASCOT (protein multiple alignment) | TR-725* (92.01, 廣澤 誠); TR-728* (92.01, M.Hirosawa) | 2/2 | **CITED-ONLY** | none by name. IFS 55 `aligndp.tar.Z` does the same 3-dimensional DP in KL1 but never names MASCOT; identity not claimed | probably PIM / PIMOS (INFERENCE from IFS 55) | no | cited as "Hirosawa et al. 1993a" in IFS 93 `pia_klic/Alignment/sequential/PAPER_s` |
| Time Warp router (parallel gridless wiring) | TR-805* (92.09, Y.Matsumoto); TR-830* (93.01, Y.Matsumoto); TM-1250* (93.03, 松本幸則) | 3/3 | **CITED-ONLY** | none. IFS 59 `logisim.tar.Z` is the same group's Time Warp logic simulator (TR-711), IFS 58 is a different router (TR-819) | probably PIM / PIMOS (INFERENCE from IFS 59) | no | |
| GCL (planning/scheduling language) | TM-1137* (91.12, 上田晴康); TM-1164* (92.03, 上田晴康); TM-1201* (92.08, 上田晴康) | 3/3 | **CITED-ONLY** | none | parallel logic language (title); PIMOS: INFERENCE | no | TM-1137 matched by description (same author) |
| Parallel SUP-INF linear-inequality solver | TM-825* (89.11, 川岸太郎); TM-882* (90.08, 川岸太郎) | 2/2 | **CITED-ONLY** | none | parallel (title); Multi-PSI: INFERENCE | no | TM-882 is a user's manual; TM-825 matched by description |
| KL1 meta library (メタライブラリ) | TM-976* (91.01, 越村三幸) | 1/1 | **HELD** | printed in TM-976 (`lit/trtm/tm0976.pdf`, fetched and READ 2026-12-12): pp. 2-6 the manual, appendix B pp. 7-34 two programs using it with sessions, appendix C pp. 34-63 the library's KL1 source (structure-copy and structure-sharing versions, other programs, the macro expander) | KL1 / PIMOS: INFERENCE (author's TR-623 is on KL1 metaprogramming) | no | |
| Process-oriented GHC debugger (Maeda) | TM-800* (89.09, 前田宗則); TM-986* (91.01, 前田宗則); TM-991* (91.01, 前田宗則); TM-1168 (92.04, M.Maeda); TM-1172* (92.04, M.Maeda) | 4/5 | **CITED-ONLY** | none identified; PIMOS's held debugger (`src/debugger`) is not shown to be this tool | UNKNOWN | no | TM-800 (colour-effect GHC debugger) included by author and topic, INFERENCE |
| Performance-management OS (性能管理OS) | TM-1169* (92.04, 前田宗則) | 1/1 | **CITED-ONLY** | none | UNKNOWN | no | |
| Multitask-mix OS prototype | TM-823* (89.11, 神田陽治) | 1/1 | **CITED-ONLY** | none | a general-purpose parallel machine (title) | no | |
| FGHC system (FGHCシステム) | TM-177* (86.07, 宮崎敏彦) | 1/1 | **CITED-ONLY** | none | UNKNOWN | no | TM-177 is a user's guide |
| KL1 software simulator | TR-164* (86.04, 大原有理) | 1/1 | **CITED-ONLY** | none | UNKNOWN | no | |
| A Collection of KL1 Programs, Part 1 | TM-311* (87.11, S.Takagi) | 1/1 | **HELD** | printed in TM-311 (`lit/trtm/tm0311.pdf`, fetched and READ 2026-12-12): "All the source programs as well as brief documentation for each are included" (p. 2), 15 programs (p. 3) | KL1 | no | |
| GHC processor in Prolog, GHC benchmark programs | TM-366* (87.07, 上田和紀); TM-439* (88.01, K.Takagi) | 2/2 | **HELD** | printed in TM-439 (`lit/trtm/tm0439.pdf`, fetched and READ 2026-12-12): "Complete source programs of GHC in Prolog and small programs in GHC are listed in the appendix" (p. 3); TM-366 appendix 2 also prints the processor, appendix 1 its guide | Prolog | no | TM-366 matched by description |
| Concurrent Prolog interpreters and compiler | TR-003* (83.01, E.Y.Shapiro); TR-092* (84.12, K.Ueda); TM-071* (84.08, 宮崎敏彦) | 3/3 | **CITED-ONLY** | none | UNKNOWN | no | |
| DUALS (discourse understanding) | TR-117* (85.05, 平川秀樹); TM-110* (85.05, 三吉秀夫); TM-118* (85.06, 安川秀樹); TM-122* (85.07, 安川秀樹); TM-123* (85.07, 安川秀樹); TM-414* (87.11, 吉川貞行); TM-683* (89.06, 佐野 洋) | 7/7 | **CITED-ONLY** | none (IFS 37 `doc/5g_simpo.tex` mentions "DUALS-3.5" only) | UNKNOWN | no | TM-414 (third version of the discourse system) matched by description, INFERENCE. IFS 37 `OBJECT/select.esp` is "Disambiguation filter for DUALS-3.5": a LAX part written for DUALS, not DUALS |
| EPSILON, EPSILON/One, EPSILON/EM (knowledge acquisition) | TR-253* (87.04, 滝 寛和); TM-688 (89.03, 滝 寛和); TM-746* (89.10, 大崎 宏) | 2/3 | **CITED-ONLY** | none | UNKNOWN | no | TM-746 is an operation manual |
| CTAS, CTAS2 (knowledge acquisition) | TM-511* (88.06, 椿 和弘); TM-669* (89.06, 椿 和弘) | 2/2 | **CITED-ONLY** | none | UNKNOWN | no | |
| KNOA (DNA sequence knowledge base) | TM-739* (89.10, 小長谷明彦); TM-759* (89.07, 小長谷明彦); TM-819* (89.10, A.Konagaya) | 3/3 | **CITED-ONLY** | none; FGCS'88 papers `lit/fgcs/1988/FGCS88en-proc3/88eknoa-*.pdf` on disk (no text layer) | UNKNOWN | no | |
| MECHANICOT (mechanical-design tool builder) | TR-424* (88.10, 寺崎 智) | 1/1 | **CITED-ONLY** | none | UNKNOWN | no | |
| VISTA (parallel-program transformation and visualisation) | TR-464* (89.06, 奥村 昇) | 1/1 | **CITED-ONLY** | none | UNKNOWN | no | |
| FE'92 (visual input of GHC programs) | TR-620* (91.02, 田中二郎) | 1/1 | **CITED-ONLY** | none | UNKNOWN | no | |
| Qute | TR-016* (83.08, M.Sato); TR-106* (85.04, 桜井貴文) | 2/2 | **CITED-ONLY** | IFS 26 catalogue page links no file (survey §4) | DEC2060 / TOPS-20 (IFS 26 page) | yes | already in survey §4 |
| Mandala (knowledge programming) | TR-029* (83.11, K.Furukawa); TR-043* (84.02, 古川康一); TR-076* (84.08, K.Furukawa); TM-028* (83.10, 古川康一) | 4/4 | **CITED-ONLY** | none | on Concurrent Prolog (title); host UNKNOWN | no | |
| XP'S (extended OR-parallel Prolog) and its simulator | TR-023* (83.08, 麻生盛敏); TR-041* (84.01, 麻生盛敏) | 2/2 | **CITED-ONLY** | none | UNKNOWN | no | |
| POPS (OR-parallel optimizing Prolog) | TR-020* (83.08, H.Hirakawa); TM-073* (84.09, K.Furukawa) | 2/2 | **CITED-ONLY** | none | UNKNOWN | no | |
| TELL (NL-based software development) | TR-067* (84.06, H.Enomoto); TR-068* (84.06, H.Enomoto) | 2/2 | **CITED-ONLY** | none | UNKNOWN | no | |
| Talos (meta-unification language) | TR-151* (85.10, T.Kanamori) | 1/1 | **CITED-ONLY** | none (cited in IFS 14's CAL manual bibliography) | UNKNOWN | no | |
| IRIS (NL information retrieval) | TR-210* (86.10, 杉山健司) | 1/1 | **CITED-ONLY** | none (archive hits are `makefile.iris`, SGI IRIS) | UNKNOWN | no | |
| QJ, QPC, QPC2 (proof compiler) | TR-244* (87.03, Y.Takayama); TR-296* (87.09, Y.Takayama); TR-417* (88.07, Y.Takayama); TR-515* (89.11, Y.Takayama); TR-539* (90.04, Y.Takayama (Oki)) | 5/5 | **CITED-ONLY** | none | UNKNOWN | no | |
| T (combinatory reduction language) | TR-298* (87.09, T.Ida) | 1/1 | **CITED-ONLY** | none | UNKNOWN | no | |
| FLIB | TR-529* (89.12, Bernard Burg) | 1/1 | **CITED-ONLY** | none (archive hits are `siflib`, unrelated) | UNKNOWN | no | TR-529 is a user manual |
| Juan (deductive object-oriented DB language) | TR-580* (91.01, 横田一正) | 1/1 | **CITED-ONLY** | none | UNKNOWN | no | |
| YAGLR (generalized LR parser) | TR-627* (91.03, 田中穂積); TR-783* (92.07, K.G.Suresh) | 2/2 | **CITED-ONLY** | none | UNKNOWN | no | |
| Drit parser | TR-782* (92.06, H.Tanaka) | 1/1 | **CITED-ONLY** | none | UNKNOWN | no | |
| LIFE-II, LIFE-Ω (Boolean-valued logic programming) | TR-639* (91.04, J.Yamaguchi); TR-693* (91.09, J.Yamaguchi); TR-695* (91.09, J.Yamaguchi) | 3/3 | **CITED-ONLY** | none (archive hits are unrelated `life` programs) | UNKNOWN | no | |
| MAID (man-machine interface for domestic affairs) | TM-058* (84.04, H.Suzuki) | 1/1 | **CITED-ONLY** | none | UNKNOWN | no | |
| KAISER / KIM (knowledge acquisition) | TM-063* (84.06, H.Kitakami) | 1/1 | **CITED-ONLY** | none | UNKNOWN | no | |
| KCM (knowledge conversation module), concept design | TM-076* (84.09, 宮地泰造) | 1/1 | **CITED-ONLY** | none (a concept design; whether built: UNKNOWN) | UNKNOWN | no | |
| CADLOG (CAD knowledge-processing language) | TM-067* (84.07, 後藤 敏) | 1/1 | **CITED-ONLY** | none | UNKNOWN | no | |
| WIREX (VLSI wiring expert system) | TM-083* (84.11, 森 啓); TM-109* (85.05, H.Mori) | 2/2 | **CITED-ONLY** | none | UNKNOWN | no | |
| GDLO (DCG-based grammar language) | TM-084* (84.11, T.Morishita) | 1/1 | **CITED-ONLY** | none | UNKNOWN | no | |
| AMIE (algebraic manipulation) | TR-140* (85.10, T.Takewaki); TR-148* (85.12, T.Takewaki); TM-135* (85.09, 武脇敏晃) | 3/3 | **CITED-ONLY** | none | UNKNOWN | no | |
| NOR-YOKOSYMA (polynomial system) | TM-475* (88.03, 野呂正行) | 1/1 | **CITED-ONLY** | none | UNKNOWN | no | |
| PHOENIX (expert-system builder) | TM-180* (86.07, 麻生盛敏) | 1/1 | **CITED-ONLY** | none | UNKNOWN | no | |
| SHOOTX (switching-system diagnosis) | TM-244* (87.01, Y.Koseki); TM-490* (88.06, 和田慎一) | 2/2 | **CITED-ONLY** | none | UNKNOWN | no | |
| EXPRESS | TM-254* (87.01, 湯山さつき) | 1/1 | **CITED-ONLY** | none (archive hits are `expression*`) | UNKNOWN | no | |
| SUPLOG compiler | TM-284* (87.03, 新 淳) | 1/1 | **CITED-ONLY** | none | CHI (title) | no | |
| IDS (dialogue system) | TM-469* (88.03, 近藤省造) | 1/1 | **CITED-ONLY** | none | UNKNOWN | no | |
| PTS (temporal-logic specification language) | TM-479* (88.03, 川田秀司); TM-628* (88.11, 内平直志) | 2/2 | **CITED-ONLY** | none | UNKNOWN | no | |
| USSR (situation-oriented semantic representation language) | TM-508* (88.05, 安川秀樹) | 1/1 | **CITED-ONLY** | none | UNKNOWN | no | |
| FREEDOM (design-object representation) | TM-591* (88.08, 横山孝典) | 1/1 | **CITED-ONLY** | none | UNKNOWN | no | |
| EPS (AI-oriented programming) | TM-594* (n.d., 澤田 秀穂) | 1/1 | **HELD** | TM-594 is about ESP (`lit/trtm/tm0594.pdf` p. 2, READ on the image 2026-12-12: "2-3) ESP"); `TMlist.html` misprints the title as 「EPS」. ESP is the held stack | UNKNOWN | no | |
| POOL (parallel object-oriented language) and its test programs | TM-803* (89.09, 佐藤秀樹) | 1/1 | **CITED-ONLY** | none (archive hits are KL1 `pool` libraries) | UNKNOWN | no | TM-803 is a user's guide |
| ToR'92 (dialogue management) | TM-1249* (93.03, T.Maruyama) | 1/1 | **CITED-ONLY** | none | UNKNOWN | no | |
| TOEST (Prolog benchmark) | TM-451* (88.01, E.Tich) | 1/1 | **HELD** | printed in TM-451 (`lit/trtm/tm0451.pdf`, fetched and READ 2026-12-12): §6 "Source Program Listing" from p. 13 (the Prolog-to-ESP translator v0.4 used as the benchmark) | Prolog | no | |
| Extended Causal Ordering (causal analysis) | TM-807* (89.09, 坂根清和); TM-864* (90.02, K.Sakane); TM-947* (91.01, K.Sakane) | 3/3 | **CITED-ONLY** | none | UNKNOWN | no | |
| EBG / EBL experimental systems | TR-471* (89.06, 打橋知孝); TM-787* (n.d., 打橋 知孝) | 2/2 | **CITED-ONLY** | none | UNKNOWN | no | |
| Occam-to-CMOS logic design support | TR-093* (84.12, T.Mano) | 1/1 | **CITED-ONLY** | none | UNKNOWN | no | |
| Parallel PARI on KLIC | TM-1322* (95.02, 藤瀬 哲朗) | 1/1 | **CITED-ONLY** | none | KLIC / UNIX (title) | no | |

## 5. Documents and programs named in the file-system search, not held (2026-12-14)

Not systems named in a TR/TM title, so outside §4's sweep and its counts (and
outside `tools/gaps.py`, which reads only §4's CITED-ONLY rows). Found by the
file-system search, `simpos/subsystems/file_system.md` §5, which has the
held leads too.

- Komatsu M., Mano T., Konagaya A., Hattori T., 「SIMPOSのファイル・サブシステム」,
  IPSJ 29th national convention (autumn 1984), paper 4E-8 of 1984 (not the
  1988 37th-convention 4E-8 that `simpos/subsystems/notes/ipsj.md` holds).
  Named in 84jJ06 PDF p9 and TR-180 PDF p11. **HELD since 2026-12-28**: TM-078
  PDF p42-43.
- Kawakami, Ueda, Horie, Hattori, 「SIMPOSの資源管理」, IPSJ 29th (1984) 4E-2; Takayama,
  Hattori, 「SIMPOSのネットワーク・サブシステム」, IPSJ 29th (1984) 4E-7. Named
  in 84jJ06 PDF p9. **HELD since 2026-12-28**: TM-078 PDF p30-31 and p40-41 (4E-6, windows,
  is p38-39; 4E-9, the IPL, p44-45).
- Hattori, Yokoi, "Concepts and Facilities of SIMPOS Network System", ICOT
  TR "to appear" (TM-061 reference [8]); no such title in the TR list. NOT
  HELD.
- 「SIMPOSプログラミング説明書(II) 入出力編」 (1987) and the MELCOM PSI
  manuals MP3002-*: no catalogue hit in NDL Search or CiNii Research,
  2026-12-14. NOT HELD.
- **Fileman**, 田中裕一 (ICOT 6th laboratory), a keyboard-driven file shell
  on the PSI, manual 1st edition 1989-12-01; named in TM-985 PDF p2-3.
  Searched by content in every held archive member: the only `fileman` is
  GNU readline's example program. NOT HELD; a reconstruction candidate from
  TM-985's excerpt only (its chapter list), so low.

## 6. Systems shown at FGCS'88, named in no report title we swept (2026-12-27)

From the demonstration booklet `lit/fgcs/1988/FGCS88jp-demo/` (`literature_review_2026-12-27.md` §3), outside §4's
sweep and counts. The held archives were not searched for them. Recorded only: none is to be built until that
review's ranked list is done (owner, 2026-12-27, "Do recommended").

- LESSON, a grammar-learning system (6B). IS3, scheduling from Japanese text, on LTB, CIL and ESP (9B).
- The dialogue-model system, CIL on PSI-II (10B). The operating-guidance dialogue system, using LAX (11A).
- The logic-device architecture design system (11B). Map retrieval by cooperating agents (19A).
- QR/ESP, qualitative reasoning in ESP, Tokyo University of Science (19B).
- LINGUA (the TM list's "LINUGA" is a misprint), an integrated environment for language analysis (not in the
  booklet: TM-1051, read 2026-12-28): LUG grammars on LINGUIST, BUP and Kappa-II, PSI-II; two screens, no program text.
- DO-l, a layered deductive database (TM-1126 PDF p65-68, seen 2026-12-28 on its title page only).
