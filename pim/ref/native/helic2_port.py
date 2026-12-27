"""New HELIC-II's DRS (IFS 100, exper-apps/klic/helic2/drs/drs.tgz) made
to compile under PIMOS: OURS, a port.  The archive holds the KLIC version
alone; its KL1 is PIMOS code (`:- with_macro pimos.` in 95 of its 106
modules, the PIMOS forms of the file requests left as comments,
TYPE/ty_osif.kl1), and what KLIC has of its own is met here:

  EDITS          the calls PIMOS has under another name or form
  public()       a `:- public` and a with_macro line for the 11 HLIB
                 modules, which have none (KLIC wants none): every
                 predicate called from another module
  helic2_shim    (ref/native/helic2/*.kl1) the KLIC library modules it
                 names: klicio, unix, bag, stack, generic, io, ...

files(archive) gives {home name: text}.  Each edit must find its text the
number of times it says."""
import re

TOP = 'drs/src/'

EDITS = [
    # (member, text, times, in its place)
    ('TYPE/ty_att.kl1', b'generic:less_than(', 10, b'string_less_than('),
    ('TYPE/ty_blt.kl1', b'generic:less_than(', 2, b'string_less_than('),
    ('TYPE/ty_tatt.kl1', b'generic:less_than(', 4, b'string_less_than('),
    ('TYPE/ty_osif.kl1', b'generic:less_than(', 1, b'string_less_than('),
    ('TYPE/ty_osif.kl1', b'generic:not_less_than(', 1, b'string_not_less_than('),
    ('TYPE/ty_osif.kl1', b'''    inline:"%2 = makeint(~intval(%0) & intval(%1));":
    [Int+int, Mask+int, Result-int] | NewInt=Result.''', 1,
     b'    true | NewInt := Mask - (Int /\\ Mask).'),
]


def modules(archive):
    return {n: b for n, b in archive.items() if n.startswith(TOP) and n.endswith('.kl1')}


def strip(t):
    t = re.sub(rb'%[^\n]*', b'', t)
    return re.sub(rb'"[^"]*"', b'""', t)


def arity(t, i):
    """the arguments of the call whose '(' is t[i]"""
    depth, n, some = 0, 1, False
    for c in t[i:]:
        c = chr(c)
        if c in '([{':
            depth += 1
        elif c in ')]}':
            depth -= 1
            if depth == 0:
                return n if some else 0
        elif c == ',' and depth == 1:
            n += 1
        if depth and not c.isspace() and not (depth == 1 and c == '('):
            some = True
    raise ValueError('no end')


def calls(texts):
    out = {}
    for t in texts:
        for m in re.finditer(rb'\b([a-z]\w*)\s*:\s*([a-z]\w*)\s*(\(?)', t):
            n = arity(t, m.end() - 1) if m.group(3) else 0
            out.setdefault(m.group(1).decode(), set()).add('%s/%d' % (m.group(2).decode(), n))
    return out


def files(archive):
    src = modules(archive)
    for m, old, n, new in EDITS:
        got = src[TOP + m].count(old)
        assert got == n, (m, old, got)
        src[TOP + m] = src[TOP + m].replace(old, new)
    used = calls([strip(t) for t in src.values()])
    out = {}
    for n, t in src.items():
        if not re.search(rb':-\s*public', strip(t)):
            name = re.search(rb':-\s*module\s+(\w+)\s*\.', t)
            pub = sorted(used.get(name.group(1).decode(), ()))
            t = t.replace(name.group(0), name.group(0) + (
                '\n:- public %s.\n:- with_macro pimos.\n' % ', '.join(pub)).encode() if pub else name.group(0), 1)
        out[n.split('/')[-1]] = t
    return out
