#!/usr/bin/env python3
"""The formula editor (論理式エディタ, RCN-formula_editor), rebuilt from
TR-171 (1986): install, the term reader and writer, the drives.  OURS code;
labels and pages in psi/readme/formula.md; the editor itself is ESP,
psi/formula/program.esp (package `formula`).

    python3 -I psi/formula.py run [move|session|horn|more] [--png DIR]
        a drive from the system menu: p5's move_a, the appendix's session
        (p8-10), its Horn-clause derivation (p10-11), the other commands

OPERATORS.  p5 declares logical_op(120,yfy,and) and op_dcl(100,xfy,//), so
priorities run on the old 1-255 scale (INFERENCE: DEC-10 Prolog's); the
table below is OURS, `.` tighter than `=` because p10's node 2-2 is the
whole right side `x.app(app(y,u),z)`, `/` looser than `+` and `.` because
p6 and p11 write subst(a+b/x) and subst(u.v/x).
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import drawing as D           # noqa: E402  (install helpers, codes, files)

PACKAGE = 'formula'
ITEM = '{"formula editor", formula##formula_editor}'
OPS = {':-': (255, 'xfx'), '->': (230, 'xfy'), '<-': (230, 'xfx'), ',': (250, 'xfy'), ':': (240, 'xfx'),
       '=': (40, 'xfx'), '<': (40, 'xfx'), '>': (40, 'xfx'), '=<': (40, 'xfx'), '>=': (40, 'xfx'),
       '.': (35, 'xfy'), '+': (31, 'yfx'), '-': (31, 'yfx'), '*': (21, 'yfx'), '/': (38, 'yfx'),
       '**': (11, 'xfx')}
INFIX = {'xfx', 'xfy', 'yfx', 'yfy'}
ARG = 249                               # an argument: tighter than the comma

TOKEN = re.compile(r"\s*(?:(\d+)|([A-Za-z][A-Za-z0-9_]*|\$\w+)|'([^']*)'|([()\[\],])|(\.(?=\s*$))|"
                   r"(\.)|([+\-*/<>=:&|~^?@#$\\!;]+))")


class Syntax(ValueError):
    pass


def tokens(s):
    out, i = [], 0
    s = s.rstrip()
    while i < len(s):
        m = TOKEN.match(s, i)
        if not m:
            raise Syntax(s[i:])
        i = m.end()
        num, name, quoted, punct, _end, dot, sym = m.groups()
        if num is not None:
            out.append(('n', int(num)))
        elif name is not None:
            out.append(('a', name))
        elif quoted is not None:
            out.append(('a', quoted))
        elif punct:
            out.append(('p', punct))
        elif dot:
            out.append(('a', '.'))
        elif sym:
            out.append(('a', sym))
    return out


def fn(name, args):
    return ('f', name, list(args))


def read(s, ops=None):
    """a term: an int, a name, or ('f', NAME, [ARGS]); the end `.` may be
    left out (OURS)"""
    ops = OPS if ops is None else ops
    ts = tokens(s)
    pos = [0]

    def peek():
        return ts[pos[0]] if pos[0] < len(ts) else None

    def take(want=None):
        t = peek()
        if t is None or want and t != ('p', want):
            raise Syntax(s)
        pos[0] += 1
        return t

    def args(close):
        out = [expr(ARG)]
        while peek() == ('p', ','):
            take()
            out.append(expr(ARG))
        take(close)
        return out

    def primary(top):
        k, v = take()
        if k == 'n':
            return v, 0
        if k == 'p':
            if v == '(':
                t = expr(255)
                take(')')
                return t, 0
            raise Syntax(s)
        if peek() == ('p', '(') and (v not in ops or v not in INFIX_NOW(ops)):
            take()
            return fn(v, args(')')), 0
        if v == '-' and peek() and peek()[0] == 'n':
            return -take()[1], 0
        if v in ops and ops[v][1] in ('fx', 'fy') and peek() and peek() != ('p', ')') and peek() != ('p', ','):
            p, ty = ops[v]
            if p <= top:
                return fn(v, [expr(p if ty == 'fy' else p - 1)]), p
        return v, 0

    def expr(top):
        left, lp = primary(top)
        while True:
            t = peek()
            if t is None:
                return left
            name = t[1] if t[0] == 'a' else ',' if t == ('p', ',') else None
            if name not in ops:
                return left
            p, ty = ops[name]
            if p > top or ty in ('fx', 'fy') or lp > (p if ty in ('yfx', 'yfy', 'yf') else p - 1):
                return left
            take()
            if ty in ('xf', 'yf'):
                left, lp = fn(name, [left]), p
                continue
            right = expr(p if ty in ('xfy', 'yfy') else p - 1)
            left, lp = normal(fn(name, [left, right]), ops), p
    t = expr(255)
    if pos[0] != len(ts):
        raise Syntax(s)
    return t


def INFIX_NOW(ops):
    return {n for n, (_p, t) in ops.items() if t in INFIX}


def normal(t, ops=None):
    """an associative operator's chain to the right (p5: (A and B) and C
    and A and (B and C) are one formula)"""
    ops = OPS if ops is None else ops
    if not isinstance(t, tuple):
        return t
    _f, n, a = t
    if len(a) == 2 and ops.get(n, (0, ''))[1] == 'yfy' and isinstance(a[0], tuple) and a[0][1] == n \
            and len(a[0][2]) == 2:
        x, y = a[0][2]
        return normal(fn(n, [x, normal(fn(n, [y, a[1]]), ops)]), ops)
    return t


def write(t, ops=None, top=255):
    ops = OPS if ops is None else ops
    if not isinstance(t, tuple):
        s = str(t)
        return "'%s'" % s if isinstance(t, str) and not re.fullmatch(
            r"[A-Za-z$][A-Za-z0-9_]*|[+\-*/<>=:&|~^?@#\\!;.]+|,", s) else s
    _f, n, a = t
    p, ty = ops.get(n, (0, ''))
    word = n[0].isalpha()
    if len(a) == 2 and ty in INFIX:
        left = write(a[0], ops, p if ty in ('yfx', 'yfy') else p - 1)
        right = write(a[1], ops, p if ty in ('xfy', 'yfy') else p - 1)
        s = left + (' %s ' % n if word else n) + right
    elif len(a) == 1 and ty in ('fx', 'fy'):
        s = n + (' ' if word else '') + write(a[0], ops, p if ty == 'fy' else p - 1)
    elif len(a) == 1 and ty in ('xf', 'yf'):
        s = write(a[0], ops, p if ty == 'yf' else p - 1) + (' ' if word else '') + n
    else:
        return '%s(%s)' % (write(n), ','.join(write(x, ops, ARG) for x in a))
    return '(%s)' % s if p > top else s


# --------------------------------------------------------------- the models

def models(K):
    C = PACKAGE + '##formula_io'
    new = {}

    def plain(v):
        v = K.deref(v)
        if isinstance(v, K.Str):
            return D.text_of(v.codes())
        if isinstance(v, K.Atom):
            return [] if v.name == '[]' else v.name
        if v is K.NIL:
            return []
        if isinstance(v, K.Cons):
            out = []
            while isinstance(v, K.Cons):
                out.append(plain(v.args[0]))
                v = K.deref(v.args[1])
            return out
        if isinstance(v, K.Var):
            return '_'
        if hasattr(v, 'args'):
            a = [plain(x) for x in v.args]
            if len(a) == 3 and a[0] == 'f':
                return ('f', a[1], a[2])
            return tuple(a)
        return v

    def term(v):
        if isinstance(v, str):
            return K.Atom(v)
        if isinstance(v, tuple):
            return K.Vec([term(x) for x in v])
        if isinstance(v, list):
            out = K.NIL
            for x in reversed(v):
                out = K.Cons(term(x), out)
            return out
        return v

    def string(s):
        r = K.Str('')
        r.set_codes(D.codes(s))
        return r

    def model(name, arity, out=False):
        def deco(f):
            def run(m):
                n = arity - 1 - (1 if out else 0)
                r = f(m, *[plain(m.x[i]) for i in range(n)])
                if r is None or r is False:
                    return m.fail()
                if out and not m.unify(m.x[n], r):
                    return m.fail()
                return m.proceed()
            key = (C, 'class', name, arity)
            assert key in LABELS, 'formula: %r has no label' % (key,)
            new[key] = run
            return f
        return deco

    def path(m, name):
        return D.full_name(m, name, 'wff')

    @model('start', 1)
    def start(m):
        m.formula_ops = dict(OPS)
        return True

    @model('read_term', 3, True)
    def read_term(m, s):
        try:
            return term(read(s, m.formula_ops))
        except Syntax:
            return None

    @model('write_term', 3, True)
    def write_term(m, t):
        return string(write(t, m.formula_ops))

    @model('write_type', 3, True)
    def write_type(m, t):
        return string(write(t, m.formula_ops).replace('_', '?'))

    @model('normal', 3, True)
    def normalised(m, t):
        return term(normal(t, m.formula_ops))

    @model('is_yes', 2)
    def is_yes(m, s):
        return s.strip().rstrip('.') in ('y', 'Y', 'yes')

    @model('names', 3)
    def names(m, pattern, name):
        """`x_` names every name that begins with x (p5)"""
        return pattern == name or pattern.endswith('_') and len(pattern) > 1 and name.startswith(pattern[:-1])

    @model('declare_operator', 4)
    def declare_operator(m, p, ty, op):
        if not (isinstance(p, int) and 1 <= p < 250 and ty in INFIX | {'fx', 'fy', 'xf', 'yf'}
                and isinstance(op, str) and op != ','):
            return False
        m.formula_ops[op] = (p, ty)
        return True

    @model('save_formulas', 3)
    def save_formulas(m, name, fs):
        ops = m.formula_ops
        text = ''.join('%s.\n' % write(('f', name, [f]), ops) for f in fs)
        return D.write_text(m, path(m, name), text)

    @model('load_formulas', 3, True)
    def load_formulas(m, name):
        text = D.read_text(m, path(m, name)) if path(m, name) else None
        out = []
        for ln in (text or '').split('\n'):
            if ln.strip():
                try:
                    t = read(ln, m.formula_ops)
                except Syntax:
                    continue
                if isinstance(t, tuple) and t[1] == name and len(t[2]) == 1:
                    out.append(t[2][0])
        return term(out)
    return new


_RM = 'RECONSTRUCTED-FROM-MANUAL'
LABELS = {(PACKAGE + '##formula_io', 'class', n, a): lab for n, a, lab in [
    ('start', 1, 'OURS (the operator table)'),
    ('read_term', 3, _RM + ' (TR-171 PDF p3: a formula is a Prolog term; the table OURS)'),
    ('write_term', 3, _RM + ' (p4-10, the formulas as printed)'),
    ('write_type', 3, 'OURS'),
    ('normal', 3, _RM + ' (p5: yfy is associative)'),
    ('is_yes', 2, _RM + ' (p8-10 OK(y/n)?)'),
    ('names', 3, _RM + ' (p5: variable(x_))'),
    ('declare_operator', 4, _RM + ' (p5: logical_op, op_dcl)'),
    ('save_formulas', 3, 'INFERENCE (p9 "Do you save the definition ? (y/n)": a file NAME.wff, OURS)'),
    ('load_formulas', 3, 'INFERENCE (as save_formulas)'),
]}

_COMPILED = []


def install(m, facts=None):
    """FACTS {name: [formula text]} are placed as the files edt/1 reads"""
    import kl0 as K
    if not _COMPILED:
        with open(os.path.join(HERE, 'formula', 'program.esp'), encoding='utf-8') as fh:
            _COMPILED.extend(D.compile_text(fh.read(), PACKAGE))
    for t in _COMPILED:
        D.replace(m, t)
    D.add_items(m, [ITEM])
    D.add_models(m, models(K))
    for name, fs in (facts or {}).items():
        D.write_text(m, D.full_name(m, name, 'wff'), ''.join('%s(%s).\n' % (name, f) for f in fs))


# --------------------------------------------------------------- the drives

# p8: the rules as `edt(rule).` lists them, line 3 as p8 lists it after the
# first command (the first listing prints `x.app(x.y,u)`: FINDING)
RULES = ['app(0,u)=u', 'app(x.y,u)=x.app(y,u)', 'x.app(y,u)=app(x.y,u)', 'u=app(0,u)']
EXAMPLE = ['app(app(0,y),z)=app(app(0,y),z)', 'v=v']
SESSION = """edt(rule).
insert_b(4,app(app(xy),z)=app(x,app(y,z))).
display(4).
y
replace(4-1-1-1,x).
insert_a(4-1-1-1,y).
end.
y
edt(example).
variable(u,v,x,y,z).
subst(app(app(x.y,u),z)/v).
simplify(1-2-1).
y
simplify(1-2).
y
simplify(2-2-1).
y
simplify(2-2).
y
simplify(2-2-2).
y
simplify(2-2).
y
quit."""
# p5's example of move_a
MOVE = """edt(p).
display.
move_a(1-2-1,1-1-2).
quit."""
# p10-11: the subset program derived.  in(z,x) is z ∈ x, sub(x,y) x ⊆ y,
# all(z,P) ∀z P, => and <= the arrows
HORN_RULES = ['in(z,nil)=false', '(false=>p)=true', 'all(z,true)=true', 'in(z,u.v)=(z=u or in(z,v))',
              '((p or q)=>r)=((p=>r)and(q=>r))', 'all(z,p and q)=(all(z,p)and all(z,q))',
              'all(z,z=u=>in(z,y))=in(u,y)', 'all(z,in(z,v)=>in(z,y))=sub(v,y)', '(p<=true)=p']
HORN = """edt(rule).
op_dcl(200,xfx,=>).
op_dcl(210,xfx,<=).
logical_op(130,yfy,or).
logical_op(120,yfy,and).
%s
quit.
subset(sub(x,y)<=all(z,in(z,x)=>in(z,y))).
edt(subset).
variable(p,q,r,u,v,x,y,z).
subst(nil/x).
simplify(1-2-2-1).
y
simplify(1-2-2).
y
simplify(1-2).
y
simplify(1).
y
undo(NN).
subst(u.v/x).
simplify(1-2-2-1).
y
simplify(1-2-2).
y
simplify(1-2).
y
simplify(1-2-1).
y
simplify(1-2-2).
y
quit.""" % '\n'.join('rule(%s).' % r for r in HORN_RULES)
HORN = HORN.replace('NN', '2')
MORE = """edt(q).
display.
delete(1-1-2).
undo.
exchange(1-1,1-2).
copy_b(1-1-1,1-2-2).
redo.
undo(2).
insert_a(c,d).
replace(x,b).
n
locate(1-1).
display(*).
undo(1).
variable(x_:int,a).
const(c:bool).
function(f:(int,int)->int).
symbol_information.
symbol_information(xy).
symbol_information(1-1).
replace(1-1-1,c).
symbol_information(1-1).
undo.
simplify.
delete(5-5).
foo.
quit.
p(all(x,x*1=x)).
listing(p).
edt(sq).
variable(x,y).
rule((x+y)**2=x**2+2*x*y+y**2).
subst(a+b/x).
simplify(1-2-1).
y
rule(x*x=x**2).
simplify(1-1).
rule_information.
end.
n
halt."""
ITEM_AT = 8


def script(text):
    out = []
    for ln in text.split('\n'):
        out += [('text', ln), 'key enter', 'quiet']
    return out


DRIVES = {
    'session': (dict(rule=RULES, example=EXAMPLE), SESSION),
    'move': (dict(p=['f(a,b)=g(c)']), MOVE),
    'horn': ({}, HORN),
    'more': (dict(q=['f(x,xy)=g(c,x)'], sq=['(x+1)*(x-1)=x**2-1']), MORE),
}
STOPS = {'session': ((4, '1_display'), (6, '2_inserted'), (12, '3_simplified'), (25, '4_quit')),
         'move': ((2, '1_tree'), (3, '2_moved')), 'horn': (), 'more': ()}


def plan(name):
    lines = DRIVES[name][1].split('\n')
    out, k = [('0_start', D.menu_item(ITEM_AT))], 0
    for n, stage in STOPS[name]:
        out.append((stage, script('\n'.join(lines[k:n]))))
        k = min(n, len(lines))
    if lines[k:]:
        out.append(('9_end', script('\n'.join(lines[k:]))))
    return out


def run(name):
    """-> (session, stop, frames, the lines of the window)"""
    import kl0 as K
    facts = DRIVES[name][0]
    sess, stop, frames = D.run(plan(name), prepare=lambda m: install(m, facts))
    m = sess.m
    p = K.deref(m.get_slot(K.ClassRef(PACKAGE + '##formula_editor'), 'last'))
    out, t = [], K.deref(m.get_slot(p, 'lines')) if isinstance(p, K.Instance) else K.NIL
    while isinstance(t, K.Cons):
        out.append(D.text_of(K.deref(t.args[0]).codes()))
        t = K.deref(t.args[1])
    return sess, stop, frames, out[::-1]


def main(argv):
    if argv[:1] != ['run']:
        print(__doc__)
        return 2
    import tutorial
    name = next((a for a in argv[1:] if a in DRIVES), 'session')
    sess, stop, frames, lines = run(name)
    print('\n'.join(lines))
    print('stop:', stop)
    if '--png' in argv:
        out = argv[argv.index('--png') + 1]
        os.makedirs(out, exist_ok=True)
        for k, rows in frames.items():
            tutorial.png(rows, os.path.join(out, 'formula_%s.png' % k))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
