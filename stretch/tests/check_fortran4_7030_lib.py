#!/usr/bin/env python3
"""check_fortran4_7030_lib.py -- what the check_fortran4_7030_*.py tests share:
the SMAC expansion and assembly of a phase, its input and output records, and a
run on the emulator's binary."""
import bisect
import hashlib
import os
import pickle
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'strap'))
import smac                                                      # noqa: E402
import strap_asm                                                 # noqa: E402
from charsets import IQS                                         # noqa: E402

DECKS = os.path.join(HERE, '..', 'decks')
EMU = os.path.join(HERE, '..', 'emu', 'target', 'release', 'stretch-emu')
CACHE = os.path.join(tempfile.gettempdir(), 'fortran4_7030_cache')
# The host writes % for a compiler's storage and # for a temporary; the 7030's
# character sets have neither, so they go as & and ?, which FORTRAN has not.
IQS = dict(IQS)
IQS['%'], IQS['#'] = IQS.pop('&'), IQS.pop('?')
INV = {v: k for k, v in IQS.items()}
M64 = (1 << 64) - 1


def deck(name):
    return open(os.path.join(DECKS, 'fortran4_7030_%s.smac' % name)).read()


def macros():
    return smac.Library().load(''.join(l + '\n' for l in deck('macros').splitlines()
                                       if not l.startswith('!')))


def cards(text):
    """The repository's deck form (a name in column 1, '!' comments) as cards."""
    return [' ' + l.split('  !')[0].rstrip() for l in text.splitlines()
            if l.strip() and not l.startswith('!')]


class Program:
    """A phase with the resident part: words, symbols, start."""

    def __init__(self, text):
        key = hashlib.sha256((text + deck('macros')
                              + open(strap_asm.__file__).read()).encode()).hexdigest()
        path = os.path.join(CACHE, key)
        if os.path.exists(path):
            self.words, self.syms, self.start, self.strap = pickle.load(open(path, 'rb'))
            return
        self.strap = '\n'.join(c[1:] for c in smac.expand(macros(), '\n'.join(cards(text)))) + '\n'
        prog = strap_asm.assemble(self.strap)
        self.words, self.syms, self.start = dict(prog.words), dict(prog.symtab), prog.end_pc
        os.makedirs(CACHE, exist_ok=True)
        with open(path + '.new%d' % os.getpid(), 'wb') as f:
            pickle.dump((self.words, self.syms, self.start, self.strap), f)
        os.rename(f.name, path)

    def word(self, name):
        return self.syms[name] // 64


def phase(name, edit=lambda text: text):
    return Program(edit(deck('lib') + deck(name)))


# ---- records --------------------------------------------------------------
def record_words(lines):
    """The phases' text as the 7030 has it: a word (length in bits; words to the
    next), then IQS characters, eight to a word; a zero word at the end."""
    out = []
    for l in lines:
        b = bytes(IQS[c] for c in l)
        n = (len(b) + 7) // 8
        b = b.ljust(8 * n, b'\0')
        out.append((8 * len(l)) << 40 | (n + 1) << 14)
        out += [int.from_bytes(b[k:k + 8], 'big') for k in range(0, len(b), 8)]
    return out + [0]


def record_lines(mem, at):
    out = []
    while mem.get(at, 0) >> 40:
        n, step = mem[at] >> 40, (mem[at] >> 14) & 0x3FFFF
        b = b''.join((mem[a]).to_bytes(8, 'big') for a in range(at + 1, at + step) if a in mem)
        out.append(''.join(INV.get(c, '?') for c in b[:n // 8]))
        at += step
    return out


def card_words(cards_):
    out = []
    for c in cards_:
        b = bytes(IQS[x] for x in c.ljust(80)[:80])
        out += [int.from_bytes(b[k:k + 8], 'big') for k in range(0, 80, 8)]
    return out


class Result:
    def __init__(self, mem, prog, text):
        self.mem, self.text = mem, text
        cell = lambda n: mem.get(prog.word(n), 0)                # noqa: E731
        self.err = cell('ERRC') >> 46
        self.card = cell('ERCARD') >> 46
        self.done = cell('DONE') >> 46
        m = re.search(r'stretch-emu: (\d+) instructions', text)
        self.steps = int(m.group(1)) if m else -1
        self.halted = 'step cap' not in text and 'UNSUPPORTED' not in text


def run(prog, words, dump, cap=20000000, extra=()):
    """Runs on the emulator's binary.  dump: [(first word, count)]."""
    inp = ['word %d %x' % (a, w) for a, w in prog.words.items()]
    inp += ['word %d %x' % (a, w) for a, w in words.items()]
    inp += ['start %d' % (prog.start), 'cap %d' % cap]
    inp += ['dump %d %d' % (prog.word('ERRC'), 8)] + ['dump %d %d' % d for d in dump] + list(extra)
    r = subprocess.run([EMU], input='\n'.join(inp) + '\n', capture_output=True, text=True)
    mem = {int(a): int(v, 16) for a, v in re.findall(r'MEMDUMP (\d+) ([0-9a-f]+)', r.stdout)}
    res = Result(mem, prog, r.stdout + r.stderr)
    return res


def run_phase(prog, lines=None, words=None, cap=20000000):
    """One phase over records (lines) or over words at INFILE; (result, lines)."""
    a, b, e = (prog.syms[x] // 64 for x in ('TEXTA', 'TEXTB', 'TEXTE'))
    data = record_words(lines) if lines is not None else words
    if len(data) > b - a:
        raise OverflowError('%d words of input' % len(data))
    res = run(prog, {a + k: w for k, w in enumerate(data)}, [(b, e - b)], cap)
    return res, record_lines(res.mem, b) if res.done else []


def trace(prog, words, cap=2000000, last=60, flow=False):
    """For debugging: the last instructions run, with the nearest symbol."""
    a = prog.word('TEXTA')
    inp = ['word %d %x' % x for x in prog.words.items()]
    inp += ['word %d %x' % (a + k, w) for k, w in enumerate(words)]
    inp += ['start %d' % (prog.start), 'cap %d' % cap, 'trace']
    r = subprocess.run([EMU], input='\n'.join(inp) + '\n', capture_output=True, text=True)
    code = sorted((v, k) for k, v in prog.syms.items() if isinstance(v, int)
                  and 64 * prog.word('START') <= v < 64 * prog.word('STACKB'))
    out, was = [], None
    for l in r.stderr.splitlines():
        m = re.match(r'(?:INT)?\s+(\d+)\.(\d+) ', l)
        if not m:
            continue
        at = int(m.group(1)) * 64 + int(m.group(2))
        i = bisect.bisect(code, (at, '~')) - 1
        name = code[i][1]
        if flow and name == was:
            continue
        was = name
        x = re.search(r'val: (\d+), neg: (\w+), flag: \w+, spare: 0, count: (\d+)', l)
        x = '%s%d.%d,%s' % ('-' if x[2] == 'true' else '', *divmod(int(x[1]), 64), x[3]) if x else ''
        out.append('%-7s+%4.1f %s %s' % (name, (at - code[i][0]) / 64, l[13:42], x))
    return out[-last:]


def units():
    """[(name, Unit)]: C22-6751's example programs, the five real decks, and the
    FORTRAN units of decks/dtic's HAS and IMSCAT (as check_dtic_imscat.py has it)."""
    import check_dtic_imscat
    import check_fortran4_smac as S
    import fortran4
    out = []
    for name, us in S.groups():
        out += [('%s/%s' % (name, u.name), u) for u in us]
    path = os.path.join(DECKS, 'dtic', 'ad0642369_has.cards')
    has = fortran4.compile_deck([l.rstrip('\n') for l in open(path)])
    out += [('has/' + u.name, u) for u in has]
    return out + [('imscat/' + u.name, u) for u in check_dtic_imscat.units() if hasattr(u, 'ph3')]


# ERRC's codes and the host's messages (docs/fortran4_7030.md)
CODES = [
    (1, 'a continuation card with no statement'),
    (2, 'columns 1-5 of a continuation card'), (3, 'more than nine continuation cards'),
    (4, 'statement number .* *$'), (5, 'an alphameric field runs past'),
    (6, 'parentheses do not balance'), (7, "cannot read ['\"]"), (8, 'the name .* more than six'),
    (9, '.* where .* is needed'), (10, '.* after an expression'), (11, 'two operators in sequence'),
    (12, 'a fixed point constant has more than 11'), (13, '.* where a quantity is needed'),
    (14, 'cannot read the list item'), (15, 'cannot read the indexing'),
    (16, 'only variables may be listed .* *$'), (17, 'a DO parameter must be'),
    (18, 'an input-output unit must be a constant'), (19, 'a format must be'),
    (20, 'cannot read the declaration'), (21, 'more than three dimensions'),
    (22, 'cannot read the name'), (23, 'a logical IF may not hold'),
    (24, 'cannot read the DO statement'), (25, 'a FUNCTION has at least'),
    (26, 'a DIMENSION entry has no subscripts'), (27, 'cannot read the FREQUENCY'),
    (28, 'not a statement of C22-6751'), (29, 'cannot read the COMMON'),
    (30, 'cannot read the EQUIVALENCE statement'), (31, 'cannot read the EQUIVALENCE entry'),
    (32, 'an EQUIVALENCE set has one entry'), (33, 'cannot read the DATA statement'),
    (34, 'a DATA list has no data'), (35, 'a DATA literal must be a constant'),
    (36, 'cannot read the GO TO or ASSIGN'),
]


def code_of(text):
    """The code of a host message; 13 before 9, whose text it also fits."""
    for n, r in sorted(CODES, key=lambda c: c[0] == 9):
        if re.match(r, text):
            return n
    return None


def difference(got, want):
    k = next((i for i, (a, b) in enumerate(zip(got, want)) if a != b), min(len(got), len(want)))
    return 'record %d: %r, want %r' % (k, got[k:k + 1], want[k:k + 1])


fails = 0


def result(ok, text):
    global fails
    fails += not ok
    print(('PASS ' if ok else 'FAIL ') + text)


def finish():
    print('%d checks failed' % fails if fails else 'ALL CHECKS PASSED')
    return 1 if fails else 0


def run_ph3(prog, cards_, first=1, cap=20000000):
    w = card_words(cards_)
    a, b, e = (prog.word(x) for x in ('TEXTA', 'TEXTB', 'TEXTE'))
    words = {a + k: x for k, x in enumerate(w)}
    words[prog.word('NCARDS')], words[prog.word('FCARD')] = len(cards_) << 46, first << 46
    res = run(prog, words, [(b, e - b)], cap)
    return res, record_lines(res.mem, b) if res.done else []


def trace_ph3(prog, cards_, first=1, **k):
    q = Program.__new__(Program)
    q.__dict__ = dict(prog.__dict__)
    q.words = dict(prog.words)
    q.words[prog.word('NCARDS')], q.words[prog.word('FCARD')] = len(cards_) << 46, first << 46
    return trace(q, card_words(cards_), **k)
