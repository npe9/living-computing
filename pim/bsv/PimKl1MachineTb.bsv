// PimKl1MachineTb.bsv -- F5: the machine of PimKl1Machine.bsv run by
// ref/pu/f5_machine.py.  Nothing here comes from a tape of the run: the
// driver loads a start state (f4_count's start, or a checkpoint) with the
// poke words of u4_lockstep.OP, then GO; the machine runs KL1 code from its
// memory until the instruction count asked for, a stop, or the idle goal.
//
// The idle goal is where the devices are (OURS, owner decisions 19-22, 30,
// 36, 39): at cell 202 with no event pending the driver is asked; it plays
// the FEP and the SCSI bus with ref/pimm/fep.py and f4_count's own
// deliver_reply / fire_alarm, reading and writing this memory through the
// pipe, and sets W1f's event bit and slit_check.
package PimKl1MachineTb;

import PimKl1Pu::*;
import PimKl1PuShow::*;
import PimKl1Machine::*;

import "BDPI" function ActionValue#(Bit#(64)) pu_io_next();              // the driver's next word
import "BDPI" function Action pu_io_emit(Bit#(64) a, Bit#(64) b);        // to the driver
import "BDPI" function Action pu_io_kind(Bit#(32) idx);                  // one instruction of this decode entry done

typedef enum { MScript, MDump, MFetch, MSetup, MRun, MEvent } MSt deriving (Bits, Eq);
// why the machine came back to the driver
typedef enum { EvLimit, EvIdle, EvSStage, EvPu, EvPending, EvNpc } Ev deriving (Bits, Eq);

Bit#(32) idleCell = 'h202;                // f4_count.IDLE_CELL, the idle goal's `execute 0, 202`
Bit#(32) idleWord = 'h6100fffe;           // f4_count.EXEC_SELF
Bit#(32) eventBits = 'h00980000;            // pstr bits 19 (net), 20 (packet), 23 (alarm)

(* synthesize *)
module mkPimKl1MachineTb(Empty);
  PuMem mem <- mkPuMemBdpi;
  Kl1Pu pu <- mkKl1Pu(mem);
  SStage ss <- mkSStage(mem, pu);

  Reg#(MSt) st <- mkReg(MScript);
  Reg#(Bit#(32)) memA <- mkReg(0);
  Reg#(Bit#(32)) pc <- mkReg(0);
  Reg#(Bit#(32)) count <- mkReg(0);
  Reg#(Bit#(64)) words <- mkReg(0);
  Reg#(Bit#(32)) limit <- mkReg(0);
  Reg#(Bool) trace <- mkReg(False);
  Reg#(Bit#(8)) di <- mkReg(0);
  Reg#(Ev) ev <- mkReg(EvLimit);
  Reg#(Bit#(96)) evStop <- mkReg(0);
  Reg#(Bit#(16)) evUpc <- mkReg(0);
  Reg#(Bit#(3)) ei <- mkReg(0);
  Reg#(Bit#(9)) idx <- mkReg(0);

  function Action event_(Ev e, Bit#(96) s, Bit#(16) u);
    action ev <= e; evStop <= s; evUpc <= u; ei <= 0; st <= MEvent; endaction
  endfunction

  rule script (st == MScript);
    let w <- pu_io_next;
    Bit#(8) ix = w[55:48]; Bit#(4) kk = w[47:44]; Bit#(4) aux = w[43:40];
    PV v = PV { k: unpack(truncate(kk)), tag: w[39:32], v: w[31:0] };
    case (w[63:56])
      0: $finish(0);
      1: begin pu.reset; count <= 0; words <= 0; end
      2: pu.pokeR(truncate(ix), v);
      3: pu.pokeW(truncate(ix), v);
      4: pu.pokeA(truncate(ix), v);
      5: pu.pokeWr(truncate(ix), v);
      8: pu.pokeCond(case (kk) 0: CNone; 1: (w[0] == 1 ? CTrue : CFalse); 2: CPoison; default: CStale; endcase);
      9: pu.pokeCC(CCyc { k: aux == 0 ? TNone : aux == 1 ? TS : TE, cyc: w[31:0] });
      'ha: pu.pokeTdar(Tdar { k: kk == 0 ? TNone : kk == 1 ? TS : TE, cyc: w[31:0], b: w[39:32] });
      'hb: pu.pokeFlag(truncate(ix), kk == 0 ? Invalid : tagged Valid (w[0] == 1));
      'hc: pu.pokeAlfNone;
      'hd: pu.pokeIr(v, aux[0] == 1);
      'he: pu.stkClear;
      'h12: pu.pokeSreg(truncate(ix), v);
      'h13: pu.pokeMode(truncate(w[3:0]));
      'h14: pu.pokeAlf(truncate(ix), v);
      'h15: mem.load;
      'h20: begin limit <= w[31:0]; trace <= ix != 0; st <= MFetch; end      // GO
      'h21: pc <= w[31:0];
      'h22: begin di <= 0; st <= MDump; end                                  // the whole state back
      'h23: count <= w[31:0];
      'h24: words <= { words[63:32], w[31:0] };
      'h25: words <= { w[31:0], words[31:0] };
      'hff: noAction;
      default: begin $display("BAD script op %h", w); $finish(1); end
    endcase
  endrule

  rule dump (st == MDump);
    if (di == 170) begin pu_io_emit('h44, 0); st <= MScript; end
    else begin pu_io_emit('h53, pu.dump(di)); di <= di + 1; end
  endrule

  // the instruction boundary: the count, the idle goal, else the next cell
  rule fetch (st == MFetch);
    let c <- mem.read(pc);
    Bool pending = pu.peekFlag(fSlit) == tagged Valid True && (pu.peekW('h1f).v & eventBits) != 0;
    if (count == limit) event_(EvLimit, 0, 0);
    else if (pc == idleCell && c == pv('h23, idleWord) && !pending) event_(EvIdle, 0, 0);
    else begin ss.req(pc); st <= MSetup; end
  endrule

  rule setup (st == MSetup);
    let r <- ss.resp;
    idx <= r.idx;
    if (r.stop != 0) event_(EvSStage, zeroExtend(r.stop), 0);
    else begin pu.exec(r.start, False); st <= MRun; end
  endrule

  rule run (st == MRun);
    let r <- pu.result;
    if (trace) showRes(r);
    if (r.stop != 0) event_(EvPu, r.stop, r.upc);
    else begin
      words <= words + 1;
      if (r.next matches tagged Valid .n) pu.exec(n, False);
      else begin
        // routine_check.held_npc: what the end left in R04 is the next
        // address; an end word that wrote R04 itself wrote one past it
        // (u2_append.END_WORD_R04)
        PV r04 = pu.peekR(4);
        Bool wrote = False;
        for (Integer k = 0; k < 4; k = k + 1)
          if (r.regw[k] matches tagged Valid .e &&& e.n == NR && e.i == 4) wrote = True;
        if (!pu.stkEmpty) event_(EvPending, 0, r.upc);
        else if (r04 == pv('h26, pc + 1) || r04.k == KVal) begin
          pc <= r04 == pv('h26, pc + 1) ? pc + 1 : wrote ? r04.v - 1 : r04.v;
          count <= count + 1;
          pu_io_kind(zeroExtend(idx));
          st <= MFetch;
        end
        else event_(EvNpc, 0, r.upc);
      end
    end
  endrule

  rule tell (st == MEvent);
    ei <= ei + 1;
    case (ei)
      0: pu_io_emit('h4e, zeroExtend(count));
      1: pu_io_emit('h57, words);
      2: pu_io_emit('h50, zeroExtend(pc));
      3: pu_io_emit('h55, zeroExtend(evUpc));
      4: pu_io_emit('h51, evStop[63:0]);
      5: pu_io_emit('h52, zeroExtend(evStop[95:64]));
      default: begin pu_io_emit('h45, zeroExtend(pack(ev))); st <= MScript; end
    endcase
  endrule
endmodule

endpackage
