#!/usr/bin/env python3
"""The same arithmetic as shield.cards, in Python, against a saved listing.

usage: run_job.py shield.cards > shield.out ; check_shield.py shield.out

Neutron counts must agree exactly.  A real 7030 is not needed for that: the
random numbers are exact integers on both machines.
"""
import math
import re
import sys

M, seed = 2147483647, 12345


def ran():
    global seed
    seed = 16807 * seed % M
    return seed / M


def wall(n, t, c):
    absorbed, through, back = [0] * 10, 0, 0
    for _ in range(n):
        x, u = 0.0, 1.0
        while True:
            x -= u * math.log(ran())
            if x >= t:
                through += 1
                break
            if x < 0:
                back += 1
                break
            if ran() >= c:
                absorbed[int(10 * x / t)] += 1
                break
            u = 2 * ran() - 1
    return through, back, absorbed


text = open(sys.argv[1]).read()
got_f = [(float(a), float(b)) for a, b in re.findall(r"THROUGH +([\d.]+).*BACK OUT +([\d.]+)", text)]
got_n = [int(n) for n in re.findall(r"TENTH +\d+ +(\d+)", text)]
want_f, want_n = [], []
for t, c in ((2.0, 0.0), (2.0, 0.5), (2.0, 0.9)):
    through, back, absorbed = wall(5000, t, c)
    want_f.append((through / 5000, back / 5000))
    want_n += absorbed
ok = got_n == want_n and len(got_f) == 3 and all(
    abs(g - w) < 0.00011 for a, b in zip(got_f, want_f) for g, w in zip(a, b))
print("PASS: every count agrees" if ok else f"FAIL\n got {got_f} {got_n}\nwant {want_f} {want_n}")
sys.exit(not ok)
