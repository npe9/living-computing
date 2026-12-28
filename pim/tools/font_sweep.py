#!/usr/bin/env python3
"""The font sweep (2026-12-12, OURS): find every no-glyph box on a screen.

agent_rules.md "Fonts: greatest fidelity, no boxes" (owner, 2026-12-12):
a glyph drawn as a box is a defect.  Two detectors, one for the screens
already drawn and one for runs:

  * `scan`: every PNG given (default: all of docs/simpos/screens/) is
    searched dot by dot for each font's missing-glyph box (the 0xffff
    record of test_11.font, HELD, and of psi/fonts/kanji_16.font, OURS),
    drawn plain or inverted, at any position.  One line a screen that
    holds one: `<png> <font> <count> <x,y ...>`.  The boxes are found by
    exact match of the whole glyph cell (test_11's box holds a `?`;
    kanji_16's is a bare 16 x 16 frame).
  * `run`: the run-time counter.  psi/winfb.py Frame.glyph counts every
    MISSING draw (a code the font lacks) in winfb.MISSING_DRAWS, and with
    WINFB_MISSING_LOG=PATH appends `<app> <font> <code> <x> <y> <surface>`
    a draw.  `run LOG -- CMD ...` runs one driver with the log set and
    WINFB_APP named after the driver, then prints the table
    (app, font, code, char, count) of what it drew.
  * `table LOG`: that table for a log already written.

    python3 -I tools/font_sweep.py scan [PNG ...]
    python3 -I tools/font_sweep.py run LOG APP -- python3 -I psi/knov.py run --png DIR
    python3 -I tools/font_sweep.py table LOG
    python3 -I tools/font_sweep.py check LOG     (run_tests.sh's PSI section)

`check LOG` passes when every line of LOG is allowed by ALLOW_RUNS below
(the boxes other agents own, and the tests that draw a missing code on
purpose) and fails, naming each other (app, font, code), otherwise.
run_tests.sh sets WINFB_MISSING_LOG for its PSI section and runs `check`
after it, so a box drawn by any PSI test, app route or screen fails the
suite.  `scan` with no arguments fails (exit 1) on a committed screen
holding a box beyond ALLOW_SCREENS.

The enforcement test is psi/test_font_sweep.py.
"""
import collections
import os
import struct
import subprocess
import sys
import zlib

PIM = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(PIM, 'psi'))
SCREENS = os.path.join(PIM, 'docs', 'simpos', 'screens')


# The boxes allowed, each with its owner and reason (2026-12-12).  An entry
# is an upper bound: once its owner removes the box, the entry is unused,
# never a failure.  (app substring, font, code): reason.  `app` is
# $WINFB_APP or the script's name (a suite test: test_NAME.py).
ALLOW_RUNS = {
    ('test_winfb', '*', '*'):
        'psi/test_winfb.py draws missing codes on purpose (status MISSING)',
    ('winfb.py', 'test_11.font', '*'):
        "psi/winfb.py's directed and random streams (bsv/run_win_tb.sh, QC_WIN): "
        "the box's reference run against the RTL, font 0 the box's ROM; "
        'MISSING is a status the RTL must match, on purpose',
    ('winlink', 'test_11.font', '*'):
        "tools/winlink.py (QC_WIN's RTL bench): its streams drive the box's own "
        'font 0 (bsv/WinFbBox.bsv ROM, test_11 only, no partner in hardware) and '
        'check the MISSING status against the RTL, on purpose',
    ('test_espc', 'test_11.font', 0x2f21):
        'test_espc test_win_pane: the 0xffff box for a missing code, on purpose',
    ('test_kanji_font', 'kanji_16.font', 0x2f21):
        'psi/test_kanji_font.py: row 0x2f, empty in JIS, MISSING on purpose',
    ('test_font_sweep', 'test_11.font', '*'):
        'psi/test_font_sweep.py: the counter and the box rule proven on codes no font holds',
}
# The default font's partner draws allowed: (app substring, drawing-class
# substring): reason.  The class is the log's last field (psi/windev.py
# callers: the stand-in drawing, then the first held caller).  A site whose
# held code names a font the stand-in drops is listed as such (psi/fonts/
# README.md "Open: fonts the held code names that a stand-in drops"); the
# others name no font, and the partner is the choice there.
NO_FONT = 'held code gives the window no font: the default font, so its partner'
STANDIN = 'a stand-in draws it, no held caller on the stack: the default font'
FONT_LOST = 'OPEN: held code names a font the stand-in drops (psi/fonts/README.md)'
FONT_13 = ('held code names #font_13, SIMPOS\'s default font (cbsdss b_tree.esp sax_tb_font: '
           'get_font(font_13, #font_13)), whose file is not held: the default font, so its partner')
RECON_FONT = 'a window RECONSTRUCTED-FROM-MANUAL whose manual names no font: the default font, so its partner'
ALLOW_PARTNER = {
    # the window clean-up milestone (2026-12-13): Utter's window_pane draws
    # (tt_renew_belief, inf_graph, converter, sancho_interface) write to
    # the debugger window, standard output, which no held code gives a font
    ('utter', 'window_pane<-tour##'): NO_FONT + " (Utter's traces in the debugger window)",
    ('utter', 'basic_window<-tour##'): FONT_LOST + " (Utter's Tour windows' labels: WIN.esp:91-92 set_font and set_label_font on pmacs_window; pmacs_window.esp follow-up)",
    ('cal_esp', 'as_menu<-contrainte##context_pane_window'): NO_FONT,
    ('icotext', 'basic_window<-ict4##'): FONT_LOST + ' (ICOTEXT ki_window family)',
    ('kwic_esp', 'as_output<-yourei_v2##inEditor'): NO_FONT + ' (KWIC inEditor1.esp:150-151: the keyword editor\'s input window, a pmacs_window given label_font(Font) and no font; integrate-3\'s search route)',
    ('kwic_esp', 'window_pane<-yourei_v2##'): NO_FONT + ' (KWIC dbDM.esp:27, dtCompiler.esp:29: a pmacs_window made with no font)',
    ('simpos_shell', 'simpos##menu_pane'): STANDIN + ' (the debugger menu)',
    ('test_font_sweep', 'None'): 'psi/test_font_sweep.py: the partner proven on purpose',
    ('test_kanji_font', ''): 'psi/test_kanji_font.py test_default_font_fallback: the ladder proven on purpose',
    ('kl1graph', 'window_pane<-user##pp_window_mnger'): NO_FONT + ' (｀ from b_8_14)',
    ('mendels', 'simpos##as_menu'): STANDIN + " (MENDELS's command bar)",
    ('mendels', 'simpos##menu_pane'): STANDIN + " (MENDELS's menus)",
    ('pmacs_kanji', 'simpos##window_pane'): STANDIN + " (Pmacs's converted text; Pmacs is lost, no font named)",
    ('test_simpos_disk', 'simpos##window_pane'): STANDIN + " (Pmacs on the placed sources, 2026-12-14: CHAL's ` (b_8_14 has no 0x212e) and a stand-in comment's § (0x2178) from the partner; Pmacs is lost, no font named)",
    ('pmacs_kanji', 'simpos##menu_pane'): STANDIN + " (Pmacs's KANAKAN menu, a stand-in's own)",
    ('test_whiteboard', 'simpos##window_pane'): STANDIN + " (the Mac clipboard's Japanese pasted into Pmacs from the whiteboard; Pmacs is lost, no font named)",
    # the host's keyboard layout (2026-12-14): yen, kana and kanji typed
    # (winview --text) into the debugger's listener, a stand-in naming no font
    ('simpos_live', 'simpos##window_pane'): STANDIN + " (the debugger's listener: typed yen, kana, kanji)",
    ('test_live', 'simpos##window_pane'): STANDIN + " (the debugger's listener: typed yen, kana, kanji)",
    # the Pmacs follow-ups (2026-12-14, docs/simpos/subsystems/pmacs.md §9.6)
    ('pmacs_followups', 'simpos##window_pane'): STANDIN + " (Pmacs's converted text, and the keyboard handler's taken kanji in the test's window made with no font)",
    # cloud/integrate-1 (2026-12-27): the sites its applications added
    ('cbcdss', 'as_output<-sax##sax_tb_browse_window'): FONT_13 + ' (CAR\'s tree browser, b_tree.esp:1245-1254: standard_io_window font(Font) of sax_tb_font)',
    ('cbcdss', 'window_pane<-sax##sax_tb_browse_window'): FONT_13 + ' (CAR\'s tree browser, b_tree.esp:1245-1254)',
    ('cbcdss', 'window_pane<-retriever##browse_window'): FONT_13 + " (CAR's retriever, br_win.esp:70-72: the world's font type, font_13 unless set)",
    ('helic2', 'window_pane<-legal##legal_outputWindow'): 'held code names tiny_7.font (LWindows.esp:61-66, the English demo), '
        "which holds no kana or kanji: tiny_7's own partner, kanji_7.font (Misaki; psi/fonts/README.md 'kanji_7.font')",
    # cloud/integrate-2 (2026-12-27): the sites its branches added
    ('gog_esp', 'window_pane<-cgs##se_main'): FONT_LOST + " (GOG's sound editor's title 効果音編集: KE_WINDOW.ESP:165-168 label_font(K28) on a standard_io_window, which the stand-in drops)",
    ('kl1graph', 'window_pane<-user##swindow'): NO_FONT + " (screen.esp: create(#swindow,[size(1280,944),title(\"Future Environment 92`\")]): the ` from b_8_14)",
    ('disk_image', 'simpos##window_pane'): STANDIN + ' (psi/test_disk_image.py)',
    ('tcpip', 'simpos##window_pane'): STANDIN + ' (the network stand-ins, docs/lia_net.md)',
    ('tcpip', 'basic_window<-user##talk_output'): RECON_FONT + ' (Talk\'s output window, psi/standin/talk_output.esp: a debugger_window, TM-401)',
    ('tcpip', 'basic_window<-user##my_superior_window'): STANDIN + ' (psi/standin/superior_window.esp\'s my_superior_window, no font named)',
    ('drawing', 'window_pane<-drawing##drawing_executive'): RECON_FONT + ' (the figure tool, TM-785; psi/readme/drawing.md)',
    ('semacs', 'menu_pane<-user##semacs_tree_window'): RECON_FONT + " (SEMACS's tree window's confirm menu, TM-784; psi/semacs/treewin.esp)",
    ('pmacs_followups', 'simpos##basic_window'): "psi/test_pmacs_followups.py inner_plain: the label 対話ウインドウ drawn with no set_label_font on purpose, against which test_label_font_inner_form proves kanji_16 (§9.6 (c))",
}


def partner_bad(log):
    """[(app, caller, count)] of LOG's partner draws no ALLOW_PARTNER entry
    allows."""
    cnt = collections.Counter()
    if log and os.path.exists(log):
        with open(log) as f:
            for line in f:
                parts = line.split()
                cnt[(parts[0], parts[6] if len(parts) > 6 else '?')] += 1
    return [(a, c, n) for (a, c), n in sorted(cnt.items())
            if not any(x in a and y in c for (x, y) in ALLOW_PARTNER)]


# Committed screens whose dots match a box but are not glyphs: {png: n}.
# No glyph box is left in any committed screen (GRAPE round two's screens
# re-rendered with the sweep's band and partner, 2026-12-12).  GRAPE's
# similarity meter and matrix screens (fuzclust_20-25) draw empty 16 x 16
# squares at x 709 (the meter's cells), the same dots as kanji_16's box;
# their routes log no MISSING draw (WINFB_MISSING_LOG empty), so these are
# drawn rectangles, not glyphs.
ALLOW_SCREENS = {
    'fuzclust_20_meter_do_it.png': 4, 'fuzclust_21_cell2.png': 3,
    'fuzclust_22_similarity2.png': 3, 'fuzclust_23_meter_do_it2.png': 4,
    'fuzclust_24_matrix_end.png': 4, 'fuzclust_25_matrix_yes.png': 4,
}


def allowed(app, font, code):
    for (a, f, c), _why in ALLOW_RUNS.items():
        if a in app and f in ('*', font) and c in ('*', code):
            return True
    return False


def check(log):
    """[(app, font, code, count)] of LOG's draws no ALLOW_RUNS entry allows."""
    cnt = collections.Counter()
    if os.path.exists(log):
        with open(log) as f:
            for line in f:
                app, font, code = line.split()[:3]
                cnt[(app, font, int(code, 16))] += 1
    return [(a, f, c, n) for (a, f, c), n in sorted(cnt.items()) if not allowed(a, f, c)]


def png_rows(data):
    """(width, rows as ints, MSB = dot 0, 1 = black) of a 1-bit or 8-bit
    greyscale PNG; None for any other kind."""
    if data[:8] != b'\x89PNG\r\n\x1a\n':
        return None
    i, idat, w, h, depth, ctype = 8, b'', None, None, None, None
    while i < len(data):
        n = struct.unpack('>I', data[i:i + 4])[0]
        kind, body = data[i + 4:i + 8], data[i + 8:i + 8 + n]
        if kind == b'IHDR':
            w, h, depth, ctype, _c, _f, inter = struct.unpack('>IIBBBBB', body)
            if ctype != 0 or depth not in (1, 8) or inter:
                return None
        elif kind == b'IDAT':
            idat += body
        i += 12 + n
    raw = zlib.decompress(idat)
    rows = []
    if depth == 1:
        nb = (w + 7) // 8
        full = (1 << w) - 1
        for j in range(h):
            line = raw[j * (nb + 1):(j + 1) * (nb + 1)]
            if line[0] != 0:
                return None
            rows.append(full ^ (int.from_bytes(line[1:], 'big') >> (nb * 8 - w)))
        return w, rows
    # 8-bit greyscale, filter type 0 or 1 or 2 per line (win_kl0_host writes 0)
    prev = bytearray(w)
    for j in range(h):
        line = raw[j * (w + 1):(j + 1) * (w + 1)]
        ft, px = line[0], bytearray(line[1:])
        if ft == 1:
            for k in range(1, w):
                px[k] = (px[k] + px[k - 1]) & 0xff
        elif ft == 2:
            for k in range(w):
                px[k] = (px[k] + prev[k]) & 0xff
        elif ft != 0:
            return None
        prev = px
        v = 0
        for b in px:
            v = (v << 1) | (b < 128)
        rows.append(v)
    return w, rows


def boxes():
    """{font name: [box cell rows]} for every font whose 0xffff record a
    screen can show."""
    import winfb
    import kanji_font
    out = {}
    for name, f in (('test_11.font', winfb.test_11()), ('kanji_16.font', kanji_font.font())):
        gx, gy, gw, gh, _b = f.records[0xffff]
        out[name] = (gw, [f.bits(gx, gy, gw, j) for j in range(gh)])
    return out


def find(width, rows, gw, cell):
    """[(x, y)] where CELL (gh rows of gw dots) is drawn, plain or inverted."""
    h = len(cell)
    full = (1 << width) - 1
    edge = full ^ ((1 << (gw - 1)) - 1) if gw > 1 else full   # x + gw <= width
    hits = []
    shifted = [None] * len(rows)

    def sh(y):
        if shifted[y] is None:
            r = rows[y]
            shifted[y] = [(r << k) & full for k in range(gw)]
        return shifted[y]

    for inv in (0, full):
        for y in range(len(rows) - h + 1):
            c = edge
            for j in range(h):
                s = sh(y + j)
                p = cell[j]
                for k in range(gw):
                    bit = (p >> (gw - 1 - k)) & 1
                    c &= (s[k] ^ inv) if bit else (full ^ s[k] ^ inv)
                    if not c:
                        break
                if not c:
                    break
            while c:
                top = c.bit_length() - 1
                hits.append((width - 1 - top, y))
                c ^= 1 << top
    return sorted(hits)


def scan(paths):
    bx = boxes()
    out = []
    for p in paths:
        with open(p, 'rb') as f:
            got = png_rows(f.read())
        if got is None:
            out.append((p, None, -1, []))
            continue
        width, rows = got
        for name, (gw, cell) in bx.items():
            hits = find(width, rows, gw, cell)
            if hits:
                out.append((p, name, len(hits), hits))
    return out


def table(log):
    cnt = collections.Counter()
    with open(log) as f:
        for line in f:
            app, font, code = line.split()[:3]
            cnt[(app, font, int(code, 16))] += 1
    rows = []
    for (app, font, code), n in sorted(cnt.items()):
        rows.append('%s %s %04x %s %d' % (app, font, code, ptfdump_ch(code), n))
    return rows


def ptfdump_ch(code):
    try:
        b = bytes([0x80 | (code >> 8), 0x80 | (code & 0xff)]) if code > 0xff else bytes([code])
        return b.decode('euc_jp')
    except Exception:
        return '?'


def main(argv):
    if not argv:
        print(__doc__)
        return 2
    if argv[0] == 'scan':
        paths = argv[1:] or sorted(os.path.join(SCREENS, n) for n in os.listdir(SCREENS)
                                   if n.endswith('.png'))
        bad = over = 0
        for p, name, n, hits in scan(paths):
            rel = os.path.relpath(p, PIM)
            if name is None:
                print('%s UNREAD (not a 1- or 8-bit greyscale PNG)' % rel)
                continue
            bad += n
            ok = n <= ALLOW_SCREENS.get(os.path.basename(p), 0)
            over += not ok
            print('%s %s %d %s%s' % (rel, name, n, ' '.join('%d,%d' % h for h in hits[:12]),
                                     '' if ok else '  NOT ALLOWED'))
        print('boxes: %d in %d screens scanned, %d screens beyond ALLOW_SCREENS' % (bad, len(paths), over))
        return 1 if over else 0
    if argv[0] == 'check':
        bad = check(argv[1])
        for a, f, c, n in bad:
            print('FAIL font sweep: %s drew %d missing-glyph box(es) of %s %04x %s' % (a, n, f, c, ptfdump_ch(c)))
        pbad = partner_bad(argv[2]) if len(argv) > 2 else []
        for a, c, n in pbad:
            print('FAIL font sweep: %s drew %d glyph(s) from the default font\'s partner in %s, '
                  'a site not in ALLOW_PARTNER' % (a, n, c))
        print('font sweep: %s (%s)' % ('FAIL' if bad or pbad else 'PASS', ' '.join(argv[1:])))
        return 1 if bad or pbad else 0
    if argv[0] == 'run':
        log, app = argv[1], argv[2]
        cmd = argv[argv.index('--') + 1:]
        env = dict(os.environ, WINFB_MISSING_LOG=os.path.abspath(log), WINFB_APP=app)
        r = subprocess.run(cmd, env=env, cwd=PIM, stdout=subprocess.DEVNULL)
        print('exit %d' % r.returncode)
        if os.path.exists(log):
            for line in table(log):
                print(line)
        return r.returncode
    if argv[0] == 'table':
        for line in table(argv[1]):
            print(line)
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
