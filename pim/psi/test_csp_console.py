#!/usr/bin/env python3
"""csp_console.py checked.

    python3 psi/test_csp_console.py                      what needs no checkpoint (about 2 s)
    M5_CACHE=slim.pkl pypy3 psi/test_csp_console.py --boot       and a boot (about 60 s)

Without a checkpoint: the held command table, qualifiers, boot.init and
usercom.init read as expected; every command of the table answers (served,
or refused by name); the maintenance path on two small PEs; a console line
of the printed form (e-sysman.tex:107) from ref/pimm's own display_console.
--boot: `BOot' by the held impl/1 and ipl/1, PIMOS to its login service on
two PEs, the console's lines; stops, steps, a spied predicate and a changed
register on the way; the watched run executes the same instructions as one
that nothing watches.

Injections, each in a private copy of csp_console.py, OBSERVED 2026-12-27
(the FAIL lines of `test_csp_console.py --boot'):
  DR and MDR1 not restored          the Refuge Stack check
  a write reaches every PE          one register of one PE; the console line
  the value never stored            six: the register, memory, PE and split checks
  the cost counted per PE           a write to four PEs costs one's
  GO without IPL                    the test dies (no machine to run)
  ++ stops after one reference      memory, + and ++
  the panel's colours exchanged     both panel checks
  any beginning spells a command    shortest spellings
  one step too many after a stop    ten steps (--boot)
  the main switch ignored           the main switch, and the three after it (--boot)
  a spied predicate shown once      the spied calls (--boot)
  a stop that changes register 0    the test dies: PIMOS does not go on (--boot)
"""
import os
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import csp_console as C     # noqa: E402

BAD = []


def ok(name, got, want=True):
    good = got == want
    print('%s %s%s' % ('ok  ' if good else 'FAIL', name, '' if good else ': %r, wanted %r' % (got, want)))
    if not good:
        BAD.append(name)


def small(n, k=0, value=7):
    """N PEs of ref/pimm with the IPL image alone; PE k shows an integer."""
    import pimm
    import pimm_pe
    s = pimm_pe.System(pimm.Machine(), n)
    pe = s.pes[k]
    a = pe.alloc(2)
    pe.mem[a], pe.mem[a + 1] = (pimm.INT, value), (pimm.ATOM, 0)
    pe.spawn(pimm.predicate(pe.im, 'top', 'display_console_0/1'), [(pimm.LIST, a)])

    def drive():
        s.run()
        return 'nothing left to run'
    return C.Machine(s, drive)


def stub():
    return {'impl': lambda: (True, 'IMPL'), 'ipl': lambda: (True, 'IPL')}


def console(n=2, make=None, directory='.'):
    return C.Console(make or (lambda: small(n, n - 1)), n, HELD, directory, stub())


def quick():
    h = HELD
    ok('46 commands in the held table', len(h.commands), 46)
    # the capitals of each help text's usage are the table's shortest spelling
    import re
    caps = {}
    for text in h.strings['csp_help_command']:
        for w in re.findall(r'\$(?:\[<PE Number>@\])?([A-Za-z]+)', text.split('Function')[0]):
            if w.lower() in h.commands and re.match('[A-Z]', w):
                caps[w.lower()] = len(re.match('[A-Z]+', w).group(0))
    differ = sorted(k for k, n in caps.items() if h.commands[k][0] != n)
    ok('the help texts\' capitals against the table (%d commands)' % len(caps), differ, DIFFER)
    ok('boot.init', (h.boot['ipl'], h.boot['start'], h.boot['patch']),
       (['on', 'pimos:pimm_ipl.kbn', 'pimos:pimm_ipl.sym'], ['pimos', '20c'], ['on', 'pmpsi:pimm_patch.com']))
    ok('usercom.init', ('pimmutil##kl1_step', 'step', 'kl1', 1, 'KL1 Instruction Step') in h.user)
    ok('shortest spellings', [h.command(w) for w in ('stat', 'sta', 'comm', 'com', 'v', 'NETSTAR', 'netsta')],
       ['state', None, 'command', None, 'version', 'netstart', None])

    c = console()
    ok('prompt text and comments', c.run('$ % nothing') + c.run(''), [])
    ok('an unknown command', c.run('frob 1'), ['%E-CSP Unknown command frob'])
    ok('an unknown qualifier', c.run('go/frob'), ['%E-CSP Unknown command go/frob'])
    ok('GO before IPL', c.run('go/pimos 200'),
       ['%E-CSP Command Failed', '  Abnormal start : IPL is not done yet !!!'])
    silent = []
    for name in sorted(h.commands):
        try:
            r = console().run(name)
        except Exception as e:       # noqa: BLE001  any raise is the finding
            r = None
            silent.append((name, repr(e)))
        if r and r[0].startswith('%E-CSP Unknown'):
            silent.append((name, r))
    ok('every held command answers', silent, [])
    ok('help is the held text', c.run('help state'),
       [' Usage: $STATe', ' Function:', '        shows the state (run/stop) of the PEs.'])

    # the maintenance path: what a command leaves alone, what it costs
    c = console(4)
    c.run('ipl')
    ports = c.bus.ports
    ports[2].dr, ports[2].mdr1 = (0, 0x1234), (2, 0x5678)
    regs = [list(pe.reg) for pe in c.m.s.pes]
    c.run('2@rf 9 atomo:15')
    regs[2][9] = (2, 0x15)
    ok('one register of one PE is changed', [list(pe.reg) for pe in c.m.s.pes] == regs)
    ok('and shown in the held word form', c.run('2@rf 9'), ['PE02(02) @ rf09 = ( ATOMo) 02 00000015'])
    ok('DR and MDR1 come back from the Refuge Stack', (ports[2].dr, ports[2].mdr1), ((0, 0x1234), (2, 0x5678)))
    a = c.bus.ops
    c.run('0@rf 9 1')
    one, a = c.bus.ops - a, c.bus.ops
    c.run('rf 9 1')
    ok('a write to four PEs costs one PE\'s', c.bus.ops - a, one)
    ok('and reaches the four', [pe.reg[9] for pe in c.m.s.pes], [(0, 1)] * 4)
    pe = c.m.s.pes[0]
    x = pe.new_var()[1]
    c.run('0@0:%x 5' % x)
    y = pe.alloc(1)
    c.run('0@rf 3 refo:%x' % x)
    c.run('0@0:%x refo:%x' % (y, x))
    c.run('0@rf 4 refx:%x' % y)
    ok('memory, + and ++', c.run('0@0:%x' % x) + c.run('0@+rf 3') + c.run('0@++rf 3') + c.run('0@+rf 4') + c.run('0@++rf 4'),
       ['PE00(00) @ 0:%08x = (  INTo) 00 00000005' % x, 'PE00(00) @ +rf03 = (  INTo) 00 00000005',
        'PE00(00) @ ++rf03 = (  INTo) 00 00000005', 'PE00(00) @ +rf04 = (  REFo) 06 %08x' % x,
        'PE00(00) @ ++rf04 = (  INTo) 00 00000005'])
    ok('ranges', [len(c.run(t)) for t in ('1@rf 0,3', '1@rf 4,*8', '0,3@rf 0,1')], [4, 8, 4])
    ok('default PEs', c.run('pe 1,3') + c.run('rf 9') + c.run('pe/reset'),
       ['PE 1,3', 'PE01(01) @ rf09 = (  INTo) 00 00000001', 'PE03(03) @ rf09 = (  INTo) 00 00000001', 'PE 0,1,2,3'])
    ok('a PE that is not there', c.run('4@rf 0')[0], '%E-CSP Command Failed')
    c.run('split 3')
    ok('a split window', c.run('3@rf 9'), ['[window PE03] PE03(03) @ rf09 = (  INTo) 00 00000001'])
    c.run('join 3')

    # the printed line, from the machine
    ok('the printed console line', c.run('go/pimos 200'),
       ['Throw_goal & read Messages were thrown from FEP1 to PE0.', 'PE03(03) @ DC> (  INTo) 00 00000007'])
    ok('registers are not read while the PEs run', c.run('rf 0')[0], '%E-CSP Command Failed')
    panel = c.run('state/display')
    ok('the panel: running white', (panel[1].count('○'), panel[1].count('●')), (4, 0))
    c.run('^C')
    ok('^C stops all: black', c.run('state/display')[1].count('●'), 4)

    # command files
    with tempfile.TemporaryDirectory() as d:
        for name, text in (('outer', 'pe 1\ncommand inner\npe\n'), ('inner', 'pe 0\n'), ('loop', 'command loop\n')):
            with open(os.path.join(d, name + '.com'), 'w') as f:
                f.write(text)
        c = console(directory=d)
        ok('a command file in a command file', c.run('comm outer'), ['PE 1', 'PE 0', 'PE 0'])
        ok('one that is not there', c.run('comm none')[1], '  none.com does not exist.')
        ok('one that calls itself ends', c.run('comm loop')[0], '%E-CSP Command Failed')
        c.run('par echo on')
        ok('echo', c.run('comm inner'), ['$ pe 0', 'PE 0'])


def boot():
    def start(n):
        return C.Console(lambda: C.pimos_machine(n), n, HELD, boot=b)

    b = C.HeldBoot()
    c = start(2)
    c.run('panel start 200')
    out = c.run('boot')
    ok('IMPL and IPL by the held CSP', [x for x in out if x.startswith('IMPL ') or x.startswith('IPL ')],
       ['IMPL /usr/psi/pimos/kl1/pimm.MEkbn: 100864 words loaded, as the file',
        'IPL pimos:pimm_ipl.kbn: 18300 words loaded, as the file'])
    lines = [x for x in out if ' @ DC> ' in x]
    ok('PIMOS boots', lines, CONSOLE)
    plain = c.m.instructions
    del c

    c = C.Console(lambda: C.pimos_machine(2), 2, HELD, boot=stub())
    c.run('ipl')
    c.run('csb opcode on enqueue_goal')
    got = c.run('go/pimos 200')
    ok('a stop at an instruction', ' Break ! (opcode enqueue_goal)' in got[-1], True)
    ok('one PE stops, all stop', c.run('state'), ['PE00(00) @ stop', 'PE01(01) @ stop'])
    at = c.m.instructions
    c.run('csb opcode off')
    got = c.run('step/kl1 10')
    ok('ten steps', (c.m.instructions - at, ' Break ! (step)' in got[-1]), (10, True))
    pe = c.m.s.pes[0]
    w = pe.reg[200]
    c.run('0@rf c8 atomo:5')            # changed and put back
    c.run('0@rf c8 %s:%x' % (C.TAG[w[0]], w[1] & 0xffffffff))
    ok('a register put back', pe.reg[200] == w)
    c.run('set/display rf 0')
    c.run('csb register on 0')
    got = c.run('go')
    ok('a stop at a register\'s change, and the automatic display',
       ([' Break ! (register 0 changed)' in x for x in got if 'Break' in x], [x[:14] for x in got[-2:]]),
       ([True], ['PE00(00) @ rf0', 'PE01(01) @ rf0']))
    c.run('csb register off')
    # the predicate of PIMOS that shows its messages, spied
    c.run('csb opcode on display_console')
    first = [x for x in c.run('go') if ' @ DC> ' in x]
    first += [x for x in c.run('go') if ' @ DC> ' in x]
    k, pc = c.m.at
    name = c.pred(k, pc)
    entry = c.head(c.m.s.pes[k], pc) + 2
    c.run('spy/add %08x' % entry)
    made, append = [0], C.Trace.append

    def count(self, line):          # the machine's own trace, beside the hook
        made[0] += line.startswith('I %d ' % (entry - c.m.s.pes[self.pe].load))
        append(self, line)
    C.Trace.append = count
    c.run('csb main off')
    got = c.run('go')
    spied = [x for x in got if 'SPY ' + name in x]
    ok('the main switch off: no stop', [x for x in got if 'Break' in x], [])
    C.Trace.append = append
    ok('the spied calls are the trace\'s', (len(spied), made[0] > 0), (made[0], True))
    ok('the console\'s lines are the same', first + [x for x in got if ' @ DC> ' in x], CONSOLE)
    ok('and the instructions', c.m.instructions, plain)


# where the help texts and the table differ (OBSERVED)
DIFFER = ['change', 'display', 'mpd', 'music', 'netclear', 'set']
CONSOLE = ['PE00(00) @ DC> PIMOS V 3.600 20-May-93',
           'PE00(00) @ DC> LOCAL  LOGIN SERVICE STARTS ***',
           'PE00(00) @ DC> (  INTo) 00 00000000',
           'PE00(00) @ DC> CANNOT MAKE A TCPIP LOGIN SERVICE!!',
           'PE00(00) @ DC> (  INTo) 00 00000000']
HELD = C.Held()

if __name__ == '__main__':
    quick()
    if '--boot' in sys.argv[1:]:
        boot()
    print('csp console: %s' % ('FAIL (%s)' % ', '.join(BAD) if BAD else 'PASS'))
    sys.exit(1 if BAD else 0)
