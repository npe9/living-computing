//! Python's dict and the values pimm_pe.py logs (OURS, S3).
//!
//! `PyDict` keeps insertion order as a Python dict does: an update of a
//! key keeps its place, a deletion forgets it, a re-insertion goes to
//! the end.  pimm_pe.py walks several of its tables in that order (a
//! shoen's homes at a goal switch, a collection's rebuilt tables), and
//! what it sends and logs follows, so the order is part of the protocol.
//!
//! `PV` is a Python value of the System's log and anomalies (tuples of
//! strings and ints, a home's dict), written back to the Python side
//! as it was (ref/native/pe_native.py decodes it).

use std::collections::HashMap;
use std::hash::Hash;

#[derive(Clone, Debug)]
pub struct PyDict<K: Hash + Eq + Clone, V> {
    slots: Vec<Option<(K, V)>>,
    idx: HashMap<K, usize>,
}

impl<K: Hash + Eq + Clone, V> Default for PyDict<K, V> {
    fn default() -> Self {
        PyDict { slots: vec![], idx: HashMap::new() }
    }
}

impl<K: Hash + Eq + Clone, V> PyDict<K, V> {
    pub fn new() -> Self {
        Self::default()
    }
    pub fn len(&self) -> usize {
        self.idx.len()
    }
    pub fn is_empty(&self) -> bool {
        self.idx.is_empty()
    }
    pub fn contains_key(&self, k: &K) -> bool {
        self.idx.contains_key(k)
    }
    pub fn get(&self, k: &K) -> Option<&V> {
        self.idx.get(k).map(|&i| &self.slots[i].as_ref().unwrap().1)
    }
    pub fn get_mut(&mut self, k: &K) -> Option<&mut V> {
        match self.idx.get(k) {
            Some(&i) => Some(&mut self.slots[i].as_mut().unwrap().1),
            None => None,
        }
    }
    /// d[k] = v: an existing key keeps its place
    pub fn insert(&mut self, k: K, v: V) {
        if let Some(&i) = self.idx.get(&k) {
            self.slots[i].as_mut().unwrap().1 = v;
            return;
        }
        self.idx.insert(k.clone(), self.slots.len());
        self.slots.push(Some((k, v)));
    }
    /// d.pop(k)
    pub fn remove(&mut self, k: &K) -> Option<V> {
        let i = self.idx.remove(k)?;
        let (_, v) = self.slots[i].take().unwrap();
        if self.slots.len() > 32 && self.idx.len() * 2 < self.slots.len() {
            self.compact();
        }
        Some(v)
    }
    fn compact(&mut self) {
        let old = std::mem::take(&mut self.slots);
        self.idx.clear();
        for (k, v) in old.into_iter().flatten() {
            self.idx.insert(k.clone(), self.slots.len());
            self.slots.push(Some((k, v)));
        }
    }
    pub fn iter(&self) -> impl Iterator<Item = (&K, &V)> {
        self.slots.iter().filter_map(|s| s.as_ref().map(|(k, v)| (k, v)))
    }
    pub fn keys(&self) -> Vec<K> {
        self.iter().map(|(k, _)| k.clone()).collect()
    }
    pub fn values(&self) -> impl Iterator<Item = &V> {
        self.iter().map(|(_, v)| v)
    }
    pub fn clear(&mut self) {
        self.slots.clear();
        self.idx.clear();
    }
}

/// A Python value of the log: None, a bool, an int, a str, a tuple, a
/// list, a dict (in order)
#[derive(Clone, Debug, PartialEq, Eq, Hash, PartialOrd, Ord)]
pub enum PV {
    None,
    Bool(bool),
    Int(i128),
    Str(String),
    Tuple(Vec<PV>),
    List(Vec<PV>),
    Dict(Vec<(PV, PV)>),
}

pub fn s(x: &str) -> PV {
    PV::Str(x.to_string())
}

pub fn i(x: impl Into<i128>) -> PV {
    PV::Int(x.into())
}

impl PV {
    /// JSON: ints and strings as they are, a list as an array, a tuple
    /// {"t": [...]}, a dict {"d": [[k, v], ...]}
    pub fn json(&self) -> String {
        match self {
            PV::None => "null".into(),
            PV::Bool(b) => if *b { "true".into() } else { "false".into() },
            PV::Int(x) => x.to_string(),
            PV::Str(x) => crate::json::quote(x),
            PV::Tuple(v) => format!("{{\"t\":[{}]}}", v.iter().map(|x| x.json()).collect::<Vec<_>>().join(",")),
            PV::List(v) => format!("[{}]", v.iter().map(|x| x.json()).collect::<Vec<_>>().join(",")),
            PV::Dict(v) => format!("{{\"d\":[{}]}}",
                                   v.iter().map(|(k, x)| format!("[{},{}]", k.json(), x.json())).collect::<Vec<_>>().join(",")),
        }
    }

    pub fn from_json(j: &crate::json::J) -> PV {
        use crate::json::J;
        match j {
            J::Null => PV::None,
            J::Bool(b) => PV::Bool(*b),
            J::Num(..) => PV::Int(j.i()),
            J::Str(x) => PV::Str(x.clone()),
            J::Arr(v) => PV::List(v.iter().map(PV::from_json).collect()),
            J::Obj(_) => {
                if !j.get("t").is_null() {
                    PV::Tuple(j.get("t").arr().iter().map(PV::from_json).collect())
                } else {
                    PV::Dict(j.get("d").arr().iter().map(|p| (PV::from_json(&p.arr()[0]), PV::from_json(&p.arr()[1]))).collect())
                }
            }
        }
    }

    /// Python's repr, for a message (KeyError's)
    pub fn repr(&self) -> String {
        match self {
            PV::None => "None".into(),
            PV::Bool(b) => if *b { "True".into() } else { "False".into() },
            PV::Int(x) => x.to_string(),
            PV::Str(x) => format!("'{}'", x),
            PV::Tuple(v) => {
                if v.len() == 1 {
                    format!("({},)", v[0].repr())
                } else {
                    format!("({})", v.iter().map(|x| x.repr()).collect::<Vec<_>>().join(", "))
                }
            }
            PV::List(v) => format!("[{}]", v.iter().map(|x| x.repr()).collect::<Vec<_>>().join(", ")),
            PV::Dict(v) => format!("{{{}}}", v.iter().map(|(k, x)| format!("{}: {}", k.repr(), x.repr())).collect::<Vec<_>>().join(", ")),
        }
    }
}
