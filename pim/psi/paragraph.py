"""WIP"""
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

ADDS = {
    'basic_window': """
:get_label_font(W, F) :- F = W!label_font;
:resign_window(_);
:input_data(W, D) :- :put(W!buffer, {W, D, 0, 0, 0});
""",
    'as_graphics': """
:restore_image(W, S, X, Y, Wd, Ht) :- :get_label_height(W, L), Y < L, !, K = L - Y,
        N = (Wd + 15) / 16, words(N * (Ht - K), M), words(N * K, P), words(Ht - K, H1),
        substring(S, P, M, S1), kept(W, [image, S1, X, 0, Wd, H1]);
:restore_image(W, S, X, Y, Wd, Ht) :- :get_label_height(W, L), kept(W, [image, S, X, Y - L, Wd, Ht]);
""",
    'as_mouse_input': """
:read(W, Source, Data, Click, X, Y) :-
        W!click_read := yes,
        :get(W!buffer, {S0, D0, C0, X0, Y0}),
        W!click_read := no,
        Source = S0, Data = D0, Click = C0, X = X0, Y = Y0;
""",
}
EDITS = {'basic_window': [('label_height(W, H) :- font_cell(W!label_font, _, _, Ch), H = Ch + 4;', 'label_height(_, 24);'),
                          ('        :select_window(#coordinator, W);\n', '        #coordinator!showing := 1, :select_window(#coordinator, W), #coordinator!showing := 0;\n')],
         'coordinator': [('attribute items := [], menu', 'attribute showing := 0, items := [], menu'),
                         ('        :has_been_selected(W),\n', '        told(Class, W),\n'),
                         ('\ndeselect(S) :- :deselect_window(S);',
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


def item(name):
    x, y = ITEMS[name]
    return ['click', 'l', SELECTOR[0] + x, SELECTOR[1] + y]


def drive(goal='profile_node(main:main).', views=('what_when',)):
    out = [(['pimos'] + list(COMPILE), None, 'compile', ''),
           (['pimos', goal], None, 'goal', ''),
           (['pimos', 'paragraph.'], None, 'paragraph', '')]
    for v in views:
        if v != 'what_when':
            out.append((item(v), None, 'choose_' + v, ''))
        out.append((item('do_it'), None, 'do_' + v, ''))
    return out
