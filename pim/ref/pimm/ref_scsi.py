#!/usr/bin/env python3
"""The IPL's own file service, run on the reference model: PROTOTYPE.

    python3 ref/pimm/ref_scsi.py            every part but the real list
    python3 ref/pimm/ref_scsi.py --wire     and the first exchanges, in hex
    python3 ref/pimm/ref_scsi.py --real N   the held pimos.ipl, N commands

REFERENCE MODEL ONLY: there is no Bluespec side, no script, no
lockstep (lockstep_scsi.py --reference plays these parts as scripts,
ready for the core; the built-ins themselves are in lockstep there).  pimm.Machine is driven directly (not driver.Script: no
bench answer is needed any more, the IPL's requests are answered by
the device model ref/pimm/fep.py behind the built-ins scsi_init and
scsi_command).

What is run is the body of ipl:boot0/0 (asm/kl1decomp.py ipl; the
goals in the order its object code makes them, asm/kbndis.py ipl
boot0/0) without top:go/4:

    close(Close),
    ipl_loader:load(Files, OpenReqs, Close, Loaded),
    ipl_files(FileReq, "pimos:pimos.ipl", OpenReqs, Files),
    ipl_scsi:scsi(Fep, GeneralTail, FileReq, ScsiEnd),
    scsi_fep_module:create(0, 0, 7, 0, 1, 0, normal(Fep)),
    make_boot_info(BootInfo)

OURS, in place of top:go(Loaded, BootInfo, GeneralTail, ScsiEnd):
GeneralTail = 0 before anything runs (top:go/4's first body goal is
"C = 0"); nothing else of it (it starts a shoen).  boot/0's own shoen
is not there either: no priorities (load_files' @priority is dropped
as before), no exceptions.

Parts (all with a made-up pimos.ipl of OURS, the paths as the held
list spells them, >sys>csp>PIMOS.DIR>NAME):
  one file     pimm_patch_hash360E.sav.  Checked: the first commands
               on the bus against docs/binary_reverse_engineering.md
               1.3 (TEST UNIT READY, the 72-byte SEND of read_open,
               the RECEIVE and its 16-byte answer, the 24-byte getb),
               byte for byte; the requests of each device in order;
               Files; the console; Loaded = abnormal(["Undefined
               Module Found", "pool_usage"]), what lockstep_link.py
               gets with the test standing in for the file service;
               ScsiEnd = 0; Close = []; BootInfo; every device closed;
               no goal left waiting; the commands and heap cells
               pinned.
  two files    pimm_patch_hash360E.sav and pimm_patch_fepsv360E.sav
               (14,142 bytes: more than 7,936, so two replies).
               Loaded names fep_filter, as the bench-served loader
               does for that file (run once by hand through
               lockstep_link.one; not part of this test).
  characters   the same two, the device taking getb's 7936 as 16-bit
               characters (one reply of 14,142 bytes).  Same answer.
  late         the same two, the device refusing every RECEIVE once:
               the built-in's "not finished yet" path, completed by
               Machine.scsi_poll when the machine has run dry.  In
               every other part no command ever waits.
  odd          one file, 1001 bytes a getb.  Loaded =
               abnormal("internal error while reading unloaded
               file"): each reply is widened to 16 bits on its own
               and an odd one gets a zero byte at its end.
  small buffer one file, scsi_init reporting 512 bytes: the 2,604-byte
               reply is cut into continued packets (flag 1).  The IPL
               takes the first and STOPS: it issues no RECEIVE for
               the rest (scsi_fep_module:receive_packet2_1/9 goes
               back to the same request list).  Pinned as observed:
               Loaded unbound, one packet left in the device.

FOUND (docs/binary_reverse_engineering.md 1.4 "Run" has the detail):
the bytes 1.3 derived are right; the IPL does not determine the unit
of 7936 (the kernel source counts bytes, so that is the default
here); a getb reply must be an even number of bytes; a reply must
fit one packet; the loader asks twice more after end of data.

Observed fault injections, 2026-11-23, each into a COPY of this
directory (the tree itself was not edited):
  fep.py: a reply string's length word little-endian
        a reduction FAILS in builtin_utility:substring/5 (the run
        raises pimm.Fail) on the first reply with a string
  fep.py: a reply always carries device id 0
        every part: Loaded unbound, device 1 left open, 11 commands
  fep.py: TEST UNIT READY answered with status 2
        the IPL sends REQUEST SENSE (CDB 0300000008, 8 bytes in),
        which the device refuses (FepError)
  pimm.py scsi_do: Data is the bytes received, not the whole buffer
        Unimplemented at the next RECEIVE (length over the buffer)
  pimm.py change_element_size: 8 to 16 with the low byte first
        the path of the first .sav open is not JIS (this bench's
        KeyError)
  pimm.py scsi_do: TransferredLength is the buffer's length
        caught ONLY by the pinned heap cells (458,899 for 388,311 in
        "one file", under the merger timing before 2026-11-24); Files
        and Loaded are the same.  The IPL cuts a
        reply by its own length words
  pimm.py: a merger input bound to a vector refused (as before)
        Unimplemented in the first part: the path is run
  pimm.py: string_operation not waiting for its vector's element
        Unimplemented (an unbound element reaches the operation)
  pimm.py: read_eagerly stopping when a variable is noted
        it stops in the first part: `alternatively` is met with a
        variable noted, where `otherwise` would suspend
  pimm.py: not_equal as equal
        every part: 5 commands, only the list opened, Loaded unbound
  pimm.py: b_modulo one too many
        the device refuses the first SEND (66 bytes for 64)
  pimm.py: b_string's length one too many
        Unimplemented (string_operation's bounds)
  pimm.py: enqueue_goal_to_processor refusing processor 0;
           put_reused_structure without the long vector's descriptor
        Unimplemented at once, both
NOT caught:
  - fep.py padding a reply's string to 2 bytes, not 4, and pimm.py
    b_divide one too many (four are run): both only place what
    follows a string, and the string is the last thing in every
    reply the IPL gets here;
  - scsi_command not waiting for its vector's elements: they were
    bound every time (the wait is NOT run).
Not run at all: wait_vector_1.

Also checked, with no machine (event_list, 2026-11-24): fep.py's
scripted events, OURS: the login, then each typed line (Fep(lines=..),
longrun_ipl.py --type) answers the next held getl (110) of a window
with [1, the line in JIS], in order; nothing is answered while the
login is the next event or after the script.  Observed injections into
fep.py (backed up, restored, compared byte for byte):
  the lines taken in reverse order
        the script check fails, and the answers swap: 'shutdown'
        gets '#y#e#s', 'yes' gets '#s#h#u#t#d#o#w#n'
  a newline (0x000A) appended to each answer
        both answers differ, by the trailing 00 0A
Not run: top:go/4 and the shoens; an open that fails; a read error;
abort (70); attention (status 3); a message the IPL sends in more
than one packet; REQUEST SENSE; more than one processor.
"""
import os
import struct
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', '..', 'asm'))
import pimm  # noqa: E402

import fep as fepm  # noqa: E402
import lockstep_cons as cons  # noqa: E402
import lockstep_file as lfile  # noqa: E402
import lockstep_ipll as ipll  # noqa: E402
import lockstep_link as link  # noqa: E402

LIST = 'pimos:pimos.ipl'
DIR = '>sys>csp>PIMOS.DIR>'
HASH, FEPSV = 'pimm_patch_hash360E.sav', 'pimm_patch_fepsv360E.sav'

# docs/binary_reverse_engineering.md 1.3, items 7 and 8, as the
# document derived them before anything was run
DOC = dict(
    tur='0000000000',
    open_cdb='0a00000048',
    open=('00000000 00000000 000000c9 00000004 00000000 ffffffff ffffffff 0000001e '
          '00000000 00000000 2370 2369 236d 236f 2373 2127 2370 2369 236d 236f 2373 2125 '
          '2369 2370 236c 0000'),
    receive_cdb='0820%06x' % fepm.Fep.MAX_BUFFER,
    open_reply='00000000 00000000 00000001 00000000',
    getb_cdb='0a00000018',
    getb='00000000 00000000 000000d2 00000001 ffffffff 00001f00')

# (label, files, device options)
PARTS = [('one file', [HASH], {}),
         ('two files', [HASH, FEPSV], {}),
         ('characters', [HASH, FEPSV], dict(getb_unit=2)),
         ('late', [HASH, FEPSV], dict(lag=True)),
         ('odd', [HASH], dict(getb_bytes=1001)),
         ('small buffer', [HASH], dict(max_buffer=512))]
# part "odd", as observed 2026-11-23: the loader's answer
ODD = ('abnormal', (8, [ord(c) for c in 'internal error while reading unloaded file']))
# pinned, as observed 2026-11-24: (commands on the bus, heap cells).
# Re-pinned for the merger timing change (2026-11-24, docs/
# pimm_semantics.md merge: a woken merge_in runs before other goals);
# the heap moved (388,311 684,498 664,477 684,648 218,326 35,968
# before), the commands did not, and every part's wire and FEP
# messages are identical before and after (compared by hash).
# Re-pinned for the merger replacement (2026-12-01, owner decision
# "Replace": pimm.py's merger the firmware's, docs/pimm_semantics.md
# merge): no goal of merge_in on each input (a five-cell record and a
# cell {MGHOK, R} instead, the merger acting inside the unification), so
# the heap moved (388,339 686,310 666,351 686,718 218,229 35,849
# before), the commands did not, and every part's wire, FEP messages and
# Loaded are identical before and after (sha1 of each, compared against
# aa01f938's pimm.py).
# Re-pinned for the U3e fifteenth step (2026-12-03): pimm.py's
# write_variable takes the firmware's layout (a separate variable cell per
# element written), so the heap grew (387,646 682,221 662,275 682,383
# 217,748 35,598 before); the wire counts did not.
# Re-pinned for the F1 close (2026-12-05): pimm.py's put_list and
# put_reused_structure of a list give MRB off (the held 31d0), so a merger
# reuses an unshared cons and the heap shrank (389,692 694,415 674,429
# 694,577 218,762 35,902 before); the wire counts did not.
PINNED = {'one file': (19, 389340), 'two files': (31, 691936), 'characters': (29, 671966),
          'late': (31, 692098), 'odd': (21, 218513), 'small buffer': (13, 35801)}


FILES = {}          # the .sav files read so far, by path


class Console(list):
    """A trace that keeps what the console is given and nothing else."""

    def append(self, line):
        if line[0] in 'CS':
            list.append(self, line)


def words_bytes(words):
    return struct.pack('>%dH' % len(words), *words)


def listing(files):
    """A pimos.ipl of ours: a full path a line."""
    out = []
    for f in files:
        out += cons.jis(DIR + f) + [10]
    return words_bytes(out)


def unresolved(files):
    """The modules the files name and do not hold: lockstep_link's
    reading (the modules called) and those named as a module constant
    (asm/unlsav.py's 'module' entries, which lockstep_link.unresolved
    does not count: pimm_patch_fepsv360E.sav names fep_filter so)."""
    have, want = set(), list(link.unresolved(files))
    for f in files:
        have |= {m['name'] for m in link.modc.modules(f)}
    for f in files:
        for a in link.gca.areas(f):
            for top in a[3]:
                if top[0] == 'module' and top[1][1] not in have:
                    want.append(top[1][1].replace('2', '_'))
    return want


def boot(list_bytes, steps=200000000, **device):
    """Run boot0's body (see the header).  Returns the machine, its
    variables by name, the names the device was asked to open."""
    m = pimm.Machine()
    m.tr = Console()
    im = m.im
    names = {name: n for n, name in im.sym.items()}
    opened = []

    def open_file(path):
        name = cons.ascii_of(struct.unpack('>%dH' % (len(path) // 2), path))
        opened.append(name)
        if name == LIST:
            return list_bytes
        if name.startswith(DIR):
            if name not in FILES:
                FILES[name] = words_bytes(lfile.file_words(name[len(DIR):]))
            return FILES[name]
        return None
    m.fep = fepm.Fep(open_file, **device)
    v = {k: m.new_var() for k in ('Fep', 'GeneralTail', 'FileReq', 'ScsiEnd', 'OpenReqs',
                                  'Files', 'Close', 'Loaded', 'BootInfo')}
    P = lambda mod, p: pimm.predicate(im, mod, p)       # noqa: E731
    I = lambda n: (pimm.INT, n)                          # noqa: E731
    m.unify(v['GeneralTail'], I(0))                      # for top:go/4: ours
    m.spawn(P('ipl', 'close/1'), [v['Close']])
    m.spawn(P('ipl_loader', 'load/4'), [v['Files'], v['OpenReqs'], v['Close'], v['Loaded']])
    m.spawn(P('ipl', 'ipl_files/4'), [v['FileReq'], m.make_string(16, cons.jis(LIST)),
                                      v['OpenReqs'], v['Files']])
    m.spawn(P('ipl_scsi', 'scsi/4'), [v['Fep'], v['GeneralTail'], v['FileReq'], v['ScsiEnd']])
    w, a = m.vnew(2)
    m.mem[a] = (pimm.ATOM, names['normal'])
    m.mem[a + 1] = v['Fep']
    m.spawn(P('scsi_fep_module', 'create/7'), [I(0), I(0), I(7), I(0), I(1), I(0), w])
    m.spawn(P('ipl', 'make_boot_info/1'), [v['BootInfo']])
    t = time.time()
    m.polls = 0
    while True:
        try:
            m.run(limit=steps)
        except pimm.Suspend:
            pass
        # the machine has nothing to run: has the device anything for
        # a command that waits?
        if not m.scsi_poll():
            break
        m.polls += 1
    m.seconds = time.time() - t
    return m, v, opened


def check(label, files, device, m, v, opened):
    bad = []
    f = m.fep
    T = lambda k: None if m.unbound(m.deref(v[k])) else m.term(v[k])   # noqa: E731
    paths = [DIR + x for x in files]
    if opened != [LIST] + paths:
        bad.append(('opened', opened))
    if T('Files') != [(16, cons.jis(p)) for p in paths]:
        bad.append(('Files', T('Files')))
    loaded = T('Loaded')
    if label == 'small buffer':
        # the IPL stops: see the header
        last = f.wire[-1]
        if not (loaded is None and len(f.replies) == 1 and last[0] == 'RECEIVE'
                and last[3][4:8] == b'\0\0\0\1' and len(last[3]) == 512 and m.nsusp
                and PINNED[label] == (len(f.wire), m.hp - m.load - pimm.HEAP)):
            bad.append(('stopped', loaded, len(f.replies), last[0], m.nsusp, len(f.wire),
                        m.hp - m.load - pimm.HEAP))
        return bad
    if label == 'odd':
        if loaded != ODD:
            bad.append(('Loaded', str(loaded)[:200]))
    else:
        msg = (8, [ord(c) for c in 'Undefined Module Found'])
        missing = [(16, cons.jis(n)) for n in unresolved(files)]
        if not (isinstance(loaded, tuple) and loaded[0] == 'abnormal' and len(loaded[1]) == 2
                and loaded[1][0] == msg and loaded[1][1] in missing):
            bad.append(('Loaded', str(loaded)[:200]))
        got = cons.console(m.tr)
        if got != ['IPL loading'] + paths + ['Link Modules ...']:
            bad.append(('console', got))
    if T('ScsiEnd') != 0 or T('Close') != []:
        bad.append(('ScsiEnd, Close', T('ScsiEnd'), T('Close')))
    info = [0, 0, 7, 0, 1] + [0] * 11 + [len(LIST)] + cons.jis(LIST)
    if T('BootInfo') != (16, info):
        bad.append(('BootInfo', T('BootInfo')))
    if f.files or f.replies or f.partial or m.scsi_waiting:
        bad.append(('device left', sorted(f.files), len(f.replies), len(m.scsi_waiting)))
    if m.nsusp:
        bad.append(('%d goals left waiting' % m.nsusp,))
    # the requests, per device: open, getb to the end of data, close
    for dev in range(len(files) + 1):
        seq = [(d, msg[0]) for d, i, msg in f.messages if i == dev]
        n = sum(1 for d, c in seq if (d, c) == ('>', fepm.GETB))
        want = [('>', fepm.READ_OPEN), ('<', fepm.NORMAL)]
        # the list is asked for once more after the end of data, a
        # .sav file twice more (observed: the loader asks again)
        ends = 1 if dev == 0 else 2
        want += [('>', fepm.GETB), ('<', fepm.NORMAL)] * (n - ends)
        want += [('>', fepm.GETB), ('<', fepm.EOD)] * ends
        want += [('>', fepm.CLOSE), ('<', fepm.NORMAL)]
        if seq != want and label != 'odd':
            bad.append(('device %d' % dev, seq))
    getb = [msg for d, i, msg in f.messages if d == '>' and msg[0] == fepm.GETB]
    if any(msg != [fepm.GETB, 7936] for msg in getb):
        bad.append(('getb', getb[:3]))
    if label == 'one file':
        bad += against_document(f.wire)
    if (label == 'late') != bool(m.polls) or (label == 'late') != bool(m.scsi_deferred):
        bad.append(('commands that waited', m.scsi_deferred, m.polls))
    got = (len(f.wire), m.hp - m.load - pimm.HEAP)
    if PINNED.get(label) != got:
        bad.append(('counts', got))
    return bad


def against_document(wire):
    """The first four commands on the bus against 1.3."""
    H = lambda t: bytes.fromhex(t.replace(' ', ''))     # noqa: E731
    want = [('TEST UNIT READY', H(DOC['tur']), b'', b''),
            ('SEND', H(DOC['open_cdb']), H(DOC['open']), b''),
            ('RECEIVE', H(DOC['receive_cdb']), b'', H(DOC['open_reply'])),
            ('SEND', H(DOC['getb_cdb']), H(DOC['getb']), b'')]
    if len(wire) < len(want):
        return [('the bus: %d commands' % len(wire),)]
    return [('the bus, command %d' % i, w[0], w[1].hex(), fepm.hexdump(w[2] + w[3]))
            for i, (w, x) in enumerate(zip(wire, want)) if w != x]


def show_wire(wire, n):
    for name, cdb, out, back in wire[:n]:
        data = out or back
        print('  %-15s CDB %s  %d bytes %s' % (name, cdb.hex(), len(data),
                                                 'out' if out else 'in' if back else ''))
        for i in range(0, min(len(data), 128), 32):
            print('      ' + fepm.hexdump(data[i:i + 32]))
        if len(data) > 128:
            print('      ...')


def text(t):
    """A term for a message: strings as text."""
    if isinstance(t, tuple) and len(t) == 2 and t[0] in (8, 16) and isinstance(t[1], list):
        return '"%s"' % (''.join(map(chr, t[1])) if t[0] == 8 else cons.ascii_of(t[1]))
    if isinstance(t, tuple):
        return '%s(%s)' % (t[0], ', '.join(text(x) for x in t[1:]))
    if isinstance(t, list):
        return '[%s]' % ', '.join(text(x) for x in t)
    return '(unbound)' if t is None else str(t)


def real(limit):
    """The held pimos.ipl, until the device has taken `limit` commands."""
    words = ipll.list_words()
    m, v, opened = boot(words_bytes(words), limit=limit)
    f = m.fep
    print('the held pimos.ipl, %d commands: opened %r' % (len(f.wire), opened))
    files = None if m.unbound(m.deref(v['Files'])) else m.term(v['Files'])
    print('  Files: %d names, the held list has %d: %s'
          % (len(files or []), len(ipll.by_hand(words)),
             files == [(16, list(x)) for x in ipll.by_hand(words)]))
    print('  console %r' % (cons.console(m.tr),))
    per = {}
    for d, i, msg in f.messages:
        if d == '<' and msg[0] == fepm.NORMAL and len(msg) == 2:
            per[i] = per.get(i, 0) + len(msg[1])
    print('  bytes given per device %r' % (per,))
    print('  heap %d cells, %d instructions, %.0f s' % (m.hp - m.load - pimm.HEAP, m.steps,
                                                       m.seconds))
    return 0


def event_list():
    """fep.py's scripted events (OURS): the login, then each typed line
    answers the next held getl (110) of a window, in order, with
    [1, the line in JIS] (bios/fep_module/win_dvc.kl1:307-312: the
    reply {DevID, Status, Line}).  A getl is not answered while the
    login is the next event, nor when the script is empty.  Device
    28 as in the run (binary_reverse_engineering.md 1.4)."""
    bad = []
    f = fepm.Fep(lambda path: None, lines=('shutdown', 'yes'))
    if f.script != [('login', fepm.LOGIN), ('getl', 'shutdown'), ('getl', 'yes')]:
        bad.append(('script', f.script))
    if f.request(28, [fepm.CREATE_WINDOW, b'', b'', b'']) != [fepm.NORMAL]:
        bad.append(('create_window',))
    if f.request(28, [fepm.GETL]) is not None:
        bad.append(('getl not held',))
    if f.idle():
        bad.append(('a getl answered before the login',))
    f.script.pop(0)                     # as if the login had been answered
    for line in ('shutdown', 'yes'):
        if not f.idle() or f.messages[-1] != ('<', 28, [fepm.NORMAL, fepm.jis(line)]):
            bad.append(('answer', line, f.messages[-1:]))
        if f.request(28, [fepm.GETL]) is not None:
            bad.append(('getl not held again',))
    if f.idle():
        bad.append(('answered after the script ended',))
    return bad


def shutdown_window():
    """fep.py's answers for shutdown_body's third branch (OURS,
    binary_reverse_engineering.md 1.4; server/user/shutdown_b.kl1:39-53,
    71-73): 601 of pimos_standard_io_window, 620 io(104), io(130),
    io(141), io(111) answered [1, ""], io(110) held and answered by
    the next typed line; then PIMOS's end: 60 on the file append-opened
    answered [1], {-1, 80} noted with no reply.  The messages as the
    run sends them (device 34, the syslog's 16).

    Observed faults, 2026-11-24, each in a copy of fep.py's source
    loaded in place of it (the file untouched): 110 answered at once
    -> '110 not held', '110 answer'; 111 not logged -> '111 not
    logged'; 80, the 60 on the appended file, the 601 each refused ->
    FepError raised (ref_scsi.py stops with it)."""
    bad = []
    f = fepm.Fep(lambda path: None, lines=('yes',))
    f.script.pop(0)                     # as if the login had been answered
    win = fepm.jis(fepm.STD_WINDOW)
    if f.request(34, [fepm.CREATE_STRING_IO, b'', fepm.jis('pmpsi'), b'', win]) != [fepm.NORMAL]:
        bad.append(('601',))
    for code, data in ((104, bytes.fromhex('0144014800280006')), (130, fepm.jis('SHUTDOWN')),
                       (141, b''), (111, fepm.jis('Really(yes/no)?'))):
        if f.request(34, [fepm.IO, code, data]) != [fepm.NORMAL, b'']:
            bad.append(('620', code))
    if f.log[-1:] != [(34, 'Really(yes/no)?')]:
        bad.append(('111 not logged', f.log[-1:]))
    if f.request(34, [fepm.IO, 110, b'']) is not None:
        bad.append(('110 not held',))
    if not f.idle() or f.messages[-1] != ('<', 34, [fepm.NORMAL, fepm.jis('yes')]):
        bad.append(('110 answer', f.messages[-1:]))
    if f.request(16, [fepm.APPEND_OPEN, b'', 0, 0, fepm.jis('pimos:pimos.syslog')]) \
            != [fepm.NORMAL] or f.request(16, [fepm.CLOSE]) != [fepm.NORMAL]:
        bad.append(('60 on the file appended',))
    if f.request(-1, [fepm.TERMINATE]) is not None or not f.terminated:
        bad.append(('80',))
    return bad


def jis_table():
    """fep.py's text code against PIMOS's own ASCII-to-JIS table
    (server/telnet/code_cv.kl1 table_ascii_to_jis/2, read from
    pimos.tar.Z): every printable ASCII character (32-126) the same
    two bytes both ways, 95 of them; and the window commands of the
    listener's window, 126 reshape_by_mouse answered {Id, 1}
    (bios/fep_module/win_dvc.kl1:357-363).

    Observed injection (2026-11-24): fep.py's '~' set to 0x31 and 126
    taken out of WINDOW_ANSWERED; this check then gave exactly
    [('jis', '~', b'!1', b'!A'), ('126', 'device 34: request [126]')]
    and nothing else; fep.py restored from a copy, clean again."""
    import io
    import re
    import subprocess
    import tarfile
    tar = os.path.join(HERE, '..', '..', 'docs', 'nonlocal', 'pimos.tar.Z')
    raw = subprocess.run(['gzip', '-dc', tar], stdout=subprocess.PIPE, check=True).stdout
    with tarfile.open(fileobj=io.BytesIO(raw)) as tf:
        for e in tf.getmembers():
            if e.name.endswith('src/server/telnet/code_cv.kl1'):
                text = tf.extractfile(e).read().decode('latin1')
    table = {int(n): bytes.fromhex(j) for n, j in re.findall(
        r'^table_ascii_to_jis\((\d+),Jis\):- true \| Jis=16#"([0-9A-Fa-f]{4})"', text, re.M)}
    bad = []
    printable = [n for n in range(32, 127)]
    if sorted(n for n in table if 32 <= n < 127) != printable:
        bad.append(('code_cv.kl1 rows', len(table)))
    for n in printable:
        ch = chr(n)
        try:
            got = fepm.jis(ch)
        except KeyError:
            got = None
        if got != table.get(n) or fepm.unjis(table.get(n, b'')) != ch:
            bad.append(('jis', ch, got, table.get(n)))
    f = fepm.Fep(None)
    try:
        if f.request(34, [fepm.CREATE_WINDOW, b'', fepm.jis('pmpsi'), b'']) != [fepm.NORMAL] \
                or f.request(34, [126]) != [fepm.NORMAL]:
            bad.append(('126',))
    except fepm.FepError as e:
        bad.append(('126', str(e)))
    # 124 set_position(X, Y) then 120 set_size, GDCC's window placed at
    # (0, 0) and sized by the mouse (2026-11-30): {Id, 1} each, the
    # position kept; a 124 without its Y refused
    try:
        if f.request(34, [fepm.SET_POSITION, 0, 0]) != [fepm.NORMAL] \
                or f.request(34, [fepm.SET_SIZE]) != [fepm.NORMAL] or f.placed != {34: (0, 0)}:
            bad.append(('124 120',))
    except (fepm.FepError, AttributeError) as e:
        bad.append(('124 120', str(e)))
    try:
        f.request(34, [fepm.SET_POSITION, 0])
        bad.append(('124 of one argument answered',))
    except fepm.FepError:
        pass
    except Exception as e:      # noqa: BLE001 (an injection's crash, reported)
        bad.append(('124 of one argument', type(e).__name__))
    return bad


def pmeter():
    """rmonitor's meter, the PSI program paragraph##performance_meter
    (fep.py PMETER, 2026-11-30): its class's execute/4 read from the
    held ESP source (pimos.tar.Z src_util/pmeter/rmonitor.esp, class
    performance_meter): the commands it takes (3, 1, 2 and a catch-all)
    and that each clause's FromFEP is "" (or "abnormal" only where the
    screen is too small, which the stand-in takes not to be so, OURS).
    Then 601 of the name is accepted, io 3, 1 and 2 (in r_monitor:
    p_meter0/7's order, debugger/paragraph/processor/rmonitor.kl1
    25-45, 264-268) and another command answered [1, ""], the draws
    counted, and the device closed by 60.  (fep.py alone; with a PSI the
    held class itself answers the same bytes and draws:
    psi/test_pmeter.py, 2026-12-18.)

    Observed injection (2026-11-30): PMETER taken out of 601's names
    in fep.py; this check then gave exactly [('601', "device 52:
    create_string_io of 'paragraph##performance_meter'")] and nothing
    else; fep.py restored from a copy (cmp clean)."""
    import io
    import re
    import subprocess
    import tarfile
    bad = []
    tar = os.path.join(HERE, '..', '..', 'docs', 'nonlocal', 'pimos.tar.Z')
    raw = subprocess.run(['gzip', '-dc', tar], stdout=subprocess.PIPE, check=True).stdout
    text = None
    with tarfile.open(fileobj=io.BytesIO(raw)) as tf:
        for e in tf.getmembers():
            if e.name.endswith('src_util/pmeter/rmonitor.esp'):
                text = tf.extractfile(e).read().decode('latin1')
    if text is None or 'class performance_meter has' not in text \
            or 'pimfep##as_pimos_string_io_device' not in text:
        return [('rmonitor.esp: class performance_meter not found',)]
    cmds = re.findall(r'^execute\((\w+), String, O, FromFEP\)', text, re.M)
    if cmds != ['3', '1', '2', '_']:
        bad.append(('execute/4 commands', cmds))
    answers = set(re.findall(r'FromFEP = string#"(\w*)"', text))
    if answers != {'', 'abnormal'}:
        bad.append(('FromFEP answers', sorted(answers)))
    f = fepm.Fep(None)
    try:
        if f.request(52, [fepm.CREATE_STRING_IO, b'', fepm.jis('pmpsi'), b'',
                          fepm.jis(fepm.PMETER)]) != [fepm.NORMAL]:
            bad.append(('601',))
        for code, data in ((3, bytes(2)), (1, bytes.fromhex('00010001000a006f0001')),
                           (2, bytes(4)), (2, bytes(4)), (7, b'')):
            if f.request(52, [fepm.IO, code, data]) != [fepm.NORMAL, b'']:
                bad.append(('620', code))
        if getattr(f, 'meter_draws', None) != 2:
            bad.append(('draws', getattr(f, 'meter_draws', None)))
        if f.request(52, [fepm.CLOSE]) != [fepm.NORMAL]:
            bad.append(('60',))
    except fepm.FepError as e:
        bad.append(('601', str(e)))
    return bad


def main(argv):
    if '--real' in argv:
        return real(int(argv[argv.index('--real') + 1]))
    bad = [('event list',) + x for x in event_list()]
    bad += [('shutdown window',) + x for x in shutdown_window()]
    bad += [('jis table',) + x for x in jis_table()]
    bad += [('performance meter',) + x for x in pmeter()]
    for label, files, device in PARTS:
        m, v, opened = boot(listing(files), **device)
        b = check(label, files, device, m, v, opened)
        bad += [(label,) + x for x in b]
        loaded = text(m.term(v['Loaded']))
        print('%-12s %3d commands, %d getb, %8d heap cells, %8d instructions, %4.1f s, '
              'Loaded = %s'
              % (label, len(m.fep.wire),
                 sum(1 for d, i, x in m.fep.messages if d == '>' and x[0] == fepm.GETB),
                 m.hp - m.load - pimm.HEAP, m.steps, m.seconds, loaded))
        if '--wire' in argv and label == 'one file':
            show_wire(m.fep.wire, 12)
    if bad:
        print('ref scsi: FAIL %r' % (bad[:4],))
        return 1
    print("ref scsi: PASS (the body of ipl:boot0 without top:go, on the reference model "
          "alone: the IPL's own SCSI file service against ref/pimm/fep.py; the first "
          'commands on the bus are those of docs/binary_reverse_engineering.md 1.3, byte '
          'for byte; %d parts)' % len(PARTS))
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv))
