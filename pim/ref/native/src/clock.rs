//! The wall clock for `demo.py --shell` (row 11 of
//! docs/native_full_support.md, OURS).
//!
//! The machine's system timer (system_timer, set_timer; 1/16 msec a
//! tick, PIMOS manual e-builtin.tex 1537-1549) normally advances with
//! the instructions executed (`Machine::timer`, INSTRUCTIONS_PER_TICK),
//! the same on every run, and an alarm with nothing else to do is
//! reached by moving the clock to it (`Machine::alarm_skip`).
//!
//! PIMOS computes the date and time itself (HELD): when the system
//! starts, timer_server (server/fep/fep/time_sv.kl1 wait_date_time/2,
//! compare/4) makes an FEP timer (310), asks it for {Date, Time} (304)
//! and keeps Date and the time equation Eq = Time - system_timer (a
//! sign and a bignum); from then on a timer device's get_date_time and
//! get_count are Date + (system_timer + Eq), whole days carried
//! (server/fep/timer/timeSdvc.kl1 get_date_time/5, adjust_day_time/5).
//! The 304 comes in every `--shell` session, in the first drive from
//! the checkpoint (OBSERVED with PIMNATIVE_FEPLOG=1), and ref/pimm/fep.py
//! answers it from the same clock: DATE (20-May-1993) plus the whole
//! days in it, and the time of day.  So Eq is exact, whatever the
//! clock's base.
//!
//! With PIMNATIVE_WALLCLOCK=E set, the system timer of every PE reads
//! the wall clock instead: the ticks since E.  demo.py sets E to today's
//! local midnight less one day for each day since DATE, so the FEP's
//! answer, and with it PIMOS's date and time, is today's local date and
//! time.  Timer counts then advance in real milliseconds (so the
//! Listener's `(N msec)` is elapsed time), and an alarm waits for its
//! time (`alarm_wait`), holding the console (Control-C, `quit`) until
//! it is due.  One clock for all PEs.  The jump from the checkpoint's
//! clock to the wall clock is forward, once, before anything runs.
//! Unset (every deterministic run, m_native, `--det`): nothing changes.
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
/// due (at most an hour at a time), or until the run is to leave off
/// (PAUSE: the console wants its next line, a job sleeps on)
pub fn alarm_wait(ticks: u32) {
    let us = (ticks as u64 * 1000 / 16).min(3_600_000_000);
    let end = std::time::Instant::now() + Duration::from_micros(us + 1);
    loop {
        let left = end.saturating_duration_since(std::time::Instant::now());
        if left.is_zero() || crate::machine::PAUSE.load(std::sync::atomic::Ordering::SeqCst) {
            return;
        }
        std::thread::sleep(left.min(Duration::from_millis(20)));
    }
}
