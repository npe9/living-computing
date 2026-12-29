# Paper: recreating the Fifth Generation environment

A draft research paper about the recreation in `pim/`, and a list of
venues to send it to.

| File | What it is |
|---|---|
| `recreation.tex` | The paper: ACM `acmart`, `sigconf,nonacm`. |
| `recreation.bib` | The bibliography. Each entry has a `verification` field: `verified` (checked by a web search on 2026-12-29), `repo` (details taken from the repository's source tables) or `memory` (not yet checked). BibTeX ignores this field. |
| `check_src.py` | Checks the `% src:` comments resolve. |
| `venues.md` | Ranked venues with deadlines and their sources, and a recommended first target. |
| `.gitignore` | Keeps the build products, `recreation.pdf` included, out of git. |

## Build

You need TeX Live with `acmart`, `pgfplots` and `tikz`. TeX Live 2024 was
used. Run from this directory:

    latexmk -pdf -interaction=nonstopmode recreation.tex

If latexmk keeps an old `.bbl`, run the steps by hand:

    pdflatex recreation && bibtex recreation && pdflatex recreation && pdflatex recreation

The figures include two of our own screenshots from
`../simpos/screens/` (`mendels_ok.png`, `cal_esp_14_fgcs88_count.png`).

## Status (2026-12-29)

- Draft 1: 8 pages, built with no LaTeX errors.
- Every figure in the paper is from master `11cbf1abc` (2026-12-29).
  Every number has a `% src: path:line` comment, with paths relative to
  `pim/`. `check_src.py` checks that every comment names an existing
  file and line range (from `pim/`: `python3 -I docs/paper/check_src.py .
  docs/paper/recreation.tex`; 137 cites, 0 bad on 2026-12-29). It does
  not check that the line holds the number: read the line for that. A comment that names a command (`git log`, `grep`)
  can be re-run to get the same figure. Re-run all of these after any
  pin moves.
- 8 `\todo{}` remain. They are the author block, affiliation, country, acknowledgements, the suite's size and
  time, agent-hours and tokens, and related-work references that still
  need verifying (the LISP machine emulators, FPGA recreations of
  historic processors). The repository holds no number for any of
  them.
- No ICOT figure or text is reproduced. ICOT documents are cited only.
- Not done yet:
  - expand to the target venue's length (ACM REP allows 10 pages);
  - write an AI-disclosure appendix (REP requires one);
  - anonymise the paper for double-blind review;
  - verify the `memory` bib entries.
