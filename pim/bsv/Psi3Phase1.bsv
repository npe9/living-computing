// Psi3Phase1.bsv -- E's phase 1 (docs/psi3_hw_spec.md 4): one value over each
// of the S1 and S2 buses, from the phase-1 registers (RF, WR, IR, DR) and the
// microword's emits into the phase-2 registers.  pu.py's evaluate up to the
// ALU, under kl0_count.install_rules.
package Psi3Phase1;

import Vector::*;
import PimKl1Pu::*;
import Psi3Types::*;

typedef struct { Stop stop; RN f; Bit#(8) n; } Sel deriving (Bits);

// a register-file select (pu.sel_name with kl0_count (5)): shared by the
// buses and by phase 2's DSTF
function Sel selName(RegsV g, Bit#(16) upc, MW x, Bit#(5) sel);
  Sel s = Sel { stop: 0, f: NR, n: zeroExtend(sel) };
  let e = fEM1(x);
  if (sel == 'hd && e <= 'hf) s.n = 'h10 | zeroExtend(e);        // R(10 | EM1), WRBF set or clear
  else if (fWRB(x)) begin
    if (sel == 'hd) s.stop = sb(20);
    else if (sel >= 'h10) s.f = NW;
  end
  else if (sel == 'hd) begin                                   // W(EM1)
    let j = fJMP(x);
    // chgPROC's r3: 7b78 selects by EM1 though its jump takes EM's low ten bits
    Bool long = upc == 'h7b78 && (j == 3 || j == 6 || j == 7 || j == 'ha || j == 'hb || j == 'he || j == 'hf)
                && !em1OtherFieldNoJump(x);
    if (e < 'h10 || e > 'h1f || (em1OtherField(x) && !long)) s.stop = sb(21);
    s.f = NW; s.n = zeroExtend(e);
  end
  else if (sel >= 8 && sel <= 'hb) begin                        // A[op / x / y / z]
    s.f = NA;
    if (g.ir.k != KVal) s.stop = sb(22);
    s.n = irByte(g.ir.v, sel[1:0]);
  end
  return s;
endfunction

function Bit#(8) irByte(Bit#(32) i, Bit#(2) k) =
  case (k) 0: zeroExtend(i[28:24]); 1: i[23:16]; 2: i[15:8]; default: i[7:0]; endcase;

function PV regRead(RegsV g, RN f, Bit#(8) n) =
  n >= 32 ? pvNone : f == NR ? g.r[n[4:0]] : f == NW ? g.w[n[4:0]] : g.a[n[4:0]];

typedef struct { Stop stop; PV v; Maybe#(RdE) log; Maybe#(PV) step; Maybe#(Bit#(6)) seed; } Rd1 deriving (Bits);

interface Psi3Phase1;
  method P1R buses(RegsV g, MIR m);
endinterface

module mkPsi3Phase1(Psi3Phase1);
  // DR: what the special register the word before read (pu.read_dr)
  function Rd1 readDr(RegsV g);
    Rd1 r = Rd1 { stop: 0, v: pv(0, 0), log: Invalid, step: Invalid, seed: Invalid };
    if (g.mode.chg && g.miscPrev)                              // r6: exec_misc_read gave 0
      r.log = tagged Valid RdE { n: NSR, i: 'hff, v: pv(0, 0) };
    else if (g.drPrev matches tagged Valid .n &&& sregNamed(n)) begin
      if (g.sreg[n].k != KNone) r.v = g.sreg[n];
      else if (g.mode.chg) r.seed = tagged Valid n;            // r8
      else r.stop = sb(5);
      r.log = tagged Valid RdE { n: NSR, i: zeroExtend(n), v: r.v };
    end
    else r.stop = sb(5);
    return r;
  endfunction

  function Rd1 readSel(RegsV g, Bit#(16) upc, MW x, Bit#(5) sel, Bool bus1);
    Rd1 r = Rd1 { stop: 0, v: pv(0, 0), log: Invalid, step: Invalid, seed: Invalid };
    Bool imm = bus1 ? (sel >= 5 && sel <= 7) : (sel == 'hd && (!fWRB(x) || g.mode.chg));   // chg: r1
    if (sel == 0 && bus1) r = readDr(g);
    else if (sel == 0 && !fWRB(x)) r.v = pv(0, 0);              // S2 select 0: zero
    else if (imm) begin
      RN nm = !bus1 || sel == 7 ? NEM3 : sel == 5 ? NEM1 : NEM2;
      r.v = pv(0, nm == NEM1 ? zeroExtend(fEM1(x)) : nm == NEM2 ? zeroExtend(fEM2(x)) : zeroExtend(fEM3(x)));
      r.log = tagged Valid RdE { n: nm, i: 0, v: r.v };
    end
    else if (sel == 'hc && !fWRB(x)) begin                     // A[rfar], RFAR stepped
      PV rf = g.r[6];
      PV v = rf.v < 32 ? g.a[rf.v[4:0]] : pvNone;
      if (unk(rf)) r.stop = sb(23);
      else if (rf.k != KVal) r.stop = sb(24);
      else if (v.k == KNone) r.stop = sb(25);
      r.v = v;
      r.log = tagged Valid RdE { n: NA, i: rf.v[7:0], v: v };
      r.step = tagged Valid pv(rf.tag, rf.v + 1);
    end
    else begin
      // S1 select e: special register 1, the argument registers in use, is
      // kept in R0e (kl0_count (9)); another number is not modelled
      let s = selName(g, upc, x, sel);
      PV v = regRead(g, s.f, s.n);
      r.stop = s.stop;
      if (sel == 'he && bus1 && !fWRB(x) && fEM1(x) != 1) r.stop = sb(sbSreg);
      else if (s.stop == 0 && v.k == KNone) r.stop = sb(26);
      r.v = v;
      r.log = tagged Valid RdE { n: s.f, i: s.n, v: v };
    end
    return r;
  endfunction

  method P1R buses(RegsV g, MIR m);
    MW x = m.x;
    P1R o = P1R { stop: 0, reads: replicate(Invalid), nw: replicate(Invalid), s1: Invalid,
                  rfar: replicate(Invalid), seed: Invalid };
    let sd1 = fSD1(x); let cnd = fCND(x); Bool forms = condForms(x);
    // S1: a load of one or two phase-2 registers, or a value for COND alone
    Bool s1Cond = forms && (cnd == 8 || cnd == 'ha || cnd == 'hc || cnd == 'he
                            || (cnd == 7 && fEM1(x) == 'h28 && fSC1(x) != 0));
    if (sd1 != 0 || s1Cond) begin
      let r = readSel(g, m.upc, x, fSC1(x), True);
      o.stop = r.stop; o.reads = add2(o.reads, r.log); o.rfar = add2(o.rfar, r.step); o.seed = r.seed;
      o.s1 = tagged Valid r.v;
      PV v = r.v;
      if (sd1 != 0) begin
        if (fTGI(x)[0] == 1 && v.k != KStale) begin
          if (v.k != KVal) o.stop = o.stop | sb(27);
          v.tag = stampTag(x);
        end
        if (sd1 == 2) begin o.nw = setW(o.nw, wMDR1, v); o.nw = setW(o.nw, wMAR1, v); end
        else if (sd1 == 3) begin o.nw = setW(o.nw, wMDR2, v); o.nw = setW(o.nw, wMAR2, v); end
        else o.nw = setW(o.nw, sd1, v);
      end
    end
    // S2
    let sc2 = fSC2(x); let sd2 = fSD2(x);
    if (sc2 == 3 && !fWRB(x) && g.dpt.k == KNone) o.stop = o.stop | sb(6);      // dpt_ir_pull
    if (sd2 != 0) begin
      Rd1 r = Rd1 { stop: 0, v: pv(0, 0), log: Invalid, step: Invalid, seed: Invalid };
      function Rd1 file(RN f, Bit#(8) n, Bool bad, Stop why);
        PV v = regRead(g, f, n);
        return Rd1 { stop: bad ? why : v.k == KNone ? sb(26) : 0, v: v,
                     log: tagged Valid RdE { n: f, i: n, v: v }, step: Invalid, seed: Invalid };
      endfunction
      let e2 = fEM2(x);
      if (sc2 >= 8 && sc2 <= 'hc) r.v = pv(0, sc2Imm(x));
      else if (sc2 == 1) begin                                 // a field of the instruction
        if (g.ir.k != KVal) r.stop = sb(28);
        r.v = pv(0, extIr(g.ir.v, e2[3:0]));
        r.log = tagged Valid RdE { n: NIR, i: 0, v: r.v };
      end
      else if (sc2 == 2 && !fWRB(x)) begin                      // the instruction's second cell
        if (g.dpt.k == KNone) r.stop = sb(6);
        r.v = g.dpt;
        r.log = tagged Valid RdE { n: NSR, i: 63, v: r.v };
      end
      else if (sc2 == 'he) begin                               // R(10 | EM2), W(EM2)
        if (fWRB(x)) r = file(NR, 'h10 | zeroExtend(e2), em2Busy(x) || e2 > 'hf, sb(29));
        else r = file(NW, zeroExtend(e2), em2Busy(x) || e2 < 'h10 || e2 > 'h1f, sb(29));
      end
      else if (sc2 >= 4 && sc2 <= 7 && !fWRB(x))
        r = file(NA, irByte(g.ir.v, sc2[1:0]), g.ir.k != KVal, sb(22));
      else r = readSel(g, m.upc, x, sc2, False);
      WrIx d = sd2 == 1 ? wYR : sd2 == 2 ? wMDR1 : wMDR2;
      if (isValid(o.nw[d])) o.stop = o.stop | sb(30);
      o.nw = setW(o.nw, d, r.v);
      o.stop = o.stop | r.stop; o.reads = add2(o.reads, r.log); o.rfar = add2(o.rfar, r.step);
    end
    return o;
  endmethod
endmodule

endpackage
