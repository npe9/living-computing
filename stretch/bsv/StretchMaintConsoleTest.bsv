// StretchMaintConsoleTest.bsv -- the 7101 maintenance console's built
// controls (StretchMaintConsole.bsv), driven the way R23-9713 says a CE
// drives them, on a real mkStretchCore.  fidelity_plan.md A12,
// docs/console.md §2.  Run by tests/run_maint_console_test.sh.
//
// EVERY PRESS IS OURS (a scripted CE).  The sequence:
//   1. pulse switches with Maintenance Mode off do nothing (p.19: F49
//      "supplies voltage to the pulse switches").
//   2. the panel keys' output under all nine set-up positions (p.24).
//   3. a three-instruction program STORED into storage with Store and
//      Consecutive Store (p.27), and a word stored into index storage.
//   4. Display and Consecutive Display (p.27): 1Y, X, 2Y, W.
//   5. Display of an internal address: no storage reference ("internal
//      storage addresses are not displayed", p.27).
//   6. Enter Instruction: the panel keys into 1Y, nothing else (p.27).
//   7. Start Clock runs the stored program (p.25); a Store while it runs
//      is refused (the INFERENCE in StretchMaintConsole.bsv); Stop Clock;
//      Display shows what the program stored.
// The instruction counter is set by the bench (core.setPC): R23-9713
// names no key that sets it (docs/console.md §2.7).
//
// THE PROGRAM, assembled by strap/strap_asm.py from
//         SLC, (8)100.0
//   START LVI, $1, 5.0
//         SX,  $1, 120
//         BEW, $
// gives word 64 = 0x00014301001E0310, word 65 = 0x0010500000000000,
// START = half-word 128.
//
// INJECTIONS, OBSERVED (each reverted by its exact inverse patch): see the
// table in tests/run_tests.sh above the run line.

package StretchMaintConsoleTest;

import StmtFSM::*;
import StretchTypes::*;
import StretchStorage::*;
import StretchCore::*;
import StretchMaintConsole::*;

(* synthesize *)
module mkMaintConsoleTb(Empty);
  StretchCore core <- mkStretchCore;
  StretchMaintConsole mc <- mkStretchMaintConsole(core);
  Reg#(Bit#(32)) fails <- mkReg(0);
  Reg#(Bit#(32)) n <- mkReg(0);

  function Action check(String label, Word64 got, Word64 want) =
    action
      if (got == want) $display("PASS %s = 0x%016h", label, got);
      else begin
        $display("FAIL %s = 0x%016h, expected 0x%016h", label, got, want);
        fails <= fails + 1;
      end
    endaction;

  Word64 keys = 64'h00000000FFFF0000;
  Word64 w64 = 64'h00014301001E0310;
  Word64 w65 = 64'h0010500000000000;
  Word64 x2v = 64'h0000500000000000;   // an index word, value 1.0 (OURS)

  Stmt seq_ = seq
    // 1. no maintenance mode: refused, nothing moves
    mc.setAddressKeys(64);
    mc.pressDisplay();
    check("no_maint_mode_refused", zeroExtend(mc.refusedPresses()), 1);
    check("no_maint_mode_w_unchanged", zeroExtend(mc.regW()), 0);
    mc.setMaintenanceMode(True);

    // 2. p.24's table
    mc.setPanelKeys(keys);
    mc.setPanelKeySetup(SetupUp, SetupUp);
    check("setup_up_up_zeros", mc.panelKeys(), 0);
    mc.setPanelKeySetup(SetupUp, SetupNormal);
    check("setup_up_normal_no_effect", mc.panelKeys(), keys);
    mc.setPanelKeySetup(SetupUp, SetupDown);
    check("setup_up_down_or_1010", mc.panelKeys(), keys | 64'hAAAAAAAAAAAAAAAA);
    mc.setPanelKeySetup(SetupNormal, SetupUp);
    check("setup_normal_up_no_effect", mc.panelKeys(), keys);
    mc.setPanelKeySetup(SetupNormal, SetupNormal);
    check("setup_normal_normal_no_effect", mc.panelKeys(), keys);
    mc.setPanelKeySetup(SetupNormal, SetupDown);
    check("setup_normal_down_or_1010", mc.panelKeys(), keys | 64'hAAAAAAAAAAAAAAAA);
    mc.setPanelKeySetup(SetupDown, SetupUp);
    check("setup_down_up_or_0101", mc.panelKeys(), keys | 64'h5555555555555555);
    mc.setPanelKeySetup(SetupDown, SetupNormal);
    check("setup_down_normal_or_0101", mc.panelKeys(), keys | 64'h5555555555555555);
    mc.setPanelKeySetup(SetupDown, SetupDown);
    check("setup_down_down_ones", mc.panelKeys(), '1);
    mc.setPanelKeySetup(SetupNormal, SetupNormal);

    // 3. store the program, and an index word
    mc.setAddressKeys(64);
    mc.setPanelKeys(w64);
    mc.pressStore();
    mc.setPanelKeys(w65);
    mc.pressConsecutiveStore();
    check("consec_store_w_advanced", zeroExtend(mc.regW()), 65);
    check("store_x_is_panel_keys", mc.regX(), w65);
    mc.setAddressKeys(18);              // index storage, X2
    mc.setPanelKeys(x2v);
    mc.pressStore();

    // 3b. Store into internal storage (word 15, the transit register,
    // Ref. Man. p.34): p.27 "for internal storage ... into the desired
    // register".  The console cannot display it (p.27), so the bench
    // reads it back through the storage interface itself.
    mc.setAddressKeys(15);
    mc.setPanelKeys(64'h0F0E0D0C0B0A0908);
    mc.pressStore();
    core.mem.readWordReq(15);
    action
      let v <- core.mem.readWordResp();
      check("store_internal_transit", v, 64'h0F0E0D0C0B0A0908);
    endaction
    mc.setPanelKeys(x2v);              // X holds the index word again for 4.
    mc.setAddressKeys(18);
    mc.pressStore();

    // 4. display, consecutive display
    mc.setAddressKeys(64);
    mc.pressDisplay();
    await(!mc.busy());
    check("display_1y", mc.reg1Y(), w64);
    check("display_x", mc.regX(), w64);
    check("display_2y_old_x", mc.reg2Y(), x2v);
    check("display_w", zeroExtend(mc.regW()), 64);
    mc.pressConsecutiveDisplay();
    await(!mc.busy());
    check("consec_display_1y", mc.reg1Y(), w65);
    check("consec_display_2y", mc.reg2Y(), w64);
    check("consec_display_w", zeroExtend(mc.regW()), 65);
    mc.setAddressKeys(18);
    mc.pressDisplay();
    await(!mc.busy());
    check("display_index_storage_x2", mc.regX(), x2v);

    // 5. an internal address is not displayed
    mc.setAddressKeys(5);
    mc.pressDisplay();
    check("internal_not_displayed_x", mc.regX(), x2v);
    check("internal_not_displayed_busy", mc.busy() ? 1 : 0, 0);
    check("internal_w_loaded", zeroExtend(mc.regW()), 5);

    // 6. enter instruction
    mc.setPanelKeys(64'h1234000000005678);
    mc.pressEnterInstruction();
    check("enter_instruction_1y", mc.reg1Y(), 64'h1234000000005678);
    check("enter_instruction_x_untouched", mc.regX(), x2v);

    // 7. run it
    core.setPC(128);
    mc.pressStartClock();
    action
      mc.setAddressKeys(200);
      mc.pressStore();                  // refused: the clock is running
    endaction
    check("store_refused_while_running", zeroExtend(mc.refusedPresses()), 2);
    await(core.halted());
    mc.pressStopClock();
    mc.setAddressKeys(120);
    mc.pressDisplay();
    await(!mc.busy());
    // SX stores the whole index word: X1 was zero, LVI set its value to
    // 5.0 (bit address 320 = 0x000140) in the value field, bits 0-23
    // (pocket card).
    check("program_result_displayed", mc.regX(), 64'h0001400000000000);

    action
      if (fails == 0) $display("ALL TESTS PASSED");
      else $display("%0d TEST(S) FAILED", fails);
      $finish(0);
    endaction
  endseq;

  mkAutoFSM(seq_);

  rule watchdog;
    n <= n + 1;
    if (n == 200000) begin
      $display("FAIL watchdog: the sequence did not finish");
      $finish(1);
    end
  endrule
endmodule

endpackage
