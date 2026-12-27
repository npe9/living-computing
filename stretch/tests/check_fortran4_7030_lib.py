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
    """The repository's deck form (a name in column 1, '!' comments) as cards; a
    statement past column 72 goes on a continuation card (J28-6128 p.2)."""
    out = []
    for l in text.splitlines():
        if not l.strip() or l.startswith('!'):
            continue
        l = ' ' + l.split('  !')[0].rstrip()
        while len(l) > 72:
            k = l.rindex(', ', 0, 72) + 1
            out.append(l[:k])
            l = '*' + ' ' * 8 + l[k:].strip()
        out.append(l)
    return out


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
        assert self.syms['PHTOP'] <= self.syms['STACKB'], 'the program runs into its stack'
        os.makedirs(CACHE, exist_ok=True)
        with open(path + '.new%d' % os.getpid(), 'wb') as f:
            pickle.dump((self.words, self.syms, self.start, self.strap), f)
        os.rename(f.name, path)

    def word(self, name):
        return self.syms[name] // 64


PARTS = {'ph21': ('num',), 'ph1': ('num',)}


def phase(name, edit=lambda text: text):
    return Program(edit(''.join(map(deck, ('lib', 'alone') + PARTS.get(name, ()) + (name,)))))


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


def run_phase(prog, lines=None, words=None, cap=12000000):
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
    (4, "statement number '[^']*'$"), (5, 'an alphameric field runs past'),
    (6, 'parentheses do not balance'), (7, "cannot read ['\"]"), (8, 'the name .* more than six'),
    (9, '.* where .* is needed'), (10, '.* after an expression'), (11, 'two operators in sequence'),
    (12, 'a fixed point constant has more than 11'), (13, '.* where a quantity is needed'),
    (14, 'cannot read the list item'), (15, 'cannot read the indexing'),
    (16, 'only variables may be listed .p.10.: '), (17, 'a DO parameter must be'),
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
    (40, 'a statement after END'), (41, '.* is not the first statement'),
    (42, 'a dummy argument is named twice'), (43, 'the dummy argument .* is in COMMON'),
    (44, '.* is in COMMON twice'), (45, 'the program has no END'),
    (46, 'a BLOCK DATA program holds'), (47, '.* is dimensioned twice'),
    (48, 'the variable dimension'), (49, 'a dimension of zero'),
    (50, '.* is not dimensioned, and not a statement function'), (51, 'the array .* has no subscript here'),
    (52, 'the procedure .* is used as a variable'), (53, 'a minus sign before'),
    (54, '.* joins quantities that'), (55, 'a fixed point quantity has a floating'),
    (56, 'mixed expression'), (57, 'mixed relation'), (58, '.* needs logical quantities'),
    (59, '.* dimensions and .* subscripts'), (60, 'a subscript of .* is not fixed point'),
    (61, '.* is defined with .* arguments'), (62, 'an argument of .* wrong type .p.16'),
    (63, '.* has .* arguments .p.15'), (64, 'an argument of .* wrong type .p.15'),
    (65, '.* is a variable and has no DIMENSION'), (66, 'the subprogram .* in no EXTERNAL'),
    (67, 'a logical and an arithmetic quantity'), (68, '.* must be a non-subscripted'),
    (69, 'only variables may be listed .p.10.$'), (70, 'the format .* is not an array'),
    (71, 'the left side is not a variable'), (72, 'an arithmetic IF needs'),
    (73, 'IF needs a logical'), (74, '.* is not a subroutine'),
    (75, '.* in COMMON has a variable dimension'), (76, 'the dummy argument .* is in an EQUIVALENCE'),
    (77, 'the EQUIVALENCE of .* contradicts'), (78, 'an EQUIVALENCE joins two COMMON'),
    (79, 'an EQUIVALENCE extends'), (80, '.* has \\d+ dimensions$'), (81, 'DATA in blank COMMON'),
    (82, 'the array .* is not subscripted in a DATA'), (83, 'DATA for .*, which is not'),
    (84, '.* in a DATA list is not a constant'), (85, 'fixed point constant .* 2..38'),
    (86, 'floating point constant out of range'),
    (90, 'statement number .* is not defined'), (91, 'FORMAT .* is not defined'),
    (92, 'the index .* is already in use'), (93, 'a FORMAT without a statement number'),
    (94, 'statement number .* is defined twice'), (95, 'the range of DO .* has no end'),
]


def code_of(text):
    """The code of a host message; 13 before 9, whose text it also fits."""
    for n, r in sorted(CODES, key=lambda c: c[0] == 9):
        if re.match(r, text):
            return n
    return None


def program(text):
    """A program's text as cards: a line that starts with a digit has its number
    in columns 1-5."""
    out = []
    for l in text.strip().split('\n'):
        m = re.match(r'\s*(\d+) (.*)', l)
        out.append('%5s %s' % m.groups() if m else '      ' + l.strip())
        while len(out[-1]) > 72:
            out[-1:] = [out[-1][:72], '     1' + out[-1][72:]]
    return out


def phase_check(name, prev, good, bad, host, edit, use=lambda n, u: True):
    """The phase `name` over the text of the one before it: the units, the programs
    `good`, and the wrong ones of `bad`, [(code, text)].  host(cards) gives the text
    going in and either what must come out or the host's CompileError."""
    p = phase(name, edit)
    wrong, steps, n = [], 0, 0
    for unit, u in units():
        if not use(unit, u):
            continue
        r, got = run_phase(p, getattr(u, prev))
        want, steps, n = getattr(u, name), steps + r.steps, n + 1
        if got != want:
            wrong.append('%s (code %d at card %d): %s' % (unit, r.err, r.card, difference(got, want)[:300]))
    result(not wrong, 'the decks and example programs: %d units, %d instructions%s'
           % (n, steps, ''.join('\n  ' + b for b in wrong[:5])))
    wrong = []
    for k, t in enumerate(good):
        inp, want = host(program(t))
        if isinstance(want, Exception):
            wrong.append('program %d: the host refuses it: %s' % (k, want))
            continue
        r, got = run_phase(p, inp)
        if got != want:
            wrong.append('program %d (code %d at card %d): %s'
                         % (k, r.err, r.card, difference(got, want)[:300]))
    result(not wrong, '%d programs of other forms%s' % (len(good), ''.join('\n  ' + b for b in wrong)))
    wrong = []
    for c, t in bad:
        inp, want = host(program(t))
        if not isinstance(want, Exception) or code_of(want.text) != c:
            wrong.append('%r: the host says %s, not code %d' % (t, str(want)[:200], c))
            continue
        r, got = run_phase(p, inp)
        if r.err != c or r.done or want.card is not None and str(want.card) != str(r.card):
            wrong.append('%r: code %d at card %d, want %d at %s' % (t, r.err, r.card, c, want.card))
    if not bad:
        return
    result(not wrong, '%d wrong programs, %d codes%s' % (len(bad), len({c for c, _ in bad}),
                                                        ''.join('\n  ' + b for b in wrong)))


def substitution(argv):
    """--sub OLD NEW: an injection into the phase's source."""
    if '--sub' not in argv:
        return lambda text: text
    old, new = (x.encode().decode('unicode_escape') for x in argv[-2:])

    def edit(text):
        assert text.count(old) == 1, text.count(old)
        return text.replace(old, new)
    return edit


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


def run_ph3(prog, cards_, first=1, cap=12000000):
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


INV7 = {v: k for k, v in IQS.items() if k not in '%#'}


def run_ph1(prog, lines, cap=12000000):
    """PH1's tables: PH2-3's text in, SMAC cards out, as smacgen.smac_cards has them.
    The cards go right behind the text: the largest unit's fill 34,180 words."""
    a, e = (prog.word(x) for x in ('TEXTA', 'TEXTE'))
    data = record_words(lines)
    b = a + len(data) + 1
    words = {a + k: w for k, w in enumerate(data)}
    words[prog.word('OUTFIL')] = b << 46
    res = run(prog, words, [(b, e - b), (prog.word('OUTCNT'), 1)], cap)
    out = []
    for k in range(res.mem.get(prog.word('OUTCNT'), 0) >> 46 if res.done else 0):
        t = b''.join(res.mem[b + 10 * k + j].to_bytes(8, 'big') for j in range(10))
        out.append(''.join(INV7.get(c, '?') for c in t).rstrip())
    return res, out


# ---- the phases as links of MCP's chain (docs/lpc.md section 3) -------------
PHASES = ('ph3', 'ph21', 'ph22', 'ph23', 'ph1')
AREAS = {'ph3': 'FTNPH3', 'ph21': 'FTNPH21', 'ph22': 'FTNPH22', 'ph23': 'FTNPH23', 'ph1': 'FTNPH1'}
SHELLAT, BLOCKIN = 49500, 250


def data_cards(words, zeros=False):
    """Words as STRAP II cards, zeros left out (a link's storage is cleared)."""
    out, at = [], None
    for a in sorted(words):
        if words[a] or zeros:
            if a != at:
                out.append('        SLC, %d.0' % a)
            out.append('        DD(BU,64), (16)%016x' % words[a])
            at = a + 1
    return out


def smac_part():
    """The 7030 SMAC's shell with ph1.smac's generators in it, at SHELLAT, as cards,
    and the places fortran4_7030_smacgo.smac wants."""
    import smac7030_build as build
    from fortran4 import smacgen
    lib = smacgen.library()
    text, _ = build.build(lib, list(lib.gens), [], 1)
    for old, new in (('SLC, (8)2000.0', 'SLC, %d.0' % (SHELLAT + 1)),
                     ('HALTE   BEW, $', 'HALTE   B, %d.32' % SHELLAT),
                     ('DONEOK  BEW, $', 'DONEOK  B, %d.0' % SHELLAT)):
        assert text.count(old) == 1, old
        text = text.replace(old, new)
    p = strap_asm.assemble(text)
    at = lambda n: p.symtab[n] // 64                             # noqa: E731
    sm_in = at('OUTBUF')
    sm_out = sm_in + 10 * (BLOCKIN + 1)
    most = (71900 - sm_out - 200) // 10          # 200 words for the shell's own stack
    syn = ['%-8sSYN, %d.0' % x for x in (
        ('SHGO', at('START')), ('SHINP', at('QINP0')), ('SHOUTP', at('QOUTP')), ('SHOUTC', at('OUTCNT')),
        ('SMIN', sm_in), ('SMOUT', sm_out), ('SMOMAX', most), ('STAGE', 256))]
    words = {a: w for a, w in p.words.items() if a < sm_in}
    fp = at('FP')
    words[fp] = (sm_out + 10 * most) << 46       # the stack above the output block
    return syn, ['        SLC, %d.0' % SHELLAT, '        B, SMBACK', '        B, SMBAD'] + data_cards(words)


def link_text(name):
    """A phase as a link: its SMAC I source."""
    body = deck(name)
    assert body.rstrip().endswith('END, START')
    body = body.rstrip()[:-len('END, START')].rstrip(' ')
    syn, tail = ['STAGE   SYN, 0', 'AFTER   B, 0($15)'], []
    if name == 'ph1':
        syn, tail = smac_part()
        syn = syn + [deck('smacgo').rstrip()]
    parts = [deck('lib'), deck('link')] + [deck(x) for x in PARTS.get(name, ())]
    return ''.join(parts) + '\n'.join(syn) + '\n' + body + '\n'.join(tail + ['        END, START']) + '\n'


def processor(name):
    """A phase's absolute deck for its type area: 15-word cards, punched by the host
    STRAP II (strap/strap2)."""
    from strap2 import compile_cards
    from strap2.cards import deck_cards
    text = '\n'.join(c[1:] for c in smac.expand(macros(), '\n'.join(cards(link_text(name))))) + '\n'
    p2 = compile_cards(deck_cards(text), strap_asm.DEFAULT_ORIGIN_BITS)
    assert not p2.msg.items and not p2.punch.unwritten, (p2.msg.items[:5], p2.punch.unwritten)
    top = lambda n: p2.val.symbol_value(p2.st.search(n))[0]      # noqa: E731
    assert top('PHTOP') <= top('STACKB'), 'the program runs into its stack'
    return p2
