//! Floating-point arithmetic: pure functions on operands.
//!
//! PORTED from bsv/StretchFP.bsv, whose header cites the Reference Manual
//! (22-6530-2, printed pages; PDF page = printed + 3) rule by rule.  The
//! page references below are the ones that file gives.  See README.md for
//! which of them were re-read for this emulator.

pub const PLUS: u8 = 0b0000010;
pub const L: u8 = 0b0000110;
pub const M_PLUS: u8 = 0b0001010;
pub const ST: u8 = 0b0001110;
pub const K: u8 = 0b0010010;
pub const KR: u8 = 0b0010110;
pub const STAR: u8 = 0b0011010;
pub const SLASH: u8 = 0b0011110;
pub const PLUS_MG: u8 = 0b0100010;
pub const LWF: u8 = 0b0100110;
pub const M_PLUS_MG: u8 = 0b0101010;
pub const SRD: u8 = 0b0101110;
pub const KMG: u8 = 0b0110010;
pub const KMGR: u8 = 0b0110110;
pub const STAR_PLUS: u8 = 0b0111010;
pub const R_SLASH: u8 = 0b0111110;
pub const D_PLUS: u8 = 0b1000010;
pub const DL: u8 = 0b1000110;
pub const LFT: u8 = 0b1001010;
pub const SLO: u8 = 0b1001110;
pub const F_PLUS: u8 = 0b1010010;
pub const E_PLUS: u8 = 0b1010110;
pub const D_STAR: u8 = 0b1011010;
pub const D_SLASH: u8 = 0b1011110;
pub const D_PLUS_MG: u8 = 0b1100010;
pub const DLWF: u8 = 0b1100110;
pub const SRT: u8 = 0b1101110;
pub const SHF: u8 = 0b1110010;
pub const E_PLUS_I: u8 = 0b1110110;

const NAMES: [(u8, &str); 29] = [(PLUS, "+"), (L, "L"), (M_PLUS, "M+"), (ST, "ST"), (K, "K"),
    (KR, "KR"), (STAR, "*"), (SLASH, "/"), (PLUS_MG, "+MG"), (LWF, "LWF"),
    (M_PLUS_MG, "M+MG"), (SRD, "SRD"), (KMG, "KMG"), (KMGR, "KMGR"), (STAR_PLUS, "*+"),
    (R_SLASH, "R/"), (D_PLUS, "D+"), (DL, "DL"), (LFT, "LFT"), (SLO, "SLO"),
    (F_PLUS, "F+"), (E_PLUS, "E+"), (D_STAR, "D*"), (D_SLASH, "D/"),
    (D_PLUS_MG, "D+MG"), (DLWF, "DLWF"), (SRT, "SRT"), (SHF, "SHF"), (E_PLUS_I, "E+I")];
pub fn valid(c: u8) -> bool { NAMES.iter().any(|x| x.0 == c) }
pub fn name(c: u8) -> &'static str { NAMES.iter().find(|x| x.0 == c).map_or("?", |x| x.1) }
/// Store-type operations and the two whose address is an immediate: no fetch.
pub fn no_fetch(c: u8) -> bool { matches!(c, ST | SRT | SRD | SLO | SHF | E_PLUS_I) }

pub const M48: u64 = (1 << 48) - 1;
pub const M96: u128 = (1 << 96) - 1;

/// A number with a 96-bit fraction.  A single-precision number keeps its 48
/// bits in the HIGH half, which is where they stand in the accumulator.
#[derive(Clone, Copy, Debug, Default, PartialEq)]
pub struct Num {
    pub ef: bool,  // exponent flag
    pub em: u32,   // 10-bit exponent magnitude
    pub es: bool,  // exponent sign
    pub frac: u128,
    pub sign: bool,
    pub flags: u8, // T U V
}

impl Num {
    pub fn from_word(w: u64) -> Num {
        Num { ef: w >> 63 == 1, em: (w >> 53) as u32 & 0x3ff, es: w >> 52 & 1 == 1,
              frac: ((w >> 4 & M48) as u128) << 48, sign: w >> 3 & 1 == 1, flags: w as u8 & 7 }
    }
    pub fn head(&self) -> u64 { (self.ef as u64) << 63 | (self.em as u64) << 53 | (self.es as u64) << 52 }
    pub fn f48(&self) -> u64 { (self.frac >> 48) as u64 }
    pub fn to_word(&self) -> u64 {
        self.head() | self.f48() << 4 | (self.sign as u64) << 3 | self.flags as u64
    }
    /// The accumulator as a single-precision operand: word 8 and the sign
    /// byte register (p.82).
    pub fn from_acc48(l: u64, sb: u64) -> Num {
        let mut n = Num::from_word(l);
        n.sign = sb >> 59 & 1 == 1;
        n.flags = (sb >> 56) as u8 & 7;
        n
    }
    /// The accumulator as a 96-bit operand: bits 12-107 (pp.79-80).
    pub fn from_acc(l: u64, r: u64, sb: u64) -> Num {
        let mut n = Num::from_word(l);
        n.frac = ((l & ((1 << 52) - 1)) as u128) << 44 | (r >> 20) as u128;
        n.sign = sb >> 59 & 1 == 1;
        n.flags = (sb >> 56) as u8 & 7;
        n
    }
    pub fn acc_left(&self) -> u64 { self.head() | (self.frac >> 44) as u64 }
    pub fn acc_right(&self, old: u64) -> u64 { ((self.frac & ((1 << 44) - 1)) as u64) << 20 | old & 0xfffff }
    pub fn exp(&self) -> i32 { if self.es { -(self.em as i32) } else { self.em as i32 } }
    /// The exponent with the exponent flag as an eleventh magnitude bit.
    pub fn exp_full(&self) -> i32 {
        let m = self.em as i32 + if self.ef { 1024 } else { 0 };
        if self.es { -m } else { m }
    }
    pub fn xfp(&self) -> bool { self.ef && !self.es }
    pub fn xfn(&self) -> bool { self.ef && self.es }
    fn set_exp(&mut self, e: i32) -> bool {
        let m = e.unsigned_abs();
        self.ef = m > 1023;
        self.em = m & 0x3ff;
        self.es = e < 0;
        self.ef
    }
    pub fn take_exp(&mut self, o: &Num) { self.ef = o.ef; self.em = o.em; self.es = o.es; }
    /// Sign modifiers of an operand (pp.81-82).
    pub fn mods(mut self, abs: bool, neg: bool) -> Num {
        self.sign = (self.sign && !abs) ^ neg;
        self
    }
    /// Normalize the 96-bit fraction in place (unflagged, nonzero); returns
    /// whether an exponent flag was generated.  `width` is the fraction's
    /// length: noisy mode (p.87) shifts ones in at its right end.
    pub fn normalize(&mut self, width: u32, noisy: bool) -> bool {
        let full = self.frac << 32 >> 32;
        debug_assert!(full != 0);
        let nz = full.leading_zeros() - 32;
        let mut w = full << nz;
        if noisy { w |= ((1u128 << nz) - 1) << (96 - width); }
        self.frac = w & M96;
        let e = self.exp_full() - nz as i32;
        self.set_exp(e)
    }
}

#[derive(Clone, Copy, Debug, Default)]
pub struct Res {
    pub n: Num,
    pub lc: bool, pub ls: bool, pub psh: bool,
    pub gen: bool, pub prop: bool, pub zm: bool,
    /// A page and the Bluespec model give this case different results.
    pub differ: Option<Differ>,
}

/// A case where the page gives another result than the model: what to say,
/// and the page's result.
#[derive(Clone, Copy, Debug)]
pub struct Differ { pub what: &'static str, pub n: Num, pub ls: bool, pub psh: bool, pub gen: bool }

const LOW_HALF: &str = "a normalized single-precision sum whose high-order 48 bits and overflow bit are zero is an order-of-magnitude zero with LS (p.87); the model normalizes all 96 bits (docs/NEXT.md, UNSETTLED)";
const MEM_TIE: &str = "ADD TO MEMORY of two operands with the same flagged exponent gives the accumulator's (p.87, p.89; IBM's F204A9); the model gives the storage operand";
/// No page says it: IBM's random root test decides (docs/model_vs_manual.md 13).
pub const ROOT_MINUS_ZERO: &str = "STORE ROOT of a number whose exponent is minus zero keeps the minus (IBM's random root test); the model stores plus zero";
pub const PSH_XFN: &str = "PSH is on for an operand in the N range with one in the XFN range (p.87); the model leaves it off";
const MUL_UNDER: &str = "a product whose exponent sum underflows is not normalized (p.92); the model normalizes it";
pub const KR_HIGH: &str = "COMPARE FOR RANGE turns AH off and AE on when the accumulator is low, and else changes neither (pp.91-92); the model never turns AH off, and turns AE off when it is not low";
pub const REM_NORM: &str = "a normalized DIVIDE DOUBLE normalizes the remainder (p.100); the model does not";

/// Which exponent-flagged operand an addition returns (p.86-87).
fn add_flagged(a: &Num, b: &Num) -> Num {
    if (a.xfp() && b.xfp()) || (a.xfn() && b.xfn()) {
        if b.exp() > a.exp() { *b } else { *a }
    } else if a.xfp() || b.xfp() {
        if a.xfp() { *a } else { *b }
    } else if !a.ef { *a } else { *b }
}

/// ADD and its variants.  `width` 48 or 96: the length of the result
/// fraction.  `mag`: the forced-zero rule of the MAGNITUDE operations
/// (p.83, pp.88-89).  `acc_is_b`: ADD TO MEMORY, whose first operand is the
/// storage operand (p.89).
pub fn add(mut a: Num, b: Num, norm: bool, noisy: bool, mag: bool, acc_is_b: bool, width: u32) -> Res {
    let mut r = Res { n: a, ..Default::default() };
    if mag && !acc_is_b { a.sign = false; }
    let ok_sign = acc_is_b && a.sign;
    if a.ef || b.ef {
        let zeroed = |mut x: Num| {
            if mag && x.sign != ok_sign {
                x.frac = 0;
                x.sign = ok_sign;
                if acc_is_b { x.take_exp(&a); }
            }
            x
        };
        let mut x = zeroed(add_flagged(&a, &b));
        if !x.ef && norm {
            // A zero fraction leaves the exponent alone (fpNormalize96Wide).
            r.gen = if x.frac != 0 { x.normalize(96, noisy) } else { false };
            if width == 48 { x.frac = x.frac >> 48 << 48; }
        }
        r.prop = x.ef;
        r.n = x;
        if a.xfn() && !b.ef || b.xfn() && !a.ef {
            r.differ = Some(Differ { what: PSH_XFN, n: x, ls: r.ls, psh: true, gen: r.gen });
        }
        // A tie: both flagged alike, so both are of the same range.
        if acc_is_b && a.ef && b.ef && a.es == b.es && a.exp() == b.exp() && zeroed(b) != x {
            r.differ = Some(Differ { what: MEM_TIE, n: zeroed(b), ls: r.ls, psh: r.psh, gen: r.gen });
        }
        return r;
    }
    let diff = a.exp() - b.exp();
    let ad = diff.unsigned_abs();
    let a_big = diff >= 0;
    let (big, sml) = if a_big { (a, b) } else { (b, a) };
    let both_zero = a.frac == 0 && b.frac == 0;
    r.psh = ad > 48;
    if ad > 95 {
        r.n = big;
        r.ls = big.frac == 0 && !both_zero;
        return r;
    }
    // Noisy mode extends the operand with the larger exponent with ones; on
    // an exponent tie, the accumulator's (p.87, p.82).  A double-precision
    // operand has no extension to make.
    let ext: u128 = if norm && noisy && width == 48 { M48 as u128 } else { 0 };
    let ones_to_big = diff != 0 || !acc_is_b;
    let fb = big.frac | if ones_to_big { ext } else { 0 };
    let fs = (sml.frac | if ones_to_big { 0 } else { ext }) >> ad;
    let (mut sum, mut sign);
    if big.sign == sml.sign {
        sum = fb + fs;
        sign = big.sign;
    } else {
        sum = fb.abs_diff(fs);
        sign = if fb == fs { if diff == 0 && acc_is_b { b.sign } else { big.sign } }
               else if fb > fs { big.sign } else { sml.sign };
    }
    let mut forced = false;
    if mag && sum != 0 && sign != ok_sign {
        forced = true;
        sum = 0;
        sign = ok_sign;
    }
    let mut x = Num { sign, flags: a.flags, ..big };
    if sum == 0 {
        x.frac = 0;
        if width == 48 && forced && acc_is_b { x.take_exp(&a); }
    } else {
        if sum >> 96 != 0 {
            // The carry out: shifted back in when normalized (p.81), lost
            // (LC) when not.
            if norm { x.frac = sum >> 1; } else { r.lc = true; x.frac = sum & M96; }
            r.gen = x.set_exp(big.exp() + norm as i32);
        } else {
            x.frac = sum;
            r.gen = if norm { x.normalize(96, noisy) } else { x.set_exp(big.exp()) };
        }
        if width == 48 { x.frac = x.frac >> 48 << 48; }
    }
    r.ls = x.frac == 0 && !both_zero && !forced;
    r.n = x;
    if width == 48 && norm && sum != 0 && sum >> 48 == 0 {
        r.differ = Some(Differ { what: LOW_HALF, n: Num { frac: 0, sign, flags: a.flags, ..big },
            ls: true, psh: r.psh, gen: false });
    }
    r
}

/// COMPARE (pp.90-91): accumulator ? operand.
pub fn compare(mut a: Num, b: Num, mag: bool, norm: bool, noisy: bool) -> i32 {
    if mag { a.sign = false; }
    let (az, bz) = (a.frac == 0, b.frac == 0);
    if az && bz { return 0; }
    if a.sign != b.sign { return if a.sign { -1 } else { 1 }; }
    let rank = |x: &Num| if x.xfp() { 2 } else if !x.ef { 1 } else { 0 };
    let m = if a.ef || b.ef {
        (rank(&a) - rank(&b) as i32).signum()
    } else {
        let d = a.exp() - b.exp();
        if d.abs() > 48 { d.signum() } else {
            let ext = if norm && noisy { M48 as u128 } else { 0 };
            let mut fa = a.frac | if d >= 0 { ext } else { 0 };
            let mut fb = b.frac | if d >= 0 { 0 } else { ext };
            if d > 0 { fb >>= d } else { fa >>= -d }
            if fa.abs_diff(fb) >> 48 == 0 { 0 } else if fa > fb { 1 } else { -1 }
        }
    };
    if a.sign { -m } else { m }
}

/// The operand whose exponent an exponent-flagged product or exponent sum
/// keeps (p.92, p.102).
pub fn range_winner(a: &Num, b: &Num) -> Num {
    if a.xfp() { *a } else if b.xfp() { *b } else if a.xfn() { *a } else { *b }
}

/// MULTIPLY (p.92).  `width` 48 (*) or 96 (D*).
pub fn mul(a: Num, b: Num, norm: bool, noisy: bool, width: u32) -> Res {
    let p = (a.f48() as u128) * (b.f48() as u128);
    let mut x = Num { frac: p, sign: a.sign ^ b.sign, flags: a.flags, ..Default::default() };
    let mut r = Res::default();
    if a.ef || b.ef {
        x.take_exp(&range_winner(&a, &b));
        r.prop = true;
    } else {
        let e = a.exp() + b.exp();
        if p == 0 {
            // A zero product keeps the exponent sum; past the range, 1024.
            if e.abs() > 1023 { x.ef = true; x.em = 0; x.es = e < 0; r.gen = true; } else { x.set_exp(e); }
            r.zm = norm && e > -1024;
        } else if norm {
            let nz = p.leading_zeros() - 32;
            x.frac = p << nz | if noisy { (1u128 << nz) - 1 } else { 0 };
            r.gen = x.set_exp(e - nz as i32);
            if e < -1023 && nz > 0 {
                let mut n = Num { frac: if width == 48 { p >> 48 << 48 } else { p }, ..x };
                n.set_exp(e);
                r.differ = Some(Differ { what: MUL_UNDER, n, ls: false, psh: false, gen: true });
            }
        } else {
            r.gen = x.set_exp(e);
        }
    }
    if width == 48 { x.frac = x.frac >> 48 << 48; }
    r.n = x;
    r
}

#[derive(Clone, Copy, Debug, Default)]
pub struct DivRes {
    pub n: Num, pub rem: Num, pub q49: bool,
    pub zd: bool, pub pf: bool, pub lc: bool, pub ru: bool, pub lzc: u8,
    pub gen: bool, pub prop: bool,
    /// The normalized remainder p.100 asks for, when the model's is not one.
    pub rem_page: Option<(Num, bool)>,
}

/// DIVIDE, RECIPROCAL DIVIDE (`dbl` false, p.93) and DIVIDE DOUBLE (`dbl`
/// true, pp.98-99).  Both operands are pre-shifted so that the quotient
/// comes out in place; the net divisor shift is the left-zeros count.
pub fn div(dvd: Num, dvs: Num, norm: bool, noisy: bool, dbl: bool) -> DivRes {
    let mut r = DivRes { n: dvd, ..Default::default() };
    if dvs.frac == 0 { r.zd = true; return r; }
    let sign = dvd.sign ^ dvs.sign;
    let flagged = dvd.ef || dvs.ef;
    let nn = norm && noisy;
    let vs = (dvs.f48() << 16).leading_zeros() as i32;
    let vf = dvs.f48() << vs & M48 | if nn { (1u64 << vs) - 1 } else { 0 };
    let ve = dvs.exp_full() - vs;
    let mut d96 = dvd.frac | if nn && !dbl { M48 as u128 } else { 0 };
    let dreq = if d96 == 0 { 96 } else { d96.leading_zeros() as i32 - 32 };
    let ds = if dvd.frac == 0 { vs } else if norm && !flagged { dreq } else { vs.min(dreq) };
    d96 = (d96 << ds) & M96;
    if nn && dbl && ds > 0 { d96 |= (1 << ds) - 1; }
    let mut de = dvd.exp_full() - ds;
    let mut lzc = vs - ds;
    let q = (d96 / vf as u128) as u64 & ((1 << 49) - 1);
    let rem = (d96 % vf as u128) as u64;
    let ovf = q >> 48 == 1;
    let qf = if ovf { q >> 1 } else { q };
    if ovf { de += 1; lzc += 1; }
    let mut x = Num { sign, flags: dvd.flags, frac: (qf as u128) << 48, ..Default::default() };
    if flagged {
        let e = if dvs.xfn() || (dvs.xfp() && !dvd.xfp()) { -dvs.exp_full() } else { dvd.exp_full() };
        x.set_exp(e);
        x.ef = true;
        r.prop = true;
    } else {
        r.gen = x.set_exp(de - ve);
        if !dbl && norm && qf != 0 {
            // Post-normalization; noisy ones enter from the 96-bit extension.
            r.gen |= x.normalize(96, noisy);
            x.frac = x.frac >> 48 << 48;
        }
    }
    r.n = x;
    r.pf = !norm && lzc > 0;
    r.lzc = lzc.max(0) as u8;
    if dbl {
        // The 49th quotient bit and the remainder (pp.98-99).
        r.q49 = if ovf { q & 1 == 1 } else { rem * 2 >= vf };
        let mut radj = 0;
        let rf;
        if !ovf { rf = rem; } else {
            let r48 = rem + if q & 1 == 1 { vf } else { 0 };
            if r48 >> 48 == 1 { rf = r48 >> 1; r.lc = r48 & 1 == 1; }
            else if norm && r48 != 0 { rf = r48; radj = -1; }
            else { rf = r48 >> 1; }
        }
        let mut z = Num { sign: dvd.sign, frac: (rf as u128) << 48, ..Default::default() };
        let g = z.set_exp(if flagged { dvd.exp_full() } else { de - 48 + radj });
        r.ru = g && z.es;
        r.rem = z;
        if norm && !flagged && rf != 0 && rf >> 47 == 0 {
            let g = z.normalize(96, false);
            r.rem_page = Some((z, g && z.es));
        }
    }
    r
}

/// STORE ROOT (pp.100-101): result, IR (negative radicand), gen, prop.
pub fn sqrt(a: Num, abs: bool, neg: bool, norm: bool) -> (Num, bool, bool, bool) {
    let mut e = a.exp_full();
    let mut rad = a.frac >> 48 << 48;
    if e & 1 != 0 { rad >>= 1; if !a.ef { e += 1; } }
    let q = isqrt(rad);
    let mut x = Num { sign: neg, flags: a.flags, frac: (q as u128) << 48, ..Default::default() };
    let mut gen = x.set_exp(if a.ef { e } else { e >> 1 });
    if norm && !a.ef && q != 0 { gen |= x.normalize(96, false); }
    (x, a.sign && !abs, gen, a.ef)
}

fn isqrt(n: u128) -> u64 {
    let mut r: u128 = 0;
    for i in (0..48).rev() {
        let t = r | 1 << i;
        if t * t <= n { r = t; }
    }
    r as u64
}

/// The exponent-range indicator of a result (pp.85-86): 28 XPFP, 29 XPO,
/// 30 XPH, 31 XPL, 32 XPU.
pub fn range_ind(n: &Num, gen: bool, prop: bool) -> Option<u32> {
    if n.ef {
        if prop && !n.es { Some(28) } else if gen { Some(if n.es { 32 } else { 29 }) } else { None }
    } else if n.es { None }
    else if n.em >> 9 & 1 == 1 { Some(30) }
    else if n.em >> 6 & 7 != 0 { Some(31) }
    else { None }
}
