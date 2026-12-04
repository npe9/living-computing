"""SIMPOS methods kl1graph's ESP half needs (psi/kl1graph.py, 2026-12-02),
as kl0 models (Python): stand-ins, NOT SIMPOS, whose classes are lost.
Each has its grade in LABELS and its sources in its docstring.

kl1graph (IFS No.7, "PP") reads the window a click came from by its
class's name (screen.esp:62, 262-281), reads a clause typed in its
program window with its variables' names (screen.esp:340-341,
parser.esp:36-41), and names each variable by them.  Installed by kl0.py
beside psi/mendels_simpos.py.
"""
import esp_reader

LABELS = {
    ('simpos##symbolizer', 'class', 'get_object_string', 3):
        'INFERENCE (the form `$` + class name from kl1graph screen.esp:262-281, 395-405 HELD-SOURCE)',
    ('simpos##symbolizer', 'class', 'get_variable_string', 5): 'INFERENCE (USAGE kl1graph parser.esp:40; the pairs OURS; a fresh variable\'s new name INFERENCE, MENDELS med_buff.esp:66-73)',
    ('simpos##symbolizer', 'class', 'get_variable_token', 5): 'INFERENCE (USAGE kl1graph parser.esp:41, :68-71; the pairs OURS)',
    ('simpos##pmacs_window', 'class', 'term_of_line', 5): 'OURS (the reader psi/esp_reader.py; the operators PRINTED, program-e.tex:7816-7852)',
}

# The operators of a clause typed into the program window: the ESP
# manual's system operators (ESPtex program-e.tex "System operators",
# :7816-7852, PRINTED; asm/simpos_census/esplex.py OPS), of which a clause
# uses `|` (xfx 1150), `:-` (xfx 1100) and `,` (xfy 1000).  So `H :- G | B`
# reads as `|`(`:-`(H, G), B), the term parser.esp:20 matches,
# ``((H:-G|B)) (HELD-SOURCE, read by espc.py the same way).  The clause is
# the manual's (ppuserman.tex code2.ps, PRINTED: `head(A, B, C, :, D):-
# guard(A, B, :)| body1(B, :, E), ...`).
CLAUSE_OPS = [('|', 'xfx', 1150), (':-', 'xfx', 1100)]


def install(models, K):
    """Add the methods to kl0's SIMPOS_MODELS."""

    def get_object_string(m):
        """:get_object_string(#symbolizer, Object, ^String) -- kl1graph
        screen.esp:62 reads the window a click came from and compares the
        string with "$ptestw", "$iconw", "$cwindow", "$qcwindow" and
        "$pmacs_window" (:262-281, 395-405: HELD-SOURCE, the class names
        of its own windows and SIMPOS's pmacs_window).  So an instance's
        string is `$` and its class's name, the package left out
        (INFERENCE from those comparisons); anything else refused."""
        o = K.deref(m.x[0])
        if not isinstance(o, K.Instance):
            raise K.Refusal('unbound argument' if isinstance(o, K.Var) else 'simpos',
                            'symbolizer get_object_string/3 of %r' % (o,))
        return m.proceed() if m.unify(m.x[1], K.Str('$' + o.cid.split('##')[-1])) else m.fail()

    def pairs(m, t):
        out = []
        t = K.deref(t)
        while isinstance(t, K.Cons):
            e = K.deref(t.args[0])
            if not (isinstance(e, K.Vec) and len(e.args) == 2):
                raise K.Refusal('simpos', 'symbolizer: a variable tree entry %r' % (e,))
            out.append((K.deref(e.args[0]), e.args[1]))
            t = K.deref(t.args[1])
        return out

    def named(m, what):
        """V's name in the tree Vi -> (name text or None, Vi)"""
        v = K.deref(m.x[0])
        for name, var in pairs(m, m.x[2]):
            if K.deref(var) is v:
                return (name.text if isinstance(name, K.Str) else None), m.x[2]
        return None, m.x[2]

    def get_variable_string(m):
        """:get_variable_string(#symbolizer, Var, ^Name, Vi, ^Vo) -- USAGE
        kl1graph parser.esp:40 (Var a variable of the clause gett/4 read,
        Vi the tree gett/4 gave).  The name Var has in Vi, Vo = Vi; a
        variable not in Vi is refused (OURS: the held caller names only
        the clause's own variables, which gett/4 entered).
        Since the MENDELS port step (2026-12-04): an UNBOUND variable not
        in Vi gets a new name, Vo = [{Name, Var} | Vi].  HELD-SOURCE
        caller MENDELS med_buff.esp:66-73 new_meth_variable/3
        (`:get_variable_string(#symbolizer,_NewVar,NewVarS,CVI,_NVI)`, a
        fresh variable for a new link's end, med_graph.esp).  INFERENCE:
        the name is the first of `A`, `B`, ... `Z`, `A1`, ... that Vi
        does not hold (simpos_files.putt4_names's sequence, KNOWN-
        PLAINTEXT for its first, `A`, in the held example*.kl1); a bound
        term not in Vi is still refused."""
        name, vi = named(m, 'string')
        if name is None and isinstance(K.deref(m.x[0]), K.Var):
            taken = {n.text for n, _v in pairs(m, m.x[2]) if isinstance(n, K.Str)}
            i = 0
            while True:
                name = chr(ord('A') + i % 26) + (str(i // 26) if i >= 26 else '')
                i += 1
                if name not in taken:
                    break
            vi = K.Cons(K.Vec([K.Str(name), m.x[0]]), m.x[2])
        if name is None:
            raise K.Refusal('simpos', 'symbolizer get_variable_string/5: a variable not in the tree')
        return m.proceed() if (m.unify(m.x[1], K.Str(name)) and m.unify(m.x[3], vi)) else m.fail()

    def get_variable_token(m):
        """:get_variable_token(#symbolizer, Var, ^Codes, Vi, ^Vo) -- USAGE
        kl1graph parser.esp:41, then check_varname/3 (:68-71) walks Codes
        as character codes (a code >= 9057, JIS `a`, makes the variable a
        named one): so the name's codes as a list (INFERENCE), Vo = Vi"""
        name, vi = named(m, 'token')
        if name is None:
            raise K.Refusal('simpos', 'symbolizer get_variable_token/5: a variable not in the tree')
        s = K.Str(name)
        codes = K.NIL
        for c in reversed(s.codes()):
            codes = K.Cons(c, codes)
        return m.proceed() if (m.unify(m.x[1], codes) and m.unify(m.x[3], vi)) else m.fail()

    def term_of_line(m):
        """:term_of_line(#pmacs_window, Line, ^Term, Vi, ^Vo) -- OURS (the
        reading of pmacs_window.esp gett/4): Line read as one term
        (psi/esp_reader.py, with CLAUSE_OPS; a `.` at its end is taken
        off), its named variables {Name, Var} put before Vi, in the order
        they first appear.  Text that does not read fails (as the
        standard_io_buffer's gett/2, psi/mendels_simpos.py)."""
        line = K.deref(m.x[0])
        if not isinstance(line, K.Str):
            raise K.Refusal('unbound argument' if isinstance(line, K.Var) else 'simpos',
                            'pmacs_window term_of_line/5 of %r' % (line,))
        text = line.text.strip()
        try:
            toks = esp_reader.tokens_ops(text)
            if toks and toks[-1][0] == 'end':
                toks = toks[:-1]
            r = esp_reader.OpReader(K, toks, esp_reader.op_table(CLAUSE_OPS))
            t = r.term(1200)
            if r.i != len(r.t):
                raise ValueError('reader: trailing %r' % (r.t[r.i:],))
        except ValueError as e:
            if not hasattr(m, 'unread'):
                m.unread = []
            m.unread.append((text, str(e)))
            return m.fail()
        vo = m.x[2]
        for name, var in reversed(list(r.vars.items())):
            vo = K.Cons(K.Vec([K.Str(name), var]), vo)
        return m.proceed() if (m.unify(m.x[1], t) and m.unify(m.x[3], vo)) else m.fail()

    models[('simpos##symbolizer', 'class', 'get_object_string', 3)] = get_object_string
    models[('simpos##symbolizer', 'class', 'get_variable_string', 5)] = get_variable_string
    models[('simpos##symbolizer', 'class', 'get_variable_token', 5)] = get_variable_token
    models[('simpos##pmacs_window', 'class', 'term_of_line', 5)] = term_of_line
