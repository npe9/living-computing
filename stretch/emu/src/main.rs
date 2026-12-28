//! stretch-emu: a functional IBM 7030 emulator.  A DEVELOPMENT AID, NOT A
//! VERDICT: the Bluespec suite is the oracle.  It prints no cycle counts; a
//! "step" here is an INSTRUCTION, and so is a tick of its interval timer.
//!
//! Input (stdin, or the file named by the one argument; one item a line;
//! run_deck.py, bench_tb.py and run_job.py write it).  HW is a half-word
//! address, NTH an arrival count.
//!   word ADDR HEX / image PATH (gen_tb.py's FASTLOAD file) / start HW / ipl
//!   cap N / timer N (instructions to an oscillator pulse) / trace / manual
//!   waitio / log (the model's own report lines) / host (host_tape.c's reels
//!   and disk, from its environment variables) / skipped TEXT
//!   stopat HW[,HW...] NTH / pclog FIRST LAST / pctrail / optrail
//!   rewindcs: accepted, no effect (a REWIND always ends with the unit's channel signal)
//!   tapemarks: a tape mark ends a READ, and SPACE BLOCK (the manual; not the model)
//!   opsig HW CHANNEL [UNIT [NTH]] / tapeready MASK / reader I HEX
//!   readerdeck PATH FIRST_N / refill HW NTH FIRST N [quiet: no channel signal] / hopper PATH
//!   iplat HW CHANNEL: INITIAL PROGRAM LOAD, then that unit's channel signal; if the
//!     program hangs in a READ of the keyboard before HW, there
//!   key HW NTH NAME / type HW NTH HEX,HEX.. / setswitch HW NTH I HEX
//!   tape I HEX / switch I HEX / neutral HEX
//!   loadstate PATH / savestate PATH / savereel UNIT PATH
//!   check ADDR HEX LABEL / pcheck I HEX LABEL / ccheck I HEX LABEL
//!   tcheck I HEX LABEL / lamp WHAT HEX LABEL / consoledump N
//!   dump FIRST COUNT / pc HW / lastpc HW
//! Exit: 0 all checks pass, 1 a check failed or no halt, 2 bad input.
//! (run_deck.py's 3, UNSUPPORTED, is decided before this program is run.)

mod decode;
mod exec;
mod fp;
mod io;
mod machine;
mod state;
mod vfl;

use machine::{Act, Machine, Stop, Watch};
use std::io::{Read, Write};

fn check(label: &str, got: u64, want: u64) -> bool {
    if got == want { println!("PASS {label} = {got} (0x{got:x})"); }
    else { println!("FAIL {label} = {got} (0x{got:x}), expected {want} (0x{want:x})"); }
    got == want
}

fn bad(l: &str, why: &str) -> ! { eprintln!("stretch-emu: bad input line: {l} {why}"); std::process::exit(2) }

fn hex_words(path: &str, l: &str) -> Vec<u128> {
    let t = std::fs::read_to_string(path).unwrap_or_else(|e| bad(l, &e.to_string()));
    t.lines().map(|w| u128::from_str_radix(w, 16).unwrap_or_else(|e| bad(l, &e.to_string()))).collect()
}

fn main() {
    let mut text = String::new();
    let r = match std::env::args().nth(1) {
        Some(p) => std::fs::read_to_string(p).map(|t| text = t),
        None => std::io::stdin().read_to_string(&mut text).map(|_| ()),
    };
    if let Err(e) = r { eprintln!("stretch-emu: {e}"); std::process::exit(2); }
    let mut m = Machine::new();
    let mut cap = 20_000_000u64;
    let (mut ipl, mut pc_trail, mut op_trail) = (false, false, false);
    let mut after: Vec<Vec<&str>> = Vec::new();
    for l in text.lines().filter(|l| !l.is_empty()) {
        let t: Vec<&str> = l.splitn(4, ' ').collect();
        let w: Vec<&str> = l.split(' ').collect();
        let dec = |i: usize| -> u64 { w.get(i).and_then(|s| s.parse().ok()).unwrap_or_else(|| bad(l, "")) };
        let hex = |i: usize| -> u64 { w.get(i).and_then(|s| u64::from_str_radix(s, 16).ok()).unwrap_or_else(|| bad(l, "")) };
        let slot = |n: usize| -> usize { let i = dec(1) as usize; if i >= n { bad(l, "") } i };
        let path = || l.split_once(' ').map_or_else(|| bad(l, ""), |x| x.1);
        let mut watch = |hw: u64, nth: u64, act: Act| m.watch.push(Watch { hw: hw as u32, nth: nth as u32, hits: 0, act });
        match t[0] {
            "word" => m.load(dec(1) as u32, hex(2)),
            "image" => for e in hex_words(path(), l) { m.load((e >> 64) as u32, e as u64) },
            "start" => m.pc = dec(1) as u32,
            "ipl" => ipl = true,
            "cap" => cap = dec(1),
            "timer" => m.set_osc(dec(1)),
            "trace" => m.trace = true,
            "manual" => m.manual = true,
            "rewindcs" => {}   // the default since 2026-12-26
            "tapemarks" => m.io.tape_marks = true,
            "waitio" => m.wait_io = true,
            "log" => { m.log = true; m.io.log = true; }
            "host" => m.io.mount_host(),
            "skipped" => println!("SKIPPED {}", path()),
            "pctrail" => { pc_trail = true; m.armed = true; }
            "optrail" => op_trail = true,
            "stopat" => {
                let hw = w.get(1).map(|s| s.split(',').map(str::parse).collect::<Result<Vec<u32>, _>>());
                m.stop_at.push((hw.and_then(Result::ok).unwrap_or_else(|| bad(l, "")), dec(2) as u32, 0));
            }
            "pclog" => m.pc_log.push((dec(1) as u32, dec(2) as u32)),
            "opsig" => watch(dec(1), if w.len() > 4 { dec(4) } else { 1 },
                Act::Signal(dec(2) as u32, if w.len() > 3 { Some(dec(3) as u32 & 7) } else { None })),
            "iplat" => { watch(dec(1), 1, Act::Ipl(dec(2) as u32)); m.ipl_at = Some(dec(2) as u32); }
            "key" => match w.get(3) {
                Some(&k) if ["SIGNAL", "ENTER", "END", "ERASE"].contains(&k) => watch(dec(1), dec(2), Act::Key(k.into())),
                _ => bad(l, ""),
            },
            "type" => {
                let c = w.get(3).map(|s| s.split(',').map(|c| u8::from_str_radix(c, 16)).collect::<Result<Vec<_>, _>>());
                watch(dec(1), dec(2), Act::Type(c.and_then(Result::ok).unwrap_or_else(|| bad(l, ""))));
            }
            "setswitch" => watch(dec(1), dec(2), Act::Switch((dec(3) as usize).min(2), hex(4))),
            "refill" => {
                if dec(4) > 32 || dec(3) + dec(4) > m.deck.len() as u64 { bad(l, "is past the deck or the reader's 32 words"); }
                watch(dec(1), dec(2), Act::Refill(dec(3) as usize, dec(4) as usize, w.get(5) != Some(&"quiet")));
            }
            "readerdeck" => {
                let (p, n) = path().rsplit_once(' ').unwrap_or_else(|| bad(l, ""));
                m.deck = hex_words(p, l).iter().map(|w| *w as u64).collect();
                let n: usize = n.parse().ok().filter(|n| *n <= 32 && *n <= m.deck.len()).unwrap_or_else(|| bad(l, ""));
                m.io.reader[..n].copy_from_slice(&m.deck[..n]);
            }
            "hopper" => {
                // A deck of any length, and nothing after its last card: EE.
                m.io.reader = hex_words(path(), l).iter().map(|w| *w as u64).collect();
                m.io.reader_pos = 0;
            }
            "tapeready" => m.io.tape_ready = dec(1) as u32,
            "reader" => { let i = slot(m.io.reader.len()); m.io.reader[i] = hex(2) }
            "tape" => { let i = slot(m.io.reel().img.len()); m.io.reel().img[i] = hex(2) }
            "switch" => { let i = slot(3); m.io.switches[i] = hex(2) }
            "neutral" => m.io.con.neutral = hex(1),
            "loadstate" => if let Err(e) = state::load(&mut m, path()) { bad(l, &e) },
            "check" => { dec(1); hex(2); after.push(t) }
            "pcheck" => { slot(32); hex(2); after.push(t) }
            "ccheck" => { slot(256); hex(2); after.push(t) }
            "tcheck" => { slot(m.io.reel().img.len()); hex(2); after.push(t) }
            "lamp" => { hex(2); after.push(t) }
            "savereel" => { slot(8); after.push(t) }
            "savestate" => { path(); after.push(t) }
            "lastpc" => { dec(1); m.armed = true; after.push(t) }
            "pc" | "dump" | "consoledump" => { dec(1); after.push(t) }
            _ => bad(l, ""),
        }
    }
    let r = if ipl { m.ipl() } else { Ok(()) };
    let stop = match r { Ok(()) => m.run(cap), Err(s) => s };
    for n in &m.notes { println!("NOTE {n}"); }
    let mut fails = 0;
    match stop {
        Stop::Halt => if m.log { println!("HALTED at half-word {} ({:06o}.{})", m.pc, m.pc >> 1, if m.pc & 1 == 1 { "40" } else { "00" }) },
        Stop::StopAt => println!("STOPPED DELIBERATELY at half-word {} after {} steps (instructions, not clocks) -- the checks below read MID-EXECUTION state", m.pc, m.steps),
        Stop::Cap => {
            println!("FAIL: step cap ({cap} instructions) reached without halting (at half-word {}) -- checks below run against mid-execution state", m.pc);
            fails += 1;
        }
        Stop::Waiting(w) => {
            println!("FAIL: {w} (at half-word {}) -- checks below run against mid-execution state", m.pc);
            fails += 1;
        }
    }
    if pc_trail { println!("PC TRAIL: last non-zero half-word address {}, after {} steps (instructions)", m.last_nonzero, m.steps); }
    if op_trail {
        match m.op_trail {
            (0, ..) => println!("OP TRAIL: operation invalid never set"),
            (n, pc, s, last) => println!("OP TRAIL: operation invalid raised {n} times; first at half-word address {pc} after {s} steps (instructions), last at {last}"),
        }
    }
    for t in &after {
        let n: u32 = t[1].parse().unwrap_or(0);
        let label = t.get(3).copied().unwrap_or("");
        let want = |i: usize| u64::from_str_radix(t[i], 16).unwrap();
        let ok = match t[0] {
            "check" => check(label, m.read(n), want(2)),
            "pcheck" => check(label, m.io.printer[n as usize], want(2)),
            "ccheck" => check(label, m.io.paper(n as usize), want(2)),
            "tcheck" => check(label, m.io.reel().img[n as usize], want(2)),
            "lamp" => {
                let c = &m.io.con;
                check(label, match t[1] {
                    "keylights" => m.io.key_lights(),
                    "display" => c.display,
                    "binlights" => c.bin as u64,
                    "wait" => c.wait as u64,
                    "enter" => c.active as u64,
                    "reserved" => c.reserved as u64,
                    "check" => c.check as u64,
                    "gongs" => c.gongs as u64,
                    "kbd" => c.enabled as u64,
                    w => { eprintln!("stretch-emu: no lamp {w}"); std::process::exit(2) }
                }, want(2))
            }
            "pc" => check("PC (half-word address)", m.pc as u64, n as u64),
            "lastpc" => check("last non-zero PC (half-word address)", m.last_nonzero as u64, n as u64),
            "consoledump" => { for i in 0..n { println!("CONSOLE {i} {:016x}", m.io.paper(i as usize)); } true }
            "savestate" | "savereel" => {
                let r = if t[0] == "savestate" { state::save(&m, &t[1..].join(" ")) } else {
                    m.io.tape_unit = n;
                    std::fs::write(t[2..].join(" "), m.io.reel().img.iter().flat_map(|w| w.to_be_bytes()).collect::<Vec<u8>>())
                };
                if let Err(e) = r { println!("FAIL: {}: {e}", t.join(" ")); false } else { true }
            }
            _ => {
                let mut o = std::io::BufWriter::new(std::io::stdout().lock());
                for a in n..n + t[2].parse::<u32>().unwrap_or(0) { let _ = writeln!(o, "MEMDUMP {a} {:016x}", m.read(a)); }
                true
            }
        };
        fails += !ok as u32;
    }
    eprintln!("stretch-emu: {} instructions (no time is modelled)", m.steps);
    if fails == 0 { println!("ALL TESTS PASSED"); } else { println!("{fails} TEST(S) FAILED"); }
    m.io.save_disk();
    std::process::exit((fails != 0) as i32);
}
