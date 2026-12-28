//! ESP source and definitions to and from Python: psi/espc.py parse_text,
//! compile_text and compile_classes on esp.rs and espc.rs, their results
//! made of the reference's own lists, dictionaries and objects.  None: the
//! reference is to do it.
use crate::esp::*;
use crate::espc::*;
use crate::load::{lib, list, make, name, tup};
use crate::obj::*;
use pyo3_ffi as f;
use std::ptr::{addr_of_mut, null_mut};

static mut JIS: Option<Jis> = None;
/// esplex.Paren and espc.jis_code
static mut PAREN: O = null_mut();
static mut JIS_CODE: O = null_mut();

type Job = Box<dyn FnOnce() + Send>;
/// the thread `deep` runs things in, and the process it is of (a forked
/// child has none)
static mut ROOM: Option<(u32, std::sync::mpsc::Sender<Job>)> = None;
/// F in a thread with room for the recursion espc.py has (its limit is
/// 50,000 frames, and a held data table is one term thousands deep); this
/// thread waits
unsafe fn deep<X>(f: impl FnOnce() -> X) -> X {
    struct Any<T>(T);
    unsafe impl<T> Send for Any<T> {}
    impl<T> Any<T> {
        fn take(self) -> T {
            self.0
        }
    }
    let room = &mut *addr_of_mut!(ROOM);
    let me = std::process::id();
    if room.as_ref().is_none_or(|r| r.0 != me) {
        let (t, jobs) = std::sync::mpsc::channel::<Job>();
        let run = move || jobs.into_iter().for_each(|j| j());
        std::thread::Builder::new().name("espc".into()).stack_size(1 << 29).spawn(run).expect("a thread");
        // the parent's end of a pipe to no one is let go, not dropped
        std::mem::forget(room.replace((me, t)));
    }
    let (t, done) = std::sync::mpsc::sync_channel(1);
    let f = Any((f, t));
    let job: Box<dyn FnOnce() + Send + '_> = Box::new(move || {
        let (f, t) = f.take();
        let _ = t.send(Any(f()));
    });
    // F's borrows outlive the job: this waits for its end
    let job: Job = std::mem::transmute(job);
    let _ = room.as_ref().unwrap().1.send(job);
    match done.recv() {
        Ok(x) => x.take(),
        // it panicked, which ends the process (Cargo.toml: panic = "abort")
        Err(_) => std::process::abort(),
    }
}

// ------------------------------------------------------------- from Python
unsafe fn utf8<'a>(o: O) -> Option<&'a str> {
    if f::PyUnicode_Check(o) == 0 {
        return None;
    }
    let mut n = 0;
    let p = f::PyUnicode_AsUTF8AndSize(o, &mut n);
    if p.is_null() {
        // a lone surrogate
        f::PyErr_Clear();
        return None;
    }
    Some(std::str::from_utf8_unchecked(std::slice::from_raw_parts(p as *const u8, n as usize)))
}
unsafe fn items<'a>(o: O) -> Option<&'a [O]> {
    if f::PyList_Check(o) != 0 {
        let n = llen(o);
        return Some(if n == 0 { &[] } else { std::slice::from_raw_parts((*(o as *mut f::PyListObject)).ob_item, n) });
    }
    if f::PyTuple_Check(o) != 0 {
        let n = f::PyTuple_GET_SIZE(o) as usize;
        return Some(std::slice::from_raw_parts((*(o as *mut f::PyTupleObject)).ob_item.as_ptr(), n));
    }
    None
}
unsafe fn key(d: O, k: &std::ffi::CStr) -> Option<O> {
    let v = f::PyDict_GetItemString(d, k.as_ptr());
    (!v.is_null() && v != f::Py_None()).then_some(v)
}
struct From {
    names: HashMap<usize, S>,
}
impl From {
    /// a string, one for each Python object
    unsafe fn s(&mut self, o: O) -> Option<S> {
        if let Some(s) = self.names.get(&(o as usize)) {
            return Some(s.clone());
        }
        let s: S = utf8(o)?.into();
        self.names.insert(o as usize, s.clone());
        Some(s)
    }
    unsafe fn all(&mut self, o: O) -> Option<Vec<P>> {
        items(o)?.iter().map(|x| self.term(*x)).collect()
    }
    unsafe fn opt(&mut self, o: Option<O>) -> Option<Option<P>> {
        match o {
            Some(o) if o != f::Py_None() => Some(Some(self.term(o)?)),
            _ => Some(None),
        }
    }
    unsafe fn term(&mut self, o: O) -> Option<P> {
        let t = items(o)?;
        let line = |i: usize| t.get(i).and_then(|l| int_of(*l));
        let one = |c: &mut Self| c.s(*t.get(1)?);
        Some(match utf8(*t.first()?)? {
            "var" => node(N::Var(one(self)?), line(2)),
            "num" => node(N::Num(one(self)?), line(2)),
            "str" => node(N::Str(one(self)?), line(2)),
            "atom" => node(N::Atom(one(self)?), line(2)),
            "qatom" => node(N::Qatom(one(self)?), line(2)),
            "cmp" => {
                let p = f::PyObject_IsInstance(o, PAREN) == 1;
                node(N::Cmp(one(self)?, self.all(*t.get(2)?)?, p), line(3))
            }
            "list" => node(N::List(self.all(*t.get(1)?)?, self.opt(t.get(2).copied())?), line(3)),
            "brace" => node(N::Brace(self.term(*t.get(1)?)?), line(2)),
            _ => return None,
        })
    }
    unsafe fn pair(&mut self, o: O) -> Option<Named> {
        let [p, n] = items(o)? else { return None };
        Some((if *p == f::Py_None() { None } else { Some(self.s(*p)?) }, self.s(*n)?))
    }
    unsafe fn def(&mut self, d: O) -> Option<Def> {
        if f::PyDict_Check(d) == 0 {
            return None;
        }
        let kw = self.s(key(d, c"kw")?)?;
        let mut out = Def {
            kw,
            name: self.s(key(d, c"name")?)?,
            pkg: None,
            bank: match key(d, c"macro_bank") {
                Some(b) => Some(self.pair(b)?),
                None => None,
            },
            line: 0,
            natures: None,
            slots: [vec![], vec![]],
            clauses: vec![],
            unparsed: vec![],
            skipped: vec![],
            macros: vec![],
            dynamic: vec![],
            inserts: vec![],
        };
        if let Some(v) = key(d, c"natures") {
            let mut n = Vec::new();
            for x in items(v)? {
                let (p, c) = self.pair(*x)?;
                n.push((p.unwrap_or("".into()), c))
            }
            out.natures = Some(n)
        }
        let slots = key(d, c"slots")?;
        if f::PyDict_Size(slots) != 2 {
            return None;
        }
        for (i, sec) in [c"class", c"instance"].iter().enumerate() {
            for s in items(key(slots, sec)?)? {
                if key(*s, c"refusal").is_some() {
                    return None;
                }
                let init = self.opt(key(*s, c"init"))?;
                let body = self.opt(key(*s, c"body"))?;
                let attribute = f::PyObject_IsTrue(key(*s, c"attribute")?) == 1;
                out.slots[i].push(SlotD { name: self.s(key(*s, c"name")?)?, init, body, attribute })
            }
        }
        for c in items(key(d, c"clauses")?)? {
            if key(*c, c"refusal").is_some() {
                return None;
            }
            let sec = match utf8(key(*c, c"section")?)? {
                "class" => Sec::Class,
                "instance" => Sec::Instance,
                "local" => Sec::Local,
                _ => return None,
            };
            let role = match utf8(key(*c, c"role")?)? {
                "primary" => Role::Primary,
                "before" => Role::Before,
                "after" => Role::After,
                _ => return None,
            };
            let method = match utf8(key(*c, c"kind")?)? {
                "method" => true,
                "local" => false,
                _ => return None,
            };
            let head = self.all(key(*c, c"head")?)?;
            let body = self.opt(key(*c, c"body"))?;
            out.clauses.push(ClauseD { sec, role, method, name: self.s(key(*c, c"name")?)?, head, body })
        }
        if let Some(v) = key(d, c"macros") {
            out.macros = self.all(v)?
        }
        for x in key(d, c"dynamic").map_or(Some(&[][..]), |v| items(v))? {
            let [n, a] = items(*x)? else { return None };
            out.dynamic.push((self.s(*n)?, int_of(*a)?))
        }
        for x in key(d, c"inserts").map_or(Some(&[][..]), |v| items(v))? {
            let [a, b, c] = items(*x)? else { return None };
            out.inserts.push((self.s(*a)?, self.s(*b)?, self.term(*c)?))
        }
        Some(out)
    }
}
/// esplex.OPS
unsafe fn ops_from(d: O) -> Option<Ops> {
    let mut t = HashMap::default();
    if f::PyDict_Check(d) == 0 {
        return None;
    }
    let (mut i, mut k, mut v) = (0, null_mut(), null_mut());
    while f::PyDict_Next(d, &mut i, &mut k, &mut v) != 0 {
        let mut o: Op = [None, None, None];
        let ps = items(v)?;
        if ps.len() != 3 {
            return None;
        }
        for (o, p) in o.iter_mut().zip(ps) {
            if *p != f::Py_None() {
                let [t, n] = items(*p)? else { return None };
                let t = utf8(*t)?;
                *o = Some((t.to_string(), int_of(*n)?))
            }
        }
        if o[1].as_ref().is_some_and(|x| x.0.len() != 3) {
            return None;
        }
        t.insert(utf8(k)?.to_string(), o);
    }
    Some(Ops::new(t))
}
unsafe fn known_from(d: O) -> Option<HashMap<S, S>> {
    let mut t = HashMap::default();
    if d == f::Py_None() {
        return Some(t);
    }
    if f::PyDict_Check(d) == 0 {
        return None;
    }
    let (mut i, mut k, mut v) = (0, null_mut(), null_mut());
    while f::PyDict_Next(d, &mut i, &mut k, &mut v) != 0 {
        t.insert(utf8(k)?.into(), utf8(v)?.into());
    }
    Some(t)
}
/// espc.WITNESSED: {(class, two hex digits): mnemonic}
unsafe fn witnessed_from(d: O) -> Option<([[bool; 256]; 2], bool)> {
    let (mut w, mut atoms) = ([[false; 256]; 2], 0);
    if f::PyDict_Check(d) == 0 {
        return None;
    }
    let (mut i, mut k, mut v) = (0, null_mut(), null_mut());
    while f::PyDict_Next(d, &mut i, &mut k, &mut v) != 0 {
        let [c, op] = items(k)? else { return None };
        match (utf8(*c)?, utf8(*op)?) {
            ("atom", "get" | "unify" | "put") => atoms += 1,
            (c @ ("pmi" | "blt"), op) => {
                // as '%02x' writes it
                if let (2, Ok(n)) = (op.len(), usize::from_str_radix(op, 16)) {
                    if !op.bytes().any(|b| b.is_ascii_uppercase()) {
                        w[(c == "blt") as usize][n] = true
                    }
                }
            }
            _ => {}
        }
    }
    Some((w, atoms == 3))
}
/// espc.jis_code of the characters of S not met before
unsafe fn learn(s: &str) -> R<()> {
    let m = (*addr_of_mut!(JIS)).get_or_insert_with(HashMap::default);
    for c in s.chars().filter(|c| !c.is_ascii()) {
        if m.contains_key(&c) {
            continue;
        }
        let o = pystr(&c.to_string());
        let r = f::PyObject_CallOneArg(JIS_CODE, o);
        dec(o);
        let v = if r.is_null() {
            let e = f::PyErr_GetRaisedException();
            let d = f::PyObject_GetAttrString(e, c"detail".as_ptr());
            dec(e);
            let s = if d.is_null() { None } else { utf8(d).map(|s| s.to_string()) };
            xdec(d);
            f::PyErr_Clear();
            Err(s.unwrap_or_default())
        } else {
            let n = int_of(r).unwrap_or(0) as u16;
            dec(r);
            Ok(n)
        };
        m.insert(c, v);
    }
    Ok(())
}
unsafe fn learn_defs(names: &From) -> R<()> {
    for s in names.names.values() {
        learn(s)?
    }
    Ok(())
}

// --------------------------------------------------------------- to Python
#[derive(Default)]
struct To {
    /// one Python string for each of ours
    names: HashMap<usize, O>,
}
impl Drop for To {
    fn drop(&mut self) {
        for o in self.names.values() {
            unsafe { dec(*o) }
        }
    }
}
impl To {
    /// a new reference
    unsafe fn s(&mut self, s: &S) -> O {
        let k = s.as_ptr() as usize;
        // an empty string's address is not its own
        if s.is_empty() {
            return pystr("");
        }
        inc(*self.names.entry(k).or_insert_with(|| {
            let mut o = pystr(s);
            f::PyUnicode_InternInPlace(&mut o);
            o
        }))
    }
    unsafe fn term(&mut self, t: &Node) -> O {
        let one = |c: &mut Self, k: &'static str, s: &S| vec![inc(name(k)), c.s(s)];
        let mut paren = false;
        let mut v = match &t.n {
            N::Var(s) => one(self, "var", s),
            N::Num(s) => one(self, "num", s),
            N::Str(s) => one(self, "str", s),
            N::Atom(s) => one(self, "atom", s),
            N::Qatom(s) => one(self, "qatom", s),
            N::Cmp(g, a, p) => {
                paren = *p;
                vec![inc(name("cmp")), self.s(g), self.all(a)]
            }
            N::List(a, u) => vec![inc(name("list")), self.all(a), self.opt(u)],
            N::Brace(u) => vec![inc(name("brace")), self.term(u)],
        };
        if let Some(l) = t.line {
            v.push(mkint(l))
        }
        let l = list(v);
        if paren {
            let p = f::PyObject_CallOneArg(PAREN, l);
            dec(l);
            return p;
        }
        l
    }
    unsafe fn all(&mut self, a: &[P]) -> O {
        list(a.iter().map(|x| self.term(x)).collect())
    }
    unsafe fn opt(&mut self, t: &Option<P>) -> O {
        match t {
            Some(t) => self.term(t),
            None => inc(f::Py_None()),
        }
    }
    unsafe fn named(&mut self, n: &Named) -> O {
        let p = match &n.0 {
            Some(p) => self.s(p),
            None => inc(f::Py_None()),
        };
        tup(&[p, self.s(&n.1)])
    }
    unsafe fn def(&mut self, d: &Def, file: O) -> O {
        let o = f::PyDict_New();
        let slots = f::PyDict_New();
        for (i, k) in ["class", "instance"].iter().enumerate() {
            let mut v = Vec::new();
            for s in &d.slots[i] {
                v.push(dict(&[
                    ("name", self.s(&s.name)),
                    ("init", self.opt(&s.init)),
                    ("body", self.opt(&s.body)),
                    ("attribute", f::PyBool_FromLong(s.attribute as _)),
                ]))
            }
            put(slots, k, list(v))
        }
        let mut cs = Vec::new();
        for c in &d.clauses {
            let sec = match c.sec {
                Sec::Class => "class",
                Sec::Instance => "instance",
                Sec::Local => "local",
            };
            let role = match c.role {
                Role::Primary => "primary",
                Role::Before => "before",
                Role::After => "after",
            };
            cs.push(dict(&[
                ("section", inc(name(sec))),
                ("role", inc(name(role))),
                ("kind", inc(name(if c.method { "method" } else { "local" }))),
                ("name", self.s(&c.name)),
                ("head", self.all(&c.head)),
                ("body", self.opt(&c.body)),
            ]))
        }
        put(o, "name", self.s(&d.name));
        put(o, "pkg", d.pkg.as_ref().map_or(inc(f::Py_None()), |p| self.s(p)));
        put(o, "kw", self.s(&d.kw));
        put(o, "macro_bank", d.bank.as_ref().map_or(inc(f::Py_None()), |b| self.named(b)));
        put(o, "file", inc(file));
        put(o, "line", mkint(d.line));
        let n = match &d.natures {
            None => inc(f::Py_None()),
            Some(v) => list(v.iter().map(|(p, c)| tup(&[self.s(p), self.s(c)])).collect()),
        };
        put(o, "natures", n);
        put(o, "slots", slots);
        put(o, "clauses", list(cs));
        put(o, "unparsed", list(d.unparsed.iter().map(|(l, s)| tup(&[mkint(*l), pystr(s)])).collect()));
        put(o, "skipped", list(d.skipped.iter().map(|(k, s)| tup(&[pystr(k), self.s(s)])).collect()));
        put(o, "macros", self.all(&d.macros));
        if !d.dynamic.is_empty() {
            put(o, "dynamic", list(d.dynamic.iter().map(|(s, n)| tup(&[self.s(s), mkint(*n)])).collect()))
        }
        if !d.inserts.is_empty() {
            let v = d.inserts.iter().map(|(a, b, c)| tup(&[self.s(a), self.s(b), self.term(c)])).collect();
            put(o, "inserts", list(v))
        }
        o
    }
    unsafe fn pool(&mut self, t: &Pt) -> O {
        let two = |k: &'static str, v: O| tup(&[inc(name(k)), v]);
        match t {
            Pt::Atom(s) => two("atom", self.s(s)),
            Pt::Str(s) => two("str", self.s(s)),
            Pt::Str8(b) => two("str8", tup(&b.iter().map(|c| mkint(*c as i64)).collect::<Vec<_>>())),
            Pt::Class(s) => two("classref", self.s(s)),
            Pt::Int(v) => two("int", mkint(*v as i64)),
            Pt::Flt(v) => two("flt", mkint(*v as i64)),
            Pt::Code(v) => two("code", mkint(*v as i64)),
            Pt::Vec(a) => two("vec", list(a.iter().map(|x| self.pool(x)).collect())),
            Pt::List(..) => {
                // a long list is not gone down by recursion
                let (mut v, mut t) = (Vec::new(), t);
                while let Pt::List(a, d) = t {
                    v.push(self.pool(a));
                    t = d
                }
                let mut o = self.pool(t);
                for a in v.into_iter().rev() {
                    o = tup(&[inc(name("list")), a, o])
                }
                o
            }
            Pt::CodePred(s, n) => two("codepred", tup(&[self.s(s), mkint(*n as i64)])),
        }
    }
    unsafe fn names(&mut self, v: &[S]) -> O {
        list(v.iter().map(|s| self.s(s)).collect())
    }
    /// a Template's attributes
    unsafe fn template(&mut self, t: &Tmpl, source: O) -> R<O> {
        let o = f::PyDict_New();
        let mut by: [Vec<O>; 3] = [vec![], vec![], vec![]];
        let mut ps = Vec::new();
        for p in &t.preds {
            let cells = list(p.cells.iter().map(|c| tup(&c.map(|x| mkint(x as i64)))).collect());
            let (n, a, k) = &p.key;
            let args = [
                self.s(n),
                mkint(*a as i64),
                mkint(*k as i64),
                mkint(0),
                mkint(p.off as i64),
                cells,
                self.s(&t.label),
            ];
            let x = make(lib().pred, &args)?;
            ps.push(x);
            match k {
                0x25..=0x27 => by[0].push(inc(x)),
                0x35..=0x37 => by[1].push(inc(x)),
                0x11 | 0x12 => by[2].push(inc(x)),
                _ => {}
            }
        }
        for (k, v) in ["class_preds", "instance_preds", "locals"].iter().zip(by) {
            put(o, k, list(v))
        }
        for (i, k) in ["class_slots", "instance_slots"].iter().enumerate() {
            let mut v = Vec::new();
            for s in &t.slots[i] {
                let init = match &s.init {
                    Init::Code(p) => tup(&[inc(name("code")), p.map_or(inc(f::Py_None()), |p| inc(ps[p]))]),
                    Init::Is(q) => tup(&[inc(name("is")), self.s(q)]),
                    Init::Const(c) => {
                        let x = match c {
                            Pt::Int(n) => mkint(*n as i32 as i64),
                            Pt::Flt(n) => mkint(*n as i64),
                            Pt::Atom(s) | Pt::Str(s) => self.s(s),
                            c => self.pool(c),
                        };
                        tup(&[inc(name("const")), x])
                    }
                };
                let term = s.term.as_ref().map_or(inc(f::Py_None()), |t| self.pool(t));
                v.push(make(lib().slot, &[self.s(&s.name), mkint(s.flag as i64), init, term])?)
            }
            put(o, k, list(v))
        }
        for p in ps {
            dec(p)
        }
        let (pkg, short) = t.cid.split_once("##").unwrap_or(("", &t.cid));
        put(o, "package", pystr(pkg));
        put(o, "name", pystr(short));
        put(o, "id", self.s(&t.cid));
        put(o, "natures", self.names(&t.natures));
        put(o, "refs", self.names(&t.refs));
        let mut un: Vec<S> = t.natures.iter().filter(|x| **x != t.cid).cloned().collect();
        un.extend(t.refs.iter().filter(|r| !t.natures.contains(r)).cloned());
        put(o, "union", self.names(&un));
        put(o, "stamp", tup(&[mkint(0), mkint(0)]));
        put(o, "symbols", self.names(&t.symbols));
        put(o, "origin", pystr("espc"));
        for k in ["failures", "unreferenced_headers", "dynamic"] {
            put(o, k, list(vec![]))
        }
        put(o, "extra", inc(f::Py_None()));
        put(o, "pool", list(t.pool.iter().map(|x| self.pool(x)).collect()));
        let mut v = Vec::new();
        for ((n, a, k), c, d) in &t.refusals {
            let k = k.map_or_else(|| pystr("slot"), |k| mkint(k as i64));
            v.push(tup(&[tup(&[self.s(n), mkint(*a as i64), k]), pystr(c), pystr(d)]))
        }
        put(o, "refusals", list(v));
        let d = f::PyDict_New();
        for (k, v) in &t.or_path {
            let (k, v) = (self.s(k), self.s(v));
            f::PyDict_SetItem(d, k, v);
            dec(k);
            dec(v)
        }
        put(o, "or_path", d);
        put(o, "source", source);
        Ok(o)
    }
}
unsafe fn put(d: O, k: &str, v: O) {
    let k = pystr(k);
    f::PyDict_SetItem(d, k, v);
    dec(k);
    dec(v)
}
unsafe fn dict(v: &[(&'static str, O)]) -> O {
    let d = f::PyDict_New();
    for (k, x) in v {
        f::PyDict_SetItem(d, name(k), *x);
        dec(*x)
    }
    d
}

// ------------------------------------------------------------ the functions
unsafe fn args<const K: usize>(a: O) -> Option<[O; K]> {
    items(a)?.try_into().ok()
}
/// FUN(A) in `deep`'s thread, which has the interpreter meanwhile: its
/// result, None for none, or its exception
unsafe fn apart(a: O, fun: unsafe fn(O) -> R<Option<O>>) -> O {
    let me = f::PyEval_SaveThread();
    let (r, e) = deep(|| {
        let g = f::PyGILState_Ensure();
        let r = match fun(a) {
            Ok(Some(o)) => (o, null_mut()),
            Ok(None) => (inc(f::Py_None()), null_mut()),
            Err(_) => (null_mut(), f::PyErr_GetRaisedException()),
        };
        f::PyGILState_Release(g);
        r
    });
    f::PyEval_RestoreThread(me);
    if !e.is_null() {
        f::PyErr_SetRaisedException(e)
    }
    r
}
/// esp_parse(text, operators, path) -> (class definitions, items not
/// parsed)
unsafe extern "C" fn m_parse(_o: O, a: O) -> O {
    apart(a, |a| {
        let Some([t, ops, path]) = args(a) else { return Ok(None) };
        let (Some(t), Some(ops)) = (utf8(t), ops_from(ops)) else { return Ok(None) };
        let Ok((defs, nerr)) = definitions(t, &ops) else { return Ok(None) };
        let mut to = To::default();
        let l = list(defs.iter().map(|d| to.def(d, path)).collect());
        Ok(Some(tup(&[l, mkint(nerr)])))
    })
}
/// what is compiled from: esp_compile's arguments after its first
struct How {
    package: S,
    known: HashMap<S, S>,
    counters: (i64, i64),
    fixed: &'static Fixed,
}
/// what is the same at every call, read once: from these objects, kept
struct Fixed {
    from: [O; 3],
    sizes: [isize; 2],
    witnessed: [[bool; 256]; 2],
    lowered: Vec<ClauseD>,
}
static mut FIXED: Option<&'static Fixed> = None;
unsafe fn fixed(w: O, low: O, base: O) -> Option<&'static Fixed> {
    let sizes = [f::PyDict_Size(w), f::PyDict_Size(base)];
    let had = *addr_of_mut!(FIXED);
    if let Some(x) = had.filter(|x| x.from == [w, low, base] && x.sizes == sizes) {
        return Some(x);
    }
    let (witnessed, atoms) = witnessed_from(w)?;
    let d = definitions(utf8(low)?, &ops_from(base)?).ok()?.0;
    if !atoms {
        return None;
    }
    let from = [inc(w), inc(low), inc(base)];
    let x: &'static Fixed = Box::leak(Box::new(Fixed { from, sizes, witnessed, lowered: d.first()?.clauses.clone() }));
    FIXED = Some(x);
    Some(x)
}
/// (package, known, espc.WITNESSED, the two counters, espc.LOWERED_TEXT,
/// esplex.BASE_OPS)
unsafe fn how(a: &[O]) -> Option<How> {
    let [package, known, w, serial, anon, low, base] = a else { return None };
    Some(How {
        package: utf8(*package)?.into(),
        known: known_from(*known)?,
        counters: (int_of(*serial)?, int_of(*anon)?),
        fixed: fixed(*w, *low, *base)?,
    })
}
/// -> ([a template's attributes, or (class, construct, detail)], the
/// counters after)
unsafe fn compiled(defs: Vec<Def>, h: How, source: impl Fn(usize) -> O) -> R<Option<O>> {
    let jis = &*(*addr_of_mut!(JIS)).get_or_insert_with(HashMap::default);
    let How { package, known, counters, fixed } = h;
    let mut u = Unit::new(package, known, &defs, jis, &fixed.witnessed, &fixed.lowered, counters);
    let made = compile_classes(&mut u);
    let (serial, anon) = (u.serial, u.anon);
    match &made {
        Err(_) => Ok(None),
        Ok(v) => {
            let mut to = To::default();
            let l = f::PyList_New(0);
            let mut bad = false;
            for m in v {
                let x = match m {
                    Ok(t) => to.template(t, source(t.def)),
                    Err((n, c, d)) => Ok(tup(&[to.s(n), pystr(c), pystr(d)])),
                };
                match x {
                    Ok(x) => {
                        f::PyList_Append(l, x);
                        dec(x)
                    }
                    Err(_) => {
                        bad = true;
                        break;
                    }
                }
            }
            if bad {
                dec(l);
                Err(Exc)
            } else {
                Ok(Some(tup(&[l, mkint(serial), mkint(anon)])))
            }
        }
    }
}
/// esp_compile(definitions, package, ...): espc.compile_classes
unsafe extern "C" fn m_compile(_o: O, a: O) -> O {
    apart(a, |a| {
        let Some([d, rest @ ..]) = items(a) else { return Ok(None) };
        let (Some(ds), Some(h)) = (items(*d), how(rest)) else { return Ok(None) };
        let mut from = From { names: HashMap::default() };
        let Some(defs) = ds.iter().map(|d| from.def(*d)).collect::<Option<Vec<_>>>() else { return Ok(None) };
        learn_defs(&from)?;
        let none = || inc(f::Py_None());
        compiled(defs, h, |i| {
            tup(&[key(ds[i], c"file").map_or_else(none, |x| inc(x)), key(ds[i], c"line").map_or_else(none, |x| inc(x))])
        })
    })
}
/// esp_compile_text(text, operators, path, package, ...): espc.compile_text,
/// when it has nothing to refuse in the text
unsafe extern "C" fn m_compile_text(_o: O, a: O) -> O {
    apart(a, |a| {
        let Some([t, ops, path, rest @ ..]) = items(a) else { return Ok(None) };
        let (Some(t), Some(ops), Some(h)) = (utf8(*t), ops_from(*ops), how(rest)) else { return Ok(None) };
        let Ok((defs, nerr)) = definitions(t, &ops) else { return Ok(None) };
        let lost = |c: &ClauseD| {
            matches!(&*c.name, "," | ";" | "->" | "|") || &*c.name == "\\+" && c.head.len() == 1
        };
        if nerr != 0 || defs.iter().any(|d| !d.unparsed.is_empty() || d.clauses.iter().any(lost)) {
            return Ok(None);
        }
        learn(t)?;
        let lines: Vec<i64> = defs.iter().map(|d| d.line).collect();
        compiled(defs, h, |i| tup(&[inc(*path), mkint(lines[i])]))
    })
}
/// the character of a JIS X 0208 pair, by its two bytes, as Python's
/// euc_jp decodes it: 1 none, 0 not asked yet
static mut PAIRS: [u32; 1 << 14] = [0; 1 << 14];
unsafe fn pair(a: u8, b: u8) -> Option<char> {
    let at = addr_of_mut!(PAIRS[(a as usize) << 7 | b as usize]);
    if *at == 0 {
        let e = [a as i8 | -128, b as i8 | -128];
        let o = f::PyUnicode_Decode(e.as_ptr() as *const _, 2, c"euc_jp".as_ptr(), c"strict".as_ptr());
        *at = 1;
        if o.is_null() {
            f::PyErr_Clear()
        } else {
            if let Some(c) = utf8(o).and_then(|s| s.chars().next()) {
                *at = c as u32
            }
            dec(o)
        }
    }
    if *at == 1 {
        None
    } else {
        char::from_u32(*at)
    }
}
/// jis_decode(bytes): esplex.jis_decode
unsafe extern "C" fn m_jis_decode(_o: O, a: O) -> O {
    if f::PyBytes_Check(a) == 0 {
        return inc(f::Py_None());
    }
    let r = std::slice::from_raw_parts(f::PyBytes_AsString(a) as *const u8, f::PyBytes_Size(a) as usize);
    let (mut out, mut i, n, mut mode, mut bad) = (String::with_capacity(r.len()), 0, r.len(), b'a', 0);
    let second = |i: usize| r.get(i + 1).copied().filter(|c| (0x21..0x7f).contains(c));
    while i < n {
        let b = r[i];
        if b == 0x1b && i + 2 < n {
            let (m, k) = match &r[i + 1..i + 3] {
                b"(B" | b"(J" | b"(H" => (b'a', 3),
                b"$@" | b"$B" => (b'k', 3),
                b"(I" => (b'h', 3),
                b"$(" if i + 3 < n => (b'k', 4),
                _ => (mode, 0),
            };
            if k > 0 {
                mode = m;
                i += k;
                continue;
            }
        }
        i += 1;
        if b == b'\n' || b == b'\r' {
            out.push(b as char)
        } else if let (b'k', b'~', Some(b'~')) = (mode, b, second(i - 1)) {
            // the code's last cell: layout, a full-width blank
            out.push('\u{3000}');
            i += 1
        } else if mode == b'k' && (b == 1 || b == 2) && i < n {
            // a user's own code 0x01xx, 0x02xx (esplex.PUA_USER)
            out.push(char::from_u32(0xe800 + ((b as u32) << 8) + r[i] as u32).unwrap());
            i += 1
        } else if let (b'k', 0x21..=0x7e, Some(c)) = (mode, b, second(i - 1)) {
            let c = pair(b, c);
            bad += c.is_none() as i64;
            out.push(c.unwrap_or('\u{3013}'));
            i += 1
        } else if mode == b'h' && (0x21..0x60).contains(&b) {
            out.push(char::from_u32(0xff61 + b as u32 - 0x21).unwrap())
        } else if let (b'a', 0xfe, Some(c)) = (mode, b, second(i - 1)) {
            // the PSI's row 0x7E (esplex.PUA_7E)
            out.push(char::from_u32(0xe000 + c as u32).unwrap());
            i += 1
        } else if b >= 0x80 {
            out.push('\u{3013}');
            bad += 1
        } else {
            out.push(b as char)
        }
    }
    tup(&[pystr(&out), mkint(bad)])
}
/// esp_init(esplex.Paren, espc.jis_code)
unsafe extern "C" fn m_init(_o: O, a: O) -> O {
    let Some([p, j]) = args(a) else {
        type_err(c"esp_init(Paren, jis_code)");
        return null_mut();
    };
    PAREN = inc(p);
    JIS_CODE = inc(j);
    inc(f::Py_None())
}
pub fn methods() -> Vec<f::PyMethodDef> {
    use crate::state::meth;
    vec![
        meth(c"esp_init", m_init, f::METH_VARARGS),
        meth(c"jis_decode", m_jis_decode, f::METH_O),
        meth(c"esp_parse", m_parse, f::METH_VARARGS),
        meth(c"esp_compile", m_compile, f::METH_VARARGS),
        meth(c"esp_compile_text", m_compile_text, f::METH_VARARGS),
    ]
}
