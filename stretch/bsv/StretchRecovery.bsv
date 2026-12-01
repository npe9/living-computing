// StretchRecovery.bsv
//
// RECOVERY BY LEVELS (fidelity_plan.md A9 part (a), 2026-11-30;
// idiomatic-Bluespec rewrite, microarchitecture_plan.md §1c).
//
// THE PAGES.  Perf. Char. Vol. 1 printed p.3-22 (PDF 40): each I-box
// instruction's look-ahead level "may be an index recovery level
// containing the old contents of an index register to enable the
// restoration in case of unexpected interruptions"; printed p.3-23 (PDF
// 41), a wrong-way branch: the I-box's advance is undone; printed p.3-24
// (PDF 42): "All changes in the index registers and/or index indicators
// due to the advance processing by the I-box must now be undone ... The
// interruption action is quite similar to branch recovery".  Blosk
// (TR00.722) p.33 and Buchholz §15.6 (printed pp.246-247, PDF 271-272):
// for each level "for which the instruction unit has previously
// modified an index word" the old contents are stored back from the
// pseudo-store level.
//
// WHAT THE MODEL HAD.  Until A9 the core kept, per look-ahead slot, a
// SNAPSHOT RECORD of all sixteen index words and the indicator word as
// they stood at the level's load (StretchCore's IxRecov / ixRec), and a
// recovery wrote the whole record back.  Same architectural effect as the
// levels, but not what the machine holds.
//
// WHAT IT HAS NOW.  A sequence of RECOVERY LEVELS (RecLevel): each holds
// the OLD contents of what changed -- at most two index words and the
// index indicators -- and nothing else.  A look-ahead level remembers
// only its POSITION in that sequence at its load (LevelMark.pos, plus the
// three 8-bit counts the core already kept: I-box starts, I-box stores,
// foreign indicator rises).  Recovery for a level stores back, for each
// index word, the old contents held by the OLDEST recovery level after
// the level's position (the walk back from the youngest, as the
// arithmetic-bus counter housecleans level by level, ends there), and
// the same for the index indicators.  No sixteen-word record exists.
//
// >>> STRUCTURE ONLY, BEHAVIOUR-PRESERVING. <<<  Part (a) gives back
// exactly what the snapshot record gave back, so every clock is what it
// was (every HALTREPORT_ALL line of the suite identical, in order, to
// master b1daf5a8's: fidelity_plan.md §A9 records the run).  To do that
// it keeps the snapshot's semantics, not yet the pages':
//   * EVERY writer of the index words and index indicators loads a
//     recovery level, not only the I-box's advance: an E-box level's own
//     write (kept by the core's keepX / ownInd, as before), and an OLDER
//     level's write landing after a younger level's load (which the
//     snapshot undid and so this does too; whether the machine does is
//     a part (b) question, recorded in §A9).
//   * The index words are read ONE CLOCK LATE: rl_rec_journal compares
//     them (and the indicators) with what it saw last clock (`seen`), so
//     the recovery level for a clock's writes is loaded in the next
//     clock.  That clock's levels are handed to readers on a wire
//     (`pend`) so a load or a recovery in that clock sees them as
//     already loaded -- the position and the old contents are exactly
//     the snapshot's.  `seen` is the journal's view of the index file,
//     one copy, not a per-level record; the machine's I-box hands the
//     old word to the level from the index read it makes anyway (Blosk
//     p.11, the destructive read), which the model does not have as a
//     separate step (A8's part (b)).
//   * The recovery's own restore is not loaded as a level (`undoReq`):
//     every level younger than the one recovered has been housecleaned,
//     and an older position finds its own oldest level before it.
//   * NOT the occupancy.  The levels are not look-ahead levels here: they
//     take no slot and hold nothing up (docs/NEXT.md "AN INTERRUPTION
//     RAISED BY A LEVEL" item 6; Table A-2's IX-Rec levels).  So their
//     number is not bounded by four: the model keeps the last RecDepth,
//     and a recovery reaching past them, or across a clock that changed
//     more than two index words (only a recovery's own restore does),
//     FAILS LOUD rather than give back a wrong word.
//
// The module is flattened into mkStretchCore (it takes the storage as an
// argument, as the A8 stages do).  Its state is ConfigReg so that the
// readers (rl_prepare's load, the two recovery rules) are free to sit
// after rl_rec_journal in the clock, which they must to read `pend`.

package StretchRecovery;

import Vector::*;
import ConfigReg::*;
import StretchTypes::*;
import StretchStorage::*;
import StretchIBox::*;     // indexIndMask

// The recovery levels the model keeps (MEASURED high-water mark: see
// fidelity_plan.md §A9).
typedef 32 RecDepth;

// One recovery level: the old contents of what changed in one clock.
typedef struct {
  Maybe#(Tuple2#(Bit#(4), Word64)) a;    // an index word and its old contents
  Maybe#(Tuple2#(Bit#(4), Word64)) b;    // a second one in the same clock
  Maybe#(Word64)                   ind;  // the old index indicators (indexIndMask bits)
  Bool                             lost; // more than two index words changed
} RecLevel deriving (Bits, Eq);

// What a look-ahead level remembers at its load.
typedef struct {
  Bit#(16) pos;   // recovery levels loaded before it
  Bit#(8)  adv;   // advSeq at the load: I-box instructions started so far
  Bit#(8)  sto;   // storeSeq at the load: I-box STORES started so far
  Bit#(8)  oth;   // otherSeq at the load: non-index indicator rises NOT
                  // at a level's completion so far
} LevelMark deriving (Bits, Eq);

// What a recovery stores back: the old contents of each index word changed
// since the position (Invalid: unchanged since), and the old index
// indicators (Invalid: unchanged since).
typedef struct {
  Vector#(16, Maybe#(Word64)) x;
  Maybe#(Word64)              ind;
  Bool                        lost;  // a level it needs is gone: FAIL LOUD
} RecUndo deriving (Bits);

interface RecoveryLevels;
  // The position a level loaded in this clock takes.
  method Bit#(16)  pos;
  method Action    setMark(Bit#(2) slot, LevelMark m);
  method LevelMark mark(Bit#(2) slot);
  // What to store back for a level loaded at position p.
  method RecUndo   since(Bit#(16) p);
  // The recovery's own restore was made in this clock (not a level).
  method Action    restored;
endinterface

module mkRecoveryLevels #(StretchStorage st) (RecoveryLevels);
  Integer depth = valueOf(RecDepth);
  Vector#(RecDepth, Reg#(RecLevel)) lv   <- replicateM(mkConfigReg(unpack(0)));
  Reg#(Bit#(16))                    cnt  <- mkConfigReg(0);   // levels loaded so far
  Reg#(Vector#(16, Word64))         seen <- mkConfigReg(replicate(0));
  Reg#(Word64)                      seenInd <- mkConfigReg(0);
  Reg#(Bit#(8))                     undoReq  <- mkConfigReg(0);
  Reg#(Bit#(8))                     undoSeen <- mkConfigReg(0);
  Vector#(4, Reg#(LevelMark))       marks <- replicateM(mkReg(LevelMark{pos: 0, adv: 0, sto: 0, oth: 0}));
  // The level loaded in this clock, for the readers after the journal.
  Wire#(Maybe#(RecLevel))           pend <- mkDWire(tagged Invalid);

  // THE JOURNAL: what changed in the last clock becomes a recovery level.
  (* fire_when_enabled, no_implicit_conditions *)
  rule rl_rec_journal;
    Vector#(16, Word64) x = st.snapshotIndex();
    Word64 ind = st.readIndicators() & indexIndMask;
    // The changed words, lowest first (at most two in a clock but a
    // recovery's own restore, which is not loaded: undoReq below).
    Bit#(16) chg = 0;
    for (Integer j = 0; j < 16; j = j + 1) chg[j] = pack(x[j] != seen[j]);
    Bit#(16) chg2 = chg & (chg - 1);
    Bit#(16) chg3 = chg2 & (chg2 - 1);
    Bit#(4) i1 = truncate(pack(countZerosLSB(chg)));
    Bit#(4) i2 = truncate(pack(countZerosLSB(chg2)));
    RecLevel e = RecLevel{a: (chg != 0) ? tagged Valid tuple2(i1, seen[i1]) : tagged Invalid,
                          b: (chg2 != 0) ? tagged Valid tuple2(i2, seen[i2]) : tagged Invalid,
                          ind: tagged Invalid, lost: chg3 != 0};
    if (ind != seenInd) e.ind = tagged Valid seenInd;
    Bool any = isValid(e.a) || isValid(e.ind);
    if (undoReq != undoSeen)
      undoSeen <= undoReq;          // the recovery's own restore
    else if (any) begin
      Bit#(TLog#(RecDepth)) slot = truncate(cnt);
      lv[slot] <= e;
      cnt <= cnt + 1;
      pend <= tagged Valid e;
    end
    seen <= x;
    seenInd <= ind;
  endrule

  method Bit#(16) pos = cnt + (isValid(pend) ? 1 : 0);

  method Action setMark(Bit#(2) slot, LevelMark m);
    marks[slot] <= m;
  endmethod
  method LevelMark mark(Bit#(2) slot) = marks[slot];

  method RecUndo since(Bit#(16) p);
    // Walk from the youngest level back to position p: the last one met
    // for a word (the oldest) gives its contents at the load.
    Bit#(16) total = cnt + (isValid(pend) ? 1 : 0);
    Bit#(16) n = total - p;           // levels loaded after the position
    // The levels, youngest first: k = 0 this clock's (pend), k >= 1 the
    // stored one at cnt - k.  in[k]: loaded after the position.
    Vector#(TAdd#(RecDepth, 1), RecLevel) e = newVector;
    Vector#(TAdd#(RecDepth, 1), Bool)     in = newVector;
    Bit#(16) pp = isValid(pend) ? 1 : 0;
    e[0] = fromMaybe(?, pend);
    in[0] = isValid(pend) && n != 0;
    for (Integer k = 1; k <= depth; k = k + 1) begin
      Bit#(TLog#(RecDepth)) ix = truncate(cnt - fromInteger(k));
      e[k] = lv[ix];
      in[k] = fromInteger(k - 1) + pp < n;
    end
    RecUndo u = RecUndo{x: replicate(tagged Invalid), ind: tagged Invalid,
                        lost: n > fromInteger(depth)};
    for (Integer k = 0; k <= depth; k = k + 1)
      if (in[k] && e[k].lost) u.lost = True;
    // For each word the OLDEST level after the position that holds it:
    // the walk back from the youngest ends there.  This is the machine's
    // NULLIFY rule: the SCC writes the housecleaned pseudo-stores back
    // oldest first, and each "NULLIFY[S] ANY OTHER STORE LEVELS THAT ARE
    // ADDRESSED TO THIS SAME IX ADDRESS BY SETTING OP BIT 0" (R23-9732 Fig
    // 3.2.27, PDF 119, 35.31.03.1), so the oldest old contents stay.
    // Pinned by decks/int_recovery_index_stores.strap case 7 (one word
    // changed twice ahead).
    for (Integer j = 0; j < 16; j = j + 1) begin
      Maybe#(Word64) w = tagged Invalid;
      for (Integer k = 0; k <= depth; k = k + 1) begin
        if (in[k] &&& e[k].a matches tagged Valid {.ja, .va} &&& ja == fromInteger(j)) w = tagged Valid va;
        if (in[k] &&& e[k].b matches tagged Valid {.jb, .vb} &&& jb == fromInteger(j)) w = tagged Valid vb;
      end
      u.x[j] = w;
    end
    Maybe#(Word64) wi = tagged Invalid;
    for (Integer k = 0; k <= depth; k = k + 1)
      if (in[k] &&& e[k].ind matches tagged Valid .vi) wi = tagged Valid vi;
    u.ind = wi;
    return u;
  endmethod

  method Action restored;
    undoReq <= undoReq + 1;
  endmethod
endmodule

endpackage
