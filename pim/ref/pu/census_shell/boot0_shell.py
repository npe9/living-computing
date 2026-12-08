#!/usr/bin/env python3
"""Scratch measurement (not committed): pimm.py on the held ipl:boot0/0,
the device attached, from the start to the first "Shell>>" on the
device's log.

Route: u3e_atom.order's (whole boot0 body, top:go/4 included, the IPL's
list and .sav files served as ref_scsi.boot serves them), extended so
the kernel's own file requests are served as longrun_ipl --go --fep
serves them (kernel_file, home_listing, the scripted login). OURS here:
  - getb_unit switches 1 -> 2 at the first open that is not the IPL's
    list or a .sav (longrun uses 2 for the kernel, ref_scsi 1 for the IPL);
  - m.ahead = True (as longrun --go);
  - the alarm skip / idle loop as longrun_ipl.go.

    pypy3 boot0_shell.py OUT.pkl [LIMIT]
"""
import os
import pickle
import struct
import sys
import time

PIM = '/Users/npe/src/living-computing/pim'
sys.path.insert(0, os.path.join(PIM, 'ref', 'pimm'))
sys.path.insert(0, os.path.join(PIM, 'asm'))
import pimm  # noqa: E402
import fep as fepm  # noqa: E402
import ref_scsi as rs  # noqa: E402
import lockstep_ipll as ipll  # noqa: E402
import lockstep_cons as cons  # noqa: E402
import lockstep_file as lfile  # noqa: E402
import longrun_ipl as lr  # noqa: E402

OUT = sys.argv[1]
LIMIT = int(sys.argv[2]) if len(sys.argv) > 2 else 10 ** 12
T0, C0 = time.time(), time.process_time()

N = [0]                 # instructions (opname calls = one per instruction)
CNT = {}                # pc -> count
FIRST = {}              # pc -> first instruction index
CELL = {}               # pc -> (tag, value, pimm name, where)
SHAPE = {}              # (pc-kind key (t, op), tx, ty) -> [count, first]
EVENTS = []             # (instruction index, what)
CONS = []               # (instruction index, C/S line)
BUS = []                # (instruction index, B line)
EXC = []                # (instruction index, num, tag)
MARK = {}               # name -> first instruction index
OPREG = ('wait_atom', 'get_atom', 'put_atom')
WATCH = ('new_atom', 'supply_atom_number', 'unbound', 'new_module', 'scsi_init',
         'scsi_command', 'scsi_where', 'new_vector', 'halt')

Base = pimm.Machine


GEN = [0]               # heap-code generation (pimm_gc moves heap code)
NIMG = [0]
import pimm_gc  # noqa: E402
_collect = pimm_gc.collect


def collect(m):
    GEN[0] += 1
    EVENTS.append((N[0], 'gc %d' % GEN[0]))
    return _collect(m)


pimm_gc.collect = collect
MARKRED = {}


class M(Base):
    def opname(self, pc):
        i = N[0]
        N[0] = i + 1
        if i % 5000000 == 0:
            status()
        key = pc if pc < NCODE[0] else (pc, GEN[0])
        c = CNT.get(key)
        if c is None:
            CNT[key] = 1
            FIRST[key] = i
            name = Base.opname(self, pc)
            t, v = self.cells[pc]
            if pc < NIMG[0]:
                where = 'image'
            elif pc < NCODE[0]:
                where = 'stub'
            else:
                where = 'heap'
            CELL[key] = (t, v, name, where)
            for w in WATCH:
                if name.startswith(w) and w not in MARK:
                    MARK[w] = i
                    MARKRED[w] = self.reductions
        else:
            CNT[key] = c + 1
            t, v, name, where = CELL[key]
        # operand-tag shape (census.py's proxy, raw tags, no deref)
        reg = self.reg
        x = (v >> 24) & 31 if name.startswith(OPREG) else (v >> 16) & 255
        y = (v >> 8) & 255
        try:
            tx = reg[x][0]
        except Exception:
            tx = None
        try:
            ty = reg[y][0]
        except Exception:
            ty = None
        k = (pc if where == 'stub' else (t, (v >> 24) & 255), tx, ty)
        s = SHAPE.get(k)
        if s is None:
            SHAPE[k] = [1, i]
        else:
            s[0] += 1
        return name

    def exception(self, num, tag, *slots):
        EXC.append((N[0], getattr(self, 'pc', None), num, tag))
        return Base.exception(self, num, tag, *slots)


class Tr(list):
    def append(self, s):
        if len(s) == 1:
            return
        c = s[0]
        if c in 'CS':
            CONS.append((N[0], s))
        elif c == 'B':
            BUS.append((N[0], s[:80]))

    def many(self, c, n):
        pass


pimm.TERSE.add(Tr)


class Log(list):
    def append(self, item):
        list.append(self, (N[0], item))
        if 'Shell>>' in str(item[1]) and 'shell' not in MARK:
            MARK['shell'] = N[0]
            MARKRED['shell'] = m.reductions
            EVENTS.append((N[0], 'Shell>> logged'))


NCODE = [0]
m = M()
NIMG[0] = len(m.im.cells)
NCODE[0] = len(m.cells)
m.ahead = True
m.tr = Tr()
list_bytes = rs.words_bytes(ipll.list_words())
OPENED = []


def open_file(path):
    name = cons.ascii_of(struct.unpack('>%dH' % (len(path) // 2), path))
    OPENED.append((N[0], name))
    if name == rs.LIST:
        return list_bytes
    if name.startswith(rs.DIR):
        if name not in rs.FILES:
            rs.FILES[name] = rs.words_bytes(lfile.file_words(name[len(rs.DIR):]))
        return rs.FILES[name]
    if dev.getb_unit != 2:
        dev.getb_unit = 2
        EVENTS.append((N[0], 'getb_unit 2 at open of %r' % name))
        MARK['unit2'] = N[0]
    return lr.kernel_file(path)


dev = m.fep = fepm.Fep(open_file, list_dir=lr.home_listing)
dev.log = Log()
m.spawn(pimm.predicate(m.im, 'ipl', 'boot0/0'), [])
stop = None
polls = skips = alarms = idles = 0


def status(note=''):
    with open(OUT + '.status', 'w') as f:
        f.write('%d instr, %d reductions, %.0fs wall, %.0fs cpu, polls %d, alarms %d, idles %d %s\n'
                % (N[0], m.reductions, time.time() - T0, time.process_time() - C0, polls, alarms,
                   idles, note))


try:
    while True:
        try:
            m.run(limit=LIMIT)
        except pimm.Suspend:
            pass
        status()
        if 'shell' in MARK:
            stop = 'Shell>> logged; machine dry'
            break
        if m.scsi_poll():
            polls += 1
            skips = 0
            EVENTS.append((N[0], 'scsi_poll'))
            continue
        if m.alarm_var is not None:
            skips += 1
            if skips > 100:
                stop = '100 alarms in a row'
                break
            m.alarm_skip()
            alarms += 1
            EVENTS.append((N[0], 'alarm_skip'))
            continue
        skips = 0
        if not dev.idle():
            stop = 'nothing left to run, %d goals waiting, no scripted event' % m.nsusp
            break
        idles += 1
        EVENTS.append((N[0], 'fep idle event (scripted login/getl)'))
except RuntimeError as e:
    stop = 'RuntimeError %s' % e
except pimm.Unimplemented as e:
    stop = 'refused: %s at pc %s' % (e, getattr(m, 'pc', None))
except pimm.Fail as e:
    stop = 'Fail %s' % e
except fepm.FepError as e:
    stop = 'FepError %s' % e
except BaseException as e:
    import traceback
    stop = 'EXCEPTION %r at pc %s: %s' % (e, getattr(m, 'pc', None), traceback.format_exc()[-1500:])

wall, cpu = time.time() - T0, time.process_time() - C0
res = dict(n=N[0], reductions=m.reductions, steps=m.steps, stop=stop, wall=wall, cpu=cpu,
           nimg=len(m.im.cells), ncode=len(m.cells) if False else None,
           cnt=CNT, first=FIRST, cell=CELL, shape=SHAPE, events=EVENTS, cons=CONS, bus=BUS,
           exc=EXC, mark=MARK, opened=OPENED, polls=polls, alarms=alarms, idles=idles,
           builtin_waits=m.builtin_waits, goal_waits=m.goal_waits, nsusp=m.nsusp,
           scsi_commands=m.scsi_commands, scsi_deferred=m.scsi_deferred,
           fep_messages=list(dev.messages), fep_log=list(dev.log), fep_wire_n=len(dev.wire),
           fep_wire_kinds=[w[0] for w in dev.wire],
           markred=MARKRED, gen=GEN[0], nimg2=NIMG[0], ncode2=NCODE[0])
stale = 0
for key, (t, v, name, where) in CELL.items():
    if where != 'heap' and m.cells[key] != (t, v):
        stale += 1
    elif where == 'heap' and key[1] == GEN[0]:
        try:
            if m.cells[key[0]] != (t, v):
                stale += 1
        except Exception:
            stale += 1
res['stale'] = stale
try:
    res['console'] = cons.console([s for _, s in CONS])
except Exception as e:
    res['console'] = 'console decode failed %r' % e
with open(OUT, 'wb') as f:
    pickle.dump(res, f)
status('DONE stop=%s' % stop)
print('done: %d instructions, %d reductions, stop %s, %.0fs wall %.0fs cpu'
      % (N[0], m.reductions, stop, wall, cpu))
