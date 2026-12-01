// StretchMaintConsole.bsv -- the IBM 7101 CPU MAINTENANCE CONSOLE's manual
// controls, as far as R23-9713 specifies them and as far as they reach
// the machine without going through the instruction unit or look-ahead.
// fidelity_plan.md A12; docs/console.md §2 (every control, built or not,
// with its page).  Source: R23-9713, "7101 Maintenance Console", CE Manual
// of Instruction, 1961 (docs/R23-9713_7101_Maint_Console_1961.pdf; printed
// page = PDF page), pp.19, 23-28 read first-hand at 170 dpi.
//
// A SEPARATE MODULE OUTSIDE THE CORE, and that is the manual's own
// arrangement: printed p.14 (index), "the console uses only non-logic
// circuits, such as indicator drivers, lights, and switches"; printed
// p.19, the panel keys' "outputs ... are gated to the storage out-bus by
// AND circuits located in a storage bus frame", the address keys' "into
// register W by AND circuits located in the instruction unit frame".  So
// the console is switches wired to the CPU's existing paths, and here it
// is a module that drives the core's existing interfaces: the storage
// interface (`core.mem`) for display and store, the run latch
// (`core.start` / `core.stop`) for the clock.
// Nothing inside mkStretchCore changed for it.
//
// WHAT IS BUILT (each press is a testbench input -- OURS, the CE):
//   panel keys D29-D60/B29-B60 and the set-up switches F65/F66 (p.19,
//     p.24's nine-row table); address keys F31-F48 (p.19); Maintenance
//     Mode F49, which "supplies voltage to the pulse switches" (p.19), so
//     no pulse switch here does anything with it off;
//   Display A18, Consecutive Display A20, Store A22, Consecutive Store
//     A24, Enter Instruction A26 (p.27), with registers W, 1Y, 2Y and X;
//   Start Clock D20 and Stop Clock D22 (p.25), the core's run latch.
// Initial Program Load A14 is NOT a method here: p.26 says it produces
// "the same results" as the 7152's, which is StretchCore.iplStart, and
// the MCP boot benches already drive that.
// WHAT IS NOT, and why: docs/console.md §2-§3 and fidelity_plan.md A12.
//
// THE REGISTERS ARE THE CONSOLE'S VIEW, NOT THE I-BOX'S.  1Y, 2Y, X and W
// are instruction-unit registers on the real machine (p.27); the model's
// I-box has no registers by those names, so this module keeps its own
// copies of what p.27 says they hold after each manual operation.  They
// are what a CE would read off panel 3, and nothing in the core reads
// them.  1Y "contains the original word from core storage with its ECC
// bits": the check bits are not shown (the storage interface returns the
// corrected word; NOT BUILT), so 1Y and X show the same data.
//
// TIMING: R23-9713 gives none for display or store.  Each is one storage
// request through `core.mem`, taking what the storage model takes, with
// the clock stopped.  THE CLOCK-STOPPED INTERLOCK IS AN INFERENCE:
// p.25's Program Halt exists "to stop the program ... and allow manual
// intervention", and p.26-27 put the other manual operations after a
// stop; no page says display or store is refused while running.  Here a
// press while the clock runs is ignored and counted (`refusedPresses`),
// because a manual storage request racing the running core's own would
// be a model artifact, not a 7030 behaviour.

package StretchMaintConsole;

import StretchTypes::*;
import StretchStorage::*;
import StretchCore::*;

// A three-position set-up switch, p.24: "Both switches (01 and 10) have
// three set positions -- up, down, normal."
typedef enum { SetupUp, SetupNormal, SetupDown } SetupPos deriving (Bits, Eq, FShow);

// The 1010... pattern "starting with the panel key zero" (p.24): IBM bit
// 0 is the Bluespec MSB, so key 0 = bit 63.
Word64 pattern10 = 64'hAAAAAAAAAAAAAAAA;
Word64 pattern01 = 64'h5555555555555555;

// p.24's table, exactly (Switch 01, Switch 10, Action):
//   up up: zeros;  down down: ones;
//   01 down with 10 up or normal: OR with 0101;
//   10 down with 01 up or normal: OR with 1010;
//   every other combination: "No effect."
function Word64 panelKeyOutput(Word64 keys, SetupPos s01, SetupPos s10);
  if (s01 == SetupUp && s10 == SetupUp)         return 0;
  else if (s01 == SetupDown && s10 == SetupDown) return '1;
  else if (s01 == SetupDown)                     return keys | pattern01;
  else if (s10 == SetupDown)                     return keys | pattern10;
  else                                           return keys;
endfunction

interface StretchMaintConsole;
  // Level switches and keys (telephone type, p.16/p.19): they hold a level.
  method Action setPanelKeys(Word64 keys);
  method Action setPanelKeySetup(SetupPos s01, SetupPos s10);
  method Action setAddressKeys(WordAddr a);
  method Action setMaintenanceMode(Bool on);
  // Pulse switches (p.25-27): one press, one pulse.
  method Action pressDisplay();            // A18
  method Action pressConsecutiveDisplay(); // A20
  method Action pressStore();              // A22
  method Action pressConsecutiveStore();   // A24
  method Action pressEnterInstruction();   // A26
  method Action pressStartClock();         // D20
  method Action pressStopClock();          // D22
  // What panel 3 shows.
  method Word64 reg1Y();
  method Word64 reg2Y();
  method Word64 regX();
  method WordAddr regW();
  method Word64 panelKeys();     // the panel keys' output lines (p.24)
  method Bool busy();            // a display/store is in progress
  method Bit#(16) refusedPresses();
endinterface

module mkStretchMaintConsole#(StretchCore core)(StretchMaintConsole);
  Reg#(Word64)   keys     <- mkReg(0);
  Reg#(SetupPos) set01    <- mkReg(SetupNormal);
  Reg#(SetupPos) set10    <- mkReg(SetupNormal);
  Reg#(WordAddr) addrKeys <- mkReg(0);
  Reg#(Bool)     maint    <- mkReg(False);
  Reg#(Word64)   y1       <- mkReg(0);
  Reg#(Word64)   y2       <- mkReg(0);
  Reg#(Word64)   x        <- mkReg(0);
  Reg#(WordAddr) w        <- mkReg(0);
  Reg#(Bool)     clockOn  <- mkReg(False);   // what Start/Stop Clock last did
  Reg#(Bool)     waitResp <- mkReg(False);   // a display's storage read is out
  Reg#(Bit#(16)) refused  <- mkReg(0);

  Word64 pk = panelKeyOutput(keys, set01, set10);

  // "internal storage addresses are not displayed since they have
  // individual indicators on the console panel" (p.27): words 0-15.
  // Index storage, words 16-31, "are displayed in a similar manner".
  function Bool internalAddr(WordAddr a) = (a < 16);

  // A manual storage operation may start: maintenance mode on (p.19), the
  // clock stopped (the INFERENCE in the header), nothing in progress.
  Bool canManual = maint && !clockOn && !waitResp;

  function Action display(WordAddr a, Bool consecutive);
    action
      if (!canManual) refused <= refused + 1;
      else begin
        w <= a;
        // p.27: "The previous contents of register X have entered register
        // 2Y" (display); for consecutive display "the contents of register
        // X is gated into register 2Y before the new word is received".
        y2 <= x;
        if (!internalAddr(a)) begin
          core.mem.readWordReq(a);
          waitResp <= True;
        end
      end
    endaction
  endfunction

  function Action store(WordAddr a);
    action
      if (!canManual || !core.mem.writeReady()) refused <= refused + 1;
      else begin
        // p.27: "The contents of the panel switches ... are gated to the
        // storage-out bus, into register 1Y, through the I checker, and
        // into register X"; then to index storage, or through look-ahead
        // to the storage-in bus, or for internal storage "with VFL parity,
        // into the desired register".  The storage interface's writeWord
        // is that last step for all three: it dispatches words 0-31 to the
        // internal registers and index storage itself.
        w <= a;
        y1 <= pk;
        x <= pk;
        core.mem.writeWord(a, pk);
      end
    endaction
  endfunction

  rule rl_display_resp (waitResp && core.mem.responseReady());
    let v <- core.mem.readWordResp();
    // p.27: "register 1Y contains the original word from core storage
    // with its ECC bits, while register X contains the corrected word".
    y1 <= v;
    x <= v;
    waitResp <= False;
  endrule

  method Action setPanelKeys(Word64 k);
    keys <= k;
  endmethod
  method Action setPanelKeySetup(SetupPos s01, SetupPos s10);
    set01 <= s01; set10 <= s10;
  endmethod
  method Action setAddressKeys(WordAddr a);
    addrKeys <= a;
  endmethod
  method Action setMaintenanceMode(Bool on);
    maint <= on;
  endmethod

  method Action pressDisplay();
    display(addrKeys, False);
  endmethod
  method Action pressConsecutiveDisplay();
    // "the contents of register W is increased by 1" (p.27)
    display(w + 1, True);
  endmethod
  method Action pressStore();
    store(addrKeys);
  endmethod
  method Action pressConsecutiveStore();
    // "obtained by increasing the contents of register W [and] by 1"
    store(w + 1);
  endmethod
  method Action pressEnterInstruction();
    // p.27: "The contents of the panel switches are set into register 1Y
    // with instruction unit parity.  No other action is produced by this
    // switch."  (Executing it needs Single Operation: NOT BUILT.)
    if (!maint) refused <= refused + 1;
    else y1 <= pk;
  endmethod
  method Action pressStartClock();
    // p.25: "allows controlled clock pulses to be distributed to the CPU."
    if (!maint || waitResp) refused <= refused + 1;
    else begin core.start(); clockOn <= True; end
  endmethod
  method Action pressStopClock();
    // p.25: "stops distribution of the controlled clock pulses."
    if (!maint) refused <= refused + 1;
    else begin core.stop(); clockOn <= False; end
  endmethod
  method Word64 reg1Y() = y1;
  method Word64 reg2Y() = y2;
  method Word64 regX() = x;
  method WordAddr regW() = w;
  method Word64 panelKeys() = pk;
  method Bool busy() = waitResp;
  method Bit#(16) refusedPresses() = refused;
endmodule

endpackage
