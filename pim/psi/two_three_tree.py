#!/usr/bin/env python3
"""The SIMPOS class two_three_tree, for the sessions that use it (KWIC,
CIL).  OURS module: the models, moved here from psi/kwic_esp.py
(2026-12-15) so the census row CLS-two_three_tree has one body shared by
the applications that need it.  Not a stand-in in psi/standin/ (a new
stand-in class there moves test_csp's rows, psi/readme/kwic_esp.md "Kept
in the driver"): each session installs the models.

What the class is (PRINTED): TM-146 PDF p40 (folio 36, OCR ndl+tes
agree): "SIMPOS supports the 2-3 tree (class two_three_tree), with which
one searches, adds and deletes by key; it is made of stack vectors and
reaches any datum in order log n" (in Japanese).  No held source.

The argument places are HELD USAGE, class methods with the tree as a value:
  :get_at(#two_three_tree, Tree, Object, Key)     KWIC dbDM.esp:461, :498;
                                                  CIL es_wks.esp:534, :896
  :add_at(#two_three_tree, Tree1, Object, Key, Tree2)  dbDM.esp:465, :473;
                                                  es_wks.esp:900-901
  :put_at(#two_three_tree, Tree1, Object, Key, Tree2)  dbDM.esp:502-503
  :put_contents(#two_three_tree, Tree1, [{Key, Object}, ...], Tree2)
                                                  celplace (its model's note)
  :get_contents(#two_three_tree, Tree, [{Key, Object}, ...])  dbDM.esp:
                                                  714-718; es_wks.esp:529
  :remove_at(#two_three_tree, Tree1, Object, Key, Tree2)  CIL es_ins.esp:
                                                  1312 (remove_selected_
                                                  items/3)
(the object before the key, as the pool classes' add_at/3, dbDM.esp:600;
the empty tree is [] (dbDM.esp:499, :752; es_wks.esp:900 `add_at(#two_
three_tree,[],V,String,VT)`); get_contents's {Key, Object} from KWIC's
put_ManagerFiles_loop `{SyuttenCode, BPool}` and CIL's display_variable_
value/5 `[{Str,Value}|R]` over a tree keyed by the variable's name).

INFERENCE from those uses: get_at fails on a missing key; put_at replaces
or adds; add_at adds a key not there (every held add_at follows a failed
get_at or starts from []; a key already there is refused, loud: OURS);
remove_at takes the key's entry out, unifying its object, and fails on a
missing key (es_ins.esp:1312 is followed by a cut, and a missing key would
otherwise loop); get_contents in key order (a search tree).

Keys: integers, atoms and strings (KWIC's codes and names; CIL's variable
names as strings), compared as `==` compares them (a string by its text:
two strings of one text are one key -- INFERENCE, the variable trees look
a name up with a string made anew, es_wks.esp:534).  CIL's second tree
(es_wks.esp:901 `add_at(#two_three_tree,[],String,V,ST)`) is keyed by the
variable's value, any term: such a key is compared with `==` (kl0
same_term; its strings by their text, _one_key) and kept after the ordered
keys in the order added (OURS).
The order of atoms and strings is OURS: their names.  OURS representation:
the list [{Key, Object}, ...] in key order (not a balanced tree; log n not
modelled).  HELD: CIL es_wks.esp:924 writes a one-entry tree itself,
`CVI = {0,b([],V_name,V,[]),b([],V,V_name,[])}` (the whiteboard's
get_variable/2): a node b(Left, Key, Object, Right) with [] for no
subtree.  Such a held tree is read (in order); the trees the models make
stay OURS lists (the 2-3 tree's three-way node is not printed or held)."""


def _key(k):
    import kl0 as K
    k = K.deref(k)
    if isinstance(k, bool):
        return (3, 0, '')
    if isinstance(k, int):
        return (0, k, '')
    if isinstance(k, K.Atom):
        return (1, 0, k.name)
    if isinstance(k, K.Str):
        return (2, 0, k.text)
    return (3, 0, '')                  # any other term: by ==, in the order added


def _one_key(a, b):
    """two structures are one key: `==`, but a string in them by its text, as
    a string alone is (EUODHILOS, 2026-12-27): a rule's `F(X)` is the key
    {"F", "X"}, put in from the premise and looked up from the conclusion,
    each parsed on its own (PROOF/proof2.esp add_sub/5, get_substed/3).
    INFERENCE from that use"""
    import kl0 as K
    a, b = K.deref(a), K.deref(b)
    if isinstance(a, K.Str) and isinstance(b, K.Str):
        return a.text == b.text
    if type(a) is type(b) and isinstance(a, (K.Vec, K.Cons)) and len(a.args) == len(b.args):
        return all(_one_key(x, y) for x, y in zip(a.args, b.args))
    return K.same_term(a, b)


def _same(a, b):
    import kl0 as K
    if a[0] != b[0]:
        return False
    if a[0] == 3:
        return _one_key(a[1], b[1])
    return a[2] == b[2] and a[1] == b[1]


def _items(t):
    """[(sort key, key term, object)] of a tree term"""
    import kl0 as K
    out = []

    def add(k, v):
        k = K.deref(k)
        s = _key(k)
        out.append(((s[0], k if s[0] == 3 else s[1], s[2]), k, v))

    def node(t):                    # a held b(Left, Key, Object, Right)
        t = K.deref(t)
        if t == K.NIL:
            return
        if isinstance(t, K.Vec) and len(t.args) == 5 and K.deref(t.args[0]) == K.Atom('b'):
            node(t.args[1])
            add(t.args[2], t.args[3])
            node(t.args[4])
            return
        raise K.Refusal('simpos', 'two_three_tree: not a tree %r' % (t,))
    t = K.deref(t)
    if isinstance(t, K.Vec):
        node(t)
        return out
    while isinstance(t, K.Cons):
        e = K.deref(t.args[0])
        add(e.args[0], e.args[1])
        t = K.deref(t.args[1])
    if t != K.NIL:
        raise K.Refusal('simpos', 'two_three_tree: not a tree %r' % (t,))
    return out


def _probe(k):
    import kl0 as K
    k = K.deref(k)
    s = _key(k)
    return (s[0], k if s[0] == 3 else s[1], s[2]), k


def _order(s):
    return (s[0], 0 if s[0] == 3 else s[1], s[2])


def _term(items):
    import kl0 as K
    t = K.NIL
    for _s, k, v in reversed(sorted(items, key=lambda x: _order(x[0]))):
        t = K.Cons(K.Vec([k, v]), t)
    return t


def get_at(m):
    key, _k = _probe(m.x[2])
    for s, _k2, v in _items(m.x[0]):
        if _same(s, key):
            return m.proceed() if m.unify(m.x[1], v) else m.fail()
    return m.fail()


def put(add):
    def model(m):
        import kl0 as K
        key, k = _probe(m.x[2])
        items = _items(m.x[0])
        if add and any(_same(s, key) for s, _k, _v in items):
            raise K.Refusal('simpos', 'two_three_tree add_at/5: key %r is there (OURS: not modelled)'
                            % (k,))
        items = [x for x in items if not _same(x[0], key)] + [(key, k, m.x[1])]
        return m.proceed() if m.unify(m.x[3], _term(items)) else m.fail()
    return model


def remove_at(m):
    key, _k = _probe(m.x[2])
    items = _items(m.x[0])
    for i, (s, _k2, v) in enumerate(items):
        if _same(s, key):
            if not m.unify(m.x[1], v):
                return m.fail()
            return m.proceed() if m.unify(m.x[3], _term(items[:i] + items[i + 1:])) else m.fail()
    return m.fail()


def get_contents(m):
    return m.proceed() if m.unify(m.x[1], _term(_items(m.x[0]))) else m.fail()


def put_contents(m):
    """:put_contents(#two_three_tree, Tree1, [{Key, Object}, ...], Tree2):
    celplace manipulator.esp sort_by_name/2 and parser.esp
    make_instance_index_0/2 (IFS No.57, 2026-12-27), Tree1 [] in both, the
    result read by get_contents/3 and get_at/4.  INFERENCE: each pair put as
    put_at/5 puts it"""
    import kl0 as K
    items, t = _items(m.x[0]), K.deref(m.x[1])
    at = {repr(_order(s)): i for i, (s, _k, _v) in enumerate(items) if s[0] != 3}
    while isinstance(t, K.Cons):
        e = K.deref(t.args[0])
        key, k = _probe(e.args[0])
        if key[0] == 3:
            raise K.Refusal('simpos', 'two_three_tree put_contents/4: key %r' % (k,))
        i = at.setdefault(repr(_order(key)), len(items))
        items[i:i + 1] = [(key, k, e.args[1])]
        t = K.deref(t.args[1])
    return m.proceed() if m.unify(m.x[2], _term(items)) else m.fail()


MODELS = {('put_contents', 4): put_contents,
          ('get_at', 4): get_at, ('add_at', 5): put(True), ('put_at', 5): put(False),
          ('remove_at', 5): remove_at, ('get_contents', 3): get_contents}


def install(m):
    for (name, n), f in MODELS.items():
        m.models[('simpos##two_three_tree', 'class', name, n)] = f
