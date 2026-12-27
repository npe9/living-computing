#!/usr/bin/env python3
"""The engine's reading and compiling of ESP against psi/espc.py (OURS;
README.md "The loader and the compiler").

    python3 ref/psinative/espc_check.py [-j N] [standins | held:PROGRAM | ARCHIVE ...]

PROGRAM: one of espc.PROGRAMS, whose compiled form is held (paragraph,
kappa2, utter), with its include files.  ARCHIVE: a path under
docs/nonlocal/ifs.  Default: the stand-ins, the three and every archive there
with ESP in it.  Of each file the class definitions read
(every term, its lines and its brackets), of the file and of the whole
archive the templates compiled (every cell, constant, slot, symbol) and the
refusals, word for word.  Prints a line an archive, with how many units
espc.py itself was left to compile; exit 0 when nothing differs."""
import concurrent.futures
import glob
import os
import subprocess
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.abspath(os.path.join(HERE, '..', '..'))
IFS = os.path.join(PIM, 'docs', 'nonlocal', 'ifs')


def one(name):
    sys.path[:0] = [os.path.join(PIM, 'psi'), HERE, os.path.join(PIM, 'tools')]
    import espc as E
    import held
    import librarian as LB
    import loading
    import lockstep
    import psinative
    N = psinative.load()
    N.load_init(LB)
    own = loading.install_espc(N, LB, E)
    engine = {n: getattr(E, n) for n in own}
    left = False

    def side(fs):
        """espc.py's functions call one another by their names in E: all of
        FS, or the reference would run on the engine"""
        for n, f in fs.items():
            setattr(E, n, f)

    def flat(x):
        """definitions as text, a term nested thousands deep too: every
        list, bracketed comma (esplex.Paren), tuple and dictionary"""
        out, todo = [], [x]
        while todo:
            x = todo.pop()
            if isinstance(x, dict):
                todo.append(End)
                for k, v in reversed(x.items()):
                    todo += [v, k]
                out.append('{')
            elif isinstance(x, (list, tuple)):
                todo.append(End)
                todo += reversed(x)
                out.append(type(x).__name__ + '(')
            else:
                out.append(')' if x is End else repr(x))
        return ' '.join(out)
    End = object()
    if name == 'standins':
        texts = []
        for f in sorted(glob.glob(os.path.join(PIM, 'psi', 'standin', '*.esp'))):
            with open(f, 'rb') as fh:
                texts.append((f, E.esplex.decode(fh.read())[0]))
        texts.append(('LOWERED', E.LOWERED_TEXT))
        # what no stand-in holds; it is a unit of its own too
        with open(os.path.join(HERE, 'tests', 'rare.esp')) as fh:
            texts.append(('rare.esp', fh.read()))
    elif name.startswith('held:'):
        texts = []                      # read by plaintext.parse_program: one unit
    else:
        import esp_census
        texts = esp_census.esp_files(esp_census.read_archive(name)[0])
    count = [0, 0, 0]

    def ran(f, *a):
        """F's result as text; the counters of the names it makes after it"""
        E.MacroBank.serial[0] = E.ANON[0] = 0
        try:
            r = f(*a)
            if isinstance(r, tuple) and len(r) == 2 and isinstance(r[1], dict):
                r = r[0], {k: (v.construct, v.detail) for k, v in r[1].items()}
                count[1] += len(r[0])
                count[2] += sum(len(p.cells) for t in r[0] for p in t.preds() if p is not None)
            out = flat(r) if f in (own['parse_text'], engine['parse_text']) else lockstep.plain(r)
        except Exception as e:
            out = '%s: %s' % (type(e).__name__, e)
        return out, E.MacroBank.serial[0], E.ANON[0]
    bad = []

    def same(what, f, *a, b=None):
        """F(*A) on both; B: the engine's arguments, where F writes in them"""
        count[1:], keep = count[1:], count[1:]
        side(own)
        x = ran(own[f], *a)
        side(engine)
        count[1:] = keep
        y = ran(engine[f], *(b or a))
        if x != y:
            i = next((i for i in range(min(len(x[0]), len(y[0]))) if x[0][i] != y[0][i]), 0)
            bad.append('%s %s: %r | %r' % (f, what, x[0][max(0, i - 150):i + 80], y[0][max(0, i - 150):i + 80])
                       if x[0] != y[0] else '%s %s: counters %s %s' % (f, what, x[1:], y[1:]))
    for path, text in texts:
        same(path, 'parse_text', text, path)
        same(path, 'compile_text', text, 'simpos', None, path)
        count[0] += 1
    n, left = count[1:], False

    def fresh():
        """the unit's definitions, new ones"""
        if name.startswith('held:'):
            return E.parse_program(name[5:], held.src_files(name[5:]))
        return [d for path, text in texts for d in E.parse_text(text, path)[0]]
    d1, d2 = fresh(), fresh()
    if d1:
        left = N.esp_compile(d1, 'p', None, E.WITNESSED, 0, 0, E.LOWERED_TEXT, E.esplex.BASE_OPS) is None
        known = {'window': 'other##window'}
        same('the whole', 'compile_classes', d1, 'p', known, b=(d2, 'p', known))
        if flat(d1) != flat(d2):
            bad.append('compile_classes leaves other definitions behind')
    if not texts:
        n = count[1:]
    print('%-44s %4d files %5d classes %7d cells%s  %s' % (
        name, count[0], n[0], n[1], '  whole left to espc.py' if left else '', 'SAME' if not bad else 'DIFFERENT'))
    for b in bad[:6]:
        print('    ' + b[:700])
    return 1 if bad else 0


def main(argv):
    jobs = os.cpu_count()
    if argv[:1] == ['-j']:
        jobs, argv = int(argv[1]), argv[2:]
    names = argv or ['standins', 'held:paragraph', 'held:kappa2', 'held:utter'] + sorted(
        (os.path.relpath(p, IFS) for p in glob.glob(os.path.join(IFS, '**', '*.t*'), recursive=True)
         if p.lower().endswith(('.tar.z', '.tgz', '.tar'))), key=lambda p: -os.path.getsize(os.path.join(IFS, p)))
    bad = files = 0
    with concurrent.futures.ThreadPoolExecutor(jobs) as ex:
        for p in ex.map(lambda n: subprocess.run([sys.executable, os.path.abspath(__file__), '--one', n],
                                                 capture_output=True, text=True), names):
            if '    0 files     0 classes' not in p.stdout or p.returncode:
                sys.stdout.write(p.stdout or '')
                files += 1
            if p.returncode:
                bad += 1
                sys.stdout.write(p.stderr[-1500:])
            sys.stdout.flush()
    print('%d of %d DIFFERENT' % (bad, files) if bad else 'all %d the same' % files)
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(one(sys.argv[2]) if sys.argv[1:2] == ['--one'] else main(sys.argv[1:]))
