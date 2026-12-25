#!/usr/bin/env python3
"""check_restart_inject.py -- is check_restart.py discriminating?  One bug at a time goes
into a COPY of decks/restart.strap or decks/restart_boot.strap, and the checks that fail
are listed.  Nothing in the tree is touched.  The observed sets are in the header of
check_restart.py.  Not in run_tests.sh.   usage: check_restart_inject.py [NUMBER ...]
"""
import os
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
P, B = "restart.strap", "restart_boot.strap"
BUGS = [
    (B, "the track is not taken off the arc", "        ST(BU,9), ARC+.6\n", "        L(BU,12), 1.0($1)\n        ST(BU,12), ARC+.6\n"),
    (B, "one word is read, not two tracks", "        LCI, $1, 8192.0 ", "        LCI, $1, 1.0 "),
    (B, "41 octal is not looked for", "        BXE, SDISP\n", ""),
    (P, "the half word of the counter is not told", "        BZB, RSTIC+.18, IC1 ", "        B, IC1 "),
    (P, "the write pointer is not looked at: the whole stack", "        LV, $1, JSTWP\n        LC, $1, WORK\n", "        LVI, $1, (8)233476.0\n        LC, $1, WORK\n"),
    (P, "W is not written", "PRINTS  BZB, CBWA+.6, PR1 ", "PRINTS  B, PR1 "),
    (P, "T is written before W is looked at: the pointer read the other way", "        BZB, CCX+.17, PR1A\n", "        BB, CCX+.17, PR1A\n"),
    (P, "the rest of a print buffer is not blanked", "        CBR, $8, PR3A\n", ""),
    (P, "an index left in W is used", "        BB, CCX+.17, PUNCH\n        B, PR3\nPR2     BZB, CCX+.17, PUNCH\n", "        B, PR3\nPR2     NOP\n"),
    (P, "a full T is not written", "        BB, CBTA, PR4 ", "        NOP           "),
    (P, "the punch's W is not written", "PUNCH   BZB, CBWA+.7, PU1\n", "PUNCH   B, PU1\n"),
    (P, "a full punch T is not written", "        BB, CBTA+.1, PU4\n", ""),
    (P, "the sums are not compared", "        BAE, VGOAHED\n", "        B, VGOAHED\n"),
    (P, "its own word is in the sum once more", "        +(BU,64), SUMIS\n", ""),
    (P, "key 60 is not looked at", "YSKPDMP BZB, KEYS+.60, VCLEAR\n", "YSKPDMP B, VCLEAR\n"),
    (P, "the last entry is not looked for", "        SIC, FDRET\n        B, FIND\n        BZB, THERE, VERROR\nVSTORE", "VSTORE"),
    (P, "storage below is not cleared", "VUP1    Z, 0.0($1)\n", "VUP1    NOP\n"),
    (P, "storage above is not cleared, only its end found", "VUP2    Z, 0.0($1)\n", "VUP2    LF(BU,64), 0.0($1)\n"),
    (P, "the arcs are not counted into SDKMCP", "        ST(BU,18), SDKMCP ", "        NOP               "),
    (P, "the size of storage is not kept", "        SR, $0, SROOF\n", ""),
    (P, "the exchange's old rejects stay on", "        BEKJZ, $+.32+UP          ! no such", "        NOP                      ! no such"),
]


def main():
    want = sys.argv[1:]
    for k, (deck, what, old, new) in enumerate(BUGS, 1):
        if want and str(k) not in want:
            continue
        with open(os.path.join(HERE, "..", "decks", deck)) as fh:
            src = fh.read()
        assert src.count(old) == 1, (k, what, src.count(old))
        with tempfile.NamedTemporaryFile("w", suffix=".strap", delete=False) as fh:
            fh.write(src.replace(old, new))
        try:
            r = subprocess.run([sys.executable, os.path.join(HERE, "check_restart.py")], capture_output=True, text=True, timeout=1500,
                               env=dict(os.environ, **{"RESTART_DECK" if deck == P else "RESTART_BOOT_DECK": fh.name}))
        finally:
            os.remove(fh.name)
        by = {}
        for l in r.stdout.split("\n"):
            if l.startswith("FAIL "):
                by.setdefault(l[5], []).append(l[7:67].split("  ")[0])
        print("%2d %s: " % (k, what) + ("; ".join("%s %d (%s)" % (p, len(v), v[0]) for p, v in by.items()) or "NOTHING FAILED")
              + ("" if r.returncode in (0, 1) and "Traceback" not in r.stderr else
                 "  [the check stopped: %s]" % r.stderr.strip().split("\n")[-1][:80]), flush=True)


if __name__ == "__main__":
    main()
