// StretchIO.bsv
//
// A simulated Input-Output subsystem for the IBM 7030, standing in for
// the real "IBM 7619 Exchange" (Reference Manual pp.104-127) and the
// external units it connects (pp.129-149; the "External Units" chapter
// -- unlike at this file's previous revision, now read for the tape
// unit's standard and tape-specific CONTROL function codes, p.129-132;
// see the "CONTROL FUNCTIONS" section below for exactly what subset of
// that chapter this implements).
//
// SCOPE -- read before extending or relying on this file.
//
// TIMING: real Exchange channels transfer one byte at a time,
// asynchronously with CPU execution -- "the computer program can
// proceed with processing while a read or write operation continues"
// (p.104). This model instead completes an entire block transfer
// SYNCHRONOUSLY, one WORD per core clock, with no other
// instruction executing until the transfer drains (see
// StretchCore.bsv's `ioPending` FSM). Consequence: any program that
// depends on genuine CPU/IO overlap, or on a Channel Signal (CS)
// interrupt firing mid-transfer while other code runs, is out of
// scope -- the whole interrupt system is out of scope anyway (see
// bsv/README.md "Scope"). Busy-wait polling idioms that check EOP
// after issuing an operation still behave correctly, just without the
// wait actually taking wall-clock time.
//
// DEVICES: four simulated devices, fixed at elaboration time, each
// covering only as much of the External Units chapter as this
// implementation has actually read and modeled:
//   channel 32 (chanReader):  a read-only card-reader stand-in.
//   channel 33 (chanPrinter): a write-only printer stand-in.
//   channel 34 (chanTape):    a read/write tape-drive stand-in.
//   channel  0 (chanDisk):    an IBM 7612 synchronizer and 353 disk
//                             storage -- NOT on the Exchange at all
//                             (Reference Manual printed p.157;
//                             docs/disk_subsystem.md §1), with its
//                             own arc-addressed geometry, its own
//                             LOCATE, and three quarters of the
//                             control word discarded.  See chanDisk
//                             below for why the number is 0 and what
//                             that cost.
// Reader and printer are backed by a fixed-size Vector of words
// (DeviceWords) that the testbench pre-loads (reader) or inspects
// after the run (printer) -- see tests/gen_tb.py. The tape is backed
// by its own, deliberately SMALLER Vector (TapeWords -- see below) and
// additionally carries a position register that PERSISTS across
// instructions, unlike the reader/printer's devIdx which always
// restarts at 0 -- see "TAPE POSITION" below. All device storage is a
// deliberate departure from real file I/O: bsc's $fopen/$fgetc are
// Actions, so a block transfer would unroll into a statically-sequenced
// chain of file accesses fighting the same one-write-per-rule
// constraint everything else in this codebase works around;
// pre-loading through the existing "one write per phase, sequenced by
// an explicit phase register" pattern (gen_tb.py's `load` rule for
// program words) reuses a proven mechanism instead of inventing a
// second one. Real file I/O, if ever wanted, is a later convenience
// layered on top of this, not a prerequisite for it.
//
// DEVICE GENERALIZATION: `DeviceKind` and `kindOf` below replace what
// was, at the two-device revision of this file, a pair of hardcoded
// `isReader`/`isPrinter` predicates -- that shape does not survive a
// third device, let alone a microcontroller port someday needing a
// fourth or fifth. Adding a device now means: one more `DeviceKind`
// tag, one more arm in `kindOf`, one more storage Vector/position
// register, one more arm in readChanCW/writeChanCW's dispatch -- not a
// new boolean threaded through every call site.
//
// INSTRUCTIONS: RD, W, CCW, REL, and CTL (and their SEOP variants) are
// implemented, CTL only against the tape channel (see "CONTROL
// FUNCTIONS" below) -- CTL issued to the reader or printer still
// decodes to Operation Code Invalid, since this implementation has not
// modeled any reader/printer control function (reserved light, check
// light, ECC mode -- p.129-130 -- none of which have an observable
// effect on this model's storage-level abstraction anyway). LOC is NOT
// implemented: the manual's addressing model has LOCATE select one of
// up to eight tape units accommodated by a single tape control on a
// channel (p.133), but this model puts exactly one tape unit directly
// on its own channel, the same direct-addressing shape as the reader
// and printer -- sidestepping the channel-to-control-to-unit hierarchy
// LOCATE exists to navigate. That's an explicit, documented
// simplification (the user's own stated tolerance: "it's okay if they
// are intended to work in a simulated environment"), not a case of
// LOCATE's semantics being unread -- see p.110-111, p.133 for what a
// multi-unit LOCATE would need if ever added.  [Overtaken: LOCATE
// selects a unit and its ready bit (2026-11-19), and in a host build
// each unit may have its own reel and position (2026-12-04, "THE
// REELS" in mkStretchIO).]
// Chaining and multiple-block operation are also NOT implemented: a
// transfer is always a single block against a device's own fixed
// image, and the chain/multiple flags are captured in the control word
// (readable via CCW) but the transfer FSM in StretchCore ignores them.
// SKIP (p.107) IS honored, on READ only (the manual: "on writing, the
// flag is meaningless and is ignored") -- a skip-flagged READ still
// advances the device's read cursor and the memory address each cycle,
// but does not write core storage for that word. A count that would
// run the transfer past a device's capacity (DeviceWords for reader/
// printer, TapeWords for tape) ends the block early with End Exception
// (EE) + End of Operation (EOP), matching "the unit runs out of
// material" (p.121) -- this is implemented, not just documented, since
// it costs nothing extra given the FSM already tracks a device index.
//
// CARD FEED, added 2026-10-18, and it is the same argument as TAPE
// POSITION below applied to the one other device it is true of.
//
// A CARD READER FEEDS.  The 7503 pulls a card from the hopper, reads
// it, and stacks it; the next READ gets the NEXT card.  Until this
// register existed every RD restarted the reader at device index 0,
// so the machine read the same card forever -- which makes it a
// 32-word read-only buffer, not a card reader.
//
// MEASURED, not reasoned about.  decks/card_reader.strap
// reads two cards and checks them separately, precisely because a
// reader that returned the same card twice would pass a one-card
// test; before this, card 2 came back bit-for-bit as card 1.
//
// THE PRINTER IS DELIBERATELY NOT GIVEN ONE.  A 1403-2 does advance
// its paper, but a line is a RECORD preceded by a carriage control
// field (docs/exchange_and_io.md 3.6) and this model has no record
// structure for the printer at all -- giving it a bare position
// would model line advance without modelling what a line IS.  The
// reader needs no record structure for the feed to be right, because
// a card IS its fixed 15 words.
//
// Hopper-empty is the End Exception the FSM already raises when
// devIdx reaches capacity, which is also what the real unit does:
// R23-9702 printed p.28's Figure 4.5-1 puts hopper-empty and
// stacker-full on the single End Exception line.
//
// TAPE POSITION: unlike the printer, where every W starts over at
// device index 0 (StretchExecute.bsv's IoOp case sets `devIdx: 0`
// for it), a real tape's read/write head stays
// wherever the last operation left it -- "operation of Tape under
// Computer Control" (p.133) describes reading, writing, spacing, and
// backspacing as all acting relative to the tape's current position,
// not an instruction-local index. This is the one property that makes
// a tape a tape and not a third card reader with a different channel
// number: two successive READs must return successive data, not the
// same block twice. Modeled here as a persistent `tapePos` register
// (StretchExecute.bsv seeds a new transfer's devIdx from it instead of
// 0; StretchCore's FSM writes it back after every word moved) which
// CONTROL REWIND resets to 0 and CONTROL BACKSPACE BLOCK decrements by
// one -- see below. `tapePos` is intentionally ONE BIT WIDER than
// `TapeIndex` (`TapePos = Bit#(TLog#(TapeWords)+1)`), the same "room
// for one past the end" idiom `IoXfer.devIdx` already uses relative to
// `DeviceIndex`, so a fully-drained tape (position == TapeWords) is
// representable without wraparound and is caught by the very next
// RD/W's End Exception check on its first FSM cycle, before any data
// moves.
//
// TapeWords IS DELIBERATELY SMALL (16, vs. DeviceWords' 32): this is
// the first device where "the unit runs out of material" is meant to
// be something a test program can actually reach with an ordinary
// count, not just a theoretical code path -- see
// decks/io_tape.strap's End Exception check.
//
// CONTROL FUNCTIONS: the External Units chapter's CONTROL instruction
// format (p.111: "a selection address (LOCATE), control information
// which is decoded by the external unit (CONTROL)") puts a raw
// function code in the right effective address field -- NOT a
// core-storage word address the way RD/W/CCW's right effective address
// is. strap_asm.py's IO_OP branch accordingly does NOT apply the >>6
// word-address conversion to CTL/LOC's second field (see its own
// comment) -- a genuinely different case from RD/W/CCW's "A", caught
// only once CTL had a real behavior to test against. Of the tape
// control functions the manual lists (p.132), this implementation
// executes exactly two, both chosen because they're the minimum needed
// to demonstrate tape position actually being a persistent, mutable
// register rather than a documentation-only field:
//   octal 136 (REWIND) / 137 (REWIND AND UNLOAD): both reset tapePos
//     to 0 and give EOP at once (p.132: "as soon as the operation is
//     initiated at the unit").  Since 2026-12-26 the unit is then not
//     ready until the rewind ends with a channel signal (136), or until
//     the operator readies it (137): tapeRewind, tapeClock below.
//   octal 176 (BACKSPACE BLOCK): decrements tapePos by one, UNLESS
//     tapePos is already 0 (the load point), in which case the
//     instruction is "terminated with an exchange-program-check
//     indication" per p.136 ("Beginning and End of Tape") -- position
//     is left at 0, not wrapped or made negative.
// [Since overtaken: SPACE FILE (077), WRITE TAPE MARK (117, 2026-11-19)
// and the state-setting codes 016/036/037/056/057/156/157 (accepted
// with EOP, state not modelled, 2026-11-19) are executed; see
// StretchExecute's tape CTL case.  The paragraph below is the original
// record.]
// Every other tape control code the manual documents -- SPACE BLOCK/
// FILE, WRITE TAPE MARK, BACKSPACE FILE, the density/ECC/parity/light
// functions (p.130, p.132) -- decodes to Operation Code Invalid here.
// SPACE FILE/BACKSPACE FILE/WRITE TAPE MARK need a tape-mark concept
// this word-addressed model doesn't have (p.134-135: a tape mark is a
// distinguished single-byte block, and this model has no notion of
// byte-granular blocks at all, only fixed word positions); the
// density/ECC/parity/light functions have no observable effect on a
// model that already treats every word as a flat 64 bits with no
// framing, parity, or physical light state to toggle. CTL's own SEOP
// form (CTLSEOP, already in opcodes.py since the original I/O
// milestone) suppresses EOP on REWIND/BACKSPACE BLOCK exactly as it
// does on RD/W/REL.
//
// WRITE's "+2": p.124's table says a terminated WRITE leaves the control
// word's data word address at A_i + N + 2 (not A_i + N, as for READ)
// because the real Exchange double-buffers two words ahead of what's
// actually been sent to the unit. MCP's commentator depends on it
// (printed p.309 line 2, "V-I,JXTEM,2.0 -REDUCE CW BY 2"): until
// 2026-11-08 this model left A_i + N, calling the rule a quirk, and MCP
// rewrote its last two stack words on the console forever.
// StretchCore's rl_io now leaves A_i + N + 2 at termination (writeEndLead).
// STILL A DEVIATION: this model has no exchange buffer, so a CCW DURING a
// WRITE reads the unbuffered address, not p.124's "two words ahead", and
// a WRITE ended by RELEASE keeps its address rather than p.124's "these
// rules do not hold".
//
// WHAT REJECTS VS. WHAT SETS A STATUS BIT (p.111-113, "Input-Output
// Reject Indicators" / "Input-Output Status Indicators"): addressing a
// channel that no device answers is a genuine reject -- the instruction
// is never accepted and the addressed channel's control word location,
// if any, is never touched.
//
// >>> CORRECTED 2026-10-28, AND THE OLD WORDING IS WHY. <<<  This used
// to read "isn't chanReader, chanPrinter, or chanTape ... since none of
// this model's three devices is ever installed anywhere else".  There
// are now FIVE devices (DevReader, DevPrinter, DevTape, DevDisk,
// DevConsole), and StretchExecute's I/O arm draws the line the manual
// draws and this sentence missed: a channel that is NOT INSTALLED is an
// Exchange Check Reject (ind_EKJ), while a channel that is installed
// but has no device is Unit Not Ready (ind_UNRJ).  See
// `channelInstalled` below and the long quotation at that arm. Addressing the right channel with the wrong operation
// -- e.g. RD to the printer -- is accepted but fails as an Exchange
// Program Check (EPGK) status bit, matching "an instruction is received
// that the selected unit is not designed to perform, such as a READ
// given to a printer" (p.113) exactly. The tape accepts both RD and W,
// since real magnetic tape genuinely is both readable and writable.
//
// NOT PROPAGATED: the CPU's own indicator-register bits (ind_EPGK,
// ind_UK, ind_EE, ind_EOP, ind_CS -- already defined in StretchTypes.bsv
// for BRANCH ON INDICATOR's sake) and the Channel Address register
// (word address 5) are NOT updated by any instruction here -- only the
// per-channel control word this module tracks is. The manual's own
// propagation rule ("indicators... can be set up only if... the
// interruption system is currently enabled", p.118) needs the
// interrupt-enable state this implementation doesn't model (see
// bsv/README.md "Scope"); rather than propagate unconditionally (which
// would not match the manual either), propagation is simply not done
// yet. Concretely: COPY CONTROL WORD is how a program observes EOP/EE/
// etc. here, not BRANCH ON INDICATOR or a SIC-based wait loop -- both
// of those need this gap closed first. See bsv/README.md "Next steps".

package StretchIO;

import StretchTypes::*;
import Vector::*;
`ifdef HOST_TAPE
import StretchDiskSourceFile::*;   // the full-size disk, same reason
import StretchTapeSourceFile::*;   // Bluesim-only; see the selection
                                    // below for why this is `ifdef'd
`endif
import StretchTapeSource::*;  // TapeSource, mkTapeSourceVector, and the
                              // TapeWords/TapeIndex/TapePos typedefs,
                              // which moved there with the interface
import StretchDiskSource::*;  // DiskSource, mkDiskSourceSmall, and the
                              // DiskIndex/ArcAddr/arcWords typedefs
import RegFile::*;
import BRAMCore::*;

// How many reels the tape control's eight units share among them: a
// host build has the common reel and one per unit (StretchTapeSourceFile,
// host_tape.c); the vector build has the common reel only.  See "THE
// REELS" in mkStretchIO.
`ifdef HOST_TAPE
typedef TapeFileReels TapeReels;
`else
typedef 1 TapeReels;
`endif

typedef 32 DeviceWords;
// The console's switch register: exactly three words, Reference
// Manual printed p.150 ("a word weight of 3").  Not DeviceWords --
// the number is the device's, and a READ that asks for more than
// three is terminated by the capacity arm in StretchCore's rl_io.
typedef 3 ConsoleSwitchWords;
typedef Bit#(2) ConsoleSwitchIndex;
typedef Bit#(TLog#(DeviceWords)) DeviceIndex;
// One bit wider, room for "one past the end", the same idiom TapePos
// uses against TapeIndex -- see "CARD FEED".
typedef Bit#(TAdd#(TLog#(DeviceWords), 1)) DevicePos;

// THE CONSOLE'S PAPER, 2026-11-06.  A console WRITE walks consolePos
// across this image and keeps its place between instructions, so every
// message MCP types accumulates here.  It was DeviceWords, thirty-two,
// and MCP's IPL ran off the end of it: the date message and two of the
// mount messages MCP's printed p.34 types fill it, the next write
// ends in End Exception (status bit 21, seen in X IPL BS = 000041), and
// printed p.3's IO test takes XERR05, UNSUCCESSFUL COMPLETION.
// A 7152 typewriter's paper does not run out at thirty-two words.
// >>> 256 IS CHOSEN, NOT DOCUMENTED: a model buffer standing in for
// continuous paper, read back by the testbench.  Its End Exception is
// a model artifact.  On the ULX3S it belongs in BRAM or a UART
// stream, not 16 Kbit of registers. <<<
// IT IS A BRAM SINCE 2026-11-25 (fidelity_plan.md F0): fpga_feasibility.md
// §11 measured its 16,384 flip-flops, a fixture in the bitstream.  See
// consoleImg in mkStretchIO for the shape, and readConsoleReq below for
// what that did to the testbench's side.
typedef 256 ConsoleWords;
typedef Bit#(TLog#(ConsoleWords)) ConsoleIndex;
typedef Bit#(TAdd#(TLog#(ConsoleWords), 1)) ConsolePos;

// THE 7152'S KEYS THAT REACH THE MACHINE (2026-11-30, docs/console.md
// §1.2).  Reference Manual printed p.150 (PDF 153), "Keys": Signal,
// Enter, End and Erase.  Ready / Not Ready / Power / Ribbon Shift are
// not built (console.md says why).  A key is a TESTBENCH input -- the
// operator -- labelled OURS wherever a bench presses one.
typedef enum { ConKeySignal, ConKeyEnter, ConKeyEnd, ConKeyErase }
  ConsoleKey deriving (Bits, Eq, FShow);

// The two keyboard function codes that end a READ, printed p.151's
// table: "1111 1110 ... End" and "1111 0111 ... Erase".
Bit#(8) conCodeEnd   = 8'hFE;
Bit#(8) conCodeErase = 8'hF7;

// How a keyboard word ended: still open (8 characters), on END, or on
// ERASE (printed p.150 and p.154).
typedef enum { KbdTermNone, KbdTermEnd, KbdTermErase }
  KbdTerm deriving (Bits, Eq, FShow);

// The operator's typing, queued by the bench ahead of the enter light
// (OURS; the pages give no typing rate).  64 keystrokes is a chosen
// bench buffer, not a 7152 number.
typedef 64 KbdQueueLen;
typedef Bit#(TLog#(KbdQueueLen)) KbdQueueIdx;

// TapeWords / TapeIndex / TapePos are no longer defined here: they
// moved to StretchTapeSource.bsv along with the TapeSource interface,
// so that an implementation of that interface -- an SD-backed one, say
// -- need not import this module in order to be one.  They are
// re-exported by the import above, so users of StretchIO see them
// unchanged.

WordAddr chanReader  = 32;
WordAddr chanPrinter = 33;
WordAddr chanTape    = 34;

// THE DISK IS AT CHANNEL 0, AND THAT NUMBER IS NOT AN INVENTION LIKE
// THE THREE ABOVE.  MCP's own initialization addresses it there:
// printed p.15 line 26 is "LOC(SEOP),0.0,0.0 -POSITION TO ARC ZERO"
// and printed p.16 lines 13 and 22 are "W(SEOP),0.0,X PRO WR" and
// "CCW,0.0,X IPL BS+1.0", all with a left effective address of zero,
// whose bits 12-18 are the channel number (p.111).  Both pages are
// transcribed bit-exactly in decks/, so the zero is read off IBM's
// own assembled machine code, not chosen here.
//
// WHAT THAT COST: decks/io_reader_printer.strap's Unit-Not-Ready test
// used to address "channel 0, no device there".  Channel 0 now has a
// device, so that test moved to channel 31, and on 2026-12-28 to channel
// 36: a unitless channel must be one of the exchange's (channelInstalled).
//
// The disk synchronizer's channels are 0-31 (channelInstalled below has
// the source).  WHICH of them a given machine's disk is on is its own
// affair: MCP reads its configuration off IOCD cards at run time (printed
// p.17), and zero is what its initialization assumes before that.
WordAddr chanDisk    = 0;

// THE OPERATOR'S CONSOLE, IBM 7152 + 7623.  Reference Manual printed
// p.150 is its whole specification and it is one page: four CONTROL
// function codes, a WRITE that prints, a READ that returns "the three
// words scanned from the console switches", and a byte weight of zero
// with a word weight of 3.
//
// WHY 35 AND WHY THAT IS NOT ARBITRARY.  MCP's ERROR ROUTINE walks
// the basic exchange looking for the console, and printed p.5 line 21
// says where it starts: "LVI,$X1,(8)20.0  -NO* ENTER FIRST CHANNEL OF
// BASIC EXCHANGE", which is channel 32, and line 23 gives it 32
// channels to try.  So the console has to be at 32 or above for MCP
// to find it at all, and 35 is the first free one after the reader,
// the printer and the tape.
WordAddr chanConsole = 35;

// WHICH CHANNELS THIS MACHINE HAS, as distinct from which have a
// device.  The Reference Manual makes that exact distinction the
// test for Exchange Check Reject:
//
//   "Specification of channel addresses that are not available to
//   the programmer.  AN UNAVAILABLE CHANNEL IS ONE THAT IS NOT
//   INSTALLED in the particular system.  IT DOES NOT INCLUDE
//   CHANNELS THAT ARE INSTALLED BUT ARE NOT OPERATIVE BECAUSE NO
//   UNITS HAVE BEEN PROVIDED FOR THEM.  The test applies only to the
//   7-bit channel address portion of the left effective address,
//   bit positions 12 through 18."
//
// So a channel with no unit is NOT an EKJ -- it is a Unit Not Ready
// Reject, because the unit-ready status bit is zero.  `kindOf`
// returns DevNone for BOTH cases and so cannot tell them apart;
// this is the other half.
//
// THE EXCHANGE IS CHANNELS 32 THROUGH 63 (corrected 2026-12-28; it was
// 16-47).  Reference Manual printed p.111 (PDF 114, page image): "The
// channel addresses correspond to the 32 physical exchange channels and
// are assigned the numbers 32 through 63."  MCP agrees: printed p.5 line
// 21, "LVI,$X1,(8)20.0  -ENTER FIRST CHANNEL OF BASIC EXCHANGE", is WORD
// address 16.0, and the channel field, bits 12-18, counts half-words, so
// that is channel 32; line 23 then takes 32 of them.  The old range read
// the word address as a channel number.
//
// THE DISK SIDE IS 0-31: Performance Characteristics Vol. 1 printed p.A-5,
// "The disk exchange contains 32 channels (0-31) ... each channel can be
// attached to one disk unit" (the Reference Manual, printed p.157, gives
// the 32 and not the numbers).  A disk channel with no unit is EKJ, not
// UNRJ -- printed p.159, EKJ cause 2, "channels that are not operative
// because no disk storage has been provided for them" -- so of 0-31 only
// the disk's own counts as installed here.  64-127 name nothing: EKJ.
//
// A FULL 32-CHANNEL EXCHANGE IS MODELLED.  Printed p.104: "The minimum is
// eight ... in groups of eight up to 24 additional, or a total of 32
// channels."  A machine with a partial exchange would be expressed here.
function ControlWord cwReady(ControlWord c);
  c.unitReady = 1;
  return c;
endfunction

function Bool channelInstalled(WordAddr ch) =
  (ch >= 32 && ch <= 63) || (ch == chanDisk);

// Which (if any) of this model's devices a channel address names. See
// "DEVICE GENERALIZATION" above -- this is what every future device
// should extend instead of adding another hardcoded predicate.
typedef enum { DevNone, DevReader, DevPrinter, DevTape, DevDisk,
               DevConsole }
  DeviceKind deriving (Bits, Eq, FShow);

function DeviceKind kindOf(WordAddr ch) =
  (ch == chanReader)  ? DevReader  :
  (ch == chanPrinter) ? DevPrinter :
  (ch == chanTape)    ? DevTape    :
  (ch == chanDisk)    ? DevDisk    :
  (ch == chanConsole) ? DevConsole : DevNone;

interface StretchIO;
  // Whether a channel address names one of this model's devices, and
  // if so which. Used by StretchExecute's IoOp case for the
  // reject-vs-status-bit distinction described above. (kindOf itself
  // is also directly importable -- these are just Bool convenience
  // wrappers over it for the common single-device checks.)
  method Bool isReader(WordAddr ch);
  method Bool isPrinter(WordAddr ch);
  method Bool isTape(WordAddr ch);

  // Device image access for the testbench only (see tests/gen_tb.py,
  // tests/gen_tape_tb.py) -- not part of the 7030 ISA. StretchExecute.bsv
  // never calls these.
  method Action loadReaderWord(DeviceIndex i, Word64 v);
  method Word64 readPrinterWord(DeviceIndex i);

  // Per-word transfer primitives StretchCore's ioPending FSM drives,
  // one call per core clock.
  method Word64 readerWord(DeviceIndex i);
  method Action writePrinterWord(DeviceIndex i, Word64 v);

  // Tape is bidirectional, unlike the read-only reader and write-only
  // printer, so one pair of methods serves both the FSM's runtime
  // transfers AND the testbench's pre-load/post-run-check calls (see
  // tests/gen_tape_tb.py) -- there's no read-only/write-only split to
  // preserve the way there is for readerWord/writePrinterWord.
  // THESE TWO ARE NO LONGER SYMMETRIC, and the asymmetry is the whole
  // change.  Before, one pair served both the FSM's runtime transfers
  // and the testbench's pre-load/post-run checks, because a tape read
  // was a combinational value method and could be called from either.
  // Now:
  //   readTapeWord  -- TESTBENCH ONLY (tests/gen_tb.py,
  //     tests/gen_tape_tb.py).  The FSM reads through tapeReadReq/
  //     tapeRespReady/tapeReadResp below; a value method cannot
  //     express a wait, which is exactly why it had to go.
  //   writeTapeWord -- STILL BOTH: the FSM's W-direction path and the
  //     testbench's pre-load.  Writes are posted rather than
  //     acknowledged, so they did not need the same treatment -- and
  //     that is itself a simplification an SD-backed source will have
  //     to revisit (StretchTapeSource.bsv's header says so).
  method Word64 readTapeWord(TapeIndex i);
  method Action writeTapeWord(TapeIndex i, Word64 v);

  // THE RUNTIME TAPE PATH.  A tape source may take any number of
  // clocks to produce a word -- a register-backed one takes one, an
  // SD-backed one takes many and a variable many -- so the transfer
  // FSM requests, waits, and collects, exactly as it already does
  // against core storage (StretchStorage's readWordReq /
  // responseReady / readWordResp).  The old combinational
  // readTapeWord(i) could not express a wait and so could not be
  // backed by anything but registers.
  method Action tapeReadReq(TapeIndex i);
  method Bool tapeRespReady();
  method ActionValue#(Word64) tapeReadResp();

  // Tape's persistent position -- see "TAPE POSITION" above.
  // StretchExecute's IoOp case reads this to seed a new transfer's
  // devIdx; StretchCore's ioPending FSM writes it back after every
  // word moved; the CTL REWIND/BACKSPACE BLOCK cases write it directly.
  // How many words the tape source holds -- forwarded so the transfer
  // FSM's End Exception test asks the SOURCE rather than assuming the
  // register-backed one's size.  See StretchTapeSource.bsv.
  method TapeIndex tapeCapacity();

  method TapePos tapePos();
  method Action setTapePos(TapePos p);

  // THE CARD READER FEEDS.  See "CARD FEED" below.
  method DevicePos readerPos();
  method Action setReaderPos(DevicePos p);

  // ---------------------------------------------------------------
  // THE DISK (IBM 7612 synchronizer + 353 storage), chanDisk.
  // docs/disk_subsystem.md.  Three things make it unlike the three
  // Exchange devices above, and all three are in the manual:
  //
  //   * ITS CURSOR IS AN ARC, NOT A WORD.  Reference Manual printed
  //     p.161: "Associated with each disk is an arc address register.
  //     As successive arcs are used, this register is increased by
  //     one for each arc."  LOCATE sets it; READ and WRITE consume
  //     arcs from it.  A transfer therefore starts at
  //     arcAddr * arcWords, not at a position the last transfer left.
  //   * IT IS NOT ON THE EXCHANGE (printed p.157, and
  //     docs/disk_subsystem.md §1), so none of the Exchange's
  //     chaining, multiple or skip machinery applies: printed p.158,
  //     "No use is made of control word flag bits or refill field".
  //   * A SHORT WRITE ZERO-FILLS THE REST OF ITS ARC.  Printed p.160:
  //     "The data written need not be a multiple of the number of
  //     words contained in an arc.  In this case, however, the
  //     remainder of the last arc will be automatically filled with
  //     zeros."  That is StretchCore's rl_io, not this file.
  // ---------------------------------------------------------------
  method Action diskReadReq(DiskIndex i);
  method Bool diskRespReady();
  method ActionValue#(Word64) diskReadResp();
  method Bool diskCanWrite();
  method Action writeDiskWord(DiskIndex i, Word64 v);
  method DiskPos diskCapacity();
  method ArcAddr arcAddr();
  method Action setArcAddr(ArcAddr a);

  // ---------------------------------------------------------------
  // THE CONSOLE, chanConsole.  Reference Manual printed p.150.
  //
  // A WRITE prints, and like the card reader -- and unlike the
  // printer stand-in -- it has a POSITION that persists across
  // instructions, because a console printer does not restart at the
  // top of the page for every message.  MCP's error routine writes
  // its message as a chain of control words (printed p.8's X MS CW1
  // and X MSG CW), so two WRITEs in a row have to land consecutively
  // or the message comes out on top of itself.
  // ---------------------------------------------------------------
  method Action writeConsoleWord(ConsoleIndex i, Word64 v);
  // TESTBENCH ONLY, AND NOW A REQUEST AND A RESPONSE: the paper is a
  // BRAM, so a read asked for in clock N is answered by readConsoleResp
  // in N+1 (and held there until the next request).  It is not 7030
  // hardware and nothing in the machine reads it, so the latency is
  // the testbench's, never the machine's: tests/gen_tb.py gives each
  // console check and dump word two phases, after the run.  No guard,
  // for the reason StretchDiskSource.bsv's header gives.
  method Action readConsoleReq(ConsoleIndex i);
  method Word64 readConsoleResp();
  method ConsolePos consolePos();
  method Action setConsolePos(ConsolePos p);

  // ---------------------------------------------------------------
  // AND A READ SCANS THE SWITCHES.  Reference Manual printed p.150,
  // the same page, left column: "A READ instruction received by the
  // console with the keyboard not enabled is automatically terminated
  // when the THREE WORDS SCANNED FROM THE SWITCHES have been sent to
  // the exchange."  The head of that page gives the console "a byte
  // weight of zero and a word weight of 3" -- the word weight IS the
  // three switch words.
  //
  // THEY ARE NOT THE PAPER.  A console WRITE walks consolePos across
  // consoleImg; a console READ scans a fixed three-word register and
  // moves nothing, which is why this is a separate image with no
  // position beside it.  The keyboard is NOT modelled: p.150's
  // "keyboard not enabled" case is the only one, and it is the one
  // MCP's initialization uses.
  //
  // WHAT IS IN THEM, from C22-6678-1 printed p.29 = PDF 29,
  // "INITIALIZING THE SYSTEM", step 2: "Set up the time in binary
  // keys 0-23, and the date in binary keys 32-55."  Its table also
  // gives 28 Suppress Messages, 29 I/O Status Report, 30 Rejected Job
  // Count Report, 31 Abnormal MCP Mode Report.
  //
  // THE BINARY KEYS ARE WORD 0, and MCP's own code proves the bit
  // numbering without citing that page: printed p.22 line 11 loads
  // "L(BU,64),X LR IN" -- one word -- and printed p.23 line 30 is
  // "BZB,X LR IN+.29,X20B  - IF I/O STATUS REPORT DESIRED", which is
  // p.29's key 29 exactly.
  //
  // ZERO AT POWER-ON IS A REAL CONFIGURATION, not a stub: printed
  // p.22 line 12 is "KFI(BU,24),0,40  -NO TIME ENTERED", so all-zero
  // switches are the documented "the operator entered nothing" case.
  //
  // THE NUMERICAL SWITCHES ARE WORD 1 (the second word), SETTLED
  // 2026-11-30 by Reference Manual printed p.151 (PDF 154): "the
  // setting of the 16 numerical switches makes up the 64 bits of the
  // second input word, from left to right, the four bits of the
  // leftmost column occupying bit positions 0 through 3", digits
  // 0000-1001 and "When no digit key is depressed, the output for the
  // column is encoded 1111."  MCP printed p.23 lines 49/53/55 read
  // XLRIN+1.24 (columns 7-8, the channel) and XLRIN+1.60/.61 (column
  // 16, the unit; a blank column's 1111 sets bit 60, "ENTIRE CHANNEL
  // DOWN").  docs/console.md §1.1.  Word 1 is returned as the bench
  // set it: which digit keys are down is the operator's business.
  //
  // WORD 2 (the third) IS COMPOSED BY THE CONSOLE, and the bench sets
  // only its switch parts.  Printed p.152: bytes 0-3 are the 32 binary
  // switches; the three digital potentiometers "constitute the
  // rightmost seven bits of the fifth, sixth, and seventh bytes of the
  // third input word.  The leftmost bit in each byte is zero."  Printed
  // p.156: "For the unused byte, the console provides all ones when the
  // keyboard is enabled and the end code, bits 1111 1110 when it is
  // disabled."  So bits 32, 40, 48 read 0 and byte 7 reads FF or FE
  // whatever the bench wrote there.
  //
  // WORD 0 IS THE 64 KEY-LIGHTS, printed p.151: a key latched on or off
  // "holds the light on or off so that it cannot be changed by the
  // computer.  When the key is in the neutral position, the
  // corresponding light can be set on or off by a WRITE instruction",
  // and "The bits corresponding to the states of the 64 binary
  // key-lights make up the first input word".  setConsoleSwitchWord(0,v)
  // LATCHES every key not marked neutral (on where v is 1, off where 0)
  // -- exactly the register it was before 2026-11-30, since power-on
  // has no key neutral -- and setConsoleKeysNeutral marks keys neutral.
  // ---------------------------------------------------------------
  method Word64 consoleSwitchWord(ConsoleSwitchIndex i);
  method Action setConsoleSwitchWord(ConsoleSwitchIndex i, Word64 v);
  method Action setConsoleKeysNeutral(Word64 mask);

  // ---------------------------------------------------------------
  // THE OPERATOR AT THE 7152 (2026-11-30, docs/console.md §1).
  //
  // operatorConsoleKey -- TESTBENCH ONLY (OURS: the operator).  Printed
  //   p.150: SIGNAL "generates a channel-signal and disables the
  //   keyboard"; ENTER "enables the keyboard and generates a
  //   channel-signal indication"; both turn the WAIT light on.  END and
  //   ERASE with the keyboard ACTIVE enter their function codes (they
  //   join the typed stream, in order); END at any other time "disables
  //   the keyboard if it previously has been enabled, but does not send
  //   the end function code or any other signal"; ERASE is inoperative
  //   when the keyboard is not active (the WRITE-side ERASE is not built).
  // operatorType -- TESTBENCH ONLY (OURS): one keystroke.  "All of the
  //   keys ... are locked whenever the console is in the ready status but
  //   the keyboard is not active" (printed p.153), so a keystroke queued
  //   early is the operator waiting for the enter light; the model takes
  //   them only while the keyboard is active, one per clock.  No typing
  //   rate is printed, so the pacing is the bench's, not the 7152's.
  method Action operatorConsoleKey(ConsoleKey k);
  method Action operatorType(Bit#(8) code);

  // rl_io's side of a console READ (StretchCore.bsv, the DevConsole arm).
  //   consoleSwitchesRead -- the third switch word has gone: the WAIT
  //     light goes off (printed p.150, "turned off by completion of the
  //     first three words of a READ operation"), and an ENABLED keyboard
  //     becomes ACTIVE (p.150, "it becomes active when the subsequent
  //     READ operation has completed reading of the three words") unless
  //     the READ ends here.
  //   consoleReadEnded -- the READ terminated: "The keyboard is disabled
  //     by the termination of the subsequent READ operation" (p.154).
  //   consoleKbdReady / consoleKbdWord / consoleKbdTerm / consoleKbdTake
  //     -- the next keyboard word: up to eight 8-bit codes, the first in
  //     bits 0-7, closed early by END or ERASE with "the missing bytes of
  //     the last word ... filled with zeros" (printed p.109).
  method Action consoleSwitchesRead(Bool readEnds);
  method Action consoleReadEnded();
  method Bool consoleKbdReady();
  method Word64 consoleKbdWord();
  method KbdTerm consoleKbdTerm();
  method Action consoleKbdTake();
  method Bool consoleKbdEnabled();
  // The READ is (or may yet be) reading the keyboard: enabled, active, or
  // a keyed word -- the last one, closed by END or ERASE, which also
  // disabled the keyboard -- still waiting to be taken.
  method Bool consoleKbdInUse();

  // THE OUTPUT SIDE, printed pp.151-152, 155-156.
  //   consoleWriteBegin -- StretchExecute, at the start of a console W:
  //     "At the start of every WRITE operation, all the display positions
  //     and lights are turned off" (p.156), and the operation's word
  //     count restarts, since "The first three words of the output
  //     message addressed to the console are interpreted by the binary
  //     lights and the numerical display" (p.155).
  //   consoleControl -- StretchExecute's console CONTROL arm (p.150):
  //     016 Reserved Light Off, 017 Reserved Light On, 116 Check Light
  //     On, 177 Sound Gong (one stroke counted; p.151's "approximately
  //     once per second" is a rate, not a busy time, and the EOP "is
  //     given immediately", so nothing waits for it).
  //   the rest -- what an operator would see, read by the bench.
  method Action consoleWriteBegin();
  // The words this console WRITE has been given, 3 for three or more.  Past
  // the third they are typed, and an END code among them ends the operation
  // (StretchCore rl_io).
  method Bit#(2) consoleOutWords();
  method Action consoleControl(Bit#(9) code);
  method Word64 consoleKeyLights();    // word 0's lights, as READ sees them
  method Word64 consoleNumDisplay();   // 16 digit codes, p.152's table
  method Bit#(32) consoleBinLights();  // the 32 binary lights
  method Bool consoleWaitLight();
  method Bool consoleEnterLight();
  method Bool consoleReservedLight();
  method Bool consoleCheckLight();
  method Bit#(16) consoleGongs();

  // Per-channel control word (Figure 35): what COPY CONTROL WORD reads
  // back, and what a RD/W/REL/CTL updates. This is the EXCHANGE's own
  // copy -- distinct from the control word an instruction reads out of
  // core storage to start an operation, which core storage keeps
  // unchanged during the transfer (p.107 "State of Control Word in the
  // Exchange").
  method ControlWord readChanCW(WordAddr ch);
  method Action writeChanCW(WordAddr ch, ControlWord cw);
  // THE STATUS REPORT'S CLEAR.  Reference Manual printed p.118: when the
  // indicators and the channel address are set up, "the corresponding
  // status bits in the control word are reset to zero".  A separate
  // method because the report is made by a rule of its own
  // (StretchCore's rl_io_report), which must not conflict with the
  // instruction that may write a control word in the same clock.
  // Exchange channels with no unit: a LOCATE nothing will end, and the lowest
  // one with an EOP to report.
  method Bool unitlessBusy(WordAddr ch);
  method Action unitlessLocate(WordAddr ch);
  method Maybe#(WordAddr) unitlessStatus();
  method Action clearStatus(WordAddr ch);
  // THE OPERATOR AT A UNIT (testbench only, never called by
  // StretchExecute).  Reference Manual printed p.116 (PDF 119, read in
  // the ink), "Channel Signal (CS)": "This bit comes on when the SIGNAL
  // key on the unit is depressed, and whenever the unit changes from
  // not-ready to ready status. ... The main purpose of channel signal is
  // to provide a means of communication from the operator servicing the
  // external units to the computer. ... It can originate at any time
  // regardless of whether or not the unit is operating and has been
  // previously selected by a LOCATE instruction. ... the CS status bit
  // in the control word is turned on immediately".  So this sets CS in
  // the channel's control word and nothing else; the exchange's report
  // (StretchCore's rl_io_report, p.118) turns it into the indicator and
  // the channel address in its own time.  "When more than one external
  // unit is connected to a common control unit, there is no way of
  // identifying the unit which sends the channel signal" -- so the
  // method names a channel, not a unit.
  //
  // NOT MODELLED here: the not-ready state that precedes the ready.
  // operatorSignal is only the CS; operatorReadyTape below is the
  // operator readying one TAPE unit, which has both.
  // The INITIAL PROGRAM LOAD key's reset of the exchange's control words
  // (printed p.125), and the exchange channel, the lowest first, whose
  // channel signal is on.
  method Action iplReset();
  method Maybe#(WordAddr) channelSignalled();
  method Action operatorSignal(WordAddr ch);

  // THE TAPE CONTROL'S UNITS (2026-11-19).  Reference Manual printed
  // p.120 (PDF 123, read in the ink), LOCATE: "This instruction is used
  // to select one of several devices accommodated by a single channel
  // address.  Once a device is so selected, all operations giving this
  // channel address refer to the same device until a LOCATE is given to
  // select another device on that control unit. ... The selection
  // address is three bits long and appears in bit positions 47 through
  // 49 of the instruction" -- the low three bits of the right effective
  // word address.  "the LOCATE is accepted regardless of the state of
  // the unit-ready status bit".  And printed p.107 (PDF 110, read in the
  // ink), control word bit 18, Unit Ready: "on whenever the unit is in
  // condition to accept an instruction from the computer ... When the
  // bit is off, the unit is in the not-ready status".  So the tape
  // channel keeps the selected unit, and the unit-ready bit COPY CONTROL
  // WORD reads is the SELECTED unit's.
  //   selectTapeUnit   -- LOCATE on the tape channel (StretchExecute).
  //   setTapeUnitsReady -- testbench: which of the eight units have a
  //                       reel mounted and are ready.  Power-on is all
  //                       eight ready, the model's behaviour before this
  //                       change, so every bench that does not call it
  //                       is unchanged.
  //   operatorReadyTape -- testbench: the operator readies one unit; it
  //                       turns ready and, p.116, CS comes on ("whenever
  //                       the unit changes from not-ready to ready").
  // THE UNITS' DATA (2026-12-04, owner decision: per-unit reels): every
  // tape method above (tapeReadReq/Resp, writeTapeWord, tapePos,
  // setTapePos, tapeCapacity, and the testbench's readTapeWord) acts on
  // the SELECTED unit's reel -- see "THE REELS" in mkStretchIO.  In a
  // host build a unit given $STRETCH_TAPE_<u> has its own reel and
  // position; every other unit, and every unit of the vector build,
  // shares the common reel and its one position, as before.
  // UNIT NOT READY REJECT (2026-12-26): READ, WRITE and CONTROL to a
  // not-ready selected unit give UNRJ (StretchExecute; printed p.112 and
  // Figure 40, p.123: LOCATE, RELEASE and COPY CONTROL WORD do not).
  //   tapeRewind   -- CONTROL 136 / 137 (unload), printed p.132: "while
  //                   rewinding takes place, the unit is not ready.  When the
  //                   operation is completed, the unit automatically becomes
  //                   ready and sends a channel-signal indication"; after 137
  //                   it "does not automatically become ready" and "No channel
  //                   signal is given".
  //   tapeClock    -- one oscillator pulse with no transfer in progress
  //                   (Figure 40: CS comes "at any time except when channel is
  //                   in operation").  THE TIME IS A MODEL CHOICE: a rewind
  //                   ends at the next pulse (1/1024 s), not after the
  //                   seconds a reel takes; one unit a pulse.  It does not
  //                   wait for the program to clear the channel's status
  //                   (until 2026-12-28 it did): printed p.116, the signal
  //                   "can originate at any time".  A REWIND at the load
  //                   point does not come here (StretchExecute): its CS and
  //                   EOP come together (Figure 41, printed p.138).
  method Action selectTapeUnit(Bit#(3) unit);
  method Action setTapeUnitsReady(Bit#(8) mask);
  method Action operatorReadyTape(WordAddr ch, Bit#(3) unit);
  method Action tapeRewind(Bool unload);
  method Action tapeClock();
endinterface

module mkStretchIO(StretchIO);
  Vector#(DeviceWords, Reg#(Word64)) readerImg  <- replicateM(mkReg(0));
  Vector#(DeviceWords, Reg#(Word64)) printerImg <- replicateM(mkReg(0));
  // WHICH TAPE SOURCE, chosen at compile time.  `ifdef rather than a
  // module parameter because the file-backed source uses
  // `import "BDPI"`, which has no Verilog back end: bsc emits a .v
  // for it as VPI wrappers and yosys then fails with
  //   ERROR: Can't resolve function name '\$imported_host_tape_read_word'
  // So the BDPI package must not even be IMPORTED on a path that a
  // bitstream elaborates, which a runtime or parameter choice cannot
  // guarantee and this can.
  //
  // Build with -D HOST_TAPE and link bsv/host_tape.c to mount a real
  // image from $STRETCH_TAPE; without it the model keeps the
  // sixteen-word register image every existing test uses.  USE A
  // SEPARATE -bdir FOR THE TWO: they differ only by a -D, and a .bo
  // built one way is silently wrong for the other.
  //
  // THE REELS (2026-12-04, owner decision: per-unit reels).  A reel is
  // a TapeSource and its position, and the selected unit (LOCATE,
  // tapeUnit below) picks which reel every tape method acts on:
  // printed p.120, after LOCATE "all operations giving this channel
  // address refer to the same device", so READ, WRITE, REWIND,
  // BACKSPACE and SPACE FILE move the selected unit's tape and no
  // other.  Reel 0 is the COMMON reel: every unit without a reel of
  // its own reads, writes and positions it, which is the model exactly
  // as it was (one reel, one position) for every bench that does not
  // opt in.
  //   host build: reel u+1 is unit u's own when $STRETCH_TAPE_<u> is
  //     set (host_tape.c), so a bench mounts e.g. OUTPT on unit 0 and a
  //     data tape on unit 2 as two reels, each with its own position.
  //   vector build: one reel, the common one, for all eight units.  It
  //     stays the sixteen-register image and pays for no eight more:
  //     nothing that runs on it mounts two reels.
  // The position follows the REEL, not the unit: units sharing the
  // common reel share its position, as they always did.
  Reg#(Bit#(3)) tapeUnit  <- mkReg(0);   // LOCATE's selection, p.120
`ifdef HOST_TAPE
  Vector#(TapeReels, TapeSource)     reels <- genWithM(mkTapeSourceFile);
  function Bit#(4) reelOf(Bit#(3) u) = tapeFileUnitReel(u);
`else
  Vector#(TapeReels, TapeSource)     reels <- replicateM(mkTapeSourceVector);
  function Bit#(4) reelOf(Bit#(3) u) = 0;
`endif
  Vector#(TapeReels, Reg#(TapePos))   reelPos <- replicateM(mkReg(0));
  Bit#(4)       curReel    = reelOf(tapeUnit);
  TapeSource    tape       = reels[curReel];
  Reg#(TapePos) tapePosReg = reelPos[curReel];
  Reg#(DevicePos) readerPosReg <- mkReg(0);
  // The disk, chosen the same way and for the same reason (an
  // `import "BDPI"` has no Verilog back end, so it must not be in a
  // hierarchy a bitstream elaborates).  The host builds get a full
  // 353, 2^21 words, because MCP's IPL writes 12,288 words to it and
  // the two-arc source ran that WRITE off the end of the volume
  // (StretchDiskSourceFile.bsv's header).  Everything else keeps the
  // two arcs the disk unit tests are written against.
`ifdef HOST_TAPE
  DiskSource    disk       <- mkDiskSourceFile;
`else
  DiskSource    disk       <- mkDiskSourceSmall;
`endif
  // The arc address register, printed p.161.  Zero at power-on: the
  // manual does not say, and MCP LOCATEs before its first transfer
  // anyway (printed p.15 line 26), so nothing observable depends on
  // the choice -- but something had to be chosen and this says so.
  Reg#(ArcAddr) arcReg     <- mkReg(0);
  // The console printer's paper, and where the next character goes.
  // A BRAMCore, port a written by rl_io, port b read by the testbench;
  // no output register, so one clock of read latency.  It was a Vector
  // of 256 Reg (16,384 flip-flops, fpga_feasibility.md §11).  POWER-ON
  // ZERO is `consoleWritten`, one bit per word, latched beside a read
  // and ANDed onto it -- exactly mkDiskSourceSmall's arrangement and
  // for the same reason: a BRAM does not power on at zero and a sweep
  // rule is the guard-lifting trap that file's header records.  The
  // write side costs the machine nothing: writeConsoleWord is still one
  // Action in the clock it always was.
  BRAM_DUAL_PORT#(ConsoleIndex, Word64) consoleImg
      <- mkBRAMCore2(valueOf(ConsoleWords), False);
  Reg#(Bit#(ConsoleWords)) consoleWritten <- mkReg(0);
  Reg#(Bool) consoleRdReal <- mkReg(False);
  Reg#(ConsolePos) consolePosReg <- mkReg(0);
  // The console's three switch words, zero at power-on -- which is
  // MCP's "NO TIME ENTERED" case, not an absence of behaviour.  See
  // the interface above.
  Vector#(ConsoleSwitchWords, Reg#(Word64)) switchImg <- replicateM(mkReg(0));

  // THE 7152'S OWN STATE (2026-11-30, docs/console.md §1).  Every
  // register here has ONE writer, commitConsole below, fed by wires --
  // the commitCW arrangement and for the same reason: rl_io, the
  // execute rules and the bench all reach the console, and a second
  // writer would make them conflict and cost rl_io clocks.
  Reg#(Word64)   keyNeutral   <- mkReg(0);  // 1 = key in its neutral position
  Reg#(Word64)   keyLightReg  <- mkReg(0);  // what WRITE word 0 last set
  Reg#(Word64)   numDisplay   <- mkReg(0);  // WRITE word 1
  Reg#(Bit#(32)) binLights    <- mkReg(0);  // WRITE word 2, bytes 0-3
  Reg#(Bit#(2))  conOutWord   <- mkReg(3);  // words of this WRITE so far, saturating
  Reg#(Bool)     kbdEnabled   <- mkReg(False);
  Reg#(Bool)     kbdActive    <- mkReg(False);  // = the ENTER light
  Reg#(Bool)     waitLight    <- mkReg(False);
  Reg#(Bool)     reservedLt   <- mkReg(False);
  Reg#(Bool)     checkLt      <- mkReg(False);
  Reg#(Bit#(16)) gongCount    <- mkReg(0);
  // The operator's keystrokes, a ring the bench fills (operatorType) and
  // the keyboard drains while active.
  Vector#(KbdQueueLen, Reg#(Bit#(8))) kbdQ <- replicateM(mkReg(0));
  Reg#(KbdQueueIdx) kbdHead  <- mkReg(0);
  Reg#(KbdQueueIdx) kbdTail  <- mkReg(0);
  // The word being keyed: codes so far, how many, and how it closed.
  Reg#(Word64)   kbdWordReg   <- mkReg(0);
  Reg#(Bit#(4))  kbdCount     <- mkReg(0);
  Reg#(KbdTerm)  kbdTermReg   <- mkReg(KbdTermNone);
  Reg#(Bool)     kbdWordDone  <- mkReg(False);
  RWire#(ConsoleKey) conKeyW   <- mkRWire;
  RWire#(Bit#(8))    conTypeW  <- mkRWire;
  RWire#(Bool)       conSwRdW  <- mkRWire;   // consoleSwitchesRead(readEnds)
  PulseWire          conRdEndW <- mkPulseWire;
  PulseWire          conTakeW  <- mkPulseWire;
  PulseWire          conBeginW <- mkPulseWire;
  RWire#(Word64)     conOutW   <- mkRWire;   // a word the console received
  RWire#(Bit#(9))    conCtlW   <- mkRWire;
  RWire#(Word64)     conNeutW  <- mkRWire;
  RWire#(Tuple2#(ConsoleSwitchIndex, Word64)) conSwW <- mkRWire;

  PulseWire iplResetW <- mkPulseWire;   // iplReset: the initial-program-load key

  (* fire_when_enabled, no_implicit_conditions *)
  rule commitConsole;
    // ---- keys and typing (the operator) -----------------------------
    Bool en  = kbdEnabled;
    Bool act = kbdActive;
    Bool wt  = waitLight;
    // One keystroke joins the queue per clock (a bench presses one key at
    // a time; a function key wins if it ever did both).
    Maybe#(Bit#(8)) enq = conTypeW.wget;
    if (conKeyW.wget matches tagged Valid .k) begin
      case (k)
        ConKeySignal: begin en = False; wt = True; end
        ConKeyEnter:  begin en = True;  wt = True; end
        ConKeyEnd:    if (act) enq = tagged Valid conCodeEnd;
                      else en = False;
        ConKeyErase:  if (act) enq = tagged Valid conCodeErase;
      endcase
    end
    if (enq matches tagged Valid .c) begin
      kbdQ[kbdTail] <= c;
      kbdTail <= kbdTail + 1;
    end
    // ---- the READ's side (rl_io) ------------------------------------
    if (conSwRdW.wget matches tagged Valid .ends) begin
      wt = False;
      if (en && !ends) act = True;
    end
    // ---- the keyboard word: one keystroke per clock while active ----
    Word64  w    = kbdWordReg;
    Bit#(4) n    = kbdCount;
    KbdTerm term = kbdTermReg;
    Bool    done = kbdWordDone;
    KbdQueueIdx hd = kbdHead;
    if (conTakeW) begin
      w = 0; n = 0; term = KbdTermNone; done = False;
    end
    if (kbdActive && !done && hd != kbdTail) begin
      Bit#(8) c = kbdQ[hd];
      hd = hd + 1;
      // The first code of a word in bits 0-7 (IBM numbering; Bluespec
      // [63:56]), the exchange's left-to-right byte order.
      Bit#(6) sh = 56 - 8 * zeroExtend(n[2:0]);
      w = w | (zeroExtend(c) << sh);
      n = n + 1;
      if (c == conCodeEnd)        begin term = KbdTermEnd;   done = True; end
      else if (c == conCodeErase) begin term = KbdTermErase; done = True; end
      else if (n == 8)            done = True;
      // END and ERASE also lock and disable the keyboard and put the
      // enter light out, printed p.150.
      if (term != KbdTermNone) begin act = False; en = False; end
    end
    if (conRdEndW) begin
      act = False; en = False;
      w = 0; n = 0; term = KbdTermNone; done = False;
    end
    // INITIAL PROGRAM LOAD (iplReset below), printed p.130: "the unit is
    // reset to the no-ECC mode of operation, and the reserved and check
    // lights are off"; and what an operator had enabled or typed is gone
    // with the READ it was for (p.125).
    if (iplResetW) begin
      hd = kbdTail; en = False; act = False;
      w = 0; n = 0; term = KbdTermNone; done = False;
    end
    kbdHead <= hd;
    kbdWordReg <= w; kbdCount <= n; kbdTermReg <= term; kbdWordDone <= done;
    kbdEnabled <= en; kbdActive <= act; waitLight <= wt;
    // ---- the output side --------------------------------------------
    Bit#(2) ow = conOutWord;
    Word64 kl = keyLightReg;
    Word64 nd = numDisplay;
    Bit#(32) bl = binLights;
    if (conBeginW) begin
      ow = 0; kl = 0; nd = 0; bl = 0;
    end
    if (conOutW.wget matches tagged Valid .v) begin
      case (ow)
        0: kl = v;
        1: nd = v;
        2: bl = v[63:32];   // "The second half of the third word is ignored."
      endcase
      if (ow != 3) ow = ow + 1;
    end
    conOutWord <= ow; keyLightReg <= kl; numDisplay <= nd; binLights <= bl;
    if (iplResetW) begin
      reservedLt <= False; checkLt <= False;
    end else if (conCtlW.wget matches tagged Valid .c) begin
      case (c)
        9'o016: reservedLt <= False;
        9'o017: reservedLt <= True;
        9'o116: checkLt <= True;
        9'o177: gongCount <= gongCount + 1;
      endcase
    end
    if (conNeutW.wget matches tagged Valid .m) keyNeutral <= m;
    if (conSwW.wget matches tagged Valid {.si, .sv} &&&
        si < fromInteger(valueOf(ConsoleSwitchWords)))
      switchImg[si] <= sv;
  endrule

  // Word 0 as READ sees it and as the lights show it (printed p.151).
  Word64 keyLightsNow = (switchImg[0] & ~keyNeutral) | (keyLightReg & keyNeutral);

  // unitReady is fixed at 1 (installed) for all three simulated
  // devices; there is no not-ready/busy state to model without real
  // device timing. All channels power on with every other status/flag/
  // count/refill field zero, matching the p.126 "initial power-on"
  // reset description closely enough for a simulated system with no
  // IPL.
  ControlWord cwReset = ControlWord {
    dataAddr: 0, unitReady: 1, epgk: 0, uk: 0, ee: 0, eop: 0, cs: 0,
    seop: 0, chain: 0, multiple: 0, skip: 0, count: 0, refill: 0
  };
  // The 28 exchange channels with no unit: the only bits of a control word
  // that anything can turn on there (readChanCW), and a LOCATE outstanding.
  Reg#(Bit#(32)) nuEop  <- mkReg(0);
  Reg#(Bit#(32)) nuSeop <- mkReg(0);
  Reg#(Bit#(32)) nuBusy <- mkReg(0);
  RWire#(WordAddr) nuLocW <- mkRWire;
  Reg#(ControlWord) readerCW  <- mkReg(cwReset);
  Reg#(ControlWord) printerCW <- mkReg(cwReset);
  Reg#(ControlWord) tapeCW    <- mkReg(cwReset);
  Reg#(ControlWord) diskCW    <- mkReg(cwReset);
  Reg#(ControlWord) consoleCW <- mkReg(cwReset);
  // THE CONTROL WORDS HAVE ONE WRITER, commitCW, fed by two wires: an
  // instruction's or a transfer's writeChanCW, and the status report's
  // clearStatus.  Two rules writing the registers directly would
  // conflict, and the report would lose every clock the instruction
  // stream wanted the registers -- which is nearly every clock.
  //
  // WHEN BOTH ARRIVE FOR ONE CHANNEL IN ONE CLOCK, THE CLEAR IS APPLIED
  // LAST.  The report was decided on the control word as it stood at the
  // start of the clock, so its bits are the ones being cleared; a write
  // in the same clock was computed from that same word and carries them
  // too.  Applying the write last would report them twice.  On the real
  // machine the case cannot arise: p.118 rejects every instruction to a
  // channel whose status bits are waiting, with CBJ, which this model
  // does not yet do (bsv/README.md).
  RWire#(Tuple2#(WordAddr, ControlWord)) cwW  <- mkRWire;
  RWire#(WordAddr)                       clrW <- mkRWire;
  RWire#(WordAddr)                       sigW <- mkRWire;   // operatorSignal
  // The tape control's units' ready bits (see the interface; the
  // selected unit, tapeUnit, is declared with the reels above).  All
  // ready at power-on: the model as it was.
  Reg#(Bit#(8)) tapeReady <- mkReg('1);
  RWire#(Bit#(8)) readyMaskW <- mkRWire;   // setTapeUnitsReady
  RWire#(Bit#(3)) readyUnitW <- mkRWire;   // operatorReadyTape
  Reg#(Bit#(8))   tapeRewinding <- mkReg(0);   // 136 given, CS still to come
  RWire#(Tuple2#(Bool, Bit#(3))) rewindW <- mkRWire;   // tapeRewind: unload, the selected unit
  PulseWire       tapeClkW   <- mkPulseWire;
  // Decided in a rule of its own, which writes only this wire (G0005,
  // 2026-12-27: the two commit rules below must not both read what the other
  // writes).
  PulseWire       rewindEnds <- mkPulseWire;

  (* fire_when_enabled, no_implicit_conditions *)
  rule rewindDone (tapeClkW && tapeRewinding != 0
                   && !isValid(cwW.wget) && !isValid(rewindW.wget)
                   && !isValid(readyMaskW.wget) && !isValid(readyUnitW.wget));
    rewindEnds.send;
  endrule

  (* fire_when_enabled, no_implicit_conditions *)
  rule commitTapeReady;
    if (readyMaskW.wget matches tagged Valid .m)
      tapeReady <= m;
    else if (readyUnitW.wget matches tagged Valid .u)
      tapeReady <= tapeReady | (1 << u);
    else if (rewindW.wget matches tagged Valid {.unload, .u}) begin
      tapeReady <= tapeReady & ~(1 << u);
      if (!unload) tapeRewinding <= tapeRewinding | (1 << u);
    end
    else if (rewindEnds) begin
      Bit#(8) low = tapeRewinding & (~tapeRewinding + 1);   // the lowest unit
      tapeReady <= tapeReady | low;
      tapeRewinding <= tapeRewinding & ~low;
    end
  endrule

  (* fire_when_enabled, no_implicit_conditions *)
  rule commitCW;
    function ControlWord next(DeviceKind d, ControlWord v);
      ControlWord r = v;
      if (cwW.wget matches tagged Valid {.ch, .cw} &&& kindOf(ch) == d)
        r = cw;
      if (clrW.wget matches tagged Valid .ch &&& kindOf(ch) == d) begin
        r.epgk = 0; r.uk = 0; r.ee = 0; r.eop = 0; r.cs = 0;
      end
      if (iplResetW && d != DevDisk) r = cwReset;
      // A channel signal arriving in the clock a report clears is a new
      // one (p.116: it "can originate at any time"), so it goes on last.
      if (sigW.wget matches tagged Valid .ch &&& kindOf(ch) == d)
        r.cs = 1;
      if (rewindEnds && d == DevTape) r.cs = 1;
      return r;
    endfunction
    readerCW  <= next(DevReader,  readerCW);
    printerCW <= next(DevPrinter, printerCW);
    tapeCW    <= next(DevTape,    tapeCW);
    diskCW    <= next(DevDisk,    diskCW);
    consoleCW <= next(DevConsole, consoleCW);
    Bit#(32) ne = nuEop; Bit#(32) ns = nuSeop; Bit#(32) nb = nuBusy;
    if (cwW.wget matches tagged Valid {.ch, .cw} &&& kindOf(ch) == DevNone) begin
      ne[ch[4:0]] = cw.eop;
      ns[ch[4:0]] = cw.seop;
    end
    if (nuLocW.wget matches tagged Valid .ch) nb[ch[4:0]] = 1;
    if (clrW.wget matches tagged Valid .ch &&& kindOf(ch) == DevNone) ne[ch[4:0]] = 0;
    if (iplResetW) begin ne = 0; ns = 0; nb = 0; end
    nuEop <= ne; nuSeop <= ns; nuBusy <= nb;
  endrule

  method Bool isReader(WordAddr ch) = (kindOf(ch) == DevReader);
  method Bool isPrinter(WordAddr ch) = (kindOf(ch) == DevPrinter);
  method Bool isTape(WordAddr ch) = (kindOf(ch) == DevTape);

  method Action loadReaderWord(DeviceIndex i, Word64 v);
    readerImg[i] <= v;
  endmethod
  method Word64 readPrinterWord(DeviceIndex i) = printerImg[i];

  method Word64 readerWord(DeviceIndex i) = readerImg[i];
  method Action writePrinterWord(DeviceIndex i, Word64 v);
    printerImg[i] <= v;
  endmethod

  method Word64 readTapeWord(TapeIndex i) = tape.peek(i);
  method Action writeTapeWord(TapeIndex i, Word64 v);
    tape.write(i, v);
  endmethod

  method Action tapeReadReq(TapeIndex i);
    tape.readReq(i);
  endmethod
  method Bool tapeRespReady() = tape.respReady();
  method ActionValue#(Word64) tapeReadResp();
    let v <- tape.readResp();
    return v;
  endmethod

  method TapeIndex tapeCapacity() = tape.capacity();

  method DevicePos readerPos() = readerPosReg;
  method Action setReaderPos(DevicePos p);
    readerPosReg <= p;
  endmethod

  method TapePos tapePos() = tapePosReg;
  method Action setTapePos(TapePos p);
    tapePosReg <= p;
  endmethod

  method Action diskReadReq(DiskIndex i);
    disk.readReq(i);
  endmethod
  method Bool diskRespReady() = disk.respReady();
  method ActionValue#(Word64) diskReadResp();
    let v <- disk.readResp();
    return v;
  endmethod
  method Bool diskCanWrite() = disk.canWrite();
  method Action writeDiskWord(DiskIndex i, Word64 v);
    disk.write(i, v);
  endmethod
  method DiskPos diskCapacity() = disk.capacity();
  method ArcAddr arcAddr() = arcReg;
  method Action setArcAddr(ArcAddr a);
    arcReg <= a;
  endmethod

  method Action writeConsoleWord(ConsoleIndex i, Word64 v);
    consoleImg.a.put(True, i, v);
    consoleWritten[i] <= 1;
    // and the first three of each WRITE light the lamps (commitConsole).
    conOutW.wset(v);
  endmethod
  method Action readConsoleReq(ConsoleIndex i);
    consoleImg.b.put(False, i, ?);
    consoleRdReal <= (consoleWritten[i] == 1);
  endmethod
  method Word64 readConsoleResp() = consoleRdReal ? consoleImg.b.read : 0;
  method ConsolePos consolePos() = consolePosReg;
  method Action setConsolePos(ConsolePos p);
    consolePosReg <= p;
  endmethod

  // THE SWITCHES ARE SCANNED, NOT CONSUMED -- p.150 calls them "the
  // three words scanned from the switches", and a second READ gets
  // the same three.  So there is no position to advance here, which
  // is the whole difference from the card reader two methods up.
  method Word64 consoleSwitchWord(ConsoleSwitchIndex i);
    Word64 s2 = switchImg[2];
    case (i)
      0: return keyLightsNow;
      1: return switchImg[1];
      // p.152 and p.156: the pot bytes' leading zeros, and the byte the
      // console provides itself.
      2: return { s2[63:32], 1'b0, s2[30:24], 1'b0, s2[22:16], 1'b0, s2[14:8],
                  kbdEnabled ? 8'hFF : conCodeEnd };
      default: return 0;
    endcase
  endmethod
  // THROUGH commitConsole SINCE 2026-11-30, so an operator can change a
  // switch in the middle of a run (the bench's rule also reads the PC,
  // which a direct register write here would conflict with).
  method Action setConsoleSwitchWord(ConsoleSwitchIndex i, Word64 v);
    conSwW.wset(tuple2(i, v));
  endmethod

  method Action setConsoleKeysNeutral(Word64 mask);
    conNeutW.wset(mask);
  endmethod
  method Action operatorConsoleKey(ConsoleKey k);
    conKeyW.wset(k);
    // p.150: SIGNAL and ENTER generate a channel signal; END and ERASE do not.
    if (k == ConKeySignal || k == ConKeyEnter) sigW.wset(chanConsole);
  endmethod
  method Action operatorType(Bit#(8) code);
    conTypeW.wset(code);
  endmethod
  method Action consoleSwitchesRead(Bool readEnds);
    conSwRdW.wset(readEnds);
  endmethod
  method Action consoleReadEnded();
    conRdEndW.send;
  endmethod
  method Bool consoleKbdReady() = kbdWordDone;
  method Word64 consoleKbdWord() = kbdWordReg;
  method KbdTerm consoleKbdTerm() = kbdTermReg;
  method Action consoleKbdTake();
    conTakeW.send;
  endmethod
  method Bool consoleKbdEnabled() = kbdEnabled;
  method Bool consoleKbdInUse() = kbdEnabled || kbdActive || kbdWordDone;
  method Bit#(2) consoleOutWords() = conOutWord;
  method Action consoleWriteBegin();
    conBeginW.send;
  endmethod
  method Action consoleControl(Bit#(9) code);
    conCtlW.wset(code);
  endmethod
  method Word64 consoleKeyLights() = keyLightsNow;
  method Word64 consoleNumDisplay() = numDisplay;
  method Bit#(32) consoleBinLights() = binLights;
  method Bool consoleWaitLight() = waitLight;
  method Bool consoleEnterLight() = kbdActive;
  method Bool consoleReservedLight() = reservedLt;
  method Bool consoleCheckLight() = checkLt;
  method Bit#(16) consoleGongs() = gongCount;

  method ControlWord readChanCW(WordAddr ch);
    // BIT 18 IS THE UNIT'S, never the program's: printed p.107, "Unit Ready.
    // This bit is on whenever the unit is in condition to accept an
    // instruction from the computer or is executing an operation."  The
    // reader, the printer and the console always are, here.  (Until
    // 2026-12-28 these gave the bit the last control word from storage had:
    // decks/mvm_unit_ready.strap.)
    case (kindOf(ch))
      DevReader:  return cwReady(readerCW);
      DevPrinter: return cwReady(printerCW);
      DevTape:    begin
                    // bit 18 is the SELECTED unit's (p.107, p.120)
                    ControlWord c = tapeCW;
                    c.unitReady = tapeReady[tapeUnit];
                    return c;
                  end
      DevDisk:    return diskCW;
      DevConsole: return cwReady(consoleCW);
      // An exchange channel with no unit: LOCATE, RELEASE and COPY CONTROL
      // WORD get here (StretchExecute).  Unit Ready is off (p.107), no data
      // transfer was ever accepted, and what is left is the EOP a RELEASE
      // gave and the SEOP of a LOCATE that nothing will end.
      default: begin
                 ControlWord c = unpack(0);
                 c.eop  = nuEop[ch[4:0]];
                 c.seop = nuSeop[ch[4:0]];
                 return c;
               end
    endcase
  endmethod
  method Action writeChanCW(WordAddr ch, ControlWord cw);
    cwW.wset(tuple2(ch, cw));
  endmethod
  method Bool unitlessBusy(WordAddr ch) = nuBusy[ch[4:0]] == 1;
  method Action unitlessLocate(WordAddr ch);
    nuLocW.wset(ch);
  endmethod
  method Maybe#(WordAddr) unitlessStatus();
    if (nuEop == 0) return tagged Invalid;
    else return tagged Valid (32 + zeroExtend(pack(countZerosLSB(nuEop))));
  endmethod
  method Action clearStatus(WordAddr ch);
    clrW.wset(ch);
  endmethod
  method Action iplReset();
    iplResetW.send;
  endmethod
  method Maybe#(WordAddr) channelSignalled();
    if (readerCW.cs == 1)       return tagged Valid chanReader;
    else if (printerCW.cs == 1) return tagged Valid chanPrinter;
    else if (tapeCW.cs == 1)    return tagged Valid chanTape;
    else if (consoleCW.cs == 1) return tagged Valid chanConsole;
    else                        return tagged Invalid;
  endmethod
  method Action operatorSignal(WordAddr ch);
    sigW.wset(ch);
  endmethod
  method Action selectTapeUnit(Bit#(3) unit);
    tapeUnit <= unit;
  endmethod
  method Action setTapeUnitsReady(Bit#(8) mask);
    readyMaskW.wset(mask);
  endmethod
  method Action operatorReadyTape(WordAddr ch, Bit#(3) unit);
    readyUnitW.wset(unit);
    sigW.wset(ch);
  endmethod
  method Action tapeRewind(Bool unload);
    rewindW.wset(tuple2(unload, tapeUnit));   // read here: LOCATE writes it
  endmethod
  method Action tapeClock();
    tapeClkW.send;
  endmethod
endmodule

endpackage
