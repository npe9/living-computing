#!/usr/bin/env python3
"""LAX and SAX for ICOTEXT (IFS No.46): what psi/icotext.py puts in the
machine's library so that the held program gets past its first call into
LAX.  OURS, 2026-12-26 (owner: "It's fine to add capabilities"; stand-ins
where the original does not exist).

    python3 -I psi/icotext_lax.py              the parts, counted
    python3 -I psi/icotext_lax.py lax TEXT     TEXT through LAX (lexs, sems,
                                               select, data_change), printed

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
# a slot read inside a structure in a goal's or head's argument, and a
# variable first bound by the goal after the built-in that takes it.
ADAPT = (
    ('_source/lex_inter.esp', '    :convert_to_16(#cesp##string,_String,String),\n',
     '    String = _String,\n', 1),
    ('_source/lex_inter.esp', '    second(STRM,[[文頭,meta,1,_,_,nil,Lex!top_rcg,文頭,_]]),',
     '    TopRcg = Lex!top_rcg, EndLcg = Lex!end_lcg,\n'
     '    second(STRM,[[文頭,meta,1,_,_,nil,TopRcg,文頭,_]]),', 1),
    ('_source/lex_inter.esp', '[[文末,meta,Len3,_,_,Lex!end_lcg,nil,文末,_|_]]',
     '[[文末,meta,Len3,_,_,EndLcg,nil,文末,_|_]]', 1),
    ('_source/lex_inter.esp', '    vector_to_list(ALSV,Tail,CL),\n    Tail = C0,\n',
     '    vector_to_list(ALSV,C0,CL),\n', 1),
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
    part of the entry before (INFERENCE: every use reads so)"""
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
        sn = sem.setdefault(rule, len(sem) + 1)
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


def install(m):
    """the classes put in machine M's library (icotext.install)"""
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


def first(m, obj, sel, args):
    """the first solution of a send, held (the bindings stand while the
    generator lives, so it is returned too), or None"""
    g = m.solve_send(obj, sel, list(args) + [obj])
    for _ in g:
        return g
    return None


def analyse(m, sentence):
    """SENTENCE through LAX as ki_h3.esp analyze/6 sends it -> dict of the
    terms lexr, sems, sel, bun, data (absent from the step that fails on),
    and `live`, the generators that keep them bound"""
    import espc
    import kl0 as K
    out, live = {}, []
    inf = K.ClassRef('lax##laxinf')

    def step(name, obj, sel, args):
        v = K.Var()
        g = first(m, obj, sel, args + [v])
        if g is None:
            return None
        live.append(g)
        out[name] = K.deref(v)
        return out[name]
    out['live'] = live
    lex = step('lex', inf, 'get_lex_obj', [K.Str('source')])
    sem = step('sem', inf, 'get_sem_obj', [K.Str('source')])
    text = K.Str(espc.jis_text(sentence))
    lexr = step('lexr', lex, 'lexs', [text])
    sems = lexr is not None and step('sems', sem, 'sems', [lexr])
    sel = sems and step('sel', K.ClassRef('laxobj##select'), 'select', [sems])
    if sel:
        bun, data = K.Var(), K.Var()
        g = first(m, K.ClassRef('ict4##sax_data_change'), 'data_change', [sel, bun, data])
        if g:
            live.append(g)
            out['bun'], out['data'] = K.deref(bun), K.deref(data)
    return out


def main(argv):
    if argv[:1] == ['lax'] and len(argv) == 2:
        import icotext
        r = analyse(machine(), argv[1])
        for k in ('lexr', 'sems', 'sel', 'bun', 'data'):
            print(k, icotext.term_text(r[k]) if k in r else 'FAILED')
        return 0
    p = templates()
    print(' '.join('%s %d' % kv for kv in translate.counts.items()))
    for k, ts in p.items():
        print(k, len(ts), '' if k == 'dictionary' else ' '.join(t.id for t in ts))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
