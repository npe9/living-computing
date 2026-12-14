"""Stage 3 (OURS): sends in the held compiled packages, read with
psi/fepread/ptfread.py (read-only import): the eleven of psi/held.py PTF
plus papyrus's ten `.pak.1` (source.tar inside papyrus.tar.Z), served
to ptfread through a replaced held.ptf_bytes (in memory).

HEURISTIC (OURS, stated in the report): in a predicate's cell listing, a
`selector S/N` cell is a CLASS send to C when a pool reference
`#pkg##C` occurs after the previous selector cell (or the predicate
start); otherwise it is an instance send, untyped.  Each row also gives
the sending class's natures (a class inheriting a file class).
Writes OUT/ptf_sends.jsonl.
    python3 -I ptf_sends.py OUTDIR
"""
import json
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), *['..'] * 5))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(PIM, 'psi', 'fepread'))
sys.path.insert(0, os.path.join(PIM, 'psi'))
import heldread  # noqa: E402
import held  # noqa: E402
held.NONLOCAL = heldread.NONLOCAL
import ptfread as R  # noqa: E402

OUT = sys.argv[1]
SEL = re.compile(r'selector (\S+)/(\d+)')
REF = re.compile(r'pool\[[0-9a-f]+\] = #(\S+)')

extra = {}
pap = heldread.read_archive(os.path.join(heldread.NONLOCAL, 'ifs/solver-prover/simpos/papyrus.tar.Z'))
for m, raw in pap.items():
    if re.search(r'\.pak(\.\d+)?$', m, re.I):
        extra['papyrus:' + m.split('!')[-1]] = raw
orig = held.ptf_bytes


def ptf_bytes(pkg, root=None):
    if pkg in extra:
        return extra[pkg]
    return orig(pkg, root)


held.ptf_bytes = ptf_bytes
R.held.ptf_bytes = ptf_bytes
pkgs = list(held.PTF) + sorted(extra)
with open(os.path.join(OUT, 'ptf_sends.jsonl'), 'w') as f:
    for pkg in pkgs:
        try:
            cl = R.load(pkg)
        except Exception as e:  # noqa: BLE001
            print('LOAD FAIL', pkg, repr(e), file=sys.stderr)
            continue
        nsend = 0
        for c in cl:
            nat = list(getattr(c.t, 'natures', []) or [])
            f.write(json.dumps(dict(classdef=True, pkg=pkg, cls=c.id, natures=nat,
                                    preds=sorted({'%s/%d' % (p.name, p.arity) for p in c.preds}))) + '\n')
            for p in c.preds:
                try:
                    lines = R.listing(c, p)
                except Exception as e:  # noqa: BLE001
                    print('LIST FAIL', pkg, c.id, p.name, repr(e), file=sys.stderr)
                    continue
                refs = []
                for ln in lines[1:]:
                    m = REF.search(ln)
                    if m:
                        refs.append(m.group(1))
                        continue
                    m = SEL.search(ln)
                    if m:
                        addr = ln.split()[0]
                        f.write(json.dumps(dict(pkg=pkg, cls=c.id, natures=nat, pred='%s/%d' % (p.name, p.arity),
                                                kind=R.KINDS.get(p.kind, '?'), addr=addr,
                                                sel=m.group(1), ar=int(m.group(2)),
                                                recv_class=refs[-1] if refs else None,
                                                refs=refs)) + '\n')
                        nsend += 1
                        refs = []
        print(pkg, len(cl), 'classes', nsend, 'selector cells', file=sys.stderr)
