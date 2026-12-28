"""ICOT's demonstration booklet for FGCS'88, demonstration 6A (EUODHILOS),
folios 6A-3 and 6A-4: what the four desktops show, transcribed from the
page images (docs/nonlocal/lit/fgcs/1988/FGCS88jp-demo/88jDEMO06a.pdf,
pages 3 and 4, 587 x 930 dots each, read enlarged, 2026-12-27).

Three kinds of text, each named where it stands:
  PRINTED        *_PRINTED, *_AXIOMS, the rules named there, *_PROOF, *_TREE:
                 letter for letter as the page has it
  RECONSTRUCTED  *_REST and the rules the page only names: what lies under a
                 window's edge, from the page's own formulas and steps
  OURS           a name or a key the page does not give

psi/euod.py enters the theories and runs the proofs on the held program;
psi/test_euod.py compares.  A mismatch is a FINDING there and in
psi/readme/euod.md, never a change here.
"""

SYMBOLS = dict(zip('∧∨⊃\x00¬⊥≡∀∃λ□◇', range(0x100, 0x10c)))
SYMBOLS.update({'∈': 0x10e, '×': 0x200, '≥': 0x201})        # its `~` (0x103) is not used: the key's own ~ (0x2141) is in the font too
# 6A-3's SOFT_KEYBOARD: the symbols on the ten-key pad, PRINTED
KEYPAD = {'⊃': '7', '∃': '8', '∀': '9', '∧': '4', '∨': '5', '⊥': '6', 'λ': '1', '□': '2', '◇': '3', '∈': '0'}

# dynamic logic's `×`, which no key has: the ten-key 0 in place of ∈ (OURS)
KEYPAD_DYNAMIC = {**{c: k for c, k in KEYPAD.items() if c != '∈'}, '×': '0'}

# 6A-3, `SYNTAX : intu_type`: the lines the window shows, letter for letter
INTU_TYPE_PRINTED = """judgement --> term1,contain,type;

term1 --> lambda,variable,".",term2;
term1 --> term2;

term2 --> variable,ope,term3;
term2 --> meta_var1,"(",meta_var,")";
term2 --> term3;

term3 --> "(",term1,")";
term3 --> not,term3;
term3 --> in,"(",term1,")";
term3 --> variable;
term3 --> constant;
term3 --> meta_var;

type --> type,imply,type1;
type --> type1;
"""
# below the window's edge, RECONSTRUCTED from the page's proofs and rules:
# what a type, a variable and each constructor are.  The names meta_* are
# the held program's metasymbols (DB/db1.esp:816-818), bind_op what it asks
# for a binder (PROOF/proof2.esp:1616).  A rule's X stands for a variable
# (its `λX.F(X)`).  The constructors, tightest first (INFERENCE from the
# parentheses the page's formulas have and lack, by the held unparser's
# rule, BUP/bup.esp make_string/7: `inr((λx.f@inl(x)))`, `P∨~P⊃⊥`)
INTU_TYPE_REST = """
type1 --> type1,or,type2;
type1 --> type2;

type2 --> "(",type,")";
type2 --> not,type2;
type2 --> atom_type;
type2 --> meta_type;

lambda --> "λ";
bind_op --> "λ";
contain --> "∈";
ope --> "@";
in --> "inl";
in --> "inr";
imply --> "⊃";
or --> "∨";
not --> "~";

variable --> "x";
variable --> "f";
variable --> meta_var;
constant --> "c";
meta_var --> "X";
meta_var --> "Y";
meta_var1 --> "F";
atom_type --> "P";
atom_type --> "⊥";
meta_type --> "A";
meta_type --> "B".

operator meta_var1,in;ope;lambda;not;or;imply;contain.
"""
# the rules: λI and def as printed in their windows (6A-3); ⊃E, inlI
# and inrI, named in the proof only, RECONSTRUCTED from its steps
# {name: (conclusion, side conditions, [(premise, assumption)..])}
INTU_TYPE_RULES = {
    'λI': ('λX.F(X)∈A⊃B', [('F(X)∈B', 'X∈A')]),
    '⊃E': ('Y@X∈B', [('Y∈A⊃B', ''), ('X∈A', '')]),
    'inlI': ('inl(X)∈A∨B', [('X∈A', '')]),
    'inrI': ('inr(X)∈A∨B', [('X∈B', '')])}
INTU_TYPE_REWRITING = {'def': ('~A', 'A⊃⊥')}

# Hoare logic, demo 6A folio 6A-4 (PRINTED): the SYNTAX window's text as far
# as its edge; the window INFERENCE_RULE shows `repeti`, REWRITING_RULE
# `arith`, AXIOM all four axioms (its first two letters under the cursor's
# mark: `true` is the proof's spelling)
HOARE_PRINTED = """h_formula --> formula,left_brace,program,right_brace,formula;

program --> program,semi_colon,program1;
program --> program1;

program1 --> assignment_statement;
program1 --> while,formula,"do",program,"od";
program1 --> if,formula,"then",program,"else",program,"fi";
program1 --> "(",program,")";

formula --> formula,imply,formula2;
formula --> formula2;

formula2 --> formula2,or,formula3;
"""
# below the edge, RECONSTRUCTED from the page's formulas; the constructors'
# priorities (tightest first) from the parentheses they have and lack:
# `(y+1)!`, `z*(y+1)`, `~y=x`, `z=y!∧~y=x`, `{(z:=1;y:=0);(while..od)}`,
# `whiley..do y:=y+1;z:=z*y od`
HOARE_REST = """formula2 --> formula3;

formula3 --> formula3,and,formula4;
formula3 --> formula4;

formula4 --> not,formula4;
formula4 --> "(",formula,")";
formula4 --> term,equal,term;
formula4 --> meta_var1,"(",term,")";
formula4 --> meta_var1,"(",replacement,")";
formula4 --> truth;
formula4 --> meta_formula;

term --> term,plus,term1;
term --> term1;
term1 --> term1,times,term2;
term1 --> term2;
term2 --> term2,factorial;
term2 --> "(",term,")";
term2 --> variable;
term2 --> constant;
term2 --> meta_term;

replacement --> term,slash,variable;

assignment_statement --> variable,assign,term;
program1 --> meta_program;

left_brace --> "{";
right_brace --> "}";
semi_colon --> ";";
while --> "while";
if --> "if";
imply --> "⊃";
or --> "∨";
and --> "∧";
not --> "~";
equal --> "=";
plus --> "+";
times --> "*";
slash --> "/";
factorial --> "!";
assign --> ":=";
truth --> "true";

variable --> "x";
variable --> "y";
variable --> "z";
variable --> meta_var;
constant --> "0";
constant --> "1";
meta_var --> "X";
meta_term --> "T";
meta_var1 --> "P";
meta_formula --> "F";
meta_formula --> "G";
meta_formula --> "H";
meta_program --> "A";
meta_program --> "B".

operator meta_var1;factorial;times;plus;equal;not;and;or;imply;slash,assign;semi_colon;while,if;left_brace.
"""
# repeti as printed; comp, conseq1 and conseq2, named in the proof only,
# RECONSTRUCTED from its steps (conseq2's and dn's names are cut off by the
# window's edge: OURS)
HOARE_RULES = {
    'repeti': ('F{whileGdoAod}F∧~G', [('F∧G{A}F', '')]),
    'comp': ('F{A;B}H', [('F{A}G', ''), ('G{B}H', '')]),
    'conseq1': ('F{A}H', [('F⊃G', ''), ('G{A}H', '')]),
    'conseq2': ('F{A}H', [('F{A}G', ''), ('G⊃H', '')])}
HOARE_REWRITING = {'arith': ('z*(y+1)=(y+1)!', 'z=y!'), 'dn': ('F', '~~F')}
HOARE_AXIOMS = ('true⊃1=0!', 'z=y!∧~(y=x)⊃z=y!', 'z=y!∧y=x⊃z=x!', 'P(T){X:=T}P(X)')
# FINDING: the held version refuses the page's schema ("This isn't an
# axiom/theorem."): its matcher wants the place named, `T for X`, as P(T/X)
# (PROOF/proof2.esp get_only_place/2, get_search_occ1/6, HELD), so P(T)
# and P(X) are P at two unrelated places.  The same schema in its notation:
HOARE_SCHEMA = 'P(T/X){X:=T}P(X)'

# Dynamic logic, demo 6A folio 6A-4 (PRINTED): the SYNTAX window's text as
# far as its edge, the rule `invar`, the rewriting rule `def`, all fourteen
# axioms
DYNAMIC_PRINTED = """dynamic_formula --> left_diamond,regular_program,right_diamond,formula3;
dynamic_formula --> left_box,regular_program,right_box,formula3;

formula --> formula,equivalence,formula0;
formula --> formula0;

formula0 --> formula0,imply,formula1;
formula0 --> formula1;

formula1 --> formula1,or,formula2;
formula1 --> formula2;

formula2 --> formula2,and,formula3;
formula2 --> formula3;

formula3 --> "(",formula,")";
formula3 --> not,formula3;
formula3 --> dynamic_formula;
"""
# below the edge, RECONSTRUCTED as Hoare's.  The priorities from the page's
# parentheses: a program is weaker than its box (`[(..;..)]`), `?` weaker
# than `>` and stronger than `;` (`(x>0?;z:=x×z)`), `*` stronger than `;`
# (`(..;..)*`), a box stronger than `=` and `⊃` (`[..](z×x!=n!)`)
DYNAMIC_REST = """formula3 --> term,relation,term;
formula3 --> meta_var1,"(",term,")";
formula3 --> truth;
formula3 --> meta_formula;

regular_program --> regular_program,semi_colon,regular_program1;
regular_program --> regular_program1;
regular_program1 --> regular_program1,star;
regular_program1 --> formula3,question;
regular_program1 --> variable,assign,term;
regular_program1 --> "(",regular_program,")";
regular_program1 --> meta_program;

term --> term,plus,term1;
term --> term1;
term1 --> term1,times,term2;
term1 --> term2;
term2 --> term2,factorial;
term2 --> "(",term,")";
term2 --> variable;
term2 --> constant;
term2 --> meta_term;

left_diamond --> "<";
right_diamond --> ">";
left_box --> "[";
right_box --> "]";
equivalence --> "≡";
imply --> "⊃";
or --> "∨";
and --> "∧";
not --> "~";
relation --> "=";
relation --> ">";
relation --> "≥";
semi_colon --> ";";
star --> "*";
question --> "?";
assign --> ":=";
plus --> "+";
plus --> "-";
times --> "×";
factorial --> "!";
truth --> "true";

variable --> "x";
variable --> "z";
variable --> "n";
variable --> meta_var;
constant --> "0";
constant --> "1";
meta_var --> "X";
meta_term --> "T";
meta_var1 --> "P";
meta_formula --> "P";
meta_formula --> "Q";
meta_formula --> "R";
meta_program --> "A";
meta_program --> "B".

operator meta_var1;factorial;times;plus;left_box,left_diamond;relation;not;and;or;imply;equivalence;question;star;assign;semi_colon.
"""
DYNAMIC_AXIOMS = ('[Q?]P≡(Q⊃P)', '[X:=T]P(X)≡P(T)', '[A;B]P≡[A][B]P', '<A;B>P≡([A]P∧[B]P)', 'P(X)∧X=T⊃P(T)',
                  'x=0⊃(x=0⊃true)', '(<(x=0)?>true)≡(x=0⊃true)', 'n≥0∧x=n+1⊃<(x>0)?>(x=n+1)',
                  'x=n+1⊃<z:=x×z>(x=n+1)', 'x=n+1⊃<x:=x-1>(x=n)', 'z×x!=n!∧x>0⊃[z:=x×z](z×(x-1)!=n!)',
                  'z×(x-1)!=n!⊃[x:=x-1](z×x!=n!)', 'x=n⊃[z:=1](z×x!=n!)', 'z×x!=n!⊃[(x=0)?](z=n!)')
# the proof's first leaf: no bracket on the page (so an axiom or a
# theorem), and not in the AXIOM window: an axiom here (OURS)
DYNAMIC_LEAF = 'z×x!=n!⊃[(x>0?)](z×x!=n!∧x>0)'
# invar as printed; comp2, named in the proof only, RECONSTRUCTED from its steps
DYNAMIC_RULES = {
    'invar': ('P⊃[A*]P', [('P⊃[A]P', '')]),
    'comp2': ('P⊃[A;B]R', [('P⊃[A]Q', ''), ('Q⊃[B]R', '')])}
DYNAMIC_REWRITING = {'def': ('~<A>~P', '[A]P')}

# 6A-3's proof on SHEET_OF_THOUGHT, PRINTED: {stage: (rule, its numbers, the
# judgement derived)}, from [x∈P]1 and [f∈(P∨(P⊃⊥))⊃⊥]2 (twice)
INTU_TYPE_PROOF = {
    'inlI': ('inlI', '1', 'inl(x)∈P∨(P⊃⊥)'),
    'imp_e': ('⊃E', '2,1', 'f@inl(x)∈⊥'),
    'lam_x': ('λI', '2', 'λx.f@inl(x)∈P⊃⊥'),
    'inrI': ('inrI', '2', 'inr((λx.f@inl(x)))∈P∨(P⊃⊥)'),
    'imp_e2': ('⊃E', '2', 'f@inr((λx.f@inl(x)))∈⊥'),
    'lam_f': ('λI', '', 'λf.f@inr((λx.f@inl(x)))∈(P∨(P⊃⊥)⊃⊥)⊃⊥'),
    'def1': ('def', '', 'λf.f@inr((λx.f@inl(x)))∈~(P∨(P⊃⊥)⊃⊥)'),
    'def2': ('def', '', 'λf.f@inr((λx.f@inl(x)))∈~(P∨~P⊃⊥)'),
    'def3': ('def', '', 'λf.f@inr((λx.f@inl(x)))∈~(~(P∨~P))')}

# FGCS'88 demo 6A, folio 6A-3 (PRINTED): the formula in the calculator's
# display and its answer
CALC_PRINTED = ('~~(p∨~p).', 'valid')

# 6A-3's wff_editor window (PRINTED): the formula drawn as a tree over its
# own text, {row: the labels, left to right}; each label over its letters
INTU_TYPE_TREE = {0: ('∈',), 1: ('λ', '~'), 2: ('f', '@', '~'), 3: ('f', 'inr', '∨'), 4: ('λ', 'P', '~'),
                  5: ('x', '@', 'P'), 6: ('f', 'inl')}

# 6A-4's Hoare proof (PRINTED): {stage: (the rule's name, None where the window's
# edge cuts it off, the judgement)}; it rests on no assumption, so `{}`
HOARE_PROOF = {
    'arith': ('arith', 'z=y!∧~y=x⊃z*(y+1)=(y+1)!'),
    'conseq_y': ('conseq1', 'z=y!∧~y=x{y:=y+1}z*y=y!'),
    'comp_body': (None, 'z=y!∧~y=x{y:=y+1;z:=z*y}z=y!'),
    'repeti': (None, 'z=y!{while~y=xdoy:=y+1;z:=z*yod}z=y!∧~(~y=x)'),       # the page's edge cuts the last `)`
    'dn': (None, 'z=y!{while~y=xdoy:=y+1;z:=z*yod}z=y!∧y=x'),
    'conseq_z': ('conseq1', 'true{z:=1}z=0!'),
    'comp_init': ('comp', 'true{z:=1;y:=0}z=y!'),
    'comp_all': (None, 'true{(z:=1;y:=0);(while~y=xdoy:=y+1;z:=z*yod)}z=y!∧y=x'),
    'hoare_proof': (None, 'true{(z:=1;y:=0);(while~y=xdoy:=y+1;z:=z*yod)}z=x!')}
# where each judgement begins, right of the first leaf `true⊃1=0!`, MEASURED
# on the page image enlarged 2.6 times (its dots; +-4)
HOARE_X = {'arith': 480, 'conseq_y': 660, 'comp_body': 828, 'dn': 760, 'conseq_z': 55, 'comp_init': 156,
           'comp_all': 382, 'hoare_proof': 652}
# its leaves: the axioms' instances, without a bracket on the page; the last,
# past the window's edge, from the last step (RECONSTRUCTED)
HOARE_LEAVES = ('true⊃1=0!', '1=0!{z:=1}z=0!', 'z=0!{y:=0}z=y!', 'z=y!∧~(y=x)⊃z=y!',
                'z*(y+1)=(y+1)!{y:=y+1}z*y=y!', 'z*y=y!{z:=z*y}z=y!', 'z=y!∧y=x⊃z=x!')

# 6A-4's dynamic logic proof, its right half (partial correctness), as far as
# the window shows it (PRINTED): {stage: (the rule, None where cut off, the
# visible beginning)}.  The left half (total correctness) lies past the
# other edge: only line ends show.
DYNAMIC_PROOF = {
    'comp_1': ('comp2', 'z×x!=n!⊃[(x>0?;z:=x×z)](z×(x-1)!=n!)'),
    'comp_2': (None, 'z×x!=n!⊃[((x>0?;z:=x×z);x:=x-1)](z×x!=n'),
    'invar': (None, 'z×x!=n!⊃[(((x>0?;z:=x×z);x:=x-1)*)](z×x!='),
    'comp_3': (None, 'x=n⊃[(z:=1;((x>0?;z:='),
    'dynamic_proof': (None, 'x')}
# what follows it, both halves joined (PRINTED, not reproduced): the last line
# is `x≥0∧x=n⊃<((z:=1;((x>0?;z:=x×z);x:=x-1))*;x=0?)>(z=n!)`.  FINDING (the
# page): read as written, its `*` repeats `z:=1` too; invar's line above has
# it on the loop's body alone, as the program needs.
