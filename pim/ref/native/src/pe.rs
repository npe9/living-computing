//! PIM/m with more than one PE: ref/pimm/pimm_pe.py ported (OURS,
//! multicore_plan.md S3).  Every rule, label and order is pimm_pe.py's
//! (blob recorded in ref/native/README.md); the comments here say only
//! where the port had to choose.
//!
//! A PE is a `Machine` with `pe: Some(PeState)`: the methods pimm_pe.PE
//! overrides dispatch here when it is set (machine.rs `bind`, `ready`,
//! `unify`, `hook`, `report`, `terminate`, `exception`, `goal_switch`,
//! `deref`'s stop, `is_var_tag`; instr.rs's nine instructions; gc.rs's
//! PECollector hooks).  A `System` holds N PEs and the network.
//!
//! The seam S4 (threads) replaces is `SysCtx`: everything a PE reaches
//! outside itself goes through it.  In this deterministic engine a PE
//! reaches it through a raw pointer while it alone runs:
//!   - `send` (a FIFO per ordered pair; S4: the destination's inbound
//!     queue) and the log, counts and placements it writes (S4: per PE,
//!     merged at quiescence);
//!   - `mod_home`, the global numbering of modules made after the split
//!     (S4: a shared counter, or per-PE blocks of numbers);
//!   - `fetch`, which copies a module out of another PE's memory and may
//!     number one there (pimm_pe.py's copy without messages; S4: a
//!     message, or the code area shared read-only).

use crate::machine::*;
use crate::pyd::{i, s, PyDict, PV};
use crate::word::*;
use std::collections::{HashMap, VecDeque};

// external cells and IDs (pimm_pe.py's names)
pub const EXREF: u32 = 0x32;
pub const EXREFX: u32 = 0x33;
pub const EXVAL: u32 = 0x34;
pub const EXVALX: u32 = 0x35;
pub const EUNDF: u32 = 0x2A;
pub const EUNDFX: u32 = 0x2B;
pub const EHOOK: u32 = 0x2C;
pub const EHOOKX: u32 = 0x2D;
pub const M_THROW: i64 = 0;
pub const M_READ: i64 = 6;
pub const M_ANSWER: i64 = 7;
pub const M_RELEASE: i64 = 8;
pub const M_UNIFY: i64 = 9;
pub const THROW_ARGS: usize = 15;
pub const CODE_ID: u32 = 0x1C0;
pub const MODULE_ID: u32 = 0x1C2;
pub const UNIFY_ARG1: usize = 7;
pub const LONG_VECT: u32 = VECT0 + 14;
pub const WEC_UNIT: i64 = 1 << 24;
pub const M_READY: i64 = 1;
pub const M_TERMINATED: i64 = 2;
pub const M_START: i64 = 3;
pub const M_STOP: i64 = 4;
pub const M_ABORT: i64 = 5;
pub const M_EXCEPTION: i64 = 10;
pub const M_REQUEST_WTC: i64 = 14;
pub const M_SUPPLY_WTC: i64 = 15;
pub const M_RETURN_WTC: i64 = 16;
pub const M_REQUEST_RSC: i64 = 17;
pub const M_SUPPLY_RSC: i64 = 18;
pub const M_RETURN_RSC: i64 = 19;
pub const M_ASK_STAT: i64 = 20;
pub const M_ANSWER_STAT: i64 = 21;
/// %answer_profile, %ask_profile (VPIM str_int_cl_packet.psl.c 93-94,
/// HELD; prof.rs)
pub const M_ANSWER_PROF: i64 = 22;
pub const M_ASK_PROF: i64 = 23;
pub const WTC_THROW: i64 = 0x400;
pub const WTC_SUPPLY: i64 = 0x1000000;
pub const WTC_CONTROL: i64 = 1;
pub const WTC_RESERVED: i64 = 3;
pub const RSC_THROW: i128 = 0x1000;
pub const RSC_SUPPLY: i128 = 0x10000;

pub fn kind_name(k: i64) -> Option<&'static str> {
    Some(match k {
        0 => "throw",
        6 => "read",
        7 => "answer_value",
        8 => "release",
        9 => "unify",
        1 => "ready",
        2 => "terminated",
        3 => "start",
        4 => "stop",
        5 => "abort",
        10 => "exception",
        14 => "request_wtc",
        15 => "supply_wtc",
        16 => "return_wtc",
        17 => "request_resource",
        18 => "supply_resource",
        19 => "return_resource",
        20 => "ask_statistics",
        21 => "answer_statistics",
        22 => "answer_profile",
        23 => "ask_profile",
        _ => return None,
    })
}

#[inline(always)]
pub fn is_ex_tag(t: u32) -> bool {
    (EXREF..=EXVALX).contains(&t)
}

#[inline(always)]
pub fn is_e_tag(t: u32) -> bool {
    (EUNDF..=EHOOKX).contains(&t)
}

/// A packet word: a tag (CODE_ID is over a byte) and a Python int
#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct PW {
    pub t: u32,
    pub v: i64,
}

pub fn pw(t: u32, v: i64) -> PW {
    PW { t, v }
}

pub fn pint(v: impl Into<i128>) -> PW {
    PW { t: INT, v: v.into() as i64 }
}

impl PW {
    pub fn of(x: W) -> PW {
        PW { t: x.t, v: x.v as i64 }
    }
    /// the word in memory: 32 bits
    pub fn word(self) -> R<W> {
        if !(0..1i64 << 32).contains(&self.v) || self.t > 0xff {
            return Err(Exc::Fatal(format!("a packet word ({}, {}) written to memory", self.t, self.v)));
        }
        Ok(w(self.t, self.v as u32))
    }
    pub fn repr(self) -> String {
        format!("({}, {})", self.t, self.v)
    }
}

pub type Packet = Vec<PW>;

#[derive(Clone, Debug)]
pub struct Imp {
    pub id: u32,
    pub cell: u32,
    pub read: Option<u32>,
    pub tag: u32,
    pub black: bool,
    pub wec: Option<i64>,
    pub multi: bool,
}

#[derive(Clone, Debug, Default)]
pub struct Home {
    pub e: u32,
    pub fps: PyDict<usize, i64>,
    pub adv: i128,
    pub stat: Vec<i64>,
    pub req: Vec<usize>,
}

impl Home {
    pub fn pv(&self) -> PV {
        PV::Dict(vec![
            (s("e"), i(self.e)),
            (s("fps"), PV::Dict(self.fps.iter().map(|(k, n)| (i(*k as i64), i(*n))).collect())),
            (s("adv"), PV::Int(self.adv)),
            (s("stat"), PV::List(self.stat.iter().map(|x| i(*x)).collect())),
            (s("req"), PV::List(self.req.iter().map(|x| i(*x as i64)).collect())),
        ])
    }
}

#[derive(Clone, Debug)]
pub struct FpInfo {
    pub sid: u32,
    pub wtc: i64,
    pub given: i128,
    pub reported: i128,
    pub wait_wtc: bool,
    pub queued: Vec<(usize, u32, Vec<W>)>,
    pub req: bool,
}

/// The fault injections (pe_inject.py; pimm_pe.py has none of its own:
/// M6_INJECT's are made on the Python side, these are their natives)
pub const INJ_LOCAL: u32 = 1; // every Goal@node(K) on this PE
pub const INJ_LIFO: u32 = 2; // each pair's channel LIFO
pub const INJ_NOWAKE: u32 = 4; // an exported variable bound without waking
pub const INJ_OLDWAIT: u32 = 8; // X = Y on one external cell refused
pub const INJ_NO_UNIFY: u32 = 16; // a unification of an external cell sends nothing
pub const INJ_NODE0: u32 = 64; // current_node's number 0 on every PE

/// One PE's tables (pimm_pe.PE.setup)
pub struct PeState {
    pub pe: usize,
    pub ctx: *mut SysCtx,
    pub exports: PyDict<u32, W>,
    pub next_export: u32,
    pub wec: PyDict<u32, i64>,
    pub black: PyDict<(u32, u32), u32>,
    pub imports: PyDict<u32, Imp>,
    pub bimports: PyDict<u32, u32>,
    pub next_import: u32,
    pub roots: PyDict<PV, W>,
    pub reading: PyDict<u32, u32>,
    pub collections: u64,
    pub mods: Vec<Option<u32>>,
    pub mod_gid: PyDict<u32, usize>,
    pub heap_log: Vec<(u64, u64)>,
    pub paths: PyDict<String, i64>,
    pub homes: PyDict<u32, Home>,
    pub fps: PyDict<u32, u32>,
    pub fpi: PyDict<u32, FpInfo>,
    /// m4_shoen.py's TALLY: a shoen's goals' reductions as end_reduction counts them
    pub tally: i64,
}

unsafe impl Send for PeState {}

impl PeState {
    pub fn new(pe: usize, ctx: *mut SysCtx, mods: &[Option<u32>]) -> PeState {
        let mut mod_gid = PyDict::new();
        for (g, a) in mods.iter().enumerate() {
            if let Some(a) = a {
                mod_gid.insert(*a, g);
            }
        }
        PeState {
            pe,
            ctx,
            exports: PyDict::new(),
            next_export: 1,
            wec: PyDict::new(),
            black: PyDict::new(),
            imports: PyDict::new(),
            bimports: PyDict::new(),
            next_import: 1,
            roots: PyDict::new(),
            reading: PyDict::new(),
            collections: 0,
            mods: mods.to_vec(),
            mod_gid,
            heap_log: vec![],
            paths: PyDict::new(),
            homes: PyDict::new(),
            fps: PyDict::new(),
            fpi: PyDict::new(),
            tally: 0,
        }
    }
}

/// What the PEs share (pimm_pe.System's fields but `pes`)
pub struct SysCtx {
    pub n: usize,
    pub mod_home: Vec<Option<usize>>,
    pub queues: Vec<VecDeque<Packet>>,
    pub log: Vec<PV>,
    pub sent: PyDict<i64, i64>,
    pub anomalies: Vec<PV>,
    pub placed: Vec<(usize, usize, u32)>,
    /// the nodes of enqueue_goal_to_processor placements made by code
    /// of a module not among the loaded ones (a program compiled at the
    /// prompt): what s0_nq.py's hook on that instruction counts
    pub prog: Vec<usize>,
    /// how many modules the System was made with (pimm_pe's System.mods)
    pub loaded_mods: usize,
    pub pes: Vec<*mut Machine>,
    /// deliveries with two or more messages waiting on one channel (m6's count)
    pub multi: u64,
    pub inject: u32,
    pub lifo_fired: u64,
    /// S4: the threaded engine's shared part (null: the deterministic
    /// engine, one SysCtx for every PE).  Under threads each PE has a
    /// SysCtx of its own (its log, counts, placements, `multi`), merged
    /// into the System's at the end of the run by the stamps below
    pub sh: *const crate::threads::Shared,
    pub seq_log: Vec<u64>,
    pub seq_anom: Vec<u64>,
    pub seq_placed: Vec<u64>,
    pub seq_prog: Vec<u64>,
    /// serve.rs GO (demo.py) reads none of log, placed and prog: with
    /// `quiet` they are not kept (a tuple a message; the server grew from 4.2 to 7.3 GB in five minutes
    /// of CMGTP QG5-13, OBSERVED 2026-12-27).  The anomalies always are
    pub quiet: bool,
    /// the jitter's state (threads, PE_NATIVE_JITTER): 0 none
    pub jit: u64,
    /// threads: the quiescences met and the WEC checks made at them
    pub quiescences: u64,
    pub wec_checks: u64,
}

impl SysCtx {
    pub fn blank(n: usize, loaded_mods: usize, inject: u32) -> SysCtx {
        SysCtx {
            n,
            mod_home: vec![],
            queues: vec![],
            log: vec![],
            sent: PyDict::new(),
            anomalies: vec![],
            placed: vec![],
            prog: vec![],
            loaded_mods,
            pes: vec![],
            multi: 0,
            inject,
            lifo_fired: 0,
            sh: std::ptr::null(),
            seq_log: vec![],
            seq_anom: vec![],
            seq_placed: vec![],
            seq_prog: vec![],
            quiet: false,
            jit: 0,
            quiescences: 0,
            wec_checks: 0,
        }
    }

    /// the shared part under threads
    #[inline(always)]
    pub fn shared(&self) -> Option<&crate::threads::Shared> {
        if self.sh.is_null() {
            None
        } else {
            Some(unsafe { &*self.sh })
        }
    }

    /// a global stamp (threads), so that the per-PE logs merge in the
    /// order things happened
    fn stamp(&mut self) -> Option<u64> {
        self.shared().map(|s| s.seq.fetch_add(1, std::sync::atomic::Ordering::Relaxed))
    }

    pub fn push_log(&mut self, v: PV) {
        if self.quiet {
            return;
        }
        if let Some(t) = self.stamp() {
            self.seq_log.push(t);
        }
        self.log.push(v);
    }
    pub fn push_anomaly(&mut self, v: PV) {
        if let Some(t) = self.stamp() {
            self.seq_anom.push(t);
        }
        self.anomalies.push(v);
    }
    pub fn push_placed(&mut self, v: (usize, usize, u32)) {
        if self.quiet {
            return;
        }
        if let Some(t) = self.stamp() {
            self.seq_placed.push(t);
        }
        self.placed.push(v);
    }
    pub fn push_prog(&mut self, k: usize) {
        if self.quiet {
            return;
        }
        if let Some(t) = self.stamp() {
            self.seq_prog.push(t);
        }
        self.prog.push(k);
    }
}

/// the entry numbers of an external ID (VPIM's 20-bit export offset,
/// f_int_cl_msg_type.psl.c; docs/multi_pe.md)
pub const ENTRIES: u32 = 1 << 20;

pub fn ext_id(pe: usize, entry: u32) -> R<u32> {
    if !(pe < 256 && 0 < entry && entry < ENTRIES) {
        return unimpl(format!("an external reference ID out of range: PE {}, entry {}", pe, entry));
    }
    Ok((pe as u32) << 24 | entry)
}

#[inline(always)]
pub fn id_pe(ident: u32) -> usize {
    (ident >> 24) as usize
}

#[inline(always)]
pub fn id_entry(ident: u32) -> u32 {
    ident & 0xfffff
}

pub fn key(x: W) -> (u32, u32) {
    (x.t & !1, x.v)
}

pub fn key_err<T>(k: impl std::fmt::Display) -> R<T> {
    Err(Exc::Fatal(format!("KeyError: {}", k)))
}

fn assertion<T>(what: &str) -> R<T> {
    Err(Exc::Fatal(format!("AssertionError: {}", what)))
}

impl Machine {
    #[inline(always)]
    pub fn p(&self) -> &PeState {
        self.pe.as_deref().unwrap()
    }
    #[inline(always)]
    pub fn pm(&mut self) -> &mut PeState {
        self.pe.as_deref_mut().unwrap()
    }
    #[allow(clippy::mut_from_ref)]
    #[inline(always)]
    pub fn ctx(&self) -> &mut SysCtx {
        unsafe { &mut *self.p().ctx }
    }
    pub fn pe_no(&self) -> usize {
        self.p().pe
    }
    pub fn ran(&mut self, path: &str) {
        let p = self.pm();
        let n = p.paths.get(&path.to_string()).copied().unwrap_or(0);
        p.paths.insert(path.to_string(), n + 1);
    }
    pub fn is_fp(&self, sh: u32) -> bool {
        self.p().fpi.contains_key(&sh)
    }
    pub fn syslog(&mut self, v: Vec<PV>) {
        self.ctx().push_log(PV::Tuple(v));
    }
    fn anomaly(&mut self, v: Vec<PV>) {
        self.ctx().push_anomaly(PV::Tuple(v));
    }
    fn imp(&self, e: u32) -> R<&Imp> {
        match self.p().imports.get(&e) {
            Some(x) => Ok(x),
            None => key_err(e),
        }
    }
    fn imp_mut(&mut self, e: u32) -> R<&mut Imp> {
        match self.pm().imports.get_mut(&e) {
            Some(x) => Ok(x),
            None => key_err(e),
        }
    }
    fn fpi_mut(&mut self, fp: u32) -> R<&mut FpInfo> {
        match self.pm().fpi.get_mut(&fp) {
            Some(x) => Ok(x),
            None => key_err(fp),
        }
    }
    fn home_mut(&mut self, sh: u32) -> R<&mut Home> {
        match self.pm().homes.get_mut(&sh) {
            Some(x) => Ok(x),
            None => key_err(sh),
        }
    }
    fn export(&self, e: u32) -> R<W> {
        match self.p().exports.get(&e) {
            Some(x) => Ok(*x),
            None => key_err(e),
        }
    }
    fn add_count(&mut self, sh: u32, d: u32) -> R<()> {
        let v = self.get(sh + SH_COUNT).v.wrapping_add(d);
        self.put(sh + SH_COUNT, w(INT, v))
    }

    // ---- what a PE knows of the others ---------------------------------
    pub fn pe_wait_value(&mut self, pc: u32, x: u32, y: u32, z: u32, c16: u32) -> R<Next> {
        let a = self.deref(self.r(x));
        let b = self.deref(self.r(y));
        if self.ctx().inject & INJ_OLDWAIT == 0 && self.is_ex(a) && self.is_ex(b) && a.v == b.v {
            self.ran("wait_value of an external cell with itself");
            self.waiting.push(a.v);
            return self.guard_fail();
        }
        crate::instr::wait_value_base(self, pc, x, y, z, c16)
    }

    pub fn pe_current_node(&mut self, x: u32, y: u32) -> R<Next> {
        let k = if self.ctx().inject & INJ_NODE0 != 0 { 0 } else { self.pe_no() as u32 };
        self.set_reg(x, w(INT, k));
        let n = self.ctx().n as u32;
        self.set_reg(y, w(INT, n));
        Ok(Next::Inc)
    }

    pub fn pe_current_processor(&mut self, x: u32, y: u32, z: u32) -> R<Next> {
        let k = self.pe_no() as u32;
        self.set_reg(x, w(INT, k));
        let n = self.ctx().n as u32;
        self.set_reg(y, w(INT, n));
        self.set_reg(z, w(INT, 1));
        Ok(Next::Inc)
    }

    /// `alternatively`: every external cell on the suspension stack is
    /// read, the last noted first, the stack as it was (TM-1044 s3 alternatively(); VPIM
    /// f_reduce_susp_resume.psl.c f_ReadEagerly), so that a goal that
    /// always goes on past it (ExReps' put_pe_window1/5) sees the value
    /// the next time.  `suspend` finds the read already sent
    pub fn pe_read_eagerly(&mut self) -> R<()> {
        for a in self.waiting.clone().into_iter().rev() {
            if is_ex_tag(self.get(a).t) {
                self.ran("eager read");
                self.send_read(a)?;
            }
        }
        Ok(())
    }

    /// forward would export the external cell at v again (indirectly)
    fn goes_indirect(&self, v: W) -> R<bool> {
        let ent = self.imp(self.get(v.v).v)?;
        if !ent.black {
            return Ok(v.t & 1 != 0);
        }
        Ok((v.t & 1 != 0 || ent.read.is_some() || ent.multi) && ent.wec.unwrap() < 2)
    }

    pub fn pe_unbound(&mut self, x: u32, y: u32) -> R<Next> {
        let v = self.deref(self.r(x));
        if self.is_ex(v) && self.get(v.v).k() == EXVAL {
            self.ran("unbound/2 of an external value");
            let (wd, a) = self.vnew(1)?;
            self.put(a, v)?;
            self.set_reg(y, wd);
            return Ok(Next::Inc);
        }
        if self.is_ex(v) {
            self.ran("unbound/2 thrown to the owner");
            let r = self.new_var()?;
            let e = self.get(v.v).v;
            let k = id_pe(self.imp(e)?.id);
            let addr = self.stub("unbound")?.addr;
            let v = if self.goes_indirect(v)? {
                // the owner would get a reference back to this PE and
                // throw the goal here again, for ever (ExReps, IFS No.6,
                // whose abstract PEs poll with unbound/2).  VPIM sends the
                // cell's own ID (f_Send_IntClMsg_ThrowUnbound_Sub), and
                // asks for a black one if it cannot.  OURS, the same end
                // with the messages there are: the external cell made one
                // with a new variable here by %unify, and the goal thrown
                // with that: a pair of PEs' messages keep their order, so
                // the owner's value, if any, is here before the answer
                self.ran("unbound/2 of a reference that would go indirect");
                let n = self.new_var()?;
                let n = w(n.t | 1, n.v);
                self.send_unify(v.v, n, v.t & 1 != 0)?;
                n
            } else {
                v
            };
            self.throw(k, addr, &[v, r], None)?;
            self.set_reg(y, r);
            return Ok(Next::Inc);
        }
        let wd;
        if Machine::unbound(v) {
            let (ww, a) = self.vnew(3)?;
            let k = self.pe_no() as u32;
            self.put(a, w(INT, k))?;
            self.put(a + 1, w(INT, v.v))?;
            self.put(a + 2, v)?;
            wd = ww;
        } else {
            let (ww, a) = self.vnew(1)?;
            self.put(a, v)?;
            wd = ww;
        }
        self.set_reg(y, wd);
        Ok(Next::Inc)
    }

    pub fn pe_get_heap_size(&mut self) {
        let hs = self.heap_size();
        self.pm().heap_log.push(hs);
    }

    pub fn pe_collect_garbage(&mut self) {
        let k = self.pe_no();
        self.syslog(vec![s("ask"), i(k as i64)]);
    }

    /// PE.goal_switch: resource that came back answers a waiting
    /// request, then goal_switch_gc
    pub fn pe_goal_switch(&mut self, limit: u64) -> R<bool> {
        let shs: Vec<u32> = self.p().homes.iter().filter(|(_, h)| !h.req.is_empty()).map(|(s, _)| *s).collect();
        for sh in shs {
            if self.avail(sh)? >= RSC_SUPPLY {
                self.supply(sh)?;
            }
        }
        if self.gc_request {
            self.pm().collections += 1;
            let k = self.pe_no();
            self.syslog(vec![s("gc"), i(k as i64)]);
        }
        self.goal_switch_base(limit)
    }

    /// PE.collect: a collection now (a bench's, at quiescence)
    pub fn pe_collect(&mut self) -> R<String> {
        self.pm().collections += 1;
        let k = self.pe_no();
        self.syslog(vec![s("gc"), i(k as i64)]);
        crate::gc::collect(self)
    }

    // ---- @node ------------------------------------------------------------
    pub fn node_number(&mut self, x: W) -> R<usize> {
        if self.ctx().inject & INJ_LOCAL != 0 {
            return Ok(self.pe_no());
        }
        if x.k() != INT {
            return blt_exc(EXC_ILLEGAL_INPUT, BltPos::At(1), format!("Goal@node({}): illegal_input", x.repr()));
        }
        let k = signed(x.v);
        let n = self.ctx().n as i64;
        if !(0 <= k && k < n) {
            return blt_exc(EXC_RANGE_OVERFLOW, BltPos::No, format!("Goal@node({}) of {} nodes: range_overflow", k, n));
        }
        Ok(k as usize)
    }

    /// Goal@node(K) with K not an integer or not a node: the exception
    /// PIMOS expects (row 4).  HELD: e-shoen.tex 487-511 (illegal_input,
    /// range_overflow, Hint 2: "the first argument to ArgV ... the user
    /// specified node number, and the second argument ... the code"),
    /// debugger/listener/exception.kl1 102-125 and 162-182 (the Listener
    /// matches {enqueue_to_processor, Caller} and ArgV {Prc, Code, _},
    /// "Cannot throw the goal to node"), excpt_tbl.kl1 753 (opcode
    /// 3:65 is enqueue_to_processor).  INFERENCE: ArgV's third element
    /// is the goal's arguments as a vector (the trace form, excpt_tbl.kl1
    /// 414, {Proc, Code, ArgV}).  The goal is not enqueued: the handler's
    /// goal stands for it, as for a built-in.
    fn node_exception(&mut self, e: Exc, pc: u32, code: u32, args: &[W], node: W) -> R<()> {
        let (num, pos, text) = match e {
            Exc::Blt { num, pos, text } => (num, pos, text),
            e => return Err(e),
        };
        if self.shoen == 0 {
            return unimpl(text);
        }
        let av = if args.is_empty() {
            w(VECT0, 0)
        } else {
            let (vw, a) = self.vnew(args.len() as u32)?;
            for (k, x) in args.iter().enumerate() {
                self.put(a + k as u32, *x)?;
            }
            vw
        };
        let p = match pos {
            BltPos::At(p) => Some(p),
            _ => None,
        };
        self.blt_count += 1;
        let cw = w(COD, self.load.wrapping_add(code));
        self.builtin_exception(num, p, pc, &[Some(node), Some(cw), Some(av)])?;
        Ok(())
    }

    pub fn pe_enqueue_goal_to_processor(&mut self, pc: u32, x: u32, y: u32, z: u32, c16: u32) -> R<Next> {
        let n = self.cell(pc + 1).v >> 24;
        let v = self.deref(self.r(x));
        if Machine::unbound(v) {
            return crate::instr::enqueue_goal_to_processor_base(self, pc, x, y, z, c16);
        }
        let nk = self.node_number(v);
        crate::instr::spread_args(self, n, "enqueue_goal_to_processor")?;
        let code = rel(pc + 2, sx16(c16));
        let args: Vec<W> = self.argv[1..n as usize + 1].to_vec();
        let k = match nk {
            Ok(k) => k,
            Err(e) => {
                self.node_exception(e, pc, code, &args, v)?;
                return Ok(Next::Jump(pc + 2));
            }
        };
        let me = self.pe_no();
        self.ctx().push_placed((me, k, code));
        if k == me {
            self.record(READY, code, &args, None)?;
        } else {
            self.throw(k, code, &args, None)?;
        }
        let base = self.module_base(COD, self.load + code)?;
        let nl = self.ctx().loaded_mods;
        if !self.p().mods[..nl.min(self.p().mods.len())].contains(&Some(base)) {
            self.ctx().push_prog(k);
        }
        Ok(Next::Jump(pc + 2))
    }

    pub fn pe_to_processor(&mut self, pc: u32, x: u32, y: u32, z: u32, c16: u32) -> R<Next> {
        let ok_ = (z as usize) < self.st.stub_to_processor.len() && pc == self.st.stub_to_processor[z as usize];
        if !ok_ {
            return unimpl(format!("to_processor at {}", pc));
        }
        let v = self.deref(self.r(x));
        if Machine::unbound(v) {
            return crate::instr::to_processor_base(self, pc, x, y, z, c16);
        }
        let nk = self.node_number(v);
        let (code, args) = crate::instr::to_processor_goal(self, y, z)?;
        let k = match nk {
            Ok(k) => k,
            Err(e) => {
                self.node_exception(e, pc, code, &args, v)?;
                return Ok(Next::Inc);
            }
        };
        let me = self.pe_no();
        self.ctx().push_placed((me, k, code));
        if k == me {
            self.record(READY, code, &args, None)?;
        } else {
            self.throw(k, code, &args, None)?;
        }
        Ok(Next::Inc)
    }

    // ---- sending ------------------------------------------------------------
    pub fn send(&mut self, dst: usize, packet: Packet) {
        let src = self.pe_no();
        let kind = packet[0].v;
        self.load_sent(kind);
        let c = self.ctx();
        let n = c.n;
        let k = c.sent.get(&kind).copied().unwrap_or(0);
        c.sent.insert(kind, k + 1);
        c.push_log(PV::Tuple(vec![s("send"), i(kind), i(src as i64), i(dst as i64)]));
        if !c.sh.is_null() {
            crate::threads::jitter(c);
            let sh: &crate::threads::Shared = unsafe { &*c.sh };
            sh.net.send(src, dst, packet);
            return;
        }
        c.queues[src * n + dst].push_back(packet);
    }

    pub fn throw(&mut self, k: usize, code: u32, args: &[W], sh: Option<u32>) -> R<()> {
        let sh = sh.unwrap_or(self.shoen);
        let (mut sid, mut wtc, mut rsc): (u32, i64, i128) = (0, 0, 0);
        if sh != 0 && self.is_fp(sh) {
            let fw = self.fpi_mut(sh)?.wtc;
            if fw < WTC_THROW + WTC_RESERVED {
                self.ran("throw waits for WTC");
                self.fpi_mut(sh)?.queued.push((k, code, args.to_vec()));
                self.add_count(sh, 1)?;
                if !self.fpi_mut(sh)?.wait_wtc {
                    self.fpi_mut(sh)?.wait_wtc = true;
                    let me = self.pe_no() as i64;
                    self.fp_send(sh, M_REQUEST_WTC, vec![pint(me)], WTC_CONTROL)?;
                }
                return Ok(());
            }
            let f = self.fpi_mut(sh)?;
            f.wtc -= WTC_THROW;
            sid = f.sid;
            wtc = WTC_THROW;
            let left = self.rsc_left(sh) as i128;
            rsc = RSC_THROW.min(left.max(0));
            self.set_rsc_left(sh, left - rsc)?;
            self.fpi_mut(sh)?.given -= rsc;
            self.ran("throw from a foster parent");
        } else if sh != 0 {
            self.home_of(sh)?;
            let adv = self.home_mut(sh)?.adv;
            rsc = RSC_THROW.min((self.rsc_left(sh) as i128 - adv).max(0));
            self.home_mut(sh)?.adv += rsc;
            sid = self.mint(sh, WTC_THROW)?;
            wtc = WTC_THROW;
            self.ran("throw from a shoen");
        }
        self.load_encode();
        let n = self.ctx().n as i64;
        let cw = self.code_out(COD, self.load.wrapping_add(code))?;
        // sched.rs (row 9): fields 3, 4 and 9 the shoen's lowest and
        // highest priorities and the goal's (VPIM
        // f_Put_ThrowGoal_ControlInfo_inLogicalPacket); 0, 0, 0 without
        let (lo, hi, gp) = match self.prio.as_mut() {
            Some(p) => {
                let gp = p.next.take().unwrap_or(p.cur);
                let (lo, hi) = if sh != 0 { self.range_of(sh) } else { (0, crate::sched::TOP) };
                (lo as i64, hi as i64, gp as i64)
            }
            None => (0, 0, 0),
        };
        // index 6: the profiling flag (VPIM f_int_cl_send_data_to_network
        // .psl.c 1250-1254, HELD; prof.rs)
        let pflag = crate::prof::flagged(self, sh) as i64;
        let mut packet = vec![pint(M_THROW), pint(sid), pint(wtc), pint(lo), pint(hi), pint(rsc), pint(pflag), pint(0),
                              pint(n), pint(gp), cw, pint(0), pint(0), pint(0), pint(args.len() as i64)];
        for a in args {
            let ws = self.level0(*a, k)?;
            packet.extend(ws);
        }
        self.send(k, packet);
        Ok(())
    }

    // ---- the shoen across PEs (rung M4) ------------------------------------
    pub fn home_of(&mut self, sh: u32) -> R<()> {
        if self.p().homes.contains_key(&sh) {
            return Ok(());
        }
        let e = self.next_entry()?;
        let p = self.pm();
        let wd = w(SHREC, sh);
        p.exports.insert(e, wd);
        p.wec.insert(e, 0);
        p.black.insert(key(wd), e);
        p.homes.insert(sh, Home { e, ..Default::default() });
        self.add_count(sh, 1)?;
        let k = self.pe_no();
        self.syslog(vec![s("shoen out"), i(k as i64), i(sh)]);
        Ok(())
    }

    pub fn mint(&mut self, sh: u32, n: i64) -> R<u32> {
        self.home_of(sh)?;
        let e = self.home_mut(sh)?.e;
        *self.pm().wec.get_mut(&e).unwrap() -= n;
        ext_id(self.pe_no(), e)
    }

    pub fn free_export(&mut self, e: u32) -> R<()> {
        let x = self.export(e)?;
        self.free_entry(e)?;
        if x.t == SHREC {
            self.shoen_back(x.v)?;
        }
        Ok(())
    }

    pub fn shoen_back(&mut self, sh: u32) -> R<()> {
        let h = match self.pm().homes.remove(&sh) {
            Some(h) => h,
            None => return key_err(sh),
        };
        let k = self.pe_no();
        self.syslog(vec![s("shoen back"), i(k as i64), i(sh)]);
        if h.adv != 0 || h.fps.values().any(|n| *n != 0) || !h.stat.is_empty() || !h.req.is_empty() {
            self.anomaly(vec![s("shoen back with"), i(k as i64), i(sh), h.pv()]);
        }
        let st = self.get(sh + SH_STATUS).v;
        if st != TERMINATED && st != REMOVED {
            self.ended(sh, 0)?;
        }
        Ok(())
    }

    pub fn home_shoen(&mut self, sid: u32) -> R<(u32, u32)> {
        let e = id_entry(sid);
        match self.p().exports.get(&e) {
            Some(x) if x.t == SHREC => Ok((e, x.v)),
            _ => unimpl(format!("a shoen ID {:x} of no shoen here", sid)),
        }
    }

    pub fn to_fps(&mut self, sh: u32, kind: i64, extra: &[PW]) -> R<Vec<usize>> {
        let mut live: Vec<usize> = match self.p().homes.get(&sh) {
            Some(h) => h.fps.iter().filter(|(_, n)| **n != 0).map(|(k, _)| *k).collect(),
            None => vec![],
        };
        live.sort();
        for &k in &live {
            self.to_fp(sh, k, kind, extra, WTC_CONTROL)?;
        }
        Ok(live)
    }

    pub fn to_fp(&mut self, sh: u32, k: usize, kind: i64, extra: &[PW], wtc: i64) -> R<()> {
        self.load_encode();
        let sid = self.mint(sh, wtc)?;
        let mut pk = vec![pint(kind), pint(sid), pint(wtc)];
        pk.extend_from_slice(extra);
        self.send(k, pk);
        Ok(())
    }

    pub fn fp_send(&mut self, fp: u32, kind: i64, extra: Vec<PW>, wtc: i64) -> R<()> {
        let info = self.fpi_mut(fp)?;
        if info.wtc < wtc {
            return unimpl("a foster parent with no WTC for a message (VPIM suspends it)");
        }
        info.wtc -= wtc;
        let sid = info.sid;
        self.load_encode();
        let mut pk = vec![pint(kind), pint(sid), pint(wtc)];
        pk.extend(extra);
        self.send(id_pe(sid), pk);
        Ok(())
    }

    pub fn new_fp(&mut self, sid: u32) -> R<u32> {
        let fp = self.alloc(SH_SIZE)?;
        for (k, v) in [(SH_COUNT, 0), (SH_STATUS, STARTED), (SH_PARENT, 0), (SH_REPORT, 0), (SH_GOAL, 0),
                       (SH_REDUCTIONS, 0), (SH_REMOVE, 0), (SH_MASK, 0), (SH_RSC_HI, 0), (SH_RSC_LO, 0),
                       (SH_RSC_FLAGS, 0)] {
            self.put(fp + k, w(INT, v))?;
        }
        let p = self.pm();
        p.fps.insert(sid, fp);
        p.fpi.insert(fp, FpInfo { sid, wtc: 0, given: 0, reported: 0, wait_wtc: true, queued: vec![], req: false });
        let k = self.pe_no();
        self.syslog(vec![s("fp"), i(k as i64), i(sid)]);
        Ok(fp)
    }

    pub fn fp_end(&mut self, fp: u32) -> R<()> {
        if self.prof.is_some() {
            self.prof_fp_answer(fp, crate::prof::TYPE_FPTERMINATE)?;
        }
        let info = match self.pm().fpi.remove(&fp) {
            Some(x) => x,
            None => return key_err(fp),
        };
        if self.pm().fps.remove(&info.sid).is_none() {
            return key_err(info.sid);
        }
        self.put(fp + SH_STATUS, w(INT, TERMINATED))?;
        let left = (self.rsc_left(fp) as i128).max(0);
        let used = info.given - left - info.reported;
        if !info.queued.is_empty() {
            self.ran("aborted foster parent drops a waiting throw");
        }
        let k = self.pe_no();
        self.syslog(vec![s("fp end"), i(k as i64), i(info.sid)]);
        self.send(id_pe(info.sid), vec![pint(M_TERMINATED), pint(info.sid), pint(k as i64), pint(info.wtc),
                                        pint(left >> 32), pint(left & 0xffffffff),
                                        pint(used >> 32), pint(used & 0xffffffff)]);
        Ok(())
    }

    pub fn pe_terminate(&mut self, sh: u32) -> R<()> {
        if self.is_fp(sh) {
            return self.fp_end(sh);
        }
        if self.get(sh + SH_REPORT).t == INT {
            return unimpl("a foster parent ended twice");
        }
        crate::prof::on_terminate(self, sh)?;
        self.terminate_base(sh)
    }

    pub fn pe_report(&mut self, sh: u32, code: Option<u32>, car: Option<W>) -> R<()> {
        if self.is_fp(sh) {
            if code != Some(REPORT_RESOURCE_LOW) {
                return unimpl(format!("a report {} to a foster parent",
                                      code.map(|c| c.to_string()).unwrap_or("None".into())));
            }
            if !self.fpi_mut(sh)?.req {
                self.fpi_mut(sh)?.req = true;
                self.ran("foster parent asks for resource");
                let me = self.pe_no() as i64;
                self.fp_send(sh, M_REQUEST_RSC, vec![pint(me)], WTC_CONTROL)?;
            }
            return Ok(());
        }
        self.report_base(sh, code, car)?;
        if self.p().homes.contains_key(&sh) {
            let kind = match code {
                Some(REPORT_STARTED) => Some(M_START),
                Some(REPORT_STOPPED) => Some(M_STOP),
                Some(REPORT_ABORTED) => Some(M_ABORT),
                _ => None,
            };
            if let Some(kind) = kind {
                if !self.to_fps(sh, kind, &[])?.is_empty() {
                    self.ran(&format!("{} to the foster parents", kind_name(kind).unwrap()));
                }
            }
        }
        Ok(())
    }

    pub fn charge(&mut self, sh: u32, used: i128) -> R<()> {
        if used != 0 {
            let red = self.get(sh + SH_REDUCTIONS).v as i128;
            self.put(sh + SH_REDUCTIONS, w(INT, ((red + (used >> 1)) & 0xffffffff) as u32))?;
            for s_ in self.chain_of(sh) {
                let l = self.rsc_left(s_) as i128;
                self.set_rsc_left(s_, l - used)?;
            }
        }
        Ok(())
    }

    pub fn avail(&mut self, sh: u32) -> R<i128> {
        let adv = self.home_mut(sh)?.adv;
        Ok(self.rsc_left(sh) as i128 - adv)
    }

    pub fn supply(&mut self, sh: u32) -> R<()> {
        while !self.home_mut(sh)?.req.is_empty() && self.avail(sh)? >= RSC_SUPPLY {
            let h = self.home_mut(sh)?;
            let k = h.req.remove(0);
            h.adv += RSC_SUPPLY;
            self.ran("resource supplied");
            self.to_fp(sh, k, M_SUPPLY_RSC, &[], WTC_CONTROL)?;
        }
        if !self.home_mut(sh)?.req.is_empty() && self.get(sh + SH_RSC_FLAGS).v & RSC_REPORT_DISALLOWED == 0
            && self.get(sh + SH_STATUS).v == STARTED
        {
            let f = self.get(sh + SH_RSC_FLAGS).v | RSC_REPORT_DISALLOWED;
            self.put(sh + SH_RSC_FLAGS, w(INT, f))?;
            self.ran("resource_low for a foster parent");
            self.report_base(sh, Some(REPORT_RESOURCE_LOW), None)?;
        }
        Ok(())
    }

    pub fn pe_shoen_statistics(&mut self, x: u32, y: u32) -> R<Next> {
        self.builtin("shoen_statistics", &[x, y], &[], None, |m, v| {
            let h = v[0];
            if h.t != SHREC {
                return unimpl(format!("shoen_statistics({})", h.repr()));
            }
            let sh = h.v;
            let ho = m.p().homes.contains_key(&sh);
            m.report_base(sh, Some(REPORT_STATISTICS_STARTED), None)?;
            let live = if ho { m.to_fps(sh, M_ASK_STAT, &[])? } else { vec![] };
            if !live.is_empty() {
                m.ran("statistics asked of the foster parents");
                m.home_mut(sh)?.stat.push(live.len() as i64);
            } else {
                m.report_statistics(sh)?;
            }
            Ok(vec![h])
        })?;
        Ok(Next::Inc)
    }

    pub fn report_statistics(&mut self, sh: u32) -> R<()> {
        let red = self.get(sh + SH_REDUCTIONS).v as u64;
        self.report3(sh, REPORT_STATISTICS, red >> 31, red << 1)
    }

    pub fn pe_exception(&mut self, num: u32, tag: u64, slots: Vec<Slot>) -> R<()> {
        let (mut target, mut fp) = (0, 0);
        for sh in self.chain_of(self.shoen) {
            if self.is_fp(sh) {
                fp = sh;
                break;
            }
            if (self.get(sh + SH_MASK).v as u64) & tag != 0 {
                target = sh;
                break;
            }
        }
        if target == 0 && fp == 0 {
            return unimpl(format!("an exception (tag {:x}) no shoen accepts", tag));
        }
        let nc = self.new_var()?;
        let na = self.new_var()?;
        let apply = self.st.stub_apply;
        self.record(READY, apply, &[nc, na], None)?;
        let ws = self.slot_words(slots)?;
        let info = self.alloc(1 + ws.len() as u32)?;
        let me = self.pe_no() as u32;
        self.put(info, w(INT, me))?;
        for (k, c) in ws.iter().enumerate() {
            self.put(info + 1 + k as u32, *c)?;
        }
        let iwd = w(VECT0 + 2 + 2 * ws.len() as u32, info);
        if target != 0 {
            return self.exception_report(target, num, iwd, nc, na);
        }
        self.ran("exception to the shoen");
        let home = id_pe(self.fpi_mut(fp)?.sid);
        let mut extra = vec![pint(tag as i128), pint(num)];
        extra.extend(self.level0(iwd, home)?);
        extra.extend(self.level0(nc, home)?);
        extra.extend(self.level0(na, home)?);
        self.fp_send(fp, M_EXCEPTION, extra, WTC_CONTROL)
    }

    pub fn exception_report(&mut self, target: u32, num: u32, info: W, nc: W, na: W) -> R<()> {
        let m = self.alloc(5)?;
        self.put(m, w(INT, REPORT_EXCEPTION))?;
        self.put(m + 1, w(INT, num))?;
        self.put(m + 2, info)?;
        self.put(m + 3, nc)?;
        self.put(m + 4, na)?;
        self.report_base(target, None, Some(w(VECT0 + 10, m)))
    }

    pub fn receive_goal(&mut self, packet: &Packet, code: u32, args: &[W]) -> R<()> {
        let (sid, wtc, rsc) = (packet[1].v as u32, packet[2].v, packet[5].v as i128);
        // sched.rs (row 9): the goal's priority and its shoen's range, if
        // the packet has them (field 4 nonzero; pimm_pe.py's have zeros)
        let (lo, hi, gp) = (packet[3].v as u32, packet[4].v as u32, packet[9].v as u32);
        let carried = hi != 0;
        if let Some(p) = self.prio.as_mut() {
            p.next = Some(if carried { gp } else { crate::sched::TOP });
        }
        if sid == 0 {
            self.record(READY, code, args, None)?;
            return Ok(());
        }
        if id_pe(sid) == self.pe_no() {
            self.ran("goal came home to its shoen");
            let (e, sh) = self.home_shoen(sid)?;
            self.home_mut(sh)?.adv -= rsc;
            self.record(READY, code, args, Some(sh))?;
            self.add_count(sh, 1)?;
            return self.give_back(e, wtc);
        }
        let fp = match self.p().fps.get(&sid).copied() {
            None => {
                let fp = self.new_fp(sid)?;
                if carried {
                    if let Some(p) = self.prio.as_mut() {
                        p.ranges.insert(fp, (lo, hi));
                    }
                }
                self.fpi_mut(fp)?.wtc = wtc;
                let me = self.pe_no() as i64;
                self.fp_send(fp, M_READY, vec![pint(me)], WTC_CONTROL)?;
                fp
            }
            Some(fp) => {
                self.ran("goal to a foster parent");
                self.fpi_mut(fp)?.wtc += wtc;
                fp
            }
        };
        if packet[6].v == 1 {
            crate::prof::mark(self, fp)?;
        }
        self.fpi_mut(fp)?.given += rsc;
        let l = self.rsc_left(fp) as i128;
        self.set_rsc_left(fp, l + rsc)?;
        self.record(READY, code, args, Some(fp))?;
        self.add_count(fp, 1)
    }

    fn hl(p: &Packet, a: usize, b: usize) -> i128 {
        (p[a].v as i128) << 32 | p[b].v as i128
    }

    pub fn receive_shoen(&mut self, src: usize, kind: i64, packet: &Packet) -> R<()> {
        let (sid, wtc) = (packet[1].v as u32, packet[2].v);
        let name = kind_name(kind).unwrap();
        if id_pe(sid) == self.pe_no() {
            let (e, sh) = self.home_shoen(sid)?;
            self.home_mut(sh)?;
            self.ev(|| format!("N {} {} {}", name, src, e));
            match kind {
                M_READY => {
                    let h = self.home_mut(sh)?;
                    let n = h.fps.get(&src).copied().unwrap_or(0);
                    h.fps.insert(src, n + 1);
                    let st = self.get(sh + SH_STATUS).v;
                    if st == STOPPED {
                        self.ran("ready while stopped");
                        self.to_fp(sh, src, M_STOP, &[], WTC_CONTROL)?;
                    } else if st == TERMINATED || st == REMOVED {
                        self.ran("ready while aborted");
                        self.to_fp(sh, src, M_ABORT, &[], WTC_CONTROL)?;
                    }
                    self.to_fp(sh, src, M_SUPPLY_WTC, &[], WTC_SUPPLY)?;
                    self.give_back(e, wtc)?;
                }
                M_TERMINATED => {
                    let wtc = packet[3].v;
                    let left = Self::hl(packet, 4, 5);
                    let used = Self::hl(packet, 6, 7);
                    let h = self.home_mut(sh)?;
                    match h.fps.get_mut(&src) {
                        Some(n) => *n -= 1,
                        None => return key_err(src),
                    }
                    h.adv -= left + used;
                    self.charge(sh, used)?;
                    let h = self.home_mut(sh)?;
                    if h.req.contains(&src) && h.fps.get(&src).copied().unwrap_or(0) == 0 {
                        h.req.retain(|k| *k != src);
                    }
                    self.give_back(e, wtc)?;
                }
                M_REQUEST_WTC => {
                    self.to_fp(sh, src, M_SUPPLY_WTC, &[], WTC_SUPPLY)?;
                    self.give_back(e, wtc)?;
                }
                M_RETURN_WTC => self.give_back(e, wtc)?,
                M_REQUEST_RSC => {
                    self.home_mut(sh)?.req.push(src);
                    self.supply(sh)?;
                    self.give_back(e, wtc)?;
                }
                M_RETURN_RSC => {
                    self.home_mut(sh)?.adv -= Self::hl(packet, 3, 4);
                    self.give_back(e, wtc)?;
                }
                M_ANSWER_STAT => {
                    let used = Self::hl(packet, 3, 4);
                    self.home_mut(sh)?.adv -= used;
                    self.charge(sh, used)?;
                    let h = self.home_mut(sh)?;
                    if h.stat.is_empty() {
                        return Err(Exc::Fatal("IndexError: list index out of range".into()));
                    }
                    h.stat[0] -= 1;
                    if h.stat[0] == 0 {
                        h.stat.remove(0);
                        self.ran("statistics answered");
                        self.report_statistics(sh)?;
                    }
                    self.give_back(e, wtc)?;
                }
                M_ANSWER_PROF => {
                    self.prof_answer_in(sh, packet)?;
                    if wtc != 0 {
                        self.give_back(e, wtc)?;
                    }
                }
                M_EXCEPTION => {
                    let (tag, num) = (packet[3].v, packet[4].v);
                    let (info, j) = self.pk_get0(packet, 5)?;
                    let (nc, j) = self.pk_get0(packet, j)?;
                    let (na, _) = self.pk_get0(packet, j)?;
                    let mut target = 0;
                    for s_ in self.chain_of(sh) {
                        if (self.get(s_ + SH_MASK).v as i64) & tag != 0 {
                            target = s_;
                            break;
                        }
                    }
                    if target == 0 {
                        return unimpl(format!("an exception (tag {:x}) no shoen accepts", tag));
                    }
                    self.exception_report(target, num as u32, info, nc, na)?;
                    self.give_back(e, wtc)?;
                }
                _ => return unimpl(format!("message kind {} to a shoen", kind)),
            }
            return Ok(());
        }
        let fp = self.p().fps.get(&sid).copied();
        self.ev(|| format!("N {} {} {:x}", name, src, sid));
        let fp = match fp {
            None => {
                self.ran(&format!("no foster parent for {}", name));
                let me = self.pe_no() as i64;
                let back = if kind == M_SUPPLY_RSC {
                    vec![pint(M_RETURN_RSC), pint(sid), pint(wtc), pint(0), pint(RSC_SUPPLY), pint(me)]
                } else if kind == M_ASK_STAT {
                    vec![pint(M_ANSWER_STAT), pint(sid), pint(wtc), pint(0), pint(0), pint(me)]
                } else if kind == M_ASK_PROF {
                    // NO_FP (type 10, f_int_cl_send_control.psl.c 1735, HELD)
                    vec![pint(M_ANSWER_PROF), pint(sid), pint(wtc), pint(crate::prof::TYPE_NO_FP), pint(me), pint(0)]
                } else {
                    vec![pint(M_RETURN_WTC), pint(sid), pint(wtc), pint(me)]
                };
                self.send(id_pe(sid), back);
                return Ok(());
            }
            Some(fp) => fp,
        };
        self.fpi_mut(fp)?.wtc += wtc;
        let st = self.get(fp + SH_STATUS).v;
        match kind {
            M_START => {
                if st == STOPPED {
                    self.put(fp + SH_STATUS, w(INT, STARTED))?;
                    crate::instr::release(self, fp)?;
                }
            }
            M_STOP => {
                if st == STARTED {
                    self.put(fp + SH_STATUS, w(INT, STOPPED))?;
                }
            }
            M_ABORT => {
                self.ran("foster parent aborted");
                self.fp_end(fp)?;
            }
            M_SUPPLY_WTC => {
                let info = self.fpi_mut(fp)?;
                info.wait_wtc = false;
                let queued = std::mem::take(&mut info.queued);
                for (k, code, args) in queued {
                    self.ran("throw sent with the WTC supplied");
                    self.throw(k, code, &args, Some(fp))?;
                    if self.is_fp(fp) {
                        self.ended(fp, 0)?;
                    }
                }
            }
            M_SUPPLY_RSC => {
                let info = self.fpi_mut(fp)?;
                info.req = false;
                info.given += RSC_SUPPLY;
                let l = self.rsc_left(fp) as i128;
                self.set_rsc_left(fp, l + RSC_SUPPLY)?;
                let f = self.get(fp + SH_RSC_FLAGS).v & !RSC_REPORT_DISALLOWED;
                self.put(fp + SH_RSC_FLAGS, w(INT, f))?;
                if st == STARTED && self.rsc_left(fp) > 0 {
                    crate::instr::release(self, fp)?;
                } else if self.rsc_left(fp) <= 0 {
                    // S5 (2026-12-23): still short after the supply (a goal
                    // ran past the resource it had, so the deficit can
                    // exceed one supply unit): ask again at once.
                    // HELD-SOURCE for the re-request: VPIM
                    // src/functions/f_fp_recv_message.psl.c
                    // (docs/nonlocal/vpim.tar.Z) f_SupplyFPResource_Sub
                    // calls f_FPRequestResourceWithoutLock_Sub when the
                    // foster parent has less than _RSC_ENOUGH_TO_CACHE_UNIT
                    // left, and f_FPReceiveSupplyResource then sends
                    // Request_Resource; also ref/pimf/shoen.py
                    // _pk_supply_resource (the held words 1030, 1058-105f),
                    // whose below-zero arm (102d) was never run.  OURS:
                    // the test (left <= 0, not below a cache unit), the
                    // same test as the first request's (taken_check parks
                    // at left <= 0).  Before it the foster parent's goals
                    // stayed parked for ever with no request out
                    // (a count of 40000 on node 1 at Shell>>).
                    self.ran("foster parent asks again, still short after the supply");
                    self.fpi_mut(fp)?.req = true;
                    let f = self.get(fp + SH_RSC_FLAGS).v | RSC_REPORT_DISALLOWED;
                    self.put(fp + SH_RSC_FLAGS, w(INT, f))?;
                    let me = self.pe_no() as i64;
                    self.fp_send(fp, M_REQUEST_RSC, vec![pint(me)], WTC_CONTROL)?;
                }
            }
            M_ASK_PROF => self.prof_fp_answer(fp, crate::prof::TYPE_ANSWER)?,
            M_ASK_STAT => {
                let left = self.rsc_left(fp) as i128;
                let info = self.fpi_mut(fp)?;
                let used = info.given - left - info.reported;
                info.reported += used;
                let me = self.pe_no() as i64;
                self.fp_send(fp, M_ANSWER_STAT, vec![pint(used >> 32), pint(used & 0xffffffff), pint(me)], WTC_CONTROL)?;
            }
            _ => return unimpl(format!("message kind {} to a foster parent", kind)),
        }
        Ok(())
    }

    #[inline(always)]
    pub fn is_ex(&self, d: W) -> bool {
        d.k() == REF && is_ex_tag(self.get(d.v).t)
    }

    pub fn new_export(&mut self, x: W, black: bool) -> R<u32> {
        let e;
        if black && self.p().black.contains_key(&key(x)) {
            e = *self.p().black.get(&key(x)).unwrap();
            self.ran("black entry again");
        } else {
            e = self.next_entry()?;
            let p = self.pm();
            p.exports.insert(e, x);
            if black {
                p.black.insert(key(x), e);
                p.wec.insert(e, 0);
            }
            self.retag(x)?;
        }
        if black {
            *self.pm().wec.get_mut(&e).unwrap() -= WEC_UNIT;
        }
        ext_id(self.pe_no(), e)
    }

    /// The next free export entry: upward from the last one, and past the
    /// last number from 1 again, over the entries still in use.  A
    /// released entry is so taken again only after every number after it
    /// (OURS: the machine kept a free list; the longest wait keeps a
    /// message to a released entry an error, not another word).
    pub fn next_entry(&mut self) -> R<u32> {
        let k = self.pe_no();
        let p = self.pm();
        if p.exports.len() as u32 >= ENTRIES - 1 {
            return unimpl(format!("the export table of PE {} is full: {} entries in use", k, p.exports.len()));
        }
        let mut e = p.next_export;
        loop {
            if e >= ENTRIES {
                e = 1;
            }
            if !p.exports.contains_key(&e) {
                break;
            }
            e += 1;
        }
        p.next_export = e + 1;
        Ok(e)
    }

    pub fn free_entry(&mut self, e: u32) -> R<()> {
        let x = match self.pm().exports.remove(&e) {
            Some(x) => x,
            None => return key_err(e),
        };
        if self.pm().wec.remove(&e).is_some() {
            if self.pm().black.remove(&key(x)).is_none() {
                return key_err(format!("({}, {})", key(x).0, key(x).1));
            }
        }
        self.untag(x)
    }

    pub fn retag(&mut self, x: W) -> R<()> {
        if x.k() == REF {
            let c = self.get(x.v);
            if c.t == UNDF {
                self.put(x.v, w(EUNDF, 0))?;
            } else if c.k() == HOOK {
                self.put(x.v, w(EHOOK, c.v))?;
            }
        }
        Ok(())
    }

    pub fn untag(&mut self, x: W) -> R<()> {
        if x.k() == REF && is_e_tag(self.get(x.v).t) {
            if self.p().exports.values().any(|v| key(*v) == key(x)) {
                return Ok(());
            }
            let c = self.get(x.v);
            self.put(x.v, if c.k() == EUNDF { w(UNDF, 0) } else { w(HOOK, c.v) })?;
        }
        Ok(())
    }

    pub fn give_back(&mut self, e: u32, wec: i64) -> R<()> {
        let k = self.pe_no() as i64;
        let cur = match self.pm().wec.get_mut(&e) {
            None => {
                self.anomaly(vec![s("WEC returned to a white or free entry"), i(k), i(e)]);
                return Ok(());
            }
            Some(x) => {
                *x += wec;
                *x
            }
        };
        if cur > 0 {
            self.anomaly(vec![s("more WEC returned than given"), i(k), i(e)]);
        } else if cur == 0 {
            self.ran("black entry reclaimed");
            self.free_export(e)?;
        }
        Ok(())
    }

    pub fn drop_import(&mut self, imp: u32) -> R<Imp> {
        let ent = match self.pm().imports.remove(&imp) {
            Some(x) => x,
            None => return key_err(imp),
        };
        if ent.black && self.pm().bimports.remove(&ent.id).is_none() {
            return key_err(ent.id);
        }
        Ok(ent)
    }

    pub fn black_export(&mut self, tag: u32, d: W) -> R<Vec<PW>> {
        let id = self.new_export(d, true)?;
        Ok(vec![pw(tag | 1, id as i64), pint(WEC_UNIT)])
    }

    pub fn forward(&mut self, d: W, mrb: bool, _dst: usize) -> R<Vec<PW>> {
        let cell = self.get(d.v);
        let ent = self.imp(cell.v)?.clone();
        let kind = cell.t & !1;
        if !ent.black {
            if !mrb {
                self.ran("white ID passed on");
                self.drop_import(cell.v)?;
                return Ok(vec![pw(kind, ent.id as i64)]);
            }
            self.ran("indirect export");
            return self.black_export(kind, d);
        }
        let wec = ent.wec.unwrap();
        if !mrb && ent.read.is_none() && !ent.multi {
            self.ran("black ID passed on, all its WEC");
            self.drop_import(cell.v)?;
            return Ok(vec![pw(kind | 1, ent.id as i64), pint(wec)]);
        }
        if wec >= 2 {
            self.ran("black ID passed on, half its WEC");
            if !mrb && ent.read.is_none() {
                self.ran("multi-import: half");
            }
            let half = wec >> 1;
            self.imp_mut(cell.v)?.wec = Some(wec - half);
            return Ok(vec![pw(kind | 1, ent.id as i64), pint(half)]);
        }
        self.ran("indirect export, no WEC to give");
        self.black_export(kind, d)
    }

    pub fn level0(&mut self, x: W, dst: usize) -> R<Vec<PW>> {
        let d = self.deref(x);
        let (t, mrb) = (d.t & !1, d.t & 1 != 0);
        // FLT too: VPIM's `case AtomicGrp(): /* ATOM, INT, FLT */`
        // (f_int_cl_put_logical_packet_data.psl.c 1229), as pimm_pe.py
        if t == INT || t == ATOM || t == FLT || t == VECT0 {
            return Ok(vec![pw(t, d.v as i64)]);
        }
        // a module word (MOD, 0x27) goes as a module: its low bit is
        // the tag, not an MRB (native_full_support row 2: the compiler
        // run with `set node = 1` sent one, and as COD it had no
        // predicate head; pimm_pe.py the same since then)
        if t == COD || t == MOD {
            self.ran("code sent");
            return Ok(vec![self.code_out(if d.t == MOD { MOD } else { COD }, d.v)?]);
        }
        if self.is_ex(d) {
            return self.forward(d, mrb, dst);
        }
        let tag = if Machine::unbound(d) {
            EXREF
        } else if t == LIST || t == STRG || self.vsize(d).is_some() {
            EXVAL
        } else {
            return unimpl(format!("exporting {}", d.repr()));
        };
        if mrb {
            self.ran("black export");
            return self.black_export(tag, d);
        }
        Ok(vec![pw(tag, self.new_export(d, false)? as i64)])
    }

    pub fn level1(&mut self, x: W, dst: usize) -> R<Vec<PW>> {
        let d = self.deref(x);
        let t = d.k();
        if Machine::unbound(d) || t == INT || t == ATOM || t == FLT || t == VECT0 || t == COD || t == MOD {
            return self.level0(d, dst);
        }
        self.ran(&format!("level 1 {}", if t == LIST { "list" } else if t == STRG { "string" }
                          else if t == LONG_VECT { "long vector" } else { "vector" }));
        if t == LIST {
            let mut out = vec![pw(LIST, 0)];
            let a = self.taken(d.v, false, false)?;
            out.extend(self.level0(a, dst)?);
            let b = self.taken(d.v + 1, false, false)?;
            out.extend(self.level0(b, dst)?);
            return Ok(out);
        }
        if t == STRG {
            let desc = self.get(d.v);
            if desc.t != CDESC {
                return unimpl("a string without a descriptor");
            }
            let mut out = vec![pw(STRG, 0), PW::of(desc)];
            for k in 0..desc.v & 0xffffff {
                out.push(PW::of(self.get(d.v + 1 + k)));
            }
            return Ok(out);
        }
        let n = match self.vsize(d) {
            Some(n) => n,
            None => return unimpl(format!("exporting {} at level 1", d.repr())),
        };
        let mut out = if t == LONG_VECT { vec![pw(LONG_VECT, 0), pint(n)] } else { vec![pw(t, 0)] };
        let b = self.vbase(d);
        for k in 0..n {
            let a = self.taken(b + k, false, false)?;
            out.extend(self.level0(a, dst)?);
        }
        Ok(out)
    }

    pub fn send_read(&mut self, cell_addr: u32) -> R<u32> {
        let cell = self.get(cell_addr);
        let imp = cell.v;
        if self.imp(imp)?.read.is_none() {
            self.load_encode();
            let v = self.new_var()?;
            let rid = self.new_export(v, false)?;
            self.pm().reading.insert(id_entry(rid), imp);
            let ent = self.imp_mut(imp)?;
            ent.read = Some(v.v);
            let id = ent.id;
            let pk = if ent.black {
                let wec = ent.wec.unwrap();
                let half = wec >> 1;
                ent.wec = Some(wec - half);
                vec![pint(M_READ), pw(cell.t, id as i64), pint(half), pw(EXREF, rid as i64)]
            } else {
                vec![pint(M_READ), pw(cell.t, id as i64), pw(EXREF, rid as i64)]
            };
            self.send(id_pe(id), pk);
        }
        Ok(self.imp(imp)?.read.unwrap())
    }

    pub fn send_release(&mut self, ent: &Imp) {
        self.load_encode();
        let mut pk = vec![pint(M_RELEASE), pw(ent.tag, ent.id as i64)];
        if ent.black {
            pk.push(pint(ent.wec.unwrap()));
        }
        self.send(id_pe(ent.id), pk);
    }

    /// shared: the reference to the cell has its MRB on.  Then, or when
    /// the cell was imported twice or has a read pending, something here
    /// still leads to the cell and so, from now on, to v: v goes out as a
    /// shared value (its MRB on), so that when it is an external cell too
    /// its import entry stays (`forward` gives half the WEC or exports it
    /// indirectly).  OURS, 2026-12-27: with v's own MRB off the entry was
    /// dropped and the next use of the cell stopped with "KeyError: <import>"
    /// (recon/timewarp_router on 3 PEs; tests/pes.rs)
    pub fn send_unify(&mut self, cell_addr: u32, v: W, shared: bool) -> R<()> {
        let cell = self.get(cell_addr);
        let ent = self.drop_import(cell.v)?;
        // Any value is marked, not only an external cell (celplace,
        // 2026-12-27: a goal waits on the reply's variable, which v is bound
        // to below, a second path to v)
        let mut v = v;
        if shared || ent.multi || ent.read.is_some() {
            v = self.deref(v);
            if self.is_ex(v) {
                self.ran("external cell to a shared external cell");
                v = w(v.t | 1, v.v);
            } else {
                v = marked(v);
            }
        }
        let dst = id_pe(ent.id);
        let n = self.ctx().n as i64;
        self.load_encode();
        let mut pk = vec![pint(M_UNIFY), pint(0), pint(0), pint(0), pint(0), pint(0), pint(n), pw(cell.t, ent.id as i64)];
        if ent.black {
            pk.push(pint(ent.wec.unwrap()));
        }
        pk.extend(self.level1(v, dst)?);
        if self.ctx().inject & INJ_NO_UNIFY == 0 {
            self.send(dst, pk);
        }
        if let Some(r) = ent.read {
            self.ran("unify with a read pending");
            self.put(cell_addr, w(REF, r))?;
            self.unify(w(REF, r), v)
        } else {
            self.put(cell_addr, v)
        }
    }

    pub fn answer(&mut self, reply: PW, x: W) -> R<()> {
        let dst = id_pe(reply.v as u32);
        self.load_encode();
        let mut pk = vec![pint(M_ANSWER), reply];
        pk.extend(self.level1(x, dst)?);
        self.send(dst, pk);
        Ok(())
    }

    pub fn reply_when_bound(&mut self, x: W, reply: PW) -> R<()> {
        let d = self.deref(x);
        if !Machine::unbound(d) {
            self.ran("answer at once");
            return self.answer(reply, d);
        }
        self.ran("reply record");
        let g = self.alloc(G_ARGS + 2)?;
        self.put(g + G_LINK, w(INT, 0))?;
        self.put(g + G_STATUS, w(INT, SUSPENDED))?;
        self.put(g + G_CODE, w(INT, 0))?;
        self.put(g + G_ARGN, w(INT, 2))?;
        self.put(g + G_ARGS, d)?;
        self.put(g + G_ARGS + 1, w(INT, reply.v as u32))?;
        self.nsusp += 1;
        self.hook(g, d.v)
    }

    pub fn module_base(&self, tag: u32, a: u32) -> R<u32> {
        if tag == MOD {
            return Ok(a);
        }
        let h = self.get(a - 2);
        if h.t != PREDH {
            return unimpl(format!("code at {:x} has no predicate head", a));
        }
        Ok(a - 2 - (h.v & 0xffffff))
    }

    pub fn module_id(&mut self, base: u32) -> usize {
        if let Some(g) = self.p().mod_gid.get(&base) {
            return *g;
        }
        let me = self.pe_no();
        let c = self.ctx();
        let g = if let Some(sh) = c.shared() {
            let mut h = sh.mod_home.lock().unwrap();
            h.push(Some(me));
            h.len() - 1
        } else {
            c.mod_home.push(Some(me));
            c.mod_home.len() - 1
        };
        let p = self.pm();
        if p.mods.len() < g + 1 {
            p.mods.resize(g + 1, None);
        }
        p.mods[g] = Some(base);
        p.mod_gid.insert(base, g);
        self.ran("module numbered");
        g
    }

    pub fn code_out(&mut self, tag: u32, a: u32) -> R<PW> {
        if (a as i64) - (self.load as i64) < HEAP as i64 {
            return Ok(pw(tag, a as i64));
        }
        let base = self.module_base(tag, a)?;
        let g = self.module_id(base);
        self.ran("code sent by its module");
        Ok(pw(if tag == COD { CODE_ID } else { MODULE_ID }, ((g as i64) << 24) | (a - base) as i64))
    }

    pub fn code_in(&mut self, x: PW) -> R<W> {
        if x.t == COD || x.t == MOD {
            return x.word();
        }
        let g = (x.v >> 24) as usize;
        let base = match self.p().mods.get(g).copied().flatten() {
            Some(b) => b,
            None => self.fetch(g)?,
        };
        Ok(w(if x.t == CODE_ID { COD } else { MOD }, base + (x.v as u32 & 0xffffff)))
    }

    /// another PE of the System (fetch's copy; the deterministic
    /// engine runs one PE at a time)
    fn src_pe(&self, k: usize) -> &'static mut Machine {
        assert!(self.ctx().sh.is_null(), "native: another PE's memory read under threads");
        unsafe { &mut *self.ctx().pes[k] }
    }

    pub fn fetch(&mut self, g: usize) -> R<u32> {
        if !self.ctx().sh.is_null() {
            return crate::threads::fetch(self, g);
        }
        let home = match self.ctx().mod_home.get(g).copied() {
            Some(Some(h)) => h,
            Some(None) => return Err(Exc::Fatal("TypeError: list indices must be integers or slices, not NoneType".into())),
            None => return Err(Exc::Fatal("IndexError: list index out of range".into())),
        };
        if home == self.pe_no() {
            return Err(Exc::Fatal("native: a module fetched from its own PE".into()));
        }
        let src = self.src_pe(home);
        let a = match src.p().mods.get(g).copied() {
            Some(Some(a)) => a,
            _ => return Err(Exc::Fatal("native: fetch of a module its PE does not hold".into())),
        };
        let n = src.get(a).v & 0xffffff;
        let new = self.alloc(n + 1)?;
        let p = self.pm();
        if p.mods.len() < g + 1 {
            p.mods.resize(g + 1, None);
        }
        p.mods[g] = Some(new);
        p.mod_gid.insert(new, g);
        let mut memo = HashMap::new();
        let first = src.get(a);
        self.put(new, first)?;
        for k in 1..=n {
            let c = src.get(a + k);
            let x = self.copy_from(home, c, &mut memo)?;
            self.put(new + k, x)?;
        }
        let me = self.pe_no();
        self.syslog(vec![s("fetch"), i(me as i64), i(g as i64)]);
        self.ran("module fetched");
        Ok(new)
    }

    fn copy_from(&mut self, home: usize, x: W, memo: &mut HashMap<u32, u32>) -> R<W> {
        let (t, v) = (x.t, x.v);
        let k = if t < 0x20 { t & !1 } else { t };
        if k == INT || k == ATOM || k == UNDF || k == VECT0 || t == 0x22 || t == 0x23 || t == PREDH || t == FLT {
            return Ok(x);
        }
        let src = self.src_pe(home);
        if t == MOD || t == COD {
            let base = src.module_base(t, v)?;
            let g = src.module_id(base);
            let here = match self.p().mods.get(g).copied().flatten() {
                Some(h) => h,
                None => self.fetch(g)?,
            };
            return Ok(w(t, here + (v - base)));
        }
        if k == REF {
            if !memo.contains_key(&v) {
                let c = src.get(v);
                let a = self.alloc(1)?;
                memo.insert(v, a);
                let y = if c.k() == UNDF { w(UNDF, 0) } else { self.copy_from(home, c, memo)? };
                self.put(a, y)?;
            }
            return Ok(w(t, memo[&v]));
        }
        if k == LIST {
            return Ok(w(t, self.copy_block(home, v, 2, memo, 0)?));
        }
        if VECT0 + 2 <= k && k <= VECT0 + 12 {
            return Ok(w(t, self.copy_block(home, v, (k - VECT0) / 2, memo, 0)?));
        }
        if k == LONG_VECT {
            let n = 3 + src.get(v + 1).v;
            return Ok(w(t, self.copy_block(home, v, n, memo, 3)?));
        }
        if k == STRG {
            if !memo.contains_key(&v) {
                let n = (src.get(v).v & 0xffffff) + 1;
                let a = self.alloc(n)?;
                memo.insert(v, a);
                for j in 0..n {
                    let c = src.get(v + j);
                    self.put(a + j, c)?;
                }
            }
            return Ok(w(t, memo[&v]));
        }
        unimpl(format!("fetching a module: a word with tag {:02x}", t))
    }

    fn copy_block(&mut self, home: usize, v: u32, n: u32, memo: &mut HashMap<u32, u32>, head: u32) -> R<u32> {
        if let Some(a) = memo.get(&v) {
            return Ok(*a);
        }
        let a = self.alloc(n)?;
        memo.insert(v, a);
        for j in 0..n {
            let c = self.src_pe(home).get(v + j);
            if j < head {
                self.put(a + j, if c.t == VDESC { w(c.t, a + 3) } else { c })?;
            } else {
                let y = self.copy_from(home, c, memo)?;
                self.put(a + j, y)?;
            }
        }
        Ok(a)
    }

    // ---- receiving ------------------------------------------------------------
    pub fn pk_get0(&mut self, pk: &Packet, i_: usize) -> R<(W, usize)> {
        let x = pk[i_];
        let k = x.t & !1;
        if k == INT || k == ATOM || k == FLT || k == VECT0 {
            return Ok((x.word()?, i_ + 1));
        }
        if x.t == COD || x.t == MOD || x.t == CODE_ID || x.t == MODULE_ID {
            return Ok((self.code_in(x)?, i_ + 1));
        }
        if is_ex_tag(x.t) {
            let black = x.t & 1 != 0;
            let (wec, j) = if black { (Some(pk[i_ + 1].v), i_ + 2) } else { (None, i_ + 1) };
            let id = x.v as u32;
            if id_pe(id) == self.pe_no() {
                let e = id_entry(id);
                if !self.p().exports.contains_key(&e) {
                    return unimpl(format!("an ID of a released export entry {} came home", e));
                }
                let word = self.export(e)?;
                if black {
                    self.ran("black ID came home");
                    self.give_back(e, wec.unwrap())?;
                } else {
                    self.ran("white ID came home");
                    self.free_export(e)?;
                }
                return Ok((word, j));
            }
            if black && self.p().bimports.contains_key(&id) {
                self.ran("black ID imported again");
                let e = *self.p().bimports.get(&id).unwrap();
                let ent = self.imp_mut(e)?;
                ent.wec = Some(ent.wec.unwrap() + wec.unwrap());
                ent.multi = true;
                let c = ent.cell;
                return Ok((w(REF, c), j));
            }
            return Ok((self.import_id(x, wec)?, j));
        }
        unimpl(format!("importing {}", x.repr()))
    }

    pub fn import_id(&mut self, x: PW, wec: Option<i64>) -> R<W> {
        let e = self.p().next_import;
        self.pm().next_import += 1;
        let a = self.alloc(1)?;
        self.put(a, w(x.t, e))?;
        let id = x.v as u32;
        let p = self.pm();
        p.imports.insert(e, Imp { id, cell: a, read: None, tag: x.t, black: wec.is_some(), wec, multi: false });
        if wec.is_some() {
            p.bimports.insert(id, e);
        }
        Ok(w(REF, a))
    }

    pub fn get1(&mut self, pk: &Packet, i_: usize) -> R<(W, usize)> {
        let t = pk[i_].t & !1;
        if t == LIST {
            let a = self.alloc(2)?;
            let (car, j) = self.pk_get0(pk, i_ + 1)?;
            let (cdr, j) = self.pk_get0(pk, j)?;
            self.put(a, car)?;
            self.put(a + 1, cdr)?;
            return Ok((w(LIST, a), j));
        }
        if t == STRG {
            let desc = pk[i_ + 1];
            let n = (desc.v & 0xffffff) as u32;
            let a = self.alloc(1 + n)?;
            for k in 0..1 + n {
                let x = pk[i_ + 1 + k as usize].word()?;
                self.put(a + k, x)?;
            }
            return Ok((w(STRG, a), i_ + 2 + n as usize));
        }
        if VECT0 + 2 <= t && t <= LONG_VECT {
            let (n, mut j) = if t == LONG_VECT { (pk[i_ + 1].v as u32, i_ + 2) } else { ((t - VECT0) / 2, i_ + 1) };
            let (wd, b) = self.vnew(n)?;
            for k in 0..n {
                let (e, jj) = self.pk_get0(pk, j)?;
                j = jj;
                self.put(b + k, e)?;
            }
            return Ok((w(wd.t & !1, wd.v), j));
        }
        self.pk_get0(pk, i_)
    }

    pub fn receive(&mut self, src: usize, packet: &Packet) -> R<()> {
        let sh = self.shoen;
        self.shoen = 0;
        let t = self.load_received(packet[0].v);
        let r = self.receive_inner(src, packet);
        self.load_decoded(t);
        self.shoen = sh;
        r
    }

    fn receive_inner(&mut self, src: usize, packet: &Packet) -> R<()> {
        let kind = packet[0].v;
        if kind == M_THROW {
            let n = packet[THROW_ARGS - 1].v as usize;
            let code = self.code_in(packet[10])?.v.wrapping_sub(self.load);
            let mut args = vec![];
            let mut j = THROW_ARGS;
            for _ in 0..n {
                let (a, jj) = self.pk_get0(packet, j)?;
                j = jj;
                args.push(a);
            }
            self.receive_goal(packet, code, &args)?;
            self.ev(|| format!("N throw {} {}", src, code));
        } else if kind_name(kind).is_some() && ![M_READ, M_ANSWER, M_RELEASE, M_UNIFY].contains(&kind) {
            self.receive_shoen(src, kind, packet)?;
        } else if kind == M_UNIFY {
            let x = packet[UNIFY_ARG1];
            let e = self.own_entry(x, "unify")?;
            let var = self.export(e)?;
            let val;
            if x.t & 1 != 0 {
                val = self.get1(packet, UNIFY_ARG1 + 2)?.0;
                self.give_back(e, packet[UNIFY_ARG1 + 1].v)?;
            } else {
                self.free_export(e)?;
                val = self.get1(packet, UNIFY_ARG1 + 1)?.0;
            }
            self.ev(|| format!("N unify {} {}", src, e));
            self.unify(var, val)?;
        } else if kind == M_READ {
            let e = self.own_entry(packet[1], "read")?;
            self.ev(|| format!("N read {} {}", src, e));
            let x = self.export(e)?;
            if packet[1].t & 1 != 0 {
                self.reply_when_bound(x, packet[3])?;
                self.give_back(e, packet[2].v)?;
            } else {
                self.reply_when_bound(x, packet[2])?;
            }
        } else if kind == M_ANSWER {
            let e = self.own_entry(packet[1], "answer_value")?;
            let v = self.export(e)?;
            self.free_export(e)?;
            let imp = match self.pm().reading.remove(&e) {
                Some(x) => x,
                None => return key_err(e),
            };
            let val = self.get1(packet, 2)?.0;
            self.ev(|| format!("N answer {} {}", src, e));
            let ent = if self.p().imports.contains_key(&imp) { Some(self.drop_import(imp)?) } else { None };
            self.ran(&format!("answer, import {}", if ent.is_some() { "kept" } else { "given up" }));
            if let Some(ent) = ent {
                self.put(ent.cell, v)?;
                self.send_release(&ent);
            }
            self.unify(v, val)?;
        } else if kind == M_RELEASE {
            let id = packet[1].v as u32;
            let e = id_entry(id);
            if id_pe(id) != self.pe_no() {
                return assertion("a %release of another PE's entry");
            }
            let k = self.pe_no() as i64;
            if !self.p().exports.contains_key(&e) {
                self.anomaly(vec![s("release of a free entry"), i(k), i(e)]);
            } else if packet[1].t & 1 != 0 {
                self.give_back(e, packet[2].v)?;
            } else if self.p().wec.contains_key(&e) {
                self.anomaly(vec![s("white release of a black entry"), i(k), i(e)]);
            } else {
                self.free_export(e)?;
            }
            self.ev(|| format!("N release {} {}", src, e));
        } else {
            return unimpl(format!("message kind {}", kind));
        }
        Ok(())
    }

    pub fn own_entry(&self, x: PW, what: &str) -> R<u32> {
        if !(is_ex_tag(x.t) && id_pe(x.v as u32) == self.pe_no()) {
            return assertion(&format!("({}, {})", x.repr(), self.pe_no()));
        }
        let e = id_entry(x.v as u32);
        if !self.p().exports.contains_key(&e) {
            return unimpl(format!("%{} to a released export entry {}", what, e));
        }
        Ok(e)
    }

    // ---- external cells -----------------------------------------------------
    pub fn pe_hook(&mut self, g: u32, var: u32) -> R<()> {
        let mut var = var;
        if is_ex_tag(self.get(var).t) {
            var = self.send_read(var)?;
        }
        let c = self.get(var);
        if !is_e_tag(c.t) {
            return self.hook_base(g, var);
        }
        self.put(var, if c.k() == EUNDF { w(UNDF, 0) } else { w(HOOK, c.v) })?;
        self.hook_base(g, var)?;
        let v = self.get(var).v;
        self.put(var, w(EHOOK, v))
    }

    pub fn pe_bind(&mut self, rf: W, x: W) -> R<()> {
        let c = self.get(rf.v);
        if c.k() == EHOOK && x.k() == REF && self.get(x.v).t == MGHOK {
            self.ran("merger input to an exported variable goals wait on");
            return self.merger_wait(rf, x);         // not bound: it stays exported
        }
        if c.k() == EHOOK && self.ctx().inject & INJ_NOWAKE == 0 {
            self.put(rf.v, w(HOOK, c.v))?;
        }
        self.bind_base(rf, x)
    }

    pub fn pe_ready(&mut self, g: u32) -> R<()> {
        if self.get(g + G_CODE).v != 0 {
            return self.ready_base(g);
        }
        let d = self.deref(self.get(g + G_ARGS));
        if Machine::unbound(d) {
            self.ran("reply record waits again");
            self.put(g + G_STATUS, w(INT, SUSPENDED))?;
            self.put(g + G_ARGS, d)?;
            self.nsusp += 1;
            return self.hook(g, d.v);
        }
        self.put(g + G_STATUS, w(INT, TAKEN))?;
        let r = self.get(g + G_ARGS + 1).v;
        self.answer(pw(EXREF, r as i64), d)
    }

    /// The binding order rule, which keeps two PEs from pointing at each
    /// other: an exported variable is not bound to an unsafe external
    /// reference (TR-390 6.1, printed pp. 16-17; TM-1044 s9 1672-1693:
    /// unsafe, `%unify` with the variable as its second argument; safe,
    /// bound here).  Safe: the exporting PE's number is below this PE's
    /// (TM-1044 s9 799-805).  A variable never exported is bound always
    /// (s9 1666-1668), and an EXVAL cell is a value on its way.
    fn unsafe_for(&self, var: W, ex: W) -> R<bool> {
        let cell = self.get(ex.v);
        if !is_e_tag(self.get(var.v).t) || cell.k() == EXVAL {
            return Ok(false);
        }
        Ok(id_pe(self.imp(cell.v)?.id) > self.pe_no())
    }

    pub fn pe_unify(&mut self, a: W, b: W) -> R<()> {
        let (mut da, mut db) = (self.deref(a), self.deref(b));
        let (ea, mut eb) = (self.is_ex(da), self.is_ex(db));
        if !ea && !eb {
            return self.unify_base(a, b);
        }
        if eb && !ea {
            std::mem::swap(&mut da, &mut db);
            eb = ea;
        }
        if eb && da.v == db.v {
            return Ok(());
        }
        if Machine::unbound(db) && !eb {
            if self.unsafe_for(db, da)? {
                self.ran("exported variable to an unsafe external cell");
                // kept here too, so on a marked path: its one black ID, by
                // which the other PE knows it again
                return self.send_unify(da.v, w(db.t | 1, db.v), da.t & 1 != 0);
            }
            self.ran("variable to external cell");
            return self.bind(db, da);
        }
        // the cell held elsewhere too (its path's MRB on) points at db from
        // now on, so what is sent is not db's only reference.  HELD-SOURCE:
        // VPIM f_reduce_active_unify.psl.c f_IfSuccessActUnifyWithPtrMRBX,
        // the new value's MRB the OR of the pointer's and its own.  Before
        // (celplace on 4 PEs, recon/timewarp_router on 3, 2026-12-27) a
        // single-reference ID was passed on, its import dropped and the cell
        // left pointing at it (`KeyError` at the next %read)
        if da.t & 1 != 0 {
            self.ran("unify with a cell held elsewhere");
        }
        self.send_unify(da.v, db, da.t & 1 != 0)
    }
}

/// N PEs and the network between them (pimm_pe.System)
pub struct System {
    pub pes: Vec<Box<Machine>>,
    pub ctx: Box<SysCtx>,
    /// the randomized schedule's state (a seed; None: pimm_pe.py's order)
    pub rng: Option<u64>,
    /// S4: a run is one OS thread a PE (src/threads.rs), not the round-robin
    pub threads: bool,
    /// S4: the threads' jitter seed (PE_NATIVE_JITTER; None: none)
    pub jitter: Option<u64>,
    /// how a drive on threads may leave off (serve.rs GO; row 3)
    pub leave: crate::threads::Leave,
    /// the last drive left off with goals still to run
    pub left_off: bool,
}

unsafe impl Send for System {}

impl System {
    /// PEs made from machines (their `pe` set here), mods the loaded
    /// modules' descriptors in the loaded order
    pub fn new(mut pes: Vec<Box<Machine>>, mods: &[Option<u32>]) -> System {
        let n = pes.len();
        let mut ctx = Box::new(SysCtx {
            mod_home: vec![None; mods.len()],
            queues: (0..n * n).map(|_| VecDeque::new()).collect(),
            ..SysCtx::blank(n, mods.len(), 0)
        });
        let cp: *mut SysCtx = &mut *ctx;
        for (k, m) in pes.iter_mut().enumerate() {
            if m.pe.is_none() {
                m.pe = Some(Box::new(PeState::new(k, cp, mods)));
            } else {
                let p = m.pm();
                p.pe = k;
                p.ctx = cp;
            }
            m.multi = true;
        }
        ctx.pes = pes.iter_mut().map(|m| &mut **m as *mut Machine).collect();
        System { pes, ctx, rng: None, threads: false, jitter: None,
                 leave: crate::threads::Leave::Never, left_off: false }
    }

    pub fn n(&self) -> usize {
        self.ctx.n
    }

    fn next_rand(&mut self) -> u64 {
        // splitmix64
        let s = self.rng.as_mut().unwrap();
        *s = s.wrapping_add(0x9E3779B97F4A7C15);
        let mut z = *s;
        z = (z ^ (z >> 30)).wrapping_mul(0xBF58476D1CE4E5B9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94D049BB133111EB);
        z ^ (z >> 31)
    }

    pub fn queues_empty(&self) -> bool {
        self.ctx.queues.iter().all(|q| q.is_empty())
    }

    /// System.deliver: the messages waiting for PE k, from the
    /// lower-numbered sender first
    pub fn deliver(&mut self, k: usize) -> R<()> {
        let n = self.n();
        for s_ in 0..n {
            if s_ == k {
                continue;
            }
            let qi = s_ * n + k;
            if self.ctx.queues[qi].len() > 1 {
                self.ctx.multi += 1;
            }
            let lifo = self.ctx.inject & INJ_LIFO != 0;
            if lifo && self.ctx.queues[qi].len() > 1 {
                self.ctx.lifo_fired += 1;
            }
            loop {
                let pk = if lifo { self.ctx.queues[qi].pop_back() } else { self.ctx.queues[qi].pop_front() };
                match pk {
                    None => break,
                    Some(pk) => self.pes[k].receive(s_, &pk)?,
                }
            }
        }
        Ok(())
    }

    /// System.run: every PE in turn, PE 0 first, each for `quota` goal
    /// switches, until no PE has a goal and no message is in flight (or
    /// for `rounds` turns of every PE).  With `rng` set, each round
    /// takes the PEs in a random order and each turn is a random length
    /// in 1..=quota (OURS, for S4's answer-level tests; delivery stays
    /// FIFO per pair and at a goal switch).  The goal switches each PE
    /// made.
    pub fn run(&mut self, quota: u64, limit: u64, rounds: Option<u64>) -> R<Vec<u64>> {
        if self.threads {
            if rounds.is_some() || self.rng.is_some() {
                return unimpl("threads: a run of so many rounds, or a seeded schedule, is the round-robin's only");
            }
            return crate::threads::run(self, limit, false).map(|x| x.0);
        }
        let n = self.n();
        let mut switches = vec![0u64; n];
        let mut rounds = rounds;
        loop {
            if let Some(r) = rounds.as_mut() {
                if *r == 0 {
                    break;
                }
                *r -= 1;
            }
            let mut busy = false;
            let mut order: Vec<usize> = (0..n).collect();
            if self.rng.is_some() {
                for j in (1..n).rev() {
                    let r = (self.next_rand() % (j as u64 + 1)) as usize;
                    order.swap(j, r);
                }
            }
            for &k in &order {
                let q = if self.rng.is_some() { 1 + self.next_rand() % quota.max(1) } else { quota };
                for _ in 0..q {
                    self.deliver(k)?;
                    if !self.pes[k].goal_switch(limit)? {
                        break;
                    }
                    switches[k] += 1;
                    busy = true;
                }
            }
            if !busy && self.queues_empty() {
                break;
            }
        }
        for m in self.pes.iter_mut() {
            m.shoen = 0;
            m.ev(|| "Q".into());
        }
        Ok(switches)
    }

    /// pimm_pe.shoen_accounting
    pub fn shoen_accounting(&self) -> Vec<PV> {
        if !self.queues_empty() {
            return vec![PV::Tuple(vec![s("messages in flight")])];
        }
        let mut bad = vec![];
        for m in &self.pes {
            let p = m.p();
            for (_sh, h) in p.homes.iter() {
                let sid = (p.pe as u32) << 24 | h.e;
                let mut fps = vec![];
                for o in &self.pes {
                    if let Some(fp) = o.p().fps.get(&sid) {
                        fps.push((o.p().pe, o.p().fpi.get(fp).unwrap()));
                    }
                }
                let held: i64 = fps.iter().map(|(_, i_)| i_.wtc).sum();
                let wec = *p.wec.get(&h.e).unwrap();
                if wec + held != 0 {
                    bad.push(PV::Tuple(vec![s("WTC not accounted for"), i(p.pe as i64), i(wec), i(held)]));
                }
                let out: i128 = fps.iter().map(|(_, i_)| i_.given - i_.reported).sum();
                if h.adv != out {
                    bad.push(PV::Tuple(vec![s("resource out"), i(p.pe as i64), PV::Int(h.adv), PV::Int(out)]));
                }
                let mut live: Vec<usize> = h.fps.iter().filter(|(_, n)| **n != 0).map(|(k, _)| *k).collect();
                live.sort();
                let mut ks: Vec<usize> = fps.iter().map(|(k, _)| *k).collect();
                ks.sort();
                if live != ks {
                    bad.push(PV::Tuple(vec![s("foster parents known"), i(p.pe as i64),
                                            PV::List(live.iter().map(|x| i(*x as i64)).collect()),
                                            PV::List(fps.iter().map(|(k, _)| i(*k as i64)).collect())]));
                }
            }
        }
        bad
    }
}

// ---- S0's rules (pimm_pe.py blob 9eb40d3a, 2026-12-10) ----------------------
impl Machine {
    /// PE.merger_bind: a merger input unified with an external cell
    /// sends the cell's owner %unify with the input exported (OURS)
    pub fn pe_merger_bind(&mut self, strm: W, x: W) -> R<()> {
        let v = self.deref(x);
        if self.is_ex(v) {
            self.ran("merger input to external cell");
            return self.send_unify(v.v, strm, v.t & 1 != 0);
        }
        if Machine::unbound(v) && self.get(v.v).k() == EUNDF && v.v != strm.v {
            // an exported variable with no goal waiting is a variable:
            // the path from it to the input (HELD-SOURCE, VPIM
            // f_reduce_merger_unify.psl.c f_Unify_MGHOK_UNDF_Sub, which
            // takes UNDF or EUNDF; native_full_support row 2)
            self.ran("merger input to an exported variable");
            return self.put(v.v, w(REF | (v.t | strm.t) & 1, strm.v));
        }
        if Machine::unbound(v) && self.get(v.v).k() == EHOOK {
            self.ran("merger input to an exported variable goals wait on");
            return self.merger_wait(v, strm);       // HookGrp() has EHOOK too
        }
        self.merger_bind_base(strm, x)
    }

    /// PE.merger_tail_other: a merger input's tail an external cell is
    /// unified with the input cell, as merger_bind does (OURS)
    pub fn pe_merger_tail_other(&mut self, tref: W, c: u32, cell: W) -> R<Option<W>> {
        if cell.k() == EUNDF {
            // the tail an exported variable with no goal waiting: the
            // path from it to the input cell, as for UNDF (HELD-SOURCE,
            // VPIM f_Unify_MGHOK_LIST_Sub: the CDR's `case UNDF: case
            // EUNDF:` calls f_Unify_MGHOK_UNDF_Sub; native_full_support
            // row 2, met when the shell's stream was exported before the
            // merger read its tail)
            self.ran("merger tail an exported variable");
            self.put(tref.v, w(REF | tref.t & 1, c))?;
            return Ok(None);
        }
        if cell.k() == EHOOK {
            self.ran("merger tail an exported variable goals wait on");
            self.merger_wait(tref, w(REF, c))?;
            return Ok(None);
        }
        if !is_ex_tag(cell.t) {
            return self.merger_tail_other_base(tref, c, cell);
        }
        self.ran("merger tail an external cell");
        self.send_unify(tref.v, w(REF | tref.t & 1, c), tref.t & 1 != 0)?;
        Ok(None)
    }

    /// PE.i_allow_shoen_resource_report: pimm.py's, then (1) a started
    /// shoen still out of resource with goals parked reports resource_low
    /// at once, and (2) the foster parents still asking are supplied
    /// (VPIM's order).  (1) is VPIM's
    /// f_Send_IntClMsg_SupplyResource_ToResourceRequestFPs_Sub, called by
    /// f_AllowShoenResourceReport_Sub (f_shoen_control.psl.c), for the
    /// shoen's own PE, whose parked goals are the request (INFERENCE).
    /// From 2026-12-23 to 2026-12-27 it ran only without priorities; but
    /// a job spread over PEs charges the shoens above it by whole
    /// answers, their deficit can pass one grant (PIMOS adds 10^9), and
    /// nothing then asked for the next: work(4,400000000,R) and the 10x6
    /// pentomino ended with no answer
    pub fn pe_allow_shoen_resource_report(&mut self, pc: u32, x: u32, y: u32, z: u32, c16: u32) -> R<crate::machine::Next> {
        let h = self.deref(self.reg[x as usize]);
        let nxt = crate::instr::allow_shoen_resource_report_base(self, pc, x, y, z, c16)?;
        if h.t != SHREC {
            return Ok(nxt);
        }
        let sh = h.v;
        if self.get(sh + SH_STATUS).v == STARTED && self.rsc_left(sh) <= 0 && self.get(sh + SH_GOAL).v != 0
            && self.get(sh + SH_RSC_FLAGS).v & RSC_REPORT_DISALLOWED == 0 {
            self.ran("resource_low again after allow_resource_report");
            let f = self.get(sh + SH_RSC_FLAGS).v | RSC_REPORT_DISALLOWED;
            self.put(sh + SH_RSC_FLAGS, w(INT, f))?;
            self.report_base(sh, Some(REPORT_RESOURCE_LOW), None)?;
        }
        if self.p().homes.get(&sh).map(|h| !h.req.is_empty()).unwrap_or(false) {
            self.ran("foster parents asking after allow_resource_report");
            self.supply(sh)?;
        }
        Ok(nxt)
    }
}
