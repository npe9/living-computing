# OCR of the held PDFs: two independent readings

Owner request, 2026-12-07: "OCR the pdfs with no text layer using the same
techniques we did in the stretch".  This is the Stretch method
(`stretch/tools/README_vision.md`, `vision_ocr.swift`, `multi_read.py`,
`tess_cache.py`) applied to the 1,677 PDFs under `pim/docs/nonlocal/`:

- two INDEPENDENT engines read every page: macOS Vision
  (`vision_ocr.swift`, copied from Stretch, `usesLanguageCorrection` OFF)
  and tesseract 5.5 (LSTM, `jpn` + `eng` traineddata);
- each writes a TSV per page: `y x confidence text w h`, one row per text
  line, coordinates normalised to the page, y from the top;
- pages are rendered by `pdftoppm -gray` at a measured dpi (300, below);
- where the two engines disagree, a reader FLAGS it (`ocr_grep.py` marks
  the pages where both engines match).  Nothing here "fixes" a reading
  with a language model; a reading is what an engine saw.

## Files

| File | What it does |
|---|---|
| `vision_ocr.swift` | The Vision reader (Stretch's, adapted: ja-JP + en-US, several images per process, `--supported`). Compiled on demand into `<ocr>/bin/vision_ocr`. |
| `ocr_lib.py` | Rendering, both engines, the TSV format, normalisation (NFKC, whitespace removed) and the scoring helpers. |
| `ocr_batch.py` | The resumable batch: `run`, `status`, `queue`, `agree`, `manifest`. |
| `priority.txt` | The batch's order (tier 1: the PU, its arithmetic, floats; tier 2: TR/TMs cited by `docs/float.md`, `docs/pu_microcode_plan.md`, `docs/environment_audit.md`; then the rest). |
| `ocr_measure.py` | The accuracy measurement below, re-runnable. |
| `truth/tm0862_p3.txt` | Ground truth keyed by hand (ICOT TM, AIST terms as the PDF). |
| `test_ocr_lib.py` | Pure checks of the helpers (< 1 s), with 4 injections OBSERVED in its header. |
| `MANIFEST.tsv` | Generated: every PDF read, pages, ja/en page split, dpi, engines, sha256 of each engine's TSVs. |
| `../ocr_grep.py` | The search helper. |

## Where the text is, and why not in git

The repository is public and the PDFs are third-party; their OCR text is
derived content, so it is disk-only like the PDFs without redistribution
terms (`../../docs/nonlocal/lit/.gitignore`, `LIT_MANIFEST.md`).  It is
written to `pim/docs/nonlocal/ocr/` of the MAIN checkout (where the 257
disk-only PDFs are; an agent worktree has only the 1,420 tracked ones),
ignored twice: `pim/docs/nonlocal/.gitignore` (`/ocr/`) and a
`.gitignore` holding `*` that the tools put inside `ocr/`.  In git: these
tools, this README and `MANIFEST.tsv`.

    ocr/<pdf path without .pdf>/pNNNN.vis.tsv   Vision
    ocr/<pdf path without .pdf>/pNNNN.tes.tsv   tesseract
    ocr/<pdf path without .pdf>/meta.json       per-page language, dpi, versions
    ocr/PROGRESS.txt  ocr/batch.log  ocr/textlayer.tsv  ocr/bin/

## How to search

    python3 pim/tools/ocr_grep.py -i 'floating point'
    python3 pim/tools/ocr_grep.py '浮動小数点' --path giho
    python3 pim/tools/ocr_grep.py -i 'MC6888[12]' --engine vis

One line per matching OCR line: `pdf p.N [vis|tes] y=...  text`, with
`*` after the engine when BOTH engines match on that page.  Matching is
per line on NFKC text with spaces next to CJK removed; a phrase split
across lines is not found.  A one-engine match is a lead: look at the
page image before quoting it.  To read a whole page, `cut -f4` its TSV;
two-column pages interleave the columns in y order, so sort by x first
(column ~ x < 0.5) to read a column.

`ocr_grep.py` does not cover the 61 PDFs skipped for their text layer
(listed in `ocr/textlayer.tsv`, `chars > 200 x pages`); search those with
`pdftotext FILE - | grep`, remembering their layer is someone else's OCR.

## Ground truth and the measurement (2026-12-07)

**No text layer in `nonlocal/` is truth.**  The 61 PDFs with one were
checked with `pdffonts`/`pdfimages`: every one is a full-page scan under
another OCR (fonts `HiddenHorzOCR` or non-embedded MS-Mincho/Times over a
single image; Giho 1991-06 p. 81's layer reads `禽二)拙迦需蝉`).  So the
truth is:

- **EN**: TM-862 (`lit/trtm/tm0862.pdf`) PDF p. 3 (`truth/tm0862_p3.txt`,
  1,617 characters scored).  Keyed by hand from two 130 dpi crops of the
  page, with Vision's en-first reading on screen as the starting text
  and every difference settled on the image, so the truth may lean
  towards Vision where the print is ambiguous.  Full page, so recall is
  scored too (truth lines against the reading).  The text is TM-862's
  own, an ICOT TM from the AIST-hosted archive, whose PDF is committed
  (`docs/nonlocal/lit/.gitignore`: the AIST-hosted ICOT archive "permits
  free academic use unchanged"; source URL in `LIT_MANIFEST.md`, row ICOT
  TM-0862).  A hand-keyed page is not the unchanged document; if that
  matters, the file can be dropped and its sha256 kept here instead.
- **JA**: TM-1044 (`lit/trtm/tm1044.pdf`) PDF pp. 20-29 (chapter 2)
  against its own LaTeX source, `DOCUMENT/TM-1044.j/s2.tex` in the held
  `nonlocal/vpim.tar.Z` (HELD-SOURCE), macros stripped, about 6,100
  characters scored.  Numbers that LaTeX generates (section, figure and
  `\ref` numbers) are not in the source, so digits, `.`, `-`, `:` and
  parentheses are dropped from both sides.  The source may also differ in
  places from the printed edition, and its tables and pictures are macro
  code, so **JA figures are upper bounds on the error** (an error is
  counted wherever the source and the reading differ).

Score: each OCR line (NFKC, whitespace removed, >= 4 characters, running
head/foot excluded) is placed in the truth by 3-gram anchors and charged
its edit distance to the best-matching substring; CER = errors /
characters read.  `python3 pim/tools/ocr/ocr_measure.py` re-runs it
(about 15 minutes).

| Reader | EN 200 | EN 300 | EN 400 | JA 200 | JA 300 | JA 400 |
|---|---|---|---|---|---|---|
| Vision ja-JP,en-US | 98.02% | 97.96% | 97.39% | 91.57% | **91.87%** | 91.23% |
| Vision en-US,ja-JP | 99.07% | **99.13%** | 99.13% | 31.3% | 30.2% | 26.6% |
| tesseract jpn+eng psm 3 | 98.95% | **99.07%** | 98.82% | 83.03% | **82.99%** | 63.41% |
| tesseract jpn+eng psm 6 | 98.95% | 99.07% | 98.82% | 82.27% | 81.80% | 57.86% |
| tesseract eng psm 3 | 99.01% | 99.01% | 98.95% | 24.8% | 26.3% | 25.4% |
| tesseract jpn psm 6 | 93.74% | 92.43% | 78.85% | 84.98% | 83.97% | 70.31% |

(character accuracy = 1 - CER; EN recall CER is within 0.25 point of
precision CER in every row except tesseract jpn psm 6 at 400 dpi, 20.22%
against 21.15%.)

**Choices, from the table:**
- **300 dpi.** On Japanese it is best for Vision (91.87%) and level with
  200 for tesseract; at 400 tesseract's Japanese collapses (83% to 63%).
  On English, 200 and 300 are not separated (a character or two in
  1,617 on one clean page), and neither are Vision and tesseract: the
  English page does not rank the engines.
- **Vision's language order is chosen per page.** ja-first costs English
  1.2 points (98.0% against 99.1%: `Iogic`, `FIM/m`, `Generalion` on the
  truth page); en-first destroys Japanese (30%).  Vision reads each page
  ja-first; if under 5% of what it returns is CJK, the page is English and
  is re-read en-first.  The choice is in each PDF's `meta.json`.  The 5%
  threshold is a choice, NOT measured: a Japanese page is mostly CJK
  (the TM-1044 pages are far above it) and an English page has almost
  none; a mostly-English page with a little Japanese stays ja-first.
- **tesseract always `jpn+eng --psm 3`.** On English it is level with
  `eng` (99.07% / 99.01%), so it needs no language choice and stays independent
  of Vision.  psm 3 (automatic layout) is kept for two-column pages; psm 6
  gains nothing on these.

**Agreement between the engines** (lines paired by box; character
agreement = 1 - edit distance / characters):

| Set, 300 dpi | chars agree | lines identical | CER of identical lines |
|---|---|---|---|
| EN truth page | 98.9% | 61.0% of characters | 0.20% |
| JA truth pages | 78.7% | 3.3% of characters | 3.9% (truth-mismatch bound) |

As in Stretch, where the two engines read the same line it is far more
reliable than either alone (EN: 0.20% against 0.87% / 0.93%).  In
Japanese the engines rarely produce an identical line, so the useful
signal there is per character, not per line.

**What Vision gets wrong** (JA, worst lines): look-alike kanji and kana,
not invented words: `菜` for `素` (要素), `ブ` for `プ`, `ー` for `一`,
`ダ` for `タ`, `筒`/`笘` for `箇`.  tesseract's Japanese is noisier
(`ARCH.` for `本章では` with jpn+eng psm 3 on a heading-led page).  In
English the two fail differently: the TM-858 title reads `A 10-bit
Microprocessor` in Vision and `A 40-bit` in tesseract (the page says 40);
TM-1159 p. 2 `noating point` (Vision) against `floating point`
(tesseract).

## Scope and throughput

`ocr_batch.py queue` (2026-12-07): 1,677 PDFs, 20,589 pages.  61 PDFs
(5,737 pages) have a text layer of more than 200 characters a page and are
skipped (`ocr/textlayer.tsv`), except Giho 1991-06 pp. 80-93, the PSI/UX
article, read on purpose (`priority.txt`).  **Queued: 1,617 PDFs,
14,866 pages.**

Measured cost at 300 dpi: render 0.5 s, Vision about 0.35 s, tesseract
about 1-2 s a page (English faster), single-threaded
(`OMP_THREAD_LIMIT=1`).  Tier 1 (23 PDFs, 3 workers, load 15-26) ran at
about 2,000 pages an hour; TM-1044 alone (298 Japanese pages, one
worker) took 966 s, 3.2 s a page.  The full run at 4 workers measured
3,260 pages an hour over its first 0.1 h with the load at 38-43 (other
suites running); after the restart with the load guard at 32 it ran at
about 2,100 pages an hour.  ESTIMATE: 6 to 7 hours for the 14,866 pages
(12,700 left at 16:10 on 2026-12-07), longer while the load holds
workers back.

**Agreement over the bulk** (tier 1, 506 pages, `ocr_batch.py agree`):
English pages (141) agree on 94.6% of characters, 47.0% of them in
identical lines; Japanese pages (365) on 79.3%, 7.1% in identical lines.
Lower than on the truth pages because these include tables, figures,
two-column layouts and poorer scans; each disagreement is a place to
look at the image.

## Running it

    python3 pim/tools/ocr/ocr_batch.py run --jobs 4      # resumable; at most 4
    python3 pim/tools/ocr/ocr_batch.py status            # prints ocr/PROGRESS.txt
    python3 pim/tools/ocr/ocr_batch.py agree             # engine agreement so far
    python3 pim/tools/ocr/ocr_batch.py manifest          # regenerate MANIFEST.tsv

A page is done when both TSVs exist (each written to a temporary name and
renamed); a PDF is done when its `meta.json` exists, so a killed run
re-reads only the pages in flight.  A worker waits while the 1-minute load
average is over 32 (the machine's cap is about 40; the guard only stops
new work).  An engine that fails or times out writes nothing for the
page; the PDF is logged `FAILED` in `batch.log` and retried by the next
`run`.  An EMPTY TSV is a page the engine read and found no text on:
Vision returns nothing on some figure-only pages (TM-1264 PDF p. 5, a
plot, reproducibly) and on blank pages carrying only a page number
(TM-1044 PDF pp. 19, 35, 85), where tesseract still reads something.  The long run is started from a copy of these tools
in `ocr/bin/tools/` so it does not depend on an agent worktree.

## Status (2026-12-07)

Tier 1's 23 PDFs (with the forced Giho range, 506 pages) are read.  The
193 IPSJ papers (757 pages) were added to tier 1 after it ran and are
read first by the background run, which then does the rest:
`ocr/PROGRESS.txt` (pid, PDFs and pages done, rate, ETA), log
`ocr/batch.log`, stdout `ocr/run3.out`.  When it ends: `grep FAILED
ocr/batch.log`, `run` again for those, then `manifest` and commit.  When it finishes, run
`ocr_batch.py manifest` and commit `MANIFEST.tsv`.
