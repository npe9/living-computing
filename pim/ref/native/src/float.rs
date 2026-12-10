//! The single floats as pimm.py computes them (docs/float.md "The held
//! behaviour"; ref/pu/readme/family_f.md FINDINGs 1-5): round_f32,
//! int_to_f32 and f32_op, ported.  pimm.py rounds the exact rational
//! (fractions.Fraction) once, ties away from zero; here the exact value
//! is n * 2^s / dm with n a small big integer, and the rounding is the
//! same floor arithmetic, so every result bit is pimm.py's.

/// a non-negative integer, 64-bit limbs, least significant first
#[derive(Clone, Debug, PartialEq, Eq)]
struct Big(Vec<u64>);

impl Big {
    fn from(x: u64) -> Big {
        let mut b = Big(vec![x]);
        b.trim();
        b
    }
    fn trim(&mut self) {
        while let Some(&0) = self.0.last() {
            self.0.pop();
        }
    }
    fn is_zero(&self) -> bool {
        self.0.is_empty()
    }
    fn bits(&self) -> i64 {
        match self.0.last() {
            None => 0,
            Some(&top) => 64 * (self.0.len() as i64 - 1) + (64 - top.leading_zeros() as i64),
        }
    }
    fn shl(&self, k: u32) -> Big {
        if self.is_zero() {
            return self.clone();
        }
        let (w, b) = ((k / 64) as usize, k % 64);
        let mut o = vec![0u64; w + self.0.len() + 1];
        for (i, &x) in self.0.iter().enumerate() {
            o[i + w] |= x << b;
            if b != 0 {
                o[i + w + 1] |= x >> (64 - b);
            }
        }
        let mut r = Big(o);
        r.trim();
        r
    }
    fn shr(&self, k: u32) -> Big {
        let (w, b) = ((k / 64) as usize, k % 64);
        if w >= self.0.len() {
            return Big(vec![]);
        }
        let mut o = vec![0u64; self.0.len() - w];
        for i in 0..o.len() {
            let lo = self.0[i + w] >> b;
            let hi = if b != 0 && i + w + 1 < self.0.len() { self.0[i + w + 1] << (64 - b) } else { 0 };
            o[i] = lo | hi;
        }
        let mut r = Big(o);
        r.trim();
        r
    }
    fn cmp(&self, o: &Big) -> std::cmp::Ordering {
        self.0.len().cmp(&o.0.len()).then_with(|| {
            for i in (0..self.0.len()).rev() {
                if self.0[i] != o.0[i] {
                    return self.0[i].cmp(&o.0[i]);
                }
            }
            std::cmp::Ordering::Equal
        })
    }
    fn add(&self, o: &Big) -> Big {
        let n = self.0.len().max(o.0.len());
        let mut r = vec![0u64; n + 1];
        let mut c = 0u128;
        for i in 0..n {
            let s = *self.0.get(i).unwrap_or(&0) as u128 + *o.0.get(i).unwrap_or(&0) as u128 + c;
            r[i] = s as u64;
            c = s >> 64;
        }
        r[n] = c as u64;
        let mut r = Big(r);
        r.trim();
        r
    }
    /// self - o, self >= o
    fn sub(&self, o: &Big) -> Big {
        let mut r = vec![0u64; self.0.len()];
        let mut borrow = 0u64;
        for i in 0..self.0.len() {
            let (d1, b1) = self.0[i].overflowing_sub(*o.0.get(i).unwrap_or(&0));
            let (d2, b2) = d1.overflowing_sub(borrow);
            r[i] = d2;
            borrow = (b1 || b2) as u64;
        }
        assert_eq!(borrow, 0);
        let mut r = Big(r);
        r.trim();
        r
    }
    /// floor(self / d)
    fn div_small(&self, d: u64) -> Big {
        let mut o = vec![0u64; self.0.len()];
        let mut rem = 0u128;
        for i in (0..self.0.len()).rev() {
            let cur = rem << 64 | self.0[i] as u128;
            o[i] = (cur / d as u128) as u64;
            rem = cur % d as u128;
        }
        let mut r = Big(o);
        r.trim();
        r
    }
    fn small(&self) -> u64 {
        assert!(self.0.len() <= 1, "float: a rounded value past 64 bits");
        *self.0.first().unwrap_or(&0)
    }
}

/// floor(n * 2^s / dm * 2^t)
fn floor_scaled(n: &Big, s: i64, dm: u64, t: i64) -> Big {
    let k = s + t;
    if k >= 0 {
        n.shl(k as u32).div_small(dm)
    } else {
        n.shr((-k) as u32).div_small(dm)
    }
}

fn bits64(x: u64) -> i64 {
    64 - x.leading_zeros() as i64
}

/// pimm.py round_f32 of q = (neg ? -1 : 1) * n * 2^s / dm: ties away
/// from zero; beyond the largest single, the infinity of its sign;
/// q == 0 gives +0, or -0 with neg_zero.  The bits.
fn round_q(neg: bool, n: &Big, s: i64, dm: u64, neg_zero: bool) -> u32 {
    if n.is_zero() {
        return if neg_zero { 0x8000_0000 } else { 0 };
    }
    let sign = if neg { 0x8000_0000u32 } else { 0 };
    // 2^e <= q < 2^(e+1): e is e0 or e0 - 1
    let e0 = n.bits() + s - bits64(dm);
    let e = if floor_scaled(n, s, dm, -e0).is_zero() { e0 - 1 } else { e0 };
    let k = e.max(-126) - 23; // ulp = 2^k
    // r = floor(q / ulp + 1/2) = (floor(2 q / ulp) + 1) >> 1
    let f = floor_scaled(n, s, dm, 1 - k).small();
    let r = (f + 1) >> 1;
    // v = r * 2^k, exact in an f64 (r < 2^26, -149 <= k <= 104)
    let v = r as f64 * (2f64).powi(k as i32);
    if v >= (2f64).powi(128) {
        return sign | 0x7f80_0000;
    }
    sign | (v as f32).to_bits()
}

pub fn is_nan32(b: u32) -> bool {
    b & 0x7f80_0000 == 0x7f80_0000 && b & 0x7f_ffff != 0
}

fn f32v(b: u32) -> f64 {
    f32::from_bits(b) as f64
}

/// pimm.py to_f32 of an f64 that is an infinity here
fn to_f32(v: f64) -> u32 {
    (v as f32).to_bits()
}

/// a finite single's exact magnitude: (mantissa, exponent)
fn exact(b: u32) -> (u64, i64) {
    let e = (b >> 23) & 0xff;
    let m = (b & 0x7f_ffff) as u64;
    if e == 0 {
        (m, -149)
    } else {
        (m | 1 << 23, e as i64 - 150)
    }
}

/// pimm.py int_to_f32
pub fn int_to_f32(i: i64) -> u32 {
    round_q(i < 0, &Big::from(i.unsigned_abs()), 0, 1, false)
}

/// a + b or a - b of two finite singles, exactly, rounded
fn add_exact(a: u32, b: u32, negate_b: bool, neg_zero: bool) -> u32 {
    let (ma, ea) = exact(a);
    let (mb, eb) = exact(b);
    let sa = a >> 31 != 0;
    let sb = (b >> 31 != 0) != negate_b;
    let emin = ea.min(eb);
    let na = Big::from(ma).shl((ea - emin) as u32);
    let nb = Big::from(mb).shl((eb - emin) as u32);
    let (n, neg) = if sa == sb {
        (na.add(&nb), sa)
    } else {
        match na.cmp(&nb) {
            std::cmp::Ordering::Less => (nb.sub(&na), sb),
            _ => (na.sub(&nb), sa),
        }
    };
    round_q(neg, &n, emin, 1, neg_zero)
}

/// pimm.py f32_op: function fn 0-3 (add, subtract, multiply, divide);
/// None for an invalid operation
pub fn f32_op(fnum: u32, a: u32, b: u32) -> Option<u32> {
    let (na, nb) = (is_nan32(a), is_nan32(b));
    if na && nb {
        return None;
    }
    if na || nb {
        let n = if na { a } else { b };
        let s = match fnum {
            0 => n & 0x8000_0000,
            1 => (if na { n } else { n ^ 0x8000_0000 }) & 0x8000_0000,
            _ => (a ^ b) & 0x8000_0000,
        };
        return Some(s | n & 0x7fff_ffff);
    }
    let (x, y) = (f32v(a), f32v(b));
    let inf = f64::INFINITY;
    if fnum == 0 {
        if x.is_infinite() && y.is_infinite() && (x > 0.0) != (y > 0.0) {
            return None;
        }
        if x.is_infinite() || y.is_infinite() {
            return Some(to_f32(x + y));
        }
        let z = x + y;
        return Some(add_exact(a, b, false, z == 0.0 && z.is_sign_negative()));
    }
    if fnum == 1 {
        if x.is_infinite() && y.is_infinite() && (x > 0.0) == (y > 0.0) {
            return None;
        }
        if x.is_infinite() || y.is_infinite() {
            return Some(to_f32(x - y));
        }
        let z = x - y;
        return Some(add_exact(a, b, true, z == 0.0 && z.is_sign_negative()));
    }
    let neg = (a ^ b) & 0x8000_0000 != 0;
    let (ma, ea) = exact(a);
    let (mb, eb) = exact(b);
    if fnum == 2 {
        if (x == 0.0 && y.is_infinite()) || (x.is_infinite() && y == 0.0) {
            return None;
        }
        if x.is_infinite() || y.is_infinite() {
            return Some(to_f32(if neg { -inf } else { inf }));
        }
        return Some(round_q(neg, &Big::from(ma * mb), ea + eb, 1, neg));
    }
    if (x == 0.0 && y == 0.0) || (x.is_infinite() && y.is_infinite()) {
        return None;
    }
    if y == 0.0 || x.is_infinite() {
        return Some(to_f32(if neg { -inf } else { inf }));
    }
    if y.is_infinite() {
        return Some(if neg { 0x8000_0000 } else { 0 });
    }
    Some(round_q(neg, &Big::from(ma), ea - eb, mb, neg))
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn held_cases() {
        // pimm.py int_to_f32 docstring: 16777217 gives 4b800001 (ties away)
        assert_eq!(int_to_f32(16777217), 0x4b80_0001);
        assert_eq!(int_to_f32(0), 0);
        assert_eq!(int_to_f32(-1), 0xbf80_0000);
        assert_eq!(int_to_f32(-2147483648), 0xcf00_0000);
        // 1 + 2 = 3; 1 / 3; 0.1 * 3
        assert_eq!(f32_op(0, 0x3f80_0000, 0x4000_0000), Some(0x4040_0000));
        assert_eq!(f32_op(3, 0x3f80_0000, 0x4040_0000), Some(0x3eaa_aaab));
        assert_eq!(f32_op(1, 0x3f80_0000, 0x3f80_0000), Some(0));
        assert_eq!(f32_op(1, 0x8000_0000, 0), Some(0x8000_0000));
        assert_eq!(f32_op(3, 0, 0), None);
        assert_eq!(f32_op(3, 0x3f80_0000, 0), Some(0x7f80_0000));
        assert_eq!(f32_op(2, 0x7f7f_ffff, 0x4000_0000), Some(0x7f80_0000));
        // the smallest subnormal halved: a tie, away from zero
        assert_eq!(f32_op(3, 1, 0x4000_0000), Some(1));
    }
}
