#!/usr/bin/env python3
"""QUIXOTE Ver.III (IFS No.11), ICOT's deductive object-oriented database, on
the native PIMOS (KL1 server) with its persistent-object manager in ESP on the
PSI, and a client at the other end of a loopback socket.  OURS, the drive;
readme/quixote.md.  psi/app_link.py has the shared commands.

    python3 psi/quixote.py install SNAP DIR      INSTALL [1]: qxtv3.com, then
        unload(quixote::(*),"quixote.sav") -> DIR/quixote.sav (2 minutes)
    python3 psi/quixote.py live SNAP --sav DIR/quixote.sav [--record TAPE] ...
    python3 psi/quixote.py replay TAPE           the PSI side alone

The client (quixote_client.py) speaks the held protocol; its terms are the
held C parser's (quixote_terms.json, made by quixote_parser.py)."""
import json
import os
import re
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.join(HERE, '..', 'ref', 'pimm'), os.path.join(HERE, '..', 'asm')):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import app_link as A  # noqa: E402
import fep_socket  # noqa: E402
import quixote_client as C  # noqa: E402
import quixote_simpos  # noqa: E402

PORT = 5678                             # qifServer.kl1 ready/5
MEMORY, HEAP = 420_000_000, 130_000_000
TERMS = os.path.join(HERE, 'quixote_terms.json')
SAMPLES = ('cider', 'sumo')
# qxtv3.com compiles pm and server one after the other, and each names a
# module of the other (pm_client.kl1:343 qifServer, qifServer.kl1 go/1
# qxtQF_PM): PIMOS loads neither when neither is there yet (OBSERVED), as on
# a machine without an earlier QUIXOTE.  Compiled in one command they load.
# OURS, after the take
TOGETHER = 'compile([%s])' % ','.join('"src>QS>%s.kl1"' % n for n in (
    'pm>pm_client', 'pm>pm_simkap', 'pm>pm', 'server>qifServer', 'server>termTable', 'server>char_stream2term'))


def kl1_string(s):
    """src/QF/qshell/lib/kl1term.c string_in_kl1"""
    return '"%s"' % s.replace('"', '""')


def sample(files, name):
    """a sample file: (its text, the program's lines)"""
    text = files['sample/%s.qxt' % name].decode('iso2022_jp')
    lines = text.split('\n')
    end = next(i for i, ln in enumerate(lines) if ln.startswith('&end'))
    return text, lines[:end + 1]


def queries(text):
    return re.findall(r'^\?-.*?\.[ \t]*$', text, re.M)


def demo():
    """big-Quixote's example/cider_demo.qxt (IFS No.79, the KLIC version; its
    program is cider.qxt's): (its queries, the answers it prints for them)"""
    import tarfile
    path = os.path.join(HERE, '..', 'docs', 'nonlocal', 'ifs', 'kbms-clp', 'klic', 'bigqxt', 'qxtdoc.tgz')
    with tarfile.open(path) as t:
        text = t.extractfile('example/cider_demo.qxt').read().decode('latin-1')
    want = text.split('expected answers')[1].split('How to execute')[0]
    out = []
    for line in want.splitlines():
        words = line.split()
        if words and re.match(r'\(\d\)', words[0]):
            out.append([])
        elif out and words and 'exists' not in words and not words[0].startswith('%'):
            out[-1].append(' '.join(words))
    return queries(text), out[:2]


class ShutDown:
    """src/QS/server/README 4: once every client has ended, `shutdown` typed
    in the window the server opened (the newest)"""
    client, finish = None, ['shutdown']

    def idle(self):
        if super().idle():
            return True
        if not self.finish or not self.client or self.client.state != 'end':
            return False
        self.script += [('getl', ln) for ln in self.finish]
        self.finish, self.focus = [], max(self.windows)
        return super().idle()


class Quixote(A.App):
    name = 'quixote'
    archive = 'kbms-clp/pimos/quixote.tar.gz'
    esp = r'^src/QS/pm/.*\.esp$'
    package = 'quixoteV3'               # INSTALL [2] 1
    serve = [(r'^src/(QC|QD|QE|QS|tools)/.*\.(kl1|mac|com|h)$', '/'), (r'^src/qxtv3\.com$', None)]
    memory, heap_limit = MEMORY, HEAP
    # ref/native/src/main.rs: an unload that fits; VPIM's rule for a variable
    # bound to another, without which a stream given to a merger and a goal
    # reaches the merger alone (readme/quixote.md)
    options = ('--set-in-place', '--mark-bound')
    mixins = (ShutDown, fep_socket.SocketService)
    sav = None
    psi_dirs = ['>sys>quixote_database']    # pm_simIF.esp quixoteDirectory
    lines = ['package:define(quixote,user)', 'setenv task:package=quixote', 'load("quixote.sav")',
             'relink:package', 'qifServer <=window("Server")']

    def install(self, m):
        # symbolizer get_atom/3, pm_io.esp:13 `:get_atom(#symbolizer,Atom,
        # "local")`: PRINTED (PIMOS manual program-e.tex:6750-6765, the
        # string's atom, `fail` when it is not interned).  OURS: enter_atom/3's
        # answer, never the failure: kl0's atom table is not SIMPOS's, where
        # `local`, a word of ESP itself, is an atom
        m.models[('simpos##symbolizer', 'class', 'get_atom', 3)] = \
            m.models[('simpos##symbolizer', 'class', 'enter_atom', 3)]
        quixote_simpos.install(m)

    def commands(self):
        """[(label, the term sent)]"""
        files = self.members()
        with open(TERMS) as f:
            terms = json.load(f)['terms']
        out = [('status', 'show_status')]
        # `demo` is cider's program again: the query `cider 3` left its rule in
        # cider's database (OBSERVED: the demonstration's first answer there
        # has no IF any more)
        for name in SAMPLES + ('demo',):
            _text, program = sample(files, 'cider' if name == 'demo' else name)
            out.append(('create ' + name, '{create_database,%s,[%s],%s}' % (
                name, ','.join(map(kl1_string, program)), terms['cider' if name == 'demo' else name][0])))
            out += [('%s %d' % (name, i), '{query,%s}' % q) for i, q in enumerate(terms[name][name != 'demo':], 1)]
            out.append(('close ' + name, "{close_database,'&end'}"))
        _text, program = sample(files, 'cider')
        cider = 'cider,[%s],%s' % (','.join(map(kl1_string, program)), terms['cider'][0])
        return out + [
            # the persistence manager on SIMPOS files, qmacs.tex 5.2: the
            # commands in its order, each as server-s.el sends it.  It puts the
            # name typed into {purge,NAME} as it is, and pm_simIF.esp
            # checkName/2 takes a string alone: the name is typed with its
            # quotes (OBSERVED: `{purge,cider}` is "Illegal path/database
            # name").  No rmdir: the archive's qxtIF.kl1:138 sends the server
            # rmdir/3 and its qxtQFQS.kl1:211 takes rmdir/4, so the command
            # ends the server (OBSERVED: a reduction failure)
            ('get switch', 'get_DBswitch'), ('set switch', '{set_DBswitch,simpos}'),
            ('store', '{create_database,%s}' % cider), ('close stored', "{close_database,'&end'}"),
            ('store again', '{create_database,%s}' % cider), ('close again', "{close_database,'&end'}"),
            ('pwd', 'pwd'), ('ls', 'ls'), ('ls -l', "{ls_l,{[l],'&void'}}"),
            ('text', "{get_text_DB,[\"/\"],\"cider\",'&void'}"),
            ('open', "{open_database,cider,'&void',[],'&exclusive',obj}"),
            ('stored 1', '{query,%s}' % terms['cider'][1]), ('close opened', "{close_database,'&end'}"),
            ('purge', '{purge,"cider"}'), ('ls -l after', "{ls_l,{[l],'&void'}}"),
            ('mkdir', '{mkdir,"fruit"}'), ('cd', '{cd,"fruit"}'), ('pwd there', 'pwd'), ('cd up', '{cd,".."}'),
            ('rm all', "{rm_all,\"cider\",'&void'}"), ('ls at end', 'ls')]

    def prepare_fep(self, dev):
        import ifs_sweep as X
        with open(self.sav, 'rb') as f:
            X.serve_binary('quixote.sav', f.read())
        self.client = dev.client = C.Client('icot', self.commands())
        dev.net = fep_socket.Loopback()
        dev.net.call(PORT, self.client)


def install(snap, outdir):
    import fep as F
    import native_pim as N
    app = APP
    served = []
    pim = N.NativePim(snap, prepare=N.row_prepare(app.row(), served), budget=10 ** 11,
                      heap_limit=HEAP, size=MEMORY, options=app.options)
    pim.type('package:define(quixote,user)', 'setenv task:package=quixote', 'take "qxtv3.com"', 'cd',
             TOGETHER, 'relink:package', 'listener', 'unload(quixote::(*),"quixote.sav").')
    t = time.time()
    try:
        pim.run()
    except N.Stopped as e:
        print('stopped: %s' % e)
    done = pim.finish()
    window = pim.window()
    with open(os.path.join(outdir, 'install.txt'), 'w') as f:
        f.write(window)
    for path, data in pim.dev.written.items():
        path = path if isinstance(path, str) else F.unjis(path)
        with open(os.path.join(outdir, path.split('>')[-1]), 'wb') as f:
            f.write(data)
        print('%s: %d bytes' % (path, len(data)))
    print('%d files served; %d modules compiled, %d !ERROR!; %d instructions, %.0f s; stop: %s' % (
        len(served), window.count('Compile Succeeded'), window.count('!ERROR!'),
        done['instructions'], time.time() - t, done['stop']))
    return 0


APP = Quixote()


def main(argv):
    if len(argv) > 3 and argv[1] == 'install':
        return install(argv[2], argv[3])
    if '--sav' in argv:
        APP.sav = argv[argv.index('--sav') + 1]
    rc = APP.main(argv)
    client = getattr(APP, 'client', None)
    if client:
        for label, text in client.log:
            print('%s: %.700s' % (label, text))
            if text.startswith('result_query'):
                print('    ' + '\n    '.join(C.show_answer(C.parse(text))))
        if '--log' in argv:
            with open(argv[argv.index('--log') + 1], 'w') as f:
                json.dump(dict(log=client.log, wire=client.wire), f, ensure_ascii=False, indent=0)
    return rc


if __name__ == '__main__':
    sys.exit(main(sys.argv))
