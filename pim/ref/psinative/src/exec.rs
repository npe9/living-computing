//! The instruction loop: kl0.Machine.solve's, exec1's and the op_
//! handlers', each arm the kl0.py method of the same opcode.  An arm runs
//! only what its method does without refusing; anything else (a refusal, an
//! operand pattern not covered, a trap) goes to kl0.py's own handler with
//! nothing changed yet (`py_step`), so that it does or says what kl0.py's
//! does.
use crate::code::*;
use crate::g;
use crate::obj::*;
use crate::state::*;
use pyo3_ffi as f;
use std::collections::HashMap;
use std::ptr::null_mut;

/// goes to kl0.py's handler
#[macro_export]
macro_rules! py {
    ($e:expr, $c:expr, $off:expr) => {
        return $crate::exec::py_step($e, $c, $off)
    };
}

pub unsafe fn py_step(e: *mut Eng, c: *mut CodeN, off: i32) -> R<()> {
    let s = &mut *(*e).cur;
    s.flush();
    let (op, fl, p, a, b, cc, v) = {
        let n = (*c).ins.len();
        if off >= 0 && (off as usize) < n {
            let i = &(&(*c).ins)[off as usize];
            (i.orig, i.fl, i.p, i.a, i.b, i.c, i.v)
        } else {
            (0x3fe, 0, null_mut(), 0, 0, 0, 0)
        }
    };
    (&mut (*e).fell)[op as usize] += 1;
    if fl == 9 && !p.is_null() {
        let args =
            [(*e).m, inc((*c).py), mkint(off as i64), mkint(a as i64), mkint(b as i64), mkint(cc as i64), mkint(v as i64)];
        let r = f::PyObject_Vectorcall(p, args.as_ptr(), 7, null_mut());
        for a in &args[1..] {
            dec(*a);
        }
        dec(ck(r)?);
        return Ok(());
    }
    let n = mkint(off as i64);
    let r = helper(c"_exec", &[(*e).m, (*c).py, n]);
    dec(n);
    dec(r?);
    Ok(())
}

/// kl0 frozen_list: the refusal of a frozen list T read as a list (F6-46)
#[inline(always)]
unsafe fn frozen_list(t: O, what: &std::ffi::CStr) -> R<()> {
    if is_cons(t) && truth_slot(t, g!(o_frozen_cons)) {
        return frozen_refused(t, what);
    }
    Ok(())
}
#[cold]
unsafe fn frozen_refused(t: O, what: &std::ffi::CStr) -> R<()> {
    let w = ck(f::PyUnicode_FromString(what.as_ptr()))?;
    let r = helper(c"_frozen_list", &[t, w]);
    dec(w);
    dec(r?);
    Ok(())
}

// ------------------------------------------------------------ binding, fail
/// V := T (borrowed), trailed
#[inline(always)]
pub unsafe fn bind(e: *mut Eng, v: O, t: O) -> R<()> {
    (*(v as *mut VarObj)).refp = obj(t);
    (*(*e).cur).trail.push(inc(v));
    if !(*e).hooked.is_null() {
        return bind_hooked(e, v, t);
    }
    Ok(())
}
#[cold]
unsafe fn bind_hooked(e: *mut Eng, v: O, t: O) -> R<()> {
    if cks(f::PyDict_Contains((*e).hooked, v))? == 1 {
        (*(*e).cur).flush();
        dec(helper(c"_hook_bound", &[(*e).m, v, t])?);
    }
    Ok(())
}
/// kl0 Machine.fail
pub unsafe fn native_fail(e: *mut Eng) -> R<()> {
    let s = &mut *(*e).cur;
    let (alt, off, tl, rbase, rn) = match s.ch.last() {
        None => {
            s.jump(NONE, 0);
            return Ok(());
        }
        Some(c) => (c.alt, c.off, c.trail, c.rbase, c.rn),
    };
    let mut undone = false;
    while s.trail.len() > tl {
        let v = s.trail.pop().unwrap_unchecked();
        if is_var(v) {
            let p = v as *mut VarObj;
            let old = std::mem::replace(&mut (*p).refp, null_mut());
            dec(v);
            xdec(old);
        } else {
            // a HookUndo: undone by setting its ref
            // (or an OnBacktrack, whose goal goes on the machine's list)
            let r = f::PyObject_SetAttrString(v, c"ref".as_ptr(), f::Py_None());
            dec(v);
            cks(r)?;
            undone = true;
        }
    }
    if !s.wake.is_null() {
        dec(std::mem::replace(&mut s.wake, null_mut()));
    }
    for i in 0..rn {
        let v = *s.rs.get_unchecked(rbase + i);
        if !v.is_null() {
            vinc(v);
        }
        let old = std::mem::replace(s.x.get_unchecked_mut(i), v);
        vdec(old);
    }
    for i in rn..s.hi {
        let old = std::mem::replace(&mut s.x[i], null_mut());
        vdec(old);
    }
    s.hi = rn;
    let c = s.ch.last().unwrap_unchecked();
    let (env, cont, b0) = (frame_inc(c.env), c.cont.dup(), lvl_inc(c.b0));
    s.set_env(env);
    s.set_cont(cont);
    s.set_b0(b0);
    s.jump(alt, off);
    if undone {
        dec(helper(c"_back_goals", &[(*e).m])?);
    }
    Ok(())
}
#[inline(always)]
pub unsafe fn fail(e: *mut Eng) -> R<()> {
    if !(*e).fail_hook.is_null() {
        let h = inc((*e).fail_hook);
        (*(*e).cur).flush();
        let r = f::PyObject_CallNoArgs(h);
        dec(h);
        dec(ck(r)?);
        return Ok(());
    }
    native_fail(e)
}

/// how deep the recursions over terms are; past LIMIT the RecursionError
/// kl0.py's own recursion gives (at another depth), not the C stack's end
pub struct Deep;
static mut DEEP: u32 = 0;
const LIMIT: u32 = 20_000;
impl Deep {
    #[inline(always)]
    pub unsafe fn new() -> R<Deep> {
        if DEEP >= LIMIT {
            f::PyErr_SetString(f::PyExc_RecursionError, c"psinative: a term nested too deep".as_ptr());
            return Err(Exc);
        }
        DEEP += 1;
        Ok(Deep)
    }
}
impl Drop for Deep {
    #[inline(always)]
    fn drop(&mut self) {
        unsafe { DEEP -= 1 }
    }
}

/// kl0 Machine.unify
pub unsafe fn unify(e: *mut Eng, a: O, b: O) -> R<bool> {
    let (mut a, mut b) = (a, b);
    loop {
        a = deref(a);
        b = deref(b);
        if a == b {
            return Ok(true);
        }
        if !is_bar(a) && is_var(a) {
            if !is_bar(b)
                && is_var(b)
                && !(*e).hooked.is_null()
                && cks(f::PyDict_Contains((*e).hooked, a))? == 1
                && cks(f::PyDict_Contains((*e).hooked, b))? == 0
            {
                bind(e, b, a)?;
                return Ok(true);
            }
            bind(e, a, b)?;
            return Ok(true);
        }
        if !is_bar(b) && is_var(b) {
            bind(e, b, a)?;
            return Ok(true);
        }
        if is_bar(a) || is_bar(b) {
            return Ok(false);
        }
        let (ta, tb) = (ty(a), ty(b));
        if ta == g!(atom_t) || tb == g!(atom_t) {
            return Ok(false);
        }
        if f::PyLong_Check(a) != 0 && f::PyLong_Check(b) != 0 {
            if ta == std::ptr::addr_of_mut!(f::PyBool_Type) {
                return Ok(false);
            }
            return Ok(match (int_of(a), int_of(b)) {
                (Some(x), Some(y)) => x == y,
                _ => cks(f::PyObject_RichCompareBool(a, b, f::Py_EQ))? == 1,
            });
        }
        if ta != tb && !(is_str(a) && is_str(b)) {
            return Ok(false);
        }
        if ta == g!(vec_t) && !(plain(a) && plain(b)) {
            return parts(e, a, b);
        }
        if ta == g!(cons_t) || ta == g!(vec_t) {
            frozen_list(a, c"unify")?;
            frozen_list(b, c"unify")?;
            let (la, lb) = if ta == g!(cons_t) { (cargs(a), cargs(b)) } else { (vargs(a), vargs(b)) };
            let n = llen(la);
            if n != llen(lb) {
                return Ok(false);
            }
            if n == 0 {
                return Ok(true);
            }
            for i in 0..n - 1 {
                let _d = Deep::new()?;
                if !unify(e, lget(la, i), lget(lb, i))? {
                    return Ok(false);
                }
            }
            // the last pair without recursion (a list's cdrs)
            a = lget(la, n - 1);
            b = lget(lb, n - 1);
            continue;
        }
        if ta == g!(flt_t) {
            return Ok(flt_bits(a) == flt_bits(b));
        }
        if ta == g!(classref_t) {
            return same_cid(*slot(a, g!(o_cid_ref)), *slot(b, g!(o_cid_ref)));
        }
        if is_str(a) {
            return crate::builtins::both_empty(a, b);
        }
        return Ok(false);
    }
}
/// unify (E given) or same_term (E null) of two vectors, one at least a part
/// of another heap vector (kl0.HeapPart): over copies of their elements
#[cold]
unsafe fn parts(e: *mut Eng, a: O, b: O) -> R<bool> {
    let _d = Deep::new()?;
    let la = ck(f::PySequence_List(vargs(a)))?;
    let lb = match ck(f::PySequence_List(vargs(b))) {
        Ok(l) => l,
        Err(x) => {
            dec(la);
            return Err(x);
        }
    };
    let mut r = Ok(llen(la) == llen(lb));
    let mut i = 0;
    while i < llen(la) && matches!(r, Ok(true)) {
        let (x, y) = (lget(la, i), lget(lb, i));
        r = if e.is_null() { same_term(x, y) } else { unify(e, x, y) };
        i += 1;
    }
    dec(la);
    dec(lb);
    r
}
unsafe fn same_cid(a: O, b: O) -> R<bool> {
    Ok(a == b || cks(f::PyObject_RichCompareBool(a, b, f::Py_EQ))? == 1)
}
/// kl0 same_term (`==`)
pub unsafe fn same_term(a: O, b: O) -> R<bool> {
    let (mut a, mut b) = (a, b);
    loop {
        a = deref(a);
        b = deref(b);
        if a == b {
            return Ok(true);
        }
        if is_bar(a) || is_bar(b) {
            return Ok(false);
        }
        if is_int(a) && is_int(b) {
            return Ok(match (int_of(a), int_of(b)) {
                (Some(x), Some(y)) => x == y,
                _ => cks(f::PyObject_RichCompareBool(a, b, f::Py_EQ))? == 1,
            });
        }
        let ta = ty(a);
        if ta != ty(b) && !(is_str(a) && is_str(b)) {
            return Ok(false);
        }
        if ta == g!(classref_t) {
            return same_cid(*slot(a, g!(o_cid_ref)), *slot(b, g!(o_cid_ref)));
        }
        if ta == g!(flt_t) {
            return Ok(flt_bits(a) == flt_bits(b));
        }
        if ta == g!(vec_t) && !(plain(a) && plain(b)) {
            return parts(null_mut(), a, b);
        }
        if ta == g!(cons_t) || ta == g!(vec_t) {
            frozen_list(a, c"==")?;
            frozen_list(b, c"==")?;
            let (la, lb) = if ta == g!(cons_t) { (cargs(a), cargs(b)) } else { (vargs(a), vargs(b)) };
            let n = llen(la);
            if n != llen(lb) {
                return Ok(false);
            }
            if n == 0 {
                return Ok(true);
            }
            for i in 0..n - 1 {
                let _d = Deep::new()?;
                if !same_term(lget(la, i), lget(lb, i))? {
                    return Ok(false);
                }
            }
            a = lget(la, n - 1);
            b = lget(lb, n - 1);
            continue;
        }
        if is_str(a) {
            return crate::builtins::both_empty(a, b);
        }
        return Ok(false);
    }
}

// ------------------------------------------------------------------- calls
/// kl0 enter_pred, for a predicate of ARITY
#[inline(always)]
pub unsafe fn enter_pred(s: &mut State, arity: usize) {
    let n = s.ch.len();
    let d = if s.b0.is_null() { 1 } else { (*s.b0).depth + 1 };
    let l = lvl_new(n, d, s.b0); // takes b0's reference
    s.b0 = l;
    s.xs(arity, bar(n));
}
#[inline(always)]
unsafe fn dealloc(s: &mut State) {
    let env = s.env;
    s.env = null_mut();
    let c = (*env).cont.dup();
    let p = frame_inc((*env).prev);
    s.set_cont(c);
    s.env = p;
    frame_dec(env);
}
#[inline(always)]
unsafe fn set_ret(s: &mut State, c: *mut CodeN, off: i32) {
    let k = Cont { code: c, off, env: frame_inc(s.env), b0: lvl_inc(s.b0) };
    s.set_cont(k);
}
/// kl0 Machine.proceed
#[inline(always)]
pub unsafe fn proceed(e: *mut Eng) -> R<()> {
    let s = &mut *(*e).cur;
    if s.cont.code == HALT {
        s.jump(HALT, 0);
        return Ok(());
    }
    if s.cont.code == NONE {
        return Err(type_err(c"cannot unpack non-iterable NoneType object"));
    }
    let k = std::mem::replace(&mut s.cont, Cont::halt());
    if !k.env.is_null() {
        s.cont = (*k.env).cont.dup();
    }
    s.set_env(k.env);
    s.set_b0(k.b0);
    s.jump(k.code, k.off);
    Ok(())
}

/// kl0 Machine.dispatch: NAME/ARITY sent to RECV (dereferenced)
pub unsafe fn dispatch(e: *mut Eng, recv: O, name: O, arity: usize, ic: *mut Ic) -> R<()> {
    let (cid, inst) = if is_instance(recv) {
        (*slot(recv, g!(o_cid_inst)), true)
    } else if is_classref(recv) {
        (*slot(recv, g!(o_cid_ref)), false)
    } else {
        (null_mut(), false)
    };
    if cid.is_null() || !(*e).stop_before.is_null() || !(*e).dispatch_hook.is_null() {
        return slow_dispatch(e, recv, name, arity);
    }
    let fm = fam(&mut *e);
    let ent = if !ic.is_null()
        && (*ic).epoch == EPOCH
        && (*ic).cid == cid
        && (*ic).k == inst as usize
        && (*ic).fam == fm
    {
        (*ic).ent
    } else {
        let p = resolve_send(&mut *e, cid, inst, name, arity)?;
        if !ic.is_null() {
            *ic = Ic { epoch: EPOCH, fam: fm, cid, name: null_mut(), k: inst as usize, ent: p };
        }
        p
    };
    match (*ent).kind {
        Kind::Direct => {
            let s = &mut *(*e).cur;
            adopt(&mut *e, (*ent).code);
            enter_pred(s, (*ent).arity);
            s.jump((*ent).code, (*ent).off);
            Ok(())
        }
        Kind::Syn => {
            adopt(&mut *e, (*ent).code);
            (*(*e).cur).jump((*ent).code, 0);
            Ok(())
        }
        Kind::Model => {
            (*e).n_model += 1;
            let fun = inc((*ent).obj);
            let r = f::PyObject_CallOneArg(fun, (*e).m);
            dec(fun);
            dec(ck(r)?);
            Ok(())
        }
        Kind::Slow => slow_dispatch(e, recv, name, arity),
    }
}
unsafe fn slow_dispatch(e: *mut Eng, recv: O, name: O, arity: usize) -> R<()> {
    (*e).n_slow_send += 1;
    let r0 = obj(recv);
    let n = mkint(arity as i64);
    let r = helper(c"_dispatch", &[(*e).m, r0, name, n]);
    dec(r0);
    dec(n);
    dec(r?);
    Ok(())
}

// ------------------------------------------------------------- structures
#[inline(always)]
unsafe fn new_struct(s: &mut State, kind_cons: bool, n: usize) -> O {
    let base = reserve(n);
    let l = list_new(n);
    let t = if kind_cons { cons_of(l) } else { vec_of(l, false) };
    s.set_s(inc(l), true, n > 0, base);
    t
}
/// kl0 get_struct
#[inline(always)]
unsafe fn get_struct(e: *mut Eng, a: usize, kind_cons: bool, n: usize) -> R<bool> {
    let s = &mut *(*e).cur;
    let t = s.xd(a);
    if is_bar(t) {
        return Ok(false);
    }
    let tt = ty(t);
    if tt == g!(var_t) {
        // the variable kept: register A may be its only holder
        let t = inc(t);
        let new = new_struct(s, kind_cons, n);
        let r = bind(e, t, new);
        dec(new);
        dec(t);
        r?;
        return Ok(true);
    }
    if kind_cons && tt == g!(cons_t) {
        frozen_list(t, c"a list pattern")?;
        s.set_s(inc(cargs(t)), false, false, 0);
        return Ok(true);
    }
    if !kind_cons && tt == g!(vec_t) && llen(vargs(t)) == n {
        s.set_s(inc(vargs(t)), false, false, 0);
        return Ok(true);
    }
    Ok(false)
}
#[inline(always)]
unsafe fn put_struct(s: &mut State, a: usize, kind_cons: bool, n: usize) {
    let t = new_struct(s, kind_cons, n);
    s.xs(a, t);
}
/// S's next cell, or false (none left: kl0.py's handler refuses)
#[inline(always)]
unsafe fn s_ready(s: &mut State) -> bool {
    if !s.s_obj.is_null() {
        if ty(lget(s.s_obj, 0)) != std::ptr::addr_of_mut!(f::PyList_Type) {
            return false; // a kl0.HeapPart's elements
        }
        s.s_native();
    }
    !s.s_args.is_null() && s.s_i < llen(s.s_args)
}
#[inline(always)]
unsafe fn s_step(s: &mut State) {
    s.s_i += 1;
    if s.hole && s.s_i == llen(s.s_args) {
        s.hole = false;
    }
}
/// the next element as a term (borrowed), a variable made if it is new
#[inline(always)]
unsafe fn s_cell(s: &mut State) -> O {
    let k = s.s_i;
    let mut c = lget(s.s_args, k);
    if c.is_null() {
        c = new_var_num(s.s_base + k as u64);
        lset(s.s_args, k, c);
    }
    s_step(s);
    c
}
#[inline(always)]
unsafe fn unbound(c: O) -> bool {
    is_var(c) && (*(c as *mut VarObj)).refp.is_null()
}
/// kl0 _uval, the value VAL (borrowed)
#[inline(always)]
unsafe fn uval(e: *mut Eng, val: O) -> R<bool> {
    let s = &mut *(*e).cur;
    let k = s.s_i;
    let c = lget(s.s_args, k);
    if s.s_write && (c.is_null() || unbound(c)) {
        let v = obj(deref(val));
        lset(s.s_args, k, v);
        s_step(s);
        return Ok(true);
    }
    s_step(s);
    let c = inc(c);
    let v = vinc(val);
    let r = unify(e, c, v);
    dec(c);
    vdec(v);
    r
}
/// pmi 2b 2c 2e 3b 3c: the list in A, its car and cdr
#[inline(always)]
unsafe fn get_list2(e: *mut Eng, a: usize) -> R<Option<O>> {
    if !get_struct(e, a, true, 2)? {
        return Ok(None);
    }
    let s = &mut *(*e).cur;
    s.flush();
    Ok(Some(s.s_args))
}
/// kl0 _list_car_value
#[inline(always)]
unsafe fn car_value(e: *mut Eng, el: O, val: O) -> R<bool> {
    let s = &mut *(*e).cur;
    let c = lget(el, 0);
    if s.s_write && unbound(c) {
        lset(el, 0, obj(deref(val)));
        return Ok(true);
    }
    let (c, v) = (inc(c), vinc(val));
    let r = unify(e, c, v);
    dec(c);
    vdec(v);
    r
}

// --------------------------------------------------------------- constants
/// a pool constant's fresh copy: strings and structures are new at each
/// load (kl0 build), the rest is shared
pub unsafe fn clone_const(t: O) -> O {
    if is_cons(t) || is_vec(t) {
        let c = is_cons(t);
        let l = if c { cargs(t) } else { vargs(t) };
        let n = llen(l);
        let m = list_new(n);
        for i in 0..n {
            lset(m, i, clone_const(lget(l, i)));
        }
        return if c { cons_of(m) } else { vec_of(m, is_heap(t)) };
    }
    if ty(t) == g!(str_t) {
        let s = alloc(g!(str_t));
        let codes = *slot(t, g!(o_codes));
        *slot(s, g!(o_text)) = inc(*slot(t, g!(o_text)));
        *slot(s, g!(o_codes)) = if codes == f::Py_None() {
            inc(codes)
        } else {
            f::PyList_GetSlice(codes, 0, llen(codes) as isize)
        };
        *slot(s, g!(o_type)) = inc(*slot(t, g!(o_type)));
        return s;
    }
    inc(t)
}
/// the pool constant the instruction at OFF names (a new reference)
unsafe fn constant(c: *mut CodeN, off: i32) -> R<O> {
    let i = &mut (&mut (*c).ins)[off as usize];
    if i.p.is_null() {
        let n = mkint(i.q);
        let r = helper(c"_constant", &[(*c).py, n]);
        dec(n);
        let k = r?;
        (*c).refs.push(k);
        i.p = k;
    }
    Ok(clone_const(i.p))
}

/// the level N up from B0 (kl0 Level.above), its barrier
unsafe fn above(l: *mut Lvl, n: i64) -> Option<usize> {
    let mut l = l;
    if l.is_null() || (*l).depth == 0 {
        return None;
    }
    for _ in 0..n {
        l = (*l).up;
        if l.is_null() || (*l).depth == 0 {
            return None;
        }
    }
    Some((*l).b as usize)
}

/// kl0 Level.at_depth
unsafe fn at_depth(l: *mut Lvl, d: i64) -> Option<usize> {
    let mut l = l;
    while !l.is_null() && (*l).depth != 0 && (*l).depth as i64 > d {
        l = (*l).up;
    }
    if !l.is_null() && (*l).depth != 0 && (*l).depth as i64 == d {
        Some((*l).b as usize)
    } else {
        None
    }
}

static mut FUNCTORS: Option<HashMap<(usize, usize), O>> = None;
#[allow(static_mut_refs)]
unsafe fn functor(atom: O, n: usize) -> R<O> {
    let m = FUNCTORS.get_or_insert_with(HashMap::new);
    if let Some(v) = m.get(&(atom as usize, n)) {
        return Ok(inc(*v));
    }
    let k = mkint(n as i64);
    let r = helper(c"_functor", &[atom, k]);
    dec(k);
    let r = r?;
    m.insert((inc(atom) as usize, n), inc(r));
    Ok(r)
}

// ------------------------------------------------------------ the one step
/// the instruction at (C, OFF)
#[inline(always)]
pub unsafe fn step(e: *mut Eng, cp: *mut CodeN, off: i32) -> R<()> {
    let ins = &*(*cp).ins.as_ptr().add(off as usize);
    let s = &mut *(*e).cur;
    let op = ins.op;
    let (a, b, c) = (ins.a as usize, ins.b as usize, ins.c as usize);
    // a structure being written is complete before anything but a unify
    // instruction runs
    if s.hole && !(op >= 0x40 && op <= 0x4b || op == ATOM_UNIFY) {
        s.flush();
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
    macro_rules! go {
        ($t:expr) => {{
            s.off = $t;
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
    macro_rules! y {
        ($i:expr) => {{
            if s.env.is_null() || $i >= (*s.env).n {
                py!(e, cp, off)
            }
            $i
        }};
    }
    /// VAL unified with register A, kept over the call
    macro_rules! uni {
        ($x:expr, $y:expr) => {{
            let (p, q) = (vinc($x), vinc($y));
            let r = unify(e, p, q);
            vdec(p);
            vdec(q);
            r?
        }};
    }
    match op {
        UNDEC => {
            decode(&mut *e, cp, off)?;
            return step_again(e, cp, off);
        }
        PY => return py_step(e, cp, off),
        // control
        0x5f => {
            let fr = frame_new(a, s.env, s.cont.dup(), lvl_inc(s.b0));
            s.env = fr;
            next!()
        }
        0xf1 => {
            if s.env.is_null() {
                py!(e, cp, off)
            }
            dealloc(s);
            return proceed(e);
        }
        0xf0 => return proceed(e),
        0xd2 => {
            s.cut(bb(s.b0));
            return proceed(e);
        }
        0xdc | 0xd0 => {
            s.cut(bb(s.b0));
            next!()
        }
        0xd1 | 0xd3 | 0xd4 | 0xd6 => {
            if s.env.is_null() {
                py!(e, cp, off)
            }
            s.cut(bb((*s.env).b0));
            match op {
                0xd4 => {
                    dealloc(s);
                    return proceed(e);
                }
                0xd6 => return fail(e),
                _ => next!(),
            }
        }
        0xdd | 0xde => {
            if s.env.is_null() || b != (*s.env).n {
                py!(e, cp, off)
            }
            let t = s.xd(a);
            let n = if is_bar(t) {
                bar_b(t)
            } else if ty(t) == g!(barrier_t) {
                int_of(*slot(t, g!(o_b))).unwrap_or(0) as usize
            } else {
                py!(e, cp, off)
            };
            s.cut(n);
            next!()
        }
        0x6e => {
            if s.env.is_null() {
                py!(e, cp, off)
            }
            dealloc(s);
            next!()
        }
        0xfe => return fail(e),
        0xd5 => {
            s.cut(bb(s.b0));
            return fail(e);
        }
        0xdb => {
            let n = int_of(s.xd(0)).unwrap_or(0);
            if a | b | c != 0 || n < 1 {
                py!(e, cp, off)
            }
            match above(s.b0, n) {
                Some(b) => s.cut(b),
                None => py!(e, cp, off),
            }
            return fail(e);
        }
        0xd8 | 0xd9 | 0xda => {
            // the level N up (d9), or the call of depth N (d8, da)
            let n = int_of(s.xd(a)).unwrap_or(0);
            let up = if n < 1 {
                None
            } else if op == 0xd9 {
                above(s.b0, n)
            } else {
                at_depth(s.b0, n)
            };
            match up {
                Some(b) => s.cut(b),
                None => py!(e, cp, off),
            }
            if op == 0xda {
                return fail(e);
            }
            next!()
        }
        0x60 => {
            set_ret(s, cp, off + 1);
            enter_pred(s, ins.w[0] as usize);
            go!(ins.q as i32)
        }
        0x61 => {
            enter_pred(s, ins.w[0] as usize);
            go!(ins.q as i32)
        }
        0x62 => {
            if s.env.is_null() {
                py!(e, cp, off)
            }
            dealloc(s);
            enter_pred(s, ins.w[0] as usize);
            go!(ins.q as i32)
        }
        0x73 | 0x74 | 0x75 => {
            if op == 0x75 && s.env.is_null() {
                py!(e, cp, off)
            }
            let recv = vinc(s.xd(a));
            if s.sender != (*cp).id {
                let n = inc((*cp).id);
                xdec(std::mem::replace(&mut s.sender, n));
            }
            if op == 0x75 {
                dealloc(s);
            } else if op == 0x73 {
                set_ret(s, cp, off + 2);
            }
            let ic = (&mut (*cp).ics).as_mut_ptr().add(ins.w[0] as usize);
            let r = dispatch(e, recv, ins.p, ins.q as usize, ic);
            vdec(recv);
            return r;
        }
        // choice points
        0xe4 | 0xc4 => {
            s.push_choice(cp, ins.q as i32);
            next!()
        }
        0xe2 | 0xc2 => match s.ch.last_mut() {
            Some(k) => {
                k.alt = cp;
                k.off = ins.q as i32;
                next!()
            }
            None => py!(e, cp, off),
        },
        0xe0 | 0xc0 => {
            if s.ch.is_empty() {
                py!(e, cp, off)
            }
            s.pop_choice();
            next!()
        }
        0xe5 | 0xc5 => {
            s.push_choice(cp, off + 1);
            go!(ins.q as i32)
        }
        0xe3 | 0xc3 => match s.ch.last_mut() {
            Some(k) => {
                k.alt = cp;
                k.off = off + 1;
                go!(ins.q as i32)
            }
            None => py!(e, cp, off),
        },
        0xe1 | 0xc1 => {
            if s.ch.is_empty() {
                py!(e, cp, off)
            }
            s.pop_choice();
            go!(ins.q as i32)
        }
        // indexing
        0x6c | 0x6d => {
            let t = s.xd(a);
            let w = &ins.w;
            // const, other, unbound, list
            let to = if is_bar(t) {
                py!(e, cp, off)
            } else if is_var(t) {
                w[2]
            } else if is_cons(t) && frozen(t) && matches!(ins.fl, 0xc9 | 0xc6) {
                py!(e, cp, off)
            } else if is_cons(t) {
                w[3]
            } else {
                match ins.fl {
                    0xc9 => w[(t != g!(nil)) as usize],
                    0xc8 => w[is_vec(t) as usize],
                    0xc7 => w[!(is_atom(t) || is_int(t)) as usize],
                    _ => {
                        if is_atom(t) || is_int(t) {
                            w[0]
                        } else if is_vec(t) {
                            w[1]
                        } else {
                            py!(e, cp, off)
                        }
                    }
                }
            };
            if op == 0x6d {
                if s.env.is_null() {
                    py!(e, cp, off)
                }
                dealloc(s);
            }
            // A0 is read after enter_pred in kl0: an arity-0 callee is
            // not reached by a switch
            enter_pred(s, (ins.q >> 32) as usize);
            go!(to)
        }
        0xc8 => {
            let t = s.xd(a);
            go!(if is_bar(t) {
                ins.w[2]
            } else if is_var(t) {
                ins.w[0]
            } else if is_vec(t) {
                ins.w[1]
            } else {
                ins.w[2]
            })
        }
        0xc9 => {
            let t = s.xd(a);
            go!(if is_bar(t) {
                ins.w[3]
            } else if is_var(t) {
                ins.w[0]
            } else if is_cons(t) {
                if frozen(t) {
                    py!(e, cp, off)
                }
                ins.w[1]
            } else if t == g!(nil) {
                ins.w[2]
            } else {
                ins.w[3]
            })
        }
        0xc7 => {
            let t = s.xd(a);
            go!(if is_bar(t) {
                ins.w[2]
            } else if is_var(t) {
                ins.w[0]
            } else if is_atom(t) || f::PyLong_Check(t) != 0 {
                ins.w[1]
            } else {
                ins.w[2]
            })
        }
        0xc6 => {
            let t = s.xd(a);
            if is_bar(t) {
                py!(e, cp, off)
            }
            go!(if is_var(t) {
                ins.w[0]
            } else if is_atom(t) || is_int(t) {
                ins.w[1]
            } else if is_cons(t) {
                if frozen(t) {
                    py!(e, cp, off)
                }
                ins.w[2]
            } else if is_vec(t) {
                ins.w[3]
            } else {
                py!(e, cp, off)
            })
        }
        0xce => {
            let t = s.xd(a);
            if !is_vec(t) || !plain(t) || llen(vargs(t)) == 0 {
                py!(e, cp, off)
            }
            let n = llen(vargs(t));
            let h = deref(lget(vargs(t), 0));
            if is_var(h) {
                go!(ins.w[0])
            }
            if is_atom(h) {
                let k = functor(h, n)?;
                s.xs(b, k);
                go!(ins.w[1])
            }
            if is_int(h) || is_vec(h) || is_cons(h) || is_str(h) || is_flt(h) {
                s.xs(b, mkint(n as i64));
                go!(ins.w[1])
            }
            py!(e, cp, off)
        }
        0xcc | 0xca => {
            let t = s.xd(a);
            let hit = if is_bar(t) {
                false
            } else if ins.fl == 1 {
                f::PyLong_Check(t) != 0 && int_of(t) == Some(ins.q)
            } else {
                t == ins.p
            };
            if op == 0xcc {
                go!(if hit { ins.w[0] } else { ins.w[1] })
            }
            go!(if hit || !is_bar(t) && is_var(t) { ins.w[1] } else { ins.w[0] })
        }
        TABLE => {
            let h = ins.q as usize;
            let (reg, miss) = {
                let t = &(&(*cp).hts)[h];
                (t.reg, t.miss)
            };
            let t = s.xd(reg);
            let to = table_find(&mut *e, cp, h, off, t)?;
            (*(*e).cur).off = match to {
                Some(t) => t + 1,
                None => off + 2 + miss,
            };
            return Ok(());
        }
        0xff => go!(ins.q as i32),
        // get
        0x20 | 0x24 => {
            let j = y!(b);
            let v = vinc(s.xg(a));
            yset(s.env, j, v);
            next!()
        }
        0x21 => {
            let v = vinc(s.xg(a));
            s.xs(b, v);
            next!()
        }
        0x22 => {
            let j = y!(b);
            let v = s.xg(a);
            let w = yget(s.env, j);
            test!(uni!(v, w))
        }
        0x23 => {
            let v = s.xg(a);
            let w = s.xg(b);
            test!(uni!(v, w))
        }
        0x25 => {
            if s.env.is_null() || b + c > (*s.env).n {
                py!(e, cp, off)
            }
            for i in 0..c {
                let v = vinc(s.xg(a + i));
                yset(s.env, b + i, v);
            }
            next!()
        }
        0x26 => {
            let t = s.xd(a);
            if t == g!(nil) {
                next!()
            }
            if !is_bar(t) && is_var(t) {
                bind(e, t, g!(nil))?;
                next!()
            }
            return fail(e);
        }
        0x27 | 0x28 => {
            let k = if op == 0x27 { 1 } else { 2 };
            if uni!(s.xg(a), ins.p) {
                next!(k)
            }
            return fail(e);
        }
        ATOM_GET => {
            let t = s.xd(a);
            if t == ins.p {
                next!()
            }
            if !is_bar(t) && is_var(t) {
                bind(e, t, ins.p)?;
                next!()
            }
            return fail(e);
        }
        0x29 => {
            let k = constant(cp, off)?;
            let r = unify(e, s.xg(a), k);
            dec(k);
            test!(r?)
        }
        0x2a => test!(get_struct(e, a, true, 2)?),
        0x2b => {
            let el = match get_list2(e, a)? {
                Some(x) => x,
                None => return fail(e),
            };
            let (h, t) = (inc(lget(el, 0)), inc(lget(el, 1)));
            s.xs(b, h);
            s.xs(c, t);
            next!()
        }
        0x3b => {
            let el = match get_list2(e, a)? {
                Some(x) => x,
                None => return fail(e),
            };
            if !car_value(e, el, s.xg(b))? {
                return fail(e);
            }
            s.xs(c, inc(lget(el, 1)));
            next!()
        }
        0x2c | 0x2e | 0x3c => {
            y!(c);
            if op == 0x2e {
                y!(b);
            }
            let el = match get_list2(e, a)? {
                Some(x) => x,
                None => return fail(e),
            };
            if op == 0x3c {
                if !car_value(e, el, s.xg(b))? {
                    return fail(e);
                }
                yset(s.env, c, inc(lget(el, 1)));
                next!()
            }
            let (h, t) = (inc(lget(el, 0)), inc(lget(el, 1)));
            if op == 0x2e {
                yset(s.env, b, h);
            } else {
                s.xs(b, h);
            }
            yset(s.env, c, t);
            next!()
        }
        0x30..=0x37 => {
            let t = s.xd(a);
            if is_vec(t) && !plain(t) {
                py!(e, cp, off)
            }
            test!(get_struct(e, a, false, if op == 0x37 { c } else { (op - 0x30) as usize })?)
        }
        // unify
        0x40 | 0x46 => {
            let j = y!(a);
            if !s_ready(s) {
                py!(e, cp, off)
            }
            let v = inc(s_cell(s));
            yset(s.env, j, v);
            next!()
        }
        0x41 => {
            if !s_ready(s) {
                py!(e, cp, off)
            }
            let v = inc(s_cell(s));
            s.xs(a, v);
            next!()
        }
        0x42 | 0x44 => {
            let j = y!(a);
            if !s_ready(s) {
                py!(e, cp, off)
            }
            test!(uval(e, yget(s.env, j))?)
        }
        0x43 | 0x45 => {
            if !s_ready(s) {
                py!(e, cp, off)
            }
            test!(uval(e, s.xg(a))?)
        }
        0x47 | ATOM_UNIFY => {
            if !s_ready(s) {
                py!(e, cp, off)
            }
            test!(uval(e, ins.p)?)
        }
        0x48 => {
            if !s_ready(s) {
                py!(e, cp, off)
            }
            if uval(e, ins.p)? {
                next!(2)
            }
            return fail(e);
        }
        0x49 => {
            if !s_ready(s) {
                py!(e, cp, off)
            }
            let k = constant(cp, off)?;
            let r = uval(e, k);
            dec(k);
            test!(r?)
        }
        0x4b => {
            for _ in 0..ins.q {
                if !s_ready(s) {
                    // kl0's next_elem refuses here, the earlier ones taken
                    s.flush();
                    dec(helper(c"_no_elem", &[(*e).m])?);
                    return Ok(());
                }
                s_cell(s);
            }
            next!()
        }
        0x4a => {
            if !s_ready(s) {
                py!(e, cp, off)
            }
            let k = s.s_i;
            let cell = lget(s.s_args, k);
            if s.s_write && (cell.is_null() || unbound(cell)) {
                s_step(s);
                let args = inc(s.s_args);
                // the new cell in place before the parent's rest is filled
                // and S moves to it (kl0 makes its two variables now)
                let base = reserve(2);
                let l = list_new(2);
                let t = cons_of(l);
                lset(args, k, t);
                s.set_s(inc(l), true, true, base);
                dec(args);
                next!()
            }
            let cell = inc(cell);
            s_step(s);
            let t = deref(cell);
            let r = if is_var(t) {
                let new = new_struct(s, true, 2);
                let r = bind(e, t, new);
                dec(new);
                r.map(|_| true)
            } else if is_cons(t) {
                match frozen_list(t, c"a list pattern") {
                    Ok(()) => {
                        s.set_s(inc(cargs(t)), false, false, 0);
                        Ok(true)
                    }
                    Err(x) => Err(x),
                }
            } else {
                Ok(false)
            };
            dec(cell);
            test!(r?)
        }
        // put
        0xa0 => {
            let j = y!(b);
            let v = new_var();
            yset(s.env, j, inc(v));
            s.xs(a, v);
            next!()
        }
        0xa1 => {
            let v = new_var();
            s.xs(b, inc(v));
            s.xs(a, v);
            next!()
        }
        0xa2 | 0xa4 | 0xa5 => {
            let j = y!(b);
            let v = vinc(yget(s.env, j));
            s.xs(a, v);
            next!()
        }
        0xa3 => {
            let v = vinc(s.xg(b));
            s.xs(a, v);
            next!()
        }
        0xa6 => {
            if s.env.is_null() || b + c > (*s.env).n {
                py!(e, cp, off)
            }
            for i in 0..c {
                let v = vinc(yget(s.env, b + i));
                s.xs(a + i, v);
            }
            next!()
        }
        0xa7 | ATOM_PUT => {
            s.xs(a, inc(ins.p));
            next!()
        }
        0xa8 => {
            s.xs(a, inc(ins.p));
            next!(2)
        }
        0xa9 => {
            let k = constant(cp, off)?;
            s.xs(a, k);
            next!()
        }
        0xaa => {
            put_struct(s, a, true, 2);
            next!()
        }
        0xb0 => {
            s.xs(a, vec_of(list_new(0), false));
            next!()
        }
        0xb1..=0xb6 => {
            put_struct(s, a, false, (op - 0xb0) as usize);
            next!()
        }
        0xb7 => {
            put_struct(s, a, false, c);
            next!()
        }
        0x100..=0x1ff => return crate::builtins::exec(e, cp, off),
        // a combined method's steps (kl0 Machine.syn)
        S_SAVE => {
            let n = ins.q as usize;
            let h = s.ch.len();
            let fr = frame_new(n, s.env, s.cont.dup(), lvl_new(h, 0, null_mut()));
            s.env = fr;
            for i in 0..n {
                let v = vinc(s.xg(i));
                yset(fr, i, v);
            }
            next!()
        }
        S_RESTORE => {
            if s.env.is_null() || (*s.env).n < ins.q as usize {
                py!(e, cp, off)
            }
            for i in 0..ins.q as usize {
                let v = vinc(yget(s.env, i));
                s.xs(i, v);
            }
            next!()
        }
        S_CALL => {
            // p: (class id, offset)
            let ic = (&mut (*cp).ics).as_mut_ptr().add(ins.w[0] as usize);
            let fm = fam(&mut *e);
            if (*ic).epoch != EPOCH || (*ic).fam != fm {
                let r = helper(c"_target", &[(*e).m, ins.p])?;
                let code = code_of(f::PyTuple_GET_ITEM(r, 0));
                let ar = int_of(f::PyTuple_GET_ITEM(r, 1)).unwrap_or(0) as usize;
                dec(r);
                *ic = Ic { epoch: EPOCH, fam: fm, cid: code? as O, name: null_mut(), k: ar, ent: null_mut() };
            }
            let code = (*ic).cid as *mut CodeN;
            adopt(&mut *e, code);
            // the cut of a part kl0.METHOD_CUT names goes back to the send
            let to_send = ins.fl & S_TO_SEND != 0;
            if to_send && (s.env.is_null() || (*s.env).b0.is_null()) {
                py!(e, cp, off)
            }
            set_ret(s, cp, off + 1);
            enter_pred(s, (*ic).k);
            if to_send {
                let b = (*(*s.env).b0).b as usize;
                let l = lvl_new(b, (*s.b0).depth, lvl_inc((*s.b0).up));
                s.set_b0(l);
                s.xs((*ic).k, bar(b));
            }
            s.jump(code, ins.q as i32);
            return Ok(());
        }
        S_TRY => {
            s.push_choice(cp, ins.q as i32);
            next!()
        }
        S_RETRY => match s.ch.last_mut() {
            Some(k) => {
                k.alt = cp;
                k.off = ins.q as i32;
                next!()
            }
            None => py!(e, cp, off),
        },
        S_TRUST => {
            s.pop_choice();
            next!()
        }
        S_JUMP => go!(ins.q as i32),
        S_FAIL => return fail(e),
        S_HALT => {
            s.jump(HALT, 0);
            return Ok(());
        }
        S_RETURN => {
            if s.env.is_null() {
                py!(e, cp, off)
            }
            dealloc(s);
            return proceed(e);
        }
        S_NEW => return class_new(e, cp, off),
        _ => return py_step(e, cp, off),
    }
}
#[inline(never)]
unsafe fn step_again(e: *mut Eng, cp: *mut CodeN, off: i32) -> R<()> {
    step_out(e, cp, off)
}
#[inline(never)]
pub unsafe fn step_out(e: *mut Eng, cp: *mut CodeN, off: i32) -> R<()> {
    step(e, cp, off)
}
#[inline(always)]
unsafe fn bb(l: *mut Lvl) -> usize {
    if l.is_null() {
        0
    } else {
        (*l).b as usize
    }
}

/// class `class`'s new/2 (kl0 class_new) for a class whose slots all start
/// from constants; any other in kl0.py
unsafe fn class_new(e: *mut Eng, cp: *mut CodeN, off: i32) -> R<()> {
    if !(*e).new_hook.is_null() {
        py!(e, cp, off)
    }
    let ins = &*(*cp).ins.as_ptr().add(off as usize);
    let ic = (&mut (*cp).ics).as_mut_ptr().add(ins.w[0] as usize);
    let cid = ins.p;
    let fm = fam(&mut *e);
    if (*ic).epoch != EPOCH || (*ic).fam != fm {
        let r = helper(c"_new_values", &[(*e).m, cid])?;
        (*cp).refs.push(r);
        *ic = Ic { epoch: EPOCH, fam: fm, cid: r, name: null_mut(), k: 0, ent: null_mut() };
    }
    let vals = (*ic).cid;
    if vals == f::Py_None() {
        py!(e, cp, off)
    }
    let s = &mut *(*e).cur;
    set_ret(s, cp, off + 1);
    let n = llen(vals);
    let l = list_new(n);
    for i in 0..n {
        lset(l, i, clone_const(lget(vals, i)));
    }
    let o = new_instance(cid, l);
    let r = unify(e, s.xg(0), o);
    dec(o);
    if r? {
        proceed(e)
    } else {
        fail(e)
    }
}
/// kl0.Instance(cid, slots): SLOTS owned
pub unsafe fn new_instance(cid: O, slots: O) -> O {
    let o = alloc(g!(instance_t));
    *slot(o, g!(o_cid_inst)) = inc(cid);
    *slot(o, g!(o_slots)) = slots;
    let nx = attr(g!(instance_t) as O, c"_next").unwrap_or(null_mut());
    let k = lget(nx, 0);
    *slot(o, g!(o_serial)) = inc(k);
    let n = int_of(k).unwrap_or(0);
    lset(nx, 0, mkint(n + 1));
    dec(nx);
    o
}

// ---------------------------------------------------------------- the loop
/// one pass of kl0's solve loop: 0 no pc left, 1 at ('halt',), 2 one
/// instruction (or a hook) run
#[inline(always)]
unsafe fn turn(e: *mut Eng) -> R<i32> {
    let s = &mut *(*e).cur;
    let cp = s.pc;
    if (cp as usize) <= 2 {
        if cp == NONE {
            return Ok(0);
        }
        if cp == OTHER {
            return Err(type_err(c"psinative: the pc is not code"));
        }
    }
    if !s.wake.is_null() {
        s.flush();
        let r = helper(c"_wake_hooks", &[(*e).m])?;
        let ran = f::PyObject_IsTrue(r) == 1;
        dec(r);
        if ran {
            return Ok(2);
        }
    }
    let s = &mut *(*e).cur;
    if s.pc == HALT {
        s.flush();
        return Ok(1);
    }
    (*e).steps += 1;
    if (*e).steps > (*e).max_steps {
        let n = mkint((*e).steps);
        f::PyErr_SetObject(g!(steplimit_t), n);
        dec(n);
        return Err(Exc);
    }
    let off = s.off;
    if off < 0 || off as usize >= (*cp).ins.len() {
        return py_step(e, cp, off).map(|_| 2);
    }
    if !(*e).trace.is_null() && !(*cp).syn {
        if !(*e).raw_trace {
            s.flush();
        }
        let n = mkint(off as i64);
        let r = helper(c"_trace", &[(*e).m, (*cp).py, n]);
        dec(n);
        dec(r?);
    }
    (*e).n_native += 1;
    step(e, cp, off)?;
    Ok(2)
}
pub unsafe fn run(e: *mut Eng) -> R<i32> {
    let mut n: u32 = 0;
    loop {
        let r = match turn(e) {
            Ok(r) => r,
            Err(x) => {
                (*(*e).cur).flush();
                return Err(x);
            }
        };
        if r != 2 {
            return Ok(r);
        }
        n = n.wrapping_add(1);
        if n & 0x3fff == 0 && f::PyErr_CheckSignals() < 0 {
            (*(*e).cur).flush();
            return Err(Exc);
        }
    }
}
/// kl0 exec1: one instruction, uncounted
pub unsafe fn exec1(e: *mut Eng) -> R<()> {
    let s = &mut *(*e).cur;
    let (cp, off) = (s.pc, s.off);
    if cp as usize <= 2 {
        return Err(type_err(c"psinative: exec1 with no code"));
    }
    if off < 0 || off as usize >= (*cp).ins.len() {
        return py_step(e, cp, off);
    }
    if !(*e).trace.is_null() && !(*cp).syn {
        if !(*e).raw_trace {
            s.flush();
        }
        let n = mkint(off as i64);
        let r = helper(c"_trace", &[(*e).m, (*cp).py, n]);
        dec(n);
        dec(r?);
    }
    let r = step_out(e, cp, off);
    (*(*e).cur).flush();
    r
}
