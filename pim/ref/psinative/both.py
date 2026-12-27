#!/usr/bin/env python3
"""PIMOS and SIMPOS on one machine, both on their Rust emulators (OURS):
PIMOS 3.6 on ref/native, a thread a PE; SIMPOS on ref/psinative; the FEP
between them psi/fep_bridge.py's.  README.md "PIMOS and SIMPOS together".

    python3 ref/psinative/both.py live [--n N] [simpos_live options]
        SIMPOS's screen in a window (tools/winview); PIMOS boots behind
        it: the system menu's `Login PIMOS`, local, pimos, RETURN
    python3 ref/psinative/both.py drive [--n N] [--live] [--png DIR]
        psi/kl1dev.py's session, headless: the PIMOS primer's sample1.kl1
        typed in Pmacs, compiled from PIMOS CONSOLE, its goal asked of the
        Listener, then edited, recompiled and asked again; checks the
        answers read from the screen.  --live: as `live` runs, PIMOS beside
        SIMPOS and not in turn with it

    python3 ref/psinative/both.py busy [--n N] [--count REDUCTIONS]
        a goal of some seconds asked of the Listener, and Pmacs typed in
        while PIMOS works on it; checks the keys are taken meanwhile

--link FILE: LINK.pkl (default ~/pim-checkpoints/LINK.pkl), read only when
the slim machine is not there (M5_CACHE, default ~/pim-checkpoints/slim.pkl).
--heap CELLS: PIMOS's heap a PE (default 24M cells)."""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.abspath(os.path.join(HERE, '..', '..'))
CK = os.path.expanduser(os.environ.get('PIM_CHECKPOINTS', '~/pim-checkpoints'))


def take(argv, flag, default=None, conv=str):
    if flag not in argv:
        return default
    i = argv.index(flag)
    v = conv(argv[i + 1])
    del argv[i:i + 2]
    return v


# a batch that is no user's: PIMOS has sent something (Kl1DevSession.run
# takes it as events, and `together` takes it back)
SPOKE = [['move', 0, 0]]


class PimosSpoke(Exception):
    """PIMOS has packets for the PSI while SIMPOS waits for the user"""


def sessions(link, n, heap, live, patient=lambda s: False):
    """kl1dev's session with PIMOS on the N-PE System.  PATIENT: a script's
    user, who types only when PIMOS is quiet (a function of the session: whether to wait now)"""
    import kl1dev
    import pimos
    made = []

    def side(pkl):
        made.append(pimos.MultiPim(pkl, n, live, heap))
        return made[-1]
    kl1dev.pim_side = side
    if live:
        run = kl1dev.Kl1DevSession.run

        def together(self, next_batch):
            """Kl1DevSession.run, but PIMOS's packets are taken as they
            come while the user does nothing"""
            pim = self.pim

            def nb():
                while patient(self) and pim.busy and not pim.pending():
                    time.sleep(0.002)
                if pim.pending():
                    return SPOKE
                try:
                    return next_batch()
                except PimosSpoke:
                    return SPOKE
            psi_run = self.psi.run

            def psi_go(exchange):
                def ex(out):
                    got = exchange(out)
                    while not got and self.batches and self.batches[-1] == SPOKE:
                        # not the user: what PIMOS sent meanwhile
                        self.batches.pop()
                        self.psi.shell, self.t_given = [], None
                        got = exchange([])
                    return got
                return psi_run(ex)
            self.psi.run = psi_go
            return run(self, nb)
        kl1dev.Kl1DevSession.run = together
    return made


def drive(argv):
    n = take(argv, '--n', 4, int)
    link = take(argv, '--link', os.path.join(CK, 'LINK.pkl'))
    heap = take(argv, '--heap', None, int)
    png = take(argv, '--png')
    live = '--live' in argv
    t0 = time.time()
    made = sessions(link, n, heap, live, patient=lambda s: True)
    import kl1dev as D
    evs, marks = D.events()
    sess, stop, frames = D.run(pimos=link, evs=evs, marks=marks)
    wall = time.time() - t0
    pim = made[0]
    text = D.window_text(sess.m, sess.dev.frame, 'KL1 Listener') or []
    shown = '\n'.join(text)
    print('stop: %s; %d exchanges, %d batches' % (stop, len(sess.exchanges), len(sess.batches)))
    for title in ('PIMOS CONSOLE', 'KL1 Listener'):
        print('%s:' % title)
        for ln in D.window_text(sess.m, sess.dev.frame, title) or ['(none)']:
            print('  |%s' % ln)
    print('%.1f s in all; PIMOS on %d PE threads (ref/native): %.1f s in %d runs, %d instructions, '
          'reductions a PE %s; SIMPOS (%s): %d steps' % (
              wall, n, pim.wall, pim.gos, pim.m.instructions, pim.reductions,
              'ref/psinative' if 'psinative' in sys.modules else 'psi/kl0.py', sess.m.steps))
    lat = sorted(s for k, s in sess.lat if k == 1)
    if lat:
        print('a key to the next quiet moment: median %.1f ms, max %.0f ms (%d keys)' % (
            1000 * lat[len(lat) // 2], 1000 * lat[-1], len(lat)))
    if png:
        for i, (_n, name) in enumerate(marks):
            if name in frames:
                D.png(frames[name], os.path.join(png, 'both_%d_%s.png' % (i + 1, name)))
    # the primer's answers, then the edited program's (even and odd swapped)
    want = ['E =[2]', 'O =[1,3]', 'E =[1,3]', 'O =[2]']
    at, bad = 0, []
    for w in want:
        i = shown.find(w, at)
        if i < 0:
            bad.append(w)
        else:
            at = i + 1
    print('both drive: %s' % ('PASS' if not bad else 'FAIL: the Listener does not show %s' % bad))
    return 1 if bad else 0


# a goal that keeps PIMOS busy for some seconds, the key presses in Pmacs
# meanwhile (OURS)
BUSY = ''':- module sample1.
:- public go/2.
go(0,R) :- true | R=done.
go(N,R) :- N>0 | N1:=N-1, go(N1,R).
'''
BUSY_KEYS = 'typed while PIMOS runs'


def busy(argv):
    n = take(argv, '--n', 4, int)
    count = take(argv, '--count', 60000000, int)
    link = take(argv, '--link', os.path.join(CK, 'LINK.pkl'))
    heap = take(argv, '--heap', None, int)
    import kl1dev as D
    D.primer_text = lambda: BUSY.rstrip()
    stages = D.script(dev=False)
    stages[-1] = ('busy_goal', [('text', 'sample1:go(%d,R).' % count), 'key enter', 'quiet'])
    keys = []
    for ch in BUSY_KEYS:
        keys += [('text', ch), 'quiet']
    stages += [('busy_select', ['click l %d %d' % D.PMACS_AT, 'quiet']), ('busy_keys', keys)]
    evs, marks, t, pos = [], [], 0, None
    for name, lines in stages:
        ev, t, pos = D.compile_lines(lines, t, pos)
        evs += ev
        marks.append((len(evs), name))
    import fep_bridge as FB
    goal = FB.key_script('sample1:go(%d,R).' % count)
    seen = dict(at=None, t=None, during=[])

    def patient(sess):
        # wait for PIMOS each time until the goal is given, then type on
        now, k = time.time(), len(sess.batches)
        if seen['at'] is None and k and sess.batches[-1][-len(goal):] == goal:
            seen['at'] = k
        elif seen['at'] is not None and k > seen['at']:
            seen['at'] = k
            seen['during'].append((sess.pim.busy, now - seen['t']))
        seen['t'] = now
        # and at the end, for the goal's answer
        return seen['at'] is None or len(seen['during']) > len(BUSY_KEYS)
    made = sessions(link, n, heap, True, patient)
    sess, stop, _frames = D.run(pimos=link, evs=evs, marks=marks)
    pim = made[0]
    rows = D.window_text(sess.m, sess.dev.frame, 'KL1 Listener') or []
    text = '\n'.join(D.window_text(sess.m, sess.dev.frame, D_PMACS(D, sess)) or [])
    during = sorted(dt for was, dt in seen['during'] if was)
    answered = any('R=done' in r.replace(' ', '') for r in rows)
    print('stop: %s' % stop)
    print('\n'.join('  |' + r for r in rows if r.strip()))
    print('a goal of %d reductions on PIMOS (%d PE threads, %.1f s in PIMOS in all); meanwhile %d keys typed in '
          'Pmacs, each taken in %.1f ms (median), %.1f ms (max)' % (
              count, n, pim.wall, len(during), 1000 * during[len(during) // 2] if during else 0,
              1000 * during[-1] if during else 0))
    ok = answered and BUSY_KEYS in text and len(during) >= len(BUSY_KEYS) - 2 and during[-1] < 0.5
    print('both busy: %s' % ('PASS' if ok else 'FAIL (answered %s, text %s, keys %d)' % (
        answered, BUSY_KEYS in text, len(during))))
    return 0 if ok else 1


def D_PMACS(D, sess):
    return next((t for t, _p in D.windows(sess.m) if t.startswith('pmacs')), 'pmacs_1')


def live(argv):
    n = take(argv, '--n', 4, int)
    link = take(argv, '--link', os.path.join(CK, 'LINK.pkl'))
    heap = take(argv, '--heap', None, int)
    sys.path.insert(0, os.path.join(PIM, 'tools'))
    import simpos_live as SL
    made = sessions(link, n, heap, True)
    poll = SL.Viewer.poll

    def polled(self, *a, **k):
        if made and made[-1].pending():
            raise PimosSpoke()
        return poll(self, *a, **k)
    SL.Viewer.poll = polled
    sys.argv = [os.path.join(PIM, 'tools', 'simpos_live.py'), 'live', '--pimos', link] + argv
    return SL.main(sys.argv[1:])


def main(argv):
    run = {'live': live, 'drive': drive, 'busy': busy}.get(argv[0] if argv else None)
    if run is None:
        print(__doc__)
        return 2
    os.environ.setdefault('PSI_ENGINE', 'native')
    os.environ.setdefault('PSINATIVE_CACHE', os.path.join(
        os.environ.get('XDG_CACHE_HOME') or os.path.expanduser('~/.cache'), 'psinative'))
    os.environ.setdefault('M5_CACHE', os.path.join(CK, 'slim.pkl'))
    for d in ('psi', 'tools', os.path.join('ref', 'pimm'), os.path.join('ref', 'native')):
        sys.path.insert(0, os.path.join(PIM, d))
    sys.path.insert(0, HERE)
    return run(argv[1:])


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
