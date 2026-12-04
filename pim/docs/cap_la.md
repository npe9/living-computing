# CAP-LA: ICOT's proof checker for linear algebra (not held)

Status 2026-12-04: **no source, binary or listing is held or published.**
The owner asked whether CAP-LA runs; it cannot, because its program was
never released. This note records the search so it is not repeated.

## What it was
- A computer-aided proof system for linear algebra on the PSI under SIMPOS,
  written in ESP: first version completed March 1986, about 4,000 lines,
  four programmers for six months (TR-224 pp. 3-4).
- Modules: System Controller, Proof Editor with a Browser, Proof Checker
  with a Term Rewriter, Knowledge Base Manager. Proofs in PDL (natural
  deduction, NK); over 90% of S. Furuya's "Matrices and Determinants"
  written in PDL (TR-224). Sibling plans: CAP-QJ, CAP-SDG.
- Demonstrated at FGCS'88 (`docs/nonlocal/lit/fgcs/1988/FGCS88jp-demo/`,
  demo 5A); a first target of Kappa (`docs/icot_databases.md`).
- Developed under contract by Mitsubishi Research Institute (T. Tamai,
  "CAP プロジェクトとその後", IPSJ 67th convention,
  https://www.ipsj.or.jp/10jigyo/taikai/67kai/67program/html/event/ts07.pdf).

## Where it was searched (none holds the program)
- Held: every tarball in `docs/nonlocal/ifs` (the IFS catalogue has no CAP
  entry), `icot-other`, `tm`, `tr`, `lit`.
- Web (2026-12-04): AITEC ICOT archive (https://www.uedalab.jp/AITEC_ICOT_ARCHIVES/ICOT/)
  `ifs/` and `Museum/SOFTWARE/` (GIP, KAPPA, LEGAL, MGTP, QUIXOTE only);
  GitHub; Software Heritage; English and Japanese web search. Not crawled:
  the archive's `pub/` and most of `Museum/`.

## Documents about it (archive `Museum/TRTM/`, scanned PDFs, no code)
- TR-224 "An Approach to Proof Checker", Hirose, Yokota, Sakai (1986/87);
  also Springer LNCS, https://link.springer.com/chapter/10.1007/BFb0016237.
- TM-175 "CAPプロジェクト(1)-(6)" (1986.06). TM-246 "証明とコンピュータ"
  (1987.01, §5-6). TR-355 "Toward Mechanization of Mathematics", Sakai
  (1988.03, §2.2-2.5).

## What we can run instead
EUODHILOS (IFS No. 28, `solver-prover/simpos/euod.tar.Z`), ICOT's held
SIMPOS proof-support system, is on the visible-apps list (owner
2026-12-04). It is NOT-RUN: its census lists 33 SIMPOS classes missing.
