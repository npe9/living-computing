// Psi3Seq.bsv -- the microsequencer (docs/psi3_hw_spec.md 3, 4): the condition
// multiplexer into COND, the tag dispatch into TDAR, the micro stack, and the
// next microaddress, formed from the state the words before left.  COND is
// formed in one word and tested in a later one.
package Psi3Seq;

import RegFile::*;
import Vector::*;
import PimKl1Pu::*;
import Psi3Types::*;
import Psi3Phase2::*;

typedef enum { Next, Jump, Call, Return, End } Kind deriving (Bits, Eq);

interface Psi3Seq;
  method Action start;                                // a new instruction: nothing latched
  method Tuple2#(Stop, P3R) next(RegsV g, MIR m, P1R o, P2R q);
  method Action commit(Bit#(16) upc, P3R r);
  method Action pokeCond(CV c);
  method Action pokeCC(CCyc c);
  method Action pokeTdar(Tdar t);
  method Bit#(32) cycle;
endinterface

module mkPsi3Seq(Psi3Seq);
  RegFile#(Bit#(9), Bit#(8)) tgt <- mkRegFileFullLoad("build/psi3/tgt.hex");
  Reg#(CV) cond <- mkReg(CNone);
  Reg#(CCyc) condCyc <- mkReg(CCyc { k: TNone, cyc: 0 });
  Reg#(Tdar) tdar <- mkReg(Tdar { k: TNone, cyc: 0, b: 0 });
  Vector#(32, Reg#(Bit#(16))) mstk <- replicateM(mkReg(0));
  Reg#(UInt#(6)) sp <- mkReg(0);
  Reg#(Bit#(32)) cyc <- mkReg(0);                     // the word's number in its instruction

  // CNDF: (stop, COND, formed this word, TDAR, set this word)
  function Tuple5#(Stop, CV, Bool, Tdar, Bool) condition(RegsV g, MIR m, P1R o, P2R q);
    MW x = m.x; let cnd = fCND(x); let e1 = fEM1(x); Bool forms = condForms(x);
    Stop s = 0; CV c = cond; Bool formed = False;
    Tdar t = Tdar { k: TE, cyc: cyc, b: 0 }; Bool set = False;
    AluSeen al = fromMaybe(AluSeen { a: pvNone, b: pvNone, v: pvNone }, q.seen);
    PV a = fromMaybe(pvNone, q.as1s); PV s1v = fromMaybe(pvNone, o.s1);
    Bool rare = cnd == 7 && forms;
    Alf la = g.alf;
    if (rare && e1 >= 'h30) begin                      // case_tag_setup mdr1 / mdr2, a TGT column
      if (jk(x) == 5 || fJMP(x) == 9 || fJMP(x) == 'hd) s = sb(40);
      PV src = g.wr[e1[0] == 0 ? wMDR1 : wMDR2];
      if (src.k != KVal) s = s | sb(41);
      t.b = tgt.sub({7 - e1[3:1], src.tag[5:0]});
      set = True;
    end
    else if (rare && e1 <= 8) begin                    // the set_alf latch
      formed = True;
      if (la.k == ANone) s = sb(42);
      else if (la.k == APoison) c = CPoison;
      else if (unk(la.a) || unk(la.b) || unk(la.v)) c = CStale;
      else case (e1)
        0: c = cvOf(la.v.v == 0);
        1: c = cvOf(la.v.v[31] == 1);
        2: if (g.alfCy == CNone) s = sb(42); else c = g.alfCy;
        3: if (g.alfOvf matches tagged Valid .v) c = cvOf(v); else s = sb(42);
        4: c = cvOf(la.a.tag[5:0] == la.b.tag[5:0]);
        5: c = cvOf(la.a.v == la.b.v);
        7: c = cvOf(la.a.v > la.b.v);
        8: if (g.alfOvf matches tagged Valid .v) c = cvOf((la.v.v[31] == 1) != v); else s = sb(42);
        default: c = CPoison;                          // alf_less: not decided
      endcase
    end
    else if ((rare && e1 == 'h0d) || (cnd == 6 && forms)) begin          // lc_zero, lc_one
      formed = True;
      if (unk(g.r[3])) s = sb(43);
      c = cvOf(g.r[3].v == (cnd == 6 ? 1 : 0));
    end
    else if (cnd == 7 && jk(x) == 0 && (e1 == 'h2c || e1 == 'h2d)) begin   // the dereference set-up (kl0_count (6))
      if (!isValid(q.as1s)) s = sb(44);
      else if (a.k == KStale) s = sb(45);
      Bit#(6) tg = a.tag[5:0];
      t.b = tg == 6 ? 8 : tg == 7 ? 12 : tg == fEM2(x) ? 0 : 4;
      set = True;
    end
    else if (rare && e1 == 'h28 && isValid(o.s1) && s1v.k != KPoison) begin
      formed = True; c = s1v.k == KStale ? CStale : cvOf(s1v.tag[0] == 1);
    end
    else if (cnd == 7 && jk(x) == 0 && e1 == 'h28) begin formed = True; c = CPoison; end
    else if (rare && isValid(flagCond(e1))) begin
      formed = True;
      let f = g.fl[validValue(flagCond(e1))];
      if (!isValid(f)) s = sb(47);
      c = cvOf(fromMaybe(False, f));
    end
    else if (rare && g.mode.chg && r2Cond(e1)) begin formed = True; c = CFalse; end      // chgPROC's r2
    else if (cnd == 7 && jk(x) == 0 && e1 != 9 && e1 != 'ha && e1 != 'h29) s = sb(48);
    else if (cnd != 0 && forms) begin
      formed = True;
      if (a.k == KStale || (isValid(q.seen) && al.v.k == KStale)) c = CStale;
      else case (cnd)
        1: begin                                       // carry
          let cy = aluCarry(x, al);
          if (!isValid(q.seen) || !isValid(cy)) s = sb(50);
          c = cvOf(fromMaybe(False, cy));
        end
        2: c = isValid(q.seen) ? cvOf(al.v.v == 0) : CTrue;              // zero
        3: c = isValid(q.seen) ? cvOf(al.v.v[31] == 1) : CFalse;         // sign
        4: begin                                       // the two inputs' tags equal
          if (!isValid(q.seen) || al.a.k != KVal || al.b.k != KVal) s = sb(49);
          c = cvOf(al.a.tag[5:0] == al.b.tag[5:0]);
        end
        5: begin                                       // equal: on a compare, tag and value
          if (!isValid(q.seen) || al.a.k != KVal || al.b.k != KVal) s = sb(52);
          Bool cmp = fALF(x) == 1 && fAS1(x) != 2 && fAS1(x) != 3;
          c = cvOf(cmp ? al.a.v == al.b.v && al.a.tag[5:0] == al.b.tag[5:0] : al.v.v == 0);
        end
        7: begin
          Bit#(34) sa = signExtend(al.a.v); Bit#(34) sbv = signExtend(al.b.v);
          Bit#(34) r = fALF(x) == 0 ? sa + sbv : sa - sbv;
          if (!isValid(q.seen)) s = sb(53);
          else if (e1 == 'h0a) begin
            if (fALF(x) != 1) s = sb(54);
            c = cvOf(signedLT(al.a.v, al.b.v));
          end
          else if (e1 == 'h29) begin
            if (al.a.k != KVal) s = sb(55);
            c = cvOf(al.a.tag[0] == 1);
          end
          else if (e1 == 9) begin
            if (fALF(x) > 1) s = sb(56);
            c = cvOf(r != signExtend(r[31:0]));
          end
          else s = sb(57);
        end
        8, 'ha, 'hc, 'he: begin                        // the S1 bus's tag against an emit
          Bit#(6) e = cnd == 'ha ? fEM2(x) : e1;
          Bit#(3) sh = 2 + zeroExtend(e1[1:0]);
          if (!isValid(o.s1) || s1v.k == KPoison || s1v.k == KNone) s = sb(58);
          else if (s1v.k == KStale) c = CStale;
          else c = cvOf(cnd == 'he ? (s1v.tag[5:0] >> sh) == (e1 >> sh)
                      : cnd == 'hc ? (s1v.tag[5:0] | 1) == (e | 1) : s1v.tag[5:0] == e);
        end
        'hf: begin                                     // the AS1 input's tag, its upper bits
          Bit#(3) sh = 2 + zeroExtend(e1[1:0]);
          if (a.k != KVal) s = sb(59);
          c = cvOf((a.tag[5:0] >> sh) == (e1 >> sh));
        end
        default: begin                                 // 9, b, d: the AS1 input's tag against an emit
          if (!isValid(q.as1s)) s = sb(51);
          Bit#(8) e = zeroExtend(cnd == 'hb ? fEM2(x) : e1);
          c = cvOf(cnd == 'hd ? (a.tag & 62) == (e & 62) : a.tag == e);
        end
      endcase
    end
    return tuple5(s, c, formed, set ? t : tdar, set);
  endfunction

  method Tuple2#(Stop, P3R) next(RegsV g, MIR m, P1R o, P2R q);
    MW x = m.x; Bit#(16) upc = m.upc;
    match {.cs, .condN, .formed, .tdarN, .tset} = condition(g, m, o, q);
    Stop s = cs;
    let j = jk(x); let jf = fJMP(x); let em = fEM(x);
    Bool ok = cond == CTrue || cond == CFalse;         // COND as the words before left it
    Bool t = cond == CTrue;
    Bit#(16) page = (upc & ~16'h3ff) | (em & 'h3ff);
    Bit#(16) near = upc + sgn4(fEM3(x));
    PV jr = g.sreg[16];
    Kind kind = Next; Bit#(16) target = 0; Maybe#(PV) jrW = Invalid;
    Bool tests = False; Stop noCond = 0;
    case (jf)
      0: kind = Next;
      8: begin tests = True; noCond = sb(82); if (t) kind = Jump; target = near; end      // goto if
      9: begin tests = True; noCond = sb(82); if (t) kind = Call; target = em; end        // call if
      'hd: begin tests = True; noCond = sb(82); if (!t) kind = Call; target = em; end     // call unless
      'hf: begin tests = True; noCond = sb(82); if (!t) kind = Call; target = page; end
      'ha: begin tests = True; noCond = sb(85); if (t) kind = Jump; target = page; end    // goto if, unless
      'hc: begin tests = True; noCond = sb(85); if (!t) kind = Jump; target = near; end
      'he: begin tests = True; noCond = sb(85); if (!t) kind = Jump; target = page; end
      'hb: begin tests = True; noCond = sb(85); if (t) kind = Call; target = page; end
      4: begin kind = Jump; target = near; end
      5: begin kind = Call; target = em; end
      6: begin kind = Jump; target = page; end
      7: begin kind = Call; target = page; end
      2: begin                                         // case_branch near, on a TDAR of the word before or S
        kind = Jump;
        if (tdarN.k == TNone || (tdarN.k == TE && tdarN.cyc != cyc - 1)) s = s | sb(80);
        else if ((near[4:0] & tdarN.b[4:0]) != 0 || tdarN.b > 31) s = s | sb(81);
        target = near | zeroExtend(tdarN.b);
      end
      3: begin                                         // case_branch, on TDAR as it stood before the word
        kind = Jump;
        if (tdar.k == TNone || (tdar.k == TE && tdar.cyc >= cyc)) s = s | sb(86);
        if ((page[5:0] & tdar.b[5:0]) != 0 || tdar.b > 63) s = s | sb(87);
        target = page | zeroExtend(tdar.b);
      end
      default: begin                                   // 1: jump, return or end, by EM
        Bit#(16) base = (em & 'h7ff0) | zeroExtend(fCND(x));
        Bool taken = True;
        if (em == 'h7fff) s = s | sb(84);
        else if (em[3:0] == 'hf) jrW = tagged Valid pv(0, zeroExtend(base));                // load_jr
        else begin
          if (em[3] == 1) begin
            kind = Jump; target = base;
            if (em[2] == 1 && jr.k != KVal) s = s | sb(88);
            if (em[3:0] == 'hc) target = truncate(jr.v + zeroExtend(base >> 4)) & 'h7fff;   // goto jr + n
            else if (em[2] == 1) target = base | zeroExtend(jr.v[3:0]);
          end
          else kind = em[2] == 1 ? Return : End;
          if (em[1] == 1) begin
            tests = True; noCond = sb(89);
            taken = em[0] == 1 ? !t : t;
          end
          else if (em[0] == 1 && !(kind == Jump && em[2] == 1)) s = s | sb(90);
          if (!taken) kind = Next;
        end
      end
    endcase
    if (tests && !ok) s = s | noCond;
    if (kind == Return && sp == 0) s = s | sb(92);
    if (kind == Call && sp == 32) s = s | sb(95);
    Maybe#(Bit#(16)) nxt = case (kind)
      Next: tagged Valid (upc + 1);
      Return: tagged Valid mstk[sp - 1];
      End: tagged Invalid;
      default: tagged Valid target;
    endcase;
    return tuple2(s, P3R { condN: condN, ccN: formed ? CCyc { k: TE, cyc: cyc } : condCyc, tdarN: tdarN,
                           nxt: nxt, push: kind == Call, pop: kind == Return,
                           drop: kind == End && sp != 0, jrW: jrW });
  endmethod

  method Action commit(Bit#(16) upc, P3R r);
    cond <= r.condN; condCyc <= r.ccN; tdar <= r.tdarN;
    if (r.push) begin mstk[sp] <= upc + 1; sp <= sp + 1; end
    else if (r.pop) sp <= sp - 1;
    else if (r.drop) sp <= 0;
    cyc <= cyc + 1;
  endmethod
  method Action start;
    cond <= CNone; condCyc <= CCyc { k: TNone, cyc: 0 }; tdar <= Tdar { k: TNone, cyc: 0, b: 0 };
    sp <= 0; cyc <= 0;
  endmethod
  method Action pokeCond(CV c) = cond._write(c);
  method Action pokeCC(CCyc c) = condCyc._write(c);
  method Action pokeTdar(Tdar t) = tdar._write(t);
  method Bit#(32) cycle = cyc;
endmodule

endpackage
