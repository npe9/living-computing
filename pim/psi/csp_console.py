#!/usr/bin/env python3
"""The PIM/m CSP as an operator met it: a command line, its console and
status panels, and the maintenance path under them (recreation_plan.md
M5; 2026-12-27).

    python3 psi/csp_console.py [--pes N] [--dir DIR] [--script FILE | --cmd 'LINE;LINE'] [--type LINE]..
    python3 psi/csp_console.py --help-list         the held command table and stop

The real PIM/m CSP and its manual are lost.  What stands in for what:

HELD (read from pimmcsp.ptf and psdpim's SYSTEM.DIR when it runs, never
copied here): the commands, their shortest spellings and argument counts
(csp_command_table table/4), the qualifiers (q_table/3), every help text
(csp_help_command), the texts of the panels, menus and messages used
(HELD_TEXT below, each checked to be in the package), boot.init's values
on the panel, the user commands of usercom.init.  IMPl and IPL are not
imitated: they run the held CSP's own impl/1 and ipl/1 (csp_impl.py,
csp_ipl.py) and compare what reached the PE with the files.
PRINTED: `PE00(00) @ DC> (  INTo) 00 00000007`, the console's lines (the
PIMOS system manual, e-sysman.tex 103-112); TM-671: `PE@command
arguments`, default PEs when none is named, several allowed, output per
PE with a window each if wanted, command files that nest, a status panel
with a white cell for a running PE and a black one for a stopped PE, one
PE's stop stopping all; TM-1213: the maintenance path (class Bus), the
three debugging levels.
OURS: whatever joins these.  The menus are typed (`CSBreak address on
e0001e81`), not clicked; the layout of the panels; the wording of lines
that have no held or printed text; `(OURS)` marks a refusal's reason.

THE MACHINE is ref/pimm (pimm_pe.System) on a linked PIMOS
(M5_CACHE=slim.pkl, m5_boot.py).  The image IPL places is compared, but
the machine that GO starts is that checkpoint: linking PIMOS from the
image takes 15-25 minutes and a 64 GB machine (MULTICORE.md).  So GO is refused before
IPL, as the held CSP refuses it, and the join after it is OURS.  There
is no microcode in ref/pimm: every command on microinstructions (MBreak,
TRAce, mlog, LOad, STEp without /KL1, a WCS address) is refused by name.
GO runs until something breaks or the machine has nothing left to do;
it then counts as running, and `^C` stops it.

THE MAINTENANCE PATH (TM-1213 sec. 4, PRINTED; the counts are OURS).  A
slow bus, the CSP its only master.  The CSP reaches only the CSIFR
group, MIR, DR and MDR1 of a PE; anything else is reached by a
microinstruction: designate the PE, save what will be destroyed (PIM/m:
on the PE's Refuge Stack), set the microinstruction in MIR, set the
value in DR, step once, restore.  A write to many PEs is one broadcast,
so its cost does not grow with them; a read is one PE at a time."""
import os
import re
import sys
import threading

HERE = os.path.dirname(os.path.abspath(__file__))
PIMM = os.path.join(HERE, '..', 'ref', 'pimm')
for d in (HERE, os.path.join(HERE, 'fepread'), os.path.join(HERE, '..', 'asm'), PIMM):
    if d not in sys.path:
        sys.path.insert(0, d)
import kbn       # noqa: E402
import psdpim    # noqa: E402
import ptfread   # noqa: E402

TAG = dict(kbn.TAGS)
MNEMONIC = {}
for _t, _n in TAG.items():
    MNEMONIC.setdefault(_n.lower(), _t)
MNEMONIC.setdefault('hoko', MNEMONIC.get('hooko', 0x0a))    # the help text's spelling

# class -> the texts of it this console prints (compared but for runs of blanks)
HELD_TEXT = {
    'csp_command_processor': ['%E-CSP Unknown command ', '%E-CSP Command Failed',
                              ' *** Break *** (Exit = GO)', '.com does not exist.'],
    'csp_halt_messages': [' Break !', 'DC> ', '(\\6s) \\s \\s', '          @  '],
    'csp_boot_menu': ['CSP Console Panel', ' Power On Auto Boot ', 'CLEAR ', 'INIT ', 'IMPL ', 'Patch ',
                      'IPL ', 'GO ', 'START ADDRESS ', 'Silent Mode '],
    'csp_help_command': [' |List of System Defined Commands |',
                         ' [Command Name(Abbriviation)/Number of Arguments]'],
    'csp_console_break_menu': [' Console Break ', ' Main Switch ', ' Step Break ', ' Address Break ',
                               ' Instruction Break ', ' Opcode Break ', ' Register Break ', ' Memory Break '],
}
SWITCHES = ('step', 'address', 'instruction', 'opcode', 'register', 'memory')
# the registers the help text names (<Common Register Name> and the
# Multi-PSI's): known, so that one is refused as a register
REGISTERS = ('ir lc gr sr sp jr rfbr rvfr mcr gevc mstrl mstrh dptm gccnt mdr mar ifr ibr iar rfar imskr mstkar '
             'istr istrd isetr irstr trcar csrdr nwintr nwcndr nwcsr wbwar wbrar rbwar rbrar ptar ptamr pt '
             'lrpkr lspkr syncr erchr').split()


class Failed(Exception):
    """A command that failed: the text after `%E-CSP Command Failed'."""


# ---- what is held -----------------------------------------------------
def jis16(raw):
    """Text of a file in 16-bit JIS."""
    ws = [raw[i] << 8 | raw[i + 1] for i in range(0, len(raw) - 1, 2)]
    return ''.join(chr(w) if w < 0x80 else b'\x1b$B'.join([b'', bytes((w >> 8, w & 255))]).decode('iso2022_jp', 'replace')
                   for w in ws)


def narrow(s):
    """Full-width ASCII as ASCII."""
    s = s.translate({0x201d: '"', 0x2019: "'", 0x2212: '-'})
    return ''.join(chr(ord(c) - 0xfee0) if 0xff01 <= ord(c) <= 0xff5e else ' ' if c == '\u3000' else c for c in s)


class Held:
    def __init__(self):
        self.classes = ptfread.load('pimmcsp')
        self.strings = {}
        for c in self.classes:
            for _i, text, ws in ptfread.strings(c):
                self.strings.setdefault(self.short(c), []).append(narrow(ptfread.jis_unicode(ws)[0]) if ws else text)
        self.commands = self.command_table()
        self.qualifiers = self.qualifier_table()
        self.help = self.help_table()
        self.boot = self.boot_init()
        self.user = self.usercom()
        missing = [(c, t) for c, ts in HELD_TEXT.items() for t in ts
                   if ' '.join(t.split()) not in [' '.join(x.split()) for x in self.strings.get(c, [])]]
        assert not missing, 'not in pimmcsp: %s' % missing

    @staticmethod
    def short(c):
        return c.name.split('##')[-1]

    def skeleton(self, cls, pred):
        c = [x for x in self.classes if self.short(x) == cls][0]
        return '\n'.join(ptfread.skeleton(c, [p for p in c.preds if p.name == pred][0]))

    def command_table(self):
        """{name: (shortest spelling's length, number of arguments,
        longest)}: each clause of table/4 gives the name, the count
        (integer 2 0 n) and {name, shortest, longest}.  INFERENCE: the
        first number agrees with the capitals of the help texts and the
        second with the name's length, except parameter's."""
        out = {}
        for n, name, least, size in re.findall(
                r'pmi 27  02 00 (\w\w)\n[^\n]*= \{"([^"]+)", (\d+), (\d+)\}', self.skeleton('csp_command_table', 'table')):
            out[name] = (int(least), int(n, 16), int(size))
        return out

    def qualifier_table(self):
        """{spelling: qualifier} (q_table/3)."""
        return dict(re.findall(r'= "([^"]+)"\n[^\n]*pmi-atom get r2, (\S+)', self.skeleton('csp_command_table', 'q_table')))

    def help_table(self):
        out = {}
        for text in self.strings['csp_help_command']:
            m = re.search(r'Usage: \$(?:\[<PE Number>@\])?(\S+)', text)
            if not m:
                continue
            key = m.group(1).split('/')[0].lower()
            if 'HElp ARGUMENT' in text:
                key = 'argument'
            elif key == '<register>':
                key = 'change' if '<Value>' in text else 'display'
            out[key] = text.replace('\\x0a', '\n').replace("\\'", "'")
        return out

    def boot_init(self):
        """boot.init: {key: [arguments]}."""
        t = narrow(jis16(psdpim.member('SYSTEM.DIR/boot.init')))
        t = re.sub(r'%[^\n]*', '', t, count=1)
        return {k: [x or y for x, y in re.findall(r'"([^"]*)"|([a-z_]\w*)', a)]
                for k, a in re.findall(r'([a-z_]+)\(((?:"[^"]*"|[^()"])*)\)', t)}

    def usercom(self):
        """usercom.init's commands: (class, command, qualifier or None,
        arguments, comment)."""
        t = narrow(jis16(psdpim.member('SYSTEM.DIR/usercom.init')))
        out = []
        for line in t.split('\n'):
            m = re.match(r"\s*\{'([^']+)'\s*,\s*(?:\(\s*([\w-]+)\s*/\s*(\w+)\s*\)|([\w-]+))\s*,\s*(\d+)[^}]*\}[^%]*%?\s*(.*)", line)
            if m:
                out.append((m.group(1), m.group(2) or m.group(4), m.group(3), int(m.group(5)), m.group(6).strip()))
        return out

    def command(self, word):
        """The command a word spells, or None: at least the table's
        shortest length and a beginning of the name."""
        w = word.lower()
        got = [n for n, (least, _a, _z) in self.commands.items() if n.startswith(w) and len(w) >= least]
        got += [u[1] for u in self.user if u[1] == w and w not in got]
        return got[0] if len(got) >= 1 else None


# ---- the maintenance path (TM-1213) -----------------------------------
class Port:
    """What the CSP can touch in one PE, and the one microinstruction it
    can step.  DR and MDR1 are the PE's own registers: a program's values
    in them must survive a command (the Refuge Stack)."""

    def __init__(self, pe):
        self.pe = pe
        self.csifr = {'run': False}
        self.mir, self.dr, self.mdr1 = None, (0, 0), (0, 0)
        self.refuge = []

    def step(self):
        """One microinstruction (OURS, symbolic: the real encoding is not
        known): a register or a memory word to MDR1, or DR to it."""
        op, kind, n = self.mir
        store = self.pe.reg if kind == 'rf' else self.pe.mem
        if op == 'read':
            try:
                self.mdr1 = store[n]
            except KeyError:
                raise Failed('(OURS) %x was never written' % n)
        else:
            store[n] = self.dr
        if op == 'read':
            self.dr = (0, n & 0xffffffff)       # the address went through DR: destroyed


class Bus:
    """The CSP's end.  `ops` counts bus transactions."""

    def __init__(self, ports):
        self.ports = ports
        self.ops = 0

    def _procedure(self, group, mir, value):
        self.ops += 1                                   # 1 designate the PE (or all: a broadcast)
        self.ops += 1                                   # 2 save the registers to be destroyed
        for p in group:
            p.refuge.append((p.dr, p.mdr1))
        got = []
        try:
            self.ops += 1                               # 3 the microinstruction into MIR
            for p in group:
                p.mir = mir
            if value is not None:
                self.ops += 1                           # 4 the value into DR
                for p in group:
                    p.dr = value
            self.ops += 1                               # 5 step one microinstruction
            for p in group:
                p.step()
            if value is None:
                self.ops += 1                           # (a read: fetch MDR1)
                got = [p.mdr1 for p in group]
        finally:
            self.ops += 1                               # 6 restore
            for p in group:
                p.dr, p.mdr1 = p.refuge.pop()
        return got

    def read(self, k, kind, n):
        return self._procedure([self.ports[k]], ('read', kind, n), None)[0]

    def write(self, ks, kind, n, value):
        self._procedure([self.ports[k] for k in ks], ('write', kind, n), value)


# ---- the machine ------------------------------------------------------
class Machine:
    """A pimm_pe.System the console can stop between two KL1-B
    instructions.  It runs in a thread of its own; while it is stopped
    the thread waits inside the instruction hook."""

    def __init__(self, system, drive):
        self.s, self.drive = system, drive
        self.lines = []                 # the console's trace lines, (pe, line), in order
        self.spied = []
        self.breaks, self.spies, self.steps = {}, {}, None
        self.last = {}
        self.at = None                  # (pe, pc) while stopped inside a reduction
        self.stop = None                # what ended the last run
        self.instructions = 0
        self._go, self._back = threading.Semaphore(0), threading.Semaphore(0)
        self._thread = None
        for pe in system.pes:
            pe.tr = Trace(self, pe.pe)

    # the hook: every trace event of a PE while something is watched
    def hook(self, pe, text):
        if text[0] == 'I':
            pc = int(text.split()[1])
            why = self.watch(pe, pc)
            if why:
                self.at, self.stop = (pe.pe, pc), why
                self._back.release()
                self._go.acquire()
                self.at = None
        type(pe).event(pe, text)

    def watch(self, pe, pc):
        addr = pe.load + pc
        if addr in self.spies or pc in self.spies:
            self.spied.append((pe.pe, pc, self.call(pe, pc)))
        why = None
        b = self.breaks
        if self.steps is not None and pe.pe in self.steps[0]:
            if self.steps[1] <= 0:
                why = 'step'
            else:
                self.steps[1] -= 1
        if 'step' in b and self.last.get('moved'):
            why = why or 'step'
        self.last['moved'] = True
        if b.get('address') in (addr, pc):
            why = why or 'address %08x' % addr
        if 'opcode' in b and pe.opname(pc) == b['opcode']:
            why = why or 'opcode %s' % b['opcode']
        for kind, store in (('register', pe.reg), ('memory', pe.mem)):
            if kind in b:
                n = b[kind]
                now = store[n] if kind == 'register' else store.get(n)
                key = (kind, n, pe.pe)
                if key in self.last and self.last[key] != now:
                    why = why or '%s %x changed' % (kind, n)
                self.last[key] = now
        return why

    @staticmethod
    def call(pe, pc):
        head = pe.mem.get(pe.load + pc - 2, (0, 0))
        n = head[1] >> 24 if head[0] == 0x24 else 0
        return pe.load + pc, [pe.deref(pe.reg[i]) for i in range(n)]

    def go(self, breaks, spies, steps=None):
        """Run.  -> 'break' or 'idle'; self.stop says why."""
        self.breaks, self.spies = breaks, spies
        # stopped at an instruction, that one is the first of the steps
        self.steps = [steps[0], steps[1] - (self.at is not None)] if steps else None
        self.last = {}
        watched = bool(breaks or spies or steps)
        for pe in self.s.pes:
            pe.__dict__.pop('event', None)
            if watched:
                pe.event = (lambda text, pe=pe: self.hook(pe, text))
        if self._thread is None:
            threading.stack_size(256 << 20)
            self._thread = threading.Thread(target=self.main, daemon=True)
            self._thread.start()
        else:
            self._go.release()
        self._back.acquire()
        return 'break' if self.at else 'idle'

    def main(self):
        while True:
            try:
                self.stop = self.drive()
            except Exception as e:      # noqa: BLE001  a raise is the machine's stop
                self.stop = 'raised %s: %s' % (type(e).__name__, e)
            self._back.release()
            self._go.acquire()


class Trace(list):
    """One PE's trace: the console's lines go to the machine's list."""

    def __init__(self, machine, pe):
        list.__init__(self)
        self.machine, self.pe = machine, pe

    def append(self, line):
        if line[0] == 'I':
            self.machine.instructions += 1
        elif line[0] in 'CS':
            self.machine.lines.append((self.pe, line))


def pimos_machine(n, lines=(), home=None):
    """The linked PIMOS on N PEs, its boot goal made, not yet run."""
    import fep as fepm
    import longrun_ipl as lr
    import m5_boot as m5
    import m6_mgtpn as m6
    import pimm
    import pimm_pe
    blob, loaded, _info = m5.slim(None)
    s = pimm_pe.System(blob, n)
    for pe in s.pes:
        pe.ahead = True
    b = s.pes[m5.BOOT]
    info = b.new_var()
    b.argv[1], b.argv[2] = pimm.marked(loaded), pimm.marked(info)
    b.record(pimm.READY, pimm.predicate(b.im, 'top', 'go_pimos1/2'), b.argv[1:3])
    b.spawn(pimm.predicate(b.im, 'ipl', 'make_boot_info/1'), [info])
    dev = b.fep = fepm.Fep(lr.kernel_file, getb_unit=2, lines=list(lines), list_dir=lr.home_listing)
    m = Machine(s, lambda: m6.drive(s, dev, 1))
    m.dev = dev
    return m


# ---- the console ------------------------------------------------------
def word(w):
    """csp_halt_messages display_console_word's "(\\6s) \\s \\s" (HELD):
    the mnemonic in six places, then 2 and 8 hexadecimal digits.
    INFERENCE from the printed `(  INTo) 00 00000007`: the 2 digits are
    the tag."""
    return '(%6s) %02x %08x' % (TAG.get(w[0], '?'), w[0], w[1] & 0xffffffff)


class Console:
    def __init__(self, make, n, held=None, directory='.', boot=None):
        """make(): the machine IPL leaves, stopped; boot: the held impl and
        ipl, as {'impl': f, 'ipl': f}, f() -> (ok, text)."""
        self.held = held or Held()
        self.make, self.n, self.dir = make, n, directory
        self.boot = boot if boot is not None else HeldBoot()
        self.out = []
        self.m = None
        self.running = self.started = False
        self.done = set()
        self.default = list(range(n))
        self.breaks = {}                # switch -> value, only those on
        self.main_switch = True
        self.spies = {}
        self.auto, self.auto_on = [], False
        self.echo = False
        self.split = set()
        self.depth = 0
        self.closed = False
        self.panel_boot = dict((k, list(v)) for k, v in self.held.boot.items())

    # output
    def say(self, text, pe=None):
        for line in str(text).split('\n'):
            if pe is not None:
                line = 'PE%02d(%02d)%s%s' % (pe, pe, ' @ ', line)
                if pe in self.split:
                    line = '[window PE%02d] %s' % (pe, line)
            self.out.append(line)

    def run(self, line):
        """One line typed at `$'.  -> the lines it shows."""
        self.out = []
        self.execute(line)
        return self.out

    def execute(self, line):
        line = line.strip()
        if line.startswith('$'):
            line = line[1:].strip()
        if not line or line.startswith('%'):
            return
        m = re.match(r'([0-9a-zA-Z, ]+)@(.*)', line)
        try:
            pes = self.default
            if m:
                pes, line = self.pe_list(m.group(1)), m.group(2).strip()
            self.dispatch(pes, line)
        except Failed as e:
            self.say('%E-CSP Command Failed')
            if str(e):
                self.say('  ' + str(e))

    def pe_list(self, text):
        if text.strip().lower() == 'all':
            return list(range(self.n))
        out = []
        for t in re.split(r'[,\s]+', text.strip()):
            if not re.fullmatch(r'\d\d?', t) or int(t) >= self.n:
                raise Failed('(OURS) no PE %s: PEs 0-%d' % (t, self.n - 1))
            out.append(int(t))
        return out

    def dispatch(self, pes, line):
        if line == '^C':
            return self.control_c()
        spec = self.register(line)
        if spec:
            return self.display_or_change(pes, *spec)
        head, _, rest = line.partition(' ')
        name, _, qual = head.partition('/')
        cmd = self.held.command(name)
        if cmd is None:
            return self.say('%E-CSP Unknown command ' + name)
        if qual:
            q = self.held.qualifiers.get(qual.lower())
            if q is None:
                q = {u[2]: u[2] for u in self.held.user if u[1] == cmd}.get(qual.lower())
            if q is None:
                return self.say('%E-CSP Unknown command ' + head)
            qual = q
        if cmd in ('change', 'display'):
            raise Failed('(HELD, help) the command word is not available; type the register')
        f = getattr(self, 'c_' + cmd.replace('?', 'help').replace('-', '_'), None)
        if f is None:
            raise Failed('(OURS) %s is known, not served: %s' % (cmd, self.why_not(cmd)))
        f(pes, qual, rest.strip())

    @staticmethod
    def why_not(cmd):
        if cmd in ('mbreak', 'trace', 'mlog', 'load', 'mpd', 'ltrace'):
            return 'ref/pimm has no microinstructions'
        if cmd in ('power', 'clear', 'initialize', 'memory') or cmd.startswith('net'):
            return 'Multi-PSI only, says its help' if cmd != 'initialize' else 'boot.init: "Don\'t care on Pseudo"'
        return 'no document shows what it did'

    # registers and memory
    def register(self, line):
        m = re.fullmatch(r"(\+{0,2})\s*(?:(rf)\s*([0-9a-f]{1,2})?|([0-9a-f]):([0-9a-f]{1,8})|(%s)\b)"
                         r"(\s*,\s*(\*?)([0-9a-f]*))?(?:\s+(\S+))?" % '|'.join(REGISTERS), line, re.I)
        if m:
            return m.groups()
        if re.fullmatch(r'[0-9a-f]{4}(\s.*)?', line, re.I) and self.held.command(line.split()[0]) is None:
            raise Failed('(OURS) %s is a WCS address: ref/pimm has no microinstructions' % line[:4])

    def display_or_change(self, pes, ind, rf, n, area, addr, named, many, star, end, value):
        if named:
            raise Failed('(OURS) register %s is not modelled by ref/pimm' % named.lower())
        self.stopped()
        kind = 'rf' if rf else 'mem'
        if not rf and int(area, 16):
            raise Failed('(OURS) area %s: ref/pimm keeps the KL1 memory as area 0' % area)
        size = len(self.m.s.pes[0].reg)
        first = int((n or '0') if rf else addr, 16)
        if rf and n is None:
            count = 0x20                                # `rf' alone (OURS: how many)
        elif many is None:
            count = 1
        elif star:
            count = int(end or '10', 16)
        else:
            count = int(end, 16) - first + 1 if end else 0x10
        if count < 1 or count > 0x400 or rf and first + count > size:
            raise Failed('(OURS) no such range')
        if value is not None:
            if ind or many:
                raise Failed('(OURS) one register or word is changed at a time')
            w = self.value(value)
            self.bus.write(pes, kind, first, w)
            return
        for k in pes:
            for i in range(first, first + count):
                w = self.bus.read(k, kind, i)
                if ind == '+':
                    w = self.bus.read(k, 'mem', w[1] & 0xffffffff)
                elif ind == '++':
                    for _ in range(64):
                        t = w
                        if w[0] & ~1 != 0x06:
                            break
                        w = self.bus.read(k, 'mem', w[1] & 0xffffffff)
                        if w == t:                      # a variable: it points at itself
                            break
                self.say('%s%s = %s' % (ind, 'rf%02x' % i if rf else '0:%08x' % i, word(w)), k)

    def value(self, text):
        t, _, v = text.rpartition(':')
        tag = 0
        if t:
            tag = MNEMONIC.get(t.lower())
            if tag is None and re.fullmatch(r'[0-9a-fA-F]{1,2}', t):
                tag = int(t, 16)
            if tag is None:
                raise Failed('(OURS) no tag %s' % t)
        if not re.fullmatch(r'[0-9a-fA-F]{1,8}', v):
            raise Failed('(OURS) not a value: %s' % text)
        return (tag, int(v, 16))

    def stopped(self):
        if self.m is None:
            raise Failed('(OURS) nothing is loaded')
        if self.running:
            raise Failed('(OURS) the PEs are running: ^C')

    def control_c(self):
        if self.running:
            self.running = False
            self.say(' *** Break *** (Exit = GO)')
            self.auto_display()

    # running
    def go(self, steps=None):
        m = self.m
        self.running = True
        for p in self.bus.ports:
            p.csifr['run'] = True
        b = dict(self.breaks) if self.main_switch else {}
        how = m.go(b, dict(self.spies), steps)
        self.flush()
        for k, pc, (addr, args) in m.spied:
            self.say('SPY %s %s' % (self.pred(k, pc), ' '.join(word(w) for w in args)), k)
        m.spied = []
        if how == 'break':
            self.running = False
            for p in self.bus.ports:
                p.csifr['run'] = False
            k, pc = m.at
            pe = m.s.pes[k]
            self.say('%s (%s) at %08x  %s  in %s' % (' Break !', m.stop, pe.load + pc, self.dis(pe, pc),
                                                     self.pred(k, pc)), k)
            self.auto_display()
        elif not m.stop.startswith('nothing left to run'):
            self.running = False
            self.say('(OURS) the machine stopped: %s' % m.stop)

    def flush(self):
        """The console's lines: a text as its lines, any other cell as
        the held word format."""
        import lockstep_cons as cons
        ls, self.m.lines[:] = list(self.m.lines), []
        i = 0
        while i < len(ls):
            j = i + 1
            while j < len(ls) and ls[j][1][0] == 'S' and ls[j][0] == ls[i][0]:
                j += 1
            for t in cons.console([x for _k, x in ls[i:j]]):
                if isinstance(t, tuple):
                    self.say('DC> ' + word((t[1] >> 32, t[1] & 0xffffffff)), ls[i][0])
                else:
                    for part in t.split('\n'):
                        self.say('DC> ' + part, ls[i][0])
            i = j

    def dis(self, pe, pc):
        try:
            return pe.im.dis(pc) if pc < len(pe.im.cells) else '%s %06x' % (pe.opname(pc), pe.cells[pc][1] & 0xffffff)
        except (KeyError, IndexError):
            return pe.opname(pc)

    def pred(self, k, pc):
        """The predicate PC is in: the image's by name (the held symbol
        file); PIMOS's modules by $ATOM:XXXX, the held ATom command's form
        for an atom the CSP's symbol table does not have."""
        pe = self.m.s.pes[k]
        for m in pe.im.mods:
            for name, _ln, a in m['preds']:
                if a == pc:
                    return '%s:%s' % (m['name'], name)
        h = self.head(pe, pc)
        if h is None:
            return '%08x' % (pe.load + pc)
        head = pe.mem[h]
        mod = h - (head[1] & 0xffffff)
        for m in pe.im.mods:
            for name, _ln, a in m['preds']:
                if a == h + 2 - pe.load:
                    return '%s:%s' % (m['name'], name)
        return '%s:%s/%d' % (self.atom_text(pe, pe.mem.get(mod + 2, (0, 0))[1]),
                             self.atom_text(pe, pe.mem.get(h - 2, (0, 0))[1]), head[1] >> 24)

    @staticmethod
    def head(pe, pc):
        """The head (PREDH) of the predicate PC is in, two cells before
        its code, or None."""
        h = pe.load + pc - 2
        for a in range(h, h - 0x4000, -1):
            if pe.mem.get(a, (0, 0))[0] == 0x24:
                return a

    @staticmethod
    def atom_text(pe, v):
        return pe.im.sym.get(v, '$ATOM:%04X' % v)

    def auto_display(self):
        if self.auto_on:
            for reg in self.auto:
                self.display_or_change(self.default, *self.register(reg))

    def attach(self, m):
        self.m = m
        self.bus = Bus([Port(pe) for pe in m.s.pes])

    # the commands
    def c_go(self, pes, qual, rest):
        if qual not in ('', 'wait', 'pimos'):
            raise Failed('(OURS) GO/%s: no hardware error is modelled' % qual)
        if qual == 'pimos':
            if 'ipl' not in self.done:
                raise Failed('Abnormal start : IPL is not done yet !!!')
            addr = rest.lower() or '200'
            if addr not in ('200', '20c'):
                raise Failed('Abnormal start address : %s !' % addr)
            if self.started:
                raise Failed('(OURS) already started: IPL again, or GO')
            self.started = True
            if addr == '200':
                self.say('Throw_goal & read Messages were thrown from FEP1 to PE0.')
        elif rest:
            raise Failed('(OURS) a start address goes with GO/PIMos')
        elif not self.started:
            raise Failed('Abnormal start : IPL is not done yet !!!')
        self.go()

    def c_step(self, pes, qual, rest):
        """usercom.init (HELD): step/kl1, `KL1 Instruction Step'."""
        if qual != 'kl1':
            raise Failed('(OURS) a microinstruction step: ref/pimm has no microinstructions; STEp/KL1 [n]')
        self.stopped()
        if not self.started:
            raise Failed('(OURS) nothing runs before GO/PIMos')
        if rest and not re.fullmatch(r'\d+', rest):
            raise Failed('(OURS) STEp/KL1 [number of instructions]')
        self.go((set(pes), int(rest or 1)))

    def c_h_meter(self, pes, qual, rest):
        """usercom.init (HELD): h-meter, `Heap Memory Meter'."""
        self.stopped()
        for k in pes:
            pe = self.m.s.pes[k]
            self.say('heap %d words, %d collections' % (pe.hp - pe.heap_lo, pe.collections), k)

    def c_impl(self, pes, qual, rest):
        self.loader('impl')

    def c_ipl(self, pes, qual, rest):
        self.loader('ipl')

    def loader(self, what):
        ok, text = self.boot[what]()
        self.say(text)
        if not ok:
            raise Failed('')
        self.done.add(what)
        if what == 'ipl':                       # the loaded machine, stopped
            self.attach(self.make())
            self.started = self.running = False

    def c_boot(self, pes, qual, rest):
        """The help text's order, the steps boot.init has on."""
        b = self.panel_boot
        for key, line in (('impl', 'impl'), ('patch', 'command ' + (b.get('patch', ['', ''])[1:] or [''])[0]),
                          ('ipl', 'ipl')):
            if b.get(key, ['off'])[0] != 'on':
                continue
            if key == 'patch':
                self.say('(OURS) patch: %s is not held; not applied' % line.split()[1])
                continue
            self.say('$ ' + line)
            self.dispatch(pes, line)
        kind, addr = (b.get('start', ['pimos']) + ['200'])[:2]
        if kind == 'pimos':
            self.say('$ go/pimos ' + addr)
            self.dispatch(pes, 'go/pimos ' + addr)

    def c_state(self, pes, qual, rest):
        if qual == 'display':
            return self.say(self.status_panel())
        for k in range(self.n):
            self.say('run' if self.running else 'stop', k)

    def status_panel(self, width=8):
        """TM-671 Fig. 5 and csp_pe_state's window: the held title, a cell
        a PE, white running and black stopped (PRINTED)."""
        title = [t for t in self.held.strings['csp_pe_state'] if 'PIM/m-CSP' in t][0].strip(' \ufffd\u266a')
        mark = '○' if self.running else '●'
        rows = [title]
        for a in range(0, self.n, width):
            rows.append('  '.join('%02d %s' % (k, mark) for k in range(a, min(self.n, a + width))))
        rows.append('FEP %s' % ('○' if self.m else '●'))
        rows.append('  '.join('%s %s' % (k.upper(), 'ON' if k in self.done else 'OFF') for k in ('impl', 'ipl')))
        return '\n'.join(rows)

    def c_panel(self, pes, qual, rest):
        """PANel; `PANel impl off' and `PANel start 200' change it."""
        b = self.panel_boot
        if rest:
            key, _, v = rest.partition(' ')
            if key == 'start':
                b['start'] = ['pimos', v]
            elif key in ('impl', 'patch', 'ipl', 'silent') and v in ('on', 'off'):
                b[key][0] = v
            else:
                raise Failed('(OURS) PANel [impl|patch|ipl|silent on|off] or [start ADDRESS]')
        self.say('+---- CSP Console Panel ----')
        for key, label in (('power_on_boot', ' Power On Auto Boot '), ('clear', 'CLEAR '), ('init', 'INIT '),
                           ('impl', 'IMPL '), ('patch', 'Patch '), ('ipl', 'IPL ')):
            v = b.get(key, ['off'])
            self.say('| %-20s %-4s %s' % (label.strip(), v[0].upper(), ' '.join(v[1:])))
        kind, addr = (b.get('start', ['pimos']) + [''])[:2]
        self.say('| %-20s %s' % ('GO', kind.upper()))
        self.say('| %-20s %s' % ('START ADDRESS', addr))
        self.say('| %-20s %s' % ('Silent Mode', b.get('silent', ['off'])[0].upper()))

    def c_csbreak(self, pes, qual, rest):
        """The Console Break menu, typed: `CSBreak SWITCH on [VALUE]'."""
        a = rest.lower().split()
        if a:
            name, on, v = (a + ['', '', ''])[:3]
            if on not in ('on', 'off') or name not in SWITCHES + ('main',):
                raise Failed('(OURS) CSBreak main|%s on|off [value]' % '|'.join(SWITCHES))
            if name == 'instruction':
                raise Failed('(OURS) what Instruction Break compared is not known; opcode, address')
            if name == 'main':
                self.main_switch = on == 'on'
            elif on == 'off':
                self.breaks.pop(name, None)
            elif name == 'step':
                self.breaks['step'] = True
            elif name == 'opcode':
                if not v or self.m and v not in self.opcodes():
                    raise Failed('(OURS) no KL1-B instruction %s' % v)
                self.breaks['opcode'] = v
            else:
                if not re.fullmatch('[0-9a-f]{1,8}', v):
                    raise Failed('(OURS) a hexadecimal %s' % ('register number' if name == 'register' else 'address'))
                self.breaks[name] = int(v, 16)
        self.say(' Console Break ')
        self.say(' Main Switch        %s' % ('on' if self.main_switch else 'off'))
        for s in SWITCHES:
            v = self.breaks.get(s)
            self.say(' %-18s %s' % (s.capitalize() + ' Break', 'off' if v is None else 'on' if v is True else
                                    'on %s' % (v if isinstance(v, str) else '%x' % v)))

    def opcodes(self):
        im = self.m.s.pes[0].im
        return {k[0] for k in im.key.values()} | set(self.m.s.pes[0].names.values())

    def c_spy(self, pes, qual, rest):
        """`SPY/ADd MODULE:NAME/ARITY' or an address, `SPY/ERAse ..', `SPY'."""
        if qual in ('add', 'erase'):
            if self.m is None:
                raise Failed('(OURS) nothing is loaded: IPL')
            pe = self.m.s.pes[0]
            if re.fullmatch('[0-9a-fA-F]{8}', rest):
                addr = int(rest, 16)
            else:
                hits = [a for m in pe.im.mods for name, _l, a in m['preds'] if '%s:%s' % (m['name'], name) == rest]
                if not hits:
                    raise Failed('(OURS) no predicate %s in the symbol file; an address is taken too' % rest)
                addr = pe.load + hits[0]
            if qual == 'add':
                self.spies[addr] = rest
            elif self.spies.pop(addr, None) is None:
                raise Failed('(OURS) %s is not spied' % rest)
        elif qual or rest:
            raise Failed('(OURS) SPY, SPY/ADd or SPY/ERAse')
        for a, t in sorted(self.spies.items()):
            self.say(' trace  %08x %s' % (a, t))

    def c_inspector(self, pes, qual, rest):
        """The goals of the PEs (OURS; the held menu's `inspect')."""
        self.stopped()
        import pimm
        for k in pes:
            pe, g, n = self.m.s.pes[k], self.m.s.pes[k].rq, 0
            self.say('%d goals waiting' % pe.nsusp, k)
            while g and n < 20:
                self.say(' ready %s' % self.pred(k, pe.mem[g + pimm.G_CODE][1] - pe.load), k)
                g, n = pe.mem[g + pimm.G_LINK][1], n + 1

    def c_atom(self, pes, qual, rest):
        sym = self.symbols()
        if qual == 'all':
            for v, t in sorted(sym.items()):
                self.say('%06x %s' % (v, t))
        elif re.fullmatch('[0-9a-fA-F]{1,8}', rest):
            v = int(rest, 16)
            self.say(sym.get(v, '$ATOM:%04X' % v))
        else:
            name = rest.strip("'")
            got = [v for v, t in sym.items() if t.strip("'") == name]
            if not rest or not got:
                raise Failed('')
            self.say('%x' % got[0])

    def symbols(self):
        if 'ipl' not in self.done and self.m is None:
            raise Failed('(OURS) the symbol table comes with IPL')
        import kbndis
        return kbndis.atoms()

    def c_pe(self, pes, qual, rest):
        if qual == 'reset':
            self.default = list(range(self.n))
        elif rest:
            self.default = self.pe_list(rest)
        self.say('PE ' + ','.join('%d' % k for k in self.default))

    def c_split(self, pes, qual, rest):
        self.split |= set(self.pe_list(rest))

    def c_join(self, pes, qual, rest):
        self.split -= set(self.pe_list(rest))

    def c_set(self, pes, qual, rest):
        self.auto_command(qual)
        for r in self.registers(rest):
            if r not in self.auto:
                self.auto.append(r)
        self.auto_on = True

    def c_reset(self, pes, qual, rest):
        self.auto_command(qual)
        if rest.lower() == 'all':
            self.auto = []
        elif rest:
            gone = self.registers(rest)
            self.auto = [r for r in self.auto if r not in gone]
        else:
            self.auto_on = False

    def c_show(self, pes, qual, rest):
        self.auto_command(qual)
        for r in self.auto:
            self.say(' ' + r)

    @staticmethod
    def auto_command(qual):
        if qual != 'display':
            raise Failed('(HELD, help) /Display')

    def registers(self, text):
        out = [t.strip().lower() for t in text.split(',') if t.strip()]
        for t in out:
            spec = self.register(t)
            if not spec or spec[5] or spec[8]:
                raise Failed('(OURS) not a register: %s' % t)
        return out

    def c_parameter(self, pes, qual, rest):
        a = rest.lower().split()
        if a[:1] != ['echo'] or len(a) > 1 and a[1] not in ('on', 'off'):
            raise Failed('(HELD, help) the key is echo')
        if len(a) > 1:
            self.echo = a[1] == 'on'
        self.say('echo %s' % ('on' if self.echo else 'off'))

    def c_command(self, pes, qual, rest):
        name = os.path.basename(rest)
        path = os.path.join(self.dir, name + '.com')
        if not name or not os.path.isfile(path):
            raise Failed(name + '.com does not exist.')
        if self.depth >= 16:
            raise Failed('(OURS) command files nested deeper than 16')
        self.depth += 1
        try:
            with open(path) as f:
                for line in f.read().splitlines():
                    if self.echo and line.strip():
                        self.say('$ ' + line.strip())
                    self.execute(line)
        finally:
            self.depth -= 1

    def c_help(self, pes, qual, rest):
        if not rest:
            self.say(' +--------------------------------+')
            self.say(' |List of System Defined Commands |')
            self.say(' +--------------------------------+')
            self.say(' [Command Name(Abbriviation)/Number of Arguments]')
            for name, (least, n, _z) in sorted(self.held.commands.items()):
                self.say('  %s(%s)/%d' % (name, name[:least], n))
            for cls, name, q, n, text in self.held.user:
                self.say('  %s%s : %d : %s  %s' % (name, '/' + q if q else '', n, cls, text))
            return
        key = 'argument' if rest.lower() == 'argument' else self.held.command(rest)
        if key not in self.held.help:
            raise Failed(' Sorry !. Any help message is not found for the command (%s).' % rest)
        self.say(self.held.help[key].strip('\n'))

    def c_version(self, pes, qual, rest):
        """csp_version's own two values, in its title's order."""
        t = self.held.strings['csp_version']
        self.say('PIM/m CSP V2  Version %s  (%s)' % (t[1], t[0]))

    def c_exit(self, pes, qual, rest):
        self.closed = True


class HeldBoot(dict):
    """IMPl and IPL by the held CSP on kl0.py (csp_impl.py, csp_ipl.py),
    judged by their oracles."""

    def __missing__(self, what):
        return getattr(self, what)

    @staticmethod
    def impl():
        import csp_impl
        r = csp_impl.run()
        o = csp_impl.oracle(r['psi']) if r['outcome'] == 'success' else {'equal': False}
        return bool(o['equal']), 'IMPL %s: %s' % (csp_impl.IMPL_FILE1, '%d words loaded, as the file' % o['expected']
                                                 if o['equal'] else r['outcome'])

    @staticmethod
    def ipl():
        import csp_ipl
        r = csp_ipl.run()
        if r['outcome'] != 'success':
            return False, 'IPL: %s' % r['outcome']
        o = csp_ipl.oracle(r['psi'], since=r['impl_writes'])
        ok = o['image_equal'] and o['params_as_header']
        return ok, 'IPL %s: %d words loaded, %s' % (csp_ipl.IPL_FILE, o['image'], 'as the file' if ok else 'NOT as the file')


def main(argv):
    n, script, typed, directory = 1, None, [], '.'
    a = list(argv)
    while a:
        x = a.pop(0)
        if x == '--help-list':
            c = Console(None, 1)
            print('\n'.join(c.run('help')))
            return 0
        elif x == '--pes':
            n = int(a.pop(0))
        elif x == '--dir':
            directory = a.pop(0)
        elif x == '--script':
            script = open(a.pop(0)).read().splitlines()
        elif x == '--cmd':
            script = a.pop(0).split(';')
        elif x == '--type':
            typed.append(a.pop(0))
        else:
            raise SystemExit(__doc__)
    c = Console(lambda: pimos_machine(n, typed), n, directory=directory)
    lines = iter(script) if script is not None else None
    while not c.closed:
        try:
            line = next(lines) if lines else input('$ ')
        except (StopIteration, EOFError):
            break
        if lines:
            print('$ ' + line)
        for t in c.run(line):
            print(t)
        sys.stdout.flush()
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
