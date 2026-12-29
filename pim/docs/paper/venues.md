# Candidate venues for the recreation paper (2026-12-29)

Checked 2026-12-29 with generic web searches (no project details in any
query). **VERIFIED** means the deadline was read on the venue's own page
that day. Rows marked *delegated* were read on the official page by a
helper search agent and not re-read. **UNVERIFIED** means no call was
found, and the date is an estimate from the edition named. Re-check
every date before you rely on it.

The draft is `recreation.tex`: acmart `sigconf`, 8 pages
including references. The framings below refer to it.

## Recommendation

**First target: ACM REP 2027, experience-report category. Full paper
due 2027-02-24 (abstract 2027-02-17).**
- The draft is already in acmart sigconf and close to REP's 10-page
  limit.
- REP's experience-report category is "practical experiences,
  approaches, or tools for reproducibility, with context, evidence, and
  lessons learned". That matches the method sections (labels, printed
  oracles, injections, gap register) and the Lessons section.
- REP requires artifact evaluation, which rewards the public repository.
- REP requires an AI-disclosure appendix. The paper's AI section already
  says how the agents were used, so the appendix comes almost free.
- Cost: review is double-blind. The repository is public and names the
  project, so the submission needs an anonymised artifact link (REP
  suggests anonymous.4open.science), and the paper must refer to the
  repository in the third person.

**Split into three papers, each with distinct content:**
1. **Method and system** (this draft): ACM REP 2027, due 2027-02-24.
   The fallback is the <Programming> journal (due 2027-06-01, up to 22
   pages; it suits a longer version with the systems in full).
2. **What the reconstruction says about the historical record**: the
   misprints, the source contradictions, the stale negatives, and what
   running the artefact settles or refutes about FGCS narratives. Primary
   target: IEEE Annals of the History of Computing, regular submissions
   (rolling). Opportunistic: the Annals "Reflections" special issue
   (abstract 2027-02-01, UNVERIFIED; its scope statement was not read,
   so check the fit first). A Japanese version could go to JSSST
   Computer Software as a software paper.
3. **Hardware: a Bluespec PU that executes the held PIM/m microcode.**
   Target FPL 2027 (deadline about March 2027, UNVERIFIED) or FCCM 2028.
   This paper is stronger after the board run (H4/H7, last by the
   owner's order). It must state plainly that the PU runs at 175 ns per
   microinstruction on the ECP5, against 65 ns printed, and has not run
   on a board.

## Ranked table

| # | Venue | Fit | Format / limit | Next deadline | Source | Status | Framing |
|---|---|---|---|---|---|---|---|
| 1 | **ACM REP 2027** (Jul 12–15, 2027; Univ. of Utah per the helper search, not on the CFP page) | High: experience reports; artifact evaluation required | 10 pp. full / 4 pp. short ("SHORT:"), excluding refs and appendices; double-blind; AI-disclosure appendix required if AI was used in the research | Abstract **2027-02-17**, paper **2027-02-24**; notification 2027-04-20 | https://acm-rep.github.io/2027/cfp | VERIFIED | Method + evaluation; artifact = the repository (anonymised) |
| 2 | **<Programming> journal** (feeds <Programming> 2027, Kyoto, Mar 15–19, 2027, and 2028) | High: Art/Engineering papers; Kyoto fits the subject | ≤22 pp. main text in journal style, unlimited refs and appendices; plain-language abstract required; two review rounds; AI use must be disclosed (tools, tasks, where), AI is not an author | **2027-02-01** (Issue 2), then **2027-06-01**, 2027-10-01 | https://programming-journal.org/timeline/ ; https://programming-journal.org/purpose/ai.html ; limits: https://2027.programming-conference.org/track/programming-2027-papers | Deadlines and AI policy VERIFIED; page limit *delegated* | Long version: systems in full, the oracle ladder, lessons. Feb 1 is tight; Jun 1 is realistic |
| 3 | **IEEE Annals of the History of Computing**, "Reflections on computing history" special issue (50th anniversary, Jan–Mar 2028) | High for the history paper | Essay; abstract 200–500 words, then full manuscript | Abstract **2027-02-01**, manuscript 2027-06-01. A second call, "New Perspectives" (2,000–4,000 words): abstract 2027-08-01 | https://www.computer.org/digital-library/magazines/an/cfp-reflections-computing-history (HTTP 403 to automated fetch); SIGCIS list post: https://lists.sigcis.org/archives/list/members@lists.sigcis.org/thread/VHDUIY52UWH2NVMPTRSYPWHGW55XZ37I/ | UNVERIFIED (search snippets and the list post) | What running a lost artefact does to its history: findings, sources, labels |
| 4 | IEEE Annals, regular submissions | High | Feature article; length not confirmed (about 8–10k words from memory, UNVERIFIED) | Rolling | https://history.computer.org/annals/ | UNVERIFIED | Same as #3, longer |
| 5 | **iPRES 2027** (Québec City, Oct 4–8, 2027) | Good: emulation as preservation; a workshop or session on lost-software reconstruction is possible | Long/short papers, posters, workshops (2026 format) | About early–mid March 2027 (2026: Mar 9, extended to Mar 16) | https://connect.archivists.org/discussion/ipres-2027 | UNVERIFIED (no call yet) | Preservation method: labels, gap register, manifests for non-redistributable sources |
| 6 | **JSSST コンピュータソフトウェア** (Computer Software) | Good: ICOT's home community; ソフトウェア論文 (software paper) category | Regular paper, no page limit; letter ≤6 pp.; Japanese or English; the submitter normally must be a JSSST member | Rolling | https://www.jssst.or.jp/files/user/edit/ronbun-toko-kitei-20220317.pdf | *delegated* | Software paper on the recreated environment, or the history paper in Japanese |
| 7 | IPSJ 論文誌プログラミング (Transactions on Programming), via the PRO sessions | Medium–good | A paper goes with a PRO session presentation | 162nd session Jan 19–21 (year not stated); the paper is due about 3 weeks after the presentation application (2025 pattern) | https://sigpro.ipsj.or.jp/ | UNVERIFIED | PIMOS on multi-core; KL1 semantics recovered from held code |
| 8 | ICLP 2027 / TPLP | Medium: KL1, PIMOS, ESP; the logic programming community remembers FGCS | TPLP format, about 14 pp. (2026); TPLP moves to ACM on 2027-01-01; regular TPLP submissions are rolling | About late Jan–Feb 2027 (2026: Jan 31) | https://e3.eurekalert.org/multimedia/1136610 (TPLP move) | UNVERIFIED | Running unchanged PIMOS and KL1 applications 35 years on; the multi-core emulator |
| 9 | FCCM 2027 (Provo, May 9–12) | Weak unless a hardware-only cut; no history track | 8 pp. long / 4 pp. short, IEEE format, double-blind | Abstract **2027-01-10**, paper **2027-01-17** | https://www.fccm.org/call-for-papers-2027/ | *delegated* | Hardware paper #3. Too soon: not on a board |
| 10 | FPL 2027 | Medium for paper #3 | 8+refs long / 4+1 short (2025–26) | About March 2027 | (no call found) | UNVERIFIED | Hardware paper #3 |
| 11 | ACM/SIGDA FPGA | Medium for paper #3 | | FPGA 2027 deadline passed (2026-10-08); FPGA 2028 likely about Oct 2027 | https://www.isfpga.org/ | UNVERIFIED for 2028 | Hardware paper #3, after the board run |
| 12 | SPLASH Onward! Essays 2027 (Prague, Oct 10–15) | Medium: an essay on AI agents reconstructing lost systems | No limit at submission, ≤14 pp. final (2026 rules), ACM sigplan format | About mid-May 2027 (2026: May 15) | https://2026.splashcon.org/track/splash-2026-onward--essays | UNVERIFIED | Essay: what it means to "run" a lost system that agents rebuilt; the risks and guards |
| 13 | ACM JOCCH (Journal on Computing and Cultural Heritage) | Good: emulation as cultural heritage | Length limit not found | Rolling | (not checked) | UNVERIFIED | Preservation framing, longer |
| 14 | SHOT 2027 (Ottawa, about Oct 14–17) and its SIGCIS workshop | Medium: history of technology; SIGCIS takes software demos | Abstracts / demos | SHOT: spring 2027 (call to follow); SIGCIS 2026 was Feb 16, 2026 | https://www.historyoftechnology.org/annual-meeting/ | UNVERIFIED | A demo of the recreated environment, with the history framing |
| 15 | HaPoC 9 (History and Philosophy of Computing) | Medium | | Biennial; HaPoC 8 was Dec 2025, so the next is probably 2027 | (no call found) | UNVERIFIED | History/epistemology of reconstruction labels |
| 16 | ACM HOPL | Weak: irregular (1978, 1993, 2007, 2020), and FGCS is not one language | | None announced | https://conf.researchr.org/series/hopl (not fetched) | UNVERIFIED | A KL1/ESP history paper, if HOPL V is announced |
| 17 | VEE / emulation workshops | VEE appears lapsed after 2022; EaaSI/DPC have no 2027 call found | | | https://conf.researchr.org/series/vee | UNVERIFIED | A workshop at iPRES 2027 instead (#5) |
| 18 | An FGCS 45th-anniversary (2027) or ICOT-retrospective event | Would be ideal | | **None found** | | | Proposal: a session at ICLP 2027 or the JSSST annual meeting, or a "45 years of FGCS" special issue pitched to TPLP or Computer Software (owner decision; agents contact no one) |
| 19 | Computer History Museum | No paper route found (CORE takes no outside submissions) | | | | UNVERIFIED | A demo, an oral history, or a blog collaboration: owner contact only |
| 20 | DH2027 (Galway) | Closed: deadline 2026-11-20 | | | https://adho.org/ (CFP post 2026-10-07) | *delegated* | |

## Notes that apply to every venue

- **AI disclosure.** <Programming> requires full disclosure (the tools,
  the tasks, where) and only humans can be authors. REP requires an AI
  Disclosure Appendix when AI was used in the research. Expect similar
  rules elsewhere. The paper's §"AI-assisted reconstruction" is the basis
  for the disclosure. Name the models and tools there before you submit.
- **Double-blind venues** (REP, FCCM). The public repository names the
  project. Use an anonymised mirror for the artifact link, and do not
  link the repository in the review version.
- **Third-party material.** Do not reproduce ICOT figures or text. Cite
  them. Our own screenshots (`docs/simpos/screens/`) may be used.
- **Owner decisions.** Choosing the venue, the author list and any
  contact with an editor or event organiser are owner actions.
