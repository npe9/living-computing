//! The machine's state, storage access, protection, interruption and the
//! instruction loop.
//!
//! PORTED from bsv/StretchStorage.bsv and StretchCore.bsv (the functional
//! part only: no look-ahead, no clocks).  Page numbers are the Reference
//! Manual's (22-6530-2, printed) as those files cite them.

use crate::decode::{self, decode, is_full, Instr};
use crate::io::Io;

pub const WORDS: u32 = 98304; // installed storage, StretchMemory.bsv
/// What the Bluespec model's storage holds before anything is stored
/// (eccPowerOnData): some pinned checks read it.  Nothing about the machine.
pub const UNWRITTEN: u64 = 0xaaaa_aaaa_aaaa_aaaa;
pub const A18: u32 = (1 << 18) - 1;
pub const A19: u32 = (1 << 19) - 1;
pub const A24: u32 = (1 << 24) - 1;

// Indicators, by number (pp.42-47).
pub const TS: u32 = 4; pub const EKJ: u32 = 6; pub const UNRJ: u32 = 7; pub const CBJ: u32 = 8;
pub const OP: u32 = 15; pub const AD: u32 = 16; pub const USA: u32 = 17; pub const EXE: u32 = 18;
pub const DS: u32 = 19; pub const DF: u32 = 20; pub const IF: u32 = 21; pub const LC: u32 = 22;
pub const PF: u32 = 23; pub const ZD: u32 = 24; pub const IR: u32 = 25; pub const LS: u32 = 26;
pub const PSH: u32 = 27; pub const ZM: u32 = 33; pub const RU: u32 = 34; pub const TF: u32 = 35;
pub const XF: u32 = 38; pub const BTR: u32 = 39; pub const DTR: u32 = 40;
pub const XCZ: u32 = 48; pub const XVLZ: u32 = 49; pub const XL: u32 = 52;
pub const MOP: u32 = 55; pub const RLZ: u32 = 56; pub const RZ: u32 = 57; pub const RGZ: u32 = 58;
pub const RN: u32 = 59; pub const AL: u32 = 60; pub const AE: u32 = 61; pub const AH: u32 = 62;
pub const NM: u32 = 63;

#[derive(Clone, Copy)]
pub struct Ind(pub u64);
impl Ind {
    pub fn get(&self, n: u32) -> bool { self.0 >> (63 - n) & 1 == 1 }
    pub fn put(&mut self, n: u32, v: bool) {
        let m = 1u64 << (63 - n);
        if v { self.0 |= m } else { self.0 &= !m }
    }
    /// Turn an indicator on; never off.
    pub fn on(&mut self, n: u32, v: bool) { if v { self.put(n, true) } }
}

/// An index word (Figure 5): value 24 + sign, flag, 2 spare, count, refill.
#[derive(Clone, Copy, Debug, PartialEq)]
pub struct Ix { pub val: u32, pub neg: bool, pub flag: bool, pub spare: u8, pub count: u32, pub refill: u32 }
impl Ix {
    pub fn unpack(w: u64) -> Ix {
        Ix { val: (w >> 40) as u32, neg: w >> 39 & 1 == 1, flag: w >> 38 & 1 == 1,
             spare: (w >> 36) as u8 & 3, count: (w >> 18) as u32 & A18, refill: w as u32 & A18 }
    }
    pub fn pack(&self) -> u64 {
        (self.val as u64) << 40 | (self.neg as u64) << 39 | (self.flag as u64) << 38
            | (self.spare as u64) << 36 | (self.count as u64) << 18 | self.refill as u64
    }
    /// Signed 24-bit addition; a carry out of the high bit is lost
    /// (pp.20-21), and an exact cancellation keeps the value's own sign.
    pub fn add(&mut self, m: u32, neg: bool) {
        if self.neg == neg { self.val = (self.val + m) & A24; }
        else if self.val >= m { self.val -= m; }
        else { self.val = m - self.val; self.neg = neg; }
    }
    pub fn step_count(&mut self) { self.count = self.count.wrapping_sub(1) & A18; }
}

#[derive(Debug)]
pub enum Stop { Halt, StopAt, Cap, Waiting(&'static str) }

/// What a scripted operator does (gen_tb.py's operator_signal,
/// console_actions and reader_deck refills).
pub enum Act {
    Signal(u32, Option<u32>),
    Key(String),
    /// The INITIAL PROGRAM LOAD key and the signal of the unit on this channel.
    Ipl(u32),
    Type(Vec<u8>),
    Switch(usize, u64),
    /// The first word of the deck, and how many go into the reader.
    /// First word, words, whether the unit signals (gen_tb.py, `refills`).
    Refill(usize, usize, bool),
}
/// At the `nth` arrival of the instruction counter at `hw`.
pub struct Watch { pub hw: u32, pub nth: u32, pub hits: u32, pub act: Act }

pub struct Machine {
    pub mem: Vec<u64>,
    pub r: [u64; 32],
    pub enabled: bool, // the interruption system, reset DISABLED (p.53)
    /// An EX or EXIC is in progress: its addresses are monitored even while
    /// the system is disabled (p.50; the model's execOp).
    pub in_exec_op: bool,
    /// One has just ended: the next interruption is permitted even while the
    /// system is disabled (p.50; the model's xEnd).
    pub exec_op_ended: bool,
    /// INITIAL PROGRAM LOAD while a program runs: the unit's channel, not yet
    /// pressed and pressed (gen_tb.py's ipl_key).
    pub ipl_at: Option<u32>,
    pub ipl_due: Option<u32>,
    pub pc: u32,
    pub io: Io,
    pub steps: u64,
    /// Writes of the current instruction, made when it completes.
    pub wr: Vec<(u32, u64)>,
    /// The left-zeros and all-ones counts it sets (these win over a store
    /// into word 7, p.76).
    pub lzc: Option<u8>,
    pub aoc: Option<u8>,
    pub trace: bool,
    /// Follow the Reference Manual where the Bluespec model does not.
    pub manual: bool,
    pub notes: Vec<String>,
    pub wait_io: bool,
    /// Stops: at the nth arrival at any of these half-words, and how many
    /// there have been.
    pub stop_at: Vec<(Vec<u32>, u32, u32)>,
    pub watch: Vec<Watch>,
    /// The deck in the operator's hands, for the refills.
    pub deck: Vec<u64>,
    /// Print what the Bluespec model prints, where a checker reads it.
    pub log: bool,
    pub pc_log: Vec<(u32, u32)>,
    pub last_pc: u32,      // the counter's last value: an arrival is a change
    pub last_nonzero: u32,
    pub op_trail: (u32, u32, u64, u32), // times, first half-word, its step, last
    /// Instructions to a pulse of the interval timer's oscillator (0: it
    /// stands still), and the step the next one comes at.  NOT 7030 time.
    pub osc: u64,
    osc_next: u64,
    /// Whether anything waits for the instruction counter (stops, operator
    /// actions, logs); if not, no arrival is looked at.
    pub armed: bool,
}

impl Machine {
    pub fn new() -> Machine {
        let mut r = [0; 32];
        r[12] = 0xfffff000_00000000; // indicators 0-19 are always monitored
        Machine { mem: vec![UNWRITTEN; WORDS as usize], r, enabled: false, in_exec_op: false, ipl_at: None, ipl_due: None, exec_op_ended: false, pc: 0, io: Io::new(), steps: 0,
            wr: Vec::new(), lzc: None, aoc: None, trace: false, manual: false, notes: Vec::new(), wait_io: false,
            stop_at: Vec::new(), watch: Vec::new(), deck: Vec::new(), log: false, pc_log: Vec::new(),
            last_pc: u32::MAX, last_nonzero: 0, op_trail: (0, 0, 0, 0), osc: 0, osc_next: u64::MAX, armed: false }
    }
    pub fn set_osc(&mut self, n: u64) { self.osc = n; self.osc_next = if n == 0 { u64::MAX } else { self.steps + n }; }
    /// One pulse (p.34, p.35): the timer down, bits 19-27 cleared, the time
    /// clock up; from one to zero is the time signal.
    #[cold]
    fn pulse(&mut self) {
        self.io.rewound();
        self.osc_next += self.osc;
        let (t, c) = (self.r[1] >> 45, self.r[1] & 0xf_ffff_ffff);
        if t == 1 { self.r[11] |= 1 << (63 - TS); }
        self.r[1] = (t.wrapping_sub(1) & A19 as u64) << 45 | c + 1 & 0xf_ffff_ffff;
    }
    pub fn ind(&self) -> Ind { Ind(self.r[11]) }
    pub fn ix(&self, j: u8) -> Ix { Ix::unpack(self.r[16 + j as usize]) }

    /// An uninstalled word reads as 0; the exceptions are raised by callers.
    pub fn read(&self, a: u32) -> u64 {
        if a < 32 { self.r[a as usize] } else if a < WORDS { self.mem[a as usize] } else { 0 }
    }
    pub fn half(&self, h: u32) -> u32 {
        let w = self.read(h >> 1);
        if h & 1 == 0 { (w >> 32) as u32 } else { w as u32 }
    }
    /// The loader's write: storage contents, not a program store (word 4).
    pub fn load(&mut self, a: u32, v: u64) { if a == 4 { self.r[4] = v } else { self.write(a, v) } }

    /// A store, with what each special word keeps of it (pp.34-37).
    pub fn write(&mut self, a: u32, v: u64) {
        match a {
            0 | 5 => {}
            1 => {
                self.r[1] = v & !0xf_ffff_ffff | self.r[1] & 0xf_ffff_ffff;
                if v >> 45 != 0 {
                    self.note(if self.osc == 0 { "the interval timer was set: NO TIME IS MODELLED, it will not step".into() }
                        else { format!("the interval timer was set: it steps once every {} INSTRUCTIONS here, which is NOT 7030 time", self.osc) });
                }
            }
            2 => self.r[2] = v & (A18 as u64) << 46,
            3 => self.r[3] = v & ((A18 as u64) << 46 | (A18 as u64) << 14 | 1 << 6),
            4 => self.r[4] = 0, // a program store leaves zero (p.35)
            6 => self.r[6] = v & (A19 as u64) << 45,
            7 => self.r[7] = v & (0x7f << 40 | 0x7f << 13),
            10 => self.r[10] = v & 0xff << 56,
            // Indicators 0-19 cannot be stored into (p.37).
            11 => self.r[11] = self.r[11] & !0xfff_ffff_ffff | v & 0xfff_ffff_ffff,
            12 => self.r[12] = 0xfffff << 44 | v & 0xfff_ffff_0000,
            _ if a < 32 => self.r[a as usize] = v,
            _ if a < WORDS => self.mem[a as usize] = v,
            _ => {}
        }
    }
    /// The program has met a case where a page of the Reference Manual says
    /// one thing and the Bluespec model does another.  Always reported; true
    /// (follow the page) only with --manual, because the model is what a
    /// deck will be judged on.
    pub fn differs(&mut self, what: &str) -> bool {
        self.note(format!("MANUAL AND MODEL DIFFER at half-word {}, following the {}: {what}",
            self.pc, if self.manual { "manual" } else { "model" }));
        self.manual
    }
    pub fn note(&mut self, s: String) { if self.notes.len() < 20 && !self.notes.contains(&s) { self.notes.push(s); } }

    // ---- Address monitoring (pp.31-32) --------------------------------
    pub fn violates_en(&self, a: u32, enabled: bool) -> bool { enabled && a < WORDS && self.in_area(a) }
    /// The boundary test alone, for a location that need not exist (p.51 item d).
    pub fn in_area(&self, a: u32) -> bool {
        let b = self.r[3];
        let (upper, lower) = ((b >> 46) as u32, (b >> 14) as u32 & A18);
        let inside = a >= lower && a < upper;
        if a < 32 { (1..=3).contains(&a) } else if b >> 6 & 1 == 1 { !inside } else { inside }
    }
    pub fn violates(&self, a: u32) -> bool { self.violates_en(a, self.enabled || self.in_exec_op) }
    pub fn masked_on(&self, n: u32) -> bool { self.r[12] >> (63 - n) & 1 == 1 }
    /// Data fetch: the signal, and whether the operation is suppressed.
    pub fn df(&self, a: u32, ind: &mut Ind) -> bool {
        let v = self.violates(a);
        ind.on(DF, v);
        v && self.masked_on(DF)
    }

    // ---- Address modification (pp.20-21) ------------------------------
    pub fn ea24s(&self, raw: u32, i: u8) -> (u32, bool) {
        if i == 0 { return (raw, false); }
        let x = self.ix(i);
        if !x.neg { ((raw + x.val) & A24, false) }
        else if raw > x.val { (raw - x.val, false) }
        else { (x.val - raw, true) } // the sign of an effective address is ignored
    }
    pub fn ea24(&self, raw: u32, i: u8) -> u32 { self.ea24s(raw, i).0 }
    pub fn ea19(&self, raw: u32, i: u8) -> u32 { self.ea24(raw << 5, i) >> 5 }
    pub fn ea18(&self, raw: u32, i: u8) -> u32 { self.ea24(raw << 6, i) >> 6 }

    // ---- The instruction loop ------------------------------------------
    fn commit(&mut self, at: u32, ind: Ind) {
        if !self.ind().get(OP) && ind.get(OP) {
            if self.log { println!("StretchCore: OP SET by the instruction at half-word {at}"); }
            let t = &mut self.op_trail;
            if t.0 == 0 { (t.1, t.2) = (at, self.steps); }
            (t.0, t.3) = (t.0 + 1, at);
            let i = decode(self.half(self.pc), self.half(self.pc + 1 & A19));
            self.note(format!("OP (operation invalid) raised at half-word {} ({}.{}) by {}",
                self.pc, self.pc >> 1, if self.pc & 1 == 1 { "32" } else { "00" }, decode::name(&i)));
        }
        self.r[11] = ind.0;
        let mut wr = std::mem::take(&mut self.wr);
        for (a, v) in wr.drain(..) { self.write(a, v); }
        self.wr = wr;
        if let Some(l) = self.lzc.take() { self.r[7] = self.r[7] & !(0x7f << 40) | (l as u64 & 0x7f) << 40; }
        if let Some(l) = self.aoc.take() { self.r[7] = self.r[7] & !(0x7f << 13) | (l as u64 & 0x7f) << 13; }
    }

    /// Execute the instruction at `at`.  `int_ic` is the instruction counter
    /// when `at` is an interruption instruction.  Returns whether it was a
    /// branch to itself (the halt idiom, StretchCore isHalt).
    fn step_at(&mut self, at: u32, int_ic: Option<u32>) -> Result<bool, Stop> {
        let hw0 = self.half(at);
        let full = is_full(hw0);
        let hw1 = if full { self.half(at + 1 & A19) } else { 0 };
        let di = decode(hw0, hw1);
        let len = 1 + full as u32;
        if self.trace {
            eprintln!("{} {:6}.{} {:08x}{} {:<10} X={:?}", if int_ic.is_some() { "INT" } else { "   " }, at >> 1,
                if at & 1 == 1 { "32" } else { "00" }, hw0,
                if full { format!(" {:08x}", hw1) } else { "         ".into() }, decode::name(&di),
                di_index(&di).map(|j| self.ix(j)));
        }
        let mut ind = self.ind();
        // Instruction fetch monitoring; the interruption instruction's own
        // fetch is not monitored (p.31).
        // Masked on, the instruction is suppressed (p.32, p.52); past the end
        // of storage it is AD instead (p.52's third example).
        if int_ic.is_none() {
            let if_v = at >> 1 >= 32 && self.violates(at >> 1);
            ind.on(IF, if_v);
            let ad = at >> 1 >= WORDS;
            if ad || if_v && self.masked_on(IF) {
                ind.on(AD, ad);
                self.commit(at, ind);
                self.pc = at + len & A19;
                return Ok(false);
            }
        }
        let d = self.exec(at, len, di, int_ic, ind)?;
        self.commit(at, d.ind);
        if let Some((j, x)) = d.ix { self.r[16 + j as usize] = x.pack(); }
        if let Some(e) = d.enable { self.enabled = e; }
        let fall = at + len & A19;
        match int_ic {
            Some(_) if d.next == fall => {} // resume at the instruction counter (p.48)
            _ => self.pc = d.next,
        }
        if let Some(x) = d.xmit { self.transmit(x); }
        if let Some(x) = d.io {
            // The counter has moved on while the exchange works, so what the
            // operator does at that arrival comes before the first word.
            self.arrive();
            self.transfer(x)?;
        }
        // The end of an execution operation, its transmission included,
        // however it ended (p.50).
        self.in_exec_op = false;
        self.exec_op_ended = matches!(di, Instr::Misc { code: 2 | 3, .. });
        if self.trace && self.r[11] != ind.0 {
            eprintln!("      ind {:016x}  acc {:016x} {:016x} {:02x}", self.r[11], self.r[8], self.r[9], self.r[10] >> 56);
        }
        Ok(d.next == at && !matches!(di, Instr::CountBranch { .. }))
    }

    /// The instruction counter has a new value: what waits for it.
    fn arrive(&mut self) {
        let pc = self.pc;
        if !self.armed || pc == self.last_pc { return; }
        self.last_pc = pc;
        if pc != 0 { self.last_nonzero = pc; }
        if !self.pc_log.is_empty() && self.pc_log.iter().any(|r| (r.0..=r.1).contains(&pc)) { println!("PCLOG {pc} {}", self.steps); }
        if self.watch.is_empty() { return; }
        for k in 0..self.watch.len() {
            let w = &mut self.watch[k];
            if w.hw != pc { continue; }
            w.hits = w.hits.saturating_add(1);
            if w.hits != w.nth { continue; }
            let (n, s) = (w.nth, self.steps);
            let con = |what: String| println!("OPERATOR ACTION (OURS): console operator {what} at half-word {pc} (arrival {n}), step {s}");
            match &w.act {
                Act::Signal(ch, unit) => {
                    self.io.operator_signal(*ch, *unit);
                    let u = unit.map_or(String::new(), |u| format!(" (tape unit {u} made ready)"));
                    println!("OPERATOR ACTION: channel signal on channel {ch}{u} at half-word {pc}, step {s}");
                }
                Act::Ipl(ch) => self.ipl_due = Some(*ch),
                Act::Key(k) => { self.io.console_key(k); con(format!("presses {k}")); }
                Act::Type(c) => { self.io.con.queue.extend(c); con(format!("starts typing {} codes", c.len())); }
                Act::Switch(i, v) => { self.io.switches[*i] = *v; con(format!("sets console switch word {i} to {v:016x}")); }
                Act::Refill(f, len, signal) => {
                    self.io.reader[..*len].copy_from_slice(&self.deck[*f..f + len]);
                    self.io.reader_pos = 0;
                    println!("OPERATOR ACTION: the reader refilled with deck words {f}-{} (arrival {n} at half-word {pc}){}", f + len - 1,
                        if *signal { " and readied" } else { "" });
                    if !signal { continue; }
                    self.io.operator_signal(32, None);
                    println!("OPERATOR ACTION: channel signal on channel 32 (reader refill) at half-word {pc}, step {s}");
                }
            }
        }
    }

    pub fn run(&mut self, cap: u64) -> Stop {
        let mut last = u32::MAX;
        self.armed |= !(self.stop_at.is_empty() && self.watch.is_empty() && self.pc_log.is_empty());
        let mut halted = false;
        loop {
            self.report_io();
            // The leftmost indicator that is on and masked on interrupts
            // before the next instruction, and is turned off (pp.47-48).
            // At the end of an EX or EXIC that is permitted while disabled too,
            // for this one indicator (p.50).
            let ended = std::mem::take(&mut self.exec_op_ended);
            let due = if self.enabled || ended { self.r[11] & self.r[12] } else { 0 };
            if halted && !(self.wait_io && self.enabled && (due != 0 || self.io.status_waiting())) {
                return Stop::Halt;
            }
            if self.steps >= self.osc_next.min(cap) {
                if self.steps >= cap { return Stop::Cap; }
                self.pulse();
            }
            if self.armed && self.pc != last {
                last = self.pc;
                for s in &mut self.stop_at {
                    if s.0.contains(&last) { s.2 += 1; if s.2 == s.1 { return Stop::StopAt; } }
                }
                self.arrive();
            }
            if let Some(ch) = self.ipl_due.take() {
                self.ipl_at = None;
                self.exec_op_ended = false;
                halted = false;
                match self.ipl_key(ch) { Ok(()) => continue, Err(s) => return s }
            }
            self.steps += 1;
            let r = if due != 0 {
                let n = due.leading_zeros();
                let mut i = self.ind();
                i.put(n, false);
                self.r[11] = i.0;
                let ia = (self.r[2] >> 46) as u32 + n & A18;
                self.step_at(ia << 1, Some(self.pc))
            } else { self.step_at(self.pc, None) };
            match r {
                Ok(h) => halted = h,
                // "even if the computer has hung up within an operation" (p.125)
                Err(Stop::Waiting(_)) if self.ipl_at.is_some() => self.ipl_due = self.ipl_at.take(),
                Err(s) => return s,
            }
        }
    }

    /// The exceptions of one word's transmission: a word not installed (AD);
    /// a protected destination (DS); a protected TRANSMIT source (DF, p.33
    /// item 5); any protected address of a SWAP (DS and DF, p.33, p.53).
    pub fn xmit_stops(&mut self, x: &crate::exec::Xmit, ind: &mut Ind) -> bool {
        if x.src >= WORDS || x.dst >= WORDS {
            ind.put(AD, true);
            return true;
        }
        let (s, t) = (self.violates(x.src), self.violates(x.dst));
        if x.swap {
            ind.on(DS, s || t);
            ind.on(DF, s || t);
            return s || t;
        }
        ind.on(DS, t);
        t || s && self.df(x.src, ind)
    }

    /// The words of a TRANSMIT or a SWAP (p.103).
    /// Word by word in address order, so an overlapping TRANSMIT propagates.
    fn transmit(&mut self, mut x: crate::exec::Xmit) {
        let d = if x.back { A18 } else { 1 };
        let mut first = true;
        while x.n > 0 {
            let mut i = self.ind();
            // exec() has looked at a TRANSMIT's first word.
            let stop = !(first && !x.swap) && self.xmit_stops(&x, &mut i);
            first = false;
            self.r[11] = i.0;
            if stop { return; }
            let v = self.read(x.src);
            if x.swap { let o = self.read(x.dst); self.write(x.dst, v); self.write(x.src, o); }
            else { self.write(x.dst, v); }
            x.src = x.src + d & A18;
            x.dst = x.dst + d & A18;
            x.n -= 1;
        }
    }
}

fn di_index(d: &Instr) -> Option<u8> {
    match *d {
        Instr::DirIndex { j, .. } | Instr::ImmIndex { j, .. } | Instr::CountBranch { j, .. } => Some(j),
        Instr::VflInt { a, .. } | Instr::Conn { a, .. } if a.i1 != 0 => Some(a.i1),
        _ => None,
    }
}
