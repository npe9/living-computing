#!/usr/bin/env python3
"""The deepest register-to-register paths of a synth_ecp5 netlist.  OURS.

    kl1_fit_paths.py NETLIST.json [--top N] [--show K] [--path DST_REGEX] [--module kl1_fit_top]

Reads yosys's JSON after synth_ecp5 (bsv/run_kl1_fit.sh) and, for every
endpoint (a TRELLIS_FF's data / enable / reset input, a block RAM's inputs,
a LUT RAM's write inputs, a top output), the deepest path to it from a
startpoint (a TRELLIS_FF's Q, a block RAM's output, a top input).  Depth is
counted in two ways, both printed:
  levels  LUT4 cells and LUT-RAM reads on the path (what ltp counts, less
          the PFUMX / L6MUX21 widening muxes and the carry chain cells);
  cost    an estimate used to pick the deepest path: LUT4 1.0, PFUMX /
          L6MUX21 0.3, a carry chain's first CCU2C 1.0 and each further
          CIN->COUT hop 0.1 (an ECP5 carry hop is a tenth of a LUT and its
          routing), LUT-RAM read 1.0.
Endpoints are grouped by (source register, destination register), the bit
index dropped, so a 32-bit datapath is one row.  Register names are the
bsc names (fit.m_pu_rr_4: the PU's rr[4]; m_ = mkFitMachine, m_pu_ =
mkKl1Pu, m_ds_ / m_rs_ / m_ss_ = the D / R / S stage, m_cu_ = the CU stand-in).  Only
nextpnr's figure is a time; this is a structural measure for comparing
commits built by the same flow.
"""
import json
import re
import sys
from collections import defaultdict

W_LUT, W_MUX, W_CC0, W_CCH, W_RAM = 1.0, 0.3, 1.0, 0.1, 1.0
TMP = r'__h\d+|\bIF_|_theResult|\$D_IN|_D_IN|_LUT4_|_PFUMX_|_L6MUX21_|_CCU2C_|_TRELLIS_'

# cell type -> (inputs that are combinational to outputs, outputs)
COMB = {
    'LUT4': (('A', 'B', 'C', 'D'), ('Z',)),
    'PFUMX': (('ALUT', 'BLUT', 'C0'), ('Z',)),
    'L6MUX21': (('D0', 'D1', 'SD'), ('Z',)),
}


def base(name):
    name = re.sub(r'\[\d+\]$', '', name)
    return name


# the stage a register or RAM belongs to, by its bsc name (fit. stripped).
# Bench-only state (counts, records, the driver's loop) is marked so that a
# counter's carry chain is not read as the machine's path.
STAGES = [
    (r'm_pu_(pc_\d+|now|stallW|stallN|runWords)\b', 'E:count'),
    (r'm_pu_out[EL]?\b', 'E:record'),
    (r'm_pu_(mf_wcs|wcs)\b', 'F'),        # the WCS (block RAM); mf_u / upc: the address of the word in E
    (r'm_pu_', 'E'),
    (r'm_rs_', 'R'),                      # (a tree before the R / S split, 2026-12-27: both are m_ss_)
    (r'm_ss_', 'S'),
    (r'm_sp_', 'S:port'),                 # their tagged read port
    (r'm_ds_', 'D'),
    (r'm_cu_', 'CU'),
    (r'm_(bc_\d+|cyc|hangCount|hangCyc|words|ci|di|ei)\b', 'bench:count'),
    (r'm_', 'bench'),
    (r'(dig|kd)\b', 'io'),
]


def dest_key(dst):
    """a destination with its bit, port pin, RAM tile and FIFO part dropped"""
    d = re.sub(r'\.(CE|LSR|M)$', '', dst)
    d = re.sub(r'\.arr\.[\d.]+\.([A-Z]+)\d*\(', r'.\1(', d)
    d = re.sub(r'(_ff)?(\$D_OUT|\$FULL_N|\$EMPTY_N|\.data[01]_reg|\.full_reg|\.empty_reg)$', '', d)
    return d


def stage(label):
    x = re.sub(r'^fit\.', '', label)
    if label.startswith('<'):
        return 'port'
    if not label.startswith('fit.'):
        return 'shell'
    for pat, st in STAGES:
        if re.match(pat, x):
            return st
    return 'other'


# the fixed endpoints, reported for every commit (label, destination regex)
WATCH = [
    ('F: the WCS address (block RAM address pins, the upc register)',
     r'fit\.m_pu_(mf_)?wcs\.AD|fit\.m_pu_(mf_u|upc)$'),
    ('F: the microinstruction register', r'fit\.m_pu_(mf_w|xw)$'),
    ('E: the registers doChain also loads (IR, DPT, R04, MDR/MAR, COND, TDAR, flags)',
     r'fit\.m_pu_(ir|dptIr|rr_4|wrC_[4-7]|wr_[4-7]|cond|condCyc|tdar|tdarClean|flags_\d+|irC8|cycle)$'),
    ('E: the An / R / W register files', r'fit\.m_pu_(an|rr|ww)_\d+$'),
    ('R / S: the interlock flags (hz, hzI)', r'fit\.m_(ss|rs)_(w_)?(hz|hzI)$'),
    ('S: the held set-up (ld) and start', r'fit\.m_ss_(ld|start|stop)$'),
    ('S: state and walk', r'fit\.m_ss_(st|stC|w1|w2|got|cellV|r)$'),
    ('R: its latches', r'fit\.m_rs_(full|own|again|made|rb)$'),
    ('D: the bundle', r'fit\.m_ds_'),
    ('CU: the request queues (CU side)', r'fit\.m_cu_q[DIS]'),
    ('bench: the boundary state (pc, st, count, idx)', r'fit\.m_(pc|st|count|idx|redirected)$'),
]


def main():
    args = sys.argv[1:]
    top_n, show, modname = 20, 3, 'kl1_fit_top'
    if '--top' in args:
        i = args.index('--top'); top_n = int(args[i + 1]); del args[i:i + 2]
    if '--show' in args:
        i = args.index('--show'); show = int(args[i + 1]); del args[i:i + 2]
    want = None
    if '--path' in args:
        i = args.index('--path'); want = args[i + 1]; del args[i:i + 2]
    if '--module' in args:
        i = args.index('--module'); modname = args[i + 1]; del args[i:i + 2]
    nl = json.load(open(args[0]))
    mod = nl['modules'][modname]
    # net names: prefer a visible, short one
    netname = {}
    for n, d in mod['netnames'].items():
        for k, b in enumerate(d['bits']):
            if isinstance(b, str):
                continue
            nm = n if len(d['bits']) == 1 else '%s[%d]' % (n, k)
            old = netname.get(b)
            # bsc's temporaries (x__h123, IF_..., _theResult...) alias register
            # outputs; prefer the register's own name
            tmp = bool(re.search(TMP, n))
            score = (d.get('hide_name', 0), n.startswith('$'), tmp, len(nm))
            if old is None or score < old[0]:
                netname[b] = (score, nm)
    name = {b: v[1] for b, v in netname.items()}

    driver = {}          # net -> (cell, kind)  kind: 'comb' / 'start'
    comb_in = {}         # cell -> list of (port, net)
    ctype = {}
    ends = []            # (net, endpoint label, cell)
    for cn, c in mod['cells'].items():
        t = c['type']
        ctype[cn] = t
        conn = c['connections']
        dirs = c.get('port_directions', {})
        if t in COMB:
            ins, outs = COMB[t]
            comb_in[cn] = [(p, conn[p][0]) for p in ins if p in conn]
            for p in outs:
                if p in conn and not isinstance(conn[p][0], str):
                    driver[conn[p][0]] = (cn, 'comb')
        elif t == 'CCU2C':
            # S0 / S1 / COUT from A0..D1 and CIN
            comb_in[cn] = [(p, conn[p][0]) for p in ('A0', 'B0', 'C0', 'D0', 'A1', 'B1', 'C1', 'D1', 'CIN')
                           if p in conn]
            for p in ('S0', 'S1', 'COUT'):
                if p in conn and not isinstance(conn[p][0], str):
                    driver[conn[p][0]] = (cn, 'comb')
        elif t == 'TRELLIS_DPR16X4':
            comb_in[cn] = [(p, b) for p in ('RAD',) for b in conn.get(p, [])]
            for b in conn.get('DO', []):
                if not isinstance(b, str):
                    driver[b] = (cn, 'comb')
            for p in ('WAD', 'DI', 'WRE'):
                for b in conn.get(p, []):
                    ends.append((b, cn, p))
        elif t == 'TRELLIS_FF':
            q = conn['Q'][0]
            driver[q] = (cn, 'start')
            for p in ('DI', 'M', 'CE', 'LSR'):
                if p in conn:
                    ends.append((conn[p][0], cn, p))
        else:
            # block RAM, IO, anything else: outputs start, inputs end
            for p, bits in conn.items():
                d = dirs.get(p, 'input')
                for b in bits:
                    if isinstance(b, str):
                        continue
                    if d == 'output':
                        driver[b] = (cn, 'start')
                    elif p not in ('CLKA', 'CLKB', 'CLK', 'WCK'):
                        ends.append((b, cn, p))
    for pn, p in mod['ports'].items():
        for b in p['bits']:
            if isinstance(b, str):
                continue
            if p['direction'] == 'input':
                driver[b] = ('<port %s>' % pn, 'start')
            else:
                ends.append((b, '<port %s>' % pn, 'out'))

    # arrival per net: (cost, levels, pred net, via cell); iterative DFS
    arr = {}

    def weight(cell, port):
        t = ctype[cell]
        if t == 'LUT4':
            return W_LUT, 1
        if t in ('PFUMX', 'L6MUX21'):
            return W_MUX, 0
        if t == 'CCU2C':
            return (W_CCH, 0) if port == 'CIN' else (W_CC0, 0)
        if t == 'TRELLIS_DPR16X4':
            return W_RAM, 1
        return 1.0, 1

    loops = [0]

    def regname(cell, net):
        if cell is None:
            return '<const>'
        if cell.startswith('<'):
            return cell
        t = ctype.get(cell, '')
        if t == 'TRELLIS_FF':
            q = mod['cells'][cell]['connections']['Q'][0]
            nm = name.get(q, cell)
            if re.search(TMP, nm):
                # a flip-flop yosys made (a register bit split off a block
                # RAM's read, a duplicate): named after its cell
                nm = re.split(r'_(?:LUT4|PFUMX|L6MUX21|CCU2C|TRELLIS|DO[AB]\d)', cell)[0] + '(ff)'
            return base(nm)
        return '%s(%s)' % (base(name.get(net, cell)), t)

    # arr[net] = {source stage: (cost, levels, pred net, cell)}: the deepest
    # path to the net from a startpoint of each stage
    def leaf(n):
        d = driver.get(n)
        return d is None or d[1] == 'start' or isinstance(n, str)

    def set_leaf(n):
        d = driver.get(n)
        if d is None or isinstance(n, str):
            arr[n] = {}
        else:
            arr[n] = {stage(regname(d[0], n)): (0.0, 0, None, d[0])}

    def finish(n):
        cell = driver[n][0]
        res = {}
        for p, b in comb_in[cell]:
            if isinstance(b, str):
                continue
            w, lv = weight(cell, p)
            for st, a in arr[b].items():
                if st not in res or a[0] + w > res[st][0]:
                    res[st] = (a[0] + w, a[1] + lv, b, cell)
        arr[n] = res

    def arrival(net):
        # iterative DFS; `path` holds only the ancestors of the node in hand
        if net in arr:
            return arr[net]
        if leaf(net):
            set_leaf(net)
            return arr[net]
        path = {net}
        stack = [(net, iter([b for _, b in comb_in[driver[net][0]] if not isinstance(b, str)]))]
        while stack:
            n, it = stack[-1]
            for b in it:
                if b in arr:
                    continue
                if leaf(b):
                    set_leaf(b)
                    continue
                if b in path:               # a true combinational loop: cut it
                    loops[0] += 1
                    arr[b] = {}
                    continue
                path.add(b)
                stack.append((b, iter([c for _, c in comb_in[driver[b][0]] if not isinstance(c, str)])))
                break
            else:
                stack.pop(); path.discard(n)
                if n not in arr:
                    finish(n)
        return arr[net]

    def start_of(net, st):
        path = []
        n = net
        while True:
            a = arr[n][st]
            path.append((n, a[3]))
            if a[2] is None:
                return n, a[3], path[::-1]
            n = a[2]

    rows = defaultdict(lambda: (-1.0,))
    for net, cell, port in ends:
        if isinstance(net, str):
            continue
        a = arrival(net)
        if cell.startswith('<'):
            dst = cell
        elif ctype[cell] == 'TRELLIS_FF':
            dst = regname(cell, None) + ('' if port == 'DI' else '.' + port)
        else:
            dst = '%s.%s(%s)' % (base(cell), port, ctype[cell])
        for st, (cost, lv, _, _) in a.items():
            s_net, s_cell, path = start_of(net, st)
            key = (regname(s_cell, s_net), dst)
            if cost > rows[key][0]:
                rows[key] = (cost, lv, path)
    order = sorted(rows.items(), key=lambda kv: -kv[1][0])
    bench = ('E:count', 'E:record', 'bench:count', 'io', 'shell', 'port')
    mach = [kv for kv in order if stage(kv[0][1].split('.CE')[0].split('.LSR')[0]) not in bench
            and stage(kv[0][0]) not in bench]
    print('# deepest paths, grouped by (source, destination); cost / LUT levels; %d endpoint groups;'
          ' %d combinational loops cut' % (len(order), loops[0]))
    print('# machine paths (source and destination not bench counts / records / io)')
    for (src, dst), (cost, lv, path) in mach[:top_n]:
        print('%6.1f %3d  %-6s %-6s %s -> %s' % (cost, lv, stage(src), stage(dst), src, dst))
    print('\n# machine paths, the deepest into each distinct destination register or RAM')
    seen = set()
    k = 0
    for (src, dst), (cost, lv, path) in mach:
        key = dest_key(dst)
        if key in seen:
            continue
        seen.add(key)
        print('%6.1f %3d  %-6s %-6s %s -> %s' % (cost, lv, stage(src), stage(dst), src, dst))
        k += 1
        if k == top_n:
            break
    print('\n# all paths (bench counts and records included)')
    for (src, dst), (cost, lv, path) in order[:top_n]:
        print('%6.1f %3d  %-6s %-6s %s -> %s' % (cost, lv, stage(src), stage(dst), src, dst))
    print('\n# the deepest path by source stage x destination stage: cost / levels')
    mat = {}
    for (src, dst), (cost, lv, path) in order:
        k = (stage(src), stage(dst))
        if k not in mat or cost > mat[k][0]:
            mat[k] = (cost, lv, src, dst)
    for k in sorted(mat, key=lambda k: -mat[k][0]):
        cost, lv, src, dst = mat[k]
        print('%-12s -> %-12s %6.1f %3d  %s -> %s' % (k[0], k[1], cost, lv, src, dst))
    print('\n# the fixed endpoints: the deepest path into each')
    for label, rx in WATCH:
        hit = [kv for kv in order if re.search(rx, kv[0][1])]
        if not hit:
            print('%-78s (none in this netlist)' % label)
            continue
        (src, dst), (cost, lv, path) = hit[0]
        print('%-78s %6.1f %3d  %s -> %s' % (label, cost, lv, src, dst))
        dst_st = stage(dst)
        cross = [kv for kv in hit if stage(kv[0][0]) not in (dst_st, 'port', 'shell')]
        if cross and cross[0] is not hit[0]:
            (src, dst), (cost, lv, path) = cross[0]
            print('%-78s %6.1f %3d  %s -> %s' % ('   from another stage', cost, lv, src, dst))
    order = mach
    if want:
        order = [kv for kv in order if re.search(want, kv[0][1])]
    for i, ((src, dst), (cost, lv, path)) in enumerate(order[:show]):
        print('\n## path %d: %s -> %s (cost %.1f, %d LUT levels)' % (i + 1, src, dst, cost, lv))
        for n, c in path:
            t = ctype.get(c, '') if isinstance(c, str) and not c.startswith('<') else ''
            print('   %-8s %s' % (t, name.get(n, n)))


if __name__ == '__main__':
    main()
