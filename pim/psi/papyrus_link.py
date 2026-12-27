#!/usr/bin/env python3
"""PAPYRUS (IFS No.23, ICOT 1992) with its execution system: the PROOF
EDITOR on SIMPOS (psi/papyrus.py) and P_TERM on PIMOS, linked through the
FEP.  OURS; the harness is psi/app_link.py, its commands there, with the
session's name first:

    python3 psi/papyrus_link.py manual|imp_test|primes live SNAP --record TAPE --shots OUT
    python3 psi/papyrus_link.py manual|imp_test|primes replay TAPE

TAPE: psi/app_tapes/papyrus_manual.json, papyrus_imp_test.json,
papyrus_primes.json.  Archive: docs/nonlocal/ifs/solver-prover/simpos/
papyrus.tar.Z, in memory only.  Both halves are ICOT's own objects: the
.pak files on kl0, and P_TERM/KL1_SAV/plib.sav and papyrus.sav loaded by
PIMOS.

INSTALL's last part, typed as it says (HELD): in PIMOS's shell `cd`,
`load("plib")`, `load("papyrus")`, `listener &`; in the Listener
`program_executor.`.  Two differences, OURS: `setenv task:package=work`
first (the login's own package refuses the modules, ifs_rows.WORK), and
the directory is P_TERM>KL1_SAV, where INSTALL's own step 2 puts it (its
`cd "demo>KL1_SAV"` names no directory of that tree).

PIMOS's windows (104) are the PSI's here, as they were: the Listener,
P_TERM's EXECUTION WINDOW and one window a port, each swept with the mouse
where the program asks for it (i_o.kl1 `reshape(mouse,mouse,_)`; the places
OURS).

The sessions:
  manual    manual 3.9 whole (psi/papyrus.py's route `manual`), then 3(b)'s
            execute on the execution system, RETURN at "*** end of
            execution ***" (i_o.kl1 close_port/3), and 3.7's C-x C-z
  imp_test  the held proof of the same theorem (cap_proof##imp_test),
            loaded, extracted, executed.  ICOT saved its extracted program
            with it: the oracle of test_papyrus_link.py
  primes    the held proof cap_proof##primes in the logic mu, the one
            INSTALL means ("If you use the logic mu, and want to execute a
            program which is extracted from the proof of logic mu"):
            numbers typed in the port `win`, the primes among them written
            in `win2`, `OK` in `win3` at 0.  The numbers are OURS"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (os.path.join(HERE, '..', 'tools'), HERE):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import app_link as A  # noqa: E402
import papyrus as P  # noqa: E402

SAV = 'papyrus: P_TERM/KL1_SAV'         # the row's name for the two objects
LISTENER = (1020, 640, 1270, 860)
# P_TERM's port windows in the order they ask to be swept: win3, win, win2
PORTS = ((1020, 430, 1270, 580), (1020, 230, 1270, 380), (1020, 40, 1270, 180))
WIN_AT = (1100, 300)
EXECUTION_AT = (600, 180)
TEXT_AT = (600, 250)                    # the PROOF EDITOR's text display window
NUMBERS = (2, 3, 4, 5, 9, 7, 0)
RESHAPE_BY_MOUSE = 126


def batches(route):
    """[(stage, coordinator events)]: psi/papyrus.py's script of ROUTE, cut
    at its quiet moments"""
    import simpos_live as SL
    import tutorial
    inp, t, pos, out = SL.Input(), 0, None, []
    for name, lines in P.script(None, route):
        ev, t, pos = tutorial.compile_lines(lines, t, pos)
        for e in ev:
            if e[1] == 'Q':
                b = inp.quiet(e[0])
                if b:
                    out.append((name, b))
            else:
                inp.take(e)
    return out


def asked(code, n):
    """gate: PIMOS has sent the window command CODE at least N times"""
    def gate(psi):
        import fep_bridge as FB
        return sum(FB.show(r)[2] == code for r in psi.got) >= n
    return gate


def shown(psi, title):
    """what PIMOS wrote in its window TITLE (111), a list of texts"""
    import struct
    import fep_bridge as FB
    import simpos_fs as FS
    name, out = {}, []
    for raw in psi.got:
        p = FB.show(raw)
        if p[2] in (130, 111):
            text = FS.text_of(struct.unpack('>%dH' % (len(p[3]) // 2), p[3]))
            if p[2] == 130:
                name[p[0]] = text
            elif name.get(p[0]) == title:
                out.append(text)
    return out


def wrote(title, text):
    """gate: PIMOS wrote TEXT in its window TITLE"""
    return lambda psi: any(text in s for s in shown(psi, title))


def sweep(x, y, x2, y2):
    return ['batch', ['mouse', 'l', x, y], ['mouse', 'l', x2, y2]]


class Papyrus(A.App):
    archive = P.ARCHIVE
    esp = r'(?!)'                       # the ESP half is the held .pak files
    codes = (601, 104)
    serve = [(r'\.sav$', 'demo/', SAV)]
    lines = ['setenv task:package=work', 'cd "P_TERM>KL1_SAV"', 'load("plib")', 'load("papyrus")',
             'listener &']

    # manual 3.7's C-x C-z: the held `before :kill` of the text, expansion and
    # rule windows (text_window.esp, expand_window.esp, rule_window.esp) sends
    # their editor return_to_original_buffer/1.  RECONSTRUCTED-FROM-MANUAL
    # (3.7: "The original buffer (the buffer created at activation of
    # PAPYRUS)"): the editor visits the buffer its window was made with; the
    # interpreter's slot original_buffer follows select_buffer/2 here, so the
    # first one is kept beside it (OURS)
    standin_edits = {'editor_command_interpreter': [
        ('        I!original_buffer := Buffer,\n',
         '        I!original_buffer := Buffer, I!first_buffer := Buffer,\n')]}
    # (editor_text_buffer is app_link's own faster one: no size/2 here)
    standin_adds = dict({'pmacs_window': P.STANDIN_ADDS['pmacs_window']}, **{
        'editor_command_interpreter': '''attribute first_buffer := 0;
:first_buffer(I, B) :- B = I!first_buffer;
''',
        'standard_editor': P.STANDIN_ADDS['standard_editor'] + ''':return_to_original_buffer(Editor) :-
        :get_interpreter(Editor!window, I), :first_buffer(I, B), :select_buffer(Editor, B);
'''})

    def __init__(self, route, screens):
        self.route, self.screens = route, screens
        self.name = 'papyrus_' + route

    def row(self):
        # the two objects are nested in source.tar: an archive of their own
        # for ifs_sweep.serve
        import ifs_sweep as X
        X._tars[SAV] = {'demo/P_TERM/KL1_SAV/%s.sav' % n: P.archive()['P_TERM/KL1_SAV/%s.sav.1' % n]
                        for n in ('plib', 'papyrus')}
        return A.App.row(self)

    def install(self, m):
        """papyrus.install; its class_id/2 and package_name/2 also in this
        machine's own table of models (app_link makes one)"""
        rule = self.route in P.RULE_ROUTES
        P.install(m, rule=rule, standins=False)
        add = m.lib.add

        def models(cid):
            for name in ('package_name', 'class_id'):
                m.models[(cid, 'class', name, 2)] = getattr(P, name)

        def added(t, *a, **kw):
            r = add(t, *a, **kw)
            models(t.id)
            return r
        for cid in list(P.HELD_READ) + (['system_pr_ref##' + P.RULE_NAME] if rule else []) + [
                'system_filter##' + n for n in P.FILTERS]:
            models(cid)
        m.lib.add = added

    def watch(self, psi):
        return {t: ''.join(shown(psi, t)) for t in ('EXECUTION WINDOW', 'win', 'win2', 'win3')}

    def actions(self):
        a = [(sweep(*LISTENER), asked(RESHAPE_BY_MOUSE, 1), 'listener_place', 'INSTALL (PIMOS) 2'),
             (['keys', 'program_executor.'], None, 'program_executor', 'INSTALL (PIMOS) 3')]
        n = {}
        for stage, b in batches(self.route):
            n[stage] = n.get(stage, 0) + 1
            a.append((['batch'] + b, None, stage if n[stage] == 1 else '%s_%d' % (stage, n[stage]),
                      'manual 3.9' if self.route == 'manual' else 'manual 3.3.1, 3.5, 3.6'))
        if self.route == 'primes':
            a += [(sweep(*at), asked(RESHAPE_BY_MOUSE, 1 + len(PORTS)), 'sweep_%d' % (k + 1),
                   'i_o.kl1 open_window/2') for k, at in enumerate(PORTS)]
            a += [(['type'] + list(WIN_AT) + ['%d.' % k], None, 'number_%d' % k, 'i_o.kl1 read_and_write/4')
                  for k in NUMBERS]
        a += [(['type'] + list(EXECUTION_AT) + [''], wrote('EXECUTION WINDOW', '*** end of execution ***'),
               'return_key', 'i_o.kl1 close_port/3'),
              (['batch', ['mouse', 'l'] + list(TEXT_AT), ['key', 24], ['key', 26]], None, 'end_papyrus',
               'manual 3.7')]
        return a


APPS = {
    'manual': Papyrus('manual', dict(return_key='papyrus_20_execution_window.png', end='papyrus_23_ended.png')),
    'imp_test': Papyrus('imp_test', dict(extract='papyrus_24_held_proof.png')),
    'primes': Papyrus('primes', dict(extract='papyrus_21_primes_loaded.png', return_key='papyrus_22_primes_run.png')),
}

if __name__ == '__main__':
    if len(sys.argv) < 3 or sys.argv[1] not in APPS:
        print(__doc__)
        sys.exit(2)
    sys.exit(APPS[sys.argv[1]].main(sys.argv[1:]))
