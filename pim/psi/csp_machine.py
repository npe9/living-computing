#!/usr/bin/env python3
"""The PSI-III behind the held console processor (pimmcsp.ptf on kl0.py):
the interface model of docs/simpos/csp_boundary.md §7, its first slice
(milestone P5b step 3, 2026-12-02).  OURS throughout, labelled per part.

What the CSP sees of the machine is a handful of built-ins and SIMPOS
classes (csp_boundary.md §2).  This module answers the ones the `impl`
boot command reaches, and refuses loudly everything else:

  blt 82/83  word A of the memory of hardware context N (a pseudo PE is a
             SIMPOS process with its own context, csp_boundary.md §1):
             PseudoPSI.read_pe_word / write_pe_word, kept in a backend.
  blt 72/73  PSI physical memory: PseudoPSI.read_physical /
             write_physical.  A read of a word neither written by the CSP
             nor read from held firmware refuses (no firmware word is
             loaded yet: `syspsi`/`sysinit`/`sysidat` are held but not
             decoded as a memory image).
  files      the UNIX files the micro loader reads (csp_micro_loader
             $or$4/4 @5c8-5ed: str_machine_id me_psi/1, the class
             simpos##unix_file by library get_class_object/3, open/4,
             read/3 in 1024-byte pieces, close/1), served read-only from
             the held archive: FILES.
  SIMPOS     binary_file open/5 (the loader's first try, @59d-5c7): only
             the UNIX-path case, which fails (below).

Backend-agnostic (the brief of step 3): the PE memory is any object with
read(ctx, addr) -> (tag, value) or None, and write(ctx, addr, tag,
value); DictBackend is the plain one.  Steps 4-5 can put ref/pu's memory
or pimm.py's heap image behind the same calls.  Every blt 83 is also
logged in order (PseudoPSI.writes), for the oracle
(psi/test_csp_impl.py, psi/csp_impl.py).

Attach with `attach(machine)`: kl0's Machine.csp is None by default, and
then the machine built-ins refuse as before (the census does not move).
"""
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import kl0 as K  # noqa: E402

# The UNIX files the CSP reads, path -> (archive under docs/nonlocal,
# member).  HELD-SOURCE for the path: psdpim/SYSTEM.DIR/boot.init (its
# impl line: `impl(on,"(Don't care on Pseudo)",
# "/usr/psi/pimos/kl1/pimm.MEkbn")`).  The member is the only pimm.MEkbn
# held.  OURS: the arrangement.  psdpim/INSTALL copies pimm.MEkbn "to
# >sys>csp>PMPSI.DIR on the PSI" (a SIMPOS directory), not to that UNIX
# path; the two held files disagree, and the same bytes are served here at
# the path boot.init names.
FILES = {
    '/usr/psi/pimos/kl1/pimm.MEkbn': ('psdpim.tar.Z', 'psdpim/PMPSI.DIR/pimm.MEkbn'),
}

LABELS = {
    ('simpos##str_machine_id', 'class', 'me_psi', 1):
        'INTERPOLATED (selector HELD, csp_micro_loader $or$4/4 @5cd-5d0, the guard of the UNIX branch; '
        'succeeds: the machine is the PSI-III of psdpim/INSTALL "machine: PSI-III(PSI/UX)"; body OURS)',
    ('simpos##unix_file', 'class', 'open', 4):
        'INTERPOLATED (selector and order HELD, $or$4/4 @5d7-5dc: :open(Class, Path, 0, File); the 0 '
        'UNKNOWN, refused unless 0; files from FILES, an unknown path refuses; body OURS)',
    ('simpos##unix_file', 'instance', 'read', 3):
        'INTERPOLATED (selector and order HELD, read_unixfile/5 @31a-320: :read(File, Buffer, Count) into '
        'a new 1024-element 8-bit string; Count the bytes read, fewer at the end (the loop stops on a '
        'short read, @30d-310); body OURS)',
    ('simpos##unix_file', 'instance', 'close', 1):
        'INTERPOLATED (selector HELD, $or$4/4 @5ea-5ec; body OURS)',
    ('simpos##binary_file', 'class', 'open', 5):
        'INFERENCE (selector and order HELD, $or$4/4 @5a3-5aa: :open(Class, File, Path, input, immediate)); '
        'a UNIX absolute path ("/...") fails, so the loader takes its UNIX branch: boot.init names impl\'s '
        'file by a UNIX path and ipl\'s by SIMPOS logical names ("pimos:pimm_ipl.kbn"); any other path '
        'refuses (SIMPOS files are step 4)',
    ('simpos##standard_io_buffer', 'instance', 'putf', 3):
        'INTERPOLATED (selector and order HELD, csp_standard_io putf/3 @5f-6a; the directives \\s and \\q '
        'from pimmcsp\'s held format strings; text kept, OURS)',
    ('simpos##standard_io_buffer', 'instance', 'putf', 2): 'INTERPOLATED (as putf/3, no arguments)',
    ('simpos##standard_io_buffer', 'instance', 'putb', 3):
        'INTERPOLATED (selector and order HELD, csp_standard_io putl/2 @d1-da; body OURS)',
    ('simpos##standard_io_buffer', 'instance', 'putc', 2): 'INTERPOLATED (selector HELD, putc/2 @e2-ea; body OURS)',
    ('simpos##standard_io_buffer', 'instance', 'getb', 3):
        'INTERPOLATED (selector and order HELD, flash/1 @8d-97; emptying the buffer and failing when empty OURS)',
    ('csp_impl##console', 'instance', 'input_data', 2):
        'OURS (the CSP/main pmacs_window_process is not run; its input is recorded)',
}


class DictBackend:
    """PE memory as {(context, address): (tag, value)} (OURS)."""

    def __init__(self):
        self.words = {}

    def read(self, ctx, addr):
        return self.words.get((ctx, addr))

    def write(self, ctx, addr, tag, value):
        self.words[(ctx, addr)] = (tag, value)


class PseudoPSI:
    """One PSI-III with pseudo-PE contexts, as the CSP's built-ins see it
    (OURS).  BACKEND holds the PE memory; FIRMWARE is {physical address:
    (tag, value)} read from held firmware (empty: none decoded yet)."""

    def __init__(self, backend=None, firmware=None, files=None):
        self.pe = backend if backend is not None else DictBackend()
        self.firmware = dict(firmware or {})
        self.physical = {}
        self.writes = []          # every blt 83, in order: (ctx, addr, tag, value)
        self.files = dict(FILES if files is None else files)
        self.opened = []          # the paths opened, in order
        self.handles = {}         # id(unix_file instance) -> [instance, bytes, position]
        self.console = []         # the CSP's console text, flash by flash (OURS)
        self.contexts = {}        # PE number -> hardware context number (OURS)
        self.completed = []       # the boot commands' completed/3 reports (OURS)

    # pseudo PE contexts
    def new_context(self, pe):
        """The hardware context of pseudo PE PE (OURS numbering: 1, 2,
        ... in order of creation).  Held: a pseudo PE is a SIMPOS process
        with its own context (simpos##context create_for_pseudo_pe_process/7,
        pseudo_pe_process $or$1/3 @322-32a), whose number pseudo_pe_process
        keeps in its class slot pe_number_table (generate_pe_processes/4
        @2bc-2e2, set_vector_element @2de) and hands to blt 82/83
        (get_pe_process_number/3 @91-95)."""
        if pe not in self.contexts:
            self.contexts[pe] = len(self.contexts) + 1
        return self.contexts[pe]

    # blt 82 / 83
    def read_pe_word(self, ctx, addr):
        w = self.pe.read(ctx, addr)
        if w is None:
            raise K.Refusal('machine', 'blt 82: word %x of context %d never written (no PE memory image '
                            'behind it yet)' % (addr & 0xffffffff, ctx))
        return w

    def write_pe_word(self, ctx, addr, tag, value):
        if not 0 <= tag < 256:
            raise K.Refusal('machine', 'blt 83: tag %d is not a byte' % tag)
        self.writes.append((ctx, addr, tag, value))
        self.pe.write(ctx, addr, tag, value)

    # blt 72 / 73
    def read_physical(self, addr):
        w = self.physical.get(addr)
        if w is None:
            w = self.firmware.get(addr)
        if w is None:
            raise K.Refusal('machine', 'blt 72: physical word %x neither written by the CSP nor read from '
                            'held firmware (a question for syspsi/sysinit, csp_boundary.md §7)'
                            % (addr & 0xffffffff))
        return w

    def write_physical(self, addr, tag, value):
        self.physical[addr] = (tag, value)

    # files
    def file_bytes(self, path):
        hit = self.files.get(path)
        if hit is None:
            raise K.Refusal('files', 'unix_file open: %s is not a held file (psi/csp_machine.py FILES)' % path)
        import held
        self.opened.append(path)
        if isinstance(hit, bytes):
            return hit
        return held._cached(hit[0]).extractfile(hit[1]).read()


def _csp(m):
    if m.csp is None:
        raise K.Refusal('simpos', 'no PSI machine model attached (psi/csp_machine.py)')
    return m.csp


def _text(m, i, what):
    s = K.deref(m.x[i])
    if not isinstance(s, K.Str):
        raise K.Refusal('unbound argument' if isinstance(s, K.Var) else 'simpos', '%s of %r' % (what, s))
    return s.text


def me_psi(m):
    _csp(m)
    return m.proceed()


def unix_open(m):
    csp = _csp(m)
    path = _text(m, 0, 'unix_file open/4 path')
    mode = K.deref(m.x[1])
    if mode != 0:
        raise K.Refusal('simpos', 'unix_file open/4 with %r: only 0 is witnessed (read)' % (mode,))
    data = csp.file_bytes(path)
    f = K.Instance('simpos##unix_file', [])
    csp.handles[id(f)] = [f, data, 0]
    return m.proceed() if m.unify(m.x[2], f) else m.fail()


def _file(m, i):
    f = K.deref(m.x[i])
    h = _csp(m).handles.get(id(f))
    if h is None or h[0] is not f:
        raise K.Refusal('simpos', 'unix_file: receiver %r' % (f,))
    return h


def unix_read(m):
    h = _file(m, 2)
    buf = K.deref(m.x[0])
    if not isinstance(buf, K.Str) or buf.type != 8:
        raise K.Refusal('simpos', 'unix_file read/3 into %r: only an 8-bit string is witnessed' % (buf,))
    cs = buf.code_list()
    data, pos = h[1], h[2]
    n = min(len(cs), len(data) - pos)
    cs[:n] = data[pos:pos + n]
    buf.set_codes(cs)
    h[2] = pos + n
    return m.proceed() if m.unify(m.x[1], n) else m.fail()


def unix_close(m):
    _file(m, 0)
    return m.proceed()


def binary_open5(m):
    path = K.deref(m.x[1])
    if isinstance(path, K.Str) and path.text.startswith('/'):
        return m.fail()
    raise K.Refusal('simpos', 'send simpos##binary_file:open/5 (not in the stand-in) on %r' % (path,))


# -- the CSP's console text (OURS) ------------------------------------------
# The held csp_standard_io writes every message into its standard_io_buffer
# (putf/3, putf/2, putb/3, putc/2, then nl/1 -> flash/1), and flash/1
# (@7d-b1) takes the text out with getb/3 and sends it to the main
# program's command input, a pmacs_window_process (the CSP/main window,
# mpsi_csp_main_program initiate_command_input/1 @2a7-2b8), as
# `:input_data(Input, Request)` of a pmacs_request put_one_string.  The
# buffer methods are SIMPOS's and not printed; the window is not run here.
# Both are answered below, only with a machine model attached, and only
# for the CSP: the text is kept (PseudoPSI.console), nothing is drawn.
# The buffer keeps its text in the slot `text`, as psi/mendels_simpos.py's
# putl/2 does, so the two agree on one buffer.

def _buffer_text(m, b):
    t = K.deref(m.get_slot(b, 'text'))
    return t.text if isinstance(t, K.Str) else ''


def _set_buffer_text(m, b, s):
    v = K.Str('')
    v.text = s
    m.set_slot(b, 'text', v)


def _buffer(m, i):
    b = K.deref(m.x[i])
    if not isinstance(b, K.Instance) or b.cid != 'simpos##standard_io_buffer':
        raise K.Refusal('simpos', 'standard_io_buffer: receiver %r' % (b,))
    return b


def _args(t):
    out, t = [], K.deref(t)
    while isinstance(t, K.Cons):
        out.append(K.deref(t.args[0]))
        t = K.deref(t.args[1])
    if t is not K.NIL:
        raise K.Refusal('simpos', 'putf/3 arguments not a list: %r' % (t,))
    return out


def format_text(fmt, args):
    """putf's text.  INTERPOLATED from the held format strings of pimmcsp
    (`ptfread pimmcsp --strings`): `\\s` takes a string argument, `\\q` a
    term (written as standard_output_file putt/2 writes it,
    psi/simpos_files.unparse), in order; `\\n` is a newline (INFERENCE).
    Any other directive refuses."""
    import simpos_files
    out, i, k = [], 0, 0
    while i < len(fmt):
        ch = fmt[i]
        if ch == '\\' and i + 1 < len(fmt):
            d = fmt[i + 1]
            if d in 'sq':
                if k >= len(args):
                    raise K.Refusal('simpos', 'putf: %r has more directives than arguments' % fmt)
                a = args[k]
                k += 1
                if d == 's' and isinstance(a, K.Str):
                    out.append(a.text)
                else:
                    out.append(simpos_files.unparse(K, a))
                i += 2
                continue
            if d == 'n':
                # a newline: the held strings end messages with it
                # (" Reading Configuration File : \\s \\n"), INFERENCE;
                # the code 000a, SIMPOS's newline (psi/simpos_fs.py)
                out.append('<000a>')
                i += 2
                continue
            raise K.Refusal('simpos', 'putf: directive \\%s in %r unwitnessed' % (d, fmt))
        out.append(ch)
        i += 1
    return ''.join(out)


def buffer_putf3(m):
    b = _buffer(m, 2)
    _set_buffer_text(m, b, _buffer_text(m, b) + format_text(_text(m, 0, 'putf/3 format'), _args(m.x[1])))
    return m.proceed()


def buffer_putf2(m):
    b = _buffer(m, 1)
    _set_buffer_text(m, b, _buffer_text(m, b) + format_text(_text(m, 0, 'putf/2 format'), []))
    return m.proceed()


def buffer_putb3(m):
    # :putb(Buffer, String, Length) (csp_standard_io putl/2 @d1-da, Length
    # the string's own, blt 0b @d5)
    b = _buffer(m, 2)
    s = _text(m, 0, 'putb/3 string')
    n = K.deref(m.x[1])
    if not isinstance(n, int) or not 0 <= n <= len(s):
        raise K.Refusal('simpos', 'putb/3 length %r of %r' % (n, s))
    _set_buffer_text(m, b, _buffer_text(m, b) + s[:n])
    return m.proceed()


def buffer_putc2(m):
    b = _buffer(m, 1)
    c = K.deref(m.x[0])
    if not isinstance(c, int):
        raise K.Refusal('simpos', 'putc/2 of %r' % (c,))
    s = K.Str('')
    s.set_codes([c])
    _set_buffer_text(m, b, _buffer_text(m, b) + s.text)
    return m.proceed()


def buffer_getb3(m):
    # :getb(Buffer, StringBuffer, Count) (csp_standard_io flash/1 @8d-91):
    # the buffer's text into the given string, Count its length; then
    # flash/1 takes substring(StringBuffer, 0, Count).  OURS: the text is
    # removed from the buffer; an empty buffer fails (flash/1's second
    # clause @b2 then runs)
    b = _buffer(m, 2)
    sb = K.deref(m.x[0])
    t = _buffer_text(m, b)
    if not t:
        return m.fail()
    if not isinstance(sb, K.Str):
        raise K.Refusal('simpos', 'getb/3 into %r' % (sb,))
    src = K.Str('')
    src.text = t
    cs = sb.code_list()
    codes = src.codes()
    if len(codes) > len(cs):
        raise K.Refusal('simpos', 'getb/3: %d characters into a %d-element string' % (len(codes), len(cs)))
    cs[:len(codes)] = codes
    sb.set_codes(cs)
    _set_buffer_text(m, b, '')
    return m.proceed() if m.unify(m.x[1], len(codes)) else m.fail()


CONSOLE = 'csp_impl##console'     # OURS: the CSP/main window's stand-in


def console_input_data(m):
    # :input_data(Input, Request), Request a pmacs_request put_one_string
    # {String} (flash/1 @a2-ad; standin/pmacs_request.esp keeps the
    # argument)
    csp = _csp(m)
    req = K.deref(m.x[0])
    arg = K.deref(m.get_slot(req, 'arguments')) if isinstance(req, K.Instance) else None
    if isinstance(arg, K.Vec) and arg.args and isinstance(K.deref(arg.args[0]), K.Str):
        csp.console.append(K.deref(arg.args[0]).text.replace('<000a>', '\n'))
    elif isinstance(arg, K.Str):
        csp.console.append(arg.text.replace('<000a>', '\n'))
    else:
        csp.console.append(repr(K.resolve(req)))
    return m.proceed()


PE_STATE = 'csp_impl##pe_state'   # OURS: the PE-state window's stand-in


def pe_state_completed(m):
    # :completed(State, X, Y) (pseudo_mpsi_csp_main_program completed/3 ->
    # mpsi_csp_main_program completed/3 @9a-9d, the slot csp_pe_state).
    # Held, csp_pe_state completed/3 @75 -> local completed/3 @1b4 draws
    # the outcome into the PE-state window (fonts csppestate.font etc.,
    # simpos##essential_window, create_window/1 @158-193).  The held
    # csp_pe_state create/3 fails earlier here (state_pes create_pes_y/6,
    # not traced), so the arguments are recorded instead (OURS)
    _csp(m).completed.append((K.resolve(m.x[0]), K.resolve(m.x[1])))
    return m.proceed()


MODELS = {
    (PE_STATE, 'instance', 'completed', 3): pe_state_completed,
    ('simpos##standard_io_buffer', 'instance', 'putf', 3): buffer_putf3,
    ('simpos##standard_io_buffer', 'instance', 'putf', 2): buffer_putf2,
    ('simpos##standard_io_buffer', 'instance', 'putb', 3): buffer_putb3,
    ('simpos##standard_io_buffer', 'instance', 'putc', 2): buffer_putc2,
    ('simpos##standard_io_buffer', 'instance', 'getb', 3): buffer_getb3,
    (CONSOLE, 'instance', 'input_data', 2): console_input_data,
    ('simpos##str_machine_id', 'class', 'me_psi', 1): me_psi,
    ('simpos##unix_file', 'class', 'open', 4): unix_open,
    ('simpos##unix_file', 'instance', 'read', 3): unix_read,
    ('simpos##unix_file', 'instance', 'close', 1): unix_close,
    ('simpos##binary_file', 'class', 'open', 5): binary_open5,
}


def attach(m, psi=None):
    """Give kl0 machine M a PseudoPSI (a new one by default) and the SIMPOS
    models above.  -> the PseudoPSI."""
    m.csp = psi if psi is not None else PseudoPSI()
    models = dict(K.SIMPOS_MODELS)
    models.update(MODELS)
    m.models = models
    return m.csp
