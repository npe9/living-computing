# Deep documentation sweep, phase 2 (2026-12-30)

Phase 1 is `deep_sweep_2026-12-29.md`. It matched the open labels against the first
11,689 OCR pages. What was done with its findings is in `docs/deep_sweep_followup_2026-12-29.md`
on branch `worktree-agent-aae735943aadee87e` (3f1e53878); that branch was not merged when
this pass ran. Phase 2 runs the matching again on the complete OCR and reads the best new
pages. It leaves out everything phase 1 or the follow-up already covered.

Only this document was written. No model, stand-in or generated doc changed. Every
repo file:line below is against master **3c0b56507**: each was checked to exist, and
its line was printed and read against the claim. The follow-up branch also edits
`psi/edips.py`, `docs/gaps.md`, `psi/kl0_opcodes.tsv`, `docs/pimm_semantics.md`,
`docs/simpos/printed/classes.tsv` and `psi/espc.py`. On that branch these cited lines
move: `psi/edips.py:360` → `:364`; `docs/gaps.md:451`, `:512`, `:652` → `:449`, `:510`,
`:650`; and `psi/kl0_opcodes.tsv:214` (bind_hook) is rewritten. The rest keep their
numbers and text.

Labels:

| label | meaning |
|---|---|
| READ | the lead viewed the page image |
| READ (sub, checked) | a helper agent viewed it, and the lead viewed the same page image again |
| READ (sub) | a helper agent viewed it; the lead did not view it again |
| OCR | the text only |

Grades:

| grade | meaning |
|---|---|
| HIGH | decides, replaces or contradicts an INFERENCE / OURS / UNKNOWN / not-held line |
| MED | adds printed detail to an open line |
| LOW | lineage or corroboration |

## 1. Coverage

The OCR finished on 2026-12-30 at 02:17. `~/pim-lit-ocr/ocr.log` reads
`FINISHED done 39566 errs 0`.

| source | reports | pages (all done) |
|---|---|---|
| `trtm` (the TR/TM scans) | 2194 | 37060 |
| held `fgcs/` | 902 | 6099 |
| held `ipsj/` (image + text layer) | 200 | 782 |
| held `journals/` (image + text layer) | 61 | 4424 |
| held `theses/` (image + text layer) | 8 | 666 |
| held `web/` (image + text layer) | 136 | 2160 |
| **total** | **3501** | **51191** |

There are 3,501 inventory units. Adding the 578 held `trtm/` PDFs, each byte-identical
to its `pim-lit` copy, gives 4,079 files. 50,930 pages carry at least 20 characters of
text. The text lives outside the repo (`~/pim-lit-ocr/<source>/<report>/pNNN.txt`) and is
not committed.

Two limits:

- **Kanji.** Recall on kanji at 200 dpi is poor, so no "not found" below rests on a kanji
  term.
- **96 ppi scans.** Some reports are native 96 ppi scans (TM-210, TM-353, TM-078 p.43,
  TR-792 p.29, TM-1241 p.7). Rendering them at a higher dpi adds nothing. The only route
  is a held twin (§3 row 9) or a better scan.

## 2. Method and query set

**Sites.** `~/pim-lit-ocr/bin/queries.py` was re-run on the 3c0b56507 tree. It found
14,551 open-label lines and 6,715 terms, using phase 1 §2's rules.

**`bin/match3.py`** (new in this pass) does the matching:

- It adds 151 gap-register rows as sites: the RECONSTRUCT / ACQUIRE rows of
  `docs/gaps.md` that carry no label word. That gives 14,702 sites.
- It applies the rule phase 1 §2 set for this run. A term counts only if it has a site
  outside a DONE row. 82 sites are DONE, matching DONE / FIXED / CLOSED / SUPERSEDED /
  RUNS-MATCHES.
- It drops 33 generic WAM and PIMOS-resource words (`put_value`, `try_me_else`,
  `resource_low`, ...).
- **df is counted by report, not by page.** A manual names a method on its index,
  summary and description pages, and a page-df cut dropped exactly those. A term is kept
  if it occurs in at most 3 reports and on at most 40 pages.
- **Twins count as one report:** TR-236 and IPSJ Journal 28(10); TR-641 and FGCS'92
  CONC-1; TM-883 and TM-884; TR-670 and the Kyoto thesis.
- **Hyphen and space variants** also match: `on_backtrack` matches `on-backtrack`.
  Phase 1's best pages printed the hyphen form. 996 pages had a hyphen-only hit.

**Score and filters.** A page scores Σ log(1 + live sites) · log(N / (report-df · 8))
over its terms. Two filters follow:

- A class or selector already transcribed in `docs/simpos/printed/classes.tsv` (689
  names) is KNOWN and does not score.
- For each held (non-TR/TM) page, the repo is grepped for its file stem.

**Ranking numbers.**

- Terms: 4,722 of the 6,715 have no OCR hit; 614 are kept (1-3 reports).
- Pages: 967 scored. `trtm` and each held source are ranked separately, so FGCS, IPSJ
  and web are not crowded out. The list is `~/pim-lit-ocr/hits3_filt.tsv`.

**Titles.** `bin/named.py` was re-run on all 51,191 pages; phase 1 ran it on 5,881. It
asked for the 16 titles named as not held. Every hit is a reference-list citation, for
example 「SIMPOS操作説明書」 and 「…のネットワーク・サブシステム」.
**No title marked not held is held.**

**Row-centric pass over the gap register.** Hits are given as pages / reports.

| track | query | hits |
|---|---|---|
| boot ACQUIRE | `pimm_patch`, `kl1pat` (as text), `execute_first_predicate`, `syspara`, `wpkb`, `pmp_pes`, `stadr`, `ipl:boot`, `boot0`, "IPL code" | 0 |
| boot ACQUIRE | `.mbn` / `INIT.` | only TM-883/884 (row 9) |
| boot | "designated code" | only TM-261 (phase 1 row 23) |
| microcode | `pimm.MEkbn`, `MEkbn` | 0 |
| microcode | `clear_D_Cache` | only TR-709 (known) |
| microcode | "microassembler" | 12 / 7, all PSI-I (FGCS'84, TR-086); none is the PU definition file (MC-ACQ-1) |
| fonts | `font_16`, `grape_16`, JIS X 0208, gaiji | 0 |
| fonts | `kanji_16` | only TM-878 |

So the boot producers and the microassembler definition file stay ACQUIRE: no held
page prints them.

**Reading.** Three helper agents split the candidates:

1. KL0 / PSI firmware;
2. SIMPOS classes;
3. PIMOS / MENDELS, plus phase 1's §5 leftovers.

Each triaged on the OCR text, then read every graded page on the image at 300-400 dpi.
The lead re-viewed every HIGH page image: TM-1260 p.35, TM-388 p.162, TM-364 p.38,
TR-236 p.6, TR-044 p.42 and TM-090 p.52. The lead also read TM-883 pp.13-14.

## 3. Findings, ranked

| # | Report, PDF page (folio) | As printed (short) | What it settles; our file:line | Grade | Label |
|---|---|---|---|---|---|
| 1 | **TM-1260** p.35 (32) Fig. 3 「マイクロソース」 (Kondo, Mitsubishi; the PIM/m section) | **PIM/m firmware source.** `KLB_execute`, headed `KBLT ! Opcode 361 \| arity \| label`. **D stage:** `1_word, jump, mar := PC + ir/s16` / `mdr := mar` / `(mar2, mdr2) := mdr, mdr1 := CRR`. **Word 1:** `CRR := mdr1 - 2, yr <- 3, cond(Slit_Check_exsw04)`. **Word 2:** `:= mdr1 - yr, cond(sign), xr <- PSTR, reset_SUSPF_sw4, if (cond) call Sub8_kl1_spy_check_in_exec` ("check CRR =< 2, Suspension Stack Flag OFF"). **Word 3:** `PC := COD! mdr2, xr <- PC, cond(interrupt_all), if (cond) goto $enqueue_and_proceed`. **Word 4:** `if not (cond) eop, r04 := xr, reset_CGCF_sw3` ("Current Goal Content Flag OFF; i_fetch and eop are suppressed if ZERO") | Opcode 361 is our decode 361, `execute`, entry `4cc0` (`ref/pu/readme/u4b.md:66`), so the words are `4cc0`-`4cc3`. **(a) MCF pairing.** reset_SUSPF is sw4 and reset_CGCF is sw3. With `u2.md:152` (MCF EM1 03/04/05 = reset sw00/01/02), 07 = reset SUSPF and 06 = reset CGCF. That is our "usage" pairing (`ref/pu/readme/u3.md:385`; the `ref/pu/pu.py:1066-1079` comment says "which of rassy's two lists has the names crossed is not decided"). **It decides: rassy's MCF-list names are the crossed ones.** The positions agree with `u2.md:132` (07 at `4cc1`, 06 at `4cc3`). **(b)** execute's set-up loads MDR2 with the label (`(mar2, mdr2) := mdr` after `mar := PC + ir/s16`) and MDR1 with CRR. Our `ref/pu/readme/u2.md:133` (OURS) writes `MDR2 := pc + 2 + c16`: the page prints PC + the 16-bit field, so that MDR2 holds the label is printed, while whether PC there already includes our +2 is not addressed. **(c)** `4cc1`'s CNDF 3 is `cond(sign)` (`u2.md:85`: "STALE, untested"). The slit-check path is a call to `Sub8_kl1_spy_check_in_exec`. The run-out case, CRR ≤ 2, goes to `$enqueue_and_proceed`, as `ref/pimf/pimf.py:657-698` already has it | HIGH | READ (sub, checked) |
| 2 | **TM-388** App. E "KEYBOARD CODE ENTRY TABLE", pp.160-162 (148-150) | **Codes (hex):** key#bell 7, bs 8, tab 9, lf A, cr D, esc 1B, del 7F, **help 88, abort 89, up 8F, down 90, left 91, right 92, enter FF**, plus a meta column. **pf keys:** pf#0-18 = 80-92, so help = pf#8, abort = pf#9, up..right = pf#15..18. **Others:** keypad#"0"-"9" = B0-B9; mouse#l/ll/m/mm/r/rr are quoted atoms. **p.160:** JIS, ASCII, control, meta and control-meta codes per letter ("a": 2361, 61, 1, E1, 81) | Replaces the OURS values at `psi/espc.py:205-221`: KEY_CODES up..enter = 16#8001-8007, pf#N = 16#8100 + N, and the keypad, meta and control-meta bases. Also settles `psi/cil.py:152-159` (key#enter "not printed"), `docs/simpos/subsystems/window.md:1096,1105` ("values other than key#lf stay OURS") and gap G2 (`docs/simpos/window_hardware_plan.md:564`). Agrees with the held-cell witnesses (key#lf = 10; mouse# atoms). That later releases kept the table is INFERENCE. Tension: CIL's `Code < key#enter` "white character skipping" (`cil.py:152-159`) reads as if key#enter were small, which FF is not (it is above ASCII but below JIS 2-byte codes); not worked out | HIGH | READ (sub, checked: the key# column at 400 dpi); pf#, keypad and p.160 READ (sub) |
| 3 | **TM-364** (ESP入門, 1987) p.38 (37), 「クラス standard_io_window の継承クラス」 | **Class definition:** `class standard_io_window has nature as_standard_io_window, labeled_sash, as_scroll, as_output, as_graphics, as_markers, reshape_notifier, as_input, as_mouse_input, inferior_window; end.` **Inheritance tree:** as_standard_io_window ← as_standard_input (← v2_as_esp_parser), as_standard_output (← with_formatted_output `:putf/3`, v2_as_esp_unparser); labeled_sash ← with_margin, with_label, with_border; inferior_window ← as_inferior, basic_window ← external, bare_window ← with_default_mouse, as_inside, graphic_primitive, with_display; temporary_window ← as_temporary_window (← with_mouse_sense, as_popup_window), basic_window | **Fills** `psi/standin/standard_io_window.esp:123`, which has no nature list. **Contradicts** `psi/standin/as_standard_io_window.esp:38-39` (`nature as_input, with_bell`, INFERENCE). **Confirms** the INFERENCE nature lists of `inferior_window.esp:11` and `temporary_window.esp:15`. `docs/simpos/printed/classes.tsv:77` has the class as NAMED ("OCR grep only"). The tree is a diagram; only the class block's order is a list | HIGH | READ (sub, checked) |
| 4 | **TM-090** p.52 (TM-090-26; hand-numbered 51), Sato, Hori, Mizoguchi, Sakai (Edips), Fig. 1 「削除の例」 | Target 2 in `1+2*3`. Deleting it alone would leave the ungrammatical `1+*3` (C). Edips deletes the `*` with it, giving `1+[3]`, **with the target on the 3** (D). Deleting leftward gives `[1]*3` (E). The same holds for copy and move | **Confirms** the INFERENCE at `psi/readme/edips.md:35` (a part goes with its separator), and adds the leftward form. **Contradicts** `psi/edips.py:360` (`:364` on the follow-up branch): after a kill the target is set to None, but the page moves it to the neighbour. Round-5's Edips area | HIGH | READ (sub, checked) |
| 5 | **TR-236** p.6 (1093) Fig. 2 "Usage of the cut instructions" (= IPSJ Journal 28(10)) | cut_me `p:-!,q`; cut_allocated_me `p:-!,q,r`; cut_me_and_proceed `p:-!`; cut_normal `p:-q,!,r`; cut_and_proceed `p:-q,!`; cut_me_and_fail `p:-!,fail`; cut_and_fail `p:-q,!,fail` (and the forms with a built-in `bl` first) | **d3**, "difference from d1 UNKNOWN" (`psi/kl0_opcodes.tsv:120`), has the witness `not(list(Tree)),!,Thesis=[Tree]`: a cut after a call, with the body going on. That is cut_normal, while d1 (a cut before any call, with an environment) is cut_allocated_me. Also d4 (`:9`) = cut_and_proceed, d6 (`:132`) = cut_and_fail, d5 (`:131`) = cut_me_and_fail, dc (`:6`) = cut_me, d2 (`:5`) = cut_me_and_proceed. It answers `docs/simpos/source_check_2026-11-24_opcodes.tsv:83` (NO SOURCE FOUND). The repo cites only Fig. 1. Still INFERENCE: the number → mnemonic binding, and that the 1987 trial set is PSI-II's | HIGH (d3), MED | READ (sub, checked) |
| 6 | **TR-044** (ESP Reference Manual, 1984) p.42 (A-5) §A.11 "Program Control" | `cut_and_fail` with no arguments, listed as a built-in beside `cut(Size)`, `absolute_cut(Level, Size)`, `relative_cut(Level, Size)`, `success(Level)`, `level(^N)` and `on_backtrack(Code)` | `docs/gaps.md:421` (BLT-cut_and_fail_0: "named by neither the ESP manual nor cil's class builtin: confirm it is a built-in"). The 1984 manual prints it as one | HIGH | READ (sub, checked) |
| 7 | **TM-1260** p.35 (32), the table beside Fig. 3 | **Microcode size:** Multi-PSI KL1 15,672 (3D38) words, 95.7% of 16K; PSI/UX KL0 25,859 (6503), 78.9%; PIM/m KL1 "23,754 (5AD6)", 71.0% of 32K, 11.2% of it SCSI. **PIM/m WCS:** 64 bits × 32K, plus 54 bits × 512 for the upper pipeline | The PIM/m decimal is a misprint: 0x5AD6 = 23,254 = 70.97%. This is an oracle for the used-word counts of the held `pimm.MEkbn` and of the PSI-III/UX KL0 store, and the repo does not cite it. That the held build is the same build is INFERENCE | MED | READ (sub, checked: the Multi-PSI and PIM/m rows); the PSI/UX row, the SCSI share and the WCS sentence READ (sub) |
| 8 | **FGCS'84** ANGC2-2 p.5 (414) §3.3 | **Level counter:** "incremented whenever a goal is called", saved in the control stack, reset to the caller's level. An inner OR clause has its own level (p at 4 calls a at 5). **Throws:** absolute/relative_cut_and_fail are fail-throws; `succeed(Level)` is a success-throw | Supports level/1 as call depth, callee = caller + 1 (`psi/kl0_opcodes.tsv:209`), and the OR's own level (`:133`, `:210`). Gives a meaning for BLT-succeed_1 (`docs/gaps.md:512`). The level's starting value is not printed | MED | READ (sub) |
| 9 | **TM-210** Fig. 2, via its held twin IPSJ 33rd 113880 p.2 (150) | **PSI-II sequencer:** Dispatch Memory **3K**, addressed by tag (MDR/IFR) and IR; MIR bits **52..0**; WCS 16K; address generator 13..0; micro stack 16; trace memory 1K | Settles phase 1 §5 (`deep_sweep_2026-12-29.md:227`: 3K or 8K, the MIR bits) | MED | READ (sub) |
| 10 | **TM-883** (PIMOS速修マニュアル 1.5, 1990) pp.13-14 (11-12) §3.2 | **CSP Console Panel** (`$ panel`). Auto-boot switches: CLEAR, INIT, IMPL, Patch, IPL, START PIMOS. **Pseudo Multi-PSI:** `pmpsi:kl1kp.kbn`, PATCH `pmpsi:kl1pat.com`, IPL `pimos:pimos.kbn`, `pimos.sym`, START 202. **Multi-PSI:** CLEAR `MCLEAR.MBN`; **two INIT files**, `MINIT.MBN` and `MIDAT.MBN`; IMPL `MPSI.MBN`; PATCH `MPSIPAT.com`; START **2000** | A second print of the primer's panel (`docs/literature_gaps.md:572`, which has the Pseudo values only). It adds the Multi-PSI column. 2000 is printed where IMPL is a `.mbn` microcode image, and 202 where it is a `.kbn`. That fits the help text's "Micro Start Address" against "KL1 Start Address" (`docs/environment_audit.md:879-895`). PIM/m's `20c` stays open | MED | READ |
| 11 | **IPSJ 115459** (WINCS, 1988) p.2 (907) Figs 2-3 | `window_class(with_cwi, output, sequence(precede,[input]), prohibition([output, as_markers]), joint([]))`; `outin(file) -> window_class(as_standard_io_window)` | with_cwi is an output mixin placed before the input classes; read as a prohibition, it excludes the other output mixins except as_markers (INTERPRETATION). Bears against `psi/standin/with_cwi.esp:24` (`nature as_graphics; % OURS`). KWIC's held nature list (`docs/simpos/required/requirements.tsv:853`) has no as_output or as_graphics either | MED | READ (sub) |
| 12 | **WINCS** (JSSST 8(1)) p.7 (60) | one_window and shared_window are WINCS `construct(...)` nodes: "one window, not divided" and "one window divided into several". The classes are reached through `select(as_superior)` | Settles `docs/simpos/subsystems/notes/ipsj.md:778`. Contradicts `:771` (C10) | MED | READ (sub) |
| 13 | **TR-478** p.6 (5) Fig. 1 | The merger as clauses: `merge([],Out):-Out=[]`; `merge([],In,Out):-merge(In,Out)`; `merge(In,[],Out):-merge(In,Out)`; plus the 3-input and vector forms. Clause 2 has a typo | `docs/literature_gaps.md:1589` has TR-466's Fig. 4 clauses from OCR, with the N decrement as INFERENCE. TR-478 prints the same clauses on a legible image: a closed input drops out, and the last one closes Out. The N decrement is still inferred | MED | READ (sub) |
| 14 | **TM-503** p.65 (64) Table 6.1 | `#pimos_binary_file` write/append open. **No version given:** write → version + 1; append → open the newest at its end (the largest non-deleted version if the newest is deleted); an absent name → version 1. **Version given:** write clears and creates that version; append opens it, or creates it if it is absent or deleted | Printed support for the OURS rules in `ref/pimm/fep_fs.py:33-36`, plus explicit-version rules that file lacks. PIMOS-1 (1988); the held 3.x handler (`docs/fep_services.md:1473-1478`) differs, an era difference | MED | READ (sub) |
| 15 | **TM-503** pp.36, 39, 40 (35, 38, 39) | PIMOS-1 window creation: `size(manipulator)`, `position(manipulator)`, `buffer(Name)` (created if missing), `deactivate`; defaults are screen size, position 0,0 and no title; `get_buffer(^Name)` | Backs the OURS first values (0,0) and the empty title at `docs/fep_services.md:977-978`, and the meaning at `:980`. It does not give sweep semantics for "manipulator" (`docs/simpos/subsystems/notes/ifs_libshell.md:305`) | MED | READ (sub) |
| 16 | **FGCS'92** POSP-1 p.7 (275); TM-1044 p.266 (257) | **POSP-1:** the 13-argument `scsi_command` "only reserves the operation"; NewSCSI is instantiated "after completing" it. **TM-1044:** the SCSI built-ins work at the reservation level; disconnect and reconnect are seen at the slit check | Read with TM-1044's command record (`literature_gaps.md:3091`), it supports the OURS early binding of NewSCSI at `docs/pimm_semantics.md:144`. Adds a citation to `docs/fep_services.md:1267` ("presumably") | MED | READ (sub) / OCR |
| 17 | **TR-792** pp.25-28 (24-27) Figs 9, 11, 12, 13 | **The MENDELS lift system.** cage: places open/close; methods open, up, down. button: off/on with vis!/req?/can?. Floor and cage button panels. Fig. 11 is the abstract matrix's slot use. Fig. 12 refines c_can into two methods with guards `X\=Y` / `X=Y` and a body `cancel_rf?(X,Q1,Q2)`. Fig. 13 is the cage_controller matrix: rows open1 … down; guards X=Y, X\=Y, COM=pass, COM=open, X<Y, X>Y; bodies Y:=X+1 and Y:=X-1. The cell transcription is in `~/pim-lit-ocr/phase2/C/report.md` | A printed net and matrices for a possible second MENDELS drive. `psi/readme/mendels_drives.md` has no lift content. `insync` / `outsync` occur nowhere in the repo. Fig. 14 (p.29) is unreadable at 96 ppi | MED | READ (sub) |
| 18 | **TR-449** p.22 (21) Fig. 10(d); p.21 Fig. 10(b) | (d) a model graph, nodes n1-n11, with edges s11, s12, s21, s22, r11, r12, r22 (one of the two r22 edges is probably r21). (b) a MENDEL/88 listing: `state(s:[thinking,eating]!thinking)`, a `method(...) <- true \| get_time(T)` | A third numbering of the 2-philosopher net (phase 1 C15). Match the three before using any as an oracle | MED | READ (sub) |
| 19 | **TM-090** p.73 (72), 1985 kana-kanji conversion | Bottom system band: line 1 echoes the input with homonyms (`>TORU 0.取る; 1.採る; 2.執る`); line 2 is `pf0=KANJI, pf1=TANGO, …`. Seven conversion kinds. A dictionary of about 35k words (420 KB) in main memory; longest match; last-in-first-out learning | Same band layout as `docs/simpos/subsystems/window.md:1243-1245`; the PF keys differ from the video's PF10=ON_OFF (a version difference). Our dictionary is OURS (SKK, `docs/gaps.md:652`) | MED | READ (sub) |
| 20 | **TM-803** (POOL manual, 1989) p.45 (42) Apps 7-8 | A complete `login.com`, dated 17-Oct-88; its `items_list` includes `{"pattern editor",pattern_editor}`. A `librarian.com` file of `{"Load PMPSI", fxd(">sys>user>pool>LOADPMPSI.COM")}` … | A dated print of the menu item, against the INFERENCE at `psi/standin/pattern_editor.esp:8-11`. Printed `fxd(...COM)` items in a Librarian file (`docs/simpos/subsystems/librarian.md:594,818-826`); which reading of fxd is right stays open | MED | READ (sub) |
| 21 | **TM-755** (LTB, 1989) p.48 (47) | `shell_transient :- [{lax, 'demo##demoLAX'}].`. Prose: SIMPOS has a command-input form, redirection and pipes | The login.com form, printed, matches the USAGE at `docs/simpos/subsystems/shell.md:525`. The prose bears on `shell.md:910-911` ("None of it is held"): the features existed, though their grammar is still not printed | MED | READ (sub) |
| 22 | **TR-044** pp.39-42 (35-38) App. A, signatures | **Agree** with `kl0_opcodes.tsv` in order and mode: set_physical_word `:196`, physical_word `:195`, first_location `:114`, set_location_element `:113`, new_heap/stack_vector `:107-108`, vector_tail `:207`, complement_string `:222`, absolute/relative_cut_and_fail `:211`/`:133`, system_register `:202`. **Add:** `value(?X,^Value)` for `:204` (blt 12); the *_extended built-ins take (X,Y,^R1,^R2), but which result is the high word is not printed. **1984 vs held:** area_top_pointer, area_size and area_size_limit take 2 arguments against our 3 (`:199-201`); absolute/relative_cut take (Level, Size) against Level alone (`:212`, `:210`); and_string takes 4 against 5 (`:220`); collect_garbage takes 0 against cil's /1 (`docs/gaps.md:451`) | Signatures only. A version difference, not contradictions | MED / LOW | READ (sub) |
| 23 | **TM-364** p.38 against `docs/gaps.md:397-398` | TM-364 names only `v2_as_esp_parser` / `v2_as_esp_unparser` (row 3) | Rows CLS-as_esp_parser and CLS-as_esp_unparser ("named only in tm0364") rest on a substring match. TM-161 p.18 (OCR) has `as-esp_unparser` in a profile table | MED | READ (sub) |
| 24 | Lineage and corroboration | **IRT-3** p.8: priority n/4095; with no pragma, the parent's priority. **IPSJ 115246** p.1: TCP/IP runs on its own board with downloaded firmware. **SPM-2** pp.4-5: Tick's `enqueue_goal_with_priority` experiments. **TM-353** Fig. 2: word 6 "Pointer to Method Table" is confirmed as a misprint; word 2's tag is unsettled (96 ppi). **TR-327** p.11 Table 2: another PIM's 5-state protocol. **FGCS'84** ANGC2-2 p.8: the PCB / EPCB split | `literature_gaps.md:1546,1548`; `notes/ipsj.md:517`; `environment_audit.md:214`; phase 1 §5; `f5_cu.md:60`; `kl0_opcodes.tsv:172,176` | LOW | READ (sub) / OCR |

**KNOWN** (the repo already cites these pages for the same point):

| report | pages | already cited at / note |
|---|---|---|
| IPSJ 122601 | pp.1-2 | `notes/newipsj.md`, `window.md:316`. It names monogyny_hash_index and library_utility only |
| TM-125 | pp.11, 14, 15, 17, 18 | |
| TM-100 | pp.8, 13, 14, 17 | |
| TM-065 | p.13 | |
| TR-056 | p.8 | |
| TM-115 | pp.41, 93, 115-116 | |
| WINCS | pp.5, 9 | |
| IPSJ 118569, IPSJ 114012 | p.2 each | |
| TM-364 | pp.36, 74 | |
| TR-236 | p.5 Fig. 1 | |
| TM-444 | p.31 | contradicts our line: C1 |
| TR-670 | pp.139-143 | `u2.md:113,118,138`, `psi3_hw_spec.md:145` |
| TR-670 | p.117 | its write-stack rule is at `ref/pu/readme/f5_cu.md:53` |
| IPSJ 116581 | p.2 | = TM-662 |
| TM-1044 | p.22 | |
| TR-478 | p.5 | |

**Nothing relevant:**

- TR-641 p.15: a caption only.
- TM-976 p.56: `operator_pool` there is a KL1 buffer option.
- TM-964 p.4: CAL 1.4 install notes, class names only.
- FGCS'92 SESS-4 p.1: the "pimos.h" hit is an OCR false match.

**Page corrections to phase 1 §5:**

- TM-503 Table 6.1 is on PDF p.65, and is a file-version table, not an FEP message table.
- TM-090 Fig. 1 is on PDF p.52.
- TR-478 pp.5-6 are about the merger, not the cache.

## 4. Contradictions (our file:line against the page)

| # | Our line | What it says | What the page says |
|---|---|---|---|
| C1 | `psi/kl0_opcodes.tsv:85` | put_local_value: "on the PSI the value is globalised if it is on the local stack" | TM-444 p.31 (30): put_local_value tests whether the permanent variable is an unbound variable of its own environment, and if so sets a **pointer** to it. Globalising is printed only for unify_local_value, so `:74-75` stand. READ (sub) |
| C2 | `ref/pu/readme/u3.md:385`; `ref/pu/pu.py:1066-1079` | which rassy list has the SUSPF/CGCF names crossed is "not decided" | TM-1260 p.35: reset_SUSPF is sw4 and reset_CGCF is sw3, so 07 = SUSPF and 06 = CGCF. Rassy's MCF-list names (`u2.md:132`) are the crossed list. Our usage pairing stands (row 1) |
| C3 | `ref/pu/readme/u2.md:133` | execute's set-up MDR2 := pc + 2 + c16 is OURS | that MDR2 holds the label (PC + ir/s16) is printed; the +2 is not addressed (row 1) |
| C4 (candidate) | `ref/pu/readme/u2.md:85` | `4cc0` "YR := R0d, R15 := YR"; `4cc3` "W14 := XR" | word 1 `CRR := mdr1 - 2, yr <- 3`; word 4 `r04 := xr`. `pimf.py:657` already models crr − 2, so u2's text looks stale. The register names are not mapped (R0d/R15/W14 against CRR/yr/r04) |
| C5 | `psi/espc.py:205-221` | the key values are OURS, and "only their distinctness matters" | TM-388 App. E prints them (row 2). It also aliases help = pf#8 and up = pf#15, so the real table is not even all distinct |
| C6 | `psi/cil.py:152-159`; `docs/simpos/subsystems/window.md:1096`, `:1105` | key#enter's value "is not printed"; the values are not held | printed: enter = FF (row 2). How CIL's `Code < key#enter` reads with FF is not worked out |
| C7 | `psi/standin/as_standard_io_window.esp:38-39` | `nature as_input, with_bell` (INFERENCE) | as_standard_input, as_standard_output (row 3) |
| C8 | `psi/edips.py:360` | after a kill, target := None | TM-090 Fig. 1(D)/(E): the target moves to the neighbour (row 4) |
| C9 | `docs/gaps.md:397-398` | as_esp_parser / as_esp_unparser are "named only in tm0364" | TM-364 names the v2_ classes (row 23) |
| C10 | `docs/simpos/subsystems/notes/ipsj.md:771` | 「プロセス間共有」 = `shared_window` (INFERENCE) | WINCS p.7: shared_window is "one window divided into several". The held cil `shared_window` has the nature `with_shared_window` (`notes/ifs_window.tsv:234`), so with_shared_window is the likelier name (INFERENCE) |
| C11 | `psi/standin/with_cwi.esp:24` | `nature as_graphics; % OURS` | WINCS keeps with_cwi apart from the other output mixins (row 11; an interpretation) |
| C12 | `psi/kl0_opcodes.tsv:120` | d3: "difference from d1 UNKNOWN" | cut_normal against cut_allocated_me (row 5) |
| C13 | `docs/gaps.md:421` | cut_and_fail: "named by neither the ESP manual …" | TR-044 §A.11 lists it (row 6). Which ESP manual the row means is not stated |
| C14 (version difference) | `docs/pimm_semantics.md:133-134` | 0..4096 from the held KL1 manual, computed by VPIM's `>> 12`, which the held firmware runs; "the current priority at its top" labelled ours | the 1988 papers IRT-3 p.8 and TR-483 print n/4095, and the held `pimos.logins` has MaxPrio 4095 (`fep_services.md:1185-1187`). Since the held manual and firmware give 4096, this is an era difference, not an error. What is printed besides: the top-of-range rule for a new shoen's top goal (IRT-3 p.8; `literature_gaps.md:1548`), which `:134` labels ours |
| C15 | `docs/pimm_semantics.md:143` | scsi_init Info `{16000,8,4,0}` (OURS) | VPIM prints the third element as a flag, 0 or 1 (`literature_gaps.md:3076`). This sets VPIM against the PIM/m stand-in; flagged, not decided |
| C16 | `docs/environment_audit.md:214`; `docs/gap_analysis.md:148-149` | `merge` is "not the machine's merger" | stale: `pimm_semantics.md:150` records the firmware's merger (owner decision 2026-12-01) |
| C17 | `docs/deep_sweep_2026-12-29.md:167` (TR-327) | the commands include ER | TR-327 contradicts itself: the text (pp.8-9) has ER "Exclusive Read", while Table 2 (p.11) has RI "Read Invalidate" |

## 5. Recommended actions, by area (for a follow-up agent)

**ref/pu, microcode (the PU owner):**
1. Cite TM-1260 p.35 Fig. 3 at `u3.md:385` and in the `pu.py` SUSP_FLAG_OPS comment. The
   pairing becomes PRINTED, rassy's MCF-list names are recorded as crossed, and the
   `susp_flags_rassy` injection stays.
2. Cite TM-1260 at `u2.md:133`: MDR2 = the label and `mdr1 := CRR` are printed; keep the `+ 2` convention labelled as it is.
3. Re-read `u2.md:85` against the printed words; C4 is a candidate.
4. Compare the held `pimm.MEkbn` used-word count with 23,254 (0x5AD6), and the PSI-III
   KL0 store's with 25,859 (0x6503). If the counts match, that is a check on the held
   images (row 7).
5. Look for further pages of TM-1260's PIM/m section beyond p.35. Only p.35 was read.

**SIMPOS window system and espc (psi/):**
6. Replace `espc.KEY_CODES`, `PF_BASE` and the modifier bases with the TM-388 App. E
   values (row 2). Keep key#lf = 10 and mouse# as atoms. Re-check CIL's
   `Code < key#enter` shim (`cil.py:152-161`) with enter = FF, and update
   `window.md:1089-1105` and gap G2. Re-run `test_espc` (the kappa2 pins may move) and
   the CIL tests. This is a code change with re-pins, so it is its own milestone.
7. Give `standard_io_window.esp` the printed nature list (row 3). Rebuild
   `as_standard_io_window`'s natures as as_standard_input and as_standard_output, with
   with_formatted_output (`putf/3`) under the output side. Mark the tree PRINTED (TM-364
   p.38) in `printed/classes.tsv`, tier PRINTED-INTERFACE.
8. Correct `gaps.md` CLS-as_esp_parser / unparser to the v2_ names, through `tools/gaps.py`
   (row 23).
9. `with_cwi.esp:24`: drop or relabel `as_graphics` in view of WINCS Fig. 3 (row 11).
   Fix `notes/ipsj.md:771` (C10).

**KL0 (psi/kl0_opcodes.tsv):**
10. Row `:120` d3 = cut_normal and d1 = cut_allocated_me (INFERENCE binding, TR-236
    Fig. 2 PRINTED usage). Add the Fig. 2 citation to rows `:5`, `:6`, `:9`, `:131`, `:132`.
11. Row `:85` put_local_value: drop "globalised", per TM-444 p.31 (C1).
12. `gaps.md:421` BLT-cut_and_fail_0: cite TR-044 §A.11. Row `:209` level/1: cite FGCS'84
    ANGC2-2 p.5. BLT-succeed_1: cite TR-044 `success(Level)` and ANGC2-2.
13. Rows `:199-201`, `:210`, `:212`, `:220`: note the 1984 arities as a version
    difference (row 22).

**Edips (round-5 agent):**
14. After a kill, move the target to the neighbour, rightward and leftward, per TM-090
    p.52 Fig. 1 (C8). Mark `edips.md:35` PRINTED.

**PIMOS / FEP / pimm semantics:**
15. `pimm_semantics.md:134`: relabel the top-of-range rule as printed (IRT-3 p.8,
    TR-483). Note n/4095 as the 1988 papers' scale beside the held manual's 4096 (C14);
    no behaviour change.
16. `fep_fs.py:33-36`: cite TM-503 Table 6.1 and add its explicit-version rules (row 14).
    `fep_services.md:977-980`: cite TM-503 pp.36-40.
17. `literature_gaps.md:1589`: the merger rule is PRINTED (TR-478 Fig. 1). Fix the stale
    `environment_audit.md:214` and `gap_analysis.md:148-149` (C16).
18. `fep_services.md:1267`: cite TM-1044 p.266 and POSP-1 p.7. Look at the scsi_init
    Info third element (C15).
19. `literature_gaps.md:572`: add TM-883's Multi-PSI column and the 2000 / `.mbn`
    pairing (row 10).

**MENDELS (lowest; each would be a new drive):**
20. The lift system, TR-792 Figs 9-13, is a candidate second printed net (row 17).
21. Match the three 2-philosopher numberings (TR-449 Fig. 10(d), TM-627, TR-449 p.12)
    before using any of them.

**Docs housekeeping:**
22. `literature_gaps.md` or `pu_acquisition_targets.md`: record TM-210 → IPSJ 113880
    (3K dispatch, MIR 52..0) (row 9).
23. Fix `deep_sweep_2026-12-29.md` §5's page numbers (§3 above).

## 6. Owner questions

1. **Key codes (row 2).** TM-388 App. E is the only printed key table, for one release.
   Should espc adopt it whole, including the pf aliases (help = pf#8, up = pf#15)? It
   agrees with the held cells' witnesses (key#lf = 10, mouse# atoms). It sits uneasily
   with CIL's `Code < key#enter` skip, which reads as if key#enter were small; FF is
   above ASCII, so the skip would also pass every 8-bit control code. That fits a
   "skip below enter" reading as well as the OURS shim does.
   *Recommendation:* adopt it, labelled PRINTED (TM-388 App. E), in one milestone with
   the re-pins. Drop the CIL shim only if CIL's tests pass with FF; otherwise keep the
   shim, labelled OURS, and record the tension.

No other finding needs an owner decision: the priority-scale difference (C14) is between
eras, and the held firmware stays the oracle.

## 7. Still open

- TM-078 p.43 Fig. 1, TM-353 Fig. 2 word 2, TR-792 p.29 and TM-1241 p.7 need better
  scans: all are 96 ppi originals.
- Kanji recall (§1). A 300 dpi re-OCR of the 967 scored pages was not done.
- **Not opened** (scored 20-57 but unassigned): TM-115 pp.16-21 and 50, TR-180 p.12,
  TM-503 p.70, TM-161 pp.12-13 and 18, TR-529 p.6, TM-451 p.34, TM-355 p.2, TM-1044
  pp.33, 181-272 (create_shoen, scsi), TM-958 / TM-945 / TM-946 (PDSS manuals:
  pimos_timer, passive_unify), TR-483 p.13, TR-248 p.14, TR-041 pp.20, 34, TM-066 pp.19,
  26, TM-878, TM-882. Nor anything below 20. A next pass should start here.
- **The hyphen-only list** (`hyphen3.tsv`, 996 pages) was used for scoring, not read
  as a list. `bind_hook` (33 pages; open site `psi/kl0_opcodes.tsv:214`, OURS) was cut
  by the report-df limit: its pages are FGCS'84 ANGC2-1/2-2, RandD-4, PRS5, CLTP-2 and
  the JSSST ESP paper, and phase 1 row 6 (TM-354) covers it only for PSI-II.
- Helper notes and crops (the lift-matrix transcription of row 17 among them) are
  copied to `~/pim-lit-ocr/phase2/` (outside the repo).
- The tools and tables are in `~/pim-lit-ocr/`, outside the repo: `match3.py`,
  `queries_terms.py`, `term_df3.tsv`, `hyphen3.tsv`, `hits3.tsv`, `hits3_filt.tsv`. To
  re-run: `python3 ~/pim-lit-ocr/bin/queries.py <pim> && python3 ~/pim-lit-ocr/bin/match3.py <pim> 3`.
  The filter step is `bin/filt3.py` (writes `hits3_filt.tsv`) and the gap-register
  row queries are `bin/rowq.py`.
