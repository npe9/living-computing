//! The machine: pimm.py's class Machine, ported method for method
//! (the pimm.py blob this matches is recorded in ref/native/README.md).
//! One PE's whole state is this struct; what every PE may share, the
//! code below the heap and the decode tables, is `Static`, behind an
//! Arc (multicore_plan.md S3/S4).

use crate::device::Device;
use crate::word::*;
use std::collections::{HashMap, HashSet};
use std::io::Write;
use std::sync::Arc;

/// pimm.py's exceptions: Unimplemented, Fail, RuntimeError, Suspend,
/// fep.FepError, ifs_sweep.Budget; Fatal for what would end the Python
/// process with a traceback (a KeyError, a ValueError)
#[derive(Debug, Clone)]
pub enum Exc {
    Unimpl(String),
    Fail { text: String, terms: Option<(W, W)> },
    Runtime(String),
    Suspend(String),
    Fep(String),
    Budget(String),
    Fatal(String),
    /// A body built-in's exception (row 4 of docs/native_full_support.md,
    /// OURS carrier): raised inside a built-in's function, turned into
    /// the firmware's report by Machine::builtin (blt_raise).  `text` is
    /// the refusal it was before, used if it escapes a built-in.
    Blt { num: u32, pos: BltPos, text: String },
}

/// Where a built-in exception's Pos slot comes from: a given 1-origin
/// operand position, the position of the operand holding this word,
/// or no Pos slot (the firmware formats without one: excpt_tbl.kl1
/// 44-55, integer_overflow, integer_zero_division,
/// invalid_floating_point_operation, arity_mismatch, and the forms of
/// range_overflow / out_of_bounds without a position)
#[derive(Debug, Clone, Copy)]
pub enum BltPos {
    At(u32),
    Of(W),
    No,
}

pub type R<T> = Result<T, Exc>;

/// the console's attention key is pending (row 3, OURS; set by
/// threads.rs attention_check): PE 0 polls its waiting SCSI commands
pub static ATTENTION: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);

/// the console, as pe_native.py's answers to the FEP's commands say it
/// (device.rs, only under `--shell`; row 3 of native_full_support, OURS):
/// CONSOLE_BUSY; CONSOLE_WAITS, PIMOS has a getl held and no line is
/// typed; CONSOLE_TYPED, a line is typed for the getl held
pub static CONSOLE: std::sync::atomic::AtomicU32 = std::sync::atomic::AtomicU32::new(CONSOLE_BUSY);
pub const CONSOLE_BUSY: u32 = 0;
pub const CONSOLE_WAITS: u32 = 1;
pub const CONSOLE_TYPED: u32 = 2;

/// the run is to leave off with goals still to run (threads.rs
/// background): every PE gives way at its next goal switch
pub static PAUSE: std::sync::atomic::AtomicBool = std::sync::atomic::AtomicBool::new(false);

/// the interactive console (demo.py --shell; PIMNATIVE_ATTN set, row 3,
/// OURS): a PE busy in one goal still takes interrupts.  Every 65,536
/// instructions it looks: PE 0 polls the FEP when the attention key is
/// pending, and from then until it is next idle it `rotate`s.  Any PE
/// with goals woken (mwh, mq) or packets waiting sets `slit`, and its
/// next `execute` becomes an enqueue of the same goal (Machine::
/// yield_goal), so the goals woken (PIMOS's attention handling, a stop
/// or an abort of the shoen) run.  Rotating, the yielded goal goes to
/// the tail of the ready queue, so the goals those made ready run too
/// (without it, observed 2026-12-23: no ' ?? Interruption'); otherwise
/// to its head, and the ready queue's order is the usual one.
/// Only after the key: with the yield's condition also "any goal
/// ready" and the rotation on all the time, a compile after
/// exception(5) at Shell>> ended "Deadlock detected !!" in outp.kl1
/// convert_register_number/2, under --det deterministically at the
/// 263rd rotation -- an order dependence in ref/native not yet found
/// (native_full_support.md row 3).
/// HELD-SOURCE (VPIM, ICOT's PSL model of the PIM firmware): the event
/// flags are tested at every proceed and execute, and the handler runs
/// external interrupts (the SPC, i.e. the SCSI to the FEP; the timer;
/// network packets) and other PEs' signals there, the current goal
/// pushed back when it must give way (`vpim/src/interpreter/
/// klb_control.psl.c` 66-67, 126-129, 175-185; `functions/
/// f_event_handler_main.psl.c` f_SlitCheck_Sub).  OURS: the look every
/// 65,536 instructions in place of the flags, execute only, and the
/// tail rotation in place of PIM/m's priorities (since sched.rs, row 9,
/// only under PE_NATIVE_INJECT=no_prio).  Off for every other
/// run, so the oracle runs and their traces are unchanged.
pub fn interactive() -> bool {
    static P: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    *P.get_or_init(|| std::env::var("PIMNATIVE_ATTN").map(|x| !x.is_empty()).unwrap_or(false))
}

/// raise built-in exception `num` (word.rs EXC_*) from inside a
/// built-in's function
pub fn blt_exc<T>(num: u32, pos: BltPos, text: impl Into<String>) -> R<T> {
    Err(Exc::Blt { num, pos, text: text.into() })
}

pub fn unimpl<T>(s: impl Into<String>) -> R<T> {
    Err(Exc::Unimpl(s.into()))
}

pub fn runtime<T>(s: impl Into<String>) -> R<T> {
    Err(Exc::Runtime(s.into()))
}

pub fn unify_fail(text: String, a: W, b: W) -> Exc {
    Exc::Fail { text, terms: Some((a, b)) }
}

/// What an instruction handler returns: None (the next cell), a pc,
/// or 'done'
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Next {
    Inc,
    Jump(u32),
    Done,
}

pub type Handler = fn(&mut Machine, u32, u32, u32, u32, u32) -> R<Next>;

#[derive(Clone, Debug)]
pub struct Stub {
    pub addr: u32,
    pub dirs: Vec<u8>,
    pub words: u32,
    pub fn_: Option<u32>,
}

/// Decode table entries: a name index, or one of these
pub const D_FN_MISSING: i32 = -1;
pub const D_NO_NAME: i32 = -2;

/// The read-only part: the image and stubs as loaded (pimm.py
/// Machine.cells below its length), the stub table, the decode tables
pub struct Static {
    pub load: u32,
    pub code: Vec<W>,
    pub image_cells: u32,
    pub stubs: HashMap<String, Stub>,
    pub names: Vec<String>,
    pub handlers: Vec<Option<Handler>>,
    /// by region (0 image, 1 stub, 2 heap), (t - 0x22) << 16 | op << 8 | x
    pub dec: [Vec<i32>; 3],
    /// the base name of a function-numbered opcode, for messages
    pub base: [Vec<i32>; 3],
    pub stub_apply: u32,
    /// apply_tracing's stub: a goal of it is a traced goal (trace.rs)
    pub stub_apply_tracing: u32,
    /// apply_spying's stub: a goal of it is a goal in spy mode (trace.rs)
    pub stub_apply_spying: u32,
    pub stub_unify_step: u32,
    pub stub_merger_unify: u32,
    pub stub_to_processor: Vec<u32>,
    /// the stub table by name, as Machine.builtin reads it
    pub to_processor_addr: HashMap<u32, u32>,
}

#[derive(Clone, Debug)]
pub struct ScsiCmd {
    pub unit: i64,
    pub lun: i64,
    pub cdb: Vec<u32>,
    pub length: i64,
    pub dir: i64,
    pub buf: Vec<u32>,
    pub word: W,
    pub cdbw: W,
    pub outs: Vec<W>,
}

pub const PRESENT: u64 = 1 << 63;

pub enum Taken {
    Run,
    Aborted,
    Park,
}

/// an exception slot: a word, or the argv vector i_suspend makes
/// after the handler goal (pimm.py passes a function)
pub enum Slot {
    W(W),
    RegsVector(u32),
}

pub struct Machine {
    pub st: Arc<Static>,
    pub load: u32,
    pub size: u32,
    pub mem: Vec<u64>,
    pub reg: Vec<W>,
    pub argv: Vec<W>,
    pub wk: Option<Vec<W>>,
    pub hp: u32,
    pub rq: u32,
    pub mq: u32,
    pub mwh: u32,
    pub mwt: u32,
    pub shoen: u32,
    pub chain: u64,
    pub next_atom: u32,
    pub sp: u32,
    pub sp_single: bool,
    pub nsusp: i64,
    pub steps: u64,
    pub reductions: u64,
    pub builtin_waits: u64,
    /// built-in exceptions reported (row 4; OURS counter, not in a snapshot)
    pub blt_count: u64,
    /// interactive(): an interrupt is pending; yields made (OURS)
    pub slit: bool,
    pub yields: u64,
    pub rotate: bool,
    /// trace mode for the goal being reduced (trace.rs; row 7)
    pub trace: Option<crate::trace::Trace>,
    /// spy mode for the goal being reduced (trace.rs; row 7)
    pub spy: Option<crate::trace::Spy>,
    pub goal_waits: u64,
    pub scsi_waiting: Vec<ScsiCmd>,
    pub scsi_commands: u64,
    pub scsi_deferred: u64,
    pub alarm_time: Option<u32>,
    pub alarm_var: Option<W>,
    pub tick_skip: u64,
    pub heap_limit: u64,
    /// the large allocations since the collection that set heap_lo
    pub heap_big: (Option<u32>, i64),
    pub set_in_place: bool,
    /// `--mark-bound`: pimm.py mark_bound
    pub mark_bound: bool,
    /// how far before heap_limit the collection is asked for: VPIM's
    /// HEAP_INSURANCE, or a runner's (main.rs --heap-insurance, OURS)
    pub heap_insurance: u64,
    pub heap_lo: Option<u32>,
    pub gc_request: bool,
    pub gc_count: u64,
    pub heap_alert_var: Option<W>,
    pub heap_alert_size: Option<i64>,
    pub profile_record: Option<Vec<W>>,
    /// load.rs: the time in messages not yet written into the records
    pub msg_time: crate::load::MsgTime,
    /// the profiling shoen's counts on this machine (prof.rs; None
    /// until one is made here)
    pub prof: Option<Box<crate::prof::Prof>>,
    pub dl_void: Option<HashSet<u32>>,
    pub dl_alone: Option<HashMap<u32, u32>>,
    /// goal records suspended by suspend_goal since the last collection,
    /// and the suspended records the last collection kept: the batch
    /// collector's candidates for deadlock (gc.rs lost_goals; row 15,
    /// OURS: VPIM sweeps the old area instead, which has no headers here)
    pub susp_known: Vec<u32>,
    /// the maximal deadlocked goals the last collection found, reported
    /// after it (gc.rs report_lost)
    pub gc_lost: Vec<u32>,
    /// merger records made since the last collection and those it kept
    /// with inputs left; the maximal perpetually suspended ones the last
    /// collection found (row 15, as susp_known and gc_lost)
    pub merger_known: Vec<u32>,
    /// a built-in's wait record (builtin, below) -> the module and the
    /// offset of the built-in instruction, the Mod and Offs a batch-GC
    /// report names (row 15; relocated by gc.rs keep_known)
    pub blt_sites: HashMap<u32, (u32, u32)>,
    pub gc_lost_mergers: Vec<u32>,
    pub deadlocks: bool,
    pub dl_off: Vec<u32>,
    pub ahead: bool,
    pub alt: Option<u32>,
    pub waiting: Vec<u32>,
    pub pc: Option<u32>,
    pub supplied: Vec<(i64, i64, W)>,
    pub dev: Box<dyn Device>,
    /// the full trace (pimm.py's non-terse sink), or None
    pub tr: Option<Box<dyn Write + Send>>,
    /// what oracle_suite's Console sink keeps: the I lines counted
    /// (stopped at the budget), the C and S lines and the E deadlock
    /// lines with the count they came at
    pub instructions: u64,
    pub budget: u64,
    pub csp: Vec<(u64, String)>,
    pub dls: Vec<(u64, String)>,
    pub gc_lines: Vec<String>,
    /// a PE of a System (pimm_pe.PE): its tables (pe.rs)
    pub pe: Option<Box<crate::pe::PeState>>,
    /// pe.is_some(), for the hot paths (deref, taken)
    pub multi: bool,
    /// each collection's (lo, hp, to, top), for a System's get (sysio.rs)
    pub gc_moves: Vec<(u32, u32, u32, u32)>,
    /// sched.rs (a PE only): the chain count at which execute makes the
    /// slit check, the inbox's bells (threads), the slits made
    pub slit_at: u64,
    pub bells: [usize; 2],
    pub slits: u64,
    /// sched.rs (a PE only, unless `no_prio`): the ready queue's
    /// priorities; the higher-priority events raised
    pub prio: Option<Box<crate::sched::Prio>>,
    pub prio_events: u64,
}

const UNIFY_GOES_ON: [&str; 5] = ["get_atom", "get_integer", "get_value", "get_bound_value", "get_nil"];

pub fn wrepr(ws: &[W]) -> String {
    let v: Vec<String> = ws.iter().map(|x| x.repr()).collect();
    format!("[{}]", v.join(", "))
}

impl Machine {
    // ---- memory, registers, the trace ---------------------------------
    #[inline(always)]
    pub fn get(&self, a: u32) -> W {
        let c = self.mem[a.wrapping_sub(self.load) as usize];
        if c & PRESENT == 0 {
            self.key_error(a);
        }
        w(((c >> 32) & 0xff) as u32, c as u32)
    }

    #[cold]
    fn key_error(&self, a: u32) -> ! {
        std::panic::panic_any(Exc::Fatal(format!("KeyError: {} (a memory cell never written)", a)))
    }

    /// mem.get(a, (0, 0))
    pub fn get0(&self, a: u32) -> W {
        if a < self.load || a >= self.load + self.size {
            return w(0, 0);
        }
        let c = self.mem[(a - self.load) as usize];
        if c & PRESENT == 0 {
            w(0, 0)
        } else {
            w(((c >> 32) & 0xff) as u32, c as u32)
        }
    }

    #[inline(always)]
    pub fn present(&self, a: u32) -> bool {
        a >= self.load && a < self.load + self.size && self.mem[(a - self.load) as usize] & PRESENT != 0
    }

    #[inline(always)]
    pub fn raw_put(&mut self, a: u32, x: W) {
        self.mem[(a - self.load) as usize] = PRESENT | (x.t as u64) << 32 | x.v as u64;
    }

    #[inline(always)]
    pub fn put(&mut self, a: u32, x: W) -> R<()> {
        if a < self.load || a >= self.load + self.size {
            return runtime(format!("write outside memory: {:x}", a));
        }
        debug_assert!(x.t < 256);
        self.mem[(a - self.load) as usize] = PRESENT | (x.t as u64) << 32 | x.v as u64;
        if self.tr.is_some() {
            let s = format!("M {} {:02x}{:08x}", a - self.load, x.t, x.v);
            self.line(&s);
        }
        Ok(())
    }

    #[inline(always)]
    pub fn set_reg(&mut self, i: u32, x: W) {
        self.reg[i as usize] = x;
        if self.tr.is_some() {
            let s = format!("R {} {:02x}{:08x}", i, x.t, x.v);
            self.line(&s);
        }
    }

    #[inline(always)]
    pub fn set_argv(&mut self, i: u32, x: W) {
        self.argv[i as usize] = x;
        if self.tr.is_some() {
            let s = format!("A {} {:02x}{:08x}", i, x.t, x.v);
            self.line(&s);
        }
    }

    pub fn set_wk(&mut self, i: u32, x: W) {
        if self.wk.is_none() {
            self.wk = Some(vec![w(INT, 0); 256]);
        }
        self.wk.as_mut().unwrap()[i as usize] = x;
        if self.tr.is_some() {
            let s = format!("V {} {:02x}{:08x}", i, x.t, x.v);
            self.line(&s);
        }
    }

    pub fn wk_get(&self, i: u32) -> W {
        match &self.wk {
            Some(v) => v[i as usize],
            None => w(INT, 0),
        }
    }

    #[inline(always)]
    pub fn r(&self, i: u32) -> W {
        self.reg[i as usize]
    }

    pub fn line(&mut self, s: &str) {
        if let Some(t) = self.tr.as_mut() {
            t.write_all(s.as_bytes()).unwrap();
            t.write_all(b"\n").unwrap();
        }
    }

    /// Machine.event: the line to the trace; the Console sink's keeps
    pub fn event(&mut self, s: &str) {
        self.line(s);
        let c = s.as_bytes()[0];
        if c == b'C' || c == b'S' {
            self.csp.push((self.instructions, s.to_string()));
        } else if s.starts_with("E deadlock") {
            self.dls.push((self.instructions, s.to_string()));
        }
    }

    /// an event line only the full trace reads, formatted only then
    #[inline(always)]
    pub fn ev(&mut self, f: impl FnOnce() -> String) {
        if self.tr.is_some() {
            let s = f();
            self.line(&s);
        }
    }

    #[inline(always)]
    pub fn cell(&self, pc: u32) -> W {
        if (pc as usize) < self.st.code.len() {
            self.st.code[pc as usize]
        } else {
            self.get(self.load.wrapping_add(pc))
        }
    }

    pub fn stub(&self, name: &str) -> R<&Stub> {
        match self.st.stubs.get(name) {
            Some(s) => Ok(s),
            None => unimpl(format!("{}: no stub in asm/pimm_stubs.py", name)),
        }
    }

    // ---- data ---------------------------------------------------------
    #[inline(always)]
    pub fn set_sp(&mut self, a: u32) {
        self.sp = a;
        self.sp_single = false;
    }

    pub fn alloc(&mut self, n: u32) -> R<u32> {
        let a = self.hp;
        if a as u64 + n as u64 >= self.load as u64 + self.size as u64 {
            return runtime("heap full");
        }
        if self.heap_limit != 0 {
            let lo = self.heap_lo;
            let used = (a as i64 + n as i64) - lo.unwrap_or(self.load + HEAP) as i64;
            // allocations larger than the margin below are no overrun before
            // the collection they ask for (pimm.py alloc; OURS)
            if n as u64 > HEAP_INSURANCE {
                let before = if self.heap_big.0 == lo { self.heap_big.1 } else { 0 };
                self.heap_big = (lo, before + n as i64);
            }
            // on a System the limit gives an eighth more until the
            // collection at the next reduction (recon/phi, 2026-12-27; OURS;
            // the memory's own end is checked above)
            let slack = if self.multi { self.heap_limit as i64 / 8 } else { 0 };
            if lo.is_some() && used > self.heap_limit as i64 + slack {
                let big = if self.heap_big.0 == lo { self.heap_big.1 } else { 0 };
                if used - big > self.heap_limit as i64 + slack {
                    return runtime("heap full: past the heap limit");
                }
            }
            if used > self.heap_limit as i64 - self.heap_insurance as i64 {
                self.gc_request = true;
                // the collection is made at the next goal switch: a chain
                // that would run past the limit before it (gav's string
                // loops, IFS 94; recon/phi, 2026-12-27) ends at its next execute
                // instead, the slit check (sched.rs; pimm.py alloc)
                if self.multi && used > self.heap_limit as i64 - HEAP_INSURANCE as i64 / 2 {
                    self.slit_at = 0;
                }
            }
        }
        self.hp += n;
        Ok(a)
    }

    pub fn new_var(&mut self) -> R<W> {
        let a = self.alloc(1)?;
        self.put(a, w(UNDF, 0))?;
        Ok(w(REF, a))
    }

    #[inline(always)]
    pub fn deref(&self, mut x: W) -> W {
        let mut on = false;
        while x.k() == REF {
            on = on || (x.t & 1) != 0;
            let c = self.get(x.v);
            if c.t == UNDF || c.k() == HOOK || c.t == MGHOK
                || (self.multi && (crate::pe::is_ex_tag(c.t) || crate::pe::is_e_tag(c.t))) {
                break;
            }
            x = c;
        }
        if on {
            marked(x)
        } else {
            x
        }
    }

    #[inline(always)]
    pub fn unbound(x: W) -> bool {
        x.k() == REF
    }

    pub fn bind(&mut self, rf: W, x: W) -> R<()> {
        if self.multi {
            return self.pe_bind(rf, x);
        }
        self.bind_base(rf, x)
    }

    pub fn bind_base(&mut self, rf: W, x: W) -> R<()> {
        let old = self.get(rf.v);
        if old.t == MGHOK {
            return self.merger_bind(rf, x);
        }
        if old.k() == HOOK && x.k() == REF && self.get(x.v).t == MGHOK {
            return self.merger_wait(rf, x);
        }
        let mut x = x;
        if rf.t & 1 != 0 && x.t == REF && self.mark_bound {
            // a variable bound to another: pimm.py bind (2026-12-27),
            // HELD-SOURCE VPIM f_IfSuccessActUnifyWithPtrMRBX
            x = marked(x);
        }
        // a marked path marks the value (pimm.py bind_marks: HELD-SOURCE,
        // VPIM f_reduce_active_unify.psl.c 49-69
        // f_IfSuccessActUnifyWithPtrMRBX, PDSS unify.c): without it two
        // readers of a variable were reported as a deadlock (rodin on 8 PEs,
        // recon/phi on 2, 2026-12-27; tests/pes.rs).  On a System, as
        // pimm_pe.py; one machine is pimm.py's, which leaves it out unless
        // PIMNATIVE_BIND_MARKS asks for it (Co-HLEX, IFS No.65)
        let x = if (self.multi || bind_marks()) && rf.t & 1 != 0 { marked(x) } else { x };
        self.put(rf.v, x)?;
        if old.k() == HOOK {
            let mut s = old.v;
            while s != 0 {
                let g = self.get(s + S_GOAL).v;
                let st = self.get(g + G_STATUS).v;
                if st & 3 == SUSPENDED && self.parked(g, st) {
                    // S4 (OURS, a fix to pimm.py's park): a goal parked
                    // on a stopped or exhausted shoen is SUSPENDED too,
                    // so a hook left from an earlier suspension on two
                    // or more variables would wake it while it is still
                    // on the parked list, and the shoen's release would
                    // queue it again: a cycle in the ready queue (met on
                    // OS threads, M6, 2 of 16 runs).  Every hook of a
                    // parked goal is stale (it was taken to run), so it
                    // wakes nothing.
                    if self.multi {
                        self.ran("a stale hook of a parked goal wakes nothing");
                    }
                } else if st & 3 == SUSPENDED {
                    let load = self.load;
                    self.ev(|| format!("W {}", g - load));
                    if let Some(a) = self.dl_alone.as_mut() {
                        a.remove(&g);
                    }
                    self.put(g + G_STATUS, w(INT, st & !3 | READY))?;
                    self.ready(g)?;
                    self.nsusp -= 1;
                }
                s = self.get(s + S_NEXT).v;
            }
        }
        Ok(())
    }

    pub fn ready(&mut self, g: u32) -> R<()> {
        if self.multi {
            return self.pe_ready(g);
        }
        self.ready_base(g)
    }

    pub fn ready_base(&mut self, g: u32) -> R<()> {
        if self.prio.is_some() {
            return self.push_ready(g);
        }
        self.put(g + G_LINK, w(INT, self.rq))?;
        self.rq = g;
        Ok(())
    }

    pub fn unify(&mut self, a: W, b: W) -> R<()> {
        if self.multi {
            return self.pe_unify(a, b);
        }
        self.unify_base(a, b)
    }

    pub fn unify_base(&mut self, a: W, b: W) -> R<()> {
        let a = self.deref(a);
        let b = self.deref(b);
        if Self::unbound(a) {
            if !(Self::unbound(b) && b.v == a.v) {
                if self.deadlocks && Self::unbound(b) && self.dl_unify(a, b)? {
                    return Ok(());
                }
                self.bind(a, b)?;
            }
            return Ok(());
        }
        if Self::unbound(b) {
            return self.bind(b, a);
        }
        if a.k() != b.k() {
            return Err(unify_fail(format!("unify {} {}", a.repr(), b.repr()), a, b));
        }
        let k = a.k();
        if k == INT || k == ATOM || k == FLT {
            if a.v != b.v {
                return Err(unify_fail(format!("unify {} {}", a.repr(), b.repr()), a, b));
            }
            return Ok(());
        }
        if k == VECT0 {
            return Ok(());
        }
        if k == STRG {
            // two string objects: equal when their element size and
            // elements are, else a unification failure (HELD-SOURCE,
            // VPIM interpreter/klb_unify_bound.psl.c 286-291,
            // f_IfStringEqual; functions/f_reduce_string_ope.psl.c
            // 199-215 f_CompareString_Sub: descriptor, then the words).
            // Refused before (2026-12-24, native_full_support row 50:
            // change_password compares the new password with its
            // retyping, server/user/pass_body.kl1 113).  ref/pimm/pimm.py
            // still refuses
            if a.v != b.v && self.string(a)? != self.string(b)? {
                return Err(unify_fail(format!("unify {} {}", a.repr(), b.repr()), a, b));
            }
            return Ok(());
        }
        if k == LIST || (VECT0 + 2..=VECT0 + 14).contains(&k) {
            let addr = self.st.stub_unify_step;
            self.record(READY, addr, &[a, b, w(INT, 0)], None)?;
            return Ok(());
        }
        unimpl(format!("unify of {} and {}", a.repr(), b.repr()))
    }

    // ---- strings ------------------------------------------------------
    fn desc(&self, x: W) -> R<(u32, u32, u32)> {
        let d = self.get(x.v);
        if d.t != CDESC {
            return runtime(format!("string without a descriptor at {:x}", x.v));
        }
        let v = d.v;
        let typ = (v >> 24) & 7;
        let words = v & 0xffffff;
        let pad = (v >> 27) & (if typ == 0 { 31 } else { 3 });
        if !matches!(typ, 0 | 3 | 4 | 5) {
            return unimpl(format!("string element type {}", typ));
        }
        Ok((typ, words, pad))
    }

    /// (size, elements)
    pub fn string(&self, x: W) -> R<(u32, Vec<u32>)> {
        let (typ, words, pad) = self.desc(x)?;
        let size = if typ != 0 { 1 << typ } else { 1 };
        let a = x.v + 1;
        let per = 32 / size;
        let mut out = Vec::with_capacity((words * per) as usize);
        for i in 0..words {
            let xw = self.get(a + i).v;
            for k in 0..per {
                let sh = 32 - size * (k + 1);
                out.push(if size == 32 { xw } else { (xw >> sh) & ((1 << size) - 1) });
            }
        }
        let n = out.len() as i64 - pad as i64;
        out.truncate(n.max(0) as usize);
        Ok((size, out))
    }

    pub fn string_length(&self, x: W) -> R<(u32, u32)> {
        let (typ, words, pad) = self.desc(x)?;
        let size = if typ != 0 { 1 << typ } else { 1 };
        let n = words as i64 * (32 / size) as i64;
        Ok((size, (n - pad as i64).max(0) as u32))
    }

    pub fn string_element(&self, x: W, i: i64) -> R<Option<u32>> {
        let (size, n) = self.string_length(x)?;
        if !(0 <= i && i < n as i64) {
            return Ok(None);
        }
        let i = i as u32;
        let per = 32 / size;
        let xw = self.get(x.v + 1 + i / per).v;
        let sh = 32 - size * (i % per + 1);
        Ok(Some(if size == 32 { xw } else { (xw >> sh) & ((1 << size) - 1) }))
    }

    pub fn new_string(&mut self, n: i64, size: i64) -> R<W> {
        if !matches!(size, 1 | 8 | 16 | 32) || n < 0 {
            return unimpl(format!("new_string({}, {})", n, size));
        }
        self.make_string(size as u32, &vec![0; n as usize])
    }

    pub fn set_element(&mut self, s: W, i: i64, e: i64) -> R<W> {
        if self.set_in_place {
            return self.set_element_in_place(s, i, e);
        }
        self.set_element_copy(s, i, e)
    }

    /// `--set-in-place` (OURS, opt-in): a string reached with its MRB off is
    /// written in place, M92 p. 430's rule, which set_vector_element follows;
    /// the copy the first write makes is answered with the MRB off.  Without
    /// it an unload of QUIXOTE's 130 modules (IFS No.11), written element by
    /// element in one goal, passes any heap.  The same strings either way
    fn set_element_in_place(&mut self, s: W, i: i64, e: i64) -> R<W> {
        let (size, n) = self.string_length(s)?;
        if s.t & 1 != 0 || !(0 <= i && i < n as i64) {
            let c = self.set_element_copy(s, i, e)?;
            return Ok(W { t: c.t & !1, ..c });
        }
        let (i, per) = (i as u32, 32 / size);
        let (a, sh) = (s.v + 1 + i / per, 32 - size * (i % per + 1));
        let mask = (((1u64 << size) - 1) as u32) << sh;
        let old = self.get(a);
        self.put(a, W { v: old.v & !mask | ((e as u32) << sh & mask), ..old })?;
        Ok(s)
    }

    fn set_element_copy(&mut self, s: W, i: i64, e: i64) -> R<W> {
        let (size, mut elems) = self.string(s)?;
        if !(0 <= i && i < elems.len() as i64) {
            return blt_exc(EXC_OUT_OF_BOUNDS, BltPos::At(2), format!("built-in exception: string index {}", i));
        }
        let mask: u64 = (1u64 << size) - 1;
        elems[i as usize] = ((e as u64) & mask) as u32;
        self.make_string(size, &elems)
    }

    pub fn element(&self, s: W, i: i64) -> R<W> {
        match self.string_element(s, i)? {
            Some(e) => Ok(w(INT, e)),
            None => blt_exc(EXC_OUT_OF_BOUNDS, BltPos::At(2), format!("built-in exception: string index {}", i)),
        }
    }

    pub fn make_string(&mut self, size: u32, elems: &[u32]) -> R<W> {
        let typ = match size {
            1 => 0,
            8 => 3,
            16 => 4,
            32 => 5,
            _ => return Err(Exc::Fatal(format!("KeyError: string size {}", size))),
        };
        let per = 32 / size;
        let words = (elems.len() as u32 + per - 1) / per;
        let pad = words * per - elems.len() as u32;
        let a = self.alloc(1 + words)?;
        self.put(a, w(CDESC, (pad << 27) | (typ << 24) | words))?;
        let mask: u64 = (1u64 << size) - 1;
        for i in 0..words {
            let mut x: u64 = 0;
            for k in 0..per {
                let j = (i * per + k) as usize;
                let e = if j < elems.len() { elems[j] as u64 & mask } else { 0 };
                x = (x << size) | e;
            }
            self.put(a + 1 + i, w(INT, x as u32))?;
        }
        Ok(w(STRG | 1, a))
    }

    // ---- vectors ------------------------------------------------------
    pub fn vsize(&self, x: W) -> Option<u32> {
        let t = x.k();
        if t == VECT0 + 14 {
            return Some(self.get(x.v + 1).v);
        }
        if (VECT0..=VECT0 + 12).contains(&t) {
            Some((t - VECT0) / 2)
        } else {
            None
        }
    }

    pub fn vbase(&self, x: W) -> u32 {
        if x.k() == VECT0 + 14 {
            self.get(x.v).v
        } else {
            x.v
        }
    }

    pub fn vnew(&mut self, n: u32) -> R<(W, u32)> {
        if n <= 6 {
            let a = self.alloc(n)?;
            return Ok((w(VECT0 + 2 * n + new_vector_mrb(), a), a));
        }
        let a = self.alloc(n + 3)?;
        self.put(a, w(VDESC, a + 3))?;
        self.put(a + 1, w(INT, n))?;
        self.put(a + 2, w(INT, n))?;
        Ok((w(VECT0 + 14 + new_vector_mrb(), a), a + 3))
    }

    pub fn taken(&mut self, a: u32, single: bool, mark: bool) -> R<W> {
        let c = self.get(a);
        if self.is_var_tag(c.t) {
            return Ok(if single { w(REF, a) } else { w(REF + 1, a) });
        }
        if mark && marked(c) != c {
            self.put(a, marked(c))?;
        }
        Ok(if single { c } else { marked(c) })
    }

    /// t & ~1 in self.VAR_TAGS (a PE adds EUNDF and EHOOK)
    #[inline(always)]
    pub fn is_var_tag(&self, t: u32) -> bool {
        let k = t & !1;
        k == UNDF || k == HOOK || k == MGHOK || (self.multi && (k == crate::pe::EUNDF || k == crate::pe::EHOOK))
    }

    // ---- goals --------------------------------------------------------
    pub fn record(&mut self, status: u32, code: u32, args: &[W], shoen: Option<u32>) -> R<u32> {
        let g = self.record_base(status, code, args, shoen)?;
        if status == SUSPENDED && self.deadlocks {
            // row 15: a batch-GC deadlock candidate (gc.rs lost_goals),
            // a goal's or a built-in's (instr.rs) suspension alike
            self.susp_known.push(g);
        }
        Ok(g)
    }

    fn record_base(&mut self, status: u32, code: u32, args: &[W], shoen: Option<u32>) -> R<u32> {
        if self.prio.is_some() {
            return self.record_prio(status, code, args, shoen);
        }
        let g = self.alloc(G_ARGS + args.len() as u32)?;
        self.put(g + G_LINK, w(INT, if status == READY { self.rq } else { 0 }))?;
        let gs = self.gstatus(status, shoen);
        self.put(g + G_STATUS, gs)?;
        self.put(g + G_CODE, w(INT, self.load.wrapping_add(code)))?;
        self.put(g + G_ARGN, w(INT, args.len() as u32))?;
        for (i, a) in args.iter().enumerate() {
            self.put(g + G_ARGS + i as u32, *a)?;
        }
        if shoen.is_none() {
            self.counted()?;
        }
        if status == READY {
            self.rq = g;
        }
        Ok(g)
    }

    pub fn gstatus(&self, status: u32, shoen: Option<u32>) -> W {
        let sh = shoen.unwrap_or(self.shoen);
        w(INT, (if sh != 0 { (sh - self.load) << 2 } else { 0 }) | status)
    }

    pub fn counted(&mut self) -> R<()> {
        if self.shoen != 0 {
            let a = self.shoen + SH_COUNT;
            let v = self.get(a).v.wrapping_add(1);
            // Python ints: the count never passes 32 bits in practice
            self.put(a, w(INT, v))?;
        }
        Ok(())
    }

    pub fn report(&mut self, sh: u32, code: Option<u32>, car: Option<W>) -> R<()> {
        if self.multi {
            return self.pe_report(sh, code, car);
        }
        self.report_base(sh, code, car)
    }

    pub fn report_base(&mut self, sh: u32, code: Option<u32>, car: Option<W>) -> R<()> {
        let c = self.alloc(2)?;
        self.put(c, match car {
            None => w(INT, code.unwrap()),
            Some(x) => x,
        })?;
        self.put(c + 1, w(UNDF, 0))?;
        let tail = self.deref(self.get(sh + SH_REPORT));
        if !Self::unbound(tail) {
            return unimpl(format!("the report stream of a shoen is bound to {}", tail.repr()));
        }
        self.unify(tail, w(LIST, c))?;
        self.put(sh + SH_REPORT, w(REF, c + 1))
    }

    pub fn report3(&mut self, sh: u32, code: u32, h: u64, lo: u64) -> R<()> {
        let v = self.alloc(3)?;
        self.put(v, w(INT, code))?;
        self.put(v + 1, w(INT, (h & M32) as u32))?;
        self.put(v + 2, w(INT, (lo & M32) as u32))?;
        self.report(sh, None, Some(w(VECT0 + 6, v)))
    }

    pub fn remove(&mut self, sh: u32) -> R<()> {
        let left = self.rsc_left(sh).max(0);
        self.report3(sh, REPORT_RETURN_RESOURCE, (left >> 32) as u64, left as u64)?;
        let tail = self.deref(self.get(sh + SH_REPORT));
        if !Self::unbound(tail) {
            return unimpl(format!("the report stream of a shoen is bound to {}", tail.repr()));
        }
        self.unify(tail, NIL)?;
        self.put(sh + SH_STATUS, w(INT, REMOVED))
    }

    pub fn end_reduction(&mut self) -> R<()> {
        if self.multi && self.chain != 0 && self.shoen != 0 {
            let c = self.chain as i64;
            self.pm().tally += c;
        }
        if self.chain != 0 {
            let d = 2 * self.chain as i128;
            let mut sh = self.shoen;
            while sh != 0 {
                let mut v = (self.get(sh + SH_RSC_HI).v as u64) << 32 | self.get(sh + SH_RSC_LO).v as u64;
                let mut s = v as i64 as i128;
                s -= d;
                if !(-(1i128 << 63) <= s && s < 1i128 << 63) {
                    return unimpl(format!("the resource left of a shoen past 64 bits: {}", s));
                }
                v = s as i64 as u64;
                self.put(sh + SH_RSC_HI, w(INT, (v >> 32) as u32))?;
                self.put(sh + SH_RSC_LO, w(INT, v as u32))?;
                sh = self.get(sh + SH_PARENT).v;
            }
        }
        self.ended(self.shoen, self.chain)
    }

    pub fn ended(&mut self, mut sh: u32, mut red: u64) -> R<()> {
        while sh != 0 {
            red = (self.get(sh + SH_REDUCTIONS).v as u64 + red) & M32;
            self.put(sh + SH_REDUCTIONS, w(INT, red as u32))?;
            let n = self.get(sh + SH_COUNT).v.wrapping_sub(1);
            self.put(sh + SH_COUNT, w(INT, n))?;
            if n != 0 {
                break;
            }
            self.terminate(sh)?;
            sh = self.get(sh + SH_PARENT).v;
        }
        Ok(())
    }

    pub fn terminate(&mut self, sh: u32) -> R<()> {
        if self.multi {
            return self.pe_terminate(sh);
        }
        crate::prof::on_terminate(self, sh)?;
        self.terminate_base(sh)
    }

    pub fn terminate_base(&mut self, sh: u32) -> R<()> {
        self.put(sh + SH_STATUS, w(INT, TERMINATED))?;
        self.report(sh, Some(REPORT_TERMINATED), None)?;
        if self.get(sh + SH_REMOVE).v != 0 {
            self.remove(sh)?;
        }
        Ok(())
    }

    /// goal g (status st, SUSPENDED) is on the parked list of a shoen
    /// at or above its own (taken_check's park), not waiting on a
    /// variable.  Looked up only while some shoen of its chain has a
    /// parked list, so nothing is read in the usual case
    pub fn parked(&self, g: u32, st: u32) -> bool {
        if st >> 2 == 0 {
            return false;
        }
        let mut sh = self.load + (st >> 2);
        while sh != 0 {
            let mut p = self.get(sh + SH_GOAL).v;
            let mut n = 0u32;
            while p != 0 && n < 1 << 24 {
                if p == g {
                    return true;
                }
                p = self.get(p + G_LINK).v;
                n += 1;
            }
            sh = self.get(sh + SH_PARENT).v;
        }
        false
    }

    pub fn chain_of(&self, mut sh: u32) -> Vec<u32> {
        let mut out = vec![];
        while sh != 0 {
            out.push(sh);
            sh = self.get(sh + SH_PARENT).v;
        }
        out
    }

    pub fn exception(&mut self, num: u32, tag: u64, slots: Vec<Slot>) -> R<()> {
        if self.multi {
            return self.pe_exception(num, tag, slots);
        }
        let mut target = 0;
        let mut sh = self.shoen;
        while sh != 0 {
            if (self.get(sh + SH_MASK).v as u64) & tag != 0 {
                target = sh;
                break;
            }
            sh = self.get(sh + SH_PARENT).v;
        }
        if target == 0 {
            return unimpl(format!("an exception (tag {:x}) no shoen accepts", tag));
        }
        let nc = self.new_var()?;
        let na = self.new_var()?;
        let apply = self.st.stub_apply;
        self.record(READY, apply, &[nc, na], None)?;
        let ws = self.slot_words(slots)?;
        let info = self.alloc(1 + ws.len() as u32)?;
        self.put(info, w(INT, 0))?;
        for (k, c) in ws.iter().enumerate() {
            self.put(info + 1 + k as u32, *c)?;
        }
        let iwd = w(VECT0 + 2 + 2 * ws.len() as u32, info);
        let m = self.alloc(5)?;
        self.put(m, w(INT, REPORT_EXCEPTION))?;
        self.put(m + 1, w(INT, num))?;
        self.put(m + 2, iwd)?;
        self.put(m + 3, nc)?;
        self.put(m + 4, na)?;
        self.report(target, None, Some(w(VECT0 + 10, m)))
    }

    /// the slots of an exception's Info, evaluated (the callables after
    /// the goal record, as pimm.py)
    pub fn slot_words(&mut self, slots: Vec<Slot>) -> R<Vec<W>> {
        let mut ws = vec![];
        for s in slots {
            ws.push(match s {
                Slot::W(x) => x,
                Slot::RegsVector(x) => {
                    let v = self.alloc(x)?;
                    for i in 0..x {
                        let r = self.reg[i as usize];
                        self.put(v + i, r)?;
                    }
                    w(VECT0 + 2 * x, v)
                }
            });
        }
        Ok(ws)
    }

    /// Machine::builtin's half of a built-in exception (row 4, OURS
    /// plumbing for the firmware's report): ArgV is the operands in the
    /// instruction's register order, an input as the dereferenced word,
    /// an output as a fresh variable the output register gets too
    /// (builtin_exception); Pos from BltPos, an operand position 1-origin
    /// (excpt_tbl.kl1 42-43 "Pos is 1 origin").  BltPos::Of(x) is the
    /// first input holding x; if none does (x came from inside an
    /// argument, a vector's element), the first input (INFERENCE).
    /// Returns the output words.  With no shoen running (the IPL's own
    /// code) it stays the refusal it was.
    pub fn blt_raise(&mut self, num: u32, pos: BltPos, text: String, operands: &[u32], dirs: &[u8],
                     vals: &[W]) -> R<Vec<W>> {
        if self.shoen == 0 {
            return unimpl(text);
        }
        let pc = match self.pc {
            Some(p) => p,
            None => return unimpl(text),
        };
        let mut argv = vec![];
        let mut k = 0;
        let mut found = None;
        let mut first_in = None;
        for (idx, (r, d)) in operands.iter().zip(dirs.iter()).enumerate() {
            if *d == b'i' {
                let x = vals[k];
                k += 1;
                if first_in.is_none() {
                    first_in = Some(idx as u32 + 1);
                }
                if let BltPos::Of(bad) = pos {
                    if found.is_none() && x == bad {
                        found = Some(idx as u32 + 1);
                    }
                }
                argv.push(Some(x));
            } else if *d == b'o' {
                argv.push(None);
            } else {
                argv.push(Some(self.reg[*r as usize]));
            }
        }
        let p = match pos {
            BltPos::At(p) => Some(p),
            BltPos::Of(_) => Some(found.or(first_in).unwrap_or(1)),
            BltPos::No => None,
        };
        self.blt_count += 1;
        self.builtin_exception(num, p, pc, &argv)
    }

    /// the Mod and Offs slots of a built-in exception at pc: the module
    /// holding it and the offset (builtin_site); for a built-in resumed
    /// from its stub (asm/pimm_stubs.py, the stand-in for the firmware's
    /// D-code), Mod is DCODE_MODULE, a module word in area 0 (value not
    /// negative), which PIMOS takes for D-code: excpt_tbl.kl1
    /// get_builtin_name/5 names the built-in `unknown` (495-503),
    /// modutil.kl1 get_predicate_info/6 names the caller
    /// firm::'D-Code' (495-501).  Offs: the stub cell, 1-origin (OURS)
    pub fn blt_site(&self, pc: u32, num: u32) -> R<(u32, u32)> {
        if self.st.image_cells <= pc && (pc as usize) < self.st.code.len() {
            return Ok((DCODE_MODULE, pc - self.st.image_cells + 1));
        }
        let (a, m) = self.builtin_site(pc, num)?;
        Ok((m, a.wrapping_sub(m)))
    }

    pub fn builtin_exception(&mut self, num: u32, pos: Option<u32>, pc: u32, argv: &[Option<W>]) -> R<Vec<W>> {
        let (m, offs) = self.blt_site(pc, num)?;
        let mut outs = vec![];
        let mut words = vec![];
        for x in argv {
            let x = match x {
                None => {
                    let v = self.new_var()?;
                    outs.push(v);
                    v
                }
                Some(x) => *x,
            };
            words.push(x);
        }
        let av = self.alloc(words.len() as u32)?;
        for (k, x) in words.iter().enumerate() {
            self.put(av + k as u32, *x)?;
        }
        let mut slots = vec![];
        if let Some(p) = pos {
            slots.push(Slot::W(w(INT, p)));
        }
        slots.extend([Slot::W(w(MOD, m)), Slot::W(w(INT, offs)),
                      Slot::W(w(VECT0 + 2 * words.len() as u32, av))]);
        self.exception(num, 1u64 << (16 + num), slots)?;
        Ok(outs)
    }

    /// an external call to a module or predicate that is not there
    /// raises exception 7 (instr.rs `external`, row 23): Info {Mod,
    /// Offs, {First, ArgV}}, the Pe added by `exception`
    pub fn undefined_call(&mut self, pc: u32, first: &[W], arity: u32, args: Option<&[W]>) -> R<()> {
        let (md, offs) = self.blt_site(pc, EXC_UNDEFINED)?;
        let av: Vec<W> = match args {
            Some(a) => a.to_vec(),
            None => self.reg[..arity as usize].to_vec(),
        };
        let f = self.alloc(first.len() as u32)?;
        for (k, x) in first.iter().enumerate() {
            self.put(f + k as u32, *x)?;
        }
        let argv = if av.is_empty() { w(VECT0, self.alloc(1)?) } else { self.dl_vector(&av)? };
        let pair = self.alloc(2)?;
        self.put(pair, w(VECT0 + 2 * first.len() as u32, f))?;
        self.put(pair + 1, argv)?;
        self.exception(EXC_UNDEFINED, 1u64 << (16 + EXC_UNDEFINED),
                       vec![Slot::W(w(MOD, md)), Slot::W(w(INT, offs)), Slot::W(w(VECT0 + 4, pair))])
    }

    pub fn builtin_site(&self, pc: u32, num: u32) -> R<(u32, u32)> {
        let a = self.load.wrapping_add(pc);
        if self.st.image_cells <= pc && (pc as usize) < self.st.code.len() {
            return unimpl(format!("built-in exception {} from a stub (D-code), not modelled", num));
        }
        let mut h = a;
        while self.get0(h).t != PREDH && h as i64 > a as i64 - 0x100000 {
            h -= 1;
        }
        let m = h.wrapping_sub(self.get0(h).v & 0xffffff);
        if self.get0(h).t != PREDH || self.get0(m).t != CDESC {
            return unimpl(format!("built-in exception {}: no module before {:x}", num, a));
        }
        Ok((a, m))
    }

    pub fn rsc_left(&self, sh: u32) -> i64 {
        let v = (self.get(sh + SH_RSC_HI).v as u64) << 32 | self.get(sh + SH_RSC_LO).v as u64;
        v as i64
    }

    pub fn set_rsc_left(&mut self, sh: u32, v: i128) -> R<()> {
        if !(-(1i128 << 63) <= v && v < 1i128 << 63) {
            return unimpl(format!("the resource left of a shoen past 64 bits: {}", v));
        }
        let v = v as i64 as u64;
        self.put(sh + SH_RSC_HI, w(INT, (v >> 32) as u32))?;
        self.put(sh + SH_RSC_LO, w(INT, v as u32))
    }

    pub fn taken_check(&mut self, g: u32) -> R<Taken> {
        let mut park = 0;
        let mut near = 0;
        for sh in self.chain_of(self.shoen) {
            let st = self.get(sh + SH_STATUS).v;
            if st == TERMINATED || st == REMOVED {
                return Ok(Taken::Aborted);
            }
            if park == 0 {
                let left = self.rsc_left(sh);
                if st == STOPPED || (st == DORMANT && self.prio.is_some()) || left <= 0 {
                    park = sh;
                } else if near == 0 && left < RSC_NEAR {
                    near = sh;
                }
            }
        }
        if park == 0 {
            // pimm.py near_report: near the limit (TR-556), reported once
            if near != 0 && self.get(near + SH_RSC_FLAGS).v & RSC_REPORT_DISALLOWED == 0 {
                let f = self.get(near + SH_RSC_FLAGS).v | RSC_REPORT_DISALLOWED;
                self.put(near + SH_RSC_FLAGS, w(INT, f))?;
                self.report(near, Some(REPORT_RESOURCE_LOW), None)?;
            }
            return Ok(Taken::Run);
        }
        let pst = self.get(park + SH_STATUS).v;
        if pst != STOPPED && !(pst == DORMANT && self.prio.is_some())
            && self.get(park + SH_RSC_FLAGS).v & RSC_REPORT_DISALLOWED == 0
        {
            let f = self.get(park + SH_RSC_FLAGS).v | RSC_REPORT_DISALLOWED;
            self.put(park + SH_RSC_FLAGS, w(INT, f))?;
            self.report(park, Some(REPORT_RESOURCE_LOW), None)?;
        }
        let st = self.get(g + G_STATUS).v;
        self.put(g + G_STATUS, w(INT, st & !3 | SUSPENDED))?;
        let pg = self.get(park + SH_GOAL);
        self.put(g + G_LINK, pg)?;
        self.put(park + SH_GOAL, w(INT, g))?;
        self.nsusp += 1;
        Ok(Taken::Park)
    }

    pub fn hook(&mut self, g: u32, var: u32) -> R<()> {
        if self.multi {
            return self.pe_hook(g, var);
        }
        self.hook_base(g, var)
    }

    pub fn hook_base(&mut self, g: u32, var: u32) -> R<()> {
        let old = self.get(var);
        if old.t == MGHOK {
            // pimm.py hook (2026-12-27), HELD-SOURCE VPIM f_WaitMGHOK
            let c = self.alloc(1)?;
            self.put(c, old)?;
            self.put(var, w(UNDF, 0))?;
            self.merger_wait(w(REF | 1, var), w(REF, c))?;
        }
        let old = self.get(var);
        let s = self.alloc(S_SIZE)?;
        self.put(s + S_NEXT, w(INT, if old.k() == HOOK { old.v } else { 0 }))?;
        self.put(s + S_GOAL, w(INT, g))?;
        self.put(var, w(HOOK, s))
    }

    pub fn spawn(&mut self, pc: u32, args: &[W]) -> R<()> {
        for (i, a) in args.iter().enumerate() {
            self.set_argv(i as u32 + 1, *a);
        }
        let a: Vec<W> = self.argv[1..args.len() + 1].to_vec();
        self.record(READY, pc, &a, None)?;
        Ok(())
    }

    /// Machine.run: until the ready queue is empty; Suspend if goals
    /// are left suspended
    pub fn run(&mut self, limit: u64) -> R<u64> {
        let before = self.steps;
        while self.goal_switch(before + limit)? {}
        self.shoen = 0;
        self.ev(|| "Q".into());
        if self.nsusp != 0 {
            return Err(Exc::Suspend(format!("{} goals still suspended", self.nsusp)));
        }
        Ok(self.steps - before)
    }

    pub fn goal_switch(&mut self, limit: u64) -> R<bool> {
        if self.multi {
            return self.pe_goal_switch(limit);
        }
        self.goal_switch_base(limit)
    }

    pub fn goal_switch_base(&mut self, limit: u64) -> R<bool> {
        if self.gc_request {
            self.gc_request = false;
            crate::gc::collect(self)?;
        }
        if self.heap_alert_var.is_some() && self.heap_alert_due() {
            self.fire_heap_alert()?;
        }
        if self.alarm_var.is_some() && self.alarm_due() {
            self.fire_alarm()?;
        }
        let g = self.pick()?;
        if g == 0 {
            self.rotate = false;
            return Ok(false);
        }
        self.load_run()?;
        let load = self.load;
        self.ev(|| format!("G {}", g - load));
        let st = self.get(g + G_STATUS).v;
        self.shoen = if st >> 2 != 0 { self.load + (st >> 2) } else { 0 };
        self.put(g + G_STATUS, w(INT, st & !3 | TAKEN))?;
        let code = self.get(g + G_CODE).v.wrapping_sub(self.load);
        let n = self.get(g + G_ARGN).v;
        for i in 0..n {
            let a = self.get(g + G_ARGS + i);
            self.set_reg(i, a);
        }
        self.trace = None;
        self.spy = None;
        if self.shoen != 0 {
            match self.taken_check(g)? {
                Taken::Run => {}
                Taken::Aborted => {
                    self.ev(|| "E aborted".into());
                    return Ok(true);
                }
                Taken::Park => {
                    self.ev(|| "E park".into());
                    return Ok(true);
                }
            }
        }
        // a goal of apply_tracing's or apply_spying's stub (trace.rs)
        let code = self.trace_enter(code)?;
        if self.prof.is_some() {
            crate::prof::enter(self, code);
        }
        self.chain = 0;
        self.slit_at = if self.multi { self.budget_at_take() } else { u64::MAX };
        self.reduce(code, limit)?;
        self.end_reduction()?;
        Ok(true)
    }

    pub fn pick(&mut self) -> R<u32> {
        if self.prio.is_some() {
            return self.pick_prio();
        }
        if self.mwh != 0 {
            self.put(self.mwt + G_LINK, w(INT, self.mq))?;
            self.mq = self.mwh;
            self.mwh = 0;
            self.mwt = 0;
        }
        let g;
        if self.mq != 0 {
            g = self.mq;
            self.mq = self.get(g + G_LINK).v;
        } else {
            g = self.rq;
            if g != 0 {
                self.rq = self.get(g + G_LINK).v;
            }
        }
        Ok(g)
    }

    /// Machine.opname, as a name index: the image's names by
    /// kbndis.Image.dis, the stubs' by optab, the heap's by im.key
    #[inline(always)]
    pub fn decode(&self, pc: u32, t: u32, v: u32) -> R<i32> {
        let region = if pc < self.st.image_cells {
            0
        } else if (pc as usize) < self.st.code.len() {
            1
        } else {
            2
        };
        let idx = ((t - 0x22) << 16 | (v >> 24) << 8 | (v >> 16) & 255) as usize;
        let d = self.st.dec[region][idx];
        if d >= 0 {
            return Ok(d);
        }
        if d == D_FN_MISSING {
            let b = self.st.base[region][idx];
            return unimpl(format!("{} function {} at {}", self.st.names[b as usize], (v >> 16) & 255, pc));
        }
        Err(Exc::Fatal(format!("no name for the instruction {:02x}{:08x} at {}", t, v, pc)))
    }

    pub fn reduce(&mut self, pc: u32, limit: u64) -> R<()> {
        match self.reduce_loop(pc, limit) {
            Err(Exc::Fail { text, terms }) => {
                if self.shoen != 0 {
                    return unimpl("a goal failed inside a shoen");
                }
                self.ev(|| "E fail".into());
                Err(Exc::Fail { text, terms })
            }
            r => r,
        }
    }

    fn reduce_loop(&mut self, mut pc: u32, limit: u64) -> R<()> {
        self.reductions += 1;
        self.alt = None;
        self.waiting.clear();
        loop {
            self.steps += 1;
            if self.steps > limit {
                return runtime("step limit");
            }
            if self.steps & 0xffff == 0 && self.multi && interactive() {
                self.interrupt_check()?;
            }
            self.pc = Some(pc);
            let c = self.cell(pc);
            let (t, v) = (c.t, c.v);
            if t != 0x22 && t != 0x23 {
                return runtime(format!("pc {} is not an instruction: {:02x}:{:08x}", pc, t, v));
            }
            let name = self.decode(pc, t, v)?;
            // the I line: Console counts it, stopping at the budget
            self.instructions += 1;
            if self.tr.is_some() {
                let s = format!("I {} {:02x}{:08x}", pc, t, v);
                self.line(&s);
            }
            if self.instructions > self.budget {
                return Err(Exc::Budget(format!("budget of {} instructions spent", self.budget)));
            }
            if self.trace.is_some() || self.spy.is_some() {
                let nm = self.st.names[name as usize].clone();
                let step = if self.trace.is_some() {
                    self.trace_step(&nm, pc, (v >> 16) & 255, (v >> 8) & 255, v & 0xffff)?
                } else {
                    self.spy_step(&nm, pc, (v >> 16) & 255, v & 0xffff)?
                };
                if let Some(nx) = step {
                    match nx {
                        Next::Done => return Ok(()),
                        Next::Inc => pc += 1,
                        Next::Jump(p) => pc = p,
                    }
                    continue;
                }
            }
            let h = match self.st.handlers[name as usize] {
                Some(h) => h,
                None => return unimpl(format!("{} at {}", self.st.names[name as usize], pc)),
            };
            let nxt = match h(self, pc, (v >> 16) & 255, (v >> 8) & 255, v & 255, v & 0xffff) {
                Ok(n) => n,
                Err(Exc::Fail { text, terms }) => {
                    let nm = &self.st.names[name as usize];
                    if !(self.shoen != 0 && terms.is_some() && UNIFY_GOES_ON.contains(&nm.as_str())) {
                        return Err(Exc::Fail { text, terms });
                    }
                    let (a, b) = terms.unwrap();
                    self.exception(EXC_UNIFICATION_FAILURE, 1u64 << (16 + EXC_UNIFICATION_FAILURE),
                                   vec![Slot::W(a), Slot::W(b)])?;
                    self.ev(|| "E unify fail".into());
                    Next::Inc
                }
                Err(e) => return Err(e),
            };
            match nxt {
                Next::Done => return Ok(()),
                Next::Inc => pc += 1,
                Next::Jump(p) => pc = p,
            }
        }
    }

    /// interactive(): the look every 65,536 instructions (OURS)
    pub fn interrupt_check(&mut self) -> R<()> {
        use std::sync::atomic::Ordering::SeqCst;
        crate::threads::alive(self);
        if self.pe_no() == 0 {
            if ATTENTION.swap(false, SeqCst) {
                self.scsi_poll()?;
                self.rotate = true;
            }
            if self.console_typed()? {
                self.rotate = true;
            }
        }
        if self.mwh != 0 || self.mq != 0 || crate::threads::has_mail(self) || PAUSE.load(SeqCst) {
            self.slit = true;
        }
        Ok(())
    }

    /// execute to `target` with `slit` set: the goal enqueued (READY,
    /// its arguments the registers) and this reduction ended, as an
    /// enqueue then a proceed (interactive(), OURS)
    pub fn yield_goal(&mut self, target: u32) -> R<Next> {
        self.slit = false;
        let h = self.get(self.load.wrapping_add(target).wrapping_sub(2));
        if h.t != PREDH {
            return Ok(Next::Jump(target));
        }
        let n = (h.v >> 24) as usize;
        let args: Vec<W> = self.reg[..n].to_vec();
        let rq0 = self.rq;
        let g = self.record(READY, target, &args, None)?;
        // with PIM/m's priorities (sched.rs) the goals PIMOS woke for the
        // key outrank the user's and run first, and the goal goes back to
        // the head of its own entry as VPIM's f_ForceReschedule puts it:
        // the rotation stands in only under `no_prio`
        if rq0 != 0 && self.rotate && self.prio.is_none() {
            // to the tail of the ready queue (at most 100,000 goals
            // down), so the goals PIMOS's woken goals made ready run
            // before it again
            self.rq = rq0;
            let mut t = rq0;
            for _ in 0..100_000 {
                let nx = self.get(t + G_LINK).v;
                if nx == 0 {
                    break;
                }
                t = nx;
            }
            let after = self.get(t + G_LINK);
            self.put(g + G_LINK, after)?;
            self.put(t + G_LINK, w(INT, g))?;
        }
        self.yields += 1;
        self.ev(|| "E yield".into());
        Ok(Next::Done)
    }

    pub fn guard_fail(&self) -> R<Next> {
        match self.alt {
            None => runtime("guard failed with no alternative"),
            Some(a) => Ok(Next::Jump(a)),
        }
    }

    pub fn suspend_goal(&mut self, pc: u32, arity: u32, c16: u32) -> R<Next> {
        if self.trace.is_some() || self.spy.is_some() {
            return self.trace_suspend(rel(pc + 2, sx16(c16)), arity);
        }
        if self.deadlocks && self.dl_goal_suspend(pc, arity, c16)? {
            return Ok(Next::Done);
        }
        self.goal_waits += 1;
        self.nsusp += 1;
        if self.prof.is_some() {
            crate::prof::count(self, rel(pc + 2, sx16(c16)), true);
        }
        let args: Vec<W> = self.reg[..arity as usize].to_vec();
        let g = self.record(SUSPENDED, rel(pc + 2, sx16(c16)), &args, None)?;
        let waiting = std::mem::take(&mut self.waiting);
        for var in &waiting {
            self.hook(g, *var)?;
        }
        if self.deadlocks {
            let mut first = waiting.first().copied();
            if let Some(f) = first {
                if waiting.iter().any(|x| *x != f) {
                    first = None;
                }
            }
            if let Some(f) = first {
                self.dl_tables();
                self.dl_alone.as_mut().unwrap().insert(g, f);
            }
        }
        self.waiting = waiting;
        self.ev(|| "E susp".into());
        Ok(Next::Done)
    }

    /// a value, or None after noting the variable
    #[inline(always)]
    pub fn g_word(&mut self, r: u32) -> Option<W> {
        let x = self.deref(self.reg[r as usize]);
        if Self::unbound(x) {
            self.waiting.push(x.v);
            return None;
        }
        Some(x)
    }

    #[inline(always)]
    pub fn g_int(&mut self, r: u32) -> Option<i64> {
        match self.g_word(r) {
            Some(x) if x.k() == INT => Some(signed(x.v)),
            _ => None,
        }
    }

    // ---- body built-ins -----------------------------------------------
    /// Machine.builtin.  f gets the dereferenced inputs and returns the
    /// output words; elements (a vector argument's unbound elements)
    /// as pimm.py's `elements`
    pub fn builtin(&mut self, name: &str, operands: &[u32], nowait: &[usize],
                   elements: Option<fn(&mut Machine, &[W]) -> R<Vec<u32>>>,
                   f: impl FnOnce(&mut Machine, &[W]) -> R<Vec<W>>) -> R<()> {
        let stub = self.stub(name)?.clone();
        let dirs = &stub.dirs;
        let mut ins = vec![];
        let mut outs = vec![];
        for (r, d) in operands.iter().zip(dirs.iter()) {
            if *d == b'i' {
                ins.push(*r);
            } else if *d == b'o' {
                outs.push(*r);
            }
        }
        if self.trace.is_some() {
            return self.trace_builtin(operands, dirs);
        }
        if self.spy.is_some() && matches!(name, "apply_tracing" | "apply_spying" | "create_shoen" | "create_profiling_shoen") {
            return self.spy_builtin(operands);
        }
        let vals: Vec<W> = ins.iter().map(|r| self.deref(self.reg[*r as usize])).collect();
        let mut wait: Vec<u32> = vals.iter().enumerate()
            .filter(|(k, x)| Self::unbound(**x) && !nowait.contains(k)).map(|(_, x)| x.v).collect();
        if wait.is_empty() {
            if let Some(el) = elements {
                wait = el(self, &vals)?;
                if !wait.is_empty() && !matches!(name, "string_operation" | "scsi_command" | "processor_profile") {
                    self.alone(&format!("{} waiting on a vector element", name))?;
                }
            }
        }
        if wait.is_empty() {
            let res = match f(self, &vals) {
                Err(Exc::Blt { num, pos, text }) => self.blt_raise(num, pos, text, operands, dirs, &vals)?,
                r => r?,
            };
            for (r, x) in outs.iter().zip(res.iter()) {
                self.set_reg(*r, *x);
            }
            return Ok(());
        }
        if self.deadlocks && elements.is_none() && self.dl_builtin(operands, dirs, &vals, wait[0])? {
            return Ok(());
        }
        self.builtin_waits += 1;
        self.nsusp += 1;
        let pc_ = self.prio.is_some() as u32;
        let g = self.alloc(G_ARGS + operands.len() as u32 + pc_)?;
        if pc_ != 0 {
            let p = self.new_prio();
            self.put(g + G_ARGS + operands.len() as u32, w(crate::sched::PRIO_CELL, p))?;
        }
        self.put(g + G_LINK, w(INT, 0))?;
        let gs = self.gstatus(SUSPENDED, None);
        self.put(g + G_STATUS, gs)?;
        self.put(g + G_CODE, w(INT, self.load + stub.addr))?;
        self.put(g + G_ARGN, w(INT, operands.len() as u32))?;
        for (k, (r, d)) in operands.iter().zip(dirs.iter()).enumerate() {
            if *d == b'i' {
                let x = self.reg[*r as usize];
                self.put(g + G_ARGS + k as u32, x)?;
            } else {
                let var = self.new_var()?;
                self.put(g + G_ARGS + k as u32, var)?;
                self.set_reg(*r, var);
            }
        }
        self.counted()?;
        if self.deadlocks {
            // row 15: a batch-GC candidate, reported as a built-in at its
            // site ({Type,Mod,Offs,ArgV}, PIMOS kernel/builtin/
            // excpt_tbl.kl1 60, 252-258: the Listener prints Builtin>
            // and Caller>, e-listener.tex 1526-1530)
            self.susp_known.push(g);
            if let Some(pc) = self.pc {
                if let Ok((a, m)) = self.builtin_site(pc, EXC_DEADLOCK) {
                    self.blt_sites.insert(g, (m, a - m));
                }
            }
        }
        self.hook(g, wait[0])
    }

    // ---- deadlock detection -------------------------------------------
    pub fn dl_tables(&mut self) {
        if self.dl_void.is_none() {
            self.dl_void = Some(HashSet::new());
            self.dl_alone = Some(HashMap::new());
        }
    }

    pub fn dl_void_add(&mut self, x: W) {
        if self.deadlocks {
            self.dl_tables();
            self.dl_void.as_mut().unwrap().insert(x.v);
        }
    }

    fn dl_shoen(&self, g: u32) -> u32 {
        let st = self.get(g + G_STATUS).v;
        if st >> 2 != 0 {
            self.load + (st >> 2)
        } else {
            0
        }
    }

    fn dl_accepts(&self, sh: u32, num: u32) -> bool {
        let tag = 1u64 << (16 + num);
        self.chain_of(sh).iter().any(|s| self.get(s + SH_MASK).v as u64 & tag != 0)
    }

    pub fn dl_vector(&mut self, words: &[W]) -> R<W> {
        if words.is_empty() {
            return Ok(w(VECT0, 0));
        }
        // more than six: a long vector (vnew; examds's check_uni2/8, whose
        // report had the tag 0x20, 2026-12-27)
        let (v, a) = self.vnew(words.len() as u32)?;
        for (k, x) in words.iter().enumerate() {
            self.put(a + k as u32, *x)?;
        }
        Ok(w(v.k(), v.v))
    }

    fn dl_held_once(&self, args: &[W], var: u32) -> bool {
        let mut n = 0;
        let mut off = false;
        for a in args {
            if a.k() == REF {
                let d = self.deref(*a);
                if Self::unbound(d) && d.v == var {
                    n += 1;
                    off = d.t & 1 == 0;
                }
            }
        }
        n == 1 && off
    }

    fn dl_args(&self, g: u32) -> Vec<W> {
        let n = self.get(g + G_ARGN).v;
        (0..n).map(|i| self.get(g + G_ARGS + i)).collect()
    }

    fn dl_waiter(&mut self, var: u32) -> u32 {
        let mut live = HashSet::new();
        let mut s = self.get(var).v;
        while s != 0 {
            let g = self.get(s + S_GOAL).v;
            if self.get(g + G_STATUS).v & 3 == SUSPENDED {
                live.insert(g);
            }
            s = self.get(s + S_NEXT).v;
        }
        if live.len() != 1 {
            return 0;
        }
        let g = *live.iter().next().unwrap();
        let code = self.get(g + G_CODE).v.wrapping_sub(self.load);
        self.dl_tables();
        let alone = self.dl_alone.as_ref().unwrap().get(&g).copied();
        if alone != Some(var)
            || (self.st.image_cells <= code && (code as usize) < self.st.code.len())
            || !(self.get(g + G_ARGN).v <= 6)
            || !self.dl_held_once(&self.dl_args(g), var)
        {
            return 0;
        }
        g
    }

    /// ('void', cell) | ('hook', cell, G) | ('merger', cell, R)
    fn dl_kind(&mut self, x: W) -> Option<(u8, u32, u32)> {
        if !Self::unbound(x) || x.t & 1 != 0 {
            return None;
        }
        let c = self.get(x.v);
        if c.t == UNDF {
            self.dl_tables();
            return if self.dl_void.as_ref().unwrap().contains(&x.v) { Some((b'v', x.v, 0)) } else { None };
        }
        if c.k() == HOOK {
            let g = self.dl_waiter(x.v);
            return if g != 0 { Some((b'h', x.v, g)) } else { None };
        }
        if c.t == MGHOK {
            return Some((b'm', x.v, c.v));
        }
        None
    }

    fn dl_code(&self, g: u32) -> W {
        w(COD, self.get(g + G_CODE).v)
    }

    fn dl_here(&mut self) -> R<W> {
        let pc = match self.pc {
            None => return Ok(w(VECT0, 0)),
            Some(p) => p,
        };
        let a = self.load.wrapping_add(pc);
        let mut h = a;
        while self.get0(h).t != PREDH && h as i64 > a as i64 - 0x100000 {
            h -= 1;
        }
        if self.get0(h).t != PREDH {
            return Ok(w(VECT0, 0));
        }
        self.dl_vector(&[w(COD, h + 2)])
    }

    fn dl_merger_site(&self, rec: u32) -> Vec<W> {
        vec![self.get(rec + 3), self.get(rec + 4)]
    }

    fn dl_new_input(&mut self, rec: u32) -> R<W> {
        let c = self.alloc(1)?;
        self.put(c, w(MGHOK, rec))?;
        self.dl_vector(&[w(REF, c)])
    }

    fn dl_raise(&mut self, sh: u32, num: u32, typ: u32, slots: Vec<W>) -> R<()> {
        let saved = self.shoen;
        self.shoen = sh;
        let mut s = vec![Slot::W(w(INT, typ))];
        s.extend(slots.into_iter().map(Slot::W));
        let r = self.exception(num, 1u64 << (16 + num), s);
        self.shoen = saved;
        r?;
        self.event(&format!("E deadlock {} {}", num, typ));
        Ok(())
    }

    fn dl_end(&mut self, g: u32) -> R<()> {
        let st = self.get(g + G_STATUS).v;
        self.put(g + G_STATUS, w(INT, st & !3 | TAKEN))?;
        self.nsusp -= 1;
        self.dl_tables();
        self.dl_alone.as_mut().unwrap().remove(&g);
        let sh = self.dl_shoen(g);
        self.ended(sh, 0)
    }

    /// Row 15: the deadlocked goals the batch collector found (gc.rs
    /// lost_goals), reported as VPIM's f_ReportMaximalGoals_Sub does
    /// (HELD-SOURCE, functions/f_gc_in_cluster.psl.c 765-816): each
    /// maximal goal raises exception 11 (deadlock) with type 0
    /// (_DEADLOCK_NORMAL_GOAL_BY_GC, f_reduce_exception_handler.psl.c
    /// 2294) and Info {Type, PredInfo, ArgV}, no collector
    /// (f_PerpetualSuspensionException_Sub, 237-336: the 4-element
    /// vector), and ends: the foster parent's child count drops and the
    /// record is reclaimed.  A goal whose shoen chain does not take the
    /// deadlock exception stays suspended (OURS, as dl_suspend).
    pub fn report_lost(&mut self) -> R<()> {
        let lost = std::mem::take(&mut self.gc_lost);
        for g in lost {
            if self.get(g + G_STATUS).v & 3 != SUSPENDED {
                continue;
            }
            let sh = self.dl_shoen(g);
            if sh == 0 || !self.dl_accepts(sh, EXC_DEADLOCK) {
                continue;
            }
            // a stub's goal with no built-in's site (a merger input's
            // unifier, instr.rs merger_wait): no predicate PIMOS could
            // name (its handler asks code/3 of the word), so it stays
            // suspended, not reported (OURS)
            let code = self.get(g + G_CODE).v.wrapping_sub(self.load);
            if self.st.image_cells <= code && (code as usize) < self.st.code.len() && !self.blt_sites.contains_key(&g) {
                continue;
            }
            let a = self.dl_args(g);
            let av = self.dl_vector(&a)?;
            let slots = match self.blt_sites.remove(&g) {
                Some((m, off)) => vec![w(MOD, m), w(INT, off), av],
                None => vec![self.dl_code(g), av],
            };
            self.dl_raise(sh, EXC_DEADLOCK, 0, slots)?;
            self.dl_end(g)?;
        }
        // a merger (f_MergerPerpetualSuspensionException_Sub, 387-470):
        // exception 12 (merger_deadlock), type 0, Info {Type, Mod, Offs,
        // Inputs} (PIMOS's kernel/builtin/excpt_tbl.kl1 63, 287-292),
        // Inputs a vector of as many new inputs as the merger's count
        // (VPIM allocates one MGHOK per lost input); the merger stays,
        // so a substitute goal can bind the new inputs (e-listener.tex
        // 1533-1547)
        let mlost = std::mem::take(&mut self.gc_lost_mergers);
        for rec in mlost {
            let msh = self.get(rec + 2).v;
            let n = self.get(rec + 1).v;
            if msh == 0 || n == 0 || !self.dl_accepts(msh, EXC_MERGER_DEADLOCK) {
                continue;
            }
            let mut ins = vec![];
            for _ in 0..n.min(4096) {
                let c = self.alloc(1)?;
                self.put(c, w(MGHOK, rec))?;
                ins.push(w(REF, c));
            }
            let iv = self.dl_vector(&ins)?;
            let mut s = self.dl_merger_site(rec);
            s.push(iv);
            self.dl_raise(msh, EXC_MERGER_DEADLOCK, 0, s)?;
        }
        Ok(())
    }

    /// me: the reporting slots maker (pimm.py's me(collector)), mine:
    /// its collector words
    fn dl_suspend(&mut self, me: &mut dyn FnMut(&mut Machine, Option<W>) -> R<Vec<W>>,
                  var: u32, mine: &mut dyn FnMut(&mut Machine) -> R<W>) -> R<bool> {
        let k = match self.dl_kind(w(REF, var)) {
            None => return Ok(false),
            Some(k) => k,
        };
        let sh = self.shoen;
        if k.0 == b'v' {
            if self.dl_off.contains(&13) || !self.dl_accepts(sh, EXC_DEADLOCK) {
                return Ok(false);
            }
            let s = me(self, None)?;
            self.dl_raise(sh, EXC_DEADLOCK, 13, s)?;
            return Ok(true);
        }
        if k.0 == b'h' {
            let g = k.2;
            let gsh = self.dl_shoen(g);
            if self.dl_off.contains(&11) || !(self.dl_accepts(sh, EXC_DEADLOCK) && self.dl_accepts(gsh, EXC_DEADLOCK)) {
                return Ok(false);
            }
            let c = self.dl_code(g);
            let cv = self.dl_vector(&[c])?;
            let s = me(self, Some(cv))?;
            self.dl_raise(sh, EXC_DEADLOCK, 11, s)?;
            let a = self.dl_args(g);
            let av = self.dl_vector(&a)?;
            let mn = mine(self)?;
            self.dl_raise(gsh, EXC_DEADLOCK, 11, vec![c, av, mn])?;
            self.dl_end(g)?;
            return Ok(true);
        }
        let rec = k.2;
        let msh = self.get(rec + 2).v;
        if self.dl_off.contains(&11) || !(self.dl_accepts(msh, EXC_MERGER_DEADLOCK) && self.dl_accepts(sh, EXC_DEADLOCK)) {
            return Ok(false);
        }
        let mut s = self.dl_merger_site(rec);
        s.push(w(VECT0, 0));
        let mn = mine(self)?;
        s.push(mn);
        self.dl_raise(msh, EXC_MERGER_DEADLOCK, 11, s)?;
        let ms = self.dl_merger_site(rec);
        let msv = self.dl_vector(&ms)?;
        let s2 = me(self, Some(msv))?;
        self.dl_raise(sh, EXC_DEADLOCK, 11, s2)?;
        Ok(true)
    }

    fn dl_goal_suspend(&mut self, pc: u32, arity: u32, c16: u32) -> R<bool> {
        let mut vs: Vec<u32> = self.waiting.clone();
        vs.sort();
        vs.dedup();
        if vs.len() != 1 || arity > 6 {
            return Ok(false);
        }
        let var = vs[0];
        let args: Vec<W> = self.reg[..arity as usize].to_vec();
        if !self.dl_held_once(&args, var) {
            return Ok(false);
        }
        let code = w(COD, self.load.wrapping_add(rel(pc + 2, sx16(c16))));
        let args2 = args.clone();
        let mut me = move |m: &mut Machine, collector: Option<W>| -> R<Vec<W>> {
            let av = m.dl_vector(&args2)?;
            let mut words = vec![code, av];
            if let Some(c) = collector {
                words.push(c);
            }
            Ok(words)
        };
        let mut mine = move |m: &mut Machine| m.dl_vector(&[code]);
        self.dl_suspend(&mut me, var, &mut mine)
    }

    fn dl_builtin(&mut self, operands: &[u32], dirs: &[u8], vals: &[W], var: u32) -> R<bool> {
        let pc = match self.pc {
            None => return Ok(false),
            Some(p) => p,
        };
        if (self.st.image_cells <= pc && (pc as usize) < self.st.code.len()) || operands.len() > 6 {
            return Ok(false);
        }
        let hits: Vec<W> = vals.iter().filter(|x| Self::unbound(**x) && x.v == var).copied().collect();
        if hits.len() != 1 || hits[0].t & 1 != 0 {
            return Ok(false);
        }
        let (a, m) = self.builtin_site(pc, EXC_DEADLOCK)?;
        let site = vec![w(MOD, m), w(INT, a - m)];
        let ops = operands.to_vec();
        let dirs = dirs.to_vec();
        let site2 = site.clone();
        let mut me = move |mm: &mut Machine, collector: Option<W>| -> R<Vec<W>> {
            let mut words = vec![];
            for (r, d) in ops.iter().zip(dirs.iter()) {
                if *d == b'i' {
                    words.push(mm.reg[*r as usize]);
                } else {
                    let v = mm.new_var()?;
                    mm.set_reg(*r, v);
                    words.push(v);
                }
            }
            let mut out = site2.clone();
            out.push(mm.dl_vector(&words)?);
            if let Some(c) = collector {
                out.push(c);
            }
            Ok(out)
        };
        let mut mine = move |mm: &mut Machine| mm.dl_vector(&site);
        self.dl_suspend(&mut me, var, &mut mine)
    }

    fn dl_unify(&mut self, a: W, b: W) -> R<bool> {
        let ka = self.dl_kind(a);
        let kb = self.dl_kind(b);
        let (ka, kb) = match (ka, kb) {
            (Some(x), Some(y)) => (x, y),
            _ => return Ok(false),
        };
        let mut kinds = [ka.0, kb.0];
        kinds.sort();
        let pick = |c: u8| if ka.0 == c { ka } else { kb };
        match kinds {
            [b'h', b'v'] => {
                let g = pick(b'h').2;
                let gsh = self.dl_shoen(g);
                if self.dl_off.contains(&14) || !self.dl_accepts(gsh, EXC_DEADLOCK) {
                    return Ok(false);
                }
                let c = self.dl_code(g);
                let a = self.dl_args(g);
                let av = self.dl_vector(&a)?;
                let here = self.dl_here()?;
                self.dl_raise(gsh, EXC_DEADLOCK, 14, vec![c, av, here])?;
                self.dl_end(g)?;
                Ok(true)
            }
            [b'h', b'h'] => {
                let (g1, g2) = (ka.2, kb.2);
                let (s1, s2) = (self.dl_shoen(g1), self.dl_shoen(g2));
                if g1 == g2 || self.dl_off.contains(&12)
                    || !(self.dl_accepts(s1, EXC_DEADLOCK) && self.dl_accepts(s2, EXC_DEADLOCK)) {
                    return Ok(false);
                }
                let c1 = self.dl_code(g1);
                let a1 = self.dl_args(g1);
                let av1 = self.dl_vector(&a1)?;
                let c2 = self.dl_code(g2);
                let cv2 = self.dl_vector(&[c2])?;
                self.dl_raise(s1, EXC_DEADLOCK, 12, vec![c1, av1, cv2])?;
                let c2 = self.dl_code(g2);
                let a2 = self.dl_args(g2);
                let av2 = self.dl_vector(&a2)?;
                let c1 = self.dl_code(g1);
                let cv1 = self.dl_vector(&[c1])?;
                self.dl_raise(s2, EXC_DEADLOCK, 12, vec![c2, av2, cv1])?;
                self.dl_end(g1)?;
                self.dl_end(g2)?;
                Ok(true)
            }
            [b'h', b'm'] => {
                let g = pick(b'h').2;
                let rec = pick(b'm').2;
                let gsh = self.dl_shoen(g);
                let msh = self.get(rec + 2).v;
                if self.dl_off.contains(&12)
                    || !(self.dl_accepts(gsh, EXC_DEADLOCK) && self.dl_accepts(msh, EXC_MERGER_DEADLOCK)) {
                    return Ok(false);
                }
                let mut s = self.dl_merger_site(rec);
                s.push(w(VECT0, 0));
                let c = self.dl_code(g);
                s.push(self.dl_vector(&[c])?);
                self.dl_raise(msh, EXC_MERGER_DEADLOCK, 12, s)?;
                let c = self.dl_code(g);
                let a = self.dl_args(g);
                let av = self.dl_vector(&a)?;
                let ms = self.dl_merger_site(rec);
                let msv = self.dl_vector(&ms)?;
                self.dl_raise(gsh, EXC_DEADLOCK, 12, vec![c, av, msv])?;
                self.dl_end(g)?;
                Ok(true)
            }
            [b'm', b'v'] => {
                let rec = pick(b'm').2;
                let msh = self.get(rec + 2).v;
                if self.dl_off.contains(&14) || !self.dl_accepts(msh, EXC_MERGER_DEADLOCK) {
                    return Ok(false);
                }
                let mut s = self.dl_merger_site(rec);
                s.push(self.dl_new_input(rec)?);
                s.push(self.dl_here()?);
                self.dl_raise(msh, EXC_MERGER_DEADLOCK, 14, s)?;
                Ok(true)
            }
            [b'm', b'm'] => {
                let (r1, r2) = (ka.2, kb.2);
                let (s1, s2) = (self.get(r1 + 2).v, self.get(r2 + 2).v);
                if r1 == r2 || self.dl_off.contains(&12)
                    || !(self.dl_accepts(s1, EXC_MERGER_DEADLOCK) && self.dl_accepts(s2, EXC_MERGER_DEADLOCK)) {
                    return Ok(false);
                }
                let mut s = self.dl_merger_site(r1);
                s.push(self.dl_new_input(r1)?);
                let m2 = self.dl_merger_site(r2);
                s.push(self.dl_vector(&m2)?);
                self.dl_raise(s1, EXC_MERGER_DEADLOCK, 12, s)?;
                let mut s = self.dl_merger_site(r2);
                s.push(self.dl_new_input(r2)?);
                let m1 = self.dl_merger_site(r1);
                s.push(self.dl_vector(&m1)?);
                self.dl_raise(s2, EXC_MERGER_DEADLOCK, 12, s)?;
                Ok(true)
            }
            _ => Ok(false),
        }
    }

    pub fn dl_collect(&mut self, x: W) -> R<()> {
        if !Self::unbound(x) || x.t & 1 != 0 {
            return Ok(());
        }
        let c = self.get(x.v);
        if c.t == UNDF {
            self.dl_tables();
            let void = self.dl_void.as_mut().unwrap();
            if !void.remove(&x.v) {
                void.insert(x.v);
            }
            return Ok(());
        }
        let k = self.dl_kind(x);
        let k = match k {
            None => return Ok(()),
            Some(k) => k,
        };
        if self.dl_off.contains(&10) {
            return Ok(());
        }
        if k.0 == b'h' {
            let g = k.2;
            let gsh = self.dl_shoen(g);
            if self.dl_accepts(gsh, EXC_DEADLOCK) {
                let c = self.dl_code(g);
                let a = self.dl_args(g);
                let av = self.dl_vector(&a)?;
                let here = self.dl_here()?;
                self.dl_raise(gsh, EXC_DEADLOCK, 10, vec![c, av, here])?;
                self.dl_end(g)?;
            }
        } else if k.0 == b'm' {
            let rec = k.2;
            let msh = self.get(rec + 2).v;
            if self.dl_accepts(msh, EXC_MERGER_DEADLOCK) {
                let mut s = self.dl_merger_site(rec);
                s.push(self.dl_new_input(rec)?);
                s.push(self.dl_here()?);
                self.dl_raise(msh, EXC_MERGER_DEADLOCK, 10, s)?;
            }
        }
        Ok(())
    }

    pub fn alone(&self, what: &str) -> R<()> {
        if !self.ahead {
            return unimpl(format!("{}: on the reference model alone (Machine.ahead)", what));
        }
        Ok(())
    }

    pub fn unbound_elements(&mut self, v: W) -> R<Vec<u32>> {
        let mut out = vec![];
        let n = self.vsize(v).unwrap_or(0);
        for i in 0..n {
            let b = self.vbase(v);
            let t = self.taken(b + i, false, false)?;
            let c = self.deref(t);
            if Self::unbound(c) {
                out.push(c.v);
            }
        }
        Ok(out)
    }

    pub fn need_int(&self, x: W) -> R<i64> {
        if x.k() != INT {
            return blt_exc(EXC_ILLEGAL_INPUT, BltPos::Of(x), format!("built-in exception: not an integer: {}", x.repr()));
        }
        Ok(signed(x.v))
    }

    pub fn need_string(&self, x: W) -> R<(u32, Vec<u32>)> {
        if x.k() != STRG {
            return blt_exc(EXC_ILLEGAL_INPUT, BltPos::Of(x), format!("built-in exception: not a string: {}", x.repr()));
        }
        self.string(x)
    }

    // ---- the clock ------------------------------------------------------
    pub fn timer(&self) -> u64 {
        // the wall clock, under demo.py --shell (src/clock.rs, row 11)
        if let Some(t) = crate::clock::wall_ticks() {
            return t & 0xffff_ffff_ffff;
        }
        // Python's floor division: steps 0 gives -1 & M48
        (((self.steps as i128 - 1).div_euclid(INSTRUCTIONS_PER_TICK as i128) + self.tick_skip as i128)
            & 0xffff_ffff_ffff) as u64
    }

    pub fn reached(t: u32, now: u32) -> bool {
        now.wrapping_sub(t) < 1 << 31
    }

    pub fn alarm_due(&self) -> bool {
        self.alarm_var.is_some() && Self::reached(self.alarm_time.unwrap(), (self.timer() & M32) as u32)
    }

    pub fn alarm_bind(&mut self, value: W) -> R<()> {
        let v = self.deref(self.alarm_var.unwrap());
        self.alarm_var = None;
        self.alarm_time = None;
        if !Self::unbound(v) {
            return unimpl(format!("the Wakeup of set_timer is bound to {}", v.repr()));
        }
        self.unify(v, value)
    }

    pub fn fire_alarm(&mut self) -> R<()> {
        let t = (self.timer() & M32) as u32;
        self.alarm_bind(w(INT, t))
    }

    pub fn alarm_skip(&mut self) {
        let now = (self.timer() & M32) as u32;
        if crate::clock::epoch().is_some() {
            // the wall clock is not moved: wait for the alarm (row 11)
            let t = self.alarm_time.unwrap();
            if !Self::reached(t, now) {
                crate::clock::alarm_wait(t.wrapping_sub(now));
            }
            return;
        }
        self.tick_skip += self.alarm_time.unwrap().wrapping_sub(now) as u64;
    }

    pub fn heap_size(&self) -> (u64, u64) {
        (((self.size - HEAP) / 2) as u64, (self.hp - self.heap_lo.unwrap_or(self.load + HEAP)) as u64)
    }

    pub fn heap_alert_due(&self) -> bool {
        self.heap_alert_var.is_some() && self.heap_size().1 as i64 > self.heap_alert_size.unwrap()
    }

    pub fn heap_alert_bind(&mut self, value: W) -> R<()> {
        let v = self.deref(self.heap_alert_var.unwrap());
        self.heap_alert_var = None;
        self.heap_alert_size = None;
        if !Self::unbound(v) {
            return unimpl(format!("the Alarm of set_heap_alert is bound to {}", v.repr()));
        }
        self.unify(v, value)
    }

    pub fn fire_heap_alert(&mut self) -> R<()> {
        let u = self.heap_size().1;
        self.heap_alert_bind(w(INT, u as u32))
    }

    // ---- the SCSI device ----------------------------------------------
    /// a line typed while goals still run (a background job): the FEP
    /// gives it to the getl it holds, as it does at quiescence, and the
    /// waiting SCSI commands are polled (OURS)
    pub fn console_typed(&mut self) -> R<bool> {
        use std::sync::atomic::Ordering::SeqCst;
        if CONSOLE.compare_exchange(CONSOLE_TYPED, CONSOLE_BUSY, SeqCst, SeqCst).is_err() {
            return Ok(false);
        }
        self.dev.idle()?;
        self.scsi_poll()?;
        Ok(true)
    }

    pub fn scsi_poll(&mut self) -> R<u32> {
        let mut n = 0;
        let cmds: Vec<ScsiCmd> = self.scsi_waiting.clone();
        for (idx0, c) in cmds.iter().enumerate() {
            let got = self.scsi_do(c)?;
            if let Some(got) = got {
                // remove this command (the list may have grown; it is
                // found at its place less those removed before it)
                let idx = idx0 - n as usize;
                self.scsi_waiting.remove(idx);
                for (var, x) in c.outs.iter().zip(got.iter()) {
                    self.unify(*var, *x)?;
                }
                n += 1;
            }
        }
        Ok(n)
    }

    pub fn scsi_do(&mut self, c: &ScsiCmd) -> R<Option<Vec<W>>> {
        let out: Vec<u8> = c.buf[..c.length as usize].iter().map(|x| *x as u8).collect();
        if self.tr.is_some() {
            let cdb: Vec<u8> = c.cdb.iter().map(|x| *x as u8).collect();
            let s = format!("B {} {} {} {} {}{}", c.unit, c.lun, crate::device::hex(&cdb), c.dir, c.length,
                            if c.dir == 1 && !out.is_empty() { format!(" {}", crate::device::hex(&out)) } else { String::new() });
            self.line(&s);
        }
        let ticks = self.timer();
        let cdb: Vec<u8> = c.cdb.iter().map(|x| *x as u8).collect();
        let got = self.dev.command(c.unit, c.lun, &cdb, c.length, c.dir, &out, ticks)?;
        let (result, data) = match got {
            None => return Ok(None),
            Some(g) => g,
        };
        let mut word = c.word;
        if !data.is_empty() {
            if data.len() as i64 > c.length {
                return runtime(format!("the device gave {} bytes for {}", data.len(), c.length));
            }
            let mut el: Vec<u32> = data.iter().map(|x| *x as u32).collect();
            el.extend_from_slice(&c.buf[data.len()..]);
            word = self.make_string(8, &el)?;
        }
        let n = if c.dir == 2 { data.len() as i64 } else { c.length };
        Ok(Some(vec![word, iw(INT, n), iw(INT, result & M32 as i64)]))
    }
}

/// A variable reached by a path with its MRB on is bound: PDSS
/// (emulator/unify.c active_unify_with_undef, `SetAll(undef, .., Mrbof(reg)
/// | mrb)`) and the held firmware's merger bind write the value with the MRB
/// on; pimm.py and the core write it as it is.  Then a reader that reaches
/// the variable by its one unmarked reference takes the value for its own
/// and set_vector_element changes it in place: OBSERVED, cohlex
/// (IFS No.65, psi/readme/cohlex.md), a value lost and the layout stopped.
/// PIMNATIVE_BIND_MARKS set: as PDSS.  Off by default: the traces of the
/// three models would move (an owner's decision)
pub fn bind_marks() -> bool {
    static P: std::sync::OnceLock<bool> = std::sync::OnceLock::new();
    *P.get_or_init(|| std::env::var("PIMNATIVE_BIND_MARKS").map_or(false, |x| !x.is_empty()))
}

/// The cells below the heap limit at which a collection is asked for:
/// HEAP_INSURANCE, or PIMNATIVE_HEAP_INSURANCE (OURS) for a program one
/// reduction of which makes more than that (psi/strtgysh.py: a vector of
/// 100,000).  Not the oracle's collections: never set in a lockstep
#[inline(always)]
pub fn heap_insurance() -> i64 {
    static P: std::sync::OnceLock<i64> = std::sync::OnceLock::new();
    *P.get_or_init(|| std::env::var("PIMNATIVE_HEAP_INSURANCE").ok().and_then(|x| x.parse().ok())
                   .unwrap_or(HEAP_INSURANCE as i64))
}

/// The MRB of a pointer to a vector just made: 1, as pimm.py and the core
/// (U1's declared 'mrb'; safe, but every set_vector_element of a vector
/// that has been through a goal made by `apply` copies it).  With
/// PIMNATIVE_VECTOR_MRB_OFF set, 0: the one reference there is, as
/// put_list has it from the held microcode (F1 close) and as the MRB is
/// defined.  INFERENCE for vectors; for the programs that keep a large
/// array in one (psi/strtgysh.py: 100,000 elements), which on PIM/m were
/// updated in place.  OBSERVED unsafe elsewhere: with it cohlex's
/// prepare_partitioning is reported deadlocked (the detector's HOOKo rule,
/// pimm.py "deadlock detection") where without it the run goes on.  Not
/// the oracle's order of cells: never set in a
/// lockstep or a trace comparison
pub fn new_vector_mrb() -> u32 {
    static P: std::sync::OnceLock<u32> = std::sync::OnceLock::new();
    *P.get_or_init(|| std::env::var("PIMNATIVE_VECTOR_MRB_OFF").map_or(1, |x| x.is_empty() as u32))
}
