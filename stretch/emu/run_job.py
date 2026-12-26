#!/usr/bin/env python3
"""run_job.py -- run a job deck under MCP on the emulator.

    ./run_job.py [--job NAME] CARDS ...          e.g. jobs/hello.strap
    ./run_job.py --boot                          boot MCP, show the console

A DEVELOPMENT AID, NOT A VERDICT: README.md.  MCP is IBM's code (the
March 1963 listing as transcribed in decks/); it is loaded from a system tape built by
tests/gen_mcp_boot_tb.py (the suite's own bench for the bypass-mode start) and
runs IPL here, and the machine is saved where MCP waits for a job card.  Later
runs start from that saved state, until the emulator, the assembler, a page or
the tape's extra type areas change.

CARDS is what goes into the reader, in order:
  *.strap   a STRAP II program: assembled by the host STRAP II (strap/strap2)
            and punched; its TYPE, LIM, IOD and binary cards go in as punched
  *.bin     binary cards, 15 big-endian words each (one bit a punch)
  others    text, one card a line, punched by strap/cards.py; a line
            that begins with B and a blank is a control card (C22-6678-1 p.7)
            and is laid out as MCP takes it, commas punched 0-3-8
--job NAME puts "B JOB,NAME" first.  A line of a text file "*FILE" reads the
cards of FILE there, "*FILE M-N" its cards M to N.

THE OPERATOR IS A SCRIPT, OURS: it mounts the reel a MOUNT message names on the
unit it names when MCP stops to wait for it (OUTPT: a blank reel; others:
--tape REEL=FILE), loads the deck and readies the reader when MCP first asks
for a job, and stops when MCP asks for a job or a card and the hopper is empty.

Other arguments:
  --tape REEL=FILE   the host file that is the data reel REEL (8-byte words)
  --areas FILE       extra type areas on the system tape (a PROSA_EXTRA file,
                     strap/prosa_dict.py: a compiler, a library)
  --bss              the RECONSTRUCTED BSS processor and its PC area on the
                     system tape (fortran_system.py), with the stub library of
                     C28-6379 p.17's Example 4, for B TYPE,GO,FORTRAN decks
  --fortran          the same with the real library (fortran_job.py), for a GO
                     deck that is already binary; a B TYPE,COMPILGO,FORTRAN deck
                     asks for it itself.  Such a deck is COMPILED ON THE HOST
                     and goes to MCP as TYPE,GO,FORTRAN; the output says so
  --chain            TYPE,COMPILE / COMPILGO,FORTRAN (or SMAC) jobs go in as they
                     are and the 7030's chain runs them: the reconstructed LPC
                     (docs/lpc.md), STUB processors that give the host's
                     translation (lpc_system.py), the reconstructed BSS
  --no-host          --chain with the 7030's own processors in place of the stubs:
                     the FORTRAN phases (tests/check_fortran4_7030_lib.py) and
                     STRAP II (strap_job.py), so that a FORTRAN source deck is
                     compiled, assembled, loaded and run on the emulated machine
                     alone (the system tape itself is assembled on the host)
  --tape-text REEL=FILE   a text file as that reel, a line an 80-character record
  --reel OLD=NEW     a FORTRAN deck's REEL card OLD read as NEW (a REEL,PUL with
                     no container number: MCP takes it for a scratch tape)
  --outpt FILE       keep the output reel;  --punch FILE  the punched cards, as
                     *.bin;  --save FILE  the last state
  --cap N            instructions, all told (default 200,000,000)
  --trace            every instruction of the job, on stderr;  --raw  the
                     emulator's own output too
Exit: 0 MCP took the whole deck and asks for the next job, 1 it did not get
there, 2 bad input, 3 UNSUPPORTED.
"""
import argparse
import contextlib
import hashlib
import io
import json
import os
import re
import subprocess
import sys
import tempfile
import time
import types

HERE = os.path.dirname(os.path.abspath(__file__))
STRETCH = os.path.dirname(HERE)
TESTS, STRAP = os.path.join(STRETCH, "tests"), os.path.join(STRETCH, "strap")
BINARY = os.environ.get("STRETCH_EMU") or os.path.join(HERE, "target", "release", "stretch-emu")
KEEP = os.path.join(HERE, "target", "mcp")
BLANK = 8 << 18             # bytes of a blank output reel, CHOSEN
# Half-words where MCP waits, each a label of the listing.
ZJOBC1 = 0o020416 * 2 + 1   # p.391 l.37: job control polls for a job card
KCHOPN = 0o221041 * 2       # p.180 l.2: K NO GO waits for a unit
VWAIT = 0o224526 * 2 + 1    # the input program waits for the card reader


def bad(why):
    print("run_job.py: " + why, file=sys.stderr)
    raise SystemExit(2)


def setup():
    """tests/ and strap/ importable, with the emulator's gen_tb and the
    assembler's results remembered."""
    if "gen_tb" in sys.modules:
        return
    sys.path[:0] = [STRAP, TESTS]
    import asm_cache
    asm_cache.install("strap_asm", STRAP)
    asm_cache.install("mcp_image", STRAP)
    shim = types.ModuleType("gen_tb")
    shim.__dict__["__file__"] = os.path.join(TESTS, "gen_tb.py")
    sys.modules["gen_tb"] = shim
    path = os.path.join(HERE, "bench_tb.py")
    with open(path) as fh:
        exec(compile(fh.read(), path, "exec"),
             {"__name__": "bench_tb", "__file__": path, "NS": shim.__dict__})


def emulate(text, env=(), trace=False):
    """Run the emulator; (exit status, its output).  The tape and disk
    variables of the caller's environment are not passed on."""
    e = {k: v for k, v in os.environ.items() if not k.startswith(("STRETCH_TAPE", "STRETCH_DISK"))}
    e.update(env)
    text = "tapemarks\narcused\n" + text         # what MCP needs and the model has not (README)
    if trace:
        text = "trace\n" + text
    r = subprocess.run([BINARY], input=text, env=e, stdout=subprocess.PIPE,
                       stderr=None if trace else subprocess.STDOUT, text=True, errors="replace")
    if r.returncode in (2, 3) or r.returncode < 0:
        sys.stdout.write(r.stdout[-3000:])
        raise SystemExit(r.returncode if r.returncode > 0 else 1)
    return r.returncode, r.stdout


def boot(areas):
    """The saved state of an MCP that waits for a job card, and what it had
    typed.  `areas`: a PROSA_EXTRA dictionary, or None."""
    h = hashlib.sha256(json.dumps(areas, sort_keys=True).encode())
    decks = os.path.join(STRETCH, "decks")
    names = [BINARY, os.path.abspath(__file__), os.path.join(TESTS, "gen_mcp_boot_tb.py"), os.path.join(HERE, "run_deck.py")]
    names += [os.path.join(STRAP, n) for n in sorted(os.listdir(STRAP)) if n.endswith(".py")]
    names += [os.path.join(decks, n) for n in sorted(os.listdir(decks)) if n.startswith("mcp_")]
    for n in names:
        with open(n, "rb") as fh:
            h.update(os.path.basename(n).encode() + b"\0" + fh.read())
    base = os.path.join(KEEP, h.hexdigest()[:24])
    if os.path.exists(base + ".state"):
        with open(base + ".log") as fh:
            return base + ".state", fh.read()
    print("booting MCP (once; the state is kept)", file=sys.stderr, flush=True)
    os.makedirs(KEEP, exist_ok=True)
    with tempfile.TemporaryDirectory() as tmp:
        tape = os.path.join(tmp, "system.tape")
        old = dict(os.environ)
        os.environ.update(PROSA_IOD_DECK="P1", STRETCH_TAPE=tape)
        os.environ.pop("PROSA_EXTRA", None)
        if areas:
            os.environ["PROSA_EXTRA"] = os.path.join(tmp, "areas.json")
            with open(os.environ["PROSA_EXTRA"], "w") as fh:
                json.dump(areas, fh)
        argv, sys.argv = sys.argv, ["gen_mcp_boot_tb.py", "StretchRunJobMcpStartTb"]
        out = io.StringIO()
        try:
            setup()
            import gen_mcp_boot_tb
            with contextlib.redirect_stdout(out):
                gen_mcp_boot_tb.main()
        finally:
            sys.argv = argv
            os.environ.clear()
            os.environ.update(old)
        part = "%s.%d" % (base, os.getpid())
        code, log = emulate("host\n" + out.getvalue() + f"savestate {part}\n", {"STRETCH_TAPE": tape})
    if code or f"STOPPED DELIBERATELY at half-word {ZJOBC1} " not in log:
        sys.stdout.write(log[-3000:])
        raise SystemExit("run_job.py: MCP did not reach its wait for a job card")
    with open(base + ".log", "w") as fh:
        fh.write(log)
    os.replace(part, base + ".state")
    old = sorted((n for n in os.listdir(KEEP) if n.endswith(".state")),
                 key=lambda n: -os.path.getmtime(os.path.join(KEEP, n)))
    for n in old[8:]:           # states of older builds
        for x in (n, n[:-5] + "log"):
            os.remove(os.path.join(KEEP, x))
    return base + ".state", log


# ---- the deck ---------------------------------------------------------------
def control_card(line):
    """B in column 1, the statement from column 10, its subfields separated
    by 0-3-8 (iocd.IOD_SUBFIELD_SEPARATOR; tests/check_bss_mcp_go.py
    type_card, where the punch was measured)."""
    import iocd
    return "B        " + line[1:].strip().replace(",", iocd.IOD_SUBFIELD_SEPARATOR)


def text_card(line):
    import cards
    if len(line) > 80:
        bad(f"a card of {len(line)} columns: {line!r}")
    if re.match(r"B\s+\S", line):
        line = control_card(line)
    return list(cards.card_words(line))


def pack(cols):
    bits = 0
    for c in cols:
        bits = bits << 12 | c & 0o7777
    return [bits >> 64 * (14 - i) & (1 << 64) - 1 for i in range(15)]


def unpack(words):
    bits = 0
    for w in words:
        bits = bits << 64 | w
    return [bits >> 12 * (79 - i) & 0o7777 for i in range(80)]


def strap_cards(path):
    with open(path) as fh:
        return strap_text(fh.read(), path)


def strap_text(src, path="a STRAP deck"):
    """The cards the host STRAP II punches for a program, 15 words each."""
    setup()
    from strap2 import compile_cards, StrapError
    from strap2.cards import deck_cards
    from strap_asm import AssemblerError
    try:
        p2 = compile_cards(deck_cards(src))
    except (StrapError, AssemblerError) as e:
        bad(f"{path}: {e}")
    if p2.punch.unwritten:
        bad(f"{path}: {p2.punch.unwritten}")
    # N28-1081 page 7: with undefined or multiply defined symbols or contagious
    # errors (COMREC 7.41), or serious messages (7.42), STRAP sets the reject
    # bit of a COMPILGO, and "MCP will reject the GO portion of the job".  STRAP
    # runs on the host here, so the host does; the words are ours, no page
    # prints IBM's.  Any other message is printed and the job runs, unless the
    # host could not assemble the statement (its `fatal`).
    text = [f"message {n}: {t}" for n, t, _unit, _fatal in p2.msg.items]
    bits = p2.comrec_errors()
    if 41 in bits:
        text.append("symbols in error: " + ", ".join(
            f"{n} ({k})" for k, v in p2.lists.items() if k != "unused" for n, _ in v))
    if bits & {41, 42} or any(m[3] for m in p2.msg.items):
        bad(f"{path}: GO rejected, " + "; ".join(text))
    for t in text:
        print(f"HOST     STRAP II {t}")
    out = []
    for (how, c), cols in zip(p2.punch.deck(), p2.punch.deck_images()):
        out.append(text_card(c.rstrip()) if how == "text" else pack(cols))
    return out


def read_cards(path):
    """The cards of a file: text cards as strings, the others as 15 words."""
    if not os.path.exists(path):
        bad(f"no file {path}")
    if path.endswith(".strap"):
        return strap_cards(path)
    if path.endswith(".bin"):
        with open(path, "rb") as fh:
            b = fh.read()
        if len(b) % 120:
            bad(f"{path} is not a whole number of 15-word cards")
        w = [int.from_bytes(b[i:i + 8], "big") for i in range(0, len(b), 8)]
        return [w[i:i + 15] for i in range(0, len(w), 15)]
    setup()
    out = []
    with open(path) as fh:
        for line in fh.read().split("\n")[:-1]:
            m = re.fullmatch(r"\*(\S+)(?: (\d+)-(\d+))?\s*", line)
            name = m and os.path.join(os.path.dirname(path), m[1])
            if m and os.path.exists(name):
                more = read_cards(name)
                out += more[int(m[2]) - 1:int(m[3])] if m[2] else more
            else:
                if len(line.rstrip()) > 80:
                    bad(f"a card of {len(line.rstrip())} columns: {line!r}")
                out.append(line.rstrip())
    return out


def record_reel(path):
    """A text file as a decimal reel, a line a record: 80 frames of six bits,
    packed from bit 0 (Reference Manual p.130), in eight words, which is what
    the library reads (iocs_tape.strap: its count is SCAFFOLD)."""
    from strap2.a8 import A8
    out = []
    with open(path) as fh:
        for line in fh.read().split("\n")[:-1]:
            if len(line) > 80 or any(A8.get(c, 64) > 63 for c in line):
                bad(f"{path}: not a record of 80 BCD characters: {line!r}")
            bits = 0
            for c in line.ljust(80):
                bits = bits << 6 | A8[c]
            out.append((bits << 32).to_bytes(64, "big"))
    return b"".join(out)


# ---- what came out ----------------------------------------------------------
def console(log):
    """The typewriter's paper as lines."""
    setup()
    import charsets
    chars = {code: ch for ch, code in charsets.IQS.items()}
    out = []
    for h in re.findall(r"^CONSOLE_TYPED ([0-9a-f]{16})$", log, re.M):
        for b in bytes.fromhex(h):
            out.append("\n" if b in (0xFD, 0xFE) else chars.get(b, ""))
    return [l.strip() for l in "".join(out).split("\n") if l.strip()]


def outpt(path, records):
    """What MCP's output program wrote on a reel: ("print", lines) and
    ("punch", cards of 80 twelve-bit columns), in order.  `records` are the
    (first word, words) of each WRITE, since a reel image has no gaps.
    Printed p.210: a print record is the six-bit character P (l.2) and lines
    of 133 six-bit characters (l.3), the first of each its carriage control;
    a punch record is C (ll.11-13) and cards of 80 columns of 12 bits (l.14)."""
    setup()
    from strap2.a8 import A6
    inv = {}
    for c, v in A6.items():
        inv.setdefault(v, c)
    with open(path, "rb") as fh:
        b = fh.read()
    out = []
    for first, n in records:
        rec = b[8 * first:8 * (first + n)]
        bits = "".join(format(x, "08b") for x in rec)
        six = lambda a, k: "".join(inv.get(int(bits[a + 6 * i:a + 6 * i + 6], 2), "~") for i in range(k))
        kind = six(0, 1)
        if kind == "P" and n > 1:
            out.append(("print", [six(6 + 798 * k, 133).rstrip() for k in range((len(bits) - 6) // 798)]))
        elif kind == "C" and n > 1:
            cards = [[int(bits[a + 12 * i:a + 12 * i + 12], 2) for i in range(80)]
                     for a in range(6, len(bits) - 959, 960)]
            while cards and not any(cards[-1]):
                cards.pop()             # the unused end of the buffer
            out.append(("punch", cards))
        else:
            out.append((f"a record of {n} words", ["%016x" % int.from_bytes(rec[i:i + 8], "big") for i in range(0, min(len(rec), 32), 8)]))
    return out


def punched(cols):
    """A card as text, or None when some column is not a character's punches."""
    import cards
    import iocd
    inv = {cards.column_bits(iocd.IOD_SUBFIELD_SEPARATOR): ","}
    for o in range(32, 127):
        try:
            inv.setdefault(cards.column_bits(chr(o)), chr(o))
        except (KeyError, ValueError):
            pass
    t = [inv.get(c) for c in cols]
    return None if None in t else "".join(t).rstrip()


# ---- the run ----------------------------------------------------------------
def run(state, log, cards, tapes, cap, trace, raw):
    """Feed `cards` to the MCP of `state`.  Returns (how it ended, log)."""
    tmp = tempfile.TemporaryDirectory()
    t = lambda n: os.path.join(tmp.name, n)
    with open(t("hopper"), "w") as fh:
        fh.write("".join("%016x\n" % v for c in cards for v in c))
    with open(t("blank"), "wb") as fh:
        fh.write(bytes(BLANK))
    mounts, spent, at, fed, start = [], 0, ZJOBC1, False, len(log)
    head, env = ["tapeready 0"], {}
    while True:
        # What the operator does now, at the place where MCP waits.
        if at == ZJOBC1 and not fed:
            head += [f"hopper {t('hopper')}", f"opsig {at} 32"]
            print(f"OPERATOR (ours): {len(cards)} cards in the reader, START", flush=True)
            fed = True
        elif at == KCHOPN:
            asked = re.findall(r"MOUNT - REEL NUMBER (\S+)\s+ON CHANNEL\s+34\s+UNIT\s+(\d)", " ".join(console(log)))
            todo = [m for m in dict.fromkeys(asked) if m not in mounts]
            if not todo:
                return "MCP waits for a tape unit it has not named", log, tmp, mounts
            reel, unit = todo[0]
            path = t("blank") if reel == "OUTPT" else tapes.get(reel)
            if path is None:
                return f"MCP asks for reel {reel} (no --tape {reel}=FILE)", log, tmp, mounts
            env[f"STRETCH_TAPE_{unit}"] = path
            head.append(f"opsig {at} 34 {unit}")
            mounts.append((reel, unit))
            print(f"OPERATOR (ours): reel {reel} mounted on channel 34 unit {unit}, ready", flush=True)
        else:
            why = {ZJOBC1: "", VWAIT: "MCP waits for more cards"}[at]
            typed = console(log[start:])
            told = sum(bool(re.search(r"\d\d:\d\d:\d\d$", l)) for l in typed)
            jobs = sum(bool(re.match(r"B +JOB,", punched(unpack(c)) or "")) for c in cards)
            if any("REJECTED" in l for l in typed):
                why = "MCP rejected a job (see the console)"
            elif told != jobs or not jobs:
                why = why or f"MCP announced {told} jobs for the {jobs} JOB cards in the deck"
            return why, log, tmp, mounts
        here = lambda hw: 40 if hw != VWAIT else 1
        text = ["host", "log", "pctrail", "waitio", "rewindcs", f"timer {TIMER}", f"loadstate {state}", f"cap {cap - spent}"] + head
        text += [f"stopat {hw} {here(hw)}" for hw in (ZJOBC1, KCHOPN, VWAIT)]
        text += [f"savestate {t('state')}"] + [f"savereel {u} {t('reel' + u)}" for _r, u in mounts]
        code, out = emulate("\n".join(text) + "\n", env, trace)
        if raw:
            sys.stdout.write(out)
        log += out
        for line in console(out):
            print("CONSOLE  " + line, flush=True)
        m = re.search(r"^PC TRAIL: .* after (\d+) steps", out, re.M)
        spent += int(m[1])
        state, head, env = t("state"), [], {}
        m = re.search(r"^STOPPED DELIBERATELY at half-word (\d+)", out, re.M)
        if not m:
            m = re.search(r"^FAIL: (.*)|^(HALTED at .*)", out, re.M)
            return ("the machine " + m[2] if m[2] else m[1].split(" -- ")[0]), log, tmp, mounts
        at = int(m[1])


def chain_jobs(cards, areas, reels):
    """--chain: the deck punched for the 7030's own compiling chain, and the
    type areas it needs (lpc_system.py)."""
    import fortran_job
    import lpc_system
    laid, progs, job, text = [], [], [], False
    have = {n for n, _w in (areas or {}).get("areas", [])}
    stubs = [n for n in lpc_system.PHASES + ("STRAP",) if n.ljust(8) not in have]
    for c in cards + [None]:
        new = c is None or isinstance(c, str) and re.match(r"B\s+JOB\b", c)
        if new and "STRAP" in stubs:        # the stub's directory
            try:
                progs += lpc_system.programs(job, reels)
            except (fortran_job.Refused, AssertionError) as e:
                bad(f"the host's side of the FORTRAN deck: {e}")
        if new:
            job = []
        if c is None:
            break
        if isinstance(c, str) and re.match(r"B\s+(JOB|TYPE)\b", c):
            text = bool(re.search(r"TYPE,COMPIL\w+,(FORTRAN|SMAC)", c))
            laid.append(text_card(c))
            continue
        if isinstance(c, str) and text:
            f = c[9:].split(",")
            if c[:1] == "B" and f[0] == "REEL":
                c = c[:9] + ",".join(reels.get(r.strip(), r) for r in f)
            job.append(c)
            import cards as cards_py
            c = list(cards_py.card_words(lpc_system.chain_card(c)))
        laid.append(c)
    laid.append(text_card("B JOB,LASTCARD"))
    more = [x for x in lpc_system.areas(progs) if x[0] not in have]
    print("CHAIN    the 7030's own chain, LPC to BSS; STUBS for " + (", ".join(stubs) or "nothing"))
    if "STRAP" in stubs:
        print(f"CHAIN    the stub STRAP gives cards COMPILED ON THE HOST, not on the 7030: {len(progs)} programs")
    elif not set(stubs) - {"SMAC"}:
        print("CHAIN    no part of the job's translation is done on the host")
    return laid, {**(areas or {}), "areas": (areas or {}).get("areas", []) + more}


def joined(areas, library):
    """The type areas asked for, and BSS's with this library."""
    import fortran_system
    more = fortran_system.areas(library)
    return {k: (areas or {}).get(k, []) + more[k] for k in more}


def main():
    global TIMER
    p = argparse.ArgumentParser(add_help=False)
    p.add_argument("cards", nargs="*")
    for a in ("--job", "--areas", "--outpt", "--punch", "--save"):
        p.add_argument(a)
    for a in ("--tape", "--tape-text", "--reel"):
        p.add_argument(a, action="append", default=[])
    p.add_argument("--cap", type=lambda s: int(s, 0), default=200_000_000)
    for a in ("--boot", "--bss", "--fortran", "--chain", "--no-host", "--trace", "--raw", "--help", "-h"):
        p.add_argument(a, action="store_true")
    a = p.parse_args()
    if a.help or a.h or not (a.cards or a.boot):
        raise SystemExit(__doc__)
    if not os.path.exists(BINARY):
        raise SystemExit("build it first: cd stretch/emu && cargo build --release")
    import run_deck
    TIMER = run_deck.TIMER
    t0 = time.time()
    areas = None
    if a.areas:
        with open(a.areas) as fh:
            areas = json.load(fh)
    if a.bss:
        setup()
        import fortran_system
        areas = joined(areas, fortran_system.example4()[0])
    cards = []
    if a.job:
        setup()
        cards.append("B JOB," + a.job)
    for path in a.cards:
        cards += read_cards(path)
    setup()
    import fortran_job
    if a.no_host:
        import lpc_system
        a.chain = True
        try:
            areas = {"beyond": [], **(areas or {}), "areas": (areas or {}).get("areas", []) + lpc_system.real_areas()}
        except ImportError as e:
            bad(f"--no-host: a 7030 processor is not in this tree: {e}")
    if a.chain:
        cards, areas = chain_jobs(cards, areas, dict(x.split("=", 1) for x in a.reel))
    try:
        cards, compiled = fortran_job.jobs(cards, dict(x.split("=", 1) for x in a.reel))
    except (fortran_job.Refused, AssertionError) as e:
        bad(f"UNSUPPORTED or wrong in the FORTRAN deck: {e}")
    cards = [text_card(c) if isinstance(c, str) else c for c in cards]
    if a.fortran or a.chain or compiled:
        if a.bss:
            bad("--bss's stub library and the real one cannot both be on the system tape")
        areas = joined(areas, fortran_job.library())
    state, log = boot(areas)
    for line in console(log):
        print("CONSOLE  " + line)
    print(f"MCP waits for a job card ({time.time() - t0:.1f} s)", flush=True)
    if a.boot and not a.cards:
        return 0
    t0 = time.time()
    tapes, made = dict(x.split("=", 1) for x in a.tape), tempfile.TemporaryDirectory()
    for k, x in enumerate(a.tape_text):
        reel, path = x.split("=", 1)
        tapes[reel] = os.path.join(made.name, str(k))
        with open(tapes[reel], "wb") as fh:
            fh.write(record_reel(path))
    why, log, tmp, mounts = run(state, log, cards, tapes, a.cap, a.trace, a.raw)
    deck = []
    for reel, unit in mounts:
        path = os.path.join(tmp.name, "reel" + unit)
        if reel != "OUTPT" or not os.path.exists(path):
            continue
        recs = [(int(f), int(n)) for f, n in re.findall(rf"^TAPE_RECORD unit {unit} from (\d+) words (\d+)", log, re.M)]
        for kind, what in outpt(path, recs):
            for x in what:
                if kind == "print":
                    print("PRINTER  " + x)
                elif kind == "punch":
                    deck.append(x)
                    t = punched(x)
                    print("PUNCH    " + (t if t is not None else "binary card, columns 1-4 %04o %04o %04o %04o" % tuple(x[:4])))
                else:
                    print(f"OUTPT    {kind}: {x}")
        if a.outpt:
            os.replace(path, a.outpt)
    if a.punch:
        with open(a.punch, "wb") as fh:
            fh.write(b"".join(v.to_bytes(8, "big") for c in deck for v in pack(c)))
    if a.save:
        os.replace(os.path.join(tmp.name, "state"), a.save)
    n = sum(int(x) for x in re.findall(r"^PC TRAIL: .* after (\d+) steps", log, re.M)[1:])
    print(f"{why or 'MCP has taken the deck and waits for the next job'} "
          f"({n} instructions, {time.time() - t0:.1f} s; no time is modelled)")
    return 1 if why else 0


if __name__ == "__main__":
    sys.exit(main())
