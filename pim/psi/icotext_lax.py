#!/usr/bin/env python3
"""LAX and SAX for ICOTEXT (IFS No.46): what psi/icotext.py puts in the
machine's library so that the held program gets past its first call into
LAX.  OURS, 2026-12-26 (owner: "It's fine to add capabilities"; stand-ins
where the original does not exist).

    python3 -I psi/icotext_lax.py              the parts, counted
    python3 -I psi/icotext_lax.py lax TEXT     TEXT through LAX, SAX and the
                                               meaning construction, printed

ICOTEXT calls LAX and SAX classes of the SIMPOS versions, which no archive
holds (psi/readme/icotext.md).  What is held, and used here:

  HELD   src/source.lax (IFS 46): the morphological dictionary, with its
         connection rules and meaning-construction rules.  INSTALL 2 (2)
         "Translate and save LAX dictionary": done by translate() below
         into ESP classes of package laxobj (the translator is OURS; the
         rules' text is copied as it stands).
  HELD   IFS 37 (cesp/morphana): lex_interpreter, control_interpreter
         (_source/lex_inter.esp), sem_interpreter, sem_call_interpreter
         (_source/sem_inter.esp), laxobj##convert (OBJECT/convert.esp):
         LAX's own analysis, compiled from the archive with the changes
         ADAPT lists.
  HELD   laxobj##select, laxobj##sax_sem_type, saxobj##check_gr_sem and
         the rest of ICOTEXT's own (compiled by psi/icotext.py).
  OURS   psi/standin/icotext/*.esp: lax##laxinf (the adapter),
         laxsys##imf_dictionary (the dictionary in memory),
         sax##lax_sax, sax##sax_starter, saxobj##rdg_v26_4.

The archives are read in memory only; nothing of them, and no translated
class, is written to the repository.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.join(HERE, '..', 'tools'), os.path.join(HERE, '..', 'ref', 'pimm'),
           os.path.join(HERE, '..', 'asm')):
    if _p not in sys.path:
        sys.path.insert(0, _p)

MORPHANA = 'natural-lang/cesp/morphana.tar.Z'
STANDIN = os.path.join(HERE, 'standin', 'icotext')
HELD = ('_source/lex_inter.esp', '_source/sem_inter.esp', 'OBJECT/convert.esp')
NO_MACROS = (r'\s+with_macro\s+lax##strs', '')
# The changes to the held IFS 37 text (OURS), each (file, old, new, count).
# macro.esp maps ESP onto CESP (README 3); on SIMPOS its banks are not
# needed, so the with_macro clauses go (NO_MACROS), and with them the one
# CESP-only call left in the text, the conversion of a string to 16 bits.
# The rest keeps the meaning and only avoids what psi/espc.py refuses:
# a slot read inside a structure in a goal's argument, and vector_to_list/3
# with a tail bound only by the goal after it (append_atom/3: join/3 does
# the append).
ADAPT = (
    ('_source/lex_inter.esp', '    :convert_to_16(#cesp##string,_String,String),\n',
     '    String = _String,\n', 1),
    ('_source/lex_inter.esp', '    second(STRM,[[文頭,meta,1,_,_,nil,Lex!top_rcg,文頭,_]]),',
     '    TopRcg = Lex!top_rcg, EndLcg = Lex!end_lcg,\n'
     '    second(STRM,[[文頭,meta,1,_,_,nil,TopRcg,文頭,_]]),', 1),
    ('_source/lex_inter.esp', '[[文末,meta,Len3,_,_,Lex!end_lcg,nil,文末,_|_]]',
     '[[文末,meta,Len3,_,_,EndLcg,nil,文末,_|_]]', 1),
    ('_source/lex_inter.esp', '    list_to_vector(AL,ALSV,_),\n    vector_to_list(ALSV,Tail,CL),\n'
     '    Tail = C0,\n', '    join(AL,C0,CL),\n', 1),
    ('_source/lex_inter.esp', 'send_dat(R,_):- \n', 'join([],L,L):-!;\njoin([X|R],L,[X|M]):-join(R,L,M);\n\n'
     'send_dat(R,_):- \n', 1),
)


def member(name):
    import espc
    import ifs_sweep as X
    if not hasattr(member, 'files'):
        member.files = dict(X.archive(MORPHANA))
    return espc.esplex.decode(member.files[name])[0].replace('\x00', '').replace('\r', '')


def held_text(name):
    """the held IFS 37 file NAME with ADAPT's changes; a change that does
    not find its text stops loud"""
    t = re.sub(NO_MACROS[0], NO_MACROS[1], member(name))
    for f, old, new, n in ADAPT:
        if f == name:
            if t.count(old) != n:
                raise SystemExit('icotext_lax: %s: %r found %d times, not %d' % (name, old, t.count(old), n))
            t = t.replace(old, new)
    return t


# ------------------------------------------------------------ the dictionary
DICTS = 64                      # source.lax "classes(64)"
CHUNK = 99                      # rules per class: semdic_div.esp set_class/4 (HELD)


def items(text):
    """the dictionary's clauses between begin(spec) and end(spec):
    [(category, surface, token, left, right, rule)], `same` replaced by the
    part of the entry before.  PRINTED: TM-756 PDF p.255 (LAX volume, folio
    109) gives the three uses: `A :: same.` the whole entry before, with its
    rule if it has one; `A :: .. && .. $$ same.` its rule only; `A :: same
    $$ [..].` its connections only.  An entry need have no rule (folios 107
    and 109, "for segmentation alone the former is enough"): rule None.  The
    token may be left out when it is the surface (PDF p.256, LAX p.110)."""
    text = re.sub(r'%[^\n]*', '', text)
    body = text[text.index('begin(spec).') + len('begin(spec).'):]
    out, cat, prev = [], None, None
    for it in re.split(r'\.(?=\s|$)', body):
        it = re.sub(r'\s+', ' ', it).strip()
        if not it:
            continue
        m = re.match(r'^(begin|end)\((\S+)\)$', it)
        if m:
            if m.group(1) == 'end' and m.group(2) == 'spec':
                return out
            cat, prev = (m.group(2) if m.group(1) == 'begin' else None), None
            continue
        head, rest = re.match(r'^(.*?)\s*::\s*(.*)$', it).groups()
        parts = re.split(r'\s*(?:&&|\$\$)\s*', rest)
        marks = re.findall(r'&&|\$\$', rest)
        if parts == ['same']:
            new = prev
        elif marks == ['$$'] and parts[0] == 'same':
            new = (prev[0], prev[1], parts[1])
        elif marks == ['&&']:                       # no rule: segmentation alone
            new = (parts[0], parts[1], None)
        elif marks == ['&&', '$$']:
            new = tuple(prev[i] if p == 'same' else p for i, p in enumerate(parts))
        else:
            raise SystemExit('icotext_lax: an entry not understood: %r' % it[:80])
        prev = new
        m = re.match(r"^'?([^()']+)'?\s*(?:\(\s*'?([^()']+)'?\s*\))?$", head)
        if not m:
            raise SystemExit('icotext_lax: a surface not understood: %r' % head)
        out.append((cat, m.group(1), m.group(2) or m.group(1)) + new)
    raise SystemExit('icotext_lax: no end(spec)')


def connection(text):
    """`aaa([..])`, `[aaa([..]),end([..])]` or `[{..}]` as a list"""
    return text if text.startswith('[') else '[%s]' % text


def quote(name):
    return "'%s'" % name


def translate(text):
    """source.lax -> [ESP class text], package laxobj: the entries by the
    first character's low six bits (dict.esp get_file_no, HELD:
    and(Key, trie_len-1)), the categories (one per distinct name, left,
    right and rule), the left and right sets and the rules, each table by
    its number"""
    import espc
    sid = {connection('end([文節,文末])'): 1, connection('end([文節])'): 2}    # trans.esp pass/7
    cid = {connection('end([文節,文頭])'): 1, connection('end([文節])'): 2}
    sem, cats, dicts = {}, {}, {}
    for cat, sur, tok, left, right, rule in items(text):
        ln = sid.setdefault(connection(left), len(sid) + 1)
        rn = cid.setdefault(connection(right), len(cid) + 1)
        sn = 0 if rule is None else sem.setdefault(rule, len(sem) + 1)     # 0: sem.esp get_sem
        cn = cats.setdefault((cat, ln, rn, sn), len(cats) + 1)
        codes = [espc.jis_code(c) for c in sur]
        dicts.setdefault(codes[0] % DICTS, {}).setdefault(codes[0], []).append((codes[1:], sur, tok, cn))
    out = []

    def cls(name, method, arity, rows):
        v = ','.join('ABC'[:arity - 1])
        return ('use_package(laxobj).\nclass %s has\n:%s(_,%s) :- %s(%s);\nlocal\n%s\nend.\n'
                % (name, method, v, method, v, '\n'.join(rows)))
    for n in sorted(dicts):
        rows = []
        for key, es in sorted(dicts[n].items()):
            es = sorted(es, key=lambda e: len(e[0]))        # stable: the source's order
            rows.append('entries(%d,[%s]);' % (key, ',\n'.join(
                '{[%s],{{%s,%s},%d,0}}' % (','.join(map(str, c)), quote(s), quote(t), k) for c, s, t, k in es)))
        out.append(cls('source_ld%03d' % n, 'entries', 3, rows))
    control = ['dict_class(%d,#laxobj##source_ld%03d);' % (n, n) for n in sorted(dicts)]
    tables = (('cat', ['cat(%d,{%s,%d,%d,%d,_});' % (k, quote(c), ln, rn, sn)
                       for (c, ln, rn, sn), k in cats.items()]),
              ('sid', ['sid(%d,%s);' % (k, t) for t, k in sid.items()]),
              ('cid', ['cid(%d,%s);' % (k, t) for t, k in cid.items()]),
              ('sem', ['sem(%d,%s);' % (k, t) for t, k in sem.items()]))
    for name, rows in tables:
        for i in range(0, len(rows), CHUNK):
            out.append(cls('source_%s%d' % (name, i // CHUNK), name, 3, rows[i:i + CHUNK]))
            control.append('table(%s,%d,#laxobj##source_%s%d);' % (name, i // CHUNK, name, i // CHUNK))
    out.append('use_package(laxobj).\nclass source_control has\n:dictionary_name(_,"source");\n'
               ':dict_class(_,N,C) :- dict_class(N,C);\n'
               ':table_class(_,T,N,C) :- K = (N-1)/%d, table(T,K,C);\nlocal\n%s\nend.\n'
               % (CHUNK, '\n'.join(control)))
    translate.counts = dict(entries=sum(len(e) for d in dicts.values() for e in d.values()),
                            categories=len(cats), left=len(sid), right=len(cid), rules=len(sem),
                            classes=len(out))
    return out


# --------------------------------------------------------------- compilation
_PARTS = None


def compile_text(text, path):
    import espc
    pkg = re.search(r'^\s*use_package\((\w+)\)', text, re.M).group(1)
    ts, failed = espc.compile_text(text, pkg, path=path)
    if failed:
        raise SystemExit('icotext_lax: %s: %s' % (path, failed))
    espc.check_standin_refusals(ts, path)
    return ts


def templates():
    """every class above compiled: {'dictionary': [...], 'held': [...],
    'ours': [...]}"""
    global _PARTS
    if _PARTS is None:
        import icotext
        ours = []
        for f in sorted(os.listdir(STANDIN)):
            if f.endswith('.esp'):
                with open(os.path.join(STANDIN, f), encoding='utf-8') as fh:
                    ours += compile_text(fh.read(), f)
        for t in ours:
            t.standin = True
        _PARTS = dict(
            dictionary=[t for x in translate(icotext.text('src/source.lax'))
                        for t in compile_text(x, 'source.lax')],
            held=[t for f in HELD for t in compile_text(held_text(f), f)], ours=ours)
    return _PARTS


def atom_token(m):
    """:get_atom_token(#symbolizer, Atom, ^Token) -- the list of the atom's
    character codes.  HELD: IFS 37 macro.esp, `:get_atom_token(Class,Atom,
    Token) => ... :string_to_list(Class,Token,String1)`; ICOTEXT appends
    such tokens and enters them as atoms (kkr_data_make.esp:77-82).  For
    ICOTEXT's machine only: kl0's own answers a number (cal2.12's use), as
    psi/kwic_esp.py's session has its own."""
    import kl0 as K
    a = K.deref(m.x[0])
    if not isinstance(a, K.Atom):
        raise K.Refusal('simpos', 'get_atom_token/3 of %r' % (a,))
    t = K.NIL
    for c in reversed(K.Str(a.name).codes()):
        t = K.Cons(c, t)
    return m.proceed() if m.unify(m.x[1], t) else m.fail()


def enter_atom(m):
    """:enter_atom(#symbolizer, ^Atom, Codes), kl0's, with a code list whose
    end is unbound read up to there.  HELD use: node_make.esp input_data/4
    (`:append(#sem_data_util,[9048,9008+Cnt+1],Token,Token2),
    :enter_atom(#symbolizer,Atom,Token2)`, Token never bound; its comment:
    [9048] = 'X'), the names X1, X2 of cases no phrase fills.  INFERENCE:
    SIMPOS must have taken such a list."""
    import kl0 as K
    items, t = [], K.deref(m.x[1])
    while isinstance(t, K.Cons):
        items.append(t.args[0])
        t = K.deref(t.args[1])
    if items and isinstance(t, K.Var):
        t = K.NIL
        for c in reversed(items):
            t = K.Cons(c, t)
        m.x[1] = t
    return K.Machine.symbolizer_enter_atom(m)


def install(m):
    """the classes put in machine M's library, and three symbolizer methods
    (icotext.install): the two above; get_atom/3 as enter_atom/3.
    INFERENCE from held callers for get_atom/3 (kappa2 bcell.esp: `(:get_atom(
    #symbolizer,Value,S),! ; :enter_atom(#symbolizer,Value,S))`): the atom of
    a string or token list if there is one already.  Whether SIMPOS's
    table had it cannot be known, so here there always is (OURS);
    node_make.esp:170,175 ask for a verb's dictionary form."""
    m.models = dict(m.models)           # this machine's own table
    m.models[('simpos##symbolizer', 'class', 'get_atom_token', 3)] = atom_token
    m.models[('simpos##symbolizer', 'class', 'get_atom', 3)] = enter_atom
    m.models[('simpos##symbolizer', 'class', 'enter_atom', 3)] = enter_atom
    for part in templates().values():
        for t in part:
            m.lib.add(t)
            if hasattr(m, 'catalogue'):
                m.catalogue[t.id] = dict(text=None, file=None, version=None, object=True)


# --------------------------------------------------------------- by hand
def machine():
    """a machine with ICOTEXT's classes and these, no session"""
    import icotext
    import simpos_live as SL
    m = SL.Session(SL.Screen(None)).m
    m.reset()
    for t in icotext.compile_packages()[0]:
        m.lib.add(t)
    install(m)
    return m


# ki_h3.esp's own steps (get_dict_obj/3, analyze/6, analyze2/5: HELD) in one
# message, each result kept frozen in a slot under its name (OURS), so a
# test and the command line can read how far a sentence gets.
PROBE = """
use_package(ict4).
class lax_probe has
attribute trace := [];
:run(Class, Sent) :- Class!trace := [],
        :get_lex_obj(#lax##laxinf, "source", Lex), :get_sem_obj(#lax##laxinf, "source", Sem),
        :lexs(Lex, Sent, Lexr), keep(lexr, Lexr),
        :sems(Sem, Lexr, Sems), keep(sems, Sems),
        :select(#laxobj##select, Sems, Sel), keep(sel, Sel),
        :search_bunsetu(#ict4##link_keitai, Sems, Sel),
        :data_change(#ict4##sax_data_change, Sel, Bun, Data), keep(bun, Bun), keep(data, Data),
        :conv(#sax##lax_sax, Data, Sax_In), keep(sax_in, Sax_In),
        :parse(#sax##sax_starter, #saxobj##rdg_v26_4, Sax_In, Sax_Out), !, keep(sax_out, Sax_Out),
        :data_make(#ict4##kkr_data_make, Sax_Out), !,
        :imi_data_get(#ict4##kkr_data_make, 1, Imi), keep(imi, Imi),
        :test(#ict4##kkr_uke_data, Imi, Bun, Kkr), !, keep(kakari, Kkr),
        :test(#ict4##node_data, Imi, Bun, Node), !, keep(nodes, Node),
        :test(#ict4##buntai_data, Imi, Bun, Style), !, keep(style, Style);
local
keep(Name, Term) :- melt(#lax_probe!trace, Old), freeze([{Name, Term}|Old], New),
        #lax_probe!trace := New;
end.
"""
PARTS = ('lexr', 'sems', 'sel', 'bun', 'data', 'sax_in', 'sax_out', 'imi', 'kakari', 'nodes', 'style')


def analyse(m, sentence):
    """SENTENCE through PROBE -> {part: term}, the parts it reached"""
    import espc
    import icotext
    import kl0 as K
    if 'ict4##lax_probe' not in getattr(m, 'lax_probe', ()):
        for t in compile_text(PROBE, 'PROBE'):
            m.lib.add(t)
        m.lax_probe = {'ict4##lax_probe'}
    probe = K.ClassRef('ict4##lax_probe')
    for _ in m.solve_send(probe, 'run', [K.Str(espc.jis_text(sentence)), probe]):
        break
    trace = icotext._items(icotext.class_slots(m, 'ict4##lax_probe')['trace'])
    return {K.deref(x.args[0]).name: K.deref(x.args[1]) for x in trace}


def main(argv):
    if argv[:1] == ['lax'] and len(argv) == 2:
        import icotext
        r = analyse(machine(), argv[1])
        for k in PARTS:
            if k not in r:
                print('stopped before', k)
                break
            print(k, icotext.term_text(r[k]))
        return 0
    p = templates()
    print(' '.join('%s %d' % kv for kv in translate.counts.items()))
    for k, ts in p.items():
        print(k, len(ts), '' if k == 'dictionary' else ' '.join(t.id for t in ts))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
