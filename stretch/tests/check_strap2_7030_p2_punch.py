#!/usr/bin/env python3
"""check_strap2_7030_p2_punch.py -- the binary cards of the 7030 STRAP II's
Pass 2 (OUTPUT, C22-6729 charts OP p.149, OS p.152, OV p.155, the punch
pseudo-ops), every column of every card against the host's (strap2/punch.py
images()).

The host's Pass 1 reads the statements below; the deck runs UITER, Pass 2a and
Pass 2b; its cards, fifteen words each in core, are compared column by column,
the check sum, the sequence number and the ID among them.  The clock (column 2)
is zero on both sides.  check_strap2_7030_p2_passes.py's other comparisons are
made too.

NOT REACHED: PDATA's jump over a skip that does not end where the data begins,
and PUNFUL data past the location counter (PDF2).  Rounding's zeros are fed to
the buffer first (PUD2), so neither arises.  Halts 223-225.

MEASURED INJECTIONS, 2026-12-24, on the emulator, each into a copy of the
deck; control: every check passes.  The run that failed (A ABSOLUTE, F FULL):
  1 an origin card holds 748 bits, as C28-6129 p.22 has it before its errata  A
  2 no flow card after a full card                                 A
  3 a card of more than 736 bits not split                         A
  4 a DR after data skips on the next card                         A
  5 the lengths of a run of DRs not added                          A
  6 a DRZ joined to a DR                                           A
  7 the check sum without column 71                                A
  8 NOSEQ counts                                                   A
  9 an SLC forces no origin card                                   A
 10 data punched after an SLCR                                     A
 11 TLB's branch card punched under NOPUN                          A
 12 a branch card with no address to 0                             A F
 13 PUNFUL: the first SLC's jump punched as zeros                  F
 14 rounding's bits left out                                       A
Not caught, and dropped: a PUNFUL gap not filled (PDF2, above).

Run from stretch/tests with PYTHONDONTWRITEBYTECODE=1.  For every deck in decks/,
check_strap2_7030_p2_decks.py ALL compares the cards as well.
"""
import check_strap2_7030_p2_lib as L
import check_strap2_7030_p2_passes as P
from check_strap2_7030_p2_lib import check


def fill(n, op="B,$"):
    return "".join(f"         {op}\n" for _ in range(n))


# origin and flow cards, a skip before and after loading, DRZ, runs of DRs, an
# SLC in the middle, TLB, a two-card flush, every punch pseudo-op
ABSOLUTE = """
         SLC,256.0
START    B,START
""" + fill(60) + """         DD(BU,48),1,2,3
""" + fill(14) + """R1       DR(N),3
R2       DR(N),2
         B,R1
R3       DRZ(N),2
R4       DR(BU,12),5
R5       DRZ(N),1
R6       DRZ(N),1
         B,R3
         SLC,400.0
R7       DRZ(BU,8),3
""" + fill(26) + """         DD(BU,40),1
         DR(N),1
""" + fill(23) + """         DD(BU,24),7
         DR(N),1
         SLC,500.0
         DR(N),0
A        LX,$1,A
         TLB,A
         B,A
         TLB
         PUNID,JOB 12-A
         XW,1,2,3
         NOSEQ
         XW,4,5,6
         XW,7,8,9
         RESEQ
         XW,1
         NOPUN
         B,A
         DR(N),5
         B,A
         TLB,A
         PUNNOR
         B,A
         PUNORG
""" + fill(60) + """         PUNNOR
""" + fill(3) + """         SLCR,5000.0
         B,A
         SLC,700.0
""" + fill(47) + """         DR(N),1
""" + fill(47) + """         SLC,600.0
         B,A
         DD(BU,3),1
         B,A
         DD(BU,1),1
         XW,A
         EXT(3,20)
         XW,A,5
         END,START
"""
# full cards
FULL = """
         SLC,256.0
A        B,A
         PUNFUL
         PUNID,IGNORED
         DD(BU,24),1,2,3
""" + fill(31) + """         DR(N),2
         B,A
         SLC,300.0
         DD(BU,60),1
         SLC,300.0
""".replace("         SLC,300.0\n         DD", "         DD") + """         DD(BU,60),2
         DRZ(BU,8),130
         SLC,340.0
         XW,A,3,A
         PUNNOR
         B,A
         PUNFUL
         B,A
         PUNORG
         B,A
         END
"""
RUNS = [("ABSOLUTE", ABSOLUTE), ("FULL", FULL)]


def main():
    asm = P.asm_for("2b")
    for name, src in RUNS:
        got = {}
        keep = P.compare_cards

        def cards(p2, mem, lay):
            got["n"], got["kinds"] = len(p2.punch.cards), sorted(
                {c.kind for c in p2.punch.cards})
            got["unwritten"] = p2.punch.unwritten
            return keep(p2, mem, lay)
        P.compare_cards = cards
        try:
            bad, h, note = P.compare(L.deck_cards(src), "2b", asm, P.suite, L.Layout(**P.SMALL))
        finally:
            P.compare_cards = keep
        check(f"{name}: {len(h.at)} units, {got.get('n')} cards ({', '.join(got.get('kinds', []))}), "
              "every column, and the table, counters, binary and messages", bad, [])
        check(f"{name}: the host punched it all", got.get("unwritten"), None)
        print(f"INFO {note}")


if __name__ == "__main__":
    main()
    L.finish()
