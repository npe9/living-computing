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
import PimKl1Cu::*;
import Vector::*;

import "BDPI" function ActionValue#(Bit#(64)) pu_io_next();              // the driver's next word
import "BDPI" function Action pu_io_emit(Bit#(64) a, Bit#(64) b);        // to the driver
import "BDPI" function Action pu_io_kind(Bit#(32) idx);                  // one instruction of this decode entry done
// F5 CU: the cells the driver wrote since the last GO ({1, address}, 0 at the end)
import "BDPI" function ActionValue#(Bit#(64)) pu_mem_snooped();

// F5 CU: MSnoop (after GO: the driver's writes drop their lines), MFlush /
// MFlushW (before an event: the dirty data lines stored back, so the driver
// sees main memory current), MCount (the CU's counts to the driver)
typedef enum { MScript, MDump, MFetch, MSetup, MRun, MEvent, MSnoop, MFlush, MFlushW, MCount, MLoadW } MSt deriving (Bits, Eq);
// why the machine came back to the driver
typedef enum { EvLimit, EvIdle, EvSStage, EvPu, EvPending, EvNpc } Ev deriving (Bits, Eq);

Bit#(32) idleCell = 'h202;                // f4_count.IDLE_CELL, the idle goal's `execute 0, 202`
Bit#(32) idleWord = 'h6100fffe;           // f4_count.EXEC_SELF
Bit#(32) eventBits = 'h00980000;            // pstr bits 19 (net), 20 (packet), 23 (alarm)
// the bench's counts: 0 cycles at the boundary (MFetch), 1 R / S not hidden
// (MSetup), 2 E's run to its record (MRun), 3 instructions D fetched again,
// 4 of them after pipeline_cancel, 5 flows with pipeline_cancel; F5 pipeline
// second step: 6 R / S redone (the interlock: a register or cell it read
// written by E after), 7 R / S begun while E ran, 8 R / S dropped (another
// address, or its cells written), 9 cycles R / S waited on rf_lock; F5
// pipeline third step (row 21), an eop word with no offer: 10 R / S holds no
// bundle and D none ready, 11 R / S still working, 12 its result stale (the
// interlock), 13 its bundle's cells written, 14 an S-stage stop, 15 the limit
// or the idle cell, 16 R / S holds no bundle but D has one ready
typedef 17 NBench;

(* synthesize *)
module mkPimKl1MachineTb(Empty);
  PuMem mem <- mkPuMemBdpi;             // main memory, behind the CU
  PimCU cu <- mkPimCU;
  Kl1Pu pu <- mkKl1Pu(cu.dport);
  DStage ds <- mkDStage(cu);           // F5 pipeline: D fetches ahead while E runs
  TagPort sp <- mkTagPort(cu);          // R's and S's reads
  SStage ss <- mkSStage(sp, pu);        // the next instruction's set-up, while E runs the one before
  RStage rs <- mkRStage(sp, pu, ss.asks);   // the instruction after it: registers, the first read
  Reg#(Bit#(64)) cyc <- mkReg(0);       // Bluesim cycles in MFetch / MSetup / MRun
  Reg#(Bit#(6)) ci <- mkReg(0);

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
  // F5 pipeline: the instruction boundary's counts (BenchCounts, after the PU's;
  // ref/pu/f5_machine.py PIPE_NAMES 'b_*')
  Vector#(NBench, Reg#(Bit#(64))) bc <- replicateM(mkReg(0));
  Reg#(Bool) redirected <- mkReg(False);
  // F5 timing P3 (ref/pu/readme/f5_timing.md "P1 and P3"): an eop word that
  // took no offer leaves R04 as it wrote it, whether it wrote it, and pc + 1
  // (from pc, a register) in registers; the next pc is formed from them the
  // cycle after (the A stage takes R04 then; thesis p. 127: PC has no
  // interlock flag; INFERENCE), by pcB below, which every reader of pc at
  // the boundary uses; E's start (startE) folds it into pc, so in a run pc
  // is the register again
  Reg#(Bool) endPend <- mkReg(False);
  Reg#(PV) endR04 <- mkReg(pvNone);
  Reg#(Bool) endWr4 <- mkReg(False);
  Reg#(Bit#(32)) endPc1 <- mkReg(0);
  Bit#(32) pcB = !endPend ? pc : endR04 == pv('h26, endPc1) ? endPc1 : endWr4 ? endR04.v - 1 : endR04.v;
  Reg#(Bit#(32)) hangCount <- mkReg(0);
  Reg#(Bit#(32)) hangCyc <- mkReg(0);

  function Action event_(Ev e, Bit#(96) s, Bit#(16) u);
    action ev <= e; evStop <= s; evUpc <= u; ei <= 0; st <= MFlush; endaction
  endfunction

  rule script (st == MScript);
    let w <- pu_io_next;
    Bit#(8) ix = w[55:48]; Bit#(4) kk = w[47:44]; Bit#(4) aux = w[43:40];
    PV v = PV { k: unpack(truncate(kk)), tag: w[39:32], v: w[31:0] };
    case (w[63:56])
      0: $finish(0);
      1: begin pu.reset; count <= 0; words <= 0; for (Integer i = 0; i < valueOf(NBench); i = i + 1) bc[i] <= 0; end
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
      'h15: begin mem.load; cu.invalidateAll; cyc <= 0; st <= MLoadW; end
      'h20: begin limit <= w[31:0]; trace <= ix != 0; st <= MSnoop; end      // GO
      'h26: begin ci <= 0; st <= MCount; end                                 // the CU's counts
      'h21: begin pc <= w[31:0]; endPend <= False; end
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

  rule loadW (st == MLoadW && cu.idle);
    st <= MScript;
  endrule
  // (F5 pipeline second step, row 20: D is told too; it holds nothing here,
  // since flushReq cleared it at the event before the driver wrote)
  rule snoopDev (st == MSnoop);
    let a <- pu_mem_snooped;
    if (a[32] == 1) begin cu.snoop(a[31:0]); ds.snoop(a[31:0]); end else st <= MFetch;
  endrule
  rule flushReq (st == MFlush);
    ds.clear; ss.abort; rs.abort; rs.abortRedo; cu.flush; st <= MFlushW;
  endrule
  rule flushW (st == MFlushW && cu.idle);
    st <= MEvent;
  endrule
  // the CU's counts, then the pipeline's (F5 pipeline: PimKl1Pu NPipeCount)
  rule counts (st == MCount);
    Integer nc = valueOf(NCount);
    Integer np = valueOf(NPipeCount);
    if (ci == fromInteger(nc + np + valueOf(NBench))) begin pu_io_emit('h44, cyc); st <= MScript; end
    else begin
      pu_io_emit('h43, ci < fromInteger(nc) ? cu.count(truncate(ci))
                     : ci < fromInteger(nc + np) ? pu.count(truncate(ci - fromInteger(nc)))
                     : bc[ci - fromInteger(nc + np)]);
      ci <= ci + 1;
    end
  endrule
  rule tick (st == MFetch || st == MSetup || st == MRun);
    cyc <= cyc + 1;
    // a machine that makes no instruction for 2^24 cycles is hung: loud
    if (count != hangCount) begin hangCount <= count; hangCyc <= 0; end
    else hangCyc <= hangCyc + 1;
    if (hangCyc == 'hffffff) begin
      $display("HANG st %0d pc %h count %0d", pack(st), pcB, count);
      $finish(2);
    end
    case (st)
      MFetch: bc[0] <= bc[0] + 1;      // cycles at the boundary (waiting for D, or the redirect)
      MSetup: bc[1] <= bc[1] + 1;      // cycles in R and S
      default: bc[2] <= bc[2] + 1;     // cycles from E's start to its last record taken
    endcase
  endrule
  // E's writes to D's cells
  rule snoopE (pu.wrote matches tagged Valid .a);
    ds.snoop(a);
  endrule

  // ---- the bundles' moves (F5 split: D -> R -> S -> E; f5_pipeline.md "The split")
  Bool sHere = ss.busy && ss.bundle.pc == pcB && !ss.stale;      // the next instruction is in S
  Bool rHere = rs.busy && rs.bpc == pcB && !rs.stale;            // ... or still in R
  Bool onPath = st == MRun || st == MSetup || st == MFetch && sHere;   // (else the boundary may drop them)
  // D to R while E runs (M92 p. 428: S beside E; thesis p. 125: phase 1
  // shared with S), unless the microcode holds rf_lock (INFERENCE: rassy's
  // rf_lock / rf_unlock bracket proceed's argument loads, u2.md 2213-2224)
  Bool locked = st == MRun && pu.rfLocked;
  rule ahead (onPath && !rs.busy && ds.ready && !locked);
    let b = ds.first; ds.deq; rs.req(b);
    if (st == MRun) bc[7] <= bc[7] + 1;
  endrule
  rule lockWait (onPath && !rs.busy && ds.ready && locked);
    bc[9] <= bc[9] + 1;
  endrule
  // R to S when S is empty
  rule toS (rs.done && ss.empty);
    match {.r, .s, .stl} <- rs.resp; ss.req(r, s, stl);
  endrule
  // the interlock on S's bundle (row 16 (a), (c)): R reads its registers again
  rule redoS (onPath && ss.busy && !ss.redoing && ss.hazard && !ss.stale && !locked);
    ss.redo; rs.redo(ss.bundle);
    bc[6] <= bc[6] + 1;
  endrule
  rule fromRedo (ss.redoing &&& rs.redone matches tagged Valid {.r, .s});
    ss.reload(r, s);
  endrule
  // an answer to a bundle dropped or read again
  rule dropAnswer (ss.wants != tagged Valid sp.tok && rs.wants != tagged Valid sp.tok);
    let c <- sp.resp;
  endrule

  // F5 pipeline third step (f5_pipeline.md row 21): the set-up R / S holds
  // offered to E each cycle, for an eop word to take in its own cycle; not
  // when the next instruction would be the count asked for (the driver's
  // limit) or at the idle cell (the idle test, which reads what the eop word
  // may write): those keep the end rule.  Traced runs step a word: no offer
  rule offerS (st == MRun && !trace);
    Offer o = ss.offerFor(pc);              // (endPend is False in a run: startE folded it)
    if (o.why == 0 && (count + 1 == limit || ss.bundle.pc == idleCell)) o.why = 6;
    if (o.why == 1) o.why = rs.busy ? 2 : ds.ready ? 7 : 1;
    pu.offer(o);
  endrule
  // an eop word that took no offer ends its run: the end rule's work in its
  // own cycle (row 21; was the run rule, on the record, the cycle after)
  rule endNow (st == MRun &&& pu.ended matches tagged Valid .e);
    words <= words + zeroExtend(e.words);
    if (e.cancelled) bc[5] <= bc[5] + 1;
    if (!e.stkEmpty) event_(EvPending, 0, e.upc);
    else if (e.r04.k == KVal) begin          // (pv('h26, pc + 1) is a KVal too)
      endPc1 <= pc + 1; endPend <= True; endR04 <= e.r04; endWr4 <= e.wr4;
      count <= count + 1;
      pu_io_kind(zeroExtend(idx));
      st <= MFetch;
    end
    else event_(EvNpc, 0, e.upc);
  endrule
  // why an eop word had no offer (the census; Offer.why 1-7 to counts 10-16)
  rule eopWhy (pu.eopNoOffer matches tagged Valid .y &&& y != 0 &&& y != 15);
    for (Integer i = 1; i <= 7; i = i + 1)        // static indices: a dynamic one conflicts with tick
      if (y == fromInteger(i)) bc[9 + i] <= bc[9 + i] + 1;
  endrule
  // the eop word took it: the end rule's bookkeeping (the count, the
  // decode entry's kind, the words, pipeline_cancel) and the next
  // instruction's, in the same cycle; E runs on
  rule chainEnd (st == MRun &&& pu.chained matches tagged Valid .c);
    match {.r, .l} <- ss.resp;
    words <= words + zeroExtend(c.words);
    if (c.cancelled) bc[5] <= bc[5] + 1;
    count <= count + 1;
    pu_io_kind(zeroExtend(idx));
    idx <= r.idx;
    pc <= ss.bundle.pc; endPend <= False;
    redirected <= False;
  endrule

  // E starts: the held set-up into E as F fetches the entry (the PU runs the
  // flow itself, a word a cycle; traced, a step a word so that every record
  // comes back)
  function Action startE;
    action
      match {.r, .l} <- ss.resp;
      idx <= r.idx;
      pc <= pcB; endPend <= False;
      if (r.stop != 0) event_(EvSStage, zeroExtend(r.stop), 0);
      else begin
        pu.sLoad(l);
        if (trace) pu.exec(r.start, False); else pu.run(r.start);
        st <= MRun;
      end
    endaction
  endfunction

  // the instruction boundary: the count, the idle goal, else the next cell
  // (F5 CU: once the CU has served every request, its busy cycles left to
  // delay the next request; the idle test peeks)
  // (F5 pipeline: the idle test reads D's bundle, the cell as the I-cache
  // has it; D at pc + 1 already when the instruction ran on in sequence)
  // (fires only when it acts: waiting on D it would block D's own rules)
  // (F5 pipeline second step: S holds the bundle for pc already, done or
  // working: E starts at once when it is done and nothing it read was
  // written; S and R on another address, or with their cells written, are
  // dropped, R's kept when it is the bundle for pc.  Three rules, so that the
  // rule that only waits calls no method of S that would hold S's own rules
  // back that cycle)
  Bool pending = pu.peekFlag(fSlit) == tagged Valid True && (pu.peekW('h1f).v & eventBits) != 0;
  Bool idleHere = pcB == idleCell && ss.bundle.ir == pv('h23, idleWord) && !pending;
  rule fetchGo (st == MFetch && count != limit && sHere && !idleHere && ss.done && !ss.hazard);
    redirected <= False;
    startE;
  endrule
  rule fetchS (st == MFetch && count != limit && sHere && (idleHere || !ss.done || ss.hazard));
    redirected <= False;
    if (idleHere) event_(EvIdle, 0, 0); else st <= MSetup;
  endrule
  function Action redirect;
    action
      ds.start(pcB); redirected <= True;
      if (pu.cancelled) bc[4] <= bc[4] + 1;    // of the refetches, after a run with MCF 08 pipeline_cancel
    endaction
  endfunction
  rule fetch (st == MFetch && (count == limit || !sHere && (ss.busy || rs.busy && !rHere
                                                            || !rs.busy && (ds.has(pcB) || !ds.fetching(pcB)))));
    if (count == limit) event_(EvLimit, 0, 0);
    else if (ss.busy || rs.busy) begin
      if (ss.busy) begin ss.abort; rs.abortRedo; bc[8] <= bc[8] + 1; end
      if (rs.busy && !rHere) rs.abort;
      if (!rHere && !ds.has(pcB) && !ds.fetching(pcB)) redirect;
    end
    else if (ds.has(pcB)) begin
      let b = ds.first;
      if (pcB == idleCell && b.ir == pv('h23, idleWord) && !pending) event_(EvIdle, 0, 0);
      else begin
        ds.deq; rs.req(b); st <= MSetup;
        if (redirected) bc[3] <= bc[3] + 1;      // instructions D fetched again (not at pc + 1 or stale)
        redirected <= False;
      end
    end
    else if (!ds.fetching(pcB)) redirect;
  endrule

  // S's result at the boundary; one a register or cell E wrote after it was
  // read is made again (redoS; E has ended: nothing more is written)
  rule setup (st == MSetup && ss.done && !ss.hazard);
    startE;
  endrule

  rule run (st == MRun);
    let r <- pu.result;
    if (trace) showRes(r);
    words <= words + zeroExtend(pu.words);
    if (r.stop != 0) event_(EvPu, r.stop, r.upc);
    else begin
      if (r.next matches tagged Valid .n) pu.exec(n, False);
      else begin
        if (pu.cancelled) bc[5] <= bc[5] + 1;        // flows that executed pipeline_cancel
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
      2: pu_io_emit('h50, zeroExtend(pcB));
      3: pu_io_emit('h55, zeroExtend(evUpc));
      4: pu_io_emit('h51, evStop[63:0]);
      5: pu_io_emit('h52, zeroExtend(evStop[95:64]));
      default: begin pu_io_emit('h45, zeroExtend(pack(ev))); st <= MScript; end
    endcase
  endrule
endmodule

endpackage
