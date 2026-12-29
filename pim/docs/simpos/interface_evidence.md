# SIMPOS interface evidence: the museum video and Mitsubishi Denki Giho 8609 (2026-12-11)

This page collects every fact about what the SIMPOS screen looked like from two held sources. It
also compares each fact with our rendering and says what was fixed. Owner, 2026-12-11, on the
SIMPOS video and Giho 8609: "should have more data of what the interface looked like".

It **adds to** what was already mined (`subsystems/notes/video.md`, `subsystems/window.md` §4,
`window_environment_plan.md` §3, `subsystems/pmacs.md`, `subsystems/librarian.md`). It repeats
an older fact only where this pass corrects it or measures it.

## 0. Sources, citation form, labels

| source | what it is | citation form |
|---|---|---|
| `nonlocal/lit/web/icot-museum-video-psi/simpos.wmv`, `esp.wmv`, `prolog.wmv` (320×240, VHS quality) | ICOT museum promotional video, SIMPOS "A00" (esp.wmv@108) | `simpos.wmv@<seconds>` |
| `nonlocal/lit/journals/mitsubishi_giho/8609.pdf` (Giho 60(9) 1986, 77 pp.) | 1-bit page scans at 300 ppi (pdfimages: jbig2, 3510×2482, rotated) | `Giho 8609 PDF p<n> (folio <f>) Fig. <m>` |
| corroboration only: `trtm/tm0153.pdf` PDF p28 Fig. 7 (2.00, Jan 1986); `ipsj/36239_IPSJ-DPS86031001.pdf` p5 (2.50, Sept 1986); FSTJ 26(1) 1990 (PSI-II, 4.2), PDF p95-97 | earlier-cited screenshots, re-read for this pass | as given |

The Giho articles read, every page as an image (2026-12-11):
- 「三菱AIワークステーション《MELCOM PSI》」, PDF p12-16 (folio 598-602): Fig. 1 (cabinet photo), Fig. 2-7 (block
  diagrams, flow charts, Table 1 benchmarks, Fig. 7 software tree) and **Fig. 8 (p16, a screen photo)**.
- 「オブジェクト指向論理形言語 Extended Selfcontained Prolog」, PDF p17-20 (folio 603-606): Fig. 1-7
  (diagrams), **Fig. 8 (p20, the `moving_window` class listing)**, **Fig. 9 and Fig. 10 (p20, two screen photos)**.
- 「エキスパートシステム構築ツール「Ext Kernel」」, PDF p21-24 (folio 607-610): **Fig. 4 and Fig. 5 (p23,
  application screens)**, Fig. 6 (p24, software diagram).

There are two "Fig. 8"s in Giho 8609. Rows elsewhere that cite "Giho 8609 Fig. 8" for the window
program mean **PDF p20 Fig. 8** (the listing); the screen photo is **PDF p16 Fig. 8**. This page
always gives the PDF page.

Labels:
- SCREENSHOT: read off a video frame or a screen photo.
- PRINTED: printed text (a listing, a caption, the article's prose).
- DERIVED: measured from a photo by a stated rule (§1).
- INFERENCE: our reading.

"Ours" means our rendering at the commit this page was written against. It was rendered with the
existing PNG paths (`docs/simpos/screens/*.png`; `psi/tutorial.py --png`). The video frames and
Giho crops are third-party. There are no stated redistribution terms (`nonlocal/LIT_MANIFEST.md`;
`tools/agent_rules.md` "Sources"), so **none is committed**. The side-by-sides are kept on disk
only, at the paths listed in §6.

## 1. Calibration (Giho 8609 PDF p20 Fig. 9, DERIVED)

Fig. 9 shows the whole screen. The ESP listing beside it (PDF p20 Fig. 8, PRINTED) creates
`moving_window` with `size(400,200), position(0,0)`, and the photo shows that window in the
top-left corner. This gives a scale.

Measured on the native 300 ppi scan, rotated upright:
- the window's left and right borders are 433 px apart, its top and bottom 213 px apart. So
  1.083 px per dot across and 1.065 px per dot down (400×200 assumed to be the outer size);
- the photographed screen is 1,300 px wide, which is **≈1,200 dots**. From the window's top to
  the band's bottom is 978 px, which is **≈914 dots**. That is TR-046's 1200×912 (1984) and
  TM-153's 1200×900, not the product's 1,280×960 (Giho 8609 PDF p13). INFERENCE: either the
  photo crops the screen, or the 2.x screen used 1200×912;
- character pitch: `?- :create(#moving_window,Win` (29 characters) is 411 px, so **13.2 dots a
  character**. Line pitch: 26 px, so **≈24 dots a text line**. Line ÷ character = **1.82**;
- the same ratio on PDF p16 Fig. 8: body lines 25.7 px apart, characters 14.0 px wide, ratio
  **1.83**. The menu rows (debugger and librarian menus) are 2.14 to 2.29 characters apart. The
  video gives about 2.0 for body text (esp.wmv@155) and 2.17 to 2.3 for menus (simpos.wmv@0,
  @130; esp.wmv@164);
- **ours**: the font test_11 is an 11×14 cell drawn at a 14-dot line pitch, so the ratio is
  **1.27**. A 1986 screen held about 91 columns × 35 lines. Ours holds 116 × 67.

INFERENCE: the 1986 default font was a ~13×24 cell. That is consistent with TM-125's
`LABEL_FONT ank_24 / kanji_24` (window.md §4.4). No 24-dot ANK font is held. The test_11 header's
first word is 0x14 = 20 (`window_environment_plan.md` §1.4). If that word is the line height,
test_11 drawn at a 20-dot pitch would give exactly 1.82. This is **open decision D1** (§5): it
is not fixed here.

## 2. The video: facts by frame

Every frame was extracted at 2 per second (`ffmpeg -vf fps=2`): simpos.wmv 333 frames,
esp.wmv 339, prolog.wmv 391. Near-duplicates were dropped (mean absolute difference > 6 kept
67, 84 and 71 frames), the rest eyed on contact sheets. Three spans were also eyed undeduped,
frame by frame: the menus (simpos.wmv@9.5-11.5, @48-56.5) and the stages of interest, which
were upscaled ×3 with lanczos (simpos.wmv@0.3, @56.6, @61.0, @117.2, @123.2, @126.2, @130.2;
esp.wmv@108.3, @109.6, @117.6, @118.6, @129.6, @133.2, @138.6, @164.2; prolog.wmv@14.2).
Footage that is not a screen (cartoons, office shots, the hardware) is listed in
`notes/video.md` §0, §7, §8 and not repeated.

| # | fact | citation | label | ours | match | fix |
|---|---|---|---|---|---|---|
| V1 | The screen background is a regular dot stipple, not plain white. Rows of dots are visible at the bottom right of the `ExtKernel` screen. Above `pmacs_1` the camera aliases the rows into fine horizontal stripes | prolog.wmv@14.2; simpos.wmv@117.2, @123.2; esp.wmv@109.6 | SCREENSHOT | plain white (0 dots) | no | §4 F4 (with G1) |
| V2 | A pop-up menu's title is **left-aligned** in its title strip, at the left border: `SYSTEM MENU`, `file_manipulator` (the create/kill pop-up), `top menu`, `Debugger Menu`, `WHICH ?`, `Select files` | simpos.wmv@10.0, @49.0, @56.6, @130.2; prolog.wmv@14.2; esp.wmv@163-167 | SCREENSHOT | centred (menu_pane.esp) | no | §4 F1 |
| V3 | The box round the item under the mouse hugs the item's text, about half a cell either side. It is not as wide as the column: `Inspector` is boxed short inside the wider `Debugger Menu` (the longest item is `From whiteboard`); `HIDE`, `edips`, `create`, `kill` the same | simpos.wmv@130.2, @117.2, @10.0, @49.0; prolog.wmv@14.2 | SCREENSHOT | the column's width less 2 dots (menu_pane.esp box/2) | no | §4 F2 |
| V4 | Items are centred in their column. The box is one item row tall | same frames | SCREENSHOT | centred; row = line + 2 | yes (centring) | — |
| V5 | A menu row is about 2.2 character widths apart. This is more open than body text (V13) | simpos.wmv@0.3 (librarian, 43.5 px a row over 19 px a character), @130.2 (56 px over 24.8 px) | DERIVED | 18 dots over 11 = 1.64 | no | open decision D1 |
| V6 | The mouse cursor over a menu is a small `×`/star mark beside or over the boxed item: right of `edips`, right of `create`, over `kill`. Over the screen and over windows it is a small arrow (white over the black `move_win`) | simpos.wmv@10.0, @49.0; prolog.wmv@14.2; esp.wmv@118.6 | SCREENSHOT | no pointer is drawn in the frame | no | open decision D3 |
| V7 | The text cursor of the window with the keyboard is a solid block (`?- █`). In `pmacs_1`, while the window manipulator's menu is up, the cursor is a **hollow** rectangle | simpos.wmv@126.2, @114; simpos.wmv@117.2 | SCREENSHOT | solid block always | no (hollow) | open decision D3 |
| V8 | Window border: one dark line, no shadow. The label strip is one text line tall with a rule under it, and the name is flush left: `debugger_1`, `librarian_1`/`_2`, `pmacs_1`, `file_manipulator_2` | simpos.wmv@0.3, @56.6, @117.2, @126.2 | SCREENSHOT | same (2-dot border, strip = font line + 2) | yes | — |
| V9 | The rubber band of `create` is a thin single-line rectangle. The new window first appears empty with only its label; its program then opens the `top menu` pop-up **inside** it | simpos.wmv@52.0-56.6 (undeduped) | SCREENSHOT | our rubber band is a 1-dot xor outline (`rubber_band.png`) | yes | — |
| V10 | Pmacs mode line: plain black text on white in a strip **between two rules** (a rule above, a rule below). It is **not** reverse video | esp.wmv@108.3, @138.6; simpos.wmv@0.3 | SCREENSHOT | reverse video (pmacs_display.esp) | no | Pmacs TODO P1 |
| V11 | Pmacs echo area: its own pane under the mode line, about two lines tall, the prompt in it: `Visit File(move_win.esp): █` | esp.wmv@108.3 | SCREENSHOT | one row directly under the mode line | no | Pmacs TODO P2 |
| V12 | Pmacs splits into two views, each with its own mode line (`…8pzl.esp.1 --0%--` above, `…me>fdd_utility.esp.1 --2%-` below) | esp.wmv@138.6 | SCREENSHOT | two views stood in (pmacs_display.esp) | yes | — |
| V13 | Body text: line pitch about 2.0 character widths | esp.wmv@155 (24 px a line over 11.6 px a character) | DERIVED | 1.27 | no | open decision D1 |
| V14 | Status band: black, across the screen bottom. `USER : demo` / `SIMPOS Version A00` at the left, in the window font (17 characters of the version line and of a mode line measure the same, 25 px each at ×3). The reverse box (`editor_wo…`) is on **row 2**, right after the version text | esp.wmv@108.3 | SCREENSHOT | box on row 1 at x = 400 | no (row) | §4 F3 |
| V15 | Multiple-select menu: each chosen item reversed in a bar that fits its own text, not the row. The items are left-aligned (the application's `fdd_utility_file_menu`); `Do it` is boxed at bottom left | esp.wmv@163-167 | SCREENSHOT | as_on_off_menu reverses the whole row (as_menu.esp) | partly | none (application menu; recorded) |
| V16 | A window with `background(W,black)`: the body and the label strip are black, the text white (`move_win`, `MELCOM PSI`) | esp.wmv@118.6 | SCREENSHOT | as_graphics/as_menu invert on black | yes | — |
| V17 | Window manipulator menu: no title strip seen; upper-case items centred; the item under the mouse boxed (`HIDE`) | simpos.wmv@117.2 | SCREENSHOT | our manipulator menu has a `WINDOWS` submenu title (`manipulator_menu.png`) | n/a (different menu) | — |
| V18 | Mode-line position field: the video's `(87,26)`, `(48,14)`, `[46-11]` were read at 320×240. Three printed 2.x screens show square brackets and a comma (G5). So the video's round brackets and hyphen are **probably misreads** | esp.wmv@108.3; simpos.wmv@0.3, @9.5 | SCREENSHOT (low resolution) | round brackets (follows the video) | no | Pmacs TODO P3 |

## 3. Giho 8609: facts by figure

### 3.1 PDF p16 (folio 602) Fig. 8 「プログラミングシステムの実行」 (the programming system running)

Transcribed, PRINTED (the photo's text):
- `debugger_1` window:
  - `?- :initialize(#eight_puzzl` / `e).`
  - `(1)0 CALL new> location_el` / `ement(loc@1:25C066,A),metho` / `d_call(A,initialize) ? step`
  - `(2)1 CALL builtin> locatio` / `n_element(loc@1:25C066,A) ?` / ` step`
  - `(2)1 EXIT builtin> locatio` / `n_element(loc@1:25C066,#eig` / `ht_puzzle) ? step`
  - `(3)1 CALL> :initialize(#ei` / `ght_puzzle) ? step`
  - `(3)1 EXIT> :initialize(#ei` / `ght_puzzle) ? █`
- its `Variable` pane (labelled, empty);
- its menu pane: `Method Step Skip Leap Fail Retry No trace`, then a rule, then `PREDICATE` (reversed) and `clause`;
- `librarian_1`:
  - menu `Check Catalogue Compile Uncompile Save Load Delete Execute` (more hidden);
  - transcript: `Catalogging "8PZL.ESP"...` / `   eight_puzzle` / `eight_puzzle end.` /
    `eight_puzzle_window auto loa` / `ed.` / `eight_puzzle_window end.` /
    `eight_puzzle_message auto lo` / `ded.` / `eight_puzzle_message end.` / `eight_puzzle_board auto loade`;
- a file list (untitled): `8WIN.ESP.1`, `8pzl_list.com.4`, `BPARSE.ESP.1`, `BUPDAT.ESP.1`, `BUPINP.ESP.1`,
  `BUPVPT.ESP.1`, `CHWIND.ESP.1`, `DGDATA.ESP.1`, `DGFDD.ESP.1`, `DGFXD.ESP.1`;
- `pmacs_1`:
  - text: `board,` / `message_window ,` / `window ;` / blank /
    `:get_board(Class,Class!board) ;` / `:get_message_window(Class,Class!message_window)` / `;` /
    `:get_window(Class,Class!window) ;` / blank / `:initialize(Class) :- ! ,` /
    `:create(Class,Program),` / `:create(#process,Process),` / `:set_sub_priority(Process,2),` /
    `:activate(Process,Program) ;` / blank / `instance`;
  - mode line `PMACS(esp)[48,17] *-1* 8PZL.ESP.7 --1%--`;
  - echo `Read: >sys>user>demo>8PZL.ESP.7`;
- status band: `USER : demo`; box `debugger_1`; box `spool`; `12 Apr 86 Saturday 11:30:23`.

| # | fact | label | ours | match | fix |
|---|---|---|---|---|---|
| G1 | The screen background is a **staggered dot stipple**. Measured on Fig. 9's scan (same pattern here): one dot every 8.6 px across, rows 8.5 px apart, alternate rows shifted half a pitch. With §1's scale that is **one dot every 8 dots, rows 8 dots apart, odd rows offset 4** (a 1-in-64 grey) | SCREENSHOT; DERIVED (pitch) | white | no | §4 F4 |
| G2 | Window border: one line, about 2 dots (2 px at 1.07 px/dot); no shadow | SCREENSHOT | 2-dot border | yes | — |
| G3 | Label strip one text line tall, a rule under it, the name flush left (`debugger_1`, `Variable`, `librarian_1`, `pmacs_1`) | SCREENSHOT | same | yes | — |
| G4 | Pmacs mode line: **plain text between two rules**, not reversed | SCREENSHOT | reversed | no | Pmacs TODO P1 |
| G5 | Mode line form `PMACS(esp)[48,17] *-1* 8PZL.ESP.7 --1%--`: square brackets, a comma, then the file name and version. No buffer-name/path pair here | SCREENSHOT | `PMACS(fundamental)(C,R) *-N* Name Path --Top--` | partly (brackets, mode) | Pmacs TODO P3 |
| G6 | Echo area: its own pane under the mode line, about three lines tall. The message is on its first line: **`Read: >sys>user>demo>8PZL.ESP.7`**, with a colon (at 300 ppi the glyph is two dots; `notes/video.md` read `Read!` at 320×240) | SCREENSHOT | one row; `Read! <path>` | no | Pmacs TODO P2, P4 |
| G7 | Debugger window with three panes: the dialogue; a labelled `Variable` pane; a menu pane of verbs, then a rule, then an on/off pair `PREDICATE` (reversed = on) / `clause` | SCREENSHOT | our debugger is the later `:-` / `> Success !!` form with a separate `Variable Window` (`simpos_debugger_4_trace.png`) | no (version VARIANT) | none: recorded as VARIANT; our debugger follows later manuals (`subsystems/debugger.md`) |
| G8 | Debugger text wraps at the window edge in the middle of a word, with no continuation mark | SCREENSHOT | our window text wraps by character too | yes | — |
| G9 | The menu pane's items are centred; row pitch 2.14 character widths | DERIVED | centred; 1.64 | partly | open decision D1 |
| G10 | Librarian transcript wording `Catalogging "8PZL.ESP"...`, `<class> auto loaded.`, `<class> end.`; a class name indented 3 under the Catalogging line | PRINTED (screen) | already in librarian.md §4.5 (`Catalogging`, `auto loaded.`) | yes | — |
| G11 | Status band: the reverse box on **row 2**, holding the selected window's **label** (`debugger_1`). A `spool` box at the **right of row 1**. The date at the right of row 2. No `SIMPOS Version` line is legible on row 2 | SCREENSHOT | box on row 1 at x = 400, holding `<class>/<n>`; no spool box | no | §4 F3 (row, spool); the name form D2 (§5), done |
| G12 | The status band is printed as a dark halftone. The video shows it black and IPSJ 36239 p5 white with a border: the print process varies | SCREENSHOT | black | yes (video) | — |
| G13 | File names carry versions in upper case (`8PZL.ESP.7`, `BPARSE.ESP.1`); `>sys>user>demo>` paths | SCREENSHOT | ours lower case, versioned | n/a (file system) | — |

### 3.2 PDF p20 (folio 606) Fig. 8 「クラス moving_window のクラス定義」 (the class listing, PRINTED)

```
class moving_window has
  nature standard_io_window ;
  :create(CLASS, Window) :-
      :create(CLASS, [size(400,200), position(0,0),
                     title("moving window")], Window),
      :activate(Window) ;
instance
  :move(Window) :-
      :select(Window),
      :putl(Window, "Input X"),
      prompt(Window),
      :gett(Window, X),
      :putl(Window, "Input Y"),
      prompt(Window),
      :gett(Window, Y),
      :set_position(Window, X, Y) ;
local
  prompt(Window) :-
      :putc(Window, #">") ;
end.
```

The article's text (PDF p19, PROSE) glosses each method: `activate`: display the window on the
screen; `select`: make it the input window; `putl`: display a string in the window; `gett`: input
from the window; `set_position`: move it; `putc`: display a character. Most of this is already
cited in window.md §2.1/§2.4. One addition: `title("moving window")` in the create list makes
the label (G15).

### 3.3 PDF p20 Fig. 9 「クラス moving_window のインスタンスの生成」 and Fig. 10 「インスタンスメソッド: move の実行によるウインドウの移動」

Transcribed, PRINTED (the photos' text):
- Fig. 9:
  - `moving window` (label) with an empty body and a cursor;
  - `debugger_1`: `?- :create(#moving_window,Win` / `dow).` / ` Window= $moving_window` / blank / `?-`;
  - its `Variable` pane: `Window`;
  - band: `USER : me`, box `moving window`, box `spool`, `17-Apr-86 Thursday 19:47:05`;
- Fig. 10:
  - the same `debugger_1`, then ` ?- :move(Window).` and a new `?-`;
  - `moving window` now at the bottom left: `Input X>100.` / blank / `Input Y>600.` / `█`;
  - band: box `moving window`, box `spool`.

| # | fact | label | ours | match | fix |
|---|---|---|---|---|---|
| G14 | The whole screen in one photo: ≈1,200 × 914 dots, the band ≈75 dots tall (80 px) | DERIVED (§1) | 1,280 × 944 screen, 80-dot band | band yes; screen size VARIANT | none (window.md §4.2 VARIANT table gains a row) |
| G15 | A `title("moving window")` create option puts the string in the label strip, spaces kept, and **the same string names the window in the status box** | PRINTED + SCREENSHOT | our box showed `<class>/<n>` | yes since D2 | D2 (§5), done |
| G16 | The debugger's answer form is ` Window= $moving_window`: a leading space, `=` with no space before it, `$` before an instance's class name. A blank line follows each answer, before the next `?-`. This answers `notes/video.md` open question 5: the glyph is `$` | SCREENSHOT | `W = $my_window;` in the Variable Window; `> Success !!` in the dialogue | no (version VARIANT) | none (debugger VARIANT, as G7) |
| G17 | `putl` then a `>` prompt with `putc`, the typed answer echoed after it (`Input X>100.`); the text cursor is a small solid block, about one character cell. So putl/2 writes its newline FIRST (`>` shares the string's line), none on the empty window (`Input X` on row 0), and the echoed RETURN ends the row (the blank row before `Input Y`) | SCREENSHOT | until 2026-12-28 the newline came after the string; block cursor | yes since 2026-12-28 | `putl_order.md` |
| G18 | `set_position` moves the whole window; the uncovered screen shows the stipple again (Fig. 10: the old top-left place is stipple) | SCREENSHOT | ours restores white | no | §4 F4 |

### 3.4 PDF p23 (folio 609) Fig. 4 「EXPRESS画面表示例」 and Fig. 5 「EXPLAIN画面表示例」 (Ext Kernel, an application)

Transcribed, PRINTED:
- Fig. 4: windows `スキーマ (ブラウザ1)`, `スキーマエディタ1` (panes `コマンド` / `スキーマ情報`; commands
  `ロード セーブ スキーマ スーパースキーマ 属性 属性値 スキーマ削除`), `ブラウザ4` (panes
  `コマンド` / `モニタ`; commands `ファイル変換 ルール拡張 コンパイル ロード・ファイル ファイル名一覧
  ルール名一覧 [selected, grey bar] ルール情報 スキーマ情報`; monitor `*** < ロード・ファイル >
  *****`, `ファイル名 > sate.`, `---- 終了 < ロード・ファイル > ----`, `*** < スキーマ名一覧 > ****`,
  bottom labels `sate.r_in` / `sate.c_in`), the `ExtKernel` menu (`スキーマエディタ ブラウザ
  エクスプレイン`), and a banner `* * * E X T K E R N E L * * *` / `(C) Copyright 1986 by
  Mitsubishi Electric Corporation` / `All rights reserved`;
- Fig. 5: `エクスプレイン1` (sub-labels `センサ異常1`, `推論過程木`, bottom label `sate`), a node tree of
  boxed Japanese labels (`init`, `電子回路チェック`, `センサチェック`, …).

| # | fact | label | ours | match | fix |
|---|---|---|---|---|---|
| G19 | Application screens show the same dot-stipple background | SCREENSHOT | white | no | §4 F4 |
| G20 | Window names follow `<program><n>` with kanji/kana labels (`ブラウザ4`, `エクスプレイン1`); labels also sit at a pane's bottom edge (`sate.r_in`) | SCREENSHOT | labels top only for windows; kanji labels drawn (kanji_16) | partly | none (application; `set_label_position` is in window.md §4.3) |
| G21 | A chosen command in an application menu is shown as a **grey (stippled) bar** over the item | SCREENSHOT | as_on_off_menu reverses (black) | no | none (application's own menu; recorded) |

### 3.5 The rest of the two articles (PRINTED, checked, no screen)
- PDF p12 Fig. 1: the cabinet. PDF p13 Fig. 2: the hardware block diagram (bitmap display, keyboard,
  mouse, printer on the I/O bus). PDF p13 prose: display **1,280×960 dots**, multiwindow (already in the
  plan §1). PDF p14-15 Fig. 3-6, Table 1: tag architecture, address translation, the microinterpreter, benchmarks.
  PDF p15 Fig. 7: the software tree (OS = kernel supervisor + I/O media system; programming system = editor,
  librarian, debugger; basic applications = font editor, document processing).
- PDF p16 prose §5.2.2: the editor is "a multi-window screen editor taking in many of EMACS's
  strengths", with comment handling for programs, English-text upper/lower-case conversion, narrowing
  the region edited, an automatic-save mode, and built-in kana-kanji conversion (romaji to kana to
  kanji, candidates chosen from a menu, whole-sentence conversion). PROSE, for pmacs.md.
- PDF p22 (Ext Kernel §3.3.1): EXPRESS creates rules "using the editor Pmacs that SIMPOS provides";
  its footnote: "SIMPOS is the operating system of MELCOM PSI". PRINTED, the name Pmacs in a product article.
- PDF p17-19 Fig. 1-7 (ESP article): concept diagrams only.

## 4. Fixes made (the window system, OURS rendering, each labelled with its evidence)

| id | change | evidence | file | pins moved (re-observed) |
|---|---|---|---|---|
| F1 | A pop-up menu's title is drawn left-aligned, 1 dot inside the border (as a window's label), not centred | V2; IPSJ 36239 p5 (`EDITOR MENU`); TM-153 PDF p28 (`network`) | `psi/standin/menu_pane.esp` | every frame with a menu open (test_espc MENU_PINS, SHOT_PINS, M10_PINS; the tutorial, papyrus, mendels, mendels_drive and kl1graph frames); the title reads moved to x+3 (test_espc `SYSTEM MENU`, `EDITOR MENU`, `Login PIMOS`, `Pimos remote login 6`, `WINDOW MANIPULATOR`, `PERMISSION`, `WINDOWS`; test_mendels `WHICH?`) |
| F2 | The box round the item under the mouse fits the item's text plus half a cell either side, not the column | V3; IPSJ 36239 p5 (`From Whiteboard`) | `psi/standin/menu_pane.esp` | the frames with an item under the mouse (test_espc MENU_PINS['boxed'], the live system_menu and editor_menu sessions) |
| F3 | Status band: the selected-window box moves to row 2, at x = 296 (Fig. 9 measures 298 ± 5 dots; Fig. 8 ≈ 300; IPSJ 36239 p5 ≈ 284). A `spool` box is drawn at the right of row 1, as in every 2.x screen | V14; G11; IPSJ 36239 p5; TM-153 PDF p28 | `psi/standin/status_band.esp` | every full frame (all frame pins and committed screens); test_espc BOX_AT and the box's FILL at (296, 972), `band()` reads row 2 from x 307 and 26 cells; test_mendels' raise diff rows 950-967 -> 972-989; the euod and fuzclust stage counts (the band's own dots) |
| F4 | The screen background: the staggered 1-in-64 dot stipple of G1, drawn on the empty screen and wherever the empty screen is drawn back | G1, G18, G19, V1; TM-153 PDF p28; IPSJ 36239 p5; FSTJ 26(1) PDF p97 Fig. 6 (PSI-II, 4.2: a fine grey stipple) | `psi/standin/save_memory.esp` (clear/5 and its stipple), `window_pane.esp` (lift_over), `coordinator_program.esp` (:goal) | every frame again: the stipple adds about 13,600 dots to a mostly empty screen. The tutorial's 29 frames were diffed dot by dot against the F1-F3 run: only stipple places differ, 30 of them cleared in one frame where the rubber band's exclusive-or outline crosses them. test_espc's M5 login count gains the stipple outside the window; the M7 under count goes 3,005 -> 3,402; the console MOVE's expected frame gains the stipple in the cleared rectangle. Scenario tests that start without the coordinator's :goal (test_tutorial TestHiddenPart, test_mendels cut_restore and cut_move) now draw the empty screen first; the ink probes in test_tutorial and test_simpos_files skip stipple dots. kl1graph clause.json's screen digest moved. The committed screens were regenerated (winshot, kl1graph, mendels, and live_* by `simpos_live.py shots`) |

No pin moved for any other reason. Each re-pinned frame was re-observed after the change.

Before and after, OURS frames (psi/tutorial.py's, before at 7090722f, after with F1-F4):
`screens/interface_1_system_menu_{before,after}.png` (the stipple, the left-aligned SYSTEM MENU title,
the band's row-2 box and `spool`) and `screens/interface_2_editor_menu_{before,after}.png` (Pmacs's
EDITOR MENU, its title left-aligned), and `screens/interface_3_hover_box_{before,after}.png` (winshot's
`menu` stage, `Login PIMOS` boxed: the column-wide box before, the text-wide box after, F2).

Tapes. MENDELS `psi/mendels_tapes/doc.json` was re-recorded live from PROMPT.pkl
(`tools/mendels_retape.py`): every exchange identical, the result's screen moved (F1-F4) and its
`where` (`simpos##as_program` @73/@69 -> @74/@6a). The `where` move is not ours: the same retape in
a 7090722f snapshot already differs in `where` alone (as_program.esp changed in the shell merge;
master's 17ba1828 re-pinned it the same way). The kl1graph `clause.json` and `console_pwd.json`
were re-recorded live on 2026-12-11 (after P1-P4 and D2), replacing the earlier hand-edited screen
digests:
- `clause.json`: COMPILED.pkl remade by `psi/kl1graph.py install ~/pim-checkpoints/PROMPT.pkl`
  (294,020,498 PIMOS instructions, 626 s, as the readme's), then `kl1graph.py live COMPILED.pkl
  --record`: 171 exchanges, all identical; 2,899,024 PIMOS instructions; the screen 138b3a7a…/
  261,557 (the replayed frame); `where` moved as MENDELS's above (as_program @73/@69 -> @74/@6a).
  The opt-in live test (`KL1GRAPH_LIVE=`) passes.
- `console_pwd.json`: `psi/fep_bridge.py live ~/pim-checkpoints/LINK.pkl --type pwd --record`
  (LINK.pkl standing in for the readme's s3_merger.pkl, which is not kept): 26 exchanges, all
  identical; 8,588,577 PIMOS instructions, as the readme's; the screen be191013…/124,883, which a
  replay of the tape now reproduces exactly (the old result was a frame from before the band's
  date).

Screens. The committed screens a test compares were regenerated with their tests. Besides those,
every committed screen whose name a driver still writes was re-rendered after P1-P4 and D2
(2026-12-11) and copied over: 115 from `--png` of tutorial (and `--t7`), papyrus, fuzclust, euod,
simpos_shell shell and debugger, knov, icotext, gog_esp, disc, utter, chal, `simpos_tools.py files`
and `librarian`, txtstrct, sum's sessions; 18 from `tutorial.py --me`, `fuzclust.py run --route
self`, `utter.py run --route repair` and `test_boot_route.py --png` (debugger_dialogue); the four
tour screens `live_*` from `tools/simpos_live.py shots` (tour.script, tour_pmacs.script); after
the CAL-in-ESP merge, `cal_esp_1`-`cal_esp_11` from `psi/cal_esp.py run --png` (each checked dot by
dot against its 2026-12-10 render: stipple, band boxes and the menu title only). These
were copied without a threshold; a few were spot-checked side by side (same state, new look).

Screens whose names the drivers no longer write (they renumbered their stages) were matched by
content: each old screen against every re-render, counting the dots that differ outside the
stipple places and the band. 39 were copied: from a match at distance 0, or for the three menu
screens (chal_1, txtstrct_1: 909 dots; utter_2: 593) the nearest re-render whose stage name agrees;
ties at distance 0 settled by the stage's name: chal_1-3, knov_1-10, papyrus_9-17 (the `manual`
route), sum_1-4, sum_8-10, txtstrct_1-6, utter_2-4, disc_6_through_ours. Re-checked after the copy
(the old file at 29d33783 against the new, same mask): every one 0 except those three menus.
`sum_2_load` and `sum_3_analysis` matched the analyzer screen at distance 0 (the old pictures show
the same state as `sum_1_analyzer`), so they hold that render. The six
`pmacs_1`-`pmacs_6` were re-made through test_pmacs.py's `feat` harness with the key sequences
pmacs.md §9 describes, their echo and mode lines read back (`Mark set` / `Narrow`, `I-search:
wor`, `Keyboard macro defined`, `Variable:`, `Package Name(user):`, `Catalogued
>sys>user>pmpsi>cnt.esp.1`).

Still in the old look (no stipple, no `spool` box); illustrations no test reads:
- `chal_4`-`chal_6`, `sum_7_extract_stop`: no re-render near them (nearest 3,800-6,100 dots);
- `utter_1_start`: a distance-0 tie between `utter_4_situation` and `utter_5_select`, neither
  named for the start, and the re-renders were removed before it was settled;
- `mendels_execute_relink`: no driver route renders it;
- `interface_{1,2,3}_*_before.png`, on purpose (the before half of each pair). The `_after`
  halves are frozen at F1-F4: they show the Pmacs mode line reversed and `Read!`, as drawn before
  P1-P4.

Injections, OBSERVED (2026-12-11, `tools/inject_run.py`, each restored by reversing the patch):
- I1 `save_memory.esp` odd_of(0, 0) -> odd_of(_, 0) (a stipple that starts on an odd row loses its
  offset): test_tutorial test_screens_as_whole_saves fails; test_espc's M5-M7 tests and
  test_mendels cut_restore/cut_move pass (their cleared rectangles are drawn back from saves).
- I2 dot_style 16#8080 -> 16#8000 (one dot in 16): test_screens_as_whole_saves,
  test_win_m5_login_screen, test_win_m6_system_menu, test_win_m7_console_move, test_win_m7_manip
  fail; test_simpos_files passes (its ink probe ignores single dots).
- I3 `status_band.esp` box_left(296) -> 400: test_win_m4_console, test_win_m5_login_screen fail.
- I4 `menu_pane.esp` title one cell right: test_euod_shown, test_win_m10_menu,
  test_win_m6_create_kill, test_win_m6_system_menu fail.
- I5 the hover box 2 dots wider: test_win_m6_system_menu fails.

Injections for P1-P4 and D2, OBSERVED (2026-12-11, `tools/inject_run.py` with the tests
test_espc `-k m10,pmacs,m4_console`, test_pmacs, test_live `-k live_pins`; all caught):
- I6 (P1) the mode line drawn `reverse` again: test_live_pins, test_narrowing, test_win_m10_cal,
  _exshow, _keys, _menu, _scroll, test_win_pmacs_live.
- I7 (P1) the two rules not drawn: test_live_pins, test_win_m10_exshow, _menu, test_win_pmacs_live.
- I8 (P2) one echo row again (Rows - 2 text rows): 24 tests, among them every test_pmacs case that
  reads the echo line or the mode line, the M10 tests, test_win_pmacs_page_and_input, _syntax.
- I9 (P3) `(C,R)` again: as I6.
- I10 (P4) `Read!` again in read_file/4: test_live_pins, test_win_m10_exshow, _keys, _menu.
- I11 (D2) the box naming `<class>/<n>` again: test_live_pins, test_win_m10_exshow, _menu,
  test_win_m4_console, test_win_pmacs_live.
- I12 (D2) pmacs_window set_title/2 without `:retitled`: test_win_pmacs_live.
- I13 (D2) retitled/2 redraws the box whatever the selection: test_win_pmacs_live.

Not re-verified: test_mendels' note that the title raise step's frames equal the whole lift's
(master 7528e34e's stand-ins) was not re-run after F3/F4; its pins were re-observed only.

## 5. Decisions (owner, 2026-12-11: "do recommended")

- **D1. Line pitch and menu row pitch: kept at 14 dots.**
  - The 1986 screens are ≈1.82 character widths a line (§1), ours 1.27.
  - Drawing test_11 at its header's 20-dot pitch would match the shape. But it cuts every
    window's rows by 30%. That changes what programs see (`get_size` in characters, scrolling,
    the tutorial's screens) as well as every pin.
  - The real cure is the 24-dot ANK font, which is not held.
- **D2. The status box's name: the window's label, as 2.x shows it. DONE (2026-12-11).**
  - `debugger_1`, `moving window` (G11, G15: SCREENSHOT Giho 8609 PDF p16 Fig. 8, PDF p20
    Fig. 9-10).
  - `coordinator.esp` boxed/1 sends the selected window's title to the new
    `status_band.esp` show_label/2. A window with no title keeps `<class>/<n>` (SCREENSHOT FSTJ
    26(1), 4.2: `editor_buffer_window/19`).
  - A retitle (`set_title/2` of pmacs_window or standard_io_window) of the selected window
    draws the box again (coordinator retitled/2), so the box and the label strip agree. No pinned
    frame moved with it: none of the scripted runs retitles the selected window (Pmacs keeps
    the window's title when it visits a file). test_win_pmacs_live retitles the selected Pmacs
    window (`boot` -> `notes`, box and label strip) and a pmacs_window and a standard_io_window
    not selected (box unchanged); the positive case covers the pmacs_window caller only.
- **D3. Pointer and focus look: not drawn for now.**
  - A drawn mouse cursor (an arrow; a `×` over menus, V6) and the hollow text cursor of a window
    without the keyboard (V7) are both SCREENSHOT.
  - Neither is drawn in our frames. Drawing either changes every pin taken with the mouse on the
    screen.

## 6. Pmacs (done 2026-12-11, after the "Pmacs feature set" merge, dd1c3fd4)

Each is drawn as the 2.x prints show it (SCREENSHOT, the cited pages, each labelled so in the
`.esp` comment). Every Pmacs frame pin moved with them and was re-observed (test_espc's M10 and
Pmacs tests, test_pmacs, test_live, test_tutorial, test_tutorial_me, the winshot screens); the
injections are I6-I10 (§4). The text rows lose one to the echo area: exshow's window is 99 x 45
text cells (46 before), its first shown line after 50 RETURNs 6 (5 before).

| id | change | evidence | file |
|---|---|---|---|
| P1 | The mode line drawn as plain text in a strip with a 1-dot rule above and below, **not reversed**. window.md §2.11's "a reverse mode line" is a misreading: none of the five screens shows it reversed | Giho 8609 PDF p16 Fig. 8; IPSJ 36239 p5 (`PMACS(esp)[65,26] demo i3psi7::>sys>user>hiroyuki>demo.esp --74%--`, plain, boxed by rules); TM-153 PDF p28 (`EDIPS(string)[53,15] >sys>user>graphic>escher.esp`, plain); esp.wmv@108.3, @138.6 | `pmacs_display.esp` mode_line/8 draws it `copy`; rules/2 draws the two rules on the last dot row of the row above and of its own row (test_11's 14-dot rows have no blank row above the capitals; the last row holds only descenders), redrawn at every redisplay |
| P2 | The echo area as its own pane below the mode line's lower rule, 2 to 3 lines tall, the message on its first line | Giho 8609 PDF p16 Fig. 8 (≈3 lines); IPSJ 36239 p5 (≈3 lines, empty); TM-153 PDF p28 (`ARG>` / `ARG>`, 2 lines); esp.wmv@108.3 (≈2 lines) | `pmacs_display.esp` text_rows/3: Rows - 3 text rows, the echo area two rows (status off: one, as before) |
| P3 | The position field in square brackets with a comma, `[C,R]`, as 2.x prints it | Giho 8609 PDF p16 (`[48,17]`); IPSJ 36239 p5 (`[65,26]`); TM-153 PDF p28 (`[53,15]`); against the video's `(87,26)` at 320×240 (V18) | `pmacs_display.esp` |
| P4 | The read message `Read: <path>` with a colon, not `Read! <path>` | Giho 8609 PDF p16 Fig. 8 (300 ppi); against esp.wmv@133 (1 fps, "moderate legibility", `notes/video.md` §5) | `standard_editor.esp` (the three `Read: ` messages) |

## 7. Scratch (not committed; third-party frames and crops)

The scratch root is
`/private/tmp/claude-501/-Users-npe-src-living-computing-pim/d9ffc979-3e94-468e-8e1b-bc112b045b1c/scratchpad/ie/`.
Under it:
- `frames/{simpos,esp,prolog}/f%04d.png`: 2 fps, frame n at (n-1)/2 s;
- `sheets/`: deduped contact sheets;
- `zoom/`: ×3 frames and montages;
- `giho/`: the native 300 ppi scans (`nat-000.png` p16, `p20n.png`, `p23n.png`), `f8n.png` (Fig. 8),
  `fig9n.png`, `fig4.png`, `fig5.png`, and the measured crops (`band9z.png`, `z_echo.png`, `z9dbg.png`);
- `sbs/`: the side-by-sides of a source frame next to ours.

The extraction recipe:
- frames: `ffmpeg -i X.wmv -vf fps=2 f%04d.png`;
- Giho scans: `pdfimages -f N -l N -png 8609.pdf nat`, then `magick nat-000.png -rotate 90`.
