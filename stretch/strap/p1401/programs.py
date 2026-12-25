"""programs.py -- executable specifications of the five IBM 1401 support
programs of the 7030 system.

A RECONSTRUCTION, 2026-12, from C22-6728-1 pp.224-228 (Symbolic Update) and
pp.250-259 (Tape Labeling, System Peripheral Input I and II, System Peripheral
Output), and C22-6678-1 pp.11, 39-40 (the tape formats).  Not IBM's code; none
is known to survive.

The messages in capitals are the pages' own.  "CHOSEN" marks what the pages do
not say or say in two ways; docs/p1401.md lists these with their reasons.  The
names of the halts are the pages' (STOP1, ESTOP3, ...).
"""
from . import bcd, tape
from .bcd import CODE, hashed, image, punches
from .machine import Machine, Stop

CARDS = 17                      # p.251: "blocked into 17 card records"
SEMI = CODE[";"]                # p.224, p.254: 11-6-8 in column 1


class Restart(Exception):
    """Back to START after a halt."""


def txt(image_, first, last):
    """Columns first to last of a card's BCD image, as text."""
    return bcd.text(image_[first - 1:last])


def forever(body):
    def run(m):
        try:
            while True:
                try:
                    body(m)
                except Restart:
                    pass
        except Stop:
            pass
        return m.record()
    return run


# ---- Tape Labeling, p.250 and Figure 141 -----------------------------------
LABEL_STEPS = ("WRITE THE ABOVE INFORMATION ONTO OUTER LABEL OF TAPE ON UNIT 1.",
               "READY NEW TAPE ON UNIT 1 - HIGH DENSITY.", "PUSH START TO CONTINUE.")
LABEL_END = "END OF TAPE LABELING."                                     # CHOSEN
LABEL_ERROR = "CARD READER ERROR. CORRECT LAST CARD IN N/R STACKER, RELOAD, PUSH START."     # CHOSEN


@forever
def tape_labeling(m):
    if m.last_card():
        m.say(LABEL_END)
        m.halt("STOP2")
        return
    while True:
        cols, c, err = m.read_card()
        if not err:
            break
        m.say(LABEL_ERROR)
        m.halt("ESTOP")
    if c[0] != CODE["L"]:
        return              # CHOSEN: to START, not STRD, which would hang on a last card that is no L card
    if c[14] != CODE["L"]:
        c[14] = CODE["H"]
    if c[15] not in (CODE["E"], CODE["C"]):
        c[15] = CODE["O"]
    m.print_line(c)
    while True:
        m.rewind(1)
        if not m.write(1, c[9:20], even=True)[0]:
            break
    m.mark(1)
    m.rewind(1, unload=True)
    for s in LABEL_STEPS:
        m.say(s)
    m.halt("STOP1")


# ---- System Peripheral Input I, pp.251, 254 and Figure 142 -----------------
SPI1_READER = "CARD READER ERROR RESTART WITH CD IN NORM STACKR."
SPI1_FIRST = ("THE FIRST CARD IS NOT A B-COMD OR B-JOB CARD, REJECT THIS JOB AND RESTART "
              "WITH THE NEXT JOB.")
SPI1_TAPE = "TAPE TROUBLES, RELOAD - RESTART ON NEW TAPE DRIVE."
SPI1_REEL = "END OF REEL, LOAD NEW LABELED TAPE ON UNIT 2. RELOAD PROGRAM AND JOBS STARTING WITH JOB "


def job_or_comd(c):
    return c[0] == CODE["B"] and (txt(c, 10, 12) == "JOB" or txt(c, 10, 13) == "COMD")


@forever
def spi1(m):
    while True:                                 # START: the first B card
        cols, c, err = m.read_card()
        if err:
            m.say(SPI1_READER)
            m.halt("ESTOP2")
        elif not job_or_comd(c):
            m.say(SPI1_FIRST)
            m.halt("ESTOP3")
        else:
            break
    while m.read_tape(2, even=True)[0] is not None:     # bypass the label
        pass
    buf, blocks, job = [], 0, None

    def write():
        nonlocal blocks
        errors = erased = 0
        while True:
            bad, end = m.write(2, [x for k in buf for x in image(k)])
            if not bad:
                break
            m.backspace(2)
            errors += 1
            if errors == 5:
                m.erase(2)
                errors, erased = 0, erased + 1
                if erased == 3:                 # Figure 142; p.251 says "more than three"
                    m.say(SPI1_TAPE)
                    m.halt("ESTOP5")
                    raise Restart
        blocks += 1
        if end:
            m.say(SPI1_REEL + txt(job, 14, 21) + ".")
            for _ in range(blocks):             # CHOSEN: the tape is left ending with
                m.backspace(2)                  # the last whole job and a double mark
            m.mark(2)
            m.rewind(2, unload=True)
            m.halt("ESTOP6")
            raise Restart
        buf.clear()

    job = c
    while True:
        buf.append(cols)                        # R3
        if m.last_card():                       # QUIT
            write()
            m.mark(2)
            m.mark(2)
            m.rewind(2, unload=True)
            m.halt("STOP1")
            raise Restart
        if len(buf) == CARDS:
            write()
        while True:                             # R1
            cols, c, err = m.read_card()
            if not err:
                break
            m.say(SPI1_READER)
            m.halt("ESTOP4")
        if job_or_comd(c):                      # WRT
            if buf:
                write()
            m.mark(2)
            blocks, job = 0, c


# ---- System Peripheral Input II, pp.254-256 and Figure 143 -----------------
SPI2_LABEL = "NO LABEL CARD"
SPI2_CONTROL = "CNTRL CD ERR - CORRECT AND RESTART."
SPI2_MASTER = "STOP - BAD MASTER TAPE - STOP."
SPI2_READER = "READER ERR - START WITH CD IN NR"
SPI2_REEL = "END OF REEL"


@forever
def spi2(m):
    buf = []

    def read(name):
        """A card, or None after a reader check and its halt."""
        cols, c, err = m.read_card()
        if not err:
            return cols, c
        m.say(SPI2_READER)
        m.halt(name)

    def put(chars, even=False):
        """Written again until it is right: no page limits it (CHOSEN)."""
        errors = 0
        while True:
            bad, end = m.write(3, chars, even)
            if not bad:
                break
            m.backspace(3)
            errors += 1
            if errors == 5:
                m.erase(3)
                errors = 0
        if end:
            m.say(SPI2_REEL)
            while True:                         # "the entire tape must be rewritten"
                m.halt("ESTOP6")

    def record():
        if buf:
            put([x for k in buf for x in k])
            buf.clear()

    def master():
        errors = 0
        while True:
            chars, bad = m.read_tape(2)
            if not bad:
                return chars
            errors += 1
            if errors == 5:
                m.say(SPI2_MASTER)
                while True:                     # "no recovery via the program"
                    m.halt("ESTOP3")
            m.backspace(2)

    first, card = True, None
    while True:
        if card is None:                        # START
            if m.last_card():
                break
            card = read("ESTOP4")
            if card is None:
                continue
        cols, c = card                          # CNTL
        card = None
        m.print_line(c)
        if first:
            if c[0] != SEMI or c[1] != CODE["L"]:       # the text's; the figure tests the ";" alone
                m.say(SPI2_LABEL)
                m.halt("ESTOP1")
                continue
            first = False
            if txt(c, 10, 14) != "NOLAB":
                put(c[9:14] + [CODE["H"], CODE["O"]] + c[16:20], even=True)
                m.mark(3)
            continue
        if c[0] == SEMI and c[1] == CODE["R"]:
            while not m.last_card():            # READ
                card = read("ESTOP5")
                if card is None:
                    continue
                if card[1][0] == SEMI:
                    break
                buf.append(image(card[0]))
                card = None
                if len(buf) == CARDS:
                    record()
            record()
            m.mark(3)
            continue
        if c[0] != SEMI or c[1] != CODE["T"]:
            m.say(SPI2_CONTROL)
            m.halt("ESTOP2")
            continue
        one, two = image(cols[9:11]), image(cols[13:15] if any(c[13:15]) else cols[9:11])
        marks, within, now = 0, False, None     # TAPE
        while True:
            r = master()
            if r is None:
                marks += 1
                if marks == 2:
                    m.rewind(2, unload=True)
                    break
                if within and now == two:
                    break
                continue
            here = r[144:148]
            marks = 0
            if not within and here != one:
                while master() is not None:     # the rest of this file
                    pass
                marks = 1
                continue
            within, now = True, here
            buf.append(r)
            if len(buf) == CARDS:
                record()
        record()
        m.mark(3)
    m.mark(3)                                   # END
    m.rewind(3, unload=True)
    while True:                                 # "no recovery other than reloading"
        m.halt("STOP1")


# ---- System Peripheral Output, pp.256-257 and Figure 144 -------------------
SPO_CONT = "TAPE END - JOB CONT ON NEXT PAGE"
SPO_END = "TAPE END"
SPO_TAPE = "BAD TAPE RECORD, IF START IS PUSHED, NEXT TAPE RECORD WILL BE READ."
SPO_PRINT = "PREVIOUS LINE HAD A PRINT CHECK - PUSH START TO PROCESS NEXT LINE."
SPO_PUNCH = "PUNCH GOOFED 5 TIMES ON THE SAME CARD - IF START IS PUSHED, NEXT CARD WILL BE PUNCHED."


@forever
def spo(m):
    say = lambda s: m.say(s, right=True)        # C22-6678-1 p.40: "on the right side of the page"
    while m.read_tape(2, even=True)[0] is not None:     # the label file
        pass
    errors, after = 0, False                    # after: a tape mark was the last block
    while True:                                 # NEXT
        r, bad = m.read_tape(2)
        if r is None:
            if after:
                break
            after = True
            m.carriage("1")
            m.punch([0] * 80)                   # "an extra card is punched"
            m.read_card()
            m.read_pocket("8/2")
            continue
        after = False
        if bad:
            errors += 1
            if errors < 5:
                m.backspace(2)
                continue
            say(SPO_TAPE)
            m.halt("STOP2")
            errors = 0
            continue                            # the text's NEXT; the figure says START
        errors = 0
        if r[0] == CODE["C"]:
            for k in range(10):
                cols = bcd.columns(r[1 + 160 * k:161 + 160 * k])
                for tries in range(5):
                    if not m.punch(cols):
                        m.punch_pocket("8/2")
                        break
                    m.punch_pocket("NP")
                else:
                    say(SPO_PUNCH)
                    m.halt("STOP4")
        else:
            for k in range(12):
                line = r[1 + 133 * k:134 + 133 * k]
                if line[0] != CODE["-"]:        # single space: "is ignored"
                    m.carriage(bcd.ASCII[line[0]])
                if m.print_line(line[1:]):
                    say(SPO_PRINT)
                    m.carriage("1")
                    m.halt("STOP3")
    r, bad = m.read_tape(2)                     # the trailer
    say(SPO_CONT if r and r[0] else SPO_END)
    m.rewind(2, unload=True)                    # CHOSEN
    m.halt("STOP1")


# ---- Symbolic Update, pp.224-228 and Figure 128 ----------------------------
UPDATE_NAME = "SYMBOLIC UPDATE PROGRAM"                                 # CHOSEN
UPDATE_DONE = "END OF SYMBOLIC UPDATE"                                  # CHOSEN
UPDATE = {                                      # p.227-228, as numbered there
    "P1": "CORRECTION CARD MISPUNCHED OR OUT OF SEQUENCE.",
    "P2": "DOUBLE FILE MARK. CHECK SEQUENCE OF CONTROL CARDS.",
    "P3": "CORRECTION CARDS CROSS FILE BOUNDARY.",
    "P4": "FILE CARD HAS NO ID IN COLUMNS 73, 74.",
    "P5": "FIRST CARD IS NOT A CONTROL CARD.",
    "P6": "ILLEGAL CONTROL CARD.",
    "P7": "LAST CARD IS NOT AN END CARD.",
    "T1": "TAPE CHECK: RECORD ON OLD MASTER WAS UNREADABLE AFTER TEN TRIES.",
    "T2": "TAPE CHECK: WRITE ERRORS ON NEW MASTER. BAD SPOT WAS ERASED.",
    "T3": "READER CHECK: EMPTY HOPPER AND FIX CARDS FOR RESTART. PUSH START.",
    "E1": "LAST FILE ON NEW MASTER IS INCOMPLETE. CARD PUNCHED.",
    "E2": "LAST FILE ON NEW MASTER IS COMPLETE. CARD PUNCHED."}


def update(m):
    """One pass.  A halt after an error is the end: "a rerun is required"."""
    try:
        Update(m).run()
    except Stop:
        pass
    return m.record()


class Update:
    def __init__(self, m):
        self.m = m
        self.hand = None        # a record of the old master read and not yet used
        self.ended = False      # its double file mark has been read
        self.file = None        # within this file of the old master, after an ALTER
        self.seq = 0            # records of the present file on the new master
        self.last = None        # the two columns that name the last file written

    def fail(self, name):
        self.m.say(UPDATE[name])
        while True:
            self.m.halt(name)

    def card(self):
        if self.m.last_card():
            self.fail("P7")
        while True:
            cols, c, err = self.m.read_card()
            if not err:
                return cols, c
            self.m.say(UPDATE["T3"])
            self.m.halt("T3")

    def read(self):
        """The next record of the old master, None at a file mark."""
        if self.hand is not None:
            r, self.hand = self.hand, None
            return r
        for _ in range(10):
            r, bad = self.m.read_tape(1)
            if not bad:
                return r
            self.m.backspace(1)
        self.fail("T1")

    def write(self, rec):
        self.last = rec[144:148]
        errors = 0
        while True:
            bad, end = self.m.write(2, rec)
            if not bad:
                break
            self.m.backspace(2)
            errors += 1
            if errors == 3:
                self.m.say(UPDATE["T2"])
                self.m.erase(2)
                errors = 0
        if end:
            self.m.mark(2)
            self.reel("E1")

    def reel(self, name):
        self.m.mark(2)
        self.m.punch(bcd.columns(self.last) + [0] * 78)
        self.fail(name)

    def end_file(self):
        if self.m.mark(2):
            self.reel("E2")

    def number(self, rec, name=None):
        """SEQ: the record under the next number, in file `name`."""
        self.seq += 1
        digits = [x for d in "%06d" % self.seq for x in image([punches(CODE[d])])]
        self.write(rec[:144] + (name or rec[144:148]) + digits)

    def rest(self):
        """Finish the file an ALTER left open."""
        if self.file is None:
            return
        while (r := self.read()) is not None:
            self.number(r)
        if self.seq:                            # CHOSEN: a file with nothing left has no mark
            self.end_file()
        self.file = None

    def find(self, name, copy=True):
        """Copy files until the one called `name`, whose first record is then
        in hand.  p.228: message 2 if the double file mark comes first."""
        while True:
            r = None if self.ended else self.read()
            if r is None:
                self.ended = True
                self.fail("P2")
            if r[144:148] == name:
                self.hand = r
                return
            self.copy(r)

    def copy(self, r):
        while r is not None:
            self.write(r)
            r = self.read()
        self.end_file()

    def upto(self, target, act):
        """Read to the record with this ID; what is before it goes to `act`."""
        while True:
            r = self.read()
            if r is None:
                self.fail("P1")
            if r[144:160] == target:
                return r
            act(r)

    def enter(self, name):
        if self.file != name:
            self.rest()
            self.find(name)
            self.file, self.seq = name, 0

    def run(self):
        m = self.m
        m.say(UPDATE_NAME)
        cols, c = self.card()
        if c[0] != SEMI:
            m.print_line(c)
            self.fail("P5")
        while True:                             # DECIP
            m.print_line(c)
            if txt(c, 1, 8) == ";ENDPASS":
                self.rest()
                while not self.ended:
                    r = self.read()
                    if r is None:
                        self.ended = True
                    else:
                        self.copy(r)
                m.rewind(1, unload=True)
                break
            if txt(c, 1, 7) == ";ENDNEW":
                break
            if txt(c, 1, 6) == ";ALTER":
                cols, c = self.alter(cols, c)
            elif txt(c, 1, 5) == ";FILE":
                cols, c = self.new_file(cols, c)
            else:
                self.fail("P6")
        m.mark(2)                               # ENDA
        m.rewind(2)
        m.say(UPDATE_DONE)
        while True:
            m.halt("END")

    def alter(self, k, kc):
        punch = txt(kc, 30, 34) == "PUNCH"
        if any(kc[9:17]):                       # cases 2 and 3
            first = image(k[9:17])
            self.enter(first[:4])
            r = self.upto(first, self.number)
            if not any(kc[19:27]):
                self.number(r)
            else:
                last = image(k[19:27])
                drop = (lambda x: m.punch(bcd.columns(x))) if punch else (lambda x: None)
                m = self.m
                if r[144:160] != last:
                    drop(r)
                    r = self.upto(last, drop)
                drop(r)
        name = None
        while True:
            cols, c = self.card()
            if c[0] == SEMI:
                return cols, c
            self.m.print_line(c)
            chars = image(cols)
            if any(kc[9:17]):
                self.number(chars, self.file)
                continue
            if name is None:                    # case 1
                name = chars[144:148]
                self.enter(name)
            elif chars[144:148] != name:
                self.fail("P3")
            self.upto(chars[144:160], self.number)
            if any(cols[:72]):
                self.number(chars)

    def new_file(self, k, kc):
        after, thru = any(kc[9:11]), any(kc[19:21])
        name = image(k[72:74]) if any(k[72:74]) else None
        if name is None and not (after and thru):
            self.fail("P4")
        self.rest()
        if after:
            self.find(image(k[9:11]))
            if not thru:
                self.copy(self.read())
            else:
                drop = txt(kc, 30, 34) == "PUNCH"
                while True:
                    r = self.read()
                    if r is None:
                        self.ended = True
                        self.fail("P2")
                    here = r[144:148]
                    while r is not None:
                        if drop:
                            self.m.punch(bcd.columns(r))
                        r = self.read()
                    if here == image(k[19:21]):
                        break
        self.seq = 0
        while True:
            cols, c = self.card()
            if c[0] == SEMI:
                if self.seq:                    # CHOSEN: no cards, no file mark
                    self.end_file()
                return cols, c
            if name is None:
                self.fail("P4")
            self.number(image(cols), name)


PROGRAMS = {"label": tape_labeling, "spi1": spi1, "spi2": spi2, "spo": spo, "update": update}
