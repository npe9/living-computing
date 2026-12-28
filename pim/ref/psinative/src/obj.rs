//! The objects: kl0.py's own term classes, read and written in place
//! through their slots, and three this engine supplies in their stead: Var
//! (kl0.Var: a reference and a number, its name made when asked for),
//! Frame (kl0.Frame) and the entry-barrier chain (kl0.Level).
use pyo3_ffi as f;
use std::os::raw::{c_char, c_int, c_void};
use std::ptr::null_mut;

pub type O = *mut f::PyObject;
pub type T = *mut f::PyTypeObject;

/// What a step gives: Ok, or a Python exception set
pub struct Exc;
pub type R<X> = Result<X, Exc>;

// ------------------------------------------------------------------ globals
pub struct Globals {
    pub kl0: O,
    pub var_t: T,
    pub frame_t: T,
    pub atom_t: T,
    pub functor_t: T,
    pub cons_t: T,
    pub vec_t: T,
    pub flt_t: T,
    pub str_t: T,
    pub substr_t: T,
    pub classref_t: T,
    pub instance_t: T,
    pub barrier_t: T,
    pub level_t: T,
    pub nil: O,
    pub refusal_t: O,
    pub steplimit_t: O,
    pub o_args_cons: usize,
    pub o_frozen_cons: usize,
    pub o_resolved: usize,
    pub o_args_vec: usize,
    pub o_heap: usize,
    pub o_frozen_vec: usize,
    pub o_bits: usize,
    pub o_text: usize,
    pub o_codes: usize,
    pub o_type: usize,
    pub o_root: usize,
    pub o_pos: usize,
    pub o_n: usize,
    pub o_cid_ref: usize,
    pub o_cid_inst: usize,
    pub o_slots: usize,
    pub o_serial: usize,
    pub o_b: usize,
    pub o_name_atom: usize,
    /// Python helpers of psinative.py
    pub py: O,
    pub zero: O,
}
pub static mut G: Globals = unsafe { std::mem::zeroed() };

/// kl0.Var.n: the number of the last variable made
pub static mut VAR_N: u64 = 0;
/// moved whenever a cached method, class or code may have changed
pub static mut EPOCH: u64 = 1;

#[macro_export]
macro_rules! g {
    ($f:ident) => {
        (*std::ptr::addr_of!($crate::obj::G)).$f
    };
}

// ------------------------------------------------------------ small helpers
#[inline(always)]
pub unsafe fn inc(o: O) -> O {
    f::Py_INCREF(o);
    o
}
#[inline(always)]
pub unsafe fn dec(o: O) {
    f::Py_DECREF(o)
}
#[inline(always)]
pub unsafe fn xdec(o: O) {
    if !o.is_null() {
        f::Py_DECREF(o)
    }
}
#[inline(always)]
pub unsafe fn ty(o: O) -> T {
    (*o).ob_type
}
#[inline(always)]
pub unsafe fn slot(o: O, off: usize) -> *mut O {
    (o as *mut u8).add(off) as *mut O
}
/// a slot set to NEW (owned)
#[inline(always)]
pub unsafe fn set_slot(o: O, off: usize, new: O) {
    let p = slot(o, off);
    let old = *p;
    *p = new;
    xdec(old);
}
#[inline(always)]
pub unsafe fn llen(l: O) -> usize {
    (*(l as *mut f::PyVarObject)).ob_size as usize
}
#[inline(always)]
pub unsafe fn lget(l: O, i: usize) -> O {
    *(*(l as *mut f::PyListObject)).ob_item.add(i)
}
/// list item I := NEW (owned)
#[inline(always)]
pub unsafe fn lset(l: O, i: usize, new: O) {
    let p = (*(l as *mut f::PyListObject)).ob_item.add(i);
    let old = *p;
    *p = new;
    xdec(old);
}
pub unsafe fn ck(o: O) -> R<O> {
    if o.is_null() {
        Err(Exc)
    } else {
        Ok(o)
    }
}
pub unsafe fn cks(r: c_int) -> R<c_int> {
    if r < 0 {
        Err(Exc)
    } else {
        Ok(r)
    }
}
pub unsafe fn mkint(v: i64) -> O {
    f::PyLong_FromLongLong(v)
}
pub unsafe fn pystr(s: &str) -> O {
    f::PyUnicode_FromStringAndSize(s.as_ptr() as *const c_char, s.len() as isize)
}
/// a C-string attribute name
pub unsafe fn attr(o: O, name: &std::ffi::CStr) -> R<O> {
    ck(f::PyObject_GetAttrString(o, name.as_ptr()))
}
pub unsafe fn type_err(msg: &std::ffi::CStr) -> Exc {
    f::PyErr_SetString(f::PyExc_TypeError, msg.as_ptr());
    Exc
}
/// FN(args...) of the Python helper module
pub unsafe fn helper(name: &std::ffi::CStr, args: &[O]) -> R<O> {
    let fun = attr(g!(py), name)?;
    let r = f::PyObject_Vectorcall(fun, args.as_ptr(), args.len(), null_mut());
    dec(fun);
    ck(r)
}
pub unsafe fn call_method(o: O, name: &std::ffi::CStr, args: &[O]) -> R<O> {
    let fun = attr(o, name)?;
    let r = f::PyObject_Vectorcall(fun, args.as_ptr(), args.len(), null_mut());
    dec(fun);
    ck(r)
}

// ------------------------------------------------------------------- values
/// A register or a permanent variable may hold a cut barrier (kl0.Barrier)
/// as a tagged word, (b << 1) | 1; everything else is an object.
#[inline(always)]
pub fn is_bar(v: O) -> bool {
    v as usize & 1 == 1
}
#[inline(always)]
pub fn bar(b: usize) -> O {
    (b << 1 | 1) as O
}
#[inline(always)]
pub fn bar_b(v: O) -> usize {
    v as usize >> 1
}
#[inline(always)]
pub unsafe fn vinc(v: O) -> O {
    if !is_bar(v) {
        f::Py_INCREF(v)
    }
    v
}
#[inline(always)]
pub unsafe fn vdec(v: O) {
    if !v.is_null() && !is_bar(v) {
        f::Py_DECREF(v)
    }
}
/// V as a Python object (a new reference)
pub unsafe fn obj(v: O) -> O {
    if is_bar(v) {
        let o = alloc(g!(barrier_t));
        *slot(o, g!(o_b)) = mkint(bar_b(v) as i64);
        o
    } else {
        inc(v)
    }
}

#[inline(always)]
pub unsafe fn alloc(t: T) -> O {
    ((*t).tp_alloc.unwrap_unchecked())(t, 0)
}

// ---------------------------------------------------------------------- Var
#[repr(C)]
pub struct VarObj {
    pub head: f::PyObject,
    /// what it is bound to, or null (Python's `ref` is None)
    pub refp: O,
    pub num: u64,
}
#[inline(always)]
pub unsafe fn new_var_num(num: u64) -> O {
    let v = alloc(g!(var_t)) as *mut VarObj;
    (*v).num = num;
    v as O
}
#[inline(always)]
pub unsafe fn new_var() -> O {
    VAR_N += 1;
    new_var_num(VAR_N)
}
/// numbers for N variables, not made yet: the first one's number
#[inline(always)]
pub unsafe fn reserve(n: usize) -> u64 {
    let b = VAR_N + 1;
    VAR_N += n as u64;
    b
}
#[inline(always)]
pub unsafe fn is_var(o: O) -> bool {
    ty(o) == g!(var_t)
}
#[inline(always)]
pub unsafe fn deref(mut v: O) -> O {
    while !is_bar(v) && is_var(v) {
        let r = (*(v as *mut VarObj)).refp;
        if r.is_null() {
            break;
        }
        v = r;
    }
    v
}

unsafe extern "C" fn var_new(t: T, _a: O, _k: O) -> O {
    let v = alloc(t);
    if !v.is_null() {
        VAR_N += 1;
        (*(v as *mut VarObj)).num = VAR_N;
    }
    v
}
unsafe extern "C" fn var_dealloc(o: O) {
    // a chain of variables is freed in a loop, not by recursion
    let mut o = o;
    loop {
        f::PyObject_GC_UnTrack(o as *mut c_void);
        let r = (*(o as *mut VarObj)).refp;
        (*(o as *mut VarObj)).refp = null_mut();
        let t = ty(o);
        f::PyObject_GC_Del(o as *mut c_void);
        f::Py_DECREF(t as O);
        if r.is_null() {
            return;
        }
        if is_var(r) && f::Py_REFCNT(r) == 1 {
            o = r;
            continue;
        }
        dec(r);
        return;
    }
}
unsafe extern "C" fn var_traverse(o: O, visit: f::visitproc, arg: *mut c_void) -> c_int {
    let r = (*(o as *mut VarObj)).refp;
    if !r.is_null() {
        let x = visit(r, arg);
        if x != 0 {
            return x;
        }
    }
    visit(ty(o) as O, arg)
}
unsafe extern "C" fn var_clear(o: O) -> c_int {
    let r = (*(o as *mut VarObj)).refp;
    (*(o as *mut VarObj)).refp = null_mut();
    xdec(r);
    0
}
unsafe extern "C" fn var_repr(o: O) -> O {
    let d = deref(o);
    if d != o && !is_var(d) {
        return f::PyObject_Repr(d);
    }
    // kl0: an unbound variable's name; a bound one shows what it is bound to
    var_name(d, null_mut())
}
unsafe extern "C" fn var_name(o: O, _c: *mut c_void) -> O {
    pystr(&format!("_G{}", (*(o as *mut VarObj)).num))
}
unsafe extern "C" fn var_getref(o: O, _c: *mut c_void) -> O {
    let r = (*(o as *mut VarObj)).refp;
    inc(if r.is_null() { f::Py_None() } else { r })
}
unsafe extern "C" fn var_setref(o: O, v: O, _c: *mut c_void) -> c_int {
    let old = (*(o as *mut VarObj)).refp;
    (*(o as *mut VarObj)).refp = if v.is_null() || v == f::Py_None() { null_mut() } else { inc(v) };
    xdec(old);
    0
}

// ------------------------------------------------------------------- Levels
/// kl0.Level: a predicate's entry barrier (B, the choice-point stack's
/// height), its depth and its caller's.  depth 0: a plain integer.
pub struct Lvl {
    pub rc: usize,
    pub b: u32,
    pub depth: u32,
    pub up: *mut Lvl,
}
static mut LVL_FREE: *mut Lvl = null_mut();
#[inline(always)]
pub unsafe fn lvl_new(b: usize, depth: u32, up: *mut Lvl) -> *mut Lvl {
    let p = if LVL_FREE.is_null() {
        let v = std::alloc::alloc(std::alloc::Layout::array::<Lvl>(1024).unwrap()) as *mut Lvl;
        for i in 1..1024 {
            (*v.add(i)).up = LVL_FREE;
            LVL_FREE = v.add(i);
        }
        v
    } else {
        let p = LVL_FREE;
        LVL_FREE = (*p).up;
        p
    };
    *p = Lvl { rc: 1, b: b as u32, depth, up };
    p
}
#[inline(always)]
pub unsafe fn lvl_inc(p: *mut Lvl) -> *mut Lvl {
    if !p.is_null() {
        (*p).rc += 1;
    }
    p
}
#[inline(always)]
pub unsafe fn lvl_dec(mut p: *mut Lvl) {
    while !p.is_null() {
        (*p).rc -= 1;
        if (*p).rc != 0 {
            return;
        }
        let up = (*p).up;
        (*p).up = LVL_FREE;
        LVL_FREE = p;
        p = up;
    }
}

// ------------------------------------------------------------ continuations
use crate::code::CodeN;
/// kl0's continuation: None, ('halt',) or (code, offset, env, b0)
pub const NONE: *mut CodeN = 0 as *mut CodeN;
pub const HALT: *mut CodeN = 1 as *mut CodeN;
/// a pc Python set to something that is not code (tests do)
pub const OTHER: *mut CodeN = 2 as *mut CodeN;

pub struct Cont {
    pub code: *mut CodeN,
    pub off: i32,
    pub env: *mut Frame,
    pub b0: *mut Lvl,
}
impl Cont {
    pub const fn none() -> Cont {
        Cont { code: NONE, off: 0, env: null_mut(), b0: null_mut() }
    }
    pub const fn halt() -> Cont {
        Cont { code: HALT, off: 0, env: null_mut(), b0: null_mut() }
    }
    #[inline(always)]
    pub unsafe fn dup(&self) -> Cont {
        Cont { code: self.code, off: self.off, env: frame_inc(self.env), b0: lvl_inc(self.b0) }
    }
    #[inline(always)]
    pub unsafe fn drop(self) {
        lvl_dec(self.b0);
        frame_dec(self.env);
    }
}

// ------------------------------------------------------------------- Frames
/// kl0.Frame: a permanent variable not used yet is null, its number kept
#[repr(C)]
pub struct Frame {
    pub head: f::PyObject,
    pub n: usize,
    pub base: u64,
    pub prev: *mut Frame,
    pub cont: Cont,
    pub b0: *mut Lvl,
    pub y: [O; 0],
}
#[inline(always)]
pub unsafe fn frame_new(n: usize, prev: *mut Frame, cont: Cont, b0: *mut Lvl) -> *mut Frame {
    let size = std::mem::size_of::<Frame>() + n * 8;
    let p = f::PyObject_Malloc(size) as *mut Frame;
    f::PyObject_Init(p as O, g!(frame_t));
    (*p).n = n;
    (*p).base = reserve(n);
    (*p).prev = prev;
    std::ptr::write(&mut (*p).cont, cont);
    (*p).b0 = b0;
    std::ptr::write_bytes((*p).y.as_mut_ptr(), 0, n);
    p
}
#[inline(always)]
pub unsafe fn frame_inc(p: *mut Frame) -> *mut Frame {
    if !p.is_null() {
        f::Py_INCREF(p as O);
    }
    p
}
#[inline(always)]
pub unsafe fn frame_dec(p: *mut Frame) {
    if !p.is_null() {
        f::Py_DECREF(p as O);
    }
}
#[inline(always)]
pub unsafe fn yget(p: *mut Frame, i: usize) -> O {
    let q = (*p).y.as_mut_ptr().add(i);
    if (*q).is_null() {
        *q = new_var_num((*p).base + i as u64);
    }
    *q
}
/// Y_I := V (owned)
#[inline(always)]
pub unsafe fn yset(p: *mut Frame, i: usize, v: O) {
    let q = (*p).y.as_mut_ptr().add(i);
    let old = *q;
    *q = v;
    vdec(old);
}
static mut FRAME_BUSY: bool = false;
static mut FRAME_TODO: Vec<*mut Frame> = Vec::new();
unsafe extern "C" fn frame_dealloc(o: O) {
    // environments chain through prev and cont: freed from a list, not by
    // recursion
    let todo = &mut *std::ptr::addr_of_mut!(FRAME_TODO);
    if FRAME_BUSY {
        todo.push(o as *mut Frame);
        return;
    }
    FRAME_BUSY = true;
    let mut p = o as *mut Frame;
    loop {
        for i in 0..(*p).n {
            vdec(*(*p).y.as_mut_ptr().add(i));
        }
        let c = std::ptr::replace(&mut (*p).cont, Cont::none());
        c.drop();
        lvl_dec((*p).b0);
        frame_dec((*p).prev);
        let t = ty(p as O);
        f::PyObject_Free(p as *mut c_void);
        f::Py_DECREF(t as O);
        match todo.pop() {
            Some(q) => p = q,
            None => break,
        }
    }
    FRAME_BUSY = false;
}

// -------------------------------------------------------------- terms made
pub unsafe fn list_new(n: usize) -> O {
    f::PyList_New(n as isize)
}
/// a cell whose args list is L (owned)
#[inline(always)]
pub unsafe fn cons_of(l: O) -> O {
    let c = alloc(g!(cons_t));
    *slot(c, g!(o_args_cons)) = l;
    c
}
/// CAR and CDR owned
#[inline(always)]
pub unsafe fn cons(car: O, cdr: O) -> O {
    let l = list_new(2);
    lset(l, 0, car);
    lset(l, 1, cdr);
    cons_of(l)
}
#[inline(always)]
pub unsafe fn vec_of(l: O, heap: bool) -> O {
    let c = alloc(g!(vec_t));
    *slot(c, g!(o_args_vec)) = l;
    *slot(c, g!(o_heap)) = inc(if heap { f::Py_True() } else { f::Py_False() });
    c
}
#[inline(always)]
pub unsafe fn cargs(c: O) -> O {
    *slot(c, g!(o_args_cons))
}
#[inline(always)]
pub unsafe fn vargs(c: O) -> O {
    *slot(c, g!(o_args_vec))
}
/// V's elements are a list of its own (else a kl0.HeapPart: part of another
/// heap vector's, Kappa-II): an arm that reads or sets them leaves any
/// other to kl0.py
#[inline(always)]
pub unsafe fn plain(v: O) -> bool {
    ty(vargs(v)) == std::ptr::addr_of_mut!(f::PyList_Type)
}
#[inline(always)]
pub unsafe fn is_cons(o: O) -> bool {
    !is_bar(o) && ty(o) == g!(cons_t)
}
#[inline(always)]
pub unsafe fn is_vec(o: O) -> bool {
    !is_bar(o) && ty(o) == g!(vec_t)
}
#[inline(always)]
pub unsafe fn is_atom(o: O) -> bool {
    !is_bar(o) && ty(o) == g!(atom_t)
}
#[inline(always)]
pub unsafe fn is_flt(o: O) -> bool {
    !is_bar(o) && ty(o) == g!(flt_t)
}
#[inline(always)]
pub unsafe fn is_heap(v: O) -> bool {
    *slot(v, g!(o_heap)) == f::Py_True()
}
#[inline(always)]
pub unsafe fn truth_slot(o: O, off: usize) -> bool {
    let p = *slot(o, off);
    !p.is_null() && p == f::Py_True()
}
pub unsafe fn frozen(o: O) -> bool {
    if is_cons(o) {
        truth_slot(o, g!(o_frozen_cons))
    } else if is_vec(o) {
        truth_slot(o, g!(o_frozen_vec))
    } else {
        false
    }
}
/// kl0 is_list: a list cell that is not frozen (F6-46)
#[inline(always)]
pub unsafe fn is_list(o: O) -> bool {
    is_cons(o) && !truth_slot(o, g!(o_frozen_cons))
}
/// an integer (kl0's `isinstance(t, int)`, bool apart)
#[inline(always)]
pub unsafe fn is_int(o: O) -> bool {
    !is_bar(o)
        && (ty(o) == std::ptr::addr_of_mut!(f::PyLong_Type)
            || f::PyLong_Check(o) != 0 && ty(o) != std::ptr::addr_of_mut!(f::PyBool_Type))
}
/// T's value if it is an integer of 64 bits
#[inline(always)]
pub unsafe fn int_of(o: O) -> Option<i64> {
    if !is_int(o) {
        return None;
    }
    let mut ov: c_int = 0;
    let v = f::PyLong_AsLongLongAndOverflow(o, &mut ov);
    if ov != 0 {
        None
    } else {
        Some(v)
    }
}
pub unsafe fn flt_bits(o: O) -> u32 {
    f::PyLong_AsUnsignedLongLongMask(*slot(o, g!(o_bits))) as u32
}
pub unsafe fn flt_new(bits: u32) -> O {
    let c = alloc(g!(flt_t));
    *slot(c, g!(o_bits)) = mkint(bits as i64);
    c
}
#[inline(always)]
pub unsafe fn is_classref(o: O) -> bool {
    !is_bar(o) && ty(o) == g!(classref_t)
}
#[inline(always)]
pub unsafe fn is_instance(o: O) -> bool {
    !is_bar(o) && ty(o) == g!(instance_t)
}
pub unsafe fn is_str(o: O) -> bool {
    !is_bar(o)
        && (ty(o) == g!(str_t) || ty(o) == g!(substr_t) || f::PyType_IsSubtype(ty(o), g!(str_t)) != 0)
}
/// a new string of the codes L (owned), of element type TY (borrowed)
pub unsafe fn str_of(l: O, typ: O) -> O {
    let s = alloc(g!(str_t));
    *slot(s, g!(o_codes)) = l;
    *slot(s, g!(o_text)) = inc(f::Py_None());
    *slot(s, g!(o_type)) = inc(typ);
    s
}

// ------------------------------------------------------------ type objects
macro_rules! gs {
    ($n:expr, $g:expr, $s:expr) => {
        f::PyGetSetDef { name: $n.as_ptr(), get: $g, set: $s, doc: null_mut(), closure: null_mut() }
    };
}
pub(crate) use gs;

unsafe extern "C" fn frame_y(o: O, _c: *mut c_void) -> O {
    // a Frame is its own sequence of permanent variables
    inc(o)
}
unsafe extern "C" fn frame_prev(o: O, _c: *mut c_void) -> O {
    let p = (*(o as *mut Frame)).prev;
    inc(if p.is_null() { f::Py_None() } else { p as O })
}
unsafe extern "C" fn frame_cont(o: O, _c: *mut c_void) -> O {
    crate::state::cont_obj(&(*(o as *mut Frame)).cont)
}
unsafe extern "C" fn frame_b0(o: O, _c: *mut c_void) -> O {
    crate::state::lvl_obj((*(o as *mut Frame)).b0)
}
unsafe extern "C" fn frame_len(o: O) -> isize {
    (*(o as *mut Frame)).n as isize
}
unsafe extern "C" fn frame_item(o: O, i: isize) -> O {
    if i < 0 || i as usize >= (*(o as *mut Frame)).n {
        f::PyErr_SetString(f::PyExc_IndexError, c"permanent variable".as_ptr());
        return null_mut();
    }
    obj(yget(o as *mut Frame, i as usize))
}
unsafe extern "C" fn frame_set(o: O, i: isize, v: O) -> c_int {
    if i < 0 || i as usize >= (*(o as *mut Frame)).n || v.is_null() {
        f::PyErr_SetString(f::PyExc_IndexError, c"permanent variable".as_ptr());
        return -1;
    }
    yset(o as *mut Frame, i as usize, inc(v));
    0
}
/// kl0.Frame(n, prev, cont, b0)
unsafe extern "C" fn frame_pynew(_t: T, a: O, _k: O) -> O {
    let (mut n, mut prev, mut cont, mut b0) = (0 as f::Py_ssize_t, null_mut(), null_mut(), null_mut());
    if f::PyArg_ParseTuple(a, c"nOOO".as_ptr(), &mut n, &mut prev, &mut cont, &mut b0) == 0 {
        return null_mut();
    }
    let prev: O = prev;
    let c = match crate::state::cont_from(cont) {
        Ok(c) => c,
        Err(_) => return null_mut(),
    };
    let l = match crate::state::lvl_from(b0) {
        Ok(l) => l,
        Err(_) => return null_mut(),
    };
    let p = if prev == f::Py_None() { null_mut() } else { frame_inc(prev as *mut Frame) };
    frame_new(n as usize, p, c, l) as O
}

pub unsafe fn make_types() -> R<(T, T)> {
    let get = Box::leak(Box::new([
        gs!(c"ref", Some(var_getref), Some(var_setref)),
        gs!(c"name", Some(var_name), None),
        std::mem::zeroed(),
    ]));
    let slots = Box::leak(Box::new([
        f::PyType_Slot { slot: f::Py_tp_new, pfunc: var_new as *mut c_void },
        f::PyType_Slot { slot: f::Py_tp_dealloc, pfunc: var_dealloc as *mut c_void },
        f::PyType_Slot { slot: f::Py_tp_traverse, pfunc: var_traverse as *mut c_void },
        f::PyType_Slot { slot: f::Py_tp_clear, pfunc: var_clear as *mut c_void },
        f::PyType_Slot { slot: f::Py_tp_repr, pfunc: var_repr as *mut c_void },
        f::PyType_Slot { slot: f::Py_tp_getset, pfunc: get.as_mut_ptr() as *mut c_void },
        f::PyType_Slot { slot: 0, pfunc: null_mut() },
    ]));
    let mut spec = f::PyType_Spec {
        name: c"kl0.Var".as_ptr(),
        basicsize: std::mem::size_of::<VarObj>() as c_int,
        itemsize: 0,
        flags: (f::Py_TPFLAGS_DEFAULT | f::Py_TPFLAGS_HAVE_GC) as _,
        slots: slots.as_mut_ptr(),
    };
    let v = ck(f::PyType_FromSpec(&mut spec))? as T;
    let get = Box::leak(Box::new([
        gs!(c"y", Some(frame_y), None),
        gs!(c"prev", Some(frame_prev), None),
        gs!(c"cont", Some(frame_cont), None),
        gs!(c"b0", Some(frame_b0), None),
        std::mem::zeroed(),
    ]));
    let slots = Box::leak(Box::new([
        f::PyType_Slot { slot: f::Py_tp_new, pfunc: frame_pynew as *mut c_void },
        f::PyType_Slot { slot: f::Py_tp_dealloc, pfunc: frame_dealloc as *mut c_void },
        f::PyType_Slot { slot: f::Py_sq_length, pfunc: frame_len as *mut c_void },
        f::PyType_Slot { slot: f::Py_sq_item, pfunc: frame_item as *mut c_void },
        f::PyType_Slot { slot: f::Py_sq_ass_item, pfunc: frame_set as *mut c_void },
        f::PyType_Slot { slot: f::Py_tp_getset, pfunc: get.as_mut_ptr() as *mut c_void },
        f::PyType_Slot { slot: 0, pfunc: null_mut() },
    ]));
    let mut spec = f::PyType_Spec {
        name: c"kl0.Frame".as_ptr(),
        basicsize: std::mem::size_of::<Frame>() as c_int,
        itemsize: 0,
        flags: f::Py_TPFLAGS_DEFAULT as _,
        slots: slots.as_mut_ptr(),
    };
    let fr = ck(f::PyType_FromSpec(&mut spec))? as T;
    Ok((v, fr))
}

// ---------------------------------------------------------- slot offsets
#[repr(C)]
struct MemberDescr {
    head: f::PyObject,
    d_type: T,
    d_name: O,
    d_qualname: O,
    d_member: *mut f::PyMemberDef,
}
/// the byte offset of the `__slots__` member NAME of the class T
pub unsafe fn slot_offset(t: T, name: &std::ffi::CStr) -> R<usize> {
    let d = attr(t as O, name)?;
    if ty(d) != std::ptr::addr_of_mut!(f::PyMemberDescr_Type) {
        dec(d);
        return Err(type_err(c"psinative: a kl0 class has no such slot"));
    }
    let off = (*(*(d as *mut MemberDescr)).d_member).offset as usize;
    dec(d);
    Ok(off)
}
