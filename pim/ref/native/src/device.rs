//! The SCSI device the machine talks to (pimm.py Machine.fep): not
//! machine state.  The oracle runs keep the FEP in Python
//! (ref/pimm/fep.py) behind a pipe (`PipeDevice`, the protocol in
//! ref/native/README.md "The FEP bridge"); `NoDevice` is for runs
//! without one (cargo test).

use crate::machine::{Exc, CONSOLE, CONSOLE_BUSY, CONSOLE_TYPED, CONSOLE_WAITS};
use std::io::{BufRead, Write};
use std::sync::atomic::Ordering::SeqCst;

pub trait Device: Send {
    /// fep.MAX_BUFFER
    fn max_buffer(&mut self) -> Result<u32, Exc>;
    /// fep.command(unit, lun, cdb, length, dir, out) after fep.ticks =
    /// ticks: None (not ready) or (result, data)
    fn command(&mut self, unit: i64, lun: i64, cdb: &[u8], length: i64, dir: i64, out: &[u8],
               ticks: u64) -> Result<Option<(i64, Vec<u8>)>, Exc>;
    /// fep.idle(): a scripted event was given
    fn idle(&mut self) -> Result<bool, Exc>;
    /// asked while an alarm is armed and nothing else is to run (play.rs
    /// ALARMS): is something waiting for the far side, or typed for a
    /// window that asks?
    fn waiting(&mut self) -> Result<bool, Exc> {
        Ok(false)
    }
    /// told between two slices of a polled run (play.rs run_polled)
    fn poll(&mut self) -> Result<(), Exc> {
        Ok(())
    }
}

pub struct NoDevice;

impl Device for NoDevice {
    fn max_buffer(&mut self) -> Result<u32, Exc> {
        Err(Exc::Unimpl("scsi_init: no device attached".into()))
    }
    fn command(&mut self, _: i64, _: i64, _: &[u8], _: i64, _: i64, _: &[u8], _: u64)
               -> Result<Option<(i64, Vec<u8>)>, Exc> {
        Err(Exc::Unimpl("scsi_command: no device attached".into()))
    }
    fn idle(&mut self) -> Result<bool, Exc> {
        Ok(false)
    }
}

pub fn hex(b: &[u8]) -> String {
    let mut s = String::with_capacity(2 * b.len());
    for x in b {
        s.push_str(&format!("{:02x}", x));
    }
    s
}

pub fn unhex(s: &str) -> Vec<u8> {
    (0..s.len() / 2).map(|i| u8::from_str_radix(&s[2 * i..2 * i + 2], 16).unwrap()).collect()
}

/// The FEP in another process: one request line out, one answer line
/// back (ref/native/fep_bridge.py serves it).
pub struct PipeDevice<R: BufRead, Wr: Write> {
    pub inp: R,
    pub out: Wr,
    pub commands: u64,
}

impl<R: BufRead, Wr: Write> PipeDevice<R, Wr> {
    fn ask(&mut self, line: &str) -> Result<String, Exc> {
        self.out.write_all(line.as_bytes()).unwrap();
        self.out.write_all(b"\n").unwrap();
        self.out.flush().unwrap();
        let mut a = String::new();
        if self.inp.read_line(&mut a).unwrap() == 0 {
            return Err(Exc::Fatal("the FEP bridge closed its pipe".into()));
        }
        let a = a.trim_end_matches('\n').to_string();
        if let Some(m) = a.strip_prefix("FEPERROR ") {
            return Err(Exc::Fep(m.to_string()));
        }
        if let Some(m) = a.strip_prefix("EXC ") {
            return Err(Exc::Fatal(format!("the FEP raised {}", m)));
        }
        Ok(a)
    }
}

impl<R: BufRead + Send, Wr: Write + Send> Device for PipeDevice<R, Wr> {
    fn max_buffer(&mut self) -> Result<u32, Exc> {
        let a = self.ask("MAXBUF")?;
        Ok(a.trim().parse().unwrap())
    }
    fn command(&mut self, unit: i64, lun: i64, cdb: &[u8], length: i64, dir: i64, out: &[u8],
               ticks: u64) -> Result<Option<(i64, Vec<u8>)>, Exc> {
        self.commands += 1;
        let a = self.ask(&format!("CMD {} {} {} {} {} {} {}", unit, lun, hex(cdb), length, dir, ticks,
                                  if out.is_empty() { "-".to_string() } else { hex(out) }))?;
        if a == "NONE" {
            return Ok(None);
        }
        let mut it = a.split(' ');
        assert_eq!(it.next(), Some("OK"), "bridge answer {:?}", a);
        let r: i64 = it.next().unwrap().parse().unwrap();
        let d = it.next().unwrap_or("-");
        Ok(Some((r, if d == "-" { vec![] } else { unhex(d) })))
    }
    fn idle(&mut self) -> Result<bool, Exc> {
        Ok(self.ask("IDLE")? == "1")
    }
    fn waiting(&mut self) -> Result<bool, Exc> {
        Ok(self.ask("ALARM")? == "1")
    }
    fn poll(&mut self) -> Result<(), Exc> {
        self.ask("POLL").map(|_| ())
    }
}

/// The FEP bridge sharing stdin/stdout with a command loop (pimnative
/// serve, ref/native/pe_native.py): the same request lines as
/// PipeDevice, on the server's own reader and writer.
pub struct ShareDevice {
    pub io: std::sync::Arc<std::sync::Mutex<(std::io::BufReader<std::io::Stdin>, std::io::Stdout)>>,
    pub commands: u64,
}

impl ShareDevice {
    fn ask(&mut self, line: &str) -> Result<String, Exc> {
        let mut g = self.io.lock().unwrap();
        g.1.write_all(line.as_bytes()).unwrap();
        g.1.write_all(b"\n").unwrap();
        g.1.flush().unwrap();
        let mut a = String::new();
        if g.0.read_line(&mut a).unwrap() == 0 {
            return Err(Exc::Fatal("the FEP bridge closed its pipe".into()));
        }
        let a = a.trim_end_matches('\n').to_string();
        if let Some(m) = a.strip_prefix("FEPERROR ") {
            return Err(Exc::Fep(m.to_string()));
        }
        if let Some(m) = a.strip_prefix("EXC ") {
            return Err(Exc::Fatal(format!("the FEP raised {}", m)));
        }
        Ok(a)
    }
}

impl Device for ShareDevice {
    fn max_buffer(&mut self) -> Result<u32, Exc> {
        let a = self.ask("MAXBUF")?;
        Ok(a.trim().parse().unwrap())
    }
    fn command(&mut self, unit: i64, lun: i64, cdb: &[u8], length: i64, dir: i64, out: &[u8],
               ticks: u64) -> Result<Option<(i64, Vec<u8>)>, Exc> {
        self.commands += 1;
        let a = self.ask(&format!("CMD {} {} {} {} {} {} {}", unit, lun, hex(cdb), length, dir, ticks,
                                  if out.is_empty() { "-".to_string() } else { hex(out) }))?;
        // under --shell the answer ends in the console's state (OURS,
        // pe_native.py console_state)
        let a = if let Some(x) = a.strip_suffix(" WAITS") {
            CONSOLE.store(CONSOLE_WAITS, SeqCst);
            x.to_string()
        } else if let Some(x) = a.strip_suffix(" TYPED") {
            CONSOLE.store(CONSOLE_TYPED, SeqCst);
            x.to_string()
        } else {
            CONSOLE.store(CONSOLE_BUSY, SeqCst);
            a
        };
        if a == "NONE" {
            return Ok(None);
        }
        let mut it = a.split(' ');
        assert_eq!(it.next(), Some("OK"), "bridge answer {:?}", a);
        let r: i64 = it.next().unwrap().parse().unwrap();
        let d = it.next().unwrap_or("-");
        Ok(Some((r, if d == "-" { vec![] } else { unhex(d) })))
    }
    fn poll(&mut self) -> Result<(), Exc> {
        self.ask("POLL").map(|_| ())
    }
    fn idle(&mut self) -> Result<bool, Exc> {
        let given = self.ask("IDLE")? == "1";
        if given {
            CONSOLE.store(CONSOLE_BUSY, SeqCst);
        }
        Ok(given)
    }
}
