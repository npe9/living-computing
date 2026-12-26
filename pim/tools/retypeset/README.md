# Retypeset: facsimiles of the held ICOT TR/TMs

The tools here rebuild ICOT technical reports and memoranda as new PDFs that
are meant to look **identical to the printed original**: same page size,
margins, fonts, line breaks, page breaks, numbering, figures and tables.
The owner asked for three things (relayed 2026-12-24):

- use the typesetting tools of the period;
- make the output identical to the original;
- take most care over figures and code.

Each document is typeset with what the original was most likely made with:

- **LaTeX 2.09** where the scan shows LaTeX's Computer Modern and its
  `article` layout;
- **plain TeX** for ICOT's cover form and for originals that were not TeX
  (typewriters, word processors, phototypesetting), placing the text at the
  measured positions in a period font;
- **pTeX / jLaTeX** for Japanese originals typeset in TeX.

Every result is checked against the scan by machine, page by page.

## Terms: outputs stay off git

The scans come from the ICOT/AITEC FGCS Digital Archive. Its terms
(`pim/docs/nonlocal/lit/web/www.airc.aist.go.jp/using-FGCSDA-E.html`, group
A in `pim/docs/nonlocal/LIT_MANIFEST.md`) say AITEC "permits free use ...
for academic purposes without changing any parts of the contents".

A retypeset is a new rendering of the contents, so those terms do not
clearly cover publishing it. TR-0733 is also a reprint from Mitsubishi
Denki Giho, a vendor journal whose terms are not stated (group D). So
**every output stays disk-only**:

- the PDFs, the `.tex` sources, the redrawn figures and the notes all live
  under `pim/docs/nonlocal/retypeset/`;
- that directory is ignored by `pim/docs/nonlocal/.gitignore` and by its own
  `.gitignore` (`*`).

Git holds only this pipeline, `MANIFEST.tsv` (titles, checksums, page
counts, the tool used, check results and the terms decision for each
document), `BATCH.tsv` and `PROGRESS.txt`.

## Downloads

There is one download, and it is listed here and in `rt.py`:

| File | URL | SHA-256 | Bytes |
|---|---|---|---|
| `latex209.tar.gz` (LaTeX 2.09 <25 March 1992>, the final 2.09 release) | `https://ftp.math.utah.edu/pub/ctan/tex-archive/obsolete/macros/latex209/distribs/latex209.tar.gz` (CTAN mirror; Last-Modified 1997-01-22) | `3140448f76bda75681a5315b4609cf1a49ab4021a8f195ce0123c4313b4fc5c6` | 273007 |

`rt.py era` fetches it into a new empty directory, checks the SHA-256 and
builds `lplain.fmt` with Knuth's `tex -ini`, using TeX Live's `hyphen.tex`.
No code from the archive is run. Only its `.tex`/`.sty` macro files are read
by TeX.

Everything else comes from the local TeX Live 2024:

- Knuth's `tex` (TeX 3.141592653), unchanged since the period;
- the Computer Modern metrics;
- the URW clones of the PostScript Times and Helvetica (`ptmr8r`, `phvr8r`,
  `phvb8r`);
- `dvipdfmx` and `qpdf`;
- `ptex` and `platex` for Japanese.

For Japanese pages that need LaTeX 2.09 (the `picture` environment), `rt.py
era` also dumps the same LaTeX 2.09 macros with ASCII pTeX as `jlplain.fmt`
(tool `jlatex209`): the core of ASCII's jLaTeX 2.09, whose j-styles are not
held. First used on TM-0857. The pLaTeX2e 2.09 compatibility mode
(`platex209` in `rt.py`) is a fallback only, and it is not used by any
document so far. NTT jTeX (CTAN
`obsolete/language/japanese/jtex/`) was not built.

## Files

| File | What it does |
|---|---|
| `rt.py` | Driver. `era` builds the LaTeX 2.09 format. `build DOC` typesets each part with its tool, applies the scan's magnification in dvipdfmx and joins the parts with qpdf. `check DOC` runs `rtcheck.py`. `manifest` writes `MANIFEST.tsv`. `ocrdraft DOC` prints the held OCR as a draft. |
| `rtcheck.py` | Facsimile check. It renders the scan and the output at the same DPI, OCRs both with macOS Vision, fits an affine map on the long lines (on figure and title pages, on the caption or the longest line only), and classifies every scan line (MATCH, POS, VPOS, BREAK, TEXT, MISS, plus EXTRA output lines). The output side is read a second time from its own text layer, so Vision's slips on the clean render do not count as differences. It also computes the ink agreement of a dilated overlay, and reports the page-level offset the fit absorbed (where the scan page's centre lands on the output page): over `--max-offset` pt (default 3) in x or y, or a page it could not fit, prints OFFSET and exits 1, so `rt.py check` fails. Results go to `WORKDIR/check.tsv`, `lines_pN.tsv`, and `overlay_pN.png` with `--keep`. |
| `wpcheck.py` | Ink check for word-processor (fixed-pitch) pages, where `rtcheck.py`'s OCR pairing is noise: Vision splits letter-spaced words and a pasted-up, rotated page defeats its affine fit. For each column in `doc.json` `wp_columns` it fits a baseline grid on the (deskewed) scan and on the output, splits each line's ink into words, and reports words whose ink start or end is off by more than 6 px at 300 dpi, lines whose ink profile is shifted or correlates below 0.8, and baselines off the column's median. It exits 1 if anything is flagged, and an accepted document can have standing flags (TM-0858: 14 lines, from where the word processor put its leftover space), so a fault shows as new flags against the recorded baseline, not as a red/green gate. A column with `"cells": true` is a Japanese word-processor grid (TM-0857): no word spaces, so each line's two ink ends are compared (a dropped or added character moves the end by a cell), with its own ink window (`win`) and correlation floor (`min_corr`). |
| `textlines.py` | Line-placed text for word-processor originals in a proportional font (TR-0799, Times): deskews and measures each scan line (`measure`), then sets `text.txt` (one printed line per line) at the measured baselines, edges and widths (`emit`). |
| `wpjust.tex` | Plain-TeX macros for a 10-pitch word processor line: `\J{...}` justifies one printed line by the rule measured on TM-0858, `\P{...}` sets it at natural pitch, `\column` places a column at measured baselines. |
| `figcheck.py` | Figure-label check. For each box in `doc.json` `fig_boxes` it renders scan and output at 600 dpi, aligns the output on the box's ink, reads both crops with Vision, splits the readings into words with positions, and flags a word that reads differently at the same place (DIFF), a scan word with no output word there (MISS) and the reverse (EXTRA). Each flagged word is re-read alone on both images before it is reported. Accepted flags (the engine misreading the scan) go into `<doc>/figlabels_baseline.tsv` with `--write-baseline`; later runs exit 1 on any flag not in it. Once a baseline exists it also diffs the output PDF's own words in each box against the accepted ones, so later label changes are caught exactly even where Vision cannot read the scan. |
| `arrowcheck.py` | Arrowhead check. Reads `<doc>/arrows.tsv` (tip, page, direction per head, from the redraw's sources, reviewed by eye), renders scan and output at 600 dpi and the output again at the scan's 96 ppi, aligns them per figure box and measures each head's length, width and shaft on all three. NOHEAD (exit 1) means the output has no head at the tip; SIZE and SHAFT are for review. It is the only check that sees a missing or reversed head: see its header for the planted faults and the false NOHEADs still to compare against. |
| `bandcheck.py` | Line-by-line ink check against the scan. For each `doc.json` `text_columns` box it cuts scan and output into line bands (a band over 1.6 times the column's median height, two lines joined by the 96-ppi blur, is split at its lightest row), pairs them by centre, reports a line present on one side only, and per line the left and right ink ends, the centre and the smoothed ink profile after the column's median offset. Reviewed standing lines go in `<doc>/band_allow.tsv` (`y=TOP` for an unpaired one). It cannot see a character dropped from a justified line; it does see a dropped line (a 4-character line dropped from a TM-1021 copy was reported). |
| `textcheck.py` | Character check against the scan: Vision's reading of each scan line (`<doc>/check/lines_pN.tsv`, from `rt.py check`) diffed with the output PDF's own text layer for that line (difflib, after folding glyphs Vision confuses), against `<doc>/text_baseline.tsv` (`--write` once the pairs were reviewed). A line rtcheck left unpaired is found inside the scan reading Vision joined it into, or, where Vision read nothing (TM-1022 p.2's left column), in the held NDL and tesseract readings. A new edit exits 1. On the six memos it caught 15 of 15 planted dropped kana and changed digits at the planted line. Before 2026-12-26 its output side was Vision's reading of the output and unpaired lines were diffed against nothing; it then missed a dropped 令 that Vision had already misread on the clean output. |
| `ocrvote.py` | Triage of the transcription against three independent readings of the scan (the held Vision, NDL OCR and tesseract pages under `ocr/lit/trtm/<doc>/`): the output PDF's text layer, line by line, against each engine's reading at the same place; prints the edits two engines make alike (known confusions folded). Reviewed lines go in `<doc>/ocrvote_allow.tsv`, keyed by the line's text, so a later change to an allowed line shows again. Caught 13 of 15 planted faults on the memos (not `PIM[1]`->`PIM[7]`, where the engines disagree on the bracket, and not a dropped 令 in a column only NDL reads). |
| `segments.py` | Measures the horizontal and vertical rules of a figure region in points, for redrawing figures in the `picture` environment at the printed geometry. |
| `icotcover.py` | Drafts the ICOT cover sheet in plain TeX from the scan's OCR boxes and rules. Fix the draft by hand against the page image. |
| `MANIFEST.tsv` | Generated. One row per document. |
| `BATCH.tsv` | Batch plan: priority, document, pages, kind, planned tool, estimate. |
| `PROGRESS.txt` | Progress log of the batch. |

## Running on Linux (cloud sessions)

`rt.py era --archive latex209.tar.gz` (or `PIM_RT_LATEX209`) builds the format
from a local copy, with the same SHA-256 check.  `rtcheck.py` reads both pages
with macOS Vision on macOS and with tesseract elsewhere (`--engine`, or
`PIM_OCR_ENGINE`).  Tesseract lines are split again at gaps wider than 1.25
line heights, so two columns do not merge.  On a 96-dpi scan it misreads far
more than Vision, so TEXT and BREAK rows need reading by eye.  ImageMagick 6
(`convert`) is used when `magick` is absent.  Set `PIM_OCR_PDFROOT` to the
directory holding the scans and `PIM_RT_OUT` to a scratch output tree:
`rt.py` writes a `.gitignore` holding `*` at its root.

`figcheck.py` uses the same engine choice.  Under tesseract its baseline is
`<doc>/figlabels_baseline.tesseract.tsv`, apart from the Vision ones.
Tesseract reads small figure lettering on a 96-dpi scan badly (TM-1159: 778
standing flags), so there the guard is mostly the second half of the check,
the output PDF's own words against the baseline; review a first run on the
overlay, not from the flags.  Planted and caught (2026-12-25): TR-0742 Fig 5
MAR1/2 <-> MDR1/2 (4 DIFF/EXTRA, 2 CHANGED, 2 ADDED), TM-1159 Fig 2 the same
swap and Table 1 409 -> 408.

`rtcheck.py` reports each page's fitted translation as the OFFSET gate
(`offset x,y pt`, columns `offset_pt`, `offset_ok`; see "Page registration"
below; the cloud branch's separate `shift`/`SHIFT>2pt` report was folded
into it at the merge).  Under tesseract its number pass also
reads each column of a two-column page alone, in column order (TM-1159 p. 2:
18 suspects before, 1 after).

## Per-document layout (disk-only)

`pim/docs/nonlocal/retypeset/<doc>/` holds the following:

- `doc.json`: the scan path, the parts and their tools, the magnification
  and offsets, the figure and title pages, the tool record with its reason,
  the per-page verdicts, the figure, table and listing counts, and the terms
  decision;
- the `.tex` sources, with one file per figure;
- `notes.tex` / `notes.pdf`: the companion repair notes. They list readings
  restored from the image, the original's own errors (which are kept),
  inferences, forced breaks and known residual differences. They are kept
  apart so that the facsimile itself stays identical to the print;
- `check/`: the latest checker output.

## Rules for a facsimile

- Restore only what was printed. Correct OCR errors from the page image.
  Never correct the original's typos or errors; list them in `notes.tex`.
- First let TeX break lines and pages by itself. Where its break differs
  from the print, force the printed break (`\linebreak`, `\pagebreak`),
  mark it `%FORCED` in the source and count it in `notes.tex`.
- Draw figures with the tools of the period: the LaTeX 2.09 `picture`
  environment, `bezier.sty`, epic/eepic. Never use TikZ. Measure the
  geometry on the scan (`segments.py`), overlay the result and record the
  alignment for each figure. Check every number in tables, charts and
  timing diagrams against a 300 dpi image.
- Keep code listings exact to the character, in the original's font and
  spacing. Diff them against held source where it exists (pimos.tar.Z,
  vpim.tar.Z, KLIC, cal-esp).
- Use a cropped scan only for photographs and handwriting, and mark it in
  `doc.json` and the manifest.

## How to read the checker

On a pure text page, "lines yes, page yes" means every scan line was found
at its place (MATCH, or POS within a few points), with the same first and
last line. The remaining MISS and EXTRA pairs are mostly page numbers or
short lines that Vision split. TEXT on figure and table pages is usually
Vision misreading labels (µ, П, |). The final verdict for each page is
written by hand in `doc.json` (`page_verdicts`) after reading
`lines_pN.tsv` and the overlay. The manifest reports both the hand verdict
and the checker's own counts.

A line's MATCH is a text-similarity test with exact first and last words,
so a changed digit in the middle of a line still MATCHes. Numbers are
guarded by a separate pass:

- every number on the page is read from each held scan OCR engine (Vision,
  tesseract, NDL) and compared, in reading order, with the output's text
  layer;
- a number no engine agrees with is written as `NUMBER?` in `lines_pN.tsv`;
- every `NUMBER?` must be read on the page image.

On figure pages the reading orders differ, so `NUMBER?` there is mostly
noise. Figure and table numbers are checked by eye at 300 dpi.

Faults planted in the TM-0862 output and checked (2026-12-25):

| Fault | Result |
|---|---|
| A body line break moved (`\linebreak`) | Caught: BREAK + TEXT, the page break moved |
| A page break moved (`\pagebreak` before a reference) | Caught: 15 MISS, and the next page did not fit |
| "23 cycles" set as "28 cycles" | Caught only by `NUMBER?`; the line itself still MATCHes |
| Table 1 "1035" set as "1036" | Caught by `NUMBER?` (1 new suspect among the page's 9 standing ones) |

Each fault was planted in a copy of the document and the copy was then
deleted.

The same four kinds of fault were planted in TR-0659 (2026-12-25), and all
four were caught:

| Fault | Result |
|---|---|
| A body line break moved | Caught: TEXT + MISS, page-ok no |
| A page break moved (before reference [8]) | Caught: 23 MISS |
| "130 KRPS" set as "180" | Caught only by `NUMBER?` |
| Table 4 "128 KB" set as "126 KB" | Caught: BREAK + `NUMBER?` |

TM-0858 (word-processor original, 2026-12-25): the line breaks are placed,
not broken by TeX, so a moved break shows as a moved word. Results:

| Fault | Result |
|---|---|
| A word moved to the next line ("the", left column) | Caught by `wpcheck.py` (2 lines, correlation 0.61 and 0.66, one shifted 16 px); `rtcheck.py` too noisy here to tell |
| "1.28MLIPS" set as "1.23" | Caught only by `NUMBER?` (`wpcheck.py` passes it: same ink width) |
| Table 1 "361 pin PGA" set as "381" | Caught: BREAK + `NUMBER?` |
| Figure 2 labels MAR and MDR swapped | **Not caught** by either checker: figure labels are compared by eye on the overlay only |

So for figures, a label swap of equal-width words passes `rtcheck.py` and
`wpcheck.py`; `figcheck.py` (below) was written to close that gap.

TM-0857 (Japanese word-processor page, 2026-12-25; checked after
`figcheck.py` existed):

| Fault | Result |
|---|---|
| Figure 2 E-stage labels MDR and MAR swapped | Caught by `figcheck.py` (2 CHANGED, 2 ADDED, 2 EXTRA) |
| Figure 1 labels Cache and Main swapped | Caught by `figcheck.py` (DIFF, EXTRA, 2 CHANGED, 2 ADDED) |
| Table 1 "361 pin PGA" set as "381" | Caught by `figcheck.py` (DIFF against the scan, CHANGED, ADDED); `rtcheck.py`'s verdict unchanged |
| One kana dropped from a body line | Caught by `wpcheck.py` cells mode (line end 38 px short) |
| "1.28MLIPS" set as "1.23" | **Not caught** by any gate: one more `NUMBER?` suspect than the clean run (43 to 44), visible only by diffing against it |

The 91-dpi scan defeats Vision on Japanese body text, so `rtcheck.py`
cannot compare the words there; a same-width substitution in the body
passes every checker.

## Page registration: the OFFSET gate

`rtcheck.py`'s affine fit pairs lines wherever the page sits, so it hid a
misplaced page: the TM-0862 and TR-0659 covers rendered 72.7,58.5 and
71.5,63.1 pt up and left (part_opts xoff/yoff 0in under the cover's
`\hoffset=-1in`, and a `\place` macro that put each line's box top, not its
baseline, at y). Found by the TR-0742 cloud session, 2026-12-25. The gate
now reports the translation and fails past 3 pt; both covers are fixed
(xoff/yoff 1in, baseline `\place`, the lines the old macro had hidden
re-placed by measurement) and register within 1.2 pt. Run on the rest:

| Document | Pages over 3 pt | What it is |
|---|---|---|
| TM-0857, TM-0858 | none | placed absolutely from the start |
| TM-0862 | none failing; 3, 6, 7, 8, 10, 13 (3.1-5.8 pt) ALLOWED as standing exceptions | twoside with mirrored margins measured from the gate (odd 49.31 pt, even 25.94 pt) and `\raggedbottom`, so twoside's `\flushbottom` does not move the breaks; p. 8's list spacing, the footskip and two float pages re-measured. Left: the print's vertical scale varies about 1% page to page (line pitch drifts in opposite directions across pp. 10 and 13) and its page numbers wander 1.6 pt; even-page x spreads 6.5 pt (p. 8 -4.0, p. 6 +2.5) |
| TR-0659 | none (max 2.7 pt) | odd/even margins, `\topmargin`, `\footskip` re-measured, `\raggedbottom` (the print's pages are not stretched: under `\flushbottom` pp. 5 and 9 drifted 7-35 pt down at headings and lists, and the lines lie flat without it); Table 1 and Figure 2 placed on the p. 6 float page by two blanks solved together against 2.09's fil glue |
| TM-1159 | none (max 1.4 pt) | cloud; run here 2026-12-25 |
| TR-0799 | none (max 2.0 pt) | cloud; run here 2026-12-25 |
| TR-0742 | none (max 2.2 pt) | cloud; p. 5 (-2.1, -3.5 pt) fixed here by re-measuring its entry in `pageoff.tex` (page 4: 10.8, 11.4 pt) |

Standing exceptions: a page whose offset comes from the scanned copy (not
the setting) can be listed in `<doc>/offset_allow.tsv` (page, max_dx,
max_dy, reason; `rt.py check` passes it as `--allow`). A listed page passes
up to its own limits and prints ALLOWED; the limits are its measured offset
plus 0.5 pt, recorded with the measurements in the document's notes. Every
other page keeps the 3 pt limit, so new drift still fails (checked: with
TM-0862 p. 3's allowance tightened to 3.5 pt, or p. 13 left out of the
file, the run exits 1). Only TM-0862 has one (pp. 3, 6, 7, 8, 10, 13).

All the fixes above left every page's lines-ok and page-ok verdict as it
was. On a float page (`[p]`), 2.09 centres the floats with fil glue: a
blank of +b at the head of a float and -b at its foot moves it down by b
without changing its height; two floats on one page need the two blanks
solved together (each blank moves the floats by a quarter, a half or three
quarters of b, depending on where it is).

## Figure labels: `figcheck.py`

Each document's `doc.json` lists its figure and table boxes
(`fig_boxes`, 300-dpi scan pixels). `figcheck.py DOC` reads the labels in
each box on the scan and on the retypeset with the same engine and
compares words and positions; the first run's flags are read on the page
image, and the accepted ones are stored with `--write-baseline` in
`<doc>/figlabels_baseline.tsv` together with the output's own words. A
run then exits 1 on any flag not in the baseline and on any output word
changed or added since it.

Baselines written 2026-12-25: TM-0858 90 flags (its 91-dpi scan reads
poorly: 76 of 164 output words read the same on the scan), TM-0862 49
(175 of 215),
TR-0659 20 (264 of 282), TM-0857 136 (5 of 137: its figures are smaller
than TM-0858's, so the check there is against the accepted output only). Swaps planted after the baseline, each in a copy:

| Fault | Result |
|---|---|
| TM-0862 Fig 3 MAR1/2 and MDR1/2 swapped | Caught: 2 DIFF against the scan, 2 CHANGED, 2 ADDED; nothing else NEW |
| TM-0858 Fig 2 MAR and MDR swapped | Caught: 2 CHANGED, 2 ADDED, 2 EXTRA (the scan cannot be read there, so against the baseline only) |
| TR-0659 Table 3 "60 nsec" and "65 nsec" swapped | Caught: 2 DIFF against the scan, 2 CHANGED, 2 ADDED |
| TR-0659 Fig 2 "Router" set as "Ruoter" | Caught: DIFF against the scan, CHANGED, ADDED, and 1 EXTRA at the changed place |

Where the scan is legible (TM-0862, TR-0659) a swap also shows on a first
run with no baseline, as two DIFF flags against the scan. On TM-0858 the
first-run review must read every EXTRA label by eye.

First runs found one real fault: the TR-0659 Table 1 note
"† : mini-clusters" was 0.75 in left of the print (fixed, 10.65em indent).
The crops also showed an arrow missing from TM-0862 Figure 3
(Addr. Calc. down to the R-stage Addr.), not a label fault; it is drawn now.

## Word-processor originals

Some memoranda (TM-0857/0858) are printed from a fixed-pitch word
processor, not TeX. They are set in plain TeX with `wpjust.tex` (this directory; copy it into the document directory):
Courier at 12 bp is exactly 10 characters to the inch, and the macros
reproduce the word processor's measured justification rule (letter
spacing in 1/120 in units, the rest in the word spaces), so the source
holds the text one printed line per `\J{...}`, and the page is placed
line by line at measured baselines. Measure on a deskewed copy of the
scan; check with `wpcheck.py`, not the `lines-ok` verdict.

The Japanese word-processor page of TM-0857 is a fixed grid, not
justified: each full-width character takes one cell (38.7 px at 300 dpi
there), each ASCII character half a cell, lines 40.72 px apart. It is set
with `tm0857/wpj.tex` (pTeX macros: `\W{...}` puts each character centred
in its cell, opening brackets right and closing ones and stops left, as
printed) on `jlplain.fmt`, every line placed at its grid row from a small
generator kept in `tm0857/src/gen/`. Test a character's width against a
kanji's em in the same font, not `1zw`: under `jlplain` there is no current
Japanese font and `1zw` is 0, which silently centred every narrow glyph in
the first builds. Figures that the Japanese and English versions share are
the same artwork photo-reduced: TM-0857 reuses TM-0858's picture files
under a scale (0.849, measured on the long lines), with the font sizes
rescaled for the page's magnification. Scan crops: place them with the
scan PDF's own image transform (`cm` in the page content); the ICOT scans
are 96-ppi images drawn 562.5 bp wide with margins, not stretched across
A4.

## Proportional word-processor originals (TR-0799)

Lines are placed with `textlines.py`; figures and tables are placed in page
coordinates in the `picture` environment.  Check the page translation without
any fit (the checker's affine fit can hide a whole-page shift).  Faults
planted in TR-0799 (2026-12-25): a changed number in text and in a table
(`NUMBER?`), a page shifted 3 pt (translation measure), and a two-letter word
moved across a justified line break.  The last was **not** caught at first:
`rtcheck.py` accepted differing end words when the line agreed overall and the
edges were in place; it now also requires the same word count.

## Arrows, heads and joins in redrawn figures (2026-12-25)

- A head is a solid wedge of rules (`\A`/`\AHEAD` macros in TM-1159's
  `figpre.tex`, placed with `\put` so a tip may be fractional) or a tpic
  filled triangle (`\AS`: `pa` x3, `sh 1`, `fp`). LaTeX's `\vector` heads
  come from the arrow font and are about 16 px wide at 300 dpi, far wider
  than the ICOT drawings' 9-10 px heads; do not use them for these figures.
  Never assign a fractional coordinate to a count inside a picture: the
  ".5" leaks into the hbox as text and shifts everything after it.
- eepic's `\path` ends in tpic `fp`, which strokes the outline as well as
  filling, so a filled box drawn over ruled sides doubles them. `\ipath`
  (in TM-0858's and TM-0857's page files) ends in `ip`: fill only.
- bezier.sty in 2.09 plots square dots, so a slanted line of thickness t is
  t(|cos|+|sin|) wide across; divide t by |cos|+|sin| to match the scan.
- Size heads against the scan with the output rendered at 96 ppi (what
  `arrowcheck.py` calls out96): a measurement in the 96-ppi scan is
  quantised to about 3 px at 300 dpi.
- Where one artwork is printed twice (TM-1159 Figs 1/3/6/7 = TR-0799 Figs
  1/6/7/8 at about 0.59; TM-0857 Figs 2/4 = TM-0858's at 0.849), take
  head shapes and directions from the clearer sampling.

## Checking a document against the scan, line by line (2026-12-26)

The six cloud memos (TM-0850, TM-1021, TM-1022, TM-1213, TM-0798,
TM-0918) had been checked only against their own text: a dropped kana or a
changed digit was caught by a text-layer diff against the document's
accepted transcription, never against the print. For every document now:

1. `rt.py check DOC` (OFFSET gate).
2. `bandcheck.py DOC` with `text_columns` in `doc.json`; look at every
   FAIL on a 300-dpi crop before it goes in `band_allow.tsv`. On the memos
   it found: a block set in the wrong size (TM-0850's English footer, 9.3
   against 8.3 bp, 18-24 pt overfull), a code block 5-9 % narrow (TM-0918,
   cmtt spaces do not stretch in `\hbox to`), a Mincho title that is Gothic
   on the print, lines opening with a full-width paren 11-17 px right
   (align.py's per-character shift fighting the paren's lead), measured
   boxes that missed a thin leading dash, and every title and footnote rule
   too heavy (6-11 px against 3-5.5 px of integrated ink).
3. `textcheck.py DOC --write` after reading the diffs, then `ocrvote.py
   DOC` and its allow list.
4. `figcheck.py` and `arrowcheck.py`, and the figures at 600 dpi.
5. Plant one dropped kana and one changed digit on a copy (`DOCf`, removed
   after), at least one of them on a line rtcheck could not pair, and
   record what caught them: on the six memos textcheck caught 15 of 15 at
   the planted line, ocrvote 13 of 15, rtcheck none, bandcheck only
   incidentally.
6. Read every row of `ocrvote_allow.tsv` on a crop of the scan, digits
   first (a contact sheet of scan and output line pairs does it quickly),
   and look at the tables' characters, not only their digits: TM-1022's
   tables are half-width kana on the print, which no check flags because
   the words are the same.

Pitfalls found on the way: align.py's per-character shifts moved interior
full-width parens 4-14 px right, onto the next character (TM-1022/1021
gen.py PAREN now places them); a line-final 。 hung 12 px past the print's
edge (TM-0850); `\linethickness` does not reach eepic's tpic
pen (only `\allinethickness` does), so lines came out at 0.36 bp; `\Scaled`
in the memos' `rtl.tex` read `\decn=#1 ` and left that space in the box
when `#1` was a register, putting every `\Fit` item 3.08 bp right (now
`\relax`); figcheck can lock one row off on a table of identical rows
(split the box). A document's own generator (`src/gen/gen.py`, needs a
Python with PIL: `python3.13` here) must carry every fix, so regenerate
and diff against the edited body before building.

## Phototypeset Japanese (TR-0733): the pTeX route

TR-0733 is a Mitsubishi Denki Giho reprint, phototypeset in two columns.
It was not set by TeX, so nothing is re-broken: every printed line is set by
ASCII pTeX (LaTeX 2.09 macros, `jlatex209`) at its measured place. The
document's own generator `tr0733/src/gen/body.py` cuts each column of the
300-dpi scan into ink bands, pairs them in order with the transcription
(`src/pN.txt`, one line per printed line; it stops if the counts differ, so
a dropped or extra line cannot build) and writes one picture-mode `\put` per
line. Tags in the transcription: a plain line is justified to the measure
(the phototypesetter's inter-character spacing, kanjiskip `0pt plus 1fil
minus 1fil`); `text$` keeps its natural width (spread to its printed extent
when it holds Latin); `text^` hangs its last character; `text<N` stops N px
short (punctuation set half-width); `@h` Gothic heading, spread to its
extent; `@i` from its own ink left (numbered items at the hang); `@rule`,
`@skip`, `@col NAME X0 X1 Y0 Y1 [UNITS [LEFT]]`.

What was measured, and what it took:

- the cell: 27 characters of 33.49 px in a 904 px measure, so `jis` at
  8.352 bp (zw = 0.962216 em). A first guess of 26 cells at 34.78 px fitted
  the full lines (kanjiskip shrank) but put every short line 10-30 px long;
- the Latin face is a Century, 1.15-1.2 x Times: Century Schoolbook
  (`pncr8r`, one of the 35 standard PostScript faces) at 8.0 bp; reference
  lines that are mostly Latin are placed word by word (only where the ink
  splits into as many words, each about as wide as its text: equal counts
  alone paired the wrong words). Doing the same for mixed Japanese/Latin
  lines paired wrong pieces more often than right ones, so those are set
  whole and their Latin words sit up to ~15 px from the print's;
- pTeX starts in `\noautospacing` under jlplain: without `\autospacing`
  no kanjiskip is inserted and justified lines overflow;
- a `\put` box ending in `\rlap` (the hung comma) needs `\noautospacing`
  outside, or the kanjiskip's infinite shrink pulls the rlap back.

Checks beyond `rt.py check` (all in `tr0733/src/gen/`): `bandcheck.py`
(ink of every body line, scan vs output: band count, ends, centre, profile;
standing exceptions in `band_allow.tsv`) and `textcheck.py` (character diff
of the OCR of every line, scan vs output, against a reviewed baseline, with
the confusions no 96-ppi reading can settle folded). Ink alone cannot see a
kana dropped from a justified line at 96 ppi (both ends stay, and the cell
rhythm too: tried, profile and per-cell density correlation both missed
it); the OCR diff does.

Verdict for TR-0564, TM-1074 and TM-0859: the route works with era tools
(pTeX + LaTeX 2.09 + epic/eepic/bezier.sty/tpic + dvipdfmx). What is not the
original is the glyph shapes: the phototypesetter's Mincho, Gothic and
Century are substituted (Harano Aji, URW Century Schoolbook, Helvetica).
Positions are the scan's.

Faults planted in a copy of TR-0733 (2026-12-26), each run through
`rt.py check`, `bandcheck.py`, `textcheck.py` and `figcheck.py`:

| Fault | Result |
|---|---|
| kana dropped from a justified line (p. 2, とどまるところ -> とどまるとこ) | Caught by textcheck only: 1 NEW (delete ろ); bandcheck and rtcheck pass it |
| digit in body (p. 3, 530K -> 580K LIPS) | Caught by textcheck only: 1 NEW (3 -> 8) |
| a line replaced by the next one (p. 5) | Caught: bandcheck 1 FAIL, textcheck 3 NEW |
| Fig 2 label CU -> PU | Caught by figcheck only: 3 NEW |
| Fig 8 code get_bound_value -> get_bound_valve | Caught: figcheck 3 NEW, textcheck 1 NEW |

`rt.py check` (OFFSET gate) passed all five, as expected: it checks where
pages are. A line dropped from or added to the transcription cannot build
(body.py stops on the band count; by construction, not planted).

## jLaTeX originals (TR-0564): the pTeX route with the era format

TR-0564 was set by jLaTeX (LaTeX 2.09 on ASCII pTeX), 11pt, and
photo-reduced by 0.949. It uses TR-0733's line placement (`src/gen/body.py`,
one `\hbox to` the measured width per printed line) with jLaTeX's own glue
and fonts at the reduced size (min10/goth10 9.98 bp, cmr10 10.35 bp:
the two scale separately). What the scan showed about the original's
format, each measured on a line pair:

- `kinsoku.tex` was in the format: xkanjiskip prints around ( ) [ ]. The
  jlplain.fmt here is lplain dumped without it, so mac.tex inputs it.
- `3〜5` is spaced on both sides (`\inhibitxspcode`〜=3`), and `99.2% と`
  after the % (`\xspcode`\%=2`; pTeX's table has 0).
- A line-final ，/。 keeps its whole cell and a line-final ・ its glue after
  it: pTeX drops JFM glue only before a following node, so the box width
  is taken from the print (`\EC` = `\kern0pt` after the character).
- Bold is cmbx10 except two words that are cmb10 (223 px on the scan;
  cmb10 223, cmbx10 255): measure each bold word, do not assume one face.
- References: `\sl` titles and `\frenchspacing`.
- Writing `\kanjiskip=\R\kanjiskip` keeps only the natural width; give the
  reduced glue with its stretch explicitly.

Figures with many arrows are generated by a script (`src/gen/fig2.py`
writes f4.tex and the arrows.tsv rows from one list of measured points).
`arrowcheck.py` flags most heads SIZE on this scan (the 96-ppi heads
measure 3-49 px long); NOHEAD is the gate, and the heads were read on 4x
overlays.

## Wide-spaced word-processor grids (TM-1074)

The document's own tools are in `tm1074/src/gen/` of the private repository;
its `README` there gives the commands. What carries over to TM-0859 and
other fixed-pitch originals:

- Fit the grid per line (left edge and half-cell width, least squares on the
  glyphs' ink centres) on a deskewed page. Blur the page before searching the
  skew angle: an unrotated 96-ppi image is sharper than any rotated one, so
  angle 0 always won.
- Set the page upright, and check with a copy of the output turned by the
  measured skew, so that the checkers see the untouched scan.
- Measure stroke weight on an output rendered at 768 dpi and averaged down.
  At 96 dpi poppler widens each hairline to a whole pixel.
- Tesseract splits a wide-spaced line into single characters and `rtcheck.py`
  finds no fit. `rtlines.py` replaces only the page reader (one printed line at
  a time, blanks closed, both sides alike); the fit and the gate are
  `rtcheck.py`'s own.
- `glyphcheck.py` compares each scan cell with the averages of all characters
  in the same scan. It sees a same-width substitution, which ink ends cannot.

Checker changes wanted (not made here):

- `rtcheck.py`: `anchors()` needs a line of 16 characters, so a page holding
  only a photograph and a caption is never fitted. A direct ink correlation as
  fallback would cover it. (Done 2026-12-26: see "Status of all documents".) `pdf_lines()` should fold full-width digits (NFKC)
  and join characters placed singly, or every number is `NUMBER?`.
- `arrowcheck.py`: on a double-headed arrow shorter than about 70 px the shaft
  sample falls on the other head and gives a false NOHEAD (17 rows here). It
  should stop at the opposite head. A baseline of accepted NOHEAD rows is needed.
- `figcheck.py`: set `OMP_THREAD_LIMIT=1`; its parallel tesseract calls
  otherwise compete for the cores and a run of 12 boxes did not finish in 20 min.

## Running Japanese LaTeX (TM-0859): natural breaks on jlatex209

TM-0859 is a jLaTeX original (Computer Modern, `article` 11pt two-column,
hyphenated English, overfull lines), so it is running LaTeX 2.09 source on
`jlatex209`, not placed lines. How to tell it from the other two kinds:
Computer Modern letters, list and section shapes of `article`, and line ends
that miss the margin where TeX left a line overfull. The author's style file
is not held; what the scan gave, and what it took to get TeX's breaks:

- fit kanji size, kanjiskip stretch and `\tolerance` by building a grid of
  settings in parallel and counting the printed line starts that come out
  (`tm0859/src/gen/grid.py`, `breakcheck.py`, cues in `breaks.txt`); about 3/4
  of 357 came out unforced, and the rest are `%FORCED`, inserted at the first
  wrong break of each paragraph and rebuilt until none is left (`force.py`);
- the print sets stops and commas on a full cell: `jis`/`jisg` metrics with
  the stop classes widened (`ppltotf`, the VF is a copy), plus
  `\prebreakpenalty` for small kana, long marks and the middle dot;
- each page is shifted whole through `\hoffset`/`\voffset` from a table
  (`pageoff.tex`), read in the page head;
- name the Japanese fonts with a `pdf:mapline` special: where the ptex map is
  not set up (this cloud image), dvipdfmx otherwise writes UNEMBEDDED
  Ryumin-Light/GothicBBB, and a viewer substitutes any font it likes
  (TM-0850 and TM-1213 were built that way: `pdffonts` shows emb no).

Faults planted in copies (2026-12-26):

| Fault | Result |
|---|---|
| kana dropped (p. 5) | Caught: bandcheck (end 48 px short), textcheck, breakcheck |
| body digit 96.2 -> 98.2 | Caught by textcheck only; rtcheck one more `NUMBER?` |
| chart number 97.7 -> 97.1 (no tables) | Caught by figcheck only |
| Fig 1 label swap | Caught by figcheck only |
| Fig 1 arrow reversed | **Not** caught by arrowcheck (a circle at the old tip); caught by figcheck, since `\vector` heads are font characters |

## Status of all documents (closing audit, 2026-12-26)

Every gate run from the main checkout's `pim/docs/nonlocal/retypeset/`
(`PIM_RT_OUT` set to it, the tools of this branch). bandcheck, figcheck and arrowcheck
run on the turned check copy where one exists (`tm1074sk`, `tm0859sk`: the
output turned page by page by the copier's skew, `status: check copy`, never
a deliverable). "rt.py check" is the exit code with the OFFSET gate (3 pt)
and rtcheck's advisory page-ok count. Counts: lines checked / failing /
standing for bandcheck; NEW differences for textcheck; vote rows left
unreviewed (reviewed rows in `ocrvote_allow.tsv`) for ocrvote; NEW flags
for figcheck; NOHEAD for arrowcheck. Every output PDF's sha256 matches
`MANIFEST.tsv` and the private repository's copy (17/17, re-checked after the second pass, private 7e4a1fd); no PDF has an
unembedded font.

| Document | Pages | rt.py check | bandcheck / wpcheck | textcheck | ocrvote | figcheck | arrowcheck | Standing exceptions | Open readings and gaps |
|---|---|---|---|---|---|---|---|---|---|
| TM-0798 | 2 | pass; page-ok 0/2 | 141 / 0 / 2 | 0 | 0 (3) | 0 of 10 | 0 of 7 | band 2, vote 3, fig 10 | none |
| TM-0850 | 2 | pass; 0/2 | 129 / 0 / 3; wpcheck 32 lines flagged (the 5 at 20 px or more cropped: the title block's three lines and refs. [2], [3], where wpcheck's box spans lines of another pitch; all as printed; the other 27 are 7-15 px start shifts on lines bandcheck passes, not cropped one by one) | 0 | 0 (8) | 0 of 41 | 1 of 36 (accepted 12-25) | band 3, vote 8, fig 41 | wpcheck line of ref. [3] |
| TM-0857 | 2 | pass; 1/2 | wpcheck 3 lines flagged (8-10 px; the same 3 before the review) | 0 (all digit rows and 131 others read on crops; 65 accepted by category) | 0 (8) | 0 of 138 | 1 of 67 (faint head on the print) | vote 8, fig 138 | strokes lighter than the dot-matrix print; folio dashes 37 px against the print's 24-28 |
| TM-0858 | 2 | pass; 0/2 | wpcheck 14 lines flagged (single words 7-11 px in justified lines, 3 lines corr 0.70-0.74; not cropped one by one) | 0 (digit rows read; 142 accepted by category) | 0 (6) | 0 of 91 | 1 of 57 (head a blob on the print) | vote 6, fig 91 | folio dashes as TM-0857 |
| TM-0859 | 9 | pass; 4/9 | 414 / 0 / 8 (tm0859sk) | 0 (p. 2 and the figures' digit rows read on crops; the rest by category) | 0 (30) | 0 of 110 | 1 of 17 (head present at 600 dpi) | band 8, vote 30, fig 110 | Fig 8 legend dot; 惨澹, 彰純 (notes); folio digits heavier than cmr10 |
| TM-0862 | 16 | pass; 14/16 | 212 / 0 / 10 (text_columns added; p. 8 fixed in the second pass, below) | 0 | 0 (23) | 0 of 43 | 9 of 43, each looked at at 600 dpi: heads present (arrows.tsv added) | band 10, vote 23, fig 43 | ragged last lines 13-14 px short on pp. 6, 9 (cause not settled); cover face narrower than Times: at the Telex line's 10.45pt the phone line is 14% too wide, at 9.15pt it fits the width and stands smaller |
| TM-0918 | 2 | pass; 2/2 | 160 / 0 / 7 | 0 | 0 (5) | 0 of 13 | 0 of 10 | band 7, vote 5, fig 13 | none |
| TM-1021 | 2 | pass; 1/2 | 129 / 0 / 2; wpcheck 11 lines flagged (7-12 px, line starts of the full-width grid; not cropped one by one) | 0 | 0 (32) | 0 of 55 | 0 of 7 | band 2, vote 32, fig 55 | wpcheck title line; folio dashes 4 px shorter than the print's |
| TM-1022 | 2 | pass; 2/2 | 126 / 0 / 4; wpcheck 10 lines flagged (the one at 27 px cropped: the scan's line ends in a speck after －; the rest 7-10 px) | 0 | 0 (40) | 0 of 151 | no arrowheads (tables only) | band 4, vote 40, fig 151 | none |
| TM-1074 | 25 | pass; 15/25 (figure pages by ink fit) | 240 / 0 / 3 (tm1074sk); wpcheck 5 lines flagged (the two at 37 and 166 px cropped: a speck at the scan's line end; the rest 7-8 px) | 0 (pp. 10-14, Table 1, Figure 3's labels and the p. 9 reference read on crops; the rest by category) | 0 (46) | 0 of 82 | 17 of 110, heads present | band 3, vote 46, fig 82 | none |
| TM-1159 | 5 | pass; 5/5 | 75 / 0 / 57 (text_columns added; 57 lines the 9-pt leading lets bandcheck not separate, allowed by category, 15 crops) | 0 (45 digit rows and 141 others read; 136 by category) | 0 (45) | 0 of 327 | 10 of 130, heads drawn | band 57, vote 45, fig 327 | folio digits 1.4x our ink (bolder face?) |
| TM-1213 | 2 | pass; 1/2 | 171 / 0 / 14 | 0 | 0 (3) | 0 of 12 | 0 of 21 | band 14, vote 3, fig 12 | none |
| TR-0564 | 8 | pass; 6/8 | 447 / 0 / 11 (one whole-column row: the p. 8 folio) | 0 | 0 (23) | 0 of 118 | 0 of 50 | band 11, vote 23, fig 118 | see its notes |
| TR-0659 | 10 | pass; 10/10 | 215 / 0 / 5 (text_columns added; 31 skew rows pruned once they passed under the median-centred search; 2 whole-column rows) | 0 (58 by category) | 0 (10) | 0 of 21 | 0 of 3 (arrows.tsv added) | band 5, vote 10, fig 21 | folios 8-31 px right, as the copy's skew of each foot; on p. 3 the column offsets grow 12-16 px down the page in both x and y (the output 0.7% larger than the copy, or the copy reduced: not settled); fig_boxes labels "Table 2"/"Table 3" swapped in doc.json (checker data only) |
| TR-0733 | 6 | pass; 2/6 | 297 / 0 / 11 (text_columns added; 2 unused rows pruned) | 0 (383 lines read) | 0 (51) | 0 of 284 | 1 of 63, head present (arrows.tsv added) | band 11, vote 51, fig 284 | heading kana 10-12 px left (pitch 41 against 39); Fig 6 mark after 解釈され; Fig 8 |
| TR-0742 | 12 | pass; 2/12 | 761 / 0 / 28 (text_columns added) | 0 (rows read on crops) | 0 (185 by category: 122 letter confusions, 40 line-end marks, 13 marks or bullets, 10 citation brackets) | 0 of 225 | 2 of 68, heads present (arrows.tsv added; scan heads counted for Figs 6, 8, 9 only) | band 28, vote 185, fig 225 | folio face (cmbx12 INFERENCE); OCR fragments p4 "154 g", p7 "*28535"; Fig 10 legend mark; register-list dot leaders; Figs 7/10 label weight |
| TR-0799 | 24 | pass; 18/24 | 321 / 0 / 1 (text_columns added) | 0 (33 digit rows, 72 others read; 104 by category) | 0 (26) | 0 of 73 | 17 of 246, heads drawn | band 1, vote 26, fig 73 | none |

Every row's text and vote rows were read against the scan in the closing
review (second round, below); "by category" counts are rows accepted as
OCR confusions of a kind named in the document's notes.tex, not each read
on a crop.

Closing review, second round (2026-12-26). The seven unread documents
were read by two helpers (TM-0857, TM-0858, TM-1159, TR-0659, TR-0799; TR-0733,
TR-0742) and checked again here; every gate re-run on all 17 afterwards.

- Faults fixed: TM-0857's folio was a Mincho full-width digit between heavy
  rules (now Times digit and dashes, as TM-0858's; ink ratio 1.62 against
  TM-0858's 1.60) and its cover phone line was closed up; TM-0858's Figure 1
  caption restored to the print's own "Configulation"; TR-0659's forced
  "eval-uated" hyphen, footnote rule, heading and title sizes, header
  spacing and the places of Figure 1 and Tables 1-4; TR-0733's reference
  list (Latin font, commas, ref. (1)), two wave-dash ranges, a split author
  line, running heads, the Fig 5 colon, (株)/(財) kerning and the p. 2
  footnote parentheses; TR-0742's ten line breaks as printed, a line-high
  section on p. 6, the paragraph indent (1.5em; 45 of 80 band failures),
  p. 4's page offset (13-18 px), and its folios (cmbx12, INFERENCE, each within
  0.5 px); TM-0862's list spacing (p. 6 itemize 5.1pt, p. 13 enumerate) and
  title-page gaps; TM-0798 p. 18's folio (54 px right: the measured box had
  missed the left dash); TM-1021's folio digits (9.9bp, 26 px as printed),
  their height, and p. 35's missing right dash; the closed-up "3191~5" on the
  covers of TM-0859, TM-0862 (also 14% too wide) and TR-0564.
- Tools: bandcheck searches the profile correlation around the column's
  median offset as well as zero; textcheck writes its baseline quoted and
  reads rtcheck's line files unquoted, which brought 43 never-compared lines
  into view (TR-0659 p. 3: 32, TR-0742 p. 10: 11), all read, no fault.
- text_columns added to TM-0862, TM-1159, TR-0659, TR-0733, TR-0742 and
  TR-0799; arrows.tsv to TM-0862, TR-0659, TR-0733 and TR-0742 (TM-1022 has
  tables only).
- Folio sweep closed: TM-0798 p. 2 and TM-1021 fixed (above); TM-0857
  replaced; TM-1159, TR-0799 within 2-4 px; TR-0659 8-31 px right as each
  page's foot is skewed in the copy (same face, not moved); TR-0742 re-set.
- Correction to the first round's table: its wpcheck figures came from the
  last box of each run only (TM-0857 and TM-0858 "0 flagged"). The figures
  above are each document's total of flagged lines, re-run 2026-12-26; every
  flag at 20 px or more was cropped (8: title-block pairing in TM-0850, specks
  at line ends in TM-1022 and TM-1074), the smaller ones are not read one by
  one.
- bandcheck compares whole columns (2026-12-26): each column's lines are
  judged after its own median offset is removed, so a paragraph or heading
  set off as a block passed line by line. Each column's median is now
  compared with a plane fitted over the page's column centres (the copy's
  scale and skew drift up to 20 px down a page), the median where a page has
  fewer than 4 columns; past --tol it FAILs, `page col C reason` allows it.
  It found TM-0862 p. 8 (the text after the list 11 px low against the list:
  fixed, `\vspace{-2.7pt}`; an over-correction to -29 px also FAILed) and
  three one-line boxes, allowed with reasons (TR-0564's p. 8 folio, absolute
  within 2 px; TR-0659's running head and one p. 5 list line on the skewed
  copy). The dropped-kana plant re-run on a TM-0859 copy with this bandcheck:
  caught (p. 5 right -36 px), no other row changed.
- TM-0862's notes had lost every word after "p. 8," of the closing-review
  item: a bare `%FORCED-PAGE` in the text commented out the rest of the
  line (now `\verb`). The other notes files have only `\%`.
- TM-0859's page-ok 4/9 (5/9 in the first round): p. 9 reads its folio
  "ー7-" (TEXT) with one line end 2.5 pt (POS); folio cropped, as printed.
- 43 lines that textcheck had never compared were read on 100-110 dpi page
  views, not on crops.

- The short-page ink fit (rtcheck, fewer than 8 scan lines) is planted on
  TM-0859's last page (5 lines) in a copy: baseline +0.6,+0.1 pt; shifted
  x +14 px gives +3.8 pt, x +20 px +5.3, y +20 px +4.7, and y +60 px (one
  line pitch, where a regular pattern could lock on) +14.5: rt.py check rc 1
  each time.

Changes made in this audit:

- `rtcheck.py`: on a figure page whose caption the scan reading does not name,
  or that has no caption fit, the translation comes from ink correlation
  (`figcheck.offset`). The same applies to a page of fewer than 8 lines.
  A fit on a caption the scan reading does name is kept: the first version of
  the rule also replaced it whenever the two fits disagreed, and the ink search
  locked onto a shifted copy of a regular pattern on TR-0659 pp. 3 and 7
  (+16.8, -3.2 pt against +0.6, -0.6 pt). The final rule was re-run on all 17
  documents, and all pass. A Figure 4 page of TM-1074 shifted by 40 px fails
  the gate.
- `ocrvote.py`: an unmapped font slot (a `\vector` head is ESC in TM-0857/0858's
  text layer) is replaced before XML parsing; textcheck and ocrvote crashed on
  both.
- `rt.py manifest` skips check copies. The regenerated MANIFEST lost 5
  duplicate rows from the cloud merges, and three stale shas were refreshed
  (TM-0857, TM-0858, TR-0659: rebuilt by the 2026-12-25 arrow pass without a
  manifest).
- TM-0857's cover: TM-0857.0858 and February. 1990 (baseline dots on the
  800-dpi crop; all three OCR engines agree). TM-0859's cover gets the same
  reading.
- TM-1074's cover was missing its date line, July, 1991 (read at 800 dpi:
  a comma); it is set at its measured place. Figure 3's three dividers now
  stop at the frame (snapping to the copy's ink took them 1-2 px past).
- TM-0858's folios: the digit of p. 2 sat 71 px (300 dpi) right of the
  print's and p. 3's 16 px; both moved onto the scan's digit.
- TM-0859's folios: on printed pp. 1-6 the folio stood 14-22 px (300 dpi)
  right of the scan's (the page fit follows the text, not the foot), and on
  pp. 4-6 up to 12 px off in height. `\FOLOFF` in its jmac.tex places each
  on the scan's digit (re-measured: 0 px), and all gates were re-run.
- A folio-position sweep over all 17 documents (100 dpi, centre of the ink
  in the middle third of the foot) flagged 20 more pages. Read on 300-dpi
  crops: TM-1074 pp. 15, 18 and 24 are 2, 2 and 10 px off (2.4 pt at most).
  The others (TM-0798 p. 2, TM-0857, TM-1021 p. 2, TM-1159 p. 2, TR-0659,
  TR-0742, TR-0799) are not read one by one (open). TR-0742's output folio
  is set much lighter than the scan's, and p. 5's sits about 16 px right
  and 22 px low.
- Folio weight (open): the scan's folio digits print heavier than the
  body's on TM-0857, TM-0858 and TM-0859, and TM-0857's output dashes are
  thicker than the print's. That could be copier gain or a bold face; no
  font was changed on this evidence.
- Coverage is stated per document above: a "baseline written" text gate
  freezes what was read, and rows not read on a crop are named as such.

