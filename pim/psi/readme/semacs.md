# SEMACS, the structure editor (RCN-semacs), rebuilt from TM-784 and TM-639

Built 2026-12-27. SEMACS (Syntax-directed Extension of pMACS, 1988-89) is
ICOT's structure editor on SIMPOS: Pmacs with a second mode, in which the
commands work on a syntax tree instead of on text. The user gives it the
grammar. No source is held. Every body is OURS, written to two reports,
both in git and read on the page images (page numbers are the printed
ones):

- **TM-784** (東 吉郎, 1989), install guide and command reference
  (`docs/nonlocal/lit/trtm/tm0784.pdf`, 57 PDF pages; in the manual part
  the PDF page is 9 more)
- **TM-639** (吉武 淳, 1988), design paper (`tm0639.pdf`, 9 PDF pages)

Files:

- Program: `psi/semacs/*.esp` (11 files); grammars `psi/semacs/tests/`
- Driver: `psi/semacs.py`; test: `psi/test_semacs.py` (29 tests, about
  65 s; its four classes run apart)
- Injections: `tools/injections/semacs.json` (20, first run under way)
- Screens: `docs/simpos/screens/semacs_*.png`

## Verdict

**RUNS-MATCHES against the worked examples and figures of TM-784, except
the blanks inside a line, where the manual's own copies differ.**

| Oracle | Result |
|---|---|
| Fig. 3-2, tree of `if x=0 then y:=0 else y:=1` | node for node |
| p23-24, the eleven area moves (a)-(i) | all as printed |
| p26, where a killed `A` can be put back | as printed |
| p28, reverse-replace-area called six times | (a)-(f) in order |
| p30, insert-forward and insert-backward | as printed |
| p31, holophrast, one level less, unholophrast | as printed |
| Figs. 4-2, 4-9, 5-1, structure-mode screens | layout character for character |
| Fig. 4-6, guide menu | the five printed lines, and a sixth (below) |
| Fig. 5-1, tree window; Fig. 5-7, a node expanded there | box for box, `$` apart |
| TM-639 Figs. 2.2-1, 2.2-2, 2.2-3 | as printed |
| p16, the layout for the printed `.ppi` | lines and indents; blanks differ |

Random programs are also parsed, laid out and parsed again (DERIVED).

## How it runs

`python3 -I psi/semacs.py run [--png DIR]` goes the manual's way:

1. The Librarian's Execute catalogues the program (OURS: the manual loads
   `semacs.ptf` from a floppy, which is lost).
2. `:pre_parse(#parser_generator).` in the debugger asks for a grammar's
   name and makes `Name.ldt` and `Name.gid` under `grm:` (p18).
3. `SEMACS` is chosen from the system menu, and the window is placed.
4. A session: string mode, structure mode, the tree window, the guide,
   files and buffers.

`python3 -I psi/semacs.py keys example 'read B;C:=A' C-n C-f` shows the
area after each key, without the screens.

## What is reconstructed, by label

RECONSTRUCTED-FROM-MANUAL:

- the grammar notation and the `.ppi` keywords (p12-17);
- both modes, the box, and what goes back to the tree (p20-22);
- every structure-mode command of the table on p47 but `print`, with its
  key: moving, deleting, yanking, searching, replacing, lists,
  holophrasting, the guide;
- a buffer keeps its mode, and a file opens in the mode it was saved in
  (p34-36);
- the tree window with its scroll commands, full names, subtrees and guide
  (p37-45).

INFERENCE:

- The parser is a left decision tree (`.ldt`), from TM-639's name for it:
  right sides with the same beginning are joined, the longest is tried
  first.
- `dum` puts its blank after a word, not after a symbol: `(a1 ,a2`, as
  the screens have it.
- A name may begin with a capital. The lexical rule (p12) says a small
  letter, but the manual's examples use A, B, C and D.
- `C-x h` marks all the text as the box (from Fig. 4-2's echo area).
- Where the area goes after an optional part or a list element is deleted;
  one yank stack for all windows; `C-z` asks for the child's number.

OURS: the contents of `.ldt`, `.gid` and a structure file; `test.ppi`,
read off the screens; the words `Syntax error`, and the cursor then put
where the parser stopped; `C-x C-z` to leave; sizes in the tree window.

## Findings

- **SEMACS is 157 classes and about 21,300 lines**, of which 64 classes and
  7,000 lines are its own (TM-639 p8, tables). The 93 classes and 14,300
  lines quoted in our survey until now are Pmacs's.
- `top` is `C-a` (p24, p47), not `C-u`.
- Fig. 4-6 leaves out the sixth right side, `'(' program ')'`.
- Fig. 3-1's copy has `=` for `:=`; Fig. 3-2 and TM-639 have `:=`.
- Fig. 5-8's copy has lost a `'('` that Fig. 3-4 has.
- Fig. 5-7 (iii) shows `t(na*` between the new parentheses, where its
  grammar can only give `argument`.

## Limits

- The program is in the package `user`, not `semacs`, and the grammar
  floppy's `bnf` and `test` files are not held: `test` here is Fig. 5-8's
  grammar and `example` Fig. 3-1's.
- `print` in the tree window (a hard copy) only beeps.
- The echo area has one line, the original's two.
- A line of the tree that is half out of view is not drawn.
- In a menu, "the mouse off the window" is a click outside it.
- `EXPUNGE` in the buffer list does nothing.
- Only buffers made in SEMACS can be selected in it.
- The mode line says `--Mid--` where Pmacs would give a percentage.
