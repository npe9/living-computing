# Acquisition research: surviving PSI and SIMPOS software (2026-12-13)

This search followed `acquisition_ask_list.md` and `icot_software_survey.md` §5.2.
It did not repeat what these already log:
- `simpos/subsystems/web_search_2026-11-24.md`;
- `simpos/subsystems/search_machines_2026-11-24b.md`, which covers the 14 IPSJ satellites, the JAIST, Kyoto, Keio,
  Waseda and Kanagawa OPACs, a Yahoo! window, nine Giho issues and patents;
- `psi_acquisition.md` §9-§16;
- `icot_software_survey.md` §4.1.

Nobody was contacted. All accesses were made on 2026-12-13.

Labels:
- **READ**: the sentence a row rests on was read on the page image, or in a clean text layer where that is stated.
- **OCR**: machine OCR only. The page image was not checked by eye.
- **INFERENCE**: this document's own reading, not a statement in the source.

Lead ratings:
- **A**: a named place where PSI media or a PSI machine plausibly survives.
- **B**: a named place that once held PSI software, with survival unknown.
- **C**: background, or a negative result.

## 1. TR-087 on SIMPOS cross-development (task 1)

The source is `nonlocal/lit/trtm/tr0087.pdf`: Yokoi, Uchida and ICOT Third Laboratory, "Sequential Inference
Machine: SIM, Its Programming and Operating System", October 1984. It has 13 PDF pages and no text layer. The page
images were rendered at 150 dpi, and pages 10-11 were read by eye. The pages carry no printed folio, so PDF pages are
cited.

| Where | What it says (READ) |
|---|---|
| PDF p10, §5.1 "ESP Cross System" | "All of SIMPOS is written in ESP. Since they were designed and coded before the hardware had become available, we needed a cross system of ESP." "Most of the programs are written in PROLOG and some are in PASCAL on a main-frame machine." They are the ESP interpreter, the ESP cross compiler (to KL0), the KL0 cross compiler, the KL0 cross linkage editor, and "miscellaneous utility programs for inspecting database of the linkage editor". |
| PDF p10-11, §5.2 | The ESP runtime support is written directly in KL0. It traces ESP-level calls, and its I/O goes through the console processor's `read_console` / `display_console`. |
| PDF p11, §5.3 "IPL" | "When debugging of SIMPOS first began, programs to be debugged must be compiled and linked completely on the main-frame machine, transferred to a mini-computer through a network, and then loaded down to PSI. The network transfer and down-loading took almost unbearably long time." Later an IPL written in ESP took over: "modules of programs to be debugged are separately compiled, partially linked and stored in flexible disks (Ueda et al. 1984). Loading from the flexible disk and the final linkage are done by the IPL on PSI itself." |
| PDF p11, §6 | SIMPOS design began in fall 1982. The ESP support system "is now operational on a development system", with an ESP cross compiler, an ESP cross linker and an ESP simulator. SIMPOS was "cross-debugged on the ESP simulator since October 1983". The first PSI was produced in December 1983, and the software group got it in March 1984. The IPL became operational in May 1984. |
| PDF p12, §6-7 (OCR of a clean English page, not viewed) | A preliminary SIMPOS was due for internal use in October 1984. About 40 people from ICOT, Mitsubishi, NEC, Oki, Matsushita and Sharp were developing SIMPOS. |

**What TR-087 does not say.** It names no machine model, no host name and no site. "DEC" appears only in references to DEC-10
Prolog (PDF p7 and the reference list). The machines are named by two other held reports:

| Source | What it says |
|---|---|
| TR-086 PDF p8 (`trtm/tr0086.pdf`, OCR of a clean English page; the page image was not viewed) | "the first versions of the ESP compiler and simulator were made on the DEC 2060 as a cross system in August [1983]". A minicomputer, a PDP11/23, "was connected to the DEC 2060 via DECnet". It was named SVP (PSI's supervisor processor) and was later used "for debugging the kernel parts of SIMPOS, for example, an IPL". |
| TM-143 PDF p6 (`trtm/tm0143.pdf`, Japanese; READ by eye) | 「SIMPOSの開発には、汎用大型コンピュータ DEC-2060 とミニコン DEC LSI-11 が使われた。」 Its diagram: DEC 2060 (クロス・システム), then ファイル転送, then DEC LSI-11 (SVP), then フロッピ経由, then PSI (CSP) (実機). |

The sources print the SVP differently: TR-086 calls it a PDP-11/23, and TM-143 a DEC LSI-11. A PDP-11/23 is an LSI-11
family machine, so the two need not conflict (INFERENCE).

The IPL paper TR-087 cites is IPSJ 29th national convention 4E-9, 1984, "IPL Scheme of SIMPOS". The IPSJ
digital library starts at the 33rd meeting, so that paper is not online (see `web_search_2026-11-24.md`).

**For acquisition** (INFERENCE):
- The 1983-84 cross-development trees lived on ICOT's DEC 2060, under TOPS-20, which the survey's Qute row also
  places at ICOT. They held the ESP cross compiler and simulator, written in Prolog and Pascal, and the SIMPOS
  sources of that date.
- A DEC-20 backup tape (DUMPER format) from ICOT would be the form such a tree takes.
- The 1984 IPL flexible disks hold partially linked modules, not source.
- Both predate SIMPOS 1.0, so they are early, not the system the held applications call.
- Rating **B**: nobody is named as holding them.

## 2. MELCOM PSI installations (task 2)

**The finding for survey §5.2 row 9.** No outside MELCOM PSI customer was found in the held Giho issues, as far as a
text-layer search could see. The applications in Giho 8609 are Mitsubishi's own prototypes, and not all of them ran on a
PSI. The earlier note's domains (manufacturing, railway diagnosis, space, office automation) are these articles'
application areas, not customer installations.

The 22 held Giho issues were searched by text layer for PSI near 納入, 導入, 稼働中, 顧客 or a company form: 8412,
8512, 8609, 8612, 8707, 8712, 8802, 8805, 8810, 8812, 8901, 8907, 8912, 9012, 9103, 9106, 9111, 9112, 9206, 9212,
9312 and 9412, at `nonlocal/lit/journals/` in the main checkout. The only hits are generic phrases such as
「当社のコンピュータ納入の豊富な経験」 (8609).

The limit: the text layers are OCR of uneven quality and often print PSI as PS1 or PSD, so a customer named
away from a clean "PSI" would be missed. This is a negative only within that limit.

Every organisation below is named by a published source as using a PSI or running PSI software. Column key:
- **Kind**: in-house is Mitsubishi itself; ICOT is an ICOT member or a project site, usually with a lent or project
  machine; external is neither; not stated means the source does not say.
- **MELCOM?** records whether the source itself says MELCOM.

| Organisation | Application | Year | Kind | MELCOM? | Source and how read | Lead |
|---|---|---|---|---|---|---|
| Mitsubishi Electric (power, steel, train diagnosis, space operations, OA estimating) | knowledge-processing prototypes | 1986 | in-house | per article: see right | Giho 8609, contents page and abstract page p3 (READ, page images). The issue is the special issue 知識情報処理特集. Machine per article: <br>- MELCOM PSI, ESP and Ext Kernel articles: MELCOM PSI (abstracts). <br>- Power: no machine in the abstract. <br>- Steel: Prolog in online control, with no machine in the abstract (the body's text layer names M60/MX; OCR). <br>- Train fault diagnosis: prototyped on the 《MULTI 16》 PC (abstract), not a PSI. <br>- Space: 「推論マシンとミニコンピュータを接続したシステム」 (abstract); the body names MELCOM PSI and a MELCOM 70 MX (OCR). <br>- OA estimating: MELCOM PSI (abstract p4, OCR) | C |
| Mitsubishi Electric 情報電子研究所 | MELTRAN-J/E machine translation, SAGE, SIGMA, intelligent spreadsheet, tourist-guide hypermedia | 1988-92 | in-house | 8805 says MELCOM PSI II; the others are IPSJ record titles only | IPSJ API (affiliation field); Giho 8805 (text layer) | C |
| 三菱電機東部コンピュータシステム (MTC) | SIMPOS Librarian customisation; EXTKERNEL; Kappa-P | 1986-92 | in-house subsidiary | EXTKERNEL(2) "On MELCOM PSI" | IPSJ 118681, 114361 and 122535, affiliation fields. 118681 was READ in an earlier search | **A** (the same as the ask list's MTC lead: it wrote SIMPOS parts; that it held SIMPOS sources is INFERENCE) |
| 東京理科大学 理工学部 (one group: knowledge acquisition, qualitative reasoning, CS-Prolog, robots) | QR/ESP medical diagnosis; model-based diagnosis; ATMS in KL1; multi-robot planning in KL1 | 1988-1995 in the IPSJ papers; a PSI at an affiliated institute in 1986 | external (university). Where the 1995 machines stood, and who owned them, is not stated | not stated | IPSJ 115718 p1 (READ): 「シミュレータは本研究所PSIマシン上で稼働するQR/ESPを用いる」. IPSJ 119331 p1 (READ): KL1 system 「PSI-II上で稼働している」. IPSJ 127397 p2 (READ, text and Fig. 2): 「動作の計画, 制御には2台のPSIマシンが用いられる」, the PSIs labelled **`mzpsi003`** and **`mzpsi004`**, each connected to a manipulator by RS232C and to UNIX hosts by Ethernet, published 1995-03-15. IPSJ 115609 and 116297: PSI上のESP (OCR). Earlier: JSSST 5(1) 1988, a PSI in 1986 (`search_machines_2026-11-24b.md` F2) | **A** |
| 大阪大学 産業科学研究所 (with 関西大学 工学部) | WINCS, a window-class synthesiser on ESP | 1988-91 | external (university) | not stated in the abstract | IPSJ 115459 abstract (READ, metadata): 「WINCSはPSI上で稼動する…ESP」; IPSJ 116328; JSSST 8(1) 1991 (held) | B |
| 電子技術総合研究所 (ETL) | RLS learning system, later ported to CESP | 1988-92 | external (national lab) | yes: "MELCOM PSI-II/SIMPOS" | IPSJ 122601 (READ in `web_search_2026-11-24.md`); IPSJ 115707 and 117193 (affiliation field) | B |
| 東京工業大学 工学部 | LangLAB natural-language environment ported from C-Prolog to PSI; later Multi-PSI GLR parsing | 1986, 1990-91 | external (university) | not stated | IPSJ 114514 (OCR: 「LangLABシステムの…PSIへの移植」); IPSJ 49509 and 119340 (Multi-PSI, affiliation field) | B |
| 東京大学 工学部 | TypeMaster type system on ESP; SIMPOS naming | 1987-88 | external (university) | not stated | IPSJ 115299 (OCR: "SIMPOSLibrary"), IPSJ 51390 (held) | C |
| 富士通 / 富士通SSL | SAM computer algebra on PSI-II | 1989 | ICOT member | not stated | IPSJ 117096 abstract (READ, metadata): 「逐次型推論機械PSI IIで動作する数式処理システム」 | C |
| 松下電器 情報通信東京研究所; 東芝 (システム・ソフトウェア技術研究所, 府中工場); 富士通; NEC | KL1 applications on Multi-PSI | 1990-92 | ICOT member | no (ICOT's Multi-PSI) | IPSJ 119280 p1 (READ): 「並列マシン（マルチPSI）上の並列論理型言語KL1」; 120073 and 24599 (abstracts) | C |
| 日本デイブレイク, アーティフィッシャル・インテリジェンス (with JIPDEC) | PSI/SIMPOS TCP/IP TELNET and FTP | 1988 | ICOT contractors | not stated | IPSJ 115246 and 115248 abstracts | C |

Also found:
- A cited manual title: 「MELCOM-PSI Extended Self-Contained Prolog説明書」 (三菱電機, 1986). It is a CiNii
  Research citation record only (NAID 10006399477, crid 1570854174510701952), with no holding library. The crid page
  is now behind a script gate (HTTP 202), so the citing article was not seen. Rating C, but the title goes in the ask
  list.
- The CiNii Research OpenSearch queries `MELCOM PSI` (20 items), `PSI上` (60), `PSI-II` (37) and `ESP言語` (8) added
  no organisation beyond the table.

## 3. Library catalogues (task 3)

| Catalogue | Queries | Result |
|---|---|---|
| CiNii Books OpenSearch (JSON) | MELCOM PSI; PSI/UX; ESP言語; 逐次型推論マシン; SIMPOS; Extended Self-Contained Prolog; 推論マシン 説明書; MELCOM; ESP 説明書; PIMOS; マルチPSI; KL1 説明書; AIワークステーション 三菱; EXTKERNEL; PSI 三菱電機; 新世代コンピュータ技術開発機構 説明書 | **READ.** The only PSI manuals are the five 1985 ICOT manuals already recorded: SIMPOS使用説明書 BN13167194, SIMPOS操作説明書 BN13167514, SIMPOS 1.5版 BN13167467, KL0組込述語説明書 BN13167310 and CSP操作説明書 BN13167682. Each has an owner count of 1. That the owner is the JAIST library comes from the earlier log (`psi_acquisition.md` §9); the holdings were not re-fetched. MELCOM PSI, PSI/UX, ESP言語, EXTKERNEL, マルチPSI and PIMOS manuals: 0. `MELCOM` returns only the UK Middle East Libraries Committee |
| NDL Search OpenSearch | SIMPOS (87 results); MELCOM PSI (24) | **READ.** Every PSI item is an article (IPSJ, Giho) or one of the five ICOT manuals. Those manuals appear as `R100000136` records, which are CiNii's aggregated records, not NDL holdings. No `R100000002` (NDL-held) record of any PSI, SIMPOS or ESP manual was seen. NDL holds the Giho issues and two books worth a look: 『新しいOS』 (共立出版, 1989, R100000002-I000002001102) and 『オブジェクト指向: 解説とWOOC'85からの論文』 (共立出版, 1985). Their contents were not checked (C) |
| NDL Search, other queries | PSI/UX; ESP言語; 逐次型推論マシン; Extended Self-Contained Prolog; 推論マシン 説明書; PSI 三菱電機 | first attempt rate-limited (HTTP 429); retried in §3a |

### 3a. NDL retry

The queries were retried with 25-40 s spacing.

| Query | Total | Result |
|---|---|---|
| ESP言語 | 8 | articles only |
| 逐次型推論マシン | 54 | 44 articles. The rest are the two ICOT manuals (CiNii `R100000136` records), the IPSJ magazine, JSSST proceedings, *エレクトロニクス* 1985-02 and *日本の科学と技術* 1985-03 (both already logged as NDL-only digitised), Nakashima's 1991 thesis (held), *Bit* 1984-03, and **通産省公報 1984-01-18** (digitised, `R100000002-I000000015354-d9658527`). The last was not opened. INFERENCE: it is a program-registration notice like the SIMPOS 2.0/4.0/6.0 ones in `psi_acquisition.md` §14 |
| Extended Self-Contained Prolog | 9 | articles only, including the 1983 ESP paper. No manual |
| 推論マシン 説明書 | 2 | the two ICOT 1985 manuals (CiNii records) |
| PSI 三菱電機 | 19 | Giho issues and articles, the Giho article 「(財)新世代コンピュータ技術開発機構向けマルチPSIシステム」, and *機械振興* 1986-06 (digitised, `R100000002-I000000004577-d3272771`, located only). No manual |
| PSI/UX | — | HTTP 429 on all three tries: **not searched** |

**Verdict.** No library catalogue searched holds a MELCOM PSI, PSI-II, PSI/UX or ESP product manual, or any media.
The only PSI manuals in any library are the five 1985 ICOT manuals, each with one holder, which the earlier search
identified as JAIST.

## 4. Secondhand records (task 4)

| Place | Result |
|---|---|
| Yahoo!オークション closed listings (a new 120-day window, about 2026-08-15 to 2026-12-13) | **READ.** For `MELCOM PSI`, `SIMPOS`, `推論マシン` and `ICOT 第五世代`, the page shows its own no-hit marker (「一致する商品はありません」). As a positive control, `MELCOM` returns listings, and the titles seen are unrelated (they include "MELCOM エンブレム貼り 1987年製" and "MELCOM 動作 マイク内蔵…"). The script's title extractor failed on this page layout, so the control was read by grepping the page. C |
| aucfan | still 「緊急メンテナンス」 (HTTP 503), as on 2026-11-24. Not searched |
| Mercari | not searched directly (a script application). Web searches found no listing |
| Web searches (ヤフオク/メルカリ/オークファン with PSI 三菱 AIワークステーション) | no listing; only product pages |

## 5. Personal sites and social media (task 5)

This part is thin: five targeted web searches and one site read. The searches were
- 「PSI 推論マシン 実機 保存 三菱 MELCOM」;
- 「ESP言語 PSI SIMPOS 思い出」;
- 「SIMPOS 第五世代 PSI ブログ 実機」;
- 「PSI-II / PSI/UX 廃棄・保管・残っている」;
- 「ESP SIMPOS 研究室 卒業研究」.

None found a page claiming a surviving PSI, disk or tape.

The site read was `https://www.ritsumei.ac.jp/~takayama/FUN/icotJ-1.html`, `icotJ-2.html` and `icotJ-3.html`, a
former ICOT member's humorous "Who's who in ICOT" pages in EUC-JP. **READ**: anecdotes only, nothing on machines or
media. Rating C.

The earlier searches of note, Qiita, Zenn, Hatena, X and 5ch are in `search_machines_2026-11-24b.md`.

## 6. Museums (task 6)

| Place | Result | Lead |
|---|---|---|
| IPSJ 分散コンピュータ博物館 list (`museum.ipsj.or.jp/satellite/index.html`) | **READ.** The list has 13 entries (14 if マイコン博物館 and 夢の図書館 are counted separately), certified (2008-2022), all read in the earlier search. Only JAIST lists PSI | — |
| IPSJ magazine 52(6), 2011, the 平成22年度 certification report (`museum.ipsj.or.jp/guide/pdf/magazine/IPSJ-MGN520616.pdf`) | **READ** (text layer): the JAIST 記号処理計算機コレクション is 「LISP マシン ELIS など記号処理計算機約 20 台のコレクション．一部の機器については動態展示も試みられている」. The PSI's model and media are not stated | **A** (JAIST, as before; this adds the size of the collection) |
| IPSJ 情報処理技術遺産, machine and maker indexes (`heritage/sakuin-kiki.html`, `sakuin-sezosha.html`) | **READ.** No PSI, PIM, ICOT or inference machine. The only Mitsubishi entries are MELCOM 1101 and MELCOM81. This closes survey §4.1's "IPSJ heritage certification of PSI or PIM: undetermined" as **not certified**. The year pages 2019 and 2023-2025 return almost empty shells (script-rendered), so certifications made after the indexes were last updated were not seen | C |
| 国立科学博物館 | `sts.kahaku.go.jp/sts/`, `/research/shiryo/`, `/material/` and two system-report PDFs found by search (`/diversity/document/system/pdf/003.pdf`, `006.pdf`) all return the same 404 page. No search endpoint was found. The IPSJ statement that PIM/m and PIM/p are in its store stands (survey §5.2 row 4). Unreachable, so no negative is claimed | A (unchanged) |
| Computer History Museum catalogue (JSON POST to `collections/catalog/search-catalog/`, field `keyword`) | **READ.** A nonsense control returns 0. `ICOT` gives 53, archive folders and one oral-history record. The first 20 include corporate files whose descriptions mention ICOT (READ only for 102736860, which names "ICOT Corp.", an unrelated US company), e.g. 102748596 "Technical reports 383-410", 102737094 "Artificial Intelligence". `Fifth Generation` returns paper only (102719259, 102659252, 102659253, 102725921). `SIMPOS` (5) and `PIMOS` (1) return folders whose titles and descriptions do not contain the word: unexplained fuzzy hits, not PSI items. `Mitsubishi PSI` and `inference machine` return unrelated objects. `KL1` and `Personal Sequential Inference` were not run. No PSI, PIM or media object | C |

## 7. Leads, in order of survival evidence

1. **JAIST** (A, unchanged). Hardware is known to be preserved: about 20 symbolic-processing machines, including a
   PSI, and the five 1985 manuals.
2. **国立科学博物館** (A, unchanged). PIM/m and PIM/p are preserved, possibly with the front-end PSI's disk.
3. **東京理科大学** (A, strengthened; already "who to ask" #4 in `psi_acquisition.md` §15). Two named PSIs,
   `mzpsi003` and `mzpsi004`, were in use for KL1 robot planning in March 1995 (IPSJ 127397). That is the latest
   dated PSI use at a university found. Earlier papers of the same 理工学部 group use a PSI-II (1990) and a PSI at
   「本研究所」 (1988).
   - INFERENCE: the numbering implies at least four machines.
   - INFERENCE: the site had its own SIMPOS disks.
   - The papers do not say where the machines stood or who owned them.
   - No evidence of survival. The university's IPSJ satellite museum (なるほど科学体験館) has no PSI, per the earlier
     search.
4. **三菱電機東部コンピュータシステム (MTC) successors** (A, unchanged). They wrote SIMPOS parts (the Librarian
   customisation), EXTKERNEL and Kappa-P. That they kept sources is INFERENCE.
5. **ETL / AIST** (B): a MELCOM PSI-II with SIMPOS, about 1988-92; RLS ESP source, later ported to CESP.
6. **大阪大学 産業科学研究所** (B): WINCS on PSI, 1988-91.
7. **東京工業大学** (B): PSI in 1986, and Multi-PSI access in 1990-91.
8. **ICOT's DEC 2060 trees** (B): the SIMPOS cross-development system of 1983-84, if any DEC-20 backup survives
   (TR-086, TM-143).

## 7a. Not searched (no negative claimed)

- J-STAGE full text for 「MELCOM PSI」. J-STAGE was covered only through CiNii Research, here and on 2026-11-24.
- Mercari's own search: a script application. aucfan: HTTP 503.
- NDL Search `PSI/UX`: HTTP 429 on all retries.
- CHM: the queries `KL1` and `Personal Sequential Inference`.
- 国立科学博物館's database: every `sts.kahaku.go.jp` path tried returned the same 404 page, including two PDFs a
  search engine lists. No search endpoint was found.
- *機械振興* 1986-06 and 通産省公報 1984-01-18: NDL digitised, located only.

## 8. Files

The new on-disk downloads are gitignored; they have rows in `nonlocal/lit/SOURCES.tsv` and `SHA256SUMS` and an
addendum in `nonlocal/LIT_MANIFEST.md`. They are six IPSJ national-convention PDFs: 115609, 115718, 116297, 119280,
119331 and 127397, saved as `nonlocal/lit/ipsj/<id>_KJ*.pdf`. IPSJ publishes them free of charge but states no
redistribution terms, so only the manifest is committed.

Two more were downloaded again, though already in the manifest: 114514 and 115299.

The files are in this worktree only and must be copied to the main checkout's `docs/nonlocal/lit/ipsj/`.
