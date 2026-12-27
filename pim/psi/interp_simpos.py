"""SIMPOS methods the interpreter's stand-in needs (S6, 2026-12-27), as kl0
models.  OURS stand-ins, NOT SIMPOS (psi/standin/interpreter.esp is the
interpreter itself; these are what ESP cannot say on kl0).  Installed with
psi/apps_simpos.py's.  Each has its grade in LABELS.
"""
LABELS = {
    ('simpos##interpreter', 'class', 'clauses', 5):
        'OURS (selector and body): the clauses of the class\'s dynamic predicate Name/Arity in order, from '
        'kl0.dynamic_store (what pmi fd runs), each {code, Code} (compiled by the Librarian) or {clause, '
        'ArgVector, Body} (asserted; a fact\'s body `true`), its variables new ones; else a compiled local '
        'predicate as one {code, Code}; fails when the class has neither.  PRINTED that the two kinds of code '
        'call each other: TR-057 p8-9, TM-225 p7',
    ('simpos##interpreter', 'class', 'apply', 3):
        'INFERENCE (the KL0 built-in apply/2, HELD-SOURCE cil src/cil_kl0.esp:93 and :524-535: the predicate '
        'the code names, entered with the vector\'s elements as its arguments); the opcode (2f1 APPLY) is not '
        'witnessed, so a model: OURS',
    ('simpos##interpreter', 'class', 'named_send', 5):
        'OURS (selector): `Class:Method(Object, ...)`, as kl0 runs a compiled named send (Machine.dispatch, '
        'decision F6-7)',
    ('simpos##interpreter', 'class', 'refused', 2):
        'OURS: a goal the interpreter does not run stops loudly (Refusal), never fails silently',
}


def install(models, K):
    C = 'simpos##interpreter'

    def answer(m, i, t):
        return m.proceed() if m.unify(m.x[i], t) else m.fail()

    def clauses(m):
        cid = K.deref(m.x[0])
        name, n = K.deref(m.x[1]), K.deref(m.x[2])
        cid = m.lib_class_named(K.class_atom_name(cid) or '') if not isinstance(cid, K.ClassRef) else cid.cid
        if cid is None or not isinstance(name, K.Atom):
            return m.fail()
        es, code = [], None
        for e in K.dynamic_store(m.lib).get((cid, name.name, n), ()):
            if e[0] == 'code':
                es.append(K.Vec([K.Atom('code'), K.CodeRef(m.code(cid), e[1])]))
                continue
            t, body = K.copy_fresh(e[1], {}, False), K.Atom('true')
            if e[0] == 'rule':
                t, body = K.deref(t.args[1]), t.args[2]
            es.append(K.Vec([K.Atom('clause'), K.Vec(t.args[1:] if isinstance(t, K.Vec) else []), body]))
        if not es and (cid, name.name, n) not in K.dynamic_store(m.lib):
            for p in m.lib.templates[cid].locals:
                if (p.name, p.arity) == (name.name, n):
                    code = K.Vec([K.Atom('code'), K.CodeRef(m.code(cid), p.offset)])
            if code is None:
                return m.fail()
            es = [code]
        out = K.NIL
        for e in reversed(es):
            out = K.Cons(e, out)
        return answer(m, 3, out)

    def apply(m):
        c, a = K.deref(m.x[0]), K.deref(m.x[1])
        p = c.code.preds.get(c.off) if isinstance(c, K.CodeRef) else None
        if p is None or not isinstance(a, K.Vec):
            raise K.Refusal('built-in', 'apply/2 of %r, %r' % (c, a))
        if len(a.args) != p.arity:
            raise K.Refusal('built-in', 'apply/2: %s/%d given %d arguments' % (p.name, p.arity, len(a.args)))
        for i, v in enumerate(a.args):
            m.x[i] = v
        m.enter_pred(p)
        m.pc = (c.code, c.off)

    def named_send(m):
        cls, name, obj, args = (K.deref(m.x[i]) for i in range(4))
        for i, v in enumerate(args.args):
            m.x[i] = v
        n = len(args.args) + 1
        m.x[n - 1] = obj
        return m.dispatch(obj, name.name, n, cls.cid)

    def refused(m):
        g = K.deref(m.x[0])
        raise K.Refusal('unbound argument' if isinstance(g, K.Var) else 'interpreter',
                        'interpret/2: the goal %.200r is not run' % (g,))

    models[(C, 'class', 'clauses', 5)] = clauses
    models[(C, 'class', 'apply', 3)] = apply
    models[(C, 'class', 'named_send', 5)] = named_send
    models[(C, 'class', 'refused', 2)] = refused
