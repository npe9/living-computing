//! Input-output: the five devices the model has, without time.
//!
//! PORTED from bsv/StretchIO.bsv, ioOpExec in StretchExecute.bsv and rl_io /
//! rl_io_report in StretchCore.bsv.  In that model the processor waits while
//! a transfer runs, so doing the whole transfer at once is the same thing to
//! a program.  The host's reels and disk image are bsv/host_tape.c's, with its
//! environment variables, file format and messages; the console's keys,
//! keyboard and lights are StretchIO's commitConsole without its clocks (the
//! operator's typing is all there at once).

use crate::exec::Done;
use crate::machine::*;

const READER: usize = 1;
const PRINTER: usize = 2;
const TAPE: usize = 3;
const DISK: usize = 0;
const CONSOLE: usize = 4;
/// Devices in the order the status report scans them, with their channels.
const CHANNELS: [u32; 5] = [0, 32, 33, 34, 35];
const TAPE_MARK: u64 = 0x0f00_0000_0000_0000;
const TAPE_WORDS: usize = 16;
const DISK_WORDS: usize = 1024;
const DISK_353: usize = 1 << 21; // a whole unit (p.157), host_tape.c DISK_WORDS
const KBD_END: u8 = 0xfe;
const KBD_ERASE: u8 = 0xf7;

/// A control word (p.106): address, status, S C M K, count, refill.
#[derive(Clone, Copy, Debug)]
pub struct Cw(pub u64);
const READY: u32 = 45; const CW_EPGK: u32 = 44; const CW_UK: u32 = 43; const CW_EE: u32 = 42;
const CW_EOP: u32 = 41; const CW_CS: u32 = 40; const CW_SEOP: u32 = 39; const CHAIN: u32 = 38;
const MULTIPLE: u32 = 37; const SKIP: u32 = 36;
/// The exchange may not touch locations 0-31 or past storage (p.112, p.113).
fn may(a: u32) -> bool { (32..WORDS).contains(&a) }

const STATUS: u64 = 0x1f << CW_CS;
const STATUS_SEOP: u64 = STATUS | 1 << CW_SEOP;
impl Cw {
    fn get(&self, b: u32) -> bool { self.0 >> b & 1 == 1 }
    fn put(&mut self, b: u32, v: bool) { if v { self.0 |= 1 << b } else { self.0 &= !(1 << b) } }
    fn addr(&self) -> u32 { (self.0 >> 46) as u32 }
    fn set_addr(&mut self, a: u32) { self.0 = self.0 << 18 >> 18 | ((a & A18) as u64) << 46; }
    fn count(&self) -> u32 { (self.0 >> 18) as u32 & A18 }
    fn set_count(&mut self, c: u32) { self.0 = self.0 & !((A18 as u64) << 18) | ((c & A18) as u64) << 18; }
    fn words(&self) -> u32 { if self.count() == 0 { 1 << 18 } else { self.count() } }
}

pub struct Xfer {
    dev: usize, write: bool, mem: u32, at: usize, left: u32,
    seop: bool, skip: bool, until_mark: bool, fill: bool,
    /// The initial program load's own READ (p.126): Some(where to start).
    ipl: Option<u32>,
}

/// A reel and its position.  Reel 0 is the common one; in a host build reel
/// u+1 is unit u's own ($STRETCH_TAPE_<u>).
#[derive(Default)]
pub struct Reel { pub img: Vec<u64>, pub pos: usize }

/// The 7152's keyboard and lights (StretchIO.bsv, commitConsole).
#[derive(Default)]
pub struct Console {
    pub neutral: u64,
    lights: u64, pub display: u64, pub bin: u32, out: u32,
    pub enabled: bool, pub active: bool,
    pub wait: bool, pub reserved: bool, pub check: bool, pub gongs: u16,
    pub queue: std::collections::VecDeque<u8>,
}

pub struct Io {
    pub cw: [Cw; 5],
    pub scan: usize,
    pub reader: Vec<u64>,
    pub printer: Vec<u64>,
    pub reels: Vec<Reel>,
    pub unit_reel: [usize; 8],
    host: bool,
    trace: bool,
    pub disk: Vec<u64>,
    pub reader_pos: usize,
    pub arc: usize,
    pub tape_unit: u32,
    pub tape_ready: u32,
    /// Exchange channels with no unit (bit n is channel 32+n): an EOP a RELEASE
    /// gave, a LOCATE's SEOP bit, a LOCATE nothing will end.
    pub nu_eop: u32,
    pub nu_seop: u32,
    pub nu_busy: u32,
    /// `tapemarks`: a READ ends at a tape mark, and there is SPACE BLOCK, as
    /// with --manual but without a note.
    pub tape_marks: bool,
    /// The units that are rewinding: not ready until they have signalled.
    pub rewinding: u32,
    pub switches: [u64; 3],
    /// What has been written to the operator's console, in order.
    pub typed: Vec<u64>,
    pub con: Console,
    /// Print the status reports in the Bluespec model's words.
    pub log: bool,
}

/// Words of 8 bytes, big-endian; a partial last word has zeros after it.
pub fn words_of(b: &[u8]) -> impl Iterator<Item = u64> + '_ {
    b.chunks(8).map(|c| { let mut w = [0; 8]; w[..c.len()].copy_from_slice(c); u64::from_be_bytes(w) })
}
fn env(name: &str) -> Option<String> { std::env::var(name).ok().filter(|s| !s.is_empty()) }
fn die(s: String) -> ! { eprintln!("{s}"); std::process::exit(1) }

impl Io {
    pub fn new() -> Io {
        Io { cw: [Cw(1 << READY); 5], scan: 0, reader: vec![0; 32], printer: vec![0; 32],
             reels: vec![Reel { img: vec![0; TAPE_WORDS], pos: 0 }], unit_reel: [0; 8], host: false, trace: false,
             disk: vec![0; DISK_WORDS], reader_pos: 0,
             arc: 0, tape_unit: 0, tape_ready: 0xff, nu_eop: 0, nu_seop: 0, nu_busy: 0, tape_marks: false, rewinding: 0, switches: [0; 3], typed: Vec::new(),
             con: Console::default(), log: false }
    }
    /// A -D HOST_TAPE build: reels and a full-size disk (host_tape.c).
    pub fn mount_host(&mut self) {
        self.host = true;
        self.trace = std::env::var_os("STRETCH_TAPE_TRACE").is_some();
        self.reels = (0..9).map(|_| Reel::default()).collect();
        for r in 0..9 {
            let name = if r == 0 { "STRETCH_TAPE".to_string() } else { format!("STRETCH_TAPE_{}", r - 1) };
            let Some(path) = env(&name) else {
                if r == 0 { eprintln!("host_tape: no STRETCH_TAPE; tape reports no media"); }
                continue;
            };
            if r > 0 { self.unit_reel[r - 1] = r; }
            match std::fs::read(&path) {
                Ok(b) => {
                    self.reels[r].img = words_of(&b[..b.len() & !7]).collect();
                    let unit = if r == 0 { String::new() } else { format!("unit {}: ", r - 1) };
                    eprintln!("host_tape: {unit}mounted {path}, {} words", b.len() / 8);
                }
                Err(e) if r == 0 => eprintln!("{path}: {e}"),
                Err(e) => die(format!("{path}: {e}\nhost_tape: {name} cannot be read")),
            }
        }
        self.disk = vec![0; DISK_353];
        if let Some(path) = env("STRETCH_DISK") {
            let b = std::fs::read(&path).unwrap_or_else(|e| die(format!("{path}: {e}\nhost_disk: STRETCH_DISK cannot be read")));
            if b.len() > DISK_353 * 8 {
                die(format!("host_disk: {path} is {} bytes, more than a 353's {}", b.len(), DISK_353 * 8));
            }
            for (i, w) in words_of(&b).enumerate() { self.disk[i] = w; }
            eprintln!("host_disk: loaded {path}, {} bytes; {} words zero-filled", b.len(), DISK_353 - (b.len() + 7) / 8);
        }
    }
    /// host_disk_save: only in a host build, only when asked.
    pub fn save_disk(&self) {
        if !self.host { return; }
        if let Some(path) = env("STRETCH_DISK_SAVE") {
            let b: Vec<u8> = self.disk.iter().flat_map(|w| w.to_be_bytes()).collect();
            if let Err(e) = std::fs::write(&path, b) { die(format!("{path}: {e}\nhost_disk: STRETCH_DISK_SAVE cannot be written")); }
            eprintln!("host_disk: saved {path}, {} words", self.disk.len());
        }
    }
    pub fn reel(&mut self) -> &mut Reel { &mut self.reels[self.unit_reel[self.tape_unit as usize]] }
    /// The console's paper as the model's 256-word image keeps it: the last
    /// word typed at each index.
    pub fn paper(&self, i: usize) -> u64 {
        let n = self.typed.len();
        if i >= n { 0 } else { self.typed[i + (n - 1 - i) / 256 * 256] }
    }
    /// The first switch word as READ and the lights show it (p.151).
    pub fn key_lights(&self) -> u64 { self.switches[0] & !self.con.neutral | self.con.lights & self.con.neutral }
    /// SIGNAL, ENTER, END, ERASE (p.150).
    pub fn console_key(&mut self, k: &str) {
        let c = &mut self.con;
        match k {
            "SIGNAL" => { c.enabled = false; c.wait = true; }
            "ENTER" => { c.enabled = true; c.wait = true; }
            "END" if c.active => c.queue.push_back(KBD_END),
            "END" => c.enabled = false,
            "ERASE" if c.active => c.queue.push_back(KBD_ERASE),
            _ => {}
        }
        if k == "SIGNAL" || k == "ENTER" { self.cw[CONSOLE].put(CW_CS, true); }
    }
    /// The next keyboard word, and whether END or ERASE closed it.  None:
    /// the READ waits for keystrokes nobody has queued.
    fn keyed(&mut self) -> Option<(u64, u8)> {
        let (mut w, mut n) = (0, 0);
        while n < 8 {
            let k = *self.con.queue.get(n)?;
            w |= (k as u64) << (56 - 8 * n);
            n += 1;
            if k == KBD_END || k == KBD_ERASE { self.con.queue.drain(..n); return Some((w, k)); }
        }
        self.con.queue.drain(..n);
        Some((w, 0))
    }
    pub fn status_waiting(&self) -> bool { self.nu_eop != 0 || self.cw.iter().any(|c| c.0 & STATUS != 0) }
    /// "When the operation is completed, the unit automatically becomes ready
    /// and sends a channel-signal indication" (Reference Manual, REWIND): at
    /// the next pulse of the oscillator, whatever other status waits (p.116).
    /// REWIND AND UNLOAD never signals.
    pub fn rewound(&mut self) {
        if self.rewinding == 0 { return; }
        let u = self.rewinding.trailing_zeros();
        self.rewinding &= !(1 << u);
        self.operator_signal(CHANNELS[TAPE], Some(u));
    }
    pub fn operator_signal(&mut self, ch: u32, unit: Option<u32>) {
        if let Some(u) = unit { self.tape_ready |= 1 << u; }
        if let Some(k) = CHANNELS.iter().position(|c| *c == ch) { self.cw[k].put(CW_CS, true); }
    }
    fn cw(&self, d: usize) -> Cw {
        let mut c = self.cw[d];
        if d == TAPE { c.put(READY, self.tape_ready >> self.tape_unit & 1 == 1); }
        c
    }
}

impl Machine {
    /// The exchange reports one channel's status at a time, when the
    /// interruption system is enabled and indicators 9-13 are all off
    /// (pp.118-119): the channel address register and the indicators.
    pub fn report_io(&mut self) {
        if !self.enabled || self.r[11] >> (63 - 13) & 0x1f != 0 { return; }
        for _ in 0..5 {
            let k = self.io.scan;
            let s = self.io.cw[k].0 & STATUS;
            if s != 0 {
                self.io.cw[k].0 &= !STATUS;
                self.r[5] = (CHANNELS[k] as u64) << 45;
                self.r[11] |= s >> CW_CS << (63 - 13);
                if self.io.log {
                    println!("StretchCore: I/O status report, channel {}, EPGK UK EE EOP CS = {:05b}", CHANNELS[k], s >> CW_CS);
                }
                if self.trace { eprintln!("I/O status, channel {}: EPGK UK EE EOP CS = {:05b}", CHANNELS[k], s >> CW_CS); }
                return;
            }
            self.io.scan = (k + 1) % 5;
            self.r[5] = 0;
            // After the five, a channel with no unit whose RELEASE gave an EOP.
            if k == 4 && self.io.nu_eop != 0 {
                let ch = 32 + self.io.nu_eop.trailing_zeros();
                self.io.nu_eop &= self.io.nu_eop - 1;
                self.r[5] = (ch as u64) << 45;
                self.r[11] |= 1 << (63 - 12);
                if self.io.log { println!("StretchCore: I/O status report, channel {ch}, EPGK UK EE EOP CS = 00010"); }
                return;
            }
        }
    }

    pub fn io_op(&mut self, addr1: u32, i1: u8, addr2: u32, op: u8, i2: u8, d: &mut Done) {
        let seop = op >> 2 & 1 == 1;
        let base = (op >> 3) << 2 | op & 3;
        let ch = self.ea24(addr1, i1) >> 5 & 0x7f;
        // AD: the control word's own address is below 32 or past storage
        // (p.111, p.158); nothing else happens.  p.113's list of EPGK's causes
        // has the same case; docs/model_vs_manual.md.
        let bad = self.ea19(addr2, i2) >> 1;
        if (base < 2 || base == 0b100) && !may(bad) {
            d.ind.put(AD, true);
            return;
        }
        let Some(dev) = CHANNELS.iter().position(|c| *c == ch) else {
            // Channel not installed: EKJ; an exchange channel (32-63, p.111)
            // with no unit: UNRJ (p.112) for READ, WRITE and CONTROL only (Figure
            // 40, p.123); a copied control word has Unit Ready off.
            if !(32..=63).contains(&ch) { d.ind.put(EKJ, true); return; }
            let b = 1u32 << (ch - 32);
            match base {
                0b000..=0b010 => d.ind.put(UNRJ, true),
                // LOCATE: accepted, and nothing will ever end it (p.121).
                0b011 if (self.io.nu_busy | self.io.nu_eop) & b != 0 => {
                    d.ind.put(CBJ, true);
                    if self.io.log { println!("StretchCore: channel busy reject, channel {ch}"); }
                }
                0b011 => {
                    self.io.nu_busy |= b;
                    if seop { self.io.nu_seop |= b } else { self.io.nu_seop &= !b }
                }
                0b101 => {
                    self.io.nu_seop &= !b;
                    if seop { self.io.nu_eop &= !b } else { self.io.nu_eop |= b }
                }
                0b100 => {
                    let mut c = Cw(0);
                    c.put(CW_EOP, self.io.nu_eop & b != 0);
                    c.put(CW_SEOP, self.io.nu_seop & b != 0);
                    self.wr.push((bad, c.0));
                }
                _ => {}
            }
            return;
        };
        let a2 = self.ea19(addr2, i2) >> 1;
        // An arc address past the last: EKJ (p.159, cause 3).
        let arcs = (self.io.disk.len() / 512) as u32;
        if dev == DISK && (base == 0b011 && a2 >= arcs || base < 2 && self.io.arc as u32 >= arcs) {
            d.ind.put(EKJ, true);
            return;
        }
        let mut cw = self.io.cw(dev);
        // Channel busy reject (p.118; Figure 40, p.123): READ, WRITE, CONTROL
        // and LOCATE while status bits wait in the control word.
        // Unit not ready reject: READ, WRITE, CONTROL (Figure 40, p.123), before
        // CBJ in priority (p.112).
        if dev == TAPE && base < 3 && !cw.get(READY) {
            d.ind.put(UNRJ, true);
            if self.io.log { println!("StretchCore: unit not ready reject, channel {ch}"); }
            return;
        }
        if base < 4 && cw.0 & STATUS != 0 {
            d.ind.put(CBJ, true);
            if self.io.log { println!("StretchCore: channel busy reject, channel {ch}"); }
            return;
        }
        let pos = self.io.reel().pos;
        let mut start = |write, at, left, until_mark, fill| {
            d.io = Some(Xfer { dev, write, mem: 0, at, left, seop, skip: false, until_mark, fill, ipl: None })
        };
        match base {
            // "Only this byte is sent to the unit" (p.120): bits 42-49.
            0b010 => { let a2 = a2 & 0xff; match (dev, a2) {
                // The card reader's codes (p.139) and the printer's (p.145):
                // lights and modes that change nothing here.
                (READER | PRINTER, 0o16 | 0o17 | 0o116) | (READER, 0o57 | 0o157) =>
                    cw.put(CW_EOP, cw.get(CW_EOP) || !seop),
                (CONSOLE, 0o16 | 0o17 | 0o116 | 0o177) => {
                    cw.put(CW_EOP, cw.get(CW_EOP) || !seop);
                    let c = &mut self.io.con;
                    match a2 { 0o16 => c.reserved = false, 0o17 => c.reserved = true, 0o116 => c.check = true,
                               _ => c.gongs = c.gongs.wrapping_add(1) }
                }
                // At the load point: CS with the EOP at once (Figure 41, p.138).
                (TAPE, 0o136) if pos == 0 => { cw.put(CW_CS, true); cw.put(CW_EOP, cw.get(CW_EOP) || !seop); }
                (TAPE, 0o136 | 0o137) => {
                    self.io.reel().pos = 0;
                    self.io.tape_ready &= !(1 << self.io.tape_unit);
                    if a2 == 0o136 { self.io.rewinding |= 1 << self.io.tape_unit; }
                    cw.put(CW_EOP, cw.get(CW_EOP) || !seop); }
                (TAPE, 0o16 | 0o36 | 0o37 | 0o56 | 0o57 | 0o156 | 0o157) => cw.put(CW_EOP, cw.get(CW_EOP) || !seop),
                (TAPE, 0o117) => { cw.put(CW_SEOP, true); start(true, pos, 1, false, true); }
                (TAPE, 0o77) => { cw.put(CW_SEOP, true); start(false, pos, 1 << 18, true, false); }
                (TAPE, 0o76) if self.io.tape_marks || self.differs("CONTROL 076 is SPACE BLOCK (p.132); the model does not have it") => {
                    // SPACE BLOCK (Reference Manual p.132).  A reel image has no
                    // gaps, so a block is taken to be all the words before the
                    // next tape mark, which is right for a one-block file (a
                    // label); a tape mark is a block itself: EE and EOP.
                    let r = self.io.reel();
                    if pos < r.img.len() && r.img[pos] == TAPE_MARK {
                        r.pos = pos + 1;
                        cw.put(CW_EE, true);
                        cw.put(CW_EOP, true); // under SEOP too (p.116)
                    } else {
                        r.pos = r.img[pos.min(r.img.len())..].iter().position(|w| *w == TAPE_MARK).map_or(r.img.len(), |n| pos + n);
                    }
                    if !seop { cw.put(CW_EOP, true); }
                }
                (TAPE, 0o176) => {
                    // EPGK never comes with EOP (p.114, p.116; Figure 41).
                    if pos == 0 { cw.put(CW_EPGK, true); }
                    else { self.io.reel().pos -= 1; if !seop { cw.put(CW_EOP, true); } }
                }
                _ => cw.put(CW_EPGK, true),
            } },
            0b011 => {
                match dev {
                    DISK => self.io.arc = a2 as usize,
                    TAPE => { self.io.tape_unit = a2 & 7; }
                    _ => cw.put(CW_EPGK, true),
                }
                if !seop && !cw.get(CW_EPGK) { cw.put(CW_EOP, true); }
            }
            0b101 => {
                for b in [CW_EPGK, CW_UK, CW_EE, CW_CS, CW_SEOP] { cw.put(b, false); }
                cw.put(CW_EOP, !seop); // SEOP turns off a waiting EOP too (p.121)
            }
            0b100 => {
                // Bit 18 is on "whenever the unit is in condition to accept an
                // instruction" (p.107), which every unit but a tape always is here.
                if dev != TAPE { cw.put(READY, true); }
                // The disk gives the data word address and the count only (p.158).
                if dev == DISK { cw.0 &= !(0x3ff << 36) & !(A18 as u64); }
                self.wr.push((a2, cw.0)); // address monitoring is not for I/O (p.112)
                return;
            }
            0b000 | 0b001 => {
                let write = base == 1;
                {
                    cw = Cw(self.read(a2));
                    // "When obtaining a control word from core storage, the
                    // exchange ignores" its status bits (p.107).
                    cw.0 &= !STATUS;
                    cw.put(CW_SEOP, seop);
                    if dev == DISK {
                        for b in [CHAIN, MULTIPLE, SKIP] { cw.put(b, false); }
                        cw.0 &= !(A18 as u64);
                    }
                    if dev == PRINTER && !write || dev == READER && write {
                        // The unit cannot do it; "the control word for the
                        // addressed channel still is fetched" (p.113).
                        cw.put(CW_EPGK, true);
                        cw.put(CW_SEOP, false);
                        self.io.cw[dev] = cw;
                        return;
                    }
                    if dev == CONSOLE && write {
                        let c = &mut self.io.con; // p.156: every light off at the start
                        (c.out, c.lights, c.display, c.bin) = (0, 0, 0, 0);
                    }
                    let at = match dev { TAPE => pos, READER => self.io.reader_pos,
                        DISK => self.io.arc * 512,
                        CONSOLE if write => self.io.typed.len(), _ => 0 };
                    d.io = Some(Xfer { dev, write, mem: cw.addr(), at, left: cw.words(), seop,
                        skip: !write && cw.get(SKIP), until_mark: false, fill: false, ipl: None });
                }
            }
            _ => {} // 11x: no operation (ioOpExec has no arm for it)
        }
        self.io.cw[dev] = cw;
    }

    /// The INITIAL PROGRAM LOAD key and the unit's channel signal (p.126;
    /// StretchCore iplStart): the fixed control word, then a READ with it.
    pub fn ipl(&mut self) -> Result<(), Stop> { self.load_from(TAPE, 0) }

    /// The key during a program (p.125): interruption off, the exchange's
    /// control words zero, the console's READ over, tape unit 0 selected; then
    /// the signal of the unit on channel `ch`, read from where it stands.
    pub fn ipl_key(&mut self, ch: u32) -> Result<(), Stop> {
        println!("OPERATOR ACTION: INITIAL PROGRAM LOAD at half-word {}, step {}", self.pc, self.steps);
        self.enabled = false;
        self.exec_op_ended = false;
        for (d, c) in CHANNELS.iter().enumerate() { if *c != CHANNELS[DISK] { self.io.cw[d] = Cw(1 << READY); } }
        (self.io.nu_eop, self.io.nu_seop, self.io.nu_busy) = (0, 0, 0);
        self.io.tape_unit = 0;
        (self.io.con.enabled, self.io.con.active) = (false, false);
        (self.io.con.reserved, self.io.con.check) = (false, false); // p.130
        self.io.con.queue.clear();
        println!("OPERATOR ACTION: channel signal on channel {ch}, step {}", self.steps);
        let at = match CHANNELS.iter().position(|c| *c == ch) {
            Some(TAPE) => (TAPE, self.io.reel().pos),
            Some(READER) => (READER, self.io.reader_pos),
            Some(CONSOLE) => (CONSOLE, 0),
            _ => return Err(Stop::Waiting("INITIAL PROGRAM LOAD from a unit that cannot read: press the key again")),
        };
        self.load_from(at.0, at.1)
    }

    fn load_from(&mut self, dev: usize, at: usize) -> Result<(), Stop> {
        let mut cw = Cw(1 << READY | 1 << CHAIN | 4);
        cw.set_addr(4);
        cw.set_count(1);
        self.io.cw[dev] = cw;
        self.transfer(Xfer { dev, write: false, mem: 4, at, left: 1, seop: true, skip: false,
            until_mark: false, fill: false, ipl: Some(0) })
    }

    /// One data transmission, to its end (rl_io).
    pub fn transfer(&mut self, mut x: Xfer) -> Result<(), Stop> {
        let cap = match x.dev { TAPE => self.io.reel().img.len(), DISK => self.io.disk.len(),
            CONSOLE if x.write || self.io.con.enabled || self.io.con.active => usize::MAX,
            CONSOLE => 3, READER => self.io.reader.len(), _ => 32 };
        let first = x.at;
        let mut bad_fill = false;
        loop {
            let mut cw = self.io.cw(x.dev);
            if x.dev == CONSOLE && !x.write && x.at >= 3 && cap == 3 {
                // The three switch words are the block when the keyboard is
                // not enabled (p.150): an ordinary end, or with the multiple
                // flag "repeated scanning" (Figure 36, p.109).
                if cw.get(MULTIPLE) { x.at = 0; continue; }
                if !x.seop { cw.put(CW_EOP, true); }
                cw.put(CW_SEOP, false);
                self.io.cw[x.dev] = cw;
                return Ok(());
            }
            if x.at >= cap {
                // End of the medium: EE.
                if x.write && !(x.dev == TAPE && x.fill) { cw.set_addr(cw.addr() + 2); }
                // The disk: EPGK, and no End Exception (p.159, pp.160-161).
                if x.dev == DISK { cw.put(CW_EPGK, true); self.io.arc = x.at >> 9; }
                // The last card (p.140), and the end of a reel as a tape mark
                // (p.135): EOP too in the single-block mode, SEOP or not.
                else { cw.put(CW_EE, true); if !cw.get(MULTIPLE) { cw.put(CW_EOP, true); } }
                cw.put(CW_SEOP, false);
                self.io.cw[x.dev] = cw;
                return Ok(());
            }
            // EPGK, never with EOP: the next data word is where the exchange has
            // no access (p.113, cause 4), or with the skip flag below 32 (p.109).
            let bad = !x.until_mark && !x.fill && x.ipl != Some(0)
                && if x.skip { x.mem < 32 } else { !may(x.mem) };
            if x.write && bad {
                cw.set_addr(x.mem + 1);
                if x.dev == DISK && (x.at == first || x.at & 511 != 0) {
                    // The rest of the arc is zeros, and then the check (p.159).
                    x.left = 512 - (x.at as u32 & 511);
                    (x.fill, bad_fill) = (true, true);
                    self.io.cw[DISK] = cw;
                    continue;
                }
                if x.at == first {
                    // "a word consisting of zeros is recorded at the unit"
                    match x.dev {
                        TAPE => { let r = self.io.reel(); r.img[x.at] = 0; r.pos = x.at + 1; }
                        CONSOLE => { self.io.typed.push(0); println!("CONSOLE_TYPED {:016x}", 0); }
                        _ => self.io.printer[x.at] = 0,
                    }
                }
                if x.dev == DISK { self.io.arc = x.at >> 9; }
                cw.put(CW_EPGK, true);
                cw.put(CW_SEOP, false);
                self.io.cw[x.dev] = cw;
                return Ok(());
            }
            let (mut mark, mut key) = (false, 0);
            // This word ends a console READ: its count is out, no chain.
            let last = bad || x.left == 1 && !cw.get(CHAIN);
            if x.write {
                let v = if x.fill { 0 } else { self.read(x.mem) };
                match x.dev {
                    DISK => self.io.disk[x.at] = v,
                    TAPE => {
                        let v = if x.fill { TAPE_MARK } else { v };
                        let r = self.io.reel();
                        r.img[x.at] = v;
                        r.pos = x.at + 1;
                        if self.io.trace {
                            match self.io.unit_reel[self.io.tape_unit as usize] {
                                0 => eprintln!("TAPE_WRITE {} {v:016x}", x.at),
                                u => eprintln!("TAPE_WRITE_U{} {} {v:016x}", u - 1, x.at),
                            }
                        }
                    }
                    CONSOLE => {
                        self.io.typed.push(v);
                        println!("CONSOLE_TYPED {v:016x}");
                        // The first three words are the lights (p.155).
                        let c = &mut self.io.con;
                        match c.out { 0 => c.lights = v, 1 => c.display = v, 2 => c.bin = (v >> 32) as u32, _ => {} }
                        c.out += 1;
                    }
                    _ => self.io.printer[x.at] = v,
                }
            } else {
                let v = match x.dev {
                    DISK => self.io.disk[x.at],
                    TAPE => { let r = self.io.reel(); r.pos = x.at + 1; r.img[x.at] }
                    CONSOLE => {
                        let v = match x.at {
                            0 => self.io.key_lights(),
                            1 => self.io.switches[1],
                            2 => {
                                // p.156: ones with the keyboard enabled, else the end code.
                                let c = &mut self.io.con;
                                let b = if c.enabled { 0xff } else { KBD_END as u64 };
                                c.wait = false; // p.150
                                c.active |= c.enabled && !last;
                                self.io.switches[2] & 0xffffffff_7f7f7f00 | b
                            }
                            _ => {
                                let Some((v, k)) = self.io.keyed() else {
                                    return Err(Stop::Waiting("a READ of the console keyboard waits for keystrokes that no operator action supplies"));
                                };
                                key = k;
                                v
                            }
                        };
                        if last || key != 0 { (self.io.con.enabled, self.io.con.active) = (false, false); }
                        v
                    }
                    _ => { self.io.reader_pos = x.at + 1; self.io.reader[x.at] }
                };
                mark = x.dev == TAPE && !x.skip && v == TAPE_MARK;
                if x.dev == TAPE && v == TAPE_MARK && !x.until_mark && x.ipl.is_none()
                    && (self.io.tape_marks || self.differs("a tape mark ends a READ with EE (p.135); the model reads it as a word")) {
                    // A tape mark ends a READ: EE, with EOP unless the READ is
                    // of multiple records; nothing is sent to storage and the
                    // control word is not modified (Reference Manual p.135).
                    cw.put(CW_EE, true);
                    if !cw.get(MULTIPLE) { cw.put(CW_EOP, true); } // under SEOP too (p.116)
                    cw.put(CW_SEOP, false);
                    self.io.cw[TAPE] = cw;
                    return Ok(());
                }
                if (!x.skip || x.dev == DISK) && !x.until_mark {
                    // p.126, p.35: the load's own store into word 4 keeps its data.
                    if x.ipl == Some(0) { self.load(x.mem, v) } else if may(x.mem) { self.write(x.mem, v) }
                }
            }
            if !x.until_mark { x.left -= 1; }
            x.at += 1;
            if !x.until_mark && !x.fill { cw.set_addr(x.mem + 1); cw.set_count(x.left); }
            x.mem = x.mem + 1 & A18;
            if bad {
                // A READ takes the word from the unit and loses it (p.113).
                if x.dev == DISK { self.io.arc = x.at + 511 >> 9; }
                cw.put(CW_EPGK, true);
                cw.put(CW_SEOP, false);
                self.io.cw[x.dev] = cw;
                return Ok(());
            }
            // An END code past the first three words, which are the lights'.
            let con_end = x.write && x.dev == CONSOLE && self.io.con.out > 3
                && self.io.typed.last().is_some_and(|w| w.to_be_bytes().contains(&KBD_END));
            if con_end && cw.get(MULTIPLE) && (x.left > 0 || cw.get(CHAIN)) {
                // In the multiple-block mode a new WRITE begins (p.155).
                let c = &mut self.io.con;
                (c.out, c.lights, c.display, c.bin) = (0, 0, 0, 0);
            }
            if x.until_mark {
                if !mark { continue; }
                cw.put(CW_EE, true);
            } else if key != 0 {
                if key == KBD_ERASE { cw.put(CW_EE, true); } // p.150
            } else if con_end && !cw.get(MULTIPLE) {
                // A console WRITE ends at its END code (p.155), whatever the
                // count and the chain flag (Figure 36, p.109).
                cw.set_addr(cw.addr() + 2);
            } else if x.left > 0 {
                self.io.cw[x.dev] = cw;
                continue;
            } else if x.dev == DISK && x.write && !x.fill && x.at & 511 != 0 {
                // The rest of the arc is written with zeros.
                cw.set_addr(cw.addr() + 2);
                self.io.cw[DISK] = cw;
                x.left = 512 - (x.at as u32 & 511);
                x.fill = true;
                continue;
            } else if cw.get(CHAIN) && !(x.dev == TAPE && x.fill) {
                if x.ipl != Some(0) && !may(cw.0 as u32 & A18) {
                    // "the old control word with a count of zero" (p.113)
                    if x.write { cw.set_addr(cw.addr() + 2); }
                    cw.put(CW_EPGK, true);
                    cw.put(CW_SEOP, false);
                    self.io.cw[x.dev] = cw;
                    return Ok(());
                }
                let status = cw.0 & STATUS_SEOP;
                cw = Cw(self.read(cw.0 as u32 & A18));
                cw.0 = cw.0 & !STATUS_SEOP | status;
                self.io.cw[x.dev] = cw;
                // The start is at the address in the control word in location 4,
                // the first one the load brought (p.126 step 5).
                x.ipl = match x.ipl {
                    Some(a) if a != 0 => Some(a),
                    Some(_) => Some(cw.addr()),
                    None => None,
                };
                x.mem = cw.addr();
                x.left = cw.words();
                x.skip = cw.get(SKIP);
                continue;
            } else {
                if x.write && !x.fill { cw.set_addr(cw.addr() + 2); }
                // The arc address register goes up "by one for each arc" used
                // (p.161), and a READ that ends inside an arc has used it: MCP
                // reckons "IF NOT, ROUND UP BY ONE" (listing p.129 ll.14-24)
                // and then gives no LOCATE.
                if x.dev == DISK { self.io.arc = x.at + 511 >> 9; }
            }
            // Under SEOP an EE that comes with the end brings EOP (p.116); the
            // ERASE key's does unless the multiple flag is on (p.150).
            let ee = cw.get(CW_EE);
            if bad_fill { cw.put(CW_EPGK, true); }
            else if if ee { !(key != 0 && cw.get(MULTIPLE)) } else { !x.seop } { cw.put(CW_EOP, true); }
            cw.put(CW_SEOP, false);
            self.io.cw[x.dev] = cw;
            if self.log && x.dev == TAPE && x.write && !x.fill {
                println!("TAPE_RECORD unit {} from {first} words {}", self.io.tape_unit, x.at - first);
            }
            // The initial-start signal (p.126 steps 4 and 5).
            if let Some(a) = x.ipl { self.pc = a << 1; }
            return Ok(());
        }
    }
}
