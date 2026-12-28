//! A System's state in and out (OURS, S3): the native side of
//! ref/native/pe_native.py, which keeps pimm_pe.System's Python objects
//! the authority between runs.  Format: ref/native/README.md "N PEs".
//!
//! - A base (`base.json`, `base.bin`): a loaded machine's memory from
//!   the load address to hp, one u64 a cell as the snapshot's
//!   (bit 63 written, bits 32-39 the tag, 0-31 the value), and the code
//!   area's tables.  Every PE of a new System starts as a copy of it, as
//!   pimm_pe.System copies one loaded machine.
//! - A put (`put.json`, `put.bin`): the System's tables and each PE's
//!   registers, counters and tables, whole; its memory as operations on
//!   the copy the native side holds (clear a range, cells of a range,
//!   single cells), their data in put.bin in order.
//! - A get (`get.json`, `get.bin`): the same, after a run; memory as the
//!   cells that changed since the put (address offset and cell, two u64
//!   each), the log, anomalies, placements and heap_log entries made by
//!   the run, and what the trace sinks need (instructions, C/S lines).

use crate::json::{self, quote, J};
use crate::machine::*;
use crate::pe::*;
use crate::pyd::{PyDict, PV};
use crate::word::*;
use std::collections::{HashMap, HashSet};
use std::io::Read;
use std::sync::Arc;

pub struct Base {
    pub st: Arc<Static>,
    pub mem: Vec<u64>,
    pub size: u32,
    pub hp: u32,
}

fn read_file(path: &str) -> Vec<u8> {
    let mut v = vec![];
    std::fs::File::open(path).unwrap_or_else(|e| panic!("{}: {}", path, e)).read_to_end(&mut v).unwrap();
    v
}

fn u64s(b: &[u8]) -> Vec<u64> {
    b.chunks_exact(8).map(|c| u64::from_le_bytes(c.try_into().unwrap())).collect()
}

pub fn load_base(dir: &str) -> Base {
    let st = json::parse(&String::from_utf8(read_file(&format!("{}/base.json", dir))).unwrap());
    let load = st.get("load").u() as u32;
    let size = st.get("size").u() as u32;
    let hp = st.get("hp").u() as u32;
    let mem = u64s(&read_file(&format!("{}/base.bin", dir)));
    assert_eq!(mem.len() as u32, hp - load, "base.bin size");
    let code_cells = st.get("code_cells").u() as usize;
    let code: Vec<W> = mem[..code_cells].iter().map(|c| {
        assert!(c & PRESENT != 0);
        w(((c >> 32) & 0xff) as u32, *c as u32)
    }).collect();
    let stat = crate::snapshot::build_static(load, code, st.get("image_cells").u() as u32, st.get("stubs"), st.get("names"));
    Base { st: Arc::new(stat), mem, size, hp }
}

/// A System of n PEs, each a copy of the base
pub fn new_system(base: &Base, n: usize, mods: &[Option<u32>]) -> System {
    let mut pes = vec![];
    for _ in 0..n {
        let mut mem = vec![0u64; base.size as usize];
        // a page of the base with nothing written is left untouched: the
        // slim machine's live cells lie above ~70M cells of nothing, and
        // copying those zeros gave every PE 0.6 GB resident (OURS)
        for (d, s) in mem.chunks_mut(512).zip(base.mem.chunks(512)) {
            if s.iter().any(|c| *c != 0) {
                d[..s.len()].copy_from_slice(s);
            }
        }
        let mut m = crate::snapshot::blank_arc(base.st.clone(), base.size, mem, base.hp);
        m.deadlocks = true;
        pes.push(Box::new(m));
    }
    System::new(pes, mods)
}

// ---- JSON in ----------------------------------------------------------------
fn jw(j: &J) -> W {
    let a = j.arr();
    w(a[0].u() as u32, a[1].u() as u32)
}

fn jow(j: &J) -> Option<W> {
    if j.is_null() { None } else { Some(jw(j)) }
}

fn jou(j: &J) -> Option<u32> {
    if j.is_null() { None } else { Some(j.u() as u32) }
}

fn jpw(j: &J) -> PW {
    let a = j.arr();
    pw(a[0].u() as u32, a[1].i() as i64)
}

fn jpairs(j: &J) -> impl Iterator<Item = (&J, &J)> {
    j.arr().iter().map(|p| (&p.arr()[0], &p.arr()[1]))
}

/// The per-run bookkeeping the get compares against
#[derive(Default)]
pub struct Pre {
    pub mem: Vec<Vec<u64>>,
    pub dl_void: Vec<Option<HashSet<u32>>>,
    pub heap_log: Vec<usize>,
    pub supplied: Vec<usize>,
    pub tally: Vec<i64>,
    pub instructions: Vec<u64>,
    pub csp: Vec<usize>,
    pub gc_moves: Vec<usize>,
    pub log: usize,
    pub anomalies: usize,
    pub placed: usize,
    pub prog: usize,
    pub multi: u64,
}

pub fn apply_put(sys: &mut System, j: &J, bin: &[u8]) {
    let mut at = 0usize;
    let sj = j.get("sys");
    let n = sys.n();
    for q in sys.ctx.queues.iter_mut() {
        q.clear();
    }
    for qj in sj.get("queues").arr() {
        let a = qj.arr();
        let (s_, d) = (a[0].u() as usize, a[1].u() as usize);
        for pk in a[2].arr() {
            sys.ctx.queues[s_ * n + d].push_back(pk.arr().iter().map(jpw).collect());
        }
    }
    sys.ctx.sent = PyDict::new();
    for (k, v) in jpairs(sj.get("sent")) {
        sys.ctx.sent.insert(k.i() as i64, v.i() as i64);
    }
    sys.ctx.mod_home = sj.get("mod_home").arr().iter().map(|x| if x.is_null() { None } else { Some(x.u() as usize) }).collect();
    sys.ctx.inject = sj.get("inject").u() as u32;
    sys.threads = sj.get("threads").b();
    sys.jitter = if sj.get("jitter").is_null() { None } else { Some(sj.get("jitter").u()) };
    // the seed starts the schedule once; later runs continue its state
    if sj.get("seed").is_null() {
        sys.rng = None;
    } else if sys.rng.is_none() {
        sys.rng = Some(sj.get("seed").u());
    }
    for (k, pj) in j.get("pes").arr().iter().enumerate() {
        let m = &mut *sys.pes[k];
        // memory
        for op in pj.get("mem").arr() {
            let a = op.arr();
            let what = a[0].s();
            if what == "clear" {
                let (lo, hi) = (a[1].u() as usize, a[2].u() as usize);
                for c in m.mem[lo..hi].iter_mut() {
                    *c = 0;
                }
            } else if what == "cells" {
                let (lo, hi) = (a[1].u() as usize, a[2].u() as usize);
                let n = hi - lo;
                let (tags, vals) = (&bin[at..at + n], &bin[at + n..at + 5 * n]);
                for k in 0..n {
                    m.mem[lo + k] = cell_of(tags[k], le32(vals, k));
                }
                at += 5 * n;
            } else if what == "points" {
                let n = a[1].u() as usize;
                let (offs, tags, vals) = (&bin[at..at + 4 * n], &bin[at + 4 * n..at + 5 * n], &bin[at + 5 * n..at + 9 * n]);
                for k in 0..n {
                    m.mem[le32(offs, k) as usize] = cell_of(tags[k], le32(vals, k));
                }
                at += 9 * n;
            } else {
                panic!("put: memory op {}", what);
            }
        }
        machine_in(m, pj);
        m.prio_setup();
        let p = m.pm();
        pe_in(p, pj);
    }
    assert_eq!(at, bin.len(), "put.bin: data left");
}

/// the memory's encoding in a put or a get: a tag byte (0xff: no
/// cell, a key not in pimm.py's memory dict) and a u32 value
pub const ABSENT: u8 = 0xff;

#[inline(always)]
fn le32(b: &[u8], k: usize) -> u32 {
    u32::from_le_bytes(b[4 * k..4 * k + 4].try_into().unwrap())
}

#[inline(always)]
fn cell_of(t: u8, v: u32) -> u64 {
    if t == ABSENT { 0 } else { PRESENT | (t as u64) << 32 | v as u64 }
}

fn emit_cells(cells: &[u64], tags: &mut Vec<u8>, vals: &mut Vec<u8>) {
    for &c in cells {
        if c & PRESENT == 0 {
            tags.push(ABSENT);
            vals.extend_from_slice(&0u32.to_le_bytes());
        } else {
            tags.push(((c >> 32) & 0xff) as u8);
            vals.extend_from_slice(&(c as u32).to_le_bytes());
        }
    }
}

fn machine_in(m: &mut Machine, pj: &J) {
    let words = |k: &str| -> Vec<W> { pj.get(k).arr().iter().map(jw).collect() };
    m.reg = words("reg");
    m.argv = words("argv");
    m.wk = if pj.get("wk").is_null() { None } else { Some(words("wk")) };
    m.hp = pj.get("hp").u() as u32;
    m.heap_lo = jou(pj.get("heap_lo"));
    m.rq = pj.get("rq").u() as u32;
    m.mq = pj.get("mq").u() as u32;
    m.mwh = pj.get("mwh").u() as u32;
    m.mwt = pj.get("mwt").u() as u32;
    m.shoen = pj.get("shoen").u() as u32;
    m.chain = pj.get("chain").u();
    m.next_atom = pj.get("next_atom").u() as u32;
    m.sp = pj.get("sp").u() as u32;
    m.sp_single = pj.get("sp_single").b();
    m.nsusp = pj.get("nsusp").i() as i64;
    m.steps = pj.get("steps").u();
    m.reductions = pj.get("reductions").u();
    m.builtin_waits = pj.get("builtin_waits").u();
    m.goal_waits = pj.get("goal_waits").u();
    m.scsi_commands = pj.get("scsi_commands").u();
    m.scsi_deferred = pj.get("scsi_deferred").u();
    m.alarm_time = jou(pj.get("alarm_time"));
    m.alarm_var = jow(pj.get("alarm_var"));
    m.tick_skip = pj.get("tick_skip").u();
    m.heap_limit = pj.get("heap_limit").u();
    // a PE's own; PIMNATIVE_HEAP_INSURANCE goes before it (many_pim.py)
    if !pj.get("heap_insurance").is_null() && std::env::var_os("PIMNATIVE_HEAP_INSURANCE").is_none() {
        m.heap_insurance = pj.get("heap_insurance").u();
    }
    m.gc_request = pj.get("gc_request").b();
    m.gc_count = pj.get("gc_count").u();
    m.heap_alert_var = jow(pj.get("heap_alert_var"));
    m.heap_alert_size = if pj.get("heap_alert_size").is_null() { None } else { Some(pj.get("heap_alert_size").i() as i64) };
    m.profile_record = if pj.get("profile_record").is_null() { None } else { Some(words("profile_record")) };
    m.deadlocks = pj.get("deadlocks").b();
    m.dl_off = pj.get("dl_off").arr().iter().map(|x| x.u() as u32).collect();
    m.ahead = pj.get("ahead").b();
    m.alt = jou(pj.get("alt"));
    m.waiting = pj.get("waiting").arr().iter().map(|x| x.u() as u32).collect();
    m.pc = jou(pj.get("pc"));
    m.supplied = pj.get("supplied").arr().iter().map(|x| {
        let a = x.arr();
        (a[0].i() as i64, a[1].i() as i64, jw(&a[2]))
    }).collect();
    let mut scsi = vec![];
    for c in pj.get("scsi_waiting").arr() {
        scsi.push(ScsiCmd {
            unit: c.get("unit").i() as i64,
            lun: c.get("lun").i() as i64,
            cdb: c.get("cdb").arr().iter().map(|x| x.u() as u32).collect(),
            length: c.get("length").i() as i64,
            dir: c.get("dir").i() as i64,
            buf: c.get("buf").arr().iter().map(|x| x.u() as u32).collect(),
            word: jw(c.get("word")),
            cdbw: jw(c.get("cdbw")),
            outs: c.get("outs").arr().iter().map(jw).collect(),
        });
    }
    m.scsi_waiting = scsi;
    let dv = pj.get("dl_void");
    if dv.is_null() {
        m.dl_void = None;
    } else if !dv.get("full").is_null() {
        m.dl_void = Some(dv.get("full").arr().iter().map(|x| x.u() as u32).collect());
    } else if !dv.get("same").is_null() {
        // unchanged since the last get
    } else {
        let s_ = m.dl_void.get_or_insert_with(HashSet::new);
        for x in dv.get("add").arr() {
            s_.insert(x.u() as u32);
        }
        for x in dv.get("rm").arr() {
            s_.remove(&(x.u() as u32));
        }
    }
    let da = pj.get("dl_alone");
    m.dl_alone = if da.is_null() { None } else {
        Some(jpairs(da).map(|(a, b)| (a.u() as u32, b.u() as u32)).collect::<HashMap<u32, u32>>())
    };
}

fn pe_in(p: &mut PeState, pj: &J) {
    p.exports = PyDict::new();
    for (e, x) in jpairs(pj.get("exports")) {
        p.exports.insert(e.u() as u32, jw(x));
    }
    p.next_export = pj.get("next_export").u() as u32;
    p.wec = PyDict::new();
    for (e, x) in jpairs(pj.get("wec")) {
        p.wec.insert(e.u() as u32, x.i() as i64);
    }
    p.black = PyDict::new();
    for (k, e) in jpairs(pj.get("black")) {
        let a = k.arr();
        p.black.insert((a[0].u() as u32, a[1].u() as u32), e.u() as u32);
    }
    p.imports = PyDict::new();
    for (e, x) in jpairs(pj.get("imports")) {
        p.imports.insert(e.u() as u32, Imp {
            id: x.get("id").u() as u32,
            cell: x.get("cell").u() as u32,
            read: jou(x.get("read")),
            tag: x.get("tag").u() as u32,
            black: x.get("black").b(),
            wec: if x.get("wec").is_null() { None } else { Some(x.get("wec").i() as i64) },
            multi: x.get("multi").b(),
        });
    }
    p.bimports = PyDict::new();
    for (id, e) in jpairs(pj.get("bimports")) {
        p.bimports.insert(id.u() as u32, e.u() as u32);
    }
    p.next_import = pj.get("next_import").u() as u32;
    p.roots = PyDict::new();
    for (k, x) in jpairs(pj.get("roots")) {
        p.roots.insert(PV::from_json(k), jw(x));
    }
    p.reading = PyDict::new();
    for (e, x) in jpairs(pj.get("reading")) {
        p.reading.insert(e.u() as u32, x.u() as u32);
    }
    p.collections = pj.get("collections").u();
    p.mods = pj.get("mods").arr().iter().map(jou).collect();
    p.mod_gid = PyDict::new();
    for (a, g) in jpairs(pj.get("mod_gid")) {
        p.mod_gid.insert(a.u() as u32, g.u() as usize);
    }
    p.heap_log = pj.get("heap_log").arr().iter().map(|x| (x.arr()[0].u(), x.arr()[1].u())).collect();
    p.paths = PyDict::new();
    for (k, x) in jpairs(pj.get("paths")) {
        p.paths.insert(k.s().to_string(), x.i() as i64);
    }
    p.homes = PyDict::new();
    for (sh, h) in jpairs(pj.get("homes")) {
        let mut fps = PyDict::new();
        for (k, x) in jpairs(h.get("fps")) {
            fps.insert(k.u() as usize, x.i() as i64);
        }
        p.homes.insert(sh.u() as u32, Home {
            e: h.get("e").u() as u32,
            fps,
            adv: h.get("adv").i(),
            stat: h.get("stat").arr().iter().map(|x| x.i() as i64).collect(),
            req: h.get("req").arr().iter().map(|x| x.u() as usize).collect(),
        });
    }
    p.fps = PyDict::new();
    for (sid, fp) in jpairs(pj.get("fps")) {
        p.fps.insert(sid.u() as u32, fp.u() as u32);
    }
    p.fpi = PyDict::new();
    for (fp, x) in jpairs(pj.get("fpi")) {
        p.fpi.insert(fp.u() as u32, FpInfo {
            sid: x.get("sid").u() as u32,
            wtc: x.get("wtc").i() as i64,
            given: x.get("given").i(),
            reported: x.get("reported").i(),
            wait_wtc: x.get("wait_wtc").b(),
            queued: x.get("queued").arr().iter().map(|q| {
                let a = q.arr();
                (a[0].u() as usize, a[1].u() as u32, a[2].arr().iter().map(jw).collect())
            }).collect(),
            req: x.get("req").b(),
        });
    }
}

/// What a get compares against: taken after a put, before the run
pub fn pre(sys: &System) -> Pre {
    let mut p = Pre::default();
    for m in &sys.pes {
        let n = (m.hp - m.load) as usize;
        p.mem.push(m.mem[..n].to_vec());
        p.dl_void.push(m.dl_void.clone());
        p.heap_log.push(m.p().heap_log.len());
        p.supplied.push(m.supplied.len());
        p.tally.push(m.p().tally);
        p.instructions.push(m.instructions);
        p.csp.push(m.csp.len());
        p.gc_moves.push(m.gc_moves.len());
    }
    p.log = sys.ctx.log.len();
    p.anomalies = sys.ctx.anomalies.len();
    p.placed = sys.ctx.placed.len();
    p.prog = sys.ctx.prog.len();
    p.multi = sys.ctx.multi;
    p
}

// ---- JSON out ---------------------------------------------------------------
fn ow(x: W) -> String {
    format!("[{},{}]", x.t, x.v)
}

fn oow(x: Option<W>) -> String {
    x.map(ow).unwrap_or("null".into())
}

fn oou(x: Option<u32>) -> String {
    x.map(|v| v.to_string()).unwrap_or("null".into())
}

fn ows(xs: &[W]) -> String {
    format!("[{}]", xs.iter().map(|x| ow(*x)).collect::<Vec<_>>().join(","))
}

fn opw(x: &PW) -> String {
    format!("[{},{}]", x.t, x.v)
}

fn list<T>(xs: impl Iterator<Item = T>, f: impl Fn(T) -> String) -> String {
    format!("[{}]", xs.map(f).collect::<Vec<_>>().join(","))
}

pub fn dump_get(sys: &System, pre: &Pre, result: &str) -> (String, Vec<u8>) {
    let mut bin: Vec<u8> = vec![];
    let mut vals: Vec<u8> = vec![];
    let mut pes = vec![];
    for (k, m) in sys.pes.iter().enumerate() {
        let p = m.p();
        // memory: the cells that changed
        let old = &pre.mem[k];
        let n = (m.hp - m.load) as usize;
        let mut top = n.max(old.len());
        let mut ops: Vec<String> = vec![];
        // a collection in the run: the heap from its lowest from-space
        // on sent whole (clear to the highest top any space reached)
        // each from-space cleared in turn, then the heap now live sent
        // whole; points for the rest
        let moves = &m.gc_moves[pre.gc_moves[k]..];
        let mut skip: Vec<(usize, usize)> = vec![];
        if !moves.is_empty() {
            for &(lo, hp, _, _) in moves {
                let (lo, hp) = ((lo - m.load) as usize, (hp - m.load) as usize);
                ops.push(format!("[\"clear\",{},{}]", lo, hp));
                skip.push((lo, hp));
                top = top.max(hp);
            }
            let hl = (m.heap_lo.unwrap() - m.load) as usize;
            ops.push(format!("[\"cells\",{},{}]", hl, n));
            emit_cells(&m.mem[hl..n], &mut bin, &mut vals);
            bin.extend_from_slice(&std::mem::take(&mut vals));
            skip.push((hl, n));
            skip.sort();
        }
        let mut offs: Vec<u8> = vec![];
        let mut tags: Vec<u8> = vec![];
        let mut a = 0usize;
        let mut si = 0usize;
        while a < top {
            while si < skip.len() && skip[si].1 <= a {
                si += 1;
            }
            if si < skip.len() && skip[si].0 <= a {
                a = skip[si].1;
                continue;
            }
            let was = if a < old.len() { old[a] } else { 0 };
            let now = m.mem[a];
            if was != now {
                offs.extend_from_slice(&(a as u32).to_le_bytes());
                emit_cells(&[now], &mut tags, &mut vals);
            }
            a += 1;
        }
        let cnt = tags.len();
        if cnt > 0 {
            ops.push(format!("[\"points\",{}]", cnt));
            bin.extend_from_slice(&offs);
            bin.extend_from_slice(&tags);
            bin.extend_from_slice(&std::mem::take(&mut vals));
        }
        let dl_void = match (&pre.dl_void[k], &m.dl_void) {
            (_, None) => "null".to_string(),
            (None, Some(v)) => format!("{{\"full\":{}}}", list(v.iter(), |x| x.to_string())),
            (Some(a), Some(b)) => {
                let add: Vec<&u32> = b.difference(a).collect();
                let rm: Vec<&u32> = a.difference(b).collect();
                if add.is_empty() && rm.is_empty() {
                    "{\"same\":1}".into()
                } else {
                    format!("{{\"add\":{},\"rm\":{}}}", list(add.iter(), |x| x.to_string()), list(rm.iter(), |x| x.to_string()))
                }
            }
        };
        let dl_alone = match &m.dl_alone {
            None => "null".to_string(),
            Some(d) => list(d.iter(), |(a, b)| format!("[{},{}]", a, b)),
        };
        let scsi = list(m.scsi_waiting.iter(), |c| format!(
            "{{\"unit\":{},\"lun\":{},\"cdb\":{},\"length\":{},\"dir\":{},\"buf\":{},\"word\":{},\"cdbw\":{},\"outs\":{}}}",
            c.unit, c.lun, list(c.cdb.iter(), |x| x.to_string()), c.length, c.dir,
            list(c.buf.iter(), |x| x.to_string()), ow(c.word), ow(c.cdbw), ows(&c.outs)));
        let mut f: Vec<String> = vec![];
        let mut put = |k: &str, v: String| f.push(format!("{}:{}", quote(k), v));
        put("mem", format!("[{}]", ops.join(",")));
        put("reg", ows(&m.reg));
        put("argv", ows(&m.argv));
        put("wk", m.wk.as_ref().map(|v| ows(v)).unwrap_or("null".into()));
        put("hp", m.hp.to_string());
        put("heap_lo", oou(m.heap_lo));
        put("rq", m.rq.to_string());
        put("mq", m.mq.to_string());
        put("mwh", m.mwh.to_string());
        put("mwt", m.mwt.to_string());
        put("shoen", m.shoen.to_string());
        put("chain", m.chain.to_string());
        put("next_atom", m.next_atom.to_string());
        put("sp", m.sp.to_string());
        put("sp_single", m.sp_single.to_string());
        put("nsusp", m.nsusp.to_string());
        put("steps", m.steps.to_string());
        put("reductions", m.reductions.to_string());
        put("builtin_waits", m.builtin_waits.to_string());
        put("goal_waits", m.goal_waits.to_string());
        put("scsi_commands", m.scsi_commands.to_string());
        put("scsi_deferred", m.scsi_deferred.to_string());
        put("scsi_waiting", scsi);
        put("alarm_time", oou(m.alarm_time));
        put("alarm_var", oow(m.alarm_var));
        put("tick_skip", m.tick_skip.to_string());
        put("gc_request", m.gc_request.to_string());
        put("gc_count", m.gc_count.to_string());
        put("heap_alert_var", oow(m.heap_alert_var));
        put("heap_alert_size", m.heap_alert_size.map(|x| x.to_string()).unwrap_or("null".into()));
        put("profile_record", m.profile_record.as_ref().map(|v| ows(v)).unwrap_or("null".into()));
        put("alt", oou(m.alt));
        put("waiting", list(m.waiting.iter(), |x| x.to_string()));
        put("pc", oou(m.pc));
        put("supplied_new", list(m.supplied[pre.supplied[k]..].iter(), |(a, b, x)| format!("[{},{},{}]", a, b, ow(*x))));
        put("dl_void", dl_void);
        put("dl_alone", dl_alone);
        // the PE's tables
        put("exports", list(p.exports.iter(), |(e, x)| format!("[{},{}]", e, ow(*x))));
        put("next_export", p.next_export.to_string());
        put("wec", list(p.wec.iter(), |(e, x)| format!("[{},{}]", e, x)));
        put("black", list(p.black.iter(), |(k_, e)| format!("[[{},{}],{}]", k_.0, k_.1, e)));
        put("imports", list(p.imports.iter(), |(e, x)| format!(
            "[{},{{\"id\":{},\"cell\":{},\"read\":{},\"tag\":{},\"black\":{},\"wec\":{},\"multi\":{}}}]",
            e, x.id, x.cell, oou(x.read), x.tag, x.black, x.wec.map(|v| v.to_string()).unwrap_or("null".into()), x.multi)));
        put("bimports", list(p.bimports.iter(), |(id, e)| format!("[{},{}]", id, e)));
        put("next_import", p.next_import.to_string());
        put("roots", list(p.roots.iter(), |(k_, x)| format!("[{},{}]", k_.json(), ow(*x))));
        put("reading", list(p.reading.iter(), |(e, x)| format!("[{},{}]", e, x)));
        put("collections", p.collections.to_string());
        put("mods", list(p.mods.iter(), |a| oou(*a)));
        put("mod_gid", list(p.mod_gid.iter(), |(a, g)| format!("[{},{}]", a, g)));
        put("heap_log_new", list(p.heap_log[pre.heap_log[k]..].iter(), |(a, b)| format!("[{},{}]", a, b)));
        put("paths", list(p.paths.iter(), |(k_, x)| format!("[{},{}]", quote(k_), x)));
        put("homes", list(p.homes.iter(), |(sh, h)| format!(
            "[{},{{\"e\":{},\"fps\":{},\"adv\":{},\"stat\":{},\"req\":{}}}]", sh, h.e,
            list(h.fps.iter(), |(a, b)| format!("[{},{}]", a, b)), h.adv,
            list(h.stat.iter(), |x| x.to_string()), list(h.req.iter(), |x| x.to_string()))));
        put("fps", list(p.fps.iter(), |(a, b)| format!("[{},{}]", a, b)));
        put("fpi", list(p.fpi.iter(), |(fp, x)| format!(
            "[{},{{\"sid\":{},\"wtc\":{},\"given\":{},\"reported\":{},\"wait_wtc\":{},\"queued\":{},\"req\":{}}}]",
            fp, x.sid, x.wtc, x.given, x.reported, x.wait_wtc,
            list(x.queued.iter(), |(k_, c, a)| format!("[{},{},{}]", k_, c, ows(a))), x.req)));
        put("tally", (p.tally - pre.tally[k]).to_string());
        put("instructions", (m.instructions - pre.instructions[k]).to_string());
        put("csp_new", list(m.csp[pre.csp[k]..].iter(), |(_, l)| quote(l)));
        pes.push(format!("{{{}}}", f.join(",")));
    }
    let c = &sys.ctx;
    let n = c.n;
    let mut qs = vec![];
    for s_ in 0..n {
        for d in 0..n {
            let q = &c.queues[s_ * n + d];
            if !q.is_empty() {
                qs.push(format!("[{},{},{}]", s_, d, list(q.iter(), |pk| list(pk.iter(), opw))));
            }
        }
    }
    let sysj = format!(
        "{{\"queues\":[{}],\"sent\":{},\"mod_home\":{},\"log_new\":{},\"anomalies_new\":{},\"placed_new\":{},\"prog_new\":{},\"multi\":{},\"lifo_fired\":{},\"quiescences\":{},\"wec_checks\":{}}}",
        qs.join(","), list(c.sent.iter(), |(k_, v)| format!("[{},{}]", k_, v)),
        list(c.mod_home.iter(), |x| x.map(|v| v.to_string()).unwrap_or("null".into())),
        list(c.log[pre.log..].iter(), |x| x.json()), list(c.anomalies[pre.anomalies..].iter(), |x| x.json()),
        list(c.placed[pre.placed..].iter(), |(a, b, x)| format!("[{},{},{}]", a, b, x)),
        list(c.prog[pre.prog..].iter(), |k| k.to_string()),
        c.multi - pre.multi, c.lifo_fired, c.quiescences, c.wec_checks);
    let js = format!("{{\"result\":{},\"sys\":{},\"pes\":[{}]}}", result, sysj, pes.join(","));
    (js, bin)
}

/// pimm_pe.py's Python exception for a native one: [class, message]
pub fn exc_json(e: &Exc) -> String {
    let (k, msg) = match e {
        Exc::Unimpl(s) => ("Unimplemented", s.clone()),
        Exc::Fail { text, .. } => ("Fail", text.clone()),
        Exc::Runtime(s) => ("RuntimeError", s.clone()),
        Exc::Suspend(s) => ("Suspend", s.clone()),
        Exc::Fep(s) => ("FepError", s.clone()),
        Exc::Budget(s) => ("Budget", s.clone()),
        Exc::Fatal(s) => ("Fatal", s.clone()),
        Exc::Blt { text, .. } => ("Unimplemented", text.clone()),
    };
    format!("[{},{}]", quote(k), quote(&msg))
}
