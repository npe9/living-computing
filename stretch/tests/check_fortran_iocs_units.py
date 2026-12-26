#!/usr/bin/env python3
"""check_fortran_iocs_units.py [--sub OLD NEW]... [--asm-only] -- IOCS by
unit: decks/fortran_lib/iocs_unit.strap (which device a unit is; the system
printer and punch), iocs_tape.strap's WRITE, END FILE, BACKSPACE and closing-
out, iocs_scr.strap's reader, and the job's good stop at the end of the input
(stop.strap), linked as a real deck links them.  Plan and record: docs/
reading_notes/fortran_bss_plan.md "R3d item 5".

MCP IS SCAFFOLD: the stub of check_fortran_iocs_job.py, with a reader, a
printer, a punch and two tapes behind $SCR, $SPR, $SPU, $CHEX, $W, $RD, $WAIT,
$WEF, $BSP and $REW.  Its status bits are C22-6678-1 pp.43-45's (EOP; EE at a
mark; EE and EOP backspacing over one; EPGK at the load point), read in the
ink.  So this checks what the
library asks MCP for and what it does with the answers.  IT IS NOT A RUN
UNDER MCP; check_fortran_iocs_tape.py is, for READ and REWIND only.

THE ORACLES.
  - Printed lines, cards and tape records against the text the FORMATs give:
    WRITE (u,f) to a $PRINTER unit prints what PRINT f prints, a $PUNCH unit
    punches what PUNCH f punches (C22-6751 p.27); cards decoded by Appendix F.
  - Tape records: HOTFLO's WRITE(12,18) (la3428_hotflo.cards 32, 237: the only
    decimal WRITE to a unit number in the decks; no output of it is held), a
    multi-record FORMAT with an empty record, 133 characters.  Each record is
    whole words, blanks after its text, its first character as written.
  - END FILE, then BACKSPACE over a record, the mark, and records; what is
    read back.  REWIND.
  - Seven faults, each reaching FLIBER once: BACKSPACE at the load point;
    BACKSPACE, END FILE and WRITE of a unit with no IOD; READ of the printer;
    WRITE to the reader; a 74-column card.
  - READ f with no card left: BI-CHI's last line, a tape mark on unit 5, whose
    last activity was a WRITE, none on unit 12, then $EOJ (C22-6751 p.23).
  - $CHEX once a unit; $0-$14 (but $9, the driver's) kept.

RUN 2026-12-24 ON THE EMULATOR ONLY (emu/with_emu.sh); not yet run on the
Bluespec model.

INJECTIONS, OBSERVED 2026-12-24 on the emulator, FAIL lines:
  U1 a tape record's first character as $SPR's code     3: unit 12, two
     read-backs
  U2 no blanks after the text                           4: both tapes, text
     and sizes
  U3 the word count one low                             8: the same, two read-
     backs, the FLIBER counts
  U4 $CHEX every time                                   2: the count, the end
  U5 a WRITE not noted as the last activity             2: unit 5's mark, the end
  U6 no 72-column limit                                 3: the punch, FLIBER
  U7 BACKSPACE over a mark refused                      2: FLIBER
  U8 pseudo-IODs never found                            8
  U9 the punch takes the translated first character     1: the punch
  U10 the EOF line sent as input (IODIRF left on)       5: it stops in FLIBER.
     This was the first version's real bug.
  U11 a READ or REWIND does not end "last activity a WRITE"   3: unit 12 gets
     a mark, the end
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'strap'))
sys.path.insert(0, HERE)
import cards as K                                                       # noqa: E402
from decimal import Decimal as D                                        # noqa: E402
from check_fortran_iocs_out import a8_words, a8word, a8_codes, fword, iword, decode_line  # noqa: E402
import check_fortran_iocs_job as J                                      # noqa: E402

FRAGMENTS = ['iocs_fmt.strap', 'iocs_out.strap', 'iocs_in.strap', 'iocs_bin.strap',
             'iocs_tape.strap', 'iocs_scr.strap', 'iocs_unit.strap', 'stop.strap']
MODULE = 'StretchFortranIocsUnitsTb'
SLOT, NSLOT = 18, 12                    # the scaffold tape: 18-word slots
REFS = {12: 1, 5: 2}                    # tape units and their reference numbers

# HOTFLO's WRITE(12,18)XID,N,X(N) (la3428_hotflo.cards 32 and 237), the only
# decimal WRITE to a unit number in the transcribed decks
F18 = '(15X9A8,$  N =$,I4,$, PENETRATION $,F5.3,$ FT.$)'
XID = 'WATER INJECTION, CASE 7.'
CARDS = ['   42      2.5 HELLO', '    7    -.125 WORLD']


def ops():
    """The stub's operations.  $3 = the operation's half word, the caller's
    $5 back in $5 so that LVE gives a parameter's effective address."""
    def par(n, r='$6'):
        return ['        LX, $5, MSV+1.0', '        LVE, %s, %d.%d($3)' % (r, n // 2, 32 * (n % 2))]
    done = ['        ST(BU,5), MST', '        LV, $5, MREF', '        LV, $6, MTOE($5)',
            '        L(BU,5), MST', '        ST(BU,5), 1.9($6)']
    ref = par(1) + ['        SV, $6, MREF', '        LV, $5, MREF']
    pos = ref + ['        LV, $6, MPOS($5)']
    step = ['        LV, $5, MREF', '        LV, $6, MPOS($5)', '        V+I, $6, %d.0' % SLOT,
            '        SV, $6, MPOS($5)']
    copy17 = []
    for k in range(17):
        copy17 += ['        L(BU,64), %d.0($5)' % k, '        ST(BU,64), %d.0($6)' % (k + 1)]
    out = {
        'CHEX': ref + par(2) + ['        LV, $5, MREF', '        SV, $6, MTOE($5)', '        B, MRET3'],
        # the control word's data address and count; 17 words are taken whole
        'W': pos + ['        SV, $6, MT1'] + par(2) +
             ['        L(BU,18), 0.28($6)', '        ST(BU,18), MT2',
              '        LV, $5, 0($6)', '        LV, $6, MT1'] + copy17 +
             ['        L(BU,18), MT2', '        ST(BU,18), 0($6)', '        LI(BU,1), 0',
              '        ST(BU,1), 0.63($6)', '        L(BU,64), MZ', '        ST(BU,64), %d.0($6)' % SLOT] +
             step + ['        LI(BU,5), 2'] + done + ['        B, MRET3'],
        'WEF': pos + ['        L(BU,64), MMARK', '        ST(BU,64), 0($6)', '        L(BU,64), MZ',
                      '        ST(BU,64), %d.0($6)' % SLOT] + step +
               ['        LI(BU,5), 2'] + done + ['        B, MRET2'],
        'RD': pos + ['        BB, 0.63($6), MRDM', '        L(BU,18), 0($6)',
                     '        KI(BU,18), 0', '        BAE, MRDX', '        SV, $6, MT1'] + par(2) +
              ['        LV, $6, 0($6)', '        LV, $5, MT1'] +
              [x for k in range(8) for x in ('        L(BU,64), %d.0($5)' % (k + 1),
                                             '        ST(BU,64), %d.0($6)' % k)] +
              step + ['        LI(BU,5), 2', '        B, MRDE', 'MRDX    LI(BU,5), 16', '        B, MRDE',
                      'MRDM    NOP'] + step + ['        LI(BU,5), 4', 'MRDE    NOP'] + done +
              ['        B, MRET3'],
        'BSP': pos + ['        KV, $6, MBASE($5)', '        BXE, MBSX', '        V-I, $6, %d.0' % SLOT,
                      '        SV, $6, MPOS($5)', '        LI(BU,5), 2',
                      '        BZB, 0.63($6), MBSE', '        LI(BU,5), 6', '        B, MBSE',
                      'MBSX    LI(BU,5), 16', 'MBSE    NOP'] + done + ['        B, MRET2'],
        'REW': ref + ['        LV, $6, MBASE($5)', '        SV, $6, MPOS($5)', '        B, MRET2'],
        'WAIT': ['        B, MRET2'],
        'SPR': par(1, '$5') + ['        LV, $6, CAPX', '        V-I, $6, 1.0'] + copy17 +
               ['        V+I, $6, 18.0', '        SV, $6, CAPX', '        B, MRET3'],
        'SPU': par(1, '$5') + ['        LV, $6, PCAPX', '        V-I, $6, 1.0'] + copy17[:30] +
               ['        V+I, $6, 16.0', '        SV, $6, PCAPX', '        B, MRET3'],
        # $SCR: ,FWA ,N ,M B,END, then the normal return
        'SCR': par(1) + ['        LV, $5, RDX', '        KVI, $5, RDEND', '        BXE, MSCE',
                         '        V-I, $6, 1.0'] + copy17[:30] +
               ['        V+I, $5, 15.0', '        SV, $5, RDX', '        V+I, $3, 1',
                '        B, MRET4', 'MSCE    B, MRET4'],
        'EOJ': ['        B, HALT'], 'ABEOJ': ['        B, HALT'],
    }
    return out


def driver():
    """(lines, constants, what is wanted)."""
    data, fm = [], {}
    want = {'print': [], 'punch': [], 'tape': {12: [], 5: []}, 'err': [], 'read': []}

    def con(w):
        data.append(w)
        return 'CN+%d.0' % (len(data) - 1)

    def call(tv, a1, a2='0'):
        return ['        CNOP', '        LVI, $15, $+1.0', '        B, TV' + tv,
                '        VF, %s; VF, %s' % (a1, a2)]

    def unit(u):
        return '0' if u is None else '1.0' if u == 'P' else con(iword(u))

    def stmt(rw, u, f, its):
        fm.setdefault(f, 'FM%d' % len(fm))
        out = call('IO%sS' % rw, fm[f], unit(u))
        for a in its:
            out += call('IO%sI' % rw, a if isinstance(a, str) else con(a))
        return out + call('IO%sE' % rw, '0')
    nerr = [0]

    def fails(lines):
        """These calls must reach FLIBER at the first; the snapshot after."""
        nerr[0] += 1
        want['err'].append(nerr[0])
        return lines + ['        LX, $9, ERRN', '        SX, $9, ES+%d.0' % (nerr[0] - 1)]
    L = []
    # 1. the reader by pseudo-IOD, the printer by PRINT f and by pseudo-IOD
    L += stmt('R', 2, '(I5,F9.3,1X,A5)', ['VI', 'VR', 'VA'])
    f1 = '(1H0,I5,F9.3,1X,A5)'
    L += stmt('W', None, f1, ['VI', 'VR', 'VA']) + stmt('W', 3, f1, ['VI', 'VR', 'VA'])
    want['print'] += ['0   42    2.500 HELLO'] * 2
    L += stmt('R', None, '(I5,F9.3,1X,A5)', ['VI', 'VR', 'VA']) + stmt('W', None, f1, ['VI', 'VR', 'VA'])
    want['print'] += ['0    7    -.125 WORLD']
    # 2. the punch by PUNCH f and by pseudo-IOD
    f2 = '(I5,F10.3,E15.8,A8)'
    its = [iword(-31), fword(D('2.5')), fword(D('1234.5')), a8word('(A+B)/2.')]
    L += stmt('W', 'P', f2, its) + stmt('W', 4, f2, its)
    want['punch'] += ['  -31     2.500  .12345000E+04(A+B)/2.'] * 2
    # 3. decimal tape: HOTFLO's record, then carriage characters as written, an
    #    empty record, a full 133 characters
    x = [a8word(XID.ljust(72)[8 * k:8 * k + 8]) for k in range(9)]
    r18 = ' ' * 15 + XID.ljust(72) + '  N =  31, PENETRATION 0.250 FT.'
    L += stmt('W', 12, F18, x + [iword(31), fword(D('.25'))])
    L += stmt('W', 12, '(1H1,F8.2/1H0,I5//1H ,A8/1H+,A8)',
              [fword(D('-6.5')), iword(3), a8word('LAST ONE'), a8word('OVER')])
    recs = [r18, '1   -6.50', '0    3', '', ' LAST ONE', '+OVER']
    wide = '(1H ,' + '132H' + ('0123456789 ' * 12) + ')'
    L += stmt('W', 12, wide, [])
    recs.append(' ' + '0123456789 ' * 12)
    # 4. END FILE, a record after the mark, BACKSPACEs, re-reading
    L += call('IOEFL', unit(12)) + stmt('W', 12, '(A8)', [a8word('AFTERMRK')])
    want['tape'][12] = recs + ['MARK', 'AFTERMRK']
    L += call('IOBSP', unit(12)) * 3                    # the record, the mark, the wide one
    L += stmt('R', 12, '(10A8)', ['RA+%d.0' % k for k in range(10)])
    want['read'].append(('RA', recs[-1][:80]))
    L += call('IOBSP', unit(12)) * 3                    # the wide one, "+OVER", " LAST ONE"
    L += stmt('R', 12, '(1X,A8)', ['RB'])
    want['read'].append(('RB', 'LAST ONE'))
    L += call('IOREW', unit(12)) + stmt('R', 12, '(10A8)', ['RC+%d.0' % k for k in range(10)])
    want['read'].append(('RC', r18[:80]))
    L += stmt('R', 12, '(1X,F8.2)', ['RD'])
    # 5. what must fail loud
    L += call('IOREW', unit(12))
    L += fails(call('IOBSP', unit(12)))                 # at the load point
    L += fails(call('IOBSP', unit(77)))                 # no IOD
    L += fails(call('IOEFL', unit(77)))
    L += fails(call('IOWS', fm[f1], unit(77)) + call('IOWI', 'VI') + call('IOWI', 'VR') +
               call('IOWI', 'VA') + call('IOWE', '0'))
    L += fails(call('IORS', fm[f1], unit(3)))           # READ the printer
    L += fails(stmt('W', 2, '(A8)', [a8word('READER')]))
    L += fails(stmt('W', 'P', '(73X,A1)', [a8word('X')]))    # a 74-character card
    # 6. unit 5's last activity is a WRITE, unit 12's is not; a READ f past the
    #    last card ends the job: the message, the closing-out, $EOJ
    L += stmt('W', 5, '(A8)', [a8word('UNIT 5')])
    want['tape'][5] = ['UNIT 5', 'MARK']
    L += call('IOREW', unit(12))
    L += stmt('R', None, '(I5)', ['VI']) + ['        BEW, $']
    want['print'].append('0 EOF ON $READER')
    return L, data, fm, want


def source():
    body, data, fm, want = driver()
    L = ['! check_fortran_iocs_units.py driver (SCAFFOLD)', '        SLC, 1000.0']
    L += ['START   LX, $0, XIN'] + ['        LX, $%d, XIN+%d.0' % (r, r) for r in range(1, 15)]
    k = len(body) - 1
    while 'B, TVIORS' not in body[k]:
        k -= 1
    # the registers, just before the last READ (which does not come back)
    body[k - 2:k - 2] = ['        SX, $%d, XOUT+%d.0' % (r, r) for r in range(15) if r != 9]
    L += body
    L += ['HALT    BEW, $',
          'FLIBER  SX, $14, ERS14              !SCAFFOLD error exit: count it',
          '        LX, $14, ERRN', '        V+I, $14, 1', '        SX, $14, ERRN',
          '        LX, $14, ERS14', '        B, 1.0($15)',
          'FIOPUT  B, IOUPUT', 'FIOGET  B, IOUGET', 'FIOGTT  B, IOTGET', 'FIOREW  B, IOTREW',
          'FIOEFL  B, IOTEFL', 'FIOBSP  B, IOTBSP', 'FIOCLS  B, IOTCLS', 'FIOEOF  B, FIEOF',
          'FIODSK  B, IOERR']
    for n in ('IOWS', 'IOWI', 'IOWE', 'IORS', 'IORI', 'IORE', 'IOREW', 'IOEFL', 'IOBSP'):
        L += ['        CNOP', 'TV%-6sB, %s' % (n, n), '        NOP']
    o = ops()
    src = '\n'.join(L) + '\n' + '\n'.join(J.stub(o)) + '\n'
    for fr in FRAGMENTS:
        src += '\n! ---- decks/fortran_lib/%s ----\n' % fr + J.fragment(fr)

    def words(tag, ws):
        return ['%-7s DD(BU,64,8), (8)%022o' % (tag if k == 0 else '', w) for k, w in enumerate(ws)]
    T = ['        CNOP', 'XIN     XW, 1000.0, 100, 300']
    T += ['        XW, %d.%d, %d, %d' % (1000 + 37 * r, r, 100 + r, 300 + r) for r in range(1, 15)]
    for n, k in (('XOUT', 15), ('ES', 8), ('ERS14', 1), ('VI', 1), ('VR', 1), ('VA', 1), ('RA', 10),
                 ('RB', 1), ('RC', 10), ('RD', 1), ('MSV', 5), ('MST', 1), ('MZ', 1), ('MT2', 1),
                 ('MLOG', 90), ('CAP', 17 * 8), ('PCAP', 15 * 3), ('TAPE1', SLOT * NSLOT),
                 ('TAPE2', SLOT * NSLOT)):
        T += ['%-7s DD(BU,64), 0' % n] + (['        DR(N), (%d)' % (k - 1)] if k > 1 else [])
    T += ['ERRN    XW, 0, 0, 0', 'MCPIC   XW, 0, 0, 0', 'MREF    XW, 0, 0, 0', 'MT1     XW, 0, 0, 0',
          'MLOGX   XW, MLOG, 0, 0', 'CAPX    XW, CAP, 0, 0', 'PCAPX   XW, PCAP, 0, 0',
          'RDX     XW, RDCARD, 0, 0', 'MTOE    XW, 0, 0, 0', '        XW, 0, 0, 0', '        XW, 0, 0, 0',
          'MBASE   XW, 0, 0, 0', '        XW, TAPE1, 0, 0', '        XW, TAPE2, 0, 0',
          'MPOS    XW, 0, 0, 0', '        XW, TAPE1, 0, 0', '        XW, TAPE2, 0, 0',
          'MMARK   DD(BU,64,16), (16)0000000000000001']
    T += words('MOPS', [J.pseudo(n) << 40 for n in o])
    # the reader's cards, 80 twelve-bit columns, row 12 first
    cw = []
    for c in CARDS:
        bits = 0
        for ch in c.ljust(80):
            bits = bits << 12 | (0 if ch == ' ' else K.column_bits(ch))
        cw += [(bits >> (64 * (14 - k))) & (1 << 64) - 1 for k in range(15)]
    T += words('RDCARD', cw) + ['RDEND   DD(BU,64), 0']
    T += ['FIOTAB  XW, 0.0, 0, 0', 'FIOREF  XW, 2.0, 0, 0']
    for u, r in REFS.items():
        T += words('', [iword(u)]) + ['        XW, %d.0, 0, 0' % r]
    T += ['FIOPSD  XW, 3.0, 0, 0']
    for u, dv in ((2, 1), (3, 3), (4, 2)):
        T += words('', [iword(u)]) + ['        XW, %d.0, 0, 0' % dv]
    for f, tag in fm.items():
        T += words(tag, a8_words(f))
    T += words('CN', data) + ['LAST    DD(BU,64), 0']
    return J.seam(src) + '\n'.join(T) + '\n        END, START\n', want


def frames(words, count):
    """A tape record's characters: six-bit frames, count words."""
    inv = {v: k for k, v in a8_codes().items() if v < 64}
    bits = 0
    for w in words[:count]:
        bits = bits << 64 | w
    n = count * 64
    return ''.join(inv.get((bits >> (n - 6 * (k + 1))) & 63, '~') for k in range(n // 6))


def main():
    args = sys.argv[1:]
    subs = []
    while '--sub' in args:
        i = args.index('--sub')
        subs.append((args[i + 1].replace('\\n', '\n'), args[i + 2].replace('\\n', '\n')))
        del args[i:i + 3]
    src, want = source()
    for old, new in subs:
        if src.count(old) != 1:
            raise SystemExit('--sub: %r occurs %d times, need exactly 1' % (old, src.count(old)))
        src = src.replace(old, new)
        print('INJECTED: %r -> %r' % (old, new))
    if '--asm-only' in args:
        print(src)
        return 0
    fails = []

    def check(ok, what):
        print(('PASS ' if ok else 'FAIL ') + what)
        if not ok:
            fails.append(what)
    sym, img, mem, r = J.run(src, MODULE, ('XIN', 'LAST'), 'HALT')
    check(r.returncode == 0 and 'ALL TESTS PASSED' in r.stdout, 'halted at HALT, from $EOJ: %s'
          % ' '.join(ln for ln in r.stdout.splitlines() if 'PC' in ln))

    def w(name, k=0):
        return mem[sym[name] // 64 + k]

    def ptr(name, base, size, k=0):
        return ((w(name, k) >> 40) // 64 - sym[base] // 64) // size
    names = {J.pseudo(n): n for n in ops()}
    nlog = ptr('MLOGX', 'MLOG', 1)
    log = [names.get(w('MLOG', k) >> 40, '?') for k in range(min(nlog, 90))]
    # the printer
    n = ptr('CAPX', 'CAP', 17)
    got = [decode_line([w('CAP', 17 * k + j) for j in range(17)]).rstrip() for k in range(min(n, 8))]
    check(got == want['print'], '$SPR lines: %s, want %s' % (got, want['print']))
    # the punch
    n = ptr('PCAPX', 'PCAP', 15)
    got = []
    for k in range(min(n, 3)):
        bits = 0
        for j in range(15):
            bits = bits << 64 | w('PCAP', 15 * k + j)
        cols = [(bits >> (960 - 12 * (c + 1))) & 0xFFF for c in range(80)]
        inv = {K.column_bits(c): c for c in 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789().,/+-'}
        inv[0] = ' '
        got.append(''.join(inv.get(c, '~') for c in cols).rstrip())
    check(got == want['punch'], '$SPU cards, by Appendix F: %s, want %s' % (got, want['punch']))
    # the tapes
    for u, ref in REFS.items():
        got, shape = [], []
        for k in range(NSLOT):
            h = w('TAPE%d' % ref, SLOT * k)
            if h == 0:
                break
            if h & 1:
                got.append('MARK')
                continue
            c = h >> 46
            text = frames([w('TAPE%d' % ref, SLOT * k + 1 + j) for j in range(17)], c)
            got.append(text.rstrip())
            shape.append((c, text))
        wr = [t.rstrip() for t in want['tape'][u]]
        check(got == wr, 'tape unit %d: %s, want %s' % (u, got, wr))
        size = [max(1, -(-6 * len(t) // 64)) for t in want['tape'][u] if t != 'MARK']
        check([c for c, _ in shape] == size and all('~' not in t for _, t in shape),
              'tape unit %d: records of %s words, want %s; the fill all blanks'
              % (u, [c for c, _ in shape], size))
    # what was read back
    for name, text in want['read']:
        ws = a8_words(text.ljust(8 * -(-len(text) // 8)))
        got = [w(name, k) for k in range(len(ws))]
        check(got == ws, 'read back %s: %r' % (name, text))
    check(w('RD') == fword(D('-6.5')), 'read back -6.50 under F8.2, past the carriage character')
    es = [w('ES', k) >> 45 for k in range(len(want['err']))]
    check(es == want['err'], 'FLIBER after each fault: %s, want %s' % (es, want['err']))
    check(w('ERRN') >> 45 == len(want['err']), 'and never otherwise')
    for reg in range(15):
        if reg != 9:
            check(w('XOUT', reg) == img[sym['XIN'] // 64 + reg], 'REGS $%d' % reg)
    # the order of MCP's operations
    check(log[:3] == ['SCR', 'SPR', 'SPR'], 'the reader, then the printer twice: %s' % log[:3])
    check(log.count('CHEX') == 2, '$CHEX once a unit (C22-6751 p.23)')
    tail = ['W', 'WAIT', 'REW', 'SCR', 'SPR', 'WEF', 'WAIT', 'EOJ']
    check(log[-len(tail):] == tail, 'the end: %s, want %s' % (log[-len(tail):], tail))
    print('OPERATIONS: ' + ' '.join(log))
    print('check_fortran_iocs_units: %d checks failed' % len(fails))
    print('ALL CHECKS PASSED' if not fails else 'FAILED')
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
