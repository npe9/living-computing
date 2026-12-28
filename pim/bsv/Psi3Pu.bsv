// Psi3Pu.bsv -- the PSI-III PU's E stage on ICOT's held KL0 / ESP control
// store (gap G4; docs/psi3_hw_spec.md), in lockstep with ref/psi3
// (ref/psi3/kl0_bsv.py, bsv/run_psi3_lockstep.sh).
//
// The units: mkPsi3Fetch (F: the WCS), mkPsi3Regs (the registers), phase 1
// and phase 2 (Psi3Phase1 / Psi3Phase2, with the ALU), mkPsi3Seq (COND, TDAR,
// the micro stack, the next address) and mkPsi3MBox (memory, the trail
// buffer).  mkPsi3Pu only moves bundles between them: one word a cycle, the
// next one fetched in the same cycle; a word after a read waits for its
// answer, which a hit gives before that word's phase 1.
//
// The WCS (syspsi, 32 K x 64) and the tag table (sysinit 5280) are loaded
// from build/psi3/*.hex, written at build time from the held archive; no word
// of them is in the repository.  A value the model does not know, or a field
// it does not implement, stops the PU loudly (Stop), never silently.
package Psi3Pu;

import RegFile::*;
import Vector::*;
import FIFOF::*;
import PimKl1Pu::*;
import Psi3Types::*;
import Psi3Phase1::*;
import Psi3Phase2::*;
import Psi3Seq::*;
import Psi3MBox::*;

// ---------------------------------------------------------------------
// F: the microinstruction fetch
// ---------------------------------------------------------------------
interface Psi3Fetch;
  method Action fetch(Bit#(16) a);
  method MIR word(Bool chg);
endinterface

module mkPsi3Fetch(Psi3Fetch);
  RegFile#(Bit#(15), MW) wcs <- mkRegFileFullLoad("build/psi3/wcs.hex");
  Reg#(Bit#(16)) u <- mkReg(0);
  Reg#(MW) w <- mkReg(0);
  method Action fetch(Bit#(16) a);
    u <= a; w <= wcs.sub(truncate(a));
  endmethod
  method MIR word(Bool chg);
    MIR m = MIR { upc: u, x: w, held: w, lcSusp: False, misc: False };
    // MCF 17 / 1a are '-- lc' with a second key (kl0_count (4))
    if (fMCF(w) && (fEM1(w) == 'h17 || fEM1(w) == 'h1a)) begin
      m.lcSusp = fEM1(w) == 'h17;
      m.x[15:10] = 'h10;
    end
    if (chg) begin
      // r5: eight words whose special jump is not taken; r6: exec_misc_read
      case (u)
        'h7b7d, 'h7b81, 'h7b83, 'h7b85, 'h7b87, 'h7b89, 'h7b8b, 'h7b8d: m.x[26:23] = 0;
      endcase
      if (fCCF(w) == 'h1d) begin m.misc = True; m.x[62:58] = 0; end
    end
    // DBGF is a breakpoint or a count, not data path (spec 8.10): the two
    // words a KL0 run reaches with it set run
    if (u == 'h0452 || u == 'h0456) m.x[63] = 0;
    return m;
  endmethod
endmodule

// ---------------------------------------------------------------------
// The registers of both phases
// ---------------------------------------------------------------------
interface Psi3Regs;
  method RegsV view;
  method Action commit(MIR m, P1R o, P2R q, P3R r);
  method Action load(WrIx mdr, PV v);                 // a read's answer, seen by the same cycle's word
  method Action start;                                // a new instruction: no latch of the one before
  method Action reset;
  method Action poke(Bit#(8) op, Bit#(8) i, PV v);    // the harness (the script's codes)
  method Action pokeFlag(PFl i, Maybe#(Bool) v);
  method Action pokeMode(Mode m);
endinterface

module mkPsi3Regs(Psi3Regs);
  Vector#(32, Reg#(PV)) rr <- replicateM(mkReg(pvNone));
  Vector#(32, Reg#(PV)) ww <- replicateM(mkReg(pvNone));
  Vector#(32, Reg#(PV)) an <- replicateM(mkReg(pvNone));
  Vector#(8, Array#(Reg#(PV))) wrC <- replicateM(mkCReg(2, pvNone));
  Vector#(64, Reg#(PV)) sr <- replicateM(mkReg(pvNone));
  Vector#(NPsiFlags, Reg#(Maybe#(Bool))) fl <- replicateM(mkReg(Invalid));
  Reg#(PV) ir <- mkReg(pvNone);
  Reg#(PV) dpt <- mkReg(pvNone);
  Reg#(PV) aluPrev <- mkReg(pvNone);
  Reg#(Maybe#(Bit#(6))) drPrev <- mkReg(Invalid);
  Reg#(Bool) miscPrev <- mkReg(False);
  Reg#(Alf) alf <- mkReg(Alf { k: ANone, a: pvNone, b: pvNone, v: pvNone });
  Reg#(Maybe#(Bool)) alfOvf <- mkReg(Invalid);
  Reg#(CV) alfCy <- mkReg(CNone);
  Reg#(Mode) mode <- mkReg(Mode { chg: False, check: False });
  function Reg#(PV) port1(Array#(Reg#(PV)) a) = a[1];
  Vector#(8, Reg#(PV)) wr = map(port1, wrC);

  // the last of the word's writes to register f[i]
  function Maybe#(PV) wrote(Vector#(4, Maybe#(RdE)) l, RN f, Integer i);
    Maybe#(PV) v = Invalid;
    for (Integer k = 0; k < 4; k = k + 1)
      if (l[k] matches tagged Valid .e &&& e.n == f &&& e.i == fromInteger(i)) v = tagged Valid e.v;
    return v;
  endfunction

  method RegsV view = RegsV { r: readVReg(rr), w: readVReg(ww), a: readVReg(an), wr: readVReg(wr),
                              sreg: readVReg(sr), fl: readVReg(fl), ir: ir, dpt: dpt, aluPrev: aluPrev,
                              drPrev: drPrev, miscPrev: miscPrev, alf: alf, alfOvf: alfOvf, alfCy: alfCy,
                              mode: mode };
  method Action commit(MIR m, P1R o, P2R q, P3R r);
    for (Integer i = 0; i < 32; i = i + 1) begin
      if (wrote(q.regw, NR, i) matches tagged Valid .v) rr[i] <= v;
      if (wrote(q.regw, NW, i) matches tagged Valid .v) ww[i] <= v;
      if (wrote(q.regw, NA, i) matches tagged Valid .v) an[i] <= v;
    end
    for (Integer i = 0; i < 8; i = i + 1)
      if (q.nw[i] matches tagged Valid .v) wr[i] <= v;
    for (Integer i = 0; i < 64; i = i + 1) begin
      Maybe#(PV) v = Invalid;
      if (o.seed == tagged Valid fromInteger(i)) v = tagged Valid pv(0, 0);
      if (q.sregw matches tagged Valid {.n, .d} &&& n == fromInteger(i)) v = tagged Valid d;
      if (i == 16 && isValid(r.jrW)) v = r.jrW;
      if (v matches tagged Valid .d) sr[i] <= d;
    end
    if (q.flagw matches tagged Valid {.f, .b}) fl[f] <= tagged Valid b;
    alf <= q.alfN; alfOvf <= q.alfOvfN; alfCy <= q.alfCyN; aluPrev <= q.alu;
    if (fSC2(m.x) == 3 && !fWRB(m.x)) ir <= dpt;                                   // dpt_ir_pull
    // DR: this word reads a special register if S1 select e goes nowhere
    // (WRBF clear, but under chgPROC's r4)
    drPrev <= (fSC1(m.held) == 'he && fSD1(m.held) == 0 && (!fWRB(m.held) || mode.chg))
              ? tagged Valid fEM1(m.x) : Invalid;
    miscPrev <= m.misc;
  endmethod
  method Action load(WrIx mdr, PV v);
    wrC[mdr][0] <= v;
  endmethod
  method Action start;
    aluPrev <= pvNone; drPrev <= Invalid; miscPrev <= False;
    alf <= Alf { k: ANone, a: pvNone, b: pvNone, v: pvNone }; alfOvf <= Invalid; alfCy <= CNone;
  endmethod
  method Action reset;
    for (Integer i = 0; i < 32; i = i + 1) begin
      rr[i] <= pvNone; ww[i] <= pvNone; an[i] <= pvNone;
    end
    for (Integer i = 0; i < 8; i = i + 1) wr[i] <= pvNone;
    for (Integer i = 0; i < 64; i = i + 1) sr[i] <= pvNone;
    for (Integer i = 0; i < valueOf(NPsiFlags); i = i + 1) fl[i] <= Invalid;
    ir <= pvNone; dpt <= pvNone; mode <= Mode { chg: False, check: False };
  endmethod
  method Action poke(Bit#(8) op, Bit#(8) i, PV v);
    case (op)
      2: rr[i[4:0]] <= v;
      3: ww[i[4:0]] <= v;
      4: an[i[4:0]] <= v;
      5: wr[i[2:0]] <= v;
      'h0d: ir <= v;
      'h12: if (i == 63) dpt <= v; else sr[i[5:0]] <= v;
    endcase
  endmethod
  method Action pokeFlag(PFl i, Maybe#(Bool) v) = fl[i]._write(v);
  method Action pokeMode(Mode m) = mode._write(m);
endmodule

// ---------------------------------------------------------------------
// The PU
// ---------------------------------------------------------------------
interface Psi3Pu;
  interface Psi3Regs regs;                            // the harness's side: pokes between instructions
  interface Psi3Seq sequencer;
  method Action start;                                // the boundary: drop the latches
  method Action run(Bit#(16) entry, Bit#(32) limit);  // words until the flow ends, leaves or stops (or LIMIT, not 0)
  method Bool idle;
  method ActionValue#(PRes) result;                   // one record a word
  method Bit#(64) cycles;                             // cycles E held a word or waited for its read
  method Bit#(64) words;
endinterface

typedef struct { WrIx mdr; Bit#(32) addr; } PendRd deriving (Bits);

module mkPsi3Pu#(Psi3MBox mbox)(Psi3Pu);
  Psi3Fetch f <- mkPsi3Fetch;
  Psi3Regs rf <- mkPsi3Regs;
  Psi3Phase1 ph1 <- mkPsi3Phase1;
  Psi3Phase2 ph2 <- mkPsi3Phase2;
  Psi3Seq sq <- mkPsi3Seq;
  Reg#(Bool) busy <- mkReg(False);
  Reg#(Bit#(32)) budget <- mkReg(0);                    // bench: words to go, 0 no limit
  Array#(Reg#(Maybe#(PendRd))) pend <- mkCReg(2, Invalid);
  Array#(Reg#(Maybe#(PRes))) done <- mkCReg(2, Invalid);   // the last word's record, its read's answer due
  FIFOF#(PRes) out <- mkFIFOF;
  Reg#(Bit#(64)) nCyc <- mkReg(0);
  Reg#(Bit#(64)) nWord <- mkReg(0);
  RWire#(PV) answer <- mkRWire;

  rule doLoad (pend[0] matches tagged Valid .p);
    let v <- mbox.data;
    PV lv = v.k == KNone ? pvPoison : v;              // a cell never written
    rf.load(p.mdr, lv);
    answer.wset(lv);
    pend[0] <= Invalid;
  endrule

  // the record leaves the cycle after its word, with the read's answer
  rule doRecord (done[0] matches tagged Valid .r &&& (!isValid(r.memr) || isValid(answer.wget)));
    PRes o = r;
    if (r.memr matches tagged Valid {.a, .*} &&& answer.wget matches tagged Valid .v) o.memr = tagged Valid tuple2(a, v);
    out.enq(o);
    done[0] <= Invalid;
  endrule

  // undo needs the newest entry's old word: it waits for one still due
  rule doE (busy && !isValid(pend[1]) && !isValid(done[1]) && (fCCF(f.word(False).x) != 5 || mbox.ready));
    let g = rf.view;
    let m = f.word(g.mode.chg);
    PRes z = PRes { cycle: sq.cycle, upc: m.upc, reads: replicate(Invalid), wr: replicate(Invalid),
                    regw: replicate(Invalid), memr: Invalid, memw: Invalid, cond: CNone,
                    cc: CCyc { k: TNone, cyc: 0 }, tdar: Tdar { k: TNone, cyc: 0, b: 0 }, mcf: Invalid,
                    flagw: Invalid, alf: g.alf, push: Invalid, pop: False, next: Invalid, drop: False,
                    sregw: Invalid, trb: 0, left: False, stop: 0 };
    Stop s0 = 0;
    if (m.upc[15] == 1) s0 = sb(1);
    else if (m.upc == 'h6c21) s0 = sb(2);
    else if (m.upc >= 'h6c05 && m.upc <= 'h6c0f) s0 = sb(sbTrap);
    else if (m.held == 0) s0 = sb(3);
    else if (fDBG(m.x)) s0 = sb(4);
    let o = ph1.buses(g, m);
    match {.s2, .q} = ph2.result(g, m, o, mbox.depth);
    match {.s3, .r} = sq.next(g, m, o, q);
    if (q.op == XUndo && !isValid(mbox.newest)) s2 = s2 | sb(sbTrbEmpty);
    if (q.op == XUnify && mbox.depth >= fromInteger(valueOf(TrbSize))) s2 = s2 | sb(sbTrbFull);
    Vector#(2, Maybe#(PV)) rfar = o.rfar;             // '++ rfar'
    Vector#(4, Maybe#(RdE)) regw = q.regw;
    if (isValid(rfar[1]) || (isValid(rfar[0]) && q.r6w)) s3 = s3 | sb(94);
    else if (rfar[0] matches tagged Valid .v) regw = addW(regw, RdE { n: NR, i: 6, v: v });
    P2R qq = q; qq.regw = regw;
    Stop s = s0 != 0 ? s0 : o.stop != 0 ? o.stop : s2 != 0 ? s2 : s3;
    // the addresses that leave the routine without a word of it run: the
    // exception entries (682d is stsubVC's, kl0_count.py), and under kl0_pu's
    // harness the common fail word
    Bool left = m.upc == 'h682c || m.upc == 'h682d || (g.mode.check && m.upc == 'h08c3);
    if (left || s != 0) begin
      z.left = left; z.stop = left ? 0 : s;
      done[1] <= tagged Valid z;
      busy <= False;
    end
    else begin
      rf.commit(m, o, qq, r);
      sq.commit(m.upc, r);
      if (q.op != XNone) mbox.req(q.op, q.addr, q.data);
      if (q.op == XRead) pend[1] <= tagged Valid PendRd { mdr: q.mdr, addr: q.addr };
      if (budget != 0) budget <= budget - 1;
      if (r.nxt matches tagged Valid .a &&& budget != 1) f.fetch(a); else busy <= False;
      nWord <= nWord + 1;
      z.reads = o.reads; z.wr = q.nw; z.regw = regw;
      z.memr = q.op == XRead ? tagged Valid tuple2(q.addr, pvNone) : Invalid;
      if (q.op == XRead) z.wr[q.mdr] = tagged Valid pvNone;     // filled from memr by the bench
      z.memw = case (q.op)
        XWrite, XWriteStack, XUnify: tagged Valid tuple2(q.addr, q.data);
        XUndo: mbox.newest;
        default: tagged Invalid;
      endcase;
      z.cond = r.condN; z.cc = r.ccN; z.tdar = r.tdarN; z.mcf = q.mcf; z.flagw = q.flagw; z.alf = q.alfN;
      z.push = r.push ? tagged Valid (m.upc + 1) : Invalid; z.pop = r.pop; z.drop = r.drop; z.next = r.nxt;
      z.sregw = isValid(r.jrW) ? tagged Valid tuple2(16, validValue(r.jrW)) : q.sregw;
      z.trb = mbox.depth + (q.op == XUnify ? 1 : 0) - (q.op == XUndo ? 1 : 0);
      if (q.op == XReset) z.trb = 0;
      done[1] <= tagged Valid z;
    end
  endrule
  (* fire_when_enabled, no_implicit_conditions *)
  rule count (busy || isValid(pend[0]));
    nCyc <= nCyc + 1;
  endrule

  Bool free = !busy && !isValid(pend[0]) && !isValid(done[0]);
  interface regs = rf;
  interface sequencer = sq;
  method Action start if (free);
    rf.start; sq.start;
  endmethod
  method Action run(Bit#(16) entry, Bit#(32) limit) if (free);
    f.fetch(entry); busy <= True; budget <= limit;
  endmethod
  method Bool idle = free && !out.notEmpty;
  method ActionValue#(PRes) result;
    out.deq; return out.first;
  endmethod
  method Bit#(64) cycles = nCyc;
  method Bit#(64) words = nWord;
endmodule

endpackage
