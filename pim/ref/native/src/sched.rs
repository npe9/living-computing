//! The scheduler's PIM/m rules on a PE of a System (native_full_support
//! rows 9, 20, 21; 2026-12-23).  pimm.py and pimm_pe.py have none of
//! them (their ready queue is one LIFO, a goal is charged and checked
//! only when it is taken); a one-PE Machine (`multi` false) is untouched.
//!
//! **The slit check at each reduction (rows 21, 20).**  HELD-SOURCE:
//! VPIM (`docs/nonlocal/vpim.tar.Z`) `src/interpreter/klb_control.psl.c`
//! klb_execute / klb_execute_self: every reduction calls `f_Consume`
//! (`src/functions/f_event_handler_main.psl.c` 309-366), which takes one
//! unit off the PE's resource cache; at zero it caches more from the
//! foster parent and, if none is left, raises
//! `_RESOURCE_CACHE_EXHAUST_EVENT`.  Then `f_IfEventHappen` runs the slit
//! check (`f_SlitCheck_Sub`): external interrupts (a message packet
//! arrived), PE signals and self interrupts (a higher-priority goal, the
//! cache exhausted: `f_ForceReschedule` pushes the current goal record
//! back onto the goal stack).  The goal next taken from the stack is
//! checked against its foster parent (`f_CheckGoalExecutable`,
//! `src/functions/f_reduce_goal_queue.psl.c` 409-520): not runnable
//! (stopped, aborted, out of resource) parks it.  The arity written into
//! the record is execute's x field (klb_execute's I_ImmArity; checked on
//! the image: 450 execute and 76 execute_external sites, x = the
//! target's arity at every one).
//!
//! Here (OURS where marked):
//! - the budget: at a goal switch, the reductions the goal may make
//!   before some shoen of its chain is out, ceil(min left / 2) (each
//!   reduction costs 2 units, `end_reduction`).  OURS granularity: VPIM
//!   caches resource on the PE in units (`f_CacheFPResource`); the
//!   model's shoen record is charged at the end of the goal's run, so
//!   the budget is the record's own left at the take, exact to it;
//! - the events, under threads: a packet or a module request waiting in
//!   this PE's inbox (`src/quiet.rs` `pending`, `reqs`), VPIM's "message
//!   packet arrival" external interrupt; and a goal pushed above the
//!   current priority (row 9, below).  OURS: the packets are not handled
//!   inside the instruction, as VPIM's slit check does, but at the goal
//!   switch the forced reschedule leads to (`threads.rs` delivers before
//!   each goal switch);
//! - a collection wanted (2026-12-27): VPIM's `_PAGE_ALLOC_FAIL_EVENT`
//!   (`src/basics/bsc_slit_check.psl.c` 83) is one of the events the slit
//!   check looks at, so `machine.rs` alloc makes the budget 0 with its
//!   gc_request, and the goal switch that follows collects.  Before, a
//!   goal that went on by execute never came to one;
//! - the forced reschedule: the continuation (execute's target, its
//!   arity's registers) becomes a READY goal record of the same shoen,
//!   as `suspend_goal` makes one, and the reduction ends.  The machine's
//!   reduction counter is put back by one (the target's reduction is
//!   counted again when the record is taken); the shoen's count (chain)
//!   is unchanged, so `statistics` and the demo's reductions do not move
//!   when no slit is made.
//!
//! Injections (PE_NATIVE_INJECT, pe_native.py INJECT): `no_consume` (no
//! budget: row 21's old behaviour), `no_bell` (no inbox look: row 20
//! across PEs).

use crate::machine::*;
use crate::word::*;
use std::sync::atomic::{AtomicUsize, Ordering::Relaxed};

/// no budget: a chain is charged and checked only when taken (row 21)
pub const INJ_NO_CONSUME: u32 = 1 << 12;
/// no look at the inbox during a chain (row 20, across PEs)
pub const INJ_NO_BELL: u32 = 1 << 13;
/// a collection asked for waits for the chain's own end
pub const INJ_NO_GC_SLIT: u32 = 1 << 15;

impl Machine {
    /// the slit budget of the goal just taken to run (taken_check said
    /// Run): the chain count at which execute stops it
    pub fn budget_at_take(&self) -> u64 {
        if self.shoen == 0 || self.ctx().inject & INJ_NO_CONSUME != 0 {
            return u64::MAX;
        }
        let mut min = i64::MAX;
        let mut sh = self.shoen;
        while sh != 0 {
            min = min.min(self.rsc_left(sh));
            sh = self.get(sh + SH_PARENT).v;
        }
        if min <= 0 {
            return 1;
        }
        (min as u64 + 1) / 2
    }

    /// the inbox's bells (threads.rs sets them for its run, unless
    /// `no_bell`)
    pub fn set_bells(&mut self, pending: &AtomicUsize, reqs: &AtomicUsize) {
        if self.ctx().inject & INJ_NO_BELL != 0 {
            return;
        }
        self.bells = [pending as *const AtomicUsize as usize, reqs as *const AtomicUsize as usize];
    }

    #[inline(always)]
    fn bell(&self) -> bool {
        // the Net outlives the run's threads (threads::run holds it), and
        // the bells are cleared before it goes
        unsafe {
            (*(self.bells[0] as *const AtomicUsize)).load(Relaxed) != 0
                || (*(self.bells[1] as *const AtomicUsize)).load(Relaxed) != 0
        }
    }

    /// execute / execute_external after their counts: on to the target,
    /// or the slit check's forced reschedule
    #[inline(always)]
    pub fn consume(&mut self, arity: u32, t: u32) -> R<Next> {
        if self.slit_due() {
            return self.slit(arity, t);
        }
        Ok(Next::Jump(t))
    }

    /// the slit check's condition: the chain at its share, or a packet
    /// arrived on this PE's thread
    #[inline(always)]
    pub fn slit_due(&self) -> bool {
        self.chain >= self.slit_at || (self.bells[0] != 0 && (self.bell() || self.gc_slit()))
    }

    /// the heap past its warning line: the slit check hands over to the
    /// collection (VPIM f_event_handler_main.psl.c 273: the slit check's
    /// handler calls f_RequestLocalGC on _PAGE_ALLOC_FAIL_EVENT,
    /// HELD-SOURCE).  Before (2026-12-27), a chain that ran on past the
    /// warning was only collected at its end, and gog's unload:package
    /// (unload.kl1 unload_file/10, a string copied each reduction) ran
    /// into the limit.  Under threads only, as the bells (OURS).
    #[inline(always)]
    fn gc_slit(&self) -> bool {
        self.gc_request && self.ctx().inject & INJ_NO_GC_SLIT == 0
    }

    /// f_ForceReschedule: the continuation onto the ready queue, the
    /// reduction ended
    #[cold]
    #[inline(never)]
    pub fn slit(&mut self, arity: u32, t: u32) -> R<Next> {
        let args: Vec<W> = self.reg[..arity as usize].to_vec();
        self.record(READY, t, &args, None)?;
        self.reductions -= 1;
        self.slits += 1;
        self.ev(|| "E slit".into());
        Ok(Next::Done)
    }
}

// ---- row 9: the ready queue with priorities ---------------------------------
//
// HELD-SOURCE for the structure and its rules: VPIM
// `src/structures/str_pr_goal_stack.psl.c` (a goal stack entry per
// physical priority, each a LIFO of goal records; the dequeue takes the
// highest entry that holds goals) and `src/functions/f_reduce_goal_queue.psl.c`
// `f_PushGoalToStack` (a plain enqueue goes on the current goal's entry),
// `f_PushGoalToStackWithPriority_Sub` (another entry; above the current
// one it raises `_HIGH_PRIO_GOAL_EVENT`, and the slit check's
// `f_HigherPriorityGoal`, `f_event_self_int.psl.c`, pushes the current
// goal back so that the higher one runs next).  A woken goal goes on its
// own priority's entry (`f_reduce_susp_resume.psl.c` f_WakeUpProcess_Sub
// 1073-1075).  The PIM/m firmware's layout is the same (ref/pimf
// pimf.py prio_entry, link_entry; HELD 4d1a-4d3e): the entry is
// gseb + (priority >> gsesh) x 4, gsesh = 24 (PIMM.PARAM, ref/pu
// u3_goals PARAMS[0xb7]), so 256 entries; the current entry's goals are
// R14's chain (here `rq`), the others in the entry table (here `heads`).
// A goal's logical priority is 32 bits (the firmware's goal record cell
// 13, R12 the current one, `cpr`).
//
// The priorities themselves: a goal made by a plain enqueue takes the
// current goal's (VPIM: the goal's environment record is the current
// one); `enqueue_goal_with_priority` gives its own; a shoen's initial
// goal takes the shoen's maximum (VPIM f_CreateShoenByKind_Sub:
// f_AllocAndInitGoalRecord(.., A_MaxPrio, ..) and
// f_PushGoalToStackWithPriority_Sub, at creation, the shoen stopped by
// its control until start); a goal thrown to another PE carries its
// priority and its shoen's range in the %throw_goal packet's fields 3, 4
// and 9 (VPIM f_Put_ThrowGoal_ControlInfo_inLogicalPacket: lowest,
// highest, ..., the goal's priority).  calculate_priority_from_minimum /
// _from_current are VPIM's formulas (klb_body_blt_cont.psl.c 1137-1201,
// 1253-1320; ref/pimf structs.py, shoen.py) on the current goal's
// priority and its shoen's range.
//
// OURS:
// - where the priority is kept: one cell after the goal record's
//   arguments, tagged PRIO_CELL (0x3e, a tag no held code uses); a
//   record without it (every goal of the checkpoint, and any record
//   pimm.py or pimm_pe.py made) has the boot's top priority, TOP;
// - a shoen's range is kept in a table by the record's address (the
//   record's 11 cells are pimm.py's), moved by the collector; a shoen
//   not in it (the checkpoint's, a foster parent made from a packet
//   without a range) has the boot foster parent's range, 0 .. ffffffff
//   (pimm.py PRIO_HIGH / PRIO_LOW, held firmware 20f5-20f7);
// - a get (sysio.rs) hands the Python side one ready chain, the entries
//   from the highest down, each in its own order;
// - `enqueue_goal_with_priority` with the priority unbound: VPIM makes a
//   D-code goal that waits for it and enqueues the goal when it is bound
//   (i_Enqueue_Sub, `_SUSPEND_ENQUEUE`).  Here the goal record itself
//   waits, suspended on the variable, its priority cell PRIO_VAR (0x3a,
//   unused by held code) followed by the variable; woken, it takes the
//   variable's integer (anything else: TOP, OURS).
//
// Injection `no_prio`: none of row 9 (one LIFO, no priority cells, a
// shoen's initial goal held until start, S0's "resource_low again").

/// the tag of a goal record's priority cell (OURS)
pub const PRIO_CELL: u32 = 0x3e;
/// a goal waiting for its priority: this cell, then the variable (OURS)
pub const PRIO_VAR: u32 = 0x3a;
/// the boot foster parent's top priority (held firmware 20f5-20f7)
pub const TOP: u32 = 0xffff_ffff;
/// PIMM.PARAM gsesh: an entry is a priority's top 8 bits
pub const GSESH: u32 = 24;
/// no priorities (row 9)
pub const INJ_NO_PRIO: u32 = 1 << 14;

pub struct Prio {
    /// the current goal's logical priority (R12, cpr)
    pub cur: u32,
    /// the priority the next record takes, if not cur
    pub next: Option<u32>,
    /// the other entries' chains (the current entry's is Machine.rq)
    pub heads: Vec<u32>,
    /// which heads hold goals
    pub mask: [u64; 4],
    /// a shoen's (or foster parent's) range: (lowest, highest)
    pub ranges: std::collections::HashMap<u32, (u32, u32)>,
}

impl Prio {
    pub fn new() -> Prio {
        Prio { cur: TOP, next: None, heads: vec![0; 256], mask: [0; 4], ranges: Default::default() }
    }

    fn highest(&self) -> Option<usize> {
        for i in (0..4).rev() {
            if self.mask[i] != 0 {
                return Some(i * 64 + 63 - self.mask[i].leading_zeros() as usize);
            }
        }
        None
    }
}

#[inline(always)]
pub fn entry(p: u32) -> usize {
    (p >> GSESH) as usize
}

impl Machine {
    /// a PE's priorities on or off, at a put (sysio.rs)
    pub fn prio_setup(&mut self) {
        // off a System (pimnative run --prio) there is no PE context to ask
        if self.multi && self.ctx().inject & INJ_NO_PRIO != 0 {
            self.prio = None;
        } else if self.prio.is_none() {
            self.prio = Some(Box::new(Prio::new()));
        }
    }

    /// a goal record's priority
    pub fn gprio(&self, g: u32) -> u32 {
        let a = g + G_ARGS + self.get(g + G_ARGN).v;
        let c = self.get0(a);
        if c.t == PRIO_CELL {
            return c.v;
        }
        if c.t == PRIO_VAR {
            let x = self.deref(self.get(a + 1));
            if x.k() == INT {
                return x.v;
            }
        }
        TOP
    }

    /// the priority a record made now takes
    pub fn new_prio(&mut self) -> u32 {
        let p = self.prio.as_mut().unwrap();
        p.next.take().unwrap_or(p.cur)
    }

    /// a ready goal onto its priority's entry (ready_base, record, release)
    pub fn push_ready(&mut self, g: u32) -> R<()> {
        let e = entry(self.gprio(g));
        let p = self.prio.as_ref().unwrap();
        let ce = entry(p.cur);
        if e == ce {
            self.put(g + G_LINK, w(INT, self.rq))?;
            self.rq = g;
            return Ok(());
        }
        let h = p.heads[e];
        self.put(g + G_LINK, w(INT, h))?;
        let p = self.prio.as_mut().unwrap();
        p.heads[e] = g;
        p.mask[e >> 6] |= 1 << (e & 63);
        if e > ce {
            // _HIGH_PRIO_GOAL_EVENT: the slit check at the next execute
            self.slit_at = 0;
            self.prio_events += 1;
        }
        Ok(())
    }

    /// the dequeue: the highest entry holding goals; the goal's priority
    /// becomes the current one
    pub fn pick_prio(&mut self) -> R<u32> {
        let p = self.prio.as_mut().unwrap();
        let ce = entry(p.cur);
        if let Some(h) = p.highest() {
            if h > ce || self.rq == 0 {
                let (next, old) = (p.heads[h], p.heads[ce]);
                p.heads[h] = 0;
                p.mask[h >> 6] &= !(1 << (h & 63));
                if self.rq != 0 {
                    // the running entry's chain is put back on its entry,
                    // in front of any goals already there (an entry the
                    // current priority moved to after a flattened chain)
                    if old != 0 {
                        let mut t = self.rq;
                        while self.get(t + G_LINK).v != 0 {
                            t = self.get(t + G_LINK).v;
                        }
                        self.put(t + G_LINK, w(INT, old))?;
                    }
                    let p = self.prio.as_mut().unwrap();
                    p.heads[ce] = self.rq;
                    p.mask[ce >> 6] |= 1 << (ce & 63);
                }
                self.rq = next;
            }
        }
        let g = self.rq;
        if g != 0 {
            self.rq = self.get(g + G_LINK).v;
            let pr = self.gprio(g);
            let p = self.prio.as_mut().unwrap();
            p.cur = pr;
            // a goal of another entry here (a chain the Python side
            // flattened, sysio.rs): this entry becomes the current one
        }
        Ok(g)
    }

    /// every ready goal on one chain, the highest entry first (a get)
    pub fn flatten_ready(&mut self) -> R<()> {
        let p = match self.prio.as_mut() {
            Some(p) => p,
            None => return Ok(()),
        };
        let ce = entry(p.cur);
        let mut chains: Vec<(usize, u32)> = vec![];
        for e in 0..256 {
            if p.heads[e] != 0 {
                chains.push((e, p.heads[e]));
                p.heads[e] = 0;
            }
        }
        p.mask = [0; 4];
        if self.rq != 0 {
            chains.push((ce, self.rq));
        }
        chains.sort_by(|a, b| b.0.cmp(&a.0));
        let mut head = 0;
        for (_, c) in chains.into_iter().rev() {
            // append `head` after the chain's last record
            let mut t = c;
            while self.get(t + G_LINK).v != 0 {
                t = self.get(t + G_LINK).v;
            }
            self.put(t + G_LINK, w(INT, head))?;
            head = c;
        }
        self.rq = head;
        Ok(())
    }

    /// a shoen's (lowest, highest)
    pub fn range_of(&self, sh: u32) -> (u32, u32) {
        self.prio.as_ref().and_then(|p| p.ranges.get(&sh).copied()).unwrap_or((0, TOP))
    }

    /// calculate_priority_from_minimum(X): low + ((high - low) >> 12) * X
    pub fn prio_from_minimum(&self, x: i64) -> u32 {
        let (low, high) = self.range_of(self.shoen);
        (low as u64).wrapping_add((((high.wrapping_sub(low)) >> 12) as u64).wrapping_mul(x as u64)) as u32
    }

    /// calculate_priority_from_current(X): cur + ((high - cur) >> 12) * X
    /// for X >= 0, cur + ((cur - low) >> 12) * X for X < 0 (32 bits)
    pub fn prio_from_current(&self, x: i64) -> u32 {
        let (low, high) = self.range_of(self.shoen);
        let cur = self.prio.as_ref().unwrap().cur;
        let wp = if x >= 0 { high.wrapping_sub(cur) >> 12 } else { cur.wrapping_sub(low) >> 12 };
        (cur as i64).wrapping_add(wp as i64 * x) as u32
    }
}

impl Machine {
    /// Machine.record with the priority cell (record's other half)
    pub fn record_prio(&mut self, status: u32, code: u32, args: &[W], shoen: Option<u32>) -> R<u32> {
        let n = args.len() as u32;
        let g = self.alloc(G_ARGS + n + 1)?;
        self.put(g + G_LINK, w(INT, 0))?;
        let gs = self.gstatus(status, shoen);
        self.put(g + G_STATUS, gs)?;
        self.put(g + G_CODE, w(INT, self.load.wrapping_add(code)))?;
        self.put(g + G_ARGN, w(INT, n))?;
        for (i, a) in args.iter().enumerate() {
            self.put(g + G_ARGS + i as u32, *a)?;
        }
        let p = self.new_prio();
        self.put(g + G_ARGS + n, w(PRIO_CELL, p))?;
        if shoen.is_none() {
            self.counted()?;
        }
        if status == READY {
            self.push_ready(g)?;
        }
        Ok(g)
    }
}

impl Machine {
    /// create_shoen: the new shoen's range kept; its initial goal (the
    /// next record) at the maximum.  lo, hi: MinPrio1, MaxPrio1, or (the
    /// execute1 form, `two`) {MinPrio1, MaxPrio1} and the node pair
    pub fn shoen_created(&mut self, sh: u32, lo: W, hi: W, two: bool) -> R<()> {
        let (a, b) = if two {
            let v = self.vbase(lo);
            (self.deref(self.get(v)), self.deref(self.get(v + 1)))
        } else {
            (lo, hi)
        };
        if a.k() != INT || b.k() != INT {
            return unimpl(format!("create_shoen's priorities {} {}", a.repr(), b.repr()));
        }
        let p = self.prio.as_mut().unwrap();
        p.ranges.insert(sh, (a.v, b.v));
        p.next = Some(b.v);
        Ok(())
    }

    /// enqueue_goal_with_priority x, label, arity: the goal onto its
    /// priority's entry (VPIM i_Enqueue_Sub, i_ExecEnqueue,
    /// f_PushGoalToStackWithPriority_Sub); the priority dereferenced
    pub fn enqueue_with_priority(&mut self, pc: u32, x: u32, n: u32, c16: u32) -> R<Next> {
        let pr = self.deref(self.r(x));
        crate::instr::spread_args(self, n, "enqueue_goal_with_priority")?;
        let a: Vec<W> = self.argv[1..n as usize + 1].to_vec();
        if Machine::unbound(pr) {
            let code = rel(pc + 2, sx16(c16));
            let k = a.len() as u32;
            let g = self.alloc(G_ARGS + k + 2)?;
            self.put(g + G_LINK, w(INT, 0))?;
            let gs = self.gstatus(SUSPENDED, None);
            self.put(g + G_STATUS, gs)?;
            self.put(g + G_CODE, w(INT, self.load.wrapping_add(code)))?;
            self.put(g + G_ARGN, w(INT, k))?;
            for (i, x) in a.iter().enumerate() {
                self.put(g + G_ARGS + i as u32, *x)?;
            }
            self.put(g + G_ARGS + k, w(PRIO_VAR, 0))?;
            self.put(g + G_ARGS + k + 1, self.r(x))?;
            self.counted()?;
            self.nsusp += 1;
            self.builtin_waits += 1;
            self.hook(g, pr.v)?;
            return Ok(Next::Jump(pc + 2));
        }
        if pr.k() != INT {
            return unimpl(format!("enqueue_goal_with_priority {}, {} arguments", pr.repr(), n));
        }
        self.prio.as_mut().unwrap().next = Some(pr.v);
        self.record(READY, rel(pc + 2, sx16(c16)), &a, None)?;
        Ok(Next::Jump(pc + 2))
    }
}
