#!/usr/bin/env python3
"""Several PIMOS windows on one terminal (row 10 of
docs/native_full_support.md), for demo.py --shell.  All OURS: PIMOS sees
only fep.py's answers, which are the same whoever looks at the windows.

One window at a time is the one you type into, and its text is printed
as it is: at first the login's console (PIMOS CONSOLE), then whichever
window waits for your line (the Listener makes a window of its own, a
program's `<= window("in")` another).  A line says so when it changes:

    [now in window 2 KL1 Listener]

Every other window is a stream of labelled lines:

    [3 out] a line PIMOS wrote in window 3, whose title is `out`
    [3 out: opened, 47 x 14 at (248,248)]        and what else happened to it

The number is Fep.window's, never used again in a session.  A menu (the string I/O example's, row 27: a window of the FEP's own
program, not of PIMOS) shows its items, one a line; typing an item's name
chooses it, in place of the mouse.  Text that
is no part of a window (the login's own lines, the shutdown dialogue's
standard-I/O window) is printed as it is.

Lines typed at demo.py that begin with `%window` are for this module,
not for PIMOS (the mouse's work on a PSI):

    %window             list the windows; * marks the one that gets what
                        is typed when chosen
    %window N           (or its title) choose window N: lines typed and Control-C go to
                        it; its pane is drawn: a frame of its size, with
                        the end of its text buffer
    %window 0           back to no choice: the first window that waits
"""
import fep as fepm


def label(w):
    title = fepm.unjis(w['title']).strip()     # the Listener's begins with a space
    return '%d %s' % (w['num'], title) if title else '%d' % w['num']


def name(w):
    """in the brackets of a line: `2 out`, `window 2` without a title (not
    a bare 2: [2] is the Listener's prompt)"""
    return label(w) if w['title'] else 'window %d' % w['num']


def pane(w, text):
    """The window drawn: its title, and the last lines of its text
    buffer in a frame of its characters x lines"""
    cols, rows = w['size']
    lines = []
    for ln in text.split('\n'):
        lines += [ln[i:i + cols] for i in range(0, len(ln), cols)] or ['']
    if len(lines) > 1 and lines[-1] == '' and len(lines) > rows:
        lines.pop()                 # the empty line the cursor waits on
    lines = (lines[-rows:] + [''] * rows)[:rows]
    head = ('+- ' + label(w) + ' ').ljust(cols + 1, '-')[:max(cols + 1, 4)] + '+'
    return '\n'.join([head] + ['|' + ln.ljust(cols) + '|' for ln in lines] + ['+' + '-' * cols + '+'])


class Windows:
    """What to print for a Fep's new log entries and window notes."""

    def __init__(self, dev):
        self.dev = dev
        self.log_at = len(dev.log)
        self.note_at = len(dev.__dict__.setdefault('window_notes', []))
        self.partial = {}           # device id -> the unfinished line kept back
        self.names = {}             # device id -> its record, as last noted
        self.opened = set()         # device ids whose `opened` line is printed
        self.cur = None             # the window typed into (None: the first one made)
        self.said = None            # the window last named by a `now in` line
        self.before = []            # the windows typed into before this one

    def record(self, d):
        return self.names.get(d) or self.dev.window(d)

    def new(self, final=False):
        """[(plain?, text)] since the last call, in order.  plain: the
        text of the window typed into, as it is; else whole lines about
        or from another.  final: the machine has gone quiet, so the
        window that waits for a line becomes the one typed into, and
        the others' unfinished lines come out"""
        out = []
        log, notes = self.dev.log, self.dev.window_notes
        while self.log_at < len(log) or self.note_at < len(notes):
            if self.note_at < len(notes) and notes[self.note_at][0] <= self.log_at:
                _at, d, what, w = notes[self.note_at]
                self.note_at += 1
                out += self.note(d, what, w)
                continue
            d, text = log[self.log_at]
            self.log_at += 1
            if d not in self.names and d not in self.dev.windows:
                out.append((True, text))        # no window's
            elif d == self.cur:
                out += self.now() + [(True, text)]
            else:
                out += self.open(d)
                whole, nl, rest = (self.partial.pop(d, '') + text).rpartition('\n')
                if nl:
                    out.append((False, self.lines(d, whole)))
                if rest:
                    self.partial[d] = rest
        if final:
            out += self.typed()
            if self.cur in self.partial:
                out.append((True, self.partial.pop(self.cur)))
            for d in sorted(self.partial):
                out += self.rest(d)
        return out

    def typed(self):
        """A line is about to go to PIMOS: what to print when the window
        that gets it is not the one typed into last"""
        g = self.dev.getl_device()
        if g not in self.dev.windows or g == self.cur:
            return []
        self.before.append(self.cur)
        self.cur = g
        self.opened.add(g)
        return self.now()

    def now(self):
        if self.said == self.cur:
            return []
        self.said = self.cur
        return [(False, '[now in window %s]\n' % label(self.record(self.cur)))]

    def lines(self, d, text):
        tag = '[%s] ' % name(self.record(d))
        return ''.join(tag + ln + '\n' for ln in text.split('\n'))

    def open(self, d):
        if d in self.opened:
            return []
        self.opened.add(d)
        if d not in self.names:     # (asking Fep.window of a closed one makes a record)
            self.names[d] = dict(self.dev.window(d))
        w = self.names[d]
        return [(False, '[%s: opened, %d x %d at (%d,%d)]\n' % ((name(w),) + w['size'] + w['at']))]

    def note(self, d, what, w):
        old = self.names.get(d)
        self.names[d] = w
        if what == 'create':
            self.opened.discard(d)
            self.partial.pop(d, None)
            if self.cur is None:
                self.cur = self.said = d
                self.opened.add(d)
            return []
        said = {'beep': 'beep', 'clear': 'cleared', 'hidden': 'under the other windows',
                'off': 'off the screen', 'close': 'closed', 'shown': 'shown',
                'nochoice': 'no such item, nothing chosen',
                'buffer': 'text buffer %s' % fepm.unjis(w['buffer']),
                'size': '%d x %d at (%d,%d)' % (w['size'] + w['at'])}.get(what)
        out = []
        if what in ('shown', 'beep', 'clear', 'hidden', 'buffer'):
            out += self.open(d)     # an untitled window's first sign of life
        if what in ('clear', 'buffer', 'close'):
            out += self.rest(d)     # what was there before
        if what == 'close':
            del self.names[d]
            if d == self.cur:
                # back to the one typed into before, if still there
                self.before = [x for x in self.before if x in self.names]
                self.cur = self.before.pop() if self.before else None
            if d not in self.opened:
                return []
        elif what == 'title':
            said = 'was %s' % name(old) if old and old['title'] != w['title'] and (
                old['title'] or d != self.cur) else None
        if what in ('size', 'title') and d not in self.opened or what == 'shown' and out or \
                what in ('size', 'shown') and d == self.cur:
            said = None
        return out + ([(False, '[%s: %s]\n' % (name(w), said))] if said else [])

    def rest(self, d):
        """the unfinished line of window d kept back (a prompt), as a line"""
        return [(False, self.lines(d, self.partial.pop(d)))] if d in self.partial else []

    # ---- what the user types about windows ----

    def command(self, line):
        """`%window ..`: the text to print"""
        dev = self.dev
        by_num = {dev.window(d)['num']: d for d in dev.windows}     # and by title, below
        arg = line.split()[1:]
        focus = getattr(dev, 'focus', None)
        if not arg:
            out = []
            for _n, d in sorted(by_num.items()):
                w = dev.window(d)
                out.append('%s [%s] %d x %d at (%d,%d), %s%s\n' % (
                    ('*' if d == focus else ' ', label(w)) + w['size'] + w['at'] + (
                        {'off': 'off the screen', 'hidden': 'under the others', 'shown': 'shown'}[w['state']],
                        ', waits for a line' if dev.held.get(d) == 'getl' else '')))
            return ''.join(out)
        if arg == ['0']:
            dev.focus = None
            return '    [what you type goes to the first window that waits]\n'
        arg = ' '.join(arg)
        for d in [by_num[n] for n in sorted(by_num)]:
            by_num[fepm.unjis(dev.window(d)['title']).strip()] = d      # the newest of a title
        if (int(arg) if arg.isdigit() else arg) not in by_num:
            return '    [no such window; %window lists them]\n'
        d = by_num[int(arg) if arg.isdigit() else arg]
        dev.focus = d
        w = dev.window(d)
        return pane(w, dev.buffer(w['buffer'])[0]) + \
            '\n    [what you type goes to window %s; %%window 0 ends that]\n' % label(w)

    def refuses(self):
        """Why a typed line cannot be given to PIMOS now, or None: the
        window chosen does not wait for one.  A choice whose window has
        closed is dropped."""
        dev = self.dev
        focus = getattr(dev, 'focus', None)
        if focus is None:
            return None
        if focus not in dev.windows:
            dev.focus = None
            return None
        if dev.held.get(focus) == 'getl':
            return None
        return ('    [window %s does not wait for a line: not sent; %%window 0, or another window]\n'
                % label(dev.window(focus)))
