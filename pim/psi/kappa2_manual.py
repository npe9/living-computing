#!/usr/bin/env python3
"""The typewriter text of the Kappa Manual (kappa2.doc.ps of the held
archive, ICOT 3rd lab. Kappa Team, August 7, 1992), read at run time.  OURS.

    python3 -I psi/kappa2_manual.py PAGE    the page's typewriter lines

The file is dvi2ps output: `X Y p` moves, `N r` moves right, `(text)s`
shows, `fK SF` selects a font.  The manual's examples are in its one
typewriter font, f31, whose every character is 21.793 dots wide (each
glyph's last number), so a character's column is its x over that width,
counted from the page's left-most typewriter character.  Nothing of the
manual is in the repository but the archive itself (IFS_MANIFEST.md).
"""
import re
import sys

MEMBER = 'kappa2.doc.ps'
FONT, WIDTH = 'f31', 21.793
TOKEN = re.compile(r'\((?:\\.|[^\\)])*\)s|(-?\d+) (-?\d+) p\b|(-?\d+) r\b|(f\d+) SF|<[0-9A-Fa-f\s]*>')
_PAGES = None


def _pages():
    global _PAGES
    if _PAGES is None:
        import kappa2
        d = kappa2.archive()[MEMBER].decode('latin-1')
        parts = re.split(r'^%%Page: (\d+) \d+$', d, flags=re.M)
        _PAGES = {int(parts[i]): parts[i + 1] for i in range(1, len(parts), 2)}
    return _PAGES


def _string(s):
    return re.sub(r'\\([0-7]{1,3}|.)', lambda m: chr(int(m[1], 8)) if m[1][0] in '01234567' else m[1], s)


def lines(page):
    """The typewriter lines of PAGE, top down"""
    font, x, y, got = None, 0.0, 0, {}
    for m in TOKEN.finditer(_pages()[page]):
        t = m[0]
        if t[0] == '(':
            s = _string(t[1:-2])
            if font == FONT:
                for i, c in enumerate(s):
                    got.setdefault(y, []).append((x + i * WIDTH, c))
                x += len(s) * WIDTH
        elif m[1]:
            x, y = float(m[1]), int(m[2])
        elif m[3]:
            x += int(m[3])
        elif m[4]:
            font = m[4]
    left = min(p for row in got.values() for p, _ in row)
    out = []
    for y in sorted(got):
        row = {round((p - left) / WIDTH): c for p, c in got[y]}
        out.append(''.join(row.get(i, ' ') for i in range(max(row) + 1)))
    return out


def schema():
    """5.1.3 "Example of Schema": gene(primitive, ...)"""
    ls = lines(13)
    at = next(i for i, s in enumerate(ls) if s.lstrip().startswith('gene(primitive'))
    return outdented(ls[at:])


def records():
    """5.3.2 "Example of Value List": the two records of gene, over the turn
    of the page"""
    ls = lines(14)
    at = next(i for i, s in enumerate(ls) if s.startswith('{ 1,') or s.strip() == '{ 1,')
    more = lines(15)
    end = max(i for i, s in enumerate(more) if s.strip() in ('}.', '}'))
    return ls[at:] + more[:end + 1]


def user_definition():
    """8.8 (e): the sample file "user:kappa>user.def\""""
    ls = lines(31)
    at = next(i for i, s in enumerate(ls) if s.strip().startswith('user_definition('))
    end = next(i for i in range(at, len(ls)) if ls[i].strip() == ')')
    return outdented(ls[at:end + 1])


def outdented(ls):
    n = min(len(s) - len(s.lstrip()) for s in ls if s.strip())
    return [s[n:] for s in ls]


if __name__ == '__main__':
    print('\n'.join(lines(int(sys.argv[1]))))
