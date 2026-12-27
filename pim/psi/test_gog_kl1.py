"""GOG, the Go playing game system (parallel version; IFS No.53,
exper-apps/pimos/gog-kl1.tar.Z, ICOT 1992-93), its KL1 half on PIMOS and
its ESP half on the PSI: psi/gog_kl1.py, psi/readme/gog_kl1.md.

The live runs' tapes (psi/gog_kl1_tapes, 4 PEs) replayed: every packet the
PSI sends must be the live run's.  `game` is OPERATION.e's session, every
step, with GOG playing white; `score` its 6.3, both players passing.  Only
ASCII fragments, counts and the two machines' packets are pinned (the
archive's text is not in the repository).

    GOG_KL1_LIVE=1 python3 psi/test_gog_kl1.py Live
        with slim.pkl and ref/native built: INSTALL.e's make.com, then the
        game live (about 2 min)

INJECTIONS
"""
import json
import os
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))

import gog_kl1 as G  # noqa: E402

TAPES = os.path.join(HERE, 'gog_kl1_tapes')
WAITS = 'would suspend: no process is ready: <simpos##process> is suspended'
_RUN = {}


def replayed(route):
    """(stop, report, stderr's end) of TAPES/ROUTE.json, once, in a child"""
    if route not in _RUN:
        p = subprocess.run([sys.executable, '-I', os.path.join(HERE, 'gog_kl1.py'), 'replay',
                            os.path.join(TAPES, route + '.json')], capture_output=True, text=True, timeout=300)
        stop, rep = None, {}
        for line in p.stdout.splitlines():
            if line.startswith('stop: '):
                stop = line[6:]
            elif line.startswith('report: '):
                rep = json.loads(line[8:])
        _RUN[route] = stop, rep, p.stderr[-600:]
    return _RUN[route]


def tape(route):
    with open(os.path.join(TAPES, route + '.json')) as f:
        return json.load(f)


def packets(route, way):
    """the terms carried one WAY ('from_psi' or 'to_psi'), decoded"""
    out = [G.message(bytes.fromhex(h)) for e in tape(route)['exchanges'] for h in e[way]]
    return [t for t in out if t is not None]


def compiled(text, cut):
    import espc
    import kl0 as K
    ts, failed = espc.compile_text(text, 'user')
    assert not failed, failed
    m = K.Machine(espc.library(ts))
    m.cut_to_send = cut
    return m


def machine():
    """a machine with the stand-ins and a file system (gog_kl1's own)"""
    return G.PsiSide([]).m


class Files(unittest.TestCase):
    def test_compile(self):
        # allcmp.com's 207 files (HELD): 228 classes, every item read, 7
        # refused, all in the sound editor (keypad / `bytes#`, no value
        # table held).  The plan's 1,105 refused was of 2026-11-26's espc
        ts, rep = G.compile_package()
        self.assertEqual((len(G.sources()), len(ts), rep['dropped'], rep['failed']), (207, 228, [], {}))
        # the sound editor's seven compile too since seqanal's and sme's
        # `double_bytes#{..}` (the integration, 2026-12-27)
        self.assertEqual(rep['refused'], [])

    def test_fonts(self):
        # f822/1's output is the font gog-esp.tar.Z holds (HELD), byte for byte
        for n in G.gog_esp.FONT_FILES:
            self.assertEqual(G.f822(G.archive()[n]), G.gog_esp.archive()[n], n)

    def test_joseki_text(self):
        for n in G.gog_esp.DATA_FILES[1:]:
            self.assertEqual(G.joseki_text(G.archive()[n]), G.gog_esp.archive()[n], n)
        t = G.joseki_text(G.archive()['joseki.dat']).decode()
        self.assertEqual((t[:20], t.count('['), t.count(']')), ('[[[16,4,b,230,0],[[1', t.count(']'), t.count('[')))


class Game(unittest.TestCase):
    def test_replay(self):
        stop, rep, err = replayed('game')
        self.assertEqual(stop, WAITS, err)
        self.assertEqual(rep['left'], 0)
        self.assertEqual([n for _x, n in rep['given']],
                         ['demo', 'setup', 'white_gog', 'do_it', 'start', 'm1', 'm2', 'etc', 'undo', 'm3',
                          'm3+', 'm4', 'end', 'yes', 'select', 'exit', 'menu_end'])

    def test_screens(self):
        _stop, rep, err = replayed('game')
        self.assertEqual(rep.get('dots'), GAME_DOTS, err)
        # [exit] leaves the GOG menu alone on the screen, as at the start,
        # and the menu's last item takes it off (OPERATION.e 7, 8)
        self.assertEqual(rep['dots']['exit'], rep['dots']['link'])
        self.assertLess(rep['dots']['menu_end'], rep['dots']['exit'])

    def test_messages(self):
        # the four PEs; the board made, each move sent, GOG's own moves
        # (all from its joseki book), the undo, the end
        to_psi, from_psi = packets('game', 'to_psi'), packets('game', 'from_psi')
        self.assertEqual(to_psi[0], 4)
        self.assertEqual([m[1:3] for m in to_psi if isinstance(m, tuple) and m[0] == 'move'],
                         [(16, 17), (4, 4), (4, 17), (4, 4)])
        self.assertEqual([from_psi[0], from_psi[1], from_psi[-1]], ['create', ('create_ten', 19), 'end'])
        # GOG's stone goes back to PIMOS at the point it named (a line of
        # 20, OBSERVED: (16,17) is 319)
        sent = [m for m in from_psi if isinstance(m, tuple) and m[0] == 'move']
        self.assertEqual(sent[1], ('move', 319, 'white', -20))
        i = from_psi.index('initiate_ten')      # undo: the board again, less two moves
        self.assertEqual(from_psi[i + 1:i + 3], sent[:2])

    def test_pimos_ends(self):
        # GOG's end closes the string I/O device and `take` is over
        t = tape('game')
        self.assertIn('End of take', t['result']['window'])

    def test_information(self):
        _stop, rep, err = replayed('game')
        lines = rep.get('info', '').split('\n')
        self.assertEqual(lines[0], '1st move black revising', err)
        self.assertIn('    joseki: 23.000', lines)          # \6.6.4f
        self.assertIn('kouhoshuza:  Q3', lines)          # \.10>s; (16,17) is Q3
        self.assertFalse([x for x in lines if '\\' in x], 'a putf directive left as text')
        # \3.3<d of Msec+1000: three digits, the milliseconds
        self.assertTrue(any(x.startswith('10 : 0fun0byou') and len(x) == len('10 : 0fun0byou188') for x in lines))

    def test_score(self):
        # OPERATION.e 6.3 (RUNS-MATCHES its sentence): both pass, "GOG
        # displays which player has won"
        stop, rep, err = replayed('score')
        self.assertEqual((stop, rep['left']), (WAITS, 0), err)
        self.assertIn('territory   180.5   180.5\n', rep['info'])
        self.assertIn('white 5.5 ahead', rep['info'])


class Language(unittest.TestCase):
    CLASSES = """class ex1 has
:p(C, 1);
end.
class ex2 has
nature ex1;
:p(C, 2) :- !;
end.
class ex3 has
:q(C, 1);
:q(C, 2);
:q(C, 3);
end.
class ex4 has
nature ex3;
after :q(C, X) :- !;
end.
class ex5 has
nature ex1;
:p(C, 2);
end."""

    def answers(self, cut, cid, name):
        import kl0 as K
        m = compiled(self.CLASSES, cut)
        return [r[0] for r in K.call_class_method(m, 'user##' + cid, name, [K.Var()])]

    def test_cut_to_send(self):
        # PRINTED, the ESP manual: a class that inherits a method of its
        # own name is as one with both classes' clauses (program-e.tex
        # 6186-6227), so its cut drops the inherited one; an after demon's
        # cut leaves one solution (Example 4, :6338-6356)
        self.assertEqual(self.answers(True, 'ex2', 'p'), [2])
        self.assertEqual(self.answers(True, 'ex4', 'q'), [1])
        self.assertEqual(self.answers(True, 'ex5', 'p'), [2, 1])        # no cut: both
        self.assertEqual(self.answers(True, 'ex3', 'q'), [1, 2, 3])

    def test_cut_default(self):
        # every other program's: unchanged (the owner's 2026-12-10 decision)
        self.assertEqual(self.answers(False, 'ex2', 'p'), [2, 1])
        # Example 4's `after` cut reaches the whole method for every program
        # (kl0 METHOD_CUT, owner decision 2026-12-26)
        self.assertEqual(self.answers(False, 'ex4', 'q'), [1])


class StandIns(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.m = machine()

    def send(self, recv, name, *args):
        self.m.reset()
        return sum(1 for _ in self.m.solve_send(recv, name, list(args) + [recv]))

    def test_port_receive(self):
        import kl0 as K
        m = self.m
        a, b, msg = [K.call_class_method(m, 'simpos##' + c, 'create', [K.Var()])[0][0]
                     for c in ('port', 'port', 'message')]
        self.send(a, 'connect', b)
        self.send(a, 'send', msg)
        v = K.Var()
        self.assertEqual(self.send(b, 'receive', v), 1)
        self.assertIs(K.deref(v), msg)

    def test_mouse_icon(self):
        import kl0 as K
        w = K.ClassRef('simpos##window_subsystem')
        add = lambda f, i: self.send(w, 'add_icon', K.Atom('mouse'), K.Str(f), i)  # noqa: E731
        self.assertEqual([add('yubi.icon', 19), add('yubi.icon', 19), add('other.icon', 19)], [1, 1, 0])

    def test_buffer_resign_and_kill(self):
        import kl0 as K
        m = self.m
        B = K.ClassRef('simpos##editor_text_buffer')
        own = K.call_class_method(m, B.cid, 'new_buffer', [K.Str('own'), K.Var()])[0][1]
        self.assertEqual(self.send(own, 'resign'), 1)
        self.assertEqual(self.send(B, 'create', K.Var(), K.Str('gog a'), 10), 1)
        self.assertEqual(self.send(B, 'get_buffer_instance', K.Str('gog a'), K.Var()), 1)
        self.assertEqual(self.send(B, 'kill', K.Str('gog a')), 1)
        self.assertEqual(self.send(B, 'get_buffer_instance', K.Str('gog a'), K.Var()), 0)
        self.assertEqual(self.send(B, 'kill', K.Str('gog a')), 1)

    def test_putf(self):
        import kl0 as K
        m = self.m

        def putf(fmt, *args):
            b = K.call_class_method(m, 'simpos##standard_io_buffer', 'create', [K.Var()])[0][0]
            t = K.NIL
            for a in reversed(args):
                t = K.Cons(a, t)
            self.assertEqual(self.send(b, 'putf', K.Str(fmt), t), 1)
            return m.get_slot(b, 'text').text
        self.assertEqual(putf('\\6.6.4f|', K.Flt.of(23.0)), '23.000|')
        self.assertEqual(putf('\\6.6.4f|', K.Flt.of(1.5)), '1.5000|')
        self.assertEqual(putf('\\4.4f|', K.Flt.of(0.5)), '0.50|')   # ' 0.5' until seqanal's reading (2026-12-27)
        self.assertEqual(putf('\\3.3<d|', 1188), '188|')
        self.assertEqual(putf('\\3.3d|', 1188), '118|')
        self.assertEqual(putf('\\.5>s|', K.Str('ab')), '   ab|')


@unittest.skipUnless(os.environ.get('GOG_KL1_LIVE'), 'GOG_KL1_LIVE=1: slim.pkl and ref/native')
class Live(unittest.TestCase):
    def run_cli(self, *args, **env):
        return subprocess.run([sys.executable, os.path.join(HERE, 'gog_kl1.py')] + list(args),
                              capture_output=True, text=True, timeout=600, env=dict(os.environ, **env))

    def test_0_no_gc_slit(self):
        # without the slit check's collection (the emulator's own
        # injection), make.com's unload:package runs out of heap
        p = self.run_cli('install', PE_NATIVE_INJECT='no_gc_slit')
        self.assertIn('heap full', p.stderr)

    def test_1_install(self):
        import shutil
        shutil.rmtree(os.path.join(G.WORK, 'home'), ignore_errors=True)
        p = self.run_cli('install')
        self.assertIn('48 modules loaded; True', p.stdout, p.stderr[-600:])

    def test_2_game(self):
        p = self.run_cli('live', '--route', 'game')
        self.assertIn('stop: ' + WAITS, p.stdout, p.stderr[-600:])
        self.assertIn('End of take', p.stdout)
        self.assertIn('moves: [[16, 17], [4, 4]', p.stdout)


# setup and white_gog: the sheet's own title drawn (examds's title option,
# 2026-12-27): +400
GAME_DOTS = {'link': 121493,
    'demo': 152669,
    'setup': 157069,
    'white_gog': 157045,
    'do_it': 152681,
    'start': 167548,
    'm1': 168426,
    'm2': 169175,
    'etc': 172830,
    'undo': 171015,
    'm3': 168328,
    'm3+': 169244,
    'm4': 170013,
    'end': 171026,
    'yes': 155362,
    'select': 152669,
    'exit': 121493,
    'menu_end': 118174}

if __name__ == '__main__':
    unittest.main()
