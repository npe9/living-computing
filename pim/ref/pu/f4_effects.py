#!/usr/bin/env python3
"""F4 (thirty-third milestone): where each pimf injection first has an effect
on the counted run of ipl:boot/0 (f4_count --boot).  OURS, a tool.

    pypy3 ref/pu/f4_effects.py            write effects.json beside the
                                          recorded checkpoint set (f4_ckpt)

Most pimf rules ask `'name' in pimf.INJECTED` long before the instruction at
which the answer changes anything, and the runs are 200M instructions long.
This pass runs pimf alone (the recorded run proved each of its boundaries
equal to the held words') from the start; an instruction that asks about a
name is run again with that name injected, and the two results are compared:

  hard   registers, memory or the next address differ, pimf raises, or both
         know XR and it differs: the counted run stops there or later
  soft   only pimf's W10 / XR shadows differ: the name's own shadow is kept,
         and it is tried at each instruction that reads one, until the two
         shadows are equal again

While a name has had no hard effect and has no shadow of its own, the injected
run's state IS the recorded run's, so `--inject NAME --boot` may start from the
checkpoint there.  effects.json holds, per name, the last such checkpoint
("from"), the first hard effect ("hard", or null) and the first soft one.
f4_ckpt.choose reads it; nothing is pinned from it.  A name asked outside
Machine.step (the start, the harness's events) is left out: its first question
decides (FIRSTQ).

Checks: the pass must end at the recorded run's matched count, or no file is
written; f4_ckpt uses a name's entry only when its first question here is the
recorded run's (a name asked on the held side too would differ).  OBSERVED 2026-12-19: the hard effects of 34 names equal the matched
counts of their counted runs from their first questions, and see f4.md.
"""
import json
import os
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import f4_count as F   # noqa: E402
import f4_ckpt as CK   # noqa: E402

pimf = F.pimf
FILE = 'effects.json'


class Asked(set):
    """pimf.INJECTED during the pass: the questions, and one name answered yes"""
    on, asked = None, []

    def __contains__(self, k):
        if k is not None and k == self.on:
            return True
        if self.on is None and k is not None:
            self.asked.append(k)
        return False


SHADOW = dict.fromkeys(('w10', 'w10_prev', 'xr_prev'))
READS, WRITES = [0], [0]


def _shadow_property(k):
    def get(self):
        READS[0] += 1
        return SHADOW[k]

    def put(self, v):
        SHADOW[k] = v
        if k == 'w10':
            WRITES[0] += 1
    return property(get, put)


JOURNAL = []


def _setM(self, a, v):
    a &= pimf.M32
    JOURNAL.append((a, self.s.mem.get(a)))
    self.s.mem[a] = (v[0], v[1] & pimf.M32)
    self.log['mem'].add(a)


def _snap(m):
    s = m.s
    return (dict(s.r), dict(s.an), s.w1f, s.istr, dict(s.flags), s.npc, m.xr, SHADOW['w10'], m.n,
            len(m.console))


def _put(m, x):
    s = m.s
    s.r.clear()
    s.r.update(x[0])
    s.an.clear()
    s.an.update(x[1])
    s.w1f, s.istr = x[2], x[3]
    s.flags.clear()
    s.flags.update(x[4])
    s.npc, m.xr, SHADOW['w10'], m.n = x[5:9]
    del m.console[x[9]:]


def _undo(m):
    for a, o in reversed(JOURNAL):
        if o is None:
            m.s.mem.pop(a, None)
        else:
            m.s.mem[a] = o
    del JOURNAL[:]


def effects(saved, stop=None):
    """(instructions run, {name: {from, hard, soft}}) over the whole run"""
    p, m = F.start(F.BOOT_ENTRY)
    asked = pimf.INJECTED = Asked(pimf.INJECTED)
    K = type(m)
    for k in SHADOW:
        SHADOW[k] = m.__dict__.pop(k, None)
        setattr(K, k, _shadow_property(k))
    K.setM = _setM
    todo = {f.pimf_name for f in F.INJECT_FNS.values() if getattr(f, 'pimf_name', None)}
    own, last, hard, soft, first, n = {}, dict.fromkeys(todo, 0), {}, {}, {}, 0
    grid = set(saved)
    while stop is None or n < stop:
        if n in grid:
            for nm in todo:
                if nm not in own:
                    last[nm] = n
        pc = m.npc
        CK.STEP[0] = n
        del asked.asked[:]
        if pc == F.IDLE_CELL:       # (f4_count.loop's idle, without the held side)
            p.w[0x1f] = m.s.w1f
            if m.s.mem.get(pc) == F.EXEC_SELF:
                pending = m.s.flags.get('slit_check') and m.s.w1f[1] & (F.PSTR_NET | F.PSTR_PKT | F.PSTR_ALARM)
                want = None if pending else F.reply_wanted(m)
                if want and want[1] is None:
                    F.EVENTS['replied'] = F.EVENTS.get('replied', 0) + 1
                    if F.deliver_reply(p, m):
                        break
                elif pending or not want and F.fire_alarm(p, m):
                    pass
                else:
                    break
        for k in asked.asked:       # asked by the harness: not judged here
            todo.discard(k)
            last.pop(k, None)
        del asked.asked[:], JOURNAL[:]
        pre = _snap(m)
        READS[0] = WRITES[0] = 0
        try:
            m.step()
        except pimf.Unreached:
            break
        for k in asked.asked:
            if k not in first:
                first[k] = n
        hit = todo.intersection(asked.asked) if asked.asked else set()
        if own:
            if READS[0] > 1:        # (Machine.step reads w10 once itself)
                hit |= set(own)
            else:
                for nm in [k for k in own if k not in hit]:
                    w = own[nm][1]
                    if WRITES[0] or w == SHADOW['w10']:
                        del own[nm]
                    else:
                        own[nm] = (m.xr, w)
        if hit:
            post = _snap(m)
            new = {a: m.s.mem[a] for a, _o in JOURNAL}
            old = {a: o for a, o in reversed(JOURNAL)}
            console = list(m.console[pre[9]:])
            for nm in hit:
                _undo(m)
                _put(m, pre[:6] + own.get(nm, pre[6:8]) + pre[8:])
                asked.on = nm
                try:
                    m.step()
                    r = _snap(m)
                except Exception:       # (any: a raise ends the injected run)
                    r = None
                asked.on = None
                if r is not None:
                    new2 = {a: m.s.mem[a] for a, _o in JOURNAL}
                    o = dict(old)
                    o.update({a: w for a, w in reversed(JOURNAL)})
                if r is None or r[:6] != post[:6] \
                        or any(new.get(a, o.get(a)) != new2.get(a, o.get(a)) for a in set(new) | set(new2)) \
                        or None not in (r[6], post[6]) and r[6] != post[6]:
                    hard[nm] = n
                    todo.discard(nm)
                    own.pop(nm, None)
                elif r[6:8] != post[6:8]:
                    own[nm] = r[6:8]
                    soft.setdefault(nm, n)
                else:
                    own.pop(nm, None)
            _undo(m)
            _put(m, pre)
            for a, w in new.items():
                m.s.mem[a] = w
            _put(m, post)
            m.console.extend(console)
        n += 1
    return n, {nm: {'from': last[nm], 'hard': hard.get(nm), 'soft': soft.get(nm), 'first': first.get(nm)}
               for nm in last}


def main():
    man = CK.manifest(F.BOOT_ENTRY, F.ckpt_flags(F.BOOT_ENTRY), check=not os.environ.get('F4_CKPT_ANY'))
    if man is None:
        print('f4_effects: no checkpoint set for this code (f4_count.py --boot records it)')
        return 2
    t0 = time.time()
    want = man['summary'] and man['summary']['matched']
    if want is None:                    # the recording still runs: up to its last checkpoint
        want = max(man['saved'])
    n, eff = effects(man['saved'], None if man['summary'] else want)
    if n != want:
        print('f4_effects: FAIL: pimf alone ends at %d, the recorded run at %d: no file' % (n, want))
        return 1
    path = CK.effects_path(F.BOOT_ENTRY)
    with open(path + '.new', 'w') as f:
        json.dump(dict(fingerprint=man['fingerprint'], upto=n, names=eff), f, indent=0, sort_keys=True)
    os.rename(path + '.new', path)
    print('f4_effects: %d instructions of pimf alone, %d names: %d with a hard effect, %d with a soft one'
          ' only, %d with none; %.0f s: PASS'
          % (n, len(eff), sum(e['hard'] is not None for e in eff.values()),
             sum(e['hard'] is None and e['soft'] is not None for e in eff.values()),
             sum(e['hard'] is None and e['soft'] is None for e in eff.values()), time.time() - t0))
    return 0


if __name__ == '__main__':
    sys.exit(main())
