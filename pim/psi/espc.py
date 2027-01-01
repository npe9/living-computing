#!/usr/bin/env python3
"""An ESP compiler producing KL0 code and class templates: step 3 of the
SIMPOS route (docs/simpos/README.md §5).  OURS throughout: ICOT's ESP
compiler is lost, and nothing here is a copy of it.

    python3 -I psi/espc.py compile FILE.esp [--package P] [--listing]
    python3 -I psi/espc.py check [paragraph|kappa2|utter ...] [--tsv OUT]
    python3 -I psi/espc.py behave             compiled paragraph classes against paragraph.ptf

WHAT IT PRODUCES

The same in-memory form the loader (psi/librarian.py) builds from a .ptf:
a `Template` per class (natures, slot triples with their flags, the class,
instance and local predicates with their header kinds, the referenced
classes) whose predicates carry KL0 cells numbered as the loader numbers
them (pool constants from cell 13, after the 13 trailer terms; each
predicate's code after its 4 header cells).  The template also carries
its own constant pool (`Template.pool`), which psi/kl0.py uses instead of
reading a held record.  Templates are added to a `Librarian` and run by
`kl0.Machine` like loaded ones.

WHAT IT MAY EMIT

Only opcodes with a row in psi/kl0_opcodes.tsv, and only in the operand
patterns those rows say were witnessed (`Asm` checks every cell
against the table).  A construct that would need anything else is refused
with `CompileRefusal(construct, detail)`, naming the construct: e.g. `X/Y`
on two registers (blt 43 is witnessed only with its result over the second
operand, not emitted), a vector of one, or of five or
more, elements built in a body (not emitted yet: `{}`, two, three and four
are pmi b0, b2, b3, b4; kl0 has rows for b1, b5, b6, b7 since step 3e, but
espc does not use them), a negative integer immediate (sign
unwitnessed).  (`=\\=` compiles to blt 65 since 2026-12-01: see COMPARE.)

THE LANGUAGE (layers/ESP.md; TM-388 App. A grammar)

Parsed with the census reader (asm/simpos_census/esplex.py, the PRG
operator table, and espscan.parse_file's class splitter and include and
add_operator handling).  Compiled: class and instance slots (attribute,
component, `:= constant`, `is Class`, `(S := V :- Goals)`), natures with
`*`, class and instance methods, before and after demons, local
predicates, body disjunctions (as `$or$N` local predicates, kind 0x12),
cut, method sends `:m(R,...)`, slot access `O!s` and `O!s := V`, the
comparison macros, immediate arithmetic, and the constant macros `#C`,
`#"c"` and `R#"digits"`, and `with_macro` banks' plain clause-level rules
`Pattern => Expansion` (TM-388 §3.7.3; see "macro banks" below), the
back-quote `(T) and ``(T) (TM-388 p.71) and `-X` as blt 47 (p.69).  Not
compiled (refused by name): bank rules with when/where/with/by/`:-`, `==>`
and inserta/insertz (refused per predicate, 'macro rule'), a bare
`(C -> T)` outside a disjunction (`->` inside `;` compiles, as `C, !, T`
in its own $or$ clause), `relative_cut_and_fail(L)` for L other than 1,
`not`/`\\+`, `Class:m(...)` and `:Class:m(...)`, other constant macros
(`key#`, `mouse#`, ...), floats.

CODE SHAPE (OURS, shaped on the held code; see psi/readme/espc.md "The ESP
compiler" for what was measured)

- Registers: a method's receiver is the last argument register (A n-1)
  and the other arguments A0..A n-2 (MEASURED, psi/kl0.py); a local's
  arguments A0..  Temporaries are allocated target-first: a value that is
  an argument of the chunk's call goes into that argument's register when
  it is free, else into the lowest free register that is not a pending
  argument register; a scratch register (a slot name) is the lowest free
  one.  Arguments are put in descending register order, a live value in
  the way being moved first.  These rules reproduce the held cells of
  e.g. list_index_buffer get_contents/2 and icon_button set_position/3.
- Permanent variables (in two or more chunks) live in Y, numbered head
  arguments first (register order), then in order of first occurrence;
  the environment is allocated lazily, before the first instruction that
  needs it.
- Clauses: try_me_else / retry_me_else / trust_me chains, e4/e2/e0 or
  c4/c2/c0 by TRY_KIND's rule (F6 twelfth milestone), no
  first-argument indexing (the held code indexes; counted as a class of
  difference).
- Cut (MEASURED over paragraph and kappa, 2026-11-24): dc n=arity as the
  first goal; d2 as the last goal and d0 elsewhere without an
  environment; d5 for `!, fail` at the end; with an environment, d1
  (before any call) or d3 (after one) with n = the environment size, and
  d4 with n = 8 + the size as the last goal.

CHECKS (psi/test_espc.py pins them)

- `check`: per class, natures, slots and flags, the declared method and
  local sets (refused ones included) and the demon set against the held
  template; per predicate, the compiled cells against the held cells in a
  position-independent form, each pair classified (exact, registers only,
  moves and environment, clause order, indexing, held uses an opcode with
  no row in the table, other).  A `$or$N` is matched by where it is
  called from (`parent#k`), not by N: the held numbering is not the
  source's order.
- `behave`: the compiled paragraph classes alone in a library against
  paragraph.ptf alone: test_kl0.py's calls, then kl0's census of the
  .ptf's methods called the same way on the compiled classes.
- `standins()`: psi/standin/*.esp compiled into package `simpos` and
  flagged, so kl0 refuses a method a stand-in lacks as a SIMPOS call.
"""
import collections
import io
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'asm'))
sys.path.insert(0, os.path.join(HERE, '..', 'asm', 'simpos_census'))
import esplex  # noqa: E402
import espscan  # noqa: E402
import ptfdump as P  # noqa: E402
import librarian as LB  # noqa: E402

sys.setrecursionlimit(50000)
TSV = os.path.join(HERE, 'kl0_opcodes.tsv')


class CompileRefusal(Exception):
    """A construct the compiler will not translate (no witnessed opcode,
    or not modelled).  CONSTRUCT is a short name, ranked in reports."""

    def __init__(self, construct, detail=''):
        Exception.__init__(self, '%s: %s' % (construct, detail))
        self.construct, self.detail = construct, detail


# --------------------------------------------------------------------------
# the opcode table: what may be emitted

def witnessed():
    import csv
    with open(TSV) as f:
        rows = [r for r in csv.DictReader(f, delimiter='\t') if r['witness'].strip()]
    return {(r['class'], r['opcode']): r['mnemonic'] for r in rows}


WITNESSED = witnessed()


# --------------------------------------------------------------------------
# terms (esplex nodes are lists: [kind, payload..., line])

def kind(t):
    return t[0]


def is_var(t):
    return t[0] == 'var'


def is_void(t):
    return t[0] == 'var' and t[1] == '_'


def atom_name(t):
    return t[1] if t[0] in ('atom', 'qatom') else None


def num_value(t):
    """An integer literal, or None (floats and 0'c refused elsewhere)."""
    if t[0] != 'num':
        return None
    s = t[1]
    try:
        return int(s)
    except ValueError:
        pass
    if s.startswith("0'") and len(s) == 3:
        return jis_code(s[2])
    raise CompileRefusal('float constant', s)


def num_term(t):
    """('int', v), or ('flt', x) for a decimal float `I.D` (MENDELS,
    2026-11-27: the ESP manual's form integer.decimal, program-e.tex
    255-258, PRINTED), or with an exponent (below).  A float is
    put by pmi a8 with a float cell after it (Body.to_reg)."""
    s = t[1]
    if isinstance(s, str) and '.' in s:
        i, _, d = s.partition('.')
        # `-I.D` (the edit-the-expanded-object step, 2026-12-01): the
        # lexer's `-` right before the digits, as for a negative integer
        # (MENDELS sin_cos.esp:85 theta_chk_sin `-0.001`, :164
        # theta_chk_cos `-0.0001`).  LABEL: INFERENCE (the manual's float
        # form has no sign; a negative integer literal reads the same way)
        if i.startswith('-'):
            i = i[1:]
        # the exponent form `I.DeN` (DESQ, IFS No.64, 2026-12-26: slong.esp:30
        # `ZZ1 < 1.0e-5, ZZ1 > -1.0e-5`, HELD-SOURCE; INFERENCE that it is
        # the value D reads as; the manual prints no exponent form)
        if i.isdigit() and re.fullmatch(r'\d+([eE][+-]?\d+)?', d):
            return ('flt', float(s))
    return ('int', num_value(t))


_PUNCT_INV = {v: k for k, v in P.PUNCT.items()}


# The key and mouse constant macros (window.md §3.5; gap G2).  Since
# 2026-12-30 the VALUES are PRINTED: TM-388 (ESP Guide, Uchida, 1987)
# App. E "KEYBOARD CODE ENTRY TABLE", PDF pp.160-162 (folios 148-150),
# read on the page images (owner decision 2026-12-30: adopt the table whole;
# deep_sweep_phase2_2026-12-30.md row 2, C5/C6).  A later release kept it:
# HELD, EUODHILOS DEF/def.esp code_man's jacmcm/5 table (145 rows, every
# cell the same; psi/test_euod.py HeldKeyTable).  Until then the values were OURS
# (16#8001.. for the named keys, pf#N 16#8100 + N, meta# / keypad# /
# control_meta# at 16#8300 / 16#8200 / 16#8400 + the character).
#   - mouse#B is the ATOM named `mouse#B`: PRINTED (p.162 lists
#     mouse#l -> 'mouse#l' ... mouse#rr) and HELD (the atom names are in the
#     symbol tables of the held .ptf of kappa, papyrus, paragraph, pimfep,
#     pimmutil, tour, mpsicsp and pimmcsp: notes/ptf.md W4).
#   - key#N (p.162, hex): bell 7, bs 8, tab 9, lf A, cr D, esc 1B, del 7F,
#     help 88, abort 89, up 8F, down 90, left 91, right 92, enter FF.  The
#     held cells witness key#lf = 10 (kappa2 DUMP.ESP dumpLine/6) and
#     mouse#r the atom (KMACS2.ESP), test_espc.py MacroBank.test_kappa2.
#     key#etx 3 is not on the page: OURS, = control#"c" (p.160's control
#     column).
#   - pf#N = 16#80 + N, N 0..18 (p.162).  The table is not all distinct:
#     help = pf#8, abort = pf#9, up/down/left/right = pf#15..18 (the PSI
#     keyboard's arrow keys are PF15-18; INFERENCE from the codes), and the
#     meta column gives meta#bs = 88 = help, meta#del = FF = enter.  A held
#     program agrees for its release: EUODHILOS DEF/def.esp:1570-1571
#     (psi/euod.py text/1's numbering) comment pf#8 as help and pf#9 as
#     abort, and its key table draws pf#0..7 and pf#10..14 with the glyph
#     codes 16#0080..87 and 16#008A..8E, the printed pf codes.
#     Consequence: a stand-in that binds two of the aliases sees one key
#     (pf#16 is key#down in standard_editor's and kana_kanji_keyboard's
#     conversion keys, so the down arrow is PF16 there).
#   - control#"c" = the letter's ASCII code & 1F (p.160 control column,
#     upper and lower case alike; @ [ ] \ ^ _ -> 0 1B 1D 1C 1E 1F).
#   - meta#"c" = the ASCII code | 80 (pp.160-161 meta columns, every
#     printing ASCII character; the space, which EUODHILOS's software
#     keyboard names as meta#" " (DEF/def.esp:1390), is not printed: the
#     same rule, A0, INFERENCE); meta#<named key> = p.162's meta column
#     (the key's code | 80 for bell..del, the code itself for help..enter).
#   - control_meta#"c" = control#"c" | 80 (p.160 control-meta column, the
#     letters and @ [ ] \ ^ _).  Other characters: not printed; the same
#     rule, INFERENCE.
#   - keypad#"c" = the ASCII code | 80 for "0".."9", ",", "-", "."
#     (p.162: B0..B9, AC, AD, AE; so keypad#"0" = meta#"0").  Other
#     characters: not printed; the same rule, INFERENCE.
#   - Characters themselves reach a program as JIS codes (p.160's JIS kanji
#     column, 16#2121..16#7E7E), so every code in this table is below every
#     character's (CIL es_trc.esp:773-775 "pmacs_command allows
#     control_code and meta_code": `Code < key#enter`).
#   - the modified pf families stay refused (no caller on a milestone's
#     route).
MOUSE_NAMES = ('l', 'll', 'm', 'mm', 'r', 'rr')
KEY_CODES = {'bell': 0x07, 'bs': 0x08, 'tab': 0x09, 'lf': 0x0A, 'cr': 0x0D, 'esc': 0x1B,
             'del': 0x7F, 'help': 0x88, 'abort': 0x89, 'up': 0x8F, 'down': 0x90,
             'left': 0x91, 'right': 0x92, 'enter': 0xFF, 'etx': 3}
PF_BASE = 0x80
META_BIT = 0x80
KEYPAD_PRINTED = '0123456789,-.'


def modified_code(family, c):
    """meta#"c", control_meta#"c" or keypad#"c" for one ASCII character C
    (TM-388 App. E, see the table above), or None"""
    o = ord(c)
    if not 0x20 <= o < 0x7F:          # the space: not printed, the same rule (INFERENCE)
        return None
    if family == 'control_meta':
        return (o & 0x1F) | META_BIT
    return o | META_BIT                 # meta, keypad


def key_constant(family, b):
    """mouse#B, key#N, control#"c", pf#N (see the table above), or None."""
    name = atom_name(b) if b[0] in ('atom', 'qatom') else None
    if family == 'mouse' and name in MOUSE_NAMES:
        return ('atom', 'mouse#' + name)
    if family == 'key' and name in KEY_CODES:
        return ('int', KEY_CODES[name])
    if family == 'pf' and b[0] == 'num' and 0 <= int(b[1]) <= 18:
        return ('int', PF_BASE + int(b[1]))
    if family == 'control' and b[0] == 'str' and len(b[1]) == 1 and 0x40 <= ord(b[1].upper()) <= 0x5f:
        return ('int', ord(b[1].upper()) & 0x1f)
    # EUODHILOS (IFS No.28, 2026-12-10): keypad#"c" (the ten-key pad,
    # DEF/def.esp:441-444 compares `keypad#"0" =< Code, Code =< keypad#"9"`,
    # so the digits are in order, as printed), meta#"c" (DB/db3.esp:649
    # `:execute_command(Editor,meta#"<")`, the software keyboard's tables)
    # and control_meta#"c" (the software keyboard's key list, vkey_window
    # get_key_list/4).
    if family in MODIFIED_FAMILIES and b[0] == 'str' and len(b[1]) == 1:
        v = modified_code(family, b[1])
        if v is not None:
            return ('int', v)
    # argus_v (IFS No.31, 2026-12-26): a modified named key, meta#del
    # (if_util.esp io_line write/2, the line editor's word delete): p.162's
    # meta column, FF.  control_meta# and keypad# of a named key are not
    # printed: refused.
    if family == 'meta' and name in KEY_CODES and name != 'etx':
        return ('int', KEY_CODES[name] | META_BIT)
    return None


MODIFIED_FAMILIES = ('keypad', 'meta', 'control_meta')


def jis_code(c):
    """The 16-bit JIS code of one character, as ptfdump.ch decodes it:
    0x23xx for ASCII letters and digits, 0x21xx for the punctuation table,
    the JIS X 0208 code (EUC-JP bytes less 0x8080) otherwise."""
    if c.isascii() and c.isalnum():
        return 0x2300 | ord(c)
    if c == '\n':
        # A line break inside a string literal (EUODHILOS, IFS No.28,
        # 2026-12-10: BUP/bup.esp:170-174 and the other class texts its
        # parser generator writes with putl/2, a `"class ",C," has` string
        # running over lines): code 10, the PSI text's line end (INFERENCE:
        # editor_text_buffer.esp's lines end at 10, key#lf; simpos_fs
        # text_of reads 10 as a line break).  Before, refused.
        return 10
    if c in _PUNCT_INV:
        return 0x2100 | _PUNCT_INV[c]
    if esplex.PUA_7E + 0x21 <= ord(c) < esplex.PUA_7E + 0x7f:
        # JIS row 0x7E, read by esplex.jis_decode from 0xFE + a byte (GOG
        # DISPPBMS.esp, 2026-12-10; INFERENCE, see there)
        return 0x7e00 | (ord(c) - esplex.PUA_7E)
    if 0x100 <= ord(c) - esplex.PUA_USER < 0x300:
        # a user's own character (EUODHILOS, 2026-12-27; esplex.jis_decode)
        return ord(c) - esplex.PUA_USER
    if esplex.PUA_ROWS <= ord(c) < esplex.PUA_ROWS + 0x80 * len(esplex.ROWS):
        # the PSI's own rows 0x29-0x2f (sme, 2026-12-27; esplex.euc_rows)
        row, low = divmod(ord(c) - esplex.PUA_ROWS, 0x80)
        return (esplex.ROWS[0] + row) << 8 | low
    try:
        b = c.encode('euc_jp')
    except UnicodeEncodeError:
        raise CompileRefusal('character', 'no JIS code for %r' % c)
    if len(b) != 2:
        raise CompileRefusal('character', 'no two-byte JIS code for %r' % c)
    return (b[0] & 0x7f) << 8 | (b[1] & 0x7f)


def jis_text(s):
    """A source string as the loader reads the held one back (ptfdump.ch
    of each 16-bit JIS cell)."""
    return ''.join(P.ch(jis_code(c)) for c in s)


def atom_text(name):
    """An atom's name as the held loader reads a template's symbol: each
    character outside ASCII as its 16-bit JIS cell (jis_text, `<hhhh>` for
    a kanji); an ASCII name unchanged.  KNOWN-PLAINTEXT: the held
    templates' symbols are those cells (asm/ptfdump.py ch), so a kanji
    atom of compiled code is the same atom as the held code's, and kl0's
    get_atom_string/3 makes its string from the codes.  txtstrct
    (2026-12-08): analyz_sty.esp's atoms `叙述文`, `二者択一` ... became
    strings (make_wmdat.esp :get_atom_string(#symbolizer, Stype1, S));
    before, the name was kept as read and the string refused"""
    if name.isascii():
        return name
    try:
        return jis_text(name)
    except CompileRefusal:
        return name


def flat(t, op=','):
    if t is not None and t[0] == 'cmp' and t[1] == op and len(t[2]) == 2:
        return flat(t[2][0], op) + flat(t[2][1], op)
    return [] if t is None else [t]


def unquoted_goal(t):
    """A goal written under a back-quote, `` `G `` or ``` ``(G) ```: G.  The
    back-quote only keeps G from macro expansion (TM-388 §3.7.2 (5), p.71),
    which is over when goals are read.  examds (IFS No.67, 2026-12-27):
    know_win.esp:89 `` `! `` and Univ.esp's rule, whose expansion is the goal
    ``` ``(:univ(#univ,X,Y)) ```; before, the built-in `/1 (refused)"""
    while t[0] == 'cmp' and t[1] in ('`', '``') and len(t[2]) == 1:
        t = t[2][0]
    return t


def flat_vector(t):
    """the elements of a vector `{..}`: its comma spine, stopping at a
    comma term the source bracketed (esplex.Paren: `{a,(b,c)}` has two
    elements, the second the term (b,c); 2026-12-04, the MENDELS
    TSL-edges step, setting.esp:1305)"""
    if t is not None and t[0] == 'cmp' and t[1] == ',' and len(t[2]) == 2 \
            and not isinstance(t, esplex.Paren):
        return flat_vector(t[2][0]) + flat_vector(t[2][1])
    return [] if t is None else [t]


def keep_paren(old, new):
    """NEW marked esplex.Paren when OLD was (a rebuilt bracketed comma)"""
    return esplex.Paren(new) if isinstance(old, esplex.Paren) else new


def alternatives(t):
    """The alternatives of a disjunction: its RIGHT spine only.  `;` is
    xfy, so `A ; B ; C` (and `A ; (B ; C)`) is one $or$ of three clauses,
    but a parenthesised disjunction in the LEFT argument, `(A ; B) ; C`,
    is a goal of the first alternative and becomes its own $or$.
    MEASURED on the held code: all seven left-nested disjunctions in the
    census sources get the held $or$ paths and arities (psi/readme/espc.md
    "Nested disjunctions and the cut in a `$or$`"), e.g. kappa2 stwin.esp
    `:get_number/3` (`((equal_string(N,""),!,fail ; ...) ; N = abort)`:
    held get_number/3.35#1 is c4 / call #1#1 / c0 / get abort, and #1#1
    holds the `!, fail` (d5) and the send), and paragraph p_menu.esp
    as_view_select_window `:read/2` (its X-range $or$s sit at
    #1#1#1#1#1-3).  The same read/2 has a parenthesised RIGHT argument,
    `A ; (B ; C)`, kept as one $or$ (held #1#1 has arity 3, not the 4 a
    separate $or$ would share).  It matters because a cut is local to its
    $or$ (TM-388 4.6 p.111): held, `(A, !, fail ; B) ; C` still tries C."""
    out = []
    while t[0] == 'cmp' and t[1] == ';' and len(t[2]) == 2:
        out.append(t[2][0])
        t = t[2][1]
    return out + [t]


def if_then(t):
    """An alternative `C -> T` of a disjunction -> `C, !, T`.  `->` is an
    operator of TM-388 (App. B p.142, xfy 1040, below `;` at 1150), whose
    meaning the manual does not print (§5.2 pp.119-120 says ESP has no IF
    THEN ELSE and writes it `Q :- P, !, S1; Q :- S2`).  The held code
    gives it: the $or$ clause is C, a cut, T, e.g. kappa2 IXMRSRHV.ESP
    `(Status = found -> Set_position = @rsr_mini_set_posi ; true)` is held
    point_forward_or_backward_RSR/8.11#1: e4 / get found / d0 / put 2047
    / f0 / e0 / f0.  The cut is local to the $or$ (kl0's own barrier), so
    it removes the later alternatives and C's own.  A chain `C1 -> T1 ;
    C2 -> T2 ; E` is one $or$ of three clauses (held kappaBFM_MDB_manager
    delete_buffer_object_1/5.11#1: c4 .. d0 .. c2 .. d0 .. c0).  Anything
    else is returned as it is."""
    if t[0] == 'cmp' and t[1] == '->' and len(t[2]) == 2:
        c, th = t[2]
        return ['cmp', ',', [c, ['cmp', ',', [['atom', '!'], th]]]]
    return t


def split_never_bound(head, body):
    """BODY with each occurrence of a never-bound variable that the clause
    writes only as a side of identity tests given a name of its own.  cbcdss
    k_repair.esp:529-534 one_term_input_/4 (2026-12-27): `Name \\== [],
    Name \\== {}`, in both alternatives, Name written nowhere else (a slip in
    the held source: Data is what it reads).  A variable tested twice is as
    unbound at each test as one tested once, and never_bound_identity takes
    a singleton; so each occurrence becomes one (`Name$1`, `Name$2`; `$` in
    no source name).  Same meaning and same form as there."""
    tests, other = {}, set(v for h in head for v in vars_of(h))

    def walk(t):
        if t[0] == 'cmp' and t[1] in (',', ';', '->', '$repeat', 'not', '\\+'):
            for x in t[2]:
                walk(x)
        elif t[0] == 'cmp' and t[1] in NEVER_BOUND_OPS and len(t[2]) == 2:
            a, b = t[2]
            for x, y in ((a, b), (b, a)):
                if x[0] == 'var' and x[1] != '_' and x[1] not in vars_of(y):
                    tests[x[1]] = tests.get(x[1], 0) + 1
                else:
                    other.update(vars_of(x))
        else:
            other.update(vars_of(t))
    walk(body)
    names = {n for n, k in tests.items() if k > 1 and n not in other}
    if not names:
        return body
    count = {}

    def side(x):
        if x[0] == 'var' and x[1] in names:
            count[x[1]] = count.get(x[1], 0) + 1
            return ['var', '%s$%d' % (x[1], count[x[1]])] + list(x[2:])
        return x

    def put(t):
        if t[0] == 'cmp' and t[1] in (',', ';', '->', '$repeat', 'not', '\\+'):
            args = [put(x) for x in t[2]]
            if all(a is b for a, b in zip(args, t[2])):
                return t
            new = ['cmp', t[1], args] + list(t[3:])
            return esplex.Paren(new) if isinstance(t, esplex.Paren) else new
        if t[0] == 'cmp' and t[1] in NEVER_BOUND_OPS and len(t[2]) == 2:
            args = [side(x) for x in t[2]]
            if args[0] is not t[2][0] or args[1] is not t[2][1]:
                return ['cmp', t[1], args] + list(t[3:])
        return t
    return put(body)


def expand_not(t):
    """`not(G)` (and `\\+ G`) -> `(G, !, fail ; true)`, in every goal
    position (inside `,`, `;` and `->`), before the disjunctions are
    numbered, so it is a $or$ of its own in source order.  KNOWN-PLAINTEXT
    (MENDELS's create step drives, 2026-11-28): kappa2 VOL2.ESP:39-40
    `:initialize(Obj, ...):- not(:mounted(Obj)), ...` is held as
    kappa##kappaFLM_LOGICAL_volume initialize/5 calling $or$0/1 @41, whose
    cells @313-319 are `c4 01 00 02` (try_me_else), `5f 00`, the send
    mounted/1, `d6` (cut_env_fail), `c0` (trust_me), `f0` (proceed): the
    goal, `!, fail`, else true (espc emits d5 for `!, fail`, as before).
    The meaning: negation as failure (TM-388)."""
    if t[0] == 'cmp' and t[1] in ('not', '\\+') and len(t[2]) == 1:
        g = expand_not(t[2][0])
        ln = list(t[3:])                # the not/1's source line, kept
        return ['cmp', ';', [['cmp', ',', [g, ['cmp', ',', [['atom', '!'] + ln, ['atom', 'fail'] + ln]] + ln]] + ln,
                             ['atom', 'true'] + ln]] + ln
    if t[0] == 'cmp' and t[1] in (',', ';', '->') and len(t[2]) == 2:
        a, b = expand_not(t[2][0]), expand_not(t[2][1])
        if a is t[2][0] and b is t[2][1]:
            return t                    # no not/1 inside: the term itself
        return ['cmp', t[1], [a, b]] + list(t[3:])
    return t


def split_repeat(t):
    """`G1, ..., repeat, Rest` -> `G1, ..., '$repeat'(Rest)`: the goals
    after a `repeat` become a $or$ of one clause whose code begins with the
    repeat, `c5 n 00 00` (try, its target the next cell but one) and `c2 00
    ff fe` (retry_me_else to itself), then Rest.  KNOWN-PLAINTEXT
    (MENDELS, 2026-11-27): paragraph##view_selector :read/2 (p_MAIN.esp
    403-414 `:get_at(..), repeat, :get(..), melt(..), ...`) is held as a
    call of $or$4/3, whose @d32 is `c5 03 00 00`, @d33 `c2 00 ff fe`, then
    the allocate and the goals after repeat; kappa##kappaIVT_new_index
    $or$0/1 @811 the same (kl0_opcodes.tsv rows c5, c2).  Inside a
    disjunction's alternatives too."""
    if t[0] == 'cmp' and t[1] == ';' and len(t[2]) == 2:
        return ['cmp', ';', [split_repeat(t[2][0]), split_repeat(t[2][1])]]
    if t[0] == 'cmp' and t[1] == '->' and len(t[2]) == 2:
        return ['cmp', '->', [split_repeat(t[2][0]), split_repeat(t[2][1])]]
    gs = flat(t)
    for i, g in enumerate(gs):
        if g[0] == 'atom' and g[1] == 'repeat':
            rest = gs[i + 1:] or [['atom', 'true']]
            r = rest[-1]
            for x in reversed(rest[:-1]):
                r = ['cmp', ',', [x, r]]
            r = ['cmp', '$repeat', [split_repeat(r)]]
            out = gs[:i] + [r]
            break
    else:
        if len(gs) == 1:
            return t
        out = [split_repeat(g) if g[0] == 'cmp' and g[1] in (';', '->') else g for g in gs]
    r = out[-1]
    for x in reversed(out[:-1]):
        r = ['cmp', ',', [x, r]]
    return r


# the tests the held compiler compiles as a test-and-branch (blt f0/f2 ==,
# f4 <, f5 >=, e0 atom/1, e1 integer/1, e6 unbound/1, and their mirrors).
# `=\=` has one (f3, held paragraph dev string_to_term/3 @b6, dev.esp:71)
# but no held `C -> T` with it peeled into its caller, so it is not here
BRANCH_TESTS = {'==', '\\==', '<', '>', '=<', '>=', 'atom', 'integer', 'unbound'}


def peels_into_caller(t):
    """True when the held compiler (MEASURED on kappa2, psi/readme/espc.md
    "If-then-else") inlines disjunction T into its caller: T is the last
    goal of its clause and its first alternative is `C -> Then` with C a
    single test that has a test-and-branch form.  The test then branches
    in the caller, Then follows it inline, and the else is the rest
    (a $or$ when two or more alternatives remain).  espc still compiles
    the $or$; check() does not pair the caller's disjunctions."""
    a = alternatives(t)[0]
    if not (a[0] == 'cmp' and a[1] == '->' and len(a[2]) == 2):
        return False
    c = flat(a[2][0])
    return len(c) == 1 and c[0][0] == 'cmp' and c[0][1] in BRANCH_TESTS


def vars_of(t, acc=None):
    """Named variables of T in order of first occurrence ('_' excluded)."""
    if acc is None:
        acc = []
    k = t[0]
    if k == 'var':
        if t[1] != '_' and t[1] not in acc:
            acc.append(t[1])
    elif k == 'cmp':
        for a in t[2]:
            vars_of(a, acc)
    elif k == 'list':
        for a in t[1]:
            vars_of(a, acc)
        if t[2] is not None:
            vars_of(t[2], acc)
    elif k == 'brace':
        vars_of(t[1], acc)
    return acc


def var_count(t, acc):
    k = t[0]
    if k == 'var':
        if t[1] != '_':
            acc[t[1]] += 1
    elif k == 'cmp':
        for a in t[2]:
            var_count(a, acc)
    elif k == 'list':
        for a in t[1]:
            var_count(a, acc)
        if t[2] is not None:
            var_count(t[2], acc)
    elif k == 'brace':
        var_count(t[1], acc)
    return acc


# --------------------------------------------------------------------------
# macro banks (TM-388 §3.7.3 pp.72-75, PDF pp.84-87)
#
# SOURCED: a class `with_macro Bank` has its clauses expanded by the bank's
# clause-level macros, which apply "for an argument of the head part ...
# and for a goal and its argument of the body part" (p.72); a rule is
# `Pattern => Expansion [when G] [where T] [with Clauses] [by Obj] [:- Cond]`
# (p.73); with no when/where the pattern is simply replaced (p.62, p.74);
# a bank inherits the banks of its `nature` (p.74).  Expansion is top-down
# (TM-388 §3.7, layers/ESP.md §7): a term is tried before its arguments.
# MEASURED (kappa2, 2026-11-24): 3,895 of its rules are plain `P => E`
# (3,811 of them `@name => constant`); 15 carry `:-` and one is `==>`.
# OURS: rules are tried in the bank's own order, then its natures'
# (depth first, first rule wins); a matched term's expansion is expanded
# again; variables of an expansion that the pattern does not bind are
# renamed apart per use; slot initial values and slot-initialisation
# bodies are expanded like clause arguments.  A rule with a tail (when,
# where, with, by, `:-`) or a class-level `==>` rule is not modelled: a
# predicate whose clause matches one is refused ('macro rule').  A
# back-quoted term follows p.71 (MENDELS's expand_mdl step, 2026-11-30):
# ``(T) is not expanded at all, `(T) only below T's own functor; before,
# it was refused.

MACRO_TAILS = ('when', 'where', 'with', 'by', ':-')

# Clause insertion (PRINTED, ESPtex program-e.tex:7577-7626, "(4) Clause
# insertion"): a bank's `:- inserta(Type, Clauses)` / `:- insertz(Type,
# Clauses)` puts Clauses (`;`-separated) into every class `with_macro` the
# bank, Type c (class methods), i (instance methods) or l (local
# predicates); inserta's before the class's own clauses, insertz's after
# (Example 10: p(0); p(1) inserted by inserta, p(2); p(3) the class's,
# p(4) by insertz).  "The insertion statement applies according to the ESP
# inheritance rules": a bank's natures' insertions apply too.  OURS: the
# order among several banks' insertions is MacroBank's lookup order (the
# bank's own, then its natures', depth first); the inserted clauses are
# then macro-expanded as the class's own (they name the bank's macros,
# kwic-esp v2_macro.mac:192-201).  KWIC (IFS No.47, 2026-12-12) is the
# first held user: member/2, SIZE_OF_LIST/3, GET_QUEUE_CONTENTS/2, ...
# are inserted local predicates, not built-ins.
INSERT_SECTION = {'c': 'class', 'i': 'instance', 'l': 'local'}


def inserted_clauses(bank):
    """-> (inserta clauses, insertz clauses), class-definition clause
    dicts, of BANK's insertion statements (INSERT_SECTION)"""
    out = {'inserta': [], 'insertz': []}
    for name, op, typ, cl in bank.inserts:
        items, t = [], cl
        while t[0] == 'cmp' and t[1] == ';' and len(t[2]) in (1, 2):
            # a `;` before the closing parenthesis (v2_macro.mac:451-454,
            # HELD) reads as a postfix `;` on the last clause
            if len(t[2]) == 1:
                t = t[2][0]
                continue
            items.append(t[2][0])
            t = t[2][1]
        items.append(t)
        for term in items:
            line = term[-1] if isinstance(term[-1], int) else 0
            try:
                c = item_clause(term)
            except CompileRefusal as e:
                c, why = None, str(e)
            else:
                why = 'not a clause'
            if c is None or c[0] == 'macro':
                raise CompileRefusal('macro rule', 'bank %s line %s: %s inserts %s' % (name, line, op, why))
            role, kind, nm, head, body = c
            sec = INSERT_SECTION[typ]
            if (kind == 'local') != (sec == 'local'):
                raise CompileRefusal('macro rule', 'bank %s line %s: %s(%s) of a %s clause' % (
                    name, line, op, typ, kind))
            out[op].append(dict(section=sec, role=role, kind=kind, name=nm, head=head, body=body,
                                inserted=name))
    return out['inserta'], out['insertz']


def term_key(t):
    """The principal functor of a source term, for rule lookup."""
    k = t[0]
    if k == 'cmp':
        return ('cmp', t[1], len(t[2]))
    if k in ('atom', 'qatom'):
        return ('atom', t[1])
    if k in ('num', 'str'):
        return (k, t[1])
    if k == 'list':
        return ('list',)
    if k == 'brace':
        return ('brace',)
    return None


def macro_match(p, t, b):
    """One-way match of rule pattern P against term T, binding P's
    variables in B (a dict).  -> True/False."""
    k = p[0]
    if k == 'var':
        if p[1] == '_':
            return True
        if p[1] in b:
            return strip_lines(b[p[1]]) == strip_lines(t)
        b[p[1]] = t
        return True
    if t[0] == 'var':
        return False
    if k in ('atom', 'qatom'):
        return t[0] in ('atom', 'qatom') and t[1] == p[1]
    if k in ('num', 'str'):
        return t[0] == k and t[1] == p[1]
    if k == 'cmp':
        return (t[0] == 'cmp' and t[1] == p[1] and len(t[2]) == len(p[2])
                and all(macro_match(x, y, b) for x, y in zip(p[2], t[2])))
    if k == 'list':
        if t[0] != 'list' or len(t[1]) != len(p[1]):
            return False
        if not all(macro_match(x, y, b) for x, y in zip(p[1], t[1])):
            return False
        if p[2] is None or t[2] is None:
            return p[2] is None and t[2] is None
        return macro_match(p[2], t[2], b)
    if k == 'brace':
        return t[0] == 'brace' and macro_match(p[1], t[1], b)
    return False


def shared_anonymous(b, *exps):
    """KWIC (IFS No.47, 2026-12-12): an anonymous variable of a macro call
    is ONE variable, however often the expansion repeats the pattern
    variable bound to it (`'STANDARD_DEVICES'(_, In, Out, Msg)`, whose
    expansion binds Me by `:self(#process, Me)` and sends :standard_input(
    Me, In) ... to it: kwic-esp v2_tool.mac:25-29, dtCompiler.esp goal/1).
    Before, each copy of `_` compiled as a fresh variable.  Only a binding
    whose pattern variable occurs more than once in EXPS is renamed (so a
    call whose `_` is used once compiles as before).  OURS names."""
    count = {}

    def walk(t):
        k = t[0]
        if k == 'var':
            count[t[1]] = count.get(t[1], 0) + 1
        elif k == 'cmp':
            for a in t[2]:
                walk(a)
        elif k == 'list':
            for a in t[1]:
                walk(a)
            if t[2] is not None:
                walk(t[2])
        elif k == 'brace':
            walk(t[1])
    for e in exps:
        walk(e)
    for name, t in list(b.items()):
        if count.get(name, 0) > 1 and has_anonymous(t):
            b[name] = name_anonymous(t)
    return b


def has_anonymous(t):
    k = t[0]
    if k == 'var':
        return t[1] == '_'
    if k == 'cmp':
        return any(has_anonymous(a) for a in t[2])
    if k == 'list':
        return any(has_anonymous(a) for a in t[1]) or (t[2] is not None and has_anonymous(t[2]))
    if k == 'brace':
        return has_anonymous(t[1])
    return False


ANON = [0]


def name_anonymous(t):
    """T with each `_` renamed to a variable of its own (shared_anonymous)"""
    k = t[0]
    if k == 'var':
        if t[1] != '_':
            return t
        ANON[0] += 1
        return ['var', '_A%d' % ANON[0], t[-1]]
    if k == 'cmp':
        return keep_paren(t, ['cmp', t[1], [name_anonymous(a) for a in t[2]], t[-1]])
    if k == 'list':
        return ['list', [name_anonymous(a) for a in t[1]],
                None if t[2] is None else name_anonymous(t[2]), t[-1]]
    if k == 'brace':
        return ['brace', name_anonymous(t[1]), t[-1]]
    return t


def strip_lines(t):
    k = t[0]
    if k == 'cmp':
        return ('cmp', t[1], tuple(strip_lines(a) for a in t[2]))
    if k == 'list':
        return ('list', tuple(strip_lines(a) for a in t[1]),
                None if t[2] is None else strip_lines(t[2]))
    if k == 'brace':
        return ('brace', strip_lines(t[1]))
    return (k, t[1])


def macro_subst(t, b, fresh):
    k = t[0]
    if k == 'var':
        if t[1] == '_':
            return t
        if t[1] in b:
            return b[t[1]]
        if t[1] not in fresh:
            fresh[t[1]] = ['var', '_M%d_%s' % (len(fresh) + MacroBank.serial[0], t[1]), t[-1]]
        return fresh[t[1]]
    if k == 'cmp':
        return keep_paren(t, ['cmp', t[1], [macro_subst(a, b, fresh) for a in t[2]], t[-1]])
    if k == 'list':
        return ['list', [macro_subst(a, b, fresh) for a in t[1]],
                None if t[2] is None else macro_subst(t[2], b, fresh), t[-1]]
    if k == 'brace':
        return ['brace', macro_subst(t[1], b, fresh), t[-1]]
    return t


# GOG (IFS No.52, 2026-12-10): a macro rule whose expansion is computed by
# its own body, run at compile time on the bank's own state:
# location.macro:19-30,
#     loc(Num) => Location by Macro :- !, location(Num, Macro, Location);
#   local
#     location(init(Num), Macro, 0) :- !, integer(Num), Macro!counter := Num;
#     location(Num, Macro, Location) :- integer(Num), !,
#         Location = Macro!counter, Macro!counter := Location + Num;
# PRINTED, the rule form `Pattern => Expansion by Bank :- Body` (TM-388
# §3.7, the macro bank, p.68-71: the body runs when the rule is applied,
# `by` names the macro bank instance, whose slots it may read and set).
# INFERENCE: one bank instance per compile unit (Unit.bank's cache), its
# slots initialised from the bank's attribute part, expansions applied in
# source order; a body that fails leaves the rule not applied (as `when`).
# OURS: the evaluator, which knows only what these bodies use (conjunction,
# !, true, integer/1, =/2, :=/2 on a bank slot, + - * and the bank's local
# predicates) and refuses anything else, with ground matched arguments.
# KWIC's search (IFS No.47, 2026-12-27) keeps the place of each part of a
# vector in its banks, v2_macro.mac:232-346: `'PreV_ELEMENT'(PreV, Tag, E)
# => vector_element(PreV, Position, E) :- pre_constant_vector(Format),
# stack_vector(Format, Size), keyword_term_element_loop(0, Size, Format,
# Tag, Position)`, pre_constant_vector({constants, wordFormat, ...}) a
# local fact.  So the evaluator also knows vectors, fail, stack_vector/2 (a
# vector's size), vector_element/3, new_stack_vector/2 (a vector of fresh
# variables, in the expansion) and a sum given to a local predicate (`P +
# 1`), each as the built-in of its name (PRINTED, TM-388).
class MacroVar:
    __slots__ = ('ref', 'name')

    def __init__(self, name):
        self.ref, self.name = None, name


def mderef(t):
    while isinstance(t, MacroVar) and t.ref is not None:
        t = t.ref
    return t


class MacroEval:
    """A bank instance's state and the evaluator of its rule bodies."""
    LIMIT = 10000

    def __init__(self, bank, banks):
        self.bank = bank
        self.state = {}
        self.locals = collections.defaultdict(list)
        for n in bank.banks:
            d = banks.get(n)
            if d is None:
                continue
            for sec in ('class', 'instance'):
                for s in d['slots'][sec]:
                    self.state.setdefault(s['name'], None if s['init'] is None else self.value(s['init']))
            for c in d['clauses']:
                if c['kind'] == 'local':
                    self.locals[(c['name'], len(c['head']))].append(c)
        self.steps = 0

    def value(self, t):
        v = self.term(t, {})
        if not self.ground(v):
            raise CompileRefusal('macro rule', 'bank %s slot value %r' % (self.bank.name, t))
        return v

    def term(self, t, env):
        """parse tree -> evaluator term (int, ('a', name), MacroVar, ('c', f, args))"""
        k = t[0]
        if k == 'num':
            try:
                return int(t[1])
            except ValueError:
                raise CompileRefusal('macro rule', 'number %r in a macro body' % (t[1],))
        if k == 'atom':
            return ('a', t[1])
        if k == 'var':
            if t[1] == '_':
                return MacroVar('_')
            if t[1] not in env:
                env[t[1]] = MacroVar(t[1])
            return env[t[1]]
        if k == 'cmp':
            return ('c', t[1], tuple(self.term(a, env) for a in t[2]))
        if k == 'brace':                        # a vector: name {}, no atom's
            return ('c', '{}', tuple(self.term(a, env) for a in self.elements(t[1])))
        raise CompileRefusal('macro rule', '%s term in a macro body' % (k,))

    @staticmethod
    def elements(t):
        out = []
        while t is not None and t[0] == 'cmp' and t[1] == ',' and len(t[2]) == 2:
            out.append(t[2][0])
            t = t[2][1]
        return out + ([] if t is None else [t])

    def ground(self, v):
        v = mderef(v)
        if isinstance(v, MacroVar):
            return False
        if isinstance(v, tuple) and v[0] == 'c':
            return all(self.ground(a) for a in v[2])
        return True

    def tree(self, v, line):
        """evaluator term -> parse tree (ground only)"""
        v = mderef(v)
        if isinstance(v, bool) or isinstance(v, MacroVar):
            raise CompileRefusal('macro rule', 'bank %s: the expansion is not ground' % self.bank.name)
        if isinstance(v, int):
            return ['num', str(v), line]
        if v[0] == 'src':
            return v[1]
        if v[0] == 'a':
            return ['atom', v[1], line]
        if v[0] == 'c' and v[1] == '{}':
            els = [self.tree(a, line) for a in v[2]]
            t = els.pop() if els else None
            while els:
                t = ['cmp', ',', [els.pop(), t], line]
            return ['brace', t, line]
        if v[0] == 'c':
            return ['cmp', v[1], [self.tree(a, line) for a in v[2]], line]
        raise CompileRefusal('macro rule', 'bank %s: expansion %r' % (self.bank.name, v))

    def unify(self, a, b, trail):
        a, b = mderef(a), mderef(b)
        if a is b:
            return True
        if isinstance(a, MacroVar):
            a.ref = b
            trail.append(a)
            return True
        if isinstance(b, MacroVar):
            b.ref = a
            trail.append(b)
            return True
        if any(isinstance(x, tuple) and x[0] == 'src' for x in (a, b)):
            raise CompileRefusal('macro rule', 'bank %s: the body looks into an argument with '
                                 'variables' % self.bank.name)
        if isinstance(a, int) or isinstance(b, int):
            return type(a) is type(b) and a == b
        if a[0] != b[0]:
            return False
        if a[0] == 'c':
            return (a[1] == b[1] and len(a[2]) == len(b[2])
                    and all(self.unify(x, y, trail) for x, y in zip(a[2], b[2])))
        return a == b

    @staticmethod
    def undo(trail, n=0):
        while len(trail) > n:
            trail.pop().ref = None

    def slot(self, t):
        """`Bank!Slot` -> slot name, the bank variable bound to this bank"""
        o, s = mderef(t[2][0]), mderef(t[2][1])
        if o != ('bank', self.bank.name) or not (isinstance(s, tuple) and s[0] == 'a'):
            raise CompileRefusal('macro rule', 'bank %s: slot access %r' % (self.bank.name, t))
        if s[1] not in self.state:
            raise CompileRefusal('macro rule', 'bank %s has no slot %s' % (self.bank.name, s[1]))
        return s[1]

    def arith(self, t):
        t = mderef(t)
        if isinstance(t, int):
            return t
        if isinstance(t, tuple) and t[0] == 'c':
            if t[1] == '!' and len(t[2]) == 2:
                v = self.state[self.slot(t)]
                if not isinstance(v, int):
                    raise CompileRefusal('macro rule', 'bank %s: slot value %r' % (self.bank.name, v))
                return v
            if t[1] in ('+', '-', '*') and len(t[2]) == 2:
                x, y = self.arith(t[2][0]), self.arith(t[2][1])
                return x + y if t[1] == '+' else x - y if t[1] == '-' else x * y
            if t[1] == '-' and len(t[2]) == 1:
                return -self.arith(t[2][0])
        raise CompileRefusal('macro rule', 'bank %s: arithmetic on %r' % (self.bank.name, t))

    def summed(self, t):
        """an argument of a local predicate: a sum of numbers is its value"""
        d = mderef(t)
        if isinstance(d, tuple) and d[0] == 'c' and d[1] in ('+', '-') and len(d[2]) == 2:
            x, y = self.summed(d[2][0]), self.summed(d[2][1])
            if isinstance(mderef(x), int) and isinstance(mderef(y), int):
                return mderef(x) + mderef(y) if d[1] == '+' else mderef(x) - mderef(y)
        return t

    def read(self, t):
        """an operand of =/2: a slot read is its value"""
        d = mderef(t)
        if isinstance(d, tuple) and d[0] == 'c' and d[1] == '!' and len(d[2]) == 2:
            return self.state[self.slot(d)]
        return t

    @staticmethod
    def conj(t):
        t = mderef(t)
        if isinstance(t, tuple) and t[0] == 'c' and t[1] == ',' and len(t[2]) == 2:
            return MacroEval.conj(t[2][0]) + MacroEval.conj(t[2][1])
        return [t]

    def goals(self, gs, i, frame, trail, depth):
        if i == len(gs):
            yield
            return
        g = mderef(gs[i])
        if g == ('a', '!'):
            yield from self.goals(gs, i + 1, frame, trail, depth)
            frame['cut'] = True
            return
        for _ in self.call(g, trail, depth):
            yield from self.goals(gs, i + 1, frame, trail, depth)
            if frame['cut']:
                return

    def call(self, g, trail, depth):
        self.steps += 1
        if self.steps > self.LIMIT or depth > 200:
            raise CompileRefusal('macro rule', 'bank %s: body over %d steps' % (self.bank.name, self.LIMIT))
        if g == ('a', 'true'):
            yield
            return
        if g == ('a', 'fail'):
            return
        if not (isinstance(g, tuple) and g[0] == 'c'):
            raise CompileRefusal('macro rule', 'bank %s: goal %r' % (self.bank.name, g))
        f, args = g[1], g[2]
        if f == 'integer' and len(args) == 1:
            if isinstance(mderef(args[0]), int) and not isinstance(mderef(args[0]), bool):
                yield
            return
        if f == '=' and len(args) == 2:
            n = len(trail)
            if self.unify(self.read(args[0]), self.read(args[1]), trail):
                yield
            self.undo(trail, n)
            return
        if f == ':=' and len(args) == 2:
            lhs = mderef(args[0])
            if not (isinstance(lhs, tuple) and lhs[0] == 'c' and lhs[1] == '!' and len(lhs[2]) == 2):
                raise CompileRefusal('macro rule', 'bank %s: := to %r' % (self.bank.name, lhs))
            self.state[self.slot(lhs)] = self.arith(args[1])
            yield
            return
        if f in ('stack_vector', 'vector_element', 'new_stack_vector') and (f, len(args)) not in self.locals:
            n = len(trail)
            v, x = mderef(args[0]), mderef(args[1])
            is_vector = isinstance(v, tuple) and v[0] == 'c' and v[1] == '{}'
            if f == 'stack_vector' and len(args) == 2 and is_vector:
                ok = self.unify(x, len(v[2]), trail)
            elif f == 'vector_element' and len(args) == 3 and is_vector and isinstance(x, int):
                ok = 0 <= x < len(v[2]) and self.unify(v[2][x], args[2], trail)
            elif f == 'new_stack_vector' and len(args) == 2 and isinstance(x, int):
                new = []
                for _ in range(x):
                    MacroBank.serial[0] += 1
                    new.append(('src', ['var', '_MV%d' % MacroBank.serial[0], 0]))
                ok = self.unify(v, ('c', '{}', tuple(new)), trail)
            else:
                raise CompileRefusal('macro rule', 'bank %s: goal %s/%d in a macro body' % (
                    self.bank.name, f, len(args)))
            if ok:
                yield
            self.undo(trail, n)
            return
        args = tuple(self.summed(a) for a in args)
        cs = self.locals.get((f, len(args)))
        if cs is None:
            raise CompileRefusal('macro rule', 'bank %s: goal %s/%d in a macro body' % (
                self.bank.name, f, len(args)))
        frame = {'cut': False}
        for c in cs:
            env = {}
            head = [self.term(h, env) for h in c['head']]
            body = self.conj(self.term(c['body'], env)) if c['body'] is not None else []
            n = len(trail)
            if all(self.unify(h, a, trail) for h, a in zip(head, args)):
                for _ in self.goals(body, 0, frame, trail, depth + 1):
                    yield
                    if frame['cut']:
                        break
            self.undo(trail, n)
            if frame['cut']:
                return

    def apply(self, exp, body, b, line):
        """The expansion of a rule `Pat => Exp [by Bank] :- Body` whose
        pattern matched with bindings B (parse trees) -> parse tree, or
        None when the body fails"""
        env = {}
        for name, t in b.items():
            # examds (IFS No.67, 2026-12-27; OURS): an argument with a
            # variable of the clause (`Term =.. L`), or a term the evaluator
            # does not model, is carried through as the source wrote it; a
            # body that looks into it refuses (unify)
            try:
                v = self.term(t, {})
                if not self.ground(v):
                    v = ('src', t)
            except CompileRefusal:
                v = ('src', t)
            env[name] = v
        out = exp
        if exp[0] == 'cmp' and exp[1] == 'by' and len(exp[2]) == 2:
            out, bv = exp[2]
            if bv[0] != 'var':
                raise CompileRefusal('macro rule', 'bank %s: by %r' % (self.bank.name, bv))
            env[bv[1]] = ('bank', self.bank.name)
        res = self.term(out, env)
        gs = self.conj(self.term(body, env))
        trail = []
        for _ in self.goals(gs, 0, {'cut': False}, trail, 0):
            t = self.tree(res, line)
            self.undo(trail)
            return t
        return None


class MacroBank:
    """The clause-level rules of a bank and its natures, in lookup order."""
    serial = [0]

    def __init__(self, name, banks):
        self.name = name
        self.defs = banks
        self.evaluator = None
        # the `when` goals of the goal (or head) being expanded
        # (ClassCompiler.expand_macros); None outside a clause
        self.pending = None
        self.rules = collections.defaultdict(list)    # key -> [(pattern, expansion, plain, where)]
        self.inserts = []     # (bank, inserta|insertz, c|i|l, clauses term), in lookup order
        seen = []

        def visit(n):
            if n in seen:
                return
            seen.append(n)
            d = banks.get(n)
            if d is None:
                if n != 'esp_macro_expander':
                    raise CompileRefusal('with_macro', 'macro bank %s not held' % n)
                return
            for r in d.get('macros', []):
                self.add(r, n)
            for op, typ, cl in d.get('inserts', []):
                self.inserts.append((n, op, typ, cl))
            for _pkg, nat in d.get('natures') or []:
                visit(nat)
            if d.get('macro_bank'):
                visit(d['macro_bank'][1])
        visit(name)
        self.banks = seen

    def add(self, r, bank):
        t, tails = r, []
        while t[0] == 'cmp' and t[1] in MACRO_TAILS and len(t[2]) == 2:
            tails.append(t[1])
            t = t[2][0]
        if t[0] == 'cmp' and t[1] in ('=>', '==>') and len(t[2]) == 2:
            pat, exp = t[2]
            # GOG (2026-12-10): the tails written after the expansion
            # (`moji(Id) => Kanji when :get(#kanji_dic, Id, Kanji)`,
            # `loc(Num) => Location by Macro :- ...`) are read as part of
            # the expansion term: peeled off here.  Before, such a rule
            # was taken as plain and its expansion was the structure
            # when(Kanji, ...): a silent wrong expansion (moji.macro)
            inner = []
            while exp[0] == 'cmp' and exp[1] in ('when', 'where', 'with', 'by') and len(exp[2]) == 2:
                inner.insert(0, (exp[1], exp[2][1]))
                exp = exp[2][0]
            plain = t[1] == '=>' and not tails and not inner
            if t[1] == '=>' and not tails and [k for k, _ in inner] == ['when']:
                plain = ('when', inner[0][1])
            elif t[1] == '=>' and tails == [':-'] and [k for k, _ in inner] in ([], ['by']):
                if inner:
                    exp = ['cmp', 'by', [exp, inner[0][1]], exp[-1] if isinstance(exp[-1], int) else 0]
                plain = ('body', r[2][1])
            elif t[1] == '=>' and tails == [':-'] and [k for k, _ in inner] == ['when']:
                # examds (IFS No.67, 2026-12-27): `P => E when G :- Body`
                # (Univ.esp univ_macro `'=..'(X,Y) => Univ when Univ :-
                # univ(X,Y,Univ)`): the body binds E's and G's variables at
                # expansion time (as ('body', ..)), then G goes before the
                # goal the pattern is in (as ('when', ..)); each rule's
                # source is the plain form's above, their joining INFERENCE
                exp = ['cmp', 'when', [exp, inner[0][1]], exp[-1] if isinstance(exp[-1], int) else 0]
                plain = ('body', r[2][1], 'when')
            key = term_key(pat)
            if key is not None:
                self.rules[key].append((pat, exp, plain, bank))

    def expand(self, t, depth=0):
        """T with every rule applied top-down -> new term (CompileRefusal
        for an unmodelled rule form)."""
        if depth > 60:
            raise CompileRefusal('macro rule', 'expansion over 60 deep at %s' % (term_key(t),))
        k = t[0]
        if k == 'cmp' and t[1] in ('`', '``') and len(t[2]) == 1:
            # the back-quote (TM-388 p.71): ``(T) is left as it is; `(T)
            # keeps T's own functor unexpanded but expands its arguments
            # (the deeper macros).  The marker stays for classify()
            # (quoted()).  The reader's ``(T) is two nested back-quotes
            a = t[2][0]
            if t[1] == '``' or (a[0] == 'cmp' and a[1] == '`'):
                return t
            if a[0] == 'cmp':
                a = ['cmp', a[1], [self.expand(x, depth) for x in a[2]], a[-1]]
            elif a[0] == 'list':
                a = ['list', [self.expand(x, depth) for x in a[1]],
                     None if a[2] is None else self.expand(a[2], depth), a[-1]]
            elif a[0] == 'brace':
                a = ['brace', self.expand(a[1], depth), a[-1]]
            return ['cmp', t[1], [a], t[-1]]
        for pat, exp, plain, bank in self.rules.get(term_key(t), ()):
            b = {}
            if macro_match(pat, t, b):
                if isinstance(plain, tuple) and plain[0] == 'body':
                    if self.evaluator is None:
                        self.evaluator = MacroEval(self, self.defs)
                    out = self.evaluator.apply(exp, plain[1], b, t[-1] if isinstance(t[-1], int) else 0)
                    if out is None:
                        continue
                    if len(plain) == 3:
                        if self.pending is None:
                            raise CompileRefusal('macro rule', '%s rule with when outside a clause (bank %s)' % (
                                '%s/%d' % term_key(t)[1:] if term_key(t)[0] == 'cmp' else term_key(t)[-1], bank))
                        out, cond = out[2]
                        self.pending.append(cond)
                    return self.expand(out, depth + 1)
                if isinstance(plain, tuple) and plain[0] == 'when':
                    # TM-388 p.74: the generating goals go before the body
                    # goal the pattern is in, or after the body for a head
                    # argument (ClassCompiler.expand_macros places them)
                    if self.pending is None:
                        raise CompileRefusal('macro rule', '%s rule with when outside a clause (bank %s)' % (
                            '%s/%d' % term_key(t)[1:] if term_key(t)[0] == 'cmp' else term_key(t)[-1], bank))
                    MacroBank.serial[0] += 100
                    fresh = {}
                    b = shared_anonymous(b, exp, plain[1])
                    out = macro_subst(exp, b, fresh)
                    self.pending.append(macro_subst(plain[1], b, fresh))
                    return self.expand(out, depth + 1)
                if not plain:
                    raise CompileRefusal('macro rule', '%s rule with when/where/:- (bank %s)' % (
                        '%s/%d' % term_key(t)[1:] if term_key(t)[0] == 'cmp' else term_key(t)[-1], bank))
                MacroBank.serial[0] += 100
                return self.expand(macro_subst(exp, shared_anonymous(b, exp), {}), depth + 1)
        if k == 'cmp':
            return keep_paren(t, ['cmp', t[1], [self.expand(a, depth) for a in t[2]], t[-1]])
        if k == 'list':
            return ['list', [self.expand(a, depth) for a in t[1]],
                    None if t[2] is None else self.expand(t[2], depth), t[-1]]
        if k == 'brace':
            return ['brace', self.expand(t[1], depth), t[-1]]
        return t


# --------------------------------------------------------------------------
# source terms to values

ARITH = ('+', '-', '*', '/')
# `X mod Y` and `X div Y` (CHAL, IFS No.15, 2026-12-08: long.esp mul1/5,
# div1/6 `D2 = (D1*M+C) mod R`).  Before, espc had no rule for them and
# compiled `X mod Y` as the structure mod(X, Y) (and refused it inside a
# structure, `head term`): a silent wrong value.  PRINTED, the macro table
# (program-e.tex:7194-7195): `X div Y` generates divide_with_remainder(X,
# Y,Z,_), `X mod Y` divide_with_remainder(X,Y,_,Z); KNOWN-PLAINTEXT, the
# instruction: kl0_opcodes.tsv row 44's witness IS the macro, paragraph
# bar_v.esp:333 `N mod 6 = 0` held as `44 00 02 02` and the cell
# `03000000` (Espc.arith); the register choice OURS
DIVMOD = ('mod', 'div')
# GOG (IFS No.52, 2026-12-10): the bit operators.  PRINTED, the same
# macro table (program-e.tex:7197-7201): `X /\ Y` generates and(X,Y,Z),
# `X \/ Y` or(X,Y,Z), `X xor Y` xor(X,Y,Z), `X << Y` shift_left(X,Y,Z),
# `X >> Y` shift_right(X,Y,Z); the instructions those of the built-ins by
# name (BUILTINS rows and/3 ... shift_right/3: blt 50, 51, 52, 54, 55).
# Before, espc compiled them as structures: GOG LATEN.ESP:302, 370
# `Mk=3<<Sk1`, `Kd1=(Kd\/Mk) xor Mk` reached set_string_element/3 as
# {\/,...} (a silent wrong value until the built-in refused it).  The
# registers OURS (as divmod_: X and Y read where they are, the result in a
# fresh register); constants folded at compile time (OURS, 32 bits)
BITOPS = {'/\\': 0x50, '\\/': 0x51, 'xor': 0x52, '<<': 0x54, '>>': 0x55}


# LOWERED (GOG, IFS No.52, 2026-12-10): built-ins with no witnessed
# opcode that a held program needs, compiled as a local predicate of the
# class that calls them, a loop of witnessed instructions.  OURS (the
# compiled form: the PSI's own is a single instruction, not witnessed).
#   xor_string_elements(Dst, DstPos, Len, Src, SrcPos): element DstPos+I
#   of the string Dst becomes its exclusive-or with element SrcPos+I of
#   Src, for I below Len.  INFERENCE: the argument order is
#   copy_string_elements/5's (BUILTINS, KNOWN-PLAINTEXT kl0_opcodes.tsv
#   row 35), the operation the name's (blt 52 xor on each element); GOG
#   calls it 37 times, `xor_string_elements(Key, 0, Lk, Key, 0)` to clear
#   a string (LATENBRD.ESP:47, a string xor itself is zeros) and
#   `xor_string_elements(Tm, 0, 361, Tm, ...)` on its 361-point marks.
#   The loop uses blt 23 string_element, 52 xor, 2b set_string_element.
#   or_string_elements(Dst, DstPos, Len, Src, SrcPos) (2026-12-27): the
#   same with or, blt 51; KWIC search_F.esp:763 `or_string_elements(BS2, 0,
#   Length, BS1, 0)`, the sentences of two index terms put together.  The
#   microcode has ORSTRe between ANDSTRe (blt 58) and XORSTRe
#   (asm/pu_sysinit.py --mnemonics), but no held call shows its operands.
LOWERED_TEXT = '''
class lowered has
local
xor_string_elements(_, _, N, _, _) :- N =< 0, !;
xor_string_elements(D, P, N, S, Q) :-
        string_element(D, P, A), string_element(S, Q, B),
        xor(A, B, C), set_string_element(D, P, C),
        xor_string_elements(D, P + 1, N - 1, S, Q + 1);
or_string_elements(_, _, N, _, _) :- N =< 0, !;
or_string_elements(D, P, N, S, Q) :-
        string_element(D, P, A), string_element(S, Q, B),
        C is A \\/ B, set_string_element(D, P, C),
        or_string_elements(D, P + 1, N - 1, S, Q + 1);
end.
'''
_LOWERED = None


def lowered(cd):
    """CD's clauses with the LOWERED locals its bodies call and it does
    not define itself added (in place)"""
    global _LOWERED
    if _LOWERED is None:
        defs, _n = parse_text(LOWERED_TEXT, '<espc LOWERED>')
        _LOWERED = collections.defaultdict(list)
        for c in defs[0]['clauses']:
            _LOWERED[(c['name'], len(c['head']))].append(c)
    own = {(c['name'], len(c['head'])) for c in cd['clauses'] if c['section'] == 'local'}

    def calls(t, acc):
        if t[0] == 'cmp':
            if (t[1], len(t[2])) in _LOWERED:
                acc.add((t[1], len(t[2])))
            for a in t[2]:
                calls(a, acc)
        elif t[0] == 'list':
            for a in t[1]:
                calls(a, acc)
            if t[2] is not None:
                calls(t[2], acc)
        elif t[0] == 'brace':
            calls(t[1], acc)
        return acc
    want = set()
    for c in cd['clauses']:
        if c['body'] is not None:
            calls(c['body'], want)
    for k in sorted(want - own):
        cd['clauses'] = cd['clauses'] + [dict(c) for c in _LOWERED[k]]


class Unit:
    """A compile unit: the classes of one package (for name qualification)."""

    def __init__(self, package, known=None, banks=None):
        self.package = package
        self.local_classes = set()
        self.known = dict(known or {})    # unqualified name -> qualified id (other packages)
        self.banks = dict(banks or {})    # macro bank name -> its parsed definition
        self.bank_cache = {}

    def bank(self, name):
        b = self.bank_cache.get(name)
        if b is None:
            b = self.bank_cache[name] = MacroBank(name, self.banks)
        return b

    def qualify(self, pkg, name):
        if name == '*':
            return '*'
        if pkg:
            return '%s##%s' % (pkg, name)
        if name in self.local_classes:
            return '%s##%s' % (self.package, name)
        if name in self.known:
            return self.known[name]
        return 'simpos##%s' % name


# A comparison or unification written as DATA is macro-developed too (DESQ,
# IFS No.64, 2026-12-27).  PRINTED, program-e.tex:7739-7755 ("Macro
# development suppression"): `p(X,Y) :- q(X = Y);` develops to `p(X,Y) :-
# q(unify(X,Y));`, "the items (to be executed directly) in the goal of the
# body are not distinguished from the items (that are treated as data) in
# the argument"; `(X = Y) and ``(X = Y) keep the operator.  The names are
# the collating-sequence table's (:7147-7170).  HELD-SOURCE desq uses it:
# henk.esp:93-96 get_op/4 takes the conditions of its compiled rules as
# not_less_than(X,Y), less_than(X,Y), equal(X,Y) and unify(X,Y), and
# compre.esp:487-497 change_cod/2 takes both `(X=Y) and unify(X,Y).  The
# order of not_less_than's operands is COMPARE's (`X >= Y` is
# not_less_than(X,Y): KNOWN-PLAINTEXT blt 67, and compre.esp:495); the
# table prints the two the other way round.  Before, `(X >= Y)` in an
# argument was the vector of the operator itself.
GENERATED = {'=': ('unify', False), '==': ('equal', False), '\\==': ('not_equal', False),
             '=:=': ('identical', False), '=\\=': ('not_identical', False),
             '<': ('less_than', False), '>': ('less_than', True),
             '=<': ('not_less_than', True), '>=': ('not_less_than', False)}


def classify(t, unit):
    """A term in a body or head position -> a value description:
    ('var', name) ('void',) ('atom', n) ('int', v) ('str', s) ('class', id)
    ('list', [items], tail) ('vec', [items]) ('slot', obj, name)
    ('arith', op, a, b)."""
    k = t[0]
    if k == 'var':
        return ('void',) if t[1] == '_' else ('var', t[1])
    if k in ('atom', 'qatom'):
        return ('atom', atom_text(t[1]))
    if k == 'num':
        return num_term(t)
    if k == 'str':
        return ('str', jis_text(t[1]))
    if k == 'list':
        items = [classify(x, unit) for x in t[1]]
        tail = classify(t[2], unit) if t[2] is not None else ('atom', '[]')
        return ('list', items, tail)
    if k == 'brace':
        return ('vec', [classify(x, unit) for x in flat_vector(t[1])])
    if k == 'cmp':
        f, args = t[1], t[2]
        if f == '#' and len(args) == 1:
            a = args[0]
            if a[0] == 'str':
                if len(a[1]) != 1:
                    raise CompileRefusal('character constant', '#"%s" is not one character' % a[1])
                return ('int', jis_code(a[1]))
            nm = espscan.name_of(a)
            if nm:
                return ('class', unit.qualify(nm[0], nm[1]))
            raise CompileRefusal('#macro', 'unrecognised #%r' % (a[:2],))
        if f == '#' and len(args) == 2:
            a, b = args
            if a[0] == 'num' and b[0] == 'str':
                return ('int', int(b[1], int(a[1])))
            if atom_name(a) == 'string' and b[0] == 'str':
                return ('str', jis_text(b[1]))
            if atom_name(a) == 'double_bytes' and atom_name(b) == '{}':
                # the empty one (sme b_tree.esp:3041 `set_substring(S, 0, Len,
                # double_bytes#{})`, 2026-12-27)
                return ('str', '')
            if atom_name(a) == 'double_bytes' and b[0] == 'brace':
                # double_bytes#{V1,...}: the 16-bit string of those
                # elements, each 0..65535 (PRINTED, program-e.tex:926-947);
                # a 16-bit string is held as its JIS cells (jis_text).
                # txtstrct make_wmdat.esp:2158 `double_bytes#{16#"2149"}`
                codes = [classify(x, unit) for x in flat_vector(b[1])]
                if not all(c[0] == 'int' and 0 <= c[1] <= 0xffff for c in codes):
                    raise CompileRefusal('constant macro double_bytes#', 'an element not 0..65535')
                return ('str', ''.join(P.ch(c[1]) for c in codes))
            if atom_name(a) == 'double_bytes' and atom_name(b) == '{}':
                # double_bytes#{}: no element, the empty string (cbcdss
                # b_tree.esp:582, 2026-12-27; INFERENCE from the form above)
                return ('str', '')
            v = key_constant(atom_name(a), b)
            if v is not None:
                return v
            # Kappa-II (2026-12-26): ascii#N is N (KNOWN-PLAINTEXT, kappa2
            # VOL1.ESP:189 `put_console(ascii#7)` held as `a7 00 00 07`);
            # ascii#"..." and bytes#{...} are 8-bit strings (bytes# PRINTED
            # beside double_bytes#; the held pool's cells of tag 03 08)
            if atom_name(a) == 'ascii' and b[0] == 'num':
                return classify(b, unit)
            if atom_name(a) == 'ascii' and b[0] == 'str':
                return ('str8', tuple(ord(c) & 0xff for c in b[1]))
            if atom_name(a) == 'bytes' and b[0] == 'brace':
                codes = [classify(x, unit) for x in flat_vector(b[1])]
                if not all(c[0] == 'int' and 0 <= c[1] <= 0xff for c in codes):
                    raise CompileRefusal('constant macro bytes#', 'an element not 0..255')
                return ('str8', tuple(c[1] for c in codes))
            raise CompileRefusal('constant macro %s#' % (atom_name(a) or a[0]), 'no value table held')
        if f == '!' and len(args) == 2:
            nm = atom_name(args[1])
            if nm is None and kind(args[1]) == 'var' and args[1][1] != '_':
                # a slot named by a variable (the doit step, 2026-12-02:
                # MENDELS reduce.esp:409-410 get_var/2 `Class!Var`): the
                # name's register is loaded from the variable instead of
                # a put_atom.  blt 27 takes the name in a register
                # (kl0_opcodes.tsv row 27, KNOWN-PLAINTEXT, the put_atom
                # before it); that a variable's value may fill it is
                # INFERENCE (no held use of a variable name compiled)
                return ('slot', classify(args[0], unit), classify(args[1], unit))
            if nm is None:
                raise CompileRefusal('dynamic slot name', 'Obj!X with X not an atom')
            # a component of the class being compiled is named by its
            # renamed slot, pkg##class$slot (KNOWN-PLAINTEXT: qxt##name_table
            # class new_expr/2 @4e `put r0, qxt##name_table$name_pref`
            # for nametbl.esp:29 `Class!name_pref`, a component declared at
            # :15-16; MENDELS path_name.esp, 2026-11-27, met it first)
            owner = getattr(unit, 'components', {}).get(nm)
            if owner is not None:
                nm = '%s$%s' % (owner, nm)
            return ('slot', classify(args[0], unit), nm)
        if f in ('`', '``') and len(args) == 1:
            # the back-quote (TM-388 §3.7.2 (5), p.71, PRINTED): `(term)
            # suppresses only the top-level macro of the term, deeper ones
            # are expanded; ``(term) suppresses every macro in it.  So
            # `(Name/_) is the structure '/'(Name, _), not a division
            # (MENDELS expand_mdl.esp:292 mk_pipe_meth/5, 269, 277).  The
            # reader gives ``(term) as two nested back-quotes (the prefix
            # operator twice), read here as the one `` of p.71 (OURS: the
            # manual names `` as one symbol; ` ` apart is not held)
            a = args[0]
            if f == '`' and a[0] == 'cmp' and a[1] == '`' and len(a[2]) == 1:
                return quoted(a[2][0], unit, True)
            return quoted(a, unit, f == '``')
        if f in ARITH and len(args) == 2:
            return ('arith', f, classify(args[0], unit), classify(args[1], unit))
        if f in DIVMOD and len(args) == 2:
            return ('arith', f, classify(args[0], unit), classify(args[1], unit))
        if f in BITOPS and len(args) == 2:
            return ('arith', f, classify(args[0], unit), classify(args[1], unit))
        if f == '-' and len(args) == 1:
            v = classify(args[0], unit)
            if v[0] == 'int':
                return ('int', -v[1])
            if v[0] == 'flt':
                return ('flt', -v[1])
            # `-X` is the macro whose generating predicate is minus(X, Y),
            # Y its expanded pattern (TM-388 §3.7.2 (2) table, p.69,
            # PRINTED); minus/2 is blt 47 X R 00 (KNOWN-PLAINTEXT: kappa2
            # ROEDIT.ESP:93-94 `-Length` held as `47 00 04 00` @97 and
            # `47 00 00 00` @9b of kappaRDO_edit get_substring/4).  The
            # register choice is Body.arith's 'neg' (OURS, fitted to the
            # two witness cells)
            return ('arith', 'neg', v, ('int', 0))
        if f in GENERATED and len(args) == 2:
            name, swap = GENERATED[f]
            a, b = [classify(x, unit) for x in args]
            return ('vec', [('atom', name)] + ([b, a] if swap else [a, b]))
        # a compound term f(a,...) is the vector {f,a,...} (TM-388 p.26)
        return ('vec', [('atom', atom_text(f))] + [classify(x, unit) for x in args])
    raise CompileRefusal('term', 'unrecognised term kind %r' % (k,))


def quoted(t, unit, deep):
    """A back-quoted term's value (TM-388 p.71): its top-level functor
    is a structure, whatever macro it names; its arguments are classified
    as usual (`(term)) or quoted in turn (``(term)).  A quoted atom,
    variable, number or string is itself (OURS: p.71 shows only
    compound terms)."""
    k = t[0]
    sub = (lambda x: quoted(x, unit, True)) if deep else (lambda x: classify(x, unit))
    if k == 'cmp':
        return ('vec', [('atom', atom_text(t[1]))] + [sub(x) for x in t[2]])
    if k == 'list' and deep:
        return ('list', [sub(x) for x in t[1]],
                sub(t[2]) if t[2] is not None else ('atom', '[]'))
    if k == 'list':
        return classify(t, unit)
    if k == 'brace':
        return ('vec', [sub(x) for x in flat_vector(t[1])])
    return classify(t, unit)


def ground(v):
    k = v[0]
    if k in ('atom', 'int', 'str', 'str8', 'class', 'flt'):
        # a float is a constant (MENDELS's next gaps, 2026-11-30): a
        # pool constant when it is got in a head or inside a structure
        # (pool_term); put in a body it stays pmi a8 (Body.to_reg)
        return True
    if k == 'list':
        return all(ground(x) for x in v[1]) and ground(v[2])
    if k == 'vec':
        return all(ground(x) for x in v[1])
    return False


def pool_term(v):
    """A ground value as the raw pool term kl0.build reads."""
    k = v[0]
    if k == 'atom':
        return ('atom', v[1])
    if k == 'int':
        return ('int', v[1] & 0xffffffff)
    if k in ('str', 'str8'):
        return (k, v[1])
    if k == 'class':
        return ('classref', v[1])
    if k == 'flt':
        # MENDELS's next gaps (owner decision 2026-11-30, "Go"): a float
        # constant in the pool is one 32-bit cell of tag 0a
        # (librarian._term's 'flt').  KNOWN-PLAINTEXT inside a structure:
        # kappa##pb_kappa_command_manager get_value_with_type/2 (kappa2
        # pb/kcm.esp:2756 `get_value_with_type(type(floating),{3.14}):-!;`)
        # gets its second argument with `29 01 ed 41` @12f5, the pool
        # constant {3.14} (svec [flt 0x4048f5c3]).  INFERENCE: a bare
        # float in a head is got the same way, a pool constant by
        # get_constant (pmi 29), as an integer too large for get_integer
        # is (no held head with a bare float compiled; MENDELS
        # draw_graph.esp:1583 `my_cos(0.0,1.0)` needs it)
        import struct
        return ('flt', struct.unpack('>I', struct.pack('>f', v[1]))[0])
    if k == 'vec':
        return ('vec', [pool_term(x) for x in v[1]])
    if k == 'list':
        out = pool_term(v[2])
        for x in reversed(v[1]):
            out = ('list', pool_term(x), out)
        return out
    raise CompileRefusal('pool', 'not a constant: %r' % (k,))


def plain_in(name, v):
    """variable NAME is in the value V outside an expression or slot read"""
    if v[0] == 'var':
        return v[1] == name
    if v[0] == 'vec':
        return any(plain_in(name, x) for x in v[1])
    if v[0] == 'list':
        return any(plain_in(name, x) for x in v[1]) or plain_in(name, v[2])
    return False


def value_vars(v, acc):
    k = v[0]
    if k == 'var':
        acc[v[1]] += 1
    elif k in ('list',):
        for x in v[1]:
            value_vars(x, acc)
        value_vars(v[2], acc)
    elif k == 'vec':
        for x in v[1]:
            value_vars(x, acc)
    elif k == 'slot':
        value_vars(v[1], acc)
        if isinstance(v[2], tuple):         # a slot named by a variable
            value_vars(v[2], acc)
    elif k == 'arith':
        value_vars(v[2], acc)
        value_vars(v[3], acc)
    return acc


def small(v):
    return isinstance(v, int) and 0 <= v < 0x8000


# --------------------------------------------------------------------------
# goals

BUILTINS = {
    # name/arity: (blt opcode, operand roles) -- roles: 'in' an input
    # register, 'out' an output register.  Each from a witnessed row.
    ('new_heap_vector', 2): ('19', ('out', 'in')),      # emitted V = N (V != N held too)
    ('first', 2): ('21', ('in', 'out')),
    ('second', 2): ('22', ('in', 'out')),
    ('vector_element', 3): ('20', ('in', 'in', 'out')),
    ('set_vector_element', 3): ('28', ('in', 'in', 'in')),
    ('set_first', 2): ('29', ('in', 'in')),
    ('set_second', 2): ('2a', ('in', 'in')),
    ('string', 3): ('0b', ('in', 'out', 'out')),
    ('new_string', 3): ('1c', ('out', 'in', 'in')),     # emitted with S = T
    ('string_element', 3): ('23', ('in', 'in', 'out')),
    ('set_string_element', 3): ('2b', ('in', 'in', 'in')),
    # step 3c (2026-11-24)
    ('stack_vector', 2): ('06', ('in', 'out')),
    ('integer', 1): ('01', ('in',)),
    # the Librarian step (2026-12-02): list/1, blt 0c (kl0_opcodes.tsv)
    ('list', 1): ('0c', ('in',)),
    # and floating_point/1, blt 02 (kl0_opcodes.tsv; TM-134 Example 14)
    ('floating_point', 1): ('02', ('in',)),
    # and area_top_pointer/3, blt c1 (its row: N, Area, ^Top), in the held
    # Librarian's response_time/5 (ds_bep.esp:3324-3332, reached only with a
    # response-time flag set); kl0 answers it only with psi/csp_machine.py
    ('area_top_pointer', 3): ('c1', ('in', 'in', 'out')),
    ('unbound', 1): ('10', ('in',)),
    ('bound', 1): ('16', ('in',)),
    ('equal_string', 2): ('68', ('in', 'in')),
    ('string_tail', 3): ('33', ('in', 'in', 'out')),
    # two cells: the fourth and fifth operands are the high bytes of an
    # integer cell after the instruction (rows 32 and 5c)
    ('substring', 4): ('32', ('in', 'in', 'in', 'out')),
    ('search_character', 5): ('5c', ('in', 'in', 'in', 'in', 'out')),
    # step 3d (2026-11-24); set_subvector is two cells, as substring
    ('vector_to_list', 3): ('6e', ('in', 'in', 'out')),
    ('set_subvector', 4): ('34', ('in', 'in', 'in', 'in')),
    # MENDELS (2026-11-27), KNOWN-PLAINTEXT (kl0_opcodes.tsv rows 3e, 3f):
    # freeze(Data, Frozen) and melt(Frozen, Data), ESP manual program-e.tex
    # 1895-1939, 6599-6660 (PRINTED meaning)
    ('freeze', 2): ('3e', ('in', 'out')),
    ('melt', 2): ('3f', ('in', 'out')),
    # MENDELS (2026-11-27): type tests and a string test whose blt rows
    # were already witnessed (kl0_opcodes.tsv 00, 05, 0d, 69), not emitted
    # by espc before
    ('atom', 1): ('00', ('in',)),
    ('heap_vector', 2): ('05', ('in', 'out')),
    ('object', 3): ('0d', ('in', 'out', 'out')),
    # MENDELS's census-30 gaps (2026-12-01), KNOWN-PLAINTEXT
    # (kl0_opcodes.tsv row 04: kappa2 pcn.esp:3956 held as pb_controller
    # $or$122/2 @4491 `blt 04 00 02 00`)
    ('frozen', 2): ('04', ('in', 'out')),
    ('not_equal_string', 2): ('69', ('in', 'in')),
    # seqanal (IFS No.68, 2026-12-27; graph.esp:138 `not_equal(Time, 0)`):
    # blt 63 (kl0_opcodes.tsv row 63; the held mnemonic table's noEQ), not
    # the 65 of `\\==`.  KNOWN-PLAINTEXT: kappa2's callers of
    # not_equal/2 are held with 63 (or its test-and-branch form, not
    # emitted here), e.g. kappa##kappaDBC_duplication_checker
    # check_index_duplication2/5 @687 `63 06 01 00` (DBCDUPCH.ESP
    # `not_equal(E,H)`), with_kappaREP_table_table read_with_prompt/4 @663
    ('not_equal', 2): ('63', ('in', 'in')),
    # celplace (IFS No.57, 2026-12-27): the 64-bit sum and product.  The
    # names HELD-SOURCE (cil src/cil_kl0.esp:84, :174); the opcodes the held
    # microcode's mnemonic table (ADDext 14c, MULext 14e: blt 4c, 4e, as
    # ADD 140 is blt 40); the layout INFERENCE: divide_with_remainder's (row
    # 44) and the KL1 sibling's (ref/pimm/pimm.py i_multiply_extended:
    # High in the third byte, Low in the next cell's high byte)
    ('add_extended', 4): ('4c', ('in', 'in', 'out', 'out')),
    ('multiply_extended', 4): ('4e', ('in', 'in', 'out', 'out')),
    # KWIC (F6 tenth milestone, 2026-12-12; kl0_opcodes.tsv): new_atom/1 is
    # blt 18 (its row INFERENCE: the held mnemonic table's nwATOM and
    # pimmcsp flatten1/9 @68b `18 0a 00 00`); value/2 is blt 12
    # (KNOWN-PLAINTEXT: kappa##term_code str8_to_str16/1 @108 `12 01 01 00`,
    # TERMCODE.ESP:185 `value(String,ADR)`)
    ('new_atom', 1): ('18', ('out',)),
    ('value', 2): ('12', ('in', 'out')),
    # MENDELS (2026-11-27), KNOWN-PLAINTEXT (kl0_opcodes.tsv rows 6c, 6d):
    # the ESP manual's conversions (overview-e.tex 2833-2838, PRINTED)
    ('integer_to_floating_point', 2): ('6c', ('in', 'out')),
    ('floating_point_to_integer', 2): ('6d', ('in', 'out')),
    # MENDELS (2026-11-27), KNOWN-PLAINTEXT (kl0_opcodes.tsv row 13:
    # paragraph p_wshell.esp:181; the held microcode names it NUMB?)
    ('number', 1): ('13', ('in',)),
    # MENDELS's create step drives (2026-11-28), KNOWN-PLAINTEXT
    # (kl0_opcodes.tsv row 14: kappa hash.esp:145; the held microcode names
    # it ATMIC?; the name PRINTED, program-e.tex:8916)
    ('atomic', 1): ('14', ('in',)),
    # kl1graph's queue-window step (2026-12-03), KNOWN-PLAINTEXT
    # (kl0_opcodes.tsv row 15: kappa2 RDOTERM.ESP:518 @2b4; the held
    # microcode names it STRCT?)
    ('structure', 1): ('15', ('in',)),
    # MENDELS's next gaps (owner decision 2026-11-30, "Go"):
    # divide_with_remainder(X, Y, Q, R).  The name and argument order are
    # PRINTED (ESP manual program-e.tex:7194-7195: `X div Y` generates
    # divide_with_remainder(X,Y,Z,_), `X mod Y` divide_with_remainder(X,
    # Y,_,Z)) and HELD-SOURCE (cil src/cil_kl0.esp:219 maps
    # remainder_constant(_0,_1,_2) to divide_with_remainder(_0,_1,_,_2)).
    # The instruction is KNOWN-PLAINTEXT (kl0_opcodes.tsv row 44:
    # paragraph bar_v set_pattern/2 @211-214, `44 00 02 02` and the cell
    # `03000000`, the remainder's register in the cell's high byte): the
    # same layout as substring/4's fourth operand.  INFERENCE: a call
    # written by name compiles to the same blt 44 as the `mod` macro, with
    # a named quotient (the witness's is void) in the third byte; espc's
    # register choice for a void quotient is its own (OURS)
    ('divide_with_remainder', 4): ('44', ('in', 'in', 'out', 'out')),
    # MENDELS's next gaps (owner decision 2026-11-30, "Do recommended"):
    # minus(X, Y), Y := -X.  The name HELD-SOURCE (cil src/cil_kl0.esp:166,
    # 377; the held microcode's mnemonic table names blt 47 MINUS); the
    # instruction KNOWN-PLAINTEXT (kl0_opcodes.tsv row 47: kappa2
    # ROEDIT.ESP:93-94 `-Length` compiled `47 00 04 00`); that the call by
    # name compiles to it INFERENCE (as divide_with_remainder/4's)
    ('minus', 2): ('47', ('in', 'out')),
    # T5, the TM-134 tutorial (2026-12-03): copy_string_elements(Dst,
    # DstPos, Len, Src, SrcPos), KNOWN-PLAINTEXT (kl0_opcodes.tsv row 35:
    # kappa2 TERMCODE.ESP:174 `35 02 05 03` and the cell 0x00060000, Src
    # and SrcPos in the cell's two high bytes, the layout below), and
    # set_substring(Dst, Pos, Len, Src) compiled to it with SrcPos 0
    # (builtin()): no held cell of set_substring/4 is witnessed; its
    # meaning, Src's Len elements written into Dst from Pos, is INFERENCE
    # from TM-134 folio 60 `set_substring(Obj!prompt,13,3,String)` (the
    # three blanks of "Ratio(2,3,..<   )= " become the radius's digits,
    # Fig. 6-3 `Ratio(2,3,..<350)= 3`) and the HELD-SOURCE pathname set_names/3 (standin/pathname.esp:171-178,
    # morphana's _simpos copy: each name written into the pathname at its
    # position), and paragraph p_imag.esp:199
    ('copy_string_elements', 5): ('35', ('in', 'in', 'in', 'in', 'in')),
    ('set_substring', 4): ('35', ('in', 'in', 'in', 'in')),
    # the doit step (2026-12-02): new_stack_vector(^V, N), KNOWN-PLAINTEXT
    # (kl0_opcodes.tsv row 1a: kappa2 mcd.esp:112-116 held as
    # pb_siki_make_cond make_term/5 @bd `1a 00 00 00`; kl0 op_new_stack_vector
    # since step 3i), not emitted by espc before; MENDELS reduce.esp:384
    # heap_to_stack/2
    ('new_stack_vector', 2): ('1a', ('out', 'in')),
    # CHAL (IFS No.15, 2026-12-08): stack_to_heap_vector(S, ^H) and
    # heap_to_stack_vector(H, ^S) are blt 3e and 3f, the freeze/melt rows
    # above.  KNOWN-PLAINTEXT: utter source/Tour/POOL.esp:99-108 (held
    # IFS source) stack_to_heap/2 and heap_to_stack/2, one call each, are
    # held as tour##tt_renew_pool stack_to_heap/2 @fc `blt 3e 02 02 00`
    # and heap_to_stack/2 @e9 `blt 3f 02 02 00` (utter PTF/tour.ptf,
    # `librarian.py class tour##tt_renew_pool --listing`); the meaning is
    # the rows' (a copy, its vectors made heap or stack ones), so CHAL's
    # constraint hierarchy kept in a class slot (chal.esp:21-24) is a
    # frozen copy
    ('stack_to_heap_vector', 2): ('3e', ('in', 'out')),
    ('heap_to_stack_vector', 2): ('3f', ('in', 'out')),
    # CHAL (2026-12-08): list_to_vector(L, ^V, ^Tail), blt 6f, the row
    # KNOWN-PLAINTEXT since step 3k (kappa2 KP_UPTACC.ESP:224-227, held
    # @6eb `6f 01 02 00`) and run by kl0 since then, not emitted by espc
    # before (CHAL control.esp exe_goal/5, translate.esp enter_var_arg1/6
    # pass `[]` as Tail: a constant output, unified after the instruction
    # as bind_out does for any output)
    ('list_to_vector', 3): ('6f', ('in', 'out', 'out')),
    # KNOV (IFS No.21, 2026-12-09): the bit operations written by name,
    # and(X,Y,Z), or(X,Y,Z), xor(X,Y,Z), shift_left(X,N,Z),
    # shift_right(X,N,Z).  The names and argument order PRINTED (ESP
    # manual program-e.tex:7197-7201, the arithmetic macro table: `X /\ Y`
    # generates and(X,Y,Z), ... `X << Y` shift_left(X,Y,Z); overview-e.tex
    # :2777 and(I,J,R) "the bit-wise AND of integers I and J is unified
    # with R").  The instructions KNOWN-PLAINTEXT (kl0_opcodes.tsv rows 50,
    # 51, 54, 55 held by name: kappa2 KP_TIMER.ESP:44-45 `or(T1,Time2,
    # Time_16)`, `shift_right(Time_16,4,Time_count)`; row 52 from the
    # macro, KP_TIMER.ESP:63 `T_lower xor 16#"ffffffff" + 1`).  That a
    # call by name of xor compiles to the macro's blt 52: INFERENCE, as
    # and/or (good_db.esp, good_val.esp: KNOV's ATMS label bit sets)
    ('and', 3): ('50', ('in', 'in', 'out')),
    ('or', 3): ('51', ('in', 'in', 'out')),
    ('xor', 3): ('52', ('in', 'in', 'out')),
    ('shift_left', 3): ('54', ('in', 'in', 'out')),
    ('shift_right', 3): ('55', ('in', 'in', 'out')),
    # KNOV: subvector(V,Pos,Len,^Sub), two cells as substring/4 (the
    # fourth operand in the next cell's high byte): KNOWN-PLAINTEXT
    # (kl0_opcodes.tsv row 30, run by kl0 since step 3n; kappa2
    # HLCCMPS.ESP:169-176); not emitted by espc before (db_m.esp add_a/2,
    # kvs.esp make_inf/4)
    ('subvector', 4): ('30', ('in', 'in', 'in', 'out')),
    # KNOV: vector_tail(V,Pos,^Tail), blt 31, KNOWN-PLAINTEXT
    # (kl0_opcodes.tsv row 31: kappa2 PCPSUBREC.ESP:207 `vector_tail(
    # Group_r_attr,1,Nest_attr_info)` held as kappaPCM_sub_record
    # create_r2_attr_info/6 @17f-180 `a7 00 00 01`, `31 02 00 00`); the
    # name PRINTED (program-e.tex:6813, the heap vector table)
    ('vector_tail', 3): ('31', ('in', 'in', 'out')),
    # KNOV: level(^L), blt 81 (kl0_opcodes.tsv row 81, INFERENCE: the
    # held microcode's mnemonic LEVEL, pimmcsp csp_inspector's `81 00 00
    # 00` then get_variable of A0); its meaning PRINTED (TM-388 4.6 p.112
    # "Unifies the depth of the current predicate call with Level")
    ('level', 1): ('81', ('out',)),
    # CIL (IFS No.40, 2026-12-15): built-ins the census rows BLT-* name
    # for cil whose blt rows kl0 already runs (kl0_opcodes.tsv; each row's
    # status is the status here).  slot/3 and set_slot/3 are the PRINTED
    # expansions of the slot macros (ESPtex program-e.tex:7013 `X =
    # Obj!elem` -> slot(Obj,elem,X); :7239 `Obj!Slot_name := X` ->
    # set_slot(Obj,slot_name,X); :7237 "Obj and Slot_name may be
    # variables, but they must have object and slot name atoms before
    # execution"), which espc emits as blt 27 slot_get and 2f slot_set
    # (KNOWN-PLAINTEXT rows, the name in a register); cil ms_obm.esp
    # :168, :214, :344 use them with the slot name a variable.
    # identical/2 and not_identical/2 are the PRINTED generated predicates
    # of `=:=` and `=\=` (program-e.tex:7163-7164), blt 62 and 65
    # (KNOWN-PLAINTEXT); the others are each a row's mnemonic: divide 43,
    # not_less_than 67, first_location 39, set_location_element 2d,
    # inhibit_interrupt 9a, allow_interrupt 9b, pcb 90 (KNOWN-PLAINTEXT);
    # search_string_difference 6a (F6-11, its sign INFERENCE), area_size
    # c3, area_size_limit c4, physical_word 72, set_physical_word 73,
    # system_register 91 (INFERENCE rows).  Users: cil's class builtin of
    # the kl0 capsule (cil_kl0.esp:74-547) for every one; spec_ms
    # object_manager (slot/3, set_slot/3), spec_es workspace_variable_menu
    # (identical/2), graphic_inspector_bdtree (search_string_difference/3)
    ('slot', 3): ('27', ('in', 'in', 'out')),
    ('set_slot', 3): ('2f', ('in', 'in', 'in')),
    ('identical', 2): ('62', ('in', 'in')),
    ('not_identical', 2): ('65', ('in', 'in')),
    ('divide', 3): ('43', ('in', 'in', 'out')),
    ('not_less_than', 2): ('67', ('in', 'in')),
    ('first_location', 2): ('39', ('in', 'out')),
    ('set_location_element', 2): ('2d', ('in', 'in')),
    ('inhibit_interrupt', 0): ('9a', ()),
    ('allow_interrupt', 0): ('9b', ()),
    ('pcb', 3): ('90', ('in', 'in', 'out')),
    ('search_string_difference', 3): ('6a', ('in', 'in', 'out')),
    ('area_size', 3): ('c3', ('in', 'in', 'out')),
    ('area_size_limit', 3): ('c4', ('in', 'in', 'out')),
    ('physical_word', 3): ('72', ('in', 'out', 'out')),
    ('set_physical_word', 3): ('73', ('in', 'in', 'in')),
    ('system_register', 2): ('91', ('in', 'out')),
    # and complement/2, blt 53 (a new row, INFERENCE: the mnemonic table's
    # 153 CMPLMNT; meaning from cil es_gin.esp absolute_position/2)
    ('complement', 2): ('53', ('in', 'out')),
    # and new_object/2, blt 1e (F6 fourteenth milestone, 2026-12-22; a new
    # row, INFERENCE: the operand order read from the held nwOBJ words,
    # 2390-23ac, the output in the first byte; the name and arity
    # HELD-SOURCE, cil src/cil_kl0.esp `new_object(_0,_1)`).  Its one
    # caller is OURS: the kernel's `new` (psi/kl0.py KERNEL_ESP)
    ('new_object', 2): ('1e', ('out', 'in')),
    # and change_process/1, blt 99 (F6 fifteenth milestone, 2026-12-24; a
    # new row: the name and arity HELD-SOURCE, cil src/cil_kl0.esp:100; the
    # opcode the mnemonic table's 199 chgPROC; the operand, one integer in
    # the first byte, read from the held words 4593-4598).  Its one caller
    # is OURS: the kernel's dispatcher (psi/kl0.py KERNEL_CHG_ESP)
    ('change_process', 1): ('99', ('in',)),
    # and code/2, blt 07 (CIL, 2026-12-18; a new row, INFERENCE: the
    # mnemonic table's 107 CODE?, among the type tests 100 ATOM? .. 10d
    # OBJ?; code/3 is compiled to it, ClassCompiler.goal)
    ('code', 2): ('07', ('in', 'out')),
    # the source goal code/3 (listed for the census, psi/esp_census.py;
    # goal() compiles it as Y = 0 and code/2, as bind_hook/2 below)
    ('code', 3): ('07', ('in', 'out', 'out')),
    # and location/1, blt 0a (CIL, 2026-12-18; a new row, INFERENCE: the
    # mnemonic table's 10a LOC?; cil src/cil_kl0.esp:161 lists location/1
    # among the KL0 built-ins; es_ins.esp is_type/3 uses it)
    ('location', 1): ('0a', ('in',)),
    # bind_hook(V, Goal) (CIL follow-ups, 2026-12-16): blt 8a BIND_HK
    # (the microcode's name, asm/pu_sysinit.py --mnemonics) with V, the
    # hook's code and the vector of the goal's shared variables; emitted
    # by ClauseCompiler.builtin from ClassCompiler.bind_hook (kl0_opcodes.tsv
    # row 8a, KNOWN-PLAINTEXT sancho2##sancho5)
    ('$bind_hook', 3): ('8a', ('in', 'in', 'in')),
    # the source goal (listed for the census, psi/esp_census.py; goal()
    # compiles it by ClassCompiler.bind_hook into the row above)
    ('bind_hook', 2): ('8a', ('in', 'in')),
    # on_backtrack(Goal, ID) and reset_on_backtrack(ID) (deep sweep follow-up,
    # 2026-12-29): blt 89 ON_BACK with the goal's code reference, the vector
    # of its shared variables and ID out (kl0_opcodes.tsv row 89, KNOWN-
    # PLAINTEXT kappaLUU_as_kappa_interface @2a5 `89 00 01 00`: code in A0,
    # vector in A1, ID to A0), emitted from ClassCompiler.on_backtrack as
    # bind_hook's; blt 8e rstONBK (row 8e, @2ac `8e 00 00 00`).  PRINTED as
    # built-ins for PSI-II: TM-354 p.1 (on-backtrack(Goals,Id),
    # reset-on-backtrack(Id))
    ('$on_backtrack', 3): ('89', ('in', 'in', 'out')),
    ('on_backtrack', 2): ('89', ('in', 'out')),
    ('reset_on_backtrack', 1): ('8e', ('in',)),
    # Kappa-II (IFS No.12, 2026-12-26): built-ins its kernel calls, each
    # KNOWN-PLAINTEXT from kappa2's own source against kappa.ptf (the
    # witnesses are in kl0_opcodes.tsv's rows).  and_string/4 is held as
    # the five-operand instruction with a source position 0 (builtin()).
    ('system_clock', 2): ('92', ('out', 'out')),
    ('subtract_extended', 4): ('4d', ('in', 'in', 'out', 'out')),
    ('hash', 2): ('6b', ('in', 'out')),
    ('type', 2): ('11', ('in', 'out')),
    ('move_string_elements', 4): ('57', ('in', 'in', 'in', 'in')),
    ('and_string', 4): ('58', ('in', 'in', 'in', 'in')),
    ('and_string_elements', 5): ('58', ('in', 'in', 'in', 'in', 'in')),
    ('complement_string', 3): ('5b', ('in', 'in', 'in')),
    # the same operands (KWIC search_F.esp:684 `complement_string_elements(
    # BS1, 0, BS_Length)`) and the microcode's own name of blt 5b, CMPLSTe:
    # one instruction with two names (INFERENCE, 2026-12-27)
    ('complement_string_elements', 3): ('5b', ('in', 'in', 'in')),
    ('word', 3): ('72', ('in', 'out', 'out')),
    ('set_word', 3): ('73', ('in', 'in', 'in')),
    ('location_element', 2): ('25', ('in', 'out')),
    ('put_console', 1): ('7d', ('in',)),
    ('display_console', 1): ('7f', ('in',)),
    ('substring', 7): ('36', ('in', 'in', 'in', 'in', 'out', 'out', 'out')),
    # census built-ins (2026-12-31): the PSI-II names of rows kl0 runs.
    # HELD-SOURCE, cil src/cil_kl0.esp:55-69, "The followings are converted
    # by esp compiler": `integer_to_floating_point(X,Y) ->
    # number_to_single_floating_point(X,Y)` and `floating_point_to_integer(
    # X,Y) -> number_to_integer(X,Y)`, so each is the instruction of the
    # older name (blt 6c, 6d: KNOWN-PLAINTEXT rows); the held microcode's
    # mnemonics are the new names' (16c NtoSFL, 16d NtoINT, asm/pu_sysinit.py
    # --mnemonics).  Users: cil's kl0##builtin wrappers (cil_kl0.esp:190-193)
    ('number_to_single_floating_point', 2): ('6c', ('in', 'out')),
    ('number_to_integer', 2): ('6d', ('in', 'out')),
    # set_pcb(N, I, V), blt 94 (the row set_pcb_entry, INFERENCE): the name
    # and arity HELD-SOURCE (cil_kl0.esp:241, beside pcb/3 = blt 90 above);
    # the opcode the mnemonic table's 194 stPCB beside 190 PCB (INFERENCE)
    ('set_pcb', 3): ('94', ('in', 'in', 'in')),
    # The census built-ins (2026-12-31, psi/readme/espc.md "The census
    # built-ins: kl0 rows"): each the kl0_opcodes.tsv row of the same
    # opcode (INFERENCE rows), the opcode the held microcode's mnemonic
    # table's (asm/pu_sysinit.py --mnemonics), the name and arity cil
    # src/cil_kl0.esp's (HELD-SOURCE), the roles PRINTED (TR-044 App. A
    # pp.39-43) or INFERENCE as docs/census_builtin_rows.tsv gave them (its
    # lines are gone now; the rows keep its columns).  Operands past the
    # third go in the next cell's bytes, as for every two-cell built-in
    ('vector_element_location', 3): ('38', ('in', 'in', 'out')),
    ('second_location', 2): ('3a', ('in', 'out')),
    ('register', 3): ('78', ('in', 'out', 'out')),
    ('set_register', 3): ('79', ('in', 'in', 'in')),
    ('epcb', 4): ('93', ('in', 'in', 'out', 'out')),
    ('halt', 1): ('bf', ('in',)),
    ('address', 2): ('70', ('in', 'out')),
    ('physical_address', 3): ('71', ('in', 'in', 'out')),
    ('area_flags', 3): ('c0', ('in', 'in', 'out')),
    ('page_map_base', 3): ('c2', ('in', 'in', 'out')),
    ('move_page_map', 3): ('c7', ('in', 'in', 'in')),
    ('set_area_flags', 3): ('c8', ('in', 'in', 'in')),
    ('set_page_map_base', 3): ('c9', ('in', 'in', 'in')),
    ('set_area_size', 3): ('ca', ('in', 'in', 'in')),
    ('set_area_size_limit', 3): ('cb', ('in', 'in', 'in')),
    ('set_system_register', 2): ('95', ('in', 'in')),
    ('read_console', 1): ('7e', ('out',)),
    ('get_console', 1): ('7c', ('out',)),
    ('exception_hook', 2): ('8b', ('in', 'in')),
    ('exception_handler_table', 2): ('b4', ('in', 'in')),
    ('set_exception_handler_table', 2): ('b5', ('in', 'in')),
    ('trap', 2): ('b3', ('in', 'in')),
    ('trace_on', 0): ('8f', ()),
    ('trace_off', 0): ('88', ()),
    ('set_system_clock', 2): ('96', ('in', 'in')),
    ('initialize_process', 2): ('97', ('in', 'in')),
    ('create_process', 3): ('98', ('in', 'in', 'in')),       # modes not known: all in (INFERENCE)
    ('kill_process', 1): ('9c', ('in',)),
    ('interrupt_code', 3): ('b0', ('in', 'in', 'out')),
    ('set_interrupt_code', 3): ('b1', ('in', 'in', 'in')),
    ('pop_interrupt_stack', 2): ('b2', ('in', 'in')),        # modes not known (INFERENCE)
    ('interrupt_stack_top', 1): ('b6', ('out',)),
    ('mask_ecc_correction_interrupt', 1): ('c6', ('in',)),
    # the collector's built-ins: the roles psi/psigc.py's memory_manager
    # models already read (INFERENCE there: the pages freed, the entries
    # taken out, out)
    ('collect_free_pages', 1): ('cd', ('out',)),
    ('collect_stack_garbage', 2): ('ce', ('in', 'out')),
    ('collect_garbage', 1): ('cf', ('in',)),
    ('special_function', 2): ('ff', ('in', 'in')),
    ('code_address', 1): ('0f', ('in',)),
    ('protected_type', 1): ('08', ('in',)),
    ('protection_key', 2): ('09', ('in', 'out')),
    ('module', 3): ('0e', ('in', 'out', 'out')),
    ('new_module_entry', 3): ('17', ('in', 'in', 'in')),     # modes not known (INFERENCE)
    ('new_module', 3): ('1b', ('out', 'in', 'in')),
    ('new_protected_object', 3): ('1d', ('out', 'in', 'in')),
    ('new_word', 3): ('1f', ('in', 'in', 'in')),             # modes not known (INFERENCE)
    ('module_element', 3): ('24', ('in', 'in', 'out')),
    ('protected_value', 3): ('26', ('in', 'in', 'out')),
    ('set_module_element', 3): ('2c', ('in', 'in', 'in')),
    ('set_protected_value', 3): ('2e', ('in', 'in', 'in')),
    ('code_position', 4): ('3c', ('in', 'out', 'out', 'out')),
    ('divide_extended', 5): ('4f', ('in', 'in', 'in', 'out', 'out')),
    ('search_characters_forward', 5): ('5e', ('in', 'in', 'in', 'in', 'out')),
    ('search_characters_backward', 5): ('5f', ('in', 'in', 'in', 'in', 'out')),
    ('put_byte', 2): ('a0', ('in', 'in')),
    ('put_double_byte', 2): ('a1', ('in', 'in')),
    ('put_double_byte_swapped', 2): ('a2', ('in', 'in')),
    ('put_vector', 2): ('a3', ('in', 'in')),
    ('put_string', 2): ('a5', ('in', 'in')),
    ('put_string_swapped', 2): ('a6', ('in', 'in')),
    ('put_with_tag', 3): ('a7', ('in', 'in', 'in')),
    ('get_byte', 2): ('a8', ('in', 'out')),
    ('get_double_byte', 2): ('a9', ('in', 'out')),
    ('get_double_byte_swapped', 2): ('aa', ('in', 'out')),
    ('get_vector', 2): ('ab', ('in', 'in')),
    ('get_vector_swapped', 2): ('ac', ('in', 'in')),
    ('get_string', 2): ('ad', ('in', 'in')),
    ('get_string_swapped', 2): ('ae', ('in', 'in')),
    ('get_with_tag', 3): ('af', ('in', 'in', 'in')),
}
# KNOV (IFS No.21, 2026-12-09): the cuts by level, TM-388 4.6 p.111-112
# (PRINTED meanings): relative_cut(Level) cuts "all alternatives below the
# level specified by Level (the depth of levels backward from the current
# level)"; absolute_cut_and_fail(Level) fails after cutting "all
# alternatives below the level specified by Level (including this
# Level)", the Level a level/1 gave.  The instructions are the held
# microcode's mnemonic table's (asm/pu_sysinit.py --mnemonics: 0d9 RCUT,
# 0da ACUTF, beside 0db RCUTF, relative_cut_and_fail's pmi db).  The form,
# the Level in the register named by byte A: INFERENCE from the held
# pimmcsp csp_patern_search check_abort/1 @174 (`27` a slot into A0, `da
# 00 00 00`) and db's witnesses (Level in A0).  No held pmi d9 is
# witnessed.  relative_cut_and_fail(Level) for Level other than 1 (KNOV
# assum_n.esp:295 `relative_cut_and_fail(2)`) is put the same way: Level
# in A0, db (the witnessed form), INFERENCE
# CIL (2026-12-15): absolute_cut(Level), pmi d8 (the mnemonic table's 0d8
# ACUT; its meaning PRINTED, TM-388 4.6 folio 112), the Level in A0 as da's
# (INFERENCE); cil's workspace, tracer and core interpreter use it with a
# level/1 value (es_wks.esp interpret_goal/4, es_int.esp interpret_real/5)
# Census built-ins (2026-12-31): succeed(Level), pmi f4 (the mnemonic
# table's 0f4 SUCCD; its meaning PRINTED, TR-044 A.11 p.42 success(Level)
# and FGCS'84 ANGC2-2 p.5 §3.3): the held cells `f4 R 00 00` in the
# inspectors' command loops (pimmcsp), the Level in A_R as these.  It
# does not return, so the clause ends at it (compile(): no proceed)
LEVEL_CUTS = {'relative_cut': 0xd9, 'absolute_cut_and_fail': 0xda, 'absolute_cut': 0xd8, 'succeed': 0xf4}
# Census built-ins (2026-12-31): the built-ins that are calls, pmi
# instructions of the held mnemonic table (asm/pu_sysinit.py --mnemonics):
# name/arity -> (call opcode, last-call opcode).  Compiled as a local call
# is, the arguments in A0.., the instruction `pmi OP 00 n 00` (n the
# count, as a send's; OURS encoding: no held cell of these); the last call
# in a clause with an environment is the call and the clause's
# deallocate_proceed (the table names no deallocating form).
# predicate_call/N takes any N >= 1
# (cil_kl0.esp:495-500 "the number of arguments not fixed")
PMI_CALLS = {('apply', 2): (0x65, 0x66),
             ('$$call_method', 3): (0x70, 0x71),
             ('raise', 6): (0x69, 0x6a),
             ('$$call_overridden_method', 4): (0x76, 0x77)}
# overridden_method_call/N is not pmi 76's operand order: it is the goal
# form (Table, Name, Obj, Arg2, ..., Argn) (cal-esp deb2.12 output.esp:705,
# HELD-SOURCE), which cil_kl0.esp:519-525 takes apart and calls as
# '$$call_overridden_method'(OD, Method, Args, Obj); not compiled (owner
# decision 2027-01-01 fixes pmi 76 to cil's order)
PREDICATE_CALL = (0x67, 0x68)


def pmi_call(name, n):
    """the PMI_CALLS entry of name/n, or None"""
    if name == 'predicate_call' and n >= 1:
        return PREDICATE_CALL
    return PMI_CALLS.get((name, n))
# comparison macros: source operator -> (blt opcode, swap operands)
# (witnessed by source text, not by mnemonic: kl0_opcodes.tsv rows 62,
# 65, 66, 67; `X =< Y` compiles to `67 Y X`, p_icon.esp `Y=<Icon!height/2`)
# `X =\\= Y` (TM-388 p.67 table: generating predicate not_identical(X, Y),
# PRINTED) compiles to blt 65 as `\\==` does: KNOWN-PLAINTEXT, paragraph
# as_pred.esp (class as_draw_predicate) has ten `=\\=` goals and no `\\==`
# or `==`, and its held code ten blt 65 and no other compare; bar_v.esp:245
# `Count =\\= 0,!,` is held as bar_v draw_element/8 @38b-38c `pmi a7 0a 00
# 00`, `blt 65 09 0a 00` (MENDELS's phase drives, 2026-12-01: top_down.esp
# :244 read_load_menu/3's `Command2 =\\= abort`, the library part's expand)
# `X =:= Y` (CHAL, IFS No.15, 2026-12-08: long.esp powz/6, pown/5): the
# generated predicate identical(X, Y) is PRINTED (program-e.tex:7163, the
# collating-sequence table, beside `X =\\= Y`'s not_identical(X, Y), which
# is blt 65 above, KNOWN-PLAINTEXT); blt 64 is the row identical_64
# (kl0_opcodes.tsv, KNOWN-PLAINTEXT, kl0 op 64 since then) and the held
# microcode's mnemonic table names 164 IDENT beside 165 noIDENT
# (asm/pu_sysinit.py --mnemonics).  That `=:=` compiles to blt 64 is
# INFERENCE from the two names and the 64/65 pairing (no held `=:=` cell)
COMPARE = {'==': ('62', False), '\\==': ('65', False), '=\\=': ('65', False),
           '=:=': ('64', False),
           '<': ('66', False), '>': ('66', True), '=<': ('67', True), '>=': ('67', False)}
UNWITNESSED_GOALS = {'@<', '@>', '@=<', '@>=', '=..'}
# built-ins written by name that are a comparison macro's generated
# predicate: compiled as that operator.  equal/2 (MENDELS's bind_win.esp
# compare_name/2, 2026-11-28): PRINTED, program-e.tex:7161 (the
# collating-sequence table: pattern `X == Y`, predicate for generation
# `equal(X,Y)`) and overview-e.tex:2808 ("Check whether X and Y are
# logically equivalent"); KNOWN-PLAINTEXT, kappa##kappaMDM_parse (kappa2
# KP_MDMPAS.ESP): :1338's `equal(OPE,'\=')`, the last alternative of
# $or$85/1, is `put r1 '\='; blt 62 00 01` @1072-1073, and :1349's
# `equal(OPE , '=')` is `put r1 '='; blt 62 02 01` @10bd-10be (row 62's
# `==`, the first argument first).  In the held test-and-branch form,
# :786/:790's `equal(OPE,'='),!,` give `blt f0 03 07 09` @bb0/@bbc next to
# :782's `OPE == 'and',!,` as `blt f2 03 07 09` @ba4 (espc emits no f0/f2)
COMPARE_BUILTINS = {('equal', 2): '==',
                    # disc (IFS No.50, 2026-12-09): less_than(X, Y) by
                    # name, DATA/TOSSFTB99.esp:5360-5376 `less_than(A,10)`.
                    # PRINTED: less_than(X,Y) is the predicate `X < Y`
                    # generates (program-e.tex:7165; TM-388 p.67 "X < Y
                    # ... less_than(X, Y)"), so compiled as `X < Y` (blt
                    # 66, KNOWN-PLAINTEXT row 66).  The call by name is
                    # the same instruction: KNOWN-PLAINTEXT, kappa2
                    # kappaHLC_struct make_schema_attri_cu/7 and
                    # make_schema_attri_group_cu/8 compile exact with it
                    # (test_espc test_kappa2).  A class's own local
                    # less_than/2 is a call (LOCAL_FIRST below, OURS)
                    ('less_than', 2): '<'}
# (Kappa-II's not_equal(X, Y) by name, here as `X \\== Y` from 2026-12-26,
# is blt 63 in the held kappa package, not `\\==`'s 65: BUILTINS)
# names in COMPARE_BUILTINS a local predicate of the same name and arity
# overrides (OURS: as add/3; equal/2 kept as it was)
LOCAL_FIRST = {('less_than', 2)}
# built-ins written by name that are an arithmetic macro: Y = X op 1.
# increment/2 KNOWN-PLAINTEXT (MENDELS's create step drives, 2026-11-28):
# kappa2 hash.esp:312 `increment(N,N1)` is held as kappa##pb_hash_stack
# reenter_one_by_one/6 @241-242 `a2 00 02` (N copied), `blt 45 00 01 00`
# (add_constant 1, kl0_opcodes.tsv row 45), as espc compiles `N1 = N + 1`.
# decrement/2: INFERENCE, the mirror (subtract_constant, row 46); no held
# use compiled (MENDELS extern.esp decrement_type_count/1)
ARITH_BUILTINS = {('increment', 2): '+', ('decrement', 2): '-'}
# add(X,Y,Z) and subtract(X,Y,Z) written by name: the predicates the
# macros `X + Y` and `X - Y` generate (PRINTED, program-e.tex:7189-7191,
# the arithmetic macro table), so compiled as `Z = X + Y`, `Z = X - Y`
# (INFERENCE: no held cell of a call by name; a local of that name is a
# call).  txtstrct (2026-12-08) lex.esp:128 `add(NUM1, 1, NUM2)`, :194
ARITH3_BUILTINS = {('add', 3): '+', ('subtract', 3): '-',
                   # KNOV (2026-12-09): multiply(X,Y,Z), PRINTED the same
                   # table (program-e.tex:7192, `X * Y`), compiled as
                   # `Z = X * Y` (INFERENCE, as add/3)
                   ('multiply', 3): '*'}


# the comparisons whose never-bound side compiles as a new variable
# (never_bound_identity)
NEVER_BOUND_OPS = ('==', '\\==', '=\\=')


def never_bound_identity(t, outside):
    """The names of the sides of the goal T, `X == Y` (or equal(X,Y)),
    that are a named variable occurring nowhere else: not in OUTSIDE (the
    enclosing head and the other goals of its conjunction,
    ClassCompiler.goals) and not on the other side.  Such a variable is
    unbound when the test runs, and an unbound variable is identical to
    nothing but itself, so the test fails (Prolog's semantics; `==` is
    "logically equivalent", overview-e.tex:2808, PRINTED).

    MENDELS's next gaps (owner decision 2026-11-30, "Go"):
    object_mdl.esp:88 `( FreeMethL == [], ... ; ... )`, FreeMethL written
    nowhere else in write_mdl/3 (a slip in the held source: FreeNameL is
    what it writes).  The variable is put as a new variable (pmi a1 R R)
    and compared, so the test fails at run time.  KNOWN-PLAINTEXT, the
    form ICOT's compiler gave the same slip: kappa2 KP_UPTSTR.ESP:95-98
    (search_ch_loop/6's [a|List] clause, Element bound nowhere in it) is
    held as kappa##kappaUPT_STRING_OPE search_ch_loop/6.11#2 @2af-2b1
    `pmi a1 06 06`, `pmi a7 07 2147`, `blt f2 06 07 01` (a new variable
    in A6, then the test-and-branch compare; @2b4-2b6 the same for
    8521).  Only a singleton is taken: a variable bound later in the
    clause still refuses as an unbound input.

    `X \\== Y` the same (MENDELS's next gaps, owner decision 2026-11-30,
    "Do recommended"): the never-bound side put as a new variable, then
    blt 65, so the test SUCCEEDS.  The form is the `==` one's
    (KNOWN-PLAINTEXT, KP_UPTSTR.ESP:95 above); that ICOT's compiler gave
    `\\==` the same form is INFERENCE (no held `\\==` singleton is
    witnessed).  `X =\\= Y` the same, KNOWN-PLAINTEXT (MENDELS's phase
    drives, 2026-12-01): paragraph dev.esp:71 `S=\\="",!,`, S written
    nowhere else in string_to_term/3, is held as dev string_to_term/3
    @b4-b6 `pmi a1 03 03`, `pmi a9 04 ff 59` (""), `blt f3 03 04 13`
    (a new variable, then the test-and-branch form, which espc does not
    emit: it emits blt 65)."""
    a, b = t[2]
    out = set()
    for x, y in ((a, b), (b, a)):
        if x[0] == 'var' and x[1] != '_' and x[1] not in outside and x[1] not in vars_of(y):
            out.add(x[1])
    return out


def never_bound_slot_object(t, outside):
    """The names of the objects of the slot reads `X!slot` that are a side
    of the goal T, `A = X!slot`, when X is a named variable occurring
    nowhere else (not in OUTSIDE, not on the other side): never bound when
    the read runs.  MENDELS's simulation step (2026-12-03): switch.esp:264-
    266 chkLink/2's second clause `C = Class!flg`, Class not in its head
    (a slip in the held source: its neighbours muching/6, one_all_data/7
    take Class as their first argument).  Before this rule the clause
    refused as an unbound input, and with it, as callers of a refused
    local, chkLink/2, muching/6, swObjData/5, switchObj/4 and get_sw_data/4:
    fmparts.esp:112/118 blink_graphic/3's call, made at every firing, then
    stopped the run ("no method: get_sw_data/4").  The same slip is in the
    SIMPOS package sum (src/textname.v32:17 `:get_textname(_,S) :- S =
    Class!textname;`), which this rule compiles too (census: sum 204 ->
    203 refused, mendels 8 -> 2).  The object is put as a
    new variable (pmi a1 R R, the never_bound_identity form, KNOWN-
    PLAINTEXT for a comparison) before blt 27; that ICOT's compiler did the
    same for a slot read is INFERENCE (no held slot read of a singleton is
    witnessed).  At run time blt 27 on an unbound object is kl0's loud
    refusal ('unbound receiver'), so nothing is decided silently: the real
    PSI raised an exception there (INFERENCE), and example1's run never
    reaches the clause (its get_sw_data/4 takes switchObj/4's [] clause)."""
    a, b = t[2]
    out = set()
    for x, y in ((a, b), (b, a)):
        if x[0] == 'cmp' and x[1] == '!' and len(x[2]) == 2:
            o = x[2][0]
            if (o[0] == 'var' and o[1] != '_' and o[1] not in outside
                    and o[1] not in vars_of(y) and o[1] not in vars_of(x[2][1])):
                out.add(o[1])
    return out


class Goal:
    def __init__(self, kind, **kw):
        self.kind = kind
        self.__dict__.update(kw)

    def __repr__(self):
        return '<goal %s>' % self.kind


# --------------------------------------------------------------------------
# emission

class Asm:
    """Instructions of one predicate, before layout.  Each item is
    ('cell', tag, lo, value) | ('local', op, a, pred_key) | ('choice', op,
    a, label) | ('pool', op, a, term) | ('sym', tag, lo, name) | ('label', L)."""

    def __init__(self):
        self.items = []
        self.nlabel = 0

    def label(self):
        self.nlabel += 1
        return self.nlabel

    def place(self, lab):
        self.items.append(('label', lab))

    def _check(self, cls, op, mn=None):
        if (cls, '%02x' % op) not in WITNESSED:
            raise CompileRefusal('opcode', '%s %02x has no witnessed row' % (cls, op))

    def pmi(self, op, a=0, b=0, c=0):
        self._check('pmi', op)
        for x in (a, b, c):
            if not 0 <= x < 256:
                raise CompileRefusal('register', 'operand %d out of range' % x)
        self.items.append(('cell', 0x20, 0, op << 24 | a << 16 | b << 8 | c))

    def pmi16(self, op, a, imm):
        self._check('pmi', op)
        if not 0 <= imm < 0x8000:
            raise CompileRefusal('integer immediate', '%d: only 0..0x7fff witnessed' % imm)
        self.items.append(('cell', 0x20, 0, op << 24 | a << 16 | imm))

    def blt(self, op, a=0, b=0, c=0):
        self._check('blt', op)
        for x in (a, b, c):
            if not 0 <= x < 256:
                raise CompileRefusal('register', 'operand %d out of range' % x)
        self.items.append(('cell', 0x21, 0, op << 24 | a << 16 | b << 8 | c))

    def atom(self, mode, reg, name):
        # atom cells: get 60rr (rr < 0x4c), unify 604c, put 60(80|r)
        key = {'get': 'get', 'unify': 'unify', 'put': 'put'}[mode]
        if ('atom', key) not in WITNESSED:
            raise CompileRefusal('opcode', 'atom cell %s' % key)
        if mode == 'get':
            if reg >= 0x4c:
                raise CompileRefusal('register', 'get_atom on A%d (>= 0x4c is the unify form)' % reg)
            lo = reg
        elif mode == 'unify':
            lo = 0x4c
        else:
            if reg >= 0x80:
                raise CompileRefusal('register', 'put_atom on A%d' % reg)
            lo = 0x80 | reg
        self.items.append(('sym', 0x60, lo, name))

    def selector(self, name, arity):
        self.items.append(('sym', 0x01, arity, name))

    def named_selector(self, name, arity, cid):
        """A send naming the class CID (decision F6-7, OURS encoding): the
        selector cell tagged 02, then the class's name as an atom cell."""
        self.items.append(('sym', 0x02, arity, name))
        self.items.append(('sym', 0x01, 0, cid))

    def local(self, op, a, key):
        self._check('pmi', op)
        self.items.append(('local', op, a, key))

    def choice(self, op, a, lab):
        self._check('pmi', op)
        self.items.append(('choice', op, a, lab))

    def pool(self, op, a, term):
        self._check('pmi', op)
        self.items.append(('pool', op, a, term))


# --------------------------------------------------------------------------
# the clause compiler

class Clause:
    """One clause: head argument values in register order, body goals."""

    def __init__(self, head, goals, src=None):
        self.head, self.goals, self.src = head, goals, src


class PredDef:
    def __init__(self, name, arity, kind, clauses=None, label=None):
        self.name, self.arity, self.kind = name, arity, kind
        self.clauses = clauses or []
        self.label = label
        self.refusal = None

    @property
    def key(self):
        return (self.name, self.arity, self.kind)


class Regs:
    """Register state of one chunk: holder[r] = ('var', name) | ('val', id)
    | ('perm', name) (a cached copy of a Y variable) | None."""

    def __init__(self):
        self.holder = {}
        self.where = {}           # var name -> register (temporaries and cached Y)
        self.remaining = collections.Counter()   # uses left in the chunk
        self.pending = set()      # argument registers of the chunk's call not yet placed
        self.floor = 0            # the lowest register that may be written (SHALLOW_ARGS)

    def live(self, r):
        h = self.holder.get(r)
        if h is None:
            return False
        if h[0] == 'var':
            return self.remaining[h[1]] > 0
        if h[0] in ('val', 'pvar'):
            return True
        return False              # a cached Y copy can always be reloaded

    def free(self, r):
        """R may be overwritten."""
        return r >= self.floor and not self.live(r)

    def lowest(self, avoid=()):
        """The lowest free register not in AVOID, for the caller to WRITE.
        A free register may still be recorded as holding a cached Y copy
        (or a temporary with no uses left): that record is dropped here,
        since the register is about to be overwritten.  Before this
        (2026-11-25) a caller that wrote the register without recording
        what it put there left `where` pointing at it, and a later read
        of the variable took the new contents: slotset's slot-name put
        (window_pane create/7, `add on w`) and a built-in's output bound
        to a constant (vector_element(V, 0, 5) gave W the element)."""
        r = self.floor
        while not self.free(r) or r in avoid:
            r += 1
        self.evict(r)
        return r

    def evict(self, r):
        """R is about to be overwritten: forget a cached copy it holds."""
        h = self.holder.get(r)
        if h is not None and h[0] in ('perm', 'var') and not self.live(r):
            self.set(r, None)

    def set(self, r, h):
        old = self.holder.get(r)
        if old is not None and old[0] in ('var', 'perm', 'pvar') and self.where.get(old[1]) == r:
            del self.where[old[1]]
        self.holder[r] = h
        if h is not None and h[0] in ('var', 'perm', 'pvar'):
            self.where[h[1]] = r

    def drop(self, r):
        self.set(r, None)


class PredCompiler:
    def __init__(self, cc, pred):
        self.cc, self.pred = cc, pred
        self.asm = Asm()
        self.shallow = False

    def compile(self):
        self.emit()
        if SHALLOW_ARGS and self.shallow:
            # every clause but the last commits (commits(), which no register
            # choice changes): again, with the argument registers kept
            self.asm = Asm()
            self.emit(len(self.pred.clauses) - 1)
        return self.asm

    def emit(self, keep=0):
        """The predicate's items; the first KEEP clauses write no argument
        register before their cut (SHALLOW_ARGS)."""
        cl = self.pred.clauses
        n = len(cl)
        labels = [self.asm.label() for _ in cl]
        if getattr(self.pred, 'repeat', False):
            # split_repeat: c5 n (try, to the cell after the c2), c2 to itself
            body, again = self.asm.label(), self.asm.label()
            self.asm.choice(0xc5, self.pred.arity, body)
            self.asm.place(again)
            self.asm.choice(0xc2, 0, again)
            self.asm.place(body)
        tries = []
        for i, c in enumerate(cl):
            if n > 1:
                self.asm.place(labels[i])
                tries.append(len(self.asm.items))
                if i == 0:
                    self.asm.choice(0xe4, self.pred.arity, labels[1])
                elif i < n - 1:
                    self.asm.choice(0xe2, 0, labels[i + 1])
                else:
                    self.asm.pmi(0xe0)
            ClauseCompiler(self, c, self.pred.arity if i < keep else 0).compile()
        self.shallow = n > 1
        if TRY_KIND and n > 1 and (self.pred.kind in (0x25, 0x35, 0x26, 0x27, 0x36, 0x37)
                                   or not all(self.commits(j, k) for j, k in zip(tries, tries[1:]))):
            for j in tries:
                it = self.asm.items[j]
                if it[0] == 'choice':
                    self.asm.items[j] = ('choice', it[1] - 0x20) + it[2:]
                else:
                    self.asm.items[j] = it[:3] + (it[3] - 0x20000000,)
            self.shallow = False

    def commits(self, j, k):
        """The clause whose try is items[J] (the next one's is items[K]) cuts
        (d0, d2, d5) before it allocates, calls or returns"""
        for it in self.asm.items[j + 1:k]:
            if it[0] == 'local':
                return False
            if it[0] == 'cell' and it[1] == 0x20:
                op = it[3] >> 24
                if op in (0xd0, 0xd2, 0xd5):
                    return True
                if op == 0x5f or 0x60 <= op <= 0x7e or 0xd0 <= op <= 0xde or op in (0xf0, 0xf1, 0xfe):
                    return False
        return False


# e4 / e2 / e0 (FTRYM, FRETRYM, FTRUSTM) or c4 / c2 / c0 (TRYM, RETRYM,
# TRUSTM)?  F6 twelfth milestone (2026-12-19): the held control words make an
# e4 / e2 choice SHALLOW (0d41 keeps the alternative and the trail top in
# registers and builds no frame; ref/psi3/README.md), so it must be cut or
# fail before the clause allocates, calls or returns.  MEASURED over the held
# packages' clauses (the loaded six, 782 classes): all 6,586 clauses under an
# e4 / e2 cut by d0, d2 or d5 before any 5f, call, execute or proceed (0
# exceptions), and no method's clauses (kinds 25 / 35) use e4.  So a chain is
# e4 .. only if every clause but the last commits so, else c4 ..; a method's
# is c4 ...  psi/kl0.py runs the two alike (op_try_me_else).  False: e4
# always, as before (injection 'espc_try_f')
TRY_KIND = True
# F6 twelfth milestone: a local predicate's neck cut is d0, not dc (cut
# above).  False: dc, as before (injection 'espc_local_dc')
LOCAL_CUT = True
# the same milestone: blt 25 after every class constant (to_reg).  False:
# only after a send's receiver, as before (injection 'espc_class_loc')
CLASS_LOC = True
# a vector of 0-6 elements in a head or an explicit unification is GVCT0-GVCT6
# (pmi 30-36), never GVCT with its size (pmi 37): MEASURED, 3,655 sized and 204
# of size 7 or more in the held classes, none smaller.  The held microcode's
# GVCT compares a size word and refuses the short vectors' tags 11-16
# (injection 'espc_gvct')
VEC_SIZED = True


# an e4 / e2 clause writes no argument register while it can still fail: the
# choice is shallow, no frame holds the arguments, and the held control words
# do not give them back (ref/psi3/README.md, twelfth milestone, FINDING 7).
# MEASURED over the held packages: of 6,656 e4 / e2 clauses 157 write a
# register below the arity before the cut, each by a move (pmi 21) with
# nothing after it that can fail, and arithmetic on an argument goes straight
# to a register from the arity up (143 of 143).  Here none is written before
# the cut.  psi/kl0.py gives the arguments back, so it runs the two alike.
# False: the lowest free register, as before (injection 'espc_shallow')
SHALLOW_ARGS = True
# a Y variable made by put_variable_p (pmi a0) is loaded by a4 (PLVAL) every
# time, not only the first, until a unify_local_value (44) or get_value_p (22)
# of it: then by a2.  In the chunk before a call that gives the environment
# back (62, 75) an argument is loaded by a5, but a send's receiver by a4.
# MEASURED on the held packages, loads after an a0: after a4 / a5 only, a4
# 2,794, a5 354, a2 3; after a 44 or 22, a2 95, a4 and a5 none; before 62 / 75
# an argument a5 1,729 against a4 6, the receiver a4 324 against a5 none.  The
# held PVALP (a2) has one row, which copies the cell as it is.  psi/kl0.py
# runs the three alike.  False: a4 / a5 once, then a2, as before (injection
# 'espc_unsafe')
UNSAFE_KEPT = True


class ClauseCompiler:
    def __init__(self, pc, clause, floor=0):
        self.floor = floor
        self.pc, self.cc, self.asm = pc, pc.cc, pc.asm
        self.clause = clause
        self.arity = pc.pred.arity

    def loaded(self, name):
        """Y variable NAME was loaded by a4 / a5 (or copied)"""
        if not UNSAFE_KEPT:
            self.unsafe.discard(name)

    def settled(self, name):
        """Y variable NAME was unified by 44 or 22"""
        if UNSAFE_KEPT:
            self.unsafe.discard(name)

    def local_op(self, name, last, receiver=False):
        """The load of Y variable NAME as a call's argument"""
        if name not in self.unsafe:
            return 0xa2
        return 0xa5 if last and self.env and not (receiver and UNSAFE_KEPT) else 0xa4

    def loose_unbound(self, name):
        """KNOV (to_reg): NAME is in no head argument and every goal that
        names it is a built-in, so nothing outside the built-ins could have
        bound it (the never-bound variable of a slip)"""
        hv = collections.Counter()
        for v in self.clause.head:
            value_vars(v, hv)
        if name in hv:
            return False
        # DESQ (IFS No.64, 2026-12-26): nor could a call after the clause's
        # FIRST goal have bound it before that goal ran: assertretract.esp
        # :177-179 `Obj!next:= Obj1, insert(Obj1,...)` (`:=` for `=`, a slip
        # in held source that the PSI compiled; its neighbours have `=`),
        # and dval.esp:331 `t_var(-(X)):- atom(X)`, whose head expression is
        # computed after the body.  INFERENCE as in to_reg; loud at run time
        # where the built-in needs a value
        # (a variable the clause itself unifies later, `X = Obj!flg, Obj = C`,
        # still refuses: the order is the slip there, or espc's own)
        users = [g for g in self.clause.goals if name in getattr(g, 'vars', {})]
        # (nor a first goal that is a call and names it only inside an
        # expression, `clas(F-FV,X,L,R)`: the expression comes before the call)
        first = users and users[0]
        if users and (first.kind not in ('call', 'send') or not any(
                plain_in(name, v) for v in getattr(first, 'args', ()))) and not any(
                g.kind == 'unify' and ('var', name) in (g.left, g.right) for g in users):
            return True
        return all(g.kind == 'builtin' for g in self.clause.goals if name in getattr(g, 'vars', {}))

    # -- analysis -----------------------------------------------------------
    def analyse(self):
        goals = self.clause.goals
        self.chunk_of_goal = []
        chunk = 0
        occ = collections.defaultdict(set)
        counts = collections.defaultdict(collections.Counter)    # chunk -> var -> n
        for v in self.clause.head:
            for name, k in value_vars(v, collections.Counter()).items():
                occ[name].add(0)
                counts[0][name] += k
        self.ncalls = 0
        for g in goals:
            self.chunk_of_goal.append(chunk)
            for name, k in g.vars.items():
                occ[name].add(chunk)
                counts[chunk][name] += k
            if g.kind in ('call', 'send'):
                chunk += 1
                self.ncalls += 1
        self.counts = counts
        self.perm = [v for v in self._order(occ) if len(occ[v]) > 1]
        self.y = {v: i for i, v in enumerate(self.perm)}
        last_is_call = goals and goals[-1].kind in ('call', 'send')
        self.need_env = bool(self.perm) or self.ncalls > 1 or (self.ncalls == 1 and not last_is_call)
        self.env = False
        self.pending_perm = {}     # head arguments to save in Y at the allocate
        self.seen = set()          # variables already initialised
        self.unsafe = set()        # Y variables first made by put_variable_p (UNSAFE_KEPT)
        self.after_call = False

    def _order(self, occ):
        out = []
        for v in self.clause.head:
            for name in value_vars(v, collections.Counter()):
                if name not in out:
                    out.append(name)
        for g in self.clause.goals:
            for name in g.vars:
                if name not in out:
                    out.append(name)
        return out

    def ensure_env(self):
        if not self.env:
            if not self.need_env:
                raise CompileRefusal('internal', 'environment needed but not planned')
            self.asm.pmi(0x5f, len(self.perm))
            self.env = True
            # head arguments that are permanent are saved now (the held code
            # saves them at the allocate, after the first built-ins: e.g.
            # list_index_buffer $or$2/4 `66 00 04, d0, 5f 03, 20 01 00, 20 02 01`)
            for name in sorted(self.pending_perm, key=lambda v: self.y[v]):
                r = self.R.where.get(name)
                self.asm.pmi(0x20, r, self.y[name])
                self.R.set(r, ('perm', name))
            self.pending_perm = {}

    @property
    def envsize(self):
        return len(self.perm)

    # -- the chunk's register state ----------------------------------------
    def new_chunk(self, k, call=None):
        self.R = Regs()
        self.R.floor = self.floor
        for name, n in self.counts.get(k, {}).items():
            if name not in self.y:
                self.R.remaining[name] = n
        self.targets = {}
        if call is not None:
            for i, a in enumerate(call.args):
                if a[0] == 'var' and a[1] not in self.y and a[1] not in self.targets:
                    self.targets[a[1]] = i
            self.R.pending = set(range(len(call.args)))

    def use(self, name):
        if name in self.y:
            return
        if self.R.remaining[name] > 0:
            self.R.remaining[name] -= 1

    # -- compile -----------------------------------------------------------
    def compile(self):
        self.analyse()
        goals = self.clause.goals
        first_call = next((g for g in goals if g.kind in ('call', 'send')), None)
        self.new_chunk(0, first_call)
        self.head()
        if not goals:
            return self.finish_proceed()
        for i, g in enumerate(goals):
            last = i == len(goals) - 1
            k = g.kind
            if k == 'cut':
                if self.cut(i, last) == 'stop' or last:
                    return
            elif k == 'fail':
                self.asm.pmi(0xfe)
                return
            elif k == 'relative_cut_and_fail':
                # pmi db (kl0_opcodes.tsv): the Level put into A0, db, and
                # the clause's proceed after it, as the held code has it
                # (kappa2 hash.esp:166-168 is pb_hash_stack
                # search_and_get/5.11#1 `a7 00 00 01, db 00 00 00, f0`;
                # KP_MDMART.ESP:58 ends `a7 00 00 01, db, f1 0b`)
                if not last:
                    raise CompileRefusal('relative_cut_and_fail/1', 'only as the last goal witnessed')
                if getattr(g, 'value', None) is not None:
                    # a computed Level (cbcdss b_w_man.esp:154 `level(Level),
                    # relative_cut_and_fail(Level-Home)`, 2026-12-27): the
                    # value into A0, then the same db (INFERENCE: the held
                    # cells take the Level from A0; none is computed)
                    v = self.to_reg(g.value, scratch=True)
                    self.consume(g.value, v)
                    if v != 0:
                        self.asm.pmi(0xa3, 0, v)
                else:
                    self.asm.pmi16(0xa7, 0, getattr(g, 'level', 1))
                self.asm.pmi(0xdb)
                return self.finish_proceed()
            elif k == 'true':
                if last:
                    return self.finish_proceed()
            elif k == 'level_cut' and g.name == 'succeed':
                # succeed/1 (pmi f4) does not return: the clause ends there,
                # with no proceed, as in every held f4 cell (pimmcsp's
                # inspectors: the next cell is the next clause's)
                self.inline(g)
                return
            elif k in ('call', 'send'):
                self.call(g, last)
                if last:
                    return
                self.after_call = True
                nxt = next((h for h in goals[i + 1:] if h.kind in ('call', 'send')), None)
                self.new_chunk(self.chunk_of_goal[i] + 1, nxt)
            else:
                self.inline(g)
                if last:
                    return self.finish_proceed()

    def finish_proceed(self):
        if self.env:
            self.asm.pmi(0xf1, 8 + self.envsize)
        else:
            self.asm.pmi(0xf0)

    def cut(self, i, last):
        goals = self.clause.goals
        self.floor = self.R.floor = 0          # committed
        if i + 1 < len(goals) and goals[i + 1].kind == 'fail' and i + 2 == len(goals):
            self.asm.pmi(0xd5)                     # !, fail
            return 'stop'
        if self.env:
            if last:
                self.asm.pmi(0xd4, 8 + self.envsize)
            elif self.after_call:
                self.asm.pmi(0xd3, self.envsize)
            else:
                self.asm.pmi(0xd1, self.envsize)
            return
        if last:
            self.asm.pmi(0xd2)
        elif i == 0 or all(g.kind in ('cut', 'true') for g in goals[:i]):
            # dc compares the barrier in A_arity, which a send leaves there
            # (held word 03a1) and a local call does not (0471-0481); the held
            # locals cut by d0 (2,173; no dc / dd / de in any local, MEASURED)
            if self.pc.pred.kind in (0x11, 0x12) and LOCAL_CUT:
                self.asm.pmi(0xd0)
            else:
                self.asm.pmi(0xdc, self.arity)
        else:
            self.asm.pmi(0xd0)

    # -- head --------------------------------------------------------------
    def head(self):
        later = []
        for i, v in enumerate(self.clause.head):
            self.R.set(i, None)
        # first pass: which registers hold first-occurrence temporaries
        first = set()
        for i, v in enumerate(self.clause.head):
            if v[0] == 'var' and v[1] not in self.y and v[1] not in self.seen:
                self.seen.add(v[1])
                first.add(i)
                self.R.set(i, ('var', v[1]))
                self.use(v[1])
            elif v[0] == 'var' and v[1] not in self.y:
                # a repeated temporary: its argument register is still to
                # be compared (get_value, 23, in the second pass), so it is
                # not free for an earlier argument's list or structure
                # elements.  Before this (txtstrct, 2026-12-08) it was left
                # unmarked: parse.esp:674 `colon(LEX1,[No|LINE1],LEX1,
                # [No|LINE1])` put LINE1 (get_list 2b's tail) in argument
                # 2, the get_value 23 of LEX1 then dropped it, and argument
                # 3's LINE1 had no register (KeyError).  KNOWN-PLAINTEXT:
                # paragraph##history_manipulator mem/4 is held with the
                # list's tail in r4 (`41 04` @368), not in r3, argument 3
                # still to compare (`23 03 04` @36e); espc now emits the
                # same `41 04` (it wrote r3 and compared it before).  The
                # fix also compiles 11 kappa2 predicates refused before
                # ("temporary lost its register"), no exact row lost
                self.R.set(i, ('val', ('arg', i)))
            else:
                self.R.set(i, ('val', ('arg', i)))
        for i, v in enumerate(self.clause.head):
            k = v[0]
            if i in first:
                continue
            if k == 'void':
                self.R.drop(i)
            elif k == 'var':
                name = v[1]
                if name in self.y:
                    if name not in self.seen and self.env:
                        # the environment was allocated by an earlier
                        # argument's structure: save now (before this fix
                        # the save was lost, e.g. `t([X|R],A,B) :- ...`)
                        self.seen.add(name)
                        self.asm.pmi(0x20, i, self.y[name])
                        self.R.set(i, ('perm', name))
                    elif name not in self.seen:
                        self.seen.add(name)
                        self.pending_perm[name] = i
                        self.R.set(i, ('pvar', name))
                    elif name in self.pending_perm:
                        self.asm.pmi(0x23, i, self.R.where[name])
                        self.R.drop(i)
                    else:
                        self.ensure_env()
                        self.asm.pmi(0x22, i, self.y[name])
                        self.R.drop(i)
                elif self.R.holder.get(i) != ('var', name):
                    r = self.R.where[name]
                    self.asm.pmi(0x23, i, r)
                    self.use(name)
                    self.R.drop(i)
            else:
                self.get_value(i, v, later)
        while later:
            r, v = later.pop(0)
            self.get_value(r, v, later)

    def get_value(self, r, v, later):
        """Unify register R (get mode) with the non-variable value V.  R is
        free afterwards (a structure's elements are read by the unify
        instructions that follow)."""
        if tuple(v[:2]) == ('atom', '{}'):
            # MENDELS (2026-11-28): `{}` in a head, or got against a
            # register (`X = {}`), is the empty vector, as it is when put
            # (put_value's pmi b0, below): pmi 30 get_vector_0
            # (kl0_opcodes.tsv row 30, KNOWN-PLAINTEXT: sancho2##sancho1
            # find_p_role/3 @140, sancho1.esp:60 head `find_p_role(Obj,{},
            # Case)`; kappaBCM_logical_sequence_read $or$0/2 @2f6,
            # BCMLOGSEQ.ESP:541 `Tail_value = {}`).  MENDELS needs it:
            # mdl_ckutil.esp:150-160 message_type/2 sets `NMesgTp = {}` and
            # recurses on it, and ends only because atom({}) is false and
            # its head `message_type({},"")` matches.  `{}` inside a
            # structure is still the atom '{}' (OURS, not witnessed)
            v = ('vec0',)
        k = v[0]
        a = self.asm
        h = self.R.holder.get(r)
        if h is None or h[0] == 'val' or (h[0] == 'var' and not self.R.live(r)):
            self.R.drop(r)
        if k == 'vec0':
            a.pmi(0x30, r)
            return
        if k == 'atom':
            if v[1] == '[]':
                a.pmi(0x26, r)
            else:
                a.atom('get', r, v[1])
        elif k == 'int' and small(v[1]):
            a.pmi16(0x27, r, v[1])
        elif ground(v):
            a.pool(0x29, r, pool_term(v))
            self.note_refs(v)
        elif k == 'list':
            items, tail = v[1], v[2]
            car = items[0]
            cdr = ('list', items[1:], tail) if len(items) > 1 else tail
            if car[0] == 'var' and cdr[0] == 'var' and car[1] not in self.seen and cdr[1] not in self.seen \
                    and car[1] not in self.y and cdr[1] not in self.y and car[1] != cdr[1]:
                hr = self.R.lowest()
                self.R.set(hr, ('var', car[1]))
                tr = self.R.lowest()
                self.R.set(tr, ('var', cdr[1]))
                self.seen.update((car[1], cdr[1]))
                self.use(car[1])
                self.use(cdr[1])
                a.pmi(0x2b, r, hr, tr)
                return
            a.pmi(0x2a, r)
            self.unify_seq([car, cdr], later, list_cdr=True)
        elif k == 'vec':
            n = len(v[1])
            if n < 7 if VEC_SIZED else n in (2, 3):
                a.pmi(0x30 + n, r)
            else:
                a.pmi(0x37, r, 0, n)
            self.unify_seq(v[1], later)
        elif k == 'int':
            a.pool(0x29, r, pool_term(v))
        else:
            raise CompileRefusal('head term', 'a %s in a head' % k)

    def unify_seq(self, els, later, list_cdr=False):
        """unify_* instructions for the elements ELS of a structure being
        read (or, in a body, built).  A nested list in the last (cdr)
        position continues inline with unify_list."""
        a = self.asm
        j = 0
        while j < len(els):
            e = els[j]
            is_cdr = list_cdr and j == len(els) - 1
            k = e[0]
            if k == 'void':
                n = 1
                while j + n < len(els) and els[j + n][0] == 'void' and not (list_cdr and j + n == len(els) - 1):
                    n += 1
                a.pmi16(0x4b, 0, n)
                j += n
                continue
            if k == 'var':
                name = e[1]
                if name in self.y:
                    if name not in self.seen:
                        self.seen.add(name)
                        self.ensure_env()
                        a.pmi(0x40, self.y[name])
                    else:
                        self.ensure_env()
                        a.pmi(0x44, self.y[name])
                        self.settled(name)
                else:
                    if name not in self.seen:
                        self.seen.add(name)
                        r = self.R.lowest()
                        self.R.set(r, ('var', name))
                        a.pmi(0x41, r)
                        self.use(name)
                    else:
                        a.pmi(0x45, self.R.where[name])
                        self.use(name)
            elif k == 'reg':
                # a slot read hoisted before the get (hoist_slots)
                a.pmi(0x45, e[1])
                self.R.drop(e[1])
            elif k == 'atom':
                a.atom('unify', 0, e[1])
            elif k == 'int' and small(e[1]):
                a.pmi16(0x47, 0, e[1])
            elif k == 'list' and is_cdr and not ground(e):
                a.pmi(0x4a)
                items, tail = e[1], e[2]
                car = items[0]
                cdr = ('list', items[1:], tail) if len(items) > 1 else tail
                els = els[:j] + [car, cdr]
                list_cdr = True
                continue
            elif ground(e):
                a.pool(0x49, 0, pool_term(e))
                self.note_refs(e)
            elif k in ('list', 'vec'):
                r = self.R.lowest()
                self.R.set(r, ('val', ('nested', id(e))))
                a.pmi(0x41, r)
                later.append((r, e))
            else:
                raise CompileRefusal('head term', 'a %s inside a structure' % k)
            j += 1

    def note_refs(self, v):
        k = v[0]
        if k == 'class':
            self.cc.ref(v[1])
        elif k == 'vec':
            for x in v[1]:
                self.note_refs(x)
        elif k == 'list':
            for x in v[1]:
                self.note_refs(x)
            self.note_refs(v[2])

    # -- values into registers ---------------------------------------------
    def to_reg(self, v, prefer=None, scratch=False):
        """Code putting value V in a register; -> the register.  The
        register is marked as holding ('val', ...) until released."""
        a = self.asm
        k = v[0]
        R = self.R
        avoid = () if scratch else R.pending

        def pick():
            if prefer is not None and R.free(prefer):
                return prefer
            return R.lowest(avoid)
        if k == 'var':
            name = v[1]
            if name in self.y:
                if name not in self.seen:
                    if not self.loose_unbound(name) or any(
                            R.where.get(q) is None for q in self.pending_perm):
                        raise CompileRefusal('unbound input', 'variable %s used before it is bound, as a built-in input' % name)
                    # DESQ (2026-12-26): a never-bound PERMANENT variable
                    # too, a new variable in Y (pmi a0): qucomp/utilit.esp
                    # :209-211 `clas(F-FV,[X1-X1V|X],...):- X1=<F,
                    # clas(F-FV,X,L,R)`, whose head expressions are
                    # computed after the body (the esp/ copy of the same
                    # file writes ``(F-FV): the slip was found and mended
                    # there, HELD-SOURCE)
                    self.ensure_env()
                    r = pick()
                    self.seen.add(name)
                    a.pmi(0xa0, r, self.y[name])
                    self.unsafe.add(name)
                    R.set(r, ('perm', name))
                    return r
                r = R.where.get(name)
                if r is not None and R.holder.get(r) in (('perm', name), ('pvar', name)):
                    return r
                self.ensure_env()
                r = pick()
                op = 0xa4 if name in self.unsafe else 0xa2
                self.loaded(name)
                a.pmi(op, r, self.y[name])
                R.set(r, ('perm', name))
                return r
            if name not in self.seen:
                # a SINGLETON (a variable occurring once in the clause) as a
                # built-in's input is a new variable (CHAL, IFS No.15,
                # 2026-12-08: held alg.esp:426 `compare_lpp(_,_,>) :-
                # P1>P2, !;` and translate.esp:719 `(atomic(Y);unbound(X))`,
                # slips in held source that the PSI compiled; before, the
                # whole predicate was refused and every caller with it).
                # pmi a1 puts a new variable, the never_bound_identity form
                # (KNOWN-PLAINTEXT there for `==`); for any other built-in
                # INFERENCE.  At run time kl0's built-ins refuse an unbound
                # where they need a value, so the clause is loud only if
                # reached (unbound/1 succeeds on it).  A variable bound
                # later in the clause still refuses here, as before.
                # KNOV (IFS No.21, 2026-12-09): also a temporary used more
                # than once whose first use is a built-in's input (held
                # assum_n.esp:425-429 check_one/4, `first(One1,P_name1),
                # second(One1,P_id1)` with One1 bound nowhere: a slip, the
                # head has One).  The variable IS unbound there, so the new
                # variable is its value and its later uses read it
                # (INFERENCE, as the singleton's); a permanent variable
                # still refuses (above)
                if sum(c.get(name, 0) for c in self.counts.values()) != 1 and not self.loose_unbound(name):
                    raise CompileRefusal('unbound input', 'variable %s used before it is bound, as a built-in input' % name)
                r = pick()
                a.pmi(0xa1, r, r)
                self.seen.add(name)
                R.set(r, ('var', name))
                return r
            return R.where[name]
        if k == 'atom' and v[1] != '{}':
            r = pick()
            a.atom('put', r, v[1])
            R.set(r, ('val', id(v)))
            return r
        if k == 'int' and small(v[1]):
            r = pick()
            a.pmi16(0xa7, r, v[1])
            R.set(r, ('val', id(v)))
            return r
        if k == 'flt':
            # MENDELS (2026-11-27): pmi a8 and a float cell (tag 0a) after
            # it, as paragraph color_line_v @402-403 puts 11.0 (`a8 01 00
            # 00`, float 11.0; c_line_v.esp:182); single precision
            # (kl0.Flt's INFERENCE)
            import struct
            r = pick()
            a.pmi(0xa8, r)
            a.items.append(('cell', 0x0a, 0, struct.unpack('>I', struct.pack('>f', v[1]))[0]))
            R.set(r, ('val', id(v)))
            return r
        if k == 'class':
            r = pick()
            # the constant is a location; LOCelm (blt 25) reads the object
            # through it.  MEASURED (F6 twelfth milestone, 2026-12-19): of
            # the 3,300 class constants the held classes put, 3,298 have
            # blt 25 on the same register next (the other two are passed as
            # they are, pimscsi##pseudo_scsi); syspsi's SLOT, stSLOT and
            # send take the exception on the constant itself
            a.pool(0xa9, r, pool_term(v))
            self.cc.ref(v[1])
            if CLASS_LOC:
                a.blt(0x25, r, r, 0)
            R.set(r, ('val', id(v)))
            return r
        if k == 'codepred':
            # a code reference to a local predicate (bind_hook's goal):
            # put_constant of a pool cell resolved by layout
            r = pick()
            a.pool(0xa9, r, v)
            R.set(r, ('val', id(v)))
            return r
        if (k == 'vec' and not v[1]) or v == ('atom', '{}'):
            # `{}` (which the reader gives as the atom '{}') put in a body
            # is pmi b0, the empty vector (typewin.esp:259, PCAACCA.ESP:93;
            # kl0_opcodes.tsv row b0, step 3d).  In a head or got against a
            # register it is pmi 30 (get_value, MENDELS 2026-11-28); inside a
            # structure it stays the atom (OURS)
            r = pick()
            a.pmi(0xb0, r)
            R.set(r, ('val', id(v)))
            return r
        if ground(v):
            r = pick()
            a.pool(0xa9, r, pool_term(v))
            self.note_refs(v)
            R.set(r, ('val', id(v)))
            return r
        if k == 'slot':
            return self.slot_get(v, prefer, avoid)
        if k == 'arith':
            return self.arith(v, prefer, avoid)
        if k in ('list', 'vec'):
            return self.build(v, prefer, avoid)
        if k == 'void':
            # `_` as a built-in's input is a new variable, as a singleton
            # above (Kappa-II, 2026-12-26: pcn.esp:2152 `vector_to_list(V,
            # _,L)`, a list with an open tail)
            r = pick()
            a.pmi(0xa1, r, r)
            R.set(r, ('val', id(v)))
            return r
        raise CompileRefusal('value', 'cannot put a %s' % k)

    def hoist_slots(self, v):
        """V with every slot read among its elements (at any depth)
        replaced by ('reg', R, slot): the read done now into R, which
        unify_seq reads with unify_value (see unify/2's bound case)."""
        k = v[0]
        if k == 'slot' or k == 'arith' and not ground(v):
            # an expression inside the structure (ICOTEXT window_test.esp
            # :55-60 set_initial_list/5 `T1 = [superior(Oya),size(W-200,
            # 200)]` with T1 bound, 2026-12-09) is evaluated first, as a
            # structure put evaluates one (build's pre-evaluated elements);
            # INFERENCE from that put, the same expression on the bound side.
            # KNOWN-PLAINTEXT: five predicates refused before now compile
            # to their held cells exactly (paragraph scroll and scale
            # draw_title/8, profiler_icon_image_lib test/1; kappa2
            # create_replace_format/6, write_isr/3's $or$; test_espc)
            r = self.to_reg(v, scratch=False)
            self.R.set(r, ('val', ('hoisted', id(v))))
            return ('reg', r, v)
        if k == 'vec':
            els = [self.hoist_slots(e) for e in v[1]]
            return v if all(a is b for a, b in zip(els, v[1])) else ('vec', els)
        if k == 'list':
            els = [self.hoist_slots(e) for e in v[1]]
            tail = self.hoist_slots(v[2])
            if tail is v[2] and all(a is b for a, b in zip(els, v[1])):
                return v
            return ('list', els, tail)
        return v

    def consume(self, v, r):
        """V (just read from register R) has been used once."""
        if v[0] == 'var':
            self.use(v[1])
        elif self.R.holder.get(r) and self.R.holder[r][0] == 'val':
            self.R.drop(r)

    def slot_get(self, v, prefer, avoid):
        obj, name = v[1], v[2]
        R = self.R
        if obj[0] == 'var' and obj[1] in getattr(self, 'fresh_obj', ()) and not isinstance(name, tuple):
            # a never-bound object (never_bound_slot_object): a new variable
            o = R.lowest()
            self.asm.pmi(0xa1, o, o)
            R.set(o, ('val', 'obj'))
            n = R.lowest()
            R.set(n, ('val', 'name'))
            self.asm.atom('put', n, name)
            R.drop(o)
            R.drop(n)
            out = prefer if prefer is not None and R.free(prefer) else R.lowest(avoid)
            self.asm.blt(0x27, o, n, out)
            R.set(out, ('val', id(v)))
            return out
        o = self.to_reg(obj, scratch=True)
        held = R.holder.get(o)
        R.set(o, ('val', 'obj'))     # keep it while the name goes in
        if isinstance(name, tuple):  # named by a variable (classify's `!`)
            n = self.to_reg(name, scratch=True)
            hn = R.holder.get(n)
            R.set(n, ('val', 'name'))
            R.set(o, held)
            self.consume(obj, o)
            R.set(n, hn)
            self.consume(name, n)
        else:
            n = R.lowest()
            R.set(n, ('val', 'name'))
            self.asm.atom('put', n, name)
            R.set(o, held)
            self.consume(obj, o)
            R.drop(n)
        if prefer is not None and R.free(prefer):
            out = prefer
        else:
            out = R.lowest(avoid)
        self.asm.blt(0x27, o, n, out)
        R.set(out, ('val', id(v)))
        return out

    def arith(self, v, prefer, avoid):
        op, x, y = v[1], v[2], v[3]
        if op == 'neg':
            return self.negate(x, prefer, avoid)
        if x[0] == 'int' and y[0] == 'int' and op in BITOPS:
            val = {'/\\': x[1] & y[1], '\\/': x[1] | y[1], 'xor': x[1] ^ y[1],
                   '<<': (x[1] << y[1]) & 0xffffffff, '>>': x[1] >> y[1]}[op]
            if val >= 0x80000000:
                val -= 0x100000000
            return self.to_reg(('int', val), prefer)
        if x[0] == 'int' and y[0] == 'int' and op not in DIVMOD and op not in BITOPS:
            val = {'+': x[1] + y[1], '-': x[1] - y[1], '*': x[1] * y[1],
                   '/': x[1] // y[1] if y[1] else None}[op]
            if val is None:
                raise CompileRefusal('arithmetic', 'division by zero')
            return self.to_reg(('int', val), prefer)
        if op in BITOPS:
            return self.bitop(op, x, y, prefer, avoid)
        if op in DIVMOD:
            return self.divmod_(op, x, y, prefer, avoid)
        if op in ('+', '*') and x[0] == 'int' and y[0] != 'int':
            x, y = y, x
        imm = {'+': 0x45, '-': 0x46, '*': 0x48, '/': 0x49}
        # a NEGATIVE integer is put in a register (to_reg: a pool
        # constant) and takes the register form below (the edit-the-
        # expanded-object step, 2026-12-01: MENDELS sin_cos.esp:185
        # `X2 is X * -1`).  LABEL: OURS (no held cell shows a negative
        # immediate).  Since T5 (2026-12-03) one above 255 takes the same
        # register form (to_reg's pool constant): TM-134's with_user_window
        # `Ch-#"0"` (#"0" is JIS 0x2330) and date_time's `T / 3600000`.
        # LABEL: OURS (the register forms are witnessed, blt 40-43 below;
        # no held cell shows an immediate above 255, so none is emitted)
        if y[0] == 'int' and 0 <= y[1] <= 255:
            xr, r = self.source_dest(x, prefer, avoid)
            self.asm.blt(imm[op], xr, y[1], r)
            return r
        if op in ('-', '+', '*'):
            # blt 41 subtract and blt 40 add (step 3c), both witnessed
            # with the result over the first operand; blt 42 multiply
            # likewise (step 3m row; paragraph##h layout/2 @73 `42 01 02
            # 01`, h.esp:21 `(Obj!num - 1)*Obj!x_space`), emitted since
            # 2026-11-25
            yr = self.to_reg(y, scratch=False)
            held = self.R.holder.get(yr)
            # as in builtin(): a variable's register stays the variable's,
            # so X may read it too (`S - (S + 1)`); so does a head argument
            # still waiting to be saved in its Y (a 'pvar', live, so not
            # reused): marked 'rhs', it lost its `where` entry, and X's
            # read of it allocated the environment with no register to
            # save it from (a TypeError, first reached through X*Y:
            # paragraph##receiver send/7, `C*Elm*4 + C`, 2026-11-25)
            if not (y[0] == 'var' and held in (('var', y[1]), ('pvar', y[1]))):
                self.R.set(yr, ('val', 'rhs'))
            xr, r = self.source_dest(x, prefer, avoid)
            self.R.set(yr, held)
            self.asm.blt({'-': 0x41, '+': 0x40, '*': 0x42}[op], xr, yr, r)
            self.consume(y, yr)
            return r
        if op == '/':
            # X/Y: blt 43 with the quotient over the first operand, as
            # paragraph color_line_v @3f6 and @401 `43 00 01 00` and
            # color_bar_v draw_element/6 @345 `43 00 02 00` (c_bar_v.esp:252
            # `HF = UnitHF*CountF/YUnitF`), emitted since MENDELS
            # (2026-11-27); h.esp's `43 01 00 00` puts it over the second
            yr = self.to_reg(y, scratch=False)
            held = self.R.holder.get(yr)
            if not (y[0] == 'var' and held in (('var', y[1]), ('pvar', y[1]))):
                self.R.set(yr, ('val', 'rhs'))
            xr, r = self.source_dest(x, prefer, avoid)
            self.R.set(yr, held)
            self.asm.blt(0x43, xr, yr, r)
            self.consume(y, yr)
            return r
        raise CompileRefusal('arithmetic X%sY' % op, 'on two registers')

    def bitop(self, op, x, y, prefer, avoid):
        r"""`X /\ Y`, `X \/ Y`, `X xor Y`, `X << Y`, `X >> Y` (BITOPS): blt
        50/51/52/54/55 X Y Z, Z a fresh register (OURS)"""
        R = self.R
        xr = self.to_reg(x, scratch=False)
        xh = R.holder.get(xr)
        if not (x[0] == 'var' and xh in (('var', x[1]), ('pvar', x[1]))):
            R.set(xr, ('val', 'rhs'))
        yr = self.to_reg(y, scratch=False)
        yh = R.holder.get(yr)
        if not (y[0] == 'var' and yh in (('var', y[1]), ('pvar', y[1]))):
            R.set(yr, ('val', 'rhs'))
        out = prefer if prefer is not None and R.free(prefer) else R.lowest(avoid)
        R.set(xr, xh)
        R.set(yr, yh)
        self.consume(x, xr)
        self.consume(y, yr)
        self.asm.blt(BITOPS[op], xr, yr, out)
        R.set(out, ('val', 'arith'))
        return out

    def divmod_(self, op, x, y, prefer, avoid):
        """`X mod Y` / `X div Y` (DIVMOD): blt 44 X Y Q and the cell R << 24
        (kl0_opcodes.tsv row 44, the `mod` macro's own witness, bar_v.esp
        :333 `44 00 02 02`, `03000000`).  The witness writes the quotient
        over Y's register and the remainder to a fresh one; here (OURS,
        so that no live register is written) X and Y are read where they
        are, and both results go to fresh registers: the one the macro
        names (the remainder for mod, the quotient for div) is the value,
        the other is dropped"""
        R = self.R
        xr = self.to_reg(x, scratch=False)
        xh = R.holder.get(xr)
        if not (x[0] == 'var' and xh in (('var', x[1]), ('pvar', x[1]))):
            R.set(xr, ('val', 'rhs'))
        yr = self.to_reg(y, scratch=False)
        yh = R.holder.get(yr)
        if not (y[0] == 'var' and yh in (('var', y[1]), ('pvar', y[1]))):
            R.set(yr, ('val', 'rhs'))
        out = prefer if prefer is not None and R.free(prefer) else R.lowest(avoid)
        R.set(out, ('val', 'arith'))
        other = R.lowest(set(avoid or ()) | {out})
        R.set(xr, xh)
        R.set(yr, yh)
        self.consume(x, xr)
        self.consume(y, yr)
        q, r = (other, out) if op == 'mod' else (out, other)
        self.asm.blt(0x44, xr, yr, q)
        self.asm.items.append(('cell', 0x00, 0, r << 24))
        R.drop(other)
        R.set(out, ('val', 'arith'))
        return out

    def negate(self, x, prefer, avoid):
        """-X on a non-constant: blt 47 X R 00, R := -X (classify's 'neg';
        TM-388 p.69 `-X` -> minus(X, Y)).  The witness (kappa2
        kappaRDO_edit get_substring/4, ROEDIT.ESP:93-94) writes over X's
        register at X's last use (@9b `47 00 00 00`) and into a fresh
        register while X is still live (@97 `47 00 04 00`), with no copy
        first: so R is X's register when that is free after the read,
        else PREFER or the lowest free one (OURS beyond the two cells)."""
        R = self.R
        if x[0] == 'var' and x[1] not in self.y:
            r = self.to_reg(x)
            self.use(x[1])
            if R.free(r) and (prefer is None or r == prefer or not R.free(prefer)):
                out = r
            else:
                out = prefer if prefer is not None and R.free(prefer) else R.lowest(avoid)
        elif x[0] == 'var':
            r = self.to_reg(x)
            if R.holder.get(r) == ('perm', x[1]):
                out = r      # a cached copy of Y: take it over, as dest()
            else:
                out = prefer if prefer is not None and R.free(prefer) else R.lowest(avoid)
        else:
            r = out = self.to_reg(x, prefer)
        self.asm.blt(0x47, r, out, 0)
        R.set(out, ('val', 'arith'))
        return out

    def source_dest(self, x, prefer, avoid):
        """(the register X is read from, the register the result goes to):
        dest(), but an argument register that must be kept (SHALLOW_ARGS) is
        read where it is, without a copy first (held: `45 01 01 03`)."""
        R = self.R
        if x[0] == 'var' and x[1] not in self.y and x[1] in self.seen and R.where[x[1]] < R.floor:
            r = R.where[x[1]]
            self.use(x[1])
            d = prefer if prefer is not None and R.free(prefer) else R.lowest(avoid)
            R.set(d, ('val', 'arith'))
            return r, d
        r = self.dest(x, prefer, avoid)
        return r, r

    def dest(self, x, prefer, avoid):
        """A register holding X's value that may be overwritten (the
        witnessed arithmetic rows write their first operand)."""
        R = self.R
        if x[0] == 'var' and x[1] not in self.y:
            r = self.to_reg(x)
            self.use(x[1])
            if R.free(r) and (prefer is None or r == prefer or not R.free(prefer)):
                R.set(r, ('val', 'arith'))
                return r
            d = prefer if prefer is not None and R.free(prefer) else R.lowest(avoid)
            self.asm.pmi(0xa3, d, r)
            R.set(d, ('val', 'arith'))
            return d
        if x[0] == 'var':
            r = self.to_reg(x)
            if R.holder.get(r) == ('perm', x[1]):
                # the register holds a cached copy of Y: take it over
                R.set(r, ('val', 'arith'))
                return r
            d = prefer if prefer is not None and R.free(prefer) else R.lowest(avoid)
            self.asm.pmi(0xa3, d, r)
            R.set(d, ('val', 'arith'))
            return d
        r = self.to_reg(x, prefer)
        R.set(r, ('val', 'arith'))
        return r

    def build(self, v, prefer, avoid):
        """Build a list or vector in a register (write mode)."""
        k = v[0]
        R = self.R
        if k == 'list':
            items, tail = v[1], v[2]
        else:
            n = len(v[1])
            # put_vector_1..6 (b1-b6) and put_vector_n (b7 A 00 n): each
            # row KNOWN-PLAINTEXT in kl0_opcodes.tsv, the element cells
            # after it the unify cells b2's are (b5: paragraph##receiver
            # send/3, receiver.esp:680-681; b6: view_selector make_table/3,
            # p_MAIN.esp:443-444; b7: type_switch_rs_icon draw_box/5,
            # p_icon.esp:226-229, seven elements).  MENDELS, 2026-11-27:
            # until then only 2-4 were emitted
            if not 1 <= n <= 255:
                raise CompileRefusal('vector of %d elements built in a body' % n,
                                     'no witnessed put_vector_n')
        # nested structures (not the list's cdr chain) first, into temporaries
        pre = {}
        chain = []
        if k == 'list':
            t = v
            while True:
                chain.append(t[1][0])
                rest = ('list', t[1][1:], t[2]) if len(t[1]) > 1 else t[2]
                if rest[0] == 'list' and not ground(rest):
                    t = rest
                    continue
                chain.append(rest)
                break
            els = chain
        else:
            els = v[1]
        for idx, e in enumerate(els):
            if e[0] in ('list', 'vec', 'slot', 'arith') and not ground(e):
                pre[idx] = self.to_reg(e, scratch=False)
        r = prefer if prefer is not None and R.free(prefer) else R.lowest(avoid)
        if k == 'list':
            self.asm.pmi(0xaa, r)
        else:
            if len(els) <= 6:
                self.asm.pmi(0xb0 + len(els), r)
            else:
                self.asm.pmi(0xb7, r, 0, len(els))
        R.set(r, ('val', id(v)))
        a = self.asm
        for idx, e in enumerate(els):
            ek = e[0]
            if k == 'list' and idx % 2 == 1 and idx < len(els) - 1:
                pass
            if idx in pre:
                a.pmi(0x45, pre[idx])
                self.consume(e, pre[idx])
            elif ek == 'void':
                a.pmi16(0x4b, 0, 1)
            elif ek == 'var':
                name = e[1]
                if name in self.y:
                    self.ensure_env()
                    if name not in self.seen:
                        self.seen.add(name)
                        a.pmi(0x40, self.y[name])
                    else:
                        a.pmi(0x44, self.y[name])
                        self.unsafe.discard(name)
                else:
                    if name not in self.seen:
                        self.seen.add(name)
                        t = R.lowest(avoid)
                        R.set(t, ('var', name))
                        a.pmi(0x41, t)
                        self.use(name)
                    else:
                        if name not in R.where:
                            # the temporary's register was reused (two kappa2
                            # PCM classes, met once with_macro compiled)
                            raise CompileRefusal('internal', 'temporary %s lost its register' % name)
                        a.pmi(0x45, R.where[name])
                        self.use(name)
            elif ek == 'atom':
                a.atom('unify', 0, e[1])
            elif ek == 'int' and small(e[1]):
                a.pmi16(0x47, 0, e[1])
            elif ground(e):
                a.pool(0x49, 0, pool_term(e))
                self.note_refs(e)
            else:
                raise CompileRefusal('structure element', 'a %s' % ek)
            if k == 'list' and idx < len(els) - 1 and idx >= 1:
                pass
            # a list chain: after each car but the last, the cdr is a list cell
            if k == 'list' and idx < len(els) - 2:
                a.pmi(0x4a)
        return r

    # -- inline goals --------------------------------------------------------
    def inline(self, g):
        k = g.kind
        if k == 'unify':
            self.fresh_obj = getattr(g, 'fresh_obj', set())
            try:
                return self.unify(g.left, g.right)
            finally:
                self.fresh_obj = set()
        if k == 'compare':
            op, swap = COMPARE[g.op]
            x, y = (g.right, g.left) if swap else (g.left, g.right)
            fresh = getattr(g, 'fresh', set())

            def side(v):
                if v[0] == 'var' and v[1] in fresh:
                    # a never-bound variable (never_bound_identity): a new
                    # variable put as pmi a1 R R, as the held search_ch_loop
                    r = self.R.lowest()
                    self.asm.pmi(0xa1, r, r)
                    return r
                return self.to_reg(v, scratch=True)

            def done(v, r):
                if v[0] == 'var' and v[1] in fresh:
                    self.R.drop(r)
                else:
                    self.consume(v, r)
            rx = side(x)
            hx = self.R.holder.get(rx)
            # as in arith(): a variable's own register keeps its record
            # (a temporary, or a head argument not yet saved), so Y may
            # read it too (`X < X + 1`; before 2026-11-25 a KeyError or,
            # for a head argument, a TypeError at the allocate)
            if not (x[0] == 'var' and hx in (('var', x[1]), ('pvar', x[1]))):
                self.R.set(rx, ('val', 'cmp'))
            ry = side(y)
            self.R.set(rx, hx)
            self.asm.blt(int(op, 16), rx, ry, 0)
            done(x, rx)
            done(y, ry)
            return
        if k == 'slotset':
            # `W!slot := W` (celplace's window frame, 2026-12-27): one
            # variable, one register, both operands; before, a KeyError
            same = g.obj == g.value and g.obj[0] in ('var', 'pvar')
            if (g.value[0] == 'var' and g.obj[0] != 'var'
                    and g.value[1] in value_vars(g.obj, collections.Counter())):
                # `(Obj!analyzer)!parent := Obj` (cbcdss ioDevice.esp
                # car_init/1, 2026-12-27): the object is itself a slot read
                # of the value's variable, so it is read first, while the
                # variable still names its register (OURS order; before, an
                # internal KeyError, so no compiled form changes)
                orr = self.to_reg(g.obj, scratch=True)
                ho = self.R.holder.get(orr)
                self.R.set(orr, ('val', 'o'))
                vr = self.to_reg(g.value, scratch=True)
                hv = self.R.holder.get(vr)
                self.R.set(vr, ('val', 'v'))
            else:
                vr = self.to_reg(g.value, scratch=True)
                hv = self.R.holder.get(vr)
                if not same:
                    self.R.set(vr, ('val', 'v'))
                orr = vr if same else self.to_reg(g.obj, scratch=True)
                ho = self.R.holder.get(orr)
                self.R.set(orr, ('val', 'o'))
            if isinstance(g.slot, tuple):       # named by a variable
                n = self.to_reg(g.slot, scratch=True)
                hn = self.R.holder.get(n)
                self.R.set(n, ('val', 'name'))
                self.R.set(vr, hv)
                self.R.set(orr, ho)
                self.asm.blt(0x2f, orr, n, vr)
                self.R.set(n, hn)
                self.consume(g.value, vr)
                self.consume(g.obj, orr)
                self.consume(g.slot, n)
                return
            n = self.R.lowest()
            self.asm.atom('put', n, g.slot)
            self.R.set(n, ('val', 'name'))
            self.R.set(vr, hv)
            self.R.set(orr, ho)
            self.asm.blt(0x2f, orr, n, vr)
            self.R.drop(n)
            self.consume(g.value, vr)
            self.consume(g.obj, orr)
            return
        if k == 'builtin':
            return self.builtin(g)
        if k == 'level_cut':
            # LEVEL_CUTS: the Level in a register, named by byte A
            r = self.to_reg(g.value, scratch=True)
            self.consume(g.value, r)
            self.asm.pmi(LEVEL_CUTS[g.name], r)
            return
        raise CompileRefusal('goal', k)

    def builtin(self, g):
        op, roles = BUILTINS[(g.name, len(g.args))]
        args = g.args
        if g.name == '$bind_hook' and args[0][0] == 'var' and args[0][1] not in self.seen:
            # the hooked variable's first occurrence (ms_utl.esp
            # list_size/2 `bind_hook(TS,add(TS,1,S)),!, list_size(T, TS)`):
            # a new variable put first, as a call argument's (pmi a0 for a
            # permanent one, a1 for a temporary)
            name, R = args[0][1], self.R
            self.seen.add(name)
            if name in self.y:
                self.ensure_env()
                r = R.lowest(R.pending)
                self.asm.pmi(0xa0, r, self.y[name])
                self.unsafe.add(name)
                R.set(r, ('perm', name))
            else:
                r = R.lowest(R.pending)
                self.asm.pmi(0xa1, r, r)
                R.set(r, ('var', name))
        if g.name == 'set_substring':
            # T5 (BUILTINS): copy_string_elements(Dst, Pos, Len, Src, 0)
            args = list(g.args) + [('int', 0)]
            op, roles = BUILTINS[('copy_string_elements', 5)]
        if g.name == 'and_string':
            args = list(g.args) + [('int', 0)]
            op, roles = BUILTINS[('and_string_elements', 5)]
        regs = []
        keep = []
        if g.name == 'new_heap_vector':
            # witnessed only with V = N: N in a register, which becomes V
            out, n = g.args
            t = self.targets.get(out[1]) if out[0] == 'var' and out[1] not in self.seen else None
            r = self.dest(n, t, self.R.pending)
            self.asm.blt(0x19, r, r, 0)
            return self.bind_out(out, r)
        if g.name == 'new_string':
            # emitted in the form of p_tgraph.esp make_num_string/3
            # (`a7 03 00 10`, `1c 03 01 03`): the type is put in a register,
            # which becomes the string (S = T).  The held code also has
            # S != T (view_select_menu change/3, `1c 04 00 01`); which
            # form ICOT's compiler picks is not settled
            out, n, ty = g.args
            ln = self.to_reg(n, scratch=True)
            keep = self.R.holder.get(ln)
            self.R.set(ln, ('val', 'in'))
            t = self.targets.get(out[1]) if out[0] == 'var' and out[1] not in self.seen else None
            r = self.dest(ty, t if t != ln else None, self.R.pending | {ln})
            self.R.set(ln, keep)
            self.consume(n, ln)
            self.asm.blt(0x1c, r, ln, r)
            return self.bind_out(out, r)
        for v, role in zip(args, roles):
            if role == 'in':
                r = self.to_reg(v, scratch=True)
                keep.append((r, self.R.holder.get(r)))
                # a variable's register stays the variable's (its uses not
                # yet consumed keep it live), so a later input that reads
                # the same variable (`substring(S, H, T - H, P)`) finds it
                # (nor a permanent one's still to be saved, 'pvar': Kappa-II,
                # 2026-12-26, whose later input makes the environment and
                # saves it from there; espc crashed before)
                if not (v[0] == 'var' and self.R.holder.get(r) in (('var', v[1]), ('pvar', v[1]))):
                    self.R.set(r, ('val', 'in'))
                regs.append(r)
            else:
                regs.append(None)
        for (r, h), v in zip(keep, [a for a, ro in zip(args, roles) if ro == 'in']):
            self.R.set(r, h)
        for v, r, role in zip(args, regs, roles):
            if role == 'in':
                self.consume(v, r)
        outs = [i for i, ro in enumerate(roles) if ro == 'out']
        held_outs = []
        for i in outs:
            v = args[i]
            regs[i] = self.out_reg(v)
            # two outputs (string/3) take distinct registers
            held_outs.append((regs[i], self.R.holder.get(regs[i])))
            self.R.set(regs[i], ('val', 'out'))
        for r, h in held_outs:
            self.R.set(r, h)
        ops = regs + [0] * (3 - len(regs))
        self.asm.blt(int(op, 16), *ops[:3])
        if len(regs) > 3:
            ext = regs[3:] + [0] * (7 - len(regs))
            self.asm.items.append(('cell', 0x00, 0, ext[0] << 24 | ext[1] << 16 | ext[2] << 8 | ext[3]))
        for i in outs:
            self.bind_out(args[i], regs[i], emitted=True)

    def out_reg(self, v):
        R = self.R
        if v[0] == 'var' and v[1] not in self.y and v[1] not in self.seen:
            t = self.targets.get(v[1])
            if t is not None and R.free(t):
                # (bind_out records the fresh variable in T, replacing
                # whatever cache entry T had)
                return t
        return R.lowest(R.pending)

    def bind_out(self, v, r, emitted=True):
        """Register R holds a fresh result; unify it with V."""
        R = self.R
        if v[0] == 'void':
            R.drop(r)
            return
        if v[0] == 'var':
            name = v[1]
            if name in self.y:
                self.ensure_env()
                if name not in self.seen:
                    self.seen.add(name)
                    self.asm.pmi(0x24, r, self.y[name])
                    R.set(r, ('perm', name))
                else:
                    self.asm.pmi(0x22, r, self.y[name])
                    self.settled(name)
                    R.drop(r)
                return
            if name not in self.seen:
                self.seen.add(name)
                R.set(r, ('var', name))
                self.use(name)
                return
            self.asm.pmi(0x23, r, R.where[name])
            self.use(name)
            R.drop(r)
            return
        later = []
        self.get_value(r, v, later)
        while later:
            r2, v2 = later.pop(0)
            self.get_value(r2, v2, later)

    def unify(self, x, y):
        def fresh(v):
            return v[0] == 'var' and v[1] not in self.seen
        if fresh(y) and not fresh(x):
            x, y = y, x
        if x[0] == 'void' or y[0] == 'void':
            return
        if fresh(x):
            name = x[1]
            if y[0] == 'var':
                # aliasing: X is Y from now on
                if name in self.y or y[1] in self.y:
                    y_fresh = fresh(y)
                    if y_fresh:
                        r = self.R.lowest(self.R.pending)
                        self.asm.pmi(0xa1, r, r)
                        self.R.set(r, ('val', 'fresh'))
                        self.bind_out(y, r)
                    r = self.to_reg(y)
                    if not y_fresh:
                        # (2026-12-03, T5) bind_out counted a fresh Y's
                        # one occurrence already (see the temporary case
                        # below)
                        self.consume(y, r)
                    if name in self.y:
                        self.ensure_env()
                        self.seen.add(name)
                        self.asm.pmi(0x24, r, self.y[name])
                        if self.R.free(r):
                            self.R.set(r, ('perm', name))
                    else:
                        self.seen.add(name)
                        if y[1] in self.pending_perm and self.R.where.get(y[1]) == r:
                            # R still holds a head argument waiting to be
                            # saved at the allocate: X gets a copy
                            r2 = self.R.lowest(self.R.pending)
                            self.asm.pmi(0xa3, r2, r)
                            r = r2
                        self.R.set(r, ('var', name))
                        self.use(name)
                    return
                if fresh(y):
                    r = self.R.lowest(self.R.pending)
                    self.asm.pmi(0xa1, r, r)
                    self.seen.add(y[1])
                    self.R.set(r, ('var', y[1]))
                    self.use(y[1])
                else:
                    # (2026-12-03, T5) only here: Y fresh had its one
                    # occurrence counted just above, and counting it again
                    # freed its register for X while Y had a use left
                    # (`L = T1, k(T1, T2), ...`, paragraph p_imag go5/1:
                    # KeyError at T1's next use)
                    self.use(y[1])
                r = self.R.where[y[1]]
                self.seen.add(name)
                if not self.R.live(r):
                    self.R.set(r, ('var', name))
                    self.use(name)
                else:
                    r2 = self.R.lowest(self.R.pending)
                    self.asm.pmi(0xa3, r2, r)
                    self.R.set(r2, ('var', name))
                    self.use(name)
                return
            prefer = self.targets.get(name) if name not in self.y else None
            r = self.to_reg(y, prefer=prefer)
            return self.bind_out(x, r)
        # X bound
        if y[0] == 'var' and not fresh(y):
            rx = self.to_reg(x, scratch=True)
            if y[1] in self.y:
                self.ensure_env()
                self.asm.pmi(0x22, rx, self.y[y[1]])
                self.settled(y[1])
            else:
                self.asm.pmi(0x23, rx, self.R.where[y[1]])
                self.use(y[1])
            self.consume(x, rx)
            return
        if y[0] in ('slot', 'arith'):
            r = self.to_reg(y, scratch=True)
            if x[0] == 'var' and x[1] in self.y and x[1] not in self.pending_perm:
                self.ensure_env()
                self.asm.pmi(0x22, r, self.y[x[1]])
                self.settled(x[1])
                self.R.drop(r)
                return
            hy = self.R.holder.get(r)
            self.R.set(r, ('val', 'y'))
            rx = self.to_reg(x, scratch=True)
            self.R.set(r, hy)
            self.asm.pmi(0x23, r, rx)
            self.consume(x, rx)
            self.R.drop(r)
            return
        if x[0] == 'var':
            # a slot read inside the structure (MENDELS setting.esp
            # max_other/3 :273 `MaxOther = (Class!max_other_x_normal,
            # Class!max_other_y_normal)`, 2026-11-30): each slot read
            # first, left to right, into a register the structure's
            # unify_value (pmi 45) then reads, as a structure put with a
            # slot element reads its pre-evaluated register (put_value
            # above).  KNOWN-PLAINTEXT: with it two kappa2 predicates
            # compile to their held cells exactly (kappa##pb_manager
            # create_all_window/1, kappa##kappaBCM_read_object
            # get_access_type/2; test_espc test_kappa2); the meaning, the
            # slot's value, is the ESP manual's (`!` the slot access,
            # program-e.tex)
            y = self.hoist_slots(y)
            rx = self.to_reg(x, scratch=True)
            self.consume(x, rx)
            later = []
            self.get_value(rx, y, later)
            while later:
                r2, v2 = later.pop(0)
                self.get_value(r2, v2, later)
            return
        # neither side a variable: an expression is evaluated, and the
        # other side read against it
        if x[0] in ('slot', 'arith') and y[0] not in ('slot', 'arith'):
            x, y = y, x
        r = self.to_reg(y, scratch=True)
        if x[0] in ('slot', 'arith'):
            hy = self.R.holder.get(r)
            self.R.set(r, ('val', 'y'))
            rx = self.to_reg(x, scratch=True)
            self.R.set(r, hy)
            self.asm.pmi(0x23, rx, r)
            self.consume(x, rx)
            self.consume(y, r)
            return
        later = []
        self.get_value(r, x, later)
        while later:
            r2, v2 = later.pop(0)
            self.get_value(r2, v2, later)

    # -- calls ----------------------------------------------------------------
    def call(self, g, last):
        a = self.asm
        args = g.args
        n = len(args)
        R = self.R
        if self.need_env:
            self.ensure_env()
        # 1. expressions and structures that are arguments, left to right
        placed = self.placed = {}
        for i, v in enumerate(args):
            if v[0] in ('slot', 'arith', 'list', 'vec') and not ground(v):
                r = self.to_reg(v, prefer=i)
                placed[i] = r
        # 2. the arguments, highest register first
        for i in reversed(range(n)):
            v = args[i]
            R.pending.discard(i)
            if i in placed:
                src = placed[i]
                if src != i:
                    self.clear_way(i, n, src)
                    a.pmi(0xa3, i, src)
                R.drop(src)
                R.set(i, ('val', 'arg'))
                continue
            k = v[0]
            if k == 'var':
                name = v[1]
                if name in self.y:
                    cached = R.where.get(name)
                    if cached == i and name in self.seen and R.holder.get(i) == ('perm', name):
                        self.loaded(name)
                        R.set(i, ('val', 'arg'))
                        continue
                    self.clear_way(i, n)
                    self.ensure_env()
                    if name not in self.seen:
                        self.seen.add(name)
                        a.pmi(0xa0, i, self.y[name])
                        self.unsafe.add(name)
                    else:
                        if cached is not None and cached != i and R.holder.get(cached) == ('perm', name):
                            a.pmi(0xa3, i, cached)
                        else:
                            a.pmi(self.local_op(name, last, g.kind == 'send' and i == n - 1), i, self.y[name])
                        self.loaded(name)
                    R.set(i, ('val', 'arg'))
                    continue
                if name not in self.seen:
                    self.seen.add(name)
                    self.clear_way(i, n)
                    a.pmi(0xa1, i, i)
                    self.use(name)
                    # a new variable with no use left (a singleton) still
                    # holds its argument until the call, as the `seen`
                    # case below keeps it.  Before (txtstrct, 2026-12-08:
                    # make_wmdat.esp node_topic_print/3
                    # `exist_topic(Topic_list,Node_name,Topic_flag,
                    # Topic_part)`) its register counted as free, and
                    # clear_way parked argument 1's value (A2) in A3 over
                    # it: the call got Node_name as its 4th argument and
                    # no Topic_flag
                    R.set(i, ('var', name) if R.remaining[name] > 0 else ('val', 'arg'))
                    continue
                src = R.where[name]
                if src != i:
                    self.clear_way(i, n, src)
                    src = R.where[name]
                    a.pmi(0xa3, i, src)
                    # SRC an argument register placed already (a variable
                    # given twice, `l(N,T,I,List,List,LL)`): it holds that
                    # argument now, not a copy of the variable that dies
                    # with its last use.  Before (found 2026-12-02 by
                    # kl1graph parser.esp link/6, whose 5th argument came
                    # out as the 2nd) clear_way took it as free and parked
                    # another argument there
                    if i < src < n:
                        R.set(src, ('val', 'arg'))
                self.use(name)
                R.set(i, ('var', name) if R.remaining[name] > 0 else ('val', 'arg'))
                continue
            if k == 'void':
                self.clear_way(i, n)
                a.pmi(0xa1, i, i)
                R.set(i, ('val', 'arg'))
                continue
            self.clear_way(i, n)
            if g.kind == 'send' and i == n - 1 and k == 'class':
                # a class constant as the receiver: put, then class_object
                # (paragraph##profiler_ux_patch get_parameter/2, time_graph_window display_pos/1)
                a.pool(0xa9, i, pool_term(v))
                self.cc.ref(v[1])
                a.blt(0x25, i, i, 0)
            else:
                self.to_reg(v, prefer=i)
                if R.where.get(('x',)) is None:
                    pass
            R.set(i, ('val', 'arg'))
        self.placed = {}
        # 3. the call
        if g.kind == 'send':
            if last:
                if self.env:
                    a.pmi(0x75, n - 1, n)
                else:
                    a.pmi(0x74, n - 1, n)
            else:
                self.ensure_env()
                a.pmi(0x73, n - 1, n)
            if getattr(g, 'named', None):
                a.named_selector(g.name, n, g.named)      # decision F6-7 (above)
            else:
                a.selector(g.name, n)
        elif getattr(g, 'pcall', None):
            op, exe = g.pcall
            if last and not self.env:
                a.pmi(exe, 0, n)
            else:
                self.ensure_env()
                a.pmi(op, 0, n)
                if last:
                    self.finish_proceed()
        else:
            key = (g.name, n)
            if last:
                if self.env:
                    a.local(0x62, 8 + self.envsize, key)
                else:
                    a.local(0x61, 0, key)
            else:
                self.ensure_env()
                a.local(0x60, 0, key)

    def clear_way(self, i, n, keep=None):
        """Before writing register I: move a live value out of the way."""
        R = self.R
        if R.live(i) and i != keep:
            h = R.holder[i]
            avoid = set(R.pending) | {i}
            r = R.lowest(avoid)
            self.asm.pmi(0xa3, r, i)
            R.set(r, h)
            R.holder[i] = None
            # an argument already placed in I (step 1 of call) now lives in
            # R: without this, `fill(I+1, N, V)` put N for I+1 (found
            # 2026-11-24 by the hash_index stand-in's fill/3)
            placed = getattr(self, 'placed', {})
            for k in placed:
                if placed[k] == i:
                    placed[k] = r
            return r
        if R.holder.get(i) and R.holder[i][0] == 'perm':
            R.drop(i)
        return None


# --------------------------------------------------------------------------
# a class

SECTION_KIND = {('class', 'primary'): 0x25, ('class', 'before'): 0x26, ('class', 'after'): 0x27,
                ('instance', 'primary'): 0x35, ('instance', 'before'): 0x36,
                ('instance', 'after'): 0x37, ('class', 'slot_init'): 0x22,
                ('instance', 'slot_init'): 0x32, ('local', 'local'): 0x11, ('local', 'or'): 0x12}


DYNAMIC_SOURCE = '$source'


def dynamic_stub(arity):
    """The held compiler's dynamic predicate (DYNAMIC in
    ClassCompiler.compile): try_me_else to the trust_me, jump_external,
    trust_me, fail.  The fd's table offset is 0 here (OURS: espc's
    templates have no such table; kl0 does not read it)."""
    asm = Asm()
    asm._check('pmi', 0xc4)
    asm.items.append(('cell', 0x20, 0, 0xc4 << 24 | arity << 16 | 0xffff))
    asm.pmi(0xfd)
    asm.pmi(0xc0)
    asm.pmi(0xfe)
    return asm


class ClassCompiler:
    def __init__(self, unit, cdef):
        self.unit, self.cdef = unit, cdef
        self.cid = '%s##%s' % (unit.package, cdef['name'])
        self.preds = collections.OrderedDict()    # (name, arity, kind) -> PredDef
        self.nor = 0
        self.or_names = {}
        self.or_path = {}
        self.or_count = collections.Counter()
        self.peeled = set()                        # parents of an inlined `->` (number_ors)
        self.hook_parent = None                    # bind_hook: the clause's name/arity
        self.hook_count = collections.Counter()
        self.refs = []
        self.refusals = []                         # (pred key or None, construct, detail)
        self.locals_ = set()

    def ref(self, cid):
        if cid not in self.refs and cid != self.cid:
            self.refs.append(cid)

    # -- goals from body terms ---------------------------------------------
    def goals(self, body, outside):
        """Goals of BODY.  OUTSIDE: the variables of the enclosing head (a
        disjunction's shared variables are those also found in OUTSIDE or
        in another goal of the same conjunction)."""
        out = []
        ts = [g for t in flat(body) for g in flat(unquoted_goal(t))]
        tv = [vars_of(t) for t in ts]
        for i, t in enumerate(ts):
            others = list(outside)
            for j in range(len(ts)):
                if j != i:
                    others += [v for v in tv[j] if v not in others]
            out.extend(self.goal(t, others, body))
        return out

    def goal(self, t, outside, body):
        u = self.unit
        k = t[0]
        if k in ('atom', 'qatom'):
            n = t[1]
            if n == '!':
                return [Goal('cut', vars={})]
            if n == 'true':
                return [Goal('true', vars={})]
            if n == 'fail':
                return [Goal('fail', vars={})]
            if n == 'cut_and_fail' and (n, 0) not in self.locals_:
                # cut_and_fail/0 is `!, fail`: the KL0 instruction
                # cut_and_fail (TM-0444 PDF p14, folio 13, PRINTED by
                # mnemonic), held as d6 (cut_env_fail) after a call:
                # kappa##kappaMDM_user_group_table $or$6/5 @223, source
                # kappa2 KP_MDMUGT.ESP:128-133 `Cardinality == 0,!,
                # :set_status(...), cut_and_fail` (KNOWN-PLAINTEXT, the
                # same cell expand_not's `!, fail` is held as).  Its cut
                # is `!`'s: inside a disjunction the $or$ clause's, as espc
                # compiles `!` there (relative_cut_and_fail(1) is the one
                # that reaches the level above); INFERENCE.  espc
                # emits its own `!, fail` forms (d5, or a cut then fail):
                # OURS.  txtstrct (2026-12-08) has 31
                return [Goal('cut', vars={}), Goal('fail', vars={})]
            if (n, 0) in BUILTINS and (n, 0) not in self.locals_:
                # a zero-argument built-in as a bare atom goal (F6 sixteenth,
                # 2026-12-26): KNOWN-PLAINTEXT, kappa2 TERMCODE.ESP:181-193
                # `..., inhibit_interrupt, value(...), ..., allow_interrupt,
                # ...` held as bare 9a / 9b cells (kappa##term_code
                # str8_to_str16/1 @106 @10a @114 @118).  Before, espc
                # refused the goal as an unknown local predicate.
                return [Goal('builtin', name=n, args=[], vars={})]
            return [self.local_call(n, [])]
        if k == 'var':
            raise CompileRefusal('call/1', 'a variable as a goal')
        if k != 'cmp':
            raise CompileRefusal('goal', 'a %s as a goal' % k)
        f, args = t[1], t[2]
        if f == ';' and len(args) == 2:
            return [self.disjunction(t, outside, body)]
        if f == '$repeat' and len(args) == 1:
            return [self.disjunction(t, outside, body, repeat=True)]
        if f in ('->',):
            raise CompileRefusal('if-then-else ->', 'not modelled')
        if f in ('not', '\\+') and len(args) == 1:
            raise CompileRefusal('not/1', 'negation as failure: its compiled form is not witnessed here')
        if f == ':' and len(args) == 1:
            m = args[0]
            if m[0] == 'cmp' and m[1] == ':' and len(m[2]) == 2 and m[2][1][0] == 'cmp' and m[2][1][2] \
                    and espscan.name_of(m[2][0]):
                # `:Class:m(Obj, ...)` (HELIC-II, IFS No.54, 2026-12-27:
                # LEGAL/ESP/scawin.esp:202 `:as_input_buffer:read(Window,
                # Code)`, whose own class has a read/2): the instance method
                # of the named class.  Compiled as `Class:m(...)` below is,
                # a send that names the class (OURS encoding); it was a
                # send of `:`/2 to the atom before
                nm, m = espscan.name_of(m[2][0]), m[2][1]
                vals = [classify(x, u) for x in m[2]]
                named = u.qualify(nm[0], nm[1])
                self.ref(named)
                return [Goal('send', name=m[1], args=vals[1:] + vals[:1], vars=self.vcount(vals), named=named)]
            if m[0] == 'cmp':
                vals = [classify(x, u) for x in m[2]]
                # the receiver is the first source argument and the last register
                regs = vals[1:] + vals[:1]
                return [Goal('send', name=m[1], args=regs, vars=self.vcount(vals))]
            if m[0] == 'cmp' and m[1] == ':':
                raise CompileRefusal(':Class:m()', 'instance method of a named class')
            raise CompileRefusal('method call', 'malformed :%r' % (m[:2],))
        if f == ':' and len(args) == 2:
            # `C:m(#C, ...)` (CHAL, IFS No.15, 2026-12-08: its translator
            # writes every constraint as `bool:=(#bool, X, Y, In, Out, W)`
            # and soft/2 as `chal:soft(#chal, ...)`, atom_method/5).
            # PRINTED (ESPtex program-e.tex:1489-1504, "Class method call
            # with class name specified"; :7233): the class method of the
            # named class is called, the first argument the class object,
            # the named class a parent of (or the class of) that object.
            # When the first argument is `#C` itself, that is the method
            # a plain `:m(#C, ...)` calls, so it is compiled as that send
            # (INFERENCE: no held cell of the named form is witnessed).
            # Any other receiver still refuses.
            # Any other receiver (decision F6-7, owner 2026-12-11, "do
            # recommended"; CAL in ESP ccmenu.esp:37 `standard_popup_menu:
            # create(Class, [items_list(Items)], Menu)`, Class the class
            # object of context_control_menu, which has standard_popup_menu
            # as a nature): a send that names the class.  The selector cell
            # is tagged 02, not 01, and a third cell (tag 01, low byte 0)
            # names the class; kl0 runs that class's combined class method
            # with the receiver as given (kl0.Machine.send).  OURS encoding:
            # no held cell of the named form is witnessed
            c, m = args
            nm = espscan.name_of(c)
            if nm and m[0] == 'cmp' and m[2]:
                rv = classify(m[2][0], u)
                vals = [classify(x, u) for x in m[2]]
                regs = vals[1:] + vals[:1]
                if rv[0] == 'class' and rv[1] == u.qualify(nm[0], nm[1]):
                    return [Goal('send', name=m[1], args=regs, vars=self.vcount(vals))]
                named = u.qualify(nm[0], nm[1])
                self.ref(named)
                return [Goal('send', name=m[1], args=regs, vars=self.vcount(vals), named=named)]
            raise CompileRefusal('Class:m()', 'class method of a named class')
        # unify(X, Y) (CHAL, 2026-12-08: long.esp divn/6): PRINTED as the
        # predicate `X = Y` and `X is Y` generate (program-e.tex:7149,
        # "Unification": unify(X,Y)), so compiled as `=` (INFERENCE: no
        # held cell of a call by name); a local unify/2 is a call
        if (f in ('=', 'is') or f == 'unify' and ('unify', 2) not in self.locals_) and len(args) == 2:
            l, r = classify(args[0], u), classify(args[1], u)
            fresh = never_bound_slot_object(t, outside) if f == '=' else set()
            vs = self.vcount([l, r])
            for n in fresh:
                del vs[n]
            return [Goal('unify', left=l, right=r, fresh_obj=fresh, vars=vs)]
        if f in COMPARE and len(args) == 2:
            l, r = classify(args[0], u), classify(args[1], u)
            fresh = never_bound_identity(t, outside) if f in NEVER_BOUND_OPS else set()
            return [Goal('compare', op=f, left=l, right=r, fresh=fresh,
                         vars=self.vcount([v for v in (l, r) if not (v[0] == 'var' and v[1] in fresh)]))]
        if (f, len(args)) in ARITH_BUILTINS:
            x, y = classify(args[0], u), classify(args[1], u)
            r = ('arith', ARITH_BUILTINS[(f, len(args))], x, ('int', 1))
            return [Goal('unify', left=y, right=r, vars=self.vcount([y, r]))]
        if (f, len(args)) in ARITH3_BUILTINS and (f, len(args)) not in self.locals_:
            x, y, z = (classify(a, u) for a in args)
            r = ('arith', ARITH3_BUILTINS[(f, len(args))], x, y)
            return [Goal('unify', left=z, right=r, vars=self.vcount([z, r]))]
        if (f, len(args)) in COMPARE_BUILTINS and not ((f, len(args)) in LOCAL_FIRST
                                                      and (f, len(args)) in self.locals_):
            l, r = classify(args[0], u), classify(args[1], u)
            op = COMPARE_BUILTINS[(f, len(args))]
            fresh = never_bound_identity(t, outside) if op in NEVER_BOUND_OPS else set()
            return [Goal('compare', op=op, left=l, right=r, fresh=fresh,
                         vars=self.vcount([v for v in (l, r) if not (v[0] == 'var' and v[1] in fresh)]))]
        if f == 'code' and len(args) == 3 and ('code', 3) not in self.locals_:
            # code(X, Y, Z) (CIL, 2026-12-18: es_ins.esp is_type/3 `code(Obj,
            # _,_)`, the inspector's type test).  HELD SOURCE, PRINTED
            # there: cil src/cil_kl0.esp:67, in its list of what "The
            # followings are converted by esp compiler", `code(X,Y,Z) ->
            # unify(Y,0),code(X,Z)`; so Y = 0, then code/2, blt 07 (the
            # held mnemonic table's 107 CODE?, kl0_opcodes.tsv row 07,
            # INFERENCE: no held cell)
            y = classify(args[1], u)
            g = self.goal(['cmp', 'code', [args[0], args[2]]] + list(t[3:]), outside, body)
            return [Goal('unify', left=y, right=('int', 0), vars=self.vcount([y]))] + g
        if f == 'bind_hook' and len(args) == 2 and ('bind_hook', 2) not in self.locals_:
            return [self.bind_hook(t, outside)]
        if f == 'on_backtrack' and len(args) == 2 and ('on_backtrack', 2) not in self.locals_:
            return [self.on_backtrack(t, outside)]
        if f == 'relative_cut_and_fail' and len(args) == 1:
            n = num_value(args[0])
            if n is None and args[0][0] in ('var', 'cmp'):
                # sme (IFS No.32) sme_browse.esp:238 `level(Level),
                # relative_cut_and_fail(Level-Gp)` too
                v = classify(args[0], u)
                return [Goal('relative_cut_and_fail', value=v, vars=self.vcount([v]))]
            if not isinstance(n, int) or not 1 <= n < 0x8000:
                raise CompileRefusal('relative_cut_and_fail/1', 'a Level that is not a positive integer')
            return [Goal('relative_cut_and_fail', level=n, vars={})]
        if f in LEVEL_CUTS and len(args) == 1 and (f, 1) not in self.locals_:
            v = classify(args[0], u)
            return [Goal('level_cut', name=f, value=v, vars=self.vcount([v]))]
        # the comparisons are binary: a goal of another arity with such a
        # name is a call (kl1graph exec.esp:341 `'=:='(X,Y,Res)`, its own
        # local '=:='/3, 2026-12-03)
        # a local of the class with that name and arity is a call to it
        # (CHAL, IFS No.15, 2026-12-08: control.esp and translate.esp each
        # define their own local '=..'/2 and call it as `'=..'(T, L)`; the
        # ESP manual's macro tables, program-e.tex:7140-7200, have no
        # `=..`.  INFERENCE, as a local shadows a built-in below)
        if f in UNWITNESSED_GOALS and len(args) == 2 and (f, 2) not in self.locals_:
            raise CompileRefusal('comparison %s' % f, 'no witness of what it compiles to')
        if f == ':=' and len(args) == 2:
            lhs = args[0]
            if lhs[0] == 'cmp' and lhs[1] == '!' and len(lhs[2]) == 2:
                obj = classify(lhs[2][0], u)
                nm = atom_name(lhs[2][1])
                if nm is None and kind(lhs[2][1]) == 'var' and lhs[2][1][1] != '_':
                    # a slot named by a variable (the doit step, 2026-12-02:
                    # reduce.esp:405-407 set_var/2 `Class!Var := Val`):
                    # INFERENCE, as classify's `!` (blt 2f's name register)
                    nm = classify(lhs[2][1], u)
                    val = classify(args[1], u)
                    return [Goal('slotset', obj=obj, slot=nm, value=val,
                                 vars=self.vcount([obj, val, nm]))]
                if nm is None:
                    raise CompileRefusal('dynamic slot name', 'Obj!X := V with X not an atom')
                owner = getattr(u, 'components', {}).get(nm)
                if owner is not None:
                    nm = '%s$%s' % (owner, nm)     # a component (classify's `!`)
                val = classify(args[1], u)
                return [Goal('slotset', obj=obj, slot=nm, value=val, vars=self.vcount([obj, val]))]
            raise CompileRefusal(':=', 'not a slot assignment')
        vals = [classify(x, u) for x in args]
        # a local predicate of the class shadows a built-in of its name
        # and arity (the Librarian step, 2026-12-02: as_menu.esp's local
        # list/1, which succeeds on [], against blt 0c list/1).  LABEL:
        # INFERENCE (a local is the class's own definition)
        if pmi_call(f, len(args)) and (f, len(args)) not in self.locals_:
            # census built-ins (PMI_CALLS): a call by a pmi instruction
            return [Goal('call', name=f, args=vals, vars=self.vcount(vals), pcall=pmi_call(f, len(args)))]
        if (f, len(args)) in BUILTINS and (f, len(args)) not in self.locals_:
            # KNOV (2026-12-09): a slot as an output argument (vinf.esp:69
            # `first(One,Obj!ass_rule)`): the slot's value read into a new
            # variable before the goal, which the output is then unified
            # with.  INFERENCE: TM-388 p.66, the slot macro's generator goes
            # before the goal in a body; before, espc refused it ('head
            # term', a slot got against the result register)
            pre = []
            roles = BUILTINS[(f, len(args))][1]
            for i, (v, ro) in enumerate(zip(vals, roles)):
                # (an arithmetic macro there the same: Kappa-II, 2026-12-26,
                # sheet_obj.esp:2420 `vector_element(Path,1,Record_number + 1)`)
                if ro == 'out' and v[0] in ('slot', 'arith'):
                    nv = ('var', '$slot%d_%d' % (id(t) % 100000, i))
                    pre.append(Goal('unify', left=nv, right=v, vars=self.vcount([nv, v])))
                    vals[i] = nv
            return pre + [Goal('builtin', name=f, args=vals, vars=self.vcount(vals))]
        return [self.local_call(f, vals)]

    def local_call(self, name, vals):
        if (name, len(vals)) not in self.locals_:
            if not vals and (name, 0) in BUILTINS:
                # inhibit_interrupt, allow_interrupt (Kappa-II, 2026-12-26)
                return Goal('builtin', name=name, args=[], vars=self.vcount([]))
            raise CompileRefusal('built-in %s/%d' % (name, len(vals)),
                                 'not a local predicate of the class, and no witnessed opcode')
        return Goal('call', name=name, args=vals, vars=self.vcount(vals))

    def vcount(self, vals):
        c = collections.Counter()
        for v in vals:
            value_vars(v, c)
        return c

    def number_ors(self, t, parent, last=True):
        """Number the body's disjunctions in source order, outer first
        (MEASURED: has_icon_window :read/2's outer disjunction is $or$0/2,
        the inner one $or$1/4), before anything can be refused, so a
        refused clause does not shift the numbers of the later ones.
        LAST: T is the last goal of its clause.  A disjunction that the
        held compiler inlines into its caller (peels_into_caller) puts its
        parent in .peeled, for check()."""
        if t[0] == 'cmp' and t[1] == ';' and len(t[2]) == 2:
            name = '$or$%d' % self.nor
            self.or_names[id(t)] = name
            self.nor += 1
            # where it is called from, for comparison with held code whose
            # numbering is not the source's (see canonical())
            self.or_count[parent] += 1
            path = self.or_path[name] = '%s#%d' % (parent, self.or_count[parent])
            if last and peels_into_caller(t):
                self.peeled.add(parent)
            for alt in alternatives(t):
                self.number_ors(alt, path)
        elif t[0] == 'cmp' and t[1] == '$repeat' and len(t[2]) == 1:
            # a repeat's $or$ (split_repeat), numbered with the others
            name = '$or$%d' % self.nor
            self.or_names[id(t)] = name
            self.nor += 1
            self.or_count[parent] += 1
            path = self.or_path[name] = '%s#%d' % (parent, self.or_count[parent])
            self.number_ors(t[2][0], path, last)
        elif t[0] == 'cmp' and t[1] in (',', '->') and len(t[2]) == 2:
            self.number_ors(t[2][0], parent, False)
            self.number_ors(t[2][1], parent, last)

    def disjunction(self, t, outside, body, repeat=False):
        """(A ; B ; ...) -> a call of a new local $or$N (kind 0x12) whose
        arguments are the variables shared with the rest of the clause.
        REPEAT: T is split_repeat's '$repeat'(Rest), a $or$ of one clause
        begun by the repeat."""
        alts = [t[2][0]] if repeat else alternatives(t)
        inner = vars_of(t)
        shared = [v for v in outside if v in inner]
        name = self.or_names[id(t)]
        pred = PredDef(name, len(shared), 0x12)
        pred.repeat = repeat
        self.locals_.add((name, len(shared)))
        self.preds[pred.key] = pred
        head = [('var', v) for v in shared]
        # `C -> T` as the last alternative: when C fails the disjunction
        # succeeds, as if `; true` followed (MEASURED, psi/readme/espc.md
        # "If-then-else")
        if alts[-1][0] == 'cmp' and alts[-1][1] == '->' and len(alts[-1][2]) == 2:
            alts = alts + [['atom', 'true']]
        for alt in alts:
            pred.clauses.append(Clause(head, self.goals(if_then(alt), list(shared)), alt))
        vals = [('var', v) for v in shared]
        return Goal('call', name=name, args=vals, vars=self.vcount(vals))

    def bind_hook(self, t, outside):
        """bind_hook(V, Goal) (PRINTED, ESPtex program-e.tex:1865-1890:
        "Goal string is invoked when the variable is assigned a value ...
        If the variable has a value, the goal string is invoked
        immediately"; "The goal string is a code") -> blt 8a with V, a code
        reference to a new local predicate whose one clause is Goal, and
        the vector of Goal's variables shared with the clause.

        KNOWN-PLAINTEXT, the one held site (utter sancho5.esp
        `bind_hook(Hook, :sancho_utter(#sancho, [...]))`, sancho2##sancho5
        sancho_connective/2 @118-11b): `a2 01 00` (V in A1), `a9 00 fe fd`
        (A0 the pool cell `0c00 0546`, a code reference to @546), `b0 02`
        (A2 `{}`: that goal shares no variable), `8a 01 00 02`; @546 is
        `<local or $sancho_connective/2$0/1>`, arity 1, beginning `30 00`
        (get_vector_0 of A0).  So the goal is a local predicate named
        `$Parent/N$K`, of kind 0x12, whose one argument is the vector.
        INFERENCE: with shared variables the vector holds them, in the
        order of first occurrence in Goal (the held site has none).  OURS:
        the predicate ends as any other (proceed); the held one ends with
        `6f 08` and blt 8c (endBHKH, no row), and kl0 resumes the
        interrupted code from the hook's continuation instead."""
        v, g = t[2]
        in_v = vars_of(v)
        shared = [x for x in vars_of(g) if x in outside or x in in_v]
        parent = self.hook_parent or '?'
        name = '$%s$%d' % (parent, self.hook_count[parent])
        self.hook_count[parent] += 1
        pred = PredDef(name, 1, 0x12)
        self.locals_.add((name, 1))
        self.preds[pred.key] = pred
        head = [('vec', [('var', x) for x in shared])]
        try:
            pred.clauses.append(Clause(head, self.goals(g, list(shared)), g))
        except CompileRefusal as e:
            pred.refusal = e
            raise
        vals = [classify(v, self.unit), ('codepred', (name, 1)), ('vec', [('var', x) for x in shared])]
        return Goal('builtin', name='$bind_hook', args=vals, vars=self.vcount(vals))

    def on_backtrack(self, t, outside):
        """on_backtrack(Goal, ID) -> blt 89 with a code reference to a new
        local predicate whose one clause is Goal, the vector of Goal's
        variables shared with the clause, and ID.  The goal is compiled as
        bind_hook's (bind_hook above; the same KNOWN-PLAINTEXT form at
        kappaLUU_as_kappa_interface @2a1-2a5: `a9 00 fd 74` the code
        reference in A0, `b2 01` the vector in A1, `89 00 01 00`).  PRINTED
        for PSI-II, TM-354 p.1: the goals run when backtracking passes this
        point, and a cut does not remove it; ID names it for
        reset_on_backtrack/1.  OURS: the local predicate's name, as
        bind_hook's."""
        g, idv = t[2]
        shared = [x for x in vars_of(g) if x in outside]
        parent = self.hook_parent or '?'
        name = '$%s$%d' % (parent, self.hook_count[parent])
        self.hook_count[parent] += 1
        pred = PredDef(name, 1, 0x12)
        self.locals_.add((name, 1))
        self.preds[pred.key] = pred
        head = [('vec', [('var', x) for x in shared])]
        try:
            pred.clauses.append(Clause(head, self.goals(g, list(shared)), g))
        except CompileRefusal as e:
            pred.refusal = e
            raise
        vals = [('codepred', (name, 1)), ('vec', [('var', x) for x in shared]), classify(idv, self.unit)]
        return Goal('builtin', name='$on_backtrack', args=vals, vars=self.vcount(vals))

    # -- clauses -------------------------------------------------------------
    def add_clause(self, section, role, name, head_terms, body, receiver_last):
        if section == 'local':
            kind = 0x11
        else:
            kind = SECTION_KIND[(section, role)]
        key = (name, len(head_terms), kind)
        pred = self.preds.get(key)
        if pred is None:
            pred = self.preds[key] = PredDef(name, len(head_terms), kind)
        if pred.refusal:
            return
        try:
            vals = [classify(x, self.unit) for x in head_terms]
            if receiver_last:
                vals = vals[1:] + vals[:1]
            # an expression in a head (`:count(Obj,Obj!count)`) is a fresh
            # variable unified with it after the body: the standard macros'
            # generator goes after the last body goal in a head (TM-388
            # p.66); held list_index_buffer count/2 is `dc 02, put_atom,
            # 27 01 02 01, 23 01 00, f0`
            extra = []

            def lift(v):
                if v[0] in ('slot', 'arith'):
                    nv = ('var', '$head%d' % len(extra))
                    extra.append(Goal('unify', left=nv, right=v, vars=self.vcount([nv, v])))
                    return nv
                if v[0] == 'list':
                    return ('list', [lift(x) for x in v[1]], lift(v[2]))
                if v[0] == 'vec':
                    return ('vec', [lift(x) for x in v[1]])
                return v
            unlifted = vals
            vals = [lift(v) for v in vals]
            if body is not None:
                body = split_repeat(expand_not(split_never_bound(head_terms, body)))
                self.number_ors(body, '%s/%d.%02x' % (name, len(head_terms), kind))
            self.hook_parent = '%s/%d' % (name, len(head_terms))
            # the variables of a lifted head expression are used by its
            # unification after the body, so a disjunction shares them:
            # kappa2 REPDB.ESP `count_element(CFT,..,[P1|PR],No1 + No2) :-
            # (and(CFT,P1,0),!, No1 = 0 ; No1 = 1), ...` is held
            # count_element/5.11#1 of arity 3, No1 in A1.  Before, No1 was
            # left out and the $or$ bound a variable of its own.
            head_vars = []
            for v in unlifted + vals:
                for nm in value_vars(v, collections.Counter()):
                    if nm not in head_vars:
                        head_vars.append(nm)
            goals = self.goals(body, head_vars) if body is not None else []
            pred.clauses.append(Clause(vals, goals + extra))
        except CompileRefusal as e:
            pred.refusal = e

    def compile(self):
        """-> a librarian.Template (with .pool), or raises CompileRefusal
        for the class as a whole.  Refused predicates are left out and
        listed in .refusals."""
        cd = self.cdef
        if cd.get('macro_bank'):
            bank = self.unit.bank(cd['macro_bank'][1])
            if bank.inserts:
                first, last = inserted_clauses(bank)
                cd = dict(cd, clauses=first + list(cd['clauses']) + last)
            cd = self.cdef = self.expand_macros(cd, bank)
        # the class's components (not also an attribute): `X!c` in its own
        # code names the renamed slot (classify, the slot access)
        attrs = {s['name'] for sec in ('class', 'instance') for s in cd['slots'][sec]
                 if s['attribute']}
        self.unit.components = {s['name']: self.cid for sec in ('class', 'instance')
                                for s in cd['slots'][sec]
                                if not s['attribute'] and s['name'] not in attrs}
        # DYNAMIC (utter, 2026-12-09): a local `:- dynamic(P/N)` predicate
        # is compiled as the held compiler made each of the 19 in
        # tour##tt_belief_system: `c4 N ff ff`, `fd`, `c0`, `fe` (try_me_else,
        # jump_external, trust_me, fail; KNOWN-PLAINTEXT, kl0_opcodes.tsv
        # pmi fd); its source clauses, if any, are compiled as the local
        # predicate `P$source`/N (OURS name), which the catalogue puts first
        # in the predicate's clause store (psi/librarian_simpos.py made(),
        # kl0.dynamic_store).  OURS: a cut in a source clause cuts only the
        # source clauses, not clauses asserted after them (assertz).
        dyn = {(n, a) for n, a in cd.get('dynamic', [])}
        for it in cd['clauses']:
            if it['section'] == 'local' and (it['name'], len(it['head'])) in dyn:
                it['name'] += DYNAMIC_SOURCE
        for n, a in sorted(dyn):
            pd = self.preds[(n, a, 0x11)] = PredDef(n, a, 0x11)
            pd.dynamic = True
            self.locals_.add((n, a))
        # GOG (2026-12-10): xor_string_elements/5 as a local loop
        # (LOWERED above), added to a copy of the definition
        cd = self.cdef = dict(cd)
        lowered(cd)
        # locals first, so calls can tell them from built-ins
        for it in cd['clauses']:
            if it['section'] == 'local':
                self.locals_.add((it['name'], len(it['head'])))
        for it in cd['clauses']:
            if it['kind'] == 'slot_init':
                continue
            if it.get('refusal'):
                # a clause that met an unmodelled macro rule refuses its predicate
                kind = 0x11 if it['section'] == 'local' else SECTION_KIND[(it['section'], it['role'])]
                key = (it['name'], len(it['head']), kind)
                if key not in self.preds:
                    self.preds[key] = PredDef(it['name'], len(it['head']), kind)
                self.preds[key].refusal = it['refusal']
                continue
            self.add_clause(it['section'], it['role'], it['name'], it['head'], it['body'],
                            it['section'] != 'local')
        # slot initialisation predicates: (S := V :- Goals) -> S(V) :- Goals
        slots = {'class': [], 'instance': []}
        for sec in ('class', 'instance'):
            for s in cd['slots'][sec]:
                slots[sec].append(self.slot(sec, s))
        # compile every predicate (a $or$ found while compiling is appended)
        done = set()
        bodies = {}
        while True:
            todo = [k for k in self.preds if k not in done]
            if not todo:
                break
            for k in todo:
                done.add(k)
                p = self.preds[k]
                if p.refusal:
                    continue
                if getattr(p, 'dynamic', False):
                    bodies[k] = dynamic_stub(p.arity)
                    continue
                try:
                    bodies[k] = PredCompiler(self, p).compile()
                except CompileRefusal as e:
                    p.refusal = e
        # a predicate calling a refused local is refused too
        while True:
            have = {(k[0], k[1]) for k in bodies if k[2] in (0x11, 0x12)}
            bad = [k for k, asm in bodies.items()
                   if any((it[0] == 'local' and it[3] not in have)
                          or (it[0] == 'pool' and it[3][0] == 'codepred' and it[3][1] not in have)
                          for it in asm.items)]
            if not bad:
                break
            for k in bad:
                miss = sorted({it[3] for it in bodies[k].items if it[0] == 'local' and it[3] not in have}
                              | {it[3][1] for it in bodies[k].items
                                 if it[0] == 'pool' and it[3][0] == 'codepred' and it[3][1] not in have})
                self.preds[k].refusal = CompileRefusal(
                    'calls a refused local', ' '.join('%s/%d' % m for m in miss))
                del bodies[k]
        for k, p in self.preds.items():
            if p.refusal:
                self.refusals.append((k, p.refusal.construct, p.refusal.detail))
        return self.layout(bodies, slots)

    def expand_macros(self, cd, bank):
        """CD with BANK's clause-level macros applied (TM-388 §3.7.3) to
        each clause's head arguments and body, and to slot values.  A
        clause that meets an unmodelled rule is kept with its refusal."""
        cd = dict(cd)
        clauses = []

        def conj(gs, line):
            out = gs[-1]
            for g in reversed(gs[:-1]):
                out = ['cmp', ',', [g, out], line]
            return out

        def goals(ws, line):
            # the `when` goals, themselves expanded (TM-388 p.74)
            return [expand_body(w) for w in ws]

        def expand_body(t):
            # GOG (2026-12-10): goal by goal, so that a rule's `when` goals
            # go before the goal its pattern is in (TM-388 p.74,
            # `p(X,Y) :- q(ve(X,Y))` -> `p(X,Y) :- vector_element(X,Y,Z),
            # q(Z)`).  The control forms are walked, not expanded
            if t[0] == 'cmp' and t[1] in (',', ';', '->') and len(t[2]) == 2:
                return keep_paren(t, ['cmp', t[1], [expand_body(a) for a in t[2]], t[-1]])
            line = t[-1] if isinstance(t[-1], int) else 0
            bank.pending = []
            try:
                g = bank.expand(t)
                ws = bank.pending
            finally:
                bank.pending = None
            return conj(goals(ws, line) + [g], line) if ws else g

        for it in cd['clauses']:
            it = dict(it)
            try:
                bank.pending = []
                try:
                    it['head'] = [bank.expand(a) for a in it['head']]
                    hw = bank.pending
                finally:
                    bank.pending = None
                if it['body'] is not None:
                    it['body'] = expand_body(it['body'])
                if hw:
                    # a head argument's `when` goals: after the body
                    # (TM-388 p.74, `p(X,Y,ve(X,Y)) :- q(X,Y)` ->
                    # `p(X,Y,Z) :- q(X,Y), vector_element(X,Y,Z)`)
                    ws = goals(hw, 0)
                    it['body'] = conj(([it['body']] if it['body'] is not None else []) + ws, 0)
            except CompileRefusal as e:
                it['refusal'] = e
            clauses.append(it)
        cd['clauses'] = clauses
        slots = {}
        for sec, sl in cd['slots'].items():
            out = []
            for sd in sl:
                sd = dict(sd)
                try:
                    if sd['init'] is not None:
                        sd['init'] = bank.expand(sd['init'])
                    if sd['body'] is not None:
                        sd['body'] = bank.expand(sd['body'])
                except CompileRefusal as e:
                    sd['refusal'] = e
                out.append(sd)
            slots[sec] = out
        cd['slots'] = slots
        return cd

    def slot(self, sec, s):
        name, init, body, attr = s['name'], s['init'], s['body'], s['attribute']
        u = self.unit
        flag = 0x10 if attr else 0
        full = name if attr else '%s$%s' % (self.cid, name)
        if s.get('refusal'):
            # the slot's value or body met an unmodelled macro rule
            e = s['refusal']
            if body is not None:
                pred = PredDef(name, 1, SECTION_KIND[(sec, 'slot_init')])
                self.preds[pred.key] = pred
                pred.refusal = e
                return dict(name=full, flag=flag | LB.BY_CODE, init=('code', pred), term=None)
            self.refusals.append(((name, 1, 'slot'), e.construct, e.detail))
            return dict(name=full, flag=flag, init=('const', 0), term=('int', 0))
        if body is not None or (init is not None and init[0] == 'cmp' and init[1] == '#'
                                and len(init[2]) == 1 and init[2][0][0] != 'str'):
            # by code: an init predicate of kind 0x22/0x32 named after the slot, arity 1
            kind = SECTION_KIND[(sec, 'slot_init')]
            if body is None:
                # `S := #Class` compiles to an init predicate (MEASURED, kappa: plaintext.py)
                head = [init]
                goals_t = None
            else:
                head = [init]
                goals_t = body
            pred = PredDef(name, 1, kind)
            self.preds[pred.key] = pred
            try:
                vals = [classify(x, u) for x in head]
                hv = vars_of(head[0])
                if goals_t is not None:
                    goals_t = expand_not(goals_t)
                    self.number_ors(goals_t, '%s/1.%02x' % (name, kind))
                goals = self.goals(goals_t, hv) if goals_t is not None else []
                pred.clauses.append(Clause(vals, goals))
            except CompileRefusal as e:
                pred.refusal = e
            return dict(name=full, flag=flag | LB.BY_CODE, init=('code', pred), term=None)
        if init is None:
            return dict(name=full, flag=flag, init=('const', 0), term=('int', 0))
        if init[0] == 'cmp' and init[1] == '#is':
            nm = espscan.name_of(init[2][0])
            q = u.qualify(nm[0], nm[1]) if nm else '?'
            self.ref(q)
            return dict(name=full, flag=flag | LB.IS_CLASS, init=('is', q), term=('atom', q))
        try:
            v = classify(init, u)
        except CompileRefusal as e:
            self.refusals.append(((name, 1, 'slot'), e.construct, e.detail))
            return dict(name=full, flag=flag, init=('const', 0), term=('int', 0))
        if not ground(v):
            self.refusals.append(((name, 1, 'slot'), 'slot value', 'not a constant'))
            return dict(name=full, flag=flag, init=('const', 0), term=('int', 0))
        if v[0] == 'flt':
            # GRAPE (fuzclust, 2026-12-10): a float slot value is a constant
            # of the template, its term ('flt', word) as a pool float cell
            # (pool_term above), which kl0.slot_value reads as utter's held
            # templates' (kl0.py slot_value, `kt := 1.0`).  Before, the slot
            # was refused and left 0: GRAPE tool.graph:74 `level := 0.0`,
            # read at :507 and set to Level+1.0, reached draw.graph's
            # check_set_X/2 as an integer 0 and stopped detect_scaleX/2's
            # float subtraction.  OURS (the template's form; the value the
            # source's)
            term = pool_term(v)
            return dict(name=full, flag=flag, init=('const', term[1]), term=term)
        term = pool_term(v)
        val = LB._value(term) if term[0] in ('int', 'atom', 'str') else term
        if term[0] == 'int' and val & 0x80000000:
            val -= 1 << 32
        return dict(name=full, flag=flag, init=('const', val), term=term)

    # -- layout -----------------------------------------------------------------
    def layout(self, bodies, slots):
        syms = [self.cid, 'template']

        def sym(name):
            if name not in syms:
                syms.append(name)
            return syms.index(name)
        pool, pool_index = [], {}

        def pool_cell(term):
            k = repr(term)
            if k not in pool_index:
                pool_index[k] = len(pool)
                pool.append(term)
            return 13 + pool_index[k]
        # pool entries first (their cell numbers fix the code's start)
        for k, asm in bodies.items():
            for it in asm.items:
                if it[0] == 'pool':
                    pool_cell(it[3])
        n = 13 + len(pool)
        starts = {}
        sizes = {}
        for k, asm in bodies.items():
            n += 4                                     # the header cells
            starts[k] = n
            size = sum(1 for it in asm.items if it[0] != 'label')
            sizes[k] = size
            n += size
        by_sel = {(k[0], k[1]): s for k, s in starts.items() if k[2] in (0x11, 0x12)}
        # bind_hook's code references, now that the predicates are placed:
        # the pool cell `0c00 off` (kl0._pterm's 'code')
        for i, term in enumerate(pool):
            if term[0] == 'codepred':
                pool[i] = ('code', by_sel[term[1]])
        preds = {}
        for k, asm in bodies.items():
            p = self.preds[k]
            off = starts[k]
            labels, cur = {}, off
            for it in asm.items:
                if it[0] == 'label':
                    labels[it[1]] = cur
                else:
                    cur += 1
            cells, cur = [], off
            for it in asm.items:
                t = it[0]
                if t == 'label':
                    continue
                if t == 'cell':
                    cells.append((cur, it[1], it[2], it[3]))
                elif t == 'sym':
                    cells.append((cur, it[1], it[2], sym(it[3])))
                elif t == 'local':
                    tgt = by_sel.get(it[3])
                    if tgt is None:
                        raise CompileRefusal('internal', 'local %s/%d not compiled' % it[3])
                    d = tgt - (cur + 2)
                    if not -0x8000 <= d < 0x8000:
                        raise CompileRefusal('code size', 'local call displacement %d' % d)
                    cells.append((cur, 0x20, 0, it[1] << 24 | it[2] << 16 | (d & 0xffff)))
                elif t == 'choice':
                    tgt = labels[it[3]]
                    d = tgt - (cur + (3 if it[1] in (0xe4, 0xc4) else 2))
                    cells.append((cur, 0x20, 0, it[1] << 24 | it[2] << 16 | (d & 0xffff)))
                elif t == 'pool':
                    d = pool_cell(it[3]) - cur
                    cells.append((cur, 0x20, 0, it[1] << 24 | it[2] << 16 | (d & 0xffff)))
                cur += 1
            preds[k] = LB.Pred(p.name, p.arity, p.kind, 0, off, cells, label=self.cdef['name'])
        for k, p in self.preds.items():
            sym(p.name)
        natures = []
        for n_ in self.cdef['natures'] or []:
            q = self.cid if n_ == ('', '*') else self.unit.qualify(n_[0] or None, n_[1])
            natures.append(q)
        if self.cid not in natures:
            natures.insert(0, self.cid)
        for x in natures:
            sym(x)
        cslots, islots = [], []
        for sec, out in (('class', cslots), ('instance', islots)):
            # the template lists slots in reverse source order (MEASURED:
            # list_index_buffer, icon_button, time_graph_window)
            for s in reversed(slots[sec]):
                init = s['init']
                if init[0] == 'code':
                    pd = init[1]
                    pr = preds.get(pd.key)
                    init = ('code', pr)
                    if pr is None:
                        self.refusals.append(((s['name'], 1, 'slot'), 'slot init refused',
                                              str(pd.refusal)))
                sym(s['name'])
                out.append(LB.Slot(s['name'], s['flag'], init, s['term']))
        t = LB.Template(self.cid, natures,
                        class_preds=[preds[k] for k in preds if k[2] in (0x25, 0x26, 0x27)],
                        instance_preds=[preds[k] for k in preds if k[2] in (0x35, 0x36, 0x37)],
                        locals_=[preds[k] for k in preds if k[2] in (0x11, 0x12)],
                        class_slots=cslots, instance_slots=islots,
                        refs=list(self.refs),
                        union=[x for x in natures if x != self.cid] + [r for r in self.refs if r not in natures],
                        symbols=syms, origin='espc')
        for r in self.refs:
            sym(r)
        t.symbols = syms
        t.pool = pool
        t.refusals = self.refusals
        t.or_path = self.or_path
        t.source = (self.cdef.get('file'), self.cdef.get('line'))
        return t


# --------------------------------------------------------------------------
# the source side: segments to class definitions

def item_clause(term):
    """-> (role, kind, name, head_args, body) for a clause item, or None.
    kind 'method' or 'local'."""
    role = 'primary'
    t = term
    body = None
    for _ in range(2):
        if t[0] == 'cmp' and t[1] in ('before', 'after') and len(t[2]) == 1:
            role, t = t[1], t[2][0]
        if t[0] == 'cmp' and t[1] == ':-' and len(t[2]) == 2:
            t, body = t[2]
        if t[0] == 'cmp' and t[1] == ':' and len(t[2]) == 2 and atom_name(t[2][0]) in ('before', 'after'):
            role, t = t[2][0][1], ['cmp', ':', [t[2][1]], t[-1]]
    if t[0] == 'cmp' and t[1] == ':' and len(t[2]) == 1:
        m = t[2][0]
        if m[0] == 'cmp':
            return (role, 'method', m[1], m[2], body)
        if m[0] in ('atom', 'qatom'):
            raise CompileRefusal('method head', ':%s with no receiver' % m[1])
        return None
    # a macro's tails (`when`, `where`, `with`, `by`) are infix: binary.  A
    # clause whose head has another arity is a local predicate of that name
    # (CIL follow-ups, 2026-12-16: cil_mta.esp:335 `when(X, P, Builtin):-
    # suspend(X, [], P, Builtin);`, the local when/3 that solve/2 calls;
    # before, it was taken for a macro and dropped, and solve/2 refused)
    if t[0] == 'cmp' and (t[1] in ('=>', '==>', '-->')
                          or t[1] in ('when', 'where', 'with', 'by') and len(t[2]) == 2):
        return ('macro', None, t[1], [], None)
    if t[0] == 'cmp':
        return (role, 'local', t[1], t[2], body)
    if t[0] in ('atom', 'qatom'):
        return (role, 'local', t[1], [], body)
    return None


def class_defs(segs, file=None):
    """espscan segments -> [class definition dict]."""
    out = []
    for seg in segs:
        if seg[0] != 'class':
            continue
        _, kw, header, items, line = seg
        name, pkg, mb = espscan.header_info(header)
        d = dict(name=name, pkg=pkg, kw=kw, macro_bank=mb, file=file, line=line, natures=None,
                 slots={'class': [], 'instance': []}, clauses=[], unparsed=[], skipped=[], macros=[])
        for section, toks, term, err in items:
            if term is None:
                d['unparsed'].append((toks[0][2] if toks else line, err))
                continue
            if term[0] == 'cmp' and term[1] == 'nature' and len(term[2]) == 1:
                d['natures'] = d['natures'] or []
                for n in flat(term[2][0]):
                    if n[0] == 'atom' and n[1] == '*':
                        d['natures'].append(('', '*'))
                        continue
                    nm = espscan.name_of(n)
                    d['natures'].append((nm[0] or '', nm[1]) if nm else ('', '?'))
                continue
            if term[0] == 'cmp' and term[1] in ('attribute', 'component') and len(term[2]) == 1:
                sec = 'class' if section == 'class' else 'instance'
                for sl, init, body in espscan.slot_defs(term[2][0]):
                    d['slots'][sec].append(dict(name=str(sl), init=init, body=body,
                                                attribute=term[1] == 'attribute'))
                continue
            if term[0] == 'cmp' and term[1] == ':-' and len(term[2]) == 1:
                g = term[2][0]
                # utter (2026-12-09): `:- dynamic(P/N);` in the local part
                # (tour_bel.esp:177-195) is kept (DYNAMIC below)
                if (g[0] == 'cmp' and g[1] == 'dynamic' and len(g[2]) == 1 and g[2][0][0] == 'cmp'
                        and g[2][0][1] == '/' and g[2][0][2][1][0] == 'num'):
                    d.setdefault('dynamic', []).append(
                        (espscan.name_of(g[2][0][2][0])[1], int(g[2][0][2][1][1])))
                    continue
                # COGITO (sum, IFS No.45, 2026-12-10): the prefix-operator
                # form `:- dynamic is_a/2,instan/2,...,prohibit/1 ;` after
                # `add_operator(dynamic,fx,1080).` (data.wkm:5,18-19, HELD):
                # a comma list of P/N, each kept as the form above (OURS
                # reading: the same declaration, one per element)
                if g[0] == 'cmp' and g[1] == 'dynamic' and len(g[2]) == 1:
                    pis, t = [], g[2][0]
                    while t[0] == 'cmp' and t[1] == ',' and len(t[2]) == 2:
                        pis.append(t[2][0])
                        t = t[2][1]
                    pis.append(t)
                    if all(p[0] == 'cmp' and p[1] == '/' and len(p[2]) == 2 and p[2][1][0] == 'num'
                           and espscan.name_of(p[2][0]) for p in pis):
                        for p in pis:
                            d.setdefault('dynamic', []).append(
                                (espscan.name_of(p[2][0])[1], int(p[2][1][1])))
                        continue
                # KWIC (IFS No.47, 2026-12-12): a macro bank's clause
                # insertion statement `:- inserta(Type, Clauses)` /
                # `:- insertz(...)` (PRINTED, ESPtex program-e.tex:7577-7626,
                # "(4) Clause insertion", Example 10), kept for MacroBank
                if (d['kw'] == 'macro_bank' and g[0] == 'cmp' and g[1] in ('inserta', 'insertz')
                        and len(g[2]) == 2 and atom_name(g[2][0]) in INSERT_SECTION):
                    d.setdefault('inserts', []).append((g[1], atom_name(g[2][0]), g[2][1]))
                    continue
                d['skipped'].append(('directive', g[1] if g[0] == 'cmp' else '?'))
                continue
            try:
                c = item_clause(term)
            except CompileRefusal as e:
                d['unparsed'].append((line, str(e)))
                continue
            if c is None:
                d['unparsed'].append((line, 'not a clause'))
                continue
            role, k, nm, head, body = c
            if role == 'macro':
                d['skipped'].append(('macro', nm))
                d['macros'].append(term)
                continue
            if k == 'method' and section == 'local':
                d['unparsed'].append((line, 'method head in the local part'))
                continue
            if k == 'local' and section != 'local':
                d['unparsed'].append((line, 'local clause %s/%d outside the local part' % (nm, len(head))))
                continue
            d['clauses'].append(dict(section=section, role=role, kind=k, name=nm, head=head, body=body))
        out.append(d)
    return out


def parse_text(text, path='<source>', files=None):
    """ESP source text -> class definitions.  FILES ({relpath: bytes}) serves
    include files, as plaintext.parse_program does."""
    prog = espscan.Program('espc', [])
    prog.allfiles = [(rel, rel) for rel in sorted(files or {})]
    prog.rel = lambda p: p
    if files:
        espscan.open = lambda p, mode='r': io.BytesIO(files[p])
    segs, nerr, _ops = espscan.parse_file(prog, path, text, [])
    return class_defs(segs, path), nerr


def parse_program(name, files):
    """Every class of a held program (plaintext.parse_program's driver)."""
    import plaintext
    parsed, nerr, nfiles = plaintext.parse_program(name, files)
    out = []
    for rel, segs in parsed:
        out.extend(class_defs(segs, rel))
    return out


def banks_of(defs):
    """{macro bank name: definition}, the first definition of a name."""
    out = {}
    for d in defs:
        if d['kw'] == 'macro_bank':
            out.setdefault(d['name'], d)
    return out


def compile_classes(defs, package, known=None):
    """-> (templates, failures) where failures is {class name: CompileRefusal}.
    A class defined twice keeps its first definition."""
    unit = Unit(package, known, banks_of(defs))
    for d in defs:
        if d['kw'] == 'class':
            unit.local_classes.add(d['name'])
    out, failed, seen = [], {}, set()
    for d in defs:
        if d['kw'] != 'class' or d['name'] in seen:
            continue
        seen.add(d['name'])
        try:
            out.append(ClassCompiler(unit, d).compile())
        except CompileRefusal as e:
            failed[d['name']] = e
    return out, failed


# The control constructs that cannot head a clause.  A clause read with
# one of them as its head is a body whose head was lost, most often into
# the comment line before it (`% the head :foo(X) :-` then `bar(X),
# baz(X);` reads as the clause `','(bar(X), baz(X))`).
BODY_ONLY_HEADS = (',', ';', '->', '|', '\\+')


def source_refusals(defs, path):
    """The items of DEFS that a source compile must not drop: those not
    parsed as an item of their part (a local clause outside the local
    part, a method head in it, ...) and clauses headed by a control
    construct.  Until 2026-11-25 both were dropped or compiled with no
    complaint (psi/readme/window_m0-m7.md "espc fails loud on a swallowed head")."""
    bad = []
    for d in defs:
        for line, why in d['unparsed']:
            bad.append('%s line %s: %s' % (d['name'], line, why))
        for c in d['clauses']:
            # \+ heads a lost body as \+/1; a \+/2 is a definition of the
            # predicate (HELD cil cil_prg.spec:74-77, `:-view (\+)/1.` and
            # `\+(_).`, which the SPEC back end makes a method and a local
            # predicate '\+'(Goal, Object); 2026-12-15)
            if c['name'] in BODY_ONLY_HEADS and not (c['name'] == '\\+' and len(c['head']) != 1):
                bad.append('%s: a clause headed by %s/%d (a body whose head is lost, perhaps in a comment)'
                           % (d['name'], c['name'], len(c['head'])))
    return bad


# A comment line that ends as a clause head does (`:-`, or `:- !,`),
# followed by an indented line of code: the clause's head is in the
# comment and its body reads on as a clause of its own.  A body of one
# goal reads as a fact, which nothing else can tell from a real one, so
# the source text is looked at (a heuristic, OURS).
SWALLOWED_HEAD = re.compile(r'^[ \t]*%.*:-[ \t]*(!,)?[ \t]*\n[ \t]+[^%\s]', re.M)


def swallowed_heads(text):
    """-> the line numbers of comment lines that end as a clause head and
    are followed by an indented line of code (SWALLOWED_HEAD)."""
    return [text.count('\n', 0, m.start()) + 1 for m in SWALLOWED_HEAD.finditer(text)]


def compile_text(text, package, known=None, path='<source>'):
    """Compile source TEXT.  -> (templates, failures), as compile_classes.
    A syntax error, an item dropped by the parser or a clause with no head
    (source_refusals) is a CompileRefusal: the source is ours or copied, so
    nothing in it may vanish silently (the held programs go through
    check(), which records such items as `unparsed source`)."""
    defs, nerr = parse_text(text, path)
    if nerr:
        raise CompileRefusal('syntax', '%d items not parsed in %s' % (nerr, path))
    bad = source_refusals(defs, path)
    bad += ['line %d: a comment ending as a clause head, then an indented line of code' % n
            for n in swallowed_heads(text)]
    if bad:
        raise CompileRefusal('source', '%s: %s' % (path, '; '.join(bad)))
    return compile_classes(defs, package, known)


def library(templates, base=None):
    """A Librarian holding TEMPLATES (plus BASE's, if given)."""
    lib = base or LB.Librarian()
    for t in templates:
        lib.add(t)
    return lib


STANDIN = os.path.join(HERE, 'standin')


# Predicates of the stand-ins that espc refuses, each refusal known and
# kept (window M6, 2026-11-25).  Every other refusal in a stand-in fails
# standins() loud.  Before, a refused predicate was dropped silently and
# showed only at run time, as kl0's "not in the stand-in" (found when
# date_time get_value/8 used `/ 3600000`, an immediate espc has no
# witnessed opcode for).  Until T5 (2026-12-03) pathname's append_names/3
# and set_names/3 (HELD-SOURCE, morphana's _simpos copy) were the two, as
# set_substring/4 had no opcode; since T5 it compiles to blt 35 (BUILTINS)
# and the set is empty.  (e_string's and name's sorts, refused at
# partition/4's if-then-else, compile since `->` did, 2026-11-26.)
KNOWN_STANDIN_REFUSALS = set()


def check_standin_refusals(ts, where):
    """Refuse loud on a refused predicate of a stand-in that is not one of
    KNOWN_STANDIN_REFUSALS."""
    for t in ts:
        new = [(k, why, detail) for k, why, detail in t.refusals
               if (t.id, k[0], k[1]) not in KNOWN_STANDIN_REFUSALS]
        if new:
            raise CompileRefusal('stand-in', '%s: %s refuses %s' % (
                where, t.id, '; '.join('%s/%d: %s (%s)' % (k[0], k[1], why, detail)
                                       for k, why, detail in new)))


def _edited_standin(f):
    """(templates, failures) of the stand-in F as the user last saved it in
    SIMPOS (>sys>src>standin>F.N on the attached host disk,
    psi/simpos_disk.py), or (None, None): no disk, no edit, or the edit
    does not compile whole (then the repository's file is used and the
    disk's notices say why).  OURS, 2026-12-14."""
    import simpos_fs
    if simpos_fs.DISK is None:
        return None, None
    import simpos_disk
    got = simpos_disk.edited_standin(f)
    if got is None:
        return None, None
    name, text = got
    try:
        ts, failed = compile_text(text, 'simpos', path=name)
        if not failed:
            check_standin_refusals(ts, f)
    except CompileRefusal as e:
        failed = {f: str(e)}
    if failed:
        simpos_fs.DISK.notices.append('boot: %s does not compile (%s): the repository\'s %s is used'
                                      % (name, str(failed)[:200], f))
        return None, None
    simpos_fs.DISK.notices.append('boot: %s (edited) in place of the repository\'s %s' % (name, f))
    return ts, failed


def standins(names=None):
    """The SIMPOS stand-ins of psi/standin/ (scaffolding: OURS, or printed
    source with marked corrections), compiled into package `simpos`; each
    template is flagged `standin`, so kl0 refuses a method it lacks as a
    SIMPOS call, not as 'no method'.  A predicate espc refuses fails the
    whole call (CompileRefusal 'stand-in'), unless it is one of
    KNOWN_STANDIN_REFUSALS."""
    out = []
    for f in sorted(os.listdir(STANDIN)):
        if not f.endswith('.esp') or (names is not None and f[:-4] not in names):
            continue
        path = os.path.join(STANDIN, f)
        with open(path, 'rb') as fh:
            text, _enc = esplex.decode(fh.read())
        ts, failed = _edited_standin(f)    # 2026-12-14: a user's edit on the host disk
        if ts is None:
            ts, failed = compile_text(text, 'simpos', path=path)
        if failed:
            raise CompileRefusal('stand-in', '%s: %s' % (f, failed))
        check_standin_refusals(ts, f)
        for t in ts:
            t.standin = True
            out.append(t)
    return out


def listing(t):
    rec = dict(syms=t.symbols)
    lines = ['%s natures %s' % (t.id, ' '.join(t.natures))]
    for sec, sl in (('class', t.class_slots), ('instance', t.instance_slots)):
        for s in sl:
            lines.append('%s slot %s flag %02x init %r' % (sec, s.name, s.flag, s.init))
    for p in t.preds():
        if p is None:
            continue
        lines.append('== %r @%x' % (p, p.offset))
        for c in p.cells:
            if c[1] == 0x20 and c[3] >> 24 in (0x29, 0x49, 0xa9):
                d = c[3] & 0xffff
                d = d - 0x10000 if d & 0x8000 else d
                lines.append('%5x  %s   pool %r' % (c[0], P.show(rec, c), t.pool[c[0] + d - 13]))
            else:
                lines.append('%5x  %s' % (c[0], P.show(rec, c)))
    for r in getattr(t, 'refusals', []):
        lines.append('REFUSED %s: %s %s' % r)
    return '\n'.join(lines)


# --------------------------------------------------------------------------
# structural comparison with the held templates (see compare.py-like report)

INDEXING = {('pmi', 0xc9), ('pmi', 0xc7), ('pmi', 0xcc), ('pmi', 0xe5), ('pmi', 0xe3), ('pmi', 0xe1),
            ('pmi', 0xc5), ('pmi', 0xc3), ('pmi', 0xc8), ('pmi', 0xca), ('pmi', 0xcb),
            ('blt', 0xe6), ('blt', 0xf0)}
CHOICE = {0xe4, 0xe2, 0xe0, 0xc4, 0xc2, 0xc0}
MOVES = {0x20, 0x21, 0x24, 0x25, 0xa3, 0xa2, 0xa4, 0xa5, 0xa6, 0x5f, 0xf1, 0xf0, 0x6e}
CUTS = {0xd0, 0xd1, 0xd2, 0xd3, 0xd4, 0xdc, 0xdd, 0xde}
VARIANTS = {0x24: 0x20, 0xa4: 0xa2, 0xa5: 0xa2, 0x42: 0x44, 0x43: 0x45, 0x46: 0x40, 0xc4: 0xe4,
            0xc2: 0xe2, 0xc0: 0xe0, 0xd3: 0xd1, 0xde: 0xdd}


def local_calls(p):
    """Offsets of the predicates P calls locally, in code order."""
    out = []
    for c in p.cells:
        if c[1] == 0x20 and c[3] >> 24 in (0x60, 0x61, 0x62):
            d = c[3] & 0xffff
            out.append(c[0] + 2 + (d - 0x10000 if d & 0x8000 else d))
    return out


def canonical(t):
    """{offset: name} with each `$or$N` renamed by where it is called:
    `parent#k`, the k-th disjunction its parent calls, in code order.
    The held compiler numbers disjunctions in an order that is not the
    source's (MEASURED on paragraph##receiver: send/7's are numbered
    before draw_graph/6's although the source has them after), so the
    numbers themselves are not compared."""
    preds = [q for q in t.preds() if q is not None]
    by_off = {q.offset: q for q in preds}
    names = {q.offset: '%s/%d' % (q.name, q.arity) for q in preds if q.kind != 0x12}
    paths = getattr(t, 'or_path', None)
    if paths is not None:
        # compiled here: the paths were recorded from the source
        for q in preds:
            if q.kind == 0x12:
                # a bind_hook goal (bind_hook/1 above) is no disjunction:
                # its own name, as the held one is named below (reached by
                # a pool code reference, not a local call)
                names[q.offset] = paths.get(q.name, '%s/%d' % (q.name, q.arity))
        return names
    queue = [q for q in preds if q.kind != 0x12]
    while queue:
        q = queue.pop(0)
        k = 0
        for off in local_calls(q):
            r = by_off.get(off)
            if r is not None and r.kind == 0x12 and off not in names:
                k += 1
                names[off] = '%s#%d' % (names[q.offset] if q.kind == 0x12 else
                                        '%s.%02x' % (names[q.offset], q.kind), k)
                queue.append(r)
    for q in preds:
        names.setdefault(q.offset, '%s/%d' % (q.name, q.arity))
    return names


def normal(t, p, pool_of, by_off=None):
    """A predicate's cells in a position-independent form."""
    rec = dict(syms=t.symbols)
    if by_off is None:
        by_off = canonical(t)
    out = []
    skip = 0
    cells = p.cells
    for i, c in enumerate(cells):
        if skip:
            skip -= 1
            out.append(('data', 'skip'))
            continue
        n, tag, lo, v = c
        if tag in (0x20, 0x21):
            op = v >> 24
            a, b, cc = (v >> 16) & 255, (v >> 8) & 255, v & 255
            d = v & 0xffff
            d = d - 0x10000 if d & 0x8000 else d
            cls = 'pmi' if tag == 0x20 else 'blt'
            if cls == 'pmi' and op in (0x60, 0x61, 0x62):
                out.append((cls, op, a if op == 0x62 else 0, 'call', by_off.get(n + 2 + d, '?')))
            elif cls == 'pmi' and op in (0x29, 0x49, 0xa9):
                out.append((cls, op, a, 'pool', repr(pool_of(t, n + d))))
            elif cls == 'pmi' and op in CHOICE | {0xe5, 0xe3, 0xe1, 0xc5, 0xc9, 0xc7, 0xcc}:
                base = 3 if op in (0xe4, 0xc4, 0xc7, 0xcc) else 2
                out.append((cls, op, a, 'rel', n + base + d - p.offset))
                if op in (0xc9, 0xc7, 0xcc):
                    skip = 1
            else:
                out.append((cls, op, a, b, cc))
        elif tag == 0x60:
            m = 'put' if lo & 0x80 else ('unify' if lo == 0x4c else 'get')
            out.append(('atom', m, lo & 0x7f if m != 'unify' else 0, P.sym(rec, v)))
        elif tag == 0x01:
            out.append(('sel', P.sym(rec, v), lo))
        elif tag == 0x00:
            out.append(('int', v))
        elif tag == 0xa0:
            out.append(('table',))
        else:
            out.append(('cell', tag, lo, v))
    return out


def semantic(norm):
    """The operations with meaning, whatever the registers, moves,
    environment and indexing: calls, sends, built-ins, constants,
    structures, cuts, fail."""
    out = []
    for x in norm:
        k = x[0]
        if k in ('pmi', 'blt'):
            cls, op = x[0], x[1]
            if (cls, op) in INDEXING or (cls == 'pmi' and op in CHOICE):
                continue
            if cls == 'pmi' and op in MOVES:
                continue
            if cls == 'pmi' and op in (0x60, 0x61, 0x62):
                out.append(('call', x[4]))
            elif cls == 'pmi' and op in (0x73, 0x74, 0x75):
                out.append(('send',))
            elif cls == 'pmi' and op in CUTS:
                out.append(('cut',))
            elif cls == 'pmi' and op in (0x29, 0x49, 0xa9):
                out.append(('const', x[4]))
            elif cls == 'pmi' and op in (0x27, 0x47, 0xa7):
                out.append(('const', 'int'))
            elif cls == 'pmi' and op in (0x40, 0x41, 0x44, 0x45, 0x42, 0x43, 0x46, 0x22, 0x23, 0xa0, 0xa1,
                                         0x4b):
                continue
            elif cls == 'pmi':
                out.append(('pmi', VARIANTS.get(op, op)))
            else:
                out.append(('blt', op))
        elif k == 'atom':
            out.append(('const', x[3]))
        elif k == 'sel':
            out.append(('send', x[1], x[2]))
        elif k in ('int', 'data', 'table'):
            continue
        else:
            out.append(x)
    # a send is its selector
    return [x for x in out if x != ('send',)]


def skeleton(norm):
    """The normal form with register operands removed."""
    out = []
    for x in norm:
        if x[0] in ('pmi', 'blt'):
            if len(x) == 5 and x[3] in ('call', 'pool', 'rel'):
                out.append((x[0], x[1], x[3], x[4] if x[3] != 'rel' else None))
            else:
                out.append((x[0], x[1]))
        elif x[0] == 'atom':
            out.append(('atom', x[1], x[3]))
        else:
            out.append(x)
    return out


def classify_diff(nc, nh):
    if nc == nh:
        return 'exact'
    if skeleton(nc) == skeleton(nh):
        return 'registers'
    sc, sh = semantic(nc), semantic(nh)
    if sc == sh:
        hv = any(x[0] in ('pmi', 'blt') and x[1] in VARIANTS for x in nh)
        return 'moves and environment'
    if sorted(map(repr, sc)) == sorted(map(repr, sh)):
        if any(x[0] in ('pmi', 'blt') and (x[0], x[1]) in INDEXING for x in nh) or any(
                x[0] == 'table' for x in nh):
            return 'indexing'
        return 'clause order'
    if any(x[0] in ('pmi', 'blt') and (x[0], x[1]) in INDEXING for x in nh) or any(
            x[0] == 'table' for x in nh):
        return 'indexing and other'
    return 'other'


def _pool_held(t, cell):
    import kl0
    try:
        code = _HELD_CODE.setdefault(t.id, kl0.Code(None, t))
        if code.pool is None:
            code.pool = kl0.read_pool(t)
        k = cell - 13
        return code.pool[k] if 0 <= k < len(code.pool) else ('?pool', cell)
    except Exception as e:  # noqa: BLE001
        return ('?pool', str(e))


_HELD_CODE = {}


def _pool_ours(t, cell):
    k = cell - 13
    return t.pool[k] if 0 <= k < len(t.pool) else ('?pool', cell)


PROGRAMS = {'paragraph': ['paragraph'], 'kappa2': ['kappa'], 'utter': ['fts', 'qxt', 'sancho2', 'tour']}


def check(program, held_lib=None):
    """Compile PROGRAM's held source and compare it with its held
    templates.  -> dict of counts, rows (one per predicate) and refusals."""
    import held
    import plaintext
    if held_lib is None:
        held_lib = LB.Librarian()
        held_lib.load_held(pkgs=PROGRAMS[program])
    files = held.src_files(program)
    defs = parse_program(program, files)
    by_name = collections.defaultdict(list)
    for d in defs:
        if d['kw'] == 'class':
            by_name[d['name']].append(d)
    banks = banks_of(defs)
    c = collections.Counter()
    rows = []
    refusals = collections.Counter()
    templates = {}
    for cid, ht in held_lib.templates.items():
        if held_lib.packages[ht.package]['file'] not in PROGRAMS[program]:
            continue
        c['templates'] += 1
        ds = by_name.get(ht.name) or [d for n, dd in by_name.items() if n.lower() == ht.name.lower() for d in dd]
        if not ds:
            c['no source'] += 1
            continue
        c['with source'] += 1
        c['held predicates'] += sum(1 for p in ht.preds() if p is not None)
        d = ds[0]
        if d['macro_bank']:
            c['macro bank class'] += 1
        unit = Unit(ht.package, banks=banks)
        unit.local_classes = {n for n in by_name}
        try:
            cc_ = ClassCompiler(unit, d)
            t = cc_.compile()
        except CompileRefusal as e:
            c['class refused'] += 1
            refusals[e.construct] += 1
            rows.append((cid, '*', 'class refused', e.construct))
            continue
        c['classes compiled'] += 1
        templates[cid] = t
        tf_h = plaintext.template_facts(ht)
        tf_c = plaintext.template_facts(t)
        # the method and local sets as declared: refused predicates included
        tf_c['methods'] = {(LB.KIND[k[2]][0], plaintext.norm(k[0]), k[1], LB.KIND[k[2]][1])
                           for k in cc_.preds if k[2] in (0x25, 0x26, 0x27, 0x35, 0x36, 0x37)}
        tf_c['locals'] = {(plaintext.norm(k[0]), k[1]) for k in cc_.preds if k[2] == 0x11}
        for aspect in ('natures', 'slots', 'methods', 'locals'):
            c['%s compared' % aspect] += 1
            if tf_h[aspect] == tf_c[aspect]:
                c['%s agree' % aspect] += 1
            else:
                rows.append((cid, aspect, 'aspect differs', ''))
        dem_h = {m for m in tf_h['methods'] if m[3] != 'primary'}
        dem_c = {m for m in tf_c['methods'] if m[3] != 'primary'}
        c['demon sets compared'] += 1
        c['demon sets agree'] += dem_h == dem_c
        ch, cn = canonical(ht), canonical(t)
        hs = {(ch[p.offset], p.kind): p for p in ht.preds() if p is not None}
        cs = {(cn[p.offset], p.kind): p for p in t.preds() if p is not None}
        # two predicates under one key would be compared with the wrong one
        c['key collisions'] += (sum(1 for p in ht.preds() if p is not None) - len(hs)
                                + sum(1 for p in t.preds() if p is not None) - len(cs))
        for _k, con, _det in t.refusals:
            refusals[con] += 1
        refused = {(k[0], k[1]) for k, p in cc_.preds.items() if p.refusal}
        c['disjunctions held'] += sum(1 for p in ht.locals if p.kind == 0x12)
        c['disjunctions source'] += len(cc_.or_names)
        peeled = tuple(par + '#' for par in cc_.peeled)
        refused_k = tuple('%s/%d.%02x#' % k for k, p in cc_.preds.items() if p.refusal)
        for k in sorted(set(hs) | set(cs), key=repr):
            label = '%s %02x' % k
            if peeled and '#' in k[0] and k[0].startswith(peeled) and (
                    k in cs or not k[0].startswith(refused_k)):
                # the held compiler inlined a `->` of this caller, so its
                # $or$s are numbered apart from ours and are not paired (a
                # held $or$ of a refused predicate keeps that cause)
                c['pred under an inlined ->'] += 1
                rows.append((cid, label, 'under an inlined ->', ''))
                continue
            if k not in cs:
                root = re.match(r'(.*)/(\d+)(?:\.[0-9a-f]{2})?(?:#|$)', k[0])
                nm = [root.group(1), root.group(2)] if root else [k[0]]
                if '#' in k[0] and root:
                    cause = ('$or$ of a refused predicate' if (nm[0], int(nm[1])) in refused
                             else 'held $or$ with no compiled counterpart')
                elif len(nm) == 2 and (nm[0], int(nm[1])) in refused:
                    cause = 'refused'
                elif d['unparsed']:
                    cause = 'unparsed source'
                else:
                    cause = 'held only'
                c['pred ' + cause] += 1
                rows.append((cid, label, cause, ''))
                continue
            if k not in hs:
                c['pred compiled only'] += 1
                rows.append((cid, label, 'compiled only', ''))
                continue
            nc = normal(t, cs[k], _pool_ours, cn)
            nh = normal(ht, hs[k], _pool_held, ch)
            if '#' in k[0] and cs[k].arity != hs[k].arity:
                c['$or$ paired with another arity'] += 1
            cls = classify_diff(nc, nh)
            if cls in ('other', 'indexing and other') and any(
                    x[0] in ('pmi', 'blt') and (x[0], '%02x' % x[1]) not in WITNESSED for x in nh):
                cls = 'held uses an unwitnessed opcode'
            c['pred compared'] += 1
            c['pred ' + cls] += 1
            rows.append((cid, label, cls, ''))
    return dict(counts=c, rows=rows, refusals=refusals, templates=templates)


def summary(program, r):
    c = r['counts']
    cmp_ = c['pred compared']
    out = ['%s: %d templates, %d with source, %d classes compiled, %d refused as a whole' % (
        program, c['templates'], c['with source'], c['classes compiled'], c['class refused'])]
    out.append('  class aspects agree: natures %d/%d, slots %d/%d, methods %d/%d, demons %d/%d, locals %d/%d' % (
        c['natures agree'], c['natures compared'], c['slots agree'], c['slots compared'],
        c['methods agree'], c['methods compared'], c['demon sets agree'], c['demon sets compared'],
        c['locals agree'], c['locals compared']))
    hp = c['held predicates']
    out.append('  predicates compared: %d; exact %d (%.1f%% of compared, %.1f%% of the %d held predicates '
               'of the classes with source)' % (
                   cmp_, c['pred exact'], 100.0 * c['pred exact'] / cmp_ if cmp_ else 0,
                   100.0 * c['pred exact'] / hp if hp else 0, hp))
    for k in ('registers', 'moves and environment', 'indexing', 'clause order', 'indexing and other',
              'held uses an unwitnessed opcode', 'other'):
        out.append('    %-32s %d' % (k if k != 'other' else 'other (unclassified)', c['pred ' + k]))
    out.append('  predicates not compared: refused %d, $or$ of a refused predicate %d, '
               'held $or$ with no compiled counterpart %d, unparsed source %d, held only %d, '
               'compiled only %d' % (
                   c['pred refused'], c['pred $or$ of a refused predicate'],
                   c['pred held $or$ with no compiled counterpart'], c['pred unparsed source'],
                   c['pred held only'], c['pred compiled only']))
    out.append('  $or$s under a caller whose `->` the held compiler inlined: %d' % c['pred under an inlined ->'])
    out.append('  disjunctions: %d held, %d in the source; %d paired with another arity; key collisions %d' % (
        c['disjunctions held'], c['disjunctions source'], c['$or$ paired with another arity'],
        c['key collisions']))
    out.append('  classes whose aspects differ: ' + (', '.join(
        '%s (%s)' % (cid, n) for cid, n, _cls, _x in r['rows'] if _cls == 'aspect differs') or 'none'))
    out.append('  refusals by construct: ' + ', '.join('%s %d' % kv for kv in r['refusals'].most_common()))
    return '\n'.join(out)


def compiled_program(program):
    """Compile PROGRAM's held source (read in memory) -> (templates, failures)."""
    import held
    defs = parse_program(program, held.src_files(program))
    return compile_classes(defs, PROGRAMS[program][0])


def behave_calls(m):
    """The calls psi/test_kl0.py makes on the paragraph classes, run on
    machine M -> {call label: repr of the answers, or 'REFUSED cause'}."""
    import kl0 as K
    A, V = K.Atom, K.Var
    out = {}

    def send(recv, name, *args):
        regs = list(args) + [recv]
        return [[K.resolve(a) for a in args] for _ in m.solve_send(recv, name, regs)]

    def run(label, f):
        m.reset()
        try:
            out[label] = repr(f())
        except K.Refusal as e:
            out[label] = 'REFUSED %s: %s' % (e.cause, e.detail)
        except K.StepLimit:
            out[label] = 'STEP LIMIT'

    def switch_icon():
        (sol,) = K.call_class_method(m, 'paragraph##predicate_num_switch_icon', 'create',
                                     [100, 200, V()])
        return {y0: send(sol[2], 'get_code', 105, y0, V()) for y0 in (210, 228, 229, 240)}

    def buffer():
        (sol,) = K.call_class_method(m, 'paragraph##list_index_buffer', 'create', [V()])
        b = sol[0]
        r = [len(send(b, 'clear'))]
        send(b, 'add_last', A('a'), A('ka'))
        send(b, 'add_last', A('b'), A('kb'))
        send(b, 'add_first', A('c'), A('kc'))
        r += [send(b, 'count', V()), send(b, 'get_contents', V()),
              send(b, 'get_contents_with_key', V()), send(b, 'search', A('kb'), V()),
              send(b, 'search_num', A('kb'), V(), V()), send(b, 'search', V()),
              len(send(b, 'remove', A('ka'))), send(b, 'remove', A('ka')),
              send(b, 'count', V()), send(b, 'get_contents', V()),
              send(b, 'get_partial_contents', 1, 5, V()),
              send(b, 'get_partial_contents', 5, 5, V()),
              send(b, 'remove_num', A('kb'), V())]
        return r

    def two_primaries():
        icon = K.new_instance(m.lib, 'paragraph##scroll_bottom_icon')
        return [send(icon, 'code', 0, 0, c)
                for c in (V(), A('bottom_predicate'), A('scroll_bottom'), A('other'))]

    def version():
        return K.call_class_method(m, 'paragraph##paragraph_version', 'get_version', [V()])

    run('predicate_num_switch_icon create/3 + get_code/4', switch_icon)
    run('list_index_buffer battery', buffer)
    run('scroll_bottom_icon code/4', two_primaries)
    run('paragraph_version get_version/1', version)
    return out


def behave():
    """The compiled paragraph classes, alone in a library (so every class a
    call reaches is one this compiler produced), against paragraph.ptf
    alone: test_kl0's calls, then kl0's census of every method."""
    import kl0 as K
    ts, _failed = compiled_program('paragraph')
    mc = K.Machine(library(ts))
    hl = LB.Librarian()
    hl.load_held(pkgs=['paragraph'])
    mh = K.Machine(hl)
    calls = (behave_calls(mc), behave_calls(mh))
    # kl0's census of paragraph.ptf (every method of the classes free of
    # anything not loaded, called once with unbound arguments), and the
    # same calls on the compiled classes
    rh = {r[:3]: r[3:] for r in K.census(mh)}
    rc = {}
    for (cid, section, sel) in rh:
        name, n = sel.rsplit('/', 1)
        n = int(n)
        if cid not in mc.lib.templates:
            rc[(cid, section, sel)] = ('refused', 'class not compiled', '')
            continue
        mc.reset()
        try:
            co = mc.lib.build(cid)
            table = co.class_methods if section == 'class' else co.instance_methods
            if (name, n) not in table:
                why = [r[1] for r in mc.lib.templates[cid].refusals if r[0][:2] == (name, n)]
                raise K.Refusal('not compiled', why[0] if why else 'no method')
            recv = K.ClassRef(cid) if section == 'class' else K.make_instance(mc, cid)
            regs = [K.Var() for _ in range(n - 1)] + [recv]
            ok = any(True for _ in mc.solve_send(recv, name, regs))
            rc[(cid, section, sel)] = ('success' if ok else 'failure', '', '')
        except K.Refusal as e:
            rc[(cid, section, sel)] = ('refused', e.cause, e.detail)
        except K.Trapped as e:      # as kl0.census_row (F6 fifth milestone: illegal_input)
            rc[(cid, section, sel)] = ('exception', 'trap', repr(e.info))
        except K.Raised as e:
            rc[(cid, section, sel)] = ('exception', 'raise', repr(e.info))
        except K.StepLimit:
            rc[(cid, section, sel)] = ('step limit', '', '')
    cen = collections.Counter()
    rows = []
    for k in sorted(rh):
        c, h = rc[k], rh[k]
        if c[0] == h[0] and c[0] != 'refused':
            st = 'same outcome'
        elif c[0] == h[0]:
            st = 'both refused'
        elif c[0] == 'refused' and h[0] != 'refused':
            st = 'refused compiled only'
        elif h[0] == 'refused':
            st = 'refused held only'
        else:
            st = 'outcomes differ'
        cen[st] += 1
        rows.append((k, st, c, h))
    return dict(calls=calls, census=cen, rows=rows, templates=len(ts))


def main(argv):
    if argv and argv[0] == 'behave':
        r = behave()
        c, h = r['calls']
        for k in c:
            print('%s %s' % ('SAME   ' if c[k] == h[k] else 'DIFFER ', k))
            if c[k] != h[k]:
                print('    compiled %s\n    held     %s' % (c[k], h[k]))
        print('census (%d compiled classes, paragraph.ptf alone): %s' % (
            r['templates'], ', '.join('%s %d' % kv for kv in r['census'].most_common())))
        if '-v' in argv:
            for k, st, cc, hh in r['rows']:
                if st not in ('same outcome', 'both refused'):
                    print('  %s %s %s: compiled %s held %s' % (st, k[0], k[2], cc, hh))
        return 0
    if argv and argv[0] == 'compile':
        path = argv[1]
        pkg = argv[argv.index('--package') + 1] if '--package' in argv else 'user'
        with open(path, 'rb') as f:
            text, _enc = esplex.decode(f.read())
        defs, nerr = parse_text(text, path)
        ts, failed = compile_classes(defs, pkg)
        for t in ts:
            print(listing(t) if '--listing' in argv else '%s: %d predicates, %d refused' % (
                t.id, len([p for p in t.preds() if p is not None]), len(t.refusals)))
        for n, e in failed.items():
            print('CLASS REFUSED %s: %s' % (n, e))
        return 0
    if argv and argv[0] == 'check':
        progs = [a for a in argv[1:] if not a.startswith('--') and a in PROGRAMS] or ['paragraph']
        tsv = argv[argv.index('--tsv') + 1] if '--tsv' in argv else None
        allrows = []
        for p in progs:
            r = check(p)
            print(summary(p, r))
            allrows += [(p,) + row for row in r['rows']]
        if tsv:
            with open(tsv, 'w') as f:
                f.write('program\tclass\tpredicate\tclass_of_difference\tnote\n')
                for row in allrows:
                    f.write('\t'.join(row) + '\n')
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
