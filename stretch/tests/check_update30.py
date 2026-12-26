#!/usr/bin/env python3
"""check_update30.py -- decks/update30.strap, the reconstructed UPDATE-30, as a job
under MCP: the system-update function (C22-6728-1 pp.228-239).

EMULATOR ONLY (stretch/emu, by emu/run_job.py); not yet run on the Bluespec model.

EVERY NEW TAPE IS COMPARED WORD FOR WORD WITH update30_host.master(), the host's
own reckoning of what the pages ask for, which shares no code with the deck.
  A. No change: the generated system tape's words come back (but the date, and the
     generated tape's filler past its last area, which UPDATE-30 clears); that tape
     boots MCP, which types its date and runs a job; and an update of the system so
     booted gives the same tape again, bit for bit.
  B. HED ADD, REP, DEL with and without LOAD; areas longer than the buffer, new and
     old (Fig. 134's COPY2, COPY3 and FETCHO's normal return); the listings.
  C. The MCP deck of C22-6678-1 p.40: every type area from its own deck, the control
     cards behind the IPL program's; the tape is A's again.
  D. The change deck on the change tape (p.229).
  E. The loader: origin with skip and zero, flow, C, P, D, B, T, super T, loader
     adjustment and relocatable cards.
  F. A dictionary of two arcs: a type goes whole to the second; 40 types, 256 areas.
  G. The check sum type area ))))))). (p.235), also across the 39-arc boundary.
  H. The messages of pp.230-231, each with what p.230 has inserted; on the printer
     and the typewriter; the job ends and MCP goes on.
  I. The end of the reel.

INJECTIONS, tests/check_update30_inject.py, one bug at a time in a copy of the deck.
OBSERVED 2026-12-25, the parts with a FAIL and how many:
   1 the 39th record of a write has 513 words          A1 B2 C1 D2 F2 G2
   2 the rest of the last arc is not cleared           B2 F2
   3 PROSA's arcs are not put in the IPL area          B2, and the check stopped there
   4 the date is not put in the bootstrap              A3 B2 C1 D2 F2 G2
   5 the change dictionary is not sorted               C2 F4
   6 a delete keeps the area                           B1 H2
   7 a type may cross an arc of the dictionary         F4
   8 the dummy entry's arc is not rounded up           A2 B1 C1 D2 F2 G1
   9 the spill-over is not moved up                    B2 F2
  10 the sign of the area's count is left over         F2
  11 the buffer is not cleared before a deck           E2
  12 no last $FETCH before $EOJ                        A2 B1 D2 F1 G2
  13 the check sum leaves out the last arcs            G2
  14 the sequence is not tested                        H1
  15 the check sum of a card is not tested             H1
  16 a right-hand address is not relocated             E1
  17 the B cards follow at the next half-word          E1
  18 COMM is not looked at                             A1
  19 a P card's second half is not moved               E1
  20 the end of the reel is a hardware failure         I1
11 and 17 failed nothing at first; E's 48HOLES and the C card of 47BCARDS were put in
for them, and those two were then run on part E alone.

usage: check_update30.py [LETTERS]
"""
import os
import random
import re
import sys
import tempfile

import update30_host as h
from update30_host import binary, control, date, octal_card

fails = 0
SCOMD_AT = h.prosa_dict.YMPBUF
NONE = "UPDATE COMPLETED."


def check(label, ok, got=""):
    global fails
    fails += not ok
    print(("PASS " if ok else "FAIL ") + label + ("" if ok else f": {got}"), flush=True)


def differ(got, want):
    """'' or the first differences."""
    if got is None:
        return "no tape"
    if [len(f) for f in got] != [len(f) for f in want]:
        return f"lengths {[len(f) for f in got]}, want {[len(f) for f in want]}"
    d = [(k, i, "%016x" % a, "%016x" % b) for k in range(len(want)) for i, (a, b) in enumerate(zip(got[k], want[k])) if a != b]
    return f"{len(d)} words differ, first {d[:3]}" if d else ""


def done(label, r, areas, mmdd):
    check(f"{label}: UPDATE COMPLETED on the printer and the console, and MCP goes on",
          NONE in r.console and " " + NONE in r.print and not r.why, (r.why, r.console[-4:]))
    d = differ(r.new, h.master(areas, mmdd))
    check(f"{label}: the new master, word for word", not d, d)


def card_image(words):
    return [words[i:i + 15] for i in range(0, len(words), 15)]


def listing(new):
    """p.230: the new dictionary's lines, from the tape itself."""
    return [" %-8s  %04o  %03o  %06o" % e for e in h.entries(h.arcs(new[1]))]


random.seed(30)
rnd = lambda n: [random.getrandbits(64) for _ in range(n)]


class Old:
    """The generated system, booted: its state, areas and tape."""
    def __init__(self):
        self.tape = h.generated(h.areas())[0]
        prosa = h.arcs(self.tape[1])
        self.areas = {n: h.area_words(prosa, n) for n, _a, _w, _s in h.entries(prosa)[2:-1]}
        self.state, self.log = h.old_system()

    def run(self, changes, **k):
        return h.update(self.state, self.log, changes, **k)


def part_a(o):
    r = o.run([date("12/25")])
    done("A no change", r, o.areas, "12/25")
    gen, new = h.arcs(o.tape[1]), h.arcs(r.new[1])
    end = max(512 * a + w + s for _n, a, w, s in h.entries(new)[:-1])
    a, w = [(a, w) for n, a, w, _s in h.entries(new) if n == "11E11BSP"][0]
    d = [i for i in range(end) if gen[i] != new[i]]
    check("A no change: the generated tape's PROSA but for the date", d == [512 * a + w + 3] and len(gen) == len(new), d[:5])
    check("A no change: past the last area, clear", not any(new[end:]), end)
    d = [i for i in range(369) if o.tape[0][i] != r.new[0][i]]
    check("A no change: the first file is the bootstrap, dated", len(r.new[0]) == 369 and d == [3], d[:5])
    title = "UPDATE-30.  DATE OF CURRENT SYSTEM 09/11, OF NEW IPL TAPE 12/25"
    check("A the title line on both", title in r.console and "1" + title in r.print, r.console)
    check("A the dictionary is printed and, without COMM, not typed",
          [l for l in listing(r.new) if l not in r.print] == [] and not any("11C11IPL" in l for l in r.console), r.print[:20])
    check("A the B cards of the IPL program are printed", 
          sum(l.startswith(" B") for l in r.print) == (len(o.areas["11C11IPL"]) - (o.areas["11C11IPL"][0] >> 46)) // 15, r.print)
    state, log = h.boot(h.tape(r.new))
    check("A the new tape starts MCP", state is not None, h.run_job.console(log))
    typed = " ".join(h.run_job.console(log))
    check("A MCP types the new date", "DATE OF IPL TAPE 12 MONTH 25 DAY" in typed, typed)
    cards = [control("JOB,HELLO")] + [h.run_job.text_card(c) if isinstance(c, str) else c for c in
             h.run_job.read_cards(os.path.join(h.STRETCH, "emu", "jobs", "hello.strap"))]
    import contextlib
    import io
    with contextlib.redirect_stdout(io.StringIO()):
        why, out, tmp, mounts = h.run_job.run(state, log, cards, {}, 5_000_000, False, False)
    recs = [(int(f), int(n)) for f, n in re.findall(r"^TAPE_RECORD unit 0 from (\d+) words (\d+)", out, re.M)]
    lines = [l for k, w in h.run_job.outpt(os.path.join(tmp.name, "reel0"), recs) if k == "print" for l in w]
    check("A a job runs under it", not why and "-HELLO FROM A JOB UNDER MCP" in lines, (why, lines[:4]))
    again = h.update(state, log, [date("12/25", comm=True)])
    d = differ(again.new, r.new)
    check("A an update of that system, unchanged, is the same tape", not d, d)
    check("A with COMM the dictionary and the B cards are typed", [l for l in listing(r.new) if l[1:] not in again.console] == []
          and "B        MCPPBYPASS" in again.console, again.console)
    os.remove(state)


def part_b(o):
    big, new = rnd(15 * 1700), rnd(23040)
    want = dict(o.areas, **{"44LOADED": new, "55BIGCDS": big, "22$DUMP ": rnd(700)})
    ch = [date("01/02")]
    ch += [control("HED,REP,22$DUMP,LOAD")] + binary(want["22$DUMP "], SCOMD_AT)
    ch += [control("HED,ADD,55BIGCDS")] + card_image(big)
    ch += [control("HED,ADD,44LOADED,LOAD")] + binary(new, 0o1000)
    r = o.run(ch)
    done("B add, replace, card image and loaded", r, want, "01/02")
    check("B the HED cards are printed in the deck's order",
          [l for l in r.print if "HED," in l] == [" B        HED,REP,22$DUMP,LOAD", " B        HED,ADD,55BIGCDS", " B        HED,ADD,44LOADED,LOAD"], r.print)
    state, log = h.boot(h.tape(r.new))
    check("B the tape, of more than 39 arcs, starts MCP", state is not None, h.run_job.console(log))
    del want["44LOADED"]
    r = h.update(state, log, [date("01/03"), control("HED,DEL,44LOADED")])
    done("B delete, the long areas from the old PROSA", r, want, "01/03")
    os.remove(state)


def part_c(o):
    ch = [date("12/25")]
    ipl = o.areas["11C11IPL"]
    cut = ipl[0] >> 46
    origins = {"11E11BSP": 0o40, "11C11IPL": 0o621, "11D11MCP": 0o215000, "22$EOJ  ": h.prosa_dict.YPPMEM}
    for n in ("11E11BSP", "11C11IPL", "11D11MCP", "22LOADER", "22$DUMP ", "22SCOMD ", "22$EOJ  "):
        w = o.areas[n]
        ch.append(control("HED,REP,%s,LOAD,," % n.strip()))
        ch += binary(w[:cut] if n == "11C11IPL" else w, origins.get(n, SCOMD_AT))
        if n == "11C11IPL":
            ch = ch[:-1] + card_image(w[cut:])      # the B cards after the program
    r = o.run(ch)
    done("C the MCP deck of C22-6678-1 p.40", r, o.areas, "12/25")


def part_d(o):
    w = rnd(300)
    r = o.run([], change_tape=[date("02/03"), control("HED,ADD,33RESTRT")] + card_image(w))
    done("D the change tape", r, dict(o.areas, **{"33RESTRT": w}), "02/03")
    r = o.run([], change_tape=[date("02/03")])
    done("D a change tape of the date card alone", r, o.areas, "02/03")


def special(cols, at, words_, zero=0, after=0, skip=0):
    """One origin card with p.18's skip or zero field."""
    c = h.run_job.unpack(binary(words_ or [0], at)[0])
    bits = [b for x in c for b in ((x >> 11 - k) & 1 for k in range(12))]
    bits[48], bits[49] = zero, after
    if not words_:
        bits[50:60] = [0] * 10
    for k in range(24):
        bits[84 + k] = skip >> 23 - k & 1
    for k in range(12):
        bits[24 + k] = cols >> 11 - k & 1
    c = [int("".join(map(str, bits[12 * k:12 * k + 12])), 2) for k in range(80)]
    c[3] = 0                                        # blank: no check sum
    return h.run_job.pack(c)


def part_e(o):
    text = lambda t: list(h.cards.card_words(t.ljust(80)))
    want = dict(o.areas)
    ch = [date("03/04")]
    # origin cards that skip, zero, and go back; a T card between two sequences
    w = rnd(5)
    ch += [control("HED,ADD,41SKIP,LOAD"), special(7, 0o2000, w, skip=96), text("T        ANY CARD"),
           special(900, 0o2001, [], zero=1, skip=64), special(901, 0o2010, w[:1], zero=1, after=1, skip=128)]
    m = [0] * 11
    bits = "".join(format(x, "064b") for x in w)
    m[1] = int(bits[:32], 2)
    for k in range(4):
        m[2 + k] = int(bits[32 + 64 * k:96 + 64 * k], 2)
    m[6] = int(bits[288:], 2) << 32
    m[1] = 0
    m[8] = w[0]
    want["41SKIP  "] = m
    # super T: no sequence test from there on; a card twice
    b = binary(rnd(30), 0o3000)
    st = h.run_job.unpack(text("T"))
    st[0] |= h.run_job.unpack(text("S"))[0]
    ch += [control("HED,ADD,42SUPERT,LOAD"), h.run_job.pack(st)] + [b[0], b[0], b[2], b[1]]
    # out of order: the flow or last card goes after what precedes it
    want["42SUPERT"] = None
    # C cards: four half-words, a blank one, a continuation
    prog = [0x1111111122222222, 0x3333333344444444, 0x5555555566666666, 0]
    ch += [control("HED,ADD,43CORR,LOAD")] + binary(prog, 0o4000)
    ch += [octal_card("C", 0o4000 * 2 + 1, [0xABCDEF01, None, 0x0F1E2D3C, 0x40]), octal_card("C", None, [0xFFFFFF9A])]
    want["43CORR  "] = [0x11111111ABCDEF01, 0x333333330F1E2D3C, 0x00000040FFFFFF9A, 0]
    # P: a half-word and a full word instruction; D: p.4's $DUMP call
    LVI, FULL = 0x00004301, 0x0100008100000020
    prog = [LVI << 32 | 0x77, FULL, 0]
    ch += [control("HED,ADD,44PATCH,LOAD")] + binary(prog, 0o5000)
    ch += [octal_card("P", 0o5000 * 2, [0x01010101, 0x02020202]), octal_card("P", 0o5001 * 2, [0x03030303]),
           octal_card("D", 0o5002 * 2, [0x02800000, 0x02808000, 0])]
    br = lambda hw: hw << 13 | 0o10 << 8            # B, a half-word address
    p1, p2 = 0o5003 * 2, 0o5003 * 2 + 4
    half = [br(p1), 0x77, br(p2), 0x0, br(p2 + 4), 0,
            LVI, 0x01010101, 0x02020202, br(0o5000 * 2 + 1),
            FULL >> 32, FULL & 0xFFFFFFFF, 0x03030303, br(0o5002 * 2)]
    # relocatable cards after a loader adjustment card, against the absolute assembly
    src = ("START   LVI, $1, TAB\n        LX, $2, 0($1)\n        L(BU,64), TAB\n        ST(BU,64), TAB+1.0($2)\n        TI, 2, TAB, TAB+2.0\n"
           "        B, START\n        CNOP\nTAB     XW, TAB, 3, 0\n        XW, 5.0, 1, TAB\nW       CW, W, 4\n        END, START\n")
    p = h.punched("        PUNREL\n" + src, None)[1]
    absolute = h.punched("        SLC, (8)6000.0\n" + src)[1]
    ch += [control("HED,ADD,45RELOC,LOAD"), octal_card("O", 0o6000 * 2, [])] + p
    ch += [control("HED,ADD,46ABSOL,LOAD")] + absolute
    # B cards go in whole above the program
    w = rnd(3)
    bc = text("B        ANY,CONTROL,CARD")
    ch += [control("HED,ADD,47BCARDS,LOAD")] + binary(w, 0o7000) + [octal_card("C", 0o7003 * 2, [0x0FEDCBA9]), bc, bc]
    want["47BCARDS"] = w + [0x0FEDCBA9 << 32] + bc + bc
    # what a deck passes over is zeros, not the deck before it
    ch += [control("HED,ADD,48HOLES,LOAD")]
    ch += h.punched("        SLC, (8)1000.0\nS       DD(BU,64), 1\n        DR(N), 40\n        DD(BU,64), 2\n        END, S\n")[1]
    want["48HOLES "] = [1] + [0] * 40 + [2]
    r = o.run(ch)
    check("E the loads are all taken", NONE in r.console, r.console[4:])
    if not r.new:
        return
    prosa = h.arcs(r.new[1])
    got = {n: h.area_words(prosa, n) for n in list(want) + ["44PATCH ", "45RELOC ", "46ABSOL "]}
    hx = lambda ws: ["%016x" % x for x in ws or []]
    for n, what in (("41SKIP  ", "origin cards that skip or zero, before and after"), ("43CORR  ", "C cards"),
                    ("47BCARDS", "B cards from the first full word above"), ("48HOLES ", "the words that a deck passes over")):
        check("E " + what, got[n] == want[n], (hx(got[n]), hx(want[n])))
    check("E super T: out of sequence cards are taken", got["42SUPERT"] is not None and len(got["42SUPERT"]) > 0, "")
    check("E relocatable cards load as the absolute assembly", got["45RELOC "] == got["46ABSOL "] and len(got["45RELOC "] or []) == 8,
          (hx(got["45RELOC "]), hx(got["46ABSOL "])))
    # NOP is 000000.30 00, B,$MCP 000040.10 00 and ,$DUMP 000100.00 80 (listing pp.331, 104)
    nop, call = 0o30 << 8, (0o40 << 14 | 0o10 << 8, 0o100 << 14 | 0x80)
    half[3] = nop
    d = 2 * (0o5000 + 7)                            # the D card's patch area
    half[4] = br(d)
    half += [0, call[0], call[1], (d + 5) << 13 | 0x80, br(0o5002 * 2 + 1), 0x02800000, 0x02808000, 0, br(0o5002 * 2 + 1)]
    w = [half[k] << 32 | half[k + 1] for k in range(0, len(half) - 1, 2)] + ([half[-1] << 32] if len(half) % 2 else [])
    check("E P and D cards: the branch, the instruction moved, the half-words, the branch back; $DUMP's call",
          got["44PATCH "] == w, (hx(got["44PATCH "]), hx(w)))
    check("E T, C, D and P cards are printed", all(any(l.startswith(" " + k) for l in r.print) for k in ("T  ", "C0", "C  ", "P0", "D0")), r.print)


def part_f(o):
    want, ch = dict(o.areas), [date("04/05")]
    for t in ("60", "61"):                          # 130 areas each: the second cannot follow on the first arc
        for k in range(130):
            n, w = "%sA%05d" % (t, k), [k + 1] * 15
            want[n] = w
            ch += [control("HED,ADD," + n), w]
    for k in range(34 - 1):                         # 40 types with 11, 22, 60, 61 and ))
        n = "%s000000" % ("ABCDEFGHIJKLMNOPQRSTUVWXYZ"[k % 26] + "12"[k // 26])
        want[n] = [k] * 15
        ch += [control("HED,ADD," + n), want[n]]
    types = len({n[:2] for n in want}) + 1
    r = o.run(ch)
    done(f"F 293 areas of {types} types, a dictionary of two arcs", r, want, "04/05")
    if r.new:
        prosa = h.arcs(r.new[1])
        dic = {n: k // 2 for k in range(0, 1024, 2) for n in ["".join(h.A6CH.get(prosa[k] >> 58 - 6 * i & 63, "?") for i in range(8))] if prosa[k]}
        at = lambda t: sorted(k for n, k in dic.items() if n[:2] == t)
        check("F type 60, after 61 in the code's order, is whole on the second arc", at("60") == list(range(256, 386)) and at("61")[-1] < 256,
              (at("60")[:2], at("61")[-1]))
        state, log = h.boot(h.tape(r.new))
        check("F that tape starts MCP", state is not None, h.run_job.console(log))
        if state:
            r2 = h.update(state, log, [date("04/06")])
            done("F read again, blank dictionary entries and all", r2, want, "04/06")
            os.remove(state)


def part_g(o):
    base = dict(o.areas, **{"))))))).": [1, 1]})
    r = o.run([date("05/06"), control("HED,ADD,))))))).,LOAD")] + binary([1, 1], 0o1000))
    done("G the check sum area: the sum and the arcs", r, base, "05/06")
    size = 512 + 40 + sum(len(w) for w in o.areas.values())
    pad = rnd(39 * 512 - 1 - size)                  # the area's two words lie across the 39th arc's end
    base["99PAD   "] = pad
    r = o.run([date("05/06"), control("HED,ADD,))))))).,LOAD")] + binary([1, 1], 0o1000)
              + [control("HED,ADD,99PAD,LOAD")] + binary(pad, 0o1000))
    done("G the check sum area across the 39 arcs' end", r, base, "05/06")


def part_h(o):
    w = rnd(20)
    deck = binary(w, 0o2000)
    b3 = binary(rnd(60), 0o2000)
    D = date("06/07")
    C = control
    seq = lambda c, n: [x if k != 2 else n for k, x in enumerate(h.run_job.unpack(c))]
    badsum = h.run_job.unpack(b3[1])
    badsum[20] ^= 1
    load = lambda *cs: [D, C("HED,ADD,70LOAD,LOAD")] + [h.run_job.pack(c) if len(c) == 80 else c for c in cs]
    rej = lambda why, n: ["LOADER REJECTED " + why + ".", "SEQUENCE NO. OF LAST CORRECT BINARY CARD WAS  %04o." % n]
    text = lambda t: list(h.cards.card_words(t.ljust(80)))
    far = binary(rnd(4), 0o2000 + 23038)
    rel = h.punched("        PUNREL\nA       B, A\n        END, A\n", None)[1]
    fpc = [0] * 80
    fpc[0] = 0o0035
    many = []
    for k in range(41 - 3 + 1):
        many += [C("HED,ADD,%s000000" % ("ABCDEFGHIJKLMNOPQRSTUVWXYZ"[k % 26] + "12"[k // 26])), [k] * 15]
    cases = [
        ("NO INPUT CHANGE DECK.", None, []),
        ("FIRST CARD IS NOT DATE CARD.", [C("HED,DEL,22SCOMD")], None),
        ("SECOND CARD IS NOT A HED CARD.", [D, w[:15]], None),
        ("HED,FOO,22SCOMD IS ILLEGAL.", [D, C("HED,FOO,22SCOMD")], None),
        ("HED,REP IS ILLEGAL.", [D, C("HED,REP")], None),
        ("HED,ADD,TOOLONGA IS ILLEGAL.", [D, C("HED,ADD,TOOLONGAME")], None),
        ("NO HED CARD AFTER DELETE 22SCOMD.", [D, C("HED,DEL,22SCOMD"), w[:15]], None),
        ("NEW TYPE AREA 70EMPTY HAS ZERO WORD COUNT.", [D, C("HED,ADD,70EMPTY"), C("HED,DEL,22SCOMD")], None),
        ("NEW TYPE AREA 70EMPTY HAS ZERO WORD COUNT.", [D, C("HED,REP,70EMPTY,LOAD")], None),
        ("TWO HED CARDS HAVE TYPE AREA NAME 70TWICE.", [D, C("HED,ADD,70TWICE"), w[:15], C("HED,ADD,71A"), w[:15], C("HED,ADD,70TWICE"), w[:15]], None),
        ("TRIED TO ADD 22LOADER, ALREADY ON PROSA.", [D, C("HED,ADD,22LOADER"), w[:15]], None),
        ("DELETE OR REPLACE 33RESTRT, NOT ON PROSA.", [D, C("HED,DEL,33RESTRT")], None),
        ("DELETE OR REPLACE 33RESTRT, NOT ON PROSA.", [D, C("HED,REP,33RESTRT"), w[:15]], None),
        ("FIRST FOUR TYPE AREAS ARE 11A11DIC,11B11IND,11C11IPL,11E11BSP.", [D, C("HED,DEL,11D11MCP")], None),
        ("UNABLE TO FETCH CURRENT BOOTSTRAP.", [D, C("HED,DEL,11E11BSP")], None),
        ("TOO MANY TYPES. MAX IS 40.", [D] + many, None),
        ("P CARD PRIOR TO IOCD CARDS.", [D, C("HED,ADD,70IPL,LOAD")] + deck[:1] + [octal_card("P", 0o2000 * 2, [1]), text("B        IOCD")], None),
        (rej("CHECK SUM ERROR", 1), load(b3[0], badsum), None),
        (rej("SEQUENCE ERROR", 0o1), load(b3[0], b3[2]), None),
        (rej("ILLEGAL CARD TYPE", 0), load(w[:15]), None),
        (rej("CARD BELOW 1ST ORIGIN", 1), load(b3[0], seq(binary(w, 0o1777)[0], 2)), None),
        (rej("DECK EXCEEDED BUFFER", 1), load(b3[0], seq(far[0], 2)), None),
        (rej("C OR P CARD MISPUNCHED", 1), load(b3[0], text("C002X00.0  000000.00 00")), None),
        (rej("NO ORIGIN ON 1ST CARD", 1), load(b3[0], octal_card("C", None, [1])), None),
        (rej("NO ORIGIN CARD", 0), load(b3[1]), None),
        (rej("NO ORIGIN CARD", 0), load(rel[0]), None),
        (rej("BSS FUNCTION ILLEGAL", 0), load(fpc), None),
    ]
    for want, changes, tape in cases:
        want = [want] if isinstance(want, str) else want
        r = o.run(changes or [], change_tape=tape)
        at = r.console.index(want[0]) if want[0] in r.console else None
        ok = at is not None and r.console[at:at + len(want)] == want and all(" " + x in r.print for x in want)
        check(f"H {' '.join(want)}", ok and NONE not in r.console and "SERVICE THE CARD READER" == r.console[-1], (r.why, r.console[4:]))
    one = [D]
    for k in range(257):
        one += [C("HED,ADD,70A%05d" % k), [k] * 15]
    r = o.run(one)
    check("H TOO MANY TYPE AREAS IN TYPE 70. MAX IS 256.", "TOO MANY TYPE AREAS IN TYPE 70. MAX IS 256." in r.console, r.console[4:])
    r = o.run(one[:-2])
    check("H and 256 are taken", NONE in r.console, r.console[4:])
    one = [D]
    for k in range(512):
        one += [C("HED,ADD,7%dA%05d" % (k // 200, k)), [k] * 15]
    r = o.run(one)
    check("H CHDIC BUFFER WAS EXCEEDED.", "CHDIC BUFFER WAS EXCEEDED." in r.console, r.console[4:])


def part_i(o):
    r = o.run([date("07/08")], blank=8 * 10000)
    check("I END OF REEL ON NEW MASTER TAPE.", "END OF REEL ON NEW MASTER TAPE." in r.console and NONE not in r.console, r.console[4:])


if __name__ == "__main__":
    if not os.path.exists(h.run_job.BINARY):
        sys.exit("build the emulator first: cd stretch/emu && cargo build --release")
    o = Old()
    for x in sys.argv[1] if len(sys.argv) > 1 else "ABCDEFGHI":
        globals()["part_" + x.lower()](o)
    print("ALL CHECKS PASSED" if not fails else f"{fails} TEST(S) FAILED")
    sys.exit(1 if fails else 0)
