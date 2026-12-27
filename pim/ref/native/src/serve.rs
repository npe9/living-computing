//! `pimnative serve`: N-PE Systems held for ref/native/pe_native.py
//! (OURS, S3).  One command a line on stdin, one answer line on stdout;
//! while a run is on, PE 0's FEP requests (README "The FEP bridge") go
//! out on the same pipe and are answered before the run's own answer.
//!
//!   BASE key dir             a base (sysio.rs) loaded         -> OK
//!   PUT id dir               dir/put.json, put.bin applied;
//!                            "new" in it makes System id      -> OK
//!   RUN id dir quota limit rounds|-
//!                            pimm_pe.System.run               -> RAN
//!   DRIVE id dir quota limit m5_boot.boot's loop (run, PE 0's
//!                            SCSI poll, alarms, the FEP's next
//!                            scripted event)                  -> RAN
//!   TRACE id path|- [pre]    the whole trace of every PE to path,
//!                            each line after "PREk " (k the PE) -> OK
//!   GO id dir quota limit [console|bg|poll=N]
//!                            DRIVE with no pre-copy and no get:
//!                            dir/go.json, a summary (S5), and
//!                            "console": each PE's display_console
//!                            C/S lines new since the last GO  -> RAN
//!                            console: may leave off while a job runs,
//!                            PIMOS waiting for a line; bg: goes on with
//!                            it until told (threads.rs Leave);
//!                            poll=N: `drive`'s POLL (psi/native_pim.py)
//!                            slice:R: as DRIVE, but left after R
//!                            rounds of the PEs (quota switches each)
//!                            though they are busy, the SCSI polled
//!                            after each round; stop is `slice` then
//!                            (psi/native_system.py)           -> RAN
//!   STAT id dir              that summary, no drive           -> OK
//!   FREE id                  System id forgotten              -> OK
//!
//! RAN's dir gets get.json and get.bin (sysio.rs); the line is `RAN`.

use crate::device::{Device, NoDevice, ShareDevice};
use crate::json::{self, J};
use crate::machine::*;
use crate::pe::System;
use crate::sysio::{self, Base, Pre};
use std::collections::HashMap;
use std::io::{BufRead, BufReader, BufWriter, Write};
use std::sync::{Arc, Mutex};
use std::time::Instant;

type Io = Arc<Mutex<(BufReader<std::io::Stdin>, std::io::Stdout)>>;

/// A line-prefixed writer into one shared trace file
pub struct PrefixWriter {
    pub inner: Arc<Mutex<BufWriter<std::fs::File>>>,
    pub prefix: Vec<u8>,
    pub at_start: bool,
}

impl Write for PrefixWriter {
    fn write(&mut self, buf: &[u8]) -> std::io::Result<usize> {
        let mut g = self.inner.lock().unwrap();
        for line in buf.split_inclusive(|c| *c == b'\n') {
            if self.at_start {
                g.write_all(&self.prefix)?;
            }
            g.write_all(line)?;
            self.at_start = line.ends_with(b"\n");
        }
        Ok(buf.len())
    }
    fn flush(&mut self) -> std::io::Result<()> {
        self.inner.lock().unwrap().flush()
    }
}

/// Run f, a panic (a memory cell never written: Exc::Fatal) caught as
/// its error
pub fn catch<T>(f: impl FnOnce() -> R<T>) -> R<T> {
    match std::panic::catch_unwind(std::panic::AssertUnwindSafe(f)) {
        Ok(r) => r,
        Err(p) => Err(match p.downcast::<Exc>() {
            Ok(e) => *e,
            Err(p) => match p.downcast::<String>() {
                Ok(s) => Exc::Fatal(format!("native panic: {}", s)),
                Err(p) => match p.downcast::<&str>() {
                    Ok(s) => Exc::Fatal(format!("native panic: {}", s)),
                    Err(_) => Exc::Fatal("native panic".into()),
                },
            },
        }),
    }
}

/// m5_boot.boot's loop (m6_mgtpn.drive): the System run to quiescence;
/// then PE 0's waiting SCSI commands given the FEP again; else every
/// armed alarm moved to; else the FEP's next scripted event
///
/// POLL (0: none; the round-robin's only, OURS): a System whose goals never
/// all wait still talks to the FEP: after every POLL rounds PE 0's SCSI
/// commands are given it again and the bridge is told (`Device::poll`),
/// as src/play.rs run_polled does on one PE
pub fn drive(sys: &mut System, quota: u64, limit: u64, poll: u64) -> R<String> {
    if sys.threads {
        if sys.rng.is_some() {
            return unimpl("threads: a seeded schedule is the round-robin's only");
        }
        return crate::threads::run(sys, limit, true).map(|x| x.1.unwrap());
    }
    let mut skips = 0;
    loop {
        if poll != 0 && !sys.threads {
            while sys.run(quota, limit, Some(poll))?.iter().any(|x| *x != 0) {
                sys.pes[0].scsi_poll()?;
                sys.pes[0].dev.poll()?;
            }
        }
        sys.run(quota, limit, None)?;
        if sys.rng.is_some() {
            // S4: the seeded schedule checks WEC at each quiescence, as
            // the threads do (the oracle order, rng None, does not)
            sys.ctx.quiescences += 1;
            sys.ctx.wec_checks += 1;
            let bad = crate::threads::wec_check_system(sys);
            if !bad.is_empty() {
                return Err(Exc::Fatal(format!("WEC not conserved at quiescence: {}", bad[..bad.len().min(5)].join("; "))));
            }
        }
        if sys.pes[0].scsi_poll()? != 0 {
            skips = 0;
            continue;
        }
        let armed: Vec<usize> = (0..sys.n()).filter(|k| sys.pes[*k].alarm_var.is_some()).collect();
        if !armed.is_empty() {
            skips += 1;
            if skips > 100 {
                return unimpl("100 alarms in a row with nothing else to do");
            }
            for k in armed {
                sys.pes[k].alarm_skip();
            }
            continue;
        }
        skips = 0;
        if !sys.pes[0].dev.idle()? {
            break;
        }
    }
    let n: i64 = sys.pes.iter().map(|m| m.nsusp).sum();
    Ok(format!("nothing left to run, {} goals waiting", n))
}

/// drive, left after `rounds` rounds of the PEs though they are busy: for a
/// program that never waits (seqanal's search, IFS No.68, 2026-12-27, OURS),
/// whose packets for the PSI would else stay here for ever.  The SCSI is
/// polled after each round, as the threads' PE 0 polls it while it runs
/// (threads.rs), so the FEP's answers come in meanwhile.  The round-robin
/// scheduler only
fn drive_slice(sys: &mut System, quota: u64, limit: u64, rounds: u64) -> R<String> {
    if sys.threads || sys.rng.is_some() {
        return unimpl("GO slice: the deterministic round-robin's only");
    }
    let mut skips = 0;
    for _ in 0..rounds {
        let ran: u64 = sys.run(quota, limit, Some(1))?.iter().sum();
        let polled = sys.pes[0].scsi_poll()? != 0;
        if ran != 0 || polled || !sys.queues_empty() {
            skips = 0;
            continue;
        }
        // quiet: as drive, the alarms, then the typed lines; never drive
        // itself, whose run would not come back
        let armed: Vec<usize> = (0..sys.n()).filter(|k| sys.pes[*k].alarm_var.is_some()).collect();
        if !armed.is_empty() {
            skips += 1;
            if skips > 100 {
                return unimpl("100 alarms in a row with nothing else to do");
            }
            for k in armed {
                sys.pes[k].alarm_skip();
            }
            continue;
        }
        skips = 0;
        if !sys.pes[0].dev.idle()? {
            let n: i64 = sys.pes.iter().map(|m| m.nsusp).sum();
            return Ok(format!("nothing left to run, {} goals waiting", n));
        }
    }
    Ok("slice".to_string())
}

/// GO's summary (S5): cumulative counters of the System, per PE and
/// whole; demo.py takes differences between goals
fn summary(sys: &System) -> String {
    let per = |f: &dyn Fn(&Machine) -> String| {
        format!("[{}]", sys.pes.iter().map(|m| f(m)).collect::<Vec<_>>().join(","))
    };
    let stale: i64 = sys.pes.iter()
        .map(|m| m.p().paths.iter().filter(|(k, _)| k.as_str() == STALE_PATH).map(|(_, v)| *v).sum::<i64>())
        .sum();
    let c = &sys.ctx;
    format!("\"reductions\":{},\"instructions\":{},\"nsusp\":{},\"collections\":{},\"heap_limit\":{},\
             \"anomalies\":{},\"anomalies_first\":[{}],\"sent\":{},\"quiescences\":{},\"wec_checks\":{},\"stale\":{},\"threads\":{}",
            per(&|m| m.reductions.to_string()), per(&|m| m.instructions.to_string()),
            per(&|m| m.nsusp.to_string()), per(&|m| m.p().collections.to_string()),
            per(&|m| m.heap_limit.to_string()),
            c.anomalies.len(), c.anomalies.iter().take(3).map(|x| x.json()).collect::<Vec<_>>().join(","),
            format!("[{}]", c.sent.iter().map(|(k, v)| format!("[{},{}]", k, v)).collect::<Vec<_>>().join(",")), c.quiescences, c.wec_checks, stale, sys.threads)
}

/// src/machine.rs bind_base's path name for S4's stale-hook fix
const STALE_PATH: &str = "a stale hook of a parked goal wakes nothing";

fn reply(io: &Io, s: &str) {
    let mut g = io.lock().unwrap();
    g.1.write_all(s.as_bytes()).unwrap();
    g.1.write_all(b"\n").unwrap();
    g.1.flush().unwrap();
}

fn read_json(path: &str) -> J {
    json::parse(&std::fs::read_to_string(path).unwrap_or_else(|e| panic!("{}: {}", path, e)))
}

pub fn serve() {
    let io: Io = Arc::new(Mutex::new((BufReader::new(std::io::stdin()), std::io::stdout())));
    let mut bases: HashMap<String, Base> = HashMap::new();
    let mut systems: HashMap<String, System> = HashMap::new();
    // GO's cursor into each PE's display_console lines (m.csp), by
    // System id (OURS: demo.py --shell prints them, row 14)
    let mut seen: HashMap<String, Vec<usize>> = HashMap::new();
    loop {
        let mut line = String::new();
        {
            let mut g = io.lock().unwrap();
            if g.0.read_line(&mut line).unwrap() == 0 {
                return;
            }
        }
        let f: Vec<&str> = line.trim_end().split(' ').collect();
        match f[0] {
            "BASE" => {
                bases.insert(f[1].to_string(), sysio::load_base(f[2]));
                reply(&io, "OK");
            }
            "PUT" => {
                let dir = f[2];
                let j = read_json(&format!("{}/put.json", dir));
                let bin = std::fs::read(format!("{}/put.bin", dir)).unwrap();
                let nj = j.get("new");
                if !nj.is_null() {
                    let base = &bases[nj.get("base").s()];
                    let mods: Vec<Option<u32>> = nj.get("mods").arr().iter()
                        .map(|x| if x.is_null() { None } else { Some(x.u() as u32) }).collect();
                    let sys = sysio::new_system(base, nj.get("n").u() as usize, &mods);
                    systems.insert(f[1].to_string(), sys);
                }
                let sys = systems.get_mut(f[1]).expect("PUT: no such System");
                sysio::apply_put(sys, &j, &bin);
                for (k, pj) in j.get("pes").arr().iter().enumerate() {
                    let fep = pj.get("fep").b();
                    let m = &mut sys.pes[k];
                    m.dev = if fep {
                        Box::new(ShareDevice { io: io.clone(), commands: 0 }) as Box<dyn Device>
                    } else {
                        Box::new(NoDevice)
                    };
                }
                reply(&io, "OK");
            }
            "TRACE" => {
                let sys = systems.get_mut(f[1]).expect("TRACE: no such System");
                if f[2] == "-" {
                    for m in sys.pes.iter_mut() {
                        if let Some(t) = m.tr.as_mut() {
                            t.flush().unwrap();
                        }
                        m.tr = None;
                    }
                } else {
                    let file = std::fs::OpenOptions::new().create(true).append(true).open(f[2]).unwrap();
                    let inner = Arc::new(Mutex::new(BufWriter::with_capacity(1 << 22, file)));
                    for (k, m) in sys.pes.iter_mut().enumerate() {
                        m.tr = Some(Box::new(PrefixWriter { inner: inner.clone(), prefix: format!("{}{} ", f.get(3).copied().unwrap_or(""), k).into_bytes(), at_start: true }));
                    }
                }
                reply(&io, "OK");
            }
            "RUN" | "DRIVE" => {
                let sys = systems.get_mut(f[1]).expect("RUN: no such System");
                let dir = f[2];
                let quota: u64 = f[3].parse().unwrap();
                let limit: u64 = f[4].parse().unwrap();
                let pre: Pre = sysio::pre(sys);
                let t0 = Instant::now();
                let (res, stop) = if f[0] == "RUN" {
                    let rounds: Option<u64> = if f[5] == "-" { None } else { Some(f[5].parse().unwrap()) };
                    match catch(|| sys.run(quota, limit, rounds)) {
                        Ok(sw) => (format!("{{\"switches\":[{}]", sw.iter().map(|x| x.to_string()).collect::<Vec<_>>().join(",")), None),
                        Err(e) => (format!("{{\"exc\":{}", sysio::exc_json(&e)), None),
                    }
                } else {
                    match catch(|| drive(sys, quota, limit, 0)) {
                        Ok(s) => ("{".to_string(), Some(s)),
                        Err(e) => (format!("{{\"exc\":{}", sysio::exc_json(&e)), None),
                    }
                };
                let secs = t0.elapsed().as_secs_f64();
                for m in sys.pes.iter_mut() {
                    if let Some(t) = m.tr.as_mut() {
                        t.flush().unwrap();
                    }
                }
                let mut result = res;
                if result.len() > 1 {
                    result.push(',');
                }
                result.push_str(&format!("\"stop\":{},\"secs\":{:.4}}}",
                                         stop.map(|s| json::quote(&s)).unwrap_or("null".into()), secs));
                sched_flatten(sys);
                let (js, bin) = sysio::dump_get(sys, &pre, &result);
                std::fs::write(format!("{}/get.json", dir), js).unwrap();
                std::fs::write(format!("{}/get.bin", dir), bin).unwrap();
                reply(&io, "RAN");
            }
            "GO" => {
                // S5's demo (ref/native/demo.py): DRIVE with the System
                // kept here.  No pre-copy of memory and no get: only a
                // small summary goes back (dir/go.json), so the wall
                // time of a goal is its drive.  The Python objects are
                // NOT updated, so a later PUT/RUN/DRIVE of this System
                // from Python state would be stale: demo.py never does
                let sys = systems.get_mut(f[1]).expect("GO: no such System");
                let dir = f[2];
                let quota: u64 = f[3].parse().unwrap();
                let limit: u64 = f[4].parse().unwrap();
                let t0 = Instant::now();
                sys.leave = match f.get(5) {
                    Some(&"console") => crate::threads::Leave::Console,
                    Some(&"bg") => crate::threads::Leave::Told,
                    _ => crate::threads::Leave::Never,
                };
                let poll = f.get(5).and_then(|x| x.strip_prefix("poll=")).map(|x| x.parse().unwrap()).unwrap_or(0);
                let slice: Option<u64> = f.get(5).and_then(|x| x.strip_prefix("slice:")).map(|x| x.parse().unwrap());
                sys.ctx.quiet = true;       // nobody reads the logs of a GO
                let r = catch(|| match slice {
                    Some(n) => drive_slice(sys, quota, limit, n),
                    None => drive(sys, quota, limit, poll),
                });
                sys.ctx.quiet = false;
                let secs = t0.elapsed().as_secs_f64();
                let (stop, exc) = match r {
                    Ok(s) => (json::quote(&s), "null".to_string()),
                    Err(e) => ("null".to_string(), sysio::exc_json(&e)),
                };
                let cur = seen.entry(f[1].to_string()).or_insert_with(|| vec![0; sys.n()]);
                cur.resize(sys.n(), 0);
                let mut cons = vec![];
                for (k, m) in sys.pes.iter().enumerate() {
                    let from = cur[k].min(m.csp.len());
                    let ls: Vec<String> = m.csp[from..].iter().map(|(_, l)| json::quote(l)).collect();
                    cons.push(format!("[{}]", ls.join(",")));
                    cur[k] = m.csp.len();
                }
                let js = format!("{{\"stop\":{},\"exc\":{},\"secs\":{:.4},\"console\":[{}],{}}}",
                                 stop, exc, secs, cons.join(","), summary(sys));
                std::fs::write(format!("{}/go.json", dir), js).unwrap();
                reply(&io, "RAN");
            }
            "STAT" => {
                // GO's summary with no drive (demo.py: the counts at the put)
                let sys = systems.get(f[1]).expect("STAT: no such System");
                std::fs::write(format!("{}/go.json", f[2]), format!("{{{}}}", summary(sys))).unwrap();
                reply(&io, "OK");
            }
            "FREE" => {
                systems.remove(f[1]);
                seen.remove(f[1]);
                reply(&io, "OK");
            }
            "QUIT" => return,
            x => panic!("serve: command {:?}", x),
        }
    }
}

/// sched.rs: a get hands the Python side one ready chain a PE
fn sched_flatten(sys: &mut System) {
    for m in sys.pes.iter_mut() {
        if let Err(e) = m.flatten_ready() {
            panic!("flatten_ready: {:?}", e);
        }
    }
}
