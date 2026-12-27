//! The System on OS threads, one a PE (OURS, multicore_plan.md S4).
//!
//! The deterministic round-robin (`System::run`, `serve::drive`) stays
//! the oracle and is not touched; this is the speed mode, checked by
//! answers (ref/native/pe_threads.py).  What changes under threads:
//!
//! - **Messages**: `Machine::send` pushes onto the destination's inbox
//!   (src/quiet.rs: a FIFO per sender, woken only if asleep); a PE takes
//!   its packets at each goal switch, the lowest sender first, as the
//!   round-robin does.
//! - **Per-PE records**: each PE gets a SysCtx of its own (its log,
//!   `sent`, anomalies, placements, `prog`, `multi`); they are merged
//!   into the System's at the end of the run, in the order of a global
//!   stamp.
//! - **Modules**: the global numbering (`mod_home`) is one list under a
//!   lock; a module is fetched by a request to its home PE, which copies
//!   the module out of its own memory into a flat image (its pointers as
//!   offsets, its references to other modules as their numbers) and
//!   answers; the requester lays the image into its own heap.  No PE
//!   reads or writes another's memory.  (A home's module can move under
//!   its collector, so the code cannot be shared read-only.)
//! - **The end of a run**: quiet.rs's detector in place of "a round with
//!   nothing run".
//! - **drive** (m5_boot's loop): at quiescence every PE meets at a
//!   barrier; PE 0's thread polls the SCSI commands and asks the FEP
//!   (both PE 0's, on its thread); a PE with an armed alarm moves its
//!   own clock to it on its own thread; then all run again.  WEC is
//!   checked conserved at every quiescence (m3_gc.wec_check's rule), from
//!   each PE's own tables.
//! - **The ready queue** has PIM/m's priorities (src/sched.rs); each
//!   PE's thread gives its Machine the inbox's counters as a bell, so a
//!   packet's arrival ends the running chain (VPIM's slit check).

use crate::machine::*;
use crate::pe::{Packet, SysCtx, System, LONG_VECT, INJ_LIFO};
use crate::quiet::{watch, Net, Wake};
use crate::word::*;
use std::collections::HashMap;
use std::sync::atomic::{AtomicU64, AtomicUsize, Ordering::SeqCst};
use std::sync::Mutex;

pub struct FetchReq {
    pub g: usize,
    pub from: usize,
}

/// FetchReq.g of the attention request (row 3 of
/// docs/native_full_support.md, OURS): no module is fetched; PE 0 polls
/// its waiting SCSI commands, so the FEP's attention reply ({Id, 3},
/// bios/fep_module/scsi_fep.kl1 573-577) reaches PIMOS while goals run
pub const ATTENTION_REQ: usize = usize::MAX;

/// PE 0 polls the FEP (Machine::reduce_loop every 65,536 instructions,
/// pe_thread between goals): set by attention_check.  A goal that never
/// leaves its reduction (`loop :- true | loop.`) is still interrupted,
/// as the real machine took the FEP's interrupt between instructions
pub use crate::machine::ATTENTION;

/// the file whose appearance is the console's attention key (OURS):
/// PIMNATIVE_ATTN, set by ref/native/pe_native.py for demo.py --shell,
/// which makes the file when Control-C is pressed.  The watcher (run's
/// `watch`, every 20 ms) removes it and sends PE 0 ATTENTION_REQ
fn attention_file() -> Option<&'static str> {
    static P: std::sync::OnceLock<Option<String>> = std::sync::OnceLock::new();
    P.get_or_init(|| std::env::var("PIMNATIVE_ATTN").ok().filter(|x| !x.is_empty())).as_deref()
}

/// When a drive on threads may leave off before the System is quiet
/// (row 3 of docs/native_full_support.md, a background job; OURS).  A
/// real console takes the next line while a job runs; here a line comes
/// with a GO, so GO must end while the job still has goals to run, and
/// the next GO goes on with them
#[derive(Clone, Copy, PartialEq)]
pub enum Leave {
    /// run to quiescence (every run but demo.py --shell's)
    Never,
    /// leave when PIMOS has had a getl held, no line typed, for
    /// CONSOLE_SETTLE ticks of the watcher (GO)
    Console,
    /// leave when told to: the file PIMNATIVE_ATTN + ".stop" (GO .. bg,
    /// pe_native.py's pump while the person has typed nothing)
    Told,
}

/// 0.3 s in the watcher's 20 ms ticks: what PIMOS still does after its
/// prompt is done well before
const CONSOLE_SETTLE: u32 = 15;

/// drive's stop when it left off; demo.py takes a stop that begins
/// "nothing left" as the console's turn
pub const LEFT_OFF: &str = "nothing left to run at the console, goals still run in the background";

/// a PE inside one long goal is making progress (the watchdog's beat)
pub fn alive(m: &Machine) {
    let c = m.ctx();
    if !c.sh.is_null() {
        let sh: &Shared = unsafe { &*c.sh };
        sh.net.beat(m.pe_no(), 1);
    }
}

fn leave_check(sh: &Shared, leave: Leave, waits: &mut u32) {
    if sh.net.pausing() {
        return;
    }
    let go = match leave {
        Leave::Never => false,
        Leave::Console => {
            *waits = if CONSOLE.load(SeqCst) == CONSOLE_WAITS { *waits + 1 } else { 0 };
            *waits >= CONSOLE_SETTLE
        }
        Leave::Told => attention_file().map_or(false, |p| std::path::Path::new(&format!("{}.stop", p)).exists()),
    };
    if go {
        PAUSE.store(true, SeqCst);
        sh.net.set_pause();
    }
}

/// packets or requests wait for this PE (interactive(): Machine::
/// interrupt_check); false off threads
pub fn has_mail(m: &Machine) -> bool {
    let c = m.ctx();
    if c.sh.is_null() {
        return false;
    }
    let sh: &Shared = unsafe { &*c.sh };
    let k = m.pe_no();
    sh.net.inbox[k].pending.load(SeqCst) > 0 || sh.net.inbox[k].reqs.load(SeqCst) > 0
}

fn attention_check(sh: &Shared) {
    if let Some(p) = attention_file() {
        // the console that started this server is gone (killed, so its
        // pipe is never read again while a goal spins): end the server
        if std::os::unix::process::parent_id() == 1 {
            std::process::exit(3);
        }
        if std::fs::remove_file(p).is_ok() {
            ATTENTION.store(true, SeqCst);
            sh.net.request(0, FetchReq { g: ATTENTION_REQ, from: 0 });
        }
    }
}

/// how a word of a fetched image is laid down: as it is, its value an
/// offset into the image, or an offset into another module
#[derive(Clone, Copy)]
pub enum Rel {
    No,
    Here,
    Mod(usize),
}

pub type FetchRep = R<(Vec<W>, Vec<Rel>)>;

#[derive(Clone, Copy, PartialEq)]
enum Next {
    Resume,
    Alarms,
    Stop,
}

pub struct Shared {
    pub net: Net<Packet, FetchReq, FetchRep>,
    pub mod_home: Mutex<Vec<Option<usize>>>,
    pub seq: AtomicU64,
    err: Mutex<Option<(usize, Exc)>>,
    armed: AtomicUsize,
    next: Mutex<Next>,
    /// each PE's WEC part at the last quiescence: (its entries' WEC by
    /// ID, the WEC its black imports hold by ID, imports with none)
    wec: Mutex<Vec<WecPart>>,
    pub wec_checks: AtomicU64,
    pub quiescences: AtomicU64,
}

#[derive(Default, Clone)]
struct WecPart {
    /// (ID, WEC, a shoen's home entry)
    entries: Vec<(u32, i64, bool)>,
    /// black imports: (ID, WEC)
    held: Vec<(u32, i64)>,
    /// foster parents: (the shoen's ID, the WTC they hold)
    wtc: Vec<(u32, i64)>,
}

/// the jitter (PE_NATIVE_JITTER): a yield one time in eight at a send
/// and before going idle, from a seeded state per PE, so that a hang
/// met under it has a seed
pub fn jitter(c: &mut SysCtx) {
    if c.jit == 0 {
        return;
    }
    c.jit ^= c.jit << 13;
    c.jit ^= c.jit >> 7;
    c.jit ^= c.jit << 17;
    if c.jit & 7 == 0 {
        std::thread::yield_now();
    }
}

fn fail(sh: &Shared, k: usize, e: Exc) {
    let mut g = sh.err.lock().unwrap();
    if g.is_none() {
        *g = Some((k, e));
    }
    drop(g);
    sh.net.set_abort();
}

// ---- the module fetch ------------------------------------------------------
/// the requester's side (Machine::fetch under threads)
pub fn fetch(m: &mut Machine, g: usize) -> R<u32> {
    // the shared part outlives the run's threads (threads::run holds it)
    let sh: &Shared = unsafe { &*m.ctx().sh };
    let home = match sh.mod_home.lock().unwrap().get(g).copied() {
        Some(Some(h)) => h,
        Some(None) => return Err(Exc::Fatal("TypeError: list indices must be integers or slices, not NoneType".into())),
        None => return Err(Exc::Fatal("IndexError: list index out of range".into())),
    };
    let me = m.pe_no();
    if home == me {
        return Err(Exc::Fatal("native: a module fetched from its own PE".into()));
    }
    sh.net.request(home, FetchReq { g, from: me });
    let rep = {
        let mp: *mut Machine = m;
        // while it waits, the PE serves the fetches asked of it (its own
        // memory: the requester is stopped inside an instruction, and
        // serving reads modules and numbers them, nothing else)
        sh.net.wait_answer(me, |r| serve(unsafe { &mut *mp }, sh, r))
    };
    let (img, rel) = match rep {
        None => return Err(Exc::Fatal("threads: aborted while fetching a module".into())),
        Some(r) => r?,
    };
    let new = m.alloc(img.len() as u32)?;
    let p = m.pm();
    if p.mods.len() < g + 1 {
        p.mods.resize(g + 1, None);
    }
    p.mods[g] = Some(new);
    p.mod_gid.insert(new, g);
    for (k, (x, r)) in img.iter().zip(rel.iter()).enumerate() {
        let y = match r {
            Rel::No => *x,
            Rel::Here => w(x.t, new + x.v),
            Rel::Mod(g2) => {
                let h = match m.p().mods.get(*g2).copied().flatten() {
                    Some(h) => h,
                    None => fetch(m, *g2)?,
                };
                w(x.t, h + x.v)
            }
        };
        m.put(new + k as u32, y)?;
    }
    m.syslog(vec![crate::pyd::s("fetch"), crate::pyd::i(me as i64), crate::pyd::i(g as i64)]);
    m.ran("module fetched");
    Ok(new)
}

/// the home's side: a request answered
pub fn serve(m: &mut Machine, sh: &Shared, r: FetchReq) {
    if r.g == ATTENTION_REQ {
        let _ = m;      // a wake-up only: ATTENTION is polled by pe_thread
        return;
    }
    let a = crate::serve::catch(|| image(m, r.g));
    sh.net.answer(r.from, a);
}

/// module g of this PE as a flat image (pe.rs copy_from's walk, into
/// a buffer)
fn image(m: &mut Machine, g: usize) -> R<(Vec<W>, Vec<Rel>)> {
    let a = match m.p().mods.get(g).copied() {
        Some(Some(a)) => a,
        _ => return Err(Exc::Fatal("native: fetch of a module its PE does not hold".into())),
    };
    let n = m.get(a).v & 0xffffff;
    let mut img = Img { w: vec![w(0, 0); n as usize + 1], r: vec![Rel::No; n as usize + 1], memo: HashMap::new() };
    img.w[0] = m.get(a);
    for k in 1..=n {
        let (x, r) = img.copy(m, m.get(a + k))?;
        img.w[k as usize] = x;
        img.r[k as usize] = r;
    }
    Ok((img.w, img.r))
}

struct Img {
    w: Vec<W>,
    r: Vec<Rel>,
    memo: HashMap<u32, u32>,
}

impl Img {
    fn alloc(&mut self, n: u32) -> u32 {
        let a = self.w.len() as u32;
        self.w.resize(self.w.len() + n as usize, w(0, 0));
        self.r.resize(self.r.len() + n as usize, Rel::No);
        a
    }

    fn copy(&mut self, m: &mut Machine, x: W) -> R<(W, Rel)> {
        let (t, v) = (x.t, x.v);
        let k = if t < 0x20 { t & !1 } else { t };
        if k == INT || k == ATOM || k == UNDF || k == VECT0 || t == 0x22 || t == 0x23 || t == PREDH || t == FLT {
            return Ok((x, Rel::No));
        }
        if t == MOD || t == COD {
            let base = m.module_base(t, v)?;
            let g = m.module_id(base);
            return Ok((w(t, v - base), Rel::Mod(g)));
        }
        if k == REF {
            if !self.memo.contains_key(&v) {
                let c = m.get(v);
                let a = self.alloc(1);
                self.memo.insert(v, a);
                let (y, r) = if c.k() == UNDF { (w(UNDF, 0), Rel::No) } else { self.copy(m, c)? };
                self.w[a as usize] = y;
                self.r[a as usize] = r;
            }
            return Ok((w(t, self.memo[&v]), Rel::Here));
        }
        if k == LIST {
            return Ok((w(t, self.block(m, v, 2, 0)?), Rel::Here));
        }
        if VECT0 + 2 <= k && k <= VECT0 + 12 {
            return Ok((w(t, self.block(m, v, (k - VECT0) / 2, 0)?), Rel::Here));
        }
        if k == LONG_VECT {
            let n = 3 + m.get(v + 1).v;
            return Ok((w(t, self.block(m, v, n, 3)?), Rel::Here));
        }
        if k == STRG {
            if !self.memo.contains_key(&v) {
                let n = (m.get(v).v & 0xffffff) + 1;
                let a = self.alloc(n);
                self.memo.insert(v, a);
                for j in 0..n {
                    self.w[(a + j) as usize] = m.get(v + j);
                }
            }
            return Ok((w(t, self.memo[&v]), Rel::Here));
        }
        unimpl(format!("fetching a module: a word with tag {:02x}", t))
    }

    fn block(&mut self, m: &mut Machine, v: u32, n: u32, head: u32) -> R<u32> {
        if let Some(a) = self.memo.get(&v) {
            return Ok(*a);
        }
        let a = self.alloc(n);
        self.memo.insert(v, a);
        for j in 0..n {
            let c = m.get(v + j);
            let (y, r) = if j < head {
                if c.t == VDESC { (w(c.t, a + 3), Rel::Here) } else { (c, Rel::No) }
            } else {
                self.copy(m, c)?
            };
            self.w[(a + j) as usize] = y;
            self.r[(a + j) as usize] = r;
        }
        Ok(a)
    }
}

// ---- WEC at quiescence -----------------------------------------------------
fn wec_part(m: &Machine) -> WecPart {
    let p = m.p();
    let mut part = WecPart::default();
    let homes: Vec<u32> = p.homes.iter().map(|(_, h)| h.e).collect();
    for (e, wv) in p.wec.iter() {
        part.entries.push(((p.pe as u32) << 24 | *e, *wv, homes.contains(e)));
    }
    for (_, ent) in p.imports.iter() {
        if ent.black {
            part.held.push((ent.id, ent.wec.unwrap_or(0)));
        }
    }
    for (sid, fp) in p.fps.iter() {
        part.wtc.push((*sid, p.fpi.get(fp).map(|i| i.wtc).unwrap_or(0)));
    }
    part
}

/// WEC conserved (m3_gc.wec_check's rule with pimm_pe.shoen_accounting's
/// WTC, which a shoen's home entry gives out from the same WEC): each
/// black import holds some; an entry's WEC is negative (a shoen's home
/// entry: not positive) and its black imports and foster parents hold
/// all of it back
fn wec_check(parts: &[WecPart]) -> Vec<String> {
    let mut bad = vec![];
    let mut held: HashMap<u32, i64> = HashMap::new();
    for (k, p) in parts.iter().enumerate() {
        for (id, wv) in &p.held {
            *held.entry(*id).or_insert(0) += wv;
            if *wv <= 0 {
                bad.push(format!("an import with no WEC on PE {}: {:x} {}", k, id, wv));
            }
        }
        for (id, wv) in &p.wtc {
            *held.entry(*id).or_insert(0) += wv;
        }
    }
    for p in parts {
        for (id, wv, home) in &p.entries {
            let h = held.get(id).copied().unwrap_or(0);
            if *wv > 0 || (*wv == 0 && !home) || wv + h != 0 {
                bad.push(format!("WEC of entry {} of PE {}: {}, held {}", id & 0xfffff, id >> 24, wv, h));
            }
        }
    }
    bad
}

/// the same check over a System's PEs in one thread (the seeded
/// round-robin's drive runs it at each quiescence)
pub fn wec_check_system(sys: &System) -> Vec<String> {
    let parts: Vec<WecPart> = sys.pes.iter().map(|m| wec_part(m)).collect();
    wec_check(&parts)
}

// ---- the engine --------------------------------------------------------------
/// One run (drive false: to the first quiescence, `System::run` with
/// rounds None) or m5_boot's loop (drive true); the goal switches each
/// PE made, and drive's stop
pub fn run(sys: &mut System, limit: u64, drive: bool) -> R<(Vec<u64>, Option<String>)> {
    let n = sys.n();
    let inject = sys.ctx.inject;
    let sh = Shared {
        net: Net::new(n, inject),
        mod_home: Mutex::new(std::mem::take(&mut sys.ctx.mod_home)),
        seq: AtomicU64::new(0),
        err: Mutex::new(None),
        armed: AtomicUsize::new(0),
        next: Mutex::new(Next::Resume),
        wec: Mutex::new(vec![WecPart::default(); n]),
        wec_checks: AtomicU64::new(0),
        quiescences: AtomicU64::new(0),
    };
    for s_ in 0..n {
        for d in 0..n {
            let q = std::mem::take(&mut sys.ctx.queues[s_ * n + d]);
            for pk in q {
                sh.net.preload(s_, d, pk);
            }
        }
    }
    let main: *mut SysCtx = &mut *sys.ctx;
    let mut locals: Vec<Box<SysCtx>> = (0..n)
        .map(|k| {
            let mut c = Box::new(SysCtx::blank(n, sys.ctx.loaded_mods, inject));
            c.sh = &sh;
            c.quiet = sys.ctx.quiet;
            c.jit = sys.jitter.map(|j| (j.wrapping_mul(0x9E37_79B9_7F4A_7C15) ^ (k as u64 + 1)).max(1)).unwrap_or(0);
            c
        })
        .collect();
    for (m, c) in sys.pes.iter_mut().zip(locals.iter_mut()) {
        m.pm().ctx = &mut **c;
    }
    let ended = AtomicUsize::new(0);
    let stall: f64 = std::env::var("PE_NATIVE_STALL").ok().and_then(|x| x.parse().ok()).unwrap_or(3.0);
    let quiet_s: f64 = std::env::var("PE_NATIVE_WATCHDOG").ok().and_then(|x| x.parse().ok()).unwrap_or(300.0);
    let mut switches = vec![0u64; n];
    let mut stalled = None;
    let leave = if drive { sys.leave } else { Leave::Never };
    PAUSE.store(false, SeqCst);
    if std::mem::replace(&mut sys.left_off, false) && leave == Leave::Console {
        // the line this GO brings: the System is not quiet, so PE 0
        // asks the FEP for it at once
        CONSOLE.store(CONSOLE_TYPED, SeqCst);
    }
    let mut waits = 0;
    std::thread::scope(|scope| {
        let mut hs = vec![];
        for (k, m) in sys.pes.iter_mut().enumerate() {
            let shr = &sh;
            let endr = &ended;
            let m: &mut Machine = m;
            hs.push(scope.spawn(move || {
                let r = crate::serve::catch(|| pe_thread(m, k, shr, limit, drive));
                let sw = match r {
                    Ok(sw) => sw,
                    Err(e) => {
                        fail(shr, k, e);
                        0
                    }
                };
                endr.fetch_add(1, SeqCst);
                sw
            }));
        }
        stalled = watch(&sh.net, || {
            attention_check(&sh);
            leave_check(&sh, leave, &mut waits);
            ended.load(SeqCst) == n
        }, stall, quiet_s);
        for (k, h) in hs.into_iter().enumerate() {
            switches[k] = h.join().unwrap_or(0);
        }
    });
    // merge the per-PE records into the System's, by stamp
    for m in sys.pes.iter_mut() {
        m.pm().ctx = main;
    }
    let c = &mut sys.ctx;
    c.mod_home = std::mem::take(&mut *sh.mod_home.lock().unwrap());
    for (s_, d, q) in sh.net.drain() {
        c.queues[s_ * n + d] = q;
    }
    let mut log = vec![];
    let mut anom = vec![];
    let mut placed = vec![];
    let mut prog = vec![];
    for l in locals.iter_mut() {
        log.extend(l.seq_log.drain(..).zip(l.log.drain(..)));
        anom.extend(l.seq_anom.drain(..).zip(l.anomalies.drain(..)));
        placed.extend(l.seq_placed.drain(..).zip(l.placed.drain(..)));
        prog.extend(l.seq_prog.drain(..).zip(l.prog.drain(..)));
        for (kind, v) in l.sent.iter() {
            let o = c.sent.get(kind).copied().unwrap_or(0);
            c.sent.insert(*kind, o + v);
        }
        c.multi += l.multi;
        c.lifo_fired += l.lifo_fired;
    }
    log.sort_by_key(|x| x.0);
    anom.sort_by_key(|x| x.0);
    placed.sort_by_key(|x| x.0);
    prog.sort_by_key(|x| x.0);
    c.log.extend(log.into_iter().map(|x| x.1));
    c.anomalies.extend(anom.into_iter().map(|x| x.1));
    c.placed.extend(placed.into_iter().map(|x| x.1));
    c.prog.extend(prog.into_iter().map(|x| x.1));
    c.wec_checks += sh.wec_checks.load(SeqCst);
    c.quiescences += sh.quiescences.load(SeqCst);
    if let Some(msg) = stalled {
        return Err(Exc::Fatal(msg));
    }
    if let Some((_k, e)) = sh.err.lock().unwrap().take() {
        return Err(e);
    }
    PAUSE.store(false, SeqCst);
    sys.left_off = sh.net.all_left();
    let stop = if sys.left_off {
        Some(LEFT_OFF.to_string())
    } else if drive {
        let s: i64 = sys.pes.iter().map(|m| m.nsusp).sum();
        Some(format!("nothing left to run, {} goals waiting", s))
    } else {
        None
    };
    Ok((switches, stop))
}

fn deliver(m: &mut Machine, k: usize, sh: &Shared) -> R<()> {
    let batches = match sh.net.take(k) {
        None => return Ok(()),
        Some(b) => b,
    };
    m.load_run()?;
    let lifo = m.ctx().inject & INJ_LIFO != 0;
    let mut c = 0;
    for (src, mut q) in batches {
        if q.len() > 1 {
            m.ctx().multi += 1;
            if lifo {
                m.ctx().lifo_fired += 1;
            }
        }
        loop {
            let pk = if lifo { q.pop_back() } else { q.pop_front() };
            match pk {
                None => break,
                Some(pk) => {
                    m.receive(src, &pk)?;
                    c += 1;
                }
            }
        }
    }
    sh.net.handled(k, c);
    Ok(())
}

/// what a spinning PE is doing: its queues (a cycle in one?), the goal
/// at their head, its shoen
fn spin_report(m: &Machine, k: usize, dry: u64) -> String {
    fn walk(m: &Machine, mut g: u32) -> (u64, bool) {
        let (mut n, mut seen) = (0u64, std::collections::HashSet::new());
        while g != 0 && n < 5_000_000 {
            if !seen.insert(g) {
                return (n, true);
            }
            g = m.get(g + G_LINK).v;
            n += 1;
        }
        (n, false)
    }
    let (rn, rc) = walk(m, m.rq);
    let (mn, mc) = walk(m, m.mq);
    let mut s = format!("threads: PE {} made {} goal switches with no reduction; rq {} goals{}, mq {} goals{}, mwh {}",
                        k, dry, rn, if rc { " IN A CYCLE" } else { "" }, mn, if mc { " IN A CYCLE" } else { "" }, m.mwh);
    let g = if m.mq != 0 { m.mq } else { m.rq };
    if g != 0 {
        let st = m.get(g + G_STATUS).v;
        let sh = if st >> 2 != 0 { m.load + (st >> 2) } else { 0 };
        s.push_str(&format!("; head goal {:x} status {} code {:x} shoen {:x}", g - m.load, st & 3, m.get(g + G_CODE).v.wrapping_sub(m.load), sh.wrapping_sub(m.load)));
        if sh != 0 {
            s.push_str(&format!(" (status {}, resource left {}, fp {})", m.get(sh + SH_STATUS).v, m.rsc_left(sh), m.is_fp(sh)));
        }
    }
    s
}

fn pe_thread(m: &mut Machine, k: usize, sh: &Shared, limit: u64, drive: bool) -> R<u64> {
    // sched.rs: the slit check looks at this PE's inbox during a chain
    m.set_bells(&sh.net.inbox[k].pending, &sh.net.inbox[k].reqs);
    let r = pe_thread_run(m, k, sh, limit, drive);
    m.bells = [0, 0];
    r
}

fn pe_thread_run(m: &mut Machine, k: usize, sh: &Shared, limit: u64, drive: bool) -> R<u64> {
    let mut sw = 0u64;
    let mut beat = 0u64;
    // a spin: goal switches with no reduction (every goal taken parked or
    // aborted), reported rather than run for ever
    let spin: u64 = std::env::var("PE_NATIVE_SPIN").ok().and_then(|x| x.parse().ok()).unwrap_or(50_000_000);
    let mut dry = 0u64;
    let mut last_red = m.reductions;
    let mut skips = 0;
    loop {
        // the run: to quiescence
        loop {
            if sh.net.aborted() {
                return Ok(sw);
            }
            if sh.net.is_quiet() {
                break;
            }
            if sh.net.pausing() {
                sh.net.leave(k, |r| serve(m, sh, r));
                m.shoen = 0;
                return Ok(sw);
            }
            while let Some(r) = sh.net.take_req(k) {
                serve(m, sh, r);
            }
            if k == 0 && ATTENTION.load(SeqCst) {
                ATTENTION.store(false, SeqCst);
                m.scsi_poll()?;
            }
            if k == 0 {
                m.console_typed()?;
            }
            deliver(m, k, sh)?;
            if m.goal_switch(limit)? {
                sw += 1;
                if m.reductions == last_red {
                    dry += 1;
                    if dry > spin {
                        return Err(Exc::Fatal(spin_report(m, k, dry)));
                    }
                } else {
                    last_red = m.reductions;
                    dry = 0;
                }
                beat += 1;
                if beat == 1024 {
                    sh.net.beat(k, beat);
                    beat = 0;
                }
                continue;
            }
            sh.net.beat(k, beat + 1);
            beat = 0;
            jitter(m.ctx());
            m.load_idle()?;
            match sh.net.idle(k) {
                Wake::Work => continue,
                Wake::Quiet => break,
                Wake::Abort => return Ok(sw),
            }
        }
        m.shoen = 0;
        m.ev(|| "Q".into());
        if !drive {
            return Ok(sw);
        }
        // quiescence: m5_boot.boot's loop, each PE on its own thread
        if m.alarm_var.is_some() {
            sh.armed.fetch_add(1, SeqCst);
        }
        sh.wec.lock().unwrap()[k] = wec_part(m);
        if !sh.net.barrier() {
            return Ok(sw);
        }
        if k == 0 {
            sh.quiescences.fetch_add(1, SeqCst);
            let bad = wec_check(&sh.wec.lock().unwrap());
            sh.wec_checks.fetch_add(1, SeqCst);
            if !bad.is_empty() {
                return Err(Exc::Fatal(format!("threads: WEC not conserved at quiescence: {}", bad[..bad.len().min(5)].join("; "))));
            }
            let polled = m.scsi_poll()?;
            let next = if polled != 0 {
                skips = 0;
                Next::Resume
            } else if sh.armed.load(SeqCst) > 0 {
                skips += 1;
                // the wall clock's alarms are real waits (src/clock.rs),
                // not a clock run on by itself: a performance meter's
                // (row 47) come for as long as it is open
                if skips > 100 && crate::clock::epoch().is_none() {
                    return unimpl("100 alarms in a row with nothing else to do");
                }
                Next::Alarms
            } else {
                skips = 0;
                if !m.dev.idle()? {
                    Next::Stop
                } else {
                    Next::Resume
                }
            };
            *sh.next.lock().unwrap() = next;
            sh.armed.store(0, SeqCst);
            if next != Next::Stop {
                sh.net.reopen();
            }
        }
        if !sh.net.barrier() {
            return Ok(sw);
        }
        let next = *sh.next.lock().unwrap();
        match next {
            Next::Stop => return Ok(sw),
            Next::Alarms => {
                if m.alarm_var.is_some() {
                    m.alarm_skip();
                }
            }
            Next::Resume => {}
        }
    }
}
