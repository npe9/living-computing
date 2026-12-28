//! pimnative run SNAPDIR [--budget N] [--heap-limit N] [--heap-insurance N] [--size N] [--set-in-place] [--mark-bound] [--trace FILE] [--prio] [--poll N] [--alarms N] [--pipe]
//! pimnative serve   (N PEs: src/serve.rs, ref/native/pe_native.py)
//!
//! Runs a snapshot (ref/native/export_image.py) to its stop.  With
//! --pipe the FEP is ref/native/fep_bridge.py on the other end of
//! stdin/stdout (README "The FEP bridge"); the last stdout line is
//! `DONE {json}`.

use pimnative::device::{Device, NoDevice, PipeDevice};
use pimnative::json::quote;
use pimnative::{play, sched, snapshot};
use std::io::{BufReader, BufWriter, Write};
use std::time::Instant;

fn main() {
    let args: Vec<String> = std::env::args().collect();
    if args.len() == 2 && args[1] == "serve" {
        pimnative::serve::serve();
        return;
    }
    if args.len() == 3 && args[1] == "f32diff" {
        // lines "fn a b want" (fn 4: int_to_f32 of a as i32; want - for
        // None), all hex but fn: the lines whose result differs printed
        let text = std::fs::read_to_string(&args[2]).unwrap();
        let (mut n, mut bad) = (0, 0);
        for l in text.lines() {
            let f: Vec<&str> = l.split(' ').collect();
            let h = |x: &str| u32::from_str_radix(x, 16).unwrap();
            let got = if f[0] == "4" {
                Some(pimnative::float::int_to_f32(h(f[1]) as i32 as i64))
            } else {
                pimnative::float::f32_op(f[0].parse().unwrap(), h(f[1]), h(f[2]))
            };
            let got = got.map(|g| format!("{:x}", g)).unwrap_or("-".into());
            n += 1;
            if got != f[3] {
                bad += 1;
                if bad <= 20 {
                    println!("{} -> {}", l, got);
                }
            }
        }
        println!("f32diff: {} cases, {} differ", n, bad);
        std::process::exit(if bad != 0 { 1 } else { 0 });
    }
    if args.len() < 3 || args[1] != "run" {
        eprintln!("usage: pimnative run SNAPDIR [--budget N] [--heap-limit N] [--heap-insurance N] [--size N] [--set-in-place] [--mark-bound] [--trace FILE] [--prio] [--poll N] [--alarms N] [--pipe]");
        std::process::exit(2);
    }
    let dir = &args[2];
    let (mut budget, mut trace, mut pipe, mut heap_limit, mut insurance) = (u64::MAX, None, false, None, None);
    let mut size: Option<u32> = None;
    let (mut set_in_place, mut mark_bound) = (false, false);
    let (mut prio, mut poll, mut alarms) = (false, 0u64, 0u64);
    let mut i = 3;
    while i < args.len() {
        match args[i].as_str() {
            "--budget" => {
                budget = args[i + 1].parse().unwrap();
                i += 1;
            }
            "--trace" => {
                trace = Some(args[i + 1].clone());
                i += 1;
            }
            "--heap-limit" => {
                heap_limit = Some(args[i + 1].parse().unwrap());
                i += 1;
            }
            // the machine's memory, in cells, larger than the snapshot's
            // (DESQ, IFS No.64, 2026-12-26: its INSTALL asks for 32 M words
            // on each of 4 PEs; OURS on one PE).  The cells added are empty
            "--size" => {
                size = Some(args[i + 1].parse().unwrap());
                i += 1;
            }
            "--set-in-place" => set_in_place = true,
            "--mark-bound" => mark_bound = true,
            // PIM/m's ready-queue priorities (src/sched.rs, row 9) on this
            // one PE too (ExReps, IFS No.6: its PEs poll in a ring under
            // the priority of its I/O; cbcdss, IFS No.69, `--priorities`; OURS, off without the flag)
            "--prio" | "--priorities" => prio = true,
            // how far below the heap limit a collection is asked for, where
            // HEAP_INSURANCE is less than one allocation: PIMOS's unload
            // copies its 16,384-word buffer (8,193 cells) at a store
            // (gpsstap, IFS No.60; OURS, HEAP_INSURANCE without the flag)
            "--heap-insurance" | "--insurance" => {
                insurance = Some(args[i + 1].parse().unwrap());
                i += 1;
            }
            // the device polled after every N goal switches of a run that
            // does not end by itself (src/play.rs; OURS)
            "--poll" => {
                poll = args[i + 1].parse().unwrap();
                i += 1;
            }
            // a run that keeps an alarm armed (src/play.rs ALARMS; OURS)
            "--alarms" => {
                alarms = args[i + 1].parse().unwrap();
                i += 1;
            }
            "--pipe" => pipe = true,
            a => panic!("pimnative: unknown argument {}", a),
        }
        i += 1;
    }
    let dev: Box<dyn Device> = if pipe {
        Box::new(PipeDevice { inp: BufReader::new(std::io::stdin()), out: std::io::stdout(), commands: 0 })
    } else {
        Box::new(NoDevice)
    };
    let t0 = Instant::now();
    let mut m = snapshot::load(dir, dev);
    let tload = t0.elapsed().as_secs_f64();
    m.budget = budget;
    m.set_in_place = set_in_place;
    m.mark_bound = mark_bound;
    if let Some(n) = size {
        assert!(n >= m.size, "pimnative: --size {} is less than the snapshot's {}", n, m.size);
        m.mem.resize(n as usize, 0);
        m.size = n;
    }
    if let Some(h) = heap_limit {
        m.heap_limit = h;
    }
    if let Some(h) = insurance {
        m.heap_insurance = h;
    }
    if let Some(f) = trace {
        m.tr = Some(Box::new(BufWriter::with_capacity(1 << 22, std::fs::File::create(f).unwrap())));
    }
    let (i0, r0, s0) = (m.instructions, m.reductions, m.steps);
    let t1 = Instant::now();
    if prio {
        m.prio_setup();
    }
    let out = play::play(&mut m, poll, alarms);
    let trun = t1.elapsed().as_secs_f64();
    m.tr = None;
    let csp: Vec<String> = m.csp.iter().map(|(n, l)| format!("[{},{}]", n, quote(l))).collect();
    let dls: Vec<String> = m.dls.iter().map(|(n, l)| format!("[{},{}]", n, quote(l))).collect();
    let gcs: Vec<String> = m.gc_lines.iter().map(|l| quote(l)).collect();
    let ev: Vec<String> = out.events.iter().map(|n| n.to_string()).collect();
    let line = format!(
        "DONE {{\"stop\":{},\"instructions\":{},\"events\":[{}],\"csp\":[{}],\"deadlocks\":[{}],\"gc\":[{}],\"reductions_machine\":{},\"steps\":{},\"load_s\":{:.3},\"run_s\":{:.3}}}",
        quote(&out.stop), m.instructions - i0, ev.join(","), csp.join(","), dls.join(","), gcs.join(","),
        m.reductions - r0, m.steps - s0, tload, trun);
    let so = std::io::stdout();
    let mut so = so.lock();
    so.write_all(line.as_bytes()).unwrap();
    so.write_all(b"\n").unwrap();
    so.flush().unwrap();
}
