#!/usr/bin/env python3
"""ParaGraph, PIMOS's graphic profiler (pimosman.tar.Z Eman/e-tuning.tex,
section ParaGraph), whole: PIMOS's half on ref/native, the viewer's on the
PSI (psi/kl0.py), joined by the FEP's string I/O device paragraph##receiver.

HELD: the viewer, paragraph.ptf (pimosobj.tar.Z, ICOT's object code, run as
it is; its source src_util/paragraph in pimos.tar.Z); PIMOS's half
(debugger/paragraph/shoen/, in the PIMOS that boots), the Listener's
profile, profile_msg, profile_node and paragraph commands; the layouts of
the measurement records and the places they are written (VPIM, ref/native/
src/load.rs).  MEASURED: every figure, on ref/native with the wall clock, so
it is the load of N PE threads on this host, not a PIM/m's.  OURS: this
harness, and the stand-ins for SIMPOS's lost window classes: psi/standin/,
with ADDS and EDITS below for these runs only.

    python3 psi/paragraph.py live DRIVE N [--record TAPE] [--shots PREFIX]
        both halves live: DRIVE node (profile_node of nq13, the six views)
        or all (the three profiles, the What and History manipulators, the
        window's buttons, the exit) on N PEs; needs ref/native built and
        ~/pim-checkpoints/slim.pkl ($M5_CACHE)
    python3 psi/paragraph.py replay DRIVE [--shots PREFIX]
        the PSI side alone against the committed tape, every packet compared
    python3 psi/paragraph.py screens
        the committed screens written again, the meters' under load too

psi/readme/paragraph.md; tests psi/test_paragraph.py."""
import json
import os
import struct
import sys
import time
HERE = os.path.dirname(os.path.abspath(__file__))
for _p in (HERE, os.path.join(HERE, '..', 'ref', 'pimm'), os.path.join(HERE, '..', 'asm')):
    if _p not in sys.path:
        sys.path.insert(0, _p)
import app_link as A  # noqa: E402

RECEIVER = 'paragraph##receiver'

# Methods these classes send and psi/standin lacks.  Selectors and arguments
# USAGE (the held sources named), bodies OURS, the meaning INFERENCE:
#   get_label_font/2 p_wswin.esp:23; resign_window/1, input_data/2 p_MAIN.esp
#   :335, :372 (the datum read back by read/6: p_menu.esp:46-49)
#   drawn_again/1 is basic_window's redraw/1 under a name of its own:
#   profiler_view_window has a redraw/1 (p_vwin.esp:85), which took its place
#   restore_image/6: its Y counts from the window's top, the label included
#   (p_v_imag.esp saves the selector so; the held image has the title strip),
#   so the rows under the label are cut
#   assigned: the processes a window was assigned to (EDITS, process)
#   read/6 p_menu.esp:47, p_itool.esp:26
ADDS = {
    'basic_window': """
:get_label_font(W, F) :- F = W!label_font;
:resign_window(_);
:drawn_again(W) :- W!superior == 0, W!pane \\== 0, !, moved(W, W!x, W!y, W!w, W!h);
:drawn_again(W) :- again(W);
:input_data(W, D) :- :put(W!buffer, {W, D, 0, 0, 0});
attribute assigned := [];
:assigned_by(W, P) :- melt(W!assigned, Ps), freeze([P | Ps], F), W!assigned := F;
:assigned_to(W, P) :- melt(W!assigned, Ps), one_of(P, Ps);
""",
    'as_graphics': """
:restore_image(W, S, X, Y, Wd, Ht) :- :get_label_height(W, L), Y < L, !, K = L - Y,
        N = (Wd + 15) / 16, words(N * (Ht - K), M), words(N * K, P), words(Ht - K, H1),
        substring(S, P, M, S1), kept(W, [image, S1, X, 0, Wd, H1]);
:restore_image(W, S, X, Y, Wd, Ht) :- :get_label_height(W, L), kept(W, [image, S, X, Y - L, Wd, Ht]);
""",
    'with_shared_window': """
:assign_window(W) :- :self(#process, P), (:assigned_to(W, P), ! ; :assigned_by(W, P));
""",
    'as_mouse_input': """
:read(W, Source, Data, Click, X, Y) :-
        W!click_read := yes,
        :get(W!buffer, {S0, D0, C0, X0, Y0}),
        W!click_read := no,
        Source = S0, Data = D0, Click = C0, X = X0, Y = Y0;
""",
}
# Changes to stand-ins, for these runs only (OURS):
#   the label is 24 dots high: HELD, `H0-24` in p_win.esp and p_wwin.esp, and
#   the selector's image
#   open/4 on #binary_file: receiver.esp:48 (paragraph.init; as open/5)
#   has_been_selected/1 is not sent for a window's own activate/1: draw_disp
#   (p_win.esp:41) activates it before regist/4 gives it its outstream
#   terminate/1 of a process kills the windows assigned to it: kill/1
#   (p_MAIN.esp:374-388) terminates the processes and leaves their windows,
#   and the manual says the exit deletes them all
EDITS = {'basic_window': [('attribute label_dots := 0;', 'attribute label_dots := 24;'),
                          ('\nlabel_height(W, 0) :- W!label_flag',
                           '\none_of(P, [Q | _]) :- Q == P, !;\none_of(P, [_ | Qs]) :- one_of(P, Qs);\nlabel_height(W, 0) :- W!label_flag'),
                          ('        :select_window(#coordinator, W);\n', '        #coordinator!showing := 1, :select_window(#coordinator, W), #coordinator!showing := 0;\n')],
         'labeled_sash': [('W!label_flag == on, !, label_cell(W!label_font, Ch), H = Ch + 4;', 'W!label_flag == on, !, H = 24;'),
                          ('W!title := T, :label_fitted(W), :redraw(W);', 'W!title := T, :label_fitted(W), :drawn_again(W);')],
         'as_graphics': [('W!drawings := [], :redraw(W);', 'W!drawings := [], :drawn_again(W);')],
         'process': [('    :terminate(Process) :- Process == #process!current, !,',
                      '    :terminate(Process) :- :process_ended(#coordinator, Process), fail;\n'
                      '    :terminate(Process) :- Process == #process!current, !,')],
         'coordinator': [('attribute items := [], menu', 'attribute showing := 0, items := [], menu'),
                         ('        :has_been_selected(W),\n', '        told(Class, W),\n'),
                         (':raise_window(Class, W) :- raise(Class, W);',
                          ':raise_window(Class, W) :- raise(Class, W);\n'
                          ':process_ended(Class, P) :- melt(Class!windows, Ws), kill_assigned(Ws, P);'),
                         ('\ndeselect(S) :- :deselect_window(S);',
                          '\nkill_assigned([], _) :- !;\nkill_assigned([W | Ws], P) :- :assigned_to(W, P), !, :kill(W), kill_assigned(Ws, P);\n'
                          'kill_assigned([_ | Ws], P) :- kill_assigned(Ws, P);'
                          '\ntold(Class, _) :- Class!showing == 1, !;\ntold(_, W) :- :has_been_selected(W);\ndeselect(S) :- :deselect_window(S);')],
         'binary_file': [('\ninstance\n', '\n:open(Class, File, Name, Mode) :- :open(Class, File, Name, Mode, immediate);\ninstance\n')]}


def wallclock():
    """demo.py --shell's PIMNATIVE_WALLCLOCK (its run(), row 11): the load
    figures are measured only under it (ref/native/src/load.rs)"""
    import datetime
    import fep as fepm
    today = datetime.date.today()
    days = (today - (datetime.date(1901, 1, 1) + datetime.timedelta(days=fepm.DATE))).days
    return '%.3f' % (time.mktime(today.timetuple()) - days * 86400)


def link_fep():
    import fep as fepm
    import fep_bridge as FB

    class LinkFep(FB.BridgeFep):
        """BridgeFep, but only the devices of package `paragraph` are the
        PSI's; every other string I/O device and window is fep.py's"""
        BRIDGED = ()

        def packet(self, data):
            if len(data) >= 8 and struct.unpack('>i', data[4:8])[0] == 0 \
                    and struct.unpack('>i', data[:4])[0] not in self.partial:
                msg = fepm.unpack_message(data[8:])
                if msg[0] == fepm.CREATE_STRING_IO and fepm.unjis(msg[4]).startswith('paragraph##'):
                    self.bridged.add(struct.unpack('>i', data[:4])[0])
            return super().packet(data)
    return LinkFep


class Link:
    """PIMOS 3.6 on N PE threads of ref/native (demo.Demo), its clock the
    wall clock, its FEP a LinkFep"""

    def __init__(self, n, heap=6000000):
        native = os.path.join(HERE, '..', 'ref', 'native')
        sys.path.insert(0, native)
        os.environ['PE_NATIVE_THREADS'] = '1'
        os.environ['PIMNATIVE_WALLCLOCK'] = wallclock()
        os.environ.setdefault('M5_CACHE', os.path.expanduser('~/pim-checkpoints/slim.pkl'))
        import demo
        import longrun_ipl as lr
        import m5_boot
        import pe_native
        import s0_nq as s0
        pe_native.install()
        blob, loaded, _info = m5_boot.slim('none')
        with open(s0.SHIM, 'rb') as f:
            lr.add_home_file('klicshim.kl1', f.read())
        nq = s0.PROGRAMS['nq13']
        lr.add_home_file(nq['port'] + '.kl1', s0.port_text(nq, False).encode('latin-1'))
        self.d = demo.Demo(blob, loaded, n, 1000000, heap)
        self.d.go([])
        self.dev = self.d.dev
        self.dev.__class__ = link_fep()
        self.dev.bridged, self.dev.to_psi = set(), []

    def turn(self, from_psi, typed=()):
        for raw in from_psi:
            self.dev.from_psi(raw)
        text, r = self.d.go(list(typed))
        out, self.dev.to_psi = self.dev.to_psi, []
        return out, text, r


class Paragraph(A.App):
    name = 'paragraph'
    package = 'paragraph'
    standin_adds = ADDS
    standin_edits = EDITS

    def compile_esp(self):
        """nothing to compile: paragraph.ptf (pimosobj.tar.Z), ICOT's object
        code, is among kl0.load_six's packages"""
        return [], dict(dropped=[], failed={}, refused=[])

    def members(self):
        return {}

    def watch(self, psi):
        """the titles of the windows on the screen, the top one first"""
        import kl0 as K
        ws, out = K.resolve(psi.m.get_slot(K.ClassRef('simpos##coordinator'), 'windows')), []
        while isinstance(ws, K.Cons):
            t = K.deref(psi.m.get_slot(K.deref(ws.args[0]), 'title'))
            out.append(psi.text(t).strip() if isinstance(t, K.Str) else '')
            ws = K.deref(ws.args[1])
        return out

    def live_threads(self, n, record=None, actions=None):
        """both halves live: PIMOS on N PE threads (Link), the held receiver
        on the PSI.  RECORD: the tape, for replay (A.App.replay)"""
        import fep_bridge as FB
        link, tape = Link(n), []
        psi = A.PsiSide(self, actions)

        def ask(from_psi, typed=(), listener=False):
            to_psi, shown, r = link.turn(from_psi, typed)
            if r['exc'] is not None:
                raise RuntimeError('PIMOS: %r' % (r['exc'],))
            for raw in to_psi:
                A.say('pim > psi %.300r' % (FB.show(raw),))
            tape.append(dict(from_psi=[x.hex() for x in from_psi], to_psi=[x.hex() for x in to_psi],
                             typed=list(typed), shown=shown))
            return to_psi, shown
        psi.ask = ask
        result = dict(psi.run(), exchanges=len(tape), pes=n)
        if record:
            with A.tape_file(record, 'w') as f:
                json.dump(dict(app=self.name, exchanges=tape, result=result), f, indent=0)
        return result, psi


# the View selector's place (p_screen.esp table/4: big) and, in its inside,
# its items (p_menu.esp :read/2)
SELECTOR = (860, 685 + 24)
ITEMS = {'what_when': (100, 18), 'overall_what_when': (100, 46), 'what_where': (100, 74),
         'overall_what_where': (100, 102), 'when_where': (100, 130), 'predicate': (100, 158),
         'do_it': (50, 195), 'new_win': (135, 195), 'what': (220, 195), 'history': (305, 195),
         'exit': (367, 195), 'r': (272, 40), 's': (272, 84), 'rs': (272, 126)}
COMPILE = ('compile', '!package work', 'klicshim', 'nq13_s0', '!exit', 'listener',
           'default_package(work).', 'interval(200).')


WHAT = (590, 400 + 24)      # p_screen.esp table/4; p_wwin.esp :draw/1's boxes
WHAT_AT = {'set': (51, 430), 'reset': (315, 430), 'reset_all': (403, 430), 'exit': (491, 430)}
HISTORY = (660, 535 + 24)   # the same; p_hwin.esp :draw/1
HISTORY_AT = {'exit': (429, 260)}
GRAPH = {'r': (915, 443), 's': (915, 471), 'scale': (878, 578)}    # window 1


def at(origin, xy):
    return ['click', 'l', origin[0] + xy[0], origin[1] + xy[1]]


def item(name):
    return at(SELECTOR, ITEMS[name])


def view(name):
    return [(item(name), None, 'choose_' + name, 'e-tuning.tex "Operation Method of View selector"'),
            (item('do_it'), None, 'do_' + name, 'the same')]


VIEWS = ('what_when', 'overall_what_when', 'what_where', 'overall_what_where', 'when_where', 'predicate')


def node_drive():
    """profile_node of nq13: the six views, a scale change"""
    return [(['pimos'] + list(COMPILE), None, 'compile', ''),
            (['pimos', 'profile_node(main:main).'], None, 'profile_node', 'e-tuning.tex "Measuring Execution Operating Status"'),
            (['pimos', 'paragraph.'], None, 'paragraph', 'e-tuning.tex "Starting ParaGraph"')] + \
        [a for v in VIEWS for a in view(v)] + [(['check'], None, 'last_view', '')]


def all_drive():
    """the three kinds of profile in one pool; the What and the History
    manipulators, the buttons of a window, the exit"""
    return [(['pimos'] + list(COMPILE), None, 'compile', ''),
            (['pimos', 'profile_node(main:main).', 'profile_msg(main:main).', 'profile(main:main).'], None, 'profile', ''),
            (['pimos', 'paragraph.'], None, 'paragraph', '')] + \
        view('predicate') + view('what_where') + [
            (['click', 'l'] + list(GRAPH['s']), None, 'suspensions', 'e-tuning.tex "Switch of Display Type"'),
            (item('what'), None, 'what', 'e-tuning.tex "Operation Method of What manipulator"'),
            (at(WHAT, WHAT_AT['reset_all']), None, 'reset_all', ''),
            (at(WHAT, (100, 23)), None, 'pick_first', ''),
            (at(WHAT, WHAT_AT['set']), None, 'set', ''),
            (at(WHAT, WHAT_AT['exit']), None, 'what_exit', '')] + \
        view('overall_what_when') + [
            (item('history'), None, 'history', 'e-tuning.tex "Operation Method of History manipulator"'),
            (at(HISTORY, (100, 48)), None, 'pick_messages', ''),
            (at(HISTORY, HISTORY_AT['exit']), None, 'history_exit', '')] + \
        view('predicate') + [
            (item('exit'), None, 'exit', 'e-tuning.tex "Termination of Paragraph"'),
            (['pimos', 'X = after.'], None, 'after', '')]


TAPES = os.path.join(HERE, 'app_tapes')
# drive -> (its drive, its tape, {label: screen}); a shot is the screen just
# before the action of that label
DRIVES = {
    'node': (node_drive, os.path.join(TAPES, 'paragraph_node16.json'), {
        'choose_what_when': 'paragraph_1_view_selector.png',
        'choose_overall_what_when': 'paragraph_2_node16_what_when.png',
        'choose_what_where': 'paragraph_3_node16_overall_what_when.png',
        'choose_overall_what_where': 'paragraph_4_node16_what_where.png',
        'choose_when_where': 'paragraph_5_node16_overall_what_where.png',
        'choose_predicate': 'paragraph_6_node16_when_where.png',
        'last_view': 'paragraph_7_node16_result.png'}),
    'all': (all_drive, os.path.join(TAPES, 'paragraph_all4.json'), {
        'choose_what_where': 'paragraph_8_profile_result.png',
        'what': 'paragraph_9_suspensions.png',
        'what_exit': 'paragraph_10_what_manipulator.png',
        'pick_messages': 'paragraph_11_history_manipulator.png',
        'exit': 'paragraph_12_messages_result.png'})}
LOAD = os.path.join(TAPES, 'pmeter_load16.json')


def run(drive, n=None, record=None, tape=None):
    """live on N PEs, or replayed -> (result, psi, exchanges left)"""
    app = Paragraph()
    actions, path, _screens = DRIVES[drive]
    if n:
        result, psi = app.live_threads(n, record=record, actions=actions())
        return result, psi, []
    result, psi, left, _t = app.replay(tape or path, actions=actions())
    return result, psi, left


def meter(kind, count=None):
    """the held meter (psi/pmeter.py) given the samples of LOAD; COUNT: the
    first so many"""
    import pmeter
    with open(LOAD) as f:
        t = json.load(f)['amonitor' if kind == 'amonitor' else 'rmonitor']
    x, y, interval, item_, color = t['setup']
    r = pmeter.MeterRun(kind, (x, y), item_, color, t['samples'][:count], interval=interval)
    return r.run(), t


# the meters' screens: the sample count each stops at (rmonitor's window
# holds 30, so 40 has scrolled; both in the middle of the run)
METERS = {'rmonitor': (40, 'paragraph_13_rmonitor_load16.png'), 'pmeter': (32, 'paragraph_14_pmeter_load16.png'),
          'amonitor': (30, 'paragraph_15_amonitor_load16.png')}


def meter_png(kind):
    import windev
    r, _t = meter(kind, METERS[kind][0])
    return windev.png_bytes(windev.device(r.m).frame)


def main(argv):
    def opt(name):
        return argv[argv.index(name) + 1] if name in argv else None
    if argv[:1] == ['screens']:
        for drive, (_f, _t, names) in DRIVES.items():
            shots = dict(run(drive)[1].shots)
            for label, name in names.items():
                with open(os.path.join(A.SCREENS, name), 'wb') as f:
                    f.write(shots[label])
        for kind, (_n, name) in METERS.items():
            with open(os.path.join(A.SCREENS, name), 'wb') as f:
                f.write(meter_png(kind))
        return 0
    if len(argv) < 2 or argv[0] not in ('live', 'replay') or argv[1] not in DRIVES:
        print(__doc__)
        return 2
    result, psi, left = run(argv[1], int(argv[2]) if argv[0] == 'live' else None, opt('--record'))
    print('given %s' % ', '.join(g[1] for g in result['given']))
    print('left %r, exchanges left %d, ended %r, stop %s' % (result['left'], len(left), result['ended'], result['stop']))
    if opt('--shots'):
        print('\n'.join(psi.write_shots(opt('--shots'))))
    return 1 if result['left'] or left or result['ended'] else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
