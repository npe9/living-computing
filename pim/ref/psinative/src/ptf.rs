//! Reading what is held: Unix compress (.Z) and a package's template file
//! (.ptf), as asm/ptfdump.py parse_bytes, psi/librarian.py _term, _tokens
//! and _headers read them (OURS).  No Python here; load.rs makes the
//! librarian's objects.  Anything irregular is None: the reference then
//! reads the same bytes and says what is wrong with them.

/// `gzip -dc` of a .Z file
pub fn uncompress(d: &[u8]) -> Option<Vec<u8>> {
    if d.len() < 3 || d[0] != 0x1f || d[1] != 0x9d {
        return None;
    }
    let (max, block) = ((d[2] & 0x1f) as u32, d[2] & 0x80 != 0);
    if !(9..=16).contains(&max) {
        return None;
    }
    let d = &d[3..];
    let mut out: Vec<u8> = Vec::with_capacity(d.len() * 4);
    // each code: where its string is in `out`, and its length
    let mut tab: Vec<(u32, u32)> = vec![(0, 0); 1 << 16];
    let first = if block { 257 } else { 256 };
    let (mut next, mut bits) = (first, 9u32);
    // the codes come in groups of eight, `bits` bytes a group; a change of
    // size starts a new group
    let (mut pos, mut group) = (0usize, 0usize);
    let mut prev: Option<(u32, u32)> = None;
    loop {
        if pos + bits as usize > d.len() * 8 {
            return Some(out);
        }
        let (b, s) = (pos / 8, pos % 8);
        let v = match d.get(b..b + 4) {
            Some(x) => u32::from_le_bytes([x[0], x[1], x[2], x[3]]),
            None => d[b..].iter().rev().fold(0, |v, x| v << 8 | *x as u32),
        };
        let code = (v >> s) & ((1 << bits) - 1);
        pos += bits as usize;
        if code == 256 && block {
            next = 256;
            pos = regroup(pos, group, bits);
            group = pos;
            bits = 9;
            prev = None;
            // compress's table starts again one entry early: the first code
            // after a clear makes entry 256, never used
            continue;
        }
        let at = out.len() as u32;
        let this = if code < 256 {
            out.push(code as u8);
            (at, 1)
        } else if code < next {
            let (p, n) = tab[code as usize];
            again(&mut out, p, n);
            (at, n)
        } else if let (true, Some((p, n))) = (code == next, prev) {
            again(&mut out, p, n);
            out.push(out[p as usize]);
            (at, n + 1)
        } else {
            return None;
        };
        if next < 1 << max {
            if let Some((p, n)) = prev {
                // the last string and this one's first byte, which follows it
                tab[next as usize] = (p, n + 1);
                next += 1;
            } else if block && next == 256 {
                next = 257;
            }
        }
        prev = Some(this);
        if next >= 1 << bits && bits < max {
            pos = regroup(pos, group, bits);
            group = pos;
            bits += 1;
        }
    }
}
/// the N bytes from P on, once more (they end before the end)
#[inline(always)]
fn again(out: &mut Vec<u8>, p: u32, n: u32) {
    let (p, n) = (p as usize, n as usize);
    if n > 16 {
        out.extend_from_within(p..p + n);
        return;
    }
    let at = out.len();
    out.resize(at + n, 0);
    for i in 0..n {
        out[at + i] = out[p + i]
    }
}
/// the start of the next group of eight codes of BITS bits
fn regroup(pos: usize, group: usize, bits: u32) -> usize {
    group + (pos - group).div_ceil(8 * bits as usize) * 8 * bits as usize
}

// ------------------------------------------------------------ characters
/// ptfdump.PUNCT
const PUNCT: [(u16, char); 33] = [
    (0x21, ' '), (0x24, ','), (0x25, '.'), (0x27, ':'), (0x28, ';'), (0x29, '?'), (0x2a, '!'), (0x32, '_'),
    (0x3f, '/'), (0x40, '\\'), (0x43, '|'), (0x47, '\''), (0x49, '"'), (0x4a, '('), (0x4b, ')'), (0x4e, '['),
    (0x4f, ']'), (0x50, '{'), (0x51, '}'), (0x5c, '+'), (0x5d, '-'), (0x61, '='), (0x63, '<'), (0x64, '>'),
    (0x70, '$'), (0x73, '%'), (0x74, '#'), (0x75, '&'), (0x76, '*'), (0x77, '@'), (0x30, '^'), (0x41, '~'),
    (0x2e, '`'),
];
fn punct(b: u16) -> Option<char> {
    PUNCT.iter().find(|x| x.0 == b).map(|x| x.1)
}
/// row 0x21's second byte for an ASCII character (espc._PUNCT_INV)
pub fn unpunct(c: char) -> Option<u16> {
    PUNCT.iter().find(|x| x.1 == c).map(|x| x.0)
}
/// ptfdump.ch over a string's words
pub fn text(w: &[u16]) -> String {
    let mut s = String::with_capacity(w.len());
    for &c in w {
        let (a, b) = (c >> 8, c & 255);
        if a == 0x23 && (0x21..0x7f).contains(&b) {
            s.push(b as u8 as char)
        } else if let (0x21, Some(p)) = (a, punct(b)) {
            s.push(p)
        } else {
            s.push_str(&format!("<{c:04x}>"))
        }
    }
    s
}

pub enum Attr {
    Text(Vec<u16>),
    Words(Vec<u16>),
}
pub struct Rec {
    pub id: Option<Attr>,
    pub syms: Vec<Vec<u16>>,
    pub body: Vec<u16>,
}
pub struct Package {
    pub name: Vec<u16>,
    pub attrs: Vec<(Vec<u16>, Attr)>,
    pub recs: Vec<Rec>,
}
struct Words<'a> {
    w: &'a [u16],
    i: usize,
}
impl Words<'_> {
    fn one(&mut self) -> Option<u16> {
        self.i += 1;
        self.w.get(self.i - 1).copied()
    }
    fn two(&mut self) -> Option<usize> {
        Some((self.one()? as usize) << 16 | self.one()? as usize)
    }
    fn take(&mut self, n: usize) -> Option<Vec<u16>> {
        self.i += n;
        Some(self.w.get(self.i - n..self.i)?.to_vec())
    }
    fn string(&mut self) -> Option<Vec<u16>> {
        let n = self.one()?;
        self.take(n as usize)
    }
    fn attrs(&mut self, n: usize) -> Option<Vec<(Vec<u16>, Attr)>> {
        let mut out = Vec::new();
        for _ in 0..n {
            let k = self.string()?;
            self.i += 2;
            let n = *self.w.get(self.i)?;
            let text = n != 0 && matches!(self.w.get(self.i + 1)? >> 8, 0x21 | 0x23);
            let v = self.string()?;
            out.push((k, if text { Attr::Text(v) } else { Attr::Words(v) }));
        }
        Some(out)
    }
}
pub fn words(d: &[u8]) -> Vec<u16> {
    d.chunks_exact(2).map(|b| u16::from_be_bytes([b[0], b[1]])).collect()
}
/// ptfdump.parse_bytes
pub fn parse(d: &[u8]) -> Option<Package> {
    let ws = words(d);
    let mut p = Words { w: &ws, i: 0 };
    if p.one()? != 1 {
        return None;
    }
    let name = p.string()?;
    let n = p.one()? as usize;
    let attrs = p.attrs(n)?;
    let nc = p.one()?;
    for _ in 0..nc {
        if p.one()? != 0x40 {
            return None;
        }
        p.string()?;
    }
    if (p.one()?, p.one()?, p.one()?) != (0, 0, nc) {
        return None;
    }
    let key: Vec<u16> = "class_id".chars().map(|c| if c == '_' { 0x2132 } else { 0x2300 | c as u16 }).collect();
    let mut recs = Vec::with_capacity(nc as usize);
    for _ in 0..nc {
        let end = p.two()? + p.i;
        let n = p.two()?;
        let id = p.attrs(n)?.into_iter().rfind(|(k, _)| *k == key).map(|(_, v)| v);
        let syms = (0..p.one()?).map(|_| p.string()).collect::<Option<Vec<_>>>()?;
        recs.push(Rec { id, syms, body: ws.get(p.i..end)?.to_vec() });
        p.i = end;
    }
    if p.i > ws.len() || ws.len() - p.i > 3 {
        return None;
    }
    Some(Package { name, attrs, recs })
}

/// a trailer or pool term (librarian._term, kl0._pterm)
#[derive(Clone, Debug, PartialEq)]
pub enum Term {
    Int(u32),
    Flt(u32),
    Atom(u16),
    Vec(Vec<Term>),
    Svec(Vec<Term>),
    List(Box<Term>, Box<Term>),
    Code(u16),
    Mod(u16),
    /// its element codes, or its bytes (0308)
    Str(Vec<u16>),
    Bytes(Vec<u8>),
    Raw(u16),
    /// the pool's `#Class`
    ClassRef(u16),
}
/// the term at I and where it ends.  POOL: kl0._pterm's two more forms
pub fn term(b: &[u16], i: usize, pool: bool) -> Option<(Term, usize)> {
    let at = |k: usize| b.get(k).copied();
    let w = at(i)?;
    if pool && w >> 8 == 0x8b && at(i + 1)? >> 8 == 0x0d {
        return Some((Term::ClassRef(at(i + 2)?), i + 3));
    }
    let two = |i: usize| Some((at(i)? as u32) << 16 | at(i + 1)? as u32);
    Some(match w {
        0x0000 => (Term::Int(two(i + 1)?), i + 3),
        0x0a00 => (Term::Flt(two(i + 1)?), i + 3),
        _ if w >> 8 == 1 => (Term::Atom(at(i + 1)?), i + 2),
        0x1800 | 0x1700 => {
            let (n, mut i, mut el) = (at(i + 1)?, i + 2, Vec::new());
            for _ in 0..n {
                let (e, j) = term(b, i, pool)?;
                el.push(e);
                i = j;
            }
            (if w == 0x1800 { Term::Vec(el) } else { Term::Svec(el) }, i)
        }
        0x0200 => {
            let (a, i) = term(b, i + 1, pool)?;
            let (d, i) = term(b, i, pool)?;
            (Term::List(Box::new(a), Box::new(d)), i)
        }
        0x0c00 if pool => (Term::Code(at(i + 1)?), i + 2),
        // the second word is looked at only here
        0x4b00 if at(i + 1)? == 0x4c00 => (Term::Code(at(i + 2)?), i + 3),
        0x1b00 => (Term::Mod(at(i + 1)?), i + 2),
        0x0308 => {
            let n = at(i + 1)? as usize;
            let nw = n.div_ceil(2);
            // as Python's slices: what there is
            let s = &b[(i + 2).min(b.len())..(i + 2 + nw).min(b.len())];
            let mut raw: Vec<u8> = s.iter().flat_map(|x| x.to_be_bytes()).collect();
            raw.truncate(n);
            (Term::Bytes(raw), i + 2 + nw)
        }
        _ if w >> 8 == 3 => {
            let n = at(i + 1)? as usize;
            (Term::Str(b[(i + 2).min(b.len())..(i + 2 + n).min(b.len())].to_vec()), i + 2 + n)
        }
        _ => (Term::Raw(w), i + 1),
    })
}

#[derive(Clone, Debug)]
pub struct Key {
    pub tag: u16,
    pub lo: u16,
    pub v: u32,
}
#[derive(Clone, Debug)]
pub struct Table {
    pub mask: u16,
    pub size: u16,
    pub ents: Vec<(Key, u16, u16)>,
}
#[derive(Clone, Debug)]
pub struct Tok {
    pub n: u32,
    pub key: Key,
    /// a hash table (tag a0): `key.lo` its operation
    pub table: Option<Box<Table>>,
}
/// the code cells from word 5 to word STOP (librarian._tokens)
pub fn tokens(b: &[u16], stop: usize) -> Option<Vec<Tok>> {
    let (mut i, mut n, mut out) = (5, *b.get(4)? as u32, Vec::new());
    let one = |i: usize| -> Option<(Key, usize)> {
        let (t, lo) = (*b.get(i)? >> 8, *b.get(i)? & 255);
        match t {
            0x00 | 0x0a | 0x20..=0x24 => {
                Some((Key { tag: t, lo, v: (*b.get(i + 1)? as u32) << 16 | *b.get(i + 2)? as u32 }, i + 3))
            }
            0x01 | 0x60 => Some((Key { tag: t, lo, v: *b.get(i + 1)? as u32 }, i + 2)),
            _ => None,
        }
    };
    while i < stop {
        if b[i] >> 8 == 0xa0 {
            let &[op, mask, cnt, size] = b.get(i + 1..i + 5)? else { return None };
            i += 5;
            let mut ents = Vec::with_capacity(cnt as usize);
            for _ in 0..cnt {
                let (k, j) = one(i)?;
                ents.push((k, *b.get(j)?, *b.get(j + 1)?));
                i = j + 2;
            }
            out.push(Tok { n, key: Key { tag: 0xa0, lo: op, v: 0 }, table: Some(Box::new(Table { mask, size, ents })) });
            // ptfdump.table_span
            n += mask as u32 + 1 + 2 * cnt as u32 + 2;
            continue;
        }
        let (key, j) = one(i)?;
        out.push(Tok { n, key, table: None });
        i = j;
        n += 1;
    }
    Some(out)
}
/// a predicate's header among the cells (librarian._headers)
#[derive(Clone, Copy)]
pub struct Head {
    pub off: u32,
    pub k: usize,
    pub name: u16,
    pub kind: u8,
    pub qual: u32,
    pub arity: u32,
}
/// in the order of their first finding, each offset's last
pub fn headers(cs: &[Tok]) -> Vec<Head> {
    let mut out: Vec<Head> = Vec::new();
    let mut at = std::collections::HashMap::new();
    for (k, w) in cs.windows(4).enumerate() {
        let (a, f, h, z) = (&w[0].key, &w[1].key, &w[2].key, &w[3].key);
        if a.tag == 1 && a.lo == 0 && f.tag == 0 && h.tag == 0x24 && z.tag == 0 && z.v == 0 && f.v & 255 == h.v >> 24 {
            let x = Head {
                off: h.v & 0xffff,
                k,
                name: a.v as u16,
                kind: (f.v >> 8) as u8,
                qual: f.v >> 16,
                arity: h.v >> 24,
            };
            let i = *at.entry(x.off).or_insert(out.len());
            if i == out.len() {
                out.push(x)
            } else {
                out[i] = x
            }
        }
    }
    out
}
