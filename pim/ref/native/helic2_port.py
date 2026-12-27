"""New HELIC-II's DRS (IFS 100, exper-apps/klic/helic2/drs/drs.tgz; cui.tgz,
the debate system, the same way) made to compile under PIMOS: OURS, a port.  The archive holds the KLIC version
alone; its KL1 is PIMOS code (`:- with_macro pimos.` in 95 of its 106
modules, the PIMOS forms of the file requests left as comments,
TYPE/ty_osif.kl1), and what KLIC has of its own is met here:

  EDITS          the calls PIMOS has under another name or form
  terms()        a term f(A,B) is the vector {f,A,B} in PIMOS, and KLIC's
                 functor/3 and arg/3 are what ICOT put for the vector
                 forms, which it left beside them as comments (ty_util.kl1
                 mk_pterm/5: `vector_element(X,1,XX,_X)` above
                 `arg(1,X,XX)`); in a body PIMOS's vector_element and
                 string_element have a fourth argument
  apart()        the one term that must not be taken for a vector, hp/2
  (files)        a `:- public` for every predicate called from another
                 module and not declared, and the with_macro line for the
                 11 HLIB modules, which have neither (KLIC wants neither)
  SHIM           (ref/native/helic2/*.kl1) the KLIC library modules it
                 names: klicio, unix, bag, stack, generic, io, ...

files(archive) gives {home name: text}.  Each edit must find its text the
number of times it says."""
import os
import re

# the packages of the archive this has been tried on; a member of the one is
# named otherwise in the other (cui's HLIB)
TOPS = ('drs/src/', 'cui/src/')
ALSO = {'getlUtil.kl1': 'h_getl.kl1', 'stio.kl1': 'h_stio.kl1'}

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
    ('TYPE/ty_osif.kl1', b'atom_table:get_atom_string(', 1, b'klicio:atom_string('),
    ('TYPE/ty_osif.kl1', b'atom_table:make_atom(', 1, b'klicio:make_atom('),
    ('TYPE/ty_osif.kl1', b'generic:search_character(String,Start,End,CharacterCode,Position)', 1,
     # not the built-in's bare name: this is the body of ty_osif's own
     # search_character/6 (PIMOS's com_basic.kl1 268 writes it so too)
     b'builtin:search_character(String,Start,End,CharacterCode,Position,_)'),
    ('TYPE/ty_osif.kl1', b'string(Pathname,_,8)', 2, b'string(Pathname,_,_)'),
    ('TYPE/ty_util.kl1', b'generic:string(String,Size,_ElementSize)', 1, b'string(String,Size,_ElementSize,_)'),
    # a string is of 16-bit elements in PIMOS (a typed line's word is
    # matched against "run", NETWORK/netRpar.kl1)
    ('HLIB/getlUtil.kl1', b'new_string(String1,Length,8)', 1, b'new_string(String1,Length,16)'),
    ('RBR/ppNLU.kl1', b'new_string(S,L,8)', 1, b'new_string(S,L,16)'),
    # KLIC orders atoms by their word (tag_and_value/3, a guard PIMOS has
    # not); any total order does (they are keys of a search tree, "only
    # use them as key"): here by name
    ('TYPE/ty_util.kl1', b'''comp_atom(X,Y,Z):-
    tag_and_value(X,_,Xv),tag_and_value(Y,_,Yv),Xv<Yv |
	Z=less.
comp_atom(X,Y,Z):-
    tag_and_value(X,_,Xv),tag_and_value(Y,_,Yv),Xv>Yv |
	Z=greater.''', 1, b'''otherwise.
comp_atom(X,Y,Z):- true |
    klicio:atom_string(X,Xs), klicio:atom_string(Y,Ys), comp_name(Xs,Ys,Z).
comp_name(X,Y,Z):- string_less_than(X,Y) | Z=less.
otherwise.
comp_name(X,Y,Z):- string(X,_,_), string(Y,_,_) | Z=greater.'''),
    # as the commented PIMOS lines above it (ty_top.kl1 573-577)
    ('TYPE/ty_top.kl1', b'    variable:wrap(Message,WrappedTerm),', 1,
     b'    variable:wrap(Message,Wrapped,20,20), vector_element(Wrapped,1,WrappedTerm,_),'),
    ('RBR/trcPr.kl1', b'builtin:print("TracerPrinterror"),', 1, b''),
    ('RBR/calcDan.kl1', b'get_dansuu/7', 1, b'get_dansuu/6'),   # KLIC does not look
]
# cui's own: slips its KLIC build passed over
CUI_EDITS = [
    # a missing comma: "..goal" "    show.." (KLIC joins the two strings)
    ('c_help.kl1', b'    show                goal"\n', 1, b'    show                goal",\n'),
    ('u_shell5.kl1', b'    get_help/1,\n    get_help/2.', 1, b'    get_help/2,\n    get_help/3.'),
]
SHIM = ('klicio.kl1', 'klicmods.kl1', 'klicbag.kl1', 'klicstack.kl1', 'klicos.kl1', 'stio.kl1')


def modules(archive):
    return {n: b for n, b in archive.items() if n.startswith(TOPS) and n.endswith('.kl1')}


def strip(t):
    """the text without comments, its strings emptied: read left to right,
    as a string may hold a `%` and a comment a `"`"""
    return re.sub(rb'#"."|"[^"\n]*"|%[^\n]*', lambda m: b'' if m.group(0)[:1] == b'%' else b'""', t)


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


def split_args(t, i):
    """(the arguments of the call whose '(' is t[i], the index past ')')"""
    depth, args, cur, q = 0, [], bytearray(), None
    for j in range(i, len(t)):
        c = t[j:j + 1]
        if q:
            q = None if c == q else q
        elif c in (b'"', b"'"):
            q = c
        elif c in (b'(', b'[', b'{'):
            depth += 1
            if depth == 1:
                continue
        elif c in (b')', b']', b'}'):
            depth -= 1
            if depth == 0:
                return args + [bytes(cur)], j + 1
        elif c == b',' and depth == 1:
            args.append(bytes(cur))
            cur = bytearray()
            continue
        cur += c
    raise ValueError('no end')


TERM_CALL = re.compile(rb'(functor|arg|vector_element|string_element)\(')


def terms(t):
    """functor/3, arg/3, and a body's vector_element/3 and string_element/3
    as PIMOS has them, comments and strings passed over.  Where a goal
    stands: a clause is a guard up to its `|` (all body without one), and
    a conditional's parts are guards up to their `->`"""
    out, n = bytearray(), 0
    i = 0

    def ends(i, seps):
        """which of seps comes first at this level from i on"""
        depth, q = 0, None
        while i < len(t):
            c = t[i:i + 1]
            if q:
                q = None if c == q else q
            elif c in (b'"', b"'") and t[i - 1:i] != b'#':
                q = c
            elif c == b'#' and t[i + 1:i + 2] == b'"':
                i += 4                  # a character code, #"c"
                continue
            elif c == b'%':
                i = t.find(b'\n', i)
                if i < 0:
                    return None
            elif depth == 0 and any(t.startswith(x, i) for x in seps):
                return next(x for x in seps if t.startswith(x, i))
            elif c in (b'(', b'[', b'{'):
                depth += 1
            elif c in (b')', b']', b'}'):
                depth -= 1
                if depth < 0:
                    return None
            i += 1
        return None
    END = (b'.\n', b'.\r', b'. ', b'.\t', b'.%')
    guard, stack, fresh = ends(0, (b'|',) + END) == b'|', [], True
    while i < len(t):
        c = t[i:i + 1]
        if fresh and not c.isspace() and c != b'%':
            fresh, guard, stack = False, ends(i, (b'|',) + END) == b'|', []
        if c == b'%':
            j = t.find(b'\n', i)
            j = len(t) if j < 0 else j
            out += t[i:j]
            i = j
            continue
        if c == b'#' and t[i + 1:i + 2] == b'"':
            out += t[i:i + 4]
            i += 4
            continue
        if c in (b'"', b"'"):
            j = t.index(c, i + 1) + 1
            out += t[i:j]
            i = j
            continue
        m = TERM_CALL.match(t, i)
        if m and not re.match(rb'[\w:]', t[i - 1:i]):
            args, j = split_args(t, m.end() - 1)
            name, new = m.group(1), None
            if name == b'functor' and guard and len(args) == 3:
                n += 1
                x, p, a = args
                new = b'vector(%s,Size_%d),vector_element(%s,0,%s)' % (x, n, x, p)
                if a.strip() != b'_':
                    new += b',%s:=Size_%d-1' % (a, n)
            elif name == b'arg' and len(args) == 3:
                new = b'vector_element(%s,%s,%s%s)' % (args[1], args[0], args[2], b'' if guard else b',_')
            elif name != b'functor' and not guard and len(args) == 3:
                new = b'%s(%s,_)' % (name, b','.join(args))
            if new:
                out += new
                i = j
                continue
        if c == b'(':
            stack.append(guard)
            if ends(i + 1, (b'->',)) == b'->':
                guard = True
        elif c in (b'[', b'{'):
            stack.append(guard)
        elif c in (b')', b']', b'}') and stack:
            guard = stack.pop()
        elif t.startswith(b'->', i) and stack:
            guard = False
        elif c == b';' and stack:
            guard = ends(i + 1, (b'->', b';')) == b'->'
        elif c == b'|' and not stack:
            guard = False
        elif c == b'.' and (t[i + 1:i + 2].isspace() or t[i + 1:i + 2] in (b'%', b'')):
            fresh = True
        out += c
        i += 1
    return bytes(out)


def apart(t, name):
    """name(A,B) written name(A,B,[]) everywhere.  In PIMOS hp(I,X) is the
    vector {hp,I,X}, and RBR's clauses try {Q,CL,OC} before it
    (rbrNLUD.kl1 solve0, solveOR): KLIC keeps the two apart, here the
    length does"""
    out, i = bytearray(), 0
    for m in re.finditer(rb'\b' + name + rb'\(', t):
        if m.start() < i or b'%' in t[t.rfind(b'\n', 0, m.start()) + 1:m.start()]:
            continue
        args, j = split_args(t, m.end() - 1)
        assert len(args) == 2, args
        out += t[i:j - 1] + b',[])'
        i = j
    return bytes(out + t[i:])


def files(archive):
    src = modules(archive)
    base = {n.split('/')[-1]: n for n in src}
    assert len(base) == len(src), 'two members of one name'

    def member(name):
        return base[name] if name in base else base[ALSO[name]]
    for m, old, n, new in EDITS + (CUI_EDITS if 'c_help.kl1' in base else []):
        at = member(m.split('/')[-1])
        got = src[at].count(old)
        assert got == n, (at, old, got)
        src[at] = src[at].replace(old, new)
    used = calls([strip(t) for t in src.values()])
    out = {}
    for n, t in src.items():
        t = apart(terms(t), b'hp')
        bare = strip(t)
        name = re.search(rb':-\s*module\s+(\w+)\s*\.', t)
        said = {x.decode().replace(' ', '') for d in re.findall(rb':-\s*public\s([^.]*)\.', bare)
                for x in re.findall(rb'\w+\s*/\s*\d+', d)}
        # called from another module, not declared, and defined here
        pub = sorted(p for p in used.get(name.group(1).decode(), ()) if p not in said
                     and re.search(rb'(?m)^\s*' + p.split('/')[0].encode() + rb'\b', bare))
        add = ('\n:- public %s.' % ', '.join(pub) if pub else '') + ('' if said else '\n:- with_macro pimos.')
        if add:
            t = t.replace(name.group(0), name.group(0) + add.encode() + b'\n', 1)
        out[n.split('/')[-1]] = t
    for n in SHIM:
        with open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'helic2', n), 'rb') as f:
            out[member(n).split('/')[-1] if n in ALSO else n] = f.read()
    return out
