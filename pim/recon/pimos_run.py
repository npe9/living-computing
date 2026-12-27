#!/usr/bin/env python3
"""recon/pimos_run.py (OURS): run a reconstructed KL1 program on PIMOS 3.6
(ref/native, N PE threads) and read the file it wrote.

    session(files, goals, n) -> {'text': console, 'err': stderr, 'files': {name: text}}

files: host paths, served as HOME>name.kl1 (demo.py --file); compiled into
package work in the order given.  goals: typed at the Listener after
default_package(work).  The programs write their answers with out.kl1
(out:open(Name, S)) to HOME, a fresh --home directory here, so nothing is
cut at the window's width.  A compile error, a goal the Listener
reports on, or a stop raises RunError with the console's text.

M5_CACHE (default ~/pim-checkpoints/slim.pkl) and LINK.pkl as
MULTICORE.md says.  Costs about 10 s a session, most of it Python
loading slim.pkl.  N PEs are N threads: run one session at a time for a time measured,
else as many as the cores allow."""
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.dirname(HERE)
CK = os.environ.get('PIM_CHECKPOINTS', os.path.expanduser('~/pim-checkpoints'))


class RunError(Exception):
    pass


def session(files, goals, n=4, timeout=300, keep=None, extra=()):
    env = dict(os.environ)
    env.setdefault('M5_CACHE', os.path.join(CK, 'slim.pkl'))
    if not os.path.exists(env['M5_CACHE']) and not os.path.exists(os.path.join(CK, 'LINK.pkl')):
        raise RunError('no %s and no LINK.pkl (MULTICORE.md, "Setting up")' % env['M5_CACHE'])
    files = [os.path.join(HERE, 'out.kl1')] + list(files)
    names = [os.path.basename(f)[:-4] for f in files]
    typed = ['compile', '!package work'] + names + ['!exit', 'listener', 'default_package(work).',
                                                    'statistics.'] + list(goals) + ['exit.', 'quit']
    home = tempfile.mkdtemp(prefix='recon-home-')
    cmd = [sys.executable, os.path.join(PIM, 'ref', 'native', 'demo.py'),
           os.path.join(CK, 'LINK.pkl'), '--shell', '--n', str(n), '--home', home] + list(extra)
    for f in files:
        cmd += ['--file', f]
    try:
        r = subprocess.run(cmd, input='\n'.join(typed) + '\n', capture_output=True, text=True,
                           timeout=timeout, env=env, cwd=PIM, errors='replace')
        out = {}
        for d, _s, fs in os.walk(home):
            for f in fs:
                with open(os.path.join(d, f), encoding='latin-1') as fh:
                    out[re.sub(r'\.\d+$', '', f)] = fh.read()
    finally:
        shutil.rmtree(home, ignore_errors=True)
    text = r.stdout
    if keep:
        with open(keep, 'w') as f:
            f.write(text + '\n=== stderr\n' + r.stderr)
    bad = [x for x in names if '" Loaded' not in text or not re.search(r'Compile Succeeded', text)]
    m = re.search(r'(?i)(compile failed|!error!(?! undefined module)|syntax error|exception>|failure>|undefined (module|predicate)>|deadlock).*', text)
    if r.returncode or bad or m or '; stop:' in r.stderr:
        raise RunError('%s\n%s\n%s' % (m.group(0) if m else 'rc %d' % r.returncode, text[-6000:], r.stderr[-1500:]))
    return dict(text=text, err=r.stderr, files=out)



def held(archive, names, into):
    """the members of a held IFS archive (docs/nonlocal/ifs/ARCHIVE) whose
    last names are names.kl1, copied unchanged into the directory `into`;
    their paths, in the order of names.  Nothing in them is run here."""
    import tarfile
    r = subprocess.run(['gzip', '-dc', os.path.join(PIM, 'docs', 'nonlocal', 'ifs', archive)],
                       capture_output=True, check=True)
    import io
    got = {}
    with tarfile.open(fileobj=io.BytesIO(r.stdout)) as t:
        for m in t.getmembers():
            b = os.path.basename(m.name)
            if m.isfile() and b.endswith('.kl1') and b[:-4] in names:
                got[b[:-4]] = os.path.join(into, b)
                with open(got[b[:-4]], 'wb') as f:
                    f.write(t.extractfile(m).read())
    return [got[n] for n in names]

if __name__ == '__main__':
    n = 4
    a = sys.argv[1:]
    if a[:1] == ['--n']:
        n, a = int(a[1]), a[2:]
    fs = [x for x in a if x.endswith('.kl1')]
    try:
        r = session(fs, [x for x in a if not x.endswith('.kl1')], n)
    except RunError as e:
        sys.exit(str(e))
    print(r['text'])
    for k, v in r['files'].items():
        print('=== %s\n%s' % (k, v))
