//! The collector: ref/pimm/pimm_gc.py's Collector, ported (INFERENCE/
//! OURS there; the same rules here).  Its writes are not traced; its
//! one line is `K gc LO HP TO TOP SUM`.
//!
//! On a PE (pimm_pe.py's PECollector, S3): the export table, the
//! modules, the bench's roots and the foster parents are roots
//! (`more_roots`), the import table is weak (`after_scan`), and an
//! external cell or an exported variable's cell is a word of its own.

use crate::machine::*;
use crate::word::*;

const GCHDR: u32 = 0x3c;
const GCFWD: u32 = 0x3d;
const K_GOAL: u32 = 1;
const K_SUSP: u32 = 2;
const K_SHOEN: u32 = 3;
const K_MERGER: u32 = 4;
const FNV0: u32 = 0x811c9dc5;
const FNV_PRIME: u32 = 16777619;

pub fn checksum(cells: impl Iterator<Item = W>) -> u32 {
    let mut h = FNV0;
    for c in cells {
        h = (h ^ c.t).wrapping_mul(FNV_PRIME);
        h = (h ^ c.v).wrapping_mul(FNV_PRIME);
    }
    h
}

struct Collector<'a> {
    m: &'a mut Machine,
    base: u32,
    lo: u32,
    hp: u32,
    to: u32,
    top: u32,
    to_processor: std::collections::HashMap<u32, u32>,
    pe_mode: bool,
}

#[derive(PartialEq)]
enum Where {
    Static,
    To,
    From,
}

impl<'a> Collector<'a> {
    #[inline(always)]
    fn get(&self, a: u32) -> W {
        self.m.get(a)
    }

    #[inline(always)]
    fn put(&mut self, a: u32, x: W) {
        self.m.raw_put(a, x)
    }

    fn fwd(&self, a: u32) -> Option<u32> {
        let c = self.get(a);
        if c.t == GCFWD {
            Some(c.v)
        } else {
            None
        }
    }

    fn now(&self, a: u32) -> W {
        let c = self.get(a);
        if c.t == GCFWD {
            self.get(c.v)
        } else {
            c
        }
    }

    fn where_(&self, a: u32) -> R<Where> {
        if a < self.base {
            return Ok(Where::Static);
        }
        if self.to <= a && a < self.top {
            return Ok(Where::To);
        }
        if self.lo <= a && a < self.hp {
            return Ok(Where::From);
        }
        unimpl(format!("gc: a pointer to {:x}, outside the heap [{:x}, {:x})", a, self.lo, self.hp))
    }

    fn alloc(&mut self, n: u32) -> R<u32> {
        let a = self.top;
        self.top += n;
        if self.top as u64 >= self.m.load as u64 + self.m.size as u64 || (self.to < self.lo && self.top > self.lo) {
            return unimpl("gc: the to-space is full");
        }
        Ok(a)
    }

    fn data(&mut self, a: u32, n: u32, head: u32) -> R<u32> {
        if self.where_(a)? != Where::From {
            return Ok(a);
        }
        let fw: Vec<Option<u32>> = (0..n).map(|i| self.fwd(a + i)).collect();
        if fw.iter().all(|f| f.is_some()) && (0..n as usize).all(|i| fw[i].unwrap() == fw[0].unwrap() + i as u32) {
            return Ok(fw[0].unwrap());
        }
        if fw[..head as usize].iter().any(|f| f.is_some()) {
            return unimpl(format!("gc: a descriptor at {:x} partly copied", a));
        }
        let new = self.alloc(n)?;
        for i in 0..n {
            let c = match fw[i as usize] {
                None => self.get(a + i),
                Some(f) => self.get(f),
            };
            if let Some(f) = fw[i as usize] {
                if self.var_tag(c.t) {
                    self.put(f, w(REF, new + i));
                }
            }
            self.put(new + i, c);
            self.put(a + i, w(GCFWD, new + i));
        }
        Ok(new)
    }

    fn block(&mut self, a: u32, n: u32, what: &str, header: Option<W>) -> R<u32> {
        if self.where_(a)? != Where::From {
            return Ok(a);
        }
        if let Some(f) = self.fwd(a) {
            if self.fwd(a + n - 1) != Some(f + n - 1) {
                return unimpl(format!("gc: {} at {:x} partly copied", what, a));
            }
            return Ok(f);
        }
        if let Some(h) = header {
            let p = self.alloc(1)?;
            self.put(p, h);
        }
        let new = self.alloc(n)?;
        for i in 0..n {
            let c = self.get(a + i);
            if c.t == GCFWD {
                return unimpl(format!("gc: {} at {:x} partly copied", what, a));
            }
            self.put(new + i, c);
            self.put(a + i, w(GCFWD, new + i));
        }
        Ok(new)
    }

    fn module(&mut self, a: u32) -> R<u32> {
        let c = self.now(a);
        if c.t != CDESC || (c.v >> 24) & 7 != 6 {
            return unimpl(format!("gc: no module at {:x}: {}", a, c.repr()));
        }
        self.block(a, (c.v & 0xffffff) + 1, "a module", None)
    }

    fn code(&mut self, c: u32) -> R<u32> {
        if self.where_(c)? != Where::From {
            return Ok(c);
        }
        let h = self.now(c - 2);
        if h.t != PREDH {
            return unimpl(format!("gc: code at {:x} has no predicate head", c));
        }
        let md = c - 2 - (h.v & 0xffffff);
        Ok(self.module(md)? + (c - md))
    }

    fn string(&mut self, a: u32) -> R<u32> {
        let c = self.now(a);
        if c.t != CDESC || !matches!((c.v >> 24) & 7, 0 | 3 | 4 | 5) {
            return unimpl(format!("gc: no string at {:x}: {}", a, c.repr()));
        }
        self.block(a, (c.v & 0xffffff) + 1, "a string", None)
    }

    fn long_vector(&mut self, a: u32) -> R<u32> {
        if self.where_(a)? != Where::From {
            return Ok(a);
        }
        let c = self.now(a);
        if c != w(VDESC, a + 3) && !(c.t == VDESC && self.fwd(a).is_some()) {
            return unimpl(format!("gc: no long vector at {:x}: {}", a, c.repr()));
        }
        let n = self.now(a + 1).v;
        self.data(a, 3 + n, 3)
    }

    fn goal(&mut self, g: u32) -> R<u32> {
        if self.where_(g)? != Where::From {
            return Ok(g);
        }
        if self.now(g + G_STATUS).v & 3 == TAKEN && self.fwd(g).is_none() {
            // a record already taken to run (or a reported deadlocked
            // goal, Machine::dl_end) that a hook left from a suspension
            // on two or more variables still names: only its status is
            // read again (a binding skips it, machine.rs bind), so its
            // arguments are not kept (row 15: they kept the Listener's
            // query variables, and the goals waiting on them, alive).
            // HELD-SOURCE VPIM str_gc_type.psl.c s_GCGoalRecord keeps
            // no arguments of a goal whose shoen was aborted, the same
            // short record; for a taken one, OURS
            let new = self.block(g, G_ARGS, "a goal record", Some(w(GCHDR, K_GOAL << 24 | G_ARGS)))?;
            self.put(new + G_ARGN, w(INT, 0));
            return Ok(new);
        }
        let mut n = G_ARGS + self.now(g + G_ARGN).v;
        // sched.rs: the priority cell after the arguments, moved with them
        let t = self.m.get0(g + n).t;
        if t == crate::sched::PRIO_CELL {
            n += 1;
        } else if t == crate::sched::PRIO_VAR {
            n += 2;
        }
        self.block(g, n, "a goal record", Some(w(GCHDR, K_GOAL << 24 | n)))
    }

    fn goals(&mut self, mut g: u32) -> R<u32> {
        let mut first = None;
        while g != 0 {
            let new = self.goal(g)?;
            if first.is_none() {
                first = Some(new);
            }
            g = self.get(new + G_LINK).v;
        }
        Ok(first.unwrap_or(0))
    }

    fn susp(&mut self, s: u32) -> R<u32> {
        self.block(s, 2, "a suspension record", Some(w(GCHDR, K_SUSP << 24 | 2)))
    }

    fn shoen(&mut self, sh: u32) -> R<u32> {
        if self.where_(sh)? != Where::From {
            return Ok(sh);
        }
        let was = self.fwd(sh);
        let new = self.block(sh, SH_SIZE, "a shoen record", Some(w(GCHDR, K_SHOEN << 24 | SH_SIZE)))?;
        if was.is_none() && self.get(new + SH_GOAL).v != 0 {
            let g = self.get(new + SH_GOAL).v;
            self.goals(g)?;
        }
        Ok(new)
    }

    fn merger(&mut self, r: u32) -> R<u32> {
        self.block(r, MERGER_SIZE, "a merger record", Some(w(GCHDR, K_MERGER << 24 | MERGER_SIZE)))
    }

    /// Collector.VAR_TAGS (PECollector's adds EXREF, EXVAL, EUNDF, EHOOK)
    fn var_tag(&self, t: u32) -> bool {
        let k = t & !1;
        k == UNDF || k == HOOK || k == MGHOK
            || (self.pe_mode && (k == crate::pe::EXREF || k == crate::pe::EXVAL || k == crate::pe::EUNDF || k == crate::pe::EHOOK))
    }

    fn word(&mut self, x: W) -> R<W> {
        let (t, v) = (x.t, x.v);
        if self.pe_mode {
            if crate::pe::is_ex_tag(t) || t & !1 == crate::pe::EUNDF {
                return Ok(x);
            }
            if t & !1 == crate::pe::EHOOK {
                return Ok(w(t, self.susp(v)?));
            }
        }
        let k = if t < 0x20 { t & !1 } else { t };
        if k == INT || k == ATOM || k == UNDF || k == VECT0 || t == 0x22 || t == 0x23 || t == PREDH || t == FLT
            || t == crate::sched::PRIO_CELL || t == crate::sched::PRIO_VAR {
            return Ok(x);
        }
        if k == REF {
            return Ok(w(t, self.data(v, 1, 0)?));
        }
        if k == LIST {
            return Ok(w(t, self.data(v, 2, 0)?));
        }
        if (VECT0 + 2..=VECT0 + 12).contains(&k) {
            return Ok(w(t, self.data(v, (k - VECT0) / 2, 0)?));
        }
        if k == VECT0 + 14 {
            return Ok(w(t, self.long_vector(v)?));
        }
        if k == STRG {
            return Ok(w(t, self.string(v)?));
        }
        if k == HOOK {
            return Ok(w(t, self.susp(v)?));
        }
        if t == MOD && v == DCODE_MODULE {
            return Ok(x);   // the D-code stand-in (Machine::blt_site): no cells
        }
        if t == MOD {
            return Ok(w(t, self.module(v)?));
        }
        if t == COD {
            return Ok(w(t, self.code(v)?));
        }
        if t == SHREC {
            return Ok(w(t, self.shoen(v)?));
        }
        if t == MGHOK {
            return Ok(w(t, self.merger(v)?));
        }
        unimpl(format!("gc: a word with tag {:02x}", t))
    }

    fn fix_record(&mut self, kind: u32, r: u32, n: u32) -> R<()> {
        if kind == K_GOAL {
            let st = self.get(r + G_STATUS).v;
            if st >> 2 != 0 {
                let sh = self.shoen(self.m.load + (st >> 2))?;
                self.put(r + G_STATUS, w(INT, (sh - self.m.load) << 2 | st & 3));
            }
            let code = self.get(r + G_CODE).v;
            let c = self.code(code)?;
            self.put(r + G_CODE, w(INT, c));
            for i in G_ARGS..n {
                let x = self.get(r + i);
                let y = self.word(x)?;
                self.put(r + i, y);
            }
            // (a TAKEN record copied short has no arguments: nothing to move)
            if let Some(&k) = self.to_processor.get(&code).filter(|&&k| G_ARGS + k + 1 < n) {
                let i = r + G_ARGS + k + 1;
                let x = self.get(i);
                if x.k() == INT {
                    let c = self.code(x.v)?;
                    self.put(i, w(INT, c));
                } else {
                    let b = x.v;
                    let c = self.code(self.get(b).v)?;
                    self.put(b, w(INT, c));
                }
            }
        } else if kind == K_MERGER {
            let x = self.get(r);
            let y = self.word(x)?;
            self.put(r, y);
            let fp = self.get(r + 2);
            if fp.v != 0 {
                let s = self.shoen(fp.v)?;
                self.put(r + 2, w(fp.t, s));
            }
            let x = self.get(r + 3);
            let y = self.word(x)?;
            self.put(r + 3, y);
        } else if kind == K_SUSP {
            let nx = self.get(r + S_NEXT).v;
            if nx != 0 {
                let s = self.susp(nx)?;
                self.put(r + S_NEXT, w(INT, s));
            }
            let g = self.get(r + S_GOAL).v;
            let g2 = self.goal(g)?;
            self.put(r + S_GOAL, w(INT, g2));
        } else if kind == K_SHOEN {
            let p = self.get(r + SH_PARENT).v;
            if p != 0 {
                let s = self.shoen(p)?;
                self.put(r + SH_PARENT, w(INT, s));
            }
            let x = self.get(r + SH_REPORT);
            let y = self.word(x)?;
            self.put(r + SH_REPORT, y);
            let g = self.get(r + SH_GOAL).v;
            if g != 0 {
                let g2 = self.goal(g)?;
                self.put(r + SH_GOAL, w(INT, g2));
            }
        } else {
            return unimpl(format!("gc: header kind {}", kind));
        }
        Ok(())
    }

    fn scan(&mut self) -> R<()> {
        self.scan_from(self.to)
    }

    fn scan_from(&mut self, from: u32) -> R<()> {
        let mut p = from;
        while p < self.top {
            let c = self.get(p);
            let (t, v) = (c.t, c.v);
            if t == GCHDR {
                let n = v & 0xffffff;
                self.fix_record(v >> 24, p + 1, n)?;
                p += 1 + n;
            } else if t == CDESC {
                let typ = (v >> 24) & 7;
                p += if typ == 6 { 1 } else { 1 + (v & 0xffffff) };
            } else if t == VDESC {
                self.put(p, w(t, p + 3));
                p += 3;
            } else {
                let y = self.word(c)?;
                self.put(p, y);
                p += 1;
            }
        }
        Ok(())
    }

    /// PECollector.more_roots
    fn more_roots(&mut self) -> R<()> {
        use crate::pyd::PyDict;
        let mods = self.m.p().mods.clone();
        let mut new = vec![];
        for a in &mods {
            new.push(match a {
                Some(a) if *a != 0 => Some(self.module(*a)?),
                x => *x,
            });
        }
        let mut gid = PyDict::new();
        for (g, a) in new.iter().enumerate() {
            if let Some(a) = a {
                if *a != 0 {
                    gid.insert(*a, g);
                }
            }
        }
        self.m.pm().mods = new;
        if !mods.is_empty() {
            self.m.ran("modules kept at a collection");
        }
        self.m.pm().mod_gid = gid;
        let mut es = self.m.p().exports.keys();
        es.sort();
        for e in es {
            let x = *self.m.p().exports.get(&e).unwrap();
            let y = self.word(x)?;
            self.m.pm().exports.insert(e, y);
        }
        let mut rs = self.m.p().roots.keys();
        rs.sort();
        for k in rs {
            let x = *self.m.p().roots.get(&k).unwrap();
            let y = self.word(x)?;
            self.m.pm().roots.insert(k, y);
        }
        let mut fs = self.m.p().fpi.keys();
        fs.sort();
        let old = std::mem::take(&mut self.m.pm().fpi);
        let mut fpi = PyDict::new();
        for fp in fs {
            let mut info = old.get(&fp).unwrap().clone();
            let mut q = vec![];
            for (k, c, args) in info.queued {
                let load = self.m.load;
                let c2 = self.code(load.wrapping_add(c))?.wrapping_sub(load);
                let mut a2 = vec![];
                for a in args {
                    a2.push(self.word(a)?);
                }
                q.push((k, c2, a2));
            }
            info.queued = q;
            let nf = self.shoen(fp)?;
            fpi.insert(nf, info);
        }
        let mut fps = PyDict::new();
        for (fp, info) in fpi.iter() {
            fps.insert(info.sid, *fp);
        }
        let p = self.m.pm();
        p.fpi = fpi;
        p.fps = fps;
        let homes = std::mem::take(&mut p.homes);
        for (_, h) in homes.iter() {
            let sh = p.exports.get(&h.e).unwrap().v;
            p.homes.insert(sh, h.clone());
        }
        Ok(())
    }

    /// Row 15 (batch-GC deadlock detection, OURS after HELD-SOURCE VPIM
    /// functions/f_gc_in_cluster.psl.c f_SweepOldAreaAndCopyPerpetual-
    /// SuspendGoalToNewArea, f_SiftToFindMaximalGoals_Sub,
    /// f_ReportMaximalGoals_Sub, 600-816): after the live data is copied,
    /// a goal still SUSPENDED in the old area, not copied, whose shoen
    /// the collection kept and has not ended, could be woken by nobody:
    /// it is perpetually suspended; so is a merger (MGHOK) with inputs
    /// left that was not copied (no input is reachable).  VPIM finds
    /// them by sweeping the old area; here the old area has no record
    /// headers, so the candidates are Machine.susp_known and
    /// merger_known (every record suspend_goal and merge made since the
    /// last collection, and those the last collection kept).  Each is
    /// copied (its arguments must survive for the report), then the
    /// maximal ones are sifted: a goal reachable through the hooks of a
    /// candidate's arguments (a merger's output) waits on that one and
    /// is not reported (the manual's add/divide/modulo example reports
    /// add alone, e-listener.tex 1522-1530); taken from the last down,
    /// as VPIM's sift.  The maximal ones' new addresses go to
    /// Machine.gc_lost (goals) and gc_lost_mergers, reported after the
    /// collection (Machine::report_lost).
    fn lost_goals(&mut self) -> R<()> {
        if !self.m.deadlocks {
            self.m.susp_known.clear();
            self.m.merger_known.clear();
            return Ok(());
        }
        let known = std::mem::take(&mut self.m.susp_known);
        let mut lost = vec![];
        for g in known {
            if !(self.lo <= g && g < self.hp) || self.fwd(g).is_some() {
                continue;
            }
            let st = self.get(g + G_STATUS);
            if st.t == GCFWD || st.v & 3 != SUSPENDED || st.v >> 2 == 0 {
                continue;
            }
            if self.shoen_alive(self.m.load + (st.v >> 2))? {
                lost.push(g);
            }
        }
        let mknown = std::mem::take(&mut self.m.merger_known);
        let mut mlost = vec![];
        for r in mknown {
            if !(self.lo <= r && r < self.hp) || self.fwd(r).is_some() {
                continue;
            }
            let (n, fp) = (self.get(r + 1), self.get(r + 2));
            if n.t == GCFWD || n.v == 0 || fp.v == 0 || !self.open_output(self.get(r)) {
                continue;
            }
            if self.shoen_alive(fp.v)? {
                mlost.push(r);
            }
        }
        lost.sort();
        lost.dedup();
        mlost.sort();
        mlost.dedup();
        if lost.is_empty() && mlost.is_empty() {
            return Ok(());
        }
        let start = self.top;
        let mut new = vec![];
        for g in &lost {
            new.push(self.goal(*g)?);
        }
        let mut mnew = vec![];
        for r in &mlost {
            mnew.push(self.merger(*r)?);
        }
        self.scan_from(start)?;
        let cands: std::collections::HashSet<u32> = new.iter().copied().collect();
        let mut gone: std::collections::HashSet<u32> = std::collections::HashSet::new();
        for &r in mnew.iter() {
            for x in self.reached(vec![self.get(r)], &cands) {
                gone.insert(x);
            }
        }
        for &g in new.iter().rev() {
            if gone.contains(&g) {
                continue;
            }
            let n = self.get(g + G_ARGN).v.min(256);
            let args = (0..n).map(|i| self.get(g + G_ARGS + i)).collect();
            for x in self.reached(args, &cands) {
                if x != g {
                    gone.insert(x);
                }
            }
        }
        self.m.gc_lost = new.into_iter().filter(|g| !gone.contains(g)).collect();
        self.m.gc_lost_mergers = mnew;
        Ok(())
    }

    /// a merger's output still open: an unbound variable at the end of
    /// its references (a merger whose last input closed keeps its count
    /// at 1, instr.rs merger_close_input, and its output is [])
    fn open_output(&self, mut o: W) -> bool {
        for _ in 0..1000 {
            let k = if o.t < 0x20 { o.t & !1 } else { o.t };
            if k != REF {
                break;
            }
            o = self.now(o.v);
        }
        let k = if o.t < 0x20 { o.t & !1 } else { o.t };
        k == UNDF || k == HOOK || (self.pe_mode && (crate::pe::is_ex_tag(o.t) || k == crate::pe::EUNDF || k == crate::pe::EHOOK))
    }

    /// a shoen record the collection kept (or not in the old area) and
    /// not ended
    fn shoen_alive(&self, sh: u32) -> R<bool> {
        let shn = match self.where_(sh)? {
            Where::From => match self.fwd(sh) {
                Some(n) => n,
                None => return Ok(false),
            },
            _ => sh,
        };
        let ss = self.get(shn + SH_STATUS).v;
        Ok(ss != TERMINATED && ss != REMOVED)
    }

    /// the candidate goals (new addresses) reachable from the words
    /// through hooks, transitively (lost_goals' sift)
    fn reached(&self, roots: Vec<W>, cands: &std::collections::HashSet<u32>) -> Vec<u32> {
        let mut out = vec![];
        let mut seen_goal = std::collections::HashSet::new();
        let mut seen = std::collections::HashSet::new();
        let mut stack = roots;
        loop {
            let x = match stack.pop() {
                Some(x) => x,
                None => break,
            };
            let k = if x.t < 0x20 { x.t & !1 } else { x.t };
            let cells = if k == REF {
                1
            } else if k == LIST {
                2
            } else if (VECT0 + 2..=VECT0 + 12).contains(&k) {
                (k - VECT0) / 2
            } else if k == HOOK {
                let mut s = x.v;
                while s != 0 && seen.insert(s) {
                    let h = self.get(s + S_GOAL).v;
                    if seen_goal.insert(h) {
                        if cands.contains(&h) {
                            out.push(h);
                        }
                        let n = self.get(h + G_ARGN).v.min(256);
                        for i in 0..n {
                            stack.push(self.get(h + G_ARGS + i));
                        }
                    }
                    s = self.get(s + S_NEXT).v;
                }
                0
            } else {
                0
            };
            if cells == 0 || !(self.to <= x.v && x.v < self.top) {
                continue;
            }
            for i in 0..cells {
                if seen.insert(x.v + i) {
                    stack.push(self.get(x.v + i));
                }
            }
        }
        out
    }

    /// the suspended goal records and the mergers with inputs the
    /// collection kept: the next collection's candidates (row 15)
    fn keep_known(&mut self) {
        if !self.m.deadlocks {
            return;
        }
        let mut q = self.to;
        let (mut known, mut mknown) = (vec![], vec![]);
        while q < self.top {
            let c = self.get(q);
            if c.t == GCHDR {
                if c.v >> 24 == K_GOAL && self.get(q + 1 + G_STATUS).v & 3 == SUSPENDED {
                    known.push(q + 1);
                } else if c.v >> 24 == K_MERGER && self.get(q + 2).v != 0 {
                    mknown.push(q + 1);
                }
                q += 1 + (c.v & 0xffffff);
            } else if c.t == CDESC && (c.v >> 24) & 7 != 6 {
                q += 1 + (c.v & 0xffffff);
            } else {
                q += 1;
            }
        }
        self.m.susp_known = known;
        self.m.merger_known = mknown;
        let old = std::mem::take(&mut self.m.blt_sites);
        for (g, (md, off)) in old {
            let g2 = if self.lo <= g && g < self.hp { self.fwd(g) } else { Some(g) };
            let m2 = if self.lo <= md && md < self.hp { self.fwd(md) } else { Some(md) };
            if let (Some(g2), Some(m2)) = (g2, m2) {
                if self.get(g2 + G_STATUS).v & 3 == SUSPENDED {
                    self.m.blt_sites.insert(g2, (m2, off));
                }
            }
        }
    }

    /// PECollector.after_scan
    fn after_scan(&mut self) -> R<()> {
        use crate::pyd::PyDict;
        let mut is = self.m.p().imports.keys();
        is.sort();
        for imp in is {
            let (cell, read) = {
                let e = self.m.p().imports.get(&imp).unwrap();
                (e.cell, e.read)
            };
            match self.fwd(cell) {
                Some(f) => {
                    let r = read.and_then(|r| self.fwd(r));
                    let e = self.m.pm().imports.get_mut(&imp).unwrap();
                    e.cell = f;
                    if read.is_some() {
                        e.read = r;
                    }
                }
                None => {
                    self.m.ran("import released at a collection");
                    let ent = self.m.drop_import(imp)?;
                    self.m.send_release(&ent);
                }
            }
        }
        let p = self.m.pm();
        let mut black = PyDict::new();
        for (e, _) in p.wec.iter() {
            black.insert(crate::pe::key(*p.exports.get(e).unwrap()), *e);
        }
        p.black = black;
        let (mut n, mut q) = (0i64, self.to);
        while q < self.top {
            let c = self.get(q);
            if c.t == GCHDR {
                if c.v >> 24 == K_GOAL && self.get(q + 1 + G_STATUS).v & 3 == SUSPENDED {
                    n += 1;
                }
                q += 1 + (c.v & 0xffffff);
            } else if c.t == CDESC && (c.v >> 24) & 7 != 6 {
                q += 1 + (c.v & 0xffffff);
            } else {
                q += 1;
            }
        }
        self.m.nsusp = n;
        Ok(())
    }

    fn links(&mut self) -> R<()> {
        let mut p = self.to;
        while p < self.top {
            let c = self.get(p);
            let (t, v) = (c.t, c.v);
            if t == GCHDR {
                if v >> 24 == K_GOAL {
                    let g = self.get(p + 1 + G_LINK).v;
                    if g != 0 {
                        if !(self.lo <= g && g < self.hp) {
                            return unimpl(format!("gc: a goal linked to {:x}", g));
                        }
                        let f = self.fwd(g);
                        self.put(p + 1 + G_LINK, w(INT, f.unwrap_or(0)));
                    }
                }
                p += 1 + (v & 0xffffff);
            } else if t == CDESC && (v >> 24) & 7 != 6 {
                p += 1 + (v & 0xffffff);
            } else {
                p += 1;
            }
        }
        Ok(())
    }
}

/// One collection (pimm_gc.collect): then deadlock detection's tables
/// are dropped
pub fn collect(m: &mut Machine) -> R<String> {
    m.load_gc_start()?;
    let r = run(m);
    m.load_gc_stop()?;
    m.dl_void = None;
    m.dl_alone = None;
    let line = r?;
    m.report_lost()?;
    Ok(line)
}

fn run(m: &mut Machine) -> R<String> {
    let base = m.load + HEAP;
    let lo = m.heap_lo.unwrap_or(base);
    let hp = m.hp;
    let live = hp - lo;
    let to = if live <= lo - base { base } else { hp };
    let mut tp = std::collections::HashMap::new();
    for (name, s) in m.st.stubs.iter() {
        if let Some(n) = name.strip_prefix("$to_processor") {
            tp.insert(m.load + s.addr, n.parse::<u32>().unwrap());
        }
    }
    let (rq0, mq0, mwh0, mwt0) = (m.rq, m.mq, m.mwh, m.mwt);
    let alarm0 = m.alarm_var;
    let halert0 = m.heap_alert_var;
    let prof0 = m.profile_record.clone();
    let shoen0 = m.shoen;
    let scsi0: Vec<(W, W, Vec<W>)> = m.scsi_waiting.iter().map(|c| (c.word, c.cdbw, c.outs.clone())).collect();
    let pe_mode = m.multi;
    let mut c = Collector { m, base, lo, hp, to, top: to, to_processor: tp, pe_mode };
    let rq = c.goals(rq0)?;
    let mq = c.goals(mq0)?;
    let mwh = c.goals(mwh0)?;
    let mwt = if mwt0 != 0 { c.goal(mwt0)? } else { 0 };
    // sched.rs: the ready entries other than the current one
    let heads0: Vec<u32> = c.m.prio.as_ref().map(|p| p.heads.clone()).unwrap_or_default();
    let mut heads = vec![];
    for h in heads0 {
        heads.push(if h != 0 { c.goals(h)? } else { 0 });
    }
    let alarm = match alarm0 {
        Some(a) => Some(c.word(a)?),
        None => None,
    };
    let halert = match halert0 {
        Some(a) => Some(c.word(a)?),
        None => None,
    };
    let prof = match prof0 {
        Some(p) => {
            let mut o = vec![];
            for x in p {
                o.push(c.word(x)?);
            }
            Some(o)
        }
        None => None,
    };
    let mut waiting = vec![];
    for (wd, cdbw, outs) in scsi0 {
        let a = c.word(wd)?;
        let b = c.word(cdbw)?;
        let mut o = vec![];
        for x in outs {
            o.push(c.word(x)?);
        }
        waiting.push((a, b, o));
    }
    let cur = if shoen0 != 0 { c.shoen(shoen0)? } else { 0 };
    // the profiling counts' codes (prof.rs, OURS): roots, relocated
    if let Some(mut p) = c.m.prof.take() {
        let mut ids: Vec<u32> = p.tables.keys().copied().collect();
        ids.sort();
        for id in ids {
            let t = p.tables.get_mut(&id).unwrap();
            for e in t.entries.iter_mut() {
                if let crate::prof::Key::Code(a) = e.key {
                    e.key = crate::prof::Key::Code(c.word(w(COD, a))?.v);
                }
            }
            t.rebuild_index();
        }
        c.m.prof = Some(p);
    }
    if c.pe_mode {
        c.more_roots()?;
    }
    c.scan()?;
    c.lost_goals()?;
    c.links()?;
    if c.pe_mode {
        c.after_scan()?;
    }
    c.keep_known();
    // sched.rs: the shoens' ranges follow their records (weak: a shoen
    // the collection did not keep is dropped)
    if let Some(mut p) = c.m.prio.take() {
        let old = std::mem::take(&mut p.ranges);
        for (sh, r) in old {
            match c.where_(sh)? {
                Where::From => {
                    if let Some(n) = c.fwd(sh) {
                        p.ranges.insert(n, r);
                    }
                }
                _ => {
                    p.ranges.insert(sh, r);
                }
            }
        }
        if !heads.is_empty() {
            p.heads = heads;
        }
        c.m.prio = Some(p);
    }
    let (to, top) = (c.to, c.top);
    let total = checksum((to..top).map(|a| c.m.get(a)));
    for a in lo..hp {
        c.m.mem[(a - c.m.load) as usize] = 0;
    }
    let m = c.m;
    m.rq = rq;
    m.mq = mq;
    m.mwh = mwh;
    m.mwt = mwt;
    if alarm.is_some() {
        m.alarm_var = alarm;
    }
    if halert.is_some() {
        m.heap_alert_var = halert;
    }
    if prof.is_some() {
        m.profile_record = prof;
    }
    for (cmd, (a, b, o)) in m.scsi_waiting.iter_mut().zip(waiting.into_iter()) {
        cmd.word = a;
        cmd.cdbw = b;
        cmd.outs = o;
    }
    m.shoen = cur;
    let load = m.load;
    let line = format!("K gc {} {} {} {} {:08x}", lo - load, hp - load, to - load, top - load, total);
    m.heap_lo = Some(to);
    m.hp = top;
    m.gc_count += 1;
    m.gc_lines.push(line.clone());
    m.gc_moves.push((lo, hp, to, top));
    m.ev(|| line.clone());
    if m.heap_limit != 0 && (top - to) as i64 > m.heap_limit as i64 - m.heap_insurance as i64 {
        return runtime(format!("gc: memory shortage: {} cells live, the limit {}", top - to, m.heap_limit));
    }
    Ok(line)
}
