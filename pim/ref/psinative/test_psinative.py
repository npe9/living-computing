#!/usr/bin/env python3
"""ref/psinative's own checks (OURS), about a minute, no checkpoint:

    python3 ref/psinative/test_psinative.py

The engine against kl0.py on programs made to reach every native
instruction arm that psi/test_kl0.py's do not count, in lockstep
(lockstep.py, the registers compared at every instruction), the planted
faults found, and the seams with kl0.py: what a session puts in place of
Machine.fail, Machine.dispatch and new_instance is called.

Injections (lockstep.py --inject, run by Lockstep.test_faults_found):
OBSERVED 2026-12-27, `var` DIFFERENT at instruction 5,000 (variables), `reg`
at 5,050 (registers), `slot` (choice points); in CHAL's session `dot` and
`word` at the next command drawn on that surface, `cell` at the 20th class
loaded, `method` at a class built."""
import concurrent.futures
import os
import re
import subprocess
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.abspath(os.path.join(HERE, '..', '..'))
PROGRAM = os.path.join(HERE, 'tests', 'program.py')


def lockstep(*args):
    p = subprocess.run([sys.executable, os.path.join(HERE, 'lockstep.py'), *args], cwd=PIM,
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    return p.returncode, p.stdout


class Lockstep(unittest.TestCase):
    def test_program(self):
        rc, out = lockstep('--every', '1', PROGRAM)
        self.assertEqual(rc, 0, out[-3000:])
        n = int(re.search(r'IDENTICAL, (\d+) instructions', out).group(1))
        self.assertGreater(n, 8000)

    def test_faults_found(self):
        names = ('dot', 'word', 'cell', 'method')
        with concurrent.futures.ThreadPoolExecutor(2) as ex:
            # the screen and the loading (lockstep.watch)
            ran = list(ex.map(lambda n: lockstep('--every', '1009', '--inject', n, 'psi/chal.py', 'run'), names))
        for name, (rc, out) in zip(names, ran):
            self.assertEqual(rc, 1, name)
            self.assertIn({'cell': 'a class loaded', 'method': 'a class built'}.get(name, 'a command drawn'), out)
        for name, field in (('var', 'variables'), ('reg', 'registers'), ('slot', 'choice points')):
            rc, out = lockstep('--every', '50', '--inject', name, PROGRAM)
            self.assertEqual(rc, 1, name)
            m = re.search(r'DIFFERENT at instruction (\d+)', out)
            self.assertTrue(m and 5000 <= int(m.group(1)) < 5200, (name, out[:400]))
            a, b = [dict(x.rsplit(' ', 1) for x in ln.strip().split(None, 1)[1].split(', '))
                    for ln in out.splitlines()[1:3]]
            self.assertNotEqual(a[field], b[field], (name, out[:400]))


class Screen(unittest.TestCase):
    """the engine's screen (src/raster.rs, src/draw.rs, draw.py) against
    psi/winfb.py's own Frame, command by command"""

    def frames(self):
        """winfb.py twice, the second on the engine"""
        import importlib.util
        sys.path[:0] = [HERE, os.path.join(PIM, 'psi')]
        import draw
        import psinative
        mods = []
        for i in range(2):
            spec = importlib.util.spec_from_file_location('winfb_%d' % i, os.path.join(PIM, 'psi', 'winfb.py'))
            mods.append(importlib.util.module_from_spec(spec))
            spec.loader.exec_module(mods[-1])
        draw.install(psinative.load(), mods[1])
        return mods

    def same(self, a, b, what, whole=True):
        self.assertEqual((a.dst, a.src), (b.dst, b.src), what)
        self.assertEqual(a.reads, b.reads, what)
        if a.rows != list(b.rows):
            y = next(y for y in range(1024) if a.rows[y] != b.rows[y])
            self.fail('row %d differs after %s' % (y, what))
        if whole:
            self.assertEqual(a.save, b.save, what)
            self.assertEqual(a.slots, b.slots, what)

    def test_the_streams(self):
        """every stream of the bench, and its random ones with other seeds,
        on the model's save memory and on the board's: the dots after every
        command, the save memory after every 25th"""
        ref, new = self.frames()
        n = drawn = 0
        jobs = [(name, None) for name in ref.STREAMS]
        jobs += [(name, s) for name in ('rand_h1_1', 'rand_r_1', 'rand_x2_1') for s in range(100, 104)]
        for k, (name, seed) in enumerate(jobs):
            size = (ref.SAVE_WORDS, ref.BOARD_SAVE_WORDS)[k % 2]
            a, b = ref.Frame(ref.test_11(), size), new.Frame(new.test_11(), size)
            for op, args in ref.parse_stream(ref.gen(name, seed)):
                sa, sb = a.command(op, args), b.command(op, args)
                self.assertEqual(sa, sb, (name, op, args))
                n += 1
                drawn += sa == 0
                self.same(a, b, (name, seed, ref.mnemonic(op, args)), n % 25 == 0)
            self.same(a, b, name)
            self.assertEqual((a.status, a.dumps, a.pbm(), a.count()), (b.status, b.dumps, b.pbm(), b.count()), name)
        self.assertGreater(drawn, 9000)
        self.assertEqual(ref.MISSING_DRAWS, new.MISSING_DRAWS)
        self.assertGreater(sum(ref.MISSING_DRAWS.values()), 100)

    def test_the_methods(self):
        """Frame.fill, .line, ... called by themselves, with bases past 16
        bits, and Frame.rows read and written as the list it was"""
        import random
        ref, new = self.frames()
        rnd = random.Random(20261227)
        a, b = ref.Frame(ref.test_11()), new.Frame(new.test_11())
        done = {}
        for i in range(4000):
            if i % 3 == 0:
                pitch = rnd.randrange(1, 9)
                a.dst = b.dst = rnd.choice([None, None, (rnd.randrange(1200000), pitch, 16 * pitch - rnd.randrange(16),
                                                         rnd.randrange(1, 60))])
            sw, sh = a.dims(a.dst)
            x, y = rnd.randrange(sw + 40), rnd.randrange(sh + 40)
            r = rnd.randrange(5)
            op = rnd.choice(['line', 'line', 'line', 'line', 'save_area', 'restore', 'fill', 'copy', 'glyph'])
            if op == 'line':
                n, k = rnd.choice([0, 1, 15, 16, 17, 40, 300]), rnd.randrange(4)
                x2, y2 = max(0, x + (0, n, -n, n)[k]), max(0, y + (n, 0, 0, 7)[k])
                if rnd.random() < .3 and not k:
                    y, y2 = y2, y
                args = (x, y, x2, y2, rnd.randrange(4), rnd.choice([0xffff, 0xf0f0, 0x8001, 0x1234, 0]), r)
            elif op == 'save_area':
                args = (rnd.randrange(9), x, y, rnd.randrange(200), rnd.randrange(60), rnd.randrange(1200000))
            elif op == 'restore':
                args = (rnd.randrange(9), r)
            elif op == 'fill':
                args = (x, y, rnd.randrange(200), rnd.randrange(60), r)
            elif op == 'glyph':
                args = (0, rnd.choice([0x2341, 0x2367, 0x2121]), x, y, r)
            else:
                args = (x, y, rnd.randrange(200), rnd.randrange(60), rnd.randrange(sw), rnd.randrange(sh), r)
            sa, sb = getattr(a, op)(*args), getattr(b, op)(*args)
            done[op, sa] = done.get((op, sa), 0) + 1
            self.assertEqual(sa, sb, (op, args))
            self.same(a, b, (op, args, a.dst), i % 50 == 0 or op == 'save_area')
        self.same(a, b, 'the end')
        self.assertGreater(done['line', ref.OK], 1300)
        self.assertGreater(done['restore', ref.OK], 200)
        for f in (a, b):
            f.rows[7] |= 0xff << 600
            f.rows[-1] = 5
            f.rows[3:5] = [1, 2]
        self.same(a, b, 'rows assigned')
        c = new.Frame()
        c.rows = b.rows[:1000] + [0] * 24
        self.assertNotEqual(c.rows, b.rows)
        c.rows = list(a.rows)
        self.assertEqual(c.rows, b.rows)
        self.assertEqual(a.rows, b.rows)

    def test_png(self):
        """windev.py's PNG of a frame, byte for byte"""
        sys.path.insert(0, os.path.join(PIM, 'psi'))
        import windev
        import types
        import draw
        import psinative
        ref, new = self.frames()
        a, b = (m.run_stream(m.gen('glyphs')) for m in (ref, new))
        wd = types.SimpleNamespace(install=None, png_bytes=windev.png_bytes, Device=windev.Device)
        draw.install_device(psinative.load(), new, wd)
        for h in (None, 944):
            self.assertEqual(windev.png_bytes(a, h), wd.png_bytes(b, h))


class Ported(unittest.TestCase):
    """the references are as they were when they were ported"""

    def test_ported(self):
        sys.path.insert(0, HERE)
        import loading
        import psinative
        N = psinative.load()
        stale = [n for n, h in loading.PORTED.items() if loading.pin(N, n) != h]
        self.assertEqual(stale, [], 'changed since src/ was ported from them, so they run themselves, slower: make '
                         'the same change in src/ (README.md "When a reference changes"), see espc_check.py and '
                         'lockstep_all.py pass, then put `loading.py pins` in loading.PORTED')
        # comments and blank lines are no change; a string's `#` is
        code = N.code_only
        self.assertEqual(code(b"a = '#'  # x\n\n# y\nb = 1\n"), code(b"a = '#'\nb = 1 # z\n"))
        self.assertNotEqual(code(b"a = '#1'\n"), code(b"a = '#2'\n"))
        self.assertNotEqual(code(b"s = \"\"\"'\n# 1\n\"\"\"\n"), code(b"s = \"\"\"'\n# 2\n\"\"\"\n"))


class Loading(unittest.TestCase):
    """the held packages, the method tables and the compiler against
    librarian.py's and espc.py's own"""

    def test_packages(self):
        sys.path[:0] = [HERE, os.path.join(PIM, 'psi')]
        import held
        import subprocess as sp
        import lockstep
        lib = {}
        for engine in ('', 'native'):
            # each class, its constants, its record and its tables, a line each
            p = subprocess.run([sys.executable, '-c', PACKAGES % dict(psi=os.path.join(PIM, 'psi'), here=HERE)],
                               env=dict(os.environ, PSI_ENGINE=engine), capture_output=True, text=True)
            self.assertEqual(p.returncode, 0, p.stderr[-2000:])
            lib[engine] = p.stdout.splitlines()
        self.assertGreater(len(lib['']), 550)
        self.assertEqual(lib[''], lib['native'])
        N = __import__('psinative').load()
        for a in sorted({v[0] for v in held.PTF.values()}):
            path = os.path.join(held.NONLOCAL, a)
            with open(path, 'rb') as f:
                self.assertEqual(N.uncompress(f.read()), sp.run(['gzip', '-dc', path], capture_output=True).stdout, a)
        self.assertIsNone(N.uncompress(b'\x1f\x9d\x90\xff\xff\xff'))
        self.assertTrue(lockstep.plain({'a': (1, [None])}))

    def test_text_and_fonts(self):
        """esplex.jis_decode on random bytes and the stand-ins, winfb.Font
        on the fonts of psi/fonts and test_11"""
        sys.path[:0] = [HERE, os.path.join(PIM, 'psi'), os.path.join(PIM, 'asm', 'simpos_census')]
        import glob
        import random
        import esplex
        import psinative
        import winfb
        N, rnd = psinative.load(), random.Random(20261227)
        some = [0x1b, 0x24, 0x28, 0x42, 0x40, 0x49, 0x4a, 0xfe, 0x0a, 0x21, 0x30, 0x7e, 0x7f]
        raw = [bytes(rnd.choice(some + [rnd.randrange(256)]) for _ in range(rnd.randrange(40))) for _ in range(5000)]
        for p in glob.glob(os.path.join(PIM, 'psi', 'standin', '*.esp')):
            with open(p, 'rb') as f:
                raw.append(f.read())
        for r in raw:
            self.assertEqual(N.jis_decode(r), esplex.jis_decode(r), r[:80])
        fonts = [winfb.font_bytes()]
        for p in glob.glob(os.path.join(PIM, 'psi', 'fonts', '*.font')):
            with open(p, 'rb') as f:
                fonts.append(f.read())
        self.assertGreater(len(fonts), 2)
        for d in fonts:
            f = winfb.Font(d)
            self.assertEqual(N.font(d), (f.words, f.n, f.strip_bits, f.height, f.wpr, f.base, f.records, f.rows))
        self.assertIsNone(N.font(fonts[0][:-2]))

    def test_standins(self):
        """every stand-in (espc_check.py does the held programs, 6 minutes)"""
        p = subprocess.run([sys.executable, os.path.join(HERE, 'espc_check.py'), 'standins'], capture_output=True,
                           text=True)
        self.assertEqual(p.returncode, 0, p.stdout + p.stderr[-2000:])
        n = re.search(r'(\d+) files +(\d+) classes +(\d+) cells  SAME', p.stdout)
        self.assertGreater(int(n.group(3)), 60000)
        self.assertNotIn('left to espc.py', p.stdout)


PACKAGES = '''
import sys
sys.path[:0] = [%(psi)r, %(here)r]
import kl0 as K, lockstep as L
lib = K.load_six()
for cid, t in lib.templates.items():
    print(cid, L.crc(t), L.crc(K.read_pool(t)), L.crc(K._record(t)))
for cid in lib.templates:
    print(cid, L.crc(L.tables(lib.build(cid))))
print(L.crc(lib.atoms), L.crc(lib.packages))
'''


class Recatalogued(unittest.TestCase):
    """docs/tutorial/session2.script: a class run, edited, catalogued again
    and run again; its new code is what runs, as on kl0.py.  OBSERVED
    before the library's templates were watched (state.rs es_lib,
    2026-12-27): U = 12, the old class's answer."""

    def test_both_engines(self):
        got = {}
        for engine in ('native', 'python'):
            p = subprocess.run([sys.executable, 'tools/tutorial_play.py', 'docs/tutorial/session2.script'], cwd=PIM,
                               env=dict(os.environ, PSI_ENGINE=engine), stdout=subprocess.PIPE, text=True)
            got[engine] = p.stdout.split('---- ')
        self.assertEqual(got['native'], got['python'])
        self.assertEqual(got['native'][-1].split('\n'), ['Variable Window', 'S = 12,', 'T = 2,', 'U = 14;', ''])


class Seams(unittest.TestCase):
    """what other files put in kl0's place is seen by the engine"""
    CODE = r'''
import sys
sys.path.insert(0, %(psi)r)
import kl0 as K, espc, psinative
T = """class t has
:make(C, O) :- :new(C, O);
:pick(C, X) :- one(X), X >= 2;
instance
attribute a := 1, b := "xy", c := nil;
local
one(1); one(2);
end."""
(t,), _f = espc.compile_text(T, 'user')
m, c = K.Machine(espc.library([t])), K.ClassRef('user##t')
def call(name, m=m):
    v = K.Var()
    n = sum(1 for _ in m.solve_send(c, name, [v, c]))
    return n, K.resolve(v)
assert call('make')[0] == 1
native, fell, _s, _m = psinative.stats(m)
# (the kernel's new, kl0.py's default since F6 seventeenth, is its own: the
# step that computes the values, and blt 1e)
assert native > 0 and [f[1] for f in fell] == ['blt 1e', 'step 30f'], fell
seen = []
orig = K.new_instance
K.new_instance = lambda lib, cid, mm=None: seen.append(cid) or orig(lib, cid, mm)
call('make')
K.new_instance = orig
assert seen == ['user##t'], seen
fails = []
m2 = K.Machine(m.lib)
plain = m2.fail
m2.fail = lambda: (fails.append(1), plain())
call('pick', m2)
assert len(fails) == 2, fails      # 1 >= 2 fails; then the end's
sends = []
d = K.Machine.dispatch
K.Machine.dispatch = lambda mm, r, n, a, *x: sends.append((n, a)) or d(mm, r, n, a, *x)
call('make', K.Machine(m.lib))
K.Machine.dispatch = d
assert sends == [('make', 2), ('new', 2)], sends
# a string constant is a new one at each load; an object's string slot too
a, b = call('make'), call('make')
# the screen's: windev's Device.run and winfb's Frame.command replaced
import windev, winfb
F, D = K.SIMPOS_MODELS['simpos##bitmap_display', 'class', 'fill', 6], windev.device(m)
def fill(x):
    m.reset()
    for i, a in enumerate([x, 5, 3, 2, K.Atom('set')]):
        m.x[i] = a
    m.cont, m.pc = ('halt',), None
    F(m)
fill(1)
assert D.log == [(0x10, [1, 5, 3, 2, 0, 0])] and D.frame.status == [0] and D.frame.count() == 6, D.log
drawn = []
D.tees.append(lambda op, a: drawn.append(('tee', op, a)))
fill(10)
run, com = windev.Device.run, winfb.Frame.command
windev.Device.run = lambda s, *a: drawn.append('run') or run(s, *a)
fill(20)
windev.Device.run = run
winfb.Frame.command = lambda s, *a: drawn.append('command') or com(s, *a)
fill(30)
winfb.Frame.command = com
assert drawn == [('tee', 0x10, [10, 5, 3, 2, 0, 0]), 'run', ('tee', 0x10, [20, 5, 3, 2, 0, 0]), 'command',
                 ('tee', 0x10, [30, 5, 3, 2, 0, 0])], drawn
assert D.frame.count() == 24 and len(D.log) == 4
try:
    fill(-1)
    assert False
except K.Refusal as e:
    assert 'not a dot coordinate' in str(e), e
# the compiler's: a switch of espc.py turned for an injection
cells = [p.cells for p in espc.compile_text(T, 'user')[0][0].preds()]
C = T.replace('one(1);', 'one(X) :- !, X = 5; one(1);')
a = [p.cells for p in espc.compile_text(C, 'user')[0][0].preds()]
espc.LOCAL_CUT = False
b = [p.cells for p in espc.compile_text(C, 'user')[0][0].preds()]
espc.LOCAL_CUT = True
assert a != b and cells == [p.cells for p in espc.compile_text(T, 'user')[0][0].preds()]
print('SEAMS OK')
'''

    def test_seams(self):
        p = subprocess.run([sys.executable, '-c', self.CODE % dict(psi=os.path.join(PIM, 'psi'))],
                           env=dict(os.environ, PSI_ENGINE='native'), capture_output=True, text=True)
        self.assertIn('SEAMS OK', p.stdout, p.stderr[-2000:])


if __name__ == '__main__':
    unittest.main()
