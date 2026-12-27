//! Code: a kl0.Code's cells decoded once each, at their first execution
//! (as kl0.py makes an atom when a cell naming it is first run, so the
//! atoms get the same numbers), a kl0.Syn's steps, and the method caches.
use crate::num::s16;
use crate::obj::*;
use crate::state::Eng;
use pyo3_ffi as f;
use std::collections::{HashMap, HashSet};
use std::os::raw::{c_int, c_void};
use std::ptr::null_mut;

// operation numbers: pmi 00-ff as they are, blt 100-1ff, then
pub const BLT: u16 = 0x100;
pub const ATOM_GET: u16 = 0x200;
pub const ATOM_UNIFY: u16 = 0x201;
pub const ATOM_PUT: u16 = 0x202;
pub const TABLE: u16 = 0x203;
pub const S_SAVE: u16 = 0x300;
pub const S_RESTORE: u16 = 0x301;
pub const S_CALL: u16 = 0x302;
pub const S_TRY: u16 = 0x303;
/// S_CALL's flags (psinative.py _synop)
pub const S_MORE: u8 = 1;
pub const S_AFTER: u8 = 2;
pub const S_SAVED: u8 = 4;
pub const S_RETRY: u16 = 0x304;
pub const S_TRUST: u16 = 0x305;
pub const S_JUMP: u16 = 0x306;
pub const S_RETURN: u16 = 0x307;
pub const S_FAIL: u16 = 0x308;
pub const S_HALT: u16 = 0x309;
pub const S_NEW: u16 = 0x30a;
/// run by kl0.py's own handler
pub const PY: u16 = 0x3fe;
pub const UNDEC: u16 = 0x3ff;

#[derive(Clone, Copy)]
pub struct Cell {
    /// 0xffff: no such cell
    pub tag: u16,
    pub lo: u32,
    pub v: u32,
}
#[derive(Clone, Copy)]
pub struct Ins {
    pub op: u16,
    /// the opcode, whatever OP says (the fallback counts)
    pub orig: u16,
    pub a: u8,
    pub b: u8,
    pub c: u8,
    pub fl: u8,
    pub v: u32,
    pub p: O,
    pub q: i64,
    pub w: [i32; 4],
}
pub struct Ht {
    pub miss: i32,
    pub reg: usize,
    /// (key, 0 not made yet / 1 integer / 2 object, value, target)
    pub ents: Vec<(O, u8, i64, i32)>,
    pub made: usize,
    pub ints: HashMap<i64, i32>,
    pub objs: HashMap<usize, i32>,
}
pub struct Ic {
    pub epoch: u64,
    pub fam: u64,
    pub cid: O,
    pub name: O,
    pub k: usize,
    pub ent: *const Entry,
}
pub struct CodeN {
    /// the kl0.Code or kl0.Syn (borrowed: it owns this)
    pub py: O,
    pub id: O,
    pub syn: bool,
    pub ins: Vec<Ins>,
    pub cells: Vec<Cell>,
    pub hts: Vec<Ht>,
    pub ics: Vec<Ic>,
    pub owner: *mut Eng,
    /// objects the decoded cells hold
    pub refs: Vec<O>,
}
pub enum Kind {
    Direct,
    Syn,
    Model,
    Slow,
}
/// what a send resolves to
pub struct Entry {
    pub kind: Kind,
    pub code: *mut CodeN,
    pub off: i32,
    pub arity: usize,
    pub obj: O,
}

static mut LIVE: Option<HashSet<usize>> = None;
type Key = (u64, usize, bool, usize, usize);
static mut SENDS: Option<HashMap<Key, Box<Entry>>> = None;
static mut SENDS_EPOCH: u64 = 0;
static mut KEYREFS: Vec<O> = Vec::new();
static mut HALT_S: O = null_mut();
static mut WATCH: c_int = -1;
static mut KEEP: Option<HashMap<usize, (HashSet<usize>, Vec<O>)>> = None;

extern "C" {
    fn PyDict_AddWatcher(cb: unsafe extern "C" fn(c_int, O, O, O) -> c_int) -> c_int;
    fn PyDict_Watch(id: c_int, d: O) -> c_int;
}
unsafe extern "C" fn dict_changed(_ev: c_int, _d: O, _k: O, _v: O) -> c_int {
    EPOCH += 1;
    0
}
pub unsafe fn init() -> R<()> {
    HALT_S = pystr("halt");
    LIVE = Some(HashSet::new());
    SENDS = Some(HashMap::new());
    KEEP = Some(HashMap::new());
    WATCH = cks(PyDict_AddWatcher(dict_changed))?;
    Ok(())
}
/// the dictionary D (a library's templates, a table of models) changing
/// drops the method caches
pub unsafe fn watch(d: O) {
    if f::PyDict_CheckExact(d) != 0 {
        PyDict_Watch(WATCH, d);
    }
}
pub unsafe fn halt_str() -> O {
    HALT_S
}
pub unsafe fn py_of(c: *mut CodeN) -> O {
    #[allow(static_mut_refs)]
    if LIVE.as_ref().unwrap().contains(&(c as usize)) {
        (*c).py
    } else {
        f::Py_None()
    }
}
/// E keeps the code C alive (its pcs and continuations are plain pointers)
#[inline(always)]
pub unsafe fn adopt(e: &mut Eng, c: *mut CodeN) {
    if (*c).owner != e as *mut Eng {
        adopt_slow(e, c);
    }
}
#[allow(static_mut_refs)]
unsafe fn adopt_slow(e: &mut Eng, c: *mut CodeN) {
    let k = KEEP.as_mut().unwrap().entry(e as *mut Eng as usize).or_default();
    if k.0.insert(c as usize) {
        k.1.push(inc((*c).py));
    }
    (*c).owner = e;
}
#[allow(static_mut_refs)]
pub unsafe fn release(e: *mut Eng) {
    if let Some(k) = KEEP.as_mut().unwrap().remove(&(e as usize)) {
        for c in &k.0 {
            (*(*c as *mut CodeN)).owner = null_mut();
        }
        for o in k.1 {
            dec(o);
        }
    }
}

#[allow(static_mut_refs)]
unsafe extern "C" fn code_free(cap: O) {
    let c = f::PyCapsule_GetPointer(cap, c"code".as_ptr()) as *mut CodeN;
    LIVE.as_mut().unwrap().remove(&(c as usize));
    if !(*c).syn {
        // the caches point at classes' code; a combined method's steps
        // (a Syn) are kept by the cache entry itself, so freeing one (each
        // slot initialisation makes one) leaves them right
        EPOCH += 1;
    }
    let c = Box::from_raw(c);
    dec(c.id);
    for o in &c.refs {
        dec(*o);
    }
}

/// the native form of a kl0.Code or kl0.Syn; null for anything else
pub unsafe fn code_of(o: O) -> R<*mut CodeN> {
    let cap = f::PyObject_GetAttrString(o, c"_n".as_ptr());
    if !cap.is_null() {
        let p = f::PyCapsule_GetPointer(cap, c"code".as_ptr()) as *mut CodeN;
        dec(cap);
        return Ok(p);
    }
    f::PyErr_Clear();
    // (0, [(off, tag, lo, v)...]) for a Code, (1, ops) for a Syn, or None
    let t = helper(c"_cells", &[o])?;
    if t == f::Py_None() {
        dec(t);
        return Ok(null_mut());
    }
    let syn = int_of(f::PyTuple_GET_ITEM(t, 0)) == Some(1);
    let l = f::PyTuple_GET_ITEM(t, 1);
    let mut c = Box::new(CodeN {
        py: o,
        id: attr(o, c"id")?,
        syn,
        ins: vec![],
        cells: vec![],
        hts: vec![],
        ics: vec![],
        owner: null_mut(),
        refs: vec![],
    });
    let undec = Ins { op: UNDEC, orig: 0, a: 0, b: 0, c: 0, fl: 0, v: 0, p: null_mut(), q: 0, w: [0; 4] };
    let n = f::PySequence_Size(l) as usize;
    if syn {
        c.ins = vec![undec; n];
    } else {
        for i in 0..n {
            let e = lget(l, i);
            let g = |k| int_of(f::PyTuple_GET_ITEM(e, k)).unwrap_or(0);
            let off = g(0) as usize;
            if c.cells.len() <= off {
                c.cells.resize(off + 1, Cell { tag: 0xffff, lo: 0, v: 0 });
            }
            c.cells[off] = Cell { tag: g(1) as u16, lo: g(2) as u32, v: g(3) as u32 };
        }
        c.ins = vec![undec; c.cells.len()];
    }
    dec(t);
    let p = Box::into_raw(c);
    let cap = ck(f::PyCapsule_New(p as *mut c_void, c"code".as_ptr(), Some(code_free)))?;
    let r = f::PyObject_SetAttrString(o, c"_n".as_ptr(), cap);
    #[allow(static_mut_refs)]
    LIVE.as_mut().unwrap().insert(p as usize);
    dec(cap);
    cks(r)?;
    Ok(p)
}

/// the pred at OFF of C: its arity, or -1
unsafe fn pred_arity(c: &CodeN, off: i32) -> i64 {
    let n = mkint(off as i64);
    let r = helper(c"_arity", &[c.py, n]);
    dec(n);
    match r {
        Ok(v) => {
            let a = int_of(v).unwrap_or(-1);
            dec(v);
            a
        }
        Err(_) => {
            f::PyErr_Clear();
            -1
        }
    }
}

impl CodeN {
    #[inline(always)]
    pub fn cell(&self, off: i32) -> Option<Cell> {
        if off < 0 {
            return None;
        }
        self.cells.get(off as usize).copied().filter(|c| c.tag != 0xffff)
    }
    /// an integer word's value
    fn word(&self, off: i32) -> Option<u32> {
        self.cell(off).filter(|c| c.tag == 0).map(|c| c.v)
    }
}

/// the names a send's cells give: (selector as Python string, arity)
unsafe fn sym(c: &CodeN, n: u32) -> R<O> {
    let k = mkint(n as i64);
    let r = call_method(c.py, c"sym", &[k]);
    dec(k);
    // interned, so that the caches' keys are one pointer a name
    let mut r = r?;
    f::PyUnicode_InternInPlace(&mut r);
    Ok(r)
}

/// decode the cell at OFF, or leave it to kl0.py (PY)
pub unsafe fn decode(e: &mut Eng, cp: *mut CodeN, off: i32) -> R<()> {
    let c = &mut *cp;
    let mut i = c.ins[off as usize];
    e.decoded += 1;
    if c.syn {
        return decode_syn(c, off);
    }
    i.op = PY;
    let cell = match c.cell(off) {
        Some(x) => x,
        None => {
            c.ins[off as usize] = i;
            return Ok(());
        }
    };
    let w1 = c.cell(off + 1);
    let w2 = c.cell(off + 2);
    match cell.tag {
        0x20 | 0x21 => {
            let v = cell.v;
            let op = (v >> 24) as u16 | if cell.tag == 0x21 { BLT } else { 0 };
            i.orig = op;
            i.a = (v >> 16) as u8;
            i.b = (v >> 8) as u8;
            i.c = v as u8;
            i.v = v;
            let (a, b, cc) = (i.a, i.b, i.c);
            let simple = v & 0xffff == 0;
            let rel = off + 2 + s16(v);
            // the handler must be there (a table row with a witness)
            let k = mkint(op as i64);
            let has = helper(c"_has", &[e.m, k]);
            dec(k);
            let has = has?;
            let there = has == f::Py_True();
            // kl0.py's own function for the cell, for PY
            i.p = null_mut();
            let mut native = true;
            match op {
                0x5f | 0xf1 | 0xf0 | 0xd2 | 0xdc | 0xd0 | 0xd1 | 0xd4 | 0xfe | 0xe0 | 0xc0 | 0xdd | 0xde | 0x6e
                | 0xd3 | 0xd5 | 0xd6 | 0xdb => {}
                0xd8 | 0xd9 | 0xda => native = b == 0 && cc == 0,
                0x60 | 0x61 | 0x62 => {
                    i.q = rel as i64;
                    let n = pred_arity(c, rel);
                    native = n >= 0;
                    i.w[0] = n as i32;
                }
                0x73 | 0x74 | 0x75 => match w1 {
                    Some(s) if s.tag == 1 && s.lo != 0 => {
                        i.p = sym(c, s.v)?;
                        c.refs.push(i.p);
                        i.q = s.lo as i64;
                        i.w[0] = c.ics.len() as i32;
                        c.ics.push(Ic { epoch: 0, fam: 0, cid: null_mut(), name: null_mut(), k: 0, ent: null_mut() });
                    }
                    _ => native = false,
                },
                0xe4 | 0xc4 => i.q = (rel + 1) as i64,
                0xe2 | 0xc2 | 0xe5 | 0xc5 | 0xe3 | 0xc3 | 0xe1 | 0xc1 => i.q = rel as i64,
                0xff => {
                    native = a == 0;
                    i.q = rel as i64;
                }
                0x6c | 0x6d => native = decode_6c(c, off, &mut i),
                0xc8 => match c.word(off + 1) {
                    Some(w) if a == 0 && w >> 16 == 0 => {
                        i.w = [off + 2 + s16(w), off + 2, off + 3 + s16(v), 0];
                    }
                    _ => native = false,
                },
                0xc9 => match w1 {
                    // unbound, list, [], other
                    Some(w) if w.tag != 0xa0 => {
                        i.w = [off + 2 + s16(w.v), off + 2, rel, off + 2 + s16(w.v >> 16)];
                    }
                    _ => native = false,
                },
                0xc7 => match w1 {
                    Some(w) if w.tag != 0xa0 => i.w = [off + 2 + s16(w.v), off + 2, off + 3 + s16(v), 0],
                    _ => native = false,
                },
                0xc6 => match (c.word(off + 1), c.word(off + 2)) {
                    // unbound, atom / integer, list, vector
                    (Some(x), Some(y)) if simple => {
                        let base = off + 3;
                        i.w = [base + (y >> 16) as i32, base, base + (y & 0xffff) as i32, base.wrapping_add(x as i32)];
                    }
                    _ => native = false,
                },
                0xce => match c.word(off + 1) {
                    Some(w) if cc == 0 => i.w = [off + 2 + (w & 0xffff) as i32, off + 2, 0, 0],
                    _ => native = false,
                },
                0xcc | 0xca => match w1 {
                    Some(_) if op == 0xcc || a == 0 && b == 0 => {
                        let k = mkint(off as i64 + 1);
                        let r = helper(if op == 0xcc { c"_key_at" } else { c"_const_at" }, &[e.m, c.py, k]);
                        dec(k);
                        match r {
                            Ok(k) => {
                                c.refs.push(k);
                                i.p = k;
                                i.fl = is_int(k) as u8;
                                i.q = int_of(k).unwrap_or(0);
                                i.w = [off + 3 + s16(v), off + 2, 0, 0];
                            }
                            Err(_) => {
                                f::PyErr_Clear();
                                native = false;
                            }
                        }
                    }
                    _ => native = false,
                },
                0x20..=0x26 | 0x2a..=0x2c | 0x2e | 0x3b | 0x3c | 0x32 | 0x33 | 0x37 => {}
                0x27 | 0xa7 => {
                    i.q = s16(v) as i64;
                    i.p = mkint(i.q);
                    c.refs.push(i.p);
                }
                0x47 => {
                    native = v & 0x8000 == 0;
                    i.q = (v & 0xffff) as i64;
                    i.p = mkint(i.q);
                    c.refs.push(i.p);
                }
                0x4b => {
                    native = v & 0x8000 == 0;
                    i.q = (v & 0xffff) as i64;
                }
                0x28 | 0xa8 | 0x48 => match w1 {
                    Some(w)
                        if simple
                            && (op != 0x48 || a == 0)
                            && (w.tag == 0 && w.v < 1 << 31 || w.tag == 0x0a && op != 0x48) =>
                    {
                        i.p = if w.tag == 0 { mkint(w.v as i64) } else { flt_new(w.v) };
                        c.refs.push(i.p);
                    }
                    _ => native = false,
                },
                0x29 | 0x49 | 0xa9 => i.q = off as i64 + s16(v) as i64,
                0x30 | 0x31 | 0x34 | 0x35 | 0x36 => native = b == 0 && cc == 0,
                0x40..=0x46 | 0x4a => {}
                0xa0..=0xa6 | 0xaa | 0xb0..=0xb6 => {}
                0xb7 => native = b == 0,
                0x100..=0x1ff => {
                    native = crate::builtins::decode(c, off, &mut i, w1);
                }
                _ => native = false,
            }
            let _ = w2;
            if native && there {
                i.op = op;
            } else {
                i.op = PY;
                if there {
                    let k = mkint(op as i64);
                    let r = helper(c"_func", &[e.m, k]);
                    dec(k);
                    i.p = r?;
                    c.refs.push(i.p);
                    i.fl = 9;
                }
            }
            dec(has);
        }
        0x60 => {
            let op = if cell.lo & 0x80 != 0 {
                ATOM_PUT
            } else if cell.lo == 0x4c {
                ATOM_UNIFY
            } else {
                ATOM_GET
            };
            i.orig = op;
            let k = mkint(op as i64);
            let has = helper(c"_has", &[e.m, k]);
            dec(k);
            let has = has?;
            if has == f::Py_True() {
                i.op = op;
                i.a = cell.lo as u8 & 0x7f;
                let k = mkint(cell.v as i64);
                let r = helper(c"_atom", &[c.py, k]);
                dec(k);
                i.p = r?;
                c.refs.push(i.p);
            }
            dec(has);
        }
        0xa0 => {
            i.orig = TABLE;
            let k = mkint(off as i64);
            let r = helper(c"_table", &[e.m, c.py, k]);
            dec(k);
            let t = r?;
            if t != f::Py_None() {
                let g = |k| int_of(f::PyTuple_GET_ITEM(t, k)).unwrap_or(0);
                let l = f::PyTuple_GET_ITEM(t, 2);
                let ents = (0..llen(l)).map(|k| (null_mut(), 0u8, 0i64, int_of(lget(l, k)).unwrap_or(0) as i32)).collect();
                i.op = TABLE;
                i.q = c.hts.len() as i64;
                c.hts.push(Ht {
                    reg: g(0) as usize,
                    miss: g(1) as i32,
                    ents,
                    made: 0,
                    ints: HashMap::new(),
                    objs: HashMap::new(),
                });
            }
            dec(t);
        }
        _ => {}
    }
    c.ins[off as usize] = i;
    Ok(())
}

/// kl0 op_execute_local_switch's checks, made once: w = const, other,
/// unbound, list; q the entry; fl its switch
unsafe fn decode_6c(c: &CodeN, off: i32, i: &mut Ins) -> bool {
    let (w1, w2) = match (c.cell(off + 1), c.cell(off + 2)) {
        (Some(x), Some(y)) if x.tag != 0xa0 && y.tag != 0xa0 => (x.v, y.v),
        _ => return false,
    };
    let entry = off + 2 + s16(w1 >> 16);
    let e = match c.cell(entry) {
        Some(e) if e.tag == 0x20 => e.v,
        _ => return false,
    };
    let base = off + 3;
    let t = [base + s16(i.v), base + s16(w1), base + s16(w2 >> 16), base + s16(w2)];
    let op = e >> 24;
    if i.a != 0 || (e >> 16) & 255 != 0 || op == 0xc6 && e & 0xffff != 0 {
        return false;
    }
    let mut theirs = match op {
        0xc9 => match c.cell(entry + 1) {
            Some(w) => [entry + 2 + s16(e), entry + 2 + s16(w.v >> 16), entry + 2 + s16(w.v), entry + 2],
            None => return false,
        },
        0xc8 => match c.word(entry + 1) {
            Some(w) => {
                let els = entry + 3 + s16(e);
                [els, entry + 2, entry + 2 + s16(w), els]
            }
            None => return false,
        },
        0xc7 => match c.word(entry + 1) {
            Some(w) => {
                let oth = entry + 3 + s16(e);
                [entry + 2, oth, entry + 2 + s16(w), oth]
            }
            None => return false,
        },
        0xc6 => match (c.word(entry + 1), c.word(entry + 2)) {
            (Some(x), Some(y)) => {
                let eb = entry + 3;
                [eb, eb.wrapping_add(x as i32), eb + (y >> 16) as i32, eb + (y & 0xffff) as i32]
            }
            _ => return false,
        },
        _ => return false,
    };
    if op == 0xc9 && t[0] + 1 == theirs[0] {
        if let Some(gn) = c.cell(t[0]) {
            if gn.tag == 0x20 && gn.v == 0x2600_0000 {
                theirs[0] = t[0];
            }
        }
    }
    if t != theirs {
        return false;
    }
    let n = pred_arity(c, entry);
    if n < 0 {
        return false;
    }
    i.w = t;
    i.q = entry as i64 | n << 32;
    i.fl = op as u8;
    true
}

unsafe fn decode_syn(c: &mut CodeN, off: i32) -> R<()> {
    let mut i = c.ins[off as usize];
    i.op = PY;
    i.orig = 0x30f;
    let k = mkint(off as i64);
    let r = helper(c"_synop", &[c.py, k]);
    dec(k);
    let t = r?; // (number, integer, object) or None
    if t != f::Py_None() {
        i.op = int_of(f::PyTuple_GET_ITEM(t, 0)).unwrap_or(PY as i64) as u16;
        i.orig = i.op;
        i.q = int_of(f::PyTuple_GET_ITEM(t, 1)).unwrap_or(0);
        i.p = f::PyTuple_GET_ITEM(t, 2);
        i.fl = int_of(f::PyTuple_GET_ITEM(t, 3)).unwrap_or(0) as u8;
        i.w[0] = c.ics.len() as i32;
        if i.op == S_CALL || i.op == S_NEW {
            c.ics.push(Ic { epoch: 0, fam: 0, cid: null_mut(), name: null_mut(), k: 0, ent: null_mut() });
        }
        c.refs.push(t);
    } else {
        dec(t);
    }
    c.ins[off as usize] = i;
    Ok(())
}

/// table H's target for the bound term T (null: none)
#[inline(always)]
pub unsafe fn table_find(e: &mut Eng, c: *mut CodeN, hi: usize, off: i32, t: O) -> R<Option<i32>> {
    let h = &mut (&mut (*c).hts)[hi];
    let ti = if is_bar(t) { None } else { int_of(t) };
    let full = h.made == h.ents.len();
    if full {
        return Ok(match ti {
            Some(n) => h.ints.get(&n).copied(),
            None => h.objs.get(&(t as usize)).copied(),
        });
    }
    // the keys are made in the table's order up to the one that matches, as
    // kl0's loop does (their atoms' numbers)
    for k in 0..h.ents.len() {
        if h.ents[k].1 == 0 {
            let (a, b) = (mkint(off as i64), mkint(k as i64));
            let r = helper(c"_table_key", &[e.m, (*c).py, a, b]);
            dec(a);
            dec(b);
            let key = r?;
            (*c).refs.push(key);
            let ent = &mut h.ents[k];
            ent.0 = key;
            match int_of(key) {
                Some(n) => {
                    ent.1 = 1;
                    ent.2 = n;
                    h.ints.entry(n).or_insert(ent.3);
                }
                None => {
                    ent.1 = 2;
                    h.objs.entry(key as usize).or_insert(ent.3);
                }
            }
            h.made += 1;
        }
        let ent = &h.ents[k];
        if ent.1 == 1 && ti == Some(ent.2) || ent.1 == 2 && t == ent.0 {
            return Ok(Some(ent.3));
        }
    }
    Ok(None)
}

// ------------------------------------------------------------- the sends
/// what NAME/ARITY sent to class CID (a class object or an instance of it)
/// runs, from the caches or from psinative.py's _classify
#[allow(static_mut_refs)]
pub unsafe fn resolve_send(e: &mut Eng, cid: O, inst: bool, name: O, arity: usize) -> R<*const Entry> {
    let m = SENDS.as_mut().unwrap();
    if SENDS_EPOCH != EPOCH {
        for (_, v) in m.drain() {
            xdec(v.obj);
        }
        for o in KEYREFS.drain(..) {
            dec(o);
        }
        SENDS_EPOCH = EPOCH;
    }
    let key = (crate::state::fam(e), cid as usize, inst, name as usize, arity);
    if let Some(v) = m.get(&key) {
        return Ok(&**v);
    }
    let n = mkint(arity as i64);
    let t = helper(c"_classify", &[e.m, cid, if inst { f::Py_True() } else { f::Py_False() }, name, n]);
    dec(n);
    let t = t?;
    let kind = int_of(f::PyTuple_GET_ITEM(t, 0)).unwrap_or(0);
    let mut ent = Entry { kind: Kind::Slow, code: null_mut(), off: 0, arity: 0, obj: null_mut() };
    let o = f::PyTuple_GET_ITEM(t, 1);
    match kind {
        1 => {
            ent.kind = Kind::Direct;
            ent.code = code_of(o)?;
            ent.off = int_of(f::PyTuple_GET_ITEM(t, 2)).unwrap_or(0) as i32;
            ent.arity = int_of(f::PyTuple_GET_ITEM(t, 3)).unwrap_or(0) as usize;
        }
        2 => {
            ent.kind = Kind::Syn;
            ent.code = code_of(o)?;
            ent.obj = inc(o);
        }
        3 => {
            ent.kind = Kind::Model;
            ent.obj = inc(o);
        }
        _ => {}
    }
    dec(t);
    // _classify may have built the class (and so moved EPOCH): keep what it
    // gave under the epoch it ends in
    let m = SENDS.as_mut().unwrap();
    if SENDS_EPOCH != EPOCH {
        for (_, v) in m.drain() {
            xdec(v.obj);
        }
        for o in KEYREFS.drain(..) {
            dec(o);
        }
        SENDS_EPOCH = EPOCH;
    }
    KEYREFS.push(inc(cid));
    KEYREFS.push(inc(name));
    m.insert(key, Box::new(ent));
    Ok(&**m.get(&key).unwrap())
}
