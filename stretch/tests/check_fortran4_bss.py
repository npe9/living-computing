#!/usr/bin/env python3
"""check_fortran4_bss.py -- CHITRAN compiled by strap/fortran4, its punched
relocatable cards and the library's put through the RECONSTRUCTED BSS processor
(decks/bss_7030.strap) and MCP's OWN loader and resume load (printed
pp.320-334, IBM's code), then run where they loaded it.

>>> decks/bss_7030.strap is a RECONSTRUCTION, not IBM's code, and so is the
>>> compiler.  What this shows is that the three fit: the compiler's and
>>> strap2's cards are ones BSS lays out and IBM's loader loads, and the job
>>> then prints what check_fortran4_chitran.py expects of it. <<<

RUN 1, BSS: CHITRAN's 16 subprograms (240 cards) and the FORTRAN branch card as
  its input, 174 library cards as core images.  Its map must give the
  programs from 33.0 in deck order and the library above them in the order
  fetched (C28-6379 p.7), with the sizes strap2 punched.
RUN 2, MCP: the LOADER image (pp.99-334) with what run 1 left, as in
  check_bss_mcp_load.py, whose header lists what is planted and cites it.
  YRESL1 to $RET is IBM's code.  Every card must be fetched once, the loader's
  error word stay as it was, and the job end by running out of cards.

SCAFFOLD, not evidence of anything:
  - The disk (TWS, the library's areas) is core images; $FETCH is
    check_bss_mcp_load's stub.  At $RET the stub enters *MAIN* by SICBU,
    and stops at the job's first $MCP call.
  - Cards, tape, FREQUENCY's disk arcs and the printer are core images too,
    by fortran4_job.py's hooks, assembled into the library's IOCS deck.
CHOSEN:
  - The upper limit 65536, so that both runs' core images have room above it
    or between the programs and the commons.
  - The library as seven decks, IOCS with all its entries one of them, since
    its fragments share storage.  SIN's deck is there and never called: BSS
    must not fetch it.
  - A library entry's label has a Q added, as ENTER's name is a symbol of the
    same assembly.  FLIBER is reached through a transfer vector.

WHAT IT FOUND: bss_7030.strap read a transfer vector's names a word at a time
from each data card.  A card has 732 bits (C22-6729 p.187), so the twelfth
name of a longer vector lies on two cards and was lost: message 3, "T.V.
11111+ INCOMPLETE".  *MAIN* here has more than eleven.  Example 4's vectors are
short.

GREEN RUN 2026-12-24 on the functional emulator only, NOT YET RUN ON THE
BLUESPEC MODEL.

INJECTIONS into decks/bss_7030.strap, in a copy, OBSERVED 2026-12-24:
  B1 the names read a word at a time, as before: BSS stops with message 3.
  B2 the bits so far forgotten at each data card: the same.
  B3 a subprogram's scanned extent one word short: NOT CAUGHT; the program
     card's size is the larger (deck rule C4).  check_bss_example4.py is that
     rule's check.
  B4 the relocation table's vector length one low: the run hits its cap,
     5 FAILs.
"""
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'strap'))
import check_bss_example4 as ex4                                 # noqa: E402
import check_bss_mcp_load as load                                # noqa: E402
import check_fortran4_chitran as chitran                         # noqa: E402
import fortran4_job as J                                         # noqa: E402
import mcp_image                                                 # noqa: E402
from strap_asm import assemble                                   # noqa: E402

UPPER = 65536               # CHOSEN: the problem program's upper limit
# Core images while BSS runs (between its table and its own code), and while
# the job is loaded and run (between the programs and blank common).
BSS_TWS = 0o110000
DRIVER, TWSD = 7000, 8000
J.READER, J.TAPE, J.DISK, J.PRINT = 18000, 18100, 18600, 26900
FILES = chitran.FILES
KSILO = ex4.KSILO

# The library's decks: entry names, fragments.  IOCS is one subprogram, as its
# fragments share their working storage; the scaffold's hooks are in it.
IOENT = ('IOWS IOWI IOWE IORS IORI IORE IOBWS IOBWI IOBWE IOBRS IOBRI IOBRE IOREW IOEFL IOBSP '
         'FIRET FISTP FLIBER').split()
LIBRARY = [(['SIN', 'COS'], ['sincos']), (IOENT, J.IOCS), (['FREQ'], ['freq']), (['BOOL'], ['bool']),
           (['ALOG'], ['alog']), (['FISIP'], ['init']), (['ATAN'], ['atan'])]


def fragment(f):
    return open(os.path.join(J.LIBDIR, f + '.strap')).read()


def library_deck(names, frags, lines=()):
    """One library subprogram: its fragments behind a program card and a
    transfer vector.  An entry's label gets a Q, because the ENTER card's name
    is a symbol of the assembly too."""
    text = '\n'.join(list(lines) + [fragment(f) for f in frags])
    code = '\n'.join(l.split('!')[0] for l in text.split('\n'))
    calls = ['FLIBER'] if re.search(r'\bFLIBER\b', code) and 'FLIBER' not in names else []
    out = []
    for l in text.split('\n'):
        c, _, note = l.partition('!')
        for n in names:
            c = re.sub(r'(?<![A-Z0-9$])%s(?![A-Z0-9])' % n, n + 'Q', c)
        m = re.match(r'([A-Z][A-Z0-9]*)( +)(\S.*)', c)
        if m:                           # the name keeps columns 1-8
            c = '%-8s%s' % (m.group(1), m.group(3))
        out.append(c)
    src = ['        PUNREL', '        PUNFPC, LASTWRD, 0']
    src += ['%-8sENTER, %sQ' % (n, n) for n in names]
    src += ['        XW, 0, %d' % len(calls)]
    src += ['%-8s(A=)DD(BU,64,8),%-8s=' % (n, n) for n in calls]
    return '\n'.join(src + out + ['        CNOP', 'LASTWRD SYN, $', '        END']) + '\n'


def images(p2):
    return p2.punch.images(clock=0o1234)


def words_of(cards):
    return [w for c in cards for w in ex4.card_words(c)]


def tws_words(cards):
    out = []
    for k, c in enumerate(cards):
        out += [0] * (ex4.tws_offset(k) - len(out)) + ex4.card_words(c)
    return out


# ---- run 1: BSS ------------------------------------------------------------------
def run_bss(tmp, tws, libs):
    """BSS on the cards.  The deck is built as check_bss_example4 builds
    Example 4's, with the images below the deck, where there is room."""
    rows = ['        SLC, (8)%o.0' % BSS_TWS, 'TWS     SYN, $']
    rows += ['        DD(BU,64), (16)%016X' % w for w in tws_words(tws)]
    at = BSS_TWS + len(tws_words(tws))
    directory = []
    for names, cards in libs:
        directory += [(n, at, len(cards)) for n in names]
        ws = words_of(cards)
        rows += ['        DD(BU,64), (16)%016X' % w for w in ws]
        at += len(ws)
    rows.append('LIBDIR  SYN, $')
    for n, a, k in directory:
        rows += ['        DD(BU,64), (16)%016X' % ex4.a8_word(n), '        XW, (8)%o.0, %d' % (a, k)]
    rows.append('        DD(BU,64), 0')
    assert at + 2 * len(directory) < 0o200000
    rows += ['        SLC, (8)%o.0' % (KSILO + 8), '        DD(BU,64), (16)%016X' % (UPPER << 18)]
    rows += ['        DD(BU,64), (16)%016X' % 0] * 3
    src = open(ex4.DECK).read()
    for old, new in (('TWSA    XW, INPUT', 'TWSA    XW, TWS'), ('LIBA    XW, INPUT', 'LIBA    XW, LIBDIR')):
        assert src.count(old) == 1
        src = src.replace(old, new)
    tail = '        END, BSS\n'
    assert src.endswith(tail)
    ex4.DUMP_FIRST = 0o100000
    return ex4.run(src[:-len(tail)] + '\n'.join(rows) + '\n' + tail, tmp, 'F4')


# ---- run 2: MCP's loader, then the job ---------------------------------------------
def build_mcp(tws, libs, order, mem, base, iocs):
    """The LOADER image with what BSS left, the disk as core images, and
    check_bss_mcp_load's $FETCH stub; when the loader gives $RET the stub
    enters *MAIN* by SICBU, and the job's own B,$MCP ends the run."""
    image = mcp_image.build(False, mcp_image.pages(99, 334), end_at='SDISP')[0]
    S = image.symtab
    words = dict(image.words)

    def at(nm):
        return S[nm] // 64
    plant = {TWSD + 2 + k: w for k, w in enumerate(tws_words(tws))}
    areas, a = [], TWSD + 2 + len(tws_words(tws)) + 16
    for name in order:
        ws = words_of(dict((n[0], c) for n, c in libs)[name])
        plant.update((a + k, w) for k, w in enumerate(ws))
        areas.append(('LB' + name.ljust(6)[:6], a, len(ws)))
        a += len(ws) + 16
    assert a < J.READER
    for w, v in table(mem, base).items():
        plant[w] = v
    ks = at('KSILO')
    for k in range(8, 12):
        plant[ks + k] = mem[ks + k]
    plant[ks + 2] = words[at('ABSSID')]
    plant[ks + 1] = words.get(ks + 1, 0) | 1 << (63 - 19)
    plant[at('SICBU')] = load.SICS
    for at0, recs in ((J.READER, chitran.read('.data')), (J.TAPE, chitran.read('.tape4156'))):
        for r, c in enumerate(recs):
            for k, w in enumerate(J.text_words(c.ljust(80))):
                plant[at0 + 10 * r + k] = w

    def sym(nm, label=None, extra=0):
        v = S[nm] + extra
        return '%-8sSYN,(8)%o.%02o' % (label or nm, v // 64, v % 64)
    drv = ['        SLC,32.0', '        B,SDMCP', '        SLC,%d.0' % DRIVER,
           sym('YRESL1'), sym('YLOAD'), sym('YLOAD', 'RYLOAD', -32), sym('YRLDTA'), sym('YDFRDA'),
           sym('YBCBU'), sym('SICBU'),
           'START   B,YRESL1',
           'SDMCP   BB,JOBIN,DONE',             # the job's own MCP call: its end
           '        L(BU,64),SICBU', '        K(BU,64),SICW', '        BAE,SFETCH',
           '        LI(BU,1),1', '        ST(BU,1),JOBIN',      # $RET (p.333 ll.4-5)
           '        LV,$15,SICBU', '        B,0($15)',          # *MAIN*'s entry
           'DONE    B,DONE',
           'SFETCH  SX,$1,SAV1', '        L(BU,48),YRLDTA', '        KF(BU,48),TWSNM', '        BAE,FTWS']
    for i in range(len(areas)):
        drv += ['        KF(BU,48),NM%d' % i, '        BAE,FL%d' % i]
    addr = ['        L(BU,24),YDFRDA', '        ST(BU,24),TMPV', '        LV,$1,TMPV']
    drv += ['NOAREA  B,NOAREA', 'FTWS    NOP'] + addr + ['        V+I,$1,%d.0' % TWSD, '        B,FCOPY']
    for i, (_n, a0, _l) in enumerate(areas):
        drv += ['FL%d     NOP' % i] + addr + ['        KV,$1,LEN%d' % i, '        BXL,FLA%d' % i,
                '        B,FEND', 'FLA%d    V+I,$1,%d.0' % (i, a0), '        B,FCOPY']
    drv += ['FCOPY   SX,$2,SAV2', '        LX,$2,SERVED', '        V+I,$2,1.0', '        SX,$2,SERVED',
            '        LX,$2,SAV2']
    for k in range(15):
        drv += ['        L(BU,64),%d.0($1)' % k, '        ST(BU,64),YBCBU+%d.0' % k]
    drv += ['        LX,$1,SAV1', '        B,YLOAD', 'FEND    LX,$1,SAV1', '        B,RYLOAD', '        CNOP',
            'SAV1    XW,0', 'SAV2    XW,0', 'TMPV    XW,0', 'SERVED  XW,0', 'JOBIN   DD(BU,64),0',
            'SICW    DD(BU,64),(16)%016X' % load.SICS,
            'TWSNM   DD(BU,64),(16)%016X' % (load.a6name('))))))))') << 16)]
    for i, (n, _a, ln) in enumerate(areas):
        drv += ['NM%d     DD(BU,64),(16)%016X' % (i, load.a6name(n) << 16), 'LEN%d    XW,%d.0' % (i, ln)]
    d = assemble('\n'.join(drv + ['        END,START']) + '\n')
    assert max(w for w in d.words if w != 32) < TWSD
    for w, v in d.words.items():
        assert w not in words
        words[w] = v
    for w, v in plant.items():
        assert w not in words or ks <= w < ks + 12 or w == at('SICBU'), '%o' % w
        words[w] = v
    image.words, image.end_pc = words, d.end_pc
    served = len(tws) - 1 + sum(ln // 15 for _n, _a, ln in areas)
    checks = [('fetches_%d' % served, str(d.symtab['SERVED'] // 64), served << 46),
              ('no_loader_error', str(at('YLJSLT')), words[at('YLJSLT')]),
              ('stopped_for_no_more_cards', str(iocs['STOPCD']), 4 << 46)]
    return image, checks, d


def table(mem, base):
    """The relocation table's words, walked by its links (spec 5.4)."""
    out, r = {}, base
    while True:
        ncom, tv, nxt = mem[r + 2] >> 45, mem[r + 1] >> 18 & 0o777777, mem[r + 1] & 0o777777
        for k in range((3 * 64 + ncom * 32) // 64 + tv):
            out[r + k] = mem[r + k]
        if not nxt:
            return out
        r = nxt


def main():
    fails = []

    def check(ok, what):
        print(('PASS ' if ok else 'FAIL ') + what)
        if not ok:
            fails.append(what)
    units = J.fortran4.compile_deck(chitran.read('.cards'))
    decks = [images(J.assembly.assemble(u.strap)) for u in units]
    tws = [c for d in decks for c in d] + ex4.punch(['        PUNREL', '        FEND'])
    hooks = J.scaffold(len(chitran.read('.data')), len(chitran.read('.tape4156')), FILES)
    libs, sizes, iocs = [], {}, None
    for names, frags in LIBRARY:
        p2 = J.assembly.assemble(library_deck(names, frags, hooks if 'IOWS' in names else ()))
        libs.append((names, images(p2)))
        sizes[names[0]] = J.Sub(names[0], p2).size
        if 'IOWS' in names:
            iocs = {n: v // 64 for n, v in J.symbols(p2).items()}
    print('INFO %d subprogram cards, %d library cards' % (len(tws) - 1, sum(len(c) for _, c in libs)))
    with tempfile.TemporaryDirectory() as tmp:
        got, out = run_bss(tmp, tws, libs)
        if got is None:
            check(False, 'BSS ran to its halt: ' + out[-600:])
            return 1
        check(got['errc'] == 0, 'BSS: ERRC %d %s' % (got['errc'], got['lines'][:2] if got['errc'] else ''))
        rows, coms, _ = ex4.map_rows(got['lines'])
        for l in got['lines']:
            print('MAP ' + l.rstrip())
        if got['errc']:
            return 1
        # the allocation rule of C28 p.7: from 33.0, in deck order
        org, want = 33, []
        for u in units:
            size = J.Sub(u.name, J.assembly.assemble(u.strap)).size
            want.append((u.name, '%06o' % org, '%06o' % size, 'NO'))
            org += size
        subs = [(r[0], r[1], r[3], r[4]) for r in rows]
        check(subs[:16] == want, 'the map: the 16 program units from 33.0 in deck order, their '
              'punched sizes')
        lib = [r for r in subs[16:] if r[2] != 'E. P.']
        order, ok = [r[0] for r in lib], True
        for n, o, z, y in lib:
            ok = ok and (o, z, y) == ('%06o' % org, '%06o' % sizes.get(n, -1), 'YES')
            org += sizes.get(n, 0)
        check(ok and set(order) == {n[0] for n, _ in LIBRARY} - {'SIN'},
              'the map: the library above them in the order fetched, %s; SIN, never called, '
              'not fetched' % ' '.join(order))
        blank = max(J.Sub(u.name, J.assembly.assemble(u.strap)).blank for u in units)
        base = got['mem'][KSILO + 9] >> 46
        check(coms[0] == ('', '%06o' % (UPPER - blank), '%06o' % blank) and base == UPPER - blank,
              'the map: blank common %s' % (coms[0],))
        iocs_at = int([r[1] for r in lib if r[0] == 'IOWS'][0], 8)
        iocs = {n: v + iocs_at for n, v in iocs.items()}
        disk = [n[0] for n, _ in LIBRARY if n[0] in order]
        image, checks, d = build_mcp(tws, libs, disk, got['mem'], base, iocs)
        out, err = run_job(tmp, 'StretchFortran4BssTb', image, checks, d, iocs)
    if err:
        print(err[-3000:])
    load.report(out, len(checks), "MCP's loader loads the job, which runs to its end (%d checks)"
                % len(checks))
    fails += ['bench'] * load.fails
    core = {int(a): int(v, 16) for a, v in re.findall(r'MEMDUMP (\d+) ([0-9a-f]+)', out or '')}
    if core:
        n = ((core[iocs['PRX']] >> 46) - J.PRINT) // 17
        chitran.compare(check, [J.decode_line([core[J.PRINT + 17 * k + i] for i in range(17)]).rstrip()
                                for k in range(n)])
    print('%d checks failed' % len(fails) if fails else 'ALL CHECKS PASSED')
    return 1 if fails else 0


def run_job(tmp, module, image, checks, d, iocs):
    os.environ['R2B_DUMP'] = '%o,%o' % (iocs['PRX'], J.PRINT + 17 * 370 - iocs['PRX'])
    load.CYCLE_BOUND = load.STEP_CAP = 200000000      # clocks on the model
    return load.run_mcp(tmp, module, image, checks, d)


if __name__ == '__main__':
    sys.exit(main())
