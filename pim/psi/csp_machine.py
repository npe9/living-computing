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
  SIMPOS     binary_file open/5 (the loader's first try, @59d-5c7): the
             UNIX-path case fails (below); P5b step 4 (ipl): a SIMPOS path
             opens a file of SIMPOS_FILES placed in the mounted tree
             (place()), then size/2, new_buffer/3, read/1, get_data/2.
  blt c1/c4  (step 4) area_top_pointer / area_size_limit of a context
             (PseudoPSI.area_register), set by the memory_manager
             request set_pe_code_area_top (submit/3, OURS model).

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

# P5b step 4 (ipl): the SIMPOS files the micro loader opens by binary_file
# open/5, absolute path -> (archive under docs/nonlocal, member).
# HELD-SOURCE for the names: psdpim/SYSTEM.DIR/boot.init's ipl line,
# `ipl(on, "pimos:pimm_ipl.kbn", "pimos:pimm_ipl.sym")`; the logical name
# pimos is >sys>csp>PIMOS.DIR (HELD: psdpim/INSTALL.DIR/login.com's
# define).  The bytes are the only pimm_ipl.kbn/.sym held (pimosobj.tar.Z
# object/, the same file asm/kbn.py reads).  INFERENCE: the placement in
# PIMOS.DIR (no held INSTALL line copies PIMOS's objects; boot.init and
# login.com together put them there).  place(m) adds them to the mounted
# tree (psi/simpos_fs.py leaves PIMOS.DIR empty).
SIMPOS_FILES = {
    '>sys>csp>PIMOS.DIR>pimm_ipl.kbn': ('pimosobj.tar.Z', 'object/pimm_ipl.kbn'),
    '>sys>csp>PIMOS.DIR>pimm_ipl.sym': ('pimosobj.tar.Z', 'object/pimm_ipl.sym'),
}


def place(m, psi=None):
    """Add SIMPOS_FILES to the tree simpos_fs.mount made on M, as
    binary_file instances of version 1 (as mount makes its files; OURS)."""
    psi = psi or m.csp
    root = m.get_slot(K.ClassRef('simpos##directory'), 'root')
    for path, hit in sorted(psi.simpos_files.items()):
        dpath, base = path.rsplit('>', 1)
        d = m.fs_lookup(root, dpath, 0)
        if d is None:
            raise K.Refusal('files', 'place: no directory %s' % dpath)
        import held
        size = len(hit) if isinstance(hit, bytes) else held._cached(hit[0]).getmember(hit[1]).size
        f = K.make_instance(m, 'simpos##binary_file')
        m.set_slot(f, 'name', K.Str(base))
        m.set_slot(f, 'version', 1)
        m.set_slot(f, 'size', size)
        m.set_slot(f, 'full_name', K.Str('%s.%d' % (path, 1)))
        m.set_slot(f, 'directory', d)
        m.set_slot(d, 'entries', K.Cons(K.Vec([K.Str(base), f]), m.get_slot(d, 'entries')))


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
        'file by a UNIX path and ipl\'s by SIMPOS logical names ("pimos:pimm_ipl.kbn").  P5b step 4: a '
        'SIMPOS path is resolved in the mounted tree through the process\'s world (kl0 fs_lookup, as '
        'directory retrieve/3), and opens only a file whose bytes SIMPOS_FILES holds; File is the tree\'s '
        'binary_file itself (OURS); anything else refuses',
    ('simpos##standard_io_buffer', 'instance', 'putf', 3):
        'INTERPOLATED (selector and order HELD, csp_standard_io putf/3 @5f-6a; the directives \\s and \\q '
        'from pimmcsp\'s held format strings; text kept, OURS)',
    ('simpos##standard_io_buffer', 'instance', 'putf', 2): 'INTERPOLATED (as putf/3, no arguments)',
    ('simpos##standard_io_buffer', 'instance', 'putb', 3):
        'INTERPOLATED (selector and order HELD, csp_standard_io putl/2 @d1-da; body OURS)',
    ('simpos##standard_io_buffer', 'instance', 'putc', 2): 'INTERPOLATED (selector HELD, putc/2 @e2-ea; body OURS)',
    ('simpos##standard_io_buffer', 'instance', 'getb', 3):
        'INTERPOLATED (selector and order HELD, flash/1 @8d-97; emptying the buffer and failing when empty OURS)',
    ('simpos##binary_file', 'instance', 'size', 2):
        'INTERPOLATED (selector and order HELD, $or$4/4 @5b5-5b8: :size(File, Size); Size in bytes OURS, '
        'since the loader asks new_buffer(Size, 8) and reads the whole file)',
    ('simpos##binary_file', 'instance', 'new_buffer', 3):
        'INTERPOLATED (selector and order HELD, @5b9-5bd: :new_buffer(File, Size, 8); only width 8 is '
        'witnessed; body OURS)',
    ('simpos##binary_file', 'instance', 'read', 1):
        'INTERPOLATED (selector HELD, @5be-5c0; the file\'s first Size bytes into the buffer, body OURS)',
    ('simpos##binary_file', 'instance', 'get_data', 2):
        'INTERPOLATED (selector and order HELD, @5c1-5c4: :get_data(File, Data); Data a new 8-bit string, '
        'the kind the UNIX branch\'s read_unixfile/2 gives; body OURS)',
    ('simpos##memory_manager', 'class', 'submit', 3):
        'INTERPOLATED (selector and order HELD, pseudo_memory set_code_area_top/3 @15b-160: '
        ':submit(Class, set_pe_code_area_top, {N, A}); SIMPOS\'s memory manager is not held.  Body OURS: '
        'the top pointer of areas 12 and 14 of context N := A, exactly what set_code_area_top/3 reads back '
        'with blt c1 and checks at @163-16e (INFERENCE from that check).  P5b step 5: '
        'set_pe_system_area_top {N, S} (set_pe_system_area_top/3 @4a-51) sets the size of area 10 of '
        'context N to S, and allocate_kl1_network_area {P, 3, Area, S} (get_kl1_network_area_environment/2 '
        '@219-222) the size of area 3 of context P to S and Area!in_use to on: what each caller reads back '
        'at once with blt c3 and checks (@54-56 equal; @228-22b unified); any other request refuses)',
    ('csp_impl##console', 'instance', 'input_data', 2):
        'OURS (the CSP/main pmacs_window_process is not run; its input is recorded)',
    ('simpos##process', 'instance', 'is_terminal_process', 1):
        'INTERPOLATED (selector HELD, pseudo_pe_process $or$0/1 @313-319: `\\+ :is_terminal_process(P)` on '
        'the creating process (process self/2 @21-25), so create/3 goes on only when it fails; that it '
        'fails for the CSP main program\'s process is INFERENCE from the boot needing it.  Body OURS: fails)',
    ('simpos##area', 'class', 'get_common_heap_area', 3):
        'INTERPOLATED (selector and order HELD, pseudo_memory get_kl1_network_area_environment/2 @20f-214: '
        ':get_common_heap_area(#area, 3, Area); then Area!process_no and Area!in_use are read @215-227. '
        'Body OURS: one area instance per number, made once, process_no the CSP\'s own context 0)',
}


# The size limit of every area of a pseudo PE's context, in 1024-word
# pages (blt c4, area_size_limit).  OURS: 16 M words, a PE's local memory
# (M92 p. 426, the figure ref/pu/u3e_ipl.py's VECTOR_LIMIT cites); no held
# word gives the pseudo PE's.  Discriminated only as 'larger than the
# pages the loader asks for' (set_code_area_top/3's blt 66).
AREA_LIMIT = 0x4000

# The system registers of the CSP's own PSI-III that the held CSP reads
# (blt 91, SYSREG in the held microcode's mnemonic table; P5b step 5).
# Register 4 is the machine's memory size in pages: HELD-SOURCE meaning,
# IFS exper-apps/pimos/examds.tar.Z examds/editor2/gc_checker.esp:21-26
# (`system_register(4,Sys4), system_register(5,Sys5), ... P is S5/S4*100.0,
# % free memory per system memory`), with register 5 the free pages
# (kappa2.tar.Z kappa2/user_if/pb/pcn.esp:70-74, its difference printed
# as `\qpages`).  The VALUE is INFERENCE: 64 Mw, the PSI-III's largest
# main memory (Nakashima's thesis p.123, docs/psi_microword.md §3b), in
# 1024-word pages (HELD-SOURCE: csp_sys_init page_size/2 @120-121
# divides a word count by 0x400, and size_of_area5/2 goes through it).  No held word gives the Pseudo Multi-PSI
# CSP's own memory size.  The held reader, pseudo_csp_pes
# set_kl1_heap_limit/2 @dd-ee, takes Sys4 - 120 - size_of_area5 as the
# most the heap may be, and $or$0/3 @10a-11d keeps PIMM.PARAM's
# kl1_heap_limit unless it exceeds half of that: with this value the
# PARAM's figure is kept (discriminated only as 'large enough').
SYSTEM_REGISTERS = {4: 0x10000}

# Physical word 5 and the per-context blocks it bases (P5b step 5, owner
# decision 2026-12-03).  HELD-SOURCE, the ROLE: the CSP addresses word 5 +
# (N << 8) + I for hardware context N (pimmcsp##pseudo_mpc read_pcb/4
# @843-852, write_pcb/4 @8b4-: the PCB, I < 32 by pseudo_pe_process
# pcb_entry/4; do_set_epcb/4 @2e7-2ef + 0x40, the EPCB; start_code/2
# @2a0-2a8 and set_start_code/2 @2ae-2b6 + 0x70, the start code;
# do_get_acb/4 @2f5-2fd and do_set_acb/4 @305- + 0xd8, the ACB).  The
# held PSI-III firmware reads the same word: syspsi loads MAR1 := 5 (the
# EM1 immediate on S1, SC1F 5) and reads it in the PCB entry (blt 90,
# sysidat 0x190 -> 4410, at 4417-4418) and the EPCB entry (blt 93 ->
# 445f, at 4462-4463), and in 38 more words reached from chgPROC,
# EXHTB/stEXHTB, TRAP, the area registers (ARTOPPT, stARSZ), PHYADR/GAWRD
# and the garbage collector (csp_boundary.md §11; csp_pmp.word5_search()).  So blt 90/94's PCB is
# the block's first 32 words: kl0's Machine.pcb is aliased onto them
# here (one store; PseudoPSI.read_physical / write_physical).
# The VALUE is OURS: searched, not found (csp_boundary.md §11): no syspsi
# word writes word 5 (48ff, the one write in a word that loads MAR1 := 5,
# writes the MAR of the word before, as ref/pu/pu.py's CCF rule reads
# old[MAR]); of the 78 memory operations of sysinit's initialisation
# microprogram (5000-523f; 7000-705d has none), two take an immediate
# address loaded in the word before (2b written at 503e, 8 read at 515d),
# none 5; the others take register or ALU addresses, not resolved without
# running it (psi/csp_pmp.py word5_search(), pinned in test_csp_pmp.py).
# 0x8000 is chosen clear of every physical word the CSP otherwise names
# (a1, 4a02), 64 blocks of 0x100 words (context numbers 0..62, TR-055 p5).
SYSTEM_AREA_POINTER = 5
CONTEXT_BLOCKS = 0x8000          # OURS
CONTEXT_BLOCK = 0x100            # HELD-SOURCE (the shift by 8 above)
CONTEXT_BLOCK_COUNT = 64         # OURS bound (63 contexts, TR-055 p5)
PCB_WORDS = 32                   # HELD-SOURCE (pcb_entry/4's index < 32)
EPCB_OFFSET = 0x40                # HELD-SOURCE (do_set_epcb/4 @2e7-2ef + 0x40)
EPCB_WORDS = 0xac                 # HELD-SOURCE: pseudo_pe_process epcb_entry/5 @6f-71 checks 0 =< I < 0xac
# which built-in reads each area value (the census built-ins, 2026-12-31)
AREA_READERS = {'top': 'c1', 'size': 'c3', 'limit': 'c4', 'flags': 'c0', 'page_map_base': 'c2'}

# The hardware context whose area 3 holds the KL1 network area (the area
# instance's process_no, P5b step 5).  OURS: the CSP's own context, 0; the
# pseudo PEs' contexts are 1, 2, ... (the context stand-in's numbering, pe_number_table).
# No held word gives it.
COMMON_HEAP_CONTEXT = 0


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
        # physical word 5: the base of the context blocks (CONTEXT_BLOCKS, OURS value)
        self.physical = {SYSTEM_AREA_POINTER: (0, CONTEXT_BLOCKS)}
        self.machine = None       # the kl0 Machine (attach()), for the PCB alias
        self.pcb_alias = True     # the block's PCB words are kl0's Machine.pcb
        self.writes = []          # every blt 83, in order: (ctx, addr, tag, value)
        self.files = dict(FILES if files is None else files)
        self.opened = []          # the paths opened, in order
        self.handles = {}         # id(unix_file instance) -> [instance, bytes, position]
        self.console = []         # the CSP's console text, flash by flash (OURS)
        self.completed = []       # the boot commands' completed/3 reports (OURS)
        self.simpos_files = dict(SIMPOS_FILES)   # SIMPOS path -> held bytes (P5b step 4)
        self.binaries = {}        # id(binary_file) -> [file, bytes, buffer size, bytes read]
        self.areas = {}           # (context, area) -> {'top': .., 'limit': ..} (step 4, OURS)
        self.requests = []        # memory_manager requests, in order (step 4)
        self.heap_areas = {}      # common heap area number -> simpos##area (step 5, OURS)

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

    # blt c1 / c4 (P5b step 4): the area registers of a context
    def area_register(self, ctx, area, which):
        """WHICH ('top' or 'limit') of area AREA of context CTX.  The
        limit of an area never set is AREA_LIMIT (OURS); a top never set
        refuses."""
        r = self.areas.get((ctx, area), {})
        if which == 'limit':
            return r.get('limit', AREA_LIMIT)
        if which not in r:
            raise K.Refusal('machine', 'blt %s: the %s of area %d of context %d was never set'
                            % (AREA_READERS.get(which, '?'), which, area, ctx))
        return r[which]

    # the census built-ins (2026-12-31): blt c7-cb set an area value of a
    # context, which blt c0-c4 read (OURS: recorded; no page map's words
    # are modelled)
    def set_area_value(self, ctx, area, which, value):
        self.areas.setdefault((ctx, area), {})[which] = value

    # blt 95 (census built-ins): a system register set, read by blt 91
    def set_system_register(self, n, value):
        self.__dict__.setdefault('system_registers', {})[n] = value

    # blt 78 / 79 (census built-ins): the register space, the CSP's "second
    # space" (csp_boundary.md §2: pseudo_mpc read_self/6 and write_self/5 at
    # 48 gevc, 49 mcr, 4a set_mcr, 4b reset_mcr; read_wcs/4 and write_wcs/4
    # at 30000+A / 40000+A for WCS 6800..7fff).  OURS: a store of what the
    # CSP wrote; a register never written refuses, since no held word has
    # been read for it yet (the WCS words are syspsi's: csp_boundary.md §11
    # "Next blockers" 1)
    def read_register(self, n):
        w = self.__dict__.setdefault('registers', {}).get(n)
        if w is None:
            raise K.Refusal('machine', 'blt 78: register %x never written (the register space is not read '
                            'from held firmware yet, csp_boundary.md §11)' % (n & 0xffffffff))
        return w

    def write_register(self, n, tag, value):
        if not 0 <= tag < 256:
            raise K.Refusal('machine', 'blt 79: tag %d is not a byte' % tag)
        self.__dict__.setdefault('registers', {})[n] = (tag, value)

    # blt 93 (census built-ins): EPCB word I of context N, the block word
    # 0x40 + I (do_set_epcb/4 @2e7-2ef; the held EPCB entry 445f reads
    # word 5: CONTEXT_BLOCKS above)
    def read_epcb(self, n, i):
        if not 0 <= n < CONTEXT_BLOCK_COUNT or not 0 <= i < EPCB_WORDS:
            raise K.Refusal('machine', 'blt 93: EPCB word %d of context %d out of range' % (i, n))
        return self.read_physical(CONTEXT_BLOCKS + n * CONTEXT_BLOCK + EPCB_OFFSET + i)

    def set_area_size(self, ctx, area, size):
        self.areas.setdefault((ctx, area), {})['size'] = size

    def common_heap_area(self, m, n):
        """The area instance for common heap area N (OURS: made once)."""
        a = self.heap_areas.get(n)
        if a is None:
            a = self.heap_areas[n] = K.new_instance(m.lib, 'simpos##area', m)   # constant slots only
            m.set_slot(a, 'process_no', COMMON_HEAP_CONTEXT)
        return a

    def set_area_top(self, ctx, area, top):
        self.areas.setdefault((ctx, area), {})['top'] = top

    # blt 91 (P5b step 5): a system register of the CSP's own PSI-III
    def system_register(self, n):
        """System register N (SYSTEM_REGISTERS); any other refuses."""
        set_ = self.__dict__.get('system_registers', {})
        if n in set_:
            return set_[n]
        if n not in SYSTEM_REGISTERS:
            raise K.Refusal('machine', 'blt 91: system register %d has no model value (csp_machine.'
                            'SYSTEM_REGISTERS)' % n)
        return SYSTEM_REGISTERS[n]

    # blt 72 / 73
    def context_block(self, addr):
        """(context, word) when ADDR lies in the per-context blocks that
        physical word 5 bases (CONTEXT_BLOCKS), else None."""
        k = addr - CONTEXT_BLOCKS
        if 0 <= k < CONTEXT_BLOCK * CONTEXT_BLOCK_COUNT:
            return divmod(k, CONTEXT_BLOCK)
        return None

    def read_physical(self, addr):
        blk = self.context_block(addr)
        if blk is not None and blk[1] < PCB_WORDS and self.pcb_alias and self.machine is not None:
            # the PCB words: kl0's blt 90/94 store (one store, see CONTEXT_BLOCKS)
            v = self.machine.pcb.get(blk)
            if v is None:
                raise K.Refusal('machine', 'blt 72: PCB word %d of context %d (physical %x) never written, '
                                'as blt 90 refuses it' % (blk[1], blk[0], addr))
            v = K.deref(v)
            if not isinstance(v, int):
                raise K.Refusal('machine', 'blt 72: PCB word %d of context %d holds %r, not an integer'
                                % (blk[1], blk[0], v))
            return (0, v)
        w = self.physical.get(addr)
        if w is None and blk is not None:
            # OURS: a block word never written reads {INT, 0}, as if the
            # firmware cleared the block when the context was made (crePROC
            # is not modelled); set_start_code/2 @2b5 keeps the tag it reads
            return (0, 0)
        if w is None:
            w = self.firmware.get(addr)
        if w is None:
            raise K.Refusal('machine', 'blt 72: physical word %x neither written by the CSP nor read from '
                            'held firmware (a question for syspsi/sysinit, csp_boundary.md §7)'
                            % (addr & 0xffffffff))
        return w

    def write_physical(self, addr, tag, value):
        blk = self.context_block(addr)
        if blk is not None and blk[1] < PCB_WORDS and self.pcb_alias and self.machine is not None:
            if tag != 0:
                raise K.Refusal('machine', 'blt 73: PCB word %d of context %d with tag %d (only integers '
                                'are modelled)' % (blk[1], blk[0], tag))
            self.machine.pcb[blk] = value
            return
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

    def simpos_file_bytes(self, path):
        """The bytes of the SIMPOS file PATH (absolute, no version), from
        the held archive SIMPOS_FILES names."""
        hit = self.simpos_files.get(path)
        if hit is None:
            raise K.Refusal('files', 'binary_file open/5: %s has no held bytes (psi/csp_machine.py '
                            'SIMPOS_FILES)' % path)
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
    # :open(Class, File, Path, input, immediate) (csp_micro_loader $or$4/4
    # @5a3-5aa, HELD order).  A UNIX path fails (the loader's UNIX branch
    # follows); a SIMPOS path (P5b step 4, ipl: boot.init's
    # "pimos:pimm_ipl.kbn") is resolved through the mounted tree and the
    # process's world (kl0 fs_lookup, as directory retrieve/3 does), and
    # opens only a file whose bytes the model holds (PseudoPSI.simpos_files)
    path = K.deref(m.x[1])
    if isinstance(path, K.Str) and path.text.startswith('/'):
        return m.fail()
    csp = _csp(m)
    if not isinstance(path, K.Str):
        raise K.Refusal('simpos', 'binary_file open/5 on %r' % (path,))
    mode, share = K.deref(m.x[2]), K.deref(m.x[3])
    if (mode, share) != (K.Atom('input'), K.Atom('immediate')):
        raise K.Refusal('simpos', 'binary_file open/5 with %r, %r: only input, immediate is witnessed'
                        % (mode, share))
    root = m.get_slot(K.ClassRef('simpos##directory'), 'root')
    node = m.fs_lookup(root, path.text, 0) if isinstance(root, K.Instance) else None
    if node is None or node.cid != 'simpos##binary_file':
        raise K.Refusal('simpos', 'binary_file open/5: %s is not in the mounted tree' % path.text)
    full = K.deref(m.get_slot(node, 'full_name')).text.rsplit('.', 1)[0]
    data = csp.simpos_file_bytes(full)
    csp.binaries[id(node)] = [node, data, None, None]
    m.set_slot(node, 'opened', K.Vec([mode, share], heap=True))
    return m.proceed() if m.unify(m.x[0], node) else m.fail()


def _binary(m, i, what):
    f = K.deref(m.x[i])
    h = _csp(m).binaries.get(id(f))
    if h is None or h[0] is not f:
        raise K.Refusal('simpos', 'binary_file %s: %r was not opened by open/5' % (what, f))
    return h


def binary_size2(m):
    # :size(File, Size) (@5b5-5b8).  OURS: Size in bytes (the loader then
    # asks new_buffer(Size, 8), 8-bit elements, and reads the whole file)
    h = _binary(m, 1, 'size/2')
    return m.proceed() if m.unify(m.x[0], len(h[1])) else m.fail()


def binary_new_buffer3(m):
    # :new_buffer(File, Size, 8) (@5b9-5bd).  OURS: a buffer of Size
    # elements of 8 bits; only that width is witnessed
    h = _binary(m, 2, 'new_buffer/3')
    n, w = K.deref(m.x[0]), K.deref(m.x[1])
    if w != 8 or not isinstance(n, int) or n < 0:
        raise K.Refusal('simpos', 'binary_file new_buffer/3 with %r, %r: only (Size, 8) is witnessed' % (n, w))
    h[2] = n
    return m.proceed()


def binary_read1(m):
    # :read(File) (@5be-5c0).  OURS: the file's first Size bytes into the buffer
    h = _binary(m, 0, 'read/1')
    if h[2] is None:
        raise K.Refusal('simpos', 'binary_file read/1 before new_buffer/3')
    h[3] = bytes(h[1][:h[2]])
    return m.proceed()


def binary_get_data2(m):
    # :get_data(File, Data) (@5c1-5c4).  OURS: Data a new 8-bit string of
    # the bytes read (the UNIX branch's read_unixfile/2 gives the same kind)
    h = _binary(m, 1, 'get_data/2')
    if h[3] is None:
        raise K.Refusal('simpos', 'binary_file get_data/2 before read/1')
    s = K.Str('', 8)
    s.set_codes(list(h[3]))
    return m.proceed() if m.unify(m.x[0], s) else m.fail()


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


def memory_manager_submit3(m):
    # :submit(Class, Request, Args) (pimmcsp##pseudo_memory
    # set_code_area_top/3 @15b-160: submit(set_pe_code_area_top, {N, A}),
    # N the context, A the new top masked by 3ffffff).  SIMPOS's memory
    # manager is not held.  OURS: set_pe_code_area_top sets the top pointer
    # of areas 12 and 14 of context N to A, the state set_code_area_top/3
    # reads back and checks at once (blt c1 @163-16e: both tops == A);
    # every other request refuses
    csp = _csp(m)
    req, args = K.deref(m.x[0]), K.resolve(m.x[1])
    if req == K.Atom('set_pe_code_area_top') and isinstance(args, K.Vec) and len(args.args) == 2 \
            and all(isinstance(a, int) for a in args.args):
        ctx, top = args.args
        csp.requests.append(('set_pe_code_area_top', ctx, top))
        for area in (12, 14):
            csp.set_area_top(ctx, area, top)
        return m.proceed()
    if req == K.Atom('set_pe_system_area_top') and isinstance(args, K.Vec) and len(args.args) == 2 \
            and all(isinstance(a, int) for a in args.args):
        # P5b step 5: pseudo_memory set_pe_system_area_top/3 @4a-56 reads
        # area 10's size back with blt c3 and checks it equal (blt 62)
        ctx, size = args.args
        csp.requests.append(('set_pe_system_area_top', ctx, size))
        csp.set_area_size(ctx, 10, size)
        return m.proceed()
    if req == K.Atom('allocate_kl1_network_area') and isinstance(args, K.Vec) and len(args.args) == 4 \
            and isinstance(args.args[0], int) and isinstance(args.args[1], int) \
            and isinstance(args.args[3], int):
        # P5b step 5: get_kl1_network_area_environment/2 @219-22b checks
        # Area!in_use \== off, then unifies area P's size (blt c3) with S
        proc, area, a, size = args.args
        csp.requests.append(('allocate_kl1_network_area', proc, area, size))
        csp.set_area_size(proc, area, size)
        m.set_slot(K.deref(a), 'in_use', K.Atom('on'))
        return m.proceed()
    raise K.Refusal('simpos', 'memory_manager submit/3 %r %r: only set_pe_code_area_top, '
                    'set_pe_system_area_top and allocate_kl1_network_area are modelled' % (req, args))


def process_is_terminal1(m):
    # :is_terminal_process(P) (module labels): the CSP's process is not one
    _csp(m)
    return m.fail()


def area_common_heap3(m):
    # :get_common_heap_area(#area, N, Area) (module labels)
    csp = _csp(m)
    n = K.deref(m.x[0])
    if not isinstance(n, int):
        raise K.Refusal('simpos', 'area get_common_heap_area/3 with %r' % (n,))
    return m.proceed() if m.unify(m.x[1], csp.common_heap_area(m, n)) else m.fail()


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
    ('simpos##memory_manager', 'class', 'submit', 3): memory_manager_submit3,
    ('simpos##area', 'class', 'get_common_heap_area', 3): area_common_heap3,
    ('simpos##process', 'instance', 'is_terminal_process', 1): process_is_terminal1,
    ('simpos##binary_file', 'instance', 'size', 2): binary_size2,
    ('simpos##binary_file', 'instance', 'new_buffer', 3): binary_new_buffer3,
    ('simpos##binary_file', 'instance', 'read', 1): binary_read1,
    ('simpos##binary_file', 'instance', 'get_data', 2): binary_get_data2,
}


def attach(m, psi=None):
    """Give kl0 machine M a PseudoPSI (a new one by default) and the SIMPOS
    models above.  -> the PseudoPSI."""
    m.csp = psi if psi is not None else PseudoPSI()
    m.csp.machine = m
    models = dict(K.SIMPOS_MODELS)
    models.update(MODELS)
    m.models = models
    return m.csp
