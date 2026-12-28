//! Package loading and method tables: psi/librarian.py's load_ptf (with
//! asm/ptfdump.py's parse_bytes), kl0.read_pool and Librarian.build, making
//! librarian.py's own objects.  A class whose record is in any way
//! irregular, and a package that does not parse, go to librarian.py.
use crate::obj::*;
use crate::ptf::*;
use pyo3_ffi as f;
use std::collections::HashMap;
use std::ptr::{addr_of_mut, null_mut};

/// librarian.py's classes and the attribute names
pub struct Lib {
    pub pred: O,
    pub slot: O,
    combined: O,
    entry: O,
    table: O,
    names: HashMap<&'static str, O>,
}
static mut LIB: Option<Lib> = None;
static mut FILES: Vec<File> = Vec::new();
struct File {
    p: Package,
    /// a class id's last record
    at: HashMap<Vec<u8>, usize>,
}

pub unsafe fn lib() -> &'static Lib {
    (*std::ptr::addr_of!(LIB)).as_ref().expect("load_init was not called")
}
pub unsafe fn name(s: &'static str) -> O {
    lib().names[s]
}

pub unsafe fn list(v: Vec<O>) -> O {
    let l = f::PyList_New(v.len() as isize);
    for (i, x) in v.into_iter().enumerate() {
        f::PyList_SetItem(l, i as isize, x);
    }
    l
}
/// a tuple of what is given, taken over
pub unsafe fn tup(v: &[O]) -> O {
    let t = f::PyTuple_New(v.len() as isize);
    for (i, x) in v.iter().enumerate() {
        f::PyTuple_SetItem(t, i as isize, *x);
    }
    t
}
unsafe fn ints(w: &[u16]) -> O {
    list(w.iter().map(|x| mkint(*x as i64)).collect())
}
unsafe fn attr_obj(a: &Attr) -> O {
    match a {
        Attr::Text(w) => pystr(&text(w)),
        Attr::Words(w) => ints(w),
    }
}
unsafe fn attrs_obj(a: &[(Vec<u16>, Attr)]) -> O {
    let d = f::PyDict_New();
    for (k, v) in a {
        let (k, v) = (pystr(&text(k)), attr_obj(v));
        f::PyDict_SetItem(d, k, v);
        dec(k);
        dec(v);
    }
    d
}
unsafe fn sym(syms: &[O], n: u16) -> O {
    match syms.get(n as usize) {
        Some(s) => inc(*s),
        None => pystr(&format!("?sym{n:x}")),
    }
}
/// a term as librarian._term gives it
unsafe fn term_obj(t: &Term, syms: &[O]) -> O {
    let two = |k: &'static str, v: O| tup(&[inc(name(k)), v]);
    let all = |v: &[Term]| list(v.iter().map(|x| term_obj(x, syms)).collect());
    match t {
        Term::Int(v) => two("int", mkint(*v as i64)),
        Term::Flt(v) => two("flt", mkint(*v as i64)),
        Term::Atom(n) => two("atom", sym(syms, *n)),
        Term::ClassRef(n) => two("classref", sym(syms, *n)),
        Term::Vec(v) => two("vec", all(v)),
        Term::Svec(v) => two("svec", all(v)),
        Term::List(a, d) => tup(&[inc(name("list")), term_obj(a, syms), term_obj(d, syms)]),
        Term::Code(v) => two("code", mkint(*v as i64)),
        Term::Mod(v) => two("mod", mkint(*v as i64)),
        Term::Raw(v) => two("raw", mkint(*v as i64)),
        Term::Str(w) => two("str", pystr(&text(w))),
        // not text: its elements kept (sound data)
        Term::Bytes(b) if b.iter().any(|c| !(0x20..=0x7e).contains(c)) => {
            two("str8", list(b.iter().map(|c| mkint(*c as i64)).collect()))
        }
        // the 8: kl0 build keeps the type where lib.str8 is on (psi/tcpip.py)
        Term::Bytes(b) => tup(&[inc(name("str")), pystr(&b.iter().map(|c| *c as char).collect::<String>()), mkint(8)]),
    }
}
/// librarian._value
unsafe fn value_obj(t: &Term, syms: &[O]) -> O {
    match t {
        Term::Flt(v) => f::PyFloat_FromDouble(f32::from_bits(*v) as f64),
        Term::Int(_) | Term::Atom(_) | Term::Str(_) | Term::Bytes(_) | Term::Code(_) => {
            let o = term_obj(t, syms);
            let v = inc(f::PyTuple_GET_ITEM(o, 1));
            dec(o);
            v
        }
        _ => term_obj(t, syms),
    }
}
unsafe fn key_obj(k: &Key) -> [O; 3] {
    [mkint(k.tag as i64), mkint(k.lo as i64), mkint(k.v as i64)]
}
unsafe fn cell_obj(n: i64, t: &Tok) -> O {
    let [a, b, mut c] = key_obj(&t.key);
    if let Some(h) = &t.table {
        dec(c);
        let e = h.ents.iter().map(|(k, x, y)| tup(&[tup(&key_obj(k)), mkint(*x as i64), mkint(*y as i64)])).collect();
        c = tup(&[mkint(h.mask as i64), mkint(h.size as i64), list(e)]);
    }
    tup(&[mkint(n), a, b, c])
}
/// FUN(args), the arguments taken over
pub unsafe fn make(fun: O, args: &[O]) -> R<O> {
    let r = f::PyObject_Vectorcall(fun, args.as_ptr(), args.len(), null_mut());
    for a in args {
        dec(*a);
    }
    ck(r)
}

// -------------------------------------------------------------- templates
/// the sections of a predicate's kind (librarian.KIND)
fn section(kind: u8) -> &'static str {
    match kind {
        0x25 | 0x26 | 0x27 | 0x22 => "class",
        0x35 | 0x36 | 0x37 | 0x32 => "instance",
        0x11 | 0x12 => "local",
        _ => "?",
    }
}
struct Preds<'a> {
    cs: &'a [Tok],
    heads: &'a HashMap<u32, Head>,
    starts: &'a [usize],
    syms: &'a [O],
    used: Vec<u32>,
}
impl Preds<'_> {
    /// the predicate at code offset OFF, of one of the kinds of SEC; None:
    /// librarian.py has a failure to note
    unsafe fn at(&mut self, off: u32, sec: &str) -> R<Option<O>> {
        let Some(h) = self.heads.get(&off).filter(|h| section(h.kind) == sec) else { return Ok(None) };
        self.used.push(off);
        let end = self.starts[self.starts.partition_point(|s| *s <= h.k)];
        let toks = self.cs.get(h.k + 4..end).unwrap_or(&[]);
        let first = toks.first().map_or(0, |t| t.n) as i64;
        let cells = list(toks.iter().map(|t| cell_obj(off as i64 + t.n as i64 - first, t)).collect());
        let args = [
            sym(self.syms, h.name),
            mkint(h.arity as i64),
            mkint(h.kind as i64),
            mkint(h.qual as i64),
            mkint(off as i64),
            cells,
        ];
        Ok(Some(make(lib().pred, &args)?))
    }
    unsafe fn all(&mut self, v: &[Term], sec: &str) -> R<Option<O>> {
        let l = f::PyList_New(0);
        for x in v {
            let off = match x {
                Term::Code(n) if sec != "local" => *n as u32,
                Term::Int(n) if sec == "local" => *n,
                _ => {
                    dec(l);
                    return Ok(None);
                }
            };
            let Some(p) = self.at(off, sec)? else {
                dec(l);
                return Ok(None);
            };
            f::PyList_Append(l, p);
            dec(p);
        }
        Ok(Some(l))
    }
}
/// a vector's elements: the integer 0 is an empty one
fn vector(t: &Term) -> Option<&[Term]> {
    match t {
        Term::Int(0) => Some(&[]),
        Term::Vec(v) => Some(v),
        _ => None,
    }
}
/// librarian.template_from_record: the template's attributes, or None
unsafe fn template(pkg: &str, id: &str, r: &Rec, syms: &[O], names: &[String]) -> R<Option<O>> {
    let d = f::PyDict_New();
    match fill(d, pkg, id, r, syms, names) {
        Ok(true) => Ok(Some(d)),
        Ok(false) => {
            dec(d);
            Ok(None)
        }
        Err(e) => {
            dec(d);
            Err(e)
        }
    }
}
unsafe fn fill(d: O, pkg: &str, id: &str, r: &Rec, syms: &[O], names: &[String]) -> R<bool> {
    macro_rules! some {
        ($e:expr) => {
            match $e {
                Some(v) => v,
                None => return Ok(false),
            }
        };
    }
    let put = |k: &'static str, v: O| {
        f::PyDict_SetItem(d, name(k), v);
        dec(v);
    };
    let b = &r.body;
    let (p, short) = id.split_once("##").unwrap_or(("", id));
    if p != pkg {
        return Ok(false);
    }
    let si = some!(names.iter().position(|s| s == id)) as u16;
    let ti = some!(names.iter().position(|s| s == "template")) as u16;
    if b.len() < 9 {
        return Ok(false);
    }
    let mut anchors = (5..b.len() - 3).filter(|&i| b[i] == 0x100 && b[i + 1] == si && b[i + 2] == 0x100 && b[i + 3] == ti);
    let anchor = some!(anchors.next());
    if anchors.next().is_some() {
        return Ok(false);
    }
    let (mut i, mut t) = (anchor, Vec::new());
    for _ in 0..13 {
        let (x, j) = some!(term(b, i, false));
        t.push(x);
        i = j;
    }
    // field 9: a dynamic-predicate table (one held class) is librarian.py's
    if t[9] != Term::Int(0) {
        return Ok(false);
    }
    let cs = some!(tokens(b, anchor));
    let hs = headers(&cs);
    let mut starts: Vec<usize> = hs.iter().map(|h| h.k).collect();
    starts.sort();
    starts.push(cs.len());
    let heads: HashMap<u32, Head> = hs.iter().map(|h| (h.off, *h)).collect();
    let mut ps = Preds { cs: &cs, heads: &heads, starts: &starts, syms, used: Vec::new() };
    for (k, i, sec) in [("class_preds", 4, "class"), ("instance_preds", 6, "instance"), ("locals", 8, "local")] {
        let v = some!(ps.all(some!(vector(&t[i])), sec)?);
        put(k, v);
    }
    for (k, i, kind) in [("class_slots", 5, 0x22), ("instance_slots", 7, 0x32)] {
        let el = some!(vector(&t[i]));
        if el.len() % 3 != 0 {
            return Ok(false);
        }
        let l = f::PyList_New(0);
        put(k, l);
        for e in el.chunks(3) {
            let (Term::Atom(nm), Term::Int(flag), iv) = (&e[0], &e[1], &e[2]) else { return Ok(false) };
            let init = if flag & 2 != 0 {
                let Term::Code(off) = iv else { return Ok(false) };
                if heads.get(&(*off as u32)).is_none_or(|h| h.kind != kind) {
                    return Ok(false);
                }
                tup(&[inc(name("code")), some!(ps.at(*off as u32, section(kind))?)])
            } else {
                tup(&[inc(name(if flag & 1 != 0 { "is" } else { "const" })), value_obj(iv, syms)])
            };
            let s = make(lib().slot, &[sym(syms, *nm), mkint(*flag as i64), init, term_obj(iv, syms)])?;
            f::PyList_Append(l, s);
            dec(s);
        }
    }
    let Term::Vec(nat) = &t[10] else { return Ok(false) };
    let atoms = |v: &[Term]| -> Vec<u16> {
        v.iter().filter_map(|x| if let Term::Atom(n) = x { Some(*n) } else { None }).collect()
    };
    let n = atoms(nat);
    if n.len() != nat.len() || !n.iter().any(|x| names.get(*x as usize).is_some_and(|s| s == id)) {
        return Ok(false);
    }
    let named = |v: Vec<u16>| list(v.into_iter().map(|n| sym(syms, n)).collect());
    put("natures", named(n));
    put("refs", named(atoms(some!(vector(&t[11])))));
    put("union", named(atoms(some!(vector(&t[12])))));
    let mut un: Vec<(String, u8, u32)> = heads
        .values()
        .filter(|h| !ps.used.contains(&h.off))
        .map(|h| (names.get(h.name as usize).cloned().unwrap_or(format!("?sym{:x}", h.name)), h.kind, h.arity))
        .collect();
    un.sort();
    put(
        "unreferenced_headers",
        list(un.iter().map(|(s, k, a)| tup(&[pystr(s), mkint(*k as i64), mkint(*a as i64)])).collect()),
    );
    put("id", pystr(id));
    put("package", pystr(p));
    put("name", pystr(short));
    put("stamp", tup(&[value_obj(&t[2], syms), value_obj(&t[3], syms)]));
    put("symbols", list(syms.iter().map(|s| inc(*s)).collect()));
    put("origin", pystr("ptf"));
    put("failures", f::PyList_New(0));
    put("extra", inc(f::Py_None()));
    put("dynamic", f::PyList_New(0));
    Ok(true)
}

unsafe fn bytes<'a>(o: O) -> Option<&'a [u8]> {
    if f::PyBytes_Check(o) == 0 {
        return None;
    }
    Some(std::slice::from_raw_parts(f::PyBytes_AsString(o) as *const u8, f::PyBytes_Size(o) as usize))
}
unsafe fn syms_of(r: &Rec) -> (Vec<String>, Vec<O>) {
    let n: Vec<String> = r.syms.iter().map(|s| text(s)).collect();
    let o = n
        .iter()
        .map(|s| {
            let mut o = pystr(s);
            f::PyUnicode_InternInPlace(&mut o);
            o
        })
        .collect();
    (n, o)
}
/// a record as ptfdump gives it
unsafe fn record_obj(r: &Rec) -> O {
    let d = f::PyDict_New();
    let id = r.id.as_ref().map_or(inc(f::Py_None()), |a| attr_obj(a));
    for (k, v) in [("id", id), ("syms", list(syms_of(r).1)), ("body", ints(&r.body))] {
        f::PyDict_SetItem(d, name(k), v);
        dec(v);
    }
    d
}
/// ptf_open(bytes) -> the file's number, or None (it does not parse)
unsafe extern "C" fn m_open(_o: O, a: O) -> O {
    let Some(p) = bytes(a).and_then(parse) else { return inc(f::Py_None()) };
    let at = p
        .recs
        .iter()
        .enumerate()
        .filter_map(|(i, r)| if let Some(Attr::Text(w)) = &r.id { Some((text(w).into_bytes(), i)) } else { None })
        .collect();
    let fs = &mut *addr_of_mut!(FILES);
    fs.push(File { p, at });
    mkint(fs.len() as i64 - 1)
}
unsafe fn file(o: O) -> R<&'static File> {
    let fs: &'static Vec<File> = &*addr_of_mut!(FILES);
    match int_of(o).and_then(|n| fs.get(n as usize)) {
        Some(x) => Ok(x),
        None => Err(type_err(c"no such package file")),
    }
}
/// ptf_classes(file) -> (name, attributes, [a template's attributes or
/// (record,), left to librarian.py])
unsafe extern "C" fn m_classes(_o: O, a: O) -> O {
    let Ok(x) = file(a) else { return null_mut() };
    let pkg = text(&x.p.name);
    let l = f::PyList_New(0);
    for r in &x.p.recs {
        let (names, syms) = syms_of(r);
        let t = match &r.id {
            Some(Attr::Text(w)) => template(&pkg, &text(w), r, &syms, &names),
            _ => Ok(None),
        };
        for s in syms {
            dec(s);
        }
        let v = match t {
            Ok(Some(d)) => d,
            Ok(None) => tup(&[record_obj(r)]),
            Err(_) => {
                dec(l);
                return null_mut();
            }
        };
        f::PyList_Append(l, v);
        dec(v);
    }
    tup(&[pystr(&pkg), attrs_obj(&x.p.attrs), l])
}
/// (file, class id) -> its record
unsafe fn of_class(a: O) -> R<Option<&'static Rec>> {
    if f::PyTuple_GET_SIZE(a) != 2 {
        return Err(type_err(c"(file, class id)"));
    }
    let x = file(f::PyTuple_GET_ITEM(a, 0))?;
    let mut n = 0;
    let p = f::PyUnicode_AsUTF8AndSize(f::PyTuple_GET_ITEM(a, 1), &mut n);
    if p.is_null() {
        return Err(Exc);
    }
    Ok(x.at.get(std::slice::from_raw_parts(p as *const u8, n as usize)).map(|i| &x.p.recs[*i]))
}
unsafe extern "C" fn m_name(_o: O, a: O) -> O {
    file(a).map_or(null_mut(), |x| pystr(&text(&x.p.name)))
}
/// ptf_record(file, class id) -> the record as ptfdump gives it, or None
unsafe extern "C" fn m_record(_o: O, a: O) -> O {
    match of_class(a) {
        Ok(Some(r)) => record_obj(r),
        Ok(None) => inc(f::Py_None()),
        Err(_) => null_mut(),
    }
}
/// ptf_pool(file, class id) -> the constants after the 13 trailer terms
/// (kl0.read_pool), or None: read_pool is to say
unsafe extern "C" fn m_pool(_o: O, a: O) -> O {
    let r = match of_class(a) {
        Ok(Some(r)) => r,
        Ok(None) => return inc(f::Py_None()),
        Err(_) => return null_mut(),
    };
    let (names, syms) = syms_of(r);
    let out = (|| {
        let b = &r.body;
        let Some(Attr::Text(id)) = &r.id else { return None };
        let id = text(id);
        let si = names.iter().position(|s| *s == id)? as u16;
        let ti = names.iter().position(|s| s == "template")? as u16;
        let mut i = (5..b.len().saturating_sub(3))
            .find(|&i| b[i] == 0x100 && b[i + 1] == si && b[i + 2] == 0x100 && b[i + 3] == ti)?;
        for _ in 0..13 {
            i = term(b, i, false)?.1;
        }
        let mut v = Vec::new();
        while i < b.len() {
            // the words that do not make a whole term end it
            let Some((x, j)) = term(b, i, true) else { break };
            v.push(term_obj(&x, &syms));
            i = j;
        }
        Some(list(v))
    })();
    for s in syms {
        dec(s);
    }
    out.unwrap_or_else(|| inc(f::Py_None()))
}
/// uncompress(bytes of a .Z file) -> bytes, or None
unsafe extern "C" fn m_uncompress(_o: O, a: O) -> O {
    match bytes(a).and_then(uncompress) {
        Some(v) => f::PyBytes_FromStringAndSize(v.as_ptr() as *const _, v.len() as isize),
        None => inc(f::Py_None()),
    }
}

// ----------------------------------------------------------- class objects
/// intern(atoms, names): Librarian.atom for each name
unsafe extern "C" fn m_intern(_o: O, a: O) -> O {
    let (d, l) = (f::PyTuple_GetItem(a, 0), f::PyTuple_GetItem(a, 1));
    if d.is_null() || l.is_null() || f::PyDict_Check(d) == 0 || f::PyList_Check(l) == 0 {
        type_err(c"intern(dict, list)");
        return null_mut();
    }
    for i in 0..llen(l) {
        if atom(d, lget(l, i)).is_err() {
            return null_mut();
        }
    }
    inc(f::Py_None())
}
unsafe fn atom(d: O, s: O) -> R<i64> {
    let v = f::PyDict_GetItemWithError(d, s);
    if v.is_null() {
        if !f::PyErr_Occurred().is_null() {
            return Err(Exc);
        }
        let n = f::PyDict_Size(d) as i64;
        let o = mkint(n);
        let r = f::PyDict_SetItem(d, s, o);
        dec(o);
        cks(r)?;
        return Ok(n);
    }
    Ok(int_of(v).unwrap_or(0))
}
/// librarian.HashTable's index and contents over ENTRIES (key, value: taken
/// over), given to an object of that class
unsafe fn hashed(ents: Vec<(i64, O)>) -> R<O> {
    let n = ents.len();
    let bits = n.next_power_of_two().trailing_zeros();
    let size = 1usize << bits;
    let mut bucket: Vec<Vec<(i64, O)>> = vec![Vec::new(); size];
    for (k, v) in ents {
        bucket[k as usize & (size - 1)].push((k, v));
    }
    let (index, contents) = (f::PyList_New(0), f::PyList_New(0));
    let mut at = 0;
    for b in bucket {
        let x = tup(&[mkint(at), mkint(b.len() as i64)]);
        f::PyList_Append(index, x);
        dec(x);
        at += b.len() as i64;
        for (k, v) in b {
            let x = tup(&[mkint(k), v]);
            f::PyList_Append(contents, x);
            dec(x);
        }
    }
    let o = ck(f::PyObject_CallMethod(lib().table, c"__new__".as_ptr(), c"O".as_ptr(), lib().table))?;
    for (k, v) in [("bits", mkint(bits as i64)), ("mask", mkint(size as i64 - 1)), ("index", index), ("contents", contents)] {
        f::PyObject_SetAttr(o, name(k), v);
        dec(v);
    }
    Ok(o)
}
/// attribute K of O, borrowed (O's own dictionary holds it)
unsafe fn at(o: O, k: &'static str) -> R<O> {
    let v = ck(f::PyObject_GetAttr(o, name(k)))?;
    dec(v);
    Ok(v)
}
/// tables(co, held_order, templates, atoms, after_reversed): what
/// Librarian.build does with a class object once its order is known
unsafe extern "C" fn m_tables(_o: O, a: O) -> O {
    if f::PyTuple_GET_SIZE(a) != 5 {
        type_err(c"tables(object, order, templates, atoms, reversed)");
        return null_mut();
    }
    let g = |i| f::PyTuple_GET_ITEM(a, i);
    match tables(g(0), g(1), g(2), g(3), f::PyObject_IsTrue(g(4)) == 1) {
        Ok(()) => inc(f::Py_None()),
        Err(_) => null_mut(),
    }
}
unsafe fn tables(co: O, order: O, templates: O, atoms: O, reversed: bool) -> R<()> {
    let set = |k: &'static str, v: O| {
        f::PyObject_SetAttr(co, name(k), v);
        dec(v);
    };
    let ts: Vec<(O, O)> = (0..llen(order))
        .map(|i| (lget(order, i), f::PyDict_GetItemWithError(templates, lget(order, i))))
        .collect();
    if ts.iter().any(|t| t.1.is_null()) {
        return Err(type_err(c"a class of the order is not loaded"));
    }
    struct Group {
        sel: O,
        by: [O; 3],
    }
    let mut keys: [Vec<(O, i64, O)>; 2] = [Vec::new(), Vec::new()];
    for (s, (sec, preds, methods)) in
        [("class", "class_preds", "class_methods"), ("instance", "instance_preds", "instance_methods")].iter().enumerate()
    {
        let store = at(co, methods)?;
        let mut gs: Vec<Group> = Vec::new();
        let mut by: HashMap<(Vec<u8>, i64), usize> = HashMap::new();
        for (cid, t) in &ts {
            let ps = at(*t, preds)?;
            for i in 0..llen(ps) {
                let p = lget(ps, i);
                let (n, ar, role) = (at(p, "name")?, at(p, "arity")?, at(p, "role")?);
                let mut len = 0;
                let u = f::PyUnicode_AsUTF8AndSize(n, &mut len);
                if u.is_null() {
                    return Err(Exc);
                }
                let k = (std::slice::from_raw_parts(u as *const u8, len as usize).to_vec(), int_of(ar).unwrap_or(-1));
                let i = *by.entry(k).or_insert_with(|| {
                    gs.push(Group {
                        sel: tup(&[inc(n), inc(ar)]),
                        by: [f::PyList_New(0), f::PyList_New(0), f::PyList_New(0)],
                    });
                    gs.len() - 1
                });
                let r = ["before", "primary", "after"]
                    .iter()
                    .position(|x| f::PyUnicode_Compare(role, name(x)) == 0)
                    .ok_or_else(|| type_err(c"a method that is no primary and no demon"))?;
                let x = tup(&[inc(*cid), inc(p)]);
                f::PyList_Append(gs[i].by[r], x);
                dec(x);
            }
        }
        for gr in gs {
            if reversed {
                f::PyList_Reverse(gr.by[2]);
            }
            let (n, ar) = (f::PyTuple_GET_ITEM(gr.sel, 0), int_of(f::PyTuple_GET_ITEM(gr.sel, 1)).unwrap_or(0));
            let c = make(lib().combined, &[inc(gr.sel), inc(name(sec)), gr.by[0], gr.by[1], gr.by[2]])?;
            f::PyDict_SetItem(store, gr.sel, c);
            // the selector and the method live in the store
            dec(c);
            dec(gr.sel);
            keys[s].push((n, ar, c));
        }
    }
    let mut slots: [Vec<(O, i64)>; 2] = [Vec::new(), Vec::new()];
    for (s, k) in ["class_slots", "instance_slots"].iter().enumerate() {
        let (seen, l) = (f::PySet_New(null_mut()), f::PyList_New(0));
        for (cid, t) in &ts {
            let ss = at(*t, k)?;
            for i in 0..llen(ss) {
                let sl = lget(ss, i);
                let n = at(sl, "name")?;
                // the first in inheritance order wins
                if cks(f::PySet_Contains(seen, n))? == 1 {
                    continue;
                }
                f::PySet_Add(seen, n);
                let num = llen(l) as i64;
                let e = make(lib().entry, &[mkint(num), inc(sl), inc(*cid)])?;
                f::PyList_Append(l, e);
                dec(e);
                slots[s].push((n, num));
            }
        }
        dec(seen);
        set(k, l);
    }
    // the atoms are numbered in this order
    for (k, ms) in ["class_method_table", "instance_method_table"].iter().zip(&keys) {
        let mut v = Vec::with_capacity(ms.len());
        for (n, ar, c) in ms {
            v.push((ar * (1 << 24) + atom(atoms, *n)? + ar, inc(*c)));
        }
        set(k, hashed(v)?);
    }
    for (k, ss) in ["class_slot_table", "instance_slot_table"].iter().zip(&slots) {
        let mut v = Vec::with_capacity(ss.len());
        for (n, num) in ss {
            v.push((atom(atoms, *n)?, mkint(*num)));
        }
        set(k, hashed(v)?);
    }
    Ok(())
}

/// load_init(librarian module)
unsafe extern "C" fn m_init(_o: O, k: O) -> O {
    let names = [
        "int", "flt", "atom", "classref", "vec", "svec", "list", "code", "mod", "raw", "str", "is", "const", "id",
        "package", "name", "natures", "class_preds", "instance_preds", "locals", "class_slots", "instance_slots",
        "refs", "union", "stamp", "symbols", "origin", "failures", "unreferenced_headers", "extra", "dynamic", "syms",
        "body", "class_methods", "instance_methods", "class_method_table", "instance_method_table", "class_slot_table",
        "instance_slot_table", "arity", "role", "before", "primary", "after", "bits", "mask", "index", "contents",
        "class", "instance", "var", "num", "qatom", "cmp", "brace", "codepred", "str8", "section", "kind", "head", "init",
        "attribute", "method", "local",
    ];
    let c = |n: &std::ffi::CStr| attr(k, n);
    let (Ok(pred), Ok(slot), Ok(combined), Ok(entry), Ok(table)) =
        (c(c"Pred"), c(c"Slot"), c(c"Combined"), c(c"SlotEntry"), c(c"HashTable"))
    else {
        return null_mut();
    };
    LIB = Some(Lib {
        pred,
        slot,
        combined,
        entry,
        table,
        names: names
            .iter()
            .map(|n| {
                let mut o = pystr(n);
                f::PyUnicode_InternInPlace(&mut o);
                (*n, o)
            })
            .collect(),
    });
    inc(f::Py_None())
}
pub fn methods() -> Vec<f::PyMethodDef> {
    use crate::state::meth;
    vec![
        meth(c"load_init", m_init, f::METH_O),
        meth(c"uncompress", m_uncompress, f::METH_O),
        meth(c"ptf_open", m_open, f::METH_O),
        meth(c"ptf_name", m_name, f::METH_O),
        meth(c"ptf_classes", m_classes, f::METH_O),
        meth(c"ptf_record", m_record, f::METH_VARARGS),
        meth(c"ptf_pool", m_pool, f::METH_VARARGS),
        meth(c"intern", m_intern, f::METH_VARARGS),
        meth(c"tables", m_tables, f::METH_VARARGS),
    ]
}
