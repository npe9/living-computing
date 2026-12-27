#!/usr/bin/env python3
"""The PSI-III's garbage collector over kl0's heap model (S13, 2026-12-27).

PRINTED (TM-1021, "PIM/m front-end processor: GC method and its
evaluation", 1991, 2 pp; p35 = its first page):
- three built-ins, called by the OS's memory manager when needed (2.1):
  collect_stack_garbage (one process's stacks), collect_garbage (all of
  memory, word by word), collect_free_pages (unused pages given back);
- the heap is an old area (what survived the last GC) and a new area (used
  since), the border NHB, the New Heap Base (2.2, 3.1, Fig. 1);
- every built-in that writes to the heap enters an old cell in the heap
  trail when it writes a pointer to the new area there; a GC bit on the
  cell keeps it from being entered twice (3.1);
- marking starts from the process control blocks; a new-area GC then also
  marks from the old cells the heap trail holds, and slides the live cells
  from NHB to the heap top together (3.2);
- the modes of collect_garbage (Table 3): 1 the whole heap, NHB := the heap
  top; 2 the new area, NHB unchanged; 3 the new area, NHB := the heap top;
- the policy (3.2): normally the new area, mode 3 when code was made in the
  heap since the last GC and mode 2 otherwise; when the cells freed are not
  more than a set value, mode 1.
PRINTED (TR-213 p4): the GC starts when a request for a page finds none
free, and gives back unused stack pages before it collects cells.

OURS, the model:
- A heap cell block is a Python object that lives on the heap: an object, a
  string, a heap vector, a cell of a frozen list.  `Heap.old` and
  `Heap.new` are the two areas in address order, and they HOLD what is in
  them, so a dead block stays until a collection takes it out, as on the
  machine (before, Python freed it at once).  Python's memory does not
  move: sliding is the areas' order kept and the addresses counted again.
- A freed block is destroyed (its cells become SWEPT), not only forgotten:
  a root the marking missed would stop the program (Swept), not pass.
- Class slots, the clause store and the machines' tables are the system's:
  always scanned.  The code is counted in the heap (TM-1021 2.2), never
  collected.
- Blocks the host still holds (a drawing device's windows, a Python model
  in mid-call) are found by their reference counts and kept: `held`.  With
  STRICT they are not: for programs that are KL0 only (test_gc.py).
- Stacks: Python frees a dead stack cell itself.  What is left to collect
  is the trail (its entries hold cells nothing else reaches): an entry that
  no choice point can undo, or whose variable is unreachable, goes.
- The sizes are the PSI's (a word a cell, TM-388's descriptors): an object
  1 + its slots, a vector 1 + its elements, a list cell 2, a string 1 + its
  elements packed in 32-bit words, code its cells.
- LIMIT, FEW, PAGE: constants below, each labelled.

kl0.py is not edited but for the install line at its end: install() wraps
the constructors, freeze's copy, the heap-writing built-ins and
wake_hooks (the instruction boundary where a due collection runs).

    PSI_GC=off            no heap model at all (kl0 as before 2026-12-27);
                          so also with PSI_ENGINE=native (ref/psinative)
    PSI_GC_EVERY=N        debug: collect after every N blocks allocated (or, if
                          more, a 20th of the cells the last one marked), in
                          modes 3, 2, 3, ... with every 8th mode 1
    PSI_GC_STRICT=1       debug: a block only the host holds is freed too
    PSI_GC_LOG=FILE       one line per collection added to FILE
"""
import collections
import itertools
import os
import re
import sys
import time
import weakref

LIMIT = 1 << 24         # OURS: words allocated since the last GC that start one ("no page free")
FEW = 0.25              # OURS: TM-1021's "set value": freed / collected at or under it, mode 1 follows
PAGE = 1024             # words a page: HELD, pimmcsp csp_sys_init page_size/2 (psi/csp_machine.py)
MEMORY = 0x10000        # pages of memory: 64 Mw, INFERENCE as csp_machine.SYSTEM_REGISTERS[4]
STRICT = [bool(os.environ.get('PSI_GC_STRICT'))]
AREAS = ('system', 'heap', 'global', 'local', 'trail')      # TM-1021 Table 1's rows, in its order


class Swept(Exception):
    """A cell the collector freed was used: a root was missed."""


class _Swept:
    """What a freed block's cells become."""

    def _dead(self, *_a, **_k):
        raise Swept('a cell freed by the garbage collector was used')
    __getitem__ = __setitem__ = __iter__ = __len__ = __eq__ = __contains__ = __add__ = _dead
    __hash__ = None

    def __repr__(self):
        return '<swept>'


SWEPT = _Swept()


class Request(list):
    """In a machine's `wake`: a collection is due (with the woken hooks)."""

    def __bool__(self):
        return True


ESC = re.compile('<[0-9a-f]{4}>')


class Heap:
    def __init__(self, K):
        self.K = K
        self.old, self.new = {}, {}         # id -> block, in address order; NHB is where new starts
        self.trail = {}                     # id -> old block: the heap trail (a block once: the GC bit)
        self.machines = weakref.WeakSet()
        self.words = 0                      # allocated since the last GC (about: strings by their text)
        self.count = 0                      # blocks allocated since the last GC
        self.every = int(os.environ.get('PSI_GC_EVERY') or 0)
        self.log = os.environ.get('PSI_GC_LOG')
        self.limit = LIMIT
        self.busy = False
        self.asked = 0
        self.marked = 0                     # nodes marked by the last GC
        self.old_words = 0
        self.code = {}                      # template id -> its code's words
        self.stats = []                     # one dict per collection
        self.last = None

    @property
    def step(self):
        """debug: blocks between forced collections, N, or a 20th of what the
        last one marked (a large program's run would else be all GC)"""
        return max(self.every, self.marked // 20)

    # -- allocation ----------------------------------------------------------
    def due(self):
        return self.count >= self.step if self.every else self.words >= self.limit

    def alloc(self, o, n):
        self.new[id(o)] = o
        self.words += n
        self.count += 1
        if self.words >= self.limit or self.every and self.count >= self.step:
            if self.count >= self.asked:
                self.asked = self.count + 16        # a request may be lost (fail/0 clears wake): asked again
                self.ask()

    def ask(self):
        for m in self.machines:
            w = m.__dict__.get('wake')
            if type(w) is not Request:
                m.wake = Request(w or ())

    def size(self, o):
        K = self.K
        t = type(o)
        if t is K.Instance:
            return 1 + len(o.slots)
        if t is K.Vec:
            return 1 + len(o.args)
        if t is K.Cons:
            return 2
        n = len(o._codes) if o._codes is not None else len(ESC.sub('x', o._text))
        return 1 + (n * o.type + 31) // 32

    def frozen(self, t):
        """the cells freeze/2 made of a term (parts of it may be heap already)"""
        K, new, old = self.K, self.new, self.old
        todo = list(t.args) if type(t) is K.Vec else [t]
        while todo:
            t = K.deref(todo.pop())
            while type(t) in (K.Cons, K.Vec) and id(t) not in new and id(t) not in old:
                if type(t) is K.Vec:
                    self.alloc(t, 1 + len(t.args))
                    todo += t.args
                    break
                self.alloc(t, 2)
                h = K.deref(t.args[0])
                if type(h) in (K.Cons, K.Vec):
                    todo.append(h)
                t = K.deref(t.args[1])

    # -- the heap trail ------------------------------------------------------
    def wrote(self, block, value=None):
        """BLOCK had VALUE written into it: an old one that now points out of
        the old area is entered in the heap trail (TM-1021 3.1)"""
        k = id(block)
        if k in self.old and k not in self.trail and (value is None or self.points_out(value)):
            self.trail[k] = block

    def points_out(self, v):
        K = self.K
        v = K.deref(v)
        return id(v) not in self.old and isinstance(
            v, (K.Var, K.Cons, K.Vec, K.Instance, K.Str, K.Loc, K.StrAddr))

    # -- marking -------------------------------------------------------------
    def kids(self, o):
        """the terms O's cells hold, or () for a leaf"""
        K, t = self.K, type(o)
        if t is K.Var:
            return () if o.ref is None else (o.ref,)
        if t in (K.Cons, K.Vec):
            a = o.args
            return (a,) if type(a) is K.HeapPart else a
        if t is K.Instance:
            return o.slots
        if t in (list, tuple):
            return o
        if t in (dict, collections.defaultdict):
            return list(o.keys()) + list(o.values())
        if t is K.Frame:
            return (o.y, o.prev, o.cont)
        if t is K.Choice:
            return (o.alt, o.x, o.env, o.cont)
        if t is K.Syn:
            return (o.ops,)
        if t is K.Loc:
            return (o.vec,)
        if t is K.StrAddr:
            return tuple(getattr(o, s, None) for s in o.__slots__)
        if t is K.SubStr:
            return (o.root,)
        if t is K.HeapPart:
            return (o.root,)
        if t is K.HookUndo:
            return (o.var, o.prev)
        if t is K.OnBacktrack:
            return (o.goal, o.args)
        return ()

    def mark(self, roots, seen, area):
        """mark what ROOTS reach; SEEN: id -> object, of every node met; a
        block outside AREA (an old one in a new-area GC) is not entered"""
        K, kids = self.K, self.kids
        Var, Cons, Vec, Instance = K.Var, K.Cons, K.Vec, K.Instance
        leaf = {int, str, bool, type(None), float, bytes, K.Atom, K.ClassRef, K.Flt, K.Level, K.Barrier, K.Code}
        skip = self.old if area is self.new else ()
        todo = list(roots)
        pop, push, extend = todo.pop, todo.append, todo.extend
        while todo:
            x = pop()
            t = type(x)
            if t in leaf:
                continue
            k = id(x)
            if k in seen or k in skip:
                continue
            seen[k] = x
            if t is Var:
                push(x.ref)
            elif t is Cons:
                extend(x.args)
            elif t is Vec and type(x.args) is list:
                extend(x.args)
            elif t is Instance:
                extend(x.slots)
            else:
                extend(kids(x))

    def register_sets(self):
        """[(owner, registers)]: each machine's running registers, and those
        of its processes not running (the process control blocks)"""
        out = []
        for m in list(self.machines):
            if 'stack' in m.__dict__:
                m.__dict__.setdefault('pc', None)   # reset/0 leaves it to the send
                out.append((m, m.registers()))
            for p, r in list(m.saved.values()):
                out.append((p, r))
        return out

    def roots(self, sets):
        out = []
        for owner, r in sets:
            pc, x, env, cont, _b0, stack, _trail, S, _sender = r[:9]
            out += [owner, pc, x, env, cont, stack, S, r[9] if len(r) > 9 else None]
        for m in list(self.machines):
            out += [m.class_slots, m.pcb, m.hooked]
            out.append(getattr(m.lib, 'dynamic_clauses', None))
        return out

    # -- the trail (collect_stack_garbage) -----------------------------------
    def squeeze(self, r, seen):
        """a process's trail: the entries that no choice point can undo, and
        those whose variable nothing reaches, taken out -> them"""
        stack, trail = r[5], r[6]
        lowest = stack[0].trail if stack else len(trail)
        uses = None
        keep, at, out = [], [], []
        for i, v in enumerate(trail):
            at.append(len(keep))
            if i < lowest:
                out.append(v)
                continue
            if type(v) is self.K.Var and id(v) not in seen:
                if uses is None:
                    uses = collections.Counter(map(id, trail))
                # the trail's own references, `v`, enumerate's and getrefcount's
                if sys.getrefcount(v) - uses[id(v)] <= _VAR_REFS[0]:
                    out.append(v)
                    continue
            keep.append(v)
        at.append(len(keep))
        if out:
            for ch in stack:
                ch.trail = at[ch.trail]
            trail[:] = keep
        return out

    # -- what the host holds -------------------------------------------------
    def held(self, dead, area, seen):
        """of the unmarked blocks DEAD, those something outside the heap
        still refers to: CPython's own cycle test, over the blocks and the
        stack cells only they reach"""
        K = self.K
        nodes, inner = {}, collections.Counter()
        todo = list(dead)
        for o in dead:
            nodes[id(o)] = o
        o = None
        cells = (K.Var, K.Cons, K.Vec, K.Instance, K.Str, K.SubStr, K.Loc, K.StrAddr, K.HeapPart, list)
        while todo:
            o = todo.pop()
            t = type(o)
            ch = [o.args] if t in (K.Cons, K.Vec) else [o.slots] if t is K.Instance else self.kids(o)
            for x in ch:
                if type(x) not in cells:
                    continue
                k = id(x)
                if k in seen or k in self.old and area is self.new:
                    continue
                inner[k] += 1
                if k not in nodes:
                    nodes[k] = x
                    todo.append(x)
        del todo
        o = x = ch = None
        out = []
        for k, o in nodes.items():
            # the nodes table, `o`, items()' pair and getrefcount's argument; the
            # area's table and DEAD for a block
            extra = _NODE_REFS[0] + (2 if k in area else 0)
            if sys.getrefcount(o) - inner[k] > extra:
                out.append(o)
        return out

    # -- a collection --------------------------------------------------------
    def shared(self):
        """whether other machines run at the same time over this heap: the
        PSIs of a TCP/IP net are a thread each (psi/tcpip.py run), and one's
        registers cannot be read in the middle of another's instruction.
        OURS: nothing is collected then"""
        return sum(1 for m in list(self.machines) if getattr(m, 'tcpnet', None)) > 1

    def collect(self, mode):
        """collect_garbage(MODE) -> its figures (TM-1021 Tables 1, 3-5)"""
        if self.busy or self.shared():
            return self.last
        self.busy = True
        try:
            return self._collect(mode)
        finally:
            self.busy = False

    def _collect(self, mode):
        t0 = time.perf_counter()
        sets = self.register_sets()
        area = self.new if mode in (2, 3) else None
        if area is None:                    # the whole heap: one area
            self.old.update(self.new)
            area, self.old, self.new = self.old, {}, {}
        seen = {}
        self.mark(self.roots(sets), seen, area)
        if mode != 1:
            for b in self.trail.values():   # TM-1021 3.2: the old cells the heap trail holds
                self.mark(self.kids(b), seen, area)
        sizes = [len(r[6]) for _o, r in sets]
        dropped = [v for _o, r in sets for v in self.squeeze(r, seen)]
        for _o, r in sets:                  # the entries left keep their variables
            self.mark(r[6], seen, area)
        blocks = self.old if area is self.new else area
        after = self.stacks(seen, blocks, area, sets)
        n = len(seen)                       # what only the entries taken out reached
        self.mark(dropped, seen, area)
        gone = dict(itertools.islice(seen.items(), n, None))
        for k in gone:
            del seen[k]
        before = {k: v + after[k] for k, v in self.stacks(gone, blocks, area, ()).items()}
        before['trail'] = sum(sizes)
        n_dropped = len(dropped)
        del dropped, gone
        v = r = None
        dead = [o for k, o in area.items() if k not in seen]
        pinned = 0
        if dead and not STRICT[0]:
            hold = self.held(dead, area, seen)
            if hold:
                self.mark(hold, seen, area)
                n = len(dead)
                dead = [o for o in dead if id(o) not in seen]
                pinned = n - len(dead)
        t1 = time.perf_counter()
        # adopt what is heap but was never entered (a restored checkpoint)
        adopted = 0
        if mode == 1:
            for k, x in seen.items():
                if k not in area and self.is_heap(x):
                    area[k] = x
                    adopted += 1
        target = sum(map(self.size, area.values()))
        rest = self.code_words() + (self.old_words if mode != 1 else 0)
        before['heap'], after['heap'] = rest + target, rest + target
        freed = 0
        for o in dead:                      # sweep and slide: the order is kept
            freed += self.size(o)
            del area[id(o)]
            self.destroy(o)
        after['heap'] -= freed
        n_dead, self.marked = len(dead), len(seen)
        seen.clear()
        del dead
        if mode == 1:
            self.old, self.new = area, {}
        elif mode == 3:                     # NHB := the heap top
            self.old.update(area)
            self.new = {}
        if mode == 1:
            self.old_words = target - freed
        elif mode == 3:
            self.old_words += target - freed
        self.rebuild_trail(area, mode)
        t2 = time.perf_counter()
        code_new = self.code_made()
        s = dict(n=len(self.stats) + 1, mode=mode, target=target, live=target - freed, freed=freed,
                 blocks=n_dead, held=pinned, trail_dropped=n_dropped, heap_trail=len(self.trail),
                 adopted=adopted, mark=t1 - t0, compact=t2 - t1, total=t2 - t0, before=before,
                 after=after, code=code_new)
        self.words = self.count = self.asked = 0
        self.stats.append(s)
        self.last = s
        if self.log:
            with open(self.log, 'a') as f:
                f.write('%d %s %%(n)d: mode %%(mode)d, %%(target)d words, %%(freed)d freed (%%(blocks)d blocks), '
                        'held %%(held)d, trail -%%(trail_dropped)d, heap trail %%(heap_trail)d, %%(total).3f s\n'
                        % (os.getpid(), os.path.basename(sys.argv[0])) % s)
        return s

    def is_heap(self, x):
        K, t = self.K, type(x)
        return t in (K.Instance, K.Str) or t is K.Vec and x.heap is True or \
            t is K.Cons and getattr(x, 'frozen', False)

    def destroy(self, o):
        K, t = self.K, type(o)
        if t is K.Instance:
            o.slots = SWEPT
        elif t is K.Str:
            o._text, o._codes = None, SWEPT
        else:
            o.args = SWEPT

    def rebuild_trail(self, area, mode):
        """the heap trail after a collection: the old cells that still point
        out of the old area (to the new area in mode 2; to a variable or a
        stack term, which may yet be bound to a new block, in any mode)"""
        def out(b):
            return any(self.points_out(x) for x in self.kids(b))
        if mode == 2:
            self.trail = {k: b for k, b in self.trail.items() if out(b)}
            return
        look = self.old.items() if mode == 1 else list(self.trail.items()) + list(area.items())
        self.trail = {k: b for k, b in look if out(b)}

    def free(self):
        """system register 5: the free pages (HELD, IFS No.67 examds editor2/
        gc_checker.esp:21-26): MEMORY less what was in use after the last GC
        and what was allocated since"""
        used = self.words + (sum(self.last['after'].values()) if self.last else self.code_words())
        return max(0, MEMORY - -(-used // PAGE))

    # -- the memory manager's policy (TM-1021 3.2) ---------------------------
    def code_made(self):
        return sum(len(lib.templates) for lib in self.libs())

    def mode_now(self):
        if self.last is None:
            return 1
        return 3 if self.code_made() != self.last['code'] else 2

    def manage(self):
        """a page was asked for and none is free"""
        if self.every:                      # debug: each mode in turn
            n = len(self.stats) + 1
            return self.collect(1 if n % 8 == 0 else 3 if n % 2 else 2)
        s = self.collect(self.mode_now())
        if s['mode'] != 1 and s['freed'] <= FEW * s['target']:
            s = self.collect(1)
        return s

    # -- usage ---------------------------------------------------------------
    def libs(self):
        return list({id(m.lib): m.lib for m in list(self.machines)}.values())

    def code_words(self):
        n = 0
        for lib in self.libs():
            for t in lib.templates.values():
                w = self.code.get(id(t))
                if w is None:
                    w = self.code[id(t)] = sum(len(p.cells) for p in t.preds() if p is not None)
                n += w
        return n

    def stacks(self, cells, blocks, area, sets):
        """{area: words in use} of the areas but the heap (TM-1021 Table 1),
        from the CELLS marked (heap blocks, in BLOCKS or AREA, left out) and
        the register sets"""
        K = self.K
        Cons, Vec, Var, Frame, Choice = K.Cons, K.Vec, K.Var, K.Frame, K.Choice
        glob = local = 0
        for k, x in cells.items():
            t = type(x)
            if t is Var:
                glob += 1
            elif t is Cons:
                if k not in area and k not in blocks:
                    glob += 2
            elif t is Vec:
                if k not in area and k not in blocks:
                    glob += 1 + len(x.args)
            elif t is Frame:
                local += 3 + len(x.y)
            elif t is Choice:
                local += 7 + len(x.x)
        machines = list(self.machines) if sets else ()
        return {'system': sum(len(m.pcb) for m in machines) + 10 * len(sets) + sum(
                    len(v) for cs in {id(m.class_slots): m.class_slots for m in machines}.values()
                    for v in cs.values()),      # 10: the registers a process control block keeps
                'heap': 0, 'global': glob, 'local': local, 'trail': sum(len(r[6]) for _o, r in sets)}


def _calibrate_var(K):
    """getrefcount of a variable only a trail holds, as squeeze sees it"""
    trail = [object()]            # (not a Var: their numbers, `_G12`, must not move)
    for _i, v in enumerate(trail):
        return sys.getrefcount(v) - 1


def _calibrate_node(K):
    """getrefcount of an object only the nodes table holds, as held sees it"""
    nodes = {0: object()}
    for _k, o in nodes.items():
        return sys.getrefcount(o)


_VAR_REFS, _NODE_REFS = [0], [0]
HEAP = [None]


def free_pages(heap):
    """collect_free_pages: a page no area uses is free at once here (the
    host's memory), so what it gives back is the trails' (TR-213 p4 (1))"""
    seen = {}
    sets = heap.register_sets()
    heap.mark(heap.roots(sets), seen, None)
    return sum(len(heap.squeeze(r, seen)) for _o, r in sets) // PAGE


def install(K):
    """Put the heap model under kl0 (called at the end of kl0.py)."""
    # ref/psinative keeps its variables, frames and stacks in its own heap
    # (Rust frees them by count), which this model cannot walk: off there
    if os.environ.get('PSI_GC') == 'off' or os.environ.get('PSI_ENGINE') == 'native':
        models(K.SIMPOS_MODELS, K, None)
        return None
    if HEAP[0] is not None:
        return HEAP[0]              # (kl0.py run as a program is a second module: one heap)
    h = HEAP[0] = Heap(K)
    models(K.SIMPOS_MODELS, K, h)
    _VAR_REFS[0], _NODE_REFS[0] = _calibrate_var(K), _calibrate_node(K)

    inst_init = K.Instance.__init__

    def vec(self, args, heap=False):
        self.args, self.heap = list(args), heap
        if heap:
            h.alloc(self, 1 + len(self.args))

    def string(self, text, type=16):
        self._text, self._codes, self.type = text, None, type
        h.alloc(self, 2 + len(text) // 2)

    def instance(self, cid, slots):
        inst_init(self, cid, slots)
        h.alloc(self, 1 + len(slots))
    K.Vec.__init__, K.Str.__init__, K.Instance.__init__ = vec, string, instance

    set_codes = K.Str.set_codes

    def codes(self, cs):                    # a string made empty and then filled
        set_codes(self, cs)
        h.words += len(cs) // 2
    codes.__doc__ = set_codes.__doc__
    K.Str.set_codes = codes

    copy = K.frozen_copy

    def frozen_copy(t):
        f = copy(t)
        if f is not t and type(f) in (K.Cons, K.Vec):
            h.frozen(f)
        return f
    frozen_copy.__doc__ = copy.__doc__
    K.frozen_copy = frozen_copy

    M = K.Machine
    make = M.__init__

    def machine(self, *a, **k):
        make(self, *a, **k)
        h.machines.add(self)
    M.__init__ = machine

    # the built-ins that write to the heap (TM-1021 3.1)
    def writes(name, value):
        op = getattr(M, name)

        def wrapped(self, code, off, a, b, c, v):
            t = K.deref(self.x[a])
            x = self.x[value and {'b': b, 'c': c}[value]] if value else None
            op(self, code, off, a, b, c, v)
            h.wrote(t.vec if type(t) is K.Loc else t, x)
        wrapped.__name__, wrapped.__doc__ = name, op.__doc__
        setattr(M, name, wrapped)
    for name, value in (('op_set_vector_element', 'c'), ('op_set_first', 'b'), ('op_set_second', 'b'),
                        ('op_set_location_element', 'b'), ('op_set_subvector', None), ('op_slot_set', 'c')):
        writes(name, value)
    system_register = M.op_system_register

    def register(self, code, off, a, b, c, v):
        n = K.deref(self.x[a])
        if self.csp is None and n in (4, 5) and not c:     # (A, ^R as espc compiles it: INFERENCE)
            self.x[b] = MEMORY if n == 4 else h.free()
            return self.nxt(code, off)
        return system_register(self, code, off, a, b, c, v)
    register.__doc__ = system_register.__doc__
    M.op_system_register = register
    set_slot = M.set_slot

    def slot(self, obj, name, value):
        set_slot(self, obj, name, value)
        h.wrote(obj)
    M.set_slot = slot

    wake_hooks = M.wake_hooks

    def boundary(self):
        w = self.wake
        if type(w) is Request:
            self.wake = list(w) or None
            if h.due() and not h.busy and not h.shared():
                h.manage()
            if not self.wake:
                return False
        return wake_hooks(self)
    boundary.__doc__ = wake_hooks.__doc__
    M.wake_hooks = boundary
    if h.every:                             # debug: a request fail/0 or reset/0 drops is made again
        def again(name):
            op = getattr(M, name)

            def wrapped(self):
                op(self)
                if h.due():
                    self.wake = Request(self.wake or ())
            setattr(M, name, wrapped)
        again('fail')
        again('reset')
    return h


# -- the memory manager's methods (standin/memory_manager.esp) --------------
LABELS = {
    ('simpos##memory_manager', 'class', 'collect_garbage', 2):
        'PRINTED (TM-1021 2.1 and Table 3: the mode); a kl0 model of the built-in (HELD arity 1)',
    ('simpos##memory_manager', 'class', 'collect_stack_garbage', 3):
        'PRINTED (TM-1021 2.1: one process\'s stacks); HELD arity 2; the arguments (the process, then the '
        'entries taken out) INFERENCE',
    ('simpos##memory_manager', 'class', 'collect_free_pages', 2):
        'PRINTED (TM-1021 2.1: unused pages made free again); HELD arity 1; that its argument is the number of '
        'pages INFERENCE',
    ('simpos##memory_manager', 'class', 'statistics', 3):
        'OURS (selector): the last collection\'s figures under TM-1021\'s own row names (Tables 1 and 4)',
}


def table(s):
    """[(name, before, after)]: TM-1021 Table 1, then Table 4's rows"""
    b, a = sum(s['before'].values()) or 1, sum(s['after'].values()) or 1
    rows = [('エリアの名称', 'GC直前(%)', 'GC直後(%)')]
    for k, name in zip(AREAS, ('システムエリア', 'ヒープエリア', '全グローバルスタック', '全ローカルスタック',
                               '全トレールスタック')):
        rows.append((name, '%.2f' % (100 * s['before'][k] / b), '%.2f' % (100 * s['after'][k] / a)))
    n = s['target'] or 1
    return rows + [
        ('ヒープエリアGC対象領域', '%.1f' % (s['target'] / 1024), 'Kword'),
        ('上記エリア中の有効セル', '%.1f' % (100 * s['live'] / n), '%'),
        ('マーキング実行時間', '%.1f' % (1000 * s['mark']), 'msec'),
        ('ヒープコンパクション実行時間', '%.1f' % (1000 * s['compact']), 'msec'),
        ('全実行時間', '%.1f' % (1000 * s['total']), 'msec')]


def models(table_, K, h):
    C = 'simpos##memory_manager'

    def arg(m, i, what, low, high):
        n = K.deref(m.x[i])
        if not isinstance(n, int) or not low <= n <= high:
            raise K.Refusal('built-in', '%s(%r)' % (what, n))
        return n

    def garbage(m):
        mode = arg(m, 0, 'collect_garbage', 1, 3)
        if h is not None:                   # PSI_GC=off: nothing is collected
            h.collect(mode)
        return m.proceed()

    def stack_garbage(m):
        if h is None:
            return m.proceed() if m.unify(m.x[1], 0) else m.fail()
        p = K.deref(m.x[0])
        sets = h.register_sets()
        r = [r for o, r in sets if o is p] or [m.registers()]
        seen = {}
        h.mark(h.roots(sets), seen, None)
        return m.proceed() if m.unify(m.x[1], len(h.squeeze(r[0], seen))) else m.fail()

    def pages(m):
        return m.proceed() if m.unify(m.x[0], free_pages(h) if h else 0) else m.fail()

    def statistics(m):
        import esp_reader
        if h is None or h.last is None:
            return m.fail()

        def string(t):
            s, codes = K.Str(''), []
            for c in t:                     # kanji by their JIS codes, the rest as any text
                k = c.encode('euc_jp')
                codes += [(k[0] & 0x7f) << 8 | k[1] & 0x7f] if len(k) == 2 else esp_reader.text_codes(K, c)
            s.set_codes(codes)
            return s
        columns = K.NIL
        for col in reversed(list(zip(*table(h.last)))):
            items = K.NIL
            for t in reversed(col):
                items = K.Cons(K.Vec([string(t), 0]), items)
            columns = K.Cons(items, columns)
        title = string('GC %d  mode %d' % (h.last['n'], h.last['mode']))
        return m.proceed() if m.unify(m.x[0], title) and m.unify(m.x[1], columns) else m.fail()

    table_[(C, 'class', 'collect_garbage', 2)] = garbage
    table_[(C, 'class', 'collect_stack_garbage', 3)] = stack_garbage
    table_[(C, 'class', 'collect_free_pages', 2)] = pages
    table_[(C, 'class', 'statistics', 3)] = statistics
