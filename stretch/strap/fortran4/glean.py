"""glean.py -- PH2-1, DATA GLEAN (C22-6729 p.7 Fig. 1): the declarations are
gathered, every name gets its class, type and place, every expression its
types.  RECONSTRUCTION; the text written here is CHOSEN.

Output, one line each:

  (UNIT kind name type (dummy ...))      kind MAIN SUBROUTINE FUNCTION BLOCKDATA
  (SYM name type class base offset (dim ...))
        class SCALAR ARRAY: at base + offset words, base a storage block's label
        class DSCALAR DARRAY: a dummy; base names the cell with its address
        class DPROC: a dummy procedure; class PROC: a closed subprogram
  (BLOCK label region size (init ...))   region LOCAL, // or /name/; init
        entries (offset word ...) are octal data words
  (STFN name type (dummy ...) expr)      a statement function (p.16)
  (STMT card label (OP ...))             the executable statements and FORMATs

Typed expressions: (c I 5) (c R 5.0E3) (c L 1) (h "TEXT"); (v t NAME);
(e t NAME sub ...); (a t NAME) a whole array; (p NAME) a procedure;
(f t NAME arg ...); (s t NAME arg ...) a statement function; (b t NAME arg
...) a built-in; (op t + a b) and - * / **; (neg t a); (rel t GT a b), t the
operands' type; (not a) (and a b) (or a b).
"""
from .common import BUILTIN, CompileError, implicit, int_word, real_word, text_words
from .sx import dump, load

ARITH = ('+', '-', '*', '/', '**')
RELS = ('GT', 'GE', 'LT', 'LE', 'EQ', 'NE')


class Sym:
    def __init__(self, name):
        self.name, self.type, self.cls = name, implicit(name), None
        self.dims, self.block, self.base, self.off = [], None, None, 0

    def size(self):
        n = 1
        for d in self.dims:
            n *= int(d)
        return n


class Glean:
    def __init__(self, lines):
        self.stmts = [load(x)[1:] for x in lines]
        self.syms, self.stfns, self.externals = {}, {}, set()
        self.kind, self.name, self.type, self.dummies = 'MAIN', '*MAIN*', '-', []
        self.commons, self.equivs, self.data, self.typed = {}, [], [], set()
        self.body, self.local_names, self.card = [], None, None
        self.order = []

    def err(self, text):
        raise CompileError(text, self.card)

    def sym(self, name):
        if name not in self.syms:
            self.syms[name] = Sym(name)
            self.order.append(name)
        return self.syms[name]

    # ---- pass 1: declarations ------------------------------------------------
    def declare(self):
        ended = False
        for n, (card, lab, op) in enumerate(self.stmts):
            self.card = card
            if ended:
                self.err('a statement after END')
            k = op[0]
            if k in ('SUBROUTINE', 'FUNCTION', 'BLOCKDATA'):
                if n:
                    self.err('%s is not the first statement (pp.16, 17)' % k)
                self.kind = k
                if k == 'BLOCKDATA':
                    self.name = '*BLOCK*'
                    continue
                self.name, self.dummies = op[-2], op[-1]
                if len(set(self.dummies)) != len(self.dummies):
                    self.err('a dummy argument is named twice')
                if k == 'FUNCTION':
                    s = self.sym(self.name)
                    if op[1] != '-':
                        s.type = op[1]
                        self.typed.add(self.name)
                for d in self.dummies:
                    self.sym(d)
            elif k == 'TYPE':
                for x in op[2:]:
                    self.sym(x).type = op[1]
                    self.typed.add(x)
            elif k == 'DIMENSION':
                for x in op[1:]:
                    self.dimension(x)
            elif k == 'COMMON':
                for name, *entries in op[1:]:
                    blk = self.commons.setdefault(name, [])
                    for x in entries:
                        s = self.sym(x[0])
                        if x[0] in self.dummies:
                            self.err('the dummy argument %s is in COMMON (p.17)' % x[0])
                        if s.block:
                            self.err('%s is in COMMON twice' % x[0])
                        s.block = name
                        blk.append(x[0])
                        if len(x) > 1:
                            self.dimension(x)
            elif k == 'EQUIVALENCE':
                self.equivs += [(card, x) for x in op[1:]]
            elif k == 'EXTERNAL':
                self.externals.update(op[1:])
            elif k == 'DATA':
                self.data += [(card, x) for x in op[1:]]
            elif k == 'FREQUENCY':
                pass
            elif k == 'END':
                ended = True
                if lab != '0':
                    self.body.append((card, lab, ['CONTINUE']))
            else:
                self.body.append((card, lab, op))
        if not ended:
            self.err('the program has no END statement (p.10)')
        if self.kind == 'BLOCKDATA' and self.body:
            self.card = self.body[0][0]
            self.err('a BLOCK DATA program holds an executable statement (p.21)')

    def dimension(self, x):
        s = self.sym(x[0])
        if s.dims:
            self.err('%s is dimensioned twice' % x[0])
        for d in x[1:]:
            if not d.isdigit() and (x[0] not in self.dummies or d not in self.dummies):
                self.err('the variable dimension %s of %s is not an argument (p.18)' % (d, x[0]))
            if d.isdigit() and int(d) == 0:
                self.err('a dimension of zero')
        s.dims = x[1:]

    # ---- statement functions (p.16) -------------------------------------------
    def statement_functions(self):
        rest, open_ = [], True
        for card, lab, op in self.body:
            self.card = card
            if open_ and op[0] == 'ASSIGN' and isinstance(op[1], list) and op[1][0] == 'REF' \
                    and not self.syms.get(op[1][1], Sym(op[1][1])).dims:
                name, args = op[1][1], op[1][2:]
                if any(not isinstance(a, str) for a in args) or len(set(args)) != len(args):
                    self.err('%s is not dimensioned, and not a statement function' % name)
                t = self.syms[name].type if name in self.syms else implicit(name)
                local = {}
                for a in args:
                    s = Sym(a)
                    if a in self.typed:
                        s.type = self.syms[a].type
                    s.cls, s.base = 'DSCALAR', '%s.%s' % (name, a)
                    local[a] = s
                self.local_names = local
                e = self.arith(op[2])
                self.local_names = None
                e = self.assignable(t, e)
                self.stfns[name] = (t, [local[a] for a in args], e)
                if name in self.syms:
                    self.order.remove(name)
                    del self.syms[name]
                continue
            if op[0] not in ('FORMAT',):
                open_ = False
            rest.append((card, lab, op))
        self.body = rest

    # ---- expressions ------------------------------------------------------------
    def var(self, name):
        if self.local_names and name in self.local_names:
            return self.local_names[name]
        return self.sym(name)

    def typeof(self, e):
        return {'c': lambda: e[1], 'h': lambda: 'H', 'p': lambda: 'P', 'not': lambda: 'L',
                'and': lambda: 'L', 'or': lambda: 'L', 'rel': lambda: 'L'}.get(e[0], lambda: e[1])()

    def arith(self, e):
        """Type an expression."""
        if isinstance(e, str):
            s = self.var(e)
            if s.dims:
                self.err('the array %s has no subscript here' % e)
            if e in self.externals or s.cls in ('PROC', 'DPROC'):
                self.err('the procedure %s is used as a variable' % e)
            s.cls = s.cls or ('DSCALAR' if e in self.dummies else 'SCALAR')
            return ['v', s.type, s.base if self.local_names and e in self.local_names else e]
        k = e[0]
        if k in 'IRL':
            if k == 'I':
                int_word(int(e[1]))
            return ['c', k, e[1]]
        if k == 'H':
            return ['h', e[1]]
        if k == 'REF':
            return self.ref(e[1], e[2:])
        if k == 'NEG':
            a = self.arith(e[1])
            if self.typeof(a) not in 'IR':
                self.err('a minus sign before a quantity that is not arithmetic')
            return ['neg', self.typeof(a), a]
        if k in ARITH:
            a, b = self.arith(e[1]), self.arith(e[2])
            ta, tb = self.typeof(a), self.typeof(b)
            if ta not in ('I', 'R') or tb not in ('I', 'R'):
                self.err('%s joins quantities that are not arithmetic (p.6)' % k)
            if k == '**':
                if ta == 'I' and tb == 'R':
                    self.err('a fixed point quantity has a floating point exponent (p.6)')
            elif ta != tb:
                self.err('mixed expression: %s joins fixed and floating point (p.6)' % k)
            return ['op', ta, k, a, b]
        if k in RELS:
            a, b = self.arith(e[1]), self.arith(e[2])
            ta, tb = self.typeof(a), self.typeof(b)
            if ta not in ('I', 'R') or ta != tb:
                self.err('mixed relation .%s. (p.7)' % k)
            return ['rel', ta, k, a, b]
        if k in ('NOT', 'AND', 'OR'):
            xs = [self.arith(x) for x in e[1:]]
            if any(self.typeof(x) != 'L' for x in xs):
                self.err('.%s. needs logical quantities (p.7)' % k)
            return [k.lower()] + xs
        self.err('unknown expression %r' % (e,))

    def ref(self, name, args):
        s = self.var(name) if (self.local_names and name in self.local_names) else self.syms.get(name)
        if s and s.dims:
            if len(args) != len(s.dims):
                self.err('%s has %d dimensions and %d subscripts' % (name, len(s.dims), len(args)))
            subs = [self.arith(a) for a in args]
            if any(self.typeof(x) != 'I' for x in subs):
                self.err('a subscript of %s is not fixed point (p.6)' % name)
            s.cls = 'DARRAY' if name in self.dummies else 'ARRAY'
            return ['e', s.type, name] + subs
        if name in self.stfns:
            t, dummies, _ = self.stfns[name]
            if len(dummies) != len(args):
                self.err('%s is defined with %d arguments' % (name, len(dummies)))
            xs = [self.argument(a) for a in args]
            for d, x in zip(dummies, xs):
                if self.typeof(x) not in (d.type, 'H'):
                    self.err('an argument of %s has the wrong type (p.16)' % name)
            return ['s', t, name] + xs
        if name in BUILTIN and name not in self.externals and name not in self.dummies:
            ta, t, lo, hi = BUILTIN[name]
            if not lo <= len(args) <= hi:
                self.err('%s has %d arguments (p.15 Fig. 2)' % (name, len(args)))
            xs = [self.arith(a) for a in args]
            if ta == 'R':
                # Not in C22-6751 (Fig. 2 gives the argument's mode), but the
                # compiler of 1968 took SQRT(N) (AD0665291 card 346), and a
                # fixed point word is a floating point number (p.24).
                xs = [['b', 'R', 'FLOAT', x] if self.typeof(x) == 'I' else x for x in xs]
            if any(self.typeof(x) != ta for x in xs):
                self.err('an argument of %s has the wrong type (p.15 Fig. 2)' % name)
            return ['b', t, name] + xs
        s = self.sym(name)
        if s.cls in ('SCALAR', 'DSCALAR') and name not in self.dummies or name == self.name:
            self.err('%s is a variable and has no DIMENSION' % name)
        s.cls = 'DPROC' if name in self.dummies else 'PROC'
        return ['f', s.type, name] + [self.argument(a) for a in args]

    def argument(self, a):
        """p.17: a constant, a variable, an expression, nH text, an array, or
        a subprogram named in an EXTERNAL statement."""
        if isinstance(a, str) and not (self.local_names and a in self.local_names):
            if a in self.externals:
                s = self.sym(a)
                s.cls = 'DPROC' if a in self.dummies else 'PROC'
                return ['p', a]
            s = self.sym(a)
            if s.cls in ('PROC', 'DPROC'):
                if a in self.dummies:
                    return ['p', a]
                self.err('the subprogram %s is an argument and in no EXTERNAL statement (p.17)' % a)
            if s.dims:
                s.cls = 'DARRAY' if a in self.dummies else 'ARRAY'
                return ['a', s.type, a]
        return self.arith(a)

    def assignable(self, t, e):
        te = self.typeof(e)
        if (t == 'L') != (te == 'L') or te == 'P':
            self.err('a logical and an arithmetic quantity in one statement (p.7)')
        return e

    def scalar_int(self, x, what):
        """A DO index or parameter, a GO TO variable, a unit."""
        e = self.arith(x)
        if e[0] not in ('v', 'c') or e[1] != 'I':
            self.err('%s must be a non-subscripted fixed point variable%s' % (what, ''))
        return e

    def listed(self, x):
        if isinstance(x, list) and x[0] == 'DO':
            return ['DO', [self.listed(y) for y in x[1]], self.scalar_int(x[2], 'an index')] + \
                [self.scalar_int(y, 'an indexing parameter') for y in x[3:]]
        if isinstance(x, list) and x[0] == 'LIST':
            return ['LIST'] + [self.listed(y) for y in x[1:]]
        if isinstance(x, str) and self.sym(x).dims:
            s = self.sym(x)
            s.cls = 'DARRAY' if x in self.dummies else 'ARRAY'
            return ['a', s.type, x]
        e = self.arith(x)
        if e[0] not in ('v', 'e'):
            self.err('only variables may be listed (p.10)')
        return e

    def format(self, f):
        if isinstance(f, list):
            return f
        s = self.sym(f)
        if not s.dims:
            self.err('the format %s is not an array (p.12)' % f)
        s.cls = 'DARRAY' if f in self.dummies else 'ARRAY'
        return ['a', s.type, f]

    def statement(self, op):
        k = op[0]
        if k == 'ASSIGN':
            lhs = self.arith(op[1])
            if lhs[0] not in ('v', 'e'):
                self.err('the left side is not a variable')
            return [k, lhs, self.assignable(self.typeof(lhs), self.arith(op[2]))]
        if k == 'AIF':
            e = self.arith(op[1])
            if self.typeof(e) not in 'IR':
                self.err('an arithmetic IF needs an arithmetic expression')
            return [k, e] + op[2:]
        if k == 'LIF':
            e = self.arith(op[1])
            if self.typeof(e) != 'L':
                self.err('IF needs a logical expression (p.8)')
            return [k, e, self.statement(op[2])]
        if k in ('CGOTO', 'AGOTO'):
            return [k, self.scalar_int(op[1], 'the GO TO variable'), op[2]]
        if k == 'ASG':
            return [k, op[1], self.scalar_int(op[2], 'the ASSIGN variable')]
        if k == 'DO':
            return [k, op[1], self.scalar_int(op[2], 'a DO index')] + \
                [self.scalar_int(x, 'a DO parameter') for x in op[3:]]
        if k in ('PRINT', 'PUNCH', 'READ', 'WRITE'):
            unit = op[1] if op[1] == ['SYS'] else self.scalar_int(op[1], 'an input-output unit')
            fmt = op[2] if op[2] == ['BIN'] else self.format(op[2])
            return [k, unit, fmt, [self.listed(x) for x in op[3]]]
        if k in ('REWIND', 'BACKSPACE', 'ENDFILE'):
            return [k, self.scalar_int(op[1], 'an input-output unit')]
        if k == 'CALL':
            s = self.sym(op[1])
            if s.dims or s.cls in ('SCALAR', 'DSCALAR') and op[1] not in self.dummies:
                self.err('%s is not a subroutine' % op[1])
            s.cls = 'DPROC' if op[1] in self.dummies else 'PROC'
            return [k, op[1], [self.argument(a) for a in op[2]]]
        return op

    # ---- storage (pp.18-20, 32) --------------------------------------------------
    def element(self, name, subs):
        """An element's place in its array, by columns (p.32)."""
        s = self.syms[name]
        if len(subs) == 1:
            return subs[0] - 1          # p.18: "a single unsigned constant"
        if len(subs) != len(s.dims):
            self.err('%s has %d dimensions' % (name, len(s.dims)))
        at, m = 0, 1
        for x, d in zip(subs, s.dims):
            at += (x - 1) * m
            m *= int(d)
        return at

    def allocate(self):
        for s in self.syms.values():
            if s.dims and s.cls is None:
                s.cls = 'DARRAY' if s.name in self.dummies else 'ARRAY'
            if s.cls is None:
                if s.name in self.externals:
                    s.cls = 'PROC'
                elif s.name in self.dummies:
                    s.cls = 'DSCALAR'
                elif s.block or s.name == self.name or \
                        any(x[0] == s.name for _, q in self.equivs for x in q):
                    s.cls = 'SCALAR'
        # equivalence classes: name -> (root, offset from the root's first word)
        at = {}

        def find(n):
            r, o = at.get(n, (n, 0))
            if r == n:
                return n, 0
            r2, o2 = find(r)
            return r2, o + o2
        blocks = {}
        for name, members in self.commons.items():
            root, o = 'COM:' + name, 0
            for m in members:
                at[m] = (root, o)
                if any(not d.isdigit() for d in self.syms[m].dims):
                    self.err('%s in COMMON has a variable dimension' % m)
                o += self.syms[m].size()
            blocks[root] = o
        for card, q in self.equivs:
            self.card = card
            first = None
            for x in q:
                if x[0] not in self.syms:
                    self.sym(x[0]).cls = 'SCALAR'
                s = self.syms[x[0]]
                if x[0] in self.dummies:
                    self.err('the dummy argument %s is in an EQUIVALENCE (p.17)' % x[0])
                if s.cls is None:
                    s.cls = 'SCALAR'
                r, o = find(x[0])
                o += self.element(x[0], [int(y) for y in x[1:]]) if x[1:] else 0
                if first is None:
                    first = (r, o)
                    continue
                r0, o0 = first
                if r == r0:
                    if o != o0:
                        self.err('the EQUIVALENCE of %s contradicts an earlier one' % x[0])
                    continue
                if r.startswith('COM:'):
                    if r0.startswith('COM:'):
                        self.err('an EQUIVALENCE joins two COMMON places (p.19)')
                    at[r0] = (r, o - o0)
                    first = (r, o)
                else:
                    at[r] = (r0, o0 - o)
        # one block per class
        groups = {}
        for n in self.order:
            s = self.syms[n]
            if s.cls in ('SCALAR', 'ARRAY'):
                r, o = find(n)
                groups.setdefault(r, []).append((o, n))
        out = []
        for r in list(blocks) + [g for g in groups if g not in blocks]:
            g = groups.get(r, [])
            lo = min([o for o, _ in g], default=0)
            if r.startswith('COM:'):
                if lo < 0:
                    self.err('an EQUIVALENCE extends the COMMON block below its beginning (p.20)')
                lo, region = 0, r[4:]
                label = 'CM%05d' % list(blocks).index(r)
                region = '//' if region == '//' else '/%s/' % region
            else:
                region = 'LOCAL'
                label = [n for o, n in g if o == lo][0]
                if label == self.name:  # the name is the ENTER card's symbol
                    label = 'RESULTS'
            size = max([o + self.syms[n].size() for o, n in g] + [blocks.get(r, 0)]) - lo
            for o, n in g:
                self.syms[n].base, self.syms[n].off = label, o - lo
            out.append([label, region, size, {}])
        for s in self.syms.values():
            if s.cls in ('DSCALAR', 'DARRAY', 'DPROC', 'PROC'):
                s.base = s.name
        self.blocks = out

    def initial(self):
        """DATA (pp.20-21).  CHOSEN: a literal keeps its own form, whatever
        the variable's type; p.20 says nothing of a conversion."""
        by = {b[0]: b for b in self.blocks}
        for card, (lst, vals) in self.data:
            self.card = card
            places = []
            for x in lst:
                self.data_places(x, {}, places)
            words = []
            for rep, t, v in vals:
                w = {'I': lambda: [int_word(int(v))], 'R': lambda: [real_word(v)],
                     'L': lambda: [int(v) << 4], 'H': lambda: text_words(v)}[t]()
                words += w * int(rep)
            # p.20: a longer list or longer data is ignored from there on
            for (s, o), w in zip(places, words):
                b = by[s.base]
                if b[1] == '//':
                    self.err('DATA in blank COMMON (p.20)')
                b[3][s.off + o] = w

    def data_places(self, x, env, out):
        if isinstance(x, str):
            s = self.data_sym(x)
            if s.dims:
                self.err('the array %s is not subscripted in a DATA list (p.20)' % x)
            out.append((s, 0))
        elif x[0] == 'LIST':
            for y in x[1:]:
                self.data_places(y, env, out)
        elif x[0] == 'DO':
            m1, m2, m3 = (self.data_value(y, env) for y in x[3:])
            i = m1
            while True:
                for y in x[1]:
                    self.data_places(y, dict(env, **{x[2]: i}), out)
                i += m3
                if i > m2:
                    break
        else:
            s = self.data_sym(x[1])
            subs = [self.data_value(y, env) for y in x[2:]]
            if len(subs) != len(s.dims):
                self.err('%s has %d dimensions' % (x[1], len(s.dims)))
            out.append((s, self.element(x[1], subs)))

    def data_sym(self, n):
        if n not in self.syms or self.syms[n].cls not in ('SCALAR', 'ARRAY'):
            self.err('DATA for %s, which is not a variable of the program' % n)
        return self.syms[n]

    def data_value(self, e, env):
        if isinstance(e, str):
            if e not in env:
                self.err('%s in a DATA list is not a constant or an index (p.20)' % e)
            return env[e]
        if e[0] == 'I':
            return int(e[1])
        a, b = self.data_value(e[1], env), self.data_value(e[2], env)
        return {'+': a + b, '-': a - b, '*': a * b}[e[0]]

    # ---- the phase ------------------------------------------------------------------
    def run(self):
        self.declare()
        for _, (lst, _) in self.data:
            self.data_names(lst)
        self.statement_functions()
        body = []
        for card, lab, op in self.body:
            self.card = card
            body.append(['STMT', card, lab, self.statement(op)])
        self.allocate()
        self.initial()
        if self.kind == 'FUNCTION':
            self.type = self.syms[self.name].type
        out = [['UNIT', self.kind, self.name, self.type, self.dummies]]
        for n in self.order:
            s = self.syms[n]
            if s.cls:
                out.append(['SYM', n, s.type, s.cls, s.base, s.off, s.dims])
        for label, region, size, init in self.blocks:
            runs, last = [], None
            for o in sorted(init):
                if last is None or o != last + 1:
                    runs.append([str(o)])
                runs[-1].append('%022o' % init[o])
                last = o
            out.append(['BLOCK', label, region, size, runs])
        for n, (t, ds, e) in self.stfns.items():
            out.append(['STFN', n, t, [[d.base, d.type] for d in ds], e])
        return [dump(x) for x in out + body]

    def data_names(self, lst):
        for x in lst:
            if isinstance(x, str):
                s = self.sym(x)
                s.cls = s.cls or ('ARRAY' if s.dims else 'SCALAR')
            elif x[0] == 'REF':
                self.sym(x[1])
            elif x[0] == 'DO':
                self.data_names(x[1])
            else:
                self.data_names(x[1:])


def run(lines):
    return Glean(lines).run()
