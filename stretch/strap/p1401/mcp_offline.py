"""mcp_offline.py -- IBM's MCP, on the 7030 emulator, in its OFF-LINE OVERLAPPED
mode (C22-6678-1 p.33): jobs come from a system input tape made on the 1401 and
their output goes to the system output tape for the 1401.

    ./mcp_offline.py SCAN.tap OUTPUT.tap      (tape.py's format)

THE OPERATOR IS OURS: it reads in one card, B COMD,OFFLINE (p.38, "the command
source must be the last card in the system card reader"), mounts the input tape
on the first unit MCP names for off-line mode, readies the output reels when MCP
waits for them, and stops when MCP asks for the next input reel.

THE EMULATOR.  emu/ and the Bluespec model read across a tape mark as data and
do not have SPACE BLOCK.  emu_tape_marks.patch adds both (Reference Manual
pp.132, 135).  emu/ belongs to another stream, so a copy of it is patched and
built under emu1401/target/, and emu/ is not touched.  Once emu/ has the rules
itself the copy is built without the patch.

ONE WORD OF MCP IS PUT IN BY HAND, 224727.40: decks/mcp_bootstrap_p228.strap
leaves out its line 56, "SIC,(V P)", printed 000000.00 81, because the branch
that follows is on p.229.  The tape switch at the end of an input tape runs it.
"""
import hashlib
import os
import re
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
STRETCH = os.path.dirname(os.path.dirname(HERE))
EMU = os.path.join(STRETCH, "emu")
KEEP = os.path.join(STRETCH, "emu1401", "target")
PATCH = os.path.join(HERE, "emu_tape_marks.patch")
sys.path[:0] = [os.path.dirname(HERE)]
from p1401 import tape                                                  # noqa: E402

MISSING = (0o224727, 0x4AB2870100000081)        # LVI,VU,VST (printed 225312.07 01); SIC,(VP)
IDLE = 4000             # arrivals at job control's poll with nothing to do, CHOSEN


class Offline(Exception):
    pass


def emulator():
    """The patched emulator, built once for each state of emu/src."""
    h = hashlib.sha256(open(PATCH, "rb").read())
    src = os.path.join(EMU, "src")
    for n in sorted(os.listdir(src)):
        h.update(n.encode() + open(os.path.join(src, n), "rb").read())
    base = os.path.join(KEEP, "emu7030-" + h.hexdigest()[:16])
    binary = os.path.join(base, "target", "release", "stretch-emu")
    if os.path.exists(binary):
        return binary
    print("building the 7030 emulator with the tape-mark rules (once)", file=sys.stderr, flush=True)
    os.makedirs(KEEP, exist_ok=True)
    for old in os.listdir(KEEP):
        if old.startswith("emu7030-"):
            shutil.rmtree(os.path.join(KEEP, old), ignore_errors=True)
    os.makedirs(base)
    shutil.copytree(src, os.path.join(base, "src"))
    for n in ("Cargo.toml", "Cargo.lock"):
        shutil.copy(os.path.join(EMU, n), base)
    with open(os.path.join(src, "io.rs")) as fh:
        has_it = "A tape mark ends a READ" in fh.read()
    if not has_it:
        r = subprocess.run(["patch", "-p1", "-i", PATCH], cwd=base, capture_output=True, text=True)
        if r.returncode:
            raise Offline("emu_tape_marks.patch does not apply to emu/src/io.rs:\n" + r.stdout)
    r = subprocess.run(["cargo", "build", "--release", "--quiet"], cwd=base, capture_output=True, text=True)
    if r.returncode:
        raise Offline(r.stderr)
    return binary


def job_module():
    """emu/run_job.py with the patched emulator behind it."""
    os.environ["STRETCH_EMU"] = emulator()
    sys.path[:0] = [EMU]
    import run_deck
    import run_job
    run_job.TIMER = run_deck.TIMER
    run_job.KEEP = os.path.join(KEEP, "mcp")
    run_job.setup()
    return run_job


def deck(path):
    """The cards of a job file as run_job.py reads them (a text file, a .strap
    program, "*FILE" lines), each 80 twelve-bit columns."""
    R = job_module()
    return [R.unpack(R.text_card(c) if isinstance(c, str) else c) for c in R.read_cards(path)]


def text_card(line):
    """A card in the 7030's punches; "B JOB,NAME" laid out as MCP takes it."""
    R = job_module()
    return R.unpack(R.text_card(line))


def run(scan, outputs, cap=100_000_000):
    """`scan`: the input tape's blocks; `outputs`: the blocks of labeled output
    reels, for units in the order MCP asks for them.  Returns (console lines,
    [output tapes as MCP left them], instructions)."""
    R = job_module()
    state, boot = R.boot(None)
    with tempfile.TemporaryDirectory() as tmp:
        t = lambda n: os.path.join(tmp, n)
        reel = lambda n, blocks, room=0: (tape.write_reel(t(n), blocks), open(t(n), "ab").write(bytes(room)))
        with open(t("hopper"), "w") as fh:
            fh.write("".join("%016x\n" % v for v in R.text_card("B COMD,OFFLINE")))
        head = ["tapeready 0", f"hopper {t('hopper')}", f"opsig {R.ZJOBC1} 32"]
        stops = [f"stopat {R.ZJOBC1} 40"]
        env, console, records, used, spent = {}, [], [], [], 0
        outputs, phase, scan_unit = list(outputs), 0, None
        reel("scan", scan)
        while True:
            lines = ["host", "log", "pctrail", "waitio", "rewindcs", f"timer {R.TIMER}", f"loadstate {state}",
                     "word %d %016x" % MISSING, f"cap {cap - spent}"] + head + stops
            lines += [f"savestate {t('state')}"] + [f"savereel {u} {t('left' + u)}" for u in used]
            code, log = R.emulate("\n".join(lines) + "\n", env)
            state, env, head = t("state"), {}, []
            boot += log
            console += R.console(log)
            records += re.findall(r"^TAPE_RECORD unit (\d) from (\d+) words (\d+)", log, re.M)
            spent += int(re.search(r"^PC TRAIL: .* after (\d+) steps", log, re.M)[1])
            m = re.search(r"^STOPPED DELIBERATELY at half-word (\d+)", log, re.M)
            if not m:
                raise Offline("MCP stopped: " + "; ".join(re.findall(r"^(?:FAIL.*|HALTED.*)", log, re.M) + console[-3:]))
            at = int(m[1])
            if phase == 0:
                units = re.findall(r"MOUNT OFFLINE MODE MCP TAPE ON CHANNEL 34, UNIT (\d)", " ".join(console))
                if len(units) != 2 or "OFFLINE COMMAND ACCEPTED." not in console:
                    raise Offline("COMD,OFFLINE was not taken: " + "; ".join(console))
                scan_unit, phase = units[0], 1
                env = {"STRETCH_TAPE_" + scan_unit: t("scan")}
                head = [f"opsig {at} 34 {scan_unit}"]
                stops = [f"stopat {R.KCHOPN} 40", f"stopat {R.ZJOBC1} {IDLE}"]
                continue
            if at == R.ZJOBC1:
                break
            asked = re.findall(r"MOUNT - REEL NUMBER OUTPT\s+ON CHANNEL\s+34\s+UNIT\s+(\d)", " ".join(R.console(boot)))
            todo = [u for u in dict.fromkeys(asked) if u not in used]
            if not todo or not outputs:
                raise Offline("MCP waits for a tape: " + "; ".join(console[-3:]))
            reel("out" + todo[0], outputs.pop(0), 8 << 18)
            env = {"STRETCH_TAPE_" + todo[0]: t("out" + todo[0])}
            head = [f"opsig {at} 34 {todo[0]}"]
            used.append(todo[0])
        left = [tape.from_reel(t("left" + u), [(int(f), int(n)) for v, f, n in records if v == u]) for u in used]
    return console, left, spent


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    from p1401 import bcd
    from p1401.tape import MARK, Block
    label = [Block(bcd.codes("OUTPTHO") + [16] * 4, even=True), MARK]
    console, left, n = run(tape.load(sys.argv[1]), [label, label])
    for line in console:
        print("CONSOLE  " + line)
    tape.save(sys.argv[2], left[0] if left else [])
    print(f"{n} instructions of the 7030; no time is modelled")


if __name__ == "__main__":
    main()
