//! The profiling shoen (docs/native_full_support.md rows 8 and 22):
//! `create_profiling_shoen`, `shoen_profile` and the counts PIMOS's
//! `profiling_information` report carries.
//!
//! Sources (docs/nonlocal/*.tar.Z, held in git):
//!   - HELD (VPIM, vpim.tar.Z):
//!     src/functions/f_shoen_control.psl.c f_CreateProfilingShoen_Sub
//!       (a shoen of kind _PROFILING_SHOEN; made under a profiling shoen
//!       it is not one itself, only marked _PROFILING_PARENT, so a
//!       `profile` sent to it is rejected), f_ShoenProfile_Sub (report
//!       profiling_started and ask the foster parents, or report
//!       profiling_rejected);
//!     src/interpreter/klb_control.psl.c 186-194, 342-354 (execute:
//!       the dequeue count of the predicate executed), 482 (suspend: the
//!       suspend count), 911 (i_DequeueNewGoal_Sub: the dequeue count of
//!       a goal taken from the queue); src/functions/f_reduce_susp_resume
//!       .psl.c 127 (f_Suspend);
//!     src/structures/str_fp_profiling_shoen.psl.c (an entry is the
//!       5-vector {Code, Env, Dequeue, Suspend, Next}, the chain ends in
//!       ATOM 0; the counts are taken, and so cleared, when exported);
//!     src/functions/f_fp_profiling_shoen.psl.c (types 0 foster parent
//!       ended, 1 answer to `profile`, 2 count limit);
//!     src/functions/f_shoen_report.psl.c f_ReportShoenProfileInfo
//!       ({15, Cluster, Type, Depth, Data}), f_shoen_recv_message.psl.c
//!       f_AnswerProfileForProfilingShoen (each answer reported; the
//!       last one makes profiling_completed; a NO_FP answer, type 10, is
//!       counted and not reported), f_AnswerProfileForOrdinaryShoen
//!       (an ordinary shoen under a profiling one adds 1 to Depth and
//!       passes the data up);
//!     src/structures/str_int_cl_packet.psl.c 93-94 (message kinds 22
//!       %answer_profile, 23 %ask_profile);
//!     src/functions/f_int_cl_send_data_to_network.psl.c 1250-1254 (the
//!       throw packet's profiling flag, after the resource word: index 6
//!       of pe.rs's throw packet).
//!   - HELD (PIMOS, pimos.tar.Z): src/macro/pimos/pimos/pimos.vmac
//!     195-199 (report codes 15-18), src/kernel/builtin/shoen.kl1 81-107,
//!     135-137, 170-199, src/kernel/builtin/excpt_tbl.kl1 388-400
//!     (translate_profiling_data: {Code,_,D,S,Next}, {Mod,Offs,D,S,Next},
//!     {Opcode,_,D,S,Next}), 484-490 (get_node: Processor is the PE).
//!   - PRINTED: pimosman.tar.Z e-shoen.tex 285-345 (the messages, the
//!     data format; built-ins only reported when suspended, their
//!     Suspend_count always 0).
//!
//! OURS (the native's choices, not in the sources):
//!   - the counts live in Rust tables per PE, keyed by a number kept in
//!     the shoen's (or foster parent's) SH_RSC_FLAGS word above bit 8,
//!     with the code words relocated at each collection (gc.rs); VPIM
//!     keeps a 127-entry hash table on the heap;
//!   - a goal of an ordinary shoen nested in a profiling one is counted
//!     in the nearest profiling shoen (or flagged foster parent) of its
//!     chain on its PE, at Depth = the ordinary shoens passed; VPIM
//!     counts it in the nested shoen's own foster parent and adds the
//!     depth as the data goes up (same report).  A nested shoen's foster
//!     parents on other PEs are flagged by the throw, but only their
//!     type-0 data (at their end) reaches the profiling shoen, since a
//!     `profile` asks the profiling shoen's own foster parents only;
//!   - a goal resumed from a built-in's stub (the native's stand-in for
//!     D-code, asm/pimm_stubs.py) is reported as {Mod, Offs} with Mod the
//!     D-code module word (machine.rs blt_site, as row 4's exceptions),
//!     dequeue count only; the apply, unify-step, merger and to_processor
//!     stubs are not counted (they are not built-ins: VPIM counts the
//!     goal they make);
//!   - type-0 data is reported only when there are counts; the count
//!     limit (type 2, 16#7FFFFFFF) is not modelled (u64 counts, written
//!     as 32-bit integers).

use crate::machine::*;
use crate::word::*;
use std::collections::HashMap;

/// SH_RSC_FLAGS bits (RSC_REPORT_DISALLOWED is bit 0)
pub const RSC_PROF: u32 = 2;
/// made by create_profiling_shoen under a profiling shoen: `profile` is
/// rejected (e-shoen.tex 294, case 3)
pub const RSC_PROF_NESTED: u32 = 4;
const ID_SHIFT: u32 = 8;

/// report codes (pimos.vmac 195-199, HELD)
pub const REPORT_PROF_INFO: u32 = 15;
pub const REPORT_PROF_STARTED: u32 = 16;
pub const REPORT_PROF_REJECTED: u32 = 17;
pub const REPORT_PROF_COMPLETED: u32 = 18;
/// data types (str_fp_profiling_shoen.psl.c, HELD)
pub const TYPE_FPTERMINATE: i64 = 0;
pub const TYPE_ANSWER: i64 = 1;
pub const TYPE_NO_FP: i64 = 10;

#[derive(Clone, Copy, PartialEq, Eq, Hash, Debug)]
pub enum Key {
    /// a predicate's code (absolute address)
    Code(u32),
    /// a built-in resumed from its stub: the stub cell, 1-origin
    Dcode(u32),
}

#[derive(Clone, Debug)]
pub struct Entry {
    pub key: Key,
    pub depth: u32,
    pub deq: u64,
    pub susp: u64,
}

#[derive(Default)]
pub struct Table {
    pub entries: Vec<Entry>,
    index: HashMap<(Key, u32), usize>,
}

impl Table {
    fn bump(&mut self, key: Key, depth: u32, susp: bool) {
        let k = match self.index.get(&(key, depth)) {
            Some(k) => *k,
            None => {
                self.entries.push(Entry { key, depth, deq: 0, susp: 0 });
                self.index.insert((key, depth), self.entries.len() - 1);
                self.entries.len() - 1
            }
        };
        let e = &mut self.entries[k];
        if susp {
            e.susp += 1;
        } else {
            e.deq += 1;
        }
    }

    /// every entry, grouped by depth (first seen first), the table cleared
    pub fn take(&mut self) -> Vec<(u32, Vec<Entry>)> {
        self.index.clear();
        let mut out: Vec<(u32, Vec<Entry>)> = vec![];
        for e in std::mem::take(&mut self.entries) {
            match out.iter_mut().find(|(d, _)| *d == e.depth) {
                Some((_, v)) => v.push(e),
                None => out.push((e.depth, vec![e])),
            }
        }
        out
    }

    pub fn rebuild_index(&mut self) {
        self.index.clear();
        for (k, e) in self.entries.iter().enumerate() {
            self.index.insert((e.key, e.depth), k);
        }
    }
}

/// a PE's profiling state (Machine.prof: None until a profiling shoen
/// or a flagged foster parent is made on it)
#[derive(Default)]
pub struct Prof {
    next_id: u32,
    pub tables: HashMap<u32, Table>,
    /// a profiling shoen's `profile` still waiting for foster parents
    pub pending: HashMap<u32, u32>,
    /// the running goal's table and depth (set at each goal switch)
    pub cur: Option<(u32, u32)>,
}

pub fn prof_id(m: &Machine, sh: u32) -> Option<u32> {
    let f = m.get(sh + SH_RSC_FLAGS).v;
    if f & RSC_PROF != 0 { Some(f >> ID_SHIFT) } else { None }
}

/// make sh (a shoen or a foster parent) a counting one
pub fn mark(m: &mut Machine, sh: u32) -> R<u32> {
    if let Some(id) = prof_id(m, sh) {
        return Ok(id);
    }
    let p = m.prof.get_or_insert_with(Default::default);
    p.next_id += 1;
    let id = p.next_id;
    p.tables.insert(id, Table::default());
    let f = m.get(sh + SH_RSC_FLAGS).v & ((1 << ID_SHIFT) - 1);
    m.put(sh + SH_RSC_FLAGS, w(INT, f | RSC_PROF | id << ID_SHIFT))?;
    Ok(id)
}

/// the counting shoen of sh's chain and the ordinary shoens passed
pub fn target_of(m: &Machine, sh: u32) -> Option<(u32, u32, u32)> {
    let mut depth = 0;
    for s in m.chain_of(sh) {
        if let Some(id) = prof_id(m, s) {
            return Some((s, id, depth));
        }
        depth += 1;
    }
    None
}

/// whether a goal of shoen sh is profiled: the throw packet's flag
pub fn flagged(m: &Machine, sh: u32) -> bool {
    m.prof.is_some() && sh != 0 && target_of(m, sh).is_some()
}

fn key_of(m: &Machine, rel: u32) -> Option<(Key, bool)> {
    if m.st.image_cells <= rel && (rel as usize) < m.st.code.len() {
        let a = m.load.wrapping_add(rel);
        if rel == m.st.stub_apply || rel == m.st.stub_unify_step || rel == m.st.stub_merger_unify
            || m.st.stub_to_processor.contains(&rel) || m.st.to_processor_addr.contains_key(&a)
        {
            return None;
        }
        return Some((Key::Dcode(rel - m.st.image_cells + 1), true));
    }
    Some((Key::Code(m.load.wrapping_add(rel)), false))
}

/// a goal switch: which table the goal counts in, and its dequeue
pub fn enter(m: &mut Machine, rel: u32) {
    let t = if m.shoen != 0 { target_of(m, m.shoen).map(|(_, id, d)| (id, d)) } else { None };
    if let Some(p) = m.prof.as_deref_mut() {
        p.cur = t;
    }
    if t.is_some() {
        count(m, rel, false);
    }
}

/// a dequeue (execute, a goal taken) or a suspension of the code at rel
pub fn count(m: &mut Machine, rel: u32, susp: bool) {
    let (id, depth) = match m.prof.as_deref().and_then(|p| p.cur) {
        Some(c) => c,
        None => return,
    };
    let (key, dcode) = match key_of(m, rel) {
        Some(k) => k,
        None => return,
    };
    if dcode && susp {
        return; // e-shoen.tex 330-331: a built-in's Suspend_count is 0
    }
    if let Some(t) = m.prof.as_deref_mut().and_then(|p| p.tables.get_mut(&id)) {
        t.bump(key, depth, susp);
    }
}

pub fn take(m: &mut Machine, id: u32) -> Vec<(u32, Vec<Entry>)> {
    match m.prof.as_deref_mut().and_then(|p| p.tables.get_mut(&id)) {
        Some(t) => t.take(),
        None => vec![],
    }
}

/// the data chain {Code, 0, Deq, Susp, Next} .. ending in [] (ATOM 0)
pub fn build(m: &mut Machine, es: &[(W, W, u64, u64)]) -> R<W> {
    let mut next = NIL;
    for (a, b, d, s) in es.iter().rev() {
        let v = m.alloc(5)?;
        m.put(v, *a)?;
        m.put(v + 1, *b)?;
        m.put(v + 2, w(INT, (*d & M32) as u32))?;
        m.put(v + 3, w(INT, (*s & M32) as u32))?;
        m.put(v + 4, next)?;
        next = w(VECT0 + 10, v);
    }
    Ok(next)
}

pub fn words(e: &Entry) -> (W, W, u64, u64) {
    match e.key {
        Key::Code(a) => (w(COD, a), w(INT, 0), e.deq, e.susp),
        Key::Dcode(o) => (w(MOD, DCODE_MODULE), w(INT, o), e.deq, 0),
    }
}

/// {15, Processor, Type, Depth, Data} on sh's report stream
pub fn report_info(m: &mut Machine, sh: u32, pe: u32, typ: i64, depth: u32, data: W) -> R<()> {
    let v = m.alloc(5)?;
    m.put(v, w(INT, REPORT_PROF_INFO))?;
    m.put(v + 1, w(INT, pe))?;
    m.put(v + 2, w(INT, typ as u32))?;
    m.put(v + 3, w(INT, depth))?;
    m.put(v + 4, data)?;
    m.report(sh, None, Some(w(VECT0 + 10, v)))
}

pub fn me(m: &Machine) -> u32 {
    if m.multi { m.pe_no() as u32 } else { 0 }
}

/// this PE's own counts of the profiling shoen sh, reported
pub fn flush_local(m: &mut Machine, sh: u32, typ: i64) -> R<()> {
    let id = match prof_id(m, sh) {
        Some(id) => id,
        None => return Ok(()),
    };
    let groups = take(m, id);
    let pe = me(m);
    if groups.is_empty() && typ == TYPE_ANSWER {
        return report_info(m, sh, pe, typ, 0, NIL);
    }
    for (depth, es) in groups {
        let ws: Vec<_> = es.iter().map(words).collect();
        let data = build(m, &ws)?;
        report_info(m, sh, pe, typ, depth, data)?;
    }
    Ok(())
}

/// a shoen ends: its own counts as type 0, before `terminated`
pub fn on_terminate(m: &mut Machine, sh: u32) -> R<()> {
    if m.prof.is_some() && prof_id(m, sh).is_some() {
        flush_local(m, sh, TYPE_FPTERMINATE)?;
    }
    Ok(())
}

/// shoen_profile(Sh, NewSh) (22:FB, r_r; f_ShoenProfile_Sub): the
/// body of the built-in, given Sh; returns NewSh
pub fn shoen_profile(m: &mut Machine, h: W) -> R<Vec<W>> {
    if h.t != SHREC {
        return unimpl(format!("shoen_profile({})", h.repr()));
    }
    let sh = h.v;
    let f = m.get(sh + SH_RSC_FLAGS).v;
    let st = m.get(sh + SH_STATUS).v;
    let id = prof_id(m, sh);
    let busy = id.map(|id| m.prof.as_deref().map(|p| p.pending.get(&id).copied().unwrap_or(0) != 0).unwrap_or(false))
        .unwrap_or(false);
    // e-shoen.tex 288-296: rejected when terminated or aborted, still
    // collecting, nested in a profiling shoen, or not a profiling shoen
    if id.is_none() || f & RSC_PROF_NESTED != 0 || st == TERMINATED || st == REMOVED || busy {
        m.report(sh, Some(REPORT_PROF_REJECTED), None)?;
        return Ok(vec![h]);
    }
    m.report(sh, Some(REPORT_PROF_STARTED), None)?;
    flush_local(m, sh, TYPE_ANSWER)?;
    let live = if m.multi { m.ask_profile(sh)? } else { 0 };
    if live == 0 {
        m.report(sh, Some(REPORT_PROF_COMPLETED), None)?;
    } else if let Some(p) = m.prof.as_deref_mut() {
        p.pending.insert(id.unwrap(), live);
    }
    Ok(vec![h])
}

/// an answer came home (pe.rs M_ANSWER_PROF): report it on the counting
/// shoen of sh's chain, Depth raised by the ordinary shoens passed
/// (f_AnswerProfileForOrdinaryShoen); the last answer to a `profile`
/// makes profiling_completed
pub fn answer_home(m: &mut Machine, sh: u32, src: u32, typ: i64, groups: Vec<(u32, Vec<(W, W, u64, u64)>)>) -> R<()> {
    let (tsh, id, add) = match target_of(m, sh) {
        Some(t) => t,
        None => return unimpl("profiling data for a shoen with no profiling shoen above it"),
    };
    // OURS: data that comes after the shoen was removed (its report
    // stream closed, e.g. a foster parent's type 0 after an abort) is
    // dropped; VPIM's f_ShoenReceiveAnswerProfile has no status test,
    // but its report stream outlives the foster parents
    let gone = m.get(tsh + SH_STATUS).v == REMOVED;
    if gone {
        // nothing reported; a `profile` still waiting is counted below
    } else if typ == TYPE_ANSWER && groups.is_empty() {
        report_info(m, tsh, src, typ, add, NIL)?;
    }
    if typ != TYPE_NO_FP && !gone {
        for (depth, es) in groups {
            let data = build(m, &es)?;
            report_info(m, tsh, src, typ, depth + add, data)?;
        }
    }
    if typ == TYPE_ANSWER || typ == TYPE_NO_FP {
        let left = match m.prof.as_deref_mut().and_then(|p| p.pending.get_mut(&id)) {
            Some(n) if *n > 0 => {
                *n -= 1;
                *n
            }
            _ => return unimpl("a profiling answer no `profile` asked for"),
        };
        if left == 0 {
            m.prof.as_deref_mut().unwrap().pending.remove(&id);
            if !gone {
                m.report(tsh, Some(REPORT_PROF_COMPLETED), None)?;
            }
        }
    }
    Ok(())
}

// ---- across PEs (pe.rs calls these) -----------------------------------------
use crate::pe::{pint, Packet, M_ANSWER_PROF, M_ASK_PROF, PW};

impl Machine {
    /// `profile` to sh's live foster parents (%ask_profile, kind 23);
    /// how many were asked
    pub fn ask_profile(&mut self, sh: u32) -> R<u32> {
        if !self.p().homes.contains_key(&sh) {
            return Ok(0);
        }
        let live = self.to_fps(sh, M_ASK_PROF, &[])?;
        if !live.is_empty() {
            self.ran("profile asked of the foster parents");
        }
        Ok(live.len() as u32)
    }

    fn prof_groups_out(&mut self, groups: Vec<(u32, Vec<Entry>)>) -> R<Vec<PW>> {
        let mut out = vec![pint(groups.len() as i64)];
        for (depth, es) in groups {
            out.push(pint(depth as i64));
            out.push(pint(es.len() as i64));
            for e in es {
                match e.key {
                    Key::Code(a) => {
                        out.push(pint(0));
                        let c = self.code_out(COD, a)?;
                        out.push(c);
                    }
                    Key::Dcode(o) => {
                        out.push(pint(1));
                        out.push(pint(o as i64));
                    }
                }
                out.push(pint(e.deq as i128));
                out.push(pint(e.susp as i128));
            }
        }
        Ok(out)
    }

    /// a foster parent's counts (%answer_profile, kind 22): type 1 for a
    /// `profile`, 0 at its end (f_FPExportProfilingData*)
    pub fn prof_fp_answer(&mut self, fp: u32, typ: i64) -> R<()> {
        let groups = match prof_id(self, fp) {
            Some(id) => take(self, id),
            None => vec![],
        };
        if typ == TYPE_FPTERMINATE && groups.is_empty() {
            return Ok(());
        }
        let me = self.pe_no() as i64;
        let mut extra = vec![pint(typ), pint(me)];
        extra.extend(self.prof_groups_out(groups)?);
        if typ == TYPE_ANSWER {
            return self.fp_send(fp, M_ANSWER_PROF, extra, crate::pe::WTC_CONTROL);
        }
        // type 0, sent by fp_end just before %terminated on the same
        // channel, carries no WTC (OURS): the shoen's entry stays alive
        // until that %terminated comes
        let sid = match self.p().fpi.get(&fp) {
            Some(i) => i.sid,
            None => return unimpl("profiling data of a foster parent ended already"),
        };
        let mut pk = vec![pint(M_ANSWER_PROF), pint(sid as i64), pint(0)];
        pk.extend(extra);
        self.send(crate::pe::id_pe(sid), pk);
        Ok(())
    }

    /// %answer_profile at the shoen's home
    pub fn prof_answer_in(&mut self, sh: u32, packet: &Packet) -> R<()> {
        let typ = packet[3].v;
        let src = packet[4].v as u32;
        let ng = packet[5].v as usize;
        let mut j = 6;
        let mut groups = vec![];
        for _ in 0..ng {
            let depth = packet[j].v as u32;
            let n = packet[j + 1].v as usize;
            j += 2;
            let mut es = vec![];
            for _ in 0..n {
                let (a, b) = if packet[j].v == 0 {
                    (self.code_in(packet[j + 1])?, w(INT, 0))
                } else {
                    (w(MOD, DCODE_MODULE), w(INT, packet[j + 1].v as u32))
                };
                es.push((a, b, packet[j + 2].v as u64, packet[j + 3].v as u64));
                j += 4;
            }
            groups.push((depth, es));
        }
        answer_home(self, sh, src, typ, groups)
    }
}
