#!/usr/bin/env python3
"""verify_fp_arith_f211a5_6_listing.py -- jb_af1c F211A5-6, STORE LOW ORDER to negative
exponents (PDF pp.113-114), every printed half-word and constant of
../decks/fp_arith_f211a5_6.strap.

INJECTIONS into a copy of the emulator (observed 2026-12-24; the test the run
stops in):
  SLO leaves the exponent alone    F211A5
  SLO drops the last fraction bit  F211A5
"""
from strap_asm import assemble
from listing_oracle import check_rows, finish

prog = assemble(open("../decks/fp_arith_f211a5_6.strap").read())

CONST_ROWS = [
    ("022045.00", "0001177777777777777760", "FPK32"),
    ("022062.00", "0027377777777777777760", "FPK45"),
    ("022063.00", "0057377777777777777760", "FPK46"),
]

CODE_ROWS = [
    ("016201.00", "22045.44 60", "F211A5 DL(U), FPK32"),
    ("016201.40", "22045.14 80 060012.06 70", "C0011(BU,48), FPK32+.12, 20"),
    ("016202.40", "22355.44 E0", "SLO(U), ROS"),
    ("016203.00", "22062.00 80 000000.20 50", "L(BU), FPK45"),
    ("016204.00", "22355.00 80 074002.15 70", "CT0110(BU,60), ROS, 4"),
    ("016205.00", "1310.00 80", "SIC, SEN"),
    ("016205.40", "1304.35 42", " BRGZ, SERS"),
    ("016206.00", "22355.74 80 016210.34 00", "BZB, ROS+.60, $+2.0"),
    ("016207.00", "1310.00 80", "SIC, SEN"),
    ("016207.40", "1304.10 00", "B, SERS"),
    ("016210.00", "22062.44 60", "F211A6 DL(U), FPK45"),
    ("016210.40", "22062.14 80 060012.06 70", "C0011(BU,48), FPK45+.12, 20"),
    ("016211.40", "22355.44 E0", "SLO(U), ROS"),
    ("016212.00", "22063.00 80 000000.20 50", "L(BU), FPK46"),
    ("016213.00", "22355.00 80 074002.15 70", "CT0110(BU,60), ROS, 4"),
    ("016214.00", "1310.00 80", "SIC, SEN"),
    ("016214.40", "1304.35 42", " BRGZ, SERS"),
    ("016215.00", "13.41 80 016217.34 00", "BZB, 11.33, $+2.0"),
    ("016216.00", "1310.00 80", "SIC, SEN"),
    ("016216.40", "1304.10 00", "B, SERS"),
]

SYMBOLS = {
    "F211A5": "016201.00",
    "F211A6": "016210.00",
}

if __name__ == "__main__":
    fails = check_rows(prog, CONST_ROWS, label="constant ")
    fails += check_rows(prog, CODE_ROWS, SYMBOLS, label="F211A ")
    finish(fails)
