//! stretch-emu: a functional IBM 7030 emulator.  A DEVELOPMENT AID, NOT A
//! VERDICT: the Bluespec suite is the oracle.  It models no time and prints
//! no cycle counts.
//!
//! Input (stdin, one item a line; run_deck.py writes it):
//!   word ADDR HEX / start HALFWORD / cap N / trace / manual / waitio
//!   stopat HALFWORD N / opsig HALFWORD CHANNEL [UNIT] / tapeready MASK
//!   reader I HEX / tape I HEX / switch I HEX
//!   check ADDR HEX LABEL / pcheck I HEX LABEL / tcheck I HEX LABEL
//!   pc HALFWORD / dump FIRST COUNT
//! Exit: 0 all checks pass, 1 a check failed or no halt, 2 bad input,
//! 3 the program needs something this emulator does not have.

mod decode;
mod exec;
mod fp;
mod io;
mod machine;
mod vfl;

use machine::{Machine, Stop};
use std::io::Read;

fn check(label: &str, got: u64, want: u64) -> bool {
    if got == want { println!("PASS {label} = {got} (0x{got:x})"); }
    else { println!("FAIL {label} = {got} (0x{got:x}), expected {want} (0x{want:x})"); }
    got == want
}

fn main() {
    let mut text = String::new();
    if std::io::stdin().read_to_string(&mut text).is_err() { std::process::exit(2); }
    let mut m = Machine::new();
    let mut cap = 20_000_000u64;
    let mut after: Vec<Vec<&str>> = Vec::new();
    for l in text.lines() {
        let t: Vec<&str> = l.splitn(4, ' ').collect();
        let bad = || -> ! { eprintln!("stretch-emu: bad input line: {l}"); std::process::exit(2) };
        let dec = |i: usize| -> u64 { t.get(i).and_then(|s| s.parse().ok()).unwrap_or_else(|| bad()) };
        let hex = |i: usize| -> u64 { t.get(i).and_then(|s| u64::from_str_radix(s, 16).ok()).unwrap_or_else(|| bad()) };
        let slot = |n: usize| -> usize { let i = dec(1) as usize; if i >= n { bad() } i };
        match t[0] {
            "word" => m.load(dec(1) as u32, hex(2)),
            "start" => m.pc = dec(1) as u32,
            "cap" => cap = dec(1),
            "trace" => m.trace = true,
            "manual" => m.manual = true,
            "waitio" => m.wait_io = true,
            "stopat" => m.stop_at = Some((dec(1) as u32, dec(2) as u32)),
            "opsig" => { let u = if t.len() > 3 { Some(dec(3) as u32) } else { None };
                m.opsig.push((dec(1) as u32, dec(2) as u32, u)) }
            "tapeready" => m.io.tape_ready = dec(1) as u32,
            "reader" => { let i = slot(32); m.io.reader[i] = hex(2) }
            "tape" => { let i = slot(m.io.tape.len()); m.io.tape[i] = hex(2) }
            "switch" => { let i = slot(3); m.io.switches[i] = hex(2) }
            "check" => { dec(1); hex(2); after.push(t) }
            "pcheck" => { slot(32); hex(2); after.push(t) }
            "tcheck" => { slot(m.io.tape.len()); hex(2); after.push(t) }
            "pc" | "dump" => { dec(1); after.push(t) }
            _ => bad(),
        }
    }
    let stop = m.run(cap);
    for n in &m.notes { println!("NOTE {n}"); }
    let mut fails = 0;
    match stop {
        Stop::Halt => {}
        Stop::StopAt => println!("STOPPED DELIBERATELY at half-word {} -- the checks below read MID-EXECUTION state", m.pc),
        Stop::Cap => {
            println!("FAIL: step cap ({cap} instructions) reached without halting (at half-word {}) -- checks below run against mid-execution state", m.pc);
            fails += 1;
        }
        Stop::Unsupported(w) => {
            println!("UNSUPPORTED {w}, at half-word {} ({}.{})", m.pc, m.pc >> 1, if m.pc & 1 == 1 { "32" } else { "00" });
            std::process::exit(3);
        }
    }
    for t in &after {
        let n: u32 = t[1].parse().unwrap();
        let label = t.get(3).copied().unwrap_or("");
        let want = |i: usize| u64::from_str_radix(t[i], 16).unwrap();
        let ok = match t[0] {
            "check" => check(label, m.read(n), want(2)),
            "pcheck" => check(label, m.io.printer[n as usize], want(2)),
            "tcheck" => check(label, m.io.tape[n as usize], want(2)),
            "pc" => check("PC (half-word address)", m.pc as u64, n as u64),
            _ => { for a in n..n + t[2].parse::<u32>().unwrap_or(0) { println!("MEMDUMP {a} {:016x}", m.read(a)); } true }
        };
        fails += !ok as u32;
    }
    eprintln!("stretch-emu: {} instructions (no time is modelled)", m.steps);
    if fails == 0 { println!("ALL TESTS PASSED"); } else { println!("{fails} TEST(S) FAILED"); }
    std::process::exit((fails != 0) as i32);
}
