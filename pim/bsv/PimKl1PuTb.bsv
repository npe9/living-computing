// PimKl1PuTb.bsv -- the U4a lockstep bench (bsv/run_pu_lockstep.sh).
// It plays build/pu/script.hex, written by ref/pu/u4_lockstep.py from
// ref/pu's pinned runs: the harness's pokes (the state ref/pu's harness
// writes between held words: OURS stand-ins, the S stage's set-up, the
// boot's cells) and EXEC upc, one per held word.  The PU computes each
// word from its own WCS; the bench prints its cycle record in
// u4_lockstep.canon's format, or "X upc reason" where it stops.
// Script word: [63:56] op, [55:48] index, [47:44] kind, [43:40] aux,
// [39:32] tag, [31:0] value (u4_lockstep.OP).
package PimKl1PuTb;

import RegFile::*;
import Vector::*;
import PimKl1Pu::*;

function Action pvW(PV v);
  case (v.k)
    KNone:    $write("-");
    KVal:     $write("%h:%h", v.tag, v.v);
    KPoison:  $write("P");
    KStale:   $write("S");
    KUnknown: $write("U");
  endcase
endfunction

function Action nameW(RN n, Bit#(8) i);
  case (n)
    NR: $write("R%h", i);
    NW: $write("W%h", i);
    NA: $write("A%h", i);
    NEM1: $write("EM1");
    NEM2: $write("EM2");
    NEM3: $write("EM3");
    NIR: $write("IR");
    NSR: if (i == 63) $write("dpt_ir"); else $write("istr");
  endcase
endfunction

function Action flagW(FlIx f);
  case (f)
    0: $write("CGCF"); 1: $write("COL"); 2: $write("MRP"); 3: $write("PMPF"); 4: $write("SUSPF");
    5: $write("csbrk"); 6: $write("exsw00"); 7: $write("interrupt"); 8: $write("interrupt_all");
    9: $write("slit_check"); 10: $write("sw00"); 11: $write("sw01"); 12: $write("sw02"); 13: $write("trcmd");
    14: $write("exsw02"); 16: $write("GMI"); default: $write("exsw01");
  endcase
endfunction

// the stop reasons (the bits of PimKl1Pu.bsv's Stop)
function Action stopW(Bit#(8) s);
  case (s)
    1: $write("micro_pc outside the control store");
    2: $write("illegal-instruction trap");
    3: $write("zero microinstruction");
    4: $write("DBGF set");
    5: $write("DR read: not after a special-register read, or the register not set");
    20: $write("select d (WRBF) with EM1 not decided");
    21: $write("select d (WRBF clear) with EM1 not decided");
    22: $write("operand select with no instruction in IR");
    23: $write("select c (++ rfar) with RFAR unset");
    24: $write("select c (++ rfar) with RFAR not a value");
    25: $write("read of A[rfar], never set");
    26: $write("read of a register never set");
    27: $write("TGIF stamp on a value that is not one");
    28: $write("SC2F 1: no instruction in IR");
    29: $write("SC2F e with EM2 in use or over f");
    30: $write("SD1F and SD2F load one register");
    31: $write("ALU constant: EM1 and EM2 both in use");
    32: $write("ALU input from a read of memory never written");
    33: $write("ALU input never set");
    34: $write("MRB with a TGIF stamp");
    35: $write("ALU operation not modelled");
    36: $write("ALF 2 special operation not decided");
    40: $write("case_tag_setup in a JMPF word whose EM1 is not free");
    41: $write("case_tag_setup on an MDR that is not a value");
    42: $write("cond alf_*: no set_alf latch");
    43: $write("lc condition with R03 unset or not known");
    44: $write("dereference set-up with no ALU input");
    45: $write("dereference set-up on a value the harness does not know");
    46: $write("dereference set-up: a ref or immediate row (read, not run)");
    47: $write("CNDF 7 flag condition, value not given");
    48: $write("CNDF 7 EM1: TGT column or condition UNKNOWN");
    49: $write("CNDF (condition not known)");
    50: $write("CNDF 1 (condition not known)");
    51: $write("CNDF 9/b/d with no ALU input");
    52: $write("CNDF 5 with no ALU operation");
    53: $write("CNDF 7 with no ALU operation");
    54: $write("CNDF 7 EM1 0a (lt) without a subtract");
    55: $write("CNDF 7 EM1 29 with no ALU input");
    56: $write("CNDF 7 EM1 09 (overflow) without an add/subtract");
    57: $write("CNDF 7 EM1 (condition UNKNOWN)");
    58: $write("CNDF 8/a/c/e with no S1-bus value");
    59: $write("CNDF f with no ALU input");
    60: $write("ADF 3");
    61: $write("ADF and a bus load one register");
    62: $write("DSTF c (++ rfar) with RFAR unset");
    63: $write("bench: An index over 63");
    64: $write("MCF set_alf with no ALU operation");
    65: $write("MCF -- lc with R03 unset or not known");
    66: $write("MCF not modelled");
    67: $write("MCF 20 with R02 unset or not known");
    70: $write("CCF not modelled");
    71: $write("CCF: MAR never set");
    72: $write("CCF: MAR holds a value the harness does not know (STALE)");
    73: $write("CCF: MAR not a value");
    74: $write("CCF: write of an MDR that is not a value");
    75: $write("CCF: read data and a load meet in an MDR");
    80: $write("JMPF 2 case_branch without a set-up");
    81: $write("JMPF 2 case_branch base overlaps TDAR");
    82: $write("JMPF 8/9/d/f conditional with no usable condition");
    83: $write("JMPF 8 (bit 26 with this kind not decided)");
    84: $write("JMPF 1 EM 7fff (special form UNKNOWN)");
    85: $write("JMPF conditional with no usable condition");
    86: $write("JMPF 3 case_branch without a set-up in the word before");
    87: $write("JMPF 3 case_branch base overlaps TDAR");
    88: $write("JMPF 1 EM bit 2: multiway, low-bit source UNKNOWN");
    89: $write("JMPF 1 conditional with no usable condition");
    90: $write("JMPF 1 with EM bit 0");
    91: $write("conditional flow (not decided)");
    92: $write("JMPF 1 return with an empty micro stack");
    93: $write("flow kind");
    94: $write("++ rfar read twice, or with RFAR written, in one word");
    68: $write("DSTF e: special register not named");
    69: $write("MCF 30 with R01 unset or not known");
    95: $write("bench: micro stack depth");
    default: $write("stop %0d", s);
  endcase
endfunction

function Bool anyBefore(Vector#(n, Bool) v, Integer j);
  Bool r = False;
  for (Integer i = 0; i < j; i = i + 1) r = r || v[i];
  return r;
endfunction

(* synthesize *)
module mkPimKl1PuTb(Empty);
  PuMem mem <- mkPuMemBdpi;
  Kl1Pu pu <- mkKl1Pu(mem);
  RegFile#(Bit#(24), Bit#(64)) script <- mkRegFileFullLoad("build/pu/script.hex");
  Reg#(Bit#(24)) ip <- mkReg(0);
  Reg#(Bool) waiting <- mkReg(False);
  Reg#(Bit#(32)) memA <- mkReg(0);

  let w = script.sub(ip);
  Bit#(8) op = w[63:56];
  Bit#(8) idx = w[55:48];
  Bit#(4) kk = w[47:44];
  Bit#(4) aux = w[43:40];
  PV v = PV { k: unpack(truncate(kk)), tag: w[39:32], v: w[31:0] };

  rule play (!waiting);
    ip <= ip + 1;
    case (op)
      0: $finish(0);
      1: begin pu.reset; mem.clear; $display("RUN %0d", idx); end
      2: pu.pokeR(truncate(idx), v);
      3: pu.pokeW(truncate(idx), v);
      4: pu.pokeA(truncate(idx), v);
      5: pu.pokeWr(truncate(idx), v);
      6: memA <= w[31:0];
      7: mem.write(memA, v);
      8: pu.pokeCond(case (kk) 0: CNone; 1: (w[0] == 1 ? CTrue : CFalse); 2: CPoison;
                     default: CStale; endcase);
      9: pu.pokeCC(CCyc { k: aux == 0 ? TNone : aux == 1 ? TS : TE, cyc: w[31:0] });
      'ha: pu.pokeTdar(Tdar { k: kk == 0 ? TNone : kk == 1 ? TS : TE, cyc: w[31:0], b: w[39:32] });
      'hb: pu.pokeFlag(truncate(idx), kk == 0 ? Invalid : tagged Valid (w[0] == 1));
      'hc: pu.pokeAlfNone;
      'hd: pu.pokeIr(v, aux[0] == 1);
      'he: pu.stkClear;
      'hf: pu.stkPush(w[15:0]);
      'h10: pu.setCycle(w[31:0]);
      'h11: begin pu.exec(w[15:0], aux[0] == 1); waiting <= True; end
      'h12: pu.pokeSreg(truncate(idx), v);                     // U3e twelfth step: istr
      'h13: pu.pokeMode(truncate(w[3:0]));                     // F5: the reading groups on
      'h14: pu.pokeAlf(truncate(idx), v);                      // F5: a copied PU's set_alf latch
      'h15: mem.load;                                          // F5 third batch: the memory from build/pu/mem.bin
      default: begin $display("BAD script op %h at %0d", op, ip); $finish(1); end
    endcase
  endrule

  rule show (waiting);
    let r <- pu.result;
    waiting <= False;
    if (r.stop != 0) begin
      $write("X %h", r.upc);
      for (Integer i = 0; i < 96; i = i + 1)
        if (r.stop[i] == 1) begin $write(" #%0d ", i); stopW(fromInteger(i)); $write(";"); end
      $display("");
    end
    else begin
      $write("W %0d %h r[", r.cycle, r.upc);
      Vector#(2, Bool) rv = map(isValid, r.reads);
      for (Integer i = 0; i < 2; i = i + 1)
        if (r.reads[i] matches tagged Valid .e) begin
          if (i > 0) $write(" ");
          nameW(e.n, e.i); $write("="); pvW(e.v);
        end
      $write("] w[");
      Integer order[6] = {1, 2, 4, 5, 6, 7};
      Vector#(6, Bool) wv = newVector;
      for (Integer i = 0; i < 6; i = i + 1) wv[i] = isValid(r.wr[order[i]]);
      for (Integer i = 0; i < 6; i = i + 1)
        if (r.wr[order[i]] matches tagged Valid .x) begin
          if (anyBefore(wv, i)) $write(" ");
          case (order[i]) 1: $write("XR="); 2: $write("YR="); 4: $write("MDR1="); 5: $write("MDR2=");
                          6: $write("MAR1="); default: $write("MAR2="); endcase
          pvW(x);
        end
      $write("] g[");
      for (Integer i = 0; i < 4; i = i + 1)
        if (r.regw[i] matches tagged Valid .e) begin
          if (i > 0) $write(" ");
          nameW(e.n, e.i); $write("="); pvW(e.v);
        end
      $write("] mr[");
      if (r.memr matches tagged Valid {.a, .x}) begin $write("%h=", a); pvW(x); end
      $write("] mw[");
      if (r.memw matches tagged Valid {.a, .x}) begin $write("%h=", a); pvW(x); end
      $write("] c=");
      case (r.cond) CNone: $write("-"); CFalse: $write("0"); CTrue: $write("1");
                    CPoison: $write("P"); CStale: $write("S"); endcase
      $write(" cc=");
      case (r.cc.k) TNone: $write("-"); TS: $write("S"); TE: $write("%0d", r.cc.cyc); endcase
      $write(" t=");
      case (r.tdar.k) TNone: $write("-"); TS: $write("S/%h", r.tdar.b);
                      TE: $write("%0d/%h", r.tdar.cyc, r.tdar.b); endcase
      $write(" m=");
      if (r.mcf matches tagged Valid .m) begin Bit#(8) m8 = zeroExtend(m); $write("%h", m8); end
      else $write("-");
      $write(" f[");
      if (r.flagw matches tagged Valid {.f, .b}) begin flagW(f); $write("=%0d", b ? 1 : 0); end
      $write("] a=");
      case (r.alf.k)
        ANone: $write("-");
        APoison: $write("P");
        ALatch: begin
          $write("("); pvW(r.alf.a); $write(","); pvW(r.alf.b); $write(",");
          if (r.alf.v.k == KStale) $write("S"); else $write("%h", r.alf.v.v);
          $write(")");
        end
      endcase
      $write(" p=");
      if (r.push matches tagged Valid .p) $write("%h", p); else $write("-");
      $write(" o=%0d n=", r.pop ? 1 : r.drop ? 2 : 0);
      if (r.next matches tagged Valid .n) $display("%h", n); else $display("-");
    end
  endrule
endmodule

endpackage
