#!/usr/bin/env python3
r"""Qute version 1.0, rebuilt from its operating manual (IFS 26, REC-A4).

Qute is a functional language based on unification (Sato and Sakurai,
University of Tokyo).  Its 1985 system ran in DEC-10 Prolog on a DEC-2060
under TOPS-20, a machine this project does not have, and no Qute code is
held.  This is a standalone interpreter written to the manual.

    python3 -I psi/qute.py                    the top level, at a terminal
    python3 -I psi/qute.py FILE...            consult FILEs first
    python3 -I psi/qute.py --log prolog.log   keep a log (TR-106 p. 22)

SOURCES.  TR-106, "Qute 処理系操作説明書" (April 1985,
docs/nonlocal/lit/trtm/tr0106.pdf): page numbers below are its PRINTED
pages (PDF page = printed + 3).  TR-016 is the older language paper; where
the two differ TR-106 says so (pp. 8, 11) and TR-106 is followed.

LABELS.  RM = RECONSTRUCTED-FROM-MANUAL (the page is given), INFERENCE (read
between the manual's lines), OURS (our choice).  The HOST is OURS: Python
instead of DEC-10 Prolog.  Everything the manual states about the language
and the top level is RM; psi/readme/qute.md has the table.

HOW IT EVALUATES (OURS mechanism, RM behaviour).
  Values ("patterns", p. 4) are symbols, pairs, ands, functions and
  variables.  Evaluable subexpressions (pp. 8-10) are tasks on one FIFO
  queue, so `a, b` runs its sides in parallel and fairly (an endless
  producer does not starve its consumer: pp. 32-33).
  The if part of an if-then-else and the body of a negation are evaluated
  independently (p. 13: "bindings made meanwhile do not affect the other
  subexpressions") in a World of their own.  A binding of a variable of an
  enclosing World is kept in the inner World's `local` table.  The rule's
  test "V sigma is a variant of V" is then: evaluation finished and `local`
  empty.  When an outer variable is bound later, the local entries are
  unified again, never the if part itself (p. 17: "evaluated only once").
"""
import collections
import sys
import time

BANNER = 'Qute version 1.0'                                     # p. 18
RESERVED = ('lambda', 'if', 'then', 'else', 'fail')             # p. 15


# ---------------------------------------------------------------- values
class Sym(str):
    """A string constant.  nil and unit are the strings "[]" and "()":
    'the implementation identifies () with "()" and [] with "[]"' (p. 15)."""
    __slots__ = ()


NIL = Sym('[]')
UNIT = Sym('()')


class Global:
    __slots__ = ('name',)

    def __init__(self, name):
        self.name = name


class Pair:                       # [a . b]
    __slots__ = ('a', 'b')

    def __init__(self, a, b):
        self.a, self.b = a, b


class And:                        # a, b
    __slots__ = ('a', 'b')

    def __init__(self, a, b):
        self.a, self.b = a, b


class Fun:                        # lambda a . b, closed over its frames
    __slots__ = ('arg', 'body', 'env')

    def __init__(self, arg, body, env):
        self.arg, self.body, self.env = arg, body, env


class Var:
    __slots__ = ('name', 'owner', 'ref', 'tasks', 'worlds')

    def __init__(self, name, owner):
        self.name, self.owner, self.ref = name, owner, None
        self.tasks = []           # tasks to run again when bound
        self.worlds = []          # Worlds holding this variable in `local`


class Frame:
    """One scope: its variables are made when first met."""
    __slots__ = ('vars', 'up', 'world')

    def __init__(self, up, world):
        self.vars, self.up, self.world = {}, up, world


class QuteSyntaxError(Exception):
    def __init__(self, before, after):
        Exception.__init__(self, before)
        self.before, self.after = before, after


class Leave(Exception):
    """exit: to the monitor level; abort: to Prolog's top level (p. 21)."""


# ---------------------------------------------------------------- reader
class Reader:
    """Tokens on demand from a line source; `line()` gives '' at the end."""
    TWO = ('<-',)
    ONE = '()[]<>,;=~+-@/*.#'

    def __init__(self, line):
        self.line, self.buf, self.pos = line, '', 0
        self.tok = None
        self.start = 0            # where the current statement begins

    def fresh(self):
        """Forget what was read; a statement begins at the next token."""
        self.buf, self.pos, self.start = self.buf[self.pos:], 0, 0
        self.tok = None

    def more(self):
        s = self.line()
        self.buf += s
        return bool(s)

    def ch(self, k=0):
        while self.pos + k >= len(self.buf):
            if not self.more():
                return ''
        return self.buf[self.pos + k]

    def next(self):
        while True:
            c = self.ch()
            if c == '%':
                while self.ch() not in ('\n', ''):
                    self.pos += 1
            elif c and c.isspace():
                self.pos += 1
            else:
                break
        at = self.pos
        if c == '':
            return ('eof', '', at)
        if c.isdigit():
            while self.pos < len(self.buf) and self.buf[self.pos].isdigit():
                self.pos += 1
            return ('int', int(self.buf[at:self.pos]), at)
        if c == '"':
            self.pos += 1
            out = []
            while True:
                c = self.ch()
                if c == '':
                    return ('bad', '"', at)
                self.pos += 1
                if c == '\\':
                    out.append(self.ch())
                    self.pos += 1
                elif c == '"':
                    return ('str', Sym(''.join(out)), at)
                else:
                    out.append(c)
        if c.isalpha() and c.isascii():
            while self.pos < len(self.buf) and (
                    self.buf[self.pos].isalnum() or self.buf[self.pos] == '_'):
                self.pos += 1
            w = self.buf[at:self.pos]
            if w in RESERVED:
                return ('op', w, at)
            # pure: upper case first, or one letter and digits (pp. 2, 47)
            pure = w[0].isupper() or len(w) == 1 or w[1:].isdigit()
            return ('var' if pure else 'glob', w, at)
        for t in self.TWO:
            if c == t[0] and self.ch(1) == t[1]:
                self.pos += 2
                return ('op', t, at)
        self.pos += 1
        return ('op', c, at) if c in self.ONE else ('bad', c, at)

    def peek(self):
        if self.tok is None:
            self.tok = self.next()
        return self.tok

    def take(self):
        t = self.peek()
        self.tok = None
        return t

    def at(self, *ops):
        t = self.peek()
        return t[0] == 'op' and t[1] in ops

    def want(self, op):
        if not self.at(op):
            self.error()
        self.tok = None

    def error(self):
        """The text read so far, `***here***`, the rest (p. 20)."""
        t = self.peek()
        before = self.buf[self.start:t[2]]
        self.pos = t[2]
        rest = []
        while True:               # to the full stop that ends the statement
            c = self.ch()
            if c == '':
                break
            self.pos += 1
            if c == '.' and (self.pos >= len(self.buf)
                             or self.buf[self.pos].isspace()):
                break
            rest.append(c)
        self.tok = None
        raise QuteSyntaxError(before.strip(), ''.join(rest).strip())

    # ---- the grammar of appendix A (p. 47), one method per production.
    # An expression is a tuple; the first item says which.
    def toplevel(self):
        """('def', name, arg, body), an expression, or None at the end."""
        if self.peek()[0] == 'eof':
            return None
        self.start = self.peek()[2]
        e = self.exp()
        if self.at('<-'):
            if e[0] != 'app' or e[1][0] != 'glob':
                self.error()      # only a global's definition (p. 15)
            self.take()
            e = ('def', e[1][1], e[2], self.exp())
        t = self.peek()
        if not (t[0] == 'op' and t[1] == '.'):
            self.error()
        self.tok = None
        return e

    def exp(self):                # <seqand>, to the right (p. 4)
        a = self.and_()
        if self.at(';'):
            self.take()
            return ('seq', a, self.exp())
        return a

    def and_(self):
        a = self.ifthenelse()
        if self.at(','):
            self.take()
            return ('and', a, self.and_())
        return a

    def ifthenelse(self):
        if self.at('if'):
            self.take()
            a = self.exp()
            self.want('then')
            b = self.exp()
            self.want('else')
            return ('if', a, b, self.exp())
        return self.unification()

    def unification(self):
        a = self.negation()
        if self.at('='):
            self.take()
            return ('eq', a, self.unification())
        return a

    def negation(self):
        if self.at('~'):
            self.take()
            return ('not', self.negation())
        return self.function()

    def function(self):
        if self.at('lambda'):
            self.take()
            a = self.exp()
            self.want('.')
            return ('lam', a, self.exp())
        return self.binop1()

    def binop1(self):             # to the RIGHT, as appendix A prints it
        a = self.binop2()
        if self.at('+', '-'):
            op = self.take()[1]
            return ('op', op, a, self.binop1())
        return a

    def binop2(self):
        a = self.unop()
        if self.at('@', '/'):
            op = self.take()[1]
            return ('op', op, a, self.binop2())
        return a

    def unop(self):
        if self.at('+', '-'):
            op = self.take()[1]
            return ('op', op, ('sym', 0), self.unop())
        return self.application()

    def application(self):        # to the left (p. 4)
        a = self.list_()
        while (self.peek()[0] in ('int', 'str', 'var', 'glob')
               or self.at('(', '[', '<', '*', '#', 'fail')):
            a = ('app', a, self.list_())
        return a

    def list_(self):
        t = self.peek()
        if self.at('*'):
            self.take()
            return ('sym', NIL)
        if not self.at('['):
            return self.block()
        self.take()
        items, tail = [], ('sym', NIL)
        if not self.at(']', '.'):
            items.append(self.unification())
            while self.at(','):
                self.take()
                items.append(self.unification())
        if self.at('.'):
            self.take()
            tail = self.unification()
        self.want(']')
        for i in reversed(items):
            tail = ('pair', i, tail)
        return tail

    def block(self):
        if self.at('<'):          # <a> is (lambda () . a) () (p. 3)
            self.take()
            a = self.exp()
            self.want('>')
            return ('app', ('lam', ('sym', UNIT), a), ('sym', UNIT))
        return self.group()

    def group(self):
        t = self.peek()
        if t[0] in ('int', 'str'):
            self.take()
            return ('sym', t[1])
        if t[0] == 'var':
            self.take()
            return ('var', t[1], 0)
        if t[0] == 'glob':
            self.take()
            return ('glob', t[1])
        if self.at('#'):
            n = 0
            while self.at('#'):
                self.take()
                n += 1
            t = self.peek()
            if t[0] != 'var':     # # stands before a non-global only (p. 2)
                self.error()
            self.take()
            return ('var', t[1], n)
        if self.at('fail'):       # fail is (0 = 1) (p. 3)
            self.take()
            return ('eq', ('sym', 0), ('sym', 1))
        if self.at('('):
            self.take()
            if self.at(')'):
                self.take()
                return ('sym', UNIT)
            e = self.exp()
            self.want(')')
            return e
        self.error()


# ------------------------------------------------------------- evaluator
class World:
    """An independent evaluation: the top level, an if part, a negation."""
    __slots__ = ('up', 'into', 'local', 'dirty', 'dead', 'done', 'won',
                 'lost', 'calls', 'value')

    def __init__(self, up, won, lost):
        self.up, self.into = up, None
        self.local = {}           # bindings of enclosing Worlds' variables
        self.dirty = self.dead = self.done = False
        self.won, self.lost = won, lost
        self.calls = []           # traced calls not finished yet
        self.value = None


def real(w):
    while w.into is not None:
        w = w.into
    return w


def depth(w):
    n = 0
    w = real(w)
    while w.up is not None:
        w, n = real(w.up), n + 1
    return n


class Machine:
    def __init__(self, out=None):
        self.out = out or sys.stdout.write
        self.funs = {}            # name -> (arg, body)
        self.traced = set()
        self.timer = False
        self.limit = None         # rewrites allowed (tests)
        self.reader = None        # read() reads here
        self.builtins = {
            'mod': self.b_mod, 'gt': self.b_cmp, 'lt': self.b_cmp,
            'ge': self.b_cmp, 'le': self.b_cmp, 'read': self.b_read,
            'write': self.b_write, 'nl': self.b_nl,
            'consult': self.b_load, 'compile': self.b_load,
            'listing': self.b_listing, 'trace': self.b_trace,
            'notrace': self.b_trace, 'timer': self.b_timer,
            'reset': self.b_reset, 'abort': self.b_leave,
            'exit': self.b_leave}

    # ---- variables
    def var(self, env, name, up):
        while up and env.up is not None:
            env, up = env.up, up - 1
        # more #s than scopes: the variable renaming would leave (p. 10)
        key = '#' * up + name
        v = env.vars.get(key)
        if v is None:
            v = env.vars[key] = Var(key, env.world)
        return v

    def deref(self, t, w):
        while type(t) is Var:
            if t.ref is not None:
                t = t.ref
                continue
            own = real(t.owner)
            u = real(w)
            while u is not own:
                if t in u.local:
                    t = u.local[t]
                    break
                if u.up is None:
                    return t
                u = real(u.up)
            else:
                return t
        return t

    def bind(self, v, t, w):
        w = real(w)
        if real(v.owner) is w:
            v.ref = t
        else:
            w.local[v] = t
            v.worlds.append(w)
            if type(t) is Var:
                t.worlds.append(w)
        tasks, v.tasks = v.tasks, []
        self.queue.extend(tasks)
        for u in v.worlds:
            u = real(u)
            if u is not w and u.local and not u.dirty:
                u.dirty = True
                self.queue.append((u, self.check, (u,)))

    def unify(self, a, b, w):
        todo = [(a, b)]
        while todo:
            a, b = todo.pop()
            a, b = self.deref(a, w), self.deref(b, w)
            if a is b:
                continue
            ta, tb = type(a), type(b)
            if ta is Var or tb is Var:
                if ta is not Var or (tb is Var
                                     and depth(b.owner) > depth(a.owner)):
                    a, b = b, a   # bind the inner World's variable
                self.bind(a, b, w)
            elif ta is not tb:
                return False
            elif ta is Pair or ta is And:
                todo += [(a.b, b.b), (a.a, b.a)]
            elif ta is Global:    # only the same global (p. 16)
                if a.name != b.name:
                    return False
            elif ta is Fun:
                if not self.same(a.arg, a.env, b.arg, b.env, 0, todo) or \
                   not self.same(a.body, a.env, b.body, b.env, 0, todo):
                    return False
            elif a != b:
                return False
        return True

    def same(self, x, ex, y, ey, level, todo):
        """Functions unify when they read the same but for free patterns,
        and those unify (p. 7, example 1; extended over TR-016, p. 8)."""
        if x[0] != y[0]:
            return False
        if x[0] == 'var':
            if (x[2] > level) != (y[2] > level):
                return False
            if x[2] > level:      # leaves the function: a free pattern
                todo.append((self.var(ex, x[1], x[2] - level - 1),
                             self.var(ey, y[1], y[2] - level - 1)))
                return True
            return x == y
        if len(x) != len(y):
            return False
        for i, (p, q) in enumerate(zip(x[1:], y[1:])):
            if type(p) is tuple:
                inner = level + (x[0] == 'lam' or (x[0] == 'if' and i < 2))
                if not self.same(p, ex, q, ey, inner, todo):
                    return False
            elif type(p) is not type(q) or p != q:
                return False
        return True

    # ---- evaluation: ev calls k(value) with e's pattern
    def ev(self, e, env, w, k):
        op = e[0]
        if op == 'sym':
            k(e[1])
        elif op == 'var':
            k(self.var(env, e[1], e[2]))
        elif op == 'glob':
            k(Global(e[1]))
        elif op == 'lam':
            k(Fun(e[1], e[2], env))
        elif op == 'pair':
            self.both(e[1], e[2], env, w, lambda a, b: k(Pair(a, b)))
        elif op == 'and':
            self.both(e[1], e[2], env, w, lambda a, b: k(And(a, b)))
        elif op == 'eq':          # rule (1), p. 11
            def eq(a, b):
                if self.unify(a, b, w):
                    self.later(w, k, a)
                else:
                    self.fail(w)
            self.both(e[1], e[2], env, w, eq)
        elif op == 'seq':         # rule (2), p. 12
            self.ev(e[1], env, w, lambda _: self.later(
                w, self.ev, e[2], env, w, k))
        elif op == 'app':
            self.both(e[1], e[2], env, w,
                      lambda f, a: self.later(w, self.apply, f, a, w, k))
        elif op == 'op':
            self.both(e[2], e[3], env, w,
                      lambda a, b: self.later(w, self.arith, e[1], a, b, w, k))
        elif op == 'if':          # rule (4), p. 13
            def won(inner):
                self.later(w, self.ev, e[2], inner, w, k)
            self.guard(e[1], None, env, w, won,
                       lambda: self.later(w, self.ev, e[3], env, w, k))
        elif op == 'not':         # rule (5), p. 14: no scope of its own
            self.guard(e[1], env, env, w, lambda _: self.fail(w),
                       lambda: self.later(w, k, UNIT))

    def both(self, x, y, env, w, k):
        got = [None, None]
        left = [2]

        def slot(i):
            def put(v):
                got[i] = v
                left[0] -= 1
                if not left[0]:
                    k(got[0], got[1])
            return put
        self.ev(x, env, w, slot(0))
        self.ev(y, env, w, slot(1))

    def later(self, w, f, *a):
        self.queue.append((w, f, a))

    def guard(self, e, env, outer, w, won, lost):
        u = World(w, None, lost)
        inner = env if env is not None else Frame(outer, u)
        u.won = lambda: won(inner)

        def finished(v):
            u.done = True
            self.check(u)
        self.later(u, self.ev, e, inner, u, finished)

    def check(self, u):
        """The if part ended: rewrite when it bound nothing outside."""
        if u.done and not u.local and u.into is None:
            p = real(u.up)
            p.calls += u.calls
            u.into = p
            u.won()

    def fail(self, w):
        w = real(w)
        if w.dead:
            return
        w.dead = True
        for n, name in reversed(w.calls):
            self.out('%d<  %s  fail:\n' % (n, name))            # p. 23
        w.calls = []
        if w.lost:
            w.lost()

    def settle(self, w):
        """Is w still wanted?  Unify again, from the outside in, the local
        bindings of every World whose outer variables were bound."""
        chain = []
        u = real(w)
        while True:
            if u.dead:
                return False
            chain.append(u)
            if u.up is None:
                break
            u = real(u.up)
        for u in reversed(chain):
            if u.dirty:
                u.dirty = False
                entries, u.local = list(u.local.items()), {}
                for v, t in entries:
                    if not self.unify(v, t, u):
                        self.fail(u)
                        return False
        return True

    def run(self, e):
        """('succ', value), ('fail', None) or ('suspend', None) (p. 8)."""
        self.queue = collections.deque()
        self.ncalls = 0
        self.debug = False
        root = World(None, None, None)

        def finished(v):
            root.done, root.value = True, v
        self.later(root, self.ev, e, Frame(None, root), root, finished)
        steps = 0
        while self.queue:
            w, f, a = self.queue.popleft()
            if not self.settle(w):
                if root.dead:
                    return 'fail', None
                continue
            f(*a)
            if root.dead:
                return 'fail', None
            steps += 1
            if self.limit and steps > self.limit:
                raise KeyboardInterrupt
        return ('succ', root.value) if root.done else ('suspend', None)

    # ---- application: rule (3), p. 12
    def wait(self, v, w, f, *a):
        v.tasks.append((w, f, a))

    def apply(self, f, a, w, k):
        f = self.deref(f, w)
        if type(f) is Var:        # r3: it may become a function
            self.wait(f, w, self.apply, f, a, w, k)
        elif type(f) is Fun:
            self.enter(f.arg, f.body, f.env, a, w, k)
        elif type(f) is not Global:
            self.fail(w)          # r2
        elif f.name in self.funs:
            arg, body = self.funs[f.name]
            if f.name in self.traced:
                n, self.ncalls = self.ncalls, self.ncalls + 1
                self.out('%d>  %s  %s\n' % (n, f.name, self.show(a, w)))
                call, k0 = (n, f.name), k
                real(w).calls.append(call)

                def k(v):
                    real(w).calls.remove(call)
                    self.out('%d<  %s  %s    =  %s\n' % (
                        n, f.name, self.show(a, w), self.show(v, w)))
                    k0(v)
            self.enter(arg, body, None, a, w, k)
        elif f.name in self.builtins:
            self.builtins[f.name](f.name, a, w, k)
        else:                     # pp. 16, 21
            self.out('% Unknown procedure:S' + f.name + '/5\n'
                     '% Failing back....\n')
            if not self.debug:
                self.debug = True
                self.out('Debug mode switched on\n')
            self.fail(w)

    def enter(self, arg, body, env, a, w, k):
        inner = Frame(env, w)

        def bound(p):
            if self.unify(p, a, w):
                self.later(w, self.ev, body, inner, w,
                           lambda v: self.later(w, k, v))
            else:
                self.fail(w)
        self.ev(arg, inner, w, bound)

    # ---- built-in functions (pp. 24-26)
    def ints(self, a, b, w, again):
        """Both integers; else fail on a non-integer, or suspend (p. 25)."""
        a, b = self.deref(a, w), self.deref(b, w)
        for x in (a, b):
            if type(x) not in (int, Var):
                self.fail(w)
                return None
        for x in (a, b):
            if type(x) is Var:
                self.wait(x, w, *again)
                return None
        return a, b

    def arith(self, op, a, b, w, k):
        v = self.ints(a, b, w, (self.arith, op, a, b, w, k))
        if v is None:
            return
        a, b = v
        if op == '/' or op == 'mod':
            if b == 0:
                return self.fail(w)                             # OURS
            q = abs(a) // abs(b) * (1 if (a < 0) == (b < 0) else -1)
            k(q if op == '/' else a - q * b)
        else:
            k(a + b if op == '+' else a - b if op == '-' else a * b)

    def two(self, a, w):
        a = self.deref(a, w)
        if type(a) is And:
            return a.a, a.b
        return None

    def b_mod(self, name, a, w, k):
        p = self.two(a, w)
        if p is None:
            return self.wait(self.deref(a, w), w, self.b_mod, name, a, w, k) \
                if type(self.deref(a, w)) is Var else self.fail(w)
        self.arith('mod', p[0], p[1], w, k)

    def b_cmp(self, name, a, w, k):
        p = self.two(a, w)
        if p is None:
            return self.wait(self.deref(a, w), w, self.b_cmp, name, a, w, k) \
                if type(self.deref(a, w)) is Var else self.fail(w)
        v = self.ints(p[0], p[1], w, (self.b_cmp, name, a, w, k))
        if v is None:
            return
        x, y = v
        if {'gt': x > y, 'lt': x < y, 'ge': x >= y, 'le': x <= y}[name]:
            k(UNIT)
        else:
            self.fail(w)

    def b_read(self, name, a, w, k):
        # the manual names read() only; it reads one expression to its full
        # stop and evaluates it: INFERENCE
        e = self.reader.toplevel() if self.reader else None
        if e is None or e[0] == 'def':
            return self.fail(w)
        self.ev(e, Frame(None, w), w, k)

    def b_write(self, name, a, w, k):
        self.out(self.show(a, w))
        k(a)                      # its value: INFERENCE (trace returns too)

    def b_nl(self, name, a, w, k):
        self.out('\n')
        k(UNIT)

    def names(self, a, w, kind):
        a = self.deref(a, w)
        if type(a) is kind and a != NIL and a != UNIT:
            return [a]
        out = []
        while type(a) is Pair:
            x = self.deref(a.a, w)
            if type(x) is not kind:
                return None
            out.append(x)
            a = self.deref(a.b, w)
        return out if a == NIL else None

    def b_load(self, name, a, w, k):
        files = self.names(a, w, Sym)
        if files is None:
            return self.fail(w)
        for f in files:
            try:
                with open(f, encoding='utf-8') as fh:
                    text = fh.read()
            except OSError:
                self.out('% file ' + f + ' not found\n')        # OURS words
                return self.fail(w)
            # expressions in a file run on consult, not on compile (p. 20)
            self.load(text, execute=name == 'consult')
        k(a)

    def load(self, text, execute=True):
        """Statements of a file, each one's evaluation on its own."""
        src = [text]
        rd = Reader(lambda: src.pop() if src else '')
        keep = [getattr(self, x, None) for x in ('queue', 'ncalls', 'debug')]
        while True:
            rd.fresh()
            try:
                e = rd.toplevel()
            except QuteSyntaxError as x:
                self.syntax(x)
                continue
            if e is None:
                break
            if e[0] == 'def' or execute:
                self.statement(e)
        self.queue, self.ncalls, self.debug = keep

    def b_listing(self, name, a, w, k):
        x = self.deref(a, w)
        if x == UNIT:
            names = list(self.funs)
        elif type(x) is Global and x.name in self.funs:
            names = [x.name]
        else:
            return self.fail(w)
        for n in names:           # the layout is OURS
            arg, body = self.funs[n]
            text = source(arg, 9)
            self.out('%s%s%s <-\n        %s.\n' % (
                n, '' if text[0] in '([' else ' ', text, source(body, 0)))
        k(a)

    def b_trace(self, name, a, w, k):
        x = self.deref(a, w)
        if name == 'notrace' and x == UNIT:                     # p. 23
            names = sorted(self.traced)
        else:
            names = self.names(a, w, Global)
            if names is None:
                return self.fail(w)
            names = [g.name for g in names]
            if any(n in self.builtins and n not in self.funs for n in names):
                return self.fail(w)   # not for system functions (p. 22)
        for n in names:
            if name == 'trace':
                self.traced.add(n)
                self.out('FUNCTION <%s> HAS TRACER\n' % n)      # p. 24
            else:
                self.traced.discard(n)
                self.out('FUNCTION <%s> HAS NO TRACER\n' % n)   # OURS words
        k(a)

    def b_timer(self, name, a, w, k):
        x = self.deref(a, w)
        if x not in ('on', 'off') or type(x) is not Sym:
            return self.fail(w)
        self.timer = x == 'on'
        k(a)

    def b_reset(self, name, a, w, k):
        self.funs.clear()
        self.traced.clear()
        self.timer = False
        k(a)

    def b_leave(self, name, a, w, k):
        raise Leave(name)

    # ---- the top level
    def statement(self, e):
        if e[0] == 'def':
            # a user definition hides a built-in of that name: INFERENCE
            self.funs[e[1]] = (e[2], e[3])   # the latest stays (p. 19)
            self.out('function <%s> is defined\n' % e[1])       # p. 24
            return
        t0 = time.time()
        how, v = self.run(e)
        self.out('succ: %s\n' % self.show(v) if how == 'succ'
                 else how + ':\n')                              # p. 20
        if self.debug:
            self.out('Debug mode switched off\n')               # p. 21
        if self.timer:                                          # OURS words
            self.out('time: %d msec\n' % ((time.time() - t0) * 1000))

    def syntax(self, x):                                        # p. 20-21
        self.out('******SYNTAX ERROR******\n%s\n***here***\n' % x.before)
        if x.after:
            self.out(x.after + '\n')

    # ---- output
    def show(self, t, w=None, names=None, prec=0):
        """A pattern as read back.  prec 1: inside a list or an and."""
        names = {} if names is None else names
        if w is not None:
            t = self.deref(t, w)
        else:
            while type(t) is Var and t.ref is not None:
                t = t.ref
        if type(t) is Var:
            if t not in names:    # two variables of one name: X, X0 (p. 10)
                n, i, used = t.name, 0, set(names.values())
                while n in used:
                    n, i = t.name + str(i), i + 1
                names[t] = n
            return names[t]
        if type(t) is int:
            return str(t)
        if type(t) is Sym:
            if t == NIL:
                return '*'
            if t == UNIT:
                return '()'
            return '"' + t.replace('\\', '\\\\').replace('"', '\\"') + '"'
        if type(t) is Global:
            return t.name
        if type(t) is And:
            s = []
            while type(t) is And:
                s.append(self.show(t.a, w, names, 1))
                t = self.deref(t.b, w) if w is not None else walk(t.b)
            s.append(self.show(t, w, names, 0))  # a function may end it
            s = ', '.join(s)
            return '(' + s + ')' if prec else s
        if type(t) is Pair:
            s = []
            while type(t) is Pair:
                s.append(self.show(t.a, w, names, 1))
                t = self.deref(t.b, w) if w is not None else walk(t.b)
            if t == NIL and type(t) is Sym:
                return '[' + ', '.join(s) + ']'
            return '[' + ', '.join(s) + '.' + self.show(t, w, names, 1) + ']'
        # a function: its text, free patterns replaced (pp. 7, 10)
        def free(name, n, level):
            v = self.var(t.env, name, n - level - 1) if t.env else None
            if v is None:
                return '#' * n + name
            x = self.deref(v, w) if w is not None else walk(v)
            if type(x) in (int, Sym, Global):
                return self.show(x, w, names, 1)
            if type(x) is Fun and x.env is t.env:
                return '#' * n + name            # an infinite pattern
            return '#' * (n - level) + self.show(x, w, names, 1)
        s = source(('lam', t.arg, t.body), 0, free)
        return '(' + s + ')' if prec else s


def walk(t):
    while type(t) is Var and t.ref is not None:
        t = t.ref
    return t


def source(e, prec, free=None, level=0):
    """An expression as text (listing, functions).  The precedences are
    appendix A's: 0 exp, 1 and, 2 if, 3 =, 4 ~, 5 lambda, 6 +, 7 @, 8
    application, 9 list."""
    def sub(x, p, lv=level):
        return source(x, p, free, lv)
    op = e[0]
    if op == 'sym':
        if type(e[1]) is int:
            return str(e[1])
        return {NIL: '[]', UNIT: '()'}.get(e[1], '"%s"' % e[1].replace(
            '\\', '\\\\').replace('"', '\\"'))
    if op == 'glob':
        return e[1]
    if op == 'var':
        if free and e[2] > level - 1 and level:
            return free(e[1], e[2], level - 1)
        return '#' * e[2] + e[1]
    if op == 'pair':
        s = []
        while e[0] == 'pair':
            s.append(sub(e[1], 3))
            e = e[2]
        return '[%s%s]' % (', '.join(s), '' if e == ('sym', NIL)
                           else ' . ' + sub(e, 3))
    mine, s = {
        'seq': lambda: (0, sub(e[1], 1) + '; ' + sub(e[2], 0)),
        'and': lambda: (1, sub(e[1], 3) + ', ' + sub(e[2], 1)),
        'if': lambda: (2, 'if %s then %s else %s' % (
            sub(e[1], 0, level + 1), sub(e[2], 0, level + 1), sub(e[3], 0))),
        'eq': lambda: (3, 'fail' if e[1:] == (('sym', 0), ('sym', 1))
                       else sub(e[1], 4) + ' = ' + sub(e[2], 3)),
        'not': lambda: (4, '~' + sub(e[1], 4)),
        'lam': lambda: (5, 'lambda %s . %s' % (
            sub(e[1], 1, level + 1), sub(e[2], 6, level + 1))),
        'op': lambda: (6 if e[1] in '+-' else 7, '%s %s %s' % (
            sub(e[2], 7 if e[1] in '+-' else 8), e[1],
            sub(e[3], 6 if e[1] in '+-' else 7))),
        'app': lambda: (8, sub(e[1], 8) + (
            sub(e[2], 9) if e[2][0] == 'and' or e[2] == ('sym', UNIT)
            else ' ' + sub(e[2], 9))),
    }[op]()
    return '(' + s + ')' if mine < prec and s != 'fail' else s


class Session:
    """The top level over a line source.  `line(prompt)` returns the next
    line with its newline, or '' at the end of input."""

    def __init__(self, line, out):
        self.machine = Machine(out)
        self.out = out
        self.line = line

    def source(self, prompt):
        def get():
            s = self.line(prompt)
            if '\x1a' in s:       # C-Z at the prompt: Prolog's top level
                raise Leave('abort')
            return s
        return get

    def run(self):
        self.out(BANNER + '\n')
        m = self.machine
        while True:
            rd = m.reader = Reader(self.source('> '))
            try:
                while True:
                    rd.fresh()
                    try:
                        e = rd.toplevel()
                        if e is None:
                            return
                        m.statement(e)
                    except QuteSyntaxError as x:
                        m.syntax(x)
                    except KeyboardInterrupt:
                        self.out('\n% interrupted\n')           # OURS words
            except Leave as x:
                if str(x) == 'exit' or not self.prolog():
                    return

    def prolog(self):
        """DEC-10 Prolog's top level: only `qute.` is answered; the
        definitions are kept (p. 18).  The prompt is the manual's."""
        while True:
            s = self.line('?-')
            if s == '':
                return False
            if s.strip().rstrip('.').strip() == 'qute':
                return True
            if s.strip():
                self.out('% only qute. is known here\n')        # OURS


def transcript(text, limit=None, files=()):
    """The session a terminal would show for the typed `text`."""
    out = []
    lines = text.splitlines(True)

    def line(prompt):
        if not lines:
            return ''
        s = lines.pop(0)
        out.append(prompt + s)
        return s
    s = Session(line, out.append)
    s.machine.limit = limit
    for f in files:
        with open(f, encoding='utf-8') as fh:
            s.machine.load(fh.read())
    out.clear()
    s.run()
    return ''.join(out)


def main(argv):
    log = None
    if '--log' in argv:
        i = argv.index('--log')
        log = open(argv[i + 1], 'a', encoding='utf-8')
        del argv[i:i + 2]
    if any(a.startswith('-') for a in argv):
        print(__doc__)
        return 2

    def out(s):
        sys.stdout.write(s)
        sys.stdout.flush()
        if log:
            log.write(s)

    def line(prompt):
        out(prompt)
        s = sys.stdin.readline()
        if log:
            log.write(s)
        return s
    s = Session(line, out)
    for f in argv:
        with open(f, encoding='utf-8') as fh:
            s.machine.load(fh.read())
    s.run()
    out('\n')
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
