//! The built-ins (blt cells): kl0.py's op_ methods on the operands they do
//! not refuse; the rest goes to kl0.py (exec::py_step).
use crate::code::*;
use crate::exec::{fail, same_term, Deep};
use crate::num::*;
use crate::obj::*;
use crate::state::*;
use crate::{g, py};
use pyo3_ffi as f;
use std::collections::HashMap;
use std::ptr::null_mut;

/// the operand patterns kl0.py takes; false leaves the cell to it
pub unsafe fn decode(c: &mut CodeN, off: i32, i: &mut Ins, w1: Option<Cell>) -> bool {
    let (a, b, cc, v) = (i.a, i.b, i.c, i.v);
    let _ = a;
    let ext = w1.filter(|w| w.tag == 0).map(|w| w.v);
    i.w[0] = off + 2 + cc as i32; // the test-and-branch forms' else
    match i.orig & 0xff {
        0x00 | 0x01 | 0x10 | 0x16 | 0x06 | 0x0b => true,
        0x02 | 0x0c | 0x13 | 0x14 | 0x15 => b == 0 && cc == 0,
        0x05 | 0x1a | 0x47 | 0x6c | 0x6d => cc == 0,
        0x0d | 0x19 | 0x1c | 0x20 | 0x21 | 0x22 | 0x23 | 0x25 | 0x28 | 0x29 | 0x2a | 0x2b | 0x31 | 0x33 => true,
        0x27 | 0x2f => {
            i.w[1] = c.ics.len() as i32;
            c.ics.push(Ic { epoch: 0, fam: 0, cid: null_mut(), name: null_mut(), k: 0, ent: null_mut() });
            true
        }
        0x30 | 0x32 | 0x34 | 0x35 | 0x5c => match ext {
            // the next cell: two register bytes, the rest 0
            Some(w) if w & 0xffff == 0 && (w >> 16 & 255 == 0 || matches!(i.orig & 0xff, 0x35 | 0x5c)) => {
                i.w[1] = (w >> 24) as i32;
                i.w[2] = (w >> 16 & 255) as i32;
                true
            }
            _ => false,
        },
        0x44 => match ext {
            Some(w) if w & 0xff_ffff == 0 => {
                i.w[1] = (w >> 24) as i32;
                true
            }
            _ => false,
        },
        0x3e | 0x3f => true,
        0x40..=0x43 | 0x45 | 0x46 | 0x48 | 0x49 | 0x50..=0x55 => true,
        0x62..=0x69 | 0x6e | 0x6f => true,
        0x81 => b == 0 && cc == 0,
        0x9a => true,
        0xe0 | 0xe1 | 0xe5 | 0xe8 | 0xe9 => b == 0,
        0xe6 | 0xe7 => {
            i.w[0] = off + 2 + s16(v);
            true
        }
        0xf0 | 0xf2 | 0xf3 | 0xf4 | 0xf5 => true,
        _ => false,
    }
}

// ----------------------------------------------------------------- strings
/// a string's elements: L[base .. base + n], and the string whose storage
/// they are
struct Sv {
    l: O,
    base: usize,
    n: usize,
    root: O,
}
/// None: kl0.py's own code is needed (a string made elsewhere, an element
/// with no code)
unsafe fn sview(t: O) -> Option<Sv> {
    if is_bar(t) {
        return None;
    }
    if ty(t) == g!(str_t) {
        let mut l = *slot(t, g!(o_codes));
        if l.is_null() || l == f::Py_None() {
            match call_method(t, c"code_list", &[]) {
                Ok(x) => dec(x),
                Err(_) => {
                    f::PyErr_Clear();
                    return None;
                }
            }
            l = *slot(t, g!(o_codes));
        }
        if l.is_null() || f::PyList_CheckExact(l) == 0 {
            return None;
        }
        return Some(Sv { l, base: 0, n: llen(l), root: t });
    }
    if ty(t) == g!(substr_t) {
        let r = *slot(t, g!(o_root));
        if r.is_null() || ty(r) != g!(str_t) {
            return None;
        }
        // elements of another size than its root's (set_word/2 changed the
        // descriptor, Kappa-II): kl0.py's
        if stype(t) != stype(r) {
            return None;
        }
        let v = sview(r)?;
        let (p, n) = (int_of(*slot(t, g!(o_pos)))? as usize, int_of(*slot(t, g!(o_n)))? as usize);
        let end = (p + n).min(v.n);
        let p = p.min(end);
        return Some(Sv { l: v.l, base: p, n: end - p, root: r });
    }
    None
}
unsafe fn stype(t: O) -> i64 {
    int_of(*slot(t, g!(o_type))).unwrap_or(-1)
}
unsafe fn dirty(root: O) {
    set_slot(root, g!(o_text), inc(f::Py_None()));
}
#[inline(always)]
unsafe fn el(v: &Sv, i: usize) -> O {
    lget(v.l, v.base + i)
}
unsafe fn eq_codes(a: &Sv, b: &Sv) -> bool {
    a.n == b.n
        && (0..a.n).all(|i| {
            let (x, y) = (el(a, i), el(b, i));
            x == y || int_of(x) == int_of(y)
        })
}
unsafe fn slice(v: &Sv, from: usize, n: usize) -> O {
    f::PyList_GetSlice(v.l, (v.base + from) as isize, (v.base + from + n) as isize)
}
/// two strings unify (and are ==) when both are empty, of one type
pub unsafe fn both_empty(a: O, b: O) -> R<bool> {
    let n = |t: O| -> R<usize> {
        if let Some(v) = sview(t) {
            return Ok(v.n);
        }
        let l = call_method(t, c"code_list", &[])?;
        let n = f::PyObject_Size(l) as usize;
        dec(l);
        Ok(n)
    };
    Ok(stype(a) == stype(b) && n(a)? == 0 && n(b)? == 0)
}

// ------------------------------------------------------------------- terms
/// kl0 heap_value: a slot's or a heap vector's element; None: refused there
#[inline(always)]
unsafe fn heap_value(t: O) -> Option<O> {
    let t = deref(t);
    // a list, or an unbound variable (F6-47)
    if is_cons(t) && !frozen(t) || !is_bar(t) && is_var(t) {
        return None;
    }
    Some(obj(t))
}
type Seen = HashMap<usize, O>;
/// kl0 _struct_copy (a new reference)
unsafe fn struct_copy(t: O, seen: &mut Seen) -> R<O> {
    let _d = Deep::new()?;
    let mut t = deref(t);
    if is_bar(t) {
        return Ok(obj(t));
    }
    if is_var(t) {
        let v = *seen.entry(t as usize).or_insert_with(|| new_var());
        return Ok(inc(v));
    }
    if is_cons(t) {
        let resolved = |t: O| truth_slot(t, g!(o_resolved));
        let mut cars = vec![];
        while is_cons(t) && !(resolved(t) || frozen(t)) {
            cars.push(struct_copy(lget(cargs(t), 0), seen)?);
            t = deref(lget(cargs(t), 1));
        }
        let (mut out, mut ok);
        if is_cons(t) {
            out = inc(t);
            ok = resolved(t);
        } else {
            out = struct_copy(t, seen)?;
            ok = !is_var(out) && !is_vec(out);
        }
        while let Some(c) = cars.pop() {
            ok = ok && !is_var(c) && !is_vec(c) && (!is_cons(c) || resolved(c));
            out = cons(c, out);
            if ok {
                *slot(out, g!(o_resolved)) = inc(f::Py_True());
            }
        }
        return Ok(out);
    }
    if is_vec(t) && !is_heap(t) {
        return Ok(vec_of(copy_args(vargs(t), seen)?, false));
    }
    Ok(inc(t))
}
unsafe fn copy_args(l: O, seen: &mut Seen) -> R<O> {
    let n = llen(l);
    let m = list_new(n);
    for i in 0..n {
        lset(m, i, struct_copy(lget(l, i), seen)?);
    }
    Ok(m)
}
unsafe fn seen_done(s: Seen) {
    for (_, v) in s {
        dec(v);
    }
}
/// kl0 frozen_copy
unsafe fn frozen_copy(t: O) -> R<O> {
    let t = deref(t);
    if frozen(t) {
        return Ok(inc(t));
    }
    let mut seen = Seen::new();
    let r = if is_cons(t) {
        let c = struct_copy(t, &mut seen)?;
        let l = cargs(c);
        let n = cons(inc(lget(l, 0)), inc(lget(l, 1)));
        dec(c);
        *slot(n, g!(o_frozen_cons)) = inc(f::Py_True());
        n
    } else if is_vec(t) && !is_heap(t) {
        let n = vec_of(copy_args(vargs(t), &mut seen)?, true);
        *slot(n, g!(o_frozen_vec)) = inc(f::Py_True());
        n
    } else {
        obj(t)
    };
    seen_done(seen);
    Ok(r)
}
/// kl0 melted_copy(t, {})
unsafe fn melted_copy(t: O) -> R<O> {
    let t = deref(t);
    let mut seen = Seen::new();
    let r = if is_cons(t) && frozen(t) {
        let u = cons(inc(lget(cargs(t), 0)), inc(lget(cargs(t), 1)));
        let r = struct_copy(u, &mut seen)?;
        dec(u);
        r
    } else if is_vec(t) && frozen(t) {
        vec_of(copy_args(vargs(t), &mut seen)?, false)
    } else {
        struct_copy(t, &mut seen)?
    };
    seen_done(seen);
    Ok(r)
}

/// kl0 _lt_keys' order of A and B: -1, 0, 1 (less, equal, greater), or None
/// where it needs kl0.py (or refuses)
unsafe fn order(a: O, b: O) -> Option<i32> {
    if is_bar(a) || is_bar(b) {
        return None;
    }
    if let (Some(x), Some(y)) = (int_of(a), int_of(b)) {
        return Some((x > y) as i32 - (x < y) as i32);
    }
    let (fa, fb) = (is_flt(a), is_flt(b));
    if fa && fb {
        let (x, y) = (flt_value(flt_bits(a)), flt_value(flt_bits(b)));
        if x.is_nan() || y.is_nan() {
            return None;
        }
        return Some((x > y) as i32 - (x < y) as i32);
    }
    if fa && is_int(b) {
        return Some(1);
    }
    if is_int(a) && fb {
        return Some(-1);
    }
    if is_atom(a) && is_atom(b) {
        let r = f::PyUnicode_Compare(*slot(a, g!(o_name_atom)), *slot(b, g!(o_name_atom)));
        if !f::PyErr_Occurred().is_null() {
            f::PyErr_Clear();
            return None;
        }
        return Some(r.signum());
    }
    None
}

// ------------------------------------------------------------------- slots
/// OBJ's slot named by the atom NAME: its list and index
unsafe fn find_slot(e: *mut Eng, cp: *mut CodeN, ici: usize, o: O, name: O) -> R<Option<(O, usize)>> {
    let (cid, inst) = if is_instance(o) {
        (*slot(o, g!(o_cid_inst)), true)
    } else if is_classref(o) {
        (*slot(o, g!(o_cid_ref)), false)
    } else {
        return Ok(None);
    };
    if !is_atom(name) {
        return Ok(None);
    }
    let fm = fam(&mut *e);
    let ic = (&mut (*cp).ics).as_mut_ptr().add(ici);
    // the class and the atom are kept by what the cache was made from: an
    // object of the class, and the atom table; a class's name string freed
    // would need its library gone, which moves EPOCH
    let k = if (*ic).epoch == EPOCH && (*ic).fam == fm && (*ic).cid == cid && (*ic).name == name && (*ic).ent as usize == inst as usize
    {
        (*ic).k
    } else {
        let r = helper(c"_slot_k", &[(*e).m, o, name])?;
        if r == f::Py_None() {
            dec(r);
            return Ok(None);
        }
        let k = int_of(r).unwrap_or(0) as usize;
        dec(r);
        (*cp).refs.push(inc(cid));
        (*cp).refs.push(inc(name));
        *ic = Ic { epoch: EPOCH, fam: fm, cid, name, k, ent: inst as usize as *const Entry };
        k
    };
    let l = if inst {
        *slot(o, g!(o_slots))
    } else {
        // null: the class is not generated yet
        f::PyDict_GetItemWithError((*e).class_slots, cid)
    };
    if l.is_null() || f::PyList_CheckExact(l) == 0 || k >= llen(l) {
        return Ok(None);
    }
    Ok(Some((l, k)))
}

// ------------------------------------------------------------ the built-ins
pub unsafe fn exec(e: *mut Eng, cp: *mut CodeN, off: i32) -> R<()> {
    let ins = &*(*cp).ins.as_ptr().add(off as usize);
    let s = &mut *(*e).cur;
    let (a, b, c) = (ins.a as usize, ins.b as usize, ins.c as usize);
    macro_rules! pyh {
        () => {
            py!(e, cp, off)
        };
    }
    macro_rules! next {
        () => {{
            s.off = off + 1;
            return Ok(());
        }};
        ($k:expr) => {{
            s.off = off + $k;
            return Ok(());
        }};
    }
    macro_rules! test {
        ($t:expr) => {{
            if $t {
                next!()
            } else {
                return fail(e);
            }
        }};
    }
    macro_rules! branch {
        ($t:expr) => {{
            s.off = if $t { off + 1 } else { ins.w[0] };
            return Ok(());
        }};
    }
    macro_rules! some {
        ($t:expr) => {
            match $t {
                Some(x) => x,
                None => pyh!(),
            }
        };
    }
    macro_rules! int {
        ($i:expr) => {
            some!(int_of(s.xd($i)))
        };
    }
    macro_rules! seti {
        ($r:expr, $v:expr) => {
            s.xs($r, mkint($v))
        };
    }
    macro_rules! bound_kind {
        ($t:expr, $x:expr) => {{
            let t = $t;
            !is_bar(t) && $x(t)
        }};
    }
    match ins.op & 0xff {
        // type tests
        0x00 => test!(is_atom(s.xd(a))),
        0x01 => test!(is_int(s.xd(a))),
        0x02 => test!(is_flt(s.xd(a))),
        // a frozen list is none (kl0 is_list, F6-46)
        0x0c => test!(is_list(s.xd(a))),
        0x10 => test!(bound_kind!(s.xd(a), |t| is_var(t))),
        0x16 => test!(!bound_kind!(s.xd(a), |t| is_var(t))),
        0x13 => {
            let t = s.xd(a);
            test!(is_int(t) || is_flt(t))
        }
        0x14 => {
            let t = s.xd(a);
            test!(is_int(t) || is_atom(t) || is_flt(t))
        }
        0x15 => {
            let t = s.xd(a);
            test!(is_vec(t) || is_cons(t) || is_str(t))
        }
        0x05 | 0x06 => {
            let t = s.xd(a);
            if is_vec(t) && !plain(t) {
                pyh!()
            }
            if is_vec(t) && is_heap(t) == (ins.op & 0xff == 0x05) {
                seti!(b, llen(vargs(t)) as i64);
                next!()
            }
            return fail(e);
        }
        0x0b => {
            let t = s.xd(a);
            if !is_str(t) {
                return fail(e);
            }
            let v = some!(sview(t));
            let ty = inc(*slot(t, g!(o_type)));
            seti!(b, v.n as i64);
            s.xs(c, ty);
            next!()
        }
        0x0d => {
            let t = s.xd(a);
            if is_instance(t) || is_classref(t) {
                let (x, y) = (new_var(), new_var());
                s.xs(b, x);
                s.xs(c, y);
                next!()
            }
            return fail(e);
        }
        // vectors
        0x19 | 0x1a => {
            let n = int!(b);
            if n < 0 && ins.op & 0xff == 0x19 || n > 1 << 28 {
                pyh!()
            }
            let n = n.max(0) as usize;
            let l = list_new(n);
            if ins.op & 0xff == 0x19 {
                for i in 0..n {
                    lset(l, i, inc(g!(zero)));
                }
                s.xs(a, vec_of(l, true));
            } else {
                for i in 0..n {
                    lset(l, i, new_var());
                }
                s.xs(a, vec_of(l, false));
            }
            next!()
        }
        0x20 | 0x21 | 0x22 => {
            let t = s.xd(a);
            if !is_vec(t) || !plain(t) {
                pyh!()
            }
            let (i, r) = match ins.op & 0xff {
                0x20 => (int!(b), c),
                0x21 => (0, b),
                _ => (1, b),
            };
            if i < 0 || i as usize >= llen(vargs(t)) {
                pyh!()
            }
            let v = inc(lget(vargs(t), i as usize));
            s.xs(r, v);
            next!()
        }
        0x28 | 0x29 | 0x2a => {
            let t = s.xd(a);
            if !is_vec(t) || !plain(t) {
                pyh!()
            }
            let (i, r) = match ins.op & 0xff {
                0x28 => (int!(b), c),
                0x29 => (0, b),
                _ => (1, b),
            };
            if i < 0 || i as usize >= llen(vargs(t)) {
                pyh!()
            }
            let x = s.xg(r);
            let v = if is_heap(t) { some!(heap_value(x)) } else { obj(deref(x)) };
            // the register may have been made by the read
            let t = s.xd(a);
            lset(vargs(t), i as usize, v);
            next!()
        }
        0x30 => {
            let t = s.xd(a);
            let (p, n) = (int!(b), int!(c));
            // a part of a heap vector is its own cells (kl0.HeapPart)
            if !is_vec(t) || is_heap(t) && !frozen(t) || p < 0 || n < 0 || p + n > llen(vargs(t)) as i64 {
                pyh!()
            }
            let l = f::PyList_GetSlice(vargs(t), p as isize, (p + n) as isize);
            s.xs(ins.w[1] as usize, vec_of(l, false));
            next!(2)
        }
        0x31 => {
            let t = s.xd(a);
            let p = int!(b);
            if !is_vec(t) || is_heap(t) && !frozen(t) || p < 0 || p > llen(vargs(t)) as i64 {
                pyh!()
            }
            let l = f::PyList_GetSlice(vargs(t), p as isize, llen(vargs(t)) as isize);
            s.xs(c, vec_of(l, false));
            next!()
        }
        0x34 => {
            let t = s.xd(a);
            let (p, n) = (int!(b), int!(c));
            let u = s.xd(ins.w[1] as usize);
            if !is_vec(t) || !is_vec(u) || !plain(t) || !plain(u) || p < 0 || n < 0 {
                pyh!()
            }
            let (l, m) = (vargs(t), vargs(u));
            if p + n > llen(l) as i64 || (llen(m) as i64) < n {
                pyh!()
            }
            // (kl0.py copies the source first: the two may be one vector)
            if l == m && p != 0 {
                pyh!()
            }
            let heap = is_heap(t);
            if heap && (0..n as usize).any(|i| {
                let x = deref(lget(m, i));
                is_cons(x) && !frozen(x) || !is_bar(x) && is_var(x)
            }) {
                pyh!()
            }
            for i in 0..n as usize {
                lset(l, p as usize + i, obj(deref(lget(m, i))));
            }
            next!(2)
        }
        0x6e => {
            let t = s.xd(a);
            if !is_vec(t) || is_heap(t) || s.xd(b) != g!(nil) {
                pyh!()
            }
            let l = vargs(t);
            let mut out = inc(g!(nil));
            for i in (0..llen(l)).rev() {
                out = cons(inc(lget(l, i)), out);
            }
            s.xs(c, out);
            next!()
        }
        0x6f => {
            let mut t = s.xd(a);
            if is_bar(t) || is_var(t) {
                pyh!()
            }
            let l = list_new(0);
            while is_cons(t) {
                f::PyList_Append(l, lget(cargs(t), 0));
                t = deref(lget(cargs(t), 1));
            }
            let t = obj(t);
            s.xs(b, vec_of(l, false));
            s.xs(c, t);
            next!()
        }
        0x3e => {
            // a frozen variable is kl0.FrozenVar
            if bound_kind!(s.xd(a), |t| is_var(t)) {
                pyh!()
            }
            let v = frozen_copy(s.xg(a))?;
            s.xs(b, v);
            next!()
        }
        0x3f => {
            // F6-45: a list or stack vector not frozen is refused; a
            // frozen variable, too, is kl0.py's
            if !frozen(s.xd(a)) {
                pyh!()
            }
            let v = melted_copy(s.xg(a))?;
            s.xs(b, v);
            next!()
        }
        0x25 => {
            let t = s.xd(a);
            if !is_classref(t) {
                pyh!()
            }
            let t = inc(t);
            s.xs(b, t);
            next!()
        }
        // slots
        0x27 => {
            let (o, n) = (s.xd(a), s.xd(b));
            let (l, k) = some!(find_slot(e, cp, ins.w[1] as usize, o, n)?);
            s.xs(c, inc(lget(l, k)));
            next!()
        }
        0x2f => {
            let (o, n) = (s.xd(a), s.xd(b));
            let (l, k) = some!(find_slot(e, cp, ins.w[1] as usize, o, n)?);
            let o = inc(o);
            let v = heap_value(s.xg(c));
            if let Some(v) = v {
                lset(l, k, v);
            }
            dec(o);
            if v.is_none() {
                pyh!()
            }
            next!()
        }
        // strings
        0x1c => {
            let n = int!(b);
            let t = s.xd(c);
            if n < 0 || n > 1 << 28 || !is_int(t) {
                pyh!()
            }
            let l = list_new(n as usize);
            for i in 0..n as usize {
                lset(l, i, inc(g!(zero)));
            }
            let v = str_of(l, t);
            s.xs(a, v);
            next!()
        }
        0x23 => {
            let t = s.xd(a);
            let v = some!(sview(t));
            let i = int!(b);
            if i < 0 || i as usize >= v.n {
                pyh!()
            }
            let x = el(&v, i as usize);
            if stype(t) == 32 {
                let n = some!(int_of(x));
                seti!(c, if n & 0x8000_0000 != 0 { n - (1 << 32) } else { n });
            } else {
                s.xs(c, inc(x));
            }
            next!()
        }
        0x2b => {
            let t = s.xd(a);
            let v = some!(sview(t));
            let i = int!(b);
            let xo = s.xd(c);
            let x = some!(int_of(xo));
            if i < 0 || i as usize >= v.n || x < 0 && (stype(t) != 32 || x < -0x8000_0000) {
                pyh!()
            }
            let n = if x < 0 { mkint(x & 0xffff_ffff) } else { inc(xo) };
            lset(v.l, v.base + i as usize, n);
            dirty(v.root);
            next!()
        }
        0x32 => {
            let t = s.xd(a);
            let v = some!(sview(t));
            let (p, n) = (int!(b), int!(c));
            if p < 0 || n < 0 || p + n > v.n as i64 {
                pyh!()
            }
            let u = alloc(g!(substr_t));
            *slot(u, g!(o_root)) = inc(v.root);
            *slot(u, g!(o_pos)) = mkint(v.base as i64 + p);
            *slot(u, g!(o_n)) = mkint(n);
            *slot(u, g!(o_text)) = inc(f::Py_None());
            *slot(u, g!(o_codes)) = inc(f::Py_None());
            *slot(u, g!(o_type)) = inc(*slot(t, g!(o_type)));
            s.xs(ins.w[1] as usize, u);
            next!(2)
        }
        0x33 => {
            let t = s.xd(a);
            let v = some!(sview(t));
            let p = int!(b);
            if p < 0 || p as usize > v.n {
                pyh!()
            }
            let u = str_of(slice(&v, p as usize, v.n - p as usize), *slot(t, g!(o_type)));
            s.xs(c, u);
            next!()
        }
        0x35 => {
            // D (A), P (B), N (C), S (w1), I (w2)
            let (d, u) = (s.xd(a), s.xd(ins.w[1] as usize));
            let (vd, vs) = (some!(sview(d)), some!(sview(u)));
            let (p, n, i) = (int!(b), int!(c), int!(ins.w[2] as usize));
            if stype(d) != stype(u) || p.min(n).min(i) < 0 || p + n > vd.n as i64 || i + n > vs.n as i64 {
                pyh!()
            }
            let part = slice(&vs, i as usize, n as usize);
            for k in 0..n as usize {
                lset(vd.l, vd.base + p as usize + k, inc(lget(part, k)));
            }
            dec(part);
            dirty(vd.root);
            next!(2)
        }
        0x5c => {
            let v = some!(sview(s.xd(a)));
            let (i, z, k) = (int!(b), int!(c), int!(ins.w[1] as usize));
            if i.min(z) < 0 || i.max(z) >= v.n as i64 {
                pyh!()
            }
            let step = if i > z { -1 } else { 1 };
            let mut j = i;
            loop {
                if int_of(el(&v, j as usize)) == Some(k) {
                    seti!(ins.w[2] as usize, j);
                    next!(2)
                }
                if j == z {
                    return fail(e);
                }
                j += step;
            }
        }
        0x68 | 0x69 => {
            let (x, y) = (s.xd(a), s.xd(b));
            let (vx, vy) = (some!(sview(x)), some!(sview(y)));
            test!(eq_codes(&vx, &vy) == (ins.op & 0xff == 0x68))
        }
        // arithmetic
        0x40..=0x43 => {
            let (x, y) = (s.xd(a), s.xd(b));
            let o = ins.op & 0xff;
            if let (Some(x), Some(y)) = (int_of(x), int_of(y)) {
                let r = match o {
                    0x40 => x.checked_add(y).and_then(int32),
                    0x41 => x.checked_sub(y).and_then(int32),
                    0x42 => x.checked_mul(y).and_then(int32),
                    _ => trunc_div(x, y),
                };
                seti!(c, some!(r));
                next!()
            }
            if is_flt(x) && is_flt(y) {
                let (x, y) = (flt_value(flt_bits(x)), flt_value(flt_bits(y)));
                let r = match o {
                    0x40 => x + y,
                    0x41 => x - y,
                    0x42 => x * y,
                    _ => {
                        if y == 0.0 {
                            pyh!()
                        }
                        x / y
                    }
                };
                let r = flt_new(some!(flt_of(r)));
                s.xs(c, r);
                next!()
            }
            pyh!()
        }
        0x44 => {
            let (x, y) = (int!(a), int!(b));
            let q = some!(trunc_div(x, y));
            seti!(c, q);
            seti!(ins.w[1] as usize, x - q * y);
            next!(2)
        }
        0x45 | 0x46 | 0x48 | 0x49 => {
            let x = int!(a);
            let k = b as i64;
            let r = match ins.op & 0xff {
                0x45 => x.checked_add(k).and_then(int32),
                0x46 => x.checked_sub(k).and_then(int32),
                0x48 => x.checked_mul(k).and_then(int32),
                _ => trunc_div(x, k),
            };
            seti!(c, some!(r));
            next!()
        }
        0x50 | 0x51 | 0x52 => {
            let (x, y) = (int!(a), int!(b));
            if int32(x).is_none() || int32(y).is_none() {
                pyh!()
            }
            seti!(
                c,
                match ins.op & 0xff {
                    0x50 => x & y,
                    0x51 => x | y,
                    _ => x ^ y,
                }
            );
            next!()
        }
        0x53 => {
            let x = int!(a);
            seti!(b, !x);
            next!()
        }
        0x54 | 0x55 => {
            let (x, n) = (int!(a), int!(b));
            if !(0..=31).contains(&n) || int32(x).is_none() {
                pyh!()
            }
            let r = if ins.op & 0xff == 0x54 {
                let r = x << n;
                if x < 0 || r >= 1 << 32 {
                    pyh!()
                }
                if r >= 1 << 31 {
                    r - (1 << 32)
                } else {
                    r
                }
            } else if x < 0 && n > 0 {
                (x & 0xffff_ffff) >> n
            } else {
                x >> n
            };
            seti!(c, r);
            next!()
        }
        0x6c => {
            let t = s.xd(a);
            if is_flt(t) {
                let t = inc(t);
                s.xs(b, t);
                next!()
            }
            let n = some!(int_of(t).and_then(int32));
            s.xs(b, flt_new(flt_of_int(n)));
            next!()
        }
        0x47 => {
            let t = s.xd(a);
            if is_flt(t) {
                let f = some!(flt_of(-flt_value(flt_bits(t))));
                s.xs(b, flt_new(f));
                next!()
            }
            // the least integer has no negative: kl0.py traps
            seti!(b, some!(int_of(t).and_then(|n| int32(-n))));
            next!()
        }
        0x6d => {
            let t = s.xd(a);
            if !is_flt(t) {
                pyh!()
            }
            let x = flt_value(flt_bits(t));
            if !(x.abs() < 4294967296.0) {
                pyh!()
            }
            seti!(b, some!(int32(x as i64)));
            next!()
        }
        // comparison
        0x66 | 0x67 | 0xf4 | 0xf5 => {
            let (x, y) = (s.xd(a), s.xd(b));
            let less = some!(order(x, y)) < 0;
            match ins.op & 0xff {
                0x66 => test!(less),
                0x67 => test!(!less),
                0xf4 => branch!(less),
                _ => branch!(!less),
            }
        }
        0x62 | 0x64 => {
            let x = s.xg(a);
            let y = s.xg(b);
            test!(same_term(x, y)?)
        }
        0x63 | 0x65 => {
            let x = s.xg(a);
            let y = s.xg(b);
            test!(!same_term(x, y)?)
        }
        0xf0 | 0xf2 => {
            let x = s.xg(a);
            let y = s.xg(b);
            branch!(same_term(x, y)?)
        }
        0xf3 => {
            let x = s.xg(a);
            let y = s.xg(b);
            branch!(!same_term(x, y)?)
        }
        0xe0 => branch!(is_atom(s.xd(a))),
        0xe1 => branch!(is_int(s.xd(a))),
        0xe5 => branch!(is_list(s.xd(a))),
        0xe8 => {
            let t = s.xd(a);
            branch!(is_int(t) || is_flt(t))
        }
        0xe9 => {
            let t = s.xd(a);
            branch!(is_int(t) || is_atom(t) || is_flt(t))
        }
        0xe6 => branch!(bound_kind!(s.xd(a), |t| is_var(t))),
        0xe7 => branch!(!bound_kind!(s.xd(a), |t| is_var(t))),
        0x81 => {
            let d = if s.b0.is_null() { 0 } else { (*s.b0).depth };
            seti!(a, d as i64);
            next!()
        }
        0x9a => next!(),
        _ => pyh!(),
    }
}
