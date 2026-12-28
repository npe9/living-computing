#!/usr/bin/env python3
"""S5 of the multicore sidequest (OURS, docs/multicore_plan.md 5, 6):
"PIM/m on multi-core", the demo.  The held PIMOS booted to `Shell>>` on
N PE threads of the native emulator, goals typed at its prompt, their
answers printed; one command, the System kept in the server.

    pypy3 ref/native/demo.py LINK.pkl [--n N] [--goals cn,hist,files,nq13,nq12,nq14,mgtp,far,sched]
          [--det] [--quota Q] [--heap CELLS] [--json OUT] [--window OUT]
          [--inject answer]
    pypy3 ref/native/demo.py LINK.pkl --shell [--n N] [--file my.kl1 ...] [--home DIR]
          [--sim-clock] [--user NAME] [--password P]
          [--disk IMG[,unit=U][,blocks=N][,ro]] [--tape IMG[,unit=U][,block=N][,ro]]
        boot PIMOS on N PE threads and hand its shell to you: each line
        you type goes to PIMOS, its reply is printed; nothing is typed
        for you and nothing is judged (--file: served as HOME>my.kl1;
        --home: where the files you write live on the host, kept; by
        default a new ~/pim-checkpoints/home/session-* directory, removed
        if nothing was written; ref/pimm/fep_fs.py);
        PIMOS's system console shows as `PEnn console>` lines, and
        `shutdown`, `yes` ends the session with status 0;
        [--fep NAME[,unit=U][,home=DIR]] [--node NAME[,home=DIR]]
        --fep: another front-end processor on the SCSI (units 5, 4, 3),
        PIMOS's FEP number 1 and up; --node: one reached over the network
        through FEP 0 (ref/pimm/fep_multi.py).  `%fep NAME TEXT` types TEXT
        at its window;
        --disk, --tape: a SCSI disk (unit 2) and a tape (unit 4) over
        image files on the host, made if absent, for PIMOS's scsi_request
        (ref/pimm/scsi_targets.py; each may be given more than once);
        --user logs in as another user of pimos.logins (default pimos)
        --net: PIMOS on the network, 127.0.0.1 only: its TELNET on port
        5023, its tcpip login service on 2010 of the node icpsi108
        (python3 ref/pimm/fep_remote.py DIR logs in; ref/pimm/fep_net.py,
        docs/network.md); --net-port P=H puts PIMOS's port P on the host's
        port H (0: any free one; it is printed); --net-dir DIR: the
        directory where the nodes find each other's ports (psi/tcpnet.py)
        (the machine's clock is the wall clock, so PIMOS shows today's
        date and time: src/clock.rs; --sim-clock keeps the
        instruction-counted clock, the same on every run)
    pypy3 ref/native/demo.py LINK.pkl --table [--n 1,2,4,8,12,16] [--reps 3]
          [--table-goals nq13,nq14] [--mgtp-runs 5] [--json OUT]
        the S5 table: one fresh demo process per (rep, N), one at a
        time, then MGTP/N on 6 threads --mgtp-runs times; medians printed

(M5_CACHE=FILE keeps m5_boot's slim machine between runs, as for M5.)
Defaults: --n 16, every goal; a goal that needs more PEs than N (mgtp:
6) is skipped and said so.  docs/multicore_demo.md has the commands and
the table.

What is typed, in order (each step one GO: the server drives the System
to quiescence with the FEP idle, src/serve.rs drive):
  boot    the held PIMOS (m5_boot's machine) to `Shell>> `
  cn      `cn` (shell/utils/cn.kl1, held): "Number of node = N"
  hist    (native_full_support row 5) `set hl=20`, `cn`, `!!`, an empty
          line (the Return that accepts the recalled line); then
          listener, `A = 7.`, `!!.`, an empty line, `exit.`
  files   (row 6, ref/pimm/fep_fs.py) mkdir("dtest"), cd dtest, cat =>
          file("t.txt") with one line, cat <= file("t.txt") => file
          ("u.txt"), ls("*.txt"), cat <= file("u.txt"), cd "..",
          ls("dt*"); at the Listener cd, delete, deleted., listing,
          undelete, listing, delete("*.*"), expunge., deleted., exit.,
          rmdir("dtest"), ls("dt*"); then compile, !ls, !exit.  The
          files go to a `home` in the run's temp dir
  nq13    compile (!package work, klicshim, nq13_s0, !exit), listener,
          default_package(work)., statistics., then `main:main.`, then
          `exit.` (the Listener's own command, back to `Shell>> `)
  nq12/14 compile (!package work, nqueen_s0, util and mgtpv0 if mgtp is
          asked), listener, default_package(work)., statistics.,
          print_depth(20)., print_length(100).; `main:main(12).`,
          `main:main(14).`
  mgtp    INSTALL.j's goal (m6_mgtpn.goal_for, workers 1..5): unsat
  far     (S5's check, N >= 2) `exit.` if at the Listener, compile
          (!package work, far, !exit), listener, default_package(work).,
          statistics., then `far:count(100000, X)@node(1).` and
          `far:work(min(N,4), 100000, R).` (ref/native/far.kl1, OURS)
  sched   (docs/native_full_support.md rows 21, 20, 9; src/sched.rs)
          `exit.` if at the Listener, compile (!package work, sched,
          !exit), listener, default_package(work)., statistics., then
          r21 `sched:bound(R).`, r20 `sched:stop(R).`, r20far
          `sched:far(5000000, R).` (N >= 2), r9
          `sched:pr(X)@priority($,-1).`, r9low `sched:low(X).`
          (ref/native/sched.kl1, OURS)
The ports are s0_nq.py's (held KLIC 2.002 text, two OURS edits each,
the klicshim), the MGTP/N files m6_mgtpn.py's (held, whole).  nq13.kl1
and nqueen.kl1 are both `:- module main.`, so they are compiled one
after the other into package work, the Listener left between them.

The System: built as m6_mgtpn.start builds it (pimm_pe.System on the
slim machine, ipl's two goals on PE 0, the FEP stand-in on PE 0), put
into `pimnative serve` ONCE (pe_native.put), then driven with the
server's GO (src/serve.rs): no copy of memory before the drive and none
back after, only a summary (reductions, instructions, goals waiting,
collections per PE; anomalies; quiescences and WEC checks; the stale-
hook count).  So a goal's wall time is its drive plus a pipe round
trip.  The Python System is NOT updated after the put, so nothing here
reads it again; the FEP (and so the window text) is Python's, served
over the pipe.  PE_NATIVE_THREADS=1 (one OS thread a PE) unless --det
(the deterministic round-robin, quota --quota).

Judged at each step (FAIL lines, exit 1):
  boot   the window ends `Shell>> `
  cn     `Number of node = N`
  each compile: `"work:: main" Loaded` (and mgtpv0's) and the prompt
  nq*    the output between the goal and the Listener's statistics is
         the oracle's text byte for byte (cmpdir/nqueen12/13/14.out,
         held), the stop `nothing left to run`, no goal left waiting by
         the goal, no anomaly, every PE reducing (N > 1), the PEs'
         reductions at least s0_nq.DERIVED's count
  mgtp   Result = unsat, the stop, no anomaly
  far    the answer text, no goal left waiting, PE 1 reduced 100000;
         then the same in a child demo with no_consume (S5's guard)
  hist   `cn` answered twice and `Shell>> cn` (the recalled line shown);
         the Listener's `A = 7 . A = 7`
  files  the ls lines of t.txt.1 and u.txt.1, `line one` read back,
         ls("dt*") listing the directory and its two files, u.txt.1 on
         the host holding `line one`; `deleted: t.txt.1`, the two
         listings, `deleted: Abnormal!!` after expunge, `no match dt*`
         and no directory on the host after rmdir; the compiler's !ls
         after `COMPILE> PSI::>sys>user>pmpsi` listing klicshim.kl1.1
  sched  r21: resource_low and aborted, not x(100000); r20: stopped
         before terminated; r20far: stopped, statistics(0, L) with
         L < 5000000, aborted, no terminated, PE 1 reduced; r9: X = ok;
         r9low: X = lower (each with the stop and no anomaly)
and on threads the server checks WEC at every quiescence (src/threads.rs).

--inject answer: the ports' count/3 started at 1 (s0_nq's `answer`
injection): each nq answer one high per goal.  OBSERVED 2026-12-10
(--n 4 --goals cn,nq13,nq12): 2 FAIL lines, `nq13 answer '73844\\n'`
and `nq12 answer '14310\\n'`; cn, the compiles and every other check
pass.

Injected into a private copy of the crate (PIMNATIVE_BIN), OBSERVED
2026-12-23 (--n 4 --goals cn,far, threads and --det alike): src/pe.rs
S5's `else if` (the foster parent asks again) removed: 4 FAIL lines,
`far1 answer`, `far1 goals left waiting 24`, `farN answer`, `farN PE 1
reductions 0 below 100000`; S5 kept but only for the first supply
(`&& given < 2 * RSC_SUPPLY`): the same 4.  nq13, nq12, nq14 and mgtp
passed before S5 too (the 2026-12-18 run in MULTICORE.md): no goal of
theirs runs past a supply unit in one go.

Injected into private copies of ref/pimm/fep.py and fep_fs.py, OBSERVED
2026-12-23 (--n 4 --goals cn,hist,files): the table in
ref/pimm/test_fep_fs.py's header (D1-D10; demo.py catches D1-D7 and
D10, the unit test all ten).

Injections for sched, OBSERVED 2026-12-23 (--n 4 --goals sched, threads;
PE_NATIVE_INJECT): no_consume: 1 FAIL line, `r21 answer` (R =
[x(100000),...,terminated,aborted]); no_bell: none (PE 1's reductions in
r20far 2048 against 16 with the bell: the stop lands at the chain's
resource share instead; --det has no bell and gives 2048 too);
no_consume,no_bell: 2 (`r21 answer`, `r20far answer`: stopped is
reported but the chain on PE 1 runs its 5,000,002 reductions to
terminated); no_prio: 5 (`r20 answer` R = [resource_added,started,
terminated], `r9 stop` Unimplemented enqueue_goal_with_priority (6, ...),
`r9 answer`, `r9low stop` Unimplemented current_priority, `r9low
answer`).  Since the slit check (src/sched.rs) a chain is ended at its
share of the resource, so far's goals no longer overshoot a supply unit:
with S5 removed (the private copy above) far passes, threads and --det;
with S5 removed and PE_NATIVE_INJECT=no_consume the 4 FAIL lines above
come back, and with S5 kept and no_consume far passes.  So when far runs
(and DEMO_FAR_CHILD is unset) the demo runs the far goals once more in a
child demo with PE_NATIVE_INJECT=no_consume added (step far_no_consume;
its FAIL lines come back prefixed `far(no_consume)`): S5's guard.

Temp files: one run-scoped directory (PE_NATIVE_TMP, under the one given
or the system's), removed at the end, a SIGTERM too.
"""
import collections
import json
import os
import re
import select
import shutil
import signal
import subprocess
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PIMM = os.path.join(HERE, '..', 'pimm')
sys.path.insert(0, HERE)
sys.path.insert(0, PIMM)

T0 = time.time()
HEAP_INSURANCE = 65536  # cells (Demo.__init__)
MGTP_PES = 6            # INSTALL.j's run: the master on PE 0, workers 1..5


def say(text):
    print('%6.1fs %s' % (time.time() - T0, text), flush=True)


def opt(argv, flag, default, conv=str):
    v = [argv[i + 1] for i, a in enumerate(argv) if a == flag]
    return conv(v[-1]) if v else default


def fep_specs(argv):
    """--fep NAME[,unit=U][,home=DIR] and --node NAME[,home=DIR]
    (ref/pimm/fep_multi.py): [(name, unit)], [name], {name: home}"""
    import fep_multi as fm
    slaves, nodes, homes = [], [], {}
    for flag in ('--fep', '--node'):
        for spec in [argv[i + 1] for i, a in enumerate(argv[:-1]) if a == flag]:
            name, *rest = spec.split(',')
            kw = dict(x.partition('=')[::2] for x in rest)
            free = [u for u in fm.SLAVE_UNITS if u not in [u for _n, u in slaves]]
            if not name.isalnum() or name in homes or name == 'PSI':
                raise SystemExit('%s: %r is no new node name (letters and digits)' % (flag, name))
            if set(kw) - ({'home', 'unit'} if flag == '--fep' else {'home'}):
                raise SystemExit('%s: %r' % (flag, spec))
            if flag == '--fep':
                unit = int(kw['unit']) if 'unit' in kw else free[0] if free else None
                if unit not in free:
                    raise SystemExit('--fep: units %s, one FEP each' % (fm.SLAVE_UNITS,))
                slaves.append((name, unit))
            else:
                nodes.append(name)
            homes[name] = kw.get('home')
    return slaves, nodes, homes


def scsi_units(argv):
    """the disks and tapes of --disk and --tape, by unit"""
    import scsi_targets as st
    units = {}
    for flag, kind in (('--disk', st.Disk), ('--tape', st.Tape)):
        for spec in [argv[i + 1] for i, a in enumerate(argv[:-1]) if a == flag]:
            try:
                got = st.parse(kind, spec)
            except (OSError, ValueError) as e:
                raise SystemExit('%s: %s' % (flag, e))
            if set(got) & set(units):
                raise SystemExit('%s: unit %d is given twice' % (flag, *got))
            units.update(got)
    return units


def net_ports(argv):
    """--net's {PIMOS's port: the host's}, None without it"""
    ports = {}
    for spec in [argv[i + 1] for i, a in enumerate(argv[:-1]) if a == '--net-port']:
        try:
            p, h = (int(x) for x in spec.split('='))
        except ValueError:
            raise SystemExit('--net-port %s: PIMOS\'s port = the host\'s, two numbers' % spec)
        ports[p] = h
    where = opt(argv, '--net-dir', None)
    return dict(ports, dir=where) if '--net' in argv or ports or where else None


class NetLines:
    """--shell with --net (OURS): the person's next line, PIMOS served
    meanwhile for those who come by the network.  While PIMOS is quiet the
    main thread sleeps on the FEP's sockets and on stdin; while it runs (a GO,
    or a job in the background, pe_native.py's pump), a thread of its own
    watches the sockets and has PE 0 ask the FEP, by the attention key's file
    (src/threads.rs attention_check: a poll, nothing more)"""

    def __init__(self, d, turn):
        self.d, self.turn, self.lines = d, turn, collections.deque()
        self.r, self.w = os.pipe()
        self.busy, self.over = False, False
        for f in (self.read, self.poke):
            threading.Thread(target=f, daemon=True).start()

    def read(self):
        for x in iter(sys.stdin.readline, ''):
            self.lines.append(x.rstrip('\n'))
            os.write(self.w, b'.')
        self.lines.append(None)
        os.write(self.w, b'.')

    def running(self):
        p = self.d.srv.pump
        return self.busy or (p is not None and p.is_alive())

    def poke(self):
        while not self.over and self.d.srv.attn:
            if not self.running():
                time.sleep(0.02)
            elif self.d.dev.wait(0.1)[0]:
                try:
                    open(self.d.srv.attn, 'w').close()
                except OSError:         # the server has ended
                    return
                time.sleep(0.03)

    def next(self):
        while not self.lines:
            if self.running():
                got, mine = False, select.select([self.r], [], [], 0.1)[0]
            else:
                got, mine = self.d.dev.wait(1, self.r)
            if mine:
                os.read(self.r, 4096)
            if got:
                self.turn()
        x = self.lines.popleft()
        if x is None:
            raise EOFError
        return x


class Demo:
    def __init__(self, blob, loaded, n, quota, heap, home=None, heap_insurance=None, targets=None, feps=None,
                 ports=None):
        import longrun_ipl as lr
        import fep_fs
        import pe_native
        import pimm
        import pimm_pe
        import fep as fepm
        import m5_boot as m5
        self.pe_native, self.n, self.quota = pe_native, n, quota
        pimm.Machine.heap_limit = heap
        # how far before the limit a collection is asked for (OURS; VPIM's
        # is 4,096 cells): it is made at a goal switch, and one goal can
        # take more than that, a marked vector copied (shell_check's prof
        # at a 4M limit: `past the heap limit`, OBSERVED 2026-12-27).  Not
        # more here: PIMOS's tracer names variables otherwise after a
        # collection (shell_check's sf at a quarter of the limit, OBSERVED)
        pimm.Machine.heap_insurance = heap_insurance or HEAP_INSURANCE
        s = pimm_pe.System(blob, n)                 # m6_mgtpn.start's System
        for pe in s.pes:
            pe.ahead = True
            pe.tr = lr.GoTrace()
        b = s.pes[m5.BOOT]
        im = b.im
        boot_info = b.new_var()
        b.argv[1], b.argv[2] = pimm.marked(loaded), pimm.marked(boot_info)
        b.record(pimm.READY, pimm.predicate(im, 'top', 'go_pimos1/2'), b.argv[1:3])
        b.spawn(pimm.predicate(im, 'ipl', 'make_boot_info/1'), [boot_info])
        # the user's files (OURS, ref/pimm/fep_fs.py): under `home` on the
        # host, the served home files read-only beside them
        self.fs = home and fep_fs.FepFs(home, lr.HOME, lr.home_file, lambda: sorted(lr.HOME_FILES))
        # other FEPs (--fep, --node; ref/pimm/fep_multi.py), {name: Node}:
        # without them the FEP is as before, alone and without a name
        self.feps = {}
        kind, kw, open_file = fepm.Fep, {}, lr.kernel_file
        slaves, nodes, homes = feps or ((), (), {})
        if slaves or nodes:
            import fep_multi as fm

            def other(cls, name):
                fs = fep_fs.FepFs(homes[name] or os.path.join(home + '-fep', name), lr.HOME, node=name)
                k = cls(lambda path: None, getb_unit=2, fs=fs, name=name, nodes=reach, script_login=False)
                self.feps[name] = k
                return k
            reach = {x: (lambda x=x: other(fm.RemoteFep, x)) for x in nodes}
            targets = dict(targets or {})
            for name, unit in slaves:
                if unit in targets:
                    raise SystemExit('--fep: unit %d is taken' % unit)
                targets[unit] = fm.Unit(other(fm.Node, name), unit)
            kind, kw = fm.Node, dict(name='PSI', nodes=reach)
        if ports is not None:
            # --net (ref/pimm/fep_net.py): the FEP's sockets are the host's,
            # and pimos.conf asks for PIMOS's TELNET too
            import fep_net
            kind, open_file = type('Fep', (fep_net.NetFep, kind), {}), fep_net.files(open_file)
        self.dev = b.fep = kind(open_file, getb_unit=2, lines=[], list_dir=lr.home_listing,
                                fs=self.fs, targets=targets, **kw)
        if slaves:
            # the FEPs of one bus: any of them may have an answer ready
            idle0, units = self.dev.idle, [self.feps[n] for n, _u in slaves]
            self.dev.idle = lambda: idle0() or any(k.idle() for k in units)
        if ports is not None:
            import fep_remote
            ports = dict(ports)
            self.net_dir = ports.pop('dir', None) or os.path.join(os.environ['PE_NATIVE_TMP'], 'net')
            self.dev.net = fep_net.HostNet(ports)
            self.dev.logins = fep_remote.Logins(self.dev, self.net_dir)
        self.s = s
        t = time.time()
        self.srv, self.sid = pe_native.put(s)       # the one put
        self.put_s = time.time() - t
        self.srv.ask('STAT %s %s' % (self.sid, self.srv.dir))
        self.last = self.summary()

    def summary(self):
        with open(os.path.join(self.srv.dir, 'go.json')) as f:
            r = json.load(f)
        os.unlink(os.path.join(self.srv.dir, 'go.json'))
        r['sent'] = {k: v for k, v in r['sent']}
        return r

    def go(self, lines):
        """lines typed; the System driven (GO); (window text, summary)"""
        import pimm_pe
        for x in lines:
            self.dev.script.append(('getl', x))
        log0 = len(self.dev.log)
        msg0 = len(self.dev.messages)
        l0 = os.getloadavg()[0]
        t = time.time()
        self.srv.ask('GO %s %s %d %d' % (self.sid, self.srv.dir, self.quota, 10 ** 12),
                     fep=self.dev, tape=self.s.pes[0].scsi_tape)
        wall = time.time() - t
        r = self.summary()
        r['wall'] = wall
        if os.environ.get('FEP_TRACE'):
            # FEP_TRACE=1: the FEP's requests and replies of this step on stderr
            for m in self.dev.messages[msg0:]:
                sys.stderr.write('    fep %s %r\n' % (m[0], m[1:]))
        r['load_before'], r['load_after'] = l0, os.getloadavg()[0]
        prev = self.last
        self.last = dict(r)
        for k in ('reductions', 'instructions', 'nsusp', 'collections'):
            r['d_' + k] = [a - b for a, b in zip(r[k], prev[k])]
        for k in ('quiescences', 'wec_checks', 'stale', 'anomalies'):
            r['d_' + k] = r[k] - prev[k]
        r['d_sent'] = {pimm_pe.KIND_NAMES.get(int(k), k): v - prev['sent'].get(k, 0)
                       for k, v in r['sent'].items() if v != prev['sent'].get(k, 0)}
        return ''.join(x for _d, x in self.dev.log[log0:]), r


FAR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'far.kl1')
SCHED = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'sched.kl1')
# r20far's count on node 1: about 2 resource units a reduction, so the
# whole run would charge 2 x 5M; stopped at started, it must charge less
# than half that
SCHED_FAR_K = 5000000
# the far goals' count: three supply units short at the park (the throw's
# 4096 and about 2 a reduction), so the foster parent asks three times
FAR_K = 100000


def far_check(name, want, bad):
    """the far goals: the Listener prints `want` (spaces as typed in
    it), no goal left waiting, the far PE reduced"""
    def c(text, r):
        got = re.sub(r'\s+', ' ', text)
        if want not in got:
            bad.append('%s answer: %r not in %r' % (name, want, got[-200:]))
        if sum(r['d_nsusp']) != 0:
            bad.append('%s goals left waiting %d' % (name, sum(r['d_nsusp'])))
        if r['d_reductions'][1] < FAR_K:
            bad.append('%s PE 1 reductions %d below %d' % (name, r['d_reductions'][1], FAR_K))
        return dict(answer=want if want in got else None)
    return c


def sched_check(name, bad):
    """the sched goals (src/sched.rs): r21 reports resource_low and is
    aborted before cnt/2 ends; r20 is stopped before it terminates; r9 and
    r9low answer as sched.kl1 says"""
    def c(text, r):
        got = re.sub(r'\s+', '', text)
        ok = True
        if name == 'r21':
            ok = 'resource_low' in got and 'aborted' in got and 'x(100000)' not in got
        elif name == 'r20':
            ok = 'stopped' in got and 'terminated' in got and got.index('stopped') < got.index('terminated')
        elif name == 'r20far':
            m = re.search(r'stopped,(?:statistics_started,)?statistics\(0,(\d+)\),aborted', got)
            ok = bool(m) and 0 < r['d_reductions'][1] and int(m.group(1)) < SCHED_FAR_K and \
                'terminated' not in got
        elif name == 'r9':
            ok = 'X=ok' in got
        elif name == 'r9low':
            ok = 'X=lower' in got
        if not ok:
            bad.append('%s answer: %r' % (name, got[-200:]))
        return dict(answer='ok' if ok else None, pe_reductions=r['d_reductions'][:4])
    return c


def stop_of(r):
    if r.get('exc') is not None:
        return 'raised %r' % (r['exc'],)
    return r['stop']


def console_lines(r, im=None):
    """GO's "console" (src/serve.rs): each PE's display_console values
    since the last GO, as text lines.  HELD: PIMOS writes its system
    messages with display_console (kernel/init/init.kl1 313,
    bios/boot/bios.kl1 144-168, "Shutdown started" ... "PIMOS END",
    e-sysman.tex 136-145).  OURS, the form: a line each, after
    "PEnn console> " (the manual's multi-PSI console shows
    "PE00(00) @ DC> "); an 8-bit string as its text, an integer as the
    manual's "(  INTo) 00 XXXXXXXX" (e-sysman.tex 141-142), an atom as
    its name (im, the image's atom table), a vector as "vector" (only
    its pointer is on the console's line), anything else as its tag and
    value in hex."""
    import lockstep_cons as cons
    import pimm
    out = []
    for k, lines in enumerate(r.get('console') or []):
        for x in cons.console(lines):
            if isinstance(x, str):
                t = x.rstrip('\r\n')
            elif x[0] == 'cell' and (x[1] >> 32) & ~1 == 0:      # INT
                t = '(  INTo) 00 %08X' % (x[1] & 0xffffffff)
            elif x[0] == 'cell' and (x[1] >> 32) & ~1 == pimm.ATOM and im is not None:
                # an atom made at link time (number 0x10000 up) is not
                # in the boot image's table: shown as "atom #N" (OURS)
                t = im.atom(x[1] & 0xffffffff)
                t = 'atom ' + t if t.startswith('#') else t
            elif x[0] == 'cell' and pimm.VECT0 <= (x[1] >> 32) & ~1 <= pimm.VECT0 + 14:
                t = 'vector'
            elif x[0] == 'cell':
                t = '(%02x) %08X' % (x[1] >> 32, x[1] & 0xffffffff)
            else:
                t = '(string) %r' % (x[1],)
            out.append('PE%02d console> %s' % (k, t))
    return out


def run(argv):
    import m5_boot as m5
    import m6_mgtpn as m6
    import s0_nq as s0
    import longrun_ipl as lr
    link = argv[1]
    n = opt(argv, '--n', 16, int)
    goals = opt(argv, '--goals', 'cn,hist,files,nq13,nq12,nq14,mgtp,far,sched').split(',')
    det = '--det' in argv
    quota = opt(argv, '--quota', 1000000, int)
    # M6's 24M cells a PE on every run (OURS): with S0's 8M, the second
    # compile after nq13 on 8 threads stopped `heap full: past the heap
    # limit` (OBSERVED 2026-12-10, the first --table run)
    heap = opt(argv, '--heap', m6.HEAP_LIMIT, int)
    inject = opt(argv, '--inject', '')
    if inject not in ('', 'answer'):
        raise SystemExit('--inject: answer')
    if 'mgtp' in goals and n < MGTP_PES and '--shell' not in argv:
        say('mgtp skipped: INSTALL.j\'s run places workers on PEs 1..5, so it needs %d PEs (N = %d)' % (MGTP_PES, n))
        goals.remove('mgtp')
    if '--shell' in argv and not det:
        # the attention key (row 3): the server leaves SIGINT to us and
        # watches a file for it (pe_native.Server, src/threads.rs)
        os.environ['PE_NATIVE_ATTENTION'] = '1'
    if '--shell' in argv and not det and '--sim-clock' not in argv:
        # row 11 (OURS, src/clock.rs): the system timer reads the wall
        # clock, so PIMOS shows today's date and local time.  E: today's
        # local midnight less a whole day for each day since fep.py's
        # DATE (the day PIMOS was booted with), so that PIMOS's day
        # count is today's and its time of day the local one (a daylight
        # saving change during the session is not followed).
        # --sim-clock (or PIMNATIVE_WALLCLOCK= empty) keeps the
        # instruction-counted clock.
        import datetime
        import fep as fepm
        today = datetime.date.today()
        days = (today - (datetime.date(1901, 1, 1) + datetime.timedelta(days=fepm.DATE))).days
        os.environ.setdefault('PIMNATIVE_WALLCLOCK', '%.3f' % (time.mktime(today.timetuple()) - days * 86400))
    if 'far' in goals and n < 2 and '--shell' not in argv:
        say('far skipped: its goals are sent to node 1, so it needs 2 PEs (N = %d)' % n)
        goals.remove('far')
    if det:
        os.environ.pop('PE_NATIVE_THREADS', None)
    else:
        os.environ['PE_NATIVE_THREADS'] = '1'
    import pe_native
    pe_native.install()
    blob, loaded, _info = m5.slim(link)
    # the home files: the klicshim, the ports, MGTP/N (each runner's own)
    with open(s0.SHIM, 'rb') as f:
        lr.add_home_file('klicshim.kl1', f.read())
    for p in ('nq13', 'nq12'):
        P = s0.PROGRAMS[p]
        lr.add_home_file(P['port'] + '.kl1', s0.port_text(P, inject == 'answer').encode('latin-1'))
    m6.serve()
    for path in [argv[i + 1] for i, a in enumerate(argv) if a == '--file']:
        # a KL1 file of the user's own, served as HOME>name (this run only)
        with open(path, 'rb') as f:
            raw = f.read().replace(b'\r\n', b'\n')
        if not raw.endswith(b'\n'):
            raw += b'\n'
        lr.add_home_file(os.path.basename(path), raw)
        say('home file %s (%d bytes) from %s' % (os.path.basename(path), len(raw), path))
    if '--shell' in argv:
        return shell(blob, loaded, n, quota, heap, det, opt(argv, '--home', None),
                     opt(argv, '--user', None), opt(argv, '--password', ''), scsi_units(argv),
                     fep_specs(argv), net_ports(argv))
    if 'far' in goals:
        # the far goals' module, served only when they run (so --shell's
        # home directory and `ls` are unchanged)
        with open(FAR, 'rb') as f:
            lr.add_home_file('far.kl1', f.read())
    if 'sched' in goals:
        with open(SCHED, 'rb') as f:
            lr.add_home_file('sched.kl1', f.read())
    say('PIM/m on multi-core: N = %d PE %s, quota %d, heap_limit %d cells a PE; goals %s; load %.1f' % (
        n, 'threads (deterministic round-robin)' if det else 'threads (one OS thread a PE)', quota, heap,
        ','.join(goals), os.getloadavg()[0]))
    # the goals' files: a fresh directory in the run's own temp dir (OURS)
    d = Demo(blob, loaded, n, quota, heap, home=os.path.join(os.environ['PE_NATIVE_TMP'], 'home'))
    say('System put into the server once (%.1f s)' % d.put_s)
    bad, rows, windows = [], [], []

    def step(name, lines, check=None):
        text, r = d.go(lines)
        windows.append('---- %s: typed %r\n%s' % (name, lines, text))
        st = stop_of(r)
        ok = st.startswith('nothing left')
        if not ok:
            bad.append('%s stop %s' % (name, st))
        if r['d_anomalies']:
            bad.append('%s anomalies %r' % (name, r['anomalies_first']))
        row = dict(step=name, typed=lines, drive=r['secs'], wall=round(r['wall'], 3), stop=st,
                   load_before=round(r['load_before'], 1), load_after=round(r['load_after'], 1),
                   reductions=r['d_reductions'], instructions=r['d_instructions'], waiting=sum(r['d_nsusp']),
                   collections=r['d_collections'], quiescences=r['d_quiescences'], wec_checks=r['d_wec_checks'],
                   stale=r['d_stale'], messages=r['d_sent'])
        if check:
            row.update(check(text, r) or {})
        rows.append(row)
        say('%-8s drive %8.3f s  wall %8.3f s  load %.1f/%.1f  %s%s' % (
            name, r['secs'], r['wall'], r['load_before'], r['load_after'],
            row.get('answer', '') and 'answer %s  ' % row['answer'], st))
        return text, r

    def boot_check(text, r):
        if not text.endswith('Shell>> '):
            bad.append('boot: the window ends %r' % text[-80:])
        return dict(answer='Shell>>' if text.endswith('Shell>> ') else None)

    def cn_check(text, r):
        m = re.search(r'Number of node = (\d+)', text)
        if not m or int(m.group(1)) != n:
            bad.append('cn: %r' % text[-200:])
        return dict(answer=m and int(m.group(1)))

    def loaded_check(mods, prompt):
        def c(text, r):
            for x in mods:
                if '"work:: %s" Loaded' % x not in text and '"work:: %s" Updated' % x not in text:
                    bad.append('compile: "work:: %s" not Loaded or Updated: %r' % (x, text[-300:]))
            if not text.endswith(prompt):
                bad.append('compile: the window ends %r, not %r' % (text[-60:], prompt))
        return c

    def nq_check(name):
        P = s0.PROGRAMS[name]

        def c(text, r):
            out, red = s0.output(dict(window=text), P)
            want = s0.oracle(P)
            if out != want:
                bad.append('%s answer %r, the oracle %r' % (name, out, want))
            if sum(r['d_nsusp']) != 0:
                bad.append('%s goals left waiting %d' % (name, sum(r['d_nsusp'])))
            if n > 1 and any(x == 0 for x in r['d_reductions']):
                bad.append('%s a PE did not reduce %r' % (name, r['d_reductions']))
            if sum(r['d_reductions']) < s0.DERIVED[name][2]:
                bad.append('%s reductions %d below the DERIVED %d' % (name, sum(r['d_reductions']),
                                                                     s0.DERIVED[name][2]))
            rps = red / r['secs'] if red and r['secs'] else None
            return dict(answer=out and out.strip(), listener=red, rps_derived=rps and round(rps))
        return c

    def mgtp_check(text, r):
        g = m6.answer(text)
        if g['Result'] != 'unsat':
            bad.append('mgtp Result %r: %r' % (g['Result'], text[-300:]))
        # m6_mgtpn's check: the goals left are the %reads never answered
        unanswered = r['d_sent'].get('read', 0) - r['d_sent'].get('answer_value', 0)
        if sum(r['d_nsusp']) != unanswered:
            bad.append('mgtp goals left %d, reads unanswered %d' % (sum(r['d_nsusp']), unanswered))
        return dict(answer=g['Result'], ncalc=g['Ncalc'], listener=g['reductions'],
                    rps_derived=g['reductions'] and r['secs'] and round(g['reductions'] / r['secs']))

    def hist_check(text, r):
        # `!!` puts `cn` back on the input line; the empty line accepts it
        ok = text.count('Number of node = %d' % n) == 2 and 'Shell>> cnCurrent node' in text
        if not ok:
            bad.append('hist: %r' % text[-300:])
        return dict(answer='cn twice' if ok else None)

    def histlis_check(text, r):
        ok = re.search(r'A = 7 \. A = 7', text) is not None and text.endswith('Shell>> ')
        if not ok:
            bad.append('histlis: %r' % text[-300:])
        return dict(answer='A = 7 twice' if ok else None)

    def files_check(text, r):
        home = os.path.join(d.fs.root, 'sys', 'user', 'pmpsi', 'dtest')
        want = ' >sys>user>pmpsi>dtest>t.txt.1\n >sys>user>pmpsi>dtest>u.txt.1\n'
        got = []
        if want not in text:
            got.append('ls("*.txt")')
        if 'line one' not in text[text.find(want):]:
            got.append('cat <= u.txt')
        # ls of a directory lists what is in it (shell/utils/ls.kl1 printFiles2)
        if not text.endswith(' >sys>user>pmpsi>dtest\n  t.txt.1\n  u.txt.1\nShell>> ') or 'klicshim' in text:
            got.append('ls("dt*")')
        try:
            with open(os.path.join(home, 'u.txt.1'), 'rb') as f:
                if f.read() != b'line one\n':
                    got.append('host u.txt.1')
        except OSError:
            got.append('host u.txt.1 missing')
        for g in got:
            bad.append('files %s: %r' % (g, text[-300:]))
        return dict(answer=None if got else 'written, read back, listed')

    def fileslis_check(text, r):
        f = r'F =\[%s\]'
        one = r'file\("(PSI::)?>sys>user>pmpsi>dtest>%s\.txt\.1"\)'
        got = []
        if 'deleted: t.txt.1' not in text:
            got.append('deleted.')
        if not re.search(f % (one % 'u'), text):
            got.append('listing after delete')
        if not re.search(f % (one % 't' + ',' + one % 'u'), text):
            got.append('listing after undelete')
        if 'deleted: Abnormal!!' not in text:
            got.append('expunge')
        if not text.endswith('no match dt*\nShell>> ') or os.path.exists(
                os.path.join(d.fs.root, 'sys', 'user', 'pmpsi', 'dtest')):
            got.append('rmdir')
        for g in got:
            bad.append('fileslis %s: %r' % (g, text[-300:]))
        return dict(answer=None if got else 'delete, undelete, expunge, rmdir')

    def filescmp_check(text, r):
        ok = 'COMPILE> PSI::>sys>user>pmpsi\n' in text and 'klicshim.kl1.1' in text
        if not ok:
            bad.append('filescmp !ls: %r' % text[-300:])
        return dict(answer='!ls lists' if ok else None)

    step('boot', [], boot_check)
    if 'cn' in goals:
        step('cn', ['cn'], cn_check)
    if 'hist' in goals:
        # native_full_support row 5: the window's ungetb (fep.py UNGETB)
        step('hist', ['set hl=20', 'cn', '!!', ''], hist_check)
        step('histlis', ['listener', 'A = 7.', '!!.', '', 'exit.'], histlis_check)
    if 'files' in goals:
        # row 6: the user's files on the host (ref/pimm/fep_fs.py)
        step('files', ['mkdir("dtest")', 'cd dtest', 'cat => file("t.txt")', 'line one', '',
                       'cat <= file("t.txt") => file("u.txt")', 'ls("*.txt")', 'cat <= file("u.txt")',
                       'cd ".."', 'ls("dt*")'], files_check)
        step('fileslis', ['listener', 'cd("dtest").', 'delete("t.txt").', 'deleted.', 'listing("*.*", F).',
                          'undelete("t.txt").', 'listing("*.*", F).', 'delete("*.*").', 'expunge.', 'deleted.',
                          'exit.', 'rmdir("dtest")', 'ls("dt*")'], fileslis_check)
        step('filescmp', ['compile', '!ls', '!exit'], filescmp_check)
    if 'nq13' in goals:
        step('compile', ['compile', '!package work', 'klicshim', s0.PROGRAMS['nq13']['port'], '!exit', 'listener',
                         'default_package(work).', 'statistics.'], loaded_check(['main', 'io'], '[3] '))
        step('nq13', [s0.PROGRAMS['nq13']['goal']], nq_check('nq13'))
        rest = [g for g in goals if g in ('nq12', 'nq14', 'nq8', 'mgtp')]
        if rest:
            step('exit', ['exit.'], lambda text, r: None if text.endswith('Shell>> ') else bad.append(
                'exit: the window ends %r' % text[-80:]))
    rest = [g for g in goals if g in ('nq12', 'nq14', 'nq8', 'mgtp')]
    if rest:
        nqs = [g for g in rest if g != 'mgtp']
        files = (['klicshim'] if 'nq13' not in goals else []) + (['nqueen_s0'] if nqs else []) + \
            (['util', 'mgtpv0'] if 'mgtp' in rest else [])
        mods = (['main'] if nqs else []) + (['mgtpv0'] if 'mgtp' in rest else [])
        setup = ['compile', '!package work'] + files + ['!exit', 'listener', 'default_package(work).', 'statistics.',
                                                         'print_depth(20).', 'print_length(100).']
        # the Listener's prompt number: one per line typed in it (5 lines: [5] ), as m6_mgtpn
        step('compile', setup, loaded_check(mods, '[5] '))
        for g in rest:
            if g == 'mgtp':
                goal, _want = m6.printed()
                step('mgtp', [m6.goal_for(goal, 1, 5)], mgtp_check)
            else:
                step(g, [s0.PROGRAMS[g]['goal']], nq_check(g))
    if 'far' in goals:
        # S5's check (src/pe.rs, the foster parent asks again when still
        # short): counts past one supply unit on other PEs answer
        if 'nq13' in goals or rest:
            step('exit', ['exit.'], lambda text, r: None if text.endswith('Shell>> ') else bad.append(
                'exit: the window ends %r' % text[-80:]))
        step('compile', ['compile', '!package work', 'far', '!exit', 'listener', 'default_package(work).',
                         'statistics.'], loaded_check(['far'], '[3] '))
        k = min(n, 4)
        for name, goal, want in (
                ('far1', 'far:count(%d, X)@node(1).' % FAR_K, 'X ={1,%d}' % FAR_K),
                ('farN', 'far:work(%d, %d, R).' % (k, FAR_K),
                 'R =[%s]' % ','.join('{%d,%d}' % (i, FAR_K) for i in range(k)))):
            step(name, [goal], far_check(name, want, bad))
        if not os.environ.get('DEMO_FAR_CHILD'):
            # S5's guard (row 1): since src/sched.rs's slit check a chain
            # stops at its share of the resource and never overshoots a
            # supply unit, so far reaches S5's re-request only with the
            # slit check's resource count off.  The far goals again, in a
            # child demo with PE_NATIVE_INJECT=no_consume (OURS)
            env = dict(os.environ, DEMO_FAR_CHILD='1')
            env['PE_NATIVE_INJECT'] = ','.join(x for x in (env.get('PE_NATIVE_INJECT', ''), 'no_consume') if x)
            cmd = [sys.executable, os.path.abspath(__file__), link, '--n', str(n), '--goals', 'far'] + \
                (['--det'] if det else [])
            t1 = time.time()
            p = subprocess.run(cmd, env=env, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            fails = [x for x in p.stdout.splitlines() if x.startswith('FAIL')]
            last = (p.stdout.strip().splitlines() or [''])[-1]
            ok = p.returncode == 0 and last.startswith('demo: PASS')
            for x in fails or ([] if ok else [last]):
                bad.append('far(no_consume) ' + x[5:] if x.startswith('FAIL') else 'far(no_consume) ' + x)
            rows.append(dict(step='far_no_consume', answer='ok' if ok else None, wall=round(time.time() - t1, 3)))
            say('far_no_consume  child demo, PE_NATIVE_INJECT=%s: %s (%.1f s)' % (
                env['PE_NATIVE_INJECT'], 'PASS' if ok else 'FAIL', time.time() - t1))
    if 'sched' in goals:
        # rows 21, 20 and 9 of docs/native_full_support.md (src/sched.rs,
        # ref/native/sched.kl1)
        if 'nq13' in goals or rest or 'far' in goals:
            step('exit', ['exit.'], lambda text, r: None if text.endswith('Shell>> ') else bad.append(
                'exit: the window ends %r' % text[-80:]))
        step('compile', ['compile', '!package work', 'sched', '!exit', 'listener', 'default_package(work).',
                         'statistics.'], loaded_check(['sched'], '[3] '))
        goals_ = [('r21', 'sched:bound(R).'), ('r20', 'sched:stop(R).')]
        if n >= 2:
            goals_.append(('r20far', 'sched:far(%d, R).' % SCHED_FAR_K))
        goals_ += [('r9', 'sched:pr(X)@priority($,-1).'), ('r9low', 'sched:low(X).')]
        for name, goal in goals_:
            step(name, [goal], sched_check(name, bad))
    out = opt(argv, '--json', None)
    if out:
        with open(out, 'w') as f:
            json.dump(dict(n=n, det=det, quota=quota, heap=heap, inject=inject, put_s=d.put_s, rows=rows,
                           bad=bad), f, indent=1)
    wout = opt(argv, '--window', None)
    if wout:
        with open(wout, 'w') as f:
            f.write('\n'.join(windows))
    for b in bad:
        print('FAIL', b[:400])
    total = time.time() - T0
    print('demo: %s (N = %d, %d steps, %.1f s in all)' % ('FAIL' if bad else 'PASS', n, len(rows), total))
    return 1 if bad else 0


HOMES = os.path.join(os.path.expanduser('~'), 'pim-checkpoints', 'home')


def shell(blob, loaded, n, quota, heap, det, home=None, user=None, password='', targets=None,
          feps=None, ports=None):
    """--shell: boot PIMOS on n PE threads, then type each line read from
    the terminal at it and print what PIMOS writes, until end of input
    (Ctrl-D) or `quit` typed on a line of its own (never passed to PIMOS).
    Nothing is typed for you and nothing is judged.

    The files you write (OURS, ref/pimm/fep_fs.py) go under `home` on the
    host (--home DIR, kept, and served again next time), or else under a
    new directory of its own in ~/pim-checkpoints/home/, removed at the
    end if nothing was written in it.  Never in the repository.

    user, password (--user, --password): the PIMOS user the login names,
    in place of fep.LOGIN's "pimos" and "" (2026-12-24,
    native_full_support row 49, OURS: the held pimos.logins has
    super_pimos, shutdown, pimos, pmpsi, me and kiyo, each with an empty
    password, until change_password writes a copy under `home`, row 50;
    PIMOS's own login server checks the name and password,
    login.kl1)."""
    import fep as fepm
    say('PIM/m on multi-core: N = %d PE %s, heap_limit %d cells a PE; booting PIMOS 3.6' % (
        n, 'threads (deterministic round-robin)' if det else 'threads (one OS thread a PE)', heap))
    fresh = home is None
    if fresh:
        home = os.path.join(HOMES, 'session-%s-%d' % (time.strftime('%Y%m%d-%H%M%S'), os.getpid()))
    d = Demo(blob, loaded, n, quota, heap, home=home, targets=targets, feps=feps, ports=ports)
    for unit, t in sorted((targets or {}).items()):
        say('SCSI unit %d: %s %s' % (unit, type(t).__name__.lower(), t.path))
    for name, unit in feps[0] if feps else ():
        say('SCSI unit %d: FEP %s' % (unit, name))
    for name in feps[1] if feps else ():
        say('node %s: a FEP on the network of PSI' % name)
    seen = {}
    shown = {}          # another FEP -> (how much of its log, its unfinished line)
    if user is not None or password:    # --password alone: pimos's
        user = fepm.LOGIN['un'] if user is None else user
        assert d.dev.script[0][0] == 'login', d.dev.script[:1]
        d.dev.script[0] = ('login', dict(fepm.LOGIN, un=user, up=password))
        say('login as %r' % user)

    def files_left():
        if fresh and not d.fs.written:
            shutil.rmtree(home, ignore_errors=True)
        else:
            sys.stderr.write('    [your files: %s]\n' % home)
    import atexit
    atexit.register(files_left)
    print(SHELL_HELP % dict(n=n), flush=True)
    # PIMOS's output printed as it comes (OURS): after each FEP command
    # served, the window text written since; so a goal that runs long
    # (or for ever) shows what it prints, and the attention key's menu
    # shows while the goal is stopped.  PIMNATIVE_FEPLOG=1 also logs the
    # FEP's messages to stderr.
    # Several windows (row 10): windows.py's labelled lines.
    import windows
    wins = windows.Windows(d.dev)
    # the window a typed line goes to, for pe_native.console_state (row 3 b)
    d.dev.typed_into = lambda: wins.cur if getattr(d.dev, 'focus', None) is None else d.dev.focus
    nmsg = [len(d.dev.messages)]
    feplog = bool(os.environ.get('PIMNATIVE_FEPLOG'))
    # the bytes of each packet logged: 40, or the number PIMNATIVE_FEPLOG gives (above 1)
    logged = max(40, int(os.environ.get('PIMNATIVE_FEPLOG') or 0))
    command0 = d.dev.command

    # held: the window's last unfinished line, kept back while a GO
    # runs so that PIMOS's console lines (console_lines) print before
    # the prompt they came with, not after it (OURS); last: the last
    # character printed
    held = ['']
    last = ['\n']

    def put(t):
        if t:
            sys.stdout.write(t)
            sys.stdout.flush()
            last[0] = t[-1]

    def flush_out(final=False):
        for plain, t in wins.new(final):
            if plain:
                held[0] += t
                continue
            # another window's lines: after the whole lines of the window
            # typed into, and before its unfinished one (kept back, as
            # above), which goes out first when that window changes
            k = len(held[0]) if t.startswith('[now in') else held[0].rfind('\n') + 1
            put(held[0][:k])
            held[0] = held[0][k:]
            put(('' if last[0] == '\n' else '\n') + t)
        k = len(held[0]) if final else held[0].rfind('\n') + 1
        put(held[0][:k])
        held[0] = held[0][k:]
        if feplog and len(d.dev.messages) > nmsg[0]:
            for m in d.dev.messages[nmsg[0]:]:
                sys.stderr.write('    [fep %s %s %r]\n' % (m[0], m[1], [x if isinstance(x, int) else x[:logged] for x in m[2]]))
            nmsg[0] = len(d.dev.messages)

    def others(final=False):
        """the texts of the other FEPs' screens, a line at a time"""
        for name, k in d.feps.items():
            if feplog:
                for m in k.messages[seen.get(k, 0):]:
                    sys.stderr.write('    [fep %s %s %s %r]\n' % (name, m[0], m[1], m[2]))
                seen[k] = len(k.messages)
            at, rest = shown.get(k, (0, ''))
            whole, nl, rest = (rest + ''.join(x for _d, x in k.log[at:])).rpartition('\n')
            if final and rest:
                whole, nl, rest = whole + nl + rest, '\n', ''
            shown[k] = len(k.log), rest
            if nl:
                put(('' if last[0] == '\n' else '\n') + ''.join('[FEP %s] %s\n' % (name, x)
                                                                for x in whole.split('\n')))

    def command(*a):
        r = command0(*a)
        others()
        flush_out()
        return r
    d.dev.command = command

    net, told = None, set()

    def show(lines, quiet=False):
        """quiet: a turn for the network, no line of statistics"""
        if net is not None:
            net.busy = True
        try:
            text, r = d.go(lines)
        finally:
            if net is not None:
                net.busy = False
        st = stop_of(r)
        flush_out()
        cl = console_lines(r, d.s.pes[0].im)
        # PIMOS has ended (row 14): HELD, after `shutdown` and `yes`
        # (server/user/shutdown_b.kl1 72-73, 91-92 raise shut_down) the
        # top tasks are aborted (kernel/init/init.kl1 312-316), the
        # servers close their FEP devices ({Id, 60}, {Id, 70}), the
        # BIOS's report stream closes and bios_monitor's last clause
        # writes "PIMOS END********" (bios/boot/bios.kl1 166-170); the
        # reboot question after it goes to the BIOS console device, a
        # stub answering abnormal (bios/boot/console.kl1 5-27,
        # bios.kl1 182-200), so the BIOS's streams close too and the
        # FEP link's sender sends {-1, 80}, fep#terminate
        # (bios/fep_module/scsi_fep.kl1 232-235; ref/pimm/fep.py notes
        # it as Fep.terminated).  OURS: that packet received with the
        # run gone dry ends the session, exit status 0
        if getattr(d.dev, 'terminated', False) and st.startswith('nothing left'):
            ended[0] = True
        if cl:
            put(('' if last[0] == '\n' else '\n') + '\n'.join(cl) + '\n')
        others(final=True)
        flush_out(final=True)
        if ports is not None:
            for p in sorted(set(d.dev.net.bound) - told):
                told.add(p)
                put('%s[network: PIMOS\'s port %d is 127.0.0.1:%d]\n' % (
                    '' if last[0] == '\n' else '\n', p, d.dev.net.at(p)))
            if d.dev.logins.n is not None and 'dir' not in told:
                told.add('dir')
                put('[network: tcpip logins at %s: python3 ref/pimm/fep_remote.py %s]\n' % (
                    d.dev.logins.node, d.net_dir))
        red = sum(r['d_reductions'])
        if not quiet:
            sys.stderr.write('\n    [%.3f s on %d PE threads, %d reductions%s]\n' % (
                r['secs'], n, red, '' if st.startswith('nothing left') else '; stop: %s' % st))
        if r['d_anomalies']:
            sys.stderr.write('    [anomaly: %r]\n' % (r['anomalies_first'],))
        sys.stderr.flush()
        return st.startswith('nothing left')

    # The attention key (row 3 of docs/native_full_support.md).
    # Control-C is PIMOS's attention key (HELD: e-shell.tex 316-318,
    # e-listener.tex 658-690): the FEP sends the console's device a
    # reply {Id, 3} out of turn (Fep.attention).  OURS, how it gets
    # there: while a goal runs, the handler marks the FEP and makes the
    # server's attention file, and the server's PE 0 then polls the FEP
    # (src/threads.rs attention_check); at the prompt, it marks the FEP
    # and the System is driven with nothing typed, so it is polled at
    # once.  Ctrl-D or `quit` ends the session; Control-C twice within
    # 1.5 s (OURS) ends it too, as does Ctrl-\.  With --det no server
    # thread watches for the key, so Control-C there ends the session.
    at_prompt = [False]
    last_int = [0.0]
    ended = [False]

    class AttentionKey(Exception):
        pass

    class NetEnded(Exception):
        """PIMOS ended, or stopped, in a turn for the network"""

    def on_int(_sig, _frm):
        now = time.time()
        if now - last_int[0] < 1.5 or not d.srv.attn:
            sys.stderr.write('\n    [Control-C%s: the session ends]\n' % (' twice' if d.srv.attn else ''))
            raise KeyboardInterrupt()
        last_int[0] = now
        d.dev.attention_pending = True
        if at_prompt[0]:
            raise AttentionKey()
        if d.srv.attn:
            open(d.srv.attn, 'w').close()
        sys.stderr.write('\n    [Control-C: the attention key sent to PIMOS]\n')
        sys.stderr.flush()
    signal.signal(signal.SIGINT, on_int)

    if ports is not None:
        net = NetLines(d, lambda: net_turn())

    def net_turn():
        at_prompt[0] = False
        ok = show([], quiet=True)
        if ended[0] or not ok:
            raise NetEnded()
        at_prompt[0] = True

    show([])
    # a refused login (row 49): PIMOS's login server writes `Login
    # incorrect` through the replier (HELD, server/login/login/login.kl1 1088)
    # and waits for the next login, which this stand-in never makes
    # (OURS): the session ends, exit status 2
    if 'Login incorrect' in ''.join(x for _d, x in d.dev.log):
        sys.stderr.write('    [the login as %r was refused; the session ends]\n' % user)
        return 2
    while True:
        try:
            at_prompt[0] = True
            try:
                line = input() if net is None else net.next()
            finally:
                at_prompt[0] = False
        except NetEnded:
            sys.stderr.write('    [%s]\n' % ('PIMOS has ended (shutdown); the session ends' if ended[0]
                                            else 'the run stopped; quitting'))
            return 0 if ended[0] else 1
        except AttentionKey:
            sys.stderr.write('\n    [Control-C: the attention key sent to PIMOS]\n')
            try:
                shown = show([])
            except KeyboardInterrupt:       # the second Control-C while PIMOS answers the first
                return 130
            if not shown:
                sys.stderr.write('    [the run stopped; quitting]\n')
                return 1
            if ended[0]:
                sys.stderr.write('    [PIMOS has ended (shutdown); the session ends]\n')
                return 0
            continue
        except KeyboardInterrupt:
            return 130
        except EOFError:
            print()
            break
        if line.strip() == 'quit':
            break
        if line.split()[:1] == ['%window']:
            put(wins.command(line))
            continue
        if line.split()[:1] == ['%fep']:
            # %fep NAME TEXT: TEXT typed at another FEP's window
            _p, name, text = (line.split(None, 2) + ['', ''])[:3]
            if name not in d.feps:
                put('no FEP %r (%s)\n' % (name, ' '.join(d.feps) or 'only the one'))
                continue
            d.feps[name].script.append(('getl', text))
            if not show([]):
                return 1
            continue
        why = wins.refuses()
        if why:
            put(why)
            continue
        for _plain, t in wins.typed():
            put(('' if last[0] == '\n' else '\n') + t)
        try:
            ok = show([line])
        except KeyboardInterrupt:
            return 130
        if ended[0]:
            sys.stderr.write('    [PIMOS has ended (shutdown); the session ends]\n')
            return 0
        if not ok:
            sys.stderr.write('    [the run stopped; quitting]\n')
            return 1
    return 0


SHELL_HELP = """
You are at the PIMOS shell, on %(n)d PE threads.  Type a line and press
Return; PIMOS's reply follows.  `quit` on its own line (or Ctrl-D) ends.
The FEP does not echo, so your typing shows only as you type it.
Typed lines are read by PIMOS one at a time, as at its console.
PIMOS opens windows (the Listener has one): what you type goes to the one
last named by `[now in window N]`; another window's text comes as
`[N title]` lines.  %%window lists the windows, %%window 3 shows window 3
and types into it, %%window 0 ends that.

13 queens (KLIC 2.002 disttest/nq13.kl1), one line at a time:
    cn                           how many PEs PIMOS sees
    compile                      the KL1 compiler; it asks for files:
    !package work                  compile into package `work`
    klicshim                       io:outstream (a 20-line shim)
    nq13_s0                        nq13.kl1, ported
    !exit                          back to Shell>>
    listener                     the KL1 Listener
    default_package(work).
    statistics.                  print reductions after each goal
    main:main.                   73712
    exit.                        back to Shell>>

N queens (disttest/nqueen.kl1): compile `klicshim` and `nqueen_s0` the
same way, then at the Listener `main:main(12).` (14200) or
`main:main(14).` (365596).  Your own file: give `--file my.kl1` when
starting, and compile `my` the same way.
"""


def median(xs):
    xs = sorted(x for x in xs if x is not None)
    return xs[len(xs) // 2] if xs else None


def table(argv):
    """the S5 table: for each rep and N, one fresh demo process (boot,
    nq13, nq14 by default), one at a time; then MGTP/N on 6 threads
    --mgtp-runs times; the rows as JSON (--json) and a summary"""
    import subprocess
    ns = [int(x) for x in opt(argv, '--n', '1,2,4,8,12,16').split(',')]
    reps = opt(argv, '--reps', 3, int)
    goals = opt(argv, '--table-goals', 'nq13,nq14')
    mruns = opt(argv, '--mgtp-runs', 5, int)
    root = os.environ['PE_NATIVE_TMP']
    runs = []

    def one(n, gs, tag):
        out = os.path.join(root, 'run.json')
        cmd = [sys.executable, os.path.abspath(__file__), argv[1], '--n', str(n), '--goals', gs, '--json', out]
        say('%s: %s' % (tag, ' '.join(cmd[2:])))
        p = subprocess.run(cmd, capture_output=True, text=True)
        try:
            with open(out) as f:
                r = json.load(f)
            os.unlink(out)
        except (OSError, ValueError):
            r = dict(n=n, rows=[], bad=['no record, exit %d: %s' % (p.returncode, p.stdout[-600:] + p.stderr[-600:])])
        r['tag'] = tag
        runs.append(r)
        for row in r['rows']:
            if row['step'] in gs.split(','):
                say('    %-5s N=%2d drive %8.3f s  wall %8.3f s  load %s/%s  answer %s  Listener %s  ncalc %s' % (
                    row['step'], n, row['drive'], row['wall'], row['load_before'], row['load_after'],
                    row.get('answer'), row.get('listener'), row.get('ncalc', '-')))
        for b in r['bad']:
            say('    FAIL %s' % b[:300])
    for rep in range(reps):
        for n in ns:
            one(n, goals, 'rep %d' % rep)
    for k in range(mruns):
        one(MGTP_PES, 'mgtp', 'mgtp %d' % k)
    out = opt(argv, '--json', None)
    if out:
        with open(out, 'w') as f:
            json.dump(runs, f, indent=1)
    say('medians over the reps (drive s, wall s, load before; Listener reductions; DERIVED RPS = Listener / drive):')
    for g in goals.split(',') + ['mgtp']:
        for n in sorted({r['n'] for r in runs}):
            rows = [x for r in runs if r['n'] == n for x in r['rows'] if x['step'] == g]
            if not rows:
                continue
            say('  %-5s N=%2d  drive %s (%s)  wall %s  load %s  Listener %s  RPS %s  answers %s' % (
                g, n, median(x['drive'] for x in rows), ', '.join('%.2f' % x['drive'] for x in rows),
                median(x['wall'] for x in rows), median(x['load_before'] for x in rows),
                sorted({x.get('listener') for x in rows}), median(x.get('rps_derived') for x in rows),
                sorted({str(x.get('answer')) for x in rows})))
    bad = [b for r in runs for b in r['bad']]
    print('demo table: %s (%d runs, %d FAIL lines)' % ('FAIL' if bad else 'PASS', len(runs), len(bad)))
    return 1 if bad else 0


STALE_ROOT_S = 24 * 3600


def sweep_stale_roots():
    """Remove pim_demo_* scratch roots a killed run left behind (about
    600 MB each; 79 had piled up, 47 GB, by 2026-12-25).  A run removes its
    own root on exit; a SIGKILL or a timeout kill skips that.  Only roots
    untouched for a day go, so a run still going is never hit."""
    base = os.environ.get('PE_NATIVE_TMP') or tempfile.gettempdir()
    now = time.time()
    try:
        names = os.listdir(base)
    except OSError:
        return
    for name in names:
        if not name.startswith('pim_demo_'):
            continue
        path = os.path.join(base, name)
        try:
            if os.path.isdir(path) and now - os.path.getmtime(path) > STALE_ROOT_S:
                shutil.rmtree(path, ignore_errors=True)
        except OSError:
            pass


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return 2
    sweep_stale_roots()
    root = tempfile.mkdtemp(prefix='pim_demo_', dir=os.environ.get('PE_NATIVE_TMP') or None)
    os.environ['PE_NATIVE_TMP'] = root
    pid = os.getpid()

    def term(_sig, _frm):
        raise SystemExit(143)
    signal.signal(signal.SIGTERM, term)
    try:
        return table(argv) if '--table' in argv else run(argv)
    finally:
        if os.getpid() == pid:
            try:
                import pe_native
                pe_native._close()
            finally:
                shutil.rmtree(root, ignore_errors=True)


if __name__ == '__main__':
    sys.exit(main(sys.argv))
