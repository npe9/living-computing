//! fuzz_emu BATCH RESULT [model] -- run every program of BATCH on the
//! emulator of stretch/emu (its own source files, unchanged) and write the same
//! records as fuzz_model.cpp.  It follows the manual, as `stretch-emu` does with
//! `manual`; with `model` it follows the model where the two are known to
//! differ (docs/model_vs_manual.md), and a program whose two runs are not the
//! same has met such a case.  FZ_TRACE=1 traces every instruction.
#![allow(dead_code)]
// fuzz_plant.py builds a copy of this directory beside a copy of emu/ instead.
#[path = "../../../../emu/src/decode.rs"]
mod decode;
#[path = "../../../../emu/src/exec.rs"]
mod exec;
#[path = "../../../../emu/src/fp.rs"]
mod fp;
#[path = "../../../../emu/src/io.rs"]
mod io;
#[path = "../../../../emu/src/machine.rs"]
mod machine;
#[path = "../../../../emu/src/vfl.rs"]
mod vfl;

use machine::{Machine, Stop, UNWRITTEN};

fn main() {
    let a: Vec<String> = std::env::args().collect();
    let b = std::fs::read(&a[1]).expect("batch");
    let manual = a.get(3).map_or(true, |s| s != "model");
    let trace = std::env::var_os("FZ_TRACE").is_some();
    let mut p = 0;
    let mut out: Vec<u8> = Vec::new();
    while p < b.len() {
        let u32_ = |p: &mut usize| { let v = u32::from_le_bytes(b[*p..*p + 4].try_into().unwrap()); *p += 4; v };
        let (id, n, start, _clocks, cap) = (u32_(&mut p), u32_(&mut p), u32_(&mut p), u32_(&mut p), u32_(&mut p));
        let mut m = Machine::new();
        m.manual = manual;
        m.trace = trace;
        for _ in 0..n {
            let w = u32_(&mut p);
            m.load(w, u64::from_le_bytes(b[p..p + 8].try_into().unwrap()));
            p += 8;
        }
        m.pc = start;
        let r = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| m.run(cap as u64)));
        let status: u32 = match r { Ok(Stop::Halt) => 0, Ok(Stop::Waiting(_)) => 3, Ok(_) => 1, Err(_) => 2 };
        // Only fuzz_cpu.py's KNOWN copy says these.
        let flags = m.notes.iter().map(|n| match n.as_str() { "NOT A DIGIT" => 1, "LONG TRANSMIT" => 2, "FETCH 11" => 4, "READS 1" => 8, "T 31 32" => 16, _ => 0 }).fold(0u32, |a, b| a | b);
        let ch: Vec<(u32, u64)> = m.mem.iter().enumerate().filter(|x| *x.1 != UNWRITTEN).map(|x| (x.0 as u32, *x.1)).collect();
        for v in [id, status, m.pc, m.enabled as u32 | flags << 8, m.steps as u32, ch.len() as u32] { out.extend(v.to_le_bytes()); }
        for (i, v) in m.r.iter().enumerate() { out.extend((if i == 1 { v & !0xf_ffff_ffff } else { *v }).to_le_bytes()); }
        for (w, v) in ch { out.extend(w.to_le_bytes()); out.extend(v.to_le_bytes()); }
        if trace { for n in &m.notes { eprintln!("NOTE {n}"); } }
    }
    std::fs::write(&a[2], out).expect("result");
}
