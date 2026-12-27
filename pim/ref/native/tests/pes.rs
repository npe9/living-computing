//! The checkpoint-free check of the N-PE System (S3, quick_checks-safe):
//! tests/tiny.rs's 10! loop, built cell by cell, on every PE of a
//! System; the round-robin, the randomized schedule, and the Python
//! dict order the protocol depends on (src/pyd.rs).

use pimnative::json;
use pimnative::pe::System;
use pimnative::pyd::PyDict;
use pimnative::snapshot::{blank, build_static};
use pimnative::word::*;

const LOAD: u32 = 0xE000_0000;
const SIZE: u32 = 1 << 20;

fn ins(op: u32, x: u32, y: u32, z: u32) -> W {
    w(0x23, op << 24 | x << 16 | y << 8 | z)
}

fn ins16(op: u32, x: u32, c16: i32) -> W {
    w(0x23, op << 24 | x << 16 | (c16 as u32 & 0xffff))
}

const PUT_INTEGER: u32 = 49;
const TRY_ME_ELSE: u32 = 104;
const WAIT_INTEGER: u32 = 161;
const DISPLAY_CONSOLE: u32 = 127;
const PROCEED: u32 = 96;
const MULTIPLY: u32 = 246;
const SUBTRACT: u32 = 245;
const JUMP: u32 = 103;

/// k! to the console
fn program(k: i32) -> Vec<W> {
    vec![
        ins16(PUT_INTEGER, 0, k),
        ins16(PUT_INTEGER, 1, 1),
        ins16(PUT_INTEGER, 2, 1),
        ins16(TRY_ME_ELSE, 0, 2),
        ins16(WAIT_INTEGER, 0, 0),
        ins(DISPLAY_CONSOLE, 1, 0, 0),
        ins(PROCEED, 0, 0, 0),
        ins(MULTIPLY, 1, 0, 1),
        ins(SUBTRACT, 0, 2, 0),
        ins16(JUMP, 0, -8),
    ]
}

fn machine(code: Vec<W>) -> Box<pimnative::machine::Machine> {
    let mut key = String::new();
    for (op, n) in [(PUT_INTEGER, "put_integer"), (TRY_ME_ELSE, "try_me_else"), (WAIT_INTEGER, "wait_integer"),
                    (DISPLAY_CONSOLE, "display_console"), (PROCEED, "proceed"), (MULTIPLY, "multiply"),
                    (SUBTRACT, "subtract"), (JUMP, "jump")] {
        if !key.is_empty() {
            key.push(',');
        }
        key.push_str(&format!("\"35:{}\":\"{}\"", op, n));
    }
    let names = json::parse(&format!("{{\"key\":{{{}}},\"atom\":{{}},\"functions\":{{}},\"optab\":{{}}}}", key));
    let mut stubs = String::from("\"apply\":{\"addr\":5000,\"dirs\":\"\",\"words\":0,\"fn\":null},\"$unify_step\":{\"addr\":5000,\"dirs\":\"\",\"words\":0,\"fn\":null},\"$merger_unify\":{\"addr\":5000,\"dirs\":\"\",\"words\":0,\"fn\":null},\"allow_shoen_resource_report\":{\"addr\":5000,\"dirs\":\"io\",\"words\":0,\"fn\":null}");
    for n in 0..=TO_PROCESSOR_MAX {
        stubs.push_str(&format!(",\"$to_processor{}\":{{\"addr\":5000,\"dirs\":\"\",\"words\":0,\"fn\":null}}", n));
    }
    let stubs = json::parse(&format!("{{{}}}", stubs));
    let n = code.len() as u32;
    let mut mem = vec![0u64; SIZE as usize];
    for (i, c) in code.iter().enumerate() {
        mem[i] = 1 << 63 | (c.t as u64) << 32 | c.v as u64;
    }
    let st = build_static(LOAD, code, n, &stubs, &names);
    Box::new(blank(st, SIZE, mem, LOAD + HEAP))
}

/// a System of n PEs, PE k computing (10 - k)!, one goal each
fn system(n: usize) -> System {
    let mut pes = vec![];
    for k in 0..n {
        let mut m = machine(program(10 - k as i32));
        m.spawn(0, &[]).unwrap();
        pes.push(m);
    }
    System::new(pes, &[])
}

fn fact(k: u32) -> u32 {
    (1..=k).product()
}

#[test]
fn every_pe_runs_its_goal_in_the_round_robin() {
    let mut s = system(3);
    let sw = s.run(1, 1_000_000, None).unwrap();
    for k in 0..3 {
        let m = &s.pes[k];
        let f = fact(10 - k as u32);
        assert_eq!(m.csp, vec![(m.instructions - 1, format!("C {:02x}{:08x}", INT, f))], "PE {}", k);
        assert_eq!(m.instructions, 3 + (10 - k as u64) * 5 + 4, "PE {}", k);
        assert_eq!(m.reductions, 1);
    }
    assert_eq!(sw.len(), 3);
    assert!(s.ctx.queues.iter().all(|q| q.is_empty()));
    assert!(s.ctx.log.is_empty() && s.ctx.anomalies.is_empty());
}

#[test]
fn a_randomized_schedule_gives_the_same_answers() {
    let mut want = system(4);
    want.run(1, 1_000_000, None).unwrap();
    for seed in 1..=20u64 {
        let mut s = system(4);
        s.rng = Some(seed);
        s.run(3, 1_000_000, None).unwrap();
        for k in 0..4 {
            assert_eq!(s.pes[k].csp, want.pes[k].csp, "seed {} PE {}", seed, k);
            assert_eq!(s.pes[k].instructions, want.pes[k].instructions, "seed {} PE {}", seed, k);
        }
    }
}

#[test]
fn a_dict_keeps_pythons_order() {
    // d = {}; d[1] = 'a'; d[2] = 'b'; d[3] = 'c'; d[1] = 'A'; del d[2]; d[2] = 'B'
    let mut d: PyDict<u32, &str> = PyDict::new();
    d.insert(1, "a");
    d.insert(2, "b");
    d.insert(3, "c");
    d.insert(1, "A");
    d.remove(&2);
    d.insert(2, "B");
    assert_eq!(d.iter().map(|(k, v)| (*k, *v)).collect::<Vec<_>>(), vec![(1, "A"), (3, "c"), (2, "B")]);
    // past the compaction (more than 32 slots, under half live)
    for k in 10..100 {
        d.insert(k, "x");
    }
    for k in 10..90 {
        d.remove(&k);
    }
    let keys = d.keys();
    assert_eq!(&keys[..3], &[1, 3, 2]);
    assert_eq!(keys[3..].to_vec(), (90..100).collect::<Vec<_>>());
}

#[test]
fn a_system_can_move_to_a_thread() {
    fn send<T: Send>() {}
    send::<System>();
}

/// A variable bound through a path with its MRB on (2026-12-27, rodin_run
/// on 8 PEs): on a System the value is marked, through an unmarked path
/// not (pimm.py bind_marks; ref/pimm/ref_ifs_stops.py part 8).  Injected,
/// OBSERVED: the rule left out fails the first assertion, marking whatever the path
/// the second; one machine marked too, the third
#[test]
fn a_marked_path_marks_the_value() {
    let bound = |m: &mut pimnative::machine::Machine, path: u32| {
        let v = m.alloc(1).unwrap();
        m.put(v, w(UNDF, 0)).unwrap();
        let a = m.alloc(2).unwrap();
        m.put(a, w(INT, 1)).unwrap();
        m.put(a + 1, w(ATOM, 0)).unwrap();
        m.unify(w(path, v), w(LIST, a)).unwrap();
        m.get(v).t
    };
    let mut s = system(2);
    assert_eq!(bound(&mut s.pes[1], REF | 1), LIST | 1);
    assert_eq!(bound(&mut s.pes[1], REF), LIST);
    assert_eq!(bound(&mut machine(program(3)), REF | 1), LIST);
}

/// Two imported variables unified while the first is shared: the second's
/// import entry must stay, for the first still leads to it (pe.rs
/// send_unify, 2026-12-27).  With the first unshared it goes, all its WEC
/// passed on.  With a read pending the reply's variable is exported and the
/// second's owner is a higher PE, so the binding order (pe_unify unsafe_for,
/// pimos-esp-c) binds the second to that variable and its entry goes: the
/// cell must then no longer be an external one.  OBSERVED with the mark in
/// send_unify removed: the shared cases fail, the last passes.
#[test]
fn an_import_reached_through_a_shared_one_is_kept() {
    use pimnative::pe::{ext_id, is_ex_tag, pw, EXREFX};
    let mut kept = vec![];
    for case in ["mrb", "twice", "read", "alone"] {
        let mut s = system(3);
        let m = &mut s.pes[0];
        let id = |pe, e| pw(EXREFX, ext_id(pe, e).unwrap() as i64);
        let a = m.import_id(id(1, 5), Some(1 << 20)).unwrap();
        let b = m.import_id(id(2, 7), Some(1 << 20)).unwrap();
        let imp_a = m.get(a.v).v;
        let imp_b = m.get(b.v).v;
        match case {
            "twice" => m.pm().imports.get_mut(&imp_a).unwrap().multi = true,
            "read" => {
                m.send_read(a.v).unwrap();
            }
            _ => {}
        }
        m.pe_unify(w(a.t | (case == "mrb") as u32, a.v), b).unwrap();
        assert!(!m.p().imports.contains_key(&imp_a), "{}", case);
        if m.p().imports.contains_key(&imp_b) {
            kept.push(case);
        } else if !is_ex_tag(m.get(b.v).t) {
            let to = m.deref(b);
            assert!(!is_ex_tag(to.t) && !is_ex_tag(m.get(to.v).t), "{}: {:?}", case, to);
            kept.push(case);
        }
    }
    assert_eq!(kept, ["mrb", "twice", "read"]);
}

/// a goal going on by `execute` near the heap limit gives way at its next
/// reduction (sched.rs): in the second half of HEAP_INSURANCE since the merge
/// with pimos-uncovered (a_chain_near_the_heap_limit_is_cut below).  OBSERVED
/// with alloc's slit_at line removed: fails (slit_due false).
#[test]
fn a_collection_wanted_is_a_slit() {
    let mut s = system(2);
    let m = &mut s.pes[0];
    m.heap_limit = 5000;
    m.slit_at = u64::MAX;
    m.alloc(100).unwrap();
    assert!(!m.gc_request && !m.slit_due());
    m.alloc(1000).unwrap();
    assert!(m.gc_request && !m.slit_due());
    m.alloc(2000).unwrap();
    assert!(m.slit_due());
    // and one allocation past the limit itself is not yet the end (it was,
    // "past the heap limit", before the slack: an eighth, to 45,000); the
    // next is.  Those above the insurance do not count (machine.rs heap_big)
    m.heap_limit = 40_000;
    m.heap_lo = Some(m.hp);
    for _ in 0..11 {
        m.alloc(4_000).unwrap();
    }
    m.alloc(5_000).unwrap();
    assert!(m.alloc(4_000).is_err());
}

/// A variable reached through a shared pointer and bound to another one
/// leaves the other shared (machine.rs bind_base, any value of a marked path
/// on a System).  OBSERVED with the OR removed: fails at the first assertion.
#[test]
fn a_shared_variable_bound_to_one_shares_it() {
    let mut s = system(2);
    let m = &mut s.pes[0];
    let a = m.new_var().unwrap();
    let b = m.new_var().unwrap();
    m.pe_unify(w(a.t | 1, a.v), b).unwrap();
    assert_eq!(m.get(a.v), w(REF | 1, b.v));
    let c = m.new_var().unwrap();
    let d = m.new_var().unwrap();
    m.pe_unify(c, d).unwrap();
    assert_eq!(m.get(c.v), w(REF, d.v));
}

/// The export entries wrap at 2^20 over those in use (CMGTP QG5-13, IFS
/// 92, 2026-12-27: more than 2^20 exports by one PE, few live at once).
/// Injected, OBSERVED: no wrap (refused `out of range`), and no test for
/// an entry in use (3 given out again): this test alone fails.
#[test]
fn export_entries_wrap_over_those_in_use() {
    use pimnative::pe::{id_entry, ENTRIES};
    let mut s = system(2);
    let m = &mut s.pes[1];
    let got: Vec<u32> = (0..5).map(|k| id_entry(m.new_export(w(INT, k), false).unwrap())).collect();
    assert_eq!(got, vec![1, 2, 3, 4, 5]);
    for e in [1, 2, 4, 5] {
        m.free_entry(e).unwrap();
    }
    m.pe.as_deref_mut().unwrap().next_export = ENTRIES - 1;
    let got: Vec<u32> = (0..4).map(|k| id_entry(m.new_export(w(INT, k), false).unwrap())).collect();
    assert_eq!(got, vec![ENTRIES - 1, 1, 2, 4]);
}

/// A chain about to pass the heap limit ends at its next execute, so that
/// the collection asked for is made (alignga, IFS 94, 2026-12-27: string
/// loops filled 40M cells with no goal switch).  Injected, OBSERVED: the
/// `slit_at = 0` of machine.rs alloc removed: this test alone fails.
#[test]
fn a_chain_near_the_heap_limit_is_cut() {
    let mut s = system(1);
    let m = &mut s.pes[0];
    m.multi = true;
    m.heap_limit = 1 << 16;
    m.heap_lo = Some(m.hp);
    m.slit_at = u64::MAX;
    m.alloc((1 << 16) - 4000).unwrap(); // inside HEAP_INSURANCE: a collection asked for, no more
    assert!(m.gc_request);
    assert_eq!(m.slit_at, u64::MAX);
    m.alloc(2000).unwrap(); // the last 2,048 cells
    assert_eq!(m.slit_at, 0);
}

/// allow_shoen_resource_report of a started shoen still out of resource,
/// goals parked on it: resource_low is reported again (2026-12-27: a job
/// over 4 PEs took the shoens above it past one whole grant, and nothing
/// asked for the next).  Resource left, or no goal parked: no report.
/// Injected, OBSERVED: the rule only without priorities, as it was: this
/// test alone fails.
#[test]
fn a_shoen_still_short_after_a_grant_asks_again() {
    let mut s = system(1);
    let m = &mut s.pes[0];
    m.multi = true;
    m.prio = Some(Box::new(pimnative::sched::Prio::new()));
    let mut reports = |left: i32, goal: u32| {
        let sh = m.alloc(SH_SIZE).unwrap();
        for k in 0..SH_SIZE {
            m.put(sh + k, w(INT, 0)).unwrap();
        }
        let tail = m.alloc(1).unwrap();
        m.put(tail, w(UNDF, 0)).unwrap();
        for (k, v) in [(SH_STATUS, STARTED), (SH_GOAL, goal), (SH_RSC_HI, (left >> 31) as u32),
                       (SH_RSC_LO, left as u32), (SH_RSC_FLAGS, RSC_REPORT_DISALLOWED)] {
            m.put(sh + k, w(INT, v)).unwrap();
        }
        m.put(sh + SH_REPORT, w(REF, tail)).unwrap();
        m.reg[0] = w(SHREC, sh);
        m.pe_allow_shoen_resource_report(0, 0, 1, 0, 0).unwrap();
        let mut got = vec![];
        let mut x = m.deref(w(REF, tail));
        while x.t == LIST {
            got.push(m.get(x.v).v);
            x = m.deref(w(REF, x.v + 1));
        }
        (got, m.get(sh + SH_RSC_FLAGS).v)
    };
    assert_eq!(reports(-5, 8), (vec![7, 6], RSC_REPORT_DISALLOWED));
    assert_eq!(reports(5, 8), (vec![7], 0));
    assert_eq!(reports(-5, 0), (vec![7], 0));
}

/// A merger closing an output its reader has bound to [] already: unified,
/// so nothing happens; bound to anything else, a unification failure
/// (alignga's master, IFS 94, 2026-12-27).  Injected, OBSERVED: the arm
/// removed (`not decoded`): this test alone fails.
#[test]
fn a_merger_output_bound_already_is_unified() {
    let mut s = system(1);
    let m = &mut s.pes[0];
    m.multi = true;
    let out = m.alloc(1).unwrap();
    m.put(out, NIL).unwrap();
    assert!(m.merger_output(w(REF, out), NIL).is_ok());
    assert_eq!(m.get(out), NIL);
    m.put(out, w(INT, 5)).unwrap();
    assert!(matches!(m.merger_output(w(REF, out), NIL), Err(pimnative::machine::Exc::Fail { .. })));
}
