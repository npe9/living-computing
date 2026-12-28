# Pmacs: the editor reconstructed from the held manuals and call sites

Status 2026-11-27; the documented feature set, §9, 2026-12-11; 21 of 21 since 2026-12-12 (kana-kanji conversion, the mark drawn). SIMPOS's Pmacs editor is lost: no source, no binary,
and the SIMPOS User's and Operating Manuals, which would describe it, are
**not held**. This file gathers what the held manuals and the held
programs say about Pmacs, and specifies the stand-ins built from it
(`psi/standin/standard_editor.esp`, `pmacs_window.esp`,
`pmacs_display.esp`, `editor_text_buffer.esp`,
`editor_command_interpreter.esp`; `pmacs_standard_editor.esp` inherits
all of it). It extends window.md §2.11 and §5.2, which list the classes,
the screen form and the binding forms.

## 0. Labels

Every behaviour below carries one of three labels (the owner's rule of
2026-11-27, `pim/tools/agent_rules.md`):

- **RECONSTRUCTED-FROM-MANUAL**: a held manual states it. The file and
  page or line are cited.
- **INFERENCE**: not stated anywhere held. It is inferred from held call
  sites, or from Emacs: the ESP manual says Pmacs is "based on Emacs"
  (§1), and that licenses Emacs semantics only as inference, written
  "INFERENCE (Emacs analogy)".
- **OURS**: a modelling choice with no source (names of helper
  selectors, echo-line words, the data layout).

The selectors are graded too. **HELD** means held ICOT code sends the
selector (the call site is cited). **OURS** means the selector exists only
for a binding or a helper. In the stand-in files each method's comment
block carries `INTERPOLATED (selector HELD|OURS, body ...)`
(test_methods_labelled), and it cites the section of this file.
`test_pmacs_methods_labelled` checks two things for every stand-in method
that cites this file: that one of the three labels is present, and that
the selector is named in the table in §5.

## 1. Sources, by weight

| source | where | what it gives |
|---|---|---|
| ESP manual, overview | ESPtex `overview-e.tex:1347-1358`, PDF p25 | Pmacs is "an editor based on Emacs". Pmacs windows are the text I/O windows. "The system manages the text buffer of each Pmacs window consistently": strings are operated on by programs, and "text data can be exchanged between windows or programs in the same way as Pmacs" |
| PIMOS manual (English) | `man15`, PDF p72, p75 | a window is created with a buffer name. `select_buffer` selects a window's text buffer by name and creates it when it is missing |
| | PDF p73 | opening an existing file in write mode makes "the file with the same name ... in higher version" |
| | PDF p76 | `clear` and `get_buffer_name`. A deactivated window keeps its image |
| | PDF p91 | a window's title is "not the text buffer name of the PMACS" |
| | PDF p164 | `:create(#pmacs_window,[size,position,title],W)`, putl, flash |
| PIMOS manual (Japanese) | `man30.j.ps` | three hits, parallel to man15's |
| KWIC manual (IFS application `kwic-esp`, doc/) | `kwod.tex:184`, `:211-260` (index p38) | scrolling "by the pmacs commands", "conforming to SIMPOS-pmacs's cursor movement commands": **ctrl-N / ctrl-P one line, ctrl-V one page forward, meta-V one page back** |
| | `kwike.tex:37` | "it is a pmacs window, its basic operation conforms to pmacs" |
| | `kwme.tex:245-249`, `:372-376`; `kwikm.tex:36` | ctrl-X ctrl-Z ends the editor |
| | `kwiks.tex:62-64` | a pmacs window with a history. ctrl-C ctrl-H or a right click opens the help menu |
| | `kwman.tex:15-40` | the ctrl-/meta- key notation. meta-O cycles child windows |
| KWIC class manual (`kwic-esp-002` doc) | `classSpec.IO2:2805-2960` | the class pmcSTDeditor (nature standard_editor). `command(Inst,A,B)` "assigns a command to a key; called from the editor object", where A is a key or mouse code and B an atom. `control_c` is "the same as command/3". It cites a lost section, "エディタ説明書/PMACSのカスタマイズ/プログラムによる拡張・変更機能" (Editor manual / PMACS customization / extension by program) |
| | `classSpec.doc:1317-1318` | markers drawn "like pmacs's input start point" and "like pmacs's mark": **Pmacs has a mark, and shows it** |
| IPSJ 114007 | `docs/nonlocal/lit/ipsj/114007_KJ00001330813.pdf`, notes `notes/ipsj.md:226-236` | over 100 commands (by character, word, line and page; comments, case, paren matching, narrowing, auto-save). A buffer pool reached by name. A gap buffer (PRINTED, Fig. 2). Program macros by subclassing the editor object. Keyboard macros. State variables (§9) |
| CIL manual (2026-12-11) | `cil.tar.gz` `man/editor.tex:60-127`, :268 | a printed PMACS command list: moves, region, kill and yank, two windows, incremental search, files, exit; `M-x set_size` (§9.1) |
| primer | `primer25.tex:86` | "Edit ... using the PMACS editor" |
| chal INSTALL | `chal/INSTALL:5-11` | "Invoke pmacs", `M-x set_package` (`Package Name(user):`), `M-x catalogue_and_save` |
| screenshots | window.md §2.11 | the mode line, the echo line (`Find File:`, `Read: <path>` (P4)), the EDITOR MENU |
| screenshots, 2026-12-11 pass | `../interface_evidence.md` §2, §3.1, §6 | the mode line plain between rules (not reversed), `[C,R]`, a 2-3 line echo pane, `Read: <path>`: P1-P4, drawn so since 2026-12-11 (pmacs_display.esp, standard_editor.esp) |

**Where they are held** (under `docs/nonlocal/`, the files on disk and their rows and
checksums in `IFS_MANIFEST.md` and `LIT_MANIFEST.md`; nothing new is committed):
- ESP manual: `ifs/manuals/esp/ESPtex.tar.Z` (overview-e.tex);
- PIMOS manuals: `ifs/manuals/pimos/man15.ps.Z`, `man30.j.ps.Z` and `primer25.tex.Z`;
- KWIC: `ifs/natural-lang/simpos/kwic-esp.tar.Z` (doc/kw*.tex) and `kwic-esp-002.tar.Z`
  (doc/classSpec.*);
- the programs: papyrus `ifs/solver-prover/simpos/papyrus.tar.Z` (source.tar, demo/EDITOR/);
  cil `ifs/natural-lang/simpos/cil.tar.gz`; kappa2 `ifs/kbms-clp/simpos/kappa2.tar.Z`; cal
  `ifs/kbms-clp/simpos/cal-esp.tar.Z`; chal `ifs/kbms-clp/simpos/chal.tar.Z`; disc
  `ifs/natural-lang/simpos/disc.tar.Z`;
- IPSJ 114007: `lit/ipsj/114007_KJ00001330813.pdf`.

The tests read the three papyrus members in memory (`psi/held.py` MEMBERS
my_syntax, my_delete, my_point).

The manuals carrying most of the weight are the KWIC manual (kwod.tex,
index p38: the page and line commands; classSpec.IO2: the binding
protocol; classSpec.doc: the mark), the ESP manual overview (PDF p25: Emacs
basis, shared text), and PIMOS man15 (PDF p72, p75, p91: named buffers).

## 2. The held call sites the stand-ins serve

| program (IFS source) | site | sends |
|---|---|---|
| papyrus `demo/EDITOR/my_syntax.esp.1` | :22-41 | goto_beginning/1, mark/1; then N times exchange_point/1, backward_character/1 twice (the second inside a failure-catching try), next_term/1; then exception/2 `illegal syntax` |
| papyrus `my_delete.esp.1` | :48 | push_to_yank(Editor,String,forward) after see_position/4. `:control_c(Editor,#"d",delete_proof)` |
| papyrus `my_point.esp.1` | :14-73 | `:command(Editor,mouse#l,goal_with_mouse)`: cursor_with_mouse/1, current_buffer/2, current_position/2. show_menu/1 |
| papyrus `my_changer.esp.1` | :110 | mark/1 after move_to/2 |
| papyrus `my_load.esp.1` | :243, :262 | select_buffer/2, exception/2, find_file/2 |
| papyrus `rule_editor.esp.1` | :30 | an empty two_windows/1 override |
| papyrus `my_search` | | insert(Editor,#"S") |
| cil `src/ds_edt.esp` | :760 | write_file(Editor,Buffer,Name,Pathname), then set_file_name(Buffer,Pathname) |
| | :767 | read_with_prompt(Window,[Prompt,"(",Default,"):"],Answer). An Answer of "" means the default |
| | :915 | find_file(Editor,Item) |
| | :1035-1049 | get_activate_window_count(Window,N). N == 1 gives two_windows(Editor), otherwise exchange_window(Window) |
| kappa2 `user_if/pb/inwin.esp` | :298 | mark/1, putf, goto_beginning/1, getl, set_input_position/1 |
| kappa2 `user_if/pb/typewin.esp` | :303-327 | clear_input/1, clear_buffer, move_to_first, reset_modify_flag (pb_type_editor_dummy, nature standard_editor) |
| kappa2 `utility/rep/REPINDEX.ESP` | :392, :443, :495; REPDB :107, :132; REPRECORD :103 | clear_input/1 |
| cal2.12 / chal `cal_pmacs.esp` | run/4 | set_input_buffer, get_interpreter, get_editor, goto_beginning, set_input_position, activate, command_interpret, deactivate, current_buffer. All were stood in at window M10 (test_win_m10_cal), so cal_pmacs exercises none of the methods added here |

## 3. Bindings

### 3.1 The protocol

RECONSTRUCTED-FROM-MANUAL (KWIC classSpec.IO2:2840-2870). An editor's
bindings are its instance clauses `:command(Editor, Input, Method)`.
Input is a key code or a mouse code (`mouse#l`), or an atom (a menu
item's value). Method is an atom, sent to the editor. `:control_c/3` is
the same, after C-c. The control_x table after C-x has the same form
(HELD, cal-esp dedit.esp:120). A subclass's clauses come before the
inherited ones (TM-388 §3.4), so a held program's binding wins
(test_win_m10_cal, test_win_pmacs_delete).

### 3.2 The default table (gap G6)

The default table is not held. The table in the stand-in is:

| keys | method | label |
|---|---|---|
| C-f C-b C-n C-p C-a C-e C-d C-k DEL, arrows, C-x C-s, C-x C-z, C-x C-b, C-x b, mouse#r | (window M10) | OURS, window.md §5.2. C-n, C-p and C-x C-z also RECONSTRUCTED-FROM-MANUAL (KWIC kwod.tex, kwme.tex) |
| C-v | view_next_screen | RECONSTRUCTED-FROM-MANUAL (KWIC kwod.tex:229-238) |
| ESC v | view_previous_screen | RECONSTRUCTED-FROM-MANUAL that meta-V pages back. ESC as meta is OURS (§3.3) |
| C-@ | mark | INFERENCE (Emacs analogy) |
| C-w, ESC w, C-y | kill_region, copy_region, yank | INFERENCE (Emacs analogy) |
| C-x C-x | exchange_point | INFERENCE (Emacs analogy) |
| C-x C-f, C-x C-w | find_file/1, write_file/1 | INFERENCE (Emacs analogy). The prompt `Find File:` is a SCREENSHOT (esp.wmv) |
| C-x 2, C-x 1, C-x o | two_windows, one_window, other_window | INFERENCE (Emacs analogy) |
| mouse#l | cursor_with_mouse | OURS. The first click on a window selects it. A click on the window already selected feeds it mouse#l, then selects it again as before (coordinator.esp). Every editor inherits this binding, pimfep's pimos_window_editor among them, so a second click in the PIMOS console moves its point too. That is intended, as in Emacs; tour.script and tour_pmacs.script replay to the same frames as before |

### 3.3 Meta

The KWIC manual writes meta- keys (kwman.tex:15-40: meta-V, meta-O). The
PSI keyboard's meta key, if it has one, is not held. The stand-in reads
ESC as a prefix into the table `:escape/3`, as Emacs does (OURS).

## 4. Semantics

### 4.1 Buffers and windows

Covered at window M10: named buffers in a pool, select_buffer/2 (makes
the buffer when it is missing; man15 p72, p75), the mode line and the echo
line (window.md §2.11).

Live fault (g), 2026-12-14, and the owner's decision of the same day:
ONE pool. IPSJ 114007 §3 and Fig. 1 (PROSE, p409) register every buffer
Pmacs handles in the buffer pool, reachable by name from any SIMPOS
process. Several Pmacs processes may edit one buffer, and one Pmacs may
edit several. Fig. 1's caption: "Pmacs can select and edit any buffer
registered in the buffer pool. The same holds for user processes". So
every editor's buffer commands (select_buffer/1, list_buffers/1,
save_all_files/1, find_file/2) use the system's pool, the class
`#editor_text_buffer` (`standard_editor` buffer_pool/2, THE POOL).

Each new Pmacs gets a first buffer of its own under a fresh name
(pmacs.esp first_buffer/1): `main` when it is free, else the first of
`main_2`, `main_3`, ... not taken. The first Pmacs's buffer is therefore
`*-1* main`, as the tutorial pins. LABEL: `main` OURS; the fresh names
INFERENCE. No held source names a second Pmacs's buffer; Fig. 1 only
draws Pmacs-1..N beside バッファ-1..N.

An exited Pmacs's buffer stays in the pool. A new Pmacs does not show it,
but List Buffers and select reach it. Before the fault was found, a taken
`main` was looked up and visited, so every Pmacs window showed one text
and an exited Pmacs's text came back in the next. The owner's decision
replaced a pool per Pmacs program (branch of 2026-12-14, merged as
36fbf0d3), so the FINDING recorded with it is resolved. The kill store
(§4.3) is shared, as before.

### 4.2 The mark

RECONSTRUCTED-FROM-MANUAL that Pmacs has a mark (KWIC classSpec.doc:1318).
INFERENCE (Emacs analogy) for everything else:
- mark/1 sets the mark at the point and echoes `Mark set` (Emacs's
  words).
- exchange_point/1 swaps the point and the mark. It fails when no mark
  is set.
- The mark is a buffer position, kept inside the text (`editor_text_buffer` set_mark/1, set_mark_at/2,
  get_mark/2, all OURS selectors).

**Drawn since 2026-12-12 (owner decision 2, decided):** the mark is drawn
as the marked character's cell in reverse video. This is INFERENCE, from
three pieces of evidence:
- KWIC classSpec.doc:1317-1318 draws markers "like pmacs's mark" and
  "like pmacs's input start point", stored as cwi character-attribute
  bits 21-22;
- the window system has a `reverse` marker kind;
- SIMPOS uses reverse video for what is selected.

The input start point is drawn the same way (`editor_text_buffer`
input_start, set in word-processor mode, §9.2 row J). The drawing is
cell-addressed: the mark is a buffer position, drawn on whichever cell
holds it, so it scrolls with the text, and it is not drawn when its line
is off the screen or past the text's width. Where the mark or the input
start shares the cursor's cell, only the block cursor shows (INFERENCE).
The cells show while the window shows its cursor (the selected window,
OURS). In two views, only the active view shows them (OURS).

Where it is done:
- `pmacs_display.esp` THE MARK finds the cells at each redisplay;
- `window_pane.esp` `set_marks/2` keeps them and draws them by
  exclusive_or. Every drawing method takes them off and puts them back
  with the block cursor, so a row drawn again keeps them.

The tests are `psi/test_pmacs_kanji.py` test_mark_drawn,
test_mark_exchange, test_mark_same_cell and test_mark_scroll, and
test_romaji_typed for the input start. The pins this moved are listed in
§9.4.

### 4.3 The yank buffer

INFERENCE that killed text is one store, shared by every editor. The ESP
overview (PDF p25) says text "can be exchanged between windows or
programs in the same way as Pmacs", through the text buffers the system
manages. It does not mention a kill store, so sharing one is inferred
from that sentence and from Emacs's single kill ring. The stand-in keeps
the store in a class slot of standard_editor, newest first (OURS). No
test yanks in one window what another killed.
- push_to_yank/3 (HELD, my_delete :48) makes String the newest entry.
  Direction is `forward` or `backward` (INFERENCE: Emacs's kill-append
  direction). In the stand-in it changes nothing, and any other direction
  fails.
- kill_line/1 (C-k), kill_region/1 (C-w) and copy_region/1 (ESC w) push
  through push_to_yank/3 with direction forward.
- yank/1 (C-y) inserts the newest entry at the point, leaves the mark
  before it and the point after it, and fails when nothing has been
  killed. INFERENCE.

**Gaps:**
- Consecutive kills do not append, as Emacs's do.
- There is no yank-pop.
- The held named yank buffers (`editor_yank_buffer`, cil ds_bep.esp:2312)
  are a separate store and are not stood in.

### 4.4 next_term

HELD selector (my_syntax :36). Its meaning is INFERENCE, from that one
call site. The loop there is "N times: exchange_point, two
backward_character, next_term", followed by exception/2 at the result.
The only model found under which each pass advances one term is Emacs's
mark-defun applied to ESP terms:
- next_term/1 finds the first term-ending period strictly after the
  point.
- It moves the point to that term's start (past the layout and the
  comments before it), and sets the mark at its end (just after the
  period).
- It fails when no term follows.

A term-ending period is a `.` outside comments (`%` to the end of the
line) and outside quotes, followed by layout or the end of the text
(editor_text_buffer term_region/3, OURS). The model is checked on
`a :- b.` / `c :- d.` / `e.` (§6): for N = 1, 2, 3 the point is left at
the start of term N.

**Gaps:**
- A period inside `/* */` comments, and `0'.` character codes, are not
  recognised.
- The real next_term may move by parse rather than by text.

### 4.5 Prompts

read_with_prompt/3 (HELD selector on the window, cil ds_edt :767). The
parts of the prompt are concatenated and shown in the echo line with the
text typed so far.
- RETURN ends the answer.
- C-g echoes `Quit` and fails.
- BS and DEL rub out a character.

INFERENCE (Emacs's minibuffer); the words are OURS. The caller handles an
empty answer as its default (ds_edt :767).

### 4.6 Paging and the mouse

RECONSTRUCTED-FROM-MANUAL (KWIC kwod.tex:211-238): C-v moves one page
forward and meta-V one page back. The page is the view's text rows
("the range shown"), and the point moves to the new page.
- view_next_screen/1 fails at the end of the text.
- view_previous_screen/1 fails at the top. It leaves the point on the last
  line of the page.

The page's exact size (Emacs keeps two lines of overlap) and where the
point goes are INFERENCE.

cursor_with_mouse/1 (HELD, my_point :23) moves the point to the line and
column under the last click in the active view. A column past the line's
end gives the line's end; a row past the text gives the last line.
INFERENCE.

### 4.7 Two windows

two_windows/1 (HELD, ds_edt :1037; rule_editor overrides it empty) shows
two views of the window, each with its own mode line. INFERENCE (Emacs
analogy, C-x 2).
- The text rows are split (T-1)/2 above the upper view's mode line, and
  the rest below it (OURS).
- get_activate_window_count/2 (HELD) answers 1 or 2.
- exchange_window/1 (HELD, ds_edt :1049) and other_window/1 (HELD, window.md
  §2.11) make the other view active. The other view's buffer becomes the
  interpreter's buffer.
- one_window/1 (C-x 1) goes back to one view.

### 4.8 Files

find_file/2 (HELD, ds_edt :915, my_load :243):
- If a pooled buffer already visits the file, that buffer is selected.
- Otherwise a new buffer is made, named after the identifier of the
  pathname (`demo` for demo.esp: SCREENSHOT IPSJ 36239 p5). The file is
  read into it, and the echo line shows `Read: <full pathname>`, as
  read_file/4 does.
- If the pathname names no file, the result is an empty buffer that a save
  writes there (`New File`, OURS words).

RECONSTRUCTED-FROM-MANUAL that a buffer has a name of its own (man15 p72,
p75, p91). The rest is INFERENCE (Emacs analogy).

write_file/4 (HELD, ds_edt :760) writes the buffer as a new version of
the named file: its latest version + 1, or version 1 of a new file in the
pathname's directory. Afterwards the buffer belongs to that file and is
unmodified, the full pathname is answered, and the echo line shows
`Written! <full pathname>`. Versions are RECONSTRUCTED-FROM-MANUAL only
by analogy (man15 p73; TR-524 p9). The rest is INFERENCE.

find_file/1 (C-x C-f) and write_file/1 (C-x C-w) read the pathname with
read_with_prompt/3.

### 4.9 clear_input

clear_input/1 (HELD, kappa2: before clear_buffer, and before a dump is
written into the buffer) drops whatever was typed and not yet read (the
window's interpreter clear_input/1). INFERENCE: those call sites clear
the buffer by other sends, so this one plausibly clears the input
(Emacs's discard-input).

## 5. Selector table

The 17 selectors held code sends to a Pmacs editor (the brief's list),
plus the methods and selectors added for them.

| selector | class (stand-in) | held call site | body |
|---|---|---|---|
| `current_buffer/2`, `get_window/2`, `exception/2`, `select_buffer/2`, `insert/2`, `backward_character/1`, `show_menu/1`, `goto_beginning/1` | standard_editor | §2 | window M10, unchanged (OURS bodies; select_buffer RECONSTRUCTED-FROM-MANUAL, man15 p72, p75) |
| `mark/1` | standard_editor | my_syntax :29, my_changer :110, inwin :298 | INFERENCE (that a mark exists: RECONSTRUCTED-FROM-MANUAL) |
| `exchange_point/1` | standard_editor | my_syntax :34 | INFERENCE |
| `next_term/1` | standard_editor | my_syntax :36 | INFERENCE |
| `push_to_yank/3` | standard_editor | my_delete :48 | INFERENCE (the shared store too, from ESP overview p25) |
| `clear_input/1` | standard_editor, editor_command_interpreter | kappa2 typewin :325, REPINDEX :392 | INFERENCE |
| `cursor_with_mouse/1` | standard_editor | my_point :23 | INFERENCE |
| `two_windows/1` | standard_editor | ds_edt :1037 | INFERENCE |
| `other_window/1` | standard_editor | window.md §2.11 | INFERENCE |
| `find_file/2` | standard_editor | ds_edt :915, my_load :243 | INFERENCE (named buffers RECONSTRUCTED-FROM-MANUAL) |
| `write_file/4` | standard_editor | ds_edt :760 | INFERENCE (versions RECONSTRUCTED-FROM-MANUAL by analogy) |
| `read_with_prompt/3` | pmacs_window | ds_edt :767 | INFERENCE |
| `getl/2` | pmacs_window | kappa2 inwin :298; MENDELS init_path.esp read_string/3 (2026-11-27, psi/mendels.py) | INFERENCE (as read_with_prompt/3, §4.5: typed keys at the point, BS/DEL rub out, RETURN ends; the line is from the start of the point's line, so an old answer put there is edited) |
| `get_activate_window_count/2` | pmacs_window | ds_edt :1035 | INFERENCE |
| `exchange_window/1` | pmacs_window | ds_edt :1049 | INFERENCE |
| `view_next_screen/1`, `view_previous_screen/1` | pmacs_window (and standard_editor, OURS selectors) | window.md §2.14 | RECONSTRUCTED-FROM-MANUAL (KWIC kwod.tex) |
| `kill_region/1`, `copy_region/1`, `yank/1`, `one_window/1`, `find_file/1`, `write_file/1` | standard_editor | none (OURS selectors, §3.2 keys) | INFERENCE |
| `written/3` | standard_editor (`Written! <full>`); pmacs_program_editor (`<name> > write end`, PRINTED TM-134 Fig. 6-4) | none (OURS selector, P1 2026-12-03: the echo line after write_file/4 and a save) | INFERENCE (pmacs_program_editor: PRINTED words, INFERENCE name) |
| `execute_command/2` | standard_editor | gog-esp DISPB3.ESP:56-59 init_info/2 (C-l, C-n, DEL, C-p) | INFERENCE (2026-12-10): the command the key is bound to runs as a typed key would, and beeps if it fails. C-n given this way on the last line adds an empty line (DISPB3.ESP:56 "make empty lines"); a typed C-n does not. An unbound input or a string is refused (§7 item 6). `recenter/1` (C-l) redraws the window (OURS selector) |
| `kill_line/1` | standard_editor | none (window M10) | OURS; since 2026-11-27 it also pushes to the yank buffer, INFERENCE |
| `push_yank/2`, `top_yank/2` | standard_editor (class) | none | OURS |
| `split/1`, `unsplit/1` | pmacs_window | none | INFERENCE (§4.7) |
| `mouse_cell/3`, `left_click/3` | pmacs_window (left_click/3 also standard_io_window, a no-op; the coordinator's second click) | none | OURS |
| `next_input/2` | editor_command_interpreter | none | OURS |
| `set_mark/1`, `set_mark_at/2`, `get_mark/2`, `move_to_cell/3`, `line_count/2`, `term_region/3` | editor_text_buffer | none | OURS |
| `redisplay/4`, `split/2`, `view_rows/5`, `set_view_top/3` | pmacs_display | none | OURS |
| `escape/3` | standard_editor (table) | none | OURS (§3.3) |
| `set_marks/2` | window_pane | none (2026-12-12, §4.2: the mark and the input start drawn) | OURS selector; the look INFERENCE (owner decision 2) |
| `set_input_start/2`, `clear_input_start/1`, `get_input_start/2` | editor_text_buffer | none (2026-12-12, §4.2, §9.2 row J) | OURS |
| `convert_region/1` | standard_editor | none (2026-12-12, §9.2 row J; ESC \, M-x convert_region) | RECONSTRUCTED-FROM-MANUAL (IPSJ 114007 §4) |
| `show_conversion/3` | status_band (class) | none (2026-12-12, §9.2 row J: the candidates in the band, simpos.wmv@108-113) | OURS selector; the look SCREENSHOT |
| `loaded/1`, `candidates/3`, `longest/4`, `romaji/3` | kana_kanji_dictionary (class) | none (2026-12-12, §9.2 row J: SKK-JISYO, OURS-SUBSTITUTE) | OURS |

Counts for the methods added by the Pmacs reconstruction (2026-11-27), by
the label of their body (getl/2, added later the same day for MENDELS,
INFERENCE, is counted with MENDELS's stand-ins in psi/README.md):
- RECONSTRUCTED-FROM-MANUAL: 4 (view_next_screen/1 and
  view_previous_screen/1, on the window and on the editor);
- INFERENCE: 22 (mark, exchange_point, next_term, push_to_yank, two
  clear_input, cursor_with_mouse, two_windows, other_window, one_window,
  find_file/2, find_file/1, write_file/4, write_file/1, kill_region,
  copy_region, yank, read_with_prompt, get_activate_window_count,
  exchange_window, split/1, unsplit/1);
- OURS: 17 (push_yank, top_yank, escape, next_input, two left_click,
  mouse_cell, set_mark, set_mark_at, get_mark, move_to_cell, line_count,
  term_region, redisplay/4, split/2, view_rows, set_view_top).

Of the 9 held selectors that were refused before this work, the bodies
of all 9 are INFERENCE. Three of them rest in part on a manual: mark/1
(that Pmacs has a mark), find_file/2 (named buffers) and write_file/4
(versions, by analogy only). The behaviour that is RECONSTRUCTED-FROM-MANUAL
outright is the page commands (C-v, meta-V), C-n, C-p, C-x C-z, and the
`:command`/`:control_c` binding protocol.

## 6. Tests

The features of §9 are tested in `psi/test_pmacs.py` (§9.2's test
column). The rest are in `psi/test_espc.py`, class Window, on the M10 harness. The
papyrus classes that are not loaded are OURS stubs in the harness text.

- `test_win_pmacs_syntax`: papyrus's HELD my_syntax_checker, for N = 1
  .. 4 terms (the checker stub answers error(N)). It checks the point,
  the mark and the echo line (§4.2, §4.4).
- `test_win_pmacs_delete`: HELD my_proof_deleter by its own C-c d. The
  block's text goes to the yank buffer and is deleted. Then C-p C-y
  yanks it at another place (§4.3).
- `test_win_pmacs_point`: HELD my_goal_pointer by its own mouse#l binding.
  cursor_with_mouse/1 moves the point to the cell clicked (§4.6).
- `test_win_pmacs_live`: exshow's window with the default bindings. It
  covers insert, mark, kill and yank; the `Find File:` prompt; find_file (a new
  buffer, then a buffer already visiting the file); write_file (a new
  file, then version 2 of an existing one); two views, C-x o and C-x 1.
  The frame is pinned (`M10_PINS['pmacs_edit']`) and committed as
  `../screens/pmacs_edit.png` (`winshot.py pmacs_edit`).
- `test_win_pmacs_page_and_input`: C-v twice and ESC v on 62 lines, then
  clear_input/1.
- `test_pmacs_methods_labelled` (class Standins): the labels of §0.
- The live session `psi/live_sessions/pmacs_edit.script` (test_live.py
  pins; `winshot.py pmacs_edit`) replays find, kill, yank, write and
  split from viewer key events. The mark key C-@ is Ctrl-2 or
  Ctrl-Space live (tools/simpos_live.py, OURS; test_live_keys).

Injections, OBSERVED on 2026-11-27. Each was made in a private copy of
`pim/psi` (scratch, deleted after), and the 11 Pmacs and M10 Window
tests were run on it:

| injection (stand-in) | failed (all others passed, the six M10 tests among them) |
|---|---|
| next_term/1 sets the mark at the term's start, not its end (standard_editor) | test_win_pmacs_syntax n=1, 2, 3, 4 |
| exchange_point/1 moves the point and keeps the mark | test_win_pmacs_syntax n=4 |
| push_to_yank/3 pushes nothing | test_win_pmacs_delete, test_win_pmacs_live |
| yank/1 sets no mark | test_win_pmacs_delete, test_win_pmacs_live |
| find_file/2 names the buffer after the whole pathname | test_win_pmacs_live |
| write_file/4 does not make the buffer the new file's (saved/2 dropped) | test_win_pmacs_live |
| term_region/3 starts its scan inside a comment (editor_text_buffer) | test_win_pmacs_syntax n=1, 2, 3 |
| the interpreter's clear_input/1 drops nothing (editor_command_interpreter) | test_win_pmacs_page_and_input |
| view_previous_screen/1 goes back one line, not a page (pmacs_window) | test_win_pmacs_page_and_input (the ESC v subtest) |
| mouse_cell/3 ignores the pane's top | test_win_pmacs_point row=0, row=1 (row 9 is clamped to the last line either way) |
| the upper view gets T/2 rows, not (T-1)/2 (pmacs_display) | test_win_pmacs_live |

The weak spots are these. exchange_point/1 is caught only at N = 4,
because for N <= 3 next_term/1 sets the mark again. No injection reaches
test_win_pmacs_syntax's echo line alone. cal_pmacs (test_win_m10_cal)
covers none of these methods.

## 7. Gaps only the SIMPOS manuals would settle

1. The default key table (G6). Only C-n, C-p, C-v, meta-V and C-x C-z are
   witnessed (KWIC). C-c C-h is KWIC's own binding.
2. The real meaning of next_term/1 (§4.4), and whether exchange_point/1
   and next_term/1 move by text or by parse.
3. push_to_yank/3's direction argument. Whether consecutive kills
   append. Yank-pop. How named yank buffers relate to the kill store.
4. How the mark is drawn (KWIC: "like pmacs's mark"), and the input
   start: decided 2026-12-12 (owner decision 2, §4.2), reverse video,
   INFERENCE. The CIL manual draws the input cursor as 「; the block
   cursor stays (§9.3).
5. What C-x 2 splits (rows, or windows of their own) and how
   get_activate_window_count/2 counts.
6. M-x and execute_command/2's string form: stood in since 2026-12-11
   (§9.2 row X) through class symbolizer enter_atom/3, which kl0 has.
   What remains open is only the list of names M-x knows (here: every
   bound input atom and every one-argument editor method).
7. The meta key on the PSI keyboard.
8. The `Find File:` / `Write File:` dialogue: defaults, completion, and
   the words used.
9. editor_menu/3 (cil ds_edt): extending the EDITOR MENU. Its eight
   items all run since 2026-12-11 (§9.2 row E).
11. The kana-kanji dictionary and the keyboard handler's conversion
    (IPSJ 114007 §4): not held. Stood in since 2026-12-12 (§9.2 row J):
    SKK-JISYO as the dictionary (OURS-SUBSTITUTE, owner decision), the
    conversion reconstructed from IPSJ §4 and the museum video.
12. `M-x catalogue_and_save` (chal INSTALL): which route SIMPOS took and
    its "messages of cataloguing". Stood in since 2026-12-11 through the
    Librarian's library_utility route (§9.2 row X, INFERENCE; owner
    decision 1); the messages are not held, so the echo words are OURS.
10. The lost section "Editor manual / PMACS customization / extension by
    program", which classSpec.IO2 cites.

## 8. The Pmacs program (P1, 2026-12-03)

The system menu's `pmacs` item (held login.com, `simpos##pmacs`) now
starts a program: `psi/standin/pmacs.esp`, recreation plan P1. Its
labels, sources and the tutorial run that uses it are in
`psi/readme/pmacs_program.md`. In short:

- the window is swept with the mouse before it is made (left click,
  move, left click: TM-134 PDF p66, §6.5 (3), RECONSTRUCTED-FROM-MANUAL;
  coordinator.esp `chosen/5`, `swept/5`), at the swept place and size;
- it is titled `pmacs_<n>` (video, SCREENSHOT) and visits a first buffer
  `main` (OURS), or `main_2`, `main_3`, ... when that is taken, in the
  system's one pool (§4.1, owner decision 2026-12-14; names INFERENCE);
- its editor is `pmacs_program_editor` (OURS class, nature
  pmacs_standard_editor): every command of §3-§4, with TM-134's 1.00
  save words `<name> > write end` (PRINTED, Fig. 6-4) through
  `written/3`;
- its interpreter redraws the window only when no typed key waits
  (`deferred`, editor_command_interpreter.esp: INFERENCE from Emacs's
  redisplay; opt-in, every other window unchanged).

## 9. The documented feature set (2026-12-11)

The owner's goal of 2026-12-11 (recreation plan §1.3) is that Pmacs gets
every capability the held documents give it. §9.1 lists the sources read
again for it and what they added. §9.2 is the feature table: one row per
capability, with its source, its label (§0), the methods that carry it,
and the test that drives it (`psi/test_pmacs.py`, class PmacsFeatures,
unless another file is named). §9.3 lists what is still not implemented,
and why. §9.4 records the injections.

### 9.1 Sources read again, and what was new

| source | where | what it added |
|---|---|---|
| IPSJ 114007 (Sato, Shirasu, Hori) | `lit/ipsj/114007_KJ00001330813.pdf` (no text layer, read as page images), `notes/ipsj.md:226-236` | the feature list of §2 (by character, word, line and page; comments; case; paren matching; narrowing; auto-save), **Fig. 2: the buffer is a gap buffer** (PRINTED; editor_text_buffer.esp's comment said "not printed" and is corrected), redisplay that a typed command interrupts, kana-kanji conversion of a region (§4), state variables with the example "distinguish case in string search" (§5), the keyboard-macro example (to the line's end, insert `.`, to the next line, the macro put on one key), program macros by replacing the editor object (Fig. 3) |
| **CIL manual** (new) | held IFS `cil.tar.gz`, `man/editor.tex:60-127` | **a printed PMACS command list**: c-f c-b c-p c-n (and the arrows), c-a c-e, m-< m->, c-v m-v; c-space sets the region marker; c-d, delete, c-k (to the yank buffer), c-w, c-y (inserts left of the cursor); c-x 2, c-x 1, c-x o ("in one-window mode the hidden window is shown"); c-s and c-r incremental search, with esc, c-g, c-s/c-r and delete inside it; c-x c-v, c-x c-f, c-x c-w, c-x s; c-x c-z. Also `M-x set_size` (editor.tex:268; browser.tex:181; tracer.tex:165; workspace.tex:48; messageboy.tex:25), the notation c-x / m-x (lines 60-61), the Pmacs input cursor drawn as 「 (workspace.tex:201-203), and the lost manual it cites, "PSI/SIMPOS エディタ説明書, ICOT 1988" (biblio.tex:84-87) |
| chal INSTALL | `chal/INSTALL:5-11` | `M-x set_package` asks `Package Name(user):`; `M-x catalogue_and_save` "outputs some messages of cataloguing" |
| KWIC class manual | `classSpec.doc:1310-1319`, kwic `displays.esp:871-873` | the two marker attributes "like pmacs's input start point" and "like pmacs's mark" are cwi character-attribute bits 21-22; how either looks is not held |
| TM-229 p6, TM-134 p66 | | nothing beyond IPSJ 114007 |
| IPSJ SIG-DPS 36239 p6 (read again 2026-12-12) | `lit/ipsj/36239_IPSJ-DPS86031001.pdf`, page image at 600 dpi; `notes/ipsj.md` 36239 "kana-kanji in Pmacs" | a 2.50 screen of the conversion in Pmacs: romaji `dekikru` left as letters after converted text, the echo line `M-\` (the key, INFERENCE), the pop-up `KANAKAN` with numbered candidates, the reading last; the status band with the reading, the numbered candidates and `>MENU(PF16) PF10=ON_OFF, PF0-PF6=MANAGE_KEY, PF7=CANCEL.`; the converted text underlined. Row J follows it |
| the museum video (2026-12-12) | `notes/video.md` §2, simpos.wmv@108-116 | `jinnkou`, `0. 人工 1. 人口 2. じんこう` in the band, 人工 then 人工知能 in pmacs_1; the block cursor after the text |
| held programs (grep for editor selectors) | listed in §9.2 rows G, J, N, X, V | `see_region/2` (cal-esp dedit.esp:495, :513; kappa2 inwin.esp:357), `replace_region/3` (dedit.esp:420), `mark_position/2` (dedit.esp:534), `mark_whole_buffer/1` (inwin.esp:356), `read_only_buffer/1` (euod DB/db3.esp:675; papyrus rule_editor.esp.1:32 overrides it), `view_two_windows/1` (euod DB/db2.esp:172), `romaji_mode/1` and `word_processor_mode/1` (kwic windows.esp:614-628 after-demons), `narrow_buffer/3` and `widen_buffer/1` (papyrus my_changer.esp.1:111, :151; my_pdl_print.esp.1:36-38), `kill_region/1` (sum src/main.wkm:119: goto_beginning, mark, goto_end, kill_region: now HELD), execute_command/2 with a string (kappa2 typewin.esp:303) and with control and meta codes (cil es_trc.esp:765-775), the state variables `overwrite_mode` and `next_new_line` (kappa KMACS.ESP:31-32, KMACS2.ESP:52-53, REPPROCESS.ESP:302-303; euod def.esp:463-469 reads overwrite_mode) |

No kana-kanji dictionary is held (GOG's KANJI_DIC and icotext's
dictionaries are other things). On 2026-12-12 the owner decided on
SKK-JISYO (GPL) as the dictionary, committed in `psi/skk_jisyo/`, and
row J has converted since then.

With the CIL list, the §3.2 rows for C-f C-b C-n C-p C-a C-e C-d DEL C-k
C-v ESC v C-@ C-w C-y C-x 2 C-x 1 C-x o C-x C-f C-x C-w C-x C-z are
RECONSTRUCTED-FROM-MANUAL (CIL man/editor.tex:62-125) where they were
INFERENCE; C-@ stands for c-space, and ESC for the meta key (§3.3). ESC w
and C-x C-x are still INFERENCE.

### 9.2 The feature table

Labels: R = RECONSTRUCTED-FROM-MANUAL, I = INFERENCE, O = OURS (§0).
"done" means implemented and driven by the named test.

| row | capability | source | label | keys / selectors | test | state |
|---|---|---|---|---|---|---|
| B | buffers in a pool, reached by name; the gap buffer | IPSJ 114007 §3, Figs. 1-2 (PRINTED); man15 p72, p75 | R (gap layout O) | select_buffer/2, find_file/2 (§5) | test_espc Window test_win_pmacs_live | done (before 2026-12-11) |
| L | by character, line and page; buffer start and end | IPSJ §2; CIL editor.tex:62-80; KWIC kwod.tex | R | C-f C-b C-n C-p C-a C-e C-v ESC v; ESC <, ESC > (m-<, m->) | test_win_pmacs_page_and_input; test_buffer_start_and_end | done |
| W | by word, sentence and paragraph: moves and word kills | IPSJ §2 ("word ... 等"); Emacs | R for words; I for sentences and paragraphs (only "等") | ESC f, ESC b, ESC d, ESC DEL, ESC e, ESC a, ESC ], ESC [; `forward_word/`, `backward_word/`, `kill_word/`, `backward_kill_word/`, `forward_sentence/`, `backward_sentence/`, `forward_paragraph/`, `backward_paragraph/` | test_word_moves, test_word_kills, test_sentences, test_paragraphs | done |
| R | the region, kill and yank | CIL editor.tex:82-95 (c-space, c-k, c-w, c-y); HELD kill_region (sum main.wkm:119) | R | C-@, C-k, C-w, ESC w, C-y; push_to_yank/3 | test_win_pmacs_delete, test_win_pmacs_live, test_word_kills | done |
| C | case conversion | IPSJ §2 | R that it exists; I the commands (Emacs) | ESC u, ESC l, ESC c, C-x C-u, C-x C-l; `upcase_word/`, `downcase_word/`, `capitalize_word/`, `upcase_region/`, `downcase_region/` | test_case_words, test_case_region | done |
| M | comments | IPSJ §2 | R that it exists; I the command (Emacs's indent-for-comment, ESP's `%`) | ESC ; `indent_for_comment/`; state variable comment_column (32) | test_comment | done |
| P | paren matching | IPSJ §2 | R that it exists; I the commands (Emacs's forward-sexp: ( ) [ ] { }, ASCII and JIS) | ESC C-f, ESC C-b; `forward_sexp/`, `backward_sexp/` | test_parens | done |
| N | narrowing | IPSJ §2; HELD papyrus my_changer.esp.1:111, :151 | R that it exists; HELD selectors; I the behaviour | C-x n, C-x w; `narrow_to_region/`, `widen/`; buffer `narrow_buffer/`, `widen_buffer/`, `narrowed/`, `contents/` (whole text while narrowed); mode line `PMACS(fundamental Narrow)` (O word) | test_narrowing | done; positions inside a narrowing count from its start (O, see editor_text_buffer NARROWING) |
| A | auto-save | IPSJ §2 | R that it exists; I how (every N typed codes, a new version) | state variable auto_save_interval (0: off, the default); `self_insert/`, `auto_save/`; echo `Auto saving...done` (O) | test_auto_save | done |
| S | incremental search | CIL editor.tex:104-117 | R (keys and cursor placement); echo words `I-search:` and `Failing I-search:` O (Emacs's) | C-s, C-r, and inside: esc, C-g, C-s, C-r, delete, any other key ends the search and runs; `search_forward/`, `search_backward/` | test_search_forward_and_esc, test_search_quit, test_search_again_and_delete, test_search_backward, test_search_failing, test_search_other_key_ends | done |
| V | state variables | IPSJ §5; HELD overwrite_mode, next_new_line (kappa KMACS.ESP:31-32) | R that they exist and the search-case example; HELD the two names; I their meaning; O the others' names | `set_variable/` (M-x set_variable; O selector); distinguish_case (0), overwrite_mode (0), next_new_line (0: a typed C-n stops on the last line; next_line/1 sent by a program adds the line, 2026-12-27, txtstrct str_dsp.esp:473-508, GOG DISPB3.ESP:56), auto_save_interval (0), comment_column (32) | test_search_case, test_overwrite_mode, test_next_new_line, test_auto_save, test_comment | done |
| K | keyboard macros | IPSJ §5 (the example and "assigned to a key") | R that they exist and can be put on a key; I the keys (Emacs's C-x ( ) e) | C-x (, C-x ), C-x e, M-x bind_keyboard_macro; `start_kbd_macro/`, `end_kbd_macro/`, `call_last_kbd_macro/`, `bind_keyboard_macro/`; interpreter `start_macro/`, `end_macro/`, `call_macro/`, `bind_macro/` | test_keyboard_macro, test_keyboard_macro_on_a_key | done |
| Q | program macros: a user's editor with its own commands | IPSJ §5 Fig. 3; KWIC classSpec.IO2:2805-2960 | R | a subclass's `:command/3` clauses and methods (§3.1); the harness's m10_feat_editor adds IPSJ's macro example as dot_line on PF1 | test_program_macro (also test_win_m10_cal, test_win_pmacs_delete) | done |
| X | M-x by name; execute_command/2's held forms | chal INSTALL:5-11; CIL editor.tex:268; HELD kappa2 typewin.esp:303, cil es_trc.esp:765-775 | R (M-x set_size, set_package); I the rest | ESC x; `extended_command/`, `execute_command/` (string, key list, meta code), interpreter `finish/`, `dispatch/`; `set_package/` (`Package Name(user):`, R), `set_size/` (Columns:, Rows:; words O), `catalogue_and_save/` (the buffer saved, then the HELD COPY library_utility's catalogue/4 with option `save` on its file, in the package set_package chose, as the process's package for the call; route I, owner decision 1 of 2026-12-11; echo `Catalogued <path>` / `Not catalogued`, O words; the copy's own messages go to a standard_io_window not shown, O) | test_mx_unknown, test_execute_command_forms, test_set_package, test_menu_set_window_size, test_catalogue_and_save | done; `Undefined command` (O words) |
| F | files | CIL editor.tex:119-125 | R | C-x C-v (`visit_file/`: `Visit File(<name>):`, O words; `Read: <path>`, SCREENSHOT Giho 8609 p16 (P4)), C-x C-f, C-x C-w, C-x s, C-x C-s | test_visit_file, test_save_c_x_s; test_win_pmacs_live | done |
| O | C-x o in one-window mode shows the hidden window | CIL editor.tex:98-100 | R; I that the hidden window is the view C-x 1 took away | C-x o; window `show_hidden_view/`, attribute hidden | test_other_window_one_view | done |
| G | the held region and buffer selectors | HELD sites in §9.1 | HELD selectors; I bodies | `see_region/`, `replace_region/`, `mark_position/`, `mark_whole_buffer/` (also C-x h), `read_only_buffer/`, `toggle_read_only/` (C-x C-q, O), `view_two_windows/` | test_region_selectors, test_read_only, test_view_two_windows | done; read-only refuses typed codes only (I) |
| E | the EDITOR MENU's items | SCREENSHOT (window.md §2.11), IPSJ 36239 (the whiteboard), TR-046 p28 | R the items; I what each does | `set_window_size_by_menu/` → set_size, `set_font_by_menu/`, `set_echo_font_by_menu/`, `to_whiteboard/`, `from_whiteboard/`; class `put_whiteboard/`, `whiteboard/`; window `set_text_cells/` | test_menu_set_window_size, test_menu_set_font, test_menu_whiteboard | done (Set Echo Font not driven by a test: same route as Set Font); since 2026-12-14 the whiteboard is the coordinator's object (`standin/whiteboard.esp`, shell.md §2.5), shared with the other tools and the Mac clipboard |
| J | Japanese input: kana-kanji conversion of a region, while typing or over a marked region; sequential or batch selection; the next candidate or a menu | IPSJ §4 (PRINTED prose); HELD kwic windows.esp:614-628 (the two modes); IPSJ 36239 p6 (2.50, SCREENSHOT, eyed at 600 dpi: romaji `dekikru` left as letters, echo `M-\`, pop-up `KANAKAN` of `0.  洗濯する 1.  選択する 2.  せんたくする`, the band with the reading, the candidates and `>MENU(PF16) PF10=ON_OFF, PF0-PF6=MANAGE_KEY, PF7=CANCEL.`); museum video simpos.wmv@108-116 (SCREENSHOT: `jinnkou` typed, `0. 人工 1. 人口 2. じんこう` in the band, 人工 then 人工知能 in pmacs_1) | R the capability; HELD the mode selectors; I the keys (ESC \ converts what was typed in word-processor mode, else the region; SPACE the next candidate; a digit picks; PF16 the menu KANAKAN; PF7 or C-g cancels; PF10 the switch), the band drawn by Pmacs; the reading offered last (both screens); O the segmentation (longest match), the romaji table, kanji_selection's name; dictionary OURS-SUBSTITUTE (SKK-JISYO, owner decision 2026-12-12, `psi/skk_jisyo/`) | `romaji_mode/`, `word_processor_mode/` (PF10), `convert_region/` (ESC \), M-x set_variable kanji_selection (0 sequential, 1 batch); kana_kanji_dictionary `candidates/`, `longest/`, `romaji/`; status_band `show_conversion/` | test_pmacs_kanji: test_romaji_typed, test_next_candidate, test_candidate_menu, test_video_sequence, test_quit_and_other_key, test_region_batch, test_region_sequential, test_no_dictionary, test_dictionary_numbers; test_modes; test_pmacs_followups (§9.6) | done (2026-12-12); the underline, PF0-PF6 and the keyboard handler's conversion in every window 2026-12-14 (§9.6) |
| D | redisplay interrupted by typed commands | IPSJ §3 prose | R | editor_command_interpreter `deferred` (P1) | psi/readme/pmacs_program.md | done (before 2026-12-11) |
| T | the window with Pmacs function (standard_io_window) | IPSJ §6 | R | window.md, standard_io_window.esp | test_espc Window | done (before 2026-12-11) |

Counts. Rows: 21; implemented 21 (J since 2026-12-12). Every row's
capability is stated by a held document (21 R; J also HELD selectors). Within rows, INFERENCE fills the details: the
sentence and paragraph moves of W (IPSJ says only "等"), the commands of
C, M, P and K (Emacs's keys), what N, A, V's held names and J do. OURS is
kept to echo words (`I-search:`, `Undefined command`, `Auto saving...done`,
`Visit File(...)`), the mode line's `Narrow`, the names of the state
variables that are not held, C-x C-q and C-x h, and data layouts.

The methods added on 2026-12-11 whose comment cites this file: 42
(test_espc `test_pmacs_methods_labelled` counts 85: 42 before, these 42,
and show_menu/1, whose comment now cites §9). Selectors: 9 HELD
(narrow_buffer, widen_buffer, see_region, replace_region, mark_position,
mark_whole_buffer, read_only_buffer, view_two_windows, romaji_mode), 33
OURS. Bodies: RECONSTRUCTED-FROM-MANUAL 8 (search_forward, visit_file,
extended_command, set_size, set_package, show_hidden_view,
bind_keyboard_macro and the interpreter's bind_macro), OURS 3 (contents,
finish, dispatch), INFERENCE 31. Methods that share a comment block with
the one before (backward_word with forward_word, and so on) are counted
by the test once, under the first.
Later the same day: catalogue_and_save/1 (selector OURS, body INFERENCE;
row X), so the test counts 86.

Screens (2026-12-11, the `feat` harness of test_pmacs.py, made by
PmacsFeatures.feat and windev.png_bytes; not pinned):
`../screens/pmacs_1_narrowed.png` (`bar` narrowed, `PMACS(fundamental
Narrow)`), `pmacs_2_isearch.png` (`I-search: wor`), `pmacs_3_kbd_macro.png`
(IPSJ's macro run twice), `pmacs_4_mx_set_variable.png` (M-x
set_variable's prompt), `pmacs_5_set_package.png` (`Package Name(user):`),
`pmacs_6_catalogue_and_save.png` (a one-class file visited with C-x C-f,
M-x set_package paragraph, then M-x catalogue_and_save: `Catalogued
>sys>user>pmpsi>cnt.esp.1`). These six were drawn before the mark was
(2026-12-12) and are not drawn again.

Screens of row J and the mark (2026-12-12, `python3 -I
psi/test_pmacs_kanji.py --shots`; not pinned; font sweep scan: 0 boxes):
`../screens/pmacs_7_romaji_typed.png` (`jinnkou` typed in word-processor
mode, its `j` reversed: the input start), `pmacs_8_first_candidate.png`
(ESC \: 人工, the band `じんこう 0. 人工 1. 人口 ...` over the key help),
`pmacs_9_next_candidate.png` (SPACE: 人口), `pmacs_10_candidate_menu.png`
(PF16: KANAKAN, `0.  人工` to `7.  じんこう`), `pmacs_11_menu_chosen.png`
(人工 clicked), `pmacs_12_jinkou_chinou.png` (the video's 人工知能),
`pmacs_13_region_batch.png` (`abc` then the region `kanjichinou` in batch
selection: 漢字知能, the mark reversed on 漢), `pmacs_14_mark.png` (the
mark reversed on `f`, the block cursor on the second line). The kanji in
the text are drawn from M+ kanji_11 (OURS-SUBSTITUTE, the font ladder of
`psi/fonts/README.md`); those in the band from kanji_16.

Pins moved by the mark (2026-12-12), each checked to differ only in mark
cells: `test_espc.py` M10_PINS['pmacs_edit'] (`1cbb8289...`, 166,833 dots
-> `aac6bb46...`, 166,891: the frame differs from the committed screen in
one cell, (1, 1), all 154 of its dots, the mark at position 4 after C-y;
`docs/simpos/screens/pmacs_edit.png` drawn again by `psi/winshot.py`; the
same pin serves `test_live.py` test_live_pins); `test_live.py`
LiveMemory.LONG_EDIT (`(1032, '7fac8d26ff77e84d', '2272c8bd31c1a92f')` ->
`(1032, 'f1063ac4c8cdc517', 'c4ef26161b08922b')`: with pmacs_display's
mark_at/2 and input_at/2 made to fail the old value held, all 1,032
frames alike). `test_espc.py` test_pmacs_methods_labelled counts 96
methods (86 before): the ten new ones of §5.

### 9.3 Not implemented, and why

| capability | source | why not |
|---|---|---|
| the input cursor 「 | CIL workspace.tex:201-203 | the cursor is the window system's block (window.md), as the museum video shows it after the conversion (`人工知能█`, simpos.wmv@114, SCREENSHOT); owner decision 2 (2026-12-12) keeps the block cursor and draws the mark and the input start in reverse video beside it (§4.2) |
| PF5, PF6 (MANAGE_KEY) in Pmacs | IPSJ 36239 p6 key help; TM-090 PDF p73 | conversion by code has no typed digits there; they beep. In the keyboard handler all of PF0-PF6 work since 2026-12-28 (§9.6 (b)) |
| PF16, the candidate menu, in the keyboard handler | IPSJ 36239 p6 key help `MENU(PF16)` | the handler runs in the coordinator's event loop, which a menu read would block; it beeps. Pmacs's own conversion has the menu |
| over 100 commands | IPSJ §2 | the count is printed, the list is not; the stand-in bound 78 keys and menu items until 2026-12-26, and binds 111 commands since (§9.7). each command added belongs to a capability a source names |

### 9.4 Injections, OBSERVED 2026-12-11

`python3 tools/inject_run.py tools/injections/pmacs_features.json`
(the pim-inject-run skill).
41 of 41 caught (re-run whole 2026-12-11 after M-x catalogue_and_save, which added catalogue_no_set_package, catalogue_without_save and catalogue_package_kept and moved mx_no_methods's set by test_catalogue_and_save; before it, the full run on the final stand-ins; meta_letters_off, and the five injections reaching test_execute_command_forms, re-run after that case gained its meta-f check, same sets); each line is the planted bug's name, the file, and the cases that failed (every other case passed).
One more, the region recase dropping its set_mark_at, was dropped as an equivalent mutant (the recase's
delete and insert do not move the mark).

| injection | file | failed |
|---|---|---|
| word_digits_not_word | standard_editor.esp | test_case_region, test_case_words, test_word_kills, test_word_moves |
| backward_word_one_short | standard_editor.esp | test_word_kills, test_word_moves |
| kill_word_no_yank | standard_editor.esp | test_word_kills |
| sentence_end_without_blank | standard_editor.esp | test_sentences |
| sentence_start_at_stop | standard_editor.esp | test_sentences |
| paragraph_any_line | standard_editor.esp | test_paragraphs |
| upcase_lower_range | standard_editor.esp | test_case_region, test_case_words |
| capital_all_upper | standard_editor.esp | test_case_words |
| comment_column_off | standard_editor.esp | test_comment |
| comment_not_found_jis | standard_editor.esp | test_comment |
| paren_kind_ignored | standard_editor.esp | test_parens |
| search_esc_restores | standard_editor.esp | test_search_again_and_delete, test_search_case, test_search_forward_and_esc |
| search_cg_keeps | standard_editor.esp | test_search_quit |
| search_delete_no_history | standard_editor.esp | test_search_again_and_delete |
| search_backward_at_end | standard_editor.esp | test_search_backward |
| search_case_always | standard_editor.esp | test_search_case |
| search_other_key_dropped | standard_editor.esp | test_search_other_key_ends |
| narrow_keeps_head | editor_text_buffer.esp | test_narrowing |
| widen_point_unshifted | editor_text_buffer.esp | test_narrowing |
| narrow_no_mode | pmacs_display.esp | test_narrowing |
| macro_not_recorded | editor_command_interpreter.esp | test_keyboard_macro, test_keyboard_macro_on_a_key |
| macro_keeps_ending | editor_command_interpreter.esp | test_keyboard_macro, test_keyboard_macro_on_a_key |
| bound_macro_ignored | editor_command_interpreter.esp | test_keyboard_macro_on_a_key |
| mx_no_methods | standard_editor.esp | test_auto_save, test_catalogue_and_save, test_execute_command_forms, test_keyboard_macro_on_a_key, test_next_new_line, test_overwrite_mode, test_program_macro, test_read_only, test_search_case, test_set_package, test_view_two_windows |
| exit_no_finish | standard_editor.esp | test_execute_command_forms |
| meta_letters_off | standard_editor.esp | test_execute_command_forms |
| overwrite_inserts | standard_editor.esp | test_overwrite_mode |
| next_new_line_off | standard_editor.esp | test_next_new_line |
| auto_save_every_code | standard_editor.esp | test_auto_save |
| read_only_typed | standard_editor.esp | test_read_only |
| visit_default_ignored | standard_editor.esp | test_visit_file |
| hidden_not_kept | pmacs_window.esp | test_other_window_one_view |
| cells_wrong_rows | pmacs_window.esp | test_menu_set_window_size |
| whole_buffer_mark_start | standard_editor.esp | test_region_selectors |
| replace_region_keeps | standard_editor.esp | test_region_selectors |
| romaji_one_way | standard_editor.esp | test_modes |
| whiteboard_not_put | standard_editor.esp | test_menu_whiteboard |
| package_default_lost | standard_editor.esp | test_set_package |
| catalogue_no_set_package | standard_editor.esp | test_catalogue_and_save |
| catalogue_without_save | standard_editor.esp | test_catalogue_and_save |
| catalogue_package_kept | standard_editor.esp | test_catalogue_and_save |

### 9.5 Injections for row J and the mark, OBSERVED 2026-12-12

`python3 tools/inject_run.py tools/injections/pmacs_kanji.json` (the
pim-inject-run skill; tests `psi/test_pmacs_kanji.py`): 19 of 19 caught,
each failed set as documented in the file. Each line is the planted
bug's name, the file, and the cases that failed (every other case
passed).

| injection | file | failed |
|---|---|---|
| dictionary_not_loaded | kana_kanji_dictionary.esp | test_candidate_menu, test_next_candidate, test_quit_and_other_key, test_region_batch, test_region_sequential, test_video_sequence |
| candidate_order_l_first | kana_kanji.py | test_candidate_menu, test_dictionary_numbers, test_next_candidate, test_quit_and_other_key, test_video_sequence |
| reading_offered_first | standard_editor.esp | test_candidate_menu, test_next_candidate, test_quit_and_other_key, test_region_batch, test_region_sequential, test_video_sequence |
| region_start_one_late | standard_editor.esp | test_region_batch, test_region_sequential |
| region_end_one_short | standard_editor.esp | test_region_batch, test_region_sequential |
| nn_read_as_n_n | kana_kanji_dictionary.esp | test_candidate_menu, test_next_candidate, test_quit_and_other_key, test_video_sequence |
| batch_by_default | standard_editor.esp | test_candidate_menu, test_next_candidate, test_quit_and_other_key, test_region_sequential, test_video_sequence |
| next_candidate_stuck | standard_editor.esp | test_next_candidate |
| menu_index_shifted | standard_editor.esp | test_candidate_menu |
| band_not_restored | standard_editor.esp | test_next_candidate |
| other_key_dropped | standard_editor.esp | test_quit_and_other_key |
| typed_conversion_sets_mark | standard_editor.esp | test_next_candidate, test_quit_and_other_key, test_video_sequence |
| mark_not_drawn | pmacs_display.esp | test_mark_drawn, test_mark_exchange, test_mark_scroll |
| input_start_not_drawn | pmacs_display.esp | test_romaji_typed |
| same_cell_both_drawn | window_pane.esp | test_mark_same_cell |
| mark_not_scrolled | pmacs_display.esp | test_mark_scroll |
| menu_untitled | standard_editor.esp | test_candidate_menu |
| pf7_not_cancel | standard_editor.esp | test_quit_and_other_key |
| wp_input_start_not_set | standard_editor.esp | test_candidate_menu, test_next_candidate, test_no_dictionary, test_quit_and_other_key, test_romaji_typed, test_video_sequence |

### 9.6 The follow-ups (2026-12-14)

The owner's "do recommended" of 2026-12-13 (docs/handoff/pim-2026-12-13.md
"Next"). Two items of §9.3 are now implemented, and two window faults
found by other apps are fixed. Tests: `psi/test_pmacs_followups.py`, 12
cases (run_tests.sh). Screens: `../screens/pmacs_15..19_*.png`, made by
`python3 -I psi/test_pmacs_followups.py --shots`.

**Sources read again.** IPSJ 36239 p6 was eyed again at 600 dpi. The
buffer in its Pmacs screen holds the sentence `メニューを使って漢字の候補を洗濯する事がdekikru.`.
Only `洗濯する事が` is underlined; the block is on the `d` and `ekikru` is not
underlined. The buffer also lists the kinds of conversion:
`変換には、漢字変換、単語変換、文節変換、ひらがな変換、カタカナ変換などがある。` (SCREENSHOT).
§4(10) (PROSE): "kana-kanji conversion is taken into the keyboard (in
software), so every program can take kana-kanji data directly from the
keyboard". Museum video simpos.wmv@114 (SCREENSHOT, a frame enlarged):
`人工` after RETURN, the block cursor after it, and no line under it.

(a) **The converted text underlined.** While a sequential conversion
chooses, the text being converted (the piece shown and the kana of the
pieces after it) is underlined. That is 36239 p6's `洗濯する事が`, with the
romaji after it not underlined. The line ends with the conversion: RETURN, a digit, the
menu, PF7 or C-g, or another key. That it ends there is INFERENCE from
simpos.wmv@114. The span is the buffer's `converting` (editor_text_buffer
THE TEXT BEING CONVERTED, OURS selectors set_/clear_/get_converting). The
display gives its shown cells to window_pane `set_underlines/2`, which
draws each cell's last dot row by exclusive_or, as the mark is drawn. It
is taken off and put back with the cursor, and drawn whether the window
is selected or not. Batch selection ends at once, so it shows no line.
LABEL: RECONSTRUCTED-FROM-MANUAL (the line and its extent, SCREENSHOT);
INFERENCE (when it ends); OURS (the dot row, the representation).

(b) **The keyboard handler's conversion, in every window.** This is
`kana_kanji_keyboard.esp` (an OURS class: the handler is lost), hooked
into coordinator.esp key/3. PF10 (`PF10=ON_OFF`) turns it on in any
window that is not a Pmacs window. A Pmacs window keeps its own
conversion and its PF10 (word-processor mode), because IPSJ 114007 §4
gives Pmacs's input "besides" the handler's (INFERENCE).

While the handler is on:
- letters wait in the band as `>jinnkou_` (simpos.wmv@108-113,
  SCREENSHOT);
- SPACE converts: the dictionary's candidates for the whole reading, then
  the reading. A reading with no line of its own gets the longest pieces'
  first candidates instead (OURS);
- the band shows the reading and the numbered options over the verbatim
  key help;
- SPACE gives the next option, a digit or RETURN takes one, and PF7 goes
  back to the letters;
- another key takes the option shown and is then typed;
- RETURN on bare letters gives their kana;
- what is taken reaches the window as typed keys.

INFERENCE throughout, except the band's look (SCREENSHOT) and that every
window gets the conversion (PROSE).

**The module's own paper** (2026-12-28): TM-090 PDF p72-73 (TM-090-36,
「カナ漢字変換」, IPSJ 30th convention, 1985). PRINTED: the letters are buffered until a function
key orders a conversion; seven kinds (phrase, word, kanji, by JIS row-cell code, by
JIS code, hiragana, katakana); Fig. 2's key help `pf0=KANJI、pf1=TANGO、`; learning, last in,
first out; phrase conversion by longest match. So now:

| Key | Kind | Label |
|---|---|---|
| PF0, PF1 | kanji (one character), word (more than one) | PRINTED; the split of one dictionary by length OURS |
| PF2, PF3, PF4 | phrase, hiragana, katakana | the kinds PRINTED; the keys INFERENCE (36239 p6's order) |
| PF5, PF6 | row-cell code, JIS code (the handler only) | the kinds PRINTED; the keys INFERENCE |

What is chosen comes first the next time, in the handler and in Pmacs
(`kana_kanji_dictionary` learn/3), for the session. Not built: prefixes, suffixes,
numerals and the grammar check. This answers owner decision O1. The rest of this
section is the state of 2026-12-14.

**PF0-PF6, MANAGE_KEY** (2026-12-14; in the handler and in Pmacs's choice): PF0 is
kanji conversion (the first candidate), PF3 hiragana (the reading), PF4
katakana (`kana_kanji_dictionary katakana/3`: JIS row 4 to row 5).
INFERENCE: the keys taken as the kinds that 36239 p6's screen lists, in
its order. PF1 (単語変換?), PF2 (文節変換?), PF5 and PF6 beep and the
choice goes on: what they do is not read anywhere (owner decision O1).

(c) **pmacs_window set_label_font/2.** Every held sender sends it to a
window made with superior(S), so it is the inferior form's: Utter
(source/Tour/WIN.esp:76-77, kanji_16, `対話ウインドウ`) and ICOTEXT's p_window
(src/select_win.esp:67-74). The font is handed to the form, whose label
strip becomes the font's line plus 4 (labeled_sash). Before, the kanji
title was drawn in the default font's 8-dot cell, the 16-dot glyphs
overlapping (utter_1_start.png of 2026-12-10). A top window keeps the font
and draws its label as before (no held sender). LABEL: INFERENCE.

(d) **The visited buffer flashed (PAPYRUS `*1.`).** This is a fault of
this stand-in, not of PAPYRUS. After the press, PAPYRUS's proof buffer
held `*1.` (shown 24, valid 0, length 25: MEASURED). But
pmacs_window refresh/1, which flash/1 and the interpreter's loop call,
redisplayed the window's first buffer (`original_buffer`, empty), not
the buffer the editor visits (`buffer`, set by set_input_buffer/2). Both
were drawn in the same inferior form, so the form kept `1.`. refresh/1
now redisplays current_buffer/2's buffer. PAPYRUS's prover screen now
shows `*1.` (manual 3.9 step 2's pressed proof).
psi/test_papyrus.py's dots for prover_do_it and extract moved by the `*`
alone. LABEL: OURS (the fix); the expected screen HELD
(my_press.esp.1:83-86).

### 9.7 Injections for §9.6, OBSERVED 2026-12-14

`python3 tools/inject_run.py tools/injections/pmacs_followups.json` (the
pim-inject-run skill; tests `psi/test_pmacs_followups.py`).
14 injections, all caught (`pmacs_pf3_kanji` was replaced on 2026-12-28 by nine for TM-090's
conversions, OBSERVED then, all caught; see the JSON):

| injection | the bug planted | tests that fail (OBSERVED) |
|---|---|---|
| underline_not_set | standard_editor chosen/10 sets no `converting` | test_underline_while_choosing, test_underline_whole_conversion |
| underline_rest_dropped | the span stops at the piece shown (no `conv_rest`) | test_underline_whole_conversion |
| underline_not_cleared | converted/5 leaves `converting` set | test_underline_gone_after |
| underline_not_drawn | window_pane lines_on/1 draws nothing | test_underline_while_choosing, test_underline_whole_conversion |
| handler_never_on | PF10 leaves the handler off | test_handler_converts, test_handler_kana_and_cancel, test_handler_letters_in_band, test_handler_other_key_and_off |
| handler_takes_pmacs | the handler takes a Pmacs window's keys too | test_handler_leaves_pmacs, test_manage_keys_pmacs, test_underline_while_choosing |
| handler_reading_first | the reading is option 0, before the candidates | test_handler_converts, test_handler_other_key_and_off |
| handler_band_no_prompt | the band shows the letters without `>` and `_` | test_handler_letters_in_band |
| handler_other_key_dropped | a key that ends a choice is not typed | test_handler_other_key_and_off |
| handler_return_converts | RETURN on bare letters converts instead of giving kana | test_handler_kana_and_cancel |
| katakana_same_row | katakana/3 keeps JIS row 4 (hiragana) | test_handler_kana_and_cancel, test_manage_keys_pmacs |
| label_font_kept | set_label_font/2 keeps the font on the window only | test_label_font_inner_form |
| refresh_first_buffer | refresh/1 redisplays the window's first buffer | test_pressed_buffer_shown |

`handler_takes_pmacs` also fails the two Pmacs tests: the handler then
takes PF10 and the letters from Pmacs's own conversion.

### 9.7 Further commands (2026-12-26)

IPSJ 114007 §2 (PROSE) says that Pmacs has over 100 commands; the CIL
manual prints about thirty. This step adds the rest of Emacs's basic
commands of the kinds those pages name, in a nature of standard_editor
of its own (`psi/standin/as_pmacs_commands.esp`), so
`standard_editor.esp` changes by one `nature` line. All are INFERENCE
(Emacs analogy: the ESP overview, PDF p25, calls Pmacs "an editor based
on Emacs"), except that a buffer is reached by its name, which is
RECONSTRUCTED-FROM-MANUAL (IPSJ §3, man15 PDF p75). Echo words are
Emacs's or OURS.

| kind (source that names it) | keys and methods |
|---|---|
| by character (IPSJ §2) | C-o `open_line/`; C-j `newline_and_indent/`; TAB `tab_to_tab_stop/`; C-t `transpose_characters/`; C-q `quoted_insert/`; ESC ( `insert_parentheses/` |
| by line (IPSJ §2) | ESC space `just_one_space/`; M-x `delete_horizontal_space/`; ESC m `back_to_indentation/`; ESC ^ `delete_indentation/`; C-x C-o `delete_blank_lines/`; C-x C-t `transpose_lines/`; ESC g `goto_line/` |
| by word, sentence, paragraph (IPSJ §2) | ESC t `transpose_words/`; ESC k `kill_sentence/`; C-x DEL `backward_kill_sentence/`; M-x `kill_paragraph/`, `backward_kill_paragraph/`; ESC z `zap_to_char/` |
| kill and yank (CIL editor.tex:82-95) | ESC C-w `append_next_kill/` (an after-demon on `push_to_yank/`); ESC y `yank_pop/` |
| the mark (KWIC classSpec.doc:1318) | ESC @ `mark_word/`; ESC C-@ `mark_sexp/`; ESC h `mark_paragraph/` |
| ESP terms (`next_term/`, HELD) | ESC C-h `mark_term/`; ESC C-a `beginning_of_term/`; ESC C-e `end_of_term/` |
| brackets (IPSJ §2) | ESC C-k `kill_sexp/`; M-x `backward_kill_sexp/`; ESC C-t `transpose_sexps/`; ESC C-u `backward_up_list/`; ESC C-d `down_list/` |
| search (CIL editor.tex:104) | ESC % `query_replace/`; M-x `replace_string/` |
| buffers by name (IPSJ §3) | C-x b and M-x `switch_to_buffer/` (`Switch to buffer(<next>):`; owner decision 2026-12-26: until then C-x b went to the next one unasked); C-x k `kill_buffer/`; M-x `insert_buffer/`, `rename_buffer/`, `revert_buffer/`; ESC ~ `not_modified/` |
| files (CIL editor.tex:119) | C-x i `insert_file/`; C-x C-r `find_file_read_only/`; M-x `write_region/`, `print_buffer/` (to the spooler, IPSJ 114017) |
| two windows, the page (CIL editor.tex:98, KWIC) | C-x 0 `delete_window/`; ESC C-v `scroll_other_window/`; ESC r `move_to_window_line/` |
| told in the echo line | C-x = `what_cursor_position/`; M-x `what_line/`, `describe_key/`; ESC = `count_lines_region/` |
| arguments and variables (IPSJ §5) | C-u `universal_argument/`, ESC digit `digit_argument/`; C-x ; `set_comment_column/`; C-g `keyboard_quit/` |

The keys are bound in the class's own `command/`, `control_x/` and
`escape/` clauses, which come after standard_editor's.

Differences from Emacs, all OURS:
- ESC \ is the kana-kanji conversion (§9.2 row J), so
  delete_horizontal_space has no key.
- C-q puts in only a code that has a glyph, or a newline. A control code
  would show as a box.
- A number given with C-u or ESC digit repeats the next command; no
  command reads it.
- These commands refuse a read-only buffer.

Not added, because no held page hints at them: undo, filling, tags,
spelling, shell and mail commands, abbreviations, registers, rectangles.

Tests: `psi/test_pmacs_commands.py` (one case or more per row).
Injections: `tools/injections/pmacs_commands.json`,
16 of 16 caught, OBSERVED 2026-12-26 (the failed set of each is in the
file; `first_term_of_the_line` needed a case of its own in test_terms: two
terms on one line).
