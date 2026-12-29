//! Reading ESP source: asm/simpos_census/esplex.py's lexer and operator-
//! precedence reader, espscan.py parse_file's walk over a file and
//! psi/espc.py class_defs (OURS).  No Python here.  `Bail`: something the
//! reference reads in a way not written here; it is to read the text.
use std::hash::{BuildHasherDefault, Hasher};
use std::rc::Rc;

/// a quick hash for tables of names (nothing is kept from an adversary)
#[derive(Default, Clone, Copy)]
pub struct Quick(u64);
impl Hasher for Quick {
    fn write(&mut self, b: &[u8]) {
        for c in b.chunks(8) {
            let mut v = [0; 8];
            v[..c.len()].copy_from_slice(c);
            self.write_u64(u64::from_le_bytes(v))
        }
    }
    fn write_u8(&mut self, v: u8) {
        self.write_u64(v as u64)
    }
    fn write_usize(&mut self, v: usize) {
        self.write_u64(v as u64)
    }
    fn write_u64(&mut self, v: u64) {
        self.0 = (self.0.rotate_left(5) ^ v).wrapping_mul(0x517c_c1b7_2722_0a95)
    }
    fn finish(&self) -> u64 {
        self.0 ^ self.0 >> 29
    }
}
pub type HashMap<K, V> = std::collections::HashMap<K, V, BuildHasherDefault<Quick>>;
pub type HashSet<K> = std::collections::HashSet<K, BuildHasherDefault<Quick>>;

pub type S = Rc<str>;
pub struct Bail;

pub enum N {
    Var(S),
    Num(S),
    Str(S),
    Atom(S),
    Qatom(S),
    /// the last: a comma term the source bracketed (esplex.Paren)
    Cmp(S, Vec<P>, bool),
    List(Vec<P>, Option<P>),
    Brace(P),
}
pub struct Node {
    pub n: N,
    pub line: Option<i64>,
}
pub type P = Rc<Node>;
pub fn node(n: N, line: Option<i64>) -> P {
    Rc::new(Node { n, line })
}
pub fn atom(s: &str, line: Option<i64>) -> P {
    node(N::Atom(s.into()), line)
}
impl Node {
    /// (functor, arguments) of a compound term
    pub fn cmp(&self) -> Option<(&str, &[P])> {
        match &self.n {
            N::Cmp(f, a, _) => Some((f, a)),
            _ => None,
        }
    }
    /// the arguments when this is F/K
    pub fn is(&self, f: &str, k: usize) -> Option<&[P]> {
        self.cmp().filter(|(g, a)| *g == f && a.len() == k).map(|(_, a)| a)
    }
    /// espc.atom_name
    pub fn atom_name(&self) -> Option<&S> {
        match &self.n {
            N::Atom(s) | N::Qatom(s) => Some(s),
            _ => None,
        }
    }
    pub fn plain_atom(&self) -> Option<&S> {
        match &self.n {
            N::Atom(s) => Some(s),
            _ => None,
        }
    }
}

/// Python's repr of a string
pub fn repr(s: &str) -> String {
    let q = if s.contains('\'') && !s.contains('"') { '"' } else { '\'' };
    let mut o = String::from(q);
    for c in s.chars() {
        let n = c as u32;
        match c {
            '\\' => o.push_str("\\\\"),
            '\n' => o.push_str("\\n"),
            '\r' => o.push_str("\\r"),
            '\t' => o.push_str("\\t"),
            _ if c == q => {
                o.push('\\');
                o.push(c)
            }
            _ if n < 0x20 || (0x7f..=0xa0).contains(&n) || n == 0xad => o.push_str(&format!("\\x{n:02x}")),
            _ if n > 0x7f
                && (space(c)
                    || (0xe000..0xf900).contains(&n)
                    || (0x200b..=0x200f).contains(&n)
                    || (0x2028..=0x202e).contains(&n)
                    || (0x2060..=0x206f).contains(&n)
                    || n == 0xfeff
                    || (0xfff0..=0xfffb).contains(&n)) =>
            {
                o.push_str(&format!("\\u{n:04x}"))
            }
            _ => o.push(c),
        }
    }
    o.push(q);
    o
}

// ---------------------------------------------------------------- tokens
#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Ty {
    Atom,
    Var,
    Num,
    Str,
    Qatom,
    Punct,
    End,
    Eof,
}
#[derive(Clone)]
pub struct Tok {
    pub ty: Ty,
    pub v: S,
    pub line: i64,
    /// white space before it
    pub ws: bool,
}
/// an operator's (type, priority) as prefix, infix and postfix
pub type Op = [Option<(String, i64)>; 3];
pub struct Ops {
    pub t: HashMap<String, Op>,
    /// those of symbol characters alone, the longest first
    sym: Vec<String>,
}
impl Ops {
    pub fn new(t: HashMap<String, Op>) -> Ops {
        let mut sym: Vec<String> = t.keys().filter(|k| !k.is_empty() && k.chars().all(symch)).cloned().collect();
        sym.sort_by_key(|s| std::cmp::Reverse(s.len()));
        Ops { t, sym }
    }
}
fn symch(c: char) -> bool {
    "+-*/\\^<>=~:.?@#&$`".contains(c)
}
/// str.isspace
fn space(c: char) -> bool {
    c.is_whitespace() || ('\x1c'..='\x1f').contains(&c)
}
/// esplex.isalnum_
fn alnum(c: char) -> bool {
    c.is_ascii_alphanumeric() || c == '_' || c > '\x7f' && !space(c)
}
/// \d; a digit of another script than JIS's is the reference's to read
fn digit(c: char) -> Result<bool, Bail> {
    if c.is_ascii_digit() || ('\u{ff10}'..='\u{ff19}').contains(&c) {
        Ok(true)
    } else if c > '\x7f' && c.is_numeric() && !('\u{3000}'..'\u{a000}').contains(&c) {
        Err(Bail)
    } else {
        Ok(false)
    }
}
/// esplex.tokenize
pub fn tokenize(text: &str, ops: &Ops) -> Result<Vec<Tok>, Bail> {
    let t: Vec<char> = text.chars().collect();
    let n = t.len();
    let mut out: Vec<Tok> = Vec::with_capacity(n / 4);
    let mut names: HashMap<String, S> = HashMap::default();
    let mut put = |out: &mut Vec<Tok>, ty: Ty, v: String, line: i64, ws: bool| {
        let v = match names.get(&v) {
            Some(s) => s.clone(),
            None => {
                let s: S = v.as_str().into();
                names.insert(v, s.clone());
                s
            }
        };
        out.push(Tok { ty, v, line, ws })
    };
    let s = |a: usize, b: usize| t[a.min(n)..b.min(n)].iter().collect::<String>();
    let digits = |mut i: usize| -> Result<usize, Bail> {
        while i < n && digit(t[i])? {
            i += 1
        }
        Ok(i)
    };
    let (mut i, mut line, mut ws) = (0, 1i64, true);
    while i < n {
        let c = t[i];
        if c == '\n' {
            line += 1;
            i += 1;
            ws = true;
            continue;
        }
        if space(c) || c == '\0' {
            i += 1;
            ws = true;
            continue;
        }
        if c == '%' {
            while i < n && t[i] != '\n' {
                i += 1
            }
            ws = true;
            continue;
        }
        if c == '/' && i + 1 < n && t[i + 1] == '*' {
            let mut j = i + 2;
            while j < n && !(t[j] == '*' && j + 1 < n && t[j + 1] == '/') {
                j += 1
            }
            let j = if j >= n { n } else { j + 2 };
            line += t[i..j].iter().filter(|c| **c == '\n').count() as i64;
            i = j;
            ws = true;
            continue;
        }
        let first = line;
        if digit(c)? {
            // radix ' digits
            if ('1'..='9').contains(&c) {
                let two = i + 1 < n && digit(t[i + 1])? && i + 2 < n && t[i + 2] == '\'';
                let q = if two { i + 2 } else { i + 1 };
                if q < n && t[q] == '\'' {
                    let mut j = q + 1;
                    while j < n && t[j].is_ascii_alphanumeric() {
                        j += 1
                    }
                    if j > q + 1 {
                        let radix = s(i, q).parse::<u32>().map_err(|_| Bail)?;
                        let d = s(q + 1, j);
                        if (2..=36).contains(&radix) && d.chars().all(|c| c.is_digit(radix)) {
                            // int('0x1f', 16) and its like are not digits alone
                            let v = u128::from_str_radix(&d, radix).map_err(|_| Bail)?;
                            put(&mut out, Ty::Num, v.to_string(), line, ws);
                            i = j;
                            ws = false;
                            continue;
                        } else if (2..=36).contains(&radix) && d.starts_with('0') && d.len() > 2 {
                            return Err(Bail);
                        }
                    }
                }
            }
            let j = digits(i)?;
            let quoted = j < n && t[j] == '\'' && j + 1 < n && t[j + 1] != '\n';
            if quoted && c == '0' && j == i + 1 {
                put(&mut out, Ty::Num, s(i, i + 3), line, ws);
                i += 3;
                ws = false;
                continue;
            }
            let mut e = j;
            if !quoted && j + 1 < n && t[j] == '.' && digit(t[j + 1])? {
                e = digits(j + 1)?;
                if e < n && (t[e] == 'e' || t[e] == 'E') {
                    let k = if e + 1 < n && (t[e + 1] == '+' || t[e + 1] == '-') { e + 2 } else { e + 1 };
                    let x = digits(k)?;
                    if x > k {
                        e = x
                    }
                }
            }
            put(&mut out, Ty::Num, s(i, e), line, ws);
            i = e;
        } else if c == '_' || c.is_ascii_uppercase() || alnum(c) {
            let mut j = i + 1;
            while j < n && alnum(t[j]) {
                j += 1
            }
            let ty = if c == '_' || c.is_ascii_uppercase() { Ty::Var } else { Ty::Atom };
            put(&mut out, ty, s(i, j), line, ws);
            i = j;
        } else if c == '"' || c == '\'' {
            let (mut j, mut b) = (i + 1, String::new());
            while j < n {
                if t[j] == c {
                    if j + 1 < n && t[j + 1] == c {
                        b.push(c);
                        j += 2;
                        continue;
                    }
                    break;
                }
                if t[j] == '\n' {
                    line += 1
                }
                b.push(t[j]);
                j += 1;
            }
            put(&mut out, if c == '"' { Ty::Str } else { Ty::Qatom }, b, first, ws);
            i = j + 1;
        } else if "()[]{},|".contains(c) {
            put(&mut out, Ty::Punct, c.to_string(), line, ws);
            i += 1;
        } else if c == '!' || c == ';' {
            put(&mut out, Ty::Atom, c.to_string(), line, ws);
            i += 1;
        } else if symch(c) {
            let mut j = i;
            while j < n && symch(t[j]) {
                j += 1
            }
            let r = s(i, j);
            if r == "." && (j >= n || space(t[j]) || t[j] == '%' || t[j] == '\0') {
                put(&mut out, Ty::End, r, line, ws);
                i = j;
                ws = true;
                continue;
            }
            let mut parts: Vec<String> = Vec::new();
            if !(ops.t.contains_key(&r) || r == "``" && j < n && t[j] == '(') {
                let mut k = 0;
                while k < r.len() {
                    match ops.sym.iter().find(|o| r[k..].starts_with(o.as_str())) {
                        Some(o) => {
                            parts.push(o.clone());
                            k += o.len()
                        }
                        None => {
                            parts.push(r[k..].to_string());
                            break;
                        }
                    }
                }
                if parts[1..].iter().any(|p| ops.t.get(p).is_some_and(|o| o[0].is_none())) {
                    parts.clear()
                } else if parts.len() > 1 {
                    // nothing that an operand could be follows: an atom
                    let k = (j..n).find(|k| !space(t[*k])).unwrap_or(n);
                    if (k < n && ",)]}|".contains(t[k])) || (r == "::" && j < n && t[j] == '(') {
                        // or `::(`: a functor (APRICOT/0)
                        parts.clear()
                    }
                }
            }
            if parts.is_empty() {
                parts.push(r)
            }
            for (k, p) in parts.into_iter().enumerate() {
                put(&mut out, Ty::Atom, p, line, ws && k == 0);
            }
            i = j;
        } else {
            put(&mut out, Ty::Atom, c.to_string(), line, ws);
            i += 1;
        }
        ws = false;
    }
    Ok(out)
}

// ---------------------------------------------------------------- reader
/// esplex.ParseError, its message made when it is kept
pub enum Bad {
    Expected(&'static str, Option<S>, i64),
    Unexpected(S, i64),
    End(i64),
    Trailing(i64),
}
impl Bad {
    pub fn text(&self) -> String {
        match self {
            Bad::Expected(v, got, l) => {
                format!("expected {} got {} at line {l}", repr(v), got.as_ref().map_or("None".into(), |g| repr(g)))
            }
            Bad::Unexpected(v, l) => format!("unexpected {} at line {l}", repr(v)),
            Bad::End(l) => format!("unexpected end at line {l}"),
            Bad::Trailing(l) => format!("trailing tokens at line {l}"),
        }
    }
}
type Read<X> = Result<X, Bad>;
struct Reader<'a> {
    t: &'a [Tok],
    i: usize,
    ops: &'a Ops,
}
impl<'a> Reader<'a> {
    fn ty(&self, k: usize) -> Ty {
        self.t.get(self.i + k).map_or(Ty::Eof, |t| t.ty)
    }
    fn v(&self, k: usize) -> Option<&'a S> {
        self.t.get(self.i + k).map(|t| &t.v)
    }
    fn line(&self, k: usize) -> i64 {
        self.t.get(self.i + k).or(self.t.last()).map_or(0, |t| t.line)
    }
    fn punct(&self, k: usize, c: &str) -> bool {
        self.t.get(self.i + k).is_some_and(|t| t.ty == Ty::Punct && &*t.v == c)
    }
    fn op(&self, k: usize) -> Option<&'a Op> {
        self.t.get(self.i + k).filter(|t| t.ty == Ty::Atom).and_then(|t| self.ops.t.get(&*t.v))
    }
    /// ... or a quoted atom that names one
    fn quoted_op(&self, k: usize) -> Option<&'a Op> {
        self.t.get(self.i + k).filter(|t| matches!(t.ty, Ty::Atom | Ty::Qatom)).and_then(|t| self.ops.t.get(&*t.v))
    }
    /// `(` with no space before it
    fn opens(&self, k: usize) -> bool {
        self.t.get(self.i + k).is_some_and(|t| t.ty == Ty::Punct && &*t.v == "(" && !t.ws)
    }
    fn expect(&mut self, c: &'static str) -> Read<()> {
        let ok = matches!(self.ty(0), Ty::Punct | Ty::Atom) && self.v(0).is_some_and(|v| &**v == c);
        let e = Bad::Expected(c, self.v(0).cloned(), self.line(0));
        self.i += 1;
        if ok {
            Ok(())
        } else {
            Err(e)
        }
    }
    fn functor_at(&self, k: usize) -> bool {
        matches!(self.ty(k), Ty::Atom | Ty::Qatom) && self.opens(k + 1)
    }
    fn starts_term(&self, k: usize) -> bool {
        match self.ty(k) {
            Ty::Eof | Ty::End => false,
            Ty::Punct => self.v(k).is_some_and(|v| matches!(&**v, "(" | "[" | "{")),
            _ => !self.op(k).is_some_and(|o| o[1].is_some() && o[0].is_none()),
        }
    }
    fn args(&mut self) -> Read<Vec<P>> {
        let mut out = vec![self.parse(999)?];
        while self.punct(0, ",") {
            self.i += 1;
            out.push(self.parse(999)?);
        }
        Ok(out)
    }
    fn primary(&mut self, maxp: i64) -> Read<(P, i64)> {
        let (ty, line) = (self.ty(0), self.line(0));
        let l = Some(line);
        let Some(v) = self.v(0).cloned() else {
            self.i += 1;
            return Err(Bad::End(line));
        };
        self.i += 1;
        let plain = |n: N| Ok((node(n, l), 0));
        match ty {
            Ty::Var => plain(N::Var(v)),
            Ty::Num => plain(N::Num(v)),
            Ty::Str => plain(N::Str(v)),
            Ty::End | Ty::Eof => Err(Bad::End(line)),
            Ty::Punct => match &*v {
                "(" => {
                    if (self.punct(0, ",") || self.punct(0, "|")) && self.punct(1, ")") {
                        let a = self.v(0).unwrap().clone();
                        self.i += 2;
                        return plain(N::Atom(a));
                    }
                    let t = self.parse(1200)?;
                    self.expect(")")?;
                    if t.is(",", 2).is_some() {
                        let N::Cmp(f, a, _) = &t.n else { unreachable!() };
                        return Ok((node(N::Cmp(f.clone(), a.clone(), true), t.line), 0));
                    }
                    Ok((t, 0))
                }
                "[" => {
                    if self.punct(0, "]") {
                        self.i += 1;
                        return plain(N::Atom("[]".into()));
                    }
                    let items = self.args()?;
                    let mut tail = None;
                    if self.punct(0, "|") {
                        self.i += 1;
                        tail = Some(self.parse(999)?);
                    }
                    self.expect("]")?;
                    plain(N::List(items, tail))
                }
                "{" => {
                    if self.v(0).is_some_and(|v| &**v == "}") {
                        self.i += 1;
                        return plain(N::Atom("{}".into()));
                    }
                    let t = self.parse(1200)?;
                    self.expect("}")?;
                    plain(N::Brace(t))
                }
                _ => Err(Bad::Unexpected(v, line)),
            },
            Ty::Atom | Ty::Qatom => {
                if self.opens(0) {
                    self.i += 1;
                    let a = self.args()?;
                    self.expect(")")?;
                    return plain(N::Cmp(v, a, false));
                }
                // esplex.Reader.quoted_prefix
                let named = ty == Ty::Atom || self.starts_term(0) && !self.quoted_op(0).is_some_and(|o| o[1].is_some());
                let op = if named { self.ops.t.get(&*v) } else { None };
                let Some(pre) = op.and_then(|o| o[0].as_ref()) else { return plain(N::Atom(v)) };
                if &*v == "-" && self.ty(0) == Ty::Num && !self.t[self.i].ws {
                    let s = format!("-{}", self.v(0).unwrap());
                    self.i += 1;
                    return plain(N::Num(s.as_str().into()));
                }
                let is = |k: usize, s: &str| self.ty(k) == Ty::Atom && self.v(k).is_some_and(|v| &**v == s);
                if &*v == "`" && is(0, "!") && !self.starts_term(1) {
                    let cut = node(N::Atom("!".into()), Some(self.line(0)));
                    self.i += 1;
                    return plain(N::Cmp(v, vec![cut], false));
                }
                // the class itself first among its superclasses
                let star = &*v == "nature"
                    && is(0, "*")
                    && (self.ty(1) == Ty::Eof || self.v(1).is_some_and(|v| matches!(&**v, "," | ";")));
                let infix = self.op(0).is_some_and(|o| o[1].is_some() && o[0].is_none());
                if star || self.functor_at(0) || self.starts_term(0) && !infix {
                    let max = if pre.0 == "fx" { pre.1 - 1 } else { pre.1 };
                    let save = self.i;
                    match self.parse(max) {
                        Ok(a) => {
                            let p = if pre.1 <= maxp { pre.1 } else { 0 };
                            return Ok((node(N::Cmp(v, vec![a], false), l), p));
                        }
                        Err(_) => self.i = save,
                    }
                }
                Ok((node(N::Atom(v), l), if pre.1 <= maxp { pre.1 } else { 0 }))
            }
        }
    }
    fn parse(&mut self, maxp: i64) -> Read<P> {
        let (mut left, mut lp) = self.primary(maxp)?;
        loop {
            let (ty, line) = (self.ty(0), Some(self.line(0)));
            let Some(name) = self.v(0) else { break };
            let op = match ty {
                Ty::Punct if matches!(&**name, "," | "|") => self.ops.t.get(&**name),
                Ty::Atom | Ty::Qatom => match self.quoted_op(0) {
                    None => break,
                    o => o,
                },
                _ => break,
            };
            let Some(op) = op else { break };
            if let Some((t, ip)) = &op[1] {
                let b = t.as_bytes();
                let la = if b[0] == b'x' { ip - 1 } else { *ip };
                let ra = if b[2] == b'x' { ip - 1 } else { *ip };
                if *ip <= maxp && lp <= la && (self.starts_term(1) || self.op(1).is_some()) {
                    let save = self.i;
                    self.i += 1;
                    match self.parse(ra) {
                        Ok(right) => {
                            left = node(N::Cmp(name.clone(), vec![left, right], false), line);
                            lp = *ip;
                            continue;
                        }
                        Err(e) => {
                            self.i = save;
                            if op[2].is_none() {
                                return Err(e);
                            }
                        }
                    }
                }
            }
            if let Some((_, pp)) = &op[2] {
                if *pp <= maxp {
                    self.i += 1;
                    left = node(N::Cmp(name.clone(), vec![left], false), line);
                    lp = *pp;
                    continue;
                }
            }
            break;
        }
        Ok(left)
    }
}
/// a whole token slice as one term
fn read(t: &[Tok], ops: &Ops) -> Read<P> {
    let mut r = Reader { t, i: 0, ops };
    let x = r.parse(1200)?;
    if r.i != t.len() {
        return Err(Bad::Trailing(r.line(0)));
    }
    Ok(x)
}

// ------------------------------------------------------------- definitions
pub type Named = (Option<S>, S);
/// espscan.name_of
pub fn name_of(t: &Node) -> Option<Named> {
    if let Some(a) = t.atom_name() {
        return Some((None, a.clone()));
    }
    if let Some([a, b]) = t.is("##", 2) {
        return Some((Some(a.plain_atom()?.clone()), b.plain_atom()?.clone()));
    }
    name_of(&t.is("#", 1)?[0])
}
/// espc.flat: the elements of a comma spine
pub fn flat(t: &P) -> Vec<P> {
    fn go(t: &P, out: &mut Vec<P>) {
        match t.is(",", 2) {
            Some(a) => {
                go(&a[0], out);
                go(&a[1], out)
            }
            None => out.push(t.clone()),
        }
    }
    let mut v = Vec::new();
    go(t, &mut v);
    v
}
#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Sec {
    Class,
    Instance,
    Local,
}
#[derive(Clone, Copy, PartialEq, Debug)]
pub enum Role {
    Primary,
    Before,
    After,
}
#[derive(Clone)]
pub struct ClauseD {
    pub sec: Sec,
    pub role: Role,
    pub method: bool,
    pub name: S,
    pub head: Vec<P>,
    pub body: Option<P>,
}
#[derive(Clone)]
pub struct SlotD {
    pub name: S,
    pub init: Option<P>,
    pub body: Option<P>,
    pub attribute: bool,
}
#[derive(Clone)]
pub struct Def {
    pub kw: S,
    pub name: S,
    pub pkg: Option<S>,
    pub bank: Option<Named>,
    pub line: i64,
    pub natures: Option<Vec<(S, S)>>,
    /// class, instance
    pub slots: [Vec<SlotD>; 2],
    pub clauses: Vec<ClauseD>,
    pub unparsed: Vec<(i64, String)>,
    pub skipped: Vec<(&'static str, S)>,
    pub macros: Vec<P>,
    pub dynamic: Vec<(S, i64)>,
    /// (inserta or insertz, c i or l, the clauses)
    pub inserts: Vec<(S, S, P)>,
}
pub enum Item {
    Clause(Role, bool, S, Vec<P>, Option<P>),
    Macro(S),
    NoReceiver(S),
    Nothing,
}
/// espc.item_clause
pub fn item_clause(term: &P) -> Item {
    let (mut role, mut t, mut body) = (Role::Primary, term.clone(), None);
    let role_of = |s: &str| if s == "before" { Role::Before } else { Role::After };
    for _ in 0..2 {
        let next = match t.cmp() {
            Some((f @ ("before" | "after"), [a])) => {
                role = role_of(f);
                Some(a.clone())
            }
            _ => None,
        };
        t = next.unwrap_or(t);
        if let Some([h, b]) = t.is(":-", 2) {
            body = Some(b.clone());
            let h = h.clone();
            t = h;
        }
        let next = match t.is(":", 2) {
            Some([a, b]) => match a.atom_name().map(|s| &**s) {
                Some(f @ ("before" | "after")) => {
                    role = role_of(f);
                    Some(node(N::Cmp(":".into(), vec![b.clone()], false), t.line))
                }
                _ => None,
            },
            _ => None,
        };
        t = next.unwrap_or(t);
    }
    if let Some([m]) = t.is(":", 1) {
        return match &m.n {
            N::Cmp(f, a, _) => Item::Clause(role, true, f.clone(), a.clone(), body),
            N::Atom(s) | N::Qatom(s) => Item::NoReceiver(s.clone()),
            _ => Item::Nothing,
        };
    }
    match &t.n {
        N::Cmp(f, a, _) => {
            if matches!(&**f, "=>" | "==>" | "-->") || matches!(&**f, "when" | "where" | "with" | "by") && a.len() == 2 {
                return Item::Macro(f.clone());
            }
            Item::Clause(role, false, f.clone(), a.clone(), body)
        }
        N::Atom(s) | N::Qatom(s) => Item::Clause(role, false, s.clone(), vec![], body),
        _ => Item::Nothing,
    }
}
pub fn int_text(s: &str) -> Result<i64, Bail> {
    if s.is_ascii() {
        s.parse().map_err(|_| Bail)
    } else {
        Err(Bail)
    }
}
/// espscan.slot_defs
fn slot_defs(term: &P, attribute: bool, out: &mut Vec<SlotD>) -> Result<(), Bail> {
    for s in flat(term) {
        let (s, body) = match s.is(":-", 2) {
            Some(a) => (a[0].clone(), Some(a[1].clone())),
            None => (s, None),
        };
        if let Some([nm, v]) = s.is(":=", 2) {
            let name = nm.atom_name().ok_or(Bail)?.clone();
            out.push(SlotD { name, init: Some(v.clone()), body, attribute });
        } else if let Some((nm, v)) = s.is("is", 2).and_then(|a| Some((a[0].atom_name()?, &a[1]))) {
            let init = node(N::Cmp("#is".into(), vec![v.clone()], false), Some(s.line.unwrap_or(0)));
            out.push(SlotD { name: nm.clone(), init: Some(init), body: None, attribute });
        } else if let Some(nm) = s.atom_name() {
            out.push(SlotD { name: nm.clone(), init: None, body: None, attribute });
        }
    }
    Ok(())
}
/// one item of a class's definition (the loop of espc.class_defs)
fn item(d: &mut Def, sec: Sec, term: &P) -> Result<(), Bail> {
    if let Some([a]) = term.is("nature", 1) {
        let v = d.natures.get_or_insert_with(Vec::new);
        for n in flat(a) {
            v.push(if n.plain_atom().is_some_and(|s| &**s == "*") {
                ("".into(), "*".into())
            } else if let Some((p, c)) = name_of(&n) {
                (p.unwrap_or("".into()), c)
            } else {
                ("".into(), "?".into())
            });
        }
        return Ok(());
    }
    if let Some((f @ ("attribute" | "component"), [a])) = term.cmp() {
        return slot_defs(a, f == "attribute", &mut d.slots[(sec != Sec::Class) as usize]);
    }
    if let Some([g]) = term.is(":-", 1) {
        if let Some([a]) = g.is("dynamic", 1) {
            let one = |p: &P| -> Result<Option<(S, i64)>, Bail> {
                let Some(("/", x)) = p.cmp() else { return Ok(None) };
                let N::Num(n) = &x.get(1).ok_or(Bail)?.n else { return Ok(None) };
                Ok(Some((name_of(&x[0]).ok_or(Bail)?.1, int_text(n)?)))
            };
            // a comma list of them, or one
            let (mut v, mut t) = (Vec::new(), a.clone());
            while let Some(x) = t.is(",", 2) {
                v.push(x[0].clone());
                let x = x[1].clone();
                t = x;
            }
            v.push(t);
            let all = v.iter().map(one).collect::<Result<Option<Vec<_>>, Bail>>()?;
            if let Some(all) = all {
                d.dynamic.extend(all);
                return Ok(());
            }
        }
        if &*d.kw == "macro_bank" {
            if let Some((f @ ("inserta" | "insertz"), [t, cl])) = g.cmp() {
                if let Some(t) = t.atom_name().filter(|t| matches!(&***t, "c" | "i" | "l")) {
                    d.inserts.push((f.into(), t.clone(), cl.clone()));
                    return Ok(());
                }
            }
        }
        d.skipped.push(("directive", g.cmp().map_or("?".into(), |(f, _)| f.into())));
        return Ok(());
    }
    let line = d.line;
    match item_clause(term) {
        Item::NoReceiver(m) => d.unparsed.push((line, format!("method head: :{m} with no receiver"))),
        Item::Nothing => d.unparsed.push((line, "not a clause".into())),
        Item::Macro(f) => {
            d.skipped.push(("macro", f));
            d.macros.push(term.clone());
        }
        Item::Clause(_, true, ..) if sec == Sec::Local => {
            d.unparsed.push((line, "method head in the local part".into()))
        }
        Item::Clause(_, false, nm, head, _) if sec != Sec::Local => {
            d.unparsed.push((line, format!("local clause {nm}/{} outside the local part", head.len())))
        }
        Item::Clause(role, method, name, head, body) => {
            d.clauses.push(ClauseD { sec, role, method, name, head, body })
        }
    }
    Ok(())
}
fn is_atom(t: &Tok, s: &[&str]) -> bool {
    t.ty == Ty::Atom && s.contains(&&*t.v)
}
fn class_word(t: &Tok) -> bool {
    is_atom(t, &["class", "macro_bank"])
}
/// espc.parse_text: espscan.parse_file, then class_defs -> (the classes, the
/// items not parsed)
pub fn definitions(text: &str, ops: &Ops) -> Result<(Vec<Def>, i64), Bail> {
    let toks = tokenize(text, ops)?;
    let mut segs: Vec<&[Tok]> = toks.split(|t| t.ty == Ty::End).collect();
    if segs.last().is_some_and(|s| s.is_empty()) {
        segs.pop();
    }
    let (mut out, mut nerr) = (Vec::new(), 0);
    let mut parts = Vec::with_capacity(segs.len());
    for seg in segs {
        // text before a line's first `class` is split off
        let cut = (1..seg.len()).find(|&j| {
            class_word(&seg[j])
                && seg[j - 1].line < seg[j].line
                && seg[j..(j + 12).min(seg.len())].iter().any(|t| is_atom(t, &["has"]))
        });
        match cut {
            Some(j) if !class_word(&seg[0]) => parts.extend([&seg[..j], &seg[j..]]),
            _ => parts.push(seg),
        }
    }
    let bracket = |t: &Tok| match (t.ty, &*t.v) {
        (Ty::Punct, "(" | "[" | "{") => 1,
        (Ty::Punct, ")" | "]" | "}") => -1,
        _ => 0,
    };
    for seg in parts {
        if seg.is_empty() {
            continue;
        }
        if !class_word(&seg[0]) {
            nerr += read(seg, ops).is_err() as i64;
            continue;
        }
        let mut depth = 0;
        let has = seg.iter().position(|t| {
            let b = bracket(t);
            depth += b;
            b == 0 && depth == 0 && is_atom(t, &["has"])
        });
        let Some(has) = has else {
            nerr += 1;
            continue;
        };
        let header = &seg[1..has];
        let first = || header.first().map_or("?".into(), |t| t.v.clone());
        // espscan.header_info: what follows its term is not asked about
        let mut r = Reader { t: header, i: 0, ops };
        let (name, pkg, bank) = match r.parse(1200) {
            Err(_) => (first(), None, None),
            Ok(t) => {
                let (t, bank) = match t.cmp() {
                    Some(("with_macro", a)) => (a[0].clone(), name_of(a.get(1).ok_or(Bail)?)),
                    _ => (t, None),
                };
                match name_of(&t) {
                    Some((p, n)) => (n, p, bank),
                    None => (first(), None, bank),
                }
            }
        };
        let mut d = Def {
            kw: seg[0].v.clone(),
            name,
            pkg,
            bank,
            line: seg[0].line,
            natures: None,
            slots: [vec![], vec![]],
            clauses: vec![],
            unparsed: vec![],
            skipped: vec![],
            macros: vec![],
            dynamic: vec![],
            inserts: vec![],
        };
        let mut depth = 0;
        let mut sec = Sec::Class;
        // esplex.split_top at `;`
        for it in seg[has + 1..].split(|t| {
            depth += bracket(t);
            depth == 0 && is_atom(t, &[";"])
        }) {
            let mut it = it;
            while !it.is_empty()
                && is_atom(&it[0], &["instance", "local"])
                && !(it.len() > 1 && it[1].ty == Ty::Punct && &*it[1].v == "(" && !it[1].ws)
            {
                sec = if &*it[0].v == "local" { Sec::Local } else { Sec::Instance };
                it = &it[1..];
            }
            if it.is_empty() || it.len() == 1 && is_atom(&it[0], &["end"]) {
                continue;
            }
            match read(it, ops) {
                Ok(t) => item(&mut d, sec, &t)?,
                Err(e) => {
                    nerr += 1;
                    d.unparsed.push((it[0].line, e.text()))
                }
            }
        }
        out.push(d);
    }
    Ok((out, nerr))
}
