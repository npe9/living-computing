#!/usr/bin/env python3
"""check_fortran_iocs_job.py [--sub OLD NEW]... [--asm-only] -- the FORTRAN
job's beginning and ends: decks/fortran_lib/init.strap (FISIP, a stand-in for
the initializing routine) and stop.strap (RETURN, STOP, the end of the system
input), and PAUSE as it is compiled in line.  Plan and record:
docs/reading_notes/fortran_bss_plan.md R3b and R3e.

MCP IS SCAFFOLD.  Every "B, $MCP" of the assembled source becomes
SIC,MCPIC;B,MCPSTB (seam()), because a plain branch leaves a stub no way to
find its parameters; MCP itself learns the address from the IF interrupt.
The stub logs each operation half word.  $EOJ and $ABEOJ go on with the
driver's next case, $HOLD returns at once (the operator's start).  So this
checks which operations are asked for and in what order, not what MCP does.
That the fragment as punched holds B,$MCP and the right operation is checked
apart, on its own assembly.

THE ORACLES.
  FISIP, called by SIC and by LVI after the mask register was filled and $15
    given count 12345 and refill 54321: bits 20-47 of $MASK are bit 21 alone
    (C22-6751 p.23, C22-6728-1 p.14; bits 0-19 and 48-63 cannot be stored,
    Reference Manual printed p.37), $15's refill 0, its count kept.  THE MASK
    IS MCP'S, NOT FORTRAN'S, which is not held.
  FIRET: the closing-out, then $EOJ (C22-6751 pp.18, 23).  FISTP: the
    closing-out, then $ABEOJ (pp.9, 23).  FIEOF: one line, which must be the
    last line BI-CHI's run printed (decks/fortran/ad0663887_bichi.output), then
    as FIRET.  None comes back.  PAUSE goes on.

RUN 2026-12-24 ON THE EMULATOR ONLY (emu/with_emu.sh); not yet run on the
Bluespec model.

INJECTIONS, OBSERVED 2026-12-24 on the emulator; FAIL lines:
  J1 FIMSK with bit 22 on too             2: FISIP's mask, both links
  J2 no zero refill                       2: FISIP's $X15, both links
  J3 STOP through $EOJ                    1: the order of operations (and not
     "as punched", which reads the file, not the injected source)
  J4 RETURN without the closing-out       1: the order of operations
  J5 the EOF line to unit 1.0             1: the unit
"""
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, '..', 'strap'))
sys.path.insert(0, HERE)
from check_fortran_iocs_out import decode_line   # noqa: E402

LIBDIR = os.path.join(HERE, '..', 'decks', 'fortran_lib')
FRAGMENTS = ['iocs_fmt.strap', 'iocs_out.strap', 'init.strap', 'stop.strap']
MODULE = 'StretchFortranIocsJobTb'
MCPCALL = re.compile(r'^(.{8})B, \$MCP( *)', re.M)


def seam(text):
    """Every "B, $MCP" as SIC,MCPIC;B,MCPSTB: the parameters still follow at
    the next half word, whose address SIC leaves in MCPIC (R3a's record)."""
    return MCPCALL.sub(r'\1SIC, MCPIC; B, MCPSTB', text)


def fragment(name):
    return open(os.path.join(LIBDIR, name)).read()


def stub(ops):
    """MCP, SCAFFOLD.  Each call's operation half word goes to MLOG; then
    ops[name] = lines run with $3 = the address of the operation's half word
    and $5, $6 free, ending in B,MRETn (back past n half words) or elsewhere.
    An operation not listed stops at MISOP."""
    L = ['MCPSTB  SX, $3, MSV', '        SX, $5, MSV+1.0', '        SX, $6, MSV+2.0',
         '        LV, $3, MCPIC', '        LV, $5, MLOGX', '        L(BU,24), 0($3)',
         '        ST(BU,24), 0($5)', '        V+I, $5, 1.0', '        SV, $5, MLOGX']
    for k, name in enumerate(ops):
        L += ['        K(BU,24), MOPS+%d.0' % k, '        BAE, MOP%d' % k]
    L += ['MISOP   BEW, $']
    for k, (name, lines) in enumerate(ops.items()):
        L += ['MOP%-4d NOP' % k] + lines
    for n in range(1, 5):
        L += ['MRET%d   V+I, $3, %d' % (n, n), '        B, MRET']
    L += ['MRET    SVA, $3, MRETB', '        LX, $3, MSV', '        LX, $5, MSV+1.0',
          '        LX, $6, MSV+2.0', 'MRETB   B, 0']
    return L


def run(src, module, dump, halt, env=None):
    """Assemble src, run it to `halt`, return (symbols, image, dump, stdout)."""
    from strap_asm import assemble
    prog = assemble(src)
    sym = prog.symtab
    first, last = sym[dump[0]] // 64, sym[dump[1]] // 64
    with tempfile.TemporaryDirectory() as tmp:
        deck = os.path.join(tmp, module + '.strap')
        with open(deck, 'w') as f:
            f.write(src)
        r = subprocess.run(['./run_program.sh', deck, module, 'PC=%d' % (sym[halt] // 32),
                            'DUMP=%d,%d' % (first, last - first + 1), 'STEPS=20000000',
                            'FASTLOAD=' + os.path.join(tmp, module + '.hex')],
                           cwd=HERE, capture_output=True, text=True)
    mem = {int(a): int(v, 16) for a, v in
           re.findall(r'^MEMDUMP (\d+) ([0-9a-f]{16})$', r.stdout, re.M)}
    if len(mem) != last - first + 1:
        print(r.stdout[-1500:], r.stderr[-1500:])
        raise SystemExit('FAILED: the dump holds %d of %d words' % (len(mem), last - first + 1))
    return sym, prog.words, mem, r


def pseudo(name):
    """The 24-bit operation half word of $name (strap/opcodes.py, C22-6678-1 p.42)."""
    from strap_asm import assemble
    return assemble('        SLC, 100.0\n        , $%s\n        END\n' % name).words[100] >> 40


CASES = [('FIRET', '15'), ('FISTP', '15'), ('FIEOF', '15')]


def source():
    L = ['! check_fortran_iocs_job.py driver (SCAFFOLD)', '        SLC, 1000.0']
    # FISIP by both links; the mask register and $15 read back after each
    for k, link in enumerate(('SIC, $X15', 'LVI, $15, $+1.0')):
        L += ['START%d  TI, 1, BADMSK, $MASK' % k, '        LX, $15, X15S', '        CNOP',
              '        ' + link, '        B, TVFISIP', '        SX, $15, GOT15+%d.0' % k,
              '        TI, 1, $MASK, GOTMSK+%d.0' % k]
    # each job end; the stub's $EOJ and $ABEOJ go on at NEXT
    for k, (name, _) in enumerate(CASES):
        L += ['        LVI, $14, CONT%d' % k, '        SV, $14, NEXT', '        CNOP',
              '        LVI, $15, $+1.0', '        B, TV' + name,
              '        B, CAME                         !it came back: wrong',
              'CONT%d   NOP' % k]
    # PAUSE as it is compiled in line: goes on after the operator's start
    L += ['        LVI, $7, 7.0', '        B, $MCP', '        , $HOLD', '        SV, $7, PAUSED',
          'HALT    BEW, $', 'CAME    L(BU,24), ONES', '        ST(BU,24), BACK',
          '        LV, $14, NEXT', '        B, 0($14)',
          'FIOCLS  SX, $5, CLSV                    !SCAFFOLD closing-out: logged as 1',
          '        LV, $5, MLOGX', '        L(BU,24), ONE24', '        ST(BU,24), 0($5)',
          '        V+I, $5, 1.0', '        SV, $5, MLOGX', '        LX, $5, CLSV',
          '        B, 0.0($15)',
          'FLIBER  BEW, $', 'FIOGET  B, FLIBER',
          'FIOPUT  SX, $13, PUTS13             !SCAFFOLD printer: capture the line',
          '        LV, $13, 0.0($15)']
    for k in range(17):
        L += ['        L(BU,64), %d.0($13)' % k, '        ST(BU,64), CAP+%d.0' % k]
    L += ['        LV, $13, 0.32($15)', '        LV, $13, 0($13)', '        SV, $13, CAPU',
          '        LX, $13, PUTS13', '        B, 1.0($15)']
    for n in ['FISIP'] + [c[0] for c in CASES]:
        L += ['        CNOP', 'TV%-6sB, %s' % (n, n), '        NOP']
    ops = {'EOJ': ['        LV, $5, NEXT', '        B, 0($5)'],
           'ABEOJ': ['        LV, $5, NEXT', '        B, 0($5)'], 'HOLD': ['        B, MRET1']}
    src = '\n'.join(L) + '\n' + '\n'.join(stub(ops)) + '\n'
    for fr in FRAGMENTS:
        src += '\n! ---- decks/fortran_lib/%s ----\n' % fr + fragment(fr)
    T = ['        CNOP', 'FIRST   DD(BU,64), 0', 'BADMSK  DD(BU,64,16), (16)0000F5A5A5A50000',
         'X15S    XW, 100.0, 12345, 54321', 'GOT15   DD(BU,64), 0', '        DD(BU,64), 0',
         'GOTMSK  DD(BU,64), 0', '        DD(BU,64), 0', 'NEXT    XW, 0, 0, 0',
         'BACK    DD(BU,64), 0', 'PAUSED  XW, 0, 0, 0', 'ONES    DD(BU,64,16), (16)FFFFFFFFFFFFFFFF',
         'ONE24   DD(BU,64,16), (16)0000010000000000',
         'CLSV    DD(BU,64), 0', 'PUTS13  DD(BU,64), 0', 'CAPU    XW, 9.0, 0, 0',
         'MCPIC   XW, 0, 0, 0', 'MSV     DD(BU,64), 0', '        DR(N), (4)',
         'MLOGX   XW, MLOG, 0, 0', 'MLOG    DD(BU,64), 0', '        DR(N), (15)',
         'CAP     DD(BU,64), 0', '        DR(N), (16)']
    T += ['%-7s DD(BU,64,8), (8)%022o' % ('MOPS' if k == 0 else '', pseudo(n) << 40)
          for k, n in enumerate(ops)]
    return seam(src) + '\n'.join(T + ['LAST    DD(BU,64), 0']) + '\n        END, START0\n'


def main():
    args = sys.argv[1:]
    subs = []
    while '--sub' in args:
        i = args.index('--sub')
        subs.append((args[i + 1].replace('\\n', '\n'), args[i + 2].replace('\\n', '\n')))
        del args[i:i + 3]
    src = source()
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
    sym, img, mem, r = run(src, MODULE, ('FIRST', 'LAST'), 'HALT')
    check(r.returncode == 0 and 'ALL TESTS PASSED' in r.stdout, 'halted at HALT')

    def w(name, k=0):
        return mem[sym[name] // 64 + k]
    # the seam changes only the call: as punched, stop.strap assembles to
    # B,$MCP and the operation, half word after half word
    from strap_asm import assemble
    plain = assemble('        SLC, 1000.0\nFIOCLS  NOP\nFIOPUT  NOP\nIOLINE  NOP\nIOUNIT  NOP\n'
                     'IODIRF  NOP\n'
                     + fragment('stop.strap') + '\n        END\n')
    half = {}
    for a, v in plain.words.items():
        half[2 * a], half[2 * a + 1] = v >> 32, v & 0xFFFFFFFF
    mcp = assemble('        SLC, 100.0\n        B, $MCP\n        NOP\n        END\n').words[100] >> 32
    for name, op in (('FIRET', 'EOJ'), ('FISTP', 'ABEOJ')):
        h = plain.symtab[name] // 32
        at = [k for k in range(h, h + 8) if half.get(k) == mcp]      # the first is its own
        check(at and half[at[0] + 1] >> 8 == pseudo(op),
              '%s as punched: B,$MCP then the half word of $%s' % (name, op))
    for k, link in enumerate(('SIC', 'LVI')):
        m = w('GOTMSK', k)
        # Reference Manual printed p.37: mask bits 0-19 are permanently ones
        # and 48-63 zeros; the maskable part is 20-47
        check((m >> 16) & 0xFFFFFFF == 1 << 26, 'FISIP by %s: $MASK bits 20-47 = %07x, IF alone'
              % (link, (m >> 16) & 0xFFFFFFF))
        check(w('GOT15', k) & 0x3FFFF == 0 and (w('GOT15', k) >> 18) & 0x3FFFF == 12345,
              'FISIP by %s: $X15 refill 0, count kept (%016x)' % (link, w('GOT15', k)))
    names = {pseudo(n): '$' + n for n in ('EOJ', 'ABEOJ', 'HOLD')}
    names[1] = 'FIOCLS'
    n = (w('MLOGX') >> 40) // 64 - sym['MLOG'] // 64
    log = [names.get(w('MLOG', k) >> 40, '%016x' % w('MLOG', k)) for k in range(max(0, min(n, 16)))]
    want = ['FIOCLS', '$EOJ', 'FIOCLS', '$ABEOJ', 'FIOCLS', '$EOJ', '$HOLD']
    check(log == want, 'FIRET, FISTP, FIEOF, PAUSE: %s, want %s' % (log, want))
    check(w('BACK') == 0, 'no job end came back')
    check(w('PAUSED') >> 40 == 7 * 64, 'the program goes on after $HOLD')
    line = decode_line([w('CAP', k) for k in range(17)]).rstrip()
    out = open(os.path.join(HERE, '..', 'decks', 'fortran', 'ad0663887_bichi.output')).read()
    check(line == out.splitlines()[-1], 'FIEOF prints %r, BI-CHI\'s last line %r'
          % (line, out.splitlines()[-1]))
    check(w('CAPU') >> 40 == 0, 'on the system printer (unit 0)')
    print('check_fortran_iocs_job: %d checks failed' % len(fails))
    print('ALL CHECKS PASSED' if not fails else 'FAILED')
    return 1 if fails else 0


if __name__ == '__main__':
    sys.exit(main())
