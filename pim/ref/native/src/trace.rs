//! Trace mode: `apply_tracing(Code, ArgV, TraceId)` and the trace
//! exception (native_full_support row 7).
//!
//! HELD-SOURCE, the specification (common to Multi-PSI and VPIM, TM-1044
//! s12, docs/literature_gaps.md 2306-2313; VPIM `interpreter/
//! klb_body_blt_cont.psl.c` kblt_b_apply_tracing, `klb_control.psl.c`
//! klb_commit, klb_proceed, klb_execute): apply_tracing enqueues a goal in
//! trace mode.  A goal reduced in trace mode only commits: every body
//! operation after the commit -- a unification, a body built-in, a goal
//! enqueued or executed -- is pushed onto a list (TSGL, newest first)
//! instead of being done, and at proceed or execute the reduction ends
//! with exception 13 (trace), Info {Pe, [TraceId], SubGoalsInfoList,
//! ClauseInfo}.  The forms PIMOS reads (`kernel/builtin/excpt_tbl.kl1`
//! 316-329, 413-460): {16#"361", Code, ArgV} execute, {16#"362", {Mod,
//! Pred, Arity}, ArgV} execute_external, {16#"363", Code, ArgV} enqueue,
//! {16#"364", Prio, Code, ArgV}, {16#"365", Proc, Code, ArgV},
//! {16#"366", {Mod, Pred, Arity}, ArgV}, {OpCode, ArgV} a built-in and
//! {OpCode, {X, Y}} a unification, OpCode = (tag - 16#"20") << 8 | op
//! (builtin_id_to_name, 518-527).  ClauseInfo is clause_info's number
//! (compiled with profile on), else 0 (OURS: 3.6 objects carry none;
//! the Listener reads {Node, ID, SubG} as clause 0, man_tr.kl1 42-44).
//! A goal in trace mode that suspends stays in trace mode (s12; VPIM
//! keeps the trace environment in the goal record).
//!
//! OURS, how: a traced goal is a goal of apply_tracing's own stub
//! (asm/pimm_stubs.py, already in the table) with arguments (Code,
//! ArgV, TraceId), Code and ArgV bound.  When such a goal is taken,
//! the machine runs Code with ArgV's elements in trace mode
//! (`trace_enter`) instead of the stub.  A traced goal that suspends is
//! made the same: (its restart code, its registers as a vector, the
//! id).  With no traced goal the only cost is one compare at each goal
//! switch and one flag test at each instruction.
use crate::machine::*;
use crate::word::*;

/// exception_code#trace (pimos.vmac 345; VPIM _TRACE_EXCP 13)
pub const EXC_TRACE: u32 = 13;

#[derive(Clone, Copy, Debug)]
pub struct Trace {
    pub id: W,
    /// the subgoal list, newest first
    pub list: W,
    pub cid: u32,
}

#[derive(Clone, Copy, Debug)]
pub struct Spy {
    pub id: W,
    /// {Mod1, Pred1, Arity1, ...}
    pub scv: W,
}

impl Machine {
    /// at a goal switch: the code to run, and trace mode set when the
    /// goal is a traced goal (apply_tracing's stub, Code a code and
    /// ArgV a vector); otherwise `code` unchanged
    pub fn trace_enter(&mut self, code: u32) -> R<u32> {
        self.trace = None;
        self.spy = None;
        let spying = code == self.st.stub_apply_spying;
        if code != self.st.stub_apply_tracing && !spying {
            return Ok(code);
        }
        let c = self.deref(self.reg[0]);
        let a = self.deref(self.reg[1]);
        let n = match self.vsize(a) {
            Some(n) if c.t == COD => n,
            _ => return Ok(code),
        };
        let (id, scv) = if spying { (self.reg[3], self.reg[2]) } else { (self.reg[2], NIL) };
        let base = if n != 0 { self.vbase(a) } else { 0 };
        for i in 0..n {
            let t = self.taken(base + i, a.t & 1 == 0, false)?;
            self.set_reg(i, t);
        }
        if spying {
            self.spy = Some(Spy { id, scv });
        } else {
            self.trace = Some(Trace { id, list: NIL, cid: 0 });
        }
        Ok(c.v.wrapping_sub(self.load))
    }

    fn trace_push(&mut self, items: &[W]) -> R<()> {
        let (wd, _) = self.trace_vector(items)?;
        let cons = self.alloc(2)?;
        self.put(cons, wd)?;
        let t = self.trace.as_ref().unwrap().list;
        self.put(cons + 1, t)?;
        self.trace.as_mut().unwrap().list = w(LIST, cons);
        Ok(())
    }

    fn trace_vector(&mut self, items: &[W]) -> R<(W, u32)> {
        if items.is_empty() {
            return Ok((w(VECT0, 0), 0));
        }
        let (wd, a) = self.vnew(items.len() as u32)?;
        for (k, x) in items.iter().enumerate() {
            self.put(a + k as u32, *x)?;
        }
        Ok((w(wd.t & !1, wd.v), a))
    }

    /// a body unification: {OpCode, {X, Y}}.  HELD, the form PIMOS reads:
    /// translate_subGoalsInfoList takes any {OpCode, ArgV}, and
    /// builtin_table names Get_value .. Get_atom `unify` (excpt_tbl.kl1
    /// 452-457, 765-800), the Listener applying it as unify(A, B)
    /// (com_built.kl1 186).  TM-1044 s10 writes {KlbID, DataX, DataY}
    /// (literature_gaps.md 2306), a form PIMOS 3.6 has no clause for.
    fn trace_unify(&mut self, op: W, a: W, b: W) -> R<()> {
        let v = self.trace_vector(&[a, b])?.0;
        self.trace_push(&[op, v])
    }

    fn trace_regs(&mut self, from: &[W]) -> R<W> {
        Ok(self.trace_vector(from)?.0)
    }

    /// OpCode of the instruction at pc, as excpt_tbl.kl1's
    /// builtin_id_to_name reads it
    fn trace_opcode(&self, pc: u32) -> W {
        let c = self.cell(pc);
        w(INT, (c.t - 0x20) << 8 | c.v >> 24)
    }

    /// the end of a traced reduction: exception 13, Info {Pe, [Id],
    /// SubGoals, ClauseInfo}; the goal is not run on
    fn trace_report(&mut self) -> R<Next> {
        let tr = self.trace.take().unwrap();
        let cons = self.alloc(2)?;
        self.put(cons, tr.id)?;
        self.put(cons + 1, NIL)?;
        self.exception(EXC_TRACE, 1u64 << (16 + EXC_TRACE),
                       vec![Slot::W(w(LIST, cons)), Slot::W(tr.list), Slot::W(w(INT, tr.cid))])?;
        self.ev(|| "E trace".into());
        Ok(Next::Done)
    }

    /// {Mod, Pred, Arity} of an external call's link at pc (as
    /// instr.rs `external` reads it), or None when the link is not a
    /// module's
    fn trace_link(&mut self, pc: u32, c16: u32) -> R<Option<W>> {
        let e = self.load.wrapping_add(rel(pc + 2, sx16(c16)));
        let via = self.get(e + 1);
        let head = self.deref(via);
        let key = self.get(e + 2);
        if via.k() != REF || head.t != MOD || key.t != ATOM {
            return Ok(None);
        }
        let arity = key.v >> 24;
        let pred = w(ATOM, (key.v & 0xffffff).wrapping_sub(arity));
        Ok(Some(self.trace_vector(&[w(MOD, head.v), pred, w(INT, arity)])?.0))
    }

    /// in trace mode, before the instruction `name` at pc: Some(next)
    /// when it was recorded instead of done (or ended the reduction),
    /// None to run it as usual
    pub fn trace_step(&mut self, name: &str, pc: u32, x: u32, y: u32, c16: u32) -> R<Option<Next>> {
        let reg = |m: &Machine, i: u32| m.reg[i as usize];
        match name {
            "clause_info" => {
                let cid = self.cell(pc).v & 0xffffff;
                let t = self.trace.as_mut().unwrap();
                t.list = NIL;
                t.cid = cid;
                Ok(None)
            }
            "proceed" => Ok(Some(self.trace_report()?)),
            "execute" => {
                let target = rel(pc + 2, sx16(c16));
                let h = self.get(self.load.wrapping_add(target).wrapping_sub(2));
                if h.t != PREDH {
                    return unimpl(format!("execute in trace mode to {}: no predicate head", target));
                }
                let n = (h.v >> 24) as usize;
                let args: Vec<W> = self.reg[..n].to_vec();
                let av = self.trace_regs(&args)?;
                let op = self.trace_opcode(pc);
                self.trace_push(&[op, w(COD, self.load.wrapping_add(target)), av])?;
                self.reductions += 1;
                Ok(Some(self.trace_report()?))
            }
            "execute_external" => {
                let link = match self.trace_link(pc, c16)? {
                    Some(l) => l,
                    None => return Ok(None), // runs, and raises exception 7 (row 23)
                };
                let n = (self.get(self.load.wrapping_add(rel(pc + 2, sx16(c16))) + 2).v >> 24) as usize;
                let args: Vec<W> = self.reg[..n].to_vec();
                let av = self.trace_regs(&args)?;
                let op = self.trace_opcode(pc);
                self.trace_push(&[op, link, av])?;
                self.reductions += 1;
                Ok(Some(self.trace_report()?))
            }
            "enqueue_goal" => {
                crate::instr::spread_args(self, x, "enqueue_goal")?;
                let args: Vec<W> = self.argv[1..x as usize + 1].to_vec();
                let av = self.trace_regs(&args)?;
                let op = self.trace_opcode(pc);
                let code = w(COD, self.load.wrapping_add(rel(pc + 2, sx16(c16))));
                self.trace_push(&[op, code, av])?;
                Ok(Some(Next::Inc))
            }
            "enqueue_goal_external" => {
                crate::instr::spread_args(self, x, "enqueue_goal_external")?;
                let link = match self.trace_link(pc, c16)? {
                    Some(l) => l,
                    None => return Ok(None),
                };
                let args: Vec<W> = self.argv[1..x as usize + 1].to_vec();
                let av = self.trace_regs(&args)?;
                let op = self.trace_opcode(pc);
                self.trace_push(&[op, link, av])?;
                Ok(Some(Next::Inc))
            }
            "enqueue_goal_with_priority" | "enqueue_goal_to_processor" => {
                let n = self.cell(pc + 1).v >> 24;
                crate::instr::spread_args(self, n, name)?;
                let args: Vec<W> = self.argv[1..n as usize + 1].to_vec();
                let av = self.trace_regs(&args)?;
                let op = self.trace_opcode(pc);
                let code = w(COD, self.load.wrapping_add(rel(pc + 2, sx16(c16))));
                let p = reg(self, x);
                self.trace_push(&[op, p, code, av])?;
                Ok(Some(Next::Jump(pc + 2)))
            }
            "get_value" | "get_bound_value" => {
                let (a, b) = (reg(self, x), reg(self, y));
                let op = self.trace_opcode(pc);
                self.trace_unify(op, a, b)?;
                Ok(Some(Next::Inc))
            }
            "get_integer" => {
                let a = reg(self, x);
                let op = self.trace_opcode(pc);
                self.trace_unify(op, a, w(INT, sx16(c16) as u32))?;
                Ok(Some(Next::Inc))
            }
            "get_nil" => {
                let a = reg(self, x);
                let op = self.trace_opcode(pc);
                self.trace_unify(op, a, NIL)?;
                Ok(Some(Next::Inc))
            }
            "get_constant" => {
                let a = reg(self, x);
                let c = self.cell(pc + 1);
                let op = self.trace_opcode(pc);
                self.trace_unify(op, a, c)?;
                Ok(Some(Next::Jump(pc + 2)))
            }
            "get_atom" => {
                let v = self.cell(pc).v;
                let a = reg(self, (v >> 24) & 31);
                let op = self.trace_opcode(pc);
                self.trace_unify(op, a, w(ATOM, v & 0xffffff))?;
                Ok(Some(Next::Inc))
            }
            "current_priority" | "current_processor" | "current_node" | "get_heap_size" => {
                // body built-ins with no stub (all outputs, they never
                // wait): as trace_builtin, the outputs fresh variables
                let regs: &[u32] = match name {
                    "current_node" | "get_heap_size" => &[x, y],
                    _ => &[x, y, c16 & 255],
                };
                let mut items = vec![];
                for &r in regs {
                    let var = self.new_var()?;
                    self.set_reg(r, var);
                    items.push(var);
                }
                let av = self.trace_vector(&items)?.0;
                let op = self.trace_opcode(pc);
                self.trace_push(&[op, av])?;
                Ok(Some(Next::Inc))
            }
            _ => Ok(None),
        }
    }

    /// a body built-in in trace mode (from `builtin`): {OpCode, ArgV},
    /// ArgV the operands in the instruction's order, a fresh variable
    /// for each output (as the waiting goal's arguments are made)
    pub fn trace_builtin(&mut self, operands: &[u32], dirs: &[u8]) -> R<()> {
        let mut items = vec![];
        for (r, d) in operands.iter().zip(dirs.iter()) {
            if *d == b'o' {
                let var = self.new_var()?;
                self.set_reg(*r, var);
                items.push(var);
            } else {
                items.push(self.reg[*r as usize]);
            }
        }
        let av = self.trace_vector(&items)?.0;
        let op = self.trace_opcode(self.pc.unwrap_or(0));
        self.trace_push(&[op, av])
    }

    /// a goal in trace mode suspends: it stays traced, as a goal of
    /// apply_tracing's stub (Code its restart point, ArgV its registers)
    pub fn trace_suspend(&mut self, restart: u32, arity: u32) -> R<Next> {
        let tr = self.trace.take();
        let sp = self.spy.take();
        self.goal_waits += 1;
        self.nsusp += 1;
        let args: Vec<W> = self.reg[..arity as usize].to_vec();
        let av = self.trace_vector(&args)?.0;
        let code = w(COD, self.load.wrapping_add(restart));
        let g = match (tr, sp) {
            (Some(tr), _) => {
                let stub = self.st.stub_apply_tracing;
                self.record(SUSPENDED, stub, &[code, av, tr.id], None)?
            }
            (None, Some(sp)) => {
                let stub = self.st.stub_apply_spying;
                self.record(SUSPENDED, stub, &[code, av, sp.scv, sp.id], None)?
            }
            _ => unreachable!(),
        };
        let waiting = std::mem::take(&mut self.waiting);
        for var in &waiting {
            self.hook(g, *var)?;
        }
        self.waiting = waiting;
        self.ev(|| "E susp".into());
        Ok(Next::Done)
    }

    // ---- spy mode ---------------------------------------------------------
    //
    // HELD-SOURCE (TM-1044 s12, docs/literature_gaps.md 2313-2314; VPIM
    // functions/f_reduce_spy_handler.psl.c): a goal in spy mode reduces as
    // usual, but each goal it enqueues or executes is first matched with
    // the spied code vector {Mod, Pred, Arity, ...} (module and predicate
    // names atoms, the integer 0 for any; the arity an integer, the atom
    // 0 for any).  A match is not run: exception 13 (spy) reports it, Info
    // {Pe, SpyId, Mod, Offs, ArgV}, Mod and Offs the enqueuing
    // instruction's place and ArgV {Code, Args} ({Prio, Code, Args},
    // {Proc, Code, Args}; excpt_tbl.kl1 331-338, 470-490).  Any other goal
    // is enqueued in spy mode itself.  apply_tracing, apply_spying and
    // create_shoen in spy mode are reported, matched or not.
    // OURS, a deviation: a goal thrown to another PE (@node) leaves spy
    // mode (VPIM f_SendGoalWithSpyMode_Sub keeps it).  Plain apply is
    // not reported.  A goal in either mode that suspends skips deadlock
    // detection's dl_goal_suspend.

    /// f_CheckAcceptableSpiedCodeVect_Sub
    pub fn spy_vector_ok(&mut self, scv: W) -> bool {
        let n = match self.vsize(scv) {
            Some(n) => n,
            None => return false,
        };
        if n % 3 != 0 {
            return false;
        }
        let base = if n != 0 { self.vbase(scv) } else { 0 };
        for i in 0..n {
            let e = self.deref(self.get(base + i));
            let ok_ = if i % 3 == 2 {
                e.k() == INT || e == w(ATOM, 0)
            } else {
                e.k() == ATOM || e == w(INT, 0)
            };
            if !ok_ {
                return false;
            }
        }
        true
    }

    /// does the goal of Code match the spied code vector
    fn spy_match(&mut self, code: W) -> bool {
        let sp = self.spy.unwrap();
        let head = self.get(code.v - 2);
        let md = (code.v - 2).wrapping_sub(head.v & 0xffffff);
        let name = self.get(code.v - 4);
        if head.t != PREDH || self.get(md).t != CDESC || name.k() != ATOM {
            return false;
        }
        let mname = self.deref(self.get(md + 2));
        let arity = head.v >> 24;
        let n = self.vsize(sp.scv).unwrap_or(0);
        let base = if n != 0 { self.vbase(sp.scv) } else { 0 };
        let mut i = 0;
        while i + 3 <= n {
            let em = self.deref(self.get(base + i));
            let ep = self.deref(self.get(base + i + 1));
            let ea = self.deref(self.get(base + i + 2));
            let m_ok = em == w(INT, 0) || (em.k() == ATOM && mname.k() == ATOM && em.v == mname.v);
            let p_ok = ep == w(INT, 0) || (ep.k() == ATOM && ep.v == name.v);
            let a_ok = ea == w(ATOM, 0) || (ea.k() == INT && ea.v == arity);
            if m_ok && p_ok && a_ok {
                return true;
            }
            i += 3;
        }
        false
    }

    fn spy_report(&mut self, pc: u32, info: &[W]) -> R<()> {
        let sp = self.spy.unwrap();
        let (md, offs) = self.blt_site(pc, EXC_TRACE)?;
        let av = self.trace_vector(info)?.0;
        self.exception(EXC_TRACE, 1u64 << (16 + EXC_TRACE),
                       vec![Slot::W(sp.id), Slot::W(w(MOD, md)), Slot::W(w(INT, offs)), Slot::W(av)])?;
        self.ev(|| "E spy".into());
        Ok(())
    }

    /// a goal not spied, enqueued in spy mode
    fn spy_enqueue(&mut self, code: W, args: &[W]) -> R<()> {
        let sp = self.spy.unwrap();
        let av = self.trace_vector(args)?.0;
        let stub = self.st.stub_apply_spying;
        self.record(READY, stub, &[code, av, sp.scv, sp.id], None)?;
        Ok(())
    }

    /// in spy mode, before the instruction `name` at pc
    pub fn spy_step(&mut self, name: &str, pc: u32, x: u32, c16: u32) -> R<Option<Next>> {
        match name {
            "execute" | "execute_external" => {
                let target = if name == "execute" {
                    rel(pc + 2, sx16(c16))
                } else {
                    match self.spy_link_target(pc, c16) {
                        Some(t) => t,
                        None => return Ok(None),
                    }
                };
                let code = w(COD, self.load.wrapping_add(target));
                if !self.spy_match(code) {
                    if self.slit {
                        // the yield (Machine::yield_goal) as a goal in spy mode
                        self.slit = false;
                        let h = self.get(code.v - 2);
                        let args: Vec<W> = self.reg[..(h.v >> 24) as usize].to_vec();
                        self.spy_enqueue(code, &args)?;
                        self.reductions += 1;
                        self.yields += 1;
                        self.spy = None;
                        return Ok(Some(Next::Done));
                    }
                    return Ok(None);
                }
                let h = self.get(code.v - 2);
                let args: Vec<W> = self.reg[..(h.v >> 24) as usize].to_vec();
                let av = self.trace_vector(&args)?.0;
                self.spy_report(pc, &[code, av])?;
                self.reductions += 1;
                self.spy = None;
                Ok(Some(Next::Done))
            }
            "enqueue_goal" | "enqueue_goal_external" => {
                crate::instr::spread_args(self, x, name)?;
                let target = if name == "enqueue_goal" {
                    rel(pc + 2, sx16(c16))
                } else {
                    match self.spy_link_target(pc, c16) {
                        Some(t) => t,
                        None => return Ok(None),
                    }
                };
                let code = w(COD, self.load.wrapping_add(target));
                let args: Vec<W> = self.argv[1..x as usize + 1].to_vec();
                if self.spy_match(code) {
                    let av = self.trace_vector(&args)?.0;
                    self.spy_report(pc, &[code, av])?;
                } else {
                    self.spy_enqueue(code, &args)?;
                }
                Ok(Some(Next::Inc))
            }
            "enqueue_goal_with_priority" => {
                let n = self.cell(pc + 1).v >> 24;
                crate::instr::spread_args(self, n, name)?;
                let code = w(COD, self.load.wrapping_add(rel(pc + 2, sx16(c16))));
                let args: Vec<W> = self.argv[1..n as usize + 1].to_vec();
                if self.spy_match(code) {
                    let av = self.trace_vector(&args)?.0;
                    let p = self.reg[x as usize];
                    self.spy_report(pc, &[p, code, av])?;
                } else {
                    self.spy_enqueue(code, &args)?;
                }
                Ok(Some(Next::Jump(pc + 2)))
            }
            "enqueue_goal_to_processor" => {
                let n = self.cell(pc + 1).v >> 24;
                let code = w(COD, self.load.wrapping_add(rel(pc + 2, sx16(c16))));
                if !self.spy_match(code) {
                    // OURS: thrown as it is, out of spy mode
                    if self.multi {
                        self.ran("spy mode left at @node");
                    }
                    return Ok(None);
                }
                crate::instr::spread_args(self, n, name)?;
                let args: Vec<W> = self.argv[1..n as usize + 1].to_vec();
                let av = self.trace_vector(&args)?.0;
                let p = self.reg[x as usize];
                self.spy_report(pc, &[p, code, av])?;
                Ok(Some(Next::Jump(pc + 2)))
            }
            _ => Ok(None),
        }
    }

    /// an external call's target, or None (the call then runs as usual
    /// and raises undefined_module / undefined_predicate)
    fn spy_link_target(&mut self, pc: u32, c16: u32) -> Option<u32> {
        let e = self.load.wrapping_add(rel(pc + 2, sx16(c16)));
        let via = self.get(e + 1);
        let head = self.deref(via);
        let key = self.get(e + 2);
        if self.get(e) != w(INT, 0) || via.k() != REF || head.t != MOD || key.t != ATOM {
            return None;
        }
        crate::instr::entry(self, head.v, key).map(|t| t.wrapping_sub(self.load))
    }

    /// apply_tracing, apply_spying, create_shoen in spy mode: reported,
    /// ArgV the operands (VPIM f_ReportSpyExceptionBuiltin)
    pub fn spy_builtin(&mut self, operands: &[u32]) -> R<()> {
        let items: Vec<W> = operands.iter().map(|r| self.reg[*r as usize]).collect();
        let pc = self.pc.unwrap_or(0);
        self.spy_report(pc, &items)
    }
}
