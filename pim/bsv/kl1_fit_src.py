#!/usr/bin/env python3
"""The F5 fit's sources for one tree (bsv/run_kl1_fit.sh).  OURS.

    kl1_fit_src.py SRC_BSV_DIR FLOW_BSV_DIR OUT_DIR [--nostop]

Copies the tree's PimKl1Pu / PimKl1PuWords / PimKl1PuShow / PimKl1Machine /
PimKl1Cu sources into OUT_DIR unchanged, and makes PimKl1FitMachine.bsv from
its PimKl1MachineTb.bsv by these substitutions only (each must match, or
the script stops: a bench that changed shape needs this script looked at):

  the four BDPI imports            -> removed
  (* synthesize *) mkPimKl1MachineTb(Empty)
                                   -> mkFitMachine#(FitIo io)(Empty)
  pu_io_next / pu_io_emit / pu_io_kind / pu_mem_snooped
                                   -> io.next / io.emit / io.kind / io.snooped
  mkPuMemBdpi / mkPimCU            -> mkPuMemNone / mkFitCu
  $display(...) ; $finish(n) ; if (trace) showRes(r);
                                   -> noAction (bench messages only)

The PU's own $display (the stall message) is dropped the same way.  The
flow's PimKl1FitParts.bsv and PimKl1Fit.bsv are copied from FLOW_BSV_DIR;
the SPORT lines of PimKl1FitParts.bsv are dropped for a tree whose PimCU
has no R / S port, and FITREQQ becomes the kind of request queue the tree's
mkPimCU has (mkFIFOF or mkSizedBypassFIFOF(2)).

--nostop (the "no stops" variant of f5_timing.md): the E stage's loud stops
are bench instrumentation (a field value ref/pu does not model, a value of
kind None / POISON / STALE: PV's kinds, which hardware does not have), yet
every stop check gates whether the word commits, so it sits in front of
every register E writes.  --nostop makes each E rule's stop test false
(`if (s != 0) begin out.enq(stopped(s)) ...` -> `if (False) ...`), and bsc
then drops the stop logic: what is left is the machine without the bench's
whitelist.  The D / S stages' stops are left (they end in S's own state).
"""
import os
import re
import shutil
import sys

KEEP = ['PimKl1Pu.bsv', 'PimKl1PuWords.bsv', 'PimKl1PuShow.bsv',
        'PimKl1Machine.bsv', 'PimKl1Cu.bsv']


def sub(text, pat, rep, count_min=1, flags=0):
    new, n = re.subn(pat, rep, text, flags=flags)
    if n < count_min:
        sys.exit('kl1_fit_src: no match for %r' % pat)
    return new


def no_display(text):
    # single-line $display(...); only (the bench has no multi-line one)
    text = re.sub(r'\$display\([^;]*\);', 'noAction;', text)
    text = re.sub(r'\$finish\(\d*\);', 'noAction;', text)
    if '$display' in text or '$finish' in text:
        sys.exit('kl1_fit_src: a $display / $finish left')
    return text


def main():
    src, flow, out = sys.argv[1:4]
    nostop = '--nostop' in sys.argv[4:]
    os.makedirs(out, exist_ok=True)
    for f in KEEP:
        t = open(os.path.join(src, f)).read()
        if f == 'PimKl1Pu.bsv':
            t = no_display(t)
            if nostop:
                t = sub(t, r'if \((s|o\.stop) != 0\) begin (out|outE)\.enq\(stopped\(\1\)\);',
                        r'if (False) begin \2.enq(stopped(\1));')
        open(os.path.join(out, f), 'w').write(t)
    tb = open(os.path.join(src, 'PimKl1MachineTb.bsv')).read()
    tb = sub(tb, r'^import "BDPI"[^\n]*\n', '', 4, re.M)
    tb = sub(tb, r'package PimKl1MachineTb;', 'package PimKl1FitMachine;\n\nimport PimKl1FitParts::*;')
    tb = sub(tb, r'endpackage', 'endpackage')
    tb = sub(tb, r'\(\* synthesize \*\)\s*module mkPimKl1MachineTb\(Empty\);',
             'module mkFitMachine#(FitIo io)(Empty);')
    tb = sub(tb, r'\bpu_io_next\b', 'io.next')
    tb = sub(tb, r'\bpu_io_emit\(', 'io.emit(')
    tb = sub(tb, r'\bpu_io_kind\(', 'io.kind(')
    tb = sub(tb, r'\bpu_mem_snooped\b', 'io.snooped')
    tb = sub(tb, r'\bmkPuMemBdpi\b', 'mkPuMemNone')
    tb = sub(tb, r'\bmkPimCU\b', 'mkFitCu')
    tb = sub(tb, r'if \(trace\) showRes\(r\);', 'noAction;')
    tb = no_display(tb)
    open(os.path.join(out, 'PimKl1FitMachine.bsv'), 'w').write(tb)

    cu = open(os.path.join(src, 'PimKl1Cu.bsv')).read()
    sport = re.search(r'interface PuMemPort sport;', cu) is not None
    parts = open(os.path.join(flow, 'PimKl1FitParts.bsv')).read()
    if not sport:
        lines = [ln for ln in parts.split('\n')
                 if not ln.rstrip().endswith('// SPORT') or 'descending_urgency' in ln]
        parts = '\n'.join(lines)
        parts = sub(parts, r'\(\* descending_urgency = "srvD, srvS, srvI" \*\)',
                    '(* descending_urgency = "srvD, srvI" *)')
        parts = sub(parts, r' && !qS\.notEmpty', '', 2)
        parts = sub(parts, r' && !rS\.notEmpty', '')
    # the CU's Harvard step (f5_cu.md "Harvard"): the I-cache beside the D-cache
    harvard = re.search(r'RegFile#\(IIx, ITg\) iTagF', cu) is not None
    drop = '// ONEPORT' if harvard else '// HARVARD'
    parts = '\n'.join(ln for ln in parts.split('\n') if not ln.rstrip().endswith(drop))
    bypass = re.search(r'FIFOF#\(Q\) rq <- mkSizedBypassFIFOF\(2\);', cu) is not None
    if not bypass and not re.search(r'FIFOF#\(Q\) rq <- mkFIFOF;', cu):
        sys.exit('kl1_fit_src: the CU request queue is neither mkFIFOF nor mkSizedBypassFIFOF(2)')
    parts = sub(parts, r'FITREQQ', 'mkSizedBypassFIFOF(2)' if bypass else 'mkFIFOF', 2)
    open(os.path.join(out, 'PimKl1FitParts.bsv'), 'w').write(parts)
    shutil.copy(os.path.join(flow, 'PimKl1Fit.bsv'), out)
    print('kl1_fit_src: %s -> %s (R / S port: %s; CU request queues: %s; I beside D: %s)'
          % (src, out, 'yes' if sport else 'no', 'bypass' if bypass else 'plain',
             'yes' if harvard else 'no'))


if __name__ == '__main__':
    main()
