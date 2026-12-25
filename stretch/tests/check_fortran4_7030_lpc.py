#!/usr/bin/env python3
"""check_fortran4_7030_lpc.py [small] [chitran] [errors] -- the 7030 FORTRAN IV compiler's five
phases as links of MCP's own chain, called by the reconstructed LPC (docs/lpc.md):

    cd emu; python3 ../tests/check_fortran4_7030_lpc.py

A TYPE,COMPILGO,FORTRAN job goes in as source cards.  FTNPH3, FTNPH21, FTNPH22,
FTNPH23 and FTNPH1 (which has the 7030 SMAC in it) are this compiler's; each
finds its input on TWS, leaves its output there and ends with $EOJ.

STRAP IS STILL A STUB (emu/lpc_stub.strap): it adds up the words of the source it
is given and hands over the cards the host STRAP II punched for the program of
that sum.  Here the directory has the sums of the HOST COMPILER'S STRAP II source,
so a program is found, and the job runs, only if the 7030's source has the sum of
the host's.  Then the reconstructed BSS, MCP's loader and the program's own lines.

It needs emu/lpc_system.py and decks/lpc_7030.strap (branch stretch-emu-mcp) and
says SKIPPED without them.  On the emulator only: NOT YET RUN ON THE BLUESPEC MODEL.

GREEN 2026-12-25 with the files of stretch-emu-mcp at 189906a3: small, chitran (71,821,857
instructions for the job), errors.

INJECTIONS into decks/fortran4_7030_link.smac, OBSERVED (small's 3 checks):
  a file's last arc not marked: the program's lines FAIL.
  the head's last arc marked the file's last (JOINF): STRAP finds no program, and no lines: 2 FAILs.
  nine words to a card read (INPW): the lines FAIL.
"""
import json
import os
import re
import sys
import tempfile

import check_fortran4_7030_lib as L
from fortran4 import deck as f4deck
from fortran4 import CompileError, smacgen

EMUDIR = os.path.join(L.HERE, '..', 'emu')
JOBS = os.path.join(EMUDIR, 'jobs')


def directory(cards, reels):
    """STUBDIR and the binary decks, for the source the 7030's phases leave."""
    import lpc_system
    import prosa_dict
    progs = lpc_system.programs(cards, reels)
    sources = {}
    job = [c for c in cards if isinstance(c, str)]
    kind, cur = None, []
    for c in job + ['T        SUBTYPE,END']:
        if c[:1] == 'T' and c[9:].startswith('SUBTYPE'):
            if kind == 'FORTRAN':
                for first, cs in f4deck.programs(cur, 1):
                    try:
                        sources['\n'.join(x.rstrip() for x in cs)] = f4deck.Unit(first, cs).strap
                    except CompileError:
                        pass            # the phases say so themselves
            kind, cur = c[9:].split(',')[1].strip(), []
        else:
            cur.append(c.rstrip())
    out, rows, n = [], [], 0
    for k, (lines, binary) in enumerate(progs):
        strap = sources.get('\n'.join(x.rstrip() for x in lines))
        n += strap is not None
        name = 'SB%06d' % k
        out.append([name, ['%016x' % w for c in binary for w in c]])
        rows += [lpc_system.iqs_sum(smacgen.strap_cards(strap) if strap else lines),
                 prosa_dict.a6(name) << 16, len(binary) << 46]
    return out + [['STUBDIR ', ['%016x' % w for w in rows + [0, 0, 0]]]], n


def phases():
    import fortran_system
    return [[a.ljust(8), ['%016x' % w for c in L.processor(p).punch.images(clock=0)
                          for w in fortran_system.card_words(c)]] for p, a in L.AREAS.items()]


ERROR = """B JOB,WRONG
B TYPE,COMPILGO,FORTRAN
T        SUBTYPE,FORTRAN
      A = B(1)
      B = A
      CALL S
      RETURN
      END
      SUBROUTINE S
      A = 1.+
      END
"""


def job(name, *args):
    """run_job.py --chain on jobs/NAME.cards with this compiler's areas."""
    import check_fortran_jobs as F
    import run_job
    run_job.setup()
    path = name if os.path.isabs(name) else os.path.join(JOBS, name + '.cards')
    reels = dict(a.split('=', 1) for k, a in enumerate(args) if k and args[k - 1] == '--reel')
    cards = run_job.read_cards(path)
    more, n = directory(cards, reels)
    with tempfile.TemporaryDirectory() as d:
        areas = os.path.join(d, 'areas.json')
        with open(areas, 'w') as fh:
            json.dump({'areas': phases() + more}, fh)
        code, out = F.job('--chain', '--areas', areas, *args, path)
    return code, out, n


def main():
    if not os.path.exists(os.path.join(EMUDIR, 'lpc_system.py')):
        print('SKIPPED no emu/lpc_system.py: the LPC is on branch stretch-emu-mcp')
        return 0
    sys.path.insert(0, EMUDIR)
    import check_fortran_jobs as F
    cases = ['small', 'chitran', 'errors']
    which = [a for a in sys.argv[1:] if a in cases] or cases
    if 'small' in which:
        code, out, n = job('small')
        if '-v' in sys.argv:
            print(out)
        real = re.search(r'STUBS for (.*)', out)
        L.result(real and not re.search('FTN', real[1]), 'small: the five phases are the 7030\'s: stubs for %s' % (real and real[1]))
        L.result('THIS SOURCE' not in out, 'small: STRAP finds the %d programs by the host\'s source' % n)
        L.result(code == 0 and F.printed(out, 'SMALL') == F.SMALL, 'small: the program\'s lines')
    if 'chitran' in which:
        code, out, n = job('chitran', '--reel', 'PUL=PUL04156', '--tape-text',
                           '04156=' + os.path.join(F.DECKS, 'ad0646577_chitran.tape4156'))
        if '-v' in sys.argv:
            print(out)
        L.result('THIS SOURCE' not in out, 'chitran: STRAP finds the %d programs by the host\'s source' % n)
        steps = re.search(r'\((\d+) instructions', out)
        L.result(code == 0, 'chitran: MCP takes the deck, %s instructions' % (steps and steps[1]))
        F.chitran.compare(L.result, F.printed(out, 'CHITRAN') or [''])      # the report's lines
    if 'errors' in which:
        with tempfile.TemporaryDirectory() as d:
            path = os.path.join(d, 'x.cards')
            with open(path, 'w') as fh:
                fh.write(ERROR + 'B JOB,HELLO\n*%s\n' % os.path.join(JOBS, 'hello.strap'))
            code, out, n = job(path)
        if '-v' in sys.argv:
            print(out)
        got = re.findall(r'FORTRAN IV ERROR (\d+) AT CARD (\d+)', out)
        L.result(got == [('052', '00002'), ('013', '00002')],
                 'errors: a line for each program, code 52 at its card 2 and code 13 at its card 2: %s' % got)
        L.result('JOB NOT RUN' in out and 'HELLO FROM A JOB' in out, 'errors: the job is not run, the next one is')
    return L.finish()


if __name__ == '__main__':
    sys.exit(main())
