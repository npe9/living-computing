#!/usr/bin/env python3
"""Milestone P5b step 3 (2026-12-02): the held console processor
(pimmcsp.ptf on psi/kl0.py) runs its boot command `impl` against the
interface model psi/csp_machine.py, and the words it writes into the PE's
memory (blt 83) are compared with pimm.MEkbn word for word.

    python3 -I psi/csp_impl.py            run it, print the outcome
    python3 -I psi/csp_impl.py --steps    also each wiring step

WHAT RUNS (labels: HELD = the held CSP's own code runs; OURS = wiring
done here, standing in for held code that cannot run yet)

The boot command is `csp_boot_command impl/1`, an instance method of the
CSP's main program `pseudo_mpsi_csp_main_program` (csp_boundary.md §3).
It reads the main program's slots mpc, pes and io (get_mpc/2, get_pes/2,
get_io/2) and its own slots impl_file and impl_file1, and sends
`pes:impl/3`, which sends the PE `load_kl0/2` (pseudo_csp_pes impl/3
@7b-88).  The main program's own initiator, initiate_csp_main/1 @c8-ff,
makes those objects; it cannot run whole yet (its csp_remote_csp_manager
draws in a window whose putf/3 is not stood in), so its steps run here
one by one, each the held creator and the held setter (STEPS).  What
differs from the held initiator is named in each step's label.

Then `impl/1` runs as held code, from the boot command, with the slot
impl_file1 set through the held `commands/2` clause for that key
(csp_boot_command @473-477, `{impl_file1, File}`) to boot.init's value.
No held code was found that reads me:boot.init into these slots:
`commands/2` (the console panel's) is the only predicate that switches on
the keys, with two-element terms, and boot.init's terms have two to four
(`impl(on,"(Don't care on Pseudo)","/usr/psi/pimos/kl1/pimm.MEkbn")`).
So the boot.init value is passed in by OURS wiring through that held
setter.

THE ORACLE

Every blt 83 is logged by the model.  Expected: pimm.MEkbn's words as
asm/psdpim.py `words()` reads the file (independent of the CSP's own
header parse), word i at PE address LOAD + i with LOAD = asm/mekbn.py
LOAD = 0x4200 (the file's header field 0, PRINTED for the container in
asm/kbn.py), the 32-bit value as a signed KL0 integer and the tag byte.
`oracle()` returns the counts and the first difference.  Two words fall
outside the code area: the header string load_kl0/2 writes at PE words 6
and 7 (header_words(), pinned from the file's own header).  OBSERVED
2026-12-02: EQUAL (docs/simpos/csp_boundary.md §8, psi/test_csp_impl.py).
"""
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, '..', 'asm'))
import kl0 as K  # noqa: E402
import csp_machine as CM  # noqa: E402

MAIN = 'pimmcsp##pseudo_mpsi_csp_main_program'
IMPL_FILE1 = '/usr/psi/pimos/kl1/pimm.MEkbn'    # HELD: psdpim/SYSTEM.DIR/boot.init, its impl line
CODE_BASE = 0x4200                               # asm/mekbn.py LOAD; the file's own header (oracle)


class Stopped(Exception):
    """A held step did not run to a solution."""

    def __init__(self, step, outcome):
        Exception.__init__(self, '%s: %s' % (step, outcome))
        self.step, self.outcome = step, outcome


def send(m, recv, name, args):
    """Send NAME to RECV with ARGS (the receiver goes last); -> the
    resolved args of the first solution, or raise Stopped."""
    regs = list(args) + [recv]
    try:
        for _ in m.solve_send(recv, name, regs):
            return [K.resolve(a) for a in args]
    except K.Refusal as e:
        raise Stopped('%s/%d' % (name, len(regs)), 'refused %s: %s' % (e.cause, e.detail))
    except K.StepLimit:
        raise Stopped('%s/%d' % (name, len(regs)), 'step limit')
    except K.Raised as e:
        raise Stopped('%s/%d' % (name, len(regs)), 'exception %r' % (e.info,))
    raise Stopped('%s/%d' % (name, len(regs)), 'failure')


def machine(max_steps=50000000, psi=None):
    """A kl0 machine with the stand-ins, the SIMPOS file tree
    (psi/simpos_fs.py) and a PseudoPSI attached.  -> (m, psi)."""
    import simpos_fs
    m = K.fep_machine(max_steps=max_steps)
    psi = CM.attach(m, psi)
    simpos_fs.mount(m)
    substitute_fonts(m)
    world(m)
    return m, psi


def substitute_fonts(m):
    """OURS (owner decision 2026-12-03): font:kanji_16.font, which no held
    archive has, is entered for test_11.font's file, as MENDELS does:
    psi/mendels.py SUBSTITUTE_FONTS and substitute_font(), imported, not
    copied.  The held csp_pe_state create_window/1 @158-16b opens it."""
    import mendels
    for name, held_font in mendels.SUBSTITUTE_FONTS:
        mendels.substitute_font(m, name, held_font)


# HELD: the `define` clause of psdpim/INSTALL.DIR/login.com (installed as
# me:login.com), the logical names of the user who runs the CSP from the
# login menu (whose item "Pseudo Multi-PSI" names the CSP's main program).
LOGIN_DEFINE = [('me', ['user:pmpsi']), ('root', ['>sys>csp']), ('sys', ['>sys>csp>SYSTEM.DIR']),
                ('pmpsi', ['>sys>csp>PMPSI.DIR']), ('mpsi', ['>sys>csp>MPSI.DIR']),
                ('pimos', ['>sys>csp>PIMOS.DIR'])]


def world(m):
    """The running process's world with login.com's logical names (OURS
    wiring: the login itself is not run here; the names are the held
    file's, defined through the stand-in world's define/3).  The CSP reads
    sys:PIMM.CONFIG and sys:PIMM.PARAM through them
    (pseudo_csp_parameters, its path ["psys", "sys"])."""
    proc = send(m, K.ClassRef(K.PROCESS), 'self', [K.Var()])[0]
    w = send(m, K.ClassRef('simpos##world'), 'create', [K.Var()])[0]
    for name, dirs in reversed(LOGIN_DEFINE):
        lst = K.NIL
        for d in reversed(dirs):
            lst = K.Cons(K.Str(d), lst)
        send(m, w, 'define', [K.Str(name), lst])
    m.set_slot(proc, 'world', w)
    return w


def C(name):
    return K.ClassRef('pimmcsp##' + name)


# The steps of the held initiate_csp_main/1 (pseudo_mpsi_csp_main_program
# @c8-ff and its $or$2/3 @2b4-2fa), run one by one: (label, function).
def build(m, log=None):
    """The main program and the objects impl/1 reaches.  -> main."""
    say = log or (lambda s: None)
    main = K.recipe_instance(m, MAIN, None)
    say('OURS  the main program by new/2 (its creator is SIMPOS process '
        'creation and go/1, not run)')
    send(m, main, 'set_command_input', [K.Instance(CM.CONSOLE, [])])
    say('OURS  the command input (the CSP/main pmacs_window_process, initiate_command_input/1 '
        '@298-2b8, not run) is a recorder of the console text (csp_machine.CONSOLE), set by the held '
        'set_command_input/2')
    send(m, main, 'initiate_streams', [])
    say('HELD  initiate_streams/1 (init/1 @1c5; csp_stream_interface @7c-b0 and '
        'initiate_handler_streams/1): the command stream, the stream set check_abort/2 polls')
    io = send(m, C('csp_standard_io'), 'create', [K.Var()])[0]
    send(m, main, 'set_io', [io])
    send(m, io, 'set_csp', [main])
    say('HELD  csp_standard_io create/2, set_io/2, set_csp/2 (@cb-d7)')
    cfp = send(m, C('csp_command_file_processor'), 'create', [K.Var()])[0]
    send(m, main, 'set_command_file_processor', [cfp])
    say('HELD  csp_command_file_processor create/2, set_command_file_processor/2 (@d8-e0)')
    mpc = send(m, C('pseudo_mpc'), 'create', [K.Var()])[0]
    send(m, mpc, 'set_csp', [main])
    send(m, main, 'set_mpc', [mpc])
    say('HELD  pseudo_mpc create/2, set_csp/2, set_mpc/2 (@e1-ed)')
    say('SKIP  csp_remote_csp_manager create/2 (@ee-fa): the remote CSP; its window\'s '
        'putf/3 is not stood in, and impl does not reach it')
    pes = send(m, C('pseudo_csp_pes'), 'create', [main, mpc, io, K.Var()])[3]
    send(m, main, 'set_pes', [pes])
    say('HELD  pseudo_csp_pes create/5, set_pes/2 ($or$2/3 @2b4-2c3)')
    m.set_slot(main, 'csp_pe_state', K.Instance(CM.PE_STATE, []))
    say('OURS  the slot csp_pe_state (@2c4-2d0: csp_pe_state create/3, initiate/1) is a recorder of '
        'completed/3 (csp_machine.PE_STATE): the held create/3, its window\'s font:kanji_16.font '
        'given by MENDELS\'s OURS substitute (substitute_fonts), stops at simpos##library '
        'get_predicates/4 (half_size/1 @325-32f, a SIMPOS-version probe), not stood in (csp_boundary.md §11)')
    say('SKIP  csp_boot_menu, next_candidate, csp_command_parser, csp_split_window_manager '
        '(@2d1-): the console\'s menus and parser; impl does not reach them')
    boot_context(m)
    say('OURS  :create(#boot_process, Boot): the boot process\'s context (0), as SIMPOS\'s bootstrap '
        'gives it, so the printed create_core/3 finds #process!instance_array and the pseudo PEs\' '
        'contexts are 1, 2, ... (standin/boot_process.esp)')
    send(m, main, 'initiate_pseudo_multi_psi', [])
    say('HELD  initiate_pseudo_multi_psi/1 (init/1 @1e1, after initiate_csp_main/1): pes:size_of_area2_5/4, '
        'pseudo_multi_psi create/8 @1c-8d (the pseudo PE processes, their contexts, pe_number_table '
        '@2de, the yield trap handler); physical word 5 an OURS base (csp_machine.CONTEXT_BLOCKS), P5b '
        'step 5, csp_boundary.md §11')
    return main


def boot_context(m):
    """OURS wiring: the boot process's context, as SIMPOS's bootstrap gives
    it (`:create(#boot_process, Boot)`, psi/standin/boot_process.esp, the
    stand-in the B3 route runs): the class slot #process!instance_array
    then exists for the printed create_core/3, and the boot process holds
    context 0, so PE 0's context is 1, the PseudoPSI's numbering."""
    return send(m, K.ClassRef('simpos##boot_process'), 'create', [K.Var()])[0]


def pe_context(m, pe):
    """The hardware context of pseudo PE PE, from the held class slot
    pseudo_pe_process pe_number_table (written by generate_pe_processes/4
    @2de, blt 28), as get_pe_process_number/3 @91-95 reads it."""
    v = K.deref(m.get_slot(C('pseudo_pe_process'), 'pe_number_table'))
    return K.resolve(v.args[pe])


def set_impl_file(m, main, path=IMPL_FILE1):
    """boot.init's impl file into the slot impl_file1, through the held
    csp_boot_command commands/2 clause {impl_file1, File} (OURS wiring:
    module docstring)."""
    code = m.code('pimmcsp##csp_boot_command')
    ps = {(p.name, p.arity): p for p in m.lib.templates['pimmcsp##csp_boot_command'].locals}
    regs = [K.Vec([K.Atom('impl_file1'), K.Str(path)]), main]
    # each clause sets its slot and then fails (`pmi fe` @478): a
    # failure-driven body; the slot assignment is not undone on
    # backtracking (TM-388 §3.5), so the run FAILS and the slot holds
    try:
        for _ in m.solve((code, ps[('commands', 2)].offset), regs):
            break
    except K.Refusal as e:
        raise Stopped('commands/2', 'refused %s: %s' % (e.cause, e.detail))
    got = K.deref(m.get_slot(main, 'impl_file1'))
    if not isinstance(got, K.Str) or got.text != path:
        raise Stopped('commands/2', 'slot impl_file1 is %r' % (got,))
    return got


def run(max_steps=50000000, log=None):
    """Build, set the file, run impl/1.  -> dict(outcome, psi, steps, ...)."""
    m, psi = machine(max_steps)
    t = time.time()
    out = dict(psi=psi, m=m)
    try:
        main = build(m, log)
        set_impl_file(m, main)
        if log:
            log('OURS  impl_file1 := "%s" (boot.init) via held commands/2 @473-477' % IMPL_FILE1)
        send(m, main, 'impl', [])
        out['outcome'] = 'success'
    except Stopped as e:
        out['outcome'] = str(e)
    out['steps'] = m.steps
    out['seconds'] = time.time() - t
    return out


def expected():
    """[(address, tag, value)] of pimm.MEkbn at CODE_BASE (asm/psdpim.py)."""
    import psdpim
    ws = psdpim.words(psdpim.member('PMPSI.DIR/pimm.MEkbn'))
    return [(CODE_BASE + i, t, v - (1 << 32) if v >= 1 << 31 else v) for i, (v, t) in enumerate(ws)]


def header_words():
    """{address: (tag, value)} the loader writes outside the code area,
    from pimm.MEkbn's header (read here directly, not through the CSP):
    load_kl0/2 @183-1de sends `load_memory(6, H)` with a 10-byte string H,
    two 5-byte words: at PE word 6 the start address (header bytes 8-11),
    at 7 the size in words (bytes 4-7).  OBSERVED on the run, pinned.  The
    derivation is INFERENCE: word 7 matches the size field, but the start
    field is 0 in this file, so a constant 0 would also match word 6.  What
    words 6 and 7 mean to the firmware is not known (OURS reading: the
    entry and the size of the image, as the header names them)."""
    import psdpim
    raw = psdpim.member('PMPSI.DIR/pimm.MEkbn')
    field = [int.from_bytes(raw[k:k + 4], 'little') for k in (0, 4, 8)]
    return {6: (0, field[2]), 7: (0, field[1])}


def oracle(psi, exp=None, header=None):
    """Compare the blt 83 log with the file.  -> dict."""
    exp = exp if exp is not None else expected()
    header = header if header is not None else header_words()
    want = {a: (t, v) for a, t, v in exp}
    got = {}
    rewrites, ctxs = 0, set()
    for ctx, a, t, v in psi.writes:
        ctxs.add(ctx)
        if a in got and got[a] != (t, v):
            rewrites += 1
        got[a] = (t, v)
    outside = sorted(a for a in got if a not in want and got[a] != header.get(a))
    head = {a: got.get(a) for a in header}
    missing = sorted(a for a in want if a not in got)
    differ = sorted(a for a in want if a in got and got[a] != want[a])
    return dict(writes=len(psi.writes), addresses=len(got), expected=len(want), contexts=sorted(ctxs),
                outside=outside, missing=missing, differ=differ, conflicting_rewrites=rewrites,
                header=head, header_ok=head == header,
                equal=not missing and not differ and not outside and not rewrites and head == header)


def main(argv):
    log = print if '--steps' in argv else None
    r = run(log=log)
    print('impl: %s (%d steps, %.0f s)' % (r['outcome'], r['steps'], r['seconds']))
    psi = r['psi']
    o = oracle(psi)
    print('blt 83: %d writes, %d addresses, contexts %s; file words %d; header words %s %s; outside %d, '
          'missing %d, differ %d, conflicting rewrites %d -> %s' % (
              o['writes'], o['addresses'], o['contexts'], o['expected'],
              ' '.join('%x=%s' % (a, w and '%02x:%x' % w) for a, w in sorted(o['header'].items())),
              'as pinned' if o['header_ok'] else 'NOT as pinned', len(o['outside']), len(o['missing']),
              len(o['differ']), o['conflicting_rewrites'], 'EQUAL' if o['equal'] else 'NOT EQUAL'))
    print('completed/3: %s' % (psi.completed,))
    for k in ('outside', 'missing', 'differ'):
        if o[k]:
            print('  first %s: %s' % (k, ' '.join('%x' % a for a in o[k][:8])))
    print('files opened: %s' % psi.opened)
    return 0 if o['equal'] and r['outcome'] == 'success' else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
