#!/usr/bin/env python3
"""Scripted drives of MENDELS's bind phase, to find what the PSI side is
missing (the owner, 2026-11-28: "quickcheck style drives to exercise the
system and figure out what we need to implement").  OURS: every drive,
net and click sequence here is OURS input; the actions are the items the
held code's menus offer.

    python3 -I psi/mendels_drive.py net                  the fixed net drive (NET)
    python3 -I psi/mendels_drive.py random SEED [N]      one generated drive
    python3 -I psi/mendels_drive.py census FIRST COUNT [N] [--shrink]
        COUNT seeds from FIRST: the stops, ranked by the seeds that hit
        them, each with its shortest (shrunk) action sequence

A drive starts where the scripted run stops (mendels.TOP_PICKS: the Top
Menu's `bind`, then the graphic editor's `create`, the `create` menu open;
psi/readme/mendels_title.md "The graphic editor's create") and gives one ACTION at each
moment both sides are idle (mendels.PsiSide's source).  PIMOS is the tape's
to its end, then sends nothing (mendels.replay lenient).  An ACTION:

    ('top', ITEM)       a left click on the Top Menu's ITEM (TOP_ITEMS)
    ('bind', ITEM)      a left click on the graphic editor's title's ITEM
                        (BIND_ITEMS, the BIND line)
    ('popup', K)        a left click on item K (0 the first) of the pop-up
                        menu last opened by a click: the stand-in's
                        temporary_menu opens at the mouse (standin/
                        temporary_menu.esp), its title strip then rows of
                        16 dots (OBSERVED on the `create` menu, (569, 50):
                        item K's row centred at y + 28 + 16 K)
    ('type', TEXT)      TEXT and RETURN typed (to the selected window, the
                        base: its inferiors share its buffer)
    ('graphic', X, Y)   a left click at (X, Y) in the graphic editor's
                        pane (GRAPHIC: its rectangle, OBSERVED)
    ('move', X, Y)      the mouse moved to (X, Y), no button (fixed
                        sequences only: generated() does not make it, so
                        the seeds' drives are those of 2026-11-28)
    ('library', K)      a left click on row K (0 the first) of the parts
                        library pane (LIBRARY: lib_win.esp's title-style
                        rows, one object each, 16 dots apart; row K at
                        (60, 293 + 16 K), OBSERVED on mendels_create.png:
                        example1, example2, example3).  Fixed sequences
                        only, as `move` (2026-12-01)
    ('tsl', K)          a left click on row K (0 the first) of the TSL
                        window's pane, the one under its title (`TSL clear
                        save doit exit`; manual.j:146-151, "こちらはドメイン
                        の設定部", tsl_input.esp's domain window): row K at
                        (60, 539 + 16 K), the library's layout 246 dots
                        lower, OBSERVED on mendels_tsl.png (`** empty **`).
                        Fixed sequences only, as `library` (2026-12-02)
    ('extern', K)       a left click on row K (0 the first) of the EXTERN
                        window's pane (the external I/O window, manual.j
                        :271-273; EXTERN_ROW0).  Fixed sequences only, as
                        `library` (the port step, 2026-12-04)
    ('externtitle', ITEM)  a left click on the EXTERN window's title's
                        ITEM (EXTERN_TITLE_ITEMS: attribute, exit).  Fixed
                        sequences only (the port step, 2026-12-04)
    ('click', X, Y)     a left click at (X, Y) anywhere on the screen: a
                        PIMOS window made on the PSI (the external port's
                        window, the shell), to select it for the keys.
                        Fixed sequences only (the port step, 2026-12-04)
    ('tsltitle', ITEM)  a left click on the TSL window's title's ITEM
                        (TSL_TITLE_ITEMS: undo, clear, save, doit, exit;
                        mendel_win.esp create_tsl_title/6).  Fixed
                        sequences only, as `library` (the doit step,
                        2026-12-02)

The places are the as_menu stand-in's layout (mendels.py TOP_MENU_BIND_AT,
BIND_CREATE_AT: each column its longest item plus one cell each side, the
11-dot test_11 cell), OBSERVED on the frames.

The outcome of a drive (outcome()): the stop's signature, its cause and
detail with process and variable numbers dropped; for a run where every
process waits, the held predicate MENDELS's ESP device process waits in.
A generated drive is shrunk (shrink()) to the shortest sequence with the
same signature: the actions after the stop dropped, then each action
dropped while the signature holds (greedy, one pass to a fixed point).
"""
import os
import random
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import fep_bridge as FB  # noqa: E402
import kl0 as K  # noqa: E402
import mendels  # noqa: E402

TAPE = os.path.join(HERE, 'mendels_tapes', 'doc.json')
# the execute step's live recording (psi/readme/mendels_drives.md "The
# execute step"): PIMOS from PROMPT.pkl on mendels.row_for('execute') with
# test_mendels_drive.SIM and a budget (2026-12-03); the route's typed
# adapter line makes it differ from doc.json from exchange 18 on
EXECUTE_TAPE = os.path.join(HERE, 'mendels_tapes', 'execute.json')
# the port step's live recording (psi/readme/mendels_execute_plan.md "The
# port net"): PIMOS from PROMPT.pkl on the execute route with
# test_mendels_drive.PORT and a budget of 100,000,000 (not reached: the
# net ends at 18,037,463)
PORT_TAPE = os.path.join(HERE, 'mendels_tapes', 'port.json')
# the TSL-edges step's live recording (psi/readme/mendels_drives.md "The
# TSL edges"): PIMOS from PROMPT.pkl on the doc route with
# test_mendels_drive.EDGES (an OURS domain naming the method t1); the same
# as doc.json to the tableau, then the tableau's edges differ
EDGES_TAPE = os.path.join(HERE, 'mendels_tapes', 'tsl.json')
# the TSL [7] mdl and [8] save step's live recording (psi/readme/
# mendels_drives.md "TSL [7] mdl and [8] save"): PIMOS from PROMPT.pkl on
# the doc route with test_mendels_drive.SAVE; tsl.json's 253 exchanges,
# then 5 empty ones (PIMOS is not asked again)
SAVE_TAPE = os.path.join(HERE, 'mendels_tapes', 'tsl_save.json')
# the constraint step's live recording (psi/readme/mendels_drives.md "The
# TSL formula, proved and run", 2026-12-27): PIMOS from PROMPT.pkl on the
# execute route with test_mendels_drive.CONSTRAIN and a budget (example1's
# net never ends by itself)
CONSTRAIN_TAPE = os.path.join(HERE, 'mendels_tapes', 'constrain.json')
# the data phase's list format (same page, "The list format"): the execute
# route with test_mendels_drive.LIST; the net ends by itself
LIST_TAPE = os.path.join(HERE, 'mendels_tapes', 'list.json')

# the Top Menu's items' centres (mendel_win.esp create_phase_window/6,
# :522-539; inside (338, 22), 16 high)
TOP_ITEMS = {'bind': (491, 29), 'tsl': (585, 29), 'data': (679, 29), 'execute': (794, 29),
             'utility': (926, 29), 'exit': (1042, 29)}
# the BIND line's items' centres (make_bind_items(normal, ...),
# mendel_win.esp:591-603; inside (338, 42), 16 high)
BIND_ITEMS = {'clear': (453, 50), 'create': (569, 50), 'flash': (684, 50), 'garnet': (800, 50),
              'utility': (926, 50), 'exit': (1042, 50)}
# the graphic editor's pane below its title strips (x 340-1275, y
# 84-750), OBSERVED on mendels_create.png
GRAPHIC = (340, 84, 1275, 750)
# the parts library pane's first row (x 2-336, rows from y 293, 16 apart),
# OBSERVED on mendels_create.png: example1, example2, example3
LIBRARY_ROW0 = (60, 293)
# the TSL window's (domain) pane's first row, OBSERVED on mendels_tsl.png
TSL_ROW0 = (60, 539)
# the TSL window's title items' centres (mendel_win.esp create_tsl_title/6,
# :456-467: TSL (undo), clear, save, doit, exit), OBSERVED on
# mendels_tsl.png (the strip at y 512-528)
TSL_TITLE_ITEMS = {'undo': (30, 520), 'clear': (96, 520), 'save': (168, 520),
                   'doit': (235, 520), 'exit': (300, 520)}
# the EXTERN window's pane, the external I/O window of manual.j:271-273
# (§4 (4) [2] 外部入出力ウィンドウ; extern.esp e_i_w_controler's `port`
# window): row K at (60, 48 + 16 K), the library's layout at the top of the
# screen, OBSERVED on mendels_port_data.png (`in!`).  Its title's items
# (EXTERN attribute exit; extern.esp data_set_phase/2 port_title), OBSERVED
# on the same frame (the strip at y 21-37)
EXTERN_ROW0 = (60, 48)
EXTERN_TITLE_ITEMS = {'attribute': (207, 29), 'exit': (300, 29)}
# the names typed (OURS)
NAMES = ['p1', 'p2', 's1', 'm1', 'in!', 'out?', '']
POPUP_ROWS = 6          # the most items a bind title menu has (bind_win.esp:9-82)


def events(action, last_click):
    """the coordinator's script events for ACTION, and the click's place"""
    kind = action[0]
    if kind == 'top':
        x, y = TOP_ITEMS[action[1]]
    elif kind == 'bind':
        x, y = BIND_ITEMS[action[1]]
    elif kind == 'popup':
        cx, cy = last_click
        x, y = cx + 20, cy + 28 + 16 * action[1]
    elif kind == 'graphic':
        x, y = action[1], action[2]
    elif kind == 'library':
        x, y = LIBRARY_ROW0[0], LIBRARY_ROW0[1] + 16 * action[1]
    elif kind == 'tsl':
        x, y = TSL_ROW0[0], TSL_ROW0[1] + 16 * action[1]
    elif kind == 'tsltitle':
        x, y = TSL_TITLE_ITEMS[action[1]]
    elif kind == 'extern':
        x, y = EXTERN_ROW0[0], EXTERN_ROW0[1] + 16 * action[1]
    elif kind == 'externtitle':
        x, y = EXTERN_TITLE_ITEMS[action[1]]
    elif kind == 'click':
        x, y = action[1], action[2]
    elif kind == 'type':
        return FB.key_script(action[1]), last_click
    elif kind == 'move':
        return [['move', action[1], action[2]]], last_click
    else:
        raise ValueError('an action %r' % (action,))
    return [['mouse', 'l', x, y]], (x, y)


class Drive:
    """ACTIONS given one at each idle moment after the scripted picks"""

    def __init__(self, actions):
        self.actions = list(actions)
        self.given = 0
        self.last_click = mendels.BIND_CREATE_AT

    def source(self):
        if self.given >= len(self.actions):
            return None
        evs, self.last_click = events(self.actions[self.given], self.last_click)
        self.given += 1
        return [FB.event(e) for e in evs]


_NUM = re.compile(r'_G\d+|#\d+|0x[0-9a-f]+')


def signature(stop, psi):
    """a stop's signature (see the head), with the texts gett/2 could not
    read on the way, if any (mendels_simpos: gett/2 fails on them, so a
    reader gap would otherwise end as an ordinary wait)"""
    sig = _signature(stop, psi)
    unread = getattr(psi.m, 'unread', None) if psi is not None else None
    if unread:
        sig += ' [gett/2 failed on %s]' % ', '.join(repr(t) for t, _why in unread)
    return sig


def _signature(stop, psi):
    if stop is None:
        return 'ended'
    detail = _NUM.sub('_', str(stop.detail))
    if stop.cause == 'would suspend' and detail.startswith('polls'):
        # a process gives way in a poll and no input comes (kl0.py
        # process_give_way): the MENDELS frames it polls in
        own = [x for x in mendels.chain(psi.m.registers())
               if isinstance(x, str) and x.startswith('mendel##')]
        return 'polls: %s' % ' < '.join(list(dict.fromkeys(own))[:4])
    if stop.cause == 'would suspend':
        for c in mendels.waiting_chains(psi.m):
            own = [x for x in c if isinstance(x, str) and x.startswith('mendel##')]
            if 'mendel##mendel_main' in own:
                return 'waits: %s' % ' < '.join(dict.fromkeys(own[:4]))
        return 'waits: %s' % detail
    return '%s: %s' % (stop.cause, detail)


def run(actions, tape=None, blinks=None):
    """-> (signature, actions given, psi).  TAPE: the tape PIMOS is played
    from, TAPE (doc.json) by default; EXECUTE_TAPE for the execute step's
    live recording (2026-12-02).  BLINKS: mendels.watch_blinks on, its
    first BLINKS frames kept as PNG (psi.blinks; the simulation step)"""
    d = Drive(actions)
    try:
        stop, psi, _left = mendels.replay(tape or TAPE, lenient=True, source=d.source, blinks=blinks)
    except K.Refusal as e:          # a refusal outside the PSI's run
        return '%s: %s' % (e.cause, _NUM.sub('_', str(e.detail))), d.given, None
    except Exception as e:          # a stand-in or tool fault: also a finding
        return 'crash: %s: %s' % (type(e).__name__, _NUM.sub('_', str(e))[:200]), d.given, None
    return signature(stop, psi), d.given, psi


def generated(seed, n=8):
    """a generated drive: N actions from SEED (random.Random, so the same
    seed gives the same drive on every platform)"""
    r = random.Random(seed)
    out = []
    for _ in range(n):
        k = r.choice(['top', 'bind', 'bind', 'popup', 'popup', 'type', 'graphic', 'graphic'])
        if k == 'top':
            out.append(('top', r.choice(sorted(TOP_ITEMS))))
        elif k == 'bind':
            out.append(('bind', r.choice(sorted(BIND_ITEMS))))
        elif k == 'popup':
            out.append(('popup', r.randrange(POPUP_ROWS)))
        elif k == 'type':
            out.append(('type', r.choice(NAMES)))
        else:
            x0, y0, x1, y1 = GRAPHIC
            out.append(('graphic', r.randrange(x0, x1), r.randrange(y0, y1)))
    return out


def shrink(actions, sig=None, given=None):
    """the shortest sequence (greedy) with the same signature"""
    if sig is None:
        sig, given, _psi = run(actions)
    acts = list(actions[:given])
    changed = True
    while changed:
        changed = False
        for i in range(len(acts)):
            trial = acts[:i] + acts[i + 1:]
            s, g, _p = run(trial)
            if s == sig:
                acts = trial[:g]
                changed = True
                break
    return acts


# The fixed net (OURS): an internal port p1 and a state s1, each made as
# manual.j section 5 says ("[1] 図形エディタのcreateを★し，portを★ [2]
# システムウィンドウで名前を入力 [3] 図形エディタ内の位置を決める", :338-340;
# state :346-348), the create menu already open (TOP_PICKS)
NET = [('popup', 2), ('type', 'p1'), ('graphic', 600, 300),
       ('bind', 'create'), ('popup', 5), ('type', 's1'), ('graphic', 800, 300)]


def census(first, count, n=8, do_shrink=False):
    """{signature: [seeds]} and the shortest sequence of each"""
    hits, shortest = {}, {}
    for seed in range(first, first + count):
        acts = generated(seed, n)
        sig, given, _psi = run(acts)
        hits.setdefault(sig, []).append(seed)
        cand = acts[:given]
        if do_shrink and not sig.startswith('waits'):
            cand = shrink(acts, sig, given)
        if sig not in shortest or len(cand) < len(shortest[sig]):
            shortest[sig] = cand
    return hits, shortest


def main(argv):
    if argv[1:2] == ['net']:
        sig, given, _psi = run(NET)
        print('net: %s (%d of %d actions given)' % (sig, given, len(NET)))
        return 0
    if argv[1:2] == ['random'] and len(argv) >= 3:
        acts = generated(int(argv[2]), int(argv[3]) if len(argv) > 3 else 8)
        sig, given, _psi = run(acts)
        print('seed %s: %s\n  given %d: %r' % (argv[2], sig, given, acts[:given]))
        return 0
    if argv[1:2] == ['census'] and len(argv) >= 4:
        n = int(argv[4]) if len(argv) > 4 and argv[4].isdigit() else 8
        hits, shortest = census(int(argv[2]), int(argv[3]), n, '--shrink' in argv)
        for sig, seeds in sorted(hits.items(), key=lambda kv: (-len(kv[1]), kv[0])):
            print('%3d seeds  %s\n           first %d; shortest %r' % (
                len(seeds), sig, seeds[0], shortest[sig]))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv))
