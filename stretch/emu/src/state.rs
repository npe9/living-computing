//! A saved state: the whole machine at a stop, so that a job can start from
//! an MCP this emulator booted earlier.  It is the emulator's own file and
//! nothing else's: big-endian words, a magic word first, and every image as
//! (length, how many words are not zero, those words with their indexes).
//! What the run was told to do (stops, operator actions, logs) is not state.

use crate::io::{Cw, Reel};
use crate::machine::Machine;

const MAGIC: u64 = 0x5354_5245_5443_4834; // "STRETCH4"

struct Out(Vec<u8>);
impl Out {
    fn w(&mut self, v: u64) { self.0.extend(v.to_be_bytes()); }
    fn vec(&mut self, v: &[u64]) {
        self.w(v.len() as u64);
        self.w(v.iter().filter(|x| **x != 0).count() as u64);
        for (i, x) in v.iter().enumerate() { if *x != 0 { self.w(i as u64); self.w(*x); } }
    }
}
struct In<'a>(&'a [u8]);
impl In<'_> {
    fn w(&mut self) -> Result<u64, String> {
        let (a, b) = self.0.split_first_chunk::<8>().ok_or("the saved state is cut short")?;
        self.0 = b;
        Ok(u64::from_be_bytes(*a))
    }
    fn vec(&mut self) -> Result<Vec<u64>, String> {
        let n = self.w()? as usize;
        if n > 1 << 24 { return Err("the saved state is damaged".into()); }
        let mut v = vec![0; n];
        for _ in 0..self.w()? {
            let i = self.w()? as usize;
            *v.get_mut(i).ok_or("the saved state is damaged")? = self.w()?;
        }
        Ok(v)
    }
}

pub fn save(m: &Machine, path: &str) -> std::io::Result<()> {
    let mut o = Out(Vec::new());
    let io = &m.io;
    for v in [MAGIC, m.pc as u64, m.enabled as u64, io.scan as u64, io.reader_pos as u64, io.arc as u64,
              io.tape_unit as u64, (io.tape_ready | io.rewinding << 8) as u64, io.con.neutral, io.con.enabled as u64, io.con.active as u64,
              io.con.wait as u64] { o.w(v); }
    for c in &io.cw { o.w(c.0); }
    for v in [&m.r[..], &m.mem, &io.switches, &io.reader, &io.printer, &io.disk, &io.typed] { o.vec(v); }
    o.w(io.reels.len() as u64);
    for r in &io.reels { o.w(r.pos as u64); o.vec(&r.img); }
    for r in &io.unit_reel { o.w(*r as u64); }
    std::fs::write(path, o.0)
}

/// Into a machine already set up as a host build or not.  A reel the
/// environment has just mounted stays as mounted; the others, and which unit
/// has its own, come from the state.
pub fn load(m: &mut Machine, path: &str) -> Result<(), String> {
    let b = std::fs::read(path).map_err(|e| format!("{path}: {e}"))?;
    let mut i = In(&b);
    if i.w()? != MAGIC { return Err(format!("{path} is not a state this emulator saved")); }
    m.pc = i.w()? as u32;
    m.enabled = i.w()? != 0;
    let io = &mut m.io;
    io.scan = i.w()? as usize;
    io.reader_pos = i.w()? as usize;
    io.arc = i.w()? as usize;
    io.tape_unit = i.w()? as u32;
    let t = i.w()? as u32;
    (io.tape_ready, io.rewinding) = (t & 0xff, t >> 8);
    io.con.neutral = i.w()?;
    io.con.enabled = i.w()? != 0;
    io.con.active = i.w()? != 0;
    io.con.wait = i.w()? != 0;
    for c in &mut io.cw { *c = Cw(i.w()?); }
    let (r, mem, sw) = (i.vec()?, i.vec()?, i.vec()?);
    if r.len() != m.r.len() || mem.len() != m.mem.len() || sw.len() != 3 { return Err("the saved state is damaged".into()); }
    m.r.copy_from_slice(&r);
    m.mem = mem;
    io.switches.copy_from_slice(&sw);
    io.reader = i.vec()?;
    io.printer = i.vec()?;
    io.disk = i.vec()?;
    io.typed = i.vec()?;
    if i.w()? as usize != io.reels.len() { return Err("the saved state is of the other kind of build (host tape or not)".into()); }
    let host = io.reels.len() > 1;
    for reel in io.reels.iter_mut() {
        let r = Reel { pos: i.w()? as usize, img: i.vec()? };
        if reel.img.is_empty() || !host { *reel = r; }
    }
    for u in io.unit_reel.iter_mut() { let r = i.w()? as usize; if *u == 0 { *u = r.min(8); } }
    Ok(())
}
