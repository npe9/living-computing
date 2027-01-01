//! ESP classes to KL0 cells: psi/espc.py compile_classes (OURS), over
//! esp.rs's definitions.  No Python here.  psi/espc.py is the reference and
//! says why each thing is as it is; a function here has its name there.
//! What is not written here is `E::Bail`: espc.py is to compile the unit.
use crate::esp::*;
use std::rc::Rc;

pub enum E {
    /// espc.CompileRefusal(construct, detail)
    Refuse(String, String),
    Bail,
}
impl From<Bail> for E {
    fn from(_: Bail) -> E {
        E::Bail
    }
}
pub type Q<X> = Result<X, E>;
fn refuse<X>(c: impl Into<String>, d: impl Into<String>) -> Q<X> {
    Err(E::Refuse(c.into(), d.into()))
}

// --------------------------------------------------------------- characters
/// espc.jis_code of each character met outside ASCII
pub type Jis = HashMap<char, Result<u16, String>>;
fn jis_code(j: &Jis, c: char) -> Q<u16> {
    if c.is_ascii_alphanumeric() {
        return Ok(0x2300 | c as u16);
    }
    if c == '\n' {
        return Ok(10);
    }
    if c.is_ascii() {
        return match crate::ptf::unpunct(c) {
            Some(b) => Ok(0x2100 | b),
            None => refuse("character", format!("no two-byte JIS code for {}", repr(&c.to_string()))),
        };
    }
    match j.get(&c) {
        Some(Ok(v)) => Ok(*v),
        Some(Err(e)) => refuse("character", e.clone()),
        None => Err(E::Bail),
    }
}
fn jis_text(j: &Jis, s: &str) -> Q<S> {
    let w = s.chars().map(|c| jis_code(j, c)).collect::<Q<Vec<u16>>>()?;
    Ok(crate::ptf::text(&w).into())
}
fn atom_text(j: &Jis, s: &S) -> Q<S> {
    if s.is_ascii() {
        return Ok(s.clone());
    }
    match jis_text(j, s) {
        Err(E::Refuse(..)) => Ok(s.clone()),
        r => r,
    }
}

// ------------------------------------------------------------------ values
type VP = Rc<V>;
enum Nm {
    Name(S),
    Val(VP),
}
enum V {
    Var(S),
    Void,
    Atom(S),
    Int(i128),
    Flt(f64),
    Str(S),
    /// an 8-bit string
    Str8(Vec<u8>),
    Class(S),
    List(Vec<VP>, VP),
    Vec(Vec<VP>),
    Slot(VP, Nm),
    Arith(&'static str, VP, VP),
    /// hoist_slots's
    Reg(usize),
    CodePred(S, usize),
}
impl V {
    fn kind(&self) -> &'static str {
        match self {
            V::Var(_) => "var",
            V::Void => "void",
            V::Atom(_) => "atom",
            V::Int(_) => "int",
            V::Flt(_) => "flt",
            V::Str(_) => "str",
            V::Str8(_) => "str8",
            V::Class(_) => "class",
            V::List(..) => "list",
            V::Vec(_) => "vec",
            V::Slot(..) => "slot",
            V::Arith(..) => "arith",
            V::Reg(_) => "reg",
            V::CodePred(..) => "codepred",
        }
    }
    fn var(&self) -> Option<&S> {
        match self {
            V::Var(s) => Some(s),
            _ => None,
        }
    }
    fn is_empty_brace(&self) -> bool {
        matches!(self, V::Atom(s) if &**s == "{}")
    }
    fn computed(&self) -> bool {
        matches!(self, V::Slot(..) | V::Arith(..))
    }
    fn small(&self) -> Option<i64> {
        match self {
            V::Int(v) if (0..0x8000).contains(v) => Some(*v as i64),
            _ => None,
        }
    }
}
fn ground(v: &V) -> bool {
    match v {
        V::Atom(_) | V::Int(_) | V::Str(_) | V::Str8(_) | V::Class(_) | V::Flt(_) => true,
        V::List(a, t) => a.iter().all(|x| ground(x)) && ground(t),
        V::Vec(a) => a.iter().all(|x| ground(x)),
        _ => false,
    }
}
/// a constant of the pool, as kl0.build reads it
#[derive(Clone, PartialEq, Eq, Hash)]
pub enum Pt {
    Atom(S),
    Int(u32),
    Str(S),
    Str8(Vec<u8>),
    Class(S),
    Flt(u32),
    Vec(Vec<Pt>),
    List(Box<Pt>, Box<Pt>),
    CodePred(S, usize),
    Code(u32),
}
fn flt_bits(x: f64) -> Q<u32> {
    let y = x as f32;
    if y.is_infinite() && x.is_finite() {
        return Err(E::Bail);
    }
    Ok(y.to_bits())
}
fn pool_term(v: &V) -> Q<Pt> {
    Ok(match v {
        V::Atom(s) => Pt::Atom(s.clone()),
        V::Int(v) => Pt::Int(*v as u32),
        V::Str(s) => Pt::Str(s.clone()),
        V::Str8(b) => Pt::Str8(b.clone()),
        V::Class(s) => Pt::Class(s.clone()),
        V::Flt(x) => Pt::Flt(flt_bits(*x)?),
        V::Vec(a) => Pt::Vec(a.iter().map(|x| pool_term(x)).collect::<Q<_>>()?),
        V::List(a, t) => {
            let mut out = pool_term(t)?;
            for x in a.iter().rev() {
                out = Pt::List(Box::new(pool_term(x)?), Box::new(out));
            }
            out
        }
        _ => return refuse("pool", format!("not a constant: '{}'", v.kind())),
    })
}
/// a Counter: names in the order they are first met
type Count = Vec<(S, i64)>;
fn add_to(c: &mut Count, s: &S, n: i64) {
    match c.iter_mut().find(|x| x.0 == *s) {
        Some(x) => x.1 += n,
        None => c.push((s.clone(), n)),
    }
}
fn value_vars(v: &V, acc: &mut Count) {
    match v {
        V::Var(s) => add_to(acc, s, 1),
        V::List(a, t) => {
            a.iter().for_each(|x| value_vars(x, acc));
            value_vars(t, acc)
        }
        V::Vec(a) => a.iter().for_each(|x| value_vars(x, acc)),
        V::Slot(o, n) => {
            value_vars(o, acc);
            if let Nm::Val(n) = n {
                value_vars(n, acc)
            }
        }
        V::Arith(_, a, b) => {
            value_vars(a, acc);
            value_vars(b, acc)
        }
        _ => {}
    }
}
/// the variable S is in V outside an expression or slot read
fn plain_in(s: &S, v: &V) -> bool {
    match v {
        V::Var(x) => x == s,
        V::Vec(a) => a.iter().any(|x| plain_in(s, x)),
        V::List(a, t) => a.iter().any(|x| plain_in(s, x)) || plain_in(s, t),
        _ => false,
    }
}
fn vcount(vals: &[&VP]) -> Count {
    let mut c = Vec::new();
    vals.iter().for_each(|v| value_vars(v, &mut c));
    c
}

// ------------------------------------------------------------ source terms
fn cmp(f: &str, a: Vec<P>, line: Option<i64>) -> P {
    node(N::Cmp(f.into(), a, false), line)
}
/// the kind and payload of a term, for a message
fn kind_of(t: &Node) -> &'static str {
    match &t.n {
        N::Var(_) => "var",
        N::Num(_) => "num",
        N::Str(_) => "str",
        N::Atom(_) => "atom",
        N::Qatom(_) => "qatom",
        N::Cmp(..) => "cmp",
        N::List(..) => "list",
        N::Brace(_) => "brace",
    }
}
fn is_var(t: &Node) -> Option<&S> {
    match &t.n {
        N::Var(s) if &**s != "_" => Some(s),
        _ => None,
    }
}
fn flat_vector(t: &P) -> Vec<P> {
    fn go(t: &P, out: &mut Vec<P>) {
        match &t.n {
            N::Cmp(f, a, false) if &**f == "," && a.len() == 2 => {
                go(&a[0], out);
                go(&a[1], out)
            }
            _ => out.push(t.clone()),
        }
    }
    let mut v = Vec::new();
    go(t, &mut v);
    v
}
fn alternatives(t: &P) -> Vec<P> {
    let (mut out, mut t) = (Vec::new(), t.clone());
    while let Some(a) = t.is(";", 2) {
        out.push(a[0].clone());
        let n = a[1].clone();
        t = n;
    }
    out.push(t);
    out
}
fn if_then(t: &P) -> P {
    match t.is("->", 2) {
        Some(a) => cmp(",", vec![a[0].clone(), cmp(",", vec![atom("!", None), a[1].clone()], None)], None),
        None => t.clone(),
    }
}
/// a goal under back-quotes: the goal
fn unquoted_goal(t: &P) -> P {
    let mut t = t.clone();
    while let Some(("`" | "``", [a])) = t.cmp() {
        let a = a.clone();
        t = a
    }
    t
}
const CONTROL: [&str; 6] = [",", ";", "->", "$repeat", "not", "\\+"];
const NEVER_BOUND_OPS: [&str; 3] = ["==", "\\==", "=\\="];
/// each occurrence of a never-bound variable that the clause writes only as
/// a side of identity tests under a name of its own
fn split_never_bound(head: &[P], body: &P) -> P {
    fn other_of(t: &Node, other: &mut HashSet<S>) {
        other.extend(vars_of(t))
    }
    fn walk(t: &P, tests: &mut Count, other: &mut HashSet<S>) {
        match t.cmp() {
            Some((f, a)) if CONTROL.contains(&f) => a.iter().for_each(|x| walk(x, tests, other)),
            Some((f, [a, b])) if NEVER_BOUND_OPS.contains(&f) => {
                for (x, y) in [(a, b), (b, a)] {
                    match is_var(x) {
                        Some(s) if !vars_of(y).contains(s) => add_to(tests, s, 1),
                        _ => other_of(x, other),
                    }
                }
            }
            _ => other_of(t, other),
        }
    }
    fn put(t: &P, names: &[S], count: &mut Count) -> P {
        match &t.n {
            N::Cmp(f, a, paren) if CONTROL.contains(&&**f) => {
                let v: Vec<P> = a.iter().map(|x| put(x, names, count)).collect();
                if v.iter().zip(a).all(|(x, y)| Rc::ptr_eq(x, y)) {
                    return t.clone();
                }
                node(N::Cmp(f.clone(), v, *paren), t.line)
            }
            N::Cmp(f, a, _) if a.len() == 2 && NEVER_BOUND_OPS.contains(&&**f) => {
                let v: Vec<P> = a
                    .iter()
                    .map(|x| match is_var(x) {
                        Some(s) if names.contains(s) => {
                            add_to(count, s, 1);
                            let k = count.iter().find(|c| c.0 == *s).unwrap().1;
                            node(N::Var(format!("{s}${k}").into()), x.line)
                        }
                        _ => x.clone(),
                    })
                    .collect();
                if v.iter().zip(a).all(|(x, y)| Rc::ptr_eq(x, y)) {
                    return t.clone();
                }
                node(N::Cmp(f.clone(), v, false), t.line)
            }
            _ => t.clone(),
        }
    }
    let (mut tests, mut other) = (Vec::new(), HashSet::default());
    head.iter().for_each(|h| other_of(h, &mut other));
    walk(body, &mut tests, &mut other);
    let names: Vec<S> = tests.into_iter().filter(|x| x.1 > 1 && !other.contains(&x.0)).map(|x| x.0).collect();
    if names.is_empty() {
        return body.clone();
    }
    put(body, &names, &mut Vec::new())
}
fn expand_not(t: &P) -> P {
    match t.cmp() {
        Some(("not" | "\\+", [g])) => {
            let (g, l) = (expand_not(g), t.line);
            let cut = cmp(",", vec![atom("!", l), atom("fail", l)], l);
            cmp(";", vec![cmp(",", vec![g, cut], l), atom("true", l)], l)
        }
        Some((f @ ("," | ";" | "->"), [x, y])) => {
            let (a, b) = (expand_not(x), expand_not(y));
            if Rc::ptr_eq(&a, x) && Rc::ptr_eq(&b, y) {
                return t.clone();
            }
            cmp(f, vec![a, b], t.line)
        }
        _ => t.clone(),
    }
}
fn split_repeat(t: &P) -> P {
    if let Some((f @ (";" | "->"), [a, b])) = t.cmp() {
        return cmp(f, vec![split_repeat(a), split_repeat(b)], None);
    }
    let chain = |v: Vec<P>| -> P {
        let mut it = v.into_iter().rev();
        let mut r = it.next().unwrap();
        for x in it {
            r = cmp(",", vec![x, r], None);
        }
        r
    };
    let mut gs = flat(t);
    if let Some(i) = gs.iter().position(|g| g.plain_atom().is_some_and(|s| &**s == "repeat")) {
        let mut rest = gs.split_off(i + 1);
        if rest.is_empty() {
            rest.push(atom("true", None));
        }
        gs.pop();
        gs.push(cmp("$repeat", vec![split_repeat(&chain(rest))], None));
        return chain(gs);
    }
    if gs.len() == 1 {
        return t.clone();
    }
    chain(
        gs.iter().map(|g| if matches!(g.cmp(), Some((";" | "->", _))) { split_repeat(g) } else { g.clone() }).collect(),
    )
}
fn vars_into(t: &Node, acc: &mut Vec<S>) {
    match &t.n {
        N::Var(s) => {
            if &**s != "_" && !acc.contains(s) {
                acc.push(s.clone())
            }
        }
        N::Cmp(_, a, _) => a.iter().for_each(|x| vars_into(x, acc)),
        N::List(a, t) => {
            a.iter().for_each(|x| vars_into(x, acc));
            if let Some(t) = t {
                vars_into(t, acc)
            }
        }
        N::Brace(t) => vars_into(t, acc),
        _ => {}
    }
}
fn vars_of(t: &Node) -> Vec<S> {
    let mut v = Vec::new();
    vars_into(t, &mut v);
    v
}

// ------------------------------------------------------------- macro banks
#[derive(PartialEq, Eq, Hash, Clone)]
enum Key {
    Cmp(S, usize),
    Atom(S),
    Num(S),
    Str(S),
    List,
    Brace,
}
fn term_key(t: &Node) -> Option<Key> {
    Some(match &t.n {
        N::Cmp(f, a, _) => Key::Cmp(f.clone(), a.len()),
        N::Atom(s) | N::Qatom(s) => Key::Atom(s.clone()),
        N::Num(s) => Key::Num(s.clone()),
        N::Str(s) => Key::Str(s.clone()),
        N::List(..) => Key::List,
        N::Brace(_) => Key::Brace,
        N::Var(_) => return None,
    })
}
/// a rule's key as a refusal names it
fn key_text(k: &Key) -> String {
    match k {
        Key::Cmp(f, n) => format!("{f}/{n}"),
        Key::Atom(s) | Key::Num(s) | Key::Str(s) => s.to_string(),
        Key::List => "list".into(),
        Key::Brace => "brace".into(),
    }
}
enum Tail {
    Plain,
    When(P),
    /// (by, body): its body is run when it is applied (macros.rs)
    Body(Option<P>, P),
    /// `P => E when G :- Body`
    BodyWhen,
    Other,
}
struct Rule {
    pat: P,
    exp: P,
    tail: Tail,
    bank: S,
}
struct Bank {
    rules: HashMap<Key, Vec<Rc<Rule>>>,
    inserts: Vec<(S, S, S, P)>,
    /// itself and what it inherits, in the order of look-up
    banks: Vec<S>,
}
type Binding = Vec<(S, P)>;
/// equal but for the lines (espc.strip_lines)
fn same(a: &Node, b: &Node) -> bool {
    let all = |x: &[P], y: &[P]| x.len() == y.len() && x.iter().zip(y).all(|(a, b)| same(a, b));
    match (&a.n, &b.n) {
        (N::Var(x), N::Var(y))
        | (N::Num(x), N::Num(y))
        | (N::Str(x), N::Str(y))
        | (N::Atom(x), N::Atom(y))
        | (N::Qatom(x), N::Qatom(y)) => x == y,
        (N::Cmp(f, x, _), N::Cmp(g, y, _)) => f == g && all(x, y),
        (N::List(x, s), N::List(y, t)) => {
            all(x, y)
                && match (s, t) {
                    (None, None) => true,
                    (Some(s), Some(t)) => same(s, t),
                    _ => false,
                }
        }
        (N::Brace(x), N::Brace(y)) => same(x, y),
        _ => false,
    }
}
fn macro_match(p: &Node, t: &P, b: &mut Binding) -> bool {
    if let N::Var(v) = &p.n {
        if &**v == "_" {
            return true;
        }
        return match b.iter().find(|x| x.0 == *v) {
            Some(x) => same(&x.1, t),
            None => {
                b.push((v.clone(), t.clone()));
                true
            }
        };
    }
    match (&p.n, &t.n) {
        (N::Atom(x) | N::Qatom(x), N::Atom(y) | N::Qatom(y)) => x == y,
        (N::Num(x), N::Num(y)) | (N::Str(x), N::Str(y)) => x == y,
        (N::Cmp(f, x, _), N::Cmp(g, y, _)) => {
            f == g && x.len() == y.len() && x.iter().zip(y).all(|(p, t)| macro_match(p, t, b))
        }
        (N::List(x, s), N::List(y, u)) => {
            x.len() == y.len()
                && x.iter().zip(y).all(|(p, t)| macro_match(p, t, b))
                && match (s, u) {
                    (None, None) => true,
                    (Some(s), Some(u)) => macro_match(s, u, b),
                    _ => false,
                }
        }
        (N::Brace(x), N::Brace(y)) => macro_match(x, y, b),
        _ => false,
    }
}
fn has_anonymous(t: &Node) -> bool {
    match &t.n {
        N::Var(s) => &**s == "_",
        N::Cmp(_, a, _) => a.iter().any(|x| has_anonymous(x)),
        N::List(a, t) => a.iter().any(|x| has_anonymous(x)) || t.as_ref().is_some_and(|t| has_anonymous(t)),
        N::Brace(t) => has_anonymous(t),
        _ => false,
    }
}
/// a term rebuilt with F of each of its variables
fn map_vars(t: &P, f: &mut dyn FnMut(&P, &S) -> P) -> P {
    match &t.n {
        N::Var(s) => f(t, s),
        N::Cmp(g, a, p) => {
            let a = a.iter().map(|x| map_vars(x, f)).collect();
            node(N::Cmp(g.clone(), a, *p), t.line)
        }
        N::List(a, u) => {
            let a = a.iter().map(|x| map_vars(x, f)).collect();
            let u = u.as_ref().map(|u| map_vars(u, f));
            node(N::List(a, u), t.line)
        }
        N::Brace(u) => {
            let u = map_vars(u, f);
            node(N::Brace(u), t.line)
        }
        _ => t.clone(),
    }
}
fn count_vars(t: &Node, c: &mut Count) {
    match &t.n {
        N::Var(s) => add_to(c, s, 1),
        N::Cmp(_, a, _) => a.iter().for_each(|x| count_vars(x, c)),
        N::List(a, u) => {
            a.iter().for_each(|x| count_vars(x, c));
            if let Some(u) = u {
                count_vars(u, c)
            }
        }
        N::Brace(u) => count_vars(u, c),
        _ => {}
    }
}
fn shared_anonymous(anon: &mut i64, mut b: Binding, exps: &[&P]) -> Binding {
    let mut c = Vec::new();
    exps.iter().for_each(|e| count_vars(e, &mut c));
    for (name, t) in b.iter_mut() {
        if c.iter().any(|x| x.0 == *name && x.1 > 1) && has_anonymous(t) {
            *t = map_vars(t, &mut |t, s| {
                if &**s != "_" {
                    return t.clone();
                }
                *anon += 1;
                node(N::Var(format!("_A{anon}").into()), t.line)
            });
        }
    }
    b
}
fn macro_subst(t: &P, b: &Binding, fresh: &mut Vec<(S, P)>, serial: i64) -> P {
    map_vars(t, &mut |t, s| {
        if &**s == "_" {
            return t.clone();
        }
        if let Some(x) = b.iter().chain(fresh.iter()).find(|x| x.0 == *s) {
            return x.1.clone();
        }
        let v = node(N::Var(format!("_M{}_{s}", fresh.len() as i64 + serial).into()), t.line);
        fresh.push((s.clone(), v.clone()));
        v
    })
}

/// espc.Unit, and the counters espc.py numbers its made variables with
pub struct Unit<'a> {
    pub package: S,
    pub known: HashMap<S, S>,
    pub defs: &'a [Def],
    pub jis: &'a Jis,
    /// the opcodes with a witness: pmi, then blt
    pub witnessed: &'a [[bool; 256]; 2],
    /// the class of espc.LOWERED_TEXT
    pub lowered: &'a [ClauseD],
    pub serial: i64,
    pub anon: i64,
    local: HashSet<S>,
    components: HashMap<S, S>,
    banks: HashMap<S, Rc<Bank>>,
    evals: HashMap<S, crate::macros::Eval>,
    pending: Option<Vec<P>>,
}
impl<'a> Unit<'a> {
    pub fn new(
        package: S,
        known: HashMap<S, S>,
        defs: &'a [Def],
        jis: &'a Jis,
        witnessed: &'a [[bool; 256]; 2],
        lowered: &'a [ClauseD],
        counters: (i64, i64),
    ) -> Unit<'a> {
        Unit {
            package,
            known,
            defs,
            jis,
            witnessed,
            lowered,
            serial: counters.0,
            anon: counters.1,
            local: defs.iter().filter(|d| &*d.kw == "class").map(|d| d.name.clone()).collect(),
            components: HashMap::default(),
            banks: HashMap::default(),
            evals: HashMap::default(),
            pending: None,
        }
    }
    fn qualify(&self, pkg: Option<&S>, name: &S) -> S {
        if &**name == "*" {
            return name.clone();
        }
        if let Some(p) = pkg.filter(|p| !p.is_empty()) {
            return format!("{p}##{name}").into();
        }
        if self.local.contains(name) {
            return format!("{}##{name}", self.package).into();
        }
        self.known.get(name).cloned().unwrap_or_else(|| format!("simpos##{name}").into())
    }
    fn bank(&mut self, name: &S) -> Q<Rc<Bank>> {
        if let Some(b) = self.banks.get(name) {
            return Ok(b.clone());
        }
        let mut b = Bank { rules: HashMap::default(), inserts: Vec::new(), banks: Vec::new() };
        self.visit(name, &mut b)?;
        let b = Rc::new(b);
        self.banks.insert(name.clone(), b.clone());
        Ok(b)
    }
    fn visit(&self, n: &S, b: &mut Bank) -> Q<()> {
        if b.banks.contains(n) {
            return Ok(());
        }
        b.banks.push(n.clone());
        let Some(d) = self.bank_def(n) else {
            if &**n != "esp_macro_expander" {
                return refuse("with_macro", format!("macro bank {n} not held"));
            }
            return Ok(());
        };
        for r in &d.macros {
            add_rule(b, r, n)
        }
        for (op, typ, cl) in &d.inserts {
            b.inserts.push((n.clone(), op.clone(), typ.clone(), cl.clone()))
        }
        for (_, nat) in d.natures.iter().flatten() {
            self.visit(nat, b)?
        }
        if let Some((_, m)) = &d.bank {
            self.visit(m, b)?
        }
        Ok(())
    }
    fn bank_def(&self, n: &S) -> Option<&'a Def> {
        self.defs.iter().find(|d| &*d.kw == "macro_bank" && d.name == *n)
    }
    fn expand(&mut self, bank: &Bank, t: &P, depth: usize) -> Q<P> {
        if depth > 60 {
            return Err(E::Bail);
        }
        if let Some((f @ ("`" | "``"), [a])) = t.cmp() {
            if f == "``" || matches!(a.cmp(), Some(("`", _))) {
                return Ok(t.clone());
            }
            let a = self.inside(bank, a, depth, false)?;
            return Ok(cmp(f, vec![a], t.line));
        }
        let key = term_key(t);
        let rules = key.as_ref().and_then(|k| bank.rules.get(k));
        for r in rules.into_iter().flatten() {
            let mut b = Vec::new();
            if !macro_match(&r.pat, t, &mut b) {
                continue;
            }
            let key = key.as_ref().unwrap();
            let out = match &r.tail {
                Tail::Body(by, body) => {
                    let name = &bank.banks[0];
                    if !self.evals.contains_key(name) {
                        let ds: Vec<&Def> = bank.banks.iter().filter_map(|n| self.bank_def(n)).collect();
                        self.evals.insert(name.clone(), crate::macros::Eval::new(name, &ds)?);
                    }
                    let e = self.evals.get_mut(name).unwrap();
                    match e.apply(&r.exp, by.as_ref(), body, &b, t.line.unwrap_or(0))? {
                        Some(x) => x,
                        None => continue,
                    }
                }
                // its pattern's body and goals together: espc.py's
                Tail::BodyWhen => return Err(E::Bail),
                Tail::Other => {
                    return refuse("macro rule", format!("{} rule with when/where/:- (bank {})", key_text(key), r.bank))
                }
                Tail::When(w) => {
                    if self.pending.is_none() {
                        return refuse(
                            "macro rule",
                            format!("{} rule with when outside a clause (bank {})", key_text(key), r.bank),
                        );
                    }
                    self.serial += 100;
                    let mut fresh = Vec::new();
                    let b = shared_anonymous(&mut self.anon, b, &[&r.exp, w]);
                    let out = macro_subst(&r.exp, &b, &mut fresh, self.serial);
                    let w = macro_subst(w, &b, &mut fresh, self.serial);
                    self.pending.as_mut().unwrap().push(w);
                    out
                }
                Tail::Plain => {
                    self.serial += 100;
                    let b = shared_anonymous(&mut self.anon, b, &[&r.exp]);
                    macro_subst(&r.exp, &b, &mut Vec::new(), self.serial)
                }
            };
            return self.expand(bank, &out, depth + 1);
        }
        self.inside(bank, t, depth, true)
    }
    /// T with its arguments expanded; PAREN: a bracketed comma stays one
    fn inside(&mut self, bank: &Bank, t: &P, depth: usize, paren: bool) -> Q<P> {
        let mut all = |a: &[P]| a.iter().map(|x| self.expand(bank, x, depth)).collect::<Q<Vec<P>>>();
        Ok(match &t.n {
            N::Cmp(f, a, p) => node(N::Cmp(f.clone(), all(a)?, *p && paren), t.line),
            N::List(a, u) => {
                let a = all(a)?;
                let u = match u {
                    Some(u) => Some(self.expand(bank, u, depth)?),
                    None => None,
                };
                node(N::List(a, u), t.line)
            }
            N::Brace(u) => {
                let u = self.expand(bank, u, depth)?;
                node(N::Brace(u), t.line)
            }
            _ => t.clone(),
        })
    }
    fn expand_body(&mut self, bank: &Bank, t: &P) -> Q<P> {
        if let Some((f @ ("," | ";" | "->"), [a, b])) = t.cmp() {
            let v = vec![self.expand_body(bank, a)?, self.expand_body(bank, b)?];
            let N::Cmp(_, _, p) = &t.n else { unreachable!() };
            return Ok(node(N::Cmp(f.into(), v, *p), t.line));
        }
        let line = Some(t.line.unwrap_or(0));
        self.pending = Some(Vec::new());
        let g = self.expand(bank, t, 0);
        let ws = self.pending.take().unwrap_or_default();
        let g = g?;
        if ws.is_empty() {
            return Ok(g);
        }
        let mut gs = ws.iter().map(|w| self.expand_body(bank, w)).collect::<Q<Vec<P>>>()?;
        gs.push(g);
        Ok(conj(gs, line))
    }
}
fn conj(gs: Vec<P>, line: Option<i64>) -> P {
    let mut it = gs.into_iter().rev();
    let mut out = it.next().unwrap();
    for g in it {
        out = cmp(",", vec![g, out], line);
    }
    out
}
fn add_rule(b: &mut Bank, r: &P, bank: &S) {
    let (mut t, mut tails) = (r.clone(), Vec::new());
    while let Some((f @ ("when" | "where" | "with" | "by" | ":-"), [a, _])) = t.cmp() {
        tails.push(f.to_string());
        let a = a.clone();
        t = a;
    }
    let Some((f @ ("=>" | "==>"), [pat, exp])) = t.cmp() else { return };
    let (mut exp, mut inner) = (exp.clone(), Vec::new());
    while let Some((g @ ("when" | "where" | "with" | "by"), [e, x])) = exp.cmp() {
        inner.insert(0, (g.to_string(), x.clone()));
        let e = e.clone();
        exp = e;
    }
    let names: Vec<&str> = inner.iter().map(|x| x.0.as_str()).collect();
    let tail = if f != "=>" {
        Tail::Other
    } else if tails.is_empty() && inner.is_empty() {
        Tail::Plain
    } else if tails.is_empty() && names == ["when"] {
        Tail::When(inner[0].1.clone())
    } else if tails == [":-"] && names == ["when"] {
        Tail::BodyWhen
    } else if tails == [":-"] && (names.is_empty() || names == ["by"]) {
        Tail::Body(inner.first().map(|x| x.1.clone()), r.cmp().unwrap().1[1].clone())
    } else {
        Tail::Other
    };
    if let Some(k) = term_key(pat) {
        b.rules.entry(k).or_default().push(Rc::new(Rule { pat: pat.clone(), exp, tail, bank: bank.clone() }))
    }
}
fn inserted_clauses(bank: &Bank) -> Q<(Vec<ClauseD>, Vec<ClauseD>)> {
    let mut out = (Vec::new(), Vec::new());
    for (name, op, typ, cl) in &bank.inserts {
        let (mut items, mut t) = (Vec::new(), cl.clone());
        while let Some((";", a)) = t.cmp() {
            let next = match a {
                [x] => x.clone(),
                [x, y] => {
                    items.push(x.clone());
                    y.clone()
                }
                _ => break,
            };
            t = next;
        }
        items.push(t);
        for term in items {
            let line = term.line.unwrap_or(0);
            let bad = |why: String| refuse("macro rule", format!("bank {name} line {line}: {why}"));
            let (role, method, nm, head, body) = match item_clause(&term) {
                Item::Clause(a, b, c, d, e) => (a, b, c, d, e),
                Item::NoReceiver(m) => return bad(format!("{op} inserts method head: :{m} with no receiver")),
                _ => return bad(format!("{op} inserts not a clause")),
            };
            let sec = match &**typ {
                "c" => Sec::Class,
                "i" => Sec::Instance,
                _ => Sec::Local,
            };
            if method == (sec == Sec::Local) {
                return bad(format!("{op}({typ}) of a {} clause", if method { "method" } else { "local" }));
            }
            let c = ClauseD { sec, role, method, name: nm, head, body };
            if &**op == "inserta" {
                out.0.push(c)
            } else {
                out.1.push(c)
            }
        }
    }
    Ok(out)
}

// ---------------------------------------------------------------- classify
// The key codes: TM-388 (ESP Guide, 1987) App. E pp.160-162, PRINTED
// (psi/espc.py key_constant has the table and its labels; key#etx is OURS).
const KEYS: [(&str, i128); 14] = [
    ("bell", 0x07), ("bs", 0x08), ("tab", 0x09), ("lf", 0x0A), ("cr", 0x0D), ("esc", 0x1B), ("del", 0x7F),
    ("help", 0x88), ("abort", 0x89), ("up", 0x8F), ("down", 0x90), ("left", 0x91), ("right", 0x92), ("enter", 0xFF),
];
// meta#"c" and keypad#"c" = ASCII | 80, control_meta#"c" = (ASCII & 1F) | 80
fn modified(f: &str, c: i128) -> i128 {
    match f {
        "control_meta" => (c & 0x1f) | 0x80,
        _ => c | 0x80,
    }
}
fn key_constant(family: Option<&S>, b: &Node) -> Q<Option<V>> {
    let Some(family) = family else { return Ok(None) };
    let name = b.atom_name().map(|s| &**s);
    let one = match &b.n {
        N::Str(s) if s.chars().count() == 1 => s.chars().next(),
        _ => None,
    };
    Ok(match (&**family, name, one) {
        ("mouse", Some(n @ ("l" | "ll" | "m" | "mm" | "r" | "rr")), _) => Some(V::Atom(format!("mouse#{n}").into())),
        ("key", Some("etx"), _) => Some(V::Int(3)),
        ("key", Some(n), _) => KEYS.iter().find(|k| k.0 == n).map(|k| V::Int(k.1)),
        ("pf", ..) => match &b.n {
            N::Num(s) => Some(int_text(s)?).filter(|n| (0..=18).contains(n)).map(|n| V::Int(0x80 + n as i128)),
            _ => None,
        },
        ("control", _, Some(c)) => {
            if !c.is_ascii() {
                return Err(E::Bail);
            }
            let u = c.to_ascii_uppercase() as i128;
            (0x40..=0x5f).contains(&u).then_some(V::Int(u & 0x1f))
        }
        (f @ ("keypad" | "meta" | "control_meta"), _, Some(c)) if (c as u32) >= 0x20 && (c as u32) < 0x7f => {
            Some(V::Int(modified(f, c as i128)))
        }
        ("meta", Some(n), _) => KEYS.iter().find(|k| k.0 == n).map(|k| V::Int(k.1 | 0x80)),
        _ => None,
    })
}
fn num_value(j: &Jis, s: &str) -> Q<i128> {
    if !s.is_ascii() {
        // int() reads other digits too; a character code is its own
        let c: Vec<char> = s.chars().collect();
        if let ['0', '\'', c] = c[..] {
            return Ok(jis_code(j, c)? as i128);
        }
        return Err(E::Bail);
    }
    let d = s.strip_prefix('-').unwrap_or(s);
    if !d.is_empty() && d.bytes().all(|b| b.is_ascii_digit()) {
        return s.parse().map_err(|_| E::Bail);
    }
    if s.starts_with("0'") && s.len() == 3 {
        return Ok(jis_code(j, s.as_bytes()[2] as char)? as i128);
    }
    if d.contains(['_', '+', ' ']) {
        return Err(E::Bail);
    }
    refuse("float constant", s)
}
fn num_term(j: &Jis, s: &str) -> Q<V> {
    if let Some((i, d)) = s.split_once('.') {
        let i = i.strip_prefix('-').unwrap_or(i);
        if !s.is_ascii() {
            return Err(E::Bail);
        }
        let dig = |x: &str| !x.is_empty() && x.bytes().all(|b| b.is_ascii_digit());
        // D, or D and an exponent
        let d = match d.split_once(['e', 'E']) {
            Some((d, e)) if dig(e.strip_prefix(['+', '-']).unwrap_or(e)) => d,
            _ => d,
        };
        if dig(i) && dig(d) {
            return Ok(V::Flt(s.parse().map_err(|_| E::Bail)?));
        }
    }
    Ok(V::Int(num_value(j, s)?))
}
const ARITH: [&str; 11] = ["+", "-", "*", "/", "mod", "div", "/\\", "\\/", "xor", "<<", ">>"];
fn bitop(op: &str) -> Option<u32> {
    match op {
        "/\\" => Some(0x50),
        "\\/" => Some(0x51),
        "xor" => Some(0x52),
        "<<" => Some(0x54),
        ">>" => Some(0x55),
        _ => None,
    }
}
fn nil() -> VP {
    Rc::new(V::Atom("[]".into()))
}
fn classify(t: &P, u: &Unit) -> Q<VP> {
    let all = |a: &[P]| a.iter().map(|x| classify(x, u)).collect::<Q<Vec<VP>>>();
    let j = u.jis;
    Ok(Rc::new(match &t.n {
        N::Var(s) => {
            if &**s == "_" {
                V::Void
            } else {
                V::Var(s.clone())
            }
        }
        N::Atom(s) | N::Qatom(s) => V::Atom(atom_text(j, s)?),
        N::Num(s) => num_term(j, s)?,
        N::Str(s) => V::Str(jis_text(j, s)?),
        N::List(a, tail) => {
            let a = all(a)?;
            let tail = match tail {
                Some(t) => classify(t, u)?,
                None => nil(),
            };
            V::List(a, tail)
        }
        N::Brace(a) => V::Vec(all(&flat_vector(a))?),
        N::Cmp(f, args, _) => match (&**f, &args[..]) {
            ("#", [a]) => {
                if let N::Str(s) = &a.n {
                    let mut c = s.chars();
                    return match (c.next(), c.next()) {
                        (Some(c), None) => Ok(Rc::new(V::Int(jis_code(j, c)? as i128))),
                        _ => refuse("character constant", format!("#\"{s}\" is not one character")),
                    };
                }
                match name_of(a) {
                    Some((p, n)) => V::Class(u.qualify(p.as_ref(), &n)),
                    None => return Err(E::Bail),
                }
            }
            ("#", [a, b]) => {
                if let (N::Num(r), N::Str(d)) = (&a.n, &b.n) {
                    let r = int_text(r)?;
                    if !(2..=36).contains(&r) || d.is_empty() || !d.chars().all(|c| c.is_digit(r as u32)) {
                        return Err(E::Bail);
                    }
                    return Ok(Rc::new(V::Int(i128::from_str_radix(d, r as u32).map_err(|_| E::Bail)?)));
                }
                let fam = a.atom_name();
                let empty = b.atom_name().is_some_and(|s| &**s == "{}");
                match (fam.map(|s| &**s), &b.n) {
                    (Some("double_bytes"), _) if empty => return Ok(Rc::new(V::Str("".into()))),
                    (Some("ascii"), N::Num(_)) => return classify(b, u),
                    (Some("ascii"), N::Str(s)) => {
                        return Ok(Rc::new(V::Str8(s.chars().map(|c| c as u32 as u8).collect())))
                    }
                    (Some("bytes"), N::Brace(x)) => {
                        let v = all(&flat_vector(x))?;
                        let w: Option<Vec<u8>> = v
                            .iter()
                            .map(|c| match &**c {
                                V::Int(n) => u8::try_from(*n).ok(),
                                _ => None,
                            })
                            .collect();
                        return match w {
                            Some(w) => Ok(Rc::new(V::Str8(w))),
                            None => refuse("constant macro bytes#", "an element not 0..255"),
                        };
                    }
                    (Some("string"), N::Str(s)) => return Ok(Rc::new(V::Str(jis_text(j, s)?))),
                    (Some("double_bytes"), N::Brace(x)) => {
                        let v = all(&flat_vector(x))?;
                        let w: Option<Vec<u16>> = v
                            .iter()
                            .map(|c| match &**c {
                                V::Int(n) => u16::try_from(*n).ok(),
                                _ => None,
                            })
                            .collect();
                        return match w {
                            Some(w) => Ok(Rc::new(V::Str(crate::ptf::text(&w).into()))),
                            None => refuse("constant macro double_bytes#", "an element not 0..65535"),
                        };
                    }
                    _ => {}
                }
                match key_constant(fam, b)? {
                    Some(v) => v,
                    None => {
                        let n = fam.filter(|s| !s.is_empty()).map_or(kind_of(a).to_string(), |s| s.to_string());
                        return refuse(format!("constant macro {n}#"), "no value table held");
                    }
                }
            }
            ("!", [o, n]) => {
                if is_var(n).is_some() {
                    return Ok(Rc::new(V::Slot(classify(o, u)?, Nm::Val(classify(n, u)?))));
                }
                let Some(nm) = n.atom_name() else {
                    return refuse("dynamic slot name", "Obj!X with X not an atom");
                };
                let nm = component(u, nm);
                V::Slot(classify(o, u)?, Nm::Name(nm))
            }
            (q @ ("`" | "``"), [a]) => {
                if let ("`", Some([b])) = (q, a.is("`", 1)) {
                    return quoted(b, u, true);
                }
                return quoted(a, u, q == "``");
            }
            (op, [a, b]) if ARITH.contains(&op) => {
                let op = ARITH.iter().find(|x| **x == op).unwrap();
                V::Arith(op, classify(a, u)?, classify(b, u)?)
            }
            ("-", [a]) => {
                let v = classify(a, u)?;
                match &*v {
                    V::Int(n) => V::Int(-n),
                    V::Flt(x) => V::Flt(-x),
                    _ => V::Arith("neg", v, Rc::new(V::Int(0))),
                }
            }
            (op, [a, b]) if generated(op).is_some() => {
                let (name, swap) = generated(op).unwrap();
                let (a, b) = (classify(a, u)?, classify(b, u)?);
                let (a, b) = if swap { (b, a) } else { (a, b) };
                V::Vec(vec![Rc::new(V::Atom(name.into())), a, b])
            }
            _ => {
                let mut v = vec![Rc::new(V::Atom(atom_text(j, f)?))];
                v.extend(all(args)?);
                V::Vec(v)
            }
        },
    }))
}
/// espc.GENERATED: a comparison written as data
fn generated(op: &str) -> Option<(&'static str, bool)> {
    Some(match op {
        "=" => ("unify", false),
        "==" => ("equal", false),
        "\\==" => ("not_equal", false),
        "=:=" => ("identical", false),
        "=\\=" => ("not_identical", false),
        "<" => ("less_than", false),
        ">" => ("less_than", true),
        "=<" => ("not_less_than", true),
        ">=" => ("not_less_than", false),
        _ => return None,
    })
}
fn component(u: &Unit, nm: &S) -> S {
    match u.components.get(nm) {
        Some(o) => format!("{o}${nm}").into(),
        None => nm.clone(),
    }
}
fn quoted(t: &P, u: &Unit, deep: bool) -> Q<VP> {
    let sub = |x: &P| if deep { quoted(x, u, true) } else { classify(x, u) };
    Ok(Rc::new(match &t.n {
        N::Cmp(f, a, _) => {
            let mut v = vec![Rc::new(V::Atom(atom_text(u.jis, f)?))];
            for x in a {
                v.push(sub(x)?)
            }
            V::Vec(v)
        }
        N::List(a, tail) if deep => {
            let a = a.iter().map(sub).collect::<Q<_>>()?;
            V::List(
                a,
                match tail {
                    Some(t) => sub(t)?,
                    None => nil(),
                },
            )
        }
        N::Brace(a) => V::Vec(flat_vector(a).iter().map(sub).collect::<Q<_>>()?),
        _ => return classify(t, u),
    }))
}

// ------------------------------------------------------------------- goals
/// espc.BUILTINS: (name, opcode, its operands: i in, o out)
const BUILTINS: [(&str, u32, &str); 171] = [
    ("new_heap_vector", 0x19, "oi"),
    ("first", 0x21, "io"),
    ("second", 0x22, "io"),
    ("vector_element", 0x20, "iio"),
    ("set_vector_element", 0x28, "iii"),
    ("set_first", 0x29, "ii"),
    ("set_second", 0x2a, "ii"),
    ("string", 0x0b, "ioo"),
    ("new_string", 0x1c, "oii"),
    ("string_element", 0x23, "iio"),
    ("set_string_element", 0x2b, "iii"),
    ("stack_vector", 0x06, "io"),
    ("integer", 0x01, "i"),
    ("list", 0x0c, "i"),
    ("floating_point", 0x02, "i"),
    ("area_top_pointer", 0xc1, "iio"),
    ("unbound", 0x10, "i"),
    ("bound", 0x16, "i"),
    ("equal_string", 0x68, "ii"),
    ("string_tail", 0x33, "iio"),
    ("substring", 0x32, "iiio"),
    ("search_character", 0x5c, "iiiio"),
    ("vector_to_list", 0x6e, "iio"),
    ("set_subvector", 0x34, "iiii"),
    ("freeze", 0x3e, "io"),
    ("melt", 0x3f, "io"),
    ("atom", 0x00, "i"),
    ("heap_vector", 0x05, "io"),
    ("object", 0x0d, "ioo"),
    ("frozen", 0x04, "io"),
    ("not_equal_string", 0x69, "ii"),
    ("new_atom", 0x18, "o"),
    ("value", 0x12, "io"),
    ("integer_to_floating_point", 0x6c, "io"),
    ("floating_point_to_integer", 0x6d, "io"),
    ("number", 0x13, "i"),
    ("atomic", 0x14, "i"),
    ("structure", 0x15, "i"),
    ("divide_with_remainder", 0x44, "iioo"),
    ("minus", 0x47, "io"),
    ("copy_string_elements", 0x35, "iiiii"),
    ("set_substring", 0x35, "iiii"),
    ("new_stack_vector", 0x1a, "oi"),
    ("stack_to_heap_vector", 0x3e, "io"),
    ("heap_to_stack_vector", 0x3f, "io"),
    ("list_to_vector", 0x6f, "ioo"),
    ("and", 0x50, "iio"),
    ("or", 0x51, "iio"),
    ("xor", 0x52, "iio"),
    ("shift_left", 0x54, "iio"),
    ("shift_right", 0x55, "iio"),
    ("subvector", 0x30, "iiio"),
    ("vector_tail", 0x31, "iio"),
    ("level", 0x81, "o"),
    ("slot", 0x27, "iio"),
    ("set_slot", 0x2f, "iii"),
    ("identical", 0x62, "ii"),
    ("not_identical", 0x65, "ii"),
    ("divide", 0x43, "iio"),
    ("not_less_than", 0x67, "ii"),
    ("first_location", 0x39, "io"),
    ("set_location_element", 0x2d, "ii"),
    ("inhibit_interrupt", 0x9a, ""),
    ("allow_interrupt", 0x9b, ""),
    ("pcb", 0x90, "iio"),
    ("search_string_difference", 0x6a, "iio"),
    ("area_size", 0xc3, "iio"),
    ("area_size_limit", 0xc4, "iio"),
    ("physical_word", 0x72, "ioo"),
    ("set_physical_word", 0x73, "iii"),
    ("system_register", 0x91, "io"),
    ("complement", 0x53, "io"),
    ("new_object", 0x1e, "oi"),
    ("change_process", 0x99, "i"),
    ("code", 0x07, "io"),
    ("code", 0x07, "ioo"),
    ("location", 0x0a, "i"),
    ("$bind_hook", 0x8a, "iii"),
    ("bind_hook", 0x8a, "ii"),
    // espc.py on_backtrack/2, reset_on_backtrack/1 (deep sweep follow-up, 2026-12-29)
    ("$on_backtrack", 0x89, "iio"),
    ("on_backtrack", 0x89, "io"),
    ("reset_on_backtrack", 0x8e, "i"),
    ("not_equal", 0x63, "ii"),
    ("add_extended", 0x4c, "iioo"),
    ("multiply_extended", 0x4e, "iioo"),
    ("system_clock", 0x92, "oo"),
    ("subtract_extended", 0x4d, "iioo"),
    ("hash", 0x6b, "io"),
    ("type", 0x11, "io"),
    ("move_string_elements", 0x57, "iiii"),
    ("and_string", 0x58, "iiii"),
    ("and_string_elements", 0x58, "iiiii"),
    ("complement_string", 0x5b, "iii"),
    ("complement_string_elements", 0x5b, "iii"),
    ("word", 0x72, "ioo"),
    ("set_word", 0x73, "iii"),
    ("location_element", 0x25, "io"),
    ("put_console", 0x7d, "i"),
    ("display_console", 0x7f, "i"),
    ("substring", 0x36, "iiiiooo"),
    ("number_to_single_floating_point", 0x6c, "io"),
    ("number_to_integer", 0x6d, "io"),
    ("set_pcb", 0x94, "iii"),
    ("vector_element_location", 0x38, "iio"),
    ("second_location", 0x3a, "io"),
    ("register", 0x78, "ioo"),
    ("set_register", 0x79, "iii"),
    ("epcb", 0x93, "iioo"),
    ("halt", 0xbf, "i"),
    ("address", 0x70, "io"),
    ("physical_address", 0x71, "iio"),
    ("area_flags", 0xc0, "iio"),
    ("page_map_base", 0xc2, "iio"),
    ("move_page_map", 0xc7, "iii"),
    ("set_area_flags", 0xc8, "iii"),
    ("set_page_map_base", 0xc9, "iii"),
    ("set_area_size", 0xca, "iii"),
    ("set_area_size_limit", 0xcb, "iii"),
    ("set_system_register", 0x95, "ii"),
    ("read_console", 0x7e, "o"),
    ("get_console", 0x7c, "o"),
    ("exception_hook", 0x8b, "ii"),
    ("exception_handler_table", 0xb4, "ii"),
    ("set_exception_handler_table", 0xb5, "ii"),
    ("trap", 0xb3, "ii"),
    ("trace_on", 0x8f, ""),
    ("trace_off", 0x88, ""),
    ("set_system_clock", 0x96, "ii"),
    ("initialize_process", 0x97, "ii"),
    ("create_process", 0x98, "iii"),
    ("kill_process", 0x9c, "i"),
    ("interrupt_code", 0xb0, "iio"),
    ("set_interrupt_code", 0xb1, "iii"),
    ("pop_interrupt_stack", 0xb2, "ii"),
    ("interrupt_stack_top", 0xb6, "o"),
    ("mask_ecc_correction_interrupt", 0xc6, "i"),
    ("collect_free_pages", 0xcd, "o"),
    ("collect_stack_garbage", 0xce, "io"),
    ("collect_garbage", 0xcf, "i"),
    ("special_function", 0xff, "ii"),
    ("code_address", 0x0f, "i"),
    ("protected_type", 0x08, "i"),
    ("protection_key", 0x09, "io"),
    ("module", 0x0e, "ioo"),
    ("new_module_entry", 0x17, "iii"),
    ("new_module", 0x1b, "oii"),
    ("new_protected_object", 0x1d, "oii"),
    ("new_word", 0x1f, "iii"),
    ("module_element", 0x24, "iio"),
    ("protected_value", 0x26, "iio"),
    ("set_module_element", 0x2c, "iii"),
    ("set_protected_value", 0x2e, "iii"),
    ("code_position", 0x3c, "iooo"),
    ("divide_extended", 0x4f, "iiioo"),
    ("search_characters_forward", 0x5e, "iiiio"),
    ("search_characters_backward", 0x5f, "iiiio"),
    ("put_byte", 0xa0, "ii"),
    ("put_double_byte", 0xa1, "ii"),
    ("put_double_byte_swapped", 0xa2, "ii"),
    ("put_vector", 0xa3, "ii"),
    ("put_string", 0xa5, "ii"),
    ("put_string_swapped", 0xa6, "ii"),
    ("put_with_tag", 0xa7, "iii"),
    ("get_byte", 0xa8, "io"),
    ("get_double_byte", 0xa9, "io"),
    ("get_double_byte_swapped", 0xaa, "io"),
    ("get_vector", 0xab, "ii"),
    ("get_vector_swapped", 0xac, "ii"),
    ("get_string", 0xad, "ii"),
    ("get_string_swapped", 0xae, "ii"),
    ("get_with_tag", 0xaf, "iii"),
];
fn builtin(n: &str, k: usize) -> Option<(u32, &'static [u8])> {
    BUILTINS.iter().find(|b| b.2.len() == k && b.0 == n).map(|b| (b.1, b.2.as_bytes()))
}
/// (opcode, its operands the other way round)
fn compare(op: &str) -> Option<(&'static str, u32, bool)> {
    const C: [(&str, u32, bool); 8] = [
        ("==", 0x62, false), ("\\==", 0x65, false), ("=\\=", 0x65, false), ("=:=", 0x64, false), ("<", 0x66, false),
        (">", 0x66, true), ("=<", 0x67, true), (">=", 0x67, false),
    ];
    C.iter().find(|c| c.0 == op).copied()
}
/// espc.pmi_call: the built-ins that are calls (espc.PMI_CALLS), (call
/// opcode, last-call opcode)
fn pmi_call(f: &str, k: usize) -> Option<(u32, u32)> {
    match (f, k) {
        ("predicate_call", k) if k >= 1 => Some((0x67, 0x68)),
        ("apply", 2) => Some((0x65, 0x66)),
        ("$$call_method", 3) => Some((0x70, 0x71)),
        ("raise", 6) => Some((0x69, 0x6a)),
        ("$$call_overridden_method" | "overridden_method_call", 4) => Some((0x76, 0x77)),
        _ => None,
    }
}
fn level_cut(f: &str) -> Option<u32> {
    match f {
        "relative_cut" => Some(0xd9),
        "absolute_cut_and_fail" => Some(0xda),
        "absolute_cut" => Some(0xd8),
        "succeed" => Some(0xf4),
        _ => None,
    }
}
fn never_bound_identity(a: &Node, b: &Node, outside: &[S]) -> Vec<S> {
    let mut out = Vec::new();
    for (x, y) in [(a, b), (b, a)] {
        if let Some(s) = is_var(x) {
            if !outside.contains(s) && !vars_of(y).contains(s) {
                out.push(s.clone())
            }
        }
    }
    out
}
fn never_bound_slot_object(a: &Node, b: &Node, outside: &[S]) -> Vec<S> {
    let mut out: Vec<S> = Vec::new();
    for (x, y) in [(a, b), (b, a)] {
        if let Some([o, n]) = x.is("!", 2) {
            if let Some(s) = is_var(o) {
                if !outside.contains(s) && !vars_of(y).contains(s) && !vars_of(n).contains(s) && !out.contains(s) {
                    out.push(s.clone())
                }
            }
        }
    }
    out
}
enum G {
    Cut,
    Fail,
    True,
    RelCut(i64),
    RelCutTo(VP),
    Call(S, Vec<VP>),
    /// espc.PMI_CALLS: a call by a pmi instruction (call op, last-call op)
    PCall(Vec<VP>, u32, u32),
    Send(S, Vec<VP>, Option<S>),
    Unify(VP, VP, Vec<S>),
    Compare(u32, bool, VP, VP, Vec<S>),
    SlotSet(VP, Nm, VP),
    Builtin(S, Vec<VP>),
    LevelCut(u32, VP),
}
struct Goal {
    g: G,
    vars: Count,
}
impl Goal {
    fn calls(&self) -> Option<&[VP]> {
        match &self.g {
            G::Call(_, a) | G::Send(_, a, _) | G::PCall(a, _, _) => Some(a),
            _ => None,
        }
    }
}
struct Clause {
    head: Vec<VP>,
    goals: Vec<Goal>,
}

// ----------------------------------------------------------- the assembler
pub enum It {
    Label(usize),
    Cell(u32, u32, u32),
    Sym(u32, u32, S),
    Local(u32, u32, (S, usize)),
    Choice(u32, u32, usize),
    Pool(u32, u32, Pt),
}
struct Asm<'a> {
    w: &'a [[bool; 256]; 2],
    items: Vec<It>,
    labels: usize,
}
impl Asm<'_> {
    fn check(&self, blt: bool, op: u32) -> Q<()> {
        if !self.w[blt as usize][op as usize] {
            return refuse("opcode", format!("{} {op:02x} has no witnessed row", if blt { "blt" } else { "pmi" }));
        }
        Ok(())
    }
    fn cell(&mut self, blt: bool, op: u32, r: [usize; 3]) -> Q<()> {
        self.check(blt, op)?;
        if let Some(x) = r.iter().find(|x| **x > 255) {
            return refuse("register", format!("operand {x} out of range"));
        }
        self.items.push(It::Cell(0x20 | blt as u32, 0, op << 24 | (r[0] << 16 | r[1] << 8 | r[2]) as u32));
        Ok(())
    }
    fn pmi(&mut self, op: u32, a: usize, b: usize, c: usize) -> Q<()> {
        self.cell(false, op, [a, b, c])
    }
    fn blt(&mut self, op: u32, a: usize, b: usize, c: usize) -> Q<()> {
        self.cell(true, op, [a, b, c])
    }
    fn pmi16(&mut self, op: u32, a: usize, imm: i64) -> Q<()> {
        self.check(false, op)?;
        if !(0..0x8000).contains(&imm) {
            return refuse("integer immediate", format!("{imm}: only 0..0x7fff witnessed"));
        }
        self.items.push(It::Cell(0x20, 0, op << 24 | (a as u32) << 16 | imm as u32));
        Ok(())
    }
    fn get_atom(&mut self, r: usize, s: &S) -> Q<()> {
        if r >= 0x4c {
            return refuse("register", format!("get_atom on A{r} (>= 0x4c is the unify form)"));
        }
        self.items.push(It::Sym(0x60, r as u32, s.clone()));
        Ok(())
    }
    fn unify_atom(&mut self, s: &S) {
        self.items.push(It::Sym(0x60, 0x4c, s.clone()));
    }
    fn put_atom(&mut self, r: usize, s: &S) -> Q<()> {
        if r >= 0x80 {
            return refuse("register", format!("put_atom on A{r}"));
        }
        self.items.push(It::Sym(0x60, 0x80 | r as u32, s.clone()));
        Ok(())
    }
    fn local(&mut self, op: u32, a: usize, key: (S, usize)) -> Q<()> {
        self.check(false, op)?;
        self.items.push(It::Local(op, a as u32, key));
        Ok(())
    }
    fn choice(&mut self, op: u32, a: usize, lab: usize) -> Q<()> {
        self.check(false, op)?;
        self.items.push(It::Choice(op, a as u32, lab));
        Ok(())
    }
    fn pool(&mut self, op: u32, a: usize, t: Pt) -> Q<()> {
        self.check(false, op)?;
        self.items.push(It::Pool(op, a as u32, t));
        Ok(())
    }
    fn label(&mut self) -> usize {
        self.labels += 1;
        self.labels
    }
}

// --------------------------------------------------------------- registers
#[derive(Clone, PartialEq)]
enum H {
    Var(S),
    Perm(S),
    PVar(S),
    Val,
}
impl H {
    fn name(&self) -> Option<&S> {
        match self {
            H::Var(s) | H::Perm(s) | H::PVar(s) => Some(s),
            H::Val => None,
        }
    }
}
/// registers to keep off: a bit each, to 255 (no cell names a higher one)
#[derive(Clone, Copy, Default)]
struct Set([u64; 4]);
impl Set {
    fn has(&self, r: usize) -> bool {
        r < 256 && self.0[r / 64] >> (r % 64) & 1 != 0
    }
    fn with(mut self, r: usize) -> Set {
        if r < 256 {
            self.0[r / 64] |= 1 << (r % 64)
        }
        self
    }
    fn without(mut self, r: usize) -> Set {
        if r < 256 {
            self.0[r / 64] &= !(1 << (r % 64))
        }
        self
    }
}
#[derive(Default)]
struct Regs {
    holder: Vec<Option<H>>,
    at: HashMap<S, usize>,
    remaining: HashMap<S, i64>,
    pending: Set,
    floor: usize,
}
impl Regs {
    fn get(&self, r: usize) -> Option<&H> {
        self.holder.get(r).and_then(|h| h.as_ref())
    }
    fn left(&self, s: &S) -> bool {
        self.remaining.get(s).is_some_and(|n| *n > 0)
    }
    fn live(&self, r: usize) -> bool {
        match self.get(r) {
            None | Some(H::Perm(_)) => false,
            Some(H::Var(s)) => self.left(s),
            Some(H::Val | H::PVar(_)) => true,
        }
    }
    fn free(&self, r: usize) -> bool {
        r >= self.floor && !self.live(r)
    }
    fn lowest(&mut self, avoid: Set) -> usize {
        let mut r = self.floor;
        while !self.free(r) || avoid.has(r) {
            r += 1
        }
        if matches!(self.get(r), Some(H::Perm(_) | H::Var(_))) {
            self.set(r, None)
        }
        r
    }
    fn pick(&mut self, prefer: Option<usize>, avoid: Set) -> usize {
        match prefer {
            Some(p) if self.free(p) => p,
            _ => self.lowest(avoid),
        }
    }
    fn put(&mut self, r: usize, h: Option<H>) {
        if r >= self.holder.len() {
            self.holder.resize(r + 1, None)
        }
        self.holder[r] = h
    }
    fn set(&mut self, r: usize, h: Option<H>) {
        if let Some(s) = self.get(r).and_then(|h| h.name()).cloned() {
            if self.at.get(&s) == Some(&r) {
                self.at.remove(&s);
            }
        }
        if let Some(s) = h.as_ref().and_then(|h| h.name()) {
            self.at.insert(s.clone(), r);
        }
        self.put(r, h)
    }
    fn val(&mut self, r: usize) {
        self.set(r, Some(H::Val))
    }
    fn held(&self, r: usize) -> Option<H> {
        self.get(r).cloned()
    }
    /// register R holds the variable V
    fn holds(&self, r: usize, v: &V) -> bool {
        matches!((self.get(r), v), (Some(H::Var(a) | H::PVar(a)), V::Var(b)) if a == b)
    }
}

// ---------------------------------------------------------------- a clause
struct Cc<'a, 'u> {
    refs: &'a mut Refs,
    asm: &'a mut Asm<'u>,
    c: &'a Clause,
    kind: u32,
    arity: usize,
    floor: usize,
    r: Regs,
    y: HashMap<S, usize>,
    counts: Vec<Count>,
    chunk: Vec<usize>,
    need_env: bool,
    env: bool,
    after_call: bool,
    seen: HashSet<S>,
    unsafe_: HashSet<S>,
    pending_perm: Vec<S>,
    targets: HashMap<S, usize>,
    fresh_obj: Vec<S>,
    placed: Vec<(usize, usize)>,
}
/// the classes a class names (ClassCompiler.refs)
struct Refs {
    cid: S,
    v: Vec<S>,
}
impl Refs {
    fn add(&mut self, s: &S) {
        if *s != self.cid && !self.v.contains(s) {
            self.v.push(s.clone())
        }
    }
    fn note(&mut self, v: &V) {
        match v {
            V::Class(s) => self.add(s),
            V::Vec(a) => a.iter().for_each(|x| self.note(x)),
            V::List(a, t) => {
                a.iter().for_each(|x| self.note(x));
                self.note(t)
            }
            _ => {}
        }
    }
}
type Later = std::collections::VecDeque<(usize, VP)>;
const NONE: Set = Set([0; 4]);

impl Cc<'_, '_> {
    fn at(&self, s: &S) -> Q<usize> {
        self.r.at.get(s).copied().ok_or(E::Bail)
    }
    fn local_op(&self, s: &S, last: bool, receiver: bool) -> u32 {
        if !self.unsafe_.contains(s) {
            0xa2
        } else if last && self.env && !receiver {
            0xa5
        } else {
            0xa4
        }
    }
    fn loose_unbound(&self, s: &S) -> bool {
        let mut hv = Vec::new();
        self.c.head.iter().for_each(|v| value_vars(v, &mut hv));
        if hv.iter().any(|x| x.0 == *s) {
            return false;
        }
        let mut users = self.c.goals.iter().filter(|g| g.vars.iter().any(|x| x.0 == *s)).peekable();
        if let Some(first) = users.peek() {
            if !first.calls().is_some_and(|a| a.iter().any(|v| plain_in(s, v)))
                && !users.any(|g| matches!(&g.g, G::Unify(l, r, _) if l.var() == Some(s) || r.var() == Some(s)))
            {
                return true;
            }
        }
        self.c.goals.iter().all(|g| matches!(g.g, G::Builtin(..)) || !g.vars.iter().any(|x| x.0 == *s))
    }
    fn analyse(&mut self) {
        // each name's first chunk, and whether it is in another
        let mut occ: Vec<(S, usize, bool)> = Vec::new();
        let mut at: HashMap<S, usize> = HashMap::default();
        let mut see = |s: &S, k: usize| match at.get(s) {
            Some(i) => {
                let o: &mut (S, usize, bool) = &mut occ[*i];
                o.2 |= o.1 != k
            }
            None => {
                at.insert(s.clone(), occ.len());
                occ.push((s.clone(), k, false))
            }
        };
        let mut chunk = 0;
        self.counts.push(Vec::new());
        for v in &self.c.head {
            let mut c = Vec::new();
            value_vars(v, &mut c);
            for (s, n) in &c {
                see(s, 0);
                add_to(&mut self.counts[0], s, *n)
            }
        }
        for g in &self.c.goals {
            self.chunk.push(chunk);
            for (s, n) in &g.vars {
                see(s, chunk);
                add_to(&mut self.counts[chunk], s, *n)
            }
            if g.calls().is_some() {
                chunk += 1;
                self.counts.push(Vec::new())
            }
        }
        for (s, ..) in occ.iter().filter(|o| o.2) {
            let n = self.y.len();
            self.y.insert(s.clone(), n);
        }
        let last_is_call = self.c.goals.last().is_some_and(|g| g.calls().is_some());
        self.need_env = !self.y.is_empty() || chunk > 1 || chunk == 1 && !last_is_call;
    }
    fn ensure_env(&mut self) -> Q<()> {
        if self.env {
            return Ok(());
        }
        if !self.need_env {
            return refuse("internal", "environment needed but not planned");
        }
        self.asm.pmi(0x5f, self.y.len(), 0, 0)?;
        self.env = true;
        let mut v = std::mem::take(&mut self.pending_perm);
        v.sort_by_key(|s| self.y[s]);
        for s in v {
            let r = self.at(&s)?;
            self.asm.pmi(0x20, r, self.y[&s], 0)?;
            self.r.set(r, Some(H::Perm(s)));
        }
        Ok(())
    }
    fn new_chunk(&mut self, k: usize, call: Option<&[VP]>) {
        self.r = Regs { floor: self.floor, ..Regs::default() };
        for (s, n) in self.counts.get(k).into_iter().flatten() {
            if !self.y.contains_key(s) {
                self.r.remaining.insert(s.clone(), *n);
            }
        }
        self.targets.clear();
        for (i, a) in call.into_iter().flatten().enumerate() {
            if let V::Var(s) = &**a {
                if !self.y.contains_key(s) {
                    self.targets.entry(s.clone()).or_insert(i);
                }
            }
            self.r.pending = self.r.pending.with(i);
        }
    }
    fn use_(&mut self, s: &S) {
        if !self.y.contains_key(s) {
            if let Some(n) = self.r.remaining.get_mut(s).filter(|n| **n > 0) {
                *n -= 1
            }
        }
    }
    fn compile(&mut self) -> Q<()> {
        self.analyse();
        let c = self.c;
        let goals = &c.goals;
        self.new_chunk(0, goals.iter().find_map(|g| g.calls()));
        self.head()?;
        if goals.is_empty() {
            return self.finish();
        }
        for (i, g) in goals.iter().enumerate() {
            let last = i == goals.len() - 1;
            match &g.g {
                G::Cut => {
                    if self.cut(i, last)? || last {
                        return Ok(());
                    }
                }
                G::Fail => return self.asm.pmi(0xfe, 0, 0, 0),
                G::RelCut(n) => {
                    if !last {
                        return refuse("relative_cut_and_fail/1", "only as the last goal witnessed");
                    }
                    self.asm.pmi16(0xa7, 0, *n)?;
                    self.asm.pmi(0xdb, 0, 0, 0)?;
                    return self.finish();
                }
                G::RelCutTo(v) => {
                    if !last {
                        return refuse("relative_cut_and_fail/1", "only as the last goal witnessed");
                    }
                    let r = self.to_reg(v, None, true)?;
                    self.consume(v, r);
                    if r != 0 {
                        self.asm.pmi(0xa3, 0, r, 0)?
                    }
                    self.asm.pmi(0xdb, 0, 0, 0)?;
                    return self.finish();
                }
                G::True => {
                    if last {
                        return self.finish();
                    }
                }
                G::Call(..) | G::Send(..) | G::PCall(..) => {
                    self.call(g, last)?;
                    if last {
                        return Ok(());
                    }
                    self.after_call = true;
                    self.new_chunk(self.chunk[i] + 1, goals[i + 1..].iter().find_map(|g| g.calls()));
                }
                G::LevelCut(0xf4, _) => {
                    // succeed/1 does not return (espc.compile): the clause ends
                    return self.inline(g);
                }
                _ => {
                    self.inline(g)?;
                    if last {
                        return self.finish();
                    }
                }
            }
        }
        Ok(())
    }
    fn finish(&mut self) -> Q<()> {
        if self.env {
            self.asm.pmi(0xf1, 8 + self.y.len(), 0, 0)
        } else {
            self.asm.pmi(0xf0, 0, 0, 0)
        }
    }
    /// true: the clause ends here
    fn cut(&mut self, i: usize, last: bool) -> Q<bool> {
        let goals = &self.c.goals;
        self.floor = 0;
        self.r.floor = 0;
        if i + 2 == goals.len() && matches!(goals[i + 1].g, G::Fail) {
            self.asm.pmi(0xd5, 0, 0, 0)?;
            return Ok(true);
        }
        let n = self.y.len();
        if self.env {
            if last {
                self.asm.pmi(0xd4, 8 + n, 0, 0)?
            } else if self.after_call {
                self.asm.pmi(0xd3, n, 0, 0)?
            } else {
                self.asm.pmi(0xd1, n, 0, 0)?
            }
        } else if last {
            self.asm.pmi(0xd2, 0, 0, 0)?
        } else if goals[..i].iter().all(|g| matches!(g.g, G::Cut | G::True)) && !matches!(self.kind, 0x11 | 0x12) {
            self.asm.pmi(0xdc, self.arity, 0, 0)?
        } else {
            self.asm.pmi(0xd0, 0, 0, 0)?
        }
        Ok(false)
    }
    fn head(&mut self) -> Q<()> {
        let c = self.c;
        let mut later = Later::new();
        let mut first = vec![false; c.head.len()];
        for i in 0..c.head.len() {
            self.r.set(i, None)
        }
        for (i, v) in c.head.iter().enumerate() {
            match &**v {
                V::Var(s) if !self.y.contains_key(s) && !self.seen.contains(s) => {
                    self.seen.insert(s.clone());
                    first[i] = true;
                    self.r.set(i, Some(H::Var(s.clone())));
                    self.use_(s)
                }
                _ => self.r.val(i),
            }
        }
        for (i, v) in c.head.iter().enumerate() {
            if first[i] {
                continue;
            }
            match &**v {
                V::Void => self.r.set(i, None),
                V::Var(s) => {
                    if let Some(y) = self.y.get(s).copied() {
                        if !self.seen.contains(s) {
                            self.seen.insert(s.clone());
                            if self.env {
                                self.asm.pmi(0x20, i, y, 0)?;
                                self.r.set(i, Some(H::Perm(s.clone())))
                            } else {
                                self.pending_perm.push(s.clone());
                                self.r.set(i, Some(H::PVar(s.clone())))
                            }
                        } else if self.pending_perm.contains(s) {
                            let r = self.at(s)?;
                            self.asm.pmi(0x23, i, r, 0)?;
                            self.r.set(i, None)
                        } else {
                            self.ensure_env()?;
                            self.asm.pmi(0x22, i, y, 0)?;
                            self.r.set(i, None)
                        }
                    } else if self.r.get(i) != Some(&H::Var(s.clone())) {
                        let r = self.at(s)?;
                        self.asm.pmi(0x23, i, r, 0)?;
                        self.use_(s);
                        self.r.set(i, None)
                    }
                }
                _ => self.get_value(i, v, &mut later)?,
            }
        }
        self.drain(later)
    }
    fn drain(&mut self, mut later: Later) -> Q<()> {
        while let Some((r, v)) = later.pop_front() {
            self.get_value(r, &v, &mut later)?
        }
        Ok(())
    }
    fn get_all(&mut self, r: usize, v: &VP) -> Q<()> {
        let mut later = Later::new();
        self.get_value(r, v, &mut later)?;
        self.drain(later)
    }
    fn get_value(&mut self, r: usize, v: &VP, later: &mut Later) -> Q<()> {
        let drop = match self.r.get(r) {
            None | Some(H::Val) => true,
            Some(H::Var(_)) => !self.r.live(r),
            _ => false,
        };
        if drop {
            self.r.set(r, None)
        }
        if v.is_empty_brace() {
            return self.asm.pmi(0x30, r, 0, 0);
        }
        if let Some(n) = v.small() {
            return self.asm.pmi16(0x27, r, n);
        }
        match &**v {
            V::Atom(s) => {
                if &**s == "[]" {
                    self.asm.pmi(0x26, r, 0, 0)
                } else {
                    self.asm.get_atom(r, s)
                }
            }
            _ if ground(v) => {
                self.asm.pool(0x29, r, pool_term(v)?)?;
                self.refs.note(v);
                Ok(())
            }
            V::List(items, tail) => {
                let (car, cdr) = split(items, tail);
                if let (V::Var(a), V::Var(d)) = (&*car, &*cdr) {
                    let new = |s: &S| !self.seen.contains(s) && !self.y.contains_key(s);
                    if new(a) && new(d) && a != d {
                        let h = self.r.lowest(NONE);
                        self.r.set(h, Some(H::Var(a.clone())));
                        let t = self.r.lowest(NONE);
                        self.r.set(t, Some(H::Var(d.clone())));
                        self.seen.extend([a.clone(), d.clone()]);
                        self.use_(a);
                        self.use_(d);
                        return self.asm.pmi(0x2b, r, h, t);
                    }
                }
                self.asm.pmi(0x2a, r, 0, 0)?;
                self.unify_seq(vec![car, cdr], later, true)
            }
            V::Vec(a) => {
                if a.len() < 7 {
                    self.asm.pmi(0x30 + a.len() as u32, r, 0, 0)?
                } else {
                    self.asm.pmi(0x37, r, 0, a.len())?
                }
                self.unify_seq(a.clone(), later, false)
            }
            _ => refuse("head term", format!("a {} in a head", v.kind())),
        }
    }
    fn unify_seq(&mut self, mut els: Vec<VP>, later: &mut Later, list: bool) -> Q<()> {
        let mut j = 0;
        while j < els.len() {
            let e = els[j].clone();
            let end = els.len() - 1;
            match &*e {
                V::Void => {
                    let mut n = 1;
                    while j + n < els.len() && matches!(*els[j + n], V::Void) && !(list && j + n == end) {
                        n += 1
                    }
                    self.asm.pmi16(0x4b, 0, n as i64)?;
                    j += n;
                    continue;
                }
                V::Var(s) => {
                    if let Some(y) = self.y.get(s).copied() {
                        self.ensure_env()?;
                        if self.seen.insert(s.clone()) {
                            self.asm.pmi(0x40, y, 0, 0)?
                        } else {
                            self.asm.pmi(0x44, y, 0, 0)?;
                            self.unsafe_.remove(s);
                        }
                    } else if self.seen.insert(s.clone()) {
                        let r = self.r.lowest(NONE);
                        self.r.set(r, Some(H::Var(s.clone())));
                        self.asm.pmi(0x41, r, 0, 0)?;
                        self.use_(s)
                    } else {
                        let r = self.at(s)?;
                        self.asm.pmi(0x45, r, 0, 0)?;
                        self.use_(s)
                    }
                }
                V::Reg(r) => {
                    self.asm.pmi(0x45, *r, 0, 0)?;
                    self.r.set(*r, None)
                }
                V::Atom(s) => self.asm.unify_atom(s),
                _ if e.small().is_some() => self.asm.pmi16(0x47, 0, e.small().unwrap())?,
                _ if ground(&e) => {
                    self.asm.pool(0x49, 0, pool_term(&e)?)?;
                    self.refs.note(&e)
                }
                V::List(items, tail) if list && j == end => {
                    self.asm.pmi(0x4a, 0, 0, 0)?;
                    let (car, cdr) = split(items, tail);
                    els.truncate(j);
                    els.extend([car, cdr]);
                    continue;
                }
                V::List(..) | V::Vec(_) => {
                    let r = self.r.lowest(NONE);
                    self.r.val(r);
                    self.asm.pmi(0x41, r, 0, 0)?;
                    later.push_back((r, e))
                }
                _ => return refuse("head term", format!("a {} inside a structure", e.kind())),
            }
            j += 1
        }
        Ok(())
    }
    fn to_reg(&mut self, v: &VP, prefer: Option<usize>, scratch: bool) -> Q<usize> {
        let avoid = if scratch { NONE } else { self.r.pending };
        if let V::Var(s) = &**v {
            let unbound = || {
                refuse("unbound input", format!("variable {s} used before it is bound, as a built-in input"))
            };
            if let Some(y) = self.y.get(s).copied() {
                if !self.seen.contains(s) {
                    if !self.loose_unbound(s) || self.pending_perm.iter().any(|q| !self.r.at.contains_key(q)) {
                        return unbound();
                    }
                    self.ensure_env()?;
                    let r = self.r.pick(prefer, avoid);
                    self.seen.insert(s.clone());
                    self.asm.pmi(0xa0, r, y, 0)?;
                    self.unsafe_.insert(s.clone());
                    self.r.set(r, Some(H::Perm(s.clone())));
                    return Ok(r);
                }
                if let Some(r) = self.r.at.get(s).copied() {
                    if matches!(self.r.get(r), Some(H::Perm(x) | H::PVar(x)) if x == s) {
                        return Ok(r);
                    }
                }
                self.ensure_env()?;
                let r = self.r.pick(prefer, avoid);
                self.asm.pmi(if self.unsafe_.contains(s) { 0xa4 } else { 0xa2 }, r, y, 0)?;
                self.r.set(r, Some(H::Perm(s.clone())));
                return Ok(r);
            }
            if !self.seen.contains(s) {
                let n: i64 = self.counts.iter().flatten().filter(|x| x.0 == *s).map(|x| x.1).sum();
                if n != 1 && !self.loose_unbound(s) {
                    return unbound();
                }
                let r = self.r.pick(prefer, avoid);
                self.asm.pmi(0xa1, r, r, 0)?;
                self.seen.insert(s.clone());
                self.r.set(r, Some(H::Var(s.clone())));
                return Ok(r);
            }
            return self.at(s);
        }
        match &**v {
            V::Slot(..) => return self.slot_get(v, prefer, avoid),
            V::Arith(..) => return self.arith(v, prefer, avoid),
            V::List(..) | V::Vec(_) if !ground(v) => return self.build(v, prefer, avoid),
            V::Void => {
                let r = self.r.pick(prefer, avoid);
                self.asm.pmi(0xa1, r, r, 0)?;
                self.r.val(r);
                return Ok(r);
            }
            V::Reg(_) => return refuse("value", format!("cannot put a {}", v.kind())),
            _ => {}
        }
        let r = self.r.pick(prefer, avoid);
        match &**v {
            _ if v.is_empty_brace() => self.asm.pmi(0xb0, r, 0, 0)?,
            V::Vec(a) if a.is_empty() => self.asm.pmi(0xb0, r, 0, 0)?,
            V::Atom(s) => self.asm.put_atom(r, s)?,
            _ if v.small().is_some() => self.asm.pmi16(0xa7, r, v.small().unwrap())?,
            V::Flt(x) => {
                self.asm.pmi(0xa8, r, 0, 0)?;
                self.asm.items.push(It::Cell(0x0a, 0, flt_bits(*x)?))
            }
            V::Class(s) => {
                self.asm.pool(0xa9, r, Pt::Class(s.clone()))?;
                self.refs.add(s);
                self.asm.blt(0x25, r, r, 0)?
            }
            V::CodePred(s, n) => self.asm.pool(0xa9, r, Pt::CodePred(s.clone(), *n))?,
            _ => {
                self.asm.pool(0xa9, r, pool_term(v)?)?;
                self.refs.note(v)
            }
        }
        self.r.val(r);
        Ok(r)
    }
    fn hoist_slots(&mut self, v: &VP) -> Q<VP> {
        match &**v {
            V::Slot(..) | V::Arith(..) => {
                let r = self.to_reg(v, None, false)?;
                self.r.val(r);
                Ok(Rc::new(V::Reg(r)))
            }
            V::Vec(a) => {
                let els = a.iter().map(|e| self.hoist_slots(e)).collect::<Q<Vec<_>>>()?;
                let same = els.iter().zip(a).all(|(x, y)| Rc::ptr_eq(x, y));
                Ok(if same { v.clone() } else { Rc::new(V::Vec(els)) })
            }
            V::List(a, t) => {
                let els = a.iter().map(|e| self.hoist_slots(e)).collect::<Q<Vec<_>>>()?;
                let tail = self.hoist_slots(t)?;
                let same = Rc::ptr_eq(&tail, t) && els.iter().zip(a).all(|(x, y)| Rc::ptr_eq(x, y));
                Ok(if same { v.clone() } else { Rc::new(V::List(els, tail)) })
            }
            _ => Ok(v.clone()),
        }
    }
    fn consume(&mut self, v: &V, r: usize) {
        if let V::Var(s) = v {
            self.use_(s)
        } else if self.r.get(r) == Some(&H::Val) {
            self.r.set(r, None)
        }
    }
    fn slot_get(&mut self, v: &VP, prefer: Option<usize>, avoid: Set) -> Q<usize> {
        let V::Slot(obj, name) = &**v else { return Err(E::Bail) };
        if let (V::Var(s), Nm::Name(n)) = (&**obj, name) {
            if self.fresh_obj.contains(s) {
                let o = self.r.lowest(NONE);
                self.asm.pmi(0xa1, o, o, 0)?;
                self.r.val(o);
                let k = self.r.lowest(NONE);
                self.r.val(k);
                self.asm.put_atom(k, n)?;
                self.r.set(o, None);
                self.r.set(k, None);
                let out = self.r.pick(prefer, avoid);
                self.asm.blt(0x27, o, k, out)?;
                self.r.val(out);
                return Ok(out);
            }
        }
        let o = self.to_reg(obj, None, true)?;
        let held = self.r.held(o);
        self.r.val(o);
        let n = match name {
            Nm::Val(x) => {
                let n = self.to_reg(x, None, true)?;
                let hn = self.r.held(n);
                self.r.val(n);
                self.r.set(o, held);
                self.consume(obj, o);
                self.r.set(n, hn);
                self.consume(x, n);
                n
            }
            Nm::Name(s) => {
                let n = self.r.lowest(NONE);
                self.r.val(n);
                self.asm.put_atom(n, s)?;
                self.r.set(o, held);
                self.consume(obj, o);
                self.r.set(n, None);
                n
            }
        };
        let out = self.r.pick(prefer, avoid);
        self.asm.blt(0x27, o, n, out)?;
        self.r.val(out);
        Ok(out)
    }
    /// V in a register that stays its own while another operand is made:
    /// (the register, what it held)
    fn operand(&mut self, v: &VP) -> Q<(usize, Option<H>)> {
        let r = self.to_reg(v, None, false)?;
        let h = self.r.held(r);
        if !self.r.holds(r, v) {
            self.r.val(r)
        }
        Ok((r, h))
    }
    fn arith(&mut self, v: &VP, prefer: Option<usize>, avoid: Set) -> Q<usize> {
        let V::Arith(op, x, y) = &**v else { return Err(E::Bail) };
        let (op, mut x, mut y) = (*op, x, y);
        if op == "neg" {
            return self.negate(x, prefer, avoid);
        }
        let divmod = matches!(op, "mod" | "div");
        if let (V::Int(a), V::Int(b), false) = (&**x, &**y, divmod) {
            let (a, b) = (*a, *b);
            let n = match op {
                "/\\" => Some(a & b),
                "\\/" => Some(a | b),
                "xor" => Some(a ^ b),
                "<<" | ">>" if b < 0 => None,
                "<<" => Some(if b >= 32 { 0 } else { (a << b) & 0xffff_ffff }),
                ">>" => Some(a >> b.min(126)),
                "+" => a.checked_add(b),
                "-" => a.checked_sub(b),
                "*" => a.checked_mul(b),
                _ if b == 0 => return refuse("arithmetic", "division by zero"),
                // Python's //
                _ => Some(a.div_euclid(b) - (b < 0 && a.rem_euclid(b) != 0) as i128),
            };
            let mut n = n.ok_or(E::Bail)?;
            if bitop(op).is_some() && n >= 0x8000_0000 {
                n -= 1 << 32
            }
            return self.to_reg(&Rc::new(V::Int(n)), prefer, false);
        }
        if divmod || bitop(op).is_some() {
            let (xr, xh) = self.operand(x)?;
            let (yr, yh) = self.operand(y)?;
            let out = self.r.pick(prefer, avoid);
            let mut other = 0;
            if divmod {
                self.r.val(out);
                other = self.r.lowest(avoid.with(out))
            }
            self.r.set(xr, xh);
            self.r.set(yr, yh);
            self.consume(x, xr);
            self.consume(y, yr);
            if divmod {
                let (q, r) = if op == "mod" { (other, out) } else { (out, other) };
                self.asm.blt(0x44, xr, yr, q)?;
                self.asm.items.push(It::Cell(0, 0, (r as u32) << 24));
                self.r.set(other, None)
            } else {
                self.asm.blt(bitop(op).unwrap(), xr, yr, out)?
            }
            self.r.val(out);
            return Ok(out);
        }
        if matches!(op, "+" | "*") && matches!(**x, V::Int(_)) {
            std::mem::swap(&mut x, &mut y)
        }
        let (imm, two) = match op {
            "+" => (0x45, 0x40),
            "-" => (0x46, 0x41),
            "*" => (0x48, 0x42),
            _ => (0x49, 0x43),
        };
        if let V::Int(n @ 0..=255) = &**y {
            let (xr, r) = self.source_dest(x, prefer, avoid)?;
            self.asm.blt(imm, xr, *n as usize, r)?;
            return Ok(r);
        }
        let (yr, held) = self.operand(y)?;
        let (xr, r) = self.source_dest(x, prefer, avoid)?;
        self.r.set(yr, held);
        self.asm.blt(two, xr, yr, r)?;
        self.consume(y, yr);
        Ok(r)
    }
    fn negate(&mut self, x: &VP, prefer: Option<usize>, avoid: Set) -> Q<usize> {
        let (r, out);
        match &**x {
            V::Var(s) if !self.y.contains_key(s) => {
                r = self.to_reg(x, None, false)?;
                self.use_(s);
                out = if self.takes(r, prefer) { r } else { self.r.pick(prefer, avoid) }
            }
            V::Var(s) => {
                r = self.to_reg(x, None, false)?;
                out = if self.r.get(r) == Some(&H::Perm(s.clone())) { r } else { self.r.pick(prefer, avoid) }
            }
            _ => {
                r = self.to_reg(x, prefer, false)?;
                out = r
            }
        }
        self.asm.blt(0x47, r, out, 0)?;
        self.r.val(out);
        Ok(out)
    }
    /// a result may go in R, whose variable is used up
    fn takes(&self, r: usize, prefer: Option<usize>) -> bool {
        self.r.free(r) && prefer.is_none_or(|p| p == r || !self.r.free(p))
    }
    fn source_dest(&mut self, x: &VP, prefer: Option<usize>, avoid: Set) -> Q<(usize, usize)> {
        if let V::Var(s) = &**x {
            if !self.y.contains_key(s) && self.seen.contains(s) {
                let r = self.at(s)?;
                if r < self.r.floor {
                    self.use_(s);
                    let d = self.r.pick(prefer, avoid);
                    self.r.val(d);
                    return Ok((r, d));
                }
            }
        }
        let r = self.dest(x, prefer, avoid)?;
        Ok((r, r))
    }
    fn dest(&mut self, x: &VP, prefer: Option<usize>, avoid: Set) -> Q<usize> {
        let V::Var(s) = &**x else {
            let r = self.to_reg(x, prefer, false)?;
            self.r.val(r);
            return Ok(r);
        };
        let r = self.to_reg(x, None, false)?;
        let ok = if self.y.contains_key(s) {
            self.r.get(r) == Some(&H::Perm(s.clone()))
        } else {
            self.use_(s);
            self.takes(r, prefer)
        };
        if ok {
            self.r.val(r);
            return Ok(r);
        }
        let d = self.r.pick(prefer, avoid);
        self.asm.pmi(0xa3, d, r, 0)?;
        self.r.val(d);
        Ok(d)
    }
    fn build(&mut self, v: &VP, prefer: Option<usize>, avoid: Set) -> Q<usize> {
        let mut els = Vec::new();
        let list = match &**v {
            V::List(..) => {
                let mut t = v.clone();
                loop {
                    let V::List(items, tail) = &*t else { return Err(E::Bail) };
                    let (car, rest) = split(items, tail);
                    els.push(car);
                    if matches!(*rest, V::List(..)) && !ground(&rest) {
                        t = rest;
                        continue;
                    }
                    els.push(rest);
                    break;
                }
                true
            }
            V::Vec(a) => {
                if a.len() > 255 {
                    return refuse(
                        format!("vector of {} elements built in a body", a.len()),
                        "no witnessed put_vector_n",
                    );
                }
                els = a.clone();
                false
            }
            _ => return Err(E::Bail),
        };
        let mut pre = vec![None; els.len()];
        for (i, e) in els.iter().enumerate() {
            if matches!(**e, V::List(..) | V::Vec(_) | V::Slot(..) | V::Arith(..)) && !ground(e) {
                pre[i] = Some(self.to_reg(e, None, false)?)
            }
        }
        let r = self.r.pick(prefer, avoid);
        if list {
            self.asm.pmi(0xaa, r, 0, 0)?
        } else if els.len() <= 6 {
            self.asm.pmi(0xb0 + els.len() as u32, r, 0, 0)?
        } else {
            self.asm.pmi(0xb7, r, 0, els.len())?
        }
        self.r.val(r);
        for (i, e) in els.iter().enumerate() {
            match &**e {
                _ if pre[i].is_some() => {
                    let p = pre[i].unwrap();
                    self.asm.pmi(0x45, p, 0, 0)?;
                    self.consume(e, p)
                }
                V::Void => self.asm.pmi16(0x4b, 0, 1)?,
                V::Var(s) => {
                    if let Some(y) = self.y.get(s).copied() {
                        self.ensure_env()?;
                        if self.seen.insert(s.clone()) {
                            self.asm.pmi(0x40, y, 0, 0)?
                        } else {
                            self.asm.pmi(0x44, y, 0, 0)?;
                            self.unsafe_.remove(s);
                        }
                    } else if self.seen.insert(s.clone()) {
                        let t = self.r.lowest(avoid);
                        self.r.set(t, Some(H::Var(s.clone())));
                        self.asm.pmi(0x41, t, 0, 0)?;
                        self.use_(s)
                    } else {
                        let Some(t) = self.r.at.get(s).copied() else {
                            return refuse("internal", format!("temporary {s} lost its register"));
                        };
                        self.asm.pmi(0x45, t, 0, 0)?;
                        self.use_(s)
                    }
                }
                V::Atom(s) => self.asm.unify_atom(s),
                _ if e.small().is_some() => self.asm.pmi16(0x47, 0, e.small().unwrap())?,
                _ if ground(e) => {
                    self.asm.pool(0x49, 0, pool_term(e)?)?;
                    self.refs.note(e)
                }
                _ => return refuse("structure element", format!("a {}", e.kind())),
            }
            if list && i + 2 < els.len() {
                self.asm.pmi(0x4a, 0, 0, 0)?
            }
        }
        Ok(r)
    }
    fn inline(&mut self, g: &Goal) -> Q<()> {
        match &g.g {
            G::Unify(l, r, fresh) => {
                self.fresh_obj = fresh.clone();
                let x = self.unify(l, r);
                self.fresh_obj.clear();
                x
            }
            G::Compare(op, swap, l, r, fresh) => {
                let (x, y) = if *swap { (r, l) } else { (l, r) };
                let new = |v: &VP| v.var().is_some_and(|s| fresh.contains(s));
                let side = |c: &mut Self, v: &VP| {
                    if new(v) {
                        let r = c.r.lowest(NONE);
                        c.asm.pmi(0xa1, r, r, 0)?;
                        return Ok(r);
                    }
                    c.to_reg(v, None, true)
                };
                let rx = side(self, x)?;
                let hx = self.r.held(rx);
                if !self.r.holds(rx, x) {
                    self.r.val(rx)
                }
                let ry = side(self, y)?;
                self.r.set(rx, hx);
                self.asm.blt(*op, rx, ry, 0)?;
                for (v, r) in [(x, rx), (y, ry)] {
                    if new(v) {
                        self.r.set(r, None)
                    } else {
                        self.consume(v, r)
                    }
                }
                Ok(())
            }
            G::SlotSet(obj, slot, value) => {
                let same = value.var().is_some() && value.var() == obj.var();
                let mut ov = Vec::new();
                value_vars(obj, &mut ov);
                let (vr, hv, o, ho);
                if obj.var().is_none() && value.var().is_some_and(|s| ov.iter().any(|x| x.0 == *s)) {
                    // the object is a slot read of the value's variable
                    o = self.to_reg(obj, None, true)?;
                    ho = self.r.held(o);
                    self.r.val(o);
                    vr = self.to_reg(value, None, true)?;
                    hv = self.r.held(vr);
                    self.r.val(vr)
                } else {
                    vr = self.to_reg(value, None, true)?;
                    hv = self.r.held(vr);
                    if !same {
                        self.r.val(vr)
                    }
                    o = if same { vr } else { self.to_reg(obj, None, true)? };
                    ho = self.r.held(o);
                    self.r.val(o)
                }
                match slot {
                    Nm::Val(s) => {
                        let n = self.to_reg(s, None, true)?;
                        let hn = self.r.held(n);
                        self.r.val(n);
                        self.r.set(vr, hv);
                        self.r.set(o, ho);
                        self.asm.blt(0x2f, o, n, vr)?;
                        self.r.set(n, hn);
                        self.consume(value, vr);
                        self.consume(obj, o);
                        self.consume(s, n)
                    }
                    Nm::Name(s) => {
                        let n = self.r.lowest(NONE);
                        self.asm.put_atom(n, s)?;
                        self.r.val(n);
                        self.r.set(vr, hv);
                        self.r.set(o, ho);
                        self.asm.blt(0x2f, o, n, vr)?;
                        self.r.set(n, None);
                        self.consume(value, vr);
                        self.consume(obj, o)
                    }
                }
                Ok(())
            }
            G::Builtin(n, a) => self.builtin(n, a),
            G::LevelCut(op, v) => {
                let r = self.to_reg(v, None, true)?;
                self.consume(v, r);
                self.asm.pmi(*op, r, 0, 0)
            }
            _ => Err(E::Bail),
        }
    }
    /// where the next call wants the new variable V
    fn target(&self, v: &V) -> Option<usize> {
        v.var().filter(|s| !self.seen.contains(*s)).and_then(|s| self.targets.get(s).copied())
    }
    fn builtin(&mut self, name: &S, a: &[VP]) -> Q<()> {
        let (mut op, mut roles) = builtin(name, a.len()).ok_or(E::Bail)?;
        let mut args = a.to_vec();
        match (&**name, &args[..]) {
            ("$bind_hook", [v, ..]) => {
                if let V::Var(s) = &**v {
                    if self.seen.insert(s.clone()) {
                        if let Some(y) = self.y.get(s).copied() {
                            self.ensure_env()?;
                            let r = self.r.lowest(self.r.pending);
                            self.asm.pmi(0xa0, r, y, 0)?;
                            self.unsafe_.insert(s.clone());
                            self.r.set(r, Some(H::Perm(s.clone())))
                        } else {
                            let r = self.r.lowest(self.r.pending);
                            self.asm.pmi(0xa1, r, r, 0)?;
                            self.r.set(r, Some(H::Var(s.clone())))
                        }
                    }
                }
            }
            ("set_substring", _) => {
                args.push(Rc::new(V::Int(0)));
                (op, roles) = builtin("copy_string_elements", 5).ok_or(E::Bail)?
            }
            ("and_string", _) => {
                args.push(Rc::new(V::Int(0)));
                (op, roles) = builtin("and_string_elements", 5).ok_or(E::Bail)?
            }
            ("new_heap_vector", [out, n]) => {
                let r = self.dest(n, self.target(out), self.r.pending)?;
                self.asm.blt(0x19, r, r, 0)?;
                return self.bind_out(out, r);
            }
            ("new_string", [out, n, ty]) => {
                let ln = self.to_reg(n, None, true)?;
                let keep = self.r.held(ln);
                self.r.val(ln);
                let t = self.target(out).filter(|t| *t != ln);
                let r = self.dest(ty, t, self.r.pending.with(ln))?;
                self.r.set(ln, keep);
                self.consume(n, ln);
                self.asm.blt(0x1c, r, ln, r)?;
                return self.bind_out(out, r);
            }
            _ => {}
        }
        let mut regs = vec![0; args.len()];
        let mut keep = Vec::new();
        for (i, v) in args.iter().enumerate() {
            if roles[i] == b'i' {
                let r = self.to_reg(v, None, true)?;
                keep.push((r, self.r.held(r)));
                if !self.r.holds(r, v) {
                    self.r.val(r)
                }
                regs[i] = r
            }
        }
        for (r, h) in keep {
            self.r.set(r, h)
        }
        for (i, v) in args.iter().enumerate() {
            if roles[i] == b'i' {
                self.consume(v, regs[i])
            }
        }
        let mut held = Vec::new();
        for (i, v) in args.iter().enumerate() {
            if roles[i] == b'o' {
                let t = v.var().filter(|s| !self.y.contains_key(*s)).and_then(|_| self.target(v));
                regs[i] = match t {
                    Some(t) if self.r.free(t) => t,
                    _ => self.r.lowest(self.r.pending),
                };
                held.push((regs[i], self.r.held(regs[i])));
                self.r.val(regs[i])
            }
        }
        for (r, h) in held {
            self.r.set(r, h)
        }
        let g = |i: usize| regs.get(i).copied().unwrap_or(0);
        self.asm.blt(op, g(0), g(1), g(2))?;
        if regs.len() > 3 {
            self.asm.items.push(It::Cell(0, 0, (g(3) << 24 | g(4) << 16 | g(5) << 8 | g(6)) as u32))
        }
        for (i, v) in args.iter().enumerate() {
            if roles[i] == b'o' {
                self.bind_out(v, regs[i])?
            }
        }
        Ok(())
    }
    fn bind_out(&mut self, v: &VP, r: usize) -> Q<()> {
        match &**v {
            V::Void => {
                self.r.set(r, None);
                Ok(())
            }
            V::Var(s) => {
                if let Some(y) = self.y.get(s).copied() {
                    self.ensure_env()?;
                    if self.seen.insert(s.clone()) {
                        self.asm.pmi(0x24, r, y, 0)?;
                        self.r.set(r, Some(H::Perm(s.clone())))
                    } else {
                        self.asm.pmi(0x22, r, y, 0)?;
                        self.unsafe_.remove(s);
                        self.r.set(r, None)
                    }
                } else if self.seen.insert(s.clone()) {
                    self.r.set(r, Some(H::Var(s.clone())));
                    self.use_(s)
                } else {
                    let t = self.at(s)?;
                    self.asm.pmi(0x23, r, t, 0)?;
                    self.use_(s);
                    self.r.set(r, None)
                }
                Ok(())
            }
            _ => self.get_all(r, v),
        }
    }
    fn unify(&mut self, x: &VP, y: &VP) -> Q<()> {
        let (mut x, mut y) = (x.clone(), y.clone());
        let fresh = |c: &Self, v: &V| v.var().is_some_and(|s| !c.seen.contains(s));
        if fresh(self, &y) && !fresh(self, &x) {
            std::mem::swap(&mut x, &mut y)
        }
        if matches!(*x, V::Void) || matches!(*y, V::Void) {
            return Ok(());
        }
        if fresh(self, &x) {
            let s = x.var().unwrap().clone();
            let sy = self.y.get(&s).copied();
            let Some(t) = y.var().cloned() else {
                let prefer = if sy.is_none() { self.targets.get(&s).copied() } else { None };
                let r = self.to_reg(&y, prefer, false)?;
                return self.bind_out(&x, r);
            };
            let y_fresh = fresh(self, &y);
            if sy.is_some() || self.y.contains_key(&t) {
                if y_fresh {
                    let r = self.r.lowest(self.r.pending);
                    self.asm.pmi(0xa1, r, r, 0)?;
                    self.r.val(r);
                    self.bind_out(&y, r)?
                }
                let mut r = self.to_reg(&y, None, false)?;
                if !y_fresh {
                    self.consume(&y, r)
                }
                if let Some(n) = sy {
                    self.ensure_env()?;
                    self.seen.insert(s.clone());
                    self.asm.pmi(0x24, r, n, 0)?;
                    if self.r.free(r) {
                        self.r.set(r, Some(H::Perm(s)))
                    }
                } else {
                    self.seen.insert(s.clone());
                    if self.pending_perm.contains(&t) && self.r.at.get(&t) == Some(&r) {
                        let r2 = self.r.lowest(self.r.pending);
                        self.asm.pmi(0xa3, r2, r, 0)?;
                        r = r2
                    }
                    self.r.set(r, Some(H::Var(s.clone())));
                    self.use_(&s)
                }
                return Ok(());
            }
            if y_fresh {
                let r = self.r.lowest(self.r.pending);
                self.asm.pmi(0xa1, r, r, 0)?;
                self.seen.insert(t.clone());
                self.r.set(r, Some(H::Var(t.clone())))
            }
            self.use_(&t);
            let mut r = self.at(&t)?;
            self.seen.insert(s.clone());
            if self.r.live(r) {
                let r2 = self.r.lowest(self.r.pending);
                self.asm.pmi(0xa3, r2, r, 0)?;
                r = r2
            }
            self.r.set(r, Some(H::Var(s.clone())));
            self.use_(&s);
            return Ok(());
        }
        if let V::Var(t) = &*y {
            // not fresh, or X would be
            let rx = self.to_reg(&x, None, true)?;
            if let Some(n) = self.y.get(t).copied() {
                self.ensure_env()?;
                self.asm.pmi(0x22, rx, n, 0)?;
                self.unsafe_.remove(t);
            } else {
                let r = self.at(t)?;
                self.asm.pmi(0x23, rx, r, 0)?;
                self.use_(t)
            }
            self.consume(&x, rx);
            return Ok(());
        }
        if y.computed() {
            let r = self.to_reg(&y, None, true)?;
            if let V::Var(s) = &*x {
                if let Some(n) = self.y.get(s).copied().filter(|_| !self.pending_perm.contains(s)) {
                    self.ensure_env()?;
                    self.asm.pmi(0x22, r, n, 0)?;
                    self.unsafe_.remove(s);
                    self.r.set(r, None);
                    return Ok(());
                }
            }
            let hy = self.r.held(r);
            self.r.val(r);
            let rx = self.to_reg(&x, None, true)?;
            self.r.set(r, hy);
            self.asm.pmi(0x23, r, rx, 0)?;
            self.consume(&x, rx);
            self.r.set(r, None);
            return Ok(());
        }
        if x.var().is_some() {
            let y = self.hoist_slots(&y)?;
            let rx = self.to_reg(&x, None, true)?;
            self.consume(&x, rx);
            return self.get_all(rx, &y);
        }
        if x.computed() {
            std::mem::swap(&mut x, &mut y)
        }
        // now Y may be computed and X is not
        let r = self.to_reg(&y, None, true)?;
        self.get_all(r, &x)
    }
    fn call(&mut self, g: &Goal, last: bool) -> Q<()> {
        let args = g.calls().unwrap();
        let send = matches!(g.g, G::Send(..));
        let n = args.len();
        if self.need_env {
            self.ensure_env()?
        }
        self.placed.clear();
        for (i, v) in args.iter().enumerate() {
            if matches!(**v, V::Slot(..) | V::Arith(..) | V::List(..) | V::Vec(_)) && !ground(v) {
                let r = self.to_reg(v, Some(i), false)?;
                self.placed.push((i, r))
            }
        }
        for i in (0..n).rev() {
            let v = &args[i];
            self.r.pending = self.r.pending.without(i);
            if let Some(src) = self.placed.iter().find(|p| p.0 == i).map(|p| p.1) {
                if src != i {
                    self.clear_way(i, Some(src))?;
                    self.asm.pmi(0xa3, i, src, 0)?
                }
                self.r.set(src, None);
                self.r.val(i);
                continue;
            }
            match &**v {
                V::Var(s) => {
                    if let Some(y) = self.y.get(s).copied() {
                        let perm = Some(H::Perm(s.clone()));
                        let cached = self.r.at.get(s).copied();
                        if cached == Some(i) && self.seen.contains(s) && self.r.held(i) == perm {
                            self.r.val(i);
                            continue;
                        }
                        self.clear_way(i, None)?;
                        self.ensure_env()?;
                        if self.seen.insert(s.clone()) {
                            self.asm.pmi(0xa0, i, y, 0)?;
                            self.unsafe_.insert(s.clone());
                        } else {
                            match cached {
                                Some(c) if c != i && self.r.held(c) == perm => self.asm.pmi(0xa3, i, c, 0)?,
                                _ => self.asm.pmi(self.local_op(s, last, send && i == n - 1), i, y, 0)?,
                            }
                        }
                        self.r.val(i);
                        continue;
                    }
                    if self.seen.insert(s.clone()) {
                        self.clear_way(i, None)?;
                        self.asm.pmi(0xa1, i, i, 0)?
                    } else {
                        let mut src = self.at(s)?;
                        if src != i {
                            self.clear_way(i, Some(src))?;
                            src = self.at(s)?;
                            self.asm.pmi(0xa3, i, src, 0)?;
                            if i < src && src < n {
                                self.r.val(src)
                            }
                        }
                    }
                    self.use_(s);
                    let h = if self.r.left(s) { H::Var(s.clone()) } else { H::Val };
                    self.r.set(i, Some(h))
                }
                V::Void => {
                    self.clear_way(i, None)?;
                    self.asm.pmi(0xa1, i, i, 0)?;
                    self.r.val(i)
                }
                _ => {
                    self.clear_way(i, None)?;
                    // a class as a receiver is put as any class is
                    self.to_reg(v, Some(i), false)?;
                    if matches!(**v, V::Class(_)) && send && i == n - 1 && self.r.held(i) != Some(H::Val) {
                        return Err(E::Bail);
                    }
                    self.r.val(i)
                }
            }
        }
        self.placed.clear();
        match &g.g {
            G::Send(name, _, named) => {
                if last {
                    self.asm.pmi(if self.env { 0x75 } else { 0x74 }, n - 1, n, 0)?
                } else {
                    self.ensure_env()?;
                    self.asm.pmi(0x73, n - 1, n, 0)?
                }
                if let Some(c) = named {
                    self.asm.items.push(It::Sym(2, n as u32, name.clone()));
                    self.asm.items.push(It::Sym(1, 0, c.clone()))
                } else {
                    self.asm.items.push(It::Sym(1, n as u32, name.clone()))
                }
                Ok(())
            }
            G::PCall(_, op, exe) => {
                let (op, exe) = (*op, *exe);
                if last && !self.env {
                    self.asm.pmi(exe, 0, n, 0)
                } else {
                    self.ensure_env()?;
                    self.asm.pmi(op, 0, n, 0)?;
                    if last {
                        self.finish()?
                    }
                    Ok(())
                }
            }
            G::Call(name, _) => {
                let key = (name.clone(), n);
                if last {
                    if self.env {
                        self.asm.local(0x62, 8 + self.y.len(), key)
                    } else {
                        self.asm.local(0x61, 0, key)
                    }
                } else {
                    self.ensure_env()?;
                    self.asm.local(0x60, 0, key)
                }
            }
            _ => Err(E::Bail),
        }
    }
    fn clear_way(&mut self, i: usize, keep: Option<usize>) -> Q<()> {
        if self.r.live(i) && Some(i) != keep {
            let h = self.r.held(i);
            let r = self.r.lowest(self.r.pending.with(i));
            self.asm.pmi(0xa3, r, i, 0)?;
            self.r.set(r, h);
            self.r.put(i, None);
            for p in self.placed.iter_mut().filter(|p| p.1 == i) {
                p.1 = r
            }
        } else if matches!(self.r.get(i), Some(H::Perm(_))) {
            self.r.set(i, None)
        }
        Ok(())
    }
}
/// a list value's first element and the rest
fn split(items: &[VP], tail: &VP) -> (VP, VP) {
    let rest = if items.len() > 1 { Rc::new(V::List(items[1..].to_vec(), tail.clone())) } else { tail.clone() };
    (items[0].clone(), rest)
}

// ----------------------------------------------------------------- a class
type PKey = (S, usize, u32);
#[derive(Default)]
struct PredDef {
    clauses: Vec<Rc<Clause>>,
    repeat: bool,
    dynamic: bool,
    refusal: Option<(String, String)>,
}
#[derive(Clone)]
pub enum Init {
    /// which of the class's predicates, if it was compiled
    Code(Option<usize>),
    Is(S),
    Const(Pt),
}
pub struct SlotOut {
    pub name: S,
    pub flag: u32,
    pub init: Init,
    pub term: Option<Pt>,
}
pub struct PredOut {
    pub key: PKey,
    pub off: u32,
    /// (offset, tag, operation, value)
    pub cells: Vec<[u32; 4]>,
}
/// what makes a librarian.Template
pub struct Tmpl {
    pub def: usize,
    pub cid: S,
    pub label: S,
    pub natures: Vec<S>,
    pub preds: Vec<PredOut>,
    pub slots: [Vec<SlotOut>; 2],
    pub refs: Vec<S>,
    pub symbols: Vec<S>,
    pub pool: Vec<Pt>,
    /// ((name, arity, kind; none: 'slot'), construct, detail)
    pub refusals: Vec<((S, usize, Option<u32>), String, String)>,
    pub or_path: Vec<(S, S)>,
}
fn section_kind(sec: Sec, role: Role) -> u32 {
    match (sec, role) {
        (Sec::Local, _) => 0x11,
        (Sec::Class, Role::Primary) => 0x25,
        (Sec::Class, Role::Before) => 0x26,
        (Sec::Class, Role::After) => 0x27,
        (Sec::Instance, Role::Primary) => 0x35,
        (Sec::Instance, Role::Before) => 0x36,
        (Sec::Instance, Role::After) => 0x37,
    }
}
struct ClassC<'a, 'u> {
    u: &'a mut Unit<'u>,
    preds: Vec<(PKey, PredDef)>,
    at: HashMap<PKey, usize>,
    nor: usize,
    or_names: HashMap<usize, S>,
    or_path: Vec<(S, S)>,
    or_count: HashMap<S, usize>,
    hook_parent: String,
    hook_count: HashMap<String, usize>,
    made: usize,
    refs: Refs,
    refusals: Vec<((S, usize, Option<u32>), String, String)>,
    locals: HashSet<(S, usize)>,
}
impl ClassC<'_, '_> {
    fn local(&self, f: &str, n: usize) -> bool {
        self.locals.contains(&(f.into(), n))
    }
    fn pred(&mut self, k: PKey, p: PredDef) -> usize {
        match self.at.get(&k) {
            Some(i) => {
                self.preds[*i].1 = p;
                *i
            }
            None => {
                self.at.insert(k.clone(), self.preds.len());
                self.preds.push((k, p));
                self.preds.len() - 1
            }
        }
    }
    fn goals(&mut self, body: &P, outside: &[S]) -> Q<Vec<Goal>> {
        let ts: Vec<P> = flat(body).iter().flat_map(|t| flat(&unquoted_goal(t))).collect();
        let tv: Vec<Vec<S>> = ts.iter().map(|t| vars_of(t)).collect();
        let mut out = Vec::new();
        for (i, t) in ts.iter().enumerate() {
            let mut others = outside.to_vec();
            let mut have: HashSet<&S> = outside.iter().collect();
            for (j, v) in tv.iter().enumerate() {
                if j != i {
                    others.extend(v.iter().filter(|s| have.insert(s)).cloned())
                }
            }
            self.goal(t, &others, &mut out)?
        }
        Ok(out)
    }
    fn goal(&mut self, t: &P, outside: &[S], out: &mut Vec<Goal>) -> Q<()> {
        let mut put = |g: G, vars: Count| {
            out.push(Goal { g, vars });
            Ok(())
        };
        let (f, args) = match &t.n {
            N::Atom(n) | N::Qatom(n) => {
                return match &**n {
                    "!" => put(G::Cut, vec![]),
                    "true" => put(G::True, vec![]),
                    "fail" => put(G::Fail, vec![]),
                    "cut_and_fail" if !self.local(n, 0) => {
                        put(G::Cut, vec![])?;
                        put(G::Fail, vec![])
                    }
                    _ if builtin(n, 0).is_some() && !self.local(n, 0) => put(G::Builtin(n.clone(), vec![]), vec![]),
                    _ => {
                        let g = self.local_call(n, vec![])?;
                        out.push(g);
                        Ok(())
                    }
                }
            }
            N::Var(_) => return refuse("call/1", "a variable as a goal"),
            N::Cmp(f, a, _) => (f, a),
            _ => return refuse("goal", format!("a {} as a goal", kind_of(t))),
        };
        let u = &*self.u;
        let k = args.len();
        let local = self.local(f, k);
        let all = |a: &[P]| a.iter().map(|x| classify(x, u)).collect::<Q<Vec<VP>>>();
        let turned = |mut v: Vec<VP>| {
            if !v.is_empty() {
                v.rotate_left(1)
            }
            v
        };
        match (&**f, &args[..]) {
            (";", [_, _]) | ("$repeat", [_]) => {
                let g = self.disjunction(t, outside, &**f != ";")?;
                out.push(g);
                return Ok(());
            }
            ("->", _) => return refuse("if-then-else ->", "not modelled"),
            ("not" | "\\+", [_]) => {
                return refuse("not/1", "negation as failure: its compiled form is not witnessed here")
            }
            (":", [m]) => {
                // `:Class:m(Obj, ...)`: a send that names the class
                if let Some((":", [c, m])) = m.cmp() {
                    if let (Some((p, n)), N::Cmp(name, a, _)) = (name_of(c), &m.n) {
                        if !a.is_empty() {
                            let v = all(a)?;
                            let q = u.qualify(p.as_ref(), &n);
                            let c = vcount(&v.iter().collect::<Vec<_>>());
                            self.refs.add(&q);
                            return put(G::Send(name.clone(), turned(v), Some(q)), c);
                        }
                    }
                }
                if let N::Cmp(name, a, _) = &m.n {
                    let v = all(a)?;
                    let c = vcount(&v.iter().collect::<Vec<_>>());
                    return put(G::Send(name.clone(), turned(v), None), c);
                }
                let s = match &m.n {
                    N::Var(s) | N::Num(s) | N::Str(s) | N::Atom(s) | N::Qatom(s) => s,
                    _ => return Err(E::Bail),
                };
                return refuse("method call", format!("malformed :['{}', {}]", kind_of(m), repr(s)));
            }
            (":", [c, m]) => {
                if let (Some((p, n)), N::Cmp(name, a, _)) = (name_of(c), &m.n) {
                    if !a.is_empty() {
                        let rv = classify(&a[0], u)?;
                        let v = all(a)?;
                        let q = u.qualify(p.as_ref(), &n);
                        let c = vcount(&v.iter().collect::<Vec<_>>());
                        let same = matches!(&*rv, V::Class(s) if *s == q);
                        if !same {
                            self.refs.add(&q)
                        }
                        return put(G::Send(name.clone(), turned(v), (!same).then_some(q)), c);
                    }
                }
                return refuse("Class:m()", "class method of a named class");
            }
            ("=" | "is", [a, b]) | ("unify", [a, b]) if &**f != "unify" || !local => {
                let (l, r) = (classify(a, u)?, classify(b, u)?);
                let fresh = if &**f == "=" { never_bound_slot_object(a, b, outside) } else { vec![] };
                let mut c = vcount(&[&l, &r]);
                c.retain(|x| !fresh.contains(&x.0));
                return put(G::Unify(l, r, fresh), c);
            }
            (_, [a, b]) if compare(f).is_some() => return compared(u, f, a, b, outside, out),
            ("increment" | "decrement", [a, b]) => {
                let (x, y) = (classify(a, u)?, classify(b, u)?);
                let op = if &**f == "increment" { "+" } else { "-" };
                let r = Rc::new(V::Arith(op, x, Rc::new(V::Int(1))));
                let c = vcount(&[&y, &r]);
                return put(G::Unify(y, r, vec![]), c);
            }
            ("add" | "subtract" | "multiply", [a, b, c]) if !local => {
                let (x, y, z) = (classify(a, u)?, classify(b, u)?, classify(c, u)?);
                let op = match &**f {
                    "add" => "+",
                    "subtract" => "-",
                    _ => "*",
                };
                let r = Rc::new(V::Arith(op, x, y));
                let c = vcount(&[&z, &r]);
                return put(G::Unify(z, r, vec![]), c);
            }
            ("equal", [a, b]) => return compared(u, "==", a, b, outside, out),
            ("less_than", [a, b]) if !local => return compared(u, "<", a, b, outside, out),
            ("code", [a, b, c]) if !local => {
                let y = classify(b, u)?;
                let n = vcount(&[&y]);
                let mut rest = Vec::new();
                self.goal(&cmp("code", vec![a.clone(), c.clone()], t.line), outside, &mut rest)?;
                out.push(Goal { g: G::Unify(y, Rc::new(V::Int(0)), vec![]), vars: n });
                out.extend(rest);
                return Ok(());
            }
            ("bind_hook", [v, g]) if !local => {
                let g = self.bind_hook(v, g, outside)?;
                out.push(g);
                return Ok(());
            }
            ("on_backtrack", [g, id]) if !local => {
                let g = self.on_backtrack(g, id, outside)?;
                out.push(g);
                return Ok(());
            }
            ("relative_cut_and_fail", [a]) => {
                if matches!(&a.n, N::Var(_) | N::Cmp(..)) {
                    let v = classify(a, u)?;
                    let c = vcount(&[&v]);
                    return put(G::RelCutTo(v), c);
                }
                let n = match &a.n {
                    N::Num(s) => num_value(u.jis, s)?,
                    _ => 0,
                };
                if !(1..0x8000).contains(&n) {
                    return refuse("relative_cut_and_fail/1", "a Level that is not a positive integer");
                }
                return put(G::RelCut(n as i64), vec![]);
            }
            (_, [a]) if level_cut(f).is_some() && !local => {
                let v = classify(a, u)?;
                let c = vcount(&[&v]);
                return put(G::LevelCut(level_cut(f).unwrap(), v), c);
            }
            ("@<" | "@>" | "@=<" | "@>=" | "=..", [_, _]) if !local => {
                return refuse(format!("comparison {f}"), "no witness of what it compiles to")
            }
            (":=", [lhs, value]) => {
                let Some([o, n]) = lhs.is("!", 2) else { return refuse(":=", "not a slot assignment") };
                let obj = classify(o, u)?;
                if is_var(n).is_some() {
                    let nm = classify(n, u)?;
                    let val = classify(value, u)?;
                    let c = vcount(&[&obj, &val, &nm]);
                    return put(G::SlotSet(obj, Nm::Val(nm), val), c);
                }
                let Some(nm) = n.atom_name() else {
                    return refuse("dynamic slot name", "Obj!X := V with X not an atom");
                };
                let nm = component(u, nm);
                let val = classify(value, u)?;
                let c = vcount(&[&obj, &val]);
                return put(G::SlotSet(obj, Nm::Name(nm), val), c);
            }
            _ => {}
        }
        let mut vals = all(args)?;
        if let (Some((op, exe)), false) = (pmi_call(f, k), local) {
            let c = vcount(&vals.iter().collect::<Vec<_>>());
            out.push(Goal { g: G::PCall(vals, op, exe), vars: c });
            return Ok(());
        }
        if let (Some((_, roles)), false) = (builtin(f, k), local) {
            for (i, v) in vals.iter_mut().enumerate() {
                if roles[i] == b'o' && v.computed() {
                    let nv = Rc::new(V::Var(format!("$slot{}_{i}", self.made).into()));
                    out.push(Goal { vars: vcount(&[&nv, v]), g: G::Unify(nv.clone(), v.clone(), vec![]) });
                    *v = nv
                }
            }
            self.made += 1;
            let c = vcount(&vals.iter().collect::<Vec<_>>());
            out.push(Goal { g: G::Builtin(f.clone(), vals), vars: c });
            return Ok(());
        }
        let g = self.local_call(f, vals)?;
        out.push(g);
        Ok(())
    }
    fn local_call(&self, name: &S, vals: Vec<VP>) -> Q<Goal> {
        let k = (name.clone(), vals.len());
        if !self.locals.contains(&k) {
            return refuse(
                format!("built-in {name}/{}", vals.len()),
                "not a local predicate of the class, and no witnessed opcode",
            );
        }
        let vars = vcount(&vals.iter().collect::<Vec<_>>());
        Ok(Goal { g: G::Call(k.0, vals), vars })
    }
    fn number_ors(&mut self, t: &P, parent: &S) {
        let or = t.is(";", 2).is_some();
        if or || t.is("$repeat", 1).is_some() {
            let name: S = format!("$or${}", self.nor).into();
            self.or_names.insert(Rc::as_ptr(t) as usize, name.clone());
            self.nor += 1;
            let n = self.or_count.entry(parent.clone()).or_insert(0);
            *n += 1;
            let path: S = format!("{parent}#{n}").into();
            self.or_path.push((name, path.clone()));
            if or {
                for a in alternatives(t) {
                    self.number_ors(&a, &path)
                }
            } else {
                self.number_ors(&t.cmp().unwrap().1[0], &path)
            }
        } else if let Some(("," | "->", [a, b])) = t.cmp() {
            self.number_ors(a, parent);
            self.number_ors(b, parent)
        }
    }
    fn disjunction(&mut self, t: &P, outside: &[S], repeat: bool) -> Q<Goal> {
        let mut alts = if repeat { vec![t.cmp().unwrap().1[0].clone()] } else { alternatives(t) };
        let inner = vars_of(t);
        let shared: Vec<S> = outside.iter().filter(|s| inner.contains(s)).cloned().collect();
        let name = self.or_names.get(&(Rc::as_ptr(t) as usize)).ok_or(E::Bail)?.clone();
        self.locals.insert((name.clone(), shared.len()));
        let i = self.pred((name.clone(), shared.len(), 0x12), PredDef { repeat, ..PredDef::default() });
        let vals: Vec<VP> = shared.iter().map(|s| Rc::new(V::Var(s.clone()))).collect();
        if alts.last().unwrap().is("->", 2).is_some() {
            alts.push(atom("true", None))
        }
        for a in &alts {
            let goals = self.goals(&if_then(a), &shared)?;
            self.preds[i].1.clauses.push(Rc::new(Clause { head: vals.clone(), goals }))
        }
        let vars = vcount(&vals.iter().collect::<Vec<_>>());
        Ok(Goal { g: G::Call(name, vals), vars })
    }
    fn bind_hook(&mut self, v: &P, g: &P, outside: &[S]) -> Q<Goal> {
        let in_v = vars_of(v);
        let shared: Vec<S> = vars_of(g).into_iter().filter(|s| outside.contains(s) || in_v.contains(s)).collect();
        let parent = if self.hook_parent.is_empty() { "?".into() } else { self.hook_parent.clone() };
        let n = self.hook_count.entry(parent.clone()).or_insert(0);
        let name: S = format!("${parent}${n}").into();
        *n += 1;
        self.locals.insert((name.clone(), 1));
        let i = self.pred((name.clone(), 1, 0x12), PredDef::default());
        let vars = Rc::new(V::Vec(shared.iter().map(|s| Rc::new(V::Var(s.clone()))).collect()));
        match self.goals(g, &shared) {
            Ok(goals) => self.preds[i].1.clauses.push(Rc::new(Clause { head: vec![vars.clone()], goals })),
            Err(E::Refuse(a, b)) => {
                self.preds[i].1.refusal = Some((a.clone(), b.clone()));
                return Err(E::Refuse(a, b));
            }
            Err(e) => return Err(e),
        }
        let vals = vec![classify(v, self.u)?, Rc::new(V::CodePred(name, 1)), vars];
        let c = vcount(&vals.iter().collect::<Vec<_>>());
        Ok(Goal { g: G::Builtin("$bind_hook".into(), vals), vars: c })
    }
    /// espc.py ClassCompiler.on_backtrack: blt 89 with a code reference to a
    /// new local predicate (its one clause the goal), the vector of the
    /// goal's variables shared with the clause, and the ID out
    fn on_backtrack(&mut self, g: &P, id: &P, outside: &[S]) -> Q<Goal> {
        let shared: Vec<S> = vars_of(g).into_iter().filter(|s| outside.contains(s)).collect();
        let parent = if self.hook_parent.is_empty() { "?".into() } else { self.hook_parent.clone() };
        let n = self.hook_count.entry(parent.clone()).or_insert(0);
        let name: S = format!("${parent}${n}").into();
        *n += 1;
        self.locals.insert((name.clone(), 1));
        let i = self.pred((name.clone(), 1, 0x12), PredDef::default());
        let vars = Rc::new(V::Vec(shared.iter().map(|s| Rc::new(V::Var(s.clone()))).collect()));
        match self.goals(g, &shared) {
            Ok(goals) => self.preds[i].1.clauses.push(Rc::new(Clause { head: vec![vars.clone()], goals })),
            Err(E::Refuse(a, b)) => {
                self.preds[i].1.refusal = Some((a.clone(), b.clone()));
                return Err(E::Refuse(a, b));
            }
            Err(e) => return Err(e),
        }
        let vals = vec![Rc::new(V::CodePred(name, 1)), vars, classify(id, self.u)?];
        let c = vcount(&vals.iter().collect::<Vec<_>>());
        Ok(Goal { g: G::Builtin("$on_backtrack".into(), vals), vars: c })
    }
    fn add_clause(&mut self, c: &ClauseD) -> Q<()> {
        let kind = section_kind(c.sec, c.role);
        let key = (c.name.clone(), c.head.len(), kind);
        let i = match self.at.get(&key) {
            Some(i) => *i,
            None => self.pred(key, PredDef::default()),
        };
        if self.preds[i].1.refusal.is_some() {
            return Ok(());
        }
        match self.clause(c, kind) {
            Ok(x) => self.preds[i].1.clauses.push(Rc::new(x)),
            Err(E::Refuse(a, b)) => self.preds[i].1.refusal = Some((a, b)),
            Err(e) => return Err(e),
        }
        Ok(())
    }
    fn clause(&mut self, c: &ClauseD, kind: u32) -> Q<Clause> {
        let mut vals = c.head.iter().map(|x| classify(x, self.u)).collect::<Q<Vec<VP>>>()?;
        if c.sec != Sec::Local && !vals.is_empty() {
            vals.rotate_left(1)
        }
        fn lift(v: &VP, extra: &mut Vec<Goal>) -> VP {
            match &**v {
                V::Slot(..) | V::Arith(..) => {
                    let nv = Rc::new(V::Var(format!("$head{}", extra.len()).into()));
                    extra.push(Goal { vars: vcount(&[&nv, v]), g: G::Unify(nv.clone(), v.clone(), vec![]) });
                    nv
                }
                V::List(a, t) => {
                    let a = a.iter().map(|x| lift(x, extra)).collect();
                    Rc::new(V::List(a, lift(t, extra)))
                }
                V::Vec(a) => Rc::new(V::Vec(a.iter().map(|x| lift(x, extra)).collect())),
                _ => v.clone(),
            }
        }
        let mut extra = Vec::new();
        let lifted: Vec<VP> = vals.iter().map(|v| lift(v, &mut extra)).collect();
        let body = c.body.as_ref().map(|b| split_repeat(&expand_not(&split_never_bound(&c.head, b))));
        if let Some(b) = &body {
            self.number_ors(b, &format!("{}/{}.{kind:02x}", c.name, c.head.len()).into())
        }
        self.hook_parent = format!("{}/{}", c.name, c.head.len());
        let hv: Vec<S> = vcount(&vals.iter().chain(&lifted).collect::<Vec<_>>()).into_iter().map(|x| x.0).collect();
        let mut goals = match &body {
            Some(b) => self.goals(b, &hv)?,
            None => vec![],
        };
        goals.extend(extra);
        Ok(Clause { head: lifted, goals })
    }

    /// PredCompiler.compile
    fn code(&mut self, i: usize) -> Q<Vec<It>> {
        let (_, _, kind) = self.preds[i].0;
        let n = self.preds[i].1.clauses.len();
        let (items, shallow) = self.emit(i, 0, kind)?;
        if shallow {
            return Ok(self.emit(i, n - 1, kind)?.0);
        }
        Ok(items)
    }
    fn emit(&mut self, i: usize, keep: usize, kind: u32) -> Q<(Vec<It>, bool)> {
        let arity = self.preds[i].0 .1;
        let p = &self.preds[i].1;
        let n = p.clauses.len();
        let mut asm = Asm { w: self.u.witnessed, items: Vec::new(), labels: 0 };
        let labels: Vec<usize> = (0..n).map(|_| asm.label()).collect();
        if p.repeat {
            let (body, again) = (asm.label(), asm.label());
            asm.choice(0xc5, arity, body)?;
            asm.items.push(It::Label(again));
            asm.choice(0xc2, 0, again)?;
            asm.items.push(It::Label(body))
        }
        let mut tries = Vec::new();
        for (k, c) in p.clauses.iter().enumerate() {
            if n > 1 {
                asm.items.push(It::Label(labels[k]));
                tries.push(asm.items.len());
                if k == 0 {
                    asm.choice(0xe4, arity, labels[1])?
                } else if k < n - 1 {
                    asm.choice(0xe2, 0, labels[k + 1])?
                } else {
                    asm.pmi(0xe0, 0, 0, 0)?
                }
            }
            Cc {
                refs: &mut self.refs,
                asm: &mut asm,
                c,
                kind,
                arity,
                floor: if k < keep { arity } else { 0 },
                r: Regs::default(),
                y: HashMap::default(),
                counts: Vec::new(),
                chunk: Vec::new(),
                need_env: false,
                env: false,
                after_call: false,
                seen: HashSet::default(),
                unsafe_: HashSet::default(),
                pending_perm: Vec::new(),
                targets: HashMap::default(),
                fresh_obj: Vec::new(),
                placed: Vec::new(),
            }
            .compile()?
        }
        let method = matches!(kind, 0x25 | 0x35 | 0x26 | 0x27 | 0x36 | 0x37);
        let deep = n > 1 && (method || !tries.windows(2).all(|w| commits(&asm.items[w[0] + 1..w[1]])));
        if deep {
            for j in tries {
                match &mut asm.items[j] {
                    It::Choice(op, ..) => *op -= 0x20,
                    It::Cell(_, _, v) => *v -= 0x2000_0000,
                    _ => return Err(E::Bail),
                }
            }
        }
        Ok((asm.items, n > 1 && !deep))
    }
    fn slot(&mut self, sec: usize, s: &SlotD, refusal: Option<(String, String)>) -> Q<SlotPre> {
        let flag = if s.attribute { 0x10 } else { 0 };
        let full: S = if s.attribute { s.name.clone() } else { format!("{}${}", self.refs.cid, s.name).into() };
        let kind = if sec == 0 { 0x22 } else { 0x32 };
        let key = (s.name.clone(), 1, kind);
        let code = |full, key| SlotPre { name: full, flag: flag | 2, init: Err(key), term: None };
        let zero = |full| SlotPre { name: full, flag, init: Ok(Init::Const(Pt::Int(0))), term: Some(Pt::Int(0)) };
        if let Some(e) = refusal {
            if s.body.is_some() {
                self.pred(key.clone(), PredDef { refusal: Some(e), ..PredDef::default() });
                return Ok(code(full, key));
            }
            self.refusals.push(((s.name.clone(), 1, None), e.0, e.1));
            return Ok(zero(full));
        }
        let class = s.init.as_ref().is_some_and(|i| i.is("#", 1).is_some_and(|a| !matches!(a[0].n, N::Str(_))));
        if s.body.is_some() || class {
            let i = self.pred(key.clone(), PredDef::default());
            let head = s.init.as_ref().ok_or(E::Bail)?;
            let c = (|| {
                let v = classify(head, self.u)?;
                let hv = vars_of(head);
                let mut goals = vec![];
                if let Some(b) = &s.body {
                    let b = expand_not(b);
                    self.number_ors(&b, &format!("{}/1.{kind:02x}", s.name).into());
                    goals = self.goals(&b, &hv)?
                }
                Ok(Clause { head: vec![v], goals })
            })();
            match c {
                Ok(c) => self.preds[i].1.clauses.push(Rc::new(c)),
                Err(E::Refuse(a, b)) => self.preds[i].1.refusal = Some((a, b)),
                Err(e) => return Err(e),
            }
            return Ok(code(full, key));
        }
        let Some(init) = &s.init else { return Ok(zero(full)) };
        if let Some(a) = init.is("#is", 1) {
            let q = match name_of(&a[0]) {
                Some((p, n)) => self.u.qualify(p.as_ref(), &n),
                None => "?".into(),
            };
            self.refs.add(&q);
            return Ok(SlotPre { name: full, flag: flag | 1, init: Ok(Init::Is(q.clone())), term: Some(Pt::Atom(q)) });
        }
        let v = match classify(init, self.u) {
            Ok(v) if ground(&v) => v,
            Ok(_) => {
                self.refusals.push(((s.name.clone(), 1, None), "slot value".into(), "not a constant".into()));
                return Ok(zero(full));
            }
            Err(E::Refuse(a, b)) => {
                self.refusals.push(((s.name.clone(), 1, None), a, b));
                return Ok(zero(full));
            }
            Err(e) => return Err(e),
        };
        let t = pool_term(&v)?;
        Ok(SlotPre { name: full, flag, init: Ok(Init::Const(t.clone())), term: Some(t) })
    }
}
/// a slot before the code is laid out: its predicate's key, or its value
struct SlotPre {
    name: S,
    flag: u32,
    init: Result<Init, PKey>,
    term: Option<Pt>,
}
fn commits(items: &[It]) -> bool {
    for it in items {
        match it {
            It::Local(..) => return false,
            It::Cell(0x20, _, v) => match v >> 24 {
                0xd0 | 0xd2 | 0xd5 => return true,
                0x5f | 0x60..=0x7e | 0xd0..=0xde | 0xf0 | 0xf1 | 0xfe => return false,
                _ => {}
            },
            _ => {}
        }
    }
    false
}
fn compared(u: &Unit, f: &str, a: &P, b: &P, outside: &[S], out: &mut Vec<Goal>) -> Q<()> {
    let (l, r) = (classify(a, u)?, classify(b, u)?);
    let fresh = if matches!(f, "==" | "\\==" | "=\\=") { never_bound_identity(a, b, outside) } else { vec![] };
    let (_, op, swap) = compare(f).unwrap();
    let v: Vec<&VP> = [&l, &r].into_iter().filter(|v| !v.var().is_some_and(|s| fresh.contains(s))).collect();
    let vars = vcount(&v);
    out.push(Goal { g: G::Compare(op, swap, l, r, fresh), vars });
    Ok(())
}
/// the predicates of espc.LOWERED_TEXT, in the order espc.lowered adds them
const LOWERED: [&str; 2] = ["or_string_elements", "xor_string_elements"];
/// espc.lowered: whether T calls NAME/5
fn calls_lowered(t: &Node, name: &str) -> bool {
    match &t.n {
        N::Cmp(f, a, _) => &**f == name && a.len() == 5 || a.iter().any(|x| calls_lowered(x, name)),
        N::List(a, t) => a.iter().any(|x| calls_lowered(x, name)) || t.as_ref().is_some_and(|t| calls_lowered(t, name)),
        N::Brace(t) => calls_lowered(t, name),
        _ => false,
    }
}
type Kept<X> = (X, Option<(String, String)>);
/// X with a refusal kept beside it
fn keep<X>(x: X, r: Q<()>) -> Q<Kept<X>> {
    match r {
        Ok(()) => Ok((x, None)),
        Err(E::Refuse(a, b)) => Ok((x, Some((a, b)))),
        Err(e) => Err(e),
    }
}
fn dynamic_stub(w: &[[bool; 256]; 2], arity: usize) -> Q<Vec<It>> {
    let mut a = Asm { w, items: Vec::new(), labels: 0 };
    a.check(false, 0xc4)?;
    a.items.push(It::Cell(0x20, 0, 0xc4 << 24 | (arity as u32) << 16 | 0xffff));
    for op in [0xfd, 0xc0, 0xfe] {
        a.pmi(op, 0, 0, 0)?
    }
    Ok(a.items)
}

/// ClassCompiler(unit, definition).compile()
pub fn compile_class(u: &mut Unit, di: usize) -> Q<Tmpl> {
    let defs = u.defs;
    let d = &defs[di];
    let cid: S = format!("{}##{}", u.package, d.name).into();
    let mut clauses: Vec<Kept<ClauseD>> = d.clauses.iter().map(|c| (c.clone(), None)).collect();
    let mut slots: [Vec<Kept<SlotD>>; 2] = [0, 1].map(|i| d.slots[i].iter().map(|s| (s.clone(), None)).collect());
    if let Some((_, b)) = &d.bank {
        let bank = u.bank(b)?;
        if !bank.inserts.is_empty() {
            let (a, z) = inserted_clauses(&bank)?;
            let mut v: Vec<Kept<ClauseD>> = a.into_iter().map(|c| (c, None)).collect();
            v.append(&mut clauses);
            v.extend(z.into_iter().map(|c| (c, None)));
            clauses = v
        }
        clauses = clauses
            .into_iter()
            .map(|(mut c, _)| {
                let r = (|| {
                    u.pending = Some(Vec::new());
                    let h = c.head.iter().map(|a| u.expand(&bank, a, 0)).collect::<Q<Vec<P>>>();
                    let hw = u.pending.take().unwrap_or_default();
                    c.head = h?;
                    if let Some(b) = &c.body {
                        c.body = Some(u.expand_body(&bank, b)?)
                    }
                    if !hw.is_empty() {
                        let mut gs: Vec<P> = c.body.iter().cloned().collect();
                        for w in &hw {
                            gs.push(u.expand_body(&bank, w)?)
                        }
                        c.body = Some(conj(gs, Some(0)))
                    }
                    Ok(())
                })();
                u.pending = None;
                keep(c, r)
            })
            .collect::<Q<_>>()?;
        for sl in slots.iter_mut() {
            for (s, bad) in sl.iter_mut() {
                let mut go = |x: &mut Option<P>| -> Q<()> {
                    if let Some(t) = x {
                        *x = Some(u.expand(&bank, t, 0)?)
                    }
                    Ok(())
                };
                let r = go(&mut s.init).and_then(|_| go(&mut s.body));
                *bad = keep((), r)?.1
            }
        }
    }
    let attrs: HashSet<&S> = slots.iter().flatten().filter(|s| s.0.attribute).map(|s| &s.0.name).collect();
    u.components = slots
        .iter()
        .flatten()
        .filter(|s| !s.0.attribute && !attrs.contains(&s.0.name))
        .map(|s| (s.0.name.clone(), cid.clone()))
        .collect();
    let mut dynamic: Vec<(S, usize)> = Vec::new();
    for (n, a) in &d.dynamic {
        dynamic.push((n.clone(), usize::try_from(*a).map_err(|_| E::Bail)?))
    }
    dynamic.sort();
    dynamic.dedup();
    for (c, _) in clauses.iter_mut() {
        if c.sec == Sec::Local && dynamic.contains(&(c.name.clone(), c.head.len())) {
            c.name = format!("{}$source", c.name).into()
        }
    }
    let witnessed = u.witnessed;
    let low = u.lowered;
    let mut cc = ClassC {
        u,
        preds: Vec::new(),
        at: HashMap::default(),
        nor: 0,
        or_names: HashMap::default(),
        or_path: Vec::new(),
        or_count: HashMap::default(),
        hook_parent: String::new(),
        hook_count: HashMap::default(),
        made: 0,
        refs: Refs { cid: cid.clone(), v: Vec::new() },
        refusals: Vec::new(),
        locals: HashSet::default(),
    };
    for (n, a) in dynamic {
        cc.locals.insert((n.clone(), a));
        cc.pred((n, a, 0x11), PredDef { dynamic: true, ..PredDef::default() });
    }
    let wanted = LOWERED.map(|n| {
        let own = |c: &Kept<ClauseD>| c.0.sec == Sec::Local && &*c.0.name == n && c.0.head.len() == 5;
        clauses.iter().any(|c| c.0.body.as_ref().is_some_and(|b| calls_lowered(b, n))) && !clauses.iter().any(own)
    });
    for (n, _) in LOWERED.iter().zip(wanted).filter(|x| x.1) {
        clauses.extend(low.iter().filter(|c| &*c.name == *n).map(|c| (c.clone(), None)))
    }
    for (c, _) in clauses.iter().filter(|c| c.0.sec == Sec::Local) {
        cc.locals.insert((c.name.clone(), c.head.len()));
    }
    // the or_names are addresses: the terms they name are kept to the end
    for (c, bad) in &clauses {
        if let Some(e) = bad {
            let key = (c.name.clone(), c.head.len(), section_kind(c.sec, c.role));
            let i = match cc.at.get(&key) {
                Some(i) => *i,
                None => cc.pred(key, PredDef::default()),
            };
            cc.preds[i].1.refusal = Some(e.clone());
            continue;
        }
        cc.or_names.clear();
        cc.add_clause(c)?
    }
    let mut pre: [Vec<SlotPre>; 2] = [Vec::new(), Vec::new()];
    for (i, sl) in slots.iter().enumerate() {
        for (s, bad) in sl {
            cc.or_names.clear();
            let s = cc.slot(i, s, bad.clone())?;
            pre[i].push(s)
        }
    }
    // the code of each predicate, in their order
    let mut bodies: Vec<Option<Vec<It>>> = Vec::new();
    for i in 0..cc.preds.len() {
        let p = &cc.preds[i];
        if p.1.refusal.is_some() {
            bodies.push(None);
            continue;
        }
        let r = if p.1.dynamic { dynamic_stub(witnessed, p.0 .1) } else { cc.code(i) };
        bodies.push(match r {
            Ok(v) => Some(v),
            Err(E::Refuse(a, b)) => {
                cc.preds[i].1.refusal = Some((a, b));
                None
            }
            Err(e) => return Err(e),
        })
    }
    loop {
        let have: HashSet<(S, usize)> = (0..bodies.len())
            .filter(|i| bodies[*i].is_some() && matches!(cc.preds[*i].0 .2, 0x11 | 0x12))
            .map(|i| (cc.preds[i].0 .0.clone(), cc.preds[i].0 .1))
            .collect();
        let mut bad = Vec::new();
        for (i, b) in bodies.iter().enumerate() {
            let mut miss: Vec<(S, usize)> = b
                .iter()
                .flatten()
                .filter_map(|it| match it {
                    It::Local(_, _, k) => Some(k.clone()),
                    It::Pool(_, _, Pt::CodePred(s, n)) => Some((s.clone(), *n)),
                    _ => None,
                })
                .filter(|k| !have.contains(k))
                .collect();
            if !miss.is_empty() {
                miss.sort();
                miss.dedup();
                bad.push((i, miss.iter().map(|m| format!("{}/{}", m.0, m.1)).collect::<Vec<_>>().join(" ")))
            }
        }
        if bad.is_empty() {
            break;
        }
        for (i, m) in bad {
            cc.preds[i].1.refusal = Some(("calls a refused local".into(), m));
            bodies[i] = None
        }
    }
    for (k, p) in &cc.preds {
        if let Some((a, b)) = &p.refusal {
            cc.refusals.push(((k.0.clone(), k.1, Some(k.2)), a.clone(), b.clone()))
        }
    }
    layout(cc, di, cid, bodies, pre)
}
struct Syms {
    v: Vec<S>,
    at: HashMap<S, u32>,
}
impl Syms {
    fn sym(&mut self, s: &S) -> u32 {
        if let Some(i) = self.at.get(s) {
            return *i;
        }
        self.at.insert(s.clone(), self.v.len() as u32);
        self.v.push(s.clone());
        self.v.len() as u32 - 1
    }
}
fn layout(cc: ClassC, def: usize, cid: S, bodies: Vec<Option<Vec<It>>>, slots: [Vec<SlotPre>; 2]) -> Q<Tmpl> {
    let d = &cc.u.defs[def];
    let mut sy = Syms { v: Vec::new(), at: HashMap::default() };
    sy.sym(&cid);
    sy.sym(&"template".into());
    let (mut pool, mut pool_at) = (Vec::new(), HashMap::default());
    for it in bodies.iter().flatten().flatten() {
        if let It::Pool(_, _, t) = it {
            pool_at.entry(t.clone()).or_insert_with(|| {
                pool.push(t.clone());
                pool.len() as i64 - 1
            });
        }
    }
    let mut n = 13 + pool.len() as i64;
    let mut starts = vec![0; bodies.len()];
    for (i, b) in bodies.iter().enumerate() {
        if let Some(b) = b {
            n += 4;
            starts[i] = n;
            n += b.iter().filter(|it| !matches!(it, It::Label(_))).count() as i64
        }
    }
    let mut by_sel: HashMap<(S, usize), i64> = HashMap::default();
    for (i, (k, _)) in cc.preds.iter().enumerate() {
        if bodies[i].is_some() && matches!(k.2, 0x11 | 0x12) {
            by_sel.insert((k.0.clone(), k.1), starts[i]);
        }
    }
    for t in pool.iter_mut() {
        if let Pt::CodePred(s, k) = t {
            *t = Pt::Code(*by_sel.get(&(s.clone(), *k)).ok_or(E::Bail)? as u32)
        }
    }
    let mut preds = Vec::new();
    let mut out_at = vec![None; bodies.len()];
    for (i, b) in bodies.iter().enumerate() {
        let Some(b) = b else { continue };
        let mut labels = HashMap::default();
        let mut cur = starts[i];
        for it in b {
            match it {
                It::Label(l) => {
                    labels.insert(*l, cur);
                }
                _ => cur += 1,
            }
        }
        let mut cells = Vec::with_capacity(b.len());
        let mut cur = starts[i];
        let near = |op: &u32, a: &u32, d: i64| [0x20, 0, op << 24 | a << 16 | (d & 0xffff) as u32];
        for it in b {
            let [t, lo, v] = match it {
                It::Label(_) => continue,
                It::Cell(t, lo, v) => [*t, *lo, *v],
                It::Sym(t, lo, s) => [*t, *lo, sy.sym(s)],
                It::Local(op, a, k) => {
                    let d = by_sel.get(k).ok_or(E::Bail)? - (cur + 2);
                    if !(-0x8000..0x8000).contains(&d) {
                        return refuse("code size", format!("local call displacement {d}"));
                    }
                    near(op, a, d)
                }
                It::Choice(op, a, l) => {
                    near(op, a, labels[l] - (cur + if matches!(op, 0xe4 | 0xc4) { 3 } else { 2 }))
                }
                It::Pool(op, a, t) => near(op, a, 13 + pool_at[t] - cur),
            };
            cells.push([cur as u32, t, lo, v]);
            cur += 1
        }
        out_at[i] = Some(preds.len());
        preds.push(PredOut { key: cc.preds[i].0.clone(), off: starts[i] as u32, cells })
    }
    for (k, _) in &cc.preds {
        sy.sym(&k.0);
    }
    let mut natures: Vec<S> = d
        .natures
        .iter()
        .flatten()
        .map(|(p, c)| if p.is_empty() && &**c == "*" { cid.clone() } else { cc.u.qualify(Some(p), c) })
        .collect();
    if !natures.contains(&cid) {
        natures.insert(0, cid.clone())
    }
    natures.iter().for_each(|x| {
        sy.sym(x);
    });
    let mut refusals = cc.refusals;
    let slots = slots.map(|v| {
        v.into_iter()
            .rev()
            .map(|s| {
                let init = match s.init {
                    Ok(i) => i,
                    Err(k) => {
                        let i = cc.at[&k];
                        if out_at[i].is_none() {
                            let why = cc.preds[i].1.refusal.as_ref().map_or("None".into(), |r| format!("{}: {}", r.0, r.1));
                            refusals.push(((s.name.clone(), 1, None), "slot init refused".into(), why))
                        }
                        Init::Code(out_at[i])
                    }
                };
                sy.sym(&s.name);
                SlotOut { name: s.name, flag: s.flag, init, term: s.term }
            })
            .collect()
    });
    let refs = cc.refs.v;
    refs.iter().for_each(|x| {
        sy.sym(x);
    });
    Ok(Tmpl {
        def,
        cid,
        label: d.name.clone(),
        natures,
        preds,
        slots,
        refs,
        symbols: sy.v,
        pool,
        refusals,
        or_path: cc.or_path,
    })
}
/// a class's template, or (its name, construct, detail) of its refusal
pub type Made = Result<Tmpl, (S, String, String)>;
/// espc.compile_classes
pub fn compile_classes(u: &mut Unit) -> Result<Vec<Made>, Bail> {
    let (mut out, mut seen) = (Vec::new(), HashSet::default());
    for (i, d) in u.defs.iter().enumerate() {
        if &*d.kw != "class" || !seen.insert(d.name.clone()) {
            continue;
        }
        out.push(match compile_class(u, i) {
            Ok(t) => Ok(t),
            Err(E::Refuse(a, b)) => Err((d.name.clone(), a, b)),
            Err(E::Bail) => return Err(Bail),
        })
    }
    Ok(out)
}
