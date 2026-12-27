//! ref/psinative: a native engine for the KL0/ESP machine that
//! psi/kl0.py models (OURS).  A Python extension module: kl0.py's Machine
//! keeps its interface, its terms and its Python models of SIMPOS; this
//! runs the instructions (README.md, "The boundary").
#![allow(static_mut_refs)]
mod builtins;
mod code;
mod compile;
mod draw;
mod esp;
mod espc;
mod exec;
mod load;
mod macros;
mod num;
mod obj;
mod ptf;
mod raster;
mod state;

use crate::obj::*;
use crate::state::*;
use pyo3_ffi as f;
use std::ptr::null_mut;

unsafe fn none() -> O {
    inc(f::Py_None())
}
unsafe fn done(r: R<()>) -> O {
    match r {
        Ok(()) => none(),
        Err(_) => null_mut(),
    }
}
unsafe fn truth(r: R<bool>) -> O {
    match r {
        Ok(b) => inc(if b { f::Py_True() } else { f::Py_False() }),
        Err(_) => null_mut(),
    }
}
/// run(): 0 when no pc is left, 1 at ('halt',)
unsafe extern "C" fn m_run(o: O, _a: O) -> O {
    let o = inc(o);
    let r = exec::run(o as *mut Eng);
    dec(o);
    match r {
        Ok(n) => mkint(n as i64),
        Err(_) => null_mut(),
    }
}
unsafe extern "C" fn m_exec1(o: O, _a: O) -> O {
    done(exec::exec1(o as *mut Eng))
}
unsafe extern "C" fn m_fail(o: O, _a: O) -> O {
    done(exec::native_fail(o as *mut Eng))
}
unsafe extern "C" fn m_proceed(o: O, _a: O) -> O {
    done(exec::proceed(o as *mut Eng))
}
unsafe extern "C" fn m_unify(o: O, a: O) -> O {
    if f::PyTuple_GET_SIZE(a) != 2 {
        type_err(c"unify(a, b)");
        return null_mut();
    }
    truth(exec::unify(o as *mut Eng, f::PyTuple_GET_ITEM(a, 0), f::PyTuple_GET_ITEM(a, 1)))
}
unsafe extern "C" fn m_bind(o: O, a: O) -> O {
    if f::PyTuple_GET_SIZE(a) != 2 || !is_var(f::PyTuple_GET_ITEM(a, 0)) {
        type_err(c"bind(variable, term)");
        return null_mut();
    }
    done(exec::bind(o as *mut Eng, f::PyTuple_GET_ITEM(a, 0), f::PyTuple_GET_ITEM(a, 1)))
}
unsafe extern "C" fn m_enter_pred(o: O, a: O) -> O {
    exec::enter_pred(&mut *eng(o).cur, int_of(a).unwrap_or(0) as usize);
    none()
}
/// dispatch(recv, name, arity)
unsafe extern "C" fn m_dispatch(o: O, a: O) -> O {
    if f::PyTuple_GET_SIZE(a) != 3 {
        type_err(c"dispatch(recv, name, arity)");
        return null_mut();
    }
    let mut n = inc(f::PyTuple_GET_ITEM(a, 1));
    if f::PyUnicode_CheckExact(n) != 0 {
        f::PyUnicode_InternInPlace(&mut n);
    }
    // a program that replaced Machine.dispatch calls kl0's own from its
    // version: this send is not to go back there
    let e = eng(o);
    let hook = std::mem::replace(&mut e.dispatch_hook, null_mut());
    let r = exec::dispatch(
        o as *mut Eng,
        deref(f::PyTuple_GET_ITEM(a, 0)),
        n,
        int_of(f::PyTuple_GET_ITEM(a, 2)).unwrap_or(0) as usize,
        null_mut(),
    );
    xdec(std::mem::replace(&mut e.dispatch_hook, hook));
    dec(n);
    done(r)
}
/// reset(): every register given up, the steps from 0
unsafe extern "C" fn m_reset(o: O, _a: O) -> O {
    let e = eng(o);
    if f::Py_REFCNT(e.cur as O) > 1 {
        dec(e.cur as O);
        e.cur = state_new();
    } else {
        // kl0's reset leaves the pc and the continuation's rule to solve
        (*e.cur).wipe();
    }
    e.steps = 0;
    none()
}
/// probe(): (steps, choice points, trail entries, variables made, b0), for
/// lockstep.py; nothing is touched
unsafe extern "C" fn m_probe(o: O, _a: O) -> O {
    let e = eng(o);
    let s = &*e.cur;
    let v = [
        mkint(e.steps),
        mkint(s.ch.len() as i64),
        mkint(s.trail.len() as i64),
        mkint(VAR_N as i64),
        mkint(if s.b0.is_null() { 0 } else { (*s.b0).b as i64 }),
    ];
    let t = f::PyTuple_Pack(5, v[0], v[1], v[2], v[3], v[4]);
    for x in v {
        dec(x);
    }
    t
}
/// flush(): a structure being written completed, for a hook that reads terms
unsafe extern "C" fn m_flush(o: O, _a: O) -> O {
    (*eng(o).cur).flush();
    none()
}
unsafe extern "C" fn m_deref(_o: O, a: O) -> O {
    inc(deref(a))
}
unsafe extern "C" fn m_epoch(_o: O, _a: O) -> O {
    EPOCH += 1;
    none()
}
unsafe extern "C" fn m_var_n(_o: O, _a: O) -> O {
    mkint(VAR_N as i64)
}
/// code_only(bytes): a Python source without its comments, the space at its
/// lines' ends and its blank lines
unsafe extern "C" fn m_code_only(_o: O, a: O) -> O {
    let p = f::PyBytes_AsString(a) as *const u8;
    if p.is_null() {
        return null_mut();
    }
    let s = std::slice::from_raw_parts(p, f::PyBytes_Size(a) as usize);
    let mut out: Vec<u8> = Vec::with_capacity(s.len());
    let mut i = 0;
    while i < s.len() {
        let c = s[i];
        if c == b'#' {
            while i < s.len() && s[i] != b'\n' {
                i += 1
            }
            continue;
        }
        if c == b'\n' {
            while out.last().is_some_and(|c| matches!(c, b' ' | b'\t' | b'\r')) {
                out.pop();
            }
            if out.last().is_some_and(|c| *c != b'\n') {
                out.push(c)
            }
            i += 1;
            continue;
        }
        if c == b'"' || c == b'\'' {
            let n = if s[i..].starts_with(&[c, c, c]) { 3 } else { 1 };
            let from = i;
            i += n;
            while i < s.len() && !(s[i] == c && (n == 1 || s[i..].starts_with(&[c, c, c]))) {
                i += 1 + (s[i] == b'\\') as usize
            }
            i = (i + n).min(s.len());
            out.extend_from_slice(&s[from..i]);
            continue;
        }
        out.push(c);
        i += 1
    }
    f::PyBytes_FromStringAndSize(out.as_ptr() as *const _, out.len() as isize)
}
/// init(kl0 module, helper module): the classes and their slots
unsafe extern "C" fn m_init(_o: O, a: O) -> O {
    match init(f::PyTuple_GET_ITEM(a, 0), f::PyTuple_GET_ITEM(a, 1)) {
        Ok(o) => o,
        Err(_) => null_mut(),
    }
}
unsafe fn init(k: O, h: O) -> R<O> {
    let g = &mut *std::ptr::addr_of_mut!(G);
    let t = |n: &std::ffi::CStr| -> R<T> { Ok(attr(k, n)? as T) };
    g.kl0 = inc(k);
    g.py = inc(h);
    g.atom_t = t(c"Atom")?;
    g.functor_t = t(c"Functor")?;
    g.cons_t = t(c"Cons")?;
    g.vec_t = t(c"Vec")?;
    g.flt_t = t(c"Flt")?;
    g.str_t = t(c"Str")?;
    g.substr_t = t(c"SubStr")?;
    g.classref_t = t(c"ClassRef")?;
    g.instance_t = t(c"Instance")?;
    g.barrier_t = t(c"Barrier")?;
    g.level_t = t(c"Level")?;
    g.nil = attr(k, c"NIL")?;
    g.refusal_t = attr(k, c"Refusal")?;
    g.steplimit_t = attr(k, c"StepLimit")?;
    g.o_args_cons = slot_offset(g.cons_t, c"args")?;
    g.o_frozen_cons = slot_offset(g.cons_t, c"frozen")?;
    g.o_resolved = slot_offset(g.cons_t, c"resolved")?;
    g.o_args_vec = slot_offset(g.vec_t, c"args")?;
    g.o_heap = slot_offset(g.vec_t, c"heap")?;
    g.o_frozen_vec = slot_offset(g.vec_t, c"frozen")?;
    g.o_bits = slot_offset(g.flt_t, c"bits")?;
    g.o_text = slot_offset(g.str_t, c"_text")?;
    g.o_codes = slot_offset(g.str_t, c"_codes")?;
    g.o_type = slot_offset(g.str_t, c"type")?;
    g.o_root = slot_offset(g.substr_t, c"root")?;
    g.o_pos = slot_offset(g.substr_t, c"pos")?;
    g.o_n = slot_offset(g.substr_t, c"n")?;
    g.o_cid_ref = slot_offset(g.classref_t, c"cid")?;
    g.o_cid_inst = slot_offset(g.instance_t, c"cid")?;
    g.o_slots = slot_offset(g.instance_t, c"slots")?;
    g.o_serial = slot_offset(g.instance_t, c"serial")?;
    g.o_b = slot_offset(g.barrier_t, c"b")?;
    g.o_name_atom = slot_offset(g.atom_t, c"name")?;
    g.zero = mkint(0);
    let (v, fr) = obj::make_types()?;
    g.var_t = v;
    g.frame_t = fr;
    code::init()?;
    ck(f::PyTuple_Pack(2, v as O, fr as O))
}

#[allow(non_snake_case)]
#[no_mangle]
pub unsafe extern "C" fn PyInit__psinative() -> O {
    static mut DEF: f::PyModuleDef = unsafe { std::mem::zeroed() };
    let ms = vec![
        meth(c"run", m_run, f::METH_NOARGS),
        meth(c"exec1", m_exec1, f::METH_NOARGS),
        meth(c"fail", m_fail, f::METH_NOARGS),
        meth(c"proceed", m_proceed, f::METH_NOARGS),
        meth(c"unify", m_unify, f::METH_VARARGS),
        meth(c"bind", m_bind, f::METH_VARARGS),
        meth(c"enter_pred", m_enter_pred, f::METH_O),
        meth(c"dispatch", m_dispatch, f::METH_VARARGS),
        meth(c"reset", m_reset, f::METH_NOARGS),
        meth(c"probe", m_probe, f::METH_NOARGS),
        meth(c"flush", m_flush, f::METH_NOARGS),
    ];
    if state::make_types(ms).is_err() {
        return null_mut();
    }
    let Ok(raster) = draw::make_types() else { return null_mut() };
    let mut mm = load::methods();
    mm.extend(compile::methods());
    mm.extend([
        meth(c"init", m_init, f::METH_VARARGS),
        meth(c"code_only", m_code_only, f::METH_O),
        meth(c"deref", m_deref, f::METH_O),
        meth(c"changed", m_epoch, f::METH_NOARGS),
        meth(c"var_n", m_var_n, f::METH_NOARGS),
        meth(c"font", draw::m_font, f::METH_O),
        meth(c"draw_model", draw::m_model, f::METH_VARARGS),
        meth(c"draw_classes", draw::m_classes, f::METH_VARARGS),
        meth(c"draw_trace", draw::m_trace, f::METH_O),
        f::PyMethodDef::zeroed(),
    ]);
    let mm = Box::leak(mm.into_boxed_slice());
    DEF.m_base = f::PyModuleDef_HEAD_INIT;
    DEF.m_name = c"_psinative".as_ptr();
    DEF.m_size = -1;
    DEF.m_methods = mm.as_mut_ptr();
    let m = f::PyModule_Create(std::ptr::addr_of_mut!(DEF));
    if !m.is_null() {
        f::PyModule_AddObjectRef(m, c"Engine".as_ptr(), ENG_T as O);
        f::PyModule_AddObjectRef(m, c"Raster".as_ptr(), raster as O);
        let v = pystr(env!("PSINATIVE_PY"));
        f::PyModule_AddObjectRef(m, c"PYTHON".as_ptr(), v);
        dec(v);
    }
    m
}
