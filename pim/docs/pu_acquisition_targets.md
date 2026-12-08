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
   smallest artifact.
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
