//! A minimal JSON reader and writer (no dependencies): enough for the
//! snapshot's state.json and the bridge's result line.

use std::collections::BTreeMap;

#[derive(Clone, Debug, PartialEq)]
pub enum J {
    Null,
    Bool(bool),
    Num(f64, Option<i128>),
    Str(String),
    Arr(Vec<J>),
    Obj(Vec<(String, J)>),
}

impl J {
    pub fn get(&self, k: &str) -> &J {
        match self {
            J::Obj(v) => v.iter().find(|(a, _)| a == k).map(|(_, b)| b).unwrap_or(&J::Null),
            _ => &J::Null,
        }
    }
    pub fn i(&self) -> i128 {
        match self {
            J::Num(_, Some(i)) => *i,
            J::Num(f, None) => *f as i128,
            J::Bool(b) => *b as i128,
            _ => panic!("json: not a number: {:?}", self),
        }
    }
    pub fn u(&self) -> u64 {
        self.i() as u64
    }
    pub fn is_null(&self) -> bool {
        matches!(self, J::Null)
    }
    pub fn b(&self) -> bool {
        match self {
            J::Bool(b) => *b,
            _ => panic!("json: not a bool"),
        }
    }
    pub fn s(&self) -> &str {
        match self {
            J::Str(s) => s,
            _ => panic!("json: not a string: {:?}", self),
        }
    }
    pub fn arr(&self) -> &[J] {
        match self {
            J::Arr(v) => v,
            _ => panic!("json: not an array: {:?}", self),
        }
    }
    pub fn obj(&self) -> &[(String, J)] {
        match self {
            J::Obj(v) => v,
            _ => panic!("json: not an object"),
        }
    }
    pub fn map(&self) -> BTreeMap<String, J> {
        self.obj().iter().cloned().collect()
    }
}

pub fn parse(s: &str) -> J {
    let b = s.as_bytes();
    let mut p = 0;
    let v = value(b, &mut p);
    ws(b, &mut p);
    assert!(p == b.len(), "json: trailing data at {}", p);
    v
}

fn ws(b: &[u8], p: &mut usize) {
    while *p < b.len() && (b[*p] as char).is_ascii_whitespace() {
        *p += 1;
    }
}

fn value(b: &[u8], p: &mut usize) -> J {
    ws(b, p);
    match b[*p] {
        b'{' => {
            *p += 1;
            let mut out = vec![];
            ws(b, p);
            if b[*p] == b'}' {
                *p += 1;
                return J::Obj(out);
            }
            loop {
                ws(b, p);
                let k = match value(b, p) {
                    J::Str(s) => s,
                    x => panic!("json: key {:?}", x),
                };
                ws(b, p);
                assert_eq!(b[*p], b':');
                *p += 1;
                let v = value(b, p);
                out.push((k, v));
                ws(b, p);
                if b[*p] == b',' {
                    *p += 1;
                    continue;
                }
                assert_eq!(b[*p], b'}');
                *p += 1;
                return J::Obj(out);
            }
        }
        b'[' => {
            *p += 1;
            let mut out = vec![];
            ws(b, p);
            if b[*p] == b']' {
                *p += 1;
                return J::Arr(out);
            }
            loop {
                out.push(value(b, p));
                ws(b, p);
                if b[*p] == b',' {
                    *p += 1;
                    continue;
                }
                assert_eq!(b[*p], b']');
                *p += 1;
                return J::Arr(out);
            }
        }
        b'"' => {
            *p += 1;
            let mut s = String::new();
            loop {
                let c = b[*p];
                *p += 1;
                match c {
                    b'"' => return J::Str(s),
                    b'\\' => {
                        let e = b[*p];
                        *p += 1;
                        match e {
                            b'n' => s.push('\n'),
                            b't' => s.push('\t'),
                            b'r' => s.push('\r'),
                            b'b' => s.push('\u{8}'),
                            b'f' => s.push('\u{c}'),
                            b'u' => {
                                let h = std::str::from_utf8(&b[*p..*p + 4]).unwrap();
                                *p += 4;
                                let mut cp = u32::from_str_radix(h, 16).unwrap();
                                if (0xd800..0xdc00).contains(&cp) && b[*p] == b'\\' && b[*p + 1] == b'u' {
                                    let h2 = std::str::from_utf8(&b[*p + 2..*p + 6]).unwrap();
                                    let lo = u32::from_str_radix(h2, 16).unwrap();
                                    *p += 6;
                                    cp = 0x10000 + ((cp - 0xd800) << 10) + (lo - 0xdc00);
                                }
                                s.push(char::from_u32(cp).unwrap_or('\u{fffd}'));
                            }
                            x => s.push(x as char),
                        }
                    }
                    _ => {
                        // UTF-8 continuation bytes are copied as they come
                        let start = *p - 1;
                        let mut end = *p;
                        while end < b.len() && b[end] & 0xc0 == 0x80 {
                            end += 1;
                        }
                        s.push_str(std::str::from_utf8(&b[start..end]).unwrap());
                        *p = end;
                    }
                }
            }
        }
        b't' => {
            *p += 4;
            J::Bool(true)
        }
        b'f' => {
            *p += 5;
            J::Bool(false)
        }
        b'n' => {
            *p += 4;
            J::Null
        }
        _ => {
            let start = *p;
            while *p < b.len() && b"+-0123456789.eE".contains(&b[*p]) {
                *p += 1;
            }
            let t = std::str::from_utf8(&b[start..*p]).unwrap();
            J::Num(t.parse::<f64>().unwrap(), t.parse::<i128>().ok())
        }
    }
}

/// A JSON string literal
pub fn quote(s: &str) -> String {
    let mut o = String::with_capacity(s.len() + 2);
    o.push('"');
    for c in s.chars() {
        match c {
            '"' => o.push_str("\\\""),
            '\\' => o.push_str("\\\\"),
            '\n' => o.push_str("\\n"),
            '\r' => o.push_str("\\r"),
            '\t' => o.push_str("\\t"),
            c if (c as u32) < 0x20 => o.push_str(&format!("\\u{:04x}", c as u32)),
            c => o.push(c),
        }
    }
    o.push('"');
    o
}
