//! The arithmetic of psi/kl0.py that does not touch a Python object: 32-bit
//! integers, the truncated quotient and single-precision floats.  Tested by
//! tests/num.rs without a Python process.

/// kl0.s16: a 16-bit immediate, sign-extended
#[inline(always)]
pub fn s16(v: u32) -> i32 {
    v as u16 as i16 as i32
}

/// kl0.int32: R if it is a 32-bit integer; None is the overflow trap
#[inline(always)]
pub fn int32(r: i64) -> Option<i64> {
    if r >= -(1 << 31) && r < (1 << 31) {
        Some(r)
    } else {
        None
    }
}

/// kl0.trunc_div: toward zero; None traps (a zero divisor, -2**31 / -1)
#[inline(always)]
pub fn trunc_div(x: i64, y: i64) -> Option<i64> {
    if y == 0 {
        None
    } else {
        int32(x.checked_div(y)?)
    }
}

/// kl0.Flt.of: the single nearest X (ties to even); None where Python's
/// struct.pack refuses (a finite X that rounds to infinity)
#[inline(always)]
pub fn flt_of(x: f64) -> Option<u32> {
    let f = x as f32;
    if f.is_infinite() && x.is_finite() || x.is_nan() {
        None
    } else {
        Some(f.to_bits())
    }
}

/// kl0.Flt.of_int: the nearest single, a tie away from zero on the magnitude
#[inline(always)]
pub fn flt_of_int(n: i64) -> u32 {
    let mut f = n.unsigned_abs();
    let bits = 64 - f.leading_zeros();
    let sh = bits.saturating_sub(24);
    if sh > 0 {
        f = (f + (1 << (sh - 1))) >> sh << sh;
    }
    let v = f as f32;
    (if n < 0 { -v } else { v }).to_bits()
}

/// kl0.Flt.value
#[inline(always)]
pub fn flt_value(bits: u32) -> f64 {
    f32::from_bits(bits) as f64
}
