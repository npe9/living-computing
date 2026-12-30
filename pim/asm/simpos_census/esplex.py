"""ESP/KL0 tokenizer and operator-precedence term reader.

Operators: the ESP manual's table of system operators (ESPtex
program-e.tex, "System operators", lines ~7816-7852 of the held TeX),
plus the 700-level comparison/unification operators that table leaves
out (=, \\=, ==, \\==, <, >, =<, >=, =:=, =\\=, :=, is), as in DEC-10
Prolog.  Terms are tuples:
  ('var', name)  ('atom', name)  ('num', text)  ('str', text)
  ('cmp', name, [args])  ('list', [items], tail-or-None)  ('brace', term)
Each term also carries a line number: (kind, ..., line) is avoided;
instead nodes are lists [kind, payload..., line]."""
import re

SYMCH = set('+-*/\\^<>=~:.?@#&$`')
SOLO = set('!;,|')
PUNCT = set('()[]{}')

# name -> (prefix (type, prio) or None, infix (type, prio) or None, postfix)
OPS = {}


def op(name, typ, prio):
    pre, inf, post = OPS.get(name, (None, None, None))
    if typ in ('fx', 'fy'):
        pre = (typ, prio)
    elif typ in ('xf', 'yf'):
        post = (typ, prio)
    else:
        inf = (typ, prio)
    OPS[name] = (pre, inf, post)


# the system operators (name, type, priority): the manual's table, then the
# 700-level ones it leaves out (see the module doc); psi/esp_reader.py
# seeds an operator pool's default from it (CHAL, 2026-12-08)
SYSTEM_TABLE = [
        ('class', 'fx', 1180), ('has', 'xfx', 1160), ('instance', 'fx', 1155),
        ('instance', 'xfx', 1155), ('local', 'fx', 1154), (';', 'xfy', 1150),
        (';', 'xf', 1150), ('|', 'xfx', 1150), ('with_macro', 'xfx', 1140),
        ('before', 'fx', 1140), ('after', 'fx', 1140), ('nature', 'fx', 1120),
        ('component', 'fx', 1120), ('attribute', 'fx', 1120), (':-', 'fx', 1100),
        (':-', 'xfx', 1100), ('?-', 'fx', 1100), ('-->', 'xfx', 1100),
        ('=>', 'xfx', 1099), ('==>', 'xfx', 1099), ('when', 'yfx', 1098),
        ('where', 'yfx', 1098), ('with', 'fx', 1098), ('with', 'yfx', 1098),
        ('by', 'fx', 1098), ('by', 'yfx', 1098), ('mode', 'fx', 1080),
        ('public', 'fx', 1080), ('->', 'xfy', 1040), (',', 'xfy', 1000),
        ('`', 'fx', 999), ('spy', 'fy', 900), ('cspy', 'fy', 900),
        ('nospy', 'fy', 900), ('\\+', 'fy', 900), ('=..', 'xfx', 700),
        ('@<', 'xfx', 700), ('@>', 'xfx', 700), ('@=<', 'xfx', 700),
        ('@>=', 'xfx', 700), ('+', 'yfx', 500), ('+', 'fx', 500),
        ('-', 'yfx', 500), ('-', 'fx', 500), ('/\\', 'yfx', 500),
        ('\\/', 'yfx', 500), ('xor', 'yfx', 500), ('*', 'yfx', 400),
        ('/', 'yfx', 400), ('<<', 'yfx', 400), ('>>', 'yfx', 400),
        ('div', 'yfx', 400), ('mod', 'xfx', 400), ('^', 'xfy', 200),
        ('!', 'yfx', 200), (':', 'fy', 100), (':', 'xfx', 100),
        ('#', 'fy', 90), ('#', 'xfx', 90), ('##', 'xfx', 50),
        # not in the manual's table (standard Prolog):
        ('=', 'xfx', 700), ('\\=', 'xfx', 700), ('==', 'xfx', 700),
        ('\\==', 'xfx', 700), ('<', 'xfx', 700), ('>', 'xfx', 700),
        ('=<', 'xfx', 700), ('>=', 'xfx', 700), ('=:=', 'xfx', 700),
        ('=\\=', 'xfx', 700), (':=', 'xfx', 700), ('is', 'xfx', 700),
        ('\\', 'fy', 200), ('//', 'yfx', 400), ('rem', 'yfx', 400)]
# where the manual's table ends in SYSTEM_TABLE (the rest: standard Prolog)
MANUAL_ROWS = [i for i, r in enumerate(SYSTEM_TABLE) if r == ('##', 'xfx', 50)][0] + 1
for n, t, p in SYSTEM_TABLE:
    op(n, t, p)
# `local` infix, for reading a class written as a term: KWIC (IFS No.47,
# 2026-12-12) builds class texts as terms, ``((class C has M local L))
# (kwic-esp src/dbDM.esp:815, :949, :1087, dtCompiler.esp:158, HELD).
# The manual's table row reads "local | fx, | 1154" with the second type
# cut (program-e.tex:7830; `instance` above it is "fx,xfx"): INFERENCE
# that it is xfx, from that row and the held use.  For the compiler's
# reader only: SYSTEM_TABLE (psi/esp_reader.py's operator pools) is the
# table as printed
op('local', 'xfx', 1154)

SYMOPS = []
BASE_OPS = None


def refresh():
    SYMOPS[:] = sorted((k for k in OPS if k and all(c in SYMCH for c in k)), key=len, reverse=True)


def reset_ops():
    """Back to the system operator table (call once per file)."""
    global BASE_OPS
    if BASE_OPS is None:
        BASE_OPS = dict(OPS)
    OPS.clear()
    OPS.update(BASE_OPS)
    refresh()


def remove_op(name, typ):
    pre, inf, post = OPS.get(name, (None, None, None))
    if typ in ('fx', 'fy'):
        pre = None
    elif typ in ('xf', 'yf'):
        post = None
    else:
        inf = None
    if pre or inf or post:
        OPS[name] = (pre, inf, post)
    else:
        OPS.pop(name, None)


refresh()


PUA_USER = 0xE800               # a user's own code 0x01xx, 0x02xx (jis_decode)
PUA_7E = 0xE000                 # JIS row 0x7E as U+E000 + low byte (jis_decode)


def jis_decode(raw):
    """Tolerant ISO-2022-JP: ESC ( B/J/H = ASCII, ESC $ @/B = JIS X 0208
    (each pair via EUC-JP; an unmapped pair, e.g. NEC row 13, becomes
    U+3013), ESC ( I = katakana; stray bytes >= 0x80 become U+3013.
    Newlines are kept, so line numbers are those of the file."""
    out, i, n, mode, bad = [], 0, len(raw), 'a', 0
    while i < n:
        b = raw[i]
        if b == 0x1b and i + 2 < n:
            s = raw[i + 1:i + 3]
            if s in (b'(B', b'(J', b'(H'):
                mode = 'a'; i += 3; continue
            if s in (b'$@', b'$B'):
                mode = 'k'; i += 3; continue
            if s == b'(I':
                mode = 'h'; i += 3; continue
            if s == b'$(' and i + 3 < n:
                mode = 'k'; i += 4; continue
        if b in (0x0a, 0x0d):
            out.append(chr(b)); i += 1
            continue
        if mode == 'k' and raw[i:i + 2] == b'~~':
            # DESQ (IFS No.64, 2026-12-26): 0x7E7E, the last cell of the
            # code and in no character set, is layout, a full-width blank:
            # the held desq predic.esp:2119 has four of them between a
            # goal's `)` and its `,` in a clause the PSI compiled
            # (INFERENCE: an editor's fill; the only four in the held ESP
            # files, MEASURED); before, they ended the clause's term and
            # it was dropped with the 34 that call it
            out.append('\u3000'); i += 2
            continue
        if mode == 'k' and b in (1, 2) and i + 1 < n:
            # EUODHILOS (IFS No.28, 2026-12-27): a pair whose first byte is
            # 1 or 2 is a character its author made with the pattern editor
            # (README), a 16-bit code 0x01xx / 0x02xx of the held Font/
            # font.font: CALC/calc.esp:658-666 `operator(#"\x01\x04",10,unary,
            # not)`, 0x0100 and, 0x0101 or, 0x0102 imp, each the font's glyph
            # for it.  Carried as a private-use character (OURS), which
            # psi/espc.py jis_code maps back; before, two control bytes and
            # the class's tables were refused
            out.append(chr(PUA_USER + (b << 8 | raw[i + 1]))); i += 2
            continue
        if mode == 'k' and 0x21 <= b < 0x7f and i + 1 < n and 0x21 <= raw[i + 1] < 0x7f:
            try:
                out.append(bytes([b | 0x80, raw[i + 1] | 0x80]).decode('euc_jp'))
            except UnicodeDecodeError:
                out.append('〓'); bad += 1
            i += 2
            continue
        if mode == 'h' and 0x21 <= b < 0x60:
            out.append(chr(0xff61 + b - 0x21)); i += 1
            continue
        if b == 0xfe and mode == 'a' and i + 1 < n and 0x21 <= raw[i + 1] < 0x7f:
            # GOG (gog-esp DISPPBMS.esp:80-90, 2026-12-10): 0xFE and a
            # printing ASCII byte, outside ESC $, is one character, the
            # PSI's 16-bit code 0x7Exx (JIS row 94, a user-defined row;
            # the high byte written with bit 7 set).  Read before as U+3013
            # and an ASCII byte, `#"\xfe""` ran a string past its clause.
            # INFERENCE (the files' own comments pair these codes with
            # the box-drawing row, DISPPBMS.esp:88-90); carried as the
            # private-use character U+E000 + the low byte (OURS), which
            # psi/espc.py jis_code maps back to 0x7Exx
            out.append(chr(PUA_7E + raw[i + 1])); i += 2
            continue
        if b >= 0x80:
            out.append('〓'); bad += 1
        else:
            out.append(chr(b))
        i += 1
    return ''.join(out), bad


# sme (IFS No.32, 2026-12-27): JIS rows 0x29-0x2f, in no JIS X 0208 table
# but in the PSI's own fonts (rows 0x2b-0x2e: psi/fonts/README.md, the held
# grape_16.font), written in an EUC file as any other row: sm_image.esp:273
# `{"\\xab\\xa3",common,up,_}` is the code 0x2b23, an arrow up.  Python's
# euc_jp refuses the pair, and with it the whole file fell to latin-1 (sme:
# 34 predicates refused).  Carried as private-use characters (OURS), which
# psi/espc.py jis_code maps back
PUA_ROWS = 0xE100
ROWS = range(0x29, 0x30)
PUA_2B = PUA_ROWS + (0x2b - ROWS[0]) * 0x80      # row 0x2B's first (sjis_decode)


def euc_rows(raw):
    """RAW decoded as EUC-JP with the rows ROWS allowed; UnicodeDecodeError
    as the codec's for anything else it does not know"""
    out, at = [], 0
    while True:
        try:
            return ''.join(out) + raw[at:].decode('euc_jp')
        except UnicodeDecodeError as e:
            k = at + e.start
            pair = raw[k:k + 2]
            if len(pair) < 2 or pair[0] - 0x80 not in ROWS or not 0xa1 <= pair[1] <= 0xfe:
                raise
            out.append(raw[at:k].decode('euc_jp'))
            out.append(chr(PUA_ROWS + (pair[0] - 0x80 - ROWS[0]) * 0x80 + (pair[1] & 0x7f)))
            at = k + 2


def sjis_decode(raw):
    """Shift-JIS with the PSI's extension row 0x2B, which JIS X 0208 leaves
    undefined, or None if RAW is not that (cbcdss, IFS No.69, 2026-12-27:
    the whole archive is Shift-JIS, and nine of its files hold the pairs
    0x8640-0x8643, JIS 0x2B21-0x2B24, on which Python's shift_jis stops;
    before, those files were read as latin-1).  The four are `→ ← ↑ ↓`:
    HELD-SOURCE the items' codes right, left, up, down (cbcdss b_w_man.esp
    :499-500), and the held grape_16 font's glyphs at those codes
    (psi/fonts/README.md).  Carried as private-use characters (OURS), which
    psi/espc.py jis_code maps back.  Any other undefined pair: None"""
    out, i, n = [], 0, len(raw)
    while i < n:
        b = raw[i]
        if b < 0x80 or 0xa1 <= b <= 0xdf:
            out.append(raw[i:i + 1].decode('shift_jis')); i += 1
            continue
        pair = raw[i:i + 2]
        if pair[0] == 0x86 and len(pair) == 2 and 0x40 <= pair[1] <= 0x9e and pair[1] != 0x7f:
            out.append(chr(PUA_2B + pair[1] - (0x1f if pair[1] < 0x7f else 0x20)))
        else:
            try:
                out.append(pair.decode('shift_jis'))
            except UnicodeDecodeError:
                return None
        i += 2
    return ''.join(out)


def decode(raw):
    """bytes -> (str, encoding label)."""
    if b'\x1b' in raw:
        t, bad = jis_decode(raw)
        return t, 'jis' if not bad else 'jis(%d unmapped)' % bad
    for enc in ('ascii', 'utf-8', 'euc_jp', 'shift_jis'):
        try:
            return raw.decode(enc), enc
        except UnicodeDecodeError:
            pass
        if enc == 'euc_jp':
            try:
                return euc_rows(raw), 'euc_jp'
            except UnicodeDecodeError:
                pass
    t = sjis_decode(raw)
    if t is not None:
        return t, 'shift_jis+2b'
    return raw.decode('latin-1'), 'latin-1'


def isalnum_(c):
    return c.isalnum() or c == '_' or ord(c) > 0x7f and not c.isspace() and c not in '　'


def tokenize(text):
    """[(type, value, line, ws_before)].  types: atom var num str qatom punct
    end.  'end' is the clause-terminating full stop."""
    toks = []
    i, n, line = 0, len(text), 1
    ws = True
    while i < n:
        c = text[i]
        if c == '\n':
            line += 1
            i += 1
            ws = True
            continue
        # a NUL is layout (CHAL, IFS No.15, 2026-12-08): the held chal
        # pre.esp and long.esp end in NUL padding after `end.` (MEASURED,
        # od -c); read as a character it was an atom that made the file's
        # last item `trailing` (INFERENCE: padding to a block, not text)
        if c.isspace() or c == '　' or c == '\x00':
            i += 1
            ws = True
            continue
        if c == '%':
            j = text.find('\n', i)
            i = n if j < 0 else j
            ws = True
            continue
        if c == '/' and text.startswith('/*', i):
            j = text.find('*/', i + 2)
            j = n if j < 0 else j + 2
            line += text.count('\n', i, j)
            i = j
            ws = True
            continue
        start_line = line
        if c.isdigit():
            # radix ' digits, `2'1001`, `16'FF10` (PRINTED, ESPtex
            # program-e.tex:249-251, the integer table): the token's text
            # is the value in decimal, as the macro form 16#"FF10" gives
            # (espc classify).  KWIC (2026-12-12): v2_dic.mac:19-30, HELD
            m = re.compile(r"([1-9]\d?)'([0-9A-Za-z]+)").match(text, i)
            if m and 2 <= int(m.group(1)) <= 36:
                try:
                    v = int(m.group(2), int(m.group(1)))
                except ValueError:
                    v = None
                if v is not None:
                    toks.append(('num', str(v), line, ws))
                    i = m.end()
                    ws = False
                    continue
            m = re.compile(r"\d+'(\\.|.)|\d+(\.\d+([eE][+-]?\d+)?)?").match(text, i)
            # 0'c character code
            if m.group(0).startswith('0\'') or re.match(r"\d+'", m.group(0)):
                if text.startswith("0'", i):
                    toks.append(('num', text[i:i + 3], line, ws))
                    i += 3
                    ws = False
                    continue
                m = re.compile(r'\d+').match(text, i)
            toks.append(('num', m.group(0), line, ws))
            i = m.end()
        elif c == '_' or c.isascii() and c.isupper():
            j = i + 1
            while j < n and isalnum_(text[j]):
                j += 1
            toks.append(('var', text[i:j], line, ws))
            i = j
        elif isalnum_(c):
            j = i + 1
            while j < n and isalnum_(text[j]):
                j += 1
            toks.append(('atom', text[i:j], line, ws))
            i = j
        elif c in '"\'':
            j = i + 1
            buf = []
            while j < n:
                if text[j] == c:
                    if j + 1 < n and text[j + 1] == c:
                        buf.append(c)
                        j += 2
                        continue
                    break
                # a backslash escapes the next character in a string; in a
                # quoted atom it is a character like any other (2026-11-27,
                # INFERENCE from held source the PSI compiled, MEASURED over
                # the 2,326 ESP files of the IFS archives: the reading
                # changes the tokens of 10, and in each the old one ran a
                # quoted atom ending `\'` on past the clause: MENDELS
                # mdl_ckutil.esp:276 `'/\'`, chal bool.esp:9 `'/\'`, cal-esp
                # ccwindow.esp:129, control.esp:495, deb_cont.esp:438 `'\'`
                # (the operator \, fy 300), exreps pe_wind92.esp:38 `'\'`,
                # and four more of the same kind).  In a string too (GOG,
                # 2026-12-10): a quote inside a string is written doubled
                # (PRINTED, ESPtex program-e.tex:6762 "The double quotation
                # in the string is doubled"), and the held source has
                # one-backslash strings (gog-esp LOGOUT.ESP:113-115 `"/"`
                # and `"\"`, MONDAIZU.ESP:121-122 `#"/"`, `#"\"`).
                # MEASURED over the 2,656 ESP files of the census rows: the
                # tokens of 16 change, and in each the old reading (a
                # backslash escaping the next character) ran a string
                # ending `\"` on past its clause (gog-esp, gog-kl1, kwic-esp
                # fncSPutf.esp, outDev.esp, vsearch.esp, kappa2 FCWIN.ESP,
                # LOADCH.ESP, papyrus tex_write.esp.1, euod def.esp,
                # colodex demo.esp, cbcdss adviser.esp and window.esp)
                if text[j] == '\n':
                    line += 1
                buf.append(text[j])
                j += 1
            toks.append(('str' if c == '"' else 'qatom', ''.join(buf), start_line, ws))
            i = j + 1
        elif c in PUNCT:
            toks.append(('punct', c, line, ws))
            i += 1
        elif c in SOLO:
            toks.append(('atom' if c in '!;' else 'punct', c, line, ws))
            i += 1
        elif c in SYMCH:
            j = i
            while j < n and text[j] in SYMCH:
                j += 1
            s = text[i:j]
            # NUL padding right after the last `end.` (examds, IFS No.67,
            # 2026-12-27: main/exit_check.esp and six more, MEASURED with od; sme's files too)
            # is layout as above, so the stop ends the clause
            if s == '.' and (j >= n or text[j].isspace() or text[j] in '%\x00'):
                toks.append(('end', '.', line, ws))
                i = j
                ws = True
                continue
            # split an unknown symbol run into known operators, longest first
            parts = []
            if s in OPS:
                parts = [s]
            elif s == '``' and text.startswith('(', j):
                # ``(T): the double back-quote is ONE symbol (TM-388 §3.7.2
                # (5), p.71, PRINTED), a functor when `(` follows at once
                # (CHAL, IFS No.15, 2026-12-08: held chal long.esp:607
                # addq/5 `\`\`(Nc/Dc) \\== \`\`([]/[])`, read before as the
                # prefix ` twice, whose argument swallowed the `\==`, so
                # the goal was a back-quote: `built-in \`/1`).  psi/espc.py
                # reads '\`\`'(T) as it read the nested form
                parts = [s]
            else:
                k = 0
                while k < len(s):
                    for o in SYMOPS:
                        if s.startswith(o, k):
                            parts.append(o)
                            k += len(o)
                            break
                    else:
                        # no operator matches here: keep the remaining run whole
                        parts.append(s[k:])
                        break
                # a split is kept only when each later part can open an
                # operand (a prefix operator, `X=-1`); otherwise the run is
                # one atom, as DEC-10 Prolog reads a symbol-character run:
                # MENDELS mendelmain.esp:480 `ObjName \== ****` (the root's
                # name, top_down.esp:93 '****'), which split into four
                # infix `*` and dropped phase(Class,execute)
                if any(p in OPS and OPS[p][0] is None for p in parts[1:]):
                    parts = [s]
                # nor when nothing follows that an operand could be: a run
                # right before `,` `)` `]` `}` or `|` is an atom standing as
                # an argument (DESQ, IFS No.64, 2026-12-26: qucomp/
                # operat1.esp:114, :140 `:add_operator(Op_pool, :=:, xfx,
                # 700)`, HELD-SOURCE, read before as `:=` and `:`; the same
                # DEC-10 rule, INFERENCE); and examds (IFS No.67, 2026-12-27)
                # load_data.esp:207-209 `:add_operator(Op,(-:),xfx,1100)`,
                # `(-::)`, `(-:::)`: the atoms -:, -::, -:::, read before as
                # the arithmetic `- (:)`
                # nor (cbcdss, IFS No.69, 2026-12-27) analyzer.esp:63, psData.esp:59
                # `:add_operator(OPP,::,xfx,900)`: the atom `::`
                elif len(parts) > 1 and re.compile(r'\s*[,)\]}|]').match(text, j):
                    parts = [s]
                # nor `::` with `(` at once: a functor (APRICOT/0 in IFS No.21,
                # 2026-12-28: trans.esp:172-196 `translate(::(ID,->(A,C)),Iv,Obj)`,
                # the rule `ID :: A -> C` as gett/4 reads it with the file's own
                # operator, trans.esp:27)
                elif s == '::' and text.startswith('(', j):
                    parts = [s]
            first = True
            for p in parts:
                toks.append(('atom', p, line, ws if first else False))
                first = False
            i = j
        else:
            toks.append(('atom', c, line, ws))
            i += 1
        ws = False
    return toks


class Paren(list):
    """A comma term the source wrote in parentheses, `(A, B)`: the same
    node as an unbracketed one, marked, so a vector `{T, (A, B)}` keeps
    `(A, B)` as ONE element (psi/espc.py flat_vector).  HELD-SOURCE
    evidence (MENDELS setting.esp, 2026-12-04): mk_CData/3 makes a
    partner `{state,(StatName,StatTp)}` (:1305) that partners_AvLnP/5
    (:869-872) must find among the keys `{Tp,Nm}` built from `(Tp,Nm,_)`
    with Nm = (StatName,StatTp) (sch_line/6, to_lines/5): a two-element
    vector.  Read as three elements, the TSL graph's state is never found
    and the average divides 0 by 0.  A conjunction in a clause body is
    flattened as before (espc.flat ignores the mark)."""


class ParseError(Exception):
    pass


TERMINATORS = {')', ']', '}', ',', '|'}


class Reader:
    """Pratt reader over a token slice."""

    def __init__(self, toks):
        self.t = toks
        self.i = 0

    def peek(self, k=0):
        j = self.i + k
        return self.t[j] if j < len(self.t) else ('eof', None, self.t[-1][2] if self.t else 0, True)

    def nxt(self):
        tok = self.peek()
        self.i += 1
        return tok

    def expect(self, v):
        tok = self.nxt()
        if tok[1] != v or tok[0] not in ('punct', 'atom'):
            raise ParseError('expected %r got %r at line %s' % (v, tok[1], tok[2]))

    def functor_at(self, k):
        """The token k ahead is a name written right before `(`, i.e. a
        compound term's functor, even when the name is an infix operator
        (CHAL, IFS No.15, 2026-12-08: held chal bool.esp:20-21 `: =(_,X,Y,
        I,O,_) :- ...` and `: ==(...)`, methods named = and ==, read before
        as `:` = (...): the clause dropped; INFERENCE, the DEC-10 rule that
        a functor is a name followed directly by `(`)"""
        tok, nt = self.peek(k), self.peek(k + 1)
        return tok[0] in ('atom', 'qatom') and nt[0] == 'punct' and nt[1] == '(' and not nt[3]

    def starts_term(self, tok):
        typ, v = tok[0], tok[1]
        if typ in ('eof', 'end'):
            return False
        if typ == 'punct':
            return v in '([{'
        if typ == 'atom' and v in OPS:
            pre, inf, post = OPS[v]
            if inf and not pre:
                return False
        return True

    def args(self):
        out = [self.parse(999)]
        while self.peek()[0] == 'punct' and self.peek()[1] == ',':
            self.nxt()
            out.append(self.parse(999))
        return out

    def quoted_prefix(self, v, nt):
        """A quoted atom V is a prefix operator before the token NT.
        HELD-SOURCE: MENDELS tsl_input.esp:788-828 change_spc_operator/2
        writes its declared operators quoted, `('**' InternalP)`,
        `(P '&&' Q)`, `'<>' halt '&&' '**'(...)`, so ICOT's reader took a
        quoted atom as the operator it names (the MENDELS formula step,
        2026-12-27).  Only where a term starts at NT and NT is no infix
        operator, i.e. where an atom could not be followed by NT; an
        infix one (parse) likewise follows a complete operand.  Both were
        syntax errors before, so no text that read reads otherwise."""
        return (v in OPS and OPS[v][0] is not None and self.starts_term(nt)
                and not (nt[0] in ('atom', 'qatom') and nt[1] in OPS and OPS[nt[1]][1]))

    def primary(self, maxp):
        tok = self.nxt()
        typ, v, line = tok[0], tok[1], tok[2]
        if typ == 'var':
            return ['var', v, line], 0
        if typ == 'num':
            return ['num', v, line], 0
        if typ == 'str':
            return ['str', v, line], 0
        if typ == 'punct':
            if v == '(':
                # `(,)`: the comma as an atom (CHAL, IFS No.15, 2026-12-08:
                # held chal control.esp:839, translate.esp:348 `first(Body,
                # (,))`, translate.esp:678 `'=..'(Body,[(,),F,Term])`, the
                # functor of a conjunction; INFERENCE, the DEC-10 reading of
                # a bracketed operator atom; before, `unexpected ','` and the
                # clause was dropped)
                # `(|)` likewise (EUODHILOS, IFS No.28, 2026-12-10: BUP/bup.esp
                # :339 `:remove_operator(Esp_op,(|),xfx)`, :543
                # `gen_struct1(Head,{(|),Body1,Body2},Obj)`; INFERENCE as
                # above; before, `unexpected '|'` and the item was dropped)
                if self.peek()[0] == 'punct' and self.peek()[1] in (',', '|') \
                        and self.peek(1)[0] == 'punct' and self.peek(1)[1] == ')':
                    a = self.nxt()[1]
                    self.nxt()
                    return ['atom', a, line], 0
                t = self.parse(1200)
                self.expect(')')
                if t[0] == 'cmp' and t[1] == ',' and len(t[2]) == 2:
                    t = Paren(t)
                return t, 0
            if v == '[':
                if self.peek()[1] == ']' and self.peek()[0] == 'punct':
                    self.nxt()
                    return self.functor_or_atom('[]', line)
                items = self.args()
                tail = None
                if self.peek()[1] == '|' and self.peek()[0] == 'punct':
                    self.nxt()
                    tail = self.parse(999)
                self.expect(']')
                return ['list', items, tail, line], 0
            if v == '{':
                if self.peek()[1] == '}':
                    self.nxt()
                    return ['atom', '{}', line], 0
                t = self.parse(1200)
                self.expect('}')
                return ['brace', t, line], 0
            raise ParseError('unexpected %r at line %s' % (v, line))
        if typ in ('atom', 'qatom'):
            nt = self.peek()
            if nt[0] == 'punct' and nt[1] == '(' and not nt[3]:
                self.nxt()
                a = self.args()
                self.expect(')')
                return ['cmp', v, a, line], 0
            if (typ == 'atom' or self.quoted_prefix(v, nt)) and v in OPS:
                pre, inf, post = OPS[v]
                if pre:
                    # '-' followed by number: negative literal
                    if v == '-' and nt[0] == 'num' and not nt[3]:
                        self.nxt()
                        return ['num', '-' + nt[1], line], 0
                    # the back-quote before a cut, `` `! `` (TM-388 §3.7.2 (5),
                    # p.71: ` before a term; examds, IFS No.67, 2026-12-27:
                    # know_win.esp:89 `...),`!;`): the cut is the operand when
                    # nothing that opens a term follows it; before, the infix
                    # `!` ended the term and the clause was dropped
                    if v == '`' and nt[0] == 'atom' and nt[1] == '!' and not self.starts_term(self.peek(1)):
                        self.nxt()
                        return ['cmp', v, [['atom', '!', nt[2]]], line], 0
                    # `nature *, a, b;`: the `*`, the class itself among its
                    # superclasses, first in the list (sme b_tree.esp:2129,
                    # IFS No.32, 2026-12-27; celplace main.esp:10 has it
                    # second; cbcdss b_tree.esp:2120, IFS No.69, alone): an
                    # atom, not the operator
                    star = (v == 'nature' and nt[0] == 'atom' and nt[1] == '*'
                            and (self.peek(1)[0] == 'eof' or self.peek(1)[1] in (',', ';')))
                    if star or self.functor_at(0) or self.starts_term(nt) and not (
                            nt[0] == 'atom' and nt[1] in OPS and OPS[nt[1]][1]
                            and not OPS[nt[1]][0] and nt[0] != 'punct'):
                        ptyp, pp = pre
                        argmax = pp - 1 if ptyp == 'fx' else pp
                        # lenient: a prefix operator above maxp (e.g. `instance`
                        # after `;`) is read as if parenthesized
                        rp = pp if pp <= maxp else 0
                        save = self.i
                        try:
                            arg = self.parse(argmax)
                            return ['cmp', v, [arg], line], rp
                        except ParseError:
                            self.i = save
                    return ['atom', v, line], (pre[1] if pre[1] <= maxp else 0)
                return ['atom', v, line], 0
            return ['atom', v, line], 0
        if typ == 'eof' or typ == 'end':
            raise ParseError('unexpected end at line %s' % line)
        raise ParseError('bad token %r line %s' % (tok, line))

    def functor_or_atom(self, name, line):
        return ['atom', name, line], 0

    def parse(self, maxp):
        left, lp = self.primary(maxp)
        while True:
            tok = self.peek()
            typ, v = tok[0], tok[1]
            if typ == 'punct' and v == ',':
                name = ','
            elif typ == 'punct' and v == '|':
                name = '|'
            elif typ in ('atom', 'qatom') and v in OPS:
                # (a quoted one: quoted_prefix's note)
                name = v
            elif typ == 'qatom' and v in OPS and OPS[v][1] and self.starts_term(self.peek(1)):
                # a quoted operator name between two terms is the operator
                # (DESQ, IFS No.64, 2026-12-26: assertretract.esp:146 `Data
                # '=..' [Predicate|Args]`, HELD-SOURCE; quotes do not
                # change an atom, INFERENCE); before, `trailing tokens` and
                # the clause was dropped
                name = v
            else:
                break
            pre, inf, post = OPS.get(name, (None, None, None))
            if inf:
                ityp, ip = inf
                la = ip - 1 if ityp[0] == 'x' else ip
                ra = ip - 1 if ityp[2] == 'x' else ip
                if ip <= maxp and lp <= la:
                    nt = self.peek(1)
                    if self.starts_term(nt) or (nt[0] == 'atom' and nt[1] in OPS):
                        save = self.i
                        self.nxt()
                        try:
                            right = self.parse(ra)
                            left = ['cmp', name, [left, right], tok[2]]
                            lp = ip
                            continue
                        except ParseError:
                            self.i = save
                            if not post:
                                raise
            if post:
                ptyp, pp = post
                if pp <= maxp:
                    self.nxt()
                    left = ['cmp', name, [left], tok[2]]
                    lp = pp
                    continue
            break
        return left


def split_top(toks, sep=';'):
    """Split a token list at depth-0 occurrences of atom `sep`."""
    out, cur, depth = [], [], 0
    for tk in toks:
        if tk[0] == 'punct' and tk[1] in '([{':
            depth += 1
        elif tk[0] == 'punct' and tk[1] in ')]}':
            depth -= 1
        if depth == 0 and tk[0] == 'atom' and tk[1] == sep:
            out.append(cur)
            cur = []
            continue
        cur.append(tk)
    if cur:
        out.append(cur)
    return out


def read_all(toks):
    """Split at 'end' tokens and parse each as one term (1200)."""
    out, cur = [], []
    for tk in toks:
        if tk[0] == 'end':
            out.append(cur)
            cur = []
        else:
            cur.append(tk)
    if cur:
        out.append(cur)
    res = []
    for seg in out:
        if not seg:
            continue
        r = Reader(seg)
        try:
            t = r.parse(1200)
            if r.i != len(seg):
                raise ParseError('trailing tokens at line %s' % r.peek()[2])
            res.append((t, None, seg[0][2]))
        except ParseError as e:
            res.append((None, str(e), seg[0][2]))
    return res
