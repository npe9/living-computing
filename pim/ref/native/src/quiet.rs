//! The threaded System's network and its quiescence detector (OURS,
//! multicore_plan.md S4).  Generic over the packet `P`, a side request
//! `Q` and its answer `A` (the module fetch), so that `cargo test` can
//! stress it with no machine (tests/quiet.rs).
//!
//! - One inbox a PE: a FIFO per sender (TR-390 3.1's FIFO per ordered
//!   pair), the side requests, one answer slot, and whether the PE is
//!   asleep.  A sender pushes under the inbox's lock and wakes the PE
//!   only if it is asleep; a PE goes to sleep only after looking at its
//!   inbox under the same lock, so a wake-up cannot fall between the
//!   look and the sleep (S1's KLIC finding was a wake-up lost there,
//!   covered by a 10 ms poll; there is no poll here: an idle PE sleeps
//!   until it is woken).
//! - Quiescence: one count, `active`, of the PEs not idle plus the
//!   messages sent and not yet received.  A send adds one before the
//!   push; a receiver takes one off after the message's handling (which
//!   adds for whatever it sent); a PE takes one off when it goes idle and
//!   adds one when it wakes.  Only the PE going idle can bring it to 0,
//!   and 0 means no PE runs and nothing is in flight: the System is
//!   quiet, every PE is woken to leave its run.
//! - Abort: an error on one PE sets `abort` and wakes everyone (inbox
//!   sleepers, the answer waiters, the barrier).
//! - A barrier that an abort breaks (std's cannot be).
//!
//! The injections (`Q_*`, pe_inject.py and tests/quiet.rs) make the
//! three faults the detector must not have.

use std::collections::VecDeque;
use std::sync::atomic::{AtomicBool, AtomicI64, AtomicU64, AtomicUsize, Ordering::SeqCst};
use std::sync::{Condvar, Mutex, MutexGuard};

/// a sender does not wake a sleeping receiver (a lost wake-up)
pub const Q_LOST_WAKE: u32 = 1 << 8;
/// `active`'s update made as a load, a yield and a store (a racy write)
pub const Q_RACY: u32 = 1 << 9;
/// PE 0 ends the run when it is idle, without waiting for the others
pub const Q_NO_WAIT: u32 = 1 << 10;

pub struct Slot<P, Q, A> {
    pub q: Vec<VecDeque<P>>,
    pub req: VecDeque<Q>,
    pub rep: Option<A>,
    pub sleeping: bool,
}

pub struct Inbox<P, Q, A> {
    pub m: Mutex<Slot<P, Q, A>>,
    pub cv: Condvar,
    /// packets waiting (a look without the lock)
    pub pending: AtomicUsize,
    /// side requests waiting
    pub reqs: AtomicUsize,
    /// the PE's progress (goal switches, messages), for the watchdog
    pub beat: AtomicU64,
}

pub enum Wake {
    Work,
    Quiet,
    Abort,
}

pub struct Net<P, Q, A> {
    pub n: usize,
    pub inbox: Vec<Inbox<P, Q, A>>,
    active: AtomicI64,
    quiet: AtomicBool,
    abort: AtomicBool,
    /// the run is to leave off, its goals and packets kept (threads.rs
    /// background): sleepers wake, each PE leaves at its goal switch
    pause: AtomicBool,
    /// PEs that have left so
    left: AtomicUsize,
    pub inject: u32,
    /// PEs asleep in idle()
    pub sleepers: AtomicUsize,
    bar: Mutex<(usize, u64)>,
    bar_cv: Condvar,
}

impl<P, Q, A> Net<P, Q, A> {
    /// n PEs, every one active
    pub fn new(n: usize, inject: u32) -> Self {
        Net {
            n,
            inbox: (0..n)
                .map(|_| Inbox {
                    m: Mutex::new(Slot { q: (0..n).map(|_| VecDeque::new()).collect(), req: VecDeque::new(), rep: None, sleeping: false }),
                    cv: Condvar::new(),
                    pending: AtomicUsize::new(0),
                    reqs: AtomicUsize::new(0),
                    beat: AtomicU64::new(0),
                })
                .collect(),
            active: AtomicI64::new(n as i64),
            quiet: AtomicBool::new(false),
            abort: AtomicBool::new(false),
            pause: AtomicBool::new(false),
            left: AtomicUsize::new(0),
            inject,
            sleepers: AtomicUsize::new(0),
            bar: Mutex::new((0, 0)),
            bar_cv: Condvar::new(),
        }
    }

    fn lock(&self, k: usize) -> MutexGuard<'_, Slot<P, Q, A>> {
        self.inbox[k].m.lock().unwrap_or_else(|e| e.into_inner())
    }

    fn add(&self, d: i64) -> i64 {
        if self.inject & Q_RACY != 0 {
            let v = self.active.load(SeqCst);
            std::thread::yield_now();
            self.active.store(v + d, SeqCst);
            v + d
        } else {
            self.active.fetch_add(d, SeqCst) + d
        }
    }

    pub fn active(&self) -> i64 {
        self.active.load(SeqCst)
    }

    pub fn is_quiet(&self) -> bool {
        self.quiet.load(SeqCst)
    }

    pub fn aborted(&self) -> bool {
        self.abort.load(SeqCst)
    }

    /// a packet from src to dst
    pub fn send(&self, src: usize, dst: usize, p: P) {
        self.add(1);
        let ib = &self.inbox[dst];
        let mut g = self.lock(dst);
        g.q[src].push_back(p);
        ib.pending.fetch_add(1, SeqCst);
        if g.sleeping && self.inject & Q_LOST_WAKE == 0 {
            ib.cv.notify_all();
        }
    }

    /// the packets waiting for k, by sender (lowest first); None if none
    pub fn take(&self, k: usize) -> Option<Vec<(usize, VecDeque<P>)>> {
        let ib = &self.inbox[k];
        if ib.pending.load(SeqCst) == 0 {
            return None;
        }
        let mut g = self.lock(k);
        let mut out = vec![];
        let mut c = 0;
        for (s, q) in g.q.iter_mut().enumerate() {
            if !q.is_empty() {
                c += q.len();
                out.push((s, std::mem::take(q)));
            }
        }
        ib.pending.fetch_sub(c, SeqCst);
        Some(out)
    }

    /// c packets handled by k (what their handling sent is counted)
    pub fn handled(&self, k: usize, c: usize) {
        if c > 0 {
            self.add(-(c as i64));
            self.inbox[k].beat.fetch_add(c as u64, SeqCst);
        }
    }

    pub fn beat(&self, k: usize, d: u64) {
        self.inbox[k].beat.fetch_add(d, SeqCst);
    }

    /// k has nothing to run: sleep until a packet or a request comes
    /// (Work: k is active again), the System is quiet, or an abort
    pub fn idle(&self, k: usize) -> Wake {
        let ib = &self.inbox[k];
        let mut g = self.lock(k);
        if ib.pending.load(SeqCst) > 0 || !g.req.is_empty() {
            return Wake::Work;
        }
        if self.inject & Q_NO_WAIT != 0 && k == 0 {
            drop(g);
            self.set_quiet();
            return Wake::Quiet;
        }
        if self.add(-1) == 0 {
            drop(g);
            self.set_quiet();
            return Wake::Quiet;
        }
        g.sleeping = true;
        self.sleepers.fetch_add(1, SeqCst);
        loop {
            if self.aborted() {
                g.sleeping = false;
                self.sleepers.fetch_sub(1, SeqCst);
                return Wake::Abort;
            }
            if self.is_quiet() {
                g.sleeping = false;
                self.sleepers.fetch_sub(1, SeqCst);
                return Wake::Quiet;
            }
            if ib.pending.load(SeqCst) > 0 || !g.req.is_empty() || self.pausing() {
                break;
            }
            g = ib.cv.wait(g).unwrap_or_else(|e| e.into_inner());
        }
        g.sleeping = false;
        self.sleepers.fetch_sub(1, SeqCst);
        drop(g);
        self.add(1);
        Wake::Work
    }

    fn wake_all(&self) {
        for (k, ib) in self.inbox.iter().enumerate() {
            let _g = self.lock(k);
            ib.cv.notify_all();
        }
        let _b = self.bar.lock().unwrap_or_else(|e| e.into_inner());
        self.bar_cv.notify_all();
    }

    fn set_quiet(&self) {
        self.quiet.store(true, SeqCst);
        self.wake_all();
    }

    pub fn set_abort(&self) {
        self.abort.store(true, SeqCst);
        self.wake_all();
    }

    /// the run is to leave off (the watcher): a PE that looks at
    /// pausing() at its goal switch, not quiet, leaves by `leave`.  It
    /// still counts in `active`, so once one has left the System cannot
    /// become quiet, and every PE leaves the same way
    pub fn set_pause(&self) {
        self.pause.store(true, SeqCst);
        self.wake_all();
    }

    pub fn pausing(&self) -> bool {
        self.pause.load(SeqCst)
    }

    /// k has left; until all have, it serves the requests that come (a
    /// PE inside an instruction may wait for a module of k's)
    pub fn leave(&self, k: usize, mut serve: impl FnMut(Q)) {
        self.left.fetch_add(1, SeqCst);
        while self.left.load(SeqCst) < self.n && !self.aborted() {
            match self.take_req(k) {
                Some(r) => serve(r),
                None => std::thread::sleep(std::time::Duration::from_micros(50)),
            }
        }
    }

    pub fn all_left(&self) -> bool {
        self.left.load(SeqCst) == self.n
    }

    /// a new run after a quiet one (by one PE, with every PE at the
    /// barrier): every PE active again (what was sent meanwhile is
    /// already counted)
    pub fn reopen(&self) {
        self.add(self.n as i64);
        self.quiet.store(false, SeqCst);
    }

    /// a packet waiting before the threads start (from the System)
    pub fn preload(&self, src: usize, dst: usize, p: P) {
        self.send(src, dst, p);
    }

    /// what is left in the inboxes (an aborted run), by (src, dst)
    pub fn drain(&self) -> Vec<(usize, usize, VecDeque<P>)> {
        let mut out = vec![];
        for d in 0..self.n {
            let mut g = self.lock(d);
            for (s, q) in g.q.iter_mut().enumerate() {
                if !q.is_empty() {
                    out.push((s, d, std::mem::take(q)));
                }
            }
            self.inbox[d].pending.store(0, SeqCst);
        }
        out
    }

    // ---- the side requests (the module fetch) ----
    pub fn request(&self, dst: usize, q: Q) {
        let ib = &self.inbox[dst];
        let mut g = self.lock(dst);
        g.req.push_back(q);
        ib.reqs.fetch_add(1, SeqCst);
        ib.cv.notify_all();
    }

    pub fn take_req(&self, k: usize) -> Option<Q> {
        let ib = &self.inbox[k];
        if ib.reqs.load(SeqCst) == 0 {
            return None;
        }
        let mut g = self.lock(k);
        let r = g.req.pop_front();
        if r.is_some() {
            ib.reqs.fetch_sub(1, SeqCst);
        }
        r
    }

    pub fn answer(&self, dst: usize, a: A) {
        let mut g = self.lock(dst);
        g.rep = Some(a);
        self.inbox[dst].cv.notify_all();
    }

    /// k waits for its answer, serving the requests that come to it
    /// meanwhile (two PEs fetching from each other); None on an abort
    pub fn wait_answer(&self, k: usize, mut serve: impl FnMut(Q)) -> Option<A> {
        let ib = &self.inbox[k];
        loop {
            let mut g = self.lock(k);
            if let Some(a) = g.rep.take() {
                return Some(a);
            }
            if let Some(r) = g.req.pop_front() {
                ib.reqs.fetch_sub(1, SeqCst);
                drop(g);
                serve(r);
                continue;
            }
            if self.aborted() {
                return None;
            }
            g.sleeping = true;
            g = ib.cv.wait(g).unwrap_or_else(|e| e.into_inner());
            g.sleeping = false;
        }
    }

    /// every PE here (false: aborted)
    pub fn barrier(&self) -> bool {
        let mut b = self.bar.lock().unwrap_or_else(|e| e.into_inner());
        let gen = b.1;
        b.0 += 1;
        if b.0 == self.n {
            b.0 = 0;
            b.1 += 1;
            self.bar_cv.notify_all();
            return !self.aborted();
        }
        while b.1 == gen {
            if self.aborted() {
                return false;
            }
            b = self.bar_cv.wait(b).unwrap_or_else(|e| e.into_inner());
        }
        !self.aborted()
    }

    /// one line for a stall report
    pub fn dump(&self) -> String {
        let mut s = format!("active {}, asleep {}/{};", self.active(), self.sleepers.load(SeqCst), self.n);
        for (k, ib) in self.inbox.iter().enumerate() {
            let g = self.lock(k);
            s.push_str(&format!(" PE {}: {} waiting, {} requests{}{};", k, ib.pending.load(SeqCst), g.req.len(),
                                if g.sleeping { ", asleep" } else { "" }, if g.rep.is_some() { ", answer" } else { "" }));
        }
        s
    }

    pub fn beats(&self) -> u64 {
        self.inbox.iter().map(|ib| ib.beat.load(SeqCst)).sum()
    }
}

/// The watchdog (on the thread that started the PEs): until `done`
/// says every PE thread has ended, a report if every PE has been
/// asleep with something still counted active for `stall` seconds (a
/// lost wake-up or a lost count), or if nothing has progressed for
/// `idle` seconds; the report aborts the run
pub fn watch<P, Q, A>(net: &Net<P, Q, A>, mut done: impl FnMut() -> bool, stall: f64, idle: f64) -> Option<String> {
    let t = std::time::Instant::now;
    let mut last = net.beats();
    let mut since = t();
    let mut asleep_since: Option<std::time::Instant> = None;
    loop {
        std::thread::sleep(std::time::Duration::from_millis(20));
        if done() {
            return None;
        }
        let b = net.beats();
        if b != last {
            last = b;
            since = t();
        }
        let all_asleep = net.sleepers.load(SeqCst) == net.n && net.active() != 0 && !net.is_quiet() && !net.aborted();
        if all_asleep {
            let s0 = *asleep_since.get_or_insert_with(t);
            if s0.elapsed().as_secs_f64() > stall {
                let msg = format!("threads: stalled, every PE asleep with the count at {} for {:.1} s (a lost wake-up or a lost count): {}",
                                  net.active(), stall, net.dump());
                net.set_abort();
                return Some(msg);
            }
        } else {
            asleep_since = None;
        }
        if since.elapsed().as_secs_f64() > idle && !net.aborted() {
            let msg = format!("threads: no progress for {:.0} s: {}", idle, net.dump());
            net.set_abort();
            return Some(msg);
        }
    }
}
