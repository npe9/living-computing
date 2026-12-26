"""One STRAP II for the 7030 out of its two source files.

decks/strap2_7030.strap holds sections 0, A0, A1 and 1 of C22-6729 p.174 (the
subroutines common to both passes, and Pass 1), the operation tables at their
fixed origin and the input block.  decks/strap2_7030_pass2.strap holds sections
A2 and 2.  The joined text is the first with the second put before the tables:
both passes in core at once (CHOSEN; p.174 has SCSTRAP2 overlay A1 and 1).

    python3 strap/strap2/join7030.py > strap2_whole.strap
"""
import os
import sys

DECKS = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "decks")
DECK1 = os.path.join(DECKS, "strap2_7030.strap")
DECK2 = os.environ.get("STRAP2_PASS2") or os.path.join(DECKS, "strap2_7030_pass2.strap")
MARK = "! BITCB: the table of the 7030's indicators"


def joined(driver="", end=None):
    """The whole deck.  `driver`: a test's own code, after Pass 2; `end`: the
    END card's field in place of the deck's own."""
    one = open(os.environ.get("STRAP2_PASS1") or DECK1).read()
    at = one.index(MARK)
    text = one[:at] + open(DECK2).read() + driver + one[at:]
    if end is not None:
        head, sep, _old = text.rpartition("\n        END")
        assert sep
        text = f"{head}\n        END, {end}\n"
    return text


if __name__ == "__main__":
    sys.stdout.write(joined())
