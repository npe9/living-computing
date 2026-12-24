#!/usr/bin/env python3
"""check_fortran_iocs_tape.py -- plan R3d item 4, first slice: CHITRAN's
decimal tape read THROUGH MCP.  The GO,FORTRAN job of check_bss_mcp_go.py
(MCP's own job control, resume load and dispatcher, from the post-IPL core
image) with CHITRAN's tape IOD on TWS ahead of the compiled program:

    B   5D   IOD,TAPE,,,,EVEN,,SAVE      (reference number 1, exit void)
    B        REEL,PUL04156               (printed: REEL,PUL -- see THE REEL)

IBM's job control takes them (MEASURED, PC log 2026-12-03): YIODSO strings
them, YC4C9 -> DECODE (LDECOD), TASIGN assigns channel 34 unit 2 (the
MOUNT message), TMOVE builds the PP's I/O tables, then resume load.

*MAIN* branches to IOCS (decks/fortran_lib iocs_fmt, iocs_out, iocs_in
and iocs_tape) and replays CHI's two tape reads of sample 1 (deck lines
118 and 120):

    READ(TAPE,100) IDENT          FORMAT(10A8)
    READ(TAPE,FORM)(OBSERV(I),I=1,NOBS)

then, as CHITRAN's main does after each transformation (line 72), and as
the next transformation's CHI then reads sample 1 again:

    REWIND TAPE                   (IOREW -> FIOREW -> IOTREW: MCP's $REW)
    READ(TAPE,100) IDENT          (again)
    READ(TAPE,FORM)(OBSERV(I),I=1,NOBS)

with TAPE = 5.  IOCS's FIOGET for unit 5 is iocs_tape.strap's IOTGET: the
first operation gives MCP's own $CHEX with IOCS's table of exits, then each
record is $RD and $WAIT through MCP, and its frames become the A8 record
IOCS's FORMAT scanner reads.  Then the DATA check's MEAN and STANDARD
DEVIATION of sample 1 (CHI lines 122-150) are printed by iocs_out under
FORMAT 30.  See docs/reading_notes/fortran_bss_plan.md "R3d item 4" for
the readings and the CHOSEN rules, and decks/fortran_lib/README.md.

NOT RE-RUN SINCE 2026-12-24.  iocs_fmt, iocs_in, iocs_tape, iocs_scr and
iocs_bin have changed (fortran_bss_plan.md "R3d item 5": WRITE, END FILE,
BACKSPACE, the scale factor, input rounded to the nearest word), and this
deck gained the hooks FIOEFL, FIOBSP and FIOEOF.  The program and every tamper
ASSEMBLE; the run needs the MCP bench, which the functional emulator has not.

THE ORACLES.
  - IDENT = "SAMPLE NO. 1", the tape's first record, exactly (A8).
  - Every observation within 1 unit of the decimal punched on the tape,
    under the run-time FORMAT (8F10.0); the count NOBS of the data card.
  - The DATA check, test 1: CHITRAN's printed output line 29 (FORMAT 30,
    MEAN and SD), computed on the model from the values MCP read.
  - After the REWIND, IDENT is "SAMPLE NO. 1" again and the 150
    observations are bit for bit the first read's (without the rewind
    the tape would give sample 2).
  - MCP's path, from the trap log, each trap named by its parameter
    half-word: CHEX RD RD RET WAIT, then RD RET WAIT for each further
    record (MEASURED shape: the first $RD is held at KNOGO until the
    operator readies the unit at KCHOPN, and the PP gives it again; each
    record's end runs IOTOE's exit before the PP reaches its $WAIT, the
    KWAIT -> KPASS path in the PC log); every $RET from IOTOE's NORMAL
    exit word; EOP alone in IOTOE+1 after the last wait; IOTOE word 0
    holds reference number 1 (MCP's); FIOREF marked; no tape word
    written; FLIBER never reached; the console's MOUNT message names
    channel 34 unit 2.  After the last record: REW, then one $RET from
    IOTOE's SIGNAL exit (word 4: C22-6678-1 p.45, $REW's status is CS,
    "$REW completed and new tape at load point"), then RD RET WAIT for each
    record again (MEASURED 2026-12-03, 124 traps).

SMAXUB IS IBM'S (2026-12-03, R3d item 4 third slice).  Until then it was
planted here as the go job's CHOSEN LIM card's conversion would leave it.
The go job now runs its stage 2: the PC area's LIM card `LIM,200000,214513`
goes through YC4B5 -> UNCODE 2.0 -> YLIMC, whose p.272 l.45 writes SMAXUB =
SMCP (214514.00); nothing after it writes the word, and TMOVE (p.431
ll.41-45) takes this job's IOD with it.  Checked at the stop.

SCAFFOLD (each labelled where it is built):
  - the IOD and REEL cards on TWS (and in BSS's input, so its table counts
    them, as BSS counts any B card): the compiler chain would leave them;
  - IOCS and its driver in PP core at IOCS_AT (the library IOCS* is lost;
    the loaded LBIOCS* is check_bss_example4's stub), entered from *MAIN*'s
    body, B to IOCS_AT.  Since 2026-12-03 the bench parks it at IOCS_STASH
    and the go job's stub moves it to IOCS_AT as the BSS processor is
    entered (G.INSTALL): stage 3's PP clear now reaches 214513 (below);
  - nothing a card carries is planted (THE SYSTEM READER, below; with
    R3D4_READER=0, the old seam, NOBS, FORM and TAPE are).  The unit-10
    leg is not replayed: line 45's WRITE(10) and CHI's line 116 READ(10)
    (no disk IOD in this job's FIOTAB), so CHI's NOBS is sample 1's word
    as its card was read at line 43 (per-sample words, else the DO 200
    loop would leave sample 2's 125);
  - FIOPUT a capture (the DATA check's line is not printed through $SPR);
  - THE REEL: tape 4156 is unit 2's own reel ($STRETCH_TAPE_2, per-unit
    reels since 2026-12-04, StretchIO "THE REELS"); OUTPT, unit 0, is the
    common reel, blank (with R3D4_READER=0: one reel, tape 4156, for every
    unit, as before).  Tape 4156: each record its 80
    BCD frames packed 6 bits each from bit 0, eight words, the last 32
    bits zero (Reference Manual printed p.130; the read count is SCAFFOLD,
    iocs_tape.strap's header).  The operator readies unit 2 at KCHOPN.
  - THE REEL CARD's number, CHOSEN: printed p.46 (PDF p.50, read in the
    ink at 200 dpi) is `REEL,PUL`, nothing after it.  MCP takes a blank
    reel number for a scratch reel (p.429 l.25 "BYPASS PROTECTION IF
    SCRATCH"), so the first $RD fakes EPGK (p.184 l.5): MEASURED,
    R3D4_TAMPER=printedreel.  04156 is this project's name for the tape,
    not printed anywhere we hold.

  - THE REWIND'S CHANNEL SIGNAL (second slice).  The model's REWIND ends
    at once and sends no CS (bsv/StretchIO.bsv); RefMan printed p.132 has
    the unit not ready while it rewinds, then ready with a CS.  The bench
    readies unit 2 (ready and CS) at the first arrival at IOTRW2,
    IOTREW's return from $REW.  Without it (R3D4_TAMPER=nocs) MCP holds
    the next $RD (p.177 l.41, the REW bit) and the PP gives it again and
    again.
  - R3D4_TAMPER=limtws (MEASUREMENT, plan R3d item 4 "the LIM card",
    taken before stage 2 was run, not re-run since): a
    LIM card on TWS ahead of the IOD card, SMAXUB not planted.  With
    R3D4_STOP=YIDCER the run stops at YIDCER (020454.00) after 2,744,171
    cycles: YIO's UNCODE (disposition 4.0) refuses a LIM card (MCP listing
    p.271 ll.9-15), so a LIM card on TWS can not set SMAXUB.  12 FAIL.
  - THE TRAP LOG: the go job's stub logs 64 traps; this test lengthens
    PTRL to 200 traps in its own assembly (install(); 160 until step 4).

R3D4_TAMPER (measurement only) names an injection; R3D4_PCLOG, R3D4_STOP,
R3D4_OPER, R3D4_STEPS and R3D4_KEEP are diagnosis knobs; R3D4_SCRPROBE=1
(=nocs: no reader CS) loads FORM and the control card in the reader, readies
it at DSTART and gives a raw $SCR of two cards first (plan R3d item 4, the
system reader).  MEASURED 2026-12-03: the spooler reads both cards and its
scan VSCAN (MCP p.217) skips them (no B in column 1: no JOB/COMD card), and
the $SCR waits at p.224 l.17's DRIO, never returning (the input program
never saw this job's JOB and TYPE cards: stage 1's $SCR is a stub).

THE SYSTEM READER (2026-12-04, R3d item 4, the system reader, steps 2-3;
the default; R3D4_READER=0 is the old seam).  The job comes from the
reader through MCP's own input program (check_bss_mcp_go.FROM_READER):
JOB,CHITRAN and TYPE,GO,FORTRAN, then CHITRAN's FORM card and control card
(the refill at the spooler's wait, 224526.00).  *MAIN* first replays
CHITRAN's main lines 22 and 25:
    READ 400,FORM                                 FORMAT(10A8)
    READ 100,NOSAM,TAPE,GROUP,NOTRAN,(IT(I),I=1,NOTRAN)   FORMAT(16I5)
through iocs_scr.strap's IOSGET (FIOGET) and MCP's $SCR, then the tape
reads above with TAPE as read.
STEP 4 (2026-12-04, plan "the system reader, step 4"): ALL six data
cards.  After line 25 the replay takes lines 29, 30 and 35 on the values
read (GROUP+1 = 1 or NOSAM = 1 skips the pool cards), then
    37  READ 400,POOLID                           FORMAT(10A8)
    39  READ 101,INTOVP,NOINTP,(INTERP(L),L=1,NOINTP)   (5X,15I5/((16I5)))
    41-45  DO 200 I=1,NOJOBS: READ 100,NOBS,INTOV,NOINT,(INTER(L),L=1,
           NOINT); NOBSA(I)=NOBS          (each sample into its own words)
and the tape reads take NOBS = 150 from sample 1's card.  The deck is JOB,
TYPE and the six cards, 120 words; the reader keeps its 32 words and is
refilled with two cards at each of the first three arrivals at 224526.00,
each after MCP typed SERVICE THE CARD READER (MEASURED: three times, each
refill after the previous load's EE/EOP report).  TDONE after 9,260,305
cycles (7,994,687 before step 4: the four more $SCRs, two more refills and
the spooler's reading of them, +1,265,618).  The trap log is lengthened
to 200 traps (160 were full).  a $SPR line of BSS's (the eleventh the stub counts, MEASURED) becomes a $W to
OUTPT (the job's spool lines fill the buffer): it is held until the
operator readies unit 0 at KCHOPN and then written to the common reel.
fortran_bss_plan.md "steps 2-3 with per-unit reels: DONE".
CHECKED, besides the oracles above: six $SCRs before $CHEX; FORM is the
FORM card in A8; NOSAM..IT(2) the control card's integers, IT(3) untouched;
POOLID card 3 in A8; INTOVP, NOINTP, INTERP(1) = 5, 1, 40, INTERP(2)
untouched; each sample's NOBS, INTOV, NOINT, INTER and NOBSA(I); NOBS =
150; SERVICE THE CARD READER typed three times (a count only: it still
passes under norefill3, and fails only in the early-stop injections); the
trap log not full;
OUTPT gets a label, a tape mark and one 150-word print record from the
load point and tape 4156 nothing; the reader's reports and the operator
actions.  Also IOSTAB, word for word, against Appendix F's punches
(strap/cards.py) and a8.py's A8 codes, before any bench runs.
INJECTIONS (OBSERVED 2026-12-04 on step 4, R3D4_TAMPER; control: 0 FAIL,
TDONE after 9,260,305 cycles; each run alone):
  swapsamp -- the two samples' control cards swapped in the reader deck
              only: 6 FAIL -- the observations (NOBS = 125: 25 left 0),
              the DATA check, MCP's path (17 records), both DO 200 checks,
              NOBS = 150.  TDONE after 8,931,284 cycles.
  poolcards -- card 3's first character T, card 4's INTERP(1) 41, in the
              reader deck only: 2 FAIL, as predicted -- POOLID and READ
              101.  TDONE after 9,261,699 cycles.
  ptrl160  -- the trap log at its old 160 traps: 1 FAIL, as predicted --
              the trap log filled (160 of 160); every other check passed.
  norefill3 -- no third refill: 15 FAIL -- the fifth $SCR is never
              answered, the spooler waits at 224527.00 (p.224 l.17's
              DRIO) to the step cap (12M); TDONE, IDENT, observations,
              DATA, path, $RET exits, EOP, IDENT after REWIND, IOTOE word
              0, FIOREF, both DO 200 checks, NOBS, the reader's reports,
              the operator actions.
  mcpop    -- the stub sends an operation from MCP's own code (STIC at or
              above SMCP) to its BADOP, not SIFAE (check_bss_mcp_go
              READER_OP_TO_SIFAE False): 23 FAIL, every bench check but
              FLIBER, the re-read's bit-for-bit compare (both reads empty),
              SMAXUB and the trap log -- STOPC 4 at STIC 222266.00, BADOPX
              op 1.32 ($W, p.204 l.9), after 4,212,339 cycles: the BLOCKED
              stop of plan "step 2: MEASURED", as predicted.
  onereel  -- one reel (tape 4156) for every unit, the model before
              per-unit reels: 7 FAIL -- FLIBER reached (ERRN 1), IDENT,
              the observations, the DATA check, MCP's path, every $RET,
              IDENT after the rewind: the print record (152 words) is
              written over tape 4156's first records.  (Re-run on step 4:
              the same 7; before step 4 also 7.)
  nositio  -- the stub's interruption table without SIT's channel entries
              (9-13): 23 FAIL (17 before step 4; the 6 new step-4 card
              checks fail too), the same set as mcpop -- the stub's BADI
              takes the CS (indicator 13) at 222265.40 (STOPC 3).
  earlyret -- the stub returns to the BSS processor on any $RET from MCP
              (as before 2026-12-04): 23 FAIL, the same set -- a $RET
              of MCP's print code after the held $W (stage 7's AFTER_W:
              222572.40, 222574.40) resumes the BSS processor early and it
              takes Address Invalid (STOPC 3 at 222574.40 after 4,218,430
              cycles; 4,214,190 before step 4).
The other R3D4_TAMPER entries above were measured with the old seam.
  iostab -- OBSERVED 2026-12-04: the '(' entry given ')''s A8 code in the
            assembled source: that check FAILs (1), and the test exits.

INJECTIONS, OBSERVED 2026-12-03, THIRD SLICE (SMAXUB from the go job's
stage 2; control run 0 FAIL):
  smaxub   -- now the go job's image tamper ylimc45: p.272 l.45's
              SV,$11,SMAXUB a NOP, so stage 2 leaves SMAXUB 0; IOCS is
              never entered and the run hits the step cap (12M); TMOVE's
              reject (p.431 l.45, the first slice's PC log) not re-traced.
              FAIL: TDONE stop, IDENT, observations, DATA line, path, $RET
              exits, EOP status, IDENT after REWIND, IOTOE word 0, FIOREF
              mark, SMAXUB.  (11)

INJECTIONS, OBSERVED 2026-12-03, SECOND SLICE (REWIND; each run alone on
the second-slice test; every other check passed; control run 0 FAIL):
  norew    -- IOTREW's $REW replaced by NOPs: the re-read gets sample 2;
              no signal-exit $RET (the bench's CS is ignored, no REW bit).
              FAIL: path, $RET exits, IDENT after REWIND, observations
              after REWIND.  (4)
  nocs     -- no channel signal after the rewind: REW, then the $RD given
              97 times (held at p.177 l.41, given again) until the trap log
              fills; step cap.  FAIL: TDONE stop, path, $RET exits, IDENT
              after REWIND, observations after REWIND.  (5)
  fiorew   -- the deck's FIOREW pointed at IOERR: REWIND TAPE fails loud,
              FLIBER, no re-read.  FAIL: FLIBER, path, $RET exits, IDENT
              after REWIND, observations after REWIND.  (5)

INJECTIONS, OBSERVED 2026-12-03, FIRST SLICE (on the first-slice test,
before the REWIND and its checks existed; NOT re-run on the second slice,
where the re-read checks may add to these sets):
  nochex   -- IOTGET's $CHEX removed: MCP calls RD RD, then no stop in 12M
              cycles.  FAIL: TDONE stop, IDENT, observations, DATA line,
              path, $RET normal, EOP status, IOTOE word 0.  (8)
  nowait   -- the $WAIT removed: calls CHEX RD RD RET, then RD RET per
              record; values still right (the read ends before the
              convert).  FAIL: path only.  (1)
  frame8   -- frames stepped by 8 bits: FLIBER after 2 records.  FAIL:
              FLIBER, IDENT, observations, DATA line, path.  (5)
  refno    -- FIOREF's reference 2 (12B's): $CHEX given, then no stop.
              FAIL: TDONE stop, IDENT, observations, DATA line, path,
              $RET normal, EOP status, IOTOE word 0, FIOREF mark.  (9)
  unit     -- FIOREF's unit 6: no entry, IOTERR -> FLIBER, no MCP call.
              FAIL: FLIBER, IDENT, observations, DATA line, path, $RET
              normal, EOP status, IOTOE word 0, FIOREF mark.  (9)
  smaxub   -- (then: SMAXUB not planted; now the third slice's, above)
              TMOVE rejects the job (p.431 l.45), IOCS
              never entered, no stop.  FAIL: TDONE stop, IDENT,
              observations, DATA line, path, $RET normal, EOP status,
              IOTOE word 0, FIOREF mark.  (9)
  printedreel -- the printed `REEL,PUL`: calls CHEX RD RD RET WAIT, status
              EPGK (10000), FLIBER; the MOUNT message has no number.
              FAIL: FLIBER, IDENT, observations, DATA line, path, $RET
              normal, EOP status, MOUNT message.  (8)
"""
import os
import re
import sys
import tempfile
from decimal import Decimal as D

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "strap"))
sys.path.insert(0, HERE)
import check_bss_mcp_go as G                           # noqa: E402
import check_bss_example4 as ex4                       # noqa: E402
import cards                                           # noqa: E402
import iocd                                            # noqa: E402
from strap_asm import assemble                         # noqa: E402
from check_fortran_iocs_out import (a8_words, fword, iword, statements,   # noqa: E402
                                    format_text, decode_line, DECK)
from verify_problem_4_fp import fp_value, units        # noqa: E402

LIBDIR = os.path.join(HERE, "..", "decks", "fortran_lib")
FRAGMENTS = ["iocs_fmt.strap", "iocs_out.strap", "iocs_in.strap", "iocs_bin.strap",
             "iocs_tape.strap", "iocs_scr.strap"]
IOCS_AT = 0o150000          # CHOSEN: PP core below the BSS processor (200000)
IOCS_STASH = 0o260000       # SCAFFOLD: where the bench parks IOCS until the go
                            # job's stub moves it to IOCS_AT (G.INSTALL)
TAPE_UNIT = 5               # CHITRAN's data card: TAPE = 5
REF_5D = 1                  # p.25 rule 3: 2D, 3D are pseudo-IODs
REC_WORDS = 8
TAMPER = os.environ.get("R3D4_TAMPER", "")
PTRL_WORDS = 3 * (160 if TAMPER == "ptrl160" else 200)   # the trap log: 200
                            # traps of 3 words (160 was full with step 4's six
                            # $SCRs, MEASURED 2026-12-04; ptrl160 the injection)
# THE SYSTEM READER (R3d item 4, steps 2-3): the job from the reader
# (check_bss_mcp_go.FROM_READER), FORM and the control card read through
# IOSGET / MCP's $SCR, OUTPT and tape 4156 two reels (per-unit reels).
# The default since 2026-12-04; R3D4_READER=0 is the old seam (FORM, TAPE
# planted, the job started at YC4B5 from stage 1's state, one reel).
READER = os.environ.get("R3D4_READER", "1") == "1"

fails = 0


def check(label, ok):
    global fails
    print(("PASS " if ok else "FAIL ") + label)
    if not ok:
        fails += 1


def iod_cards():
    """The tape IOD and its REEL card, as the processor punches them for
    MCP (C22-6678-1 pp.8-11): reference number in 63-66, the void exit as
    000000 in 67-72 (C22-6751 p.25: the field is deleted)."""
    iod = iocd.iod_card_text("5D", "TAPE", "", ["", "", "EVEN", "", "SAVE"],
                             ref_number=REF_5D, absolute_exit=0)
    # CHOSEN: the container number 04156 (this project's name for the tape).
    # The printed card is `REEL,PUL`, no number; TMOVE takes a blank number
    # for a scratch reel (p.429 l.25 "BYPASS PROTECTION IF SCRATCH"), keeps
    # the system bit, and the first $RD fakes EPGK (p.184 l.5): MEASURED,
    # R3D4_TAMPER=printedreel.  With a number, an unlabelled reel resets the
    # system bit (p.429 ll.36-38) and RVFY skips the verify (p.183 ll.5-10).
    reel = iocd.reel_card_text(["PUL" if TAMPER == "printedreel" else "PUL04156"], REF_5D)
    return iod, reel


def text_cols(text):
    """A text card as its 80 twelve-bit columns (cards.card_words' order)."""
    ws = cards.card_words(text)
    bits = 0
    for w in ws:
        bits = (bits << 64) | w
    return [(bits >> (12 * (79 - i))) & 0o7777 for i in range(80)]


def install():
    """Patch the go job: the IOD and REEL cards ahead of *MAIN*'s cards
    (BSS's input and TWS alike), and *MAIN*'s body a branch to IOCS."""
    iod, reel = iod_cards()
    cols = [text_cols(iod), text_cols(reel)]
    if TAMPER == "limtws":
        # MEASUREMENT ONLY: a LIM card on TWS ahead of the IOD card, as the
        # go job's CHOSEN `LIM,200000,214513` (C22-6678-1 p.8: B in column
        # 1, the statement from column 10, subfields split by the 0-3-8
        # punch), with SMAXUB not planted.  See the header.
        sep = iocd.IOD_SUBFIELD_SEPARATOR
        lim = ("B" + " " * 8 + sep.join(["LIM", "%o" % G.LIM_A, "%o" % G.LIM_B])).ljust(80)
        cols[:0] = [text_cols(lim)]
    assert ex4.card_words(cols[-2]) == cards.card_words(iod)
    orig_build = ex4.build

    def build(subs=ex4.SUBS, lib=ex4.LIB, upper=None, mangle=None):
        def mg(decks):
            decks[0][:0] = cols
            if mangle:
                mangle(decks)
        return orig_build(subs, lib, upper, mg)
    ex4.build = build

    def tws_cards():
        # check_bss_mcp_go.tws_cards rebuilds the cards from the stubs and
        # compares them with the deck's input; the IOD and REEL cards lead.
        decks = [ex4.punch(ex4.stub_source(*s)) for s in G.go_subs()]
        decks[0][:0] = cols
        fb = ex4.punch(["        PUNREL", "        FEND"])
        cs = [ex4.card_words(c) for d in decks for c in d] + [ex4.card_words(c) for c in fb]
        src, _exp = ex4.build(G.go_subs())
        lines = src.splitlines()
        k = lines.index("TWS     SYN, $")
        words = []
        for k2, cw in enumerate(cs):
            while len(words) < ex4.tws_offset(k2):
                words.append(0)
            words += cw
        got = [int(x.split("(16)")[1], 16) for x in lines[k + 1:k + 1 + len(words)]]
        assert got == words, "TWS: not the deck's own input"
        return cs
    G.tws_cards = tws_cards
    G.MAIN_BODY = {0: ["B,(8)%o.0" % IOCS_AT, "NOP"]}
    # The go job's trap log (its stub, check_bss_mcp_go STAGE 3-6) holds 64
    # traps; the rewind and the re-read need about 130.  In this test's own
    # assembly only, PTRL is lengthened to PTRL_WORDS (bench SCAFFOLD; the
    # stub's own layout moves, its code does not change).
    orig_asm = G.assemble

    def asm(src):
        if "PTRL    DRZ(BU,64),192\n" in src:
            assert src.count("PTRL+192.0") == 1
            src = src.replace("PTRL    DRZ(BU,64),192\n", "PTRL    DRZ(BU,64),%d\n" % PTRL_WORDS)
            src = src.replace("PTRL+192.0", "PTRL+%d.0" % PTRL_WORDS)
        return orig_asm(src)
    G.assemble = asm


def reel_words():
    """Tape 4156, record by record: 80 frames of six-bit BCD (the A8 code
    of the 48-character set, strap2/a8.py, less its two zero bits)."""
    from strap2.a8 import A8
    out = []
    for line in open(DECK + ".tape4156"):
        t = line.rstrip("\n").ljust(80)
        assert len(t) == 80
        bits = 0
        for c in t:
            assert A8[c] < 64
            bits = (bits << 6) | A8[c]
        bits <<= 64 * REC_WORDS - 480
        out += [(bits >> (64 * (REC_WORDS - 1 - i))) & ((1 << 64) - 1) for i in range(REC_WORDS)]
    return out


def iocs_program(data, fm30, nobs):
    """The driver and IOCS, absolute at IOCS_AT (SCAFFOLD placement)."""
    chi = statements(77, 259)
    fc = {k: format_text(v) for k, v in chi.items() if v.lstrip().startswith("FORMAT")}
    assert fc["100"] == "(10A8)"

    def call(tv, a1, a2="0", label=None):
        return ["        CNOP", "        LVI, $15, $+1.0", "        B, " + tv,
                "%-7s VF, %s; VF, %s" % (label or "", a1, a2)]
    L = ["        SLC, (8)%o.0" % IOCS_AT,
         "DSTART  B, DGO",
         "TDONE   B, TDONE                    !the bench stops here"]
    L += ["DGO     NOP"]
    if os.environ.get("R3D4_SCRPROBE"):     # diagnosis only: a raw $SCR of 2 cards
        L += ["        B, $MCP", "        , $SCR", "        , RDBUF", "        , 2.0",
              "SCRM    , 0", "        B, SCREND",
              "        LI(BU,18), 1", "        ST(BU,18), SCRF", "        B, SCRX",
              "SCREND  LI(BU,18), 2", "        ST(BU,18), SCRF", "SCRX    NOP"]
    if READER:
        # THE SYSTEM READER (R3d item 4 step 3): CHITRAN's main lines 22 and
        # 25, READ 400,FORM (FORMAT(10A8)) and READ 100,NOSAM,TAPE,GROUP,
        # NOTRAN,(IT(I),I=1,NOTRAN) (FORMAT(16I5)), a2 = 0: the system
        # reader, iocs_scr.strap's IOSGET through MCP's $SCR.
        L += call("IORS", "C400") + \
            sum([call("IORI", "FORM+%d.0" % k) for k in range(10)], []) + call("IORE", "0")
        L += call("IORS", "C100M") + call("IORI", "NOSAM") + call("IORI", "TAPE") + \
            call("IORI", "GROUP") + call("IORI", "NOTRAN")
        L += ["        L(BU,38), NOTRAN+0.12", "        ST(BU,19), LCNT", "        LV, $3, LCNT",
              "        LVI, $2, IT",
              "LP0     KVI, $3, 0", "        BXE, LQ0", "        SV, $2, LA0"] + \
            call("IORI", "0", label="LA0") + \
            ["        V+I, $2, 1.0", "        V-I, $3, 1", "        B, LP0", "LQ0     NOP"]
        L += call("IORE", "0")
        # Step 4 (fortran_bss_plan.md "the system reader, step 4"): lines 29,
        # 30 and 35 on the values read -- GROUP+1 = 1, or NOSAM = 1 (GROUP > 1
        # then becomes 1), skips the pool cards (to 201).  Lines 27, 28 and 31-34
        # (GROUP > 3) are not replayed: the read GROUP does not take them.
        L += ["        L(BU,38), GROUP+0.12", "        ST(BU,19), LCNT", "        LV, $3, LCNT",
              "        V+I, $3, 1", "        KVI, $3, 1", "        BXE, G201",
              "        L(BU,38), NOSAM+0.12", "        ST(BU,19), LCNT", "        LV, $3, LCNT",
              "        KVI, $3, 1", "        BXE, G201"]
        # line 37 READ 400,POOLID; line 39 READ 101,INTOVP,NOINTP,(INTERP(L),
        # L=1,NOINTP) under FORMAT(5X,15I5/((16I5)))
        L += call("IORS", "C400") + \
            sum([call("IORI", "POOLID+%d.0" % k) for k in range(10)], []) + call("IORE", "0")
        L += call("IORS", "C101") + call("IORI", "INTOVP") + call("IORI", "NOINTP")
        L += ["        L(BU,38), NOINTP+0.12", "        ST(BU,19), LCNT", "        LV, $3, LCNT",
              "        LVI, $2, INTERP",
              "LPP     KVI, $3, 0", "        BXE, LQP", "        SV, $2, LAP"] + \
            call("IORI", "0", label="LAP") + \
            ["        V+I, $2, 1.0", "        V-I, $3, 1", "        B, LPP", "LQP     NOP"]
        L += call("IORE", "0")
        # 201 DO 200 I=1,NOJOBS (NOJOBS = NOSAM, line 17's EQUIVALENCE):
        # line 43 READ 100,NOBS,INTOV,NOINT,(INTER(L),L=1,NOINT), line 44
        # NOBSA(I)=NOBS.  Each sample's card into its own words (SNOBSs ..
        # SINTRs): SCAFFOLD for line 45's WRITE(10) record, which CHI's
        # line 116 READ(10) gives back (no disk IOD in this job's FIOTAB).
        # The replay holds two samples; NOSAM > 2 fails loud (FLIBER).
        L += ["G201    L(BU,38), NOSAM+0.12", "        ST(BU,19), LCNT", "        LV, $4, LCNT"]
        for sm in range(2):
            L += ["        KVI, $4, 0", "        BXE, D200X"]
            L += call("IORS", "C100M") + call("IORI", "SNOBS%d" % sm) + \
                call("IORI", "SINTV%d" % sm) + call("IORI", "SNINT%d" % sm)
            L += ["        L(BU,38), SNINT%d+0.12" % sm, "        ST(BU,19), LCNT",
                  "        LV, $3, LCNT", "        LVI, $2, SINTR%d" % sm,
                  "LPS%d    KVI, $3, 0" % sm, "        BXE, LQS%d" % sm,
                  "        SV, $2, LAS%d" % sm] + \
                call("IORI", "0", label="LAS%d" % sm) + \
                ["        V+I, $2, 1.0", "        V-I, $3, 1", "        B, LPS%d" % sm,
                 "LQS%d    NOP" % sm]
            L += call("IORE", "0")
            L += ["        L(BU,64), SNOBS%d" % sm, "        ST(BU,64), NOBSA+%d.0" % sm,
                  "        V-I, $4, 1"]
        L += ["        KVI, $4, 0", "        BXE, D200X", "        B, FLIBER"]
        # CHI's line 116 READ(10)NOBS,...: record 1, sample 1's as written
        # (SCAFFOLD, above).
        L += ["D200X   L(BU,64), SNOBS0", "        ST(BU,64), NOBS"]
    L += call("IORS", "C100", "TAPE") + \
        sum([call("IORI", "IDENT+%d.0" % k) for k in range(10)], []) + call("IORE", "0")
    L += call("IORS", "FORM", "TAPE")
    L += ["        L(BU,38), NOBS+0.12", "        ST(BU,19), LCNT", "        LV, $3, LCNT",
          "        LVI, $2, OBS",
          "LP1     KVI, $3, 0", "        BXE, LQ1", "        SV, $2, LA1"] + \
        call("IORI", "0", label="LA1") + \
        ["        V+I, $2, 1.0", "        V-I, $3, 1", "        B, LP1", "LQ1     NOP"]
    L += call("IORE", "0")
    # the DATA check, CHI lines 122-150, for sample 1 (X)
    L += ["        L(N), NOBS", "        ST(U), FNOBS",
          "        L(BU,64), ZERO", "        ST(BU,64), SUM", "        ST(BU,64), SUM2",
          "        LV, $3, LCNT", "        LVI, $2, OBS",
          "LP2     KVI, $3, 0", "        BXE, LQ2",
          "        L(N), SUM", "        +(N), 0($2)", "        ST(U), SUM",
          "        V+I, $2, 1.0", "        V-I, $3, 1", "        B, LP2",
          "LQ2     L(N), SUM", "        /(N), FNOBS", "        ST(U), MEAN",
          "        LV, $3, LCNT", "        LVI, $2, OBS",
          "LP3     KVI, $3, 0", "        BXE, LQ3",
          "        L(N), 0($2)", "        -(N), MEAN", "        ST(U), TMP",
          "        *(N), TMP", "        +(N), SUM2", "        ST(U), SUM2",
          "        V+I, $2, 1.0", "        V-I, $3, 1", "        B, LP3",
          "LQ3     L(N), FNOBS", "        -(N), ONE", "        ST(U), TMP",
          "        L(N), SUM2", "        /(N), TMP", "        SRT(N), $L",
          "        ST(U), SDEV"]
    L += call("IOWS", "C30") + call("IOWI", "MEAN") + call("IOWI", "SDEV") + call("IOWE", "0")
    # CHI returns; the main's line 71 IF(TAPE-2)251,300,251 takes 251 for
    # TAPE = 5 (not replayed: TAPE is planted), and line 72 is REWIND TAPE,
    # through IOREW (iocs_bin) and FIOREW to iocs_tape's IOTREW.
    L += call("IOREW", "TAPE")
    # The next transformation's CHI reads sample 1 again (lines 118, 120).
    L += call("IORS", "C100", "TAPE") + \
        sum([call("IORI", "IDENT2+%d.0" % k) for k in range(10)], []) + call("IORE", "0")
    L += call("IORS", "FORM", "TAPE")
    L += ["        LV, $3, LCNT", "        LVI, $2, OBS2",
          "LP4     KVI, $3, 0", "        BXE, LQ4", "        SV, $2, LA4"] + \
        call("IORI", "0", label="LA4") + \
        ["        V+I, $2, 1.0", "        V-I, $3, 1", "        B, LP4", "LQ4     NOP"]
    L += call("IORE", "0")
    L += ["        B, TDONE"]
    L += ["FLIBER  L(BU,18), ERRN               !SCAFFOLD error exit: count, stop",
          "        +I(BU,18), 1",
          "        ST(BU,18), ERRN",
          "        B, TDONE",
          ("FIOGET  B, IOSGET                   !the system reader: iocs_scr.strap"
           if READER else
           "FIOGET  B, IOTGET                   !the tape: iocs_tape.strap"),
          # Without READER, iocs_scr.strap's IOSGET is assembled but NOT
          # entered.  Its hook for the other units:
          "FIOGTT  B, IOTGET                   !IOSGET's other units",
          "FIOREW  B, IOTREW                   !REWIND of a decimal tape: iocs_tape.strap",
          "FIOEFL  B, IOTEFL", "FIOBSP  B, IOTBSP",
          "FIOEOF  B, IOSERR                   !no card left: fail loud",
          "FIODSK  B, IOERR                    !no disk IOD in this job's FIOTAB",
          "FIOPUT  SX, $13, PUTS13             !SCAFFOLD printer: capture the line",
          "        LV, $13, 0.0($15)"]
    for k in range(17):
        L += ["        L(BU,64), %d.0($13)" % k, "        ST(BU,64), CAP+%d.0" % k]
    L += ["        LX, $13, PUTS13", "        B, 1.0($15)"]
    words = lambda lab_, ws: ["%-7s DD(BU,64,8), (8)%022o" % (lab_ if k == 0 else "", w)  # noqa: E731
                              for k, w in enumerate(ws)]
    Dd = ["        CNOP"]
    Dd += words("C100", a8_words(fc["100"]))
    Dd += words("C30", a8_words(fm30))
    if READER:
        main = statements(9, 75)
        assert format_text(main["400"]) == "(10A8)" and format_text(main["100"]) == "(16I5)"
        Dd += words("C400", a8_words(format_text(main["400"])))
        Dd += words("C100M", a8_words(format_text(main["100"])))
        assert format_text(main["101"]) == "(5X,15I5/((16I5)))"
        Dd += words("C101", a8_words(format_text(main["101"])))
        # read from the reader, not planted
        Dd += ["FORM    DD(BU,64), 0", "        DR(N), (9)",
               "TAPE    DD(BU,64), 0"]
        for name in ("NOSAM", "GROUP", "NOTRAN"):
            Dd += ["%-7s DD(BU,64), 0" % name]
        Dd += ["IT      DD(BU,64), 0", "        DR(N), (11)"]
        for name in ("INTOVP", "NOINTP", "SNOBS0", "SINTV0", "SNINT0", "SNOBS1", "SINTV1",
                     "SNINT1"):
            Dd += ["%-7s DD(BU,64), 0" % name]
        for name, n in (("POOLID", 10), ("INTERP", 100), ("SINTR0", 100), ("SINTR1", 100),
                        ("NOBSA", 2)):
            Dd += ["%-7s DD(BU,64), 0" % name, "        DR(N), (%d)" % (n - 1)]
        Dd += ["NOBS    DD(BU,64), 0                !read: sample 1's card, line 43"]
    else:
        Dd += words("FORM", a8_words(data[0]))
        Dd += ["TAPE    DD(BU,64), (16)%016X" % iword(TAPE_UNIT)]
        Dd += ["NOBS    DD(BU,64), (16)%016X" % iword(nobs)]
    Dd += ["ONE     DD(BU,64), (16)%016X" % fword(1),
           # FIOREF (CHOSEN): one decimal tape IOD, unit 5, reference 1.0
           "FIOREF  XW, 1.0, 0, 0",
           "        DD(BU,64), (16)%016X" % iword(TAPE_UNIT if TAMPER != "unit" else 6),
           "        XW, %d.0, 0, 0" % REF_5D,
           # FIOTAB (iocs_bin's, CHOSEN): no disk IOD here (R3d item 3 step 3
           # puts CHITRAN's 12B and 10B on the model's disk)
           "FIOTAB  XW, 0.0, 0, 0"]
    for name in ("ZERO", "SUM", "SUM2", "MEAN", "SDEV", "FNOBS", "TMP", "LCNT", "PUTS13", "ERRN"):
        Dd += ["%-7s DD(BU,64), 0" % name]
    if os.environ.get("R3D4_SCRPROBE"):
        Dd += ["SCRF    DD(BU,64), 0", "RDBUF   DD(BU,64), 0", "        DR(N), (29)"]
    for name, n in (("IDENT", 10), ("OBS", nobs), ("CAP", 17), ("IDENT2", 10), ("OBS2", nobs)):
        Dd += ["%-7s DD(BU,64), 0" % name, "        DR(N), (%d)" % (n - 1)]
    src = "\n".join(L) + "\n"
    for fr in FRAGMENTS:
        src += "\n" + open(os.path.join(LIBDIR, fr)).read()
    src += "\n" + "\n".join(Dd) + "\n"
    if TAMPER == "iostab":      # '(' given ')''s A8 code in IOSTAB
        from strap2.a8 import A8
        old = "%016X  !'('" % ((cards.column_bits("(") << 52) | (A8["("] << 40))
        new = "%016X  !'('" % ((cards.column_bits("(") << 52) | (A8[")"] << 40))
        assert src.count(old) == 1
        src = src.replace(old, new)
    for old, new in TAMPERS.get(TAMPER, ()):
        assert src.count(old) == 1, (TAMPER, old, src.count(old))
        src = src.replace(old, new)
    return assemble(src)


# Injections (R3D4_TAMPER): each a one-occurrence text replacement in the
# assembled source (the fragments on disk untouched), or "unit" above.
TAMPERS = {
    "nochex": [("        B, $MCP                         !the first operation: $CHEX (p.23)\n"
                "        , $CHEX\n        , 0($5)\n        , IOTOE\n",
                "        NOP\n        NOP\n        NOP\n        NOP\n")],
    "nowait": [("        B, $MCP                         !$WAIT (p.17)\n"
                "        , $WAIT\n        , 0($5)\n",
                "        NOP\n        NOP\n        NOP\n")],
    "frame8": [("        V+, $3, IOTK6\n        V+, $6, IOTK8\n        V-I,", "        V+, $3, IOTK8\n        V+, $6, IOTK8\n        V-I,")],
    "refno": [("        XW, %d.0, 0, 0\n" % REF_5D, "        XW, 2.0, 0, 0\n")],
    # REWIND (R3d item 4, second slice)
    "norew": [("IOTRW1  B, $MCP                         !$REW (p.45)\n"
               "        , $REW\n        , 0($5)\n",
               "IOTRW1  NOP\n        NOP\n        NOP\n")],
    "fiorew": [("FIOREW  B, IOTREW ", "FIOREW  B, IOERR  ")],
}


def main():
    data = [l.rstrip("\n").ljust(80) for l in open(DECK + ".data")]
    nobs = int(data[4][:5])
    stm = statements(77, 259)
    fm30 = format_text(stm["30"])
    install()
    prog_iocs = iocs_program(data, fm30, nobs)
    sy = prog_iocs.symtab
    # IOSTAB (iocs_scr.strap, the system reader's column code) against its
    # sources: C22-6678-1 printed p.56 Appendix F's punches (strap/cards.py)
    # and the A8 codes (strap/strap2/a8.py).  Checked before any bench.
    from strap2.a8 import A8
    tab = [(cards.column_bits(ch) << 52) | (A8[ch] << 40)
           for ch, rows in cards.APPENDIX_F.items() if rows is not None]
    t0 = sy["IOSTAB"] // 64
    got = [prog_iocs.words.get(t0 + k, 0) for k in range(len(tab))]
    check("IOSTAB is Appendix F's punches (strap/cards.py) with a8.py's A8 codes, %d "
          "characters, word for word, and IOSTBN = %d" % (len(tab), len(tab)),
          got == tab and G.field(prog_iocs.words[sy["IOSTBN"] // 64], 0, 18) == len(tab))
    if TAMPER == "iostab":
        return 1
    S = G.image().symtab
    if READER:
        G.FROM_READER = True
        # R3D4_TAMPER=nositio: the stub's table without MCP's channel
        # entries; earlyret: the stub returns to the BSS processor on any
        # $RET (the first measured stop)
        if TAMPER == "nositio":
            G.ITAB_FROM_SIT = ()
        if TAMPER == "earlyret":
            G.READER_ARET_ONLY = False
        # mcpop: an operation the stub does not serve, from MCP's own code
        # (STIC at or above SMCP), goes to the stub's BADOP, not SIFAE
        if TAMPER == "mcpop":
            G.READER_OP_TO_SIFAE = False
    with tempfile.TemporaryDirectory() as tmp:
        res, S1, d1 = G.stage1(tmp)
        st = G.judge1(res, S1, d1)
        if st is None or G.fails:
            check("stage 1 of the go job (the TYPE card to KSILO)", False)
            return 1
        # SCAFFOLD, IOCS INTO PP CORE.  Since the go job's stage 2 runs
        # (2026-12-03), stage 3's resume load clears PP memory from 41 to
        # SBAPP = the LIM card's B, 214513 (p.332 ll.12-17; YL1 keeps B above
        # YMAX, C22-6728-1 p.56), so IOCS planted at IOCS_AT is cleared
        # (MEASURED: no MCP call, IDENT and the observations wrong, 9 FAIL).
        # The bench parks it at IOCS_STASH, outside PP memory, and the go
        # job's stub moves it to IOCS_AT as it enters the BSS processor,
        # after that clear; the GO phase (the BSS postprocessor, p.332 l.6
        # YARSL) clears nothing.
        iocs_end = max(prog_iocs.words)     # the driver, IOCS and its data
        G.INSTALL = (IOCS_STASH, IOCS_AT, iocs_end + 1 - IOCS_AT)
        assert IOCS_STASH + (iocs_end + 1 - IOCS_AT) <= 0o300000
        # R3D4_TAMPER=smaxub: p.272 l.45's SV,$11,SMAXUB a NOP in core (the
        # go job's image tamper ylimc45), so stage 2 leaves SMAXUB 0.
        progA, prog, p2, imgs, exp, d = G.with_tamper(
            "ylimc45" if TAMPER == "smaxub" else os.environ.get("R2G_TAMPER"),
            G.stage34_progs, st["GO,FORTRAN"])
        pi = G.post_ipl()
        stash = {IOCS_STASH + w - IOCS_AT: v for w, v in prog_iocs.words.items()}
        clash = [w for w in list(prog_iocs.words) + list(stash)
                 if pi.get(w, 0) or w in d.words or prog.words.get(w, 0)]
        assert not clash, "IOCS over the image at %o" % clash[0]
        prog.words.update(stash)
        # SMAXUB IS IBM'S (2026-12-03, the go job's stage 2): YLIMC (p.272
        # l.45) writes it from the PC area's LIM card when stage 2 runs, and
        # nothing after it writes it, so TMOVE (p.431 ll.41-45) finds it in
        # the GO phase.  Nothing is planted; the post-IPL word is 0.
        a = S["SMAXUB"] // 64
        assert S["SMAXUB"] % 64 == 0 and pi.get(a, 0) == 0 and prog.words.get(a, 0) == 0
        reel = os.path.join(tmp, "tape4156.tape")
        rw = reel_words()
        with open(reel, "wb") as fh:
            for v in rw + [0] * (4096 - len(rw)):
                fh.write(v.to_bytes(8, "big"))
        at = lambda nm, extra=0: (S[nm] // 64) + extra     # noqa: E731
        w = lambda nm: sy[nm] // 64                         # noqa: E731
        reads = [("errn", w("ERRN")), ("nobs", w("NOBS")), ("ptrp", d.symtab["PTRP"] // 64),
                 ("stopc", d.symtab["STOPC"] // 64), ("sbapp", at("SBAPP")),
                 ("smaxrn", at("SMAXRN")), ("tmaxrf", at("TMAXRF")), ("slrbu", at("SLRBU")),
                 ("sicbu", at("SICBU"))]
        reads += [("ident%d" % k, w("IDENT") + k) for k in range(10)]
        reads += [("obs%d" % k, w("OBS") + k) for k in range(nobs)]
        reads += [("ident2_%d" % k, w("IDENT2") + k) for k in range(10)]
        reads += [("obs2_%d" % k, w("OBS2") + k) for k in range(nobs)]
        reads += [("cap%d" % k, w("CAP") + k) for k in range(17)]
        reads += [("iotoe%d" % k, w("IOTOE") + k) for k in range(6)]
        reads += [("fioref%d" % k, w("FIOREF") + k) for k in range(3)]
        reads += [("ptrl%d" % k, d.symtab["PTRL"] // 64 + k) for k in range(PTRL_WORDS)]
        reads += [("x%d" % k, 16 + k) for k in range(16)]
        reads += [("main%d" % k, 0o51 + k) for k in range(2)]
        reads += [("iocs%d" % k, IOCS_AT + k) for k in range(4)]
        halt = (d.symtab["SSTOP"] // 32, sy["TDONE"] // 32)
        if os.environ.get("R3D4_STOP"):     # diagnosis only: stop at an MCP label
            halt = halt + (S[os.environ["R3D4_STOP"]] // 32,)
        reads += [("smaxub", S["SMAXUB"] // 64)]
        rdr = None
        if os.environ.get("R3D4_SCRPROBE"):
            reads += [("scrf", w("SCRF")), ("scrm", w("SCRM"))]
            reads += [("rdbuf%d" % k, w("RDBUF") + k) for k in range(30)]
            rdr = [v for c in data[:2] for v in cards.card_words(c)]
        if os.environ.get("R3D4_PCLOG"):    # diagnosis only: *MAIN* and IOCS
            G.PC_LOG9 = [(0o40 * 2, 0o1000 * 2), (IOCS_AT * 2, (iocs_end + 1) * 2),
                         (0o215000 * 2, 0o226000 * 2)]
            os.environ["R2G_PCLOG"] = "9"
        oper = os.environ.get("R3D4_OPER")
        oper = [tuple(int(x, 0) for x in oper.split(","))] if oper else [(S["KCHOPN"] // 32, 34, 2)]
        # SCAFFOLD, THE REWIND'S CHANNEL SIGNAL.  RefMan printed p.132 (PDF
        # 135): after a REWIND "the unit is not ready.  When the operation
        # is completed, the unit automatically becomes ready and sends a
        # channel-signal indication"; C22-6678-1 p.45 gives $REW's CS as
        # "$REW completed and new tape at load point".  The model's REWIND
        # is done at once and sends no CS (bsv/StretchIO.bsv), so the bench
        # readies unit 2 (StretchIO.operatorReadyTape: ready, and CS) at the
        # first arrival at IOTRW2, IOTREW's return from $REW.
        if TAMPER != "nocs":
            oper.append((sy["IOTRW2"] // 32, 34, 2))
        if rdr and os.environ.get("R3D4_SCRPROBE") != "nocs":
            oper.append((sy["DSTART"] // 32, 32))
        bench = dict(reel=reel, reader_image=rdr)
        if READER:
            # THE DECK IN THE READER (CHOSEN, plan "steps 2-3"): JOB and TYPE,
            # then FORM and the control card.  OPERATOR ACTIONS: the reader
            # readied at ZJOBC1 (as stage 1); refilled with the data cards
            # and readied at the spooler's wait for the reader, 224526.00,
            # after SERVICE THE CARD READER; OUTPT (unit 0) readied at the
            # first KCHOPN wait, tape 4156 (unit 2) at the second.
            # Step 4: all six data cards, two a refill (plan "the system
            # reader, step 4").  R3D4_TAMPER=swapsamp swaps the two samples'
            # control cards in the reader only (the oracle keeps the
            # transcription's order); norefill3 leaves out the third refill.
            dcards = list(data[:6])
            if TAMPER == "swapsamp":
                dcards[4], dcards[5] = dcards[5], dcards[4]
            if TAMPER == "poolcards":   # one POOLID character; INTERP(1) 40 -> 41
                assert dcards[2][:6] == "SAMPLE" and dcards[3][18:20] == "40"
                dcards[2] = "T" + dcards[2][1:]
                dcards[3] = dcards[3][:18] + "41" + dcards[3][20:]
            deck = [G.type_card("JOB,CHITRAN"), G.type_card("TYPE,GO,FORTRAN")] + dcards
            prog.reader = [v for c in deck for v in cards.card_words(c)]
            assert len(prog.reader) == 120
            outpt = os.path.join(tmp, "outpt.tape")
            with open(outpt, "wb") as fh:
                fh.write(bytes(8 * G.REEL_WORDS))
            kch = os.environ.get("R3D4_KCH", "1,2").split(",")
            oper = [(S["ZJOBC1"] // 32, 32), (S["KCHOPN"] // 32, 34, 0, int(kch[0])),
                    (S["KCHOPN"] // 32, 34, 2, int(kch[1]))] + oper[1:]
            bench = dict(reel=outpt, reels={2: reel},
                         reader_deck=(30, [(G.JOB2_STOP, k, 30 * k, 30)
                                           for k in ((1, 2) if TAMPER == "norefill3"
                                                     else (1, 2, 3))]))
            if TAMPER == "onereel":     # the model before per-unit reels
                bench = dict(reel=reel, reader_deck=bench["reader_deck"])
            reads += [("form%d" % k, w("FORM") + k) for k in range(10)]
            reads += [(nm.lower(), w(nm)) for nm in ("NOSAM", "TAPE", "GROUP", "NOTRAN")]
            reads += [("it%d" % k, w("IT") + k) for k in range(3)]
            reads += [("poolid%d" % k, w("POOLID") + k) for k in range(10)]
            reads += [(nm.lower(), w(nm)) for nm in ("INTOVP", "NOINTP", "SNOBS0", "SINTV0",
                                                     "SNINT0", "SNOBS1", "SINTV1", "SNINT1")]
            reads += [("interp%d" % k, w("INTERP") + k) for k in range(2)]
            reads += [("sintr%d_%d" % (sm, k), w("SINTR%d" % sm) + k)
                      for sm in range(2) for k in range(3)]
            reads += [("nobsa%d" % k, w("NOBSA") + k) for k in range(2)]
            reads += [("stic", S["STIC"] // 64), ("badopx", d.symtab["BADOPX"] // 64)]
            reads += [("badic%d" % k, d.symtab["BADIC"] // 64 + k) for k in range(64)]
            reads += [(nm.lower(), d.symtab[nm] // 64) for nm in ("NRET", "NSPR")]
        r = G.run_bench(tmp, "StretchIocsTapeTb", [prog], reads, stop_hw=halt,
                        step_cap=int(os.environ.get("R3D4_STEPS", 12000000)),
                        cycle_bound=80000000, operator_signal=oper, tape_ready=0, **bench)
    g, out = r[0]
    if g is None:
        print(out[-3000:])
        check("the bench built", False)
        return 1
    if os.environ.get("R3D4_KEEP"):
        with open(os.environ["R3D4_KEEP"], "w") as fh:
            fh.write(out)
    print("INFO stopped at half-word %s after %s cycles" % (g["_stopped"], g["_cycles"]))
    if READER:
        import check_console_text
        print("INFO READER: STOPC %s, STIC %o.%02o, BADOPX %016x" % (
            G.field(g["stopc"] or 0, 0, 18), G.field(g["stic"] or 0, 0, 24) // 64,
            G.field(g["stic"] or 0, 0, 24) % 64, g["badopx"] or 0))
        print("INFO READER: operator %s" % g["_operat"])
        print("INFO READER: NSPR %d NRET %d" % (G.field(g["nspr"] or 0, 0, 18),
                                                 G.field(g["nret"] or 0, 0, 18)))
        print("INFO READER: BADIC %s" % ["%d:%016x" % (k, g["badic%d" % k]) for k in range(64)
                                          if g.get("badic%d" % k)])
        print("INFO READER: reports %s" % " ".join("%s:%s" % x for x in g["_reports"]))
        print("INFO READER: OUTPT (common reel) %d words written; own reels %s" % (
            len(g["_tape"]), sorted(set(u for u, _a, _v in g["_tapeu"]))))
        print("INFO READER: console %r" % " ".join(check_console_text.console_text(out).split()))
    if os.environ.get("R3D4_SCRPROBE"):
        print("INFO SCRPROBE scrf %s scrm %016x" % (g["scrf"], g["scrm"] or 0))
        want = [v for c in data[:2] for v in cards.card_words(c)]
        print("INFO SCRPROBE rdbuf == FORM + control card: %s" %
              ([g["rdbuf%d" % k] for k in range(30)] == want))
        print("INFO SCRPROBE rdbuf[0:3] %s" % ["%016x" % (g["rdbuf%d" % k] or 0) for k in range(3)])
        print("INFO SCRPROBE reports %s operator %s" % (g["_reports"], g["_operat"]))
    for nm in ("smaxub", "sbapp", "smaxrn", "x1", "x15", "iotoe0", "iotoe1", "fioref1", "fioref2"):
        print("INFO %s = %016x" % (nm, g[nm] or 0))
    nt = (G.field(g["ptrp"], 0, 24) // 64 - d.symtab["PTRL"] // 64) // 3
    traps = [G.field(g["ptrl%d" % (3 * k)], 0, 24) for k in range(nt)]
    print("INFO traps after the load: %s" % ["%o.%02o" % (t // 64, t % 64) for t in traps])
    check("the run stops at IOCS's TDONE (half-word %d), not at a stub stop"
          % (sy["TDONE"] // 32), g["_stopped"] == sy["TDONE"] // 32)
    check("FLIBER never reached (ERRN %d)" % G.field(g["errn"] or 0, 0, 18),
          G.field(g["errn"] or 0, 0, 18) == 0)
    import check_fortran_iocs_out as O
    ident = O.tape_idents()[0]
    check("READ(TAPE,100) IDENT through MCP: %r" % ident,
          [g["ident%d" % k] for k in range(10)] == a8_words(ident.ljust(80)))
    texts = O.tape_values()[0]
    assert len(texts) == nobs, (len(texts), nobs)
    bad = []
    for k, x in enumerate(texts):
        got = fp_value(g["obs%d" % k] or 0)
        if got is None or units(got, D(x)) > 1:
            bad.append((k + 1, x, got))
    check("READ(TAPE,FORM) through MCP: all %d observations of sample 1 within 1 unit of "
          "tape 4156's punched decimals under %r%s" % (nobs, data[0][:8].strip(),
                                                      (": " + str(bad[:4])) if bad else ""),
          not bad)
    outp = [l.rstrip("\n") for l in open(DECK + ".output")]
    got = decode_line([g["cap%d" % k] or 0 for k in range(17)]).rstrip()
    want = outp[29 - 1].rstrip()
    check("DATA check, test 1: MEAN and SD from the values MCP read print %r, output line "
          "29 %r" % (got, want),
          len(got) == len(want) and all(p in ("?", o) for p, o in zip(want, got)))
    # The ops, by the parameter half-word each trap's STIC names (C22-6678-1
    # App. A: $CHEX 12.0, $RD 1.0, $WAIT 11.32, $RET 33.0).
    names = {12 * 64: "CHEX", 1 * 64: "RD", 11 * 64 + 32: "WAIT", 33 * 64: "RET", 8 * 64: "REW",
             68 * 64 + 32: "SCR"}
    ops, rets = [], []
    for t in traps:
        if IOCS_AT <= t // 64 <= iocs_end:
            op = G.field(prog_iocs.words.get(t // 64, 0), 32 * (t % 64 // 32), 24)
            nm = names.get(op, "%o" % op)
            if nm == "RET":
                rets.append(t)
                nm += "%d" % (t // 64 - sy["IOTOE"] // 64)     # the IOTOE word
            ops.append(nm)
    print("INFO MCP calls from IOCS (%d traps logged): %s" % (nt, " ".join(ops)))
    nrec = 1 + (nobs + 7) // 8
    # MEASURED shape (2026-12-03): the first $RD is held at KNOGO until the
    # operator readies the unit (KCHOPN) and the PP gives it again; each
    # record's end runs IOTOE's normal exit, B,$MCP / ,$RET, before $WAIT.
    want = ["CHEX", "RD", "RD", "RET5", "WAIT"] + ["RD", "RET5", "WAIT"] * (nrec - 1)
    # MEASURED (2026-12-03): IOTREW's $REW, then the unit's channel signal
    # (the bench's, SCAFFOLD) runs IOTOE's SIGNAL exit, word 4 (p.45: CS,
    # "$REW completed and new tape at load point"), then the re-read.
    want += ["REW", "RET4"] + ["RD", "RET5", "WAIT"] * nrec
    if READER:      # IOSGET's $SCR, one card a record: CHITRAN's six data cards
        want = ["SCR"] * 6 + want
    check("MCP's path: %s$CHEX once," % ("$SCR for each of the six cards, " if READER else "") + " the first $RD held at KNOGO and given again, then for "
          "each of %d records $RD, IOTOE's $RET, $WAIT; then $REW, its CS through IOTOE's "
          "signal exit, and the %d records again (%d calls)" % (nrec, nrec, len(ops)),
          ops == want)
    norm = sy["IOTOE"] // 64 + 5
    sig = [t for t in rets if t // 64 != norm]
    check("every $RET is IOTOE's NORMAL exit (word 5, %o) but one, the SIGNAL exit (word 4) "
          "of the rewind's CS; never error or end" % norm,
          bool(rets) and len(sig) == 1 and sig[0] // 64 == norm - 1
          and "REW" in ops and "RET4" in ops and ops.index("RET4") == ops.index("REW") + 1)
    tb = G.field(g["iotoe1"] or 0, 9, 5)
    check("after the last $WAIT, IOTOE+1's status is EOP alone (00010): %s" % format(tb, "05b"),
          tb == 0b00010)
    ident2 = [g["ident2_%d" % k] for k in range(10)]
    check("after REWIND TAPE, READ(TAPE,100) IDENT reads sample 1's %r again" % ident,
          ident2 == a8_words(ident.ljust(80)))
    same = [k + 1 for k in range(nobs) if g["obs2_%d" % k] != g["obs%d" % k]]
    check("after REWIND TAPE, READ(TAPE,FORM) reads the same %d observations, bit for bit%s"
          % (nobs, (": differ at " + str(same[:6])) if same else ""), not same)
    check("IOTOE word 0: reference number 1 (.00-.17)", G.field(g["iotoe0"] or 0, 0, 18) == REF_5D)
    check("FIOREF: $CHEX marked given (bit 63)", (g["fioref2"] or 0) & 1 == 1)
    if not READER:
        check("no word written on the reel (it is tape 4156; SAVE, PUL protected)", g["_tape"] == [])
    else:
        check("no word written on tape 4156, unit 2's own reel (SAVE, PUL protected)",
              not [x for x in g["_tapeu"] if x[0] == 2] and bool(g["_tape"]))
        # OUTPT, the common reel (stage 7's oracle, check_bss_mcp_go): from
        # the load point a one-word label, a tape mark, then the 150-word
        # print record (control character and 12 lines, p.209 l.56).
        wr = dict(g["_tape"])
        check("OUTPT, the common reel: a label, a tape mark and one 150-word print record "
              "from the load point (%d words written)" % len(g["_tape"]),
              sorted(wr) == list(range(152)) and wr[1] == 0x0F00000000000000
              and len(g["_tape"]) == 152)
        check("READ 400,FORM through MCP's $SCR: FORM = %r (the card's 80 columns in A8)"
              % data[0][:8], [g["form%d" % k] for k in range(10)] == a8_words(data[0].ljust(80)))
        ctl = [int(data[1][5 * k:5 * k + 5]) for k in range(6)]
        got = [g[n] for n in ("nosam", "tape", "group", "notran", "it0", "it1")]
        check("READ 100,NOSAM,TAPE,GROUP,NOTRAN,(IT(I),I=1,NOTRAN) through MCP's $SCR: %s "
              "(FORTRAN integers), IT(3) untouched" % ctl,
              got == [iword(v) for v in ctl] and g["it2"] == 0)
        check("READ 400,POOLID through MCP's $SCR: POOLID = %r (card 3 in A8)" % data[2].rstrip(),
              [g["poolid%d" % k] for k in range(10)] == a8_words(data[2].ljust(80)))
        c4 = [int(data[3][5 + 5 * k:10 + 5 * k]) for k in range(3)]
        check("READ 101,INTOVP,NOINTP,(INTERP(L),L=1,NOINTP) under (5X,15I5/((16I5))) through "
              "MCP's $SCR: %s, INTERP(2) untouched (no '/', no seventh card)" % c4,
              [g["intovp"], g["nointp"], g["interp0"]] == [iword(v) for v in c4]
              and g["interp1"] == 0)
        for sm in range(2):
            cs = [int(data[4 + sm][5 * k:5 * k + 5]) for k in range(len(data[4 + sm].rstrip()) // 5)]
            got = [g["snobs%d" % sm], g["sintv%d" % sm], g["snint%d" % sm]] + \
                [g["sintr%d_%d" % (sm, k)] for k in range(cs[2])]
            check("DO 200, I = %d: READ 100,NOBS,INTOV,NOINT,(INTER(L),L=1,NOINT) through MCP's "
                  "$SCR: %s, INTER(%d) untouched; NOBSA(%d) = NOBS"
                  % (sm + 1, cs, cs[2] + 1, sm + 1),
                  got == [iword(v) for v in cs] and g["sintr%d_%d" % (sm, cs[2])] == 0
                  and g["nobsa%d" % sm] == iword(cs[0]))
        check("NOBS for CHI's tape read = %d, sample 1's card (line 43), not planted"
              % int(data[4][:5]), g["nobs"] == iword(int(data[4][:5])))
        check("the reader: CS and EE with EOP for JOB and TYPE, then again for each of the "
              "three refills (two cards each)",
              [x for x in g["_reports"] if x[0] == "32"] == [("32", "00001"), ("32", "00110")] * 4)
        check("OPERATOR ACTIONS: the reader readied at ZJOBC1; OUTPT (unit 0) readied at "
              "KCHOPN; the reader refilled three times at the spooler's wait (224526.00); tape "
              "4156 (unit 2) readied at KCHOPN",
              [(c, h) for c, h, _s in g["_operat"]][:6] ==
              [(32, S["ZJOBC1"] // 32), (34, S["KCHOPN"] // 32)] + [(32, G.JOB2_STOP)] * 3 +
              [(34, S["KCHOPN"] // 32)])
    smcp = G.field(G.post_ipl()[S["SMCP"] // 64], 0, 24)
    check("SMAXUB = SMCP (%o.%02o) at the stop: YLIMC's (p.272 ll.44-45), from the PC "
          "area's LIM card in the go job's stage 2, not planted" % (smcp // 64, smcp % 64),
          G.field(g["smaxub"] or 0, 0, 24) == smcp)
    import check_console_text
    text = " ".join(check_console_text.console_text(out).split())
    print("INFO console: %r" % text[:300])
    check("the console's MOUNT message names channel 34 unit 2 (TASIGN's choice) and reel 04156",
          re.search(r"MOUNT - REEL NUMBER +04156 +ON CHANNEL +34 UNIT 2\b", text) is not None)
    if READER:
        # Each refill answers MCP's own request (p.216 l.24): the message is
        # typed once before each of the three refills.
        check("SERVICE THE CARD READER typed three times (the console text; the refills' "
              "order is the OPERATOR ACTIONS check's)",
              text.count("SERVICE THE CARD READER") == 3)
    check("the trap log did not fill (%d of %d traps)" % (nt, PTRL_WORDS // 3),
          nt < PTRL_WORDS // 3)
    print("check_fortran_iocs_tape: %d checks failed" % fails)
    print("ALL CHECKS PASSED" if not fails else "FAILED")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
