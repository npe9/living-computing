# The formula editor (論理式エディタ, RCN-formula_editor)

Built 2026-12-27 from TR-171 (1986; `docs/nonlocal/lit/trtm/tr0171.pdf`, 11
pp., read on the image; PDF pages here). The original was a prototype in
M-Prolog on FACOM OSIV/F4 (p3); no source is printed. This is a port to ESP in
a SIMPOS window: that it runs there is **INFERENCE** (it was the formula input
of the CAP proof system), what it does is **RECONSTRUCTED-FROM-MANUAL**.

Files: `psi/formula/program.esp` (the whole editor, in ESP), `psi/formula.py`
(the term reader and writer, files, drives), `psi/test_formula.py` (14 tests),
`tools/injections/formula.json` (12). Run: `python3 -I psi/formula.py run
session|move|horn|more [--png DIR]`; live, the system menu's `formula editor`.

## Commands

| Command | Source |
|---|---|
| `edt(Name).` edits the formulas `Name(...)`; `Name(F).`, `listing`, `halt` | p3; the last two OURS |
| `display`, `display(N)` | p4 Fig. 3, p5, p8 |
| `replace`, `exchange`, `insert_a/b`, `delete`, `move_a/b`, `copy_a/b` | p5, p8-9 |
| `variable`, `const`, `function` (names, `x_` for a beginning, a type after `:`) | p5; the colon OURS |
| `logical_op`, `op_dcl` with `yfy`, the associative type | p5 |
| `symbol_information`, of a name or a node, with type inference | p6 |
| `subst`, `rule`, `simplify`, `rule_information` | p6, p9-10 |
| `redo`, `undo`, `undo(N)`, `locate` and `*`, `end`, `quit` | p6-7 |

A node is given by number, by `*`, or by the subterm itself; a subterm in more
than one place is asked `OK(y/n)?` (p4-5).

## The oracle

- p8-10's session (five rules edited, then the associativity of `app` proved
  in six simplifications): every prompt number, formula, message and chosen
  rule as printed, spaces apart.
- p5's tree and `move_a`; p6's `subst` and `simplify`.
- p10-11's derivation of the subset program, all eleven lines, with `in`,
  `sub`, `all`, `=>`, `<=` for the page's signs.

## Findings, on the page itself

1. p8 has `insert_h`, a misprint of `insert_b` (p5 names the commands).
2. p8's first listing has rule 3 as `x.app(x.y,u)=...`, and `x.app(y,u)=...`
   from the next command on; ours starts from the second.
3. p10's `quit` lists `example(u=u).` first, but `edt(example)` had listed
   another formula. Ours lists what is stored.
4. p10's last rule reads `(p → true) = p`; the derivation's last step needs
   `(p ← true) = p`, which is what we give.

## Chosen here (INFERENCE unless marked)

- Priorities on the old 1-255 scale, from p5's 120 and 100; the default table
  OURS. `/` binds loosest of the arithmetic signs (p6 `a+b/x`, p11 `u.v/x`).
- `simplify` takes the first rule that matches; `n` tries the next. With no
  node, the first place from the outside in.
- Types: an integer has none of its own; an undeclared name has one unknown
  type throughout.
- `y` to "Do you save the definition ?" writes `me:Name.wff` (OURS).
