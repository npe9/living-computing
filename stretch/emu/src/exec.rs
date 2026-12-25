//! Instruction execution.
//!
//! PORTED from bsv/StretchExecute.bsv (execute, dirIndexOp, immIndexOp,
//! evalBranch, vflIntOp, connectiveOp, fpStoreClass, fpArithClass, and the
//! EX / EXIC / LVE steps of mkEBox.resume), which cites the Reference
//! Manual (22-6530-2) at each rule.  Page numbers here are its printed ones.
//!
//! Reads see the state before the instruction; writes go to `Machine::wr`
//! and are made when it completes, in the model's order: stores, counts,
//! then the index register.

use crate::decode::{decode, decode_half, is_full, ConnKind, Instr, VflAddr};
use crate::fp;
use crate::machine::*;
use crate::vfl::{self, Sm};

#[derive(Clone, Copy, Debug)]
pub struct Xmit { pub src: u32, pub dst: u32, pub n: u32, pub back: bool, pub swap: bool }

pub struct Done {
    pub next: u32,
    pub ind: Ind,
    pub ix: Option<(u8, Ix)>,
    pub enable: Option<bool>,
    pub xmit: Option<Xmit>,
    pub io: Option<crate::io::Xfer>,
}

/// What a branch would do, before any exception is looked at.  For a subject
/// instruction (exe_alerts): `cond`, where it would go when its condition is
/// met, also when a protected refill address suppressed it, and `alarm`, the
/// entry indicators with that address's DF.
struct Br { ind: Ind, ix: Option<(u8, Ix)>, target: Option<u32>, cond: Option<u32>, alarm: Ind }

impl Machine {
    /// A successful branch below word 32 or beyond storage is suppressed
    /// with AD (p.21, p.39).
    fn bad_target(t: u32) -> bool { t >> 1 < 32 || t >> 1 >= WORDS }

    fn eval_branch(&self, d: &Instr, ind0: Ind, fall: u32) -> Br {
        let mut o = Br { ind: ind0, ix: None, target: None, cond: None, alarm: ind0 };
        match *d {
            // CB, CBR (pp.39-40): value, count, refill, then the test.
            Instr::CountBranch { addr, j, v, refill, if_zero, idx } => {
                let mut x = self.ix(j);
                match v { 1 => x.add(32, false), 2 => x.add(64, false), 3 => x.add(64, true), _ => {} }
                x.step_count();
                let mut new = x;
                if (x.count == 0) == if_zero { o.cond = Some(self.ea19(addr, idx)); }
                if refill && x.count == 0 {
                    let stop = self.df(x.refill, &mut o.ind);
                    o.alarm = o.ind;
                    if stop { return o; }
                    new = Ix::unpack(self.read(x.refill));
                }
                let df = o.ind.get(DF);
                o.ind = index_ind(ind0, &x); // the index before the refill
                o.ind.on(DF, df);
                o.ix = Some((j, new));
                o.target = o.cond;
                return o;
            }
            Instr::BranchInd { addr, ind, clear, on, idx } => {
                if clear { o.ind.put(ind as u32, false); }
                if ind0.get(ind as u32) == on { o.target = Some(self.ea19(addr, idx)); }
            }
            Instr::Branch { addr, code, idx } if code != 6 => {
                let t = self.ea19(addr, idx);
                o.target = Some(if code == 3 { fall + t & A19 } else { t });
            }
            Instr::Branch { .. } => {}
            _ => o.ind.put(OP, true),
        }
        o.cond = o.target;
        o
    }

    /// A subject instruction's successful branch (p.52): EXE, and the branch
    /// address's own AD or IF, never both.
    fn exe_alerts(&self, target: u32, mut ind: Ind) -> Ind {
        ind.put(EXE, true);
        if Self::bad_target(target) { ind.put(AD, true); }
        else { ind.on(IF, self.violates(target >> 1)); }
        ind
    }
    /// The location of a subject instruction that cannot be fetched (p.51 item
    /// d, p.45 items 16 and 21): the operation ends there.  An EXIC's
    /// protected subject is fetched and the pseudo-counter stepped first (p.53
    /// example 2).  Below 32 nothing is monitored (p.50).
    fn subject_stops(&self, sa: u32, exic: bool, ind: &mut Ind) -> bool {
        let a = sa >> 1;
        let prot = a >= 32 && self.monitoring() && self.prot_area(a);
        if a >= WORDS {
            ind.on(IF, prot);
            ind.on(AD, !prot || !self.masked_on(IF));
            return true;
        }
        let stop = prot && self.masked_on(IF) && !exic;
        ind.on(IF, stop);
        stop
    }

    pub fn exec(&mut self, pc: u32, len: u32, di: Instr, int_ic: Option<u32>, ind0: Ind) -> Result<Done, Stop> {
        let fall = pc + len & A19;
        let mut d = Done { next: fall, ind: ind0, ix: None, enable: None, xmit: None, io: None };
        // EX and EXIC (pp.49-51): the subject runs in place of the execute
        // instruction; a branch that would succeed under one sets EXE.
        let (mut di, mut under, mut links) = (di, false, 0);
        while let Instr::Misc { addr, code: code @ (2 | 3), idx } = di {
            // While one is in progress addresses are monitored, the system
            // enabled or not, but for the first pseudo-counter's (p.50).
            let monitored = self.monitoring();
            self.exec_op = true;
            links += 1;
            // A chain that goes on for a millisecond ends in USA (p.45 item
            // 17).  No time here: 1000 links instead, as for LVE below.
            if links > 1000 { d.ind.put(USA, true); return Ok(d); }
            let sa;
            if code == 2 {
                sa = self.ea19(addr, idx);
                if self.subject_stops(sa, false, &mut d.ind) { return Ok(d); }
            } else {
                let pw = self.ea19(addr, idx) >> 1;
                if pw < 16 { d.ind.put(AD, true); return Ok(d); }
                if self.violates_en(pw, monitored) { d.ind.put(DS, true); return Ok(d); }
                let ps = self.read(pw);
                sa = (ps >> 45) as u32;
                if sa >> 1 < 32 { d.ind.put(AD, true); return Ok(d); }
                if self.subject_stops(sa, true, &mut d.ind) { return Ok(d); }
                // The pseudo instruction counter is stepped BEFORE the
                // subject executes, so the subject sees it stepped.
                let step = 1 + is_full(self.half(sa)) as u32;
                let sub = (self.half(sa), self.half(sa + 1 & A19));
                self.write(pw, ((sa + step & A19) as u64) << 45 | ps & ((1 << 45) - 1));
                if self.violates(sa >> 1) {
                    d.ind.put(IF, true);
                    if self.masked_on(IF) { return Ok(d); }
                }
                di = decode(sub.0, sub.1);
                under = true;
                continue;
            }
            if sa >> 1 >= 32 && self.violates(sa >> 1) { d.ind.put(IF, true); }
            di = decode(self.half(sa), self.half(sa + 1 & A19));
            under = true;
        }
        match di {
            Instr::VflInt { a, unsign, invert, decimal, code } => self.vfl_int(a, unsign, invert, decimal, code, &mut d),
            Instr::Conn { a, conn, suffix } => self.connective(a, conn, suffix, &mut d),
            Instr::Fp { addr, unnorm, abs, neg, code, idx } => self.fp_op(addr, unnorm, abs, neg, code, idx, &mut d),
            Instr::DirIndex { addr, j, code, idx } => self.dir_index(addr, j, code, idx, &mut d),
            Instr::ImmIndex { imm, j, code } => self.imm_index(imm, j, code, &mut d),
            Instr::CountBranch { .. } | Instr::BranchInd { .. } | Instr::Branch { .. } => {
                let o = self.eval_branch(&di, d.ind, fall);
                let ad = o.target.is_some_and(Self::bad_target);
                d.ind.on(AD, ad);
                if let (true, Some(t)) = (under, o.cond) { d.ind = self.exe_alerts(t, o.alarm); }
                else {
                    if let Instr::Branch { code, .. } = di {
                        d.enable = match code { 0 | 4 => Some(true), 1 => Some(false), _ => None };
                    }
                    if !ad {
                        d.ind = o.ind;
                        d.ix = o.ix;
                        if let Some(t) = o.target { d.next = t; }
                    }
                }
            }
            Instr::Misc { addr, code, idx } => self.misc(addr, code, idx, &mut d),
            Instr::Sic { addr, idx, inner } => {
                // STORE INSTRUCTION COUNTER IF (pp.40-41): the counter is
                // stored only when the branch succeeds.
                let inner = decode_half(inner);
                let o = self.eval_branch(&inner, d.ind, fall);
                let ad = o.target.is_some_and(Self::bad_target);
                let en = match inner {
                    Instr::Branch { code: 0 | 4, .. } => Some(true),
                    Instr::Branch { code: 1, .. } => Some(false),
                    _ => None,
                };
                if let (true, Some(t)) = (under, o.cond) {
                    d.ind = self.exe_alerts(t, o.alarm);
                    // "The invalid effective SIC address [is] encountered
                    // because the condition for branching is met" (p.52).
                    let ha = self.ea24(addr, idx) >> 5;
                    let void = ha < 32 || ha >> 1 >= WORDS;
                    d.ind.on(AD, void);
                    d.ind.on(DS, !void && self.violates(ha >> 1));
                }
                else if ad { d.ind.put(AD, true); d.enable = en; }
                else {
                    d.ind = o.ind;
                    d.ix = o.ix;
                    if let Some(t) = o.target {
                        d.next = t;
                        d.enable = en;
                        let ha = self.ea24(addr, idx) >> 5;
                        if ha < 32 { d.ind.put(AD, true); }
                        else if self.violates_en(ha >> 1, self.enabled && en != Some(false)) { d.ind.put(DS, true); }
                        else {
                            let old = self.half(ha);
                            self.put_half(ha, int_ic.unwrap_or(fall) << 13 | old & 0x1fff);
                        }
                    }
                }
            }
            Instr::Transmit { addr1, i1, addr2, j, backward, imm, swap, i2 } => {
                // p.103: a count of zero is 16 (immediate) or 2^18 words.
                let n = if imm { if j == 0 { 16 } else { j as u32 } }
                    else { let c = self.ix(j).count; if c == 0 { 1 << 18 } else { c } };
                let x = Xmit { src: self.ea24(addr1, i1) >> 6, dst: self.ea19(addr2, i2) >> 1, n, back: backward, swap };
                if !swap {
                    // The first word's exceptions suppress the instruction.
                    if self.xmit_stops(&x, true, &mut d.ind) { return Ok(d); }
                }
                d.xmit = Some(x);
            }
            Instr::Io { addr1, i1, addr2, op, i2 } => self.io_op(addr1, i1, addr2, op, i2, &mut d),
            Instr::BitBranch { addr1, i1, addr2, abc, idx } => {
                // BRANCH ON BIT (p.41): test, then set the bit by the modifier.
                let ba = self.ea24(addr1, i1);
                let (bw, bit) = (ba >> 6, ba & 63);
                // p.52: "no bit can be tested"; AD, and nothing else.
                if self.no_word(bw, &mut d.ind) { return Ok(d); }
                let w = self.read(bw);
                let tested = w >> (63 - bit) & 1 == 1;
                let m = abc >> 1;
                let store_bad = m != 0 && self.violates(bw);
                let no_test = store_bad || m == 0 && self.df(bw, &mut d.ind);
                let t = self.ea19(addr2, idx);
                let would = tested == (abc & 1 == 1) && !no_test;
                let exe = under && would;
                if exe { d.ind = self.exe_alerts(t, d.ind); }
                let ad = would && Self::bad_target(t);
                d.ind.on(AD, ad);
                let take = would && !exe && !ad;
                let if_v = take && self.violates(t >> 1);
                d.ind.on(IF, if_v);
                let if_supp = if_v && self.masked_on(IF);
                if take && !if_supp { d.next = t; }
                if m != 0 && !if_supp && !exe && !ad {
                    let nb = match m { 1 => false, 2 => !tested, _ => true };
                    if bw == 11 { if bit >= 20 { d.ind.put(bit, nb); } }
                    else if store_bad { d.ind.put(DS, true); }
                    else { let mut x = Ind(w); x.put(bit, nb); self.wr.push((bw, x.0)); }
                }
            }
            Instr::Invalid => d.ind.put(OP, true),
        }
        // A branch into a protected word: IF, and the branch and everything
        // it did are suppressed when IF is masked on (p.32).
        if d.next != fall {
            let en = d.enable.unwrap_or(self.enabled);
            let w = d.next >> 1;
            if w >= 32 && self.violates_en(w, en) {
                d.ind.put(IF, true);
                if self.masked_on(IF) { d.next = fall; d.ix = None; }
            }
        }
        Ok(d)
    }

    /// AD for a data word that is not installed: the instruction is executed
    /// as a NO OPERATION (p.21, p.45 item 16).
    pub fn no_word(&mut self, w: u32, ind: &mut Ind) -> bool {
        let bad = w >= WORDS && self.differs("an uninstalled data word of an index, REFILL or BRANCH ON BIT instruction is AD and no operation (p.45, p.52); the model reads 0 and ignores a store");
        ind.on(AD, bad);
        bad
    }
    fn df_level(&mut self, w: u32, ind: &mut Ind) -> bool {
        self.violates(w) && self.differs("a protected level of LOAD VALUE EFFECTIVE is DF (pp.32-33); the model does not monitor it")
            && self.df(w, ind)
    }

    fn put_half(&mut self, h: u32, v: u32) {
        let w = self.read(h >> 1);
        let n = if h & 1 == 0 { (v as u64) << 32 | w & 0xffff_ffff } else { w >> 32 << 32 | v as u64 };
        self.wr.push((h >> 1, n));
    }

    /// REFILL, REFILL ON COUNT ZERO, STORE ZERO.
    fn misc(&mut self, addr: u32, code: u8, idx: u8, d: &mut Done) {
        let w = self.ea19(addr, idx) >> 1;
        if code == 4 {
            // Z: only bits 20-63 of the indicator register can be cleared.
            if w == 11 { d.ind.0 &= !0xfff_ffff_ffff; }
            else if w >= WORDS { d.ind.put(AD, true); }
            else if self.violates(w) { d.ind.put(DS, true); }
            else { self.wr.push((w, 0)); }
            return;
        }
        if self.no_word(w, &mut d.ind) { return; }
        let x = Ix::unpack(self.read(w));
        // p.23: "this indicator [XF] is set in the refill operations according to
        // the index specified in the address field", the result indicators with it,
        // and "in the operations REFILL and REFILL ON COUNT ZERO, also, the
        // indicators describe the index before the refill".  MCP reads a chain of
        // card buffers by it: R,VT1; BXF,VREQ4 (listing p.221 ll.31-32).  The
        // Bluespec R / RCZ arm does not set them (2026-12-25).
        if (code == 0 || x.count == 0) && (x.refill == 0 || x.refill >= 16) {
            if self.df(x.refill, &mut d.ind) { return; }
            d.ind = index_ind(d.ind, &x);
            let v = self.read(x.refill);
            if (16..32).contains(&w) { d.ix = Some(((w - 16) as u8, Ix::unpack(v))); }
            else if self.violates(w) { d.ind.put(DS, true); }
            else { self.wr.push((w, v)); }
        } else { d.ind = index_ind(d.ind, &x); }
    }

    /// Direct index arithmetic (pp.22-30).
    fn dir_index(&mut self, addr: u32, j: u8, code: u8, idx: u8, d: &mut Done) {
        let mut ea = self.ea19(addr, idx);
        let x = self.ix(j);
        let c = code >> 1; // LX LV LC LR KV V+ V+C V+CR SX SV SC SR KC LVE SVA RNX
        if self.no_word(ea >> 1, &mut d.ind) { return; }
        if (c < 8 || c == 12) && self.df(ea >> 1, &mut d.ind) { return; }
        let h = self.half(ea);
        let (hv, hn, h18) = (h >> 8, h >> 7 & 1 == 1, h >> 14);
        let mut n = x;
        match c {
            0 => n = Ix::unpack(self.read(ea >> 1)),
            1 => { n.val = hv; n.neg = hn; }
            2 => n.count = h18,
            3 => n.refill = h18,
            4 => { let r = cmp_val(&x, hv, hn); index_cmp(&mut d.ind, &x, r); return; }
            12 => { index_cmp(&mut d.ind, &x, x.count.cmp(&h18) as i32); return; }
            5..=7 => {
                n.add(hv, hn);
                if c != 5 { n.step_count(); }
                if c == 7 && n.count == 0 {
                    if self.df(n.refill, &mut d.ind) { return; }
                    d.ind = index_ind(d.ind, &n);
                    d.ix = Some((j, Ix::unpack(self.read(n.refill))));
                    return;
                }
            }
            8..=11 | 14 => {
                if c == 8 {
                    if self.violates(ea >> 1) { d.ind.put(DS, true); } else { self.wr.push((ea >> 1, x.pack())); }
                } else {
                    let nh = match c {
                        9 => x.val << 8 | (x.neg as u32) << 7 | h & 0x7f,
                        10 => x.count << 14 | h & 0x7f,
                        11 => x.refill << 14 | h & 0x7f,
                        // SVA: the address part, as wide as the format has it.
                        _ if is_full(h) => x.val << 8 | h & 0xff,
                        _ if h >> 4 & 3 == 2 => x.val >> 6 << 14 | h & 0x3fff,
                        _ => x.val >> 5 << 13 | h & 0x1fff,
                    };
                    if ea >> 1 == 11 {
                        d.ind.0 = if ea & 1 == 1 { d.ind.0 >> 32 << 32 | nh as u64 }
                            else { d.ind.0 & !(0xfff << 32) | (nh as u64 & 0xfff) << 32 };
                    } else if self.violates(ea >> 1) { d.ind.put(DS, true); }
                    else { self.put_half(ea, nh); }
                }
                d.ind = index_ind(d.ind, &x);
                return;
            }
            13 => {
                // LVE (pp.28-29): follows LVEs; the machine gives up after a
                // millisecond with USA.  No time here: 1000 links instead.
                let (mut h, mut links) = (h, 0);
                // Each level is a data fetch (p.32 item 2); stopped by DF at
                // any of them, the index and its indicators stay (p.33).
                if self.df_level(ea >> 1, &mut d.ind) { return; }
                while !is_full(h) && h >> 4 & 0x1f == 0b11011 {
                    links += 1;
                    if links > 1000 { d.ind.put(USA, true); break; }
                    ea = self.ea19(h >> 13, h as u8 & 15);
                    if self.no_word(ea >> 1, &mut d.ind) || self.df_level(ea >> 1, &mut d.ind) { return; }
                    h = self.half(ea);
                }
                let a = if is_full(h) { h >> 8 } else if h >> 4 & 3 == 2 { h >> 14 << 6 } else { h >> 13 << 5 };
                let (v, s) = self.ea24s(a, h as u8 & 15);
                n.val = v;
                n.neg = s;
            }
            _ => {
                // RNX (pp.29-30): the refill field of X0 holds the old name.
                let old = self.ix(0).refill;
                let new = ea >> 1;
                if old < 32 || new < 32 { d.ind.put(AD, true); return; }
                if self.violates(old) { d.ind.put(AD, true); d.ind.put(DS, true); return; }
                if self.violates(new) { d.ind.put(AD, true); d.ind.put(DF, true); return; }
                n = if new == old { x } else { Ix::unpack(self.read(new)) };
                self.wr.push((old, x.pack()));
                if j != 0 {
                    let x0 = Ix { refill: new, ..self.ix(0) };
                    self.wr.push((16, x0.pack()));
                }
            }
        }
        d.ind = index_ind(d.ind, &n);
        d.ix = Some((j, n));
    }

    /// Immediate index arithmetic (pp.23-27).
    fn imm_index(&mut self, imm: u32, j: u8, code: u8, d: &mut Done) {
        let x = self.ix(j);
        let (v24, c18) = (imm << 5, imm >> 1);
        let mut n = x;
        match code {
            0b0001 | 0b1001 => { n.val = v24; n.neg = code >> 3 == 1; }
            0b0010 => n.count = c18,
            0b0011 => n.refill = c18,
            0b0000 => n.count = n.count + c18 & A18,
            0b1000 => n.count = n.count.wrapping_sub(c18) & A18,
            0b0100 | 0b1100 => { let r = cmp_val(&x, v24, code >> 3 == 1); index_cmp(&mut d.ind, &x, r); return; }
            0b1010 => { index_cmp(&mut d.ind, &x, x.count.cmp(&c18) as i32); return; }
            0b1011 => {
                // LVS (p.27): the sum of the values the address bits select.
                (n.val, n.neg) = (0, false);
                let mut s = Sm::default();
                for k in 0..16 {
                    if imm >> (18 - k) & 1 == 1 {
                        let y = self.ix(k as u8);
                        s = vfl::sm_add(s, Sm { sign: y.neg, mag: y.val as u128 }).0;
                    }
                }
                n.val = s.mag as u32 & A24;
                n.neg = s.sign;
            }
            _ => {
                // V+-I, V+-IC, V+-ICR
                n.add(v24, code >> 3 == 1);
                if code & 7 != 5 { n.step_count(); }
                if code & 7 == 7 && n.count == 0 {
                    if self.df(n.refill, &mut d.ind) { return; }
                    d.ind = index_ind(d.ind, &n);
                    d.ix = Some((j, Ix::unpack(self.read(n.refill))));
                    return;
                }
            }
        }
        d.ind = index_ind(d.ind, &n);
        d.ix = Some((j, n));
    }

    // ---- Variable field length -----------------------------------------
    fn acc(&self) -> Sm { Sm { sign: self.r[10] >> 59 & 1 == 1, mag: (self.r[8] as u128) << 64 | self.r[9] as u128 } }
    /// `flags` None leaves the accumulator's data flags alone.
    fn set_acc(&mut self, v: Sm, flags: Option<u8>) {
        self.wr.push((8, (v.mag >> 64) as u64));
        self.wr.push((9, v.mag as u64));
        self.set_sb(v.sign, flags);
    }
    fn set_sb(&mut self, sign: bool, flags: Option<u8>) {
        let sb = self.r[10];
        let f = flags.map_or(sb >> 56 & 7, |f| f as u64);
        self.wr.push((10, sb >> 60 << 60 | (sign as u64) << 59 | f << 56));
    }

    /// The second half's I field modifies length, byte size and offset (p.21).
    fn second_index(&self, mut a: VflAddr) -> VflAddr {
        if a.i2 != 0 {
            let x = self.ix(a.i2);
            let f = (a.length as u32) << 10 | (a.bs as u32) << 7 | a.offset as u32;
            let m = x.val >> 5 & 0xffff;
            let r = if x.neg { f.wrapping_sub(m) } else { f + m };
            a.length = (r >> 10) as u8 & 63;
            a.bs = (r >> 7) as u8 & 7;
            a.offset = r as u8 & 127;
        }
        a
    }

    fn field(&self, ea: u32, len: u32) -> u64 {
        let w = (self.read(ea >> 6) as u128) << 64 | self.read((ea >> 6) + 1 & A18) as u128;
        (w >> (128 - (ea & 63) - len) & vfl::mask(len)) as u64
    }

    /// Store a field; false, and nothing stored, on a protected word (DS).
    fn put_field(&mut self, ea: u32, len: u32, v: u64) -> bool {
        let (w0, off) = (ea >> 6, ea & 63);
        let w1 = w0 + 1 & A18;
        let cross = off + len > 64;
        if self.violates(w0) || cross && self.violates(w1) { return false; }
        let sh = 128 - off - len;
        let m = vfl::mask(len) << sh;
        let old = (self.read(w0) as u128) << 64 | self.read(w1) as u128;
        let new = old & !m | (v as u128) << sh & m;
        self.wr.push((w0, (new >> 64) as u64));
        if cross { self.wr.push((w1, new as u64)); }
        true
    }

    /// Everything the VFL and connective operations share: the operand
    /// address, progressive indexing (p.22) and the fetch exceptions.
    /// None: the operation is suppressed.
    fn vfl_setup(&mut self, a0: VflAddr, uses_storage: bool, fetch: bool, d: &mut Done) -> Option<Vf> {
        let a = self.second_index(a0);
        let prog = a.p != 0 && a.p != 4;
        if prog && a.i1 == 0 { d.ind.put(OP, true); return None; }
        let len = if a.length == 0 { 64 } else { a.length as u32 };
        let b = if a.bs == 0 { 8 } else { a.bs as u32 };
        let mut x = self.ix(a.i1);
        let ea = if prog { x.val } else { self.ea24(a.addr, a.i1) };
        let imm = a.p == 4;
        let mut supp = false;
        if fetch && !imm {
            supp = self.df(ea >> 6, &mut d.ind);
            if (ea & 63) + len > 64 { supp |= self.df((ea >> 6) + 1 & A18, &mut d.ind); }
        }
        let ad = !imm && uses_storage && ea >> 6 >= WORDS;
        d.ind.on(AD, ad);
        if supp || ad { return None; }
        let (mut px, mut refill) = (None, None);
        if prog {
            // P = 1/5 V+-I, 2/6 V+-IC, 3/7 V+-ICR, on the operand's address.
            let (sub, low) = (a.p >= 5, a.p & 3);
            x.add(a.addr, sub);
            if low != 1 { x.step_count(); }
            if low == 3 && x.count == 0 { refill = Some(self.read(x.refill)); }
            px = Some(x);
        }
        Some(Vf { a, ea, len, b, imm, off: a.offset as u32, px, refill })
    }
    /// The progressive half of a completed operation.
    fn vfl_index(&mut self, v: &Vf, d: &mut Done) {
        if let Some(x) = v.px {
            // An exception here suppresses the indexing portion only
            // (p.22, p.53 item 3).
            if v.refill.is_some() && self.df(x.refill, &mut d.ind)
                && self.differs("DF, masked on, at a progressive index's refill suppresses the indexing (p.53); the model makes it") { return; }
            d.ind = index_ind(d.ind, &x);
            d.ix = Some((v.a.i1, v.refill.map_or(x, Ix::unpack)));
        }
    }

    fn vfl_int(&mut self, a: VflAddr, uns: bool, inv: bool, dec: bool, code: u8, d: &mut Done) {
        let store = matches!(code, 0b001101 | 0b101101 | 0b001001 | 0b101001 | 0b101011);
        let none = matches!(code, 0b011011 | 0b111011);
        let Some(v) = self.vfl_setup(a, !none, !store && !none, d) else { return };
        let (ea, len, b, off) = (v.ea, v.len, v.b, v.off);
        if store && v.imm { d.ind.put(OP, true); return; }
        let raw = if none { 0 } else if v.imm { vfl::immediate(ea, len) } else { self.field(ea, len) };
        let fl = if v.imm { 0 } else { vfl::flags(raw, b, uns) };
        let nb = vfl::num_bits(len, b, uns);
        // A decimal offset is a whole digit (p.57).
        let od = off & !3;
        let acc = self.acc();
        let sm = vfl::field_sm(raw, b, uns, inv && !store);
        let ind = &mut d.ind;
        if !store && !none { put_flags(ind, fl); }
        match code {
            // L, LWF (pp.61-62)
            0b000101 | 0b100101 => {
                let (m, hi, o) = if dec { let (m, h) = vfl::compact(sm.mag as u64, b); (m, h, od) } else { (sm.mag, false, off) };
                let mut r = Sm { sign: sm.sign, mag: m << o };
                // A decimal load is an add to zero, so a byte that is not a
                // digit is assimilated: 1111 becomes 0101 and a carry
                // (C22-6578 p.15, Problem 2.3 Method 4, comment (b)).
                if dec { r.mag = vfl::dec_add(Sm { sign: r.sign, mag: 0 }, r).0.mag; }
                ind.put(MOP, false);
                result(ind, r);
                ind.on(PF, hi || o != 0 && m >> (128 - o) != 0);
                self.set_acc(r, Some(if code >> 5 == 1 { fl } else { 0 }));
            }
            // +, +MG (pp.60-61)
            0b000001 | 0b100001 => {
                let mg = code >> 5 == 1;
                let (m, hi, o) = if dec { let (m, h) = vfl::compact(sm.mag as u64, b); (m, h, od) } else { (sm.mag, false, off) };
                let x = Sm { sign: sm.sign, mag: m << o };
                let ua = Sm { sign: acc.sign && !mg, mag: acc.mag };
                let (mut s, lc) = if dec { vfl::dec_add(ua, x) } else { vfl::sm_add(ua, x) };
                if mg { s = Sm { sign: acc.sign, mag: if s.sign { 0 } else { s.mag } }; }
                ind.put(MOP, false);
                result(ind, s);
                ind.on(LC, lc);
                ind.on(PF, hi || o != 0 && m >> (128 - o) != 0);
                self.set_acc(s, None);
            }
            // K KE KR, KF KFE KFR (pp.65-67)
            0b010001 | 0b110001 | 0b010011 | 0b110011 | 0b010101 | 0b110101 => {
                let field = code >> 5 == 1;
                let (o, m) = if dec { (od, vfl::digit_mask(vfl::digit_count(nb, b))) } else { (off, vfl::mask(nb)) };
                let x = Sm { sign: acc.sign && !field, mag: acc.mag >> o & if field { m } else { vfl::ALL } };
                let c = if dec {
                    let (m, hi) = vfl::compact(sm.mag as u64, b);
                    if hi { if sm.sign { 1 } else { -1 } } else { vfl::compare(x, Sm { sign: sm.sign, mag: m }) }
                } else { vfl::compare(x, sm) };
                ind.put(MOP, false);
                match code & 0x1f {
                    0b10011 if !ind.get(AE) => {}
                    0b10101 => if ind.get(AH) && c < 0 { ind.put(AE, true); ind.put(AH, false); },
                    _ => { ind.put(AL, c < 0); ind.put(AE, c == 0); ind.put(AH, c > 0); }
                }
            }
            // ST, SRD (pp.63-64)
            0b001101 | 0b101101 => {
                let round = code >> 5 == 1;
                let sign = acc.sign ^ inv;
                let sb = vfl::store_sign_byte(self.r[10], b);
                let (field, seen, above, above0);
                if dec {
                    let round = round && od != 0;
                    let plain = acc.mag >> od;
                    let (r, c) = if round {
                        vfl::dec_add(Sm { sign: false, mag: acc.mag }, Sm { sign: false, mag: 5 << (od - 4) })
                    } else { (Sm { sign: false, mag: acc.mag }, false) };
                    let r = r.mag >> od;
                    let zone = self.r[10] >> 56;
                    let dig = vfl::spread(r, b, |_, j| zone >> j & 1 == 1);
                    let hi = !vfl::digit_mask(vfl::digit_count(nb, b));
                    above0 = plain & hi;
                    above = if c { vfl::ALL } else { r & hi };
                    field = vfl::to_field(sign, dig as u128, b, uns, sb);
                    seen = (dig & vfl::numeric_mask(b)) as u128 & vfl::mask(nb);
                    // PF asks about each digit whose byte lies past the field.
                    let pf = (0..32).any(|k| k * b >= nb && plain >> (4 * k) & 15 != 0);
                    if !self.put_field(ea, len, field) { ind.put(DS, true); return; }
                    ind.on(PF, pf);
                    ind.on(LC, round && above != above0);
                } else {
                    let (mut s, mut c) = (acc.mag, false);
                    if round && off != 0 { (s, c) = s.overflowing_add(1 << (off - 1)); }
                    let r = (if off == 0 { s } else { s >> off }) | if c { 1 << (128 - off) } else { 0 };
                    let plain = acc.mag >> off;
                    above = r & !vfl::mask(nb);
                    above0 = plain & !vfl::mask(nb);
                    field = vfl::to_field(sign, r, b, uns, sb);
                    seen = r & vfl::mask(nb);
                    if !self.put_field(ea, len, field) { ind.put(DS, true); return; }
                    ind.on(PF, above0 != 0);
                    ind.on(LC, above != above0);
                }
                result(ind, Sm { sign, mag: seen });
                ind.put(MOP, true);
            }
            // M+, M+MG, M+1 (pp.62-63)
            0b001001 | 0b101001 | 0b101011 => {
                let (one, mg) = (code == 0b101011, code == 0b101001);
                let o = if dec { od } else { off };
                let m = if dec { vfl::digit_mask(vfl::digit_count(nb, b)) } else { vfl::mask(nb) };
                let full = if one { 1 } else { acc.mag >> o };
                let x = Sm { sign: inv ^ (acc.sign && !one && !mg), mag: full & m };
                let y = if dec { Sm { sign: sm.sign, mag: vfl::compact(sm.mag as u64, b).0 } } else { sm };
                let (s, c) = if dec { vfl::dec_add(y, x) } else { vfl::sm_add(y, x) };
                let carry = y.sign == x.sign && (c || s.mag & !m != 0);
                let mut r = Sm { sign: s.sign, mag: s.mag & m };
                if mg { r = Sm { sign: y.sign, mag: if s.sign == y.sign { r.mag } else { 0 } }; }
                // Decimal: the zones of the stored field stay (p.61).
                let num = if dec {
                    let old = if uns { raw } else { raw >> b };
                    vfl::spread(r.mag, b, |i, _| old >> i & 1 == 1) as u128
                } else { r.mag };
                let f = vfl::to_field(r.sign, num, b, uns, raw);
                if !self.put_field(ea, len, f) { ind.put(DS, true); return; }
                put_flags(ind, fl);
                ind.put(MOP, true);
                result(ind, r);
                ind.on(LC, carry || uns && r.sign);
                ind.on(PF, !one && full & !m != 0);
            }
            // LTRS, and the decimal *, *+ and / that are really it (p.74)
            0b111101 | 0b011001 | 0b111001 | 0b011101 if code == 0b111101 || dec => {
                let (m, hi) = if dec { vfl::compact(sm.mag as u64, b) } else { (sm.mag, false) };
                let t = Sm { sign: sm.sign, mag: m & vfl::mask(60) };
                self.wr.push((15, (t.mag as u64) << 4 | (t.sign as u64) << 3));
                let op: u8 = match code { 0b011001 => 0, 0b011101 => 1, 0b111001 => 2, _ => 3 };
                self.lzc = Some(op << 5);
                self.aoc = Some(v.a.offset);
                ind.put(MOP, false);
                ind.on(PF, hi || m >> 60 != 0);
                ind.put(if dec { DTR } else { BTR }, true);
                result(ind, t);
            }
            // * (pp.67-68): the 96-bit product at offset 20
            0b011001 => {
                let x = acc.mag >> off;
                ind.put(MOP, false);
                ind.on(PF, x >> 48 != 0 || sm.mag >> 48 != 0);
                let r = Sm { sign: acc.sign ^ sm.sign, mag: (x & vfl::mask(48)) * (sm.mag & vfl::mask(48)) << 20 };
                result(ind, r);
                self.set_acc(r, None);
            }
            // LFT (p.68)
            0b001011 => {
                let (m, hi) = if dec { vfl::compact(sm.mag as u64, b) } else { (sm.mag, false) };
                ind.on(PF, hi || m >> 60 != 0);
                let t = Sm { sign: sm.sign, mag: m & vfl::mask(60) };
                self.wr.push((14, (t.mag as u64) << 4 | (t.sign as u64) << 3));
                ind.put(MOP, false);
                result(ind, t);
            }
            // *+ (p.69): factor times operand, at the offset
            0b111001 => {
                let ft = self.r[14];
                let mc = (ft >> 4) as u128;
                let p = (mc & vfl::mask(48)) * (sm.mag & vfl::mask(48));
                let (s, lc) = vfl::sm_add(acc, Sm { sign: (ft >> 3 & 1 == 1) ^ sm.sign, mag: p << off });
                ind.put(MOP, false);
                result(ind, s);
                ind.on(LC, lc);
                ind.on(PF, mc >> 48 != 0 || sm.mag >> 48 != 0 || off != 0 && p >> (128 - off) != 0);
                self.set_acc(s, None);
            }
            // / (p.70)
            0b011101 => {
                let x = acc.mag >> off;
                let y = sm.mag & vfl::mask(48);
                ind.put(MOP, false);
                ind.on(PF, x >> 96 != 0 || sm.mag >> 48 != 0);
                if y == 0 { ind.put(ZD, true); } else {
                    let x = x & vfl::mask(96);
                    let q = Sm { sign: acc.sign ^ sm.sign, mag: x / y << off };
                    self.set_acc(q, None);
                    self.wr.push((13, ((x % y) as u64) << 4 | (acc.sign as u64) << 3));
                    result(ind, q);
                }
            }
            // LCV, LTRCV (pp.72-73).  Radix "binary" converts to decimal.
            0b000011 | 0b100011 => {
                let num = (sm.mag & vfl::mask(nb)) as u64;
                let (dg, nd) = if dec { (vfl::compact(num, b).0 & vfl::mask(64), vfl::digit_count(nb, b).min(16)) }
                    else { (vfl::to_dec(num as u128) & vfl::mask(96), 0) };
                let (r, nd) = if dec { (vfl::to_bin(dg), nd) } else { (dg, vfl::sig_digits(dg)) };
                ind.put(MOP, false);
                if code >> 5 == 0 {
                    let s = Sm { sign: sm.sign, mag: r << off };
                    ind.on(PF, if dec { nd > 15 || off != 0 && r >> (128 - off) != 0 } else { nd * 4 + off > 128 });
                    result(ind, s);
                    self.set_acc(s, Some(0));
                } else {
                    let t = Sm { sign: sm.sign, mag: r & vfl::mask(if dec { 48 } else { 60 }) };
                    self.wr.push((15, (t.mag as u64) << 4 | (t.sign as u64) << 3));
                    ind.on(PF, nd > 15 || dec && r >> 48 != 0);
                    result(ind, t);
                }
            }
            // CV, DCV (pp.73-74): the accumulator, no storage operand
            _ => {
                let sign = (acc.sign && !uns) ^ inv;
                let dbl = code >> 5 == 1;
                let (r, pf);
                if !dec {
                    let x = if dbl { acc.mag >> 20 & vfl::mask(96) } else { acc.mag >> 68 & vfl::mask(48) };
                    let full = vfl::to_dec(x);
                    let dg = full & vfl::mask(96);
                    r = dg << off;
                    pf = dbl && full >> 96 != 0 || vfl::sig_digits(dg) * 4 + off > 128;
                } else {
                    let x = vfl::to_bin(acc.mag >> off & if dbl { vfl::ALL } else { vfl::mask(60) });
                    let w = if dbl { 96 } else { 48 };
                    r = (x & vfl::mask(w)) << if dbl { 20 } else { 68 };
                    pf = x >> w != 0;
                }
                let s = Sm { sign, mag: r };
                ind.on(PF, pf);
                ind.put(MOP, false);
                result(ind, s);
                self.set_acc(s, None);
            }
        }
        self.vfl_index(&v, d);
    }

    /// C, CM, CT (pp.75-77).
    fn connective(&mut self, a: VflAddr, conn: u8, k: ConnKind, d: &mut Done) {
        let to_mem = k == ConnKind::CM;
        if to_mem && a.p == 4 { d.ind.put(OP, true); return; }
        let Some(v) = self.vfl_setup(a, true, !to_mem, d) else { return };
        let raw = if v.imm { vfl::immediate(v.ea, v.len) } else { self.field(v.ea, v.len) };
        let acc = self.acc();
        let (m, mask) = vfl::conn_expand(raw, v.len, v.b);
        let r = vfl::connect(conn, m, acc.mag >> v.off & mask) & mask;
        let (zero, val, width);
        if to_mem {
            let f = vfl::conn_contract(r, v.len, v.b);
            if !self.put_field(v.ea, v.len, f) { d.ind.put(DS, true); return; }
            (zero, val, width) = (f == 0, f as u128, v.len);
        } else {
            if k == ConnKind::C {
                self.set_acc(Sm { sign: acc.sign, mag: acc.mag & !(mask << v.off) | r << v.off }, None);
            }
            (zero, val, width) = (r == 0, r, 128 - mask.leading_zeros());
        }
        // The counts are over the result's own width (pp.75-76).
        self.lzc = Some((width - (128 - val.leading_zeros())) as u8 & 127);
        self.aoc = Some(val.count_ones() as u8 & 127);
        d.ind.put(MOP, to_mem);
        d.ind.put(RLZ, false);
        d.ind.put(RN, false);
        d.ind.put(RGZ, !zero);
        d.ind.put(RZ, zero);
        self.vfl_index(&v, d);
    }

    // ---- Floating point ------------------------------------------------
    /// An FP store into word 8 puts bits 60-63 in the sign byte register.
    fn fp_store(&mut self, ea: u32, v: u64) {
        if ea == 8 {
            self.wr.push((8, v & !15 | self.r[8] & 15));
            self.wr.push((10, self.r[10] & !(15 << 56) | (v & 15) << 56));
        } else { self.wr.push((ea, v)); }
    }
    fn acc96(&mut self, n: &fp::Num) {
        self.wr.push((8, n.acc_left()));
        self.wr.push((9, n.acc_right(self.r[9])));
        self.set_sb(n.sign, None);
    }
    fn acc48(&mut self, n: &fp::Num, flags: Option<u8>) {
        self.wr.push((8, n.head() | n.f48() << 4 | self.r[8] & 15));
        self.set_sb(n.sign, flags);
    }

    /// A sum or product, after asking which side a difference goes to.
    fn sum(&mut self, mut r: fp::Res) -> fp::Res {
        if let Some(x) = r.differ {
            if self.differs(x.what) { r.n = x.n; r.ls = x.ls; r.psh = x.psh; r.gen = x.gen; }
        }
        r
    }

    fn fp_op(&mut self, addr: u32, unnorm: bool, abs: bool, neg: bool, code: u8, idx: u8, d: &mut Done) {
        use fp::*;
        let ea = self.ea18(addr, idx);
        let ind = &mut d.ind;
        let imm = matches!(code, SHF | E_PLUS_I);
        if ea >= WORDS && !imm { ind.put(AD, true); return; }
        let norm = !unnorm;
        let noisy = ind.get(NM);
        let to_mem = matches!(code, M_PLUS | M_PLUS_MG | ST | SRT | SRD | SLO);
        if !to_mem && !imm && self.df(ea, ind) { return; }
        let ds = to_mem && self.violates(ea);
        let (l, r9, sb) = (self.r[8], self.r[9], self.r[10]);
        let a48 = Num::from_acc48(l, sb);
        let a96 = Num::from_acc(l, r9, sb);
        let mut o0 = Num::default();
        if !no_fetch(code) {
            let mut w = self.read(ea);
            if ea == 8 { w = w & !15 | sb >> 56 & 15; }
            o0 = Num::from_word(w);
            put_flags(ind, o0.flags);
        }
        let op = o0.mods(abs, neg);
        let mut store = None;
        let mut res = Res::default();
        ind.put(MOP, to_mem);
        match code {
            // STORE, LOAD, LOAD WITH FLAG, LOAD FACTOR, LOAD DOUBLE (pp.94-97)
            ST | L | LWF | LFT | DL | DLWF => {
                let mut n = if code == ST { a48.mods(abs, neg) } else { op };
                if !matches!(code, ST | LWF | DLWF) { n.flags = 0; }
                if norm && !n.ef && n.frac != 0 {
                    res.gen = n.normalize(if matches!(code, DL | DLWF) { 96 } else { 48 }, noisy);
                }
                res.prop = !res.gen && n.ef;
                res.n = n;
                match code {
                    ST => store = Some(n.to_word()),
                    LFT => { let mut m = n; m.flags = 0; self.wr.push((14, m.to_word())); }
                    DL | DLWF => {
                        self.wr.push((8, n.acc_left()));
                        self.wr.push((9, n.acc_right(r9)));
                        self.set_sb(n.sign, Some(n.flags));
                    }
                    _ => self.acc48(&n, Some(n.flags)),
                }
                // The result indicators ask about the high-order fraction.
                res.n.frac = n.frac >> 48 << 48;
            }
            SRT => {
                let (mut n, ir, gen, prop) = sqrt(a48, abs, neg, norm);
                // A minus zero exponent stays minus (IBM's random root test,
                // jb_af1c PDF pp.281-282).  SRT(N)'s is not decided.
                if unnorm && !a48.ef && a48.es && a48.exp() == 0 { n.es = true; }
                n.flags = (sb >> 56) as u8 & 7;
                store = Some(n.to_word());
                ind.on(IR, ir);
                res = Res { n, gen, prop, ..res };
            }
            SRD | SLO => {
                let mut n = a96;
                n.sign = a48.mods(abs, neg).sign;
                if code == SRD {
                    // STORE ROUNDED (p.96): a one is added at bit 60.
                    let s = a96.frac + (1 << 47);
                    let ovf = s >> 96 != 0;
                    n.frac = (s & M96) >> 48 << 48;
                    if n.ef { res.lc = ovf && !norm; }
                    else if ovf {
                        if norm { n.frac = (s >> 1) >> 48 << 48; res.gen = bump(&mut n, 1); } else { res.lc = true; }
                    } else if norm && n.frac != 0 { res.gen = n.normalize(96, false); }
                } else {
                    // STORE LOW ORDER (p.97): exponent less 48.
                    n.frac = a96.frac << 80 >> 32;
                    if !n.ef {
                        res.gen = bump(&mut n, -48);
                        if norm && n.frac != 0 { n = Num { frac: n.frac, sign: n.sign, flags: n.flags, ..a96 };
                            let nz = (n.frac << 32).leading_zeros() as i32;
                            n.normalize(48, noisy);
                            n.take_exp(&a96);
                            res.gen = bump(&mut n, -48 - nz);
                        }
                    }
                }
                res.prop = a96.ef;
                res.n = n;
                store = Some(n.to_word());
            }
            SHF => {
                // SHIFT FRACTION (p.101): the count is the address's
                // exponent field; right when its sign is minus.
                let sh = (ea >> 7 & 0x7ff).min(96);
                let right = (ea >> 6 & 1 == 1 && !abs) ^ neg;
                let mut n = a96;
                if right { n.frac = if sh == 96 { 0 } else { n.frac >> sh }; } else {
                    res.lc = sh != 0 && n.frac >> (96 - sh) != 0;
                    n.frac = if sh == 96 { 0 } else { n.frac << sh & M96 };
                }
                self.acc96(&n);
                res.n = n;
                res.prop = n.ef;
            }
            E_PLUS | E_PLUS_I => {
                // ADD EXPONENT (p.102): the modifiers act on the exponent sign.
                let mut e = if code == E_PLUS { o0 } else {
                    Num { ef: ea >> 17 == 1, em: ea >> 7 & 0x3ff, es: ea >> 6 & 1 == 1, ..Num::default() }
                };
                let mut n = a96;
                if n.ef || e.ef { n.take_exp(&range_winner(&a96, &e)); res.prop = true; } else {
                    e.es = (e.es && !abs) ^ neg;
                    res.gen = bump(&mut n, e.exp());
                    if norm && n.frac != 0 && !n.xfn() { res.gen |= n.normalize(96, noisy); }
                }
                self.acc96(&n);
                res.n = n;
            }
            PLUS | PLUS_MG => {
                res = self.sum(add(a48, op, norm, noisy, code == PLUS_MG, false, 48));
                if code == PLUS_MG { res.n.sign = a48.sign; }
                self.acc48(&res.n, None);
            }
            D_PLUS | D_PLUS_MG | F_PLUS => {
                let mut b = op;
                if code == F_PLUS { b.take_exp(&a96); }
                res = self.sum(add(a96, b, norm, noisy, code == D_PLUS_MG, false, 96));
                if code == D_PLUS_MG { res.n.sign = a96.sign; }
                self.acc96(&res.n);
            }
            M_PLUS | M_PLUS_MG => {
                // p.89: absolute acts on the storage operand, negative on
                // the accumulator's.
                let mg = code == M_PLUS_MG;
                let mut a = a48;
                a.sign = (a.sign && !mg) ^ neg;
                let mut b = o0;
                b.sign &= !abs;
                res = self.sum(add(b, a, norm, noisy, mg, true, 48));
                res.n.flags = o0.flags;
                if mg { res.n.sign = o0.sign; }
                store = Some(res.n.to_word());
            }
            K | KMG | KR | KMGR => {
                let c = compare(a48, op, matches!(code, KMG | KMGR), norm, noisy);
                let apart = !a48.ef && !op.ef && (a48.exp() - op.exp()).abs() > 48;
                let xfn = a48.xfn() && !op.ef || op.xfn() && !a48.ef;       // p.91: "as in ADD"
                ind.on(PSH, apart || xfn && self.differs(PSH_XFN));
                if matches!(code, K | KMG) { ind.put(AL, c < 0); ind.put(AE, c == 0); ind.put(AH, c > 0); }
                // COMPARE FOR RANGE after a COMPARE that left AH on: AE says
                // low, and low turns AH off (pp.91-92; IBM's F202G7).
                else if ind.get(AH) { ind.put(AE, c < 0); ind.put(AH, c >= 0); }
                return;
            }
            STAR | D_STAR => {
                res = self.sum(mul(a48, op, norm, noisy, if code == STAR { 48 } else { 96 }));
                if code == STAR { self.acc48(&res.n, None); } else { self.acc96(&res.n); }
            }
            STAR_PLUS => {
                // MULTIPLY AND ADD (p.97): an unnormalized double product.
                let m = mul(op, Num::from_word(self.r[14]), false, false, 96);
                res = self.sum(add(a96, m.n, norm, noisy, false, false, 96));
                res.zm = res.n.frac == 0 && res.n.exp_full() > -1024;
                self.acc96(&res.n);
            }
            SLASH | R_SLASH | D_SLASH => {
                let dbl = code == D_SLASH;
                let (x, y) = match code { SLASH => (a48, op), R_SLASH => (op, a48), _ => (a96, op) };
                let mut q = div(x, y, norm, noisy, dbl);
                if let Some((n, ru)) = q.rem_page { if self.differs(REM_NORM) { q.rem = n; q.ru = ru; } }
                if q.zd { ind.put(ZD, true); return; }
                if dbl {
                    self.wr.push((8, q.n.head() | q.n.f48() << 4 | (q.q49 as u64) << 3));
                    self.wr.push((9, r9 & 0xfffff));
                    self.set_sb(q.n.sign, None);
                    self.wr.push((13, q.rem.to_word()));
                    ind.on(LC, q.lc);
                    ind.on(RU, q.ru);
                } else { self.acc48(&q.n, None); }
                self.lzc = Some(q.lzc);
                ind.on(PF, q.pf);
                res = Res { n: q.n, gen: q.gen, prop: q.prop, ..res };
                res.n.frac |= q.q49 as u128;
            }
            _ => unreachable!(),
        }
        if let Some(w) = store {
            if ds { ind.put(DS, true); } else { self.fp_store(ea, w); }
        }
        let z = res.n.frac == 0;
        ind.put(RLZ, !z && res.n.sign);
        ind.put(RZ, z);
        ind.put(RGZ, !z && !res.n.sign);
        ind.put(RN, res.n.sign);
        ind.on(LC, res.lc);
        ind.on(LS, res.ls);
        ind.on(PSH, res.psh);
        if let Some(n) = range_ind(&res.n, res.gen, res.prop) { ind.put(n, true); }
        // ZM is cleared by every operation but STORE (the model's rule).
        if code != ST { ind.put(ZM, res.zm); }
    }
}

fn bump(n: &mut fp::Num, by: i32) -> bool {
    let e = n.exp() + by;
    let m = e.unsigned_abs();
    n.ef = m > 1023;
    n.em = m & 0x3ff;
    n.es = e < 0;
    n.ef
}

struct Vf {
    a: VflAddr, ea: u32, len: u32, b: u32, imm: bool, off: u32,
    px: Option<Ix>, refill: Option<u64>,
}

fn put_flags(i: &mut Ind, f: u8) { for k in 0..3 { i.put(TF + k, f >> (2 - k) & 1 == 1); } }

fn result(i: &mut Ind, v: Sm) {
    let z = v.mag == 0;
    i.put(RLZ, v.sign && !z);
    i.put(RZ, z);
    i.put(RGZ, !v.sign && !z);
    i.put(RN, v.sign);
}

fn index_ind(mut i: Ind, x: &Ix) -> Ind {
    i.put(XF, x.flag);
    i.put(XCZ, x.count == 0);
    i.put(XVLZ, x.neg && x.val != 0);
    i.put(XVLZ + 1, x.val == 0);
    i.put(XVLZ + 2, !x.neg && x.val != 0);
    i
}
fn index_cmp(i: &mut Ind, x: &Ix, c: i32) {
    i.put(XF, x.flag);
    for (k, v) in [(0, c < 0), (1, c == 0), (2, c > 0)] { i.put(XL + k, v); }
}
fn cmp_val(x: &Ix, v: u32, neg: bool) -> i32 {
    vfl::compare(Sm { sign: x.neg, mag: x.val as u128 }, Sm { sign: neg, mag: v as u128 })
}
