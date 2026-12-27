#!/usr/bin/env python3
"""Fault injections into a PRIVATE COPY of the Bluespec PSI-III PU (gap G4,
stage 4; the pattern is ref/pu/f5_inject.py), each run in lockstep against
ref/psi3's recorded jobs (kl0_bsv.py).

    kl0_bsv_inject.py [--jobs N] [NAME ...]      run and compare with OBSERVED
    kl0_bsv_inject.py --print [NAME ...]         print the rows to paste into OBSERVED

Needs a recorded build/psi3 (bsv/run_psi3_lockstep.sh check synth sweep simpos
held rest).  A row is, per job, the number of PUs (streams) that differ and the first
word that does; 'pin' where every word is equal and only a count moved (the
cycles, or the declared difference G4-1).  A job not named is equal; held and
simpos are run only for an injection the four short jobs do not catch.
"""
import multiprocessing
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.normpath(os.path.join(HERE, '..', '..'))
JOBS = ('check', 'synth', 'rest', 'sweep')
LONG = ('held', 'simpos')       # run only when the short jobs are all equal
P1, P2, SQ, MB, PU = 'Psi3Phase1.bsv', 'Psi3Phase2.bsv', 'Psi3Seq.bsv', 'Psi3MBox.bsv', 'Psi3Pu.bsv'

# name -> (file, old text, new text): the reading or the part it takes out
INJECT = {
    # --- phase 1: the buses
    'sel_d_no_high': (P1, "s.n = 'h10 | zeroExtend(e);        // R(10", "s.n = zeroExtend(e);        // R(10"),
    's1_stamp_off': (P1, "v.tag = stampTag(x);", "v.tag = v.tag;"),
    'pair_mar_off': (P1, "if (sd1 == 2) begin o.nw = setW(o.nw, wMDR1, v); o.nw = setW(o.nw, wMAR1, v); end",
                     "if (sd1 == 2) begin o.nw = setW(o.nw, wMDR1, v); end"),
    'ir_field_c16': (P1, "extIr(g.ir.v, e2[3:0])", "zeroExtend(g.ir.v[15:0])"),
    'dpt_as_ir': (P1, "r.v = g.dpt;", "r.v = g.ir;"),
    'chg_r1_off': (P1, "(!fWRB(x) || g.mode.chg));   // chg: r1", "!fWRB(x));"),
    'chg_r3_off': (P1, "Bool long = upc == 'h7b78 &&", "Bool long = False &&"),
    'chg_r8_off': (P1, "else if (g.mode.chg) r.seed = tagged Valid n;", "else if (False) r.seed = tagged Valid n;"),
    # --- phase 2: the ALU, MCF, CCF
    'v2t_own_value': (P2, "r.res = pv(zeroExtend(a.v[5:0]), dst.v);", "r.res = pv(zeroExtend(a.v[5:0]), a.v);"),
    'const_em1_when_free': (P2, "(em2Busy(x) && alf >= 2)", "em2Busy(x)"),
    'sub1_plain': (P2, "7: v = av - bv - 1;", "7: v = av - bv;"),
    'shl_low5': (P2, "12: v = n < 32 ? av << n : 0;", "12: v = av << bv[4:0];"),
    'prior_plus1': (P2, "zeroExtend(pack(countZerosMSB(a.v)))", "zeroExtend(pack(countZerosMSB(a.v))) + 1"),
    'sreg_same_word': (P2, "g.aluPrev.k == KNone ? pvStale : g.aluPrev", "u.res"),
    'lc_no_susp': (P2, "if (m.lcSusp) q.flagw", "if (False) q.flagw"),
    'wmode_off': (P2, "'h1e: if (e == 'h0a) f = tagged Valid pWMODE; else ok = False;", "'h1e: ok = e == 'h0a;"),
    'col_off': (P2, "'h1f: f = tagged Valid pCOL;", "'h1f: ok = True;"),
    'cancel_stale': (P2, "if (g.mode.check) begin", "begin"),
    'load_over_step_off': (P2, "if (step && !isValid(q.nw[mar])) q.nw", "if (step) q.nw"),
    'unify_mdr1': (P2, "else if (c >= 'h18 && c <= 'h1b) q.op = XUnify;",
                   "else if (c >= 'h18 && c <= 'h1b) begin q.op = XUnify; mdr = wMDR1; end"),
    'write_new_mdr': (P2, "PV ma = g.wr[mar]; PV dt = g.wr[mdr];",
                      "PV ma = g.wr[mar]; PV dt = fromMaybe(g.wr[mdr], q.nw[mdr]);"),
    # --- the sequencer
    'cnd1_borrow': (SQ, "c = cvOf(fromMaybe(False, cy));", "c = cvOf(!fromMaybe(False, cy));"),
    'cnd4_off': (SQ, "c = cvOf(al.a.tag[5:0] == al.b.tag[5:0]);\n        end\n        5:", "c = CFalse;\n        end\n        5:"),
    'cnd5_value_only': (SQ, "al.a.v == al.b.v && al.a.tag[5:0] == al.b.tag[5:0] : al.v.v == 0", "al.a.v == al.b.v : al.v.v == 0"),
    'lt_unsigned': (SQ, "signedLT(al.a.v, al.b.v)", "al.a.v < al.b.v"),
    'alf_borrow': (SQ, "2: if (g.alfCy == CNone) s = sb(42); else c = g.alfCy;",
                   "2: if (g.alfCy == CNone) s = sb(42); else c = g.alfCy == CTrue ? CFalse : CTrue;"),
    'tgt_col_tdpf': (SQ, "tgt.sub({7 - e1[3:1], src.tag[5:0]})", "tgt.sub({e1[3:1], src.tag[5:0]})"),
    'deref_ref_other': (SQ, "t.b = tg == 6 ? 8 :", "t.b = tg == 6 ? 4 :"),
    'cond_same_word': (SQ, "Bool t = cond == CTrue;", "Bool t = condN == CTrue;"),
    'jmpf9_unless': (SQ, "9: begin tests = True; noCond = sb(82); if (t)", "9: begin tests = True; noCond = sb(82); if (!t)"),
    'g41_as_ref': (SQ, "9: begin tests = True; noCond = sb(82); if (t) kind = Call; target = em; end",
                   "9: if (em[3:0] == 'hf) jrW = tagged Valid pv(0, zeroExtend((em & 'h7ff0) | zeroExtend(fCND(x))));\n"
                   "         else begin tests = True; noCond = sb(82); if (t) kind = Call; target = em; end"),
    'load_jr_jumps': (SQ, "else if (em[3:0] == 'hf) jrW", "else if (False) jrW"),
    'jr_plus_or': (SQ, "truncate(jr.v + zeroExtend(base >> 4)) & 'h7fff", "truncate(jr.v) & 'h7fff"),
    'return_plus1': (SQ, "Return: tagged Valid mstk[sp - 1];", "Return: tagged Valid (mstk[sp - 1] + 1);"),
    'end_keeps_mstk': (SQ, "drop: kind == End && sp != 0", "drop: False"),
    # --- the memory box
    'trb_oldest': (MB, "TIx top = truncate(n - 1);", "TIx top = 0;"),
    'trb_no_reset': (MB, "XReset: n <= 0;", "XReset: noAction;"),
    'trb_hold_off': (MB, "hold[1] matches tagged Valid {.i, .v} &&& i == top", "hold[1] matches tagged Valid {.i, .v} &&& False"),
    'trb_depth_plus1': (MB, "method Bit#(16) depth = n;", "method Bit#(16) depth = n + 1;"),
    # --- F, the registers and the timing
    'chg_r4_off': (PU, "(!fWRB(m.held) || mode.chg)", "!fWRB(m.held)"),
    'chg_r5_jump': (PU, "'h7b8b, 'h7b8d: m.x[26:23] = 0;", "'h7b8b, 'h7b8d: m.x[26:23] = 1;"),
    'mcf17_whole': (PU, "      m.x[15:10] = 'h10;\n", ""),
    'dbgf_stop': (PU, "if (u == 'h0452 || u == 'h0456) m.x[63] = 0;", ""),
    'poison_off': (PU, "v.k == KNone ? pvPoison : v;", "v.k == KNone ? pv(0, 0) : v;"),
    'pipe_jump_bubble': (PU, "rule doE (busy &&", "rule doE (nCyc[0] == 0 && busy &&"),
    'old_mdr_after_read': (PU, "    rf.load(p.mdr, lv);\n", "    rf.load(p.mdr, pvStale);\n"),
}

# OBSERVED 2026-12-27 (bsc 2026.07.1)
OBSERVED = {}


def job(name):
    tmp = tempfile.mkdtemp(prefix='psi3inj.')
    try:
        src, obj = os.path.join(tmp, 'src'), os.path.join(tmp, 'obj')
        os.mkdir(src)
        os.mkdir(obj)
        for f in os.listdir(os.path.join(PIM, 'bsv')):
            if f.startswith('Psi3') and f.endswith('.bsv'):
                shutil.copy(os.path.join(PIM, 'bsv', f), src)
        if name != 'none':
            f, old, new = INJECT[name]
            p = os.path.join(src, f)
            s = open(p).read()
            if s.count(old) != 1:
                return name, 'the text to change occurs %d times in %s' % (s.count(old), f), True
            open(p, 'w').write(s.replace(old, new))
        row = {}
        for jobs in JOBS, LONG:
            r = subprocess.run([os.path.join(PIM, 'bsv', 'run_psi3_lockstep.sh')] + list(jobs), cwd=PIM,
                               env=dict(os.environ, PSI3_KEEP='1', PSI3_SRC=src, PSI3_OBJ=obj),
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
            for j in jobs:
                if 'PASS psi3 lockstep %s\n' % j in r.stdout:
                    continue
                if 'FAIL psi3 lockstep %s\n' % j not in r.stdout:
                    return name, 'did not run: ' + r.stdout[-700:], True
                m = re.search(r'FAIL %s \[.*?\] line \d+\n  ref (?:W \d+|X|L) ([0-9a-f]{4})' % j, r.stdout)
                n = re.search(r'DIFFER %s (\d+)' % j, r.stdout)
                row[j] = '%s at %s' % (n.group(1), m.group(1)) if m else 'pin'
            if row:
                break
        return name, row, False
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv):
    n, show = 2, False
    if '--jobs' in argv:
        i = argv.index('--jobs')
        n = int(argv[i + 1])
        del argv[i:i + 2]
    if '--print' in argv:
        argv.remove('--print')
        show = True
    names = argv or ['none'] + sorted(INJECT)
    bad = 0
    with multiprocessing.Pool(n) as pool:
        for name, row, err in pool.imap_unordered(job, names, 1):
            want = {} if name == 'none' else OBSERVED.get(name)
            ok = not err and row == want
            bad += not ok
            if show and not err:
                print('    %r: %r,' % (name, row))
            else:
                print('injection %-20s %s%s' % (name, row if err else ', '.join('%s %s' % kv for kv in row.items())
                                                or 'equal: NOT caught', '' if ok else '   UNEXPECTED (want %s)' % (want,)))
            sys.stdout.flush()
    print('psi3 injections: %d of %d as observed' % (len(names) - bad, len(names)))
    return 1 if bad else 0


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
