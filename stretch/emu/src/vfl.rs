//! Variable-field-length arithmetic: pure functions on fields.
//!
//! PORTED from bsv/StretchVFL.bsv, StretchALU.bsv and the digit steps of
//! StretchSAU.bsv.  Page numbers are the Reference Manual's (22-6530-2,
//! printed) as those files cite them.

#[derive(Clone, Copy, Debug, PartialEq, Default)]
pub struct Sm { pub sign: bool, pub mag: u128 }

pub const ALL: u128 = !0;

pub fn mask(n: u32) -> u128 { if n >= 128 { ALL } else { (1 << n) - 1 } }

/// Signed-magnitude addition; an exact cancellation keeps `a`'s sign.  Also
/// returns the carry out of bit 0 of the 128-bit accumulator.
pub fn sm_add(a: Sm, b: Sm) -> (Sm, bool) {
    if a.sign == b.sign {
        let (m, c) = a.mag.overflowing_add(b.mag);
        (Sm { sign: a.sign, mag: m }, c)
    } else if a.mag >= b.mag { (Sm { sign: a.sign, mag: a.mag - b.mag }, false) }
    else { (Sm { sign: b.sign, mag: b.mag - a.mag }, false) }
}

/// Decimal digits, serially, as the SAU adds them (32 BCD digits).  A digit
/// above 9 is not checked: the machine has no invalid-digit indicator.
fn dec_pass(a: u128, b: u128, sub: bool, mut c: u32) -> (u128, bool) {
    let mut r = 0u128;
    for k in 0..32 {
        let x = (a >> (4 * k)) as u32 & 15;
        let y0 = (b >> (4 * k)) as u32 & 15;
        let y = if sub { 9u32.wrapping_sub(y0) & 15 } else { y0 };
        let s = x + y + c;
        let d = if s > 9 { c = 1; s - 10 } else { c = 0; s };
        r |= ((d & 15) as u128) << (4 * k);
    }
    (r, c == 1)
}

/// Signed decimal addition: (sum, carry out of the 32nd digit).
pub fn dec_add(a: Sm, b: Sm) -> (Sm, bool) {
    if a.sign == b.sign {
        let (m, c) = dec_pass(a.mag, b.mag, false, 0);
        (Sm { sign: a.sign, mag: m }, c)
    } else {
        let (m, ge) = dec_sub(a.mag, b.mag);
        (Sm { sign: if ge { a.sign } else { b.sign }, mag: m }, false)
    }
}

/// |a - b| in decimal, and whether a >= b.
pub fn dec_sub(a: u128, b: u128) -> (u128, bool) {
    let (m, ge) = dec_pass(a, b, true, 1);
    if ge { (m, true) } else { (dec_pass(0, m, true, 1).0, false) }
}

/// -1 / 0 / +1; a zero is unsigned (+0 = -0).
pub fn compare(a: Sm, b: Sm) -> i32 {
    let s = |x: Sm| x.sign && x.mag != 0;
    match (s(a), s(b)) {
        (true, false) => -1,
        (false, true) => 1,
        (false, false) => a.mag.cmp(&b.mag) as i32,
        (true, true) => b.mag.cmp(&a.mag) as i32,
    }
}

/// Position of S in a sign byte, from its right end: a byte of 4 or more is
/// zone..zone S T U V; shorter ones keep S leftmost (R23-9694 p.100's table).
pub fn sign_pos(b: u32) -> u32 { if b > 4 { 3 } else { b - 1 } }

/// The data flags T U V of a storage field.
pub fn flags(raw: u64, b: u32, unsign: bool) -> u8 {
    let r = raw as u8;
    if unsign { 0 } else { match b { 1 => 0, 2 => (r & 1) << 2, 3 => (r & 3) << 1, _ => r & 7 } }
}

/// A storage field as sign and magnitude.  The invert modifier inverts the
/// sign, which an unsigned field has as plus.
pub fn field_sm(raw: u64, b: u32, unsign: bool, invert: bool) -> Sm {
    if unsign { Sm { sign: invert, mag: raw as u128 } }
    else { Sm { sign: (raw >> sign_pos(b) & 1 == 1) ^ invert,
                mag: (raw >> b) as u128 } }
}

/// The number of numeric bits of a field.
pub fn num_bits(len: u32, b: u32, unsign: bool) -> u32 {
    if unsign { len } else { len.saturating_sub(b) }
}

/// Magnitude and sign back to a field, over the sign byte `sb`.
pub fn to_field(sign: bool, mag: u128, b: u32, unsign: bool, sb: u64) -> u64 {
    if unsign { return mag as u64; }
    let p = sign_pos(b);
    let byte = sb & ((1 << b) - 1) & !(1 << p) | (sign as u64) << p;
    (mag as u64) << b | byte
}

/// The accumulator sign byte register as a stored sign byte (p.63): short
/// bytes drop the low flags.
pub fn store_sign_byte(sb: u64, b: u32) -> u64 { let r = sb >> 56; if b < 4 { r >> (4 - b) } else { r } }

/// A decimal storage field's bytes to 4-bit accumulator digits (p.58).
/// The second result: a nonzero digit beyond the accumulator's 32.
pub fn compact(num: u64, b: u32) -> (u128, bool) {
    let (mut out, mut hi, mut k) = (0u128, false, 0);
    while k * b < 64 {
        let d = (num >> (k * b)) & 15 & ((1 << b.min(4)) - 1);
        if k < 32 { out |= (d as u128) << (4 * k); } else if d != 0 { hi = true; }
        k += 1;
    }
    (out, hi)
}

/// Accumulator digits into a field of `b`-bit bytes, numeric bits only,
/// over `old` (p.61: a decimal M+ leaves the zones alone; p.63: a decimal
/// store takes them from the accumulator's sign byte).
pub fn spread(acc: u128, b: u32, old: impl Fn(u32, u32) -> bool) -> u64 {
    let mut out = 0;
    for i in 0..64 {
        let (k, j) = (i / b, i % b);
        let bit = if j < 4 { let p = 4 * k + j; p < 128 && acc >> p & 1 == 1 } else { old(i, j) };
        out |= (bit as u64) << i;
    }
    out
}

pub fn numeric_mask(b: u32) -> u64 { (0..64).filter(|i| i % b < 4).fold(0, |m, i| m | 1 << i) }

pub fn digit_count(bits: u32, b: u32) -> u32 { (bits + b - 1) / b }
pub fn digit_mask(n: u32) -> u128 { mask(4 * n) }

/// The bytes of a field, right-aligned in 8-bit bytes, with the mask of the
/// bits that take part (p.75).  A full byte's eight bits all take part.
pub fn conn_expand(raw: u64, len: u32, b: u32) -> (u128, u128) {
    let (mut v, mut m) = (0u128, 0u128);
    for k in 0..16 {
        let lo = k * b;
        if lo >= len { break; }
        let w = b.min(len - lo);
        let bm: u128 = if w == b { 0xff } else { (1 << w) - 1 };
        v |= ((raw >> lo & ((1 << w) - 1)) as u128) << (8 * k);
        m |= bm << (8 * k);
    }
    (v, m)
}

pub fn conn_contract(v: u128, len: u32, b: u32) -> u64 {
    let mut out = 0;
    for k in 0..16 {
        let lo = k * b;
        if lo >= len { break; }
        let w = b.min(len - lo);
        out |= ((v >> (8 * k)) as u64 & ((1 << w) - 1)) << lo;
    }
    out
}

/// The sixteen connectives (p.76, Figure 20).
pub fn connect(c: u8, m: u128, a: u128) -> u128 {
    let mut r = 0;
    if c & 8 != 0 { r |= !m & !a; }
    if c & 4 != 0 { r |= !m & a; }
    if c & 2 != 0 { r |= m & !a; }
    if c & 1 != 0 { r |= m & a; }
    r
}

/// Binary to 32 BCD digits.
pub fn to_dec(mut v: u128) -> u128 {
    let mut r = 0;
    for k in 0..32 { r |= (v % 10) << (4 * k); v /= 10; }
    r
}
/// BCD digits to binary, modulo 2^128.
pub fn to_bin(d: u128) -> u128 {
    (0..32).rev().fold(0u128, |r, k| r.wrapping_mul(10).wrapping_add(d >> (4 * k) & 15))
}
pub fn sig_digits(d: u128) -> u32 { (131 - d.leading_zeros().min(128)) / 4 }

/// An immediate operand (p.56): the 24-bit address, left-aligned in the
/// field when that is longer and truncated on the right when shorter.
pub fn immediate(addr: u32, len: u32) -> u64 {
    if len <= 24 { (addr >> (24 - len)) as u64 } else { (addr as u64) << (len - 24) }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn decimal() {
        assert_eq!(dec_pass(0x37600, 0x75679, false, 0), (0x113279, false));
        assert_eq!(dec_sub(0x45623, 0x53200), (0x7577, false));
        assert_eq!(dec_sub(0x53200, 0x53200), (0, true));
        assert_eq!(dec_sub(1 << 124, 1), (0x09999999999999999999999999999999, true));
        assert_eq!(to_bin(to_dec(123456789012345)), 123456789012345);
        assert_eq!(to_dec(98765), 0x98765);
        assert_eq!((sig_digits(0), sig_digits(9), sig_digits(0x10)), (0, 1, 2));
    }
}
