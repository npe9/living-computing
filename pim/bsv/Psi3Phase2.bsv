// Psi3Phase2.bsv -- E's phase 2 (docs/psi3_hw_spec.md 4): the phase-2
// registers through the ALU onto the DST bus, the counter / flag control
// (MCF) and the memory request (CCF).  pu.py's evaluate from the ALU to the
// memory operation, under kl0_count.install_rules: every reading there is
// taken at every word.
package Psi3Phase2;

import Vector::*;
import PimKl1Pu::*;
import Psi3Types::*;
import Psi3Phase1::*;

// the ALU's result: its value, the AS1 input, both inputs and the value (for
// COND and the ALF latch)
typedef struct { Stop stop; PV res; Maybe#(PV) as1; Maybe#(AluSeen) seen; } AluR deriving (Bits);

interface Psi3Alu;
  method AluR run(Vector#(8, PV) wr, MW x);
endinterface

module mkPsi3Alu(Psi3Alu);
  // ALF 2, the byte operations (rassy byte_operation/3) and the special ones
  function AluR alf2(MW x, PV a, PV b, PV dst);
    let e2 = fEM2(x); let as1 = fAS1(x); let as2 = fAS2(x);
    Bit#(8) t = fTGI(x)[1] == 1 ? stampTag(x) : a.tag;
    AluR r = AluR { stop: 0, res: pv(t, 0), as1: tagged Valid a, seen: Invalid };
    Bit#(32) v = 0;
    if (as2 != 0 || !(as1 == 1 || as1 >= 4)) r.stop = sb(36);
    else if (e2 == 0) v = zeroExtend(a.tag[5:0]);              // tag_to_value
    else if (e2 == 8) begin                                    // prior: the leading zeros
      v = a.v == 0 ? 0 : zeroExtend(pack(countZerosMSB(a.v)));
      r.res.tag = a.tag;
    end
    else if (e2 < 16) v = extIr(a.v, e2[3:0]);
    else r.stop = sb(36);
    r.res.v = v;
    r.seen = tagged Valid AluSeen { a: a, b: b, v: pv(0, v) };
    return r;
  endfunction

  method AluR run(Vector#(8, PV) wr, MW x);
    let as1 = fAS1(x); let as2 = fAS2(x); let alf = fALF(x); let e2 = fEM2(x);
    PV a = pv(0, 0); PV b = pv(0, 0);
    // the constant: EM2, or EM1 when EM2 is the ALU operation or in use
    PV k = pv(0, (em2Busy(x) && alf >= 2) ? zeroExtend(fEM1(x)) : zeroExtend(e2));
    if (as1 == 2) begin a = wr[case (as2) 0: wMDR1; 1: wMDR2; 2: wMAR1; default: wMAR2; endcase]; b = k; end
    else if (as1 == 3) case (as2)
      0: b = k;
      1: begin a = wr[wXR]; b = k; end
      2: begin a = wr[wMAR1]; b = wr[wXR]; end
      default: begin a = wr[wMAR2]; b = wr[wXR]; end
    endcase
    else begin
      if (as1 != 0) a = wr[as1];
      b = case (as2) 0: pv(0, 0); 1: wr[wYR]; 2: wr[wMDR1]; default: wr[wMDR2]; endcase;
    end
    Bool tagA = as1 != 0 && !(as1 == 3 && as2 == 0);
    AluR r = AluR { stop: 0, res: pvStale, as1: tagged Valid a, seen: Invalid };
    PV dst = wr[fADF(x)];
    if (alf == 2 && e2 == 'h10) begin
      // value_to_tag (kl0_count (8)): the input's value is the tag, the
      // destination's old value the value
      Bool ok = (as1 == 1 || as1 >= 4) && a.k == KVal && dst.k == KVal
                && (fADF(x) == wXR || fADF(x) == wMDR1 || fADF(x) == wMDR2 || fADF(x) == wMAR1);
      if (!ok) r.stop = sb(sbV2t);
      r.res = pv(zeroExtend(a.v[5:0]), dst.v);
      r.as1 = Invalid;
      r.seen = tagged Valid AluSeen { a: a, b: dst, v: pv(0, dst.v) };
    end
    else if (a.k == KPoison || b.k == KPoison) r.stop = sb(32);
    else if (a.k == KNone || b.k == KNone) r.stop = sb(33);
    else if (a.k == KStale || b.k == KStale) r.seen = tagged Valid AluSeen { a: a, b: b, v: pvStale };
    else if (alf == 2) r = alf2(x, a, b, dst);
    else if (alf == 3 && (e2 == 'h20 || e2 == 'h30)) begin      // MRB off / on
      if (fTGI(x)[1] == 1) r.stop = sb(34);
      r.res = pv(e2 == 'h20 ? a.tag & ~1 : a.tag | 1, a.v);
      r.seen = tagged Valid AluSeen { a: a, b: b, v: pv(0, a.v) };
    end
    else begin
      Bit#(32) av = a.v; Bit#(32) bv = b.v; Bit#(32) v = 0;
      Bit#(6) n = bv[5:0]; Bit#(6) rn = 32 - n;                 // the shifts' amounts
      Bool in32 = n >= 1 && n <= 32;
      Int#(32) sa = unpack(av);
      if (alf == 0) v = av + bv;
      else if (alf == 1) v = av - bv;
      else if (e2 > 'h1f || e2 == 'h10) r.stop = sb(35);
      else case (e2[3:0])                                       // mekbn.RASSY_ALU
        3: v = av + bv + 1;
        5: v = bv - av;
        7: v = av - bv - 1;
        8: v = av & bv;
        9: v = av | bv;
        10: v = bv;
        11: v = av ^ bv;
        12: v = n < 32 ? av << n : 0;
        13: v = ror32(av, 0 - bv[4:0]);
        14: v = in32 ? av >> rn : 0;
        15: v = in32 ? pack(sa >> rn) : 0;
        default: r.stop = sb(35);
      endcase
      r.res = pv(fTGI(x)[1] == 1 ? stampTag(x) : tagA ? a.tag : b.tag, v);
      r.seen = tagged Valid AluSeen { a: a, b: b, v: pv(0, v) };
    end
    return r;
  endmethod
endmodule

// the carry out of the word's ALU operation; a subtract's is 'no borrow'
// (kl0_count.carry).  Invalid: the operation has none
function Maybe#(Bool) aluCarry(MW x, AluSeen s);
  Bit#(33) a = zeroExtend(s.a.v); Bit#(33) b = zeroExtend(s.b.v);
  Bit#(33) na = zeroExtend(~s.a.v); Bit#(33) nb = zeroExtend(~s.b.v);
  Maybe#(Bit#(33)) r = Invalid;
  case (fALF(x))
    0: r = tagged Valid (a + b);
    1: r = tagged Valid (a + nb + 1);
    3: case (fEM2(x)[3:0])
         0: r = tagged Valid (a + b);
         3: r = tagged Valid (a + b + 1);
         4: r = tagged Valid (a + nb + 1);
         5: r = tagged Valid (b + na + 1);
         7: r = tagged Valid (a + nb);
       endcase
  endcase
  return isValid(r) ? tagged Valid (validValue(r)[32] == 1) : Invalid;
endfunction

interface Psi3Phase2;
  method Tuple2#(Stop, P2R) result(RegsV g, MIR m, P1R o, Bit#(16) trbDepth);
endinterface

module mkPsi3Phase2(Psi3Phase2);
  Psi3Alu aluBox <- mkPsi3Alu;

  method Tuple2#(Stop, P2R) result(RegsV g, MIR m, P1R o, Bit#(16) trbDepth);
    MW x = m.x; Stop s = 0;
    P2R q = P2R { nw: o.nw, regw: replicate(Invalid), as1s: Invalid, seen: Invalid, r6w: False,
                  mcf: Invalid, flagw: Invalid, alfN: g.alf, alfOvfN: g.alfOvf, alfCyN: g.alfCy, alu: pvNone,
                  sregw: Invalid, op: XNone, mdr: wMDR1, addr: 0, data: pvNone };
    // --- the ALU, to ADF (a phase-2 register) and DSTF (a phase-1 register)
    let dst = fADF(x); let d = fDST(x);
    if (dst != 0 || d != 0 || fALF(x) != 0 || fAS1(x) != 0 || fAS2(x) != 0) begin
      let u = aluBox.run(g.wr, x);
      s = u.stop; q.as1s = u.as1; q.seen = u.seen; q.alu = u.res;
      if (dst == 3) begin q.nw = setW(q.nw, wMDR1, u.res); q.nw = setW(q.nw, wMAR1, u.res); end
      else if (dst != 0) begin
        if (dst != 2 && isValid(q.nw[dst])) s = s | sb(61);
        q.nw = setW(q.nw, dst, u.res);
      end
      if (d == 'he)                                             // a special register takes the word before's result
        q.sregw = tagged Valid tuple2(fEM1(x), g.aluPrev.k == KNone ? pvStale : g.aluPrev);
      else if (d == 'hc && !fWRB(x)) begin                      // A[rfar], RFAR stepped
        PV rf = g.r[6];
        if (unk(rf)) s = s | sb(62);
        if (rf.v >= 32) s = s | sb(63);
        q.regw = addW(q.regw, RdE { n: NA, i: rf.v[7:0], v: u.res });
        q.regw = addW(q.regw, RdE { n: NR, i: 6, v: pv(rf.tag, rf.v + 1) });
        q.r6w = True;
      end
      else if (d != 0) begin
        let t = selName(g, m.upc, x, d);
        s = s | t.stop;
        if (t.n >= 32) s = s | sb(63);
        q.regw = addW(q.regw, RdE { n: t.f, i: t.n, v: u.res });
        q.r6w = t.f == NR && t.n == 6;
      end
    end
    // --- MCF: a counter or a flag
    if (fMCF(x)) begin
      let e = fEM1(x); Bit#(5) sub = fEM2(x)[4:0];
      PV r1 = g.r[1]; PV r2 = g.r[2]; PV r3 = g.r[3];
      Bool ok = True;
      Maybe#(PFl) f = Invalid;
      case (e)
        'h03, 'h0b: f = tagged Valid pSw00;
        'h04, 'h0c: f = tagged Valid pSw01;
        'h05, 'h0d: f = tagged Valid pSw02;
        'h06, 'h0e: f = tagged Valid pCGCF;
        'h07, 'h0f: f = tagged Valid pSUSPF;
        'h02, 'h0a: case (sub)
          'h1a: f = tagged Valid pPMPF;
          'h19: f = tagged Valid pSlit;
          'h15: f = tagged Valid pExsw00;
          'h1f: f = tagged Valid pCOL;
          'h1e: if (e == 'h0a) f = tagged Valid pWMODE; else ok = False;
          2, 3: ok = True;                                      // rf_lock / unlock, deref_lock / unlock: recorded
          4: ok = e == 'h02;                                    // f_jump: recorded
          default: ok = False;
        endcase
        'h01, 'h11: begin                                       // set_alf; 11 with -- lc (crePROC's words)
          if (q.seen matches tagged Valid .n) begin
            q.alfN = Alf { k: ALatch, a: n.a, b: n.b, v: n.v };
            q.alfOvfN = Invalid; q.alfCyN = CNone;
            if (n.v.k != KStale) begin
              Int#(33) sa = signExtend(unpack(n.a.v)); Int#(33) sbv = signExtend(unpack(n.b.v));
              Int#(33) r = fALF(x) == 0 ? sa + sbv : sa - sbv;
              if (fALF(x) <= 1) q.alfOvfN = tagged Valid (r < -2147483648 || r > 2147483647);
              if (aluCarry(x, n) matches tagged Valid .cy) q.alfCyN = cvOf(cy);
            end
          end
          else s = s | sb(64);
          if (e == 'h11) begin
            if (unk(r3)) s = s | sb(65);
            q.regw = addW(q.regw, RdE { n: NR, i: 3, v: pv(r3.tag, r3.v - 1) });
          end
        end
        'h10: begin                                             // -- lc
          if (unk(r3)) s = s | sb(65);
          q.regw = addW(q.regw, RdE { n: NR, i: 3, v: pv(r3.tag, r3.v - 1) });
          if (m.lcSusp) q.flagw = tagged Valid tuple2(pSUSPF, False);
        end
        'h20: begin                                             // ++ gr
          if (unk(r2)) s = s | sb(67);
          q.regw = addW(q.regw, RdE { n: NR, i: 2, v: pv(r2.tag, r2.v + 1) });
        end
        'h30: begin                                             // ++ sr
          if (r1.k != KVal) s = s | sb(69);
          q.regw = addW(q.regw, RdE { n: NR, i: 1, v: pv(r1.tag, r1.v + 1) });
        end
        'h08: ok = True;                                        // pipeline_cancel: recorded
        default: ok = False;
      endcase
      if (!ok) s = s | sb(66);
      if (f matches tagged Valid .n) q.flagw = tagged Valid tuple2(n, e[3] == 1);
      if (e != 'h20 && e != 'h30) q.mcf = tagged Valid (e == 'h11 ? 'h01 : e);
    end
    // --- CCF: the memory request, at MAR and MDR as they stood before the word
    let c = fCCF(x);
    WrIx mar = c[0] == 1 ? wMAR2 : wMAR1; WrIx mdr = c[1] == 1 ? wMDR2 : wMDR1; Bool step = False;
    Bool nop2 = c < 5 || (g.mode.chg && (c == 'h0e || c == 'h1f));   // none, wait; chgPROC's r6: the misc unit
    if (nop2) q.op = XNone;
    else if (c == 5) q.op = XUndo;
    else if (c == 6) q.op = XReset;
    else if (c == 7) begin                                      // read_TRB_top mdr1
      if (isValid(q.nw[wMDR1])) s = s | sb(75);
      q.nw = setW(q.nw, wMDR1, pv(0, zeroExtend(trbDepth)));
    end
    else if (c >= 8 && c <= 'h0d) begin
      q.op = XRead;
      if (c >= 'h0c) begin step = True; mdr = c[0] == 1 ? wMDR2 : wMDR1; end
    end
    else if (c == 'h0f) begin                                   // cancel
      if (g.mode.check) begin
        if (!isValid(q.nw[wMAR2])) q.nw = setW(q.nw, wMAR2, pvStale);
        if (!isValid(q.nw[wMDR2])) q.nw = setW(q.nw, wMDR2, pvStale);
      end
    end
    else if (c >= 'h10 && c <= 'h17) begin
      q.op = c >= 'h16 ? XWriteStack : XWrite;
      if (c >= 'h14) begin step = True; mdr = c[0] == 1 ? wMDR2 : wMDR1; end
    end
    else if (c >= 'h18 && c <= 'h1b) q.op = XUnify;
    else s = s | sb(70);
    if (q.op == XRead || q.op == XWrite || q.op == XWriteStack || q.op == XUnify) begin
      PV ma = g.wr[mar]; PV dt = g.wr[mdr];
      if (ma.k == KNone) s = s | sb(71);
      else if (ma.k == KStale) s = s | sb(72);
      else if (ma.k != KVal) s = s | sb(73);
      if (q.op == XRead) begin if (isValid(q.nw[mdr])) s = s | sb(75); end
      else if (dt.k != KVal) s = s | sb(74);
      q.mdr = mdr; q.addr = ma.v; q.data = dt;
      if (step && !isValid(q.nw[mar])) q.nw = setW(q.nw, mar, pv(ma.tag, ma.v + 1));
    end
    if (m.misc) q.nw = setW(q.nw, wMDR2, pv(0, 0));             // r6: exec_misc_read
    return tuple2(s, q);
  endmethod
endmodule

endpackage
