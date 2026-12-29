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
  - Fig. 4.1 (doc/ipsj-nl-paper, its caption) is the same sentence's;
  - TM-756, the LTB 1.1 manual (1989; docs/simpos/ltb_lax_sax.md), READ on
    the page images: the digits "123" and the left set's order (PDF
    pp. 256-257, RUNS-MATCHES PRINTED, on a dictionary of those entries
    alone), `same`'s three cases (PDF p. 255, PRINTED), and SAX's result
    vector (PDF p. 341, its shape).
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

    def test_entry_order(self):
        # dict.esp gets/4 (HELD): the entries beginning a text, shorter
        # surfaces first
        import kl0 as K
        import espc
        analysed(S1)
        m, d, c = _M['machine'], K.Var(), K.ClassRef('laxsys##imf_dictionary')
        for _ in m.solve_send(c, 'open', [d, K.Str('source'), c]):
            break
        d, v, codes = K.deref(d), K.Var(), K.NIL
        for ch in reversed('ために食べた'):
            codes = K.Cons(espc.jis_code(ch), codes)
        for _ in m.solve_send(d, 'gets', [codes, K.Var(), v, d]):
            surs = [e[0][0] for e in plain(v)]
            break
        self.assertEqual([len(s) for s in surs], sorted(len(s) for s in surs))
        self.assertTrue(all('ために食べた'.startswith(s) for s in surs))
        self.assertGreater(len(set(map(len, surs))), 1)

    def test_unregistered_word(self):
        # characters the dictionary lacks: LAX's own 未登録語, the run of
        # them one word (lex_inter.esp conn02/8, its append_atom/3 with the
        # ADAPT join/3), and the analysis goes on after it.  select/3 finds
        # no path through it, so ICOTEXT takes no such sentence
        r = analysed('鼬貂鯰を食べた。')
        self.assertEqual(r['lexr'][1][0][0], [('鼬貂鯰', '鼬貂鯰', '未登録語', 'end', '未接続')])
        self.assertEqual(r['lexr'][5][0][0][0][:2], ('食べ', '食べ'))
        self.assertNotIn('sel', r)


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

    def test_fgcs88_9b2(self):
        # FGCS'88 demonstration 9B, folio 9B-2 (88jDEMO09b.pdf, PRINTED): one
        # sentence's LAX result, 13 morphemes [word/category].  ICOTEXT's
        # dictionary (IFS 46) lacks 会合: 未登録語 there and no phrase list
        # (bun).  With 会議 in its place, LAX cuts the sentence as printed.
        # COMPARED only: our SAX stand-in then finds no parse of it, where
        # the page prints a tree (FINDING, psi/readme/icotext.md)
        printed = [('会議', '名詞'), ('、', '読点'), ('会合', '名詞'), ('の', '助詞'), ('直前', '名詞'), ('、', '読点'),
                   ('直後', '名詞'), ('の', '助詞'), ('面会', '名詞'), ('は', '助詞'), ('避け', '用言語幹'),
                   ('る', '用言語尾'), ('。', '句点')]
        # IFS 46's names for the page's categories (INFERENCE from this one
        # sentence; 記号 says 読点 or 句点 after it)
        names = {'名詞': ('名詞', 'サ変名'), '助詞': ('rnn', '副助'), '用言語幹': ('動詞語幹',), '用言語尾': ('活用語尾',),
                 '読点': ('読点',), '句点': ('句点',)}
        r = analysed(''.join(w for w, _ in printed))
        self.assertNotIn('bun', r)
        self.assertIn(('会合', '会合', '未登録語', 'end', '未接続'), r['lexr'][4][0][0])
        r = analysed(''.join(w for w, _ in printed).replace('会合', '会議'))
        got = [x for phrase in r['bun'] for x in phrase]
        self.assertEqual([x[0] for x in got], [w.replace('会合', '会議') for w, _ in printed])
        for x, (w, c) in zip(got, printed):
            self.assertIn(x[2] if x[1] == '記号' else x[1], names[c], w)
        self.assertNotIn('sax_out', r)


TOY = """
use_package(ict4).
class toy_grammar has
:topic(_, _) :- fail;
:depend(_, _, {N1}, {N2}, Near, _, {N2}, {R, N1, N2, modif, []}) :- rank(Near, R);
local
rank(adj_ph, %s) :- !;
rank(ph, a);
end.
"""


class Starter(unittest.TestCase):
    def structures(self, near, n):
        # sax_starter with a grammar that lets every phrase depend on every
        # later one: an adjacent arc of rank NEAR, the others a
        import kl0 as K
        m = L.machine()
        for x in L.compile_text(TOY % near, 'TOY'):
            m.lib.add(x)
        c, g, v, ps = K.ClassRef('sax##sax_starter'), K.ClassRef('ict4##toy_grammar'), K.Var(), K.NIL
        for i in range(n, 0, -1):
            ps = K.Cons(K.Vec([i]), ps)
        for _ in m.solve_send(c, 'parse', [g, ps, v, c]):
            return [tuple(r[1:3] for r in x[1][1]) for x in plain(v)]

    def test_no_arcs_cross(self):
        # D2: of the 6 ways for 4 phrases, all but (1,3) with (2,4)
        got = self.structures('a', 4)
        self.assertEqual(len(got), 5)
        self.assertNotIn(((1, 3), (2, 4), (3, 4)), got)

    def test_ranks_ordered(self):
        # D4: an arc of rank a may not go round one of rank d
        self.assertEqual(self.structures('d', 3), [((1, 2), (2, 3))])
        self.assertEqual(len(self.structures('a', 3)), 2)


# TM-756 (LTB 1.1 manual, 1989), LAX part PDF pp. 256-257 (LAX pp. 110-111),
# READ on the page image: the digits.  Written the usual way, "123" gives
# 1・2・3 and also 1/2・3, 1・2/3, 1/2/3 ('・' joined, '/' a phrase break),
# 2^(N-1) readings; with the left set [合成([数字]), end([文節])], tried from
# its first matrix, only 1・2・3.  The printed entries lack the `&&` between
# the two sets (as the general form on p. 110 has it); it is put back.
DIGITS_PLAIN = """begin(spec).
begin(数字).
%s
end(数字).
end(spec).
"""
DIGITS_1 = DIGITS_PLAIN % '\n'.join(
    "'%s' :: end([文節]) && [合成([数字]), end([文節])] $$ [[]].\n"
    "'%s' :: 合成([数字]) && [合成([数字]), end([文節])] $$ [[]]." % (d, d) for d in '123')
DIGITS_2 = DIGITS_PLAIN % '\n'.join(
    "'%s' :: [合成([数字]), end([文節])] && [合成([数字]), end([文節])] $$ [[]]." % d for d in '123')


def lax_only(dictionary, sentence):
    """SENTENCE through the held lex_interpreter on DICTIONARY (source.lax
    text) alone: its readings, each a list of words (surfaces joined)"""
    import kl0 as K
    import espc
    import simpos_live as SL
    m = SL.Session(SL.Screen(None)).m
    m.reset()
    ts = [t for f in L.HELD for t in L.compile_text(L.held_text(f), f)]
    with open(os.path.join(L.STANDIN, 'imf_dictionary.esp'), encoding='utf-8') as fh:
        ts += L.compile_text(fh.read(), 'imf_dictionary.esp')
    for x in L.translate(dictionary):
        ts += L.compile_text(x, 'dictionary')
    for t in ts:
        m.lib.add(t)
    c, d, li, r = K.ClassRef('laxsys##imf_dictionary'), K.Var(), K.ClassRef('laxsys##lex_interpreter'), K.Var()
    for _ in m.solve_send(c, 'open', [d, K.Str('source'), c]):
        break
    for _ in m.solve_send(li, 'lexs', [K.Str(espc.jis_text(sentence)), r, K.deref(d), li]):
        break
    lattice = plain(r)[1:]          # a vector: a count, then each place's words

    def from_(i):
        if i is None:
            return [[]]
        return [[''.join(w[0] for w in word)] + rest
                for word, _, nxt, _ in lattice[i - 1] for rest in from_(nxt)]
    return from_(1)


class Manual(unittest.TestCase):
    def test_digits_left_set_order(self):
        # RUNS-MATCHES (PRINTED): TM-756 PDF pp. 256-257
        self.assertEqual(sorted(lax_only(DIGITS_1, '123')),
                         [['1', '2', '3'], ['1', '23'], ['12', '3'], ['123']])
        self.assertEqual(lax_only(DIGITS_2, '123'), [['123']])

    def test_same_three_cases(self):
        # RUNS-MATCHES (PRINTED): TM-756 PDF p. 255 (LAX p. 109), `same`:
        # all of the entry before; its meaning rule; its connections
        es = L.items("""begin(spec).
begin(c).
a :: l([x]) && [r([y])] $$ [[in(I)],p(I)].
b :: same.
c :: l([z]) && [r([w])] $$ same.
d :: same $$ [[out(O)],q(O)].
end(c).
end(spec).
""")
        self.assertEqual([e[3:] for e in es], [
            ('l([x])', '[r([y])]', '[[in(I)],p(I)]'),
            ('l([x])', '[r([y])]', '[[in(I)],p(I)]'),
            ('l([z])', '[r([w])]', '[[in(I)],p(I)]'),
            ('l([z])', '[r([w])]', '[[out(O)],q(O)]')])

    def test_parse_out_vector(self):
        # RECONSTRUCTED-FROM-MANUAL: TM-756 PDF p. 341 (SAX p. 51): each
        # parse {tree, top node's arguments, delayed conditions, [score]},
        # the tree and the delayed conditions lists.  The tree is the
        # dependencies (OURS): 私が and パンを under 食べた。
        (tree, args, delayed, score), = analysed(S1)['sax_out']
        self.assertEqual(tree, ['sentence', [[3, [[1, []], [2, []]]]]])
        self.assertEqual(len(args), 2)
        self.assertEqual((delayed, score), ([], [0]))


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

    def test_strict_and_loose(self):
        # rdg_v26_4 case/7: バスを (乗物) to 降り: refused strict, let by
        # loose with no case filled; 彼が (人) fits either way
        import kl0 as K
        analysed(S1)
        m, g = _M['machine'], K.ClassRef('saxobj##rdg_v26_4')
        r = L.analyse(m, '彼がバスを降りそこなった。')
        he, bus, verb = icotext._items(r['sax_in'])

        def depends(mode, phrase):
            for _ in m.solve_send(g, 'depend', [K.Atom(mode), phrase, verb, K.Atom('ph'), K.Atom('end'),
                                                K.Var(), K.Var(), g]):
                return True
            return False
        self.assertEqual([depends(x, y) for x in ('strict', 'loose') for y in (he, bus)],
                         [True, False, True, True])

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
