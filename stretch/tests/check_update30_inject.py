#!/usr/bin/env python3
"""check_update30_inject.py -- is check_update30.py discriminating?  One bug at a time
goes into a COPY of decks/update30.strap (UPDATE30_DECK), and the checks that fail
are listed.  Nothing in the tree is touched.  The observed sets are in the header of
the check.  Not in run_tests.sh.   usage: check_update30_inject.py [CHECK.py] [NUMBER ...]
"""
import os
import re
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
DECK = os.path.join(HERE, "..", "decks", "update30.strap")
BUGS = {
    "check_update30.py": [
        ("the 39th record of a write has 513 words", "        LI(BU,18), 512\n        ST(BU,18), MCW+.28($1)\n", ""),
        ("the rest of the last arc is not cleared", "        LI(BU,64), 0\n        ST(BU,64), 0($1)\n        V+I, $1, 1.0\n        B, FLU1\n", "        V+I, $1, 1.0\n        B, FLU1\n"),
        ("PROSA's arcs are not put in the IPL area", "        ST(BU,24), .32($1)\n        LV, $2, 0($1)\n", "        LV, $2, 0($1)\n"),
        ("the date is not put in the bootstrap", "BS4     L(BU,32), NDATE\n        ST(BU,32), BSBUF+3.0\n", "BS4     NOP\n"),
        ("the change dictionary is not sorted", "        BB, SWBT, SOR1\n", ""),
        ("a delete keeps the area", "        BZB, .48($1), MRG7\n        V+I, $1, 2.0             ! a delete\n        B, MRG1\n", "        BZB, .48($1), MRG7\n        V-I, $2, 2.0\n        V+I, $1, 2.0\n        CM0000(BU,64), NAME\n        B, MRG5A\n"),
        ("a type may cross an arc of the dictionary", "        BZAE, IND2\nIND3 ", "        B, IND2\nIND3 "),
        ("the dummy entry's arc is not rounded up to a track", "        CM0000(BU,3), T1+.15\n", "        L(BU,18), PARCS\n        ST(BU,18), T1\n"),
        ("the spill-over is not moved up", "COP21   L(BU,64), BUFF+MWDS($1)\n", "COP21   L(BU,64), BUFF($1)\n"),
        ("the sign of the area's count is left over", "        LI(BU,64), 0             ! the sign too: COPY3 may leave one\n        ST(BU,64), TAC\n", "        LI(BU,24), 0\n        ST(BU,24), TAC\n"),
        ("the buffer is not cleared before a deck", "        SIC, CLRBX\n        B, CLRB\n        L(BU,48), CBF2+3.0\n", "        L(BU,48), CBF2+3.0\n"),
        ("no last $FETCH before $EOJ", "LEAVE   L(BU,48), NMDIC\n", "LEAVE   B, LEAVEX\n        L(BU,48), NMDIC\n"),
        ("the check sum leaves out the last arcs", "FLU3    +(BU,64)(V+I), 1.0($1)\n", "FLU3    V+I, $1, 1.0\n"),
        ("the sequence is not tested", "        LV, $9, LTX2\n        BZAE, ERR8\n", ""),
        ("the check sum of a card is not tested", "        LV, $9, LTX1\n        BZAE, ERR8\n", ""),
        ("a right-hand address is not relocated", "        +(BU,18), RELO\n        ST(BU,18), T1+.14\n", ""),
        ("the B cards follow at the next half-word", "        V+, $1, K63\n        SV, $1, T4\n        CM0000(BU,6), T4+.18\n", "        SV, $1, T4\n"),
        ("COMM is not looked at", "        CM1111(BU,1), COMBT\n", ""),
        ("a P card's second half is not moved", "        KI(BU,4), 8\n        BZAE, LPD2\n", "        KI(BU,4), 8\n        B, LPD2\n"),
        ("the end of the reel is a hardware failure", "        KI(BU,5), 6              ! EE: the end of the reel\n        BAE, ERRC3\n        KI(BU,5), 4\n        BAE, ERRC3\n", ""),
    ],
    "check_update30_lib.py": [
        ("the table's count is not reset for a second library", "        ST(BU,64), NENT\n        ST(BU,64), OLDMAX\n", "        ST(BU,64), OLDMAX\n"),
        ("a delete leaves the synonyms", "        BB, 1.47($3), DEL5\n", "        B, DEL5\n"),
        ("a rename leaves the synonyms", "        K(BU,64), OLDNM\n        BZAE, REN2\n", "        K(BU,64), OLDNM\n        B, REN2\n"),
        ("old records are put before new ones: the new number is the old", "        L(BU,18), PUTER\n        ST(BU,18), 1.0($3)\n        CM1111(BU,1), 1.55($3)\n", "        CM1111(BU,1), 1.55($3)\n"),
        ("a merged record is looked at again", "        BB, 1.55($3), TAP3\n", ""),
        ("1.52 stays when the last synonym goes", "        CM0000(BU,1), 1.52($1)\n", ""),
        ("the temporary bits stay", "TEM1    CM0000(BU,5), 1.47($1)\n", "TEM1    NOP\n"),
        ("the table is not alphabetized", "ALP7    BB, SWBT, ALP4\n", "ALP7    NOP\n"),
        ("SMARANGE stops at 999", "        KVI, $1, 1000.0\n        BZXH, ARN1\n", "        KVI, $1, 999.0\n        BZXH, ARN1\n"),
        ("SMARANGE after SMADDMAC is taken", "ARANG   BB, PG1, ARERR\n", "ARANG   NOP\n"),
        ("SMADDMAC after SMARANGE is taken", "        CM1111(BU,1), PG7\n        BB, PG5, ARERR\n", "        CM1111(BU,1), PG7\n"),
        ("a name of nine characters is cut", "        KVI, $3, 8.0\n        BXE, WRNGP\n", "        KVI, $3, 8.0\n        BXE, NAM2\n"),
        ("sort field 1001 is taken", "        KI(BU,24), 1000\n        BAH, WRNGP\n", ""),
        ("a limit of 301 entries", "        KVI, $3, 300.0           ! pp.241, 249\n", "        KVI, $3, 301.0\n"),
        ("the buffer's end is not looked at in ZPUT", "        KVI, $3, BUFF+LWDS\n        BXE, ZPU3\n", "        KVI, $3, BUFF+30000.0\n        BXE, ZPU3\n"),
        ("the block of the old library is 2044 words", "GTW3    V+I, $5, 2045.0\n", "GTW3    V+I, $5, 2044.0\n"),
        ("JLOAD takes any first origin", "        KV, $1, LOWD\n        BZXE, ERR8\nJOR1", "        KV, $1, LOWD\nJOR1"),
        ("JLOAD does not test the sum of origin and modifiers", "        +(BU,24), DATAN\n        ST(BU,24), NBIT\n        SIC, LBNDX\n        B, LBND\n        LV, $9, KC152\n", "        +(BU,24), DATAN\n        ST(BU,24), NBIT\n        LV, $9, KC152\n"),
        ("the last correct number counts the bad card", "        L(BU,24), JLSEQ\n        ST(BU,24), LSEQ\n", ""),
        ("a deleted new name is still renamed (G9)", "        CM1111(BU,1), 1.47($3)\n        CM0000(BU,1), 1.51($3)\n        CM1111(BU,1), PG14\n", "        CM1111(BU,1), 1.47($3)\n        CM1111(BU,1), PG14\n"),
    ],
}


def main():
    a = sys.argv[1:]
    test = a.pop(0) if a and a[0].endswith(".py") else "check_update30.py"
    with open(DECK) as fh:
        src = fh.read()
    for k, (what, old, new) in enumerate(BUGS[test], 1):
        if a and str(k) not in a:
            continue
        assert src.count(old) == 1, (k, what, src.count(old))
        bad = src.replace(old, new).replace("B, MRG5A\n", "B, MRG1\n")
        with tempfile.NamedTemporaryFile("w", suffix=".strap", delete=False) as fh:
            fh.write(bad)
        try:
            r = subprocess.run([sys.executable, os.path.join(HERE, test)], env=dict(os.environ, UPDATE30_DECK=fh.name),
                               capture_output=True, text=True, timeout=1500)
        finally:
            os.remove(fh.name)
        f = [re.sub(r": .*", "", l[5:]) if len(l) > 90 else l[5:] for l in r.stdout.split("\n") if l.startswith("FAIL ")]
        by = {}
        for l in f:
            by.setdefault(l[:1], []).append(l[2:60])
        print(f"{k:2d} {what}: " + ("; ".join(f"{p} {len(v)} ({v[0]})" for p, v in by.items()) or "NOTHING FAILED")
              + ("" if r.returncode in (0, 1) and "Traceback" not in r.stderr else "  [the check stopped: %s]" % r.stderr.strip().split("\n")[-1][:80]), flush=True)


if __name__ == "__main__":
    main()
