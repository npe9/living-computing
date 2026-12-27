//! The instructions: pimm.py's i_* methods, one function each, in the
//! file's order.  An instruction pimm.py has and this file does not is
//! refused at run time as pimm.py refuses an unknown one ("NAME at
//! PC"), with the README listing it ("Not ported").

use crate::machine::*;
use crate::word::*;

type Res = R<Next>;

#[inline(always)]
fn ok() -> Res {
    Ok(Next::Inc)
}

// ---- clause selection ---------------------------------------------------
fn try_me_else(m: &mut Machine, pc: u32, _x: u32, _y: u32, _z: u32, c16: u32) -> Res {
    m.alt = Some(rel(pc + 2, sx16(c16)));
    ok()
}

fn jump(_m: &mut Machine, pc: u32, _x: u32, _y: u32, _z: u32, c16: u32) -> Res {
    Ok(Next::Jump(rel(pc + 2, sx16(c16))))
}

fn otherwise(m: &mut Machine, pc: u32, x: u32, _y: u32, _z: u32, c16: u32) -> Res {
    if !m.waiting.is_empty() {
        return m.suspend_goal(pc, x, c16);
    }
    m.alt = None;
    ok()
}

fn suspend(m: &mut Machine, pc: u32, x: u32, _y: u32, _z: u32, c16: u32) -> Res {
    if !m.waiting.is_empty() {
        return m.suspend_goal(pc, x, c16);
    }
    if m.shoen != 0 {
        if !(1..=6).contains(&x) {
            return unimpl(format!("reduction failure of arity {} inside a shoen", x));
        }
        let code = w(COD, m.load.wrapping_add(rel(pc + 2, sx16(c16))));
        m.exception(EXC_REDUCTION_FAILURE, 1u64 << (16 + EXC_REDUCTION_FAILURE),
                    vec![Slot::W(code), Slot::RegsVector(x)])?;
        m.chain += 1;
        m.ev(|| "E fail".into());
        return Ok(Next::Done);
    }
    Err(Exc::Fail { text: format!("no clause of the predicate at {} applies", rel(pc + 2, sx16(c16))), terms: None })
}

fn switch_on_non_integer(m: &mut Machine, pc: u32, x: u32, _y: u32, _z: u32, c16: u32) -> Res {
    match m.g_word(x) {
        Some(v) if v.k() == INT => ok(),
        _ => Ok(Next::Jump(rel(pc + 2, sx16(c16)))),
    }
}

fn tag_and_value(m: &mut Machine, pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    if x != 4 {
        return unimpl(format!("opcode 76 function {}", x));
    }
    let v = match m.g_word(y) {
        None => return m.guard_fail(),
        Some(v) => v,
    };
    m.set_reg(z, w(INT, v.t));
    let r = m.cell(pc + 1).v >> 24;
    m.set_reg(r, w(INT, v.v));
    Ok(Next::Jump(pc + 2))
}

fn switch_on_non_atom(m: &mut Machine, pc: u32, x: u32, _y: u32, _z: u32, c16: u32) -> Res {
    match m.g_word(x) {
        Some(v) if v.k() == ATOM => ok(),
        _ => Ok(Next::Jump(rel(pc + 2, sx16(c16)))),
    }
}

fn wait_nil(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    match m.g_word(x) {
        Some(v) if v.k() == ATOM && v.v == 0 => ok(),
        _ => m.guard_fail(),
    }
}

fn wait_list(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    match m.g_word(x) {
        Some(v) if v.k() == LIST => {
            m.set_sp(v.v);
            ok()
        }
        _ => m.guard_fail(),
    }
}

fn read_atom(m: &mut Machine, pc: u32, _x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    let t = m.taken(m.sp, false, false)?;
    let v = m.deref(t);
    if Machine::unbound(v) {
        m.waiting.push(v.v);
        return m.guard_fail();
    }
    if !(v.k() == ATOM && v.v == m.cell(pc).v & 0xffffff) {
        return m.guard_fail();
    }
    m.sp += 1;
    ok()
}

fn add(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    let a = m.g_int(x);
    let b = m.g_int(y);
    match (a, b) {
        (Some(a), Some(b)) if (-(1i64 << 31)..1i64 << 31).contains(&(a + b)) => {
            m.set_reg(z, w(INT, (a + b) as u32));
            ok()
        }
        _ => m.guard_fail(),
    }
}

fn multiply(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    let a = m.g_int(x);
    let b = m.g_int(y);
    match (a, b) {
        (Some(a), Some(b)) if (-(1i64 << 31)..1i64 << 31).contains(&(a * b)) => {
            m.set_reg(z, w(INT, (a * b) as u32));
            ok()
        }
        _ => m.guard_fail(),
    }
}

fn switch_on_non_list(m: &mut Machine, pc: u32, x: u32, _y: u32, _z: u32, c16: u32) -> Res {
    match m.g_word(x) {
        Some(v) if v.k() == LIST => {
            m.set_sp(v.v);
            ok()
        }
        _ => Ok(Next::Jump(rel(pc + 2, sx16(c16)))),
    }
}

fn switch_on_non_vector(m: &mut Machine, pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    let v = m.g_word(x);
    let v = match v {
        Some(v) if m.vsize(v).is_some() => v,
        _ => return Ok(Next::Jump(rel(pc + 2, sx16(m.cell(pc + 1).v)))),
    };
    let n = m.vsize(v).unwrap();
    m.set_reg(y, w(INT, n));
    let b = m.vbase(v);
    m.set_sp(b);
    Ok(Next::Jump(pc + 2))
}

fn vector(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    match m.g_word(x) {
        Some(v) if m.vsize(v).is_some() => {
            let n = m.vsize(v).unwrap();
            m.set_reg(y, w(INT, n));
            ok()
        }
        _ => m.guard_fail(),
    }
}

fn vector_element(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    let v = m.g_word(x);
    let i = m.g_word(y);
    let (v, i) = match (v, i) {
        (Some(v), Some(i)) => (v, i),
        _ => return m.guard_fail(),
    };
    let n = match m.vsize(v) {
        None => return m.guard_fail(),
        Some(n) => n,
    };
    if i.k() != INT || !(i.v < n) {
        return m.guard_fail();
    }
    let b = m.vbase(v);
    let t = m.taken(b + i.v, false, false)?;
    m.set_reg(z, t);
    ok()
}

fn mark_element(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    let v = m.deref(m.r(x));
    let i = m.deref(m.r(y));
    if v.k() == LIST && i.k() == INT && i.v < 2 {
        m.taken(v.v + i.v, false, true)?;
        return ok();
    }
    let n = m.vsize(v);
    if n.is_none() || i.k() != INT || !(i.v < n.unwrap()) {
        return unimpl(format!("mark_element of {}, {}", v.repr(), i.repr()));
    }
    let b = m.vbase(v);
    m.taken(b + i.v, false, true)?;
    ok()
}

fn hash_on_constant(m: &mut Machine, pc: u32, x: u32, _y: u32, _z: u32, c16: u32) -> Res {
    let miss = rel(pc + 1 + 2, sx16(m.cell(pc + 1).v));
    let v = match m.g_word(x) {
        None => return Ok(Next::Jump(miss)),
        Some(v) => v,
    };
    let slot = pc + 2 + (v.v & c16);
    let s = m.cell(slot);
    if s.t != INT {
        return Ok(Next::Jump(miss));
    }
    let (count, off) = (s.v >> 16, s.v & 0xffff);
    for k in 0..count {
        let e = slot + off + 2 * k;
        if m.cell(e) == w(v.k(), v.v) {
            return Ok(Next::Jump(rel(e + 1 + 1, sx16(m.cell(e + 1).v))));
        }
    }
    Ok(Next::Jump(miss))
}

fn switch_on_constant(m: &mut Machine, pc: u32, x: u32, _y: u32, _z: u32, c16: u32) -> Res {
    let v = m.g_word(x);
    for k in 0..c16 {
        let e = pc + 2 + 2 * k;
        let ev = m.cell(e).v;
        let key = m.cell(e - 1);
        match v {
            None => return Ok(Next::Jump(rel(e + 2, sx16(ev >> 16)))),
            Some(v) => {
                if k == c16 - 1 && key != w(v.k(), v.v) {
                    return Ok(Next::Jump(rel(e + 2, sx16(ev >> 16))));
                }
                if key == w(v.k(), v.v) {
                    return Ok(Next::Jump(rel(e + 2, sx16(ev))));
                }
            }
        }
    }
    unimpl(format!("switch_on_constant with no pairs at {}", pc))
}

fn wait(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    if m.g_word(x).is_none() {
        return m.guard_fail();
    }
    ok()
}

fn display_console(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    let v = m.deref(m.r(x));
    m.event(&format!("C {}", v.hex()));
    if v.k() == STRG {
        let n = m.get(v.v).v & 0xffffff;
        for i in 0..n + 1 {
            let c = m.get(v.v + i);
            m.event(&format!("S {}", c.hex()));
        }
    }
    ok()
}

fn wait_integer(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, c16: u32) -> Res {
    if m.g_int(x) != Some(sx16(c16)) {
        return m.guard_fail();
    }
    ok()
}

#[inline(always)]
fn atomic(x: W) -> bool {
    let k = x.k();
    k == INT || k == ATOM || k == FLT
}

fn wait_value(m: &mut Machine, pc: u32, x: u32, y: u32, z: u32, c16: u32) -> Res {
    if m.multi {
        return m.pe_wait_value(pc, x, y, z, c16);
    }
    wait_value_base(m, pc, x, y, z, c16)
}

pub(crate) fn wait_value_base(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    let a = m.deref(m.r(x));
    let b = m.deref(m.r(y));
    if Machine::unbound(a) && Machine::unbound(b) && a.v == b.v {
        m.waiting.push(a.v);
        return m.guard_fail();
    }
    let a = m.g_word(x);
    let b = m.g_word(y);
    let (a, b) = match (a, b) {
        (Some(a), Some(b)) => (a, b),
        _ => return m.guard_fail(),
    };
    let sa = a.k() == STRG;
    let sb = b.k() == STRG;
    if sa && sb {
        let n = m.get(a.v).v & 0xffffff;
        if m.get(a.v) != m.get(b.v) || (1..n + 1).any(|i| m.get(a.v + i).v != m.get(b.v + i).v) {
            return m.guard_fail();
        }
        return ok();
    }
    if (sa || atomic(a)) && (sb || atomic(b)) && (sa || sb) {
        return m.guard_fail();
    }
    if structure(m, a) || structure(m, b) {
        if !passive(m, a, b)? {
            return m.guard_fail();
        }
        return ok();
    }
    if !(atomic(a) && atomic(b)) {
        return equal_other(m, a, b);
    }
    if (a.k(), a.v) != (b.k(), b.v) {
        return m.guard_fail();
    }
    ok()
}

fn by_value(t: u32) -> bool {
    t == SHREC || t == MOD || t == COD
}

fn equal_other(m: &mut Machine, a: W, b: W) -> Res {
    if atomic(a) || atomic(b) || by_value(a.t) != by_value(b.t) {
        return m.guard_fail();
    }
    if by_value(a.t) {
        if a != b {
            return m.guard_fail();
        }
        return ok();
    }
    if a.k() != b.k() {
        return m.guard_fail();
    }
    unimpl(format!("wait_value on a {:02x} word", a.t))
}

fn structure(m: &Machine, x: W) -> bool {
    x.k() == LIST || m.vsize(x).is_some()
}

const PASSIVE_FRAMES: usize = 512;

fn passive(m: &mut Machine, a: W, b: W) -> R<bool> {
    let mut stack: Vec<[u32; 4]> = vec![];
    let mut frame: Option<[u32; 4]> = None;
    let (mut x, mut y) = (a, b);
    loop {
        if Machine::unbound(x) {
            m.waiting.push(x.v);
            return Ok(false);
        }
        if Machine::unbound(y) {
            m.waiting.push(y.v);
            return Ok(false);
        }
        let (tx, ty) = (x.k(), y.k());
        let mut expand: Option<(u32, u32, u32)> = None;
        if x.t == MOD || x.t == COD || y.t == MOD || y.t == COD {
            if x != y {
                return Ok(false);
            }
        } else if tx != ty {
            return Ok(false);
        } else if tx == INT || tx == ATOM || tx == FLT {
            if x.v != y.v {
                return Ok(false);
            }
        } else if tx == STRG {
            let k = m.get(x.v).v & 0xffffff;
            if m.get(x.v) != m.get(y.v) || (1..k + 1).any(|i| m.get(x.v + i).v != m.get(y.v + i).v) {
                return Ok(false);
            }
        } else if tx == VECT0 {
        } else if tx == LIST {
            expand = Some((x.v, y.v, 2));
        } else if let Some(n) = m.vsize(x) {
            if Some(n) != m.vsize(y) {
                return Ok(false);
            }
            expand = Some((m.vbase(x), m.vbase(y), n));
        } else {
            return unimpl(format!("wait_value: an element {}", x.repr()));
        }
        if let Some(e) = expand {
            if let Some(f) = frame {
                if stack.len() == PASSIVE_FRAMES {
                    return unimpl(format!("wait_value: the unify stack full ({} frames)", PASSIVE_FRAMES));
                }
                stack.push(f);
            }
            frame = Some([0, e.2, e.0, e.1]);
        } else {
            loop {
                match frame {
                    Some(f) if f[0] != f[1] => break,
                    _ => {}
                }
                match stack.pop() {
                    None => return Ok(true),
                    Some(f) => frame = Some(f),
                }
            }
        }
        let f = frame.as_mut().unwrap();
        let (crp, xa, ya) = (f[0], f[2], f[3]);
        f[0] = crp + 1;
        let tx = m.taken(xa + crp, false, false)?;
        x = m.deref(tx);
        let ty = m.taken(ya + crp, false, false)?;
        y = m.deref(ty);
    }
}

fn diff(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    let a = m.g_word(x);
    let b = m.g_word(y);
    let (a, b) = match (a, b) {
        (Some(a), Some(b)) => (a, b),
        _ => return m.guard_fail(),
    };
    if !atomic(a) && !atomic(b) {
        return unimpl("diff on two terms that are not atomic");
    }
    if !(atomic(a) && atomic(b)) {
        return ok();
    }
    if (a.k(), a.v) == (b.k(), b.v) {
        return m.guard_fail();
    }
    ok()
}

fn wait_constant(m: &mut Machine, pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    let v = m.g_word(x);
    let k = m.cell(pc + 1);
    let v = match v {
        None => return m.guard_fail(),
        Some(v) => v,
    };
    if !(atomic(v) && atomic(k)) {
        return unimpl("wait_constant on a structure");
    }
    if (v.k(), v.v) != (k.k(), k.v) {
        return m.guard_fail();
    }
    Ok(Next::Jump(pc + 2))
}

fn compare(m: &mut Machine, x: u32, y: u32, f: fn(i64, i64) -> bool) -> Res {
    let a = m.g_int(x);
    let b = m.g_int(y);
    match (a, b) {
        (Some(a), Some(b)) if f(a, b) => ok(),
        _ => m.guard_fail(),
    }
}

fn not_less_than(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    compare(m, x, y, |a, b| a >= b)
}

fn less_than(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    compare(m, x, y, |a, b| a < b)
}

fn equal(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    compare(m, x, y, |a, b| a == b)
}

fn not_equal(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    compare(m, x, y, |a, b| a != b)
}

// ---- floating point -----------------------------------------------------
fn g_float(m: &mut Machine, r: u32) -> Option<u32> {
    match m.g_word(r) {
        Some(v) if v.k() == FLT => Some(v.v),
        _ => None,
    }
}

fn is_nan32(b: u32) -> bool {
    b & 0x7f80_0000 == 0x7f80_0000 && b & 0x7f_ffff != 0
}

/// pimm.py f32_compare
fn f32_compare(fnum: u32, a: u32, b: u32) -> bool {
    if is_nan32(a) || is_nan32(b) {
        return false;
    }
    if a & 0x7fff_ffff == 0x7f80_0000 && a == b {
        return false;
    }
    let (x, y) = (f32::from_bits(a), f32::from_bits(b));
    [x == y, x != y, x < y, x >= y][fnum as usize]
}

/// pimm.py f32_to_int
fn f32_to_int(b: u32) -> Option<i64> {
    if (b >> 23) & 0xff >= 0x9e {
        return None;
    }
    Some(f32::from_bits(b) as f64 as i64)
}

fn float_compare(m: &mut Machine, y: u32, z: u32, f: u32) -> Res {
    let a = g_float(m, y);
    let b = g_float(m, z);
    match (a, b) {
        (Some(a), Some(b)) if f32_compare(f, a, b) => ok(),
        _ => m.guard_fail(),
    }
}

fn floating_point_equal(m: &mut Machine, _pc: u32, _x: u32, y: u32, z: u32, _c16: u32) -> Res {
    float_compare(m, y, z, 0)
}

fn floating_point_not_equal(m: &mut Machine, _pc: u32, _x: u32, y: u32, z: u32, _c16: u32) -> Res {
    float_compare(m, y, z, 1)
}

fn floating_point_less_than(m: &mut Machine, _pc: u32, _x: u32, y: u32, z: u32, _c16: u32) -> Res {
    float_compare(m, y, z, 2)
}

fn floating_point_not_less_than(m: &mut Machine, _pc: u32, _x: u32, y: u32, z: u32, _c16: u32) -> Res {
    float_compare(m, y, z, 3)
}

fn floating_point_to_integer(m: &mut Machine, _pc: u32, _x: u32, y: u32, z: u32, _c16: u32) -> Res {
    let a = g_float(m, y);
    match a.and_then(f32_to_int) {
        None => m.guard_fail(),
        Some(v) => {
            m.set_reg(z, w(INT, v as u32));
            ok()
        }
    }
}

fn b_floating_point_to_integer(m: &mut Machine, _pc: u32, _x: u32, y: u32, z: u32, _c16: u32) -> Res {
    m.builtin("b_floating_point_to_integer", &[y, z], &[], None, |m, v| {
        let _ = m;
        match f32_to_int(need_float("b_floating_point_to_integer", v[0], 1)?) {
            // INFERENCE: which kind is not printed (e-builtin.tex
            // floating_point_to_integer: "If an overflow occurs")
            None => blt_exc(EXC_INTEGER_OVERFLOW, BltPos::No, "built-in exception: floating_point_to_integer overflow"),
            Some(i) => Ok(vec![w(INT, i as u32)]),
        }
    })?;
    ok()
}

fn integer_to_floating_point(m: &mut Machine, _pc: u32, _x: u32, y: u32, z: u32, _c16: u32) -> Res {
    match m.g_int(y) {
        None => m.guard_fail(),
        Some(a) => {
            m.set_reg(z, w(FLT, crate::float::int_to_f32(a)));
            ok()
        }
    }
}

/// pimm.py float_arith: floating_point_add/subtract/multiply/divide
/// (function x 0-3), the result to the next cell's top byte
fn floating_point_arith(m: &mut Machine, pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    let a = g_float(m, y);
    let b = g_float(m, z);
    let r = match (a, b) {
        (Some(a), Some(b)) => crate::float::f32_op(x, a, b),
        _ => None,
    };
    match r {
        None => m.guard_fail(),
        Some(r) => {
            let d = m.cell(pc + 1).v >> 24;
            m.set_reg(d, w(FLT, r));
            Ok(Next::Jump(pc + 2))
        }
    }
}

fn need_float(name: &str, x: W, pos: u32) -> R<u32> {
    if x.t & !1 != FLT {
        // illegal_input at the operand; excpt_tbl.kl1 replace_position
        // counts a float built-in's operands from 2 (P := N-1, 595-600):
        // the function operand is 1 there (INFERENCE), so pos + 1
        return blt_exc(EXC_ILLEGAL_INPUT, BltPos::At(pos + 1), format!("built-in exception: {} of a non-float {}", name, x.repr()));
    }
    Ok(x.v)
}

fn b_integer_to_floating_point(m: &mut Machine, _pc: u32, _x: u32, y: u32, z: u32, _c16: u32) -> Res {
    m.builtin("b_integer_to_floating_point", &[y, z], &[], None, |m, v| {
        if v[0].k() != INT {
            // position counted from the function operand (need_float)
            return blt_exc(EXC_ILLEGAL_INPUT, BltPos::At(2), format!("built-in exception: not an integer: {}", v[0].repr()));
        }
        Ok(vec![w(FLT, crate::float::int_to_f32(m.need_int(v[0])?))])
    })?;
    ok()
}

fn b_floating_point_arith(m: &mut Machine, pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    let name = ["b_floating_point_add", "b_floating_point_subtract", "b_floating_point_multiply",
                "b_floating_point_divide"][x as usize];
    let w4 = m.cell(pc + 1).v >> 24;
    m.builtin(name, &[y, z, w4], &[], None, |_m, v| {
        let a = need_float(name, v[0], 1)?;
        let b = need_float(name, v[1], 2)?;
        match crate::float::f32_op(x, a, b) {
            None => blt_exc(EXC_INVALID_FLOAT, BltPos::No, "built-in exception: invalid_floating_point_operation"),
            Some(r) => Ok(vec![w(FLT, r)]),
        }
    })?;
    Ok(Next::Jump(pc + 2))
}

fn exclusive_or(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    match (m.g_int(x), m.g_int(y)) {
        (Some(a), Some(b)) => {
            m.set_reg(z, w(INT, (a ^ b) as u32));
            ok()
        }
        _ => m.guard_fail(),
    }
}

/// complement(Integer, ^NewInteger), 23:ED r_r (pimm.py i_complement):
/// the PIMOS manual's e-builtin.tex 405-419; colodex's test_ex:t
fn complement(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    match m.g_int(x) {
        Some(a) => {
            m.set_reg(y, w(INT, !a as u32));
            ok()
        }
        _ => m.guard_fail(),
    }
}

fn and(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    match (m.g_int(x), m.g_int(y)) {
        (Some(a), Some(b)) => {
            m.set_reg(z, w(INT, (a & b) as u32));
            ok()
        }
        _ => m.guard_fail(),
    }
}

// pimm.py i_or (2026-12-26)
fn or(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    match (m.g_int(x), m.g_int(y)) {
        (Some(a), Some(b)) => {
            m.set_reg(z, w(INT, (a | b) as u32));
            ok()
        }
        _ => m.guard_fail(),
    }
}

fn shift_right(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    match (m.g_int(x), m.g_int(y)) {
        (Some(a), Some(b)) if (0..32).contains(&b) => {
            m.set_reg(z, w(INT, (a as u32) >> b));
            ok()
        }
        _ => m.guard_fail(),
    }
}

fn shift_left(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    match (m.g_int(x), m.g_int(y)) {
        (Some(a), Some(b)) if (0..32).contains(&b) => {
            m.set_reg(z, w(INT, (a as u32) << b));
            ok()
        }
        _ => m.guard_fail(),
    }
}

fn modulo(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    match (m.g_int(x), m.g_int(y)) {
        (Some(a), Some(b)) if b != 0 => {
            let r = a.abs() % b.abs();
            m.set_reg(z, w(INT, (if a < 0 { -r } else { r }) as u32));
            ok()
        }
        _ => m.guard_fail(),
    }
}

fn divide(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    match (m.g_int(x), m.g_int(y)) {
        (Some(a), Some(b)) if b != 0 && !(a == -(1i64 << 31) && b == -1) => {
            let q = a.abs() / b.abs();
            m.set_reg(z, w(INT, (if (a < 0) != (b < 0) { -q } else { q }) as u32));
            ok()
        }
        _ => m.guard_fail(),
    }
}

fn extended_floating_point(m: &mut Machine, _pc: u32, _x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    match m.g_word(y) {
        Some(v) if v.t == EXFLT => unimpl("extended_floating_point of an extended float"),
        _ => m.guard_fail(),
    }
}

fn ext_float_compare(m: &mut Machine, y: u32, z: u32) -> Res {
    let a = m.g_word(y);
    let b = m.g_word(z);
    match (a, b) {
        (Some(a), Some(b)) if a.t == EXFLT && b.t == EXFLT => unimpl("extended floating point comparison"),
        _ => m.guard_fail(),
    }
}

fn extended_floating_point_less_than(m: &mut Machine, _pc: u32, _x: u32, y: u32, z: u32, _c16: u32) -> Res {
    ext_float_compare(m, y, z)
}

fn extended_floating_point_not_less_than(m: &mut Machine, _pc: u32, _x: u32, y: u32, z: u32, _c16: u32) -> Res {
    ext_float_compare(m, y, z)
}

fn floating_point(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    match m.g_word(x) {
        Some(v) if v.k() == FLT => ok(),
        _ => m.guard_fail(),
    }
}

fn atom(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    match m.g_word(x) {
        Some(v) if v.k() == ATOM => ok(),
        _ => m.guard_fail(),
    }
}

fn list(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    match m.g_word(x) {
        Some(v) if v.k() == LIST => ok(),
        _ => m.guard_fail(),
    }
}

fn integer(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    if m.g_int(x).is_none() {
        return m.guard_fail();
    }
    ok()
}

fn subtract(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    match (m.g_int(x), m.g_int(y)) {
        (Some(a), Some(b)) => {
            m.set_reg(z, w(INT, (a - b) as u32));
            ok()
        }
        _ => m.guard_fail(),
    }
}

fn string_element(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    let v = m.g_word(x);
    let i = m.g_int(y);
    let (v, i) = match (v, i) {
        (Some(v), Some(i)) if v.k() == STRG => (v, i),
        _ => return m.guard_fail(),
    };
    match m.string_element(v, i)? {
        None => m.guard_fail(),
        Some(e) => {
            m.set_reg(z, w(INT, e));
            ok()
        }
    }
}

fn string(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    let v = match m.g_word(x) {
        Some(v) if v.k() == STRG => v,
        _ => return m.guard_fail(),
    };
    let (size, n) = m.string_length(v)?;
    m.set_reg(y, w(INT, n));
    m.set_reg(z, w(INT, size));
    ok()
}

// ---- moves and unification ------------------------------------------------
fn put_nil(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    m.set_reg(x, NIL);
    ok()
}

fn put_constant(m: &mut Machine, pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    let c = m.cell(pc + 1);
    m.set_reg(x, c);
    Ok(Next::Jump(pc + 2))
}

fn put_integer(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, c16: u32) -> Res {
    m.set_reg(x, w(INT, sx16(c16) as u32));
    ok()
}

fn put_value(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    let v = m.r(y);
    m.set_reg(x, v);
    ok()
}

fn save(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, c16: u32) -> Res {
    if c16 >= 256 {
        return unimpl(format!("save to work slot {}", c16));
    }
    let v = m.r(x);
    m.set_wk(c16, v);
    ok()
}

fn restore(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, c16: u32) -> Res {
    if c16 >= 256 {
        return unimpl(format!("restore from work slot {}", c16));
    }
    if m.wk.is_none() {
        m.wk = Some(vec![w(INT, 0); 256]);
    }
    let v = m.wk_get(c16);
    m.set_reg(x, v);
    ok()
}

fn put_marked_value(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    let v = marked(m.r(y));
    m.set_reg(y, v);
    m.set_reg(x, v);
    ok()
}

fn put_variable(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    let var = m.new_var()?;
    m.set_reg(x, var);
    m.set_reg(y, var);
    if x == R_VOID || y == R_VOID {
        m.dl_void_add(var);
    }
    ok()
}

fn put_marked_variable(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    let var = m.new_var()?;
    m.set_reg(x, w(REF + 1, var.v));
    m.set_reg(y, w(REF + 1, var.v));
    ok()
}

fn get_constant(m: &mut Machine, pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    let c = m.cell(pc + 1);
    m.unify(m.r(x), c)?;
    Ok(Next::Jump(pc + 2))
}

fn get_integer(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, c16: u32) -> Res {
    m.unify(m.r(x), w(INT, sx16(c16) as u32))?;
    ok()
}

fn get_value(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    m.unify(m.r(x), m.r(y))?;
    ok()
}

fn get_atom(m: &mut Machine, pc: u32, _x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    let v = m.cell(pc).v;
    m.unify(m.r((v >> 24) & 31), w(ATOM, v & 0xffffff))?;
    ok()
}

fn put_atom(m: &mut Machine, pc: u32, _x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    let v = m.cell(pc).v;
    m.set_reg((v >> 24) & 31, w(ATOM, v & 0xffffff));
    ok()
}

fn wait_atom(m: &mut Machine, pc: u32, _x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    let v = m.cell(pc).v;
    match m.g_word((v >> 24) & 31) {
        Some(x) if x.k() == ATOM && x.v == v & 0xffffff => ok(),
        _ => m.guard_fail(),
    }
}

fn get_nil(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    m.unify(m.r(x), NIL)?;
    ok()
}

fn put_list(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    let a = m.alloc(2)?;
    m.set_sp(a);
    m.set_reg(x, w(LIST, a));
    ok()
}

fn put_vector_n(m: &mut Machine, n: u32, x: u32) -> Res {
    let a = m.alloc(n)?;
    m.set_sp(a);
    m.set_reg(x, w(VECT0 + 2 * n + new_vector_mrb(), a));
    ok()
}

fn put_vector(m: &mut Machine, pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    let n = m.cell(pc).v & 0xffff;
    if n < 7 {
        return unimpl(format!("put_vector of {}", n));
    }
    let (wd, a) = m.vnew(n)?;
    m.set_reg(x, wd);
    m.set_sp(a);
    ok()
}

fn put_vector_0(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    m.set_reg(x, w(VECT0, 0));
    ok()
}

fn put_vector_1(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    put_vector_n(m, 1, x)
}
fn put_vector_2(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    put_vector_n(m, 2, x)
}
fn put_vector_3(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    put_vector_n(m, 3, x)
}
fn put_vector_4(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    put_vector_n(m, 4, x)
}
fn put_vector_5(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    put_vector_n(m, 5, x)
}
fn put_vector_6(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    put_vector_n(m, 6, x)
}

fn write_atom(m: &mut Machine, pc: u32, _x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    let v = m.cell(pc).v & 0xffffff;
    m.put(m.sp, w(ATOM, v))?;
    m.sp += 1;
    ok()
}

fn write_integer(m: &mut Machine, pc: u32, _x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    let v = sx24(m.cell(pc).v & 0xffffff);
    m.put(m.sp, w(INT, v as u32))?;
    m.sp += 1;
    ok()
}

fn write_constant(m: &mut Machine, pc: u32, _x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    let c = m.cell(pc + 1);
    m.put(m.sp, c)?;
    m.sp += 1;
    Ok(Next::Jump(pc + 2))
}

fn write_nil(m: &mut Machine, _pc: u32, _x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    m.put(m.sp, NIL)?;
    m.sp += 1;
    ok()
}

fn write_marked_value(m: &mut Machine, pc: u32, x: u32, y: u32, z: u32, c16: u32) -> Res {
    let v = marked(m.r(x));
    m.set_reg(x, v);
    write_value(m, pc, x, y, z, c16)
}

fn write_value(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    m.put(m.sp, m.r(x))?;
    m.sp += 1;
    ok()
}

fn write_variable(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    let var = m.new_var()?;
    m.put(m.sp, var)?;
    m.set_reg(x, var);
    m.sp += 1;
    if x == R_VOID {
        m.dl_void_add(var);
    }
    ok()
}

fn write_marked_variable(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    let var = m.new_var()?;
    m.put(m.sp, w(REF + 1, var.v))?;
    m.set_reg(x, w(REF + 1, var.v));
    m.sp += 1;
    ok()
}

fn wait_vector_n(m: &mut Machine, n: u32, x: u32) -> Res {
    match m.g_word(x) {
        Some(v) if v.k() == VECT0 + 2 * n => {
            m.set_sp(v.v);
            m.sp_single = v.t & 1 == 0;
            ok()
        }
        _ => m.guard_fail(),
    }
}

fn wait_vector(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, c16: u32) -> Res {
    let n = c16;
    if n < 7 {
        return unimpl(format!("wait_vector of {}", n));
    }
    match m.g_word(x) {
        Some(v) if v.k() == VECT0 + 14 && m.vsize(v) == Some(n) => {
            let b = m.vbase(v);
            m.set_sp(b);
            m.sp_single = v.t & 1 == 0;
            ok()
        }
        _ => m.guard_fail(),
    }
}

fn wait_vector_0(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    wait_vector_n(m, 0, x)
}
fn wait_vector_1(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    wait_vector_n(m, 1, x)
}
fn wait_vector_2(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    wait_vector_n(m, 2, x)
}
fn wait_vector_3(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    wait_vector_n(m, 3, x)
}
fn wait_vector_4(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    wait_vector_n(m, 4, x)
}
fn wait_vector_5(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    wait_vector_n(m, 5, x)
}
fn wait_vector_6(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    wait_vector_n(m, 6, x)
}

fn read_variable(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    let t = m.taken(m.sp, m.sp_single, false)?;
    m.set_reg(x, t);
    m.sp += 1;
    ok()
}

fn put_reused_structure(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    let v = m.deref(m.r(y));
    if v.k() == VECT0 + 14 {
        if z < 7 {
            return unimpl(format!("put_reused_structure of {} cells from a long vector", z));
        }
        let (new, a) = m.vnew(z)?;
        m.set_sp(a);
        m.set_reg(x, w(if new_vector_mrb() == 0 { new.t } else { v.t }, new.v));
        return ok();
    }
    let a = m.alloc(z)?;
    m.set_sp(a);
    m.set_reg(x, w(if v.k() == LIST || new_vector_mrb() == 0 { v.k() } else { v.t }, a));
    ok()
}

fn collect_value(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    if m.deadlocks {
        let v = m.deref(m.r(x));
        m.dl_collect(v)?;
    }
    ok()
}

// ---- building and starting goals -------------------------------------------
fn set_value(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    let v = m.r(y);
    m.set_argv(x, v);
    ok()
}

fn set_marked_value(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    let v = marked(m.r(y));
    m.set_reg(y, v);
    m.set_argv(x, v);
    ok()
}

fn set_atom(m: &mut Machine, pc: u32, _x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    let v = m.cell(pc).v;
    m.set_argv(v >> 24, w(ATOM, v & 0xffffff));
    ok()
}

fn calculate_priority_from_minimum(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    m.builtin("calculate_priority_from_minimum", &[x, y], &[], None, |m, v| {
        let n = m.need_int(v[0])?;
        if !(0..=4096).contains(&n) {
            // the Listener's range_overflow message for it has no
            // position (debugger/listener/exception.kl1 129-150)
            return blt_exc(EXC_RANGE_OVERFLOW, BltPos::No, format!("calculate_priority_from_minimum of {}", n));
        }
        if m.prio.is_some() {
            return Ok(vec![w(INT, m.prio_from_minimum(n))]);
        }
        Ok(vec![w(INT, ((PRIO_LOW as i64 + ((PRIO_HIGH - PRIO_LOW) >> 12) as i64 * n) as u64 & M32) as u32)])
    })?;
    ok()
}

fn calculate_priority_from_current(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    m.builtin("calculate_priority_from_current", &[x, y], &[], None, |m, v| {
        let n = m.need_int(v[0])?;
        if !(-4096..=4096).contains(&n) {
            return blt_exc(EXC_RANGE_OVERFLOW, BltPos::No, format!("calculate_priority_from_current of {}", n));
        }
        if m.prio.is_some() {
            return Ok(vec![w(INT, m.prio_from_current(n))]);
        }
        Ok(vec![iw(INT, if n < 0 { 4096 + n } else { 4096 })])
    })?;
    ok()
}

/// current_priority(^Priority, ^Min, ^Max) (22:ea r_r_r,
/// docs/kl1_encoding.md 338; e-builtin.tex 1457-1465: the goal's logical
/// priority and its shoen's range, no suspension, no exception).  With
/// sched.rs's priorities (row 9) the real values (current_priority_sched).
/// OURS, under PE_NATIVE_INJECT=no_prio (or off a System): no ready-queue
/// priorities, and calculate_priority_from_current takes the current
/// priority as 4096, so Priority = 4096, Min = 0, Max = 4096 (the trace prints
/// `@0@4096`, e-listener.tex 4341).  Met first by the Listener's tracer
/// (debugger/listener/tr_driver.kl1 apply_goals; row 7).
fn current_priority(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    if m.prio.is_some() {
        return current_priority_sched(m, x, y, z);
    }
    m.set_reg(x, w(INT, 4096));
    m.set_reg(y, w(INT, 0));
    m.set_reg(z, w(INT, 4096));
    ok()
}

fn system_timer(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    let t = m.timer();
    m.set_reg(x, w(INT, ((t >> 32) & 0xffff) as u32));
    m.set_reg(y, w(INT, t as u32));
    ok()
}

fn set_timer(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    m.builtin("set_timer", &[x, y], &[], None, |m, v| {
        let t = m.need_int(v[0])? as u32;
        if m.alarm_var.is_some() {
            m.alarm_bind(NIL)?;
        }
        let now = m.timer() as u32;
        if Machine::reached(t, now) {
            return Ok(vec![w(INT, now)]);
        }
        let var = m.new_var()?;
        m.alarm_var = Some(var);
        m.alarm_time = Some(t);
        Ok(vec![var])
    })?;
    ok()
}

fn current_node(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    if m.multi {
        return m.pe_current_node(x, y);
    }
    m.set_reg(x, w(INT, 0));
    m.set_reg(y, w(INT, 1));
    ok()
}

fn unbound(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    if m.multi {
        return m.pe_unbound(x, y);
    }
    let v = m.deref(m.r(x));
    let wd;
    if Machine::unbound(v) {
        let (ww, a) = m.vnew(3)?;
        m.put(a, w(INT, 0))?;
        m.put(a + 1, w(INT, v.v))?;
        m.put(a + 2, v)?;
        wd = ww;
    } else {
        let (ww, a) = m.vnew(1)?;
        m.put(a, v)?;
        wd = ww;
    }
    m.set_reg(y, wd);
    ok()
}

fn enqueue_goal_with_priority(m: &mut Machine, pc: u32, x: u32, _y: u32, _z: u32, c16: u32) -> Res {
    let n = m.cell(pc + 1).v >> 24;
    if m.prio.is_some() {
        return m.enqueue_with_priority(pc, x, n, c16);
    }
    if m.r(x).k() != INT {
        return unimpl(format!("enqueue_goal_with_priority {}, {} arguments", m.r(x).repr(), n));
    }
    spread_args(m, n, "enqueue_goal_with_priority")?;
    let a: Vec<W> = m.argv[1..n as usize + 1].to_vec();
    m.record(READY, rel(pc + 2, sx16(c16)), &a, None)?;
    Ok(Next::Jump(pc + 2))
}

fn set_nil(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    m.set_argv(x, NIL);
    ok()
}

fn set_integer(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, c16: u32) -> Res {
    m.set_argv(x, w(INT, sx16(c16) as u32));
    ok()
}

fn set_constant(m: &mut Machine, pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    let c = m.cell(pc + 1);
    m.set_argv(x, c);
    Ok(Next::Jump(pc + 2))
}

fn nop(_m: &mut Machine, _pc: u32, _x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    ok()
}

fn put_structured_constant(m: &mut Machine, pc: u32, x: u32, _y: u32, _z: u32, c16: u32) -> Res {
    let v = m.get(m.load.wrapping_add(rel(pc + 2, sx16(c16))));
    m.set_reg(x, v);
    ok()
}

fn set_variable(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    let var = m.new_var()?;
    m.set_argv(x, var);
    m.set_reg(y, var);
    if y == R_VOID {
        m.dl_void_add(var);
    }
    ok()
}

fn set_marked_variable(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    let var = m.new_var()?;
    m.set_argv(x, w(REF + 1, var.v));
    m.set_reg(y, w(REF + 1, var.v));
    ok()
}

fn enqueue_goal(m: &mut Machine, pc: u32, x: u32, _y: u32, _z: u32, c16: u32) -> Res {
    spread_args(m, x, "enqueue_goal")?;
    let a: Vec<W> = m.argv[1..x as usize + 1].to_vec();
    m.record(READY, rel(pc + 2, sx16(c16)), &a, None)?;
    ok()
}

pub(crate) fn spread_args(m: &mut Machine, x: u32, what: &str) -> R<()> {
    if x > 11 {
        let v = m.argv[11];
        if m.vsize(v) != Some(x - 10) {
            return unimpl(format!("{} {} without its argument vector", what, x));
        }
        let base = m.vbase(v);
        for i in 0..x - 10 {
            let t = m.taken(base + i, false, false)?;
            m.set_argv(11 + i, t);
        }
    }
    Ok(())
}

fn execute(m: &mut Machine, pc: u32, x: u32, _y: u32, _z: u32, c16: u32) -> Res {
    m.reductions += 1;
    m.chain += 1;
    let target = rel(pc + 2, sx16(c16));
    // the slit check (sched.rs): this goal is put back here
    let due = !m.slit && m.slit_due();
    // a yield puts the goal back, and the goal switch counts it then
    // (VPIM klb_control.psl.c 176-194: counted only when not put back)
    if m.prof.is_some() && !m.slit && !due {
        crate::prof::count(m, target, false);
    }
    m.alt = None;
    m.waiting.clear();
    if m.slit {
        return m.yield_goal(target);
    }
    if due {
        return m.slit(x, target);
    }
    Ok(Next::Jump(target))
}

fn execute_external(m: &mut Machine, pc: u32, x: u32, _y: u32, _z: u32, c16: u32) -> Res {
    let target = match external(m, pc, c16, "execute_external", None)? {
        Some(t) => t,
        None => {
            // the call raised undefined_module / undefined_predicate:
            // the handler's goal stands in for it (row 23)
            m.reductions += 1;
            m.chain += 1;
            m.alt = None;
            m.waiting.clear();
            m.ev(|| "E undefined".into());
            return Ok(Next::Done);
        }
    };
    m.reductions += 1;
    m.chain += 1;
    let due = !m.slit && m.slit_due();
    if m.prof.is_some() && !m.slit && !due {
        crate::prof::count(m, target, false);
    }
    m.alt = None;
    m.waiting.clear();
    if m.slit {
        return m.yield_goal(target);
    }
    if due {
        return m.slit(x, target);
    }
    Ok(Next::Jump(target))
}

fn enqueue_goal_external(m: &mut Machine, pc: u32, x: u32, _y: u32, _z: u32, c16: u32) -> Res {
    spread_args(m, x, "enqueue_goal_external")?;
    let a: Vec<W> = m.argv[1..x as usize + 1].to_vec();
    if let Some(t) = external(m, pc, c16, "enqueue_goal_external", Some(&a))? {
        m.record(READY, t, &a, None)?;
    }
    ok()
}

/// the predicate an external call goes to, or None when the call
/// raised undefined_module (the module field holds the linker's
/// {_, Package, Module} vector of a link left undone, `!link_error
/// warning`) or undefined_predicate (the module has no such entry).
/// HELD, the Info: `kernel/builtin/excpt_tbl.kl1` 51-52, 155-171,
/// {Pe, Mod, Offs, {{PacName, ModName, Pred, Arity}, ArgV}} and
/// {Pe, Mod, Offs, {{Mod1, Pred, Arity}, ArgV}}, code 7 (tag bit 23,
/// VPIM `_RESERVED_1_EXCP` 0x00800000); the manual's report,
/// e-listener.tex 6433-6450.  OURS: Pred and Arity read from the key
/// `{atom, arity << 24 | name + arity}` (pimm_semantics.md
/// execute_external); the vector's second and third elements taken as
/// the package and the module (the third is the descriptor's module
/// name, e + 3); ArgV the arguments (execute: the registers, enqueue:
/// the goal's).  With no shoen running it stays a refusal.
fn external(m: &mut Machine, pc: u32, c16: u32, what: &str, args: Option<&[W]>) -> R<Option<u32>> {
    let e = m.load.wrapping_add(rel(pc + 2, sx16(c16)));
    if m.get(e) != w(INT, 0) {
        return unimpl(format!("{}: a filled cache field", what));
    }
    let via = m.get(e + 1);
    let head = m.deref(via);
    let key = m.get(e + 2);
    let arity = key.v >> 24;
    let pred = w(ATOM, (key.v & 0xffffff).wrapping_sub(arity));
    if via.k() != REF || head.t != MOD {
        if m.shoen == 0 || m.vsize(head) != Some(3) || key.t != ATOM {
            return unimpl(format!("{}: the module field", what));
        }
        let b = m.vbase(head);
        let pac = m.deref(m.get(b + 1));
        let md = m.deref(m.get(b + 2));
        let first = [pac, md, pred, w(INT, arity)];
        m.undefined_call(pc, &first, arity, args)?;
        return Ok(None);
    }
    match entry(m, head.v, key) {
        None => {
            if m.shoen == 0 || key.t != ATOM {
                return unimpl(format!("{}: no such predicate", what));
            }
            let first = [w(MOD, head.v), pred, w(INT, arity)];
            m.undefined_call(pc, &first, arity, args)?;
            Ok(None)
        }
        Some(t) => Ok(Some(t.wrapping_sub(m.load))),
    }
}

pub fn entry(m: &Machine, a: u32, key: W) -> Option<u32> {
    let table = a + 2 + m.get(a + 1).v;
    let slot = table + 1 + (key.v & m.get(table).v);
    let s = m.get(slot);
    if s.t == INT {
        for k in 0..s.v >> 16 {
            let p = slot + (s.v & 0xffff) + 2 * k;
            if m.get(p) == key {
                return Some(p + 1 + m.get(p + 1).v);
            }
        }
    }
    None
}

fn proceed(m: &mut Machine, _pc: u32, _x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    m.chain += 1;
    m.ev(|| "E done".into());
    Ok(Next::Done)
}

fn b_add(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    m.builtin("b_add", &[x, y, z], &[], None, |m, v| {
        Ok(vec![w(INT, int32(m.need_int(v[0])? + m.need_int(v[1])?, "add")?)])
    })?;
    ok()
}

/// a 32-bit result, or integer_overflow (VPIM kblt_b_integer_add /
/// subtract "p_IfOverflow"; e-builtin.tex add, subtract: "If an
/// overflow occurs", Exception)
fn int32(r: i64, what: &str) -> R<u32> {
    if !(-(1i64 << 31)..1i64 << 31).contains(&r) {
        return blt_exc(EXC_INTEGER_OVERFLOW, BltPos::No, format!("built-in exception: {} overflow", what));
    }
    Ok(r as u32)
}

fn b_subtract(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    m.builtin("b_subtract", &[x, y, z], &[], None, |m, v| {
        Ok(vec![w(INT, int32(m.need_int(v[0])? - m.need_int(v[1])?, "subtract")?)])
    })?;
    ok()
}

fn b_multiply(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    m.builtin("b_multiply", &[x, y, z], &[], None, |m, v| {
        let p = m.need_int(v[0])? * m.need_int(v[1])?;
        if !(-(1i64 << 31)..1i64 << 31).contains(&p) {
            return blt_exc(EXC_INTEGER_OVERFLOW, BltPos::No, "built-in exception: multiply overflow");
        }
        Ok(vec![w(INT, p as u32)])
    })?;
    ok()
}

fn b_divide(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    m.builtin("b_divide", &[x, y, z], &[], None, |m, v| {
        let (a, b) = (m.need_int(v[0])?, m.need_int(v[1])?);
        if b == 0 {
            return blt_exc(EXC_ZERO_DIVISION, BltPos::No, format!("built-in exception: divide {} by {}", a, b));
        }
        if a == -(1i64 << 31) && b == -1 {
            return blt_exc(EXC_INTEGER_OVERFLOW, BltPos::No, format!("built-in exception: divide {} by {}", a, b));
        }
        let q = a.abs() / b.abs();
        Ok(vec![w(INT, (if (a < 0) != (b < 0) { -q } else { q }) as u32)])
    })?;
    ok()
}

fn b_modulo(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    m.builtin("b_modulo", &[x, y, z], &[], None, |m, v| {
        let (a, b) = (m.need_int(v[0])?, m.need_int(v[1])?);
        if b == 0 {
            return blt_exc(EXC_ZERO_DIVISION, BltPos::No, "built-in exception: modulo by 0");
        }
        let r = a.abs() % b.abs();
        Ok(vec![w(INT, (if a < 0 { -r } else { r }) as u32)])
    })?;
    ok()
}

fn b_and(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    m.builtin("b_and", &[x, y, z], &[], None, |m, v| {
        Ok(vec![w(INT, (m.need_int(v[0])? & m.need_int(v[1])?) as u32)])
    })?;
    ok()
}

fn b_exclusive_or(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    m.builtin("b_exclusive_or", &[x, y, z], &[], None, |m, v| {
        Ok(vec![w(INT, (m.need_int(v[0])? ^ m.need_int(v[1])?) as u32)])
    })?;
    ok()
}

fn b_or(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    m.builtin("b_or", &[x, y, z], &[], None, |m, v| {
        Ok(vec![w(INT, (m.need_int(v[0])? | m.need_int(v[1])?) as u32)])
    })?;
    ok()
}

fn b_shift_left(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    m.builtin("b_shift_left", &[x, y, z], &[], None, |m, v| {
        let n = m.need_int(v[1])?;
        if !(0..32).contains(&n) {
            // VPIM kblt_b_integer_shift_left/right: range_overflow at
            // the second operand (its position 1, 0-origin)
            return blt_exc(EXC_RANGE_OVERFLOW, BltPos::At(2), format!("built-in exception: shift count {}", n));
        }
        Ok(vec![w(INT, (m.need_int(v[0])? as u32) << n)])
    })?;
    ok()
}

fn b_shift_right(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    m.builtin("b_shift_right", &[x, y, z], &[], None, |m, v| {
        let n = m.need_int(v[1])?;
        if !(0..32).contains(&n) {
            // VPIM kblt_b_integer_shift_left/right: range_overflow at
            // the second operand (its position 1, 0-origin)
            return blt_exc(EXC_RANGE_OVERFLOW, BltPos::At(2), format!("built-in exception: shift count {}", n));
        }
        Ok(vec![w(INT, (m.need_int(v[0])? as u32) >> n)])
    })?;
    ok()
}

fn change_element_size(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    m.builtin("change_element_size", &[x, y, z], &[], None, |m, v| {
        let (size, elems) = m.need_string(v[0])?;
        let new = m.need_int(v[1])?;
        // 1, 8, 16 or 32 (HELD-SOURCE VPIM klb_body_blt_struct.psl.c
        // 3569-3577: any other integer is an exception); 1 is what
        // bignum:shift_right asks for (the clock's day count, row 11)
        if !matches!(new, 1 | 8 | 16 | 32) {
            return blt_exc(EXC_RANGE_OVERFLOW, BltPos::At(2), format!("change_element_size to {}", new));
        }
        let new = new as u32;
        let mut out = vec![];
        if new > size {
            let per = (new / size) as usize;
            let mut el = elems.clone();
            let padn = (per - el.len() % per) % per;
            el.extend(std::iter::repeat(0).take(padn));
            for ch in el.chunks(per) {
                let mut x: u64 = 0;
                for e in ch {
                    x = x << size | *e as u64;
                }
                out.push(x as u32);
            }
        } else {
            let per = size / new;
            for e in &elems {
                for k in 0..per {
                    out.push(((*e as u64 >> (new * (per - 1 - k))) & ((1u64 << new) - 1)) as u32);
                }
            }
        }
        Ok(vec![m.make_string(new, &out)?])
    })?;
    ok()
}

fn string_op(op: u32, a: u32, b: u32) -> u32 {
    match op {
        0 => 0,
        1 => a & b,
        2 => !a & b,
        3 => b,
        4 => a & !b,
        5 => a,
        6 => a ^ b,
        7 => a | b,
        8 => !(a | b),
        9 => !(a ^ b),
        10 => !a,
        11 => !a | b,
        12 => !b,
        13 => a | !b,
        14 => !(a & b),
        _ => 0xffff_ffff,
    }
}

fn string_operation(m: &mut Machine, pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    let w4 = m.cell(pc + 1).v >> 24;
    m.builtin("string_operation", &[x, y, z, w4], &[], Some(|m, v| {
        if matches!(m.vsize(v[1]), Some(3..=5)) {
            m.unbound_elements(v[1])
        } else {
            Ok(vec![])
        }
    }), |m, v| {
        let op = m.need_int(v[0])?;
        let vv = v[1];
        let n = m.vsize(vv);
        // of three: the unary form; of four: the shifting one, Str1 against
        // itself from Pos2 (pimm.py i_string_operation)
        if !matches!(n, Some(3..=5)) || !(0..=15).contains(&op) {
            return unimpl(format!("string_operation {} on {}", op, vv.repr()));
        }
        let n = n.unwrap();
        let base = m.vbase(vv);
        let mut e: Vec<W> = (0..n).map(|i| m.deref(m.get(base + i))).collect();
        if e.len() == 3 {
            e.push(e[0]);
        }
        if e.len() == 4 {
            e.push(e[1]);
        }
        let p1 = m.need_int(e[0])?;
        let cnt = m.need_int(e[2])?;
        let p2 = m.need_int(e[3])?;
        let (size1, s1) = m.need_string(e[1])?;
        let (size2, s2) = m.need_string(e[4])?;
        if size1 != size2 || p1.min(cnt).min(p2) < 0 || p1 + cnt > s1.len() as i64 || p2 + cnt > s2.len() as i64 {
            return blt_exc(if size1 != size2 { EXC_ILLEGAL_INPUT } else { EXC_OUT_OF_BOUNDS },
                           if size1 != size2 { BltPos::At(1) } else { BltPos::No },
                           "built-in exception: string_operation");
        }
        let mask: u64 = (1u64 << size1) - 1;
        let per = 32 / size1;
        let new = m.make_string(size1, &s1)?;
        for i in 0..cnt {
            let j = (p1 + i) as u32;
            let a = new.v + 1 + j / per;
            let sh = size1 * (per - 1 - j % per);
            let wv = m.get(a).v as u64;
            let r = string_op(op as u32, s1[j as usize], s2[(p2 + i) as usize]) as u64 & mask;
            let nv = (wv & !(mask << sh) & M32) | r << sh;
            m.put(a, w(INT, nv as u32))?;
        }
        Ok(vec![new, e[4]])
    })?;
    Ok(Next::Jump(pc + 2))
}

// ---- bignums (32-bit limbs, most significant first) --------------------------
fn limbs_cmp(a: &[u32], b: &[u32]) -> std::cmp::Ordering {
    // as Python compares the integers the limbs make (no leading 0 limbs
    // when both are normalized; compared by value here)
    let ta: Vec<u32> = a.iter().copied().skip_while(|x| *x == 0).collect();
    let tb: Vec<u32> = b.iter().copied().skip_while(|x| *x == 0).collect();
    ta.len().cmp(&tb.len()).then_with(|| ta.cmp(&tb))
}

fn limbs_add(a: &[u32], b: &[u32]) -> Vec<u32> {
    let n = a.len().max(b.len());
    let mut out = vec![0u32; n + 1];
    let mut carry = 0u64;
    for i in 0..n {
        let x = if i < a.len() { a[a.len() - 1 - i] as u64 } else { 0 };
        let y = if i < b.len() { b[b.len() - 1 - i] as u64 } else { 0 };
        let s = x + y + carry;
        out[n - i] = s as u32;
        carry = s >> 32;
    }
    out[0] = carry as u32;
    out
}

/// a - b for a >= b, len(a) limbs
fn limbs_sub(a: &[u32], b: &[u32]) -> Vec<u32> {
    let n = a.len();
    let mut out = vec![0u32; n];
    let mut borrow = 0i64;
    for i in 0..n {
        let x = a[n - 1 - i] as i64;
        let y = if i < b.len() { b[b.len() - 1 - i] as i64 } else { 0 };
        let mut d = x - y - borrow;
        if d < 0 {
            d += 1 << 32;
            borrow = 1;
        } else {
            borrow = 0;
        }
        out[n - 1 - i] = d as u32;
    }
    out
}

fn multiply_bignum_word(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    m.builtin("multiply_bignum_word", &[x, y, z], &[], None, |m, v| {
        let big = v[0];
        let (size, elems) = m.need_string(big)?;
        let yv = m.need_int(v[1])? as u32 as u64;
        if size != 32 || (!elems.is_empty() && elems[0] == 0) {
            let head: Vec<String> = elems.iter().take(2).map(|e| e.to_string()).collect();
            return blt_exc(EXC_ILLEGAL_INPUT, BltPos::At(1), format!("built-in exception: multiply_bignum_word of [{}]", head.join(", ")));
        }
        if elems.is_empty() {
            return Ok(vec![big]);
        }
        // p = v * yv, limbs most significant first, one more limb
        let l = elems.len();
        let mut p = vec![0u32; l + 1];
        let mut carry = 0u64;
        for i in 0..l {
            let t = elems[l - 1 - i] as u64 * yv + carry;
            p[l - i] = t as u32;
            carry = t >> 32;
        }
        p[0] = carry as u32;
        let n = if yv == 0 { 0 } else { l + if p[0] != 0 { 1 } else { 0 } };
        let out = m.new_string(n as i64, 32)?;
        for i in (0..n).rev() {
            // (p >> (32 * (n - 1 - i))) & M32: the limb n - 1 - i from the end
            let limb = p[l + 1 - 1 - (n - 1 - i)];
            m.put(out.v + 1 + i as u32, w(INT, limb))?;
        }
        Ok(vec![out])
    })?;
    ok()
}

fn bignum_order(m: &mut Machine, x: u32, y: u32) -> R<Option<i32>> {
    let a = m.g_word(x);
    let b = m.g_word(y);
    let (a, b) = match (a, b) {
        (Some(a), Some(b)) => (a, b),
        _ => return Ok(None),
    };
    let mut nums = vec![];
    for v in [a, b] {
        if v.k() != STRG || (m.get(v.v).v >> 24) & 7 != 5 {
            return Ok(None);
        }
        let (_, e) = m.string(v)?;
        if !e.is_empty() && e[0] == 0 {
            return Ok(None);
        }
        nums.push(e);
    }
    let (ea, eb) = (&nums[0], &nums[1]);
    if ea.len() != eb.len() {
        return Ok(Some(if ea.len() < eb.len() { -1 } else { 1 }));
    }
    Ok(Some(match ea.cmp(eb) {
        std::cmp::Ordering::Less => -1,
        std::cmp::Ordering::Equal => 0,
        std::cmp::Ordering::Greater => 1,
    }))
}

fn bignum_less_than(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    match bignum_order(m, x, y)? {
        Some(o) if o < 0 => ok(),
        _ => m.guard_fail(),
    }
}

fn bignum_not_less_than(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    match bignum_order(m, x, y)? {
        Some(o) if o >= 0 => ok(),
        _ => m.guard_fail(),
    }
}

fn string_order(m: &mut Machine, x: u32, y: u32) -> R<Option<i32>> {
    let a = m.g_word(x);
    let b = m.g_word(y);
    let (a, b) = match (a, b) {
        (Some(a), Some(b)) => (a, b),
        _ => return Ok(None),
    };
    if a.k() != STRG || b.k() != STRG {
        return Ok(None);
    }
    let (da, db) = (m.get(a.v).v, m.get(b.v).v);
    let (ta, tb) = ((da >> 24) & 7, (db >> 24) & 7);
    if ta != tb {
        return Ok(Some(if ta < tb { -1 } else { 1 }));
    }
    let (na, nb) = (da & 0xffffff, db & 0xffffff);
    for i in 0..na.min(nb) {
        let (wa, wb) = (m.get(a.v + 1 + i).v, m.get(b.v + 1 + i).v);
        if wa != wb {
            return Ok(Some(if wa < wb { -1 } else { 1 }));
        }
    }
    if na != nb {
        return Ok(Some(if na < nb { -1 } else { 1 }));
    }
    let la = m.string_length(a)?.1;
    let lb = m.string_length(b)?.1;
    Ok(Some((la > lb) as i32 - (la < lb) as i32))
}

fn string_less_than(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    match string_order(m, x, y)? {
        Some(o) if o < 0 => ok(),
        _ => m.guard_fail(),
    }
}

fn string_not_less_than(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    match string_order(m, x, y)? {
        Some(o) if o >= 0 => ok(),
        _ => m.guard_fail(),
    }
}

fn add_bignum(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    m.builtin("add_bignum", &[x, y, z], &[], None, |m, v| {
        let (bx, by) = (v[0], v[1]);
        let (sx, ex) = m.need_string(bx)?;
        let (sy, ey) = m.need_string(by)?;
        if sx != 32 || sy != 32 || (!ex.is_empty() && ex[0] == 0) || (!ey.is_empty() && ey[0] == 0) {
            let p = if sx != 32 || (!ex.is_empty() && ex[0] == 0) { 1 } else { 2 };
            return blt_exc(EXC_ILLEGAL_INPUT, BltPos::At(p), "built-in exception: add_bignum (not normalized)");
        }
        if ex.is_empty() {
            return Ok(vec![by]);
        }
        if ey.is_empty() {
            return Ok(vec![bx]);
        }
        let nl = ex.len().max(ey.len());
        let s = limbs_add(&ex, &ey); // nl + 1 limbs
        let extra = if s[0] != 0 { 1 } else { 0 };
        let out = m.new_string((nl + extra) as i64, 32)?;
        for i in (0..nl).rev() {
            m.put(out.v + 1 + i as u32 + extra as u32, w(INT, s[1 + i]))?;
        }
        if extra != 0 {
            m.put(out.v + 1, w(INT, 1))?;
        }
        Ok(vec![out])
    })?;
    ok()
}

fn subtract_bignum(m: &mut Machine, pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    let w4 = m.cell(pc + 1).v >> 24;
    m.builtin("subtract_bignum", &[x, y, z, w4], &[], None, |m, v| {
        let (bx, by) = (v[0], v[1]);
        let (sx, ex) = m.need_string(bx)?;
        let (sy, ey) = m.need_string(by)?;
        if sx != 32 || sy != 32 || (!ex.is_empty() && ex[0] == 0) || (!ey.is_empty() && ey[0] == 0) {
            let p = if sx != 32 || (!ex.is_empty() && ex[0] == 0) { 1 } else { 2 };
            return blt_exc(EXC_ILLEGAL_INPUT, BltPos::At(p), "built-in exception: subtract_bignum (not normalized)");
        }
        if ey.is_empty() {
            return Ok(vec![w(INT, 0), bx]);
        }
        if ex.is_empty() {
            return Ok(vec![w(INT, 1), by]);
        }
        let c = limbs_cmp(&ex, &ey);
        if c == std::cmp::Ordering::Equal {
            let s = m.new_string(0, 32)?;
            return Ok(vec![w(INT, 0), s]);
        }
        let borrow = c == std::cmp::Ordering::Less;
        let n = if borrow { ey.len() } else { ex.len() };
        let d = if borrow { limbs_sub(&ey, &ex) } else { limbs_sub(&ex, &ey) };
        // words: d as n limbs (d has the longer operand's length = n)
        let words: Vec<u32> = d[d.len() - n..].to_vec();
        let k = words.iter().position(|x| *x != 0).unwrap();
        let out = m.new_string((n - k) as i64, 32)?;
        for i in (k..n).rev() {
            m.put(out.v + 1 + (i - k) as u32, w(INT, words[i]))?;
        }
        Ok(vec![w(INT, borrow as u32), out])
    })?;
    Ok(Next::Jump(pc + 2))
}

fn add_extended(m: &mut Machine, pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    let w4 = m.cell(pc + 1).v >> 24;
    m.builtin("add_extended", &[x, y, z, w4], &[], None, |m, v| {
        let s = (m.need_int(v[0])? as u32 as u64) + (m.need_int(v[1])? as u32 as u64);
        Ok(vec![w(INT, (s >> 32) as u32), w(INT, s as u32)])
    })?;
    Ok(Next::Jump(pc + 2))
}

fn subtract_extended(m: &mut Machine, pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    let w4 = m.cell(pc + 1).v >> 24;
    m.builtin("subtract_extended", &[x, y, z, w4], &[], None, |m, v| {
        let a = m.need_int(v[0])? as u32;
        let b = m.need_int(v[1])? as u32;
        Ok(vec![w(INT, (a < b) as u32), w(INT, a.wrapping_sub(b))])
    })?;
    Ok(Next::Jump(pc + 2))
}

fn multiply_extended(m: &mut Machine, pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    let w4 = m.cell(pc + 1).v >> 24;
    m.builtin("multiply_extended", &[x, y, z, w4], &[], None, |m, v| {
        let p = (m.need_int(v[0])? as u32 as u64) * (m.need_int(v[1])? as u32 as u64);
        Ok(vec![w(INT, (p >> 32) as u32), w(INT, p as u32)])
    })?;
    Ok(Next::Jump(pc + 2))
}

fn divide_extended(m: &mut Machine, pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    let wd = m.cell(pc + 1).v;
    m.builtin("divide_extended", &[x, y, z, wd >> 24, wd >> 16 & 0xff], &[], None, |m, v| {
        let h = m.need_int(v[0])? as u32 as u64;
        let lo = m.need_int(v[1])? as u32 as u64;
        let d = m.need_int(v[2])? as u32 as u64;
        if d == 0 || h >= d {
            // VPIM kblt_b_divide_extended: zero division, else overflow
            return blt_exc(if d == 0 { EXC_ZERO_DIVISION } else { EXC_INTEGER_OVERFLOW }, BltPos::No,
                           format!("built-in exception: divide_extended {}:{} by {}", h, lo, d));
        }
        let n = h << 32 | lo;
        Ok(vec![w(INT, (n / d) as u32), w(INT, (n % d) as u32)])
    })?;
    Ok(Next::Jump(pc + 2))
}

fn new_string(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    m.builtin("new_string", &[x, y, z], &[], None, |m, v| {
        let n = m.need_int(v[0])?;
        let s = m.need_int(v[1])?;
        // e-listener.tex 6562-6570 (Example 33): new_string(S, 10, 64)
        // is range_overflow, printed without a position
        if !matches!(s, 1 | 8 | 16 | 32) || n < 0 {
            return blt_exc(EXC_RANGE_OVERFLOW, BltPos::No, format!("new_string({}, {})", n, s));
        }
        Ok(vec![m.new_string(n, s)?])
    })?;
    ok()
}

fn b_string(m: &mut Machine, pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    let w4 = m.cell(pc + 1).v >> 24;
    m.builtin("b_string", &[x, y, z, w4], &[], None, |m, v| {
        let (size, elems) = m.need_string(v[0])?;
        Ok(vec![w(INT, elems.len() as u32), w(INT, size), v[0]])
    })?;
    Ok(Next::Jump(pc + 2))
}

fn b_string_element(m: &mut Machine, pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    let w4 = m.cell(pc + 1).v >> 24;
    m.builtin("b_string_element", &[x, y, z, w4], &[], None, |m, v| {
        m.need_string(v[0])?;
        let i = m.need_int(v[1])?;
        Ok(vec![m.element(v[0], i)?, v[0]])
    })?;
    Ok(Next::Jump(pc + 2))
}

fn search_character(m: &mut Machine, pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    let wd = m.cell(pc + 1).v;
    let ops = [x, y, z, wd >> 24, wd >> 16 & 0xff, wd >> 8 & 0xff];
    m.builtin("search_character", &ops, &[], None, |m, v| {
        let (size, elems) = m.need_string(v[0])?;
        let a = m.need_int(v[1])?;
        let b = m.need_int(v[2])?;
        let mut c = m.need_int(v[3])?;
        let n = elems.len() as i64;
        if !(0 <= a && a < n && 0 <= b && b < n) {
            return blt_exc(EXC_OUT_OF_BOUNDS, BltPos::At(if 0 <= a && a < n { 3 } else { 2 }),
                           "built-in exception: search_character range");
        }
        if size == 32 {
            c &= 0xffff_ffff;
        } else if !(0 <= c && c < 1i64 << size) {
            return blt_exc(EXC_ILLEGAL_INPUT, BltPos::At(4), "built-in exception: search_character code");
        }
        let step: i64 = if b >= a { 1 } else { -1 };
        let mut i = a;
        while i != b + step {
            if elems[i as usize] as i64 == c {
                return Ok(vec![w(INT, i as u32), v[0]]);
            }
            i += step;
        }
        Ok(vec![w(INT, 0xffff_ffff), v[0]])
    })?;
    Ok(Next::Jump(pc + 2))
}

// ---- the merger ---------------------------------------------------------------
fn merge(m: &mut Machine, pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    let a = m.load.wrapping_add(pc);
    let md = match code_module(m, a) {
        None => return unimpl(format!("merge at {:x}: no module before it", a)),
        Some(md) => md,
    };
    let rec = m.alloc(MERGER_SIZE)?;
    m.put(rec, m.r(x))?;
    m.put(rec + 1, w(GOAL, 1))?;
    m.put(rec + 2, w(FPREC, m.shoen))?;
    m.put(rec + 3, w(MOD, md))?;
    m.put(rec + 4, w(INT, a - md))?;
    if m.deadlocks {
        m.merger_known.push(rec);    // row 15: a batch-GC candidate (gc.rs lost_goals)
    }
    let c = m.alloc(1)?;
    m.put(c, w(MGHOK, rec))?;
    m.set_reg(y, w(REF, c));
    m.counted()?;
    ok()
}

pub fn code_module(m: &Machine, a: u32) -> Option<u32> {
    let mut h = a;
    while m.get0(h).t != PREDH && h as i64 > a as i64 - 0x100000 {
        h -= 1;
    }
    let md = h.wrapping_sub(m.get0(h).v & 0xffffff);
    if m.get0(h).t != PREDH || m.get0(md).t != CDESC {
        return None;
    }
    Some(md)
}

impl Machine {
    /// pimm.py's merger_bind; on a PE, pimm_pe.py's (pe.rs)
    pub fn merger_bind(&mut self, strm: W, x: W) -> R<()> {
        if self.multi {
            return self.pe_merger_bind(strm, x);
        }
        self.merger_bind_base(strm, x)
    }

    /// merger_message's unbound tail when it is not a plain variable:
    /// refused on one machine; a PE takes an external cell (pe.rs)
    pub fn merger_tail_other(&mut self, tref: W, c: u32, cell: W) -> R<Option<W>> {
        if self.multi {
            return self.pe_merger_tail_other(tref, c, cell);
        }
        self.merger_tail_other_base(tref, c, cell)
    }

    pub fn merger_tail_other_base(&mut self, tref: W, c: u32, cell: W) -> R<Option<W>> {
        if cell.k() == HOOK {
            self.merger_wait(tref, w(REF, c))?;
            return Ok(None);
        }
        if cell.t == MGHOK {
            self.merger_merger(w(REF, c), tref)?;
            return Ok(None);
        }
        unimpl(format!("merger: the input's tail {} is not a plain variable: not read on the firmware", cell.repr()))
    }

    /// pimm.py merger_wait (2026-12-27): the merger input strm unified with
    /// the variable var goals wait on, a unifier goal hooked on var.
    /// HELD-SOURCE: VPIM f_Unify_MGHOK_HookGrp_Sub, f_HookUnifier_Sub
    /// (not on several PEs: refused there)
    pub fn merger_wait(&mut self, var: W, strm: W) -> R<()> {
        // the old cell is a path to the variable whichever its MRB (pimm.py)
        let rec = self.get(strm.v).v;
        self.put(strm.v, w(REF | 1, var.v))?;
        let c = self.alloc(1)?;
        self.put(c, w(MGHOK, rec))?;
        // the variable's path MRB on: the merger copies (pimm.py)
        let a = [marked(var), w(REF, c)];
        self.set_argv(1, a[0]);
        self.set_argv(2, a[1]);
        let addr = self.st.stub_merger_unify;
        let g = self.record(SUSPENDED, addr, &a, None)?;
        self.nsusp += 1;
        self.hook(g, var.v)
    }

    /// pimm.py merger_merger (2026-12-27): two merger inputs unified.
    /// HELD-SOURCE: VPIM f_Unify_MGHOK_MGHOK_Sub
    fn merger_merger(&mut self, a: W, b: W) -> R<()> {
        if self.multi {
            return unimpl("two merger inputs unified: not on several PEs");
        }
        if a.v == b.v {
            return Ok(());
        }
        if (a.t | b.t) & 1 == 0 {
            return unimpl("two merger inputs unified, both MRB off: a deadlock");
        }
        let (low, keep) = if a.t & b.t & 1 != 0 {
            let (low, high) = if a.v < b.v { (a, b) } else { (b, a) };
            let other = self.get(high.v);
            self.put(high.v, w(REF | 1, low.v))?;
            let c = self.alloc(1)?;
            self.put(c, other)?;
            (low, w(REF, c))
        } else if a.t & 1 != 0 {
            (a, b)
        } else {
            (b, a)
        };
        let c = self.alloc(1)?;
        let cell = self.get(low.v);
        self.put(c, cell)?;
        self.put(low.v, w(UNDF, 0))?;
        self.merger_wait(low, keep)?;
        self.merger_wait(low, w(REF, c))
    }

    pub fn merger_bind_base(&mut self, strm: W, x: W) -> R<()> {
        let mut c = strm.v;
        let rec = self.get(c).v;
        let mut v = self.deref(x);
        if Machine::unbound(v) {
            let cell = self.get(v.v);
            if v.v == c {
                return Ok(());
            }
            if cell.t == UNDF {
                self.put(v.v, w(REF | (v.t | strm.t) & 1, c))?;
                return Ok(());
            }
            if cell.k() == HOOK {
                return self.merger_wait(v, strm);
            }
            return self.merger_merger(strm, v);
        }
        self.merger_parent_check(rec)?;
        if strm.t & 1 != 0 {
            if v.t < 0x20 {
                v = w(v.t | 1, v.v);
            }
            self.put(c, v)?;
            c = self.alloc(1)?;
            self.put(c, w(MGHOK, rec))?;
        }
        loop {
            let t = v.k();
            if t == LIST {
                match self.merger_message(c, rec, v)? {
                    None => return Ok(()),
                    Some(nv) => {
                        v = nv;
                        continue;
                    }
                }
            }
            if (t == ATOM && v.v == 0) || t == VECT0 {
                return self.merger_close_input(rec);
            }
            if let Some(n) = self.vsize(v) {
                return self.merger_vector(rec, v, n);
            }
            return self.illegal_merger_input(strm, c, rec, v);
        }
    }

    /// a merger input bound to neither a list, [] nor a vector (row 45):
    /// the input takes the value, a new input to the same merger is
    /// made in its place, and exception 8 goes to the shoen running.
    /// HELD, the Info: `excpt_tbl.kl1` 54, 190-196 {Pe, Mod, Offs,
    /// Input, NewInput}, tag bit 24 (VPIM `_ILLEGAL_MERGER_INPUT_EXCP`
    /// 0x01000000); the new input in place of the bad one, VPIM
    /// `functions/f_reduce_exception_handler.psl.c` 523-557 (a new
    /// MGHOK on the merger record, or the old cell reused when its
    /// reference was single); what a handler does with it, the
    /// Listener's `close_merger_input` (`debugger/listener/
    /// exception.kl1` 216-222, 794-796).  OURS: Mod and Offs are the
    /// instruction that bound the input (VPIM gives the merger's own
    /// predicate information); the merger's count of inputs is left as
    /// it is (one input gone, one new).  With no shoen it stays a
    /// refusal.
    fn illegal_merger_input(&mut self, strm: W, c: u32, rec: u32, v: W) -> R<()> {
        let pc = match self.pc {
            Some(p) if self.shoen != 0 => p,
            _ => return unimpl(format!("merger input bound to {}: illegal_merger_input with no shoen", v.repr())),
        };
        let newin = if strm.t & 1 != 0 {
            // merger_bind_base already wrote v and made c a new MGHOK
            w(REF, c)
        } else {
            self.put(c, v)?;
            let ni = self.alloc(1)?;
            self.put(ni, w(MGHOK, rec))?;
            w(REF, ni)
        };
        let (md, offs) = self.blt_site(pc, EXC_ILLEGAL_MERGER_INPUT)?;
        self.exception(EXC_ILLEGAL_MERGER_INPUT, 1u64 << (16 + EXC_ILLEGAL_MERGER_INPUT),
                       vec![Slot::W(w(MOD, md)), Slot::W(w(INT, offs)), Slot::W(v), Slot::W(newin)])
    }

    fn merger_parent_check(&mut self, rec: u32) -> R<()> {
        let p = self.get(rec + 2).v;
        if p == self.shoen || p == 0 {
            return Ok(());
        }
        let st = self.get(p + SH_STATUS).v;
        if st != STARTED {
            return unimpl(format!("merger whose foster parent {:x} is not running (status {}): not decoded", p, st));
        }
        Ok(())
    }

    fn merger_message(&mut self, c: u32, rec: u32, v: W) -> R<Option<W>> {
        let tail_at;
        let out_cons;
        let var;
        let mut tail = w(0, 0);
        let cdr = self.get(v.v + 1).k();
        if v.t & 1 != 0 || cdr == UNDF || cdr == HOOK {
            let cons = v.v;
            let car = self.taken(cons, false, true)?;
            if !self.is_var_tag(self.get(cons + 1).t) {
                let mk = marked(self.get(cons + 1));
                self.put(cons + 1, mk)?;
            }
            let new = self.alloc(2)?;
            self.put(new, car)?;
            var = self.new_var()?;
            self.put(new + 1, var)?;
            tail_at = Some(cons + 1);
            out_cons = new;
        } else {
            let cons = v.v;
            tail = self.get(cons + 1);
            var = self.new_var()?;
            self.put(cons + 1, var)?;
            tail_at = None;
            out_cons = cons;
        }
        let old = self.get(rec);
        self.put(rec, var)?;
        self.merger_output(old, w(LIST, out_cons))?;
        let (tw, marked_path) = match tail_at {
            Some(a) => (self.get(a), true),
            None => (tail, false),
        };
        let tref;
        if tw.t == UNDF || tw.k() == HOOK {
            tref = w(REF | 1, tail_at.unwrap());
        } else {
            tref = self.deref(if marked_path { marked(tw) } else { tw });
        }
        if Machine::unbound(tref) {
            let cell = self.get(tref.v);
            if cell.t != UNDF {
                return self.merger_tail_other(tref, c, cell);
            }
            self.put(tref.v, w(REF | tref.t & 1, c))?;
            return Ok(None);
        }
        Ok(Some(tref))
    }

    /// the merger's output written with x (a new cons or []).  An output
    /// that is an external cell (the stream's reader is on another PE)
    /// is unified through the inter-PE protocol (%unify to its owner),
    /// not overwritten: HELD-SOURCE, VPIM `functions/
    /// f_reduce_merger_unify.psl.c` f_Unify_MGHOK_LIST_Sub, the
    /// `TypeSwitch(D_WorkOutStreamObj)` after "(4) マージャの出力先を得る":
    /// UNDF/EUNDF and the hook group are written in place, every other
    /// cell (`default`) goes to f_UnifyRetryByDcode_Sub, the generic
    /// unifier (native_full_support row 2: before this, the message was
    /// written into the import cell and never reached its reader)
    pub fn merger_output(&mut self, out: W, x: W) -> R<()> {
        let o = self.deref(out);
        if !Machine::unbound(o) {
            // [] on an output that is [] (pimm.py merger_output, HELD-SOURCE)
            if o.k() == ATOM && o.k() == x.k() && o.v == x.v {
                return Ok(());
            }
            if self.multi {
                // bound by the reader itself (alignga's master ends its
                // stream with [], IFS 94, 2026-12-27; then the merger
                // closes it): the same `default` arm, the generic unifier
                // (also f_Unify_MGHOK_NIL_Sub's)
                self.ran("merger output already bound");
                return self.unify(o, x);
            }
            // one machine: a goal that unifies the two, in the current shoen
            let sh = self.shoen;
            return self.merger_goal(sh, o, x);
        }
        if self.get(o.v).t == MGHOK && x.k() == LIST {
            let r = self.get(o.v).v;
            let p = self.get(r + 2).v;
            return self.merger_goal(p, x, w(REF, o.v));
        }
        if self.multi && self.is_ex(o) {
            self.ran("merger output to an external cell");
            return self.unify(o, x);
        }
        self.bind(o, x)
    }

    fn merger_close_input(&mut self, rec: u32) -> R<()> {
        let n = self.get(rec + 1).v.wrapping_sub(1);
        if n != 0 {
            self.put(rec + 1, w(GOAL, n))?;
            return Ok(());
        }
        let o = self.get(rec);
        self.merger_output(o, NIL)?;
        let p = self.get(rec + 2).v;
        self.ended(p, 0)
    }

    fn merger_vector(&mut self, rec: u32, v: W, n: u32) -> R<()> {
        let cnt = self.get(rec + 1).v + n - 1;
        self.put(rec + 1, w(GOAL, cnt))?;
        let base = self.vbase(v);
        let p = self.get(rec + 2).v;
        for i in (0..n).rev() {
            if v.t & 1 != 0 {
                let e = self.get(base + i);
                if !self.is_var_tag(e.t) && marked(e) != e {
                    self.put(base + i, marked(e))?;
                }
            }
            let c = self.alloc(1)?;
            self.put(c, w(MGHOK, rec))?;
            self.merger_goal(p, w(REF | v.t & 1, base + i), w(REF, c))?;
        }
        Ok(())
    }

    fn merger_goal(&mut self, p: u32, a1: W, a2: W) -> R<()> {
        let sh = self.shoen;
        self.shoen = p;
        self.set_argv(1, a1);
        self.set_argv(2, a2);
        let addr = self.st.stub_merger_unify;
        let r = self.record(READY, addr, &[a1, a2], None);
        self.shoen = sh;
        r?;
        Ok(())
    }
}

fn unify_step(m: &mut Machine, pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    if pc != m.st.stub_unify_step {
        return unimpl(format!("unify_step at {}", pc));
    }
    let (a, b, i) = (m.r(x), m.r(y), m.r(z).v);
    let n;
    let (ba, bb);
    if a.k() == VECT0 + 14 {
        n = m.vsize(a).unwrap();
        let nb = m.vsize(b);
        if nb != Some(n) {
            return Err(unify_fail(format!("unify of vectors of {} and {}", n,
                                          nb.map(|x| x.to_string()).unwrap_or("None".into())), a, b));
        }
        ba = m.vbase(a);
        bb = m.vbase(b);
    } else {
        n = if a.k() == LIST { 2 } else { (a.k() - VECT0) >> 1 };
        ba = a.v;
        bb = b.v;
    }
    if i == n {
        return ok();
    }
    let ea = m.taken(ba + i, a.t & 1 == 0, false)?;
    let eb = m.taken(bb + i, b.t & 1 == 0, false)?;
    m.set_reg(z, w(INT, i + 1));
    m.unify(ea, eb)?;
    Ok(Next::Jump(pc))
}

fn new_instruction(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    m.builtin("new_instruction", &[x, y, z], &[], None, |m, v| {
        let t = m.need_int(v[0])?;
        if !((0..=3).contains(&t) || (0x20..=0xff).contains(&t)) {
            return unimpl(format!("new_instruction with tag {:x}", t));
        }
        Ok(vec![w(t as u32, m.need_int(v[1])? as u32)])
    })?;
    ok()
}

fn new_module(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    m.builtin("new_module", &[x, y], &[], None, |m, v| {
        let vv = v[0];
        let n = match m.vsize(vv) {
            None | Some(0) => return unimpl(format!("new_module of {}", vv.repr())),
            Some(n) => n,
        };
        let base = m.vbase(vv);
        let e0 = m.get(base);
        if e0.k() != INT || e0.v != (6 << 24 | (n - 1)) {
            return unimpl(format!("new_module: element 0 is {}", e0.repr()));
        }
        let a = m.alloc(n)?;
        m.put(a, w(CDESC, e0.v))?;
        for i in 1..n {
            let c = m.get(base + i);
            if m.is_var_tag(c.t) {
                return unimpl(format!("new_module: element {} is unbound in place", i));
            }
            m.put(a + i, c)?;
        }
        Ok(vec![w(MOD, a)])
    })?;
    ok()
}

fn predicate_to_code(m: &mut Machine, pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    let w4 = m.cell(pc + 1).v >> 24;
    m.builtin("predicate_to_code", &[x, y, z, w4], &[], None, |m, v| {
        let (md, name, arity) = (v[0], v[1], v[2]);
        let n = m.need_int(arity)?;
        if md.t != MOD || name.k() != ATOM || !(0..=255).contains(&n) {
            // e-listener.tex 6554-6560 (Example 32): a first argument
            // not a module is illegal_input_at_arg1
            let p = if md.t != MOD { 1 } else if name.k() != ATOM { 2 } else { 3 };
            return blt_exc(EXC_ILLEGAL_INPUT, BltPos::At(p),
                           format!("built-in exception: predicate_to_code({}, {}, {})", md.repr(), name.repr(), arity.repr()));
        }
        let key = w(ATOM, (n as u32) << 24 | (name.v.wrapping_add(n as u32)) & 0xffffff);
        if let Some(code) = entry(m, md.v, key) {
            return Ok(vec![w(COD, code)]);
        }
        let (ww, a) = m.vnew(3)?;
        m.put(a, md)?;
        m.put(a + 1, name)?;
        m.put(a + 2, arity)?;
        Ok(vec![ww])
    })?;
    Ok(Next::Jump(pc + 2))
}

/// apply's most arguments (OURS): the argument registers from the second on.
/// 16 until 2026-12-27; QUIXOTE (IFS No.11) applies a predicate of 20
const APPLY_MAX: u32 = 31;

fn apply(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    m.builtin("apply", &[x, y], &[], None, |m, v| {
        let (code, args) = (v[0], v[1]);
        let n = m.vsize(args);
        let head = if code.t == COD { Some(m.get(code.v - 2)) } else { None };
        let ok_ = match (head, n) {
            (Some(h), Some(n)) => h.t == PREDH && n <= APPLY_MAX && n == h.v >> 24,
            _ => false,
        };
        if !ok_ {
            let text = format!("built-in exception: apply({}, {})", code.repr(), args.repr());
            // VPIM kblt_b_apply: illegal_input (Code not a code, ArgV
            // not a vector), arity_mismatch; more than APPLY_MAX arguments is
            // this model's limit, still refused
            return match (head, n) {
                (Some(h), _) if h.t != PREDH => unimpl(text),
                (None, _) => blt_exc(EXC_ILLEGAL_INPUT, BltPos::At(1), text),
                (_, None) => blt_exc(EXC_ILLEGAL_INPUT, BltPos::At(2), text),
                (Some(h), Some(k)) if k != h.v >> 24 => blt_exc(EXC_ARITY_MISMATCH, BltPos::No, text),
                _ => unimpl(text),
            };
        }
        let n = n.unwrap();
        let base = if n != 0 { m.vbase(args) } else { 0 };
        for i in 0..n {
            let t = m.taken(base + i, args.t & 1 == 0, false)?;
            m.set_argv(i + 1, t);
        }
        let a: Vec<W> = m.argv[1..n as usize + 1].to_vec();
        m.record(READY, code.v.wrapping_sub(m.load), &a, None)?;
        Ok(vec![])
    })?;
    ok()
}

/// apply_tracing(Code, ArgV, TraceId) (22:f8 r_r_r, docs/kl1_encoding.md
/// 352): a goal of Code with ArgV's elements, enqueued in trace mode.
/// HELD-SOURCE, its checks: VPIM interpreter/klb_body_blt_cont.psl.c
/// kblt_b_apply_tracing (Code or ArgV unbound: suspend; Code not a code,
/// ArgV not a vector: illegal_input; the arity: arity_mismatch), as
/// apply.  OURS, the traced goal: a goal of this built-in's own stub
/// with the three arguments, which the goal switch runs in trace mode
/// (trace.rs; native_full_support row 7).  In trace mode it is itself
/// recorded as a built-in (Machine::builtin), as VPIM does.
fn apply_tracing(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    m.builtin("apply_tracing", &[x, y, z], &[2], None, |m, v| {
        let (code, args) = (v[0], v[1]);
        let n = m.vsize(args);
        let head = if code.t == COD { Some(m.get(code.v - 2)) } else { None };
        let text = format!("built-in exception: apply_tracing({}, {})", code.repr(), args.repr());
        match (head, n) {
            (None, _) => return blt_exc(EXC_ILLEGAL_INPUT, BltPos::At(1), text),
            (_, None) => return blt_exc(EXC_ILLEGAL_INPUT, BltPos::At(2), text),
            (Some(h), Some(k)) if h.t == PREDH && k != h.v >> 24 => return blt_exc(EXC_ARITY_MISMATCH, BltPos::No, text),
            (Some(h), _) if h.t != PREDH => return unimpl(text),
            _ => {}
        }
        let id = m.r(z);
        let stub = m.st.stub_apply_tracing;
        m.record(READY, stub, &[code, args, id], None)?;
        Ok(vec![])
    })?;
    ok()
}

/// apply_spying(Code, ArgV, SpiedCodeVect, SpyId) (22:f9 r4,
/// docs/kl1_encoding.md 353): a goal of Code with ArgV's elements,
/// enqueued in spy mode.  HELD-SOURCE, its checks: VPIM
/// interpreter/klb_body_blt_cont.psl.c kblt_b_apply_spying and
/// functions/f_reduce_spy_handler.psl.c f_CheckAcceptableSpiedCodeVect_Sub
/// (a size that is a multiple of 3; module and predicate positions an
/// atom or the integer 0, the arity an integer or the atom 0; else
/// illegal_input, as a Code that is not a code or an ArgV that is not a
/// vector; the arity: arity_mismatch).  OURS, the goal in spy mode: a
/// goal of this built-in's own stub with the four arguments (trace.rs;
/// native_full_support row 7).
fn apply_spying(m: &mut Machine, pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    let w4 = m.cell(pc + 1).v >> 24;
    m.builtin("apply_spying", &[x, y, z, w4], &[3], None, |m, v| {
        let (code, args, scv) = (v[0], v[1], v[2]);
        let n = m.vsize(args);
        let head = if code.t == COD { Some(m.get(code.v - 2)) } else { None };
        let text = format!("built-in exception: apply_spying({}, {}, {})", code.repr(), args.repr(), scv.repr());
        match (head, n) {
            (None, _) => return blt_exc(EXC_ILLEGAL_INPUT, BltPos::At(1), text),
            (_, None) => return blt_exc(EXC_ILLEGAL_INPUT, BltPos::At(2), text),
            (Some(h), Some(k)) if h.t == PREDH && k != h.v >> 24 => return blt_exc(EXC_ARITY_MISMATCH, BltPos::No, text),
            (Some(h), _) if h.t != PREDH => return unimpl(text),
            _ => {}
        }
        if !m.spy_vector_ok(scv) {
            return blt_exc(EXC_ILLEGAL_INPUT, BltPos::At(3), text);
        }
        let id = m.r(w4);
        let stub = m.st.stub_apply_spying;
        m.record(READY, stub, &[code, args, scv, id], None)?;
        Ok(vec![])
    })?;
    Ok(Next::Jump(pc + 2))
}

// ---- the shoen -------------------------------------------------------------
fn create_shoen(m: &mut Machine, pc: u32, x: u32, y: u32, z: u32, c16: u32) -> Res {
    create_shoen_kind(m, pc, x, y, z, c16, false)
}

/// create_profiling_shoen (22:FA, r7; inst_tab.kl1 360, HELD): a
/// create_shoen whose shoen counts (prof.rs).  It waits on its own stub
/// (asm/pimm_stubs.py builds one from bltdir's 'iiiiioo' row)
fn create_profiling_shoen(m: &mut Machine, pc: u32, x: u32, y: u32, z: u32, c16: u32) -> Res {
    create_shoen_kind(m, pc, x, y, z, c16, true)
}

/// shoen_profile(Sh, NewSh) (22:FB, r_r; inst_tab.kl1 362, HELD)
fn shoen_profile(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    m.builtin("shoen_profile", &[x, y], &[], None, |m, v| crate::prof::shoen_profile(m, v[0]))?;
    ok()
}

fn create_shoen_kind(m: &mut Machine, pc: u32, x: u32, y: u32, z: u32, _c16: u32, prof: bool) -> Res {
    let r7 = m.cell(pc + 1).v;
    let regs = [x, y, z, r7 >> 24, r7 >> 16 & 255, r7 >> 8 & 255, r7 & 255];
    let name = if prof { "create_profiling_shoen" } else { "create_shoen" };
    m.builtin(name, &regs, &[3, 4], None, |m, v| {
        let (lo, hi, mask) = (v[0], v[1], v[2]);
        let two = m.vsize(lo) == Some(2) && m.vsize(hi) == Some(2);
        let check: Vec<W> = if two { vec![mask] } else { vec![lo, hi, mask] };
        for c in check {
            if c.k() != INT {
                return unimpl(format!("create_shoen({}, {}, {}, ..)", lo.repr(), hi.repr(), mask.repr()));
            }
        }
        let a1 = m.r(regs[3]);
        m.set_argv(1, a1);
        let a2 = m.r(regs[4]);
        m.set_argv(2, a2);
        let sh = m.alloc(SH_SIZE)?;
        m.put(sh + SH_COUNT, w(INT, 1))?;
        m.put(sh + SH_STATUS, w(INT, DORMANT))?;
        m.put(sh + SH_PARENT, w(INT, m.shoen))?;
        let var = m.new_var()?;
        m.put(sh + SH_REPORT, var)?;
        let ap = m.st.stub_apply;
        if m.prio.is_some() {
            m.shoen_created(sh, lo, hi, two)?;
            m.record(READY, ap, &[a1, a2], Some(sh))?;
            m.put(sh + SH_GOAL, w(INT, 0))?;
        } else {
            let g = m.record(SUSPENDED, ap, &[a1, a2], Some(sh))?;
            m.put(sh + SH_GOAL, w(INT, g))?;
        }
        m.put(sh + SH_REDUCTIONS, w(INT, 0))?;
        m.put(sh + SH_REMOVE, w(INT, 0))?;
        m.put(sh + SH_MASK, w(INT, mask.v))?;
        m.put(sh + SH_RSC_HI, w(INT, 0))?;
        m.put(sh + SH_RSC_LO, w(INT, 0))?;
        m.put(sh + SH_RSC_FLAGS, w(INT, 0))?;
        if prof {
            // f_CreateShoenByKind_Sub: under a profiling shoen it is only
            // marked (HELD); its goals count in the one above (prof.rs)
            if crate::prof::flagged(m, m.shoen) {
                m.put(sh + SH_RSC_FLAGS, w(INT, crate::prof::RSC_PROF_NESTED))?;
            } else {
                crate::prof::mark(m, sh)?;
            }
        }
        m.counted()?;
        if m.prio.is_none() {
            m.nsusp += 1;
        }
        Ok(vec![var, w(SHREC, sh)])
    })?;
    Ok(Next::Jump(pc + 2))
}

fn start_shoen(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    m.builtin("start_shoen", &[x, y], &[], None, |m, v| {
        let h = v[0];
        if h.t != SHREC {
            return unimpl(format!("start_shoen({})", h.repr()));
        }
        let sh = h.v;
        let st = m.get(sh + SH_STATUS).v;
        if st != DORMANT && st != STOPPED {
            return unimpl("start_shoen of a shoen that is not dormant or stopped");
        }
        m.report(sh, Some(REPORT_STARTED), None)?;
        m.put(sh + SH_STATUS, w(INT, STARTED))?;
        release(m, sh)?;
        Ok(vec![h])
    })?;
    ok()
}

pub(crate) fn release(m: &mut Machine, sh: u32) -> R<()> {
    let mut g = m.get(sh + SH_GOAL).v;
    while g != 0 {
        let nxt = m.get(g + G_LINK).v;
        let st = m.get(g + G_STATUS).v;
        let load = m.load;
        m.ev(|| format!("W {}", g - load));
        m.put(g + G_STATUS, w(INT, st & !3 | READY))?;
        m.ready_base(g)?;
        m.nsusp -= 1;
        g = nxt;
    }
    m.put(sh + SH_GOAL, w(INT, 0))
}

fn stop_shoen(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    m.builtin("stop_shoen", &[x, y], &[], None, |m, v| {
        let h = v[0];
        if h.t != SHREC {
            return unimpl(format!("stop_shoen({})", h.repr()));
        }
        let sh = h.v;
        m.report(sh, Some(REPORT_STOPPED), None)?;
        if m.get(sh + SH_STATUS).v == STARTED {
            m.put(sh + SH_STATUS, w(INT, STOPPED))?;
        }
        Ok(vec![h])
    })?;
    ok()
}

fn abort_shoen(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    m.builtin("abort_shoen", &[x, y], &[], None, |m, v| {
        let h = v[0];
        if h.t != SHREC {
            return unimpl(format!("abort_shoen({})", h.repr()));
        }
        let sh = h.v;
        if m.chain_of(m.shoen).contains(&sh) {
            return unimpl("abort_shoen of the shoen the goal is in");
        }
        let st = m.get(sh + SH_STATUS).v;
        m.report(sh, Some(REPORT_ABORTED), None)?;
        if st != TERMINATED {
            let red = m.get(sh + SH_REDUCTIONS).v;
            m.terminate(sh)?;
            let p = m.get(sh + SH_PARENT).v;
            m.ended(p, red as u64)?;
        }
        Ok(vec![h])
    })?;
    ok()
}

fn raise(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    m.builtin("raise", &[x, y, z], &[1, 2], None, |m, v| {
        let tag = v[0];
        if tag.k() != INT {
            return unimpl(format!("raise with tag {}", tag.repr()));
        }
        let (a, b) = (m.r(y), m.r(z));
        m.exception(EXC_RAISED, tag.v as u64, vec![Slot::W(a), Slot::W(b)])?;
        Ok(vec![])
    })?;
    ok()
}

fn current_processor(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    if m.multi {
        return m.pe_current_processor(x, y, z);
    }
    m.set_reg(x, w(INT, 0));
    m.set_reg(y, w(INT, 1));
    m.set_reg(z, w(INT, 1));
    ok()
}

/// current_priority Cur, Min, Max (sched.rs, row 9): the current goal's
/// priority and its shoen's range (VPIM kblt_b_current_priority,
/// klb_body_blt_cont.psl.c 1369-1391)
fn current_priority_sched(m: &mut Machine, x: u32, y: u32, z: u32) -> Res {
    let (lo, hi) = m.range_of(m.shoen);
    let cur = m.prio.as_ref().unwrap().cur;
    m.set_reg(x, w(INT, cur));
    m.set_reg(y, w(INT, lo));
    m.set_reg(z, w(INT, hi));
    ok()
}

fn shoen_statistics(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    if m.multi {
        return m.pe_shoen_statistics(x, y);
    }
    m.builtin("shoen_statistics", &[x, y], &[], None, |m, v| {
        let h = v[0];
        if h.t != SHREC {
            return unimpl(format!("shoen_statistics({})", h.repr()));
        }
        let sh = h.v;
        m.report(sh, Some(REPORT_STATISTICS_STARTED), None)?;
        let red = m.get(sh + SH_REDUCTIONS).v as u64;
        m.report3(sh, REPORT_STATISTICS, red >> 31, red << 1)?;
        Ok(vec![h])
    })?;
    ok()
}

fn add_shoen_resource(m: &mut Machine, pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    let w4 = m.cell(pc + 1).v >> 24;
    m.builtin("add_shoen_resource", &[x, y, z, w4], &[], None, |m, v| {
        let h = v[0];
        if h.t != SHREC {
            return unimpl(format!("add_shoen_resource({})", h.repr()));
        }
        let hi = m.need_int(v[1])? as u32 as u64;
        let lo = m.need_int(v[2])? as u32 as u64;
        let sh = h.v;
        m.report(sh, Some(REPORT_RESOURCE_ADDED), None)?;
        let left = m.rsc_left(sh) as i128 + (hi << 32 | lo) as i128;
        if left >= 1i128 << 63 {
            return unimpl("add_shoen_resource past 2^63 (return_resource)");
        }
        m.set_rsc_left(sh, left)?;
        if left > 0 && m.get(sh + SH_STATUS).v == STARTED {
            release(m, sh)?;
        }
        Ok(vec![h])
    })?;
    Ok(Next::Jump(pc + 2))
}

fn allow_shoen_resource_report(m: &mut Machine, pc: u32, x: u32, y: u32, z: u32, c16: u32) -> Res {
    if m.multi {
        return m.pe_allow_shoen_resource_report(pc, x, y, z, c16);
    }
    allow_shoen_resource_report_base(m, pc, x, y, z, c16)
}

pub(crate) fn allow_shoen_resource_report_base(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    m.builtin("allow_shoen_resource_report", &[x, y], &[], None, |m, v| {
        let h = v[0];
        if h.t != SHREC {
            return unimpl(format!("allow_shoen_resource_report({})", h.repr()));
        }
        let sh = h.v;
        m.report(sh, Some(REPORT_RESOURCE_REPORT_ALLOWED), None)?;
        let f = m.get(sh + SH_RSC_FLAGS).v & !RSC_REPORT_DISALLOWED;
        m.put(sh + SH_RSC_FLAGS, w(INT, f))?;
        Ok(vec![h])
    })?;
    ok()
}

fn remove_shoen(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    m.builtin("remove_shoen", &[x], &[], None, |m, v| {
        let h = v[0];
        if h.t != SHREC {
            return unimpl(format!("remove_shoen({})", h.repr()));
        }
        let sh = h.v;
        let st = m.get(sh + SH_STATUS).v;
        if st == REMOVED {
            return unimpl("remove_shoen of a shoen removed already");
        }
        if st == TERMINATED {
            m.remove(sh)?;
        } else {
            m.put(sh + SH_REMOVE, w(INT, 1))?;
        }
        Ok(vec![])
    })?;
    ok()
}

fn module(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    let v = match m.g_word(x) {
        Some(v) if v.t == MOD => v,
        _ => return m.guard_fail(),
    };
    if v.v == DCODE_MODULE {
        // the stand-in for the firmware's D-code area (row 4, OURS):
        // a built-in exception raised from a waiting built-in's stub is
        // reported with this module word (Machine::blt_site); PIMOS
        // reads it only with module/2, to name it 'D-Code'
        // (library/utility/modutil.kl1 495-501, excpt_tbl.kl1 498-503)
        m.set_reg(y, w(INT, (m.st.code.len() as u32).wrapping_sub(m.st.image_cells)));
        return ok();
    }
    let d = m.get(v.v);
    if d.t != CDESC {
        return unimpl(format!("module: no descriptor at {:x}", v.v));
    }
    m.set_reg(y, w(INT, d.v & 0xffffff));
    ok()
}

fn module_element(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    m.builtin("module_element", &[x, y, z], &[], None, |m, v| {
        let i = m.need_int(v[1])?;
        let md = v[0];
        if md.t != MOD {
            return blt_exc(EXC_ILLEGAL_INPUT, BltPos::At(1), format!("built-in exception: module_element of {}", md.repr()));
        }
        let d = m.get(md.v);
        if d.t != CDESC {
            return unimpl(format!("module_element: no descriptor at {:x}", md.v));
        }
        if !(0 <= i && i < (d.v & 0xffffff) as i64) {
            return blt_exc(EXC_OUT_OF_BOUNDS, BltPos::At(2), format!("built-in exception: module_element {}", i));
        }
        Ok(vec![m.get(md.v + 1 + i as u32)])
    })?;
    ok()
}

fn code(m: &mut Machine, pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    let v = match m.g_word(x) {
        Some(v) if v.t == COD => v,
        _ => return m.guard_fail(),
    };
    let head = m.get(v.v - 2);
    let md = (v.v - 2).wrapping_sub(head.v & 0xffffff);
    if head.t != PREDH || m.get(md).t != CDESC {
        return unimpl(format!("code: no predicate head or module before {:x}", v.v));
    }
    m.set_reg(y, w(INT, head.v >> 24));
    m.set_reg(z, w(MOD, md));
    let r = m.cell(pc + 1).v >> 24;
    m.set_reg(r, w(INT, v.v - md));
    Ok(Next::Jump(pc + 2))
}

fn scsi_where(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    let (wd, a) = m.vnew(4)?;
    for (k, v) in [0u32, 0, 0, 6].iter().enumerate() {
        m.put(a + k as u32, w(INT, *v))?;
    }
    let c = m.alloc(2)?;
    m.put(c, wd)?;
    m.put(c + 1, NIL)?;
    m.set_reg(x, w(LIST + 1, c));
    ok()
}

fn new_atom(m: &mut Machine, _pc: u32, x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    if m.next_atom > 0xffffff {
        return unimpl("new_atom: out of atom numbers");
    }
    m.set_reg(x, w(ATOM, m.next_atom));
    m.next_atom += 1;
    ok()
}

fn supply_atom_number(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    m.builtin("supply_atom_number", &[x, y, z], &[], None, |m, v| {
        let a = m.need_int(v[0])?;
        let b = m.need_int(v[1])?;
        let var = m.new_var()?;
        m.supplied.push((a, b, var));
        Ok(vec![var])
    })?;
    ok()
}

fn hash(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    m.builtin("hash", &[x, y, z], &[], None, |m, v| {
        let x = v[0];
        let t = x.k();
        let h: u64;
        if t == INT || t == ATOM || t == FLT {
            h = x.v as u64;
        } else if t == LIST {
            h = 0xffff_ffff;
        } else if t == STRG {
            let d = m.get(x.v);
            if d.t != CDESC {
                return runtime(format!("string without a descriptor at {:x}", x.v));
            }
            let mut hh = (d.v & 0xffffff) as u64;
            if hh != 0 {
                let a = m.get(x.v + 1).v as u64;
                let b = m.get(x.v + hh as u32).v as u64;
                hh += a + (a >> 16) + (a >> 24) + (b << 1) + (b >> 15) + (b >> 23);
            }
            h = hh;
        } else if (VECT0..=VECT0 + 14).contains(&t) {
            h = m.vsize(x).unwrap() as u64;
        } else if x.t == COD || x.t == MOD || x.t == SHREC {
            h = 0;
        } else {
            return unimpl(format!("hash of {}", x.repr()));
        }
        Ok(vec![w(INT, (h & M32) as u32), x])
    })?;
    ok()
}

fn code_to_predicate(m: &mut Machine, pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    let c1 = m.cell(pc + 1).v;
    let (w4, w5) = (c1 >> 24, c1 >> 16 & 0xff);
    m.builtin("code_to_predicate", &[x, y, z, w4, w5], &[], None, |m, v| {
        let c = v[0];
        if c.t != COD {
            return blt_exc(EXC_ILLEGAL_INPUT, BltPos::At(1), format!("built-in exception: code_to_predicate({})", c.repr()));
        }
        let head = m.get(c.v - 2);
        let md = (c.v - 2).wrapping_sub(head.v & 0xffffff);
        let name = m.get(c.v - 4);
        if head.t != PREDH || m.get(md).t != CDESC || name.k() != ATOM {
            return unimpl(format!("code_to_predicate: no predicate head before {:x}", c.v));
        }
        Ok(vec![w(MOD, md), w(ATOM, name.v), w(INT, head.v >> 24), m.get(c.v - 3)])
    })?;
    Ok(Next::Jump(pc + 2))
}

/// module_offset_to_code(Mod, Offset, ^Code), 22:f5 r_r_r (row 43,
/// the Listener's `Module!Local`, modutil.kl1 local_predicate: Offset
/// = Q + 5, the code of the local predicate whose name is element Q).
/// HELD-SOURCE VPIM interpreter/klb_body_blt_cont.psl.c 782-842 and
/// structures/str_code.psl.c 1129-1157 s_GetCodeFromModuleOffset: an
/// offset past the module or inside its GC area is out_of_bounds at the
/// second argument; else the code is module + offset, walked back to
/// the first instruction of the predicate holding it (the revision of
/// 1-Feb-1991).  In this layout element i is at module + 1 + i and a
/// predicate's PREDH word sits 2 cells before its code (code_to_predicate
/// below); VPIM's arguments are 0-origin, ours 1-origin (row 4).
fn module_offset_to_code(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    m.builtin("module_offset_to_code", &[x, y, z], &[], None, |m, v| {
        let (md, off) = (v[0], v[1]);
        if md.t != MOD {
            return blt_exc(EXC_ILLEGAL_INPUT, BltPos::At(1), format!("built-in exception: module_offset_to_code({})", md.repr()));
        }
        if off.k() != INT {
            return blt_exc(EXC_ILLEGAL_INPUT, BltPos::At(2), format!("built-in exception: module_offset_to_code(_, {})", off.repr()));
        }
        let d = m.get(md.v);
        if d.t != CDESC {
            return unimpl(format!("module_offset_to_code: no descriptor at {:x}", md.v));
        }
        let size = (d.v & 0xffffff) as i64;
        let gc = m.get(md.v + 1);
        let gc = if gc.k() == INT { gc.v as i32 as i64 } else { 0 };
        let o = off.v as i32 as i64;
        if o > size || o <= gc {
            return blt_exc(EXC_OUT_OF_BOUNDS, BltPos::At(2), format!("built-in exception: module_offset_to_code(_, {})", o));
        }
        let mut a = md.v + o as u32;
        while m.get(a - 2).t != PREDH {
            if a - 2 <= md.v + 1 {
                return unimpl(format!("module_offset_to_code: no predicate before {}", o));
            }
            a -= 1;
        }
        Ok(vec![w(COD, a)])
    })?;
    ok()
}

fn b_vector(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    m.builtin("b_vector", &[x, y, z], &[], None, |m, v| match m.vsize(v[0]) {
        None => blt_exc(EXC_ILLEGAL_INPUT, BltPos::At(1), "built-in exception: vector"),
        Some(n) => Ok(vec![w(INT, n), v[0]]),
    })?;
    ok()
}

fn b_vector_element(m: &mut Machine, pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    let w4 = m.cell(pc + 1).v >> 24;
    m.builtin("b_vector_element", &[x, y, z, w4], &[], None, |m, v| {
        let n = m.vsize(v[0]);
        let i = m.need_int(v[1])?;
        match n {
            Some(n) if 0 <= i && i < n as i64 => {
                let b = m.vbase(v[0]);
                Ok(vec![m.taken(b + i as u32, false, true)?, v[0]])
            }
            // in set_vector_element's order (VPIM kblt_b_vector_element)
            None => blt_exc(EXC_ILLEGAL_INPUT, BltPos::At(1), "built-in exception: vector_element"),
            _ => blt_exc(EXC_OUT_OF_BOUNDS, BltPos::At(2), "built-in exception: vector_element"),
        }
    })?;
    Ok(Next::Jump(pc + 2))
}

fn set_string_element(m: &mut Machine, pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    let w4 = m.cell(pc + 1).v >> 24;
    m.builtin("set_string_element", &[x, y, z, w4], &[], None, |m, v| {
        m.need_string(v[0])?;
        let i = m.need_int(v[1])?;
        let e = m.need_int(v[2])?;
        Ok(vec![m.set_element(v[0], i, e)?])
    })?;
    Ok(Next::Jump(pc + 2))
}

// pimm.py i_copy_string_elements (2026-12-26): the manual's exceptions are
// raised here as the other string built-ins' are
fn copy_string_elements(m: &mut Machine, pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    let wd = m.cell(pc + 1).v;
    let ops = [x, y, z, wd >> 24, wd >> 16 & 0xff, wd >> 8 & 0xff, wd & 0xff];
    m.builtin("copy_string_elements", &ops, &[], None, |m, v| {
        let (size, mut e1) = m.need_string(v[0])?;
        let (size2, e2) = m.need_string(v[3])?;
        let p1 = m.need_int(v[1])?;
        let n = m.need_int(v[2])?;
        let p2 = m.need_int(v[4])?;
        if size != size2 {
            return blt_exc(EXC_ILLEGAL_INPUT, BltPos::At(4), "built-in exception: copy_string_elements widths");
        }
        let (l1, l2) = (e1.len() as i64, e2.len() as i64);
        if !(0 <= p1 && 0 <= p2 && 0 <= n && p1 + n <= l1 && p2 + n <= l2) {
            let at = if !(0 <= p1 && p1 <= l1) { 2 } else if !(0 <= p2 && p2 <= l2) { 5 } else { 3 };
            return blt_exc(EXC_OUT_OF_BOUNDS, BltPos::At(at), "built-in exception: copy_string_elements range");
        }
        e1[p1 as usize..(p1 + n) as usize].copy_from_slice(&e2[p2 as usize..(p2 + n) as usize]);
        Ok(vec![m.make_string(size, &e1)?, v[3]])
    })?;
    Ok(Next::Jump(pc + 2))
}

fn new_vector(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    m.builtin("new_vector", &[x, y], &[], None, |m, v| {
        let n = m.need_int(v[0])?;
        if n < 0 {
            return blt_exc(EXC_RANGE_OVERFLOW, BltPos::No, format!("new_vector of {} elements", n));
        }
        if n == 0 {
            return Ok(vec![w(VECT0, 0)]);
        }
        let (wd, a) = m.vnew(n as u32)?;
        for k in 0..n as u32 {
            m.put(a + k, w(INT, 0))?;
        }
        Ok(vec![w(wd.t & !1, wd.v)])
    })?;
    ok()
}

fn set_vector_element(m: &mut Machine, pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    let c1 = m.cell(pc + 1).v;
    let (w4, w5) = (c1 >> 24, c1 >> 16 & 0xff);
    m.builtin("set_vector_element", &[x, y, z, w4, w5], &[2], None, |m, v| {
        let (vv, iw_, e) = (v[0], v[1], v[2]);
        let n = m.vsize(vv);
        let bad = if iw_.k() != INT {
            Some((EXC_ILLEGAL_INPUT, 2))
        } else if signed(iw_.v) < 0 {
            Some((EXC_OUT_OF_BOUNDS, 2))
        } else if n.unwrap_or(0) == 0 {
            Some((EXC_ILLEGAL_INPUT, 1))
        } else if signed(iw_.v) >= n.unwrap() as i64 {
            Some((EXC_OUT_OF_BOUNDS, 2))
        } else {
            None
        };
        if let Some((num, pos)) = bad {
            let pcv = m.pc.unwrap_or(0);
            let _ = pcv;
            return m.builtin_exception(num, Some(pos), pc, &[Some(vv), Some(iw_), Some(e), None, None]);
        }
        let n = n.unwrap();
        let i = iw_.v;
        let src = m.vbase(vv);
        if vv.t & 1 == 0 && !m.is_var_tag(m.get(src + i).t) {
            let old = m.get(src + i);
            m.put(src + i, e)?;
            return Ok(vec![old, vv]);
        }
        let (wd, a) = m.vnew(n)?;
        let mut old = w(0, 0);
        for k in 0..n {
            let c = m.taken(src + k, false, false)?;
            if k == i {
                old = c;
            }
            m.put(a + k, if k == i { e } else { c })?;
        }
        Ok(vec![old, w(vv.t & !1, wd.v)])
    })?;
    Ok(Next::Jump(pc + 2))
}

fn enqueue_goal_to_processor(m: &mut Machine, pc: u32, x: u32, y: u32, z: u32, c16: u32) -> Res {
    if m.multi {
        return m.pe_enqueue_goal_to_processor(pc, x, y, z, c16);
    }
    enqueue_goal_to_processor_base(m, pc, x, y, z, c16)
}

pub(crate) fn enqueue_goal_to_processor_base(m: &mut Machine, pc: u32, x: u32, _y: u32, _z: u32, c16: u32) -> Res {
    let n = m.cell(pc + 1).v >> 24;
    let v = m.deref(m.r(x));
    let target = m.load.wrapping_add(rel(pc + 2, sx16(c16)));
    if Machine::unbound(v) && n <= TO_PROCESSOR_MAX {
        m.set_argv(n + 1, v);
        m.set_argv(n + 2, w(INT, target));
        let a: Vec<W> = m.argv[1..n as usize + 3].to_vec();
        let addr = m.st.stub_to_processor[n as usize];
        let g = m.record(SUSPENDED, addr, &a, None)?;
        m.nsusp += 1;
        m.hook(g, v.v)?;
        return Ok(Next::Jump(pc + 2));
    }
    if Machine::unbound(v) {
        if m.vsize(m.argv[11]) != Some(n.wrapping_sub(10)) {
            return unimpl(format!("enqueue_goal_to_processor {} without its argument vector", n));
        }
        let k = TO_PROCESSOR_MAX;
        let (cw, ca) = m.vnew(2)?;
        m.put(ca, w(INT, target))?;
        m.put(ca + 1, w(INT, n))?;
        m.set_argv(k + 1, v);
        m.set_argv(k + 2, cw);
        let a: Vec<W> = m.argv[1..k as usize + 3].to_vec();
        let addr = m.st.stub_to_processor[k as usize];
        let g = m.record(SUSPENDED, addr, &a, None)?;
        m.nsusp += 1;
        m.hook(g, v.v)?;
        return Ok(Next::Jump(pc + 2));
    }
    if v.k() != INT {
        return unimpl(format!("enqueue_goal_to_processor {}, {} arguments", v.repr(), n));
    }
    spread_args(m, n, "enqueue_goal_to_processor")?;
    let a: Vec<W> = m.argv[1..n as usize + 1].to_vec();
    m.record(READY, rel(pc + 2, sx16(c16)), &a, None)?;
    Ok(Next::Jump(pc + 2))
}

pub(crate) fn to_processor_goal(m: &mut Machine, y: u32, z: u32) -> R<(u32, Vec<W>)> {
    let c = m.deref(m.r(y));
    if c.k() == INT {
        return Ok((c.v.wrapping_sub(m.load), m.reg[..z as usize].to_vec()));
    }
    if m.vsize(c) != Some(2) || z != TO_PROCESSOR_MAX {
        return unimpl(format!("to_processor with the code word {}", c.repr()));
    }
    let b = m.vbase(c);
    let (code, n) = (m.get(b).v, m.get(b + 1).v);
    let mut args: Vec<W> = m.reg[..z as usize].to_vec();
    let v = m.deref(args[10]);
    if m.vsize(v) != Some(n.wrapping_sub(10)) {
        return unimpl(format!("to_processor {} without its argument vector", n));
    }
    args.truncate(10);
    let vb = m.vbase(v);
    for i in 0..n - 10 {
        args.push(m.taken(vb + i, false, false)?);
    }
    Ok((code.wrapping_sub(m.load), args))
}

fn to_processor(m: &mut Machine, pc: u32, x: u32, y: u32, z: u32, c16: u32) -> Res {
    if m.multi {
        return m.pe_to_processor(pc, x, y, z, c16);
    }
    to_processor_base(m, pc, x, y, z, c16)
}

pub(crate) fn to_processor_base(m: &mut Machine, pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    let ok_ = (z as usize) < m.st.stub_to_processor.len() && pc == m.st.stub_to_processor[z as usize];
    if !ok_ {
        return unimpl(format!("to_processor at {}", pc));
    }
    let v = m.deref(m.r(x));
    if Machine::unbound(v) {
        let a: Vec<W> = m.reg[..z as usize + 2].to_vec();
        let g = m.record(SUSPENDED, pc, &a, None)?;
        m.nsusp += 1;
        m.hook(g, v.v)?;
        return ok();
    }
    if v.k() != INT {
        return unimpl(format!("enqueue_goal_to_processor {}", v.repr()));
    }
    let (code, args) = to_processor_goal(m, y, z)?;
    m.record(READY, code, &args, None)?;
    ok()
}

fn collect_garbage(m: &mut Machine, _pc: u32, _x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    if m.multi {
        m.pe_collect_garbage();
    }
    m.gc_request = true;
    ok()
}

fn get_heap_size(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    if m.multi {
        m.pe_get_heap_size();
    }
    let (size, used) = m.heap_size();
    m.set_reg(x, w(INT, size as u32));
    m.set_reg(y, w(INT, used as u32));
    ok()
}

fn set_heap_alert(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    m.builtin("set_heap_alert", &[x, y], &[], None, |m, v| {
        let s = v[0];
        if s.k() != INT {
            return blt_exc(EXC_ILLEGAL_INPUT, BltPos::At(1), format!("set_heap_alert of {}: illegal_input", s.repr()));
        }
        let s = signed(s.v);
        let (size, used) = m.heap_size();
        if s >= size as i64 {
            return blt_exc(EXC_RANGE_OVERFLOW, BltPos::At(1), format!("set_heap_alert({}) of a heap of {}: range_overflow", s, size));
        }
        if m.heap_alert_var.is_some() {
            m.heap_alert_bind(NIL)?;
        }
        if used as i64 > s {
            return Ok(vec![w(INT, used as u32)]);
        }
        let var = m.new_var()?;
        m.heap_alert_var = Some(var);
        m.heap_alert_size = Some(s);
        Ok(vec![var])
    })?;
    ok()
}

/// processor_profile's slots (pimm.py PROFILE_SLOTS): idling_time, gevc,
/// encoded_message_frequency, decoded_message_frequency, local_gc,
/// log_event, message_handling_time (PIMOS server/profiler/process.kl1
/// item_index/2 152-158): each record a 32-bit string (false) or a
/// vector (true), its element count's bounds
const PROFILE_SLOTS: [(bool, u32, u32); 7] = [
    (false, 6, 0x100000),
    (false, 4, 0x100000),
    (false, 32, 32),
    (false, 32, 32),
    (false, 6, 0x100000),
    (true, 2, 0x100000),
    (false, 2, 4),
];

/// processor_profile(Next, ^Current): pimm.py i_processor_profile, which
/// gives the sources (VPIM klb_body_blt_profile.psl.c 48-120,
/// f_reduce_processor_profiler.psl.c 59-123, 415-533, HELD-SOURCE; the
/// record shapes PIMOS server/profiler/process.kl1 104-117 and device.kl1
/// 194-271, `case(mpsi,pimm)`).  Next {}: the profile off; a vector of at
/// most 7 slots, each 0 or a record: those records installed.  Current:
/// {} if it was off, else the 7 records installed until now, terminated.
/// The order of the writes is pimm.py's, for the trace.  As there,
/// nothing is measured between two calls: the run time is the time
/// between them and the idle time 0
fn processor_profile(m: &mut Machine, _pc: u32, x: u32, y: u32, _z: u32, _c16: u32) -> Res {
    m.builtin("processor_profile", &[x, y], &[], Some(|m, v| {
        if m.vsize(v[0]).unwrap_or(0) != 0 {
            m.unbound_elements(v[0])
        } else {
            Ok(vec![])
        }
    }), |m, v| {
        let nxt = v[0];
        let n = match m.vsize(nxt) {
            Some(n) => n,
            None => return blt_exc(EXC_ILLEGAL_INPUT, BltPos::At(1), format!("processor_profile of {}: illegal_input", nxt.repr())),
        };
        if n > 7 {
            return blt_exc(EXC_RANGE_OVERFLOW, BltPos::At(1), format!("processor_profile of {} slots: range_overflow", n));
        }
        let zero = w(INT, 0);
        let mut new = None;
        if n != 0 {
            let mut recs = [zero; 7];
            for i in 0..n {
                let t = m.taken(m.vbase(nxt) + i, false, false)?;
                let r = m.deref(t);
                if r.k() == INT && r.v == 0 {
                    continue;
                }
                if !profile_record_ok(m, r, PROFILE_SLOTS[i as usize]) {
                    return blt_exc(EXC_ILLEGAL_INPUT, BltPos::At(1), format!("processor_profile slot {} {}: illegal_input", i, r.repr()));
                }
                recs[i as usize] = r;
            }
            new = Some(recs);
        }
        let old = m.profile_record.clone();
        // every new record copied, then Current made, then slot 6 down to
        // 0 the new record initialised and the one it replaces terminated
        if let Some(recs) = new.as_mut() {
            for r in recs.iter_mut() {
                if r.k() != INT {
                    *r = profile_copy(m, *r)?;
                }
            }
        }
        let cur = match &old {
            None => w(VECT0, 0),
            Some(o) => {
                let (c, a) = m.vnew(7)?;
                for (i, r) in o.iter().enumerate() {
                    m.put(a + i as u32, *r)?;
                }
                c
            }
        };
        for i in (0..7).rev() {
            if let Some(recs) = &new {
                if recs[i].k() != INT {
                    profile_init(m, i, recs[i])?;
                }
            }
            if let Some(o) = &old {
                if o[i].k() != INT {
                    profile_terminate(m, i, o[i])?;
                }
            }
        }
        m.profile_record = new.map(|r| r.to_vec());
        Ok(vec![cur])
    })?;
    ok()
}

fn profile_record_ok(m: &Machine, r: W, (vector, lo, hi): (bool, u32, u32)) -> bool {
    if vector {
        return m.vsize(r).is_some_and(|n| (lo..=hi).contains(&n));
    }
    r.k() == STRG && matches!(m.string_length(r), Ok((32, n)) if (lo..=hi).contains(&n))
}

/// element i of a 32-bit string record (s_Put32BitStringElement)
fn profile_put(m: &mut Machine, r: W, i: u32, v: u32) -> R<()> {
    let n = m.string_length(r)?.1;
    if i >= n {
        return unimpl(format!("processor_profile: record element {} of {}", i, n));
    }
    m.put(r.v + 1 + i, w(INT, v))
}

fn profile_get(m: &Machine, r: W, i: u32) -> u32 {
    m.get(r.v + 1 + i).v
}

/// a record's copy, its MRB off
fn profile_copy(m: &mut Machine, r: W) -> R<W> {
    let c = if let Some(n) = m.vsize(r) {
        let (c, a) = m.vnew(n)?;
        for k in 0..n {
            let e = m.get(m.vbase(r) + k);
            m.put(a + k, e)?;
        }
        c
    } else {
        let e = m.string(r)?.1;
        m.make_string(32, &e)?
    };
    Ok(w(c.k(), c.v))
}

/// a record initialised as it is installed (VPIM str_processor_profiler.
/// psl.c, the s_Init.. routines pimm.py profile_init names)
fn profile_init(m: &mut Machine, slot: usize, r: W) -> R<()> {
    let now = m.timer() as u32;
    let used = m.heap_size().1 as u32;
    match slot {
        0 => {
            for (k, v) in [3, 0, 0, now].into_iter().enumerate() {
                profile_put(m, r, k as u32, v)?;
            }
        }
        2 | 3 => {
            for k in 0..32 {
                profile_put(m, r, k, 0)?;
            }
        }
        4 => {
            for (k, v) in [5, 0, 0, 0, now, used].into_iter().enumerate() {
                profile_put(m, r, k as u32, v)?;
            }
        }
        5 => {
            for k in 0..m.vsize(r).unwrap_or(0) {
                m.put(m.vbase(r) + k, w(INT, 0))?;
            }
        }
        6 => {
            let n = m.string_length(r)?.1;
            for k in 0..n.min(2) {
                profile_put(m, r, k, 0)?;
            }
            if n > 2 {
                profile_put(m, r, 2, now)?;
            }
        }
        // gevc: VPIM writes nothing, the copy as given (pimm.py, OURS)
        _ => {}
    }
    Ok(())
}

/// an installed record terminated as it is replaced (the s_Terminate..
/// routines pimm.py profile_terminate names): idle's stop time and total
/// run time, local_gc's stop time and heap top, their index moved onto
/// what was written (INFERENCE, pimm.py), message_handling_time's stop
/// time if it has room
fn profile_terminate(m: &mut Machine, slot: usize, r: W) -> R<()> {
    let now = m.timer() as u32;
    let used = m.heap_size().1 as u32;
    if !matches!(slot, 0 | 4 | 6) {
        return Ok(());
    }
    let n = m.string_length(r)?.1;
    let idx = profile_get(m, r, 0);
    match slot {
        0 => {
            let prev = if n - 1 > idx {
                let prev = profile_get(m, r, idx);
                profile_put(m, r, idx + 1, now)?;
                profile_put(m, r, 0, idx + 1)?;
                prev
            } else {
                let prev = profile_get(m, r, n - 1);
                profile_put(m, r, n - 1, now)?;
                prev
            };
            let run = profile_get(m, r, 1).wrapping_add(now).wrapping_sub(prev);
            profile_put(m, r, 1, run)?;
        }
        4 => {
            let over = idx >= n - 2;
            let at = if over { (n & !3) - 2 } else { idx + 1 };
            profile_put(m, r, at, now)?;
            profile_put(m, r, at + 1, used)?;
            if !over {
                profile_put(m, r, 0, at + 1)?;
            }
        }
        _ => {
            if n > 3 {
                profile_put(m, r, 3, now)?;
            }
        }
    }
    Ok(())
}

/// `alternatively` (pimm_pe.py i_read_eagerly); nothing on one PE
fn read_eagerly(m: &mut Machine, _pc: u32, _x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    if m.multi {
        m.pe_read_eagerly()?;
    }
    ok()
}

fn scsi_init(m: &mut Machine, _pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    m.set_reg(x, w(INT, 1));
    let size = m.dev.max_buffer()?;
    m.ev(|| "B init".into());
    for (r, elems) in [(y, vec![0u32, 0, 0]), (z, vec![size, 8, 4, 0])] {
        let (wd, a) = m.vnew(elems.len() as u32)?;
        for (k, e) in elems.iter().enumerate() {
            m.put(a + k as u32, w(INT, *e))?;
        }
        m.set_reg(r, w(wd.t & !1, wd.v));
    }
    ok()
}

fn scsi_command(m: &mut Machine, pc: u32, x: u32, y: u32, z: u32, _c16: u32) -> Res {
    let r7 = m.cell(pc + 1).v;
    let regs = [x, y, z, r7 >> 24, r7 >> 16 & 255, r7 >> 8 & 255, r7 & 255];
    m.builtin("scsi_command", &regs, &[], Some(|m, v| {
        if m.vsize(v[1]) == Some(7) {
            m.unbound_elements(v[1])
        } else {
            Ok(vec![])
        }
    }), |m, v| {
        let (obj, vv) = (v[0], v[1]);
        if m.vsize(vv) != Some(7) {
            return unimpl(format!("scsi_command on {}", vv.repr()));
        }
        let base = m.vbase(vv);
        let mut e = vec![];
        for i in 0..7 {
            let t = m.taken(base + i, false, false)?;
            e.push(m.deref(t));
        }
        let unit = m.need_int(e[0])?;
        let lun = m.need_int(e[1])?;
        let length = m.need_int(e[3])?;
        let dir = m.need_int(e[4])?;
        let (cs, cdb) = m.need_string(e[2])?;
        let (bs, buf) = m.need_string(e[5])?;
        if cs != 8 || bs != 8 || m.need_int(e[6])? != 0 || !(0 <= length && length <= buf.len() as i64) {
            return unimpl(format!("scsi_command arguments {}", wrepr(&e)));
        }
        let mut cmd = ScsiCmd { unit, lun, cdb, length, dir, buf, word: e[5], cdbw: e[2], outs: vec![] };
        let ident = w(INT, m.scsi_commands as u32);
        m.scsi_commands += 1;
        let done = match m.scsi_do(&cmd)? {
            None => {
                let mut outs = vec![];
                for _ in 0..3 {
                    outs.push(m.new_var()?);
                }
                cmd.outs = outs.clone();
                m.scsi_waiting.push(cmd);
                m.scsi_deferred += 1;
                outs
            }
            Some(d) => {
                m.scsi_poll()?;
                d
            }
        };
        Ok(vec![done[0], done[1], ident, done[2], obj])
    })?;
    Ok(Next::Jump(pc + 2))
}

/// name -> handler: the instructions this port has
pub fn handler_for(name: &str) -> Option<Handler> {
    Some(match name {
        "try_me_else" => try_me_else,
        "jump" => jump,
        "otherwise" => otherwise,
        "suspend" => suspend,
        "switch_on_non_integer" => switch_on_non_integer,
        "tag_and_value" => tag_and_value,
        "switch_on_non_atom" => switch_on_non_atom,
        "wait_nil" => wait_nil,
        "wait_list" => wait_list,
        "read_atom" => read_atom,
        "add" => add,
        "multiply" => multiply,
        "switch_on_non_list" => switch_on_non_list,
        "switch_on_non_vector" => switch_on_non_vector,
        "vector" => vector,
        "vector_element" => vector_element,
        "mark_element" => mark_element,
        "hash_on_constant" => hash_on_constant,
        "switch_on_constant" => switch_on_constant,
        "wait" => wait,
        "display_console" => display_console,
        "wait_integer" => wait_integer,
        "wait_value" => wait_value,
        "diff" => diff,
        "wait_constant" => wait_constant,
        "not_less_than" => not_less_than,
        "less_than" => less_than,
        "equal" => equal,
        "not_equal" => not_equal,
        "floating_point_equal" => floating_point_equal,
        "floating_point_not_equal" => floating_point_not_equal,
        "floating_point_less_than" => floating_point_less_than,
        "floating_point_not_less_than" => floating_point_not_less_than,
        "floating_point_to_integer" => floating_point_to_integer,
        "b_floating_point_to_integer" => b_floating_point_to_integer,
        "integer_to_floating_point" => integer_to_floating_point,
        "floating_point_add" => floating_point_arith,
        "floating_point_subtract" => floating_point_arith,
        "floating_point_multiply" => floating_point_arith,
        "floating_point_divide" => floating_point_arith,
        "b_integer_to_floating_point" => b_integer_to_floating_point,
        "b_floating_point_add" => b_floating_point_arith,
        "b_floating_point_subtract" => b_floating_point_arith,
        "b_floating_point_multiply" => b_floating_point_arith,
        "b_floating_point_divide" => b_floating_point_arith,
        "exclusive_or" => exclusive_or,
        "and" => and,
        "or" => or,
        "complement" => complement,
        "shift_right" => shift_right,
        "shift_left" => shift_left,
        "modulo" => modulo,
        "divide" => divide,
        "extended_floating_point" => extended_floating_point,
        "extended_floating_point_less_than" => extended_floating_point_less_than,
        "extended_floating_point_not_less_than" => extended_floating_point_not_less_than,
        "floating_point" => floating_point,
        "atom" => atom,
        "list" => list,
        "integer" => integer,
        "subtract" => subtract,
        "string_element" => string_element,
        "string" => string,
        "put_nil" => put_nil,
        "put_constant" => put_constant,
        "put_integer" => put_integer,
        "put_value" => put_value,
        "save" => save,
        "restore" => restore,
        "put_marked_value" => put_marked_value,
        "put_variable" => put_variable,
        "put_marked_variable" => put_marked_variable,
        "get_constant" => get_constant,
        "get_integer" => get_integer,
        "get_value" => get_value,
        "get_bound_value" => get_value,
        "get_atom" => get_atom,
        "put_atom" => put_atom,
        "wait_atom" => wait_atom,
        "get_nil" => get_nil,
        "put_list" => put_list,
        "put_vector" => put_vector,
        "put_vector_0" => put_vector_0,
        "put_vector_1" => put_vector_1,
        "put_vector_2" => put_vector_2,
        "put_vector_3" => put_vector_3,
        "put_vector_4" => put_vector_4,
        "put_vector_5" => put_vector_5,
        "put_vector_6" => put_vector_6,
        "write_atom" => write_atom,
        "write_integer" => write_integer,
        "write_constant" => write_constant,
        "write_nil" => write_nil,
        "write_marked_value" => write_marked_value,
        "write_value" => write_value,
        "write_variable" => write_variable,
        "write_marked_variable" => write_marked_variable,
        "wait_vector" => wait_vector,
        "wait_vector_0" => wait_vector_0,
        "wait_vector_1" => wait_vector_1,
        "wait_vector_2" => wait_vector_2,
        "wait_vector_3" => wait_vector_3,
        "wait_vector_4" => wait_vector_4,
        "wait_vector_5" => wait_vector_5,
        "wait_vector_6" => wait_vector_6,
        "read_variable" => read_variable,
        "read_variable_without_deref" => read_variable,
        "put_reused_structure" => put_reused_structure,
        "collect_value" => collect_value,
        "set_value" => set_value,
        "set_marked_value" => set_marked_value,
        "set_atom" => set_atom,
        "calculate_priority_from_minimum" => calculate_priority_from_minimum,
        "calculate_priority_from_current" => calculate_priority_from_current,
        "system_timer" => system_timer,
        "set_timer" => set_timer,
        "current_node" => current_node,
        "unbound" => unbound,
        "enqueue_goal_with_priority" => enqueue_goal_with_priority,
        "set_nil" => set_nil,
        "set_integer" => set_integer,
        "set_constant" => set_constant,
        "clause_info" => nop,
        "collect_vector" => nop,
        "collect_list" => nop,
        "put_structured_constant" => put_structured_constant,
        "set_variable" => set_variable,
        "set_marked_variable" => set_marked_variable,
        "enqueue_goal" => enqueue_goal,
        "execute" => execute,
        "execute_external" => execute_external,
        "enqueue_goal_external" => enqueue_goal_external,
        "proceed" => proceed,
        "b_add" => b_add,
        "b_subtract" => b_subtract,
        "b_multiply" => b_multiply,
        "b_divide" => b_divide,
        "b_modulo" => b_modulo,
        "b_and" => b_and,
        "b_exclusive_or" => b_exclusive_or,
        "b_or" => b_or,
        "b_shift_left" => b_shift_left,
        "b_shift_right" => b_shift_right,
        "change_element_size" => change_element_size,
        "string_operation" => string_operation,
        "multiply_bignum_word" => multiply_bignum_word,
        "bignum_less_than" => bignum_less_than,
        "bignum_not_less_than" => bignum_not_less_than,
        "string_less_than" => string_less_than,
        "string_not_less_than" => string_not_less_than,
        "add_bignum" => add_bignum,
        "subtract_bignum" => subtract_bignum,
        "add_extended" => add_extended,
        "subtract_extended" => subtract_extended,
        "multiply_extended" => multiply_extended,
        "divide_extended" => divide_extended,
        "new_string" => new_string,
        "b_string" => b_string,
        "b_string_element" => b_string_element,
        "search_character" => search_character,
        "merge" => merge,
        "unify_step" => unify_step,
        "new_instruction" => new_instruction,
        "new_module" => new_module,
        "predicate_to_code" => predicate_to_code,
        "apply" => apply,
        "apply_tracing" => apply_tracing,
        "apply_spying" => apply_spying,
        "current_priority" => current_priority,
        "create_shoen" => create_shoen,
        "create_profiling_shoen" => create_profiling_shoen,
        "shoen_profile" => shoen_profile,
        "start_shoen" => start_shoen,
        "stop_shoen" => stop_shoen,
        "abort_shoen" => abort_shoen,
        "raise" => raise,
        "current_processor" => current_processor,
        "shoen_statistics" => shoen_statistics,
        "add_shoen_resource" => add_shoen_resource,
        "allow_shoen_resource_report" => allow_shoen_resource_report,
        "remove_shoen" => remove_shoen,
        "module" => module,
        "module_element" => module_element,
        "code" => code,
        "scsi_where" => scsi_where,
        "new_atom" => new_atom,
        "supply_atom_number" => supply_atom_number,
        "hash" => hash,
        "code_to_predicate" => code_to_predicate,
        "module_offset_to_code" => module_offset_to_code,
        "b_vector" => b_vector,
        "b_vector_element" => b_vector_element,
        "set_string_element" => set_string_element,
        "copy_string_elements" => copy_string_elements,
        "new_vector" => new_vector,
        "set_vector_element" => set_vector_element,
        "enqueue_goal_to_processor" => enqueue_goal_to_processor,
        "to_processor" => to_processor,
        "collect_garbage" => collect_garbage,
        "get_heap_size" => get_heap_size,
        "set_heap_alert" => set_heap_alert,
        "processor_profile" => processor_profile,
        "read_eagerly" => read_eagerly,
        "scsi_init" => scsi_init,
        "scsi_command" => scsi_command,
        _ => return None,
    })
}

/// pimm.py's handlers this port does not have (README "Not ported"):
/// refused at run time with a message naming the port, so that a run
/// reaching one stops loud, never silently differs
pub const NOT_PORTED: &[&str] = &[];

fn not_ported(m: &mut Machine, pc: u32, _x: u32, _y: u32, _z: u32, _c16: u32) -> Res {
    let c = m.cell(pc);
    let name = m.decode(pc, c.t, c.v).map(|i| m.st.names[i as usize].clone()).unwrap_or_default();
    Err(Exc::Fatal(format!("native: {} at {} is not ported (ref/native/README.md \"Not ported\")", name, pc)))
}

pub fn handler_or_not_ported(name: &str) -> Option<Handler> {
    if let Some(h) = handler_for(name) {
        return Some(h);
    }
    if NOT_PORTED.contains(&name) {
        return Some(not_ported);
    }
    None
}
