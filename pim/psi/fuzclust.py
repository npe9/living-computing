#!/usr/bin/env python3
"""GRAPE and its fuzzy clustering tool (IFS No.29, `solver-prover/simpos/
fuzclust.tar.Z`, Fujitsu IIAS 1992): an ESP application for SIMPOS alone
(docs/apps_plan.md §4), run on kl0 with the SIMPOS stand-ins.  OURS.

    python3 -I psi/fuzclust.py compile
        every source under src/ (INSTALL 2.2 "Catalogue> *.*"), compiled by
        psi/espc.py into the package `user` (install/login.com's
        `package :- user`); the dropped, failed and refused items listed
    python3 -I psi/fuzclust.py run [--upto STAGE] [--png DIR] [--report]
        README 5: "GRAPE system" clicked in the system menu, then the
        session (SESSION below: the cordinator "me", the problem menu's
        新規, a problem typed, 参加者決定 単数 and 実行) to the first
        send to the empty party (the OURS loopback refuses it);
        --route self: 複数, this node's own item and 実行 (SELF below),
        through the loopback datagrams to the participant's window;
        prints where it stopped (--report: one JSON line, for
        psi/test_fuzclust.py; --png DIR: a screen per stage, the self
        route's own from fuzclust_7)

The installation (INSTALL 2, HELD):
  2.1 the fonts and icons of install/ copied to >sys>font and >sys>icon
     (grape.font, grape_16.font, grape_28.font, grape.icon: HELD files,
     placed as INSTALL says; each .font converted to the device's f822
     layout, f822_of below, OURS: the records and dots the held file's);
  2.2 every file under src/ catalogued: here espc compiles them and the
     classes are put in the machine's library before login (OURS, as
     psi/disc.py).  The sources have no .esp name (.grape, .graph, .comp,
     .clu, ...): each is ESP (every one opens with `class` after its
     comments; psi/esp_census.py reads them by content too);
  2.3 the TCP/IP ports: not done (no network here); GRAPE's datagrams
     (ndatagram, sdatagram) go through an OURS loopback on this PSI
     (psi/standin/sdatagram.esp; owner decision 2026-12-09, option (b));
  2.4 the menu item `{ "GRAPE system", grape_system }` (HELD,
     install/login.com) added at the end of the menu's second column
     (OURS place), and install/login.com's define `"me" := [ "user:grape"
     ]` after the held last define (HELD line, OURS place).

Third-party files: the archive (docs/nonlocal/ifs/solver-prover/simpos/
fuzclust.tar.Z) is read in memory only; nothing from it is written to the
repository.
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'tools'))
sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pimm'))
sys.path.insert(0, os.path.join(HERE, '..', 'asm'))

ARCHIVE = 'solver-prover/simpos/fuzclust.tar.Z'
PACKAGE = 'user'                                   # install/login.com (HELD)
SRC = 'fuzclust/src/'
DEFINE = '"me"    := [ "user:grape" ]'             # install/login.com (HELD)
MENU_ITEM = '{ "GRAPE system", grape_system }'     # INSTALL 2.4 (HELD)
FONTS = ('grape.font', 'grape_16.font', 'grape_28.font')
T0 = time.time()


def say(text):
    print('%6.0fs %s' % (time.time() - T0, text), file=sys.stderr, flush=True)


_FILES = None


def archive():
    """{member: bytes} of the held archive, read in memory"""
    global _FILES
    if _FILES is None:
        import ifs_sweep as X
        _FILES = dict(X.archive(ARCHIVE))
    return _FILES


def text(member):
    import espc
    return espc.esplex.decode(archive()[member])[0].replace('\x00', '')


def sources():
    """the files under src/, in directory order (Catalogue> *.*)"""
    return sorted(n for n in archive() if n.startswith(SRC) and not n.endswith('/'))


_COMPILED = None


def compile_package():
    """-> (templates, report)"""
    global _COMPILED
    if _COMPILED is None:
        import espc
        rep = dict(dropped=[], failed={}, refused=[], replaced=[])
        defs = []
        for name in sources():
            d, nerr = espc.parse_text(text(name), name)
            for line in espc.source_refusals(d, name):
                rep['dropped'].append('%s: %s' % (name, line))
            if nerr and not any(x.startswith(name) for x in rep['dropped']):
                rep['dropped'].append('%s: %d items not parsed' % (name, nerr))
            defs += d
        last = {}
        for i, d in enumerate(defs):
            if d['kw'] == 'class':
                if d['name'] in last:
                    rep['replaced'].append('%s##%s' % (PACKAGE, d['name']))
                last[d['name']] = i
        defs = [d for i, d in enumerate(defs) if d['kw'] != 'class' or last[d['name']] == i]
        ts, failed = espc.compile_classes(defs, PACKAGE)
        rep['failed'].update({'%s##%s' % (PACKAGE, c): str(e) for c, e in failed.items()})
        rep['refused'] += [(x.id, k, why, str(det)) for x in ts for k, why, det in x.refusals]
        _COMPILED = ts, rep
    return _COMPILED


def login_com_text(held):
    """this session's login.com: install/login.com's define after the held
    last one, its GRAPE item after the second column's last (OURS places)"""
    last = '"pimos" := [ ">sys>csp>PIMOS.DIR"]'
    anchor = '{"(Pseudo)Multi-PSI Installer",user##multi_psi_installer}'
    assert held.count(last) == 1, 'login.com: the last define moved'
    assert held.count(anchor) == 1, 'login.com: the second column\'s last item moved'
    held = held.replace(last, last + ',\n        ' + DEFINE)
    return held.replace(anchor, anchor + ',\n           ' + MENU_ITEM)


def f822_of(data):
    """The held 32-bit .font DATA (GRAPE's grape*.font; its layout as
    psi/kanji_font.py grape_glyphs decodes it, gap G9: 16 header words,
    w0/w3 strip A's rows and width, w9/w6 strip B's, w10/w8 strip C's;
    8-word records (code, x, y, w, h, bias, 0, 0), codes ascending; the
    strips, x counted across them) as an f822 font for the device model
    (winfb.Font).  OURS: a conversion of the layout only; the records and
    every glyph dot are the held file's.  The strips are stacked one band
    under another in the one f822 bitmap; a strip cut short in the file
    (grape_16's C) is padded with zeros.  Header words 1-3 and 13-16:
    the tallest glyph, the widest, bias 0 (OURS, as kanji_font.build's
    cell words)."""
    import struct
    w = struct.unpack('>%dI' % (len(data) // 4), data)
    recs, i, last = [], 16, -1
    while i + 8 <= len(w) and w[i] <= 0xffff and w[i] > last:
        recs.append(list(w[i:i + 8]))
        last = w[i]
        i += 8
    off, strips, band = i * 4, [], 0
    for xs, wid, h in ((0, w[3], w[0]), (w[3], w[6], w[9]), (w[3] + w[6], w[8], w[10])):
        stride = (wid + 15) // 16 * 2
        strips.append((xs, wid, h, off, stride, band))
        off += h * stride
        band += h
    width = max(1, max(st[1] for st in strips))
    wpr = (width + 15) // 16
    height = band
    rows = []
    for xs, wid, h, o, stride, _b in strips:
        for j in range(h):
            chunk = data[o + j * stride:o + (j + 1) * stride].ljust(stride, b'\0')
            v = int.from_bytes(chunk, 'big') if chunk else 0
            rows.append(v << (wpr * 16 - stride * 8))
    out = []
    for code, x, y, gw, gh, bias, _z0, _z1 in recs:
        for xs, wid, h, o, stride, b in strips:
            if xs <= x < xs + wid:
                out.append([code, x - xs, y + b, gw, gh, bias, 0, 0])
                break
    tall = max([r[4] for r in out] or [1])
    wide = max([r[3] for r in out] or [1])
    head = [0xf822, tall, tall, tall, len(out), width, height] + [0] * 6 + \
        [wide, tall, 0, wide] + [0] * 4
    bitmap = []
    for v in rows:
        bitmap += [(v >> (16 * (wpr - 1 - k))) & 0xffff for k in range(wpr)]
    words = head + [x for r in out for x in r] + bitmap
    return struct.pack('>%dH' % len(words), *words)


def place_font(m, name, data):
    """NAME placed in >sys>font with the bytes DATA, version 1 (INSTALL 2.1,
    HELD placement; the way psi/kanji_font.py install places its file)"""
    import kl0 as K
    import simpos_fs as FS
    import kanji_font as KF
    path = FS.FONT + '>' + name
    FS.PLACED[path] = data
    d = m.get_slot(K.ClassRef('simpos##directory'), 'root')
    for part in FS.FONT.strip('>').split('>'):
        d = dict(KF._entries(m, d))[part]
    if name in dict(KF._entries(m, d)):
        return
    f = K.make_instance(m, 'simpos##binary_file')
    m.set_slot(f, 'name', K.Str(name))
    m.set_slot(f, 'version', 1)
    m.set_slot(f, 'size', len(data))
    m.set_slot(f, 'full_name', K.Str('%s.%d' % (path, 1)))
    m.set_slot(f, 'directory', d)
    m.set_slot(d, 'entries', K.Cons(K.Vec([K.Str(name), f]), m.get_slot(d, 'entries')))


def install(m):
    """INSTALL 2 on machine M"""
    import chal
    import mendels
    import simpos_fs as FS
    import txtstrct
    ts, rep = compile_package()
    if not hasattr(m, 'catalogue'):
        m.catalogue = {}
    for t in ts:
        m.lib.add(t)
        m.catalogue[t.id] = dict(text=None, file=None, version=None, object=True)
    f = chal.file_entry(m, 'login.com')
    chal.set_text(m, f, login_com_text(FS.text_of(m.get_slot(f, 'contents').codes())))
    mendels.install_fonts(m)
    for name in FONTS:
        place_font(m, name, f822_of(archive()['fuzclust/install/' + name]))


# ---------------------------------------------------------------- the session
SYSTEM_MENU = (640, 560)
POS = {                         # MEASURED on the drawn screens (--png)
    'grape_item': (977, 637),
}
SESSION = [('me', ['click l 424 328', 'quiet', 'click l 424 328', 'quiet']),  # the cordinator menu's "me": select, then pick (OURS)
           ('new', ['click l 434 432', 'quiet', 'click l 434 432', 'quiet']),  # the problem menu's 新規 (new)
           ('problem', ['click l 700 450', 'quiet', ('text', 'lunch'), 'key enter', 'quiet']),  # a problem (OURS text)
           ('single', ['click l 434 450', 'quiet', 'click l 434 504', 'quiet'])]  # 参加者決定 (selected already): 単数 (single), 実行 (do_it)
# The one-PSI route the held code gives a party (2026-12-10): 複数 (multi),
# then in the participant menu this node's own item (decide_par.ctl
# set_menu_user/4's [] clause) and 実行 (do_it).  OURS clicks.
SELF = SESSION[:3] + [
    ('multi', ['click l 434 432', 'quiet', 'click l 434 504', 'quiet']),  # 複数 (multi), 実行
    ('own', ['click l 440 503', 'quiet']),       # the participant menu's "psi :" (on)
    ('do_it', ['click l 434 450', 'quiet']),     # its 実行 (do_it)
    ('object', ['click l 500 800', 'quiet', ('text', 'rice'), 'key enter', 'quiet']),  # the input window: an object (OURS text)
    # the message window names `end` (dispmsg.grape:21, HELD screen text);
    # get_obj.grape:62-65 then asks 以上でよろしいですか? (yes/no) (HELD)
    ('end', ['click l 500 800', 'quiet', ('text', 'end'), 'key enter', 'quiet']),
    ('yes', ['click l 500 800', 'quiet', ('text', 'yes'), 'key enter', 'quiet']),
    # the confirm menu's next state (cliant.grape:219-235, HELD menus):
    # クラスタリング, then the clustering menu's 類以度クラスタリング
    # (fuzzy) and the range menu's いいえ (no: fuzzy_clustering(20),
    # cliant.grape:245-266).  OURS clicks
    ('cluster', ['click l 575 270', 'quiet']),
    ('fuzzy', ['click l 575 270', 'quiet']),
    ('range', ['click l 630 288', 'quiet']),
]
ROUTES = {'single': SESSION, 'self': SELF}


def script(upto=None, route='single'):
    """[(stage, lines)] of the session (simpos_live script lines)"""
    out = [('menu', ['click r %d %d' % SYSTEM_MENU, 'click r %d %d' % SYSTEM_MENU, 'quiet']),
           ('grape', ['click l %d %d' % POS['grape_item'], 'quiet'])] + ROUTES[route]
    if upto:
        names = [n for n, _ in out]
        if upto in names:
            out = out[:names.index(upto) + 1]
    return out


def run(upto=None, route='single'):
    """Run the session (disc.run's form) by ROUTE (ROUTES).  -> (session,
    stop, {stage: frame rows})"""
    import simpos_live as SL
    import tutorial
    events, t, pos, marks = [], 0, None, []
    for name, lines in script(upto, route):
        ev, t, pos = tutorial.compile_lines(lines, t, pos)
        events += ev
        marks.append((len(events), name))
    inp = SL.Input()
    sess = SL.Session(SL.Screen(None))
    install(sess.m)
    frames = {}
    pending = list(marks)
    state = {'i': 0}

    def next_batch():
        while pending and pending[0][0] <= state['i']:
            name = pending.pop(0)[1]
            frames[name] = list(sess.dev.frame.rows)
            say('stage %s' % name)
        while state['i'] < len(events):
            ev = events[state['i']]
            state['i'] += 1
            if ev[1] == 'Q':
                return inp.quiet(ev[0])
            inp.take(ev)
        while pending:
            frames[pending.pop(0)[1]] = list(sess.dev.frame.rows)
        return None
    stop = sess.run(next_batch)
    while pending:
        frames[pending.pop(0)[1]] = list(sess.dev.frame.rows)
    return sess, stop, frames


def loopback_ports(m):
    """the addresses with a mailbox in the OURS loopback (psi/standin/
    sdatagram.esp), the first opened first"""
    import kl0 as K
    try:
        t = m.get_slot(K.ClassRef('simpos##sdatagram'), 'mailboxes')
    except Exception:
        return []
    out = []
    while isinstance(t, K.Cons):
        a = K.deref(t.args[0])
        out.append(a.text if isinstance(a, K.Str) else str(a))
        t = K.deref(K.deref(t.args[1]).args[1])
    return out[::-1]


def where(sess):
    import disc
    return disc.where(sess)


def main(argv):
    if argv and argv[0] == 'run':
        import tutorial
        upto = argv[argv.index('--upto') + 1] if '--upto' in argv else None
        route = argv[argv.index('--route') + 1] if '--route' in argv else 'single'
        sess, stop, frames = run(upto, route)
        print('stop:', stop)
        if '--report' in argv:
            import json
            # the dots set on each stage's screen (the screens' drawn content)
            dots = {k: sum(bin(v).count('1') for v in rows) for k, rows in frames.items()}
            r = dict(stages=list(frames), where=where(sess), dots=dots,
                     ports=loopback_ports(sess.m))
            print('report: ' + json.dumps(r, ensure_ascii=False))
            return 0
        for w in where(sess)[:8]:
            print('  at', w)
        if '--png' in argv:
            out = argv[argv.index('--png') + 1]
            os.makedirs(out, exist_ok=True)
            # the single route's screens are 1-6; the self route's own
            # stages follow them, from 7 (its first five are the same)
            names = list(frames)
            own = names if route == 'single' else [n for n in names if n not in dict(script(None, 'single'))]
            first = 1 if route == 'single' else 7
            for i, name in enumerate(own):
                tutorial.png(frames[name], os.path.join(out, 'fuzclust_%d_%s.png' % (first + i, name)))
        return 0
    if argv and argv[0] == 'compile':
        ts, rep = compile_package()
        print('%d classes, %d dropped, %d failed, %d refused, %d replaced' % (
            len(ts), len(rep['dropped']), len(rep['failed']), len(rep['refused']),
            len(rep['replaced'])))
        for k in ('dropped', 'replaced'):
            for x in rep[k]:
                print(k, x)
        for c, e in rep['failed'].items():
            print('failed', c, e)
        for r in rep['refused']:
            print('refused', *r)
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
