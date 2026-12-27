//! emu1401: a functional IBM 1401 with 1402, 1403 and 729 tapes, for the five
//! support programs of the 7030 system (decks/p1401, docs/p1401.md).
//!
//! It has the instructions those programs use and no others, on the machine
//! C22-6678-1 p.6 asks for: a tape 1401 with the Column Binary feature, 4,000
//! positions, and NO other special feature.  An operation, an indicator, an
//! index tag or an address this machine would not have stops the run
//! (UNSUPPORTED or CHECK).  No time is modelled.
//!
//! Sources: A24-1403-5 (1401 Reference Manual, April 1962) and A24-3071-2
//! (special features), as cited in docs/p1401.md, READ AS TEXT THROUGH A WEB
//! FETCH; what they did not settle is marked CHOSEN.  Characters are six-bit
//! codes B A 8 4 2 1; 0x40 is the word mark.
//!
//! Input, one item a line (stdin); cards and records are octal, two digits a
//! character, four a column:
//!   card COLUMNS / object N (the first N cards are the object deck)
//!   tape UNIT / rec e|o CHARS / mark   (the blocks of the unit last named)
//!   switcha 0|1 / cap N / trace
//!   fault reader|punch|print N / fault write|readtape UNIT N / fault spot UNIT N
//!   fault load N  (the N-th card of the object deck checks)
//!   operator ACTION;ACTION...  (one line a halt: start, back N, drop N,
//!                              mount UNIT, whose blocks follow as mrec, mmark)
//!   dump FIRST LAST
//! (a block written with an error is reported as "bad" instead of "rec")
//! Output: LINE, CARRIAGE, PUNCH, READ, HALT, HANG, STEPS, then the tapes.

use std::collections::{HashMap, HashSet, VecDeque};
use std::io::Read;

const SIZE: usize = 4000;
const WM: u8 = 0x40;
const GM: u8 = 0o77;

/// Codes of the operation codes and d-characters.
const fn ch(c: u8) -> u8 {
    const T: &[u8; 64] = b" 1234567890#@:>~^/STUVWXYZ|,%=\\\"-JKLMNOPQR!$*];_&ABCDEFGHI?.)[<}";
    let mut i = 0;
    while i < 64 { if T[i] == c { return i as u8; } i += 1; }
    panic!()
}
fn show(c: u8) -> char { b" 1234567890#@:>~^/STUVWXYZ|,%=\\\"-JKLMNOPQR!$*];_&ABCDEFGHI?.)[<}"[(c & 63) as usize] as char }
fn oct(v: &[u8]) -> String { v.iter().map(|c| format!("{:02o}", c & 63)).collect() }

#[derive(Clone, PartialEq)]
enum Block { Mark, Rec { even: bool, bad: bool, data: Vec<u8> } }
#[derive(Clone)]
struct Unit { blocks: Vec<Block>, at: usize, ready: bool }

enum End { Halt, Hang(String), Check(String), Unsupported(String), Cap }

struct M {
    mem: Vec<u8>, i: usize, a: usize, b: usize,
    cards: Vec<Vec<u16>>, pos: usize, object: usize, switch_a: bool,
    units: HashMap<u8, Unit>, faults: HashSet<String>, count: HashMap<String, u32>,
    operator: VecDeque<Vec<(String, Vec<Block>)>>,
    reader_check: bool, punch_check: bool, print_check: bool, tape_error: bool, end_of_reel: bool, unequal: bool,
    read_pocket: Option<&'static str>, punched: Option<(Vec<u16>, &'static str)>, last_feed: u8,
    trace: bool, steps: u64,
}

/// What the binary READ leaves in 001-080 (strap/p1401/bcd.py hashed(): CHOSEN
/// for a column that is no character's punches), and any READ of a character.
fn hashed(col: u16) -> u8 {
    if col == 0x200 { return ch(b'0'); }
    if (col & 0xe00 == 0xa00 || col & 0xe00 == 0x600) && col & 0x1ff == 0 { return if col & 0x800 != 0 { 0o72 } else { 0o52 }; }
    let mut c = (col >> 11 & 1) as u8 * 0o60 | (col >> 10 & 1) as u8 * 0o40 | (col >> 9 & 1) as u8 * 0o20;
    for d in 1..10 { if col >> (9 - d) & 1 == 1 { c |= d as u8; } }
    c
}

/// Three characters as an address: thousands in the zone of the hundreds
/// (A24-1403-5).  Zones over the tens are index tags, over the units 4,000 and
/// up: this machine has neither.
fn address(f: &[u8]) -> Result<usize, End> {
    let digit = |c: u8| match c & 15 { 10 => Ok(0), d @ 0..=9 => Ok(d as usize), _ => Err(End::Check(format!("address {}", f.iter().map(|c| show(*c)).collect::<String>()))) };
    let v = (f[0] >> 4 & 3) as usize * 1000 + digit(f[0])? * 100 + digit(f[1])? * 10 + digit(f[2])?;
    if f[1] & 0o60 != 0 { return Err(End::Unsupported("an index tag".into())); }
    if f[2] & 0o60 != 0 { return Err(End::Check("an address over 3,999".into())); }
    Ok(v)
}

impl M {
    fn fault(&mut self, what: String) -> bool {
        let n = self.count.entry(what.clone()).or_insert(0);
        *n += 1;
        self.faults.contains(&format!("{what} {n}"))
    }
    fn at(&self, a: usize) -> Result<usize, End> { if a < SIZE { Ok(a) } else { Err(End::Check("an address outside storage".into())) } }
    fn down(a: usize) -> usize { a.wrapping_sub(1) }
    fn put(&mut self, a: usize, c: u8) -> Result<(), End> { let a = self.at(a)?; self.mem[a] = self.mem[a] & WM | c & 63; Ok(()) }
    fn get(&self, a: usize) -> Result<u8, End> { Ok(self.mem[self.at(a)?]) }

    // -- 1402, 1403 ---------------------------------------------------------
    fn flush_read(&mut self) { if let Some(p) = self.read_pocket.take() { if !p.is_empty() { println!("READ {p}"); } } }
    fn flush_punch(&mut self, last: bool) {
        if let Some((c, p)) = self.punched.take() {
            let p = if p.is_empty() { if last { "feed" } else { "NP" } } else { p };
            println!("PUNCH {p} {}", c.iter().map(|x| format!("{x:04o}")).collect::<String>());
        }
    }
    fn read_card(&mut self, binary: bool) -> Result<(), End> {
        self.flush_read();
        let Some(card) = self.cards.get(self.pos).cloned() else { return Err(End::Hang("the reader is empty".into())); };
        self.pos += 1;
        self.read_pocket = Some(if self.pos > self.object { "NR" } else { "" });    // the object deck is not reported
        self.last_feed = 1;
        for (k, c) in card.iter().enumerate() {
            self.put(1 + k, hashed(*c))?;
            if binary { self.put(401 + k, (*c >> 6) as u8)?; self.put(501 + k, (*c & 63) as u8)?; }
        }
        // The indicator stays on until it is tested (C22-6728-1 p.228: a check
        // while the program is loaded is found "at execution time").
        let bad = if self.pos > self.object { self.fault("reader".into()) } else { self.fault("load".into()) };
        self.reader_check |= bad;
        Ok(())
    }
    fn punch(&mut self, binary: bool) -> Result<(), End> {
        if !binary { return Err(End::Unsupported("PUNCH other than column binary".into())); }
        self.flush_punch(false);
        let c = (0..80).map(|k| (self.mem[401 + k] as u16 & 63) << 6 | self.mem[501 + k] as u16 & 63).collect();
        self.punched = Some((c, ""));
        self.last_feed = 4;
        self.punch_check |= self.fault("punch".into());
        Ok(())
    }

    // -- 729 ----------------------------------------------------------------
    fn unit(&mut self, u: u8) -> Result<&mut Unit, End> {
        match self.units.get_mut(&u) { Some(t) if t.ready => Ok(t), _ => Err(End::Hang(format!("tape unit {u} is not ready"))) }
    }
    fn spot(&mut self, u: u8) -> bool {
        let at = self.units[&u].at;
        (0..at).any(|n| self.faults.contains(&format!("spot {u} {n}")))
    }
    fn tape(&mut self, u: u8, even: bool, d: u8) -> Result<(), End> {
        (self.tape_error, self.end_of_reel) = (false, false);
        if d == ch(b'W') {
            let mut data = vec![];
            loop {
                let c = self.get(self.b)?;
                if c == GM | WM { break; }
                data.push(if even && c & 63 == 0 { 0o20 } else { c & 63 });
                self.b += 1;
            }
            if data.is_empty() { return Err(End::Hang("WRITE TAPE of a group mark alone".into())); }
            self.unit(u)?;
            let bad = self.fault(format!("write {u}"));
            let t = self.unit(u)?;
            t.blocks.truncate(t.at);
            t.blocks.push(Block::Rec { even, bad, data });
            t.at += 1;
            self.tape_error = bad;
            self.end_of_reel = self.spot(u);
        } else if d == ch(b'R') {
            let t = self.unit(u)?;
            let Some(b) = t.blocks.get(t.at).cloned() else { return Err(End::Hang(format!("tape unit {u} runs past the last block"))); };
            t.at += 1;
            let data = match b {
                // The indicator comes on (A24-1403-5 p.62); that the mark goes
                // to storage like a record is CHOSEN, and nothing relies on it.
                Block::Mark => { self.end_of_reel = true; vec![0o17] }
                Block::Rec { even: e, bad, data } => {
                    self.tape_error = self.fault(format!("readtape {u}")) || bad || e != even;
                    data
                }
            };
            for c in data {
                if self.get(self.b)? == GM | WM { return Ok(()); }
                self.put(self.b, if even && c == 0o20 { 0 } else { c })?;
                self.b += 1;
            }
            if self.b < SIZE && self.mem[self.b] != GM | WM { self.put(self.b, GM)?; }
        } else { return Err(End::Unsupported(format!("tape operation {}", show(d)))); }
        Ok(())
    }
    fn control(&mut self, u: u8, d: u8) -> Result<(), End> {
        (self.tape_error, self.end_of_reel) = (false, false);
        let t = self.unit(u)?;
        match show(d) {
            'B' => t.at = t.at.saturating_sub(1),
            'E' => {}
            'M' => { t.blocks.truncate(t.at); t.blocks.push(Block::Mark); t.at += 1; self.end_of_reel = self.spot(u); }
            'R' => t.at = 0,
            'U' => { t.at = 0; t.ready = false; }
            _ => return Err(End::Unsupported(format!("unit control {}", show(d)))),
        }
        Ok(())
    }

    // -- the processor ------------------------------------------------------
    fn step(&mut self) -> Result<(), End> {
        let start = self.i;
        let op = self.get(start)?;
        if op & WM == 0 { return Err(End::Check(format!("no word mark at the operation code, {start:04}"))); }
        let op = op & 63;
        // An instruction ends before the next word mark; SET WORD MARK after
        // seven characters, and a four-character BRANCH before a blank (p.15).
        let mut n = 1;
        while n < 8 {
            if start + n >= SIZE || self.mem[start + n] & WM != 0 { break; }
            if n == 7 && (show(op) == ',' || show(op) == '/') || n == 4 && show(op) == 'B' && self.mem[start + n] == 0 { break; }
            n += 1;
        }
        let f: Vec<u8> = self.mem[start..start + n].iter().map(|c| c & 63).collect();
        self.i = start + n;
        if self.trace {
            eprintln!("{start:04} {:8} A={:04} B={:04}", f.iter().map(|c| show(*c)).collect::<String>(), self.a.min(9999), self.b.min(9999));
        }
        let bad = |why: &str| Err(End::Unsupported(format!("{why}: {} at {start:04}", f.iter().map(|c| show(*c)).collect::<String>())));
        let device = n >= 4 && f[1] == ch(b'%');
        let two = n >= 7;
        if n >= 4 && !device { self.a = address(&f[1..4])?; }
        if two { self.b = address(&f[4..7])?; }
        // "Most single-address instructions" fill both registers; MOVE and
        // LOAD leave B alone (p.22).
        else if n >= 4 && !device && !"MLB1.F".contains(show(op)) { self.b = self.a; }
        let d = if matches!(n, 2 | 5 | 8) { Some(f[n - 1]) } else { None };
        match (show(op), n) {
            (',' | ')', 1 | 4 | 7) => {
                for x in [self.a, self.b] { let x = self.at(x)?; if show(op) == ',' { self.mem[x] |= WM } else { self.mem[x] &= !WM } }
                (self.a, self.b) = (Self::down(self.a), Self::down(self.b));
            }
            ('/', 1 | 4 | 7) => {
                let top = self.at(self.b)?;
                for x in top / 100 * 100..=top { self.mem[x] = 0; }
                self.b = Self::down(top / 100 * 100);
                if n == 7 { self.i = self.a; }
            }
            ('M' | 'L', 8) if device => {
                let (kind, u) = (show(f[2]), f[3] & 15);
                if show(op) == 'L' { return bad("tape with word marks"); }
                match kind { 'U' => self.tape(u, true, f[7])?, 'B' => self.tape(u, false, f[7])?, _ => return bad("device") }
            }
            ('M', 8) => match show(f[7]) {
                // MOVE AND BINARY DECODE (A24-3071 pp.1-8, 1-9)
                'A' => loop {
                    let (hi, lo) = (self.a.wrapping_sub(100), self.a);
                    let (h, l) = (self.get(hi)?, self.get(lo)?);
                    self.put(self.b, l)?;
                    self.put(Self::down(self.b), h)?;
                    (self.a, self.b) = (Self::down(self.a), Self::down(Self::down(self.b)));
                    if h & WM != 0 { break; }
                },
                // MOVE AND BINARY CODE
                'B' => loop {
                    let (l, h) = (self.get(self.a)?, self.get(Self::down(self.a))?);
                    let hi = self.b.wrapping_sub(100);
                    self.put(self.b, l)?;
                    self.put(hi, h)?;
                    (self.a, self.b) = (Self::down(Self::down(self.a)), Self::down(self.b));
                    if self.get(hi)? & WM != 0 { break; }
                },
                _ => return bad("a special feature"),
            },
            ('M', 1 | 4 | 7) => loop {
                let (x, y) = (self.get(self.a)?, self.get(self.b)?);
                self.put(self.b, x)?;
                (self.a, self.b) = (Self::down(self.a), Self::down(self.b));
                if (x | y) & WM != 0 { break; }
            },
            ('L', 1 | 4 | 7) => loop {
                let (x, b) = (self.get(self.a)?, self.at(self.b)?);
                self.mem[b] = x;
                (self.a, self.b) = (Self::down(self.a), Self::down(self.b));
                if x & WM != 0 { break; }
            },
            ('D' | 'Y', 1 | 4 | 7) => {
                let (x, y) = (self.get(self.a)?, self.get(self.b)?);
                let m = if show(op) == 'D' { 0o17 } else { 0o60 };
                self.put(self.b, x & m | y & !m)?;
                (self.a, self.b) = (Self::down(self.a), Self::down(self.b));
            }
            ('A', 1 | 4 | 7) => {
                // TRUE ADD of fields of like sign (pp.28-29, p.106): the zones of
                // the high-order positions add modulo 4 with the carry.
                let digit = |c: u8| match c & 15 { 10 => 0, d => d };
                let sign = |c: u8| c >> 4 & 3 == 2;
                if sign(self.get(self.a)?) != sign(self.get(self.b)?) { return bad("a complement add"); }
                let (mut carry, mut more, mut first) = (0, true, true);
                loop {
                    let x = if more { self.get(self.a)? } else { 0 };
                    let y = self.get(self.b)?;
                    let mut s = digit(x) + digit(y) + carry;
                    carry = (s > 9) as u8;
                    if s > 9 { s -= 10; }
                    let high = y & WM != 0;
                    let zone = if high && !first { ((x >> 4 & 3) * more as u8 + (y >> 4 & 3) + carry) & 3 } else if first { y >> 4 & 3 } else { 0 };
                    self.put(self.b, zone << 4 | if s == 0 { 10 } else { s })?;
                    if more { self.a = Self::down(self.a); more = x & WM == 0; }
                    self.b = Self::down(self.b);
                    first = false;
                    if high { break; }
                }
            }
            ('C', 1 | 4 | 7) => {
                self.unequal = false;
                loop {
                    let (x, y) = (self.get(self.a)?, self.get(self.b)?);
                    self.unequal |= (x ^ y) & 63 != 0;
                    (self.a, self.b) = (Self::down(self.a), Self::down(self.b));
                    if y & WM != 0 { break; }
                    if x & WM != 0 { self.unequal = true; break; }      // the B-field is longer (p.34)
                }
            }
            ('B', 4) => self.i = self.a,
            ('B', 5) => {
                let on = match show(d.unwrap()) {
                    'A' => self.switch_a && self.pos >= self.cards.len(),
                    '?' => std::mem::take(&mut self.reader_check),
                    '!' => std::mem::take(&mut self.punch_check),
                    '|' => std::mem::take(&mut self.print_check),
                    'L' => self.tape_error,
                    'K' => self.end_of_reel,
                    '/' => self.unequal,
                    _ => return bad("an indicator of a special feature"),
                };
                if on { self.i = self.a; }
            }
            ('B', 8) => {
                let on = self.get(self.b)? & 63 == f[7];
                self.b = Self::down(self.b);
                if on { self.i = self.a; }
            }
            ('N', _) => {}
            ('.', 1 | 4) => {
                println!("HALT {start:04}");
                if n == 4 { self.i = self.a; }
                return Err(End::Halt);
            }
            ('1', 1 | 4) => { self.read_card(false)?; if n == 4 { self.i = self.a; } }
            ('1', 2 | 5) if d == Some(ch(b'C')) => { self.read_card(true)?; if n == 5 { self.i = self.a; } }
            ('4', 2 | 5) if d == Some(ch(b'C')) => { self.punch(true)?; if n == 5 { self.i = self.a; } }
            ('2', 1 | 4) => {
                let end = (201..=332).rev().find(|x| self.mem[*x] & 63 != 0).unwrap_or(200);
                println!("LINE {}", oct(&self.mem[201..=end]));
                self.print_check |= self.fault("print".into());
                if n == 4 { self.i = self.a; }
            }
            ('F', 2) => match show(d.unwrap()) {
                c @ ('1'..='9' | '0' | '#' | '@' | 'J' | 'K' | 'L') => println!("CARRIAGE {:02o}", ch(c as u8)),
                _ => return bad("a carriage control character"),
            },
            ('K', 2) => match (show(d.unwrap()), self.last_feed) {
                ('2', 1) => self.read_pocket = Some("8/2"),
                ('1', 1) => self.read_pocket = Some("1"),
                ('8', 4) => if let Some(p) = &mut self.punched { p.1 = "8/2" },
                ('4', 4) => if let Some(p) = &mut self.punched { p.1 = "4" },
                _ => return bad("stacker"),
            },
            ('U', 5) if device && show(f[2]) == 'U' => self.control(f[3] & 15, f[4])?,
            _ => return bad("an operation this machine does not have here"),
        }
        Ok(())
    }

    /// The LOAD key: a card into 001-080, a word mark at 001 and none other
    /// there, and 001 is the next instruction (A24-1403-5 p.164).
    fn load(&mut self) -> Result<(), End> {
        self.read_card(false)?;
        for x in 1..=80 { self.mem[x] &= !WM; }
        self.mem[1] |= WM;
        self.i = 1;
        Ok(())
    }

    fn operate(&mut self) -> bool {
        let Some(todo) = self.operator.pop_front() else { return false; };
        for (a, blocks) in todo {
            let w: Vec<&str> = a.split_whitespace().collect();
            let n = w.get(1).and_then(|x| x.parse::<usize>().ok()).unwrap_or(0);
            match w[0] {
                "start" => {}
                "back" => self.pos -= n,
                "drop" => self.pos += n,
                "mount" => {
                    if let Some(old) = self.units.insert(n as u8, Unit { blocks, at: 0, ready: true }) { print_tape("REMOVED", n as u8, &old); }
                }
                _ => panic!("operator action {a}"),
            }
        }
        true
    }
}

fn print_tape(what: &str, u: u8, t: &Unit) {
    println!("{what} {u} {}", if t.ready { "mounted" } else { "unloaded" });
    for b in &t.blocks {
        match b { Block::Mark => println!("mark"), Block::Rec { even, data, bad } => println!("{} {} {}", if *bad { "bad" } else { "rec" }, if *even { "e" } else { "o" }, oct(data)) }
    }
}

fn octal(s: &str, width: usize) -> Vec<u16> {
    s.as_bytes().chunks(width).map(|c| u16::from_str_radix(std::str::from_utf8(c).unwrap(), 8).expect("octal")).collect()
}

fn main() {
    let mut text = String::new();
    std::io::stdin().read_to_string(&mut text).unwrap();
    // Storage at the start is what the last program left: here a pattern with
    // word marks in it, so that a program must clear what it needs clear.
    let mem = (0..SIZE).map(|x| (x * 7 % 64) as u8 | if x % 5 == 0 { WM } else { 0 }).collect();
    let mut m = M { mem, i: 0, a: 0, b: 0, cards: vec![], pos: 0, object: 0, switch_a: true, units: HashMap::new(),
        faults: HashSet::new(), count: HashMap::new(), operator: VecDeque::new(), reader_check: false, punch_check: false,
        print_check: false, tape_error: false, end_of_reel: false, unequal: false, read_pocket: None, punched: None, last_feed: 0,
        trace: false, steps: 0 };
    let (mut cap, mut unit, mut dump) = (50_000_000u64, 0u8, None);
    for l in text.lines().filter(|l| !l.is_empty()) {
        let w: Vec<&str> = l.split(' ').collect();
        let num = |i: usize| w[i].parse::<usize>().expect(l);
        let block = |w: &[&str]| Block::Rec { even: w[1] == "e", bad: false, data: octal(w[2], 2).iter().map(|x| *x as u8).collect() };
        match w[0] {
            "card" => m.cards.push(octal(w[1], 4)),
            "object" => m.object = num(1),
            "tape" => { unit = num(1) as u8; m.units.insert(unit, Unit { blocks: vec![], at: 0, ready: true }); }
            "rec" => m.units.get_mut(&unit).unwrap().blocks.push(block(&w)),
            "mark" => m.units.get_mut(&unit).unwrap().blocks.push(Block::Mark),
            "switcha" => m.switch_a = num(1) == 1,
            "cap" => cap = num(1) as u64,
            "trace" => m.trace = true,
            "fault" => { m.faults.insert(w[1..].join(" ")); }
            "operator" => m.operator.push_back(l[9..].split(';').map(|a| (a.trim().to_string(), vec![])).collect()),
            "mrec" | "mmark" => m.operator.back_mut().unwrap().iter_mut().rev().find(|a| a.0.starts_with("mount")).unwrap().1
                .push(if w[0] == "mmark" { Block::Mark } else { block(&w) }),
            "dump" => dump = Some((num(1), num(2))),
            _ => { eprintln!("emu1401: bad input line {l}"); std::process::exit(2); }
        }
    }
    let mut end = m.load().err();
    while end.is_none() {
        m.steps += 1;
        if m.steps > cap { end = Some(End::Cap); break; }
        match m.step() {
            Ok(()) => {}
            Err(End::Halt) => if !m.operate() { end = Some(End::Halt) },
            Err(e) => end = Some(e),
        }
    }
    m.flush_read();
    m.flush_punch(true);
    let mut code = 0;
    match end.unwrap() {
        End::Halt => {}
        End::Hang(w) => println!("HANG {w}"),
        End::Check(w) => { println!("CHECK {w} (instruction before {:04})", m.i); code = 1; }
        End::Unsupported(w) => { println!("UNSUPPORTED {w}"); code = 3; }
        End::Cap => { println!("CAP {cap} instructions"); code = 1; }
    }
    println!("STEPS {}", m.steps);
    let mut us: Vec<_> = m.units.iter().collect();
    us.sort_by_key(|u| *u.0);
    for (u, t) in us { print_tape("TAPE", *u, t); }
    if let Some((a, b)) = dump {
        for x in a..=b { print!("{}{}", if m.mem[x] & WM != 0 { "'" } else { "" }, show(m.mem[x])); }
        println!();
    }
    std::process::exit(code);
}
