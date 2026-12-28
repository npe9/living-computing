//! A macro rule's own body, run when the rule is applied: psi/espc.py
//! MacroEval (OURS), which knows what the held bodies use and refuses
//! anything else.
use crate::esp::*;
use crate::espc::{E, Q};
use std::cell::RefCell;
use std::rc::Rc;

/// a term of the evaluator
#[derive(Clone)]
enum M {
    Int(i128),
    Atom(S),
    Var(Rc<RefCell<Option<M>>>),
    Cmp(S, Rc<Vec<M>>),
    /// the bank itself, whose slots the body reads and sets
    Bank,
}
type Env = HashMap<S, M>;
type Trail = Vec<Rc<RefCell<Option<M>>>>;

/// a bank's slots and its local predicates, for one compile unit
pub struct Eval {
    name: S,
    state: HashMap<S, Option<M>>,
    locals: HashMap<(S, usize), Vec<Rc<ClauseD>>>,
    steps: usize,
}
fn refuse<X>(d: String) -> Q<X> {
    Err(E::Refuse("macro rule".into(), d))
}
fn var() -> M {
    M::Var(Rc::new(RefCell::new(None)))
}
fn deref(t: &M) -> M {
    let mut t = t.clone();
    loop {
        let n = match &t {
            M::Var(v) => v.borrow().clone(),
            _ => None,
        };
        match n {
            Some(x) => t = x,
            None => return t,
        }
    }
}
fn term(t: &Node, env: &mut Env) -> Q<M> {
    Ok(match &t.n {
        N::Num(s) => {
            let d = s.strip_prefix('-').unwrap_or(s);
            if d.is_empty() || !d.bytes().all(|b| b.is_ascii_digit()) {
                return if s.is_ascii() { refuse(format!("number {} in a macro body", repr(s))) } else { Err(E::Bail) };
            }
            M::Int(s.parse().map_err(|_| E::Bail)?)
        }
        N::Atom(s) => M::Atom(s.clone()),
        N::Var(s) if &**s == "_" => var(),
        N::Var(s) => env.entry(s.clone()).or_insert_with(var).clone(),
        N::Cmp(f, a, _) => M::Cmp(f.clone(), Rc::new(a.iter().map(|x| term(x, env)).collect::<Q<_>>()?)),
        N::Qatom(_) => return refuse("qatom term in a macro body".into()),
        N::Str(_) => return refuse("str term in a macro body".into()),
        N::List(..) => return refuse("list term in a macro body".into()),
        // a vector: name {}, no atom's
        N::Brace(t) => {
            let (mut els, mut t) = (Vec::new(), t);
            while let N::Cmp(f, a, _) = &t.n {
                if &**f != "," || a.len() != 2 {
                    break;
                }
                els.push(term(&a[0], env)?);
                t = &a[1]
            }
            els.push(term(t, env)?);
            M::Cmp(VECTOR.into(), Rc::new(els))
        }
    })
}
const VECTOR: &str = "{}";
/// an argument of a local predicate: a sum of numbers is its value
fn summed(t: &M) -> Q<M> {
    if let M::Cmp(f, a) = deref(t) {
        if (&*f == "+" || &*f == "-") && a.len() == 2 {
            if let (M::Int(x), M::Int(y)) = (deref(&summed(&a[0])?), deref(&summed(&a[1])?)) {
                return Ok(M::Int(if &*f == "+" { x.checked_add(y) } else { x.checked_sub(y) }.ok_or(E::Bail)?));
            }
        }
    }
    Ok(t.clone())
}
fn ground(t: &M) -> bool {
    match deref(t) {
        M::Var(_) => false,
        M::Cmp(_, a) => a.iter().all(ground),
        _ => true,
    }
}
fn unify(a: &M, b: &M, trail: &mut Trail) -> bool {
    match (deref(a), deref(b)) {
        (M::Var(x), M::Var(y)) if Rc::ptr_eq(&x, &y) => true,
        (M::Var(x), t) | (t, M::Var(x)) => {
            *x.borrow_mut() = Some(t);
            trail.push(x);
            true
        }
        (M::Int(x), M::Int(y)) => x == y,
        (M::Atom(x), M::Atom(y)) => x == y,
        (M::Bank, M::Bank) => true,
        (M::Cmp(f, x), M::Cmp(g, y)) => {
            f == g && x.len() == y.len() && x.iter().zip(y.iter()).all(|(a, b)| unify(a, b, trail))
        }
        _ => false,
    }
}
fn undo(trail: &mut Trail, n: usize) {
    for v in trail.drain(n..).rev() {
        *v.borrow_mut() = None
    }
}
fn conj(t: &M, out: &mut Vec<M>) {
    let t = deref(t);
    match &t {
        M::Cmp(f, a) if &**f == "," && a.len() == 2 => {
            conj(&a[0], out);
            conj(&a[1], out)
        }
        _ => out.push(t),
    }
}
/// what follows a solution: true, and no other is asked for
type Next<'a> = &'a mut dyn FnMut(&mut Eval, &mut Trail) -> Q<bool>;

impl Eval {
    /// BANKS: the bank's definitions in its order of look-up
    pub fn new(name: &S, banks: &[&Def]) -> Q<Eval> {
        let mut e = Eval { name: name.clone(), state: HashMap::default(), locals: HashMap::default(), steps: 0 };
        for d in banks {
            for s in d.slots.iter().flatten() {
                let v = match &s.init {
                    None => None,
                    Some(t) => {
                        let v = term(t, &mut Env::default())?;
                        if !ground(&v) {
                            return Err(E::Bail);
                        }
                        Some(v)
                    }
                };
                e.state.entry(s.name.clone()).or_insert(v);
            }
            for c in d.clauses.iter().filter(|c| !c.method) {
                e.locals.entry((c.name.clone(), c.head.len())).or_default().push(Rc::new(c.clone()))
            }
        }
        Ok(e)
    }
    fn tree(&self, t: &M, line: i64) -> Q<P> {
        let l = Some(line);
        Ok(match deref(t) {
            M::Var(_) => return refuse(format!("bank {}: the expansion is not ground", self.name)),
            M::Int(n) => node(N::Num(n.to_string().into()), l),
            M::Atom(s) => node(N::Atom(s), l),
            M::Cmp(f, a) if &*f == VECTOR => {
                let mut els = a.iter().map(|x| self.tree(x, line)).collect::<Q<Vec<P>>>()?;
                let mut t = els.pop().ok_or(E::Bail)?;
                while let Some(x) = els.pop() {
                    t = node(N::Cmp(",".into(), vec![x, t], false), l)
                }
                node(N::Brace(t), l)
            }
            M::Cmp(f, a) => node(N::Cmp(f, a.iter().map(|x| self.tree(x, line)).collect::<Q<_>>()?, false), l),
            M::Bank => return Err(E::Bail),
        })
    }
    /// `Bank!Slot`: the slot's name
    fn slot(&self, a: &[M]) -> Q<S> {
        let (M::Bank, M::Atom(s)) = (deref(&a[0]), deref(&a[1])) else { return Err(E::Bail) };
        if !self.state.contains_key(&s) {
            return refuse(format!("bank {} has no slot {s}", self.name));
        }
        Ok(s)
    }
    fn arith(&self, t: &M) -> Q<i128> {
        match deref(t) {
            M::Int(n) => Ok(n),
            M::Cmp(f, a) => match (&*f, &a[..]) {
                ("!", [_, _]) => match &self.state[&self.slot(&a)?] {
                    Some(M::Int(n)) => Ok(*n),
                    _ => Err(E::Bail),
                },
                (op @ ("+" | "-" | "*"), [x, y]) => {
                    let (x, y) = (self.arith(x)?, self.arith(y)?);
                    match op {
                        "+" => x.checked_add(y),
                        "-" => x.checked_sub(y),
                        _ => x.checked_mul(y),
                    }
                    .ok_or(E::Bail)
                }
                ("-", [x]) => Ok(-self.arith(x)?),
                _ => Err(E::Bail),
            },
            _ => Err(E::Bail),
        }
    }
    /// an operand of =/2: a slot read is its value
    fn read(&self, t: &M) -> Q<M> {
        if let M::Cmp(f, a) = deref(t) {
            if &*f == "!" && a.len() == 2 {
                return self.state[&self.slot(&a)?].clone().ok_or(E::Bail);
            }
        }
        Ok(t.clone())
    }
    fn goals(&mut self, gs: &[M], cut: &mut bool, trail: &mut Trail, depth: usize, next: Next) -> Q<bool> {
        let Some((g, rest)) = gs.split_first() else { return next(self, trail) };
        let g = deref(g);
        if matches!(&g, M::Atom(s) if &**s == "!") {
            let stop = self.goals(rest, cut, trail, depth, next)?;
            *cut = true;
            return Ok(stop);
        }
        let mut stopped = false;
        self.call(&g, trail, depth, &mut |e, t| {
            stopped = e.goals(rest, cut, t, depth, next)?;
            // a cut after this goal: no more of its solutions
            Ok(stopped || *cut)
        })?;
        Ok(stopped)
    }
    fn call(&mut self, g: &M, trail: &mut Trail, depth: usize, next: Next) -> Q<bool> {
        self.steps += 1;
        if self.steps > 10000 || depth > 200 {
            return refuse(format!("bank {}: body over 10000 steps", self.name));
        }
        let (f, a) = match g {
            M::Atom(s) if &**s == "true" => return next(self, trail),
            M::Atom(s) if &**s == "fail" => return Ok(false),
            M::Atom(s) => return refuse(format!("bank {}: goal ('a', {})", self.name, repr(s))),
            M::Cmp(f, a) => (f, a),
            _ => return Err(E::Bail),
        };
        match (&**f, &a[..]) {
            ("integer", [x]) => {
                return if matches!(deref(x), M::Int(_)) { next(self, trail) } else { Ok(false) };
            }
            ("=", [x, y]) => {
                let n = trail.len();
                let (x, y) = (self.read(x)?, self.read(y)?);
                let stop = unify(&x, &y, trail) && next(self, trail)?;
                if !stop {
                    undo(trail, n)
                }
                return Ok(stop);
            }
            (":=", [x, y]) => {
                let s = match deref(x) {
                    M::Cmp(f, a) if &*f == "!" && a.len() == 2 => self.slot(&a)?,
                    _ => return Err(E::Bail),
                };
                let v = self.arith(y)?;
                self.state.insert(s, Some(M::Int(v)));
                return next(self, trail);
            }
            ("stack_vector" | "vector_element" | "new_stack_vector", _) if !self.locals.contains_key(&(f.clone(), a.len())) => {
                let v = match a.first().map(deref) {
                    Some(M::Cmp(g, v)) if &*g == VECTOR => Some(v),
                    _ => None,
                };
                let n = trail.len();
                let ok = match (&**f, &a[1..], v, a.get(1).map(deref)) {
                    ("stack_vector", [x], Some(v), _) => unify(x, &M::Int(v.len() as i128), trail),
                    ("vector_element", [_, e], Some(v), Some(M::Int(i))) => {
                        i >= 0 && i < v.len() as i128 && unify(&v[i as usize], e, trail)
                    }
                    // its fresh variables are numbered with espc.py's banks
                    ("new_stack_vector", [_], _, Some(M::Int(_))) => return Err(E::Bail),
                    _ => return refuse(format!("bank {}: goal {f}/{} in a macro body", self.name, a.len())),
                };
                let stop = ok && next(self, trail)?;
                if !stop {
                    undo(trail, n)
                }
                return Ok(stop);
            }
            _ => {}
        }
        let a = a.iter().map(summed).collect::<Q<Vec<M>>>()?;
        let Some(cs) = self.locals.get(&(f.clone(), a.len())).cloned() else {
            return refuse(format!("bank {}: goal {f}/{} in a macro body", self.name, a.len()));
        };
        let mut cut = false;
        for c in cs {
            let mut env = Env::default();
            let head = c.head.iter().map(|h| term(h, &mut env)).collect::<Q<Vec<M>>>()?;
            let mut body = Vec::new();
            if let Some(b) = &c.body {
                conj(&term(b, &mut env)?, &mut body)
            }
            let n = trail.len();
            if head.iter().zip(a.iter()).all(|(h, x)| unify(h, x, trail))
                && self.goals(&body, &mut cut, trail, depth + 1, next)?
            {
                return Ok(true);
            }
            undo(trail, n);
            if cut {
                break;
            }
        }
        Ok(false)
    }
    /// the expansion of `Pattern => EXP [by BY] :- BODY`, whose pattern
    /// matched with B; None: the body fails
    pub fn apply(&mut self, exp: &P, by: Option<&P>, body: &P, b: &[(S, P)], line: i64) -> Q<Option<P>> {
        let mut env = Env::default();
        for (s, t) in b {
            // (an argument carried through as the source wrote it: espc.py's)
            let v = term(t, &mut Env::default()).map_err(|_| E::Bail)?;
            if !ground(&v) {
                return Err(E::Bail);
            }
            env.insert(s.clone(), v);
        }
        if let Some(v) = by {
            let N::Var(s) = &v.n else { return Err(E::Bail) };
            env.insert(s.clone(), M::Bank);
        }
        let res = term(exp, &mut env)?;
        let mut gs = Vec::new();
        conj(&term(body, &mut env)?, &mut gs);
        let mut out = None;
        self.goals(&gs, &mut false, &mut Vec::new(), 0, &mut |e, _| {
            out = Some(e.tree(&res, line)?);
            Ok(true)
        })?;
        Ok(out)
    }
}
