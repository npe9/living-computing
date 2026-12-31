#!/usr/bin/env python3
"""ifs_uncovered.py: the rows of ref/pimm/ifs_rows_uncovered.py (the PIMOS
entries ref/pimm/ifs_sweep.py never had, docs/apps_plan.md 5, and the
FGCS'92 benchmark programs) run on the native emulator, several PEs.
OURS, the runner; the archives' files are served as held.

    M5_CACHE=~/pim-checkpoints/slim.pkl python3 ref/native/ifs_uncovered.py \\
        --run OUTDIR [--n N] ROW ...      one process per row, one after another
    python3 -I ref/native/ifs_uncovered.py --check       (no checkpoint; ~2 s)
    python3 -I ref/native/ifs_uncovered.py --summary OUTDIR   merge into the summary
    python3 -I ref/native/ifs_uncovered.py --markdown    write docs/ifs_uncovered.md
    python3 -I ref/native/ifs_uncovered.py --list
    IFS_DET=SEED ... --run OUTDIR ROW   an experiment: the one-thread round-robin, its
                                        schedule randomized by SEED (> 1), not OS threads;
                                        never --summary such a run

A row is run as ifs_sweep.run_row runs one: its files served by
ifs_sweep.serve, its lines typed at `Shell>> ` (each line one GO, the
System driven until nothing is left to run and the FEP idle), its window
classified by ifs_sweep.classify (the same outcome vocabulary).  A row's
extra keys: n (PEs, default 4), heap (cells a PE), timeout (seconds of
the whole run; past it the stop is `BUDGET`), wallclock (the machine's
timer reads real time: a program that computes for so many seconds), ours (files of our own
served beside the archive's: {home name: path under pim/}), fidelity.

--check: every printed oracle found in the document its citation names,
the committed summary (docs/ifs_uncovered_results.json) classified as
PINNED, docs/ifs_uncovered.md as --markdown writes it, and injections
into the summary that must be caught (OBSERVED: see `injections`).
"""
import copy
import json
import os
import re
import signal
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'pimm'))

import ifs_sweep as sw                              # noqa: E402
from ifs_rows_uncovered import ROWS, PINNED, ABSENT  # noqa: E402

SUMMARY = os.path.join(PIM, 'docs', 'ifs_uncovered_results.json')
PAGE = os.path.join(PIM, 'docs', 'ifs_uncovered.md')
HEAP = 24_000_000           # cells a PE, m6_mgtpn.HEAP_LIMIT's


CREATE_SOCKET, CONNECT = 801, 805       # pimos.vmac:106, 111


def install_socket(f):
    """A TCP server that takes a connection and what is sent, for a row
    that names one (`socket`): fep#create_socket (801), connect (805),
    then the socket's putb {String, Size}, flush, close, abort and free,
    each answered {Id, 1} (bios/fep_module/soc_dvc.kl1 24, 283, 327, 345;
    docs/fep_services.md 2.7).  What is sent is returned as
    written['socket ADDRESS'].  Nothing is ever received.  OURS, this
    runner's only: gavtool (IFS 94) itself is a Motif program for a Sun"""
    import fep as fepm
    orig, socks = f.request, {}
    f.sent = {}

    def request(dev, msg):
        cmd = msg[0]
        if cmd == CREATE_SOCKET and len(msg) == 4 and not f.known(dev):
            socks[dev] = None
            return [fepm.NORMAL]
        if dev in socks:
            if cmd == CONNECT and len(msg) == 2:
                socks[dev] = 'socket %r' % (msg[1],)
                f.sent[socks[dev]] = b''
                return [fepm.NORMAL]
            if cmd == fepm.PUTB and len(msg) == 3 and socks[dev]:
                f.sent[socks[dev]] += msg[1][:msg[2]]
                return [fepm.NORMAL]
            if cmd in (fepm.FLUSH, fepm.CLOSE) and len(msg) == 1:
                return [fepm.NORMAL]
            if cmd == fepm.ABORT and len(msg) == 1:
                return None         # no reply to an idle device's 70 (fep_services.md 6.7)
            raise fepm.FepError('socket %d: request %r' % (dev, msg))
        return orig(dev, msg)
    f.request = request


def squeeze(t):
    return re.sub(r'\s+', '', t)


DEADLOCK = re.compile(r'\*\*\* Deadlock occurred.*|>> Cannot throw the goal to node.*')


def install_unix(f, row):
    """unix:system/2 of a KLIC port (ref/native/helic2/klicmods.kl1): a
    file read-opened by the name `>sys>user>pmpsi>COMMAND ARGUMENTS`, for
    the one COMMAND a row's `unix` names: {'command': NAME, 'sources':
    [members], 'flags': [..]}.  It is built here from the archive's own C
    and run on copies of the row's home files; what it writes is a home
    file from then on, and the text read is its exit status.  OURS"""
    import fep as fepm
    import longrun_ipl as lr
    orig, spec = f.request, row['unix']
    top = os.path.join(os.environ['PE_NATIVE_TMP'], 'unix')
    os.makedirs(top)
    files = sw.archive(row['archive'])
    for m in files:
        if m.startswith(spec['dir']) and m.count('/') == spec['dir'].count('/'):
            with open(os.path.join(top, os.path.basename(m)), 'wb') as o:
                o.write(files[m])
    with open(os.path.join(top, 'ours_wrap.c'), 'w') as o:
        o.write('int yywrap(void) { return 1; }\n')        # libfl's
    subprocess.run(['gcc', '-std=gnu89', '-w', '-fcommon', '-I.', '-o', 'command'] + spec['sources'] + ['ours_wrap.c'],
                   cwd=top, check=True, capture_output=True)
    f.unix = []
    home = os.path.join(f.fs.root, *lr.HOME.strip('>').split('>'))

    def newest(name):
        vs = [x[len(name) + 1:] for x in (os.listdir(home) if os.path.isdir(home) else ()) if x.startswith(name + '.')]
        return max([int(v) for v in vs if v.isdigit()] or [0])

    def request(dev, msg):
        if msg[0] == fepm.READ_OPEN and len(msg) == 5 and isinstance(msg[4], bytes):
            words = fepm.unjis(msg[4]).split('>')[-1].split(' ')
            if words[0] == spec['command'] and all(re.match(r'[\w.-]+$', w) for w in words[1:]):
                name = '>'.join(fepm.unjis(msg[4]).split('>')[:-1] + ['unix_status'])
                src, dst = words[-2], words[-1]
                with open(os.path.join(top, src), 'wb') as o:
                    n = newest(src)
                    if n:
                        with open('%s.%d' % (os.path.join(home, src), n), 'rb') as w:
                            o.write(w.read())
                    else:
                        o.write(sw.TEXTS.get(src, b''))
                p = subprocess.run(['./command'] + words[1:], cwd=top, capture_output=True, timeout=20)
                f.unix.append((words, p.returncode))
                # the next version, as any write (fep_fs.py): PIMOS may
                # have written one of the name before (the type table's
                # tmp1, then the rules')
                os.makedirs(home, exist_ok=True)
                with open(os.path.join(top, dst), 'rb') as o, \
                        open('%s.%d' % (os.path.join(home, dst), newest(dst) + 1), 'wb') as w:
                    w.write(o.read() + b'\n')
                lr.add_home_file('unix_status', b'%d.\n' % p.returncode)
                msg = list(msg[:4]) + [fepm.jis(name)]
        return orig(dev, msg)
    f.request = request


def classify(row, res):
    """ifs_sweep.classify, and two more of the Listener's reports read as
    a stop (debugger/listener/exception.kl1): a deadlocked goal (the batch
    collection finds it, ref/native/README.md "The batch GC's deadlock
    reports") and a goal thrown to a node the machine has not; the
    sweep's one-PE runs never had either"""
    o, first = sw.classify(dict(row, printed=row.get('printed', ())), res)
    m = DEADLOCK.search(res['window'])
    if m and first in ('-', 'budget'):
        goal = re.search(r'Goal> .*', res['window'][m.start():])
        return 'STOPS', 'failure: %s %s' % (m.group(0), goal.group(0) if goal else '')
    if o == 'RUNS-NO-ORACLE' and not all(squeeze(v) in squeeze(res['window']) for v, _how in row.get('ours_printed', ())):
        o = 'RUNS-DIFFERS'          # from our own computed value: never RUNS-MATCHES by one
    return o, first


def sweep_stop(r):
    """the server's stop in the words ifs_sweep.classify reads: a model
    refusal `refused: ..`, a FEP refusal `FepError: ..`"""
    import demo
    exc = r.get('exc')
    if exc:
        kind, what = (list(exc) + [''])[:2]
        return ('refused: %s' if kind == 'Unimplemented' else kind + ': %s') % what
    return demo.stop_of(r)


def run_row(name, out, n=None):
    """one row in this process, its result written to OUT/NAME.json"""
    import demo
    import longrun_ipl as lr
    import m5_boot as m5
    import pe_native
    row = dict(ROWS[name], name=name)
    n = n or row.get('n', 4)
    os.environ['PE_NATIVE_THREADS'] = '1'
    det = int(os.environ.get('IFS_DET', '0'))
    if det:
        # an experiment's switch, not a row's (OURS, 2026-12-31): one thread,
        # the round-robin, its schedule randomized by the seed when above 1
        # (pe_native.put, as ifs_native.py --det); never --summary such a run
        os.environ.pop('PE_NATIVE_THREADS')
        if det > 1:
            os.environ['PE_NATIVE_SEED'] = str(det)
    if row.get('wallclock'):    # the system timer in real seconds (src/clock.rs); the date stays the boot's
        lt = time.localtime()
        os.environ['PIMNATIVE_WALLCLOCK'] = '%.3f' % time.mktime(lt[:3] + (0, 0, 0) + lt[6:])
    pe_native.install()
    blob, loaded, _info = m5.slim(os.path.expanduser('~/pim-checkpoints/LINK.pkl'))
    served = sw.serve(row) if row.get('serve') else []
    for home, path in sorted(row.get('ours', {}).items()):
        with open(os.path.join(PIM, path), 'rb') as f:
            lr.add_home_file(home, f.read())
        served.append(home)
    if row.get('port'):         # a port of ours: the archive's files edited (its module says how)
        import importlib
        for home, raw in sorted(importlib.import_module(row['port']).files(sw.archive(row['archive'])).items()):
            raw = sw.mend(row, home, raw)       # a port's file mended by its home name (primer_sample2_mended)
            lr.add_home_file(home, sw.jis_to_euc(raw))
            served.append(home)
    for pat in row.get('binary', ()):       # an object of another machine's format, byte for byte
        for m, raw in sorted(sw.archive(row['archive']).items()):
            if re.search(pat, m):
                sw.serve_binary(os.path.basename(m), raw)
                served.append(os.path.basename(m))
    sw.install_listing()
    d = demo.Demo(blob, loaded, n, 1000000, row.get('heap', HEAP),
                  home=os.environ.get('IFS_HOME') or os.path.join(os.environ['PE_NATIVE_TMP'], 'home'))
    if row.get('socket'):
        install_socket(d.dev)
    if row.get('unix'):
        install_unix(d.dev, row)
    kl1 = ','.join('"%s"' % x[:-4] for x in sorted(served) if x.endswith('.kl1'))
    typed = []
    for t in row['typed']:
        m = re.match(r'^\{TAKE (.+)\}$', t)
        typed += sw.expand_take(m.group(1)) if m else [t.replace('{KL1}', kl1)]
    win, stop, steps = '', '', []
    instr = red = 0
    result = {}

    def save(stop):
        result.update(name=name, n=n, served=served, typed=typed, stop=stop[:400], window=win[-200000:],
                      instructions=instr, reductions=red, steps=steps,
                      written={k: v.decode('latin-1')[-200000:] for k, v in getattr(d.dev, 'sent', {}).items()})
        with open(os.path.join(out, name + '.json'), 'w') as f:
            json.dump(result, f)
    for line in [None] + typed:
        t0 = time.time()
        text, r = d.go([] if line is None else [line])
        stop = sweep_stop(r)
        con = demo.console_lines(r, d.s.pes[0].im)
        win += text + ''.join('\n' + c for c in con)
        instr += sum(r['d_instructions'])
        red += sum(r['d_reductions'])
        steps.append(dict(line=line or '(boot)', secs=round(time.time() - t0, 3), reductions=r['d_reductions']))
        if r['d_anomalies']:
            stop = 'anomaly: %r' % (r['anomalies_first'],)
        print('%8.2fs %12d  %s' % (time.time() - t0, sum(r['d_reductions']), line or '(boot)'), flush=True)
        save('BUDGET: the runner timeout, typed %r' % line)     # what stands if we are killed in the next line
        if not stop.startswith('nothing left'):
            break
    save(stop)


def run(argv):
    def term(_sig, _frm):
        raise SystemExit(143)
    signal.signal(signal.SIGTERM, term)
    out, n, names = argv[0], None, []
    rest = argv[1:]
    while rest:
        a = rest.pop(0)
        if a == '--n':
            n = int(rest.pop(0))
        else:
            names.append(a)
    os.makedirs(out, exist_ok=True)
    for name in names or list(ROWS):
        with tempfile.TemporaryDirectory(prefix='pim_unc_') as root:
            env = dict(os.environ, PE_NATIVE_TMP=root)
            cmd = [sys.executable, os.path.abspath(__file__), '--one', name, out] + ([str(n)] if n else [])
            p, late = subprocess.Popen(cmd, env=env, start_new_session=True), False
            try:
                p.wait(ROWS[name].get('timeout', 600))
            except subprocess.TimeoutExpired:
                late = True
            finally:                    # a SIGTERM to the runner too (main)
                if p.poll() is None:
                    os.killpg(p.pid, 9)     # the group this runner made: the row and its server
                    p.wait()
        rec = os.path.join(out, name + '.json')
        if p.returncode and not late:   # the row or its server died (the container's memory limit): no result
            if os.path.exists(rec):
                os.unlink(rec)
            print('%-16s DIED (status %s): not a result, run it again' % (name, p.returncode), flush=True)
            continue
        if late:                        # the runner's timeout, not a row still running (summary)
            with open(rec) as f:
                res = json.load(f)
            with open(rec, 'w') as f:
                json.dump(dict(res, late=True), f)
        with open(rec) as f:
            print('%-16s %s' % (name, classify(ROWS[name], json.load(f))), flush=True)
    return 0


# ---- the committed record ----------------------------------------------

def summarize(res):
    """what classify reads of a result, small enough for git: the error
    lines, the lines that hold a printed or computed value, the window's
    end (ifs_sweep.summarize's shape), the steps' times and reductions"""
    row, win = ROWS[res['name']], res['window']
    lines = win.split('\n')
    want = [squeeze(p[0]) for p in list(row.get('printed', ())) + list(row.get('ours_printed', ()))]
    keep = sw.error_lines(win)[:12] + [ln for ln in lines if any(w in squeeze(ln) for w in want)]
    m = DEADLOCK.search(win)
    keep += win[m.start():].split('\n')[:3] if m else []
    out = {k: res[k] for k in ('name', 'n', 'stop', 'reductions', 'instructions')}
    out['window'] = '\n'.join(x[:400] for x in keep) + '\n...\n' + '\n'.join(x[:400] for x in lines[-14:])[-2500:]
    out['steps'] = [dict(line=x['line'][:80], secs=x['secs'], reductions=x['reductions']) for x in res['steps']]
    out['written'] = {k: dict(length=len(v), head=v[:600], generations=v.count('GENERATION:'),
                              ended='#ALLEND' in v) for k, v in res.get('written', {}).items()}
    return out


def for_classify(res):
    return dict(res, written={})


def load():
    with open(SUMMARY) as f:
        return json.load(f)


def summary(argv):
    done = load() if os.path.exists(SUMMARY) else {}
    for name in ROWS:
        p = os.path.join(argv[0], name + '.json')
        if os.path.exists(p):
            with open(p) as f:
                res = json.load(f)
            if res['stop'].startswith('BUDGET') and not res.get('late'):
                print('%s: still running, or ended unfinished: left out' % name)
                continue
            small = summarize(res)
            a, b = classify(ROWS[name], for_classify(res)), classify(ROWS[name], for_classify(small))
            assert a == b, (name, a, b)
            done[name] = small
    with open(SUMMARY, 'w') as f:
        json.dump(done, f, indent=0, sort_keys=True)
        f.write('\n')
    return 0


def held_text(row, cite):
    """the text of the archive member a citation names (its first word)"""
    files = sw.archive(row['archive'])
    name = cite.split(' ')[0]
    raw = next(v for k, v in sorted(files.items()) if k.split('/')[-1] == name)
    if name.endswith('.gz'):
        import gzip
        return ps_text(gzip.decompress(raw).decode('latin-1'))
    return raw.decode('latin-1')


def ps_text(ps):
    """the words of a dvi2ps file: its shown strings, a gap where it
    moves on by more than 9 units"""
    out = []
    for m in re.finditer(r'(-?\d+) (-?\d+) p|(-?\d+) r\b|\(((?:\\.|[^\\)])*)\)s', ps):
        if m.group(4) is not None:
            out.append(m.group(4))
        elif m.group(1) is not None or int(m.group(3)) > 9:
            out.append(' ')
    return ''.join(out)


def oracle_misses(rows=None):
    """the printed values that are not in the document cited for them"""
    miss = []
    for name, row in (rows or ROWS).items():
        for value, cite in row.get('printed', ()):
            said = re.search(r'"(.*)"', cite)       # as the document words it, where that differs
            if squeeze(said.group(1) if said else value) not in squeeze(held_text(row, cite)):
                miss.append('%s: %r is not in %s' % (name, value, cite))
    return miss


def pin_misses(results, rows=None):
    bad = []
    for name, row in (rows or ROWS).items():
        if name not in results:
            bad.append('%s: not run' % name)
            continue
        o, first = classify(row, for_classify(results[name]))
        want = PINNED.get(name)
        if want is None or o != want[0] or not first.startswith(want[1]):
            bad.append('%s: %s %r, pinned %r' % (name, o, first[:90], want))
    return bad


def injections(results):
    """faults planted in copies of the record and of the rows; each must
    be reported for the rows named, and for no other; --check runs them"""
    ok, lines = True, []

    def one(what, got, want):
        nonlocal ok
        got = {x.split(':')[0] for x in got}
        good = got == want
        ok &= good
        lines.append('injection %s: reported for %s (%s)' % (what, ', '.join(sorted(got)) or 'none',
                                                             'as predicted' if good else 'NOT as predicted'))

    def changed(name, old, new):
        r = copy.deepcopy(results)
        assert old in r[name]['window'], (name, old)
        r[name]['window'] = r[name]['window'].replace(old, new)
        return pin_misses(r)
    one('a printed result altered in the window (Models = 3 to 4)',
        changed('cmgtp_qg5_7', 'Number of Models = 3', 'Number of Models = 4'), {'cmgtp_qg5_7'})
    one('one line of the argument tree lost',
        changed('helic2_drs', 'act10:-allow(agent=father,object=loa', ''), {'helic2_drs'})
    one('our own count altered (3106 to 3107)',
        changed('pentomino_8x5', '3106', '3107'), {'pentomino_8x5'})
    one('the node report lost', changed('alignga', 'Cannot throw the goal to node', ''), {'alignga'})
    r = copy.deepcopy(results)
    r['bestpath_6x6']['stop'] = 'refused: or at 5'
    one('a model refusal as the stop', pin_misses(r), {'bestpath_6x6'})
    r = copy.deepcopy(results)
    del r['rnasa_obj']
    one('a row not run', pin_misses(r), {'rnasa_obj'})
    rows = copy.deepcopy(ROWS)
    rows['cmgtp_qg5_13']['printed'][0] = ('Number of Failed Branches = 15174',) + rows['cmgtp_qg5_13']['printed'][0][1:]
    one('a printed value altered in the rows', oracle_misses(rows), {'cmgtp_qg5_13'})
    # a typed goal that never returns (ifs_sweep.no_return, 2026-12-31):
    # the Listener's last prompt lost (sample7's `[3]`: its goal printed
    # nothing, and its prompt [2] ends the window), and HELIC-II's own
    # commands counted as the Listener's lines
    r = copy.deepcopy(results)
    w = r['primer_sample7']['window'].rstrip()
    assert w.endswith('[3]'), w[-20:]
    r['primer_sample7']['window'] = w[:-3]
    one('the Listener\'s last prompt lost (primer_sample7)', pin_misses(r), {'primer_sample7'})
    rows = copy.deepcopy(ROWS)
    rows['helic2_drs'].pop('app_read')
    one('app_read dropped from helic2_drs', pin_misses(results, rows), {'helic2_drs'})
    return ok, lines


def page(results):
    """docs/ifs_uncovered.md"""
    def cell(x):
        return str(x).replace('|', '\\|').replace('\n', ' ')
    out = ['# The PIMOS entries the IFS sweep never had, and the FGCS\'92 benchmarks', '',
           'Generated by `python3 -I ref/native/ifs_uncovered.py --markdown` from',
           '`ref/pimm/ifs_rows_uncovered.py` and `docs/ifs_uncovered_results.json`; do not edit.',
           'The rows run on `ref/native`, on the number of PEs shown; the outcomes are',
           '`ifs_apps.md` 2\'s. RUNS-MATCHES is by a result the held document prints, never by a',
           'value of ours; a value of ours that agrees is said in its own column.', '',
           '| Row | No. | Text | PEs | Outcome | Printed result | Our own check | Goal\'s reductions | Goal\'s time |',
           '|---|---|---|---|---|---|---|---|---|']
    for name, row in ROWS.items():
        r = results.get(name)
        if not r:
            out.append('| %s | %s | %s | | NOT-RUN | | | | |' % (name, row['no'], row['fidelity']))
            continue
        o, first = classify(row, for_classify(r))
        printed = row.get('printed', ())
        shown = '; '.join('`%s` (%s)' % (p[0].strip(), p[1].replace('"', '')) for p in printed) if len(printed) < 4 else (
            '%d lines (%s), from `%s`' % (len(printed), printed[0][1], printed[0][0]))
        own = '; '.join('`%s` (%s)' % v for v in row.get('ours_printed', ()))
        if name == 'helic2_drs':
            goal = [next(x for x in r['steps'] if x['line'].startswith('run '))]
        elif name.startswith('helic2_cui'):     # the whole session at the program's prompt
            goal = r['steps'][[x['line'] for x in r['steps']].index('main: main.'):]
        else:
            goal = r['steps'][-1:]
        out.append('| %s | %s | %s | %d | %s%s | %s | %s | %s | %.1f s |' % (
            name, row['no'], row['fidelity'], r['n'], o, '' if first == '-' else ': ' + cell(first[:150]), cell(shown),
            cell(own), format(sum(sum(x['reductions']) for x in goal), ','), sum(x['secs'] for x in goal)))
    out += ['', '## Notes', '']
    out += ['- **%s** (%s): %s.' % (n, r['doc'], r['note'].rstrip('.')) for n, r in ROWS.items() if r.get('note')]
    out += ['', '## No PIMOS half held', '']
    out += ['- **%d %s.** %s' % (k, v[0], v[1]) for k, v in sorted(ABSENT.items())]
    return '\n'.join(out) + '\n'


def check():
    results = load()
    bad = oracle_misses() + pin_misses(results)
    with open(PAGE) as f:
        if f.read() != page(results):
            bad.append('docs/ifs_uncovered.md is not what --markdown writes')
    ok, lines = injections(results) if not bad else (False, [])
    for x in lines + ['  ' + b for b in bad]:
        print(x)
    print('ifs_uncovered check: %s' % ('PASS (%d rows, %d printed values)' % (
        len(ROWS), sum(len(r.get('printed', ())) for r in ROWS.values())) if ok and not bad else 'FAIL'))
    return 0 if ok and not bad else 1


def main(argv):
    if argv[:1] == ['--one']:
        run_row(argv[1], argv[2], int(argv[3]) if len(argv) > 3 else None)
        import pe_native
        pe_native._close()
        return 0
    if argv[:1] == ['--run'] and len(argv) > 1:
        return run(argv[1:])
    if argv[:1] == ['--summary'] and len(argv) > 1:
        return summary(argv[1:])
    if argv == ['--check']:
        return check()
    if argv == ['--markdown']:
        text = page(load())
        with open(PAGE, 'w') as f:
            f.write(text)
        return 0
    if argv == ['--list']:
        for name, row in ROWS.items():
            print('%-20s %-7s %-14s %s' % (name, row['no'], row['fidelity'], row['doc']))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
