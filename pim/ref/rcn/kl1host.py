#!/usr/bin/env python3
"""Run a reconstructed KL1 program on a host (OURS).  Two hosts:

    pdss(files, goals)      PDSS V2.52.20 (ref/pdss, built by modern.sh when
                            ref/pdss/build-native is not there, ~12 s): its
                            own KL1 compiler, then the goals typed at its
                            command interpreter.  No checkpoint needed: what
                            the tests use.
    pimos(snap, files, goals)   PIMOS on ref/native, from an exported
                            snapshot of PROMPT.pkl (ref/native/README.md
                            "The snapshot"): the held compiler at the shell,
                            then the Listener, as ref/pimm/oracle_suite.py
                            does (compile, !package work, ..., listener).

A file is (name, text).  Both return Result(window, files): the console
text and what the program wrote, {name: text}.  PDSS compiles in a new
temporary directory; nothing is written into the tree.

Compiled code is kept per call only: a list of goals shares one session.
"""
import collections
import os
import pickle
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PDSS = os.path.join(HERE, '..', 'pdss')
Result = collections.namedtuple('Result', 'window files')


def pdss_tree():
    tree = os.path.abspath(os.path.join(PDSS, 'build-native'))
    if not (os.path.exists(os.path.join(tree, 'emulator', 'pdss'))
            and os.path.exists(os.path.join(tree, 'RUN'))):
        r = subprocess.run([os.path.join(PDSS, 'modern.sh'), 'native'],
                           capture_output=True, text=True)
        if r.returncode:
            raise SystemExit('kl1host: PDSS does not build here:\n' + r.stdout[-2000:])
    return tree


def one_module_each(files):
    """PDSS's compiler takes one module a file; PIMOS's takes several."""
    out = []
    for name, text in files:
        parts = re.split(r'^(?=:- module )', text, flags=re.M)
        if len(parts) <= 2:
            out.append((name, text))
        else:
            out += [('%s_%d' % (name, i), t) for i, t in enumerate(parts[1:])]
    return out


def pdss(files, goals, timeout=60, args=()):
    """Compile and load `files`, type `goals`; a goal ends without a stop."""
    emu = os.path.join(pdss_tree(), 'emulator')
    files = one_module_each(files)
    with tempfile.TemporaryDirectory(prefix='rcn_') as d:
        before = set()
        for name, text in files:
            with open(os.path.join(d, name + '.kl1'), 'w', encoding='latin-1') as f:
                f.write(text)
            before |= {name + e for e in ('.kl1', '.asm', '.sav')}
        # the names typed are absolute, and the program's own are relative
        # to the interpreter's directory: cd goes to the new directory
        typed = ['cd("%s")' % d] + ['comp("%s/%s")' % (d, n) for n, _ in files]
        typed = ''.join(t + '.\n' for t in typed + list(goals)) + 'halt.\n'
        try:
            p = subprocess.run(['./pdss'] + list(args), cwd=emu, input=typed.encode(),
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                               timeout=timeout)
            win = p.stdout.decode('latin-1')
        except subprocess.TimeoutExpired as e:
            win = (e.stdout or b'').decode('latin-1') + '\nTIMEOUT\n'
        out = {}
        for n in os.listdir(d):
            if n not in before:
                with open(os.path.join(d, n), encoding='latin-1') as f:
                    out[n] = f.read()
        return Result(win, out)


def pimos(snap, files, goals, budget=2_000_000_000, package='work'):
    """The same on PIMOS.  `snap`: ref/native/export_image.py's OUTDIR."""
    for d in ('native', 'pimm', os.path.join('..', 'asm')):
        p = os.path.join(HERE, '..', d)
        if p not in sys.path:
            sys.path.insert(0, p)
    import fep as fepm
    import fep_bridge as fb
    import ifs_sweep as sw
    import longrun_ipl as L
    with open(os.path.join(snap, 'fep.pkl'), 'rb') as fh:
        dev, _loaded, _info = pickle.load(fh)
    for name, text in files:
        L.add_home_file(name + '.kl1', text.encode('latin-1'))
    sw.install_listing()
    sw.install_write_files(dev)
    log0 = len(dev.log)
    typed = (['compile', '!package ' + package] + [n for n, _ in files]
             + ['!exit', 'listener', 'default_package(%s).' % package]
             + [g + '.' for g in goals])
    dev.open_file, dev.list_dir = L.kernel_file, L.home_listing
    dev.script = [('getl', line) for line in typed]
    proc = subprocess.Popen(
        [fb.BINARY, 'run', snap, '--pipe', '--budget', str(budget),
         '--heap-limit', str(sw.HEAP_LIMIT)],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True, bufsize=1)
    done = fb.serve(proc, dev)
    proc.stdin.close()
    if proc.wait():
        raise SystemExit('kl1host: the emulator exited %d' % proc.returncode)
    win = ''.join(t for _d, t in dev.log[log0:])
    out = {p.split('>')[-1]: fepm.unjis(b)
           for p, b in getattr(dev, 'written', {}).items()}
    return Result(win + '\n[stop] ' + str(done['stop'])[:300], out)
