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
    'lc_alf_no_lc': (P2, "if (e == 'h11) begin", "if (False) begin"),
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
    'trb_reset_gundf': (MB, "? 'h05 : 'h04;   // lundf : gundf", "? 'h04 : 'h04;   // lundf : gundf"),
    'trb_depth_plus1': (MB, "method Bit#(16) depth = n;", "method Bit#(16) depth = n + 1;"),
    # --- F, the registers and the timing
    'chg_r4_off': (PU, "(!fWRB(m.held) || mode.chg)", "!fWRB(m.held)"),
    'chg_r5_jump': (PU, "'h7b8b, 'h7b8d: m.x[26:23] = 0;", "'h7b8b, 'h7b8d: m.x[26:23] = 1;"),
    'mcf17_whole': (PU, "      m.x[15:10] = 'h10;\n", ""),
    'dbgf_stop': (PU, "if (u == 'h0452 || u == 'h0456) m.x[63] = 0;", ""),
    'poison_off': (PU, "v.k == KNone ? pvPoison : v;", "v.k == KNone ? pv(0, 0) : v;"),
    'pipe_jump_bubble': (PU, "  rule doE (busy &&", "  Reg#(Bit#(1)) tog <- mkReg(0);\n  rule flip;\n    tog <= tog + 1;\n"
                         "  endrule\n  rule doE (tog == 0 && busy &&"),
    'old_mdr_after_read': (PU, "    rf.load(p.mdr, lv);\n", "    rf.load(p.mdr, pvStale);\n"),
}

# OBSERVED 2026-12-27 on cloud/integrate-2 (bsc 2026.01)
OBSERVED = {
    'alf_borrow': {'rest': '17 at 08dd', 'sweep': '1 at 0489'},
    'cancel_stale': {'rest': '19 at 03b3', 'sweep': '1 at 0339'},
    'chg_r1_off': {'rest': '1 at 459b', 'sweep': '1 at 09c2'},
    'chg_r3_off': {'rest': '1 at 7b78', 'sweep': '1 at 7b78'},
    'chg_r4_off': {'rest': '1 at 7a01', 'sweep': '1 at 06a8'},
    'chg_r5_jump': {'rest': '1 at 7b7d', 'sweep': '1 at 7b7d'},
    'chg_r8_off': {'simpos': '1 at 7b7e'},
    'cnd1_borrow': {'check': '1204 at 0014', 'synth': '199 at 1414', 'rest': '23 at 002c', 'sweep': '1 at 0012'},
    'cnd4_off': {'sweep': '1 at 0211'},
    'cnd5_value_only': {'sweep': '1 at 00e2'},
    'col_off': {'rest': '19 at 0d42', 'sweep': '1 at 082d'},
    'cond_same_word': {'check': '936 at 0467', 'synth': '872 at 1120', 'rest': '23 at 1120', 'sweep': '1 at 08c6'},
    'const_em1_when_free': {'sweep': '1 at 0348'},
    'dbgf_stop': {'sweep': '1 at 0452'},
    'deref_ref_other': {'sweep': '1 at 0c3e'},
    'dpt_as_ir': {'rest': '18 at 03a1', 'sweep': '1 at 0058'},
    'end_keeps_mstk': {'rest': '1 at 2087', 'sweep': '1 at 5980'},
    'g41_as_ref': {'rest': 'pin', 'sweep': 'pin'},
    'ir_field_c16': {'check': '438 at 0461', 'synth': '300 at 1831', 'rest': '19 at 0461', 'sweep': '1 at 0078'},
    'jmpf9_unless': {'rest': '4 at 2212', 'sweep': '1 at 00ea'},
    'jr_plus_or': {'rest': '5 at 27af', 'sweep': '1 at 1df0'},
    'lc_alf_no_lc': {'sweep': '1 at 1f18'},
    'lc_no_susp': {'rest': '1 at 08c7'},
    'load_jr_jumps': {'rest': '9 at 27aa', 'sweep': '1 at 7f01'},
    'load_over_step_off': {'sweep': '1 at 0632'},
    'lt_unsigned': {'synth': '192 at 1830', 'sweep': '1 at 1b52'},
    'mcf17_whole': {'rest': '10 at 08c6', 'sweep': '1 at 08c6'},
    'old_mdr_after_read': {'check': '176 at 02e7', 'rest': '23 at 0484', 'sweep': '1 at 0041'},
    'pair_mar_off': {'rest': '9 at 10c6', 'sweep': '1 at 007c'},
    'poison_off': {'rest': '18 at 03b4', 'sweep': '1 at 08d0'},
    'prior_plus1': {'check': '3983 at 148d', 'synth': '771 at 148d', 'sweep': '1 at 1d15'},
    'return_plus1': {'check': '198 at 02e8', 'synth': '222 at 14a9', 'rest': '22 at 0223', 'sweep': '1 at 0114'},
    's1_stamp_off': {'check': '898 at 0460', 'rest': '24 at 002c', 'sweep': '1 at 002c'},
    'sel_d_no_high': {'rest': '18 at 23a8', 'sweep': '1 at 0092'},
    'shl_low5': {'sweep': '1 at 11c8'},
    'sreg_same_word': {'check': '4 at 1427', 'synth': '135 at 1427', 'rest': '20 at 21fe', 'sweep': '1 at 0401'},
    'sub1_plain': {'rest': '17 at 08d9', 'sweep': '1 at 08d9'},
    'tgt_col_tdpf': {'check': '176 at 02e8', 'rest': '10 at 1280', 'sweep': '1 at 00c2'},
    # trb_depth_plus1, trb_no_reset re-observed 2026-12-29: the same on master
    # 11cbf1abc and with address entries (the rows above were older)
    'trb_depth_plus1': {'check': '4775 at 0460', 'synth': '1142 at 0026', 'rest': '41 at 1120', 'sweep': '1 at 0003'},
    'trb_no_reset': {'rest': '37 at 0d42'},
    'trb_oldest': {'held': '33 at 08c7', 'simpos': '1 at 08c7'},
    'unify_mdr1': {'check': '1186 at 0014', 'rest': '21 at 002a', 'sweep': '1 at 0012'},
    'v2t_own_value': {'rest': '1 at 26a2', 'sweep': '1 at 18c4'},
    'wmode_off': {'sweep': '1 at 0197'},
    'write_new_mdr': {'check': '756 at 0461', 'rest': '24 at 0045', 'sweep': '1 at 0649'},
    'pipe_jump_bubble': {'check': 'pin', 'synth': 'pin', 'rest': 'pin', 'sweep': 'pin'},
    # 2026-12-29: undo's reset word always gundf (Psi3MBox.trbResetWord):
    # caught at the first undo of a local-stack cell, 08c7
    'trb_reset_gundf': {'held': '30 at 08c7', 'simpos': '1 at 08c7'},
}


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
