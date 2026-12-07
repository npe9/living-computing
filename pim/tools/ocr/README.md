# OCR of the held PDFs: three independent readings

Owner request, 2026-12-07: "OCR the pdfs with no text layer using the same
techniques we did in the stretch".  This is the Stretch method
(`stretch/tools/README_vision.md`, `vision_ocr.swift`, `multi_read.py`,
`tess_cache.py`) applied to the 1,677 PDFs under `pim/docs/nonlocal/`:

- INDEPENDENT engines read every page: macOS Vision (`vision_ocr.swift`,
  copied from Stretch, `usesLanguageCorrection` OFF), tesseract 5.5
  (LSTM, `jpn` + `eng` traineddata) and, since round 2, the National Diet
  Library's NDLOCR-Lite (a third engine, best on Japanese);
- each writes a TSV per page: `y x confidence text w h`, one row per text
  line, coordinates normalised to the page, y from the top;
- pages are rendered by `pdftoppm -gray` at a measured dpi (300, below);
- where the engines disagree, a reader FLAGS it (`ocr_grep.py` marks the
  pages where two engines match; `ocr_vote.py` marks each character as
  decided by two of three engines or disputed).  Nothing here "fixes" a
  reading with a language model; a reading is what an engine saw.

## Files

| File | What it does |
|---|---|
| `vision_ocr.swift` | The Vision reader (Stretch's, adapted: ja-JP + en-US, several images per process, `--supported`). Compiled on demand into `<ocr>/bin/vision_ocr`. |
| `ocr_lib.py` | Rendering, the engines (Vision, tesseract with optional model dir, preprocessing and column crops, NDLOCR-Lite), the TSV format, normalisation (NFKC, whitespace removed) and the scoring helpers. |
| `ndl_run.py` | Runs NDLOCR-Lite's own `ocr.py` unchanged, with its onnxruntime and thread pools capped (`NDL_THREADS`, default 2) for a shared machine. |
| `ocr_vote.py PDF PAGE` | Per-character 2-of-3 vote between the three readings of a page; disputed characters shown as `[a|b|c]`. |
| `ocr_measure2.py` | Round 2 measurement (tessdata_best, binarisation, deskew, cleanup, column crops, NDLOCR, the vote). `--quick` for the adopted readers only. |
| `ocr_batch.py` | The resumable batch: `run`, `status`, `queue`, `agree`, `manifest`. |
| `priority.txt` | The batch's order (tier 1: the PU, its arithmetic, floats; tier 2: TR/TMs cited by `docs/float.md`, `docs/pu_microcode_plan.md`, `docs/environment_audit.md`; then the rest). |
| `ocr_measure.py` | The accuracy measurement below, re-runnable. |
| `truth/tm0862_p3.txt` | Ground truth keyed by hand (ICOT TM, AIST terms as the PDF). |
| `test_ocr_lib.py` | Pure checks of the helpers and the vote (< 1 s), with the injections OBSERVED in its header. |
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
    ocr/<pdf path without .pdf>/pNNNN.ndl.tsv   NDLOCR-Lite (round 2)
    ocr/<pdf path without .pdf>/meta.json       per-page language, dpi, versions
    ocr/PROGRESS.txt  ocr/batch.log  ocr/textlayer.tsv  ocr/bin/
    ocr/tessdata_best/  ocr/ndlocr/   (round 2 downloads, below)

## How to search

    python3 pim/tools/ocr_grep.py -i 'floating point'
    python3 pim/tools/ocr_grep.py '浮動小数点' --path giho
    python3 pim/tools/ocr_grep.py -i 'MC6888[12]' --engine vis
    python3 pim/tools/ocr_grep.py '要素プロセッサ' --agreed
    python3 pim/tools/ocr/ocr_vote.py lit/trtm/tm1109.pdf 7

One line per matching OCR line: `pdf p.N [vis|tes|ndl] y=...  text`, with
`*` after the engine when at least two engines match on that page
(`--agreed` prints only those).  Matching is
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

## Round 2: improving the Japanese reading (2026-12-07)

Owner, 2026-12-07, in-session: "Do recommended" (the coordinator's list:
tessdata_best, column crops, image cleanup, NDLOCR as a third engine, a
2-of-3 vote).  Measured by `ocr_measure2.py` on the same truth pages, all
at 300 dpi; character accuracy (1 - CER), and wall seconds per page on
the shared machine (load 25-70, indicative only):

| Reader | EN | JA | s/page |
|---|---|---|---|
| Vision (adopted, unchanged) | 99.13% | 91.87% | 0.4-0.5 |
| tesseract jpn+eng, tessdata_fast (adopted, unchanged) | 99.07% | 82.99% | 2.0 |
| tesseract, **tessdata_best** | 98.89% | 83.02% | 8.3 |
| tessdata_best + Sauvola binarisation (`thresholding_method=2`) | 98.76% | 82.43% | 8.4 |
| tessdata_best + `magick -deskew 40%` | 99.01% | 84.55% | 9.3 |
| tessdata_best + deskew, despeckle, `-lat 25x25-8%` | 98.83% | 73.60% | 9.5 |
| tessdata_fast + deskew | 98.82% | 82.42% | 2.9 |
| tessdata_best, column crops (psm 4) | 98.89% | 82.68% | = best |
| **NDLOCR-Lite** (adopted, third engine) | 94.92% | **95.60%** | 3.6-5.2 |
| vote, pivot Vision (adopted for English pages) | **99.44%** (99.6% decided) | 93.87% | - |
| vote, pivot NDLOCR (adopted for Japanese pages) | 98.88% | 95.45% (**98.4% decided**) | - |

(The truth pages are one column, so column crops matter only on
two-column pages: on 11 of them (TM-858 pp. 1-2, TM-1159 pp. 2-4,
TM-1109 pp. 2-7; columns found on all 11) tesseract's character agreement
with NDLOCR went 89.5% -> 90.6% and with Vision 82.6% -> 82.4%: no
measurable gain.  NDLOCR and Vision agree on 90.2% of characters there.)

**Adopted:**
- **NDLOCR-Lite as the third reader** (`.ndl.tsv`): on Japanese it is the
  best engine by far (95.6% against Vision's 91.9% and tesseract's 83.0%;
  it reads `タイプ一覧` where Vision reads `タイブー覧`).  It is the
  weakest on English (94.9%: `P1M/m`, `Gencration`).  It reads somewhat
  fewer characters than Vision on the JA pages (5,793 against 6,091
  scored): JA is scored for precision only, so part of its lead may be
  text it skips.
- **The vote** (`ocr_vote.py`), pivot per page language: on English,
  Vision pivot, 99.44% (above any single engine), 99.6% of characters
  decided by two engines.  On Japanese, NDLOCR pivot, 95.45% (NDLOCR
  alone 95.60%: the vote does not raise Japanese accuracy, and why --
  e.g. Vision and tesseract outvoting a right NDLOCR glyph -- is not yet
  broken down), with 98.4% of
  characters decided and 1.6% marked disputed, which is what it is for.
- **tesseract stays on tessdata_fast, no preprocessing, no columns.**
  tessdata_best gains nothing on these pages and is 4x slower;
  best + deskew gains 1.6 points on JA (83.0 -> 84.6) at 4.5x the time,
  while the vote is carried by NDLOCR and Vision; Sauvola and the
  local-threshold cleanup make it worse; deskew with the fast models
  makes it worse.  Pages already read keep their tesseract and Vision
  TSVs; the batch adds NDLOCR to them (tier 1 first, in queue order).

**Bug found on the way:** with `--tessdata-dir`, tesseract cannot find
the `tsv` config file (it lives in the installed `tessdata/configs`) and
silently prints plain text, exit 0, which parsed as an EMPTY page.  The
reader now asks for TSV by variables (`-c tessedit_create_tsv=1`; output
byte-identical with the installed models, md5 checked) and refuses
output that is not TSV.  No batch page was affected (the batch never
used `--tessdata-dir`).

**Downloads (disk-only, under the main checkout's `pim/docs/nonlocal/ocr/`):**
- `tessdata_best/` from `https://raw.githubusercontent.com/tesseract-ocr/tessdata_best/main/`
  (Apache-2.0), fetched 2026-12-07; sha256:
  `jpn.traineddata` 36bdf9ac823f5911e624c30d0553e890b8abc7c31a65b3ef14da943658c40b79,
  `eng.traineddata` 8280aed0782fe27257a68ea10fe7ef324ca0f8d85bd2fd145d1c2b560bcb66ba,
  `jpn_vert.traineddata` 1258be6eb2a9851f18043234ad18cca13ed32690bfff62b335c898bbea371548,
  `osd.traineddata` 9cf5d576fcc47564f11265841e5ca839001e7e6f38ff7f7aacf46d15a96b00ff.
  Not used by the batch (above); kept for `ocr_measure2.py`.  The
  installed models (Homebrew tesseract-lang 4.1.0, `jpn` 2.4 MB) are
  untouched.
- `ndlocr/`: NDLOCR-Lite, National Diet Library, `ndl-lab/ndlocr-lite`
  on GitHub, branch master at commit 339d8e458774f8f63b833135df16ccae500eb04a
  (2026-12-02), source archive
  `https://codeload.github.com/ndl-lab/ndlocr-lite/zip/refs/heads/master`,
  sha256 cac2dc70e44c84b0e30ae7b295948f9495ddaf8ba04e88f7c2eb7d5cba95030a;
  CC BY 4.0 (its LICENCE; its bundled layout model also falls under the
  DINOv3 licence and DEIMv2's Apache-2.0, per its README).  CPU only,
  run from its own venv (`ndlocr/venv`, Python 3.13 via uv,
  `requirements.txt` without the GUI package `flet`; onnxruntime 1.23.2,
  OpenCV 4.11.0, NumPy 2.2.2), through `ndl_run.py`.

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
workers back.  That was round 1 (two engines); with NDLOCR added the
cost per page doubles: see "Status" for the current estimate.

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

## Status (2026-12-07, 16:50)

Round 1 (Vision + tesseract) read 279 PDFs, 2,710 pages: tier 1 (23
PDFs and the forced Giho range), the 193 IPSJ papers, and the first
tier-2 TR/TMs.  The batch was then restarted with the round-2
configuration (pid in `ocr/PROGRESS.txt`, log `ocr/batch.log`, stdout
`ocr/run4.out`): in queue order it adds NDLOCR to the pages already read
(tier 1 first) and reads the rest with all three engines.  PROGRESS
counts only pages complete under the CURRENT configuration, so it
restarted near zero.  At the restart it ran at about 860 pages an hour
with the machine's load held at 35-40 by other jobs (the guard at 32
pauses workers): ESTIMATE 15-18 hours for all 14,866 pages at that load,
fewer if the load drops (the per-page cost is about 0.5 s Vision, 2 s
tesseract, 4 s NDLOCR, 0.5 s rendering, per worker).

When it ends: `grep FAILED ocr/batch.log`, `run` again for those, then
`ocr_batch.py manifest` and commit `MANIFEST.tsv`.
