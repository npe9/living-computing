//! The run loop: ref/pimm/lockstep_shell.py play() for a prompt
//! checkpoint (the FEP's script set by the bridge), with
//! oracle_suite.run_one's Console sink folded into the machine
//! (instructions counted, the budget, the C/S and deadlock events).

use crate::machine::*;

pub struct Outcome {
    pub stop: String,
    pub events: Vec<u64>,
}

fn stop_of(e: Exc) -> String {
    match e {
        Exc::Unimpl(s) => format!("refused: {}", s),
        Exc::Fail { text, .. } => format!("Fail {}", text),
        Exc::Fep(s) => format!("FepError: {}", s),
        Exc::Runtime(s) => format!("RuntimeError: {}", s),
        Exc::Budget(s) => format!("BUDGET: {}", s),
        Exc::Suspend(s) => format!("SUSPEND (not caught): {}", s),
        Exc::Fatal(s) => format!("FATAL: {}", s),
        Exc::Blt { text, .. } => format!("refused: {}", text),
    }
}

/// POLL goal switches at a time, the SCSI commands looked at and the
/// device told between two (`Device::poll`), until the ready queue is
/// empty: a program whose goals never all wait still talks to the FEP
/// (OURS; on PIM/m the FEP's interrupt does it)
fn run_polled(m: &mut Machine, poll: u64) -> R<()> {
    loop {
        for _ in 0..poll {
            let limit = m.steps + 1_000_000_000_000;
            if !m.goal_switch(limit)? {
                m.shoen = 0;
                return Ok(());
            }
        }
        m.shoen = 0;
        m.scsi_poll()?;
        m.dev.poll()?;
    }
}

/// ALARMS (0: the bench's order, an armed alarm moved to at once and the
/// 101st in a row refused): a program that keeps a timer armed as long as it
/// runs (Kappa-P's watch over its LDBMSs, IFS No.13).  The far side takes
/// what waits for it before the clock is moved, and after ALARMS alarms in a
/// row with nothing else to do it has its turn, as at a quiescence without
/// an alarm.  OURS
fn play_inner(m: &mut Machine, events: &mut Vec<u64>, poll: u64, alarms: u64) -> R<String> {
    let mut skips = 0;
    loop {
        match if poll != 0 { run_polled(m, poll).map(|_| 0) } else { m.run(1_000_000_000_000) } {
            Ok(_) | Err(Exc::Suspend(_)) => {}
            Err(e) => return Err(e),
        }
        if m.scsi_poll()? != 0 {
            skips = 0;
            continue;
        }
        if m.alarm_var.is_some() {
            if alarms != 0 && (skips >= alarms || m.dev.waiting()?) {
                skips = 0;
                if !m.dev.idle()? {
                    break;
                }
                events.push(m.instructions);
                continue;
            }
            skips += 1;
            if skips > 100 {
                return unimpl("100 alarms in a row with nothing else to do");
            }
            m.alarm_skip();
            continue;
        }
        skips = 0;
        if !m.dev.idle()? {
            break;
        }
        events.push(m.instructions);
    }
    Ok(format!("nothing left to run, {} goals waiting", m.nsusp))
}

pub fn play(m: &mut Machine, poll: u64, alarms: u64) -> Outcome {
    let mut events = vec![];
    let r = std::panic::catch_unwind(std::panic::AssertUnwindSafe(|| play_inner(m, &mut events, poll, alarms)));
    let stop = match r {
        Ok(Ok(s)) => s,
        Ok(Err(e)) => stop_of(e),
        Err(p) => match p.downcast::<Exc>() {
            Ok(e) => stop_of(*e),
            Err(p) => match p.downcast::<String>() {
                Ok(s) => format!("FATAL: panic {}", s),
                Err(p) => match p.downcast::<&str>() {
                    Ok(s) => format!("FATAL: panic {}", s),
                    Err(_) => "FATAL: panic".to_string(),
                },
            },
        },
    };
    if let Some(t) = m.tr.as_mut() {
        let _ = t.flush();
    }
    Outcome { stop, events }
}
