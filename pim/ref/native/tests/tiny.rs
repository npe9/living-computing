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
const OR: u32 = 235; // 23:EB, the guard's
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
                    (SUBTRACT, "subtract"), (JUMP, "jump"), (OR, "or"), (1, "not_ported_here")] {
        if !key.is_empty() {
            key.push(',');
        }
        key.push_str(&format!("\"35:{}\":\"{}\"", op, n));
    }
    key.push_str(&format!(",\"34:{}\":\"string_operation\"", STRING_OPERATION));
    let names = json::parse(&format!("{{\"key\":{{{}}},\"atom\":{{}},\"functions\":{{}},\"optab\":{{}}}}", key));
    let mut stubs = String::from("\"apply\":{\"addr\":5000,\"dirs\":\"\",\"words\":0,\"fn\":null},\"$unify_step\":{\"addr\":5000,\"dirs\":\"\",\"words\":0,\"fn\":null},\"$merger_unify\":{\"addr\":5000,\"dirs\":\"\",\"words\":0,\"fn\":null}");
    stubs.push_str(",\"string_operation\":{\"addr\":5000,\"dirs\":\"iioo\",\"words\":0,\"fn\":null}");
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
