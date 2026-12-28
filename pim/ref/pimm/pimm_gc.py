"""The garbage collector of the reference model (pimm.py), R7G.

INFERENCE / OURS, the whole of it.  What PIM/m's collector did is lost
with its firmware.  What is held:

  - the microcode entry of `collect_garbage` (23:77), 02d5-02d7, three
    microinstructions (`asm/mekbn.py --rtl 02d5 24`):
        MAR1<-R05; MDR1<-#wide; MDR2<-{ex_float tag,0}
        XR<-W1f; YR<-#34; MAR1<-MAR1 add_with_one MDR1
        W1f<-XR em2_19 YR; [MAR1]<-MDR2 | end
    It collects nothing itself: it writes one cell and changes the
    work register W1f, and ends.  READ: that much.  INFERENCE: W1f
    holds event or request flags and the collection is done later,
    outside the instruction, as VPIM does it (below).  So here
    `collect_garbage` sets a request and succeeds, and the collection
    is made at the next goal switch (pimm.py run, before the alarm is
    looked at), when no register holds anything live.
  - VPIM's collector (ANALOGY: a sibling's, not PIM/m's), TM-1044
    chapter 11 (`DOCUMENT/TM-1044.j/s11.tex`) and
    `src/functions/f_gc_in_cluster.psl.c`: a copying collector (the
    copy area scanned from its start to its end, S to B, the copied
    cell's old place given a forwarding mark, done when S reaches B),
    started from an event at a goal switch (f_RequestLocalGC, :68,
    sets the request; f_GCHandler_Sub collects), its roots the ready
    goal stack, the foster parents (shoen), the alarm timer's
    variable and the SCSI records among others
    (f_GCPreProcedure_Sub, :216-245: :221, :227, :239, :243).

Ours, each for want of PIM/m's:

  - The heap is [lo, hp): lo is the heap's first cell (pimm_layout
    HEAP) until the first collection.  The live cells are copied to
    the to-space, which starts at the heap's first cell when what
    could be live (hp - lo) fits below lo, else at hp (two halves
    that alternate, as a semispace collector's do; the first
    collection, with the boot's modules in the heap, copies above).
    Afterwards lo is where the to-space started and hp its end.
  - Roots, in this order: the ready queue, the merger's list and the
    goals made ready since the last pickup (each list in its order),
    the armed alarm's variable, set_heap_alert's armed Alarm (none
    before 2026-11-27, and none on any lockstep run), processor_profile's
    installed records while the profile is on (2026-11-30; none on any
    lockstep run), each SCSI
    command that waits for the device (its buffer, its CDB, its three output variables), then the
    current shoen (the last goal's: a unification the alarm makes
    before the next goal is taken makes its goal there).  Nothing else
    of the machine holds a heap address at a goal switch: the
    registers, the argument registers, the structure pointer and the
    work slots are dead then (each goal loads its registers from its
    record).  Neither are a bench's slots or the checkpoint's Loaded
    word roots: a collection while a bench holds heap words in its
    slots is not supported.
  - A forwarding mark is a from-space cell {GCFWD 3Dh, the new
    address}.  A goal, suspension or shoen record is copied with a
    header {GCHDR 3Ch, kind << 24 | length} before it in the to-space
    (kind 1 goal, 2 suspension, 3 shoen), because their link fields
    are addresses with the INT tag, found only by where they are.
    The headers stay in the heap, dead.  Neither tag is in PIMOS's
    tag table (debugger/inspector/tagtbl.kl1) or in the image.
  - A word's tag says what it points at: REF one cell, LIST two,
    VECTn n, a long vector its descriptor, three cells and the
    elements, a string its descriptor and words, MOD a module (its
    descriptor, then the cells: copied whole), COD the code of a
    predicate in a module (the module copied whole, the address moved
    with it; the module from the predicate head two cells before, as
    pimm.py i_code_to_predicate reads it), SHREC a shoen record, HOOK
    a suspension record.  A structure is copied once: one with
    cells already copied, each on its own (a reference to one of its
    cells was met first), is copied with each such cell's value in its
    place (a bound cell does not change, so two copies of it are one
    value), or, if that cell is an unbound variable, the variable
    itself, its copy made a reference to it (one variable stays one
    cell, and it is in the structure, where a reading of the structure
    finds it as it would without the collection); then every one of
    its cells forwards to its place in the copy.  A module, a string, a record or a long vector's
    descriptor partly copied is refused (the prompt checkpoint has no
    pointer into a module but MOD and COD: checked 2026-11-25).
  - A record's link to the next goal (G_LINK) is kept if that goal
    is copied, else it is 0 (a goal on no list has a stale link that
    is never read); a shoen's list of parked goals is copied with it,
    in order.  A goal only a dead variable could wake is not
    reached; since 2026-12-27 it is found and reported as a deadlock, as
    VPIM's collector does and as ref/native's gc.rs does (lost_goals,
    row 15 of docs/native_full_support.md), when its shoen takes the
    exception; else the shoen's count and the machine's count of
    suspended goals keep it, so that what the machine does next is what
    it would have done without the collection.
  - The collection writes are not traced (the M lines would be as
    many as the cells copied); one line is: `K gc LO HP TO TOP SUM`,
    the old heap's bounds, the new heap's, from the load address, and
    an FNV-1 checksum of the new heap's cells (tag, then value, each
    a 32-bit step), which the Bluespec's collector writes the same.

When memory runs out (stage 5, 2026-11-25; the owner's rule "it's okay
to infer what you don't have"): a collection is also made when the heap
reaches its limit, not only when collect_garbage asks.  What is held:

  - PIM/m (`M92`, FGCS'92 vol. 1 p. 430, 3.2): MRB reclamation leaves
    garbage it cannot reclaim, "Therefore, a PE may exhaust its local
    memory space and invoke a batch-mode garbage collector."  READ: the
    trigger is the local memory running out.
  - Pseudo PIM/m (psdpim SYSTEM.DIR/PIMM.PARAM, literature_gaps.md 1.2):
    "(kl1_heap_limit , 16'800)" a parameter; a "Copying GC" section
    with "Requested Words to GC"; the console's "Copying GC Memory
    Shortage : \\x words" (pimmcsp.ptf strings).  READ: a heap limit,
    and a shortage the collection can end in.  Its unit is not stated.
  - Multi-PSI/V2 (TR-469 pp. 5-6): "data cells are allocated to a half
    of the heap area, the active heap, until it is used up and the
    tracing garbage collector are invoked".
  - VPIM (ANALOGY, src/basics/bsc_heap_page.psl.c): the heap's end is
    the end of the half in use (b_InitCurrentHeapEndPtr :340-345); an
    allocation past the end less _HEAP_END_INSURANCE_OFST, 4096 words
    (:32), sets _PAGE_ALLOC_FAIL_EVENT (b_IfHeapLimitWarning, :86-90;
    an allocation of several pages past the end sets it too and fails
    soft, returning EOL, :197-200); between reductions the event handler then asks for the
    collection (f_event_handler_main.psl.c f_SelfIntHandler :272-274,
    f_RequestLocalGC); one past the end itself is "PANIC Heap
    Overflow" (:73-74).

Ours, from those: the limit is Machine.heap_limit (the core's RESTORE 5),
in cells, the size of the heap in use [lo, hp), 0 for none (the memory
alone bounds it, as before).  An allocation that takes hp - lo past
limit - HEAP_INSURANCE (pimm_layout, VPIM's 4096) sets the request
collect_garbage sets, so the collection is made at the next goal switch
as that one is; once the heap has been collected, an allocation past
the limit itself is the end ("heap full: past the heap limit", VPIM's
panic).  Before the first collection only the memory bounds the heap:
the boot's heap is the IPL's link, 77.86M cells of it garbage, made by
a model that reuses nothing (gap_analysis.md B8), and no limit a PIM/m
PE had would hold it.  A collection after which hp - lo is still past
limit - HEAP_INSURANCE ends the machine, after its K line ("gc: memory
shortage", the Pseudo PIM/m's console string).  Not modelled: the
free pools of M92 p. 427 (FVP/FLP/FGP), MRB reclamation, the limit's
unit and PIMM.PARAM's value, the two limits kl1_heap_limit_a/b.

Refused (pimm.Unimplemented): a pointer into the dead part of memory
below lo or at or above hp, a tag the collector does not know, the
to-space not fitting.
"""
import array
import collections
import itertools

import pimm
from pimm_layout import (G_LINK, G_STATUS, G_CODE, G_ARGN, G_ARGS, S_NEXT, S_GOAL,
                         SH_PARENT, SH_REPORT, SH_GOAL, SH_SIZE, SH_STATUS, HEAP,
                         HEAP_INSURANCE, SUSPENDED, TAKEN, TERMINATED, REMOVED)

GCHDR, GCFWD = 0x3c, 0x3d           # OURS: not in tagtbl.kl1
K_GOAL, K_SUSP, K_SHOEN, K_MERGER = 1, 2, 3, 4
FNV0, FNV_PRIME = 0x811c9dc5, 16777619

_IMMEDIATE = {pimm.INT, pimm.ATOM, pimm.UNDF, pimm.VECT0}
_IMMEDIATE_HIGH = {0x22, 0x23, pimm.PREDH, pimm.FLT}


def checksum(cells):
    h = FNV0
    for t, v in cells:
        h = ((h ^ t) * FNV_PRIME) & 0xffffffff
        h = ((h ^ v) * FNV_PRIME) & 0xffffffff
    return h


class Collector:
    # cells that move into a structure copied after them (a variable;
    # a PE adds its external cells, pimm_pe.py)
    VAR_TAGS = (pimm.UNDF, pimm.HOOK, pimm.MGHOK)

    def __init__(self, m):
        self.m = m
        self.mem = m.mem
        # E1: get and put as the dict's own methods, bound (the same
        # reads and writes, untraced as below), unless a subclass has
        # its own
        if type(self).get is Collector.get:
            self.get = dict.__getitem__.__get__(self.mem)
        if type(self).put is Collector.put:
            self.put = dict.__setitem__.__get__(self.mem)
        self.bulk = type(self).get is Collector.get and type(self).put is Collector.put
        self.base = m.load + HEAP
        self.lo = getattr(m, 'heap_lo', None) or self.base
        self.hp = m.hp
        live = self.hp - self.lo
        self.to = self.base if live <= self.lo - self.base else self.hp
        self.top = self.to                 # B: the next free to-space cell
        # which paths ran, for the tests (not machine state)
        self.counts = dict.fromkeys(('goal', 'susp', 'shoen', 'parked', 'module', 'code', 'string',
                                     'long_vector', 'mixed', 'merger', 'to_processor',
                                     'to_processor_packed',
                                     'mq', 'mwh', 'alarm', 'heap_alert', 'scsi',
                                     'cur_shoen',
                                     'taken', 'lost', 'lost_merger'), 0)
        stubs = m.stubs
        self.to_processor = {m.load + s['addr']: int(n[len('$to_processor'):])
                             for n, s in stubs.items() if n.startswith('$to_processor')}

    # ---- the cells -------------------------------------------------
    def get(self, a):
        return dict.__getitem__(self.mem, a)

    def put(self, a, w):
        dict.__setitem__(self.mem, a, w)

    def fwd(self, a):
        """The new address of from-space cell a, or None."""
        c = self.get(a)
        return c[1] if c[0] == GCFWD else None

    def now(self, a):
        """What the from-space cell a holds, from its copy if it has one."""
        c = self.get(a)
        return self.get(c[1]) if c[0] == GCFWD else c

    def where(self, a):
        """'static' below the heap, 'to' in the to-space so far (already
        a new address), 'from' in the from-space; else refused."""
        if a < self.base:
            return 'static'
        if self.to <= a < self.top:
            return 'to'
        if self.lo <= a < self.hp:
            return 'from'
        raise pimm.Unimplemented('gc: a pointer to %x, outside the heap [%x, %x)'
                                 % (a, self.lo, self.hp))

    def alloc(self, n):
        a = self.top
        self.top += n
        if self.top >= self.m.load + self.m.size or (self.to < self.lo and self.top > self.lo):
            raise pimm.Unimplemented('gc: the to-space is full')
        return a

    # ---- copying ---------------------------------------------------
    def data(self, a, n, head=0):
        """A structure of n data cells at a (the first `head` of them a
        descriptor, copied whole or not at all); its new address."""
        if self.where(a) != 'from':
            return a
        fw = [self.fwd(a + i) for i in range(n)]
        if all(f is not None for f in fw) and all(fw[i] == fw[0] + i for i in range(n)):
            return fw[0]
        if any(f is not None for f in fw[:head]):
            raise pimm.Unimplemented('gc: a descriptor at %x partly copied' % a)
        if any(f is not None for f in fw):
            self.counts['mixed'] += 1
        new = self.alloc(n)
        for i in range(n):
            c = self.get(a + i) if fw[i] is None else self.get(fw[i])
            if fw[i] is not None and c[0] & ~1 in self.VAR_TAGS:
                self.put(fw[i], (pimm.REF, new + i))     # the variable moves in
            self.put(new + i, c)
            self.put(a + i, (GCFWD, new + i))
        return new

    def block(self, a, n, what, key, header=None):
        """n cells at a copied whole (a module, a string, a record),
        after `header` if given; the new address of a."""
        if self.where(a) != 'from':
            return a
        f = self.fwd(a)
        if f is not None:
            if self.fwd(a + n - 1) != f + n - 1:
                raise pimm.Unimplemented('gc: %s at %x partly copied' % (what, a))
            return f
        self.counts[key] += 1
        if header is not None:
            self.put(self.alloc(1), header)
        new = self.alloc(n)
        if self.bulk and (a + n <= new or new + n <= a):
            # E1: the same writes as the loop below, in bulk (the two
            # ranges apart, so the order does not show)
            mem = self.mem
            cs = list(map(dict.__getitem__, itertools.repeat(mem), range(a, a + n)))
            bad = next((i for i, c in enumerate(cs) if c[0] == GCFWD), None)
            if bad is None:
                dict.update(mem, zip(range(new, new + n), cs))
                dict.update(mem, zip(range(a, a + n), zip(itertools.repeat(GCFWD),
                                                          range(new, new + n))))
                return new
        for i in range(n):
            c = self.get(a + i)
            if c[0] == GCFWD:
                raise pimm.Unimplemented('gc: %s at %x partly copied' % (what, a))
            self.put(new + i, c)
            self.put(a + i, (GCFWD, new + i))
        return new

    def module(self, a):
        c = self.now(a)
        if c[0] != pimm.CDESC or (c[1] >> 24) & 7 != 6:
            raise pimm.Unimplemented('gc: no module at %x: %r' % (a, c))
        return self.block(a, (c[1] & 0xffffff) + 1, 'a module', 'module')

    def code(self, c):
        """A code address (a predicate's first instruction) moved with
        its module."""
        if self.where(c) != 'from':
            return c
        h = self.now(c - 2)
        if h[0] != pimm.PREDH:
            raise pimm.Unimplemented('gc: code at %x has no predicate head' % c)
        mod = c - 2 - (h[1] & 0xffffff)
        self.counts['code'] += 1
        return self.module(mod) + (c - mod)

    def string(self, a):
        c = self.now(a)
        if c[0] != pimm.CDESC or (c[1] >> 24) & 7 not in (0, 3, 4, 5):
            raise pimm.Unimplemented('gc: no string at %x: %r' % (a, c))
        return self.block(a, (c[1] & 0xffffff) + 1, 'a string', 'string')

    def long_vector(self, a):
        if self.where(a) != 'from':
            return a
        c = self.now(a)
        if c != (pimm.VDESC, a + 3) and not (c[0] == pimm.VDESC and self.fwd(a) is not None):
            raise pimm.Unimplemented('gc: no long vector at %x: %r' % (a, c))
        self.counts['long_vector'] += 1
        return self.data(a, 3 + self.now(a + 1)[1], head=3)

    def goal(self, g):
        if self.where(g) != 'from':
            return g
        if self.m.deadlocks and self.now(g + G_STATUS)[1] & 3 == TAKEN and self.fwd(g) is None:
            # a record already taken to run (or a reported deadlocked goal)
            # that a hook left from a suspension on two or more variables
            # still names: only its status is read again, so its arguments
            # are not kept (gc.rs goal, row 15)
            self.counts['taken'] += 1
            new = self.block(g, G_ARGS, 'a goal record', 'goal', (GCHDR, K_GOAL << 24 | G_ARGS))
            self.put(new + G_ARGN, (pimm.INT, 0))
            return new
        n = G_ARGS + self.now(g + G_ARGN)[1]
        n += self.record_tail(g, n)
        return self.block(g, n, 'a goal record', 'goal', (GCHDR, K_GOAL << 24 | n))

    def record_tail(self, g, n):
        """The cells a subclass keeps after a goal record's arguments (a
        PE's priority, pimm_pe.py)"""
        return 0

    def goals(self, g):
        """A list of goal records linked through G_LINK, each copied, in
        order; the new address of the first."""
        first = None
        while g:
            new = self.goal(g)
            if first is None:
                first = new
            g = self.get(new + G_LINK)[1]       # the copy's link is not yet moved
        return first if first is not None else 0

    def susp(self, s):
        return self.block(s, 2, 'a suspension record', 'susp', (GCHDR, K_SUSP << 24 | 2))

    def shoen(self, sh):
        if self.where(sh) != 'from':
            return sh
        was = self.fwd(sh)
        new = self.block(sh, SH_SIZE, 'a shoen record', 'shoen', (GCHDR, K_SHOEN << 24 | SH_SIZE))
        if was is None and self.get(new + SH_GOAL)[1]:
            self.counts['parked'] += 1
            self.goals(self.get(new + SH_GOAL)[1])      # its parked goals, with it
        return new

    def merger(self, r):
        """A merger record (pimm.py MERGER_SIZE cells), copied with a
        header: its word 1 is {GOAL 3Ch, n}, GCHDR's tag."""
        return self.block(r, pimm.MERGER_SIZE, 'a merger record', 'merger',
                          (GCHDR, K_MERGER << 24 | pimm.MERGER_SIZE))

    def word(self, w):
        """The word with its address moved."""
        t, v = w
        k = t & ~1 if t < 0x20 else t
        if k in _IMMEDIATE or t in _IMMEDIATE_HIGH:
            return w
        if k == pimm.REF:
            return (t, self.data(v, 1))
        if k == pimm.LIST:
            return (t, self.data(v, 2))
        if pimm.VECT0 + 2 <= k <= pimm.VECT0 + 12:
            return (t, self.data(v, (k - pimm.VECT0) // 2))
        if k == pimm.VECT0 + 14:
            return (t, self.long_vector(v))
        if k == pimm.STRG:
            return (t, self.string(v))
        if k == pimm.HOOK:
            return (t, self.susp(v))
        if t == pimm.MOD:
            return (t, self.module(v))
        if t == pimm.COD:
            return (t, self.code(v))
        if t == pimm.SHREC:
            return (t, self.shoen(v))
        if t == pimm.MGHOK:
            return (t, self.merger(v))
        raise pimm.Unimplemented('gc: a word with tag %02x' % t)

    # ---- the scan --------------------------------------------------
    def fix_record(self, kind, r, n):
        get, put = self.get, self.put
        if kind == K_GOAL:
            st = get(r + G_STATUS)[1]
            if st >> 2:
                sh = self.shoen(self.m.load + (st >> 2))
                put(r + G_STATUS, (pimm.INT, (sh - self.m.load) << 2 | st & 3))
            code = get(r + G_CODE)[1]
            put(r + G_CODE, (pimm.INT, self.code(code)))
            for i in range(G_ARGS, n):
                put(r + i, self.word(get(r + i)))
            # (a TAKEN record copied short has no arguments: nothing to move)
            if code in self.to_processor and G_ARGS + self.to_processor[code] + 1 < n:
                # arg N + 1: {INT, the code}
                self.counts['to_processor'] += 1
                i = r + G_ARGS + self.to_processor[code] + 1
                w = get(i)
                if w[0] & ~1 == pimm.INT:
                    put(i, (pimm.INT, self.code(w[1])))
                else:
                    # the packed form of a goal of more than 11 arguments,
                    # {{INT, the code}, {INT, the arity}} (pimm.py
                    # i_enqueue_goal_to_processor, 2026-11-28): the
                    # vector was copied with the arguments above; its
                    # first element is the code
                    self.counts['to_processor_packed'] += 1
                    b = w[1]
                    put(b, (pimm.INT, self.code(get(b)[1])))
        elif kind == K_MERGER:
            # the merger record (pimm.py i_merge): the output, {GOAL, n}
            # left (its tag is GCHDR's, so the record has a header),
            # {FPREC, the foster parent's shoen record}, {MOD, m}, {INT, offset}
            put(r, self.word(get(r)))
            fp = get(r + 2)
            if fp[1]:
                put(r + 2, (fp[0], self.shoen(fp[1])))
            put(r + 3, self.word(get(r + 3)))
        elif kind == K_SUSP:
            nx = get(r + S_NEXT)[1]
            if nx:
                put(r + S_NEXT, (pimm.INT, self.susp(nx)))
            put(r + S_GOAL, (pimm.INT, self.goal(get(r + S_GOAL)[1])))
        elif kind == K_SHOEN:
            p = get(r + SH_PARENT)[1]
            if p:
                put(r + SH_PARENT, (pimm.INT, self.shoen(p)))
            put(r + SH_REPORT, self.word(get(r + SH_REPORT)))
            g = get(r + SH_GOAL)[1]
            if g:
                put(r + SH_GOAL, (pimm.INT, self.goal(g)))     # copied with the shoen
        else:
            raise pimm.Unimplemented('gc: header kind %d' % kind)

    def scan(self, p=None):
        p = self.to if p is None else p
        while p < self.top:
            t, v = self.get(p)
            if t == GCHDR:
                n = v & 0xffffff
                self.fix_record(v >> 24, p + 1, n)
                p += 1 + n
            elif t == pimm.CDESC:
                typ = (v >> 24) & 7
                p += 1 if typ == 6 else 1 + (v & 0xffffff)   # a module's cells are scanned
            elif t == pimm.VDESC:
                self.put(p, (t, p + 3))
                p += 3
            else:
                self.put(p, self.word((t, v)))
                p += 1

    # ---- the goals nobody can wake (row 15) -------------------------
    # OURS after HELD-SOURCE VPIM, functions/f_gc_in_cluster.psl.c
    # 600-816 (f_SweepOldAreaAndCopyPerpetualSuspendGoalToNewArea,
    # f_SiftToFindMaximalGoals_Sub, f_ReportMaximalGoals_Sub), the same
    # rules and order as ref/native's gc.rs lost_goals: a goal still
    # suspended in the old area, not copied, whose shoen was kept and has
    # not ended, could be woken by nobody; so is a merger with inputs left
    # and its output open that was not copied.  VPIM finds them by a sweep
    # of the old area; here the candidates are Machine.susp_known and
    # merger_known.  Each is copied, then the maximal ones sifted, from
    # the last down: a goal reachable through the hooks of a candidate's
    # arguments (a merger's output) waits on that one and is not reported.
    def lost_goals(self):
        m = self.m
        known, m.susp_known = m.susp_known, array.array('I')
        mknown, m.merger_known = m.merger_known, array.array('I')
        m.gc_lost, m.gc_lost_mergers = [], []
        if not m.deadlocks:
            return
        get, fwd = self.get, self.fwd
        lost, mlost = set(), set()
        for g in known:
            if not self.lo <= g < self.hp or fwd(g) is not None:
                continue
            t, st = get(g + G_STATUS)
            if t != GCFWD and st & 3 == SUSPENDED and st >> 2 and self.shoen_alive(m.load + (st >> 2)):
                lost.add(g)
        for r in mknown:
            if not self.lo <= r < self.hp or fwd(r) is not None:
                continue
            n, fp = get(r + 1), get(r + 2)
            if n[0] != GCFWD and n[1] and fp[1] and self.open_output(get(r)) and self.shoen_alive(fp[1]):
                mlost.add(r)
        if not lost and not mlost:
            return
        start = self.top
        new = [self.goal(g) for g in sorted(lost)]
        mnew = [self.merger(r) for r in sorted(mlost)]
        self.scan(start)
        cands, gone = set(new), set()
        for r in mnew:
            gone.update(self.reached([get(r)], cands))
        for g in reversed(new):
            if g not in gone:
                args = [get(g + G_ARGS + i) for i in range(min(get(g + G_ARGN)[1], 256))]
                gone.update(x for x in self.reached(args, cands) if x != g)
        m.gc_lost, m.gc_lost_mergers = [g for g in new if g not in gone], mnew
        self.counts['lost'], self.counts['lost_merger'] = len(m.gc_lost), len(mnew)

    @staticmethod
    def kind(t):
        return t & ~1 if t < 0x20 else t

    def open_output(self, o):
        """a merger's output still an unbound variable (one whose last
        input closed keeps its count at 1, and its output is [])"""
        for _ in range(1000):
            if self.kind(o[0]) != pimm.REF:
                break
            o = self.now(o[1])
        return self.kind(o[0]) in self.OPEN_TAGS

    OPEN_TAGS = (pimm.UNDF, pimm.HOOK)          # (a PE adds its external ones)

    def shoen_alive(self, sh):
        if self.where(sh) == 'from':
            sh = self.fwd(sh)
            if sh is None:
                return False
        return self.get(sh + SH_STATUS)[1] not in (TERMINATED, REMOVED)

    def reached(self, stack, cands):
        """the candidate goals reachable from the words through hooks"""
        out, seen_goal, seen, get = [], set(), set(), self.get
        while stack:
            t, v = stack.pop()
            k = self.kind(t)
            cells = 0
            if k == pimm.REF:
                cells = 1
            elif k == pimm.LIST:
                cells = 2
            elif pimm.VECT0 + 2 <= k <= pimm.VECT0 + 12:
                cells = (k - pimm.VECT0) // 2
            elif k == pimm.HOOK:
                while v and v not in seen:
                    seen.add(v)
                    h = get(v + S_GOAL)[1]
                    if h not in seen_goal:
                        seen_goal.add(h)
                        if h in cands:
                            out.append(h)
                        stack += [get(h + G_ARGS + i) for i in range(min(get(h + G_ARGN)[1], 256))]
                    v = get(v + S_NEXT)[1]
            if cells and self.to <= v < self.top:
                for i in range(cells):
                    if v + i not in seen:
                        seen.add(v + i)
                        stack.append(get(v + i))
        return out

    def keep_known(self):
        """the suspended goals and the mergers with inputs the collection
        kept: the next collection's candidates"""
        m = self.m
        sites, m.blt_sites = dict(m.blt_sites), {}
        raw, m.blt_known = m.blt_known, array.array('I')
        if not m.deadlocks:
            return
        for i in range(0, len(raw), 2):
            site = self.site(raw[i + 1])
            if site is not None:
                sites[raw[i]] = site
        get, p = self.get, self.to
        while p < self.top:
            t, v = get(p)
            if t == GCHDR:
                if v >> 24 == K_GOAL and get(p + 1 + G_STATUS)[1] & 3 == SUSPENDED:
                    m.susp_known.append(p + 1)
                elif v >> 24 == K_MERGER and get(p + 2)[1]:
                    m.merger_known.append(p + 1)
                p += 1 + (v & 0xffffff)
            elif t == pimm.CDESC and (v >> 24) & 7 != 6:
                p += 1 + (v & 0xffffff)
            else:
                p += 1
        for g, (md, off) in sites.items():
            g, md = (self.fwd(a) if self.lo <= a < self.hp else a for a in (g, md))
            if g is not None and md is not None and get(g + G_STATUS)[1] & 3 == SUSPENDED:
                m.blt_sites[g] = md, off

    def site(self, a):
        """{module, offset} of the built-in at a (from-space addresses), as
        pimm.py builtin_site finds them, or None"""
        h = a
        while self.mem.get(h, (0, 0))[0] not in (pimm.PREDH, GCFWD) or self.now(h)[0] != pimm.PREDH:
            h -= 1
            if h <= a - 0x100000:
                return None
        m = h - (self.now(h)[1] & 0xffffff)
        if m not in self.mem or self.now(m)[0] != pimm.CDESC:
            return None
        return m, a - m

    def links(self):
        """Each copied goal's G_LINK: its target's new address if it was
        copied, else 0."""
        p = self.to
        while p < self.top:
            t, v = self.get(p)
            if t == GCHDR:
                if v >> 24 == K_GOAL:
                    g = self.get(p + 1 + G_LINK)[1]
                    if g:
                        if not self.lo <= g < self.hp:
                            raise pimm.Unimplemented('gc: a goal linked to %x' % g)
                        f = self.fwd(g)
                        self.put(p + 1 + G_LINK, (pimm.INT, f if f is not None else 0))
                p += 1 + (v & 0xffffff)
            elif t == pimm.CDESC and (v >> 24) & 7 != 6:
                p += 1 + (v & 0xffffff)
            else:
                p += 1

    def goal_roots(self):
        """Goal lists a subclass adds (a PE's other ready entries,
        pimm_pe.py), copied right after the ready queue, as ref/native's
        gc.rs copies them."""

    def more_roots(self):
        """Roots a subclass adds (a PE's export table), copied before the
        scan."""

    def after_scan(self):
        """After the scan, the from-space still readable (a PE's import
        table: weak)."""

    def run(self):
        m = self.m
        # the roots
        rq, mq, mwh = self.goals(m.rq), self.goals(m.mq), self.goals(m.mwh)
        mwt = self.goal(m.mwt) if m.mwt else 0
        self.goal_roots()
        self.counts['mq'], self.counts['mwh'] = int(mq != 0), int(mwh != 0)
        alarm = self.word(m.alarm_var) if m.alarm_var is not None else None
        self.counts['alarm'] = int(alarm is not None)
        # set_heap_alert's Alarm (pimm.py i_set_heap_alert): a root, as
        # VPIM's HeapAlertVariable is (structures/str_gc_pre_post.psl.c
        # 2.11, s_CopyGCRootHeapAlertVar); copied after the alarm's
        halert = self.word(m.heap_alert_var) if m.heap_alert_var is not None else None
        self.counts['heap_alert'] = int(halert is not None)
        # processor_profile's installed records (pimm.py
        # i_processor_profile): roots, as VPIM's measurement record
        # pointer area is the firmware's (INFERENCE: str_gc_pre_post.psl.c
        # not read for it); copied after the heap alert's, and only
        # while the profile is on, so no other collection changes
        prof = getattr(m, 'profile_record', None)
        if prof is not None:
            prof = tuple(self.word(w) for w in prof)
        waiting = []
        for c in m.scsi_waiting:
            waiting.append((self.word(c['word']), self.word(c['cdbw']),
                            [self.word(o) for o in c['outs']]))
        self.counts['scsi'] = len(waiting)
        cur = self.shoen(m.shoen) if m.shoen else 0
        self.counts['cur_shoen'] = int(cur != 0)
        self.more_roots()
        self.scan()
        self.lost_goals()
        self.links()
        self.after_scan()
        self.keep_known()
        new_cells = [self.get(a) for a in range(self.to, self.top)]
        total = checksum(new_cells)
        # the from-space is dead: removed, so that a pointer into it
        # that the collector missed fails loud (KeyError) on the
        # reference; the to-space is kept where it is
        # (E1: the same pops, the loop in C)
        collections.deque(map(dict.pop, itertools.repeat(self.mem), range(self.lo, self.hp),
                              itertools.repeat(None)), maxlen=0)
        m.rq, m.mq, m.mwh, m.mwt = rq, mq, mwh, mwt
        if alarm is not None:
            m.alarm_var = alarm
        if halert is not None:
            m.heap_alert_var = halert
        if prof is not None:
            m.profile_record = prof
        for c, (w, cdbw, outs) in zip(m.scsi_waiting, waiting):
            c['word'], c['cdbw'], c['outs'] = w, cdbw, outs
        m.shoen = cur
        for pc in [pc for pc in m.names if pc >= HEAP]:
            del m.names[pc]
        line = 'K gc %d %d %d %d %08x' % (self.lo - m.load, self.hp - m.load,
                                          self.to - m.load, self.top - m.load, total)
        m.heap_lo, m.hp = self.to, self.top
        m.gc_count = getattr(m, 'gc_count', 0) + 1
        m.gc_counts = self.counts
        # every collection's paths summed, for the tests (not machine state)
        paths = getattr(m, 'gc_paths', None) or {}
        m.gc_paths = {k: paths.get(k, 0) + v for k, v in self.counts.items()}
        if getattr(m, 'gc_dump', None) is not None:     # a test's: the new heap, cell by cell
            m.gc_dump.append(new_cells)
        m.event(line)
        if m.heap_limit and self.top - self.to > m.heap_limit - HEAP_INSURANCE:
            # stage 5: the live heap leaves no room under the limit
            raise RuntimeError('gc: memory shortage: %d cells live, the limit %d'
                               % (self.top - self.to, m.heap_limit))
        return line


def collect(m):
    """One collection of m, by its class's collector if it names one
    (a PE, pimm_pe.py), else this one.  Deadlock detection's tables
    (pimm.py Machine.dl_tables: cell and record addresses, which the
    collection moves) are dropped after it: a deadlock that depends on
    what they held is then missed, never invented (OURS).  Then the goals
    and mergers the collection found nobody can wake are reported."""
    for k in ('susp_known', 'merger_known', 'blt_known'):       # (none in an older pickle)
        m.__dict__.setdefault(k, array.array('I'))
    m.__dict__.setdefault('blt_sites', {})
    r = getattr(m, 'Collector', Collector)(m).run()
    m.__dict__.pop('_dl_void', None)
    m.__dict__.pop('_dl_alone', None)
    m.report_lost()
    return r
