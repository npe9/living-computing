"""LAX and SAX for ICOTEXT (psi/icotext_lax.py, psi/standin/icotext/;
psi/readme/icotext.md "LAX and SAX"): the held dictionary src/source.lax
translated, the held IFS 37 interpreters run on it, and the OURS adapter,
dictionary object, SAX starter and dependency grammar.

The oracles, none of them made here:
  - dummy_ki.esp :dum/1 (IFS 46, HELD), LAX's result for 私がパンを食べた。
    as its authors pasted it: places, categories, connections, readings,
    features and case frames.  An earlier dictionary's: its 食べた。 lacks
    the 。 in sur and has voice and neg, so those are not compared;
  - rdg_gram_exp.tex (IFS 44, PRINTED): the output [[SYN...], [REL...]]
    and the example 私が 食べた, whose frames get the number of 私が;
  - Fig. 4.1 (doc/ipsj-nl-paper, its caption) is the same sentence's.
The other sentences (ki_dat.esp) have no held result; what is pinned for
them is that ICOTEXT's own modules take the structures to the end, and a
few attachments that Japanese leaves no doubt about.
Only counts and short fragments are pinned: the archive's text is not in
the repository.

Injections (tools/injections/icotext_lax.json): the observed sets are in
that file.
"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)

import icotext  # noqa: E402
import icotext_lax as L  # noqa: E402

S1 = '私がパンを食べた。'
_M = {}


def analysed(sentence):
    """{part: text} of SENTENCE, one machine for all (its results text)"""
    if sentence not in _M:
        if 'machine' not in _M:
            _M['machine'] = L.machine()
        r = L.analyse(_M['machine'], sentence)
        _M[sentence] = {k: plain(v) for k, v in r.items()}
    return _M[sentence]


def plain(t):
    """a kl0 term as Python: lists, tuples for vectors, text for atoms and
    strings, None for an unbound variable"""
    import kl0 as K
    t = K.deref(t)
    if isinstance(t, K.Var):
        return None
    if isinstance(t, K.Cons) or t is K.NIL or (isinstance(t, K.Atom) and t.name == '[]'):
        return [plain(x) for x in icotext._items(t)]
    if isinstance(t, K.Vec):
        return tuple(plain(x) for x in t.args)
    return t if isinstance(t, int) else icotext.term_text(t)


def held_dum():
    """dummy_ki.esp :dum/1's Input as Python (read in memory)"""
    import kl0 as K
    t = icotext.text('src/dummy_ki.esp').replace('\r', '')
    body = t[t.index('Input = ', t.index(':dum(_)')):]
    body = body[body.index('{'):body.index(',\n    Ans')]
    m = L.machine()
    for x in L.compile_text('use_package(ict4).\nclass held_dum has\n:v(_, X) :- X = %s;\nend.\n' % body, 'dum'):
        m.lib.add(x)
    v, c = K.Var(), K.ClassRef('ict4##held_dum')
    for _ in m.solve_send(c, 'v', [v, c]):
        return plain(v)


class Dictionary(unittest.TestCase):
    def test_translation(self):
        L.templates()
        self.assertEqual(L.translate.counts, dict(entries=6355, categories=1678, left=211, right=233,
                                                  rules=1544, classes=104))
        es = L.items(icotext.text('src/source.lax'))
        self.assertEqual(len(es), 6355)
        # `same`: 湧か has 渡's whole entry; a rule after it replaces the rule only
        self.assertEqual(es[0][:3], ('動詞語幹', '渡', '渡'))
        self.assertEqual(es[1][3:], es[0][3:])
        bus = next(e for e in es if e[1] == 'バス')
        self.assertIn('乗物', bus[5])
        self.assertIn('end([文節])', bus[3])
        # surface(token)
        self.assertIn(('rnp', 'が', 'を'), [e[:3] for e in es])

    def test_unknown_dictionary(self):
        # a name with no dictionary fails (ki_h3.esp set_dict/2 then says
        # to choose another); the atom the dictionary menu gives is taken
        import kl0 as K
        analysed(S1)
        m, c = _M['machine'], K.ClassRef('lax##laxinf')
        for name, n in ((K.Str('nosuch'), 0), (K.Str('source'), 1), (K.Atom('source'), 1)):
            self.assertEqual(sum(1 for _ in m.solve_send(c, 'get_lex_obj', [name, K.Var(), c])), n, name)

    def test_unregistered_word(self):
        # a character the dictionary lacks: LAX's own 未登録語
        # (lex_inter.esp conn02/8, the ADAPT join/3)
        r = analysed('鼬が鯰を食べた。')
        self.assertIn("未登録語", repr(r['lexr']))


class Oracles(unittest.TestCase):
    def test_held_sample(self):
        held, ours = held_dum(), analysed(S1)['sems']
        self.assertEqual(len(ours), len(held))              # 10: a place per character and the ends
        self.assertEqual([i for i, x in enumerate(ours) if x and i], [i for i, x in enumerate(held) if x and i])
        for i in (1, 3, 6):
            for mor, sem, ptr, _no in held[i]:
                # the same morphemes, connections and next place, and one of
                # them with the sample's reading (its nouns' feature is an
                # atom where this dictionary has a list)
                got = [r[1][0] for r in ours[i] if r[0] == mor and r[2] == ptr]
                self.assertNotEqual(got, [], (i, mor))
                last = 0 if i == 6 else 1           # た's reading; the case particle's
                self.assertIn(sem[0][last][:1] + sem[0][last][4:], [g[last][:1] + g[last][4:] for g in got])
        # が: the four readings the sample has
        self.assertEqual(sorted({r[1][0][1][4] for r in ours[1] if r[0][1][0] == 'が'}),
                         sorted({r[1][0][1][4] for r in held[1]}))

    def test_held_frames(self):
        # 食べ's two frames, their cases, features and deep cases
        def cases(features):
            f = dict(x for x in features if len(x) == 2)['frame']
            # (case, (features, (deep case, number))); が is が/は since
            return [[('が' if c[1] == ('/', 'が', 'は') or c[1] == (('/', 'が', 'は'),) else c[1],
                      c[2][1], c[2][2][1]) for c in x] for x in f]
        held = cases(held_dum()[6][0][1][1])
        self.assertEqual([len(f) for f in held], [2, 2])
        self.assertEqual(cases(analysed(S1)['data'][2][2][0][1]), held)

    def test_printed_rdg_output(self):
        # [[SYN1..], [REL1..]], REL = {rank, from, to, modif, detail}; the
        # frame's variables get the dependents' numbers
        (_, (syn, rel), _, _), = analysed(S1)['sax_out']
        self.assertEqual(rel, [('a', 1, 3, 'modif', ['obj_rel', 'case']), ('a', 2, 3, 'modif', ['obj_rel', 'case'])])
        frame = dict(x for x in syn[2] if len(x) == 2)['frame']
        self.assertEqual([[c[2][2][2] for c in f] for f in frame], [[1, None], [1, 2]])


def arcs(sentence):
    return [tuple(sorted((r[1], r[2], r[4][0]) for r in rel))
            for _, (_, rel), _, _ in analysed(sentence)['sax_out']]


class Sentences(unittest.TestCase):
    def test_every_sample_sentence(self):
        # ki_dat.esp's 17 sentences, each to the last part (the style)
        sents = [s.rstrip('%') for s in icotext.text('src/ki_dat.esp').replace('\r', '').split('\n')
                 if s.strip() and not s.startswith('%')]
        self.assertEqual(len(sents), 17)
        for s in sents:
            r = analysed(s)
            self.assertEqual([k for k in L.PARTS if k not in r], [], s)

    def test_attachments(self):
        # the last structure is the one shown first (kkr_data_make.esp)
        self.assertEqual(arcs('彼が食べたようなケーキを食べた。')[-1],
                         ((1, 2, 'obj_rel'), (2, 3, 'rel_obj'), (3, 4, 'obj_rel')))
        self.assertEqual(arcs('彼は本とか鉛筆を買った。')[-1],
                         ((1, 4, 'obj_rel'), (2, 3, 'obj_obj'), (3, 4, 'obj_rel')))
        # ので (rank b) joins the verbs; no arc crosses or, by the ranks,
        # reaches 彼が over the first verb
        self.assertEqual(arcs('私がパンを食べたので彼がケーキを食べた。'),
                         [((1, 3, 'obj_rel'), (2, 3, 'obj_rel'), (3, 6, 'rel_rel'),
                           (4, 6, 'obj_rel'), (5, 6, 'obj_rel'))])

    def test_topic_may_depend_twice(self):
        # D5 (PRINTED): は may modify both verbs
        got = arcs('彼はパンを食べたので会社を休んだ。')
        self.assertIn(True, [(1, 3, 'obj_rel') in a and (1, 5, 'obj_rel') in a for a in got])

    def test_loose_case(self):
        # 乗物 (source.lax) is no 乗り物 (the frame) in nc_is_a: no strict
        # structure, so the loose one
        (syn, rel), = [x[1] for x in analysed('彼がバスを降りそこなった。')['sax_out']]
        self.assertEqual([r[1:3] for r in rel], [(1, 3), (2, 3)])

    def test_sentence_after_sentence(self):
        # the held class slot sax_sem_type!rank, left on by a rpp, does not
        # change the next sentence (laxinf.esp sems/3)
        first = L.analyse(L.machine(), '彼が食べたようなケーキを食べた。')
        m = _M.setdefault('machine', L.machine())
        L.analyse(m, '私がパンを食べたので彼がケーキを食べた。')
        self.assertEqual(plain(L.analyse(m, '彼が食べたようなケーキを食べた。')['kakari']), plain(first['kakari']))

    def test_unfilled_cases_named(self):
        # node_make.esp's X1, X2: enter_atom/3 of a list with an open end
        names = [n[1] for n in analysed('犬を拾ったので私が小屋を作った。')['nodes'] if n[0] >= 100]
        self.assertEqual(names, ['X1', 'X2'])


if __name__ == '__main__':
    unittest.main()
