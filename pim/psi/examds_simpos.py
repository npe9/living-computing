"""SIMPOS methods examds's ESP half needs (psi/examds.py, IFS No.67,
2026-12-27) as kl0 models, for that program's machine only
(install(m) puts them in m.models, a copy of kl0.SIMPOS_MODELS).  OURS
stand-ins, NOT SIMPOS; each has its grade in LABELS.

The whiteboards: examds keeps its data in classes with the held nature
wb_library (wb_lib/*.esp: assert_retract, clause, copy, call), which send
library_utility assert/4, asserta/4, assertz/4, retract/3, retract_all/4,
clause/4, library get_predicates_with_information/4 and interpreter
interpret/2.  The clauses are kept here by (class id, name, arity), facts
and rules both, as source terms; the compiled predicates of a class are
listed and never changed.
"""
import math

LABELS = {
    ('simpos##library_utility', 'class', 'assert', 4):
        'INTERPOLATED (selector and arguments USAGE examds wb_lib/astret.esp:9-11 (Class_id, Clause, ^Ref); '
        'psi/apps_simpos.py assert/3 with a reference); body OURS: a copy put last; Ref left unbound',
    ('simpos##library_utility', 'class', 'asserta', 4): 'INTERPOLATED (astret.esp:14-16, as assert/4; put first)',
    ('simpos##library_utility', 'class', 'assertz', 4): 'INTERPOLATED (astret.esp:19-21, as assert/4; put last)',
    ('simpos##library_utility', 'class', 'retract', 3):
        'INTERPOLATED (astret.esp:24-26); body OURS: the first clause that unifies taken out, one solution',
    ('simpos##library_utility', 'class', 'retract_all', 4):
        'INTERPOLATED (astret.esp:28-31); body OURS: every asserted clause of Name/Arity; always succeeds',
    ('simpos##library_utility', 'class', 'clause', 4):
        'INTERPOLATED (wb_lib/clause.esp:13-16 (Class_id, ^Head, ^Body), backtracked into by copy.esp '
        'to_copy/5); body OURS: each asserted clause in turn, a fact\'s body `true` (Prolog\'s clause/2, INFERENCE)',
    ('simpos##library', 'class', 'get_predicates_with_information', 4):
        'INTERPOLATED (selector HELD COPY cil ms_mdm.esp:2131; the answer [{Name, Arity, Category, Code}] USAGE '
        'examds astret.esp init/2, copy.esp, call.esp get_a_code/4); body OURS: the class\'s local predicates '
        'and those with asserted clauses; Code is examds_code(ClassId, Name, Arity)',
    ('simpos##interpreter', 'class', 'interpret', 2):
        'INTERPOLATED (USAGE wb_lib/call.esp:48-51 {predicate_call, Code, Argument, ...}); body OURS: the '
        'predicate\'s asserted facts in turn; a rule or a compiled predicate refuses',
    ('simpos##symbolizer', 'class', 'get_atom_token', 3):
        'INFERENCE from HELD-SOURCE examds link.esp:509-524 (the answer is appended to another token and given '
        'to list_to_string/3): the list of the name\'s character codes.  kl0\'s own model answers an integer '
        '(owner decision F6-9, from cal-esp); here only for this program',
    ('simpos##symbolizer', 'class', 'get_string_token', 3): 'INFERENCE (link.esp:514, 521: the string\'s codes)',
    ('simpos##symbolizer', 'class', 'get_number_token', 3): 'INFERENCE (the codes of get_number_string/3\'s text)',
    ('simpos##symbolizer', 'class', 'get_ch_string_token', 3):
        'INFERENCE (wb_lib/listing.esp:127-130; the string\'s codes, not quoted: OURS)',
    ('simpos##symbolizer', 'class', 'list_to_string', 3): 'INFERENCE (link.esp:524: the string of a list of codes)',
    ('simpos##symbolizer', 'class', 'get_atom', 3):
        'INFERENCE (meta.esp:76-78, after in/2): the existing atom of that name; fails when there is none',
    ('simpos##symbolizer', 'class', 'in', 2): 'INFERENCE (meta.esp:77): succeeds when an atom of that name exists',
    ('simpos##mathematical_functions', 'class', 'ln', 3): 'INFERENCE (the name; tpg_calc.esp:83; single precision)',
    ('simpos##wildcard', 'class', 'remote_or_local', 6):
        'INTERPOLATED (USAGE load_data.esp:116, 352: the fourth argument the path then opened); body OURS as '
        'pathname remote_or_local/6: a path with no node prefix is local, its own local part',
    ('dilex2##standard_io_window', 'class', 'shrunk', 11):
        'OURS (examds_standin/standard_io_window.esp copy/9): an image of 1 = white words, W1 x H1 dots of a '
        'W x H area, scaled by A and E below 1, nearest dot',
    ('simpos##bitmap_display', 'class', 'flood', 8):
        'OURS (host speed): window_pane.esp seeds/5\'s region, the dots 4-connected to a seed with its value, '
        'as each row\'s spans {L, R}, found in the frame by the host',
}


def region(rows, w, h, x, y):
    """the spans {row: [(l, r)]} of the dots of ROWS (row ints, w dots, MSB
    first) 4-connected to (x, y) and of its value: window_pane.esp seeds/5"""
    full = (1 << w) - 1
    if not rows[y] >> (w - 1 - x) & 1:
        rows = [r ^ full for r in rows]         # the seed's value read as 1
    left = list(rows)                           # dots not yet in a span
    out, todo = {}, [(x, y)]
    while todo:
        x, y = todo.pop()
        r = left[y]
        if not r >> (w - 1 - x) & 1:
            continue
        lo = hi = x
        while lo > 0 and r >> (w - lo) & 1:
            lo -= 1
        while hi < w - 1 and r >> (w - 2 - hi) & 1:
            hi += 1
        mask = ((1 << (hi - lo + 1)) - 1) << (w - 1 - hi)
        left[y] ^= mask
        out.setdefault(y, []).append((lo, hi))
        for ny in (y - 1, y + 1):
            if 0 <= ny < h:
                v = left[ny] & mask
                while v:                        # the first dot of each run
                    nx = w - v.bit_length()
                    todo.append((nx, ny))
                    run = v ^ ((1 << v.bit_length()) - 1)
                    v = v & ((1 << run.bit_length()) - 1) if run else 0
    return out


def install(m):
    import kl0 as K
    models = m.models = dict(m.models)
    store = m.examds_clauses = {}
    TRUE = K.Atom('true')

    def text(m, i, what):
        s = K.deref(m.x[i])
        if not isinstance(s, K.Str):
            raise K.Refusal('unbound argument' if isinstance(s, K.Var) else 'simpos', '%s on %r' % (what, s))
        return s

    def codes(xs):
        t = K.NIL
        for c in reversed(list(xs)):
            t = K.Cons(c, t)
        return t

    def items(t):
        out, t = [], K.deref(t)
        while isinstance(t, K.Cons):
            out.append(K.deref(t.args[0]))
            t = K.deref(t.args[1])
        return out

    def answer(m, i, t):
        return m.proceed() if m.unify(m.x[i], t) else m.fail()

    # -- the whiteboards ---------------------------------------------------
    def cls(m, what):
        c = K.deref(m.x[0])
        if not isinstance(c, K.Atom) or c.name not in m.lib.templates:
            raise K.Refusal('unbound argument' if isinstance(c, K.Var) else 'simpos', '%s: class %r' % (what, c))
        return c.name

    def unquoted(t):
        """``(T) as T (psi/apps_simpos.py unquoted, the same rule), copied"""
        t = K.deref(t)
        if isinstance(t, K.Vec):
            f = K.deref(t.args[0]) if t.args else None
            if len(t.args) == 2 and isinstance(f, K.Atom) and f.name in ('``', '<2146><2146>'):
                return unquoted(t.args[1])
            return K.Vec([unquoted(a) for a in t.args])
        if isinstance(t, K.Cons):
            return K.Cons(unquoted(t.args[0]), unquoted(t.args[1]))
        return t

    def split(t, what):
        """a clause -> (head, body)"""
        t = K.deref(t)
        if isinstance(t, K.Vec) and len(t.args) == 3 and K.deref(t.args[0]) == K.Atom(':-'):
            return K.deref(t.args[1]), K.deref(t.args[2])
        return t, TRUE

    def key_of(cid, h, what):
        if isinstance(h, K.Vec) and h.args and isinstance(K.deref(h.args[0]), K.Atom):
            return (cid, K.deref(h.args[0]).name, len(h.args) - 1)
        if isinstance(h, K.Atom):
            return (cid, h.name, 0)
        raise K.Refusal('unbound argument' if isinstance(h, K.Var) else 'simpos', '%s: head %r' % (what, h))

    def asserted(front, what):
        def model(m):
            cid = cls(m, what)
            h, b = split(unquoted(m.x[1]), what)
            st = store.setdefault(key_of(cid, h, what), [])
            e = K.copy_fresh(K.Vec([K.Atom(':-'), h, b]), {}, True)
            st.insert(0, e) if front else st.append(e)
            return m.proceed()
        return model

    def retract(m):
        cid = cls(m, 'retract/3')
        h, b = split(unquoted(m.x[1]), 'retract/3')
        st = store.get(key_of(cid, h, 'retract/3'), [])
        goal = K.Vec([K.Atom(':-'), h, b])
        for i, e in enumerate(st):
            mark = len(m.trail)
            if m.unify(goal, K.copy_fresh(e, {}, True)):
                del st[i]
                return m.proceed()
            while len(m.trail) > mark:
                m.trail.pop().ref = None
        return m.fail()

    def retract_all(m):
        cid, name, n = cls(m, 'retract_all/4'), K.deref(m.x[1]), K.deref(m.x[2])
        store.pop((cid, name.name, n), None)
        return m.proceed()

    def alternatives(m, label, n, rows):
        """succeed once for each of ROWS, N argument terms, by the machine's
        own choice points (as Machine.op_jump_external's dynamic clauses)"""
        if not rows:
            return m.fail()
        ops, last = [], len(rows) - 1
        for i, r in enumerate(rows):
            if last:
                at = 2 * (i + 1)
                ops.append(('try', at) if i == 0 else ('retry', at) if i < last else ('trust',))
            else:
                ops.append(('jump', 1))
            ops.append(('dynclause', label, n, ('fact', K.Vec([K.Atom(label)] + r))))
        m.pc = (K.Syn(label, ops), 0)

    def differs(a, b):
        """A and B cannot unify, seen at their first level (a shortcut)"""
        a, b = K.deref(a), K.deref(b)
        if isinstance(a, K.Var) or isinstance(b, K.Var):
            return False
        if isinstance(a, K.Vec) and isinstance(b, K.Vec):
            return len(a.args) != len(b.args) or any(
                isinstance(x, (int, K.Atom)) and isinstance(y, (int, K.Atom)) and x != y
                for x, y in ((K.deref(p), K.deref(q)) for p, q in zip(a.args, b.args)))
        return isinstance(a, (int, K.Atom)) and isinstance(b, (int, K.Atom)) and a != b

    def clause(m):
        cid, h = cls(m, 'clause/4'), K.deref(m.x[1])
        c = m.x[0]
        rows = [[c, e.args[1], e.args[2]] for e in store.get(key_of(cid, h, 'clause/4'), [])
                if not differs(h, e.args[1])]
        return alternatives(m, 'examds_clause', 3, rows)

    def predicates(m):
        cid, kind = cls(m, 'get_predicates_with_information/4'), K.deref(m.x[1])
        if kind != K.Atom('l'):
            raise K.Refusal('simpos', 'library get_predicates_with_information/4: kind %r' % (kind,))
        keys = [(p.name, p.arity) for p in m.lib.templates[cid].locals if '$' not in p.name]
        keys += [(n, a) for c, n, a in store if c == cid and (n, a) not in keys]
        out = K.NIL
        for n, a in reversed(keys):
            code = K.Vec([K.Atom('examds_code'), K.Atom(cid), K.Atom(n), a])
            out = K.Cons(K.Vec([K.Atom(n), a, K.Atom('l'), code]), out)
        return answer(m, 2, out)

    def interpret(m):
        g = K.deref(m.x[0])
        code = K.deref(g.args[1]) if isinstance(g, K.Vec) and len(g.args) > 1 else None
        if not (isinstance(code, K.Vec) and K.deref(code.args[0]) == K.Atom('examds_code')):
            raise K.Refusal('simpos', 'interpreter interpret/2 of %r' % (g,))
        cid, name, n = K.deref(code.args[1]).name, K.deref(code.args[2]).name, K.deref(code.args[3])
        st = store.get((cid, name, n), [])
        if not st and any((p.name, p.arity) == (name, n) for p in m.lib.templates[cid].locals):
            raise K.Refusal('simpos', 'interpreter interpret/2 of the compiled %s:%s/%d' % (cid, name, n))
        rows = []
        head = K.Vec([K.Atom(name)] + list(g.args[2:])) if n else K.Atom(name)
        for e in st:
            if differs(head, e.args[1]):
                continue
            if K.deref(e.args[2]) != TRUE:
                raise K.Refusal('simpos', 'interpreter interpret/2 of the rule %s:%s/%d' % (cid, name, n))
            h = K.deref(e.args[1])
            rows.append([K.Vec([K.Atom('predicate_call'), code] + (list(h.args[1:]) if n else []))])
        return alternatives(m, 'examds_interpret', 1, rows)

    U, L = 'simpos##library_utility', 'simpos##library'
    models[(U, 'class', 'assert', 4)] = asserted(False, 'assert/4')
    models[(U, 'class', 'asserta', 4)] = asserted(True, 'asserta/4')
    models[(U, 'class', 'assertz', 4)] = asserted(False, 'assertz/4')
    models[(U, 'class', 'retract', 3)] = retract
    models[(U, 'class', 'retract_all', 4)] = retract_all
    models[(U, 'class', 'clause', 4)] = clause
    models[(L, 'class', 'get_predicates_with_information', 4)] = predicates
    models[('simpos##interpreter', 'class', 'interpret', 2)] = interpret

    # -- symbolizer, mathematical_functions, wildcard ----------------------
    def atom_token(m):
        a = K.deref(m.x[0])
        if not isinstance(a, K.Atom):
            raise K.Refusal('unbound argument' if isinstance(a, K.Var) else 'simpos',
                            'symbolizer get_atom_token/3 on %r' % (a,))
        return answer(m, 1, codes(K.Str(a.name).codes()))

    def string_token(m):
        return answer(m, 1, codes(text(m, 0, 'symbolizer get_string_token/3').codes()))

    def number_token(m):
        n = K.deref(m.x[0])
        if isinstance(n, bool) or not isinstance(n, int):
            raise K.Refusal('simpos', 'symbolizer get_number_token/3 on %r' % (n,))
        return answer(m, 1, codes(K.Str(str(n)).codes()))

    def list_to_string(m):
        s = K.Str('')
        s.set_codes(items(m.x[0]))
        return answer(m, 1, s)

    def get_atom(m):
        s = text(m, 1, 'symbolizer get_atom/3').text
        return answer(m, 0, K.Atom(s)) if s in K.Atom.table else m.fail()

    def in_table(m):
        return m.proceed() if text(m, 0, 'symbolizer in/2').text in K.Atom.table else m.fail()

    def ln(m):
        v = K.deref(m.x[0])
        v = float(v) if isinstance(v, K.Flt) else v
        if not isinstance(v, (int, float)) or v <= 0:
            raise K.Refusal('simpos', 'mathematical_functions ln/3 of %r' % (K.deref(m.x[0]),))
        return answer(m, 1, K.Flt.of(math.log(v)))

    def local_path(m):
        s = text(m, 0, 'wildcard remote_or_local/6')
        if '::' in s.text:
            raise K.Refusal('simpos', 'wildcard remote_or_local/6 of the remote %s' % s.text)
        return answer(m, 3, s)

    S = 'simpos##symbolizer'
    models[(S, 'class', 'get_atom_token', 3)] = atom_token
    models[(S, 'class', 'get_string_token', 3)] = string_token
    models[(S, 'class', 'get_ch_string_token', 3)] = string_token
    models[(S, 'class', 'get_number_token', 3)] = number_token
    models[(S, 'class', 'list_to_string', 3)] = list_to_string
    models[(S, 'class', 'get_atom', 3)] = get_atom
    models[(S, 'class', 'in', 2)] = in_table
    models[('simpos##mathematical_functions', 'class', 'ln', 3)] = ln
    models[('simpos##wildcard', 'class', 'remote_or_local', 6)] = local_path

    def shrunk(m):
        w1, h1, w, h = (K.deref(m.x[i]) for i in (1, 2, 3, 4))
        a, e = (K.deref(m.x[i]).value for i in (5, 6))
        src = K.deref(m.x[0]).codes()
        n1 = (w1 + 15) // 16
        w2, h2 = max(1, int(w * a)), max(1, int(h * e))
        n2, out = (w2 + 15) // 16, []
        for y in range(h2):
            sy, row = int(y / e), [0] * n2
            for x in range(w2):
                sx = int(x / a)
                white = sx >= w1 or sy >= h1 or src[sy * n1 + sx // 16] >> (15 - sx % 16) & 1
                if white:
                    row[x // 16] |= 1 << (15 - x % 16)
            out += row
        s = K.Str('')
        s.set_codes(out)
        return m.proceed() if (m.unify(m.x[7], s) and m.unify(m.x[8], w2) and m.unify(m.x[9], h2)) else m.fail()

    models[('dilex2##standard_io_window', 'class', 'shrunk', 11)] = shrunk

    def flood(m):
        import windev
        x0, y0, w, h, x, y = (K.deref(m.x[i]) for i in range(6))
        spans = K.deref(m.x[6])
        fr = windev.device(m).frame
        bits = fr.bits(fr.src)
        full = (1 << w) - 1
        rows = [fr.get_row(fr.src, y0 + j) >> (bits - x0 - w) & full for j in range(h)]
        for j, ss in region(rows, w, h, x, y).items():
            t = K.NIL
            for lo, hi in ss:
                t = K.Cons(K.Vec([lo, hi]), t)
            spans.args[j] = K.frozen_copy(t)
        return m.proceed()

    models[('simpos##bitmap_display', 'class', 'flood', 8)] = flood
