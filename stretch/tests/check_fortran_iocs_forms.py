#!/usr/bin/env python3
"""check_fortran_iocs_forms.py [--sub OLD NEW]... [--asm-only] -- the FORMAT
scanner, the output conversion and the input conversion of decks/fortran_lib/
(iocs_fmt, iocs_out, iocs_in) against everything NECKLACE, BI-CHI and
Kolmogorov printed.  check_fortran_iocs_out.py does the same for CHITRAN,
whose FORMATs have no scale factor and whose run prints no minus zero.
Record: docs/reading_notes/fortran_bss_plan.md "R3d item 5".

THE DECK is generated here: one call per list item, as the compiler would
compile the statements, FIOPUT capturing lines and FIOGET serving cards
(SCAFFOLD).  The FORMATs are the decks' own text (decks/fortran/*.cards).

THE ORACLES, decks/fortran/*.output, column by column ("?" matches anything):
  READ AND PRINTED  The programs' own READs of their data cards, then their
    PRINTs of the same storage: NECKLACE's title, integers and the five arrays
    that go unchanged from cards to output (FORMATs 1, 2, 3, 8, 10, 11);
    BI-CHI's control cards of both runs and seven data points under the
    run-time FMT (100-170, 955); Kolmogorov's cards and first data table
    (110-150, 750-820).  These test values and forms.
  ROUND-TRIP  Every record of the three outputs is matched to the deck's
    FORMATs, its fields made words again, and written: 303, 415 and 125
    records.  These test forms (digits, points, signs, widths, rescans), not
    values.  The records no FORMAT of the deck writes are pinned, UNMATCHED.
  C22-6751 p.12's examples of P, their text brought to the 7030's look
    (page_form).
  SYNTHETIC, CHOSEN rules that nothing printed shows.

WHAT THE OUTPUTS FIXED (2026-12-24), each now in the fragments:
  - 1PE14.6 (NECKLACE).
  - A minus zero prints its sign: -.000000E 00, -.00000000E 00, -.000000.
  - F14.13 has no column for the 0 of 0.25: it prints .2510053769633
    (Kolmogorov, FORMAT 1020), F14.12 beside it 0.251005376963.
  - A blank E or F field reads as MINUS zero at NWL (BI-CHI, Kolmogorov) and
    as plus zero at LASL (NECKLACE): iocs_in.strap's switch IOBLZ, set here
    deck by deck.
NOT MADE: BI-CHI's E14.8 of an undefined word, 9.99999999+614.

RUN 2026-12-24 ON THE EMULATOR ONLY (emu/with_emu.sh): 0 checks failed,
3,023,892 instructions; not yet run on the Bluespec model.

INJECTIONS, OBSERVED 2026-12-24 on the emulator (--sub, a temporary copy):
  F1  the printed exponent not lessened by s            72: every scaled E
      field, NECKLACE's 71 records and p.12's
  F2  the scale not reset at a statement's start       634: the run does not
      halt (the emulator's cap)
  F3  d + s/2 digits, not d + s                        955: the same
  F4  -nP taken as nP                                    3: p.12's -1P line, a
      synthetic one, FLIBER
  F5  a minus zero under E without its sign              9: all three decks' and
      a synthetic one
  F6  F without any minus sign                          70
  F7  a blank field a plus zero whatever IOBLZ says      4: BI-CHI's two TRAN
      lines, Kolmogorov's two (NECKLACE's is a plus zero)
  F8  F's leading 0 kept when w has no column for it   119: Kolmogorov's table
      fails loud, and every line after it is shifted
  F9  $text$ refused                                    11: the synthetic line,
      and those after it shifted
  F10 a negative scale accepted under E                  1: FLIBER
  F11 a scale accepted on input                          1: FLIBER
  F12 P alone as 1P                                      1: the synthetic line
  F13 every exponent of a number of 1/2 or more minus  558

--sub OLD NEW replaces the one occurrence of OLD in the assembled source;
"\\n" in either is a newline.
"""
import os
import re
import subprocess
import sys
import tempfile
from decimal import Decimal as D, getcontext

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'strap'))
sys.path.insert(0, HERE)
import verify_fortran_decks as V                                      # noqa: E402
from check_fortran_iocs_out import a8_words, a8word, fword, iword, decode_line  # noqa: E402

getcontext().prec = 60
LIBDIR = os.path.join(HERE, '..', 'decks', 'fortran_lib')
FRAGMENTS = ['iocs_fmt.strap', 'iocs_out.strap', 'iocs_in.strap']
MODULE = 'StretchFortranIocsFormsTb'
MZERO = 8                                      # a floating minus zero


class FDeck:
    """What V.deck_formats and V.load_output want of a deck."""
    def __init__(self, name):
        self.name = name
        self.cards = [ln.rstrip('\n') for ln in open(os.path.join(V.DECKDIR, name + '.cards'))]
        self.fmts = {str(k): v for k, v in V.deck_formats(self).items()}
        self.recs = [t for _, _, t in V.load_output(self)[0]]
        self.data = [ln.rstrip('\n') for ln in open(os.path.join(V.DECKDIR, name + '.data'))]


# ---- statements: ('R', deck, label or variable, [names]), ('W', format, items, want, tag)
def value_word(code, s):
    """The word whose print is the printed field s ('?' read as 0)."""
    s = s.replace('?', '0')
    if code == 'A':
        return a8word(s.ljust(8))
    t = s.strip()
    if code == 'I':
        return iword(int(t))
    v = D(t.replace('E ', 'E+'))
    if v == 0:
        return MZERO if t.startswith('-') else 0
    # the nearest word may lie under the printed decimal; the conversions
    # round, so a word half a unit off prints the same digits
    return fword(v)


def templates(dk):
    """[(label, nv, records)]: what a WRITE of nv items under each FORMAT lays out."""
    out = []
    for lab, f in dk.fmts.items():
        seen = set()
        for nv in range(0, 91):
            try:
                exp = V.fmt_records(f, nv)
            except V.FormatError:
                break
            if sum(1 for r in exp for t in r if t[1] == 'num') != nv or repr(exp) in seen:
                break
            seen.add(repr(exp))
            out.append((lab, nv, exp))
    return out


def round_trip(dk, first):
    """Every record of a printed output from record `first` on, as WRITE
    statements of the deck's own FORMATs: at each record the FORMAT and item
    count that match the most literal text and numeric fields.  Returns
    (statements, unmatched records)."""
    out, unmatched = [], []
    tpl = templates(dk)
    i = first
    while i < len(dk.recs):
        best = None
        for lab, nv, exp in tpl:
            if i + len(exp) > len(dk.recs):
                continue
            if any(line[t[0]:t[0] + len(t[2])].ljust(len(t[2])) != t[2]
                   for line, rec in zip(dk.recs[i:], exp) for t in rec if t[1] == 'lit'):
                continue
            score = (sum(len(t[2].strip()) if t[1] == 'lit' else 3 * (t[2][0] != 'A')
                         for r in exp for t in r), len(exp), nv)
            if best is not None and score <= best[0]:
                continue
            vals = {}
            for line, rec in zip(dk.recs[i:], exp):
                e, v = V.match_record(line, rec)
                if e:
                    break
                vals.update({t[3]: (t[2][0], v[t[3]]) for t in rec if t[1] == 'num'})
            else:
                best = (score, lab, [value_word(*vals[k]) for k in sorted(vals)],
                        dk.recs[i:i + len(exp)])
        if best is None or (best[0][0] == 0 and dk.recs[i].strip()):
            unmatched.append((i, dk.recs[i]))
            i += 1
            continue
        out.append(('W', dk.fmts[best[1]], best[2], best[3], 'round-trip'))
        i += len(best[3])
    return out, unmatched


# ---- the reads: the program's own READs of its cards, then its PRINTs of the
# same storage.  ('R', format, [names]) and ('P', format, [names], want records)
def names(n, k, first=1):
    return ['%s.%d' % (n, j) for j in range(first, first + k)]


def necklace(dk):
    """The main program from READ(ITP,1)LABEL to the parameter block's WRITEs
    (cards 34-49 and 112-122): labels, integers, and the arrays that go from
    the cards to the output unchanged."""
    F, o = dk.fmts, dk.recs
    s = [('R', F['1'], names('LABEL', 24)), ('R', F['1'], names('IDENT', 12)),
         ('R', F['3'], ['JR', 'NR', 'LEAK', 'KPWR']), ('R', F['3'], names('IR', 3)),
         ('R', F['2'], names('RIR', 3)), ('R', F['2'], names('RHO', 3)),
         ('R', F['2'], names('XK', 3)), ('R', F['2'], names('TPWR', 6)),
         ('R', F['2'], names('FE', 11)),
         ('R', F['2'], ['UAI', 'TIMEA', 'DT', 'TIMAX', 'HTEST', 'UVAP', 'XFIRST', 'XKOUT',
                        'PNTMAX', 'OUTVEC', 'UQ'])]

    def at(label):
        i = [k for k, t in enumerate(o) if t.startswith(' ' + label)][0]
        j = i + 1
        while o[j].startswith(' ' * 7) and o[j].strip():
            j += 1
        return o[i:j]
    s += [('P', F['1'], names('IDENT', 12), o[0:1]), ('P', F['8'], [], o[1:4]),
          ('P', F['11'], ['JR', 'NR'] + names('IR', 3), o[4:5])]
    for k, nm, n in ((7, 'RIR', 3), (8, 'RHO', 3), (9, 'XK', 3), (17, 'TPWR', 6), (20, 'FE', 11)):
        lab = LABELS[k - 1]
        s.append(('P', F['10'], ['LABEL.%d' % k] + names(nm, n), at(lab)))
    return s, dk.data[1:14]


LABELS = ['CONST', 'TEMP', 'DULEAK', 'DUSUM', 'E-DIST', 'K-BNDY', 'BNDRYS', 'DENSTY', 'K-MTRL',
          'R', 'MASS', 'VOL-R', 'DUPWR', '16PI/M', 'R**4', 'MISC.', 'PWR-CF', 'SP HT', 'DQ OUT',
          'E-FRAC', 'Q SUM', 'Q-MAX', 'SUM-Q', 'Q-INTL']


def bichi(dk):
    """Both runs' control cards read and echoed (cards 295-342): run 2's cards
    166 and 169 leave four E14.8 fields blank."""
    F, o = dk.fmts, dk.recs
    ctl = ['NPRINT', 'JPLOT', 'NOTIC', 'INPUT', 'NTYPES', 'ITRAN1', 'ITRAN2', 'IRA', 'IRO',
           'NPAIR', 'NN', 'NL']

    def p3(n, k):
        return [x for j in range(1, k + 1) for x in ('%s.%d' % (n, j), '%sD.%d' % (n, j),
                                                     '%sE.%d' % (n, j))]
    s = [('R', F['100'], names('JOB', 10) + names('FMT', 10)), ('R', F['115'], ['NRUN'])]
    starts = [k for k, t in enumerate(o) if t.startswith('1') and 'CONTROL CARDS' in t]
    for run, i in enumerate(starts):
        r = 'R%d.' % (run + 1)
        c = [r + x for x in ctl]
        nl = 2 + run
        s += [('P', F['110'], names('JOB', 10) + names('FMT', 10), o[i:i + 5]),
              ('P', F['117'], ['NRUN'], o[i + 5:i + 6]),
              ('R', F['150'], c + p3(r + 'PS', 3)),
              ('P', F['155'], ['=%d' % (run + 1)] + c, o[i + 6:i + 9]),
              ('P', F['157'], p3(r + 'PS', 3), o[i + 9:i + 11]),
              ('R', F['160'], p3(r + 'PPS', nl)),
              ('P', F['162'], p3(r + 'PPS', nl), o[i + 11:i + 13])]
        if run == 0:
            s += [('R', F['164'], names('XID1', 10) + names('XID2', 10)),
                  ('R', 'FMT.1', ['IEND'] + names('X', 14))]
        else:
            for k, f in ((1, '166'), (2, '169')):
                t = names('TR%d' % k, 5)
                j = i + 13 + 3 * (k - 1)
                s += [('R', F[f], t),
                      ('P', F['167' if k == 1 else '170'], [r + 'ITRAN%d' % k] + t, o[j:j + 3])]
    listing = [k for k, t in enumerate(o) if 'ORIGINAL DATA' in t][0] + 2
    for j in range(7):                  # FORMAT 955's first seven points, card 7
        x = ['X.%d' % (2 * j + 1), 'X.%d' % (2 * j + 2)]
        s.append(('P', F['955'], ['=%d' % (j + 1)] + x + x, o[listing + j:listing + j + 1]))
    return s, dk.data[0:9] + dk.data[-5:]


def kolmogorov(dk):
    """READs 110-150 and the run-time FMT, PRINTs 750-790 of run 1 (cards
    54-63, 206-227): 5F14.6 with four blank fields, 65I1, blank I fields."""
    F, o = dk.fmts, dk.recs
    x = names('XX', 20)
    s = [('R', F['110'], names('JOB', 10) + names('FMT', 10)), ('R', F['120'], names('IFILE', 35)),
         ('R', F['130'], names('IALPHA', 65)), ('R', F['150'], ['A', 'B', 'C', 'D', 'E']),
         ('R', 'FMT.1', ['ITEST'] + x[0:7]), ('R', 'FMT.1', ['ITEST'] + x[7:14]),
         ('R', 'FMT.1', ['ITEST'] + x[14:20]),
         ('P', F['750'], names('JOB', 10) + names('FMT', 10), o[0:2]),
         ('P', F['760'], ['IFILE.1', '=1'] + names('IFILE', 18, 2), o[2:8]),
         ('P', F['770'], names('IFILE', 16, 20) + ['ITEST'] + names('IALPHA', 65), o[8:11]),
         ('P', F['790'], ['A', 'B', 'C', 'D', 'E'], o[11:13])]
    # FORMAT 820: XXP(J,I), XP(J,I), J = 1,2: two points a line
    s.append(('P', F['820'], [n for j in range(10) for n in (x[2 * j], x[2 * j],
                                                         x[2 * j + 1], x[2 * j + 1])],
              o[13:24]))
    return s, dk.data


# ---- C22-6751 p.12's own examples of P.  The page prints I2, E12.4 and
# F11.3 fields in its 709/7090 look ("-0.0076", "-0.9321E 02"); the 7030's
# printed runs drop the 0 before a negative fraction's or an E field's point
# and put + in a zero or positive exponent, so page_form() maps the page's
# text to that form.  The digits are the page's.
P12 = [('(1H I2,1P3F11.3)', '27   -932.096     -0.076      5.536'),
       ('(1H I2,-1P3F11.3)', '27     -9.321     -0.001      0.055'),
       ('(1H I2,1P3E12.4)', '27 -9.3210E 01 -7.5804E-03  5.5361E-01'),
       ('(1H I2,3E12.4)', '27 -0.9321E 02 -0.7580E-02  0.5536E 00')]
P12_VALUES = ['-93.2096', '-.0075804', '.55361']


def page_form(fmt, text):
    f = text.split('27', 1)[1]
    f = re.findall(r'-?\d*\.\d+(?:E[- ]\d\d)?', f)
    w = 11 if 'F11' in fmt else 12
    out = ' 27'
    for x in f:
        x = x.replace('E ', 'E+').replace('-0.', '-.')
        if 'E' in x and x.startswith('0.'):
            x = x[1:]
        out += x.rjust(w)
    return out


# Cases no page prints: (format, items, wanted record), CHOSEN as the
# fragments' headers say.
SYNTH = [
    # the scale holds through the rescan and past an unscaled code, until 0P or P
    ('(1H ,2PF8.1,F8.1/(1H ,F8.1,0PF8.1))', ['1.23', '-1.23', '4.5', '4.5'],
     ['    123.0  -123.0', '    450.0     4.5']),
    ('(1H ,2PF8.1,PF8.1)', ['1.23', '1.23'], ['    123.0     1.2']),
    ('(1H ,1PE12.3,I5)', ['9.9996', 7], ['    1.000E+01    7']),       # carry to 10
    ('(1H ,2PE12.3)', ['.5'], ['   50.000E-02']),
    ('(1H ,3PE12.0)', ['123456'], ['     123.E+03']),
    ('(1H ,1PE12.3)', ['1'], ['    1.000E+00']),                       # a zero exponent
    ('(1H ,2PE12.3)', ['31.25'], ['   31.250E+00']),
    ('(1H ,-2PF9.4)', ['123.456'], ['    1.2346']),
    ('(1H ,F6.2,E10.2)', ['-0', '-0'], ['   -.00  -.00E 00']),
    ('(1H ,I4,1P,I4,A4)', [12, -12, 'WORD'], ['   12 -12WORD']),       # no effect on I
    ('(1H ,$ N =$,I4,$, FT.$)', [31], ['  N =  31, FT.']),            # HOTFLO's text
]
ERRORS = [('(1H ,-1PE12.4)', ['1.5']), ('(1H ,-1F8.2)', ['1.5']), ('(1H ,21PF8.2)', ['1.5']),
          ('(1H ,$NO END)', ['1.5'])]


def build():
    """(source, statements that print, capture lines wanted)."""
    word, data = {}, []

    def var(n):
        if n not in word:
            word[n] = 'VR+%d.0' % len(word)
        return word[n]
    fm = {}

    def fmt(f):
        if f == 'FMT.1':
            return var(f)
        if f not in fm:
            fm[f] = 'FM%d' % len(fm)
        return fm[f]

    def con(w):
        data.append(w)
        return 'CN+%d.0' % (len(data) - 1)

    def call(tv, a1, a2='0'):
        return ['        CNOP', '        LVI, $15, $+1.0', '        B, TV' + tv,
                '        VF, %s; VF, %s' % (a1, a2)]

    def stmt(ab, f, items, end=True):
        out = call('IO%sS' % ab, fmt(f))
        for a in items:
            out += call('IO%sI' % ab, a)
        return out + (call('IO%sE' % ab, '0') if end else [])

    def syn(v):
        return iword(v) if isinstance(v, int) else MZERO if v == '-0' else \
            fword(D(v)) if re.match(r'^-?[.\d]', v) else a8word(v)
    L = ['! check_fortran_iocs_forms.py driver (SCAFFOLD)', '        SLC, 1000.0']
    L += ['START   LX, $0, XIN'] + ['        LX, $%d, XIN+%d.0' % (r, r) for r in range(1, 15)]
    wants, cards = [], []
    for name, prog in (('la3115_necklace', necklace), ('ad0663887_bichi', bichi),
                       ('ad0665291_kolmogorov', kolmogorov)):
        dk = FDeck(name)
        ss, cs = prog(dk)
        cards += cs
        # each program's variables are its own but FMT, which READ fills first
        pre = '' if name == 'ad0665291_kolmogorov' else name[-7:] + '.'
        L += ['        LI(BU,1), %d' % (name != 'la3115_necklace'), '        ST(BU,1), IOBLZ']
        for s in ss:
            if s[0] == 'R':
                L += stmt('R', s[1], [var(n if n.startswith('FMT.') else pre + n) for n in s[2]])
            else:
                L += stmt('W', s[1], [con(iword(int(n[1:]))) if n[0] == '=' else
                                      var(n if n.startswith('FMT.') else pre + n) for n in s[2]])
                wants.append((name, 'read and printed', s[3], False))
        st, un = round_trip(dk, 0)
        for s in st:
            L += stmt('W', s[1], [con(w) for w in s[2]])
            wants.append((name, 'round-trip', s[3], False))
        wants.append((name, 'unmatched', [], un))
    for f, page in P12:
        L += stmt('W', f, [con(iword(27))] + [con(fword(D(v))) for v in P12_VALUES])
        wants.append(('C22-6751 p.12 ' + f, 'page', [page_form(f, page)], False))
    for f, its, want in SYNTH:
        L += stmt('W', f, [con(syn(v)) for v in its])
        wants.append((f, 'synthetic', want, False))
    for f, its in ERRORS:
        L += stmt('W', f, [con(syn(v)) for v in its], end=False)
        L += stmt('W', SYNTH[0][0], [con(syn(v)) for v in SYNTH[0][1]])
        wants.append(('after the error ' + f, 'synthetic', SYNTH[0][2], False))
    # input under a scale factor fails loud
    L += stmt('R', '(1PF10.0)', [var('SCALED')], end=False)
    cards.append('       1.5')
    L += ['        SX, $0, XOUT'] + ['        SX, $%d, XOUT+%d.0' % (r, r) for r in range(1, 15)]
    L += ['HALT    BEW, $',
          'FLIBER  SX, $14, ERS14              !SCAFFOLD error exit: count it',
          '        LX, $14, ERRN', '        V+I, $14, 1', '        SX, $14, ERRN',
          '        LX, $14, ERS14', '        B, 1.0($15)',
          'FIOGET  SX, $13, PUTS13             !SCAFFOLD reader: the next card',
          '        SX, $14, PUTS14', '        LV, $13, 0.0($15)', '        LX, $14, RDX']
    for k in range(10):
        L += ['        L(BU,64), %d.0($14)' % k, '        ST(BU,64), %d.0($13)' % k]
    L += ['        V+I, $14, 10.0', '        SX, $14, RDX', '        LX, $13, PUTS13',
          '        LX, $14, PUTS14', '        B, 1.0($15)',
          'FIOPUT  SX, $13, PUTS13             !SCAFFOLD printer: capture the line',
          '        SX, $14, PUTS14', '        LV, $13, 0.0($15)', '        LX, $14, CAPX']
    for k in range(17):
        L += ['        L(BU,64), %d.0($13)' % k, '        ST(BU,64), %d.0($14)' % k]
    L += ['        V+I, $14, 17.0', '        SX, $14, CAPX', '        LX, $13, PUTS13',
          '        LX, $14, PUTS14', '        B, 1.0($15)']
    for n in ('IOWS', 'IOWI', 'IOWE', 'IORS', 'IORI', 'IORE'):
        L += ['        CNOP', 'TV%-6sB, %s' % (n, n), '        NOP']
    src = '\n'.join(L) + '\n'
    for fr in FRAGMENTS:
        src += '\n! ---- decks/fortran_lib/%s ----\n' % fr
        src += open(os.path.join(LIBDIR, fr)).read()

    def words(tag, ws):
        return ['%-7s DD(BU,64,8), (8)%022o' % (tag if k == 0 else '', w) for k, w in enumerate(ws)]
    T = ['        CNOP', 'XIN     XW, 1000.0, 100, 300']
    T += ['        XW, %d.%d, %d, %d' % (1000 + 37 * r, r, 100 + r, 300 + r) for r in range(1, 15)]
    T += ['XOUT    DD(BU,64), 0', '        DR(N), (14)', 'ERRN    XW, 0, 0, 0',
          'ERS14   DD(BU,64), 0', 'PUTS13  DD(BU,64), 0', 'PUTS14  DD(BU,64), 0',
          'RDX     XW, CARDS, 0, 0', 'CAPX    XW, CAP, 0, 0']
    for f, tag in fm.items():
        T += words(tag, a8_words(f))
    T += words('CARDS', [w for c in cards for w in a8_words(c.ljust(80)[:80])])
    T += words('CN', data) + ['VR      DD(BU,64), 0', '        DR(N), (%d)' % len(word),
                              'CAP     DD(BU,64), 0']
    return src + '\n' + '\n'.join(T) + '\n        END, START\n', wants, len(cards)


def main():
    args = sys.argv[1:]
    subs = []
    while '--sub' in args:
        i = args.index('--sub')
        subs.append((args[i + 1].replace('\\n', '\n'), args[i + 2].replace('\\n', '\n')))
        del args[i:i + 3]
    from strap_asm import assemble
    src, wants, ncards = build()
    for old, new in subs:
        if src.count(old) != 1:
            raise SystemExit('--sub: %r occurs %d times, need exactly 1' % (old, src.count(old)))
        src = src.replace(old, new)
        print('INJECTED: %r -> %r' % (old, new))
    if '--asm-only' in args:
        print(src)
        return 0
    prog = assemble(src)
    sym, img = prog.symtab, prog.words
    nlines = sum(len(w[2]) for w in wants)
    first, cap = sym['XIN'] // 64, sym['CAP'] // 64
    n = cap + 17 * nlines - first
    with tempfile.TemporaryDirectory() as tmp:
        deck = os.path.join(tmp, 'iocs_forms.strap')
        with open(deck, 'w') as f:
            f.write(src)
        r = subprocess.run(['./run_program.sh', deck, MODULE, 'PC=%d' % (sym['HALT'] // 32),
                            'DUMP=%d,%d' % (first, n), 'STEPS=60000000',
                            'FASTLOAD=' + os.path.join(tmp, MODULE + '.hex')],
                           cwd=HERE, capture_output=True, text=True)
    fails = []

    def check(ok, what):
        print(('PASS ' if ok else 'FAIL ') + what)
        if not ok:
            fails.append(what)
    check(r.returncode == 0 and 'ALL TESTS PASSED' in r.stdout,
          'run_program.sh: halted at HALT (PC %d)' % (sym['HALT'] // 32))
    m = re.search(r'(\d+) instructions', r.stderr)
    if m:
        print('INSTRUCTIONS %s (emulator)' % m.group(1))
    dump = {int(a): int(v, 16) for a, v in
            re.findall(r'^MEMDUMP (\d+) ([0-9a-f]{16})$', r.stdout, re.M)}
    if len(dump) != n:
        print(r.stdout[-2000:], r.stderr[-2000:])
        print('FAILED: the dump holds %d of %d words' % (len(dump), n))
        return 1
    for reg in range(15):
        check(dump[sym['XOUT'] // 64 + reg] == img[first + reg],
              'REGS $%d unchanged across the IOCS calls' % reg)
    lines = (dump[sym['CAPX'] // 64] >> 40) // 64 - cap
    check(lines == 17 * nlines, 'FIOPUT was called %d times, want %d' % (lines // 17, nlines))
    ne = (dump[sym['ERRN'] // 64] >> 40) // 32
    check(ne == len(ERRORS) + 1, 'FLIBER reached %d times, want %d' % (ne, len(ERRORS) + 1))
    rd = ((dump[sym['RDX'] // 64] >> 40) - sym['CARDS']) // 640
    check(rd == ncards, 'FIOGET read %d cards, want %d' % (rd, ncards))
    k = 0
    tally = {}
    for name, tag, recs, un in wants:
        if tag == 'unmatched':
            check(sorted(un) == sorted(UNMATCHED[name]),
                  '%s: the records no FORMAT of the deck writes are the pinned %d: %s'
                  % (name, len(UNMATCHED[name]), '' if sorted(un) == sorted(UNMATCHED[name]) else un))
            continue
        for want in recs:
            got = decode_line([dump[cap + 17 * k + j] for j in range(17)]).rstrip()
            k += 1
            want = want.rstrip()
            ok = len(got) == len(want) and all(p in ('?', o) for p, o in zip(want, got))
            tally[(name if tag != 'synthetic' else 'synthetic', tag, ok)] = \
                tally.get((name if tag != 'synthetic' else 'synthetic', tag, ok), 0) + 1
            if not ok or tag in ('page', 'synthetic', 'read and printed'):
                check(ok, '%s (%s): %r%s' % (name, tag, got, '' if ok else ', printed %r' % want))
    for (name, tag, ok), c in sorted(tally.items()):
        print('%-5s %4d records %s (%s)' % ('AGREE' if ok else 'DIFF', c, name, tag))
    print('check_fortran_iocs_forms: %d checks failed' % len(fails))
    print('ALL CHECKS PASSED' if not fails else 'FAILED')
    return 1 if fails else 0


# Records of the printed output that no FORMAT of the deck writes, by their
# 0-based place in the .output file (#PAGE lines not counted): MEASURED, and
# each has its reason.
RO = '0RANGE OVERFLOW'                          # the plot routine GRF's own line
UNMATCHED = {
    'la3115_necklace': [                        # FORMAT 1, 12A6: no literal to match by;
        (0, '1UHTREX FUEL PROBLEM.   APPROX $10.0 TRANSIENT')],  # read and printed above
    'ad0663887_bichi': [
        # C2(15), never assigned: E14.8 of an undefined word, a form that this
        # IOCS does not make (fortran_bss_plan.md R3d, "What the decks pin")
        (257, '    14     9.99999999+614        1.000          8            5.0000           1.8000')]
    + [(k, RO) for k in range(262, 269)] + [
        (417, '    14     9.99999999+?1?        1.000          1            5.0000           3.2000')]
    + [(k, RO) for k in range(423, 427)] + [(428, '0 EOF ON $READER')],
    'ad0665291_kolmogorov': [(k, RO) for k in [*range(51, 60), *range(130, 139)]] + [
        # headings that print a comma or a period the deck's FORMAT has not
        # (decks/fortran/README.md, "may differ slightly from the deck that ran")
        (62, '$               OBSERVED RELATIVE CUMULATIVE FREQUENCY,'),
        (63, '$               THEORETICAL RELATIVE CUMULATIVE FREQUENCY, AND'),
        (64, '$               CRITICAL REGION BOUNDS FOR ALPHA = 0.05   LEVEL OF SIGNIFICANCE.'),
        (65, '$               D(ALPHA) = 0.190'),
        (68, '$               OBSERVED RELATIVE CUMULATIVE FREQUENCY,'),
        (69, '$               THEORETICAL RELATIVE CUMULATIVE FREQUENCY,'),
        (70, '$               95 PERCENT CONFIDENCE BANDS FOR THE THEORETICAL CUMULATIVE DISTRIBUTION FUNCTION.'),
        (71, '$               D(ALPHA) = 0.190'),
        (142, '$               OBSERVED RELATIVE CUMULATIVE FREQUENCY,'),
        (143, '$               THEORETICAL RELATIVE CUMULATIVE FREQUENCY, AND'),
        (144, '$               CRITICAL REGION BOUNDS FOR ALPHA = 0.05   LEVEL OF SIGNIFICANCE.'),
        (145, '$               D(ALPHA) = 0.190'),
        (148, '$               OBSERVED RELATIVE CUMULATIVE FREQUENCY,'),
        (149, '$               THEORETICAL RELATIVE CUMULATIVE FREQUENCY,'),
        (150, '$               95 PERCENT CONFIDENCE BANDS FOR THE THEORETICAL CUMULATIVE DISTRIBUTION FUNCTION.'),
        (151, '$               D(ALPHA) = 0.190')
    ],
}

if __name__ == '__main__':
    sys.exit(main())
