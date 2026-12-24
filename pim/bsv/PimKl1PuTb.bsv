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
import PimKl1Pu::*;
import PimKl1PuShow::*;

(* synthesize *)
module mkPimKl1PuTb(Empty);
  PuMem mem <- mkPuMemBdpi;
  PuMemPort port <- mkPuMemFlat(mem);
  Kl1Pu pu <- mkKl1Pu(port);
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
    showRes(r);
  endrule
endmodule

endpackage
