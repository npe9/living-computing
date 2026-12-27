#!/usr/bin/env python3
"""check_restart.py -- decks/restart.strap (33RESTRT, the Restart program) and
decks/restart_boot.strap (its bootstrap), A RECONSTRUCTION, on the emulator under
IBM's March 1963 MCP.  docs/restart.md has the pages and what is CHOSEN.

THE EMULATOR ONLY: not yet run on the Bluespec model.

Every case starts from a system tape that decks/update30.strap makes here with 33RESTRT
and the check sum area ))))))). on it, and that MCP is booted from.  A job then
runs and THE SYSTEM IS LOST: the machine is stopped where a case says and MCP never
goes on.  The operator (ours) loads the bootstrap, with the option keys set.

HOST SCAFFOLDING, OURS.  The emulator's IPL key reads the tape channel only, so the host
stands in for a card reader's initial program load: it puts the bootstrap's words
in storage, and does what its first full word does (STORE INSTRUCTION COUNTER IF,
BRANCH DISABLED, with the interruption system off during it: Reference Manual p.126).

  A. The system: UPDATE-30 puts the two areas on PROSA, and the new tape boots.
  B. A job is lost with print lines, cards and a message in MCP's buffers and no output
     tape mounted yet.  Keys 60-63 off: MCP comes back from the disk alone.
  C. The same with keys 62 and 63: what comes out is, line for line and card for card,
     what THE SAME JOB prints and punches when it is not lost.
  D. The new MCP is the one the tape IPL makes, word for word but for the clock; its
     next job runs, and prints what it prints under the other.
  E. The output tape is mounted and has records on it: they stay, and the rest follows.
     Print and punch buffers in each state: lines in one; one on its way; one full; one
     full and one on its way (that state is set by hand from the one before).
  F. Lost inside MCP with a message not typed: only Restart types it.  The instruction
     counter's half word.
  G. The check sum: one bit of PROSA changed on the disk; the same with key 60; no
     check sum area.
  H. The other ends: 33RESTRT, the IPL bootstrap or the last entry not in the
     dictionary; the instruction counter at 41 octal; nothing in the buffers.

INJECTIONS, tests/check_restart_inject.py, one bug at a time in a copy of a deck.
OBSERVED 2026-12-25, the parts with a FAIL and how many:
   1 the track is not taken off the arc                B2 C4 D4 E14 F1 G5 H3
   2 one word is read, not two tracks                  B2 C4 D4 E14 F1 G5 H3
   3 41 octal is not looked for                        H1
   4 the half word of the counter is not told          B1 C1 F1
   5 the commentator's write pointer is not looked at  F1
   6 W is not written                                  E3
   7 the output buffer pointer read the other way      C1 E5
   8 the rest of a print buffer is not blanked         C1 E3
   9 an index left in W is used                        E2
  10 a full T is not written                           E3
  11 the punch's W is not written                      E2
  12 a full punch T is not written                     E2
  13 the sums are not compared                         G3
  14 the sum's own word is counted wrongly             B1 C1 D4
  15 key 60 is not looked at                           G1
  16 the last entry is not looked for                  H1
  17 storage below is not cleared                      D1
  18 storage above is not cleared                      D1
  19 the arcs are not counted into SDKMCP              B1 C1 D4 G2
  20 the size of storage is not kept                   D1
  21 the exchange's old rejects stay on                B1 C1 D4 G2
5 and 17 failed nothing at first: F's write pointer and D's storage below MCP were put
in for them (and 18 with them).  An older 13, which cut the sum's READs shorter, was no
bug and was replaced.  1-4, 6-12, 14-16 and 19-21 ran before those two cases were added.
"""
import os
import re
import shutil
import struct
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import update30_host as host                                # noqa: E402
from update30_host import control, date, binary, run_job    # noqa: E402

STRETCH = host.STRETCH
RESTART = os.environ.get("RESTART_DECK") or os.path.join(STRETCH, "decks", "restart.strap")
BOOT = os.environ.get("RESTART_BOOT_DECK") or os.path.join(STRETCH, "decks", "restart_boot.strap")
# Half-words of the listed MCP where a case loses the system.
JRITE = 0o233342 * 2 + 1    # the commentator is about to give the WRITE of p.302 l.53, in JIOGO
PRINTW = 0o222265 * 2 + 1       # p.204 l.8: the print buffer is W and its WRITE is not given
PUNCHW = 0o222157 * 2 + 1       # p.202 l.11: the punch buffer the same
CBTA, CBWA = 0o223743, 0o223744
TMP = tempfile.TemporaryDirectory(prefix="restart.")
FAILS = []


def check(label, ok, got=""):
    print(("PASS " if ok else "FAIL ") + label + ("" if ok else "  " + str(got)[:1500]), flush=True)
    if not ok:
        FAILS.append(label)


def tmp(name):
    return os.path.join(TMP.name, name)


def read(path):
    with open(path) as fh:
        return fh.read()


class Program:
    def __init__(self, path):
        self.p2, self.deck = host.punched(read(path), 0)

    def at(self, name):
        return self.p2.val.symbol_value(self.p2.st.search(name))[0] // 32

    def words(self):
        import strap_asm
        return strap_asm.assemble(read(BOOT)).words


# ---- the jobs --------------------------------------------------------------------
def job(name, lines, cards, say, lost):
    """A job that prints, punches and types, then stops for ever, or ends."""
    s = ["        SLC,(8)200000.0", "START   LCI,$1,1.0"]
    if lines:
        s += ["        B,$MCP", "        ,$SPR", "        ,LINE", "        ,%d." % lines]
    if cards:
        s += ["        B,$MCP", "        ,$SPU", "        ,CARD", "        ,%d." % cards]
    if say:
        s += ["        B,$MCP", "        ,$COMM", "        ,SAY", "        ,2."]
    s += ["LOST    B,$"] if lost else ["        B,$MCP", "        ,$EOJ"]
    s += ["        CNOP"]
    for k in range(lines):
        t = (" LINE %02d OF %s" % (k + 1, name)).ljust(136)
        s += ["%-7s (A*)DD(BU,64,8),%s*" % ("LINE" if k + i == 0 else "", t[i:i + 8]) for i in range(0, 136, 8)]
    for k in range(cards):
        s += ["%-7s DD(BU,64,8),%s" % ("CARD" if k == 0 else "", ",".join(str(1000 * (k + 1) + i) for i in range(15)))]
    s += ["SAY     (IQS*)DD(BU,64,8),I AM LOS*", "        (IQS*)DD(BU,64,8),T NOW   *", "        END,START"]
    p2, deck = host.punched("\n".join(s) + "\n")
    at = p2.val.symbol_value(p2.st.search("LOST"))[0] // 32 if lost else None
    return [control("JOB," + name), control("TYPE,GO"), control("LIM,200000,210000")] + deck + [control("JOB,LASTCARD")], at


def outpt(path, log):
    recs = [(int(f), int(n)) for f, n in re.findall(r"^TAPE_RECORD unit 0 from (\d+) words (\d+)", log, re.M)]
    return run_job.outpt(path, recs)


class Out:
    pass


def run(system, deck, stop=None):
    """A job under a saved MCP; stop: the half-word where the system is lost."""
    state, log = system
    r, keep = Out(), run_job.VWAIT
    if stop is not None:
        run_job.VWAIT = stop            # run_job stops at the first arrival there
    try:
        r.why, r.log, d, r.mounts = run_job.run(state, log, deck, {}, 100_000_000, False, False)
    finally:
        run_job.VWAIT = keep
    r.log = r.log[len(log):]
    r.console = run_job.console(r.log)
    r.state = tmp("s%d" % len(os.listdir(TMP.name)))
    shutil.copy(os.path.join(d.name, "state"), r.state)
    reel = os.path.join(d.name, "reel0")
    r.out = outpt(reel, r.log) if os.path.exists(reel) else []
    r.system = (r.state, r.log)
    d.cleanup()
    return r


def lose(system, name, lines, cards, say=False, at=None):
    deck, here = job(name, lines, cards, say, True)
    return run(system, deck, at or here)


# ---- the saved state --------------------------------------------------------------
def counter(state):
    """The instruction counter, a half-word number (emu/src/state.rs)."""
    with open(state, "rb") as fh:
        return struct.unpack(">QQ", fh.read(16))[1]


def disabled(state):
    with open(state, "rb") as fh:
        b = bytearray(fh.read())
    b[16:24] = bytes(8)
    new = tmp("d%d" % len(os.listdir(TMP.name)))
    with open(new, "wb") as fh:
        fh.write(b)
    return new


def disk_changed(state, word, flip):
    """The state with bits of a word of the disk changed: after 12 words and the five
    control words come the images, the disk the sixth."""
    with open(state, "rb") as fh:
        v = list(struct.unpack(">%dQ" % (os.path.getsize(state) // 8), fh.read()))
    at = 12 + 5
    for _ in range(5):
        at += 2 + 2 * v[at + 1]
    for k in range(at + 2, at + 2 + 2 * v[at + 1], 2):
        if v[k] == word:
            v[k + 1] ^= flip
            break
    else:
        raise SystemExit("the disk's word %d is zero" % word)
    new = tmp("k%d" % len(os.listdir(TMP.name)))
    with open(new, "wb") as fh:
        fh.write(struct.pack(">%dQ" % len(v), *v))
    return new


def dump(state, first, n):
    _c, o = run_job.emulate("host\nloadstate %s\ncap 1\ndump %d %d\n" % (state, first, n))
    return [int(w, 16) for w in re.findall(r"^MEMDUMP \d+ ([0-9a-f]{16})$", o, re.M)]


# ---- Restart ----------------------------------------------------------------------
def restart(state, keys="", mount=False, poke=(), ic=None, hopper=False, stop=(run_job.ZJOBC1, 40)):
    """The operator's part.  keys: the option keys latched, of 60-63; mount: ready a
    blank output reel when it is asked for; hopper: two blank cards in the reader, as the
    bench that boots the tape has.  He signals at each wait."""
    r = Out()
    loop = PROGRAM.at("CSW1")
    ic = counter(state) if ic is None else ic
    r.state = tmp("r%d" % len(os.listdir(TMP.name)))
    k = sum(1 << 63 - int(x) for x in keys.split())
    t = ["host", "log", "pctrail", "waitio", "rewindcs", "timer %d" % run_job.TIMER, "loadstate " + disabled(state)]
    t += ["word %d %016x" % (a, w) for a, w in list(LOADER.words().items()) + list(poke)]
    t += ["word %d %016x" % (0o777, ic << 45), "switch 0 %016x" % k, "start %d" % LOADER.at("BOOT")]
    if mount:
        t += ["opsig %d 34 0 1" % loop]
    n = 2 if mount else 1
    t += ["setswitch %d %d 0 0" % (loop, n), "key %d %d SIGNAL" % (loop, n), "cap 20000000"]
    t += ["stopat %d %d" % stop, "savestate " + r.state, "savereel 0 " + tmp("reel")]
    env = {}
    if hopper:
        with open(tmp("hopper"), "w") as fh:
            fh.write("%016x\n" % 0 * 32)
        t += ["hopper " + tmp("hopper")]
    if mount:
        with open(tmp("blank"), "wb") as fh:
            fh.write(bytes(run_job.BLANK))
        env["STRETCH_TAPE_0"] = tmp("blank")
    _code, r.log = run_job.emulate("\n".join(t) + "\n", env)
    r.console = run_job.console(r.log)
    r.out = outpt(tmp("reel"), r.log)
    r.up = "STOPPED DELIBERATELY at half-word %d " % stop[0] in r.log
    m = re.search(r"^HALTED at half-word (\d+)", r.log, re.M)
    r.halt = m and int(m[1])
    r.steps = int(re.search(r"^PC TRAIL: .* after (\d+) steps", r.log, re.M)[1])
    r.system = (r.state, r.log)
    return r


def location(hw):
    return "%06o.%s" % (hw >> 1, "40" if hw & 1 else "00")


def told(name, state):
    return ["$ READ FROM DISK OK.",
            "$ IPL OCCURRED DURING JOB %s IN BYPASS   MODE WITH IC = %s." % (name.ljust(8), location(counter(state)))]


OPTIONS = "$ SET UP THE IPL OPTIONS AND PUSH CNSL CS."
BEGIN, END, NONE = "$ BEGIN WRITE OF OUTPUT BUFFERS", "$ END BUFFER WRITE.", "$ NO OUTPUT"
MOUNT = "$ MNT AND RDY OUTPUT TP ON CH34, UN0."
BAD = ["$ CHECK SUM INCORRECT", "$ IPL THE TAPE"]


def lines(out):
    """The printed lines of a reel, less the blank ones that fill a record: MCP's have a
    '-' and nothing else (listing p.210 l.22, p.204 ll.18-24)."""
    return [l for kind, what in out if kind == "print" for l in what if l not in ("-", "")]


def cards(out):
    return [c for kind, what in out if kind == "punch" for c in what if any(c)]


def clockless(ls):
    return [re.sub(r"\d\d([/:])\d\d\1\d\d", "TIME", l) for l in ls]


FOLLOWS = " OUTPUT AT IPL FOLLOWS. SOME OUTPUT MAY BE REPEATED..."


def same_mcp(booted, lost, image):
    """Storage as MCP first waits for a job: (after the tape IPL, after Restart, the
    words that the clock changes).  Restart is stopped at X13, where it enters the IPL
    program, and goes on with $6 and $7 as the tape IPL has them there: a word count and
    a loop's count, left over from the tape (listing p.16), that MCP saves but never uses.
    The clock's words are those that differ after two IPLs of the one tape with the clock
    at different speeds."""
    x13 = 0o655 * 2
    text = host.generated_text()
    with open(tmp("tape"), "wb") as fh:
        fs = host.files(image)
        fh.write(b"".join(w.to_bytes(8, "big") for w in fs[0] + [host.MARK] + fs[1]))
    ipl = "host\n" + re.sub(r"(?m)^stopat .*$", "%s", text)
    env = {"STRETCH_TAPE": tmp("tape")}
    _c, o = run_job.emulate(ipl % ("stopat %d 1" % x13) + "dump 22 2\n", env)
    left = re.findall(r"^MEMDUMP (\d+) ([0-9a-f]{16})$", o, re.M)
    r = restart(lost, hopper=True, stop=(x13, 1), poke=[(0o61000, 1)])
    done = "stopat %d 200\nsavestate %s\n" % (run_job.ZJOBC1, tmp("done"))
    run_job.emulate("host\nwaitio\ntimer %d\nloadstate %s\n" % (run_job.TIMER, r.state)
                    + "".join("word %s %s\n" % x for x in left) + done)
    b = dump(tmp("done"), 0, 0o300000)
    run_job.emulate(re.sub(r"(?m)^timer \d+$", "timer 60", ipl) % done, env)
    a, c = dump(booted, 0, 0o300000), dump(tmp("done"), 0, 0o300000)
    return a, b, {k for k in range(0o214400, 0o300000) if a[k] != c[k]}


# ---- the cases ---------------------------------------------------------------------
def system(areas):
    state, log = host.old_system()
    deck = [date("05/06")]
    for name, cs in areas:
        deck += [control("HED,ADD,%s,LOAD" % name)] + cs
    r = host.update(state, log, deck)
    new, log = host.boot(host.tape(r.new)) if r.new else (None, "")
    if new is None:
        raise SystemExit("FAIL the system tape does not start MCP: %s" % r.console)
    kept = tmp("system%d" % len(os.listdir(TMP.name)))
    shutil.move(new, kept)
    return (kept, log), r


def main():
    global PROGRAM, LOADER
    PROGRAM, LOADER = Program(RESTART), Program(BOOT)
    sumarea = ("))))))).", binary([1, 1], 0o1000))
    old, _r = system([])
    sys1, r = system([("33RESTRT", PROGRAM.deck), sumarea])
    r_new = r.new
    prosa = host.arcs(r_new[1])
    where = {n: 512 * a + w for n, a, w, _s in host.entries(prosa)}
    check("A 33RESTRT and the check sum area are on PROSA, and the tape boots", {"33RESTRT", "))))))).", "))))))))"} <= set(where))

    # B, C, D
    lost = lose(sys1, "LOSTJOB", 5, 3, True)
    check("B the job is lost with nothing on an output tape", not lost.mounts and not lost.out, lost.mounts)
    r = restart(lost.state)
    check("B no keys: the messages", r.console[:3] == told("LOSTJOB", lost.state) + [OPTIONS], r.console[:6])
    check("B MCP is back, from the disk", r.up and r.console[-1] == "SERVICE THE CARD READER", (r.halt, r.console[-3:]))
    check("B nothing is written", not r.out, r.out)
    plain = r
    r = restart(lost.state, "62 63", mount=True)
    n = r.console.index(OPTIONS) if OPTIONS in r.console else 0
    check("C keys 62 and 63: the messages", r.console[:n] == told("LOSTJOB", lost.state)
          + ["$ BEGIN WRITE OF $COMM OUTPUT.", "I AM LOST NOW", "$ END WRITE OF $COMM OUTPUT.", BEGIN, MOUNT, END], r.console[:n + 1])
    whole = run(sys1, job("LOSTJOB", 5, 3, True, False)[0])
    want, had = lines(whole.out), lines(r.out)
    check("C the lines are the whole job's", had[:1] == [FOLLOWS] and len(had) == 8 and had[1:] == want[:7], (had, want))
    want = [c for c in cards(whole.out)][:4]
    check("C and so are the cards", len(want) == 4 and cards(r.out) == want, (len(cards(r.out)), len(want)))
    check("C and MCP is back", r.up, (r.halt, r.console[-3:]))

    a, b, clock = same_mcp(sys1[0], lost.state, host.tape(r_new))
    diff = [k for k in range(0o214400, 0o300000) if a[k] != b[k]]
    check("D the clock is in few words", 0 < len(clock) < 20, len(clock))
    check("D the new MCP's storage is that of the tape IPL's", len(a) == len(b) == 0o300000 and set(diff) <= clock,
          ["%o %016x %016x" % (k, a[k], b[k]) for k in diff if k not in clock][:40])
    gaps = list(range(0o60406, 0o62000)) + list(range(0o102000, 0o214400))   # past PROSA's 39 arcs; past BUFF
    check("D and below it nothing is left of the lost job", not any(b[k] or a[k] for k in gaps), ["%o" % k for k in gaps if b[k] or a[k]][:20])
    hello = job("HELLO", 4, 1, True, False)[0]
    one, two = run(sys1, hello), run(plain.system, hello)
    check("D the next job runs", two.why in ("", "MCP waits for more cards") and "I AM LOST NOW" in two.console, (two.why, two.console))
    check("D and does what it does under the tape IPL's MCP", lines(two.out) and clockless(lines(one.out)) == clockless(lines(two.out))
          and cards(one.out) == cards(two.out) and clockless(one.console) == clockless(two.console), (two.console, lines(two.out)))
    again = restart(two.state, "62")
    check("D a second Restart, of the system the first one made", again.up, (again.halt, again.console))

    # E
    def salvage(label, name, nl, nc, at=None, poke=None, kinds=None, least=None, leastc=None):
        l = lose(sys1, name, nl, nc, at=at)
        p = [(a, dump(l.state, a, 1)[0] | bit) for a, bit in poke or ()]
        r = restart(l.state, "62", mount=not l.mounts, poke=p)
        whole = run(sys1, job(name, nl, nc, False, False)[0])
        r.old, r.kinds = l.out, [k for k, _w in r.out]
        got = lines(l.out) + lines(r.out)
        want = lines(whole.out)
        k = len(lines(l.out))
        check("E " + label + ": the lines", got[k:k + 1] == [FOLLOWS] and got[:k] + got[k + 1:] == want[:len(got) - 1] and len(got) - 1 >= (least or nl), (got[-20:], len(got), nl))
        got, want = cards(l.out) + cards(r.out), cards(whole.out)
        check("E " + label + ": the cards", got == want[:len(got)] and len(got) >= (leastc or nc), (len(got), nc))
        check("E " + label + ": the records are %s" % kinds, r.kinds == kinds, r.kinds)
        return l, r
    l, r = salvage("the tape is mounted", "SOME", 30, 12, kinds=["print", "print", "punch"])
    check("E it was mounted, and Restart does not ask for it", l.mounts and MOUNT not in r.console, (l.mounts, r.console))
    salvage("a print buffer on its way, the job inside $SPR", "ONWAY", 30, 0, at=PRINTW, kinds=["print", "print", "punch"], least=12)
    l, r = salvage("a print buffer full", "FULL", 22, 0, kinds=["print", "print", "punch"])
    full = l
    check("E it is full", dump(full.state, CBTA, 1)[0] >> 63 == 1)
    l, r = salvage("a punch buffer full", "CFULL", 2, 9, kinds=["print", "print", "punch"])
    check("E the punch's is full", dump(l.state, CBTA, 1)[0] >> 62 & 1 == 1)

    salvage("a punch buffer on its way, the job inside $SPU", "CWAY", 2, 14, at=PUNCHW, kinds=["print", "print", "punch"], leastc=10)
    # One on its way and one full: W's bit is set by hand.  W still has the lines that
    # are on the tape already: SOME OUTPUT MAY BE REPEATED.
    r = restart(full.state, "62", poke=[(CBWA, dump(full.state, CBWA, 1)[0] | 1 << 63 - 6)])
    a, b = lines(full.out), lines(r.out)
    check("E one on its way and one full: the older first", len(a) == 12 and b[:13] == [FOLLOWS] + a and len(b) == 25
          and b[24] == " LINE 22 OF FULL", b)
    # F
    l = lose(sys1, "SILENT", 1, 0, at=JRITE)      # its first message is MCP's own, of the job
    r = restart(l.state, "63")
    check("F the message had not been typed", l.console == [], l.console)
    check("F Restart types it, and the counter is in MCP", clockless(r.console[:5]) == clockless(told("SILENT", l.state))
          + ["$ BEGIN WRITE OF $COMM OUTPUT.", "SILENT     TIME", "$ END WRITE OF $COMM OUTPUT."] and " 233342.40." in r.console[1], r.console[:6])

    p = dump(l.state, 0o233454, 1)[0] + (2 << 14)     # two words have been typed
    r = restart(l.state, "63", poke=[(0o233454, p)])
    check("F it types from the write pointer on", re.fullmatch(r"\W*\d\d:\d\d:\d\d", r.console[3]) is not None, r.console[:6])

    # G
    last = 512 * (len(prosa) // 512) - 1
    while not prosa[last]:
        last -= 1
    for word, label in ((last, "its last word"), (where["22$EOJ  "], "the first word of 22$EOJ"), (where["11E11BSP"] + 3, "a word of the bootstrap")):
        r = restart(disk_changed(lost.state, word, 1))
        check("G one bit wrong in %s" % label, r.console[2:] == [OPTIONS] + BAD and not r.up and r.halt, (r.console, r.halt))
    r = restart(disk_changed(lost.state, last, 1), "60")
    check("G key 60: it is not looked at", OPTIONS in r.console and r.console[3] == "$ NO CHECK SUM" and r.up, (r.console, r.halt))
    sys2, _r = system([("33RESTRT", PROGRAM.deck)])
    r = restart(sys2[0], "62")
    check("G no check sum area", "$ NO CHECK SUM" in r.console and r.up, (r.console, r.halt))
    # H
    check("H nothing in the buffers", r.console[2:5] == [BEGIN, NONE, END] and not r.out, r.console)
    r = restart(old[0])
    check("H 33RESTRT is not on PROSA: a B,$ and no word", r.console == [] and r.halt and not r.up, (r.console, r.halt))
    entry = {}
    for k in range(0, 512, 2):
        entry[prosa[k] >> 16] = k
    for name in ("11E11BSP", "))))))))"):
        r = restart(disk_changed(lost.state, entry[host.prosa_dict.a6(name)], 1 << 16))
        check("H %s is not in the dictionary" % name, r.console[2:] == [OPTIONS, "$ IPL THE TAPE"] and r.halt, (r.console, r.halt))
    r = restart(lost.state, ic=0o41 * 2)
    check("H the instruction counter at 41", r.console == ["$ TYPE 16 ERROR. IPL REQD."] and r.halt, (r.console, r.halt))
    print("%d FAILED" % len(FAILS) if FAILS else "ALL CHECKS PASSED")
    return 1 if FAILS else 0


if __name__ == "__main__":
    sys.exit(main())
