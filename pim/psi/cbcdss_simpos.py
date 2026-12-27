"""SIMPOS methods cbcdss's ESP half needs (psi/cbcdss.py, 2026-12-27), as
kl0 models (Python): stand-ins, NOT SIMPOS, whose classes are lost.  Each
has its grade in LABELS and its sources in its docstring.  Installed by
kl0.py beside psi/kl1graph_simpos.py.
"""

LABELS = {
    ('simpos##character', 'class', 'is_uppercase', 2): 'INFERENCE (USAGE cbcdss data_conv.esp:67-72; the codes JIS X 0208 row 0x23)',
    ('simpos##character', 'class', 'is_lowercase', 2): 'INFERENCE (USAGE cbcdss data_conv.esp:67-72; the codes JIS X 0208 row 0x23)',
    ('simpos##character', 'class', 'is_upper_alphabetic', 2): 'INFERENCE (USAGE cbcdss data_conv.esp:29-40; a string or a term read is no code: it fails, as is_special/2)',
    ('simpos##character', 'class', 'to_lowercase', 3): 'INFERENCE (USAGE cbcdss data_conv.esp:70-73)',
    ('simpos##symbolizer', 'class', 'get_number_token', 3): 'INFERENCE (USAGE cbcdss local_data.esp:115-118, recovery.esp:582-585; as get_atom_token/3)',
    ('simpos##symbolizer', 'class', 'get_verbose_object_string', 3): 'INFERENCE (USAGE cbcdss recovery.esp:70-73: the last six characters an address); the numbering OURS',
}

UPPER = (0x2341, 0x235A)        # JIS X 0208 row 0x23, A-Z
LOWER = (0x2361, 0x237A)        # a-z


def install(models, K):
    """Add the methods to kl0's SIMPOS_MODELS."""

    def code(m):
        v = K.deref(m.x[0])
        return v if isinstance(v, int) and not isinstance(v, bool) else None

    def in_range(lo, hi):
        def test(m):
            """:is_uppercase(#character, C), :is_lowercase, ... -- cbcdss
            data_conv.esp:60-75 string_henkan/4 turns the capitals of a name
            into small letters, element by element, so C is a JIS code.
            Anything but an integer fails (st_to_atom/3, :29-40, tests the
            first character read back as a TERM, an atom: it fails there and
            the name is kept as typed; is_special/2's rule,
            psi/mendels_simpos.py)"""
            c = code(m)
            return m.proceed() if c is not None and lo <= c <= hi else m.fail()
        return test

    def to_lowercase(m):
        """:to_lowercase(#character, C, ^Low) -- data_conv.esp:71: the small
        letter of a capital; any other code itself (INFERENCE)"""
        c = code(m)
        if c is None:
            raise K.Refusal('simpos', 'character to_lowercase/3 of %r' % (K.deref(m.x[0]),))
        low = c + 0x20 if UPPER[0] <= c <= UPPER[1] else c
        return m.proceed() if m.unify(m.x[1], low) else m.fail()

    def get_number_token(m):
        """:get_number_token(#symbolizer, N, ^Codes) -- local_data.esp:115-118
        `con([#"f",#"l",#"o",#"w"], Token, List), :enter_atom(#symbolizer, Id,
        List)`: the number's digits as a list of character codes."""
        n = K.deref(m.x[0])
        if not isinstance(n, int) or isinstance(n, bool):
            raise K.Refusal('unbound argument' if isinstance(n, K.Var) else 'simpos',
                            'symbolizer get_number_token/3 of %r' % (n,))
        out = K.NIL
        for c in reversed(K.Str(str(n)).codes()):
            out = K.Cons(c, out)
        return m.proceed() if m.unify(m.x[1], out) else m.fail()

    def get_verbose_object_string(m):
        """:get_verbose_object_string(#symbolizer, Object, ^String) --
        recovery.esp:70-73 takes the last six characters as the node's
        address, a name for it.  `$class` (get_object_string/3's form) and
        six digits, one number an object, counted from 1 (OURS: this model
        has no addresses)"""
        o = K.deref(m.x[0])
        if not isinstance(o, K.Instance):
            raise K.Refusal('unbound argument' if isinstance(o, K.Var) else 'simpos',
                            'symbolizer get_verbose_object_string/3 of %r' % (o,))
        seen = m.__dict__.setdefault('verbose_objects', [])
        n = next((i for i, x in enumerate(seen, 1) if x is o), None)
        if n is None:
            seen.append(o)
            n = len(seen)
        s = K.Str('$%s %06d' % (o.cid.split('##')[-1], n))
        return m.proceed() if m.unify(m.x[1], s) else m.fail()

    C, S = 'simpos##character', 'simpos##symbolizer'
    models[(C, 'class', 'is_uppercase', 2)] = in_range(*UPPER)
    models[(C, 'class', 'is_upper_alphabetic', 2)] = in_range(*UPPER)
    models[(C, 'class', 'is_lowercase', 2)] = in_range(*LOWER)
    models[(C, 'class', 'to_lowercase', 3)] = to_lowercase
    models[(S, 'class', 'get_number_token', 3)] = get_number_token
    models[(S, 'class', 'get_verbose_object_string', 3)] = get_verbose_object_string
