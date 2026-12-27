//! A process's registers (kl0.Machine.registers(): pc, the argument
//! registers, environment, continuation, entry barrier, choice points,
//! trail, structure pointer, sender, woken hooks), as one object, and the
//! engine that runs one of them at a time.
use crate::code::{self, CodeN};
use crate::g;
use crate::obj::*;
use pyo3_ffi as f;
use std::os::raw::{c_int, c_void};
use std::ptr::null_mut;

pub const NX: usize = 512;

pub struct Choice {
    pub alt: *mut CodeN,
    pub off: i32,
    pub env: *mut Frame,
    pub cont: Cont,
    pub b0: *mut Lvl,
    pub trail: usize,
    /// its copy of the registers: rs[rbase .. rbase + rn]
    pub rbase: usize,
    pub rn: usize,
}

#[repr(C)]
pub struct State {
    pub head: f::PyObject,
    pub pc: *mut CodeN,
    pub off: i32,
    pub pc_obj: O,
    pub x: [O; NX],
    pub hi: usize,
    pub env: *mut Frame,
    pub cont: Cont,
    pub b0: *mut Lvl,
    pub ch: Vec<Choice>,
    pub rs: Vec<O>,
    pub trail: Vec<O>,
    /// the structure pointer: an args list (null: none), the next element,
    /// write mode; `hole`: elements s_i.. are null, their variables' numbers
    /// from s_base
    pub s_args: O,
    pub s_i: usize,
    pub s_write: bool,
    pub hole: bool,
    pub s_base: u64,
    /// the list Python was given for S: it holds the pointer until the next
    /// native use
    pub s_obj: O,
    pub sender: O,
    pub wake: O,
}

#[repr(C)]
pub struct Eng {
    pub head: f::PyObject,
    /// the Machine (borrowed: it owns this)
    pub m: O,
    pub cur: *mut State,
    pub xp: O,
    pub steps: i64,
    pub max_steps: i64,
    pub trace: O,
    /// the trace hook reads no term: a structure being written stays so
    pub raw_trace: bool,
    pub hooked: O,
    pub stop_before: O,
    pub codes: O,
    pub models: O,
    pub lib: O,
    pub class_slots: O,
    /// Machine.fail replaced on the instance, Machine.dispatch on the class
    pub fail_hook: O,
    pub dispatch_hook: O,
    /// kl0.new_instance wrapped (a session listing the objects made)
    pub new_hook: O,
    /// kl0 Machine.cut_to_send, .method_cut (psinative.py _hooks)
    pub cut_to_send: bool,
    pub method_cut: bool,
    /// identifies (codes, models, lib) for the method caches
    pub fam: u64,
    /// native instructions, and those run by kl0.py's own handler, by op
    pub n_native: u64,
    pub fell: Vec<u64>,
    pub n_slow_send: u64,
    pub n_model: u64,
    pub decoded: u64,
}
pub static mut STATE_T: T = null_mut();
pub static mut ENG_T: T = null_mut();
pub static mut XP_T: T = null_mut();

// -------------------------------------------------------------- the state
pub unsafe fn state_new() -> *mut State {
    let p = f::PyObject_Malloc(std::mem::size_of::<State>()) as *mut State;
    std::ptr::write_bytes(p as *mut u8, 0, std::mem::size_of::<State>());
    f::PyObject_Init(p as O, STATE_T);
    std::ptr::write(&mut (*p).ch, Vec::new());
    std::ptr::write(&mut (*p).rs, Vec::new());
    std::ptr::write(&mut (*p).trail, Vec::new());
    std::ptr::write(&mut (*p).cont, Cont::none());
    p
}
impl State {
    /// register I, a new variable if it holds nothing (defaultdict(Var))
    #[inline(always)]
    pub unsafe fn xg(&mut self, i: usize) -> O {
        let v = *self.x.get_unchecked(i);
        if v.is_null() {
            let n = new_var();
            self.xs(i, n);
            n
        } else {
            v
        }
    }
    /// register I := V (owned)
    #[inline(always)]
    pub unsafe fn xs(&mut self, i: usize, v: O) {
        if i >= self.hi {
            self.hi = i + 1;
        }
        let old = std::mem::replace(self.x.get_unchecked_mut(i), v);
        vdec(old);
    }
    #[inline(always)]
    pub unsafe fn xd(&mut self, i: usize) -> O {
        deref(self.xg(i))
    }
    pub unsafe fn xclear(&mut self) {
        for i in 0..self.hi {
            let old = std::mem::replace(&mut self.x[i], null_mut());
            vdec(old);
        }
        self.hi = 0;
    }
    #[inline(always)]
    pub unsafe fn set_env(&mut self, e: *mut Frame) {
        let old = std::mem::replace(&mut self.env, e);
        frame_dec(old);
    }
    #[inline(always)]
    pub unsafe fn set_cont(&mut self, c: Cont) {
        let old = std::mem::replace(&mut self.cont, c);
        old.drop();
    }
    #[inline(always)]
    pub unsafe fn set_b0(&mut self, b: *mut Lvl) {
        let old = std::mem::replace(&mut self.b0, b);
        lvl_dec(old);
    }
    #[inline(always)]
    pub unsafe fn jump(&mut self, c: *mut CodeN, off: i32) {
        self.pc = c;
        self.off = off;
    }
    /// the structure being written finished: a variable in every cell not
    /// written
    pub unsafe fn flush(&mut self) {
        if self.hole {
            let n = llen(self.s_args);
            for i in self.s_i..n {
                if lget(self.s_args, i).is_null() {
                    lset(self.s_args, i, new_var_num(self.s_base + i as u64));
                }
            }
            self.hole = false;
        }
    }
    #[inline(always)]
    pub unsafe fn set_s(&mut self, args: O, write: bool, hole: bool, base: u64) {
        self.flush();
        let old = std::mem::replace(&mut self.s_args, args);
        self.s_i = 0;
        self.s_write = write;
        self.hole = hole;
        self.s_base = base;
        if !self.s_obj.is_null() {
            dec(std::mem::replace(&mut self.s_obj, null_mut()));
        }
        xdec(old);
    }
    /// the pointer taken back from the list Python was given
    pub unsafe fn s_native(&mut self) {
        if !self.s_obj.is_null() {
            let l = std::mem::replace(&mut self.s_obj, null_mut());
            let i = int_of(lget(l, 1)).unwrap_or(0) as usize;
            let w = llen(l) > 2;
            let a = inc(lget(l, 0));
            self.set_s(a, w, false, 0);
            self.s_i = i;
            dec(l);
        }
    }
    pub unsafe fn cut(&mut self, b: usize) {
        while self.ch.len() > b {
            self.pop_choice();
        }
    }
    #[inline(always)]
    pub unsafe fn pop_choice(&mut self) {
        if let Some(c) = self.ch.pop() {
            for i in c.rbase..c.rbase + c.rn {
                vdec(self.rs[i]);
            }
            self.rs.truncate(c.rbase);
            c.cont.drop();
            lvl_dec(c.b0);
            frame_dec(c.env);
        }
    }
    #[inline(always)]
    pub unsafe fn push_choice(&mut self, alt: *mut CodeN, off: i32) {
        let rbase = self.rs.len();
        let rn = self.hi;
        self.rs.reserve(rn);
        for i in 0..rn {
            let v = self.x[i];
            if !v.is_null() {
                vinc(v);
            }
            self.rs.push(v);
        }
        self.ch.push(Choice {
            alt,
            off,
            env: frame_inc(self.env),
            cont: self.cont.dup(),
            b0: lvl_inc(self.b0),
            trail: self.trail.len(),
            rbase,
            rn,
        });
    }
    pub unsafe fn drop_trail(&mut self) {
        let t = std::mem::take(&mut self.trail);
        for v in t {
            dec(v);
        }
    }
    /// everything given up (reset, a new process)
    pub unsafe fn wipe(&mut self) {
        self.flush();
        self.xclear();
        self.set_env(null_mut());
        self.set_cont(Cont::none());
        self.set_b0(null_mut());
        self.cut(0);
        self.drop_trail();
        self.set_s(null_mut(), false, false, 0);
        xdec(std::mem::replace(&mut self.sender, null_mut()));
        xdec(std::mem::replace(&mut self.wake, null_mut()));
        xdec(std::mem::replace(&mut self.pc_obj, null_mut()));
        self.jump(NONE, 0);
    }
}
unsafe extern "C" fn state_dealloc(o: O) {
    let s = o as *mut State;
    (*s).wipe();
    std::ptr::drop_in_place(&mut (*s).ch);
    std::ptr::drop_in_place(&mut (*s).rs);
    std::ptr::drop_in_place(&mut (*s).trail);
    let t = ty(o);
    f::PyObject_Free(o as *mut c_void);
    f::Py_DECREF(t as O);
}
/// a full copy (registers() was kept and the machine goes on)
unsafe fn state_clone(s: &mut State) -> *mut State {
    s.flush();
    let p = state_new();
    let q = &mut *p;
    q.pc = s.pc;
    q.off = s.off;
    q.pc_obj = if s.pc_obj.is_null() { s.pc_obj } else { inc(s.pc_obj) };
    for i in 0..s.hi {
        if !s.x[i].is_null() {
            q.x[i] = vinc(s.x[i]);
        }
    }
    q.hi = s.hi;
    q.env = frame_inc(s.env);
    q.cont = s.cont.dup();
    q.b0 = lvl_inc(s.b0);
    for v in &s.rs {
        if !v.is_null() {
            vinc(*v);
        }
        q.rs.push(*v);
    }
    for c in &s.ch {
        q.ch.push(Choice {
            alt: c.alt,
            off: c.off,
            env: frame_inc(c.env),
            cont: c.cont.dup(),
            b0: lvl_inc(c.b0),
            trail: c.trail,
            rbase: c.rbase,
            rn: c.rn,
        });
    }
    for v in &s.trail {
        q.trail.push(inc(*v));
    }
    s.s_native();
    q.s_args = if s.s_args.is_null() { s.s_args } else { inc(s.s_args) };
    q.s_i = s.s_i;
    q.s_write = s.s_write;
    q.sender = if s.sender.is_null() { s.sender } else { inc(s.sender) };
    q.wake = if s.wake.is_null() { s.wake } else { inc(s.wake) };
    p
}

// -------------------------------------------------------- to and from Python
pub unsafe fn pc_obj_of(c: *mut CodeN, off: i32) -> O {
    if c == NONE {
        return inc(f::Py_None());
    }
    if c == HALT {
        return f::PyTuple_Pack(1, code::halt_str());
    }
    let n = mkint(off as i64);
    let t = f::PyTuple_Pack(2, code::py_of(c), n);
    dec(n);
    t
}
pub unsafe fn is_halt_tuple(o: O) -> bool {
    f::PyTuple_Check(o) != 0
        && f::PyTuple_GET_SIZE(o) == 1
        && f::PyObject_RichCompareBool(f::PyTuple_GET_ITEM(o, 0), code::halt_str(), f::Py_EQ) == 1
}
pub unsafe fn cont_obj(c: &Cont) -> O {
    if c.code == NONE || c.code == HALT {
        return pc_obj_of(c.code, 0);
    }
    let n = mkint(c.off as i64);
    let l = lvl_obj(c.b0);
    let t = f::PyTuple_Pack(
        4,
        code::py_of(c.code),
        n,
        if c.env.is_null() { f::Py_None() } else { c.env as O },
        l,
    );
    dec(n);
    dec(l);
    t
}
pub unsafe fn cont_from(o: O) -> R<Cont> {
    if o == f::Py_None() {
        return Ok(Cont::none());
    }
    if is_halt_tuple(o) {
        return Ok(Cont::halt());
    }
    if f::PyTuple_Check(o) == 0 || f::PyTuple_GET_SIZE(o) != 4 {
        return Err(type_err(c"psinative: not a continuation"));
    }
    let code = code::code_of(f::PyTuple_GET_ITEM(o, 0))?;
    if code.is_null() {
        return Err(type_err(c"psinative: a continuation into something that is not code"));
    }
    let off = int_of(f::PyTuple_GET_ITEM(o, 1)).unwrap_or(0) as i32;
    let e = f::PyTuple_GET_ITEM(o, 2);
    let env = if e == f::Py_None() {
        null_mut()
    } else if ty(e) == g!(frame_t) {
        frame_inc(e as *mut Frame)
    } else {
        return Err(type_err(c"psinative: a continuation's environment"));
    };
    Ok(Cont { code, off, env, b0: lvl_from(f::PyTuple_GET_ITEM(o, 3))? })
}
unsafe extern "C" fn lvl_free(cap: O) {
    lvl_dec(f::PyCapsule_GetPointer(cap, c"lvl".as_ptr()) as *mut Lvl);
}
/// an entry barrier as kl0's: a Level (which keeps the native chain) or 0
pub unsafe fn lvl_obj(l: *mut Lvl) -> O {
    if l.is_null() {
        return mkint(0);
    }
    if (*l).depth == 0 {
        return mkint((*l).b as i64);
    }
    let cap = f::PyCapsule_New(lvl_inc(l) as *mut c_void, c"lvl".as_ptr(), Some(lvl_free));
    let b = mkint((*l).b as i64);
    let d = mkint((*l).depth as i64);
    let r = helper(c"_level", &[b, d, cap]).unwrap_or(null_mut());
    dec(b);
    dec(d);
    dec(cap);
    r
}
pub unsafe fn lvl_from(o: O) -> R<*mut Lvl> {
    let b = match int_of(o) {
        Some(b) => b as usize,
        None => return Err(type_err(c"psinative: an entry barrier is an integer")),
    };
    if ty(o) == g!(level_t) {
        let cap = f::PyObject_GetAttrString(o, c"_p".as_ptr());
        if !cap.is_null() {
            let l = f::PyCapsule_GetPointer(cap, c"lvl".as_ptr()) as *mut Lvl;
            dec(cap);
            return Ok(lvl_inc(l));
        }
        f::PyErr_Clear();
        let d = attr(o, c"depth")?;
        let up = attr(o, c"up")?;
        let u = if is_int(up) { lvl_from(up)? } else { null_mut() };
        let l = lvl_new(b, int_of(d).unwrap_or(1) as u32, u);
        dec(d);
        dec(up);
        return Ok(l);
    }
    Ok(lvl_new(b, 0, null_mut()))
}

// ------------------------------------------------- State's Python interface
unsafe fn st(o: O) -> &'static mut State {
    &mut *(o as *mut State)
}
unsafe extern "C" fn sg_pc(o: O, _c: *mut c_void) -> O {
    let s = st(o);
    if s.pc == OTHER {
        return inc(s.pc_obj);
    }
    pc_obj_of(s.pc, s.off)
}
unsafe extern "C" fn sg_env(o: O, _c: *mut c_void) -> O {
    let e = st(o).env;
    inc(if e.is_null() { f::Py_None() } else { e as O })
}
unsafe extern "C" fn sg_cont(o: O, _c: *mut c_void) -> O {
    cont_obj(&st(o).cont)
}
unsafe extern "C" fn sg_b0(o: O, _c: *mut c_void) -> O {
    lvl_obj(st(o).b0)
}
unsafe extern "C" fn sg_s(o: O, _c: *mut c_void) -> O {
    let s = st(o);
    if !s.s_obj.is_null() {
        return inc(s.s_obj);
    }
    if s.s_args.is_null() {
        return inc(f::Py_None());
    }
    s.flush();
    let l = list_new(if s.s_write { 3 } else { 2 });
    lset(l, 0, inc(s.s_args));
    lset(l, 1, mkint(s.s_i as i64));
    if s.s_write {
        lset(l, 2, inc(f::Py_True()));
    }
    s.s_obj = inc(l);
    l
}
unsafe extern "C" fn sg_sender(o: O, _c: *mut c_void) -> O {
    let e = st(o).sender;
    inc(if e.is_null() { f::Py_None() } else { e })
}
unsafe extern "C" fn sg_wake(o: O, _c: *mut c_void) -> O {
    let e = st(o).wake;
    inc(if e.is_null() { f::Py_None() } else { e })
}
unsafe extern "C" fn sg_x(o: O, _c: *mut c_void) -> O {
    let s = st(o);
    let d = f::PyDict_New();
    for i in 0..s.hi {
        if !s.x[i].is_null() {
            let k = mkint(i as i64);
            let v = obj(s.x[i]);
            f::PyDict_SetItem(d, k, v);
            dec(k);
            dec(v);
        }
    }
    d
}
unsafe extern "C" fn m_stack_len(o: O, _a: O) -> O {
    mkint(st(o).ch.len() as i64)
}
unsafe extern "C" fn m_trail_len(o: O, _a: O) -> O {
    mkint(st(o).trail.len() as i64)
}
/// choice(i): (alt, env, cont, b0, trail)
unsafe extern "C" fn m_choice(o: O, a: O) -> O {
    let s = st(o);
    let i = int_of(a).unwrap_or(-1);
    if i < 0 || i as usize >= s.ch.len() {
        f::PyErr_SetString(f::PyExc_IndexError, c"list index out of range".as_ptr());
        return null_mut();
    }
    let c = &s.ch[i as usize];
    let (alt, cont, b0, tl) = (pc_obj_of(c.alt, c.off), cont_obj(&c.cont), lvl_obj(c.b0), mkint(c.trail as i64));
    let t = f::PyTuple_Pack(5, alt, if c.env.is_null() { f::Py_None() } else { c.env as O }, cont, b0, tl);
    for v in [alt, cont, b0, tl] {
        dec(v);
    }
    t
}
unsafe extern "C" fn m_choice_x(o: O, a: O) -> O {
    let s = st(o);
    let i = int_of(a).unwrap_or(-1);
    let d = f::PyDict_New();
    if i >= 0 && (i as usize) < s.ch.len() {
        let c = &s.ch[i as usize];
        for k in 0..c.rn {
            let v = s.rs[c.rbase + k];
            if !v.is_null() {
                let (k, v) = (mkint(k as i64), obj(v));
                f::PyDict_SetItem(d, k, v);
                dec(k);
                dec(v);
            }
        }
    }
    d
}
unsafe extern "C" fn m_trail_get(o: O, a: O) -> O {
    let s = st(o);
    let i = int_of(a).unwrap_or(-1);
    if i < 0 || i as usize >= s.trail.len() {
        f::PyErr_SetString(f::PyExc_IndexError, c"list index out of range".as_ptr());
        return null_mut();
    }
    inc(s.trail[i as usize])
}
unsafe extern "C" fn m_trail_push(o: O, a: O) -> O {
    st(o).trail.push(inc(a));
    inc(f::Py_None())
}
unsafe extern "C" fn m_trail_pop(o: O, _a: O) -> O {
    match st(o).trail.pop() {
        Some(v) => v,
        None => {
            f::PyErr_SetString(f::PyExc_IndexError, c"pop from empty list".as_ptr());
            null_mut()
        }
    }
}
unsafe extern "C" fn m_trail_clear(o: O, _a: O) -> O {
    st(o).drop_trail();
    inc(f::Py_None())
}
unsafe extern "C" fn m_cut(o: O, a: O) -> O {
    st(o).cut(int_of(a).unwrap_or(0) as usize);
    inc(f::Py_None())
}
/// push_choice(alt): kl0's stack.append(Choice(alt, m))
unsafe extern "C" fn m_push_choice(o: O, a: O) -> O {
    if f::PyTuple_Check(a) != 0 && f::PyTuple_GET_SIZE(a) == 2 {
        if let Ok(c) = code::code_of(f::PyTuple_GET_ITEM(a, 0)) {
            if !c.is_null() {
                st(o).push_choice(c, int_of(f::PyTuple_GET_ITEM(a, 1)).unwrap_or(0) as i32);
                return inc(f::Py_None());
            }
        }
    }
    if f::PyErr_Occurred().is_null() {
        type_err(c"psinative: a choice point's alternative");
    }
    null_mut()
}
/// set_alt((i, code, offset)): choice point I's alternative
unsafe extern "C" fn m_set_alt(o: O, a: O) -> O {
    if f::PyTuple_Check(a) != 0 && f::PyTuple_GET_SIZE(a) == 3 {
        let i = int_of(f::PyTuple_GET_ITEM(a, 0)).unwrap_or(-1);
        if let Ok(c) = code::code_of(f::PyTuple_GET_ITEM(a, 1)) {
            if let Some(ch) = st(o).ch.get_mut(i as usize) {
                if !c.is_null() {
                    ch.alt = c;
                    ch.off = int_of(f::PyTuple_GET_ITEM(a, 2)).unwrap_or(0) as i32;
                    return inc(f::Py_None());
                }
            }
        }
    }
    if f::PyErr_Occurred().is_null() {
        type_err(c"psinative: a choice point's alternative");
    }
    null_mut()
}

// ------------------------------------------------ Engine: attributes of m
pub unsafe fn eng(o: O) -> &'static mut Eng {
    &mut *(o as *mut Eng)
}
/// the current registers, for writing: a copy if registers() kept them
unsafe fn cur_w(e: &mut Eng) -> &'static mut State {
    if f::Py_REFCNT(e.cur as O) > 1 {
        let n = state_clone(&mut *e.cur);
        dec(e.cur as O);
        e.cur = n;
    }
    &mut *e.cur
}
unsafe extern "C" fn eg_wcur(o: O, _c: *mut c_void) -> O {
    inc(cur_w(eng(o)) as *mut State as O)
}
unsafe extern "C" fn eg_cur(o: O, _c: *mut c_void) -> O {
    inc(eng(o).cur as O)
}
/// set_registers: the registers S (kept by registers()) again
unsafe extern "C" fn es_cur(o: O, v: O, _c: *mut c_void) -> c_int {
    if v.is_null() || ty(v) != STATE_T {
        type_err(c"psinative: set_registers takes what registers() gave");
        return -1;
    }
    let e = eng(o);
    let old = e.cur;
    e.cur = inc(v) as *mut State;
    dec(old as O);
    0
}
unsafe extern "C" fn es_pc(o: O, v: O, _c: *mut c_void) -> c_int {
    let s = cur_w(eng(o));
    let mut pc = NONE;
    let mut off = 0;
    if v == f::Py_None() {
    } else if is_halt_tuple(v) {
        pc = HALT;
    } else {
        pc = OTHER;
        if f::PyTuple_Check(v) != 0 && f::PyTuple_GET_SIZE(v) == 2 && is_int(f::PyTuple_GET_ITEM(v, 1)) {
            match code::code_of(f::PyTuple_GET_ITEM(v, 0)) {
                Ok(c) if !c.is_null() => {
                    code::adopt(eng(o), c);
                    pc = c;
                    off = int_of(f::PyTuple_GET_ITEM(v, 1)).unwrap_or(0) as i32;
                }
                Ok(_) => {}
                Err(_) => return -1,
            }
        }
    }
    let old = std::mem::replace(&mut s.pc_obj, if pc == OTHER { inc(v) } else { null_mut() });
    xdec(old);
    s.jump(pc, off);
    0
}
unsafe extern "C" fn es_env(o: O, v: O, _c: *mut c_void) -> c_int {
    let s = cur_w(eng(o));
    if v == f::Py_None() {
        s.set_env(null_mut());
    } else if ty(v) == g!(frame_t) {
        s.set_env(frame_inc(v as *mut Frame));
    } else {
        type_err(c"psinative: env is a Frame or None");
        return -1;
    }
    0
}
unsafe extern "C" fn es_cont(o: O, v: O, _c: *mut c_void) -> c_int {
    match cont_from(v) {
        Ok(c) => {
            if c.code as usize > 2 {
                code::adopt(eng(o), c.code);
            }
            cur_w(eng(o)).set_cont(c);
            0
        }
        Err(_) => -1,
    }
}
unsafe extern "C" fn es_b0(o: O, v: O, _c: *mut c_void) -> c_int {
    match lvl_from(v) {
        Ok(l) => {
            cur_w(eng(o)).set_b0(l);
            0
        }
        Err(_) => -1,
    }
}
unsafe extern "C" fn es_s(o: O, v: O, _c: *mut c_void) -> c_int {
    let s = cur_w(eng(o));
    s.set_s(null_mut(), false, false, 0);
    if v != f::Py_None() {
        if f::PyList_Check(v) == 0 {
            type_err(c"psinative: S is a list or None");
            return -1;
        }
        s.s_obj = inc(v);
    }
    0
}
unsafe extern "C" fn es_sender(o: O, v: O, _c: *mut c_void) -> c_int {
    let s = cur_w(eng(o));
    let n = if v == f::Py_None() { null_mut() } else { inc(v) };
    xdec(std::mem::replace(&mut s.sender, n));
    0
}
unsafe extern "C" fn es_wake(o: O, v: O, _c: *mut c_void) -> c_int {
    let s = cur_w(eng(o));
    let n = if v == f::Py_None() || f::PyObject_IsTrue(v) == 0 { null_mut() } else { inc(v) };
    xdec(std::mem::replace(&mut s.wake, n));
    0
}
unsafe extern "C" fn eg_x(o: O, _c: *mut c_void) -> O {
    inc(eng(o).xp)
}
/// m.x := a mapping or a sequence
unsafe extern "C" fn es_x(o: O, v: O, _c: *mut c_void) -> c_int {
    let e = eng(o);
    if v == e.xp {
        return 0;
    }
    let empty = f::PyObject_Size(v) == 0;
    let s;
    if empty && f::Py_REFCNT(e.cur as O) > 1 {
        // the registers were kept (registers()) and a new process or
        // interrupt starts: kl0 sets every register after this one
        let old = &mut *e.cur;
        let p = state_new();
        (*p).pc = old.pc;
        (*p).off = old.off;
        dec(e.cur as O);
        e.cur = p;
        return 0;
    } else {
        s = cur_w(e);
    }
    let items = if f::PyMapping_Check(v) != 0 && f::PyList_Check(v) == 0 && f::PyTuple_Check(v) == 0 {
        f::PyMapping_Items(v)
    } else {
        f::PySequence_List(v)
    };
    if items.is_null() {
        return -1;
    }
    let seq = f::PyList_Check(v) != 0 || f::PyTuple_Check(v) != 0;
    s.xclear();
    for i in 0..llen(items) {
        let it = lget(items, i);
        let (k, val) = if seq {
            (i as i64, it)
        } else {
            (int_of(f::PyTuple_GET_ITEM(it, 0)).unwrap_or(-1), f::PyTuple_GET_ITEM(it, 1))
        };
        if k < 0 || k as usize >= NX {
            dec(items);
            type_err(c"psinative: a register number");
            return -1;
        }
        s.xs(k as usize, inc(val));
    }
    dec(items);
    0
}

macro_rules! eget {
    ($name:ident, $f:ident) => {
        unsafe extern "C" fn $name(o: O, c: *mut c_void) -> O {
            $f(eng(o).cur as O, c)
        }
    };
}
eget!(eg_pc, sg_pc);
eget!(eg_env, sg_env);
eget!(eg_cont, sg_cont);
eget!(eg_b0, sg_b0);
eget!(eg_s, sg_s);
eget!(eg_sender, sg_sender);
eget!(eg_wake, sg_wake);

macro_rules! efield {
    ($get:ident, $set:ident, $f:ident, $none:expr) => {
        unsafe extern "C" fn $get(o: O, _c: *mut c_void) -> O {
            let e = eng(o).$f;
            inc(if e.is_null() { f::Py_None() } else { e })
        }
        unsafe extern "C" fn $set(o: O, v: O, _c: *mut c_void) -> c_int {
            let e = eng(o);
            let n = if v.is_null() || v == f::Py_None() { null_mut() } else { inc(v) };
            if !n.is_null() && $none {
                code::watch(n);
            }
            xdec(std::mem::replace(&mut e.$f, n));
            e.fam = 0;
            0
        }
    };
}
efield!(eg_trace, es_trace, trace, false);
efield!(eg_hooked, es_hooked, hooked, false);
efield!(eg_stop, es_stop, stop_before, false);
efield!(eg_codes, es_codes, codes, false);
efield!(eg_models, es_models, models, true);
efield!(eg_lib, es_lib, lib, false);
efield!(eg_cslots, es_cslots, class_slots, false);
efield!(eg_fh, es_fh, fail_hook, false);
efield!(eg_dh, es_dh, dispatch_hook, false);
efield!(eg_nh, es_nh, new_hook, false);

/// the family of E: machines sharing their codes, models and library share
/// what the method caches hold
pub unsafe fn fam(e: &mut Eng) -> u64 {
    if e.fam == 0 {
        // a hash of the three addresses; the caches are dropped whenever a
        // code object goes (EPOCH), so an address is not met twice
        let h = (e.codes as u64).wrapping_mul(0x9e37_79b9_7f4a_7c15)
            ^ (e.models as u64).rotate_left(21).wrapping_mul(0xbf58_476d_1ce4_e5b9)
            ^ (e.lib as u64).rotate_left(42);
        e.fam = h | 1;
    }
    e.fam
}
unsafe extern "C" fn eg_steps(o: O, _c: *mut c_void) -> O {
    mkint(eng(o).steps)
}
unsafe extern "C" fn es_steps(o: O, v: O, _c: *mut c_void) -> c_int {
    eng(o).steps = int_of(v).unwrap_or(0);
    0
}
unsafe extern "C" fn eg_max(o: O, _c: *mut c_void) -> O {
    mkint(eng(o).max_steps)
}
unsafe extern "C" fn es_max(o: O, v: O, _c: *mut c_void) -> c_int {
    eng(o).max_steps = match int_of(v) {
        Some(n) => n,
        None => {
            let d = f::PyFloat_AsDouble(v);
            f::PyErr_Clear();
            if d.is_infinite() || is_int(v) {
                i64::MAX
            } else {
                d as i64
            }
        }
    };
    0
}
unsafe extern "C" fn eg_raw(o: O, _c: *mut c_void) -> O {
    inc(if eng(o).raw_trace { f::Py_True() } else { f::Py_False() })
}
unsafe extern "C" fn es_raw(o: O, v: O, _c: *mut c_void) -> c_int {
    eng(o).raw_trace = v == f::Py_True();
    0
}
macro_rules! flag {
    ($get:ident, $set:ident, $f:ident) => {
        unsafe extern "C" fn $get(o: O, _c: *mut c_void) -> O {
            inc(if eng(o).$f { f::Py_True() } else { f::Py_False() })
        }
        unsafe extern "C" fn $set(o: O, v: O, _c: *mut c_void) -> c_int {
            eng(o).$f = f::PyObject_IsTrue(v) == 1;
            0
        }
    };
}
flag!(eg_cts, es_cts, cut_to_send);
flag!(eg_mc, es_mc, method_cut);
unsafe extern "C" fn eg_decoded(o: O, _c: *mut c_void) -> O {
    mkint(eng(o).decoded as i64)
}
/// stats(): (native instructions, {op: kl0.py's handler ran it N times},
/// sends resolved in Python, models called)
unsafe extern "C" fn em_stats(o: O, _a: O) -> O {
    let e = eng(o);
    let d = f::PyDict_New();
    for (i, n) in e.fell.iter().enumerate() {
        if *n > 0 {
            let (k, v) = (mkint(i as i64), mkint(*n as i64));
            f::PyDict_SetItem(d, k, v);
            dec(k);
            dec(v);
        }
    }
    let (a, b, c) = (mkint(e.n_native as i64), mkint(e.n_slow_send as i64), mkint(e.n_model as i64));
    let t = f::PyTuple_Pack(4, a, d, b, c);
    for v in [a, b, c, d] {
        dec(v);
    }
    t
}
unsafe extern "C" fn eng_new(_t: T, a: O, _k: O) -> O {
    if f::PyTuple_GET_SIZE(a) != 1 {
        type_err(c"Engine(machine)");
        return null_mut();
    }
    let p = f::PyObject_Malloc(std::mem::size_of::<Eng>()) as *mut Eng;
    std::ptr::write_bytes(p as *mut u8, 0, std::mem::size_of::<Eng>());
    f::PyObject_Init(p as O, ENG_T);
    (*p).m = f::PyTuple_GET_ITEM(a, 0);
    (*p).cur = state_new();
    std::ptr::write(&mut (*p).fell, vec![0; 0x400]);
    (*p).max_steps = 200000;
    let x = f::PyObject_Malloc(std::mem::size_of::<Xp>()) as *mut Xp;
    f::PyObject_Init(x as O, XP_T);
    (*x).e = p;
    (*p).xp = x as O;
    p as O
}
unsafe extern "C" fn eng_dealloc(o: O) {
    let e = eng(o);
    code::release(o as *mut Eng);
    (*(e.xp as *mut Xp)).e = null_mut();
    dec(e.xp);
    dec(e.cur as O);
    for v in [e.trace, e.hooked, e.stop_before, e.codes, e.models, e.lib, e.class_slots, e.fail_hook, e.dispatch_hook, e.new_hook] {
        xdec(v);
    }
    std::ptr::drop_in_place(&mut e.fell);
    let t = ty(o);
    f::PyObject_Free(o as *mut c_void);
    f::Py_DECREF(t as O);
}

// ----------------------------------------------- m.x, a mapping on the engine
#[repr(C)]
pub struct Xp {
    head: f::PyObject,
    e: *mut Eng,
}
unsafe fn xp_state(o: O) -> Option<&'static mut State> {
    let e = (*(o as *mut Xp)).e;
    if e.is_null() {
        type_err(c"psinative: the machine of these registers is gone");
        None
    } else {
        Some(&mut *(*e).cur)
    }
}
unsafe fn xidx(k: O) -> Option<usize> {
    match int_of(k) {
        Some(i) if i >= 0 && (i as usize) < NX => Some(i as usize),
        _ => {
            f::PyErr_SetObject(f::PyExc_KeyError, k);
            None
        }
    }
}
unsafe extern "C" fn xp_get(o: O, k: O) -> O {
    match (xp_state(o), xidx(k)) {
        (Some(s), Some(i)) => {
            s.flush();
            obj(s.xg(i))
        }
        _ => null_mut(),
    }
}
unsafe extern "C" fn xp_set(o: O, k: O, v: O) -> c_int {
    let e = (*(o as *mut Xp)).e;
    match xidx(k) {
        Some(i) if !e.is_null() => {
            let s = cur_w(&mut *e);
            if v.is_null() {
                if s.x[i].is_null() {
                    f::PyErr_SetObject(f::PyExc_KeyError, k);
                    return -1;
                }
                vdec(std::mem::replace(&mut s.x[i], null_mut()));
            } else {
                s.xs(i, inc(v));
            }
            0
        }
        _ => -1,
    }
}
unsafe extern "C" fn xp_len(o: O) -> isize {
    match xp_state(o) {
        Some(s) => s.x[..s.hi].iter().filter(|v| !v.is_null()).count() as isize,
        None => -1,
    }
}
unsafe extern "C" fn xp_has(o: O, k: O) -> c_int {
    match (xp_state(o), int_of(k)) {
        (Some(s), Some(i)) => (i >= 0 && (i as usize) < s.hi && !s.x[i as usize].is_null()) as c_int,
        _ => 0,
    }
}
unsafe fn xp_dict(o: O) -> O {
    match xp_state(o) {
        Some(s) => sg_x(s as *mut State as O, null_mut()),
        None => null_mut(),
    }
}
unsafe extern "C" fn xp_iter(o: O) -> O {
    let d = xp_dict(o);
    if d.is_null() {
        return d;
    }
    let k = f::PyDict_Keys(d);
    dec(d);
    let r = f::PyObject_GetIter(k);
    dec(k);
    r
}
unsafe extern "C" fn xp_copy(o: O, _a: O) -> O {
    xp_dict(o)
}
unsafe extern "C" fn xp_items(o: O, _a: O) -> O {
    let d = xp_dict(o);
    let k = f::PyDict_Items(d);
    dec(d);
    k
}
unsafe extern "C" fn xp_keys(o: O, _a: O) -> O {
    let d = xp_dict(o);
    let k = f::PyDict_Keys(d);
    dec(d);
    k
}
unsafe extern "C" fn xp_values(o: O, _a: O) -> O {
    let d = xp_dict(o);
    let k = f::PyDict_Values(d);
    dec(d);
    k
}
unsafe extern "C" fn xp_getm(o: O, a: O) -> O {
    let n = f::PyTuple_GET_SIZE(a);
    if xp_has(o, f::PyTuple_GET_ITEM(a, 0)) == 1 {
        return xp_get(o, f::PyTuple_GET_ITEM(a, 0));
    }
    inc(if n > 1 { f::PyTuple_GET_ITEM(a, 1) } else { f::Py_None() })
}
unsafe extern "C" fn xp_popm(o: O, a: O) -> O {
    let n = f::PyTuple_GET_SIZE(a);
    let k = f::PyTuple_GET_ITEM(a, 0);
    if xp_has(o, k) == 1 {
        let v = xp_get(o, k);
        xp_set(o, k, null_mut());
        return v;
    }
    if n > 1 {
        return inc(f::PyTuple_GET_ITEM(a, 1));
    }
    f::PyErr_SetObject(f::PyExc_KeyError, k);
    null_mut()
}
unsafe extern "C" fn plain_dealloc(o: O) {
    let t = ty(o);
    f::PyObject_Free(o as *mut c_void);
    f::Py_DECREF(t as O);
}

// ------------------------------------------------------------------- types
pub fn meth(name: &'static std::ffi::CStr, m: f::PyCFunction, flags: c_int) -> f::PyMethodDef {
    f::PyMethodDef {
        ml_name: name.as_ptr(),
        ml_meth: f::PyMethodDefPointer { PyCFunction: m },
        ml_flags: flags,
        ml_doc: std::ptr::null(),
    }
}
pub unsafe fn mktype(name: &'static std::ffi::CStr, size: usize, slots: Vec<(c_int, *mut c_void)>) -> R<T> {
    let mut v: Vec<f::PyType_Slot> = slots.into_iter().map(|(s, p)| f::PyType_Slot { slot: s, pfunc: p }).collect();
    v.push(f::PyType_Slot { slot: 0, pfunc: null_mut() });
    let v = Box::leak(v.into_boxed_slice());
    let mut spec = f::PyType_Spec {
        name: name.as_ptr(),
        basicsize: size as c_int,
        itemsize: 0,
        flags: f::Py_TPFLAGS_DEFAULT as _,
        slots: v.as_mut_ptr(),
    };
    Ok(ck(f::PyType_FromSpec(&mut spec))? as T)
}
pub unsafe fn make_types(engine_methods: Vec<f::PyMethodDef>) -> R<()> {
    let sget = Box::leak(Box::new([
        gs!(c"pc", Some(sg_pc), None),
        gs!(c"x", Some(sg_x), None),
        gs!(c"env", Some(sg_env), None),
        gs!(c"cont", Some(sg_cont), None),
        gs!(c"b0", Some(sg_b0), None),
        gs!(c"S", Some(sg_s), None),
        gs!(c"sender", Some(sg_sender), None),
        gs!(c"wake", Some(sg_wake), None),
        std::mem::zeroed(),
    ]));
    let smeth = Box::leak(Box::new([
        meth(c"stack_len", m_stack_len, f::METH_NOARGS),
        meth(c"trail_len", m_trail_len, f::METH_NOARGS),
        meth(c"choice", m_choice, f::METH_O),
        meth(c"choice_x", m_choice_x, f::METH_O),
        meth(c"trail_get", m_trail_get, f::METH_O),
        meth(c"trail_push", m_trail_push, f::METH_O),
        meth(c"trail_pop", m_trail_pop, f::METH_NOARGS),
        meth(c"cut", m_cut, f::METH_O),
        meth(c"trail_clear", m_trail_clear, f::METH_NOARGS),
        meth(c"push_choice", m_push_choice, f::METH_O),
        meth(c"set_alt", m_set_alt, f::METH_O),
        f::PyMethodDef::zeroed(),
    ]));
    STATE_T = mktype(
        c"psinative.State",
        std::mem::size_of::<State>(),
        vec![
            (f::Py_tp_dealloc, state_dealloc as *mut c_void),
            (f::Py_tp_getset, sget.as_mut_ptr() as *mut c_void),
            (f::Py_tp_methods, smeth.as_mut_ptr() as *mut c_void),
        ],
    )?;
    let eget = Box::leak(Box::new([
        gs!(c"cur", Some(eg_cur), Some(es_cur)),
        gs!(c"wcur", Some(eg_wcur), None),
        gs!(c"pc", Some(eg_pc), Some(es_pc)),
        gs!(c"x", Some(eg_x), Some(es_x)),
        gs!(c"env", Some(eg_env), Some(es_env)),
        gs!(c"cont", Some(eg_cont), Some(es_cont)),
        gs!(c"b0", Some(eg_b0), Some(es_b0)),
        gs!(c"S", Some(eg_s), Some(es_s)),
        gs!(c"sender", Some(eg_sender), Some(es_sender)),
        gs!(c"wake", Some(eg_wake), Some(es_wake)),
        gs!(c"steps", Some(eg_steps), Some(es_steps)),
        gs!(c"max_steps", Some(eg_max), Some(es_max)),
        gs!(c"trace", Some(eg_trace), Some(es_trace)),
        gs!(c"hooked", Some(eg_hooked), Some(es_hooked)),
        gs!(c"stop_before", Some(eg_stop), Some(es_stop)),
        gs!(c"codes", Some(eg_codes), Some(es_codes)),
        gs!(c"models", Some(eg_models), Some(es_models)),
        gs!(c"lib", Some(eg_lib), Some(es_lib)),
        gs!(c"class_slots", Some(eg_cslots), Some(es_cslots)),
        gs!(c"fail_hook", Some(eg_fh), Some(es_fh)),
        gs!(c"dispatch_hook", Some(eg_dh), Some(es_dh)),
        gs!(c"new_hook", Some(eg_nh), Some(es_nh)),
        gs!(c"cut_to_send", Some(eg_cts), Some(es_cts)),
        gs!(c"method_cut", Some(eg_mc), Some(es_mc)),
        gs!(c"raw_trace", Some(eg_raw), Some(es_raw)),
        gs!(c"decoded", Some(eg_decoded), None),
        std::mem::zeroed(),
    ]));
    let mut em = engine_methods;
    em.push(meth(c"stats", em_stats, f::METH_NOARGS));
    em.push(f::PyMethodDef::zeroed());
    let em = Box::leak(em.into_boxed_slice());
    ENG_T = mktype(
        c"psinative.Engine",
        std::mem::size_of::<Eng>(),
        vec![
            (f::Py_tp_new, eng_new as *mut c_void),
            (f::Py_tp_dealloc, eng_dealloc as *mut c_void),
            (f::Py_tp_getset, eget.as_mut_ptr() as *mut c_void),
            (f::Py_tp_methods, em.as_mut_ptr() as *mut c_void),
        ],
    )?;
    let xm = Box::leak(Box::new([
        meth(c"items", xp_items, f::METH_NOARGS),
        meth(c"keys", xp_keys, f::METH_NOARGS),
        meth(c"values", xp_values, f::METH_NOARGS),
        meth(c"copy", xp_copy, f::METH_NOARGS),
        meth(c"get", xp_getm, f::METH_VARARGS),
        meth(c"pop", xp_popm, f::METH_VARARGS),
        f::PyMethodDef::zeroed(),
    ]));
    XP_T = mktype(
        c"psinative.Registers",
        std::mem::size_of::<Xp>(),
        vec![
            (f::Py_tp_dealloc, plain_dealloc as *mut c_void),
            (f::Py_mp_subscript, xp_get as *mut c_void),
            (f::Py_mp_ass_subscript, xp_set as *mut c_void),
            (f::Py_mp_length, xp_len as *mut c_void),
            (f::Py_sq_contains, xp_has as *mut c_void),
            (f::Py_tp_iter, xp_iter as *mut c_void),
            (f::Py_tp_methods, xm.as_mut_ptr() as *mut c_void),
        ],
    )?;
    Ok(())
}
