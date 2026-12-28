# SIMPOS putl/2: where the newline goes (2026-12-28)

Owner decision 2026-12-28 ("do recommended"): putl/2 writes the NEWLINE FIRST,
then the string, and leaves the cursor at the end of it, unless a census of the
held uses finds a contradiction. This page is that census and what it changed.

**Result.** The printed screen decides it. The census agrees: 162 held uses fit
newline-first, 3 read better newline-after, and none breaks under newline-first.
The rule taken is newline first, **none while the window is empty**. The second
half comes from the photo (§1). Stand-ins changed: `standard_io_window` (top
window, the early-text replay, the reshape redraw, the inferior form through the
new `inferior_io_form` `putl_line/2`) and `pmacs_window`. `standard_io_buffer`
and the `standard_output_file` model already wrote the newline before the line
(psi/mendels_simpos.py, decision 2026-11-30).

## 1. The printed screen (SCREENSHOT, PRINTED program)

Mitsubishi Denki Giho 8609, PDF p20 (folio 606). Fig. 8 prints the program and
Figs. 9-10 are photos (read at 500 dpi, crops not committed, third-party):

- Fig. 8, `moving_window` (nature `standard_io_window`), `:move/1`:
  `:putl(W,"Input X"), prompt(W), :gett(W,X), :putl(W,"Input Y"), prompt(W),
  :gett(W,Y)`, where `prompt/1` is `:putc(W,#">")`.
- Fig. 9, the window just made: empty, cursor at row 0, column 0.
- Fig. 10, after `:move(Window).`: row 0 `Input X>100.`, row 1 blank, row 2
  `Input Y>600.`, cursor at column 0 of row 3.

| reading | row 0 | `>` on the string's line | blank row 1 | fits |
|---|---|---|---|---|
| newline after the string | `Input X` | no (`>100.` on row 1) | no | **no** |
| newline first, always | blank | yes | yes | **no** (row 0 would be blank) |
| newline first unless at column 0 | `Input X>100.` | yes | no (the echoed RETURN left column 0) | **no** |
| newline first unless the window is empty | `Input X>100.` | yes | yes | **yes** |

So: newline first, none on an empty window. The echoed RETURN of gett/2 is what
ends row 0, which the stand-in already did. "Empty" is taken as the cursor at
home: after create, clear/1, or move_cursor to 0,0. That is INFERENCE; the
photo shows only the freshly made case. It matches `standard_io_buffer`'s "none
on an empty buffer". (`debugger_1` in the same photos begins at row 1; that is
the debugger's own layout, not putl/2.)

window.md §2.4's "write the string, then a newline" cited this page as PRINTED.
That was a misreading: Fig. 8 is only the program, and the photo shows the
opposite order. Relabelled.

## 1a. A held printed session (KNOWN-PLAINTEXT)

CHAL's README (IFS No.15, held) prints its session. The layout is
`?- ['meeting.cal'].` with the input on the prompt's line, then
`"meeting.cal" is generated.`, a blank line, ` yes`, a blank line, `?- ...`.
After each solution it shows `solutionend`, a blank line, `  1011msec`, a blank
line, ` yes`. Newline-after gave the input on the next line and one blank line
fewer before ` yes`; these were listed differences (psi/readme/chal.md).
Newline-first gives the README's layout line for line (psi/test_chal.py
test_listed_differences, 2026-12-28).

## 2. The census (HELD USAGE)

Inputs: every archive under `docs/nonlocal` (IFS, pimos, cmu, ...), read in
memory. Each text member holding `putl` was decoded (JIS / Shift-JIS / EUC) by
`putl_census/dump.py`, and the ESP classes were read by `putl_census/census.py`.
That script splits each class into depth-0 `;` items and lists each clause's
`:sel(` calls with the receiver text, the previous call and the next call on the
same receiver. `classify2.py` sorts them, and `verdict.py` applies the hand
verdicts and writes `putl_census/discriminating.tsv` (242 rows, each site with
its neighbours).

To rerun: `python3 -I dump.py <nonlocal> SRC; census.py SRC c.tsv; classify2.py c.tsv SRC c3.tsv; verdict.py c3.tsv d.tsv`.

Scope:
- 2,731 `:putl(` calls were found, 1,977 of them putl/2. After merging identical
  contexts there are 1,339 distinct putl/2 contexts in SIMPOS ESP (IFS
  `*/simpos`, `exper-apps/pimos` FEP programs, pimos `src_util`) and 315 in CESP
  (Unix ports, counted apart).
- window.md's 428 is the class-resolved subset of the 15-program corpus:
  standard_io_window 220, standard_io_buffer 56, standard_output_file 98,
  pmacs_window 39, cal_window 15.
- Receivers are not class-resolved per site here. Buffer receivers (a
  `create(#standard_io_buffer,..,V)` or `reset(V)` in the file, or the
  `putl(B,S), putb(B,". ")` conversion) are set apart as neutral. The
  discriminating rows were read by hand in context.

| class (SIMPOS, distinct contexts) | n | fits first | fits after | neutral |
|---|---|---|---|---|
| buffer (term conversion) | 202 | | | 202 |
| `putl(W,"")` | 141 | | | 141 |
| putl next to putl / nothing on the receiver | 776 | | | 776 |
| string ends in a label mark, next a write (`"Lnogood="`, then putt) | 64 | 64 | | |
| string ends in a prompt mark, next a read (`"File name ? "`, then getl) | 55 | 55 (weak) | | |
| next a read, no mark | 53 | 2 | 1 | 50 |
| next an inline write, no mark (hand) | 19 | 17 | | 2 |
| previous an inline write (hand) | 29 | 24 | 2 | 3 |
| **total** | 1,339 | **162** | **3** | 1,174 |

CESP: 8 fit first, none after, 307 neutral.

**Strong fits, newline-first** (each is wrong or garbled newline-after):
- sum `src/atrdisp.wkm:13-21`, `obj_disp.wkm:14-19`, `atrval_disp.wkm:48-57`: a
  label padded to a column, then `putb` of the value (`"  概念名    "` + name), a
  two-column table. `atrobj_src.wkm:47-50`: `putl("  "), putt(Gatom)` indents
  the value under its heading.
- sum `tree.wkm:40-45`: the tree's `┃`/`┣` drawn by `putl("  ┃")` then `putb`
  on the same row.
- colodex `co-LODEX/FEP/demo.esp:129-141, 230-234`: `putl(" area = "), putt(Area)`
  and `putl("area := "), putt(CArea), putl("time := same")`
  (psi/readme/colodex.md reported the breaks "one step late").
- papyrus `UTILITY/tex_write.esp.1:383-387`: `putb("}%arg meaning"), putl("{")`.
  Newline-after would put the `{` inside the TeX comment. Also :89-93 builds
  `\nature` + putc of a letter as one control word.
- kappa2 `pm/pm_io.esp:84-89` (`input :`/`output:` label + putt),
  `tgt/TGTWIN.ESP:46-79` (`"Loading To Table  : "` + putb),
  `bck/BCKCMN.ESP:553-556`; knov `system/sol.esp:34-38`, `int.esp:126-141`;
  euod `BUP/bup.esp:1920-1930` (generated code, indented continuation);
  cbcdss `data_flow.esp:142-164`, `function.esp:102-111` (`*** WARNING ***`
  then the message), `adviser.esp:484, 516` (a phrase, then its particle by
  putt), `hierarchy.esp:187-193`; gpsstap `pSaveLoad.esp:209-214`;
  fuzclust/kl1graph `get_obj.grape:122` (as Giho: `putl(Msg), putc(#">")`).
- kappa2 `itr/ITRERI.ESP:156` and `:192` (pmacs_window) write `\n` and ten
  blanks with putf before a value under a putl/2 heading. That is the
  cursor-at-end-of-line convention.
- argus `if_util.esp:1945-1959`: the program's own `io_line` putl/2 writes the
  string at the cursor with no newline, the cursor left at its end.

**The three that read better newline-after** (cosmetic; text still all shown):
- cbcdss `load.esp:55-57` (a `message_win`, `as_standard_io_window`):
  `clear, putt(OldTerm), putl("までしか、読み込めませんでした。")`. The sentence
  continues the term ("could read only up to OldTerm"). Newline-first breaks it
  after OldTerm.
- kappa2 `itr/ITRERI.ESP:144, 150`: `putf("\n\.10b"), putl(Supplement)`. The
  ten-blank indent is stranded on its own row newline-first. The sibling clause
  `:156` (`putt`) and `:192` fit newline-first, so the program disagrees with
  itself.

None of these changes what a program reads or does. None is a printed screen.
They do not outweigh the photo, so the change was made (the brief's stop rule
was for a contradiction; these are recorded as minority readings).

**First write after clear/1** (the empty-window rule): 10 held sites write putl
first after `clear` (kappa2 `pb/inwin.esp:416`, disc `demo_menu.esp:67`,
cbcdss `message_w.esp:33` guidance/2, `special_i.esp:785`, gpsstap
`pSaveLoad.esp:85-195` ×6). Newline-first with no empty rule would leave each
one's first row blank. The rule keeps it on row 0, as Fig. 10 does.

**Positioned prompts.** kappa2 `dbi/DBIWD.ESP:274-276`: `move_cursor(W,0,10),
putl(W," Will you initialize (yes/no/abort) ? "), getl`. The prompt is on row
11 newline-first, and the answer on row 11 newline-after. Neither keeps both on
row 10, so this site is neutral. argus `if_window.esp:496, 723` go to its own
`io_line` (neutral).

## 3. What changed (2026-12-28)

- `psi/standin/standard_io_window.esp` putl/2: `line_broken/1` (a newline unless
  the pane's cursor is home), then the string. It is used for the drawn window,
  the early-text replay (`early_lines`) and the reshape redraw (`put_lines`).
  The inferior form and its replay (`rewritten`) call `inferior_io_form`
  `putl_line/2` (newline first unless home, then write_line). `put_line/2`
  (MENDELS's titles) is unchanged. putl/1 stays putl/2 of `""`, so it writes no
  newline on an empty window (INFERENCE).
- `psi/standin/pmacs_window.esp` putl/2: key#lf unless the point is at the
  buffer's start, then the string through written/2, which keeps `output_end`.
  So getl/2 after a putl/2 prompt reads only the user's text. putl/1 is putl/2
  of `""`.
- OURS windows that keep the old order, because their printed look was
  written for it: `debugger_window` (and so the coordinator demo's
  `e_window`, the debugger's dialogue of TM-134 p68/p71: `> Success !!`,
  then a blank line, then `:- `), and SAM's `sam_window` (the reconstructed
  listener's layout). Each has its own putl/2 with a cut. Without the cut,
  the inherited standard_io_window putl/2 is tried as an alternative on
  backtracking and writes a second newline (OBSERVED: test_coordinator
  test_kill_and_end lost the `exit` line).
- Held programs that moved (re-pinned, each a legitimate change):
  - CHAL: README layout matched (§1a).
  - CAL: `msec` and ` yes` are on separate lines, as in users_manual.tex
    ch. 7's printed session.
  - colodex: `area := MAX` / `time := MAX`, no longer one step late.
  - The pimfep login requester: `Enter FEP node name--------->local`, the
    answer on the prompt's line, a blank line before the next prompt, as in
    Fig. 10.
  - papyrus, GRAPE, CONSORT, HELIC-II, KAPPA-P, MENDELS: cursor and
    line-break positions.
  - TXTSTRCT: str_dsp.esp's `putf` + `putl(Pmacs,"")` is the same in either
    order; the window tests were rewritten to the held pattern.
- Not changed: `virtual_printer` and `standard_output_text_buffer_accessor`
  (OURS, not windows: a spool file and a text buffer; open item), and the
  observer log in `psi/tcpip.py` (`wrote`, not a screen).

## 4. Injections, OBSERVED (2026-12-28, tools/inject_run.py tools/injections/putl_order.json, 3/3 caught)

The tests run: test_chal, test_cal_esp, test_txtstrct, test_colodex, test_boot_route.

- **window_newline_after** (standard_io_window putl/2 back to the line, then
  the newline) fails test_step3o_dialogue (the pimfep requester's frame).
- **window_newline_on_empty** (a newline even on an empty window) fails
  test_step3o_dialogue.
- **pmacs_newline_after** (pmacs_window putl/2 back to newline-after) fails
  test_alg2, test_commands, test_fig_1_goal, test_fig_2_prompt,
  test_retrieve_answers_no, test_solver_smplx (CAL); test_listed_differences
  (CHAL, its README's layout); test_frames_as_before and
  test_output_goes_to_the_point (TXTSTRCT); test_screens (colodex).

CAL's and CHAL's windows are pmacs windows. The full suite's screen pins
(test_espc Window, test_mendels*, test_live) also cover the
standard_io_window order. They were not part of this run.
