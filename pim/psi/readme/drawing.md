# The PSI graphics tool and its drawing-class generator (RCN-graphics_tool)

Built 2026-12-27 from TM-785, *PSI図形ツール 説明書* (東 吉郎, Aug 1989;
`docs/nonlocal/lit/trtm/tm0785.pdf`, 40 pp., all read on the image). Pages
here are PDF pages. ICOT's program is lost; the manual prints one program
the tool *generated* (p28-40), not the tool.

Labels: **RM** = RECONSTRUCTED-FROM-MANUAL, **INFERENCE**, **OURS**.

| File | What |
|---|---|
| `psi/drawing/program.esp` | the tool: `psi_drawing_tool` (p6), the orders, dialogues and click sequences |
| `psi/drawing/generator.esp` | `drawing_class_generator` (p25-27) |
| `psi/drawing/windows.esp` | the window classes |
| `psi/drawing/styled_graphics.esp` | p40's drawing-method forms, put into the session's `as_graphics` |
| `psi/drawing.py` | install, the models (each labelled), the files, the drives |
| `psi/draw_raster.py` | the dots of every figure |
| `psi/drawing_text.py` | the generated program's text (PRINTED) |
| `psi/test_drawing.py`, `tools/injections/drawing.json` | 27 tests, 15 injections |

Run: `python3 -I psi/drawing.py run figure|edit|image|generator [--png DIR]`;
`python3 -I psi/drawing.py text [--printed]`. The live session has both items.

## What runs

- **Start** (p6, p25): `{"PsiDraw", drawing##psi_drawing_tool}` and
  `{"DrawGen", drawing##drawing_class_generator}` in the login file's menu
  (PRINTED); `:drawing/1` and `:generate/1` (PRINTED). Installing from a
  floppy through the Librarian (p3) is not modelled.
- **The window** (p7 Fig. 2-2): command menu, figure window, attribute
  window, edit window; `* 図形 *` or `* イメージ *` says which program
  runs. Texts and order RM, dots OURS measured on the figure.
- **Every figure** (p13-16): circle, rectangle, fan, ellipse, line, arc, half
  and quarter ellipse (with the menus of Fig. 2-8, 2-9), graph, polygon, the
  five filled ones, characters by size or area, across or down (Fig. 2-10).
  A middle click takes the last point back, a right click stops, 取り消し
  returns to the state before the last drawing. The figure under way follows
  the mouse (INFERENCE; the manual says so of the frames).
- **Attributes** (p12-13): widths 1-4, five line styles, eight patterns, the
  frame, set / reset / xor / color. The colour window (Fig. 2-7) has add,
  change and exit. The colour board is in a manual not held, so a sheet for
  red, green and blue stands for it (OURS).
- **Edit window** (p8-11): scroll, `show` at 1/3 with its three clicks, `size`
  up to 2000 x 2000, a small canvas placed by a click, `grid` with its unit,
  `clear`, `close` to an icon, `exit`.
- **Editing figures** (p17-18): middle click selects, again for one under it;
  double middle opens 消去 移動 変更 コピー.
- **Editing images** (p19-21): Fig. 2-13's eight items, and by double click
  their options (transfer operation, magnify / expand, width, clipping).
- **Files** (p21-24): `.draw` and `.image`, the menus and sheets of
  Fig. 2-14 to 2-17, saving by mouse or by numbers.
- **The generator** (p25-28): Fig. 3-1's sheet with its defaults and errors,
  output to a file (a new version) or to a Pmacs buffer.

## The oracle

p40's data goes through our figure file and out of the generator letter for
letter. The generated program is compiled by `espc.py`, started from the
menu, and its `standard_window` equals the tool's canvas **dot for dot**
(two codes: the kl0 stand-ins and `draw_raster.py`). The template of p28-39
was read by eye by the same hand that wrote the code, so for those pages the
check is that the program compiles and draws, not a second reading.

## Findings

1. The printed program loses figures. With a base other than 0, as in the
   manual's own example (20, 30), `modify/6` fails for `draw_filled_fan`
   (it has the polygon's body) and `draw_characters` (it takes argument 2,
   the font, for the list), and has no clause for `draw_filled_polygon`. The
   figures are silently not drawn (run: `test_program_as_printed_loses_three`).
   The generator writes them repaired; the class slot `printed := yes` writes
   them as printed.
2. `get_font/4`'s second clause ends `!,` `;` (p37), which is not ESP.
3. p40's `draw_filled_ellipse` vector has six elements, one short.
4. The sixth argument of the filled methods (`docs/simpos/subsystems/gaps.md`
   G17) is the frame flag: INFERENCE from Fig. 2-6 item 4 and p40's 1 where
   held callers pass 0.
5. In kl0 a cut in one nature's clause does not stop the next nature's, so a
   mixin that takes a method first is undone by a caller that fails back.

## Not known, chosen here

- The `.draw` format: a text file (p21: copied with `copy_text`) of p40's
  `data/2` facts is INFERENCE; its `size` and `color_pairs` lines OURS. The
  `.image` format (width, height, rows, 1 = white) is OURS.
- `magnify` against `expand` (p20 names both, explains neither): whole
  multiples against any size, OURS.
- The rotation's pivot is the bottom-left corner: INFERENCE (p20 measures the
  angle there).
- The looks of the dashed styles and the names other than solid and dotted.
- One screen plane: a colour draws as `set`.

## Shared code

`psi/standin/coordinator.esp`: `take_mouse/2`, `leave_mouse/2` (OURS). A window
that asks for it gets middle clicks, double middle clicks and mouse moves;
every other window keeps the window manipulator.

## Owner decisions (2026-12-27, "Do recommended")

1. The generator writes the **repaired** program by default; the class slot
   `printed := yes` writes it as printed (finding 1).
2. The sheet for red, green and blue stands for the SIMPOS colour board,
   whose manual is not held.
