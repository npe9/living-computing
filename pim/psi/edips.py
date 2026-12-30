#!/usr/bin/env python3
"""Edips, SIMPOS 1.x's structure editor (REC-S20): install, the text, the
transducer, the drive.  OURS code; labels and pages in psi/readme/edips.md;
the editor kernel is ESP, psi/edips/program.esp (package `edips`).

    python3 -I psi/edips.py run [--png DIR]     the drive TRIP

THE TRANSDUCER (TR-057 PDF p9, TR-087 PDF p8, RECONSTRUCTED-FROM-MANUAL): the
text becomes tokens by regular expressions, each token one of six
categories (atom, prefix, infix, postfix operator, left, right
parenthesis), the tokens a structure by operator precedence, in "2 or 3
levels" for ESP: the logical symbols (:- , ;), the predicate symbols
(< > =), the function symbols (+ - * /).  A user may define the syntax
(TR-057 p9): a grammar file NAME.grm beside a file of type NAME (TM-126 p6's
screen lists a `.grm` file; its form OURS, GRAMMAR below).

Structures are for editing, so a chain `a, b, c` is one structure with three
parts, not a nest (INFERENCE from p9: too many levels introduce "structures
without direct correspondence to the text structure").  Nothing fails to
parse: a parenthesis without its partner is an atom (OURS; p9 "failsoft").

CUSTOMIZATION WITH MACRO DEFINITION (TR-057 p9, one line; the form OURS): the
file me:edips.mac, a line a macro, `macro(KEY, [ORDER, ...]).`; control and the
letter KEY give the orders in turn: the menu's kill, duplicate, meta_kill,
meta_duplicate and yank (the newest kill), `wider` (the target widened, as a
click on it), `mode` (string or structure), a string, put in the text.  C-u
takes the last change back, a macro's as one (p9: "failsoft with many recovery
environments"; the key and that this is meant INFERENCE).
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import drawing as D           # noqa: E402  (install helpers, codes, files)

PACKAGE = 'edips'
ITEM = '{"edips",          edips##edips}'      # TM-181 p3's name

# a grammar: `level(TOKENS)` from the loosest, `prefix(...)`, `postfix(...)`,
# `parentheses(LEFT, RIGHT)`; the ESP one is built in
GRAMMAR = """level(;).
level(:-).
level(,).
level(= < > =< >= == \\== := \\= is).
level(+ - * / mod).
prefix(: # - \\+).
postfix().
parentheses(( )).
parentheses([ ]).
parentheses({ }).
"""
TOKEN = re.compile(r"""(?P<space>\s+)|(?P<comment>%[^\n]*)|(?P<atom>"[^"\n]*"|'[^'\n]*'|\d+\#"[^"\n]*"
    |[^\W\d]\w*|\d+)|(?P<solo>[()\[\]{},;|!])|(?P<sign>[+\-*/<>=:&~^?@\#$\\.]+)|(?P<other>.)""", re.X)


class Grammar:
    def __init__(self, text=GRAMMAR):
        self.levels, self.prefix, self.postfix, self.pairs = [], set(), set(), {}
        for ln in text.split('\n'):
            m = re.fullmatch(r'\s*(level|prefix|postfix|parentheses)\((.*)\)\.\s*', ln)
            if not m:
                if ln.strip() and not ln.lstrip().startswith('%'):
                    raise ValueError(ln)
                continue
            ws = m.group(2).split()
            if m.group(1) == 'level':
                self.levels.append(set(ws))
            elif m.group(1) == 'parentheses':
                self.pairs[ws[0]] = ws[1]
            else:
                getattr(self, m.group(1)).update(ws)
        self.symbols = sorted(set().union(*self.levels, self.prefix, self.postfix), key=len, reverse=True)

    def tokens(self, text):
        """[(start, end, word)]: a run of signs is cut into the grammar's
        longest symbols"""
        out = []
        for m in TOKEN.finditer(text):
            if m.lastgroup in ('space', 'comment'):
                continue
            s, e = m.span()
            if m.lastgroup != 'sign':
                out.append((s, e, m.group()))
                continue
            while s < e:
                w = next((x for x in self.symbols if text.startswith(x, s) and s + len(x) <= e), text[s])
                out.append((s, s + len(w), w))
                s += len(w)
        return out

    def category(self, w):
        """TR-087 p8's six (a sign may be both prefix and infix: the place
        decides, parse/1)"""
        if w in self.pairs:
            return 'left'
        if w in self.pairs.values():
            return 'right'
        if any(w in lv for lv in self.levels):
            return 'infix'
        return 'prefix' if w in self.prefix else 'postfix' if w in self.postfix else 'atom'


class Node:
    def __init__(self, s, e, kids=(), kind='atom'):
        self.s, self.e, self.kids, self.kind = s, e, list(kids), kind


def parse(g, text):
    """the structure of TEXT: Nodes of character ranges; a chain's node has
    its operands as kids"""
    ts = g.tokens(text)
    # partners of the parentheses, so an odd one is an atom
    partner, stack = {}, []
    for i, (_s, _e, w) in enumerate(ts):
        if w in g.pairs:
            stack.append(i)
        elif w in g.pairs.values():
            while stack and g.pairs[ts[stack[-1]][2]] != w:
                stack.pop()
            if stack:
                partner[stack.pop()] = i
    closers = set(partner.values())

    def primary(i, end):
        s, e, w = ts[i]
        if w in g.prefix and i + 1 < end and i + 1 not in closers and not (
                any(ts[i + 1][2] in lv for lv in g.levels) and ts[i + 1][2] not in g.prefix):
            n, j = primary(i + 1, end)
            n = Node(s, n.e, [n], 'prefix')
        elif i in partner:
            j = partner[i]
            kids = chain(i + 1, j, 0) if j > i + 1 else []
            n, j = Node(s, ts[j][1], kids, 'group'), j + 1
        else:
            n, j = Node(s, e), i + 1
        while j < end:                          # f(...), X!slot, a postfix
            s2, e2, w2 = ts[j]
            if j in partner and s2 == n.e and w2 == '(' and n.kind in ('atom', 'prefix'):
                k = partner[j]
                n = Node(n.s, ts[k][1], [n] + (chain(j + 1, k, 0) if k > j + 1 else []), 'call')
                j = k + 1
            elif w2 in g.postfix:
                n, j = Node(n.s, e2, [n], 'postfix'), j + 1
            else:
                break
        return n, j

    def chain(i, end, lv):
        """the parts of tokens I..END at level LV; one part is a deeper
        level's own"""
        if i >= end:
            return []
        if lv == len(g.levels):
            out = []
            while i < end:
                n, i = primary(i, end)
                out.append(n)
            return out
        parts, k, start = [], i, i
        while k <= end:
            if k == end or (ts[k][2] in g.levels[lv] and k > start):
                parts.append((start, k))
                start = k + 1
                k += 1
            elif k in partner:
                k = partner[k] + 1
            else:
                k += 1
        nodes = []
        for a, b in parts:
            kids = chain(a, b, lv + 1)
            if len(kids) == 1:
                nodes.append(kids[0])
            elif kids:
                nodes.append(Node(kids[0].s, kids[-1].e, kids, 'chain%d' % (lv + 1)))
        return nodes
    kids = chain(0, len(ts), 0)
    return Node(0, len(text), kids, 'text')


def around(root, s, e):
    """the structures that hold the characters S..E, the smallest first"""
    out, n = [], root
    while n:
        out.append(n)
        n = next((k for k in n.kids if k.s <= s and e <= k.e), None)
    return out[::-1]


# PRINTED, TM-090 p.53 (4E-3, 1985) §5: a macro may use the editor's built-in
# commands except the meta-commands (undo, macro definition, mode change), so
# `mode` is not a macro order (deep sweep C7, 2026-12-29); the line form below
# stays OURS (the page writes macros as clauses)
MACRO_ORDERS = ('kill', 'duplicate', 'meta_kill', 'meta_duplicate', 'yank', 'wider')


def macros(text):
    """{key code: [order, ...]}; a string's order is ('put', string); a line
    that is no macro is passed over (failsoft)"""
    out = {}
    for ln in text.split('\n'):
        m = re.fullmatch(r'\s*macro\(\s*([a-z])\s*,\s*\[(.*)\]\s*\)\.\s*', ln)
        if not m or not re.fullmatch(r'\s*(?:"[^"]*"|\w+)\s*(?:,\s*(?:"[^"]*"|\w+)\s*)*', m.group(2)):
            continue
        orders = [('put', q) if w == '' else w for q, w in re.findall(r'"([^"]*)"|(\w+)', m.group(2))]
        if all(isinstance(o, tuple) or o in MACRO_ORDERS for o in orders):
            out[ord(m.group(1)) - 96] = orders
    return out


class Text:
    CW, CH, LEFT, UP = 11, 16, 3, 2             # test_11's cell, two dots between lines

    def __init__(self, cols, rows, n):
        self.cols, self.rows, self.number = cols, rows, n
        self.text, self.point, self.top = '', 0, 0
        self.target = None                      # (start, end)
        self.mode = 'string'                    # the held screens' mode
        self.file = None
        self.kills = []
        self.moving = None
        self.said = []
        self.grammar = Grammar()
        self.macros, self.undone = {}, []

    # -- customization and recovery (the head)
    def step(self, f, *args):
        """F, a change that C-u takes back whole"""
        old = self.text, self.point, self.target
        r = f(*args)
        if self.text != old[0]:
            self.undone.append(old)
        return r

    def undo(self):
        if self.undone:
            self.text, self.point, self.target = self.undone.pop()

    def macro(self, orders):
        for o in orders:
            if isinstance(o, tuple):
                self.insert(o[1])
            elif o == 'yank':
                if self.kills:
                    self.insert(self.kills[0])
            elif o == 'wider':
                self.target = self.wider(self.target) if self.target else self.token(self.point)
            elif o == 'mode':
                self.change_mode()
            elif self.order(o) == 'none':
                return                          # no target: the rest would go wrong (OURS)

    def change_mode(self):
        self.mode = 'structure' if self.mode == 'string' else 'string'
        self.target = None

    # -- places
    def lines(self):
        """[(start, end)] of the screen lines: a long line goes on in the
        next (OURS)"""
        out, s = [], 0
        for ln in self.text.split('\n'):
            for k in range(0, max(len(ln), 1), self.cols):
                out.append((s + k, s + min(k + self.cols, len(ln))))
            s += len(ln) + 1
        return out

    def row_of(self, p):
        ls = self.lines()
        return max(i for i, (s, _e) in enumerate(ls) if s <= p)

    def at(self, x, y):
        ls = self.lines()
        r = min(max(0, (y - self.UP) // self.CH) + self.top, len(ls) - 1)
        s, e = ls[r]
        return min(s + max(0, (x - self.LEFT) // self.CW), e)

    def follow(self):
        r = self.row_of(self.point)
        if r < self.top:
            self.top = r
        elif r >= self.top + self.rows:
            self.top = r - self.rows + 1

    def cells(self, s, e):
        """the reversed cells of S..E: [(x, y, w, h)]"""
        out = []
        for i, (a, b) in enumerate(self.lines()[self.top:self.top + self.rows]):
            lo, hi = max(s, a), min(e, b)
            if lo < hi:
                out.append((self.LEFT + self.CW * (lo - a), self.UP + self.CH * i, self.CW * (hi - lo), self.CH - 1))
        return out

    # -- the target
    def token(self, p):
        for s, e, _w in self.grammar.tokens(self.text):
            if s <= p < e:
                return s, e
        return None

    def click(self, p):
        self.point = p
        if self.mode == 'string':
            self.target = None
            return
        t = self.target
        if t and t[0] <= p < t[1]:
            self.target = self.wider(t)
        else:
            self.target = self.token(p)

    def wider(self, t):
        for n in around(parse(self.grammar, self.text), *t):
            if (n.s, n.e) != tuple(t):
                return n.s, n.e
        return t

    # -- changes
    def put(self, s, e, new):
        self.text = self.text[:s] + new + self.text[e:]

    def separator(self, t, left=False):
        """for a part of a chain (`a, b, c`): the operator between it and a
        neighbour, as the text to put between two copies, and the range to
        take out with it (structure mode).  PRINTED, TM-090 PDF p52 §3 and
        Fig. 1 (TM-090-26, "the editor", 1985): deleting the target `2` of
        `1+2*3` alone would leave `1+*3`, so the operator goes with it:
        rightwards `1+3`, leftwards `1*3`.  At an end of the chain, the one
        neighbour there is (INFERENCE)"""
        up = [n for n in around(parse(self.grammar, self.text), *t) if (n.s, n.e) != tuple(t)]
        kids = up[0].kids if up else []
        i = next((k for k, n in enumerate(kids) if (n.s, n.e) == tuple(t)), None)
        if i is None or len(kids) < 2:
            return None
        right = i + 1 < len(kids) and not (left and i)
        a, b = (kids[i], kids[i + 1]) if right else (kids[i - 1], kids[i])
        gap = self.text[a.e:b.s]
        if self.grammar.category(gap.strip()) != 'infix':
            return None
        return gap, ((t[0], b.s) if right else (a.e, t[1]))

    def order(self, name):
        meta, what = name.startswith('meta_'), name.replace('meta_', '')
        t = self.target
        if t is None:
            t = self.token(self.point) if meta else None
        if t is None:
            return 'none'
        if meta:
            t = self.wider(t)
        part = self.text[t[0]:t[1]]
        sep = self.separator(t) if self.mode == 'structure' or meta else None
        if what == 'duplicate':
            gap = sep[0] if sep else ''
            self.put(t[1], t[1], gap + part)
            self.target = (t[1] + len(gap), t[1] + len(gap) + len(part))
            self.point = self.target[0]
            return 'done'
        if what == 'move':
            self.moving = (t, sep)
            self.target = t
            return 'where'
        self.kills.insert(0, part)
        self.deleted(t, sep)
        return 'done'

    def deleted(self, t, sep):
        """the target T taken out; its neighbour on that side is the target
        then (PRINTED, TM-090 PDF p52 Fig. 1 (D) and (E))"""
        s, e = sep[1] if sep else t
        after = None
        if sep and self.mode == 'structure':
            up = next(n for n in around(parse(self.grammar, self.text), *t) if (n.s, n.e) != tuple(t))
            after = next(((n.s - (e - s), n.e - (e - s)) if n.s == e else (n.s, n.e)
                          for n in up.kids if n.s == e or n.e == s), None)
        self.put(s, e, '')
        self.target, self.point = after, after[0] if after else min(s, len(self.text))

    def move_to(self, p):
        (t, sep), self.moving = self.moving, None
        if t[0] <= p < t[1]:
            return
        part = self.text[t[0]:t[1]]
        q, gap = p, ''
        if sep:                                 # after the part of its kind there
            q = None
            for n in around(parse(self.grammar, self.text), p, p):
                if self.separator((n.s, n.e)):
                    q, gap = n.e, self.separator((n.s, n.e))[0]
                    break
            if q is None or t[0] < q < t[1]:
                return
            sep = self.separator(t)
        s, e = sep[1] if sep else t
        if s < q < e:                           # after its own neighbour
            q = s if q <= t[0] else e
            if q == s:
                return
        new = gap + part
        if q >= e:
            self.put(q, q, new)
            self.put(s, e, '')
            at = q - (e - s) + len(gap)
        else:
            self.put(s, e, '')
            self.put(q, q, new)
            at = q + len(gap)
        self.target, self.point = (at, at + len(part)), at

    def insert(self, s, typed=False):
        if typed and self.mode == 'structure':
            # PRINTED, TM-090 PDF p53 §4: "when characters are typed while
            # editing, Edips goes into string mode; back in structure mode
            # the text typed is parsed".  Where they go: before the target
            # (INFERENCE); replacing it is a command, replace(X) (§5)
            if self.target:
                self.point = self.target[0]
            self.change_mode()
        if self.mode == 'structure' and self.target:    # a macro's string, a yank: replace(X)
            a, b = self.target
            self.put(a, b, s)
            self.target, self.point = (a, a + len(s)), a + len(s)
        else:
            self.put(self.point, self.point, s)
            self.point += len(s)
            self.target = None
        self.follow()

    def key(self, code):
        if code in (8, 127):
            if self.target:                     # leftwards (the key INFERENCE)
                t = self.target
                self.deleted(t, self.separator(t, True) if self.mode == 'structure' else None)
            elif self.point:
                self.put(self.point - 1, self.point, '')
                self.point -= 1
        elif code == 13 or code == 10:
            self.insert('\n', True)
        elif code >= 0x2121:
            self.insert(D.text_of([code]), True)
        elif code in (6, 2, 14, 16):            # C-f C-b C-n C-p, as Pmacs's (OURS)
            ls, r = self.lines(), self.row_of(self.point)
            c = self.point - ls[r][0]
            if code in (6, 2):
                self.point = min(max(0, self.point + (1 if code == 6 else -1)), len(self.text))
            else:
                a, b = ls[min(max(0, r + (1 if code == 14 else -1)), len(ls) - 1)]
                self.point = min(a + c, b)
            self.target = None
        self.follow()


# --------------------------------------------------------------- the models

def models(K):
    import simpos_fs as FS
    C = PACKAGE + '##transducer'
    new = {}

    class S(str):
        pass

    def plain(v):
        v = K.deref(v)
        return D.text_of(v.codes()) if isinstance(v, K.Str) else v.name if isinstance(v, K.Atom) else v

    def term(v):
        if isinstance(v, S):
            r = K.Str('')
            r.set_codes(D.codes(v))
            return r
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

    def model(name, arity, outs=0):
        def deco(f):
            def run(m):
                n = arity - 1 - outs
                r = f(m, *[plain(m.x[i]) for i in range(n)])
                if r is False or outs and r is None:
                    return m.fail()
                for i, v in enumerate(r if outs > 1 else (r,) if outs else ()):
                    if not m.unify(m.x[n + i], term(v)):
                        return m.fail()
                return m.proceed()
            key = (C, 'class', name, arity)
            assert key in LABELS, 'edips: %r has no label' % (key,)
            new[key] = run
            return f
        return deco

    def tx(m, h):
        return m.edips[h]

    @model('new_text', 6, 2)
    def new_text(m, cols, rows, n):
        h = len(m.edips) + 1
        m.edips[h] = Text(cols, rows, n)
        m.edips[h].macros = macros(D.read_text(m, D.home(m) + '>edips.mac') or '')
        return h, S('editor_%d' % n)

    @model('lines', 3, 1)
    def lines(m, h):
        t = tx(m, h)
        return [(t.LEFT, t.UP + t.CH * i, S(t.text[a:b].replace('\t', ' ')))
                for i, (a, b) in enumerate(t.lines()[t.top:t.top + t.rows]) if a < b]

    @model('marks', 3, 1)
    def marks(m, h):
        t = tx(m, h)
        if t.target:
            return t.cells(*t.target)
        r = t.row_of(t.point)
        if not t.top <= r < t.top + t.rows:
            return []
        return [(t.LEFT + t.CW * (t.point - t.lines()[r][0]), t.UP + t.CH * (r - t.top), t.CW - 1, t.CH - 1)]

    @model('mode_text', 3, 1)
    def mode_text(m, h):
        t = tx(m, h)
        return S('EDIPS(%s)[%d,%d] %s' % (t.mode, t.cols, t.rows, t.file or ''))

    @model('add_message', 4, 1)
    def add_message(m, h, s):
        t = tx(m, h)
        t.said = (t.said + [s])[-2:] if s else []
        return [(3, 2 + 18 * i, S(x)) for i, x in enumerate(t.said)]

    @model('point', 4)
    def point(m, h, x, y):
        t = tx(m, h)
        t.click(t.at(x, y))

    @model('stretch', 4)
    def stretch(m, h, x, y):
        t = tx(m, h)
        p = t.at(x, y)
        t.target = (min(p, t.point), max(p, t.point)) if p != t.point else None

    @model('change_mode', 2)
    def change_mode(m, h):
        tx(m, h).change_mode()

    @model('typed', 3)
    def typed(m, h, code):
        t = tx(m, h)
        if code in t.macros:
            t.step(t.macro, t.macros[code])
        elif code == 21:
            t.undo()
        else:
            t.step(t.key, code)
        t.follow()

    @model('order', 4, 1)
    def order(m, h, name):
        t = tx(m, h)
        return t.step(t.order, name)

    @model('put_moved', 4)
    def put_moved(m, h, x, y):
        t = tx(m, h)
        if x == 'nil':
            t.moving = None
        else:
            t.step(t.move_to, t.at(x, y))

    @model('target_text', 3, 1)
    def target_text(m, h):
        t = tx(m, h)
        return S(t.text[t.target[0]:t.target[1]]) if t.target else None

    @model('insert', 3)
    def insert(m, h, s):
        if not isinstance(s, str):
            return False
        t = tx(m, h)
        t.step(t.insert, s)

    @model('kills', 3, 1)
    def kills(m, h):
        return [(S(' '.join(k.split())[:40]), 'string', i, S('')) for i, k in enumerate(tx(m, h).kills[:10], 1)]

    @model('yank', 3)
    def yank(m, h, k):
        t = tx(m, h)
        t.step(t.insert, t.kills[k - 1])

    @model('answer_key', 4, 1)
    def answer_key(m, s, code):
        return S(s[:-1] if code in (8, 127) else s + D.text_of([code]) if code >= 0x2121 else s)

    @model('file_of', 3, 1)
    def file_of(m, h):
        f = tx(m, h).file
        return S(f) if f else 0

    @model('set_file', 3)
    def set_file(m, h, n):
        p = D.full_name(m, n, 'esp')
        if p is None:
            return False
        tx(m, h).file = p

    @model('visit', 4, 1)
    def visit(m, h, n):
        p = D.full_name(m, n, 'esp')
        text = D.read_text(m, p) if p else None
        if text is None:
            return None
        t = tx(m, h)
        g = D.read_text(m, p.rsplit('.', 1)[-1].join((D.home(m) + '>', '.grm')))
        try:
            t.grammar = Grammar(g) if g else Grammar()
        except ValueError:
            t.grammar = Grammar()
        t.text, t.point, t.top, t.target, t.file, t.undone = text.rstrip('\n'), 0, 0, None, p, []
        return S(p)

    @model('write_text_file', 3, 1)
    def write_text_file(m, h):
        t = tx(m, h)
        if FS.raw_of(t.file) is not None or not D.write_text(m, t.file, t.text + '\n'):
            return None
        return S(t.file)
    return new


_RM = 'RECONSTRUCTED-FROM-MANUAL'
LABELS = {(PACKAGE + '##transducer', 'class', n, a): lab for n, a, lab in [
    ('new_text', 6, _RM + ' (TM-125 PDF p4: editor_2)'),
    ('lines', 3, 'OURS'),
    ('marks', 3, _RM + ' (TM-143 PDF p3: the target reversed; TM-125 p4: the cursor)'),
    ('mode_text', 3, _RM + ' (TM-125 p4, TM-126 PDF p6: EDIPS(string)[46,27] escher.esp)'),
    ('add_message', 4, _RM + ' (TM-126 p6: two message lines)'),
    ('point', 4, _RM + ' (TM-143 p3 (5): the target pointed with the mouse; which range OURS)'),
    ('stretch', 4, 'OURS'),
    ('change_mode', 2, _RM + ' (TM-143 p3 (5): two modes; how to change OURS)'),
    ('typed', 3, _RM + ' (TR-057 PDF p9: macro definition, recovery; their form and the keys OURS)'),
    ('order', 4, _RM + ' (TM-143 p3: kill, duplicate, move, meta_*; what meta_ takes INFERENCE)'),
    ('put_moved', 4, 'INFERENCE (as order/4)'),
    ('target_text', 3, _RM + ' (TM-143 p3: to_whiteboard)'),
    ('insert', 3, _RM + ' (TM-143 p3: from_whiteboard, yank)'),
    ('kills', 3, _RM + ' (TM-143 p3: yank(show_kill))'),
    ('yank', 3, _RM + ' (TM-143 p3)'),
    ('answer_key', 4, 'OURS'),
    ('file_of', 3, 'OURS'),
    ('set_file', 3, _RM + ' (TM-143 p3: file_name)'),
    ('visit', 4, _RM + ' (TM-143 p3 visit_file; the grammar file TR-057 PDF p9, its form OURS)'),
    ('write_text_file', 3, _RM + ' (TM-143 p3: write_file)'),
]}

_COMPILED = []


def install(m, files=None):
    """FILES {name: text} are placed in me: (the drive's program)"""
    import kl0 as K
    if not _COMPILED:
        with open(os.path.join(HERE, 'edips', 'program.esp'), encoding='utf-8') as fh:
            _COMPILED.extend(D.compile_text(fh.read(), PACKAGE))
    for t in _COMPILED:
        D.replace(m, t)
    D.add_items(m, [ITEM])
    D.add_models(m, models(K))
    m.edips = {}
    for name, text in (files or {}).items():
        D.write_text(m, D.home(m) + '>' + name, text)


# ---------------------------------------------------------------- the drive

# TM-126 PDF p6's program on the screen (its telephone example)
DENWA = """class denwa has
instance
:number(Obj,X,N) :- :stay(Obj,X,Y),:denwa(Obj,Y,N);
:stay(Obj,X,Z) :- :visit(Obj,X,Y),:stay(Obj,Y,Z);
:stay(Obj,jiro,saburo);
:stay(Obj,X,X);
:visit(Obj,taro,jiro);
:denwa(Obj,taro,1111);
:denwa(Obj,jiro,2222);
:denwa(Obj,saburo,3333);

end."""
X0, Y0 = 20 + 2 + 2, 20 + 18 + 2        # editor_1's text pane on the screen


def cell(row, col):
    """the screen dot of the text's cell (from 0)"""
    return X0 + Text.LEFT + Text.CW * col + 5, Y0 + Text.UP + Text.CH * row + 7


def click(row, col, b='l', n=1):
    return ['click %s %d %d' % ((b,) + cell(row, col))] * n + ['quiet']


MENU_ITEMS = [['kill', 'duplicate', 'move', 'visit_file', 'from_whiteboard', 'yank'],
              ['meta_kill', 'meta_duplicate', 'meta_move', 'write_file', 'to_whiteboard', 'file_name'], ['exit']]


def menu(name):
    c = next(i for i, col in enumerate(MENU_ITEMS) if name in col)
    return click(20, 5, 'r') + ['click l %d %d' % ((340, 520, 665)[c], 328 + 16 * MENU_ITEMS[c].index(name)), 'quiet']


MODE = ['click l 200 506', 'quiet']
LINE3 = 2                               # :number(Obj,X,N) :- :stay(Obj,X,Y),:denwa(Obj,Y,N);
TRIP = [
    ('1_start', D.menu_item(8)),
    ('2_menu', click(20, 5, 'r')),
    ('3_visit', ['click l 340 376', 'quiet'] + D.typed('denwa.esp')),
    ('4_structure', MODE + click(LINE3, 1)),
    ('5_wider', click(LINE3, 1) + click(LINE3, 1)),
    ('6_duplicate', click(LINE3, 21) * 3 + menu('duplicate')),
    ('7_kill', menu('kill')),
    ('8_move', click(4, 1) * 3 + menu('move') + click(9, 1)),
    ('9_meta_kill', click(5, 10) + menu('meta_kill')),
    ('10_to_whiteboard', click(6, 11) + menu('to_whiteboard')),
    ('11_from_whiteboard', click(6, 16) + menu('from_whiteboard')),
    ('12_string', MODE + click(8, 50) + ['key enter', 'quiet', ('text', '% edipz'), 'key bs', 'quiet', ('text', 's'),
                                        'quiet']),
    ('13_kills', menu('yank')),
    ('14_yanked', D.pick((340, 408), 1, pitch=16)),
    ('15_file_name', menu('file_name') + D.typed('denwa2')),
    ('16_written', menu('write_file')),
    ('17_no_file', menu('visit_file') + D.typed('nofile')),
    ('18_exit', menu('exit')),
]


def run(stages=None, files=None):
    return D.run(TRIP, prepare=lambda m: install(m, files or {'denwa.esp': DENWA + '\n'}), stages=stages)


def main(argv):
    if argv[:1] != ['run']:
        print(__doc__)
        return 2
    import tutorial
    sess, stop, frames = run()
    print(sess.m.edips[1].text if sess.m.edips else '-')
    print('stop:', stop)
    if '--png' in argv:
        out = argv[argv.index('--png') + 1]
        os.makedirs(out, exist_ok=True)
        for k, rows in frames.items():
            tutorial.png(rows, os.path.join(out, 'edips_%s.png' % k))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
