#!/usr/bin/env python3
"""SIMPOS live on tools/winview: window plan M11's live view (OURS, 2026-11-26).

docs/simpos/window_environment_plan.md M11 planned "the browser canvas";
the viewer tools/winview (docs/simpos/winview_protocol.md) took its place.
This file is the software window stack's client of that viewer: the
stand-in SIMPOS (psi/fep_bridge.py PsiSide with no PIMOS: boot, login as
pmpsi, the coordinator, the status band) runs on kl0, and

  - SCREEN: every drawing command the device layer runs (psi/windev.py) is
    teed to a frame of this file's own (the device's `tees`), and the
    rows of that frame that changed go to the viewer as one `R` band at
    each quiet moment (and every FLUSH_MS while a long run draws);
  - INPUT: the viewer's raw events are the PSI's events by the same
    tables as the board's (tools/wininput.py): a key's HID usage -> its
    PS/2 set 2 bytes (HOST) -> the keyboard receiver (KEYS, Shift and
    Ctrl) -> the coordinator's {key, Code}; the mouse -> {mouse, Button,
    X, Y} and {move, X, Y}, double clicks classified by
    tools/win_kl0_host.py's Adapter (the plan §3.2 gives that to the
    handler process, whose stand-in does not classify; OURS here);
  - each batch of events goes on the coordinator's event stream at the
    next quiet moment (every PSI process waits), which is the path the
    scripted tests use (psi/test_espc.py Window.later_run): the launcher
    blocks in the PSI's idle hook until the viewer has something.

THE KEY CODES (psi/espc.py KEY_CODES, PRINTED since 2026-12-30: TM-388
App. E pp.160-162, G2; the host-key assignment below is OURS): a JIS
character as its code; Ctrl with a letter its
ASCII control code (control#"x" = 24; the Pmacs stand-in binds C-f C-b
C-n C-p C-a C-e C-d C-k C-x C-c, and C-x C-s / C-x C-z); Return 13 (cr),
keypad Enter key#enter, Backspace 8 (bs), Delete 127 (del), Tab 9, Esc 27,
the arrows key#up/down/left/right, Insert key#help, Pause key#abort, F1-F12
pf#0-pf#11 and Shift-F1..F7 pf#12-pf#18 (wininput.py's §3.1 table);
Ctrl with a letter gives its ASCII control code; Ctrl-Space and Ctrl-2
give 0 (control#"@", the Pmacs reconstruction's mark key; OURS, as
Emacs's C-SPC and a terminal's Ctrl-2 NUL; docs/simpos/subsystems/
pmacs.md §3.2).
Alt (Option on a Mac) as Meta (2026-12-13, INFERENCE, the Emacs
convention): Alt + a character key is ESC (27), then the key, so Option-x
is Pmacs's M-x and Option-v its ESC v (Pmacs's meta is the ESC prefix
only; meta# keys are not stood in).  Until 2026-12-13 the code went alone.
THE LAYOUT (2026-12-14, owner: "fix the keyboard to match the keyboard on
the host machine"): `live` runs the viewer with --text, so a key that
types a character arrives as the character the host's layout (or input
method) gives, winview's C message, not as its key position: a JIS
keyboard types `@` `[` `:` `^` `¥` `_` where its keys say so, and a
Japanese input method's committed kana and kanji arrive too.  Each
character is its JIS X 0208 code (text_code below): printing ASCII as
wininput.KEYS gives it for the same character (so a US keyboard types
exactly what it did; psi/test_live.py LiveFaults test_us_layout and
test_host_text), `¥` the yen sign 16#216F, half-width katakana as
full-width, everything else by Python's euc_jp codec (the codes kl0's Str
decodes); a character with no JIS X 0208 code is reported on stderr and
dropped.  Ctrl and Alt keys, Return, Backspace, Tab, Esc, the arrows,
F-keys, Insert, Delete, Pause and keypad Enter still come as keys (K) by
their US position, as before; Alt + a character key comes as the
layout's own character (Meta: ESC, then it), except Option-yen, the Mac
JIS keyboard's backslash, which stays the backslash.  `live --keys us` keeps the
old way, every key by its US position (wininput.py HOST and KEYS, the
board's tables): what a US keyboard prints, on any layout.
OURS MOUSE ALTERNATES (for a Mac trackpad): Option (Alt) held with the
left button is the middle button (the window manipulator).  The system
menu is the PSI's: the right button twice (mouse#rr).

THE EVENT FILE (OURS), one event a line, MS the session's milliseconds:
    MS K DOWN USAGE      a key (USAGE hex), as winview's K
    MS M X Y             the mouse at (X, Y), as winview's M
    MS B BUTTON DOWN X Y a button (0 l, 1 m, 2 r), as winview's B
    MS C HEX             a typed character, by its Unicode code point (hex),
                         one of winview's C message's (2026-12-14)
    MS Q                 a quiet moment: what the adapter holds is one batch
    MS S PROGRAM         start a window M10 program (OURS harness below)
    MS V HEX             the host's clipboard holds the text (UTF-8, in hex):
                         the clipboard bridge, below
`--record F` writes a live session's events in this form, `replay` runs
one headless through the same Session.  A SCRIPT (wininput.py's input
script lines: type, key, shiftkey, ctrlkey, down, up, click, moveto,
wait; and `quiet`, `start PROGRAM`) compiles to it (`compile`).

THE CLIPBOARD BRIDGE (OURS, 2026-12-14): the viewer's V message (the
host's clipboard changed: a Cmd-C in a Mac application) is a V event; at
the next quiet moment it goes on the coordinator's event stream as
{whiteboard, String} (psi/clipboard.py: text as JIS codes), which puts it
on the SIMPOS whiteboard (psi/standin/whiteboard.esp).  At each quiet
moment, an object a SIMPOS tool wrote to the whiteboard since the last
goes to the viewer as a P message (its text), which sets the host's
clipboard (ClipBridge below: no echo of the host's own text, nothing sent
while a take-back replays).  Script line: `clipboard TEXT` (\n a line
break).

PROGRAMS (`--program`, `start`): the HELD disc/exshow.esp etc. on the
Pmacs stand-ins, by test_espc.py Window's M10 harness (an as_program heir,
the substitute kanji_28 font entry, a menu item `M10`): OURS, as there.
`--program mendels` (2026-11-28) is a session of its own (MendelsSession):
MENDELS run as psi/mendels.py runs it, its path dialog's two lines and the
title screen's RETURN scripted, PIMOS's packets from the tape
psi/mendels_tapes/doc.json (or, with --pimos PROMPT.pkl, PIMOS itself,
about 90 s to the Top Menu); about 5 s after the launch the viewer shows
MENDELS's zone with the Top Menu waiting, and the person's clicks go on
the coordinator's event stream at idle moments, where the scripted pick
(mendels.TOP_PICKS) would.  Once the PSI's packets leave the tape's,
PIMOS sends nothing and the viewer's title says so.  Its event file
starts `S mendels`.

Use:
    tools/winview/build.sh                    # once: SDL2 (brew install sdl2)
    python3 -I tools/simpos_live.py live [--start debugger|login|none]
            [--program exshow|cal|select] [--record F.events] [--scale N]
            [--keys us]
    python3 -I tools/simpos_live.py live --program mendels [--pimos PROMPT.pkl]
            [--record F.events] [--scale N]
    python3 -I tools/simpos_live.py live --pimos LINK.pkl   (KL1 development:
            PIMOS behind Login PIMOS, psi/kl1dev.py; README "KL1 development")
    python3 -I tools/simpos_live.py replay F.events OUT.pbm [--view SOCKET] [--pimos PROMPT.pkl]
    python3 -I tools/simpos_live.py compile F.script OUT.events
    python3 -I tools/simpos_live.py shots F.script DIR   (screenshots, headless)
`live` starts the viewer itself (bsv/build-win/winview/winview, else
$WINVIEW), on a socket in a temporary directory.
"""
import gc
import os
import select
import socket
import struct
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.dirname(HERE)
PSI = os.path.join(PIM, 'psi')
sys.path.insert(0, PSI)
sys.path.insert(0, HERE)

import kl0 as K  # noqa: E402
import espc  # noqa: E402
import fep_bridge as FB  # noqa: E402
import clipboard  # noqa: E402
import windev  # noqa: E402
import winfb  # noqa: E402
import wininput as W  # noqa: E402
import win_kl0_host as WH  # noqa: E402

FLUSH_MS = 40
PAGE_MS = 4000          # a page of the printer, when nothing else happens (OURS)
POLL_S = 0.02
SYNC_S = 0.25       # the live disk's sync at most this often (psi/simpos_disk.py)
MAX_STEPS = 10 ** 12
WINVIEW = os.path.join(PIM, 'bsv', 'build-win', 'winview', 'winview')
ALT_USAGES = (0xe2, 0xe6)
# the starts (test_boot_route.py, fep_bridge.py): the system menu by the
# right button twice at fep_bridge.MENU_AT, then its item
DEBUGGER_ITEM_AT = (700, 589)
STARTS = {
    'debugger': ['click r %d %d' % FB.MENU_AT, 'click r %d %d' % FB.MENU_AT,
                 'click l %d %d' % DEBUGGER_ITEM_AT, 'quiet'],
    'login': ['click r %d %d' % FB.MENU_AT, 'click r %d %d' % FB.MENU_AT,
              'click l %d %d' % FB.LOGIN_ITEM_AT, 'quiet'],
    'none': [],
}


def say(msg):
    sys.stderr.write('simpos_live: %s\n' % msg)
    sys.stderr.flush()


def gc_quiet():
    """At a quiet moment, everything the session has made so far is moved
    out of Python's cyclic collector's reach (gc.freeze, CPython only).
    kl0's heap only grows while a process keeps its choice points (the
    trail holds every binding since the oldest), and a full collection over
    it stopped a keystroke for up to 7.6 s after a few thousand keys typed
    one at a time (2026-12-08, MEASURED, tutorial keys one batch each).
    After a freeze a collection scans only what the next batch makes.
    kl0's terms are freed by reference counting; a cycle made before a
    freeze is never collected (kl0 makes one only for a variable bound to
    a term that holds it, rare).  No effect on what runs.  OURS."""
    if hasattr(gc, 'freeze'):
        gc.freeze()


# ------------------------------------------------------------ the input
class LiveAdapter(WH.Adapter):
    """win_kl0_host's Adapter (clicks, double clicks, moves) with the
    stand-ins' key codes (the module header) and full-width milliseconds
    (its 16-bit stamps could make two clicks 65 s apart a double)."""

    def _time(self, t):
        return t

    def record(self, kind, a, b, c, flags, t):
        if kind not in (1, 2, 3):
            return WH.Adapter.record(self, kind, a, b, c, flags, t)
        self._flush_click()
        self._flush_move()
        if kind == 1:
            code = a
            if flags & 1 and (0x2341 <= a <= 0x235a or 0x2361 <= a <= 0x237a):
                code = (a - 0x2340) & 0x1f          # control#"c": its ASCII control code
            elif flags & 1 and a in (0x2121, 0x2332):
                code = 0                            # Ctrl-Space, Ctrl-2: control#"@", NUL (OURS)
            if flags & 2:
                # Option/Alt as Meta (2026-12-13, INFERENCE: the Emacs
                # convention; Pmacs's meta is the ESC prefix only, pmacs.md):
                # Alt + key is ESC, then the key
                self.out.append((t, ['key', espc.KEY_CODES['esc']]))
            self.out.append((t, ['key', code]))
        elif kind == 2:
            n = W.NAMES[a]
            self.out.append((t, ['key', espc.KEY_CODES[n]]))
        else:
            self.out.append((t, ['key', espc.PF_BASE + a]))


YEN = 0x216f                    # JIS X 0208 1-79, the yen sign ('\uffe5' by euc_jp)
_HALFWIDTH_KANA = range(0xff61, 0xffa0)


def text_code(ch):
    """The JIS X 0208 code of a typed character CH (winview's C), or None
    (THE LAYOUT in the module header; OURS rules)."""
    if ' ' <= ch <= '~':
        return W.jis(ch)                    # as wininput.KEYS gives the character
    if ch == '\u00a5':
        ch = '\uffe5'                      # a JIS keyboard's yen key: the yen sign
    try:
        b = ch.encode('euc_jp')
    except UnicodeEncodeError:
        return None
    if len(b) == 2 and b[0] >= 0xa1 and b[1] >= 0xa1:
        return (b[0] & 0x7f) << 8 | (b[1] & 0x7f)
    return None


def text_chars(text):
    """TEXT (a C message's) as the characters to code: half-width katakana
    as full-width (NFKC, which also joins a voiced mark to its kana)."""
    if not any(ord(c) in _HALFWIDTH_KANA for c in text):
        return text
    import unicodedata
    out, run = [], ''
    for c in text:
        if ord(c) in _HALFWIDTH_KANA:
            run += c
            continue
        if run:
            out.append(unicodedata.normalize('NFKC', run))
            run = ''
        out.append(c)
    if run:
        out.append(unicodedata.normalize('NFKC', run))
    return ''.join(out)


class Input:
    """Raw viewer events -> the coordinator's events (the module header)."""

    def __init__(self):
        self.kbd = W.KbdReceiver()
        self.ad = LiveAdapter()
        self.alt = set()
        self.held = {}          # a viewer button -> the PSI button it went down as
        self.errors = 0
        self.clip = []          # the host clipboard's texts, for the next batch
        self.dropped = 0        # typed characters with no JIS X 0208 code

    def text(self, cp, t):
        """A typed character (winview's C, by code point): its JIS code as
        a key; with Alt held, Meta (ESC first: LiveAdapter)."""
        code = text_code(chr(cp))
        if code is None:
            self.dropped += 1
            say('typed U+%04X %r has no JIS X 0208 code: dropped' % (cp, chr(cp)))
            return
        if self.alt and code == YEN:
            # Option-yen is the backslash on a Mac JIS keyboard (OURS: the
            # macOS convention kept, not Meta + yen)
            self.ad.record(1, W.jis('\\'), 0, 0, 0, t)
            return
        self.ad.record(1, code, 0, 0, 2 if self.alt else 0, t)

    def key(self, down, usage, t):
        if usage in ALT_USAGES:
            (self.alt.add if down else self.alt.discard)(usage)
        if usage not in W.HOST and usage != W.PAUSE:
            say('key usage %02x is not in wininput.HOST: dropped' % usage)
            return
        for b in W.host_bytes(usage, down):
            for r in self.kbd.feed(b, 0):
                if r[0] == 6:
                    self.errors += 1
                    say('the keyboard receiver: error record %r' % (r,))
                    continue
                self.ad.record(*r, t)

    def move(self, x, y, t):
        self.ad.record(5, 0, x, y, 0, t)

    def button(self, b, down, x, y, t):
        if down:
            # OURS: Option + the left button is the middle button
            self.held[b] = 1 if (b == 0 and self.alt) else b
        pb = self.held.pop(b, b) if not down else self.held[b]
        self.ad.record(4, pb, x, y, 1 if down else 0, t)

    def quiet(self, t):
        """The adapter's events at a quiet moment T: [json event]."""
        self.ad.quiet(t)
        out = [e for _t, e in self.ad.out] + [['whiteboard', c] for c in self.clip]
        self.ad.out, self.clip = [], []
        return out

    def take(self, ev):
        """One parsed event line (ms, type, args)."""
        t, typ, a = ev
        if typ == 'K':
            self.key(a[0], a[1], t)
        elif typ == 'M':
            self.move(a[0], a[1], t)
        elif typ == 'B':
            self.button(a[0], a[1], a[2], a[3], t)
        elif typ == 'C':
            self.text(a[0], t)
        elif typ == 'V':
            self.clip.append(a[0])


def parse_line(ln):
    w = ln.split('#', 1)[0].split()
    if not w:
        return None
    t, typ = int(w[0]), w[1]
    if typ == 'K':
        return (t, 'K', [int(w[2]), int(w[3], 16)])
    if typ in ('M', 'B'):
        return (t, typ, [int(v) for v in w[2:]])
    if typ == 'C':
        return (t, 'C', [int(w[2], 16)])
    if typ == 'Q':
        return (t, 'Q', [])
    if typ == 'S':
        return (t, 'S', [w[2]])
    if typ == 'V':
        return (t, 'V', [bytes.fromhex(w[2] if len(w) > 2 else '').decode('utf-8')])
    raise ValueError('an event line %r' % ln)


def fmt(ev):
    t, typ, a = ev
    if typ == 'K':
        return '%d K %d %02x' % (t, a[0], a[1])
    if typ == 'C':
        return '%d C %04x' % (t, a[0])
    if typ == 'V':
        return '%d V %s' % (t, a[0].encode('utf-8').hex())
    return ' '.join([str(t), typ] + [str(v) for v in a])


def compile_script(lines, t=0, pos=W.MOUSE0):
    """Script lines (the module header) -> event lines, and the end time."""
    out = []
    x, y = pos
    for ln in lines:
        w = ln.split('#', 1)[0].split() if not ln.lstrip().startswith('type ') else ln.split(None, 1)
        if not w:
            continue
        op = w[0]
        if op == 'quiet':
            t += 1000                       # longer than DCLICK_MS: a click is decided
            out.append((t, 'Q', []))
        elif op == 'start':
            t += 1
            out.append((t, 'S', [w[1]]))
        elif op == 'clipboard':
            # the clipboard bridge (OURS): the host's clipboard becomes
            # the rest of the line, \n a line break
            t += 1
            out.append((t, 'V', [ln.split(None, 1)[1].replace('\\n', '\n') if len(ln.split(None, 1)) > 1 else '']))
        elif op == 'wait':
            t += int(w[1])
        elif op in ('moveto', 'click'):
            nx, ny = int(w[-2]), int(w[-1])
            if (nx, ny) != (x, y):
                t += 1
                out.append((t, 'M', [nx, ny]))
                x, y = nx, ny
            if op == 'click':
                b = W.BUTTONS[w[1]]
                for d in (1, 0):
                    t += 1
                    out.append((t, 'B', [b, d, x, y]))
        else:
            for p in W.expand(ln):
                if p[0] in ('kd', 'ku'):
                    t += 1
                    out.append((t, 'K', [1 if p[0] == 'kd' else 0, p[1]]))
                elif p[0] == 'w':
                    t += p[1]
                else:
                    raise ValueError('script line %r: %r' % (ln, p))
    return out, t, (x, y)


# ------------------------------------------------------------ the screen
def message(typ, payload):
    return typ.encode() + struct.pack('>I', len(payload)) + payload


def row_bytes(v):
    return v.to_bytes(winfb.W // 8, 'big')


class Screen:
    """The tee's frame and what of it has gone to the viewer.  SINK(bytes)
    takes the protocol's messages (a socket's sendall, or a Peer's)."""

    def __init__(self, sink, title='SIMPOS (kl0 stand-ins)'):
        self.frame = winfb.Frame(winfb.test_11(), windev.SAVE_WORDS)   # as the device's
        self.sink = sink
        self.title = title
        self.sent = None
        self.last = 0.0
        self.messages = 0

    def tee(self, op, args):
        self.frame.command(op, args)
        self.frame.reads = []
        if self.sink and time.monotonic() - self.last > FLUSH_MS / 1000.0:
            self.flush()

    def flush(self):
        self.last = time.monotonic()
        if not self.sink:
            return
        rows = self.frame.rows
        if self.sent is None:
            self.sink(message('H', struct.pack('>HH', winfb.W, winfb.H) + self.title.encode()))
            self.sink(message('F', struct.pack('>HH', winfb.W, winfb.H)
                              + b''.join(row_bytes(r) for r in rows)))
            self.messages += 2
            self.sent = list(rows)
            return
        ch = [j for j in range(winfb.H) if rows[j] != self.sent[j]]
        if not ch:
            return
        y0, y1 = ch[0], ch[-1] + 1
        self.sink(message('R', struct.pack('>HHHH', 0, y0, winfb.W, y1 - y0)
                          + b''.join(row_bytes(r) for r in rows[y0:y1])))
        self.messages += 1
        self.sent[y0:y1] = rows[y0:y1]

    def set_title(self, text):
        if self.sink:
            self.sink(message('T', text.encode()))


class Peer:
    """The viewer's side of the protocol in Python (OURS): the raster
    rebuilt from the H, F and R messages only, as winview.c's blit does,
    so a test hashes what the viewer was sent, not the device's frame."""

    def __init__(self):
        self.w = self.h = 0
        self.rows = []
        self.buf = b''
        self.counts = {}
        self.clip = []          # the P messages' texts (the clipboard bridge)

    def __call__(self, data):
        self.buf += data
        while len(self.buf) >= 5:
            typ, n = chr(self.buf[0]), struct.unpack('>I', self.buf[1:5])[0]
            if len(self.buf) < 5 + n:
                return
            p, self.buf = self.buf[5:5 + n], self.buf[5 + n:]
            self.counts[typ] = self.counts.get(typ, 0) + 1
            if typ == 'H':
                self.w, self.h = struct.unpack('>HH', p[:4])
                self.rows = [0] * self.h
            elif typ == 'F':
                w, h = struct.unpack('>HH', p[:4])
                self.blit(0, 0, w, h, p[4:])
            elif typ == 'R':
                self.blit(*struct.unpack('>HHHH', p[:8]), p[8:])
            elif typ == 'P':
                self.clip.append(p.decode('utf-8'))

    def blit(self, x, y, w, h, data):
        rb = (w + 7) // 8
        full = (1 << self.w) - 1
        for j in range(h):
            if not 0 <= y + j < self.h:
                continue
            v = int.from_bytes(data[j * rb:(j + 1) * rb], 'big') >> (rb * 8 - w)
            sh = self.w - x - w
            mask = ((1 << w) - 1) << sh if sh >= 0 else ((1 << w) - 1) >> -sh
            v = v << sh if sh >= 0 else v >> -sh
            self.rows[y + j] = (self.rows[y + j] & ~mask & full) | (v & mask & full)

    def pbm(self):
        nb = (self.w + 7) // 8
        return b'P4\n%d %d\n' % (self.w, self.h) + b''.join(r.to_bytes(nb, 'big') for r in self.rows)


# ------------------------------------------------------------ the session
def m10_window_harness():
    import test_espc as T
    return T, T.Window('test_win_m10_exshow')


class ClipBridge:
    """THE CLIPBOARD BRIDGE (OURS, 2026-12-14), the sessions' part: an
    object written to the whiteboard (psi/standin/whiteboard.esp, its
    `writes` count) since the last quiet moment goes to the viewer's
    clipboard as a P message, as text (psi/clipboard.py term_text), unless
    the host's clipboard holds that text already (the host's own text
    coming back: no echo).  Nothing is sent while the screen has no sink
    (a take-back's replay), but the writes are counted, so a replayed
    write is not sent again later.  The host's text comes in as the
    batch event ['whiteboard', TEXT] (Input, the viewer's V message)."""

    def clip_check(self):
        m = self.m
        wb = K.deref(m.get_slot(K.ClassRef('simpos##coordinator'), 'whiteboard'))
        if not isinstance(wb, K.Instance):
            return
        n = K.deref(m.get_slot(wb, 'writes'))
        if n == self.wb_writes:
            return
        self.wb_writes = n
        if str(K.deref(m.get_slot(wb, 'full'))) != 'yes':
            return
        text = clipboard.term_text(m.get_slot(wb, 'term'))
        if text == self.host_text:
            return
        self.host_text = text
        if self.screen.sink:
            self.screen.sink(message('P', text.encode('utf-8')))

    def from_host(self, batch):
        for e in batch:
            if e[0] == 'whiteboard':
                self.host_text = e[1]


# live --login (2026-12-27, OURS): every session of the run starts at SIMPOS's
# login prompt (user `me`, password `me`; TM-134 p66); its system menu then has
# the system items (coordinator.esp system_items/1)
TYPED_LOGIN = [False]


class Session(ClipBridge):
    """The stand-in SIMPOS on kl0 with its screen teed to SCREEN; NEXT()
    (the event source) is asked for a batch at every quiet moment and
    answers [json event], ('start', PROGRAM) or None (the end)."""

    def __init__(self, screen, programs=(), max_steps=MAX_STEPS, typed_login=None):
        import held
        typed_login = TYPED_LOGIN[0] if typed_login is None else typed_login
        # T1 (2026-12-10): TYPED_LOGIN boots to SIMPOS's login prompt
        # (fep_bridge.BOOT_TYPED); the user's first keys are the login
        self.psi = psi = FB.PsiSide(max_steps=max_steps, typed_login=typed_login)
        psi.user, psi.shell = [], []
        self.m = m = psi.m
        self.T = self.t = None
        for prog in programs:
            T, t = self.harness()
            member, harness = T.Window.M10_HARNESS[prog]
            for src in (held.member_text(member), harness):
                ts, failed = espc.compile_text(src, 'simpos')
                if failed:
                    raise SystemExit('simpos_live: %s does not compile: %r' % (prog, failed))
                for c in ts:
                    m.lib.add(c)
        self.programs = set(programs)
        self.screen = screen
        self.dev = windev.device(m)
        self.dev.tees.append(screen.tee)
        screen.frame.fonts = self.dev.frame.fonts   # the loaded fonts (kanji_16)
        self.batches = []
        self.wb_writes = 0      # the whiteboard's writes seen (clip_check)
        self.host_text = None   # the text the host's clipboard holds, as far as known

    def harness(self):
        if self.T is None:
            self.T, self.t = m10_window_harness()
        return self.T, self.t

    def run(self, next_batch):
        psi = self.psi

        def exchange(out):
            self.screen.flush()
            self.clip_check()
            gc_quiet()
            if FB.FS.DISK is not None:
                # every batch before this idle moment ran well: what it
                # wrote goes to the host disk (psi/simpos_disk.py)
                FB.FS.DISK.sync(self.m)
            while not psi.shell:
                b = next_batch()
                if b is None:
                    psi.ended = True
                    return []
                if isinstance(b, tuple):
                    prog = b[1]
                    if prog not in self.programs:
                        raise SystemExit('simpos_live: start %s: give --program %s' % (prog, prog))
                    _T, t = self.harness()
                    evs = t.m10_start(self.m, prog, True)
                    self.batches.append(['start', prog])
                else:
                    if not b:
                        # a quiet moment with no event: the printer has
                        # one all the same (psi/spooler.py, OURS)
                        pr = getattr(self.m, 'printer', None)
                        if pr is not None and pr.due(psi.exchanges + 1):
                            return []
                        continue
                    evs = [FB.event(e) for e in b]
                    self.from_host(b)
                    self.batches.append(b)
                psi.shell, psi.getl = evs, True
            return []
        stop = psi.run(exchange)
        self.screen.flush()
        if stop is None and FB.FS.DISK is not None:
            FB.FS.DISK.sync(self.m, force=True)
        return stop


MENDELS_TAPE = os.path.join(PSI, 'mendels_tapes', 'doc.json')


class MendelsSession(ClipBridge):
    """MENDELS (psi/mendels.py, `--program mendels`): its PSI side on kl0
    with its screen teed to SCREEN, run as mendels.py runs it: the
    scripted batches first (the path dialog's two lines, the title
    screen's RETURN), then NEXT()'s batches, the person's, given on the
    same coordinator event stream at each idle moment (mendels.PsiSide
    source), in place of the scripted Top Menu pick (mendels.TOP_PICKS).
    PIMOS: the tape's packets (MENDELS_TAPE) while the PSI's packets are
    the tape's, then nothing (mendels.tape_exchange, lenient; the viewer's
    title says so); or, with --pimos PROMPT.pkl, PIMOS itself (mendels.
    PimSide, from a copy the caller made; about 90 s to the Top Menu).
    OURS."""

    def __init__(self, screen, pimos=None, tape=MENDELS_TAPE):
        import json
        import mendels
        self.mendels = mendels
        self.psi = mendels.PsiSide(picks=(), source=self.source)
        self.m = self.psi.m
        self.screen = screen
        self.dev = windev.device(self.m)
        self.dev.tees.append(screen.tee)
        screen.frame.fonts = self.dev.frame.fonts   # the loaded fonts (kanji_16)
        self.batches = []
        self.wb_writes = 0      # the whiteboard's writes seen (clip_check)
        self.host_text = None   # the text the host's clipboard holds, as far as known
        self.next_batch = None
        if pimos:
            self.pim = mendels.PimSide(pimos, mendels.row_for('doc'))
            self.tape = []
            self.exchange = mendels.pim_exchange(self.pim, self.tape)
        else:
            with open(tape) as f:
                self.left = list(json.load(f)['exchanges'])
            self.exchange = mendels.tape_exchange(self.psi, self.left, True)
        self.told = False

    def source(self):
        self.screen.flush()
        self.clip_check()
        gc_quiet()
        if getattr(self.psi, 'diverged', None) is not None and not self.told:
            self.told = True
            self.screen.set_title('MENDELS: past the tape, PIMOS sends nothing (--pimos PROMPT.pkl runs it)')
        while True:
            b = self.next_batch()
            if b is None:
                return None
            if isinstance(b, tuple):
                if b[1] != 'mendels':
                    raise SystemExit('simpos_live: start %s in a MENDELS session' % b[1])
                continue
            if b:
                self.batches.append(b)
                self.from_host(b)
                return [FB.event(e) for e in b]

    def run(self, next_batch):
        self.next_batch = next_batch
        stop = self.psi.run(self.exchange)
        self.screen.flush()
        return stop


def make_session(screen, programs=(), pimos=None):
    """A Session, or with the program mendels a MendelsSession (MENDELS
    is the whole session: no other program beside it), or with --pimos
    alone a psi/kl1dev.py Kl1DevSession (2026-12-14: PIMOS from the link
    checkpoint behind the system menu's Login PIMOS)."""
    if 'mendels' in programs:
        if len(set(programs)) > 1:
            raise SystemExit('simpos_live: --program mendels runs alone')
        return MendelsSession(screen, pimos)
    if pimos:
        import kl1dev
        return kl1dev.Kl1DevSession(screen, pimos)
    return Session(screen, programs)


def file_source(events, inp):
    """NEXT for a list of parsed event lines (replay)."""
    it = iter(events)

    def next_batch():
        for ev in it:
            t, typ, a = ev
            if typ == 'Q':
                return inp.quiet(t)
            if typ == 'S':
                return ('start', a[0])
            inp.take(ev)
        return None
    return next_batch


def replay(events, sink=None, programs=None, pimos=None):
    """Run parsed EVENTS headless through a Session (a MendelsSession when
    they start mendels).  -> (session, stop, the Input)."""
    if programs is None:
        programs = sorted({a[0] for _t, typ, a in events if typ == 'S'})
    inp = Input()
    sess = make_session(Screen(sink), programs, pimos)
    stop = sess.run(file_source(events, inp))
    return sess, stop, inp


def read_events(path):
    out = []
    with open(path) as f:
        for ln in f:
            ev = parse_line(ln)
            if ev:
                out.append(ev)
    return out


def write_events(path, events, head=''):
    with open(path, 'w') as f:
        f.write('# tools/simpos_live.py events (OURS: the module header)\n' + head)
        for ev in events:
            f.write(fmt(ev) + '\n')


# ------------------------------------------------------------ live
class Viewer:
    """A connection to winview: sendall for the Screen, and the events it
    sends parsed.  Each event is stamped with the viewer's own time (the
    W message before each K, M and B: SDL's event time, so when it was
    made, not when kl0 got to it), plus BASE; now() estimates the viewer's
    clock from the stamps seen (OURS)."""

    def __init__(self, path, base=0):
        self.s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        for _ in range(200):
            try:
                self.s.connect(path)
                break
            except (FileNotFoundError, ConnectionRefusedError):
                time.sleep(0.05)
        else:
            raise SystemExit('simpos_live: no viewer at %s' % path)
        self.buf = b''
        self.base = base
        self.off = None         # the viewer's ms less ours, the largest seen
        self.last = base
        self.w = None           # the time of the next K, M or B (a W message)
        self.closed = False

    def mono(self):
        return int(time.monotonic() * 1000)

    def now(self):
        if self.off is None:
            return self.last
        return max(self.last, self.base + self.mono() + self.off)

    def stamp(self):
        v, self.w = self.w, None
        if v is not None:
            off = v - self.mono()
            self.off = off if self.off is None else max(self.off, off)
            t = self.base + v
        else:
            t = self.now()          # an older viewer: no stamp
        self.last = max(self.last, t)
        return self.last

    def send(self, data):
        if not self.closed:
            try:
                self.s.sendall(data)
            except OSError:
                self.closed = True

    def poll(self, timeout):
        """-> [(ms, type, args)] that came within TIMEOUT seconds."""
        if self.closed:
            return [(self.now(), 'X', [])]
        r, _, _ = select.select([self.s], [], [], timeout)
        if r:
            try:
                got = self.s.recv(65536)
            except OSError:
                got = b''
            if not got:
                self.closed = True
                return [(self.now(), 'X', [])]
            self.buf += got
        out = []
        while len(self.buf) >= 5:
            typ, n = chr(self.buf[0]), struct.unpack('>I', self.buf[1:5])[0]
            if len(self.buf) < 5 + n:
                break
            p, self.buf = self.buf[5:5 + n], self.buf[5 + n:]
            if typ == 'W':
                self.w = struct.unpack('>I', p[:4])[0]
            elif typ == 'K':
                out.append((self.stamp(), 'K', [p[0], struct.unpack('>H', p[1:3])[0]]))
            elif typ == 'M':
                out.append((self.stamp(), 'M', list(struct.unpack('>HH', p[:4]))))
            elif typ == 'B':
                b, d, x, y = struct.unpack('>BBHH', p[:6])
                out.append((self.stamp(), 'B', [b, d, x, y]))
            elif typ == 'C':
                # typed text (winview --text): one event a character
                t = self.stamp()
                for ch in text_chars(p.decode('utf-8', 'replace')):
                    out.append((t, 'C', [ord(ch)]))
            elif typ == 'V':
                # the clipboard bridge (2026-12-14, OURS): the host's
                # clipboard text, UTF-8
                out.append((self.now(), 'V', [p.decode('utf-8', 'replace')]))
            elif typ == 'Q':
                self.closed = True
                out.append((self.now(), 'X', []))
        return out


def attach_disk(argv, ok=True):
    """The host disk and the sources (psi/simpos_disk.py, 2026-12-14):
    `--disk DIR` (default ~/simpos-disk), `--disk FILE.img` (one volume in
    an image file, psi/simpos_volume.py), `--no-disk` (the tree in memory
    only, as before), `--no-sources` (no app or stand-in sources in the
    tree), `--held` (boot ignores the user's edits of the stand-ins and
    held apps).  OK False (a MENDELS or KL1 development session): neither,
    as before."""
    import simpos_disk
    if not ok:
        return
    FB.FS.SOURCES = '--no-sources' not in argv
    floppies = [argv[k + 1] for k, a in enumerate(argv[:-1]) if a == '--floppy']
    if floppies:
        # psi/floppy.py: a standard PSI's two drives
        if len(floppies) > 2 or not all(os.path.exists(p) for p in floppies):
            raise SystemExit('--floppy: one or two images (python3 -I psi/floppy.py new IMAGE ID makes one)')
        FB.FS.FLOPPIES = [os.path.abspath(p) for p in floppies] + [None] * (2 - len(floppies))
    if '--held' in argv:
        os.environ['SIMPOS_HELD'] = '1'
    if '--no-disk' not in argv:
        where = argv[argv.index('--disk') + 1] if '--disk' in argv else simpos_disk.DEFAULT_DISK
        if where.endswith('.img'):
            import simpos_volume
            FB.FS.DISK = simpos_volume.ImageDisk(where, interval=SYNC_S)
            say('the SIMPOS disk: volume %s in %s (python3 -I psi/simpos_volume.py ls, get, check, import)'
                % (FB.FS.DISK.volume.id, FB.FS.DISK.root))
            return
        FB.FS.DISK = simpos_disk.Disk(where, interval=SYNC_S)
        say('the SIMPOS disk: %s (files saved in SIMPOS are kept here; files put here appear '
            'at the next start)' % FB.FS.DISK.root)


def tell_disk():
    d = FB.FS.DISK
    if d is not None:
        for n in d.notices:
            if n not in d.told:
                d.told.add(n)
                say(n)


def live(argv):
    programs = [argv[i + 1] for i, a in enumerate(argv) if a == '--program']
    # a program's window over the debugger's two does not fit the save
    # memory (winfb BADSAVE): with --program the start is Login PIMOS
    # MENDELS is a session of its own (psi/mendels.py's boot): no start
    pimos = argv[argv.index('--pimos') + 1] if '--pimos' in argv else None
    if pimos and programs and 'mendels' not in programs:
        raise SystemExit('simpos_live: --pimos runs MENDELS (--program mendels) or alone')
    if pimos and not programs:
        # KL1 development (psi/kl1dev.py): PIMOS behind Login PIMOS, the
        # bare screen: the user opens the system menu
        start = argv[argv.index('--start') + 1] if '--start' in argv else 'none'
    elif 'mendels' in programs:
        start = argv[argv.index('--start') + 1] if '--start' in argv else 'none'
        if start != 'none':
            raise SystemExit('simpos_live: --program mendels has its own start: --start none')
    else:
        start = argv[argv.index('--start') + 1] if '--start' in argv else ('login' if programs else 'debugger')
    if '--login' in argv:
        if programs or pimos or '--start' in argv or '--pre' in argv:
            raise SystemExit('simpos_live: --login starts at the login prompt, with nothing started')
        TYPED_LOGIN[0], start = True, 'none'
    if programs and start == 'debugger':
        raise SystemExit('simpos_live: --program with --start debugger does not fit the save memory '
                         '(winfb BADSAVE): use --start login or none')
    record = argv[argv.index('--record') + 1] if '--record' in argv else None
    scale = argv[argv.index('--scale') + 1] if '--scale' in argv else '1'
    # neither MENDELS nor a KL1 development session (--pimos) attaches the
    # disk: their runs have their own exchange loop (no sync) and PIMOS's
    # tape/FEP view of me: stays as before (psi/readme/simpos_disk.md)
    attach_disk(argv, 'mendels' not in programs and not pimos)
    keys = argv[argv.index('--keys') + 1] if '--keys' in argv else 'host'
    if keys not in ('host', 'us'):
        raise SystemExit("simpos_live: --keys host (the default: the host's layout) or us")
    viewer = os.environ.get('WINVIEW', WINVIEW)
    if not os.path.exists(viewer):
        raise SystemExit('simpos_live: no viewer at %s: run tools/winview/build.sh first' % viewer)
    if '--pre' in argv:
        # a script's events before the viewer's (simpos_live `shots`)
        with open(argv[argv.index('--pre') + 1]) as f:
            pre, t_end, _pos = compile_script(f.read().splitlines())
        start = 'pre'
    else:
        pre, t_end, _pos = compile_script(STARTS[start])
        for prog in programs:
            t_end += 1
            pre.append((t_end, 'S', [prog]))
    d = tempfile.mkdtemp(prefix='simpos_live')
    extra = [argv[i + 1] for i, a in enumerate(argv) if a == '--viewer-arg']
    # the frame at its full size (owner 2026-12-14: "don't compress the
    # window to fit the screen, I can move it to a larger screen"); --fit
    # shrinks it to the display as before (OURS)
    if '--fit' not in argv and '--no-fit' not in extra:
        extra = ['--no-fit'] + extra
    if keys == 'host':
        extra = ['--text'] + extra      # THE LAYOUT (the module header)
    vp = subprocess.Popen([viewer, 'v.sock', '--scale', scale] + extra, cwd=d)
    cwd = os.getcwd()
    os.chdir(d)                         # the socket's path is short (sun_path)
    try:
        v = Viewer('v.sock', t_end + 1)
    finally:
        os.chdir(cwd)
    taken = list(pre)       # the session's events so far, all of them taken well
    head = '# a live session (--start %s%s)\n' % (start, ''.join(' --program ' + p for p in programs))
    try:
        sessions(v, taken, programs, pimos)
    finally:
        if record:
            write_events(record, taken, head)
            say('recorded %d events in %s' % (len(taken), record))
        if vp.poll() is None:
            vp.terminate()
        vp.wait()
        import shutil
        shutil.rmtree(d, ignore_errors=True)
    return 0


def sessions(v, taken, programs, pimos=None):
    """Run the session on viewer V until it closes.  A refusal (a menu
    item whose class is not stood in, a goal the stand-ins refuse) takes
    back the batch that met it: the session runs again from the boot
    without it (OURS).  TAKEN: the events so far, all of them taken well.
    -> the number of take-backs."""
    backs = 0
    while True:
        stop, sess, screen, failed_from = live_run(v, taken, programs, pimos)
        if stop is None or v.closed or stop.cause == 'would suspend':
            return backs
        msg = '%s: %s' % (stop.cause, stop.detail)
        say('the PSI refused: %s' % msg)
        say('  at %s' % ' < '.join(sess.psi.where(6)))
        if failed_from is None:
            say('the refusal came while replaying events that ran before: stopping')
            screen.set_title('SIMPOS STOPPED: ' + msg[:100])
            while not v.closed:
                v.poll(0.2)
            return backs
        del taken[failed_from:]
        backs += 1
        say('taking back the last batch of events: the session runs again without it')
        v.send(message('T', ('SIMPOS: refused (%s) - taken back' % msg[:80]).encode()))


def live_run(v, taken, programs, pimos=None):
    """One run of the session: TAKEN replayed (the screen held), then the
    viewer's events, appended to TAKEN as they are taken.  -> (the stop,
    the session, its screen, the index in TAKEN of the batch the stop met,
    None if it met a replayed one)."""
    inp = Input()
    screen = Screen(None)
    say('booting the stand-in SIMPOS (kl0)%s...' % (', replaying %d events' % len(taken) if taken else ''))
    if pimos and not programs:
        v.send(message('T', b'PIMOS: loading the checkpoint, then its boot (about 40 s)'))
    sess = make_session(screen, programs, pimos)
    tell_disk()
    # the font editor's system-menu item, after `pattern editor` (owner
    # 2026-12-14 "do recommended": permanent in the live session; the
    # replay/test boots keep the held login.com; psi/readme/font_editor.md
    # decision 2) (OURS)
    if isinstance(sess, Session) and '--no-font-editor' not in sys.argv:
        import font_editor
        font_editor.install(sess.m)
    # the PSI graphics tool, the formula editor and Edips (2026-12-27,
    # psi/readme/drawing.md, formula.md, edips.md), after it
    if isinstance(sess, Session) and '--no-rcn-tools' not in sys.argv:
        import drawing
        import edips
        import formula
        for tool in (drawing, formula, edips):
            tool.install(sess.m)
        # the magnetic tape manipulator and the system tracer (2026-12-27,
        # psi/readme/magnetic_tape.md, system_tracer.md); --tape FILE.tap: the
        # tape image on the drive
        import magtape
        import kl0_tracer
        for tool in (magtape, kl0_tracer):
            tool.install_item(sess.m)
        if '--tape' in sys.argv:
            sess.m.tape = os.path.abspath(os.path.expanduser(sys.argv[sys.argv.index('--tape') + 1]))
    replayed = file_source(list(taken), inp)
    st = dict(replay=True, start=len(taken), last=None)

    def next_batch():
        if st['replay']:
            b = replayed()
            if b is not None:
                return b
            st['replay'] = False
            screen.sink = v.send
            screen.flush()
            v.send(message('T', getattr(sess, 'title', 'SIMPOS (kl0 stand-ins)').encode()))
        while True:
            for ev in v.poll(POLL_S):
                if ev[1] == 'X':
                    # the viewer closed: what the adapter holds goes in
                    # first (a click not yet decided, a held move)
                    inp.ad.quiet(final=True)
                    out = [e for _t, e in inp.ad.out]
                    inp.ad.out = []
                    if out:
                        st['last'] = st['start']
                        taken.append((ev[0], 'Q', []))
                        st['start'] = len(taken)
                        return out
                    return None
                taken.append(ev)
                inp.take(ev)
            now = v.now()
            out = inp.quiet(now)
            # the printer (psi/spooler.py) prints a page while nobody does
            # anything too
            pr = getattr(sess.m, 'printer', None)
            if pr is None or not pr.online or pr.since is None:
                st['page'] = None
            elif st.get('page') is None or st['page'][0] is not pr.now:
                st['page'] = (pr.now, now)
            if out or st['page'] and now - st['page'][1] >= PAGE_MS:
                st['last'] = st['start']
                taken.append((now, 'Q', []))
                st['start'] = len(taken)
                return out
    stop = sess.run(next_batch)
    if st['replay'] and screen.sink is None:
        screen.sink = v.send
        screen.flush()
    return stop, sess, screen, st['last']


def shots(script, out):
    """Each `# stage NAME` of SCRIPT: its events up to the mark run
    headless through `live` and the real viewer (SDL's dummy driver; the
    events up to the script's last `start` given as --pre, the rest
    pushed by winview's --events), and winview's own --dump of its last
    frame, checked against an in-process replay of the same events, is
    written as OUT/live_NAME.png."""
    import hashlib
    import shutil
    with open(script) as f:
        lines = f.read().splitlines()
    starts = [i for i, ln in enumerate(lines) if ln.split()[:1] == ['start']]
    cut = starts[-1] + 1 if starts else 0
    programs = sorted({lines[i].split()[1] for i in starts})
    d = tempfile.mkdtemp(prefix='simpos_shots')
    try:
        pre = os.path.join(d, 'pre.script')
        with open(pre, 'w') as f:
            f.write('\n'.join(lines[:cut]) + '\n')
        for i, ln in enumerate(lines):
            if not ln.startswith('# stage ') or i < cut:
                continue
            name = ln.split()[2]
            pe, t, _p = compile_script(lines[:cut])
            ev, _t, _p = compile_script(lines[cut:i], t)
            evf, dump = os.path.join(d, name + '.events'), os.path.join(d, name + '.pbm')
            write_events(evf, ev)
            cmd = [sys.executable, '-I', os.path.abspath(__file__), 'live', '--pre', pre]
            for prog in programs:
                cmd += ['--program', prog]
            for a in ('--events', evf, '--dump', dump, '--linger', '10000'):
                cmd += ['--viewer-arg', a]
            r = subprocess.run(cmd, env=dict(os.environ, SDL_VIDEODRIVER='dummy'),
                               capture_output=True, text=True)
            if r.returncode or not os.path.exists(dump) or 'refused' in r.stderr:
                raise SystemExit('simpos_live shots: %s failed:\n%s' % (name, r.stderr[-2000:]))
            with open(dump, 'rb') as f:
                got = f.read()
            peer = Peer()
            replay(pe + ev, peer)
            if got != peer.pbm():
                raise SystemExit('simpos_live shots: %s: the viewer\'s dump is not the replay\'s frame' % name)
            fr = winfb.Frame()
            fr.rows = list(peer.rows)
            path = os.path.join(out, 'live_%s.png' % name)
            with open(path, 'wb') as f:
                f.write(windev.png_bytes(fr))
            print(path, hashlib.sha256(got).hexdigest())
    finally:
        shutil.rmtree(d, ignore_errors=True)
    return 0


def main(argv):
    if argv[:1] == ['live']:
        return live(argv[1:])
    if argv[:1] == ['shots'] and len(argv) == 3:
        return shots(argv[1], argv[2])
    if argv[:1] == ['compile'] and len(argv) == 3:
        with open(argv[1]) as f:
            evs, _t, _p = compile_script(f.read().splitlines())
        write_events(argv[2], evs, '# compiled from %s\n' % os.path.basename(argv[1]))
        return 0
    if argv[:1] == ['replay'] and len(argv) >= 3:
        events = read_events(argv[1])
        sink = None
        v = None
        if '--view' in argv:
            v = Viewer(argv[argv.index('--view') + 1])
            sink = v.send
        peer = Peer()

        def both(data):
            peer(data)
            if sink:
                sink(data)
        pimos = argv[argv.index('--pimos') + 1] if '--pimos' in argv else None
        sess, stop, inp = replay(events, both, pimos=pimos)
        with open(argv[2], 'wb') as f:
            f.write(peer.pbm())
        same = peer.pbm() == sess.dev.frame.pbm()
        print('stop: %s' % ('%s: %s' % (stop.cause, stop.detail) if stop else None))
        print('batches: %d; messages: %r; input errors: %d' % (len(sess.batches), peer.counts, inp.errors))
        print('viewer frame sha256 %s, %d dots; = the device frame: %s'
              % (windev.pbm_sha256(sess.dev.frame) if same else
                 __import__('hashlib').sha256(peer.pbm()).hexdigest(),
                 sum(bin(r).count('1') for r in peer.rows), same))
        return 0 if same else 1
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
