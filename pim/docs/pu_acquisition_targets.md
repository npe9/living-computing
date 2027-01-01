# What is still missing for the PU's control semantics, and where it might be (2026-12-08)

The gap is **not the microword format**: the PSI-I, PSI-II and PSI-III
layouts are printed (Nakashima's thesis = ICOT TR-670, Figs. 3-11, 3-19,
3-25; `psi_microword.md`), field names come from the held reverse
assembler `pimmutil##rassy` (`binary_reverse_engineering.md`), and
`asm/mekbn.py` decodes every word. The gap is **what particular field
values do** (open list: `ref/pu/STATE.md` "Open undecoded fields", e.g.
`203a` CCF 1b, `4258` cond tag0, `2269` em2_01, ALF 2 EM2 0/10). Each is
decided word by word on held words today. This file lists sources that
would decide them wholesale. Owner request 2026-12-08, from an external
search the owner ran; leads checked here against what is held.

## Confirmed facts (checked 2026-12-08)

- **PSI-III microcode was translated from the PSI-II.** Van Roy, "1983-1993:
  The Wonder Years of Sequential Prolog Implementation", DEC PRL Research
  Report 36, Dec 1993, §3.2.1, printed p. 46: "It is binary compatible
  with the PSI-II and has almost the same architecture with a clock rate
  of 15 MHz. The microcode was ported from the PSI-II by an automatic
  translator." SECONDARY (a survey). For PIM/m the same is PRINTED by ICOT:
  "made from conversion of Multi-PSI/V2 microprogram by hands or partially
  in automatic translation" (FGCS'92 overview p. 54 = TR-775 p. 6; Japanese
  92jOUT1 p. 4: 手作業と自動変換を織り交ぜて).
- **PSI-II microprogram development** (bit special issue on FGCS, part 1,
  ch. 4 §4.3.1, printed pp. 30-31, read on the page image): Mitsubishi
  did the detailed hardware design and manufacture (Nakashima Hiroshi,
  Nakajima Katsuto proposing; Ikeda, Kyo manufacturing); **Oki shared the
  microprogram development (細野 Hosono, 三井 Mitsui)**; hardware finished at
  Christmas 1986; the microprogram, "debugged on a simulator on the
  DEC20", was roughly complete by summer 1987; about 300 PSI-IIs were
  built, mostly by Mitsubishi, some by Oki.
- **Multi-PSI/V2 (PSI-II) micro-source used TR-021's syntax.** Miyauchi
  (MELCO), Ichiyoshi (ICOT), 「マイクロコード・チェッカ『マイクロリント』の
  開発」, IPSJ 40th national convention 1R-3, 1990
  (`lit/ipsj/118717_KJ00001338334.pdf`): steps of `,`-separated field
  operations ending in `.`, `%` comments, `$`-local labels, `gosub` /
  `return`, `if (zero) goto label`; the WCS is 16 Kwords; its front end
  "was built easily with the microassembler" (マイクロアセンブラを利用
  して容易に作成できた). Same conventions as TR-021 §2.3
  (`psi1_microassembler.md`): INFERENCE that TR-021's retargetable
  assembler, or a descendant, assembled the PSI-II's microcode, so a
  PSI-II / PSI-III **machine-definition file** (TR-021 §2.5, about 1000
  lines for the PSI-I) probably existed.
- **TM-210's Fig. 2 is legible in its IPSJ twin (2026-12-31).** TM-210 (2 pp.,
  a 96 ppi scan; `deep_sweep_2026-12-29.md` §5 listed Fig. 2 as unreadable:
  3K or 8K) is the same paper, with the same layout and its own pagination
  ("- 4 -"), as IPSJ 33rd national convention, Nakajima et
  al., 「マルチPSI要素プロセッサPSI-IIのアーキテクチャ」, pp.149-150
  (`lit/ipsj/113880_KJ00001330686.pdf`; both PDF p.2 compared on the page
  images, TM-210's at 50 dpi). Its p.2 (folio 150) Fig. 2 「PSI-IIシーケンス制御部」,
  read at 400 dpi: **Dispatch Memory 3K**, addressed by the tag (MDR/IFR) and IR;
  **MIR bits 52..0**; WCS 16K; address generator bits 13..0; micro stack 16;
  trace memory 1K (PRINTED). §3.4 on the same page: the microinstruction was
  cut from the PSI's 64 bits to 53, which agrees with MIR 52..0; the paragraph before §2.5:
  the Dispatch Memory's patterns went from 12 to 32. PSI-II, not PIM/m
  (`deep_sweep_phase2_2026-12-30.md` row 9).
- **No PSI-II control store is held.** `psdpim.tar.Z` holds PSI-III-family
  stores only: `syspsi` (KL0) and `pimm.MEkbn` (Pseudo PIM/m KL1);
  `mpsicspR` is the Multi-PSI CSP in ESP, not microcode. Both held stores
  are, by the sources above, products of translation (syspsi from the
  PSI-II's, pimm.MEkbn from Multi-PSI/V2's).
- TR-670 is the thesis already read (same title, Nakashima, July 1991;
  one printed page per scan, printed p. N = PDF p. N + 6, checked at
  p. 113 / Fig. 3-19); its cleaner scan can re-read Fig. 3-19's widths,
  read so far at 200 dpi only. TR-278 (Uchida, "Inference Machines in
  FGCS Project", June 1987, 11 pp.) and TR-828 are now held. TR-045,
  TR-236, TR-265 (the SLP'87 PSI-II hardware paper), TR-274 were already
  held and cited.

## OCR search of the held corpus (2026-12-08, two engines agreeing)

機械定義 only TR-021 / TM-161 and their IPSJ version (113884); マイクロアセンブラ
only TR-021 and microlint; マイクロ命令変換 only PIM/c (TM-1000, TM-1260
pp. 84-88, IPSJ 120650: a VPIM-to-microcode generator, a sibling
machine's tool); 制御信号, ニモニック: PIM/i and switching-unit chips only;
論理シミュレータ, テストパターン, 設計データ: KL1 applications and diagnosis demos (logic simulation, test
generation), not PU design data; マイクロ命令定義, マイクロプログラム変換,
論理設計仕様, デコード論理, 保守診断: no hits. **No held document describes
the PSI-II-to-PSI-III translator, a PU machine definition, or PU logic
design.**

## Targets, ranked (none held)

1. **The PSI-II / PSI-III microassembler machine-definition file** (TR-021
   §2.5 form: `field(...)`, `mnemonic => field <- value` rules). It would
   give every field value its mnemonic and constraints. Highest value,
   smallest artifact. That a PSI-II one existed is PRINTED: TM-232 PDF p2
   (folio 6), "the dedicated PSI-II assembler, made with the ported
   general assembler, is also ready on PSI"; its Fig. 1 draws the general
   assembler's input as a machine definition (機械定義) (deep sweep row 25,
   read on the page image 2026-12-29).
2. **Microassembler listings** (symbolic step beside its hex word) for any
   PSI-II, Multi-PSI/V2, PSI-III or PIM/m firmware module. A few pages
   would decide many open fields by matching against held words.
3. **The PSI-II-to-PSI-III translator** (and the Multi-PSI/V2-to-PIM/m
   one): its mapping tables pair PSI-II mnemonics with PSI-III encodings.
4. **The DEC-20 PSI-II microprogram simulator** (and any PSI-III one): an
   executable meaning for every field.
5. **Mitsubishi PU logic-design documents**: decode truth tables, LSI
   netlists, verification test vectors, engineering change notices.
6. **Maintenance diagnostics** for PSI-II / PSI-III / PIM/m, and the CSP's
   (boot protocol, register access through MIR/DR/MDR1, TM-1213).
7. **A PSI-II control store** (Multi-PSI/V2 firmware, PSI-II ESP firmware).
   With it, the binary compatibility of PSI-II/PSI-III and Multi-PSI/V2 /
   PIM/m would make a differential oracle: corresponding routines must
   make the same architectural change, which constrains unknown PSI-III
   field values (relational symbolic execution).
8. **Patents**, Mitsubishi Electric (and Oki), JP and US, about 1985-1993:
   tagged-data processing, hardware unification, tag-dependent branching,
   two-phase microinstruction execution, decode-table (nanocode) caching,
   symbol / atom number allocation. Not yet searched.

Where to ask: Mitsubishi Electric (Information Technology R&D Center,
Kamakura; the PSI/UX team named in TR-714: Masuda, Matsumoto, Ikeda),
Oki Electric (Hosono, Mitsui), the thesis author Nakashima Hiroshi, Nakajima Katsuto, Ichiyoshi Nobuyuki (ICOT), the AITEC
/ JIPDEC archive, and the IPSJ Computer Museum.

## Second external search (owner, 2026-12-08), checked against what is held

- **Already held and read:** Mitsubishi Denki Giho 62(2) 1988 (8802, 「LSI化
  高性能AIワークステーション MELCOM PSI II」), 62(12) 1988 (8812, マルチPSI
  システム), 65(11) 1991 (9111, PIM/m VLSI): `lit/journals/mitsubishi_giho/`,
  `literature_gaps.md` §9 table. IPSJ 90-ARC-80-8 (PSI-II memory
  architecture) = TM-859, held. ICCD'90 "A Pipelined Microprocessor for
  Logic Programming Languages" = TM-862 (summary), held and read; the full
  ICCD'90 paper is still not held (`literature_gaps.md` line ~1356).
- **The 1984 firmware tool chain, PRINTED and held:** FGCS'84 Japanese
  report 84jOUTPUT4 (Uchida, SIM progress report), PDF p. 2: the
  development support system is a microassembler, a micro-simulator, a KL0
  assembler and linker, and a hardware-monitoring system run on the SVP;
  p. 3: about 12K microprogram steps, over 160 built-ins. FGCS'84
  84eANGC2-2 p. 9: the micro-interpreter was debugged "using the
  microprogram simulator written in Pascal before the PSI hardware was
  completed"; first version to the software group March 1984. (PSI-I. The
  owner's "6,000 lines of Pascal", June 1983 and August 1983 dates come
  from a report not found in the held OCR; not cited here.)
- **US 4,896,258 is Hitachi's, not Mitsubishi's** (Google Patents, read
  2026-12-08 by a fetch agent, summary-level for the background): Hitachi
  Ltd / Hitachi Engineering, priority JP 1985-07-04, family EP0207519. It
  cites the PSI-I hardware papers of the Logic Programming Conference '84
  as prior art and names their limits ("the tags have their bit length
  fixed at 6 bits"; a memory read renews the read buffer, so judging
  several tags needs transfers to the work file). So it describes
  Hitachi's alternative, not the PSI line's mechanism: **no evidence for
  PU semantics**. The 6-bit tag remark is a SECONDARY note on the PSI-I,
  consistent with the PU's `alf_same_tag` comparing 6-bit tags
  (`ref/pu/STATE.md`, INFERENCE there).
- US 5,345,570 (Mitsubishi, microprogram control circuit, 1991) and
  US 5,210,864 (Mitsubishi, pipeline test path, 1989): no mention of PSI,
  PIM, inference or logic programming found; provenance unproven, not used.
- **New acquisition routes:** MELCOM PSI commercial documentation
  (maintenance, field-engineering, installation manuals, diagnostics);
  MITI-authorised commercialisation and technology-transfer records
  (search terms 利用許諾, 技術移転, 成果移転, 成果物一覧, 納入仕様書, 委託研究
  成果, 保守資料, ファームウェア仕様書); Mitsubishi Electric Digital Innovation's
  corporate history; the IPSJ Computer Museum's MELCOM PSI entry;
  Takeda Yasutaka (TM-862, TM-859 co-author) as a contact; the SVP
  monitoring software and the DECsystem-20 backups of the 1983-87
  firmware tools.

## Third pass (owner, 2026-12-08): the boot environment first

The obstacle to "Shell>>" is now the boot environment, not the PU
(`pu_fast_plan.md` decisions 8-10, boot milestones B1-B3). The host-side
boot software is held: `boot.init` (17 May 1991, `literature_gaps.md`
~3688), the CSP `pimmcsp` (clear / init / impl / patch / ipl / start),
`pimm.MEkbn`, `pimm_ipl.kbn` / `.sym`, `pimos.ipl` and its modules. What is
missing is the CSP's **data files**: `pmpsi:pimm_patch.com` (boot.init's
patch step), the real machine's CLEAR / INIT `.mbn` ("Don't care on
Pseudo" in boot.init), and the primer's `kl1kp.kbn` / `kl1pat.com`. They
are the likeliest producers of the inputs no held code supplies: the
builtin table 3000-33ff, cell 200, (10 : 9), wpkbb / wpkbl. INFERENCE;
the next check is what the held CSP's patch step can write.

**Held-corpus OCR, two engines agreeing:** システム生成, 組込み述語テーブル
hit only Common ESP and CHI papers; アトム番号 in TR-670 is atom hashing,
not allocation; `boot.init` only in TM-883 / 884 (PIMOS 1.5 manuals,
used); no hits for `pimm_patch`, `kl1kp`, `kl1pat`, パッチファイル,
初期化テーブル, 保守プロセッサ, `pimos.ipl`.

**Already held, so not acquisition results:** PDSS V2.52 complete tape
(`docs/nonlocal/pdss.tar.Z`, emulator V2.52.21, every directory of TM-958's
inventory); VPIM (`vpim.tar.Z`; cited by 10 `ref/pimf` modules as
SECONDARY; `string_operation` 65 occurrences, a reference for F4); the
FGCS'92 volumes; the FGCS final evaluation (`lit/web/www.airc.aist.go.jp/
Museum/FinalEval/`); Uchida's 1994 follow-on report (94eGENR); JIPDEC
J0005062 = 第五世代コンピュータ・プロジェクト最終評価報告書, 30 Mar 1993, 43 pp.,
read 2026-12-08: no deliverables or transfer inventory.

**Pascal simulator, PRINTED:** 84jJ05 (Japanese 1984 R&D report) PDF p. 7,
printed p. 51: PASCAL, about 6000 lines, first version on the DEC2060 in
June 1983; first microcode subset debugged on the cross system Nov 1983
and given to the hardware makers; firmware specification v1 end of FY1983;
SVP debug monitor about Jan 1984; real-machine debugging from Feb 1984;
IPL debugged Apr 1984 (PSI-I). Replaces the "not found" note above; the
August 1983 date stays retracted.

### Installation census (acquisition contacts)

ICOT loaned PSI machines abroad with software, data and documentation
(SICS, ANU and Oregon MOUs on the AIST museum's international-exchange
pages; not yet held). Dates from `icot_software_survey.md` line 662;
people from Uchida 1994 (94eGENR) and the final evaluation.

| Priority | Site | Machines, dates | People named |
|---|---|---|---|
| 1 | NIH | PSI-II pair Oct 1990, PSI-III later; to Oct 1992 | R. J. Feldmann, G. S. Michaels |
| 2 | Argonne | PSI-II pair Jun 1990 - Mar 1992; Multi-PSI workshop Oct 1989 | E. Lusk, R. Overbeek, R. Stevens; ICOT installers Ichiyoshi, Susaki, Furuichi, Minami |
| 3 | JAIST | a PSI with its MP-series manuals (CiNii) | - |
| 4 | Mitsubishi | MELCOM PSI / PSI-II / PSI/UX service documents, firmware | Masuda, Matsumoto, Ikeda (TR-714) |
| 5 | SICS | Aug 1990 - 1994 | - |
| 6 | ANU, Centre for Information Science Research | Aug 1991 - 1994 | M. McRobbie, J. Slaney |
| 7 | Oregon | from Jan 1993 | J. Conery, E. Tick |
| 8 | LBL | PSI-II pair Dec 1990 - Jul 1992 | C. Cantor, C. Smith |

A PSI-II / PSI-III site holds SIMPOS / ESP media, which can give the
CSP's patch-file format and a PSI-family INIT / CLEAR `.mbn`; PIM/m files
only if the site had the pseudo-PIM environment, which ICOT says "is on
PSI-2 and was lent". Ask for that by name. Not yet searched: NDL
(refused, HTTP 429), WorldCat, the machines' disposition after the loans.
Not held: the three MOUs, the Kahaner ICOT summary (Usenet, 1990),
McRobbie's "Report on ANU/ICOT Cooperation" (uedalab.jp, printed p. 77).

Revised priorities: 1 CSP data files and the patch-command format; 2 KL1
builtin-table generation; 3 PIM/m IPL / installation docs; 4 memory
images; 5 CSP-PU protocol; 6 a printed PIMOS boot transcript; 7 the PU
machine definition; 8 translator / simulator; 9 a PSI-II control store;
10 the full ICCD'90 paper.
