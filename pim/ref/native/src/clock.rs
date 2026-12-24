//! The wall clock for `demo.py --shell` (row 11 of
//! docs/native_full_support.md, OURS).
//!
//! The machine's system timer (system_timer, set_timer; 1/16 msec a
//! tick, PIMOS manual e-builtin.tex 1537-1549) normally advances with
//! the instructions executed (`Machine::timer`, INSTRUCTIONS_PER_TICK),
//! the same on every run, and an alarm with nothing else to do is
//! reached by moving the clock to it (`Machine::alarm_skip`).
//!
//! PIMOS takes the date and time once, at boot: timer_server (HELD,
//! server/fep/fep/time_sv.kl1 wait_date_time/2, compare/4) asks the FEP
//! for {Date, Time} and keeps Date and the time equation Eq = Time -
//! system_timer; from then on every timer device's get_date_time and
//! get_count is Date + (system_timer + Eq), days carried (HELD,
//! server/fep/timer/timeSdvc.kl1 get_date_time/5, adjust_day_time/5).
//! Our checkpoints were booted with the FEP's Date 33742 (20-May-1993)
//! and Time the machine's own clock (ref/pimm/fep.py DATE), so Eq is a
//! few instructions' worth, taken as 0 (INFERENCE).
//!
//! With PIMNATIVE_WALLCLOCK=E set (E: the Unix time, in seconds, of
//! local midnight starting day 33742; demo.py computes it), the system
//! timer of every PE reads the wall clock instead: the ticks since E.
//! PIMOS then shows today's date and the time of day, timer counts
//! advance in real milliseconds (so the Listener's `(N msec)` is
//! elapsed time), and an alarm waits for its time (`alarm_wait`).  One
//! clock for all PEs.  The jump from the checkpoint's clock to the wall
//! clock is forward, once, before anything runs.  Unset (every
//! deterministic run, m_native, `--det`): nothing changes.
use std::sync::OnceLock;
use std::time::{Duration, SystemTime, UNIX_EPOCH};

static EPOCH: OnceLock<Option<f64>> = OnceLock::new();

/// E, if the wall clock is on
pub fn epoch() -> Option<f64> {
    *EPOCH.get_or_init(|| {
        std::env::var("PIMNATIVE_WALLCLOCK").ok().and_then(|s| s.trim().parse::<f64>().ok())
    })
}

/// the system timer's value now, in ticks of 1/16 msec since E
pub fn wall_ticks() -> Option<u64> {
    epoch().map(|e| {
        let now = SystemTime::now().duration_since(UNIX_EPOCH).map(|d| d.as_secs_f64()).unwrap_or(0.0);
        ((now - e).max(0.0) * 16000.0) as u64
    })
}

/// an alarm `ticks` ahead, with nothing else to run: sleep until it is
/// due (at most an hour at a time)
pub fn alarm_wait(ticks: u32) {
    let us = (ticks as u64 * 1000 / 16).min(3_600_000_000);
    std::thread::sleep(Duration::from_micros(us + 1));
}
