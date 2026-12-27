#!/usr/bin/env python3
"""Draw ref/native's windows as PNGs, from a demo.py --shell transcript
(the out_NAME.txt that ref/native/shell_check.py --out writes).

    python3 ref/native/winpng.py OUT.txt --at LINE PNG [--at LINE PNG ...]

Each --at draws the screen as it stands after transcript line LINE
(1-based): every labelled window open then (ref/native/windows.py's
stream: `[N TITLE: opened, C x R at (X,Y)]`, `[N TITLE] text`,
`[N TITLE: closed]`), and the lines PIMOS printed unlabelled into the
window being typed into (`[now in window N ...]`), drawn in the order
opened, the last on top.  The login's console (window 1) has no
geometry in the stream and is not drawn.

ALL OURS (a viewer, as windows.py is): PIMOS sees only fep.py's
answers.  The look follows psi/winshot.py's screens (a dotted desktop,
a framed window, its title over a rule, text in 11 x 14 cells), drawn
with psi/winfb.py's frame (1,280 x 1,024).  Fonts as psi/windev.py's
ladder (agent_rules "Fonts: greatest fidelity, no boxes"): test_11
(HELD), then b_8_14's row 0x21 symbols (HELD), then M+ kanji_11 (free
JIS font at test_11's size), then held kanji_16 scaled.  A character no
rung holds is a FINDING: the script names it and exits 1, never drawing
a box.  psi/ is read only (imported), never written.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PSI = os.path.join(HERE, '..', '..', 'psi')
sys.path.insert(0, PSI)
sys.path.insert(0, os.path.join(HERE, '..', 'pimm'))
import fep as fepm  # noqa: E402
import winfb  # noqa: E402

CW, CH = 11, 14                     # test_11's cell
LABEL = re.compile(r'^\[(\d+) ([^\]:]*?)(?:: ([^\]]*))?\] ?(.*)$')
NOW = re.compile(r'^\[now in window (\d+)')
OPENED = re.compile(r'opened, (\d+) x (\d+) at \((-?\d+),(-?\d+)\)')


def replay(lines):
    """The windows after LINES: {num: dict(title, cols, rows, x, y, text,
    order)} for those open, the order each was opened in."""
    wins, cur, order = {}, None, 0
    for ln in lines:
        ln = ln.rstrip('\n')
        m = NOW.match(ln)
        if m:
            cur = int(m.group(1))
            continue
        m = LABEL.match(ln)
        if m:
            num, title, event, text = int(m.group(1)), m.group(2), m.group(3), m.group(4)
            if event is None:
                if num in wins:
                    wins[num]['text'].append(text)
                continue
            o = OPENED.match(event)
            if o:
                order += 1
                wins[num] = dict(title=title, cols=int(o.group(1)), rows=int(o.group(2)),
                                 x=int(o.group(3)), y=int(o.group(4)), text=[], order=order)
            elif event == 'closed':
                wins.pop(num, None)
            continue
        if ln.startswith(('+', '|', '    [')):     # a %window pane, demo.py's notes
            continue
        if cur in wins:
            wins[cur]['text'].append(ln)
    return wins


_LADDER = None


def ladder():
    global _LADDER
    if _LADDER is None:
        import kanji11_font
        import windev
        _LADDER = [('test_11', winfb.test_11()), ('b_8_14', kanji11_font.held_partner()),
                   ('kanji_11', kanji11_font.font()), ('kanji_16 scaled', windev.scaled_font())]
    return _LADDER


def glyph(code):
    for i, (name, f) in enumerate(ladder()):
        if i == 0 and not winfb.jis_indexable(code):
            continue
        if code in f.records:
            return f
    return None


def draw(wins, path):
    fr = winfb.Frame()
    for y in range(winfb.H):            # the desktop: a dot every 4 x 4 (OURS)
        if y % 4 == 0:
            for x in range(y % 8 // 2, winfb.W, 4):
                fr.fill(x, y, 1, 1, 0)
    missing = []
    for w in sorted(wins.values(), key=lambda w: w['order']):
        iw, ih = w['cols'] * CW, w['rows'] * CH
        ww, wh = iw + 4, ih + CH + 8
        x, y = max(0, w['x']), max(0, w['y'])
        fr.fill(x, y, ww, wh, 0)
        fr.fill(x + 2, y + 2, ww - 4, wh - 4, 1)       # a 2-dot frame
        fr.fill(x + 2, y + CH + 3, ww - 4, 1, 0)       # the rule under the title
        rows = []
        for t in w['text']:
            rows += [t[i:i + w['cols']] for i in range(0, len(t), w['cols'])] or ['']
        rows = rows[-w['rows']:]
        for j, t in enumerate([w['title'][:w['cols']]] + rows):
            ty = y + 2 + j * CH + (3 if j else 0)
            for i, ch in enumerate(t):
                if ch == ' ':
                    continue
                try:
                    b = fepm.jis(ch)                   # as fep.py sends PIMOS's text
                except KeyError:
                    missing.append((ch, 0))
                    continue
                code = b[0] << 8 | b[1]
                f = glyph(code)
                if f is None:
                    missing.append((ch, code))
                    continue
                fid = 1
                fr.fonts[fid] = f
                fr.glyph(fid, code, x + 2 + i * CW, ty, 0)
    if missing:
        for ch, code in sorted(set(missing)):
            print('winpng: FINDING %r (JIS %04x) in no font of the ladder' % (ch, code))
        return False
    import windev
    with open(path, 'wb') as fh:
        fh.write(windev.png_bytes(fr))
    return True


def main(argv):
    if len(argv) < 4 or '--at' not in argv:
        print(__doc__)
        return 2
    lines = open(argv[1], encoding='utf-8').readlines()
    ok = True
    i = 2
    while i < len(argv):
        if argv[i] != '--at':
            print('winpng: expected --at LINE PNG, got %r' % argv[i])
            return 2
        at, path = int(argv[i + 1]), argv[i + 2]
        wins = replay(lines[:at])
        if draw(wins, path):
            print('winpng: %s (line %d: %s)' % (os.path.relpath(path), at, ', '.join(
                '%d %s' % (n, w['title']) for n, w in sorted(wins.items())) or 'no window'))
        else:
            ok = False
        i += 3
    return 0 if ok else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv))
