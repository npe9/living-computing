# Source-type search: patents, foreign evaluators, NDL, J-STAGE, code in the wild (2026-12-14)

Owner's goal, 2026-12-14: search the source TYPES not yet explored for papers, contemporary
writing and code on PSI / SIMPOS / ESP / PIM/m / PIMOS / KL1. Read-only web; nobody was
contacted. All accesses were made on 2026-12-14.

Not repeated here (read first, to avoid duplicates): `named_not_held.md`,
`acquisition_research_2026-12-13.md` (incl. §7a), `pu_acquisition_targets.md`,
`simpos/subsystems/web_search*_2026-11-24.md`, `simpos/subsystems/search_machines_2026-11-24b.md`,
`literature_gaps.md`, `icot_software_survey.md`. File-system-only leads are left to
`simpos/subsystems/file_system.md` and only listed.

Labels, as in `acquisition_research_2026-12-13.md`:
- **READ**: the sentence or figure a row rests on was read on the page image.
- **TEXT**: read in the PDF's text layer (OCR of uneven quality for 1980s scans), not on the image.
- **META**: a catalogue or API record only; the document itself was not opened.
- **INFERENCE**: this note's own reading.

"Held" was checked by content: titles, authors, DOIs, NDL ids and file paths were looked up in
every `pim/docs/**/*.md`, in `nonlocal/*.md` and in `nonlocal/lit/SOURCES.tsv` (one
concatenated corpus, searched with Python, not grep), and the J-STAGE paths in
`nonlocal/lit/journals/jstage/` were listed.

## 1. Patents (task 1; gap row MC-ACQ-8)

**Result: searching FAILED for access (503/403), so no negative is claimed.** Seven candidate
bodies were later fetched in part (below); none bears on `ref/pu/STATE.md`'s open undecoded
fields or on the window hardware.

| Source | What was run | Result |
|---|---|---|
| Google Patents `xhr/query` | 7 queries, 12 s apart: `unification` + assignee Mitsubishi Electric, priority 1983-1995 (569 hits); `tag` + `logic programming` + Mitsubishi (263); `inference machine` + Mitsubishi (531); inventor *Yoshinao Masuda* + Mitsubishi (3); `"logic programming"` + Mitsubishi (6); `Prolog` + `tag` + Oki (2); assignee `新世代コンピュータ` (0); inventor `"Shunichi Uchida"` (12, all unrelated: romanised-name matching fails) | first 50 rows of each read (META, titles only). Then **HTTP 503 on every request** (pages and queries), from 08:31; a retry probe every 5 minutes was refused until 09:21, then got through at 09:26 (below). WebFetch from another address got 503 too. |
| J-PlatPat | the site answers (HTTP 200) but is a script application | **not searched** (no browser: the Chrome extension was not connected) |
| Espacenet (`worldwide.espacenet.com`, biblio page and its `3.2/rest-services/search`) | | **HTTP 403**, not searched |
| EPO publication server (`data.epo.org`) | EP0552816A2 fetched (PDF, 4 pp.) | it is Hitachi's divisional of **EP0207519**, the family `pu_acquisition_targets.md` already dismisses (US 4,896,258); not a find |
| FreePatentsOnline, Justia | | HTTP 403 |
| Web search (3 queries, Japanese and English) | | no Mitsubishi or Oki PSI patent surfaced |

Candidates. A slow retry (one probe every 5 minutes) got through at 09:26, after ten more 503s,
and fetched the abstract and the first ~4 KB of the machine-translated description of seven of
them (TEXT, Google's OCR of the gazette; the rest of each body was not read). JPH02213242A was not
fetched. **None names the PSI, SIMPOS, ESP, KL0/KL1 or PIM**; only one names ICOT:

| Number | Priority | Assignee | Inventor | Title | What the abstract and description opening say |
|---|---|---|---|---|---|
| JPS6370332A | 1986-09-12 | Mitsubishi Electric | Yoshinao Masuda (益田 嘉直) | Data processor | m x n inference units (IUs) with broadcast structure-memory units (SMUs), each with a cache; parallel Prolog. A parallel-machine study, not the PSI |
| JPH01166223A | 1987-12-23 | Mitsubishi Electric | Masuda | Information processing system | unify non-structure arguments first, defer structure arguments in the structure memory; Prolog. Not shown to be the PSI-II firmware |
| JPH02213242A | 1989-02-13 | Mitsubishi Electric | Masuda | Clock phase adjusting method | not fetched (META) |
| JPS6426937A | 1987-07-23 | Mitsubishi Electric (the other assignee names and dates on the scraped page come from its citation lists, not this filing) | 小林 健三, 佐々木 道雄 | Execution system for logical language | a predicate-form fact database shared by two Prolog systems on two processors; no PSI |
| JPS6142035A | 1984-08-03 | Hitachi | 廣瀬 健二 et al. | Logical type information processor | x4 word addressing for tagged words. Its background cites an ICOT machine in a "Logic Programming '8? Conference" record, item 7.2: a 32-bit data part with an 8-bit tag. The OCR reads '85 and 1985, which cannot precede a 1984-08 priority, and is garbled elsewhere (32 renders as 52), so the year is OCR-doubtful. INFERENCE: this is the PSI-I hardware paper of the Logic Programming Conference '84, which the Hitachi US 4,896,258 also cites (`pu_acquisition_targets.md`). Prior art only; nothing new on the PSI word |
| JPS60107137A | 1983-11-15 | NEC | 中崎 良成 | Data processor with tag | a tag-decode instruction branching through a table indexed by the tag; no PSI |
| JPS62151939A | 1985-12-25 | Agency of Industrial Science and Technology (工業技術院) | 米山 貢, 杉江 衛, 菅谷 正弘, 森 利明, 岩崎 正明, 坂部 俊文 | Parallel processing device for unification | tag-only comparison detects unify failure early; the inventors are Hitachi-side names (INFERENCE), filed by the agency, not ICOT |
| JPH0449440A | 1990-06-19 | Oki Electric | 新谷 義弘 | Garbage collection method | a mark bit on moved data; Lisp/Prolog symbol processors; no PSI |

So the patent route decided nothing for the open PSI or PIM/m fields. The Mitsubishi Masuda
family is the only lead worth a full-body read (from J-PlatPat, with a browser).

Next time: query by kanji inventor names (中島克人, 中島浩, and Masuda, Hosono and Mitsui in kanji once known) and by the IPC
classes of the candidates above, from a browser for J-PlatPat; read the candidates' bodies
before citing any.

## 2. Foreign evaluators and visitors (task 2)

A research agent ran this part. The cited sources are kept on disk (not in git) under
`nonlocal/lit/web/archive.org/` (the five archive.org OCR texts) and
`nonlocal/lit/web/web.archive.org/` (seven ATIP pages, the JTEC ch. 5 §3 page), with rows in
`lit/SOURCES.tsv`, `lit/SHA256SUMS` and `LIT_MANIFEST.md`. The seven patent pages of §1 are
not kept (the session log only). Its finds were checked here by content on the downloaded
OCR text (`ADA242203`, `ADA202943`, NIH FY1992: the quoted sentences were found) and against
the corpus (`ADA242203`, `ADA202943`, Dally, Goguen, Mellor-Crummey, JTEC "Knowledge-Based
Systems in Japan", `fgcs.93`, `j-pp.94b`: 0 hits; NIH's PSI pair and the five Discmaster ATIP
reports were already logged). **No source states SIMPOS or PIMOS screens, windows or
commands**: they give configuration, performance, counts and demonstrations.

| Source | Access and terms | Held? | What it states (TEXT unless marked) |
|---|---|---|---|
| ONR Far East Scientific Information Bulletin 14(4), 1989, five visitors' reports on FGCS'88 (archive.org `DTIC_ADA242203`) | free PDF; "Approved for public release; distribution unlimited"; US government work | **no** | Dally (MIT): Multi-PSI V2 "consists of 64 PSI-IIs connected by a two-dimensional grid network with 5-MB/s channels. Wormhole routing is employed"; PSI-II about 300 KLIPS. Goguen: "an array of 64 PSI machines … running the PIMOS operating system". Mellor-Crummey (Rochester): "The PIMOS implementation … on the Multi-PSI currently relies on a front end processor to provide all I/O"; an ICOT researcher "had no idea how much of the memory was actually in use on a PSI at runtime"; Multi-PSI-v2's firmware KL1-B interpreter, "100K LIPS per processing element", "about 160 instructions". Touati: "Three hundred PSI workstations are now in operation". |
| ONRFE Sci. Info. Bul. 13(3), 1988, H. Yoshihara (`DTIC_ADA202943`), p56 | as above | **no** | a PSI configuration table (OCR garbled: 16 M 40-bit words, 17-inch bit-map display and mouse, two 38 MB disks, Ethernet, 200 ns, 30K LIPS) and "Currently there are 60 operational PSI machines serving as work stations for the researchers to develop and improve the KL0 language" |
| JTEC panel, *Knowledge-Based Systems in Japan* (Feigenbaum, Friedland, Shrobe et al., May 1993), Wayback copy of `wtec.org/loyola/kb/`, ch. 5 §3 (ICOT visit, March 1992) | "Copyright 1993 by Loyola College in Maryland": disk only | **no** | PSI-1 "about 35K LIPS"; "Several hundred PSI machines were built … also sold commercially"; Chikayama "told us" the PSIs were "inherently non-commercial"; tables 5.1/5.2 of PIM/m and Multi-PSI parameters (PIM/m 256 PEs, 65 ns, 0.8 µm; Multi-PSI 64 PEs, 200 ns, 2.0 µm; channel 10 MB/s, which disagrees with Dally's 5 MB/s); 20 FGCS'92 applications by name; RCAST had "an ICOT PSI machine, although the latter seemed not to be in use" |
| Kahaner, ATIP reports via Wayback (`cs.arizona.edu/japan/atip/public/`): `90/fgcs` (1990-09-11), `92/fgcs.toc`, `92/oki-ps`, `93/fgcs.93` (from Furukawa in JCQ), `94/j-pp.94a/b/c` (Johnston, Imai, Kahaner, 1994-10-21) | ATIP: free summaries, no reuse statement: disk only (scratch) | **no** (the five Discmaster reports `icot-sci`, `icot.692`, `icot.94`, `icot.94a`, `icot.kl1` were already read, `search_files_2026-11-24b.md`) | `j-pp.94b`, from Mitsubishi's data: PSI-I 1982, PSI-II 1986, PSI-III 1990, "almost 300" PSI-IIs built; PIM/m 615 KLIPS (already PRINTED in `M92`), PU 40-bit word, 5-stage pipeline, 384K transistors, CU 610K, NU 5x5 crossbar, wormhole, "9-bit packet byte channel". `fgcs.93`: CPU boards: more than ten (PSI-I), three (PSI-II), one (PIM); 80 MB took 16 boards on PSI-I, four on PSI-II. `90/fgcs` is probably the "Kahaner ICOT summary (Usenet, 1990)" that `pu_acquisition_targets.md` lists as not held (INFERENCE) |
| Argonne Computing Newsletter 21(2), Feb. 1990 (archive.org) | terms not checked | **no** | the Multi-PSI shown at Argonne 11-13 Oct 1989, "first time … outside Japan", "16 parallel processors" |
| NIH DCRT Annual Report FY1992 (archive.org, marked not in copyright) | public | the NIH PSI pair is logged; this detail is **new** | "ICOT installed in the DCRT one of the PSI-III logic programming computers in October 1991. The PSI-III computer runs a conventional Open Software Foundation (OSF) operating environment" (INFERENCE: the PSI/UX UNIX side); judged "too immature" |
| JPRS-JST-89-053-L (translation of Nikkei AI, 1989) | US government translation | no | PDSS = a KL1 emulator plus "MicroPIMOS" under UNIX; ICOTEXT and DUALS shown on PSI |
| Not found or failed | | | Shapiro's 1983 CACM trip report (cacm.acm.org HTTP 403); the JTEC *Advanced Computing in Japan* (1990, PB-93-101459: OSTI metadata only); NSF Tokyo memoranda, Lusk/Overbeek, ECRC, Edinburgh, SRI, MCC: nothing; comp.research.japan on archive.org holds only 2009-2012 posts; ATIP 1995-96 files unindexed (30 of 417 titles scanned); wtec.org redirects to an unrelated domain (Wayback used); NTRS 19940031537 timed out |

## 3. NDL Digital Collections (dl.ndl.go.jp) and NDL Search (task 3)

### 3.1 What could and could not be run

| Route | Result |
|---|---|
| **NDL Digital Collections full-text search** (the body-text search the brief asks for) | **FAILED, not searched.** The site is a script application. Its search call is a JSON POST to `https://dl.ndl.go.jp/api/item/search` (found in the page's own script, `assets/router-*.js`, with the defaults `pageNum 0, pageSize 20, sortKey SCORE, fullText true`); every scripted POST, with or without the site's session cookies, returned HTTP 400 「システムエラーが発生しました。」, and a GET returned 405. No browser was available (the Chrome extension was not connected). No negative is claimed for full text. Retry from a browser. |
| NDL Digital Collections item API (`/api/item/search/info:ndljp/pid/<pid>`) | works; used to read each digitised item's title, author, year and **access level** (`permission.rule`). Calibrated on two known public items (pid 1088085, 2537374): `internet` = public on the internet. The other values seen: `ooc` (絶版等資料: 図書館送信 / 個人送信, i.e. registered users, INFERENCE from the NDL's service names), `ndl_only` (`type: inlibrary`, inside the NDL only). |
| NDL Search OpenSearch (`ndlsearch.ndl.go.jp/api/opensearch`, the catalogue, not the full text) | run with 35 s spacing; HTTP 429 five times, each retried after 60 s. Queries: `PIMOS` (73), `並列推論マシン` (171), `マルチPSI` (33), `KL1` (485, first 200 read), `PSI/UX` (3, **closes §7a's "not searched"**), `推論マシン PSI` (69), `ICOT` (601, first 200 read), `PIM/m` (26), `title=SEMACS`, `title=PSI-2を開発中`. Rows are issue-level for magazines (an issue, not an article or page). |

### 3.2 Finds (NDL Search records; none is internet-public)

Held-checked by title and NDL id against the corpus. Already-known items are not repeated
(the PIM theses by Nakajima K., Shimada, Hirata and Naganuma are in the 2026-11-24 search;
only their pid and access level are new here).

| Item | NDL id / pid | Access | Held? | Why it matters |
|---|---|---|---|---|
| 中島克人, 「並列論理型言語処理系の構成方式に関する研究」, 京都大学 博士(工学) 乙第9263号, 1996 | R100000002-I000000297500, pid 3112308 | `ooc` | not held (known lead) | Nakajima K. designed PIM/m's KL1 implementation (`pu_acquisition_targets.md`). Not in KURENAI: the repository's API (`/server/api/discover/search/objects`) for 中島克人 and the title returned no such record. |
| 島田健太郎, 「並列推論マシン用推論プロセッサの研究」, 東京大学 博士(工学), 1993 | pid 3095488 | `ooc` | not held (known lead) | PIE64's inference processor (Univ. of Tokyo), not the PSI line (`literature_gaps.md`) |
| 平田圭二, "A structure memory for parallel inference machines", 東京大学 工学博士 | pid 13037322 | `ooc` | not held (known lead) | |
| 長沼次郎, 「論理型言語向き超OR並列推論マシンの構成法に関する研究」, 京都大学, 1995 | pid 3107656 | `ooc` | not held (known lead) | NTT, not ICOT |
| ICOT-JIPDEC AIセンター編 『AI白書』 1989, 1991, 1992, 1993, 1994 | pid 13405008, 13404885, 13404973, 13404886, 13404974 | `ooc` | **not held** (only Waseda's holding was noted) | yearbooks of AI in Japan by ICOT's own AI centre; likely list PSI / PSI-II / PSI/UX installations and SIMPOS releases (INFERENCE, not opened) |
| 『知識情報処理ハンドブック』 (福村晃夫編, 1988) | pid 13409854 | `ooc` | not held | |
| 『LPC'88チュートリアル』 1988 | R100000002-I000001953825 | (not checked) | not held | Logic Programming Conference tutorial volume |
| 稲葉則夫, 「ICOT,推論マシンPSIの後継機PSI-2を開発中--小型で推論速度3倍に」 | R000000004-I3100264 (article index) | magazine, issue not identified | not held | a trade-press report of PSI-II during development (INFERENCE: 日経エレクトロニクス, c. 1986) |
| *Bit* 1993-07 (PIMOS hit) | pid 3299629 | `ndl_only` | not held | |
| *エレクトロニクス* 1989-01, 1989-04, 1992-12 (並列推論マシン hits) | pid 3281192, 3281195, 3281240 | `ndl_only` | not held | |
| *東芝レビュー* 1992-07 (並列推論マシン; PIM/k, INFERENCE) | pid 3254211 | `ooc` | not held | |
| *コンピュートピア* 1989-08, 1991-09 (ICOT hits) | pid 3250146, 3250171 | `ooc` | not held | |
| *機械振興* 1986-05, 1987-01, 1988-12 (ICOT hits; 1986-06 is in §7a) | pid 3272770, 3272778, 3272801 (3272771) | `ooc` | not held | |
| *科学朝日* 1984-06 (ICOT) | pid 2335294 | `ndl_only` | not held | |
| *Motor Fan* 1992-10 (a PIMOS hit) | pid 2304095 | `ndl_only` | not held | probably a feature on FGCS'92 (INFERENCE) |
| *通産省公報* 1984-01-18 (§7a) | pid 9658527 | `ndl_only` | not held | access level now known |
| IPSJ national-convention items 「PIMOSのトレーサ」「PIMOSの評価」「PIMOSの設計方針」 | R100000136-… | IPSJ DL | **catalogued already** in `literature_gaps.md` (PIMOS table) | |

## 4. J-STAGE full text (task 4)

### 4.1 Queries

The J-STAGE search API (`api.jstage.jst.go.jp/searchapi/do?service=3`, parameter `text`)
searches the full text, not only titles: it returned papers whose titles do not contain the
word and whose bodies do (checked on the downloaded PDFs below). At most 100 rows per call.

| Query | Total | Rows read |
|---|---|---|
| `SIMPOS` | 24 | all |
| `PIMOS` | 20 | all |
| `逐次型推論マシン` | 17 | all |
| `マルチPSI` | 13 | all |
| `ESP Prolog` | 52 | all |
| `MELCOM PSI` (**closes §7a's J-STAGE item**) | 72 | all |
| `EXTKERNEL` | 3 | all |
| `"PSI上"` | 43 | all |
| `"Multi-PSI"` | 15 | all |
| `KLIC` | 74 | all |
| `"ESP言語"` | 6 | all |
| `"PSI-II"`, 1985-1997 | 53 | all |
| `ICOT`, 1982-1997 | 433 | first 300 |
| `第五世代コンピュータ`, 1982-1997 | 158 | all (2 pages); unbounded 312, first 100 |
| `PIM/m` (3583), `Multi-PSI` unquoted (9372), `PSI-II` unquoted (81306), `KL1` (5.3 M) | | first 100 each: tokenised noise |
| issue listings: 人工知能学会誌 2(4) (AIマシン特集), 4(3) (第五世代コンピュータ特集), 7(6) | 31, 31, 39 | all |
| `cdjournal=jssst` with KL1 / PSI / ESP / PIMOS / ICOT / GHC | 668 / 36 / 10 / 0 / 9 / 11 | the API returned only 2000 and later for this journal, although J-STAGE serves earlier *コンピュータソフトウェア* PDFs (two are held, `jstage-jssst_5_1_62`, `jstage-wincs_wincs_8_1_54`): **coverage gap, not a negative** |

### 4.2 Finds: PSI / SIMPOS outside ICOT, with machines, screens and configuration

Downloaded 15 PDFs (free to read; J-STAGE terms grant no redistribution, so gitignored, with
`SOURCES.tsv` and `SHA256SUMS` rows) to `nonlocal/lit/journals/jstage/<journal>/<vol>/<no>/<id>/_pdf.pdf`.

| Paper | What it shows | How read | Held before? |
|---|---|---|---|
| 中村孝太郎 (日本たばこ産業 生産技術研究所), 小林重信 (東工大), 「並列対話方式に基づく故障診断システム」, 人工知能学会誌 4(1):52-61, Jan. 1989, doi 10.11517/jjsai.4.1_52 | A diagnosis system for a cigarette-making machine, written in ESP on SIMPOS on a PSI. **Fig. 7**, the hardware: AI Workstation PSI, **Memory 30MB**, Multi-Window System, mouse, a graphic display system attached. **Fig. 9**, a full screen: overlapping windows, a TOP MENU with inverse-video items, "GOAL SCOPE", "STRATEGY MANIPULATOR", "NETWORK SCOPE" windows, a pop-up "ANS OF t18 YES / NO / ABORT" menu, stippled background. Text p58: 「ユーザへの表示はすべてESPのマルチウィンドウシステムを用いている」; source about 150 KB reasoning, 100 KB man-machine interface, 400 KB in all. **Reference (7): 「MELCOM-PSI Extended Self-Contained Prolog説明書 三菱電機」**: the citing article that `acquisition_research_2026-12-13.md` §2 could not see. | READ (pp. 57-59, page images) | no |
| 羽藤堅治 et al. (愛媛大学 農学部), 「植物工場用LANの構築とその特性について」, 生物環境調節 30(2):81-, 1992, doi 10.2525/ecb1963.30.81 | **Fig. 2**: Ethernet LAN of an NEC PC-9801 (terminal), a **MITSUBISHI PSI II** (the "AI computer") and a Mitsubishi ME550F UNIX workstation. Text p82: 「三菱電機 PSI II を使用した. OSには「SIMPOS」を使用している. 「SIMPOS」は,「UNIX 4.3BSD」の機能をサポートしている」. FTP transfer speeds between PSI II and the workstation measured in four client/server arrangements (abstract). | READ (p82 image) | no |
| 羽藤堅治 et al., 「事実データベースを用いた推論に基づくトマト栽培支援システム」, 生物環境調節 30(4):185-191, 1992, doi 10.2525/ecb1963.30.185 | Same site: 「三菱電機製 MELCOM PSI II を使用した. 言語は人工知能用言語 Extended Self-Contained Prolog (ESP) を…エキスパート開発支援ツールとして EXTKERNEL を使用し, OS は…SIMPOS II を使用した」 | TEXT (two-column OCR, words interleaved) | no |
| Fukuda, Morita, Yamauchi, Nagasawa, Tsuji (Osaka Univ., 長崎県工業技術センター, 九工大, 三菱電機 情報電子研究所), "Expert System for Determining Welding Condition for a Pressure Vessel", ISIJ International 30(2):150-154, 1990, doi 10.2355/isijinternational.30.150 | "developed on EXTkernel II … using the programing language ESP … running on MELCOM PSI machine with **SIMPOS II**"; input through "the input window on the screen". A MITI-funded Nagasaki Prefecture project. | READ (p151 image) | no |
| 溝口研究室 (東京理科大学 理工学部), 研究室紹介, 人工知能学会誌 4(4):464-465, 1989, doi 10.11517/jjsai.4.4_464 | **"Mizo Lab. Network"** figure: three **PSI II** named *Earth* (60MB), *Saturn* (40MB) and *Neptune* (60MB), on Ethernet with an ELIS (64MB), OMRON SX-9000s, SUNs, Apollo DOMAINs and Macs. Languages: Quintus Prolog, ESP, GHC, C. | READ (p464 image) | no |
| 溝口文雄, 「定性推論のためのモデル化支援システム」, 人工知能学会誌 4(5):547-554, 1989, doi 10.11517/jjsai.4.5_547 | Q-MODELER: 「グラフィックにはGKSを用いており, PSI上ではSIMPOS上のESPを用いている」; **Fig. 13** 「PSIによる実行例」 (a screen of Q-MODELER/ESP, with the structure-input menu on the right, p553-554) | TEXT; p554 READ (the description of Fig. 13) | no |
| 溝口文雄, 「ユーザインタフェースの設計へのアプローチ」, 人工知能学会誌 2(2):150-, 1987, doi 10.11517/jjsai.2.2_150 | The glaucoma diagnosis system 姿/PSI (TUS 溝口研究室, 1986), in ESP on SIMPOS. **図5 and 図6 are hard copies of the PSI's display** (p156: 「この出力はPSIマシンのディスプレイ部のハードコピーであるので, 実際の出力にほぼ近いイメージ」): a kanji title band 「緑内障診断システム (C) 東京理科大学 理工学部 溝口研究室 (1986)」, a 診断メニュー window (終了 / 継続 / 要約 / 診断結果 / 推論モニタ / …), overlapping 診療録, CF値 (bar chart), CF値分布 and 仮説分類 (tree) windows. The interface took about three months in ESP. | READ (p156 image) | no (`jstage-jssst_5_1_62_mizoguchi_esp.pdf`, held, is a different paper) |
| 山本正隆, 「沖電気工業(株)研究開発本部総合システム研究所」, 人工知能学会誌 3(1):112, 1988, doi 10.11517/jjsai.3.1_112 | 「人工知能関連の開発成果としては推論マシン **OKITAC-PSI** や Lisp マシン ELIS…」; 「Lisp系言語をELIS, ESPをOKITAC-PSIの基本言語として」; machines: DEC20, VAX11, OKITAC-PSI, ELIS, if1000. **An Oki-branded PSI**, a name not in any held document. | READ (page image) | no |
| 太細孝, 「三菱電機(株)情報電子研究所AI関連研究部門」, 人工知能学会誌 2(4):525, 1987, doi 10.11517/jjsai.2.4_525 | MELCOM-PSI productised by Mitsubishi; ESP and EXTKERNEL on the PSI; a PSI-based Japanese-English MT system; Kappa/Sigma prototypes; the spreadsheet AI tool Acekit | READ | no |
| 古川康一, 「ICOT」 (研究所紹介), 人工知能学会誌 3(3):379, 1988 | ICOT labs and machines in 1988 | TEXT | no |
| 東条敏, 「第5世代コンピュータ国際会議(FGCS'88)見聞記」, 人工知能学会誌 4(3):358, 1989 | written by a former SIMPOS developer who demonstrated SIMPOS at FGCS'84; impressions of the PIMOS and Multi-PSI demonstrations | TEXT | no |
| 新田克己, 「第5世代コンピュータ国際会議1992報告」, 人工知能学会誌 7(6):1109, 1992 | the FGCS'92 PIM demonstrations; about 70 free software packages shown | TEXT | no |
| 横井俊夫, 「第5世代コンピューター研究・開発の現状と展開」, テレビジョン学会誌 38(11):985-, 1984 | the SIMPOS plan of 1984: version 0.5 in October, version 1 at the end of the year; a figure of SIMPOS's structure (図3) | TEXT | no |
| 横井俊夫, 「ソフトウェアの生産技術におけるAI応用」, 日本機械学会誌 89(815), 1986 | PSI / SIMPOS / ESP as the example of an AI programming environment | TEXT (poor OCR) | no |
| Oota and Saitou, "Reconstruction of Maximum Likelihood Phylogenetic Trees in Parallel Environment Using Logic Programming", Genome Informatics 8:326, 1997 | KL1 on **KLIC 2.002** on a Cray CS-6400 (shared memory) with patches from the KLIC group | TEXT | no |

Other J-STAGE papers that name PSI or Multi-PSI as their platform, listed, not downloaded:
Genome Informatics 1(1990) I1c (内田), B-1 (新田), A-4 (石川 et al.), 2(1991) 70 (Multi-PSI
motif extraction), 112, 120; 人工知能学会誌 5.4_492 (Mitsubishi CAD/CAT), 6.2_247 and
6.4_532 (Ohta, Inoue), 6.5_725 (滝, 寺崎), 7.1_105, 7.4_576 (日本たばこ, cigarette-machine CBR),
7.5_810, 7.5_862, 11.1_60 (Nagai, Terasaki, PSI-II); 生物環境調節's FDB papers; SICE 学会誌
24.704 (尾内). The held J-STAGE PDFs (jjsai 2.4_441, 2.4_450, 4.3_265, 8.2_159; SICE 25.355)
were found again by these queries, which confirms the API reaches them.

## 5. Code in the wild (task 5)

A research agent ran this part. Checked here: the GitHub `SOURCES/` listing below was re-read
through the API (names and sizes match); `klic-3.003.tgz` was listed (`tar -tzf`, 549
members) and its `COPYRIGHT` read; no held tree has any KLIC 3.003 or later (checked here by file name; held per the agent's list of 59,531 held names: 1.000,
1.100, 1.210, 1.410 in `cmu/`, 1.500, 2.000-2.002, 3.001 in `ifs/`, 3.002 in `icot-other/`).

**Headline: everything ICOT or AITEC that the Wayback Machine captured is already held. No
third-party ESP, SIMPOS or PSI code exists on GitHub, GitLab or Software Heritage.** What is
not held is post-ICOT KLIC and Waseda KL1 tools.

| Source | Queries | Result |
|---|---|---|
| GitHub (`gh search repos` / `gh search code`, authenticated) | repos: klic, KL1, "kl1 compiler", pimos, simpos, multi-psi, icot, guarded horn, fghc, fifth generation, flat GHC, PDSS; code: extensions kl1 / esp / ghc / fghc, `klic.h`, `kl1cmp`, PIMOS ICOT, SIMPOS, Multi-PSI, PDSS, vpim (quoted phrases return 0 under `gh` and look broken) | **ESP: zero third-party hits** (the only ESP code is this project's own). **GunterMueller/KLIC** (no licence file; Ueda's and JIPDEC's COPYRIGHT inside) `SOURCES/`: klic-3.005-extio-shared.tar.gz (1,062,916 B), klic-3.01.tgz (3,297,560), klic-3.011.tgz (3,288,831), klic-3.013.tgz (26,433,009), klic-3.014.tgz (26,403,272), klint-v22.tgz (44,805), ghcsystem-swi.tgz (195,188): **not held**. CesarBallardini/kl1c: Debian's `klic_3.003-gm1.orig.tar.gz` and `-4.1.diff.gz` (not held). keyasuda/klic-docker (3.013). Small: CesarBallardini/python-kl1 (2026, MIT, a new interpreter), suharahiromichi/kl1, RosettaCode .kl1. ashok-khanna/cmu-ai-repository = the held `cmu/` |
| GitLab (API project search, 12 terms) | | only FLENG (gitlab.com/ovf/fleng and forks): a modern FGHC/Strand/KL1 compiler, not ICOT code |
| Codeberg | 12 terms | **FAILED**: search refused ("high influx of requests") |
| Software Heritage (`origin/search`, 17 terms) | | URL-substring matches only: GunterMueller/KLIC (last visit 2021-01-18), Launchpad ubuntu/intrepid klic, this project's own repository. HTTP 429 three times, retried |
| Wayback CDX, `ftp.icot.or.jp` | | 1,180 captures, all HTTP Museum/FTS pages; no `ftp://` file or `/ifs` file was ever captured |
| Wayback CDX, `www.icot.or.jp/*` (20,000-row cap hit; completed with an archive-extension query, 538 rows, and prefix queries `/ifs`, `/pub`, `/klic`, `/IFS`, `/Free-Software`, `/ICOT`) | | 10 KL1-contest tarballs of 1997-07-05: **held** (two re-downloaded, SHA-256 equal to `icot-other/pub/contest/1996/SRC/…`); 525 `cgi-bin/downloadgif.sh` TR/TM page scans (literature); 199 AITEC/IFS pages, 19 basenames not held: Japanese catalogue pages (`list/catalogue-rest-{E,J}.html`, `ifs-J*.html`, `H7-8-IFS-Houkoku.html`, `IFS-column-J.html`) |
| Wayback CDX, `klic.org` | | `files/v2.0/klic-2.002.tgz` (2003-08-29): held, SHA-256 equal. **`files/v3.0/klic-3.003.tgz` (capture 20031006015341): not held; downloaded** (below). Also `contrib/tutorial/kl1-intro.ppt` (2005-02-08) |
| Wayback CDX, Waseda (Ueda lab; the live host fails DNS) | | not held: `~ueda/software/klic-3.014.tgz` (captures 20231231193908 and 20251006000048, record sizes differ by about 150 KB: possibly two builds), `klint-v22.tgz`; `~takagi/kl1/klic-3.003/` (about 89 dated snapshots 2001-11 to 2002-03, the socket / shared-library extension); `~ajiro/ftp/kima-2.000`…`2.200` (7 versions; Kima, JSSST 18:122); `~satoshi/klijava/` KLIJava and jkrbs (1999); `~kaneki/` klic-mode 1.21, 2.0, 4.1; `~ryo/dklic/` (DKLIC). The mirror's `AITEC_ICOT_ARCHIVES` (pimos, pimosobj, pimosman, cui.tgz): held |
| Usenet: archive.org giganews mboxes, comp.lang.prolog (52,467 messages) and comp.parallel | grep for ICOT, IFS, KLIC, PIMOS, SIMPOS, ESP | IFS Newsletter No. 2 (1992-08-12: 43 first-release packages with sizes, PIMOS 7.7 MB), Chikayama 1992-12-28 (`README`, `INFO.tar.Z`), Newsletter No. 8 (1994-07-07, `klic-1.410.tgz`, held): **no file named that is not held**. fj.* on archive.org starts in 2003 (0 hits); 1990s fj.* would need Google Groups (not fetched) |
| CDX failures | | `ftp.aitec.or.jp/*` 504; `aitec.or.jp` domain 503 twice ("Temporarily Offline"); `www.aitec.or.jp/*` 0 rows; `waseda.ac.jp` domain 504 (narrowed host succeeded) |

**Downloaded, disk-only for now:** `nonlocal/lit/web/web.archive.org/www.klic.org/files/v3.0/klic-3.003.tgz` (1,044,732 B, SHA-256
`e9afe94c…d616eaeb`, from `https://web.archive.org/web/20031006015341id_/http://www.klic.org/files/v3.0/klic-3.003.tgz`).
Its `COPYRIGHT` is the "TERMS AND CONDITIONS FOR USE OF ICOT FREE SOFTWARE" (free use,
modification, copying and distribution; Section 3 NO WARRANTY kept), the same terms as the
committed `icot-other/pub/klic/v3.0/klic-3.002.tgz`, so it may be committed. It is not, yet:
a committed archive under `docs/nonlocal/` must be claimed by a row or an EXCLUDE in
`tools/run_everything.py` (`--check` fails "unclaimed archive" otherwise), a code change outside
this docs-only search. Rows in `lit/SOURCES.tsv`, `lit/SHA256SUMS` and `LIT_MANIFEST.md`. Not
built or run.

## 6. What each new find could decide (ranked)

Open fields and gap rows are cited as in `ref/pu/STATE.md` and `gaps.md`. "Decides" means
what the find can settle or constrain; none of these settles a microcode field.

| Rank | Find | What it could decide | Row it bears on |
|---|---|---|---|
| 1 | 中村, 小林 (日本たばこ), 人工知能学会誌 4(1), 1989: Fig. 9 full SIMPOS application screen, Fig. 7 PSI with 30 MB | a contemporary third-party SIMPOS screen: window decoration, inverse-video menu items, a pop-up confirm menu (YES / NO / ABORT), stippled background, fonts; a check on our window-system renderings. Also the citing article of the MELCOM-PSI ESP manual | SIMPOS window-system stand-ins (`gaps.md` "SIMPOS stand-ins"); the ask list's ESP manual title |
| 2 | 溝口, 人工知能学会誌 2(2), 1987: 図5 / 図6, hard copies of a PSI display (1986) with kanji menus and windows | the same, for SIMPOS of 1986, with kanji text in menus and window titles: glyph shapes and window layout to compare with ours | SIMPOS stand-ins; `psi/fonts` (kanji rendering, the "no boxes" rule) |
| 3 | Ehime 生物環境調節 30(2), 1992: a PSI II with SIMPOS on Ethernet beside UNIX, FTP measured | that SIMPOS's TCP/IP FTP served outside sites in 1992, with measured rates; a reference for our network stand-in's behaviour | SIMPOS network (TCP/IP) stand-in |
| 4 | **OKITAC-PSI** (Oki lab profile, 人工知能学会誌 3(1), 1988) | that Oki had its own branded PSI: a second commercial line, and so a second place (Oki) where PSI media, manuals or microcode might survive | `psi_acquisition.md` who-to-ask; MC-ACQ-5/7 (Oki shared the microprogram work) |
| 5 | KLIC 3.003 (klic.org, on disk, free to commit) and KLIC 3.005-3.014 (GunterMueller/KLIC, Waseda) | KLIC's later runtime and library, to compare with our KLIC-based runs; 3.003 is the last ICOT/JIPDEC release | KLIC oracle (`docs/oracle_suite.md`); multicore side quest |
| 6 | ONRFE 14(4), 1989 (Dally, Goguen, Mellor-Crummey, Touati) | public-domain outside measurements of Multi-PSI V2 (64 PEs, 5 MB/s channels, wormhole routing, 100K LIPS per PE, ~160 KL1-B instructions, all I/O through the FEP); fixes the "front end does all I/O" model for the Multi-PSI PIMOS | `multi_pe.md` (network); `fep_services.md` |
| 7 | "SIMPOS II" / "EXTkernel II" on MELCOM PSI (ISIJ 1990; Ehime 1992) | the commercial product names of 1989-92 (SIMPOS II with EXTKERNEL II): a product-release label our version list lacks | SIMPOS version list; ask list (manual titles) |
| 8 | TUS 溝口研究室 network, 1989: PSI II *Earth* 60 MB, *Saturn* 40 MB, *Neptune* 60 MB | three named PSI IIs and their memory sizes at TUS, earlier than the 1995 `mzpsi003/004`; strengthens the TUS lead; real memory sizes for a configurable model | `acquisition_research_2026-12-13.md` §7 lead 3 |
| 9 | `j-pp.94b` and `fgcs.93` (Kahaner ATIP) | board counts per machine (PSI-II CPU on three boards; 80 MB on four boards) and PIM/m PU / CU / NU figures from Mitsubishi's own data: cross-checks for the PIM/m hardware description (the NU "9-bit packet byte channel", 5x5 crossbar) | `pim_architecture.md`; `multi_pe.md` |
| 10 | 『AI白書』 1989-1994 (NDL, `ooc`) and the NIH FY1992 PSI-III note | installation counts and product listings for PSI / PSI-II / PSI-III; that NIH's PSI-III ran a UNIX (OSF) environment in 1991 | `acquisition_research_2026-12-13.md` §2 (installations) |

## 7. Not done, and what to retry

- **NDL Digital full text**: the scripted POST to `dl.ndl.go.jp/api/item/search` returned 400;
  retry from a browser. With it, search 「SIMPOS」「ESP言語」「PSI」 in *bit*, *情報処理*,
  *日経エレクトロニクス*, *日経コンピュータ*, *機械振興*.
- **Patents**: Google Patents HTTP 503 from 08:31 to 09:21 (seven bodies fetched at 09:26; full bodies and JPH02213242A not read); J-PlatPat needs a browser; Espacenet,
  FreePatentsOnline and Justia HTTP 403.
- Codeberg search (refused); Wayback CDX for `aitec.or.jp` (503) and `ftp.aitec.or.jp` (504);
  cacm.acm.org (403); NTRS 19940031537 (timeout); the J-STAGE API for *コンピュータソフトウェア*
  before 2000; ATIP 1995-96 (unindexed, 387 titles unscanned); 1990s fj.* (Google Groups).
- File-system-only leads, for `simpos/subsystems/file_system.md`: none found.
- `named_not_held.md` was **not** changed: its table is built from systems named in ICOT TR/TM
  titles (and feeds `gaps.py`), and none of the finds here is such a system.
