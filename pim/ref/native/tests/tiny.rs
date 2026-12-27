//! The checkpoint-free check (quick_checks-safe): a tiny KL1-B program
//! built here, cell by cell, run on the machine.  10! by a guarded loop
//! (try_me_else, wait_integer, multiply, subtract, jump), its result to
//! the console, then a collection of the heap it left.

use pimnative::json;
use pimnative::machine::Exc;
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

/// opcodes as the held image's key names them (state.json names.key)
const PUT_INTEGER: u32 = 49;
const TRY_ME_ELSE: u32 = 104;
const WAIT_INTEGER: u32 = 161;
const DISPLAY_CONSOLE: u32 = 127;
const PROCEED: u32 = 96;
const MULTIPLY: u32 = 246;
const SUBTRACT: u32 = 245;
const JUMP: u32 = 103;
const OR: u32 = 235;
const COMPLEMENT: u32 = 237;
const STRING_OPERATION: u32 = 0xb0; // group 22, the fourth register in the next cell

fn program() -> Vec<W> {
    vec![
        ins16(PUT_INTEGER, 0, 10),       // 0  R0 := 10
        ins16(PUT_INTEGER, 1, 1),        // 1  R1 := 1
        ins16(PUT_INTEGER, 2, 1),        // 2  R2 := 1
        ins16(TRY_ME_ELSE, 0, 2),        // 3  alt := 7
        ins16(WAIT_INTEGER, 0, 0),       // 4  R0 = 0?
        ins(DISPLAY_CONSOLE, 1, 0, 0),   // 5  C R1
        ins(PROCEED, 0, 0, 0),           // 6
        ins(MULTIPLY, 1, 0, 1),          // 7  R1 := R1 * R0
        ins(SUBTRACT, 0, 2, 0),          // 8  R0 := R0 - R2
        ins16(JUMP, 0, -8),              // 9  to 3
    ]
}

fn machine(code: Vec<W>) -> pimnative::machine::Machine {
    let mut key = String::new();
    for (op, n) in [(PUT_INTEGER, "put_integer"), (TRY_ME_ELSE, "try_me_else"), (WAIT_INTEGER, "wait_integer"),
                    (DISPLAY_CONSOLE, "display_console"), (PROCEED, "proceed"), (MULTIPLY, "multiply"),
                    (SUBTRACT, "subtract"), (JUMP, "jump"), (OR, "or"), (COMPLEMENT, "complement"), (1, "not_ported_here")] {
        if !key.is_empty() {
            key.push(',');
        }
        key.push_str(&format!("\"35:{}\":\"{}\"", op, n));
    }
    key.push_str(",\"34:215\":\"copy_string_elements\",\"34:176\":\"string_operation\"");
    let names = json::parse(&format!("{{\"key\":{{{}}},\"atom\":{{}},\"functions\":{{}},\"optab\":{{}}}}", key));
    let mut stubs = String::from("\"apply\":{\"addr\":5000,\"dirs\":\"\",\"words\":0,\"fn\":null},\"$unify_step\":{\"addr\":5000,\"dirs\":\"\",\"words\":0,\"fn\":null},\"copy_string_elements\":{\"addr\":5000,\"dirs\":\"iiiiioo\",\"words\":2,\"fn\":null},\"string_operation\":{\"addr\":5000,\"dirs\":\"iioo\",\"words\":2,\"fn\":null},\"$merger_unify\":{\"addr\":5000,\"dirs\":\"\",\"words\":0,\"fn\":null}");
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
    blank(st, SIZE, mem, LOAD + HEAP)
}

#[test]
fn factorial_by_a_guarded_loop() {
    let mut m = machine(program());
    m.spawn(0, &[]).unwrap();
    let r = m.run(1_000_000);
    assert!(r.is_ok(), "{:?}", r.err());
    assert_eq!(m.csp, vec![(m.instructions - 1, "C 0000375f00".to_string())]);
    // 3 puts, then 10 times try/wait(fail)/multiply/subtract/jump, then
    // try/wait/display/proceed
    assert_eq!(m.instructions, 3 + 10 * 5 + 4);
    assert_eq!(m.reductions, 1);
}

/// The guard complement (2026-12-27): every bit of an integer inverted;
/// a non-integer fails the guard.  Injected, OBSERVED: `!a`
/// made `-a` fails the first assertion (fffffff6); guard_fail made ok()
/// fails the second (R2 as it was, 0)
#[test]
fn complement_inverts_an_integer_and_fails_an_atom() {
    let run = |a: W| {
        let mut m = machine(vec![
            ins16(TRY_ME_ELSE, 0, 2),    // 0  alt := 4
            ins(COMPLEMENT, 0, 2, 0),    // 1  R2 := ~R0
            ins(DISPLAY_CONSOLE, 2, 0, 0), // 2
            ins(PROCEED, 0, 0, 0),       // 3
            ins16(PUT_INTEGER, 2, 7),    // 4  the other clause
            ins(DISPLAY_CONSOLE, 2, 0, 0), // 5
            ins(PROCEED, 0, 0, 0),       // 6
        ]);
        m.spawn(0, &[a]).unwrap();
        m.run(1_000_000).map_err(|e| format!("{:?}", e)).unwrap();
        m.csp[0].1.clone()
    };
    assert_eq!(run(w(INT, 10)), "C 00fffffff5");
    assert_eq!(run(w(ATOM, 10)), "C 0000000007");
}

#[test]
fn a_collection_keeps_the_live_and_drops_the_rest() {
    let mut m = machine(program());
    m.spawn(0, &[]).unwrap();
    let hp0 = m.hp;
    m.heap_limit = 1 << 16;
    m.spawn(0, &[]).unwrap();
    // two goal records queued: the collection copies both above hp
    let line = pimnative::gc::collect(&mut m).unwrap();
    let rec = m.hp - m.heap_lo.unwrap();
    assert_eq!(rec, 2 * (hp0 - LOAD - HEAP + 1), "{}", line);
    assert!(line.starts_with(&format!("K gc {} {} {} ", HEAP, 2 * (hp0 - LOAD - HEAP) + HEAP, 2 * (hp0 - LOAD - HEAP) + HEAP)), "{}", line);
    let r = m.run(1_000_000);
    assert!(r.is_ok(), "{:?}", r.err());
    assert_eq!(m.csp.len(), 2);
}

#[test]
fn an_instruction_not_ported_is_refused_loud() {
    let mut code = program();
    code[5] = ins(1, 0, 0, 0);
    let mut m = machine(code);
    m.spawn(0, &[]).unwrap();
    match m.run(1_000_000) {
        Err(Exc::Unimpl(s)) => assert_eq!(s, "not_ported_here at 5"),
        r => panic!("{:?}", r),
    }
}

#[test]
fn a_machine_can_move_to_a_thread() {
    // S4 runs one machine a thread: Machine must be Send, Static Sync
    fn send<T: Send>() {}
    fn sync<T: Sync + Send>() {}
    send::<pimnative::machine::Machine>();
    sync::<pimnative::machine::Static>();
}

/// copy_string_elements/7 (22:D7 r7, 2026-12-26), as ref_ifs_stops.py part
/// 7: a new string, the first one unchanged, the second handed on (the
/// exceptions need a shoen: the reference's test has the refusals)
#[test]
fn copy_string_elements_makes_a_new_string() {
    let code = vec![w(0x22, 0xd7 << 24 | 1 << 16 | 2 << 8 | 3), w(INT, 4 << 24 | 5 << 16 | 6 << 8 | 7),
                    ins(PROCEED, 0, 0, 0)];
    let run = |p1: u32, n: u32, p2: u32| {
        let mut m = machine(code.clone());
        let s1 = m.make_string(16, &[1, 2, 3, 4, 5]).unwrap();
        let s2 = m.make_string(16, &[10, 20, 30]).unwrap();
        m.spawn(0, &[]).unwrap();
        for (r, x) in [(1, s1), (2, w(INT, p1)), (3, w(INT, n)), (4, s2), (5, w(INT, p2))] {
            m.reg[r] = x;
        }
        let ok = m.run(1_000).is_ok() && m.reductions == 1;
        let kept = m.string(s1).unwrap().1 == vec![1, 2, 3, 4, 5];
        let got = if ok { m.string(m.reg[6]).ok().map(|s| s.1) } else { None };
        (got, kept, ok && m.reg[7] == s2)
    };
    assert_eq!(run(0, 3, 0), (Some(vec![10, 20, 30, 4, 5]), true, true));
    assert_eq!(run(3, 2, 1), (Some(vec![1, 2, 3, 20, 30]), true, true));
    assert_eq!(run(5, 0, 3), (Some(vec![1, 2, 3, 4, 5]), true, true));
}

/// string_operation (22:B0) on a vector of four, shifting_string_operation
/// (Kappa-P, 2026-12-26), as ref_ifs_stops.py part 9: elements moved within
/// one string, each read before it is replaced
#[test]
fn string_operation_within_one_string() {
    let run = |op: u32, p1: u32, n: u32, p2: u32| {
        let mut m = machine(vec![w(0x22, 0xb0 << 24 | 1 << 16 | 2 << 8 | 3), w(INT, 4 << 24), ins(PROCEED, 0, 0, 0)]);
        let s = m.make_string(16, &[1, 2, 3, 4, 5]).unwrap();
        let v = m.alloc(4).unwrap();
        for (i, x) in [w(INT, p1), s, w(INT, n), w(INT, p2)].into_iter().enumerate() {
            m.put(v + i as u32, x).unwrap();
        }
        m.spawn(0, &[]).unwrap();
        m.reg[1] = w(INT, op);
        m.reg[2] = w(VECT0 + 8, v);
        let ok = m.run(1_000).is_ok() && m.reductions == 1;
        if ok { Some(m.string(m.reg[3]).unwrap().1) } else { None }
    };
    assert_eq!(run(3, 0, 3, 2), Some(vec![3, 4, 5, 4, 5]));
    assert_eq!(run(3, 2, 3, 0), Some(vec![1, 2, 1, 2, 3]));
    assert_eq!(run(6, 1, 3, 0), Some(vec![1, 3, 1, 7, 5]));
}

/// the guards or/3 (23:EB) and complement/2 (23:ED), 2026-12-26, as
/// ref_ifs_stops.py parts 8 and 6: the values, and a non-integer failing
#[test]
fn or_and_complement() {
    let run = |op: u32, x: W, y: W| {
        let (a, b, c) = if op == OR { (1, 2, 3) } else { (1, 3, 0) };
        let mut m = machine(vec![ins(op, a, b, c), ins(PROCEED, 0, 0, 0)]);
        m.spawn(0, &[]).unwrap();
        m.reg[1] = x;
        m.reg[2] = y;
        let ok = m.run(1_000).is_ok() && m.reductions == 1;
        if ok { Some(m.reg[3]) } else { None }
    };
    let i = |v: i32| w(INT, v as u32);
    assert_eq!(run(OR, i(5), i(3)), Some(i(7)));
    assert_eq!(run(OR, i(0x12340000), i(0x5678)), Some(i(0x12345678)));
    assert_eq!(run(OR, i(1), w(ATOM, 9)), None);
    assert_eq!(run(COMPLEMENT, i(5), i(0)), Some(i(-6)));
    assert_eq!(run(COMPLEMENT, w(ATOM, 9), i(0)), None);
}

/// the heap limit (OURS, pimm.py alloc; ref_merger_inputs.py part 7): an
/// allocation larger than its margin that crosses it asks for the
/// collection, small ones past it end the run
#[test]
fn a_large_copy_crosses_the_heap_limit() {
    let mut m = machine(program());
    m.heap_lo = Some(m.hp);
    m.heap_limit = 100_000;
    let start = m.hp;
    for _ in 0..25 {
        m.alloc(3_800).unwrap();
    }
    assert!(!m.gc_request);
    for n in [32_768, 10, 32_768, 10] {
        m.alloc(n).unwrap();
    }
    assert!(m.gc_request);
    m.alloc(4_000).unwrap();
    assert!(m.alloc(2_000).is_err());
    assert_eq!(m.hp - start, 95_000 + 2 * 32_778 + 4_000);
}

/// a stream read by a goal and by a merger (VPIM f_Unify_MGHOK_HookGrp_Sub,
/// f_WaitMGHOK; ExReps, 2026-12-26), as ref/pimm/ref_two_readers.py cases 1
/// and 2: the goal and the merger's output both have the value
#[test]
fn a_goal_and_a_merger_read_one_stream() {
    for merged_first in [false, true] {
        let mut m = machine(program());
        m.shoen = 0;
        let (v, x, out) = (m.new_var().unwrap(), m.new_var().unwrap(), m.new_var().unwrap());
        let rec = m.alloc(5).unwrap();
        for (i, c) in [out, w(GOAL, 1), w(FPREC, 0), w(INT, 0), w(INT, 0)].into_iter().enumerate() {
            m.put(rec + i as u32, c).unwrap();
        }
        let c = m.alloc(1).unwrap();
        m.put(c, w(MGHOK, rec)).unwrap();
        let wait = |m: &mut pimnative::machine::Machine| {
            let code = m.st.stub_merger_unify;
            let g = m.record(SUSPENDED, code, &[v, x], None).unwrap();
            m.nsusp += 1;
            let at = m.deref(v).v;
            m.hook(g, at).unwrap();
        };
        if merged_first {
            m.unify(v, w(REF | 1, c)).unwrap();
            wait(&mut m);
        } else {
            wait(&mut m);
            m.unify(v, w(REF, c)).unwrap();
        }
        let a = m.alloc(2).unwrap();
        m.put(a, w(INT, 1)).unwrap();
        m.put(a + 1, NIL).unwrap();
        m.unify(v, w(LIST | 1, a)).unwrap();
        // the stub is a goal the tiny machine has no code for: both woken
        // goals are on the ready queue, the waiting one and the merger's
        let mut ready = 0;
        let mut g = m.rq;
        while g != 0 {
            ready += 1;
            g = m.get(g + G_LINK).v;
        }
        assert_eq!((ready, m.nsusp), (2, 0), "merged first: {}", merged_first);
    }
}

/// A reported goal's arguments (2026-12-27, examds's check_uni2/8): more than
/// six are a long vector, tag VECT0 + 14.  Injected, OBSERVED: the tag
/// VECT0 + 2n for any n (the rule before) fails at n = 7, no other test does
#[test]
fn a_reported_argument_vector_of_any_length() {
    for n in [1u32, 6, 7, 8] {
        let mut m = machine(program());
        let words: Vec<W> = (0..n).map(|k| w(INT, 100 + k)).collect();
        let v = m.dl_vector(&words).unwrap();
        assert_eq!(m.vsize(v), Some(n), "{}", n);
        let a = m.vbase(v);
        for k in 0..n {
            assert_eq!(m.get(a + k).v, 100 + k);
        }
    }
}

/// string_operation(3, {Pos1, Str1, Len, Pos2}, ^New, ^_): the shifting
/// form, builtin#move_string_elements's (docs/pimm_semantics.md; RNASA,
/// IFS 95, 2026-12-27).  The elements at Pos2 as they were before the
/// operation, a right and a left shift by one over themselves.
/// Injected, OBSERVED: the second string's position taken as Pos1, and
/// the elements read back from the new string: this test alone fails.
#[test]
fn a_string_shifted_over_itself() {
    for (p1, len, p2, want) in [(2u32, 5, 1, "abbcdefh"), (1, 6, 2, "acdefghh"), (0, 0, 0, "abcdefgh")] {
        let mut m = machine(vec![w(0x22, STRING_OPERATION << 24 | 0 << 16 | 1 << 8 | 2), w(0, 3 << 24),
                                 ins(PROCEED, 0, 0, 0)]);
        let text: Vec<u32> = "abcdefgh".bytes().map(|b| b as u32).collect();
        let old = m.make_string(8, &text).unwrap();
        let v = m.alloc(4).unwrap();
        for (i, x) in [w(INT, p1), old, w(INT, len), w(INT, p2)].into_iter().enumerate() {
            m.put(v + i as u32, x).unwrap();
        }
        m.spawn(0, &[w(INT, 3), w(VECT0 + 2 * 4, v)]).unwrap();
        let r = m.run(100);
        assert!(r.is_ok(), "{:?}", r.err());
        let new = m.r(2);
        assert_eq!(m.need_string(new).unwrap(), (8, want.bytes().map(|b| b as u32).collect::<Vec<_>>()));
        assert_eq!(m.need_string(old).unwrap(), (8, text), "Str1 itself is left as it was");
    }
}

/// The guard's or, and an atom failing the guard.  Injected, OBSERVED:
/// `a | b` made `a ^ b`, and the guard_fail arm made ok(): this test
/// alone fails.
#[test]
fn the_guard_or() {
    let code = || vec![ins16(TRY_ME_ELSE, 0, 2), ins(OR, 0, 1, 2), ins(DISPLAY_CONSOLE, 2, 0, 0), ins(PROCEED, 0, 0, 0),
                       ins(DISPLAY_CONSOLE, 1, 0, 0), ins(PROCEED, 0, 0, 0)];
    for (a, want) in [(w(INT, 0xc), "C 000000000e"), (w(ATOM, 0xc), "C 000000000a")] {
        let mut m = machine(code());
        m.spawn(0, &[a, w(INT, 0xa)]).unwrap();
        let r = m.run(100);
        assert!(r.is_ok(), "{:?}", r.err());
        assert_eq!(m.csp.iter().map(|x| x.1.as_str()).collect::<Vec<_>>(), vec![want]);
    }
}

/// two goals, each printing its number: the first made at PIMOS's top
/// priority, the second below it
fn two_priorities(on: bool) -> Vec<String> {
    let mut m = machine(vec![
        ins16(PUT_INTEGER, 1, 1),
        ins(DISPLAY_CONSOLE, 1, 0, 0),
        ins(PROCEED, 0, 0, 0),
        ins16(PUT_INTEGER, 1, 2),
        ins(DISPLAY_CONSOLE, 1, 0, 0),
        ins(PROCEED, 0, 0, 0),
    ]);
    if on {
        m.prio = Some(Box::new(pimnative::sched::Prio::new()));
    }
    m.spawn(0, &[]).unwrap();
    if let Some(p) = m.prio.as_mut() {
        p.next = Some(0x7fff_ffff);
    }
    m.spawn(3, &[]).unwrap();
    let r = m.run(1_000_000);
    assert!(r.is_ok(), "{:?}", r.err());
    m.csp.iter().map(|(_, l)| l.clone()).collect()
}

#[test]
fn priorities_on_one_pe() {
    // main.rs --priorities (cbcdss, 2026-12-27): the higher goal first,
    // though made first; without them the one LIFO takes the last made
    let (hi, lo) = ("C 0000000001".to_string(), "C 0000000002".to_string());
    assert_eq!(two_priorities(false), vec![lo.clone(), hi.clone()]);
    assert_eq!(two_priorities(true), vec![hi, lo]);
}
