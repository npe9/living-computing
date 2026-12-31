# Edips, the structure editor (REC-S20)

Built 2026-12-27. No manual of Edips is held, so this is a **partial**
reconstruction: its design (TR-057 PDF p9, TR-087 PDF p8), a paragraph and a
screen (TM-143 PDF p3), and two more screens (TM-126 PDF p6, TM-125 PDF p4).
All in `docs/nonlocal/lit/trtm/`, read on the image.

Files: `psi/edips/program.esp` (the kernel), `psi/edips.py` (the text, the
transducer, the drive), `psi/test_edips.py` (21 tests),
`tools/injections/edips.json` (18). Run: `python3 -I psi/edips.py run [--png
DIR]`; live, the system menu's `edips`.

## What the sources give (RECONSTRUCTED-FROM-MANUAL)

- The window `editor_<n>`, its mode line `EDIPS(string)[61,28] PATH` and the
  message window (`reading...`, `PATH >read end`).
- The EDITOR MENU: kill, duplicate, move, visit_file, from_whiteboard,
  yank(show_kill); meta_kill, meta_duplicate, meta_move, write_file,
  to_whiteboard, file_name.
- Two modes, by character and by structure; the target pointed with the
  mouse, shown in reverse.
- The transducer: tokens by regular expressions in six categories, then
  operator precedence in three levels for ESP; the syntax user-definable.
- The status band's box shows the mode line while the editor's window is the
  selected one (TM-125 p4 Fig. 2; since 2026-12-27).
- "Customization with macro definition" and "failsoft with many recovery
  environments" (TR-057 p9, a line each): there are macros and an undo; their
  form is ours (below).

## What is ours

| Point | Choice | Label |
|---|---|---|
| `meta_` | the same order on the structure around the target | INFERENCE |
| a part of `a, b, c` | goes with its separator, and its neighbour is the target then: `1+2*3`, target 2, gives `1+3` (target 3) or leftwards `1*3` (target 1) | PRINTED, TM-090 PDF p52 Fig. 1 (D), (E): both the separator going with the part and the target moving to the neighbour (re-read on the page image 2026-12-30; injections no_target_after, never_leftwards, target_not_shifted); that the same holds for every infix chain, `a, b, c` among them, not only the printed `1+2*3`: INFERENCE |
| which way | the menu's kill rightwards, the DEL key leftwards | the two ways PRINTED; which is which INFERENCE |
| typing | puts the editor in string mode, the characters before the target | PRINTED, TM-090 PDF p53 §4; the place INFERENCE |
| clicks | one makes the token the target, one on the target widens it; a double click stretches a string target | OURS |
| the mode | changed by a click on the mode line | OURS |
| the user's grammar | `me:TYPE.grm` for a file of type TYPE (TM-126 p6 shows a `.grm` file); its form in `edips.py` GRAMMAR. TM-090 p.50-53 (4E-3/4E-4, 1985) prints a BNF with regular right-hand sides (`digit ::= "0" \| ... \| "9"`) and precedence written `relation > operator`; our form is not that one (docs/deep_sweep_followup_2026-12-29.md) | OURS |
| `exit`, the keys C-f C-b C-n C-p | | OURS |
| macros | `me:edips.mac`, a line each: `macro(t, [wider, duplicate]).` gives C-t those orders; a string is put in the text; `move` needs a click, so it is not taken. PRINTED since 2026-12-29 (TM-090 p.53, 4E-3 §5): a macro may not use a meta-command (undo, macro definition, mode change), so `mode` is no macro order; the page writes macros as clauses (`aaa_replace :- search('aaa'), !, replace(@), aaa_replace.`, `@` typed while it runs), which is not built (docs/deep_sweep_followup_2026-12-29.md) | OURS (the line form); PRINTED (no meta-commands) |
| recovery | C-u takes back the last change, a macro's as one | INFERENCE that this is meant; the key OURS |

## Findings

1. The mode line's pair is the text's columns and rows, not a position:
   TM-125 p4's window shows 27 rows under `[46,27]`.
2. The menu's fourth item reads `visit_file` at x4, not `insert_file` as
   `notes/trtm_progsys.md` had it (corrected there).

## The editor's own papers (read 2026-12-28)

TM-090 PDF p52-53 (「エディタ」) and p50-51 (「トランスデューサ」), IPSJ 30th
convention, 1985. Used above. Printed there and **not built**, because each would replace a
form of ours that works (owner question, `docs/trtm_findings_2026-12-28.md`):

- a macro is a Prolog-like clause over the editor's commands: `aaa_replace :-
  search("aaa"), !, replace(@), aaa_replace.` and `aaa_replace.`, where `@` asks the user;
- a grammar defines its tokens in BNF (`digit ::= "0" | "1"`) and its precedence by pairs,
  `relation > operator`; `>>` for a precedence the editor itself keeps.

## The graphics editor of REC-S20

`overview-e.tex` names a graphics editor in one paragraph. The PSI graphics
tool ([`drawing.md`](drawing.md)) is taken to be it, or its successor
(INFERENCE), so no second program was made. The pattern editor is taken to be
the font editor under its later name (`standin/pattern_editor.esp`, owner
2026-12-26). Document processing is still a name only.

## Owner decision (2026-12-27, "Do recommended")

`meta_kill`, `meta_duplicate` and `meta_move` act on the structure around the
target. The label stays INFERENCE: the sources give only the names.
