//! The arithmetic kept apart from Python (src/num.rs), against values
//! kl0.py gives (each line's right side computed by kl0.py's functions).
#[path = "../src/num.rs"]
#[allow(dead_code)]
mod num;
use num::*;

#[test]
fn immediates() {
    assert_eq!(s16(0x27_00_ffff), -1);
    assert_eq!(s16(0xa7_00_7fff), 32767);
    assert_eq!(s16(0x8000), -32768);
}

#[test]
fn integers() {
    assert_eq!(int32((1 << 31) - 1), Some((1 << 31) - 1));
    assert_eq!(int32(1 << 31), None);
    assert_eq!(int32(-(1 << 31)), Some(-(1 << 31)));
    assert_eq!(trunc_div(-7, 4), Some(-1));
    assert_eq!(trunc_div(-10, 3), Some(-3));
    assert_eq!(trunc_div(-1, -1), Some(1));
    assert_eq!(trunc_div(5, 0), None);
    assert_eq!(trunc_div(-(1 << 31), -1), None);
}

#[test]
fn floats() {
    assert_eq!(flt_of(11.0), Some(0x4130_0000));
    assert_eq!(flt_of(0.1), Some(0x3dcc_cccd));
    assert_eq!(flt_of(1e300), None);
    // 2**24 + 1 is a tie: away from zero here, to even in flt_of
    assert_eq!(flt_of_int((1 << 24) + 1), 0x4b80_0001);
    assert_eq!(flt_of(((1 << 24) + 1) as f64), Some(0x4b80_0000));
    assert_eq!(flt_of_int(-((1 << 24) + 1)), 0xcb80_0001);
    assert_eq!(flt_value(0x4120_0000), 10.0);
}
