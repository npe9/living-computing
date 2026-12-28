// Psi3Types.bsv -- the PSI-III PU's bundles (gap G4, docs/psi3_hw_spec.md).
// The PSI-III's PU is the PIM/m's chip (TM-862; the spec's first section), so
// the microword's fields, the tagged word with its bench kind (PV), COND,
// TDAR and the ALF latch are PimKl1Pu.bsv's, imported and not copied.
package Psi3Types;

import Vector::*;
import PimKl1Pu::*;

// --- the bench's rule switches (ref/psi3/kl0_bsv.py MODE)
typedef struct {
  Bool chg;       // bit 1: a chgPROC / iniPROC cell runs (kl0_chg.CHG_ON, readings r1-r8)
  Bool check;     // bit 0: kl0_pu.py's harness: 08c3 leaves the routine, and
                  // CCF 0f marks MAR2 / MDR2 unknown (a marker, not a value)
} Mode deriving (Bits, Eq);

// --- the flags (ref/psi3/kl0_bsv.py FLAGS, the same order)
typedef 15 NPsiFlags;
typedef Bit#(4) PFl;
PFl pCGCF = 0; PFl pCOL = 1; PFl pMRP = 2; PFl pPMPF = 3; PFl pSUSPF = 4; PFl pCsbrk = 5;
PFl pExsw00 = 6; PFl pInterrupt = 7; PFl pInterruptAll = 8; PFl pSlit = 9; PFl pSw00 = 10;
PFl pSw01 = 11; PFl pSw02 = 12; PFl pTrcmd = 13; PFl pWMODE = 14;

// --- a word's record.  Stop bits: PimKl1PuShow.stopW's numbers, and
Integer sbSreg = 7;       // a special register other than 1 read onto S1 (kl0_count (9))
Integer sbTrbEmpty = 8;   // undo with an empty trail buffer
Integer sbTrbFull = 9;    // bench: the trail buffer is full
Integer sbV2t = 10;       // value_to_tag on a value not known (kl0_count (8))
Integer sbTrap = 11;      // a trap entry, 6c05-6c0f

typedef struct {
  Bit#(32) cycle; Bit#(16) upc;
  Vector#(2, Maybe#(RdE)) reads;
  Vector#(8, Maybe#(PV)) wr;
  Vector#(4, Maybe#(RdE)) regw;
  Maybe#(Tuple2#(Bit#(32), PV)) memr;
  Maybe#(Tuple2#(Bit#(32), PV)) memw;
  CV cond; CCyc cc; Tdar tdar;
  Maybe#(Bit#(6)) mcf;
  Maybe#(Tuple2#(PFl, Bool)) flagw;
  Alf alf;
  Maybe#(Bit#(16)) push; Bool pop; Maybe#(Bit#(16)) next; Bool drop;
  Maybe#(Tuple2#(Bit#(6), PV)) sregw;     // a special register written
  Bit#(16) trb;                           // the trail buffer's depth after the word
  Bool left;                              // the flow reached an address that leaves the routine
  Stop stop;
} PRes deriving (Bits);

// --- E's inputs: every register as it stood before the word
typedef struct {
  Vector#(32, PV) r; Vector#(32, PV) w; Vector#(32, PV) a;
  Vector#(8, PV) wr;                      // XR 1, YR 2, MDR1 4, MDR2 5, MAR1 6, MAR2 7
  Vector#(64, PV) sreg;
  Vector#(NPsiFlags, Maybe#(Bool)) fl;
  PV ir; PV dpt;                          // the instruction and its second cell
  PV aluPrev;                             // the word before's ALU result (KNone: none)
  Maybe#(Bit#(6)) drPrev;                 // the special register the word before read into DR
  Bool miscPrev;                          // the word before was exec_misc_read (CCF 1d)
  Alf alf; Maybe#(Bool) alfOvf; CV alfCy; // the set_alf latch, its overflow and carry
  Mode mode;
} RegsV deriving (Bits);

// --- the microword register: the word as E reads it
typedef struct {
  Bit#(16) upc;
  MW x;                                   // after the rewrites below
  MW held;                                // the control store's
  Bool lcSusp;                            // MCF 17: '-- lc' and reset SUSPF (kl0_count (4))
  Bool misc;                              // exec_misc_read under chgPROC (r6)
} MIR deriving (Bits);

// phase 1's result: the S1 / S2 buses into the phase-2 registers
typedef struct {
  Stop stop;
  Vector#(2, Maybe#(RdE)) reads;
  Vector#(8, Maybe#(PV)) nw;
  Maybe#(PV) s1;
  Vector#(2, Maybe#(PV)) rfar;
  Maybe#(Bit#(6)) seed;                   // r8: a special register never written reads 0
} P1R deriving (Bits);

// what E asks of the memory box
typedef enum { XNone, XRead, XWrite, XWriteStack, XUnify, XUndo, XReset } XOp deriving (Bits, Eq);

// phase 2's result
typedef struct {
  Vector#(8, Maybe#(PV)) nw; Vector#(4, Maybe#(RdE)) regw;
  Maybe#(PV) as1s; Maybe#(AluSeen) seen; Bool r6w;
  Maybe#(Bit#(6)) mcf; Maybe#(Tuple2#(PFl, Bool)) flagw;
  Alf alfN; Maybe#(Bool) alfOvfN; CV alfCyN; PV alu;
  Maybe#(Tuple2#(Bit#(6), PV)) sregw;
  XOp op; WrIx mdr; Bit#(32) addr; PV data;
} P2R deriving (Bits);

// the sequencer's result
typedef struct {
  CV condN; CCyc ccN; Tdar tdarN;
  Maybe#(Bit#(16)) nxt; Bool push; Bool pop; Bool drop;
  Maybe#(PV) jrW;                         // load_jr
} P3R deriving (Bits);

function Vector#(2, Maybe#(t)) add2(Vector#(2, Maybe#(t)) l, Maybe#(t) e);
  if (isValid(e)) begin
    if (!isValid(l[0])) l[0] = e; else l[1] = e;
  end
  return l;
endfunction

function Bool unk(PV v) = v.k == KNone || v.k == KStale;

// JMPF 1: does the word end or return (EM bit 3 clear)?  Then its CNDF is a
// condition; in a jump it is the target's low bits (decision F6-5; EM1 2b, a
// set-up of unknown meaning, forms none)
function Bool condForms(MW x) =
  jk(x) != 1 || fJMP(x) == 9 || (fEM(x)[3] == 0 && !(fCND(x) == 7 && fEM1(x) == 'h2b));

// the flag CNDF 7 names by EM1 (pu.FLAG_CONDS)
function Maybe#(PFl) flagCond(Bit#(6) e) = case (e)
    'h10: tagged Valid pSw00;  'h11: tagged Valid pSw01;  'h12: tagged Valid pSw02;
    'h13: tagged Valid pCGCF;  'h14: tagged Valid pSUSPF; 'h15: tagged Valid pExsw00;
    'h19: tagged Valid pSlit;  'h1a: tagged Valid pPMPF;  'h1e: tagged Valid pMRP;
    'h1f: tagged Valid pCOL;   'h20: tagged Valid pInterrupt; 'h21: tagged Valid pInterruptAll;
    'h22: tagged Valid pTrcmd; 'h23: tagged Valid pCsbrk; default: tagged Invalid;
  endcase;
// chgPROC's r2: conditions with no source here, all false (kl0_chg.R2_CONDS)
function Bool r2Cond(Bit#(6) e) = case (e)
    'h0b, 'h0c, 'h0f, 'h18, 'h1b, 'h1c, 'h1d, 'h24, 'h25, 'h26, 'h27: True;
    default: False;
  endcase;

// rassy's special registers that can be read back (pu.SREG_READ_NAMES)
function Bool sregNamed(Bit#(6) n) =
  n == 8 || n == 9 || n == 'ha || n == 'hc || (n >= 'h10 && n <= 'h14) || (n >= 'h18 && n <= 'h22);

endpackage
