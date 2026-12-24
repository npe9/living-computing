//! Input-output: the five devices the model has, without time.
//!
//! PORTED from bsv/StretchIO.bsv, ioOpExec in StretchExecute.bsv and rl_io /
//! rl_io_report in StretchCore.bsv.  In that model the processor waits while
//! a transfer runs, so doing the whole transfer at once is the same thing to
//! a program.  NOT here: the console's keyboard, keys, lights and
//! gongs (a WRITE to it is kept and printed), IPL, and
//! disk or tape images from the host.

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

/// A control word (p.106): address, status, S C M K, count, refill.
#[derive(Clone, Copy, Debug)]
pub struct Cw(pub u64);
const READY: u32 = 45; const CW_EPGK: u32 = 44; const CW_UK: u32 = 43; const CW_EE: u32 = 42;
const CW_EOP: u32 = 41; const CW_CS: u32 = 40; const CW_SEOP: u32 = 39; const CHAIN: u32 = 38;
const MULTIPLE: u32 = 37; const SKIP: u32 = 36;
const STATUS: u64 = 0x1f << CW_CS;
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
}

pub struct Io {
    cw: [Cw; 5],
    scan: usize,
    pub reader: Vec<u64>,
    pub printer: Vec<u64>,
    pub tape: Vec<u64>,
    disk: Vec<u64>,
    reader_pos: usize,
    tape_pos: usize,
    arc: usize,
    tape_unit: u32,
    pub tape_ready: u32,
    pub switches: [u64; 3],
    /// What has been written to the operator's console, in order.
    pub typed: Vec<u64>,
}

impl Io {
    pub fn new() -> Io {
        Io { cw: [Cw(1 << READY); 5], scan: 0, reader: vec![0; 32], printer: vec![0; 32],
             tape: vec![0; TAPE_WORDS], disk: vec![0; DISK_WORDS], reader_pos: 0, tape_pos: 0,
             arc: 0, tape_unit: 0, tape_ready: 0xff, switches: [0; 3], typed: Vec::new() }
    }
    pub fn status_waiting(&self) -> bool { self.cw.iter().any(|c| c.0 & STATUS != 0) }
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
                if self.trace { eprintln!("I/O status, channel {}: EPGK UK EE EOP CS = {:05b}", CHANNELS[k], s >> CW_CS); }
                return;
            }
            self.io.scan = (k + 1) % 5;
            self.r[5] = 0;
        }
    }

    pub fn io_op(&mut self, addr1: u32, i1: u8, addr2: u32, op: u8, i2: u8, d: &mut Done) {
        let seop = op >> 2 & 1 == 1;
        let base = (op >> 3) << 2 | op & 3;
        let ch = self.ea24(addr1, i1) >> 5 & 0x7f;
        let Some(dev) = CHANNELS.iter().position(|c| *c == ch) else {
            // Channel not installed: EKJ; installed, no unit: UNRJ (p.112).
            d.ind.put(if (16..=47).contains(&ch) { UNRJ } else { EKJ }, true);
            return;
        };
        let a2 = self.ea18(addr2, i2);
        let mut cw = self.io.cw(dev);
        let mut start = |write, at, left, until_mark, fill| {
            d.io = Some(Xfer { dev, write, mem: 0, at, left, seop, skip: false, until_mark, fill })
        };
        match base {
            0b010 => match (dev, a2) {
                (CONSOLE, 0o16 | 0o17 | 0o116 | 0o177) => cw.put(CW_EOP, cw.get(CW_EOP) || !seop),
                (TAPE, 0o136 | 0o137) => { self.io.tape_pos = 0; cw.put(CW_EOP, cw.get(CW_EOP) || !seop); }
                (TAPE, 0o16 | 0o36 | 0o37 | 0o56 | 0o57 | 0o156 | 0o157) => cw.put(CW_EOP, cw.get(CW_EOP) || !seop),
                (TAPE, 0o117) => { cw.put(CW_SEOP, true); start(true, self.io.tape_pos, 1, false, true); }
                (TAPE, 0o77) => { cw.put(CW_SEOP, true); start(false, self.io.tape_pos, 1 << 18, true, false); }
                (TAPE, 0o176) => {
                    if self.io.tape_pos == 0 { cw.put(CW_EPGK, true); } else { self.io.tape_pos -= 1; }
                    if !seop { cw.put(CW_EOP, true); }
                }
                _ => { cw.put(CW_EPGK, true); if !seop { cw.put(CW_EOP, true); } }
            },
            0b011 => {
                match dev {
                    DISK => self.io.arc = (a2 & 0xfff) as usize,
                    TAPE => { self.io.tape_unit = a2 & 7; }
                    _ => cw.put(CW_EPGK, true),
                }
                if !seop { cw.put(CW_EOP, true); }
            }
            0b101 => {
                for b in [CW_EPGK, CW_UK, CW_EE, CW_CS, CW_SEOP] { cw.put(b, false); }
                if !seop { cw.put(CW_EOP, true); }
            }
            0b100 => {
                if self.violates(a2) { d.ind.put(DS, true); } else { self.wr.push((a2, cw.0)); }
                return;
            }
            0b000 | 0b001 => {
                let write = base == 1;
                if dev == PRINTER && !write || dev == READER && write {
                    cw.put(CW_EPGK, true);
                    cw.put(CW_EOP, true);
                } else {
                    cw = Cw(self.read(a2));
                    cw.put(CW_SEOP, seop);
                    if dev == DISK {
                        for b in [CHAIN, MULTIPLE, SKIP] { cw.put(b, false); }
                        cw.0 &= !(A18 as u64);
                    }
                    let at = match dev { TAPE => self.io.tape_pos, READER => self.io.reader_pos,
                        DISK => self.io.arc * 512,
                        CONSOLE if write => self.io.typed.len(), _ => 0 };
                    d.io = Some(Xfer { dev, write, mem: cw.addr(), at, left: cw.words(), seop,
                        skip: !write && cw.get(SKIP), until_mark: false, fill: false });
                }
            }
            _ => {} // 11x: no operation (ioOpExec has no arm for it)
        }
        self.io.cw[dev] = cw;
    }

    /// One data transmission, to its end (rl_io).
    pub fn transfer(&mut self, mut x: Xfer) {
        let cap = match x.dev { TAPE => TAPE_WORDS, DISK => DISK_WORDS, CONSOLE if x.write => usize::MAX,
            CONSOLE => 3, _ => 32 };
        loop {
            let mut cw = self.io.cw(x.dev);
            if x.at >= cap {
                // End of the medium: EE.
                if x.write && !(x.dev == TAPE && x.fill) { cw.set_addr(cw.addr() + 2); }
                cw.put(CW_EE, true);
                if !x.seop { cw.put(CW_EOP, true); }
                cw.put(CW_SEOP, false);
                self.io.cw[x.dev] = cw;
                return;
            }
            let mut mark = false;
            if x.write {
                let v = if x.fill { 0 } else { self.read(x.mem) };
                match x.dev {
                    DISK => self.io.disk[x.at] = v,
                    TAPE => { self.io.tape[x.at] = if x.fill { TAPE_MARK } else { v }; self.io.tape_pos = x.at + 1; }
                    CONSOLE => { self.io.typed.push(v); println!("CONSOLE_TYPED {v:016x}"); }
                    _ => self.io.printer[x.at] = v,
                }
            } else {
                let v = match x.dev {
                    DISK => self.io.disk[x.at],
                    TAPE => { self.io.tape_pos = x.at + 1; self.io.tape[x.at] }
                    CONSOLE => match x.at {
                        // The keyboard's end code: no typewriter input.
                        2 => self.io.switches[2] & 0xffffffff_7f7f7f00 | 0xfe,
                        i => self.io.switches[i],
                    },
                    _ => { self.io.reader_pos = x.at + 1; self.io.reader[x.at] }
                };
                mark = x.dev == TAPE && !x.skip && v == TAPE_MARK;
                if (!x.skip || x.dev == DISK) && !x.until_mark { self.write(x.mem, v); }
            }
            x.left -= 1;
            x.at += 1;
            if !x.until_mark && !x.fill { cw.set_addr(x.mem + 1); cw.set_count(x.left); }
            x.mem = x.mem + 1 & A18;
            if x.until_mark {
                if !mark { continue; }
                cw.put(CW_EE, true);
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
                cw = Cw(self.read(cw.0 as u32 & A18));
                self.io.cw[x.dev] = cw;
                x.mem = cw.addr();
                x.left = cw.words();
                x.skip = cw.get(SKIP);
                continue;
            } else {
                if x.write && !x.fill { cw.set_addr(cw.addr() + 2); }
                if x.dev == DISK { self.io.arc = x.at >> 9; }
            }
            if !x.seop { cw.put(CW_EOP, true); }
            cw.put(CW_SEOP, false);
            self.io.cw[x.dev] = cw;
            return;
        }
    }
}
