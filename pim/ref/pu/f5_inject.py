#!/usr/bin/env python3
"""F5: fault injections into a PRIVATE COPY of the machine around the Bluespec
PU (PimKl1Machine.bsv, PimKl1MachineTb.bsv, PimKl1Pu.bsv, the memory), each run
against ref/pu's checkpoints by f5_machine.piece.

An injection is run on the 100000-instruction stretches of the boot (the
millions 0, 191, 199 and 200, 40 stretches) and then, if none fails, on every
tenth 1M stretch (WIDE), until one stretch FAILs: 'caught' names it and the
first difference.  'NOT caught' means equal on all of them.

  pypy3 ref/pu/f5_inject.py [--jobs N] [--whole] [NAME ...]

--whole: every stretch of the boot (230, each from a checkpoint with the CU's
caches empty) in place of the 52.

Needs bsc (bsv/run_pu_machine.sh) and the checkpoint set.  OBSERVED results:
ref/pu/readme/f5_machine.md; the names expected not to be caught are UNCAUGHT.
"""
import contextlib
import io
import multiprocessing
import os
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
PIM = os.path.normpath(os.path.join(HERE, '..', '..'))
sys.path.insert(0, HERE)

FILES = ('PimKl1Pu.bsv', 'PimKl1PuShow.bsv', 'PimKl1PuWords.bsv', 'PimKl1PuMem.c', 'PimKl1Bridge.c',
         'PimKl1Machine.bsv', 'PimKl1MachineTb.bsv', 'PimKl1Cu.bsv')
M, T, P, C = 'PimKl1Machine.bsv', 'PimKl1MachineTb.bsv', 'PimKl1Pu.bsv', 'PimKl1Cu.bsv'
INJECT = {
    # --- the D and A stages
    'dpt_as_ir': (M, "DB { pc: fpc, ir: c0, dpt: c1,", "DB { pc: fpc, ir: c0, dpt: c0,"),
    'anext_off': (M, "pc[31:10] == 0 && an33[32] == 1 ? an33[31:0] : pc + 1", "pc + 1"),
    # (the rule lives in two places since F5 timing's F1 (f5_timing.md): the bench's run
    # rule (traced runs) and its endNow (an eop word's end); the PU's eop chain no longer
    # takes an eop word that writes R04, so the rule is not in it)
    'npc_end_word_off': [(T, "wrote ? r04.v - 1 : r04.v", "r04.v"),
                         (T, "endWr4 ? endR04.v - 1 : endR04.v", "endR04.v")],
    # --- the S stage
    'label_plus1': (M, "Bit#(32) label = pc + 2 + sx16;", "Bit#(32) label = pc + 1 + sx16;"),
    'c16_zero_ext': (M, "1: l.mdr1 = tagged Valid pv(zeroExtend(d.emo2), sx16);",
                     "1: l.mdr1 = tagged Valid pv(zeroExtend(d.emo2), zeroExtend(v[15:0]));"),
    'const_c16_zero_ext': (M, "2: l.mdr2 = tagged Valid addr32(sx16);",
                           "2: l.mdr2 = tagged Valid addr32(zeroExtend(v[15:0]));"),
    'imm_tag_off': (M, "3: l.mdr1 = tagged Valid pv(zeroExtend(d.emo2), zeroExtend(v[23:0]));",
                    "3: l.mdr1 = tagged Valid pv(0, zeroExtend(v[23:0]));"),
    'walk_one_hop': (M, "if (isRef(c)) n.next = SAsk;", "if (isRef(c) && w.n != 0) n.next = SAsk;"),
    'mrp_srp': (M, "Bool mrp = w1.any;", "Bool mrp = !w1.any;"),
    'mrp_data_only': (M, "any: w.any || c.tag[0] == 1,", "any: c.tag[0] == 1,"),
    'col_one_unbound_off': (M, "&& !(w1.n == 1 && unbound5);", ";"),
    'col_always': (M, "Bool col = chained && !w1.first2 &&", "Bool col = chained &&"),
    'tag_mar2_off': (M, "l.mdr1 = tagged Valid data; l.mar2 = tagged Valid own;                 // S_TAG_MAR2",
                     "l.mdr1 = tagged Valid data;"),
    'other_row_off': (M, "if (!d.atEntry) go = go | 16;", ""),
    'at_entry_off': (M, "if (!d.atEntry) go = go | 16;", "go = go | 16;"),
    'other_mrp_off': (M, "if (d.otherMrp) l.mrp = rOff;", ""),
    'direct_mrb_row_off': (M, "l.mrp = rOn; l.col = rOff; go = go | 20;\n          end\n          else if ((o6",
                           "l.mrp = rOn; l.col = rOff; go = go | 16;\n          end\n          else if ((o6"),
    'match_direct_mrb_off': (M, "l.mrp = rOn; l.col = rOff; go = go | 4;", "l.mrp = rOn; l.col = rOff;"),
    'chain_match_off': (M, "&& chained && mrp) begin           // S_CHAIN_MATCH",
                        "&& False) begin           // S_CHAIN_MATCH"),
    'chain_mar1_untagged': (M, "l.mar1 = tagged Valid w1.ptr;", "l.mar1 = tagged Valid last;"),
    'm1direct_off': (M, "else if (d.m1direct) l.mar1 = tagged Valid addr32(data.v);", ""),
    'mdr2_own_off': (M, "default: if (o6) l.mdr2 = tagged Valid own;", "default: if (o6) l.mdr2 = tagged Valid data;"),
    'cond_s_inverted': (M, "Bool imm1 = own.tag == d.imm; ", "Bool imm1 = own.tag == d.imm && own.tag != 6; "),
    'refx_row_off': (M, "l.mdr1 = tagged Valid own; l.mar1 = tagged Valid addr32(own.v); l.tdar = tOwn;\n          go = go | 4;",
                     "l.mdr1 = tagged Valid own; l.mar1 = tagged Valid addr32(own.v); l.tdar = tOwn;"),
    'odpf2_unbound_off': (M, "m[data.tag[5:0]] == 1 && unbound5) go = go | 4;", "m[data.tag[5:0]] == 1 && unbound5) go = go | 0;"),
    'odpf2_deref_off': (M, "l.mdr1 = tagged Valid data; l.cond = tagged Valid False;",
                        "l.mdr1 = tagged Valid own; l.cond = tagged Valid False;"),
    'fama3_row_off': (M, "else if (d.fama3 && tg.own[own.tag[5:0]] == 1) go = go | 4;",
                      "else if (d.fama3 && tg.own[own.tag[5:0]] == 1) go = go | 0;"),
    'xy_row_off': (M, "l.cond = tagged Valid ok;\n        if (!ok) go = go | 4;", "l.cond = tagged Valid ok;"),
    'xtdar_mar1_untagged': (M, "(chained ? w1.ptr : pvStale)", "(chained ? last : pvStale)"),
    'bn_mar2_x': (M, "l.mdr2 = tagged Valid d2; l.mar2 = tagged Valid d2;", "l.mdr2 = tagged Valid d2; l.mar2 = tagged Valid data;"),
    'coll_other_off': (M, "&& d.collOther) go = go | 4;", "&& d.collOther) go = go | 0;"),
    'smv_mar1_x1': (M, "l.mar1 = tagged Valid addr32(r10.v + zeroExtend(fx));\n        l.cond",
                    "l.mar1 = tagged Valid addr32(r10.v + zeroExtend(fx) + 1);\n        l.cond"),
    'label_cell_cond_off': (M, "if (cellV.k == KVal) l.cond = tagged Valid (cellV.tag == d.imm);", ""),
    'label_odsf_mdr2_off': (M, "(d.odsf == 1 ? orStale(rhead) : pvStale)", "pvStale"),
    'g4match_off': (M, "|| d.g4match && eq)", ")"),
    'mdr2y_off': (M, "l.mdr2 = tagged Valid y;", ""),
    # --- the loop, the memory, the devices' door
    'idle_alarm_bit_off': (T, "'h00980000;", "'h00180000;"),
    'mem_tag_bit': ('PimKl1PuMem.c', "    (*p)[a & (PCELLS - 1)] = d;",
                    "    (*p)[a & (PCELLS - 1)] = a == 0xa0000000 ? d ^ 1ull << 32 : d;"),
    # --- the CU (F5 CU milestone, ref/pu/readme/f5_cu.md "Injections")
    'cu_d_index_bits': (C, "function DIx dIdx(Bit#(32) a) = a[11:2];", "function DIx dIdx(Bit#(32) a) = a[12:3];"),
    'cu_i_index_bits': (C, "function IIx iIdx(Bit#(32) a) = a[9:2];", "function IIx iIdx(Bit#(32) a) = a[10:3];"),
    'cu_d_tag_off': (C, "Bool dLine = dm.v && dm.t == dTag(a);", "Bool dLine = dm.v;"),
    'cu_i_tag_off': (C, "Bool iLine = im.v && im.t == iTag(ia);", "Bool iLine = im.v;"),
    'cu_line_base': (C, "Bit#(32) base = lineOf(a);", "Bit#(32) base = a;"),
    'cu_store_back_dropped': (C, "if (dm.v && dm.dirty) begin\n              let h <- storeLine(dx, dm);",
                              "if (dm.v && dm.dirty) begin\n              Bit#(2) h = 0;"),
    'cu_dirty_not_set': (C, "nm.wv[o] = True; nm.dirty = True;", "nm.wv[o] = True;"),
    'cu_flush_off': (T, "rs.abortRedo; cu.flush; st <= MFlushW;", "rs.abortRedo; st <= MFlushW;"),
    'cu_snoop_off': (T, "if (a[32] == 1) begin cu.snoop(a[31:0]); ds.snoop(a[31:0]); end else",
                     "if (a[32] == 1) begin ds.snoop(a[31:0]); end else"),
    # F5 clear_D_Cache (f5_cu.md "clear_D_Cache"): the I refill through the D-cache, the
    # model before the step (was cu_i_stale, the other way round); the clear off; the clear's
    # write-back dropped (the line still dropped)
    'cu_i_through_d': (C, "ln[i] = unpackCell(c);", "ln[i] = dLineI && idm.wv[i] ? dData[i].sub(idx) : unpackCell(c);"),
    'cu_clear_off': (C, "Bool held = mcr == 3 ? dm.v : dLine;", "Bool held = False;"),
    'cu_clear_idx_tag': (C, "Bool held = mcr == 3 ? dm.v : dLine;", "Bool held = dLine;"),
    'cu_clear_no_wb': (C, "if (dm.dirty) begin\n                let h <- storeLine(dx, dm);",
                       "if (dm.dirty) begin\n                Bit#(2) h = 0;"),
    'cu_i_stale_kept': (C, "if (iLineD) begin iDrop = tagged Valid dix; inc[cIInvD]", "if (False) begin iDrop = tagged Valid dix; inc[cIInvD]"),
    # F5 CU Harvard step (f5_cu.md "Harvard"): a D write's drop of an I line looks at
    # the I-cache as it stood before this cycle's I refill (a line refilled in the
    # same cycle as a D write to it kept stale)
    'cu_same_cycle_drop_old': (C, "Bool iLineD = iFillHere ? iTag(ia) == iTag(a) :", "Bool iLineD = False ? iTag(ia) == iTag(a) :"),
    'cu_stack_part_off': (C, "else if (!hit && !wr) begin load = True;", "else if (False) begin load = True;"),
    'cu_stack_garbage': (C, "if (q.k == QDWriteStack && o == 0) inc[cDWStk] = 1;",
                         "if (q.k == QDWriteStack && o == 0) begin inc[cDWStk] = 1; nm.wv = replicate(True); end"),
    'cu_timing_only': (C, "Integer blockLoad = 15;", "Integer blockLoad = 2;"),
}
# fama3_row_off: the boot never takes the row (f5_machine.md); cu_timing_only:
# the stretches compare values, not cycles (run_pu_machine.sh's pinned
# counts catch it); cu_i_stale_kept: no D write meets an I line in the boot;
# cu_i_through_d (was cu_i_stale, 2026-12-22, the other way round): no I refill
# meets a dirty D line that differs from memory;
# cu_stack_part_off: the boot's reads of a write_stack line's unwritten word
# change no register, stop or checkpoint cell (all three: 230 stretches equal with --whole,
# 2026-12-22; f5_cu.md "Injections")
UNCAUGHT = {'fama3_row_off', 'cu_timing_only', 'cu_i_stale_kept', 'cu_i_through_d', 'cu_stack_part_off',
            # F5 clear_D_Cache (f5_cu.md "clear_D_Cache"): the clear off, 52 stretches equal
            # (2026-12-30), though the boot runs new_module hundreds of times (most 1M
            # stretches have some): no I refill meets a line a clear would have written back
            # before the bench's flush does (count 18 is 0 in every piece); the directed test
            # bsv/run_cu_clear.sh catches it.  cu_clear_no_wb IS caught (stretch 800,000, 58
            # cells lost).  cu_clear_idx_tag (MCR 03 tag-matched, as 02): 52 equal too, for the
            # same reason; the directed test's case F catches it
            'cu_clear_off', 'cu_clear_idx_tag',
            # F5 pipeline: no E write met a cell D had read ahead, on the 52 stretches
            # (f5_pipeline.md "Injections")
            'pipe_d_snoop_off',
            # F5 pipeline second step: no E write met the two cells of a bundle R / S
            # held, on the 52 (as pipe_d_snoop_off; the whole boot's 0 I lines dropped
            # by D writes says the same)
            'pipe_rs_cells_off',
            # F5 pipeline third step: every S-stage stop in the boot is on a wrong-path
            # bundle (one at the next address would end the run with EvSStage, which the
            # boot never does), so rule 21 (a) refuses it before the stop test matters
            'pipe_eop_stop_offered',
            # F5 CU Harvard step: no D write meets an I line in the boot (count
            # i_dropped_by_d 0), so none meets one refilled in the same cycle
            'cu_same_cycle_drop_old',
            # F5 timing P3: the fold at E's start is not observable: the offer's cur only
            # matters when R04 is not a value (rule 21 (a) falls back on R04, which then gives
            # the same next address), a chain sets pc itself, and an end forms its next pc
            # from endPc1 = the stale pc + 1, which differs from pc + 1 only where R04 equals
            # the real pc + 1 and the eop word wrote it (never on the boot: 52 stretches equal,
            # and the bounded check's timing pins equal, 2026-12-26)
            'pipe_endpc_unfolded',
            # F5 split: as pipe_rs_cells_off (no E write meets a bundle's cells in the boot)
            'split_stale_not_moved',
            # F5 split: not observable (52 stretches equal, 2026-12-27): a dropped bundle's
            # re-read is over in R before S can wait for another one's (fromRedo asks S)
            'split_redo_orphan',
            # F5 split: the boot never has it on the path taken (two operands, only the second
            # a reference: f5_pipeline.md "Injections", the whole boot in pieces)
            'split_second_lost'}

# F5 pipeline (ref/pu/readme/f5_pipeline.md "Injections"): each a list of
# (file, old, new) edits.  Those in PIPE_TIMING change cycles, not values:
# they are judged by the bounded check's pinned counts (f5_machine.CU_BOUNDED,
# the timing oracle), not by the stretches.
EDOE = "  rule doE (st == Run && !isValid(pend[1]));"
PIPE = {
    # a missing forward: the next word runs before the read's answer is in its MDR
    'pipe_no_load_wait': [(P, EDOE, "  rule doE (st == Run);")],
    # the answer forwarded to the wrong MDR (MDR1 <-> MDR2)
    'pipe_load_wrong_mdr': [(P, "    wrC[p.mdr][0] <= lv;", "    wrC[p.mdr == wMDR1 ? wMDR2 : wMDR1][0] <= lv;")],
    # a stage out of order: F reads the WCS at the address before (E runs a stale word)
    'pipe_f_old_address': [(P, "    u <= a; w <= wcs.sub(truncate(a));", "    u <= a; w <= wcs.sub(truncate(u));")],
    # the sequencer branches on COND before the word before has formed it (one cycle, not two)
    'pipe_cond_same_word': [(P, "    Bool prevOk = cond == CTrue || cond == CFalse;\n    Bool prevT = cond == CTrue;",
                             "    Bool prevOk = condN == CTrue || condN == CFalse;\n    Bool prevT = condN == CTrue;")],
    # D's bundle taken whatever its address (a wrong A-stage prediction kept)
    'pipe_d_any_pc': [(M, "  method Bool has(Bit#(32) a) = isReady && fpc == a;", "  method Bool has(Bit#(32) a) = isReady;")],
    # E's writes not snooped: a bundle D read before E wrote its cells kept
    'pipe_d_snoop_off': [(T, "    ds.snoop(a);\n", "")],
    # the dropped answers of a redirect taken as the new address's cells
    'pipe_d_drop_off': [(M, "      drop <= drop + zeroExtend(iss - rcv);\n", "")],
    # timing: a taken jump costs a bubble (the sources give none, M92 p. 428)
    'pipe_jump_bubble': [(P, EDOE, "  Reg#(Bool) bub <- mkReg(False);\n  rule unbub (bub);\n    bub <= False;\n  endrule\n"
                                   "  rule doE (st == Run && !isValid(pend[1]) && !bub);"),
                         (P, "      if (!last || ch) mf.fetch(fa);",
                          "      if (!last || ch) mf.fetch(fa);\n      if (!last && validValue(r.nxt) != upc + 1) bub <= True;")],
    # timing: a read's answer a cycle later than the hit (a dropped bypass)
    'pipe_load_late': [(P, "  rule doLoad (pend[0] matches tagged Valid .p);",
                        "  rule doLoad (pend[0] matches tagged Valid .p &&& now > p.at + 1);")],
    # timing: D does not fetch ahead (waits for the boundary)
    'pipe_no_prefetch': [(M, "  method Action deq if (isReady) = go(fpc + 1);",
                          "  method Action deq if (isReady);\n    active <= False; iss <= 0; rcv <= 0;\n  endmethod")],
    # --- F5 CU Harvard step (f5_cu.md "Harvard"; timing, judged by CU_BOUNDED)
    # timing: the old one-port CU: the I-cache serves only in a cycle the D-cache does not
    'cu_serial_ports': [(C, "    if (iGo) begin\n      rqI.deq;", "    if (iGo && !(dGo && sweep == 0)) begin\n      rqI.deq;"),
                        (C, "    Bool iFill = iGo && !iLine;", "    Bool iFill = False;")],
    # timing: at a both-miss the I-cache's block load goes first (D's waits for it)
    'cu_both_miss_i_first': [(C, "            dBusyTo <= atD[dk];", "            dBusyTo <= iFill ? atDI[dk] : atD[dk];"),
                             (C, "              dRespAt <= memAt + fromInteger(blockLoad - 1);",
                              "              dRespAt <= memAt + fromInteger(blockLoad - 1) + (iFill ? fromInteger(blockLoad) : 0);"),
                             (C, "        Bit#(64) e = atDI[dk];", "        Bit#(64) e = atDI[0];"),
                             (C, "        iRespAt <= atDI1[dk];", "        iRespAt <= atDI1[0];"),
                             (C, "        inc[cStall] = dk != 0 ? stDI[dk] : stI[0];", "        inc[cStall] = inc[cStall] + stI[0];"),
                             (C, "        inc[cIMemWait] = wI[dk];", "        inc[cIMemWait] = wI[0];"),
                             (C, "    if (iMemTo matches tagged Valid .e) memFree <= e;",
                              "    if (iMemTo matches tagged Valid .e) memFree <= dk != 0 ? atDI[dk] : e;")],
    # timing: main memory not shared (an I miss never waits for the D-cache's block load)
    'cu_mem_unshared': [(C, "        Bit#(64) e = atDI[dk];", "        Bit#(64) e = now + fromInteger(blockLoad);"),
                        (C, "        iRespAt <= atDI1[dk];", "        iRespAt <= e - 1;"),
                        (C, "        inc[cStall] = dk != 0 ? stDI[dk] : stI[0];", "        inc[cStall] = inc[cStall] + (e - now - 1);"),
                        (C, "        inc[cIMemWait] = wI[dk];", "        inc[cIMemWait] = 0;"),
                        (C, "        iBusyTo <= e; iMemTo = tagged Valid e;", "        iBusyTo <= e;")],
    # --- F5 pipeline second step (row 16): R / S while E runs
    # the interlock removed: R / S's result kept though E wrote an An / R register it read
    'pipe_rs_reg_interlock_off': [(M, "    Bool h = (aw & s.wA) != 0 || (rw & s.wR) != 0;", "    Bool h = False;")],
    # ... though E wrote a cell it read (the dereference, a constant's cell)
    'pipe_rs_mem_interlock_off': [(M, "      for (Integer i = 0; i < 4; i = i + 1)\n"
                                      "        if (fromInteger(i) < s.mn && s.ma[i] == a) h = True;\n"
                                      "      if (s.mn > 4) h = True;\n", "")],
    # ... though E wrote one of the bundle's own two cells
    'pipe_rs_cells_off': [(M, "      if (a == cellA[2] || a == cellA[2] + 1) hzI[2] <= True;\n", "")],
    # timing: R / S begins under rf_lock too (the value interlock still holds)
    'pipe_rs_rflock_off': [(T, "  Bool locked = st == MRun && pu.rfLocked;", "  Bool locked = False;")],
    # timing: no overlap, R / S after E's end (the first step's model)
    'pipe_rs_after_e': [(T, "  rule ahead (onPath && !rs.busy && ds.ready && !locked);",
                         "  rule ahead (False && onPath && !rs.busy && ds.ready && !locked);")],
    # --- F5 pipeline third step (row 21): the eop word takes the next instruction's set-up
    # the eop word's own writes not checked against what R / S read (rule 21 (b))
    'pipe_eop_own_write_off': [(P, "          else if (hit) pc[pcChainHz]", "          else if (False) pc[pcChainHz]")],
    # the offer taken whatever the next address (rule 21 (a): the bundle need not be the next)
    'pipe_eop_any_npc': [(P, "          else if (!npcOk) pc[pcChainNpc]", "          else if (False) pc[pcChainNpc]")],
    # F5 timing F1 (f5_timing.md): an eop word that writes R04 takes the offer on R04
    # before it (the take decided from the register, the word's own R04 ignored)
    'pipe_eop_wr4_taken': [(P, "Bool npcOk = !wr4 && (inSeq", "Bool npcOk = (inSeq")],
    # F5 timing P1 (f5_timing.md "P1 and P3"): rule 21 (b) from the eop word's fields;
    # the register flags dropped (only its cell is tested) ...
    'pipe_eop_flag_regs_off': [(P, "Bool hit = (fam & ofr.wA) != 0 || (frm & ofr.wR) != 0;", "Bool hit = False;")],
    # ... or the A[op / x / y / z] destination left out of the field decode
    'pipe_eop_flag_opd_off': [(P, "        am[n[5:0]] = 1;\n      end\n      else rm[d] = 1;",
                               "        am = am;\n      end\n      else rm[d] = 1;")],
    # F5 timing P3: the eop word's write flag not kept for the pc formed the cycle after ...
    'pipe_endpc_wr4_lost': [(T, "endR04 <= e.r04; endWr4 <= e.wr4;", "endR04 <= e.r04; endWr4 <= False;")],
    # ... or R04 as the eop word left it not kept (the end as if it ran on in sequence)
    'pipe_endpc_r04_lost': [(T, "endR04 <= e.r04; endWr4", "endR04 <= pv('h26, pc + 1); endWr4")],
    # ... or the pc formed the cycle after not folded into pc at E's start (the run's offer
    # and its end then work from the instruction before's pc; listed UNCAUGHT: no effect)
    'pipe_endpc_unfolded': [(T, "      pc <= pcB; endPend <= False;\n      if (r.stop", "      if (r.stop")],
    # the set-up loaded but R04 left as the eop word wrote it (rule 21 (c): the load over the word)
    'pipe_eop_r04_kept': [(P, "      ir <= l.ir; dptIr <= l.dpt; rr[4] <= l.r04;\n      if (l.c8",
                           "      ir <= l.ir; dptIr <= l.dpt; if (!isValid(loadW.wget)) rr[4] <= l.r04;\n      if (l.c8")],
    # the set-up offered though E wrote what R / S read since (rule 21 (e): stale)
    'pipe_eop_stale_offered': [(M, "st != SDone ? 2 : w.hazard ? 3 : w.stale ? 4 :", "st != SDone ? 2 : w.stale ? 4 :")],
    # the set-up offered though S stopped on the bundle (rule 21 (e): an S stop)
    'pipe_eop_stop_offered': [(M, "w.stale ? 4 : stop != 0 ? 5 : 0;", "w.stale ? 4 : 0;")],
    # the set-up offered when the next instruction is the driver's limit (rule 21 (f))
    'pipe_eop_past_limit': [(T, "if (o.why == 0 && (count + 1 == limit || ss.bundle.pc == idleCell)) o.why = 6;",
                             "if (o.why == 0 && ss.bundle.pc == idleCell) o.why = 6;")],
    # ... or the idle cell (rule 21 (f): the idle test skipped)
    'pipe_eop_idle_offered': [(T, "if (o.why == 0 && (count + 1 == limit || ss.bundle.pc == idleCell)) o.why = 6;",
                               "if (o.why == 0 && count + 1 == limit) o.why = 6;")],
    # timing: no chain (the eop word never takes the offer; the end in its own cycle kept)
    'pipe_eop_chain_off': [(P, "        if (offerW.wget matches tagged Valid .ofr &&& ofr.why == 0) begin",
                            "        if (offerW.wget matches tagged Valid .ofr &&& ofr.why == 0 &&& False) begin")],
    # timing: the end record the cycle after the eop word (the second step's end)
    'pipe_eop_end_late': [(P, "      else if (eop && isValid(offerW.wget)) begin", "      else if (False) begin")],
    # --- F5 split (f5_pipeline.md "The split"): R and S as two stages
    # an answer taken whatever its tag (a dropped or remade bundle's, the other stage's): S's ...
    'split_s_any_answer': [(M, "&& !abortReq && port.tok == r.tok);", "&& !abortReq);")],
    # ... R's (and dropAnswer leaves R one it does not wait for: without that the
    # wrong answer is thrown away before R can take it, 52 stretches equal)
    'split_r_any_answer': [(M, "!w.hazard && !abortReq && port.tok == rb[0].tok);", "!w.hazard && !abortReq);"),
                           (T, "&& rs.wants != tagged Valid sp.tok);", "&& !isValid(rs.wants));")],
    # an answer no stage waits for not thrown away (it blocks the port)
    'split_no_drop_answer': [(T, "  rule dropAnswer (ss.wants", "  rule dropAnswer (False && ss.wants")],
    # E's write to what R read forgotten in R (the bundle neither read again nor marked)
    'split_r_hazard_lost': [(M, "made[1] && !w.hazardOut;", "made[1];"),
                            (M, "full && !abortReq && (!made[0] || w.hazard)", "full && !abortReq && !made[0]")],
    # the watch left behind when the bundle moves to S (a later write to what R read unseen)
    'split_watch_not_moved': [(M, "w.open(x.b.pc, stl, s);", "w.open(x.b.pc, stl, seenNone);")],
    # ... or the mark that E wrote the bundle's own cells
    'split_stale_not_moved': [(M, "w.open(x.b.pc, stl, s);", "w.open(x.b.pc, False, s);")],
    # R's first read not in the watch
    'split_first_read_unwatched': [(M, "        s = seeCell(s, at);\n", "")],
    # R's first read is the second operand's: S not told so
    'split_second_lost': [(M, "r.second = d.form != FLabelCell && sec;", "r.second = False;")],
    # S's bundle dropped while R reads it again, R not told
    'split_redo_orphan': [(T, "ss.abort; rs.abort; rs.abortRedo; cu.flush;", "ss.abort; rs.abort; cu.flush;"),
                          (T, "ss.abort; rs.abortRedo; bc[8]", "ss.abort; bc[8]")],
    # timing: R takes a bundle only when S is empty (one bundle in the two, as before the split)
    'split_one_bundle': [(T, "  rule ahead (onPath && !rs.busy && ds.ready && !locked);",
                          "  rule ahead (onPath && !rs.busy && !ss.busy && ds.ready && !locked);")],
    # timing: S's bundle read again only once E has ended (the second step's rule)
    'split_redo_late': [(T, "  rule redoS (onPath && ss.busy", "  rule redoS (onPath && st != MRun && ss.busy")],
    # timing: S takes R's bundle the cycle after E took the one before, not in that cycle
    'split_s_takes_late': [(M, "  method Bool empty = stC[1] == SIdle && !abortReq;", "  method Bool empty = stC[0] == SIdle && !abortReq;"),
                           (M, "if (stC[1] == SIdle && !abortReq);\n    r <= x; stC[1] <= x.next;",
                            "if (stC[0] == SIdle && !abortReq);\n    r <= x; stC[0] <= x.next;")],
    # timing: R's bundle dropped with S's though it is the one at the next address
    'split_r_not_kept': [(T, "Bool rHere = rs.busy && rs.bpc == pcB && !rs.stale;", "Bool rHere = False;")],
}
PIPE_TIMING = {'pipe_jump_bubble', 'pipe_load_late', 'pipe_no_prefetch',
               'cu_serial_ports', 'cu_both_miss_i_first', 'cu_mem_unshared',
               'pipe_rs_rflock_off', 'pipe_rs_after_e', 'pipe_eop_chain_off', 'pipe_eop_end_late',
               'split_one_bundle', 'split_redo_late', 'split_s_takes_late', 'split_r_not_kept'}
for _k, _v in PIPE.items():
    INJECT[_k] = _v
# seconds a stretch's machine may run: an injected flow may never end (a slow
# machine needs more: a 1M stretch over the limit would read as 'caught')
LIFE = int(os.environ.get('F5_INJECT_LIFE', '180'))


def late():
    """F5 third batch's readings in the PU, and the control (nothing injected)"""
    with open(os.path.join(PIM, 'bsv', P)) as f:
        pu = f.read()
    INJECT['none'] = (None, None, None)
    for name, old, new in (
            ('timer_high_off', "Bit#(32) timerHigh = 'hffff003a;", "Bit#(32) timerHigh = 'h3a;"),
            ('gmi_off', "|| em1 == 'h1c && rdg[3] == 1 ", "|| False "),
            ('tdar_held_off', "(tdarClean || wTdarHeld(rdg, upc))", "(tdarClean)"),
            ('prev_alu_untagged', "jr <= aluRes.k != KNone ? aluRes : pvStale;",
             "jr <= aluRes.k != KNone ? pv(0, aluRes.v) : pvStale;"),
            ('zero_nop_off', "else if (x == 0 && !wZeroNop(rdg, upc)) s", "else if (x == 0) s"),
            ('misc_nop_off', "Bool miscW = wMiscNop(rdg, upc) && (", "Bool miscW = False && ("),
            ('alf_carry_off', "else if (em1 == 2 && rdg[3] == 1 && la == alf &&", "else if (False &&")):
        if pu.count(old) != 1:
            raise SystemExit('injection %s: the text is not in %s once' % (name, P))
        INJECT[name] = (P, old, new)


def build(name, tmp):
    edits = INJECT[name]
    if not isinstance(edits, list):
        edits = [edits]
    src = os.path.join(tmp, 'src')
    os.makedirs(src)
    for fn in FILES:
        shutil.copy(os.path.join(PIM, 'bsv', fn), src)
    for f, old, new in edits if name != 'none' else []:
        path = os.path.join(src, f)
        with open(path) as h:
            text = h.read()
        if text.count(old) != 1:
            raise SystemExit('injection %s: the text is not in %s once (%d)' % (name, f, text.count(old)))
        with open(path, 'w') as h:
            h.write(text.replace(old, new))
    obj = os.path.join(tmp, 'obj')
    r = subprocess.run([os.path.join(PIM, 'bsv', 'run_pu_machine.sh'), '--build'],
                       env=dict(os.environ, PU_MACHINE_SRC=src, PU_MACHINE_OBJ=obj),
                       stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True)
    if r.returncode:
        raise SystemExit('injection %s does not build: %s' % (name, r.stdout[-600:]))
    return obj


def job(a):
    """one injection, built and run stretch by stretch until one fails (a worker)"""
    name, order = a
    import f5_machine as FM
    late()
    t = time.time()
    tmp = tempfile.mkdtemp(prefix='inj.', dir=FM.WORK)
    hit, ran = None, 0
    try:
        FM.OBJ = build(name, tmp)
        FM.TIMEOUT[0] = LIFE
        if name in PIPE_TIMING:
            # the bounded check on this build: caught when a pinned count differs
            r = subprocess.run([os.path.join(PIM, 'bsv', 'run_pu_machine.sh')],
                               env=dict(os.environ, PU_MACHINE_SRC=os.path.join(tmp, 'src'), PU_MACHINE_OBJ=FM.OBJ),
                               stdout=subprocess.PIPE, stderr=subprocess.STDOUT, universal_newlines=True,
                               cwd=PIM)
            bad = [l for l in r.stdout.splitlines() if l.startswith('FAIL')]
            return name, ((0, None, None, bad) if r.returncode else None), 1, time.time() - t, None
        for ab in order:
            ran += 1
            r = FM.piece(ab)
            if r[3]:
                hit = r
                break
    except SystemExit as e:
        return name, None, 0, time.time() - t, str(e)
    finally:
        shutil.rmtree(tmp, ignore_errors=True)
    return name, hit, ran, time.time() - t, None


def bluespecdir():
    """the simulators need BLUESPECDIR (bsv/run_pu_machine.sh sets it for its own
    run, not for the stretches run here): without it every stretch's simulator
    fails to start, which reads as 'caught' (2026-12-25).  The simulator's
    wrapper (sim_machine) asks the bluetcl first on PATH for BLUESPECDIR, so
    the pinned bsc's bin goes first on PATH too: another bluetcl earlier on
    PATH (a development build) answered '' and every stretch failed to start
    (F5 timing, 2026-12-25)"""
    import glob
    b = os.environ.get('BSC_BIN') or (sorted(glob.glob('/opt/homebrew/Cellar/bsc/*/bin/bsc')) or [''])[-1]
    if b:
        os.environ['PATH'] = os.path.dirname(b) + os.pathsep + os.environ.get('PATH', '')
    if os.environ.get('BLUESPECDIR'):
        return
    d = os.path.normpath(os.path.join(os.path.dirname(b), '..', 'libexec', 'lib')) if b else ''
    if not d or not os.path.isdir(os.path.join(d, 'tcllib')):
        raise SystemExit('f5 injections: BLUESPECDIR not set and no bsc found (set BSC_BIN)')
    os.environ['BLUESPECDIR'] = d


def main(argv):
    import f5_machine as FM
    import f5_segments as SEG
    late()
    bluespecdir()
    n = 4
    if '--jobs' in argv:
        i = argv.index('--jobs')
        n = int(argv[i + 1])
        del argv[i:i + 2]
    whole = '--whole' in argv
    if whole:
        argv.remove('--whole')
    names = argv[1:] or sorted(INJECT)
    F = SEG.counted()
    with contextlib.redirect_stdout(io.StringIO()):
        p, _m = F.start(F.BOOT_ENTRY)
    FM.tables(p)
    at_, _s = FM.saved(F)
    marks = [0] + at_
    short = [(a, b) for a, b in zip(marks, marks[1:]) if b - a <= 100000]
    wide = [(a, b) for a, b in zip(marks, marks[1:]) if b - a > 100000][::10]
    # a few of each million first: the shape of the route changes along it
    order = [x for k in range(10) for x in short[k::10]] + wide
    if whole:       # every stretch of the boot, to the idle stop (F5 CU: the rare CU events)
        ends = [0] + [n for n in at_ if n] + [_s['matched'] + 1]
        order = list(zip(ends, ends[1:]))
    bad = 0
    with multiprocessing.get_context('spawn').Pool(n, maxtasksperchild=4) as pool:
        for name, hit, ran, dt, err in pool.imap_unordered(job, [(x, order) for x in names], 1):
            expected = name in UNCAUGHT or name == 'none'
            wrong = err is not None or (hit is None) != expected
            bad += wrong
            print('injection %-22s %s (%.0f s)%s' % (
                name, err or ('caught in stretch %d: %s' % (hit[0], ' | '.join(hit[3])[-600:].replace('\n', ' ')) if hit
                              else 'NOT caught, %d stretches equal' % ran), dt, ' UNEXPECTED' if wrong else ''))
            sys.stdout.flush()
    print('f5 injections: %d of %d as expected' % (len(names) - bad, len(names)))
    return bad


if __name__ == '__main__':
    sys.exit(1 if main(sys.argv) else 0)
