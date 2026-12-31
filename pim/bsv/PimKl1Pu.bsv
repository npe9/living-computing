// PimKl1Pu.bsv -- U4a (docs/pu_microcode_plan.md): the PIM/m PU's E stage
// executing ICOT's held KL1 control store, one microinstruction per
// microcycle, in lockstep with ref/pu/pu.py (ref/pu/u4_lockstep.py,
// bsv/run_pu_lockstep.sh).
//
// The WCS (32 K x 64: image 2 of PMPSI.DIR/pimm.MEkbn at 0..67ff, then
// syspsi from 6800 up, pu_store.Stores.kl1_wcs) and the tag-dispatch RAM
// (sysinit's KL1 table at 5300, 8 columns x 64 tags, pu_sysinit.tgt) are
// loaded at elaboration from build/pu/wcs.hex and build/pu/tgt.hex,
// which u4_lockstep.py writes from the held archive at build time; no
// word of them is in the repository.
//
// What is modelled is exactly pu.py's PU.evaluate / PU.commit under the
// decided RULES (their default values; no injection arm), field by field:
// every reading below cites the RULES key or table of pu.py it is.  A
// field value pu.py does not model stops the PU loudly (a Stop code,
// printed as "X upc reason"): the decoder is a whitelist, and every
// default arm is a stop, never a nop.
//
// Structure (the idiomatic one of the PIM/m core): the control store and
// TGT are RAMs; the E stage runs a word in three rules (fetch, phase 1:
// the S1 / S2 buses, phase 2: the ALU, MCF, memory, the condition and
// the sequencer, then the commit of everything at once); the memory is a
// separate unit behind a split-phase PuMemPort: the CU (PimKl1Cu.bsv, F5 CU
// milestone) in the machine, a flat Bluesim-only store (mkPuMemFlat) in the
// E-stage bench.
//
// Values carry a kind (VK): ref/pu's None / POISON / STALE / UNKNOWN
// markers, bench instrumentation (OURS, like X bits) so that the PU stops
// where ref/pu stops for the same reason; in hardware every value is KVal.
package PimKl1Pu;

import RegFile::*;
import Vector::*;
import FIFOF::*;
import PimKl1PuWords::*;      // F5: the word scopes (generated, ref/pu/u4_lockstep.py MIRROR)

typedef enum { KNone, KVal, KPoison, KStale, KUnknown } VK deriving (Bits, Eq);
typedef struct { VK k; Bit#(8) tag; Bit#(32) v; } PV deriving (Bits, Eq);

PV pvNone   = PV { k: KNone,   tag: 0, v: 0 };
PV pvPoison = PV { k: KPoison, tag: 0, v: 0 };
PV pvStale  = PV { k: KStale,  tag: 0, v: 0 };
function PV pv(Bit#(8) t, Bit#(32) v) = PV { k: KVal, tag: t, v: v };

typedef enum { CNone, CFalse, CTrue, CPoison, CStale } CV deriving (Bits, Eq);
function CV cvOf(Bool b) = b ? CTrue : CFalse;
// pu.TIMER_HIGH: main memory's cell 3a (the timer's upper half), a key of its
// own in ref/pu (3a itself is the ECR file's cell); OURS address
Bit#(32) timerHigh = 'hffff003a;
typedef enum { TNone, TS, TE } TK deriving (Bits, Eq);      // none, the S stage, a cycle
typedef struct { TK k; Bit#(32) cyc; } CCyc deriving (Bits, Eq);
typedef struct { TK k; Bit#(32) cyc; Bit#(8) b; } Tdar deriving (Bits, Eq);
typedef enum { ANone, APoison, ALatch } AK deriving (Bits, Eq);
typedef struct { AK k; PV a; PV b; PV v; } Alf deriving (Bits, Eq);   // the set_alf latch
typedef struct { PV a; PV b; PV v; } AluSeen deriving (Bits, Eq);

// register-file and read names: R, W, A, the EM immediates, IR
typedef enum { NR, NW, NA, NEM1, NEM2, NEM3, NIR, NSR } RN deriving (Bits, Eq);   // NSR: istr through DR
typedef struct { RN n; Bit#(8) i; PV v; } RdE deriving (Bits, Eq);

// work registers by SD1F / ADF code (pu.py XR 1, MDR1 4, MDR2 5, MAR1 6,
// MAR2 7); YR has no code there and is 2 here
typedef Bit#(3) WrIx;
WrIx wXR = 1; WrIx wYR = 2; WrIx wMDR1 = 4; WrIx wMDR2 = 5; WrIx wMAR1 = 6; WrIx wMAR2 = 7;

function Vector#(8, Maybe#(PV)) setW(Vector#(8, Maybe#(PV)) l, WrIx k, PV x);
  for (Integer i = 0; i < 8; i = i + 1)
    if (fromInteger(i) == k) l[i] = tagged Valid x;
  return l;
endfunction

// the flags (u4_lockstep.FLAGS: sorted by name, then exsw02 appended at 14, F5 second batch)
typedef 17 NFlags;
typedef Bit#(5) FlIx;
FlIx fCGCF = 0; FlIx fCOL = 1; FlIx fMRP = 2; FlIx fPMPF = 3; FlIx fSUSPF = 4; FlIx fCsbrk = 5;
FlIx fExsw00 = 6;    // F3 family (A), multiply / divide / modulo: pu.EXSW00_OPS
FlIx fInterrupt = 7; FlIx fInterruptAll = 8; FlIx fSlit = 9; FlIx fSw00 = 10; FlIx fSw01 = 11;
FlIx fSw02 = 12; FlIx fTrcmd = 13;
FlIx fExsw02 = 14;   // F5: rassy set_ / reset_exsw02 (u3e_packet.PACKET_MCF_FLAGS; not in the sorted order)
FlIx fExsw01 = 15;   // F4 eleventh: set_ / reset_exsw01 (synth_float.FAMF_FLAG_OPS, the fam group; start_shoen's 4697)
FlIx fGMI = 16;      // F5 third batch: 'cond GMI' (synth_scsi.FAMD3_GMI_EM1, the fam group; 60c7)

// the stop reasons met in a word, one bit each (bsv/PimKl1PuTb.bsv's
// stopW names them; ref/pu/u4_lockstep.REASONS maps pu.py's messages to
// them): a set, not a first-wins code, so that no stop test depends on
// another (bsc's transform of a chained priority code is exponential)
typedef Bit#(96) Stop;
function Stop sb(Integer n) = 1 << n;

typedef struct {
  Bit#(32) cycle; Bit#(16) upc;
  Vector#(2, Maybe#(RdE)) reads;
  Vector#(8, Maybe#(PV)) wr;
  Vector#(4, Maybe#(RdE)) regw;
  Maybe#(Tuple2#(Bit#(32), PV)) memr;
  Maybe#(Tuple2#(Bit#(32), PV)) memw;
  CV cond; CCyc cc; Tdar tdar;
  Maybe#(Bit#(6)) mcf;
  Maybe#(Tuple2#(FlIx, Bool)) flagw;
  Alf alf;
  Maybe#(Bit#(16)) push; Bool pop; Maybe#(Bit#(16)) next;
  Bool drop;                          // pu.END_PENDING_FRAMES: this end dropped the pending frames
  Stop stop;
} PuRes deriving (Bits);

// ---------------------------------------------------------------------
// The microword's fields (asm/mekbn.py FIELDS)
// ---------------------------------------------------------------------
typedef Bit#(64) MW;
function Bool fDBG(MW x)     = x[63] == 1;
function Bit#(5) fCCF(MW x)  = x[62:58];
function Bool fWRB(MW x)     = x[57] == 1;
function Bit#(5) fDST(MW x)  = x[56:52];
function Bit#(5) fSC1(MW x)  = x[51:47];
function Bit#(5) fSC2(MW x)  = x[46:42];
function Bit#(3) fSD1(MW x)  = x[41:39];
function Bit#(2) fSD2(MW x)  = x[38:37];
function Bit#(3) fADF(MW x)  = x[36:34];
function Bit#(3) fAS1(MW x)  = x[33:31];
function Bit#(2) fAS2(MW x)  = x[30:29];
function Bit#(2) fALF(MW x)  = x[28:27];
function Bit#(4) fJMP(MW x)  = x[26:23];
function Bit#(4) fCND(MW x)  = x[22:19];
function Bool fMCF(MW x)     = x[18] == 1;
function Bit#(2) fTGI(MW x)  = x[17:16];
function Bit#(6) fEM1(MW x)  = x[15:10];
function Bit#(6) fEM2(MW x)  = x[9:4];
function Bit#(4) fEM3(MW x)  = x[3:0];
function Bit#(16) fEM(MW x)  = x[15:0];
function Bit#(3) jk(MW x)    = x[25:23];           // mekbn.jk
function Bool rdBit(MW x)    = x[61] == 1;         // RD_BIT
function Bool wrBit(MW x)    = x[62] == 1;         // MEM_BIT
function Bool incBit(MW x)   = x[60] == 1;         // INC_BIT

function Bit#(32) e32(Bit#(n) b) provisos (Add#(n, a__, 32)) = zeroExtend(b);
function Bit#(16) sgn4(Bit#(4) d) = signExtend(d);     // J4_SIGNED

// pu.cndf_free: CNDF forms a condition (not in a JMPF 1 word; JMPF 9's does,
// RULES['jmpf9_cndf']; and the JMPF 1 words of pu.J1_CNDF_WORDS, U3e eighth
// step: new_vector's page loop 1ef6 / 1ef8)
// F5: the words in PimKl1PuWords.wJ1Cndf (base: 1ef6, 1ef8, 297a, 34db, F3 (A)'s
// 29b9 / 2933 / 2943 / 29bc, DIV_J1_CNDF_WORDS 252e; and the harnesses' words)
function Bool cndfFree(Rdg m, Bit#(16) u, MW x) = jk(x) != 1 || fJMP(x) == 9 || wJ1Cndf(m, u);

// pu.em_jump_busy
function Bool emJumpBusy(MW x);
  let j = fJMP(x);
  if (j == 0 || j == 8 || jk(x) == 4) return False;
  else if (j == 1) return fEM(x)[3] == 1;          // J1_JUMP
  else return True;
endfunction

function Bool in2(Bit#(n) v, Bit#(n) a, Bit#(n) b) = v == a || v == b;

// pu.em1_other_use (RULES['wsel_d_em1']; RULES['long_em1_free'], LONG_JMPF)
function Bool em1OtherUse(MW x);
  if (in2(fTGI(x), 1, 2) || fCND(x) == 7 || fMCF(x)) return True;
  else if (in2(fSC2(x), 8, 'hb)) return True;
  else begin
    let j = fJMP(x);
    if (j == 3 || j == 6 || j == 7 || j == 'hb || j == 'he || j == 'hf) return False;
    else return !(jk(x) == 0 || jk(x) == 2 || jk(x) == 4) || j == 9 || j == 'hd;
  end
endfunction

// pu.em1_other_field (RULES['wsel_d_w_em1'])
function Bool em1OtherField(MW x);
  if (in2(fTGI(x), 1, 2) || fCND(x) == 7 || fMCF(x)) return True;
  else if (in2(fSC2(x), 8, 'hb)) return True;
  else return emJumpBusy(x);
endfunction

// pu.em1_other_field_no_jump (RULES['long_em1_free_w'])
function Bool em1OtherFieldNoJump(MW x) =
  in2(fTGI(x), 1, 2) || fCND(x) == 7 || fMCF(x) || in2(fSC2(x), 8, 'hb);

// pu.em2_busy / em1_busy (rassy's em2_not_free / em1_not_free)
function Bool em2Busy(MW x);
  let c = fCND(x); let s2 = fSC2(x);
  return emJumpBusy(x) || c == 'ha || c == 'hb || c == 'hd || fTGI(x) == 3 || fALF(x) >= 2
         || (fSD2(x) != 0 && (s2 == 9 || s2 == 'ha || s2 == 'hb || s2 == 'hc))
         || (fSD1(x) != 0 && fSC1(x) == 6 && !fWRB(x));
endfunction

function Bool em1Busy(MW x);
  let c = fCND(x); let s2 = fSC2(x);
  return emJumpBusy(x) || fMCF(x) || c == 7 || c == 8 || c == 9 || c == 'hc || c == 'hd
         || in2(fTGI(x), 1, 2)
         || (fSD2(x) != 0 && (s2 == 8 || s2 == 'ha || s2 == 'hc))
         || (fSD1(x) != 0 && fSC1(x) == 5 && !fWRB(x));
endfunction

// pu.SPECIAL_REGS: the special register DSTF e names by EM1 (jr the only one read back)
typedef enum { SrNone, SrJr, SrOther } SReg deriving (Bits, Eq);
function SReg specialReg(Bit#(6) em1) = em1 == 'h10 ? SrJr
  : (em1 >= 'h18 && em1 <= 'h1f) ? SrOther : SrNone;

// pu.stamp_tag (RULES['tgif3_tag'] 'EM2')
function Bit#(8) stampTag(MW x) = zeroExtend(fTGI(x) == 3 ? fEM2(x) : fEM1(x));

function Bit#(32) ror32(Bit#(32) v, Bit#(5) n);
  Bit#(6) m = 32 - zeroExtend(n);
  return n == 0 ? v : (v >> n) | (v << m);
endfunction

// pu.sc2_imm_rassy (RULES['sc2_imm'] 'rassy', HELD-SOURCE rassy sc2f/8): SC2F 8-c
function Bit#(32) sc2Imm(MW x);
  Bit#(4) e1l = fEM1(x)[3:0]; Bit#(2) e1h = fEM1(x)[5:4];
  Bit#(4) e2l = fEM2(x)[3:0]; Bit#(2) e2h = fEM2(x)[5:4];
  Bit#(4) e3 = fEM3(x);
  Bit#(32) v = 0; Bit#(2) k = 0;
  case (fSC2(x))
    8:     begin v = e32(e1l); k = e1h; end
    9:     begin v = e32(e2l); k = e2h; end
    'ha:   begin v = e32({e2l, e1l}); k = e1h; end
    'hb:   begin v = e32({e2l, e3}); k = e2h; end
    default: begin v = e32({e1l, e2l, e3}); k = e1h; end      // c
  endcase
  return ror32(v, {k, 3'b0});
endfunction

// pu.EXT_IR (RULES['sc2f1_ir'] 'ext_ir', rassy ext_ir/2): EM2 & 15
function Bit#(32) extIr(Bit#(32) ir, Bit#(4) s);
  Bit#(32) r = 0;
  case (s[2:0])
    0: r = ir;
    1: r = s[3] == 1 ? signExtend(ir[15:0]) : zeroExtend(ir[15:0]);
    2: r = s[3] == 1 ? signExtend(ir[23:0]) : zeroExtend(ir[23:0]);
    3: r = s[3] == 1 ? signExtend(ir[31:16]) : zeroExtend(ir[31:16]);
    4: r = s[3] == 1 ? signExtend(ir[7:0]) : zeroExtend(ir[7:0]);
    5: r = s[3] == 1 ? signExtend(ir[15:8]) : zeroExtend(ir[15:8]);
    6: r = s[3] == 1 ? signExtend(ir[23:16]) : zeroExtend(ir[23:16]);
    7: r = s[3] == 1 ? signExtend(ir[31:24]) : zeroExtend(ir[31:24]);
  endcase
  return r;
endfunction

// ---------------------------------------------------------------------
// The memory unit (the CU and local memory), behind an interface
// ---------------------------------------------------------------------
interface PuMem;
  method ActionValue#(PV) read(Bit#(32) a);       // KNone: never written
  method Action write(Bit#(32) a, PV d);          // KNone removes the cell
  method Action clear;
  method Action load;                             // the bench's whole memory (build/pu/mem.bin)
endinterface

import "BDPI" function Action pu_mem_clear();
import "BDPI" function Action pu_mem_write(Bit#(32) a, Bit#(64) d);
import "BDPI" function ActionValue#(Bit#(64)) pu_mem_read(Bit#(32) a);
import "BDPI" function Action pu_mem_load();

// F5 CU milestone: the PU's and the S stage's split-phase port onto the
// memory unit.  A request is a read (answered, in order, on resp) or a write
// (no answer); write_stack (CCF 16 / 17, rassy's name) is a write the CU may
// allocate without a block load (PimKl1Cu.bsv).  Requests are served in
// the order given.
// F5 clear_D_Cache (2026-12-29): the CU's misc unit (TR-709 PDF pp. 15-17,
// Tables 1-2): set_misc_command (CCF 0e) puts the code on the data bus into
// the CU's MCR; execute_misc_write (CCF 1f) executes MCR's command with the
// address bus and the data bus.  Neither is answered; neither is a write of
// a cell, so neither is in PuRes.memw (ref/pu's pu.MISC_NOP_WORDS: no cell
// changes)
typedef enum { MRead, MWrite, MWriteStack, MSetMisc, MExecMiscW } MOp deriving (Bits, Eq);
typedef struct { MOp op; Bit#(32) a; PV d; } MemReq deriving (Bits);
interface PuMemPort;
  method Action req(MemReq r);
  method ActionValue#(PV) resp;
endinterface

// the flat store as a split-phase port: every read answered the next cycle
// (the E-stage bench, PimKl1PuTb.bsv; no cache)
module mkPuMemFlat#(PuMem m)(PuMemPort);
  FIFOF#(PV) rs <- mkFIFOF;
  method Action req(MemReq r);
    if (r.op == MRead) begin let v <- m.read(r.a); rs.enq(v); end
    else if (r.op == MWrite || r.op == MWriteStack) m.write(r.a, r.d);   // no cache: a misc command is nothing
  endmethod
  method ActionValue#(PV) resp;
    rs.deq; return rs.first;
  endmethod
endmodule

// BLUESIM ONLY (PimKl1PuMem.c): ref/pu's flat dict of 40-bit cells (OURS)
module mkPuMemBdpi(PuMem);
  method ActionValue#(PV) read(Bit#(32) a);
    let d <- pu_mem_read(a);
    Bit#(4) kk = d[43:40];
    return PV { k: unpack(truncate(kk)), tag: d[39:32], v: d[31:0] };
  endmethod
  method Action write(Bit#(32) a, PV d);
    Bit#(4) kk = zeroExtend(pack(d.k));
    pu_mem_write(a, {20'b0, kk, d.tag, d.v});
  endmethod
  method Action clear = pu_mem_clear;
  method Action load = pu_mem_load;
endmodule

// ---------------------------------------------------------------------
// The PU
// ---------------------------------------------------------------------
// what the S stage loads between two instructions (PimKl1Machine.bsv), at once
typedef struct {
  PV ir; PV dpt; PV r04;                  // IR, the instruction's second cell, the A stage's next address
  Maybe#(Bool) c8;
  Maybe#(PV) mdr1; Maybe#(PV) mdr2; Maybe#(PV) mar1; Maybe#(PV) mar2;
  Maybe#(Bool) cond;
  Maybe#(Maybe#(Bit#(8))) tdar;           // outer Invalid: left as it is
  Maybe#(Maybe#(Bool)) mrp; Maybe#(Maybe#(Bool)) col;
} SLoad deriving (Bits);

// F5 pipeline third step (ref/pu/readme/f5_pipeline.md row 21): the next
// instruction's set-up the S stage holds, offered to E each cycle so that an
// eop word (JMPF kind 4, 'end') fetches its entry in its own cycle.  cur: the
// instruction E runs; npc: the bundle's address (its two cells, npc and
// npc + 1); wA / wR / ma / mn: the registers and cells R / S read (the S
// stage's watch); why: 0 an offer, else why not (the census: 1 R / S holds
// no bundle and D none ready, 2 still working, 3 its result stale, 4 its
// bundle's cells written, 5 an S-stage stop, 6 the driver's limit or the
// idle cell, 7 R / S holds no bundle but D has one ready)
typedef struct {
  Bit#(4) why;
  SLoad l; Bit#(16) start; Bit#(32) cur; Bit#(32) npc;
  Bit#(64) wA; Bit#(32) wR; Vector#(4, Bit#(32)) ma; Bit#(3) mn;
} Offer deriving (Bits);
// a boundary taken in the eop word's cycle: what the bench's end rule read
// from the PU after a run (the words, pipeline_cancel seen)
typedef struct { Bit#(32) words; Bool cancelled; } Chained deriving (Bits);
// an eop word that did not take an offer, ending its free run (no read): the
// end rule's inputs in the eop word's own cycle (row 21), not a record the
// cycle after: R04 after the word and whether the word wrote it
// (routine_check.held_npc), the micro stack empty after it
typedef struct { Bit#(32) words; Bool cancelled; PV r04; Bool wr4; Bool stkEmpty; Bit#(16) upc; } Ended deriving (Bits);

interface Kl1Pu;
  method Action sLoad(SLoad l);
  method PV peekR(Bit#(5) n);
  method PV peekW(Bit#(5) n);
  method PV peekA(Bit#(6) n);
  method Maybe#(Bool) peekFlag(FlIx n);
  method Bool stkEmpty;
  method Bit#(64) dump(Bit#(8) i);        // the state as the bench's poke words (u4_lockstep.OP), i < 170
  method Action reset;
  method Action pokeR(Bit#(5) n, PV v);
  method Action pokeSreg(Bit#(6) n, PV v);
  method Action pokeW(Bit#(5) n, PV v);
  method Action pokeA(Bit#(6) n, PV v);
  method Action pokeWr(WrIx n, PV v);
  method Action pokeCond(CV c);
  method Action pokeCC(CCyc c);
  method Action pokeTdar(Tdar t);
  method Action pokeFlag(FlIx n, Maybe#(Bool) v);
  method Action pokeAlfNone;
  method Action pokeIr(PV v, Bool c8);
  method Action stkClear;
  method Action stkPush(Bit#(16) e);
  method Action setCycle(Bit#(32) c);
  method Action pokeAlf(Bit#(2) i, PV v);   // F5: 0 a, 1 b, 2 the result (a latch), 3 POISON
  method Action pokeMode(Rdg m);        // F5: the reading groups a harness has on (u4_lockstep MODE)
  method Action exec(Bit#(16) upc, Bool cont);     // one word (a step)
  method Action run(Bit#(16) upc);                 // words until the flow ends or stops; one record
  method Bit#(32) words;                           // the words the last exec / run committed
  method Maybe#(Bit#(32)) wrote;                   // the cell E writes this cycle (the D stage's snoop)
  method Bool cancelled;                           // the last run executed MCF 08 pipeline_cancel
  // F5 pipeline second step (ref/pu/readme/f5_pipeline.md row 16): what the
  // next instruction's R / S needs while E runs
  method Tuple2#(Bit#(64), Bit#(32)) regsWritten;  // An and R registers E writes this cycle
  method Bool rfLocked;                            // MCF rf_lock held (rf_unlock not yet)
  method Bit#(64) count(Bit#(4) i);                // the pipeline's counts (NPipeCount)
  method ActionValue#(PuRes) result;
  method Action offer(Offer o);                    // F5 third step: S's set-up for the next instruction
  method Maybe#(Chained) chained;                  // the eop word this cycle took the offer
  method Maybe#(Bit#(4)) eopNoOffer;               // a free run's eop word this cycle had no offer: why (15: no call)
  method Maybe#(Ended) ended;                      // a free run's eop word ended the run this cycle
endinterface

// F5 pipeline (ref/pu/readme/f5_pipeline.md): Run, a word a cycle in E
// while F fetches the next; Drain, the last word's read not yet answered
typedef enum { Idle, Run, Drain } PuSt deriving (Bits, Eq);

// a read in flight: the MDR it loads, and (emit) the word's record, sent
// when the answer is in
typedef struct { WrIx mdr; Bit#(32) addr; Bool emit; Bool last; Bit#(64) at; PuRes res; } Pend deriving (Bits);

// the pipeline's counts (count(i), ref/pu/f5_machine.py PIPE_NAMES)
typedef 14 NPipeCount;
Integer pcCycles = 0;     // cycles with a word in E or a read draining (Run, Drain)
Integer pcWords = 1;      // words committed
Integer pcStallRead = 2;  // E waits for the previous word's read (the CU has not answered)
Integer pcSpare = 3;      // (the other stalls are cycles - words - pcStallRead: a request the CU's queue cannot take)
Integer pcReads = 4;      // reads issued
Integer pcCondTest = 5;   // words whose jump tests COND
Integer pcCondPrev = 6;   // of those, a COND the immediately preceding word formed
Integer pcRuns = 7;       // free runs (one an instruction)
// F5 pipeline third step (row 21): free runs' eop words that took S's
// offer (the next flow's entry fetched in the eop word's cycle); and those
// that did not: no offer that cycle, the word reads memory, the next
// address is not the offer's, the word writes what R / S read (or the
// bundle's cells), the micro stack is not empty
Integer pcChain = 8;
Integer pcChainNoOffer = 9;
Integer pcChainRead = 10;
Integer pcChainNpc = 11;
Integer pcChainHz = 12;
Integer pcChainStk = 13;

// F: the microinstruction fetch.  The WCS (32 K words, M92 p. 426) is read at
// the address the sequencer forms in the cycle the word before is in E; the
// word is in the microinstruction register the next cycle (M92 p. 428: the
// jump address is formed and the microinstruction fetched in one cycle)
interface MicroFetch;
  method Action fetch(Bit#(16) a);
  method Bit#(16) upc;
  method MW word;
endinterface

module mkMicroFetch(MicroFetch);
  RegFile#(Bit#(15), MW) wcs <- mkRegFileFullLoad("build/pu/wcs.hex");
  Reg#(Bit#(16)) u <- mkReg(0);
  Reg#(MW) w <- mkReg(0);
  method Action fetch(Bit#(16) a);
    u <= a; w <= wcs.sub(truncate(a));
  endmethod
  method Bit#(16) upc = u;
  method MW word = w;
endmodule

// the phase-1 result (the S1 / S2 buses)
typedef struct {
  Stop stop;
  Vector#(2, Maybe#(RdE)) reads;
  Vector#(8, Maybe#(PV)) nw;          // the loads (new[] of evaluate)
  Maybe#(PV) s1;                      // s1_seen
  Vector#(2, Maybe#(PV)) rfar;        // '++ rfar' steps (RULES['src_c_rfar'])
} P1 deriving (Bits);

typedef struct { Stop stop; PV v; Maybe#(RdE) log; Maybe#(PV) step; } Rd deriving (Bits);

// phase 2's first half: the ALU to ADF / DSTF, MCF, the memory operation
typedef struct {
  Vector#(8, Maybe#(PV)) nw; Vector#(4, Maybe#(RdE)) regw;
  Maybe#(PV) as1s; Maybe#(AluSeen) seen; Bool r6w;
  Maybe#(Bit#(6)) mcf; Maybe#(Tuple2#(FlIx, Bool)) flagw; Alf alfN;
  Maybe#(Bool) alfOvfN; CV alfCyN; PV alu;
  Bool rd; Bool wstk; WrIx mdr; Bit#(32) addr; Maybe#(Tuple2#(Bit#(32), PV)) memw;
  Maybe#(MemReq) misc;                                  // the misc unit's command to the CU (MISC_NOP_WORDS)
} P2 deriving (Bits);

// the condition and the sequencer
typedef struct {
  CV condN; CCyc ccN; Tdar tdarN; Vector#(4, Maybe#(RdE)) regw;
  Maybe#(Bit#(16)) nxt; Bool push; Bool pop;
  Bool tst;                           // the jump tested COND (pipeline census)
} P3 deriving (Bits);

function Vector#(4, Maybe#(RdE)) addW(Vector#(4, Maybe#(RdE)) l, RdE e);
  Bool done = False;
  for (Integer i = 0; i < 4; i = i + 1)
    if (!done && !isValid(l[i])) begin l[i] = tagged Valid e; done = True; end
  return l;
endfunction

module mkKl1Pu#(PuMemPort mem)(Kl1Pu);
  MicroFetch mf <- mkMicroFetch;
  RegFile#(Bit#(9), Bit#(8)) tgt <- mkRegFileFullLoad("build/pu/tgt.hex");

  Vector#(32, Reg#(PV)) rr <- replicateM(mkReg(pvNone));   // R00-R1f (WRBF clear)
  Vector#(32, Reg#(PV)) ww <- replicateM(mkReg(pvNone));   // W00-W1f (WRBF set)
  Vector#(64, Reg#(PV)) an <- replicateM(mkReg(pvNone));   // An / Xn
  // XR YR MDR1/2 MAR1/2; port 0 is the read's answer (doLoad), port 1 the
  // E stage's: the next word sees an answered read the cycle it arrives
  Vector#(8, Array#(Reg#(PV))) wrC <- replicateM(mkCReg(2, pvNone));
  function Reg#(PV) port1(Array#(Reg#(PV)) a) = a[1];
  Vector#(8, Reg#(PV)) wr = map(port1, wrC);
  Reg#(CV) cond <- mkReg(CNone);
  Reg#(CCyc) condCyc <- mkReg(CCyc { k: TNone, cyc: 0 });
  Reg#(Tdar) tdar <- mkReg(Tdar { k: TNone, cyc: 0, b: 0 });
  // RULES['tdar_holds']: only JMPF 1 words since the word that set TDAR
  Reg#(Bool) tdarClean <- mkReg(False);
  Vector#(NFlags, Reg#(Maybe#(Bool))) flags <- replicateM(mkReg(Invalid));
  Reg#(Alf) alf <- mkReg(Alf { k: ANone, a: pvNone, b: pvNone, v: pvNone });
  // U3e twelfth step: istr (special register 34, a harness poke: u3_goals.SREG_OURS),
  // the special register the previous committed word read through DR
  // (pu.DR_WORDS), and the previous word's ALU flags (pu.ALF_PREV_WORDS)
  Reg#(PV) istr <- mkReg(pvNone);
  // U3e fourteenth step: dpt_ir (rassy sc2f/8 key 2), the instruction's second
  // cell, left by the D stage (pu.RULES['sc2_dpt_ir']; a harness poke, SREG 63, OURS)
  Reg#(PV) dptIr <- mkReg(pvNone);
  Reg#(Maybe#(Bit#(6))) prevSreg <- mkReg(Invalid);
  Reg#(Maybe#(Bit#(6))) prevSregW <- mkReg(Invalid);   // the same, WRBF set or clear (DR_WRB_WORDS)
  Reg#(Maybe#(AluSeen)) aluPrev <- mkReg(Invalid);
  // U3e twentieth step: jr (special register 10), written at 1da2 with the
  // previous word's ALU result, read by 1da3's goto jr (pu.MULTIWAY_JR_WORDS)
  Reg#(PV) jr <- mkReg(pvNone);
  // F5: which harness-filled reading groups are on (PimKl1PuWords; u4_lockstep MODE)
  Reg#(Rdg) rdg <- mkReg(0);
  // F3 family (A): the set_alf latch's add / subtract overflow (pu.ALF_OVF_WORDS)
  Reg#(Maybe#(Bool)) alfOvf <- mkReg(Invalid);
  // F5 third batch: the carry out of the set_alf latch's add / subtract
  // (synth_check.fama7_carry), CPoison when the latch is neither
  Reg#(CV) alfCy <- mkReg(CPoison);
  // the previous word's ALU result with its tag (pu.alu_prev; KNone: no ALU)
  Reg#(PV) aluRes <- mkReg(pvNone);
  Reg#(PV) ir <- mkReg(pvNone);
  Reg#(Bool) irC8 <- mkReg(False);
  Vector#(32, Reg#(Bit#(16))) stk <- replicateM(mkReg(0));
  Reg#(UInt#(6)) sp <- mkReg(0);
  Reg#(Bit#(32)) cycle <- mkReg(0);
  Reg#(Maybe#(Bit#(16))) nextPc <- mkReg(Invalid);

  Array#(Reg#(PuSt)) stC <- mkCReg(2, Idle);
  Reg#(PuSt) st = stC[1];
  Bit#(16) upc = mf.upc;
  Array#(Reg#(Maybe#(Pend))) pend <- mkCReg(2, Invalid);
  Reg#(Bool) free <- mkReg(False);      // run: the PU goes on to the next word itself
  Reg#(Bit#(32)) runWords <- mkReg(0);
  Vector#(NPipeCount, Reg#(Bit#(64))) pc <- replicateM(mkReg(0));
  Reg#(Bit#(64)) now <- mkReg(0);      // a free-running cycle count (the stall arithmetic)
  RWire#(Bit#(32)) wroteW <- mkRWire;
  Reg#(Bool) cancelSeen <- mkReg(False);
  // F5 pipeline second step: the registers the committing word writes (the
  // R / S stage's interlock), and rassy's rf_lock / rf_unlock (MCF 0a / 02
  // with sub-key 2, pu.MCF_SUB, HELD-SOURCE names; in the KL1 store 3
  // rf_lock words, 2217 31a1 699d, and 33 rf_unlock words): held, the next
  // instruction's R / S does not begin (INFERENCE, f5_pipeline.md row 16)
  RWire#(Tuple2#(Bit#(64), Bit#(32))) regsW <- mkRWire;
  Reg#(Bool) rfLock <- mkReg(False);
  Reg#(Bit#(64)) stallW <- mkReg(0);
  Reg#(Bit#(20)) stallN <- mkReg(0);
  // pu.SPECIAL_DST_WORDS (WRBF clear) / SPECIAL_DST_WRBF_WORDS: DSTF e names a special register
  function Bool specialDst(MW x) = fDST(x) == 'he && (!fWRB(x) && wSpecialDst(rdg, upc) || wSpecialDstWrbf(rdg, upc));
  // the records: outE from E (a word with no read), outL from doLoad (a
  // read's word); one is outstanding at a time (a step, or a run's end)
  FIFOF#(PuRes) outE <- mkUGFIFOF;
  FIFOF#(PuRes) outL <- mkUGFIFOF;
  // F5 pipeline third step: the bench's offer (this cycle), the eop word's
  // taking of it (to the bench, and the set-up to doChain)
  RWire#(Offer) offerW <- mkRWire;
  RWire#(Chained) chainedW <- mkRWire;
  RWire#(SLoad) loadW <- mkRWire;
  RWire#(Bit#(4)) eopMiss <- mkRWire;
  RWire#(Ended) endedW <- mkRWire;

  PuRes res0 = PuRes { cycle: cycle, upc: upc, reads: replicate(Invalid), wr: replicate(Invalid),
                       regw: replicate(Invalid), memr: Invalid, memw: Invalid, cond: cond,
                       cc: condCyc, tdar: tdar, mcf: Invalid, flagw: Invalid, alf: alf,
                       push: Invalid, pop: False, next: Invalid, drop: False, stop: 0 };
  function PuRes stopped(Stop s);
    PuRes r = res0; r.stop = s; return r;
  endfunction

  // --- register-file selects (pu.sel_name)
  function Tuple3#(Stop, RN, Bit#(8)) selName(MW x, Bit#(5) sel);
    Stop s = 0; RN f = NR; Bit#(8) n = zeroExtend(sel);
    if (fWRB(x)) begin
      if (sel == 'hd) begin                  // RULES['wsel_d_em1']: R(10 | EM1)
        if (fEM1(x) > 'hf || em1OtherUse(x)) s = s | sb(20);
        n = 'h10 | zeroExtend(fEM1(x));
      end
      else if (sel < 'h10) f = NR;           // RULES['wrbf_low_r']
      else f = NW;
    end
    else if (sel == 'hd && wSelDLowR(rdg, upc) && fEM1(x) <= 'hf && !em1OtherField(x))
      n = 'h10 | zeroExtend(fEM1(x));        // pu.SEL_D_LOW_R_WORDS (F4 14th, 32d2): R(10 | EM1)
    else if (sel == 'hd) begin               // RULES['wsel_d_w_em1']: W(EM1)
      // pu.LONG_EM1_FREE_W_WORDS (RULES['long_em1_free_w'], 2026-12-01): at
      // 3da2 a page-relative JMPF leaves EM1 to the select; 3452 too (U3e
      // thirteenth step, read_variable's unbound row)
      // U3e fourteenth step: 3c5e too, and JMPF a (pu.LONG_JMPF_W: rassy's
      // jmpf/9 arm a prints its target with long/4)
      // F3 family (C): 4c60 too (enqueue_goal_with_priority, MDR1 := W11)
      Bool longFree = wLongEm1FreeW(rdg, upc) && !em1OtherFieldNoJump(x)
                      && (fJMP(x) == 3 || fJMP(x) == 6 || fJMP(x) == 7 || fJMP(x) == 'ha
                          || fJMP(x) == 'hb || fJMP(x) == 'he || fJMP(x) == 'hf);
      if (fEM1(x) < 'h10 || fEM1(x) > 'h1f || (em1OtherField(x) && !longFree)) s = s | sb(21);
      f = NW; n = zeroExtend(fEM1(x));
    end
    else if (sel >= 8 && sel <= 'hb) begin   // RULES['opd_fields']: A[op / x / y / z]
      f = NA;
      if (ir.k != KVal) s = s | sb(22);
      Bit#(32) i = ir.v;
      n = case (sel) 8: zeroExtend(i[28:24]); 9: i[23:16]; 'ha: i[15:8]; default: i[7:0]; endcase;
    end
    return tuple3(s, f, n);
  endfunction

  // F5 timing P1 (ref/pu/readme/f5_timing.md "P1 and P3"): the registers and
  // the cell the eop word may write, from its own fields and registers only
  // (DSTF with WRBF, IR's operand fields and RFAR; MCF 10 / 20 / 30; the
  // S1 / S2 '++ rfar' step; CCF's write and its MAR), no word scope, no ALU
  // result: the interlock flags for the eop word's own cycle (thesis p. 127:
  // a flag per RF entry, set through the instruction's LKF field;
  // INFERENCE).  A superset of what commit writes: where a word scope picks
  // between two names (SEL_D_LOW_R_WORDS, SPECIAL_DST_WORDS,
  // MCF_30_SR_WORDS, ECR_WRITE_WORDS, TIMER_HIGH_WORDS) the register or
  // cell counts as written (OURS), so an offer refused today stays refused
  function Tuple3#(Bit#(64), Bit#(32), Bit#(2)) fieldWrites(MW x);
    Bit#(64) am = 0; Bit#(32) rm = 0; Bit#(2) mw = 0;   // mw[0]: MAR1's cell, mw[1]: MAR2's
    let d = fDST(x); Bit#(5) e1 = truncate(fEM1(x));
    if (d != 0) begin
      if (d == 'hc && !fWRB(x)) begin am[rr[6].v[5:0]] = 1; rm[6] = 1; end   // A[rfar], RFAR + 1
      else if (fWRB(x)) begin
        if (d == 'hd) rm[{1'b1, e1[3:0]}] = 1;                          // R(10 | EM1)
        else if (d < 'h10) rm[d] = 1;                                     // R(d); W(d) is no RF entry
      end
      else if (d == 'hd) begin if (fEM1(x) <= 'hf) rm[{1'b1, e1[3:0]}] = 1; end   // R(10 | EM1) or W(EM1)
      else if (d >= 8 && d <= 'hb) begin                                  // A[op / x / y / z]
        Bit#(32) i = ir.v;
        Bit#(8) n = case (d) 8: zeroExtend(i[28:24]); 9: i[23:16]; 'ha: i[15:8]; default: i[7:0]; endcase;
        am[n[5:0]] = 1;
      end
      else rm[d] = 1;                                                     // R(d), DSTF e's special register too
    end
    if (fMCF(x) && fEM1(x) == 'h10) rm[3] = 1;                           // -- lc
    if (fMCF(x) && fEM1(x) == 'h20) rm[2] = 1;                           // ++ gr
    if (fMCF(x) && fEM1(x) == 'h30) rm[1] = 1;                           // ++ sr
    if (!fWRB(x) && (fSC1(x) == 'hc || fSC2(x) == 'hc)) rm[6] = 1;        // '++ rfar'
    if (rdBit(x) || wrBit(x) || incBit(x)) begin
      let ccf = fCCF(x);
      if (ccf >= 'h10 && ccf <= 'h17) mw = ccf[0] == 1 ? 2 : 1;
      else if (ccf == 'h1b) mw = 2;                                       // MDR2 at MAR2 (ECR)
    end
    return tuple3(am, rm, mw);
  endfunction

  function PV regRead(RN f, Bit#(8) n);
    PV v = pvNone;
    if (f == NR) v = rr[n[4:0]];
    else if (f == NW) v = ww[n[4:0]];
    else if (n < 64) v = an[n[5:0]];
    return v;
  endfunction

  // pu.read_sel
  function Rd readSel(MW x, Bit#(5) sel, Bool bus1);
    Rd r = Rd { stop: 0, v: pv(0, 0), log: Invalid, step: Invalid };
    // S1_IMM / S2_IMM; S2 select d with WRBF set at 4c5f (pu.S2_IMM_WRBF_WORDS, F3 (C))
    Bool imm = bus1 ? (sel >= 5 && sel <= 7) : (sel == 'hd && (!fWRB(x) || wS2ImmWrbf(rdg, upc)));
    if (sel == 0 && bus1 && (!fWRB(x) && (upc == 'h3c45 || upc == 'h3e40)        // DR_WORDS: DR (pu.read_dr)
                             || wDrSelWrbf(rdg, upc))) begin                      // pu.DR_SEL_WRBF_WORDS: DR whatever WRBF (4828 has it set)
      // 3e40: the previous word's WRBF may be set (pu.DR_WRB_WORDS, the merger replacement)
      if ((upc == 'h3e40 ? prevSregW : prevSreg) != tagged Valid 34 || istr.k != KVal) r.stop = r.stop | sb(5);
      r.v = istr;
      r.log = tagged Valid RdE { n: NSR, i: 34, v: istr };
    end
    else if (sel == 0 && !fWRB(x) && bus1 && wDrPrevAlu(rdg, upc)) begin       // pu.DR_PREV_ALU_WORDS: the previous word's ALU result
      if (aluRes.k != KNone) r.v = aluRes; else r.stop = r.stop | sb(5);
    end
    else if (sel == 0 && !fWRB(x)) r.v = pv(0, 0);
    else if (imm) begin                        // RULES['s1_imm_wrbf']: bus 1 with WRBF too
      RN nm = bus1 ? (sel == 5 ? NEM1 : sel == 6 ? NEM2 : NEM3) : NEM3;
      Bit#(32) v = bus1 ? (sel == 5 ? e32(fEM1(x)) : sel == 6 ? e32(fEM2(x)) : e32(fEM3(x)))
                        : e32(fEM3(x));
      r.v = pv(0, v);
      r.log = tagged Valid RdE { n: nm, i: 0, v: r.v };
    end
    else if (sel == 'hc && !fWRB(x)) begin     // RULES['src_c_rfar']: A[rfar], RFAR stepped
      PV rf = rr[6];
      if (rf.k == KNone || rf.k == KStale) r.stop = r.stop | sb(23);
      else if (rf.k != KVal) r.stop = r.stop | sb(24);
      else if (rf.v >= 64 || an[rf.v[5:0]].k == KNone) r.stop = r.stop | sb(25);
      else begin
        r.v = an[rf.v[5:0]];
        r.log = tagged Valid RdE { n: NA, i: rf.v[7:0], v: r.v };
        r.step = tagged Valid pv(rf.tag, rf.v + 1);
      end
    end
    else begin
      match {.s, .f, .n} = selName(x, sel);
      if (s != 0) r.stop = s;
      else begin
        PV v = regRead(f, n);
        if (v.k == KNone) r.stop = r.stop | sb(26);      // read of a register never set
        r.v = v;
        r.log = tagged Valid RdE { n: f, i: n, v: v };
      end
    end
    return r;
  endfunction

  function Vector#(2, Maybe#(RdE)) addRd(Vector#(2, Maybe#(RdE)) l, Maybe#(RdE) e);
    if (isValid(e)) begin
      if (!isValid(l[0])) l[0] = e; else l[1] = e;
    end
    return l;
  endfunction
  function Vector#(2, Maybe#(PV)) addStep(Vector#(2, Maybe#(PV)) l, Maybe#(PV) e);
    if (isValid(e)) begin
      if (!isValid(l[0])) l[0] = e; else l[1] = e;
    end
    return l;
  endfunction

  // --- phase 1: the S1 bus (SC1F -> SD1F), the S2 bus (SC2F -> SD2F)
  function P1 phase1(MW x);
    P1 o = P1 { stop: 0, reads: replicate(Invalid), nw: replicate(Invalid), s1: Invalid,
                rfar: replicate(Invalid) };
    let sc1 = fSC1(x); let sd1 = fSD1(x); let cnd = fCND(x);
    if (sd1 != 0) begin
      let r = readSel(x, sc1, True);
      o.stop = r.stop; o.reads = addRd(o.reads, r.log); o.rfar = addStep(o.rfar, r.step);
      o.s1 = tagged Valid r.v;
      PV v = r.v;
      if (fTGI(x)[0] == 1 && v.k != KStale
          && !(fTGI(x) == 3 && wTgif3S1Plain(rdg, upc))) begin     // pu.TGIF3_S1_PLAIN_WORDS (3346 base; F4's 3363)
        if (v.k != KVal) o.stop = o.stop | sb(27);
        v = PV { k: v.k, tag: stampTag(x), v: v.v };
      end
      if (sd1 == 2) begin o.nw = setW(o.nw, wMDR1, v); o.nw = setW(o.nw, wMAR1, v); end  // RULES['sd1_pairs']
      else if (sd1 == 3) begin o.nw = setW(o.nw, wMDR2, v); o.nw = setW(o.nw, wMAR2, v); end
      else o.nw = setW(o.nw, sd1, v);
    end
    else if (((cnd == 8 || cnd == 'ha || cnd == 'hc) && cndfFree(rdg, upc, x))          // RULES['cnd8_s1']
             || (cnd == 'he && cndfFree(rdg, upc, x))                                   // RULES['cndf_ef_upper']
             || (cnd == 7 && fEM1(x) == 'h28 && cndfFree(rdg, upc, x) && sc1 != 0)) begin  // RULES['em1_28_s1_read']
      let r = readSel(x, sc1, True);
      o.stop = r.stop; o.reads = addRd(o.reads, r.log); o.rfar = addStep(o.rfar, r.step);
      o.s1 = tagged Valid r.v;
    end
    let sc2 = fSC2(x); let sd2 = fSD2(x);
    if (sd2 != 0) begin
      PV v = pv(0, 0); Stop s = 0;
      if (sc2 == 0 && wIrS2(rdg, upc) && (!fWRB(x) || wIrS2Wrbf(rdg, upc))) begin   // pu.IR_S2_WORDS (+ IR_S2_WRBF_WORDS):
        if (ir.k != KVal) s = s | sb(28);                                       // rassy 'ir', the whole instruction word
        v = ir;
        o.reads = addRd(o.reads, tagged Valid RdE { n: NIR, i: 0, v: v });
      end
      else if (sc2 >= 8 && sc2 <= 'hc) v = pv(0, sc2Imm(x));                  // RULES['sc2_imm']
      else if (sc2 == 1) begin                                                // RULES['sc2f1_ir']
        if (ir.k != KVal) s = s | sb(28);
        v = pv(0, extIr(ir.v, fEM2(x)[3:0]));
        o.reads = addRd(o.reads, tagged Valid RdE { n: NIR, i: 0, v: v });
      end
      else if (sc2 == 2 && !fWRB(x)) begin                                    // RULES['sc2_dpt_ir']
        if (dptIr.k == KNone) s = s | sb(6);
        v = dptIr;
        o.reads = addRd(o.reads, tagged Valid RdE { n: NSR, i: 63, v: v });
      end
      else if (sc2 == 'he && fWRB(x)) begin                                   // RULES['sc2_e_em2']
        Bit#(5) n = {1'b1, fEM2(x)[3:0]};
        if (em2Busy(x) || fEM2(x) > 'hf) s = s | sb(29);
        else if (rr[n].k == KNone) s = s | sb(26);
        v = rr[n];
        o.reads = addRd(o.reads, tagged Valid RdE { n: NR, i: zeroExtend(n), v: v });
      end
      else if (sc2 == 'he && !fWRB(x)) begin                                  // RULES['sc2_e_w_em2']
        Bit#(5) n = fEM2(x)[4:0];
        if (em2Busy(x) || fEM2(x) < 'h10 || fEM2(x) > 'h1f) s = s | sb(29);
        else if (ww[n].k == KNone) s = s | sb(26);
        v = ww[n];
        o.reads = addRd(o.reads, tagged Valid RdE { n: NW, i: zeroExtend(n), v: v });
      end
      else if (sc2 >= 4 && sc2 <= 7 && !fWRB(x)) begin                     // RULES['sc2_opd_4_7']
        Bit#(32) i = ir.v;
        Bit#(8) n = case (sc2) 4: zeroExtend(i[28:24]); 5: i[23:16]; 6: i[15:8]; default: i[7:0]; endcase;
        PV a = pvNone;
        if (n < 64) a = an[n[5:0]];
        if (ir.k != KVal) s = s | sb(22);
        else if (a.k == KNone) s = s | sb(26);
        v = a;
        o.reads = addRd(o.reads, tagged Valid RdE { n: NA, i: n, v: v });
      end
      else begin
        let r = readSel(x, sc2, False);
        s = r.stop; v = r.v; o.reads = addRd(o.reads, r.log); o.rfar = addStep(o.rfar, r.step);
      end
      WrIx d = sd2 == 1 ? wYR : sd2 == 2 ? wMDR1 : wMDR2;
      if (isValid(o.nw[d])) s = s | sb(30);
      o.nw = setW(o.nw, d, v);
      o.stop = o.stop | s;
    end
    return o;
  endfunction

  // --- the ALU (pu.alu_pair, alu_const, _alu_values; RULES['alu_sources'] 'rassy')
  function Tuple4#(Stop, PV, Maybe#(PV), Maybe#(AluSeen)) alu(MW x);
    let as1 = fAS1(x); let as2 = fAS2(x);
    Stop s = 0;
    // alu_const (RULES['alu_const'] 'EM2'): EM2, or EM1 when EM2 is in use
    PV k = pv(0, e32(fEM2(x)));
    Bool kErr = False;
    if (em2Busy(x) && !wConstEm2Shared(rdg, upc)) begin                 // pu.ALU_CONST_EM2_SHARED_WORDS: EM2 still
      if (em1Busy(x) && !(wMcfEm1Const(rdg, upc) && fMCF(x) && fEM1(x) == 1)   // pu.MCF_EM1_CONST_WORDS
          && !wConstEm1Shared(rdg, upc)) kErr = True;                        // pu.ALU_CONST_EM1_SHARED_WORDS
      k = pv(0, e32(fEM1(x)));
    end
    PV a = pv(0, 0); PV b = pv(0, 0); Bool tagA = True;
    function PV regOf(Bit#(3) c) = wr[c];
    if (as1 == 2) begin
      WrIx c = case (as2) 0: wMDR1; 1: wMDR2; 2: wMAR1; default: wMAR2; endcase;
      a = wr[c]; b = k; tagA = True; if (kErr) s = s | sb(31);
    end
    else if (as1 == 3) begin
      if (as2 == 0) begin a = pv(0, 0); b = k; tagA = False; if (kErr) s = s | sb(31); end
      else if (as2 == 1) begin a = wr[wXR]; b = k; tagA = True; if (kErr) s = s | sb(31); end
      else begin a = wr[as2 == 2 ? wMAR1 : wMAR2]; b = wr[wXR]; tagA = True; end  // RULES['as1f3_mar_xr']
    end
    else begin
      a = as1 == 0 ? pv(0, 0) : wr[as1];
      b = case (as2) 0: pv(0, 0); 1: wr[wYR]; 2: wr[wMDR1]; default: wr[wMDR2]; endcase;
      tagA = as1 != 0;
    end
    PV res = pv(0, 0);
    Maybe#(PV) as1s = Invalid;
    Maybe#(AluSeen) seen = Invalid;
    if (a.k == KPoison || b.k == KPoison) s = s | sb(32);   // ALU input from a read of memory never written
    else if (a.k == KNone || b.k == KNone) s = s | sb(33);       // ALU input never set
    else if (a.k == KStale || b.k == KStale) begin
      as1s = tagged Valid a; seen = tagged Valid AluSeen { a: a, b: b, v: pvStale }; res = pvStale;
    end
    else begin
      as1s = tagged Valid a;
      let alf = fALF(x); let em2 = fEM2(x);
      Bool mrbOff = alf >= 2 && em2 == 32;               // RULES['em2_mrb']
      Bool mrbOn = alf >= 2 && em2 == 48;
      Bit#(32) av = a.v; Bit#(32) bv = b.v;
      if (alf == 2) begin
        // RULES['alf2'] 'byte_operation' (pu._alf2; rassy alf/7 arm 2 ->
        // byte_operation/3): EM2 1-7, 9-f the field of AS1 by ext_ir's
        // numbering (extIr); EM2 0, 8, 10 and above, or an AS2 input, stop
        Bool one = as2 == 0 && (as1 == 1 || as1 >= 4);
        if (one && em2 == 0 && wTagToValue(rdg, upc)) begin      // pu.TAG_TO_VALUE_WORDS (U3e sixth step, merger, seventeenth)
          seen = tagged Valid AluSeen { a: a, b: b, v: pv(0, zeroExtend(a.tag[5:0])) };
          res = pv(wTtvStamp(rdg, upc) && fTGI(x)[1] == 1 ? stampTag(x) : a.tag,   // pu.TTV_STAMP_WORDS
                   zeroExtend(a.tag[5:0]));
        end
        else if (as2 == 0 && (as1 == 1 || as1 == 4) && em2 == 16 && wValueToTag(rdg, upc)) begin   // pu.VALUE_TO_TAG_WORDS: XR's (or MDR1's: 1ead) low byte into the tag
          seen = tagged Valid AluSeen { a: a, b: b, v: pv(0, av) };
          res = pv(av[7:0], av);
        end
        else if (one && em2 == 8 && wPrior(rdg, upc)) begin       // pu.PRIOR_WORDS: the Am29332's PRIORITIZE
          Bit#(32) n = 0;
          for (Integer i = 0; i < 32; i = i + 1) if (av[i] == 1) n = fromInteger(31 - i);
          seen = tagged Valid AluSeen { a: a, b: b, v: pv(0, n) };
          res = pv(tagA ? a.tag : b.tag, n);
        end
        else if (!one || em2 == 0 || em2 == 8 || em2 > 15) s = s | sb(36);
        else begin
          Bit#(32) v = extIr(av, em2[3:0]);
          seen = tagged Valid AluSeen { a: a, b: b, v: pv(0, v) };
          Bit#(8) t = tagA ? a.tag : b.tag;
          if (fTGI(x)[1] == 1) t = stampTag(x);
          res = pv(t, v);
        end
      end
      else if (mrbOff || mrbOn) begin
        seen = tagged Valid AluSeen { a: a, b: b, v: pv(0, av) };
        if (fTGI(x)[1] == 1) s = s | sb(34);
        res = pv(mrbOff ? (a.tag & ~1) : (a.tag | 1), av);
      end
      else if (alf == 3 && wMrbOp(rdg, upc) && em2[5:4] >= 2 && em2[3:0] == 4) begin
        // pu.ALU_EM2_MRB_OP_WORDS (F4 fifteenth: 6051, scsi_command): ALF 3 EM2 24 / 34 =
        // rassy [mrb_off, -] / [mrb_on, -]; only '-' (the one word's op) is mirrored
        Bit#(32) v = av - bv;
        seen = tagged Valid AluSeen { a: a, b: b, v: pv(0, v) };
        if (fTGI(x)[1] == 1) s = s | sb(34);
        Bit#(8) t = tagA ? a.tag : b.tag;
        res = pv(em2[5:4] == 2 ? (t & ~1) : (t | 1), v);
      end
      else begin
        Bit#(32) v = 0;
        Bit#(6) bb = bv[5:0];
        if (alf == 0) v = av + bv;
        else if (alf == 1) v = av - bv;
        else case (em2)                                   // mekbn.RASSY_ALU
          10: v = bv;                                     // pass_as2
          8:  v = av & bv;
          9:  v = av | bv;
          'h19: v = av | bv;                              // RULES['alu_em2_1x']: rassy prints 19 as 9 (or)
          11: v = av ^ bv;
          3:  v = av + bv + 1;                            // add_with_one, RULES['alu_with_one']
          7:  if (wSub1(rdg, upc)) v = av - bv - 1;       // sub_with_one at pu.SUB_WITH_ONE_WORDS
              else s = s | sb(35);
          5:  v = bv - av;                                // reverse_sub, RULES['alu_gset']
          14: v = (bb >= 1 && bb <= 32) ? av >> (32 - bb) : 0;   // shift_right_32m
          13: v = ror32(av, 0 - bv[4:0]);                // (32 - b) & 31: RULES['alu_rotate']: rotate left
          12: if (wShift(rdg, upc))                       // pu.GSET_SHIFT_WORDS (PimKl1PuWords: the U3e
                                                          // steps' words, F3, F4, decision 8)
                v = (bb < 32 || wShiftLow5(rdg, upc)) ? av << bv[4:0] : 0;   // shift_left; SHIFT_LOW5_WORDS: b & 31
              else s = s | sb(35);
          15: if (upc == 'h0b6d) begin                    // shift_right_arithmetic at SRA_WORDS
                Int#(32) sa = unpack(av);
                v = (bb >= 1 && bb <= 32) ? pack(sa >> (6'd32 - bb)) : 0;
              end
              else s = s | sb(35);
          default: s = s | sb(35);                                // ALU operation not modelled
        endcase
        seen = tagged Valid AluSeen { a: a, b: b, v: pv(0, v) };
        Bit#(8) t = tagA ? a.tag : b.tag;
        if (fTGI(x)[1] == 1) t = stampTag(x);
        res = pv(t, v);
      end
    end
    return tuple4(s, res, as1s, seen);
  endfunction

  function Bool tagRef(Bit#(8) t) = (t[5:0] & ~1) == 6;

  // --- the condition multiplexer (pu.COND_RULES, the CNDF 7 chain of evaluate)
  // returns (stop, cond, formed this word, tdar)
  function Tuple4#(Stop, CV, Bool, Tdar) condition(MW x, Maybe#(PV) s1, Maybe#(PV) as1s,
                                                   Maybe#(AluSeen) seen);
    let cnd = fCND(x); let em1 = fEM1(x); Bool free = cndfFree(rdg, upc, x);
    Stop s = 0; CV c = cond; Bool formed = False; Tdar t = tdar;
    Tdar tNew = Tdar { k: TE, cyc: cycle, b: 0 };
    PV s1v = fromMaybe(pvNone, s1);
    Bool aluStale = isValid(as1s) && validValue(as1s).k == KStale
                    || isValid(seen) && validValue(seen).v.k == KStale;
    if (cnd == 7 && em1 >= 'h30 && free) begin              // CASE_TAG_SETUP
      if (jk(x) == 5 || fJMP(x) == 9 || fJMP(x) == 'hd) s = s | sb(40);
      PV src = em1[0] == 0 ? wr[wMDR1] : wr[wMDR2];
      if (src.k != KVal) s = s | sb(41);
      Bit#(3) col = 7 - truncate((em1 - 'h30) >> 1);
      tNew.b = tgt.sub({col, src.tag[5:0]});
      t = tNew;
    end
    else if (cnd == 7 && free && em1 <= 8) begin             // ALF_CONDS on the set_alf latch
      formed = True;
      Alf la = alf;
      if (upc == 'h3cff && isValid(aluPrev)) begin            // ALF_PREV_WORDS: the previous word's flags
        let ap = validValue(aluPrev);
        la = Alf { k: ALatch, a: ap.a, b: ap.b, v: ap.v };
      end
      if (la.k == ANone) s = s | sb(42);
      else if (la.k == APoison) c = CPoison;
      else if (la.a.k == KStale || la.b.k == KStale || la.v.k == KStale) c = CStale;
      else if (em1 == 0) c = cvOf(la.v.v == 0);              // alf_zero
      else if (em1 == 7) c = cvOf(la.a.v > la.b.v);         // alf_high (unsigned)
      else if (em1 == 1) c = cvOf(la.v.v[31] == 1);         // alf_sign (U3e fourteenth step)
      else if (em1 == 4) c = cvOf(la.a.tag[5:0] == la.b.tag[5:0]);  // alf_same_tag (nineteenth step)
      else if (em1 == 3 && wAlfOvf(rdg, upc) && la == alf) begin  // pu.ALF_OVF_WORDS: alf_overflow
        if (!isValid(alfOvf)) s = s | sb(42);
        c = cvOf(fromMaybe(False, alfOvf));
      end
      else if (em1 == 8 && wAlfLessZero(rdg, upc) && la == alf) begin  // pu.ALF_LESS_ZERO_WORDS (F4 13th)
        if (!isValid(alfOvf)) s = s | sb(42);                  // alf_less_zero: sign XOR overflow
        c = cvOf((la.v.v[31] == 1) != fromMaybe(False, alfOvf));
      end
      else if (em1 == 5 && wAlfEqual(rdg, upc))                // pu.ALF_EQUAL_WORDS (F4 16th): alf_equal,
        c = cvOf(la.a.v == la.b.v);                          // the two latched values equal
      else if (em1 == 2 && rdg[3] == 1 && la == alf && (upc == 'h51b9 || upc == 'h51bc))
        c = alfCy;                                           // alf_carry at synth_check.FAMA7_ALF_CARRY_WORDS (a subtract's)
      else c = CPoison;                                      // not ALF_LATCHED
    end
    else if ((cnd == 7 && free && em1 == 'h0d) || (cnd == 6 && free)) begin   // lc_zero / lc_one
      formed = True;                                          // (RULES['lc_ops'] 'old')
      PV lc = rr[3];
      if (lc.k == KNone || lc.k == KStale) s = s | sb(43);
      else if (lc.k != KVal) s = s | sb(43);
      c = cvOf(lc.v == (cnd == 6 ? 1 : 0));
    end
    else if (cnd == 7 && (jk(x) == 0 && em1 == 'h2d || wDerefSetup(rdg, upc) && em1 == 'h2f)) begin    // DEREF_SETUP, codes 'other' and 'refo' (DEREF_RUN); F4 fifteenth: DEREF_SETUP_WORDS (3439, EM1 2f, every row)
      Bit#(8) code = 4;                                       // 'other': 1 << DEREF_SHIFT
      if (!isValid(as1s)) s = s | sb(44);
      else begin
        PV a = validValue(as1s);
        if (a.k == KStale) s = s | sb(45);
        Bit#(6) tg = a.tag[5:0]; Bit#(6) imm = fEM2(x);
        if (tg == 6) code = 8;                                // 'refo': 2 << DEREF_SHIFT (U3e thirteenth step)
        else if (tg == 7) code = 12;                          // 'refx': 3 << DEREF_SHIFT (U3e eighteenth step)
        else if ((tg & ~1) == (imm & ~1)) begin                // imm row: read, not run, but at
          if (wDerefImm(rdg, upc) || wDerefSetup(rdg, upc)) code = 0;   // DEREF_IMM_WORDS / DEREF_SETUP_WORDS
          else s = s | sb(46);                                 // (F4 fifteenth: code 0)
        end
      end
      tNew.b = code;
      t = tNew;
    end
    else if (cnd == 7 && free && em1 == 'h28 && isValid(s1) && s1v.k != KPoison) begin  // RULES['em1_28_s1_mrb']
      formed = True;
      c = s1v.k == KStale ? CStale : cvOf(s1v.tag[0] == 1);
    end
    else if (cnd == 7 && jk(x) == 0 && em1 == 'h28) begin     // COND_UNKNOWN
      formed = True; c = CPoison;
    end
    else if (cnd == 7 && free && (em1 == 'h19 || em1 == 'h21 || em1 == 'h1e || em1 == 'h1f
             || em1 == 'h10 || em1 == 'h11 || em1 == 'h12 || em1 == 'h1a || em1 == 'h13
             || em1 == 'h14 || em1 == 'h20 || em1 == 'h23 || em1 == 'h22 || em1 == 'h15
             || em1 == 'h1c && rdg[3] == 1                     // GMI (synth_scsi.apply_famd3; bit 3: apply_families ran whole)
             || em1 == 'h17 && (rdg[2] == 1 || rdg[3] == 1) || em1 == 'h16 && rdg[3] == 1)) begin   // 16 / 17 under MODE bit 3: synth_float.FAMF_FLAG_CONDS                     // FLAG_CONDS (17: exsw02, the packet probes)
      FlIx f = case (em1)
        'h1c: fGMI; 'h15: fExsw00; 'h17: fExsw02; 'h16: fExsw01;
        'h19: fSlit; 'h21: fInterruptAll; 'h1e: fMRP; 'h1f: fCOL; 'h10: fSw00; 'h11: fSw01;
        'h12: fSw02; 'h1a: fPMPF; 'h13: fCGCF; 'h14: fSUSPF; 'h20: fInterrupt; 'h23: fCsbrk;
        default: fTrcmd; endcase;
      formed = True;
      if (!isValid(flags[f])) s = s | sb(47);
      c = cvOf(fromMaybe(False, flags[f]));
    end
    else if (cnd == 7 && jk(x) == 0 && em1 != 9 && em1 != 'ha && em1 != 'h29) s = s | sb(48);
    else if (cnd != 0 && free) begin                          // COND_RULES
      formed = True;
      AluSeen al = fromMaybe(?, seen);
      PV a = fromMaybe(pvNone, as1s);
      if (cnd == 4) s = s | sb(49);                                   // no rule
      else if (aluStale) c = CStale;                          // before the rule, as evaluate
      else if (cnd == 1 && wCnd1NoAdd(rdg, upc) && fALF(x) > 1) c = cvOf(False);   // pu.CND1_NOADD_WORDS: no add / subtract, no carry
      else if (cnd == 1 && wCnd1(rdg, upc)) begin                    // RULES['cnd1_scoped'] 'carry', pu.CND1_WORDS
        if (!isValid(seen) || fALF(x) > 1) s = s | sb(50);
        Bit#(33) sum = zeroExtend(al.a.v) + zeroExtend(al.b.v);
        c = fALF(x) == 0 ? cvOf(sum[32] == 1) : cvOf(al.a.v >= al.b.v);   // add: the carry out; subtract: a >= b
      end
      else if (cnd == 1) s = s | sb(50);                              // RULES['cnd1_carry'] None: undecided
      else case (cnd)
        9, 'hb, 'hd: begin                                    // tag of the AS1 input == EM1 / EM2
          if (!isValid(as1s)) s = s | sb(51);
          Bit#(8) e = zeroExtend(cnd == 'hb ? fEM2(x) : fEM1(x));
          c = cvOf(cnd == 'hd ? ((a.tag & 62) == (e & 62)) : a.tag == e);
        end
        5: begin                                              // the ALU result is zero
          if (!isValid(seen)) s = s | sb(52);
          c = cvOf(al.v.v == 0);
        end
        2: c = isValid(seen) ? cvOf(al.v.v == 0) : CTrue;      // RULES['cnd2_zero'], 'cnd_noalu_poison'
        3: c = isValid(seen) ? cvOf(al.v.v[31] == 1) : CFalse; // RULES['cnd3_sign']
        7: begin                                              // _cnd7
          if (!isValid(seen)) s = s | sb(53);
          else if (em1 == 'ha) begin
            if (fALF(x) != 1) s = s | sb(54);
            c = cvOf(signedLT(al.a.v, al.b.v));
          end
          else if (em1 == 'h29) begin                         // RULES['em1_29_mrb'] 'on'
            if (al.a.k != KVal) s = s | sb(55);
            c = cvOf(al.a.tag[0] == 1);
          end
          else if (em1 == 9) begin
            if (fALF(x) > 1) s = s | sb(56);
            Bit#(34) sa = signExtend(al.a.v); Bit#(34) sb = signExtend(al.b.v);
            Bit#(34) r = fALF(x) == 0 ? sa + sb : sa - sb;
            c = cvOf(r != signExtend(r[31:0]));
          end
          else s = s | sb(57);
        end
        8, 'ha, 'hc, 'he: begin                               // on the S1-bus value
          if (!isValid(s1) || s1v.k == KPoison || s1v.k == KNone) s = s | sb(58);
          else if (s1v.k == KStale) c = CStale;
          else if (cnd == 'he) begin                          // RULES['cndf_ef_upper'] 'em1'
            Bit#(3) sh = 2 + zeroExtend(em1[1:0]);
            c = cvOf((s1v.tag[5:0] >> sh) == (em1 >> sh));
          end
          else begin
            Bit#(6) e = cnd == 'ha ? fEM2(x) : fEM1(x);
            Bit#(6) m = cnd == 'hc ? 62 : 63;
            c = cvOf((s1v.tag[5:0] & m) == (e & m));
          end
        end
        'hf: begin                                            // on the AS1 input
          if (!isValid(as1s) || a.k != KVal) s = s | sb(59);
          Bit#(3) sh = 2 + zeroExtend(em1[1:0]);
          c = cvOf((a.tag[5:0] >> sh) == (em1 >> sh));
        end
        default: s = s | sb(49);
      endcase
    end
    return tuple4(s, c, formed, t);
  endfunction

  // phase 2 (was rule doPh2): the ALU to ADF / DSTF, MCF, the memory operation
  function Tuple2#(Stop, P2) phase2(MW x, P1 o);
    Stop s = 0;
    Vector#(8, Maybe#(PV)) nw = o.nw;
    Vector#(4, Maybe#(RdE)) regw = replicate(Invalid);
    // phase 2: the ALU, to ADF and DSTF
    let dst = fADF(x); let d = fDST(x);
    Maybe#(PV) as1s = Invalid; Maybe#(AluSeen) seen = Invalid;
    Bool r6w = False; PV aluV = pvNone;
    if (dst != 0 || d != 0 || fALF(x) != 0 || fAS1(x) != 0 || fAS2(x) != 0) begin
      match {.as, .res, .a1, .sn} = alu(x);
      s = as; as1s = a1; seen = sn; aluV = res;
      if (dst == 2) nw = setW(nw, wYR, res);                   // RULES['adf2'] 'yr'
      else if (dst == 3 && wAdf3(rdg, upc)) begin               // pu.ADF3_WORDS: rassy's (mdr1, mar1)
        nw = setW(nw, wMDR1, res); nw = setW(nw, wMAR1, res);
      end
      else if (dst != 0) begin
        if (dst == 3) s = s | sb(60);                           // ADF 3
        if (isValid(nw[dst])) s = s | sb(61);
        nw = setW(nw, dst, res);
      end
      if (specialDst(x)) begin                                  // SPECIAL_DST_WORDS, SPECIAL_DST_WRBF_WORDS: not the RF
        if (specialReg(fEM1(x)) == SrNone) s = s | sb(68);       // pu.SPECIAL_REGS: not named
      end
      else if (d != 0) begin
        if (d == 'hc && !fWRB(x)) begin                           // RULES['dstf_c_rfar']
          PV rf = rr[6];
          if ((rf.k == KNone || rf.k == KStale)) s = s | sb(62);
          Bit#(32) ai = wRfarLow(rdg, upc) ? (rf.v & 255) : rf.v;   // pu.RFAR_LOW_WORDS: RFAR's low byte
          if (rf.k == KVal && ai >= 64) s = s | sb(63);        // bench: An index over 63
          regw = addW(regw, RdE { n: NA, i: ai[7:0], v: res });
          regw = addW(regw, RdE { n: NR, i: 6, v: pv(rf.tag, rf.v + 1) });
          r6w = True;
        end
        else begin
          match {.ss, .f, .n} = selName(x, d);
          s = s | ss;
          if (f == NA && n >= 64) s = s | sb(63);
          regw = addW(regw, RdE { n: f, i: n, v: res });
          if (f == NR && n == 6) r6w = True;
        end
      end
    end
    // MCF
    Maybe#(Bit#(6)) mcf = Invalid;
    Maybe#(Tuple2#(FlIx, Bool)) flagw = Invalid;
    Alf alfN = alf;
    Maybe#(Bool) alfOvfN = alfOvf; CV alfCyN = alfCy;
    if (fMCF(x)) begin
      let me1 = fEM1(x); Bit#(5) sub = fEM2(x)[4:0];
      case (me1)
        'h03, 'h04, 'h05, 'h0b, 'h0c, 'h0d: begin                // MCF_FLAG_OPS: sw00-sw02
          FlIx f = me1[1:0] == 3 ? fSw00 : me1[1:0] == 0 ? fSw01 : fSw02;
          flagw = tagged Valid tuple2(f, me1[3] == 1); mcf = tagged Valid me1;
        end
        'h07, 'h0f, 'h06, 'h0e: begin                            // SUSP_FLAG_OPS 'usage'
          flagw = tagged Valid tuple2(me1[0] == 1 ? fSUSPF : fCGCF, me1[3] == 1);
          mcf = tagged Valid me1;
        end
        'h01: begin                                              // set_alf
          if (!isValid(seen)) s = s | sb(64);
          let sn = validValue(seen);
          alfN = Alf { k: ALatch, a: sn.a, b: sn.b, v: sn.v };
          alfOvfN = Invalid;                                     // ALF_OVF_WORDS: the add / subtract's overflow
          alfCyN = CPoison;
          if (fALF(x) <= 1 && sn.a.k == KVal && sn.b.k == KVal) begin
            Int#(33) sa = signExtend(unpack(sn.a.v)); Int#(33) sbv = signExtend(unpack(sn.b.v));
            Int#(33) r = fALF(x) == 0 ? sa + sbv : sa - sbv;
            alfOvfN = tagged Valid (r < -2147483648 || r > 2147483647);
            Bit#(33) cy = zeroExtend(sn.a.v) + zeroExtend(sn.b.v);
            alfCyN = cvOf(fALF(x) == 0 ? cy[32] == 1 : sn.a.v >= sn.b.v);
          end
          mcf = tagged Valid me1;
        end
        'h10: begin                                              // -- lc (RULES['lc_ops'])
          PV lc = rr[3];
          if (lc.k != KVal) s = s | sb(65);
          regw = addW(regw, RdE { n: NR, i: 3, v: pv(lc.tag, lc.v - 1) });
          mcf = tagged Valid me1;
        end
        'h02, 'h0a: begin
          if (sub == 'h1a) begin                                 // MCF_SUB_FLAGS: PMPF
            flagw = tagged Valid tuple2(fPMPF, me1 == 'h0a); mcf = tagged Valid me1;
          end
          else if (sub == 'h15) begin                            // pu.EXSW00_OPS: set / reset_exsw00
            flagw = tagged Valid tuple2(fExsw00, me1 == 'h0a); mcf = tagged Valid me1;
          end
          else if (sub == 'h16 && rdg[3] == 1) begin             // synth_float.FAMF_FLAG_OPS (MODE bit 3): set / reset_exsw01
            flagw = tagged Valid tuple2(fExsw01, me1 == 'h0a); mcf = tagged Valid me1;
          end
          else if (sub == 'h17 && (rdg[2] == 1 || rdg[3] == 1)) begin   // u3e_packet.PACKET_MCF_FLAGS, synth_float.FAMF_FLAG_OPS (MODE bit 3): set / reset_exsw02
            flagw = tagged Valid tuple2(fExsw02, me1 == 'h0a); mcf = tagged Valid me1;
          end
          else if (sub == 'h19) begin                            // MCF_SUB_FLAGS: set_ / reset_slit_check
            flagw = tagged Valid tuple2(fSlit, me1 == 'h0a); mcf = tagged Valid me1;
          end
          else if (sub == 2 || (me1 == 2 && sub == 4))          // MCF_SUB: rf_lock / unlock, f_jump
            mcf = tagged Valid me1;
          else s = s | sb(66);
        end
        'h20: begin                                              // ++ gr (RULES['mcf_20_sp'])
          PV gr = rr[2];
          if (gr.k != KVal) s = s | sb(67);
          regw = addW(regw, RdE { n: NR, i: 2, v: pv(gr.tag, gr.v + 1) });
        end
        'h08: mcf = tagged Valid me1;                            // pipeline_cancel, recorded only
        'h30: if (wMcf30Sr(rdg, upc)) begin                      // pu.MCF_30_SR_WORDS: rassy '++ sr', R01 + 1
          PV sr = rr[1];
          if (sr.k != KVal) s = s | sb(69);
          regw = addW(regw, RdE { n: NR, i: 1, v: pv(sr.tag, sr.v + 1) });
        end
        else s = s | sb(66);
        default: s = s | sb(66);                             // MCF not modelled
      endcase
    end
    // memory (RULES['ccf_rassy'], pu.CCF_RASSY)
    Bool rd = False; Bool wrt = False; Bool step = False; WrIx mar = wMAR1; WrIx mdr = wMDR1;
    // pu.MISC_NOP_WORDS (new_module's 1edc-1ede): no cell, no register; the
    // command goes to the CU's misc unit (TR-709: set_misc_command puts MDR1
    // into MCR; execute_misc_write runs MCR's command at MAR2 with MDR2, the
    // values before the word, as a write's)
    Bool miscW = wMiscNop(rdg, upc) && (fCCF(x) == 'h0e || fCCF(x) == 'h1f);
    Maybe#(MemReq) misc = Invalid;
    if ((rdBit(x) || wrBit(x) || incBit(x)) && miscW)
      misc = tagged Valid (fCCF(x) == 'h0e ? MemReq { op: MSetMisc, a: 0, d: wr[wMDR1] }
                                           : MemReq { op: MExecMiscW, a: wr[wMAR2].v, d: wr[wMDR2] });
    if ((rdBit(x) || wrBit(x) || incBit(x))
        && !(miscW)) begin   // pu.MISC_NOP_WORDS: the misc unit
      let ccf = fCCF(x);
      if (ccf >= 'h08 && ccf <= 'h0d) begin
        rd = True; mar = ccf[0] == 1 ? wMAR2 : wMAR1; mdr = ccf[1] == 1 ? wMDR2 : wMDR1;
        if (ccf == 'h0c) begin step = True; mar = wMAR1; mdr = wMDR1; end
        if (ccf == 'h0d) begin step = True; mar = wMAR2; mdr = wMDR2; end
      end
      else if (ccf >= 'h10 && ccf <= 'h17) begin
        wrt = True; mar = ccf[0] == 1 ? wMAR2 : wMAR1; mdr = ccf[1] == 1 ? wMDR2 : wMDR1;
        if (ccf >= 'h14) begin step = True; mdr = ccf[0] == 1 ? wMDR2 : wMDR1; end
      end
      else if (ccf == 'h0f) begin                                 // cancel: MAR2 / MDR2 STALE
        if (!isValid(nw[wMAR2]) && !wKeepMar2(rdg, upc)) nw = setW(nw, wMAR2, pvStale);   // CANCEL_KEEP_MAR2_WORDS
        if (!isValid(nw[wMDR2]) && !wKeepMdr2(rdg, upc)) nw = setW(nw, wMDR2, pvStale);   // CANCEL_KEEP_MDR2_WORDS
      end
      else if (ccf == 'h04) begin end                             // wait
      else if (ccf == 'h1b && wEcrWrite(rdg, upc)) begin          // pu.ECR_WRITE_WORDS: MDR2 at MAR2
        wrt = True; mar = wMAR2; mdr = wMDR2;
      end
      else s = s | sb(70);                                    // CCF not modelled
    end
    PV ma = wr[mar];
    Bit#(32) addr = wTimerHigh(rdg, upc) && ma.v == 'h3a && mar == wMAR1 ? timerHigh : ma.v;   // pu.TIMER_HIGH_WORDS
    Maybe#(Tuple2#(Bit#(32), PV)) memw = Invalid;
    if (rd || wrt) begin
      if (ma.k == KNone) s = s | sb(71);
      if (ma.k == KStale) s = s | sb(72);
      if (ma.k != KVal) s = s | sb(73);
      if (wrt) begin
        PV dt = wr[mdr];                                          // RULES['write_old_mdr']
        if (dt.k != KVal) s = s | sb(74);
        memw = tagged Valid tuple2(addr, dt);
      end
      if (rd && isValid(nw[mdr])) s = s | sb(75);
      if (step && !isValid(nw[mar])) nw = setW(nw, mar, pv(ma.tag, addr + 1));  // RULES['ccf_load_over_step']
    end
    return tuple2(s, P2 { nw: nw, regw: regw, as1s: as1s, seen: seen, r6w: r6w, mcf: mcf, flagw: flagw,
                 alfN: alfN, alfOvfN: alfOvfN, alfCyN: alfCyN, alu: x == 0 ? pv(0, 0) : aluV, rd: rd, wstk: wrt && (fCCF(x) == 'h16 || fCCF(x) == 'h17), mdr: mdr, addr: addr, memw: memw, misc: misc });
  endfunction

  // the condition and the sequencer (was rule doSeq): from the state before the word
  function Tuple2#(Stop, P3) sequencer(MW x, P1 o, P2 q);
    Bool tst = False;
    Stop s = 0;
    let regw = q.regw;
    // the condition, from the old state
    match {.cs, .condN, .formed, .tdarN} = condition(x, o.s1, q.as1s, q.seen);
    s = s | cs;
    CCyc ccN = formed ? CCyc { k: TE, cyc: cycle } : condCyc;
    // sequencing (mekbn.flow, then evaluate's overrides)
    let j = jk(x); let jf = fJMP(x); let em = fEM(x); let cnd = fCND(x); let em1 = fEM1(x);
    Bit#(16) pgT = (upc & ~16'h3ff) | (em & 'h3ff);
    // kinds: 0 next, 1 jump, 2 call, 3 return, 4 end, 5 branch
    Bit#(3) kind = 0; Bit#(16) target = 0; Bool conditional = False;
    Bool tested = cnd != 0;                                       // mekbn.tested
    Bool isJ2 = False;
    if (j == 0) kind = 0;
    else if (jf == 2) isJ2 = True;
    else if (j == 1) begin
      conditional = em[1] == 1;                                   // J1_COND
      if (em[3] == 1) begin kind = 1; target = (em & 'h7ff0) | zeroExtend(cnd); end
      else kind = em[2] == 1 ? 3 : 4;
    end
    else if (j == 4) begin kind = 1; target = upc + sgn4(em[3:0]); conditional = tested; end
    else if (j == 5) begin kind = 2; target = em; end
    else if (j == 7) begin kind = 2; target = pgT; end
    else if (j == 3 || j == 6) begin kind = 1; target = pgT; conditional = tested; end
    else begin kind = 5; target = pgT; conditional = True; end    // branch
    Bool prevOk = cond == CTrue || cond == CFalse;
    Bool prevT = cond == CTrue;
    if (isJ2) begin                                               // RULES['jmpf2_case'] 'signed'
      Bit#(16) base = upc + sgn4(fEM3(x));
      if (tdarN.k == TNone || (tdarN.k == TE && tdarN.cyc != cycle - 1)) begin s = s | sb(80); end
      else if ((base[4:0] & tdarN.b[4:0]) != 0 || tdarN.b > 31) begin s = s | sb(81); end   // RULES['jmpf2_tdar5']
      kind = 1; target = base | zeroExtend(tdarN.b); conditional = False;
    end
    if (jf == 8 && cnd == 7 && em1 == 'h2d && !wJmpf8SetupGoto(rdg, upc)) begin end   // RULES['jmpf8_setup'] (but JMPF8_SETUP_GOTO_WORDS)
    else if (jf == 9) begin                                       // RULES['jmpf9_call_if'], jmpf9_vlong
      begin if (!prevOk) s = s | sb(82); tst = True; end
      if (prevT) begin kind = 2; target = em; end else kind = 0;
      conditional = False;
    end
    else if (jf == 'hd) begin                                     // RULES['jmpf_d_call_ifnot']
      begin if (!prevOk) s = s | sb(82); tst = True; end
      if (prevT) kind = 0; else begin kind = 2; target = em; end
      conditional = False;
    end
    else if (jf == 'hf) begin                                     // RULES['jmpf_f_call_ifnot']
      begin if (!prevOk) s = s | sb(82); tst = True; end
      if (prevT) kind = 0; else begin kind = 2; target = pgT; end
      conditional = False;
    end
    else if (jf == 8 && (cnd == 0 || cnd == 2 || cnd == 3 || cnd == 6 || cnd == 'hb || cnd == 'hc || cnd == 'hf   // RULES['jmpf8_goto_if'], _cndf (b: U3e eighth step; 6: thirteenth; f: seventeenth), _flag
             || (cnd == 7 && (em1 == 'h19 || em1 == 'h21 || em1 == 'h1e || em1 == 'h1f
                 || em1 == 'h10 || em1 == 'h11 || em1 == 'h12 || em1 == 'h1a || em1 == 'h13
                 || em1 == 'h14 || em1 == 'h20 || em1 == 'h23 || em1 == 'h22
                 || em1 == 'h17 && rdg[2] == 1))
             || wJmpf8Cts(rdg, upc) || wJmpf8Fama(rdg, upc)        // pu.JMPF8_CTS_WORDS, JMPF8_FAMA_WORDS,
             || wJmpf8Tag0(rdg, upc)                                 // JMPF8_TAG0_WORDS ('goto if cond' on cond tag0)
             || wJmpf8SetupGoto(rdg, upc))) begin                    // JMPF8_SETUP_GOTO_WORDS (34a1, F4 twenty-third)
      begin if (!prevOk) s = s | sb(82); tst = True; end
      if (prevT) begin kind = 1; target = upc + sgn4(fEM3(x)); end else kind = 0;
      conditional = False;
    end
    else if (jf == 8) s = s | sb(83);
    if (j == 1 && em == 'h7fff && (upc == 'h0f1f || upc == 'h0f22 || upc == 'h0f25)) begin
      kind = 0; conditional = False;                              // S9_LOAD_JR_WORDS: load_jr, no jump
    end
    else if (j == 1 && em == 'h7fff) s = s | sb(84);            // SPECIAL_EM
    Maybe#(Bool) cj = Invalid;
    if (kind == 5 || (jf[3] == 1 && (j == 3 || j == 4 || j == 6))) begin   // RULES['cjump_time'] 'prev'
      begin if (!prevOk) s = s | sb(85); tst = True; end
      Bool on = jf == 'hb || jf == 'ha;                           // CJUMP_TAKEN_ON
      cj = tagged Valid (prevT == on);
    end
    if (jf == 3) begin                                            // case_branch
      Tdar btd = tdarN;
      if (wCaseOldTdar(rdg, upc) && tdarN != tdar) btd = tdar;    // CASE_OLD_TDAR_WORDS (3d8a base; F4's 2c05)
      if (btd.k == TS) begin end                                  // RULES['jmpf3_s_tdar']
      else if (btd.k == TNone || !(btd.cyc == cycle - 1
               || (btd.cyc < cycle && (tdarClean || wTdarHeld(rdg, upc))))) begin s = s | sb(86); end  // TDAR_HELD_WORDS
      if ((target[5:0] & btd.b[5:0]) != 0 || btd.b > 63) begin s = s | sb(87); end  // RULES['case_wide']
      target = target | zeroExtend(btd.b);
    end
    if (jf == 'hb && kind == 1) kind = 2;                         // RULES['jmpf_b_call']
    if (j == 3 || j == 4 || j == 6) conditional = False;          // RULES['bit26_cond']
    if (kind == 5 && isValid(cj)) begin kind = 1; conditional = False; end
    Bool taken = fromMaybe(True, cj);
    if (j == 1 && (kind == 1 || kind == 3 || kind == 4)) begin
      if (kind == 1 && em[2] == 1 && wMultiwayJr(rdg, upc)) begin      // pu.MULTIWAY_JR_WORDS: goto jr
        if (jr.k != KVal) s = s | sb(88);
        else target = target | (wMultiwayJr6(rdg, upc) ? zeroExtend(jr.v[5:0])     // pu.MULTIWAY_JR6_WORDS (4477, 4043)
                              : wMultiwayJr5(rdg, upc) ? zeroExtend(jr.v[4:0])     // pu.MULTIWAY_JR5_WORDS (4848)
                                                       : zeroExtend(jr.v[3:0]));
      end
      else if (kind == 1 && em[2] == 1) s = s | sb(88);         // S2b multiway
      if (conditional) begin
        begin if (!prevOk) s = s | sb(89); tst = True; end
        taken = em[0] == 1 ? !prevT : prevT;                      // RULES['j1_bit0_false'], ..clear_true
      end
      else if (em[0] == 1 && !(kind == 1 && em[2] == 1 && wMultiwayJr(rdg, upc))) s = s | sb(90);
    end
    else if (conditional) s = s | sb(91);
    Maybe#(Bit#(16)) nxt = Invalid; Bool push = False; Bool pop = False;
    if (!taken || kind == 0) nxt = tagged Valid (upc + 1);
    else if (kind == 1) nxt = tagged Valid target;
    else if (kind == 2) begin nxt = tagged Valid target; push = True; end
    else if (kind == 3) begin
      if (sp == 0) s = s | sb(92);
      nxt = tagged Valid stk[sp - 1]; pop = True;
    end
    else if (kind == 4) nxt = Invalid;
    else s = s | sb(93);
    // '++ rfar' (RULES['src_c_rfar'])
    if (isValid(o.rfar[1]) || (isValid(o.rfar[0]) && q.r6w)) begin s = s | sb(94); end
    else if (isValid(o.rfar[0])) regw = addW(regw, RdE { n: NR, i: 6, v: validValue(o.rfar[0]) });
    if (push && sp == 32) s = s | sb(95);                       // bench: micro stack depth
    // U3e fifteenth step: SC2F 3 (WRBF clear) = rassy's dpt_ir_pull, the
    // instruction's second cell into IR (pu.RULES['sc2_dpt_ir_pull'])
    // seventeenth step: WRBF set too at pu.PULL_WRBF_WORDS (500b)
    if (fSC2(x) == 3 && (!fWRB(x) || wPullWrbf(rdg, upc)) && dptIr.k == KNone) s = s | sb(6);
    return tuple2(s, P3 { condN: condN, ccN: ccN, tdarN: tdarN, regw: regw, nxt: nxt, push: push, pop: pop, tst: tst });
  endfunction

  // the commit: everything at once (was rule doCommit), but for a read's
  // MDR, which doLoad writes when the CU answers; the word's record back
  function ActionValue#(PuRes) commit(MW xw, P1 o, P2 q, P3 r);
   actionvalue
    // pu.END_PENDING_FRAMES (pu.run): at an end, frames all of the pending
    // kind (4cc1's 4cc2, the slit frame 4ce0, the foster parent's 2216)
    // are dropped; reported as o=2
    Bool allPending = sp != 0;
    for (Integer i = 0; i < 32; i = i + 1)
      if (fromInteger(i) < sp && !wEndPending(rdg, stk[i])) allPending = False;
    // and pu.END_DROPS_MSTK_WORDS (F4 twelfth milestone): an end word that
    // discards the calls (2548), reported the same way
    Bool drop = !r.push && !r.pop && !isValid(r.nxt) && (allPending || (sp != 0 && wEndDropsMstk(rdg, upc)));
    let nw = q.nw; let regw = r.regw; let addr = q.addr;
    // the memory read: the cell, or POISON for one never written (RULES['absent_read_poison'])
    Maybe#(Tuple2#(Bit#(32), PV)) memr = Invalid;
    begin
      for (Integer i = 0; i < 8; i = i + 1)
        if (isValid(nw[i])) wr[i] <= validValue(nw[i]);
      for (Integer i = 0; i < 32; i = i + 1) begin
        Maybe#(PV) vr = Invalid; Maybe#(PV) vw = Invalid;
        for (Integer k = 0; k < 4; k = k + 1)
          if (regw[k] matches tagged Valid .e &&& e.i == fromInteger(i)) begin
            if (e.n == NR) vr = tagged Valid e.v;
            if (e.n == NW) vw = tagged Valid e.v;
          end
        if (vr matches tagged Valid .v) rr[i] <= v;
        if (vw matches tagged Valid .v) ww[i] <= v;
      end
      for (Integer i = 0; i < 64; i = i + 1) begin
        Maybe#(PV) va = Invalid;
        for (Integer k = 0; k < 4; k = k + 1)
          if (regw[k] matches tagged Valid .e &&& e.n == NA &&& e.i == fromInteger(i))
            va = tagged Valid e.v;
        if (va matches tagged Valid .v) an[i] <= v;
      end
      if (q.memw matches tagged Valid {.a, .v}) mem.req(MemReq { op: q.wstk ? MWriteStack : MWrite, a: a, d: v });
      else if (q.misc matches tagged Valid .m) mem.req(m);      // the CU's misc unit (clear_D_Cache)
      cond <= r.condN; condCyc <= r.ccN; tdar <= r.tdarN;
      tdarClean <= (r.tdarN.k == TE && r.tdarN.cyc == cycle) ? True : (tdarClean && jk(xw) == 1);
      if (q.flagw matches tagged Valid {.f, .b}) flags[f] <= tagged Valid b;
      alf <= q.alfN;
      alfOvf <= q.alfOvfN;
      alfCy <= q.alfCyN;
      aluRes <= q.alu;
      aluPrev <= q.seen;
      if (specialDst(xw) && specialReg(fEM1(xw)) == SrJr)     // SPECIAL_DST_PREV_ALU: jr := the previous word's ALU result
        jr <= aluRes.k != KNone ? aluRes : pvStale;
      prevSreg <= (fSC1(xw) == 'he && !fWRB(xw) && fSD1(xw) == 0) ? tagged Valid fEM1(xw) : Invalid;
      prevSregW <= (fSC1(xw) == 'he && fSD1(xw) == 0) ? tagged Valid fEM1(xw) : Invalid;
      if (r.push) stk[sp] <= upc + 1;
      if (r.push || r.pop) sp <= r.push ? sp + 1 : sp - 1;
      else if (drop) sp <= 0;
      cycle <= cycle + 1;
      if (fSC2(xw) == 3 && (!fWRB(xw) || wPullWrbf(rdg, upc))) ir <= dptIr;   // RULES['sc2_dpt_ir_pull'], pu.PULL_WRBF_WORDS
      nextPc <= r.nxt;
      return PuRes { cycle: cycle, upc: upc, reads: o.reads, wr: nw, regw: regw, memr: memr,
                     memw: q.memw, cond: r.condN, cc: r.ccN, tdar: r.tdarN, mcf: q.mcf,
                     flagw: q.flagw, alf: q.alfN, push: r.push ? tagged Valid (upc + 1) : Invalid,
                     pop: r.pop, next: r.nxt, drop: drop, stop: 0 };
    end
   endactionvalue
  endfunction


  // the S stage's set-up into E (sLoad at the bench's boundary; doChain in
  // the eop word's cycle)
  function Action applyLoad(SLoad l);
    action
      ir <= l.ir; dptIr <= l.dpt; rr[4] <= l.r04;
      if (l.c8 matches tagged Valid .c) irC8 <= c;
      if (l.mdr1 matches tagged Valid .v) wr[wMDR1] <= v;
      if (l.mdr2 matches tagged Valid .v) wr[wMDR2] <= v;
      if (l.mar1 matches tagged Valid .v) wr[wMAR1] <= v;
      if (l.mar2 matches tagged Valid .v) wr[wMAR2] <= v;
      if (l.cond matches tagged Valid .c) begin cond <= cvOf(c); condCyc <= CCyc { k: TS, cyc: 0 }; end
      if (l.tdar matches tagged Valid .t) begin
        tdar <= isValid(t) ? Tdar { k: TS, cyc: 0, b: validValue(t) } : Tdar { k: TNone, cyc: 0, b: 0 };
        tdarClean <= True;
      end
      if (l.mrp matches tagged Valid .f) flags[fMRP] <= f;
      if (l.col matches tagged Valid .f) flags[fCOL] <= f;
      cycle <= 0;                                                 // the cycle numbers count within an instruction
    endaction
  endfunction

  // E: the word in the microinstruction register, in one machine cycle: its
  // two phases (phase 1 the S1 / S2 buses, phase 2 the ALU, COND, the
  // memory request), the sequencer's next address from the state the words
  // before left (COND, TDAR, jr, the micro stack), the commit; and F, the
  // next word fetched in the same cycle.  A word after a read waits for the
  // CU's answer (doLoad, the same cycle on a hit).  A stop commits nothing.
  rule doE (st == Run && !isValid(pend[1]));
    MW x = mf.word;
    Stop s0 = 0;
    if (upc[15] == 1) s0 = s0 | sb(1);                  // outside the control store
    else if (upc == 'h6c21) s0 = s0 | sb(2);            // TRAP_ILLEGAL
    else if (x == 0 && !wZeroNop(rdg, upc)) s0 = s0 | sb(3);                   // zero microinstruction
    else if (fDBG(x)) s0 = s0 | sb(4);
    let o = phase1(x);
    match {.s2, .q} = phase2(x, o);
    match {.s3, .r} = sequencer(x, o, q);
    Stop s = s0 != 0 ? s0 : o.stop != 0 ? o.stop : s2 != 0 ? s2 : s3;
    if (s != 0) begin outE.enq(stopped(s)); st <= Idle; nextPc <= Invalid; end
    else begin
      let res <- commit(x, o, q, r);
      if (q.memw matches tagged Valid {.wa, .*}) wroteW.wset(wa);
      Bool cancelNow = fMCF(x) && fEM1(x) == 'h08;
      if (fMCF(x) && fEM2(x)[4:0] == 2 && (fEM1(x) == 'h0a || fEM1(x) == 'h02)) rfLock <= fEM1(x) == 'h0a;
      Bit#(64) am = 0; Bit#(32) rm = 0;
      for (Integer k = 0; k < 4; k = k + 1)
        if (res.regw[k] matches tagged Valid .e) begin
          if (e.n == NA && e.i < 64) am[e.i[5:0]] = 1;
          if (e.n == NR && e.i < 32) rm[e.i[4:0]] = 1;
        end
      regsW.wset(tuple2(am, rm));
      pc[pcWords] <= pc[pcWords] + 1;
      Bool last = !free || !isValid(r.nxt);
      // F5 pipeline third step (f5_pipeline.md row 21): a free run's eop
      // word (JMPF kind 4) takes the S stage's set-up for the next
      // instruction when the bench's end would have taken it: the next
      // address (routine_check.held_npc on R04) is the bundle's, the
      // word writes nothing R / S read nor the bundle's cells (the S stage's
      // track, for this cycle's writes), reads no memory (its answer would
      // land after the set-up: kept the bench's), and leaves the micro stack
      // empty.  Then F fetches the next entry in this cycle and E runs it the
      // next (M92 p. 428), the set-up loaded over this word's writes (doChain).
      // F5 timing (ref/pu/readme/f5_timing.md, F1): the next address from R04
      // before this word, a register, not from the ALU's R04 after it: an
      // eop word that writes R04 takes no offer (it ends, endNow), so the
      // decision does not wait on E's result (no cycle lost on 0-1,000,000)
      Bool eop = free && !isValid(r.nxt);
      Bool ch = False;
      Bit#(16) fa = validValue(r.nxt);                  // F's address this cycle
      PV r04 = rr[4]; Bool wr4 = False;
      for (Integer k = 0; k < 4; k = k + 1)
        if (res.regw[k] matches tagged Valid .e &&& e.n == NR &&& e.i == 4) begin r04 = e.v; wr4 = True; end
      Bool stkOk = res.drop || sp == 0;
      if (eop) begin
        if (offerW.wget matches tagged Valid .ofr &&& ofr.why == 0) begin
          Bool inSeq = rr[4] == pv('h26, ofr.cur + 1);
          Bit#(32) npc = inSeq ? ofr.cur + 1 : rr[4].v;
          Bool npcOk = !wr4 && (inSeq || rr[4].k == KVal) && npc == ofr.npc;
          // rule 21 (b) from the flags (F5 timing P1): the eop word's field
          // writes against S's watch; its cell from MAR as it is (a
          // register), not the address phase 2 forms
          match {.fam, .frm, .fmw} = fieldWrites(x);
          Bool hit = (fam & ofr.wA) != 0 || (frm & ofr.wR) != 0;
          for (Integer m = 0; m < 2; m = m + 1)
            if (fmw[m] == 1) begin
              Bit#(32) wa = wr[m == 0 ? wMAR1 : wMAR2].v;
              for (Integer i = 0; i < 4; i = i + 1)
                if (fromInteger(i) < ofr.mn && ofr.ma[i] == wa) hit = True;
              if (ofr.mn > 4) hit = True;
              if (wa == ofr.npc || wa == ofr.npc + 1) hit = True;
              if (m == 0 && wa == 'h3a) hit = True;                       // TIMER_HIGH_WORDS: another cell
            end
          if (q.rd) pc[pcChainRead] <= pc[pcChainRead] + 1;
          else if (!npcOk) pc[pcChainNpc] <= pc[pcChainNpc] + 1;
          else if (hit) pc[pcChainHz] <= pc[pcChainHz] + 1;
          else if (!stkOk) pc[pcChainStk] <= pc[pcChainStk] + 1;
          else begin
            ch = True;
            loadW.wset(ofr.l);
            chainedW.wset(Chained { words: runWords + 1, cancelled: cancelSeen || cancelNow });
            fa = ofr.start;
            pc[pcChain] <= pc[pcChain] + 1;
            pc[pcRuns] <= pc[pcRuns] + 1;
          end
        end
        else begin
          pc[pcChainNoOffer] <= pc[pcChainNoOffer] + 1;
          eopMiss.wset(isValid(offerW.wget) ? validValue(offerW.wget).why : 15);
        end
      end
      runWords <= ch ? 0 : runWords + 1;
      if (ch) cancelSeen <= False; else if (cancelNow) cancelSeen <= True;
      if (r.tst) begin
        pc[pcCondTest] <= pc[pcCondTest] + 1;
        if (condCyc.k == TE && condCyc.cyc == cycle - 1) pc[pcCondPrev] <= pc[pcCondPrev] + 1;
      end
      if (q.rd) begin
        mem.req(MemReq { op: MRead, a: q.addr, d: pvNone });
        pend[1] <= tagged Valid Pend { mdr: q.mdr, addr: q.addr, emit: last, last: last, at: now, res: res };
        pc[pcReads] <= pc[pcReads] + 1;
        if (last) st <= Drain;
      end
      else if (ch) noAction;
      else if (eop && isValid(offerW.wget)) begin       // a pipelined bench (it offers): the end now
        endedW.wset(Ended { words: runWords + 1, cancelled: cancelSeen || cancelNow, r04: r04, wr4: wr4,
                            stkEmpty: stkOk, upc: upc });
        st <= Idle;
      end
      else if (last) begin outE.enq(res); st <= Idle; end
      if (!last || ch) mf.fetch(fa);
    end
  endrule

  // the eop word's taking of the offer: the next instruction's set-up into E,
  // over the eop word's own writes (as the bench's sLoad after the end did)
  rule doChain (loadW.wget matches tagged Valid .l);
    applyLoad(l);
  endrule

  // the read's answer into its MDR (absent_read_poison: POISON for a cell
  // never written), before the next word's phase 1 in the same cycle
  rule doLoad (pend[0] matches tagged Valid .p);
    let v <- mem.resp;
    PV lv = v.k == KNone ? pvPoison : v;
    wrC[p.mdr][0] <= lv;
    pend[0] <= Invalid;
    if (p.emit) begin
      PuRes r = p.res;
      r.wr = setW(r.wr, p.mdr, lv);
      r.memr = tagged Valid tuple2(p.addr, lv);
      outL.enq(r);
    end
    if (p.last) stC[0] <= Idle;
    // the cycles no word ran for want of the answer: past the next cycle, or
    // all of them after a run's last word
    pc[pcStallRead] <= pc[pcStallRead] + (now - p.at) - (p.last ? 0 : 1);
  endrule

  // the cycles a run occupies E: those that begin in Run or Drain (the
  // exec / run cycle itself is F's first fetch, not counted)
  (* fire_when_enabled, no_implicit_conditions *)
  rule countCycles;
    if (stC[0] != Idle) pc[pcCycles] <= pc[pcCycles] + 1;
    // a word stalled 2^20 cycles: loud (a lost answer would hang the machine)
    if (stC[0] == Idle || pc[pcWords] != stallW) begin stallW <= pc[pcWords]; stallN <= 0; end
    else stallN <= stallN + 1;
    if (stallN == 'hfffff)
      $display("PU STALL upc %h st %0d read pending %0d words %0d", upc, pack(stC[0]), isValid(pend[0]), pc[pcWords]);
  endrule
  (* fire_when_enabled, no_implicit_conditions *)
  rule tickNow;
    now <= now + 1;
  endrule

  method Action reset if (st == Idle);
    for (Integer i = 0; i < 32; i = i + 1) begin
      rr[i] <= (i == 6 || i == 7) ? pv(0, 0) : pvNone;           // RULES['zero_regs']
      ww[i] <= pvNone;
    end
    for (Integer i = 0; i < 64; i = i + 1) an[i] <= pvNone;
    for (Integer i = 0; i < 8; i = i + 1) wr[i] <= pvNone;
    cond <= CNone; condCyc <= CCyc { k: TNone, cyc: 0 };
    tdar <= Tdar { k: TNone, cyc: 0, b: 0 }; tdarClean <= False;
    for (Integer i = 0; i < valueOf(NFlags); i = i + 1) flags[i] <= Invalid;
    alf <= Alf { k: ANone, a: pvNone, b: pvNone, v: pvNone };
    alfOvf <= Invalid; alfCy <= CPoison; aluRes <= pvNone;
    istr <= pvNone; dptIr <= pvNone; prevSreg <= Invalid; prevSregW <= Invalid; aluPrev <= Invalid;
    jr <= pvNone; rdg <= 0;
    ir <= pvNone; irC8 <= False; sp <= 0; cycle <= 0; nextPc <= Invalid; rfLock <= False;
    for (Integer i = 0; i < valueOf(NPipeCount); i = i + 1) pc[i] <= 0;
  endmethod
  method Action sLoad(SLoad l) if (st == Idle) = applyLoad(l);
  method PV peekR(Bit#(5) n) = rr[n];
  method PV peekW(Bit#(5) n) = ww[n];
  method PV peekA(Bit#(6) n) = an[n];
  method Maybe#(Bool) peekFlag(FlIx n) = flags[n];
  method Bool stkEmpty = sp == 0;
  method Bit#(64) dump(Bit#(8) i);
    function Bit#(64) w(Bit#(8) op, Bit#(8) ix, Bit#(4) k, Bit#(4) aux, Bit#(8) tag, Bit#(32) v) =
      { op, ix, k, aux, tag, v };
    function Bit#(64) p(Bit#(8) op, Bit#(8) ix, PV v) = w(op, ix, zeroExtend(pack(v.k)), 0, v.tag, v.v);
    Bit#(64) none = w('hff, 0, 0, 0, 0, 0);
    Bit#(64) r = none;
    if (i < 32) r = p(2, i, rr[i[4:0]]);
    else if (i < 64) r = p(3, i - 32, ww[i[4:0]]);
    else if (i < 128) r = p(4, i - 64, an[i[5:0]]);
    else if (i < 136) r = p(5, i - 128, wr[i[2:0]]);
    else if (i < 153) begin
      let f = flags[i - 136];
      r = w('hb, i - 136, isValid(f) ? 1 : 0, 0, 0, fromMaybe(False, f) ? 1 : 0);
    end
    else case (i)
      153: r = w(8, 0, cond == CNone ? 0 : cond == CPoison ? 2 : cond == CStale ? 3 : 1, 0, 0, cond == CTrue ? 1 : 0);
      154: r = w(9, 0, 0, condCyc.k == TNone ? 0 : condCyc.k == TS ? 1 : 2, 0, condCyc.k == TE ? condCyc.cyc : 0);
      155: r = w('ha, 0, tdar.k == TNone ? 0 : tdar.k == TS ? 1 : 2, 0, tdar.k == TNone ? 0 : tdar.b, tdar.k == TE ? tdar.cyc : 0);
      156: r = alf.k == ANone ? w('hc, 0, 0, 0, 0, 0) : alf.k == APoison ? w('h14, 3, 0, 0, 0, 0) : p('h14, 0, alf.a);
      157: r = alf.k == ALatch ? p('h14, 1, alf.b) : none;
      158: r = alf.k == ALatch ? p('h14, 2, alf.v) : none;
      159: r = p('h12, 34, istr);
      160: r = p('h12, 16, jr);
      161: r = p('h12, 63, dptIr);
      162: r = w('hd, 0, zeroExtend(pack(ir.k)), irC8 ? 1 : 0, ir.tag, ir.v);
      163: r = w('h13, 0, 0, 0, 0, zeroExtend(rdg));
      default: r = none;
    endcase
    return r;
  endmethod
  method Action pokeR(Bit#(5) n, PV v) if (st == Idle) = rr[n]._write(v);
  method Action pokeSreg(Bit#(6) n, PV v) if (st == Idle);
    if (n == 34) istr <= v;                                     // istr
    if (n == 63) dptIr <= v;                                    // dpt_ir (OURS number)
    if (n == 16) jr <= v;                                       // F5: jr (EM1 10), a copied PU's
  endmethod
  method Action pokeW(Bit#(5) n, PV v) if (st == Idle) = ww[n]._write(v);
  method Action pokeA(Bit#(6) n, PV v) if (st == Idle) = an[n]._write(v);
  method Action pokeWr(WrIx n, PV v) if (st == Idle) = wr[n]._write(v);
  method Action pokeCond(CV c) if (st == Idle) = cond._write(c);
  method Action pokeCC(CCyc c) if (st == Idle) = condCyc._write(c);
  method Action pokeTdar(Tdar t) if (st == Idle);
    tdar <= t; tdarClean <= True;
  endmethod
  method Action pokeFlag(FlIx n, Maybe#(Bool) v) if (st == Idle) = flags[n]._write(v);
  method Action pokeAlfNone if (st == Idle) = alf._write(Alf { k: ANone, a: pvNone, b: pvNone, v: pvNone });
  method Action pokeIr(PV v, Bool c8) if (st == Idle);
    ir <= v; irC8 <= c8;
  endmethod
  method Action stkClear if (st == Idle) = sp._write(0);
  method Action stkPush(Bit#(16) e) if (st == Idle);
    stk[sp] <= e; sp <= sp + 1;
  endmethod
  method Action setCycle(Bit#(32) c) if (st == Idle) = cycle._write(c);
  method Action pokeMode(Rdg m) if (st == Idle) = rdg._write(m);
  method Action pokeAlf(Bit#(2) i, PV v) if (st == Idle);
    Alf l = alf;
    case (i)
      0: l.a = v;
      1: l.b = v;
      2: begin l.v = v; l.k = ALatch; end
      default: l.k = APoison;
    endcase
    alf <= l;
  endmethod
  method Action exec(Bit#(16) u, Bool cont) if (st == Idle);
    mf.fetch((cont && isValid(nextPc)) ? validValue(nextPc) : u);
    free <= False; runWords <= 0; cancelSeen <= False;
    st <= Run;
  endmethod
  method Action run(Bit#(16) u) if (st == Idle);
    mf.fetch(u);
    free <= True; runWords <= 0; cancelSeen <= False;
    pc[pcRuns] <= pc[pcRuns] + 1;
    st <= Run;
  endmethod
  method Bit#(32) words = runWords;
  method Maybe#(Bit#(32)) wrote = wroteW.wget;
  method Bool cancelled = cancelSeen;
  method Tuple2#(Bit#(64), Bit#(32)) regsWritten = fromMaybe(tuple2(0, 0), regsW.wget);
  method Bool rfLocked = rfLock;
  method Bit#(64) count(Bit#(4) i) = pc[i];
  method ActionValue#(PuRes) result if (outL.notEmpty || outE.notEmpty);
    if (outL.notEmpty) begin outL.deq; return outL.first; end
    else begin outE.deq; return outE.first; end
  endmethod
  method Action offer(Offer o) = offerW.wset(o);
  method Maybe#(Chained) chained = chainedW.wget;
  method Maybe#(Bit#(4)) eopNoOffer = eopMiss.wget;
  method Maybe#(Ended) ended = endedW.wget;
endmodule

endpackage
