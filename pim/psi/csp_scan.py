#!/usr/bin/env python3
"""The Pseudo PIM/m console processor (`pimmcsp.ptf`) against our
interpreter: the census ranked by cause, and a static scan of every place
its held code touches the machine.  Milestone P5b steps 1 and 2
(docs/pimos_roadmap.md §9; the write-up is docs/simpos/csp_boundary.md).
OURS (tooling); it reads the held package read-only and executes nothing
but kl0.py's census.

    python3 -I psi/csp_scan.py census [--tsv F]   kl0's census of pimmcsp, ranked by category
    python3 -I psi/csp_scan.py scan               the static scan: unnamed opcodes, machine
                                                  built-ins, sends to SIMPOS's system classes
    python3 -I psi/csp_scan.py boundary           the scan's machine rows, one per cell

THE CENSUS CATEGORIES (category(), each row of kl0.census_csp() in one)

  run       success, failure or exception: the method ran to an end
  machine   refused at a built-in that touches the PSI-III under the
            pseudo PEs (MACHINE below), or at area_address/3's 10 << 28
            (a machine address wider than the interpreter's witnessed
            31-bit integers; ref/pu reads it as a0000000)
  opcode    refused at another opcode with no row in kl0_opcodes.tsv
  simpos    a SIMPOS class not loaded / not held and not stood in
  standin   a stood-in SIMPOS class lacking the method sent
  files     the census mounts no file system (directory retrieve/3)
  artefact  a stop of the census's own receivers, not of the CSP: a slot
            still holding its template constant, an unbound receiver or
            argument, a method or slot that a mixin run alone lacks
            (its composing class supplies it), the step limit

MACHINE: the built-ins through which the CSP reaches the PSI-III that
runs the pseudo PEs.  None is named by a known-plaintext witness (blt 90
is; blt 94 is INFERENCE in kl0_opcodes.tsv); the meanings are INFERENCE
from the held cells cited in docs/simpos/csp_boundary.md §2.
"""
import collections
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, 'fepread'))
import kl0 as K  # noqa: E402
import ptfread as R  # noqa: E402

# opcode -> what the held cells suggest (INFERENCE; csp_boundary.md §2)
MACHINE = {
    ('blt', '72'): 'read a word of PSI-III memory at a physical address (read_wcs @5b5, the FEP buffer)',
    ('blt', '73'): 'write a word of PSI-III memory at a physical address (write_wcs @892)',
    ('blt', '78'): 'read a word in the 30000+A / 40000+A space, WCS addresses 6800..7fff (read_wcs @5c9)',
    ('blt', '79'): 'write a word in the 30000+A / 40000+A space (write_wcs @8a0)',
    ('blt', '82'): 'read a word of a pseudo PE process\'s memory by context number (read_pe_word @182)',
    ('blt', '83'): 'write a word of a pseudo PE process\'s memory by context number (write_pe_word @1b0)',
    ('blt', '90'): 'read a word of a context\'s hardware PCB (named, KNOWN-PLAINTEXT)',
    ('blt', '94'): 'write a word of a context\'s hardware PCB (named, INFERENCE)',
    # blt 81, read here as reading the console (csp_read_console_utility
    # read_console/2 @23) until KNOV (2026-12-09) named it level/1
    # (kl0_opcodes.tsv): not a machine access, so no longer listed
    ('blt', '93'): 'read an EPCB word of a context, two results (pseudo_pe_process epcb_entry/5 @72, trailer as 82)',
    ('blt', '91'): 'read a system value by index (pseudo_csp_pes set_kl1_heap_limit/2 @dd, index 4)',
    ('blt', 'c1'): 'read an area value of a context after memory_manager set_pe_code_area_top '
                   '(pseudo_memory set_code_area_top/3 @163, areas c and e)',
    ('blt', 'c3'): 'the same for area a / 3 (set_pe_system_area_top/3 @54, get_kl1_network_area_environment/2 @22a)',
    ('blt', 'c4'): 'the same, before the submit (set_code_area_top/3 @152, @155)',
}

# SIMPOS classes through which the CSP manages the pseudo PEs' processes
# and memory (the sends are listed by the scan, receiver paired INFERENCE)
SYSTEM_CLASSES = ('simpos##memory_manager', 'simpos##memory', 'simpos##area', 'simpos##process',
                  'simpos##context', 'simpos##boot_process')

ARTEFACT_CAUSES = ('receiver a slot constant', 'unbound argument', 'unbound receiver', 'no method',
                   'no slot', 'receiver not an object', 'would suspend', 'operand')


def category(row):
    """The census category of one kl0 census row (module docstring)."""
    _cid, _sec, _sel, outcome, cause, detail = row
    if outcome in ('success', 'failure', 'exception'):
        return 'run'
    if outcome == 'step limit':
        return 'artefact'
    if cause == 'opcode':
        key = tuple(detail.split()[:2])
        return 'machine' if key in MACHINE else 'opcode'
    if cause == 'built-in':
        if detail.startswith('shift_left 10 by 28'):
            return 'machine'
        return 'artefact'
    if cause == 'simpos':
        if 'no file system is mounted' in detail:
            return 'files'
        if '(not in the stand-in)' in detail or 'stand-in ancestors' in detail:
            return 'standin'
        if detail.startswith('slot ') or detail.startswith('send pimmcsp##'):
            return 'artefact'
        return 'simpos'
    if cause in ARTEFACT_CAUSES:
        return 'artefact'
    return cause


def ranked(rows):
    """{category: count} and the refusal keys within each category."""
    cats = collections.Counter(category(r) for r in rows)
    keys = collections.defaultdict(collections.Counter)
    for r in rows:
        c = category(r)
        if c == 'run':
            continue
        if r[3] == 'step limit':
            keys[c]['step limit'] += 1
        elif r[4] == 'simpos':
            keys[c][K.simpos_target(r[5]) if r[5].startswith('send ') else r[5].split(':')[0]] += 1
        elif r[4] == 'opcode':
            keys[c][' '.join(r[5].split()[:2])] += 1
        elif r[4] == 'built-in':
            keys[c][r[5].split(':')[0]] += 1
        else:
            keys[c][r[4]] += 1
    return cats, keys


def supplied(m, rows):
    """The census's 'no method' and 'no slot' rows checked against the
    held package: -> (rows, rows whose missing method or slot some
    pimmcsp class that inherits the class named supplies).  Such a stop
    is the mixin run alone, a census artefact (MEASURED here)."""
    users = collections.defaultdict(list)
    for cid in m.lib.templates:
        if cid.startswith('pimmcsp##'):
            co = m.lib.build(cid)
            for c in co.order:
                users[c].append(co)
    n = ok = 0
    for r in rows:
        if r[3] != 'refused' or r[4] not in ('no method', 'no slot'):
            continue
        n += 1
        if r[4] == 'no method':
            mm = re.match(r'(class|instance) (\S+):(\S+)/(\d+) is not in the class', r[5])
            if not mm:
                continue
            sec, cid, name, ar = mm.group(1), mm.group(2), mm.group(3), int(mm.group(4))
            if any((name, ar) in (co.class_methods if sec == 'class' else co.instance_methods)
                   for co in users[cid]):
                ok += 1
        else:
            mm = re.match(r'slot (\S+) of (\S+)', r[5])
            if not mm:
                continue
            name, cid = mm.group(1), mm.group(2)
            if any(name in {e.name for e in co.instance_slots + co.class_slots} for co in users[cid]):
                ok += 1
    return n, ok


def handled():
    """The (pmi|blt, hex) opcodes kl0 has a handler for."""
    return {k for k in K.Machine(K.load_six()).handlers if k[0] in ('pmi', 'blt')}


def scan(pkg='pimmcsp'):
    """The static scan of every predicate of PKG.  -> dict of lists:
    'unnamed': (class, pred, cell, opcode, operands) for an instruction
               kl0 has no handler for;
    'machine': the same for an instruction in MACHINE;
    'system':  (class, pred, cell, receiver, selector) for a send whose
               nearest preceding class reference in the predicate is one
               of SYSTEM_CLASSES (the pairing is INFERENCE: the receiver
               may come from a register)."""
    have = handled()
    out = {'unnamed': [], 'machine': [], 'system': []}
    for c in R.load(pkg):
        for p in c.preds:
            cs, _sp, _bad = R.cells_of(c, p)
            pred = '%s %s/%d' % (R.KINDS.get(p.kind, '%02x' % p.kind), p.name, p.arity)
            last = None
            for cell in cs:
                n, t, lo, v = cell
                if t in (0x20, 0x21):
                    key = ('pmi' if t == 0x20 else 'blt', '%02x' % (v >> 24))
                    ops = '%02x %02x %02x' % ((v >> 16) & 255, (v >> 8) & 255, v & 255)
                    row = (c.name, pred, '%x' % n, ' '.join(key), ops)
                    if key in MACHINE:
                        out['machine'].append(row)
                    elif key not in have:
                        out['unnamed'].append(row)
                    m = re.search(r'= #(\S+)', R.show_cell(c, cell)) if t == 0x20 else None
                    if m:
                        last = m.group(1)
                elif t == 0x01 and lo:
                    if last in SYSTEM_CLASSES:
                        out['system'].append((c.name, pred, '%x' % n, last, '%s/%d' % (c.sym(v), lo)))
                    last = None
    return out


def main(argv):
    if argv and argv[0] == 'census':
        m = K.fep_machine()
        rows = K.census_csp(m)
        cats, keys = ranked(rows)
        print('no method / no slot rows supplied by a composing pimmcsp class: %d of %d' % supplied(m, rows)[::-1])
        out = collections.Counter(r[3] for r in rows)
        print('%d methods of %d classes: %s' % (len(rows), len({r[0] for r in rows}), dict(out)))
        print('by category: %s' % dict(cats.most_common()))
        for c, _n in cats.most_common():
            if c == 'run':
                continue
            print('%s:' % c)
            for k, v in keys[c].most_common(12):
                print('  %5d  %s' % (v, k))
        if '--tsv' in argv:
            with open(argv[argv.index('--tsv') + 1], 'w') as f:
                f.write('class\tsection\tselector\toutcome\tcause\tdetail\tcategory\n')
                for r in rows:
                    f.write('\t'.join(r + (category(r),)) + '\n')
        return 0
    if argv and argv[0] in ('scan', 'boundary'):
        s = scan()
        if argv[0] == 'boundary':
            for r in s['machine']:
                print('\t'.join(r))
            return 0
        for k in ('unnamed', 'machine'):
            c = collections.Counter(r[3] for r in s[k])
            print('%s: %d cells, %s' % (k, len(s[k]), ' '.join('%s=%d' % kv for kv in sorted(c.items()))))
        c = collections.Counter('%s:%s' % (r[3], r[4]) for r in s['system'])
        print('system sends: %d' % len(s['system']))
        for k, v in c.most_common():
            print('  %4d  %s' % (v, k))
        return 0
    print(__doc__)
    return 2


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
