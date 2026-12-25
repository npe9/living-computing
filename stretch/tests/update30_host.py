#!/usr/bin/env python3
"""update30_host.py -- run decks/update30.strap, the reconstructed UPDATE-30, as a
job under MCP on the emulator (emu/run_job.py), and boot the tape it writes.

    ./update30_host.py CHANGES --out NEW.tape     the change deck, a text file as
                                                  emu/run_job.py takes them
    ./update30_host.py --boot NEW.tape [--job CARDS]

HOST SCAFFOLDING, OURS: the job deck round the program (JOB, TYPE, LIM, IOD and
REEL cards, C22-6728-1 p.229), the old system tape, and readers of the new one.
docs/update30.md has the use.  tests/check_update30.py is the check.
"""
import argparse
import contextlib
import functools
import io
import json
import os
import re
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
STRETCH = os.path.dirname(HERE)
sys.path[:0] = [os.path.join(STRETCH, "emu"), HERE, os.path.join(STRETCH, "strap")]
import run_job                                              # noqa: E402
import run_deck                                             # noqa: E402
run_job.TIMER = run_deck.TIMER
run_job.setup()
import cards                                                # noqa: E402
import iocd                                                 # noqa: E402
import prosa_dict                                           # noqa: E402
import strap_asm                                            # noqa: E402
from strap2 import compile_cards                            # noqa: E402
from strap2.cards import deck_cards                         # noqa: E402
from strap2.a8 import A8                                    # noqa: E402

DECK = os.environ.get("UPDATE30_DECK") or os.path.join(STRETCH, "decks", "update30.strap")
MARK = 0x0F << 56
LIM = (0o41, 0o214400)
A6CH = {}
for _c, _v in prosa_dict.charsets.A.items():
    A6CH.setdefault(_v & 63, _c)
HEXD = "0123456789ABCDEF"


# ---- cards ------------------------------------------------------------------
def control(text):
    """A control card: B in column 1, the statement from column 10."""
    return list(cards.card_words(("B        " + text.replace(",", iocd.IOD_SUBFIELD_SEPARATOR)).ljust(80)))


def date(mmdd, comm=False):
    """The date card (p.229): xx/yy in columns 10-14, COMM in 2-5."""
    return list(cards.card_words(((" COMM" if comm else "").ljust(9) + mmdd).ljust(80)))


def lib_card(text):
    """A librarian's control card, punched from column 10."""
    return list(cards.card_words((" " * 9 + text.replace(",", iocd.IOD_SUBFIELD_SEPARATOR)).ljust(80)))


def octal_card(kind, origin, halves):
    """A C, P or D card (C28-6379 p.21); origin a half-word number or None, halves
    of 32 bits or None."""
    t = kind + ("%06o.%o" % (origin >> 1, 4 * (origin & 1)) if origin is not None else "").ljust(8) + "  "
    for h in halves:
        t += ("" if h is None else "%06o.%02o %02X" % (h >> 14, h >> 8 & 63, h & 255)).ljust(12) + "    "
    return list(cards.card_words(t[:80].ljust(80)))


def binary(words, origin):
    """`words` as an absolute deck from the word address `origin`: an origin card,
    flow cards, origin cards for the rest, a branch card (C28-6379 p.18).  For the
    tests: a deck STRAP II punches is as good."""
    from strap2.punch import checksum
    bits = "".join(format(w, "064b") for w in words)
    out, at, seq = [], 0, 1

    def punch(kind, fields):
        nonlocal seq
        col = [0] * 80
        col[0], col[2] = kind, seq & 0xFFF
        for start, b in fields:
            for k, ch in enumerate(b):
                if ch == "1":
                    col[(start + k) // 12] |= 1 << 11 - (start + k) % 12
        col[3] = checksum(col)
        seq += 1
        out.append(run_job.pack(col))
    first = True
    while at < len(bits):
        if first or len(bits) - at < 800:
            b = bits[at:at + 736]
            punch(0o0007, [(50, format(len(b), "010b")), (60, format(origin * 64 + at, "024b")), (116, b)])
            first = False
        else:
            b = bits[at:at + 800]
            punch(0o0005, [(52, b)])
        at += len(b)
    punch(0o0015, [])
    return out


def punched(source, origin=strap_asm.DEFAULT_ORIGIN_BITS):
    """A STRAP II source's binary deck, by the host STRAP II, 15 words a card."""
    p2 = compile_cards(deck_cards(source), origin)
    assert not p2.msg.items and not p2.punch.unwritten, (p2.msg.items[:5], p2.punch.unwritten)
    return p2, [run_job.pack(c) for c in p2.punch.images(clock=0)]


@functools.lru_cache(None)
def program(path=DECK):
    with open(path) as fh:
        return punched(fh.read())


def address(name):
    p2 = program()[0]
    return p2.val.symbol_value(p2.st.search(name))[0] // 64


def job(changes, change_tape=False):
    """UPDATE-30's job: its deck, then the change deck, on system input or not."""
    iods = [iocd.iod_card_text("DSK", "TRACK", "DSKEX", (), 1, address("DSKEX")),
            iocd.iod_card_text("NMT", "TAPE", "NMTEX", ("", "NEW", "ODD", "HD", "SAVE"), 2, address("NMTEX")),
            iocd.reel_card_text(["NULNWIPL"], 2)]
    if change_tape:
        iods += [iocd.iod_card_text("CHT", "TAPE", "CHTEX", ("", "CHG", "ODD", "HD"), 3, address("CHTEX")),
                 iocd.reel_card_text(["PULCHNGE"], 3)]
    head = [control("JOB,UPDATE"), control("TYPE,GO"), control("LIM,%06o,%06o" % LIM)]
    return (head + [list(cards.card_words(t)) for t in iods] + program()[1]
            + ([] if change_tape else list(changes)) + [control("JOB,LASTCARD")])


# ---- the old system -----------------------------------------------------------
@functools.lru_cache(None)
def bootstrap():
    """The 11E11BSP type area: the bootstrap record of the generated system tape, with
    the date listing p.2 l.27 prints, "(A*)DD(BU,32,8),0911"; the transcription, and so
    the generated tape's own first file, has zeros there."""
    ws = generated(None)[0][0]
    ws[3] |= sum(A8[c] << 56 - 8 * k for k, c in enumerate("0911"))
    return tuple(ws)


def areas(more=()):
    """The type areas p.231 has on PROSA that run_job's tape has not: the bootstrap
    ("included as a type area in PROSA") and the dummy last entry."""
    a = [("11E11BSP", bootstrap())] + list(more)
    return {"areas": [[n, ["%016x" % w for w in ws]] for n, ws in a], "beyond": [["))))))))", 0]]}


def generated(spec):
    """(the generated system tape's files, the emulator's input to boot it), as
    run_job.boot makes them."""
    with tempfile.TemporaryDirectory() as tmp:
        tape, old = os.path.join(tmp, "t"), dict(os.environ)
        os.environ.update(PROSA_IOD_DECK="P1", STRETCH_TAPE=tape)
        os.environ.pop("PROSA_EXTRA", None)
        if spec:
            os.environ["PROSA_EXTRA"] = os.path.join(tmp, "x")
            with open(os.environ["PROSA_EXTRA"], "w") as fh:
                json.dump(spec, fh)
        argv, sys.argv = sys.argv, ["gen_mcp_boot_tb.py", "StretchRunJobMcpStartTb"]
        out = io.StringIO()
        try:
            forget()
            import gen_mcp_boot_tb
            with contextlib.redirect_stdout(out):
                gen_mcp_boot_tb.main()
        finally:
            sys.argv = argv
            os.environ.clear()
            os.environ.update(old)
        with open(tape, "rb") as fh:
            f = files(fh.read())
    return f, out.getvalue()


def forget():
    """strap/prosa.py lays the tape out when it is imported."""
    for m in ("prosa", "gen_mcp_boot_tb"):
        sys.modules.pop(m, None)


def old_system(more=()):
    """(saved state, log) of MCP booted from the generated system tape."""
    spec = areas(more)
    forget()
    return run_job.boot(spec)


def words(b):
    return [int.from_bytes(b[i:i + 8], "big") for i in range(0, len(b) - 7, 8)]


def files(b):
    """A reel image's files, by its tape marks, to the first empty one."""
    out, now = [], []
    for w in words(b):
        if w == MARK:
            if not now:
                break
            out.append(now)
            now = []
        else:
            now.append(w)
    if now and any(now):
        out.append(now)
    return out


def tape(fs):
    return b"".join(w.to_bytes(8, "big") for f in fs for w in f + [MARK])


def arcs(file2):
    """The PROSA image in a master tape's second file: records of 513 words, the
    39th of each 39 and the last 512 (strap/prosa.py tape_words)."""
    out, at, n = [], 0, 0
    while at < len(file2):
        out += file2[at:at + 512]
        at += 512 if n % 39 == 38 else 513
        n += 1
    return out


def entries(prosa):
    """The dictionary (C22-6728 p.164): [(name, arc, word, size)], blanks out."""
    size = prosa[1] >> 18 & 0x3FFFF
    out = []
    for k in range(0, size, 2):
        a, b = prosa[k], prosa[k + 1]
        if a >> 16:
            out.append(("".join(A6CH[a >> 58 - 6 * i & 63] for i in range(8)), b >> 52, b >> 43 & 511, b >> 18 & 0x3FFFF))
    return out


def master(areas_, mmdd, old=None):
    """THE HOST'S OWN RECKONING of the tape UPDATE-30 should write, from the pages and
    not from the deck: areas_ is {name: words}; the first two are made here, and so is
    the last entry.  C22-6728 p.164 (the formats); C22-6728-1 p.235: a type's entries on
    one arc of the dictionary, whole arcs of it, the areas packed after it, the rest of
    the last arc clear, PROSA's arcs in the IPL area, the date in the bootstrap."""
    a6 = prosa_dict.a6
    d = "".join(mmdd.split("/"))
    boot_ = list(areas_["11E11BSP"])
    boot_[3] = boot_[3] & (1 << 32) - 1 | sum(A8[c] << 56 - 8 * k for k, c in enumerate(d))
    have = dict(areas_, **{"11E11BSP": boot_, "11A11DIC": [], "11B11IND": [0] * 40, "))))))))": []})
    names, slots, index = sorted(have, key=a6), [], []
    for t in dict.fromkeys(n[:2] for n in names):
        mine = [n for n in names if n[:2] == t]
        if len(slots) % 256 + len(mine) > 256:
            slots += [None] * (-len(slots) % 256)
        index.append((t, len(slots), len(mine)))
        slots += mine
    slots += [None] * (-len(slots) % 256)
    have["11A11DIC"] = [0] * (2 * len(slots))
    at, where = 0, {}
    for n in names:
        where[n] = at
        at += len(have[n])
    total = -(-at // 512)
    where["))))))))"] = -(-total // 8) * 4096
    dic = []
    for n in slots:
        dic += [0, 0] if n is None else [a6(n) << 16, where[n] << 43 | len(have[n]) << 18]
    ind = [(a6(t + "      ") >> 36) << 52 | (2 * k) << 11 | c & 255 for t, k, c in index]
    have["11A11DIC"], have["11B11IND"] = dic, ind + [0] * (40 - len(ind))
    ipl = have["11C11IPL"] = list(have["11C11IPL"])
    ipl[0] = ipl[0] & ~0xFFFFFF00 | total << 14
    prosa = [w for n in names for w in have[n]]
    prosa += [0] * (512 * total - len(prosa))
    if ")))))))." in have:
        c = where[")))))))."]
        prosa[c], prosa[c + 1] = 0, total << 46
        prosa[c] = sum(prosa) & (1 << 64) - 1
    f2 = []
    for k in range(total):
        f2 += prosa[512 * k:512 * k + (512 if k % 39 == 38 or k == total - 1 else 513)]
    return [boot_, f2]


def area_words(prosa, name):
    for n, a, w, s in entries(prosa):
        if n == name:
            return prosa[512 * a + w:512 * a + w + s]
    return None


# ---- the runs -------------------------------------------------------------------
class Result:
    pass


def update(state, log, changes, change_tape=None, blank=8 << 20, cap=100_000_000, echo=False, keep=None):
    """One UPDATE-30 job from the saved MCP `state`; keep: a file for the last state."""
    r = Result()
    with tempfile.TemporaryDirectory() as tmp:
        t = lambda n: os.path.join(tmp, n)
        with open(t("new"), "wb") as fh:
            fh.write(bytes(blank))
        tapes = {"NWIPL": t("new")}
        if change_tape is not None:
            with open(t("chg"), "wb") as fh:
                fh.write(b"".join(w.to_bytes(8, "big") for c in change_tape for w in c))    # cut, as in boot()
            tapes["CHNGE"] = t("chg")
        out = io.StringIO()
        with contextlib.redirect_stdout(sys.stdout if echo else out):
            r.why, r.log, d, r.mounts = run_job.run(state, log, job(changes, change_tape is not None), tapes, cap, False, False)
        r.log = r.log[len(log):]
        r.console, r.print, r.new = run_job.console(r.log), [], None
        for reel, unit in r.mounts:
            path = os.path.join(d.name, "reel" + unit)
            if not os.path.exists(path):
                continue
            if reel == "NWIPL":
                with open(path, "rb") as fh:
                    r.new = files(fh.read())
            elif reel == "OUTPT":
                recs = [(int(f), int(n)) for f, n in re.findall(rf"^TAPE_RECORD unit {unit} from (\d+) words (\d+)", r.log, re.M)]
                for kind, what in run_job.outpt(path, recs):
                    if kind == "print":
                        r.print += what
        r.steps = sum(int(x) for x in re.findall(r"^PC TRAIL: .* after (\d+) steps", r.log, re.M))
        if keep:
            os.replace(os.path.join(d.name, "state"), keep)
        d.cleanup()
    return r


def core(state, name, n):
    """n words of a kept state's storage from one of UPDATE-30's symbols."""
    at = address(name)
    _c, o = run_job.emulate("host\nloadstate %s\ncap 1\ndump %d %d\n" % (state, at, n))
    return [int(m, 16) for m in re.findall(r"^MEMDUMP \d+ ([0-9a-f]{16})$", o, re.M)]


def boot(image):
    """IPL from a master tape's bytes: (saved state, log), at MCP's wait for a job.
    THE REEL IS CUT AT THE MARK THAT ENDS ITS SECOND FILE: a READ on the model and the
    emulator passes over a tape mark as data (docs/tape_unit_contract.md, step 4 of its
    build list, is not built), and gives EE at the end of the reel instead."""
    fs = files(image)
    image = b"".join(w.to_bytes(8, "big") for w in fs[0] + [MARK] + fs[1])
    text = generated_text()
    os.makedirs(run_job.KEEP, exist_ok=True)
    fd, state = tempfile.mkstemp(prefix="update30.", suffix=".st", dir=run_job.KEEP)
    os.close(fd)
    with tempfile.TemporaryDirectory() as tmp:
        with open(os.path.join(tmp, "t"), "wb") as fh:
            fh.write(image)
        try:
            _code, log = run_job.emulate("host\n" + text + "savestate %s\n" % state, {"STRETCH_TAPE": os.path.join(tmp, "t")})
        except SystemExit:
            log = "the emulator stopped\n"
    if "STOPPED DELIBERATELY at half-word %d " % run_job.ZJOBC1 not in log:
        os.remove(state)
        return None, log
    return state, log


@functools.lru_cache(None)
def generated_text():
    """The emulator's input to boot, without the bench's checks of its own tape."""
    return "".join(l + "\n" for l in generated(areas())[1].split("\n") if not re.match(r"p?check ", l))


def read_changes(path):
    out = []
    for c in run_job.read_cards(path):
        if isinstance(c, str):
            c = run_job.text_card(c if c[:1] == "B" else c.replace(",", iocd.IOD_SUBFIELD_SEPARATOR))
        out.append(c)
    return out


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("changes", nargs="?")
    for a in ("--out", "--boot", "--job", "--old"):
        p.add_argument(a)
    a = p.parse_args()
    if a.boot or a.old:
        with open(a.boot or a.old, "rb") as fh:
            state, log = boot(fh.read())
        for line in run_job.console(log):
            print("CONSOLE  " + line)
        if state is None:
            raise SystemExit("the tape does not start MCP")
    else:
        state, log = old_system()
    if a.boot:
        if a.job:
            cs = [run_job.text_card(c) if isinstance(c, str) else c for c in run_job.read_cards(a.job)]
            if not any(run_job.punched(run_job.unpack(c) or "") for c in cs[:1]) or a.job.endswith(".strap"):
                cs.insert(0, control("JOB,TEST"))
            why, _log, _d, _m = run_job.run(state, log, cs, {}, 100_000_000, False, False)
            print(why or "MCP has taken the deck and waits for the next job")
        os.remove(state)
        return 0
    r = update(state, log, read_changes(a.changes), echo=True)
    for l in r.print:
        print("PRINTER  " + l)
    done = any("UPDATE COMPLETED" in l for l in r.console)
    if done and a.out:
        with open(a.out, "wb") as fh:
            fh.write(tape(r.new))
        print("the new master tape is", a.out)
    return 0 if done else 1


if __name__ == "__main__":
    sys.exit(main())
