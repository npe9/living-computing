#!/usr/bin/env python3
"""QUIXOTE Ver.III (IFS No.11; psi/quixote.py): the live run's client dialogue
(psi/app_tapes/quixote_client.json) against the answers the archives print,
and its SIMPOS packets (psi/app_tapes/quixote.json) replayed.  About 15 s; no
checkpoint needed.

    python3 psi/test_quixote.py

Injections: tools/injections/quixote.json, run by tools/inject_run.py."""
import json
import os
import re
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path[:0] = [HERE, os.path.join(HERE, '..', 'ref', 'pimm'), os.path.join(HERE, '..', 'asm')]
import fep_socket  # noqa: E402
import kl0 as K  # noqa: E402
import quixote  # noqa: E402
import quixote_client as C  # noqa: E402
import quixote_simpos  # noqa: E402
import simpos_files  # noqa: E402

TAPES = os.path.join(HERE, 'app_tapes')
with open(os.path.join(TAPES, 'quixote_client.json')) as f:
    CLIENT = json.load(f)
LOG = dict(CLIENT['log'])


def words(lines):
    return ' '.join(' '.join(lines).split())


def answers(label):
    """the answers' lines as Qmacs shows them, in one string: the printed
    ones break their lines elsewhere"""
    return words(C.show_answer(C.parse(LOG[label])))


def result(label):
    got = LOG[label]
    head, _, rest = got.partition('(')
    return rest[:-1]


class Dialogue(unittest.TestCase):
    def test_socket_service(self):
        self.assertEqual(fep_socket.self_test(), 0)

    def test_client(self):
        """the client answers the server's recorded lines with the recorded ones"""
        client = C.Client('icot', quixote.APP.commands())
        client.opened()
        for who, line in CLIENT['wire']:
            if who == 'S':
                client.received((line + '\n').encode('euc_jp'))
        self.assertEqual([list(x) for x in client.wire], CLIENT['wire'])
        self.assertEqual([list(x) for x in client.log], CLIENT['log'])
        self.assertEqual((client.state, client.todo), ('end', []))

    def printed(self, name):
        text, _ = quixote.sample(quixote.APP.members(), name)
        return [words(q) for q in C.printed(text)]

    def test_cider(self):
        """sample/cider.qxt's comments print its three answers"""
        want = self.printed('cider')
        self.assertEqual(len(want), 3)
        self.assertEqual([answers('cider %d' % i) for i in (1, 2, 3)], want)

    def test_demo(self):
        """IFS No.79's cider_demo.qxt prints its two"""
        self.assertEqual([answers('demo 1'), answers('demo 2')], [words(q) for q in quixote.demo()[1]])

    def test_sumo(self):
        """sample/sumo.qxt: the second query's answer is the printed one; the
        first gives the printed one and another, X unbound (DIFFERS: the
        sample says `1 answer exists`; readme/quixote.md)"""
        want = self.printed('sumo')
        self.assertEqual(answers('sumo 2'), want[1])
        self.assertEqual(answers('sumo 1'), want[0] + ' ** Answer 2 ** X == Unbound')

    def test_store(self):
        """the persistence manager's commands on SIMPOS files"""
        self.assertEqual([result(x) for x in ('set switch', 'store', 'store again', 'pwd', 'ls')],
                         ['normal', 'normal,{1,[1]}', 'normal,{2,[1]}', 'normal,"/"', 'normal,["cider.db"],["cider"]'])
        self.assertEqual([result(x) for x in ('ls -l', 'ls -l after')], [
            'normal,["cider.db"],[{"cider",[{1,[[1],[2]]},{2,[[1],[2]]}]}]',
            'normal,["cider.db"],[{"cider",[{2,[[1],[2]]}]}]'])
        self.assertEqual([result(x) for x in ('purge', 'mkdir', 'cd', 'pwd there', 'rm all', 'ls at end')],
                         ['normal'] * 3 + ['normal,"/fruit"', 'normal', 'normal,["fruit"],[]'])
        self.assertEqual(answers('stored 1'), answers('cider 1'))
        # the text kept is the text sent
        _status, version, lines, where = C.parse(LOG['text'])[1:]
        _text, program = quixote.sample(quixote.APP.members(), 'cider')
        self.assertEqual((version, list(lines), where), (2, program, '/'))


class Simpos(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.removed = []
        key = (quixote_simpos.DIRECTORY, 'class', 'remove', 4)
        plain = quixote_simpos.MODELS[key]

        def seen(m):
            path = K.deref(m.x[1]).text
            d = m.fs_lookup(m.get_slot(K.ClassRef(quixote_simpos.DIRECTORY), 'root'), path, 0)
            names = {K.deref(e.args[0]).text for e in quixote_simpos.items(m.get_slot(d, 'entries'))}
            cls.removed.append((path, sorted(names)))
            return plain(m)
        quixote_simpos.MODELS[key] = seen
        try:
            cls.res, cls.psi, cls.left, cls.tape = quixote.APP.replay(os.path.join(TAPES, 'quixote.json'))
        finally:
            quixote_simpos.MODELS[key] = plain

    def test_compiled_whole(self):
        """but for the bridge to KAPPA, a database of its own not reached with
        the switch at `simpos`"""
        ts, rep = quixote.APP.compile_esp()
        self.assertEqual((len(ts), rep['dropped'], rep['failed']), (5, [], {}))
        self.assertEqual({c for c, *_ in rep['refused']}, {'quixoteV3##qf_PM_kappaIF'})

    def test_session(self):
        """every packet as recorded; `shutdown` ends the server (its README 4)"""
        self.assertEqual((self.left, self.res['ended']), ([], None))
        self.assertTrue(self.psi.pimos_window().rstrip().endswith('Finished server'))

    def test_local_not_an_operator(self):
        """getOutputFile/2 takes `local` out of its file's pool: putt/2 then
        writes it as an atom, and another file's as before"""
        seen = []

        class M:
            x = [0, 'file']
            quixote_pools = [('file', 'pool')]

            def get_slot(self, _pool, _name):
                return K.Cons(K.Atom('local'), K.NIL)
        m = M()
        model = quixote_simpos.putt2(lambda m: seen.append({'local', 'public'} & set(simpos_files.write_ops())))
        model(m)
        m.x = [0, 'other']
        model(m)
        self.assertEqual(seen, [{'public'}, {'local', 'public'}])

    def test_files(self):
        """what the database's directory held when rm_all took it away: purge
        had kept version 2's files alone, under their names"""
        self.assertEqual(self.removed, [('>sys>quixote_database>cider.db', [
            '2.ctrl', '2.qxt', '2_1.obj', '2_1.src', '2_2.obj', '2_2.src'])])


if __name__ == '__main__':
    unittest.main()
