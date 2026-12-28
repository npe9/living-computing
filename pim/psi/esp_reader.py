#!/usr/bin/env python3
"""A reader of ESP terms from text (step 3l, route step B6).  OURS: SIMPOS's
reader (the one behind standard_input_file gett/2) is lost.  It reads the
held login files' clause syntax (shell.md §4.2.2) and nothing more:

  - atoms (`menu`, quoted `'kappa##kappa_tool'`), integers, strings
    ("..." -> 16-bit strings), variables (`_` and capitalised names);
  - `pkg##name` read as the term '##'(pkg, name) since the F6 tenth
    milestone (HELD: kwic-esp dtCompiler.esp:100-104; QUALIFIED_TERM);
    before, as ONE atom 'pkg##name' (INFERENCE: the library takes
    the class name as an atom, kl0 lib_class_named; the login files'
    menu items name classes this way);
  - lists [...] and [H|T]; vectors {a, b, ...};
  - compound terms f(a, b) as the vector {f, a, b}: KNOWN from held
    source, kwic-esp src/systems.esp:380-383 (`get_term_first(SV, First)
    :- stack_vector(SV, _), !, first(SV, First)` on a term gett/2 read)
    and dbUtil.esp:1437 (`sentence(_, _, Sentence) = Term`);
  - the infix operators the login files use: `:-` (1200, xfx), `,`
    (1000, xfy), `:=` (700, xfx); priorities as Prolog's (OURS);
  - `%` comments to the end of the line; a clause ends with `.` followed
    by white space or the end.

MENDELS's next gaps (owner decision 2026-11-30, "Do recommended"): a
negative integer `-N` (a `-` right before the digits) is one number
token.  KNOWN-PLAINTEXT: the held mendels/example1-3.save hold `(0,-1)`
(simpos_files.unparse reads them back byte for byte); the reader has no
infix `-`, so nothing read before reads differently.

read_terms(text) -> [term, ...] with kl0 terms (Atom, int, Str, Var,
Cons, Vec).  A syntax error raises ValueError.

MENDELS's create step drives (2026-11-28): `$` after an atom's first
letter is part of the atom (`test$p2` one atom).  INFERENCE: MENDELS
extern.esp testname/2 (:408-414) reads `"test$"` joined to the name typed
with string_to_term/2 and goes on only when that reads, so SIMPOS's reader
read it; the ESP manual's notation table (program-e.tex:237-239) names
lower-case-initial alphanumerics and gives `$$$$` as a symbolic atom, and
no system operator is `$` (:7816-7850), so the manual alone would not.

MENDELS (2026-11-27): the infix `::` (200, xfx, OURS priority; not an ESP
system operator), see INFIX.

Step 3o (2026-11-26), for the debugger's goals (standin/debugger.esp):
  - the prefix `:` of a method call, `:f(R, A, ...)` read as {':', {f, R,
    A, ...}}, and the prefix `#` of a class, `#c` as {'#', c} (ESP's
    surface syntax, PRINTED: TM-134 PDF p71 `:create(#process,Process).`;
    the term form OURS);
  - read_goal(K, text) -> (term, [(name, Var), ...]): one goal ended by
    `.`, with its named variables in the order they first appear (OURS).

MENDELS's operator pool (2026-11-30, handoff pim-2026-11-30b item 2):
read_terms(K, text, pool) with POOL a list of (Op, Type, Priority), as a
standard_input_file's operator pool holds them (standin/operator_pool.esp,
kl0.py input_terms), reads with those operators.  The held tables are
MENDELS's own (HELD-SOURCE): mdl_ckutil.esp:230-288 set_mdl_operator/1,
57 operators, which mdl_check.esp:65-67 ck_gett/4 adds to the .mdl file's
pool before `:gett(File, MDL, [], CVI)`, and mdl_input.esp:49-62 set_op/1,
which takes those, removes object, dec, body, junk, meth and adds them
again as fx 1180 / fy 1120 (54 operators) before read/3's gett/4 (the one
seed 75 reaches, phase.esp:67-75).  With a pool:
  - the operators are prefix (fx, fy), infix (xfx, xfy, yfx) and postfix
    (xf, yf), one name may hold one of each (`;` xfy and xf; `body`,
    `meth`, `junk` xfx and fx; `-` yfx and fx); the pool's entry wins over
    INFIX's for the same name and kind;
  - symbol-character atoms (`-->`, `=\\=`, `/`, ...) and the solo `;`, `!`
    are tokens; `|` is an infix operator outside a list's tail;
  - `-N` right after an operand is the infix `-` and N (INFERENCE: the
    Edinburgh rule; no held text has `a-1`);
  - an operator name read as an atom has the priority of its highest
    definition (OURS, close to ISO's), so `ports([]); body` reads `;` as
    postfix: `body` (1180) cannot be the right operand of `;` (1120);
  - the parse is the standard operator-precedence one, with backtracking
    between infix and postfix and between a prefix operator and an atom
    (OURS; INFERENCE that SIMPOS's reader parsed as DEC-10 Prolog's).
  The term shapes are KNOWN from held source: mdl_ckutil.esp:39-61
  mdl_to_division/3 takes `{Op, L, R}` for an infix and `{Op, A}` for a
  prefix term (`{object, {dec, Dv, _}}`, `{body, _, {meth, _}}`), and
  mdl_input.esp:121-180 set_data/4 takes object(';'({_,OM,IP,OP},Tail)),
  dec(Dec), ';'(fmethods(F),Tail), body(SubObj) under set_op/1's pool:
  what the three held mendels/example*.mdl read to with each pool
  (test_mendels_drive.py test_mdl_held_read).  The pool's default (before
  set_mdl_operator/1): since CHAL (IFS No.15, 2026-12-08) the ESP
  manual's system operators (SYSTEM_OPS below), under INFIX, under the
  pool's own.  Before, it was empty here (OURS).  SIMPOS's default is not
  held, but two held programs show it was not empty: MENDELS
  mdl_ckutil.esp:290-294 add_operator/4 falls back to remove_operator
  then add_operator; and CHAL reads its .cal files with a fresh
  standard_input_file's pool after adding only its own operators
  (translate.esp:60-61, add_op/1 :78-97: `:`, `::=`, `type`, `b_public`,
  `<->` ...), yet the held meeting.cal begins `:- public meeting1/0,
  meeting2/0.` and uses `/`, `\\/`, `=` and `->`, none of which CHAL
  adds.  INFERENCE: the default is the manual's table (PRINTED,
  program-e.tex:7816-7852, asm/simpos_census/esplex.py SYSTEM_TABLE),
  with the 700-level comparisons (`=`, `==`, `<` ...) the table leaves
  out (INFERENCE, DEC-10 Prolog's, as esplex reads the held source).
  An operator read as an atom right before `,`, `)`, `|`, `]` or `}`
  where its priority is too high (`f(public)`, `[mode, a]`) is the atom,
  of priority 0 (OURS, as DEC-10 Prolog reads it; before, an error): so
  the larger default only makes text read that did not.
Without a pool (the login files, the debugger, a standard_io_buffer
whose pool was never asked for) nothing changes.  Since 2026-12-01 (the
owner's decision, "Yes to both") a standard_io_buffer whose pool was
asked for reads with it too (psi/mendels_simpos.py read_one; HELD-SOURCE
extern.esp:99-102 adds `!`, `?`, `$`).  With a pool, a text that does
not read gives the terms before the error and the error
(read_terms(..., upto_error=True)): standard_input_file gett/2 fails
there (kl0.py input_terms; the owner's decision 2026-12-01, HELD-SOURCE
mdl_check.esp:65-76 ck_gett/4's second clause); without one it is
refused loudly as before.

The edit-the-expanded-object step (MENDELS, 2026-12-01): the end of the
input ends the last term as `.` would.  Before, such a clause was refused
("a clause without its end").  LABEL: INFERENCE.  HELD-SOURCE:
MENDELS top_down.esp:673-682 register_pro/2 writes a part's .save with
`:write(#c_pro_sys_j, [Disp_Type,X,Y,SaveL])` (cpro_sys.esp:28,
:195-196: putt/2, no `.`) and nothing after it, and top_down.esp:468-473
read_file/2 reads it back with `:read(#c_pro_sys_j, ...)` (cpro_sys.esp
:22, :103-105: gett/4); expand (top_down.esp:217-219) loads the .save
before the .mdl.  KNOWN-PLAINTEXT: the held mendels/example1-3.save end
`]]]`, no `.` (test_mendels_drive.py test_putt_save).  The rejected
alternative, gett/4 failing there, would make read_p/2 give end_of_file
(cpro_sys.esp:105), read_file/2 fail and expand fall to the .mdl: MENDELS
could never reload the layout it saved.  Where MENDELS wants a `.` it
writes one (field_tree.esp:658, :665; med_remake.esp:416-417).  A text
whose last clause does not read is refused (or, with a pool, ends the
terms) as before.
"""
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'asm', 'simpos_census'))
import esplex  # noqa: E402

TOKEN = re.compile(r'''
   (?P<ws>\s+|%[^\n]*)
 | (?P<str>"(?:[^"]|"")*")
 | (?P<qatom>'(?:[^']|'')*')
 | (?P<flt>-?\d+\.\d+(?:\^-?\d+|E[+-]?\d+)?)
 | (?P<num>-?\d+(?:'[0-9A-Za-z]+)?)
 | (?P<var>[A-Z_][A-Za-z0-9_]*)
 | (?P<atom>(?:[a-z]|<[0-9a-f]{4}>)(?:[A-Za-z0-9_$]|<[0-9a-f]{4}>)*(?:\#\#[A-Za-z_][A-Za-z0-9_]*)?
   # KNOV (IFS No.21, 2026-12-09): an atom of two-byte characters, as
   # simpos_fs.text_of writes each one (`<hhhh>`, its JIS cell: the form
   # espc.atom_text gives a compiled kanji atom), as a letter of a name.
   # KNOWN-PLAINTEXT: the held example A rf4.frm (`[リレー動作,設備端,
   # 系統状況]`), which fman.esp reads with gett/2;
   # INFERENCE that SIMPOS's reader takes a word of kanji as an atom
   # (TM-388's, Prolog's for a lower-case letter), and cells after a
   # lower-case start too (the held db.db `ab線1l`); before, a syntax error
   )
 | (?P<end>\.(?=\s|$))
 | (?P<op>:-|:=|::|\#\#)
 | (?P<pre>[:\#])
 | (?P<punct>[()\[\]{},|])
 # P5b step 3 (2026-12-02): a symbol-character atom standing alone, as
 # the ops-pool reader below reads one (without `.`, `:` and `#`, which
 # have their own tokens here).  The held psdpim SYSTEM.DIR/PIMM.CONFIG,
 # which the held pimmcsp##pseudo_csp_parameters reads term by term with
 # standard_input_file gett/2, writes the PE map with the atoms @ and *
 # (`pes([[@,@,@,@], ... [*,@,@,@], ...])`); INFERENCE that SIMPOS's
 # reader takes them as atoms (Prolog's rule; the ESP manual's notation
 # table, program-e.tex:237-239, does not settle it)
 # KWIC (IFS No.47, 2026-12-12): a symbol-character atom stops before a
 # two-byte cell (`<hhhh>`, the atom rule above), so `#品詞`, `::品詞`,
 # `/名詞` read as the operator and the kanji atom (HELD kwic-esp
 # standard.decl:8-25, which dtCompiler reads with gett/2); before, the
 # cell's `<` and `>` were read as symbol characters (an artifact of OURS
 # cell form, simpos_fs.text_of).  OURS.
 | (?P<sym>(?:[-+*/\\^>=~?@&$]|<(?![0-9a-f]{4}>))+)
''', re.X)

def number(v):
    """An integer token: `N`, `-N`, or with a radix `R'Digits` (P5b step 4,
    2026-12-02).  PRINTED: the ESP manual's notation table,
    ESPtex.tar.Z program-e.tex:250-251, "Described with radix ' numeric
    value. 2'1001 -> Binary 1001, 16'FF10 -> Hexadecimal FF10"; the held
    psdpim SYSTEM.DIR/PIMM.PARAM writes `16'15C00` (`(10 : 16'0200)`),
    which pimmcsp##pseudo_csp_parameters reads with gett/2.  Digits by
    Python's int(): 0-9, A-Z, a-z (the manual's Base#"string" row,
    program-e.tex:7113, gives the same set for bases 2-36).  A digit not
    in the radix raises ValueError, a syntax error as any other.

    P5b step 5 (2026-12-03): a radix value with bit 31 set and under 2^32
    is the 32-bit word, a negative integer (`16'E0000000` -> -0x20000000).
    INFERENCE from held use: PIMM.PARAM writes ihp as `16'E0000000` (an
    area address, area 14 << 28), and the held CSP splits it into bytes
    with blt 50 `and` (csp_pes_accessor prepare_load_data/4 @3c2-3d7),
    which takes a 32-bit word; kl0 reads a compiled integer cell ffffffff
    as -1 (const_cell), and shift_left into bit 31 gives the negative word
    alike."""
    if "'" not in v:
        return int(v)
    r, d = v.split("'", 1)
    sign = -1 if r.startswith('-') else 1
    base = int(r.lstrip('-'))
    if not 2 <= base <= 36:
        raise ValueError('reader: radix %d in %r' % (base, v))
    n = int(d, base)
    if 1 << 31 <= n < 1 << 32:
        n -= 1 << 32
    return sign * n


INFIX = {':-': (1200, 'xfx'), ',': (1000, 'xfy'), ':=': (700, 'xfx'),
         # MENDELS (2026-11-27): `Package::Module`, in the terms PIMOS's KL1
         # half writes for the ESP half (main.kl1's loaded_library(normal(
         # [mendel::example1, ...])), OBSERVED on the bridged run).  OURS:
         # the ESP manual's system operators (program-e.tex:7816-7850) have
         # no `::`, so SIMPOS's reader most likely did not read it; since
         # 2026-11-28 the run reaches it only with mendels.LOAD_ADAPTER off
         # (the adapter gives the ESP half loaded_library(normal), the
         # PIMOS V3.0 manual's answer).  Its priority OURS
         '::': (200, 'xfx')}


# P5b step 4 (2026-12-02): the infix `:`, read where a `:` token follows an
# operand (before, that was a syntax error, so no text read before reads
# differently; a `:` at the start of a term is still the method-call
# prefix).  PRINTED: the ESP manual's system operators,
# ESPtex.tar.Z program-e.tex:7848, `:` fy, xfx, 100.  The held
# psdpim SYSTEM.DIR/PIMM.PARAM writes `(mpqtb, (10 : 16'180))`; the CSP's
# own loader builds such pairs as {':', Tag, Value} (csp_micro_loader
# load_kl1/5 @20d-20f, `get r76, :`).
INFIX_PRE = {':': (100, 'xfx')}

# F6 tenth milestone (2026-12-12): an unquoted pkg##name reads as the term
# '##'(pkg, name) (Reader.primary; injection qualified_atom,
# tools/injections/kl0_f6_tenth.json, turns it off)
QUALIFIED_TERM = True


def tokens(text):
    i, out = 0, []
    while i < len(text):
        mt = TOKEN.match(text, i)
        if not mt:
            raise ValueError('reader: cannot read %r at %d' % (text[i:i + 20], i))
        i = mt.end()
        k = mt.lastgroup
        if k == 'ws':
            continue
        out.append((k, mt.group(k)))
    return out


class Reader:
    def __init__(self, K, toks):
        self.K, self.t, self.i, self.vars = K, toks, 0, {}

    def peek(self):
        return self.t[self.i] if self.i < len(self.t) else ('eof', None)

    def take(self, want=None):
        tok = self.peek()
        if want is not None and tok[1] != want:
            raise ValueError('reader: expected %r, got %r' % (want, tok))
        self.i += 1
        return tok

    def term(self, maxp):
        left, lp = self.primary(), 0
        while True:
            k, v = self.peek()
            if k == 'pre' and v in INFIX_PRE:
                p, typ = INFIX_PRE[v]
            elif k not in ('op', 'punct') or v not in INFIX:
                return left
            else:
                p, typ = INFIX[v]
            if p > maxp or lp >= p:
                return left
            self.take()
            right = self.term(p if typ == 'xfy' else p - 1)
            left, lp = self.K.Vec([self.K.Atom(v), left, right]), p

    def args(self, close):
        out = [self.term(999)]
        while self.peek()[1] == ',':
            self.take()
            out.append(self.term(999))
        self.take(close)
        return out

    def primary(self):
        K = self.K
        k, v = self.take()
        if k == 'num':
            return number(v)
        if k == 'flt':
            # GOG (IFS No.52, 2026-12-10): a floating-point number;
            # sme (IFS, 2026-12-27): PIMOS's own form with a signed
            # exponent, `5.666400E+0` (OBSERVED: written by its puttq), which
            # the held sm_topmenu.esp load/2 reads back with :gett/2.
            # PRINTED, the ESP manual's notation table, ESPtex.tar.Z
            # program-e.tex:256-258: `integer.decimal^exponent`
            # (`1.4142  -2.1`, `51.2^8`, `51.2^-4`); KNOWN-PLAINTEXT, the
            # held joseki.dat
            # (`[chkpot,[17,9,less,-99],0.2]`), which the held
            # JOSEKI_BOARD.ESP reads with gett/2.  Single precision as
            # kl0 Flt (INFERENCE there); before, a syntax error
            # `5.833333E+1` (examds, IFS No.67, 2026-12-27: mdl_data>packet.mdl,
            # HELD, the learning module's own result file); before, a syntax
            # error at the E
            return K.Flt.of(float(v.replace('^', 'e')))
        if k == 'str':
            s = K.Str('')
            s.text = v[1:-1].replace('""', '"')
            return s
        if k == 'var':
            if v == '_':
                return K.Var()
            return self.vars.setdefault(v, K.Var())
        if k in ('atom', 'qatom', 'sym'):
            name = v[1:-1].replace("''", "'") if k == 'qatom' else v
            if self.peek()[1] == '(':
                self.take()
                return K.Vec([K.Atom(name)] + self.args(')'))
            if QUALIFIED_TERM and k == 'atom' and '##' in name:
                # F6 tenth milestone, KWIC's question 1 (2026-12-12): an
                # unquoted `pkg##name` reads as the term '##'(pkg, name).
                # HELD: kwic-esp dtCompiler get_ClassName/2 (dtCompiler.esp:
                # 100-104) unifies the read yourei.constant entry
                # `declaration_class(db29s##declaration_table)` with
                # `P ## C`; the held Librarian copy builds '##'(P, N)
                # (ds_bep.esp:2732).  A quoted 'pkg##name' stays one atom.
                # The class lookups take both forms (kl0 class_atom_name)
                p, n = name.split('##', 1)
                return K.Vec([K.Atom('##'), K.Atom(p), K.Atom(n)])
            return K.Atom(name)
        if k == 'pre' and v == ':':
            # step 3o: a method call; the selector and its arguments
            k2, v2 = self.take()
            if k2 != 'atom' or self.peek()[1] != '(':
                raise ValueError('reader: a method call without its arguments at %r' % (v2,))
            self.take()
            return K.Vec([K.Atom(':'), K.Vec([K.Atom(v2)] + self.args(')'))])
        if k == 'pre' and v == '#':
            # step 3o: a class
            k2, v2 = self.take()
            if k2 not in ('atom', 'qatom'):
                raise ValueError('reader: # without a class name at %r' % (v2,))
            name = v2[1:-1].replace("''", "'") if k2 == 'qatom' else v2
            return K.Vec([K.Atom('#'), K.Atom(name)])
        if v == '(':
            t = self.term(1200)
            self.take(')')
            return t
        if v == '{':
            if self.peek()[1] == '}':
                # `{}`: the empty vector, as espc compiles it in a body
                # (pmi b0, kl0_opcodes.tsv).  INFERENCE for the reader
                # (2026-12-15, HELD USE cil cil_pst.spec:245 `mk_pst({},
                # x(_,_)):-!.`); before, `unexpected '}'`
                self.take()
                return K.Vec([])
            return K.Vec(self.args('}'))
        if v == '[':
            if self.peek()[1] == ']':
                self.take()
                return K.NIL
            items = [self.term(999)]
            while self.peek()[1] == ',':
                self.take()
                items.append(self.term(999))
            tail = K.NIL
            if self.peek()[1] == '|':
                self.take()
                tail = self.term(999)
            self.take(']')
            for x in reversed(items):
                tail = K.Cons(x, tail)
            return tail
        raise ValueError('reader: unexpected %r' % (v,))


# -- with an operator pool (module doc, MENDELS's operator pool) ------------

# DESQ (IFS No.64, 2026-12-27): a float with an exponent written `E+3`:
# desq's ESP half reads its KL1 solver's answers with gett/2, which hold
# 4.861608E+2 (HELD-SOURCE call_to_kl1.esp convert_string_to_term/2;
# newfloatToReal.esp's comment `2.3E+3`); before, a syntax error
TOKEN_OPS = re.compile(r'''
   (?P<ws>\s+|%[^\n]*)
 | (?P<str>"(?:[^"]|"")*")
 | (?P<qatom>'(?:[^']|'')*')
 | (?P<flt>-?\d+\.\d+(?:\^-?\d+|[eE][+-]?\d+)?)
 | (?P<num>-?\d+(?:'[0-9A-Za-z]+)?)
 | (?P<var>[A-Z_][A-Za-z0-9_]*)
 | (?P<atom>(?:[a-z]|<[0-9a-f]{4}>)(?:[A-Za-z0-9_$]|<[0-9a-f]{4}>)*(?:\#\#[A-Za-z_][A-Za-z0-9_]*)?
   # KNOV (IFS No.21, 2026-12-09): an atom of two-byte characters, as
   # simpos_fs.text_of writes each one (`<hhhh>`, its JIS cell: the form
   # espc.atom_text gives a compiled kanji atom), as a letter of a name.
   # KNOWN-PLAINTEXT: the held example A rf4.frm (`[リレー動作,設備端,
   # 系統状況]`), which fman.esp reads with gett/2;
   # INFERENCE that SIMPOS's reader takes a word of kanji as an atom
   # (TM-388's, Prolog's for a lower-case letter), and cells after a
   # lower-case start too (the held db.db `ab線1l`); before, a syntax error
   )
 | (?P<end>\.(?=\s|$))
 # KWIC (IFS No.47, 2026-12-12): a symbol-character atom stops before a
 # two-byte cell (`<hhhh>`, the atom rule above), so `#品詞`, `::品詞`,
 # `/名詞` read as the operator and the kanji atom (HELD kwic-esp
 # standard.decl:8-25, which dtCompiler reads with gett/2); before, the
 # cell's `<` and `>` were read as symbol characters (an artifact of OURS
 # cell form, simpos_fs.text_of).  OURS.
 # CIL (IFS No.40, 2026-12-15): the backquote is a symbol character, so
 # the macro-suppression operators ` and `` (PRINTED, ESP manual
 # program-e.tex:7771-7779 "Macro development is suppressed in two
 # levels", and the system table's ('`', fx, 999), esplex SYSTEM_TABLE)
 # read as operators: the held SPEC sources the SPEC compiler reads with
 # gett/4 use them (cil cil_dcg.spec:99-100 `convert_or(_,true,
 # `(S0=S1),S0,S1)`); before, a syntax error.  INFERENCE (that ` groups
 # with the other symbol characters: `` is one operator)
 | (?P<sym>(?:[-+*/\\^>=~:.?@\#&$`]|<(?![0-9a-f]{4}>))+|[;!])
 | (?P<punct>[()\[\]{},|])
''', re.X)

PREFIX_TYPES, INFIX_TYPES, POSTFIX_TYPES = ('fx', 'fy'), ('xfx', 'xfy', 'yfx'), ('xf', 'yf')


CELL = re.compile(r'<[0-9a-f]{4}>')


def tokens_ops(text, ends=None, ops=()):
    """tokens of TEXT read with an operator pool: symbol-character atoms
    are tokens, and `-N` after an operand is `-` and N (module doc).
    ENDS, a list, gets each token's end offset in TEXT (CIL 2026-12-15:
    psi/mendels_simpos.py read_one finds the text after a term by them;
    before, it matched the text again token by token, one short for each
    `-N` split here, and the next clause lost its first token: HELD cil
    cil_tst.spec `same_vector(N-1, X, Y).` then `same_vector(-1,_,_)`).
    OPS (the MENDELS formula step, 2026-12-27), op_table's names: a
    two-byte cell that is itself an operator there is a token alone, not a
    letter of a name.  SCREENSHOT, FGCS'92 demo 18 (92jDEMO18.pdf p4, the
    TSL window's constraint pane): `¬append_datas∪init_act`,
    text that MENDELS reads back with the TSL buffer (tsl_input.esp:785
    string_to_term/3); before, one atom"""
    i, out = 0, []
    if ends is None:
        ends = []
    while i < len(text):
        mt = TOKEN_OPS.match(text, i)
        if not mt:
            raise ValueError('reader: cannot read %r at %d' % (text[i:i + 20], i))
        spaced = i > 0 and text[i - 1].isspace()
        i = mt.end()
        k = mt.lastgroup
        if k == 'ws':
            continue
        v = mt.group(k)
        if k == 'atom' and ops and '<' in v:
            c = next((c for c in CELL.finditer(v) if c.group() in ops), None)
            if c is not None:
                v = v[:c.start()] or c.group()
                i = mt.start() + len(v)
        if k == 'punct' and v == '(' and spaced:
            # a `(` after white space (OpReader.primary_p: a prefix
            # operator's argument, not its argument list)
            k = 'lpar'
        if (k in ('num', 'flt') and v.startswith('-') and out
                and (out[-1][0] in ('atom', 'qatom', 'var', 'num', 'flt', 'str')
                     or out[-1][1] in (')', ']', '}'))):
            out.append(('sym', '-'))
            ends.append(i)
            v = v[1:]
        out.append((k, v))
        ends.append(i)
    return out


# a pool's default (module doc, "The pool's default"): the system
# operators, (name, type, priority) as esplex.SYSTEM_TABLE
SYSTEM_OPS = list(esplex.SYSTEM_TABLE)
# (CIL, 2026-12-15: `` is not added.  The SPEC sources write it only as
# ``(Term), a functional term (OpReader.primary_p), and the class terms
# written back for espc then keep the functional form, which espc reads
# as its one `` (psi/cil.py unsuppress))


def kind_of(typ):
    return ('prefix' if typ in PREFIX_TYPES else 'infix' if typ in INFIX_TYPES
            else 'postfix' if typ in POSTFIX_TYPES else None)


def op_table(pool):
    """{name: {'prefix'|'infix'|'postfix': (priority, type)}} of POOL
    [(Op, Type, Priority), ...], newest first, over INFIX, over SYSTEM_OPS
    (module doc)"""
    ops = {}
    for name, typ, p in SYSTEM_OPS:
        ops.setdefault(name, {})[kind_of(typ)] = (p, typ)
    for name, (p, typ) in INFIX.items():
        ops.setdefault(name, {})['infix'] = (p, typ)
    seen = set()
    for name, typ, p in pool:
        kind = ('prefix' if typ in PREFIX_TYPES else 'infix' if typ in INFIX_TYPES
                else 'postfix' if typ in POSTFIX_TYPES else None)
        if kind is None:
            raise ValueError('reader: operator %r of type %r' % (name, typ))
        if (name, kind) in seen:
            continue
        seen.add((name, kind))
        ops.setdefault(name, {})[kind] = (p, typ)
    return ops


class OpReader(Reader):
    """The reader with an operator table (module doc): the standard
    operator-precedence parse, OURS"""
    START = ('num', 'flt', 'str', 'qatom', 'var', 'atom', 'sym')

    def __init__(self, K, toks, ops):
        Reader.__init__(self, K, toks)
        self.ops = ops

    def op(self, tok, kind):
        k, v = tok
        if k not in ('atom', 'sym', 'punct'):
            return None
        return self.ops.get(v, {}).get(kind)

    def term(self, maxp):
        return self.parse(maxp)[0]

    def parse(self, maxp):
        left, lp = self.primary_p(maxp)
        while True:
            tok = self.peek()
            inf, post = self.op(tok, 'infix'), self.op(tok, 'postfix')
            done = False
            if inf is not None:
                p, typ = inf
                lmax = p if typ[0] == 'y' else p - 1
                rmax = p if typ[-1] == 'y' else p - 1
                if p <= maxp and lp <= lmax:
                    save = self.i
                    self.take()
                    try:
                        right = self.parse(rmax)[0]
                        left, lp, done = self.K.Vec([self.K.Atom(tok[1]), left, right]), p, True
                    except ValueError:
                        self.i = save
            if not done and post is not None:
                p, typ = post
                lmax = p if typ[0] == 'y' else p - 1
                if p <= maxp and lp <= lmax:
                    self.take()
                    left, lp, done = self.K.Vec([self.K.Atom(tok[1]), left]), p, True
            if not done:
                return left, lp

    def can_start(self, tok):
        k, v = tok
        return k in self.START or v in ('(', '[', '{')

    def primary_p(self, maxp):
        K = self.K
        k, v = self.peek()
        if k in ('atom', 'sym') and v in self.ops:
            defs = self.ops[v]
            nxt = self.t[self.i + 1] if self.i + 1 < len(self.t) else ('eof', None)
            # PAPYRUS (IFS No.23, 2026-12-10): a prefix operator, white
            # space, then `(` is the operator applied to a bracketed term,
            # not a functional term: KNOWN-PLAINTEXT the held demo/TYPE/
            # *.def files (`define (=>):prop->prop->prop.`), which the held
            # papyrus##definition_compiler reads with gett/2 and takes only
            # as define(L:R) (demo/DATA_BASE/compile.esp.1:427-475); before,
            # `(define(=>)):(...)`.  INFERENCE (Prolog's rule) that SIMPOS's
            # reader made the difference; with no space, or for a name that
            # is not a prefix operator, a functional term as before
            if k == 'atom' and nxt[1] == '(' and not (nxt[0] == 'lpar' and 'prefix' in defs):
                return Reader.primary(self), 0
            # CIL (IFS No.40, 2026-12-15): a symbol-character operator
            # then `(` with no space is a functional term, as a name is:
            # HELD cil cil_pst.spec:735-736 `Y = ^(`(X - Z),_)` (^ only
            # infix, xfy 200) and cil_tst.spec `@@(Pst,Type)`, `<=(Type,
            # PstVector)`, which the SPEC compiler reads with gett/4.
            # INFERENCE (Prolog's rule, as for a name above); before, a
            # syntax error, and a prefix one applied to the bracketed term
            # (the same term for one argument)
            if k == 'sym' and nxt == ('punct', '('):
                return Reader.primary(self), 0
            pre = defs.get('prefix')
            if pre is not None and pre[0] <= maxp and self.can_start(nxt):
                p, typ = pre
                save = self.i
                self.take()
                try:
                    arg = self.parse(p if typ == 'fy' else p - 1)[0]
                    return K.Vec([K.Atom(v), arg]), p
                except ValueError:
                    self.i = save
            # the operator as an atom: its highest priority (module doc),
            # or 0 right before a terminator where that is too high
            ap = max(d[0] for d in defs.values())
            if ap > maxp and nxt[0] == 'punct' and nxt[1] in (',', ')', '|', ']', '}'):
                ap = 0
            if ap > maxp:
                raise ValueError('reader: operator %r as an atom where %d is the most' % (v, maxp))
            self.take()
            return K.Atom(v), ap
        if k == 'sym' and (self.t[self.i + 1] if self.i + 1 < len(self.t) else None) != ('punct', '('):
            # (a symbol name then `(` with no space: a functional term,
            # Reader.primary; CIL 2026-12-15, as above)
            self.take()
            return K.Atom(v), 0
        return Reader.primary(self), 0


# The Librarian step (recreation plan L2, 2026-12-02): a class definition
# in a source file, read as ONE term.  The HELD COPY of the SIMPOS 6.1
# Librarian reads a source file with standard_input_file gett/2 and takes
# a class as the two-element vector {class, {has, Name, Body}}: cil
# ds_bep.esp:2838-2843 auto_load_macro/4 (`stack_vector(Def,2),
# first(Def,F), F == (class), second(Def,(Name has D))`), :2693
# analize_term(class(Def0), ...).  KNOWN from held source: cil's own back
# end builds the same shape, ds_bep.esp:1335 ``((class Class_name has
# Body))`, Body joined with the operators `instance` and `local`
# (:1342-1343).  OURS: the Body here is the definition's whole TEXT, a
# string from `class` to `end.` inclusive, not the operator term SIMPOS's
# reader built (the expander and the template maker that read it are lost
# and stood in by psi/librarian_simpos.py, which hands the text to espc).
# A text with no line starting `class` reads exactly as before.
CLASS_START = re.compile(r'(?m)^[ \t]*class[ \t\n]')
# The name may be a quoted atom (EUODHILOS, IFS No.28, 2026-12-10: its
# parser generator writes `class 'pred_parser' has` and catalogues the
# file, BUP/bup.esp:383 make_class_file_name/5 quotes the name;
# INFERENCE, the atom's quoted form; before, the class was not found and
# the text did not read)
# Two-byte characters are letters of the name, as in TOKEN's atom rule
# (cbcdss, IFS No.69, 2026-12-27: function.esp creClass/3 writes a class
# named by a function, `class エアコンの... has`, into a buffer and
# catalogues it; before, gett/2 failed without a word)
CLASS_HEAD = re.compile(r"class\s+(?:((?:[a-z]|<[0-9a-f]{4}>)(?:[A-Za-z0-9_]|<[0-9a-f]{4}>)*)"
                        r"|'((?:[^']|'')+)')\s+has\b")


def class_segments(text):
    """TEXT split into [('text', s) | ('class', name, s)], in order: each
    class definition `class NAME has ... end.` found at the start of a
    clause, outside comments, strings and quoted atoms."""
    out, i, start, n = [], 0, 0, len(text)
    at_clause = True
    while i < n:
        c = text[i]
        if c == '%':
            j = text.find('\n', i)
            i = n if j < 0 else j
            continue
        if c == '"' or (c == "'" and not (i and text[i - 1].isdigit())):
            j = i + 1
            while j < n:
                if text[j] == c:
                    if text[j + 1:j + 2] == c:
                        j += 2
                        continue
                    break
                j += 1
            i, at_clause = j + 1, False
            continue
        if at_clause and c.isalpha():
            mt = CLASS_HEAD.match(text, i)
            if mt:
                end = class_end(text, mt.end())
                if text[start:i].strip():
                    out.append(('text', text[start:i]))
                out.append(('class', mt.group(1) or mt.group(2).replace("''", "'"), text[i:end]))
                i = start = end
                continue
        if c == '.' and (i + 1 == n or text[i + 1].isspace()):
            at_clause = True
        elif not c.isspace():
            at_clause = False
        i += 1
    if text[start:].strip():
        out.append(('text', text[start:]))
    return out


def class_end(text, i):
    """The index after the `end.` that closes a class body started at I
    (the word `end`, then `.` and white space or the end of the text,
    outside comments, strings and quoted atoms)."""
    n = len(text)
    while i < n:
        c = text[i]
        if c == '%':
            j = text.find('\n', i)
            i = n if j < 0 else j
            continue
        if c == '"' or (c == "'" and not (i and text[i - 1].isdigit())):
            j = i + 1
            while j < n and not (text[j] == c and text[j + 1:j + 2] != c):
                j += 2 if text[j] == c else 1
            i = j + 1
            continue
        if text.startswith('end', i) and (i == 0 or not (text[i - 1].isalnum() or text[i - 1] == '_')):
            j = i + 3
            while j < n and text[j] in ' \t\n':
                j += 1
            if j < n and text[j] == '.' and (j + 1 == n or text[j + 1].isspace()):
                return j + 1
        i += 1
    raise ValueError('reader: class definition without its end.')


def class_term(K, name, src):
    """{class, {has, Name, Text}} (see CLASS_START)."""
    body = K.Str('')
    body.set_codes(text_codes(K, src))
    return K.Vec([K.Atom('class'), K.Vec([K.Atom('has'), K.Atom(name), body])])


# HELD COPY cil ds_bep.esp:2618-2628 init_op_pool/2: the operators the
# held catalogue adds to a source file's pool before reading it
CATALOGUE_OPS = [('macro_bank', 'fx', 1180), ('with_macro', 'xfx', 1140), ('==>', 'xfx', 1099),
                 ('==>', 'xf', 1099), ('with', 'fx', 1098), ('with', 'yfx', 1098)]


def operator_preamble(pool):
    """The operators of POOL ([(Op, Type, Priority), ...] newest first, or
    None) as ESP declarations `add_operator('Op',Type,Priority).`, oldest
    first, one a line, for the head of a class segment's Text.  OURS (the
    file manipulator and Librarian step, 2026-12-10): a class read after a
    file's own add_operator/3 terms (the held catalogue adds each to its
    operator pool, cil ds_bep.esp special_term/4) keeps them with its
    text, so the Librarian's template, made from the text alone, reads
    the class as the reader did (CHAL's bool.esp, alg.esp, long.esp).  An
    empty pool or none adds nothing, and the operators every reader has
    are left out: SYSTEM_OPS and the six the held catalogue puts in each
    file's pool first (CATALOGUE_OPS)."""
    if not pool:
        return ''
    system = {(op, str(typ), p) for op, typ, p in SYSTEM_OPS + CATALOGUE_OPS}
    return ''.join("add_operator('%s',%s,%d).\n" % (op.replace("'", "''"), typ, p)
                   for op, typ, p in reversed(pool) if (op, str(typ), p) not in system)


def text_codes(K, s):
    """The 16-bit codes of an ASCII text, newline 0x000a (as a SIMPOS text
    file, psi/simpos_fs.py codes_of)."""
    out = []
    for k, ln in enumerate(s.split('\n')):
        if k:
            out.append(0x0a)
        out += K.Str(ln).codes()
    return out


def read_terms(K, text, pool=None, upto_error=False, var_names=None):
    """POOL: None, or [(Op, Type, Priority), ...] (module doc).
    UPTO_ERROR (the owner's decision, 2026-12-01, kl0.py input_terms):
    -> (the terms before the first one that does not read, the error or
    None) instead of raising ValueError.
    VAR_NAMES (the MENDELS port step, 2026-12-04; kl0.py input_gett4): a
    list given one {name: Var} per term read, the term's named variables
    in the order first read ({} for a class segment's term)"""
    if CLASS_START.search(text):
        try:
            segs = class_segments(text)
        except ValueError as e:
            if not upto_error:
                raise
            return [], str(e)
        if any(sg[0] == 'class' for sg in segs):
            out = []
            for sg in segs:
                if sg[0] == 'class':
                    out.append(class_term(K, sg[1], operator_preamble(pool) + sg[2]))
                    if var_names is not None:
                        var_names.append({})
                    continue
                got = read_terms(K, sg[1], pool, upto_error, var_names)
                if upto_error:
                    out += got[0]
                    if got[1] is not None:
                        return out, got[1]
                else:
                    out += got
            return (out, None) if upto_error else out
    try:
        ops = None if pool is None else op_table(pool)
        toks = tokens(text) if ops is None else tokens_ops(text, ops=ops)
    except ValueError as e:
        if not upto_error:
            raise
        return [], str(e)
    out, i = [], 0
    while i < len(toks):
        j = i
        while j < len(toks) and toks[j][0] != 'end':
            j += 1
        try:
            # a last clause ended by the end of input is read (module doc,
            # "The edit-the-expanded-object step"); a clause that does not
            # read there is still refused, as any other
            r = Reader(K, toks[i:j]) if ops is None else OpReader(K, toks[i:j], ops)
            t = r.term(1200)
            if r.i != len(r.t):
                raise ValueError('reader: trailing %r' % (r.t[r.i:],))
        except ValueError as e:
            if not upto_error:
                raise
            return out, str(e)
        out.append(t)
        if var_names is not None:
            var_names.append(dict(r.vars))
        i = j + 1
    return (out, None) if upto_error else out


def read_goal(K, text):
    """Step 3o (OURS): the one goal of TEXT, ended by `.` -> (term,
    [(name, Var), ...]) with the named variables in order of first
    appearance.  A syntax error, no end or more than one goal raises
    ValueError."""
    toks = tokens(text)
    if not toks or toks[-1][0] != 'end' or any(k == 'end' for k, _ in toks[:-1]):
        raise ValueError('reader: a goal is one term ended by .')
    r = Reader(K, toks[:-1])
    t = r.term(1200)
    if r.i != len(r.t):
        raise ValueError('reader: trailing %r' % (r.t[r.i:],))
    return t, list(r.vars.items())
