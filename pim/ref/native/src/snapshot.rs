//! Loading the snapshot ref/native/export_image.py writes (format:
//! ref/native/README.md "The snapshot").

use crate::device::Device;
use crate::instr::handler_or_not_ported;
use crate::json::{self, J};
use crate::machine::*;
use crate::word::*;
use std::collections::{HashMap, HashSet};
use std::io::Read;
use std::sync::Arc;

fn word(j: &J) -> W {
    let a = j.arr();
    w(a[0].u() as u32, a[1].u() as u32)
}

/// The decode tables: region 0 the image (kbndis.Image.dis), 1 the
/// stubs (Machine.optab), 2 the heap (im.key), as Machine.opname
pub fn decode_tables(names_j: &J) -> (Vec<String>, [Vec<i32>; 3], [Vec<i32>; 3]) {
    let mut names: Vec<String> = vec![];
    let mut index: HashMap<String, i32> = HashMap::new();
    let mut id = |s: &str, names: &mut Vec<String>| -> i32 {
        if let Some(i) = index.get(s) {
            return *i;
        }
        names.push(s.to_string());
        let i = names.len() as i32 - 1;
        index.insert(s.to_string(), i);
        i
    };
    let key: HashMap<String, String> = names_j.get("key").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
    let atom: HashMap<String, String> = names_j.get("atom").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
    let optab: HashMap<String, String> = names_j.get("optab").obj().iter().map(|(k, v)| (k.clone(), v.s().to_string())).collect();
    let mut fns: HashMap<String, HashMap<u32, String>> = HashMap::new();
    for (k, v) in names_j.get("functions").obj() {
        fns.insert(k.clone(), v.obj().iter().map(|(x, n)| (x.parse().unwrap(), n.s().to_string())).collect());
    }
    let n = 2 * 256 * 256;
    let mut dec = [vec![D_NO_NAME; n], vec![D_NO_NAME; n], vec![D_NO_NAME; n]];
    let mut base = [vec![D_NO_NAME; n], vec![D_NO_NAME; n], vec![D_NO_NAME; n]];
    for t in [0x22u32, 0x23] {
        for op in 0..256u32 {
            let k = format!("{}:{}", t, op);
            let f = fns.get(&k);
            for x in 0..256u32 {
                let idx = ((t - 0x22) << 16 | op << 8 | x) as usize;
                // image and heap: im.key, the atom form's base, functions
                let (bn, fnm) = match key.get(&k) {
                    None => (atom.get(&op.to_string()).cloned(), None),
                    Some(nm) => (Some(nm.clone()), f),
                };
                if let Some(bn) = bn {
                    let b = id(&bn, &mut names);
                    match fnm {
                        None => {
                            dec[0][idx] = b;
                            dec[2][idx] = b;
                        }
                        Some(fm) => match fm.get(&x) {
                            Some(fx) => {
                                let i = id(fx, &mut names);
                                dec[0][idx] = i;
                                dec[2][idx] = i;
                            }
                            None => {
                                dec[0][idx] = b; // dis: '%s function %d ?' -> the base name
                                dec[2][idx] = D_FN_MISSING;
                                base[2][idx] = b;
                            }
                        },
                    }
                }
                // stubs: optab, then functions
                if let Some(nm) = optab.get(&k) {
                    let b = id(nm, &mut names);
                    match f {
                        None => dec[1][idx] = b,
                        Some(fm) => match fm.get(&x) {
                            Some(fx) => dec[1][idx] = id(fx, &mut names),
                            None => {
                                dec[1][idx] = D_FN_MISSING;
                                base[1][idx] = b;
                            }
                        },
                    }
                }
            }
        }
    }
    (names, dec, base)
}

pub fn build_static(load: u32, code: Vec<W>, image_cells: u32, stubs_j: &J, names_j: &J) -> Static {
    let mut stubs = HashMap::new();
    for (k, v) in stubs_j.obj() {
        stubs.insert(k.clone(), Stub {
            addr: v.get("addr").u() as u32,
            dirs: v.get("dirs").s().as_bytes().to_vec(),
            words: v.get("words").u() as u32,
            fn_: if v.get("fn").is_null() { None } else { Some(v.get("fn").u() as u32) },
        });
    }
    let (names, dec, base) = decode_tables(names_j);
    let handlers = names.iter().map(|n| handler_or_not_ported(n)).collect();
    let stub_to_processor = (0..=TO_PROCESSOR_MAX).map(|n| stubs[&format!("$to_processor{}", n)].addr).collect();
    let to_processor_addr = (0..=TO_PROCESSOR_MAX).map(|n| (load + stubs[&format!("$to_processor{}", n)].addr, n)).collect();
    Static {
        load,
        code,
        image_cells,
        stub_apply: stubs["apply"].addr,
        // u32::MAX when the table has none (cargo test's synthetic tables)
        stub_apply_tracing: stubs.get("apply_tracing").map_or(u32::MAX, |s| s.addr),
        stub_apply_spying: stubs.get("apply_spying").map_or(u32::MAX, |s| s.addr),
        stub_unify_step: stubs["$unify_step"].addr,
        stub_merger_unify: stubs["$merger_unify"].addr,
        stub_to_processor,
        to_processor_addr,
        stubs,
        names,
        handlers,
        dec,
        base,
    }
}

pub fn load(dir: &str, dev: Box<dyn Device>) -> Machine {
    let mut s = String::new();
    std::fs::File::open(format!("{}/state.json", dir)).expect("state.json").read_to_string(&mut s).unwrap();
    let st = json::parse(&s);
    assert_eq!(st.get("format").u(), 1, "snapshot format");
    let load = st.get("load").u() as u32;
    let size = st.get("size").u() as u32;
    let hp = st.get("hp").u() as u32;
    let n = (hp - load) as usize;
    let mut mem: Vec<u64> = vec![0; size as usize];
    {
        let mut f = std::fs::File::open(format!("{}/mem.bin", dir)).expect("mem.bin");
        let dst: &mut [u8] = unsafe { std::slice::from_raw_parts_mut(mem.as_mut_ptr() as *mut u8, n * 8) };
        f.read_exact(dst).expect("mem.bin size");
        if cfg!(target_endian = "big") {
            for c in mem[..n].iter_mut() {
                *c = u64::from_le(*c);
            }
        }
    }
    let code_cells = st.get("code_cells").u() as usize;
    let code: Vec<W> = mem[..code_cells].iter().map(|c| {
        assert!(c & PRESENT != 0);
        w(((c >> 32) & 0xff) as u32, *c as u32)
    }).collect();
    let stat = build_static(load, code, st.get("image_cells").u() as u32, st.get("stubs"), st.get("names"));
    let words = |k: &str| -> Vec<W> { st.get(k).arr().iter().map(word).collect() };
    let mut scsi = vec![];
    for c in st.get("scsi_waiting").arr() {
        scsi.push(ScsiCmd {
            unit: c.get("unit").i() as i64,
            lun: c.get("lun").i() as i64,
            cdb: c.get("cdb").arr().iter().map(|x| x.u() as u32).collect(),
            length: c.get("length").i() as i64,
            dir: c.get("dir").i() as i64,
            buf: c.get("buf").arr().iter().map(|x| x.u() as u32).collect(),
            word: word(c.get("word")),
            cdbw: word(c.get("cdbw")),
            outs: c.get("outs").arr().iter().map(word).collect(),
        });
    }
    let void: HashSet<u32> = st.get("dl_void").arr().iter().map(|x| x.u() as u32).collect();
    let alone: HashMap<u32, u32> = st.get("dl_alone").arr().iter().map(|p| (p.arr()[0].u() as u32, p.arr()[1].u() as u32)).collect();
    let mut m = blank(stat, size, mem, hp);
    m.reg = words("reg");
    m.argv = words("argv");
    m.wk = if st.get("wk").is_null() { None } else { Some(words("wk")) };
    m.rq = st.get("rq").u() as u32;
    m.shoen = st.get("shoen").u() as u32;
    m.chain = st.get("chain").u();
    m.next_atom = st.get("next_atom").u() as u32;
    m.sp = st.get("sp").u() as u32;
    m.sp_single = st.get("sp_single").b();
    m.nsusp = st.get("nsusp").i() as i64;
    m.steps = st.get("steps").u();
    m.reductions = st.get("reductions").u();
    m.builtin_waits = st.get("builtin_waits").u();
    m.goal_waits = st.get("goal_waits").u();
    m.scsi_waiting = scsi;
    m.scsi_commands = st.get("scsi_commands").u();
    m.scsi_deferred = st.get("scsi_deferred").u();
    m.heap_limit = st.get("heap_limit").u();
    m.gc_count = st.get("gc_count").u();
    m.dl_void = Some(void);
    m.dl_alone = Some(alone);
    m.pc = if st.get("pc").is_null() { None } else { Some(st.get("pc").u() as u32) };
    m.dev = dev;
    m
}

/// A machine of `size` cells with nothing run: the registers zero, the
/// queues empty, no device (pimm.Machine() before a load)
pub fn blank(stat: Static, size: u32, mem: Vec<u64>, hp: u32) -> Machine {
    blank_arc(Arc::new(stat), size, mem, hp)
}

/// blank() with the code area shared (a System's PEs)
pub fn blank_arc(st: Arc<Static>, size: u32, mem: Vec<u64>, hp: u32) -> Machine {
    let load = st.load;
    Machine {
        st,
        load,
        size,
        mem,
        reg: vec![w(INT, 0); 32],
        argv: vec![w(INT, 0); 32],
        wk: None,
        hp,
        rq: 0,
        mq: 0,
        mwh: 0,
        mwt: 0,
        shoen: 0,
        chain: 0,
        next_atom: 0,
        sp: 0,
        sp_single: false,
        nsusp: 0,
        steps: 0,
        reductions: 0,
        builtin_waits: 0,
        blt_count: 0,
        slit: false,
        yields: 0,
        rotate: false,
        trace: None,
        spy: None,
        goal_waits: 0,
        scsi_waiting: vec![],
        scsi_commands: 0,
        scsi_deferred: 0,
        alarm_time: None,
        alarm_var: None,
        tick_skip: 0,
        heap_limit: 0,
        set_in_place: false,
        heap_big: (None, 0),
        mark_bound: false,
        heap_insurance: crate::machine::heap_insurance() as u64,
        heap_lo: None,
        gc_request: false,
        gc_count: 0,
        heap_alert_var: None,
        heap_alert_size: None,
        profile_record: None,
        msg_time: Default::default(),
        prof: None,
        dl_void: None,
        dl_alone: None,
        susp_known: vec![],
        gc_lost: vec![],
        merger_known: vec![],
        blt_sites: Default::default(),
        gc_lost_mergers: vec![],
        deadlocks: true,
        dl_off: vec![],
        ahead: false,
        alt: None,
        waiting: vec![],
        pc: None,
        supplied: vec![],
        dev: Box::new(crate::device::NoDevice),
        tr: None,
        instructions: 0,
        budget: u64::MAX,
        csp: vec![],
        dls: vec![],
        gc_lines: vec![],
        pe: None,
        multi: false,
        gc_moves: vec![],
        slit_at: u64::MAX,
        bells: [0, 0],
        slits: 0,
        prio: None,
        prio_events: 0,
    }
}
