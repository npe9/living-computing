#!/usr/bin/env python3
"""What the held console processor sends the PE at and after `start`, and
what it does when the PE halts (u3e past "idle reached", 2026-12-06;
ref/pu/readme/u3e.md "U3e, F3 family (C): what the CSP sends after idle").

    python3 -I psi/csp_after_start.py           print every reading
    python3 -I psi/csp_after_start.py --check   compare with the pins: PASS / FAIL lines

RESULT.  The held boot (boot.init's `start(pimos,"20c")`) throws no goal.
The pseudo `start_pimos/2` @142 has three arms, keyed on the address (the
put_integer immediates 20c and 200, @142 and @15c):
  - 20c: system_start, then (read statically: the run stops before them)
    self put(pc, 200), get_pe(0, PE), PE put(pc, 20c), the local start/1 @f9 (one_of_pe, candidate_pe, start_pe, continue,
    and as its last call the CSP's wait loop pe_halt_wait_and_go/2).  No
    packet.  The PE runs from KL1-B 20c (u3e's START) with nothing queued
    by the CSP.  RUN: system_start's pe_state run(0), then (since
    simpos##process alive/1 is stood in, psi/standin/process.esp; the
    earlier stop there was that missing method, not unbuilt PE processes)
    a stop at pseudo_csp_pes_control @153, get_pe/3 sent to the pes slot,
    a monogyny_hash_index (not stood in).
  - 200: start_pimos_2/2 @1ea: parameter boot, fep, number_of_feps,
    number_of_pes, ipl_offset; the front end's throw_goal_and_read/6 (two
    packets: the boot goal, then a read of its first argument); the console
    line "Throw_goal & read Messages were thrown from FEP1 to PE0." with
    "(Number of FEPs = 1  Offset = 16'5c)"; then start/2 @22
    (check_ipl_offset @19b, system_start, and statically put(pc, Addr),
    start/1).  RUN after the held ipl/1 and init/1's control-stream sends
    @1e2-1ed (control_stream(), OURS order): both packets, the line,
    pe_state run(0), start/1 whole, and a stop in its last call, the CSP's
    wait: csp_stream_interface @127, stream_set get/2 (START_AT).
    Without ipl, check_ipl_offset asks "Abnormal start : IPL is not done
    yet !!!" (offset 0).
  - any other: "Abnormal start address : \\x ! continue (y/n) ?", and on
    y the 20c arm (@174-175).  RUN with 202: the prompt, then the
    answer is asked for and the run waits in stream_set get/2 (until
    KNOV, 2026-12-09, it refused at blt 81, now level/1).
So the goal packet goes out only with GO/PIMos 200, BEFORE the PE starts
at KL1-B 200.  While the PE is idle after 20c, the CSP sends nothing; it
sits in pe_halt_wait_and_go/2 (csp_stream_interface @113 -> $or$10/5
@3c5: on an interrupt, interrupt_processor and wait again; on control-C,
stop the PEs).
The real PIM/m clause (`csp_pe_control start_pimos/2` @f1) has the same
shape with no address arms: start_through/3, then throw_goal_and_read/5
(no number_of_pes; no held class defines the /5), write, put(mpcntset),
pe_halt_wait_and_go/2.

READINGS, each pinned by --check (also ARMS, the eight cells of the
arms, and PARAM_READERS: no held word reads bmadr (10 : 49) or stadr
(10 : 4b) in the 1a0 + N form that finds 204b's ihp and 20fc's dmfp):
1. ORDER (HELD listings, asm/ptfdump.py): the sends and local calls of
   each clause in code order.
2. HALT_KEYS (HELD): halt_check's keys.  Real `csp_halt_interrupt
   halt_check/4` @71f: 1000 trace_begin, 1001 synchronized_gc, 3000
   memory_1_bit_error (start), any other word cpu_halt (stop); its
   restart/2 @5c on stop: start_flag_off, stop_command/1, nothing sent.
   Pseudo `pseudo_csp_halt_interrupt halt_check/3` @2ca: 1000, 1001
   (start), else stop; reached from pe_halt_interrupt/5 @84's key 16.  How
   the pseudo's key 16 relates to the firmware's console request 80 at
   7ff8 is NOT decided (process_interrupt/4 not traced).
3. PACKETS (OBSERVED: held code on psi/kl0.py).  `pimos_front_end
   throw_goal_and_read/6` @b7 -> throw_goal/6 -> `kl1_message_handler
   throw_goal/7` @21d -> make_throw_goal_packet/7 @388 -> the output
   network handler's put/2; then read/3 -> read/4 @a2 -> a read packet.
   Run alone at ARGS (OURS values) and inside start(pimos, 200) (the
   parameters the held init and ipl leave: fep 7f, ipl_offset 5c).
   What the bytes show (positions OBSERVED by varying one argument; names
   INFERENCE):
     - byte 1 = boot (again at 41 and 62), byte 3 = 80 + fep (again at
       70); in the read packet boot at 1 and 4, 80 + fep at 9 and 13,
       bytes 6-7 change with fep;
     - bytes 15-18 = number_of_pes;
     - byte 39 = number_of_feps = the goal's argument count; each argument
       is 5 bytes {32, boot, 20, 00, id}, ids 1, 3, ..: 32 is EXREFo in
       asm/kbn.py's TAGS, so the arguments are variables the CSP exports
       (1-4 run; 0, 5, 6 fail);
     - byte 69 = ipl_offset, in the code part (bytes 60-71, from {26, 34}:
       26 is COD, 34 EXVALo in the same TAGS);
     - the read packet names export id 1: the CSP reads the goal's first
       argument back.
   The thrown goal has number_of_feps arguments; the IPL's entry ipl:boot
   (stadr e0001e81) has none.  Which code the code part names (ipl_offset
   5c is not a field of the image's header) is NOT decided.

4. PARAM_READERS_BASE_FIRST: the same pairs with the 1a0 word first.
   stadr (10 : 4b) is read at 2032-2033, execute_first_predicate (decode
   379, HELD name), which loads pc from it; dmfp at 40f2; bmadr none.
5. DELIVER (OBSERVED, run_deliver(), check_deliver()): the held
   pimscsi##pseudo_scsi_handler (pseudo_multi_psi's network_handler, made
   by create/8) send_to_PE/2 @43 -> send_packet/3 @11c -> pseudo_memory
   write_packet/3 @87 reads physical a1 (pmp_ncab) for PE 0's entry
   30000004 (start, limit, write ptr, read ptr; NET_INIT, written by
   init), writes each packet one byte a word (first | 100, last | 180) at
   the write pointer and moves it: 30001808..3000184f, then
   30001850..3000185e, pointer 3000185f.  Each send then refuses in the
   packet's log/1, after the delivery.  network_words(): the 97 words
   ref/pu/u3e_packet.py lays into the firmware.
   OURS / INFERENCE: physical a1, a2 and area 3 aliased onto PE 0's
   words (context 1; init writes them with blt 83, write_packet uses blt
   72/73); the recorded packets handed to send_to_PE/2 directly
   (pseudo_multi_psi's draining process, execute/4 @11f-12c, not run).
6. INIT (OBSERVED, run_init(), check_init(); F3 (C), the packet drained,
   2026-12-07): the held initialize alone writes 89 words of PE 0's
   memory (context 1).  Among them (10 : 0) = a0000000 := {0, 0}: peno,
   put by csp_sys_init $or$2/1 @3ae-3ba (one_of_pe/2, pe_number, put(peno,
   ..)), the PE's own number.  The firmware's network poll (035e-035f)
   and receive routine (46f4-46f5) read it: PE p's entry is [a1] + 4p.
   pe0_param_words() is what ref/pu/u3e_packet.py lays from it.  Also
   pinned: [a0] (pmp_pes) := 1, where u3_goals.PARAM_A0 was OURS 0 until F4's 33rd milestone (a
   FINDING: u3e passes with either, NOT discriminated); and b8 / b9
   (wpkbb / wpkbl, mreg/2 @3e4 / @3e8) NOT written -- START's 20aa reads
   [b8] (u3e_packet.py's START_NET note).  Since 2026-12-31 the whole
   image is pinned (INIT_IMAGE, init_image_words()) and ref/pu/f4_count.py
   lays it as the F4 start's base (the boot rows pmp_pes, peno, pecx /
   pecy and the network table closed).  The boot step `clear` writes
   nothing here: the pseudo main program holds no clear/1 (the send is
   refused; boot.init's clear_file is "(Don't care on Pseudo)").

OURS wiring (wire(), run_start()): the front end by its held create/2 and
the message handler by its held create/3; the output network handler is a
recorder (the held pseudo_mpsi_network_handler send_to_PE/2 @33 is not
run); the PE-state window's run/2 a recorder; the console's putf/3 takes
\\d and \\x (INFERENCE); the main program's fep slot := the front end.
"""
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'asm'))
import ptfdump as D  # noqa: E402

# (package, class, clause offset) -> the sends (selector name/arity) and
# local calls (@offset) in code order.  HELD listings.
ORDER = {
    ('pimmcsp', 'csp_pe_control', 0xf1): (
        'parameter/3', 'parameter/3', 'parameter/3', 'parameter/3', 'start_through/3',
        'throw_goal_and_read/5', 'write/2', 'put/3', 'pe_halt_wait_and_go/2'),
    ('pimmcsp', 'pseudo_csp_pes_control', 0x142): (
        'system_start/1', 'put/3', 'get_pe/3', 'put/3', '@f9', '@1ea',
        'putf/3', 'flash/1', 'getc/2', '@226', '@142'),
    ('pimmcsp', 'pseudo_csp_pes_control', 0xf9): (
        'one_of_pe/2', 'candidate_pe/2', 'start_pe/2', 'continue/1', 'pe_halt_wait_and_go/2'),
    ('pimmcsp', 'pseudo_csp_pes_control', 0x1ea): (
        'parameter/3', 'parameter/3', 'parameter/3', 'parameter/3', 'parameter/3',
        'throw_goal_and_read/6', 'write/2', 'start/2'),
    ('pimmcsp', 'pimos_front_end', 0xb7): ('throw_goal/6', 'read/3'),
    ('pimmcsp', 'kl1_message_handler', 0x21d): ('create/2', '@388', 'write_packet/2', 'put/2'),
    ('pimmcsp', 'csp_halt_interrupt', 0x5c): (
        '@37d', 'stop_command/1', '@37d', 'stop_command/1', '@37d', 'check_abort/2', '@37d',
        'system_netstart/1', 'restart/1'),
}
# The atoms that ORDER's parameter/3 sends read, in order (HELD).
PARAMS = {
    ('pimmcsp', 'csp_pe_control', 0xf1): ('boot', 'fep', 'number_of_feps', 'ipl_offset'),
    ('pimmcsp', 'pseudo_csp_pes_control', 0x1ea): ('boot', 'fep', 'number_of_feps',
                                                    'number_of_pes', 'ipl_offset'),
}
# halt_check's integer keys and the atoms its arms answer (HELD).
HALT_KEYS = {
    ('pimmcsp', 'csp_halt_interrupt', 0x71f): ((0x1000, 0x1001, 0x3000),
                                               ('start', 'start', 'start', 'stop')),
    ('pimmcsp', 'pseudo_csp_halt_interrupt', 0x2ca): ((0x1000, 0x1001), ('start', 'start', 'stop')),
}
# Which classes define throw_goal_and_read (any arity), in the five packages.
DEFINERS = {'throw_goal_and_read/6': ('pimmcsp##pimos_front_end',)}

_CLASSES = {}


def klass(pkg, name):
    if pkg not in _CLASSES:
        _CLASSES[pkg] = {c['id'].split('##')[1]: c for c in D.parse(pkg)[2]}
    c = _CLASSES[pkg][name]
    cs = D.cells(c)[0]
    return c, cs, D.preds(c, cs)


def clause(pkg, name, off):
    """The cells of the predicate whose code starts at OFF (to the next
    predicate's head)."""
    c, cs, ps = klass(pkg, name)
    offs = sorted(p[0] for p in ps)
    if off not in offs:
        raise KeyError('%s %s: no predicate at @%x' % (pkg, name, off))
    k = offs.index(off)
    hi = offs[k + 1] - 4 if k + 1 < len(offs) else D.cells(c)[3]
    return c, [x for x in cs if off <= x[0] < hi]


def order(pkg, name, off):
    """Sends and local calls (pmi 60/61/62) in code order."""
    c, cells = clause(pkg, name, off)
    out = []
    for n, t, lo, v in cells:
        if t == 0x01 and lo:
            out.append('%s/%d' % (D.sym(c, v), lo))
        elif t == 0x20 and v >> 24 in (0x60, 0x61, 0x62):
            s16 = v & 0xffff
            s16 = s16 - 0x10000 if s16 & 0x8000 else s16
            out.append('@%x' % (n + 2 + s16))
    return tuple(out)


def params(pkg, name, off):
    """The atoms put in r0 just before each parameter/3 send."""
    c, cells = clause(pkg, name, off)
    out, last = [], None
    for n, t, lo, v in cells:
        if t == 0x60 and lo == 0x80:
            last = D.sym(c, v)
        elif t == 0x01 and lo == 3 and D.sym(c, v) == 'parameter':
            out.append(last)
    return tuple(out)


def halt_keys(pkg, name, off):
    """(the integer keys of the clause's first switch, the start/stop atoms
    its arms unify, in order)."""
    c, cells = clause(pkg, name, off)
    keys = tuple(v for n, t, lo, v in cells if t == 0x00 and v >= 0x1000)
    ans = tuple(D.sym(c, v) for n, t, lo, v in cells
                if t == 0x60 and not lo & 0x80 and D.sym(c, v) in ('start', 'stop'))
    return keys, ans


def definers(sel):
    """Classes in the five packages whose predicates include SEL."""
    nm, ar = sel.split('/')
    out = []
    for pkg in ('pimmcsp', 'pimmutil', 'pimfep', 'pimscsi', 'mpsicspR'):
        for c in D.parse(pkg)[2]:
            cs = D.cells(c)[0]
            if any(p[3] == nm and p[4] == int(ar) for p in D.preds(c, cs)):
                out.append(c['id'])
    return tuple(sorted(out))


# ---- the packets (held code on kl0) ----

NETOUT = 'csp_after_start##netout'   # OURS: the output network handler's stand-in
# (fep, boot, number_of_feps, number_of_pes, ipl_offset): OURS values
ARGS = (0, 0, 1, 1, 0)
PACKETS = (
    '00 00 00 80 00 00 0f 7f ff ff ff 7e ff ff ff 00 00 00 01 ff ff ff ff 00 00 00 00 ff ff '
    'ff ff 00 00 00 05 00 00 00 00 01 32 00 20 00 01 00 00 00 00 00 00 00 00 00 00 00 00 00 '
    '00 00 26 34 00 20 00 00 00 00 00 00 80 00',
    '00 00 06 32 00 00 01 00 32 80 20 00 01 80 00',
)
# argument index -> (the value put instead of ARGS', the byte positions of
# each packet that change): OBSERVED.
VARY = {
    0: (0x63, ((3, 70), (6, 7, 9, 13))),     # fep: 80 + fep
    1: (0x63, ((1, 41, 62), (1, 4))),        # boot
    3: (0x63, ((18,), ())),                  # number_of_pes
    4: (0x63, ((69,), ())),                  # ipl_offset
}
NFEPS2 = ('02 32 00 20 00 01 32 00 20 00 03', 39)   # number_of_feps 2: two exports, ids 1, 3
NFEPS_FAIL = (0, 5, 6)                               # number_of_feps values that fail (1-4 run)


def wire(m, events):
    """OURS wiring shared by the runs: the output network handler's
    recorder, the PE-state window's run/2 recorder, and the console's
    putf/3 with \\d and \\x (decimal and hexadecimal: INFERENCE from the
    held texts "FEP\\d to PE\\d" and "Offset = 16'\\x"; psi/csp_machine.py's
    format_text refuses them, and is not changed here).  -> the held front
    end, its message handler made by the held create/3."""
    import kl0 as K
    import csp_impl as I
    import csp_machine as CM

    def netout_put(mm):
        events.append(('packet', K.resolve(mm.x[0])))
        return mm.proceed()

    def pe_state_run(mm):
        events.append(('pe_state run', K.resolve(mm.x[0])))
        return mm.proceed()

    def putf3(mm):
        b = CM._buffer(mm, 2)
        fmt = CM._text(mm, 0, 'putf/3 format')
        args = CM._args(mm.x[1])
        out, k = [], 0
        for tok in re.split(r'(\\[dx])', fmt):
            if tok in ('\\d', '\\x'):
                out.append(('%d' if tok == '\\d' else '%x') % K.resolve(args[k]))
                k += 1
            else:
                out.append(tok)
        CM._set_buffer_text(mm, b, CM._buffer_text(mm, b) + CM.format_text(''.join(out), args[k:]))
        return mm.proceed()
    m.models[(NETOUT, 'instance', 'put', 2)] = netout_put
    m.models[(CM.PE_STATE, 'instance', 'run', 2)] = pe_state_run
    m.models[('simpos##standard_io_buffer', 'instance', 'putf', 3)] = putf3
    fe = I.send(m, I.C('pimos_front_end'), 'create', [K.Var()])[0]
    I.send(m, I.C('kl1_message_handler'), 'create', [K.Var(), fe])
    I.send(m, fe, 'set_output_network_handler', [K.Instance(NETOUT, [])])
    return fe


def packet_bytes(m, p):
    import kl0 as K
    import csp_impl as I
    size = I.send(m, p, 'get_size', [K.Var()])[0]
    msg = K.deref(m.get_slot(p, 'message'))
    return [int(h, 16) for h in re.findall(r'<([0-9a-f]{4})>', repr(msg))][:size]


def run_throw(args=ARGS, max_steps=5000000):
    """The front end's throw_goal_and_read/6 alone.  -> (packets as byte
    lists, kl0 steps), or (None, outcome) if it does not succeed."""
    import kl0 as K
    import csp_impl as I
    m, _psi = I.machine(max_steps)
    events = []
    fe = wire(m, events)
    s0 = m.steps
    try:
        I.send(m, fe, 'throw_goal_and_read', list(args))
    except I.Stopped as e:
        return None, e.outcome
    return [packet_bytes(m, p) for k, p in events if k == 'packet'], m.steps - s0


def control_stream(m, main):
    """The held init/1's sends @1e2-1ed (pseudo_mpsi_csp_main_program),
    which csp_impl.build() does not run: the main program's packet stream
    (get_packet_stream/2), its mpc (get_mpc/2), and mpc
    set_control_stream/2.  pseudo_mpc candidate_pe/2 @15f puts
    {candidate_pe, ..} on that stream (without it: 'send put/2 to 0').
    OURS: only the sends are taken from init/1, after ipl (init/1 runs them
    before the boot commands); the steps between (initiate_fep_process/1,
    spawn_process/1, pe_power_on/1) are not run."""
    import kl0 as K
    import csp_impl as I
    ps = I.send(m, main, 'get_packet_stream', [K.Var()])[0]
    mpc = I.send(m, main, 'get_mpc', [K.Var()])[0]
    I.send(m, mpc, 'set_control_stream', [ps])
    return ps


def run_start(addr, ipl=True):
    """The held pseudo `start_pimos/2` (pseudo_csp_pes_control @142, the
    boot command start(pimos, ADDR)'s target, csp_boot_command start_pimos/1
    @2cd) on the main program's pes, after the held ipl/1 (psi/csp_ipl.py)
    when IPL.  OURS: the main program's slot fep := the held front end
    (wire()); the pseudo PE processes (psi/csp_pmp.py) are not built here.
    -> dict(outcome, events [(kind, value)], console lines added)."""
    import kl0 as K
    import csp_impl as I
    if ipl:
        import csp_ipl
        o = csp_ipl.run()
        if o['outcome'] != 'success':
            return dict(outcome='ipl: ' + o['outcome'], events=[], console=[])
        m, psi, main = o['m'], o['psi'], o['main']
    else:
        m, psi = I.machine(20000000)
        main = I.build(m)
    events = []
    m.set_slot(main, 'fep', wire(m, events))
    control_stream(m, main)
    pes = K.deref(m.get_slot(main, 'pes'))
    c0 = len(''.join(psi.console))
    try:
        I.send(m, pes, 'start_pimos', [addr])
        outcome, at = 'success', None
    except I.Stopped as e:
        outcome, at = e.outcome, where(m)
    ev = [(k, hexs(packet_bytes(m, v)) if k == 'packet' else v) for k, v in events]
    text = ''.join(psi.console)[c0:].replace('<000a>', '\n')
    return dict(outcome=outcome, events=ev, at=at, m=m, psi=psi, main=main, raw=events,
                console=[ln.strip() for ln in text.split('\n') if ln.strip()])


def where(m):
    """'class @offset' of the send kl0 refused (its pc), or None."""
    pc = m.pc
    if not isinstance(pc, tuple) or len(pc) < 2 or not isinstance(pc[1], int):
        return None
    return '%s @%x' % (getattr(pc[0], 'id', pc[0]), pc[1])


# start(pimos, ADDR) -> (the stop, events in order, console lines): OBSERVED.
# Until 2026-12-06 (second step) both arms stopped at pseudo_pe_process
# alive/1: a missing stand-in method (simpos##process alive/1, added), not
# unbuilt PE processes (csp_impl.build() runs create/8 since 2026-12-03).
# Since GRAPE's loopback (2026-12-10) stream_set get/2 is stood in
# (standin/stream_set.esp, INTERPOLATED from stream get/2): the CSP's
# process is hooked on its streams and suspends, and kl0 refuses that wait
# for a process not under the supervisor (process_suspend), at the same
# get/2.  Before, the send itself was refused (no method).
WAIT = ('refused would suspend: process suspend/2 on {stream,<simpos##stream>}: the process is '
        'not under the supervisor (status dormant), so nothing can resume it')
GET_PE = 'refused simpos: send simpos##monogyny_hash_index:get_pe/3 (not in the stand-in)'
# where each stop is (kl0's pc at the refused send): OBSERVED.
# (0x200, True): the wait is inside stream_set get/2 since 2026-12-10
# (above); its send at pimmcsp##csp_stream_interface @127 was the stop before.
START_AT = {(0x200, True): 'simpos##stream_set @67',
            (0x20c, True): 'pimmcsp##pseudo_csp_pes_control @153'}
# The console line `start(0)` pinned here until 2026-12-27 was kl0's fault:
# {start,0} is handled (the lamp, run/2) by csp_write_messages_before's
# write/2 behind a cut, and the `fail` of system_start/1's loop went back into
# csp_default_write's (kl0.METHOD_CUT, psi/readme/gog_esp.md "The cut of a
# primary").
PACKETS_IPL = (
    '00 00 00 ff 00 00 0f 7f ff ff ff 7e ff ff ff 00 00 00 01 ff ff ff ff 00 00 00 00 ff ff '
    'ff ff 00 00 00 05 00 00 00 00 01 32 00 20 00 01 00 00 00 00 00 00 00 00 00 00 00 00 00 '
    '00 00 26 34 00 20 00 00 00 00 00 5c ff 00',
    '00 00 06 32 00 00 00 02 32 ff 20 00 01 ff 00',
)
START = {
    (0x20c, True): (GET_PE, (('pe_state run', 0),), ()),
    (0x200, True): (WAIT, (('packet', PACKETS_IPL[0]), ('packet', PACKETS_IPL[1]),
                            ('pe_state run', 0)),
                    ('Throw_goal & read Messages were thrown from FEP1 to PE0.',
                     "(Number of FEPs = 1      Offset = 16'5c)")),
    # (0x200, False) and (0x202, True) stopped at blt 81 in
    # csp_read_console_utility @37 until KNOV (2026-12-09) named it level/1
    # (kl0_opcodes.tsv); now the prompt's answer is asked for (a get_one_line
    # pmacs_request to the console, its repr at the end of the line as
    # csp_impl's console shows a request) and the run waits in
    # stream_set get/2 at csp_stream_interface @107 (OBSERVED)
    (0x200, False): (WAIT,
                     (('packet', '00 00 00 ff 00 00 0f 7f ff ff ff 7e ff ff ff 00 00 00 01 ff ff ff '
                       'ff 00 00 00 00 ff ff ff ff 00 00 00 05 00 00 00 00 01 32 00 20 00 01 00 00 '
                       '00 00 00 00 00 00 00 00 00 00 00 00 00 26 34 00 20 00 00 00 00 00 00 ff 00'),
                      ('packet', PACKETS_IPL[1])),
                     ('Throw_goal & read Messages were thrown from FEP1 to PE0.',
                      "(Number of FEPs = 1      Offset = 16'0)",
                      'Abnormal start : IPL is not done yet !!! continue (y/n) ?<simpos##pmacs_request>')),
    (0x202, True): (WAIT, (),
                    ('Abnormal start address : 202 ! continue (y/n) ?<simpos##pmacs_request>',)),
}


# The cells that make start_pimos/2 @142 three arms (HELD; ptfdump's
# rendering): the 20c test and its else-target, the last call into the
# local start/1 (62 = deallocate_execute_local: the arm ends there), the
# 200 test, and the 20c retry after the prompt.
ARMS = {0x142: 'pmi a7  02 02 0c', 0x143: 'blt f2  01 02 17',
        0x15b: 'pmi 62  0b ff 9c   -> @f9', 0x15c: 'pmi a7  02 02 00',
        0x15d: 'blt f2  01 02 00', 0x15e: 'pmi 61  00 00 8a   -> @1ea',
        0x174: 'pmi a7  01 02 0c', 0x175: 'pmi 61  00 ff cb   -> @142'}


def arms():
    c, cells = clause('pimmcsp', 'pseudo_csp_pes_control', 0x142)
    return {n: D.show(c, (n, t, lo, v)) for n, t, lo, v in cells if n in ARMS}


# Who reads the CSP's parameter cells (10 : N), address 1a0 + N: a word
# whose EM low byte is N followed by a word with EM 1a0, the form of 204b
# (ihp, N = 4a) and 20fc (dmfp, N = 4f).  HELD words: the KL1 WCS
# (pimm.MEkbn image 2 as asm/pu_store.py loads it) and syspsi.
PARAM_READERS = {'kl1_wcs': {0x49: (), 0x4a: (0x204b,), 0x4b: (), 0x4f: (0x20fc,)},
                 'psi': {0x49: (), 0x4a: (), 0x4b: (), 0x4f: ()}}
# The other order (second step, 2026-12-06): the word with EM 1a0 (rassy's
# SC2F immediate a0000000, (10 : 0)) first, then the word with N on the
# same S2 select.  It finds the stadr reader the first form missed: 2032-
# 2033, the decode entry of execute_first_predicate (decode 379; PIMOS
# assembler opcode 23 79, docs/kl1_encoding.md: HELD name), which loads
# pc (R04) from [(10 : 4b)] (2034-2036; ref/pu/readme/u2.md read it as
# bmadr by place, but the CSP's mreg/2 names (10 : 4b) stadr).  No reader
# of bmadr (49) in either form.
PARAM_READERS_BASE_FIRST = {'kl1_wcs': {0x49: (), 0x4a: (), 0x4b: (0x2032,), 0x4f: (0x40f2,)},
                            'psi': {0x49: (), 0x4a: (), 0x4b: (), 0x4f: ()}}
PAIR_BASE = 0x1a0


def param_readers(base_first=False):
    """{store: {N: (the first word of each pair, ..)}}: the 1a0 + N form;
    BASE_FIRST, the 1a0 word first, then N on the same SC2F."""
    sys.path.insert(0, os.path.join(HERE, '..', 'ref', 'pu'))
    import pu_store
    from mekbn import field
    st = pu_store.stores()
    pins = PARAM_READERS_BASE_FIRST if base_first else PARAM_READERS
    out = {}
    for nm in pins:
        ws = getattr(st, nm)
        got = {k: [] for k in pins[nm]}
        for a in range(1, len(ws)):
            x, w = ws[a], ws[a - 1]
            if base_first:
                if x and w and field(w, 'EM') & 0xffff == PAIR_BASE \
                        and field(x, 'SC2F') == field(w, 'SC2F') and field(x, 'EM') & 0xff in got:
                    got[field(x, 'EM') & 0xff].append(a - 1)
            elif x and w and field(x, 'EM') & 0xffff == PAIR_BASE and field(w, 'EM') & 0xff in got:
                got[field(w, 'EM') & 0xff].append(a - 1)
        out[nm] = {k: tuple(v) for k, v in got.items()}
    return out


# ---- delivery: the held send_to_PE/2 into the PE's receive buffer ----
#
# The network handler the PE processes' class holds: pseudo_multi_psi's
# instance slot network_handler, made by create/8 (a pimscsi##
# pseudo_scsi_handler; HELD).  Its send_to_PE/2 @43 (method/3, the
# buffering check @c2, get_message/2, send_packet/3 @11c) ends in
# pseudo_memory write_packet/3 @87 (class method, HELD), which reads
# physical word a1 (blt 72) -- csp_system_address_table's pmp_ncab (mreg/2
# @388-389: `pmp_ncab` -> mm a1, HELD) -- takes PE p's entry at [a1] + 4p,
# reads its limit (+1) and write pointer (+2), writes the packet one byte a
# word (blt 73; fill_buffer0 @2c7 marks the first byte | 100, fill_buffer
# @26b the last | 180), then the new write pointer at +2.
#
# OURS / INFERENCE (the alias): the held init (csp_sys_init init_reg/3)
# writes pmp_ncab, pmp_ncas and the network table into PE 0's memory with
# blt 83 (context 1: a1 = 30000004, a2 = 1800, 30000000-30000007), while
# write_packet reads and writes them with blt 72 / 73 (physical).  For the
# two to meet, physical a1, a2 and area 3 (3xxxxxxx) are taken to be PE
# 0's words (SHARED below: INFERENCE that the Pseudo PIM/m's PEs share one
# PSI-III memory -- docs/pseudo_pimm_firmware.md: the firmware runs on a
# PSI-III -- and create/8 makes the network area in area 3 of context 0,
# the common heap).  Also OURS: the hop from the front end's output to
# send_to_PE.  The held front end's output network handler is the main
# program's packet send stream (fep_invoker goal/8 @a8), drained by
# pseudo_multi_psi's process (goal/1 @c2 -> loop/2 -> $or$3/4 @5e1 get/2 ->
# execute/4 @10c, its `device` arm @11f-12c send_to_PE/2); that process is
# not run here (spawn_process/1 not run), so the packets the recorder kept
# are handed to send_to_PE/2 directly, in order.
SHARED_PLAIN = (0xa1, 0xa2)


def shared(a):
    a &= 0xffffffff
    return a in SHARED_PLAIN or a >> 28 == 3


def run_deliver():
    """The held boot steps init and ipl (clear and impl left out), start(pimos,
    200), then send_to_PE/2 on each packet the front end put.  -> dict(start
    (the start's stop), sends [(outcome, reads, writes)], words {addr: (tag,
    value)} of PE 0's memory in SHARED after the sends)."""
    import kl0 as K
    import csp_impl as I
    import csp_ipl
    m, psi = csp_ipl.machine(50000000)
    main = I.build(m)
    I.send(m, main, 'initialize', [])
    csp_ipl.set_boot_slot(m, main, 'ipl_file', csp_ipl.IPL_FILE)
    csp_ipl.set_boot_slot(m, main, 'sym_file', csp_ipl.SYM_FILE)
    I.send(m, main, 'ipl', [])
    log = []
    rp0, wp0 = psi.read_physical, psi.write_physical

    def rp(a):
        if shared(a):
            w = psi.pe.read(1, a & 0xffffffff)
            if w is None:
                raise K.Refusal('machine', 'blt 72: shared word %x never written' % (a & 0xffffffff))
            log.append(('r', a & 0xffffffff, w))
            return w
        return rp0(a)

    def wp(a, t, v):
        if shared(a):
            log.append(('w', a & 0xffffffff, (t, v & 0xffffffff)))
            psi.pe.write(1, a & 0xffffffff, t, v & 0xffffffff)
            return None
        return wp0(a, t, v)
    psi.read_physical, psi.write_physical = rp, wp
    events = []
    m.set_slot(main, 'fep', wire(m, events))
    control_stream(m, main)
    pes = K.deref(m.get_slot(main, 'pes'))
    try:
        I.send(m, pes, 'start_pimos', [0x200])
        start = 'success'
    except I.Stopped as e:
        start = e.outcome
    pmp = K.deref(m.get_slot(I.C('pseudo_multi_psi'), 'self_instance'))
    nh = K.deref(m.get_slot(pmp, 'network_handler'))
    sends = []
    for k, p in events:
        if k != 'packet':
            continue
        n0 = len(log)
        try:
            I.send(m, nh, 'send_to_PE', [p])
            out = 'success'
        except I.Stopped as e:
            out = e.outcome
        sends.append((out, tuple((a, w) for r, a, w in log[n0:] if r == 'r'),
                      tuple((a, w) for r, a, w in log[n0:] if r == 'w')))
    words = {a: (t, v & 0xffffffff) for (c, a), (t, v) in psi.pe.words.items()
             if c == 1 and shared(a)}
    return dict(start=start, sends=sends, words=words, handler=nh.cid)


# OBSERVED (run_deliver()): the handler, the start's stop (as run_start),
# init's network words before the sends, and per packet the entry read, the
# words written and the new write pointer.  After its writes, each
# send_to_PE/2 stops in the packet's log/1 (pimscsi##packet32 @57, a
# 32-bit packet's log; the front end made a pimmcsp##packet), past the
# delivery.
DELIVER_HANDLER = 'pimscsi##pseudo_scsi_handler'
NET_INIT = {0xa1: 0x30000004, 0xa2: 0x1800,
            0x30000000: 0x30000008, 0x30000001: 0x30001808, 0x30000002: 0x30000008,
            0x30000003: 0x30000008, 0x30000004: 0x30001808, 0x30000005: 0x30003008,
            0x30000006: 0x30001808, 0x30000007: 0x30001808}
PE0_ENTRY = 0x30000004       # [a1] + 4 * 0: start, limit, write pointer, read pointer
DELIVER = (
    ('refused built-in: copy_string_elements 0+72 of 1 into 0 of 1024', 0x30001808, 0x30001850),
    ('refused built-in: copy_string_elements 0+15 of 1 into 0 of 1024', 0x30001850, 0x3000185f),
)
HEAD_MARK, TAIL_MARK = 0x100, 0x180


def packet_words(bs, at):
    """{address: (0, word)}: the bytes BS laid one a word from AT, the first
    | HEAD_MARK, the last | TAIL_MARK (write_packet/3's layout, OBSERVED)."""
    out = {}
    for i, b in enumerate(bs):
        w = b | (HEAD_MARK if i == 0 else 0) | (TAIL_MARK if i == len(bs) - 1 else 0)
        out[at + i] = (0, w)
    return out


def network_words():
    """PE 0's network words after the two sends, rebuilt from the pins
    (NET_INIT, DELIVER, PACKETS_IPL): what ref/pu/u3e_packet.py lays in the
    firmware's memory.  check_deliver() proves the held run writes exactly
    these."""
    w = {a: (0, v) for a, v in NET_INIT.items()}
    for (_o, at, end), pk in zip(DELIVER, PACKETS_IPL):
        w.update(packet_words([int(h, 16) for h in pk.split()], at))
        w[PE0_ENTRY + 2] = (0, end)
    return w


def run_init():
    """The held boot step initialize alone: -> {addr: (tag, value)}, the
    PE 0 words it writes (context 1)."""
    import csp_impl as I
    import csp_ipl
    m, psi = csp_ipl.machine(50000000)
    main = I.build(m)
    I.send(m, main, 'initialize', [])
    return {a & 0xffffffff: (t, v & 0xffffffff) for (c, a), (t, v) in psi.pe.words.items()
            if c == INIT_CONTEXT}


# OBSERVED (run_init()): see the docstring, item 6
INIT_CONTEXT = 1
INIT_COUNT = 89
INIT_PENO = (0xa0000000, (0, 0))      # (10 : 0) peno, PE 0's number
INIT_A0 = (0xa0, (0, 1))              # pmp_pes (u3_goals.PARAM_A0)
INIT_NOT_WRITTEN = (0xb8, 0xb9)       # wpkbb, wpkbl
INIT_PECXY = ((0xa4, (0, 1)), (0xa5, (0, 1)))   # pecx, pecy (ref/pu/f4_count.pecxy_words)
# The whole image (boot row closure, 2026-12-31): every word the held
# initialize writes, {address: word}, all tag 0 (INT).  check_init() proves
# the held run writes exactly these.  ref/pu/f4_count.py lays it as the base
# of its start (init_image_words()), in the held boot order: boot.init runs
# clear, init, impl, the patch step, ipl, then start, so the words the ipl
# or START write later win (INIT_LATER_WRITTEN: u3e's state holds the ipl's
# bmadr / (10 : 4a) / stadr there).
INIT_IMAGE = {0xa0: 0x1, 0xa1: 0x30000004, 0xa2: 0x1800, 0xa3: 0x1, 0xa4: 0x1, 0xa5: 0x1,
              0xa6: 0xa0001001, 0xa7: 0x57, 0xa8: 0xa000bc00, 0xa9: 0x7ff,
              0xaa: 0xa000c400, 0xab: 0x1200, 0xac: 0xa0010c00, 0xad: 0x7ff,
              0xae: 0xa0011400, 0xaf: 0x800, 0xb0: 0xa0013c00, 0xb1: 0x1000,
              0xb2: 0xa0014c00, 0xb3: 0x1000, 0xb4: 0xa0000400, 0xb5: 0xa0000800,
              0xb6: 0xa000b800, 0xb7: 0x18, 0xba: 0xa0003000, 0xbb: 0xa000afff,
              0xbc: 0xa0000200, 0xbd: 0xa0000400, 0xbe: 0xa0000180, 0xc0: 0x400,
              0xc1: 0x1000000, 0xc2: 0x1000, 0xc3: 0x10000, 0xc4: 0x20000, 0xc5: 0xff,
              0xc8: 0xa000b000, 0xc9: 0x3ff, 0xca: 0xa000b400, 0xcb: 0x3ff, 0xd2: 0x5,
              0xd3: 0xa0015c00, 0x30000000: 0x30000008, 0x30000001: 0x30001808,
              0x30000002: 0x30000008, 0x30000003: 0x30000008, 0x30000004: 0x30001808,
              0x30000005: 0x30003008, 0x30000006: 0x30001808, 0x30000007: 0x30001808,
              0xa0000000: 0x0, 0xa0000001: 0x200, 0xa0000040: 0x0, 0xa0000041: 0x0,
              0xa0000042: 0x0, 0xa0000048: 0x3, 0xa0000049: 0x2e6, 0xa000004a: 0xe0000000,
              0xa000004b: 0x204, 0xa0000070: 0x0, 0xa0000071: 0x0, 0xa0000072: 0x3000,
              0xa0000073: 0x0, 0xa0000074: 0x0, 0xa0000075: 0x0, 0xa0000076: 0x0,
              0xa0000080: 0x0, 0xa0000081: 0x0, 0xa0000082: 0x0, 0xa0000083: 0x0,
              0xa0000084: 0x0, 0xa0000085: 0x0, 0xa0000086: 0x0, 0xa0000087: 0x0,
              0xa0000088: 0x0, 0xa0000089: 0x0, 0xa000008a: 0x0, 0xa000008b: 0x0,
              0xa000008c: 0x0, 0xa000008d: 0x0, 0xa000008e: 0x0, 0xa000008f: 0x0,
              0xa0000090: 0x0, 0xa0000091: 0x0, 0xa0000092: 0x0, 0xa0000093: 0x0,
              0xa0000094: 0x0, 0xa0000095: 0x0, 0xa0000096: 0x0, 0xa0000097: 0x0}
INIT_LATER_WRITTEN = (0xa0000049, 0xa000004a, 0xa000004b)   # bmadr, (10 : 4a), stadr: the ipl's


def init_image_words():
    """{address: (tag, word)}: the held initialize's whole image, rebuilt
    from the pin (INIT_IMAGE); check_init() proves the held run writes it."""
    return {a: (0, v) for a, v in INIT_IMAGE.items()}


def pe0_param_words():
    """{address: (tag, word)}: the held initialize's parameter word the
    firmware's packet routines read and the u3e state lacks (peno), rebuilt
    from the pin; check_init() proves the held run writes it."""
    return dict([INIT_PENO])


def check_init(w=None):
    """-> [(name, ok, detail)] for run_init()."""
    w = w if w is not None else run_init()
    return [('init: %d words' % INIT_COUNT, len(w) == INIT_COUNT, '%d words' % len(w)),
            ('init: the image (INIT_IMAGE)', w == init_image_words(),
             ' '.join('%x' % a for a in sorted(set(w) ^ set(init_image_words())))
             or '%d words' % len(w)),
            ('init: peno (10 : 0)', w.get(INIT_PENO[0]) == INIT_PENO[1], repr(w.get(INIT_PENO[0]))),
            ('init: pmp_pes [a0]', w.get(INIT_A0[0]) == INIT_A0[1], repr(w.get(INIT_A0[0]))),
            ('init: pecx / pecy [a4] [a5]', all(w.get(a) == v for a, v in INIT_PECXY),
             repr([w.get(a) for a, _v in INIT_PECXY])),
            ('init: wpkbb / wpkbl not written', not any(a in w for a in INIT_NOT_WRITTEN),
             ' '.join('%x' % a for a in INIT_NOT_WRITTEN if a in w) or 'none')]


def check_deliver(r=None):
    """-> [(name, ok, detail)] for run_deliver()."""
    r = r or run_deliver()
    out = [('deliver: handler', r['handler'] == DELIVER_HANDLER, r['handler']),
           ('deliver: start stop', r['start'] == WAIT, r['start'])]
    for k, ((o, at, end), pk, (got_o, reads, writes)) in enumerate(zip(DELIVER, PACKETS_IPL, r['sends'])):
        bs = [int(h, 16) for h in pk.split()]
        want_r = ((0xa1, (0, PE0_ENTRY)), (PE0_ENTRY + 1, (0, NET_INIT[PE0_ENTRY + 1])),
                  (PE0_ENTRY + 2, (0, at)))
        want_w = sorted(packet_words(bs, at).items()) + [(PE0_ENTRY + 2, (0, end))]
        out.append(('deliver %d: outcome' % k, got_o == o, got_o))
        out.append(('deliver %d: entry reads' % k, reads == want_r,
                    ' '.join('%x=%x' % (a, w[1]) for a, w in reads)))
        out.append(('deliver %d: %d words %x..%x, pointer %x' % (k, len(bs), at, end - 1, end),
                    sorted(writes[:-1]) + [writes[-1]] == want_w if writes else False,
                    '%d writes' % len(writes)))
    out.append(('deliver: PE 0 network words', r['words'] == network_words(),
                '%d words' % len(r['words'])))
    return out


def hexs(bs):
    return ' '.join('%02x' % b for b in bs)


def checks():
    """-> [(name, ok, detail)]."""
    out = []
    for k, want in ORDER.items():
        got = order(*k)
        out.append(('order %s @%x' % (k[1], k[2]), got == want, ' '.join(got)))
    for k, want in PARAMS.items():
        got = params(*k)
        out.append(('params %s @%x' % (k[1], k[2]), got == want, ' '.join(got)))
    for k, want in HALT_KEYS.items():
        got = halt_keys(*k)
        out.append(('halt keys %s @%x' % (k[1], k[2]), got == want,
                    '%s -> %s' % (' '.join('%x' % x for x in got[0]), ' '.join(got[1]))))
    for sel, want in DEFINERS.items():
        got = definers(sel)
        out.append(('definers %s' % sel, got == want, ' '.join(got)))
    got = definers('throw_goal_and_read/5')
    out.append(('definers throw_goal_and_read/5', got == (), ' '.join(got) or 'none held'))
    got = arms()
    out.append(('start_pimos/2 arms', got == ARMS,
                ' '.join('@%x %s;' % (n, got[n]) for n in sorted(got))))
    got = param_readers()
    out.append(('(10 : N) readers', got == PARAM_READERS, repr(got)))
    got = param_readers(base_first=True)
    out.append(('(10 : N) readers, base first', got == PARAM_READERS_BASE_FIRST, repr(got)))
    out += check_deliver()
    out += check_init()
    base, steps = run_throw()
    ok = base is not None and tuple(hexs(p) for p in base) == PACKETS
    out.append(('packets %s' % (ARGS,), ok,
                '%s; %d kl0 steps' % (' | '.join(hexs(p) for p in base), steps)
                if base else steps))
    for (addr, ipl), want in sorted(START.items()):
        r = run_start(addr, ipl)
        got = (r['outcome'], tuple(r['events']), tuple(r['console']))
        out.append(('start(pimos, %x)%s' % (addr, ' after ipl' if ipl else ''), got == want,
                    '%s; events %s; console %s' % (got[0], [e[0] for e in got[1]], list(got[2]))))
        if (addr, ipl) in START_AT:
            out.append(('start(pimos, %x) stops at' % addr, r['at'] == START_AT[(addr, ipl)], r['at']))
    if base is None:
        return out
    for i, (val, want) in sorted(VARY.items()):
        a = list(ARGS)
        a[i] = val
        pk, _ = run_throw(tuple(a))
        diff = None if pk is None or len(pk) != len(base) else tuple(
            tuple(j for j in range(max(len(p), len(q)))
                  if j >= len(p) or j >= len(q) or p[j] != q[j]) for p, q in zip(base, pk))
        out.append(('vary arg %d = %x' % (i, val), diff == want, repr(diff)))
    a = list(ARGS)
    a[2] = 2
    pk, _ = run_throw(tuple(a))
    seg, at = NFEPS2
    ok = pk is not None and hexs(pk[0][at:at + 11]) == seg
    out.append(('number_of_feps 2', ok, hexs(pk[0][at:at + 11]) if pk else 'failed'))
    for v in NFEPS_FAIL:
        a = list(ARGS)
        a[2] = v
        pk, why = run_throw(tuple(a))
        out.append(('number_of_feps %d fails' % v, pk is None, why if pk is None else 'succeeded'))
    return out


def main(argv):
    res = checks()
    for name, ok, detail in res:
        if '--check' in argv:
            print('%s %s: %s' % ('PASS' if ok else 'FAIL', name, detail))
        else:
            print('%s: %s' % (name, detail))
    if '--check' in argv:
        bad = [r for r in res if not r[1]]
        print('csp_after_start: %s (%d checks)' % ('FAIL %d' % len(bad) if bad else 'PASS',
                                                    len(res)))
        return 1 if bad else 0
    return 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
